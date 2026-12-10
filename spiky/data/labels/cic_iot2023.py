"""CIC-IoT2023 labelling: whole capture = that attack; attacker = Raspberry Pi hosts (plan 2.3).

Owner: Person A. Steps, in order:
  1. `captures()`     map every downloaded chunk to its fine class from the folder / file name.
  2. identify attackers per capture: the dataset's device list (Supplementary folder) gives the
     Raspberry Pi MAC/IPs; confirm with `candidate_attackers` (top talkers absent from benign).
  3. `AttackerHostLabeler` labels a flow only if an attacker is an endpoint; the rest is dropped.
  4. audit: per-class counts vs the official CSV, 50 random flows per class, dropped fraction.
"""

from __future__ import annotations

from pathlib import Path

from spiky.data.labels.attacker_host import AttackerHostLabeler
from spiky.data.labels.base import CaptureInfo

# TODO(A): fill from the device list in the dataset's Supplementary folder (MACs and/or IPs).
RASPBERRY_PI_ATTACKERS: frozenset[str] = frozenset()

# TODO(A): confirm against the CSV label column (plan: "confirm the exact CIC-IoT2023 strings").
FINE_CLASSES: list[str] = ["Benign"]


def class_from_path(pcap: Path) -> str:
    """Fine class from the download layout PCAP/<family>/<attack>/<chunk>.pcap.

    TODO(A): verify once chunks are on disk; the attack folder name is expected to be the label.
    """
    if "benign" in pcap.as_posix().lower():
        return "Benign"
    return pcap.parent.name


def captures(raw_dir: str | Path, attackers: frozenset[str] = RASPBERRY_PI_ATTACKERS) -> list[CaptureInfo]:
    if not attackers:
        raise NotImplementedError("RASPBERRY_PI_ATTACKERS is empty: fill it from the device list "
                                  "(spiky/data/labels/cic_iot2023.py) before building CIC-IoT2023")
    raw = Path(raw_dir)
    return [CaptureInfo(path=p, dataset="cic_iot2023", capture_label=class_from_path(p), attacker_hosts=attackers)
            for p in sorted(raw.rglob("*.pcap"))]


def build_labeler() -> AttackerHostLabeler:
    return AttackerHostLabeler(FINE_CLASSES, benign_class="Benign")
