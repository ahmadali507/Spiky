"""Evaluation harness, halting metrics and statistics."""

from __future__ import annotations

import numpy as np
import torch

from spiky.data.contract import L_MAX
from spiky.eval.harness import Outputs, evaluate
from spiky.eval.stats import bootstrap_ci, paired_t_test, passes
from spiky.metrics.halting import alert_index, fixed_k_curve, halting_sweep


def _outputs(n=40, C=3, seed=0):
    g = torch.Generator().manual_seed(seed)
    length = torch.randint(1, L_MAX + 1, (n,), generator=g)
    label = torch.randint(0, C, (n,), generator=g)
    logits = torch.randn(n, L_MAX, C, generator=g) * 0.1
    logits[torch.arange(n), :, label] += 3.0            # always right
    p_halt = torch.linspace(0, 1, L_MAX)[None].repeat(n, 1)  # crosses tau at a fixed packet
    return Outputs(logits=logits, p_halt=p_halt, length=length, flow_len=length + 2, label=label, shared_label=label)


def test_alert_index_and_sweep():
    o = _outputs()
    idx = alert_index(o.p_halt, o.length, 0.5)
    expect = torch.minimum(torch.full_like(o.length, 32), o.length - 1)  # linspace(0,1,64) > 0.5 first at 32
    assert torch.equal(idx, expect)
    sw = halting_sweep(o.logits, o.p_halt, o.length, o.label, 3, taus=(0.5, 0.99))
    assert sw["0.5"]["macro_f1"] == 1.0 and sw["0.5"]["mean_packets_to_alert"] <= sw["0.99"]["mean_packets_to_alert"]
    fk = fixed_k_curve(o.logits, o.length, o.label, 3, ks=(1, 8))
    assert fk["1"]["mean_packets_to_alert"] == 1.0 and fk["8"]["macro_f1"] == 1.0


def test_evaluate_structure():
    res = evaluate(_outputs(), 3, ["a", "b", "c"])
    assert res["full"]["macro_f1"] == 1.0 and set(res["per_class_f1"]) == {"a", "b", "c"}
    assert "0.9" in res["halting"] and "8" in res["fixed_k"] and "1-1" in res["length_buckets"]["1"]


def test_stats():
    a, b = [0.90, 0.91, 0.92, 0.90, 0.93], [0.85, 0.86, 0.88, 0.84, 0.87]
    r = paired_t_test(a, b)
    assert r["mean_diff"] > 0 and r["p"] < 0.01 and passes(a, b, +1) and not passes(b, a, +1)
    vals = np.array([1.0] * 50 + [0.0] * 50)
    lo, hi = bootstrap_ci(lambda idx: vals[idx].mean(), n=100, n_boot=200)
    assert lo < 0.5 < hi


