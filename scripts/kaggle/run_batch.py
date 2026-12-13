"""Kaggle kernel entry: run one batch of training jobs on every GPU of a Kaggle session (guides 08 and 09).

Runs on Kaggle, not here. `scripts/kaggle/prepare.py` puts this file in the kernel folder and writes the
batch (models x datasets x label keys x seeds) into the code dataset as batch.json. On Kaggle it:

1. unpacks the code snapshot (`spiky-src.tar.gz` from the code dataset) into /kaggle/working/spiky;
2. links data/processed/<dataset> to the shard dataset's folders (read-only inputs, nothing is copied);
3. installs the few packages the Kaggle image lacks (needs the kernel's internet on);
4. runs the jobs from one queue, longest first, with `per_gpu` workers per GPU (CUDA_VISIBLE_DEVICES=<i>),
   so the two T4s stay busy until the queue is empty. The recurrent models step through the packets one
   at a time and leave a T4 waiting on Python between small kernels; two jobs on one GPU fill those gaps.
   Each job is one `run_baselines.py` call, so the runs, result.json files and tables are exactly those
   of a local run. With `rounds` set, the jobs are a coordinate search (run_rounds): each round's winner
   is picked on validation and carried into the next round, all in this session. With `bench` set,
   scripts/train/bench_step.py then times one training step (eager vs torch.compile, one vs two jobs
   per GPU) into bench.json, after the jobs so it delays none of them;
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
KILL_AFTER_H = 11.5                   # stop jobs still running then, so the outputs are packed before Kaggle's
                                      # 12 h limit ends the session (a killed session may keep no output at all)
# rough GPU hours per job on a T4 (Edge-IIoTset = 1; TON_IoT has ~2.9x its train flows): longest first
COST = {"spiking_mamba": 6.0, "spiking_ssm_nonselective": 6.0,
        "mamba_teacher": 3.0, "mamba_fixed_k": 3.0, "snn": 2.5, "transformer": 0.7, "cnn_lstm": 0.5,
        "xgboost_prefix": 0.6}
SIZE = {"edge_iiotset": 1.0, "ton_iot": 2.9, "cic_iot2023": 2.0}
T0 = time.time()
# the snapshot's package first, before any installed copy of spiky
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(SRC), os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep),
       "PYTHONUNBUFFERED": "1", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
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


def link_inputs(links: dict[str, str]) -> None:
    """SRC/<name> -> the folder of the attached Kaggle dataset <slug> (e.g. checkpoints for Stage 2).
    Kaggle unpacks an uploaded folder without its own name (a dataset made from runs/ holds baselines/...),
    so link it one level down where the code expects that name: --link ckpts/runs=spiky-ckpts."""
    for name, slug in links.items():
        hit = next((p for p in sorted(INPUT.rglob(slug)) if p.is_dir()), None)
        if hit is None:
            raise FileNotFoundError(f"input dataset {slug!r} not attached (needed as {name}/)")
        (SRC / name).parent.mkdir(parents=True, exist_ok=True)   # NAME may be nested, e.g. ckpts/runs
        try:
            (SRC / name).symlink_to(hit, target_is_directory=True)
        except OSError:
            shutil.copytree(hit, SRC / name)
        log(f"input {name} -> {hit}")


def make_jobs(batch: dict) -> list[dict]:
    """One job per (variant, label key, dataset, model). A variant is a named set of config overrides
    (e.g. one lambda setting of the Stage 2 tuning) with its own run root, so its runs never collide."""
    out = []
    root = batch.get("run_root", "runs/baselines")
    for v in batch.get("variants") or [{"tag": "", "set": []}]:
        for key in batch["label_keys"]:
            run_root = root + (f"/{v['tag']}" if v["tag"] else "") + ("_shared" if key == "shared_label" else "")
            for ds in batch["datasets"]:
                for model in batch["models"]:
                    out.append({"name": "-".join(x for x in (v["tag"], key, ds, model) if x), "model": model,
                                "ds": ds, "key": key, "seeds": batch["seeds"], "run_root": run_root,
                                "set": [*batch.get("set", []), *v.get("set", [])],
                                "cost": COST.get(model, 1.0) * SIZE.get(ds, 1.0) * len(batch["seeds"])})
    return sorted(out, key=lambda j: -j["cost"])


def slots(n_gpus: int, per_gpu: int) -> list[tuple[int, str]]:
    """(gpu, label) of every worker: per_gpu workers on each GPU, GPU-major so the first jobs spread
    over the GPUs before any GPU gets a second one."""
    per_gpu = max(1, int(per_gpu))
    return [(g, f"GPU{g}" if per_gpu == 1 else f"GPU{g}.{s}") for s in range(per_gpu) for g in range(n_gpus)]


def worker(gpu: int, label: str, jobs: queue.Queue, results: list, config: str | None) -> None:
    while True:
        try:
            job = jobs.get_nowait()
        except queue.Empty:
            return
        name = job["name"]
        if (time.time() - T0) / 3600 > STOP_STARTING_AFTER_H:
            log(f"{label} NOT STARTED {name}: past {STOP_STARTING_AFTER_H} h")
            results.append({"job": name, "status": "not started"})
            continue
        log(f"{label} start {name}")
        t = time.time()
        cmd = [sys.executable, "scripts/baselines/run_baselines.py", "--models", job["model"], "--datasets", job["ds"],
               "--seeds", *map(str, job["seeds"]), "--label-key", job["key"], "--no-tuned",
               "--run-root", job["run_root"], *(["--config", config] if config else []),
               *(["--set", *job["set"]] if job["set"] else [])]
        env = {**ENV, "CUDA_VISIBLE_DEVICES": str(gpu)}
        with open(WORK / "logs" / f"{name}.log", "w", encoding="utf-8") as f:
            p = subprocess.Popen(cmd, cwd=SRC, env=env, stdout=f, stderr=subprocess.STDOUT)
            try:
                rc = p.wait(timeout=max(1.0, KILL_AFTER_H * 3600 - (time.time() - T0)))
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                rc = -9
                log(f"{label} KILLED {name}: still running at {KILL_AFTER_H} h, packing the outputs instead")
        row = {"job": name, "gpu": label, "rc": rc, "hours": round((time.time() - t) / 3600, 3)}
        results.append(row)
        with LOCK, open(WORK / "jobs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        log(f"{label} {'done' if rc == 0 else f'FAILED (rc {rc})'} {name} in {row['hours']:.2f} h")


TIE = 0.002     # a candidate must beat the round's reference by more than this (scripts/train/select_stage2.py)


def round_jobs(batch: dict, rnd: dict, cur: dict, first: bool) -> list[dict]:
    """The runs of one tuning round: each candidate value of rnd["key"], every other tuned key pinned to
    `cur` (the earlier rounds' winners, the later rounds' references). The first round also runs its
    reference; later rounds reuse the previous winner as theirs, which by the pinning is exactly the
    same configuration whatever the config files' defaults are."""
    (model,), (ds,), (key,) = batch["models"], batch["datasets"], batch["label_keys"]
    values = ([rnd["ref"]] if first else []) + list(rnd["values"])
    out = []
    for v in values:
        tag = f"{rnd['tag']}{v}" + ("_ref" if first and v == rnd["ref"] else "")
        sets = [*batch.get("set", []), *(f"{k}={x}" for k, x in cur.items() if k != rnd["key"]), f"{rnd['key']}={v}"]
        out.append({"name": f"{rnd['name']}-{tag}", "model": model, "ds": ds, "key": key, "seeds": batch["seeds"],
                    "run_root": f"{batch['run_root']}/{rnd['name']}/{tag}", "set": sets, "value": v,
                    "cost": COST.get(model, 1.0)})
    return out


