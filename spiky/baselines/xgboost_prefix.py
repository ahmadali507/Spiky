"""XGBoost on prefix statistics (plan Phase 2): the classical anchor, not a StreamingModel.

Owner: Person A. `prefix_statistics` (implemented) turns the first k packets of each flow into a
fixed-length feature vector: per header feature mean / std / min / max / last over the prefix,
plus k, flow length seen, and a 256-bin byte histogram of the prefix's masked bytes. One model is
trained per k in K_SWEEP and on the full flow, which gives the RQ2 curve for a non-streaming model.
"""

from __future__ import annotations

import numpy as np

from spiky.data.contract import N_HEADER
from spiky.metrics.classification import K_SWEEP


def prefix_statistics(header: np.ndarray, raw_bytes: np.ndarray, length: np.ndarray, k: int | None) -> np.ndarray:
    """(N, F) features from the first min(k, length) packets. k=None means the whole stored flow."""
    N, L, _ = header.shape
    kk = np.full(N, L if k is None else min(k, L)) if k is not None else np.asarray(length)
    kk = np.minimum(kk, np.asarray(length))
    feats = []
    for i in range(N):
        n = int(kk[i])
        h = header[i, :n].astype(np.float32)
        stats = np.concatenate([h.mean(0), h.std(0), h.min(0), h.max(0), h[-1]])
        hist = np.bincount(raw_bytes[i, :n].reshape(-1), minlength=256).astype(np.float32) / max(n, 1)
        feats.append(np.concatenate([stats, [n, length[i]], hist]))
    return np.stack(feats)


def feature_names() -> list[str]:
    from spiky.data.contract import HEADER_FEATURES

    names = []
    for stat in ("mean", "std", "min", "max", "last"):
        names += [f"{f.name}_{stat}" for f in HEADER_FEATURES]
    names += ["k", "length"] + [f"byte_{b}" for b in range(256)]
    assert len(names) == 5 * N_HEADER + 2 + 256
    return names


class XGBoostPrefixBaseline:
    """One booster per prefix length. Implement `fit` and `predict_after_k` (TODO(A))."""

    def __init__(self, ks: tuple[int | None, ...] = (*K_SWEEP, None), **xgb_params):
        self.ks = ks
        self.params = {"n_estimators": 400, "max_depth": 6, "learning_rate": 0.1, "tree_method": "hist", **xgb_params}
        self.models: dict[int | None, object] = {}

    def fit(self, header, raw_bytes, length, label, class_weight=None) -> None:
        # TODO(A): for k in self.ks: X = prefix_statistics(..., k); xgboost.XGBClassifier(**self.params).fit(X, y)
        raise NotImplementedError("XGBoostPrefixBaseline.fit: see TODO(A) in spiky/baselines/xgboost_prefix.py")

    def predict_after_k(self, header, raw_bytes, length, k: int | None) -> np.ndarray:
        # TODO(A): return class probabilities (N, C) from self.models[k]
        raise NotImplementedError
