"""Fixed seed handling (Phase 0 contract: every run is reproducible from one integer)."""

from __future__ import annotations

import os
import random

import numpy as np
import torch


def seed_everything(seed: int, deterministic: bool = True) -> None:
    """Seed python, numpy and torch (CPU + all CUDA devices).

    deterministic=True also asks cuDNN for deterministic kernels. The sequential
    selective scan is a plain loop, so this costs us almost nothing.
    """
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 - legacy global RNG is what third-party libs use
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    if deterministic:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def worker_init_fn(worker_id: int) -> None:
    """DataLoader worker seeding derived from the torch base seed."""
    base = torch.initial_seed() % 2**32
    np.random.seed(base + worker_id)  # noqa: NPY002
    random.seed(base + worker_id)
