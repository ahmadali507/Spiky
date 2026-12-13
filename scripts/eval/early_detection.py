"""RQ2 early-detection evaluation of streaming checkpoints (definitions: spiky/eval/early_detection.py, ADR 0012).

    python scripts/eval/early_detection.py --run-root runs/baselines \
        --models spiking_mamba spiking_ssm_nonselective mamba_teacher --out runs/rq2_early_detection/stage1
    python scripts/eval/early_detection.py stage2=runs/stage2/edge_iiotset/spiking_mamba/seed0 \
        teacher=runs/baselines/edge_iiotset/mamba_teacher/seed0 --out runs/rq2_early_detection/stage2 \
        --report docs/reports/rq2_early_detection_stage2_tables.md

Each run is a folder with best.pt (or a .pt file), optionally as LABEL=PATH. The checkpoint's config gives the
model class, the input view (`data.shortcut_features`) and, unless --data-dir is given, the dataset folder.

For every run and split (val and test by default) the script makes one inference pass (torch.no_grad, eval
mode), recomputes the standard harness numbers and compares them with the run's stored eval_<split>.json,
then computes the early-detection statistics over the tau grid. Every operating point is chosen on
validation (lowest tau whose validation benign false-alarm rate is within each budget, and the decide-once
macro-F1 maximiser) and read on test. Test numbers carry stratified bootstrap 95% CIs (the same resamples
for every model). Written to --out (git-ignored, under runs/): per-run outputs_<split>.npz (the per-packet
predictions, re-usable with --reuse-outputs), <label>/early_detection.json, early_detection.json,
early_detection.md and, if matplotlib is installed, tradeoff_test.png. --report also writes the Markdown to
a tracked location.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spiky.eval import early_detection as ed  # noqa: E402

REPRO_KEYS = ("macro_f1", "macro_f1@1", "macro_f1@2", "macro_f1@4", "macro_f1@8")
REPRO_TAU = "0.9"
HALT_KEYS = ("macro_f1", "mean_packets_to_alert", "frac_alerted_before_end")


# ---- runs and inference -----------------------------------------------------------------------------------
def resolve_runs(items: list[str], run_root: str | None, models: list[str], dataset: str, seed: int
                 ) -> list[tuple[str, Path]]:
    runs: list[tuple[str, Path]] = []
    for it in items:
        label, sep, path = it.partition("=")
        if not sep:
            label, path = "", it
        runs.append((label, Path(path)))
    if run_root:
        runs += [("", Path(run_root) / dataset / m / f"seed{seed}") for m in models]
    out, seen = [], set()
    for label, path in runs:
        ck = path if path.suffix == ".pt" else path / "best.pt"
        if not ck.exists():
            raise FileNotFoundError(f"no checkpoint at {ck}")
        if not label:
            label = ck.parent.parent.name if ck.parent.name.startswith("seed") else ck.parent.name
        if label in seen:
            raise ValueError(f"two runs are labelled {label!r}: name them LABEL=PATH")
        seen.add(label)
        out.append((label, ck))
    return out


def fingerprint(*paths: Path) -> str:
    return ";".join(f"{p.resolve()}:{p.stat().st_size}:{p.stat().st_mtime_ns}" for p in paths)


def infer_split(ck_path: Path, data_dir: Path, split: str, device: str, batch_size: int, cache: Path,
                reuse: bool) -> tuple[ed.PacketOutputs, dict]:
    """Per-packet outputs of one checkpoint on one split, plus the standard harness result (cached)."""
    shard = data_dir / f"{split}.npz"
    fp = fingerprint(ck_path, shard)
    npz, js = cache / f"outputs_{split}.npz", cache / f"harness_{split}.json"
    if reuse and npz.exists() and js.exists():
        po, extra = ed.PacketOutputs.load(npz)
        if str(extra.get("fingerprint")) == fp:
            print(f"[early] reuse {npz}")
            return po, json.loads(js.read_text(encoding="utf-8"))
    import torch
    from torch.utils.data import DataLoader

    from spiky.data import NPZFlowDataset, collate_flows
    from spiky.data.dataset import load_meta
    from spiky.eval.harness import collect_outputs, evaluate
    from spiky.utils.checkpoint import load_checkpoint

    model, _, ck = load_checkpoint(ck_path, device)
    cfg = ck.get("config") or {}
    view = cfg.get("data", {}).get("shortcut_features", "keep")
    label_key = cfg.get("data", {}).get("label_key", "label")
    ds = NPZFlowDataset(shard, label_key, view)
    classes = load_meta(data_dir / "meta.json")["fine_classes"]
    dl = DataLoader(ds, batch_size=batch_size, shuffle=False, collate_fn=collate_flows)
    t0 = time.time()
    with torch.no_grad():
        outputs = collect_outputs(model, dl, device, label_key)
    secs = time.time() - t0
    harness = evaluate(outputs, len(classes), classes, weights=ds.weights)
    harness.update({"inference_seconds": secs, "device": str(device), "shortcut_features": view, "split": split})
    po = ed.PacketOutputs.from_outputs(outputs, ds.weights)
    cache.mkdir(parents=True, exist_ok=True)
    po.save(npz, fingerprint=fp)
    js.write_text(json.dumps(harness, indent=2), encoding="utf-8")
    print(f"[early] {ck_path.parent.name}/{split}: {po.n} flows in {secs:.1f}s on {device}")
    del model
    if str(device).startswith("cuda"):
        torch.cuda.empty_cache()
    return po, harness


def reproduction(harness: dict, stored_path: Path) -> dict:
    """The harness numbers recomputed here next to the ones stored with the run."""
    def pick(r: dict) -> dict:
        h = (r.get("halting") or {}).get(REPRO_TAU, {})
        return {**{k: r.get("full", {}).get(k) for k in REPRO_KEYS},
                **{f"halt{REPRO_TAU}_{k}": h.get(k) for k in HALT_KEYS}}
    now = pick(harness)
    out = {"recomputed": now, "stored": None, "max_abs_diff": None}
    if stored_path.exists():
        st = pick(json.loads(stored_path.read_text(encoding="utf-8")))
        out["stored"] = st
        diffs = [abs(now[k] - st[k]) for k in now if now[k] is not None and st[k] is not None]
        out["max_abs_diff"] = max(diffs) if diffs else None
    return out


# ---- Markdown -------------------------------------------------------------------------------------------------
def pct(d, nd: int = 1, ci: bool = True) -> str:
    if not isinstance(d, dict) or d.get("value") is None or np.isnan(d["value"]):
        return "—"
    s = f"{100 * d['value']:.{nd}f}"
    if ci and not np.isnan(d.get("lo", np.nan)):
        s += f" [{100 * d['lo']:.{nd}f}, {100 * d['hi']:.{nd}f}]"
    return s


def num(d, nd: int = 2, ci: bool = True) -> str:
    if not isinstance(d, dict) or d.get("value") is None or np.isnan(d["value"]):
        return "—"
    s = f"{d['value']:.{nd}f}"
    if ci and not np.isnan(d.get("lo", np.nan)):
        s += f" [{d['lo']:.{nd}f}, {d['hi']:.{nd}f}]"
    return s


def far_cell(b: dict) -> str:
    """Flow-level false-alarm rate with its count and exact (Clopper-Pearson) 95% interval."""
    if not b or "false_alarm_flow_exact" not in b:
        return "—"
    return f"{b['false_alarm_flows']}/{b['n']}: {pct(b['false_alarm_flow_exact'], 3)}"


def stat_row(name: str, s: dict) -> str:
    """One group's row; per-class rows show the exact interval of their rates (pooled rows: bootstrap)."""
    if not s.get("n"):
        return f"| {name} | 0 | | | | | | | | |"
    r = {k: s.get(f"{k}_exact", s[k]) for k in ("detected", "correct_class", "early")}
    return (f"| {name} | {s['n']} | {pct(r['detected'])} | {pct(r['correct_class'])} | {pct(r['early'])} | "
            f"{num(s['pta_mean'])} | {num(s['pta_median'], 0, False)} | {num(s['pta_p90'], 0, False)} | "
            f"{num(s['pta_frac_mean'])} | {pct(s['end_detected'], ci=False)} |")


