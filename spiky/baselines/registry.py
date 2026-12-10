"""Model registry: one name per model, one `build(num_classes, **cfg)` each.

Every training, evaluation, energy and export script resolves `cfg.model.name` here, so adding a
baseline is: write the class, register it, set `implemented = True`. `tests/test_model_registry.py`
then runs the full model-contract test-suite (shapes, forward == step, gradients) on it for free.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # avoid the models -> registry -> models import cycle at runtime
    from spiky.models.base import StreamingModel


@dataclass(frozen=True)
class ModelEntry:
    name: str
    build: Callable[..., StreamingModel]
    owner: str                      # "A" or "B"
    purpose: str
    implemented: bool = True


MODEL_REGISTRY: dict[str, ModelEntry] = {}


def register(name: str, owner: str, purpose: str, implemented: bool = True):
    def deco(fn: Callable[..., StreamingModel]):
        MODEL_REGISTRY[name] = ModelEntry(name, fn, owner, purpose, implemented)
        return fn
    return deco


def _ensure_loaded() -> None:
    # importing the modules runs their @register decorators
    for mod in ("spiky.models.mamba.teacher", "spiky.models.spiking.model", "spiky.baselines.cnn_lstm",
                "spiky.baselines.transformer", "spiky.baselines.snn"):
        importlib.import_module(mod)


def build_model(name: str, num_classes: int, **cfg) -> StreamingModel:
    _ensure_loaded()
    if name not in MODEL_REGISTRY:
        raise KeyError(f"unknown model {name!r}; registered: {sorted(MODEL_REGISTRY)}")
    entry = MODEL_REGISTRY[name]
    if not entry.implemented:
        raise NotImplementedError(f"model {name!r} is registered but not implemented yet (owner: Person {entry.owner})")
    return entry.build(num_classes=num_classes, **cfg)


def implemented_models() -> list[str]:
    _ensure_loaded()
    return sorted(n for n, e in MODEL_REGISTRY.items() if e.implemented)


def all_models() -> dict[str, ModelEntry]:
    _ensure_loaded()
    return dict(MODEL_REGISTRY)
