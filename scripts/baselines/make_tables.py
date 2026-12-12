"""Result tables from the finished baseline runs: seed mean +- std per model and dataset.

    python scripts/baselines/make_tables.py                    # runs/baselines -> runs/baselines/results.md
    python scripts/baselines/make_tables.py runs/baselines --out docs/reports/baseline_results.md
    python scripts/baselines/make_tables.py --reference mamba_teacher --tau 0.95

Tables: full-flow macro-F1 / accuracy / macro-AUPRC, macro-F1 after k packets, the halting operating
point at one tau, per-class F1, an optional paired t-test over seeds against a reference model, and
the list of runs each number rests on. A JSON file with the same numbers is written next to it.
"""

from __future__ import annotations

import argparse
import sys

from spiky.baselines.results import write_results


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_root", nargs="?", default="runs/baselines")
    ap.add_argument("--out", help="Markdown file (default: <run_root>/results.md)")
    ap.add_argument("--tau", default="0.9", help="halting threshold of the operating-point table")
    ap.add_argument("--reference", help="model the paired t-test compares every other model with")
    a = ap.parse_args(argv)
    md, js, n = write_results(a.run_root, a.out, a.tau, a.reference)
    print(f"{n} finished runs -> {md} and {js}")
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
