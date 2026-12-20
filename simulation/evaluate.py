"""Offline evaluation of the simulated gateway: the tables for the IoT and information-security reports.

    python -m simulation.evaluate                     # everything (about 20 minutes on a laptop CPU)
    python -m simulation.evaluate --only detection    # one part: detection | prevention | cost | evasion
    python -m simulation.evaluate --core 2 --slow-core 8

It writes `simulation/results/results.md` (the tables), `summary.json` (the same tables, shown by the
dashboard) and `runs.json` (every run's raw numbers).

What is measured, and on what
    detection    alert-only mode: nothing is blocked, so every flow is inspected and scored on its own.
                 Per attack class on the E_<class> sets, test-split flows only (the split of the training
                 build: no flow sequence counted here was seen in training). False alarms on E_Normal.
    prevention   blocking mode on the demo scenarios S1..S5: what reached the target, what benign traffic
                 was lost, how long each attack phase ran before the gateway reacted.
    cost         processing time on one pinned CPU core, memory per tracked flow, estimated energy.
    evasion      the detection runs again on attack traffic changed to slip past each detector.

Everything is a replay of recorded traffic. Processing times are this machine's; energy is an estimate
from operation counts (INT8 convention), never a measurement.
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from collections import Counter

import numpy as np

from simulation import perturb
from simulation.gateway import TAU, Gateway, load_student
from simulation.paths import CHECKPOINT, RESULTS_DIR, SCENARIO_DIR
from simulation.replay import PhaseTracker, Pipeline, RunResult, replay, summarise
from simulation.rules import RULES
from simulation.scenario import Scenario, load

LABEL = {
    "Normal": "Normal", "DDoS_UDP": "UDP flood", "DDoS_ICMP": "ICMP flood", "DDoS_TCP": "TCP SYN flood",
    "DDoS_HTTP": "HTTP flood", "Port_Scanning": "Port scan", "OS_Fingerprinting": "OS fingerprinting",
    "Vulnerability_scanner": "Vulnerability scan", "SQL_injection": "SQL injection", "XSS": "Cross-site scripting",
    "Uploading": "Malicious upload", "Password": "Password brute force", "Backdoor": "Backdoor",
    "Ransomware": "Ransomware",
}
DEMOS = ("S1", "S2", "S3", "S4", "S5")
DETECTOR_NAME = {"rules": "Rules", "spiky": "Spiking Mamba", "both": "Rules + Spiking Mamba"}


# ---- running -------------------------------------------------------------------------------------------------
class Bench:
    """Loads the model once and keeps every run's summary."""

    def __init__(self, core: int | None):
        self.model, self.stats, self.class_names, self.shortcut = load_student()
        self.core = core
        self.scenarios: dict[str, Scenario] = {}
        self.runs: list[dict] = []
        self.part = ""                    # the part of the evaluation the current runs belong to

    def scenario(self, name: str) -> Scenario:
        if name not in self.scenarios:
            self.scenarios[name] = load(SCENARIO_DIR / f"{name}.json.gz")
        return self.scenarios[name]

    def run(self, sc: Scenario | str, detector: str, ips: bool, *, policy: str = "monitor", core: int | None = -1,
            meter_every: int = 8, track_phases: bool = False) -> tuple[RunResult, list[dict] | None]:
        sc = self.scenario(sc) if isinstance(sc, str) else sc
        gw = None
        if detector in ("spiky", "both"):
            gw = Gateway(self.model, self.stats, self.class_names, shortcut=self.shortcut, ips=ips, policy=policy,
                         meter_every=meter_every)
        pipe = Pipeline(detector, ips=ips, gateway=gw)
        tracker = PhaseTracker(sc) if track_phases else None
        t0 = time.perf_counter()
        r = replay(sc, pipe, core=self.core if core == -1 else core,
                   on_packet=(lambda i, sp, o, lag, fr: tracker.update(sp, o, lag)) if tracker else None)
        pipe.close()
        s = summarise(sc, r)
        s.update({"part": self.part, "policy": policy, "inspected": int(r.read.sum()),
                  "peak_flows": int(r.active_flows.max(initial=0))})
        self.runs.append(s)
        print(f"  [{sc.name:28s} {detector:5s} {'IPS' if ips else 'IDS'} {policy:11s}] "
              f"{len(r.ms):6,d} packets in {time.perf_counter() - t0:5.1f} s", flush=True)
        return r, (tracker.phases if tracker else None)


