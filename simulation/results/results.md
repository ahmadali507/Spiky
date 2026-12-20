# Simulated gateway: evaluation results

Replay of recorded Edge-IIoTset traffic through the simulated gateway (Stage 2 Spiking Mamba student, tau = 0.95, one CPU core). Produced by `python -m simulation.evaluate` on 2026-12-20.

## Detection per attack class (alert-only mode, test-split flows)

A flow counts as detected when the detector flagged it at any packet. Spiking Mamba alerts at the first packet whose halting probability passes tau = 0.95 on an attack class; a flow that ends before that is not alerted. 'Right class' also requires the correct attack type. Rule columns name the rules that fired most. Flows of 5+ packets are shown apart because most missed flows are one or two packets long.

| Attack class | Test flows | Mamba: detected | Mamba: right class | Mamba: detected, 5+ packets | Mamba: packets to alert (median) | Rules: detected | Rules: packets to alert (median) | Rules that fired | Either detector |
| :-- | --: | --: | --: | --: | --: | --: | --: | :-- | --: |
| UDP flood | 39 | 100.0 % | 100.0 % | - | 1 | 100.0 % | 1 | FW-01 | 100.0 % |
| ICMP flood | 214 | 100.0 % | 100.0 % | - | 1 | 100.0 % | 1 | FW-01 | 100.0 % |
| TCP SYN flood | 144 | 100.0 % | 100.0 % | - | 1 | 100.0 % | 1 | FW-01, FW-02 | 100.0 % |
| HTTP flood | 2,529 | 67.0 % | 66.9 % | 99.1 % of 677 | 2 | 59.2 % | 1 | THR-SYN, THR-HALF | 70.1 % |
| Port scan | 41 | 100.0 % | 100.0 % | - | 1 | 95.1 % | 1 | THR-HALF | 100.0 % |
| OS fingerprinting | 14 | 100.0 % | 100.0 % | - | 1 | 100.0 % | 1 | FW-02 | 100.0 % |
| Vulnerability scan | 255 | 94.5 % | 94.1 % | 100.0 % of 212 | 3 | 55.3 % | 3 | SIG-TOOL, THR-HTTP | 94.5 % |
| SQL injection | 1,456 | 61.1 % | 51.8 % | 100.0 % of 789 | 4 | 45.1 % | 4 | SIG-TOOL, SIG-SQLI | 61.1 % |
| Cross-site scripting | 247 | 87.9 % | 74.5 % | 90.3 % of 238 | 3 | 24.7 % | 3 | SIG-TRACE | 87.9 % |
| Malicious upload | 993 | 55.3 % | 53.7 % | 99.8 % of 400 | 3 | 71.3 % | 1 | FW-02, SIG-SHELL | 91.1 % |
| Password brute force | 779 | 90.9 % | 90.9 % | 100.0 % of 546 | 3 | 39.3 % | 3 | SIG-TOOL, THR-LOGIN | 90.9 % |
| Backdoor | 117 | 0.0 % | 0.0 % | - | - | 100.0 % | 1 | FW-02 | 100.0 % |
| Ransomware | 81 | 0.0 % | 0.0 % | - | - | 100.0 % | 1 | FW-02 | 100.0 % |
| All attack classes | 6,909 | 68.8 % | 66.1 % | 99.0 % of 2,862 |  | 58.1 % |  |  | 77.9 % |

## False alarms on benign traffic (alert-only mode, the ten sensors' normal traffic)

Benign flows that a detector flagged. Test flows are the ones the model never trained on; the rules have no training, so all flows are a fair count for them.

| Detector | Benign test flows | Flagged | Rate | Benign flows (all) | Flagged (all) | Rate (all) | Rules that fired |
| :-- | --: | --: | --: | --: | --: | --: | :-- |
| Spiking Mamba | 907 | 0 | 0.00 % | 2,656 | 0 | 0.00 % | - |
| Rules | 907 | 2 | 0.22 % | 2,656 | 2 | 0.08 % | FW-02 x2 |

## Prevention in the demo scenarios (blocking mode)

Attack packets delivered to their target, out of those the attacker sent. Benign packets and flows lost to a block or a rule are the cost. Peak lag is how far the single-core gateway fell behind the traffic at its worst. Packet totals differ slightly between detectors because an answer to a dropped request is never sent, and the detectors drop different requests.

