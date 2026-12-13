"""Spiking Mamba block v0, float training path (plan Sections 3.2-3.5; ADR 0005).

One block, per packet t, with s_t the block's input spikes (d_model binary):

    x_t, z_t   = in_proj(s_t)                         spikes in -> accumulates only
    x_t        -> LIF_x -> spikes -> causal depthwise conv (k taps, spikes in) -> LIF_conv -> c_t
    dt_t, B_t, C_t = selectivity(c_t)                 8-bit projections of spikes; dt = clamp(softplus(.)) (ADR 0011)
    k_t        = clamp(round(-log2(1 - exp(dt_t A))), 1, 8)       straight-through estimator
    u_t        = u_{t-1} - (u_{t-1} >> k_t) + (dt_t B_t) c_t     the corrected shift-leak scan
    y_t        = <C_t, u_t> + D c_t                    the only multiplier path (INT8 x INT16 later)
    o_t        = LIF_out(y_t)                          threshold and soft reset on the OUTPUT, u stays a faithful state
    g_t        = H(z_t - th_gate)                      binary gate, applied as a mask
    out_t      = out_proj(o_t AND g_t)                 spikes in -> accumulates only; added to the residual stream

The non-selective control (`selective=False`) runs exactly this code with dt, B, C as time-invariant
parameters instead of projections of c_t, so RQ1 compares selectivity and nothing else.

Phase 5 ablation flags: `beta_form="naive"` (u >> k, the broken decay), `reset_on="state"`
(reset the SSM state instead of the output membrane), `spike_before_conv=False` (conv on the
dense in_proj output, i.e. MACs instead of accumulates).

Normalisation: BatchNorm before every LIF (the risk-table mitigation for dead or saturated
spikes). Every BN normalises with statistics over all real packets of the batch at once (padding
excluded), in training as in the running averages eval uses, so the two modes compute the same
function; in eval mode every BN is a per-channel affine map and folds into the preceding
projection and the LIF threshold for Stage 3.

Why not one BN call per packet inside the time loop (v0 did that for the BNs after the conv and
after the readout): in training each packet position was then normalised with its own batch
statistics, which differ a lot between packet 1 and packet 64 (the readout grows as the state
fills) and include the padded flows, while eval uses one running average over all positions. The
network learned to rely on the per-position normalisation and lost most of its accuracy in eval
(Edge-IIoTset Stage 1: macro-F1 0.31 in eval against 0.66 with batch statistics on the very training
flows). Pooling the statistics over time removes that train/eval gap.

`forward` (whole sequence) runs in phases: the time-parallel parts (projections, conv, BN, the
selectivity) on the whole sequence at once, and only the recurrences (the LIFs and the shift-leak
scan) in time loops. Nothing after a BN feeds back into an earlier recurrence, so this is the same
function as running `_core_step` packet by packet (what `step` does), which the tests check in eval
mode. The `reset_on="state"` ablation does feed the output spikes back into the state and keeps the
per-packet loop (`_forward_per_packet`, BNs per packet as in v0).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from spiky.models.base import SpikingModuleMixin
from spiky.models.spiking.neurons import LIF, spike_fn
from spiky.models.spiking.shift_leak import (
    K_MAX,
    K_MIN,
    k_from_abar,
    shift_leak_step,
    wrong_shift_leak_step,
)


@dataclass
class SpikingMambaConfig:
    num_classes: int = 6
    d_model: int = 64
    n_layers: int = 4
    d_state: int = 16
    expand: int = 2
    d_conv: int = 4
    dt_rank: int | None = None       # None -> ceil(d_model / 16)
    dt_min: float = 1e-3             # init range of dt (log-uniform), as in the teacher
    dt_max: float = 1e-1
    dt_floor: float = 1e-4           # lower clamp of dt (keeps abar < 1)
    dt_clip: float = 0.5             # upper clamp of dt
    dt_param: str = "softplus"       # dt = clamp(softplus(raw)) as the teacher (ADR 0011) | "clamp" (v0)
    selective: bool = True           # False -> non-selective spiking SSM (RQ1 control)
    beta_form: str = "shift_leak"    # "shift_leak" (beta = 1 - 2^-k) | "naive" (beta = 2^-k): Phase 5 ablation
    reset_on: str = "output"         # "output" (plan 3.5) | "state": Phase 5 ablation
    spike_before_conv: bool = True   # LIF between in_proj and the conv so the conv is accumulate-only
    v_th: float = 1.0
    lif_beta: float = 0.5            # membrane leak of the LIFs on the x / conv / output paths
    learn_thresholds: bool = True
    surrogate_alpha: float = 2.0
    bn_momentum_in_loop: float = 0.01
    # encoder (spiky/models/spiking/encoder.py)
    n_levels: int = 4
    theta_init: float = 0.1
    level_every_packet: bool = False
    use_bytes: bool = True
    mask_shortcut_features: bool = False

    @property
    def d_inner(self) -> int:
        return self.expand * self.d_model

    @property
    def dt_rank_(self) -> int:
        return self.dt_rank or math.ceil(self.d_model / 16)

    def to_dict(self) -> dict:
        return asdict(self)

    def __post_init__(self):
        assert self.beta_form in ("shift_leak", "naive"), self.beta_form
        assert self.reset_on in ("output", "state"), self.reset_on
        assert self.dt_param in ("softplus", "clamp"), self.dt_param


def masked_bn(bn: nn.BatchNorm1d, x: Tensor, mask: Tensor | None) -> Tensor:
    """BatchNorm over the channel (last) axis of x (B, L, C) with statistics over the real packets only.

    Training with a mask: mean and variance over the rows where mask (B, L) is True (and the running
    averages updated from them exactly as nn.BatchNorm1d would), then every row, padding included,
    normalised with them; that is what eval does with the running averages, so the two modes treat
    padded rows alike too. Eval, or no mask: plain BN.
    """
    C = x.shape[-1]
    flat = x.reshape(-1, C)
    if not bn.training or mask is None:
        return bn(flat).view_as(x)
    valid = flat[mask.reshape(-1)]
    n = valid.shape[0]
    mean, var = valid.mean(0), valid.var(0, unbiased=False)
    if bn.track_running_stats:
        with torch.no_grad():
            bn.num_batches_tracked += 1
            mom = bn.momentum if bn.momentum is not None else 1.0 / float(bn.num_batches_tracked)
            bn.running_mean.lerp_(mean, mom)
            bn.running_var.lerp_(var * n / max(n - 1, 1), mom)
    out = (flat - mean) * torch.rsqrt(var + bn.eps)
    if bn.affine:
        out = out * bn.weight + bn.bias
    return out.view_as(x)


def clamp_ste(x: Tensor, lo: float, hi: float) -> Tensor:
    """clamp(x, lo, hi) in the forward pass, identity gradient in the backward pass.

    The piecewise-linear replacement of softplus for dt (plan 3.3). A plain clamp has zero
    gradient outside [lo, hi], which leaves a channel whose dt drifted below the floor stuck
    there for good; the straight-through gradient lets it recover. At inference it is a clamp.
    """
    return x + (x.clamp(lo, hi) - x).detach()


class ThresholdGate(SpikingModuleMixin, nn.Module):
    """Stateless binary gate g = H(z - th): the spiking replacement of Mamba's SiLU(z) multiplier."""

    def __init__(self, v_th: float = 1.0, learn: bool = True, alpha: float = 2.0):
        super().__init__()
        self.alpha = alpha
        th = torch.tensor(float(v_th))
        self.v_th = nn.Parameter(th) if learn else th
        if not learn:
            self.register_buffer("v_th_buf", th)

    @property
    def threshold(self) -> Tensor:
        return self.v_th if isinstance(self.v_th, nn.Parameter) else self.v_th_buf

    def forward(self, z: Tensor) -> Tensor:
        return spike_fn(z - self.threshold, self.alpha)


