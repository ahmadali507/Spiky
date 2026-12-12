"""Random hyper-parameter search with the same budget for every model (plan Phase 2).

"All models get the same hyperparameter budget (20 trials of random search on the CIC-IoT2023
validation split) and the same splits." One trial is one training run with sampled
hyper-parameters; trials are compared on validation macro-F1 only (the best-epoch value of the
shared loop, or the full-flow booster's early-stopping value for XGBoost), never on test.

  * Search spaces live in configs/baselines/search.yaml as {dotted config key: distribution}.
    Distributions: {choice: [...]}, {uniform: [lo, hi]}, {log_uniform: [lo, hi]}, {int: [lo, hi]}.
  * Trial 0 is always the default config, so the tuned config can never be worse on validation
    than the defaults; trials 1..n-1 are sampled from a generator seeded by (seed, model, trial),
    so a trial is the same on every machine and a stopped search resumes where it was.
  * The winner is written to configs/baselines/tuned/<model>.yaml, which
    `spiky.baselines.experiment.compose_config` merges into every later run of that model.

Any registered model can be searched by adding a block for its name to the YAML, which is how the
teacher and the student get the same budget as the baselines.

Owner: Person A. CLI: scripts/baselines/search_baselines.py.
"""

from __future__ import annotations

import json
import math
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from spiky.baselines.experiment import XGBOOST, Job, nest, repo_path, run_job

DEFAULT_SEARCH_CONFIG = "configs/baselines/search.yaml"


def load_search_config(path: str | Path = DEFAULT_SEARCH_CONFIG) -> dict:
    return yaml.safe_load(repo_path(path).read_text(encoding="utf-8"))["search"]


def search_space(search_cfg: dict, model: str) -> dict[str, dict]:
    """The model's own space, plus the `common` block for gradient-trained models."""
    spaces = search_cfg.get("spaces", {})
    if model not in spaces:
        raise KeyError(f"no search space for {model!r} in the search config; defined: {sorted(spaces)}")
    common = {} if model == XGBOOST else dict(search_cfg.get("common") or {})
    return {**common, **(spaces[model] or {})}


def sample(space: dict[str, dict], rng: np.random.Generator) -> dict[str, Any]:
    """One draw from every distribution, in the (sorted) key order so the draw is reproducible."""
    out: dict[str, Any] = {}
    for key in sorted(space):
        (kind, arg), = space[key].items()
        if kind == "choice":
            out[key] = arg[int(rng.integers(len(arg)))]
        elif kind == "uniform":
            out[key] = float(rng.uniform(arg[0], arg[1]))
        elif kind == "log_uniform":
            out[key] = float(math.exp(rng.uniform(math.log(arg[0]), math.log(arg[1]))))
        elif kind == "int":
            out[key] = int(rng.integers(arg[0], arg[1] + 1))
        else:
            raise ValueError(f"{key}: unknown distribution {kind!r}")
    return out


def trial_params(model: str, trial: int, space: dict[str, dict], seed: int = 0) -> dict[str, Any]:
    """Hyper-parameters of one trial. Trial 0 is the default config (no overrides)."""
    if trial == 0:
        return {}
    rng = np.random.default_rng([int(seed), zlib.crc32(model.encode()), int(trial)])
    return sample(space, rng)


def write_tuned(path: str | Path, model: str, params: dict[str, Any], provenance: dict) -> Path:
    """The winning overrides as a config file with its provenance in the header."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    head = [f"# Tuned hyper-parameters for {model}, written by scripts/baselines/search_baselines.py.",
            "# Merged over configs/model and configs/train by spiky.baselines.experiment.compose_config.",
            *[f"# {k}: {v}" for k, v in provenance.items()]]
    body = yaml.safe_dump(nest(params), sort_keys=True) if params else "{}\n"
    path.write_text("\n".join(head) + "\n" + body, encoding="utf-8", newline="\n")   # tracked file: LF
    return path


def run_search(model: str, search_cfg: dict, *, dataset: str | None = None, trials: int | None = None,
               epochs: int | None = None, run_root: str | Path | None = None, tuned_dir: str | Path | None = None,
               train_config: str | Path | None = None, force: bool = False, write: bool = True) -> dict:
    """Run (or resume) the search for one model and write its tuned config. Returns the summary."""
    dataset = dataset or search_cfg["dataset"]
    trials = int(trials if trials is not None else search_cfg["trials"])
    epochs = epochs if epochs is not None else search_cfg.get("epochs")
    run_root = Path(run_root or search_cfg.get("run_root", "runs/baselines_search"))
    tuned_dir = tuned_dir or search_cfg.get("tuned_dir", "configs/baselines/tuned")
    seed = int(search_cfg.get("seed", 0))
    space = search_space(search_cfg, model)
    kwargs: dict = {"run_root": run_root, "tuned_dir": None, "eval_splits": (), "force": force}
    if train_config or search_cfg.get("train_config"):
        kwargs["train_config"] = train_config or search_cfg["train_config"]
    rows = []
    for trial in range(trials):
        params = trial_params(model, trial, space, seed)
        overrides = dict(params)
        if model == XGBOOST:
            overrides["model.ks"] = [None]          # the full-flow booster is what trials are compared on
        elif epochs:
            overrides["train.epochs"] = int(epochs)
        r = run_job(Job(model, dataset, seed), overrides=overrides, name=f"{dataset}/{model}/trial{trial:02d}",
                    **kwargs)
        rows.append({"trial": trial, "val_macro_f1": r["val_macro_f1"], "params": params,
                     "seconds": r.get("seconds"), "run_dir": r.get("run_dir")})
        shown = ", ".join(f"{k.split('.', 1)[1]}={v:.4g}" if isinstance(v, float) else f"{k.split('.', 1)[1]}={v}"
                          for k, v in params.items()) or "defaults"
        print(f"[search] {model} trial {trial:02d}/{trials - 1}: val macro-F1 {r['val_macro_f1']:.4f}  ({shown})")
    best = max(rows, key=lambda r: (r["val_macro_f1"], -r["trial"]))        # ties: the earliest trial
    summary = {"model": model, "dataset": dataset, "trials": trials, "epochs_per_trial": epochs, "seed": seed,
               "best_trial": best["trial"], "best_val_macro_f1": best["val_macro_f1"],
               "default_val_macro_f1": rows[0]["val_macro_f1"], "best_params": best["params"], "rows": rows}
    out_dir = run_root / dataset / model
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "search.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if write:
        tuned = write_tuned(repo_path(tuned_dir) / f"{model}.yaml", model, best["params"], {
            "dataset": dataset, "trials": trials, "epochs per trial": epochs, "search seed": seed,
            "best trial": best["trial"], "validation macro-F1": f"{best['val_macro_f1']:.4f} "
            f"(default config: {rows[0]['val_macro_f1']:.4f})"})
        summary["tuned_config"] = str(tuned)
        print(f"[search] {model}: best trial {best['trial']} (val macro-F1 {best['val_macro_f1']:.4f}, "
              f"defaults {rows[0]['val_macro_f1']:.4f}) -> {tuned}")
    return summary
