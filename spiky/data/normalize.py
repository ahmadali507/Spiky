"""Header-feature normalization: fitted on the training split only, stored in meta.json.

Continuous features get an optional log1p and a z-score; binary and categorical columns are
stored as-is (plan Section 2.4: "Normalization statistics are fitted on the training split
only, per dataset").
"""

from __future__ import annotations

import numpy as np

from spiky.data.contract import HEADER_FEATURES, N_HEADER, continuous_indices

LOG1P_FEATURES = ("pkt_len", "tcp_window", "payload_len")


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
        stats["std"][i] = float(x.std() + 1e-6)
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
