"""Spiking Mamba block v0 and the non-selective control (plan week 2-3 for Person B).

The model-contract suite (shapes, forward == step, gradients) already runs on both registry entries
in tests/test_model_registry.py; these tests pin the block-specific claims:
  * the SSM state has exactly the teacher's shape, so Stage 2 state alignment is well defined;
  * the block's scan reproduces the teacher's recurrence when the decay is dyadic;
  * the non-selective variant is time-invariant and the same size;
  * every spiking module is seen by SpikeRecorder in both forward and step mode, with sane rates;
  * the ablation flags run through the same forward == step path;
  * surrogate gradients actually reduce the loss.
"""

from __future__ import annotations

import math

import pytest
import torch

from spiky.baselines.registry import build_model
from spiky.metrics.spikes import SpikeRecorder
from spiky.models.mamba.teacher import MambaBlock, MambaConfig
from spiky.models.spiking.block import SpikingMambaBlock, SpikingMambaConfig, clamp_ste
from spiky.models.spiking.model import SpikingMamba
from spiky.models.spiking.shift_leak import beta_from_k
from spiky.train.losses import per_packet_ce


def _small(**kw) -> SpikingMambaConfig:
    return SpikingMambaConfig(num_classes=6, d_model=16, n_layers=2, d_state=8, **kw)


def test_state_shape_matches_teacher(small_batch):
    student = SpikingMamba(SpikingMambaConfig(num_classes=6)).eval()
    teacher_cfg = MambaConfig(num_classes=6)
    B, L = small_batch.batch_size, small_batch.seq_len
    states = student.ssm_states(small_batch)
    assert len(states) == student.cfg.n_layers
    for u in states:
        assert u.shape == (B, L, teacher_cfg.d_inner, teacher_cfg.d_state)
    st = student.init_state(B, "cpu")
    assert st["layers"][0]["u"].shape == (B, teacher_cfg.d_inner, teacher_cfg.d_state)


def test_block_scan_matches_teacher_recurrence_with_dyadic_decay():
    """With A shared across states and dt chosen so that exp(dt A) = 1 - 2^-k exactly, the student's
    ssm_update equals the teacher's h_t = Abar h_{t-1} + (dt B) x_t and y_t = <C, h_t> + D x_t on the
    same spikes. (Different A per state only adds the rounding of k, tested in test_shift_leak.py.)"""
    torch.manual_seed(0)
    cfg = _small()
    student = SpikingMambaBlock(cfg)
    teacher = MambaBlock(MambaConfig(num_classes=6, d_model=cfg.d_model, d_state=cfg.d_state))
    di, ds = cfg.d_inner, cfg.d_state
    with torch.no_grad():
        student.A_log.copy_(torch.log(torch.rand(di, 1) * 3 + 0.5).expand(di, ds))
        teacher.A_log.copy_(student.A_log)
        teacher.D.copy_(student.D)
    A = student.A()                                                   # (di, ds), equal across states
    B, L = 3, 12
    k = torch.randint(1, 9, (di,)).float()
    dt = torch.log(beta_from_k(k)) / A[:, 0]                          # exp(dt A) = 1 - 2^-k
    assert (dt > 0).all()
    c = (torch.rand(B, L, di) < 0.3).float()                          # spikes
    Bm, Cm = torch.randn(B, L, ds), torch.randn(B, L, ds)
    dt_b = dt.expand(B, L, -1)
    y_t, h_t, hs = teacher.scan(c, dt_b, Bm, Cm, return_states=True)
    u, ys = torch.zeros(B, di, ds), []
    for t in range(L):
        u, y = student.ssm_update(u, c[:, t], dt_b[:, t], Bm[:, t].unsqueeze(1), Cm[:, t].unsqueeze(1))
        ys.append(y)
    assert hs.shape == (B, L, di, ds)
    assert torch.allclose(u, h_t, atol=1e-4), (u - h_t).abs().max()
    assert torch.allclose(torch.stack(ys, 1), y_t, atol=1e-4)


