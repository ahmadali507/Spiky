# Reports

Generated or hand-written artefacts that gate the plan. Templates are the `TEMPLATE_*.md` files;
the build script writes `<dataset>_label_audit.md` itself.

| report | produced by | gate |
|---|---|---|
| `<dataset>_label_audit.md` | `scripts/data/build_dataset.py` | week 2/3: signed off by B before training on the dataset |
| `<dataset>_report.md` | A, from `TEMPLATE_dataset_report.md` | week 4 (H2) |
| `energy_op_table.md` | A, reviewed by B | week 7 |
| `pi_benchmark.md` | `scripts/deploy/bench_pi.py` output, summarized by A | week 11 |
