# Baselines (plan Phase 2, Person A)

The four comparison models of the plan, the runner that trains and evaluates them on every dataset
and seed, the hyper-parameter search, and the result tables. Everything here is finished and tested
on the synthetic probe set. The only thing missing is the processed data: once
`data/processed/<dataset>/` exists, the commands below produce the baseline results with no code changes.

| name | file | role in the paper | size |
|---|---|---|---|
| `xgboost_prefix` | `xgboost_prefix.py` | classical anchor on prefix statistics | 7 boosters, up to 400 rounds each |
| `cnn_lstm` | `cnn_lstm.py` | streaming deep baseline | 162,183 parameters (124K in conv + LSTM) |
| `transformer` | `transformer.py` | attention baseline with a KV cache | 141,703 parameters (104K in blocks + positions) |
| `snn` | `snn.py` | spiking without a state-space model | 123,087 parameters |

For scale: the Mamba teacher has 168,519 parameters, 131K of them in its blocks. The embedding and
the two heads are shared code, so the "core" number is the one to compare.

## Running it

```bash
python scripts/baselines/run_baselines.py --check     # 1. data built? models build? trains nothing
python scripts/baselines/run_baselines.py --smoke     # 2. the whole chain on synthetic data, a few minutes on CPU
python scripts/baselines/search_baselines.py          # 3. 20-trial random search per model on CIC-IoT2023 val
python scripts/baselines/run_baselines.py             # 4. 4 models x 3 datasets x 5 seeds, then the tables
python scripts/baselines/make_tables.py --out docs/reports/baseline_results.md   # 5. tables for the report
```

Things worth knowing before step 4:

- **It is resumable.** A job that has a `result.json` is skipped, so the command can be stopped and
  started again. `--force` reruns.
- **It tolerates missing data.** A dataset whose shards are not there yet is skipped with a message,
  not an error. The same command works while the data pipeline is still delivering: run it after
  Edge-IIoTset lands, again after TON_IoT, again after CIC-IoT2023.
- **Run the search before the sweep.** Step 3 needs CIC-IoT2023. Results trained before the search
  use default hyper-parameters; each `result.json` records which tuned file it used (`tuned_config`),
  and those runs need `--force` after the search to pick up the tuned values.
- **One failing job does not stop the rest.** Its traceback goes to `error.txt` in the run directory
  and the exit code is non-zero. `--fail-fast` stops at the first failure.
- **GPU is used when there is one** (`device: cuda` in `configs/default.yaml`, with a fall-back to CPU).

Useful variants:

```bash
python scripts/baselines/run_baselines.py --dry-run                       # list the jobs and what is done
python scripts/baselines/run_baselines.py --datasets edge_iiotset --seeds 0   # one dataset, one seed
python scripts/baselines/run_baselines.py --models snn --set model.hidden=160 # override any config key
python scripts/baselines/run_baselines.py --with-reference                # also mamba_teacher and mamba_fixed_k
python scripts/baselines/run_baselines.py --check --deep                  # full data-contract validation
python scripts/baselines/search_baselines.py --dataset edge_iiotset --trials 5 --epochs 3 --no-write   # search rehearsal
python scripts/baselines/make_tables.py --reference mamba_teacher --tau 0.95  # paired t-test against the teacher
```

`--with-reference` trains Person B's two Mamba anchors through the same runner, so their numbers land
in the same tables with the same splits and seeds. It does not replace B's own teacher training.

## What one job does

A job is one (model, dataset, seed). The grid is in `configs/baselines/default.yaml`.

1. **Compose the config** (`experiment.compose_config`). Later entries win:
   `configs/train/baseline.yaml` → `configs/model/<model>.yaml` → `configs/data/<dataset>.yaml` →
   `configs/baselines/tuned/<model>.yaml` (if the search wrote one) → `--set` overrides.
2. **Train.** The three neural models go through the shared loop, `spiky/train/train_teacher.py`,
   unchanged: per-packet cross-entropy plus the halting loss, AdamW, one-cycle schedule, best
   checkpoint by validation macro-F1. `xgboost_prefix` has its own fit (below).
3. **Evaluate** the best checkpoint on `val` and `test` with `spiky.eval.harness.evaluate`, the same
   call for all four models.
4. **Write** the run directory:

```
runs/baselines/<dataset>/<model>/seed<k>/
  config.yaml        the composed config this run used
  best.pt, last.pt   checkpoints (xgboost_prefix: xgb_<k>.ubj + xgboost_meta.json)
  metrics.jsonl/csv  per-epoch training log
  eval_val.json      full harness output on the validation split
  eval_test.json     the same on the test split
  result.json        the summary the tables read: sizes, best epoch, seconds, commit, headline metrics
```

`runs/baselines/results.md` and `results.json` are rewritten at the end of every sweep.

