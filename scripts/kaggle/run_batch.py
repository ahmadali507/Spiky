"""Kaggle kernel entry: run one batch of training jobs on every GPU of a Kaggle session (guides 08 and 09).

Runs on Kaggle, not here. `scripts/kaggle/prepare.py` puts this file in the kernel folder and writes the
batch (models x datasets x label keys x seeds) into the code dataset as batch.json. On Kaggle it:

1. unpacks the code snapshot (`spiky-src.tar.gz` from the code dataset) into /kaggle/working/spiky;
2. links data/processed/<dataset> to the shard dataset's folders (read-only inputs, nothing is copied);
3. installs the few packages the Kaggle image lacks (needs the kernel's internet on);
4. runs the jobs from one queue, longest first, with one worker per GPU (CUDA_VISIBLE_DEVICES=<i>), so
   the two T4s stay busy until the queue is empty. Each job is one `run_baselines.py` call, so the
   runs, result.json files and tables are exactly those of a local run;
5. writes the results tables, removes the data links, and packs runs/ into runs.tar.gz.

Everything under /kaggle/working is kept as the kernel's output: progress.log and jobs.jsonl (one line per
finished job) show the state, logs/<job>.log holds each job's full output.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

INPUT = Path(os.environ.get("SPIKY_KAGGLE_INPUT", "/kaggle/input"))      # overridable for a local rehearsal
WORK = Path(os.environ.get("SPIKY_KAGGLE_WORK", "/kaggle/working"))
SRC = WORK / "spiky"
STOP_STARTING_AFTER_H = 10.5          # a Kaggle session ends at 12 h; a job started later may not finish
# rough GPU hours per job on a T4 (Edge-IIoTset = 1; TON_IoT has ~2.9x its train flows): longest first
COST = {"spiking_mamba": 6.0, "spiking_ssm_nonselective": 6.0,
        "mamba_teacher": 3.0, "mamba_fixed_k": 3.0, "snn": 2.5, "transformer": 0.7, "cnn_lstm": 0.5,
        "xgboost_prefix": 0.6}
SIZE = {"edge_iiotset": 1.0, "ton_iot": 2.9, "cic_iot2023": 2.0}
T0 = time.time()
# the snapshot's package first, before any installed copy of spiky
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(SRC), os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep),
       "PYTHONUNBUFFERED": "1"}
LOCK = threading.Lock()


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')} +{(time.time() - T0) / 3600:.2f}h] {msg}"
    print(line, flush=True)
    with LOCK, open(WORK / "progress.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def find_one(name: str) -> Path:
    hits = sorted(INPUT.rglob(name))
    if not hits:
        raise FileNotFoundError(f"{name} not found under {INPUT}: is the dataset attached to the kernel?")
    return hits[0]


def unpack_code() -> dict:
    batch = json.loads(find_one("batch.json").read_text(encoding="utf-8"))
    if SRC.exists():
        shutil.rmtree(SRC)
    tars = sorted(p for p in INPUT.rglob("spiky-src.tar.gz") if p.is_file())   # Kaggle may unpack it on upload
    if tars:
        with tarfile.open(tars[0]) as t:
            try:
                t.extractall(WORK, filter="data")
            except TypeError:                # Python without extraction filters; our own archive
                t.extractall(WORK)
    else:                                   # Kaggle unpacked the archive on upload
        init = next(p for p in INPUT.rglob("spiky/__init__.py") if (p.parents[1] / "scripts").is_dir())
        shutil.copytree(init.parents[1], SRC)
    log(f"code at {SRC}, commit {(SRC / 'COMMIT').read_text().strip() if (SRC / 'COMMIT').exists() else '?'}")
    return batch


def link_data(datasets: list[str]) -> None:
    proc = SRC / "data" / "processed"
    proc.mkdir(parents=True, exist_ok=True)
    for ds in datasets:
        meta = next((p for p in INPUT.rglob("meta.json") if p.parent.name == ds), None)
        if meta is None:
            log(f"WARNING: no shards for {ds} under {INPUT}; its jobs will be skipped")
            continue
        try:
            (proc / ds).symlink_to(meta.parent, target_is_directory=True)
        except OSError:                      # no symlink rights (a Windows rehearsal): copy instead
            shutil.copytree(meta.parent, proc / ds)
        log(f"data {ds} -> {meta.parent}")


def install_missing() -> None:
    need = {"omegaconf": "omegaconf>=2.3", "polars": "polars>=1.0", "xgboost": "xgboost", "torchinfo": "torchinfo"}
    missing = []
    for mod, req in need.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(req)
    if missing:
        log(f"pip install {' '.join(missing)}")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *missing], check=True)


def gpus() -> int:
    """GPUs PyTorch can use (nvidia-smi is not on every image's PATH). 0 stops the batch: 24 jobs on CPU
    would only burn the session (a Kaggle account gets GPUs once its phone number is verified)."""
    r = subprocess.run([sys.executable, "-c", "import torch; n = torch.cuda.device_count(); print(torch.__version__, "
                        "torch.version.cuda, n, *[torch.cuda.get_device_name(i) for i in range(n)], sep='|')"],
                       capture_output=True, text=True, env=ENV)
    parts = r.stdout.strip().split("|")
    log(f"torch {parts[0]} (CUDA {parts[1] if len(parts) > 1 else '?'}), GPUs: {' | '.join(parts[3:]) or 'none'}"
        + (f"  {r.stderr.strip()[-300:]}" if r.returncode else ""))
    return int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0


def worker(gpu: int, jobs: queue.Queue, results: list, extra: list[str]) -> None:
    while True:
        try:
            model, ds, key, seeds = jobs.get_nowait()
        except queue.Empty:
            return
        name = f"{key}-{ds}-{model}"
        if (time.time() - T0) / 3600 > STOP_STARTING_AFTER_H:
            log(f"GPU{gpu} NOT STARTED {name}: past {STOP_STARTING_AFTER_H} h")
            results.append({"job": name, "status": "not started"})
            continue
        log(f"GPU{gpu} start {name}")
        t = time.time()
        cmd = [sys.executable, "scripts/baselines/run_baselines.py", "--models", model, "--datasets", ds,
               "--seeds", *map(str, seeds), "--label-key", key, "--no-tuned", *extra]
        env = {**ENV, "CUDA_VISIBLE_DEVICES": str(gpu)}
        with open(WORK / "logs" / f"{name}.log", "w", encoding="utf-8") as f:
            rc = subprocess.run(cmd, cwd=SRC, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
        row = {"job": name, "gpu": gpu, "rc": rc, "hours": round((time.time() - t) / 3600, 3)}
        results.append(row)
        with LOCK, open(WORK / "jobs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        log(f"GPU{gpu} {'done' if rc == 0 else f'FAILED (rc {rc})'} {name} in {row['hours']:.2f} h")


def main() -> int:
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    batch = unpack_code()
    link_data(batch["datasets"])
    install_missing()
    n = gpus()
    if n == 0:
        log("no GPU in this session: check the kernel's accelerator (GPU T4 x2) and the account's phone verification")
        return 2
    todo = sorted(((m, d, k, batch["seeds"]) for k in batch["label_keys"] for d in batch["datasets"]
                   for m in batch["models"]),
                  key=lambda j: -COST.get(j[0], 1.0) * SIZE.get(j[1], 1.0) * len(j[3]))
    log(f"{len(todo)} jobs on {n} GPU(s): " + ", ".join(f"{k}-{d}-{m}" for m, d, k, _ in todo))
    jobs: queue.Queue = queue.Queue()
    for j in todo:
        jobs.put(j)
    results: list = []
    extra = ["--set", *batch["set"]] if batch.get("set") else []
    threads = [threading.Thread(target=worker, args=(g, jobs, results, extra)) for g in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    for key in batch["label_keys"]:          # one table per label key over every finished run
        root = "runs/baselines" + ("_shared" if key == "shared_label" else "")
        code = (f"from spiky.baselines.results import write_results; print(*write_results({root!r}, "
                f"reference={batch.get('reference')!r})[:2])")
        r = subprocess.run([sys.executable, "-c", code], cwd=SRC, env=ENV, capture_output=True, text=True)
        log(f"tables {root}: {r.stdout.strip() or r.stderr.strip()[-300:]}")
    shutil.rmtree(SRC / "data" / "processed")          # the links only: inputs stay read-only, output stays small
    with tarfile.open(WORK / "runs.tar.gz", "w:gz") as t:
        t.add(SRC / "runs", arcname="runs")
    bad = [r for r in results if r.get("rc", 1) != 0]
    log(f"finished: {len(results) - len(bad)} of {len(results)} jobs ok; runs packed in runs.tar.gz")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
