"""Spike accounting through forward hooks (model contract: every spiking module exposes counts).

    with SpikeRecorder(model) as rec:
        out = model(batch)
    rec.summary()            # per module: total spikes, numel, rate
    rec.per_sample_counts()  # per module: (B,) spikes per flow  (RQ3 needs per-flow, not averaged)

Works for both `forward` (one call per module per batch, time axis inside the tensor) and `step`
(one call per packet): counts simply accumulate. Call `reset()` between flows / batches.
"""

from __future__ import annotations

from collections import defaultdict

import torch
from torch import Tensor, nn


class SpikeRecorder:
    """Per-flow spike counts. Calls on the *same* batch (one `forward`, or one `step` per packet)
    add up per flow; call `next_batch()` between batches so per-flow vectors are concatenated,
    not added. A change of batch size flushes automatically as a safety net."""

    def __init__(self, model: nn.Module):
        self.model = model
        self.handles = []
        self._cur: dict[str, Tensor] = {}
        self._done: dict[str, list[Tensor]] = defaultdict(list)
        self.numel: dict[str, int] = defaultdict(int)
        self.calls: dict[str, int] = defaultdict(int)

    def _hook(self, name: str):
        def fn(_module, _inputs, output):
            s = output[0] if isinstance(output, tuple) else output
            s = s.detach()
            per_sample = s.abs().flatten(1).sum(1) if s.dim() > 1 else s.abs().reshape(1)
            cur = self._cur.get(name)
            if cur is not None and cur.shape[0] != per_sample.shape[0]:
                self.next_batch()
                cur = None
            self._cur[name] = per_sample if cur is None else cur + per_sample
            self.numel[name] += s.numel()
            self.calls[name] += 1
        return fn

    def __enter__(self) -> SpikeRecorder:
        for name, m in self.model.named_modules():
            if getattr(m, "is_spiking", False):
                self.handles.append(m.register_forward_hook(self._hook(name or "root")))
        return self

    def __exit__(self, *exc) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()

    def next_batch(self) -> None:
        """Close the current batch: its per-flow counts are kept, the next batch starts fresh."""
        for name, c in self._cur.items():
            self._done[name].append(c.cpu())
        self._cur.clear()

    def reset(self) -> None:
        self._cur.clear()
        self._done.clear()
        self.numel.clear()
        self.calls.clear()

    def per_sample_counts(self) -> dict[str, Tensor]:
        """Per module: (N,) spikes per flow over every batch seen so far."""
        out = {}
        for name in set(self._done) | set(self._cur):
            parts = list(self._done.get(name, []))
            if name in self._cur:
                parts.append(self._cur[name].cpu())
            out[name] = torch.cat(parts)
        return out

    def summary(self) -> dict[str, dict[str, float]]:
        out = {}
        for name, c in self.per_sample_counts().items():
            total = float(c.sum())
            out[name] = {"spikes": total, "numel": self.numel[name],
                         "rate": total / max(1, self.numel[name]), "calls": self.calls[name]}
        return out

    def mean_rate(self) -> float:
        tot = sum(float(c.sum()) for c in self.per_sample_counts().values())
        n = sum(self.numel.values())
        return tot / max(1, n)
