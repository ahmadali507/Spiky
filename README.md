<p align="center">
  <img src="docs/assets/hero.svg" alt="Spiky: Spiking Mamba for streaming network intrusion detection. A packet stream arrives, neurons spike, and an alert fires once the halting head is confident." width="100%">
</p>

<p align="center">
  <a href="https://github.com/ahmadali507/Spiky/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/ahmadali507/Spiky/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="PyTorch 2.11, CUDA 12.8" src="https://img.shields.io/badge/PyTorch-2.11%20%C2%B7%20CUDA%2012.8-EE4C2C?style=flat-square&logo=pytorch&logoColor=white">
  <img alt="Lint: ruff" src="https://img.shields.io/badge/lint-ruff-261230?style=flat-square&logo=ruff&logoColor=D7FF64">
  <img alt="Tests: pytest" src="https://img.shields.io/badge/tests-pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-fbbf24?style=flat-square">
</p>

<p align="center">
  <img alt="selective SSM" src="https://img.shields.io/badge/selective-SSM-22d3ee?style=flat-square">
  <img alt="shift-leak integer state" src="https://img.shields.io/badge/shift--leak-integer%20state-f472b6?style=flat-square">
  <img alt="per-packet early exit" src="https://img.shields.io/badge/per--packet-early%20exit-fbbf24?style=flat-square">
  <img alt="per-flow energy" src="https://img.shields.io/badge/per--flow-energy%20accounting-34d399?style=flat-square">
  <img alt="Raspberry Pi" src="https://img.shields.io/badge/deploys%20to-Raspberry%20Pi-C51A4A?style=flat-square&logo=raspberrypi&logoColor=white">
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

<p align="center">
  <img src="docs/assets/shift_leak.svg" alt="Memory retained over 64 packets for the corrected leak, beta = 1 - 2^-k, which spans 0.5 to 0.996, against the naive shift alone, beta = 2^-k, which forgets everything within three packets." width="100%">
</p>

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

<p align="center">
  <img src="docs/assets/halting.svg" alt="Per-packet class predictions along a 24-packet flow and the halting probability rising above the threshold at packet 11, where the alert fires." width="100%">
</p>

## What is new

The claim is the **combination**, measured honestly, on a problem where it matters:

