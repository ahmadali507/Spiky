# 09 · How our training works, from the data to the GPUs

> **From 13 Dec 2026 the project uses Edge-IIoTset only** ([ADR 0009](../decisions/0009-edge-iiotset-only.md)): TON_IoT is neither trained nor tested on, and the batches use the fine labels. TON_IoT figures below are kept as history.

This guide explains the training end to end: what goes in, what each model is, what the loop optimises,
how the GPUs are used, and how to read the numbers that come out. It assumes you know what a neural
network, a loss and a gradient are, and not much else. Each section names the file to read for the full
detail. Guide 08 has the commands for Kaggle; this guide explains them.

## 1. What we are training, and why it is hard

The product is a network intrusion detector that classifies a flow **while it is still arriving**: after
each packet the model gives a class (normal, DoS, scanning, injection, ...) and a confidence that it
can stop and decide now. The earlier it can decide correctly, the sooner an attack is blocked and the
less work the device does. The research model is a **spiking Mamba**: a state-space sequence model whose
neurons communicate with binary spikes, so on neuromorphic or integer hardware it costs a fraction of the
energy of a normal network.

The model is built in stages:

1. **Teacher** (`mamba_teacher`). A normal floating-point Mamba, trained on the real data. It sets the accuracy
   we try to keep.
2. **Student** (`spiking_mamba`). The spiking version, trained to match the teacher's outputs
   (distillation), then quantised to integers for the edge device.
3. **Baselines**. Well-known model families trained with exactly the same data, loop and metrics, so we
   can say where our model stands.

Two things make the task harder than a typical benchmark result suggests:

* **Shortcuts.** In a testbed the attacker is one or two machines. Anything that identifies those machines
  identifies "attack" without the model learning what an attack looks like. That includes IP addresses,
  clocks, the TTL value set by their operating system, and their TCP window size. A model that learns the
  machines scores 99% on the testbed and fails on a real network. Section 2 explains how we remove these.
* **Unseen networks.** A product is deployed on networks it never saw. So we measure two things:
  *in-distribution* (test flows from the same testbed) and *cross-dataset* (train on one testbed, test on
  another). The cross-dataset number is the honest estimate of how the detector does in the field.

## 2. The data as the model sees it

Read: `docs/contracts/data_contract.md`, ADR 0007, ADR 0008.

**From captures to shards.** `scripts/data/build_dataset.py` reads the raw packet captures (PCAP) of
Edge-IIoTset and TON_IoT, groups packets into flows (same 5-tuple: addresses, ports, protocol), labels
each flow, and writes three files per dataset: `train.npz`, `val.npz`, `test.npz`. Each flow holds up to
64 packets (`L_MAX`), and each packet has two parts:

* `header` is 19 numbers per packet: packet and payload size, time since the previous packet, direction,
  protocol, TCP flags, TTL, window, a destination-port class, and so on. They are z-scored (shifted and scaled) with statistics from the train split only.
* `raw_bytes` is the first bytes of the packet, with every host-identifying field zeroed: addresses, ports,
  checksums, clocks, IDs, TTL and window ("schema v2 masking").

**Labels.** `label` holds the dataset's own fine classes (14 for Edge-IIoTset, 10 for TON_IoT). `shared_label`
maps both onto six shared classes (benign, dos_ddos, recon, web_injection, brute_force, spoofing_mitm), so a
model trained on one dataset can be scored on the other. A flow whose class has no shared equivalent gets
`-1` and is left out of shared-label runs.

**Splits.** Flows are split by time *inside each recording and class*: the first 70% of a class's distinct
flows go to train, the next 15% to val and the last 15% to test. Identical flows are de-duplicated and an
identical copy never appears in both train and test, so the test set measures generalisation, not memory.

