# Project report: source, status and handover

State on 13 December 2026, `main`. The project report is
[`docs/Spiky_Project_Report_Edge-IIoTset.docx`](../Spiky_Project_Report_Edge-IIoTset.docx) (18 pages, complete, no
placeholders). This folder builds it.

## Rebuilding the report

```bash
cd docs/report
npm install                  # once: installs the docx package (node_modules/ is git-ignored)
node build_report.js         # writes docs/Spiky_Project_Report_Edge-IIoTset.docx
```

Then open the file in Word and update the table of contents: right-click it, **Update Field**, then **Update
entire table**. Save.

- **Where to edit.** All the text, tables and numbers are in `build_report.js`. Edit there rather than in Word,
  or the next build overwrites your edits. To work in Word instead, edit the `.docx` directly and stop using the
  script.
- **The `S2` block** at the top holds the Stage 2 values. A `null` there prints as a yellow `[pending]` cell, so
  the block can be reset when new Stage 2 runs come in.
- **Figures** are in `figures/`:
  - `tradeoff_stage1.png` is Figure 1 of the report.
  - `tradeoff_stage2.png` is the same plot after Stage 2. It is not in the report yet.

## Where every number comes from

| Report section | Source in the repo | Produced by |
|---|---|---|
| 5.1 dataset counts | `data/processed/edge_iiotset/meta.json` (git-ignored, on the data machine) | `scripts/data/build_dataset.py` |
| 6.1, 6.2, 6.6 test results, per class, spike rates | `docs/reports/results_edge_iiotset_tables.md` | `scripts/train/report_stage2.py` |
| 6.3 fixes of the spiking block | `docs/decisions/0010-*.md`, `0011-*.md` | ADRs |
| 6.4 early detection, Stage 1 | `docs/reports/rq2_early_detection_stage1.md` and `_stage1_tables.md` | `scripts/eval/early_detection.py` |
| 6.5 tuning round 1 | Kaggle output of `ahmadali507/spiky-stage2` (failed run), logs `r1_kd-kd0.5`, `r1_kd-kd2.0` | the chained tuning runner |
| 6.6 early detection, Stage 2 | `docs/reports/rq2_early_detection_stage2_tables.md` | `scripts/eval/early_detection.py` |
| Metric definitions | `docs/decisions/0012-rq2-early-detection-metrics.md` | ADR |

## Status of the work

**Done**

- Edge-IIoTset pipeline: 283,101 flows, 14 classes, time-blocked splits.
- Eight models trained and tested with one protocol and one seed.
- The spiking student repaired (test macro-F1 from 0.160 to 0.800).
- RQ2 early-detection evaluation for Stage 1 and Stage 2.
- Final Stage 2 runs of both spiking students.

**Not done.** Each item below is stated as a limitation in the report (Section 8).

1. **Stage 2 tuning search.** It stopped in round 1 when the reference run ran out of GPU memory. The final
   Stage 2 runs therefore use the plan's preset weights. To run the search, about 4.5 hours on Kaggle with one
   job per GPU (two Stage 2 jobs do not fit on one T4), see `docs/guides/08_kaggle_training.md`, "A tuning search
   in one session". If it picks other weights, repeat the final runs and update the `S2` block.
2. **Five seeds of the RQ1 pair.** Required by the plan. One seed cannot settle the comparison between the
   selective and non-selective students (Section 7.1).
3. **RQ3**, energy and Raspberry Pi latency, and **RQ4**, zero-day detection and a second dataset.

**Before submitting the report**

- **Author list.** The title page names only Ahmad Ali. Add the other authors in `build_report.js`, title-page
  block.
- **References.** A few entries are shortened: [11] SpikeMamba, [12] SpikingMamba, [14] SPikE-SSM, [15] NeuronSpark,
  [16] Meyer et al., [17] SpikMamba. Complete them if the venue requires full citations. The plan's fact check
  (`docs/plan/implementation_plan_v2.md`, Section 9) has the verified details.

## Data and checkpoints (not in git)

`data/` and `runs/` are git-ignored. To re-run an evaluation you need the following.

| What | Where |
|---|---|
| Edge-IIoTset shards | private Kaggle dataset `ahmadali507/spiky-nids-shards`, or rebuild with `scripts/data/build_dataset.py` |
| Teacher and Stage 1 checkpoints | private Kaggle dataset `ahmadali507/spiky-ckpts`; locally in `runs/baselines/edge_iiotset/` |
| Stage 2 checkpoints | output of the Kaggle kernel `ahmadali507/spiky-stage2-final`; locally in `runs/stage2/edge_iiotset/` |

Ask Ahmad for access to the private Kaggle datasets and kernels.

Re-running the early-detection evaluation on any trained model, for example the Stage 2 student:

```bash
python scripts/eval/early_detection.py \
    stage2=runs/stage2/edge_iiotset/spiking_mamba/seed0 \
    teacher=runs/baselines/edge_iiotset/mamba_teacher/seed0 \
    --out runs/rq2_early_detection/stage2 --report docs/reports/rq2_early_detection_stage2_tables.md
```
