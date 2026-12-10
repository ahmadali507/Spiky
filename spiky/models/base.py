"""Model contract v0.1 (owned by Person B). See docs/contracts/model_contract.md.

Every model in the project (teacher Mamba, Spiking Mamba, the non-selective control, the
fixed first-k Mamba, and Person A's baselines) implements `StreamingModel`:

    out = model(batch)                      # ModelOutput: logits per packet, p_halt per packet
    state = model.init_state(B, device)
    step = model.step(packet, state)        # StepOutput: logits (B,C), new state, p_halt (B,)

The evaluation harness, the energy counter and the ONNX export only ever talk to these two
methods, so a model can be swapped without touching them. `forward` and a loop of `step`
must agree to numerical precision (tests/test_teacher.py checks this for every model).

Spike accounting: any module whose *output tensor is spikes* sets `is_spiking = True`
(use `SpikingModuleMixin`). `spiky.metrics.spikes.SpikeRecorder` attaches forward hooks to
all such modules and records per-flow spike counts, which is what RQ3 needs.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import torch
from torch import Tensor, nn

from spiky.data.contract import Batch, Packet


@dataclass
class ModelOutput:
    logits: Tensor                       # (B, L, C) class logits after each packet
    p_halt: Tensor                       # (B, L) probability that the current answer is final
    states: list[Tensor] | None = None   # per-layer SSM states (B, L, d_inner, d_state) if requested
    aux: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepOutput:
    logits: Tensor        # (B, C)
    state: Any            # opaque, passed back into the next step
    p_halt: Tensor        # (B,)
    aux: dict[str, Any] = field(default_factory=dict)


class SpikingModuleMixin:
    """Marker for modules whose forward output is a spike tensor (values in {0,1} or {-1,0,1})."""

    is_spiking: bool = True


class StreamingModel(nn.Module, ABC):
    num_classes: int

    @abstractmethod
    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        """Whole-sequence forward (training). Must equal running `step` over packets."""

    @abstractmethod
    def init_state(self, batch_size: int, device: torch.device | str) -> Any:
        """Fresh per-flow state (the O(1)-in-L memory that an edge device keeps per flow)."""

    @abstractmethod
    def step(self, packet: Packet, state: Any) -> StepOutput:
        """Consume one packet per flow and return the updated prediction (inference)."""

    @torch.no_grad()
    def forward_by_steps(self, batch: Batch) -> ModelOutput:
        """Reference implementation of forward via `step`; used by tests and the harness."""
        B, L = batch.batch_size, batch.seq_len
        state = self.init_state(B, batch.header.device)
        logits, halts = [], []
        for t in range(L):
            out = self.step(batch.packet(t), state)
            state = out.state
            logits.append(out.logits)
            halts.append(out.p_halt)
        return ModelOutput(torch.stack(logits, 1), torch.stack(halts, 1))

    def count_parameters(self, trainable_only: bool = True) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad or not trainable_only)

    def spiking_modules(self) -> dict[str, nn.Module]:
        return {n: m for n, m in self.named_modules() if getattr(m, "is_spiking", False)}
