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

from spiky.data.contract import BYTES_PER_PACKET, L_MAX, N_HEADER, Batch

REQUIRED_KEYS = ("header", "raw_bytes", "length", "flow_len", "label", "shared_label")


def load_shard(path: str | Path) -> dict[str, np.ndarray]:
    with np.load(path) as z:
        d = {k: z[k] for k in REQUIRED_KEYS}
    n, L, F = d["header"].shape
    assert F == N_HEADER, f"{path}: header has {F} features, contract says {N_HEADER}"
    assert L <= L_MAX
    assert d["raw_bytes"].shape == (n, L, BYTES_PER_PACKET) and d["raw_bytes"].dtype == np.uint8
    assert d["header"].dtype in (np.float16, np.float32)
    assert not np.isnan(d["header"].astype(np.float32)).any()
    return d


def load_meta(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class NPZFlowDataset(Dataset):
    """Flows from one split shard, kept in RAM as numpy and converted per item."""

    def __init__(self, shard_path: str | Path, label_key: str = "label"):
        self.d = load_shard(shard_path)
        assert label_key in ("label", "shared_label")
        self.label_key = label_key
        self.path = Path(shard_path)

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
