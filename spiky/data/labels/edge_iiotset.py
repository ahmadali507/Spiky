"""Edge-IIoTset labelling: normal PCAPs -> normal; attack PCAPs -> attacker IPs from the matching CSV.

Owner: Person A. `attacker_ips_from_csv` is implemented; `captures()` lists the raw folder and
is where the folder-name -> fine-class convention is pinned once the archive layout is confirmed.
"""

from __future__ import annotations

from pathlib import Path

from spiky.data.labels.attacker_host import AttackerHostLabeler
from spiky.data.labels.base import CaptureInfo

FINE_CLASSES = [
    "Normal",
    "DDoS_UDP", "DDoS_ICMP", "DDoS_TCP", "DDoS_HTTP",
    "Port_Scanning", "OS_Fingerprinting", "Vulnerability_scanner",
    "SQL_injection", "XSS", "Uploading",
    "Password", "MITM", "Backdoor", "Ransomware",
]


def attacker_ips_from_csv(csv_path: str | Path, column: str = "ip.src_host") -> frozenset[str]:
    """Distinct non-empty values of `ip.src_host` in an attack CSV (plan 2.3, Edge-IIoTset rule)."""
    import polars as pl

    df = pl.scan_csv(str(csv_path), infer_schema_length=0, ignore_errors=True).select(pl.col(column)).collect()
    vals = df[column].drop_nulls().unique().to_list()
    return frozenset(str(v) for v in vals if str(v).strip() not in ("", "0", "0.0.0.0"))


def captures(raw_dir: str | Path) -> list[CaptureInfo]:
    """List every PCAP under data/raw/edge_iiotset with its capture label and attacker hosts.

    TODO(A): confirm the archive's folder names (Normal/<sensor>, Attack/<attack>) and the
    attack-folder -> FINE_CLASSES spelling after unzipping; adjust `_class_from_folder`.
    """
    raw = Path(raw_dir)
    out: list[CaptureInfo] = []
    for pcap in sorted(raw.rglob("*.pcap")):
        folder = pcap.parent.name
        cls = _class_from_folder(folder, pcap)
        attackers: frozenset[str] = frozenset()
        if cls != "Normal":
            csvs = sorted(pcap.parent.glob("*.csv"))
            attackers = attacker_ips_from_csv(csvs[0]) if csvs else frozenset()
        out.append(CaptureInfo(path=pcap, dataset="edge_iiotset", capture_label=cls, attacker_hosts=attackers))
    return out


def _class_from_folder(folder: str, pcap: Path) -> str:
    if "normal" in pcap.as_posix().lower():
        return "Normal"
    for c in FINE_CLASSES:
        if c.lower() in folder.lower():
            return c
    raise KeyError(f"{pcap}: cannot map folder {folder!r} to a fine class; see TODO(A) in edge_iiotset.captures")


def build_labeler() -> AttackerHostLabeler:
    return AttackerHostLabeler(FINE_CLASSES, benign_class="Normal")
