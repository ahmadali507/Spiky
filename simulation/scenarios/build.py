"""Build the scenario files from the raw Edge-IIoTset captures.

    python -m simulation.scenarios.build                 # every scenario (needs the index: see index.py)
    python -m simulation.scenarios.build S2 E_XSS        # only these

Two families:

* **S1 to S5**, the demo scenarios: about one to two minutes of an IoT network at work, with attacks
  starting at known times. These are what the dashboard replays.
* **E_<class>**, the evaluation sets: one per attack class plus `E_Normal`, sized to hold as many
  test-split flows of the class as the capture's test region gives. The report tables come from these.

How a scenario is made (all of it deterministic):

1. Every component is one capture and one or more time windows inside the capture's **test region**,
   the part of the capture from the first appearance of a test-split sequence to its end. All labelled
   flows that start in a window are replayed, whichever split their sequence belongs to: a flood repeats
   a handful of sequences millions of times, so a real window of it is mostly repeats of sequences that
   were also seen in training. Every flow keeps its split, and results are reported on the test flows.
2. Timing inside a flow is exactly the capture's. Between flows, the capture's spacing is kept; a
   component may cap idle gaps (`gap_cap`) so that a slow attack fits a demo. Benign traffic is thinned
   per connection (`keep`) to the load a scenario asks for, never re-timed.
3. Addresses are mapped onto the simulated network (`simulation.network`). The model's input does not
   contain addresses, so it is unchanged.
4. The merged timeline is checked with the training pipeline's flow builder: every scenario flow must
   come out as exactly one flow again. Flows that would merge with another (same 5-tuple) are left out.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from simulation import network
from simulation.paths import DATA_ROOT, INDEX_CACHE, NORMALIZATION, SCENARIO_DIR, find_pcaps
from simulation.scenario import Scenario, SimPacket, payload_of, save
from simulation.scenarios.index import SKIP_CLASSES, FlowIndex, capture_info, key_fingerprint
from spiky.data.flows.builder import IDLE_TIMEOUT_S, FlowBuilder
from spiky.data.labels.edge_iiotset import FINE_CLASSES, class_of_capture
from spiky.data.pcap.reader import PROTO_ARP, capture_integrity, to_record

SPLIT_NAME = {0: "train", 1: "val", 2: "test"}
TAIL_S = 5.0            # packets of a chosen flow are kept up to this long after its window ends

CAPTURE = {             # short names for the captures
    "temp": "Temperature_and_Humidity.pcap", "distance": "Distance.pcap", "flame": "Flame_Sensor.pcap",
    "heart": "Heart_Rate.pcap", "ir": "IR_Receiver.pcap", "ph": "phValue.pcap", "soil": "Soil_Moisture.pcap",
    "sound": "Sound_Sensor.pcap", "water": "Water_Level.pcap", "modbus": "Modbus.pcap",
    "DDoS_UDP": "DDoS UDP Flood Attacks.pcap", "DDoS_ICMP": "DDoS ICMP Flood Attacks.pcap",
    "DDoS_TCP": "DDoS TCP SYN Flood Attacks.pcap", "DDoS_HTTP": "DDoS HTTP Flood Attacks.pcap",
    "Port_Scanning": "Port Scanning attack.pcap", "OS_Fingerprinting": "OS Fingerprinting attack.pcap",
    "Vulnerability_scanner": "Vulnerability scanner attack.pcap", "SQL_injection": "SQL injection attack.pcap",
    "XSS": "XSS attacks.pcap", "Uploading": "Uploading attack.pcap", "Password": "Password attacks.pcap",
    "Backdoor": "Backdoor_attack.pcap", "Ransomware": "Ransomware attack.pcap",
}
SENSORS = ("temp", "distance", "flame", "heart", "ir", "ph", "soil", "sound", "water", "modbus")
ATTACK_TITLES = {
    "DDoS_UDP": "UDP flood", "DDoS_ICMP": "ICMP flood", "DDoS_TCP": "TCP SYN flood", "DDoS_HTTP": "HTTP flood",
    "Port_Scanning": "Port scan", "OS_Fingerprinting": "OS fingerprinting",
    "Vulnerability_scanner": "Vulnerability scan", "SQL_injection": "SQL injection", "XSS": "Cross-site scripting",
    "Uploading": "Malicious upload",
    "Password": "Password brute force", "Backdoor": "Backdoor", "Ransomware": "Ransomware",
}


@dataclass
class Component:
    """One capture's contribution to a scenario."""

    source: str                       # key of CAPTURE
    at: float                         # scenario time at which it starts
    dur: float | None = None          # seconds of capture time per window (None: the whole test region)
    windows: int = 1                  # number of windows; more than one: the densest in test flows, replayed in turn
    where: str = "densest"            # "densest" (most test flows) or "start" (the start of the test region)
    keep: float = 1.0                 # fraction of connections kept (benign thinning)
    pps: float | None = None          # instead of `keep`: thin to about this many packets per second
    gap_cap: float | None = None      # cap on the idle time between consecutive flow starts
    pause: float = 2.0                # scenario time between two windows
    attacker: int = 0                 # which attacker host sends it (0, 1, 2, ...)
    max_flow_packets: int | None = None   # cut every flow after this many packets (a prefix of the real flow)
    title: str = ""


