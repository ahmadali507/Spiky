# 03 · Baselines (plan Phase 2)

All models are built from `spiky/baselines/registry.py` by name and trained with the shared loop:

```bash
python -m spiky.train.train_teacher configs/train/baseline_synthetic.yaml model.name=cnn_lstm
```

| name | file | purpose | status |
|---|---|---|---|
| `mamba_teacher` | `spiky/models/mamba/teacher.py` | FP32 anchor and distillation teacher | done (B) |
| `mamba_fixed_k` | same, `fixed_first_k` | RQ2 control | done (B) |
| `cnn_lstm` | `spiky/baselines/cnn_lstm.py` | streaming deep baseline | skeleton: `forward`, `init_state`, `step` |
| `transformer` | `spiky/baselines/transformer.py` | attention baseline, O(L) KV cache | skeleton |
| `snn` | `spiky/baselines/snn.py` | spiking without an SSM, same encoder | skeleton |
| `xgboost_prefix` | `spiky/baselines/xgboost_prefix.py` | classical anchor on prefix statistics | features done; `fit` / `predict_after_k` |
| non-selective spiking SSM, INT8 Mamba | `spiky/models/spiking/` | RQ1 control, RQ3 comparison | B |

**How to finish one:** implement the three methods, flip `implemented=True` on its `@register`
line, run `pytest tests/test_model_registry.py -k <name>`. That test checks output shapes, that
`forward` and `step` agree to 1e-4, and that every parameter gets a gradient. Nothing else in the
repo needs to change: training, evaluation, energy counting and export resolve the name.

**Keep it comparable:** same `PacketEmbedding`, same heads, ~130K parameters, the same 20-trial
random-search budget on the CIC-IoT2023 validation split (plan Phase 2), the same splits and seeds.
Configs live in `configs/model/<name>.yaml`; hyper-parameter search writes one YAML per trial.
