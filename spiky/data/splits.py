"""Leakage-free splits, de-duplication and per-class caps (plan Section 2.4).

* `unique_time_blocked_split` (the build's default, ADR 0007): inside every (recording, class) group (a
  recording is a capture, or a TON_IoT folder of consecutive pcap chunks), the distinct sequences in order
  of first appearance; the first 70% -> train, next 15% -> val, last 15% -> test, and every occurrence of a
  sequence follows it. Time-blocked, leakage-free, and each class's variety is shared out across the
  splits instead of being decided by how often a flood repeats.
* `time_blocked_split`: inside every capture, first 70% of the *time span* (or of the flows) -> train,
  next 15% -> val, last 15% -> test. Runs of near-identical attack flows stay on one side of the split.
* `dedup_mask`: drop exact duplicate (packet sequence, label) pairs; a sequence stays only in the
  earliest split it occurs in (train, then val, then test) and only once there.
* `cap_per_class`: at most `cap` training flows per fine class (floods have millions); rare
  classes keep everything; val/test keep natural proportions so macro-F1 is honest.
* `random_split`: the sanity comparison the plan asks to report alongside, never the main split.

All functions return index arrays or boolean masks; nothing here touches files.
"""

from __future__ import annotations

import hashlib

import numpy as np

TRAIN, VAL, TEST = 0, 1, 2
SPLIT_NAMES = ("train", "val", "test")


def time_blocked_split(start_ts: np.ndarray, capture_id: np.ndarray,
                       fractions: tuple[float, float, float] = (0.7, 0.15, 0.15), by: str = "span") -> np.ndarray:
    """Per-capture time-block assignment. Returns int8 array of TRAIN / VAL / TEST.

    by="span":  cut at 70% / 85% of each capture's time span (the plan's wording).
    by="flows": cut at 70% / 85% of each capture's flows in start-time order. Still time-blocked (no
                interleaving), but robust to idle gaps: Edge-IIoTset's ransomware capture spans 32 h with 99%
                of its flows in the last 5% of the span, which gave train 1 flow and val 0 (ADR 0006)."""
    assert abs(sum(fractions) - 1.0) < 1e-6, fractions
    assert by in ("span", "flows"), by
    start_ts = np.asarray(start_ts, dtype=np.float64)
    capture_id = np.asarray(capture_id)
    out = np.full(len(start_ts), TRAIN, dtype=np.int8)
    for cap in np.unique(capture_id):
        idx = np.flatnonzero(capture_id == cap)
        if by == "flows":
            order = np.argsort(start_ts[idx], kind="stable")
            frac = np.empty(len(idx))
            frac[order] = np.arange(len(idx)) / len(idx)
        else:
            t0, t1 = start_ts[idx].min(), start_ts[idx].max()
            span = max(t1 - t0, 1e-9)
            frac = (start_ts[idx] - t0) / span
        out[idx[frac >= fractions[0]]] = VAL
        out[idx[frac >= fractions[0] + fractions[1]]] = TEST
    return out


def split_sizes(n: int, fractions: tuple[float, float, float] = (0.7, 0.15, 0.15)) -> tuple[int, int, int]:
    """(train, val, test) sizes for n distinct sequences: rounded fractions, at least one in val and test once
    n >= 3 (so a small class is still measured), everything in train below that."""
    if n < 3:
        return n, 0, 0
    n_val = max(1, int(np.floor(fractions[1] * n + 0.5)))
    n_test = max(1, int(np.floor(fractions[2] * n + 0.5)))
    return n - n_val - n_test, n_val, n_test


def unique_time_blocked_split(hashes: np.ndarray, start_ts: np.ndarray, group: np.ndarray,
                              fractions: tuple[float, float, float] = (0.7, 0.15, 0.15)) -> np.ndarray:
    """Per-occurrence TRAIN / VAL / TEST from a time-blocked cut over each group's *distinct* sequences.

    Inside a group (the build uses one per capture and class), sequences are ranked by first appearance;
    the first `split_sizes(...)[0]` go to train, the next to val, the rest to test, and every occurrence of
    a sequence takes its sequence's split. Train sequences all appear before any val sequence of the same
    group, val before test: the cut is still forward in time. A flood that repeats one sequence a million
    times no longer pushes every later variant into val/test (Edge-IIoTset DDoS_UDP under the flow-count
    cut: 1 distinct train sequence, 23 val, 191 test)."""
    assert abs(sum(fractions) - 1.0) < 1e-6, fractions
    hashes = np.asarray(hashes)
    start_ts = np.asarray(start_ts, dtype=np.float64)
    group = np.asarray(group)
    out = np.full(len(hashes), TRAIN, dtype=np.int8)
    if not len(hashes):
        return out
    order = np.lexsort((start_ts, group))            # by group, then time (stable)
    g_sorted = group[order]
    bounds = np.flatnonzero(np.diff(g_sorted)) + 1
    for lo, hi in zip(np.r_[0, bounds], np.r_[bounds, len(order)], strict=True):
        idx = order[lo:hi]
        uh, first, inv = np.unique(hashes[idx], return_index=True, return_inverse=True)
        rank = np.empty(len(uh), np.int64)
        rank[np.argsort(first, kind="stable")] = np.arange(len(uh))
        n_tr, n_va, _ = split_sizes(len(uh), fractions)
        su = np.where(rank < n_tr, TRAIN, np.where(rank < n_tr + n_va, VAL, TEST)).astype(np.int8)
        out[idx] = su[inv.reshape(-1)]
    return out


