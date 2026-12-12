# ADR 0007 — Schema v2 masking, split over distinct sequences, class exclusion, occurrence weights

**Status:** proposed, 12 Dec 2026 (Person B). Builds on ADR 0006. The split, the class exclusion and the
label rules are Person A's area (plan 2.3, 2.4): they stand until A signs the audits in `docs/reports/`.

**Context.** The first real-data shards (ADR 0006) were checked before any training run on Kaggle, and an
independent review of the build was made. Four problems would have made the reported numbers wrong or
easy to get for the wrong reason:

* *Shortcuts in the bytes.* TTL / hop limit and the TCP window were left in `raw_bytes`, and so were host
  clocks and counters (TCP timestamp values, ICMP id/seq/timestamps, the IPv6 flow label, the DNS
  transaction ID). In both testbeds the attacker is one or two machines, so TTL and window name the
  attacker's OS, not the attack; a model can reach high in-distribution accuracy by reading them and then
  fail on any other network (RQ4). An ICMP error also carries the datagram that caused it, with that
  datagram's addresses and ports, so masking only the outer header was not enough.
* *Split decided by flood repeats.* The time-blocked split cut each capture at 70/15/15 of its flows. A
  flood repeats one sequence millions of times early in the capture, so after de-dup almost every distinct
  variant landed in val/test: Edge-IIoTset DDoS_UDP had 1 / 23 / 191 distinct flows in train / val / test,
  and MITM 2 / 0 / 0. Train had nothing to learn from and test measured memorisation of one sequence.
* *Classes too small to measure.* A class with a handful of flows in a split gives a per-class F1 that is
  noise and drives macro-F1.
* *Weights that did not add up.* `weight` restored the per-capture natural count of *distinct* flows,
  while the plan asks for val/test in natural proportions, repeats included; flows with no stored tensor
  (reservoir) or dropped by a cap were not accounted for.

**Decisions.**

1. *Schema v2 masking* (`spiky/data/flows/features.py`, `SCHEMA_VERSION = 2`). On top of v1 (addresses,
   ports, IP ID, checksums, TCP seq/ack), the 64 bytes also have zeroed: TTL / hop limit, TCP window,
   IPv4 options, IPv6 flow label and extension-header bodies (walked by their length fields), TCP
   timestamp values (clamped to the header end), ICMP id / sequence / timestamps, the DNS transaction ID on
   DNS-like ports. The datagram quoted in an ICMP error (v4 types 3, 4, 5, 11, 12; v6 types 1-4) is masked
   the same way as an outer packet; ICMP types that carry addresses keep only type and code. Frames that
   are neither IP nor ARP are zeroed whole. Offsets come from the bytes (IHL, extension-header walk), not
   from assumptions. TTL and window stay available as header features 4 and 10, which
   the data view (`data.shortcut_features`, ADR 0008) shows as stored, zeroed or relative to the flow's
   first packet, so their effect is measured, not hidden.
2. *Split over distinct sequences* (`split_by: unique`, `splits.unique_time_blocked_split`). Inside every
   (recording, class) group, the distinct sequences are ordered by first appearance and cut 70/15/15 with
   at least one in val and one in test once a group has three; every occurrence follows its sequence. A
   recording is a capture (Edge-IIoTset) or a TON_IoT pcap folder, whose files are consecutive chunks of
   one recording, so the time order holds across chunks. Still time-blocked and leakage-free; the variety
   of each class is now shared out across the splits instead of by how often a flood repeats.
3. *De-dup.* Each sequence once, in its earliest split (train, then val, then test), as before;
   `dedup_mask(..., return_counts=True)` also returns how many occurrences each kept row stands for.
4. *Class exclusion* (`min_flows_per_split: 5`). A fine class with fewer than five distinct flows in any
   split is left out of the shards and the labels are re-indexed. `meta.json` lists `excluded_classes`
   with their counts, and `fine_classes_labeler` keeps the labeler's full list.
5. *Capping and weights.* Each split is capped per fine class (`cap_per_class` for train,
   `eval_cap_per_class` for val/test, 50k each) by sampling each capture in proportion to its natural
   count (largest remainder), and every capture with flows keeps at least one slot, so none drops out of
   the weights. Tensors come only from the flow's own capture. Each written flow carries
   * `weight` = its occurrence count x (distinct natural flows / written) for its (capture, class,
     split): weighted metrics estimate natural-proportion metrics, repeats included (plan 2.4);
   * `weight_distinct` = distinct natural / written: metrics over distinct traffic patterns;
   * `capture_id`, for per-capture analysis only (never a model input).
   Flows that no written flow can stand for are counted in `meta.json`
   (`unrepresented_natural_flows`, by cause), and the audit prints them.
6. *Ambiguity.* Identical inputs (same masked bytes and header, `xhash`) with different labels are
   counted per split in `meta.json` (`ambiguity`) and the audit: they are the floor on achievable error,
   and after masking some of them are expected (a SYN to port 80 from an attacker and from a client look
   alike).
7. *TON_IoT CSV join.* The CSVs (3.14 GB) are read once into a sorted Parquet index
   (`data/interim/ton_iot/_csv_index/`). Several rows equally near a flow are resolved by an explicit
   rule (the most frequent type, then attack over normal, then alphabetical), recorded as
   "csv match (tie)". Every reason says whether the attacker-range rule agrees, so the audit shows how
   far the two label sources agree.
