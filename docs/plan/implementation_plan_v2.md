Spiking Mamba for Streaming Network Intrusion Detection
Refined implementation plan and two-person work split
Version 2 · 9 December 2026 · references and dataset facts checked online on this date
# 0. Verdict on the original plan
The original plan is the right shape. It answers the central question and all four research questions from the literature review (RQ1 selectivity, RQ2 earliness, RQ3 energy, RQ4 generalization), it trains on packet sequences from the raw PCAPs rather than the saturated flow CSVs, and its baselines match the agreed list. It is not yet good to go: four problems would break results or invite rejection, and several facts are wrong. This version fixes them. The table lists every change; Sections 1 to 7 are the complete refined plan, and Section 8 splits it between two people.
| # | Problem in the original plan | Fix in this version | Severity |
| 1 | Bit-shift leak β = 2^-k gives decays of 0.5 or less, so the state forgets almost everything within 2 to 3 packets. Mamba’s long memory comes from decays close to 1. | Use u ← u − (u ≫ k), i.e. β = 1 − 2^-k ∈ {0.5, 0.75, …, 0.996}. Still multiplier-free (Section 3.4). | Critical |
| 2 | State alignment is not well defined: Mamba’s state is d_inner × d_state per layer, a LIF membrane is one value per channel, and soft reset makes the membrane differ from h even when inputs match. | Keep the selective state as a reset-free integer leaky integrator with exactly the teacher’s shape; put the spiking threshold on the block output. Align normalized states on three layers (Section 3.6). | Critical |
| 3 | A change-only encoder is blind to repetitive traffic (floods send near-identical packets) and the first packet has no predecessor. | Hybrid encoder: absolute level spikes on packet 1, delta spikes afterwards, plus an arrival spike and native bit spikes for flags and bytes (Section 3.1). | Critical |
| 4 | CIC-IoT2023 PCAPs are labelled per experiment: the whole capture of an attack run is labelled as that attack, so background device traffic inside it would be labelled as attack. | Label a flow as attack only if an attacker host is an endpoint; audit labels before training (Section 2.3). | Critical |
| 5 | Raw bytes are optional, but the project description asks for a token-free raw-byte model and the literature review’s design implications say the same. | Masked header and payload bytes become a core input; header-only and bytes-only are ablations. | High |
| 6 | Random 70/15/15 flow split leaks: flows from the same attack run are near-duplicates. | Time-blocked split inside every capture, de-duplication, per-class caps (Section 2.4). | High |
| 7 | Dropping flows with fewer than 2 packets removes most spoofed-source flood flows; earliness ratio ≤ 0.35 is impossible for 2-packet flows. | Keep 1-packet flows; report RQ2 by flow-length bucket; earliness ratio only on flows of 8+ packets. | High |
| 8 | TON_IoT attacker range given as 192.168.1.30–39. | The official page says 192.168.159.30–39. Better still, label by joining PCAP flows to the official network CSV. | Fact error |
| 9 | CIC-IoT2023 PCAP archive described as “tens of GB”. | The dataset paper gives about 548 GB of captured traffic. Plan downloads and storage accordingly. | Fact error |
| 10 | Energy accounting attributed to SpikeMamba as INT8. SpikeMamba’s code uses FP32 constants (E_MAC 4.6 pJ, E_AC 0.9 pJ). INT8 adds into a 32-bit accumulator cost 0.1 pJ, not 0.03 pJ. | Report two accountings (FP32 convention for comparability, INT8 with 32-bit accumulators as headline) and a memory-access estimate (Section 6). | High |
| 11 | Targets written as pass thresholds without statistics; some are unrealistic or trivially met (8–15× vs FP32 follows from the constants alone). | Targets restated as hypotheses with paired tests; headline energy claim is against INT8 Mamba (Section 5). | Medium |
| 12 | Per-flow RAM computed with d_model and INT8 membrane; Mamba’s inner width is 2 × d_model and a membrane needs 16 bits. | Recomputed: about 18 KB per flow (Section 6.2). Microcontroller deployment becomes optional; Raspberry Pi is the measured target. | Medium |
| 13 | Zero-day and cross-dataset protocols do not say how labels map or how the alarm threshold is set. | Leave-one-family-out with a benign-calibrated threshold; a six-class shared taxonomy (Sections 4.4 and 2.5). | Medium |
| 14 | Halting trained with an ACT ponder cost, which is often unstable. | Train the halting head to predict “the current answer is correct and stays correct”; sweep τ at test time (Section 3.7). | Medium |
| 15 | Closest prior art missing from the design: NeuronSpark (input-dependent spiking decay) and fixed first-N-packet Mamba (MambaNetBurst). | NeuronSpark’s selective PLIF code used as a reference; a fixed-window Mamba is added as an RQ2 baseline. | Medium |
# 1. Research goal and success criteria
Central question: can a Mamba block stay selective while computing with spikes, and does that selectivity help classify long, sparse packet streams early, at a fraction of the energy? It is answered through four research questions, each tied to a gap from the literature review (G1 post-flow detection, G2 selectivity never tested under spikes in streaming, G3 no Spiking + Mamba detector, G4 efficiency and generalization under-reported).
| RQ | Question | Gap | Experiment that answers it |
| RQ1 | Does selectivity survive spiking? | G2, G3 | Spiking Mamba vs non-selective spiking SSM of identical size vs conventional Mamba, same packet streams, 5 seeds, paired tests. |
| RQ2 | How early can it decide? | G1 | Macro-F1 vs packets seen (k = 1, 2, 4, 8, 16, 32, 64); halting threshold sweep giving accuracy vs mean packets-to-alert; comparison with fixed first-k windows. |
| RQ3 | What do sparsity and halting save? | G4 | Measured spike rates, synaptic operations (SOPs), MACs, estimated energy per flow, measured latency and memory on a Raspberry Pi core. |
| RQ4 | Does it generalize? | G4 | Leave-one-family-out zero-day detection; train on one dataset and test on the others with a shared taxonomy. |
Novelty claim to defend (from the verified literature review): the combination of spiking + selective SSM + per-packet adaptive early exit, with measured efficiency, applied to intrusion detection. Not “the first selective spiking SSM” (NeuronSpark exists) and not “raw bytes” alone (MambaNetBurst exists).
# 2. Datasets and the streaming data pipeline
## 2.1 Datasets (facts checked 9 Dec 2026)
| Dataset | Scope | Official source and layout | What to download |
| CIC-IoT2023 (primary) | 105 IoT devices; 33 attacks in 7 categories (DDoS, DoS, Recon, Web-based, Brute Force, Spoofing, Mirai) + Benign. Attacks launched mainly from 7 Raspberry Pis. Benign comes from a separate 16-hour capture. | unb.ca/cic/datasets/iotdataset-2023.html → download server cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/, folders PCAP, CSV, Example, Supplementary. About 548 GB of PCAP, split into 10 MB chunks. | Start with 3–5 PCAP chunks per attack class + benign (~20–40 GB). Expand only the classes that are short of flows. |
| TON_IoT (secondary) | IoT/IIoT telemetry, OS logs and network traffic. Network attacks: scanning, DoS, DDoS, ransomware, backdoor, injection, XSS, password, MITM + normal. | research.unsw.edu.au/projects/toniot-datasets, folders 1 Raw datasets (network: pcap, Zeek logs, CSV), 2 Processed, 3 Train_Test, 4 Description_stats, 5 SecurityEvents_GroundTruth. Attackers: Kali hosts 192.168.159.30–39. | Network PCAPs + processed network CSV (for labels). Ignore Windows/Linux host files: they are not network traffic. |
| Edge-IIoTset (secondary, first prototype) | 7-layer IoT/IIoT testbed; 14 attacks in 5 groups (DoS/DDoS, information gathering, MITM, injection, malware) + normal = 15 classes. | IEEE DataPort (zip 1.48 GB) or Kaggle mohamedamineferrag/edgeiiotset-cyber-security-dataset-of-iot-iiot. Normal traffic: 10 sensor folders, each .csv + .pcap. Attack traffic: per-attack CSV and PCAP folders. | Everything. The uncompressed size in the original plan (~12 GB) could not be confirmed; check after unzipping. |
## 2.2 Flow construction
- Parser: dpkt (the tool CIC itself used) streaming over each PCAP, or tshark -T fields for protocols dpkt mis-parses. Avoid scapy on large files; it is much slower. Run one process per PCAP chunk and write one Parquet file per chunk.
- Flow key: bidirectional 5-tuple (sorted endpoints + protocol). Close a flow on FIN/RST, after 120 s idle, or at L_max = 64 packets. Non-IP frames (ARP) are grouped by MAC pair so that ARP spoofing stays visible. Record each flow’s start time and capture file (needed for splits and labels, never fed to the model).
- Keep short flows. Spoofed-source floods create huge numbers of 1-packet flows. Keep them as L = 1 sequences; they are legitimate early-decision cases. Store the true flow length L_flow alongside the truncated sequence.
## 2.3 Label assignment for PCAP flows
This is the step most likely to silently ruin results, so it gets its own audit with a sign-off before any model is trained.
| Dataset | Labelling rule | Audit check |
| CIC-IoT2023 | Captures are labelled per experiment (whole capture = that attack). Identify attacker hosts per capture: the Raspberry Pi attackers by MAC/IP from the dataset’s device list, confirmed as the top talkers that are absent from the benign capture. A flow is labelled with the capture’s attack only if an attacker is an endpoint; other flows in attack captures are dropped (not relabelled benign, since their state is unknown). Benign flows come only from the benign capture. | Per-class flow counts vs the official CSV; manual inspection of 50 random flows per class; fraction of dropped flows per capture. |
| TON_IoT | Join each PCAP flow to the official processed network CSV on 5-tuple and time window (±1 s on start time); take its label and type. Fall back to the attacker range 192.168.159.30–39 plus the ground-truth event timestamps only when no CSV row matches. | Match rate (target &gt; 90% of flows); confusion between join label and IP-range label. |
| Edge-IIoTset | Normal PCAPs → normal. In attack PCAPs, derive the attacker IP(s) from ip.src_host in the matching attack CSV and label only flows involving them. | Same as CIC-IoT2023. |
## 2.4 Leakage-free splits and sampling
- Time-blocked split inside each capture: first 70% of the capture’s time span → train, next 15% → validation, last 15% → test. For classes with very few captures this keeps runs of near-identical flows on one side of the split. Report a random-flow split only as a sanity comparison.
- De-duplicate identical (packet sequence, label) pairs within train, and remove test sequences that also occur in train.
- Cap and weight: at most 50,000 training flows per fine class per dataset (floods have millions); keep all flows of rare classes; train with class-weighted loss. Validation and test keep natural proportions so macro-F1 is honest.
- Normalization statistics are fitted on the training split only, per dataset.
## 2.5 Per-packet input (identical schema on all three datasets)
Each packet t of a flow becomes two input groups. Addresses, MACs, absolute timestamps, ports used only as identifiers, IP ID, TCP sequence/acknowledgement numbers and checksums are removed or masked to zero, because they identify lab hosts rather than behaviour.
- Header features (16): packet length, log inter-arrival time, direction (+1/−1), IP header length, TTL, protocol one-hot (TCP/UDP/ICMP/ARP/other), TCP window, 6 TCP flags, payload length, destination-port class (well-known service bucket, not the raw number).
- Masked raw bytes (B = 64): the first 64 bytes from the start of the IP header (or ARP header), with the fields above zeroed, padded with zeros. Covers the transport header and the start of the payload, which is where SQLi, XSS and Modbus injection show.
- Shortcut-feature check: TTL and TCP window often identify testbed operating systems. Train once with and once without them; if the gap is large, drop them for RQ4.
Tensors are stored as (N_flows, 64, 16) float16 header features + (N_flows, 64, 64) uint8 bytes + length mask, in one .npz or Parquet shard per split.
### Shared taxonomy for cross-dataset tests
| Shared class | CIC-IoT2023 | TON_IoT | Edge-IIoTset |
| Benign | Benign | normal | Normal |
| DoS/DDoS (merged) | DDoS-*, DoS-* | dos, ddos | DDoS_UDP/ICMP/TCP_SYN/HTTP |
| Reconnaissance | Recon-* | scanning | Port_Scanning, OS_Fingerprinting, Vulnerability_scanner |
| Web / injection | SqlInjection, CommandInjection, XSS, Uploading, Backdoor_Malware, BrowserHijacking | injection, xss | SQL_injection, XSS, Uploading |
| Brute force / password | DictionaryBruteForce | password | Password |
| Spoofing / MITM | DNS_Spoofing, MITM-ArpSpoofing | mitm | MITM (ARP/DNS spoofing) |
| Excluded from transfer | Mirai-* | backdoor, ransomware | Backdoor, Ransomware |
DoS and DDoS are merged because a single flow cannot show how many sources an attack uses. Class names follow each dataset’s files; confirm the exact CIC-IoT2023 strings against its CSV label column during Phase 1.
# 3. The selectivity-preserving Spiking Mamba block
Reference Mamba step for one channel and state (Gu and Dao): Δ_t, B_t, C_t are computed from the input, then
h_t = Ā_t ⊙ h_{t−1} + B̄_t x_t,   Ā_t = exp(Δ_t A),   B̄_t = Δ_t B_t,   y_t = C_t h_t + D x_t
A leaky integrator u_t = β u_{t−1} + I_t has the same form with β in the role of Ā. That is the bridge, but it holds only if (a) the leak can be close to 1, (b) the integrator has the same shape as h, and (c) the reset does not disturb the state. The design below keeps all three.
## 3.1 Hybrid spike encoder
- Packet 1: each normalized header feature is thermometer-coded into 4 level spikes (absolute values must be visible, or a flood looks like silence).
- Packets t &gt; 1: delta spikes s = Θ(|x_t − x_{t−1}| − θ_enc)·sign(x_t − x_{t−1}) ∈ {−1, 0, +1} per feature, plus one arrival spike per packet so that timing and repetition stay visible.
- Binary fields are already spikes: TCP flags and the 8 bit-planes of each raw byte (64 bytes × 8 = 512 binary inputs) go in directly.
- θ_enc is learned per feature (initialized at 0.1 standard deviations). Report the encoder’s own spike rate; a near-zero rate on benign keep-alive flows is the intended “quiet connection costs nothing” effect.
## 3.2 Spike-driven projections
in_proj (to x and gate branches, width d_inner = 2·d_model) and a causal depthwise conv (k = 4) receive spikes, so W·s is a sum of selected weight columns: accumulates (ACs), no multiplies. A LIF layer after the conv re-spikes its output.
## 3.3 Selectivity generator (8-bit, the only multiplier path)
Δ_t, B_t, C_t come from 8-bit projections of the conv spikes. Softplus is replaced by a piecewise-linear function, e.g. clamp(x + 1, 0, Δ_max) on a ReLU; SiLU elsewhere by a hard-sigmoid-style approximation. These operations are counted as INT8 MACs in the energy model, not as SOPs.
## 3.4 Selective shift-leak scan (the corrected recurrence)
For each channel i and state n the student keeps an integer state u (INT16), the exact shape of the teacher’s h (d_inner × d_state per layer):
u_t = u_{t−1} − (u_{t−1} ≫ k_t) + Δ_t B_t ⊙ s_t,   k_t = clamp(round(−log₂(1 − exp(Δ_t A))), 1, 8)
This gives β_t = 1 − 2^(−k_t) ∈ {0.5, 0.75, …, 0.996}: memory from about 2 to about 256 packets, selected per packet from the input. The original form u ≫ k (β = 2^(−k) ≤ 0.5) cannot hold memory beyond a few packets and would make the selective model no better than the non-selective one. k_t uses a straight-through estimator in training; at inference it is a 256-entry lookup from the 8-bit Δ_t. Because L ≤ 64, the scan runs as a simple sequential loop in PyTorch; a parallel scan (SDN, Delta-SSM) is only needed if training is too slow.
## 3.5 Output spiking and gate
y_t = C_t·u_t + D·s_t (INT8 × INT16 MACs, charged as MACs) feeds an output LIF neuron with threshold V_th and soft reset (v ← v − V_th·spike), ATan surrogate gradient in SpikingJelly. The gate branch produces binary spikes g_t, applied as a mask (AND). out_proj acts on spikes (ACs). Optional 2-bit multi-level output spikes (as in SpikingMamba’s signed-integer neuron) if binary spikes lose too much accuracy in Stage 1.
Putting the threshold and reset on the output, not on the state, keeps u_t a faithful selective SSM state and makes state alignment well defined. A variant with reset on the state itself is kept as an ablation.
## 3.6 State-aligned distillation, well defined
L_state = Σ_{l∈{1, mid, last}} (1/L) Σ_t ‖ z(u_{l,t}) − z(h_{l,t}) ‖² / (d_inner · d_state)
z(·) standardizes each tensor per layer and channel (the integer student and float teacher differ in scale). Three layers, as SpikingMamba aligns first, middle and last layers. The teacher runs online in the same batch (it is about 130K parameters), so per-layer states never need to be stored on disk. λ_state is warmed up from 0 and halved if CE stalls.
## 3.7 Readout and halting head
At each packet, accumulated output spikes give class logits ŷ_t. A one-layer halting head reads [ŷ_t, spike-count summary, log t] and outputs p_halt(t). Its training target is 1 when argmax ŷ_t is correct and remains correct for the rest of the flow; loss is binary cross-entropy. At test time the model alerts (or commits to benign) at the first t with p_halt(t) &gt; τ, or at the end of the flow. Sweeping τ gives the RQ2 Pareto curve. This replaces the ACT ponder cost, which is harder to tune. A margin or entropy threshold on ŷ_t is reported as a training-free comparison.
## 3.8 Reference code to study
| Work (verified) | What to take | Code |
| SpikeMamba, Lee et al., MICCAI 2026, LNCS pp. 565–575 (ECG/EEG) | Spike-domain rewrite of the mamba_ssm module, LIF scan, state-dependent gate, energy script. | github.com/Brain-Inspired-Computing-Lab/SpikeMamba (Apache-2.0; README read) |
| SpikingMamba, Huang et al., TMLR 2026 | Distillation: KL on outputs + hidden-state alignment on 3 layers; signed-integer LIF; training-only gradient-smoothing path. | github.com/HuuYuLong/SpikingMamba (README read) |
| NeuronSpark, arXiv 2603.16148 (language) | Selective PLIF neuron with input-dependent decay, gain and threshold: the closest mechanism. | Hugging Face Brain2nd/NeuronSpark-0.9B, file atomic_ops/selective_plif.py |
| SpikingSSMs, Shen et al., AAAI 2025 | Non-selective spiking S4D layer for the RQ1 baseline; surrogate dynamic network for parallel training. | github.com/shenshuaijie/SDN (MIT) |
| SPikE-SSM, Zhong et al., IEEE TCDS 2026 | Second non-selective design for comparison. | No code link confirmed; not in the SDN repo. |
| SpikMamba (Chen et al., ACM MMAsia 2024, arXiv 2410.16746); Mamba-Spike (Qin &amp; Liu, CGI 2024, arXiv 2408.11823) | Spiking front-end ideas. | Papers only. |
| Meyer et al., NeurIPS 2024 workshop, arXiv 2409.15022 | Fixed-point diagonal SSM streaming on Loihi 2. | Paper. |
# 4. End-to-end implementation plan (14 weeks)
Twelve working weeks as in the original plan, plus two weeks for buffer and writing, which a two-person project with a 548 GB primary dataset needs. Week numbers below are the critical path; Section 8 shows who does what in parallel.
## Phase 0 — Contracts and setup (week 1)
- One git repo, one environment file (Python 3.11, PyTorch with CUDA, SpikingJelly, dpkt, polars, pyarrow, scikit-learn, xgboost, onnx, onnxruntime, torchinfo), Hydra or YAML configs, fixed seed handling, experiment logging (Weights &amp; Biases or MLflow).
- Data contract: tensor names, shapes, dtypes and label-map JSON, plus a 1,000-flow synthetic file in that format so modelling can start on day 1.
- Model contract: every model implements forward(batch) → logits per packet and step(packet, state) → (logits, state, p_halt); every spiking module exposes spike counts through a hook. The evaluation harness only talks to these two methods.
## Phase 1 — Data pipeline (weeks 1–4)
- Edge-IIoTset end to end first (weeks 1–2): parse, label, split, tensors. Gate: shapes correct, no NaNs, label audit signed off.
- TON_IoT network PCAPs with CSV-join labels (weeks 2–3).
- CIC-IoT2023 selected chunks with attacker-host labelling (weeks 2–4). Start the download in week 1; it is the longest lead item.
- Dataset report: flows per class, flow-length distribution per class (needed to interpret RQ2), dropped-flow fractions.
## Phase 2 — Baselines and Mamba teacher (weeks 2–5)
| Model | Purpose | Notes |
| XGBoost on prefix statistics | Strong classical anchor | Running statistics after k packets (k = 1…64) and on the full flow. |
| 1D-CNN + LSTM | Streaming deep baseline | Causal; prediction at every packet. |
| Causal Transformer | Attention baseline | 2 layers, d = 64, causal mask, KV cache at inference. |
| Standard SNN | Spiking without SSM | Recurrent LIF network (SpikingJelly), same encoder. |
| Non-selective spiking SSM | RQ1 control | Same code as Spiking Mamba with Δ, B, C fixed after training (time-invariant). Identical layers, widths and encoder. |
| Conventional Mamba FP32 (teacher) | RQ1 anchor, distillation teacher | Pure-PyTorch Mamba, n_layers = 4, d_model = 64, d_inner = 128, d_state = 16, ≈130K parameters. |
| Conventional Mamba INT8 | Fair RQ3 comparison | Post-training quantization, QAT if accuracy drops &gt; 1 point. |
| Fixed first-k Mamba | RQ2 control | The teacher read only at k = 5 packets (MambaNetBurst-style window), with no halting. |
All models get the same hyperparameter budget (20 trials of random search on the CIC-IoT2023 validation split) and the same splits.
## Phase 3 — Spiking Mamba training (weeks 4–8)
- Stage 1, standalone (weeks 4–5): per-packet CE at every t, surrogate gradients, no distillation. Gate: spike rates per layer stay between 2% and 50%; validation macro-F1 within 5 points of the teacher.
- Stage 2, distillation + halting + sparsity (weeks 5–7):
L = Σ_t w_t CE(ŷ_t, y) + λ_KD Σ_t KL(p_t^T ‖ p_t^S) + λ_state L_state + λ_halt BCE(p_halt, correct-and-stays) + λ_sparse · mean spike rate
w_t grows mildly with t so late packets still matter. Teacher-to-student KL direction as written (teacher distribution as target). Tune λ values on validation in that order: KD, state, halt, sparse.
- Stage 3, 8-bit QAT (weeks 7–8): 10–15 epochs of fake-quantization on weights and activations, INT16 states, k_t lookup. Gate: integer-only audit passes (no exp, SiLU or Softplus left in step) and macro-F1 drop ≤ 0.5 points vs Stage 2.
## Phase 4 — Core experiments, 5 seeds (weeks 8–10)
- RQ1: accuracy, macro-F1, per-class F1 and AUPRC, full flow, all models, all three datasets.
- RQ2: macro-F1 at k = 1, 2, 4, 8, 16, 32, 64 by flow-length bucket; τ sweep giving macro-F1 vs mean packets-to-alert (MPA); earliness ratio on flows of 8+ packets; fixed first-k Mamba for comparison.
- RQ3: forward hooks log per-layer spike rate R_l, SOPs, MACs and L_halt per test flow; energy from Section 6.
- RQ4 zero-day: leave-one-family-out on CIC-IoT2023 for Mirai, Web-based, Spoofing and Brute Force (each held out of train and validation). Score = 1 − p(benign); threshold set to 5% FPR on benign validation flows; report detection rate, AUPRC and FPR on the held-out family. Web-based and Brute Force are small classes: report flow counts and confidence intervals.
- RQ4 cross-dataset: train on each dataset’s shared-taxonomy version, test on the other two without retraining (6 pairs), macro-F1 over the shared classes, plus a 10%-target fine-tuning point (Zdornikov and Popov report 65% → 99% with this).
## Phase 5 — Ablations on CIC-IoT2023, 5 seeds (weeks 10–11)
| Ablation | Claim it tests |
| Selective vs fixed Δ, B, C (same as RQ1 control) | Selectivity is what helps |
| β = 1 − 2^-k vs β = 2^-k vs float β | The corrected shift-leak is needed and costs little |
| With / without state alignment; KD only | State-aligned distillation preserves selectivity |
| With / without halting head; margin threshold | Early exit trade-off |
| FP32 student vs INT8 QAT | Quantization cost |
| Header-only vs bytes-only vs both; with / without TTL and window | Input design and shortcut features |
| Reset on output vs reset on state | Design choice of Section 3.5 |
## Phase 6 — Edge measurement and figures (weeks 11–12)
Export the single-packet step to ONNX (INT8), run on a Raspberry Pi 4 or 5 with one thread pinned, measure ms per packet, packets per second, peak RAM and model file size; run the integer-only operator audit. A Cortex-M implementation is optional and only if time remains (it needs a hand-written C kernel).
## Weeks 13–14 — Buffer and paper
Re-runs for any failed gate, statistical tests, figures, and the paper. Writing starts in week 10 in parallel (Section 8).
# 5. Metrics and targets, restated as testable hypotheses
All numbers are 5-seed means ± standard deviation. A comparison “passes” when the difference has the stated sign and a paired test across seeds (paired t-test, with a bootstrap 95% CI over test flows as a check) gives p &lt; 0.05. A failed hypothesis is still a reportable result.
| RQ | Hypothesis / target | Comment on realism |
| RQ1 | H1a: Spiking Mamba within 1.0 point accuracy and 2.0 points macro-F1 of FP32 conventional Mamba. H1b: Spiking Mamba beats the non-selective spiking SSM on macro-F1, with the largest gains on multi-packet classes (Recon, Web, Brute Force). | Original target of ≤1.0 macro-F1 is ambitious: SpikingMamba’s gap was 4.78% before and 2.23% after RL on language. A 1.5–3 point gain over non-selective is a hypothesis, not a requirement. |
| RQ2 | H2a: ≥95% of full-flow macro-F1 within the first 8 packets. H2b: with halting, earliness ratio ≤ 0.35 on flows of 8+ packets at &lt; 0.5 point macro-F1 loss. H2c: halting beats every fixed first-k window at equal MPA. | Plausible: byte-level Mamba models reach high F1 from the first 4–5 packets. H2c is the cleanest evidence for adaptive exit. |
| RQ3 | H3a: mean spike rate ≤ 0.20. H3b: ≥ 3× lower INT8-accounted energy per flow than INT8 conventional Mamba (sparsity × halting). Also reported: ratio vs FP32 Mamba. | The 8–15× vs FP32 target follows mostly from the energy constants, so it is reported but not headlined. The INT8 comparison is the honest one. |
| RQ4 | H4a: cross-dataset macro-F1 ≥ conventional Mamba and Transformer. H4b (exploratory): zero-day detection rate at 5% FPR reported per held-out family; ≥ 85% is the aspiration. | Zero-day rates depend heavily on which family is held out; the 87.9% in the literature uses a different protocol and is not directly comparable. |
# 6. Energy and edge-feasibility evidence
## 6.1 Analytical energy (Horowitz, ISSCC 2014, 45 nm)
| Operation | Energy | Use |
| FP32 multiply / add | 3.7 pJ / 0.9 pJ (MAC 4.6 pJ) | FP32 convention used by Spike-Driven Transformer and SpikeMamba |
| INT8 multiply / add | 0.2 pJ / 0.03 pJ | INT8 arithmetic |
| INT32 add / multiply | 0.1 pJ / 3.1 pJ | Accumulation into a 32-bit register |
| 8 KB SRAM read (64-bit) / DRAM | ≈10 pJ / 1.3–2.6 nJ | Memory-access estimate |
Report two accountings so reviewers can compare with both SNN conventions:
- A. FP32 convention (comparable with Spike-Driven Transformer, NeurIPS 2023 / V2 ICLR 2024, and SpikeMamba): E = Σ MACs × 4.6 pJ + Σ SOPs × 0.9 pJ.
- B. INT8 headline: E_MAC,INT8 = 0.2 + 0.1 = 0.3 pJ (8-bit multiply, 32-bit accumulate), E_AC = 0.1 pJ (accumulate into 32-bit) for both the spiking student and the INT8 Mamba.
E_flow = Σ_{t=1}^{L_halt} [ Σ_{l∈spiking} R_{l,t} · FLOPs_l · E_AC + MACs_non-spiking · E_MAC ]
Non-spiking MACs include the encoder’s first layer, the Δ/B/C projections, Δ_t·B_t, C_t·u_t readout, and the halting head. Spike rates are measured per flow, not averaged across the test set, so halting and sparsity interact correctly. Add a memory-access estimate (weights read once per packet from on-chip SRAM, state read and written per packet), because memory often dominates at this scale; say clearly that all energies are estimates, not measurements.
## 6.2 Edge-feasibility checks
- Model size: ≈130K parameters → ≈130 KB at INT8.
- State per flow (O(1) in flow length): 4 layers × 128 channels × (16 states × 2 bytes + 3 conv taps × 1 byte) ≈ 17.9 KB, plus output-neuron membranes and logit accumulators (&lt; 1 KB). A 512 KB SRAM device holds about 25 concurrent flows; a Raspberry Pi holds thousands. The fair contrast with a Transformer is O(1) vs O(L) state per flow (bounded by L_max = 64 here), not a crash.
- Latency and throughput: ONNX Runtime INT8 on one Raspberry Pi core; target &lt; 1 ms per packet (&gt; 1,000 packets/s per core). Report the batch-of-flows throughput too.
- Integer-only audit: graph inspection of the exported step confirming only integer adds, shifts, compares, table lookups and the 8-bit selectivity MACs.
# 7. Risks and fallbacks
| Risk | Early signal | Fallback |
| CIC-IoT2023 download / parsing too slow | Fewer than half the classes parsed by end of week 3 | Fewer chunks per class; full results on Edge-IIoTset and TON_IoT first. |
| Attacker hosts not identifiable in some CIC captures | Label audit shows mixed traffic | Drop those classes from the fine-grained task; keep them in the 8-class task only if the audit passes. |
| Spikes die or saturate in Stage 1 | Layer spike rate &lt; 2% or &gt; 50% | Threshold re-initialization, 2-bit multi-level spikes, BatchNorm-through-time before LIF. |
| Selectivity gives no gain (H1b fails) | Non-selective within noise at week 8 | Still publishable as a negative result; analyze by class and flow length, where selectivity should matter most. |
| QAT drop &gt; 0.5 point | Stage 3 gate fails | INT16 for the selectivity path only, keep 8-bit elsewhere; report both. |
| New closest prior art appears | Firefly (multiplier-free spiking SSMs, AAAI 2027, same lab as SpikeMamba; paper not yet public) or Delta-SSM (NeurIPS 2026 workshop) | Read on release; position the work on streaming early exit for NIDS, which neither targets. |
# 8. Two-person work split
The split follows the natural seam in the project: Person A owns data, baselines and evaluation; Person B owns the Mamba teacher and the Spiking Mamba. The two contracts from Phase 0 (data and model) let both start on day 1 without waiting for each other. Each person reviews the other’s critical step (labels, energy accounting, distillation) to catch mistakes early.
## 8.1 Responsibilities
| Person A — Data, baselines, evaluation | Person B — Teacher and Spiking Mamba |
| Data contract and synthetic file (wk 1) | Model contract, forward/step interface (wk 1) |
| Downloads (start CIC-IoT2023 day 1), PCAP parser, flow builder | Pure-PyTorch Mamba teacher on synthetic data, then Edge-IIoTset |
| Labelling for all three datasets + audit report | Hybrid spike encoder (Section 3.1) |
| Splits, de-duplication, caps, normalization, taxonomy map | Spiking Mamba block: shift-leak scan, selectivity generator, output LIF, gate |
| Baselines: XGBoost, CNN-LSTM, Transformer, standard SNN | Non-selective spiking SSM (same code path, flags) and fixed first-k Mamba |
| Evaluation harness: metrics, k-sweep, τ-sweep, zero-day, cross-dataset, statistics | Stages 1–3 training; INT8 conventional Mamba |
| Energy accounting (hooks, SOP/MAC counter, both accountings) | Halting head and its training target |
| Edge deployment on Raspberry Pi, latency, RAM, integer audit | All ablations (Phase 5) |
| Paper: datasets, evaluation protocol, RQ3, RQ4 | Paper: method, RQ1, RQ2, ablations |
## 8.2 Week-by-week schedule
| Week | Person A | Person B | Handoff / gate |
| 1 | Repo, env, data contract, synthetic data; start all downloads; Edge-IIoTset parser | Model contract; teacher Mamba on synthetic data; encoder prototype | H0: contracts frozen (both) |
| 2 | Edge-IIoTset labels, splits, tensors; label audit; TON_IoT CSV join | Teacher on Edge-IIoTset; Spiking block v0 (float) | H1 A→B: Edge-IIoTset tensors |
| 3 | TON_IoT tensors; CIC-IoT2023 attacker-host identification; XGBoost + CNN-LSTM | Shift-leak scan with STE; non-selective variant; unit tests vs teacher step | Gate: Edge-IIoTset label audit signed off by B |
| 4 | CIC-IoT2023 tensors + dataset report; Transformer + SNN baselines | Teacher tuned on CIC; Stage 1 standalone training starts | H2 A→B: CIC + TON_IoT tensors, final splits |
| 5 | Eval harness (k-sweep, τ-sweep, stats); energy counter on teacher | Stage 1 gate; Stage 2 (KD + state + halting) | H3 B→A: teacher checkpoint + step for energy counter |
| 6 | Baselines tuned on all datasets (5 seeds); zero-day splits built | Stage 2 tuning; INT8 conventional Mamba | — |
| 7 | Cross-dataset taxonomy tensors; energy counter on spiking model v0 | Stage 2 final; Stage 3 QAT | Gate: B reviews A’s energy code |
| 8 | Run RQ1/RQ2 baselines + harness on student checkpoints | Stage 3 gate (integer audit, ≤0.5 drop); freeze student | H4 B→A: frozen student + configs |
| 9 | RQ3 energy for all models; RQ4 zero-day runs | RQ1/RQ2 Spiking Mamba 5 seeds × 3 datasets | — |
| 10 | RQ4 cross-dataset runs; begin paper sections | Ablations (selectivity, β form, distillation) | Gate: all core tables filled |
| 11 | ONNX export, Raspberry Pi latency/RAM, integer audit | Ablations (halting, QAT, inputs, reset); figures for RQ1/RQ2 | H5 B→A: ablation numbers for energy |
| 12 | RQ3/RQ4 figures and tables | Method section, Figure 1 update | Gate: full draft |
| 13–14 | Buffer: re-runs, statistics, internal review | Buffer: re-runs, internal review | Submission-ready draft |
## 8.3 Dependencies and how they are kept off the critical path
- B needs data (H1, H2): B works on synthetic data in week 1 and on Edge-IIoTset from week 2, so the slow CIC-IoT2023 pipeline only has to be ready by week 4.
- A needs the model (H3, H4): A builds the energy counter and evaluation harness against the teacher in week 5, so the spiking student slots in through the same step interface in weeks 7–8.
- Shared code: the non-selective spiking SSM is B’s because it must share the student’s code path exactly; the standard SNN is A’s because it is an independent baseline.
- Twice-weekly 20-minute sync on gates and handoffs; any slipped gate moves the other person onto buffer work (extra baselines, writing) rather than idle time.
- Compute: about 120 core runs (8 models × 3 datasets × 5 seeds) plus about 60 zero-day, 30 cross-dataset and 70 ablation runs. With ≈130K-parameter models and ≤ 50K flows per class, each run should take minutes to under an hour on one GPU; one GPU per person is enough.
# 9. Reference and fact check (9 December 2026)
| Item in original plan | Status | Correct detail / note |
| SpikeMamba (Lee et al., MICCAI 2026), Brain-Inspired-Computing-Lab/SpikeMamba | Verified, with corrections | S. Y. Lee et al., MICCAI 2026, Springer LNCS pp. 565–575, doi:10.1007/978-3-032-38260-3_54. Biosignals (ECG/EEG), not packets. Its energy script uses FP32 constants E_MAC 4.6 pJ and E_AC 0.9 pJ, not INT8. Its README cites Spike-Driven Transformer as “NeurIPS 2024 / ICLR 2024”; the correct venues are NeurIPS 2023 (v1) and ICLR 2024 (V2). |
| SpikingMamba (Huang et al., 2025), HuuYuLong/SpikingMamba | Verified, venue update | TMLR 2026 (arXiv 2510.04595). Repo README confirms training code. Distillation is KL + hidden-state alignment on three layers. |
| SpikingSSMs (Shen et al., AAAI 2025), shenshuaijie/SDN | Verified | Code is the SDN repo (MIT). S4D-based, non-selective, uses a surrogate dynamic network for parallel training. |
| SPikE-SSM (Zhong et al., 2024) | Venue update; code unconfirmed | IEEE TCDS 2026 (arXiv 2410.17268). The original plan implied its code is in the SDN repo; it is not. |
| SpikMamba arXiv 2410.16746; Mamba-Spike arXiv 2408.11823 | Verified | SpikMamba first author Jiaqi Chen, ACM MMAsia 2024. Mamba-Spike: Qin &amp; Liu, CGI 2024. |
| Loihi 2 diagonal SSM arXiv 2409.15022 | Verified | Meyer et al., NeurIPS 2024 workshop. |
| Horowitz ISSCC 2014 constants | Verified | FP32 mult 3.7 / add 0.9 pJ; INT8 mult 0.2 / add 0.03 pJ; INT32 add 0.1 pJ, mult 3.1 pJ. Correction: accumulation is usually 32-bit (0.1 pJ). |
| CIC-IoT2023 portal and PCAP folder | Verified, size corrected | 105 devices, 33 attacks, 7 categories. PCAP total ≈548 GB, not tens of GB. Labels are per experiment. |
| TON_IoT portal, folders 1 and 5 | Verified | Folder names: “Raw datasets” and “SecurityEvents_GroundTruth_datasets”. |
| TON_IoT attacker IPs 192.168.1.30–39 | Wrong | Official page: 192.168.159.30–39. |
| Edge-IIoTset Kaggle path, ~1.5 GB, ~12 GB uncompressed | Partly verified | Kaggle page exists; IEEE DataPort zip is 1.48 GB; 14 attacks, 5 groups, 15 classes. Uncompressed size not confirmed. |
| “scapy is 20× slower than dpkt” | Not confirmed | Direction is right; the 20× figure was dropped. |
| NeuronSpark (closest prior art, from the literature review) | Note | arXiv 2603.16148 v2 (9 Oct 2026) lists a single author, Zhengzheng Tang; the literature review lists four authors (likely from v1). Check the author list before citing. Code and weights are on Hugging Face (Brain2nd/NeuronSpark-0.9B). |
| New since the literature review | Watch | Delta-SSM (Seghairi, Neftci, Bouhadjar; NeurIPS 2026 AXIOM workshop): exactly parallel integer spiking SSM on Mamba-2. Firefly (Lee et al., AAAI 2027): multiplier-free spiking SSMs, paper not yet public. Neither targets intrusion detection or early exit; cite both. |