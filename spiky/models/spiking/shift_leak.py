"""Selective shift-leak scan: the corrected multiplier-free recurrence (plan Section 3.4, fix #1).

    u_t = u_{t-1} - (u_{t-1} >> k_t) + (dt_t B_t) * s_t           beta_t = 1 - 2^-k_t

With k in {1..8}, beta in {0.5, 0.75, ..., 0.996}: memory from ~2 to ~256 packets, chosen per
packet from the input. The original form u >> k (beta = 2^-k <= 0.5) forgets everything in a
few packets; tests/test_shift_leak.py pins this down so it can never come back.

k_t is derived from the teacher's decay Abar = exp(dt_t * A):  k = clamp(round(-log2(1 - Abar)), 1, 8).
`k_from_abar` uses a straight-through estimator so dt (hence k) stays trainable. At inference k_t
is a 256-entry table lookup indexed by the 8-bit dt (Stage 3); here it is computed in float.

Float mode (training) uses u - u * 2^-k, which is exact for the integer state once quantized.
Integer mode uses a sign-magnitude shift (|u| >> k with the sign restored) so that positive and
negative states decay symmetrically; see docs/decisions/0002-sign-magnitude-shift.md.
"""

from __future__ import annotations

import torch
from torch import Tensor

K_MIN, K_MAX = 1, 8


class _RoundSTE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x: Tensor) -> Tensor:
        return torch.round(x)

    @staticmethod
    def backward(ctx, g: Tensor) -> Tensor:
        return g


def round_ste(x: Tensor) -> Tensor:
    return _RoundSTE.apply(x)


def beta_from_k(k: Tensor) -> Tensor:
    """beta = 1 - 2^-k."""
    return 1.0 - torch.pow(2.0, -k.to(torch.float32))


def k_from_abar(abar: Tensor, k_min: int = K_MIN, k_max: int = K_MAX, ste: bool = True) -> Tensor:
    """Nearest shift amount for a float decay abar in (0,1): k = clamp(round(-log2(1-abar)), 1, 8).

    Returned as float so it can carry a straight-through gradient to dt. Clamping is done
    *before* rounding on the continuous value so the gradient is zero only outside [k_min, k_max].
    """
    k_cont = -torch.log2((1.0 - abar).clamp_min(1e-7))
    k_cont = k_cont.clamp(k_min, k_max)
    return round_ste(k_cont) if ste else torch.round(k_cont)


def k_from_dtA(dt: Tensor, A: Tensor, **kw) -> Tensor:
    """k from dt (..., d_inner) and A (d_inner, d_state) < 0, i.e. from Abar = exp(dt*A)."""
    return k_from_abar(torch.exp(dt.unsqueeze(-1) * A), **kw)


def shift_leak_step(u: Tensor, k: Tensor, inp: Tensor) -> Tensor:
    """One step in float: u - u*2^-k + inp. Exact for integer u when k is an integer tensor."""
    return u - u * torch.pow(2.0, -k) + inp


def shift_leak_step_int(u: Tensor, k: Tensor, inp: Tensor) -> Tensor:
    """One step on integer tensors with sign-magnitude shift: u - sign(u)*(|u| >> k) + inp."""
    assert not u.is_floating_point() and not k.is_floating_point() and not inp.is_floating_point()
    leak = torch.sign(u) * (u.abs() >> k)
    return u - leak + inp


def shift_leak_scan(inp: Tensor, k: Tensor, u0: Tensor | None = None,
                    return_states: bool = False) -> tuple[Tensor, Tensor | None]:
    """Run the recurrence over the time axis.

    inp (B, L, ...) selective input  (dt_t B_t) * s_t ; k (B, L, ...) shift amounts (float, STE);
    u0 (B, ...) initial state. Returns u_last (B, ...) and optionally all states (B, L, ...).
    """
    u = torch.zeros_like(inp[:, 0]) if u0 is None else u0
    states = []
    for t in range(inp.shape[1]):
        u = shift_leak_step(u, k[:, t], inp[:, t])
        if return_states:
            states.append(u)
    return u, (torch.stack(states, 1) if return_states else None)


def wrong_shift_leak_step(u: Tensor, k: Tensor, inp: Tensor) -> Tensor:
    """The original plan's recurrence u_t = (u >> k) + inp, i.e. beta = 2^-k. Kept ONLY for the
    beta-form ablation in Phase 5 and the regression test; never use in a model by default."""
    return u * torch.pow(2.0, -k) + inp
