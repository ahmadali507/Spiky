# 01 · Data pipeline (plan Sections 2.2, 2.4, 2.5; Phase 1)

**Produce:** `data/processed/<dataset>/{train,val,test}.npz + meta.json` for Edge-IIoTset (week 2,
handoff H1), TON_IoT and CIC-IoT2023 (week 4, handoff H2), plus the dataset report.

**Already built and tested** (`tests/test_pipeline.py`):

| stage | code | what it does |
|---|---|---|
| read | `spiky/data/pcap/reader.py` | dpkt streaming reader → `PacketRecord` (IPv4/IPv6/ARP, pcap and pcapng, Ethernet/SLL/raw) |
| flows | `spiky/data/flows/builder.py` | bidirectional 5-tuple key, ARP by MAC pair, close on FIN/RST, 120 s idle, EOF; stores 64 packets, counts the true length |
| features | `spiky/data/flows/features.py` | the 19 contract features and the 64 masked bytes, byte-identical to the synthetic generator's layout |
| splits | `spiky/data/splits.py` | time-blocked 70/15/15 per capture, de-dup within train and against train, 50k cap per class |
| normalize | `spiky/data/normalize.py` | log1p + z-score on train statistics only |
| shards | `spiky/data/shards.py` | contract dtypes, zero padding, `meta.json`, `validate_shard` |
| taxonomy | `spiky/data/taxonomy.py` | fine → shared six-class map for all three datasets; unknown strings raise |
| glue | `scripts/data/build_dataset.py` | the whole chain, one config per dataset in `configs/data/` |

**Run:**

```bash
python scripts/data/download_cic_iot2023.py --dry-run          # then without --dry-run, day 1
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml max_captures=3   # smoke run
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml
python scripts/data/validate_dataset.py data/processed/edge_iiotset
```

**Open items (`TODO(A)`):** the dataset-specific capture listing and labels (guide 02); confirm
the Edge-IIoTset archive layout and the TON_IoT processed CSV file name in `configs/data/`;
one process per PCAP chunk for CIC-IoT2023 (the builder is single-file by design, run it in parallel
over chunks and concatenate, or add a `--workers` loop to the script).

**Gate (end of week 2):** `validate_dataset` passes, no NaNs, the label audit is signed off by B.

**Dataset report** (`docs/reports/<dataset>_report.md`, template in `docs/reports/`): flows per
class, flow-length distribution per class (needed to read RQ2), dropped-flow fractions.

**Decisions already taken, change them consciously:** 19 header features (plan says 16, lists 19:
confirm at H0 in `docs/contracts/data_contract.md`); flows are not closed at 64 packets, only
truncated (`close_at_l_max: false`); `dport_class` is the per-packet destination port bucket.
