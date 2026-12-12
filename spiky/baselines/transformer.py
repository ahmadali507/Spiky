"""Causal Transformer baseline (plan Phase 2): 2 layers, d = 64, causal mask, KV cache at inference.

Owner: Person A.

    PacketEmbedding + learned position -> [pre-norm causal self-attention + MLP] x n_layers
                                       -> ClassifierHead (its LayerNorm is the final norm) -> HaltingHead

Attention is written out explicitly (nn.Linear q / k / v / out projections, matmul, softmax) rather
than with nn.TransformerEncoderLayer, for three reasons:
  * `step` needs a KV cache, which nn.TransformerEncoderLayer has no API for; one `_attend` function
    serves both `forward` (all positions, causal mask) and `step` (the new packet against the
    cache), so the two paths agree by construction;
  * nn.MultiheadAttention keeps q / k / v in one raw parameter, which the op counter's nn.Linear
    hooks (spiky/energy/counter.py) cannot see: the baseline's MACs would be under-counted in RQ3;
  * the step graph is plain ops for the ONNX export of Phase 6.

Per-flow state is the point of this baseline for RQ3's memory comparison: the cache holds one key
row and one value row per layer for every packet seen, so it grows O(L) with the flow (bounded by
L_MAX = 64), against the O(1) state of the SSM, the CNN-LSTM and the SNN. `state_floats(t)` gives
its size.

No key-padding mask is needed. With the causal mask a valid packet t < length only attends to
packets <= t, all of which are valid; padded positions produce values that are never read (the
loss and every metric are masked by length), and each attends at least to itself, so no NaN.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from spiky.baselines.registry import register
from spiky.data.contract import L_MAX, Batch, Packet
from spiky.models.base import ModelOutput, StepOutput, StreamingModel
from spiky.models.embedding import PacketEmbedding
from spiky.models.heads import ClassifierHead, HaltingHead


@dataclass
class TransformerConfig:
    num_classes: int = 6
    d_model: int = 64
    n_layers: int = 2
    n_heads: int = 4
    d_ff: int = 256
    dropout: float = 0.1
    max_len: int = L_MAX
    use_header: bool = True
    use_bytes: bool = True
    mask_shortcut_features: bool = False

    def __post_init__(self):
        assert self.d_model % self.n_heads == 0, "d_model must be divisible by n_heads"


class CausalBlock(nn.Module):
    """Pre-norm block: x + attn(norm1(x)), then x + mlp(norm2(x))."""

    def __init__(self, cfg: TransformerConfig):
        super().__init__()
        d = cfg.d_model
        self.n_heads = cfg.n_heads
        self.norm1 = nn.LayerNorm(d)
        self.q_proj = nn.Linear(d, d)
        self.k_proj = nn.Linear(d, d)
        self.v_proj = nn.Linear(d, d)
        self.out_proj = nn.Linear(d, d)
        self.norm2 = nn.LayerNorm(d)
        self.ff1 = nn.Linear(d, cfg.d_ff)
        self.ff2 = nn.Linear(cfg.d_ff, d)
        self.attn_drop = nn.Dropout(cfg.dropout)
        self.drop = nn.Dropout(cfg.dropout)

    def _heads(self, x: Tensor) -> Tensor:
        """(B, T, d) -> (B, heads, T, d / heads)"""
        B, T, d = x.shape
        return x.view(B, T, self.n_heads, d // self.n_heads).transpose(1, 2)

    def _attend(self, q: Tensor, k: Tensor, v: Tensor, causal: bool) -> Tensor:
        """q (B, Tq, d) against k, v (B, Tk, d) -> (B, Tq, d). causal=True needs Tq == Tk."""
        qh, kh, vh = self._heads(q), self._heads(k), self._heads(v)
        att = qh @ kh.transpose(-1, -2) / math.sqrt(qh.shape[-1])            # (B, heads, Tq, Tk)
        if causal:
            T = att.shape[-1]
            future = torch.ones(T, T, dtype=torch.bool, device=att.device).triu(1)
            att = att.masked_fill(future, float("-inf"))
        out = self.attn_drop(torch.softmax(att, dim=-1)) @ vh                # (B, heads, Tq, d / heads)
        B, _, Tq, _ = out.shape
        return self.out_proj(out.transpose(1, 2).reshape(B, Tq, -1))

    def _mlp(self, x: Tensor) -> Tensor:
        return self.ff2(self.drop(F.gelu(self.ff1(self.norm2(x)))))

    def forward(self, x: Tensor) -> Tensor:
        """x (B, L, d) -> (B, L, d), every position attending to itself and the past."""
        h = self.norm1(x)
        x = x + self.drop(self._attend(self.q_proj(h), self.k_proj(h), self.v_proj(h), causal=True))
        return x + self.drop(self._mlp(x))

    def step(self, x: Tensor, k_cache: Tensor, v_cache: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        """x (B, d) the new packet; caches (B, t, d) -> (B, d) and the caches grown by one row."""
        h = self.norm1(x).unsqueeze(1)                                       # (B, 1, d)
        k_cache = torch.cat([k_cache, self.k_proj(h)], dim=1)                # (B, t + 1, d)
        v_cache = torch.cat([v_cache, self.v_proj(h)], dim=1)
        x = x + self.drop(self._attend(self.q_proj(h), k_cache, v_cache, causal=False).squeeze(1))
        return x + self.drop(self._mlp(x)), k_cache, v_cache


class CausalTransformer(StreamingModel):
    def __init__(self, cfg: TransformerConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.embed = PacketEmbedding(cfg.d_model, cfg.use_header, cfg.use_bytes, cfg.mask_shortcut_features)
        self.pos = nn.Embedding(cfg.max_len, cfg.d_model)
        self.drop = nn.Dropout(cfg.dropout)
        self.layers = nn.ModuleList(CausalBlock(cfg) for _ in range(cfg.n_layers))
        self.classifier = ClassifierHead(cfg.d_model, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    # ---- whole sequence -----------------------------------------------------------------
    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        L = batch.seq_len
        assert L <= self.cfg.max_len, f"sequence of {L} packets, max_len is {self.cfg.max_len}"
        t = torch.arange(L, device=batch.header.device)
        x = self.drop(self.embed(batch.header, batch.raw_bytes) + self.pos(t))
        for layer in self.layers:
            x = layer(x)
        logits = self.classifier(x)                                          # (B, L, C)
        return ModelOutput(logits, self.halting(logits, t.expand(logits.shape[0], -1)))

    # ---- one packet ---------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict[str, Any]:
        """Empty KV cache: per layer a key and a value tensor (B, 0, d_model), one row added per packet."""
        empty = lambda: torch.zeros(batch_size, 0, self.cfg.d_model, device=device)  # noqa: E731
        return {"k": [empty() for _ in self.layers], "v": [empty() for _ in self.layers],
                "t": torch.zeros(batch_size, dtype=torch.long, device=device)}

    def step(self, packet: Packet, state: dict[str, Any]) -> StepOutput:
        t = state["t"]
        x = self.drop(self.embed(packet.header, packet.raw_bytes) + self.pos(t.clamp(max=self.cfg.max_len - 1)))
        ks, vs = [], []
        for layer, k, v in zip(self.layers, state["k"], state["v"], strict=True):
            x, k, v = layer.step(x, k, v)
            ks.append(k)
            vs.append(v)
        logits = self.classifier(x)
        return StepOutput(logits, {"k": ks, "v": vs, "t": t + 1}, self.halting(logits, t))

    # ---- accounting helpers for RQ3 (used by the energy step, not by training) ------------
    def state_floats(self, n_packets: int) -> int:
        """Size of the per-flow KV cache after n_packets, in stored values: grows linearly with the flow."""
        return 2 * self.cfg.n_layers * n_packets * self.cfg.d_model

    def attention_macs(self, n_packets: int) -> int:
        """MACs of the attention matmuls over a flow of n_packets, which no nn.Linear hook can see.
        Packet t (1-based) scores t cached keys and mixes t cached values: 2 * t * d_model per layer,
        so the flow total is n_layers * d_model * n * (n + 1): quadratic in the flow length."""
        return self.cfg.n_layers * self.cfg.d_model * n_packets * (n_packets + 1)


@register("transformer", owner="A", purpose="attention baseline, O(L) state per flow")
def build_transformer(num_classes: int, **cfg) -> CausalTransformer:
    return CausalTransformer(TransformerConfig(num_classes=num_classes, **cfg))