@dataclass
class Spec:
    name: str
    title: str
    description: str
    components: list[Component]
    family: str = "demo"              # demo | eval
    notes: list[str] = field(default_factory=list)


def background(at: float, dur: float, pps_each: float, sensors=SENSORS) -> list[Component]:
    """Benign traffic of the sensors, each thinned to about `pps_each` packets per second."""
    # the Modbus capture is a few polling sessions of thousands of packets: each is cut after 150 packets
    # (the model reads the first 64 of a flow), so that it does not crowd out the other devices
    return [Component(s, at=at, dur=dur, pps=pps_each, where="densest",
                      max_flow_packets=150 if s == "modbus" else None) for s in sensors]


def specs() -> dict[str, Spec]:
    A = lambda src, at, **kw: Component(src, at=at, title=ATTACK_TITLES[src], **kw)   # noqa: E731
    out = [
        Spec("S1", "Normal operation",
             "Ten IoT devices publish to the edge server over MQTT and Modbus. No attack. What a quiet network "
             "costs the gateway, and whether it raises any alarm.",
             background(0, 75, 5.0)),
        Spec("S2", "Reconnaissance",
             "An attacker inside the LAN maps the edge server: a port scan, OS fingerprinting, then a "
             "vulnerability scan of its web interface.",
             background(0, 90, 3.0)
             + [A("Port_Scanning", 10, dur=28, attacker=0),
                A("OS_Fingerprinting", 42, dur=None, gap_cap=0.6, attacker=1),
                A("Vulnerability_scanner", 64, dur=22, attacker=2)]),
        Spec("S3", "Denial of service",
             "Four compromised hosts flood the edge server in turn: TCP SYN, UDP and ICMP floods with forged "
             "source addresses, then an HTTP request flood.",
             background(0, 80, 3.0)
             + [A("DDoS_TCP", 10, dur=2.0, attacker=0),
                A("DDoS_UDP", 26, dur=1.5, attacker=1),
                A("DDoS_ICMP", 42, dur=1.5, attacker=2),
                A("DDoS_HTTP", 56, dur=15, where="start", attacker=3)]),
        Spec("S4", "Application attacks",
             "Attacks on the edge server's web application: SQL injection, cross-site scripting, a malicious "
             "upload and a password brute force.",
             background(0, 92, 3.0)
             + [A("SQL_injection", 8, dur=15, attacker=0),
                A("XSS", 28, dur=60, gap_cap=0.4, attacker=1),
                A("Uploading", 52, dur=15, attacker=2),
                A("Password", 72, dur=18, attacker=3)]),
        Spec("S5", "Mixed day (kill chain)",
             "One attacker works through a whole intrusion: scan, vulnerability scan, password brute force, "
             "upload of a web shell, backdoor, ransomware, and finally a flood.",
             background(0, 120, 3.5)
             + [A("Port_Scanning", 6, dur=14),
                A("Vulnerability_scanner", 22, dur=11),
                A("Password", 36, dur=12),
                A("Uploading", 51, dur=9),
                A("Backdoor", 63, dur=None, gap_cap=0.12),
                A("Ransomware", 83, dur=None, gap_cap=0.14),
                A("DDoS_TCP", 99, dur=1.5),
                A("DDoS_HTTP", 104, dur=10, where="start")]),
        Spec("E_Normal", "Evaluation: benign traffic",
             "Benign traffic of all ten devices, for the false-alarm rate.", background(0, 120, 9.0), family="eval"),
    ]
    light = lambda dur: background(0, dur, 1.2, sensors=("temp", "heart", "modbus", "water"))   # noqa: E731
    E = lambda src, bg, **kw: Spec(f"E_{src}", f"Evaluation: {ATTACK_TITLES[src]}",                    # noqa: E731
                                   f"Test region of the {ATTACK_TITLES[src]} capture.",
                                   light(bg) + [A(src, 5, **kw)], family="eval")
    out += [
        E("DDoS_TCP", 30, dur=1.0, windows=5),
        E("DDoS_UDP", 30, dur=1.0, windows=3),
        E("DDoS_ICMP", 30, dur=1.0, windows=3),
        E("DDoS_HTTP", 45, dur=30, where="start"),
        E("Port_Scanning", 120, dur=None, gap_cap=1.0),
        E("OS_Fingerprinting", 60, dur=None, gap_cap=2.0),
        E("Vulnerability_scanner", 75, dur=60),
        E("SQL_injection", 85, dur=None),
        E("XSS", 120, dur=None, gap_cap=2.0),
        E("Uploading", 120, dur=None),
        E("Password", 75, dur=60),
        E("Backdoor", 120, dur=None, gap_cap=1.0),
        E("Ransomware", 120, dur=None, gap_cap=1.0),
    ]
    return {s.name: s for s in out}


