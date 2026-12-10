"""Losses for per-packet streaming classification (plan Section 3.7 and Phase 3 Stage 1)."""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import Tensor


def time_weights(mask: Tensor, growth: float = 0.5) -> Tensor:
    """w_t = 1 + growth * t / (L_i - 1): mildly increasing so late packets still matter; masked."""
    B, L = mask.shape
    length = mask.sum(1, keepdim=True).clamp_min(1)
    t = torch.arange(L, device=mask.device, dtype=torch.float32)[None, :]
    w = 1.0 + growth * t / (length - 1).clamp_min(1)
    return w * mask


def per_packet_ce(logits: Tensor, labels: Tensor, mask: Tensor, class_weight: Tensor | None = None,
                  growth: float = 0.5) -> Tensor:
    """Sum_t w_t CE(logits_t, y), averaged over valid packets of the batch."""
    B, L, C = logits.shape
    ce = F.cross_entropy(logits.reshape(-1, C), labels[:, None].expand(-1, L).reshape(-1),
                         weight=class_weight, reduction="none").view(B, L)
    w = time_weights(mask, growth)
    return (ce * w).sum() / w.sum().clamp_min(1)


def halting_bce(p_halt: Tensor, target: Tensor, mask: Tensor) -> Tensor:
    bce = F.binary_cross_entropy(p_halt.clamp(1e-6, 1 - 1e-6), target, reduction="none")
    return (bce * mask).sum() / mask.sum().clamp_min(1)


def inverse_frequency_weights(counts, power: float = 0.5) -> Tensor:
    """Class weights ~ (1/count)^power, normalized to mean 1 (power 0.5 is a gentle default)."""
    c = torch.as_tensor(counts, dtype=torch.float32).clamp_min(1)
    w = c.pow(-power)
    return w / w.mean()
