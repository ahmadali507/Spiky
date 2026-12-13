"""Stage 2 (spiky/train/distill.py): the loss terms, and the whole chain teacher -> Stage 1 -> Stage 2."""

from __future__ import annotations

import json

import pytest
import torch

from spiky.baselines.experiment import Job, run_job
from spiky.data.synthetic import write_dataset
from spiky.models.base import ModelOutput
from spiky.train.distill import kd_loss, sparsity_loss, standardize, state_layers, state_loss

SMALL = {"model.d_model": 16, "model.n_layers": 3, "model.d_state": 4, "model.expand": 2}


def _mask(B=3, L=6, lengths=(6, 4, 2)):
    return torch.arange(L)[None, :] < torch.tensor(lengths)[:, None]


def test_kd_loss_zero_for_the_teacher_itself_and_positive_otherwise():
    torch.manual_seed(0)
    t = torch.randn(3, 6, 5)
    m = _mask()
    assert kd_loss(t, t, m).abs() < 1e-6
    assert kd_loss(torch.randn(3, 6, 5), t, m) > 0
    # padded positions do not count
    s = t.clone()
    s[2, 3:] = torch.randn(3, 5) * 10
    assert kd_loss(s, t, m).abs() < 1e-6


def test_state_loss_ignores_per_channel_scale_and_counts_only_valid_packets():
    """z-standardisation: a student state that is an affine copy of the teacher's per (channel, state) has
    zero loss, so integer-scale student states can be aligned with float teacher states."""
    torch.manual_seed(0)
    m = _mask()
    h = [torch.randn(3, 6, 8, 4) for _ in range(4)]
    scale, shift = torch.rand(1, 1, 8, 4) * 5 + 0.1, torch.randn(1, 1, 8, 4)
    u = [x * scale + shift for x in h]
    assert state_loss(u, h, m) < 1e-4
    assert state_loss([torch.randn_like(x) for x in h], h, m) > 0.5
    z = standardize(h[0], m)
    valid = z[m]
    assert torch.allclose(valid.mean(0), torch.zeros(8, 4), atol=1e-5)
    assert state_layers(4) == [0, 2, 3] and state_layers(1) == [0]
    with pytest.raises(ValueError):
        state_loss(u[:3], h, m)


def test_sparsity_loss_is_the_mean_rate_over_valid_packets():
    m = _mask()
    rates = torch.zeros(3, 6, 2)
    rates[m] = 0.25
    rates[~m] = 1.0                                       # padding must not count
    out = ModelOutput(torch.zeros(3, 6, 5), torch.zeros(3, 6), aux={"output_spike_rate": rates})
    assert torch.isclose(sparsity_loss(out, m), torch.tensor(0.25))
    assert sparsity_loss(ModelOutput(torch.zeros(3, 6, 5), torch.zeros(3, 6)), m) is None


def test_stage2_chain_teacher_stage1_stage2(tmp_path):
    """Teacher and Stage 1 student trained by the baseline runner, then Stage 2 from their checkpoints:
    the run starts from the Stage 1 weights, logs every distillation term, and is evaluated like any job."""
    data = tmp_path / "data"
    write_dataset(data, n_flows=240, seed=0)
    base = {"data.dir": str(data), "device": "cpu", "train.epochs": 1, "train.batch_size": 64, **SMALL}
    for model in ("mamba_teacher", "spiking_mamba"):
        r = run_job(Job(model, "synthetic", 0), run_root=tmp_path / "runs" / "baselines", tuned_dir=None,
                    overrides=base, eval_splits=("val",))
        assert r["status"] == "done", r
    over = {**base, "train.epochs": 2, "train.distill.ckpt_root": str(tmp_path), "train.distill.lambda_sparse": 0.01,
            "train.distill.state_warmup_epochs": 1}
    r = run_job(Job("spiking_mamba", "synthetic", 0), train_config="configs/train/stage2.yaml",
                run_root=tmp_path / "runs" / "stage2", tuned_dir=None, overrides=over, eval_splits=("val", "test"))
    assert r["status"] == "done", r
    run = tmp_path / "runs" / "stage2" / "synthetic" / "spiking_mamba" / "seed0"
    rows = [json.loads(line) for line in (run / "metrics.jsonl").read_text(encoding="utf-8").splitlines()]
    epochs = [row for row in rows if "epoch" in row]
    assert len(epochs) == 2
    for key in ("train_kd", "train_state", "train_sparse", "train_ce", "train_lambda_state"):
        assert key in epochs[0], (key, sorted(epochs[0]))
    assert epochs[0]["train_lambda_state"] < epochs[1]["train_lambda_state"] <= 0.1 + 1e-9   # warm-up
    assert 0.0 <= r["test"]["macro_f1"] <= 1.0