| Scenario | Detector | Attack packets sent | Delivered | Stopped | Benign packets dropped | Benign flows hit | Blocks | Peak lag |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| S1: Normal operation | Rules | 0 | 0 | - | 59 of 3,824 | 1 of 1,001 | 0 | 0 ms |
| S1: Normal operation | Spiking Mamba | 0 | 0 | - | 0 of 3,915 | 0 of 1,001 | 0 | 124 ms |
| S1: Normal operation | Rules + Spiking Mamba | 0 | 0 | - | 59 of 3,824 | 1 of 1,001 | 0 | 123 ms |
| S2: Reconnaissance | Rules | 2,797 | 31 | 98.89 % | 59 of 2,980 | 1 of 771 | 2 | 1 ms |
| S2: Reconnaissance | Spiking Mamba | 2,781 | 3 | 99.89 % | 0 of 3,071 | 0 of 771 | 3 | 136 ms |
| S2: Reconnaissance | Rules + Spiking Mamba | 2,781 | 3 | 99.89 % | 59 of 2,980 | 1 of 771 | 2 | 126 ms |
| S3: Denial of service | Rules | 28,790 | 226 | 99.22 % | 59 of 2,489 | 1 of 646 | 1 | 51 ms |
| S3: Denial of service | Spiking Mamba | 28,691 | 38 | 99.87 % | 0 of 2,580 | 0 of 646 | 4 | 113 ms |
| S3: Denial of service | Rules + Spiking Mamba | 28,691 | 38 | 99.87 % | 59 of 2,489 | 1 of 646 | 1 | 121 ms |
| S4: Application attacks | Rules | 4,482 | 29 | 99.35 % | 59 of 2,985 | 1 of 771 | 4 | 1 ms |
| S4: Application attacks | Spiking Mamba | 4,479 | 15 | 99.67 % | 0 of 3,076 | 0 of 771 | 4 | 182 ms |
| S4: Application attacks | Rules + Spiking Mamba | 4,479 | 15 | 99.67 % | 59 of 2,985 | 1 of 771 | 4 | 190 ms |
| S5: Mixed day (kill chain) | Rules | 9,935 | 22 | 99.78 % | 59 of 4,412 | 1 of 1,158 | 1 | 2 ms |
| S5: Mixed day (kill chain) | Spiking Mamba | 9,924 | 0 | 100.00 % | 0 of 4,503 | 0 of 1,158 | 2 | 158 ms |
| S5: Mixed day (kill chain) | Rules + Spiking Mamba | 9,924 | 0 | 100.00 % | 59 of 4,412 | 1 of 1,158 | 1 | 157 ms |

## Attack window per phase (blocking mode)

Reaction: from the phase's first attack packet to the gateway's first alert or dropped packet, including the gateway's processing lag. Delivered: attack packets of the phase that reached the target, of those sent. S2 to S4 use a new attacker host per phase. In S5 one host does everything, so once it is blocked the later phases are dropped on arrival.

| Scenario | Phase | Rules: reaction | Rules: delivered | Mamba: reaction | Mamba: delivered | Both: reaction | Both: delivered |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| S2 | Port scan | 12.01 s | 24 of 40 | 19 ms | 0 of 28 | 20 ms | 0 of 28 |
| S2 | OS fingerprinting | 0 ms | 0 of 27 | 5 ms | 0 of 27 | 0 ms | 0 of 27 |
| S2 | Vulnerability scan | 19 ms | 7 of 2,730 | 14 ms | 3 of 2,726 | 14 ms | 3 of 2,726 |
| S3 | TCP SYN flood | 0 ms | 0 of 3,915 | 3 ms | 0 of 3,915 | 0 ms | 0 of 3,915 |
| S3 | UDP flood | 0 ms | 0 of 13,444 | 10 ms | 0 of 13,444 | 4 ms | 0 of 13,444 |
| S3 | ICMP flood | 0 ms | 0 of 6,700 | 3 ms | 0 of 6,700 | 0 ms | 0 of 6,700 |
| S3 | HTTP flood | 3.27 s | 226 of 4,731 | 1.04 s | 38 of 4,632 | 1.04 s | 38 of 4,632 |
| S4 | SQL injection | 20 ms | 6 of 1,687 | 36 ms | 6 of 1,687 | 31 ms | 6 of 1,687 |
| S4 | Cross-site scripting | 438 ms | 16 of 77 | 10 ms | 2 of 74 | 12 ms | 2 of 74 |
| S4 | Malicious upload | 9 ms | 3 of 1,759 | 16 ms | 3 of 1,759 | 12 ms | 3 of 1,759 |
| S4 | Password brute force | 17 ms | 4 of 959 | 21 ms | 4 of 959 | 17 ms | 4 of 959 |
| S5 | Port scan | 11.02 s | 22 of 25 | 4 ms | 0 of 14 | 4 ms | 0 of 14 |
| S5 | Vulnerability scan | 0 ms | 0 of 1,818 | 0 ms | 0 of 1,818 | 0 ms | 0 of 1,818 |
| S5 | Password brute force | 0 ms | 0 of 626 | 0 ms | 0 of 626 | 0 ms | 0 of 626 |
| S5 | Malicious upload | 0 ms | 0 of 1,288 | 0 ms | 0 of 1,288 | 0 ms | 0 of 1,288 |
| S5 | Backdoor | 0 ms | 0 of 145 | 68 ms | 0 of 145 | 63 ms | 0 of 145 |
| S5 | Ransomware | 0 ms | 0 of 90 | 0 ms | 0 of 90 | 0 ms | 0 of 90 |
| S5 | TCP SYN flood | 0 ms | 0 of 2,704 | 39 ms | 0 of 2,704 | 34 ms | 0 of 2,704 |
| S5 | HTTP flood | 0 ms | 0 of 3,239 | 0 ms | 0 of 3,239 | 0 ms | 0 of 3,239 |

