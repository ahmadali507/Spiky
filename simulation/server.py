"""Live dashboard: replay a scenario in real time and stream what the gateway does to a browser page.

    python -m simulation.server            # then open http://127.0.0.1:8765

Standard library only: one HTTP server, one replay thread, Server-Sent Events to the page.

    GET  /                  the dashboard (simulation/dashboard/index.html)
    GET  /api/scenarios     the built scenarios and the network's devices
    POST /api/start         {"scenario": "S2", "detector": "spiky|rules|both", "ips": true, "speed": 1,
                             "policy": "monitor|decide_once"}
    POST /api/speed         {"speed": 2}
    POST /api/seek          {"t": 42.0}   jump straight to that scenario time; what is jumped over is left out
                                          (backward: a fresh run that begins there)
    POST /api/stop
    GET  /api/events        the event stream: "start", then a "tick" about every 100 ms, then "end"

The page draws ground truth (which packets are attack traffic) next to the gateway's decisions. The
gateway itself never sees ground truth; `simulation.replay` keeps the two apart.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from simulation import network
from simulation.gateway import TAU, Gateway, load_student
from simulation.paths import SCENARIO_DIR, SIM
from simulation.replay import DETECTORS, PhaseTracker, Pipeline, replay, summarise
from simulation.scenario import Scenario, load

DASHBOARD = SIM / "dashboard"
TICK_S = 0.1
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".json": "application/json"}


class Hub:
    """Fan-out of events to every connected page, with the last "start" replayed to late joiners."""

    def __init__(self):
        self.subs: list[queue.Queue] = []
        self.lock = threading.Lock()
        self.last_start: dict | None = None

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=2000)
        with self.lock:
            self.subs.append(q)
            if self.last_start:
                q.put(self.last_start)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self.lock:
            if q in self.subs:
                self.subs.remove(q)

    def publish(self, event: dict) -> None:
        if event.get("type") == "start":
            self.last_start = event
        with self.lock:
            for q in self.subs:
                try:
                    q.put_nowait(event)
                except queue.Full:
                    pass                        # a page that stopped reading: drop its events, not the run


class Simulation:
    """The server's state: the loaded model, the scenario cache and the current run."""

    def __init__(self):
        self.hub = Hub()
        self.model, self.stats, self.class_names, self.shortcut = load_student()
        self.scenarios: dict[str, Scenario] = {}
        self.thread: threading.Thread | None = None
        self.stop_flag = threading.Event()
        self.speed = 1.0
        self.core: int | None = 0
        self.params: tuple | None = None      # (scenario, detector, ips, policy) of the last run
        self.seek_to: float | None = None     # scenario time the current run is skipping ahead to
        self.now_ts = 0.0                     # scenario time the current run has reached
        self.lock = threading.Lock()
        try:
            import psutil

            self.proc = psutil.Process(os.getpid())
        except ImportError:
            self.proc = None

    # ---- catalogue ---------------------------------------------------------------------------------------
    def catalogue(self) -> dict:
        index = SCENARIO_DIR / "index.json"
        known = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
        items = [{"name": n, **known.get(n, {})} for n in sorted(p.name[:-8] for p in SCENARIO_DIR.glob("*.json.gz"))]
        return {"scenarios": items, "class_names": self.class_names, "tau": TAU,
                "devices": [vars(d) for d in network.DEVICES.values()]}

    def scenario(self, name: str) -> Scenario:
        if name not in self.scenarios:
            self.scenarios[name] = load(SCENARIO_DIR / f"{name}.json.gz")
        return self.scenarios[name]

    # ---- one run -----------------------------------------------------------------------------------------
    def start(self, name: str, detector: str, ips: bool, speed: float, policy: str) -> None:
        assert detector in DETECTORS and policy in ("monitor", "decide_once")
        self.scenario(name)                       # an unknown scenario fails here, not in the thread
        with self.lock:
            self.speed = min(max(float(speed), 0.05), 50.0)
            self._launch((name, detector, ips, policy), None)

    def _launch(self, params: tuple, seek_to: float | None) -> None:
        self.stop()
        self.params, self.seek_to, self.now_ts = params, seek_to, 0.0
        self.stop_flag = threading.Event()
        self.thread = threading.Thread(target=self._run, args=(*params, self.stop_flag), daemon=True)
        self.thread.start()

    def seek(self, t: float) -> None:
        """Jump straight to scenario time `t`. A jump forward leaves out the packets in between and keeps the
        gateway's state; a jump backward is a fresh run (new gateway, scores at zero) that begins at `t`."""
        with self.lock:
            if self.params is None:
                raise ValueError("no run to move in: start a scenario first")
            t = min(max(float(t), 0.0), self.scenario(self.params[0]).duration)
            if self.thread and self.thread.is_alive() and t >= self.now_ts:
                self.seek_to = t
            else:
                self._launch(self.params, t if t > 0 else None)

    def stop(self) -> None:
        if self.thread and self.thread.is_alive():
            self.stop_flag.set()
            self.thread.join(timeout=10)

    def _run(self, name: str, detector: str, ips: bool, policy: str, stop_flag: threading.Event) -> None:
        sc = self.scenario(name)
        gateway = None
        if detector in ("spiky", "both"):
            gateway = Gateway(self.model, self.stats, self.class_names, shortcut=self.shortcut, ips=ips, policy=policy)
        pipe = Pipeline(detector, ips=ips, gateway=gateway)
        tracker = PhaseTracker(sc)
        phases = tracker.phases
        self.hub.publish({"type": "start", "scenario": name, "title": sc.title, "description": sc.description,
                          "duration": sc.duration, "packets": len(sc.packets), "flows": len(sc.flows),
                          "detector": detector, "ips": ips, "policy": policy, "phases": sc.phases,
                          "seek": self.seek_to,
                          "devices": sc.meta.get("devices", []), "tau": pipe.gateway.tau if pipe.gateway else None,
                          "state_bytes": pipe.gateway.state_bytes if pipe.gateway else 0})
        score = {"a_pk": 0, "a_fwd": 0, "b_pk": 0, "b_drop": 0, "a_fl": 0, "a_fl_flag": 0, "b_fl": 0,
                 "b_fl_flag": 0, "alerts_spiky": 0, "alerts_rules": 0, "energy_nj": 0.0, "read": 0, "packets": 0}
        tick = self._new_tick()
        last_flush = time.perf_counter()

        def flush(now_ts: float, lag_ms: float) -> None:
            nonlocal tick, last_flush
            lat = tick.pop("_lat")
            mlat = tick.pop("_mlat")
            nj, spk = tick.pop("_nj"), tick.pop("_spk")
            moves = tick.pop("_moves")
            gw = pipe.gateway
            target = self.seek_to
            tick.update({
                "type": "tick", "t": round(now_ts, 3), "moves": [[*k, v] for k, v in moves.items()],
                "seek": target if target is not None and now_ts < target else None,
                "gw": {"lat": round(float(np.median(lat)), 3) if lat else None,
                       "model": round(float(np.median(mlat)), 3) if mlat else None,
                       "lag": round(lag_ms, 1), "flows": len(gw.flows) if gw else 0,
                       "nj": round(float(np.mean(nj)), 2) if nj else None,
                       "spk": round(float(np.mean(spk)), 4) if spk else None,
                       "rss": round(self.proc.memory_info().rss / 1e6, 1) if self.proc else None,
                       "blocked": (sorted(gw.blocked_hosts) + sorted(gw.spoof_filters) if gw else [])
                       + (sorted(pipe.rules.blocked_hosts) if pipe.rules else [])},
                "score": dict(score), "phases": [{k: p[k] for k in ("t_first", "t_alert", "before", "packets",
                                                                    "forwarded")} for p in phases]})
            self.hub.publish(tick)
            tick = self._new_tick()
            last_flush = time.perf_counter()

        def on_packet(i, sp, o, lag_ms, fr):
            r = sp.rec
            self.now_ts = r.ts
            if o.by == "replay":                  # an answer to a dropped request: never sent, nothing to draw
                return
            attack = sp.label != 0
            drop = o.action == "drop"
            if self.seek_to is None or r.ts >= self.seek_to:      # packets skipped over are not drawn
                key = (network.source_device(r), network.device_of(r.dst), int(attack), int(drop))
                tick["_moves"][key] = tick["_moves"].get(key, 0) + 1
            tick["n"] += 1
            tick["drop"] += drop
            score["packets"] += 1
            if attack:
                score["a_pk"] += 1
                score["a_fwd"] += not drop
            else:
                score["b_pk"] += 1
                score["b_drop"] += drop
            if fr["n"] == 1:
                score["a_fl" if attack else "b_fl"] += 1
            v = o.spiky
            if v is not None and v.t >= 0:
                tick["read"] += 1
                tick["_spk"].append(v.spike_rate)
                if v.metered:                     # energy is metered on a sample; those packets are not timed
                    tick["_nj"].append(v.energy_nj)
                    score["energy_nj"] += v.energy_nj
                    score["read"] += 1
                else:
                    tick["_lat"].append(o.ms)
                    tick["_mlat"].append(v.model_ms)
            elif v is None:
                tick["_lat"].append(o.ms)
            if tracker.update(sp, o, lag_ms) and not fr.get("_flagged"):
                fr["_flagged"] = True
                score["a_fl_flag" if attack else "b_fl_flag"] += 1
            for a in o.alerts:
                score["alerts_spiky" if a["det"] == "spiky" else "alerts_rules"] += 1
                tick["alerts"].append({**a, "ts": round(r.ts, 3), "truth": sp.label, "lag": round(lag_ms, 1),
                                       "proto": r.proto, "dport": r.dport, "sport": r.sport})
            if o.block:
                tick["blocks"].append({**o.block, "ts": round(r.ts, 3), "truth": sp.label})
            if time.perf_counter() - last_flush >= TICK_S:
                flush(r.ts, lag_ms)

        result = replay(sc, pipe, realtime=True, speed=lambda: self.speed, on_packet=on_packet,
                        stop=stop_flag.is_set, core=self.core, seek=lambda: self.seek_to)
        flush(result.ts[-1] if len(result.ts) else 0.0, float(result.lag_ms[-1]) if len(result.lag_ms) else 0.0)
        pipe.close()
        summary = summarise(sc, result)
        summary["packets"] = score["packets"]          # packets jumped over were not played
        summary["energy_uj_total"] = round(float(result.energy_nj.sum()) / 1e3, 2)
        self.hub.publish({"type": "end", "stopped": stop_flag.is_set(), "summary": summary})

    @staticmethod
    def _new_tick() -> dict:
        return {"n": 0, "read": 0, "drop": 0, "alerts": [], "blocks": [], "_lat": [], "_mlat": [], "_nj": [],
                "_spk": [], "_moves": {}}


