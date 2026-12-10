"""Is this machine ready to train on the GPU?  python scripts/check_gpu.py

Prints the CUDA device PyTorch sees, runs a matmul and one Spiking Mamba training step on it,
and reports time and memory. Exit code 1 if CUDA is not available.
"""

from __future__ import annotations

import sys
import time

import torch


def main() -> int:
    print(f"torch {torch.__version__}  cuda build {torch.version.cuda}  cuda available {torch.cuda.is_available()}")
    if not torch.cuda.is_available():
        print("CUDA is not available: install the CUDA wheel (scripts/setup_env.ps1) and check the driver.")
        return 1
    dev = torch.device("cuda:0")
    p = torch.cuda.get_device_properties(dev)
    print(f"device {p.name}  {p.total_memory / 2**30:.1f} GiB  compute {p.major}.{p.minor}  driver OK")
    a = torch.randn(2048, 2048, device=dev)
    torch.cuda.synchronize()
    t0 = time.time()
    for _ in range(10):
        a = a @ a / 50
    torch.cuda.synchronize()
    print(f"matmul 2048^2 x10: {(time.time() - t0) * 1000:.0f} ms")

    from spiky.baselines.registry import build_model
    from spiky.data.contract import Batch
    from spiky.train.losses import per_packet_ce

    B, L = 64, 64
    batch = Batch(header=torch.randn(B, L, 19, device=dev),
                  raw_bytes=torch.randint(0, 256, (B, L, 64), dtype=torch.uint8, device=dev),
                  length=torch.full((B,), L, device=dev), flow_len=torch.full((B,), L, device=dev),
                  label=torch.randint(0, 6, (B,), device=dev),
                  shared_label=torch.zeros(B, dtype=torch.long, device=dev))
    model = build_model("spiking_mamba", 6).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    for i in range(3):
        torch.cuda.synchronize()
        t0 = time.time()
        out = model(batch)
        loss = per_packet_ce(out.logits, batch.label, batch.mask())
        opt.zero_grad()
        loss.backward()
        opt.step()
        torch.cuda.synchronize()
        ms = (time.time() - t0) * 1000
        print(f"spiking_mamba train step {i} (B={B}, L={L}): {ms:.0f} ms  loss {loss.item():.3f}")
    print(f"peak GPU memory {torch.cuda.max_memory_allocated(dev) / 2**20:.0f} MiB")
    print("GPU ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
