"""Evaluation harness: metrics, k-sweep, tau-sweep, per-class, length buckets (plan Phase 4, RQ1 + RQ2).

The harness only talks to the model contract (`forward` for throughput, `step` when a streaming
path is needed), so every model, including the baselines and the spiking student, is evaluated by
exactly the same code. `collect_outputs` is the single pass over a dataset; everything else is
pure tensor arithmetic on its result and can be re-run without the model.

Owner: Person A. The sweep over models x datasets x seeds that fills the tables is
scripts/baselines/run_baselines.py (any registered model) with scripts/baselines/make_tables.py.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from sklearn.metrics import average_precision_score
from torch import Tensor
from torch.utils.data import DataLoader

from spiky.data.contract import L_MAX
from spiky.metrics.classification import K_SWEEP, per_class_f1, prefix_metrics
from spiky.metrics.halting import DEFAULT_TAUS, fixed_k_curve, halting_sweep, length_bucket_f1
from spiky.models.base import StreamingModel


@dataclass
class Outputs:
    logits: Tensor        # (N, L_MAX, C), zero past length
    p_halt: Tensor        # (N, L_MAX)
    length: Tensor        # (N,)
    flow_len: Tensor      # (N,)
    label: Tensor         # (N,) the label key used (fine or shared)
    shared_label: Tensor  # (N,)

    @property
    def n(self) -> int:
        return self.logits.shape[0]


@torch.no_grad()
def collect_outputs(model: StreamingModel, loader: DataLoader, device, label_key: str = "label",
                    use_step: bool = False) -> Outputs:
    model.eval()
    keys = ("logits", "p_halt", "length", "flow_len", "label", "shared_label")
    parts: dict[str, list[Tensor]] = {k: [] for k in keys}
    for batch in loader:
        batch = batch.to(device)
        out = model.forward_by_steps(batch) if use_step else model(batch)
        B, L, C = out.logits.shape
        pad = L_MAX - L
        parts["logits"].append(torch.nn.functional.pad(out.logits, (0, 0, 0, pad)).cpu())
        parts["p_halt"].append(torch.nn.functional.pad(out.p_halt, (0, pad)).cpu())
        parts["length"].append(batch.length.cpu())
        parts["flow_len"].append(batch.flow_len.cpu())
        parts["label"].append(getattr(batch, label_key).cpu())
        parts["shared_label"].append(batch.shared_label.cpu())
    return Outputs(**{k: torch.cat(v) for k, v in parts.items()})


def auprc(outputs: Outputs, num_classes: int, class_names: list[str] | None = None) -> dict:
    """One-vs-rest average precision per class from the full-flow class probabilities (plan Phase 4,
    RQ1). A class with no flow in the split, or with every flow in it, has no precision-recall curve:
    it is reported as NaN and left out of the macro average."""
    o = outputs
    last = (o.length - 1).clamp_min(0)
    probs = torch.softmax(o.logits[torch.arange(o.n), last].float(), dim=-1).numpy()
    y = o.label.numpy()
    names = class_names or [str(i) for i in range(num_classes)]
    per_class = {}
    for c in range(num_classes):
        pos = y == c
        if 0 < pos.sum() < len(y) and c < probs.shape[1]:
            per_class[names[c]] = float(average_precision_score(pos, probs[:, c]))
        else:
            per_class[names[c]] = float("nan")
    scored = [v for v in per_class.values() if not np.isnan(v)]
    return {"macro": float(np.mean(scored)) if scored else float("nan"), "per_class": per_class}


def evaluate(outputs: Outputs, num_classes: int, class_names: list[str] | None = None,
             taus=DEFAULT_TAUS, ks=K_SWEEP, weights=None) -> dict:
    """All RQ1/RQ2 numbers for one (model, dataset, seed) from one pass of outputs. `weights` (the
    shards' per-flow natural-proportion `weight`, in output order) adds `full_weighted`: the same
    numbers at natural class proportions, which the capped val/test splits do not have."""
    o = outputs
    res: dict = {"n_flows": o.n}
    res["full"] = prefix_metrics(o.logits, o.length, o.label, num_classes)
    if weights is not None:
        res["full_weighted"] = prefix_metrics(o.logits, o.length, o.label, num_classes, sample_weight=weights)
    pcf = per_class_f1(o.logits, o.length, o.label, num_classes)
    names = class_names or [str(i) for i in range(num_classes)]
    res["per_class_f1"] = {names[i]: float(pcf[i]) for i in range(num_classes)}
    res["auprc"] = auprc(o, num_classes, names)
    res["fixed_k"] = fixed_k_curve(o.logits, o.length, o.label, num_classes, ks)
    res["halting"] = halting_sweep(o.logits, o.p_halt, o.length, o.label, num_classes, taus)
    res["length_buckets"] = {str(k): length_bucket_f1(o.logits, o.length, o.label, num_classes, k) for k in (1, 4, 8)}
    return res