def pct(a: int, b: int, digits: int = 1) -> str:
    return f"{100 * a / b:.{digits}f} %" if b else "-"


def med(xs, digits: int = 0) -> str:
    xs = [x for x in xs if x is not None]
    return f"{float(np.median(xs)):.{digits}f}" if xs else "-"


def ms_text(x: float | None) -> str:
    if x is None:
        return "-"
    return f"{x:.0f} ms" if x < 1000 else f"{x / 1000:.2f} s"


# ---- 1. detection --------------------------------------------------------------------------------------------
def detection(b: Bench) -> list[dict]:
    names = b.class_names
    rows, totals = [], Counter()
    for c in names[1:]:
        sc = b.scenario(f"E_{c}")
        rs, _ = b.run(sc, "spiky", ips=False)
        rr, _ = b.run(sc, "rules", ips=False)
        cls = names.index(c)
        ids = [f for f, fr in rs.flows.items() if fr["label"] == cls and fr["test"]]
        n = len(ids)
        s_hit = [f for f in ids if rs.flows[f]["spiky_at"] is not None]
        s_right = [f for f in s_hit if rs.flows[f]["spiky_class"] == cls]
        r_hit = [f for f in ids if rr.flows[f]["rules_at"] is not None]
        either = set(s_hit) | set(r_hit)
        long_ids = [f for f in ids if rs.flows[f]["n"] >= 5]
        long_hit = [f for f in long_ids if rs.flows[f]["spiky_at"] is not None]
        fired = Counter(h for f in r_hit for h in rr.flows[f]["rules"])
        rows.append([LABEL[c], n, pct(len(s_hit), n), pct(len(s_right), n),
                     f"{pct(len(long_hit), len(long_ids))} of {len(long_ids):,}" if long_ids else "-",
                     med(rs.flows[f]["spiky_at"] for f in s_hit),
                     pct(len(r_hit), n), med(rr.flows[f]["rules_at"] for f in r_hit),
                     ", ".join(k for k, _ in fired.most_common(2)) or "-", pct(len(either), n)])
        totals.update(n=n, s=len(s_hit), sr=len(s_right), r=len(r_hit), e=len(either), ln=len(long_ids),
                      lh=len(long_hit))
    t = totals
    rows.append(["All attack classes", t["n"], pct(t["s"], t["n"]), pct(t["sr"], t["n"]),
                 f"{pct(t['lh'], t['ln'])} of {t['ln']:,}", "", pct(t["r"], t["n"]), "", "", pct(t["e"], t["n"])])
    table1 = {
        "title": "Detection per attack class (alert-only mode, test-split flows)",
        "note": f"A flow counts as detected when the detector flagged it at any packet. Spiking Mamba alerts at the "
                f"first packet whose halting probability passes tau = {TAU:g} on an attack class; a flow that ends "
                f"before that is not alerted. 'Right class' also requires the correct attack type. Rule columns "
                f"name the rules that fired most. Flows of 5+ packets are shown apart because most missed flows "
                f"are one or two packets long.",
        "columns": ["Attack class", "Test flows", "Mamba: detected", "Mamba: right class",
                    "Mamba: detected, 5+ packets", "Mamba: packets to alert (median)", "Rules: detected",
                    "Rules: packets to alert (median)", "Rules that fired", "Either detector"],
        "text_columns": [0, 8], "rows": rows,
    }

    sc = b.scenario("E_Normal")
    rs, _ = b.run(sc, "spiky", ips=False)
    rr, _ = b.run(sc, "rules", ips=False)
    rows = []
    for name, r, key in (("Spiking Mamba", rs, "spiky_at"), ("Rules", rr, "rules_at")):
        benign = [fr for fr in r.flows.values() if fr["label"] == 0]
        test = [fr for fr in benign if fr["test"]]
        fa_t, fa_a = sum(fr[key] is not None for fr in test), sum(fr[key] is not None for fr in benign)
        why = ""
        if key == "rules_at":
            why = ", ".join(f"{k} x{v}" for k, v in Counter(h for fr in benign for h in fr["rules"]).most_common(3))
        rows.append([name, len(test), fa_t, pct(fa_t, len(test), 2), len(benign), fa_a, pct(fa_a, len(benign), 2),
                     why or "-"])
    table2 = {
        "title": "False alarms on benign traffic (alert-only mode, the ten sensors' normal traffic)",
        "note": "Benign flows that a detector flagged. Test flows are the ones the model never trained on; the "
                "rules have no training, so all flows are a fair count for them.",
        "columns": ["Detector", "Benign test flows", "Flagged", "Rate", "Benign flows (all)", "Flagged (all)",
                    "Rate (all)", "Rules that fired"],
        "text_columns": [0, 7], "rows": rows,
    }
    return [table1, table2]


