"""Streaming PCAP reader built on dpkt (the parser CIC itself used; plan Section 2.2).

`iter_packets(path)` yields one `PacketRecord` per IPv4 / IPv6 / ARP packet, in capture order,
without loading the file into memory. Everything the flow builder and the feature extractor
need is on the record, so no later stage touches dpkt objects.

Owner: Person A. Run one process per PCAP chunk (plan 2.2); this module is single-file.
"""

from __future__ import annotations

import socket
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

PCAP_MAGICS = {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d"}
PCAPNG_MAGIC = b"\x0a\x0d\x0d\x0a"

PROTO_TCP, PROTO_UDP, PROTO_ICMP, PROTO_ARP, PROTO_OTHER = "tcp", "udp", "icmp", "arp", "other"


@dataclass(slots=True)
class PacketRecord:
    """One parsed packet. Addresses stay here for flow keys and labels; they never reach the model."""

    ts: float                  # capture timestamp, seconds
    wire_len: int              # frame length on the wire
    src_mac: str
    dst_mac: str
    proto: str                 # tcp | udp | icmp | arp | other
    src: str                   # IP address, or MAC for ARP
    dst: str
    sport: int = 0
    dport: int = 0
    ip_hdr_len: int = 0        # bytes; 0 for ARP
    ttl: int = 0               # 0 for ARP
    tcp_flags: int = 0         # raw 6-bit flag field (FIN=1, SYN=2, RST=4, PSH=8, ACK=16, URG=32)
    tcp_window: int = 0
    payload_len: int = 0       # transport payload bytes (ARP: 0)
    arp_opcode: int = 0
    l3: bytes = b""            # raw bytes from the start of the IP / ARP header (unmasked)

    @property
    def endpoints(self) -> tuple[str, str]:
        return self.src, self.dst


def _mac(b: bytes) -> str:
    return ":".join(f"{x:02x}" for x in b)


def _ip(b: bytes) -> str:
    return socket.inet_ntop(socket.AF_INET6 if len(b) == 16 else socket.AF_INET, b)


def _open(path: Path):
    """Return (dpkt reader, link type) for a .pcap or .pcapng file."""
    import dpkt

    f = open(path, "rb")  # noqa: SIM115 (closed by the generator)
    magic = f.read(4)
    f.seek(0)
    if magic == PCAPNG_MAGIC:
        reader = dpkt.pcapng.Reader(f)
    elif magic in PCAP_MAGICS:
        reader = dpkt.pcap.Reader(f)
    else:
        f.close()
        raise ValueError(f"{path}: not a pcap/pcapng file (magic {magic!r})")
    return f, reader, reader.datalink()


def _parse(buf: bytes, link_type: int):
    """Return the L3 object (IP / IP6 / ARP) and the Ethernet frame (or None for raw IP links)."""
    import dpkt

    if link_type == dpkt.pcap.DLT_EN10MB:
        eth = dpkt.ethernet.Ethernet(buf)
        return eth.data, eth
    if link_type == dpkt.pcap.DLT_LINUX_SLL:
        sll = dpkt.sll.SLL(buf)
        return sll.data, None
    if link_type in (dpkt.pcap.DLT_RAW, 101, 228, 229):
        return dpkt.ip.IP(buf) if buf[:1] >= b"\x40" and buf[:1] < b"\x50" else dpkt.ip6.IP6(buf), None
    raise ValueError(f"unsupported link type {link_type}")


def to_record(ts: float, buf: bytes, link_type: int) -> PacketRecord | None:
    """Parse one frame; returns None for frames that are neither IP nor ARP (or are malformed)."""
    import dpkt

    try:
        l3, eth = _parse(buf, link_type)
    except (dpkt.UnpackError, ValueError, IndexError):
        return None
    src_mac = _mac(eth.src) if eth is not None else ""
    dst_mac = _mac(eth.dst) if eth is not None else ""

    if isinstance(l3, dpkt.arp.ARP):
        return PacketRecord(ts=ts, wire_len=len(buf), src_mac=src_mac, dst_mac=dst_mac, proto=PROTO_ARP,
                            src=src_mac or _mac(l3.sha), dst=dst_mac or _mac(l3.tha),
                            arp_opcode=int(l3.op), l3=bytes(l3))
    if isinstance(l3, dpkt.ip.IP):
        ip_hdr_len, ttl, l4 = l3.hl * 4, int(l3.ttl), l3.data
    elif isinstance(l3, dpkt.ip6.IP6):
        ip_hdr_len, ttl, l4 = 40, int(l3.hlim), l3.data
    else:
        return None

    rec = PacketRecord(ts=ts, wire_len=len(buf), src_mac=src_mac, dst_mac=dst_mac, proto=PROTO_OTHER,
                       src=_ip(l3.src), dst=_ip(l3.dst), ip_hdr_len=ip_hdr_len, ttl=ttl, l3=bytes(l3))
    if isinstance(l4, dpkt.tcp.TCP):
        rec.proto, rec.sport, rec.dport = PROTO_TCP, int(l4.sport), int(l4.dport)
        rec.tcp_flags, rec.tcp_window = int(l4.flags) & 0x3F, int(l4.win)
        rec.payload_len = len(l4.data)
    elif isinstance(l4, dpkt.udp.UDP):
        rec.proto, rec.sport, rec.dport, rec.payload_len = PROTO_UDP, int(l4.sport), int(l4.dport), len(l4.data)
    elif isinstance(l4, (dpkt.icmp.ICMP, dpkt.icmp6.ICMP6)):
        rec.proto, rec.payload_len = PROTO_ICMP, len(bytes(l4.data)) if l4.data else 0
    else:
        rec.payload_len = len(bytes(l4)) if l4 else 0
    return rec


def iter_packets(path: str | Path) -> Iterator[PacketRecord]:
    """Yield IP / ARP packets of one capture in order; other frames are skipped silently."""
    f, reader, link_type = _open(Path(path))
    try:
        for ts, buf in reader:
            rec = to_record(float(ts), buf, link_type)
            if rec is not None:
                yield rec
    finally:
        f.close()


def read_capture(path: str | Path, limit: int | None = None) -> list[PacketRecord]:
    """Convenience for tests and notebooks: materialize up to `limit` packets."""
    out = []
    for rec in iter_packets(path):
        out.append(rec)
        if limit is not None and len(out) >= limit:
            break
    return out
