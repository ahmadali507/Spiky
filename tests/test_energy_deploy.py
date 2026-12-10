"""Energy counter on the teacher (all MACs), the energy constants, state flattening and the ONNX audit."""

from __future__ import annotations

import pytest
import torch

from spiky.baselines.registry import build_model
from spiky.data.contract import Packet
from spiky.deploy.export_onnx import flatten_state, unflatten_state
from spiky.energy.constants import CONVENTIONS, energy_pj, memory_estimate_pj
from spiky.energy.counter import OpCounter, _is_spike_tensor


def test_constants_match_the_plan():
    assert CONVENTIONS["fp32"].e_mac_pj == 4.6 and CONVENTIONS["fp32"].e_ac_pj == 0.9
    assert abs(CONVENTIONS["int8"].e_mac_pj - 0.3) < 1e-9 and CONVENTIONS["int8"].e_ac_pj == 0.1
    assert energy_pj(10, 100, "int8") == pytest.approx(3 + 10)
    assert memory_estimate_pj(130_000, 18_000, n_packets=1) > 0


def test_counter_on_teacher_counts_macs_per_sample(small_batch):
    num_classes = int(small_batch.label.max()) + 1
    model = build_model("mamba_teacher", num_classes, d_model=32, n_layers=1).eval()
    with torch.no_grad(), OpCounter(model) as c:
        model(small_batch)
    p = c.per_sample()
    assert p["macs"].shape == (small_batch.batch_size,) and (p["macs"] > 0).all()
    assert c.summary()["energy_int8_pj_mean"] < c.summary()["energy_fp32_pj_mean"]
    assert _is_spike_tensor(torch.tensor([0.0, 1.0, -1.0])) and not _is_spike_tensor(torch.tensor([0.5]))


def test_state_flattening_roundtrip():
    s = {"b": [torch.ones(2), (torch.zeros(1), torch.full((3,), 2.0))], "a": torch.arange(4.0)}
    flat, spec = flatten_state(s)
    assert len(flat) == 4
    r = unflatten_state(flat, spec)
    assert torch.equal(r["a"], s["a"]) and isinstance(r["b"][1], tuple) and torch.equal(r["b"][1][1], s["b"][1][1])


@pytest.mark.skipif(pytest.importorskip("onnx", reason="onnx not installed") is None, reason="onnx")
def test_export_and_audit_teacher_is_the_negative_control(tmp_path, small_batch):
    from spiky.deploy.audit import audit_onnx
    from spiky.deploy.export_onnx import export_step

    num_classes = int(small_batch.label.max()) + 1
    model = build_model("mamba_teacher", num_classes, d_model=32, n_layers=1).eval()
    example = Packet(header=small_batch.header[:1, 0], raw_bytes=small_batch.raw_bytes[:1, 0], t=torch.zeros(1).long())
    path = export_step(model, tmp_path / "step.onnx", example)
    report = audit_onnx(path)
    assert report["n_nodes"] > 0 and not report["passed"]  # FP32 teacher has Exp / Softplus / Mul
