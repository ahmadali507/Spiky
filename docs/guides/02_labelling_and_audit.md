# 02 · Labelling and the audit (plan Section 2.3)

"The step most likely to silently ruin results." Every dataset implements the `Labeler` protocol in
`spiky/data/labels/base.py`: `label(flow, capture) -> (fine class or None, reason)`. `None` drops the
flow; the reason goes into the audit table.

| dataset | rule (plan) | code | status |
|---|---|---|---|
| Edge-IIoTset | normal PCAPs → normal; attack PCAPs → attacker IPs from `ip.src_host` in the matching CSV | `labels/edge_iiotset.py` | labeler done; confirm folder → class names after unzipping (`TODO(A)`) |
| CIC-IoT2023 | whole capture = attack; attacker = Raspberry Pi hosts, confirmed as top talkers absent from benign; drop the rest | `labels/cic_iot2023.py` | fill `RASPBERRY_PI_ATTACKERS` and `FINE_CLASSES` from the device list and CSV (`TODO(A)`); helpers `top_talkers`, `candidate_attackers` ready |
| TON_IoT | join to the processed network CSV on 5-tuple and start time ±1 s; fall back to 192.168.159.30–39 + event timestamps | `labels/ton_iot.py` | IP-range fallback done; the CSV join is the main `TODO(A)` |

**Audit** (`spiky/data/labels/audit.py`, written automatically by the build script to
`docs/reports/<dataset>_label_audit.md`): flows per class vs the official CSV, label reasons,
dropped fraction per capture, 50 random flows per class with an `ok?` column, and a sign-off block.
Person B signs the Edge-IIoTset audit in week 3 (plan 8.2 gate); the TON_IoT audit also reports the
match rate (target > 90%) and the confusion between join label and IP-range label.

**Checks that already exist:** `tests/test_pipeline.py::test_attacker_host_labeler_and_audit`,
`::test_taxonomy_map`. Add one test per dataset labeler on a hand-made 10-packet pcap
(`tests/data/make_pcap.py` shows how to write one with dpkt, no binary fixtures in git).
