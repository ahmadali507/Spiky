"""Thin YAML/OmegaConf config loading with CLI dotlist overrides.

Usage:  cfg = load_config("configs/train/teacher_synthetic.yaml", overrides=sys.argv[1:])
Every YAML may contain a `defaults:` list of other YAML paths (relative to the repo root)
that are merged first, so model/data/train configs stay in separate files.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from omegaconf import DictConfig, OmegaConf

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_with_defaults(path: Path, seen: set[Path]) -> DictConfig:
    path = path if path.is_absolute() else REPO_ROOT / path
    if path in seen:
        raise ValueError(f"circular defaults include: {path}")
    seen.add(path)
    cfg = OmegaConf.load(path)
    defaults = cfg.pop("defaults", None)
    merged = OmegaConf.create()
    if defaults:
        for d in defaults:
            merged = OmegaConf.merge(merged, _load_with_defaults(Path(d), seen))
    return OmegaConf.merge(merged, cfg)


def load_config(path: str | Path, overrides: Iterable[str] | None = None) -> DictConfig:
    cfg = _load_with_defaults(Path(path), set())
    if overrides:
        cfg = OmegaConf.merge(cfg, OmegaConf.from_dotlist(list(overrides)))
    OmegaConf.resolve(cfg)
    return cfg


def to_yaml(cfg: DictConfig) -> str:
    return OmegaConf.to_yaml(cfg)