## Gateway load under the flood scenario (S3)

The model reads one packet in a few milliseconds, the floods send thousands per second. In blocking mode the filter installed by the first alert sheds the flood before inspection. In alert-only mode nothing sheds it and the gateway falls behind: detection on a flood needs the block (or sampling) to stay real-time.

| Configuration | Packets | Inspected by the model | Share inspected | Peak lag | Attack packets delivered |
| :-- | --: | --: | --: | --: | --: |
| Rules, blocking | 35,251 | 0 | 0.0 % | 51 ms | 226 |
| Spiking Mamba, blocking | 35,251 | 2,536 | 7.2 % | 113 ms | 38 |
| Rules + Spiking Mamba, blocking | 35,251 | 2,469 | 7.0 % | 121 ms | 38 |
| Spiking Mamba, alert only | 35,251 | 28,723 | 81.5 % | 63.30 s | 32,671 |
| Spiking Mamba, blocking, decide once per flow | 35,251 | 688 | 2.0 % | 66 ms | 38 |

## Cost of running the detector on a gateway

Time and memory are measured on this machine with the float32 PyTorch model, one thread pinned to one core. A gateway SoC core is slower than either core here; the slow core is the closer stand-in. Energy is an estimate from operation counts.

| Quantity | Value | How it was obtained |
| :-- | :-- | :-- |
| Model parameters | 172,841 | counted from the checkpoint |
| Weights | 0.69 MB as float32, 0.17 MB as int8 | parameters x bytes per weight; the checkpoint file is 0.8 MB with training state |
| Time per inspected packet, fast core (CPU 2) | median 3.35 ms, 95th percentile 3.77 ms | S1, 3,829 packets, one pinned thread, PyTorch float32, energy metering off |
| Sustained throughput, fast core | 298 packets/s | 1 / median time: packets a single core inspects per second |
| Time per inspected packet, slow core (CPU 8) | median 6.11 ms, 95th percentile 6.63 ms | S1, 3,829 packets, one pinned thread, PyTorch float32, energy metering off |
| Sustained throughput, slow core | 164 packets/s | 1 / median time: packets a single core inspects per second |
| Time per packet, rule engine | median 5 microseconds | S1, same core (Python, no model) |
| Normal traffic of the simulated network | 52 packets/s on average, 210 at peak | S1: ten sensors, the edge server and the router |
| Share of one fast core used by normal traffic | 18 % | average packets/s x time per packet |
| Share of one slow core used by normal traffic | 32 % | average packets/s x time per packet |
| State kept per open flow | 46.1 kB (46,088 bytes, float32) | size of the model's per-flow state tensors |
| Flows that fit in 64 MB of state | 1,388 | memory / state per flow |
| Flows that fit in 256 MB of state | 5,554 | memory / state per flow |
| Open flows at peak, S1 | 40 (1.8 MB of state) | flow table size, alert only |
| Open flows at peak, S5 | 44 (2.0 MB of state) | flow table size, blocking |
| Process memory of this prototype | 241 MB | Python + PyTorch runtime + the scenarios in memory; not a figure for a gateway build |
| Energy per inspected packet (estimate) | 10.4 nJ | operation counts x 45 nm energy per operation, INT8 convention (spiky.energy); not measured |
| Spiking activity | 22.1 % of neurons fire per packet | mean output spike rate of the spiking layers |
| Packets inspected per flow, normal traffic | 3.8 on average | S1; at most the first 64 packets of a flow are read |
| Energy per flow, normal traffic (estimate) | 40 nJ | energy per packet x packets inspected per flow |
| Measured on | 12th Gen Intel(R) Core(TM) i5-1235U, PyTorch 2.7.1+cpu, Windows 10 | one thread; a laptop core, not a gateway SoC |