# ---- 2. prevention -------------------------------------------------------------------------------------------
def prevention(b: Bench) -> list[dict]:
    rows, windows, load_rows = [], [], []
    for name in DEMOS:
        sc = b.scenario(name)
        per_detector = {}
        for det in ("rules", "spiky", "both"):
            r, phases = b.run(sc, det, ips=True, track_phases=True)
            s = b.runs[-1]
            per_detector[det] = phases
            benign = [fr for fr in r.flows.values() if fr["label"] == 0]
            rows.append([f"{name}: {sc.title}", DETECTOR_NAME[det], s["attack_packets"], s["attack_packets_forwarded"],
                         f"{s['attack_packets_stopped_pct']:.2f} %" if s["attack_packets"] else "-",
                         f"{s['benign_packets_dropped']:,} of {s['benign_packets']:,}",
                         f"{sum(fr['dropped'] > 0 for fr in benign):,} of {len(benign):,}", s["blocks"],
                         ms_text(s["max_lag_ms"])])
            if name == "S3":
                load_rows.append([f"{DETECTOR_NAME[det]}, blocking", s["packets"], s["inspected"],
                                  pct(s["inspected"], s["packets"]), ms_text(s["max_lag_ms"]),
                                  s["attack_packets_forwarded"]])
        for k, ph in enumerate(sc.phases):
            cells = []
            for det in ("rules", "spiky", "both"):
                p = per_detector[det][k]
                react = None if p["t_alert"] is None or p["t_first"] is None else (p["t_alert"] - p["t_first"]) * 1e3
                cells += ["not stopped" if react is None else ms_text(react),
                          f"{p['forwarded']:,} of {p['packets']:,}"]
            windows.append([name, ph["name"], *cells])
    table3 = {
        "title": "Prevention in the demo scenarios (blocking mode)",
        "note": "Attack packets delivered to their target, out of those the attacker sent. Benign packets and "
                "flows lost to a block or a rule are the cost. Peak lag is how far the single-core gateway fell "
                "behind the traffic at its worst. Packet totals differ slightly between detectors because an "
                "answer to a dropped request is never sent, and the detectors drop different requests.",
        "columns": ["Scenario", "Detector", "Attack packets sent", "Delivered", "Stopped", "Benign packets dropped",
                    "Benign flows hit", "Blocks", "Peak lag"],
        "text_columns": [0, 1], "rows": rows,
    }
    table4 = {
        "title": "Attack window per phase (blocking mode)",
        "note": "Reaction: from the phase's first attack packet to the gateway's first alert or dropped packet, "
                "including the gateway's processing lag. Delivered: attack packets of the phase that reached the "
                "target, of those sent. S2 to S4 use a new attacker host per phase. In S5 one host does "
                "everything, so once it is blocked the later phases are dropped on arrival.",
        "columns": ["Scenario", "Phase", "Rules: reaction", "Rules: delivered", "Mamba: reaction", "Mamba: delivered",
                    "Both: reaction", "Both: delivered"],
        "text_columns": [0, 1], "rows": windows,
    }
    # the flood scenario again without the load shedding of a block
    for det, ips, policy, label in (("spiky", False, "monitor", "Spiking Mamba, alert only"),
                                    ("spiky", True, "decide_once", "Spiking Mamba, blocking, decide once per flow")):
        b.run("S3", det, ips=ips, policy=policy)
        s = b.runs[-1]
        load_rows.append([label, s["packets"], s["inspected"], pct(s["inspected"], s["packets"]),
                          ms_text(s["max_lag_ms"]), s["attack_packets_forwarded"]])
    table5 = {
        "title": "Gateway load under the flood scenario (S3)",
        "note": "The model reads one packet in a few milliseconds, the floods send thousands per second. In "
                "blocking mode the filter installed by the first alert sheds the flood before inspection. In "
                "alert-only mode nothing sheds it and the gateway falls behind: detection on a flood needs the "
                "block (or sampling) to stay real-time.",
        "columns": ["Configuration", "Packets", "Inspected by the model", "Share inspected", "Peak lag",
                    "Attack packets delivered"],
        "text_columns": [0], "rows": load_rows,
    }
    return [table3, table4, table5]


