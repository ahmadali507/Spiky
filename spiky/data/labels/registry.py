"""Build the labeler and capture list for a dataset name (used by scripts/data/build_dataset.py)."""

from __future__ import annotations

from pathlib import Path

from spiky.data.labels.base import CaptureInfo, Labeler


def build(dataset: str, raw_dir: str | Path, **kwargs) -> tuple[Labeler, list[CaptureInfo]]:
    if dataset == "edge_iiotset":
        from spiky.data.labels import edge_iiotset as m

        return m.build_labeler(), m.captures(raw_dir)
    if dataset == "cic_iot2023":
        from spiky.data.labels import cic_iot2023 as m

        return m.build_labeler(), m.captures(raw_dir)
    if dataset == "ton_iot":
        from spiky.data.labels import ton_iot as m

        labeler = m.TonIoTCsvJoinLabeler(kwargs["processed_csv"], kwargs.get("window_s", 1.0))
        caps = [CaptureInfo(path=p, dataset="ton_iot") for p in sorted(Path(raw_dir).rglob("*.pcap"))]
        return labeler, caps
    raise KeyError(f"unknown dataset {dataset!r}")
