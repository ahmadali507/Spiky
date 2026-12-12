# Tuned baseline configs

`scripts/baselines/search_baselines.py` writes one `<model>.yaml` here: the winning trial of the
random search (plan Phase 2), with the dataset, budget and validation score in its header.
`scripts/baselines/run_baselines.py` merges the file over `configs/model/<model>.yaml` and
`configs/train/baseline.yaml` whenever it exists, and records that it did in each run's `result.json`.

Empty until the search has run on the CIC-IoT2023 validation split: until then every baseline
trains with its default config. Commit the files the search writes; the five-seed results depend on them.
