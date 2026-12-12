"""Run baselines on processed datasets: compose a config, train, evaluate through the harness.

One job is one (model, dataset, seed). `run_job` composes

    configs/train/baseline.yaml  +  configs/model/<model>.yaml  +  configs/data/<dataset>.yaml
    (+ configs/baselines/tuned/<model>.yaml when the random search has written one)

trains the model, evaluates the best-validation checkpoint on the requested splits with
`spiky.eval.harness` and writes everything under `<run_root>/<dataset>/<model>/seed<k>/`:

    config.yaml        the composed config (the run is reproducible from this file alone)
    metrics.jsonl/csv  per-epoch log of the shared training loop      (neural models)
    best.pt, last.pt   checkpoints                                    (neural models)
    xgb_*.ubj, xgboost_meta.json   boosters                           (xgboost_prefix)
    eval_<split>.json  the full harness output, same schema as scripts/eval/run_harness.py
    result.json        a short summary; its presence marks the job as done (resume skips it)

Gradient-trained models go through the shared loop `spiky.train.train_teacher.main` unchanged, so
a baseline is trained exactly like the teacher and the student's Stage 1. `xgboost_prefix` is not
a StreamingModel and has its own short path; both end in the same `evaluate()` call.

Owner: Person A. CLI: scripts/baselines/run_baselines.py.
"""

from __future__ import annotations

import json
import subprocess
import time
import traceback
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from omegaconf import DictConfig, OmegaConf
from torch.utils.data import DataLoader

from spiky.baselines.registry import all_models, build_model
from spiky.data.contract import SCHEMA_VERSION
from spiky.data.dataset import NPZFlowDataset, collate_flows, load_meta, load_shard, select_labelled
from spiky.data.shards import SPLITS, validate_dataset
from spiky.eval.harness import collect_outputs, evaluate
from spiky.utils.checkpoint import load_checkpoint
from spiky.utils.config import REPO_ROOT, load_config

XGBOOST = "xgboost_prefix"
CROSS_DATASETS = ("edge_iiotset", "ton_iot", "cic_iot2023")      # RQ4 targets, when their shards are built
BASELINES = (XGBOOST, "cnn_lstm", "transformer", "snn")          # Person A's four (plan Section 8.1)
REFERENCE_MODELS = ("mamba_teacher", "mamba_fixed_k")            # Person B's RQ1 anchor and RQ2 control
# config file per model name when it is not configs/model/<name>.yaml
MODEL_CONFIG = {XGBOOST: "configs/model/xgboost.yaml", "mamba_fixed_k": "configs/model/mamba_fixed_k5.yaml"}
DEFAULT_TRAIN_CONFIG = "configs/train/baseline.yaml"
DEFAULT_TUNED_DIR = "configs/baselines/tuned"
RUN_FILES = ("config.yaml", "config.json", "metrics.jsonl", "metrics.csv", "best.pt", "last.pt", "result.json",
             "error.txt", "xgboost_meta.json")


class DatasetNotReady(RuntimeError):
    """The processed shards of a dataset are missing or do not match the data contract."""


@dataclass(frozen=True)
class Job:
    model: str
    dataset: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.dataset}/{self.model}/seed{self.seed}"


def known_models() -> list[str]:
    """Every name `run_job` can train: the implemented registry models and the XGBoost wrapper."""
    return sorted([n for n, e in all_models().items() if e.implemented] + [XGBOOST])


def make_jobs(models: Iterable[str], datasets: Iterable[str], seeds: Iterable[int]) -> list[Job]:
    """dataset -> model -> seed order: one dataset is finished before the next one starts."""
    models, datasets, seeds = list(models), list(datasets), list(seeds)
    unknown = sorted(set(models) - set(known_models()))
    if unknown:
        raise KeyError(f"unknown model(s) {unknown}; known: {known_models()}")
    for d in datasets:
        if not data_config_path(d).exists():
            raise KeyError(f"unknown dataset {d!r}: no {data_config_path(d)}")
    return [Job(m, d, int(s)) for d in datasets for m in models for s in seeds]


