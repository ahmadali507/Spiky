"""Edge-IIoTset labelling: normal PCAPs -> Normal; attack PCAPs -> attacker<->victim flows only.

Layout (Kaggle archive, unzipped by scripts/data/download_raw.py):
    Edge-IIoTset dataset/Normal traffic/<sensor>/<sensor>.pcap          -> Normal
    Edge-IIoTset dataset/Attack traffic/<Attack name>.pcap (flat)        -> class from the file name

Why not the official CSVs: every row of an attack CSV carries the attack label, including the
background multicast / mDNS / IPv6 neighbour-discovery chatter that the same capture holds, so
"all ip.src_host values of the CSV" would label background traffic as attack.

Rules for an attack capture, pinned from the captures themselves (profile of all 14 attack pcaps,
12 Dec 2026; numbers below are packets in the first 1.5 M of each file):
* The attack traffic runs between the two testbed hosts 192.168.0.128 (MAC dc:a6:32:fb:69:b5) and
  192.168.0.170 (MAC d8:f2:ca:8e:17:69): e.g. HTTP flood 152k + 77k packets between them, SQL
  injection 26k + 25k, password 529k + 523k. 192.168.0.170 never appears in the 10 normal captures,
  and no normal capture has a .128 <-> .170 packet.
  -> an IP flow whose two endpoints are exactly {.128, .170} gets the capture's class.
* The UDP / ICMP / TCP-SYN floods forge their source IPs (1.3 M / 1.2 M / 0.9 M distinct sources):
  the frames carry the attacker's MAC (…17:69) and go to the victim 192.168.0.128.
  -> in a flood capture, a flow whose first packet comes from the attacker MAC with a source IP
     outside 192.168.0.0/24, to the victim, gets the capture's class. The attacker MAC alone is not
     enough: the same machine also owns 192.168.0.101, the host the sensors report to in normal traffic.
  The victim's replies to forged sources (ICMP unreachable backscatter) are dropped, not labelled.
* MITM (ARP spoofing + DNS): the capture holds 127 ARP frames from the attacker MAC and no DNS at all.
  -> an ARP flow is MITM iff one of its packets is sent by the attacker MAC and claims an IP the
     attacker does not own (sender IP not in {.170, .101}). The MITM class is therefore tiny.
* Everything else in an attack capture (multicast / broadcast / link-local chatter, other ARP, flows
  of other hosts) is DROPPED with a reason, never relabelled Normal (plan Section 2.3).
"""

from __future__ import annotations

import ipaddress
from pathlib import Path

from spiky.data.flows.builder import ClosedFlow
from spiky.data.labels.base import CaptureInfo
from spiky.data.pcap.reader import PROTO_ARP

FINE_CLASSES = [
    "Normal",
    "DDoS_UDP", "DDoS_ICMP", "DDoS_TCP", "DDoS_HTTP",
    "Port_Scanning", "OS_Fingerprinting", "Vulnerability_scanner",
    "SQL_injection", "XSS", "Uploading",
    "Password", "MITM", "Backdoor", "Ransomware",
]

ATTACK_PAIR = frozenset({"192.168.0.128", "192.168.0.170"})
VICTIM_IP = "192.168.0.128"
ATTACKER_MAC = "d8:f2:ca:8e:17:69"
ATTACKER_OWN_IPS = frozenset({"192.168.0.170", "192.168.0.101"})
TESTBED_NET = ipaddress.ip_network("192.168.0.0/24")
FLOODS = frozenset({"DDoS_UDP", "DDoS_ICMP", "DDoS_TCP"})

# attack pcap file name (lower case, contains) -> fine class; checked in order, first match wins
ATTACK_FILES: list[tuple[str, str]] = [
    ("backdoor", "Backdoor"),
    ("ddos http", "DDoS_HTTP"), ("ddos icmp", "DDoS_ICMP"), ("ddos tcp syn", "DDoS_TCP"), ("ddos udp", "DDoS_UDP"),
    ("mitm", "MITM"),
    ("os fingerprinting", "OS_Fingerprinting"),
    ("password", "Password"),
    ("port scanning", "Port_Scanning"),
    ("ransomware", "Ransomware"),
    ("sql injection", "SQL_injection"),
    ("uploading", "Uploading"),
    ("vulnerability scanner", "Vulnerability_scanner"),
    ("xss", "XSS"),
]


