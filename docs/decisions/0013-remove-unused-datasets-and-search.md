# ADR 0013 — Remove the code of the datasets and features that are not used

**Status:** accepted, 19 Dec 2026 (decision of the project owner). Supersedes the "stays in the repository"
part of ADR 0009.

**Context.** Since ADR 0009 every run uses Edge-IIoTset only. The TON_IoT and CIC-IoT2023 code, configs,
download helpers and the TON_IoT label audit were kept as a record, along with features that no run used.
Keeping them made the tree harder to read and the test suite slower.

**Decision.** Remove what no Edge-IIoTset workflow uses:

* TON_IoT and CIC-IoT2023: labelers (`spiky/data/labels/{ton_iot,cic_iot2023,attacker_host}.py`), their
  `configs/data/*.yaml`, `scripts/data/{download_cic_iot2023,organize_downloads}.py`, the TON_IoT part of
  `download_raw.py`, their taxonomy maps, `docs/reports/ton_iot_label_audit.md`, and their tests.
* The baseline random search (`spiky/baselines/search.py`, `scripts/baselines/search_baselines.py`,
  `configs/baselines/search.yaml`, `configs/baselines/tuned/`) and the tuned-config merge in the runner:
  it was never run, and every reported result uses the default configs.
* `spiky/eval/zero_day.py` (never wired in; its families were CIC-IoT2023's), `spiky/eval/report.py`
  (superseded by `spiky/baselines/results.py`), `spiky/data/catalog.py` (not imported).
* `configs/eval/`, `configs/energy/`, `configs/deploy/`: no code loads them.
* `configs/train/teacher_edge_iiotset.yaml` (the runner composes the same config), the `.docx` copy of the
  plan (identical to `docs/plan/implementation_plan_v2.md`) and the `.gitkeep` files under `data/`
  (the scripts create those directories).

**Kept.** The cross-dataset path (shared six-class taxonomy, `shared_label` in the data contract,
`--label-key shared_label`, re-scaling, cross-dataset tables) stays so that another dataset can be added
without code changes; `spiky/eval/cross_dataset.py` and `CROSS_DATASETS` now list Edge-IIoTset only.
ADRs 0006–0009, the plan, `docs/reports/shard_probe.md` and the TON_IoT figures in guides 08 and 09 stay
as history. Everything removed is in git history before this commit.

**Consequences.** Adding a dataset again means a labeler, a `configs/data/` file and a taxonomy map
(git history has the TON_IoT and CIC-IoT2023 versions). RQ4 zero-day testing needs new code.
