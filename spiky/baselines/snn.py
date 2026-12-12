"""Standard SNN baseline (plan Phase 2): recurrent LIF network, same hybrid spike encoder, no SSM.

Owner: Person A. This is the "spiking without the state-space model" control: it receives exactly
the input spikes the Spiking Mamba student receives and uses the same neuron, so a gap between the
two is due to the selective SSM block and not to the front end or the spike mechanism.

    HybridSpikeEncoder (563 binary / ternary channels, identical to the student's)
    for each layer l:   I_t = BN(W_l in_t) + R_l s_{t-1}        feed-forward + recurrent current
                        s_t = LIF(I_t)                          soft reset, ATan surrogate
    r_t      = readout_beta * r_{t-1} + s_t^(last)              non-spiking leaky readout trace
    logits_t = ClassifierHead(r_t),  p_halt_t = HaltingHead(logits_t, t)

Design choices:
  * The neuron is `spiky.models.spiking.neurons.LIF`, the student's own (ADR 0001). SpikingJelly's
    LIF node has the same dynamics and the same ATan surrogate, so it is not needed here.
  * `W_l` and `R_l` are nn.Linear layers whose input is spikes, so the op counter's hooks count them
    as synaptic operations (accumulates), not MACs.
  * BatchNorm sits on the feed-forward current before the LIF, as in the student (the plan's
    mitigation for dead or saturated spikes). Its training statistics are taken over *valid*
    packets only: a batch is padded to its longest flow, and padded packets carry an almost
    constant spike vector that would otherwise dominate the statistics on short-flow datasets.
    In eval mode it is a fixed per-channel affine map (it folds into `W_l` and the threshold), so
    a quiet flow stays quiet and `step` equals `forward` exactly.
  * Layers are evaluated one after the other over the whole sequence in `forward` (a layer's
    recurrence only needs its own past spikes), and packet by packet in `step`; the arithmetic per
    packet is the same.

Per-flow state is O(1) in the flow length: per layer a membrane and the last spikes, plus the
readout trace. `model.spiking_modules()` is the encoder and the LIFs, which is what SpikeRecorder
hooks; the model class itself must not be marked `is_spiking` (its output is not a spike tensor).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from spiky.baselines.registry import register
from spiky.data.contract import Batch, Packet
from spiky.models.base import ModelOutput, StepOutput, StreamingModel
from spiky.models.heads import ClassifierHead, HaltingHead
from spiky.models.spiking.encoder import EncoderConfig, HybridSpikeEncoder
from spiky.models.spiking.neurons import LIF


@dataclass
class SnnConfig:
    num_classes: int = 6
    hidden: int = 128
    n_layers: int = 2
    beta: float = 0.9                 # membrane leak of the hidden LIFs
    threshold: float = 1.0
    learn_thresholds: bool = True
    readout_beta: float = 0.9         # leak of the non-spiking readout trace
    norm: bool = True                 # BatchNorm on the feed-forward current (False: none)
    dropout: float = 0.1
    surrogate_alpha: float = 2.0
    # encoder (spiky/models/spiking/encoder.py), same flags as the student
    n_levels: int = 4
    theta_init: float = 0.1
    level_every_packet: bool = False
    use_bytes: bool = True
    mask_shortcut_features: bool = False

    def __post_init__(self):
        assert self.n_layers >= 1 and 0.0 <= self.beta <= 1.0 and 0.0 <= self.readout_beta <= 1.0


def _bn_eval(bn: nn.BatchNorm1d, x: Tensor) -> Tensor:
    """The eval-mode affine map of a BatchNorm, whatever mode the module is in. x (..., H)."""
    return F.batch_norm(x.reshape(-1, x.shape[-1]), bn.running_mean, bn.running_var, bn.weight, bn.bias,
                        False, 0.0, bn.eps).view(x.shape)


def _bn_valid(bn: nn.BatchNorm1d, x: Tensor, mask: Tensor) -> Tensor:
    """BatchNorm over x (B, L, H). Training: statistics from valid packets only (mask (B, L)), and
    padded positions get zero current. Eval: the running-statistics affine map at every position."""
    if not bn.training or int(mask.sum()) < 2:      # a lone 1-packet flow has no batch statistics
        return _bn_eval(bn, x)
    out = torch.zeros_like(x)
    out[mask] = bn(x[mask])
    return out


class RecurrentLifNetwork(StreamingModel):
    def __init__(self, cfg: SnnConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.encoder = HybridSpikeEncoder(EncoderConfig(
            n_levels=cfg.n_levels, theta_init=cfg.theta_init, level_every_packet=cfg.level_every_packet,
            use_bytes=cfg.use_bytes, mask_shortcut_features=cfg.mask_shortcut_features,
            surrogate_alpha=cfg.surrogate_alpha))
        d_in = self.encoder.out_dim
        self.layers = nn.ModuleList()
        self.recurrent = nn.ModuleList()
        self.norms = nn.ModuleList()
        self.neurons = nn.ModuleList()
        for i in range(cfg.n_layers):
            self.layers.append(nn.Linear(d_in if i == 0 else cfg.hidden, cfg.hidden, bias=False))   # spikes in
            self.recurrent.append(nn.Linear(cfg.hidden, cfg.hidden, bias=False))                    # spikes in
            self.norms.append(nn.BatchNorm1d(cfg.hidden) if cfg.norm else nn.Identity())
            self.neurons.append(LIF(v_th=cfg.threshold, beta=cfg.beta, alpha=cfg.surrogate_alpha,
                                    learn_threshold=cfg.learn_thresholds))
        self.classifier = ClassifierHead(cfg.hidden, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    # ---- whole sequence -----------------------------------------------------------------
    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        cfg = self.cfg
        B, mask = batch.batch_size, batch.mask()
        x = self.encoder(batch.header, batch.raw_bytes)                      # (B, L, 563) spikes
        for lin, rec, norm, lif in zip(self.layers, self.recurrent, self.norms, self.neurons, strict=True):
            ff = lin(x)                                                      # (B, L, H), one call for all packets
            if cfg.norm:
                ff = _bn_valid(norm, ff, mask)
            s = ff.new_zeros(B, cfg.hidden)
            v = ff.new_zeros(B, cfg.hidden)
            out = []
            for ff_t in ff.unbind(1):                                        # the recurrence needs s_{t-1}
                s, v = lif.step(ff_t + rec(s), v)
                out.append(s)
            x = torch.stack(out, 1)                                          # (B, L, H) spikes
        r = x.new_zeros(B, cfg.hidden)
        trace = []
        for s_t in x.unbind(1):
            r = cfg.readout_beta * r + s_t
            trace.append(r)
        logits = self.classifier(torch.stack(trace, 1))                      # (B, L, C)
        t = torch.arange(logits.shape[1], device=logits.device).expand(B, -1)
        return ModelOutput(logits, self.halting(logits, t))

    # ---- one packet ---------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict[str, Any]:
        """Zero membranes equal the LIF's "no membrane yet" path, so the state is all tensors (the
        encoder's previous header is the one None leaf, as in the student)."""
        z = lambda: torch.zeros(batch_size, self.cfg.hidden, device=device)  # noqa: E731
        return {"enc": self.encoder.init_state(batch_size, device),
                "layers": [{"s": z(), "v": z()} for _ in self.layers],
                "r": z(),
                "t": torch.zeros(batch_size, dtype=torch.long, device=device)}

    def step(self, packet: Packet, state: dict[str, Any]) -> StepOutput:
        cfg = self.cfg
        x, enc = self.encoder.step(packet.header, packet.raw_bytes, state["enc"])
        new_layers = []
        for lin, rec, norm, lif, st in zip(self.layers, self.recurrent, self.norms, self.neurons,
                                           state["layers"], strict=True):
            ff = lin(x)
            if cfg.norm:
                ff = _bn_eval(norm, ff)                                      # streaming = inference: affine only
            x, v = lif.step(ff + rec(st["s"]), st["v"])
            new_layers.append({"s": x, "v": v})
        r = cfg.readout_beta * state["r"] + x
        logits = self.classifier(r)
        p_halt = self.halting(logits, state["t"])
        return StepOutput(logits, {"enc": enc, "layers": new_layers, "r": r, "t": state["t"] + 1}, p_halt)


@register("snn", owner="A", purpose="spiking without an SSM (recurrent LIF, same encoder)")
def build_snn(num_classes: int, **cfg) -> RecurrentLifNetwork:
    return RecurrentLifNetwork(SnnConfig(num_classes=num_classes, **cfg))
