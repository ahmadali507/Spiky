"""Standard SNN baseline (plan Phase 2): recurrent LIF network, same hybrid spike encoder, no SSM.

Owner: Person A. Status: skeleton. This is the "spiking without the state-space model" control.
Reuse `HybridSpikeEncoder` (so the input spikes are identical to the student's) and the `LIF`
neuron in `spiky/models/spiking/neurons.py` (ATan surrogate, soft reset); SpikingJelly is optional.
Mark the class `is_spiking = True` so `SpikeRecorder` counts its spikes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from torch import nn

from spiky.baselines.registry import register
from spiky.data.contract import Batch, Packet
from spiky.models.base import ModelOutput, SpikingModuleMixin, StepOutput, StreamingModel
from spiky.models.heads import ClassifierHead, HaltingHead
from spiky.models.spiking.encoder import EncoderConfig, HybridSpikeEncoder
from spiky.models.spiking.neurons import LIF


@dataclass
class SnnConfig:
    num_classes: int = 6
    hidden: int = 128
    n_layers: int = 2
    beta: float = 0.9
    threshold: float = 1.0
    dropout: float = 0.1


class RecurrentLifNetwork(SpikingModuleMixin, StreamingModel):
    def __init__(self, cfg: SnnConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.encoder = HybridSpikeEncoder(EncoderConfig())
        d_in = self.encoder.out_dim
        self.layers = nn.ModuleList()
        self.recurrent = nn.ModuleList()
        self.neurons = nn.ModuleList()
        for i in range(cfg.n_layers):
            self.layers.append(nn.Linear(d_in if i == 0 else cfg.hidden, cfg.hidden, bias=False))
            self.recurrent.append(nn.Linear(cfg.hidden, cfg.hidden, bias=False))
            self.neurons.append(LIF(beta=cfg.beta, threshold=cfg.threshold))
        self.classifier = ClassifierHead(cfg.hidden, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        # TODO(A): loop over packets with step() (L <= 64, a python loop is fine) or write a batched scan
        raise NotImplementedError("RecurrentLifNetwork.forward: see TODO(A) in spiky/baselines/snn.py")

    def init_state(self, batch_size: int, device) -> Any:
        # TODO(A): encoder state + per-layer (membrane, last spikes)
        raise NotImplementedError

    def step(self, packet: Packet, state: Any) -> StepOutput:
        raise NotImplementedError


@register("snn", owner="A", purpose="spiking without an SSM (recurrent LIF, same encoder)", implemented=False)
def build_snn(num_classes: int, **cfg) -> RecurrentLifNetwork:
    return RecurrentLifNetwork(SnnConfig(num_classes=num_classes, **cfg))
