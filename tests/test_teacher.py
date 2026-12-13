import torch

from spiky.models.mamba.teacher import MambaConfig, MambaTeacher


def test_parameter_budget():
    m = MambaTeacher(MambaConfig(num_classes=6))
    core = sum(p.numel() for p in m.layers.parameters())
    assert 120_000 <= core <= 140_000, core          # plan: about 130K in the Mamba blocks
    assert m.count_parameters() < 200_000


def test_forward_shapes_and_states(small_batch):
    m = MambaTeacher(MambaConfig(num_classes=6)).eval()
    out = m(small_batch, return_states=True)
    B, L = small_batch.batch_size, small_batch.seq_len
    assert out.logits.shape == (B, L, 6)
    assert out.p_halt.shape == (B, L) and bool(((out.p_halt >= 0) & (out.p_halt <= 1)).all())
    assert len(out.states) == 4 and out.states[0].shape == (B, L, 128, 16)
    assert not torch.isnan(out.logits).any()


def test_forward_equals_step(small_batch):
    """The model contract: whole-sequence forward == running step packet by packet."""
    m = MambaTeacher(MambaConfig(num_classes=6, dropout=0.0)).eval()
    with torch.no_grad():
        full = m(small_batch)
        stepped = m.forward_by_steps(small_batch)
    torch.testing.assert_close(full.logits, stepped.logits, atol=1e-5, rtol=1e-4)
    torch.testing.assert_close(full.p_halt, stepped.p_halt, atol=1e-5, rtol=1e-4)


def test_fixed_first_k_freezes(small_batch):
    m = MambaTeacher(MambaConfig(num_classes=6, dropout=0.0, fixed_first_k=5)).eval()
    with torch.no_grad():
        full = m(small_batch)
        stepped = m.forward_by_steps(small_batch)
    assert torch.allclose(full.logits[:, 4:], full.logits[:, 4:5].expand_as(full.logits[:, 4:]))
    torch.testing.assert_close(full.logits, stepped.logits, atol=1e-5, rtol=1e-4)


def test_gradients_flow_everywhere(small_batch):
    m = MambaTeacher(MambaConfig(num_classes=6))
    out = m(small_batch)
    loss = out.logits[small_batch.mask()].sum() + out.p_halt.sum()
    loss.backward()
    missing = [n for n, p in m.named_parameters() if p.grad is None]
    assert not missing, missing


def test_ablation_flags(small_batch):
    for kw in (dict(use_bytes=False), dict(use_header=False), dict(mask_shortcut_features=True)):
        m = MambaTeacher(MambaConfig(num_classes=6, **kw)).eval()
        assert m(small_batch).logits.shape[-1] == 6


def test_scan_unbind_matches_indexed_reference():
    """The scan steps through unbound slices (fast backward); values and gradients must equal the
    textbook indexed loop h_t = Abar_t h_{t-1} + (dt_t B_t) x_t, y_t = <C_t, h_t> + D x_t."""
    torch.manual_seed(0)
    block = MambaTeacher(MambaConfig(num_classes=4, d_model=16, n_layers=1, d_state=4)).layers[0]
    Bsz, L, di, ds = 3, 7, block.cfg.d_inner, block.cfg.d_state
    x, dt = torch.randn(Bsz, L, di, requires_grad=True), torch.rand(Bsz, L, di, requires_grad=True)
    Bm, Cm = torch.randn(Bsz, L, ds, requires_grad=True), torch.randn(Bsz, L, ds, requires_grad=True)

    def reference():
        Abar = torch.exp(dt.unsqueeze(-1) * block.A())
        Bx = (dt * x).unsqueeze(-1) * Bm.unsqueeze(2)
        h, ys, hs = x.new_zeros(Bsz, di, ds), [], []
        for t in range(L):
            h = Abar[:, t] * h + Bx[:, t]
            ys.append((h * Cm[:, t].unsqueeze(1)).sum(-1))
            hs.append(h)
        return torch.stack(ys, 1) + x * block.D, h, torch.stack(hs, 1)

    outs = []
    for fn in (reference, lambda: block.scan(x, dt, Bm, Cm, return_states=True)):
        y, h, hs = fn()
        grads = torch.autograd.grad((y.square().sum() + hs.sum()), (x, dt, Bm, Cm, block.A_log, block.D))
        outs.append((y, h, hs, grads))
    (y0, h0, hs0, g0), (y1, h1, hs1, g1) = outs
    torch.testing.assert_close(y1, y0)
    torch.testing.assert_close(h1, h0)
    torch.testing.assert_close(hs1, hs0)
    for a, b in zip(g1, g0, strict=True):
        torch.testing.assert_close(a, b)
