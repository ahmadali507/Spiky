"""Parallel, memory-bounded, resumable PCAP -> contract-shard build (plan Phase 1, Section 2.2 to 2.5).

Two stages, so the build can run while captures are still arriving and never holds a whole dataset of
flows in memory:

1. extract (one process per capture, in parallel):
       packets -> FlowBuilder -> labeler -> flow_arrays -> hash
   writes data/interim/<dataset>/<capture>/:
       occ.npz     one row per labelled flow: hash, xhash (same without the label), start_ts, flow_len, label
       flows.npz   the tensors of *unique* flows only (first occurrence of each hash), with at most
                   `reservoir_per_class` per class kept by uniform reservoir sampling over the capture
       audit.json  counts per class and reason, dropped flows, top endpoint pairs, a random sample per class
       done.json   written last; a capture whose done.json matches the current build fingerprint is skipped,
                   so re-running only processes new or changed captures (and a crash loses one capture)
2. assemble (one process, after extract):
       time-blocked split per (capture, class) over distinct sequences -> de-dup (splits.dedup_mask)
       -> drop classes too small to measure -> per-class caps, sampled in proportion to each capture's
       share -> per-flow weights -> normalise on train -> <split>.npz + meta.json -> validate -> audit

Identical flows share a hash, hence identical tensors, so a later duplicate reuses the stored tensors of
the first occurrence. Each written flow carries `weight` = natural (post-de-dup, pre-cap) flows of its
(capture, class, split) / flows written for it, so weighted metrics on a capped split estimate the
natural-proportion metrics the plan asks for (ADR 0007).
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from spiky.data.contract import BYTES_PER_PACKET, L_MAX, N_HEADER
from spiky.data.flows import FlowBuilder, flow_arrays
from spiky.data.labels.base import CaptureInfo
from spiky.data.normalize import apply_normalizer, fit_normalizer
from spiky.data.pcap import capture_integrity, capture_time_range, iter_packets
from spiky.data.shards import SPLITS, build_meta, validate_dataset, write_meta, write_split
from spiky.data.splits import (
    SPLIT_NAMES,
    TRAIN,
    dedup_mask,
    flow_hash,
    time_blocked_split,
    unique_time_blocked_split,
)
from spiky.data.taxonomy import fine_to_shared_map, shared_index

BUILD_VERSION = 3   # 2: occ.npz carries xhash; 3: own-capture reservoir RNG, cache key covers reader/hash/contract
_TOP_PAIRS = 15
_PAIR_COUNTER_LIMIT = 200_000


@dataclass
class BuildSpec:
    name: str
    raw_dir: str
    out_dir: str
    interim_dir: str
    labeler: dict = field(default_factory=dict)
    idle_s: float = 120.0
    close_at_l_max: bool = False
    fractions: tuple[float, float, float] = (0.7, 0.15, 0.15)
    split_by: str = "unique"
    min_flows_per_split: int = 5   # a class with fewer distinct flows in any split is left out (ADR 0007)
    cap_per_class: int = 50_000
    eval_cap_per_class: int | None = None
    reservoir_per_class: int = 100_000
    audit_sample: int = 50
    audit_path: str | None = None
    max_captures: int | None = None
    on_truncated: str = "prefix"   # prefix: use the complete records before the cut | skip: leave the capture out
    workers: int = 6
    seed: int = 0

    @classmethod
    def from_config(cls, cfg) -> BuildSpec:
        d = cfg.data
        g = d.get
        return cls(name=d.name, raw_dir=str(d.raw_dir), out_dir=str(d.out_dir),
                   interim_dir=str(g("interim_dir", f"data/interim/{d.name}")),
                   labeler=dict(g("labeler", {}) or {}), idle_s=float(g("idle_s", 120.0)),
                   close_at_l_max=bool(g("close_at_l_max", False)), split_by=str(g("split_by", "unique")),
                   min_flows_per_split=int(g("min_flows_per_split", 5)),
                   fractions=tuple(float(x) for x in g("fractions", (0.7, 0.15, 0.15))),
                   cap_per_class=int(g("cap_per_class", 50_000)),
                   eval_cap_per_class=None if g("eval_cap_per_class") is None else int(g("eval_cap_per_class")),
                   reservoir_per_class=int(g("reservoir_per_class", 100_000)),
                   audit_sample=int(g("audit_sample", 50)), audit_path=g("audit_path"),
                   max_captures=g("max_captures"), workers=int(g("workers", 6)),
                   on_truncated=str(g("on_truncated", "prefix")), seed=int(cfg.get("seed", 0) or 0))


# --------------------------------------------------------------------------------------------- helpers
def make_labeler(spec: BuildSpec):
    from spiky.data.labels.registry import build

    kwargs = dict(spec.labeler)
    if kwargs.get("processed_csv"):   # CSV-joined labels: the sorted Parquet index lives in the interim cache
        kwargs["index_dir"] = str(Path(spec.interim_dir) / "_csv_index")
    return build(spec.name, spec.raw_dir, **kwargs)


def capture_dir(spec: BuildSpec, cap: CaptureInfo) -> Path:
    try:
        rel = cap.path.resolve().relative_to(Path(spec.raw_dir).resolve())
    except ValueError:
        rel = Path(cap.path.name)
    tag = hashlib.sha256(rel.as_posix().encode()).hexdigest()[:6]   # two paths never share a folder
    return Path(spec.interim_dir) / f"{re.sub(r'[^A-Za-z0-9._-]+', '_', rel.with_suffix('').as_posix())}_{tag}"


def fingerprint(spec: BuildSpec, cap: CaptureInfo) -> str:
    """Changes whenever anything that affects one capture's extraction changes (including labeler code)."""
    import spiky.data.contract as dc
    import spiky.data.flows.builder as fb
    import spiky.data.flows.features as ff
    import spiky.data.pcap.reader as pr
    import spiky.data.splits as sp
    from spiky.data.labels import registry

    lab_mod = Path(registry.__file__).with_name(f"{spec.name}.py")
    h = hashlib.sha256()
    # everything that decides what one capture's extraction holds: parsing, flows, features, the hash, labels
    for p in (Path(pr.__file__), Path(fb.__file__), Path(ff.__file__), Path(sp.__file__), Path(dc.__file__), lab_mod):
        h.update(p.read_bytes() if p.exists() else b"")
    st = cap.path.stat()
    if spec.labeler.get("processed_csv"):  # labels change when the CSVs appear or change on disk
        from spiky.data.labels.ton_iot import csv_files

        h.update(json.dumps([(p.name, p.stat().st_size, int(p.stat().st_mtime))
                             for p in csv_files(spec.labeler["processed_csv"])]).encode())
    h.update(json.dumps([BUILD_VERSION, spec.seed, spec.name, spec.labeler, spec.idle_s, spec.close_at_l_max,
                         spec.reservoir_per_class, spec.audit_sample, str(cap.path.name), st.st_size,
                         int(st.st_mtime), cap.capture_label, sorted(cap.extra.items())],
                        sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


class _Reservoir:
    """Uniform sample of at most `cap` unique flows of one class, kept as preallocated arrays."""

    def __init__(self, cap: int, rng: random.Random):
        self.cap, self.rng, self.n_seen = cap, rng, 0
        self.n = 0
        self.size = 0
        self.header = np.zeros((0, L_MAX, N_HEADER), np.float32)
        self.raw = np.zeros((0, L_MAX, BYTES_PER_PACKET), np.uint8)
        self.length = np.zeros(0, np.int16)
        self.hash = np.zeros(0, np.uint64)

    def _grow(self) -> None:
        new = min(self.cap, max(1024, 2 * self.size))
        for k, shape in (("header", (L_MAX, N_HEADER)), ("raw", (L_MAX, BYTES_PER_PACKET)), ("length", ()),
                         ("hash", ())):
            old = getattr(self, k)
            arr = np.zeros((new, *shape), dtype=old.dtype)
            arr[: self.n] = old[: self.n]
            setattr(self, k, arr)
        self.size = new

    def offer(self, h: int, header: np.ndarray, raw: np.ndarray, length: int) -> None:
        self.n_seen += 1
        if self.n < self.cap:
            if self.n == self.size:
                self._grow()
            slot = self.n
            self.n += 1
        else:
            j = self.rng.randrange(self.n_seen)
            if j >= self.cap:
                return
            slot = j
        L = int(length)
        self.header[slot] = 0
        self.raw[slot] = 0
        self.header[slot, :L] = header[:L]
        self.raw[slot, :L] = raw[:L]
        self.length[slot] = L
        self.hash[slot] = np.uint64(h)


# --------------------------------------------------------------------------------------------- stage 1
def _time_range(path: Path, max_records: int | None) -> tuple[float, float]:
    """(min, max) packet time of a capture, for the CSV rows the labeler indexes. A truncated file
    (`max_records` = its complete records) is read only up to the cut, like the extraction itself:
    `capture_time_range` reads a pcapng to its end and fails on a cut last block."""
    if max_records is None:
        return capture_time_range(path)
    lo = hi = None
    for p in iter_packets(path, max_records=max_records):
        lo = p.ts if lo is None or p.ts < lo else lo
        hi = p.ts if hi is None or p.ts > hi else hi
    return (float(lo or 0.0), float(hi or 0.0))


def extract_capture(spec: BuildSpec, cap: CaptureInfo, force: bool = False) -> dict:
    """Extract one capture into its interim directory; returns its audit summary (cached if up to date)."""
    out = capture_dir(spec, cap)
    fp = fingerprint(spec, cap)
    done = out / "done.json"
    t0 = time.time()
    # Checked on every run, cached or not: a file that ends mid-record (an interrupted download, or a
    # defect in the published file) is either left out or used up to the cut, and always reported.
    complete, n_records, detail = capture_integrity(cap.path)
    partial = None if complete else f"truncated: {n_records:,} complete records, then {detail}"
    if partial and spec.on_truncated == "skip":
        return {"capture": cap.name, "path": str(cap.path), "skipped": partial, "cached": False,
                "seconds": round(time.time() - t0, 1)}
    if not force and done.exists():
        d = json.loads(done.read_text(encoding="utf-8"))
        if d.get("fingerprint") == fp:
            s = json.loads((out / "audit.json").read_text(encoding="utf-8"))
            s["cached"] = True
            s["partial"] = partial
            return s
    labeler, _ = make_labeler(spec)
    fine = list(labeler.fine_classes)
    fine_idx = {c: i for i, c in enumerate(fine)}
    if hasattr(labeler, "prepare"):
        t_range = (_time_range(cap.path, None if complete else n_records)
                   if getattr(labeler, "has_csv", False) else None)
        labeler.prepare(cap, t_range)
    observe = getattr(labeler, "observe", None)

    seed = int(hashlib.sha256(f"{spec.seed}:{cap.path.name}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)                 # audit samples
    res_rng = random.Random(seed ^ 0x5EED)    # reservoirs: their own stream, so audit settings never change the data
    reservoirs: dict[int, _Reservoir] = {}
    seen_hashes: set[int] = set()
    occ_hash, occ_xhash, occ_ts, occ_flen, occ_label = [], [], [], [], []
    per_class, reasons, pairs = Counter(), Counter(), {}
    samples: dict[str, list] = {}
    n_flows = n_dropped = 0

    def consume(flow) -> None:
        nonlocal n_flows, n_dropped
        n_flows += 1
        name, reason = labeler.label(flow, cap)
        reasons[reason] += 1
        key = name or "(dropped)"
        pc = pairs.setdefault(key, Counter())
        pc[f"{flow.endpoints[0]} <-> {flow.endpoints[1]}"] += 1
        if len(pc) > _PAIR_COUNTER_LIMIT:
            pairs[key] = Counter(dict(pc.most_common(_PAIR_COUNTER_LIMIT // 4)))
        rec = {"endpoints": list(flow.endpoints), "proto": flow.key[0], "length": flow.length,
               "flow_len": flow.flow_len, "start_ts": round(flow.start_ts, 3), "reason": reason}
        lst = samples.setdefault(key, [])
        cnt = per_class[key] + 1
        if len(lst) < spec.audit_sample:
            lst.append(rec)
        else:
            j = rng.randrange(cnt)
            if j < spec.audit_sample:
                lst[j] = rec
        per_class[key] = cnt
        if name is None:
            n_dropped += 1
            return
        li = fine_idx[name]
        a = flow_arrays(flow)
        h = flow_hash(a["header"], a["raw_bytes"], a["length"], li)
        occ_hash.append(h)
        occ_xhash.append(flow_hash(a["header"], a["raw_bytes"], a["length"], -1))   # content only
        occ_ts.append(flow.start_ts)
        occ_flen.append(flow.flow_len)
        occ_label.append(li)
        if h not in seen_hashes:
            seen_hashes.add(h)
            res = reservoirs.get(li)
            if res is None:
                res = reservoirs[li] = _Reservoir(spec.reservoir_per_class, res_rng)
            res.offer(h, a["header"], a["raw_bytes"], a["length"])

    fb = FlowBuilder(cap.name, l_max=L_MAX, idle_s=spec.idle_s, close_at_l_max=spec.close_at_l_max)
    n_pk = 0
    for pkt in iter_packets(cap.path, max_records=None if complete else n_records):
        n_pk += 1
        if observe is not None:
            observe(pkt)
        for flow in fb.add(pkt):
            consume(flow)
    for flow in fb.flush():
        consume(flow)

    out.mkdir(parents=True, exist_ok=True)
    if done.exists():
        done.unlink()
    np.savez(out / "occ.npz", hash=np.array(occ_hash, np.uint64), xhash=np.array(occ_xhash, np.uint64),
             start_ts=np.array(occ_ts, np.float64),
             flow_len=np.array(occ_flen, np.int32), label=np.array(occ_label, np.int16))
    parts = [(li, r) for li, r in sorted(reservoirs.items())]
    np.savez_compressed(
        out / "flows.npz",
        header=np.concatenate([r.header[: r.n] for _, r in parts]) if parts else np.zeros((0, L_MAX, N_HEADER),
                                                                                           np.float32),
        raw_bytes=np.concatenate([r.raw[: r.n] for _, r in parts]) if parts else np.zeros(
            (0, L_MAX, BYTES_PER_PACKET), np.uint8),
        length=np.concatenate([r.length[: r.n] for _, r in parts]) if parts else np.zeros(0, np.int16),
        hash=np.concatenate([r.hash[: r.n] for _, r in parts]) if parts else np.zeros(0, np.uint64),
        label=np.concatenate([np.full(r.n, li, np.int16) for li, r in parts]) if parts else np.zeros(0, np.int16))
    summary = {
        "capture": cap.name, "path": str(cap.path), "interim": str(out), "capture_label": cap.capture_label,
        "extra": {k: v for k, v in cap.extra.items() if isinstance(v, (str, int, float, bool, type(None)))},
        "fingerprint": fp, "packets": n_pk, "flows": n_flows, "dropped": n_dropped, "kept": n_flows - n_dropped,
        "per_class": dict(per_class), "unique_per_class": {fine[li]: r.n_seen for li, r in reservoirs.items()},
        "stored_per_class": {fine[li]: r.n for li, r in reservoirs.items()},
        "reasons": dict(reasons),
        "top_pairs": {k: v.most_common(_TOP_PAIRS) for k, v in pairs.items()},
        "samples": samples, "seconds": round(time.time() - t0, 1), "fine_classes": fine, "partial": partial,
    }
    (out / "audit.json").write_text(json.dumps(summary), encoding="utf-8")
    done.write_text(json.dumps({"fingerprint": fp, "finished": time.strftime("%Y-%m-%d %H:%M:%S")}),
                    encoding="utf-8")
    summary["cached"] = False
    return summary


def _extract_job(args) -> dict:
    spec_dict, cap, force = args
    return extract_capture(BuildSpec(**spec_dict), cap, force)


def extract_all(spec: BuildSpec, force: bool = False, log=print) -> list[dict]:
    labeler, caps = make_labeler(spec)
    if getattr(labeler, "has_csv", False) and hasattr(labeler, "build_index"):
        labeler.build_index(log=log)   # once, here, so the workers only read it
    if spec.max_captures:
        caps = caps[: int(spec.max_captures)]
    order = sorted(range(len(caps)), key=lambda i: -caps[i].path.stat().st_size)  # biggest first
    results: dict[int, dict] = {}
    t0 = time.time()
    jobs = [(asdict(spec), caps[i], force) for i in order]
    failed: dict[str, str] = {}

    def done(i: int, get) -> None:
        # One capture's error is logged with its name at once and the others go on; the build stops after
        # the pool, listing every failure (a re-run redoes only those, the rest are cached).
        try:
            results[i] = get()
        except Exception as e:  # noqa: BLE001 - reported, then raised below
            failed[caps[i].name] = f"{type(e).__name__}: {e}"
            log(f"[extract] FAILED {caps[i].name}: {failed[caps[i].name]}")
            return
        _log_capture(log, results[i], len(results) + len(failed), len(caps), t0)

    if spec.workers <= 1:
        for i, job in zip(order, jobs, strict=True):
            done(i, lambda job=job: _extract_job(job))
    else:
        with ProcessPoolExecutor(max_workers=spec.workers) as ex:
            futs = {ex.submit(_extract_job, job): i for i, job in zip(order, jobs, strict=True)}
            for fut in as_completed(futs):
                done(futs[fut], fut.result)
    if failed:
        raise RuntimeError(f"{len(failed)} capture(s) failed to extract: {failed}")
    return [results[i] for i in range(len(caps))]


def _log_capture(log, s: dict, k: int, n: int, t0: float) -> None:
    if s.get("skipped"):
        log(f"[extract] {k}/{n} {s['capture']}: SKIPPED, {s['skipped']} -> replace the file and re-run")
        return
    tag = "cached" if s.get("cached") else f"{s['seconds']:.0f}s"
    if s.get("partial"):
        tag += f"; PARTIAL FILE, {s['partial']}"
    log(f"[extract] {k}/{n} {s['capture']}: {s['packets']:,} packets, {s['flows']:,} flows, "
        f"{s['kept']:,} labelled ({tag}; {time.time() - t0:.0f}s total)")


# --------------------------------------------------------------------------------------------- stage 2
def _proportional_quota(natural: np.ndarray, available: np.ndarray, cap: int | None) -> np.ndarray:
    """Flows to take per capture: all if they fit under `cap`; else `cap` shared out in proportion to each
    capture's natural count (largest remainder), never more than a capture has stored, what a capture cannot
    fill going to the others; then every capture that has flows but got none takes one slot from the largest
    share, so no capture's flows drop out of the weights. Proportional sampling keeps the per-flow weights
    nearly equal within a class."""
    natural = np.asarray(natural, np.int64)
    available = np.asarray(available, np.int64)
    if cap is None or available.sum() <= cap:
        return available.copy()
    quota = np.zeros_like(available)
    while True:
        remaining = int(cap - quota.sum())
        active = (available - quota) > 0
        if remaining <= 0 or not active.any():
            break
        w = np.where(active, natural, 0).astype(np.float64)
        if w.sum() <= 0:
            w = np.where(active, available - quota, 0).astype(np.float64)
        share = remaining * w / w.sum()
        q = np.floor(share).astype(np.int64)
        left = remaining - int(q.sum())
        if left > 0:
            frac = np.where(active, share - q, -1.0)
            q[np.argsort(-frac, kind="stable")[:left]] += 1
        q = np.minimum(q, available - quota)
        if q.sum() == 0:
            break
        quota += q
    for k in np.flatnonzero((natural > 0) & (available > 0) & (quota == 0)):   # smallest captures: one flow each
        donor = int(np.argmax(quota))
        if quota[donor] <= 1:
            break                                               # more captures than slots
        quota[donor] -= 1
        quota[k] = 1
    return quota


def _ambiguity(o: dict, keep: np.ndarray, lab: np.ndarray, split: np.ndarray, fine_all: list[str],
               n_cls: int) -> dict:
    """Identical inputs that carry different labels anywhere in the dataset (label noise / Bayes error).
    Per split and (kept) class: written-eligible flows whose content also occurs under another label, and the
    most common label sets among such contents."""
    _, first = np.unique(o["hash"], return_index=True)          # one row per distinct (content, label)
    xh, lb = o["xhash"][first], o["label"][first]
    order = np.argsort(xh, kind="stable")
    xh, lb = xh[order], lb[order]
    ux, start, cnt = np.unique(xh, return_index=True, return_counts=True)
    amb_x = ux[cnt > 1]
    per_split = {}
    for si, name in enumerate(SPLIT_NAMES):
        rows = np.flatnonzero(keep & (split == si))
        hit = np.isin(o["xhash"][rows], amb_x)
        per_split[name] = np.bincount(lab[rows][hit], minlength=n_cls).tolist()
    sets: Counter = Counter()
    for st, c in zip(start[cnt > 1], cnt[cnt > 1], strict=True):
        sets[" | ".join(sorted(fine_all[int(x)] for x in lb[st:st + c]))] += 1
    return {"flows_per_split_and_class": per_split, "distinct_ambiguous_inputs": int(len(amb_x)),
            "distinct_inputs": int(len(ux)), "top_label_sets": dict(sets.most_common(20))}


def assemble(spec: BuildSpec, summaries: list[dict], log=print) -> dict:
    skipped = [s for s in summaries if s.get("skipped")]
    summaries = [s for s in summaries if not s.get("skipped")]
    for s in skipped:
        log(f"[assemble] WARNING: {s['capture']} left out ({s['skipped']})")
    fine_all = summaries[0]["fine_classes"] if summaries else list(make_labeler(spec)[0].fine_classes)
    n_all = len(fine_all)
    n_caps = len(summaries)
    occ = {k: [] for k in ("hash", "xhash", "start_ts", "flow_len", "label", "cap")}
    have_xhash = True
    stored_hash: list[np.ndarray] = []
    for ci, s in enumerate(summaries):
        d = Path(s["interim"])
        with np.load(d / "occ.npz") as z:
            for k in ("hash", "start_ts", "flow_len", "label"):
                occ[k].append(z[k])
            if "xhash" in z.files:
                occ["xhash"].append(z["xhash"])
            else:
                have_xhash = False
            occ["cap"].append(np.full(len(z["hash"]), ci, np.int32))
        with np.load(d / "flows.npz") as z:
            hs = z["hash"]
        stored_hash.append(hs)
    o = {k: np.concatenate(v) if v else np.zeros(0) for k, v in occ.items() if k != "xhash" or have_xhash}
    n = len(o["hash"])
    if n == 0:
        raise SystemExit("no flows were labelled; check the labeler and the raw directory")

    # 1. split, then de-dup: a sequence lives once, in the earliest split it occurs in. The time-blocked cut
    #    runs per recording (consecutive chunk files of one recording form one group: TON_IoT's numbered pcaps),
    #    so the end of chunk k (test) never sits next to the start of chunk k+1 (train).
    rec_names = [s.get("extra", {}).get("recording") or s["capture"] for s in summaries]
    rec_index = {r: i for i, r in enumerate(dict.fromkeys(rec_names))}
    rec_of_cap = np.array([rec_index[r] for r in rec_names], np.int64)
    if spec.split_by == "unique":
        group = rec_of_cap[o["cap"]] * n_all + o["label"].astype(np.int64)
        split = unique_time_blocked_split(o["hash"], o["start_ts"], group, spec.fractions)
    else:
        split = time_blocked_split(o["start_ts"], rec_of_cap[o["cap"]], spec.fractions, by=spec.split_by)
    keep, occ_count = dedup_mask(o["hash"], split, return_counts=True)

    # 2. classes too small to train on and measure are left out, and the rest re-indexed
    per_split_all = {name: np.bincount(o["label"][keep & (split == si)], minlength=n_all)
                     for si, name in enumerate(SPLIT_NAMES)}
    excluded = {fine_all[c]: {name: int(per_split_all[name][c]) for name in SPLIT_NAMES} for c in range(n_all)
                if min(int(per_split_all[name][c]) for name in SPLIT_NAMES) < spec.min_flows_per_split}
    kept_cls = [c for c in range(n_all) if fine_all[c] not in excluded]
    fine = [fine_all[c] for c in kept_cls]
    n_cls = len(fine)
    remap = np.full(n_all, -1, np.int64)
    remap[kept_cls] = np.arange(n_cls)
    lab = remap[o["label"]]
    for name, cnt in excluded.items():
        log(f"[assemble] class {name!r} left out: distinct flows per split {cnt} "
            f"(< {spec.min_flows_per_split} in some split)")
    keep &= lab >= 0
    ambiguity = _ambiguity(o, keep, lab, split, fine_all, n_cls) if have_xhash else None
    natural = {name: np.bincount(lab[keep & (split == si)], minlength=n_cls).tolist()
               for si, name in enumerate(SPLIT_NAMES)}
    natural_occ = {name: np.bincount(lab[keep & (split == si)], weights=occ_count[keep & (split == si)],
                                     minlength=n_cls).astype(np.int64).tolist() for si, name in enumerate(SPLIT_NAMES)}

    # 3. tensors for a kept row come from its own capture's reservoir only: the reservoir is a uniform sample of
    #    that capture's distinct flows of the class, so inclusion is uniform within (capture, class) and the
    #    weights below are exact (a copy from another capture would favour sequences seen in many captures)
    src_row = np.full(n, -1, np.int64)
    for ci in range(n_caps):
        rows = np.flatnonzero(keep & (o["cap"] == ci))
        sh = stored_hash[ci]
        if not len(rows) or not len(sh):
            continue
        order = np.argsort(sh, kind="stable")
        pos = np.minimum(np.searchsorted(sh[order], o["hash"][rows]), len(sh) - 1)
        hit = sh[order][pos] == o["hash"][rows]
        src_row[rows[hit]] = order[pos[hit]]
    available = src_row >= 0

    # 4. per class and split: cap, sampled in proportion to each capture's natural share; weight each flow:
    #    weight          = occurrences it stands for x distinct flows of its (capture, class, split) / written
    #                      (natural proportions with repeats, as the plan asks for val/test)
    #    weight_distinct = distinct flows of its (capture, class, split) / written (each distinct sequence once)
    K = np.flatnonzero(keep)
    k_cap, k_split, k_lab, k_av = o["cap"][K], split[K], lab[K], available[K]
    rng = np.random.default_rng(spec.seed)
    selected: dict[str, np.ndarray] = {}
    weights: dict[str, np.ndarray] = {}
    weights_distinct: dict[str, np.ndarray] = {}
    lost = {why: {name: [0] * n_cls for name in SPLIT_NAMES} for why in ("no_stored_copy", "cap")}
    for si, name in enumerate(SPLIT_NAMES):
        cap_n = spec.cap_per_class if si == TRAIN else spec.eval_cap_per_class
        idx_parts, w_parts, wd_parts = [], [], []
        for c in range(n_cls):
            in_cls = (k_split == si) & (k_lab == c)
            nat_k = np.bincount(k_cap[in_cls], minlength=n_caps)
            av_rows = K[in_cls & k_av]
            av_caps = o["cap"][av_rows]
            av_k = np.bincount(av_caps, minlength=n_caps)
            quota = _proportional_quota(nat_k, av_k, cap_n)
            lost["no_stored_copy"][name][c] = int(nat_k[(av_k == 0) & (nat_k > 0)].sum())
            lost["cap"][name][c] = int(nat_k[(quota == 0) & (av_k > 0)].sum())
            for k in np.flatnonzero(quota):
                rows = av_rows[av_caps == k]
                if quota[k] < len(rows):
                    rows = np.sort(rng.choice(rows, size=int(quota[k]), replace=False))
                scale = nat_k[k] / len(rows)
                idx_parts.append(rows)
                wd_parts.append(np.full(len(rows), scale, np.float64))
                w_parts.append(occ_count[rows] * scale)
        selected[name] = np.concatenate(idx_parts) if idx_parts else np.zeros(0, np.int64)
        weights[name] = np.concatenate(w_parts) if w_parts else np.zeros(0, np.float64)
        weights_distinct[name] = np.concatenate(wd_parts) if wd_parts else np.zeros(0, np.float64)
    counts = {name: np.bincount(lab[selected[name]], minlength=n_cls).tolist() for name in SPLIT_NAMES}
    log(f"[assemble] {n:,} labelled flows -> {int(keep.sum()):,} distinct after de-dup -> "
        + ", ".join(f"{k} {len(v):,}" for k, v in selected.items()))
    for why, per in lost.items():
        for name in SPLIT_NAMES:
            if sum(per[name]):
                log(f"[assemble] WARNING {name}: {sum(per[name]):,} distinct flows not represented ({why})")

    def gather(name: str) -> dict[str, np.ndarray]:
        idx = selected[name]
        m = len(idx)
        header = np.zeros((m, L_MAX, N_HEADER), np.float32)
        raw = np.zeros((m, L_MAX, BYTES_PER_PACKET), np.uint8)
        length = np.zeros(m, np.int64)
        for ci in np.unique(o["cap"][idx]):
            here = np.flatnonzero(o["cap"][idx] == ci)
            rows = src_row[idx[here]]
            with np.load(Path(summaries[ci]["interim"]) / "flows.npz") as z:
                h, r, ln = z["header"], z["raw_bytes"], z["length"]
            header[here], raw[here], length[here] = h[rows], r[rows], ln[rows]
        label = lab[idx]
        return {"header": header, "raw_bytes": raw, "length": length,
                "flow_len": np.maximum(o["flow_len"][idx], length).astype(np.int64), "label": label,
                "shared_label": np.array([shared_index(spec.name, fine[c]) for c in label], np.int64),
                "weight": weights[name], "weight_distinct": weights_distinct[name], "capture_id": o["cap"][idx]}

    out_dir = Path(spec.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    train = gather("train")
    stats = fit_normalizer(train["header"], train["length"])
    for name in SPLITS:
        arr = train if name == "train" else gather(name)
        arr["header"] = apply_normalizer(arr["header"], stats)
        write_split(out_dir / f"{name}.npz", arr)
        log(f"[assemble] wrote {name}.npz: {len(arr['label']):,} flows")
        del arr
    split_desc = {"unique": "distinct sequences of each (recording, class) in order of first appearance",
                  "flows": "flows of each recording in time order", "span": "each recording's time span"}
    meta = build_meta(
        spec.name, fine, fine_to_shared_map(spec.name, fine), stats, counts,
        captures=[s["capture"] for s in summaries],
        skipped_captures={s["capture"]: s["skipped"] for s in skipped},
        partial_captures={s["capture"]: s["partial"] for s in summaries if s.get("partial")},
        split=f"time-blocked {'/'.join(str(round(100 * f)) for f in spec.fractions)} over "
              f"{split_desc[spec.split_by]}; each sequence kept once, in the earliest split it occurs in",
        split_by=spec.split_by,
        excluded_classes=excluded, min_flows_per_split=spec.min_flows_per_split, fine_classes_labeler=fine_all,
        cap_per_class=spec.cap_per_class, eval_cap_per_class=spec.eval_cap_per_class,
        recordings=list(rec_index),
        sampling="per class and split: one flow per capture, then the cap shared out in proportion to each "
                 "capture's natural count; tensors from the flow's own capture's reservoir",
        weight="occurrences the flow stands for (its sequence's repeats in its split) x distinct flows of its "
               "(capture, class, split) / flows written: weighted metrics estimate natural-proportion metrics",
        weight_distinct="distinct flows of the (capture, class, split) / flows written (each sequence once)",
        reservoir_per_class=spec.reservoir_per_class, natural_counts_after_dedup=natural,
        natural_occurrence_counts=natural_occ, unrepresented_natural_flows=lost, ambiguity=ambiguity,
        n_flows_seen=int(sum(s["flows"] for s in summaries)), n_flows_labelled=int(n),
        n_flows_after_dedup=int(keep.sum()), label_reasons=_merge_counters(s["reasons"] for s in summaries),
        labeler=spec.labeler, build_version=BUILD_VERSION, git_commit=git_commit(),
        built=time.strftime("%Y-%m-%d %H:%M:%S"))
    write_meta(out_dir, meta)
    report = validate_dataset(out_dir)
    problems = {k: v for k, v in report.items() if v}
    if problems:
        raise SystemExit(f"contract validation failed: {problems}")
    return meta


def _merge_counters(dicts) -> dict:
    c: Counter = Counter()
    for d in dicts:
        c.update(d)
    return dict(c.most_common())


def build(spec: BuildSpec, stage: str = "all", force: bool = False, log=print) -> dict | list[dict]:
    """stage: extract | assemble | all. `assemble` re-reads every capture's cached extraction."""
    from spiky.data.labels.audit import audit_report_from_summaries, write_audit

    summaries = extract_all(spec, force=force, log=log)
    if stage == "extract":
        return summaries
    meta = assemble(spec, summaries, log=log)
    summaries = [s for s in summaries if not s.get("skipped")]
    audit_path = Path(spec.audit_path or f"docs/reports/{spec.name}_label_audit.md")
    write_audit(audit_path, audit_report_from_summaries(summaries, spec.name, meta))
    log(f"[build] wrote {spec.out_dir} (validated) and {audit_path}")
    return meta
