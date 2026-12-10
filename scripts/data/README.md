# Getting the raw data

Nothing under `data/` is tracked by git. Raw captures go to `data/raw/<dataset>/`, processed
shards to `data/processed/<dataset>/`, in the layout `spiky/data/catalog.py` describes.

| dataset | how | where it lands |
|---|---|---|
| Edge-IIoTset | `python scripts/data/download_raw.py edge_iiotset` (Kaggle API, needs `~/.kaggle/kaggle.json`; 1.5 GB zip, unzipped by the script). IEEE DataPort needs a browser login. | `data/raw/edge_iiotset/` |
| TON_IoT | `python scripts/data/download_raw.py ton_iot` prints the steps: the UNSW OneDrive share refuses scripts (403), so download "1 Raw datasets/Network datasets" (pcap) and the processed network CSV in a browser | `data/raw/ton_iot/{pcap,processed}/` |
| CIC-IoT2023 | `python scripts/data/download_cic_iot2023.py` (start day 1) | `data/raw/cic_iot2023/PCAP/` |

`python scripts/data/download_raw.py edge_iiotset ton_iot --verify` checks what is on disk: every
capture must have a pcap/pcapng magic number, and it lists captures per folder so the labeller's
folder-to-class mapping can be confirmed. The raw data is never committed (`.gitignore`: `data/raw/*`).

Then:

```bash
python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml   # -> data/processed/edge_iiotset + audit
python scripts/data/validate_dataset.py data/processed/edge_iiotset   # the automated part of the Phase 1 gate
```

`build_dataset.py` stops at the first dataset-specific piece that is still marked `TODO(A)`.
