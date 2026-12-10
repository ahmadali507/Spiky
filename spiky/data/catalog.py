"""Where each dataset comes from and how its raw files are laid out (plan Section 2.1).

The build script reads `configs/data/<dataset>.yaml`; this module is the human-readable
companion and the single place that records attacker-host conventions.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    role: str
    source: str
    download: str
    raw_layout: str
    labelling: str
    attacker_hint: str = ""
    notes: tuple[str, ...] = field(default_factory=tuple)


CATALOG: dict[str, DatasetSpec] = {
    "edge_iiotset": DatasetSpec(
        name="edge_iiotset",
        role="secondary, first prototype (Phase 1 weeks 1-2)",
        source="IEEE DataPort (zip 1.48 GB) or Kaggle "
               "mohamedamineferrag/edgeiiotset-cyber-security-dataset-of-iot-iiot",
        download="everything; check the uncompressed size after unzipping (the plan's ~12 GB is unconfirmed)",
        raw_layout="data/raw/edge_iiotset/Normal/<sensor>/{*.csv,*.pcap}; "
                   "data/raw/edge_iiotset/Attack/<attack>/{*.csv,*.pcap}",
        labelling="normal PCAPs -> normal; attack PCAPs: attacker IPs from ip.src_host in the matching CSV, "
                  "label only flows involving them, drop the rest",
        attacker_hint="per-attack CSV column ip.src_host",
    ),
    "ton_iot": DatasetSpec(
        name="ton_iot",
        role="secondary (Phase 1 weeks 2-3)",
        source="research.unsw.edu.au/projects/toniot-datasets",
        download="'1 Raw datasets' network PCAPs + '2 Processed' network CSV (labels); ignore Windows/Linux host files",
        raw_layout="data/raw/ton_iot/pcap/*.pcap; data/raw/ton_iot/processed/*.csv",
        labelling="join each flow to the processed network CSV on 5-tuple and start time (+-1 s); "
                  "fall back to the attacker IP range + ground-truth event timestamps only when no row matches",
        attacker_hint="Kali hosts 192.168.159.30-39",
        notes=("target match rate > 90% of flows; report confusion between join label and IP-range label",),
    ),
    "cic_iot2023": DatasetSpec(
        name="cic_iot2023",
        role="primary (Phase 1 weeks 2-4; start the download on day 1)",
        source="unb.ca/cic/datasets/iotdataset-2023.html -> cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/",
        download="3-5 PCAP chunks (10 MB each) per attack class + benign (~20-40 GB); expand only short classes",
        raw_layout="data/raw/cic_iot2023/PCAP/<Attack family>/<attack>/*.pcap; data/raw/cic_iot2023/CSV/...",
        labelling="whole capture = that attack; attacker hosts = the Raspberry Pi attackers (MAC/IP from the device "
                  "list) confirmed as top talkers absent from the benign capture; label a flow only if an attacker "
                  "is an endpoint, drop the rest; benign flows only from the benign capture",
        attacker_hint="7 Raspberry Pi attackers; device list in the dataset's Supplementary folder",
        notes=("confirm the exact class strings against the CSV label column before freezing the taxonomy map",),
    ),
}


def describe(name: str) -> str:
    s = CATALOG[name]
    lines = [f"{s.name} ({s.role})", f"  source:     {s.source}", f"  download:   {s.download}",
             f"  raw layout: {s.raw_layout}", f"  labelling:  {s.labelling}"]
    if s.attacker_hint:
        lines.append(f"  attackers:  {s.attacker_hint}")
    lines += [f"  note:       {n}" for n in s.notes]
    return "\n".join(lines)
