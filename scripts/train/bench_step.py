"""Time one training step of a recurrent student on the real train shards: eager vs torch.compile of the
per-packet step (`train.compile_step`), and one vs several jobs sharing one GPU (`per_gpu` of the Kaggle
runner). Run on Kaggle by `prepare.py --bench`, before the batch's jobs, so later batches are sized from
measured T4 numbers:

    python scripts/train/bench_step.py --out bench.json [--model spiking_mamba] [--batch-size 256]

Writes {"<mode>": {"ms_step", "flows_per_s", "peak_gb", ...}, "<mode>_x<N>": {...}}. Throughput of the
shared runs is the sum over the jobs, so it compares directly with the single job's flows_per_s. The
compiled run also reports its loss on the first batch against eager (same weights, same batch).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spiky.baselines.experiment import Job, compose_config  # noqa: E402
from spiky.data import NPZFlowDataset, collate_flows  # noqa: E402
from spiky.train.losses import per_packet_ce  # noqa: E402
from spiky.train.train_teacher import build_model, compile_steps, data_view, num_classes_of  # noqa: E402


def run(model_name: str, dataset: str, bs: int, steps: int, mode: str) -> dict:
    """One process: build, (compile), warm up, time `steps` training steps."""
    cfg = compose_config(Job(model_name, dataset, 0), train_config="configs/train/baseline.yaml",
                         run_root="runs/_bench", tuned_dir=None)
    dev = torch.device("cuda")
    ds = NPZFlowDataset(Path(cfg.data.dir) / "train.npz", cfg.data.label_key, data_view(cfg))
    nc = num_classes_of(Path(cfg.data.dir), cfg.data.label_key, ds.num_classes)
    torch.manual_seed(0)
    model = build_model(cfg, nc).to(dev).train()
    first = next(iter(DataLoader(ds, batch_size=bs, shuffle=False, collate_fn=collate_flows))).to(dev)
    out = {"mode": mode}
    if mode != "eager":
        out["blocks_compiled"] = compile_steps(model, mode)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    dl = DataLoader(ds, batch_size=bs, shuffle=True, collate_fn=collate_flows, drop_last=True)
    it = iter(dl)

    def step(b) -> float:
        o = model(b)
        loss = per_packet_ce(o.logits, b.label, b.mask(), None, 0.5)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        return loss.item()

    with torch.no_grad():                         # loss on a fixed batch before any update, for eager vs compiled
        o = model(first)
        out["first_loss"] = per_packet_ce(o.logits, first.label, first.mask(), None, 0.5).item()
    t = time.time()
    for _ in range(3):                            # warm-up (and the compile, when on)
        step(next(it).to(dev))
    torch.cuda.synchronize()
    out["warmup_s"] = round(time.time() - t, 1)
    torch.cuda.reset_peak_memory_stats()
    t = time.time()
    for _ in range(steps):
        step(next(it).to(dev))
    torch.cuda.synchronize()
    dt = (time.time() - t) / steps
    out.update(ms_step=round(1000 * dt, 1), flows_per_s=round(bs / dt, 1),
               peak_gb=round(torch.cuda.max_memory_allocated() / 2**30, 2),
               epoch_min_train=round(len(ds) / bs * dt / 60, 1))
    return out


def shared(args, mode: str, n: int) -> dict:
    """n copies of `run` at once on the same GPU; the combined throughput is what a per_gpu=n batch gets."""
    cmd = [sys.executable, __file__, "--child", mode, "--model", args.model, "--dataset", args.dataset,
           "--batch-size", str(args.batch_size), "--steps", str(args.steps)]
    procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, cwd=ROOT) for _ in range(n)]
    rows = []
    for p in procs:
        stdout, _ = p.communicate()
        lines = [ln for ln in stdout.splitlines() if ln.startswith("{")]
        rows.append(json.loads(lines[-1]) if p.returncode == 0 and lines else {"rc": p.returncode})
    ok = [r for r in rows if "flows_per_s" in r]
    return {"jobs": n, "ms_step_each": [r.get("ms_step") for r in rows],
            "flows_per_s": round(sum(r["flows_per_s"] for r in ok), 1) if len(ok) == n else None,
            "peak_gb_each": [r.get("peak_gb") for r in rows]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="spiking_mamba")
    ap.add_argument("--dataset", default="edge_iiotset")
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--modes", nargs="+", default=["eager", "inductor"])
    ap.add_argument("--shared", type=int, default=2, help="also time this many jobs at once per mode (0: skip)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--child", default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.child:
        print(json.dumps(run(args.model, args.dataset, args.batch_size, args.steps, args.child)), flush=True)
        return 0

    res: dict = {"model": args.model, "batch_size": args.batch_size, "gpu": torch.cuda.get_device_name(0)}
    for mode in args.modes:
        try:
            res[mode] = run(args.model, args.dataset, args.batch_size, args.steps, mode)
        except Exception as e:                     # a failed compile must not stop the batch behind it
            res[mode] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
        print(mode, res[mode], flush=True)
        torch.cuda.empty_cache()
    for mode in args.modes:
        if args.shared > 1 and "error" not in res[mode]:
            res[f"{mode}_x{args.shared}"] = shared(args, mode, args.shared)
            print(f"{mode}_x{args.shared}", res[f"{mode}_x{args.shared}"], flush=True)
    base = res.get("eager", {}).get("flows_per_s")
    if base:
        res["speedup_vs_eager"] = {k: round(v["flows_per_s"] / base, 2) for k, v in res.items()
                                   if isinstance(v, dict) and v.get("flows_per_s")}
    text = json.dumps(res, indent=1)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
