# 01 · Data pipeline (plan Sections 2.2, 2.4, 2.5; Phase 1)

**Produce:** `data/processed/<dataset>/{train,val,test}.npz + meta.json` for Edge-IIoTset (week 2,
handoff H1), TON_IoT and CIC-IoT2023 (week 4, handoff H2), plus the dataset report.

**Already built and tested** (`tests/test_pipeline.py`):

| stage | code | what it does |
|---|---|---|
| read | `spiky/data/pcap/reader.py` | dpkt streaming reader → `PacketRecord` (IPv4/IPv6/ARP, pcap and pcapng, Ethernet/SLL/raw) |
| flows | `spiky/data/flows/builder.py` | bidirectional 5-tuple key, ARP by MAC pair, close on FIN/RST, 120 s idle, EOF; stores 64 packets, counts the true length |
| features | `spiky/data/flows/features.py` | the 19 contract features and the 64 masked bytes (identifiers, host clocks/counters, TTL and window zeroed; schema v2), byte-identical to the synthetic generator's layout |
| splits | `spiky/data/splits.py` | time-blocked 70/15/15 per (recording, class) over distinct sequences (a recording is a capture or a TON_IoT pcap folder); each sequence once, in its earliest split (ADR 0007) |
| normalize | `spiky/data/normalize.py` | log1p + z-score on train statistics only; `renormalize` re-scales a shard to another dataset's statistics for cross-dataset tests |
| shards | `spiky/data/shards.py` | contract dtypes, zero padding, `meta.json`, `validate_shard` |
| taxonomy | `spiky/data/taxonomy.py` | fine → shared six-class map for all three datasets; unknown strings raise |
| build | `spiky/data/build.py` | parallel per-capture extraction with a resumable cache in `data/interim/`, then split / de-dup / class exclusion / proportional caps / weights / normalise / validate / audit (ADR 0006, 0007) |
| glue | `scripts/data/build_dataset.py` | CLI over `build.py`, one config per dataset in `configs/data/` |
| package | `scripts/data/package_kaggle.py` | both datasets' shards, meta and audits in one Kaggle dataset folder, with checksums (guide 08) |

**Run:**

```bash
python scripts/data/download_cic_iot2023.py --dry-run          # then without --dry-run, day 1
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml max_captures=3   # smoke run
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml workers=6         # full build
python scripts/data/build_dataset.py configs/data/ton_iot.yaml --stage extract       # extract only; re-run as captures arrive
python scripts/data/validate_dataset.py data/processed/edge_iiotset
```

Each capture's extraction is cached under `data/interim/<dataset>/` (git-ignored) and reused while the
capture, the labeler code, the flow/feature code and the settings are unchanged, so a re-run only does
new or changed captures; `--force` redoes all. Memory stays bounded: tensors are kept once per unique flow,
at most `reservoir_per_class` per class per capture; val/test are capped at `eval_cap_per_class`, sampled
in proportion to each capture's natural count, and every flow carries `weight` (the repeats it stands for times natural / written for its
capture, class and split) and `weight_distinct` (natural / written only), so weighted metrics estimate the natural-proportion ones (ADR 0007). The TON_IoT
CSVs are read once into a sorted Parquet index in `data/interim/ton_iot/_csv_index/`.

**Open items (`TODO(A)`):** CIC-IoT2023 capture listing and labels (guide 02). The evaluation harness
should report weighted metrics on val/test (`spiky.data.dataset.load_weights`) next to the unweighted ones.

**Gate (end of week 2):** `validate_dataset` passes, no NaNs, the label audit is signed off by B.

**Dataset report** (`docs/reports/<dataset>_report.md`, template in `docs/reports/`): flows per
class, flow-length distribution per class (needed to read RQ2), dropped-flow fractions.

**Decisions already taken, change them consciously:** 19 header features (plan says 16, lists 19:
confirm at H0 in `docs/contracts/data_contract.md`); flows are not closed at 64 packets, only
truncated (`close_at_l_max: false`); `dport_class` is the per-packet destination port bucket.
