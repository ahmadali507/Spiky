"""Per-packet readout and the halting head (plan Section 3.7)."""

from __future__ import annotations

import torch
from torch import Tensor, nn


class ClassifierHead(nn.Module):
    """Logits at every packet from the backbone's per-packet representation."""

    def __init__(self, d_in: int, num_classes: int, dropout: float = 0.0):
        super().__init__()
        self.norm = nn.LayerNorm(d_in)
        self.drop = nn.Dropout(dropout)
        self.proj = nn.Linear(d_in, num_classes)

    def forward(self, x: Tensor) -> Tensor:  # (..., d_in) -> (..., C)
        return self.proj(self.drop(self.norm(x)))


class HaltingHead(nn.Module):
    """p_halt(t) = sigma(W [softmax(logits_t), margin_t, log(t+1), extra_t]).

    Training target (spiky.train.targets.halting_targets): 1 iff argmax logits_t is correct
    and stays correct for the rest of the flow. Logits are detached so the halting loss cannot
    distort the classifier; this replaces the ACT ponder cost (plan fix #14).
    `extra` carries the spiking model's spike-count summary; the teacher passes none.
    """

    def __init__(self, num_classes: int, extra_dim: int = 0, hidden: int = 32):
        super().__init__()
        d_in = num_classes + 2 + extra_dim
        self.net = nn.Sequential(nn.Linear(d_in, hidden), nn.ReLU(), nn.Linear(hidden, 1))
        self.extra_dim = extra_dim

    def features(self, logits: Tensor, t: Tensor, extra: Tensor | None = None) -> Tensor:
        p = torch.softmax(logits.detach(), dim=-1)
        top2 = p.topk(2, dim=-1).values
        margin = (top2[..., 0] - top2[..., 1]).unsqueeze(-1)
        logt = torch.log1p(t.to(p.dtype)).unsqueeze(-1)
        feats = [p, margin, logt]
        if self.extra_dim:
            assert extra is not None and extra.shape[-1] == self.extra_dim
            feats.append(extra.detach())
        return torch.cat(feats, dim=-1)

    def forward(self, logits: Tensor, t: Tensor, extra: Tensor | None = None) -> Tensor:
        """logits (..., C); t (...) 0-based packet index; returns p_halt (...)."""
        return torch.sigmoid(self.net(self.features(logits, t, extra))).squeeze(-1)