def class_of_capture(pcap: Path) -> str:
    """Fine class of one capture from its place in the archive (raises on an unknown file)."""
    parts = [p.lower() for p in pcap.parts]
    if any(p == "normal traffic" for p in parts):
        return "Normal"
    if any(p == "attack traffic" for p in parts):
        name = pcap.stem.lower().replace("_", " ")
        for needle, cls in ATTACK_FILES:
            if needle in name:
                return cls
    raise KeyError(f"{pcap}: not under 'Normal traffic' or 'Attack traffic', or an unknown attack file name; "
                   f"add it to ATTACK_FILES in spiky/data/labels/edge_iiotset.py")


def captures(raw_dir: str | Path) -> list[CaptureInfo]:
    """Every PCAP under data/raw/edge_iiotset with its capture label (normal first, then attacks)."""
    raw = Path(raw_dir)
    out = [CaptureInfo(path=p, dataset="edge_iiotset", capture_label=class_of_capture(p),
                       attacker_hosts=frozenset() if class_of_capture(p) == "Normal" else ATTACK_PAIR)
           for p in sorted(raw.rglob("*.pcap"))]
    return sorted(out, key=lambda c: (c.capture_label != "Normal", str(c.path)))


def attacker_ips_from_csv(csv_path: str | Path, column: str = "ip.src_host") -> frozenset[str]:
    """Distinct non-empty `ip.src_host` values of an attack CSV. Kept for inspection only: the CSVs
    label background chatter as attack too, so this is NOT the labelling rule (see module docstring)."""
    import polars as pl

    df = pl.scan_csv(str(csv_path), infer_schema_length=0, ignore_errors=True).select(pl.col(column)).collect()
    vals = df[column].drop_nulls().unique().to_list()
    return frozenset(str(v) for v in vals if str(v).strip() not in ("", "0", "0.0.0.0"))


def _ip(host: str):
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def is_background(host: str) -> bool:
    """Multicast, broadcast, unspecified or link-local addresses: host chatter, never attack evidence."""
    a = _ip(host)
    if a is None:
        return False
    return a.is_multicast or a.is_unspecified or a.is_link_local or str(a) == "255.255.255.255"


def arp_sender_ip(l3: bytes) -> str | None:
    """Sender protocol address of an Ethernet/IPv4 ARP packet (bytes 14..18 of the ARP header)."""
    return ".".join(str(b) for b in l3[14:18]) if len(l3) >= 18 else None


class EdgeIIoTLabeler:
    fine_classes = FINE_CLASSES

    def label(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        cls = capture.capture_label
        if cls is None:
            raise ValueError(f"{capture.name}: capture_label is required")
        if cls == "Normal":
            return "Normal", "benign capture"
        a, b = flow.endpoints
        if flow.key[0] == PROTO_ARP:
            if cls == "MITM" and any(p.src_mac == ATTACKER_MAC and arp_sender_ip(p.l3) not in ATTACKER_OWN_IPS
                                     for p in flow.packets):
                return cls, "arp spoofing (attacker MAC claims a foreign IP)"
            return None, "arp, not spoofing"
        if is_background(a) or is_background(b):
            return None, "background (multicast / broadcast / link-local)"
        if {a, b} == ATTACK_PAIR:
            return cls, "attacker <-> victim"
        if cls in FLOODS:
            p0 = flow.packets[0]
            src = _ip(p0.src)
            if (p0.src_mac == ATTACKER_MAC and p0.dst == VICTIM_IP and src is not None
                    and src.version == 4 and src not in TESTBED_NET):
                return cls, "spoofed flood source (attacker MAC -> victim)"
        return None, "no attacker <-> victim endpoint"


def build_labeler() -> EdgeIIoTLabeler:
    return EdgeIIoTLabeler()
