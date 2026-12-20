"""Pass 1 over the raw captures: every labelled flow, its content hash and its train/val/test split.

The repository defines the test split per *flow sequence*, not per file or time span (ADR 0007): inside
each (capture, class) group the distinct sequences are ranked by first appearance and the last 15 % are
test; a sequence that also occurs in an earlier split is dropped from the later one. To replay traffic and
still report leakage-free numbers, the simulation has to know the split of every flow it replays. This
module recomputes it with the repository's own functions:

    packets -> FlowBuilder -> EdgeIIoTLabeler -> flow_arrays -> flow_hash          (per capture, cached)
    unique_time_blocked_split + the global de-duplication rule of dedup_mask       (over all captures)

`verify_against_meta` compares the resulting per-class test counts with the shard's meta.json
(`natural_occurrence_counts`), so a drift between this index and the training build is caught.

    python -m simulation.scenarios.index            # index every capture (minutes; cached per capture)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from simulation.paths import DATA_ROOT, INDEX_CACHE, find_pcaps
from spiky.data.contract import L_MAX
from spiky.data.flows.builder import IDLE_TIMEOUT_S, ClosedFlow, FlowBuilder
from spiky.data.flows.features import flow_arrays
from spiky.data.labels.base import CaptureInfo
from spiky.data.labels.edge_iiotset import ATTACK_PAIR, FINE_CLASSES, EdgeIIoTLabeler, class_of_capture
from spiky.data.pcap.reader import capture_integrity, iter_packets
from spiky.data.splits import TEST, TRAIN, VAL, flow_hash, unique_time_blocked_split

INDEX_VERSION = 1
FRACTIONS = (0.7, 0.15, 0.15)          # the training build's split (stage2_config.yaml: data.fractions)
SKIP_CLASSES = {"MITM"}                # left out of the trained model (2 flows in the whole dataset)


def key_fingerprint(key: tuple) -> int:
    """64-bit fingerprint of a flow key; with the start time it identifies a flow across the two passes."""
    return int.from_bytes(hashlib.blake2b(repr(key).encode(), digest_size=8).digest(), "little")


def capture_info(path: Path) -> CaptureInfo:
    cls = class_of_capture(path)
    return CaptureInfo(path=path, dataset="edge_iiotset", capture_label=cls,
                       attacker_hosts=frozenset() if cls == "Normal" else ATTACK_PAIR)


def labelled_flows(path: Path, start_ts: float | None = None):
    """Yield (ClosedFlow, labeler class index) for every labelled flow of a capture, in closing order.

    `start_ts`: skip packets before this capture time (pass 2 reads only a window; flows that were
    already open at that point come out with a wrong start and are filtered by the caller)."""
    cap = capture_info(path)
    labeler = EdgeIIoTLabeler()
    fine_idx = {c: i for i, c in enumerate(FINE_CLASSES)}
    complete, n_records, _ = capture_integrity(path)
    fb = FlowBuilder(cap.name, l_max=L_MAX, idle_s=IDLE_TIMEOUT_S, close_at_l_max=False)

    def out(flows: list[ClosedFlow]):
        for flow in flows:
            name, _reason = labeler.label(flow, cap)
            if name is not None:
                yield flow, fine_idx[name]

    for pkt in iter_packets(path, max_records=None if complete else n_records):
        if start_ts is not None and pkt.ts < start_ts:
            continue
        yield from out(fb.add(pkt))
    yield from out(fb.flush())


def index_capture(path: Path, force: bool = False) -> Path:
    """Write (or reuse) the flow index of one capture; returns the cache file."""
    path = Path(path)
    INDEX_CACHE.mkdir(parents=True, exist_ok=True)
    out = INDEX_CACHE / (path.stem.replace(" ", "_") + ".npz")
    stamp = {"version": INDEX_VERSION, "size": path.stat().st_size, "name": path.name}
    if out.exists() and not force:
        with np.load(out, allow_pickle=False) as z:
            if json.loads(str(z["stamp"])) == stamp:
                return out
    t0 = time.time()
    start, end, fp, hs, lab, flen, length = [], [], [], [], [], [], []
    for flow, li in labelled_flows(path):
        a = flow_arrays(flow)
        start.append(flow.start_ts)
        end.append(flow.end_ts)
        fp.append(key_fingerprint(flow.key))
        hs.append(flow_hash(a["header"], a["raw_bytes"], a["length"], li))
        lab.append(li)
        flen.append(flow.flow_len)
        length.append(flow.length)
    np.savez(out, stamp=json.dumps(stamp), start_ts=np.array(start, np.float64), end_ts=np.array(end, np.float64),
             key_fp=np.array(fp, np.uint64), hash=np.array(hs, np.uint64), label=np.array(lab, np.int16),
             flow_len=np.array(flen, np.int32), length=np.array(length, np.int16),
             seconds=np.float64(time.time() - t0))
    return out


def _job(path_str: str) -> tuple[str, int, float]:
    t0 = time.time()
    out = index_capture(Path(path_str))
    with np.load(out) as z:
        n = len(z["hash"])
    return Path(path_str).name, n, time.time() - t0


def index_all(root: Path | None = None, workers: int = 4, log=print) -> dict[str, Path]:
    """Index every capture (cached); returns {capture name: cache file}."""
    pcaps = {n: p for n, p in find_pcaps(root).items() if class_of_capture(p) not in SKIP_CLASSES}
    todo = sorted(pcaps.values(), key=lambda p: -p.stat().st_size)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_job, str(p)) for p in todo]
        for k, f in enumerate(as_completed(futs), 1):
            name, n, sec = f.result()
            log(f"[index] {k}/{len(todo)} {name}: {n:,} labelled flows ({sec:.0f} s)")
    return {n: INDEX_CACHE / (p.stem.replace(" ", "_") + ".npz") for n, p in pcaps.items()}


class FlowIndex:
    """All captures' flows with their split. Arrays are aligned; `cap` indexes `self.captures`."""

    def __init__(self, files: dict[str, Path]):
        self.captures = sorted(files)
        parts = {k: [] for k in ("start_ts", "end_ts", "key_fp", "hash", "label", "flow_len", "length", "cap")}
        for ci, name in enumerate(self.captures):
            with np.load(files[name], allow_pickle=False) as z:
                for k in parts:
                    if k != "cap":
                        parts[k].append(z[k])
                parts["cap"].append(np.full(len(z["hash"]), ci, np.int32))
        for k, v in parts.items():
            setattr(self, k, np.concatenate(v) if v else np.zeros(0))
        n_all = len(FINE_CLASSES)
        group = self.cap.astype(np.int64) * n_all + self.label.astype(np.int64)
        self.split = unique_time_blocked_split(self.hash, self.start_ts, group, FRACTIONS)
        # dedup_mask's rule: a sequence belongs to the earliest split it occurs in, anywhere in the dataset
        in_train = np.unique(self.hash[self.split == TRAIN])
        in_val = np.unique(self.hash[self.split == VAL])
        self.leaked = ((self.split == VAL) & np.isin(self.hash, in_train)) | \
                      ((self.split == TEST) & (np.isin(self.hash, in_train) | np.isin(self.hash, in_val)))
        self.is_test = (self.split == TEST) & ~self.leaked

    def of_capture(self, name: str) -> np.ndarray:
        return np.flatnonzero(self.cap == self.captures.index(name))

    def test_counts(self) -> dict[str, int]:
        return {FINE_CLASSES[c]: int(((self.label == c) & self.is_test).sum()) for c in range(len(FINE_CLASSES))}

    def verify_against_meta(self, meta_path: Path) -> dict[str, tuple[int, int]]:
        """{class: (this index, meta.json)} for classes whose test-flow counts differ (empty when they agree)."""
        meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
        want = dict(zip(meta["fine_classes"], meta["natural_occurrence_counts"]["test"], strict=True))
        got = self.test_counts()
        return {c: (got.get(c, 0), n) for c, n in want.items() if got.get(c, 0) != n}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default=str(DATA_ROOT))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    files = index_all(Path(a.data_root), a.workers)
    idx = FlowIndex(files)
    print(json.dumps(idx.test_counts(), indent=1))
    metas = sorted(Path(a.data_root).rglob("Edge_IoT_shards/meta.json")) or sorted(Path(a.data_root).rglob("meta.json"))
    for m in metas:
        if json.loads(m.read_text(encoding="utf-8")).get("dataset") == "edge_iiotset":
            diff = idx.verify_against_meta(m)
            print(f"[index] test-flow counts vs {m}: " + ("identical" if not diff else f"DIFFER {diff}"))


if __name__ == "__main__":
    main()