# ---- pass 2: the flows of a capture window ------------------------------------------------------------------
_MICRO_MAGIC = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}
_OFFSET_STEP = 2048


def _offset_index(path: Path) -> tuple[np.ndarray, np.ndarray, str, int]:
    """Sparse (timestamp, file offset) index of a classic microsecond pcap, cached, so that a window in a
    300 MB capture is reached by a seek. Returns (ts, offsets, byte order, link type)."""
    import struct

    cache = INDEX_CACHE / (path.stem.replace(" ", "_") + ".offsets.npz")
    with open(path, "rb") as f:
        endian = _MICRO_MAGIC[f.read(4)]
        f.seek(20)
        link = struct.unpack(endian + "I", f.read(4))[0]
        size = path.stat().st_size
        if cache.exists():
            with np.load(cache) as z:
                if int(z["size"]) == size:
                    return z["ts"], z["off"], endian, link
        rec = struct.Struct(endian + "IIII")
        ts_l, off_l, pos, n = [], [], 24, 0
        while pos + 16 <= size:
            f.seek(pos)
            sec, usec, incl, _orig = rec.unpack(f.read(16))
            if incl > 0x40000 or pos + 16 + incl > size:      # a cut or damaged tail: stop where the build stopped
                break
            if n % _OFFSET_STEP == 0:
                ts_l.append(sec + usec / 1e6)
                off_l.append(pos)
            pos += 16 + incl
            n += 1
    ts, off = np.array(ts_l, np.float64), np.array(off_l, np.int64)
    INDEX_CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(cache, ts=ts, off=off, size=np.int64(size), end=np.int64(pos))
    return ts, off, endian, link


