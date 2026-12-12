"""Person A's baselines (plan Phase 2): CNN-LSTM, causal Transformer, standard SNN, XGBoost on prefixes,
and the runner / search / tables around them.

The model-contract suite (shapes, forward == step, gradients) already runs on the three registry
entries in tests/test_model_registry.py; these tests pin what is specific to the baselines:
  * each is strictly causal and blind to padding, so a per-packet prediction never reads the future;
  * sizes are in the teacher's range, per-flow state is O(1) except the Transformer's KV cache;
  * the SNN's spikes are binary, recorded per module, and its BatchNorm ignores padded packets;
  * XGBoost's prefix features use the first k packets only (no flow-length leak);
  * one job runs end to end (compose -> train -> harness -> tables), resumes, and fails loudly.
"""

from __future__ import annotations

import json
from dataclasses import fields

import numpy as np
import pytest
import torch
import yaml

from spiky.baselines.experiment import (
    XGBOOST,
    DatasetNotReady,
    Job,
    check_model,
    compose_config,
    dataset_status,
    known_models,
    make_jobs,
    nest,
    run_grid,
    run_job,
)
from spiky.baselines.registry import build_model
from spiky.baselines.results import collect, render, summary_json, write_results
from spiky.baselines.search import load_search_config, run_search, sample, search_space, trial_params, write_tuned
from spiky.baselines.xgboost_prefix import N_FEATURES, fast_macro_f1, feature_names, prefix_statistics
from spiky.data.contract import L_MAX, Batch
from spiky.data.dataset import load_meta
from spiky.data.synthetic import generate_flows, stack_flows, write_dataset
from spiky.deploy.export_onnx import flatten_state
from spiky.metrics.classification import macro_f1
from spiky.metrics.spikes import SpikeRecorder
from spiky.train.losses import per_packet_ce

NEURAL = ("cnn_lstm", "transformer", "snn")
SMALL = {"cnn_lstm": dict(conv_channels=16, lstm_hidden=24), "transformer": dict(d_ff=32),
         "snn": dict(hidden=32)}


def _core_parameters(model) -> int:
    front = ("embed", "encoder", "classifier", "halting")
    return sum(p.numel() for n, p in model.named_parameters() if n.split(".")[0] not in front)


def _pad(batch: Batch, extra: int) -> Batch:
    """The same flows with `extra` more padded packets at the end."""
    B = batch.batch_size
    return Batch(torch.cat([batch.header, torch.zeros(B, extra, batch.header.shape[-1])], 1),
                 torch.cat([batch.raw_bytes, torch.zeros(B, extra, batch.raw_bytes.shape[-1], dtype=torch.uint8)], 1),
                 batch.length, batch.flow_len, batch.label, batch.shared_label)


def _truncate(batch: Batch, n: int) -> Batch:
    """The first n packets of every flow (so that there is room to pad below L_MAX)."""
    return Batch(batch.header[:, :n], batch.raw_bytes[:, :n], batch.length.clamp(max=n), batch.flow_len,
                 batch.label, batch.shared_label)


def _state_numel(state) -> int:
    return sum(t.numel() for t in flatten_state(state)[0])


# ---- the three streaming baselines ------------------------------------------------------------
@pytest.mark.parametrize("name", NEURAL)
def test_parameter_budget_is_in_the_teachers_range(name):
    model = build_model(name, 6)
    assert 90_000 <= _core_parameters(model) <= 150_000, _core_parameters(model)   # teacher blocks: ~131K
    assert model.count_parameters() < 200_000


@pytest.mark.parametrize("name", NEURAL)
def test_predictions_are_causal(name, small_batch):
    """Changing packets from t0 on must not change any logit before t0."""
    model = build_model(name, 6).eval()
    t0 = 3
    changed = Batch(small_batch.header.clone(), small_batch.raw_bytes.clone(), small_batch.length,
                    small_batch.flow_len, small_batch.label, small_batch.shared_label)
    changed.header[:, t0:] = torch.randn_like(changed.header[:, t0:])
    changed.raw_bytes[:, t0:] = torch.randint(0, 256, changed.raw_bytes[:, t0:].shape, dtype=torch.uint8)
    with torch.no_grad():
        a, b = model(small_batch), model(changed)
    torch.testing.assert_close(a.logits[:, :t0], b.logits[:, :t0], atol=1e-6, rtol=0)
    assert (a.logits[:, t0:] - b.logits[:, t0:]).abs().max() > 1e-3            # and the change is visible after