class SpikingMambaBlock(nn.Module):
    def __init__(self, cfg: SpikingMambaConfig):
        super().__init__()
        self.cfg = cfg
        d, di, ds, r = cfg.d_model, cfg.d_inner, cfg.d_state, cfg.dt_rank_
        lif = dict(v_th=cfg.v_th, beta=cfg.lif_beta, alpha=cfg.surrogate_alpha, learn_threshold=cfg.learn_thresholds)
        # --- input side (time-parallel given the block input sequence) ---
        self.bn_in = nn.BatchNorm1d(d)
        self.lif_in = LIF(**lif)                                   # residual stream -> input spikes
        self.in_proj = nn.Linear(d, 2 * di, bias=False)            # spikes in: accumulates
        self.bn_x = nn.BatchNorm1d(di)
        self.bn_z = nn.BatchNorm1d(di)
        # --- inside the time loop ---
        self.lif_x = LIF(**lif) if cfg.spike_before_conv else None
        # depthwise causal conv applied to a (k-1)-packet ring buffer: a real Conv1d call per packet,
        # so Person A's op counter sees it as a Conv1d on spike input (accumulates only)
        self.conv1d = nn.Conv1d(di, di, cfg.d_conv, groups=di, bias=True)
        self.bn_conv = nn.BatchNorm1d(di, momentum=cfg.bn_momentum_in_loop)
        self.lif_conv = LIF(**lif)
        if cfg.selective:
            self.x_proj = nn.Linear(di, r + 2 * ds, bias=False)    # spikes in: dt_lo, B, C
            self.dt_proj = nn.Linear(r, di, bias=True)
            nn.init.uniform_(self.dt_proj.weight, -0.1 * r ** -0.5, 0.1 * r ** -0.5)
            with torch.no_grad():
                self.dt_proj.bias.copy_(self._dt_init(di))
        else:
            # time-invariant selectivity: S4D-style per-channel B, C and a per-channel dt
            self.dt_param = nn.Parameter(self._dt_init(di))
            self.B_param = nn.Parameter(torch.randn(di, ds) * ds ** -0.5)
            self.C_param = nn.Parameter(torch.randn(di, ds) * ds ** -0.5)
        A = torch.arange(1, ds + 1, dtype=torch.float32).repeat(di, 1)   # S4D-real: A_n = -(n+1)
        self.A_log = nn.Parameter(torch.log(A))
        self.D = nn.Parameter(torch.ones(di))
        self.bn_y = nn.BatchNorm1d(di, momentum=cfg.bn_momentum_in_loop)
        self.lif_out = LIF(**lif)
        self.gate = ThresholdGate(cfg.v_th, cfg.learn_thresholds, cfg.surrogate_alpha)
        # --- output side (time-parallel) ---
        self.out_proj = nn.Linear(di, d, bias=False)               # spikes in: accumulates

    def _dt_init(self, di: int) -> Tensor:
        """Raw values whose dt is log-uniform in [dt_min, dt_max] (Mamba's init): the inverse softplus
        for dt_param="softplus", dt itself for "clamp"."""
        cfg = self.cfg
        dt = torch.exp(torch.rand(di) * (math.log(cfg.dt_max) - math.log(cfg.dt_min)) + math.log(cfg.dt_min))
        return self.raw_for_dt(dt.clamp(min=cfg.dt_floor))

    def raw_for_dt(self, dt: Tensor | float) -> Tensor:
        """The raw pre-activation whose dt (inside [dt_floor, dt_clip]) is `dt`: inverse of `dt_of`."""
        dt = torch.as_tensor(dt, dtype=torch.float32)
        return dt + torch.log(-torch.expm1(-dt)) if self.cfg.dt_param == "softplus" else dt

    def dt_of(self, raw: Tensor) -> Tensor:
        """dt from its raw pre-activation. "softplus": clamp(softplus(raw)); for small dt the softplus slope
        is ~dt, which cancels the 1/dt of d k / d dt, so the raw gradient stays O(1) (ADR 0011). "clamp"
        (v0): clamp(raw) with slope 1, whose raw gradient grows like 1/dt. At inference either is a 256-entry
        table of the 8-bit pre-activation, like the k table."""
        cfg = self.cfg
        x = F.softplus(raw) if cfg.dt_param == "softplus" else raw
        return clamp_ste(x, cfg.dt_floor, cfg.dt_clip)

    # ---- pieces --------------------------------------------------------------------------
    def A(self) -> Tensor:
        return -torch.exp(self.A_log)                                # (d_inner, d_state) < 0

    def selectivity(self, c: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        """c (..., d_inner) conv spikes -> dt (..., d_inner), B (..., d_inner|1, d_state), C (same);
        the leading axes are (B,) for one packet or (B, L) for a whole sequence.

        Selective: projections of the spikes, dt through `dt_of`.
        Non-selective: the parameters, broadcast over the batch; nothing depends on c.
        """
        cfg = self.cfg
        if cfg.selective:
            r, ds = cfg.dt_rank_, cfg.d_state
            dt_lo, Bm, Cm = torch.split(self.x_proj(c), [r, ds, ds], dim=-1)
            dt = self.dt_of(self.dt_proj(dt_lo))
            return dt, Bm.unsqueeze(-2), Cm.unsqueeze(-2)
        dt = self.dt_of(self.dt_param).expand_as(c)
        return dt, self.B_param, self.C_param

    def shift_amounts(self, dt: Tensor) -> Tensor:
        """k_t (B, d_inner, d_state) from dt (B, d_inner) and A, straight-through on the rounding."""
        return k_from_abar(torch.exp(dt.unsqueeze(-1) * self.A()), K_MIN, K_MAX, ste=True)

    def ssm_update(self, u: Tensor, c: Tensor, dt: Tensor, Bm: Tensor, Cm: Tensor) -> tuple[Tensor, Tensor]:
        """One scan step: u (B, di, ds), c (B, di) spikes -> (u_new, y) with y (B, di) before BN/LIF."""
        k = self.shift_amounts(dt)
        inp = (dt * c).unsqueeze(-1) * Bm                            # (dt_t B_t) c_t
        step = shift_leak_step if self.cfg.beta_form == "shift_leak" else wrong_shift_leak_step
        u = step(u, k, inp)
        y = (u * Cm).sum(-1) + self.D * c
        return u, y

    def manual_ops_per_packet(self) -> dict[str, int]:
        """Arithmetic that is not inside an nn.Linear / nn.Conv1d and so is invisible to forward
        hooks (spiky/energy/counter.py). Per packet, per flow, for this block:
          mac: (dt_t B_t) outer product and <C_t, u_t> readout, INT8 x INT16 in Stage 3
          acc: the shift-leak update (one shift and two adds per state element) and D * c_t
        The halting head and the classifier are nn.Linear and are counted by hooks."""
        di, ds = self.cfg.d_inner, self.cfg.d_state
        return {"mac": 2 * di * ds, "acc": 2 * di * ds + di}

    # ---- state -----------------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict:
        """All-tensor state (zero membranes equal the LIF's "no membrane yet" path exactly), so the
        step graph is the same for every packet and exports as one ONNX function."""
        d, di, ds, k = self.cfg.d_model, self.cfg.d_inner, self.cfg.d_state, self.cfg.d_conv
        z = lambda *shape: torch.zeros(batch_size, *shape, device=device)  # noqa: E731
        return {"conv": z(di, k - 1), "u": z(di, ds), "v_in": z(d), "v_x": z(di), "v_conv": z(di), "v_out": z(di)}

    # ---- the shared per-packet core --------------------------------------------------------
    def _core_step(self, xs: Tensor, z: Tensor, st: dict) -> tuple[Tensor, dict, Tensor]:
        """xs, z (B, d_inner) normalised in_proj branches -> output spikes (B, d_inner), new state,
        and the per-flow output spike rate (B,) for the halting head."""
        cfg = self.cfg
        new = dict(st)
        if self.lif_x is not None:
            xs, new["v_x"] = self.lif_x.step(xs, st["v_x"])
        buf = torch.cat([st["conv"], xs.unsqueeze(-1)], dim=-1)      # (B, di, k)
        new["conv"] = buf[..., 1:]
        c_pre = self.bn_conv(self.conv1d(buf).squeeze(-1))           # (B, di, k) -> (B, di)
        c, new["v_conv"] = self.lif_conv.step(c_pre, st["v_conv"])
        dt, Bm, Cm = self.selectivity(c)
        u, y = self.ssm_update(st["u"], c, dt, Bm, Cm)
        y = self.bn_y(y)
        if cfg.reset_on == "output":
            o, new["v_out"] = self.lif_out.step(y, st["v_out"])
        else:  # ablation: stateless threshold on y, hard reset of the state rows that fired
            o = spike_fn(y - self.lif_out.threshold, cfg.surrogate_alpha)
            u = u * (1.0 - o.detach().unsqueeze(-1))
        new["u"] = u
        out = o * self.gate(z)
        return out, new, o.mean(-1)

    def _input_side(self, x: Tensor, v_in: Tensor | None, sequence: bool,
                    mask: Tensor | None = None) -> tuple[Tensor, Tensor, Tensor | None]:
        """Residual stream -> (xs, z) normalised in_proj branches. sequence=True: x (B, L, d), BN over
        the real packets of B*L (mask). sequence=False: x (B, d), one packet (eval-mode BN = affine)."""
        if sequence:
            h = masked_bn(self.bn_in, x, mask)
            s = self.lif_in(h)                                       # (B, L, d) spikes
            xs, z = self.in_proj(s).chunk(2, dim=-1)
            return masked_bn(self.bn_x, xs, mask), masked_bn(self.bn_z, z, mask), None
        h = self.bn_in(x)
        s, v_in = self.lif_in.step(h, v_in)
        xs, z = self.in_proj(s).chunk(2, dim=-1)
        return self.bn_x(xs), self.bn_z(z), v_in

    # ---- whole sequence / one packet -------------------------------------------------------
    def forward(self, x: Tensor, return_states: bool = False,
                mask: Tensor | None = None) -> tuple[Tensor, Tensor | None, Tensor]:
        """x (B, L, d_model) residual stream, mask (B, L) real packets -> (block output (B, L, d_model),
        states (B, L, di, ds) | None, output spike rate (B, L))."""
        cfg = self.cfg
        xs, z, _ = self._input_side(x, None, sequence=True, mask=mask)
        if cfg.reset_on != "output":
            return self._forward_per_packet(xs, z, return_states)
        if self.lif_x is not None:
            xs = self.lif_x(xs)                                      # recurrence 1: x-path LIF
        # causal depthwise conv over the packets: k-1 zeros in front = the zero ring buffer of init_state
        c_pre = self.conv1d(F.pad(xs.transpose(1, 2), (cfg.d_conv - 1, 0))).transpose(1, 2)
        c = self.lif_conv(masked_bn(self.bn_conv, c_pre, mask))      # recurrence 2: conv-path LIF
        dt, Bm, Cm = self.selectivity(c)                             # (B, L, di), (B, L, 1|di, ds) x 2
        k = self.shift_amounts(dt)                                   # (B, L, di, ds)
        inp = (dt * c).unsqueeze(-1) * Bm                            # (dt_t B_t) c_t
        step = shift_leak_step if cfg.beta_form == "shift_leak" else wrong_shift_leak_step
        u = xs.new_zeros(*xs.shape[:1], cfg.d_inner, cfg.d_state)
        us = []
        for k_t, inp_t in zip(k.unbind(1), inp.unbind(1), strict=True):   # recurrence 3: the SSM state
            u = step(u, k_t, inp_t)
            us.append(u)
        us = torch.stack(us, 1)                                      # (B, L, di, ds)
        y = (us * Cm).sum(-1) + self.D * c
        o = self.lif_out(masked_bn(self.bn_y, y, mask))              # recurrence 4: output LIF
        out = self.out_proj(o * self.gate(z))
        return out, (us if return_states else None), o.mean(-1)

    def _forward_per_packet(self, xs: Tensor, z: Tensor, return_states: bool) -> tuple[Tensor, Tensor | None, Tensor]:
        """v0 path, packet by packet through `_core_step` (BNs per packet): only for reset_on="state",
        whose reset feeds the post-BN output spikes back into the state."""
        st = self.init_state(xs.shape[0], xs.device)
        outs, rates, states = [], [], []
        # unbind rather than xs[:, t]: SelectBackward materialises a full-size zero tensor per step
        for xs_t, z_t in zip(xs.unbind(1), z.unbind(1), strict=True):
            o, st, rate = self._core_step(xs_t, z_t, st)
            outs.append(o)
            rates.append(rate)
            if return_states:
                states.append(st["u"])
        out = self.out_proj(torch.stack(outs, 1))
        return out, (torch.stack(states, 1) if return_states else None), torch.stack(rates, 1)

    def step(self, x: Tensor, st: dict) -> tuple[Tensor, dict, Tensor]:
        """x (B, d_model) -> (block output (B, d_model), new state, output spike rate (B,))."""
        xs, z, v_in = self._input_side(x, st["v_in"], sequence=False)
        o, new, rate = self._core_step(xs, z, st)
        new["v_in"] = v_in
        return self.out_proj(o), new, rate
