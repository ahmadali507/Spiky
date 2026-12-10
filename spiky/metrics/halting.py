"""Early-exit metrics for the halting head (RQ2): tau sweep, packets-to-alert, earliness ratio."""

from __future__ import annotations

import numpy as np
import torch
from torch import Tensor

from spiky.metrics.classification import macro_f1

DEFAULT_TAUS = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98, 0.99)


def alert_index(p_halt: Tensor, length: Tensor, tau: float) -> Tensor:
    """0-based packet index of the first t with p_halt > tau, or length-1 if it never happens."""
    L = p_halt.shape[1]
    ar = torch.arange(L, device=p_halt.device)[None, :]
    valid = ar < length[:, None]
    hit = (p_halt > tau) & valid
    first = torch.where(hit.any(1), hit.float().argmax(1), length - 1)
    return first


def halting_sweep(logits: Tensor, p_halt: Tensor, length: Tensor, labels: Tensor, num_classes: int,
                  taus=DEFAULT_TAUS, min_len_for_earliness: int = 8) -> dict[str, dict[str, float]]:
    """Per tau: macro-F1 / accuracy at the alert, mean packets-to-alert (MPA), earliness ratio on long flows."""
    out = {}
    y = labels.cpu().numpy()
    long = (length >= min_len_for_earliness)
    for tau in taus:
        idx = alert_index(p_halt, length, tau)
        pred = logits[torch.arange(len(idx)), idx].argmax(-1).cpu().numpy()
        mpa = (idx + 1).float()
        earliness = (mpa[long] / length[long].float()).mean().item() if long.any() else float("nan")
        out[f"{tau:g}"] = {
            "macro_f1": macro_f1(y, pred, num_classes),
            "acc": float((pred == y).mean()),
            "mean_packets_to_alert": mpa.mean().item(),
            "earliness_ratio_8plus": earliness,
            "frac_alerted_before_end": float(((idx + 1) < length).float().mean()),
        }
    return out


def fixed_k_curve(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int,
                  ks=(1, 2, 4, 8, 16, 32, 64)) -> dict[str, dict[str, float]]:
    """The fixed first-k comparison for H2c: macro-F1 and MPA when every flow is read for exactly k packets."""
    out = {}
    y = labels.cpu().numpy()
    for k in ks:
        idx = torch.clamp(torch.full_like(length, k), max=length) - 1
        pred = logits[torch.arange(len(idx)), idx].argmax(-1).cpu().numpy()
        out[str(k)] = {"macro_f1": macro_f1(y, pred, num_classes),
                       "mean_packets_to_alert": (idx + 1).float().mean().item()}
    return out


def length_bucket_f1(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int, k: int,
                     buckets=((1, 1), (2, 4), (5, 8), (9, 16), (17, 32), (33, 64))) -> dict[str, float]:
    """Macro-F1 after k packets, by true stored-length bucket (RQ2 'by flow-length bucket')."""
    y = labels.cpu().numpy()
    idx = torch.clamp(torch.full_like(length, k), max=length) - 1
    pred = logits[torch.arange(len(idx)), idx].argmax(-1).cpu().numpy()
    ln = length.cpu().numpy()
    out = {}
    for lo, hi in buckets:
        m = (ln >= lo) & (ln <= hi)
        out[f"{lo}-{hi}"] = macro_f1(y[m], pred[m], num_classes) if m.any() else float("nan")
    return out


def spike_rate_per_flow(counts: dict[str, Tensor], n_synapses: dict[str, int] | None = None) -> np.ndarray:
    """Placeholder hook for RQ3: per-flow spike counts -> rates once the op counter provides fan-in."""
    tot = sum(v for v in counts.values())
    return tot.cpu().numpy() if isinstance(tot, Tensor) else np.asarray(tot)
