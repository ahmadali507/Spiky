"""Stage 2 of the spiking student: distillation from the FP32 teacher, state alignment, halting, sparsity.

Plan Section 3.6 and Phase 3, Stage 2:

    L = sum_t w_t CE(y_t^S, y) + lambda_kd sum_t w_t KL(p_t^T || p_t^S) + lambda_state L_state
        + lambda_halt BCE(p_halt, correct-and-stays) + lambda_sparse mean spike rate

    L_state = sum_{l in {first, mid, last}} mean_{valid (b, t)} || z(u_{l,t}) - z(h_{l,t}) ||^2 / (d_inner d_state)

z() standardises each layer's state per (channel, state) entry over the valid packets of the batch: the
spiking student's u and the float teacher's h differ in scale. The teacher runs online in the same batch,
frozen and in eval mode, on the same input view (ADR 0008). lambda_state is warmed up linearly from 0
over `state_warmup_epochs` and halved when the epoch's CE stalls (< 1 % relative improvement), at most
twice: the CE also flattens at the end of a one-cycle schedule, which is not the stall the plan means.

The shared loop (`spiky.train.train_teacher`) calls `Distiller.loss` for every batch when `train.distill`
is set; everything else (data, optimiser, schedule, checkpoint selection on val macro-F1) is unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import Tensor

from spiky.train.losses import time_weights
from spiky.utils.config import REPO_ROOT

STALL_REL = 0.01                 # CE improvement below 1 % of the previous epoch's counts as a stall
MAX_HALVINGS = 2                 # CE flattens at the end of a one-cycle schedule anyway: lambda_state >= 1/4


def kd_loss(student_logits: Tensor, teacher_logits: Tensor, mask: Tensor, growth: float = 0.5,
            temperature: float = 2.0) -> Tensor:
    """sum_t w_t KL(p_T || p_S) at temperature T, times T^2 (gradient scale independent of T), averaged
    over the valid packets with the same time weights as the CE."""
    T = float(temperature)
    log_ps = F.log_softmax(student_logits / T, -1)
    log_pt = F.log_softmax(teacher_logits / T, -1)
    kl = (log_pt.exp() * (log_pt - log_ps)).sum(-1)                                  # (B, L)
    w = time_weights(mask, growth)
    return (kl * w).sum() / w.sum().clamp_min(1) * T * T


def standardize(x: Tensor, mask: Tensor, eps: float = 1e-5) -> Tensor:
    """x (B, L, d_inner, d_state): (x - mean) / std per (d_inner, d_state) entry over the valid (b, t)."""
    m = mask[:, :, None, None].to(x.dtype)
    n = m.sum().clamp_min(1)
    mean = (x * m).sum((0, 1), keepdim=True) / n
    var = (((x - mean) ** 2) * m).sum((0, 1), keepdim=True) / n
    return (x - mean) / torch.sqrt(var + eps)


def state_layers(n_layers: int) -> list[int]:
    """First, middle and last layer (deduplicated for shallow models), as SpikingMamba aligns."""
    return sorted({0, n_layers // 2, n_layers - 1})


def state_loss(student_states: list[Tensor], teacher_states: list[Tensor], mask: Tensor) -> Tensor:
    if len(student_states) != len(teacher_states):
        raise ValueError(f"state alignment needs as many layers in the student ({len(student_states)}) as in "
                         f"the teacher ({len(teacher_states)})")
    m = mask.to(student_states[0].dtype)
    total = student_states[0].new_zeros(())
    for li in state_layers(len(student_states)):
        u, h = student_states[li], teacher_states[li].detach()
        if u.shape != h.shape:
            raise ValueError(f"layer {li}: student state {tuple(u.shape)} vs teacher state {tuple(h.shape)}")
        d = (standardize(u, mask) - standardize(h, mask)) ** 2                       # (B, L, di, ds)
        per_t = d.mean((2, 3))                                                       # / (d_inner d_state)
        total = total + (per_t * m).sum() / m.sum().clamp_min(1)
    return total


def sparsity_loss(out, mask: Tensor) -> Tensor | None:
    """Mean output spike rate over layers and valid packets (differentiable through the surrogate);
    None for a model without spikes."""
    rates = out.aux.get("output_spike_rate") if out.aux else None
    if rates is None:
        return None
    m = mask.to(rates.dtype)[..., None].expand_as(rates)
    return (rates * m).sum() / m.sum().clamp_min(1)


@dataclass
class DistillConfig:
    teacher_ckpt: str
    init_ckpt: str | None = None
    ckpt_root: str = "."
    lambda_kd: float = 1.0
    temperature: float = 2.0
    lambda_state: float = 0.1
    state_warmup_epochs: int = 2
    lambda_sparse: float = 0.0

    @staticmethod
    def from_cfg(cfg) -> DistillConfig:
        d = dict(cfg.train.distill)
        return DistillConfig(**{k: d[k] for k in DistillConfig.__dataclass_fields__ if k in d})


def resolve_ckpt(template: str, cfg, root: str) -> Path:
    """`{dataset}`, `{model}`, `{seed}` filled from the job; relative paths under `root`, itself relative to
    the repository (Kaggle: the linked checkpoint dataset)."""
    b = cfg.get("baseline", {}) or {}
    path = Path(str(template).format(dataset=b.get("dataset", cfg.data.get("name", "")),
                                     model=b.get("model", cfg.model.name), seed=int(cfg.seed)))
    if not path.is_absolute():
        base = Path(root) if Path(root).is_absolute() else REPO_ROOT / root
        path = base / path
    if not path.exists():
        raise FileNotFoundError(f"checkpoint {path} does not exist (template {template!r}, root {root!r})")
    return path


class Distiller:
    """Holds the frozen teacher and the Stage 2 weights; `loss` returns the distillation terms of a batch."""

    def __init__(self, cfg, student, device, view: str, num_classes: int, epochs: int, steps_per_epoch: int):
        from spiky.train.train_teacher import data_view
        from spiky.utils.checkpoint import load_checkpoint

        self.dc = DistillConfig.from_cfg(cfg)
        teacher_path = resolve_ckpt(self.dc.teacher_ckpt, cfg, self.dc.ckpt_root)
        self.teacher, tname, tck = load_checkpoint(teacher_path, device)
        for p in self.teacher.parameters():
            p.requires_grad_(False)
        tview = data_view(tck["config"])
        if tview != view:
            raise ValueError(f"teacher {teacher_path} saw TTL/window {tview!r}, the student sees {view!r}")
        if int(tck["num_classes"]) != num_classes:
            raise ValueError(f"teacher has {tck['num_classes']} classes, the student {num_classes}")
        self.init_path = None
        if self.dc.init_ckpt:
            self.init_path = resolve_ckpt(self.dc.init_ckpt, cfg, self.dc.ckpt_root)
            ick = torch.load(self.init_path, map_location=device, weights_only=False)
            student.load_state_dict(ick["model"])
        self.needs_states = self.dc.lambda_state > 0
        self.total_warmup = max(0, int(self.dc.state_warmup_epochs)) * steps_per_epoch
        self.state_scale = 1.0                   # halved on CE stalls
        self.step = 0
        self.prev_ce: float | None = None
        print(f"[distill] teacher {tname} {teacher_path}" + (f", student from {self.init_path}" if self.init_path
                                                              else ", student from scratch")
              + f"; kd {self.dc.lambda_kd} (T={self.dc.temperature}) state {self.dc.lambda_state} "
                f"(warm-up {self.dc.state_warmup_epochs} ep) sparse {self.dc.lambda_sparse}")

    def lambda_state_now(self) -> float:
        warm = 1.0 if self.total_warmup == 0 else min(1.0, self.step / self.total_warmup)
        return self.dc.lambda_state * warm * self.state_scale

    def loss(self, batch, out, mask: Tensor, growth: float) -> tuple[Tensor, dict[str, float]]:
        with torch.no_grad():
            t_out = self.teacher(batch, return_states=self.needs_states)
        parts: dict[str, Tensor] = {}
        if self.dc.lambda_kd > 0:
            parts["kd"] = self.dc.lambda_kd * kd_loss(out.logits, t_out.logits, mask, growth, self.dc.temperature)
        lam = self.lambda_state_now()
        if self.needs_states:
            ls = state_loss(out.states, t_out.states, mask)
            parts["state"] = lam * ls
        if self.dc.lambda_sparse > 0:
            sp = sparsity_loss(out, mask)
            if sp is not None:
                parts["sparse"] = self.dc.lambda_sparse * sp
        self.step += 1
        total = sum(parts.values()) if parts else out.logits.new_zeros(())
        return total, {k: float(v.detach()) for k, v in parts.items()} | {"lambda_state": lam}

    def end_epoch(self, ce: float) -> None:
        """Halve lambda_state when the CE stalls (plan 3.6), once the warm-up is over."""
        if (self.needs_states and self.prev_ce is not None and self.step >= self.total_warmup
                and ce > self.prev_ce * (1 - STALL_REL) and self.state_scale > 0.5 ** MAX_HALVINGS):
            self.state_scale *= 0.5
            print(f"[distill] CE stalled ({self.prev_ce:.4f} -> {ce:.4f}): lambda_state x0.5 "
                  f"-> {self.dc.lambda_state * self.state_scale:g}")
        self.prev_ce = ce