# ---- 3. cost -------------------------------------------------------------------------------------------------
def cpu_name() -> str:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except (ImportError, OSError):
        return platform.processor() or platform.machine()


def cost(b: Bench, slow_core: int | None) -> list[dict]:
    import os

    import torch

    rows = []
    n_params = sum(p.numel() for p in b.model.parameters())
    rows.append(["Model parameters", f"{n_params:,}", "counted from the checkpoint"])
    rows.append(["Weights", f"{n_params * 4 / 1e6:.2f} MB as float32, {n_params / 1e6:.2f} MB as int8",
                 "parameters x bytes per weight; the checkpoint file is "
                 f"{CHECKPOINT.stat().st_size / 1e6:.1f} MB with training state"])
    timing = {}
    for label, core in (("fast core", b.core), ("slow core", slow_core)):
        if core is None:
            continue
        r, _ = b.run("S1", "spiky", ips=False, core=core, meter_every=0)
        t = r.ms[r.read]
        timing[label] = float(np.median(t))
        rows.append([f"Time per inspected packet, {label} (CPU {core})",
                     f"median {np.median(t):.2f} ms, 95th percentile {np.percentile(t, 95):.2f} ms",
                     f"S1, {len(t):,} packets, one pinned thread, PyTorch float32, energy metering off"])
        rows.append([f"Sustained throughput, {label}", f"{1000 / np.median(t):.0f} packets/s",
                     "1 / median time: packets a single core inspects per second"])
    r, _ = b.run("S1", "rules", ips=False)
    rows.append(["Time per packet, rule engine", f"median {np.median(r.ms) * 1e3:.0f} microseconds",
                 "S1, same core (Python, no model)"])
    sc = b.scenario("S1")
    pps = len(sc.packets) / sc.duration
    per_s = np.bincount(np.array([int(sp.rec.ts) for sp in sc.packets]))
    rows.append(["Normal traffic of the simulated network", f"{pps:.0f} packets/s on average, {per_s.max()} at peak",
                 "S1: ten sensors, the edge server and the router"])
    for label, t in timing.items():
        rows.append([f"Share of one {label} used by normal traffic", f"{100 * pps * t / 1e3:.0f} %",
                     "average packets/s x time per packet"])
    gw = Gateway(b.model, b.stats, b.class_names, shortcut=b.shortcut)
    state = gw.state_bytes
    gw.close()
    rows.append(["State kept per open flow", f"{state / 1e3:.1f} kB ({state:,} bytes, float32)",
                 "size of the model's per-flow state tensors"])
    for mb in (64, 256):
        rows.append([f"Flows that fit in {mb} MB of state", f"{int(mb * 1e6 / state):,}", "memory / state per flow"])
    for name, ips, mode in (("S1", False, "alert only"), ("S5", True, "blocking")):
        r, _ = b.run(name, "spiky", ips=ips)
        s = b.runs[-1]
        rows.append([f"Open flows at peak, {name}", f"{s['peak_flows']:,} ({s['peak_flows'] * state / 1e6:.1f} MB "
                     f"of state)", f"flow table size, {mode}"])
        if name == "S1":
            quiet = r
    try:
        import psutil

        rss = psutil.Process(os.getpid()).memory_info().rss
        rows.append(["Process memory of this prototype", f"{rss / 1e6:.0f} MB",
                     "Python + PyTorch runtime + the scenarios in memory; not a figure for a gateway build"])
    except ImportError:
        pass
    r = quiet
    e = r.energy_nj[r.metered]
    spikes = r.spike_rate[r.read]
    rows.append(["Energy per inspected packet (estimate)", f"{e.mean():.1f} nJ",
                 "operation counts x 45 nm energy per operation, INT8 convention (spiky.energy); not measured"])
    rows.append(["Spiking activity", f"{100 * spikes.mean():.1f} % of neurons fire per packet",
                 "mean output spike rate of the spiking layers"])
    n_flows = len(r.flows)
    rows.append(["Packets inspected per flow, normal traffic", f"{r.read.sum() / n_flows:.1f} on average",
                 "S1; at most the first 64 packets of a flow are read"])
    rows.append(["Energy per flow, normal traffic (estimate)", f"{e.mean() * r.read.sum() / n_flows:.0f} nJ",
                 "energy per packet x packets inspected per flow"])
    rows.append(["Measured on", f"{cpu_name()}, PyTorch {torch.__version__}, {platform.system()} "
                 f"{platform.release()}", "one thread; a laptop core, not a gateway SoC"])
    return [{
        "title": "Cost of running the detector on a gateway",
        "note": "Time and memory are measured on this machine with the float32 PyTorch model, one thread pinned "
                "to one core. A gateway SoC core is slower than either core here; the slow core is the closer "
                "stand-in. Energy is an estimate from operation counts.",
        "columns": ["Quantity", "Value", "How it was obtained"], "text_columns": [0, 1, 2], "rows": rows,
    }]


