"""Tests that need the trained checkpoint and the built scenarios; skipped when they are not on disk.

The important one: the gateway, fed packet by packet, gives the same predictions as the training
pipeline's offline path (flow builder -> features -> normalisation -> shortcut view -> one forward pass).
"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from simulation.paths import CHECKPOINT, NORMALIZATION, SCENARIO_DIR

SCENARIO = SCENARIO_DIR / "E_SQL_injection.json.gz"
pytestmark = pytest.mark.skipif(not (CHECKPOINT.exists() and NORMALIZATION.exists() and SCENARIO.exists()),
                                reason="needs the Stage 2 checkpoint and `python -m simulation.scenarios.build`")


@pytest.fixture(scope="module")
def student():
    from simulation.gateway import load_student

    return load_student()


@pytest.fixture(scope="module")
def packets():
    from simulation.scenario import load

    return load(SCENARIO).packets[:1500]


def test_gateway_matches_the_offline_pipeline(student, packets):
    from simulation.gateway import Gateway
    from spiky.data.contract import Batch
    from spiky.data.dataset import shortcut_view
    from spiky.data.flows.builder import build_flows
    from spiky.data.flows.features import flow_arrays
    from spiky.data.normalize import apply_normalizer

    model, stats, names, shortcut = student
    gw = Gateway(model, stats, names, shortcut=shortcut, ips=False, meter_every=0)
    by_uid: dict[int, list] = {}                  # gateway flow -> (prediction, confidence, halting) per packet
    first_of: dict[tuple, int] = {}               # a flow's first packet -> gateway flow
    for sp in packets:
        v = gw.process(sp.rec)
        if v.t == 0:
            first_of[(sp.rec.ts, sp.rec.src, sp.rec.sport)] = v.flow
        if v.t >= 0:
            by_uid.setdefault(v.flow, []).append((v.pred, v.conf, v.p_halt))

    flows = build_flows([sp.rec for sp in packets], "t")
    assert len(flows) > 100
    checked = 0
    worst = 0.0
    for fl in flows:
        first = fl.packets[0]
        uid = first_of.get((first.ts, first.src, first.sport))
        if uid is None:
            continue
        got = by_uid[uid]
        a = flow_arrays(fl)
        length = np.array([a["length"]])
        header = apply_normalizer(a["header"][None], stats).astype(np.float16)
        header = shortcut_view(header, length, shortcut).astype(np.float32)
        batch = Batch(header=torch.from_numpy(header), raw_bytes=torch.from_numpy(a["raw_bytes"][None]),
                      length=torch.from_numpy(length), flow_len=torch.tensor([a["flow_len"]]),
                      label=torch.zeros(1, dtype=torch.long), shared_label=torch.zeros(1, dtype=torch.long))
        with torch.no_grad():
            out = model(batch)
        prob = torch.softmax(out.logits[0], -1)
        if len(got) < a["length"]:                 # the gateway stops reading a flow once it has alerted
            pred, _conf, p_halt = got[-1]
            assert p_halt > gw.tau and pred != 0
        else:
            assert len(got) == a["length"]
        for t, (pred, conf, p_halt) in enumerate(got):
            assert pred == int(prob[t].argmax())
            worst = max(worst, abs(conf - float(prob[t].max())), abs(p_halt - float(out.p_halt[0, t])))
        checked += 1
    assert checked > 100 and worst < 1e-4, (checked, worst)


def test_alert_only_run_scores_flows(student, packets):
    from simulation.gateway import Gateway
    from simulation.replay import Pipeline, replay
    from simulation.scenario import load

    model, stats, names, shortcut = student
    sc = load(SCENARIO)
    sc.packets = sc.packets[:1500]
    r = replay(sc, Pipeline("spiky", ips=False, gateway=Gateway(model, stats, names, shortcut=shortcut, ips=False)))
    attack = [f for f in r.flows.values() if f["label"] != 0 and f["n"] >= 5]
    benign = [f for f in r.flows.values() if f["label"] == 0]
    assert attack and sum(f["spiky_at"] is not None for f in attack) / len(attack) > 0.8
    assert sum(f["spiky_at"] is not None for f in benign) == 0
    assert not r.dropped.any() and r.metered.any() and r.energy_nj[r.metered].mean() > 0
