"""Dense per-packet front end for the non-spiking models (teacher, Transformer, CNN-LSTM).

header (B,L,F) float + raw_bytes (B,L,64) uint8 -> (B,L,d_model).
Both input groups are optional so the header-only / bytes-only ablations and the
shortcut-feature check (drop TTL and TCP window) are config flags, not code changes.
"""

from __future__ import annotations

import torch
from torch import Tensor, nn

from spiky.data.contract import (
    BYTES_PER_PACKET,
    N_HEADER,
    categorical_specs,
    shortcut_indices,
)


class PacketEmbedding(nn.Module):
    def __init__(self, d_model: int, use_header: bool = True, use_bytes: bool = True,
                 mask_shortcut_features: bool = False, byte_embed_dim: int = 8):
        super().__init__()
        assert use_header or use_bytes
        self.use_header, self.use_bytes = use_header, use_bytes
        cats = categorical_specs()
        self.cat_idx = [i for i, _ in cats]
        n_onehot = sum(n for _, n in cats)
        self.register_buffer("feature_keep", torch.ones(N_HEADER))
        if mask_shortcut_features:
            self.feature_keep[shortcut_indices()] = 0.0
        self.feature_keep[self.cat_idx] = 0.0  # categorical goes through one-hot instead
        if use_header:
            self.header_proj = nn.Linear(N_HEADER + n_onehot, d_model)
        if use_bytes:
            # each byte -> small learned embedding, position-wise linear mixes the 64 positions
            self.byte_embed = nn.Embedding(256, byte_embed_dim)
            self.byte_proj = nn.Linear(BYTES_PER_PACKET * byte_embed_dim, d_model)
        self.norm = nn.LayerNorm(d_model)
        self.n_values = [n for _, n in cats]

    def forward(self, header: Tensor, raw_bytes: Tensor) -> Tensor:
        parts = []
        if self.use_header:
            h = header * self.feature_keep
            onehots = [nn.functional.one_hot(header[..., i].round().long().clamp(0, n - 1), n).to(h.dtype)
                       for i, n in zip(self.cat_idx, self.n_values, strict=True)]
            parts.append(self.header_proj(torch.cat([h, *onehots], dim=-1)))
        if self.use_bytes:
            e = self.byte_embed(raw_bytes.long())              # (..., 64, E)
            parts.append(self.byte_proj(e.flatten(-2)))
        return self.norm(sum(parts))