def _records(path: Path, t0: float, t1: float):
    """Parsed packets of a capture with t0 <= ts <= t1, in file order. Timestamps are computed exactly as
    dpkt computes them (seconds + microseconds / 1e6), because a flow is matched to the index by its start."""
    import struct

    with open(path, "rb") as f:
        magic = f.read(4)
    if magic not in _MICRO_MAGIC:                             # pcapng or nanosecond pcap: the slow, general reader
        from spiky.data.pcap.reader import iter_packets

        complete, n_records, _ = capture_integrity(path)
        for rec in iter_packets(path, max_records=None if complete else n_records):
            if rec.ts > t1:
                break
            if rec.ts >= t0:
                yield rec
        return
    ts_idx, off_idx, endian, link = _offset_index(path)
    with np.load(INDEX_CACHE / (path.stem.replace(" ", "_") + ".offsets.npz")) as z:
        end = int(z["end"])
    # captures are in time order up to small jitter: start one index step early to be safe
    k = max(int(np.searchsorted(ts_idx, t0, side="right")) - 2, 0)
    hdr = struct.Struct(endian + "IIII")
    with open(path, "rb") as f:
        pos = int(off_idx[k]) if len(off_idx) else 24
        f.seek(pos)
        while pos < end:
            sec, usec, incl, _orig = hdr.unpack(f.read(16))
            buf = f.read(incl)
            pos += 16 + incl
            ts = sec + usec / 1e6
            if ts < t0:
                continue
            if ts > t1 + 1.0:
                break
            if ts <= t1:
                rec = to_record(ts, buf, link)
                if rec is not None:
                    yield rec


def extract(path: Path, windows: list[tuple[float, float]], wanted: dict[tuple[int, float], int],
            observe=None):
    """Flows of `path` that start inside `windows` and are in `wanted` {(key fingerprint, start): index row}.

    Returns [(index row, window number, [PacketRecord, ...])]. A flow that was already open when the
    reading starts comes out of the flow builder with a later start than in the index, matches nothing in
    `wanted` and is dropped, so only complete flows (from their first packet) are returned."""
    cap = capture_info(path)
    out = []
    t0, t1 = min(w[0] for w in windows), max(w[1] for w in windows) + TAIL_S
    fb = FlowBuilder(cap.name, l_max=10**9, idle_s=IDLE_TIMEOUT_S)      # keep every packet of a chosen flow

    def consume(flows):
        for flow in flows:
            row = wanted.get((key_fingerprint(flow.key), flow.start_ts))
            if row is None:                    # not in the index (unlabelled), not chosen, or a flow cut at t0
                continue
            w = next((i for i, (a, b) in enumerate(windows) if a <= flow.start_ts <= b), None)
            if w is not None:
                out.append((row, w, [p for p in flow.packets if p.ts <= windows[w][1] + TAIL_S]))

    for rec in _records(path, t0, t1):
        if observe is not None:
            observe(rec)                       # every packet of the window says who serves what
        consume(fb.add(rec))
    consume(fb.flush())
    if len(out) != len(wanted):
        raise RuntimeError(f"{path.name}: {len(wanted)} flows chosen from the index, {len(out)} found in the capture")
    return out


# ---- choosing windows ---------------------------------------------------------------------------------------
def choose_windows(idx: FlowIndex, capture: str, c: Component) -> tuple[list[tuple[float, float]], np.ndarray]:
    """Windows in capture time, and the index rows of the capture (sorted by start)."""
    rows = idx.of_capture(capture)
    rows = rows[np.argsort(idx.start_ts[rows], kind="stable")]
    st, te = idx.start_ts[rows], idx.is_test[rows]
    if not te.any():
        raise SystemExit(f"{capture}: no test-split flows in the index")
    T, end = float(st[np.argmax(te)]), float(st[-1])
    if c.dur is None:
        return [(T, end)], rows
    tt = st[te]
    if c.where == "start":
        return [(T, min(T + c.dur, end))], rows
    # densest: windows that start at a test flow, ranked by the number of test flows inside; no overlaps
    count = np.searchsorted(tt, tt + c.dur, side="right") - np.arange(len(tt))
    order = np.lexsort((tt, -count))                  # most test flows first; ties: the earliest
    chosen: list[tuple[float, float]] = []
    for j in order:
        a = float(tt[j]) - 1e-6
        b = min(a + c.dur, end)
        if all(b < x or a > y for x, y in chosen):
            chosen.append((a, b))
            if len(chosen) == c.windows:
                break
    return sorted(chosen), rows


