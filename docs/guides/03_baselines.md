# 03 · Baselines (plan Phase 2)

Full description: [`spiky/baselines/README.md`](../../spiky/baselines/README.md). This page is the
short version: what exists and the commands.

| name | file | purpose | status |
|---|---|---|---|
| `xgboost_prefix` | `spiky/baselines/xgboost_prefix.py` | classical anchor on prefix statistics | done (A) |
| `cnn_lstm` | `spiky/baselines/cnn_lstm.py` | streaming deep baseline | done (A) |
| `transformer` | `spiky/baselines/transformer.py` | attention baseline, O(L) KV cache | done (A) |
| `snn` | `spiky/baselines/snn.py` | spiking without an SSM, same encoder | done (A) |
| `mamba_teacher` | `spiky/models/mamba/teacher.py` | FP32 anchor and distillation teacher | done (B) |
| `mamba_fixed_k` | same, `fixed_first_k` | RQ2 control | done (B) |
| non-selective spiking SSM, INT8 Mamba | `spiky/models/spiking/` | RQ1 control, RQ3 comparison | B |

**Run them** (every command is resumable and skips datasets that are not built yet):

```bash
python scripts/baselines/run_baselines.py --check     # data built? models build? trains nothing
python scripts/baselines/run_baselines.py --smoke     # the whole chain on the synthetic probe set
python scripts/baselines/search_baselines.py          # 20-trial random search on the CIC-IoT2023 validation split
python scripts/baselines/run_baselines.py             # 4 models x 3 datasets x 5 seeds, then the tables
python scripts/baselines/make_tables.py --out docs/reports/baseline_results.md
```

One job is one (model, dataset, seed) and lives in `runs/baselines/<dataset>/<model>/seed<k>/`.
The three neural baselines train with the shared loop (`spiky/train/train_teacher.py`) from
`configs/train/baseline.yaml` + `configs/model/<model>.yaml` + `configs/data/<dataset>.yaml`;
`xgboost_prefix` has its own fit. All four are evaluated by the same harness call.

**Keep it comparable:** same `PacketEmbedding` and heads (the SNN: the student's spike encoder),
about 130K parameters, the same 20-trial random-search budget on the CIC-IoT2023 validation split
(plan Phase 2), the same splits and seeds. Search spaces are in `configs/baselines/search.yaml`;
the winner of each search is written to `configs/baselines/tuned/<model>.yaml` and merged into every
later run of that model.

**Adding a model:** write the class, register it with `@register` in its module, list the module in
`registry._ensure_loaded`, add `configs/model/<name>.yaml`. `pytest tests/test_model_registry.py -k <name>`
then checks shapes, `forward` == `step` to 1e-4 and gradients; the runner, the search (add a space)
and the tables take the name as it is.

**Checked by:** `tests/test_model_registry.py` (model contract) and `tests/test_baselines.py`
(causality, padding, state size, spike accounting, no leak in the prefix features, one job end to end).
