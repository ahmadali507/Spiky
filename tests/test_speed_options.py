"""Options that only change how fast training runs, never what it computes:

  * `train.compile_step` compiles each spiking block's per-packet core; the compiled model must give the
    same outputs, spikes and gradients as the eager one (checked with the aot_eager backend, which needs
    no Triton, so the test runs on any machine; Kaggle uses inductor);
  * the Kaggle runner's `per_gpu` workers: every GPU gets one worker before any gets a second.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import torch

from spiky.models.spiking.block import SpikingMambaConfig
from spiky.models.spiking.model import SpikingMamba
from spiky.train.losses import per_packet_ce
from spiky.train.train_teacher import compile_steps

ROOT = Path(__file__).resolve().parents[1]


def _loss_and_grads(model, batch):
    out = model(batch, return_states=True)
    loss = per_packet_ce(out.logits, batch.label, batch.mask(), None, 0.5)
    model.zero_grad(set_to_none=True)
    loss.backward()
    return out, loss.detach(), {n: p.grad.detach().clone() for n, p in model.named_parameters() if p.grad is not None}


@pytest.mark.parametrize("selective", [True, False])
def test_compiled_step_matches_eager(small_batch, selective):
    torch.manual_seed(0)
    eager = SpikingMamba(SpikingMambaConfig(num_classes=6, d_model=16, n_layers=2, d_state=8, selective=selective))
    compiled = SpikingMamba(SpikingMambaConfig(num_classes=6, d_model=16, n_layers=2, d_state=8, selective=selective))
    compiled.load_state_dict(eager.state_dict())
    assert compile_steps(compiled, "aot_eager") == 2
    assert compile_steps(compiled, "aot_eager") == 0          # idempotent: already compiled blocks are skipped
    for train in (True, False):
        eager.train(train)
        compiled.train(train)
        oe, le, ge = _loss_and_grads(eager, small_batch)
        oc, lc, gc = _loss_and_grads(compiled, small_batch)
        torch.testing.assert_close(lc, le, rtol=1e-5, atol=1e-6)
        torch.testing.assert_close(oc.logits, oe.logits, rtol=1e-5, atol=1e-5)
        torch.testing.assert_close(oc.aux["output_spike_rate"], oe.aux["output_spike_rate"])
        assert ge.keys() == gc.keys()
        for n in ge:
            torch.testing.assert_close(gc[n], ge[n], rtol=1e-4, atol=1e-5, msg=n)
    # the weights stay plain parameters: checkpoints of a compiled run load into an eager model
    assert compiled.state_dict().keys() == eager.state_dict().keys()


def test_compile_off_changes_nothing(small_batch):
    model = SpikingMamba(SpikingMambaConfig(num_classes=6, d_model=16, n_layers=2, d_state=8))
    for off in (None, False, ""):
        assert compile_steps(model, off) == 0
    assert all("_core_step" not in m.__dict__ for m in model.modules())


def _runner():
    spec = importlib.util.spec_from_file_location("run_batch", ROOT / "scripts" / "kaggle" / "run_batch.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_runner_slots_fill_every_gpu_first():
    rb = _runner()
    assert rb.slots(2, 1) == [(0, "GPU0"), (1, "GPU1")]
    assert rb.slots(2, 2) == [(0, "GPU0.0"), (1, "GPU1.0"), (0, "GPU0.1"), (1, "GPU1.1")]
    assert rb.slots(1, 0) == [(0, "GPU0")]                     # nonsense values fall back to one per GPU


def test_chained_rounds_pick_on_validation_and_carry_the_winner(tmp_path, monkeypatch):
    """The in-session coordinate search makes the same choices as running the rounds one by one:
    a candidate replaces the reference only if it beats it by more than 0.002 on validation, the
    winner's values carry into every later run, later rounds reuse the previous winner as their
    reference, and a failed candidate is skipped."""
    import json

    rb = _runner()
    monkeypatch.setattr(rb, "SRC", tmp_path / "src")
    monkeypatch.setattr(rb, "WORK", tmp_path / "work")
    (tmp_path / "work").mkdir()
    effect = {("kd", 2.0): 0.010, ("kd", 0.5): -0.02, ("st", 0.3): 0.001, ("st", 0.0): -0.03,
              ("halt", 0.3): 0.005, ("halt", 0.05): -0.01}
    short = {"train.distill.lambda_kd": "kd", "train.distill.lambda_state": "st", "train.lambda_halt": "halt"}
    ran: list[dict] = []

    def fake_run(jobs):
        for j in jobs:
            ran.append(j)
            if j["name"].endswith("halt0.05"):
                continue                                   # this run "crashed": no result.json
            cfg = dict(x.split("=") for x in j["set"])
            f1 = 0.80 + sum(effect.get((short[k], float(v)), 0.0) for k, v in cfg.items() if k in short)
            d = rb.SRC / j["run_root"] / j["ds"] / j["model"] / "seed0"
            d.mkdir(parents=True)
            (d / "result.json").write_text(json.dumps({"status": "done", "val_macro_f1": f1}))

    batch = {"models": ["spiking_mamba"], "datasets": ["edge_iiotset"], "label_keys": ["label"], "seeds": [0],
             "run_root": "runs/stage2_tune", "set": ["train.epochs=8"], "rounds": [
                 {"name": "r1_kd", "tag": "kd", "key": "train.distill.lambda_kd", "ref": 1.0, "values": [0.5, 2.0]},
                 {"name": "r2_state", "tag": "st", "key": "train.distill.lambda_state", "ref": 0.1,
                  "values": [0.0, 0.3]},
                 {"name": "r3_halt", "tag": "halt", "key": "train.lambda_halt", "ref": 0.1, "values": [0.05, 0.3]}]}
    rows = rb.run_rounds(batch, fake_run)

    assert [j["name"] for j in ran] == ["r1_kd-kd1.0_ref", "r1_kd-kd0.5", "r1_kd-kd2.0",
                                        "r2_state-st0.0", "r2_state-st0.3", "r3_halt-halt0.05", "r3_halt-halt0.3"]
    assert [r["winner"] for r in rows] == [2.0, 0.1, 0.3]   # +0.001 is a tie: the reference stays
    assert all("train.distill.lambda_kd=2.0" in j["set"] for j in ran[3:])
    assert all("train.distill.lambda_state=0.1" in j["set"] for j in ran[5:])
    assert all(j["set"][0] == "train.epochs=8" for j in ran)
    # round 2's reference is round 1's winner run, at round 2's reference value
    assert rows[1]["runs"][0] == {"value": 0.1, "run": "runs/stage2_tune/r1_kd/kd2.0", "val_macro_f1": 0.81,
                                  "reference": True}
    # every run pins every tuned key, so that reuse holds whatever the config defaults are
    assert all(sum(k in x for x in j["set"] for k in short) == 3 for j in ran)
    assert "train.distill.lambda_state=0.1" in ran[0]["set"] and "train.lambda_halt=0.1" in ran[0]["set"]
    assert rows[2]["runs"][1]["val_macro_f1"] is None       # the crashed run is listed, never chosen
    out = json.loads((tmp_path / "work" / "rounds.json").read_text())
    assert out["chosen"] == {"train.distill.lambda_kd": 2.0, "train.distill.lambda_state": 0.1,
                             "train.lambda_halt": 0.3}
    assert out["winner_run"] == "runs/stage2_tune/r3_halt/halt0.3"


def test_runner_kills_a_job_still_running_at_the_deadline(tmp_path, monkeypatch):
    """A job that would outlive the session is stopped at KILL_AFTER_H, so the runner still packs the
    outputs of every finished job before Kaggle's 12 h limit ends the session."""
    import queue
    import time

    rb = _runner()
    src, work = tmp_path / "src", tmp_path / "work"
    (src / "scripts" / "baselines").mkdir(parents=True)
    (src / "scripts" / "baselines" / "run_baselines.py").write_text("import time\ntime.sleep(60)\n")
    (work / "logs").mkdir(parents=True)
    monkeypatch.setattr(rb, "SRC", src)
    monkeypatch.setattr(rb, "WORK", work)
    monkeypatch.setattr(rb, "T0", time.time())
    monkeypatch.setattr(rb, "KILL_AFTER_H", 2 / 3600)
    jobs: queue.Queue = queue.Queue()
    jobs.put({"name": "slow", "model": "m", "ds": "d", "key": "label", "seeds": [0], "run_root": "r", "set": []})
    results: list = []
    t = time.time()
    rb.worker(0, "GPU0", jobs, results, None)
    assert time.time() - t < 30
    assert results == [{"job": "slow", "gpu": "GPU0", "rc": -9, "hours": results[0]["hours"]}]
    assert "KILLED slow" in (work / "progress.log").read_text()


def test_runner_links_an_input_one_level_down(tmp_path, monkeypatch):
    """Kaggle drops the uploaded folder's own name (spiky-ckpts holds baselines/..., not runs/baselines/...),
    so the Stage 2 batch links it as ckpts/runs; the parent folder must be created first."""
    rb = _runner()
    inp, src, work = tmp_path / "input", tmp_path / "src", tmp_path / "work"
    (inp / "datasets" / "me" / "spiky-ckpts" / "baselines" / "d").mkdir(parents=True)
    (inp / "datasets" / "me" / "spiky-ckpts" / "baselines" / "d" / "best.pt").write_text("x")
    src.mkdir()
    work.mkdir()
    monkeypatch.setattr(rb, "INPUT", inp)
    monkeypatch.setattr(rb, "SRC", src)
    monkeypatch.setattr(rb, "WORK", work)
    rb.link_inputs({"ckpts/runs": "spiky-ckpts"})
    assert (src / "ckpts" / "runs" / "baselines" / "d" / "best.pt").read_text() == "x"