@pytest.mark.parametrize("name", NEURAL)
def test_padding_and_batch_composition_do_not_change_valid_outputs(name, small_batch):
    model = build_model(name, 6).eval()
    batch = _truncate(small_batch, 40)
    mask = batch.mask()
    L = batch.seq_len
    with torch.no_grad():
        ref = model(batch)
        padded = model(_pad(batch, 5))
        half = model(Batch(*[getattr(batch, f.name)[:7] for f in fields(Batch)]))
    torch.testing.assert_close(ref.logits[mask], padded.logits[:, :L][mask], atol=1e-5, rtol=0)
    torch.testing.assert_close(ref.p_halt[mask], padded.p_halt[:, :L][mask], atol=1e-5, rtol=0)
    torch.testing.assert_close(ref.logits[:7][mask[:7]], half.logits[mask[:7]], atol=1e-5, rtol=0)


def test_state_is_constant_except_for_the_transformer_kv_cache(small_batch):
    sizes = {}
    for name in NEURAL:
        model = build_model(name, 6).eval()
        state = model.init_state(small_batch.batch_size, "cpu")
        sizes[name] = []
        with torch.no_grad():
            for t in range(6):
                state = model.step(small_batch.packet(t), state).state
                sizes[name].append(_state_numel(state))
    for name in ("cnn_lstm", "snn"):
        assert len(set(sizes[name][1:])) == 1, (name, sizes[name])               # O(1) in the flow length
    tr = build_model("transformer", 6)
    B = small_batch.batch_size
    cache = [s - B for s in sizes["transformer"]]                                # minus the packet counter
    assert cache == [B * tr.state_floats(t) for t in range(1, 7)]                # grows by one row per packet
    assert tr.state_floats(L_MAX) == 2 * 2 * 64 * 64
    assert tr.attention_macs(1) == 2 * 2 * 64 and tr.attention_macs(64) == 2 * 64 * 64 * 65


def test_cnn_lstm_manual_ops_are_the_lstm():
    model = build_model("cnn_lstm", 6, lstm_layers=2)
    gates = sum(p.numel() for n, p in model.lstm.named_parameters() if n.startswith("weight"))
    assert model.manual_ops_per_packet() == {"mac": gates + 2 * 3 * model.cfg.lstm_hidden, "acc": 0}


@pytest.mark.parametrize("name,kw", [("cnn_lstm", dict(use_bytes=False)), ("cnn_lstm", dict(conv_layers=1, conv_kernel=5)),
                                     ("cnn_lstm", dict(lstm_layers=2)), ("transformer", dict(use_header=False)),
                                     ("transformer", dict(n_heads=8, mask_shortcut_features=True)),
                                     ("snn", dict(use_bytes=False)), ("snn", dict(norm=False, n_layers=3)),
                                     ("snn", dict(level_every_packet=True, learn_thresholds=False))])
def test_config_flags_keep_forward_equal_to_step(name, kw, small_batch):
    model = build_model(name, 6, **SMALL[name], **kw).eval()
    with torch.no_grad():
        full, stepped = model(small_batch), model.forward_by_steps(small_batch)
    mask = small_batch.mask()
    torch.testing.assert_close(full.logits[mask], stepped.logits[mask], atol=1e-4, rtol=0)
    torch.testing.assert_close(full.p_halt[mask], stepped.p_halt[mask], atol=1e-4, rtol=0)


