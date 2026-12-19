# Getting the raw data

Nothing under `data/` is tracked by git. Raw captures go to `data/raw/<dataset>/`, processed
shards to `data/processed/<dataset>/`. Only Edge-IIoTset is used (ADR 0009, 0013).

| dataset | how | where it lands |
|---|---|---|
| Edge-IIoTset | `python scripts/data/download_raw.py edge_iiotset` (Kaggle API, needs `~/.kaggle/kaggle.json`; 1.5 GB zip, unzipped by the script). IEEE DataPort needs a browser login. | `data/raw/edge_iiotset/` |

`python scripts/data/download_raw.py edge_iiotset --verify` checks what is on disk: every
capture must have a pcap/pcapng magic number, and it lists captures per folder so the labeller's
folder-to-class mapping can be confirmed. The raw data is never committed (`.gitignore`: `data/raw/*`).

Then:

```bash
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml   # -> data/processed/edge_iiotset + audit
python scripts/data/validate_dataset.py data/processed/edge_iiotset   # the automated part of the Phase 1 gate
python scripts/data/probe_shards.py                                   # tree probe: shortcut features -> docs/reports/shard_probe.md
python scripts/data/package_kaggle.py --kaggle-id <user>/spiky-nids-shards   # dist/kaggle/ for a private Kaggle dataset (guide 08)
```

`build_dataset.py` extracts captures in parallel (`workers=`), caches each one under `data/interim/`, and
only redoes new or changed captures on a re-run (`--stage extract` to stop before the shards).
