"""TON_IoT labelling: join each flow to the official processed network CSV (plan 2.3).

Rule: match on 5-tuple and start time (+-1 s) -> take `label` / `type`; fall back to the attacker
IP range 192.168.159.30-39 plus the ground-truth event timestamps only when no row matches.
Audit: match rate (target > 90%) and the confusion between join label and IP-range label.

Owner: Person A. The CSV join is the core of this file and is left to implement; the IP-range
fallback and the fine-class list are in place.
"""

from __future__ import annotations

import ipaddress
from pathlib import Path

from spiky.data.flows.builder import ClosedFlow
from spiky.data.labels.base import CaptureInfo

FINE_CLASSES = ["normal", "scanning", "dos", "ddos", "ransomware", "backdoor", "injection", "xss", "password", "mitm"]
ATTACKER_RANGE = [ipaddress.ip_address(f"192.168.159.{i}") for i in range(30, 40)]


def in_attacker_range(host: str) -> bool:
    try:
        return ipaddress.ip_address(host) in ATTACKER_RANGE
    except ValueError:
        return False


class TonIoTCsvJoinLabeler:
    fine_classes = FINE_CLASSES

    def __init__(self, processed_csv: str | Path, window_s: float = 1.0):
        self.csv = Path(processed_csv)
        self.window_s = window_s
        self.n_joined = 0
        self.n_fallback = 0
        self._index = None  # TODO(A): build a (5-tuple -> sorted (ts, type)) index with polars

    def label(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        # TODO(A): 1) look up flow.key in the CSV index, 2) accept the row whose ts is within
        # +-window_s of flow.start_ts, 3) return (row.type if row.label == 1 else "normal", "csv match").
        raise NotImplementedError("TON_IoT CSV join: see TODO(A) in spiky/data/labels/ton_iot.py")

    def fallback(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        """IP-range rule, used only when the join finds no row. Returns a *type* only if known."""
        a, b = flow.endpoints
        if in_attacker_range(a) or in_attacker_range(b):
            attack_type = capture.extra.get("event_type")  # TODO(A): from the ground-truth event timestamps
            return (attack_type, "ip-range fallback") if attack_type else (None, "ip-range fallback, type unknown")
        return "normal", "ip-range fallback"
