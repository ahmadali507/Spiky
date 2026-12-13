"""Early detection (RQ2): when does a streaming model alert on a flow, and at what false-alarm cost?

Definitions (ADR 0012; every number in `docs/reports/rq2_early_detection_*.md` comes from here). A model
emits, after every packet t (0-based) of a flow with stored length L, a class `pred[t]` (argmax of its
logits) and a halting probability `p_halt[t]`. For a threshold tau:

* the model **halts** at packet t when `p_halt[t] > tau` (strictly greater, as `spiky.metrics.halting`);
* it raises an **attack alarm** at packet t when it halts there with an attack class (`pred[t] != benign`).

Two alert policies follow from these events.

* **Monitor** (the RQ2 headline). The device watches every packet of the flow and raises the first attack
  alarm. A benign halt does not stop it. `alert_t` is the first packet with an attack alarm, or none.
  - attack flow *detected* (binary detection): it has an alarm; *correct class*: the class of the first
    alarm is the flow's true class;
  - *packets to alert* = `alert_t + 1`, over detected flows; *fraction of length* = `(alert_t + 1) / L`;
  - *early*: detected strictly before the flow's last stored packet (`alert_t + 1 < L`); over all flows of
    the group, so it is at most the detection rate;
  - benign (Normal) flow *false alarm*: it has an alarm at any packet (flow-level false-alarm rate, also
    weighted by the shards' natural-proportion `weight`); *per-packet false-alarm rate*: packets of benign
    flows that carry an attack alarm / all packets of benign flows.
* **Decide-once** (what `spiky.metrics.halting.halting_sweep` scores). The first halt, of any class, is the
  final decision; a flow that never halts is decided at its last packet. Kept for comparison: it
  reproduces the harness's halting macro-F1, mean packets read and fraction decided before the end.

The end-of-flow classifier (`pred[L-1]`, no tau) is the reference that every early number is set against.

Packet counts use the stored length L (at most L_MAX = 64 packets), the part of the flow the model reads.
Groups: one per fine class (all flows, and flows with L >= `EARLY_MIN_LEN`, the headline early-detection
table), pooled and macro-averaged over attack classes, and the flow-length buckets `BUCKETS`.

Operating points are chosen on validation only (`select_tau`). Admissible taus keep the validation flow-level
benign false-alarm rate within a budget. The headline rule takes the admissible tau with the highest validation
macro correct-class alert rate; the binary rule takes the smallest admissible tau (detection and false alarms
both fall as tau rises, so it is the most sensitive and earliest tau the budget allows). Test is then read at
that tau. Curves over tau may be drawn on test, as curves; they never pick a tau.

Confidence intervals: percentile bootstrap over flows, stratified by (class, length bucket), so every
stratum keeps its size; `n_boot` replicates from a fixed seed. One set of resamples is drawn per split and
shared by every tau, group and model, so numbers of two models on the same split are paired.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from spiky.data.contract import L_MAX
from spiky.metrics.classification import macro_f1

# 0.0: every packet counts (p_halt > 0 always holds unless the halting logit underflows float32, below about -88),
# i.e. alert on the first attack-class prediction, the halting head unused: the reference the head is set against.
TAUS = (0.0, 0.3, 0.4, 0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999)
BUCKETS = ((1, 2), (3, 4), (5, 8), (9, 16), (17, L_MAX))
EARLY_MIN_LEN = 5          # headline table: flows with at least 5 packets (ADR 0012)
FAR_BUDGETS = (0.001, 0.01, 0.05)
HEADLINE_BUDGET = 0.01
N_BOOT = 1000
BOOT_SEED = 0
_CHUNK = 100               # bootstrap replicates drawn / evaluated per block (fixed: part of the seed's meaning)

ATTACK_STATS = ("n", "detected", "correct_class", "early", "pta_mean", "pta_median", "pta_p90", "pta_frac_mean",
                "end_detected", "end_correct", "decide_detected", "decide_correct", "decide_pta_mean")
BENIGN_STATS = ("n", "false_alarm_flow", "false_alarm_flow_weighted", "false_alarm_packet", "decide_false_alarm",
                "end_false_alarm")
MACRO_STATS = ("detected", "correct_class", "early", "pta_mean", "pta_frac_mean", "end_detected", "end_correct",
               "decide_detected", "decide_correct")


# ---- per-packet outputs ----------------------------------------------------------------------------------
@dataclass
class PacketOutputs:
    """What early detection needs from one pass of a model over a split (numpy, one row per flow)."""

    pred: np.ndarray     # (N, L) int, argmax class after each packet; undefined past `length`
    p_halt: np.ndarray   # (N, L) float32
    length: np.ndarray   # (N,) int64, stored packets (1..L)
    label: np.ndarray    # (N,) int64, fine class
    weight: np.ndarray   # (N,) float64, natural-proportion weight (ones if the shard has none)

    def __post_init__(self):
        self.pred = np.asarray(self.pred)
        self.p_halt = np.asarray(self.p_halt, dtype=np.float32)
        self.length = np.asarray(self.length, dtype=np.int64)
        self.label = np.asarray(self.label, dtype=np.int64)
        self.weight = np.ones(len(self.length)) if self.weight is None else np.asarray(self.weight, np.float64)
        N, L = self.pred.shape
        assert self.p_halt.shape == (N, L), (self.p_halt.shape, self.pred.shape)
        assert self.length.shape == self.label.shape == self.weight.shape == (N,)
        assert N == 0 or (self.length.min() >= 1 and self.length.max() <= L), "length outside 1..L"

    @property
    def n(self) -> int:
        return len(self.length)

    @classmethod
    def from_outputs(cls, outputs, weights=None) -> PacketOutputs:
        """From `spiky.eval.harness.Outputs` (torch, logits padded to L_MAX)."""
        return cls(pred=outputs.logits.argmax(-1).numpy().astype(np.int16), p_halt=outputs.p_halt.float().numpy(),
                   length=outputs.length.numpy(), label=outputs.label.numpy(), weight=weights)

    def save(self, path: str | Path, **extra) -> None:
        np.savez_compressed(path, pred=self.pred, p_halt=self.p_halt, length=self.length, label=self.label,
                            weight=self.weight, **{k: np.asarray(v) for k, v in extra.items()})

    @classmethod
    def load(cls, path: str | Path) -> tuple[PacketOutputs, dict]:
        with np.load(path) as z:
            po = cls(z["pred"], z["p_halt"], z["length"], z["label"], z["weight"])
            extra = {k: z[k] for k in z.files if k not in ("pred", "p_halt", "length", "label", "weight")}
        return po, extra


def benign_index(meta: dict, label_key: str = "label") -> int:
    """Index of the benign class: the fine class mapped to the shared class `benign` (Edge-IIoTset: Normal)."""
    if label_key == "shared_label":
        return list(meta["shared_classes"]).index("benign")
    fine = list(meta["fine_classes"])
    hits = [i for i, c in enumerate(fine) if meta.get("fine_to_shared", {}).get(c) == "benign"]
    if len(hits) != 1:
        hits = [i for i, c in enumerate(fine) if c.lower() in ("normal", "benign")]
    if len(hits) != 1:
        raise ValueError(f"cannot tell which fine class is benign: {fine}")
    return hits[0]


def bucket_of(length: np.ndarray, buckets=BUCKETS) -> np.ndarray:
    """Index of each flow's length bucket (buckets must tile 1..L_MAX)."""
    out = np.full(len(length), -1, dtype=np.int64)
    for i, (lo, hi) in enumerate(buckets):
        out[(length >= lo) & (length <= hi)] = i
    assert (out >= 0).all(), "a flow length falls outside every bucket"
    return out


