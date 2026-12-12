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


def iter_packets(path: str | Path, max_records: int | None = None) -> Iterator[PacketRecord]:
    """Yield IP / ARP packets of one capture in order; other frames are skipped silently.

    `max_records` stops after that many capture records: for a truncated file, pass the number of
    complete records from `capture_integrity` so nothing past the cut is parsed (dpkt reads a cut classic
    pcap tail as garbage and raises NeedData on a cut pcapng)."""
    import dpkt

    f, reader, link_type = _open(Path(path))
    n = 0
    try:
        for ts, buf in reader:
            if max_records is not None and n >= max_records:
                break
            n += 1
            rec = to_record(float(ts), buf, link_type)
            if rec is not None:
                yield rec
    except dpkt.NeedData:
        if max_records is None:
            raise
    finally:
        f.close()


def capture_time_range(path: str | Path) -> tuple[float, float]:
    """(min, max) packet timestamp of a capture. Classic pcap: reads only the 16-byte record headers
    and seeks over the frames (fast). pcapng: falls back to a full dpkt pass. Min/max, not first/last:
    some TON_IoT captures are not in time order."""
    import struct

    path = Path(path)
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic not in PCAP_MAGICS:
            lo = hi = None
            f2, reader, _ = _open(path)
            try:
                for ts, _buf in reader:
                    lo = ts if lo is None or ts < lo else lo
                    hi = ts if hi is None or ts > hi else hi
            finally:
                f2.close()
            return (float(lo or 0.0), float(hi or 0.0))
        endian = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        frac = 1e-9 if magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d") else 1e-6
        f.seek(24)
        rec = struct.Struct(endian + "IIII")
        lo = hi = None
        while True:
            h = f.read(16)
            if len(h) < 16:
                break
            sec, sub, incl, _orig = rec.unpack(h)
            ts = sec + sub * frac
            lo = ts if lo is None or ts < lo else lo
            hi = ts if hi is None or ts > hi else hi
            f.seek(incl, 1)
    return (float(lo or 0.0), float(hi or 0.0))


def capture_integrity(path: str | Path) -> tuple[bool, int, str]:
    """Walk every record (pcap) or block (pcapng) header without parsing frames.

    Returns (complete, records, detail). A browser download that stopped early still gets its final
    name; such files end mid-record (two TON_IoT downloads ended exactly on a 4 KiB boundary), and dpkt
    then raises NeedData deep inside a build. This finds them in seconds per GB."""
    import struct

    path = Path(path)
    size = path.stat().st_size
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic in PCAP_MAGICS:
            endian = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
            rec = struct.Struct(endian + "IIII")
            pos, n = 24, 0
            f.seek(24)
            while pos < size:
                h = f.read(16)
                if len(h) < 16:
                    return False, n, f"record header cut at byte {pos:,} ({size - pos} of 16 bytes)"
                incl = rec.unpack(h)[2]
                if incl > 0x40000:
                    return False, n, f"implausible record length {incl:,} at byte {pos:,}"
                if pos + 16 + incl > size:
                    return False, n, f"last record cut at byte {pos:,}: needs {incl}, {size - pos - 16} left"
                f.seek(incl, 1)
                pos += 16 + incl
                n += 1
            return True, n, "complete"
        if magic == PCAPNG_MAGIC:
            f.seek(8)
            bom = f.read(4)
            endian = "<" if bom == b"\x4d\x3c\x2b\x1a" else ">"
            hdr = struct.Struct(endian + "II")
            pos, n = 0, 0
            f.seek(0)
            while pos < size:
                h = f.read(8)
                if len(h) < 8:
                    return False, n, f"block header cut at byte {pos:,}"
                btype, blen = hdr.unpack(h)
                if blen < 12 or blen % 4:
                    return False, n, f"implausible block length {blen:,} at byte {pos:,}"
                if pos + blen > size:
                    return False, n, f"last block cut at byte {pos:,}: needs {blen:,}, {size - pos:,} left"
                f.seek(blen - 8, 1)
                pos += blen
                n += btype in (6, 3)  # enhanced / simple packet blocks
            return True, n, "complete"
    return False, 0, f"not a pcap/pcapng file (magic {magic!r})"


def read_capture(path: str | Path, limit: int | None = None) -> list[PacketRecord]:
    """Convenience for tests and notebooks: materialize up to `limit` packets."""
    out = []
    for rec in iter_packets(path):
        out.append(rec)
        if limit is not None and len(out) >= limit:
            break
    return out
