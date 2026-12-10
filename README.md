<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <img src="docs/assets/banner-light.svg" alt="Spiky: Spiking Mamba for streaming network intrusion detection" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/ahmadali507/Spiky/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/ahmadali507/Spiky/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-555?style=flat-square">
  <img alt="PyTorch 2.11" src="https://img.shields.io/badge/pytorch-2.11-555?style=flat-square">
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-555?style=flat-square">
</p>

<p align="center">
A selective state-space model that computes with spikes, decides per packet,<br>
and keeps a quiet connection from costing anything at all.
</p>

---

## The idea in one equation

Mamba's power comes from a state that is updated with an input-dependent decay:

$$h_t = \bar A_t \odot h_{t-1} + \bar B_t x_t, \qquad \bar A_t = \exp(\Delta_t A)$$

A leaky integrate-and-fire neuron's membrane is updated the same way, with a fixed leak:

$$u_t = \beta\, u_{t-1} + I_t$$

Put $\beta$ in the role of $\bar A_t$ and the selective state *is* a leaky integrator. That bridge is
old; what has been missing is a way to cross it on neuromorphic terms, where there are no
multipliers and the decay must be close to one for memory to last. Spiky's state update is

$$u_t = u_{t-1} - \big(u_{t-1} \gg k_t\big) + \Delta_t B_t \odot s_t, \qquad k_t = \mathrm{clamp}\!\big(\mathrm{round}(-\log_2(1 - e^{\Delta_t A})),\,1,\,8\big)$$

One subtraction and one shift. The effective decay is $\beta_t = 1 - 2^{-k_t} \in \{0.5, 0.75, \dots, 0.996\}$:
memory from about 2 packets to about 256, **chosen per packet from the input**. The selectivity
that makes Mamba Mamba survives, in integers, with no multiplies on the state path.

> The obvious alternative, $u \gg k$ alone, gives $\beta \le 0.5$ and forgets everything within
> two or three packets. A model built on it would be no better than a non-selective one. The
> difference is one subtraction, and [a unit test pins it down forever](tests/test_shift_leak.py).

## Why intrusion detection, and why streaming

Almost every published deep intrusion detector classifies a *flow* after it has ended, from
summary statistics computed over the whole thing. The attack is over by the time the alarm
fires. Packet streams are the natural input for a detector that should act while a connection
is still alive: they are long, sparse, bursty, and mostly uneventful, which is exactly the
regime where spikes pay off and where a state-space model's $O(1)$ per-flow memory beats
attention's $O(L)$.

Spiky reads a flow one packet at a time, emits class logits after **every** packet, and carries
a halting head that says when the current answer is final. A benign keep-alive that sends the
same two bytes every 30 seconds produces almost no spikes and is dismissed early. A port scan
is caught on its changes. A SYN flood is caught on its first and only packet.

## What is new

The claim is the **combination**, measured honestly, on a problem where it matters:

| Ingredient | What Spiky does | Closest prior work and how it differs |
|---|---|---|
| Spiking + *selective* SSM | Input-dependent $\Delta_t, B_t, C_t$ drive an integer shift-leak state with exactly the teacher's shape | NeuronSpark (selective PLIF, language); SpikingSSMs and SPikE-SSM are non-selective S4D; SpikeMamba targets biosignals |
| Per-packet adaptive early exit | Halting head trained to predict "the answer is correct and stays correct"; threshold sweep gives accuracy vs packets-to-alert | MambaNetBurst reads a fixed first-N-packet window; ACT-style ponder costs are unstable |
| Hybrid spike encoder for packets | Absolute level spikes on packet 1, signed delta spikes afterwards, an arrival spike, native bit spikes for flags and masked raw bytes | Rate or delta coding alone: the first misses nothing but costs everything, the second is blind to floods |
| State-aligned distillation | FP32 Mamba teacher online in the batch; standardized states aligned on three layers | SpikingMamba aligns hidden states for language models with a reset-based neuron |
| Honest efficiency accounting | Spike rates and synaptic operations measured **per flow** so sparsity and halting interact; two energy conventions (FP32 and INT8-with-32-bit-accumulate); Raspberry Pi latency and RAM | Most SNN papers report one convention and dataset-averaged rates |

What Spiky does **not** claim: to be the first selective spiking SSM (NeuronSpark exists), the
first raw-byte traffic model (MambaNetBurst exists), or the first spiking SSM with a parallel
integer scan (Delta-SSM exists). It is the first to put selectivity, spikes and per-packet early
exit together for detection, and to measure what that buys.

## One packet through the model

The whole model is a state machine driven by packet arrivals. Each packet is encoded into
spikes, passes through four Spiking Mamba blocks, and produces class logits and a halting
probability; the flow ends with an alert when that probability crosses $\tau$, or when the
flow itself ends. The UML state diagram below is the per-packet step.

