# ADR 0009 — Edge-IIoTset only

**Status:** accepted, 13 Dec 2026 (decision of the project owner).

**Context.** The first Kaggle batch (ADR 0008 protocol) ran TON_IoT and Edge-IIoTset with both label
keys. On TON_IoT the slowest jobs cost about three times as much GPU time as on Edge-IIoTset (2.9× the
training flows), and the spiking student's step is about 3× slower than the teacher's. The weekly quota is
30 GPU-hours. Reaching Stage 2 (distillation) quickly matters more than covering a second testbed.

**Decision.** From now on, all training and evaluation use **Edge-IIoTset only**. TON_IoT is not trained on
and is not used as a test set.

* The run defaults name Edge-IIoTset only: `configs/baselines/default.yaml`, `scripts/kaggle/prepare.py`,
  `package_kaggle.py` and `probe_shards.py`. The Kaggle shard dataset carries only Edge-IIoTset.
  `configs/train/teacher_ton_iot.yaml` is removed.
* Batches use the fine labels (`label`). Shared-label runs exist only for cross-dataset tests, so they are
  not run.
* The TON_IoT build code, labeler, audit and ADRs 0006–0007 stay in the repository as the record of the
  work. The TON_IoT numbers already reported (label audit, shard probe) stay as they are, as history.
* The first batch adds Stage 1 of the spiking student (`spiking_mamba`) and of its non-selective control
  (`spiking_ssm_nonselective`) to the baselines and the teacher. They are trained with the same loop and
  settings (`configs/train/baseline.yaml`, 20 epochs, batch 256), and the Stage 1 spike-rate gate is reported.

**Consequences.**

* **No unseen-network test until another dataset is built.** All results are in-distribution, which tells
  us nothing about how the detector does on a network it was not trained on (RQ4). That is the main
  risk of this decision. The cross-dataset code path stays in place (`CROSS_DATASETS`, shared labels), so
  CIC-IoT2023 or another capture set can be added later without code changes.
* The relative TTL / window view (ADR 0008) stays the default. It costs little in-distribution
  (0.839 against 0.825 with the raw values on Edge-IIoTset, so in fact better), and it keeps the models off
  host-identity shortcuts.
* One batch (baselines, teacher, fixed-exit control, two Stage 1 students) fits one Kaggle session.
