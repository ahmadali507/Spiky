"""RQ2 early-detection metrics (spiky/eval/early_detection.py, ADR 0012).

Pins, on hand-built per-packet outputs: the alarm / alert definitions (packets to alert, fraction of length,
early, correct class, never alerting, padding, strict tau), the benign false-alarm rates, the decide-once
policy against the harness, tau selected on validation and read on test, and the bootstrap (stratum sizes
kept, deterministic under the seed, CIs around the point estimate). Then the script end to end on a tiny
synthetic dataset with an untrained checkpoint.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
import torch

from spiky.data.contract import L_MAX
from spiky.eval import early_detection as ed
from spiky.eval.harness import Outputs
from spiky.metrics.halting import halting_sweep

ROOT = Path(__file__).resolve().parents[1]
NAMES = ["Normal", "A", "B"]
BENIGN = 0
TAU = 0.875


def _hand_built() -> ed.PacketOutputs:
    """Five flows over 8 packet slots (class 0 = benign). Probabilities are exact in float32, so p == tau
    is a real tie; the main threshold is TAU."""
    L = 8
    pred = np.zeros((5, L), dtype=np.int16)
    p = np.zeros((5, L), dtype=np.float32)
    # flow 0: attack A, 6 packets. Benign halt at packet 1, first attack alarm at packet 3.
    pred[0, :6] = [0, 0, 1, 1, 1, 1]
    p[0, :6] = [0.9375, 0.25, 0.9375, 0.9375, 0.9375, 0.9375]
    # flow 1: Normal, 5 packets, one attack alarm (class B) at packet 2.
    pred[1, :5] = [0, 2, 0, 0, 0]
    p[1, :5] = [0.125, 0.9375, 0.9375, 0.9375, 0.9375]
    # flow 2: attack B, 4 packets, never confident; padding past the flow would alarm if it were read.
    pred[2, :4] = 2
    p[2, :4] = 0.5
    pred[2, 4:] = 2
    p[2, 4:] = 1.0
    # flow 3: attack A, 3 packets: p_halt exactly tau at packet 1 (no halt), alarm with the wrong class at the
    # last packet.
    pred[3, :3] = [1, 1, 2]
    p[3, :3] = [TAU, 0.25, 0.9375]
    # flow 4: Normal, 4 packets, confidently benign.
    p[4, :4] = 0.96875
    return ed.PacketOutputs(pred, p, np.array([6, 5, 4, 3, 4]), np.array([1, 0, 2, 1, 0]), None)


def test_alert_definitions_on_hand_built_flows():
    po = _hand_built()
    fa = ed.flow_alerts(po, TAU, BENIGN)
    assert fa.alert_t.tolist() == [2, 1, -1, 2, -1]
    assert fa.alert_cls.tolist() == [1, 2, -1, 2, -1]
    assert fa.halt_t.tolist() == [0, 1, -1, 2, 0]
    assert fa.decide_t.tolist() == [0, 1, 3, 2, 0]          # never halts -> decided at the last packet
    assert fa.decide_cls.tolist() == [0, 2, 2, 2, 0]
    assert fa.end_cls.tolist() == [1, 0, 2, 2, 0]
    assert fa.alarm_packets.tolist() == [4, 1, 0, 1, 0]     # padding never counts
    f = ed.flow_features(po, fa, BENIGN)
    # flow 0: alerted at packet 3 of 6 -> packets to alert 3, fraction 0.5, early, right class
    assert f["pta"][0] == 3 and f["pta_frac"][0] == 0.5 and f["early"][0] == 1 and f["correct_class"][0] == 1
    # flow 3: alarm at its last packet with the wrong attack class: detected, not early, not correct
    assert f["detected"][3] == 1 and f["early"][3] == 0 and f["correct_class"][3] == 0 and f["pta_frac"][3] == 1.0
    # flow 2 never alerts
    assert f["detected"][2] == 0 and f["pta"][2] == 0 and f["pta_onehot"][2].sum() == 0


def test_group_statistics_and_false_alarms():
    po = _hand_built()
    feats = ed.flow_features(po, ed.flow_alerts(po, TAU, BENIGN), BENIGN)
    a, _ = ed.group_eval(ed.attack_stats, feats, np.array([0, 3]), None)          # class A
    assert a["n"] == 2 and a["detected"] == 1.0 and a["correct_class"] == 0.5 and a["early"] == 0.5
    assert a["pta_mean"] == 3.0 and a["pta_median"] == 3 and a["pta_frac_mean"] == pytest.approx(0.75)
    assert a["end_detected"] == 1.0 and a["end_correct"] == 0.5
    assert a["decide_detected"] == 0.5 and a["decide_correct"] == 0.0              # flow 0 decided benign at packet 1
    b, _ = ed.group_eval(ed.benign_stats, feats, np.array([1, 4]), None)
    assert b["false_alarm_flow"] == 0.5                       # one Normal flow alarms once -> one false alarm
    assert b["false_alarm_packet"] == pytest.approx(1 / 9)    # 1 alarmed packet of 5 + 4
    assert b["decide_false_alarm"] == 0.5 and b["end_false_alarm"] == 0.0
    res = ed.evaluate_tau(po, TAU, BENIGN, NAMES, early_min_len=5)
    assert res["per_class"]["A"]["long"]["n"] == 1 and res["per_class"]["B"]["long"]["n"] == 0
    a_ex = res["per_class"]["A"]["all"]["detected_exact"]                 # 2 of 2 detected: not a [1, 1] interval
    assert a_ex["value"] == 1.0 and a_ex["hi"] == 1.0 and a_ex["lo"] == pytest.approx(0.158, abs=1e-3)
    assert res["benign"]["false_alarm_flow"]["value"] == 0.5 and res["benign"]["false_alarm_flows"] == 1
    ex = res["benign"]["false_alarm_flow_exact"]
    assert ex["lo"] == pytest.approx(0.0126, abs=1e-3) and ex["hi"] == pytest.approx(0.9874, abs=1e-3)
    assert ed.clopper_pearson(0, 50000)[0] == 0.0 and ed.clopper_pearson(0, 50000)[1] == pytest.approx(7.38e-5, rel=1e-2)
    assert res["macro"]["detected"]["value"] == pytest.approx(0.5)    # A: 1.0, B: 0.0
    assert res["buckets"]["5-8"]["attack"]["n"] == 1 and res["buckets"]["5-8"]["benign"]["n"] == 1


def test_weighted_false_alarm_rate():
    po = _hand_built()
    po.weight = np.array([1.0, 3.0, 1.0, 1.0, 1.0])
    b, _ = ed.group_eval(ed.benign_stats, ed.flow_features(po, ed.flow_alerts(po, TAU, BENIGN), BENIGN),
                         np.array([1, 4]), None)
    assert b["false_alarm_flow_weighted"] == pytest.approx(0.75) and b["false_alarm_flow"] == 0.5


@pytest.mark.parametrize("tau, expect", [(0.9375, [-1, -1, -1, -1, -1]),   # p == tau never alerts
                                         (TAU, [2, 1, -1, 2, -1]),
                                         (0.4, [2, 1, 0, 0, -1]),
                                         (0.0, [2, 1, 0, 0, -1]),
                                         (1.0, [-1, -1, -1, -1, -1])])
def test_tau_edges(tau, expect):
    assert ed.flow_alerts(_hand_built(), tau, BENIGN).alert_t.tolist() == expect


def test_detection_and_false_alarms_never_rise_with_tau():
    rng = np.random.default_rng(1)
    N = 400
    length = rng.integers(1, L_MAX + 1, N)
    po = ed.PacketOutputs(rng.integers(0, 3, (N, L_MAX)), rng.random((N, L_MAX)), length, rng.integers(0, 3, N), None)
    prev = None
    for t in ed.TAUS:
        r = ed.evaluate_tau(po, t, BENIGN, NAMES)
        cur = (r["benign"]["false_alarm_flow"]["value"], r["pooled"]["detected"]["value"])
        if prev:
            assert cur[0] <= prev[0] and cur[1] <= prev[1]
        prev = cur


def test_hist_quantile_is_numpy_inverted_cdf():
    rng = np.random.default_rng(0)
    for _ in range(20):
        v = rng.integers(1, 12, rng.integers(1, 40))
        hist = np.bincount(v - 1, minlength=L_MAX)[None].astype(float)
        for q in (0.5, 0.9):
            assert ed.hist_quantile(hist, q)[0] == np.quantile(v, q, method="inverted_cdf")
    assert np.isnan(ed.hist_quantile(np.zeros((1, 5)), 0.5)[0])


def test_decide_once_matches_the_harness_halting_sweep():
    g = torch.Generator().manual_seed(0)
    n, C = 300, 3
    length = torch.randint(1, L_MAX + 1, (n,), generator=g)
    logits = torch.randn(n, L_MAX, C, generator=g)
    p_halt = torch.rand(n, L_MAX, generator=g)
    label = torch.randint(0, C, (n,), generator=g)
    o = Outputs(logits, p_halt, length, length, label, label)
    po = ed.PacketOutputs.from_outputs(o)
    sw = halting_sweep(logits, p_halt, length, label, C, taus=(0.5, 0.9))
    for t in (0.5, 0.9):
        fa = ed.flow_alerts(po, t, BENIGN)
        r = ed.evaluate_tau(po, t, BENIGN, NAMES)
        assert r["decide_macro_f1"] == pytest.approx(sw[f"{t:g}"]["macro_f1"])
        assert (fa.decide_t + 1).mean() == pytest.approx(sw[f"{t:g}"]["mean_packets_to_alert"])
        assert ((fa.decide_t + 1) < po.length).mean() == pytest.approx(sw[f"{t:g}"]["frac_alerted_before_end"])


def _flows(n_benign, benign_alarm, n_attack, attack_p, length=4):
    """n_benign Normal flows of which `benign_alarm` carry an attack alarm with p_halt 0.7 at packet 1;
    n_attack class-A flows predicted A from packet 1 with p_halt attack_p."""
    N = n_benign + n_attack
    pred = np.zeros((N, length), dtype=np.int16)
    p = np.full((N, length), 0.99, dtype=np.float32)
    pred[:benign_alarm, 0] = 1
    p[:benign_alarm, 0] = 0.7
    pred[n_benign:] = 1
    p[n_benign:] = attack_p
    label = np.r_[np.zeros(n_benign), np.ones(n_attack)].astype(int)
    return ed.PacketOutputs(pred, p, np.full(N, length), label, None)


def test_operating_point_is_chosen_on_validation_and_read_on_test():
    val = _flows(10, 5, 4, 0.95)     # FAR 50% for tau < 0.7, 0% from 0.7 on
    test = _flows(10, 0, 4, 0.65)    # test alone would favour tau 0.5 (no false alarm, every attack caught)
    taus = (0.5, 0.6, 0.7, 0.8, 0.9)
    res = ed.run_early_detection({"val": val, "test": test}, BENIGN, NAMES[:2], taus, budgets=(0.01, 0.2),
                                 headline_budget=0.01, n_boot=50)
    op = res["operating_points"]["far0.01"]
    assert op["tau"] == 0.7 and op["selection"]["budget_met"] and op["selection"]["val_false_alarm_flow"] == 0.0
    assert op["test"]["tau"] == 0.7
    assert op["test"]["pooled"]["detected"]["value"] == 0.0           # read at the val tau, whatever test says
    assert res["sweep"]["test"]["0.5"]["pooled"]["detected"]["value"] == 1.0
    direct = ed.evaluate_tau(test, 0.7, BENIGN, NAMES[:2])
    for k in ("benign", "pooled"):
        for stat, d in op["test"][k].items():
            if isinstance(d, dict) and not np.isnan(d["value"]):
                assert d["value"] == direct[k][stat]["value"], (k, stat)
    # a budget nobody meets: the lowest-FAR tau, flagged
    sel = ed.select_tau({"0.5": {"benign": {"false_alarm_flow": {"value": 0.3}}},
                         "0.9": {"benign": {"false_alarm_flow": {"value": 0.1}}},
                         "0.99": {"benign": {"false_alarm_flow": {"value": 0.1}}}}, 0.05)
    assert sel == {"rule": "val_far<=0.05", "tau": 0.99, "val_false_alarm_flow": 0.1, "budget_met": False}
    with pytest.raises(ValueError, match="validation"):
        ed.run_early_detection({"test": test}, BENIGN, NAMES[:2], taus)


def _two_step(n_benign, n_attack, p_wrong, p_right):
    """Attack flows (class A) say B at packet 1 with p_halt p_wrong, then A with p_right; benign flows are clean."""
    N = n_benign + n_attack
    pred = np.zeros((N, 3), dtype=np.int16)
    p = np.full((N, 3), 0.96875, dtype=np.float32)
    pred[n_benign:] = [2, 1, 1]
    p[n_benign:] = [p_wrong, p_right, p_right]
    label = np.r_[np.zeros(n_benign), np.ones(n_attack)].astype(int)
    return ed.PacketOutputs(pred, p, np.full(N, 3), label, None)


def test_class_rule_maximises_validation_correct_class_under_the_budget():
    taus = (0.5, 0.625, 0.75, 0.875)
    val = _two_step(8, 6, 0.5625, 0.8125)     # right class first alerted for 0.5625 <= tau < 0.8125
    test = _two_step(8, 6, 0.6875, 0.9375)    # on test alone the best tau would be 0.75
    res = ed.run_early_detection({"val": val, "test": test}, BENIGN, NAMES, taus, budgets=(0.01,),
                                 headline_budget=0.01, n_boot=20)
    assert res["selection"]["far0.01"]["tau"] == 0.5                       # binary: smallest admissible tau
    cls = res["selection"]["far0.01_class"]
    assert cls["tau"] == 0.625 and cls["val_macro_correct_class"] == 1.0  # tie 0.625 / 0.75 -> the smaller
    op = res["operating_points"][res["headline_rule"]]
    assert op["tau"] == 0.625 and op["test"]["per_class"]["A"]["all"]["correct_class"]["value"] == 0.0
    assert res["sweep"]["test"]["0.75"]["per_class"]["A"]["all"]["correct_class"]["value"] == 1.0


def test_bootstrap_keeps_strata_is_seeded_and_brackets_the_estimate():
    rng = np.random.default_rng(3)
    N = 600
    label = rng.integers(0, 3, N)
    length = rng.integers(1, 30, N)
    strata = ed.strata_of(label, length)
    M = ed.bootstrap_multiplicities(strata, n_boot=250, seed=7)
    assert M.shape == (250, N)
    for s in np.unique(strata):
        assert (M[:, strata == s].sum(1) == (strata == s).sum()).all()
    assert np.array_equal(M, ed.bootstrap_multiplicities(strata, n_boot=250, seed=7))
    assert not np.array_equal(M, ed.bootstrap_multiplicities(strata, n_boot=250, seed=8))
    pred = rng.integers(0, 3, (N, 32))
    po = ed.PacketOutputs(pred, rng.random((N, 32)), length, label, None)
    r1 = ed.evaluate_tau(po, 0.8, BENIGN, NAMES, M)
    r2 = ed.evaluate_tau(po, 0.8, BENIGN, NAMES, ed.bootstrap_multiplicities(strata, n_boot=250, seed=7))
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
    for d in (r1["benign"]["false_alarm_flow"], r1["benign"]["false_alarm_packet"], r1["pooled"]["detected"],
              r1["pooled"]["pta_mean"], r1["macro"]["detected"], r1["per_class"]["A"]["all"]["early"]):
        assert d["lo"] <= d["value"] <= d["hi"] and d["lo"] < d["hi"]


def test_paired_difference_of_a_model_with_itself_is_zero_and_with_another_brackets_the_gap():
    rng = np.random.default_rng(5)
    N = 500
    label, length = rng.integers(0, 3, N), rng.integers(1, 20, N)
    a = ed.PacketOutputs(rng.integers(0, 3, (N, 20)), rng.random((N, 20)), length, label, None)
    b = ed.PacketOutputs(rng.integers(0, 3, (N, 20)), rng.random((N, 20)), length, label, None)
    M = ed.bootstrap_multiplicities(ed.strata_of(label, length), n_boot=200, seed=0)
    ra, rb = (ed.macro_replicates(x, 0.5, BENIGN, NAMES, M) for x in (a, b))
    same = ed.paired_difference(ra, ra)
    assert all(d["value"] == 0 and d["lo"] == 0 and d["hi"] == 0 for d in same.values())
    diff = ed.paired_difference(ra, rb)
    for k, d in diff.items():
        assert d["lo"] <= d["value"] <= d["hi"], k
        assert d["value"] == pytest.approx(ra[k][0] - rb[k][0])


def _load_script():
    spec = importlib.util.spec_from_file_location("early_detection_script", ROOT / "scripts" / "eval" /
                                                  "early_detection.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_end_to_end_on_a_synthetic_checkpoint(tmp_path):
    from spiky.baselines.registry import build_model
    from spiky.data.synthetic import CLASSES, write_dataset

    data = tmp_path / "data"
    write_dataset(data, n_flows=200, seed=0)
    torch.manual_seed(0)
    mcfg = {"name": "mamba_teacher", "d_model": 16, "n_layers": 1, "d_state": 4}
    model = build_model("mamba_teacher", len(CLASSES), **{k: v for k, v in mcfg.items() if k != "name"})
    run = tmp_path / "runs" / "synthetic" / "mamba_teacher" / "seed0"
    run.mkdir(parents=True)
    cfg = {"model": mcfg, "data": {"dir": str(data), "name": "synthetic_v1", "shortcut_features": "relative",
                                   "label_key": "label"}, "seed": 0}
    torch.save({"model": model.state_dict(), "config": cfg, "num_classes": len(CLASSES), "epoch": 0}, run / "best.pt")
    run2 = tmp_path / "other" / "best.pt"
    run2.parent.mkdir()
    torch.manual_seed(1)
    model2 = build_model("mamba_teacher", len(CLASSES), **{k: v for k, v in mcfg.items() if k != "name"})
    torch.save({"model": model2.state_dict(), "config": cfg, "num_classes": len(CLASSES), "epoch": 0}, run2)
    script = _load_script()
    out, report = tmp_path / "out", tmp_path / "docs" / "report.md"
    argv = ["--run-root", str(tmp_path / "runs"), "--models", "mamba_teacher", "--dataset", "synthetic",
            "--device", "cpu", "--n-boot", "30", "--out", str(out), "--report", str(report), "--no-figure",
            f"other={run2}"]
    res = script.main(argv)
    entry = res["runs"]["mamba_teacher"]
    early = entry["early"]
    assert set(early["sweep"]) == {"val", "test"} and early["benign"] == CLASSES.index("benign")
    op = early["operating_points"][early["headline_rule"]]
    assert early["headline_rule"] == "far0.01_class" and op["tau"] == early["selection"]["far0.01_class"]["tau"]
    assert not np.isnan(op["test"]["benign"]["false_alarm_flow"]["lo"])     # CIs on test
    assert np.isnan(op["val"]["benign"]["false_alarm_flow"]["lo"])          # none on val
    assert entry["reproduction"]["test"]["stored"] is None
    for f in ("early_detection.json", "early_detection.md", "mamba_teacher/outputs_val.npz",
              "mamba_teacher/outputs_test.npz", "mamba_teacher/early_detection.json"):
        assert (out / f).exists(), f
    md = report.read_text(encoding="utf-8")
    assert md.startswith("# RQ2 early detection") and "## Paired differences: other minus each model" in md
    assert set(res["paired"]["diffs"]) == {"mamba_teacher"} and res["paired"]["reference"] == "other"
    again = script.main(argv + ["--reuse-outputs"])                            # cached outputs, same numbers
    assert json.dumps(again["runs"]["mamba_teacher"]["early"], sort_keys=True) == json.dumps(early, sort_keys=True)