# ---- building one scenario ----------------------------------------------------------------------------------
def build_scenario(spec: Spec, idx: FlowIndex, pcaps: dict[str, Path], class_names: list[str], log=print) -> Scenario:
    model_idx = {n: i for i, n in enumerate(class_names)}
    placed: list[tuple[float, int, object, bytes]] = []        # (scenario ts, flow id, record, payload)
    flows: dict[int, dict] = {}
    phases, comp_meta = [], []
    fid = 0
    for ci, c in enumerate(spec.components):
        capture = CAPTURE[c.source]
        windows, rows = choose_windows(idx, capture, c)
        st = idx.start_ts[rows]
        in_win = np.zeros(len(rows), bool)
        for a, b in windows:
            in_win |= (st >= a) & (st <= b)
        keep = c.keep
        if c.pps is not None:                                   # thin to a packet rate, per connection
            pk = float(np.minimum(idx.flow_len[rows][in_win], c.max_flow_packets or 400).sum())
            span = sum(b - a for a, b in windows)
            keep = min(1.0, c.pps * span / max(pk, 1.0))
        if keep < 1.0:
            # a connection (5-tuple) is kept or dropped as a whole: the choice depends on its key only
            u = (idx.key_fp[rows] * np.uint64(0x9E3779B97F4A7C15) >> np.uint64(40)).astype(np.float64) / float(1 << 24)
            in_win &= u < keep
        wanted = {(int(idx.key_fp[r]), float(idx.start_ts[r])): int(r) for r in rows[in_win]}
        amap = network.AddressMap(Path(capture).stem, attacker=c.attacker)
        got = extract(pcaps[capture], windows, wanted, observe=amap.observe)
        amap.finalize()
        got.sort(key=lambda g: (g[1], g[2][0].ts))
        if c.max_flow_packets:
            got = [(row, w, pk[: c.max_flow_packets]) for row, w, pk in got]
        # timeline: windows in turn; inside a window the capture's spacing, idle gaps capped if asked
        t_cursor, prev_start, prev_w, t_last = c.at, None, None, c.at
        n_test = 0
        for row, w, pk in got:
            start = pk[0].ts
            if prev_w is None:
                t_new = c.at + ((start - windows[w][0]) if c.gap_cap is None else 0.0)
            elif w != prev_w:
                t_new = t_last + c.pause
            else:
                gap = start - prev_start
                t_new = t_cursor + (gap if c.gap_cap is None else min(gap, c.gap_cap))
            t_cursor, prev_start, prev_w = t_new, start, w
            label = model_idx[FINE_CLASSES[int(idx.label[row])]]
            leaked = bool(idx.leaked[row])
            split = SPLIT_NAME[int(idx.split[row])] if not leaked else "train"   # also seen in an earlier split
            fid += 1
            flows[fid] = {"label": label, "split": split, "capture": capture, "component": ci}
            n_test += split == "test"
            for p in pk:
                ts = t_new + (p.ts - start)
                payload = payload_of(p)
                if p.proto != PROTO_ARP:                       # address fields only; l3 bytes stay as recorded
                    o_src, o_dst = p.src, p.dst
                    p.src, p.dst = amap.ip(o_src), amap.ip(o_dst)
                    p.src_mac, p.dst_mac = amap.mac(p.src_mac, p.src, o_src), amap.mac(p.dst_mac, p.dst, o_dst)
                placed.append((ts, fid, p, payload))
                t_last = max(t_last, ts)
        cls = class_of_capture(pcaps[capture])
        comp_meta.append({"source": c.source, "capture": capture, "class": cls, "at": c.at, "end": round(t_last, 3),
                          "flows": len(got), "test_flows": n_test, "keep": round(keep, 5), "gap_cap": c.gap_cap,
                          "windows": [[round(a, 3), round(b, 3)] for a, b in windows], "attacker": c.attacker})
        if cls != "Normal":
            phases.append({"name": c.title or cls, "class": model_idx[cls], "t0": round(c.at, 3),
                           "t1": round(t_last, 3), "attacker": network.attacker_ip(c.attacker)})
        log(f"  [{spec.name}] {c.source:22s} {len(got):6d} flows ({n_test} test), "
            f"{sum(len(pk) for _, _, pk in got):7d} packets, t = {c.at:g}..{t_last:.1f} s, keep {keep:.4f}")

    placed.sort(key=lambda x: x[0])
    packets = []
    for ts, f, p, payload in placed:
        p.ts = ts
        packets.append(SimPacket(p, payload, f, flows[f]["label"], flows[f]["split"] == "test"))
    packets, dropped = _consistent(packets, flows)
    if dropped:
        log(f"  [{spec.name}] {dropped} flows left out (their 5-tuple would merge with another flow on this timeline)")
    return Scenario(spec.name, spec.title, spec.description, class_names, packets, flows, phases,
                    meta={"family": spec.family, "components": comp_meta, "flows_left_out": dropped,
                          "devices": _devices(packets), "built": time.strftime("%Y-%m-%d %H:%M:%S")})


