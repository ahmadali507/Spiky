# IoT and InfoSec deliverables: replay-based gateway simulation

Implementation plan · 20 December 2026 · implemented the same day (Section 6 lists what changed on the way)

The deep-learning deliverable (the Spiking Mamba model, its report and presentation) is done. This plan covers
what remains: an implementation, report and presentation from the **IoT** perspective and from the
**Information Security** perspective. Both are served by one piece of software: a simulated IoT network whose
gateway runs the trained model on replayed Edge-IIoTset traffic, next to a rule-based detector, with a live
dashboard.

## 0. Decisions and constraints

| Decision | Choice | Reason |
|---|---|---|
| Traffic source | Replay of Edge-IIoTset **test-split** pcaps in Python (no live network) | No WSL, Linux or Docker available; very little time. The test split was never used for training, so there is no leakage, and the traffic matches what the model was trained on. |
| Hardware | None. The gateway runs on one CPU thread of a laptop. | No Raspberry Pi or other board. Edge claims rest on hardware-independent evidence (Section 2.2). |
| Rule-based baseline | Own deterministic engine in Python, not Suricata or Snort | No install, no Linux, runs on the same packet stream. Labelled honestly as a stand-in for signature/threshold NIDS. |
| Code location | Separate top-level `simulation/` folder | Keeps the IoT/InfoSec submission apart from the DL code in `spiky/`. It imports `spiky` and does not change it. |
| Scenarios | S1 to S5 (Section 2.1) | Agreed. |
| Video | Screen recording of a live run of the dashboard | The simulation is the proof of concept; the video is a recording of it, not a separate animation. |

Out of scope on purpose: containers and live attacks, Suricata, zero-day retraining, measured numbers on real
edge hardware. Each would need WSL, a board, or more time than is available.

## 1. Prerequisites

To be downloaded from Kaggle:

- The trained **Stage 2 selective student** checkpoint, with its config and normalization statistics.
- A small slice of the **test-split** Edge-IIoTset pcaps covering benign traffic and the attack classes used by the
  scenarios, with their labels.

Without these the simulation can only run on synthetic data, which would not convince anyone. Synthetic data is
still used for development and tests before the real files arrive.

## 2. What gets built

```
Scenario file ──▶ Replayer ──packet──▶ Gateway engine ──┬──▶ Spiky (model)        ──▶ events ──▶ Dashboard
(test pcaps +     (real timing,                         └──▶ Rule-based NIDS       ──▶ events ──┘
 device names)     speed-up)                                 (firewall + signatures)
                                                                        │
                                                                        └──▶ event log ──▶ offline evaluation
```

### 2.1 Scenario builder (offline, run once)

Takes flows from the test-split pcaps and builds short timelines of about one to two minutes each:

| Scenario | Content |
|---|---|
| S1 Normal operation | Benign traffic only. |
| S2 Reconnaissance | Port scanning or OS fingerprinting in the middle of benign traffic. |
| S3 DDoS | TCP SYN and UDP floods. |
| S4 Application attack | SQL injection or XSS against the HTTP device. |
| S5 Mixed day | Several of the above together. |

- Each IP gets a device name and icon (temperature sensor, Modbus PLC, MQTT broker, HMI, attacker), following
  the Edge-IIoTset testbed layout.
- Each scenario is saved as one small file, so a demo always runs the same way and can be rebuilt.
- Ground-truth labels travel with the packets, so the dashboard and the evaluation can show whether each decision
  was right.

**Why it is useful:** an IoT network made of real Edge-IIoTset packets, named so it reads as a factory or
smart-farm floor.

### 2.2 Gateway engine (main IoT contribution)

- **Same input pipeline as training.** It reuses the repo's existing pcap → flow → feature code from
  `spiky/data/`, so the model sees exactly the input it was trained on. A second implementation of that code
  would be the most likely way for the demo to go wrong without anyone noticing.
- **Flow table.** Each 5-tuple maps to the model's per-flow recurrent state. Each packet runs one `step()`,
  which updates that flow's state and checks the halting head.
- **Decision rule.** The τ threshold already chosen on validation (ADR 0012).
  - Final "attack" decision: raise an alert and add the source to a **block list**. Later packets from that
    source are dropped, so the gateway acts as an IPS, not only an IDS.
  - Final "benign" decision: the flow is dismissed early.
