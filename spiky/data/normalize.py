"""Header-feature normalization: fitted on the training split only, stored in meta.json.

Continuous features get an optional log1p and a z-score; binary and categorical columns are
stored as-is (plan Section 2.4: "Normalization statistics are fitted on the training split
only, per dataset").
"""

from __future__ import annotations

import numpy as np

from spiky.data.contract import HEADER_FEATURES, N_HEADER, continuous_indices

LOG1P_FEATURES = ("pkt_len", "tcp_window", "payload_len")
# A feature (near-)constant on train would get std ~ 0 and blow any other value up to inf in float16;
# below this std the feature is only centred (std 1), which keeps every value finite.
MIN_STD = 1e-3


def fit_normalizer(header: np.ndarray, length: np.ndarray) -> dict:
    """Per-feature transform + z-score statistics over valid packets (training split only)."""
    mask = np.arange(header.shape[1])[None, :] < length[:, None]
    stats = {"transform": {}, "mean": [0.0] * N_HEADER, "std": [1.0] * N_HEADER}
    for i in continuous_indices():
        name = HEADER_FEATURES[i].name
        x = header[:, :, i][mask].astype(np.float64)
        if name in LOG1P_FEATURES:
            x = np.log1p(np.maximum(x, 0))
            stats["transform"][name] = "log1p"
        else:
            stats["transform"][name] = "identity"
        stats["mean"][i] = float(x.mean())
        sd = float(x.std()) if x.size else 0.0
        stats["std"][i] = sd if sd >= MIN_STD else 1.0
    return stats


def apply_normalizer(header: np.ndarray, stats: dict) -> np.ndarray:
    out = header.astype(np.float32).copy()
    for i in continuous_indices():
        name = HEADER_FEATURES[i].name
        x = out[:, :, i]
        if stats["transform"].get(name) == "log1p":
            x = np.log1p(np.maximum(x, 0))
        out[:, :, i] = (x - stats["mean"][i]) / stats["std"][i]
    return out


def invert_normalizer(header: np.ndarray, stats: dict) -> np.ndarray:
    """Raw (un-normalized) features from normalized ones: the exact inverse of `apply_normalizer` (up to the
    float16 rounding of a stored shard). Binary and categorical columns pass through."""
    out = np.asarray(header, dtype=np.float32).copy()
    for i in continuous_indices():
        name = HEADER_FEATURES[i].name
        x = out[..., i] * stats["std"][i] + stats["mean"][i]
        if stats["transform"].get(name) == "log1p":
            x = np.expm1(x)
        out[..., i] = x
    return out


def renormalize(header: np.ndarray, length: np.ndarray, from_stats: dict, to_stats: dict) -> np.ndarray:
    """Re-express a shard normalized with `from_stats` (its own dataset's train split) in the statistics of
    `to_stats` (the training dataset's), for cross-dataset tests (plan RQ4): a model trained on dataset A must
    see dataset B scaled the way A's train split was, never with B's own statistics. Padding stays zero."""
    out = apply_normalizer(invert_normalizer(header, from_stats), to_stats)
    pad = np.arange(out.shape[1])[None, :] >= np.asarray(length)[:, None]
    out[pad] = 0
    return out