def bucket_name(b: tuple[int, int]) -> str:
    return f"{b[0]}-{b[1]}" if b[1] < L_MAX else f"{b[0]}+"


# ---- alerts at one tau -------------------------------------------------------------------------------------
@dataclass
class FlowAlerts:
    tau: float
    alert_t: np.ndarray        # first packet (0-based) with an attack alarm, -1 if none (monitor policy)
    alert_cls: np.ndarray      # class at alert_t, -1 if none
    halt_t: np.ndarray         # first packet with p_halt > tau, any class, -1 if none
    decide_t: np.ndarray       # decide-once decision packet: halt_t, or the last packet if it never halts
    decide_cls: np.ndarray     # class at decide_t
    end_cls: np.ndarray        # class after the last stored packet (end-of-flow classifier)
    alarm_packets: np.ndarray  # number of packets with an attack alarm


def _first(mask: np.ndarray) -> np.ndarray:
    return np.where(mask.any(1), mask.argmax(1), -1)


def flow_alerts(po: PacketOutputs, tau: float, benign: int) -> FlowAlerts:
    N, L = po.pred.shape
    rows = np.arange(N)
    valid = np.arange(L)[None, :] < po.length[:, None]
    halt = (po.p_halt > tau) & valid
    alarm = halt & (po.pred != benign)
    alert_t = _first(alarm)
    halt_t = _first(halt)
    decide_t = np.where(halt_t >= 0, halt_t, po.length - 1)
    return FlowAlerts(
        tau=float(tau), alert_t=alert_t,
        alert_cls=np.where(alert_t >= 0, po.pred[rows, np.maximum(alert_t, 0)], -1).astype(np.int64),
        halt_t=halt_t, decide_t=decide_t, decide_cls=po.pred[rows, decide_t].astype(np.int64),
        end_cls=po.pred[rows, po.length - 1].astype(np.int64), alarm_packets=alarm.sum(1))


