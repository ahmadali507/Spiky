# 02 · Labelling and the audit (plan Section 2.3)

"The step most likely to silently ruin results." Every dataset implements the `Labeler` protocol in
`spiky/data/labels/base.py`: `label(flow, capture) -> (fine class or None, reason)`. `None` drops the
flow; the reason goes into the audit table.

| dataset | rule (plan) | code | status |
|---|---|---|---|
| Edge-IIoTset | normal PCAPs → Normal; attack PCAPs → flows between the testbed hosts .128 and .170, forged flood sources from the attacker MAC, spoofing ARP in MITM; the rest dropped (the CSVs label background chatter as attack, so they are not used) | `labels/edge_iiotset.py` | done, pinned in `tests/test_build.py`; MITM (2 distinct flows) left out of the shards; audit to sign (ADR 0006, 0007) |

**Audit** (`spiky/data/labels/audit.py`, written automatically by the build script to
`docs/reports/<dataset>_label_audit.md`): flows per class vs the official CSV, label reasons,
dropped fraction per capture, the split / sampling / weight rules, flows no written flow stands for, the
classes left out for too few distinct flows, identical inputs carrying different labels (the floor on
achievable error), 50 random flows per class with an `ok?` column, and a sign-off block (ADR 0007).
Person B signs the Edge-IIoTset audit in week 3 (plan 8.2 gate). The CIC-IoT2023 and TON_IoT labelers
were removed (ADR 0013); git history has them.

**Checks that already exist:** `tests/test_pipeline.py::test_label_audit_report`,
`::test_taxonomy_map`, and `tests/test_build.py` (Edge-IIoTset rules, the streaming build). Add one test per dataset labeler on a hand-made 10-packet pcap
(`tests/data/make_pcap.py` shows how to write one with dpkt, no binary fixtures in git).
