# 08 · Training on Kaggle GPUs

> **From 13 Dec 2026 the project uses Edge-IIoTset only** ([ADR 0009](../decisions/0009-edge-iiotset-only.md)): TON_IoT is neither trained nor tested on, and the batches use the fine labels. TON_IoT figures below are kept as history.

Training runs on Kaggle's free GPU quota (16 GB per GPU); data is built on the workstation. The shards
travel as one **private** Kaggle dataset; the code comes from this repository.

## 1. Package and upload the shards (workstation)

```bash
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml workers=8
python scripts/data/build_dataset.py configs/data/ton_iot.yaml workers=10
python scripts/data/package_kaggle.py --kaggle-id <kaggle-user>/spiky-nids-shards
kaggle datasets create -p dist/kaggle/spiky-nids-shards            # first time; private by default
kaggle datasets version -p dist/kaggle/spiky-nids-shards -m "..."   # after a rebuild
```

`package_kaggle.py` refuses a dataset that fails contract validation or carries an older schema, and
writes `SHA256SUMS`, a README (array keys, splits, citations) and `dataset-metadata.json`. The Kaggle CLI
reads `KAGGLE_API_TOKEN` (kept in the git-ignored `.env`). The README records the commit the shards
were built from.

## 2. Run a batch (workstation → Kaggle kernel)

The repository is private, so the code goes to Kaggle as a second private dataset, not via `git clone`
(no GitHub token on Kaggle). One command packs the committed tree and writes the kernel:

```bash
python scripts/kaggle/prepare.py --user <kaggle-user>            # seed 0: 6 models x 2 datasets x 2 label keys
kaggle datasets create  -p dist/kaggle/spiky-code                # first time (private); later:
kaggle datasets version -p dist/kaggle/spiky-code -m "<commit>"
kaggle kernels push     -p dist/kaggle/kernel                    # starts the run on GPU T4 x2
kaggle kernels status   <kaggle-user>/spiky-batch
kaggle kernels output   <kaggle-user>/spiky-batch -p runs/kaggle # when it has finished
```

`prepare.py` refuses to run with uncommitted changes, so every run maps to a commit (stored as `COMMIT`
in the snapshot and in every `result.json`). The kernel (`scripts/kaggle/run_batch.py`) unpacks the code,
links `data/processed/<dataset>` to the shard dataset, installs what the Kaggle image lacks (internet on),
and runs the jobs from one queue with `--per-gpu` workers per GPU (default 1), longest first. Each job is one
`run_baselines.py` call, so runs and tables are the same as on the workstation. `--seeds 1 2 3 4`,
`--models ...`, `--label-keys label` and `--set key=value` choose another batch. A session ends after 12 h;
the runner starts no new job after 10.5 h. Guide 09 explains what the jobs do and how the GPUs are used.

### Keeping the T4s busy

The recurrent models (Mamba, the spiking students) step through a flow one packet at a time: each step is
dozens of tiny kernels, and a T4 spends much of a step waiting for the next one to be launched. On Kaggle,
Edge-IIoTset Stage 1 of `spiking_mamba` took 3.45 h for 20 epochs (about 10 min per epoch). Two options
raise the throughput without changing what is computed:

* `--per-gpu 2` runs two jobs at once on each GPU (four on a T4 x2 session, one per vCPU); a job uses about
  4.5 GB at batch 256, so two fit in a T4's 15 GB. Each job runs slower, but together they finish sooner
  (1.56x the flows per second on the workstation's T1000). **Stage 1 and the baselines only.** A Stage 2
  job also holds the frozen teacher and needs about 7 GB, so two of them on one T4 run out of memory (this
  killed the reference run of the first Stage 2 search, 13 Dec 2026). Use `--per-gpu 1` for Stage 2.
* `train.compile_step=true` compiles each spiking block's per-packet step (`torch.compile`, inductor; needs
  Triton, so Linux and CUDA). Off by default; `tests/test_speed_options.py` pins that the compiled model
  gives the same outputs, spikes and gradients as the eager one.

`--bench` makes the kernel run `scripts/train/bench_step.py` after the jobs (a few minutes on GPU0): eager
vs compiled, one vs two jobs per GPU, written to `bench.json` and `progress.log`. Turn an option on for a
later batch only once the benchmark shows it helps on the T4, and never part-way through a tuning search.

### A tuning search in one session

`--round NAME:TAG:KEY:REF:V1,V2` (repeat, in order) makes the session a coordinate search: each round
trains its candidates in parallel, picks the winner on validation macro-F1 (a candidate must beat the
reference by more than 0.002), and carries it into the next round. Every run pins every tuned key, so a
round's reference is the previous winner's run, reused, not retrained. `rounds.json` records each round's
runs and the chosen values. If a round's reference run fails, the search stops there. The choices are the ones the rounds would make as separate sessions; only the
download, re-upload and queue between rounds are gone. Stage 2 of the spiking student:

```bash
python scripts/kaggle/prepare.py --user <kaggle-user> --config configs/baselines/stage2.yaml \
  --models spiking_mamba --run-root runs/stage2_tune --kernel spiky-stage2 --per-gpu 1 \
  --set train.epochs=8 train.distill.ckpt_root=ckpts train.eval_test=false --link ckpts/runs=spiky-ckpts \
  --round r1_kd:kd:train.distill.lambda_kd:1.0:0.5,2.0 \
  --round r2_state:st:train.distill.lambda_state:0.1:0.0,0.3 \
  --round r3_halt:halt:train.lambda_halt:0.1:0.05,0.3 \
  --round r4_sparse:sp:train.distill.lambda_sparse:0.0:0.01,0.05
```

For an interactive session instead, attach both datasets to a notebook (GPU T4 x2, internet on), unpack
`spiky-src.tar.gz`, link the shards into `data/processed/` and call `scripts/baselines/run_baselines.py`
or `python -m spiky.train.train_teacher <config>` with `CUDA_VISIBLE_DEVICES` set per process.

## 3. Output

Everything under `/kaggle/working` is kept as the kernel's output: `progress.log` (start / end of every
job, per GPU), `jobs.jsonl`, `logs/<job>.log`, the run folders under `spiky/runs/` and the same packed as
`runs.tar.gz`, with `results.md` tables per label key. Unpack `runs.tar.gz` at the repository root to
continue locally (`make_tables.py`, harness, energy). The weekly GPU quota is about 30 h: run seeds as
separate sessions.

## 4. Memory and evaluation

Each split is loaded whole into RAM (`NPZFlowDataset`). At about 6.6 KB per flow, Edge-IIoTset (283k flows
in all three splits) takes about 1.9 GB and TON_IoT (750k flows) about 5 GB, inside the ~29 GB of a GPU
session; on disk the compressed shards are 14 MB and 58 MB.

The train split is class-capped but not balanced (a flood class can have 150 distinct flows next to 50k
normal ones), so keep `class_weight_power` on. Every model sees TTL and TCP window relative to the flow's
first packet in the same direction (`data.shortcut_features: relative` in `configs/default.yaml`, ADR 0008):
the absolute values identify the testbeds' attacker hosts, not the attacks (probe in
`docs/reports/shard_probe.md`). The view is applied when the shards are loaded, so it is the same for every
model; `keep` and `drop` are the ablations. Val/test are capped, so every evaluation reports metrics both
plain and weighted with the per-flow `weight` (`full_weighted`): the weighted ones estimate the
natural-proportion metrics the plan asks for (ADR 0007). For cross-dataset tests (RQ4), train with
`data.label_key=shared_label`: the runner then also tests on every other built dataset, re-scaled to the
training dataset's statistics.
