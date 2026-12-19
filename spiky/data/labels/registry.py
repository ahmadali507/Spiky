"""Build the labeler and capture list for a dataset name (used by scripts/data/build_dataset.py)."""

from __future__ import annotations

from pathlib import Path

from spiky.data.labels.base import CaptureInfo, Labeler


def build(dataset: str, raw_dir: str | Path, **kwargs) -> tuple[Labeler, list[CaptureInfo]]:
    if dataset == "edge_iiotset":
        from spiky.data.labels import edge_iiotset as m

        return m.build_labeler(), m.captures(raw_dir)
    raise KeyError(f"unknown dataset {dataset!r}")
