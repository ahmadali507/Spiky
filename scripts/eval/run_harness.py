"""Evaluate one checkpoint on one processed dataset and write runs/<name>/eval_<split>.json.

    python scripts/eval/run_harness.py runs/teacher_synthetic/best.pt data/synthetic [--split test] [--step]
    python scripts/eval/run_harness.py runs/x/best.pt data/processed/<other> --label-key shared_label \
        --renormalize-from data/processed/edge_iiotset        # cross-dataset: target re-scaled to the source

The input view (TTL/window keep | drop | relative) is the one the checkpoint was trained with.

The checkpoint's stored config picks the model class through the registry, so the same command
works for the teacher, every baseline and the spiking student. The loop over models x datasets x
seeds is scripts/baselines/run_baselines.py; the tables are scripts/baselines/make_tables.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from spiky.data import NPZFlowDataset, collate_flows
from spiky.data.dataset import load_meta
from spiky.eval.harness import collect_outputs, evaluate
from spiky.utils.checkpoint import load_checkpoint


def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkpoint")
    ap.add_argument("data_dir")
    ap.add_argument("--split", default="test")
    ap.add_argument("--label-key", default="label")
    ap.add_argument("--step", action="store_true", help="evaluate through step() instead of forward()")
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--out", default=None)
    ap.add_argument("--renormalize-from", default=None,
                    help="processed dir of the training dataset: re-scale this data to its train statistics")
    a = ap.parse_args(argv)

    model, name, ck = load_checkpoint(a.checkpoint, a.device)
    view = (ck.get("config") or {}).get("data", {}).get("shortcut_features", "keep")
    renorm = load_meta(Path(a.renormalize_from) / "meta.json")["normalization"] if a.renormalize_from else None
    ds = NPZFlowDataset(Path(a.data_dir) / f"{a.split}.npz", a.label_key, view, renorm)
    meta = load_meta(Path(a.data_dir) / "meta.json")
    classes = meta["shared_classes"] if a.label_key == "shared_label" else meta["fine_classes"]
    dl = DataLoader(ds, batch_size=a.batch_size, shuffle=False, collate_fn=collate_flows)
    outputs = collect_outputs(model, dl, a.device, a.label_key, use_step=a.step)
    res = evaluate(outputs, len(classes), classes, weights=ds.weights)
    res.update({"model": name, "checkpoint": str(a.checkpoint), "dataset": meta["dataset"], "split": a.split,
                "seed": ck["config"].get("seed"), "via_step": a.step, "shortcut_features": view,
                "renormalized_from": a.renormalize_from})
    out = Path(a.out) if a.out else Path(a.checkpoint).parent / f"eval_{a.split}.json"
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    f = res["full"]
    print(f"[eval] {name} on {meta['dataset']}/{a.split}: acc {f['acc']:.3f} macro-F1 {f['macro_f1']:.3f} "
          f"F1@1 {f['macro_f1@1']:.3f} F1@8 {f['macro_f1@8']:.3f} -> {out}")
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
