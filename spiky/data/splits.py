"""Leakage-free splits, de-duplication and per-class caps (plan Section 2.4).

* `time_blocked_split`: inside every capture, first 70% of the *time span* -> train, next 15% ->
  val, last 15% -> test. Runs of near-identical attack flows stay on one side of the split.
* `dedup_mask`: drop exact duplicate (packet sequence, label) pairs within train, and drop val/test
  sequences that also occur in train.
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
                       fractions: tuple[float, float, float] = (0.7, 0.15, 0.15)) -> np.ndarray:
    """Per-capture time-block assignment. Returns int8 array of TRAIN / VAL / TEST."""
    assert abs(sum(fractions) - 1.0) < 1e-6, fractions
    start_ts = np.asarray(start_ts, dtype=np.float64)
    capture_id = np.asarray(capture_id)
    out = np.full(len(start_ts), TRAIN, dtype=np.int8)
    for cap in np.unique(capture_id):
        idx = np.flatnonzero(capture_id == cap)
        t0, t1 = start_ts[idx].min(), start_ts[idx].max()
        span = max(t1 - t0, 1e-9)
        frac = (start_ts[idx] - t0) / span
        out[idx[frac >= fractions[0]]] = VAL
        out[idx[frac >= fractions[0] + fractions[1]]] = TEST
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


def sequence_hashes(header: np.ndarray, raw_bytes: np.ndarray, length: np.ndarray, label: np.ndarray) -> np.ndarray:
    """One stable 64-bit hash per flow over its valid packets and its label."""
    out = np.empty(len(length), dtype=np.uint64)
    hq = np.round(np.asarray(header, dtype=np.float32), 4)  # tolerate float noise in iat
    for i in range(len(length)):
        L = int(length[i])
        h = hashlib.blake2b(digest_size=8)
        h.update(hq[i, :L].tobytes())
        h.update(np.ascontiguousarray(raw_bytes[i, :L]).tobytes())
        h.update(int(label[i]).to_bytes(4, "little", signed=True))
        out[i] = int.from_bytes(h.digest(), "little")
    return out


def dedup_mask(hashes: np.ndarray, split: np.ndarray) -> np.ndarray:
    """Keep-mask: first occurrence within train; val/test rows absent from train and unique."""
    hashes = np.asarray(hashes)
    split = np.asarray(split)
    keep = np.ones(len(hashes), dtype=bool)
    train_seen: set[int] = set()
    for i in np.flatnonzero(split == TRAIN):
        h = int(hashes[i])
        if h in train_seen:
            keep[i] = False
        train_seen.add(h)
    for s in (VAL, TEST):
        seen: set[int] = set()
        for i in np.flatnonzero(split == s):
            h = int(hashes[i])
            if h in train_seen or h in seen:
                keep[i] = False
            seen.add(h)
    return keep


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
