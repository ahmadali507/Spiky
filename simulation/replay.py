"""Replay a scenario through a detector and score what happened against the ground truth.

    python -m simulation.replay S2 --detector spiky            # terminal run, prints the alerts
    python -m simulation.replay S3 --detector both --ids       # detection only, nothing blocked

Detectors
    spiky   the gateway running the Spiking Mamba student (simulation.gateway)
    rules   the rule-based NIDS: firewall, signatures, thresholds (simulation.rules)
    both    defense in depth: the rules first, the model on what they let through

Modes
    IPS (default)  a detector's alert installs a block, and blocked packets are dropped
    IDS (--ids)    nothing is dropped; every packet is inspected. This gives per-flow detection numbers.

Clock. Packets arrive at their scenario times (divided by the replay speed). The gateway is one worker:
a packet is processed when it has arrived *and* the previous packet is done, and the processing time is
the time this machine really took for it. `lag` is how far behind the arrival the gateway finished, so a
gateway that cannot keep up shows a growing lag instead of a hidden one. With `realtime=True` (the
dashboard) the replay also really waits for the arrival times; the books are the same either way, so the
dashboard's own work (drawing, the event stream) is never counted as gateway time.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass, field

import numpy as np

from simulation.gateway import Gateway, Verdict, pin_current_thread
from simulation.paths import SCENARIO_DIR
from simulation.rules import RuleEngine, RuleVerdict
from simulation.scenario import Scenario, SimPacket, load

DETECTORS = ("spiky", "rules", "both")


@dataclass
class Outcome:
    """What a detector pipeline did with one packet."""

    action: str = "forward"            # forward | drop
    by: str = ""                       # which detector dropped it
    reason: str = ""
    alerts: list = field(default_factory=list)     # new alerts, normalised for the alert feed
    block: dict | None = None
    spiky: Verdict | None = None
    rules: RuleVerdict | None = None
    ms: float = 0.0                    # processing time of the whole pipeline for this packet


class Pipeline:
    def __init__(self, detector: str = "spiky", ips: bool = True, gateway: Gateway | None = None,
                 rules: RuleEngine | None = None, **gateway_kwargs):
        assert detector in DETECTORS, detector
        self.detector, self.ips = detector, ips
        self.rules = (rules or RuleEngine(ips=ips)) if detector in ("rules", "both") else None
        self.gateway = (gateway or Gateway(ips=ips, **gateway_kwargs)) if detector in ("spiky", "both") else None

    def process(self, sp: SimPacket) -> Outcome:
        t0 = time.perf_counter()
        o = Outcome()
        if self.rules is not None and self.gateway is not None:
            reason = self.gateway.blocked(sp.rec)          # one filter stage: a block holds for both detectors
            if reason:
                self.gateway.counters["packets"] += 1
                self.gateway.counters["dropped"] += 1
                o.action, o.by, o.reason = "drop", "spiky", reason
                o.ms = (time.perf_counter() - t0) * 1e3
                return o
        if self.rules is not None:
            rv = o.rules = self.rules.process(sp.rec, sp.payload)
            for a in rv.alerts:
                o.alerts.append({"det": "rules", "title": a["name"], "rule": a["rule"], "category": a["category"],
                                 "src": a["src"], "dst": a["dst"], "detail": a["detail"]})
            o.block = rv.block and {**rv.block, "det": "rules"}
            if rv.action == "drop":
                o.action, o.by, o.reason = "drop", "rules", rv.reason
        if self.gateway is not None and o.action == "forward":
            v = o.spiky = self.gateway.process(sp.rec)
            if v.alert:
                a = v.alert
                o.alerts.append({"det": "spiky", "title": a["class_name"], "class": a["class"], "src": a["src"],
                                 "dst": sp.rec.dst if sp.rec.src == a["src"] else sp.rec.src,
                                 "detail": f"after {a['packets']} packet{'s' if a['packets'] != 1 else ''}, "
                                           f"confidence {a['conf']:.2f}", "packets": a["packets"],
                                 "conf": a["conf"], "history": a["history"], "gw_flow": a["flow"]})
            if v.block:
                o.block = {**v.block, "det": "spiky"}
            if v.action == "drop":
                o.action, o.by, o.reason = "drop", "spiky", v.reason
        o.ms = (time.perf_counter() - t0) * 1e3
        return o

    def close(self) -> None:
        if self.gateway is not None:
            self.gateway.close()


@dataclass
class RunResult:
    scenario: str
    detector: str
    ips: bool
    flows: dict[int, dict]              # ground-truth flow id -> what happened to it
    alerts: list[dict]
    blocks: list[dict]
    ms: np.ndarray                      # per packet: pipeline processing time
    lag_ms: np.ndarray                  # per packet: finish time minus arrival time
    read: np.ndarray                    # per packet: the model ran on it
    model_ms: np.ndarray                # per packet: model.step() time (0 if not read)
    unsent: np.ndarray                  # per packet: an answer to a dropped request (never reached the gateway)
    energy_nj: np.ndarray               # per packet: estimated energy (0 if not metered)
    metered: np.ndarray                 # per packet: the operation counter ran (excluded from latency figures)
    spike_rate: np.ndarray
    label: np.ndarray                   # per packet: ground-truth class
    dropped: np.ndarray                 # per packet: dropped
    ts: np.ndarray                      # per packet: scenario time
    active_flows: np.ndarray            # per packet: gateway flow-table size after it
    wall_s: float
    stats: dict


def new_flow_record(sp: SimPacket) -> dict:
    return {"label": sp.label, "test": sp.test, "n": 0, "forwarded": 0, "dropped": 0, "t_first": sp.rec.ts,
            "initiator": sp.rec.src, "initiator_forwarded": 0, "unsent": 0,
            # the first packet opens the flow (a TCP flow picked up mid-stream has no known initiator)
            "opens": sp.rec.proto != "tcp" or (sp.rec.tcp_flags & 0x12) == 0x02,
            # *_at: packets of the flow seen when the detector first flagged it; *_ms: traffic time from the
            # flow's first packet to that packet; *_lag_ms: how far behind the gateway was at that moment
            "spiky_at": None, "spiky_class": None, "spiky_ms": None, "spiky_lag_ms": None, "rules_at": None,
            "rules": [], "rules_ms": None, "rules_lag_ms": None, "first_drop_at": None}


def replay(sc: Scenario, pipe: Pipeline, *, realtime: bool = False, speed=1.0, on_packet=None, stop=None,
           limit: int | None = None, core: int | None = None, seek=None) -> RunResult:
    """Run every packet of `sc` through `pipe`. `speed` may be a number or a callable returning the current
    speed (the dashboard's slider). `on_packet(i, sp, outcome, lag_ms, flow_record)` is called per packet;
    `stop()` returning True ends the run early. A flow record's `n`, `forwarded` and `dropped` count the
    packets that reached the gateway; `unsent` counts the answers that were never sent (see Causality).

    `seek()` (real-time mode) returns a scenario time to jump to, or None. The jump is immediate: packets
    before that time are left out, so they never reach the gateway and are not scored, and the replay
    continues with the first packet at or after it. The gateway therefore knows nothing of what was jumped
    over: no alerts or blocks from it, and a flow that began earlier is picked up mid-stream."""
    pin_current_thread(core)
    packets = sc.packets if limit is None else sc.packets[:limit]
    n = len(packets)
    ms, lag, read, metered = np.zeros(n), np.zeros(n), np.zeros(n, bool), np.zeros(n, bool)
    model_ms, energy, spikes = np.zeros(n), np.zeros(n), np.zeros(n)
    label, dropped, ts = np.zeros(n, np.int16), np.zeros(n, bool), np.zeros(n)
    active, unsent = np.zeros(n, np.int32), np.zeros(n, bool)
    flows: dict[int, dict] = {}
    alerts, blocks = [], []
    get_speed = speed if callable(speed) else (lambda: speed)
    wall0 = time.perf_counter()
    free = 0.0                        # time at which the gateway is done with the previous packet
    sim_wall = 0.0                    # arrival time of the current packet at the replay speed (real-time mode)
    prev_ts = 0.0
    done = 0
    skipping = False

    def skip_to() -> float | None:
        return seek() if seek is not None else None

    for i, sp in enumerate(packets):
        if stop is not None and stop():
            break
        if realtime:
            sim_wall += (sp.rec.ts - prev_ts) / max(get_speed(), 1e-6)
            prev_ts = sp.rec.ts
            target = skip_to()
            skipping = skipping or (target is not None and sp.rec.ts < target)
            while not skipping:           # wait in short slices, so a stop or a jump is noticed at once
                wait = sim_wall - (time.perf_counter() - wall0)
                if wait <= 0 or (stop is not None and stop()):
                    break
                target = skip_to()
                skipping = target is not None and sp.rec.ts < target
                if not skipping:
                    time.sleep(min(wait, 0.05))
            if skipping:
                if sp.rec.ts < target:    # jumped over: this packet is left out of the run
                    label[i], ts[i] = sp.label, sp.rec.ts
                    done = i + 1
                    continue
                wall0 = time.perf_counter() - sim_wall      # the jump lands here: paced again from now
                skipping = False
        fr = flows.get(sp.flow)
        if fr is None:
            fr = flows[sp.flow] = new_flow_record(sp)
        arrival = sim_wall if realtime else sp.rec.ts
        if fr["opens"] and fr["n"] and not fr["initiator_forwarded"] and sp.rec.src != fr["initiator"]:
            # Causality. The flow's opening packets were all dropped, so the far end never saw them and the
            # answer recorded in the capture would not exist. It is not sent: it never reaches the gateway
            # and counts neither as delivered nor as stopped.
            fr["unsent"] += 1
            unsent[i] = True
            label[i], ts[i], lag[i] = sp.label, sp.rec.ts, max(0.0, free - arrival) * 1e3
            if on_packet is not None:
                on_packet(i, sp, Outcome(action="drop", by="replay", reason="never sent"), lag[i], fr)
            done = i + 1
            continue
        o = pipe.process(sp)
        free = max(arrival, free) + o.ms / 1e3
        lag_i = (free - arrival) * 1e3
        fr["n"] += 1
        if o.action != "drop" and sp.rec.src == fr["initiator"]:
            fr["initiator_forwarded"] += 1
        if o.action == "drop":
            fr["dropped"] += 1
            dropped[i] = True
            if fr["first_drop_at"] is None:
                fr["first_drop_at"] = fr["n"]
        else:
            fr["forwarded"] += 1
        v, rv = o.spiky, o.rules
        if v is not None:
            if v.t >= 0:
                read[i], model_ms[i], energy[i], spikes[i] = True, v.model_ms, v.energy_nj, v.spike_rate
                metered[i] = v.metered
            if v.alert and fr["spiky_at"] is None:
                fr["spiky_at"], fr["spiky_class"] = fr["n"], v.alert["class"]
                fr["spiky_ms"], fr["spiky_lag_ms"] = (sp.rec.ts - fr["t_first"]) * 1e3, lag_i
        if rv is not None and rv.hits:
            if fr["rules_at"] is None:
                fr["rules_at"] = fr["n"]
                fr["rules_ms"], fr["rules_lag_ms"] = (sp.rec.ts - fr["t_first"]) * 1e3, lag_i
            for h in rv.hits:
                if h not in fr["rules"]:
                    fr["rules"].append(h)
        for a in o.alerts:
            alerts.append({**{k: v_ for k, v_ in a.items() if k != "history"}, "ts": sp.rec.ts, "flow": sp.flow,
                           "truth": sp.label, "lag_ms": lag_i})
        if o.block:
            blocks.append({**o.block, "ts": sp.rec.ts, "flow": sp.flow, "truth": sp.label})
        ms[i], lag[i], label[i], ts[i] = o.ms, lag_i, sp.label, sp.rec.ts
        if pipe.gateway is not None:
            active[i] = len(pipe.gateway.flows)
        if on_packet is not None:
            on_packet(i, sp, o, lag_i, fr)
        done = i + 1
    stats = {"gateway": pipe.gateway.stats() if pipe.gateway else None,
             "rules": pipe.rules.stats() if pipe.rules else None, "packets": done}
    sl = slice(0, done)
    return RunResult(sc.name, pipe.detector, pipe.ips, flows, alerts, blocks, ms[sl], lag[sl], read[sl],
                     model_ms[sl], unsent[sl], energy[sl], metered[sl], spikes[sl], label[sl], dropped[sl], ts[sl],
                     active[sl], time.perf_counter() - wall0, stats)


class PhaseTracker:
    """Per attack phase of a scenario: when it started, when the gateway first reacted to it (an alert or a
    dropped packet), and how much of it was delivered. Feed it from `replay`'s `on_packet`."""

    def __init__(self, sc: Scenario):
        attack = [i for i, c in enumerate(sc.meta["components"]) if c["class"] != "Normal"]
        self.of_component = {ci: k for k, ci in enumerate(attack)}
        self.flows = sc.flows
        self.phases = [{**p, "t_first": None, "t_alert": None, "before": 0, "packets": 0, "forwarded": 0}
                       for p in sc.phases]

    def update(self, sp: SimPacket, o: Outcome, lag_ms: float) -> bool:
        """Returns whether a detector flagged this packet."""
        flagged = bool(o.alerts) or bool(o.rules and o.rules.hits) or bool(o.spiky and o.spiky.alert)
        if sp.label == 0 or o.by == "replay":
            return flagged
        ph = self.phases[self.of_component[self.flows[sp.flow]["component"]]]
        drop = o.action == "drop"
        ph["packets"] += 1
        ph["forwarded"] += not drop
        if ph["t_first"] is None:
            ph["t_first"] = round(sp.rec.ts, 3)
        if ph["t_alert"] is None:
            if flagged or drop:
                ph["t_alert"] = round(sp.rec.ts + lag_ms / 1e3, 3)
            else:
                ph["before"] += 1
        return flagged


# ---- terminal run -------------------------------------------------------------------------------------------
def summarise(sc: Scenario, r: RunResult) -> dict:
    """Headline numbers of one run (all flows; `simulation.evaluate` reports the test-split tables)."""
    names = sc.class_names
    attack = [f for f in r.flows.values() if f["label"] != 0]
    benign = [f for f in r.flows.values() if f["label"] == 0]
    key = "spiky_at" if r.detector == "spiky" else "rules_at" if r.detector == "rules" else None
    hit = (lambda f: f[key] is not None) if key else (lambda f: f["spiky_at"] is not None or f["rules_at"] is not None)
    a_pk, a_fwd = sum(f["n"] for f in attack), sum(f["forwarded"] for f in attack)
    b_pk, b_drop = sum(f["n"] for f in benign), sum(f["dropped"] for f in benign)
    out = {
        "scenario": r.scenario, "detector": r.detector, "mode": "IPS" if r.ips else "IDS",
        "packets": int(len(r.ms)), "attack_flows": len(attack), "benign_flows": len(benign),
        "attack_flows_flagged": sum(hit(f) for f in attack),
        "attack_flows_touched": sum(hit(f) or f["dropped"] > 0 for f in attack),
        "benign_flows_flagged": sum(hit(f) for f in benign),
        "attack_packets": a_pk, "attack_packets_forwarded": a_fwd,
        "attack_packets_stopped_pct": round(100 * (1 - a_fwd / a_pk), 2) if a_pk else None,
        "benign_packets": b_pk, "benign_packets_dropped": b_drop,
        "answers_never_sent": int(r.unsent.sum()),
        "alerts": len(r.alerts), "blocks": len(r.blocks),
        "ms_per_packet_median": round(float(np.median(r.ms)), 4) if len(r.ms) else None,
        "ms_per_inspected_packet_median": round(float(np.median(r.ms[r.read & ~r.metered])), 3)
        if (r.read & ~r.metered).any() else None,
        "energy_nj_per_inspected_packet": round(float(r.energy_nj[r.metered].mean()), 2) if r.metered.any() else None,
        "max_lag_ms": round(float(r.lag_ms.max()), 1) if len(r.lag_ms) else None,
        "wall_s": round(r.wall_s, 1),
    }
    per_class = {}
    for f in attack:
        d = per_class.setdefault(names[f["label"]], {"flows": 0, "flagged": 0, "packets": 0, "forwarded": 0})
        d["flows"] += 1
        d["flagged"] += hit(f)
        d["packets"] += f["n"]
        d["forwarded"] += f["forwarded"]
    out["per_class"] = per_class
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenario", help="scenario name (S1..S5, E_<class>) or a path to a scenario file")
    ap.add_argument("--detector", choices=DETECTORS, default="spiky")
    ap.add_argument("--ids", action="store_true", help="detect only: nothing is blocked")
    ap.add_argument("--policy", choices=("monitor", "decide_once"), default="monitor")
    ap.add_argument("--tau", type=float, default=None)
    ap.add_argument("--realtime", action="store_true", help="wait for the packets' arrival times")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--core", type=int, default=0, help="CPU core the gateway is pinned to (-1: do not pin)")
    a = ap.parse_args(argv)
    path = SCENARIO_DIR / f"{a.scenario}.json.gz"
    sc = load(path if path.exists() else a.scenario)
    kw = {"policy": a.policy}
    if a.tau is not None:
        kw["tau"] = a.tau
    pipe = Pipeline(a.detector, ips=not a.ids, **kw)
    print(f"[replay] {sc.name} '{sc.title}': {len(sc.packets):,} packets, {len(sc.flows):,} flows, "
          f"{sc.duration:.0f} s | detector {a.detector}, {'IDS' if a.ids else 'IPS'}")

    def show(i, sp, o, lag_ms, fr):
        for al in o.alerts:
            who = "SPIKY" if al["det"] == "spiky" else "RULES"
            truth = sc.class_names[sp.label]
            print(f"  t={sp.rec.ts:8.3f}s  {who}  {al['title']:<46s} {al['src']:>15s} -> {al['dst']:<15s} "
                  f"[truth: {truth}] {al['detail']}")
        if o.block:
            print(f"  t={sp.rec.ts:8.3f}s  BLOCK  {o.block['kind']}: {o.block['target']} (by {o.block['det']})")

    r = replay(sc, pipe, realtime=a.realtime, speed=a.speed, on_packet=None if a.quiet else show,
               core=None if a.core < 0 else a.core)
    pipe.close()
    s = summarise(sc, r)
    per_class = s.pop("per_class")
    for k, v in s.items():
        print(f"  {k:32s} {v}")
    for c, d in per_class.items():
        print(f"    {c:24s} flows {d['flows']:6d}  flagged {d['flagged']:6d}  packets {d['packets']:7d}  "
              f"forwarded {d['forwarded']:7d}")


if __name__ == "__main__":
    main()
