"""1D-CNN + LSTM streaming baseline (plan Phase 2): causal, a prediction at every packet.

Owner: Person A.  Status: skeleton. Fill in `__init__`, `forward`, `init_state`, `step`, then set
`implemented = True` on the register line; `pytest tests/test_model_registry.py` checks the contract.

Design notes that keep it comparable with the teacher:
  * same PacketEmbedding (header + masked bytes -> d_model), same ClassifierHead and HaltingHead
  * causal Conv1d over packets (left padding only) -> LSTM; `step` carries (conv ring buffer, (h, c))
  * parameter budget in the same range as the teacher (~130K) so RQ1 compares architectures, not size
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
    lstm_hidden: int = 96
    lstm_layers: int = 1
    dropout: float = 0.1
    use_header: bool = True
    use_bytes: bool = True
    mask_shortcut_features: bool = False


class CnnLstm(StreamingModel):
    def __init__(self, cfg: CnnLstmConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.embed = PacketEmbedding(cfg.d_model, cfg.use_header, cfg.use_bytes, cfg.mask_shortcut_features)
        self.conv = nn.Conv1d(cfg.d_model, cfg.conv_channels, cfg.conv_kernel)  # apply with left padding only
        self.lstm = nn.LSTM(cfg.conv_channels, cfg.lstm_hidden, cfg.lstm_layers, batch_first=True,
                            dropout=cfg.dropout if cfg.lstm_layers > 1 else 0.0)
        self.classifier = ClassifierHead(cfg.lstm_hidden, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        # TODO(A): embed -> causal conv (F.pad left by kernel-1) -> LSTM -> per-packet logits + p_halt
        raise NotImplementedError("CnnLstm.forward: see TODO(A) in spiky/baselines/cnn_lstm.py")

    def init_state(self, batch_size: int, device) -> Any:
        # TODO(A): return {"conv": zeros(B, d_model, kernel-1), "h": zeros, "c": zeros}
        raise NotImplementedError

    def step(self, packet: Packet, state: Any) -> StepOutput:
        # TODO(A): one packet through the same path; must match forward() to 1e-5 (the contract test)
        raise NotImplementedError


@register("cnn_lstm", owner="A", purpose="streaming deep baseline (causal 1D-CNN + LSTM)", implemented=False)
def build_cnn_lstm(num_classes: int, **cfg) -> CnnLstm:
    return CnnLstm(CnnLstmConfig(num_classes=num_classes, **cfg))