def test_nonselective_is_time_invariant_and_same_size(small_batch):
    sel = build_model("spiking_mamba", 6)
    non = build_model("spiking_ssm_nonselective", 6)
    assert sel.selective and not non.selective
    blk = non.layers[0]
    c1 = (torch.rand(5, blk.cfg.d_inner) < 0.3).float()
    c2 = (torch.rand(5, blk.cfg.d_inner) < 0.3).float()
    for a, b in zip(blk.selectivity(c1), blk.selectivity(c2), strict=True):
        assert torch.equal(a, b), "non-selective dt/B/C must not depend on the input"
    assert blk.shift_amounts(blk.selectivity(c1)[0]).unique().numel() <= 8
    n_sel, n_non = sel.count_parameters(), non.count_parameters()
    assert abs(n_sel - n_non) / n_sel < 0.05, (n_sel, n_non)
    # the selective block does depend on its input
    blk = sel.layers[0]
    dt1, _, _ = blk.selectivity(c1)
    dt2, _, _ = blk.selectivity(c2)
    assert not torch.allclose(dt1, dt2)


@pytest.mark.parametrize("use_step", [False, True])
def test_every_spiking_module_is_recorded(small_batch, use_step):
    torch.manual_seed(0)
    model = SpikingMamba(SpikingMambaConfig(num_classes=6, n_layers=2))
    model.train()
    with SpikeRecorder(model) as rec:
        model(small_batch)
        rates = rec.summary()
    expected = {"encoder"} | {f"layers.{i}.{n}" for i in range(2)
                               for n in ("lif_in", "lif_x", "lif_conv", "lif_out", "gate")}
    assert set(rates) == expected, set(rates) ^ expected
    for name, r in rates.items():
        if name != "encoder":
            assert 0.02 <= r["rate"] <= 0.5, f"{name}: init spike rate {r['rate']:.3f} outside the Stage 1 gate"
    model.eval()
    with SpikeRecorder(model) as rec:
        if use_step:
            model.forward_by_steps(small_batch)
        else:
            model(small_batch)
        assert set(rec.summary()) == expected
        assert all(v > 0 for v in rec.per_sample_counts()["encoder"].tolist())


def test_manual_ops_accounting():
    cfg = SpikingMambaConfig(num_classes=6)
    m = SpikingMamba(cfg)
    di, ds = cfg.d_inner, cfg.d_state
    ops = m.manual_ops_per_packet()
    assert ops["mac"] == cfg.n_layers * 2 * di * ds and ops["acc"] == cfg.n_layers * (2 * di * ds + di)


@pytest.mark.parametrize("flags", [
    {"beta_form": "naive"}, {"reset_on": "state"}, {"spike_before_conv": False},
    {"selective": False, "reset_on": "state"}, {"learn_thresholds": False}, {"use_bytes": False},
])
def test_ablation_flags_keep_forward_equal_to_step(small_batch, flags):
    torch.manual_seed(0)
    model = SpikingMamba(_small(**flags)).eval()
    out = model(small_batch)
    by_steps = model.forward_by_steps(small_batch)
    mask = small_batch.mask()
    assert (out.logits - by_steps.logits).abs()[mask].max() < 1e-4
    assert (out.p_halt - by_steps.p_halt).abs()[mask].max() < 1e-4


def test_naive_beta_forgets_and_shift_leak_remembers():
    """The block-level version of the fix-#1 regression: with no input after packet 1, the corrected
    state is still alive 50 packets later; the naive form is dead."""
    torch.manual_seed(0)
    alive, dead = [], []
    for form, sink in (("shift_leak", alive), ("naive", dead)):
        blk = SpikingMambaBlock(_small(beta_form=form, selective=False))
        with torch.no_grad():
            blk.dt_param.fill_(blk.raw_for_dt(1e-3).item())         # dt = 1e-3: abar ~ 1 -> k = 8 everywhere
        u = torch.zeros(1, blk.cfg.d_inner, blk.cfg.d_state)
        c = torch.ones(1, blk.cfg.d_inner)
        dt, Bm, Cm = blk.selectivity(c)
        u, _ = blk.ssm_update(u, c, dt, Bm, Cm)
        u0 = u.abs().mean()
        for _ in range(50):
            u, _ = blk.ssm_update(u, torch.zeros_like(c), dt, Bm, Cm)
        sink.append(float(u.abs().mean() / u0))
    assert alive[0] > math.exp(-50 / 256) * 0.9 and dead[0] < 1e-6, (alive, dead)


