"""Where the simulation finds its inputs and writes its outputs.

Everything is relative to the repository root, so the commands in simulation/README.md work from there.
`SPIKY_DATA_ROOT` and `SPIKY_CHECKPOINT` override the defaults.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SIM = REPO / "simulation"

DATA_ROOT = Path(os.environ.get("SPIKY_DATA_ROOT", REPO / "data"))
CHECKPOINT_DIR = REPO / "spiky" / "spiking_mamba_student"
CHECKPOINT = Path(os.environ.get("SPIKY_CHECKPOINT", CHECKPOINT_DIR / "spiking_mamba_stage2.pt"))
NORMALIZATION = CHECKPOINT_DIR / "normalization.json"

INDEX_CACHE = SIM / "scenarios" / "cache"      # per-capture flow index (large, rebuilt from the pcaps; not in git)
SCENARIO_DIR = SIM / "scenarios" / "built"     # the built scenario files the demo and the evaluation replay
RESULTS_DIR = SIM / "results"                  # event logs and report tables

PCAP_MAGICS = {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d", b"\x0a\x0d\x0d\x0a"}


def find_pcaps(root: Path | None = None) -> dict[str, Path]:
    """Every readable Edge-IIoTset capture under `root`, by file name.

    A file that does not start with a pcap magic number (an interrupted copy) is skipped; when a name
    occurs twice the larger readable file wins."""
    root = Path(root or DATA_ROOT)
    out: dict[str, Path] = {}
    for p in sorted(root.rglob("*.pcap")):
        with open(p, "rb") as f:
            if f.read(4) not in PCAP_MAGICS:
                continue
        if p.name not in out or p.stat().st_size > out[p.name].stat().st_size:
            out[p.name] = p
    return out
