"""Write and validate data-contract shards (`<split>.npz` + `meta.json`).

Every pipeline (synthetic or real) ends here, so the format can only drift in one place.
`validate_shard` is the automated half of the Phase 1 gate: "shapes correct, no NaNs".
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from spiky.data.contract import BYTES_PER_PACKET, HEADER_FEATURES, L_MAX, N_HEADER, SCHEMA_VERSION, SHARED_CLASSES

SPLITS = ("train", "val", "test")
DTYPES = {
    "header": np.float16,
    "raw_bytes": np.uint8,
    "length": np.int16,
    "flow_len": np.int32,
    "label": np.int16,
    "shared_label": np.int8,
}
# Optional per-flow arrays (schema v2). Loaders that only read DTYPES keys are unaffected.
#   weight      occurrences the flow stands for x distinct flows of its (capture, class, split) / written
#               (natural proportions, repeats included; ADR 0007)
#   capture_id  index into meta["captures"]: for per-capture error analysis, never a model input
#   weight_distinct  the same with each distinct sequence counted once (repeats inside the split ignored)
OPTIONAL_DTYPES = {
    "weight": np.float32,
    "weight_distinct": np.float32,
    "capture_id": np.int16,
}


def write_split(path: str | Path, arrays: dict[str, np.ndarray]) -> None:
    """Cast to contract dtypes, zero padded header positions and save compressed."""
    out = {}
    for key, dtype in DTYPES.items():
        out[key] = np.asarray(arrays[key]).astype(dtype)
    for key, dtype in OPTIONAL_DTYPES.items():
        if key in arrays:
            out[key] = np.asarray(arrays[key]).astype(dtype)
    pad = np.arange(L_MAX)[None, :] >= out["length"][:, None]
    out["header"][pad] = 0
    out["raw_bytes"][pad] = 0
    np.savez_compressed(Path(path), **out)


def build_meta(dataset: str, fine_classes: list[str], fine_to_shared: dict[str, str],
               normalization: dict, class_counts: dict[str, list[int]], **extra) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": dataset,
        "fine_classes": list(fine_classes),
        "shared_classes": list(SHARED_CLASSES),
        "fine_to_shared": dict(fine_to_shared),
        "header_features": [f.name for f in HEADER_FEATURES],
        "normalization": normalization,
        "class_counts": class_counts,
        "L_max": L_MAX,
        "bytes_per_packet": BYTES_PER_PACKET,
        **extra,
    }


def write_meta(out_dir: str | Path, meta: dict) -> None:
    (Path(out_dir) / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def validate_shard(path: str | Path, n_fine_classes: int | None = None) -> list[str]:
    """Return a list of contract violations (empty list == the shard passes)."""
    problems: list[str] = []
    with np.load(Path(path)) as z:
        d = {k: z[k] for k in z.files}
    for key, dtype in DTYPES.items():
        if key not in d:
            problems.append(f"missing key {key!r}")
        elif d[key].dtype != dtype:
            problems.append(f"{key}: dtype {d[key].dtype}, contract says {np.dtype(dtype)}")
    if problems:
        return problems
    n = d["label"].shape[0]
    if d["header"].shape != (n, L_MAX, N_HEADER):
        problems.append(f"header shape {d['header'].shape} != {(n, L_MAX, N_HEADER)}")
    if d["raw_bytes"].shape != (n, L_MAX, BYTES_PER_PACKET):
        problems.append(f"raw_bytes shape {d['raw_bytes'].shape} != {(n, L_MAX, BYTES_PER_PACKET)}")
    hf = d["header"].astype(np.float32)
    if np.isnan(hf).any():
        problems.append("NaN in header")
    if np.isinf(hf).any():
        problems.append("inf in header (float16 overflow: check the normalization std)")
    if n and (d["length"].min() < 1 or d["length"].max() > L_MAX):
        problems.append(f"length out of range [{d['length'].min()}, {d['length'].max()}]")
    if (d["flow_len"] < d["length"]).any():
        problems.append("flow_len < length for some flows")
    if n and (d["label"] < 0).any():
        problems.append("negative fine label")
    if n_fine_classes is not None and n and d["label"].max() >= n_fine_classes:
        problems.append(f"label {d['label'].max()} >= n_fine_classes {n_fine_classes}")
    if n and (d["shared_label"].max() >= len(SHARED_CLASSES) or d["shared_label"].min() < -1):
        problems.append("shared_label outside [-1, 5]")
    pad = np.arange(L_MAX)[None, :] >= d["length"][:, None]
    if n and (d["header"][pad] != 0).any():
        problems.append("non-zero header values past length")
    for key, dtype in OPTIONAL_DTYPES.items():
        if key not in d:
            continue
        if d[key].dtype != dtype or d[key].shape != (n,):
            problems.append(f"{key}: dtype {d[key].dtype} shape {d[key].shape}, contract says {np.dtype(dtype)} ({n},)")
        elif key.startswith("weight") and n and (~np.isfinite(d[key]) | (d[key] < 1.0 - 1e-3)).any():
            problems.append(f"{key} must be finite and >= 1 (natural / written)")
        elif key == "capture_id" and n and d[key].min() < 0:
            problems.append("negative capture_id")
    return problems


def validate_dataset(out_dir: str | Path) -> dict[str, list[str]]:
    """Validate meta.json and every split; returns {file: problems}."""
    out = Path(out_dir)
    report: dict[str, list[str]] = {}
    meta_path = out / "meta.json"
    if not meta_path.exists():
        report["meta.json"] = ["missing"]
        n_fine = None
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        n_fine = len(meta.get("fine_classes", []))
        missing = [k for k in ("schema_version", "dataset", "fine_classes", "fine_to_shared",
                               "header_features", "normalization", "class_counts") if k not in meta]
        report["meta.json"] = [f"missing field {k}" for k in missing]
        if meta.get("schema_version") != SCHEMA_VERSION:
            report["meta.json"].append(f"schema_version {meta.get('schema_version')} != {SCHEMA_VERSION}")
    for split in SPLITS:
        p = out / f"{split}.npz"
        report[p.name] = ["missing"] if not p.exists() else validate_shard(p, n_fine)
    return report