@pytest.mark.parametrize("name", NEURAL)
def test_a_few_gradient_steps_reduce_the_loss(name, small_batch):
    model = build_model(name, 6, **SMALL[name]).train()
    opt = torch.optim.Adam(model.parameters(), lr=5e-3)
    mask, losses = small_batch.mask(), []
    for _ in range(25):
        loss = per_packet_ce(model(small_batch).logits, small_batch.label, mask)
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(loss.item())
    assert losses[-1] < 0.7 * losses[0], (losses[0], losses[-1])


# ---- the SNN ------------------------------------------------------------------------------------
def test_snn_spikes_are_binary_and_recorded_in_both_paths(small_batch):
    model = build_model("snn", 6).train()
    assert set(model.spiking_modules()) == {"encoder", "neurons.0", "neurons.1"}
    assert not getattr(model, "is_spiking", False)             # the model's own output is not a spike tensor
    seen = []
    hook = model.neurons[0].register_forward_hook(lambda m, i, o: seen.append(o[0]))
    with torch.no_grad(), SpikeRecorder(model) as rec:
        for _ in range(3):                                     # let the BatchNorm statistics settle
            rec.reset()
            model(small_batch)
        forward = rec.summary()
        model.eval()
        rec.reset()
        model.forward_by_steps(small_batch)
        stepped = rec.summary()
    hook.remove()
    assert all(bool(((s == 0) | (s == 1)).all()) for s in seen)
    L = small_batch.seq_len
    for lif in ("neurons.0", "neurons.1"):
        assert forward[lif]["calls"] == L and stepped[lif]["calls"] == L
        assert 0.01 < forward[lif]["rate"] < 0.6, forward[lif]  # alive and not saturated at initialisation


def test_snn_batchnorm_statistics_ignore_padded_packets(small_batch):
    a, b = build_model("snn", 6), build_model("snn", 6)
    b.load_state_dict(a.state_dict())
    a.train()(small_batch)
    b.train()(_pad(small_batch, 9))
    for na, nb in zip(a.norms, b.norms, strict=True):
        torch.testing.assert_close(na.running_mean, nb.running_mean, atol=1e-6, rtol=0)
        torch.testing.assert_close(na.running_var, nb.running_var, atol=1e-6, rtol=0)


def test_snn_trains_on_a_single_one_packet_flow(small_batch):
    one = Batch(small_batch.header[:1, :1], small_batch.raw_bytes[:1, :1], torch.ones(1, dtype=torch.long),
                small_batch.flow_len[:1], small_batch.label[:1], small_batch.shared_label[:1])
    out = build_model("snn", 6).train()(one)                   # no batch statistics to compute: must not raise
    assert torch.isfinite(out.logits).all()


# ---- XGBoost on prefix statistics ---------------------------------------------------------------
def _reference_statistics(header, raw_bytes, length, k):
    feats = []
    for i in range(header.shape[0]):
        n = int(min(length[i], header.shape[1] if k is None else k))
        h = header[i, :n].astype(np.float32)
        hist = np.bincount(raw_bytes[i, :n].reshape(-1), minlength=256).astype(np.float32) / n
        feats.append(np.concatenate([h.mean(0), h.std(0), h.min(0), h.max(0), h[-1], [n], hist]))
    return np.stack(feats)


def test_prefix_statistics_match_a_plain_loop():
    d = stack_flows(generate_flows(60, seed=3))
    assert len(feature_names()) == N_FEATURES == 5 * 19 + 1 + 256
    for k in (1, 4, 64, None):
        X = prefix_statistics(d["header"], d["raw_bytes"], d["length"], k, chunk=17)
        assert X.shape == (60, N_FEATURES) and X.dtype == np.float32
        np.testing.assert_allclose(X, _reference_statistics(d["header"], d["raw_bytes"], d["length"], k),
                                   rtol=1e-5, atol=1e-4)


def test_prefix_statistics_never_read_past_k():
    """The features after k packets must be the same whatever the flow does afterwards, and however
    long it turns out to be: the total flow length is the future and is not a feature."""
    d = stack_flows(generate_flows(40, seed=4))
    keep = d["length"] > 4
    header, raw, length = d["header"][keep].copy(), d["raw_bytes"][keep].copy(), d["length"][keep].copy()
    X = prefix_statistics(header, raw, length, 4)
    header[:, 4:] = 7.0
    raw[:, 4:] = 255
    np.testing.assert_array_equal(X, prefix_statistics(header, raw, np.full_like(length, L_MAX), 4))