- **Flow-table hygiene.** Idle flows are removed after a timeout, and the table has a size cap with an eviction
  policy so that it cannot be exhausted by a flood.
- **Edge stand-in.** The engine runs on one CPU thread to stand in for a weak gateway.
- **Measured live:**
  - per-packet latency, compared with the packet inter-arrival time (can it keep up at line rate?)
  - process RAM
  - bytes of state per flow and the number of concurrent flows, giving "N flows fit in X MB"
  - spikes and estimated energy per packet, from the existing energy counter in `spiky/energy/`

**Without a board:** the single-thread laptop numbers are reported as exactly that. The edge argument rests on
evidence that does not depend on hardware: the integer-only ONNX audit of the exported `step()`, the fixed
state size per flow, and the operation and energy counts. No Raspberry Pi numbers are claimed.

### 2.3 Rule-based NIDS (InfoSec contribution)

A deterministic detector that runs next to Spiky on the **same** packets:

- **Firewall/ACL rules:** allowed ports and peers per device, for example the PLC accepts only Modbus/502 from the
  HMI.
- **Threshold rules:** SYN rate, number of distinct destination ports per source in a time window, ICMP rate.
- **Payload signatures:** SQL-injection and XSS patterns, brute-force login counts.

It is described as a representative signature/threshold NIDS, not as Suricata or Snort. Suricata for Windows
can be added later as an optional extra if time allows.

**Why it is useful:** it tests the project's claim that moving from deterministic detection (firewalls, rules)
to a learned detector improves security, with numbers measured on identical traffic. The expected result is
mixed: rules win on some known signatures, the model wins elsewhere. That supports defense in depth (firewall
plus rules plus ML) rather than replacement, which is the honest conclusion.

### 2.4 Dashboard (browser page fed live by the engine)

- A small Python server (standard library, Server-Sent Events) streams events to a single HTML page that uses
  vis-network for the topology. No React, no build step.
- **Panels:**
  - **Topology:** packets moving along links; a device turns red when attacked; the attacker's link greys out
    once it is blocked.
  - **Alert feed:** time, flow, predicted class vs true class, packets until the decision.
  - **Flow inspector:** click a flow to see its class confidence after each packet, with the moment it halted
    marked.
  - **Gateway health:** latency against the line-rate budget, RAM, active flows, energy per packet.
  - **Side by side:** Rules vs Spiky, showing what each caught, missed and falsely raised.
- **Controls:** scenario buttons, a speed slider, and a mode toggle (Rules / Spiky / Both).
- Every event is also written to a log file, so a run can be replayed exactly or turned into report tables.

### 2.5 Offline evaluation script (feeds both reports)

Runs all scenarios with no GUI and writes:

| Table | Contents |
|---|---|
| Detection | Per attack class, Rules vs Spiky: detection rate, false alarms per hour, packets and time until the alert. |
| Attack window | Number of attack packets that reached the target before the source was blocked. This is the RQ2 early-detection result restated as a security number. |
| Edge | Latency (median and p95), RAM, state per flow, maximum concurrent flows within a memory budget, energy per packet. |

### 2.6 Optional, only if time is left: small evasion test

Because the replay is under our control, attack flows can be perturbed (timing jitter, slower rates, padding)
and both detectors rerun on them. The result shows how each degrades and gives a cheap but real "attacking the
detector" section for the InfoSec report.

## 3. What each perspective gets

| | IoT report and presentation | InfoSec report and presentation |
|---|---|---|
| Implementation | Gateway engine, simulated network, edge metrics | Rule engine, IPS block loop, comparison script |
| Key evidence | Keeps up at line rate on one thread; fixed memory per flow; quiet devices cost almost nothing | Where learned detection beats rules and where it does not; smaller attack window thanks to early detection |
| Demo moment | The network runs, an attack starts, the gateway flags it within about two packets while the CPU meter stays low | Same attack: rules miss it or fire late, Spiky catches it, the attacker is blocked |
| Written only (no code) | Deployment architecture and where the gateway sits in the IoT network | STRIDE threat model; mapping of Edge-IIoTset attack classes to MITRE ATT&CK for ICS and to the CIA triad; threats to the NIDS itself (compromised gateway, tampered model file, poisoned data, flow-table exhaustion); limits on encrypted traffic such as MQTT over TLS; base rate and alert fatigue |

Submissions:

- **Deep Learning:** model code (`spiky/`).
- **IoT:** model code plus simulation code (`simulation/`), the video and the edge tables.
- **InfoSec:** simulation code with the rule engine and IPS loop, the comparison and attack-window tables, and the
  written threat analysis.

## 4. Planned layout of `simulation/`

Indicative; names may change during implementation.

```
simulation/
  README.md            how to build scenarios, run the demo and the evaluation
  scenarios/           scenario builder and the built scenario files (S1 to S5)
  replay.py            replays a scenario with real timing and a speed-up factor
  gateway.py           flow table, model step(), halting, alerts, block list, metrics
  rules.py             rule-based NIDS (ACL, threshold and signature rules)
  server.py            Server-Sent Events server for the dashboard
  dashboard/           index.html, JS and CSS
  evaluate.py          offline run of all scenarios; writes the report tables
  tests/               small tests on synthetic data
```

As built there are also `network.py` (address plan), `scenario.py` (file format), `perturb.py` (evasion) and
`results/` (the tables).

## 5. Order of work

Each step leaves something usable.

1. Get the checkpoint and the test pcaps; build the scenarios.
2. Gateway engine and a terminal-only run. A working proof of concept already exists at this point.
3. Rule engine and the offline evaluation script. Both reports' tables exist after this.
4. Dashboard, then record the video.
5. Optional evasion test.

## 6. Status: implemented

Everything in Sections 2.1 to 2.6 is built in `simulation/`, including the optional evasion test.
`simulation/README.md` explains how to run it and `simulation/results/results.md` holds the tables.
The written-only parts of Section 3 (threat model, ATT&CK mapping, deployment architecture), the two reports,
the presentations and the video are not done.

What changed against the plan, and why:

| Plan | As built | Reason |
|---|---|---|
| "Test-split pcaps" downloaded from Kaggle | The full raw captures in `data/`. A first pass (`scenarios/index.py`) recomputes the split of every flow; scenarios take windows from each capture's test region and every flow carries its split tag. | The repository's test split is per flow sequence (ADR 0007), not per file, so there is no "test pcap". The recomputed per-class test counts equal the shard's `meta.json`. Reported numbers use test flows only. |
| S2 to S4 with one or two attacks each | S2: three reconnaissance attacks. S3: four floods. S4: four application attacks. S5: a seven-step kill chain. Plus `E_Normal` and one `E_<class>` set per attack class for the tables. | The demo scenarios are short and mixed; per-class detection rates need each capture's whole test region. |
| One attacker | Up to four attacker hosts; S2 to S4 use one per phase. | Blocking the first attacker would otherwise hide every later phase of the demo. |
| "Add the source to a block list" | Two responses: quarantine of the offending host (never the router or the edge server), or, when the source address was forged, an anti-spoofing filter on the interface it came in on. The alerting packet itself is dropped. | The floods forge a new source per packet, so a per-address block list does nothing against them. |
| Decision rule: alert, or dismiss the flow as benign | Default "monitor": a flow is inspected until it alerts or ends, as in ADR 0012. "decide once" (also dismiss on a benign halt) is an option. | ADR 0012's validated numbers are for monitoring. |
| Latency compared with the line-rate budget | A queue model: one worker, lag = finish time minus arrival time. | Shows directly whether the gateway keeps up, including the backlog a flood builds. |
| (not planned) | Replay causality rule: answers to dropped opening packets are not sent. | Without it the victim's recorded replies to blocked packets are replayed and scored as attack traffic. |
| (not planned) | The gateway thread is pinned to one core at raised priority; performance and efficiency cores are timed apart. | Unpinned timings varied by a factor of three on this CPU. |
| Energy from the existing counter, per packet | Metered on every 8th inspected packet; those packets are left out of the timings. | Counting operations costs about as much as the inference. |
| vis-network topology | Hand-written SVG and a canvas, no dependency. | Works offline and needs no download. |
| Detection table with false alarms per hour | False alarms as a share of benign flows. | The benign timeline is thinned, so a per-hour rate would not mean anything. |
| Integer-only ONNX audit as edge evidence | Not re-run here; the cost table reports float32 PyTorch timings, state size and operation-count energy. | Already covered by `spiky/deploy` and guide 06. |
| Event log file for exact replay | `results/runs.json` holds every evaluation run's summary; the dashboard does not write a log. | Scenario files already make a run repeatable. |
