"""Labelling interface (plan Section 2.3).

"This is the step most likely to silently ruin results, so it gets its own audit with a
sign-off before any model is trained."  Every dataset implements `Labeler`; the build script
only calls `label(flow, capture)` and records the outcome in a `LabelRecord` for the audit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable

from spiky.data.flows.builder import ClosedFlow


@dataclass(frozen=True)
class CaptureInfo:
    """What is known about one capture file before any flow is read."""

    path: Path
    dataset: str
    capture_label: str | None = None             # whole-capture label (CIC, Edge) or None (TON_IoT join)
    attacker_hosts: frozenset[str] = frozenset()  # IPs or MACs that make a flow an attack flow
    extra: dict = field(default_factory=dict)     # dataset-specific (CSV path, time offsets, ...)

    @property
    def name(self) -> str:
        return self.path.name


@dataclass
class LabelRecord:
    """One row of the audit table."""

    capture: str
    fine_label: str | None       # None == dropped
    reason: str                  # e.g. "attacker endpoint", "benign capture", "no attacker endpoint", "csv match"
    endpoints: tuple[str, str]
    length: int
    flow_len: int
    start_ts: float


@runtime_checkable
class Labeler(Protocol):
    fine_classes: list[str]

    def label(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        """Return (fine class name or None to drop, reason for the audit)."""
        ...