def test_fast_macro_f1_is_the_project_metric():
    rng = np.random.default_rng(0)
    y, p = rng.integers(0, 5, 500), rng.integers(0, 4, 500)
    assert fast_macro_f1(y, p, 7) == pytest.approx(macro_f1(y, p, 7))         # classes 5, 6 absent: left out
    assert macro_f1(y, p, 7) == pytest.approx(macro_f1(y, p, 5))
    assert macro_f1(np.array([0, 1]), np.array([0, 2]), 3) == pytest.approx((1 + 0 + 0) / 3)  # predicted-absent counts


def test_xgboost_fit_predict_outputs_and_roundtrip(tmp_path):
    pytest.importorskip("xgboost")
    from spiky.baselines.xgboost_prefix import XGBoostPrefixBaseline
    from spiky.eval.harness import evaluate

    tr, va, te = (stack_flows(generate_flows(n, seed=s)) for n, s in ((600, 0), (150, 1), (150, 2)))
    tr["label"][tr["label"] == 5] = 4                         # a class with no training flow must not break fit
    model = XGBoostPrefixBaseline(6, n_estimators=25, early_stopping_rounds=5)
    assert model.ks == (1, 2, 4, 8, 16, 32, None)             # k = 64 is the full flow: trained once
    info = model.fit(tr["header"], tr["raw_bytes"], tr["length"], tr["label"],
                     val=(va["header"], va["raw_bytes"], va["length"], va["label"]))
    assert set(info) == {"1", "2", "4", "8", "16", "32", "full"} and info["full"]["val_macro_f1"] > 0.6
    p = model.predict_after_k(te["header"], te["raw_bytes"], te["length"], 4)
    assert p.shape == (150, 6) and np.allclose(p.sum(1), 1, atol=1e-4)
    np.testing.assert_array_equal(model.predict_after_k(te["header"], te["raw_bytes"], te["length"], 64),
                                  model.predict_after_k(te["header"], te["raw_bytes"], te["length"], None))

    out = model.outputs(te)
    length = te["length"].astype(np.int64)
    assert out.logits.shape == (150, L_MAX, 6) and out.p_halt.shape == (150, L_MAX)
    past = torch.arange(L_MAX)[None, :] >= out.length[:, None]
    assert (out.logits[past] == 0).all() and (out.p_halt[past] == 0).all()
    assert ((out.p_halt >= 0) & (out.p_halt <= 1)).all()
    probs = out.logits.exp().numpy()
    long = np.flatnonzero(length > 3)                         # running flows: decisions at k = 1, 2 held to t = 3
    p1, p2, pf = (model.predict_after_k(te["header"], te["raw_bytes"], te["length"], k) for k in (1, 2, None))
    np.testing.assert_allclose(probs[long, 0], p1[long], atol=1e-5)
    np.testing.assert_allclose(probs[long, 1], p2[long], atol=1e-5)
    np.testing.assert_allclose(probs[long, 2], p2[long], atol=1e-5)
    np.testing.assert_allclose(probs[np.arange(150), length - 1], pf, atol=1e-5)   # closed flows: the full booster
    res = evaluate(out, 6)
    assert res["full"]["macro_f1"] > 0.6 and "0.9" in res["halting"]

    model.save(tmp_path)
    again = XGBoostPrefixBaseline.load(tmp_path)
    np.testing.assert_allclose(again.predict_after_k(te["header"], te["raw_bytes"], te["length"], None), pf, atol=1e-6)
    assert again.n_trees() == model.n_trees() > 0


# ---- config composition and the runner ------------------------------------------------------------
@pytest.fixture(scope="module")
def tiny_dataset(tmp_path_factory):
    out = tmp_path_factory.mktemp("synthetic")
    write_dataset(out, n_flows=260, seed=0)
    return out