def random_split(n: int, seed: int, fractions: tuple[float, float, float] = (0.7, 0.15, 0.15)) -> np.ndarray:
    """Random flow split: report only as a sanity comparison (it leaks across near-identical runs)."""
    perm = np.random.default_rng(seed).permutation(n)
    out = np.empty(n, dtype=np.int8)
    n_tr, n_va = int(fractions[0] * n), int(fractions[1] * n)
    out[perm[:n_tr]] = TRAIN
    out[perm[n_tr:n_tr + n_va]] = VAL
    out[perm[n_tr + n_va:]] = TEST
    return out


def flow_hash(header: np.ndarray, raw_bytes: np.ndarray, length: int, label: int) -> int:
    """Stable 64-bit hash of one flow's valid packets (header rounded to 1e-4) and its label.

    The streaming build hashes each flow as it closes; `sequence_hashes` hashes a stacked array.
    Both go through this function, so de-duplication means the same thing on both paths."""
    L = int(length)
    h = hashlib.blake2b(digest_size=8)
    h.update(np.round(np.asarray(header[:L], dtype=np.float32), 4).tobytes())  # tolerate float noise in iat
    h.update(np.ascontiguousarray(raw_bytes[:L]).tobytes())
    h.update(int(label).to_bytes(4, "little", signed=True))
    return int.from_bytes(h.digest(), "little")


def sequence_hashes(header: np.ndarray, raw_bytes: np.ndarray, length: np.ndarray, label: np.ndarray) -> np.ndarray:
    """One stable 64-bit hash per flow over its valid packets and its label."""
    out = np.empty(len(length), dtype=np.uint64)
    for i in range(len(length)):
        out[i] = flow_hash(header[i], raw_bytes[i], int(length[i]), int(label[i]))
    return out


def dedup_mask(hashes: np.ndarray, split: np.ndarray, return_counts: bool = False):
    """Keep-mask: each sequence once, in the earliest split it occurs in (train, then val, then test).
    So train is de-duplicated, val holds nothing seen in train, and test nothing seen in train or val.

    With `return_counts`, also the number of occurrences each kept row stands for: its sequence's repeats in
    its split (repeats in a later split are gone with the leak, so they count nowhere). The plan keeps val/test
    in natural proportions, repeats included; these counts are what that proportion is made of."""
    hashes = np.asarray(hashes)
    split = np.asarray(split)
    keep = np.zeros(len(hashes), dtype=bool)
    counts = np.zeros(len(hashes), dtype=np.int64)
    seen = np.zeros(0, dtype=hashes.dtype)
    for s in (TRAIN, VAL, TEST):
        idx = np.flatnonzero(split == s)
        if len(seen):
            idx = idx[~np.isin(hashes[idx], seen)]
        u, first, cnt = np.unique(hashes[idx], return_index=True, return_counts=True)
        keep[idx[first]] = True
        counts[idx[first]] = cnt
        seen = np.union1d(seen, u)
    return (keep, counts) if return_counts else keep


def cap_per_class(label: np.ndarray, split: np.ndarray, cap: int, seed: int = 0) -> np.ndarray:
    """Keep-mask that subsamples TRAIN rows of each class down to `cap` (val/test untouched)."""
    label = np.asarray(label)
    split = np.asarray(split)
    rng = np.random.default_rng(seed)
    keep = np.ones(len(label), dtype=bool)
    for c in np.unique(label):
        idx = np.flatnonzero((label == c) & (split == TRAIN))
        if len(idx) > cap:
            drop = rng.choice(idx, size=len(idx) - cap, replace=False)
            keep[drop] = False
    return keep


def split_counts(label: np.ndarray, split: np.ndarray, n_classes: int) -> dict[str, list[int]]:
    return {name: np.bincount(np.asarray(label)[np.asarray(split) == s], minlength=n_classes).tolist()
            for s, name in enumerate(SPLIT_NAMES)}
