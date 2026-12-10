"""Check a processed dataset directory against the data contract (the automated Phase 1 gate).

    python scripts/data/validate_dataset.py data/processed/edge_iiotset
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from spiky.data.shards import validate_dataset


def main(argv: list[str]) -> int:
    out = Path(argv[0])
    report = validate_dataset(out)
    ok = True
    for name, problems in report.items():
        status = "ok" if not problems else "FAIL"
        ok &= not problems
        print(f"{status:4s} {name}" + ("".join(f"\n       - {p}" for p in problems)))
    meta = out / "meta.json"
    if meta.exists():
        m = json.loads(meta.read_text(encoding="utf-8"))
        print(f"dataset {m.get('dataset')}  fine classes {len(m.get('fine_classes', []))}  "
              f"class_counts {m.get('class_counts')}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