# ---- config composition ---------------------------------------------------------------------
def repo_path(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else REPO_ROOT / path


def model_config_path(model: str) -> Path:
    return repo_path(MODEL_CONFIG.get(model, f"configs/model/{model}.yaml"))


def data_config_path(dataset: str) -> Path:
    return repo_path(f"configs/data/{dataset}.yaml")


def nest(flat: dict[str, Any]) -> dict:
    """{"train.lr": 1e-3, "model.dropout": 0.1} -> {"train": {"lr": 1e-3}, "model": {"dropout": 0.1}}"""
    out: dict = {}
    for key, value in flat.items():
        node = out
        *parents, leaf = key.split(".")
        for p in parents:
            node = node.setdefault(p, {})
        node[leaf] = value
    return out


def compose_config(job: Job, *, train_config: str | Path = DEFAULT_TRAIN_CONFIG,
                   run_root: str | Path = "runs/baselines", tuned_dir: str | Path | None = DEFAULT_TUNED_DIR,
                   overrides: dict[str, Any] | None = None, name: str | None = None) -> DictConfig:
    """The full config of one job. Later sources win: train defaults < model < data < tuned < overrides."""
    for path in (model_config_path(job.model), data_config_path(job.dataset)):
        if not path.exists():
            raise FileNotFoundError(f"{job.name}: config file {path} does not exist")
    cfg = OmegaConf.merge(load_config(train_config), load_config(model_config_path(job.model)),
                          load_config(data_config_path(job.dataset)))
    tuned = repo_path(tuned_dir) / f"{job.model}.yaml" if tuned_dir else None
    used_tuned = bool(tuned and tuned.exists())
    if used_tuned:
        t = OmegaConf.load(tuned)
        cfg = OmegaConf.merge(cfg, {k: t[k] for k in ("model", "train") if k in t})
    if overrides:
        cfg = OmegaConf.merge(cfg, nest(overrides))
    cfg = OmegaConf.merge(cfg, {"seed": job.seed, "name": name or job.name, "run_dir": str(run_root),
                                "model": {"name": job.model},
                                "baseline": {"model": job.model, "dataset": job.dataset,
                                             "tuned_config": str(tuned) if used_tuned else None}})
    return cfg


# ---- datasets -------------------------------------------------------------------------------
def dataset_status(data_dir: str | Path, deep: bool = False) -> tuple[bool, str]:
    """(ready, reason). The cheap check looks at the files and meta.json; `deep=True` also runs the
    full contract validation over every split (reads the arrays: minutes on CIC-IoT2023)."""
    d = Path(data_dir)
    missing = [f for f in (*[f"{s}.npz" for s in SPLITS], "meta.json") if not (d / f).exists()]
    if missing:
        return False, f"not built yet: {d} is missing {', '.join(missing)}"
    meta = load_meta(d / "meta.json")
    if meta.get("schema_version") != SCHEMA_VERSION:
        return False, f"meta.json schema_version {meta.get('schema_version')} != contract {SCHEMA_VERSION}"
    if not meta.get("fine_classes"):
        return False, "meta.json has no fine_classes"
    if deep:
        problems = {k: v for k, v in validate_dataset(d).items() if v}
        if problems:
            return False, f"contract validation failed: {problems}"
    counts = meta.get("class_counts", {})
    n = {s: int(sum(counts.get(s, []))) for s in SPLITS}
    return True, f"{len(meta['fine_classes'])} classes, flows train/val/test {n['train']:,}/{n['val']:,}/{n['test']:,}"


def ensure_synthetic(data_dir: str | Path = "data/synthetic", n_flows: int = 1000, seed: int = 0) -> None:
    """The Phase 0 probe set, written on demand so a smoke run needs no preparation."""
    if not dataset_status(data_dir)[0]:
        from spiky.data.synthetic import write_dataset

        write_dataset(data_dir, n_flows=n_flows, seed=seed)


# ---- one job --------------------------------------------------------------------------------
def _device(cfg: DictConfig) -> torch.device:
    """The rule of the shared training loop: the requested device, or cpu when CUDA is not there."""
    return torch.device(cfg.device if torch.cuda.is_available() or cfg.device == "cpu" else "cpu")


def _git_commit() -> str | None:
    """The code's commit: from git, or from the COMMIT file of a source snapshot (Kaggle runs, no .git)."""
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True,
                              text=True, timeout=10, check=True).stdout.strip() or None
    except Exception:
        snap = REPO_ROOT / "COMMIT"
        return snap.read_text(encoding="utf-8").strip() or None if snap.exists() else None


