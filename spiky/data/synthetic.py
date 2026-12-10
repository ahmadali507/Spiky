"""Synthetic flow generator in the data-contract format (Phase 0, 1,000 flows by default).

It is NOT meant to look like real traffic. It is a *probe set* whose six classes each test
one design decision from the plan, so that model code can be validated before real tensors
arrive from Person A (handoff H1, week 2):

  class          | needs to be separable from benign by                | plan fix it probes
  ---------------|-----------------------------------------------------|-------------------
  dos_ddos       | absolute header levels of packet 1 (L is often 1)   | #3 hybrid encoder, #7 keep 1-packet flows
  recon          | change across packets (dport class / flags)         | delta spikes
  web_injection  | a token inside the masked payload bytes             | #5 raw bytes as core input
  brute_force    | a server banner at packet 4-5 remembered for ~60    | #1 shift-leak beta close to 1 (long memory)
  spoofing_mitm  | ARP replies without requests, irregular timing      | ARP flows grouped by MAC pair
  benign         | five profiles that mimic each attack's surface      | -

Fine classes == shared classes here (6 classes). Normalization statistics are fitted on the
training split only and stored in meta.json, exactly as the real pipeline will do.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from spiky.data.contract import (
    BYTES_PER_PACKET,
    HEADER_FEATURES,
    HEADER_INDEX,
    L_MAX,
    N_HEADER,
    SCHEMA_VERSION,
    SHARED_CLASSES,
    continuous_indices,
)

CLASSES = list(SHARED_CLASSES)
C = {name: i for i, name in enumerate(CLASSES)}
H = HEADER_INDEX

# dport_class buckets (see contract)
DP_NONE, DP_WEB, DP_DNS, DP_SSH, DP_MAIL, DP_IOT, DP_OTHER, DP_EPHEMERAL = range(8)

# log1p is applied to these before z-scoring (heavy-tailed byte counts)
LOG1P_FEATURES = ("pkt_len", "tcp_window", "payload_len")

INJECTION_TOKENS = [b"' OR 1=1--", b"<script>al", b"../../../e", b"UNION SELE", b"; DROP TAB"]
BENIGN_PAYLOADS = [b"GET / HTTP/1.1\r\nHost", b"POST /api/v1/data HT", b"HTTP/1.1 200 OK\r\nCo",
                   b"{\"temp\": 21.5, \"hum\"", b"\x10\x0e\x00\x04MQTT\x04\x02\x00<\x00", b"OK\r\n"]
BRUTE_BANNERS = [b"SSH-2.0-OpenSSH_8.9p1", b"login: ", b"220 mail ESMTP ready", b"HTTP/1.1 401 Unauth"]


@dataclass
class Flow:
    header: np.ndarray    # (L, N_HEADER) raw (un-normalized) values
    raw_bytes: np.ndarray  # (L, 64) uint8
    flow_len: int
    label: int


# --------------------------------------------------------------------------- byte builders
def _ip_header(total_len: int, ttl: int, proto: int, ihl: int = 20) -> bytes:
    # version/IHL, TOS, total length, ID (masked), flags/frag, TTL, proto, checksum (masked), src, dst (masked)
    b = bytearray(ihl)
    b[0] = 0x40 | (ihl // 4)
    b[2:4] = int(total_len).to_bytes(2, "big")
    b[6:8] = b"\x40\x00"
    b[8] = ttl & 0xFF
    b[9] = proto
    return bytes(b)


def _tcp_header(flags: int, window: int, opts: int = 0) -> bytes:
    # ports (masked), seq/ack (masked), data offset+flags, window, checksum (masked), urgent, options
    hl = 20 + opts
    b = bytearray(hl)
    b[12] = (hl // 4) << 4
    b[13] = flags & 0x3F
    b[14:16] = int(min(window, 65535)).to_bytes(2, "big")
    if opts:
        b[20:22] = b"\x02\x04"  # MSS option kind/len
        b[22:24] = (1460).to_bytes(2, "big")
    return bytes(b)


def _udp_header(length: int) -> bytes:
    b = bytearray(8)
    b[4:6] = int(min(length, 65535)).to_bytes(2, "big")
    return bytes(b)


def _icmp_header(type_: int) -> bytes:
    return bytes([type_, 0, 0, 0, 0, 0, 0, 0])


def _arp_body(opcode: int) -> bytes:
    # hw type, proto type, hlen, plen, opcode; MAC/IP fields masked to zero
    return b"\x00\x01\x08\x00\x06\x04" + int(opcode).to_bytes(2, "big") + bytes(20)


def _pack_bytes(*parts: bytes) -> np.ndarray:
    raw = b"".join(parts)[:BYTES_PER_PACKET]
    out = np.zeros(BYTES_PER_PACKET, dtype=np.uint8)
    out[: len(raw)] = np.frombuffer(raw, dtype=np.uint8)
    return out


# bytes of the payload that are visible inside the 64-byte window after a 20-byte IP and a
# 20-byte option-less TCP header; a token placed later than this is invisible to the model
VISIBLE_PAYLOAD = BYTES_PER_PACKET - 40


def _payload(rng: np.random.Generator, n: int, token: bytes | None = None,
             max_pos: int | None = None) -> bytes:
    if n <= 0:
        return b""
    base = bytes(rng.integers(0x20, 0x7F, size=n, dtype=np.uint8))
    if token is None:
        return base
    hi = n - len(token) + 1
    if max_pos is not None:
        hi = min(hi, max_pos + 1)
    pos = int(rng.integers(0, max(1, hi)))
    return (base[:pos] + token + base[pos + len(token):])[:n]


# --------------------------------------------------------------------------- packet builder
FLAG = {"fin": 0x01, "syn": 0x02, "rst": 0x04, "psh": 0x08, "ack": 0x10, "urg": 0x20}


def _packet(rng, *, proto: str, direction: int, iat: float, ttl: int, flags: tuple[str, ...] = (),
            window: int = 0, payload: bytes = b"", dport: int = DP_NONE, tcp_opts: int = 0,
            arp_opcode: int = 0, pkt_len: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    h = np.zeros(N_HEADER, dtype=np.float32)
    if proto == "arp":
        body = _arp_body(arp_opcode)
        frame = 14 + len(body) if pkt_len is None else pkt_len
        h[H["pkt_len"]] = frame
        h[H["proto_arp"]] = 1
        h[H["payload_len"]] = len(body)
        raw = _pack_bytes(body)
    else:
        pnum = {"tcp": 6, "udp": 17, "icmp": 1}.get(proto, 0)
        if proto == "tcp":
            fbits = sum(FLAG[f] for f in flags)
            l4 = _tcp_header(fbits, window, tcp_opts)
            for f in flags:
                h[H[f"flag_{f}"]] = 1
            h[H["tcp_window"]] = window
            h[H["proto_tcp"]] = 1
        elif proto == "udp":
            l4 = _udp_header(8 + len(payload))
            h[H["proto_udp"]] = 1
        elif proto == "icmp":
            l4 = _icmp_header(8)
            h[H["proto_icmp"]] = 1
        else:
            l4 = b""
            h[H["proto_other"]] = 1
        ip_len = 20 + len(l4) + len(payload)
        frame = 14 + ip_len if pkt_len is None else pkt_len
        h[H["pkt_len"]] = frame
        h[H["ip_hdr_len"]] = 20
        h[H["ttl"]] = ttl
        h[H["payload_len"]] = len(payload)
        raw = _pack_bytes(_ip_header(ip_len, ttl, pnum), l4, payload)
    h[H["direction"]] = 1 if direction > 0 else 0
    h[H["log_iat"]] = np.log(1e-6 + iat) if iat > 0 else 0.0
    h[H["dport_class"]] = dport
    return h, raw


def _finish(pkts: list[tuple[np.ndarray, np.ndarray]], flow_len: int, label: int) -> Flow:
    pkts = pkts[:L_MAX]
    header = np.stack([p[0] for p in pkts]).astype(np.float32)
    header[0, H["log_iat"]] = 0.0  # packet 1 has no predecessor
    raw = np.stack([p[1] for p in pkts]).astype(np.uint8)
    return Flow(header, raw, max(flow_len, len(pkts)), label)


def _lognormal_iat(rng, mu: float, sigma: float) -> float:
    return float(np.exp(rng.normal(mu, sigma)))


def _os_profile(rng) -> tuple[int, int, int]:
    """(ttl, window, tcp option bytes) of a real OS stack."""
    return [(64, 64240, 20), (128, 65535, 12), (64, 29200, 20), (255, 65535, 12)][int(rng.integers(0, 4))]


# --------------------------------------------------------------------------- class generators
def gen_benign(rng) -> Flow:
    ttl, win, opts = _os_profile(rng)
    profile = rng.choice(["web", "dns", "mqtt_keepalive", "telemetry", "arp_pair"],
                         p=[0.35, 0.15, 0.15, 0.25, 0.10])
    pk = []
    if profile == "dns":
        q = _payload(rng, int(rng.integers(20, 60)))
        pk.append(_packet(rng, proto="udp", direction=1, iat=0, ttl=ttl, payload=q, dport=DP_DNS))
        pk.append(_packet(rng, proto="udp", direction=-1, iat=_lognormal_iat(rng, -5, 0.8), ttl=ttl,
                          payload=_payload(rng, int(rng.integers(60, 300))), dport=DP_EPHEMERAL))
        return _finish(pk, 2, C["benign"])
    if profile == "arp_pair":
        pk.append(_packet(rng, proto="arp", direction=1, iat=0, ttl=0, arp_opcode=1, pkt_len=42))
        pk.append(_packet(rng, proto="arp", direction=-1, iat=_lognormal_iat(rng, -7, 0.5), ttl=0,
                          arp_opcode=2, pkt_len=42))
        return _finish(pk, 2, C["benign"])
    dport = {"web": DP_WEB, "mqtt_keepalive": DP_IOT, "telemetry": int(rng.choice([DP_SSH, DP_IOT, DP_WEB]))}[profile]
    # handshake with real OS options
    pk.append(_packet(rng, proto="tcp", direction=1, iat=0, ttl=ttl, flags=("syn",), window=win, dport=dport, tcp_opts=opts))
    pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -5, 1), ttl=ttl, flags=("syn", "ack"), window=win, dport=DP_EPHEMERAL, tcp_opts=opts))
    pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -7, 0.5), ttl=ttl, flags=("ack",), window=win, dport=dport))
    n_pairs = int(min(60, 1 + rng.geometric(0.12 if profile == "web" else 0.05)))
    if profile == "web":
        for _ in range(n_pairs):
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -3, 1.2), ttl=ttl, flags=("psh", "ack"), window=win,
                              payload=_payload(rng, int(rng.integers(40, 400))) if rng.random() < 0.5 else BENIGN_PAYLOADS[int(rng.integers(0, 3))] + _payload(rng, int(rng.integers(0, 200))), dport=dport))
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 1), ttl=ttl, flags=("psh", "ack"), window=win,
                              payload=BENIGN_PAYLOADS[2] + _payload(rng, int(rng.integers(100, 1300))), dport=DP_EPHEMERAL))
        if rng.random() < 0.7:
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -2, 1), ttl=ttl, flags=("fin", "ack"), window=win, dport=dport))
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -6, 0.5), ttl=ttl, flags=("fin", "ack"), window=win, dport=DP_EPHEMERAL))
    elif profile == "mqtt_keepalive":
        # long, quiet connection: tiny identical PINGREQ/PINGRESP pairs every ~30 s
        for _ in range(n_pairs):
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, np.log(30), 0.1), ttl=ttl, flags=("psh", "ack"), window=win, payload=b"\xc0\x00", dport=dport))
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -5, 0.5), ttl=ttl, flags=("psh", "ack"), window=win, payload=b"\xd0\x00", dport=DP_EPHEMERAL))
    else:  # telemetry: same surface as brute force after the banner, but a short "OK" banner
        pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 0.5), ttl=ttl, flags=("psh", "ack"), window=win, payload=BENIGN_PAYLOADS[5], dport=DP_EPHEMERAL))
        for _ in range(n_pairs):
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -1, 0.6), ttl=ttl, flags=("psh", "ack"), window=win, payload=_payload(rng, int(rng.integers(18, 34))), dport=dport))
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 0.5), ttl=ttl, flags=("psh", "ack"), window=win, payload=_payload(rng, int(rng.integers(4, 12))), dport=DP_EPHEMERAL))
    return _finish(pk, len(pk), C["benign"])


def gen_dos_ddos(rng) -> Flow:
    profile = rng.choice(["syn_flood", "udp_flood", "icmp_flood"], p=[0.5, 0.3, 0.2])
    ttl = int(rng.choice([64, 128, 255, int(rng.integers(1, 255))]))
    pk = []
    if profile == "syn_flood":
        # hping3-style: no TCP options (54-byte frame), tiny window, spoofed source -> 1 packet
        L = int(rng.choice([1, 1, 1, 2, 3]))
        win = int(rng.choice([0, 512, 1024, 5840]))
        for _ in range(L):
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -10, 1), ttl=ttl, flags=("syn",), window=win, dport=DP_WEB))
        return _finish(pk, L, C["dos_ddos"])
    if profile == "udp_flood":
        L = int(rng.integers(1, 5))
        n = int(rng.choice([1024, 1400, 1472]))
        for _ in range(L):
            pk.append(_packet(rng, proto="udp", direction=1, iat=_lognormal_iat(rng, -11, 1), ttl=ttl, payload=bytes(n), dport=int(rng.choice([DP_WEB, DP_DNS, DP_OTHER, DP_EPHEMERAL]))))
        return _finish(pk, int(rng.integers(L, 5000)), C["dos_ddos"])
    L = int(rng.integers(1, 4))
    for _ in range(L):
        pk.append(_packet(rng, proto="icmp", direction=1, iat=_lognormal_iat(rng, -11, 1), ttl=ttl, payload=bytes(int(rng.choice([56, 1000, 1400])))))
    return _finish(pk, int(rng.integers(L, 5000)), C["dos_ddos"])


def gen_recon(rng) -> Flow:
    ttl, win, opts = _os_profile(rng)
    profile = rng.choice(["port_scan", "os_fingerprint"], p=[0.7, 0.3])
    pk = []
    if profile == "port_scan":
        n = int(rng.integers(2, 17))  # probes; each probe gets a reply -> 4..32 packets
        for _ in range(n):
            pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -6, 0.6), ttl=ttl, flags=("syn",), window=1024, dport=int(rng.integers(1, 8))))
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -8, 0.5), ttl=ttl, flags=("rst", "ack") if rng.random() < 0.8 else ("syn", "ack"), window=0, dport=DP_EPHEMERAL))
        return _finish(pk, len(pk), C["recon"])
    n = int(rng.integers(4, 13))
    weird = [("fin",), ("fin", "psh", "urg"), ("syn", "fin"), (), ("urg", "psh"), ("ack",), ("syn", "ack", "fin")]
    for _ in range(n):
        pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -5, 0.7), ttl=ttl, flags=weird[int(rng.integers(0, len(weird)))], window=int(rng.choice([0, 1, 1024, 65535])), dport=int(rng.choice([DP_WEB, DP_SSH, DP_OTHER])), tcp_opts=int(rng.choice([0, 20]))))
        if rng.random() < 0.5:
            pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -8, 0.5), ttl=ttl, flags=("rst",), window=0, dport=DP_EPHEMERAL))
    return _finish(pk, len(pk), C["recon"])


def gen_web_injection(rng) -> Flow:
    ttl, win, opts = _os_profile(rng)
    pk = [
        _packet(rng, proto="tcp", direction=1, iat=0, ttl=ttl, flags=("syn",), window=win, dport=DP_WEB, tcp_opts=opts),
        _packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -5, 1), ttl=ttl, flags=("syn", "ack"), window=win, dport=DP_EPHEMERAL, tcp_opts=opts),
        _packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -7, 0.5), ttl=ttl, flags=("ack",), window=win, dport=DP_WEB),
    ]
    n_pairs = int(min(30, 2 + rng.geometric(0.15)))
    inject_at = set(rng.choice(n_pairs, size=max(1, n_pairs // 3), replace=False).tolist())
    for i in range(n_pairs):
        tok = INJECTION_TOKENS[int(rng.integers(0, len(INJECTION_TOKENS)))] if i in inject_at else None
        # the token must land in the visible prefix (request line), as "GET /?id=' OR 1=1" does
        req = BENIGN_PAYLOADS[int(rng.integers(0, 2))][:4] + _payload(
            rng, int(rng.integers(60, 500)), tok, max_pos=VISIBLE_PAYLOAD - 4 - len(tok or b""))
        pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -3, 1.2), ttl=ttl, flags=("psh", "ack"), window=win, payload=req, dport=DP_WEB))
        pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 1), ttl=ttl, flags=("psh", "ack"), window=win, payload=BENIGN_PAYLOADS[2] + _payload(rng, int(rng.integers(100, 1300))), dport=DP_EPHEMERAL))
    return _finish(pk, len(pk), C["web_injection"])


def gen_brute_force(rng) -> Flow:
    ttl, win, opts = _os_profile(rng)
    dport = int(rng.choice([DP_SSH, DP_WEB, DP_MAIL, DP_IOT]))
    pk = [
        _packet(rng, proto="tcp", direction=1, iat=0, ttl=ttl, flags=("syn",), window=win, dport=dport, tcp_opts=opts),
        _packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -5, 1), ttl=ttl, flags=("syn", "ack"), window=win, dport=DP_EPHEMERAL, tcp_opts=opts),
        _packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -7, 0.5), ttl=ttl, flags=("ack",), window=win, dport=dport),
        # the marker: a long server banner at packet 4 (benign telemetry sends a short "OK")
        _packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 0.5), ttl=ttl, flags=("psh", "ack"), window=win,
                payload=BRUTE_BANNERS[int(rng.integers(0, len(BRUTE_BANNERS)))] + _payload(rng, int(rng.integers(20, 40))), dport=DP_EPHEMERAL),
    ]
    n_attempts = int(rng.integers(8, 120))  # true flow may be far longer than L_MAX
    for _ in range(n_attempts):
        pk.append(_packet(rng, proto="tcp", direction=1, iat=_lognormal_iat(rng, -1, 0.6), ttl=ttl, flags=("psh", "ack"), window=win, payload=_payload(rng, int(rng.integers(18, 34))), dport=dport))
        pk.append(_packet(rng, proto="tcp", direction=-1, iat=_lognormal_iat(rng, -4, 0.5), ttl=ttl, flags=("psh", "ack"), window=win, payload=_payload(rng, int(rng.integers(4, 12))), dport=DP_EPHEMERAL))
        if len(pk) > L_MAX + 8:
            break
    return _finish(pk, 4 + 2 * n_attempts, C["brute_force"])


def gen_spoofing_mitm(rng) -> Flow:
    # gratuitous ARP replies: all replies, no requests, irregular timing, sometimes padded frames
    n = int(rng.integers(2, 17))
    pk = []
    for i in range(n):
        pk.append(_packet(rng, proto="arp", direction=1 if rng.random() < 0.85 else -1,
                          iat=0 if i == 0 else _lognormal_iat(rng, 0, 1.0), ttl=0, arp_opcode=2,
                          pkt_len=int(rng.choice([42, 60]))))
    return _finish(pk, int(rng.integers(n, 400)), C["spoofing_mitm"])


GENERATORS = {
    "benign": gen_benign,
    "dos_ddos": gen_dos_ddos,
    "recon": gen_recon,
    "web_injection": gen_web_injection,
    "brute_force": gen_brute_force,
    "spoofing_mitm": gen_spoofing_mitm,
}
DEFAULT_PROPORTIONS = {"benign": 0.30, "dos_ddos": 0.25, "recon": 0.12, "web_injection": 0.10,
                       "brute_force": 0.13, "spoofing_mitm": 0.10}


# --------------------------------------------------------------------------- assembly
def generate_flows(n_flows: int, seed: int, proportions: dict[str, float] | None = None) -> list[Flow]:
    rng = np.random.default_rng(seed)
    props = proportions or DEFAULT_PROPORTIONS
    names = list(props)
    p = np.array([props[k] for k in names], dtype=np.float64)
    p /= p.sum()
    labels = rng.choice(len(names), size=n_flows, p=p)
    return [GENERATORS[names[c]](rng) for c in labels]


def stack_flows(flows: list[Flow]) -> dict[str, np.ndarray]:
    n = len(flows)
    header = np.zeros((n, L_MAX, N_HEADER), dtype=np.float32)
    raw = np.zeros((n, L_MAX, BYTES_PER_PACKET), dtype=np.uint8)
    length = np.zeros(n, dtype=np.int16)
    flow_len = np.zeros(n, dtype=np.int32)
    label = np.zeros(n, dtype=np.int16)
    for i, f in enumerate(flows):
        L = f.header.shape[0]
        header[i, :L] = f.header
        raw[i, :L] = f.raw_bytes
        length[i] = L
        flow_len[i] = f.flow_len
        label[i] = f.label
    return {"header": header, "raw_bytes": raw, "length": length, "flow_len": flow_len,
            "label": label, "shared_label": label.astype(np.int8)}


def fit_normalizer(header: np.ndarray, length: np.ndarray) -> dict:
    """Per-feature transform + z-score statistics over valid packets (training split only)."""
    mask = np.arange(header.shape[1])[None, :] < length[:, None]
    stats = {"transform": {}, "mean": [0.0] * N_HEADER, "std": [1.0] * N_HEADER}
    for i in continuous_indices():
        name = HEADER_FEATURES[i].name
        x = header[:, :, i][mask].astype(np.float64)
        if name in LOG1P_FEATURES:
            x = np.log1p(np.maximum(x, 0))
            stats["transform"][name] = "log1p"
        else:
            stats["transform"][name] = "identity"
        stats["mean"][i] = float(x.mean())
        stats["std"][i] = float(x.std() + 1e-6)
    return stats


def apply_normalizer(header: np.ndarray, stats: dict) -> np.ndarray:
    out = header.astype(np.float32).copy()
    for i in continuous_indices():
        name = HEADER_FEATURES[i].name
        x = out[:, :, i]
        if stats["transform"].get(name) == "log1p":
            x = np.log1p(np.maximum(x, 0))
        out[:, :, i] = (x - stats["mean"][i]) / stats["std"][i]
    return out


def write_dataset(out_dir: str | Path, n_flows: int = 1000, seed: int = 0,
                  split: tuple[float, float, float] = (0.7, 0.15, 0.15)) -> dict:
    """Generate, split, normalize (train stats) and write train/val/test .npz + meta.json."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    flows = generate_flows(n_flows, seed)
    rng = np.random.default_rng(seed + 1)
    perm = rng.permutation(len(flows))
    n_tr = int(split[0] * len(flows))
    n_va = int(split[1] * len(flows))
    parts = {"train": perm[:n_tr], "val": perm[n_tr:n_tr + n_va], "test": perm[n_tr + n_va:]}
    arrays = {k: stack_flows([flows[i] for i in idx]) for k, idx in parts.items()}
    stats = fit_normalizer(arrays["train"]["header"], arrays["train"]["length"])
    counts = {}
    for k, d in arrays.items():
        d["header"] = apply_normalizer(d["header"], stats).astype(np.float16)
        # padded positions must be exactly zero after normalization too
        pad = np.arange(L_MAX)[None, :] >= d["length"][:, None]
        d["header"][pad] = 0
        np.savez_compressed(out / f"{k}.npz", **d)
        counts[k] = np.bincount(d["label"], minlength=len(CLASSES)).tolist()
    meta = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "synthetic_v1",
        "seed": seed,
        "n_flows": n_flows,
        "fine_classes": CLASSES,
        "shared_classes": list(SHARED_CLASSES),
        "fine_to_shared": {c: c for c in CLASSES},
        "header_features": [f.name for f in HEADER_FEATURES],
        "normalization": stats,
        "class_counts": counts,
        "L_max": L_MAX,
        "bytes_per_packet": BYTES_PER_PACKET,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
