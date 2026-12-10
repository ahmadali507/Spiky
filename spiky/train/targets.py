"""Training targets derived from per-packet predictions."""

from __future__ import annotations

import torch
from torch import Tensor


def halting_targets(logits: Tensor, labels: Tensor, mask: Tensor) -> Tensor:
    """1 where argmax logits_t is correct AND stays correct for every later valid packet.

    logits (B, L, C), labels (B,), mask (B, L) bool. Returns float (B, L); padded steps are 0.
    Implemented as a reverse cumulative product of correctness over valid steps.
    """
    correct = (logits.argmax(-1) == labels[:, None]) | ~mask      # padding counts as correct
    stays = torch.flip(torch.cumprod(torch.flip(correct.long(), [1]), dim=1), [1])
    return (stays.bool() & mask).float()
