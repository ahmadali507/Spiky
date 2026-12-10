import math

import torch

from spiky.models.spiking.shift_leak import (
    beta_from_k,
    k_from_abar,
    shift_leak_scan,
    shift_leak_step,
    shift_leak_step_int,
    wrong_shift_leak_step,
)


def test_beta_mapping():
    k = torch.arange(1, 9).float()
    beta = beta_from_k(k)
    assert torch.allclose(beta, torch.tensor([0.5, 0.75, 0.875, 0.9375, 0.96875, 0.984375, 0.9921875, 0.99609375]))
    # round trip: abar -> k -> beta is the nearest representable decay
    for abar in (0.5, 0.74, 0.9, 0.99, 0.999, 0.1):
        k_ = k_from_abar(torch.tensor(abar), ste=False)
        assert 1 <= float(k_) <= 8


def test_long_memory_regression():
    """Plan fix #1: beta = 1 - 2^-k keeps memory for ~2^k packets; beta = 2^-k forgets in 2-3."""
    u = torch.ones(1)
    k = torch.tensor(8.0)
    v, w = u.clone(), u.clone()
    for _ in range(256):
        v = shift_leak_step(v, k, torch.zeros(1))
        w = wrong_shift_leak_step(w, k, torch.zeros(1))
    assert float(v) > math.exp(-1) * 0.9           # ~ e^-1 after 2^k steps (corrected form)
    assert float(w) < 1e-6                           # the original form is dead after a few packets
    # and for k = 1 both coincide (beta = 0.5)
    assert torch.allclose(shift_leak_step(u, torch.tensor(1.0), torch.zeros(1)),
                          wrong_shift_leak_step(u, torch.tensor(1.0), torch.zeros(1)))


def test_int_matches_float_up_to_rounding():
    torch.manual_seed(0)
    u = torch.randint(-20000, 20000, (64, 16), dtype=torch.int32)
    inp = torch.randint(-500, 500, (64, 16), dtype=torch.int32)
    for k in range(1, 9):
        kk = torch.full_like(u, k)
        ui = shift_leak_step_int(u, kk, inp)
        uf = shift_leak_step(u.float(), kk.float(), inp.float())
        assert (ui.float() - uf).abs().max() < 1.0  # only the floor of |u| >> k differs
        # symmetric decay: f(-u) == -f(u) with zero input
        assert torch.equal(shift_leak_step_int(-u, kk, torch.zeros_like(u)), -shift_leak_step_int(u, kk, torch.zeros_like(u)))


def test_scan_matches_teacher_recurrence_with_dyadic_decay():
    """With abar exactly 1 - 2^-k the shift-leak scan equals h_t = abar*h_{t-1} + x_t."""
    torch.manual_seed(0)
    B, L, D = 4, 32, 8
    k = torch.randint(1, 9, (B, L, D)).float()
    abar = beta_from_k(k)
    x = torch.randn(B, L, D)
    _, us = shift_leak_scan(x, k, return_states=True)
    h = torch.zeros(B, D)
    hs = []
    for t in range(L):
        h = abar[:, t] * h + x[:, t]
        hs.append(h)
    torch.testing.assert_close(us, torch.stack(hs, 1), atol=1e-5, rtol=1e-5)


def test_ste_gradient_reaches_abar():
    abar = torch.full((5,), 0.9, requires_grad=True)
    k = k_from_abar(abar)
    k.sum().backward()
    assert abar.grad is not None and bool((abar.grad != 0).all())