## The models

All three neural models follow the model contract in `spiky/models/base.py`: `forward` over a padded
batch gives a prediction and a halting probability at every packet, and `step` gives the same numbers
one packet at a time from an explicit state. Each is causal (packet `t` never sees packet `t+1`) and
its output for a flow does not depend on padding or on the other flows in the batch. The tests check
all of this.

### `cnn_lstm`: causal 1D-CNN + LSTM

`PacketEmbedding` → 2 causal `Conv1d` (64 channels, kernel 3, left padding only) → ReLU → LSTM(128)
→ the shared classifier and halting heads. In `step` each convolution keeps a ring buffer of its last
`kernel − 1` inputs, so the streaming state is fixed-size: the buffers plus the LSTM's `h` and `c`.

`lstm_hidden` is 128 (the skeleton had 96) and there are two convolutions, which brings the core to
124K parameters, next to the teacher's 131K.

### `transformer`: causal Transformer with a KV cache

`PacketEmbedding` + learned positions → 2 pre-norm blocks (d = 64, 4 heads, feed-forward 256) → heads.
The plan fixes 2 layers and d = 64.

The blocks are written out by hand (`CausalBlock`) instead of using `nn.TransformerEncoderLayer`.
That gives a real KV cache in `step`: each layer stores the keys and values of the packets so far
and attends over them, so the state grows by one row per layer per packet. This is the memory cost
the paper contrasts with the O(1) state of the state-space models. `state_floats(t)` returns the
cache size after `t` packets and `attention_macs(t)` the attention multiply-accumulates, which the
operation counter cannot see (it only hooks `Linear` and `Conv1d`).

No key-padding mask is needed: padding sits at the end of a flow and the causal mask already hides
it from every valid packet.

### `snn`: recurrent LIF network

The student's hybrid spike encoder (`spiky/models/spiking/encoder.py`) → 2 layers of 128 recurrent
LIF neurons → a leaky, non-spiking readout trace → the shared heads. Per layer:
`I_t = BN(W · in_t) + R · s_{t−1}`, then a LIF with soft reset. It is "spiking without a state-space
model": same input coding and neuron as the student, a plain recurrent matrix in place of the
selective SSM.

- BatchNorm statistics are taken over valid packets only, so padding does not shift them. In
  evaluation and in `step` the norm is a fixed affine map.
- Thresholds are learnable. Spikes are exactly 0 or 1, and the spiking modules are marked
  `is_spiking`, so `SpikeRecorder` reports spike rates per layer in the training log
  (`val/spike_rate/...`) for the energy accounting.
- The skeleton constructed `LIF(threshold=...)`, which is not the neuron's signature; it is now
  `LIF(v_th=..., beta=..., alpha=..., learn_threshold=...)`.

### `xgboost_prefix`: XGBoost on prefix statistics

For each prefix length `k` in 1, 2, 4, 8, 16, 32 and for the full flow, one booster is trained on
352 features of the first `k` packets: mean, std, min, max and last value of each of the 19 header
features, the number of packets seen, and a 256-bin histogram of the payload bytes. Rounds are capped
at 400 and chosen by early stopping on validation macro-F1. Sample weights follow the same
`class_weight_power` as the neural models' loss.

- **A leak was removed.** The skeleton's features included the total flow length, which tells a
  prefix model how long the flow will be. The features now use only what has arrived by packet `k`,
  and a test checks that changing later packets does not change them.
- For the harness, the model produces a decision at every packet: the booster of the largest `k ≤ t`
  is held until the next sweep point, and the full-flow booster decides at the last packet. Its
  halting score is the margin between the top two class probabilities.
- It is fitted with the native `xgb.train` API and falls back from CUDA to CPU if the GPU build is absent.

## Keeping the comparison fair

- **Same inputs and heads.** The neural models share `PacketEmbedding`, `ClassifierHead` and
  `HaltingHead` with the teacher; the SNN shares the student's encoder.
- **Same size.** About 130K parameters in the sequence core. The search ranges stay near that size.
- **Same training recipe**, `configs/train/baseline.yaml`: 20 epochs, batch 256, AdamW, one-cycle,
  the same loss weights.
- **Same search budget.** 20 random-search trials per model on the CIC-IoT2023 validation split
  (plan Phase 2). Trial 0 is always the default config, so the tuned config is never worse than the
  default on validation. Selection uses validation macro-F1 only.
- **Same splits, seeds and evaluation call.** Seeds 0–4; the tables report mean ± std over seeds.

## Hyper-parameter search

`configs/baselines/search.yaml` holds the budget and one search space per model. Each trial is a
short training run (8 epochs for the neural models) in `runs/baselines_search/<dataset>/<model>/trialNN/`.
The winner is written to `configs/baselines/tuned/<model>.yaml` with its provenance in the header, and
every later run of that model merges it automatically. Commit those files: the five-seed results
depend on them. Trials are deterministic given the search seed and are skipped when already finished.

