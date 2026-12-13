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
