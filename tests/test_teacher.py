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