def test_compose_config_precedence_and_names(tmp_path):
    job = Job("cnn_lstm", "edge_iiotset", 3)
    cfg = compose_config(job, run_root=tmp_path, tuned_dir=None)
    assert cfg.seed == 3 and cfg.name == "edge_iiotset/cnn_lstm/seed3" and cfg.model.name == "cnn_lstm"
    assert cfg.data.dir == "data/processed/edge_iiotset" and cfg.data.label_key == "label"
    assert cfg.train.epochs == 20 and cfg.model.lstm_hidden == 128 and cfg.baseline.tuned_config is None
    write_tuned(tmp_path / "cnn_lstm.yaml", "cnn_lstm", {"model.lstm_hidden": 96, "train.lr": 0.001}, {"note": "test"})
    tuned = compose_config(job, run_root=tmp_path, tuned_dir=tmp_path, overrides={"train.lr": 0.5})
    assert tuned.model.lstm_hidden == 96 and tuned.train.lr == 0.5 and tuned.model.conv_layers == 2
    assert tuned.baseline.tuned_config.endswith("cnn_lstm.yaml")
    assert compose_config(Job(XGBOOST, "ton_iot", 0), tuned_dir=None).model.n_estimators == 400
    fixed = compose_config(Job("mamba_fixed_k", "cic_iot2023", 0), tuned_dir=None)
    assert fixed.model.name == "mamba_fixed_k" and fixed.model.fixed_first_k == 5
    assert nest({"a.b.c": 1, "a.d": 2}) == {"a": {"b": {"c": 1}, "d": 2}}


def test_job_grid_and_unknown_names():
    jobs = make_jobs(["snn", XGBOOST], ["edge_iiotset", "ton_iot"], [0, 1])
    assert len(jobs) == 8 and jobs[0] == Job("snn", "edge_iiotset", 0) and jobs[-1].dataset == "ton_iot"
    assert set(NEURAL) | {XGBOOST, "mamba_teacher"} <= set(known_models())
    with pytest.raises(KeyError, match="unknown model"):
        make_jobs(["resnet"], ["edge_iiotset"], [0])
    with pytest.raises(KeyError, match="unknown dataset"):
        make_jobs(["snn"], ["kdd99"], [0])


def test_dataset_status(tiny_dataset, tmp_path):
    ok, why = dataset_status(tiny_dataset, deep=True)
    assert ok and "6 classes" in why
    ok, why = dataset_status(tmp_path / "nothing")
    assert not ok and "not built yet" in why


@pytest.mark.parametrize("name", [*NEURAL, XGBOOST])
def test_check_model(name):
    if name == XGBOOST:
        pytest.importorskip("xgboost")
    r = check_model(Job(name, "edge_iiotset", 0), tuned_dir=None)
    assert r["ok"], r


def test_run_job_end_to_end_resume_and_tables(tiny_dataset, tmp_path):
    over = {"data.dir": str(tiny_dataset), "train.epochs": 1, "train.batch_size": 64, "device": "cpu"}
    kw = dict(run_root=tmp_path / "runs", tuned_dir=None, overrides=over)
    r = run_job(Job("cnn_lstm", "synthetic", 0), **kw)
    run_dir = tmp_path / "runs" / "synthetic" / "cnn_lstm" / "seed0"
    assert r["status"] == "done" and r["n_params"] > 0 and 0 <= r["test"]["macro_f1"] <= 1
    for f in ("config.yaml", "best.pt", "metrics.jsonl", "eval_val.json", "eval_test.json", "result.json"):
        assert (run_dir / f).exists(), f
    ev = json.loads((run_dir / "eval_test.json").read_text())
    assert ev["model"] == "cnn_lstm" and ev["dataset"] == "synthetic" and ev["seed"] == 0 and ev["split"] == "test"
    assert {"full", "per_class_f1", "auprc", "fixed_k", "halting", "length_buckets"} <= set(ev)
    assert r["val"]["macro_f1"] == pytest.approx(r["val_macro_f1"], abs=1e-6)   # harness == training loop

    assert run_job(Job("cnn_lstm", "synthetic", 0), **kw)["cached"]             # resume: nothing is retrained
    n_lines = len((run_dir / "metrics.jsonl").read_text().splitlines())
    assert "cached" not in run_job(Job("cnn_lstm", "synthetic", 0), force=True, **kw)
    assert len((run_dir / "metrics.jsonl").read_text().splitlines()) == n_lines  # a forced rerun starts clean

    run_job(Job("cnn_lstm", "synthetic", 1), **kw)
    rows = collect(tmp_path / "runs")
    assert [r["seed"] for r in rows] == [0, 1]
    md = render(rows, reference="cnn_lstm")
    assert "| cnn_lstm |" in md and "(2)" in md and "## Macro-F1 after k packets" in md and "k=64" in md
    assert summary_json(rows)["synthetic"]["cnn_lstm"]["macro_f1"]["n"] == 2
    md_path, js_path, n = write_results(tmp_path / "runs")
    assert n == 2 and md_path.exists() and js_path.exists()


