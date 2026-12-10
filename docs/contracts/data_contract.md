# Data contract v0.1 (DRAFT — owner: Person A; proposed by Person B on 10 Dec 2026)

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

`meta.json`: `schema_version`, `dataset`, `fine_classes`, `shared_classes`, `fine_to_shared`,
`header_features` (names, in order), `normalization` (`transform`, `mean`, `std` per feature),
`class_counts` per split, and for real data the capture/time-block boundaries used for the split.

Flows are kept at L = 1 (spoofed floods). Splits are time-blocked inside each capture
(70/15/15), de-duplicated, capped at 50k training flows per fine class (plan Section 2.4).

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
ARP sender/target MAC and IP. Kept: version/IHL, total length, flags/fragment, TTL, protocol,
TCP data offset/flags/window, UDP length, ICMP type/code, ARP opcode and the first payload bytes.

## Shared taxonomy (index order of `shared_label`)
0 benign · 1 dos_ddos · 2 recon · 3 web_injection · 4 brute_force · 5 spoofing_mitm · -1 excluded
(Mirai, backdoor, ransomware). Mapping per dataset: plan Section 2.5 table.

## Synthetic probe set
`python scripts/make_synthetic.py` writes `data/synthetic/` in exactly this format (1,000 flows,
6 classes, fine == shared). It exists so that models can be trained on day 1 and so that each
critical plan fix has a class that exercises it (`spiky/data/synthetic.py` docstring).
