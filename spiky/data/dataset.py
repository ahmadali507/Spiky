"""NPZ shard loading and collation into `Batch` (contract v0.1).

One .npz per split holds the whole split (sizes are small: <= 50k flows per class).
Keys and dtypes are exactly those in docs/contracts/data_contract.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from spiky.data.contract import BYTES_PER_PACKET, HEADER_INDEX, L_MAX, N_HEADER, Batch, shortcut_indices

REQUIRED_KEYS = ("header", "raw_bytes", "length", "flow_len", "label", "shared_label")
SHORTCUT_MODES = ("keep", "drop", "relative")


def shortcut_view(header: np.ndarray, length: np.ndarray, mode: str = "keep") -> np.ndarray:
    """How the model sees the testbed-OS features TTL and TCP window (ADR 0008). Same for every model.

    keep:     as stored (absolute values: they name the testbed's hosts, a shortcut).
    drop:     zeroed (= the train mean after z-scoring).
    relative: each packet's value minus that of the first packet in the same direction, so a host's own
              level cancels and only changes inside the flow remain (spoofed TTLs, window dynamics).
              Causal: it needs only the first packet of each direction, so it streams.
    Works on normalized headers (an affine view of the raw values), padding left as it is."""
    assert mode in SHORTCUT_MODES, mode
    if mode == "keep":
        return header
    idx = shortcut_indices()
    out = header.copy()
    if mode == "drop":
        out[:, :, idx] = 0
        return out
    n, L, _ = header.shape
    vals = header[:, :, idx].astype(np.float32)                              # (N, L, 2)
    valid = np.arange(L)[None, :] < np.asarray(length)[:, None]
    fwd = header[:, :, HEADER_INDEX["direction"]] > 0.5
    rows = np.arange(n)
    res = vals.copy()
    for same in (valid & fwd, valid & ~fwd):
        first = same.argmax(1)                                               # 0 when the direction is absent
        base = vals[rows, first]                                             # (N, 2)
        res = np.where(same[:, :, None], vals - base[:, None, :], res)
    out[:, :, idx] = res.astype(out.dtype)
    return out


def load_shard(path: str | Path, shortcut: str = "keep", renormalize_to: dict | None = None
               ) -> dict[str, np.ndarray]:
    """One split shard. `renormalize_to`: another dataset's train statistics (meta.json "normalization")
    to re-scale this shard's header to, for cross-dataset tests; applied before the shortcut view, so both
    datasets go through the same view of the same scale. Optional keys (weights, capture_id) come along."""
    with np.load(path) as z:
        d = {k: z[k] for k in REQUIRED_KEYS}
        for k in ("weight", "weight_distinct", "capture_id"):
            if k in z.files:
                d[k] = z[k]
    n, L, F = d["header"].shape
    assert F == N_HEADER, f"{path}: header has {F} features, contract says {N_HEADER}"
    assert L <= L_MAX
    assert d["raw_bytes"].shape == (n, L, BYTES_PER_PACKET) and d["raw_bytes"].dtype == np.uint8
    assert d["header"].dtype in (np.float16, np.float32)
    assert not np.isnan(d["header"].astype(np.float32)).any()
    if renormalize_to is not None:
        from spiky.data.normalize import renormalize

        own = load_meta(Path(path).parent / "meta.json")["normalization"]
        d["header"] = renormalize(d["header"], d["length"], own, renormalize_to).astype(d["header"].dtype)
    d["header"] = shortcut_view(d["header"], d["length"], shortcut)
    return d


def select_labelled(d: dict[str, np.ndarray], label_key: str) -> dict[str, np.ndarray]:
    """Rows whose `label_key` is a class (>= 0). Shared-taxonomy labels are -1 for families outside the six
    shared classes (backdoor, ransomware); they are not trained or scored in the cross-dataset protocol."""
    keep = d[label_key] >= 0
    return d if keep.all() else {k: v[keep] for k, v in d.items()}


def load_weights(path: str | Path, kind: str = "weight") -> np.ndarray:
    """Per-flow weights of a shard (ADR 0007), or ones for a shard built without them.
    kind="weight": natural proportions with repeats (the plan's val/test proportions);
    kind="weight_distinct": each distinct sequence once. Weighted metrics on a capped split estimate the
    corresponding natural-proportion metrics."""
    assert kind in ("weight", "weight_distinct"), kind
    with np.load(path) as z:
        n = z["label"].shape[0]
        return z[kind].astype(np.float64) if kind in z.files else np.ones(n, np.float64)


def load_meta(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class NPZFlowDataset(Dataset):
    """Flows from one split shard, kept in RAM as numpy and converted per item. With label_key
    "shared_label" the flows outside the shared taxonomy (-1) are left out. `weights` holds the per-flow
    natural-proportion weights in item order (ones for a shard built without them)."""

    def __init__(self, shard_path: str | Path, label_key: str = "label", shortcut: str = "keep",
                 renormalize_to: dict | None = None):
        assert label_key in ("label", "shared_label")
        self.d = select_labelled(load_shard(shard_path, shortcut, renormalize_to), label_key)
        self.label_key = label_key
        self.path = Path(shard_path)
        self.weights = self.d["weight"].astype(np.float64) if "weight" in self.d else np.ones(len(self))

    def __len__(self) -> int:
        return self.d["header"].shape[0]

    def __getitem__(self, i: int) -> dict[str, np.ndarray]:
        return {k: self.d[k][i] for k in REQUIRED_KEYS}

    @property
    def num_classes(self) -> int:
        return int(self.d[self.label_key].max()) + 1

    def class_counts(self) -> np.ndarray:
        y = self.d[self.label_key]
        y = y[y >= 0]
        return np.bincount(y, minlength=self.num_classes)


def collate_flows(items: list[dict[str, np.ndarray]], trim: bool = True) -> Batch:
    """Stack flows; optionally trim the padded time axis to the longest flow in the batch."""
    header = torch.from_numpy(np.stack([it["header"] for it in items]).astype(np.float32))
    raw_bytes = torch.from_numpy(np.stack([it["raw_bytes"] for it in items]))
    length = torch.as_tensor(np.array([it["length"] for it in items]), dtype=torch.int64)
    flow_len = torch.as_tensor(np.array([it["flow_len"] for it in items]), dtype=torch.int64)
    label = torch.as_tensor(np.array([it["label"] for it in items]), dtype=torch.int64)
    shared = torch.as_tensor(np.array([it["shared_label"] for it in items]), dtype=torch.int64)
    if trim:
        L = int(length.max())
        header, raw_bytes = header[:, :L], raw_bytes[:, :L]
    return Batch(header, raw_bytes, length, flow_len, label, shared)
