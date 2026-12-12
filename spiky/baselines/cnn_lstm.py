"""1D-CNN + LSTM streaming baseline (plan Phase 2): causal, a prediction at every packet.

Owner: Person A.

    PacketEmbedding -> [causal Conv1d(k) -> ReLU -> Dropout] x conv_layers -> LSTM -> ClassifierHead
                                                                                   -> HaltingHead

What keeps it comparable with the teacher:
  * same PacketEmbedding (header + masked bytes -> d_model), same ClassifierHead and HaltingHead
  * strictly causal: every conv pads on the left only, so the logits at packet t depend on packets
    <= t and padded packets past a flow's end can never reach a valid position
  * ~124K parameters in conv + LSTM with the defaults (teacher blocks: ~131K), so RQ1 compares
    architectures and not size

Per-flow state is O(1) in the flow length: one (k-1)-packet ring buffer per conv layer and the
LSTM's (h, c). `forward` zero-pads on the left exactly as `step` starts from zero ring buffers, so
the two paths agree to float precision (tests/test_model_registry.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as F
from torch import nn

from spiky.baselines.registry import register
from spiky.data.contract import Batch, Packet
from spiky.models.base import ModelOutput, StepOutput, StreamingModel
from spiky.models.embedding import PacketEmbedding
from spiky.models.heads import ClassifierHead, HaltingHead


@dataclass
class CnnLstmConfig:
    num_classes: int = 6
    d_model: int = 64
    conv_kernel: int = 3
    conv_channels: int = 64
    conv_layers: int = 2
    lstm_hidden: int = 128
    lstm_layers: int = 1
    dropout: float = 0.1
    use_header: bool = True
    use_bytes: bool = True
    mask_shortcut_features: bool = False

    def __post_init__(self):
        assert self.conv_kernel >= 1 and self.conv_layers >= 1 and self.lstm_layers >= 1


class CnnLstm(StreamingModel):
    def __init__(self, cfg: CnnLstmConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.embed = PacketEmbedding(cfg.d_model, cfg.use_header, cfg.use_bytes, cfg.mask_shortcut_features)
        # no padding inside the convs: forward pads on the left, step feeds a (k-1)-packet ring buffer
        self.convs = nn.ModuleList(
            nn.Conv1d(cfg.d_model if i == 0 else cfg.conv_channels, cfg.conv_channels, cfg.conv_kernel)
            for i in range(cfg.conv_layers))
        self.drop = nn.Dropout(cfg.dropout)
        self.lstm = nn.LSTM(cfg.conv_channels, cfg.lstm_hidden, cfg.lstm_layers, batch_first=True,
                            dropout=cfg.dropout if cfg.lstm_layers > 1 else 0.0)
        self.classifier = ClassifierHead(cfg.lstm_hidden, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    # ---- whole sequence -----------------------------------------------------------------
    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        x = self.embed(batch.header, batch.raw_bytes).transpose(1, 2)        # (B, d_model, L)
        pad = self.cfg.conv_kernel - 1
        for conv in self.convs:
            x = self.drop(F.relu(conv(F.pad(x, (pad, 0)))))                  # causal: left padding only
        y, _ = self.lstm(x.transpose(1, 2))                                  # (B, L, H), zero initial state
        logits = self.classifier(y)                                          # (B, L, C)
        t = torch.arange(logits.shape[1], device=logits.device).expand(logits.shape[0], -1)
        return ModelOutput(logits, self.halting(logits, t))

    # ---- one packet ---------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict[str, Any]:
        cfg = self.cfg
        z = lambda *shape: torch.zeros(*shape, device=device)  # noqa: E731
        return {"conv": [z(batch_size, conv.in_channels, cfg.conv_kernel - 1) for conv in self.convs],
                "h": z(cfg.lstm_layers, batch_size, cfg.lstm_hidden),
                "c": z(cfg.lstm_layers, batch_size, cfg.lstm_hidden),
                "t": torch.zeros(batch_size, dtype=torch.long, device=device)}

    def step(self, packet: Packet, state: dict[str, Any]) -> StepOutput:
        x = self.embed(packet.header, packet.raw_bytes)                      # (B, d_model)
        bufs = []
        for conv, buf in zip(self.convs, state["conv"], strict=True):
            buf = torch.cat([buf, x.unsqueeze(-1)], dim=-1)                  # (B, C_in, k)
            x = self.drop(F.relu(conv(buf).squeeze(-1)))                     # a real Conv1d call: hooks see it
            bufs.append(buf[..., 1:])
        y, (h, c) = self.lstm(x.unsqueeze(1), (state["h"], state["c"]))
        logits = self.classifier(y.squeeze(1))
        p_halt = self.halting(logits, state["t"])
        return StepOutput(logits, {"conv": bufs, "h": h, "c": c, "t": state["t"] + 1}, p_halt)

    def manual_ops_per_packet(self) -> dict[str, int]:
        """Arithmetic outside nn.Linear / nn.Conv1d, invisible to the hook counter (spiky/energy/counter.py):
        the LSTM. Per packet and flow, per layer: 4 gates x hidden x (input + hidden) MACs for the gate
        pre-activations, plus 3 x hidden multiplies for f*c, i*g and o*tanh(c). Same convention as the
        spiking model's `manual_ops_per_packet` (mac / acc per packet)."""
        cfg, mac = self.cfg, 0
        for layer in range(cfg.lstm_layers):
            d_in = cfg.conv_channels if layer == 0 else cfg.lstm_hidden
            mac += 4 * cfg.lstm_hidden * (d_in + cfg.lstm_hidden) + 3 * cfg.lstm_hidden
        return {"mac": mac, "acc": 0}


@register("cnn_lstm", owner="A", purpose="streaming deep baseline (causal 1D-CNN + LSTM)")
def build_cnn_lstm(num_classes: int, **cfg) -> CnnLstm:
    return CnnLstm(CnnLstmConfig(num_classes=num_classes, **cfg))
