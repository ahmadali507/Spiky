"""Spiking primitives: ATan surrogate Heaviside and a soft-reset LIF (plan Section 3.5).

Own implementation rather than SpikingJelly's nodes (docs/decisions/0001-own-lif.md):
ten lines, identical maths (ATan surrogate, alpha = 2), no multi-step/single-step mode
switching, and it exports to ONNX as plain compare/subtract ops for the Phase 6 integer audit.
SpikingJelly stays a dependency for Person A's standard-SNN baseline.
"""

from __future__ import annotations

import math

import torch
from torch import Tensor, nn

from spiky.models.base import SpikingModuleMixin


class ATanSpike(torch.autograd.Function):
    """Heaviside forward; gradient of (1/pi) * atan(pi/2 * alpha * x) + 1/2 backward."""

    @staticmethod
    def forward(ctx, x: Tensor, alpha: float = 2.0) -> Tensor:
        ctx.save_for_backward(x)
        ctx.alpha = alpha
        return (x >= 0).to(x.dtype)

    @staticmethod
    def backward(ctx, grad_out: Tensor):
        (x,) = ctx.saved_tensors
        a = ctx.alpha
        grad = grad_out * (a / 2) / (1 + (math.pi / 2 * a * x).square())
        return grad, None


def spike_fn(x: Tensor, alpha: float = 2.0) -> Tensor:
    return ATanSpike.apply(x, alpha)


class LIF(SpikingModuleMixin, nn.Module):
    """Leaky integrate-and-fire with soft reset, stateless API (membrane is passed in/out).

    v_t = beta * v_{t-1} + I_t ;  s_t = H(v_t - v_th) ;  v_t <- v_t - v_th * s_t  (soft reset)
    `forward(I)` runs over a (B, L, ...) time axis (training); `step(I, v)` does one packet.
    beta = 1 would be a pure integrator; the spiking block uses a configurable leak (default 0.5).
    """

    def __init__(self, v_th: float = 1.0, beta: float = 0.5, alpha: float = 2.0,
                 learn_threshold: bool = False, detach_reset: bool = True):
        super().__init__()
        self.beta, self.alpha, self.detach_reset = beta, alpha, detach_reset
        th = torch.tensor(float(v_th))
        self.v_th = nn.Parameter(th) if learn_threshold else th
        if not learn_threshold:
            self.register_buffer("v_th_buf", th)

    @property
    def threshold(self) -> Tensor:
        return self.v_th if isinstance(self.v_th, nn.Parameter) else self.v_th_buf

    def _step(self, I: Tensor, v: Tensor | None) -> tuple[Tensor, Tensor]:
        v = I if v is None else self.beta * v + I
        s = spike_fn(v - self.threshold, self.alpha)
        reset = s.detach() if self.detach_reset else s
        return s, v - self.threshold * reset

    def step(self, I: Tensor, v: Tensor | None) -> tuple[Tensor, Tensor]:
        """One packet: I (B, ...) and the membrane v (or None at the first packet) -> (spikes, v).
        Goes through `__call__` so forward hooks (SpikeRecorder, the energy counter) see every call."""
        return self(I, v, single_step=True)

    def forward(self, I: Tensor, v: Tensor | None = None, single_step: bool = False):
        """I (B, L, ...) -> spikes (B, L, ...), membrane starts at 0 for every flow.
        With single_step=True: one packet, returns (spikes (B, ...), membrane)."""
        if single_step:
            return self._step(I, v)
        out = []
        for I_t in I.unbind(1):          # unbind: no full-size zero tensor per step in the backward
            s, v = self._step(I_t, v)
            out.append(s)
        return torch.stack(out, 1)