def test_clamp_ste_gradient_passes_outside_the_range():
    x = torch.tensor([-1.0, 0.05, 2.0], requires_grad=True)
    y = clamp_ste(x, 1e-4, 0.5)
    assert torch.allclose(y, torch.tensor([1e-4, 0.05, 0.5]), atol=1e-6)
    y.sum().backward()
    assert torch.equal(x.grad, torch.ones(3))


def test_surrogate_training_reduces_loss(small_batch):
    torch.manual_seed(0)
    model = SpikingMamba(_small())
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    mask = small_batch.mask()
    losses = []
    for _ in range(12):
        out = model(small_batch)
        loss = per_packet_ce(out.logits, small_batch.label, mask)
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(loss.item())
    assert losses[-1] < losses[0] * 0.9, losses
    # spike rates after a few steps are still alive (no dead layer)
    model.train()
    with SpikeRecorder(model) as rec:
        model(small_batch)
    for name, r in rec.summary().items():
        assert r["rate"] > 0.005, f"{name} died: {r['rate']}"


def test_recorders_concatenate_per_flow_counts_across_batches(small_batch):
    """Per-flow counts over batches of different sizes (the last batch of a split is smaller):
    SpikeRecorder and OpCounter concatenate across batches and add only within a batch."""
    from spiky.data.contract import Batch
    from spiky.energy.counter import OpCounter

    torch.manual_seed(0)
    model = SpikingMamba(_small()).eval()
    n = small_batch.batch_size
    sub = lambda a, b: Batch(**{k: getattr(small_batch, k)[a:b] for k in  # noqa: E731
                                ("header", "raw_bytes", "length", "flow_len", "label", "shared_label")})
    with torch.no_grad(), SpikeRecorder(model) as rec, OpCounter(model) as oc:
        model(sub(0, n - 5))
        rec.next_batch()
        oc.next_batch()
        model.forward_by_steps(sub(n - 5, n))      # a smaller batch, through step: calls add up per flow
        rec.next_batch()
        oc.next_batch()
    counts = rec.per_sample_counts()
    assert all(c.shape == (n,) for c in counts.values())
    assert oc.per_sample()["sops"].shape == (n,)
    # the same flows seen in one batch give the same per-flow numbers
    with torch.no_grad(), SpikeRecorder(model) as rec1, OpCounter(model) as oc1:
        model(small_batch)
    for name, c in rec1.per_sample_counts().items():
        assert torch.allclose(c, counts[name]), name
    assert torch.allclose(oc1.per_sample()["sops"], oc.per_sample()["sops"])
    # without next_batch(), a batch of a different size still starts a new batch (safety net)
    with torch.no_grad(), SpikeRecorder(model) as rec2:
        model(sub(0, n - 5))
        model(sub(n - 5, n))
    assert all(c.shape == (n,) for c in rec2.per_sample_counts().values())


def test_masked_bn_is_batchnorm_over_the_real_packets():
    from spiky.models.spiking.block import masked_bn

    torch.manual_seed(0)
    x = torch.randn(3, 5, 4)
    mask = torch.tensor([[1, 1, 1, 0, 0], [1, 1, 1, 1, 1], [1, 0, 0, 0, 0]], dtype=torch.bool)
    ours, ref = torch.nn.BatchNorm1d(4, momentum=0.3), torch.nn.BatchNorm1d(4, momentum=0.3)
    with torch.no_grad():
        ours.weight.uniform_(0.5, 2)
        ours.bias.normal_()
    ref.load_state_dict(ours.state_dict())
    out = masked_bn(ours, x, mask)
    torch.testing.assert_close(out[mask], ref(x[mask]))                     # real packets: plain BN on them
    for name in ("running_mean", "running_var", "num_batches_tracked"):
        torch.testing.assert_close(getattr(ours, name), getattr(ref, name))
    mean, var = x[mask].mean(0), x[mask].var(0, unbiased=False)            # padding: the same transform
    torch.testing.assert_close(out[~mask], (x[~mask] - mean) / torch.sqrt(var + ours.eps) * ours.weight + ours.bias)
    ours.eval()
    torch.testing.assert_close(masked_bn(ours, x, mask), ours(x.reshape(-1, 4)).view_as(x))


