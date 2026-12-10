"""Causal Transformer baseline (plan Phase 2): 2 layers, d = 64, causal mask, KV cache at inference.

Owner: Person A.  Status: skeleton. The O(L) per-flow state (the KV cache) is the point of this
baseline for RQ3's memory comparison, so `init_state` / `step` must really carry the cache.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from torch import nn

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
    d_ff: int = 128
    dropout: float = 0.1
    max_len: int = L_MAX
    use_header: bool = True
    use_bytes: bool = True
    mask_shortcut_features: bool = False


class CausalTransformer(StreamingModel):
    def __init__(self, cfg: TransformerConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.embed = PacketEmbedding(cfg.d_model, cfg.use_header, cfg.use_bytes, cfg.mask_shortcut_features)
        self.pos = nn.Embedding(cfg.max_len, cfg.d_model)
        layer = nn.TransformerEncoderLayer(cfg.d_model, cfg.n_heads, cfg.d_ff, cfg.dropout, batch_first=True,
                                           norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, cfg.n_layers)
        self.classifier = ClassifierHead(cfg.d_model, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        # TODO(A): embed + pos -> encoder with a causal mask (and key padding from batch.mask()) -> heads
        raise NotImplementedError("CausalTransformer.forward: see TODO(A) in spiky/baselines/transformer.py")

    def init_state(self, batch_size: int, device) -> Any:
        # TODO(A): per-layer K/V cache tensors of shape (B, 0, d_model) that grow by one row per step
        raise NotImplementedError

    def step(self, packet: Packet, state: Any) -> StepOutput:
        # TODO(A): attend from the new token to the cache; nn.TransformerEncoderLayer has no cache API, so
        # write the attention explicitly (q from the new token, k/v = cache + new) for the step path.
        raise NotImplementedError


@register("transformer", owner="A", purpose="attention baseline, O(L) state per flow", implemented=False)
def build_transformer(num_classes: int, **cfg) -> CausalTransformer:
    return CausalTransformer(TransformerConfig(num_classes=num_classes, **cfg))
