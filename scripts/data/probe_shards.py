"""Data-quality probe for built shards: how learnable is each dataset, how much rests on the testbed-OS
shortcut features, and how far apart are the datasets (a model-free-ish check before any GPU training).

    python scripts/data/probe_shards.py                       # edge_iiotset and ton_iot -> docs/reports/shard_probe.md
    python scripts/data/probe_shards.py --per-class 4000

A gradient-boosted tree model (scikit-learn HistGradientBoosting) on per-flow summaries of the header
features (mean / std / min / max over the first 16 packets, plus length and the first packet's features).
Not a baseline for the paper (guide 03 has those); it only answers data questions:

* in-distribution macro-F1 on test (plain, and weighted with the per-flow `weight` = natural proportions);
* the same without TTL and TCP window, with them relative to the flow's first packet in the same direction
  (`data.shortcut_features: relative`, ADR 0008), and with *only* the raw two (plan 2.5 shortcut check);
* cross-dataset on the shared taxonomy: train on one dataset, test on the other, the target re-scaled to the
  source's train statistics (`renormalize`), over the shared classes both datasets have.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spiky.data.contract import HEADER_INDEX, N_HEADER, SHARED_CLASSES  # noqa: E402
from spiky.data.dataset import shortcut_view  # noqa: E402
from spiky.data.normalize import renormalize  # noqa: E402

K = 16
SHORTCUT = [HEADER_INDEX["ttl"], HEADER_INDEX["tcp_window"]]


def load(d: Path, split: str, label_key: str, per_class: int | None, seed: int, stats_to: dict | None = None):
    """Summaries of the stored header (`keep`) and of the `relative` view, labels, natural-proportion weights."""
    with np.load(d / f"{split}.npz") as z:
        y = z[label_key].astype(np.int64)
        w = z["weight"].astype(np.float64) if "weight" in z.files else np.ones(len(y))
        keep = np.flatnonzero(y >= 0)
        if per_class:
            rng = np.random.default_rng(seed)
            keep = np.concatenate([rng.permutation(keep[y[keep] == c])[:per_class] for c in np.unique(y[keep])])
            keep.sort()
        header = z["header"][keep].astype(np.float32)
        length = z["length"][keep].astype(np.int64)
    if stats_to is not None:
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        header = renormalize(header, length, meta["normalization"], stats_to)
    rel = shortcut_view(header, length, "relative")
    return {"keep": summarize(header, length), "relative": summarize(rel, length)}, y[keep], w[keep]


def summarize(header: np.ndarray, length: np.ndarray) -> np.ndarray:
    h = header[:, :K, :]
    m = (np.arange(K)[None, :] < np.minimum(length, K)[:, None]).astype(np.float32)[:, :, None]
    n = m.sum(1)
    mean = (h * m).sum(1) / n
    std = np.sqrt(np.maximum(((h - mean[:, None, :]) ** 2 * m).sum(1) / n, 0))
    big = np.float32(1e4)
    mn = np.where(m > 0, h, big).min(1)
    mx = np.where(m > 0, h, -big).max(1)
    return np.concatenate([mean, std, mn, mx, header[:, 0, :], np.log1p(length)[:, None].astype(np.float32)], 1)


def columns(drop: list[int] | None = None, only: list[int] | None = None) -> np.ndarray:
    """Column indices of `summarize` that use the given header features (5 blocks of N_HEADER + length)."""
    feats = set(range(N_HEADER))
    if only is not None:
        feats = set(only)
    if drop is not None:
        feats -= set(drop)
    cols = [b * N_HEADER + f for b in range(5) for f in sorted(feats)]
    return np.array(cols + ([5 * N_HEADER] if only is None else []))


# (row name, header view, summary columns): the three `data.shortcut_features` modes
VARIANTS = (("all header (keep)", "keep", columns()),
            ("without TTL, window (drop)", "keep", columns(drop=SHORTCUT)),
            ("TTL, window relative (relative)", "relative", columns()))


def fit_eval(Xtr, ytr, Xte, yte, wte, labels, seed):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import f1_score

    # learning_rate 0.1 diverged on TON_IoT's TTL/window-only input (train macro-F1 0.26); 0.05 does not
    clf = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05, class_weight="balanced",
                                         random_state=seed, early_stopping=False)
    clf.fit(Xtr, ytr)
    fit_f1 = f1_score(ytr, clf.predict(Xtr), average="macro", zero_division=0)
    if fit_f1 < 0.5:   # a probe that cannot fit its own training data measures the optimiser, not the data
        raise RuntimeError(f"probe fit failed: train macro-F1 {fit_f1:.3f}")
    p = clf.predict(Xte)
    return (f1_score(yte, p, labels=labels, average="macro", zero_division=0),
            f1_score(yte, p, labels=labels, average="macro", zero_division=0, sample_weight=wte),
            f1_score(yte, p, labels=labels, average=None, zero_division=0))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="+", default=["edge_iiotset", "ton_iot"])
    ap.add_argument("--processed", default=str(ROOT / "data" / "processed"))
    ap.add_argument("--per-class", type=int, default=3000, help="train flows per class (speed); test is whole")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "shard_probe.md"))
    a = ap.parse_args()
    t0 = time.time()
    P = Path(a.processed)
    metas = {d: json.loads((P / d / "meta.json").read_text(encoding="utf-8")) for d in a.datasets}
    lines = ["# Shard probe (data quality, not a paper baseline)", "",
             f"`python scripts/data/probe_shards.py --per-class {a.per_class}`: HistGradientBoosting on per-flow "
             f"summaries of the header features (first {K} packets); {a.per_class} train flows per class, whole "
             "test split. Macro-F1 on test, plain and weighted with `weight` (natural proportions).", ""]

    lines += ["## In-distribution (fine classes)", "",
              "| dataset | features | macro-F1 | weighted macro-F1 |", "|---|---|---:|---:|"]
    per_class_rows = []
    for d in a.datasets:
        Xtr, ytr, _ = load(P / d, "train", "label", a.per_class, a.seed)
        Xte, yte, wte = load(P / d, "test", "label", None, a.seed)
        labels = list(range(len(metas[d]["fine_classes"])))
        for name, view, cols in VARIANTS + (("only TTL, window", "keep", columns(only=SHORTCUT)),):
            f1, wf1, per = fit_eval(Xtr[view][:, cols], ytr, Xte[view][:, cols], yte, wte, labels, a.seed)
            lines.append(f"| {d} | {name} | {f1:.3f} | {wf1:.3f} |")
            if view == "keep" and name.startswith("all header"):
                per_class_rows.append((d, per))
            print(f"[probe] {d} {name}: macro-F1 {f1:.3f} (weighted {wf1:.3f})  {time.time() - t0:.0f}s", flush=True)
    lines += ["", "Per-class F1 (all header features):", ""]
    for d, per in per_class_rows:
        lines.append(f"- **{d}**: " + ", ".join(f"{c} {v:.2f}" for c, v in zip(metas[d]["fine_classes"], per,
                                                                                 strict=True)))

    if len(a.datasets) >= 2:
        lines += ["", "## Cross-dataset (shared taxonomy, no retraining; target re-scaled to the source's "
                      "train statistics)", "", "| train on | test on | features | shared classes | macro-F1 | in-dist. "
                      "macro-F1 on the same classes |", "|---|---|---|---|---:|---:|"]
        for src in a.datasets:
            for tgt in a.datasets:
                if src == tgt:
                    continue
                Xtr, ytr, _ = load(P / src, "train", "shared_label", a.per_class, a.seed)
                Xs, ys, ws = load(P / src, "test", "shared_label", None, a.seed)
                Xt, yt, wt = load(P / tgt, "test", "shared_label", None, a.seed,
                                  stats_to=metas[src]["normalization"])
                common = sorted(set(np.unique(ytr)) & set(np.unique(yt)))
                sel = np.isin(yt, common)
                sel_s = np.isin(ys, common)
                names = ", ".join(SHARED_CLASSES[c] for c in common)
                for fname, view, cols in VARIANTS:
                    f1, _, _ = fit_eval(Xtr[view][:, cols], ytr, Xt[view][sel][:, cols], yt[sel], wt[sel], common,
                                        a.seed)
                    f1_in, _, _ = fit_eval(Xtr[view][:, cols], ytr, Xs[view][sel_s][:, cols], ys[sel_s], ws[sel_s],
                                           common, a.seed)
                    lines.append(f"| {src} | {tgt} | {fname} | {names} | {f1:.3f} | {f1_in:.3f} |")
                    print(f"[probe] {src} -> {tgt} ({fname}): {f1:.3f} (in-dist {f1_in:.3f})  "
                          f"{time.time() - t0:.0f}s", flush=True)
    built = ", ".join(f"{d} @ {metas[d].get('git_commit', '?')} ({metas[d].get('built', '?')})" for d in a.datasets)
    lines += ["", f"Run time {time.time() - t0:.0f}s. Built from: {built}"]
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[probe] wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