```mermaid
stateDiagram-v2
    direction TB
    [*] --> Encode : packet t
    Encode : Hybrid spike encoder
    Encode : levels at t = 1, signed deltas, arrival, bit-planes
    Encode : s_t, 563 ternary spike channels
    Encode --> Block
    state "Spiking Mamba block, repeated 4 times" as Block {
        direction TB
        state fork1 <<fork>>
        [*] --> fork1
        fork1 --> Conv
        fork1 --> Sel
        Conv : in_proj, causal conv (k = 4), LIF
        Conv : x spikes and gate spikes, accumulates only
        Sel : Selectivity generator, 8-bit
        Sel : Δ_t, B_t, C_t and the shift k_t (the only multiplies)
        state join1 <<join>>
        Conv --> join1
        Sel --> join1
        join1 --> Scan
        Scan : Shift-leak scan, INT16 state
        Scan : u ← u − (u ≫ k_t) + Δ_t B_t ⊙ s_t
        Scan --> Readout
        Readout : y_t = C_t·u_t + D·s_t
        Readout : output LIF (soft reset) ⊙ gate, out_proj
        Readout --> [*]
    }
    Block --> Logits
    Block --> Halt
    Logits : Class logits ŷ_t
    Halt : Halting head p_halt(t)
    state decide <<choice>>
    Halt --> decide
    decide --> [*] : p_halt > τ, alert
    decide --> Encode : otherwise, next packet
```

Three choices keep the state faithful to the teacher so that alignment is well defined: the
leak is close to one, the integrator has the teacher's exact shape, and the spiking threshold
and reset sit on the block **output**, not on the state. The block has about 130K parameters at
$d_{\text{model}} = 64$.

## How it is trained

A conventional FP32 Mamba of the same shape is trained first. It is the anchor for the
selectivity question and stays online in every student batch as the distillation teacher.
The student then goes through three stages, each with a gate it must pass:

1. **Standalone.** Per-packet cross-entropy at every $t$ with surrogate gradients and no
   distillation. Gate: spike rates per layer between 2% and 50%, macro-F1 within 5 points of
   the teacher.
2. **Distillation, halting and sparsity.** KL to the teacher's per-packet distribution,
   standardized states aligned on three layers, the halting loss, and a mean-spike-rate penalty,
   with the weights tuned on validation in that order.
3. **8-bit quantization-aware training.** Fake-quantized weights and activations, INT16 states
   and a lookup for $k_t$. Gate: the exported step contains no exp, SiLU or softplus, and
   macro-F1 drops by at most 0.5 points.

The halting target is not a ponder cost. At every packet the head learns to predict whether the
current prediction is correct **and stays correct for the rest of the flow**, from a detached
view of the logits, their margin and the packet index. A threshold on that probability then
trades accuracy against packets-to-alert, and the whole curve is reported.

## Questions the experiments answer

| | Question | Experiment |
|---|---|---|
| **RQ1** | Does selectivity survive spiking? | Spiking Mamba vs a non-selective spiking SSM of identical size (same code path, $\Delta, B, C$ frozen) vs conventional Mamba. 5 seeds, paired tests. |
| **RQ2** | How early can it decide? | Macro-F1 after $k = 1, 2, 4, 8, 16, 32, 64$ packets, by flow-length bucket; halting-threshold sweep giving accuracy vs mean packets-to-alert; comparison with every fixed first-$k$ window. |
| **RQ3** | What do sparsity and halting save? | Per-flow spike rates, SOPs and MACs from forward hooks; energy under both conventions; ms per packet, throughput, peak RAM on one Raspberry Pi core; an integer-only operator audit of the exported step. |
| **RQ4** | Does it generalize? | Leave-one-family-out zero-day detection with a benign-calibrated threshold; train on one dataset, test on the other two through a shared six-class taxonomy. |

Hypotheses are stated with the test that could falsify them, and a failed one is reported, not
hidden. Headline efficiency is against an **INT8** conventional Mamba, because the 8 to 15×
figure against FP32 follows from the energy constants alone.

## Data

Packet sequences, not flow CSVs, from the raw PCAPs of three IoT testbeds:

* **CIC-IoT2023** (primary): 105 devices, 33 attacks in 7 categories, about 548 GB of captures
* **TON_IoT**: IoT/IIoT network traffic with nine attack types, labels joined from the official CSV
* **Edge-IIoTset**: a seven-layer IIoT testbed with 14 attacks in 5 groups

