"""Operation counts and energy for one checkpoint on one dataset split (RQ3).

    python scripts/energy/run_energy.py runs/teacher_synthetic/best.pt data/synthetic [--split test]

TODO(A): per-time-step attribution so that counts stop at L_halt (configs/energy/default.yaml:halting_tau),
spike rates per layer from SpikeRecorder joined with the counts, and the memory-access estimate.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from spiky.data import NPZFlowDataset, collate_flows
from spiky.energy.counter import OpCounter
from spiky.metrics.spikes import SpikeRecorder
from spiky.utils.checkpoint import load_checkpoint


def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkpoint")
    ap.add_argument("data_dir")
    ap.add_argument("--split", default="test")
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args(argv)
    model, name, ck = load_checkpoint(a.checkpoint, a.device)
    view = (ck.get("config") or {}).get("data", {}).get("shortcut_features", "keep")   # the model's input view
    dl = DataLoader(NPZFlowDataset(Path(a.data_dir) / f"{a.split}.npz", shortcut=view), batch_size=a.batch_size,
                    collate_fn=collate_flows)
    with torch.no_grad(), OpCounter(model) as oc, SpikeRecorder(model) as sr:
        for batch in dl:
            model(batch.to(a.device))
            oc.next_batch()
            sr.next_batch()
    s = oc.summary()
    spiking = bool(model.spiking_modules())
    s.update({"model": name, "mean_spike_rate": sr.mean_rate() if spiking else None,
              "n_flows": len(dl.dataset), "per_module": oc.per_module()})
    if spiking:
        s["spike_rate_per_module"] = {k: v["rate"] for k, v in sr.summary().items()}
    if hasattr(model, "manual_ops_per_packet"):
        # TODO(A): multiply by the packets actually processed per flow (L_halt) and add to the totals
        s["manual_ops_per_packet"] = model.manual_ops_per_packet()
    out = Path(a.checkpoint).parent / f"energy_{a.split}.json"
    out.write_text(json.dumps(s, indent=2), encoding="utf-8")
    print(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    main(sys.argv[1:])
