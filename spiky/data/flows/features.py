"""Per-packet input exactly as the data contract specifies (plan Section 2.5).

`packet_features` -> the 19 raw header features (normalization happens later, on train stats).
`masked_bytes`    -> the first 64 bytes from the IP / ARP header start with identifier fields
                     zeroed (IP ID, checksums, addresses, ports, TCP seq/ack, ARP MAC/IP).
`flow_arrays`     -> (L, 19) float32 + (L, 64) uint8 + length + flow_len for one ClosedFlow.

The synthetic generator (`spiky/data/synthetic.py`) zeroes the same fields when it *builds*
packets, so the two paths produce byte-identical layouts. `tests/test_pipeline.py` pins this.
"""

from __future__ import annotations

import math

import numpy as np

from spiky.data.contract import BYTES_PER_PACKET, HEADER_INDEX, N_HEADER
from spiky.data.flows.builder import ClosedFlow
from spiky.data.pcap.reader import PROTO_ARP, PROTO_ICMP, PROTO_TCP, PROTO_UDP, PacketRecord

H = HEADER_INDEX
IAT_EPS = 1e-6

WEB_PORTS = {80, 443, 8080, 8443}
DNS_PORTS = {53}
SSH_PORTS = {22, 23}
MAIL_PORTS = {25, 110, 143, 465, 587, 993, 995}
IOT_PORTS = {1883, 8883, 502, 5683, 5020}
DP_NONE, DP_WEB, DP_DNS, DP_SSH, DP_MAIL, DP_IOT, DP_OTHER, DP_EPHEMERAL = range(8)


def dport_class(port: int, proto: str) -> int:
    """Destination-port bucket (contract feature 18). Ports as raw numbers never reach the model."""
    if proto not in (PROTO_TCP, PROTO_UDP):
        return DP_NONE
    if port in WEB_PORTS:
        return DP_WEB
    if port in DNS_PORTS:
        return DP_DNS
    if port in SSH_PORTS:
        return DP_SSH
    if port in MAIL_PORTS:
        return DP_MAIL
    if port in IOT_PORTS:
        return DP_IOT
    return DP_OTHER if port < 1024 else DP_EPHEMERAL


def packet_features(p: PacketRecord, prev_ts: float | None, first_src: str) -> np.ndarray:
    """Raw (un-normalized) 19-feature vector for one packet."""
    h = np.zeros(N_HEADER, dtype=np.float32)
    h[H["pkt_len"]] = p.wire_len
    h[H["log_iat"]] = 0.0 if prev_ts is None else math.log(IAT_EPS + max(p.ts - prev_ts, 0.0))
    src = p.src if p.proto != PROTO_ARP else (p.src_mac or p.src)
    h[H["direction"]] = 1.0 if src == first_src else 0.0
    h[H["ip_hdr_len"]] = p.ip_hdr_len
    h[H["ttl"]] = p.ttl
    proto_col = {PROTO_TCP: "proto_tcp", PROTO_UDP: "proto_udp", PROTO_ICMP: "proto_icmp",
                 PROTO_ARP: "proto_arp"}.get(p.proto, "proto_other")
    h[H[proto_col]] = 1.0
    if p.proto == PROTO_TCP:
        h[H["tcp_window"]] = p.tcp_window
        for bit, name in ((0x01, "flag_fin"), (0x02, "flag_syn"), (0x04, "flag_rst"),
                          (0x08, "flag_psh"), (0x10, "flag_ack"), (0x20, "flag_urg")):
            h[H[name]] = 1.0 if p.tcp_flags & bit else 0.0
    h[H["payload_len"]] = p.payload_len
    h[H["dport_class"]] = dport_class(p.dport, p.proto)
    return h


def masked_bytes(p: PacketRecord) -> np.ndarray:
    """First 64 bytes from the IP / ARP header start, identifier fields zeroed, zero-padded."""
    b = bytearray(p.l3[:BYTES_PER_PACKET])
    n = len(b)

    def zero(lo: int, hi: int) -> None:
        if lo < n:
            b[lo:min(hi, n)] = bytes(min(hi, n) - lo)

    if p.proto == PROTO_ARP:
        zero(8, 14)    # sender MAC
        zero(14, 18)   # sender IP
        zero(18, 24)   # target MAC
        zero(24, 28)   # target IP
    else:
        v = b[0] >> 4 if n else 4
        if v == 4:
            zero(4, 6)     # IP ID
            zero(10, 12)   # IP checksum
            zero(12, 20)   # src, dst
            off = p.ip_hdr_len or 20
        else:              # IPv6: addresses
            zero(8, 40)
            off = 40
        if p.proto == PROTO_TCP:
            zero(off, off + 4)         # ports
            zero(off + 4, off + 12)    # seq, ack
            zero(off + 16, off + 18)   # checksum
        elif p.proto == PROTO_UDP:
            zero(off, off + 4)         # ports
            zero(off + 6, off + 8)     # checksum
        elif p.proto == PROTO_ICMP:
            zero(off + 2, off + 4)     # checksum
    out = np.zeros(BYTES_PER_PACKET, dtype=np.uint8)
    out[:n] = np.frombuffer(bytes(b), dtype=np.uint8)
    return out


def flow_arrays(flow: ClosedFlow) -> dict[str, np.ndarray | int]:
    """Contract tensors for one flow (header is raw; normalize per split later)."""
    L = flow.length
    header = np.zeros((L, N_HEADER), dtype=np.float32)
    raw = np.zeros((L, BYTES_PER_PACKET), dtype=np.uint8)
    prev = None
    for t, p in enumerate(flow.packets):
        header[t] = packet_features(p, prev, flow.first_src)
        raw[t] = masked_bytes(p)
        prev = p.ts
    return {"header": header, "raw_bytes": raw, "length": L, "flow_len": flow.flow_len}