def flow_features(po: PacketOutputs, fa: FlowAlerts, benign: int) -> dict[str, np.ndarray]:
    """Per-flow quantities every group statistic is a (weighted) sum of."""
    det = fa.alert_t >= 0
    pta = np.where(det, fa.alert_t + 1, 0)
    onehot = np.zeros((po.n, L_MAX), dtype=np.float64)
    onehot[np.flatnonzero(det), pta[det] - 1] = 1.0
    return {
        "one": np.ones(po.n), "weight": po.weight, "length": po.length.astype(np.float64),
        "detected": det.astype(np.float64),
        "correct_class": (det & (fa.alert_cls == po.label)).astype(np.float64),
        "early": (det & (pta < po.length)).astype(np.float64),
        "pta": pta.astype(np.float64), "pta_frac": np.where(det, pta / po.length, 0.0), "pta_onehot": onehot,
        "end_detected": (fa.end_cls != benign).astype(np.float64),
        "end_correct": (fa.end_cls == po.label).astype(np.float64),
        "decide_detected": (fa.decide_cls != benign).astype(np.float64),
        "decide_correct": (fa.decide_cls == po.label).astype(np.float64),
        "decide_pta": (fa.decide_t + 1).astype(np.float64),
        "alarm_packets": fa.alarm_packets.astype(np.float64),
    }


# ---- group statistics on (weighted) multiplicities -------------------------------------------------------
def _div(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1.0), np.nan)


def hist_quantile(hist: np.ndarray, q: float) -> np.ndarray:
    """Inverted-CDF quantile (numpy method="inverted_cdf") of the integer values 1..K from weighted counts
    hist (b, K): the smallest value whose cumulative share reaches q. NaN where a row is empty."""
    cum = np.cumsum(hist, axis=1)
    tot = cum[:, -1:]
    reach = cum >= q * tot * (1 - 1e-12)
    val = reach.argmax(1).astype(np.float64) + 1
    return np.where(tot[:, 0] > 0, val, np.nan)


