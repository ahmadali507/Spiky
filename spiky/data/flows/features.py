"""Per-packet input exactly as the data contract specifies (plan Section 2.5).

`packet_features` -> the 19 raw header features (normalization happens later, on train stats).
`masked_bytes`    -> the first 64 bytes from the IP / ARP header start with identifier fields
                     zeroed (IP ID, checksums, addresses, ports, TCP seq/ack, ARP MAC/IP, host
                     clocks and counters) and the testbed-OS fields TTL and TCP window (schema v2).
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


DNS_LIKE_PORTS = {53, 5353, 5355}           # DNS, mDNS, LLMNR: the first 2 payload bytes are a transaction ID
IPPROTO_ICMP, IPPROTO_TCP, IPPROTO_UDP, IPPROTO_ICMPV6 = 1, 6, 17, 58
IPV6_EXT = {0, 43, 44, 51, 60}              # hop-by-hop, routing, fragment, AH, destination options
ICMP4_ID_SEQ = {0, 8, 13, 14, 15, 16, 17, 18}   # echo / timestamp / info / address-mask: identifier + sequence
ICMP4_TIMESTAMPS = {13, 14}                 # originate / receive / transmit timestamps follow id and seq
ICMP4_ERRORS = {3, 4, 5, 11, 12}            # carry the offending datagram's IP header + 8 bytes after byte 8
ICMP6_ECHO = {128, 129}
ICMP6_ERRORS = {1, 2, 3, 4}
TCP_OPT_TIMESTAMP = 8


class _Mask:
    """Zeroes byte ranges of one packet's 64-byte window (ranges past the window are ignored)."""

    def __init__(self, b: bytearray):
        self.b, self.n = b, len(b)

    def zero(self, lo: int, hi: int) -> None:
        hi = min(hi, self.n)
        if lo < hi:
            self.b[lo:hi] = bytes(hi - lo)

    def byte(self, i: int) -> int | None:
        return self.b[i] if 0 <= i < self.n else None

    def ip(self, base: int) -> tuple[int, int | None]:
        """Mask the IPv4/IPv6 header at `base`; return (transport offset, transport protocol or None).
        IPv6 extension headers are walked, so the transport masks land on the transport header."""
        first = self.byte(base)
        if first is None:
            return self.n, None
        v = first >> 4
        if v == 4:
            ihl = max((first & 0x0F) * 4, 20)
            self.zero(base + 4, base + 6)        # IP ID
            self.zero(base + 8, base + 9)        # TTL (shortcut; header feature 4)
            self.zero(base + 10, base + 12)      # header checksum
            self.zero(base + 12, base + 20)      # src, dst
            self.zero(base + 20, base + ihl)     # options (record-route / timestamp carry addresses, clocks)
            return base + ihl, self.byte(base + 9)
        if v == 6:
            if base + 1 < self.n:
                self.b[base + 1] &= 0xF0         # flow label, high 4 bits
            self.zero(base + 2, base + 4)        # flow label, low 16 bits
            self.zero(base + 7, base + 8)        # hop limit (shortcut)
            self.zero(base + 8, base + 40)       # src, dst
            nh, off = self.byte(base + 6), base + 40
            while nh in IPV6_EXT:
                nxt, ln = self.byte(off), self.byte(off + 1)
                if nxt is None or ln is None:
                    return self.n, None          # chain runs past the window: nothing more to mask in it
                size = 8 if nh == 44 else (ln + 2) * 4 if nh == 51 else (ln + 1) * 8
                self.zero(off + 2, off + size)   # extension bodies (routing headers hold addresses)
                nh, off = nxt, off + size
            return off, nh
        self.zero(base, self.n)                  # not IP: nothing in it is known to be safe
        return self.n, None

    def transport(self, off: int, proto: int | None, sport: int = 0, dport: int = 0, inner: bool = False) -> None:
        if proto == IPPROTO_TCP:
            self.zero(off, off + 4)              # ports
            self.zero(off + 4, off + 12)         # seq, ack
            self.zero(off + 14, off + 16)        # window (shortcut; header feature 10)
            self.zero(off + 16, off + 18)        # checksum
            doff = self.byte(off + 12)
            if doff is not None:
                self._tcp_timestamps(off, off + 4 * (doff >> 4))
        elif proto == IPPROTO_UDP:
            self.zero(off, off + 4)              # ports
            self.zero(off + 6, off + 8)          # checksum
            if not inner and (sport in DNS_LIKE_PORTS or dport in DNS_LIKE_PORTS):
                self.zero(off + 8, off + 10)     # DNS transaction ID
        elif proto in (IPPROTO_ICMP, IPPROTO_ICMPV6):
            self.icmp(off, v6=proto == IPPROTO_ICMPV6, inner=inner)
        elif proto is not None:
            self.zero(off, self.n)               # other transports (GRE, ESP, SCTP...): unknown layout

    def icmp(self, off: int, v6: bool, inner: bool) -> None:
        t = self.byte(off)
        self.zero(off + 2, off + 4)              # checksum
        if t is None:
            return
        if (not v6 and t in ICMP4_ID_SEQ) or (v6 and t in ICMP6_ECHO):
            self.zero(off + 4, off + 8)          # identifier, sequence number
            if not v6 and t in ICMP4_TIMESTAMPS:
                self.zero(off + 8, off + 20)     # timestamps
        elif (not v6 and t in ICMP4_ERRORS) or (v6 and t in ICMP6_ERRORS):
            self.zero(off + 4, off + 8)          # unused / gateway address (redirect) / MTU / pointer
            if inner:
                self.zero(off + 8, self.n)       # an error inside an error: drop it whole
                return
            ioff, iproto = self.ip(off + 8)      # the offending datagram: same masks as the outer packet
            self.transport(ioff, iproto, inner=True)
        else:
            self.zero(off + 4, self.n)           # router / neighbour discovery, MLD, ...: addresses and MACs

    def _tcp_timestamps(self, off: int, hdr_end: int) -> None:
        """Zero the TSval/TSecr of a TCP timestamp option (kind 8); other options stay. Stays inside the
        TCP header: a malformed length never reaches the payload."""
        i, end = off + 20, min(hdr_end, self.n)
        while i < end:
            kind = self.b[i]
            if kind == 0:
                return
            if kind == 1:
                i += 1
                continue
            if i + 1 >= end:
                return
            length = self.b[i + 1]
            if length < 2:
                return
            if kind == TCP_OPT_TIMESTAMP:
                self.zero(i + 2, min(i + length, end))
            i += length