def test_stage2_refuses_a_teacher_that_saw_another_input_view(tmp_path):
    data = tmp_path / "data"
    write_dataset(data, n_flows=200, seed=0)
    base = {"data.dir": str(data), "device": "cpu", "train.epochs": 1, "train.batch_size": 64, **SMALL}
    r = run_job(Job("mamba_teacher", "synthetic", 0), run_root=tmp_path / "runs" / "baselines", tuned_dir=None,
                overrides={**base, "data.shortcut_features": "keep"}, eval_splits=("val",))
    assert r["status"] == "done"
    with pytest.raises(ValueError, match="TTL/window"):
        run_job(Job("spiking_mamba", "synthetic", 0), train_config="configs/train/stage2.yaml",
                run_root=tmp_path / "runs" / "stage2", tuned_dir=None, eval_splits=("val",),
                overrides={**base, "train.distill.ckpt_root": str(tmp_path), "train.distill.init_ckpt": None})


@pytest.mark.parametrize("total", [3, 4, 5, 6, 10, 14, 20, 1040])
def test_one_cycle_warm_up_is_valid_for_short_runs(total):
    """The shared loop's warm-up fraction keeps OneCycleLR's phases apart on tiny runs (smoke tests)."""
    pct = min(0.5, max(0.1, 1.5 / max(1, total)))
    opt = torch.optim.SGD([torch.zeros(1, requires_grad=True)], lr=1.0)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1.0, total_steps=total, pct_start=pct)
    for _ in range(total - 1):
        opt.step()
        sched.step()


def test_train_student_smoke_entry_point(tmp_path, monkeypatch):
    """`python -m spiky.train.train_student --smoke`: teacher, Stage 1 and Stage 2 on synthetic data."""
    from spiky.train import train_student

    monkeypatch.chdir(tmp_path)
    r = train_student.main(["--smoke", "--set", "device=cpu", "model.d_model=16", "model.n_layers=2",
                            "model.d_state=4"])
    assert r["status"] == "done" and 0.0 <= r["test"]["macro_f1"] <= 1.0
    assert (tmp_path / "runs" / "stage2_smoke" / "runs" / "stage2" / "synthetic" / "spiking_mamba" / "seed0"
            / "best.pt").exists()


def test_a_tuning_run_never_computes_test(tmp_path):
    """Tuning runs (configs/baselines/stage2_tune.yaml + train.eval_test=false) are chosen on validation and
    leave no test number behind: none in metrics.jsonl, no eval_test.json; validation is still recorded."""
    data = tmp_path / "data"
    write_dataset(data, n_flows=240, seed=0)
    base = {"data.dir": str(data), "device": "cpu", "train.epochs": 1, "train.batch_size": 64, **SMALL}
    for model in ("mamba_teacher", "spiking_mamba"):
        run_job(Job(model, "synthetic", 0), run_root=tmp_path / "runs" / "baselines", tuned_dir=None,
                overrides=base, eval_splits=("val",))
    over = {**base, "train.distill.ckpt_root": str(tmp_path), "train.eval_test": False}
    r = run_job(Job("spiking_mamba", "synthetic", 0), train_config="configs/train/stage2.yaml",
                run_root=tmp_path / "runs" / "tune", tuned_dir=None, overrides=over, eval_splits=("val",))
    assert r["status"] == "done", r
    run = tmp_path / "runs" / "tune" / "synthetic" / "spiking_mamba" / "seed0"
    text = (run / "metrics.jsonl").read_text(encoding="utf-8")
    assert '"test/' not in text and not (run / "eval_test.json").exists()
    assert (run / "eval_val.json").exists() and 0.0 <= r["val_macro_f1"] <= 1.0
    assert "test" not in r