def _clean(run_dir: Path) -> None:
    """Remove the files of an earlier (unfinished or forced) run so logs are not appended to."""
    if not run_dir.exists():
        return
    for f in [run_dir / n for n in RUN_FILES] + list(run_dir.glob("eval_*.json")) + list(run_dir.glob("xgb_*.ubj")):
        if f.is_file():
            f.unlink()


def _write_eval(run_dir: Path, split: str, res: dict, extra: dict) -> dict:
    res.update(extra, split=split)
    (run_dir / f"eval_{split}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def _view(cfg: DictConfig) -> str:
    from spiky.train.train_teacher import data_view

    return data_view(cfg)


def _classes(data_dir: Path, label_key: str) -> list[str]:
    meta = load_meta(data_dir / "meta.json")
    return meta["shared_classes"] if label_key == "shared_label" else meta["fine_classes"]


def eval_targets(cfg: DictConfig, eval_splits: tuple[str, ...]) -> list[tuple[str, Path, str, dict | None]]:
    """(eval name, data dir, split, renormalize_to) for one job: its own dataset's splits, and with shared
    labels the test split of every other dataset whose shards are built (the RQ4 cross-dataset protocol),
    re-scaled to this job's training statistics. Cross targets are named `cross_<dataset>`."""
    own = Path(cfg.data.dir)
    out = [(split, own, split, None) for split in eval_splits]
    if cfg.data.label_key == "shared_label":
        stats = load_meta(own / "meta.json")["normalization"]
        for ds in cfg.baseline.get("cross_datasets", None) or CROSS_DATASETS:
            if ds == cfg.baseline.dataset or not data_config_path(ds).exists():
                continue
            d = repo_path(load_config(data_config_path(ds)).data.dir)
            if dataset_status(d)[0]:
                out.append((f"cross_{ds}", d, "test", stats))
    return out


def _source_classes(cfg: DictConfig) -> np.ndarray:
    """Classes the job's training split has: a cross-dataset test is scored on those only."""
    with np.load(Path(cfg.data.dir) / "train.npz") as z:
        y = z[cfg.data.label_key]
    return np.unique(y[y >= 0])


def _restrict(outputs, weights: np.ndarray, classes: np.ndarray):
    """Outputs (and weights) of the flows whose label is one of `classes`."""
    from spiky.eval.harness import Outputs

    keep = np.isin(outputs.label.numpy(), classes)
    kt = torch.from_numpy(keep)
    return Outputs(**{k: getattr(outputs, k)[kt] for k in ("logits", "p_halt", "length", "flow_len", "label",
                                                           "shared_label")}), weights[keep]


def _run_neural(cfg: DictConfig, run_dir: Path, eval_splits: tuple[str, ...], eval_cfg: dict) -> dict:
    from spiky.train import train_teacher

    cfg_path = (run_dir / "config.yaml").resolve()
    train_teacher.main([str(cfg_path)])
    device = _device(cfg)
    model, name, ck = load_checkpoint(run_dir / "best.pt", device)
    label_key, view = cfg.data.label_key, _view(cfg)
    classes = _classes(Path(cfg.data.dir), label_key)
    src_classes = _source_classes(cfg)
    evals = {}
    for ename, ddir, split, renorm in eval_targets(cfg, eval_splits):
        ds = NPZFlowDataset(ddir / f"{split}.npz", label_key, view, renorm)
        dl = DataLoader(ds, shuffle=False, collate_fn=collate_flows, batch_size=int(eval_cfg.get("batch_size", 512)))
        outputs = collect_outputs(model, dl, device, label_key, use_step=bool(eval_cfg.get("use_step", False)))
        weights = ds.weights
        if renorm is not None:
            outputs, weights = _restrict(outputs, weights, src_classes)
        evals[ename] = _write_eval(run_dir, ename, evaluate(outputs, len(classes), classes, weights=weights), {
            "model": name, "checkpoint": str(run_dir / "best.pt"), "dataset": cfg.baseline.dataset,
            "eval_dataset": load_meta(ddir / "meta.json")["dataset"], "label_key": label_key,
            "shortcut_features": view, "seed": int(cfg.seed), "via_step": bool(eval_cfg.get("use_step", False))})
    return {"n_params": model.count_parameters(), "best_epoch": int(ck["epoch"]), "device": str(device),
            "val_macro_f1": float(ck["val"]["macro_f1"]), "evals": evals}


def _run_xgboost(cfg: DictConfig, run_dir: Path, eval_splits: tuple[str, ...]) -> dict:
    from spiky.baselines.xgboost_prefix import FULL, XGBoostPrefixBaseline

    data_dir, label_key, view = Path(cfg.data.dir), cfg.data.label_key, _view(cfg)
    classes = _classes(data_dir, label_key)
    params = dict(OmegaConf.to_container(cfg.model, resolve=True))
    params.pop("name", None)
    device = "cuda" if _device(cfg).type == "cuda" else "cpu"
    model = XGBoostPrefixBaseline(len(classes), class_weight_power=float(cfg.train.class_weight_power),
                                  device=device, seed=int(cfg.seed), **params)
    train = select_labelled(load_shard(data_dir / "train.npz", view), label_key)
    val = select_labelled(load_shard(data_dir / "val.npz", view), label_key)
    print(f"[xgboost] {cfg.name}: {len(train['length']):,} train flows, {len(classes)} classes, "
          f"boosters for k = {[k if k is not None else FULL for k in model.ks]}, device {device}")
    info = model.fit(train["header"], train["raw_bytes"], train["length"], train[label_key],
                     val=(val["header"], val["raw_bytes"], val["length"], val[label_key]), verbose=True)
    del train
    model.save(run_dir)
    evals = {}
    src_classes = _source_classes(cfg)
    for ename, ddir, split, renorm in eval_targets(cfg, eval_splits):
        shard = val if (ename == "val" and renorm is None) else select_labelled(
            load_shard(ddir / f"{split}.npz", view, renorm), label_key)
        outputs = model.outputs(shard, label_key)
        weights = shard["weight"].astype(np.float64) if "weight" in shard else np.ones(len(shard["length"]))
        if renorm is not None:
            outputs, weights = _restrict(outputs, weights, src_classes)
        evals[ename] = _write_eval(run_dir, ename, evaluate(outputs, len(classes), classes, weights=weights), {
            "model": XGBOOST, "checkpoint": str(run_dir / "xgboost_meta.json"), "dataset": cfg.baseline.dataset,
            "eval_dataset": load_meta(ddir / "meta.json")["dataset"], "label_key": label_key,
            "shortcut_features": view, "seed": int(cfg.seed), "via_step": False})
    return {"n_trees": model.n_trees(), "device": model.params["device"],
            "val_macro_f1": info[FULL]["val_macro_f1"] if FULL in info else None, "evals": evals}


def run_job(job: Job, *, train_config: str | Path = DEFAULT_TRAIN_CONFIG, run_root: str | Path = "runs/baselines",
            tuned_dir: str | Path | None = DEFAULT_TUNED_DIR, overrides: dict[str, Any] | None = None,
            name: str | None = None, eval_splits: Iterable[str] = ("val", "test"), eval_cfg: dict | None = None,
            force: bool = False) -> dict:
    """Train and evaluate one job. Returns the content of its result.json (read back when the job is
    already done and `force` is false)."""
    cfg = compose_config(job, train_config=train_config, run_root=run_root, tuned_dir=tuned_dir,
                         overrides=overrides, name=name)
    run_dir = Path(cfg.run_dir) / cfg.name
    result_path = run_dir / "result.json"
    if result_path.exists() and not force:
        return {**json.loads(result_path.read_text(encoding="utf-8")), "cached": True}
    ready, why = dataset_status(cfg.data.dir)
    if not ready:
        raise DatasetNotReady(f"{job.dataset}: {why}")
    if cfg.data.label_key not in ("label", "shared_label"):
        raise ValueError(f"data.label_key must be label or shared_label, not {cfg.data.label_key!r}")
    _clean(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.yaml").write_text(OmegaConf.to_yaml(cfg), encoding="utf-8")
    eval_splits = tuple(eval_splits)
    t0 = time.time()
    if job.model == XGBOOST:
        out = _run_xgboost(cfg, run_dir, eval_splits)
    else:
        out = _run_neural(cfg, run_dir, eval_splits, dict(eval_cfg or {}))
    evals = out.pop("evals")
    result = {"model": job.model, "dataset": job.dataset, "seed": job.seed, "status": "done",
              "run_dir": str(run_dir), "seconds": round(time.time() - t0, 1), "commit": _git_commit(),
              "tuned_config": cfg.baseline.tuned_config, **out,
              "label_key": cfg.data.label_key, "shortcut_features": _view(cfg),
              **{split: {**e["full"], "macro_auprc": e["auprc"]["macro"],
                         **{f"weighted_{k}": v for k, v in e.get("full_weighted", {}).items()}}
                 for split, e in evals.items()}}
    result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_grid(jobs: list[Job], fail_fast: bool = False, overrides: dict[str, Any] | None = None,
             model_overrides: dict[str, dict[str, Any]] | None = None, **kwargs) -> list[dict]:
    """Run jobs one after the other. A dataset that is not built yet is skipped, a job that raises is
    recorded (traceback in its run directory) and the sweep carries on unless `fail_fast`.
    `overrides` apply to every job, `model_overrides[model]` only to that model's jobs."""
    results = []
    for i, job in enumerate(jobs, 1):
        tag = f"[{i}/{len(jobs)}] {job.name}"
        try:
            r = run_job(job, overrides={**(overrides or {}), **(model_overrides or {}).get(job.model, {})}, **kwargs)
        except DatasetNotReady as e:
            r = {"model": job.model, "dataset": job.dataset, "seed": job.seed, "status": "skipped", "reason": str(e)}
            print(f"{tag}: skipped ({e})")
        except Exception as e:
            if fail_fast:
                raise
            run_dir = Path(kwargs.get("run_root", "runs/baselines")) / job.name
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            r = {"model": job.model, "dataset": job.dataset, "seed": job.seed, "status": "failed",
                 "reason": f"{type(e).__name__}: {e}"}
            print(f"{tag}: FAILED ({r['reason']}); traceback in {run_dir / 'error.txt'}")
        else:
            t = r.get("test", {})
            how = "already done" if r.get("cached") else f"done in {r['seconds']:.0f}s"
            score = f": test acc {t['acc']:.3f} macro-F1 {t['macro_f1']:.3f}" if t else ""
            print(f"{tag}: {how}{score}")
        results.append(r)
    return results


# ---- readiness check ------------------------------------------------------------------------
def check_model(job: Job, num_classes: int = 6, **compose_kwargs) -> dict:
    """Build the model from the composed config (so a bad tuned file shows up here) and verify the
    model contract on a small in-memory batch: finite outputs, forward == step, one optimiser step."""
    cfg = compose_config(job, **compose_kwargs)
    if job.model == XGBOOST:
        try:
            import xgboost
        except ImportError:
            return {"model": job.model, "ok": False, "detail": "xgboost is not installed: pip install -e .[baselines]"}
        from spiky.baselines.xgboost_prefix import XGBoostPrefixBaseline

        params = dict(OmegaConf.to_container(cfg.model, resolve=True))
        params.pop("name", None)
        m = XGBoostPrefixBaseline(num_classes, **params)
        return {"model": job.model, "ok": True, "detail": f"xgboost {xgboost.__version__}, {len(m.ks)} boosters"}
    from spiky.data.contract import Batch
    from spiky.data.normalize import apply_normalizer, fit_normalizer
    from spiky.data.synthetic import generate_flows, stack_flows
    from spiky.train.losses import per_packet_ce

    d = stack_flows(generate_flows(16, seed=0))
    L = int(d["length"].max())
    header = apply_normalizer(d["header"], fit_normalizer(d["header"], d["length"]))[:, :L]
    as_long = lambda k: torch.from_numpy(d[k].astype("int64"))  # noqa: E731
    batch = Batch(torch.from_numpy(header), torch.from_numpy(d["raw_bytes"][:, :L]), as_long("length"),
                  as_long("flow_len"), as_long("label") % num_classes, as_long("shared_label"))
    mcfg = dict(OmegaConf.to_container(cfg.model, resolve=True))
    mcfg.pop("name", None)
    model = build_model(job.model, num_classes, **mcfg).eval()
    with torch.no_grad():
        diff = (model(batch).logits - model.forward_by_steps(batch).logits).abs()[batch.mask()].max().item()
    model.train()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    loss = per_packet_ce(model(batch).logits, batch.label, batch.mask())
    loss.backward()
    opt.step()
    ok = diff < 1e-4 and bool(torch.isfinite(loss))
    return {"model": job.model, "ok": ok, "n_params": model.count_parameters(),
            "detail": f"{model.count_parameters():,} params, forward vs step {diff:.1e}, loss {loss.item():.3f}"}