def val_f1(job: dict) -> float | None:
    """Validation macro-F1 of a finished run (the only number tuning ever looks at), None if it failed."""
    res = SRC / job["run_root"] / job["ds"] / job["model"] / f"seed{job['seeds'][0]}" / "result.json"
    if not res.exists():
        return None
    r = json.loads(res.read_text(encoding="utf-8"))
    return float(r["val_macro_f1"]) if r.get("status") == "done" and "val_macro_f1" in r else None


def pick(ref: dict, candidates: list[dict]) -> tuple[dict, list[dict]]:
    """The round's winner: the best candidate if it beats the reference by more than TIE, else the
    reference. Rows carry the value and validation macro-F1 of every run, for rounds.json."""
    rows = [{"value": j["value"], "run": j["run_root"], "val_macro_f1": val_f1(j), "reference": j is ref}
            for j in [ref, *candidates]]
    best = max((r for r in rows[1:] if r["val_macro_f1"] is not None), key=lambda r: r["val_macro_f1"], default=None)
    win = rows[0] if best is None or best["val_macro_f1"] <= rows[0]["val_macro_f1"] + TIE else best
    return next(j for j in [ref, *candidates] if j["run_root"] == win["run"]), rows


def run_rounds(batch: dict, run: callable) -> list[dict]:
    """Coordinate search in the given order, all in this session: run a round, pick its winner on
    validation, carry the chosen value into the next round. `run(jobs)` trains a list of jobs in parallel.
    Writes rounds.json after every round (the chosen values so far and every run's validation F1)."""
    cur = {r["key"]: r["ref"] for r in batch["rounds"]}
    chosen, ref, log_rows = {}, None, []
    for rnd in batch["rounds"]:
        jobs = round_jobs(batch, rnd, cur, first=ref is None)
        log(f"round {rnd['name']}: {rnd['key']} in {[j['value'] for j in jobs]} with {chosen or 'the references'}")
        run(jobs)
        if ref is None:
            ref, jobs = jobs[0], jobs[1:]
            if val_f1(ref) is None:
                log(f"round {rnd['name']}: reference run failed, stopping the search")
                break
        else:                                       # the previous winner, seen as this round's reference value
            ref = {**ref, "value": rnd["ref"]}
        win, rows = pick(ref, jobs)
        chosen[rnd["key"]] = cur[rnd["key"]] = win["value"]
        ref = win
        log_rows.append({"round": rnd["name"], "key": rnd["key"], "winner": win["value"], "runs": rows})
        (WORK / "rounds.json").write_text(json.dumps({"chosen": chosen, "winner_run": win["run_root"],
                                                     "rounds": log_rows}, indent=2) + "\n", encoding="utf-8")
        scores = ", ".join(f"{r['value']}: {r['val_macro_f1']}" for r in rows)
        log(f"round {rnd['name']}: {rnd['key']} = {win['value']} (val macro-F1 {scores})")
    return log_rows


