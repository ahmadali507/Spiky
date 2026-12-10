"""Every registered model gets the model-contract suite for free; unimplemented ones are skipped by name.

When Person A finishes a baseline, flipping `implemented=True` on its @register line turns these on.
"""

from __future__ import annotations

import pytest
import torch

from spiky.baselines.registry import all_models, build_model
from spiky.data.contract import L_MAX

ENTRIES = all_models()


@pytest.mark.parametrize("name", sorted(ENTRIES))
def test_registry_entry(name):
    e = ENTRIES[name]
    assert e.owner in ("A", "B") and e.purpose


@pytest.mark.parametrize("name", sorted(ENTRIES))
def test_model_contract(name, small_batch):
    e = ENTRIES[name]
    if not e.implemented:
        pytest.skip(f"{name}: not implemented yet (owner: Person {e.owner})")
    num_classes = int(small_batch.label.max()) + 1
    model = build_model(name, num_classes).eval()
    B, L = small_batch.batch_size, small_batch.seq_len
    out = model(small_batch)
    assert out.logits.shape == (B, L, num_classes) and out.p_halt.shape == (B, L)
    assert torch.isfinite(out.logits).all() and (out.p_halt >= 0).all() and (out.p_halt <= 1).all()
    # streaming path agrees with the whole-sequence path
    by_steps = model.forward_by_steps(small_batch)
    mask = small_batch.mask()
    diff = (out.logits - by_steps.logits).abs()[mask].max().item()
    assert diff < 1e-4, f"{name}: forward vs step differ by {diff}"
    # gradients flow to every trainable parameter from the per-packet loss
    model.train()
    out = model(small_batch)
    loss = out.logits[mask].sum() + out.p_halt[mask].sum()
    loss.backward()
    dead = [n for n, p in model.named_parameters() if p.requires_grad and p.grad is None]
    assert not dead, f"{name}: no gradient for {dead[:5]}"
    assert L <= L_MAX


def test_unimplemented_models_raise_clearly():
    for name, e in ENTRIES.items():
        if not e.implemented:
            with pytest.raises(NotImplementedError, match=name):
                build_model(name, 6)


def test_xgboost_prefix_statistics():
    import numpy as np

    from spiky.baselines.xgboost_prefix import feature_names, prefix_statistics
    from spiky.data.synthetic import generate_flows, stack_flows

    d = stack_flows(generate_flows(20, seed=0))
    X = prefix_statistics(d["header"], d["raw_bytes"], d["length"], k=4)
    assert X.shape == (20, len(feature_names())) and np.isfinite(X).all()
    assert (X[:, 5 * 19] <= 4).all()  # k column
    X_full = prefix_statistics(d["header"], d["raw_bytes"], d["length"], k=None)
    assert (X_full[:, 5 * 19] == d["length"]).all()
