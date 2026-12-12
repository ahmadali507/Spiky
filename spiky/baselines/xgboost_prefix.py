"""XGBoost on prefix statistics (plan Phase 2): the classical anchor, not a StreamingModel.

Owner: Person A.

`prefix_statistics` turns the first k packets of each flow into a fixed-length feature vector: per
header feature mean / std / min / max / last over the prefix, the number of packets used, and a
256-bin histogram of the prefix's masked bytes (352 features). Every feature is causal: it is
computed from the first min(k, length) packets only. The total flow length is deliberately *not* a
feature, because a prefix model that knows how long the flow will become is reading the future
(1-packet flood flows would be recognised at packet 1 from their length alone).

`XGBoostPrefixBaseline` trains one booster per prefix length k in the sweep plus one on the full
stored flow. `outputs()` lays the boosters out on the packet axis so that the evaluation harness
(`spiky.eval.harness.evaluate`) reads this baseline exactly like a streaming model:

  * after t packets of a flow that is still running, the decision is the one of the booster for
    the largest sweep k <= t, made on the first k packets (the decision is updated at k = 1, 2, 4,
    8, 16, 32 and held in between; a tree model has no per-packet state to update otherwise);
  * at the flow's last packet the full-flow booster decides (the flow has closed);
  * `p_halt` is the margin between the two most probable classes, as the model contract asks of
    models without a trained halting head.

Training follows the neural baselines where it can: the same class weights
(`inverse_frequency_weights`, power 0.5) as sample weights, and the number of boosting rounds is
chosen by early stopping on validation macro-F1, the criterion the shared loop uses to keep its
best checkpoint. The native `xgboost.train` API is used rather than `XGBClassifier` because the
latter refuses a training split in which some class index has no flows, which a time-blocked
split of a rare class can produce.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from spiky.data.contract import HEADER_FEATURES, L_MAX, N_HEADER
from spiky.metrics.classification import K_SWEEP

N_FEATURES = 5 * N_HEADER + 1 + 256
FULL = "full"   # key of the full-flow booster in `models` / `info`


def prefix_statistics(header: np.ndarray, raw_bytes: np.ndarray, length: np.ndarray, k: int | None,
                      chunk: int = 2048) -> np.ndarray:
    """(N, N_FEATURES) float32 features from the first min(k, length) packets of every flow.
    k=None means the whole stored flow. Works in chunks of flows so the temporaries stay small."""
    N, L, F = header.shape
    kk = L if k is None else min(int(k), L)
    n_all = np.minimum(np.asarray(length).astype(np.int64), kk)
    assert N == 0 or n_all.min() >= 1, "every flow must have at least one packet"
    out = np.empty((N, 5 * F + 1 + 256), dtype=np.float32)
    steps = np.arange(kk)
    for s in range(0, N, chunk):
        e = min(s + chunk, N)
        c, n = e - s, n_all[s:e]
        h = np.asarray(header[s:e, :kk], dtype=np.float32)                   # (c, kk, F)
        valid = steps[None, :] < n[:, None]                                  # (c, kk)
        m = valid[..., None]
        cnt = n[:, None].astype(np.float32)
        mean = np.where(m, h, 0.0).sum(1) / cnt
        std = np.sqrt(np.where(m, (h - mean[:, None]) ** 2, 0.0).sum(1) / cnt)
        lo = np.where(m, h, np.inf).min(1)
        hi = np.where(m, h, -np.inf).max(1)
        last = h[np.arange(c), n - 1]
        b = np.asarray(raw_bytes[s:e, :kk])                                  # (c, kk, 64) uint8
        idx = (np.arange(c, dtype=np.int64)[:, None, None] * 256 + b)[valid]  # bytes of valid packets only
        hist = np.bincount(idx.ravel(), minlength=c * 256).reshape(c, 256).astype(np.float32) / cnt
        out[s:e] = np.concatenate([mean, std, lo, hi, last, cnt, hist], axis=1)
    return out


def feature_names() -> list[str]:
    names = []
    for stat in ("mean", "std", "min", "max", "last"):
        names += [f"{f.name}_{stat}" for f in HEADER_FEATURES]
    names += ["k"] + [f"byte_{b}" for b in range(256)]
    assert len(names) == N_FEATURES
    return names


def fast_macro_f1(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int) -> float:
    """Macro-F1 over the classes present in the truth or the predictions, i.e.
    `spiky.metrics.classification.macro_f1`, from one bincount: cheap enough for every boosting round."""
    cm = np.bincount(np.asarray(y_true, dtype=np.int64) * num_classes + np.asarray(y_pred, dtype=np.int64),
                     minlength=num_classes * num_classes).reshape(num_classes, num_classes)
    tp = np.diag(cm).astype(np.float64)
    denom = cm.sum(0) + cm.sum(1)                                            # 2 tp + fp + fn
    present = denom > 0                                                      # in truth or predictions
    return float((2 * tp[present] / denom[present]).mean()) if present.any() else 0.0


def _key(k: int | None) -> str:
    return FULL if k is None else str(int(k))


class XGBoostPrefixBaseline:
    """One booster per prefix length (and one on the full flow), trained with `xgboost.train`."""

    def __init__(self, num_classes: int, ks: tuple[int | None, ...] | None = None, n_estimators: int = 400,
                 max_depth: int = 6, learning_rate: float = 0.1, tree_method: str = "hist",
                 subsample: float = 0.8, colsample_bytree: float = 0.8, min_child_weight: float = 1.0,
                 reg_lambda: float = 1.0, max_bin: int = 256, early_stopping_rounds: int | None = 30,
                 class_weight_power: float = 0.5, device: str = "cpu", seed: int = 0, n_jobs: int = 0):
        self.num_classes = int(num_classes)
        ks = tuple(ks) if ks is not None else (*K_SWEEP, None)
        # a prefix of L_MAX packets is the whole stored flow: train that model once, under the key "full"
        self.ks: tuple[int | None, ...] = tuple(dict.fromkeys(None if (k is None or k >= L_MAX) else int(k)
                                                              for k in ks))
        self.n_estimators = int(n_estimators)
        self.early_stopping_rounds = int(early_stopping_rounds) if early_stopping_rounds else None
        self.class_weight_power = float(class_weight_power)
        self.params = {
            "objective": "multi:softprob", "num_class": self.num_classes, "max_depth": int(max_depth),
            "eta": float(learning_rate), "tree_method": tree_method, "subsample": float(subsample),
            "colsample_bytree": float(colsample_bytree), "min_child_weight": float(min_child_weight),
            "lambda": float(reg_lambda), "max_bin": int(max_bin), "device": device, "seed": int(seed),
            "disable_default_eval_metric": 1, "verbosity": 0,
        }
        if n_jobs and int(n_jobs) > 0:                                       # default: every core
            self.params["nthread"] = int(n_jobs)
        self.models: dict[str, object] = {}
        self.info: dict[str, dict] = {}

    # ---- training -------------------------------------------------------------------------
    def _class_weights(self, label: np.ndarray) -> np.ndarray | None:
        if self.class_weight_power <= 0:
            return None
        from spiky.train.losses import inverse_frequency_weights

        counts = np.bincount(label, minlength=self.num_classes)
        return inverse_frequency_weights(counts, self.class_weight_power).numpy()

    def fit(self, header, raw_bytes, length, label, val: tuple | None = None, verbose: bool = False) -> dict:
        """Train every booster. `val` = (header, raw_bytes, length, label) enables early stopping on
        validation macro-F1. Returns {k: {rounds, best_iteration, val_macro_f1, seconds}}."""
        import time

        import xgboost as xgb

        label = np.asarray(label).astype(np.int64)
        assert label.min() >= 0 and label.max() < self.num_classes, "labels must be in [0, num_classes)"
        cw = self._class_weights(label)
        weight = cw[label] if cw is not None else None
        C = self.num_classes

        def macro_f1_metric(pred: np.ndarray, dm) -> tuple[str, float]:
            return "macro_f1", fast_macro_f1(dm.get_label().astype(np.int64), pred.reshape(-1, C).argmax(1), C)

        for k in self.ks:
            t0 = time.time()
            dtrain = xgb.DMatrix(prefix_statistics(header, raw_bytes, length, k), label=label, weight=weight)
            kw: dict = {}
            history: dict = {}
            if val is not None:
                vh, vb, vl, vy = val
                dval = xgb.DMatrix(prefix_statistics(vh, vb, vl, k), label=np.asarray(vy).astype(np.int64))
                kw = {"evals": [(dval, "val")], "custom_metric": macro_f1_metric, "maximize": True,
                      "early_stopping_rounds": self.early_stopping_rounds, "evals_result": history,
                      "verbose_eval": False}
            booster = self._train(xgb, dtrain, kw)
            best = getattr(booster, "best_iteration", None) if self.early_stopping_rounds and val is not None else None
            best = int(best) if best is not None else booster.num_boosted_rounds() - 1
            self.models[_key(k)] = booster
            self.info[_key(k)] = {
                "rounds": int(booster.num_boosted_rounds()), "best_iteration": best,
                "val_macro_f1": float(history["val"]["macro_f1"][best]) if history else None,
                "seconds": time.time() - t0}
            if verbose:
                i = self.info[_key(k)]
                f1 = "" if i["val_macro_f1"] is None else f" val macro-F1 {i['val_macro_f1']:.3f}"
                print(f"  xgboost k={_key(k):>4s}: {best + 1} rounds{f1} ({i['seconds']:.1f}s)")
        return self.info

    def _train(self, xgb, dtrain, kw: dict):
        try:
            return xgb.train(self.params, dtrain, num_boost_round=self.n_estimators, **kw)
        except xgb.core.XGBoostError as e:
            if self.params.get("device", "cpu") == "cpu":
                raise
            print(f"[xgboost] device {self.params['device']!r} failed ({str(e).splitlines()[0]}); retrying on cpu")
            self.params["device"] = "cpu"
            return xgb.train(self.params, dtrain, num_boost_round=self.n_estimators, **kw)

    # ---- prediction -----------------------------------------------------------------------
    def predict_after_k(self, header, raw_bytes, length, k: int | None) -> np.ndarray:
        """Class probabilities (N, C) from the booster trained for prefix length k, read on the first
        min(k, length) packets. k=None (or k >= L_MAX) is the full-flow booster."""
        import xgboost as xgb

        k = None if (k is None or k >= L_MAX) else int(k)
        if _key(k) not in self.models:
            raise KeyError(f"no booster for k={k}; trained: {sorted(self.models)}")
        dm = xgb.DMatrix(prefix_statistics(header, raw_bytes, length, k))
        best = self.info[_key(k)]["best_iteration"]
        p = self.models[_key(k)].predict(dm, iteration_range=(0, best + 1))
        return np.asarray(p, dtype=np.float32).reshape(-1, self.num_classes)

    def outputs(self, shard: dict[str, np.ndarray], label_key: str = "label"):
        """Per-packet `spiky.eval.harness.Outputs` for one split (see the module docstring for the rule)."""
        import torch

        from spiky.eval.harness import Outputs

        if FULL not in self.models:
            raise RuntimeError("outputs() needs the full-flow booster (ks must include None)")
        header, raw, length = shard["header"], shard["raw_bytes"], np.asarray(shard["length"]).astype(np.int64)
        N, C = len(length), self.num_classes
        probs = np.zeros((N, L_MAX, C), dtype=np.float32)
        prefix_ks = sorted(k for k in self.ks if k is not None)
        if not prefix_ks or prefix_ks[0] != 1:
            raise RuntimeError("outputs() needs a booster for k = 1 so that every packet has a decision")
        for i, k in enumerate(prefix_ks):                                    # hold each decision until the next k
            end = prefix_ks[i + 1] - 1 if i + 1 < len(prefix_ks) else L_MAX
            probs[:, k - 1:end] = self.predict_after_k(header, raw, length, k)[:, None, :]
        rows = np.arange(N)
        probs[rows, length - 1] = self.predict_after_k(header, raw, length, None)   # the flow has closed
        probs[np.arange(L_MAX)[None, :] >= length[:, None]] = 0.0            # nothing past the last packet
        top2 = np.sort(probs, axis=-1)[..., -2:] if C > 1 else np.repeat(probs, 2, axis=-1)
        logits = np.where(probs.sum(-1, keepdims=True) > 0, np.log(probs + 1e-9), 0.0).astype(np.float32)
        as_long = lambda a: torch.from_numpy(np.asarray(a).astype(np.int64))  # noqa: E731
        return Outputs(logits=torch.from_numpy(logits), p_halt=torch.from_numpy(top2[..., 1] - top2[..., 0]),
                       length=as_long(length), flow_len=as_long(shard["flow_len"]),
                       label=as_long(shard[label_key]), shared_label=as_long(shard["shared_label"]))

    # ---- persistence ----------------------------------------------------------------------
    def n_trees(self) -> int:
        """Trees actually used at prediction time, over all boosters (one tree per class per round)."""
        return sum((i["best_iteration"] + 1) * self.num_classes for i in self.info.values())

    def save(self, out_dir: str | Path) -> None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for key, booster in self.models.items():
            booster.save_model(str(out / f"xgb_{key}.ubj"))
        meta = {"num_classes": self.num_classes, "ks": [k for k in self.ks], "params": self.params,
                "n_estimators": self.n_estimators, "early_stopping_rounds": self.early_stopping_rounds,
                "class_weight_power": self.class_weight_power, "info": self.info, "features": feature_names()}
        (out / "xgboost_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, out_dir: str | Path) -> XGBoostPrefixBaseline:
        import xgboost as xgb

        out = Path(out_dir)
        meta = json.loads((out / "xgboost_meta.json").read_text(encoding="utf-8"))
        self = cls(meta["num_classes"], ks=tuple(meta["ks"]), n_estimators=meta["n_estimators"],
                   early_stopping_rounds=meta["early_stopping_rounds"],
                   class_weight_power=meta["class_weight_power"])
        self.params, self.info = meta["params"], meta["info"]
        for key in self.info:
            booster = xgb.Booster()
            booster.load_model(str(out / f"xgb_{key}.ubj"))
            self.models[key] = booster
        return self
