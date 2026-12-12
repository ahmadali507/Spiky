"""Stage 2 of the spiking student: one command, starting from the Stage 1 checkpoint with the frozen teacher.

    python -m spiky.train.train_student --dataset edge_iiotset                       # spiking_mamba, seed 0
    python -m spiky.train.train_student --model spiking_ssm_nonselective --set train.distill.lambda_kd=2.0
    python -m spiky.train.train_student --smoke       # whole chain on the synthetic probe set, minutes on a CPU

The job is composed like every other run (configs/train/stage2.yaml + the model and data configs), so it
is evaluated and tabled the same way and writes runs/stage2/<dataset>/<model>/seed<k>/. The teacher and
the Stage 1 student are read from runs/baselines/ (`train.distill.*_ckpt`, `train.distill.ckpt_root`).
`--smoke` first trains a teacher and a Stage 1 student for two epochs under runs/stage2_smoke/, then runs
Stage 2 from them. The loss itself is spiky/train/distill.py; the loop is spiky/train/train_teacher.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from spiky.baselines.experiment import Job, run_job

STAGE2_CONFIG = "configs/train/stage2.yaml"


def _flat(pairs: list[str]) -> dict:
    """KEY=VALUE pairs; values parsed as YAML (numbers, booleans, lists), as on the other command lines."""
    out = {}
    for p in pairs:
        k, _, v = p.partition("=")
        out[k] = yaml.safe_load(v)
    return out


def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="spiking_mamba", choices=("spiking_mamba", "spiking_ssm_nonselective"))
    ap.add_argument("--dataset", default="edge_iiotset")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--run-root", default="runs/stage2")
    ap.add_argument("--set", nargs="+", default=[], metavar="KEY=VALUE")
    ap.add_argument("--smoke", action="store_true", help="teacher + Stage 1 + Stage 2 on synthetic data")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)
    over = _flat(a.set)
    if a.smoke:
        from spiky.data.synthetic import write_dataset

        root = Path("runs/stage2_smoke").resolve()          # absolute: ckpt_root is otherwise repo-relative
        data = root / "data"
        if not (data / "meta.json").exists():
            write_dataset(data, n_flows=400, seed=0)
        base = {"data.dir": str(data), "train.epochs": 2, "train.batch_size": 64, **over}
        for m in ("mamba_teacher", a.model):
            r = run_job(Job(m, "synthetic", a.seed), run_root=root / "runs" / "baselines", tuned_dir=None,
                        overrides=base, eval_splits=("val",))
            print(f"[smoke] {m} (Stage 1 / teacher): {r['status']}, "
                  f"val macro-F1 {r.get('val_macro_f1', float('nan')):.3f}")
        over = {**base, "train.distill.ckpt_root": str(root)}
        job, run_root = Job(a.model, "synthetic", a.seed), root / "runs" / "stage2"
    else:
        job, run_root = Job(a.model, a.dataset, a.seed), Path(a.run_root)
    r = run_job(job, train_config=STAGE2_CONFIG, run_root=run_root, tuned_dir=None, overrides=over,
                eval_splits=("val", "test"), force=a.smoke)
    print(f"[stage2] {job.name}: {r['status']}; val macro-F1 {r.get('val_macro_f1', float('nan')):.3f}, "
          f"test macro-F1 {r.get('test', {}).get('macro_f1', float('nan')):.3f} -> {run_root}")
    return r


if __name__ == "__main__":
    res = main(sys.argv[1:])
    sys.exit(0 if res.get("status") == "done" else 1)
