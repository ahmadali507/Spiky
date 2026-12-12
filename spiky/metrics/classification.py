"""Accuracy / macro-F1 at full flow and after k packets (RQ1, RQ2 core numbers)."""

from __future__ import annotations

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch import Tensor

K_SWEEP = (1, 2, 4, 8, 16, 32, 64)


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int, sample_weight=None) -> float:
    """Macro-F1 over the classes that occur in the truth or in the predictions (scikit-learn's default set).
    A class with no flow in the split that is never predicted is not a class of this test: counting it as
    F1 = 0 would lower every model's score by a dataset artefact (e.g. Edge-IIoTset has no spoofing_mitm in
    the shared taxonomy). A class that is predicted but absent still counts, with F1 = 0."""
    labels = sorted(set(np.unique(y_true).tolist()) | set(np.unique(y_pred).tolist()))
    labels = [c for c in labels if 0 <= c < num_classes]
    return float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0,
                          sample_weight=sample_weight))


def prediction_after_k(logits: Tensor, length: Tensor, k: int) -> Tensor:
    """Prediction after min(k, length) packets. logits (B, L, C), length (B,) -> (B,)."""
    idx = (torch.minimum(length, torch.full_like(length, k)) - 1).clamp_min(0)
    return logits[torch.arange(logits.shape[0]), idx].argmax(-1)


def prefix_metrics(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int,
                   ks: tuple[int, ...] = K_SWEEP, sample_weight=None) -> dict[str, float]:
    """Full-flow accuracy / macro-F1 plus macro-F1 after each k in the sweep. With `sample_weight` (the
    shards' natural-proportion `weight`) every number estimates its value at natural class proportions."""
    y = labels.cpu().numpy()
    w = None if sample_weight is None else np.asarray(sample_weight, dtype=np.float64)
    full = prediction_after_k(logits, length, int(length.max())).cpu().numpy()
    out = {"acc": float(np.average(full == y, weights=w)), "macro_f1": macro_f1(y, full, num_classes, w)}
    for k in ks:
        pk = prediction_after_k(logits, length, k).cpu().numpy()
        out[f"macro_f1@{k}"] = macro_f1(y, pk, num_classes, w)
    return out


def per_class_f1(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int) -> np.ndarray:
    y = labels.cpu().numpy()
    full = prediction_after_k(logits, length, int(length.max())).cpu().numpy()
    return f1_score(y, full, labels=list(range(num_classes)), average=None, zero_division=0)
