# Reports

Generated or hand-written artefacts that gate the plan. Templates are the `TEMPLATE_*.md` files;
the build script writes `<dataset>_label_audit.md` itself.

| report | produced by | gate |
|---|---|---|
| `<dataset>_label_audit.md` | `scripts/data/build_dataset.py` | week 2/3: signed off by B before training on the dataset |
| `<dataset>_report.md` | A, from `TEMPLATE_dataset_report.md` | week 4 (H2) |
| `baseline_results.md` | `scripts/baselines/make_tables.py --out docs/reports/baseline_results.md` | week 6: five-seed baseline tables |
| `energy_op_table.md` | A, reviewed by B | week 7 |
| `pi_benchmark.md` | `scripts/deploy/bench_pi.py` output, summarized by A | week 11 |
| `rq2_early_detection_<stage>.md` | hand-written reading of the tables below (ADR 0012) | RQ2 |
| `results_edge_iiotset_tables.md` | `scripts/train/report_stage2.py --out docs/reports/results_edge_iiotset_tables.md --run stage1=runs/baselines --run stage2=runs/stage2` | test results of every model, Stage 1 and Stage 2 |
| `rq2_early_detection_<stage>_tables.md` | `scripts/eval/early_detection.py --report docs/reports/rq2_early_detection_<stage>_tables.md` | RQ2 |

The project report itself is `docs/Spiky_Project_Report_Edge-IIoTset.docx`, built by `docs/report/build_report.js` (see `docs/report/README.md`).
