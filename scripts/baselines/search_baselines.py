"""Random hyper-parameter search for the baselines: the same budget for every model (plan Phase 2).

    python scripts/baselines/search_baselines.py                          # 20 trials each on CIC-IoT2023 val
    python scripts/baselines/search_baselines.py --models transformer snn
    python scripts/baselines/search_baselines.py --dataset edge_iiotset --trials 5 --epochs 3    # a rehearsal

Spaces and budget are in configs/baselines/search.yaml. Trial 0 is the default config. Trials are
compared on validation macro-F1 only; the winner is written to configs/baselines/tuned/<model>.yaml and
picked up by scripts/baselines/run_baselines.py. Finished trials are kept in runs/baselines_search/
and skipped on a rerun, so the search can be stopped and resumed.
"""

from __future__ import annotations

import argparse
import sys

from spiky.baselines.experiment import BASELINES
from spiky.baselines.search import DEFAULT_SEARCH_CONFIG, load_search_config, run_search


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=DEFAULT_SEARCH_CONFIG)
    ap.add_argument("--models", nargs="+", default=list(BASELINES))
    ap.add_argument("--dataset", help="default: search.dataset in the config (cic_iot2023)")
    ap.add_argument("--trials", type=int)
    ap.add_argument("--epochs", type=int, help="epochs per trial for the gradient-trained models")
    ap.add_argument("--run-root")
    ap.add_argument("--tuned-dir")
    ap.add_argument("--no-write", action="store_true", help="do not write the tuned config")
    ap.add_argument("--force", action="store_true", help="rerun finished trials")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)      # progress shows up at once in a redirected log
    cfg = load_search_config(a.config)
    for model in a.models:
        run_search(model, cfg, dataset=a.dataset, trials=a.trials, epochs=a.epochs, run_root=a.run_root,
                   tuned_dir=a.tuned_dir, force=a.force, write=not a.no_write)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
