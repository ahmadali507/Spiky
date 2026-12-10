import numpy as np
import pytest
import torch

from spiky.data.contract import Batch
from spiky.data.synthetic import generate_flows, stack_flows
from spiky.utils.seed import seed_everything


@pytest.fixture(autouse=True)
def _seed():
    seed_everything(0)


@pytest.fixture
def small_batch() -> Batch:
    flows = generate_flows(24, seed=1)
    d = stack_flows(flows)
    L = int(d["length"].max())
    # standardize continuous columns roughly so values are O(1), as the real pipeline does
    h = d["header"][:, :L].astype(np.float32)
    for i in (0, 1, 3, 4, 10, 17):
        col = h[:, :, i]
        h[:, :, i] = (col - col.mean()) / (col.std() + 1e-6)
    return Batch(
        header=torch.from_numpy(h),
        raw_bytes=torch.from_numpy(d["raw_bytes"][:, :L]),
        length=torch.from_numpy(d["length"].astype(np.int64)),
        flow_len=torch.from_numpy(d["flow_len"].astype(np.int64)),
        label=torch.from_numpy(d["label"].astype(np.int64)),
        shared_label=torch.from_numpy(d["shared_label"].astype(np.int64)),
    )
