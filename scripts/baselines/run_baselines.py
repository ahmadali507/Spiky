"""Train and evaluate the baselines: models x datasets x seeds (plan Phase 2, week 6).

    python scripts/baselines/run_baselines.py --check          # data built? models build? nothing is trained
    python scripts/baselines/run_baselines.py --smoke          # the whole chain on the synthetic probe set
    python scripts/baselines/run_baselines.py                  # the full sweep of configs/baselines/default.yaml
    python scripts/baselines/run_baselines.py --models cnn_lstm snn --datasets edge_iiotset --seeds 0 1
    python scripts/baselines/run_baselines.py --with-reference # also the Mamba teacher and the fixed first-k Mamba
    python scripts/baselines/run_baselines.py --dry-run        # list the jobs and what is already done
    python scripts/baselines/run_baselines.py --label-key shared_label   # RQ4: shared taxonomy, cross-dataset tests

Every job writes runs/baselines/<dataset>/<model>/seed<k>/ and is skipped when its result.json is
already there, so the command can be stopped and started again and picks up where it was. A dataset
whose shards are not built yet is skipped with a message, so the same command works while the data
pipeline is still delivering. Result tables are rewritten at the end (scripts/baselines/make_tables.py).

`--set key=value ...` overrides the composed config of every job (e.g. `--set train.epochs=5`);
model-specific keys need `--models` restricted to that model.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
from omegaconf import OmegaConf

from spiky.baselines.experiment import (
    XGBOOST,
    check_model,
    compose_config,
    dataset_status,
    ensure_synthetic,
    make_jobs,
    repo_path,
    run_grid,
)
from spiky.baselines.results import write_results
from spiky.utils.config import load_config


def _flat(dotlist: list[str]) -> dict:
    """["train.epochs=5"] -> {"train.epochs": 5}, values typed as YAML."""
    out = {}
    for item in dotlist:
        key, _, value = item.partition("=")
        out[key] = OmegaConf.to_container(OmegaConf.create({"v": OmegaConf.from_dotlist([f"v={value}"]).v}))["v"]
    return out


def _check(jobs, kwargs, deep: bool) -> bool:
    cuda = f"available: {torch.cuda.get_device_name(0)}" if torch.cuda.is_available() \
        else "not available (runs fall back to CPU)"
    print(f"torch {torch.__version__}, CUDA {cuda}")
    ok = True
    print("\ndatasets")
    ready = {}
    for d in dict.fromkeys(j.dataset for j in jobs):
        cfg = compose_config(next(j for j in jobs if j.dataset == d), **kwargs)
        ready[d], why = dataset_status(cfg.data.dir, deep=deep)
        ok &= ready[d]
        print(f"  {'ok  ' if ready[d] else 'WAIT'} {d:14s} {cfg.data.dir}: {why}")
    print("\nmodels (built from the composed config, contract checked on a small batch)")
    for m in dict.fromkeys(j.model for j in jobs):
        try:
            r = check_model(next(j for j in jobs if j.model == m), **kwargs)
        except Exception as e:
            r = {"ok": False, "detail": f"{type(e).__name__}: {e}"}
        ok &= r["ok"]
        tuned = repo_path(kwargs["tuned_dir"]) / f"{m}.yaml" if kwargs.get("tuned_dir") else None
        note = "  [tuned config]" if tuned is not None and tuned.exists() else ""
        print(f"  {'ok  ' if r['ok'] else 'FAIL'} {m:16s} {r['detail']}{note}")
    done = sum((Path(kwargs["run_root"]) / j.name / "result.json").exists() for j in jobs)
    runnable = sum(ready[j.dataset] for j in jobs)
    print(f"\njobs: {len(jobs)} in the sweep, {done} done, {runnable - done} can run now, "
          f"{len(jobs) - runnable} waiting for data")
    print("READY" if ok else "NOT READY (see WAIT / FAIL above)")
    return ok


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/baselines/default.yaml")
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--datasets", nargs="+")
    ap.add_argument("--seeds", nargs="+", type=int)
    ap.add_argument("--with-reference", action="store_true", help="also run the reference models of the config")
    ap.add_argument("--run-root")
    ap.add_argument("--no-tuned", action="store_true", help="ignore configs/baselines/tuned (default configs only)")
    ap.add_argument("--set", nargs="+", default=[], metavar="KEY=VALUE", help="config overrides for every job")
    ap.add_argument("--smoke", action="store_true", help="short run on the synthetic probe set")
    ap.add_argument("--check", action="store_true", help="readiness report, trains nothing")
    ap.add_argument("--deep", action="store_true", help="with --check: full contract validation of every split")
    ap.add_argument("--dry-run", action="store_true", help="list the jobs, train nothing")
    ap.add_argument("--force", action="store_true", help="rerun jobs that are already done")
    ap.add_argument("--fail-fast", action="store_true", help="stop at the first failing job")
    ap.add_argument("--reference", help="reference model for the paired t-test table")
    ap.add_argument("--label-key", default="label", choices=("label", "shared_label"),
                    help="shared_label: train on the shared six-class taxonomy and also test on every other built "
                         "dataset (re-scaled to the training statistics); results go to <run_root>_shared")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)      # progress shows up at once in a redirected log

    b = load_config(a.config).baselines
    smoke = b.smoke if a.smoke else {}
    models = a.models or (list(b.models) + (list(b.reference_models) if a.with_reference else []))
    datasets = a.datasets or list(smoke.get("datasets", b.datasets))
    seeds = a.seeds or list(smoke.get("seeds", b.seeds))
    run_root = a.run_root or smoke.get("run_root", b.run_root) + ("_shared" if a.label_key == "shared_label" else "")
    overrides = {**dict(smoke.get("overrides", {})), **_flat(a.set)}
    if a.label_key == "shared_label":
        overrides["data.label_key"] = "shared_label"
    model_overrides = {XGBOOST: dict(smoke.get("xgboost_overrides", {}))}
    if "synthetic" in datasets:
        ensure_synthetic(load_config("configs/data/synthetic.yaml").data.dir)
    jobs = make_jobs(models, datasets, seeds)
    compose = {"train_config": b.train_config, "run_root": run_root, "tuned_dir": None if a.no_tuned else b.tuned_dir}

    if a.check:
        return 0 if _check(jobs, compose, a.deep) else 1
    if a.dry_run:
        for j in jobs:
            cfg = compose_config(j, **compose)
            done = (Path(run_root) / j.name / "result.json").exists()
            ready, why = dataset_status(cfg.data.dir)
            state = "done   " if done else "pending" if ready else "no data"
            print(f"{state} {j.name}" + ("" if ready else f"  ({why})"))
        return 0

    results = run_grid(jobs, fail_fast=a.fail_fast, overrides=overrides, model_overrides=model_overrides,
                       eval_splits=tuple(b.eval.splits), eval_cfg=dict(b.eval), force=a.force, **compose)
    n = {s: sum(r["status"] == s for r in results) for s in ("done", "skipped", "failed")}
    print(f"\n{n['done']} done, {n['skipped']} skipped (data not built), {n['failed']} failed")
    if n["done"]:
        md, js, n_runs = write_results(run_root, reference=a.reference)
        print(f"tables over {n_runs} finished runs: {md} and {js}")
    return 1 if n["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
