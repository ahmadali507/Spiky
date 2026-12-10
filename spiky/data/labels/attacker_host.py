"""Attacker-endpoint rule shared by CIC-IoT2023 and Edge-IIoTset (plan Section 2.3).

* benign capture            -> every flow is benign
* attack capture            -> the capture's attack iff an attacker host is an endpoint;
                               other flows are DROPPED (their state is unknown), never relabelled benign.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from spiky.data.flows.builder import ClosedFlow
from spiky.data.labels.base import CaptureInfo


class AttackerHostLabeler:
    def __init__(self, fine_classes: list[str], benign_class: str = "benign"):
        self.fine_classes = list(fine_classes)
        self.benign_class = benign_class

    def label(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        if capture.capture_label is None:
            raise ValueError(f"{capture.name}: capture_label is required by AttackerHostLabeler")
        if capture.capture_label.lower() == self.benign_class.lower():
            return self.benign_class, "benign capture"
        a, b = flow.endpoints
        macs = {p.src_mac for p in flow.packets[:1]} | {p.dst_mac for p in flow.packets[:1]}
        if a in capture.attacker_hosts or b in capture.attacker_hosts or (macs & capture.attacker_hosts):
            return capture.capture_label, "attacker endpoint"
        return None, "no attacker endpoint"


def top_talkers(flows: Iterable[ClosedFlow], n: int = 10, by: str = "packets") -> list[tuple[str, int]]:
    """Endpoints ranked by packets (or flows) they take part in: the first step in finding attackers."""
    c: Counter[str] = Counter()
    for f in flows:
        w = f.flow_len if by == "packets" else 1
        for e in f.endpoints:
            c[e] += w
    return c.most_common(n)


def candidate_attackers(attack_flows: Iterable[ClosedFlow], benign_hosts: set[str], n: int = 10) -> list[str]:
    """Top talkers of an attack capture that never appear in the benign capture (plan 2.3, CIC rule)."""
    return [host for host, _ in top_talkers(attack_flows, n=n) if host not in benign_hosts]