**Caps and weights.** A flood attack produces millions of near-identical flows. The splits are therefore
capped per class, and each flow carries a `weight` that says how many real flows it stands for. Training
uses the capped split. Evaluation reports both plain metrics (each kept flow counts once) and
**weighted** metrics (each flow counts by its weight, which estimates performance at the real-world
class mix).

**TTL and window: the relative view (ADR 0008).** TTL and window are the strongest shortcuts. With
*only* those two numbers, a tree model already reaches macro-F1 0.77 on TON_IoT. But changes in them
inside a flow are real signal: a TTL that changes mid-flow is a sign of spoofing or of a relaying
man-in-the-middle, and window dynamics differ in floods. So every model, including teacher, student and
baselines, sees them **relative to the first packet of the same direction**: packet 1 shows 0, and later
packets show how much the value moved. This view is causal (it only needs the first packet, so it
works in streaming) and it is applied when the shards are loaded (`spiky.data.dataset.load_shard`), so no
model can see a different input. In the probe it transferred best across datasets:

| macro-F1 (tree probe) | keep (raw) | drop | **relative** |
|---|---:|---:|---:|
| Edge-IIoTset, same testbed | 0.825 | 0.835 | **0.839** |
| TON_IoT, same testbed | 0.891 | 0.844 | **0.847** |
| Edge → TON_IoT (unseen) | 0.208 | 0.263 | **0.293** |
| TON_IoT → Edge (unseen) | 0.224 | 0.245 | **0.244** |

TON_IoT's higher score with the raw values is mostly host identity, and it is also the setting that
transfers worst. The low cross-dataset numbers (0.2–0.3 against 0.85 in-distribution) show how far we are
from a detector that works on any network. Closing that gap is research question RQ4.

## 3. The models

Read: `spiky/baselines/README.md`, `spiky/models/`, guide 07.

All models are **streaming**: they read packet 1, then packet 2, and so on, and output a prediction after
every packet. None of them may look ahead. Every model has about 120–170K parameters, so the comparison is
about architecture, not size.

| model | what it is | why it is in the comparison |
|---|---|---|
| `xgboost_prefix` | Gradient-boosted trees on summary statistics of the first k packets (one booster per k = 1, 2, 4, …, 32, plus one for the whole flow) | The classical, strong, cheap anchor. If a neural model cannot beat it, the neural model is not worth deploying. |
| `cnn_lstm` | Causal 1-D convolutions over packets, then an LSTM | The usual deep-learning NIDS design |
| `transformer` | 2-layer causal Transformer (attention with a key-value cache) | The modern sequence model. Its memory grows with the flow, which our model avoids. |
| `snn` | 2-layer spiking network (leaky integrate-and-fire neurons) with no state-space core | Shows what spikes alone achieve, so that any gain of the spiking Mamba can be attributed to its state-space core. |
| `mamba_teacher` | 4-layer Mamba (selective state space, d_model 64, d_state 16), FP32 | Our accuracy anchor and the teacher for distillation |
| `mamba_fixed_k` | The same Mamba, forced to decide at packet 5 | Control for RQ2: is adaptive early exit better than a fixed early exit? |

**Mamba in two sentences.** A state-space model keeps a small hidden state, updated each packet as
`state = A·state + B·input` and read out with `output = C·state`. In Mamba, A, B and C depend on the current
input (it is "selective"), so the model can decide per packet what to remember and what to forget. The
state has a fixed size, so the memory and cost per packet stay the same however long the flow runs. This is
what makes it suitable for a switch or a Raspberry Pi. Our teacher is a pure-PyTorch implementation with a
sequential scan over the 64 packets: correct and simple, slower than the fused CUDA kernel, but our
sequences are short.

**Two heads per model.** Each model outputs, after each packet t:

* `logits_t`, the class scores;
* `p_halt_t`, the probability that the current prediction is final, so the device can stop processing
  the flow.

## 4. The training loop, step by step

Read: `spiky/train/train_teacher.py` (shared by the teacher and the neural baselines),
`spiky/train/losses.py`, `configs/train/baseline.yaml`.

