# Spiky — Spiking Mamba for streaming network intrusion detection

Can a Mamba block stay *selective* while computing with spikes, and does that selectivity help
classify long, sparse packet streams **early**, at a fraction of the energy?

A selectivity-preserving spiking state-space model with a multiplier-free shift-leak scan, a
hybrid spike encoder for per-packet features and masked raw bytes, state-aligned distillation
from an FP32 Mamba teacher, and a per-packet halting head. Evaluated on CIC-IoT2023, TON_IoT
and Edge-IIoTset packet sequences against classical, deep, spiking and SSM baselines, with
measured spike rates, estimated energy and Raspberry Pi latency.

The full plan is [docs/plan/implementation_plan_v2.md](docs/plan/implementation_plan_v2.md)
(source: [docx](docs/plan/Spiking_Mamba_NIDS_Implementation_Plan_v2.docx)). Research questions:

| RQ | Question | Answered by |
|----|----------|-------------|
| RQ1 | Does selectivity survive spiking? | Spiking Mamba vs non-selective spiking SSM vs conventional Mamba, 5 seeds, paired tests |
| RQ2 | How early can it decide? | macro-F1 vs packets seen, halting-threshold sweep, fixed first-k windows |
| RQ3 | What do sparsity and halting save? | spike rates, SOPs/MACs, two energy accountings, Raspberry Pi latency and RAM |
| RQ4 | Does it generalize? | leave-one-family-out zero-day; cross-dataset with a shared six-class taxonomy |

## Setup

```powershell
# Windows (this machine): Python 3.12 venv, PyTorch cu128, package in editable mode
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
# Linux / Raspberry Pi / CI
bash scripts/setup_env.sh cpu      # or cu128
```

Then:

```bash
pytest -q                                      # unit tests (CPU, < 1 min)
python scripts/make_synthetic.py               # 1,000-flow probe set -> data/synthetic/
python -m spiky.train.train_teacher configs/train/teacher_synthetic.yaml   # ~1 min on a laptop GPU
```

## Layout

```
spiky/
  data/        contract.py (tensor schema, feature spec), dataset.py (npz loader), synthetic.py (probe set)
  models/      base.py (StreamingModel contract), embedding.py, heads.py (classifier + halting)
    mamba/     teacher.py  — pure-PyTorch Mamba teacher, forward == step, exposes per-layer states
    spiking/   encoder.py (hybrid spike encoder), neurons.py (LIF, ATan), shift_leak.py (corrected scan)
  metrics/     classification.py (k-sweep macro-F1), spikes.py (per-flow spike recorder)
  train/       losses.py, targets.py (halting target), train_teacher.py
  utils/       seed.py, config.py (YAML + dotlist overrides), logging.py (JSONL/CSV, optional W&B)
configs/       default.yaml, model/*.yaml, data/*.yaml, train/*.yaml
docs/          plan/, contracts/ (data + model contract), decisions/ (ADRs)
tests/         contract, synthetic, teacher, shift-leak, encoder
scripts/       setup_env.*, make_synthetic.py
data/          raw/ processed/ synthetic/  (git-ignored; 548 GB primary dataset lives outside git)
```

## Two-person split (plan Section 8)

| Person A — data, baselines, evaluation | Person B — teacher and Spiking Mamba |
|---|---|
| Data contract + synthetic file; downloads; PCAP parser; flow builder | Model contract, `forward`/`step` interface |
| Labelling (attacker-host rule) + audit; splits; de-dup; caps; taxonomy | Mamba teacher (synthetic → Edge-IIoTset → CIC) |
| XGBoost, CNN-LSTM, Transformer, standard SNN | Hybrid spike encoder; Spiking Mamba block; shift-leak scan |
| Eval harness, statistics, energy counter, Raspberry Pi | Non-selective control; fixed first-k; Stages 1–3; halting head; ablations |

Twice-weekly 20-minute sync on gates. Contracts freeze at **H0** (end of week 1).

## Status — week 1

- [x] Repo, environment, configs, seeding, logging, CI
- [x] Data contract v0.1 draft (B proposed; **A to freeze at H0**, see the 16-vs-19 feature note in [docs/contracts/data_contract.md](docs/contracts/data_contract.md))
- [x] Synthetic probe set in contract format, one class per critical plan fix
- [x] Model contract v0.1: `StreamingModel.forward` / `step`, spike hooks ([docs/contracts/model_contract.md](docs/contracts/model_contract.md))
- [x] Pure-PyTorch Mamba teacher (~130K block params), `forward == step` test, per-layer states, fixed first-k control
- [x] Hybrid spike encoder prototype (levels on packet 1, learned-θ deltas, arrival, bit-planes)
- [x] Corrected shift-leak scan `u ← u − (u >> k)` with STE and a regression test against the β = 2^-k form
- [x] Teacher trained on synthetic data (10 Dec): test macro-F1 1.00 full flow; 0.65 @1, 0.94 @4, 1.00 @8.
      Per class @k=1: dos_ddos 0.96, spoofing 0.92, recon 0.85, web_injection 0.00 (needs bytes, 0.96 @4),
      brute_force 0.60 (1.00 @8 once the banner is seen). Halting head is conservative at τ = 0.9
      (alerts at 20.6 of 22.5 packets on average) — target/λ_halt to tune in Stage 2.
- [ ] Week 2: teacher on Edge-IIoTset tensors (H1 from A); Spiking Mamba block v0 (float)