# ---- 4. evasion ----------------------------------------------------------------------------------------------
def evasion(b: Bench) -> list[dict]:
    names = b.class_names
    plan = [
        ("Vulnerability_scanner", "ua"), ("SQL_injection", "ua"), ("Password", "ua"), ("XSS", "ua"),
        ("Uploading", "ua"),
        ("Port_Scanning", "slow"), ("Password", "slow"), ("DDoS_HTTP", "slow"),
        ("SQL_injection", "stretch"), ("Password", "stretch"), ("Vulnerability_scanner", "stretch"),
        ("DDoS_HTTP", "stretch"),
    ]
    what = {"ua": "Tool hides its User-Agent (same length)", "slow": "Slow and low: connections 20x further apart",
            "stretch": "Each connection 10x slower"}
    base: dict[str, tuple] = {}
    rows = []

    def detected(sc, cls):
        """flow id -> detected, for the class's test flows: (by the model, by the rules)"""
        rs, _ = b.run(sc, "spiky", ips=False)
        rr, _ = b.run(sc, "rules", ips=False)
        ids = [f for f, fr in rs.flows.items() if fr["label"] == cls and fr["test"]]
        return ({f: rs.flows[f]["spiky_at"] is not None for f in ids},
                {f: rr.flows[f]["rules_at"] is not None for f in ids})

    for c, kind in plan:
        sc = b.scenario(f"E_{c}")
        cls = names.index(c)
        if c not in base:
            base[c] = detected(sc, cls)
        if kind == "ua":
            changed, n_changed = perturb.rewrite_user_agent(sc)
            detail = f"{n_changed:,} requests rewritten"
        elif kind == "slow":
            changed, detail = perturb.slow_and_low(sc, 20.0), "timing inside each flow unchanged"
        else:
            changed, detail = perturb.stretch_flows(sc, 10.0), "packet contents unchanged"
        s1, r1 = detected(changed, cls)
        s0, r0 = base[c]
        ids = list(s1)                             # the same flows before and after
        n = len(ids)
        if len(s0) > n:
            detail += f"; {len(s0) - n:,} flows left out (no longer separable by 5-tuple)"
        rows.append([LABEL[c], what[kind], n, pct(sum(r0[f] for f in ids), n), pct(sum(r1.values()), n),
                     pct(sum(s0[f] for f in ids), n), pct(sum(s1.values()), n), detail])
    return [{
        "title": "Evasion: the same attacks, changed to slip past each detector (alert-only mode, test flows)",
        "note": "Detection rate before and after the change. The first two changes aim at the rules (signatures, "
                "rate thresholds); the third aims at the model's timing features. Only changes that keep every "
                "recorded packet's length are possible in a replay, so payload re-encoding is not covered.",
        "columns": ["Attack class", "Change made by the attacker", "Test flows", "Rules: before", "Rules: after",
                    "Mamba: before", "Mamba: after", "Note"],
        "text_columns": [0, 1, 7], "rows": rows,
    }]