def attack_stats(m: np.ndarray, f: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """m (b, n): multiplicity of each of the group's n flows in b resamples (a row of ones = the data)."""
    n = m @ f["one"]
    det = m @ f["detected"]
    hist = m @ f["pta_onehot"]
    return {
        "n": n, "detected": _div(det, n), "correct_class": _div(m @ f["correct_class"], n),
        "early": _div(m @ f["early"], n), "pta_mean": _div(m @ f["pta"], det),
        "pta_median": hist_quantile(hist, 0.5), "pta_p90": hist_quantile(hist, 0.9),
        "pta_frac_mean": _div(m @ f["pta_frac"], det),
        "end_detected": _div(m @ f["end_detected"], n), "end_correct": _div(m @ f["end_correct"], n),
        "decide_detected": _div(m @ f["decide_detected"], n), "decide_correct": _div(m @ f["decide_correct"], n),
        "decide_pta_mean": _div(m @ f["decide_pta"], n),
    }


_BENIGN_FEATS = ("one", "weight", "length", "detected", "alarm_packets", "decide_detected", "end_detected")


def benign_stats(m: np.ndarray, f: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    n = m @ f["one"]
    return {
        "n": n, "false_alarm_flow": _div(m @ f["detected"], n),
        "false_alarm_flow_weighted": _div(m @ (f["detected"] * f["weight"]), m @ f["weight"]),
        "false_alarm_packet": _div(m @ f["alarm_packets"], m @ f["length"]),
        "decide_false_alarm": _div(m @ f["decide_detected"], n), "end_false_alarm": _div(m @ f["end_detected"], n),
    }


# ---- bootstrap ---------------------------------------------------------------------------------------------
def strata_of(label: np.ndarray, length: np.ndarray, buckets=BUCKETS) -> np.ndarray:
    return label.astype(np.int64) * 64 + bucket_of(length, buckets)


def bootstrap_multiplicities(strata: np.ndarray, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> np.ndarray:
    """(n_boot, N) uint8: how often each flow is drawn in each replicate, resampling with replacement inside
    every stratum (so each stratum keeps its size). Deterministic in (seed, strata): stratum s draws from
    its own generator seeded with (seed, s), in blocks of `_CHUNK` replicates."""
    N = len(strata)
    M = np.zeros((n_boot, N), dtype=np.uint8)
    for s in np.unique(strata):
        idx = np.flatnonzero(strata == s)
        n_s = len(idx)
        rng = np.random.default_rng([int(seed), int(s)])
        for r0 in range(0, n_boot, _CHUNK):
            b = min(_CHUNK, n_boot - r0)
            draws = rng.integers(0, n_s, size=(b, n_s)) + (np.arange(b) * n_s)[:, None]
            counts = np.bincount(draws.ravel(), minlength=b * n_s).reshape(b, n_s)
            assert counts.max() < 256
            M[r0:r0 + b][:, idx] = counts
    return M


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact binomial interval for k events in n flows; unlike the bootstrap it is not [0, 0] when k = 0."""
    from scipy.stats import beta

    if n == 0:
        return float("nan"), float("nan")
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return lo, hi


def _with_exact(stats: dict) -> dict:
    """Adds the exact interval and the event count of the flow-level false-alarm rate to a benign summary."""
    n = stats["n"]
    k = int(round(stats["false_alarm_flow"]["value"] * n)) if n else 0
    lo, hi = clopper_pearson(k, n)
    stats["false_alarm_flows"] = k
    stats["false_alarm_flow_exact"] = {"value": stats["false_alarm_flow"]["value"], "lo": lo, "hi": hi}
    return stats


EXACT_RATES = ("detected", "correct_class", "early")


def _with_exact_rates(stats: dict) -> dict:
    """Per-class summaries: exact (Clopper-Pearson) intervals for the flow-count rates. Inside one class the
    stratified bootstrap is a binomial resample, so its interval collapses to a point at 0% or 100% (13 of 13
    OS-fingerprinting flows give [100, 100]); the exact interval does not ([75.3, 100])."""
    n = stats.get("n", 0)
    for k in EXACT_RATES if n else ():
        v = stats[k]["value"]
        lo, hi = clopper_pearson(int(round(v * n)), n)
        stats[f"{k}_exact"] = {"value": v, "lo": lo, "hi": hi}
    return stats


def ci(reps: np.ndarray, alpha: float = 0.05) -> tuple[float, float]:
    r = reps[~np.isnan(reps)]
    if len(r) == 0:
        return float("nan"), float("nan")
    return float(np.quantile(r, alpha / 2)), float(np.quantile(r, 1 - alpha / 2))


def group_eval(fn: Callable, feats: dict[str, np.ndarray], gidx: np.ndarray, M: np.ndarray | None
               ) -> tuple[dict[str, float], dict[str, np.ndarray] | None]:
    """Point estimate of fn on the group's flows, and its replicates under the bootstrap M (or None)."""
    keys = _BENIGN_FEATS if fn is benign_stats else feats.keys()
    f = {k: feats[k][gidx] for k in keys}
    point = {k: float(v[0]) for k, v in fn(np.ones((1, len(gidx))), f).items()}
    if M is None:
        return point, None
    parts = [fn(M[r0:r0 + _CHUNK][:, gidx].astype(np.float64), f) for r0 in range(0, M.shape[0], _CHUNK)]
    return point, {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def summarize(point: dict[str, float], reps: dict[str, np.ndarray] | None) -> dict[str, dict | float]:
    """{stat: {"value", "lo", "hi"}}; n stays a plain count."""
    out: dict[str, dict | float] = {}
    for k, v in point.items():
        if k == "n":
            out[k] = int(round(v))
            continue
        lo, hi = ci(reps[k]) if reps is not None else (float("nan"), float("nan"))
        out[k] = {"value": v, "lo": lo, "hi": hi}
    return out


def macro(parts: list[tuple[dict[str, float], dict[str, np.ndarray] | None]]) -> dict[str, dict]:
    """Unweighted mean over classes of per-class statistics (classes with no flow in the group are skipped);
    replicate b of the macro value is the mean of the classes' replicate b."""
    parts = [p for p in parts if p[0]["n"] > 0]
    out: dict = {"n_classes": len(parts)}
    for k in MACRO_STATS if parts else ():
        with warnings.catch_warnings():          # a class with no detection has no pta: skipped (nanmean)
            warnings.simplefilter("ignore", category=RuntimeWarning)
            val = float(np.nanmean([p[0][k] for p in parts]))
            reps = None if parts[0][1] is None else np.nanmean(np.stack([p[1][k] for p in parts]), axis=0)
        lo, hi = ci(reps) if reps is not None else (float("nan"), float("nan"))
        out[k] = {"value": val, "lo": lo, "hi": hi}
    return out


# ---- one split at one tau ------------------------------------------------------------------------------------
def evaluate_tau(po: PacketOutputs, tau: float, benign: int, class_names: list[str], M: np.ndarray | None = None,
                 early_min_len: int = EARLY_MIN_LEN, buckets=BUCKETS, per_class_buckets: bool = False) -> dict:
    """Every RQ2 group statistic of one split at one tau (with bootstrap CIs when M is given)."""
    fa = flow_alerts(po, tau, benign)
    feats = flow_features(po, fa, benign)
    y, L = po.label, po.length
    long = L >= early_min_len
    attack = y != benign
    res: dict = {"tau": float(tau)}
    if (y == benign).any():
        res["benign"] = _with_exact(summarize(*group_eval(benign_stats, feats, np.flatnonzero(y == benign), M)))
        res["benign_long"] = _with_exact(summarize(*group_eval(benign_stats, feats,
                                                               np.flatnonzero((y == benign) & long), M)))
    per_all, per_long = [], []
    res["per_class"] = {}
    for c, name in enumerate(class_names):
        if c == benign or not (y == c).any():
            continue
        a = group_eval(attack_stats, feats, np.flatnonzero(y == c), M)
        per_all.append(a)
        entry = {"all": _with_exact_rates(summarize(*a))}
        if (long & (y == c)).any():
            b = group_eval(attack_stats, feats, np.flatnonzero(long & (y == c)), M)
            per_long.append(b)
            entry["long"] = _with_exact_rates(summarize(*b))
        else:
            entry["long"] = {"n": 0}
        if per_class_buckets:
            entry["buckets"] = {}
            for lo, hi in buckets:
                g = np.flatnonzero((y == c) & (L >= lo) & (L <= hi))
                entry["buckets"][bucket_name((lo, hi))] = (
                    _with_exact_rates(summarize(*group_eval(attack_stats, feats, g, M))) if len(g) else {"n": 0})
        res["per_class"][name] = entry
    if attack.any():
        res["pooled"] = summarize(*group_eval(attack_stats, feats, np.flatnonzero(attack), M))
        res["macro"] = macro(per_all)
    if (attack & long).any():
        res["pooled_long"] = summarize(*group_eval(attack_stats, feats, np.flatnonzero(attack & long), M))
        res["macro_long"] = macro(per_long)
    res["buckets"] = {}
    for lo, hi in buckets:
        inb = (L >= lo) & (L <= hi)
        row: dict = {}
        if (attack & inb).any():
            row["attack"] = summarize(*group_eval(attack_stats, feats, np.flatnonzero(attack & inb), M))
        if (inb & (y == benign)).any():
            row["benign"] = _with_exact(summarize(*group_eval(benign_stats, feats,
                                                              np.flatnonzero(inb & (y == benign)), M)))
        res["buckets"][bucket_name((lo, hi))] = row
    res["decide_macro_f1"] = macro_f1(y, fa.decide_cls, len(class_names))
    return res


# ---- paired differences between models -----------------------------------------------------------------------
PAIRED_STATS = ("detected", "correct_class", "early", "pta_mean")


def macro_replicates(po: PacketOutputs, tau: float, benign: int, class_names: list[str], M: np.ndarray,
                     early_min_len: int = EARLY_MIN_LEN, long: bool = False) -> dict[str, tuple[float, np.ndarray]]:
    """Macro-over-attack-classes point value and bootstrap replicates of PAIRED_STATS at one tau."""
    feats = flow_features(po, flow_alerts(po, tau, benign), benign)
    keep = po.length >= early_min_len if long else np.ones(po.n, bool)
    parts = [group_eval(attack_stats, feats, np.flatnonzero(keep & (po.label == c)), M)
             for c in range(len(class_names)) if c != benign and (keep & (po.label == c)).any()]
    out = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        for k in PAIRED_STATS:
            out[k] = (float(np.nanmean([p[0][k] for p in parts])), np.nanmean(np.stack([p[1][k] for p in parts]), 0))
    return out


def paired_difference(a: dict[str, tuple[float, np.ndarray]], b: dict[str, tuple[float, np.ndarray]]) -> dict:
    """a - b with a bootstrap interval. Valid only when a and b were computed with the same resamples M on the
    same flows (one split): the replicate-wise difference then carries the pairing."""
    out = {}
    for k in a:
        d = a[k][1] - b[k][1]
        lo, hi = ci(d)
        out[k] = {"value": a[k][0] - b[k][0], "lo": lo, "hi": hi}
    return out


# ---- tau selection (validation only) ---------------------------------------------------------------------------
def select_tau(val_sweep: dict[str, dict], budget: float, objective: str | None = None) -> dict:
    """Operating point from the *validation* sweep only. Admissible: the taus whose validation flow-level benign
    false-alarm rate is <= budget. objective None (rule `far<b>`, binary detection): the smallest admissible tau;
    detection and false alarms both fall as tau rises, so it is the most sensitive and earliest tau the budget
    allows. objective "correct_class" (rule `far<b>_class`, the headline): the admissible tau with the highest
    validation macro correct-class alert rate over all flows (ties: the smallest tau). If no tau meets the
    budget: the tau with the lowest validation false-alarm rate (the largest such tau), flagged."""
    rows = sorted(((float(t), r["benign"]["false_alarm_flow"]["value"], r) for t, r in val_sweep.items()),
                  key=lambda x: x[0])
    name = f"val_far<={budget:g}" + (f", max val macro {objective}" if objective else "")
    ok = [(t, far, r) for t, far, r in rows if far <= budget]
    if not ok:
        best = min(far for _, far, _ in rows)
        t = max(t for t, far, _ in rows if far == best)
        return {"rule": name, "tau": t, "val_false_alarm_flow": best, "budget_met": False}
    if objective is None:
        t, far, _ = ok[0]
        return {"rule": name, "tau": t, "val_false_alarm_flow": far, "budget_met": True}
    score = {t: r["macro"][objective]["value"] for t, _, r in ok}
    top = max(score.values())
    t = min(t for t, v in score.items() if v == top)
    far = next(f for tt, f, _ in ok if tt == t)
    return {"rule": name, "tau": t, "val_false_alarm_flow": far, "budget_met": True, f"val_macro_{objective}": top}


def select_tau_decide_f1(val_sweep: dict[str, dict]) -> dict:
    """The tau with the highest validation macro-F1 of the decide-once decision (ties: the smallest tau)."""
    rows = sorted((float(t), r["decide_macro_f1"]) for t, r in val_sweep.items())
    best = max(f for _, f in rows)
    t = min(t for t, f in rows if f == best)
    return {"rule": "val_decide_macro_f1", "tau": t, "val_decide_macro_f1": best, "budget_met": None}


def tau_key(t: float) -> str:
    return f"{t:g}"


def run_early_detection(outputs: dict[str, PacketOutputs], benign: int, class_names: list[str], taus=TAUS,
                        budgets=FAR_BUDGETS, headline_budget: float = HEADLINE_BUDGET,
                        early_min_len: int = EARLY_MIN_LEN, n_boot: int = N_BOOT, seed: int = BOOT_SEED,
                        ci_splits=("test",), multiplicities: dict[str, np.ndarray] | None = None) -> dict:
    """The RQ2 result of one model. outputs: {"val": ..., "test": ...}; "val" is required, because every
    operating point is chosen on it. Sweeps cover every split given; the operating points are read on every
    split (val as the selection evidence, the others as results). Bootstrap CIs on `ci_splits`."""
    if "val" not in outputs:
        raise ValueError("early detection selects tau on the validation split: pass outputs['val']")
    assert headline_budget in budgets
    M = dict(multiplicities or {})
    for split, po in outputs.items():
        if split in ci_splits and split not in M:
            M[split] = bootstrap_multiplicities(strata_of(po.label, po.length), n_boot, seed)
    res: dict = {"taus": [float(t) for t in taus], "budgets": list(budgets), "headline_budget": headline_budget,
                 "early_min_len": early_min_len, "buckets": [bucket_name(b) for b in BUCKETS], "benign": benign,
                 "class_names": list(class_names), "n_boot": n_boot, "boot_seed": seed, "ci_splits": list(ci_splits),
                 "class_counts": {s: np.bincount(po.label, minlength=len(class_names)).tolist()
                                  for s, po in outputs.items()},
                 "long_class_counts": {s: np.bincount(po.label[po.length >= early_min_len],
                                                      minlength=len(class_names)).tolist()
                                       for s, po in outputs.items()},
                 "sweep": {}, "selection": {}, "operating_points": {}}
    for split, po in outputs.items():
        res["sweep"][split] = {tau_key(t): evaluate_tau(po, t, benign, class_names, M.get(split), early_min_len)
                               for t in taus}
    sel = {}
    for b in budgets:
        sel[f"far{tau_key(b)}_class"] = select_tau(res["sweep"]["val"], b, "correct_class")
        sel[f"far{tau_key(b)}"] = select_tau(res["sweep"]["val"], b)
    sel["decide_f1"] = select_tau_decide_f1(res["sweep"]["val"])
    res["selection"] = sel
    res["headline_rule"] = f"far{tau_key(headline_budget)}_class"
    for rule, s in sel.items():
        op = {"tau": s["tau"], "selection": s}
        for split, po in outputs.items():
            op[split] = evaluate_tau(po, s["tau"], benign, class_names, M.get(split), early_min_len,
                                     per_class_buckets=True)
        res["operating_points"][rule] = op
    return res