8. *TON_IoT MITM = ARP spoofing, found from the ARP itself.* A pre-pass over a MITM capture's ARP frames
   (`ton_iot.arp_claims`) lists the sender IPs each MAC claims; a MAC claiming at least 3 is a spoofer, and
   an ARP flow with a spoofer endpoint is mitm. In the four MITM captures three MACs claim 6-12 IPs each
   (the gateway .1 included) while every other MAC claims one; outside MITM captures no MAC claims more
   than 2 (checked on normal_DDoS_1, normal_runsomware1, injection_normal4, normal_IoT_2). The rule it
   replaces (ARP from a MAC seen with an attacker-range IP) could not see MACs in the Linux-cooked captures
   MITM_normal2/3 and labelled their 220 ARP flows normal, 335 in all four captures.
9. *Reproducibility.* The extraction cache key also covers the reader, split, contract code and the
   seed; reservoirs draw from their own RNG stream, so audit sampling cannot change which tensors are
   stored. Capture cache folders carry a hash of the full path, so equal file names in different folders
   cannot collide.
10. *Cross-dataset* (`normalize.renormalize`). A shard is re-scaled to another dataset's train statistics
   (undo its own z-score and log1p, redo with the other's) for the RQ4 tests.

**Results of the rebuild** (12 Dec 2026; `meta.json`, audits in `docs/reports/`, probe in
`docs/reports/shard_probe.md`):

| | Edge-IIoTset | TON_IoT |
|---|---:|---:|
| captures (truncated, used to the cut) | 24 (1) | 64 (10) |
| labelled flows | 9,193,141 | 42,901,956 |
| distinct after de-dup | 1,213,801 | 10,925,451 |
| written train / val / test | 132,927 / 75,137 / 75,037 | 380,968 / 185,969 / 183,028 |
| classes kept (left out) | 14 (MITM: 2 / 0 / 0 distinct) | 10 (none) |
| flows no written flow stands for | 0 | 0 |
| distinct inputs carrying >1 label | 547 of 1.21 M | 19,758 of 10.9 M |

* *Small classes after masking.* A flood is a handful of distinct sequences once identifiers are zeroed:
  Edge-IIoTset DDoS_UDP and Port_Scanning keep 150 / 32 / 32 distinct flows, OS_Fingerprinting 58 / 13 / 13
  (TON_IoT mitm 1,223 / 262 / 262, of which 289 flows are spoofing ARP). Training needs class-balanced sampling or loss (`class_weight_power`).
* *Ambiguity.* The largest groups of identical inputs with different labels are Backdoor | Uploading (326)
  and Ransomware | Uploading (123) on Edge-IIoTset, injection | password (8,905) and normal | xss (3,988) on
  TON_IoT: the same short HTTP exchanges occur in several attack scenarios.
* *TON_IoT CSV join.* 29,664,678 of 42,891,658 joinable flows (69.2%) match a CSV row; ties: 0. Below the
  plan's 90% because the published CSVs lack many connections, not because of the join: in
  `normal_scanning3`, the first 400k packets match 99.9%, while past packet 6 M 98% of flows have no CSV row
  with their 5-tuple at any time. Per capture the rate is 95-100% except normal_scanning3/5/6 (12-13%),
  MITM_normal1 (12%), normal_runsomware2 (15%), normal_XSS2 (16%), MITM_normal2-4 (62-63%), the DDoS
  captures (65-79%) and normal_scanning4 (73%). Where both apply, the CSV and the attacker-range rule give
  the same class for **100.0%** of flows (29,664,474 of 29,664,678; the other 204 are multicast chatter the
  rule drops), so the 12.4 M unmatched flows are labelled by a rule checked on 29.7 M flows.
* *Shard probe* (HistGradientBoosting on per-flow header summaries; `docs/reports/shard_probe.md`):

  | | Edge-IIoTset | TON_IoT |
  |---|---:|---:|
  | macro-F1, all header features | 0.825 | 0.891 |
  | without TTL, window | 0.835 | 0.844 |
  | only TTL, window | 0.691 | 0.771 |
  | cross-dataset (shared classes) to the other, all / without TTL, window | 0.208 / 0.263 | 0.224 / 0.245 |

  TON_IoT mitm stays at F1 0.19 in the probe: summaries of header features cannot tell relayed traffic
  from the traffic it relays, which is a question for the sequence models.

  TTL and window alone carry most of the signal on both testbeds; dropping them transfers better (+0.055
  and +0.021). ADR 0008 makes every model see them relative to the flow's first packet instead. Cross-dataset macro-F1
  of 0.25 against 0.90-0.95 in-distribution is the gap RQ4 has to address.

**Consequences / open for sign-off (A).**

* Training uses the train split as written (capped, de-duplicated); report val/test metrics both
  unweighted and weighted (`spiky.data.dataset.load_weights`, `kind="weight"` for natural proportions).
* The excluded classes are not in any number we report; the paper must say so, with their counts.
* Edge-IIoTset `Vulnerability scanner attack.pcap` in the official archive has a corrupt record at byte
  111,714,300 (implausible record length); the build keeps the 265,827 complete records before it.
* TON_IoT: ten pcaps are still truncated downloads (`injection_normal1`, `injection_normal4`,
  `MITM_normal2`, `MITM_normal3`, `normal_DDoS_2`, `normal_DoS_1`, `password_normal1`, `normal_9`,
  `normal_IoT_2`, `normal_IoT_3`) and are read up to their last complete record.
* TON_IoT MITM: the relayed IP traffic of the attack is labelled mitm by the CSVs, and once MACs and IPs
  are masked it looks like the normal traffic it carries; the ARP spoofing is the part a model can see.
* CIC-IoT2023, the plan's primary dataset, is not built yet.
