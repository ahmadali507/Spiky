# 04 · Evaluation harness (plan Phases 4–5, Section 5)

**One pass, every number.** `spiky/eval/harness.py::collect_outputs` runs a model over a split once
and keeps logits, `p_halt`, lengths and labels; `evaluate` turns that into:

| block | what | RQ |
|---|---|---|
| `full` | accuracy, macro-F1, macro-F1@k for k ∈ {1,2,4,8,16,32,64} | RQ1, RQ2 |
| `per_class_f1` | per class on the full flow | RQ1 |
| `auprc` | one-vs-rest average precision per class on the full flow, and their macro average | RQ1 |
| `fixed_k` | macro-F1 and mean packets when every flow is read for exactly k packets | RQ2 (H2c) |
| `halting` | per τ: macro-F1 / accuracy at the alert, mean packets-to-alert, earliness ratio on 8+ packet flows | RQ2 |
| `length_buckets` | macro-F1@k by stored-length bucket | RQ2 |

```bash
python scripts/eval/run_harness.py runs/teacher_synthetic/best.pt data/synthetic --split test [--step]
```

`--step` evaluates through `step()` and is the cheap proof that the streaming path is what gets measured.

**Also built:** `spiky/eval/stats.py` (paired t-test over seeds, bootstrap CI over flows, the plan's
pass rule), `spiky/eval/zero_day.py` (score = 1 − p(benign), threshold at 5% benign-validation FPR,
detection rate / FPR / AUPRC, family masks), `spiky/eval/cross_dataset.py` (the six ordered pairs,
shared-label filtering), `spiky/eval/report.py` (seed aggregation → mean ± std Markdown tables).
Tests: `tests/test_eval.py`.

**The sweep over models × datasets × seeds** is `scripts/baselines/run_baselines.py`: it trains any
registered model (`--with-reference` adds the teacher and the fixed first-k Mamba), calls this harness
on the best checkpoint and writes `eval_<split>.json` in the schema of `run_harness.py`;
`scripts/baselines/make_tables.py` turns the files into seed mean ± std tables with an optional
paired t-test (guide 03).

**Open items (`TODO(A)`):** the leave-one-family-out retraining loop for RQ4 (held-out family removed
from train and val, `held_out_splits`); the shared-taxonomy training runs and the 10%-target
fine-tuning point for cross-dataset.