def masked_bytes(p: PacketRecord) -> np.ndarray:
    """First 64 bytes from the IP / ARP header start, identifier fields zeroed, zero-padded.

    Zeroed (schema v2, ADR 0007): addresses, ports, IP ID, checksums, TCP seq/ack, IPv4 options, IPv6 flow
    label and extension-header bodies, ARP MAC/IP fields; host clocks and counters (TCP timestamp option
    values, ICMP echo id/seq and timestamps, DNS transaction IDs); the testbed-OS fields TTL / hop limit and
    TCP window (header features 4 and 10 keep them, where `mask_shortcut_features` can drop them); inside an
    ICMP error, the offending datagram gets the same masks; ICMP types that carry addresses (router and
    neighbour discovery, MLD) keep only type and code; non-IP, non-ARP frames are zeroed whole. Offsets come
    from the bytes (IHL, the IPv6 extension chain), not from the parser's view of the packet."""
    b = bytearray(p.l3[:BYTES_PER_PACKET])
    m = _Mask(b)
    if p.proto == PROTO_ARP:
        m.zero(8, 14)    # sender MAC
        m.zero(14, 18)   # sender IP
        m.zero(18, 24)   # target MAC
        m.zero(24, 28)   # target IP
    else:
        off, proto = m.ip(0)
        m.transport(off, proto, p.sport, p.dport)
    out = np.zeros(BYTES_PER_PACKET, dtype=np.uint8)
    out[: len(b)] = np.frombuffer(bytes(b), dtype=np.uint8)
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