def _consistent(packets: list[SimPacket], flows: dict[int, dict]) -> tuple[list[SimPacket], int]:
    """Drop flows until the training pipeline's flow builder, run over the timeline, gives back exactly the
    scenario's flows (same packets, same order). The gateway cuts flows the same way, so this is what
    guarantees that a detector's flow is the flow the ground truth describes."""
    dropped = 0
    while True:
        bad: set[int] = set()
        fb = FlowBuilder("scenario", l_max=10**9, idle_s=IDLE_TIMEOUT_S)
        ident = {id(sp.rec): sp.flow for sp in packets}
        seen_first: set[int] = set()
        closed = []
        for sp in packets:
            closed += fb.add(sp.rec)
        closed += fb.flush()
        whole = {}
        for sp in packets:
            whole[sp.flow] = whole.get(sp.flow, 0) + 1
        for fl in closed:
            ids = {ident[id(p)] for p in fl.packets}
            if len(ids) > 1:                                       # two scenario flows merged: keep the first
                bad |= ids - {ident[id(fl.packets[0])]}
            f0 = ident[id(fl.packets[0])]
            if f0 in seen_first or len(fl.packets) != whole[f0]:   # one scenario flow split in two
                bad.add(f0)
            seen_first.add(f0)
        if not bad:
            return packets, dropped
        dropped += len(bad)
        packets = [sp for sp in packets if sp.flow not in bad]
        for f in bad:
            flows.pop(f, None)


def _devices(packets: list[SimPacket]) -> list[dict]:
    """Topology nodes that appear in the scenario, with their addresses."""
    seen: dict[str, set] = {}
    for sp in packets:
        for ip in (sp.rec.src, sp.rec.dst):
            seen.setdefault(network.device_of(ip), set()).add(ip)
        seen.setdefault(network.source_device(sp.rec), set())     # an interface that only sent forged sources
    out = []
    for dev_id, d in network.DEVICES.items():
        if dev_id in seen:
            out.append({"id": d.id, "name": d.name, "ip": d.ip, "kind": d.kind,
                        "addresses": max(1, len(seen[dev_id]))})
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="scenario names (default: all)")
    ap.add_argument("--data-root", default=str(DATA_ROOT))
    ap.add_argument("--out", default=str(SCENARIO_DIR))
    a = ap.parse_args(argv)
    pcaps = {n: p for n, p in find_pcaps(Path(a.data_root)).items() if class_of_capture(p) not in SKIP_CLASSES}
    files = {n: INDEX_CACHE / (p.stem.replace(" ", "_") + ".npz") for n, p in pcaps.items()}
    missing = [n for n, f in files.items() if not f.exists()]
    if missing:
        raise SystemExit(f"no index for {missing}: run `python -m simulation.scenarios.index` first")
    idx = FlowIndex(files)
    class_names = json.loads(NORMALIZATION.read_text(encoding="utf-8"))["fine_classes"]
    all_specs = specs()
    summary = {}
    for name in (a.names or list(all_specs)):
        spec = all_specs[name]
        t0 = time.time()
        sc = build_scenario(spec, idx, pcaps, class_names)
        path = save(sc, Path(a.out) / f"{name}.json.gz")
        s = sc.summary()
        summary[name] = s
        print(f"[build] {name} '{spec.title}': {s['packets']:,} packets, {s['flows']:,} flows, {s['duration_s']} s "
              f"-> {path.name} ({path.stat().st_size / 1e6:.2f} MB, {time.time() - t0:.0f} s)")
    index_path = Path(a.out) / "index.json"
    known = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    known.update(summary)
    index_path.write_text(json.dumps(known, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