# ---- output --------------------------------------------------------------------------------------------------
def to_markdown(doc: dict) -> str:
    out = ["# Simulated gateway: evaluation results", "", doc["note"], ""]
    for t in doc["tables"]:
        out += [f"## {t['title']}", "", t["note"], ""]
        text = set(t.get("text_columns", [0]))
        out.append("| " + " | ".join(t["columns"]) + " |")
        out.append("|" + "|".join(" :-- " if i in text else " --: " for i in range(len(t["columns"]))) + "|")
        for row in t["rows"]:
            out.append("| " + " | ".join(f"{c:,}" if isinstance(c, int) else str(c) for c in row) + " |")
        out.append("")
    out += ["## Rule identifiers", "", "| Rule | Meaning | Category |", "| :-- | :-- | :-- |"]
    out += [f"| {k} | {name} | {cat} |" for k, (name, cat) in RULES.items()]
    return "\n".join(out) + "\n"


PARTS = ("detection", "prevention", "cost", "evasion")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=PARTS, action="append", help="run only this part (may be repeated)")
    ap.add_argument("--core", type=int, default=0, help="CPU core the gateway runs on (-1: do not pin)")
    ap.add_argument("--slow-core", type=int, default=-1,
                    help="a second, slower core to time as well (an efficiency core), -1: none")
    a = ap.parse_args(argv)
    parts = a.only or list(PARTS)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = RESULTS_DIR / "summary.json"
    old = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {"parts": {}}
    b = Bench(None if a.core < 0 else a.core)
    t0 = time.time()
    done = dict(old.get("parts", {}))
    for part in parts:
        print(f"[evaluate] {part}", flush=True)
        b.part = part
        if part == "detection":
            done[part] = detection(b)
        elif part == "prevention":
            done[part] = prevention(b)
        elif part == "cost":
            done[part] = cost(b, None if a.slow_core < 0 else a.slow_core)
        else:
            done[part] = evasion(b)
        write(done, summary_path)          # after every part: a later failure keeps what is finished
    runs_path = RESULTS_DIR / "runs.json"
    runs = json.loads(runs_path.read_text(encoding="utf-8")) if runs_path.exists() else []
    runs = [r for r in runs if r.get("part") not in parts]           # a part that ran again replaces its runs
    runs_path.write_text(json.dumps(runs + b.runs, indent=1), encoding="utf-8", newline="\n")
    print(f"[evaluate] wrote {RESULTS_DIR / 'results.md'} ({time.time() - t0:.0f} s)")


def write(done: dict, summary_path) -> None:
    doc = {
        "note": f"Replay of recorded Edge-IIoTset traffic through the simulated gateway (Stage 2 Spiking Mamba "
                f"student, tau = {TAU:g}, one CPU core). Produced by `python -m simulation.evaluate` on "
                f"{time.strftime('%Y-%m-%d')}.",
        "tables": [t for part in PARTS for t in done.get(part, [])],
        "parts": done,
    }
    summary_path.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
    (RESULTS_DIR / "results.md").write_text(to_markdown(doc), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
