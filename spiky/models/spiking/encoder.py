"""Hybrid spike encoder (plan Section 3.1, fix #3).

Per packet t of a flow, the normalized header vector and the 64 masked bytes become one binary /
ternary spike vector:

  continuous features (6)  packet 1: thermometer code, `n_levels` level spikes per feature
                           packets t>1: one signed delta spike  s = H(|dx| - theta) * sign(dx)
                           (theta_enc learned per feature, init 0.1 std; ATan surrogate)
  arrival spike (1)        always 1: timing and repetition stay visible even when nothing changes
  binary features (12)     direction, protocol one-hot, TCP flags: fed through unchanged
  categorical (dport, 8)   one-hot
  raw bytes (64 x 8 = 512) bit-planes, fed through unchanged

Channel layout is fixed so that `forward` (B, L, ...) and `step` produce identical vectors.
Ablation flags: `level_every_packet` (levels at all t, the ablation of "quiet costs nothing"),
`use_bytes`, `mask_shortcut_features`.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn

from spiky.data.contract import (
    BYTES_PER_PACKET,
    N_HEADER,
    binary_indices,
    categorical_specs,
    continuous_indices,
    shortcut_indices,
)
from spiky.models.base import SpikingModuleMixin
from spiky.models.spiking.neurons import spike_fn


@dataclass
class EncoderConfig:
    n_levels: int = 4                 # thermometer levels for packet 1
    level_range: float = 2.5          # thermometer thresholds evenly spaced in [-r, r] std units
    theta_init: float = 0.1           # delta threshold in std units, learned per feature
    learn_theta: bool = True
    level_every_packet: bool = False  # ablation
    use_bytes: bool = True
    mask_shortcut_features: bool = False
    surrogate_alpha: float = 2.0


class HybridSpikeEncoder(SpikingModuleMixin, nn.Module):
    def __init__(self, cfg: EncoderConfig | None = None):
        super().__init__()
        self.cfg = cfg = cfg or EncoderConfig()
        self.cont_idx = continuous_indices()
        self.bin_idx = binary_indices()
        self.cats = categorical_specs()
        nc = len(self.cont_idx)
        keep = torch.ones(N_HEADER)
        if cfg.mask_shortcut_features:
            keep[shortcut_indices()] = 0.0
        self.register_buffer("feature_keep", keep)
        # thermometer thresholds (n_levels,) and per-feature delta thresholds (nc,)
        self.register_buffer("level_thresholds", torch.linspace(-cfg.level_range, cfg.level_range, cfg.n_levels))
        theta = torch.full((nc,), float(cfg.theta_init))
        self.theta = nn.Parameter(theta) if cfg.learn_theta else theta
        if not cfg.learn_theta:
            self.register_buffer("theta_buf", theta)
        self.register_buffer("bit_weights", 2 ** torch.arange(8, dtype=torch.int32))
        # channel layout
        self.n_level = nc * cfg.n_levels
        self.n_delta = nc
        self.n_arrival = 1
        self.n_binary = len(self.bin_idx)
        self.n_cat = sum(n for _, n in self.cats)
        self.n_bytes = BYTES_PER_PACKET * 8 if cfg.use_bytes else 0
        self.out_dim = self.n_level + self.n_delta + self.n_arrival + self.n_binary + self.n_cat + self.n_bytes

    @property
    def theta_(self) -> Tensor:
        return self.theta if isinstance(self.theta, nn.Parameter) else self.theta_buf

    # ---- pieces -----------------------------------------------------------------------------
    def _levels(self, xc: Tensor) -> Tensor:
        """xc (..., nc) -> thermometer spikes (..., nc * n_levels): x >= threshold_j."""
        s = spike_fn(xc.unsqueeze(-1) - self.level_thresholds, self.cfg.surrogate_alpha)
        return s.flatten(-2)

    def _deltas(self, xc: Tensor, prev: Tensor) -> Tensor:
        """Signed delta spikes in {-1, 0, +1} with a learnable threshold."""
        dx = xc - prev
        fire = spike_fn(dx.abs() - self.theta_.abs(), self.cfg.surrogate_alpha)
        return fire * torch.sign(dx).detach()

    def _bits(self, raw_bytes: Tensor) -> Tensor:
        """(..., 64) uint8 -> (..., 512) bit-planes, LSB first per byte."""
        b = raw_bytes.to(torch.int32).unsqueeze(-1)
        return ((b // self.bit_weights) % 2).to(torch.float32).flatten(-2)

    def encode(self, header: Tensor, raw_bytes: Tensor, prev_header: Tensor | None) -> Tensor:
        """Encode one packet per flow. header (B, F), raw_bytes (B, 64), prev_header (B, F) or None
        for packet 1. Returns spikes (B, out_dim)."""
        h = header * self.feature_keep
        xc = h[..., self.cont_idx]
        first = prev_header is None
        if first or self.cfg.level_every_packet:
            level = self._levels(xc)
        else:
            level = torch.zeros(*xc.shape[:-1], self.n_level, device=h.device, dtype=h.dtype)
        if first:
            delta = torch.zeros_like(xc)
        else:
            delta = self._deltas(xc, (prev_header * self.feature_keep)[..., self.cont_idx])
        arrival = torch.ones(*h.shape[:-1], 1, device=h.device, dtype=h.dtype)
        binary = h[..., self.bin_idx]
        cats = [nn.functional.one_hot(header[..., i].round().long().clamp(0, n - 1), n).to(h.dtype)
                for i, n in self.cats]
        parts = [level, delta, arrival, binary, *cats]
        if self.cfg.use_bytes:
            parts.append(self._bits(raw_bytes))
        return torch.cat(parts, dim=-1)

    # ---- streaming API ----------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict:
        return {"prev_header": None}

    def step(self, header: Tensor, raw_bytes: Tensor, state: dict) -> tuple[Tensor, dict]:
        """One packet per flow. Goes through `__call__` so forward hooks (SpikeRecorder) see it."""
        s = self(header, raw_bytes, state["prev_header"], single_step=True)
        return s, {"prev_header": header}

    def forward(self, header: Tensor, raw_bytes: Tensor, prev_header: Tensor | None = None,
                single_step: bool = False) -> Tensor:
        """header (B, L, F), raw_bytes (B, L, 64) -> spikes (B, L, out_dim).
        With single_step=True: one packet (B, F), (B, 64) and the previous header -> (B, out_dim)."""
        if single_step:
            return self.encode(header, raw_bytes, prev_header)
        out = [self.encode(header[:, 0], raw_bytes[:, 0], None)]
        for t in range(1, header.shape[1]):
            out.append(self.encode(header[:, t], raw_bytes[:, t], header[:, t - 1]))
        return torch.stack(out, 1)

    def channel_groups(self) -> dict[str, tuple[int, int]]:
        """Slices of the output vector, for spike-rate reporting per input group."""
        g, i = {}, 0
        for name, n in (("level", self.n_level), ("delta", self.n_delta), ("arrival", self.n_arrival),
                        ("binary", self.n_binary), ("categorical", self.n_cat), ("bytes", self.n_bytes)):
            g[name] = (i, i + n)
            i += n
        return g
