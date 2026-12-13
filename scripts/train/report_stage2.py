"""Collect the Edge-IIoTset numbers of every model into one Markdown report (Stage 2 sign-off).

    python scripts/train/report_stage2.py --out docs/reports/stage2_edge_iiotset.md \
        --run baselines=runs/baselines --run stage2=runs/stage2 --tuning runs/stage2_tune

Each `--run LABEL=ROOT` contributes the runs under ROOT/<dataset>/<model>/seed<k>/ (result.json,
eval_test.json, metrics.jsonl). For every model the table gives the test split (read once, at the
best-validation checkpoint): macro-F1 plain and at natural proportions, F1 after 1, 4 and 8 packets,
halting at tau = 0.9 (macro-F1 and mean packets read), the validation macro-F1 that selected the
checkpoint, the mean spike rate and the Stage 1 gate (every spiking module but the encoder in
[0.02, 0.5]). `--tuning` adds every tuning round's selection.json (validation only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

GATE = (0.02, 0.5)
TAU = "0.9"


def last_test_row(run: Path) -> dict:
    rows = [json.loads(ln) for ln in (run / "metrics.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    return next((r for r in reversed(rows) if any(k.startswith("test/") for k in r)), {})


def model_row(label: str, run: Path) -> dict | None:
    res = run / "result.json"
    if not res.exists():
        return None
    r = json.loads(res.read_text(encoding="utf-8"))
    if r.get("status") != "done":
        return {"label": label, "model": run.parent.name, "status": r.get("status")}
    ev = json.loads((run / "eval_test.json").read_text(encoding="utf-8")) if (run / "eval_test.json").exists() else {}
    full, w = ev.get("full", {}), ev.get("full_weighted", {})
    halt = (ev.get("halting") or {}).get(TAU, {})
    row = {"label": label, "model": run.parent.name, "status": "done", "params": r.get("n_params"),
           "val_f1": r.get("val_macro_f1"), "f1": full.get("macro_f1"), "wf1": w.get("macro_f1"),
           "f1@1": full.get("macro_f1@1"), "f1@4": full.get("macro_f1@4"), "f1@8": full.get("macro_f1@8"),
           "halt_f1": halt.get("macro_f1"), "halt_pk": halt.get("mean_packets_to_alert"),
           "best_epoch": r.get("best_epoch"), "per_class": ev.get("per_class_f1", {})}
    if (run / "metrics.jsonl").exists():
        t = last_test_row(run)
        if "test/spike_rate" in t:
            row["spike_rate"] = t["test/spike_rate"]
            mods = {k.split("/", 2)[2]: v for k, v in t.items() if k.startswith("test/spike_rate/")}
            row["gate_fail"] = sorted(m for m, v in mods.items()
                                      if not m.endswith("encoder") and not (GATE[0] <= v <= GATE[1]))
    return row


def rounds_lines(r: dict) -> list[str]:
    """The tuning table of a chained search (scripts/kaggle/run_batch.py writes rounds.json): one row per run,
    validation macro-F1 only, the reference of each round marked, and the values carried into the final runs."""
    lines = ["## Stage 2 tuning (validation macro-F1 only; rounds in plan order, each winner carried forward)", "",
             "| round | setting | value | val macro-F1 | |", "|---|---|---:|---:|---|"]
    for rd in r["rounds"]:
        for x in rd["runs"]:
            mark = ("reference" if x.get("reference") else "") + (", chosen" if x["value"] == rd["winner"] else "")
            f1 = x.get("val_macro_f1")
            lines.append(f"| {rd['round']} | `{rd['key']}` | {x['value']} | "
                         f"{'failed' if f1 is None else f'{f1:.4f}'} | {mark.strip(', ')} |")
    lines += ["", "Chosen for the final runs: " + ", ".join(f"`{k}` = {v}" for k, v in r["chosen"].items()), ""]
    return lines


def fmt(v, nd=3):
    return "—" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="append", default=[], metavar="LABEL=ROOT")
    ap.add_argument("--tuning", default=None,
                    help="tuning output: a folder with rounds.json (chained search), else one selection.json per round")
    ap.add_argument("--dataset", default="edge_iiotset")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rows = []
    for item in a.run:
        label, _, root = item.partition("=")
        base = Path(root) / a.dataset
        if not base.exists():
            continue
        for mdir in sorted(p for p in base.iterdir() if p.is_dir()):
            row = model_row(label, mdir / f"seed{a.seed}")
            if row:
                rows.append(row)
    done = [r for r in rows if r["status"] == "done"]
    lines = [f"## Test split, {a.dataset}, seed {a.seed}", "",
             "Best-validation checkpoint; test read once. Macro-F1 over the classes present (ADR 0008); "
             "weighted = natural class proportions; halting at tau = " + TAU + ".", "",
             "| stage | model | params | val macro-F1 | test macro-F1 | weighted | F1@1 | F1@4 | F1@8 | "
             "halting F1 | packets read | spike rate | Stage 1 gate |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in sorted(done, key=lambda x: -(x["f1"] or 0)):
        gate = "—" if "gate_fail" not in r else ("pass" if not r["gate_fail"] else f"fail ({len(r['gate_fail'])})")
        lines.append(f"| {r['label']} | {r['model']} | {fmt(r['params'])} | {fmt(r['val_f1'])} | {fmt(r['f1'])} | "
                     f"{fmt(r['wf1'])} | {fmt(r['f1@1'])} | {fmt(r['f1@4'])} | {fmt(r['f1@8'])} | "
                     f"{fmt(r['halt_f1'])} | {fmt(r['halt_pk'], 1)} | {fmt(r.get('spike_rate'))} | {gate} |")
    for r in rows:
        if r["status"] != "done":
            lines.append(f"| {r['label']} | {r['model']} | | | {r['status']} | | | | | | | | |")
    fails = [r for r in done if r.get("gate_fail")]
    if fails:
        lines += ["", "Spiking modules outside the gate [0.02, 0.5] (test split):", ""]
        lines += [f"- {r['label']} / {r['model']}: {', '.join(r['gate_fail'])}" for r in fails]
    if done and done[0]["per_class"]:
        classes = list(done[0]["per_class"])
        lines += ["", "Per-class test F1:", "", "| stage | model | " + " | ".join(classes) + " |",
                  "|---|---|" + "---:|" * len(classes)]
        for r in sorted(done, key=lambda x: -(x["f1"] or 0)):
            lines.append(f"| {r['label']} | {r['model']} | "
                         + " | ".join(fmt(r["per_class"].get(c), 2) for c in classes) + " |")
    rounds = Path(a.tuning) / "rounds.json" if a.tuning else None
    if rounds and rounds.exists():
        lines += ["", *rounds_lines(json.loads(rounds.read_text(encoding="utf-8")))]
    elif a.tuning and Path(a.tuning).exists():
        lines += ["", "## Stage 2 tuning (validation macro-F1 only; plan order kd, state, halt, sparse)", ""]
        for rd in sorted(p for p in Path(a.tuning).iterdir() if (p / "selection.json").exists()):
            sel = json.loads((rd / "selection.json").read_text(encoding="utf-8"))
            lines += [f"**{rd.name}**: winner `{sel['winner']['tag']}`", "",
                      "| tag | kd | state | halt | sparse | val macro-F1 | best epoch |",
                      "|---|---:|---:|---:|---:|---:|---:|"]
            for x in sel["runs"]:
                lines.append(f"| {x['tag']} | {x['lambda_kd']} | {x['lambda_state']} | {x['lambda_halt']} | "
                             f"{x['lambda_sparse']} | {x['val_macro_f1']:.4f} | {x['best_epoch']} |")
            lines.append("")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[report] {len(done)} finished runs -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
