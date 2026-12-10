<h1 align="center">Spiky</h1>
<p align="center"><b>Spiking Mamba for streaming network intrusion detection</b></p>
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

## The block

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

Three choices keep the state faithful to the teacher so that alignment is well defined: the
leak is close to one, the integrator has the teacher's exact shape, and the spiking threshold
and reset sit on the block **output**, not on the state.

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

pytest -q                               # 24 tests: forward == step, the beta regression, encoder, contract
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