For each batch of 256 flows:

1. **Forward pass** over all packets of all flows (padded to the longest flow; a mask marks the real packets).
2. **Classification loss: per-packet cross-entropy.** Every packet's prediction is scored against the flow's
   label, because we want a correct answer as early as possible, not only at the end. Later packets
   get a little more weight (`w_t` grows linearly from 1 to 1.5 over the flow, `time_weight_growth: 0.5`),
   because the model has seen more by then.
3. **Class weights.** Even after capping, normal traffic outnumbers rare attacks by up to 300:1. Each class's
   loss is multiplied by `(1 / count)^0.5`, normalised to mean 1 (`class_weight_power: 0.5`). The full inverse
   (power 1) would over-correct and make the model predict rare classes everywhere; the square root is a
   standard middle ground.
4. **Halting loss.** The target for `p_halt_t` is 1 if the prediction at packet t is correct *and stays correct
   for every later packet*, otherwise 0. It is computed from the model's own current predictions. Binary
   cross-entropy pulls `p_halt` toward that target, weighted by 0.1 (`lambda_halt`) so it does not disturb the
   classifier. (This is the idea of adaptive computation time, Graves 2016, adapted to classification.)
5. **Update.** AdamW (Adam with decoupled weight decay 0.01), gradient norm clipped to 1.0. The learning
   rate follows a **one-cycle** schedule: it rises for the first 10% of steps to the peak 2e-3, then
   anneals to near zero. This trains small models fast and stably.

After each epoch the model is evaluated on **val**, and the epoch with the best val macro-F1 is kept
(`best.pt`). The test split is evaluated once, with that checkpoint, at the end, so test numbers are never
used to choose anything. Training runs 20 epochs in FP32 (no mixed precision: the models are small, and
FP32 keeps the teacher a clean reference for the integer student).

`xgboost_prefix` has its own fit: up to 400 boosting rounds per k, stopped early on val macro-F1, with the
same class weights as sample weights.

## 5. How the GPUs are used

Read: `scripts/kaggle/run_batch.py`, guide 08.

**Hardware.** A Kaggle GPU session ("GPU T4 x2") has two NVIDIA T4s (16 GB each), 4 CPU cores and about
29 GB of RAM. It runs for up to 12 hours, and the free quota is about 30 GPU-hours a week.

**What is on the GPU.** The model, its optimizer state and one batch. They are tiny: measured on this
laptop's GPU, peak GPU memory is 44–82 MB for the baselines and 332 MB for the Mamba teacher (its scan
stores 64 steps of state for the backward pass). A T4 is therefore far from full, and the limit is time,
not memory.

**What is in RAM.** Each split is loaded whole into RAM once (TON_IoT train ≈ 2.5 GB, all three splits ≈ 5 GB),
and batches are cut from it on the CPU (about 6 ms per batch) and copied to the GPU.

**One job per GPU, from one queue.** Running two jobs on one GPU would make both slower. So the batch runner
gives each GPU its own worker process (`CUDA_VISIBLE_DEVICES=0` and `=1`). The two workers pull jobs from a
shared queue, longest job first, so both GPUs stay busy until the end. One job is one (model, dataset, label
set, seed).