def make_handler(sim: Simulation):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):       # quiet: the terminal is for the replay
            pass

        def _json(self, obj, code: int = 200) -> None:
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}") if n else {}

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/scenarios":
                return self._json(sim.catalogue())
            if path == "/api/events":
                return self._events()
            name = "index.html" if path in ("/", "") else path.lstrip("/")
            file = (DASHBOARD / name).resolve()
            if DASHBOARD.resolve() not in file.parents or not file.is_file():
                return self._json({"error": "not found"}, 404)
            body = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", MIME.get(file.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            try:
                req = self._body()
                if self.path == "/api/start":
                    sim.start(str(req["scenario"]), str(req.get("detector", "spiky")), bool(req.get("ips", True)),
                              float(req.get("speed", 1.0)), str(req.get("policy", "monitor")))
                elif self.path == "/api/speed":
                    sim.speed = min(max(float(req["speed"]), 0.05), 50.0)
                elif self.path == "/api/seek":
                    sim.seek(float(req["t"]))
                elif self.path == "/api/stop":
                    sim.stop()
                else:
                    return self._json({"error": "not found"}, 404)
                self._json({"ok": True})
            except (KeyError, ValueError, AssertionError, FileNotFoundError) as e:
                self._json({"error": f"{type(e).__name__}: {e}"}, 400)

        def _events(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            q = sim.hub.subscribe()
            try:
                while True:
                    try:
                        ev = q.get(timeout=10)
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
                    except queue.Empty:
                        self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                sim.hub.unsubscribe(q)

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False       # on Windows, reuse would let a second server share the port silently

    def handle_error(self, request, client_address):
        import sys

        if not isinstance(sys.exc_info()[1], ConnectionError):      # a page that went away is not an error
            super().handle_error(request, client_address)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--core", type=int, default=0, help="CPU core the gateway thread is pinned to (-1: do not pin)")
    a = ap.parse_args(argv)
    if not list(Path(SCENARIO_DIR).glob("*.json.gz")):
        raise SystemExit(f"no scenarios in {SCENARIO_DIR}: run `python -m simulation.scenarios.build` first")
    sim = Simulation()
    sim.core = None if a.core < 0 else a.core
    srv = Server((a.host, a.port), make_handler(sim))
    print(f"[server] dashboard at http://{a.host}:{a.port}  (Ctrl+C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sim.stop()
        srv.server_close()


if __name__ == "__main__":
    main()
