"""RQ4 cross-dataset protocol: train on one dataset's shared-taxonomy labels, test on the others.

Only Edge-IIoTset is built (ADR 0013), so there are no pairs yet; add a dataset to DATASETS once its
shards exist. Every ordered pair, macro-F1 over the shared classes (shared_label >= 0), plus a 10%-target
fine-tuning point. Owner: Person A. The pair bookkeeping is here; the runs go through the harness
with `label_key=shared_label` and `--exclude-shared -1` (excluded families are dropped).
"""

from __future__ import annotations

from itertools import permutations

DATASETS = ("edge_iiotset",)


def pairs(datasets=DATASETS) -> list[tuple[str, str]]:
    """All ordered (train, test) pairs with train != test."""
    return list(permutations(datasets, 2))


def shared_only(outputs):
    """Restrict harness Outputs to flows that have a shared-taxonomy label (drop -1)."""
    keep = outputs.shared_label >= 0
    from spiky.eval.harness import Outputs

    return Outputs(**{k: getattr(outputs, k)[keep] for k in ("logits", "p_halt", "length", "flow_len", "label",
                                                              "shared_label")})