def class_rows(op: dict, which: str) -> list[str]:
    return [stat_row(name, e[which]) for name, e in op["per_class"].items()]


def render(all_res: dict) -> str:
    meta = all_res["meta"]
    runs = all_res["runs"]
    any_res = next(iter(runs.values()))["early"]
    hb, rule = any_res["headline_budget"], any_res["headline_rule"]
    L = [f"# RQ2 early detection — {meta['dataset']}", "",
         f"Generated by `scripts/eval/early_detection.py` ({meta['git_commit']}, {meta['when']}). Definitions: "
         "`spiky/eval/early_detection.py`, ADR 0012. Monitor policy: an attack alarm is a packet with "
         "p_halt > tau and an attack class; the first alarm is the alert. Every tau below was chosen on "
         f"validation; test is read at it. 95% bootstrap CIs over flows ({any_res['n_boot']} replicates, seed "
         f"{any_res['boot_seed']}, stratified by class x length bucket) on test; per-class detected / correct class / "
         "early and false-alarm counts carry exact (Clopper-Pearson) intervals instead. Rates in %. 'Long' = flows "
         "with "
         f">= {any_res['early_min_len']} stored packets.", "",
         "## Class counts", "", "| class | val | test | val long | test long |", "|---|---:|---:|---:|---:|"]
    cc, lc = any_res["class_counts"], any_res["long_class_counts"]
    for i, c in enumerate(any_res["class_names"]):
        tag = " (benign)" if i == any_res["benign"] else ""
        L.append(f"| {c}{tag} | {cc['val'][i]} | {cc.get('test', ['—'] * 99)[i]} "
                 f"| {lc['val'][i]} | {lc.get('test', ['—'] * 99)[i]} |")
    test = "test" if "test" in any_res["sweep"] else "val"
    L += ["", f"## Headline ({test}): tau chosen on validation, benign false-alarm budget {100 * hb:g}%, then the "
          "highest validation macro correct-class alert rate", "",
          "Macro = unweighted mean over the attack classes with flows in the group. FAR = benign (Normal) flows with "
          "an attack alarm at any packet (count / flows: rate, exact 95% interval); natural = weighted to natural "
          "proportions; packet FAR = benign packets "
          "carrying an attack alarm. Detected = any attack alarm; correct class = the first alarm names the true "
          "class; early = detected before the last stored packet; end-of-flow = the plain classifier after the last "
          "packet, no tau (reference).", "",
          "**All flows**", "",
          "| model | tau | val FAR | FAR | FAR natural | packet FAR | detected | correct class | early | packets to "
          "alert | end-of-flow correct |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    long_rows = []
    for label, r in runs.items():
        e = r["early"]
        op = e["operating_points"][rule]
        t = op[test]
        sel = op["selection"]
        flag = "" if sel["budget_met"] else " (budget not met)"
        ml, ma, b = t.get("macro_long", {}), t.get("macro", {}), t.get("benign", {})
        L.append(f"| {label} | {op['tau']:g}{flag} | {100 * sel['val_false_alarm_flow']:.2f} | "
                 f"{far_cell(b)} | {pct(b.get('false_alarm_flow_weighted'), 2)} | "
                 f"{pct(b.get('false_alarm_packet'), 3)} | {pct(ma.get('detected'))} | {pct(ma.get('correct_class'))} "
                 f"| {pct(ma.get('early'))} | {num(ma.get('pta_mean'))} | {pct(ma.get('end_correct'), ci=False)} |")
        long_rows.append(f"| {label} | {op['tau']:g} | {ml.get('n_classes', 0)} | {pct(ml.get('detected'))} | "
                         f"{pct(ml.get('correct_class'))} | {pct(ml.get('early'))} | {num(ml.get('pta_mean'))} | "
                         f"{num(ml.get('pta_frac_mean'))} | {pct(ml.get('end_correct'), ci=False)} |")
    L += ["", f"**Flows with >= {any_res['early_min_len']} packets (the early-detection table)**", "",
          "| model | tau | attack classes | detected | correct class | early | packets to alert | fraction of length | "
          "end-of-flow correct |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|", *long_rows]
    L += ["", "## Every operating point (all chosen on validation)", "",
          "| model | rule | tau | val FAR | FAR | packet FAR | detected, macro all | correct class, macro all | "
          "detected, macro long | packets to alert, macro all | decide-once macro-F1 |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, r in runs.items():
        e = r["early"]
        for op in e["operating_points"].values():
            t, sel = op[test], op["selection"]
            valfar = e["sweep"]["val"][ed.tau_key(op["tau"])]["benign"]["false_alarm_flow"]["value"]
            flag = "" if sel["budget_met"] in (True, None) else " (not met)"
            L.append(f"| {label} | {sel['rule']}{flag} | {op['tau']:g} | {100 * valfar:.2f} | "
                     f"{far_cell(t['benign'])} | {pct(t['benign']['false_alarm_packet'], 3)} | "
                     f"{pct(t['macro'].get('detected'))} | {pct(t['macro'].get('correct_class'))} | "
                     f"{pct(t.get('macro_long', {}).get('detected'))} | {num(t['macro'].get('pta_mean'))} | "
                     f"{t['decide_macro_f1']:.3f} |")
    hdr = ("| class | n | detected | correct class | early | packets to alert | median | p90 | fraction of length | "
           "end-of-flow detected |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, r in runs.items():
        e = r["early"]
        op = e["operating_points"][rule]
        t = op[test]
        L += ["", f"## {label} (tau = {op['tau']:g}, {test})", "", f"Checkpoint `{r['checkpoint']}`, model "
              f"`{r['model']}`, view `{r['shortcut_features']}`.", "",
              f"**Long flows (>= {e['early_min_len']} packets): the early-detection table**", "", *hdr,
              *class_rows(t, "long"), stat_row("pooled", t.get("pooled_long", {})),
              "", "**All flows**", "", *hdr, *class_rows(t, "all"), stat_row("pooled", t["pooled"]),
              "", "**By stored flow length**", "",
              "| packets | attack flows | detected | correct class | early | packets to alert | fraction of length | "
              "benign flows | FAR | packet FAR |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for bname, row in t["buckets"].items():
            a, b = row.get("attack", {}), row.get("benign", {})
            L.append(f"| {bname} | {a.get('n', 0)} | {pct(a.get('detected'))} | {pct(a.get('correct_class'))} | "
                     f"{pct(a.get('early'))} | {num(a.get('pta_mean'))} | {num(a.get('pta_frac_mean'))} | "
                     f"{b.get('n', 0)} | {far_cell(b)} | {pct(b.get('false_alarm_packet'), 3)} |")
        L += ["", f"**tau sweep (a curve on {test}, not a tuned result; val FAR is what selection reads)**", "",
              "| tau | val FAR | val correct class | FAR | packet FAR | detected | correct class | early | packets "
              "to alert | detected, long | correct class, long | decide-once macro-F1 | decide-once packets read |",
              "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for tk, s in e["sweep"][test].items():
            v = e["sweep"]["val"][tk]
            alln = s["pooled"]["n"] + s["benign"]["n"]
            dpk = (s["pooled"]["decide_pta_mean"]["value"] * s["pooled"]["n"]
                   + _benign_decide_pta(r, test, tk) * s["benign"]["n"]) / alln
            mlong = s.get("macro_long", {})
            L.append(f"| {tk} | {100 * v['benign']['false_alarm_flow']['value']:.2f} | "
                     f"{pct(v['macro']['correct_class'], ci=False)} | "
                     f"{far_cell(s['benign'])} | {pct(s['benign']['false_alarm_packet'], 3)} | "
                     f"{pct(s['macro']['detected'])} | {pct(s['macro']['correct_class'])} | "
                     f"{pct(s['macro']['early'])} | {num(s['macro']['pta_mean'])} | {pct(mlong.get('detected'))} | "
                     f"{pct(mlong.get('correct_class'))} | {s['decide_macro_f1']:.3f} | {dpk:.2f} |")
        L.append("")
        L.append("Columns without 'long' are macro over attack classes, all flows. tau = 0: every packet counts "
                 "(alert on the first attack-class prediction; the halting head is not used).")
    if all_res.get("paired"):
        pr = all_res["paired"]
        L += ["", f"## Paired differences: {pr['reference']} minus each model ({pr['split']})", "",
              "Each model at its own validation-selected headline tau; macro over attack classes; percentage points "
              "(packets for packets to alert); 95% paired bootstrap interval (same resamples for both models). An "
              "interval that excludes 0 is a difference on this split and seed, not across seeds.", "",
              "| model | detected | correct class | early | packets to alert | detected, long | correct class, long "
              "| early, long | packets to alert, long |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for lb, d in pr["diffs"].items():
            cells = [pct(d[g][k], 1) if k != "pta_mean" else num(d[g][k], 2)
                     for g in ("all", "long") for k in ed.PAIRED_STATS]
            L.append(f"| {lb} | " + " | ".join(cells) + " |")
    L += ["", "## Reproduction of the stored harness numbers", "",
          "Recomputed here from the checkpoint against the run's own eval_<split>.json (written where it was "
          f"trained). Halting = decide-once at tau = {REPRO_TAU}.", "",
          "| model | split | macro-F1 | F1@1 | F1@2 | F1@4 | F1@8 | halting F1 | packets read | decided before end | "
          "max abs diff |", "|---|---|---|---|---|---|---|---|---|---|---:|"]
    for label, r in runs.items():
        for split, rep in r["reproduction"].items():
            now, st = rep["recomputed"], rep["stored"] or {}
            cells = []
            for k in now:
                a, b = now[k], st.get(k)
                cells.append(f"{a:.3f}" + ("" if b is None else f" ({b:.3f})"))
            d = rep["max_abs_diff"]
            L.append(f"| {label} | {split} | " + " | ".join(cells) + f" | {'—' if d is None else f'{d:.4f}'} |")
    L += ["", "Stored value in brackets.", ""]
    L += ["## Run", "", f"Device {meta['device']}; torch {meta['torch']}; Python {meta['python']}; "
          f"data `{meta['data_dir']}`; splits {', '.join(meta['splits'])}.", ""]
    return "\n".join(L)


def _benign_decide_pta(r: dict, split: str, tk: str) -> float:
    return r["benign_decide_pta"][split][tk]


def figure(all_res: dict, out: Path) -> Path | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("[early] matplotlib not installed: no figure")
        return None
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    for label, r in all_res["runs"].items():
        e = r["early"]
        split = "test" if "test" in e["sweep"] else "val"
        sw = e["sweep"][split]
        x = np.arange(len(sw))
        cor = [100 * s["macro"]["correct_class"]["value"] for s in sw.values()]
        det = [100 * s["macro"]["detected"]["value"] for s in sw.values()]
        pta = [s["macro"]["pta_mean"]["value"] for s in sw.values()]
        far = [100 * s["benign"]["false_alarm_flow"]["value"] for s in sw.values()]
        line, = axes[0].plot(x, cor, marker="o", ms=3, label=label)
        c = line.get_color()
        axes[0].plot(x, det, ls="--", lw=1, color=c)
        axes[1].plot(x, pta, marker="o", ms=3, color=c)
        axes[2].plot(x, far, marker="o", ms=3, color=c)
        i = list(sw).index(ed.tau_key(e["operating_points"][e["headline_rule"]]["tau"]))
        for ax, ys in zip(axes, (cor, pta, far), strict=True):
            ax.plot([i], [ys[i]], marker="*", ms=13, color=c)
        ticks = list(sw)
    for ax in axes:
        ax.set_xticks(np.arange(len(ticks)), ticks, rotation=60, fontsize=7)
        ax.set_xlabel("tau")
        ax.grid(alpha=0.3)
    axes[0].set(ylabel="attack flows, macro over classes (%)",
                title="Alerted with the correct class (solid), any attack class (dashed)")
    axes[1].set(ylabel="packets to the first attack alarm, macro", title="Earliness")
    axes[2].set(ylabel="benign flows with an attack alarm (%)", title="False alarms")
    axes[0].legend(fontsize=8)
    fig.suptitle("Curves over tau on test (star: tau chosen on validation)", fontsize=10)
    fig.tight_layout()
    path = out / "tradeoff_test.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def paired_section(all_res: dict, kept: dict, mult: dict, split: str, benign: int, classes: list[str],
                   early_min_len: int) -> dict:
    """First run minus every other run, each at its own validation-selected headline tau, on `split`, with
    paired bootstrap intervals (same resamples for both)."""
    labels = list(kept)
    reps = {}
    for lb in labels:
        e = all_res["runs"][lb]["early"]
        tau = e["operating_points"][e["headline_rule"]]["tau"]
        reps[lb] = {g: ed.macro_replicates(kept[lb][split], tau, benign, classes, mult[split], early_min_len,
                                           long=(g == "long")) for g in ("all", "long")}
    ref = labels[0]
    return {"reference": ref, "split": split,
            "diffs": {lb: {g: ed.paired_difference(reps[ref][g], reps[lb][g]) for g in ("all", "long")}
                      for lb in labels[1:]}}


# ---- main ---------------------------------------------------------------------------------------------------------
def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", help="run folders or .pt files, optionally LABEL=PATH")
    ap.add_argument("--run-root", default=None, help="with --models: <run-root>/<dataset>/<model>/seed<seed>")
    ap.add_argument("--models", nargs="*", default=[])
    ap.add_argument("--dataset", default="edge_iiotset")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--data-dir", default=None, help="default: data.dir of the first checkpoint's config")
    ap.add_argument("--splits", nargs="+", default=["val", "test"])
    ap.add_argument("--taus", nargs="+", type=float, default=list(ed.TAUS))
    ap.add_argument("--budgets", nargs="+", type=float, default=list(ed.FAR_BUDGETS))
    ap.add_argument("--headline-budget", type=float, default=ed.HEADLINE_BUDGET)
    ap.add_argument("--early-min-len", type=int, default=ed.EARLY_MIN_LEN)
    ap.add_argument("--n-boot", type=int, default=ed.N_BOOT)
    ap.add_argument("--boot-seed", type=int, default=ed.BOOT_SEED)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--device", default=None)
    ap.add_argument("--out", default="runs/rq2_early_detection")
    ap.add_argument("--report", default=None, help="also write the Markdown here (e.g. docs/reports/...)")
    ap.add_argument("--reuse-outputs", action="store_true",
                    help="reuse cached per-packet outputs of the same checkpoint and shard")
    ap.add_argument("--no-figure", action="store_true")
    a = ap.parse_args(argv)

    import torch

    from spiky.data.dataset import load_meta

    if "val" not in a.splits:
        raise SystemExit("--splits must include val: every operating point is chosen on validation")
    device = a.device or ("cuda" if torch.cuda.is_available() else "cpu")
    runs = resolve_runs(a.runs, a.run_root, a.models, a.dataset, a.seed)
    if not runs:
        raise SystemExit("no runs given")
    first_cfg = torch.load(runs[0][1], map_location="cpu", weights_only=False)["config"]
    data_dir = Path(a.data_dir or first_cfg["data"]["dir"])
    meta = load_meta(data_dir / "meta.json")
    classes = meta["fine_classes"]
    benign = ed.benign_index(meta)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ci_splits = tuple(s for s in a.splits if s != "val")
    mult: dict[str, np.ndarray] = {}
    kept: dict[str, dict[str, ed.PacketOutputs]] = {}
    ref: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                                cwd=ROOT).stdout.strip()
    except OSError:
        commit = "unknown"
    all_res: dict = {"meta": {"dataset": meta["dataset"], "data_dir": str(data_dir), "splits": a.splits,
                              "device": torch.cuda.get_device_name(0) if device.startswith("cuda") else "cpu",
                              "torch": torch.__version__, "python": platform.python_version(), "git_commit": commit,
                              "when": time.strftime("%Y-%m-%d %H:%M")}, "runs": {}}
    for label, ck_path in runs:
        ck = torch.load(ck_path, map_location="cpu", weights_only=False)
        cfg = ck["config"]
        if ck["num_classes"] != len(classes):
            raise ValueError(f"{ck_path}: {ck['num_classes']} classes, {data_dir} has {len(classes)}")
        if cfg.get("data", {}).get("name") not in (None, meta["dataset"]) and not a.data_dir:
            raise ValueError(f"{ck_path} was trained on {cfg['data']['name']}, data is {meta['dataset']}")
        if cfg.get("data", {}).get("label_key", "label") != "label":
            raise ValueError("early detection is defined on fine labels (data.label_key = label)")
        outputs, repro = {}, {}
        for split in a.splits:
            po, harness = infer_split(ck_path, data_dir, split, device, a.batch_size, out / label, a.reuse_outputs)
            if split in ref:
                assert np.array_equal(ref[split][0], po.label) and np.array_equal(ref[split][1], po.length), \
                    "runs disagree on the split's flows"
            else:
                ref[split] = (po.label, po.length)
            outputs[split] = po
            repro[split] = reproduction(harness, ck_path.parent / f"eval_{split}.json")
        for split in ci_splits:
            if split not in mult:
                t0 = time.time()
                mult[split] = ed.bootstrap_multiplicities(ed.strata_of(outputs[split].label, outputs[split].length),
                                                          a.n_boot, a.boot_seed)
                print(f"[early] bootstrap resamples for {split}: {time.time() - t0:.1f}s")
        t0 = time.time()
        res = ed.run_early_detection(outputs, benign, classes, a.taus, a.budgets, a.headline_budget,
                                     a.early_min_len, a.n_boot, a.boot_seed, ci_splits, mult)
        print(f"[early] {label}: metrics in {time.time() - t0:.1f}s")
        bdp = {}
        for split, po in outputs.items():
            isb = po.label == benign
            bdp[split] = {ed.tau_key(t): float((ed.flow_alerts(po, t, benign).decide_t[isb] + 1).mean())
                          if isb.any() else 0.0 for t in a.taus}
        entry = {"checkpoint": str(ck_path), "model": cfg["model"].get("name", "mamba_teacher"),
                 "shortcut_features": cfg.get("data", {}).get("shortcut_features", "keep"),
                 "epoch": ck.get("epoch"), "reproduction": repro, "benign_decide_pta": bdp, "early": res}
        (out / label).mkdir(parents=True, exist_ok=True)
        (out / label / "early_detection.json").write_text(json.dumps(entry, indent=2), encoding="utf-8")
        all_res["runs"][label] = entry
        kept[label] = outputs
        op = res["operating_points"][res["headline_rule"]]
        last = ci_splits[-1] if ci_splits else "val"
        print(f"[early] {label}: tau {op['tau']:g} (val) -> {last} FAR "
              f"{100 * op[last]['benign']['false_alarm_flow']['value']:.2f}% detected (macro, long) "
              f"{100 * op[last].get('macro_long', {}).get('detected', {}).get('value', float('nan')):.1f}%")
    if len(kept) > 1 and ci_splits:
        all_res["paired"] = paired_section(all_res, kept, mult, ci_splits[-1], benign, classes, a.early_min_len)
    (out / "early_detection.json").write_text(json.dumps(all_res, indent=2), encoding="utf-8")
    md = render(all_res)
    (out / "early_detection.md").write_text(md, encoding="utf-8")
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(md, encoding="utf-8")
    if not a.no_figure:
        p = figure(all_res, out)
        if p:
            print(f"[early] figure -> {p}")
    print(f"[early] {len(runs)} runs -> {out / 'early_detection.md'}")
    return all_res


if __name__ == "__main__":
    main(sys.argv[1:])
