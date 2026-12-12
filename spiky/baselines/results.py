"""Collect finished baseline runs and render the result tables (seed mean +- std, plan Section 5).

Reads `<run_root>/<dataset>/<model>/seed<k>/{result.json, eval_test.json}` as written by
`spiky.baselines.experiment.run_job` and produces, per dataset:

  * full-flow accuracy, macro-F1 and macro-AUPRC per model                      (RQ1)
  * macro-F1 after k packets, k in the sweep                                    (RQ2)
  * the halting operating point at one tau: macro-F1 at the alert, mean
    packets-to-alert, earliness ratio on flows of 8+ packets                    (RQ2)
  * per-class F1
  * optionally a paired t-test over seeds against a reference model

Numbers are the mean over the seeds found, +- the sample standard deviation, with the seed count,
so a table built from an unfinished sweep says so itself.

Owner: Person A. CLI: scripts/baselines/make_tables.py.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from spiky.baselines.experiment import BASELINES, REFERENCE_MODELS
from spiky.eval.cross_dataset import DATASETS
from spiky.eval.stats import mean_std, paired_t_test
from spiky.metrics.classification import K_SWEEP


def collect(run_root: str | Path) -> list[dict]:
    """One row per finished job: its result.json plus the full test evaluation under `eval`."""
    rows = []
    for p in sorted(Path(run_root).glob("*/*/seed*/result.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        ev = p.parent / "eval_test.json"
        r["eval"] = json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None
        if r.get("status") == "done" and r["eval"] is not None:
            rows.append(r)
    return rows


def _order(found: set[str], preferred: tuple[str, ...]) -> list[str]:
    return [x for x in preferred if x in found] + sorted(found - set(preferred))


def _finite(values) -> list[float]:
    return [float(v) for v in values if v is not None and not math.isnan(float(v))]


def _cell(values, digits: int = 3) -> str:
    v = _finite(values)
    if not v:
        return "–"
    m, s = mean_std(v)
    return f"{m:.{digits}f} ± {s:.{digits}f} ({len(v)})" if len(v) > 1 else f"{m:.{digits}f} (1)"


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def aggregate(rows: list[dict], tau: str = "0.9") -> dict:
    """{dataset: {model: {metric: [values over seeds]}}} for every scalar the tables use."""
    agg: dict = {}
    for r in sorted(rows, key=lambda r: r["seed"]):
        e, m = r["eval"], agg.setdefault(r["dataset"], {}).setdefault(r["model"], {})

        def add(key: str, value, m=m) -> None:
            m.setdefault(key, []).append(value)

        add("seed", r["seed"])
        add("acc", e["full"]["acc"])
        add("macro_f1", e["full"]["macro_f1"])
        add("macro_auprc", e.get("auprc", {}).get("macro"))
        add("weighted_macro_f1", e.get("full_weighted", {}).get("macro_f1"))
        for key, val in r.items():          # cross-dataset tests of a shared-label run (RQ4)
            if key.startswith("cross_") and isinstance(val, dict):
                add(f"{key}/macro_f1", val.get("macro_f1"))
                add(f"{key}/weighted_macro_f1", val.get("weighted_macro_f1"))
        add("seconds", r.get("seconds"))
        add("size", r.get("n_params", r.get("n_trees")))
        for k in K_SWEEP:
            add(f"macro_f1@{k}", e["full"].get(f"macro_f1@{k}"))
        h = e.get("halting", {}).get(tau)
        if h:
            add("halt_macro_f1", h["macro_f1"])
            add("halt_mpa", h["mean_packets_to_alert"])
            add("halt_earliness", h["earliness_ratio_8plus"])
        for cls, f1 in e.get("per_class_f1", {}).items():
            add(f"class/{cls}", f1)
    return agg


def render(rows: list[dict], tau: str = "0.9", reference: str | None = None, title: str = "Baseline results") -> str:
    """The Markdown report."""
    if not rows:
        return f"# {title}\n\nNo finished runs found.\n"
    agg = aggregate(rows, tau)
    datasets = _order(set(agg), DATASETS)
    models = _order({m for d in agg.values() for m in d}, (*BASELINES, *REFERENCE_MODELS))
    out = [f"# {title}", "",
           "Test split, best-validation checkpoint. Cells are mean ± sample std over seeds (number of seeds). "
           "Macro-F1 averages over the classes present in the test split (or predicted); weighted numbers use "
           "the per-flow natural-proportion weights of the capped splits.", ""]

    out += ["## Full flow (RQ1)", ""]
    for metric, label in (("macro_f1", "Macro-F1"), ("weighted_macro_f1", "Macro-F1 at natural proportions"),
                          ("acc", "Accuracy"), ("macro_auprc", "Macro-AUPRC")):
        out += [f"**{label}**", "",
                _table(["model", *datasets],
                       [[m, *[_cell(agg[d].get(m, {}).get(metric, [])) for d in datasets]] for m in models]), ""]

    cross = sorted({k[: -len("/macro_f1")] for d in agg.values() for m in d.values() for k in m
                    if k.startswith("cross_") and k.endswith("/macro_f1") and "weighted" not in k})
    if cross:
        cols = [(d, c) for d in datasets for c in cross if c != f"cross_{d}"
                and any(agg[d][m].get(f"{c}/macro_f1") for m in agg[d])]
        out += ["## Cross-dataset (RQ4): shared taxonomy, trained on the row's dataset, tested on another", "",
                "Target re-scaled to the training statistics; scored on the classes the training split has.", "",
                _table(["model", *[f"{d} -> {c[6:]}" for d, c in cols]],
                       [[m, *[_cell(agg[d].get(m, {}).get(f"{c}/macro_f1", [])) for d, c in cols]] for m in models]),
                ""]

    out += ["## Macro-F1 after k packets (RQ2)", ""]
    for d in datasets:
        out += [f"**{d}**", "",
                _table(["model", *[f"k={k}" for k in K_SWEEP]],
                       [[m, *[_cell(agg[d][m].get(f"macro_f1@{k}", [])) for k in K_SWEEP]]
                        for m in models if m in agg[d]]), ""]

    out += [f"## Halting at tau = {tau} (RQ2)", "",
            "Alert at the first packet with p_halt > tau, or at the flow's end. `xgboost_prefix` has no "
            "trained halting head: its p_halt is the top-2 probability margin.", ""]
    for d in datasets:
        out += [f"**{d}**", "",
                _table(["model", "macro-F1 at alert", "mean packets to alert", "earliness ratio (8+ packets)"],
                       [[m, _cell(agg[d][m].get("halt_macro_f1", [])), _cell(agg[d][m].get("halt_mpa", []), 2),
                         _cell(agg[d][m].get("halt_earliness", []))] for m in models if m in agg[d]]), ""]

    out += ["## Per-class F1", ""]
    for d in datasets:
        present = [m for m in models if m in agg[d]]
        classes = list(dict.fromkeys(k[6:] for m in present for k in agg[d][m] if k.startswith("class/")))
        out += [f"**{d}**", "",
                _table(["class", *present],
                       [[c, *[_cell(agg[d][m].get(f"class/{c}", [])) for m in present]] for c in classes]), ""]

    if reference:
        out += [f"## Paired t-test over seeds against `{reference}` (macro-F1)", "",
                "Difference = model − reference on the seeds both have; the plan's pass rule is the expected "
                "sign and p < 0.05.", ""]
        body = []
        for d in datasets:
            ref = agg[d].get(reference)
            for m in models:
                if ref is None or m == reference or m not in agg[d]:
                    continue
                a = dict(zip(agg[d][m]["seed"], agg[d][m]["macro_f1"], strict=True))
                b = dict(zip(ref["seed"], ref["macro_f1"], strict=True))
                common = sorted(set(a) & set(b))
                if len(common) < 2:
                    body.append([d, m, "–", "–", str(len(common))])
                    continue
                t = paired_t_test([a[s] for s in common], [b[s] for s in common])
                body.append([d, m, f"{t['mean_diff']:+.3f}", f"{t['p']:.3g}", str(t["n"])])
        out += [_table(["dataset", "model", "mean difference", "p", "seeds"], body), ""]

    out += ["## Runs", ""]
    body = []
    for d in datasets:
        for m in models:
            if m in agg[d]:
                a = agg[d][m]
                size = _finite(a["size"])
                unit = "trees" if m == "xgboost_prefix" else "parameters"
                body.append([d, m, ", ".join(str(s) for s in a["seed"]),
                             f"{int(size[0]):,} {unit}" if size else "–", _cell(a["seconds"], 0)])
    out += [_table(["dataset", "model", "seeds done", "size", "seconds per run"], body), ""]
    return "\n".join(out)


def summary_json(rows: list[dict], tau: str = "0.9") -> dict:
    """{dataset: {model: {metric: {mean, std, n}}}}: the same numbers as the tables, machine-readable."""
    out: dict = {}
    for d, per_model in aggregate(rows, tau).items():
        for m, metrics in per_model.items():
            cell = out.setdefault(d, {}).setdefault(m, {"seeds": metrics["seed"]})
            for key, values in metrics.items():
                v = _finite(values) if key != "seed" else []
                if v:
                    mean, std = mean_std(v)
                    cell[key] = {"mean": mean, "std": std, "n": len(v)}
    return out


def write_results(run_root: str | Path, out_md: str | Path | None = None, tau: str = "0.9",
                  reference: str | None = None) -> tuple[Path, Path, int]:
    """Write results.md and results.json; returns their paths and the number of runs they cover."""
    run_root = Path(run_root)
    rows = collect(run_root)
    md = Path(out_md) if out_md else run_root / "results.md"
    js = md.with_suffix(".json")
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render(rows, tau, reference), encoding="utf-8")
    js.write_text(json.dumps(summary_json(rows, tau), indent=2), encoding="utf-8")
    return md, js, len(rows)