## Evasion: the same attacks, changed to slip past each detector (alert-only mode, test flows)

Detection rate before and after the change. The first two changes aim at the rules (signatures, rate thresholds); the third aims at the model's timing features. Only changes that keep every recorded packet's length are possible in a replay, so payload re-encoding is not covered.

| Attack class | Change made by the attacker | Test flows | Rules: before | Rules: after | Mamba: before | Mamba: after | Note |
| :-- | :-- | --: | --: | --: | --: | --: | :-- |
| Vulnerability scan | Tool hides its User-Agent (same length) | 255 | 55.3 % | 55.3 % | 94.5 % | 94.5 % | 5,835 requests rewritten |
| SQL injection | Tool hides its User-Agent (same length) | 1,456 | 45.1 % | 42.0 % | 61.1 % | 61.1 % | 658 requests rewritten |
| Password brute force | Tool hides its User-Agent (same length) | 779 | 39.3 % | 38.1 % | 90.9 % | 90.9 % | 306 requests rewritten |
| Cross-site scripting | Tool hides its User-Agent (same length) | 247 | 24.7 % | 24.7 % | 87.9 % | 87.9 % | 0 requests rewritten |
| Malicious upload | Tool hides its User-Agent (same length) | 993 | 71.3 % | 71.3 % | 55.3 % | 55.3 % | 0 requests rewritten |
| Port scan | Slow and low: connections 20x further apart | 41 | 95.1 % | 0.0 % | 100.0 % | 100.0 % | timing inside each flow unchanged |
| Password brute force | Slow and low: connections 20x further apart | 779 | 39.3 % | 39.3 % | 90.9 % | 90.9 % | timing inside each flow unchanged |
| HTTP flood | Slow and low: connections 20x further apart | 2,145 | 51.9 % | 47.7 % | 61.1 % | 61.1 % | timing inside each flow unchanged; 384 flows left out (no longer separable by 5-tuple) |
| SQL injection | Each connection 10x slower | 1,456 | 45.1 % | 45.1 % | 61.1 % | 61.1 % | packet contents unchanged |
| Password brute force | Each connection 10x slower | 779 | 39.3 % | 39.3 % | 90.9 % | 90.9 % | packet contents unchanged |
| Vulnerability scan | Each connection 10x slower | 255 | 55.3 % | 55.3 % | 94.5 % | 94.9 % | packet contents unchanged |
| HTTP flood | Each connection 10x slower | 2,399 | 57.0 % | 54.8 % | 65.7 % | 87.2 % | packet contents unchanged; 130 flows left out (no longer separable by 5-tuple) |

## Rule identifiers

| Rule | Meaning | Category |
| :-- | :-- | :-- |
| FW-01 | Forged source address (anti-spoofing filter) | spoofing |
| FW-02 | Connection outside the allowed services | policy |
| SIG-SQLI | SQL injection pattern in an HTTP request | web attack |
| SIG-XSS | Cross-site scripting pattern in an HTTP request | web attack |
| SIG-TRAV | Path traversal / file disclosure attempt | web attack |
| SIG-SHELL | Web shell upload or call | web attack |
| SIG-TRACE | HTTP TRACE / TRACK request | web attack |
| SIG-TOOL | Known attack tool User-Agent | attack tool |
| SIG-FLAGS | Illegal TCP flag combination (scan probe) | reconnaissance |
| THR-SYN | SYN flood | denial of service |
| THR-ICMP | ICMP flood | denial of service |
| THR-UDP | UDP flood | denial of service |
| THR-HTTP | HTTP request flood | denial of service |
| THR-LOGIN | Login brute force | brute force |
| THR-SCAN | Port scan (many destinations or ports) | reconnaissance |
| THR-HALF | Half-open scan (connections never completed) | reconnaissance |
