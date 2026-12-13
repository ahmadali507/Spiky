"""Pure-PyTorch conventional Mamba (Gu & Dao 2023) as the FP32 teacher and RQ1 anchor.

Defaults from the plan: n_layers 4, d_model 64, d_inner 128, d_state 16, ~130K parameters.
No CUDA kernels: L <= 64 so the selective scan is a plain sequential loop. The same block
is the reference the Spiking Mamba student must match state-for-state (Section 3.6), so it
exposes per-layer hidden states h_t of shape (B, L, d_inner, d_state) when asked.

Per channel i, state n, timestep t (Section 3):
    dt_t  = softplus(dt_proj(x_proj_dt(x_t)) + dt_bias)                  (B, d_inner)
    Abar  = exp(dt_t * A)             A = -exp(A_log) < 0                 (B, d_inner, d_state)
    h_t   = Abar * h_{t-1} + (dt_t * B_t) * x_t
    y_t   = <C_t, h_t> + D * x_t
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from spiky.data.contract import Batch, Packet
from spiky.models.base import ModelOutput, StepOutput, StreamingModel
from spiky.models.embedding import PacketEmbedding
from spiky.models.heads import ClassifierHead, HaltingHead


@dataclass
class MambaConfig:
    num_classes: int = 6
    d_model: int = 64
    n_layers: int = 4
    d_state: int = 16
    expand: int = 2
    d_conv: int = 4
    dt_rank: int | None = None      # None -> ceil(d_model / 16) = 4
    dt_min: float = 1e-3
    dt_max: float = 1e-1
    dt_init_floor: float = 1e-4
    dropout: float = 0.0
    use_header: bool = True
    use_bytes: bool = True
    mask_shortcut_features: bool = False
    fixed_first_k: int | None = None  # RQ2 control: read only the first k packets, then freeze

    @property
    def d_inner(self) -> int:
        return self.expand * self.d_model

    @property
    def dt_rank_(self) -> int:
        return self.dt_rank or math.ceil(self.d_model / 16)

    def to_dict(self) -> dict:
        return asdict(self)


class RMSNorm(nn.Module):
    def __init__(self, d: int, eps: float = 1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x: Tensor) -> Tensor:
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.weight


class MambaBlock(nn.Module):
    """One selective-SSM block. `scan` is deliberately explicit: it is what the student mirrors."""

    def __init__(self, cfg: MambaConfig):
        super().__init__()
        self.cfg = cfg
        d, di, ds, r = cfg.d_model, cfg.d_inner, cfg.d_state, cfg.dt_rank_
        self.in_proj = nn.Linear(d, 2 * di, bias=False)
        self.conv1d = nn.Conv1d(di, di, cfg.d_conv, groups=di, padding=cfg.d_conv - 1, bias=True)
        self.x_proj = nn.Linear(di, r + 2 * ds, bias=False)
        self.dt_proj = nn.Linear(r, di, bias=True)
        self.out_proj = nn.Linear(di, d, bias=False)
        # S4D-real initialisation: A_n = -(n+1)
        A = torch.arange(1, ds + 1, dtype=torch.float32).repeat(di, 1)
        self.A_log = nn.Parameter(torch.log(A))
        self.D = nn.Parameter(torch.ones(di))
        # dt bias so that softplus(bias) is log-uniform in [dt_min, dt_max]
        dt = torch.exp(torch.rand(di) * (math.log(cfg.dt_max) - math.log(cfg.dt_min)) + math.log(cfg.dt_min))
        dt = dt.clamp(min=cfg.dt_init_floor)
        with torch.no_grad():
            self.dt_proj.bias.copy_(dt + torch.log(-torch.expm1(-dt)))  # inverse softplus
        dt_scale = r ** -0.5
        nn.init.uniform_(self.dt_proj.weight, -dt_scale, dt_scale)

    # ---- pieces shared by forward and step -------------------------------------------------
    def selectivity(self, x: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        """x (..., d_inner) conv output after SiLU -> dt (..., d_inner), B (..., d_state), C (..., d_state)."""
        r, ds = self.cfg.dt_rank_, self.cfg.d_state
        dt_lo, B, Cm = torch.split(self.x_proj(x), [r, ds, ds], dim=-1)
        dt = F.softplus(self.dt_proj(dt_lo))
        return dt, B, Cm

    def A(self) -> Tensor:
        return -torch.exp(self.A_log)  # (d_inner, d_state), strictly negative

    def scan(self, x: Tensor, dt: Tensor, B: Tensor, Cm: Tensor, h0: Tensor | None = None,
             return_states: bool = False) -> tuple[Tensor, Tensor, Tensor | None]:
        """Sequential selective scan over the time axis.

        x, dt (B, L, d_inner); B, Cm (B, L, d_state); h0 (B, d_inner, d_state).
        Returns y (B, L, d_inner), h_last (B, d_inner, d_state), states (B, L, d_inner, d_state) | None.
        """
        Bsz, L, di = x.shape
        A = self.A()
        h = x.new_zeros(Bsz, di, self.cfg.d_state) if h0 is None else h0
        Abar = torch.exp(dt.unsqueeze(-1) * A)                 # (B, L, di, ds)
        Bx = (dt * x).unsqueeze(-1) * B.unsqueeze(2)           # (B, L, di, ds)  (dt*B) x
        ys, hs = [], []
        # unbind, not Abar[:, t]: the backward of an index materialises a zero tensor of the full
        # (B, L, d_inner, d_state) size at every step (~130 MB each at batch 256), which made training
        # several times slower; unbind's backward stacks the step gradients once. Same values.
        for a_t, b_t, c_t in zip(Abar.unbind(1), Bx.unbind(1), Cm.unbind(1), strict=True):
            h = a_t * h + b_t
            ys.append((h * c_t.unsqueeze(1)).sum(-1))          # <C_t, h_t> over d_state
            if return_states:
                hs.append(h)
        y = torch.stack(ys, 1) + x * self.D
        return y, h, (torch.stack(hs, 1) if return_states else None)

    def forward(self, u: Tensor, return_states: bool = False) -> tuple[Tensor, Tensor | None]:
        """u (B, L, d_model) -> (B, L, d_model), optional states (B, L, d_inner, d_state)."""
        L = u.shape[1]
        x, z = self.in_proj(u).chunk(2, dim=-1)
        x = self.conv1d(x.transpose(1, 2))[..., :L].transpose(1, 2)  # causal depthwise conv
        x = F.silu(x)
        dt, B, Cm = self.selectivity(x)
        y, _, states = self.scan(x, dt, B, Cm, return_states=return_states)
        y = y * F.silu(z)
        return self.out_proj(y), states

    def init_state(self, batch_size: int, device) -> dict[str, Tensor]:
        di, ds, k = self.cfg.d_inner, self.cfg.d_state, self.cfg.d_conv
        return {"conv": torch.zeros(batch_size, di, k - 1, device=device),
                "h": torch.zeros(batch_size, di, ds, device=device)}

    def step(self, u: Tensor, state: dict[str, Tensor]) -> tuple[Tensor, dict[str, Tensor]]:
        """u (B, d_model) -> (B, d_model). Conv taps are kept as a (k-1)-packet ring buffer."""
        x, z = self.in_proj(u).chunk(2, dim=-1)                        # (B, di)
        buf = torch.cat([state["conv"], x.unsqueeze(-1)], dim=-1)      # (B, di, k)
        w = self.conv1d.weight.squeeze(1)                              # (di, k)
        x = (buf * w).sum(-1) + self.conv1d.bias
        x = F.silu(x)
        dt, B, Cm = self.selectivity(x)
        A = self.A()
        h = torch.exp(dt.unsqueeze(-1) * A) * state["h"] + (dt * x).unsqueeze(-1) * B.unsqueeze(1)
        y = (h * Cm.unsqueeze(1)).sum(-1) + x * self.D
        y = y * F.silu(z)
        return self.out_proj(y), {"conv": buf[..., 1:], "h": h}


class MambaTeacher(StreamingModel):
    def __init__(self, cfg: MambaConfig):
        super().__init__()
        self.cfg = cfg
        self.num_classes = cfg.num_classes
        self.embed = PacketEmbedding(cfg.d_model, cfg.use_header, cfg.use_bytes, cfg.mask_shortcut_features)
        self.layers = nn.ModuleList(MambaBlock(cfg) for _ in range(cfg.n_layers))
        self.norms = nn.ModuleList(RMSNorm(cfg.d_model) for _ in range(cfg.n_layers))
        self.drop = nn.Dropout(cfg.dropout)
        self.final_norm = RMSNorm(cfg.d_model)
        self.classifier = ClassifierHead(cfg.d_model, cfg.num_classes, cfg.dropout)
        self.halting = HaltingHead(cfg.num_classes)

    # ---- whole sequence -----------------------------------------------------------------
    def backbone(self, batch: Batch, return_states: bool = False) -> tuple[Tensor, list[Tensor]]:
        x = self.embed(batch.header, batch.raw_bytes)
        states = []
        for norm, layer in zip(self.norms, self.layers, strict=True):
            y, s = layer(norm(x), return_states=return_states)
            x = x + self.drop(y)
            if return_states:
                states.append(s)
        return self.final_norm(x), states

    def forward(self, batch: Batch, return_states: bool = False) -> ModelOutput:
        x, states = self.backbone(batch, return_states)
        logits = self.classifier(x)                                        # (B, L, C)
        if self.cfg.fixed_first_k is not None:
            k = min(self.cfg.fixed_first_k, logits.shape[1])
            logits = torch.cat([logits[:, :k], logits[:, k - 1:k].expand(-1, logits.shape[1] - k, -1)], 1)
        t = torch.arange(logits.shape[1], device=logits.device).expand(logits.shape[0], -1)
        p_halt = self.halting(logits, t)
        return ModelOutput(logits, p_halt, states if return_states else None)

    # ---- one packet ---------------------------------------------------------------------
    def init_state(self, batch_size: int, device) -> dict:
        return {"layers": [layer.init_state(batch_size, device) for layer in self.layers],
                "t": torch.zeros(batch_size, dtype=torch.long, device=device),
                "frozen_logits": None}

    def step(self, packet: Packet, state: dict) -> StepOutput:
        x = self.embed(packet.header, packet.raw_bytes)
        new_layers = []
        for norm, layer, st in zip(self.norms, self.layers, state["layers"], strict=True):
            y, st = layer.step(norm(x), st)
            x = x + y
            new_layers.append(st)
        logits = self.classifier(self.final_norm(x))
        t = state["t"]
        frozen = state["frozen_logits"]
        if self.cfg.fixed_first_k is not None:
            if frozen is None and bool((t + 1 >= self.cfg.fixed_first_k).all()):
                frozen = logits
            elif frozen is not None:
                logits = frozen
        p_halt = self.halting(logits, t)
        return StepOutput(logits, {"layers": new_layers, "t": t + 1, "frozen_logits": frozen}, p_halt)


# ---- registry entries (spiky/baselines/registry.py) -------------------------------------------
from spiky.baselines.registry import register  # noqa: E402


@register("mamba_teacher", owner="B", purpose="FP32 conventional Mamba: RQ1 anchor and distillation teacher")
def build_mamba_teacher(num_classes: int, **cfg) -> MambaTeacher:
    return MambaTeacher(MambaConfig(num_classes=num_classes, **cfg))


@register("mamba_fixed_k", owner="B", purpose="RQ2 control: the teacher read only at the first k packets")
def build_mamba_fixed_k(num_classes: int, fixed_first_k: int = 5, **cfg) -> MambaTeacher:
    return MambaTeacher(MambaConfig(num_classes=num_classes, fixed_first_k=fixed_first_k, **cfg))
