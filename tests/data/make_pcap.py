"""Write a tiny deterministic pcap with dpkt for the pipeline tests (no binary fixtures in git)."""

from __future__ import annotations

from pathlib import Path


def write_test_pcap(path: Path) -> dict:
    import dpkt

    def eth(ip_pkt, src="aa:aa:aa:aa:aa:01", dst="aa:aa:aa:aa:aa:02"):
        e = dpkt.ethernet.Ethernet(src=bytes.fromhex(src.replace(":", "")), dst=bytes.fromhex(dst.replace(":", "")))
        e.data = ip_pkt
        return e

    def tcp(src, dst, sport, dport, flags, payload=b"", win=1024, ttl=64):
        t = dpkt.tcp.TCP(sport=sport, dport=dport, flags=flags, win=win, seq=12345, ack=678)
        t.data = payload
        ip = dpkt.ip.IP(src=bytes(map(int, src.split("."))), dst=bytes(map(int, dst.split("."))), p=dpkt.ip.IP_PROTO_TCP,
                        ttl=ttl, id=4242)
        ip.data = t
        ip.len = len(ip)
        return eth(ip)

    def udp(src, dst, sport, dport, payload=b""):
        u = dpkt.udp.UDP(sport=sport, dport=dport)
        u.data = payload
        u.ulen = len(u)
        ip = dpkt.ip.IP(src=bytes(map(int, src.split("."))), dst=bytes(map(int, dst.split("."))), p=dpkt.ip.IP_PROTO_UDP,
                        ttl=128, id=7)
        ip.data = u
        ip.len = len(ip)
        return eth(ip)

    def arp(op, sha, spa, tha, tpa):
        a = dpkt.arp.ARP(op=op, sha=bytes.fromhex(sha.replace(":", "")), spa=bytes(map(int, spa.split("."))),
                         tha=bytes.fromhex(tha.replace(":", "")), tpa=bytes(map(int, tpa.split("."))))
        e = dpkt.ethernet.Ethernet(src=a.sha, dst=b"\xff" * 6, type=dpkt.ethernet.ETH_TYPE_ARP)
        e.data = a
        return e

    S, D = "10.0.0.5", "10.0.0.80"
    frames = [
        # flow A: TCP handshake + data + FIN (client 10.0.0.5:40000 -> server :80)
        (0.000, tcp(S, D, 40000, 80, dpkt.tcp.TH_SYN)),
        (0.010, tcp(D, S, 80, 40000, dpkt.tcp.TH_SYN | dpkt.tcp.TH_ACK)),
        (0.020, tcp(S, D, 40000, 80, dpkt.tcp.TH_ACK)),
        (0.030, tcp(S, D, 40000, 80, dpkt.tcp.TH_PUSH | dpkt.tcp.TH_ACK, b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")),
        (0.040, tcp(D, S, 80, 40000, dpkt.tcp.TH_ACK, b"HTTP/1.1 200 OK\r\n")),
        (0.050, tcp(S, D, 40000, 80, dpkt.tcp.TH_FIN | dpkt.tcp.TH_ACK)),
        # flow B: single UDP packet to DNS
        (0.100, udp(S, "10.0.0.53", 50000, 53, b"\x12\x34\x01\x00")),
        # flow C: two ARP replies (spoofing-like), MAC pair key
        (0.200, arp(dpkt.arp.ARP_OP_REPLY, "aa:aa:aa:aa:aa:09", "10.0.0.1", "aa:aa:aa:aa:aa:01", S)),
        (0.300, arp(dpkt.arp.ARP_OP_REPLY, "aa:aa:aa:aa:aa:09", "10.0.0.1", "aa:aa:aa:aa:aa:01", S)),
        # flow A again, after the FIN closed it: a new SYN on the same 5-tuple
        (0.400, tcp(S, D, 40000, 80, dpkt.tcp.TH_SYN)),
        # flow D: UDP that goes idle > 120 s then resumes -> two flows
        (1.000, udp(S, "10.0.0.9", 50001, 1883, b"mqtt")),
        (200.0, udp(S, "10.0.0.9", 50001, 1883, b"mqtt")),
    ]
    with open(path, "wb") as f:
        w = dpkt.pcap.Writer(f)
        for ts, fr in frames:
            w.writepkt(bytes(fr), ts=ts)
    return {"n_frames": len(frames), "client": S, "server": D}
