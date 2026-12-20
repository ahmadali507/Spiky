"""Scenario files: a timeline of real Edge-IIoTset packets with their ground truth.

A scenario is one gzip-compressed JSON file. Every packet carries the fields of
`spiky.data.pcap.reader.PacketRecord` (addresses already mapped onto the simulated network), the first
bytes of its IP header (what the model's byte input is cut from) and the start of its transport payload
(what the rule-based detector inspects). Ground truth is kept apart from what the detectors see:

    flow     scenario flow id (one flow of the training pipeline's flow builder)
    label    model class index of the flow (0 = Normal)
    split    train | val | test: the split of the flow's sequence in the training build. Numbers that
             are reported as results use the test flows only.
"""

from __future__ import annotations

import base64
import gzip
import json
from dataclasses import dataclass, field
from pathlib import Path

from spiky.data.pcap.reader import PacketRecord

FORMAT_VERSION = 1
L3_KEEP = 96            # bytes of the IP / ARP header kept (the model reads the first 64)
PAYLOAD_KEEP = 600      # bytes of transport payload kept for the rule engine (an HTTP request head)
_FIELDS = ("ts", "wire_len", "src_mac", "dst_mac", "proto", "src", "dst", "sport", "dport", "ip_hdr_len",
           "ttl", "tcp_flags", "tcp_window", "payload_len", "arp_opcode")


@dataclass(slots=True)
class SimPacket:
    rec: PacketRecord
    payload: bytes          # start of the transport payload (b"" if none)
    flow: int               # ground truth: scenario flow id
    label: int              # ground truth: class index
    test: bool              # ground truth: the flow's sequence is in the test split


@dataclass
class Scenario:
    name: str
    title: str
    description: str
    class_names: list[str]
    packets: list[SimPacket]
    flows: dict[int, dict]                          # flow id -> {label, split, capture, component}
    phases: list[dict] = field(default_factory=list)   # [{name, t0, t1, classes}] for the timeline
    meta: dict = field(default_factory=dict)

    @property
    def duration(self) -> float:
        return self.packets[-1].rec.ts if self.packets else 0.0

    def summary(self) -> dict:
        per_class: dict[str, dict] = {}
        for f in self.flows.values():
            d = per_class.setdefault(self.class_names[f["label"]], {"flows": 0, "test_flows": 0})
            d["flows"] += 1
            d["test_flows"] += f["split"] == "test"
        return {"name": self.name, "title": self.title, "packets": len(self.packets), "flows": len(self.flows),
                "duration_s": round(self.duration, 1), "per_class": per_class}


def payload_of(rec: PacketRecord) -> bytes:
    """Start of the transport payload of a freshly parsed record (its `l3` still holds the whole packet)."""
    if rec.proto not in ("tcp", "udp") or rec.payload_len <= 0 or rec.payload_len > len(rec.l3):
        return b""
    return rec.l3[len(rec.l3) - rec.payload_len:][:PAYLOAD_KEEP]


def save(sc: Scenario, path: Path) -> Path:
    rows = []
    for sp in sc.packets:
        r = sp.rec
        rows.append([round(r.ts, 6), *(getattr(r, f) for f in _FIELDS[1:]),
                     base64.b64encode(r.l3[:L3_KEEP]).decode(), base64.b64encode(sp.payload).decode(), sp.flow])
    doc = {"format": FORMAT_VERSION, "name": sc.name, "title": sc.title, "description": sc.description,
           "class_names": sc.class_names, "phases": sc.phases, "meta": sc.meta,
           "flows": {str(k): v for k, v in sc.flows.items()}, "fields": [*_FIELDS, "l3", "payload", "flow"],
           "packets": rows}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, separators=(",", ":"))
    return path


def load(path: Path) -> Scenario:
    with gzip.open(Path(path), "rt", encoding="utf-8") as f:
        doc = json.load(f)
    assert doc["format"] == FORMAT_VERSION, f"{path}: scenario format {doc['format']}, expected {FORMAT_VERSION}"
    flows = {int(k): v for k, v in doc["flows"].items()}
    n = len(_FIELDS)
    packets = []
    for row in doc["packets"]:
        rec = PacketRecord(**dict(zip(_FIELDS, row[:n], strict=True)), l3=base64.b64decode(row[n]))
        fl = flows[row[n + 2]]
        packets.append(SimPacket(rec, base64.b64decode(row[n + 1]), row[n + 2], fl["label"], fl["split"] == "test"))
    return Scenario(doc["name"], doc["title"], doc["description"], doc["class_names"], packets, flows,
                    doc.get("phases", []), doc.get("meta", {}))


def available(directory: Path) -> list[Path]:
    return sorted(Path(directory).glob("*.json.gz"))
