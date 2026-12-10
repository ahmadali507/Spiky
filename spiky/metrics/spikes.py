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

from torch import Tensor, nn


class SpikeRecorder:
    def __init__(self, model: nn.Module):
        self.model = model
        self.handles = []
        self.counts: dict[str, Tensor] = {}
        self.numel: dict[str, int] = defaultdict(int)
        self.calls: dict[str, int] = defaultdict(int)

    def _hook(self, name: str):
        def fn(_module, _inputs, output):
            s = output[0] if isinstance(output, tuple) else output
            s = s.detach()
            per_sample = s.abs().flatten(1).sum(1) if s.dim() > 1 else s.abs().reshape(1)
            self.counts[name] = per_sample if name not in self.counts else self.counts[name] + per_sample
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

    def reset(self) -> None:
        self.counts.clear()
        self.numel.clear()
        self.calls.clear()

    def per_sample_counts(self) -> dict[str, Tensor]:
        return dict(self.counts)

    def summary(self) -> dict[str, dict[str, float]]:
        out = {}
        for name, c in self.counts.items():
            total = float(c.sum())
            out[name] = {"spikes": total, "numel": self.numel[name],
                         "rate": total / max(1, self.numel[name]), "calls": self.calls[name]}
        return out

    def mean_rate(self) -> float:
        tot = sum(float(c.sum()) for c in self.counts.values())
        n = sum(self.numel.values())
        return tot / max(1, n)
