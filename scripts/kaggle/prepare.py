"""Prepare a Kaggle GPU batch: the code snapshot as a private Kaggle dataset, and the kernel that runs it.

    python scripts/kaggle/prepare.py --user <kaggle-username>                  # seed 0, every model, Edge-IIoTset
    python scripts/kaggle/prepare.py --user <name> --seeds 1 2 --label-keys label
    kaggle datasets create  -p dist/kaggle/spiky-code                          # first time (private)
    kaggle datasets version -p dist/kaggle/spiky-code -m "<commit>"            # after a new commit
    kaggle kernels push     -p dist/kaggle/kernel                              # starts the run on 2x T4
    kaggle kernels status   <name>/spiky-batch
    kaggle kernels output   <name>/spiky-batch -p runs/kaggle                  # when it has finished

The code is taken from the committed tree (`git ls-files` at HEAD) and the tool refuses to run with
uncommitted changes to tracked files, so every Kaggle result maps to a commit (written into the snapshot
as COMMIT, and from there into every result.json). The repository stays private: no GitHub token goes
to Kaggle. The shards are a separate dataset (`scripts/data/package_kaggle.py`). Guide 08 has the steps.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
# baselines, the teacher and its fixed-exit control, and Stage 1 of the spiking student and its non-selective control
MODELS = ["spiking_mamba", "spiking_ssm_nonselective", "mamba_teacher", "mamba_fixed_k", "snn", "transformer",
          "cnn_lstm", "xgboost_prefix"]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", required=True, help="Kaggle username (owner of the datasets and the kernel)")
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--datasets", nargs="+", default=["edge_iiotset"])
    ap.add_argument("--label-keys", nargs="+", default=["label"], choices=("label", "shared_label"))
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--set", nargs="+", default=[], metavar="KEY=VALUE", help="config overrides for every job")
    ap.add_argument("--config", default=None, help="baseline-runner config, e.g. configs/baselines/stage2.yaml")
    ap.add_argument("--run-root", default=None, help="default: the config's run_root")
    ap.add_argument("--variant", action="append", default=[], metavar="TAG:KEY=VALUE[,KEY=VALUE]",
                    help="a named set of overrides (repeat for several, e.g. lambda settings of a tuning round)")
    ap.add_argument("--link", action="append", default=[], metavar="NAME=SLUG",
                    help="attach the private dataset <user>/SLUG and link it as NAME/ in the code tree")
    ap.add_argument("--round", action="append", default=[], metavar="NAME:TAG:KEY:REF:V1,V2",
                    help="a coordinate-search round, run in the given order in one session; each round picks its "
                         "winner on validation and carries it into the next "
                         "(e.g. r1_kd:kd:train.distill.lambda_kd:1.0:0.5,2.0)")
    ap.add_argument("--per-gpu", type=int, default=1,
                    help="jobs run at once on each GPU (2 fills the gaps the per-packet loop leaves on a T4)")
    ap.add_argument("--bench", nargs="*", default=None, metavar="ARG",
                    help="time one training step after the jobs (scripts/train/bench_step.py, optional extra args)")
    ap.add_argument("--reference", default="mamba_teacher", help="reference model of the paired-test table")
    ap.add_argument("--shards", default="spiky-nids-shards", help="slug of the shard dataset")
    ap.add_argument("--kernel", default="spiky-batch", help="slug of the kernel")
    ap.add_argument("--out", default=str(ROOT / "dist" / "kaggle"))
    a = ap.parse_args()

    dirty = [ln for ln in git("status", "--porcelain", "--untracked-files=no").splitlines() if ln.strip()]
    if dirty:
        print("uncommitted changes to tracked files; commit first so the run maps to a commit:\n  "
              + "\n  ".join(dirty[:20]), file=sys.stderr)
        return 1
    commit = git("rev-parse", "--short", "HEAD").strip()
    out = Path(a.out)
    code, kernel = out / "spiky-code", out / "kernel"
    for d in (code, kernel):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    files = [f for f in git("ls-files", "-z").split("\0") if f and (ROOT / f).is_file()]
    with tarfile.open(code / "spiky-src.tar.gz", "w:gz") as t:
        for f in files:
            t.add(ROOT / f, arcname=f"spiky/{f}")
        data = (commit + "\n").encode()
        info = tarfile.TarInfo("spiky/COMMIT")
        info.size = len(data)
        t.addfile(info, io.BytesIO(data))
    sys.path.insert(0, str(ROOT))
    from spiky.utils.config import load_config

    bcfg = load_config(a.config or "configs/baselines/default.yaml").baselines
    variants = []
    for v in a.variant:
        tag, _, kv = v.partition(":")
        variants.append({"tag": tag, "set": [x for x in kv.split(",") if x]})
    links = dict(x.split("=", 1) for x in a.link)
    rounds = []
    for r in a.round:
        name, tag, key, ref, vals = r.split(":")
        rounds.append({"name": name, "tag": tag, "key": key, "ref": yaml.safe_load(ref),
                       "values": [yaml.safe_load(v) for v in vals.split(",")]})
    if rounds and (len(a.models), len(a.datasets), len(a.label_keys)) != (1, 1, 1):
        print("--round tunes one model on one dataset and label key", file=sys.stderr)
        return 1
    batch = {"commit": commit, "models": a.models, "datasets": a.datasets, "label_keys": a.label_keys,
             "seeds": a.seeds, "reference": a.reference, "set": a.set, "config": a.config,
             "run_root": a.run_root or str(bcfg.run_root), "variants": variants, "links": links,
             "per_gpu": a.per_gpu, "bench": a.bench, "rounds": rounds}
    (code / "batch.json").write_text(json.dumps(batch, indent=2) + "\n", encoding="utf-8")
    (code / "dataset-metadata.json").write_text(json.dumps({
        "title": "Spiky NIDS code snapshot", "id": f"{a.user}/spiky-code",
        "licenses": [{"name": "other"}]}, indent=2) + "\n", encoding="utf-8")

    shutil.copy2(ROOT / "scripts" / "kaggle" / "run_batch.py", kernel / "run_batch.py")
    (kernel / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.user}/{a.kernel}", "title": a.kernel, "code_file": "run_batch.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",            # Kaggle's "GPU T4 x2"
        "dataset_sources": [f"{a.user}/{a.shards}", f"{a.user}/spiky-code", *(f"{a.user}/{s}" for s in links.values())],
        "competition_sources": [], "kernel_sources": []}, indent=2) + "\n", encoding="utf-8")

    n_jobs = (1 + sum(len(r["values"]) for r in rounds)) if rounds else \
        len(a.models) * len(a.datasets) * len(a.label_keys) * max(1, len(variants))
    size = (code / "spiky-src.tar.gz").stat().st_size / 1e6
    print(f"commit {commit}: {len(files)} files ({size:.1f} MB) -> {code}\n"
          f"kernel {a.user}/{a.kernel} -> {kernel}\n"
          f"batch: {n_jobs} jobs x seeds {a.seeds} ({', '.join(a.label_keys)}), {a.per_gpu} per GPU"
          + (", then the bench" if a.bench is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
