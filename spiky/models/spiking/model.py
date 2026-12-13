"""Spiking Mamba student and the non-selective spiking SSM control, under the model contract.

    encoder (563 ternary channels) -> input_proj (spikes in) -> residual stream x_0 (d_model)
    for each block:  x <- x + SpikingMambaBlock(x)
    logits_t = classifier(x_t)        a d_model x C linear on the integer residual stream (the
                                      accumulated output spikes), the one small dense readout
    p_halt_t = halting([softmax(logits_t), margin, log t, per-layer output spike rate_t])

Registered as `spiking_mamba` and `spiking_ssm_nonselective`; the latter is the same class with
`selective=False` (plan Section 8.1: the control must share the student's code path exactly).
"""

from __future__ import annotations

import torch
from torch import Tensor, nn

from spiky.data.contract import Batch, Packet
from spiky.models.base import ModelOutput, StepOutput, StreamingModel
from spiky.models.heads import HaltingHead
from spiky.models.spiking.block import SpikingMambaBlock, SpikingMambaConfig
from spiky.models.spiking.encoder import EncoderConfig, HybridSpikeEncoder


class SpikingMamba(StreamingModel):
    def __init__(self, cfg: SpikingMambaConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.encoder = HybridSpikeEncoder(EncoderConfig(
            n_levels=cfg.n_levels, theta_init=cfg.theta_init, level_every_packet=cfg.level_every_packet,
            use_bytes=cfg.use_bytes, mask_shortcut_features=cfg.mask_shortcut_features,
            surrogate_alpha=cfg.surrogate_alpha))
        self.input_proj = nn.Linear(self.encoder.out_dim, cfg.d_model, bias=False)   # spikes in: accumulates
        self.layers = nn.ModuleList(SpikingMambaBlock(cfg) for _ in range(cfg.n_layers))
        self.classifier = nn.Linear(cfg.d_model, cfg.num_classes)
        self.halting = HaltingHead(cfg.num_classes, extra_dim=cfg.n_layers)

    @property
    def selective(self) -> bool:
        return self.cfg.selective

    # ---- whole sequence ------------------------------------------------------------------
    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        s = self.encoder(batch.header, batch.raw_bytes)              # (B, L, 563)
        x = self.input_proj(s)
        mask = batch.mask()                                          # BN statistics over real packets only
        states, rates = [], []
        for layer in self.layers:
            y, st, rate = layer(x, return_states=return_states, mask=mask)
            x = x + y
            rates.append(rate)
            if return_states:
                states.append(st)
        logits = self.classifier(x)                                  # (B, L, C)
        rates = torch.stack(rates, -1)                               # (B, L, n_layers)
        t = torch.arange(logits.shape[1], device=logits.device).expand(logits.shape[0], -1)
        p_halt = self.halting(logits, t, rates)
        return ModelOutput(logits, p_halt, states if return_states else None, aux={"output_spike_rate": rates})

    # ---- one packet ----------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict:
        return {"enc": self.encoder.init_state(batch_size, device),
                "layers": [layer.init_state(batch_size, device) for layer in self.layers],
                "t": torch.zeros(batch_size, dtype=torch.long, device=device)}

    def step(self, packet: Packet, state: dict) -> StepOutput:
        s, enc = self.encoder.step(packet.header, packet.raw_bytes, state["enc"])
        x = self.input_proj(s)
        new_layers, rates = [], []
        for layer, st in zip(self.layers, state["layers"], strict=True):
            y, st, rate = layer.step(x, st)
            x = x + y
            new_layers.append(st)
            rates.append(rate)
        logits = self.classifier(x)
        rates = torch.stack(rates, -1)                               # (B, n_layers)
        p_halt = self.halting(logits, state["t"], rates)
        return StepOutput(logits, {"enc": enc, "layers": new_layers, "t": state["t"] + 1}, p_halt,
                          aux={"output_spike_rate": rates})

    def manual_ops_per_packet(self) -> dict[str, int]:
        """Per-packet arithmetic outside nn.Linear / nn.Conv1d, summed over blocks (for the energy counter)."""
        tot = {"mac": 0, "acc": 0}
        for layer in self.layers:
            for k, v in layer.manual_ops_per_packet().items():
                tot[k] += v
        return tot

    def ssm_states(self, batch: Batch) -> list[Tensor]:
        """Per-layer integer-to-be states u (B, L, d_inner, d_state): the tensors Stage 2 aligns
        with the teacher's h (same shapes, see tests/test_spiking_block.py)."""
        return self.forward(batch, return_states=True).states


# ---- registry entries (spiky/baselines/registry.py) -------------------------------------------
from spiky.baselines.registry import register  # noqa: E402


@register("spiking_mamba", owner="B", purpose="Spiking Mamba student: selective shift-leak SSM on spikes")
def build_spiking_mamba(num_classes: int, **cfg) -> SpikingMamba:
    return SpikingMamba(SpikingMambaConfig(num_classes=num_classes, **cfg))


@register("spiking_ssm_nonselective", owner="B",
          purpose="RQ1 control: the same spiking block with time-invariant dt, B, C")
def build_spiking_ssm_nonselective(num_classes: int, **cfg) -> SpikingMamba:
    cfg.pop("selective", None)
    return SpikingMamba(SpikingMambaConfig(num_classes=num_classes, selective=False, **cfg))