def test_xgboost_job_end_to_end(tiny_dataset, tmp_path):
    pytest.importorskip("xgboost")
    over = {"data.dir": str(tiny_dataset), "model.n_estimators": 15, "device": "cpu"}
    r = run_job(Job(XGBOOST, "synthetic", 0), run_root=tmp_path, tuned_dir=None, overrides=over)
    run_dir = tmp_path / "synthetic" / XGBOOST / "seed0"
    assert r["status"] == "done" and r["n_trees"] > 0 and r["test"]["macro_f1"] > 0.5
    assert (run_dir / "xgb_full.ubj").exists() and (run_dir / "xgboost_meta.json").exists()
    assert json.loads((run_dir / "eval_test.json").read_text())["model"] == XGBOOST
    assert "trees" in render(collect(tmp_path))


def test_run_grid_skips_missing_data_and_records_failures(tiny_dataset, tmp_path):
    missing = {"data.dir": str(tmp_path / "not_built")}
    with pytest.raises(DatasetNotReady):
        run_job(Job("cnn_lstm", "synthetic", 0), run_root=tmp_path, tuned_dir=None, overrides=missing)
    res = run_grid([Job("cnn_lstm", "synthetic", 0)], run_root=tmp_path, tuned_dir=None, overrides=missing)
    assert res[0]["status"] == "skipped" and "not built yet" in res[0]["reason"]
    bad = {"data.dir": str(tiny_dataset), "model.no_such_option": 1, "device": "cpu"}
    res = run_grid([Job("cnn_lstm", "synthetic", 0)], run_root=tmp_path, tuned_dir=None, overrides=bad)
    assert res[0]["status"] == "failed" and "no_such_option" in res[0]["reason"]
    assert (tmp_path / "synthetic" / "cnn_lstm" / "seed0" / "error.txt").exists()
    assert not (tmp_path / "synthetic" / "cnn_lstm" / "seed0" / "result.json").exists()


def test_shared_label_job_trains_and_scores_the_shared_classes(tiny_dataset, tmp_path, monkeypatch):
    """RQ4 runs go through the same runner: shared labels (-1 flows left out), the configured input view,
    weighted metrics next to the plain ones, and a cross-dataset test on every other built dataset."""
    import spiky.baselines.experiment as experiment

    other = tmp_path / "other_shards"
    write_dataset(other, n_flows=300, seed=7)
    (tmp_path / "cross_target.yaml").write_text(f"data:\n  dir: {other.as_posix()}\n", encoding="utf-8")
    real = experiment.data_config_path
    monkeypatch.setattr(experiment, "data_config_path",
                        lambda ds: tmp_path / "cross_target.yaml" if ds == "cross_target" else real(ds))
    over = {"data.dir": str(tiny_dataset), "data.label_key": "shared_label", "device": "cpu", "train.epochs": 1,
            "train.batch_size": 64, "baseline.cross_datasets": ["cross_target", "not_a_dataset"]}
    r = run_job(Job("cnn_lstm", "synthetic", 0), run_root=tmp_path, tuned_dir=None, overrides=over,
                eval_splits=("test",))
    assert r["status"] == "done" and r["label_key"] == "shared_label" and r["shortcut_features"] == "relative"
    assert 0.0 <= r["test"]["macro_f1"] <= 1.0 and "weighted_macro_f1" in r["test"]
    assert set(r) >= {"cross_cross_target"} and "not_a_dataset" not in json.dumps(r)
    assert 0.0 <= r["cross_cross_target"]["macro_f1"] <= 1.0
    ev = json.loads((tmp_path / "synthetic" / "cnn_lstm" / "seed0" / "eval_test.json").read_text(encoding="utf-8"))
    assert set(ev["per_class_f1"]) == set(load_meta(tiny_dataset / "meta.json")["shared_classes"])


