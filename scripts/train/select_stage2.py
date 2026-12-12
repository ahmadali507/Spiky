"""Rank the Stage 2 tuning runs of one round by validation macro-F1 (never test) and name the winner.

    python scripts/train/select_stage2.py runs/stage2_tune/r1 [--model spiking_mamba] [--dataset edge_iiotset]

Each variant is a folder <round>/<tag>/<dataset>/<model>/seed<k>/ written by the Kaggle batch runner.
Prints a table (tag, the variant's overrides, val macro-F1, val spike rate, Stage 1 gate) and writes
<round>/selection.json. Ties within 0.002 go to the tag that sorts first: name the reference variant so it does (e.g. `0ref`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("round_dir")
    ap.add_argument("--model", default="spiking_mamba")
    ap.add_argument("--dataset", default="edge_iiotset")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rd = Path(a.round_dir)
    rows = []
    for tag_dir in sorted(p for p in rd.iterdir() if p.is_dir()):
        run = tag_dir / a.dataset / a.model / f"seed{a.seed}"
        res = run / "result.json"
        if not res.exists():
            print(f"[select] {tag_dir.name}: no result ({run})")
            continue
        r = json.loads(res.read_text(encoding="utf-8"))
        if r.get("status") != "done":
            print(f"[select] {tag_dir.name}: {r.get('status')}")
            continue
        ev = json.loads((run / "eval_val.json").read_text(encoding="utf-8")) if (run / "eval_val.json").exists() else {}
        cfg = json.loads((run / "config.json").read_text(encoding="utf-8")) if (run / "config.json").exists() else {}
        d = (cfg.get("train") or {}).get("distill") or {}
        rows.append({"tag": tag_dir.name, "val_macro_f1": float(r["val_macro_f1"]),
                     "lambda_kd": d.get("lambda_kd"), "lambda_state": d.get("lambda_state"),
                     "lambda_halt": (cfg.get("train") or {}).get("lambda_halt"),
                     "lambda_sparse": d.get("lambda_sparse"), "best_epoch": r.get("best_epoch"),
                     "val_halting": ev.get("halting", {}).get("0.9") if isinstance(ev.get("halting"), dict) else None})
    if not rows:
        print("[select] no finished runs")
        return 1
    best = max(rows, key=lambda x: x["val_macro_f1"])
    winner = next(x for x in rows if x["val_macro_f1"] >= best["val_macro_f1"] - 0.002)
    print("| tag | kd | state | halt | sparse | val macro-F1 | best epoch |\n|---|---:|---:|---:|---:|---:|---:|")
    for x in rows:
        mark = " **" if x is winner else ""
        print(f"| {x['tag']}{mark} | {x['lambda_kd']} | {x['lambda_state']} | {x['lambda_halt']} | "
              f"{x['lambda_sparse']} | {x['val_macro_f1']:.4f} | {x['best_epoch']} |")
    (rd / "selection.json").write_text(json.dumps({"winner": winner, "runs": rows}, indent=2) + "\n", encoding="utf-8")
    print(f"[select] winner {winner['tag']} (val macro-F1 {winner['val_macro_f1']:.4f}) -> {rd / 'selection.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
