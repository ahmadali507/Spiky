# ADR 0006 — Real-data build: parallel streaming extraction, and the Edge-IIoTset / TON_IoT label rules

**Status:** proposed, 12 Dec 2026 (Person B, written while Person A's TON_IoT download finished). The label
rules are Person A's area (plan 2.3): they stand until A signs the audits in `docs/reports/`.

**Context.** The first build script held every flow of a dataset in memory before capping (about 9 KB per
flow; the Edge-IIoTset floods alone are 3 to 4 M flows, TON_IoT is 44 GB of pcap), ran single-process,
and stopped at the dataset-specific `TODO(A)`s. Profiling the real captures (all 14 Edge-IIoTset attack
pcaps, one pcap per TON_IoT folder) also showed that two planned label rules would mislabel traffic.

**Decisions.**

1. *Two-stage build* (`spiky/data/build.py`). **Extract** runs one process per capture and caches
   `data/interim/<dataset>/<capture>/{occ,flows,audit,done}` keyed by a fingerprint of the capture file,
   the labeler code, the flow/feature code and the build settings (and, for TON_IoT, the CSV files on
   disk). Re-running processes only new or changed captures, so the build starts while captures are still
   downloading. **Assemble** applies the time-blocked split, de-dup, caps and normalisation, writes and
   validates the contract shards, and writes the audit.
2. *Bounded memory.* Every labelled flow is kept as a 22-byte occurrence (hash, start, true length,
   label); tensors are stored once per unique hash, at most `reservoir_per_class` per class per capture
   by uniform reservoir sampling. Identical flows have identical tensors, so a duplicate in a later time
   block reuses the first copy. De-dup semantics are exactly those of `splits.dedup_mask`; a test builds a
   small archive both ways and compares the per-split class counts.
3. *Val/test are capped too* (`eval_cap_per_class`, 50k): with millions of flood flows, "natural
   proportions" in val/test would be millions of rows. The natural post-de-dup counts are written to
   `meta.json` (`natural_counts_after_dedup`) so prevalence-weighted metrics can be reported.
4. *Edge-IIoTset label rule.* The official CSVs label every row of an attack capture as attack,
   including multicast / mDNS / IPv6 neighbour discovery, so "all `ip.src_host` of the CSV" is not used.
   An attack-capture flow is the capture's class iff (a) its endpoints are exactly {192.168.0.128,
   192.168.0.170}, the two testbed hosts that exchange the attack traffic (absent as a pair from all 10
   normal captures), or (b) in the UDP / ICMP / SYN floods, its first frame carries the attacker MAC with a
   forged source outside 192.168.0.0/24 towards the victim .128, or (c) in MITM, it is an ARP flow in which
   the attacker MAC claims an IP it does not own. Everything else is dropped with a reason.
5. *TON_IoT.* The attacker range is **192.168.1.30-39**; the code said 192.168.159.30-39, which matches no
   address in any capture and would have labelled every flow normal. The plan's CSV join is implemented
   (protocol + endpoints, ports for TCP/UDP only, start time within 1 s, nearest row); without the CSVs the
   fallback is the capture folder's attack type for flows with an attacker-range endpoint, ARP from an
   attacker MAC in MITM captures, normal otherwise. The audit's reasons table counts each rule.
6. *Normalisation floor.* A feature whose train std is below 1e-3 is only centred (std 1). Before,
   `std + 1e-6` turned any val/test value of a train-constant feature into `inf` in float16, and
   `validate_shard` (which only checked NaN) passed it. It now flags `inf` too.

**Consequences / open for sign-off (A).** Edge-IIoTset MITM is tiny (the capture has about 127 spoofing
ARP frames and no DNS); keep it, merge it, or exclude it from macro-F1. Flood backscatter (victim to
forged source) is dropped, not labelled. TON_IoT labels are provisional until the processed CSVs are on
disk and the join reaches the plan's > 90% match rate; one MITM capture has a large ICMP stream between
non-attacker hosts (192.168.1.169 -> .1) that the fallback calls normal. The join should settle that.