def main() -> int:
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    batch = unpack_code()
    link_data(batch["datasets"])
    link_inputs(batch.get("links", {}))
    install_missing()
    n = gpus()
    if n == 0:
        log("no GPU in this session: check the kernel's accelerator (GPU T4 x2) and the account's phone verification")
        return 2
    workers = slots(n, batch.get("per_gpu", 1))
    results: list = []
    done: list[dict] = []

    def run(todo: list[dict]) -> None:
        """Train `todo` on every worker at once, longest first; return when all have finished."""
        log(f"{len(todo)} jobs on {n} GPU(s), {len(workers)} worker(s): " + ", ".join(j["name"] for j in todo))
        jobs: queue.Queue = queue.Queue()
        for j in sorted(todo, key=lambda j: -j["cost"]):
            jobs.put(j)
        threads = [threading.Thread(target=worker, args=(g, lab, jobs, results, batch.get("config")))
                   for g, lab in workers[:len(todo)]]      # 2 jobs on 2 GPUs: one each, never both on GPU0
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        done.extend(todo)

    if batch.get("rounds"):
        run_rounds(batch, run)
    else:
        run(make_jobs(batch))
    todo = done

    if batch.get("bench") is not None:
        log("bench: after the jobs, timing one training step on GPU0 (eager vs compiled, one vs two jobs per GPU)")
        with open(WORK / "logs" / "bench.log", "w", encoding="utf-8") as f:
            extra = batch["bench"] if isinstance(batch["bench"], list) else []
            rc = subprocess.run([sys.executable, "scripts/train/bench_step.py", "--out", str(WORK / "bench.json"),
                                 *map(str, extra)], cwd=SRC, env={**ENV, "CUDA_VISIBLE_DEVICES": "0"}, stdout=f,
                                stderr=subprocess.STDOUT).returncode
        summary = (WORK / "bench.json").read_text(encoding="utf-8") if (WORK / "bench.json").exists() else ""
        log(f"bench rc {rc}: {summary.strip()[:1500]}")
    for root in sorted({j["run_root"] for j in todo}):      # one table per run root over every finished run
        code = (f"from spiky.baselines.results import write_results; print(*write_results({root!r}, "
                f"reference={batch.get('reference')!r})[:2])")
        r = subprocess.run([sys.executable, "-c", code], cwd=SRC, env=ENV, capture_output=True, text=True)
        log(f"tables {root}: {r.stdout.strip() or r.stderr.strip()[-300:]}")
    shutil.rmtree(SRC / "data" / "processed")          # the links only: inputs stay read-only, output stays small
    for name in batch.get("links", {}):
        link = SRC / name
        if link.is_symlink():
            link.unlink()
        elif link.exists():
            shutil.rmtree(link)
    with tarfile.open(WORK / "runs.tar.gz", "w:gz") as t:
        t.add(SRC / "runs", arcname="runs")
    bad = [r for r in results if r.get("rc", 1) != 0]
    log(f"finished: {len(results) - len(bad)} of {len(results)} jobs ok; runs packed in runs.tar.gz")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
