# Data contract, schema v2 (DRAFT — owner: Person A; proposed by Person B on 10 Dec 2026, v2 on 12 Dec 2026)

**v2 (ADR 0007):** TTL / hop limit, TCP window and host clocks/counters are also zeroed in `raw_bytes`;
optional per-flow `weight` and `capture_id`; class exclusion and the per-(capture, class) split.

Frozen at gate **H0** (end of week 1) by both people. Until then anything may change; after
that, a change bumps `SCHEMA_VERSION` in `spiky/data/contract.py` and this file together.
Code is the source of truth: `spiky/data/contract.py`.

## Files

One directory per dataset, one `.npz` per split plus `meta.json`:

```
data/processed/<dataset>/{train,val,test}.npz
data/processed/<dataset>/meta.json
```

| key            | shape          | dtype   | meaning |
|----------------|----------------|---------|---------|
| `header`       | (N, 64, 19)    | float16 | normalized header features (train-split statistics), zero past `length` |
| `raw_bytes`    | (N, 64, 64)    | uint8   | first 64 bytes from the IP/ARP header start, identifier fields zeroed, zero-padded |
| `length`       | (N,)           | int16   | valid packets stored, 1..64 |
| `flow_len`     | (N,)           | int32   | true flow length before truncation at L_max = 64 (>= length) |
| `label`        | (N,)           | int16   | fine class index into `meta.fine_classes` |
| `shared_label` | (N,)           | int8    | six-class shared taxonomy index, -1 if excluded from transfer |
| `weight`       | (N,)           | float32 | *optional (v2)*: natural flows of the flow's (capture, class, split) / flows written for it, >= 1 |
| `capture_id`   | (N,)           | int16   | *optional (v2)*: index into `meta.captures`; for error analysis, never a model input |

`meta.json`: `schema_version`, `dataset`, `fine_classes`, `shared_classes`, `fine_to_shared`,
`header_features` (names, in order), `normalization` (`transform`, `mean`, `std` per feature),
`class_counts` per split, and for real data: `captures`, `split`, `natural_counts_after_dedup`,
`excluded_classes`, `fine_classes_labeler` (the labeler's full list), `ambiguity` (identical inputs under
different labels), `unrepresented_natural_flows`, `label_reasons`, `partial_captures`, `git_commit`.

Flows are kept at L = 1 (spoofed floods). Splits are time-blocked inside each (capture, class) over the
distinct sequences in order of first appearance (70/15/15); each sequence is kept once, in the earliest
split it occurs in. A class with fewer than 5 distinct flows in some split is left out. Train is capped at
50k flows per fine class, val/test at 50k too, sampled in proportion to each capture's natural count; the
`weight` column restores natural proportions for metrics (plan Section 2.4; ADR 0007).
Cross-dataset tests re-scale the target's header to the training dataset's statistics with
`spiky.data.normalize.renormalize`.

## Header features (19) — order is the contract

| # | name | kind | notes |
|---|------|------|-------|
| 0 | pkt_len | continuous | log1p, then z-score |
| 1 | log_iat | continuous | log(1e-6 + Δt s); **0 on packet 1** |
| 2 | direction | binary | 1 = same direction as packet 1 |
| 3 | ip_hdr_len | continuous | bytes; 0 for ARP |
| 4 | ttl | continuous, **shortcut** | 0 for ARP |
| 5–9 | proto_tcp, proto_udp, proto_icmp, proto_arp, proto_other | binary | one-hot |
| 10 | tcp_window | continuous, **shortcut** | log1p; 0 if not TCP |
| 11–16 | flag_fin, flag_syn, flag_rst, flag_psh, flag_ack, flag_urg | binary | |
| 17 | payload_len | continuous | log1p |
| 18 | dport_class | categorical (8) | 0 none, 1 web, 2 dns, 3 ssh/telnet, 4 mail, 5 iot (mqtt/modbus/coap), 6 other <1024, 7 ephemeral |

Only *continuous* features are normalized; binary and categorical values are stored as-is.
"Shortcut" features (TTL, TCP window) identify testbed operating systems and are maskable for RQ4.

### Open item for H0
Plan Section 2.5 says "Header features (16)" but lists fields that total 19 (1+1+1+1+1+5+1+6+1+1).
This draft keeps all 19 listed fields. Person A to confirm or drop three at H0.

## Byte masking (`raw_bytes`)
Zeroed: IP ID, IP checksum, src/dst IP, TCP/UDP ports, TCP seq/ack, TCP/UDP/ICMP checksum,
ARP sender/target MAC and IP; since v2 also the IPv4 TTL / IPv6 hop limit and flow label, the TCP window,
the TCP timestamp option values (TSval/TSecr), the ICMP echo/timestamp identifier, sequence and
timestamps, and the DNS / mDNS / LLMNR transaction ID. Kept: version/IHL, TOS, total length,
flags/fragment, protocol, TCP data offset/flags and the other options, UDP length, ICMP type/code,
ARP opcode and the first payload bytes. TTL and window stay in the header (features 4 and 10), where
`mask_shortcut_features` removes them; left in the bytes they would get past that switch.

## Shared taxonomy (index order of `shared_label`)
0 benign · 1 dos_ddos · 2 recon · 3 web_injection · 4 brute_force · 5 spoofing_mitm · -1 excluded
(Mirai, backdoor, ransomware). Mapping per dataset: plan Section 2.5 table.

## Synthetic probe set
`python scripts/make_synthetic.py` writes `data/synthetic/` in exactly this format (1,000 flows,
6 classes, fine == shared). It exists so that models can be trained on day 1 and so that each
critical plan fix has a class that exercises it (`spiky/data/synthetic.py` docstring).
