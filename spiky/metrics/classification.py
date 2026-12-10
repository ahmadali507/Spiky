"""Accuracy / macro-F1 at full flow and after k packets (RQ1, RQ2 core numbers)."""

from __future__ import annotations

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch import Tensor

K_SWEEP = (1, 2, 4, 8, 16, 32, 64)


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int) -> float:
    return float(f1_score(y_true, y_pred, labels=list(range(num_classes)), average="macro", zero_division=0))


def prediction_after_k(logits: Tensor, length: Tensor, k: int) -> Tensor:
    """Prediction after min(k, length) packets. logits (B, L, C), length (B,) -> (B,)."""
    idx = (torch.minimum(length, torch.full_like(length, k)) - 1).clamp_min(0)
    return logits[torch.arange(logits.shape[0]), idx].argmax(-1)


def prefix_metrics(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int,
                   ks: tuple[int, ...] = K_SWEEP) -> dict[str, float]:
    """Full-flow accuracy / macro-F1 plus macro-F1 after each k in the sweep."""
    y = labels.cpu().numpy()
    full = prediction_after_k(logits, length, int(length.max())).cpu().numpy()
    out = {"acc": float((full == y).mean()), "macro_f1": macro_f1(y, full, num_classes)}
    for k in ks:
        pk = prediction_after_k(logits, length, k).cpu().numpy()
        out[f"macro_f1@{k}"] = macro_f1(y, pk, num_classes)
    return out


def per_class_f1(logits: Tensor, length: Tensor, labels: Tensor, num_classes: int) -> np.ndarray:
    y = labels.cpu().numpy()
    full = prediction_after_k(logits, length, int(length.max())).cpu().numpy()
    return f1_score(y, full, labels=list(range(num_classes)), average=None, zero_division=0)