# ---- random search --------------------------------------------------------------------------------
def test_search_spaces_sample_reproducibly_and_build():
    cfg = load_search_config()
    assert cfg["trials"] == 20 and cfg["dataset"] == "cic_iot2023"            # plan Phase 2
    for name in (*NEURAL, XGBOOST):
        space = search_space(cfg, name)
        assert ("train.lr" in space) == (name != XGBOOST)
        assert trial_params(name, 0, space) == {}                              # trial 0 is the default config
        draws = [trial_params(name, t, space) for t in range(1, 21)]
        assert draws == [trial_params(name, t, space) for t in range(1, 21)]   # same trial, same draw
        assert len({json.dumps(d, sort_keys=True) for d in draws}) > 10
        assert all(set(d) == set(space) for d in draws)
        if name == XGBOOST:
            continue
        for d in draws:                                                        # every draw is a valid, similar-sized model
            model = build_model(name, 6, **{k.split(".", 1)[1]: v for k, v in d.items() if k.startswith("model.")})
            assert 50_000 <= _core_parameters(model) <= 260_000, (name, d, _core_parameters(model))
    with pytest.raises(KeyError, match="no search space"):
        search_space(cfg, "resnet")
    rng = np.random.default_rng(0)
    s = sample({"a": {"uniform": [1, 2]}, "b": {"log_uniform": [1e-4, 1e-2]}, "c": {"int": [3, 5]}}, rng)
    assert 1 <= s["a"] <= 2 and 1e-4 <= s["b"] <= 1e-2 and s["c"] in (3, 4, 5)


def test_search_end_to_end_writes_the_tuned_config(tiny_dataset, tmp_path, monkeypatch):
    cfg = load_search_config()
    cfg["spaces"]["cnn_lstm"] = {"model.lstm_hidden": {"choice": [24, 32]}, "model.conv_channels": {"choice": [16]}}
    cfg["common"] = {"train.lr": {"log_uniform": [1e-3, 3e-3]}}
    import spiky.baselines.search as search

    real = search.run_job
    monkeypatch.setattr(search, "run_job", lambda job, overrides, **kw: real(
        job, overrides={**overrides, "data.dir": str(tiny_dataset), "train.batch_size": 64, "device": "cpu"}, **kw))
    out = run_search("cnn_lstm", cfg, dataset="synthetic", trials=2, epochs=1, run_root=tmp_path / "search",
                     tuned_dir=tmp_path / "tuned")
    assert out["trials"] == 2 and out["best_trial"] in (0, 1) and len(out["rows"]) == 2
    assert out["best_val_macro_f1"] == max(r["val_macro_f1"] for r in out["rows"])
    assert (tmp_path / "search" / "synthetic" / "cnn_lstm" / "search.json").exists()
    assert not (tmp_path / "search" / "synthetic" / "cnn_lstm" / "trial00" / "eval_test.json").exists()  # val only
    tuned = yaml.safe_load((tmp_path / "tuned" / "cnn_lstm.yaml").read_text())
    assert tuned == nest(out["best_params"])
    final = compose_config(Job("cnn_lstm", "synthetic", 0), tuned_dir=tmp_path / "tuned")
    for key, value in out["best_params"].items():
        section, option = key.split(".", 1)
        assert final[section][option] == value
