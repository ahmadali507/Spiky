# Getting the raw data

Nothing under `data/` is tracked by git. Raw captures go to `data/raw/<dataset>/`, processed
shards to `data/processed/<dataset>/`, in the layout `spiky/data/catalog.py` describes.

| dataset | how | where it lands |
|---|---|---|
| Edge-IIoTset | IEEE DataPort zip (1.48 GB) or Kaggle; unzip | `data/raw/edge_iiotset/` |
| TON_IoT | UNSW site: raw network PCAPs + processed network CSV | `data/raw/ton_iot/{pcap,processed}/` |
| CIC-IoT2023 | `python scripts/data/download_cic_iot2023.py` (start day 1) | `data/raw/cic_iot2023/PCAP/` |

Then:

```bash
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml   # -> data/processed/edge_iiotset + audit
python scripts/data/validate_dataset.py data/processed/edge_iiotset   # the automated part of the Phase 1 gate
```

`build_dataset.py` stops at the first dataset-specific piece that is still marked `TODO(A)`.