@pytest.mark.parametrize("selective", [True, False])
def test_train_and_eval_compute_the_same_function(small_batch, selective):
    """The Stage 1 failure on Edge-IIoTset (eval macro-F1 0.31, 0.66 with batch statistics, on the
    training flows): v0 normalised every packet position with its own batch statistics in training
    and with one running average in eval. Now every BN pools over all real packets, so once the
    running averages hold this batch's statistics, eval reproduces the training-mode forward exactly."""
    torch.manual_seed(0)
    assert (~small_batch.mask()).any(), "the batch must contain padding"
    model = SpikingMamba(SpikingMambaConfig(num_classes=6, d_model=16, n_layers=2, d_state=8,
                                            selective=selective)).double()
    batch = type(small_batch)(**{f: (v.double() if v.is_floating_point() else v)
                                 for f, v in vars(small_batch).items()})
    bns = [m for m in model.modules() if isinstance(m, torch.nn.BatchNorm1d) and "encoder" not in str(m)]
    for bn in bns:
        bn.momentum = 1.0                                   # running averages := this batch's statistics
    model.train()
    with torch.no_grad():
        train_out = model(batch)
    n = int(batch.mask().sum())
    for bn in bns:
        bn.running_var.mul_((n - 1) / n)                     # BN keeps the unbiased variance; training used the biased one
    model.eval()
    with torch.no_grad():
        eval_out = model(batch)
    m = batch.mask()
    torch.testing.assert_close(eval_out.logits[m], train_out.logits[m])
    torch.testing.assert_close(eval_out.aux["output_spike_rate"][m], train_out.aux["output_spike_rate"][m])


@pytest.mark.parametrize("dt_param", ["softplus", "clamp"])
def test_dt_of_inverts_and_bounds(dt_param):
    blk = SpikingMambaBlock(_small(dt_param=dt_param))
    dts = torch.tensor([1e-4, 1e-3, 0.05, 0.5])
    torch.testing.assert_close(blk.dt_of(blk.raw_for_dt(dts)), dts, rtol=1e-4, atol=1e-7)
    assert blk.dt_of(torch.tensor([-50.0, 50.0])).tolist() == pytest.approx([blk.cfg.dt_floor, blk.cfg.dt_clip], rel=0.02)
    init = blk.dt_of(blk.dt_proj.bias.detach())                    # log-uniform init lands in [dt_min, dt_max]
    assert init.min() >= blk.cfg.dt_min * 0.99 and init.max() <= blk.cfg.dt_max * 1.01


def test_softplus_dt_keeps_the_raw_gradient_bounded_at_small_dt():
    """ADR 0011: d k / d dt grows like 1/dt. Through softplus (slope ~dt at small dt) the gradient on the raw
    pre-activation stays O(1); through the v0 identity-slope clamp it grows like 1/dt (the Edge-IIoTset
    Stage 1 instability: dt_proj carried up to 99 % of a gradient norm of 20-4000)."""
    from spiky.models.spiking.shift_leak import k_from_dtA

    grads = {}
    for form in ("softplus", "clamp"):
        blk = SpikingMambaBlock(_small(dt_param=form))
        raw = blk.raw_for_dt(torch.tensor([5e-3, 5e-2, 4e-1])).requires_grad_()
        A = -torch.ones(3, 1)                                      # k = -log2(1 - exp(-dt)): 7.6, 4.3, 1.6, inside [1, 8]
        k_from_dtA(blk.dt_of(raw), A).sum().backward()
        grads[form] = raw.grad.abs()
    assert grads["clamp"][0] > 50 * grads["clamp"][2]              # 1/dt growth
    assert grads["softplus"].max() < 2.0 and grads["softplus"][0] < grads["clamp"][0] / 50

