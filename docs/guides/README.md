# Working guides

One guide per work area. Each says what the area must produce, where it lives in the tree, what
is already built, what is left (every open piece is marked `TODO(A)` or `TODO(B)` in the code), and
how it is checked. Start with the guide for your area; `grep -rn "TODO(A)" spiky scripts` lists the
open items in the data, baselines, evaluation, energy and deployment areas.

| guide | area | package | owner |
|---|---|---|---|
| [01 data pipeline](01_data_pipeline.md) | PCAP → flows → contract shards | `spiky/data/{pcap,flows,splits,shards}` | A |
| [02 labelling and audit](02_labelling_and_audit.md) | per-dataset labels, the sign-off | `spiky/data/labels` | A (B signs off) |
| [03 baselines](03_baselines.md) | XGBoost, CNN-LSTM, Transformer, SNN | `spiky/baselines` | A |
| [04 evaluation harness](04_evaluation_harness.md) | metrics, k/τ sweeps, zero-day, cross-dataset, stats | `spiky/eval`, `spiky/metrics` | A |
| [05 energy accounting](05_energy_accounting.md) | MAC/SOP counter, both conventions | `spiky/energy` | A (B reviews) |
| [06 edge deployment](06_edge_deployment.md) | ONNX step, integer audit, Pi benchmark | `spiky/deploy` | A |
| [07 model and training](07_model_and_training.md) | teacher, spiking block, stages, ablations | `spiky/models`, `spiky/train` | B |
| [08 training on Kaggle](08_kaggle_training.md) | shards as a Kaggle dataset, GPU notebook runs | `scripts/data/package_kaggle.py` | B |
| [09 training explained](09_training_explained.md) | reading material: data view, models, loop, GPUs, metrics, benchmarks | `spiky/train`, `scripts/kaggle` | — |

Shared ground: the two contracts in `docs/contracts/` and the decisions in `docs/decisions/`.
Handoffs and gates follow plan Section 8.2 (`docs/plan/implementation_plan_v2.md`).