**Speed** (training step, batch 256, measured on this laptop's T1000; a T4 is somewhat faster):

| model | ms per training step | TON_IoT epoch (1,488 steps + val) |
|---|---:|---:|
| cnn_lstm | 16 | ~0.5 min |
| transformer | 26 | ~0.8 min |
| snn | 86 | ~2.7 min |
| mamba_teacher / fixed_k | 112 | ~3.1 min |

With 20 epochs, the slowest job (the teacher on TON_IoT) takes about an hour. The first batch, seed 0 with
6 models × 2 datasets × 2 label sets = 24 jobs, needs about 9–10 GPU-hours in total, or about 5 hours of
wall time on two GPUs. That fits one session. Seeds 1–4 come later as separate sessions.

**Why the code goes to Kaggle as a dataset.** The GitHub repository is private, and we do not put a GitHub
token on Kaggle. `scripts/kaggle/prepare.py` packs the committed code (with its commit id) into a private
Kaggle dataset `spiky-code`. The kernel unpacks it, links the shard dataset, and runs the batch. Every
`result.json` records the commit it came from.

## 6. What comes out, and how to read it

Read: guide 04, `spiky/eval/harness.py`, `spiky/baselines/results.py`.

Each job writes `runs/baselines[_shared]/<dataset>/<model>/seed0/`: `best.pt`, the per-epoch log
`metrics.csv`, `eval_val.json`, `eval_test.json` and a short `result.json`. The batch then writes
`results.md` tables over all runs. The metrics:

* **Macro-F1** is the main number. F1 per class (the harmonic mean of precision and recall), averaged over the
  classes so that every class counts equally, so a rare attack counts as much as normal traffic. Accuracy
  would hide a model that ignores rare attacks. Classes absent from both the truth and the predictions of a
  split are not averaged in (ADR 0008).
* **Weighted macro-F1** is the same, with flows weighted to the real-world class mix (section 2).
* **Macro-F1@k** is the macro-F1 using the prediction after packet k (k = 1, 2, 4, …, 64). It shows how early a
  model knows. A good detector is high already at k = 2–4.
* **Halting (τ sweep).** The model stops at the first packet where `p_halt ≥ τ`. For each τ the table reports
  macro-F1 at the stopping point and the mean number of packets read. Fewer packets for the same F1 means
  earlier blocking and less energy.
* **AUPRC** is the area under the precision–recall curve per class. It is threshold-free, which helps for rare
  attacks.
* **Cross-dataset (`cross_<dataset>`, shared-label runs only).** The model trained on dataset A's shared
  labels is scored on dataset B's test split. B's header is re-scaled with A's training statistics, as a
  deployed detector would do, and only the classes A was trained on are scored.

**How the baselines set the benchmark.** For each dataset and metric, the best baseline is the bar.
The spiking Mamba has to meet four conditions:

1. *Accuracy:* macro-F1 within a small margin of the teacher and at least as good as the best baseline.
2. *Earliness:* the same F1 at fewer packets (F1@k, halting) than the baselines.
3. *Energy:* far fewer operations per packet (guide 05). The SNN baseline shows how much of this comes from
   spikes alone.
4. *Unseen networks:* a cross-dataset macro-F1 above the baselines'. This is the number a customer
   cares about.

When two models are close, look at the 5-seed mean ± std and the paired test in the tables before calling
one better. Seed 0 alone shows the ranking, not its significance.

## 7. Further reading

* Gu, Dao. *Mamba: Linear-Time Sequence Modeling with Selective State Spaces* (2023): the selective
  state-space model behind the teacher.
* Neftci, Mostafa, Zenke. *Surrogate Gradient Learning in Spiking Neural Networks*, IEEE Signal Processing
  Magazine (2019): how spiking networks are trained with backpropagation.
* Graves. *Adaptive Computation Time for Recurrent Neural Networks* (2016): the idea behind the halting
  head.
* Hinton, Vinyals, Dean. *Distilling the Knowledge in a Neural Network* (2015): teacher → student.
* Loshchilov, Hutter. *Decoupled Weight Decay Regularization* (ICLR 2019): AdamW. Smith, Topin.
  *Super-Convergence* (2019): the one-cycle schedule.
* Sommer, Paxson. *Outside the Closed World: On Using Machine Learning for Network Intrusion Detection*,
  IEEE S&P (2010); Arp et al. *Dos and Don'ts of Machine Learning in Computer Security*, USENIX Security
  (2022). Why shortcuts, leaky splits and the wrong metric make NIDS results look better than they are.
  These are the pitfalls sections 2 and 6 are built to avoid.
