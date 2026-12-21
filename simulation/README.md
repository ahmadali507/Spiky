# Gateway simulation: the Spiking Mamba detector on an IoT network

This folder is the IoT and information-security side of the project. It replays real Edge-IIoTset traffic
through a simulated IoT gateway that runs the trained Spiking Mamba student packet by packet, next to a
rule-based detector, and shows what happens on a live dashboard.

It imports `spiky/` and changes nothing in it.

```
Edge-IIoTset pcaps ─▶ scenario builder ─▶ scenario file ─▶ replay ─▶ gateway ─┬─▶ Spiking Mamba ─┐
                      (test-split flows,   (one timeline,   (arrival           └─▶ rule engine ───┤
                       one address plan)    ground truth)    times)                               ▼
                                                                    alerts, blocks, timings ─▶ dashboard
                                                                                            └▶ evaluation tables
```

## What you need

| | Where | Needed for |
|---|---|---|
| Stage 2 checkpoint and `normalization.json` | `spiky/spiking_mamba_student/` | everything that runs the model |
| Built scenarios | `simulation/scenarios/built/` | the dashboard, `replay`, `evaluate` |
| Edge-IIoTset pcaps | anywhere under `data/` | only to rebuild the scenarios |

Python 3.12 with the repository's requirements plus `dpkt` and `psutil`. CPU only; no GPU, Linux, Docker or
board is used. Run every command from the repository root.

## Run it

```powershell
# 1. The live dashboard (the demo). Open http://127.0.0.1:8765, pick a scenario, press Start.
python -m simulation.server

# 2. The same run in the terminal
python -m simulation.replay S2 --detector spiky            # blocking mode
python -m simulation.replay S3 --detector both --ids       # alert only

# 3. The report tables (about 20 minutes): simulation/results/results.md
python -m simulation.evaluate --core 2 --slow-core 8

# 4. Tests
python -m pytest simulation/tests
```

Rebuilding the scenarios from the pcaps (only needed after changing `scenarios/build.py`):

```powershell
python -m simulation.scenarios.index      # pass 1: every labelled flow and its split (slow the first time, cached)
python -m simulation.scenarios.build      # pass 2: S1..S5 and the E_ evaluation sets (about 5 minutes)
```

`--core N` pins the gateway thread to one CPU core and raises its priority, so timings are stable and the
browser drawing the dashboard is not counted as gateway time. On a CPU with performance and efficiency cores,
give a performance core to `--core` and an efficiency core to `--slow-core`.

A page link can start a run by itself, which is handy for a recording:
`http://127.0.0.1:8765/?scenario=S2&detector=spiky&ips=1&speed=1&autostart=1`.

## The simulated network

Edge-IIoTset was recorded on one testbed over several days, each sensor on its own subnet. The scenario
builder maps every capture onto one address plan (`network.py`):

| Address | Device |
|---|---|
| 10.0.0.1 | Router and DNS, uplink to the Internet |
| 10.0.0.2 | Edge server: MQTT broker, Modbus server, web dashboard. The attacks' target. |
| 10.0.0.11 to .20 | Ten IoT devices, one per sensor capture (temperature, distance, flame, heart rate, IR, pH, soil moisture, sound, water level, Modbus PLC) |
| 10.0.0.66 to .69 | Attacker hosts A to D: compromised machines inside the LAN |
| public addresses | Unchanged: cloud services, and the forged sources of the floods |

Only addresses are rewritten. The model never reads addresses (the data contract masks them), so its input is
byte for byte what the training pipeline produces; `tests/test_with_data.py` checks that the gateway's
per-packet outputs equal the offline pipeline's.

All traffic passes through the gateway, which is drawn as the switch every device hangs off.

## Scenarios

| Name | Content |
|---|---|
| S1 Normal operation | The ten devices and the edge server, no attack. |
| S2 Reconnaissance | Port scan, OS fingerprinting, vulnerability scan, from three hosts. |
| S3 Denial of service | TCP SYN, UDP and ICMP floods with forged sources, then an HTTP flood, from four hosts. |
| S4 Application attacks | SQL injection, cross-site scripting, malicious upload, password brute force. |
| S5 Mixed day | One attacker's whole kill chain: scan, vulnerability scan, brute force, upload, backdoor, ransomware, flood. |
| `E_Normal`, `E_<class>` | Evaluation sets: the test region of each attack capture over light benign traffic. Not for the demo. |

How a scenario is built, and why its numbers are leakage-free:

- The training build defines the test split **per flow sequence**, not per file. `scenarios/index.py`
  recomputes that split for every flow of every capture with the repository's own functions and checks the
  per-class test counts against the shard's `meta.json` (they are identical).