## Result tables

`make_tables.py` (also run at the end of every sweep) reads the `result.json` and `eval_test.json`
files and writes, per dataset:

- full-flow macro-F1, accuracy and macro-AUPRC, mean ± std over seeds;
- macro-F1 after `k` packets (1, 2, 4, 8, 16, 32, 64);
- the halting operating point at one threshold `tau`: macro-F1, mean packets to alert, earliness;
- per-class F1;
- with `--reference <model>`, a paired t-test over seeds against that model;
- the list of runs behind each number, so a missing seed is visible.

Macro-AUPRC was added to the harness for this (`spiky.eval.harness.auprc`): one-vs-rest average
precision per class at the final packet, averaged over the classes that occur in the split.

## Sanity check on synthetic data

One seed, 30 epochs, on the synthetic probe set (CPU). This shows the models learn and the chain
runs end to end. It says nothing about the real datasets.

| model | accuracy | macro-F1 | F1 @ 1 packet | F1 @ 4 | F1 @ 8 | train time |
|---|---|---|---|---|---|---|
| `cnn_lstm` | 1.000 | 1.000 | 0.629 | 0.987 | 1.000 | 64 s |
| `snn` | 1.000 | 1.000 | 0.591 | 0.909 | 0.994 | 102 s |
| `transformer` | 0.993 | 0.995 | 0.737 | 0.984 | 0.995 | 86 s |
| `xgboost_prefix` | 0.993 | 0.994 | 0.754 | 0.984 | 0.978 | 5 s |

## Tests

```bash
pytest tests/test_baselines.py tests/test_model_registry.py
```

`tests/test_model_registry.py` checks the model contract for every registered model: shapes,
`forward` equal to `step` within 1e-4, gradients. `tests/test_baselines.py` (41 tests) adds
parameter budgets, causality, padding and batch invariance, fixed-size state against the growing KV
cache, spike recording, the prefix features against a reference loop and for leaks, XGBoost fit,
save and load, config composition, one job end to end with resume and `--force`, grid behaviour on
missing data and on failures, and the search end to end. The XGBoost tests are skipped when
`xgboost` is not installed.

## Known limits and open items

- **Shared-taxonomy runs (RQ4) are not in the runner.** It trains on each dataset's own labels and
  refuses `data.label_key` other than `label`. Leave-one-family-out and the 10% fine-tune are still
  open in the evaluation step (`docs/guides/04_evaluation_harness.md`).
- **Energy.** The operation counter does not see LSTM gates or attention products.
  `CnnLstm.manual_ops_per_packet()` and `CausalTransformer.attention_macs()` / `state_floats()` give
  those counts for the energy table (week 7).
- **ONNX export of the Transformer** needs dynamic axes for the growing KV cache (Phase 6).
- **XGBoost on CIC-IoT2023 may be slow on CPU**: seven boosters per fit, and the feature matrix is
  352 float32 columns per flow, built in memory for each prefix length. Use a GPU build if it is
  too slow; time one seed on Edge-IIoTset first.
- **`xgboost` is not in the `dev` extra**, so CI skips its tests. Install it locally (`pip install xgboost`).
- **Test metrics appear in the training log.** The shared loop prints test metrics at the end of
  every run, search trials included. Selection never uses them, but do not read them while tuning.
- **Macro-F1 counts every class in the label map.** A class with no flows in a split scores 0 for
  every model alike. Worth checking against the dataset reports once the splits are final.

## Adding a model

Write the class, register it with `@register` in its module, list the module in
`registry._ensure_loaded`, and add `configs/model/<name>.yaml`. Then
`pytest tests/test_model_registry.py -k <name>` checks the contract, and the runner, the search (add a
space to `search.yaml`) and the tables accept the name as it is.

## Files

| path | what it is |
|---|---|
| `spiky/baselines/{cnn_lstm,transformer,snn,xgboost_prefix}.py` | the four models |
| `spiky/baselines/registry.py` | name → builder |
| `spiky/baselines/experiment.py` | jobs, config composition, readiness check, one job, the grid |
| `spiky/baselines/search.py` | random search and tuned-config writer |
| `spiky/baselines/results.py` | aggregation over seeds and the Markdown/JSON tables |
| `scripts/baselines/{run_baselines,search_baselines,make_tables}.py` | the three commands |
| `configs/baselines/{default,search}.yaml`, `configs/baselines/tuned/` | grid, search spaces, search winners |
| `configs/train/baseline.yaml`, `configs/model/*.yaml` | training recipe and model defaults |
| `tests/test_baselines.py` | tests for all of the above |
