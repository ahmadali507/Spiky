# Shard probe (data quality, not a paper baseline)

`python scripts/data/probe_shards.py --per-class 3000`: HistGradientBoosting on per-flow summaries of the header features (first 16 packets); 3000 train flows per class, whole test split. Macro-F1 on test, plain and weighted with `weight` (natural proportions).

## In-distribution (fine classes)

| dataset | features | macro-F1 | weighted macro-F1 |
|---|---|---:|---:|
| edge_iiotset | all header (keep) | 0.825 | 0.806 |
| edge_iiotset | without TTL, window (drop) | 0.835 | 0.823 |
| edge_iiotset | TTL, window relative (relative) | 0.839 | 0.827 |
| edge_iiotset | only TTL, window | 0.691 | 0.656 |
| ton_iot | all header (keep) | 0.891 | 0.704 |
| ton_iot | without TTL, window (drop) | 0.844 | 0.691 |
| ton_iot | TTL, window relative (relative) | 0.847 | 0.696 |
| ton_iot | only TTL, window | 0.771 | 0.656 |

Per-class F1 (all header features):

- **edge_iiotset**: Normal 1.00, DDoS_UDP 1.00, DDoS_ICMP 1.00, DDoS_TCP 1.00, DDoS_HTTP 0.76, Port_Scanning 0.97, OS_Fingerprinting 0.81, Vulnerability_scanner 0.61, SQL_injection 0.95, XSS 0.96, Uploading 0.83, Password 1.00, Backdoor 0.32, Ransomware 0.36
- **ton_iot**: normal 0.97, scanning 0.93, dos 0.97, ddos 0.96, ransomware 0.98, backdoor 0.98, injection 0.96, xss 0.99, password 0.97, mitm 0.19

## Cross-dataset (shared taxonomy, no retraining; target re-scaled to the source's train statistics)

| train on | test on | features | shared classes | macro-F1 | in-dist. macro-F1 on the same classes |
|---|---|---|---|---:|---:|
| edge_iiotset | ton_iot | all header (keep) | benign, dos_ddos, recon, web_injection, brute_force | 0.208 | 0.949 |
| edge_iiotset | ton_iot | without TTL, window (drop) | benign, dos_ddos, recon, web_injection, brute_force | 0.263 | 0.925 |
| edge_iiotset | ton_iot | TTL, window relative (relative) | benign, dos_ddos, recon, web_injection, brute_force | 0.293 | 0.912 |
| ton_iot | edge_iiotset | all header (keep) | benign, dos_ddos, recon, web_injection, brute_force | 0.224 | 0.952 |
| ton_iot | edge_iiotset | without TTL, window (drop) | benign, dos_ddos, recon, web_injection, brute_force | 0.245 | 0.896 |
| ton_iot | edge_iiotset | TTL, window relative (relative) | benign, dos_ddos, recon, web_injection, brute_force | 0.244 | 0.898 |

Run time 701s. Built from: edge_iiotset @ d87a9ed (2026-12-12 19:25:56), ton_iot @ d87a9ed (2026-12-12 22:56:28)