- A scenario takes windows of capture time from the test region of each capture. Every flow keeps its split
  tag. The demo shows all flows; **every number in the results uses test-split flows only**, except where a
  table says "all".
- Benign captures are thinned (whole connections are kept or dropped) so ten devices fit one timeline; the
  Modbus polling sessions are cut after 150 packets. Timing inside a flow is never changed.
- Each scenario is one small file, so a demo always runs the same way.

## The gateway (`gateway.py`)

- **Same input as training.** Features, normalisation and the shortcut view come from `spiky/data/`.
- **Flow table.** A bidirectional 5-tuple maps to the model's per-flow state (46 KB). One `model.step()` per
  packet, at most 64 packets per flow. Flows close on FIN/RST or after 120 s idle; the table has a size cap
  and evicts the least recently active flow, so a flood cannot exhaust memory.
- **Decision rule (ADR 0012).** An alert is raised at the first packet whose halting probability is above
  tau = 0.95 while the predicted class is an attack. `--policy decide_once` also stops reading a flow that
  halts on Normal.
- **Response (blocking mode).** The packet that raises the alert is dropped, and a block is installed for 10
  minutes:
  - *host quarantine* of the flow's peer that is not a protected asset (the router and the edge server are
    never blocked);
  - *anti-spoofing filter* when the flow's source address was forged: blocking that address would be useless,
    so the interface it came in on is held to its own address (IP source guard).
- **Alert-only mode** drops nothing: every flow is inspected. This is the mode detection rates come from.
- **Measured per packet:** processing time, model time, queueing lag, spike rate, and energy estimated from
  operation counts (metered on every 8th packet, because counting costs as much as the inference).

## The rule-based detector (`rules.py`)

The conventional baseline: what a gateway does without machine learning.

| Layer | Rules |
|---|---|
| Firewall | FW-01 anti-spoofing (IP source guard); FW-02 stateful allow-list of the services this network needs, deny by default |
| Signatures | SQL injection, XSS, path traversal, web shell, HTTP TRACE, attack-tool User-Agents, illegal TCP flags |
| Thresholds | SYN, UDP, ICMP and HTTP floods; login brute force; port scans; half-open scans |

It is a representative rule set written for this simulation, not Suricata or Snort. The rules were adjusted
after looking at these captures, as a deployed rule set is tuned to its site. That favours the rules, and the
report should say so.

`--detector both` is defence in depth: one filter stage, then the rules, then the model on what they let
through.

## Reading the dashboard

- **Network.** Blue dots are benign packets, red dots attack packets (ground truth, which the gateway never
  sees), hollow red dots packets dropped at the gateway. A device under attack gets a red outline, a blocked
  attacker a dashed one.
- **Timeline.** Red bands are the attack phases, black ticks the alerts. Click anywhere on it (or use the
  arrow keys, 5 s a step) to jump straight to that moment. What is jumped over is left out: those packets
  never reach the gateway and are not in the tiles or the phase table, and a flow that began earlier is
  picked up mid-stream. A jump backward is a fresh run that begins at that moment. For numbers, let a
  scenario play through; the jump is for showing one phase.
- **Speed.** 0.1× to 4×, changeable during a run. The slow speeds are for watching a single attack.
- **Alerts and blocks.** Each alert shows the ground truth next to it. Click a Spiking Mamba alert to open the
  **flow inspector**: class confidence and halting probability after each packet, and the threshold it crossed.
- **Tiles.** Attack packets stopped and delivered, benign packets dropped, benign flows flagged, energy.
- **Attack phases.** Reaction time from the first attack packet of a phase to the first alert or drop.
- **Gateway health.** Processing time, lag behind the traffic, offered load, open flows, energy, spiking
  activity. Lag is computed from the gateway's own processing time, never from the browser's.

## What the evaluation measures

`python -m simulation.evaluate` writes `results/results.md`, `summary.json` and `runs.json`. The dashboard
shows live runs only; the evaluation tables are in `results/results.md`.

| Part | Mode | What it answers |
|---|---|---|
| Detection | alert only | Per attack class on test flows: detected, right class, packets to alert, for the model and the rules. False alarms on benign traffic. |
| Prevention | blocking | In S1 to S5: attack packets delivered, benign traffic lost, reaction time per phase, gateway load under flood. |
| Cost | | Time per packet on one core, throughput, memory per flow, estimated energy. |
| Evasion | alert only | Detection after the attacker hides the tool's User-Agent, slows down, or stretches each connection. |

## What came out (20 December 2026)

Full tables: [results/results.md](results/results.md). The short version:

**Detection, alert-only mode, 6,909 attack test flows in 13 classes**

| | Spiking Mamba | Rules | Either |
|---|---|---|---|
| Attack flows detected | 68.8 % | 58.1 % | 77.9 % |
| Attack flows of 5+ packets detected | 99.0 % of 2,862 | | |
| Benign test flows flagged (907) | 0 | 2 | |

- The model's misses are short flows: it alerts only once the halting probability passes tau, and a one or
  two packet flow usually ends first. This matches the early-detection tables of the deep-learning report.
- The model is ahead on attacks that look like ordinary web traffic: password brute force 90.9 % against
  39.3 %, cross-site scripting 87.9 % against 24.7 %, vulnerability scan 94.5 % against 55.3 %.
- The rules are ahead where a policy is violated: backdoor and ransomware traffic uses ports the allow-list
  denies (100 % against 0 % for the model, whose weakest classes these are), and uploads (71.3 % against
  55.3 %). Both together reach 91.1 % on uploads.
- The rules' two false alarms are benign remote-desktop sessions (VNC, port 5900) from two devices to the
  edge server, a service the allow-list does not know: the usual cost of deny-by-default.

**Prevention, blocking mode, demo scenarios**

- Spiking Mamba stopped 99.67 % to 100 % of attack packets in S2 to S5 and dropped no benign packet.
- The rules stopped 98.89 % to 99.78 % and dropped 59 benign packets (one such session) in every scenario.
- Reaction time differs most where a rule needs to count first: the port scan ran 12 s (24 of 40 packets
  delivered) before the half-open threshold fired, against 19 ms and 0 packets for the model. HTTP flood:
  226 packets delivered against 38.
- Forged-source floods are stopped at the first packet by either detector.

**Cost on one CPU core** (i5-1235U, float32 PyTorch, one thread)

- 3.35 ms per inspected packet on a performance core (298 packets/s), 6.11 ms on an efficiency core (164).
- The simulated network's normal traffic is 52 packets/s on average, 18 % and 32 % of such a core.
- 46.1 kB of state per open flow: 1,388 flows fit in 64 MB. 172,841 parameters, 0.69 MB as float32.
- Estimated 10.4 nJ per inspected packet (operation counts, INT8 convention), 22 % of neurons firing.
- A flood is beyond per-packet inspection: in alert-only mode the gateway falls 63 s behind on S3. In blocking
  mode the first alert's filter sheds the flood, 7 % of packets are inspected and the lag stays near 0.1 s.

**Evasion**

- Spacing the port scan's connections 20 times further apart takes the rules from 95.1 % to 0 % (the
  threshold no longer fills); the model stays at 100 %, because it judges each flow on its own.
- Hiding the attack tool's User-Agent costs the rules at most 3 points; other rules still fire.
- Making each connection 10 times slower did not lower the model's detection on the classes tested.
- These are the only changes a replay allows. They are not an adversarial-example attack on the model.

## Limits, stated plainly

- **Replay, not a live network.** Recorded packets cannot react. The one causality rule applied: when a flow's
  opening packets are dropped, the recorded answers to them are not sent. TCP retries, attacker adaptation
  and congestion are not modelled.
- **No edge hardware.** Times are one laptop core running float32 PyTorch. They show the order of magnitude,
  not a gateway SoC's speed. Energy is an estimate from operation counts, not a measurement.
- **One dataset, one testbed.** Attack and benign traffic come from the testbed the model was trained on (the
  test split, never seen in training). Nothing here is evidence about another network.
- **The rule set is ours.** It is tuned to this traffic and is not a commercial or community rule set.
- **Thirteen attack classes.** The MITM (ARP spoofing) capture is not in the model's label set and is not
  replayed.
- **Unencrypted traffic.** The signatures read HTTP payload; with TLS they would see nothing. The model reads
  headers and the first 64 bytes.

## Files

```
simulation/
  network.py        address plan, device roles, IP source guard
  scenario.py       scenario file format
  scenarios/
    index.py        pass 1: every labelled flow of every capture and its split (cached)
    build.py        pass 2: scenario definitions and builder
    built/          the built scenario files
  gateway.py        flow table, model step, alert rule, blocks, per-packet measurements
  rules.py          rule-based detector
  replay.py         replay loop, clock model, scoring against ground truth
  perturb.py        evasion transformations
  evaluate.py       report tables
  server.py         dashboard server (standard library, Server-Sent Events)
  dashboard/        index.html, app.js, style.css (no dependencies)
  results/          results.md, summary.json, runs.json
  tests/            data-free tests, and tests that need the checkpoint
```