| Ingredient | What Spiky does | Closest prior work and how it differs |
|---|---|---|
| ![](https://img.shields.io/badge/-spiking%20%2B%20selective%20SSM-22d3ee?style=flat-square) | Input-dependent $\Delta_t, B_t, C_t$ drive an integer shift-leak state with exactly the teacher's shape | NeuronSpark (selective PLIF, language); SpikingSSMs and SPikE-SSM are non-selective S4D; SpikeMamba targets biosignals |
| ![](https://img.shields.io/badge/-per--packet%20adaptive%20early%20exit-fbbf24?style=flat-square) | Halting head trained to predict "the answer is correct and stays correct"; threshold sweep gives accuracy vs packets-to-alert | MambaNetBurst reads a fixed first-N-packet window; ACT-style ponder costs are unstable |
| ![](https://img.shields.io/badge/-hybrid%20spike%20encoder-a78bfa?style=flat-square) | Absolute level spikes on packet 1, signed delta spikes afterwards, an arrival spike, native bit spikes for flags and masked raw bytes | Rate or delta coding alone: the first misses nothing but costs everything, the second is blind to floods |
| ![](https://img.shields.io/badge/-state--aligned%20distillation-f472b6?style=flat-square) | FP32 Mamba teacher online in the batch; standardized states aligned on three layers | SpikingMamba aligns hidden states for language models with a reset-based neuron |
| ![](https://img.shields.io/badge/-honest%20efficiency%20accounting-34d399?style=flat-square) | Spike rates and synaptic operations measured **per flow** so sparsity and halting interact; two energy conventions (FP32 and INT8-with-32-bit-accumulate); Raspberry Pi latency and RAM | Most SNN papers report one convention and dataset-averaged rates |

What Spiky does **not** claim: to be the first selective spiking SSM (NeuronSpark exists), the
first raw-byte traffic model (MambaNetBurst exists), or the first spiking SSM with a parallel
integer scan (Delta-SSM exists). It is the first to put selectivity, spikes and per-packet early
exit together for detection, and to measure what that buys.

## The block

<p align="center">
  <img src="docs/assets/block.svg" alt="The Spiking Mamba block: packet features enter the hybrid spike encoder; spikes pass through in_proj, a causal convolution and a LIF neuron into the shift-leak scan, whose per-packet shift k_t comes from an 8-bit selectivity generator; the readout applies C_t, an output LIF with soft reset and the gate, and feeds the class logits and the halting head." width="100%">
</p>

Three choices keep the state faithful to the teacher so that alignment is well defined: the
leak is close to one, the integrator has the teacher's exact shape, and the spiking threshold
and reset sit on the block **output**, not on the state.

<details>
<summary>Text version of the block</summary>

```
 packet t ─┬─ header (19 features, normalized) ─┐
           │                                    ├─► HYBRID SPIKE ENCODER ─► s_t ∈ {-1,0,1}^563
           └─ masked bytes (64 × 8 bit-planes) ─┘      levels@t=1 · deltas (learned θ) · arrival · bits
                                                                │
                      ┌─────────────────────────────────────────┤  spikes in, ACs only
                      │  in_proj (x, gate)  →  causal conv k=4  →  LIF                 │
                      │                                            │                   │
                      │  ┌── 8-bit selectivity generator  Δ_t, B_t, C_t  (the only MACs)
                      │  │                                         │
                      │  ▼                                         ▼
                      │  SHIFT-LEAK SCAN   u ← u − (u ≫ k_t) + Δ_t B_t ⊙ s_t      INT16 state, d_inner × d_state
                      │                                            │
                      │  y_t = C_t·u_t + D·s_t  →  output LIF (soft reset)  ⊙  gate spikes  →  out_proj
                      └─────────────────────────────────────────┬──┘
                                                                │  × 4 layers, d_model 64, ~130K params
                                        READOUT  ŷ_t  ──────────┴──────  HALTING HEAD  p_halt(t)
                                                   alert at the first t with p_halt > τ, or at flow end
```

</details>

## How it is trained

A conventional FP32 Mamba of the same shape is trained first. It is the anchor for the
selectivity question, and it stays online in every student batch as the distillation teacher.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#111a33', 'primaryTextColor': '#e2e8f0', 'primaryBorderColor': '#64748b', 'lineColor': '#94a3b8', 'secondaryColor': '#0b1020', 'tertiaryColor': '#0b1020', 'fontFamily': 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', 'fontSize': '13px'}}}%%
flowchart LR
    T["<b>FP32 Mamba teacher</b><br/>same shape, same splits<br/>forward == step, states per layer"]
    S1["<b>Stage 1 · standalone</b><br/>per-packet CE at every t<br/>surrogate gradients, no distillation<br/><i>gate: 2–50% spike rate, F1 within 5 pts</i>"]
    S2["<b>Stage 2 · distillation</b><br/>KL to the teacher + aligned states<br/>+ halting BCE + sparsity<br/><i>λ tuned in that order</i>"]
    S3["<b>Stage 3 · 8-bit QAT</b><br/>fake-quant weights and activations<br/>INT16 states, k_t lookup<br/><i>gate: integer-only step, ≤ 0.5 pt drop</i>"]
    E["<b>What it buys</b><br/>per-flow spikes, SOPs, MACs<br/>energy under two conventions<br/>ms / packet on a Raspberry Pi core"]
    T -- "online in every batch" --> S2
    S1 --> S2 --> S3 --> E
    classDef teacher fill:#1b1f3f,stroke:#a78bfa,color:#e2e8f0,stroke-width:2px
    classDef s1 fill:#0e2a30,stroke:#22d3ee,color:#e2e8f0,stroke-width:2px
    classDef s2 fill:#331a2e,stroke:#f472b6,color:#e2e8f0,stroke-width:2px
    classDef s3 fill:#332a12,stroke:#fbbf24,color:#e2e8f0,stroke-width:2px
    classDef out fill:#0f2e24,stroke:#34d399,color:#e2e8f0,stroke-width:2px
    class T teacher
    class S1 s1
    class S2 s2
    class S3 s3
    class E out
```

The halting target is not a ponder cost. At every packet the head learns to predict whether the
current prediction is correct **and stays correct for the rest of the flow**, from a detached
view of the logits, their margin and the packet index. A threshold on that probability then
trades accuracy against packets-to-alert, and the whole curve is reported.

## Questions the experiments answer

| | Question | Experiment |
|---|---|---|
| ![RQ1](https://img.shields.io/badge/RQ1-selectivity-22d3ee?style=for-the-badge) | Does selectivity survive spiking? | Spiking Mamba vs a non-selective spiking SSM of identical size (same code path, $\Delta, B, C$ frozen) vs conventional Mamba. 5 seeds, paired tests. |
| ![RQ2](https://img.shields.io/badge/RQ2-earliness-fbbf24?style=for-the-badge) | How early can it decide? | Macro-F1 after $k = 1, 2, 4, 8, 16, 32, 64$ packets, by flow-length bucket; halting-threshold sweep giving accuracy vs mean packets-to-alert; comparison with every fixed first-$k$ window. |
| ![RQ3](https://img.shields.io/badge/RQ3-efficiency-34d399?style=for-the-badge) | What do sparsity and halting save? | Per-flow spike rates, SOPs and MACs from forward hooks; energy under both conventions; ms per packet, throughput, peak RAM on one Raspberry Pi core; an integer-only operator audit of the exported step. |
| ![RQ4](https://img.shields.io/badge/RQ4-generalization-a78bfa?style=for-the-badge) | Does it generalize? | Leave-one-family-out zero-day detection with a benign-calibrated threshold; train on one dataset, test on the other two through a shared six-class taxonomy. |

Hypotheses are stated with the test that could falsify them, and a failed one is reported, not
hidden. Headline efficiency is against an **INT8** conventional Mamba, because the 8 to 15×
figure against FP32 follows from the energy constants alone.

## Data

<p>
  <img alt="CIC-IoT2023" src="https://img.shields.io/badge/CIC--IoT2023-primary%20%C2%B7%20105%20devices%20%C2%B7%2033%20attacks-22d3ee?style=flat-square">
  <img alt="TON_IoT" src="https://img.shields.io/badge/TON__IoT-9%20attack%20types-f472b6?style=flat-square">
  <img alt="Edge-IIoTset" src="https://img.shields.io/badge/Edge--IIoTset-14%20attacks%20%C2%B7%205%20groups-fbbf24?style=flat-square">
  <img alt="shared taxonomy" src="https://img.shields.io/badge/shared%20taxonomy-6%20classes-34d399?style=flat-square">
</p>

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

## Repository

```
spiky/models/mamba/teacher.py      pure-PyTorch Mamba: the FP32 teacher and RQ1 anchor, forward == step, per-layer states
spiky/models/spiking/shift_leak.py the corrected multiplier-free scan with a straight-through k_t
spiky/models/spiking/encoder.py    hybrid spike encoder
spiky/models/spiking/neurons.py    soft-reset LIF, ATan surrogate
spiky/models/base.py               the model contract every model implements: forward(batch), step(packet, state)
spiky/models/heads.py              per-packet readout and the halting head
spiky/metrics/spikes.py            per-flow spike accounting through hooks
spiky/data/contract.py             the tensor schema and feature specification
spiky/data/synthetic.py            the probe set
docs/plan/                         the full research plan
docs/contracts/, docs/decisions/   frozen interfaces and the reasoning behind non-obvious choices
docs/assets/                       the figures on this page, plain animated SVG
```

Every model, including the baselines, speaks the same two methods, `forward(batch)` for training
and `step(packet, state)` for inference, so the evaluation harness, the energy counter and the
ONNX export never know which model they are holding.

## Standing on

Gu & Dao, *Mamba* (2023) · Lee et al., *SpikeMamba*, MICCAI 2026 · Huang et al., *SpikingMamba*,
TMLR 2026 · Tang, *NeuronSpark*, arXiv 2603.16148 · Shen et al., *SpikingSSMs*, AAAI 2025 ·
Zhong et al., *SPikE-SSM*, IEEE TCDS 2026 · Meyer et al., diagonal SSMs on Loihi 2, NeurIPS 2024
workshop · Seghairi, Neftci & Bouhadjar, *Delta-SSM*, NeurIPS 2026 workshop · Horowitz, ISSCC 2014
(energy constants) · Neto et al., *CIC-IoT2023* · Moustafa, *TON_IoT* · Ferrag et al., *Edge-IIoTset*.
