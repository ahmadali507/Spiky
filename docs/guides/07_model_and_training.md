# 07 · Model and training (plan Section 3, Phases 2–3, 5; owner B)

## Built

| Piece | File | Tests |
|---|---|---|
| Model contract: `forward(batch)`, `init_state`, `step(packet, state)`, `forward_by_steps`, spike hooks | `spiky/models/base.py` | `test_model_registry.py` (every registered model) |
| FP32 Mamba teacher, `forward == step`, fixed first-k control | `spiky/models/mamba/teacher.py` | `test_teacher.py` |
| Hybrid spike encoder (563 ternary channels) | `spiky/models/spiking/encoder.py` | `test_encoder.py` |
| Shift-leak scan with straight-through `k_t`, integer variant | `spiky/models/spiking/shift_leak.py` | `test_shift_leak.py` |
| Soft-reset LIF, ATan surrogate, threshold gate | `spiky/models/spiking/neurons.py`, `block.py` | `test_encoder.py`, `test_spiking_block.py` |
| **Spiking Mamba block v0 (float)** and the **non-selective control** through the same code path | `spiky/models/spiking/block.py`, `model.py` | `test_spiking_block.py` |
| Halting head, "correct and stays correct" target, losses | `spiky/models/heads.py`, `spiky/train/` | `test_teacher.py` |
| Shared training loop: any registered model, spike-rate logging, Stage 1 gate check | `spiky/train/train_teacher.py` | smoke runs |
| GPU readiness check | `scripts/check_gpu.py` | run it |

Registry names: `mamba_teacher`, `mamba_fixed_k`, `spiking_mamba`, `spiking_ssm_nonselective`.

## The block in one screen

`spiky/models/spiking/block.py`, per packet: residual stream → BN → `lif_in` → `in_proj`
(spikes in) → `lif_x` → depthwise conv on a ring buffer (spikes in) → `lif_conv` → `c_t` →
`x_proj(c_t)` gives `dt, B, C` (dt through a straight-through clamp) → `k_t` →
shift-leak update of `u` → `y = <C, u> + D c` → BN → `lif_out` → AND gate from the `z` branch →
`out_proj` (spikes in) → added to the residual stream. `forward` runs the same `_core_step`
that `step` calls, so the two paths agree by construction. ADR 0005 records the choices.

Flags (all in `configs/model/spiking_mamba.yaml`): `selective` (false = RQ1 control),
`beta_form` (`naive` = the broken `u >> k`), `reset_on` (`state` = reset the SSM state),
`spike_before_conv`, `use_bytes`, `level_every_packet`, `mask_shortcut_features` (kept `false`: how TTL and
window are seen is the data view `data.shortcut_features`, the same for every model, ADR 0008).

## Training

```bash
python scripts/check_gpu.py                                        # must end with "GPU ready"
python -m spiky.train.train_teacher configs/train/teacher_synthetic.yaml
python -m spiky.train.train_teacher configs/train/student_synthetic.yaml
python -m spiky.train.train_teacher configs/train/student_synthetic.yaml \
    model.name=spiking_ssm_nonselective model.selective=false name=nonselective_synthetic
```

`configs/default.yaml` sets `device: cuda`; the loop warns and falls back to CPU only if CUDA
is missing. For a spiking model the loop logs `val/spike_rate` and `val/spike_rate/<module>`
every epoch and prints the Stage 1 gate (`train.spike_rate_bounds`, plan: 2–50 percent per
layer) at the end.

**Real data needs no code change.** The model reads only the data contract (`header`,
`raw_bytes`, `length`), the number of classes comes from the shards, the encoder assumes the
continuous columns are z-scored (which `spiky/data/normalize.py` guarantees). Switch datasets
with the data block only:

```bash
python -m spiky.train.train_teacher configs/train/student_synthetic.yaml \
    data.dir=data/processed/edge_iiotset name=student_edge
```

## First numbers (synthetic probe set, 30 epochs, seed 0, 11 Dec 2026)

Not a result, a check that the v0 block learns through surrogate gradients and that the gate
tooling works. Test split, best-validation checkpoint:

| Model | acc | macro-F1 | F1@1 | F1@8 | spike rate | Stage 1 gate |
|---|---|---|---|---|---|---|
| `mamba_teacher` (FP32) | 1.000 | 1.000 | 0.648 | 1.000 | – | – |
| `spiking_mamba` v0 | 0.667 | 0.693 | 0.269 | 0.533 | 0.151 | rates PASS; F1 gap 31 points: FAIL |
| `spiking_ssm_nonselective` v0 | 0.733 | 0.751 | 0.397 | 0.660 | 0.159 | rates PASS |

Reading: every layer spikes in range, both variants learn (per-class F1 0.5–0.9), but v0 is far
from the teacher and the selective variant is not ahead of the control on 700 flows. Validation
macro-F1 swings 0.54–0.73 between epochs. Untuned (thresholds, `lif_beta`, lr, BN momentum,
30 epochs); the plan's Stage 1 mitigations are 2-bit output spikes, threshold re-initialisation
and longer training, to be done on Edge-IIoTset data in week 4, not on the probe set.

## Known limits (v0)

- **Throughput.** The step is kernel-launch bound: about 3.5 s per batch of 64 flows × 64
  packets for forward and backward on the T1000 (58K launches), independent of batch size up to
  memory. Synthetic-scale runs take minutes; Stage 1 on 50K flows per class will want CUDA
  graphs or `torch.compile` on `_core_step` (static shapes: pad to `L_MAX`). Tracked for week 4.
- **Eval-mode spike rates** are meaningful only after the in-loop BatchNorms have seen a few
  batches (ADR 0005, decision 2).
- Multi-level (2-bit) output spikes, the plan's fallback if binary output spikes lose too much
  accuracy in Stage 1, are not implemented yet.

## Next (plan weeks 2–8)

Teacher on Edge-IIoTset at H1; Stage 1 standalone training with the gate; Stage 2 (KL from the
online teacher, state alignment on `ssm_states()` vs the teacher's `states`, halting, sparsity);
Stage 3 8-bit QAT with the `k_t` lookup table; INT8 conventional Mamba; ablations.
