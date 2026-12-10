"""RQ4 zero-day protocol (plan Phase 4): leave-one-family-out with a benign-calibrated threshold.

score = 1 - p(benign); threshold set to 5% FPR on benign *validation* flows; report detection rate,
AUPRC and FPR on the held-out family. Small families (Web, Brute Force): report flow counts and CIs.

Owner: Person A. Scoring and thresholding are implemented; building the held-out splits from the
CIC-IoT2023 shards (dropping the family from train and val) is the remaining TODO(A).
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score

FAMILIES_CIC = ("Mirai", "Web-based", "Spoofing", "Brute Force")


def zero_day_score(probs: np.ndarray, benign_index: int) -> np.ndarray:
    """1 - p(benign) from (N, C) class probabilities at the chosen decision point."""
    return 1.0 - probs[:, benign_index]


def threshold_at_fpr(benign_val_scores: np.ndarray, fpr: float = 0.05) -> float:
    """Smallest threshold such that at most `fpr` of benign validation flows score above it."""
    return float(np.quantile(np.asarray(benign_val_scores), 1.0 - fpr))


def zero_day_metrics(scores: np.ndarray, is_attack: np.ndarray, thr: float) -> dict[str, float]:
    scores, is_attack = np.asarray(scores), np.asarray(is_attack).astype(bool)
    alarm = scores > thr
    n_att, n_ben = int(is_attack.sum()), int((~is_attack).sum())
    out = {"threshold": thr, "n_attack": n_att, "n_benign": n_ben,
           "detection_rate": float(alarm[is_attack].mean()) if n_att else float("nan"),
           "fpr": float(alarm[~is_attack].mean()) if n_ben else float("nan")}
    if n_att and n_ben:
        out["auprc"] = float(average_precision_score(is_attack, scores))
    return out


def family_mask(fine_names: np.ndarray, family_prefixes: tuple[str, ...]) -> np.ndarray:
    """Flows whose fine class belongs to a family (prefix match on the CIC naming, e.g. 'Mirai-')."""
    names = np.asarray(fine_names).astype(str)
    return np.array([any(n.lower().startswith(p.lower()) for p in family_prefixes) for n in names])


def held_out_splits(label_names_train: np.ndarray, label_names_val: np.ndarray, family: tuple[str, ...]):
    """Keep-masks for train and val with the family removed (TODO(A): wire into the CIC shards + retrain)."""
    return ~family_mask(label_names_train, family), ~family_mask(label_names_val, family)
