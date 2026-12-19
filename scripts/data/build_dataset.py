"""PCAPs -> labelled, split, normalized data-contract shards + label audit (plan Phase 1).

    python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml                  # extract + assemble
    python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml --stage extract       # only extract
    python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml data.workers=8 data.max_captures=3

Stage 1 (extract) runs one process per capture in parallel and caches each capture's result under
data/interim/<dataset>/; a re-run skips captures that are already done, so it can be started while
captures are still downloading and simply run again when more arrive. Stage 2 (assemble) splits,
de-duplicates, caps, normalizes, writes <split>.npz + meta.json, validates them and writes the audit.
See spiky/data/build.py for the details; the dataset-specific rules live in spiky/data/labels/<dataset>.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from spiky.data.build import BuildSpec, build  # noqa: E402
from spiky.utils.config import load_config  # noqa: E402


def main(argv: list[str]) -> dict | list[dict]:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("overrides", nargs="*", help="dotlist overrides, e.g. data.workers=8")
    ap.add_argument("--stage", choices=["extract", "assemble", "all"], default="all")
    ap.add_argument("--force", action="store_true", help="re-extract every capture, ignoring the cache")
    a = ap.parse_args(argv)
    cfg = load_config(a.config, [o if "." in o.split("=")[0] else f"data.{o}" for o in a.overrides])
    spec = BuildSpec.from_config(cfg)
    return build(spec, stage=a.stage, force=a.force, log=lambda m: print(m, flush=True))


if __name__ == "__main__":
    main(sys.argv[1:])
