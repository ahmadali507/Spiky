"""Write the Phase 0 synthetic probe set.

    python scripts/make_synthetic.py [--n 1000] [--seed 0] [--out data/synthetic]
"""

import argparse
import json

from spiky.data.synthetic import write_dataset

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="data/synthetic")
    a = ap.parse_args()
    meta = write_dataset(a.out, n_flows=a.n, seed=a.seed)
    print(json.dumps({k: meta[k] for k in ("dataset", "n_flows", "class_counts")}, indent=2))
