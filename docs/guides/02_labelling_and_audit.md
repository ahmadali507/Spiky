# 02 · Labelling and the audit (plan Section 2.3)

"The step most likely to silently ruin results." Every dataset implements the `Labeler` protocol in
`spiky/data/labels/base.py`: `label(flow, capture) -> (fine class or None, reason)`. `None` drops the
flow; the reason goes into the audit table.

| dataset | rule (plan) | code | status |
|---|---|---|---|
| Edge-IIoTset | normal PCAPs → Normal; attack PCAPs → flows between the testbed hosts .128 and .170, forged flood sources from the attacker MAC, spoofing ARP in MITM; the rest dropped (the CSVs label background chatter as attack, so they are not used) | `labels/edge_iiotset.py` | done, pinned in `tests/test_build.py`; MITM (2 distinct flows) left out of the shards; audit to sign (ADR 0006, 0007) |
| CIC-IoT2023 | whole capture = attack; attacker = Raspberry Pi hosts, confirmed as top talkers absent from benign; drop the rest | `labels/cic_iot2023.py` | fill `RASPBERRY_PI_ATTACKERS` and `FINE_CLASSES` from the device list and CSV (`TODO(A)`); helpers `top_talkers`, `candidate_attackers` ready |
| TON_IoT | join to the processed network CSV on 5-tuple and start time ±1 s; fall back to the capture folder's attack type + attacker range **192.168.1.30–39** (the old 192.168.159.x matched nothing) | `labels/ton_iot.py` | done and tested; all 23 CSVs indexed (22.3 M rows). 69% of flows match a row (the CSVs lack many connections); where both apply, CSV and attacker-range rule agree on 100.0% (ADR 0007); audit to sign |

**Audit** (`spiky/data/labels/audit.py`, written automatically by the build script to
`docs/reports/<dataset>_label_audit.md`): flows per class vs the official CSV, label reasons,
dropped fraction per capture, the split / sampling / weight rules, flows no written flow stands for, the
classes left out for too few distinct flows, identical inputs carrying different labels (the floor on
achievable error), 50 random flows per class with an `ok?` column, and a sign-off block (ADR 0007).
Person B signs the Edge-IIoTset audit in week 3 (plan 8.2 gate); the TON_IoT audit also reports the
match rate (target > 90%) and the confusion between join label and IP-range label.

**Checks that already exist:** `tests/test_pipeline.py::test_attacker_host_labeler_and_audit`,
`::test_taxonomy_map`, and `tests/test_build.py` (Edge-IIoTset and TON_IoT rules, the CSV join, the streaming build). Add one test per dataset labeler on a hand-made 10-packet pcap
(`tests/data/make_pcap.py` shows how to write one with dpkt, no binary fixtures in git).