Every packet becomes 19 header features and 64 masked bytes from the start of the IP or ARP
header. Addresses, ports as numbers, IP IDs, sequence numbers, checksums and timestamps never
reach the model; they identify lab hosts, not behaviour. Flows are closed on FIN/RST, after
120 s idle, or at 64 packets, and one-packet flows are kept: a spoofed flood *is* a one-packet
flow. Splits are time-blocked inside every capture, de-duplicated and capped per class, because
a random split over near-identical attack runs is a leak. Labels in attack captures are assigned
only when an attacker host is an endpoint, and audited before any model is trained.

## Quick start

```bash
# Windows (PowerShell): Python 3.12 venv, PyTorch CUDA 12.8, editable install
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
# Linux / Raspberry Pi
bash scripts/setup_env.sh cpu          # or cu128

pytest -q                               # forward == step, the beta regression, encoder, contract
python scripts/make_synthetic.py        # 1,000-flow probe set, one class per design decision
python -m spiky.train.train_teacher configs/train/teacher_synthetic.yaml
```

The synthetic set is not meant to look like traffic. Each of its six classes is separable from
benign by exactly one thing the design must get right: the absolute levels of packet 1 (floods),
change across packets (scans), a token in the payload bytes (injection), a banner at packet 4 that
must be remembered for sixty more (brute force), replies without requests (ARP spoofing). A model
that fails one of them tells you which part of the design is broken before any real data is loaded.

## One contract for every model

Every model, including the baselines, implements the same abstract class: `forward(batch)` for
training and `step(packet, state)` for inference. The evaluation harness, the energy counter and
the ONNX export therefore never know which model they are holding, and the reference loop
`forward_by_steps` lets a test assert that the two paths agree to within $10^{-5}$.

```mermaid
classDiagram
    direction LR
    class StreamingModel {
        <<abstract>>
        +num_classes int
        +is_spiking bool
        +forward(batch Batch, return_states bool) ModelOutput
        +init_state(batch_size, device) State
        +step(packet Packet, state State) StepOutput
        +forward_by_steps(batch Batch) ModelOutput
        +spiking_modules() dict
    }
    class ModelOutput {
        +logits  B × L × C
        +p_halt  B × L
        +states  per layer, optional
    }
    class StepOutput {
        +logits  B × C
        +p_halt  B
        +state   opaque
    }
    class MambaTeacher {
        FP32, the RQ1 anchor
        and distillation teacher
    }
    class SpikingMamba {
        spikes in, shift-leak state,
        halting head
    }
    class NonSelectiveSpikingSSM {
        same code path,
        Δ B C frozen
    }
    class Baselines {
        GRU, Transformer, SNN,
        INT8 Mamba
    }
    StreamingModel <|-- MambaTeacher
    StreamingModel <|-- SpikingMamba
    StreamingModel <|-- NonSelectiveSpikingSSM
    StreamingModel <|-- Baselines
    StreamingModel ..> ModelOutput : forward
    StreamingModel ..> StepOutput : step
    EvalHarness ..> StreamingModel : k-sweep, τ-sweep
    EnergyCounter ..> StreamingModel : hooks, per flow
    OnnxExport ..> StreamingModel : step only
```

```
spiky/data/        contract, synthetic probe set, PCAP reader, flow builder, features, labels, splits, shards, taxonomy
spiky/models/      the model contract, embedding, heads, the FP32 Mamba teacher, the spiking encoder / neurons / scan
spiky/baselines/   model registry and the baseline models
spiky/train/       losses, halting targets, the shared training loop
spiky/metrics/     prefix metrics, halting sweeps, per-flow spike recording
spiky/eval/        evaluation harness, statistics, zero-day and cross-dataset protocols, tables
spiky/energy/      Horowitz constants, both accounting conventions, the MAC/SOP counter
spiky/deploy/      ONNX export of step(), integer-only audit, edge benchmark
scripts/<area>/    command-line entry points; configs/<area>/ their YAML
tests/             one file per area; pcap fixtures are generated in code
docs/plan/         the full research plan;  docs/contracts/ frozen interfaces;  docs/decisions/ ADRs
docs/guides/       one working guide per area
```

## Standing on

Gu & Dao, *Mamba* (2023) · Lee et al., *SpikeMamba*, MICCAI 2026 · Huang et al., *SpikingMamba*,
TMLR 2026 · Tang, *NeuronSpark*, arXiv 2603.16148 · Shen et al., *SpikingSSMs*, AAAI 2025 ·
Zhong et al., *SPikE-SSM*, IEEE TCDS 2026 · Meyer et al., diagonal SSMs on Loihi 2, NeurIPS 2024
workshop · Seghairi, Neftci & Bouhadjar, *Delta-SSM*, NeurIPS 2026 workshop · Horowitz, ISSCC 2014
(energy constants) · Neto et al., *CIC-IoT2023* · Moustafa, *TON_IoT* · Ferrag et al., *Edge-IIoTset*.
