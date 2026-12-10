"""Load a training checkpoint back into the model class it was trained with (through the registry)."""

from __future__ import annotations

from pathlib import Path

import torch

from spiky.baselines.registry import build_model


def load_checkpoint(path: str | Path, device="cpu"):
    """Returns (model on device, registry name, raw checkpoint dict)."""
    ck = torch.load(Path(path), map_location=device, weights_only=False)
    mcfg = dict(ck["config"]["model"])
    name = mcfg.pop("name", "mamba_teacher")
    model = build_model(name, ck["num_classes"], **mcfg).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    return model, name, ck
