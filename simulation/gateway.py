"""The IoT gateway: the trained Spiking Mamba student running per packet on live flows.

What the gateway does with every packet that crosses it:

1. **Filter.** A packet that matches an installed block (a quarantined host, or the anti-spoofing filter
   on an interface) is dropped before any inference. This is the response half of the system (IPS mode).
2. **Flow table.** The packet's 5-tuple selects a flow. Flows are cut exactly as in the training data
   (`spiky.data.flows.builder`): bidirectional key, closed by FIN/RST or 120 s of silence; the model reads
   the first 64 packets. Each flow owns one fixed-size recurrent state, so memory is O(1) in flow length.
3. **Features.** The same code as the training pipeline (`packet_features`, `masked_bytes`,
   `apply_normalizer`), then the causal "relative" view of TTL and TCP window, in the stored float16
   precision. `OnlineFeatures` is checked against the offline pipeline in `tests/test_gateway.py`.
4. **One `model.step()`**, giving a class and a halting probability after this packet.
5. **Decision** (ADR 0012, "monitor" policy, tau chosen on validation): the first packet at which the
   model halts (`p_halt > tau`) on an attack class raises the alert. A benign halt does not stop the
   monitoring. `policy="decide_once"` makes the first halt of any class final instead, which stops
   reading benign flows early and saves their remaining inference.
6. **Response.** In IPS mode the alert installs a block: the offending host is quarantined; a forged
   (non-LAN) source that enters through a LAN interface gets an anti-spoofing filter on that interface.

The gateway never sees ground truth. Scoring happens in `simulation.replay`.
"""

from __future__ import annotations

import json
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import torch

from simulation import network
from simulation.paths import CHECKPOINT, NORMALIZATION
from spiky.data.contract import BYTES_PER_PACKET, HEADER_INDEX, L_MAX, N_HEADER, Packet, shortcut_indices
from spiky.data.flows.builder import FIN, IDLE_TIMEOUT_S, RST, flow_key
from spiky.data.flows.features import masked_bytes, packet_features
from spiky.data.normalize import apply_normalizer
from spiky.data.pcap.reader import PROTO_ARP, PROTO_TCP, PacketRecord
from spiky.energy.constants import energy_pj
from spiky.energy.counter import OpCounter

TAU = 0.95                 # alert threshold selected on validation for the Stage 2 student (report Section 6.6)
BENIGN = 0                 # class index of "Normal"
DIRECTION = HEADER_INDEX["direction"]
SHORTCUT = shortcut_indices()          # TTL and TCP window


class OnlineFeatures:
    """Per-packet model input, identical to the offline pipeline's, computed one packet at a time.

    Offline: `flow_arrays` -> `apply_normalizer` -> stored as float16 -> `shortcut_view(mode="relative")`
    -> float32. The relative view subtracts, per direction, the value of the first packet of that
    direction, so it needs only two numbers of per-flow memory per direction."""

    def __init__(self, stats: dict, shortcut: str = "relative"):
        assert shortcut in ("relative", "keep", "drop"), shortcut
        self.stats = stats
        self.shortcut = shortcut

    def new_flow(self) -> dict:
        return {"prev_ts": None, "base": {}}

    def __call__(self, p: PacketRecord, first_src: str, st: dict) -> tuple[np.ndarray, np.ndarray]:
        raw = packet_features(p, st["prev_ts"], first_src)
        st["prev_ts"] = p.ts
        h16 = apply_normalizer(raw[None, None, :], self.stats)[0, 0].astype(np.float16)
        if self.shortcut == "drop":
            h16[SHORTCUT] = 0
        elif self.shortcut == "relative":
            fwd = bool(h16[DIRECTION] > 0.5)
            vals = h16[SHORTCUT].astype(np.float32)
            base = st["base"].setdefault(fwd, vals)
            h16[SHORTCUT] = (vals - base).astype(np.float16)
        return h16.astype(np.float32), masked_bytes(p)


@dataclass
class Flow:
    uid: int
    key: tuple
    first_src: str
    first_src_mac: str
    first_spoofed: bool             # its first packet claimed a source its interface cannot own
    start_ts: float
    last_ts: float
    feat: dict
    state: object = None
    n_seen: int = 0                 # packets of the flow that reached the gateway
    n_read: int = 0                 # packets the model read (at most L_MAX)
    pred: int = -1
    conf: float = 0.0
    p_halt: float = 0.0
    alerted: bool = False
    settled: bool = False           # no more inference on this flow (alerted, or decided benign)
    history: list = field(default_factory=list)   # (pred, confidence, p_halt) after each packet read


@dataclass
class Verdict:
    """What the gateway did with one packet."""

    action: str                     # forward | drop
    reason: str = ""                # why a packet was dropped, or "" when forwarded
    flow: int = -1                  # gateway flow id (-1 for a packet dropped by a filter)
    t: int = -1                     # 0-based index of this packet among those the model read, -1 if not read
    pred: int = -1
    conf: float = 0.0
    p_halt: float = 0.0
    alert: dict | None = None       # set on the packet that raised the flow's alert
    block: dict | None = None       # set when this packet installed a block
    new_flow: bool = False
    closed: bool = False
    latency_ms: float = 0.0         # whole per-packet processing time on this machine
    model_ms: float = 0.0           # of which model.step()
    energy_nj: float = 0.0          # estimated from operation counts (INT8 convention); 0 if not metered
    metered: bool = False           # the operation counter ran on this packet (its timing is not representative)
    spike_rate: float = 0.0


class Gateway:
    def __init__(self, model=None, stats: dict | None = None, class_names: list[str] | None = None, *,
                 tau: float = TAU, policy: str = "monitor", ips: bool = True, shortcut: str | None = None,
                 max_flows: int = 4096, idle_s: float = IDLE_TIMEOUT_S, block_ttl_s: float = 600.0,
                 meter_every: int = 8, threads: int = 1):
        assert policy in ("monitor", "decide_once"), policy
        torch.set_num_threads(threads)            # one core: the stand-in for a gateway-class CPU
        if model is None:
            model, stats, class_names, ck_shortcut = load_student()
            shortcut = shortcut or ck_shortcut
        self.model = model.eval()
        self.class_names = list(class_names)
        self.features = OnlineFeatures(stats, shortcut or "relative")
        self.tau, self.policy, self.ips = float(tau), policy, bool(ips)
        self.max_flows, self.idle_s, self.block_ttl_s = int(max_flows), float(idle_s), float(block_ttl_s)
        self.flows: OrderedDict[tuple, Flow] = OrderedDict()      # least recently active first
        self.blocked_hosts: dict[str, float] = {}                 # ip -> expiry time
        self.spoof_filters: dict[str, float] = {}                 # source MAC -> expiry time
        self._uid = 0
        self.counters = {"packets": 0, "read": 0, "dropped": 0, "alerts": 0, "flows": 0, "evicted": 0,
                         "expired": 0, "peak_flows": 0}
        # Energy is metered on every `meter_every`-th inspected packet (0: never). Counting operations
        # through forward hooks costs about as much again as the inference itself, so metered packets are
        # flagged and left out of the latency figures.
        self._manual = getattr(self.model, "manual_ops_per_packet", lambda: {"mac": 0, "acc": 0})()
        self.meter_every = int(meter_every)
        self._metering = False
        self._ops = OpCounter(self.model) if self.meter_every else None
        self._hooks = []
        if self._ops is not None:
            for name, m in self.model.named_modules():
                if isinstance(m, (torch.nn.Linear, torch.nn.Conv1d)):
                    self._hooks.append(m.register_forward_hook(self._gated(self._ops._hook(name))))
        self.state_bytes = _state_bytes(self.model.init_state(1, "cpu"))

    def _gated(self, hook):
        def fn(module, inputs, output):
            if self._metering:
                hook(module, inputs, output)
        return fn

    # ---- filter (response) ---------------------------------------------------------------------------------
    def blocked(self, p: PacketRecord) -> str:
        """Why the installed blocks drop this packet ("" if they do not). No inspection, no state."""
        if self.blocked_hosts:
            for ip in (p.src, p.dst):
                exp = self.blocked_hosts.get(ip)
                if exp is not None:
                    if p.ts < exp:
                        return f"host {ip} quarantined"
                    del self.blocked_hosts[ip]
        if self.spoof_filters:
            exp = self.spoof_filters.get(p.src_mac)
            if exp is not None:
                if p.ts >= exp:
                    del self.spoof_filters[p.src_mac]
                elif network.spoofed(p):
                    return f"forged source from interface {p.src_mac}"
        return ""

    def _respond(self, flow: Flow, now: float) -> dict | None:
        """Install the block for an alerted flow; returns its description (None in IDS mode)."""
        if not self.ips or flow.key[0] == PROTO_ARP:
            return None
        a, b = flow.key[1], flow.key[3]
        src = flow.first_src
        if flow.first_spoofed:
            # a forged source: blocking that address is useless (the next packet claims another one), so the
            # interface it came in on is held to its own address (IP source guard)
            new = flow.first_src_mac not in self.spoof_filters
            self.spoof_filters[flow.first_src_mac] = now + self.block_ttl_s
            return {"kind": "anti-spoofing filter", "target": flow.first_src_mac} if new else None
        # quarantine the peer that is not a protected asset; the initiator if neither is
        target = next((ip for ip in (src, b if src == a else a) if ip not in network.PROTECTED), None)
        if target is None or network.is_group(target):
            return None
        new = target not in self.blocked_hosts
        self.blocked_hosts[target] = now + self.block_ttl_s
        return {"kind": "host quarantine", "target": target} if new else None

    # ---- flow table ----------------------------------------------------------------------------------------
    def _expire(self, now: float) -> None:
        while self.flows:
            key, fl = next(iter(self.flows.items()))
            if now - fl.last_ts <= self.idle_s:
                break
            del self.flows[key]
            self.counters["expired"] += 1

    def _flow(self, p: PacketRecord) -> tuple[Flow, bool]:
        key = flow_key(p)
        fl = self.flows.get(key)
        if fl is not None and p.ts - fl.last_ts > self.idle_s:
            del self.flows[key]
            self.counters["expired"] += 1
            fl = None
        new = fl is None
        if new:
            if len(self.flows) >= self.max_flows:           # table full: the least recently active flow goes
                self.flows.popitem(last=False)
                self.counters["evicted"] += 1
            self._uid += 1
            fl = Flow(uid=self._uid, key=key, first_src=p.src if p.proto != PROTO_ARP else (p.src_mac or p.src),
                      first_src_mac=p.src_mac, first_spoofed=network.spoofed(p), start_ts=p.ts, last_ts=p.ts,
                      feat=self.features.new_flow())
            self.flows[key] = fl
            self.counters["flows"] += 1
            self.counters["peak_flows"] = max(self.counters["peak_flows"], len(self.flows))
        else:
            self.flows.move_to_end(key)
        fl.last_ts = p.ts
        fl.n_seen += 1
        return fl, new

    # ---- one packet ----------------------------------------------------------------------------------------
    @torch.no_grad()
    def process(self, p: PacketRecord) -> Verdict:
        t0 = time.perf_counter()
        c = self.counters
        c["packets"] += 1
        reason = self.blocked(p)
        if reason:
            c["dropped"] += 1
            return Verdict("drop", reason, latency_ms=(time.perf_counter() - t0) * 1e3)
        if c["packets"] % 512 == 0:
            self._expire(p.ts)
        fl, new = self._flow(p)
        v = Verdict("forward", flow=fl.uid, new_flow=new, pred=fl.pred, conf=fl.conf, p_halt=fl.p_halt)

        if not fl.settled and fl.n_read < L_MAX:
            header, raw = self.features(p, fl.first_src, fl.feat)
            if fl.state is None:
                fl.state = self.model.init_state(1, "cpu")
            pkt = Packet(header=torch.from_numpy(header)[None], raw_bytes=torch.from_numpy(raw)[None],
                         t=torch.tensor([fl.n_read]))
            self._metering = v.metered = bool(self.meter_every) and c["read"] % self.meter_every == 0
            tm = time.perf_counter()
            out = self.model.step(pkt, fl.state)
            v.model_ms = (time.perf_counter() - tm) * 1e3
            self._metering = False
            fl.state = out.state
            prob = torch.softmax(out.logits[0], -1)
            fl.pred, fl.conf, fl.p_halt = int(prob.argmax()), float(prob.max()), float(out.p_halt[0])
            v.t, v.pred, v.conf, v.p_halt = fl.n_read, fl.pred, fl.conf, fl.p_halt
            fl.history.append((fl.pred, round(fl.conf, 4), round(fl.p_halt, 4)))
            fl.n_read += 1
            c["read"] += 1
            rate = out.aux.get("output_spike_rate")
            v.spike_rate = float(rate.mean()) if rate is not None else 0.0
            if v.metered:
                v.energy_nj = self._energy_nj()
            if fl.p_halt > self.tau:                       # strict, as the evaluation harness
                if fl.pred != BENIGN:
                    self._alert(fl, p, v, at="halt")
                elif self.policy == "decide_once":
                    fl.settled = True                      # decided benign: stop reading this flow
        closing = p.proto == PROTO_TCP and bool(p.tcp_flags & (FIN | RST))
        if closing:
            if self.policy == "decide_once" and not fl.settled and fl.pred not in (-1, BENIGN):
                self._alert(fl, p, v, at="end of flow")    # never halted: decided at its last packet
            self.flows.pop(fl.key, None)
            v.closed = True
        if fl.settled:
            fl.state = None                                # a settled flow needs no state any more
        v.latency_ms = (time.perf_counter() - t0) * 1e3
        return v

    def _alert(self, fl: Flow, p: PacketRecord, v: Verdict, at: str) -> None:
        fl.alerted = fl.settled = True
        self.counters["alerts"] += 1
        v.alert = {"flow": fl.uid, "class": fl.pred, "class_name": self.class_names[fl.pred],
                   "conf": round(fl.conf, 4), "p_halt": round(fl.p_halt, 4), "packets": fl.n_read,
                   "ms_from_flow_start": round((p.ts - fl.start_ts) * 1e3, 3), "at": at,
                   "src": fl.first_src, "history": list(fl.history)}
        v.block = self._respond(fl, p.ts)
        if self.ips:                                       # inline: the packet that raised the alert is held
            v.action, v.reason = "drop", f"alert: {self.class_names[fl.pred]}"
            self.counters["dropped"] += 1

    def _energy_nj(self) -> float:
        """Estimated energy of the step that just ran: hooked Linear/Conv1d operations plus the scan's own
        arithmetic (`manual_ops_per_packet`), INT8 convention. An estimate from counts, not a measurement."""
        macs = sum(float(t.sum()) for t in self._ops.macs.values()) + self._manual["mac"]
        sops = sum(float(t.sum()) for t in self._ops.sops.values()) + self._manual["acc"]
        self._ops.macs.clear()
        self._ops.sops.clear()
        return energy_pj(macs, sops, "int8") / 1e3

    # ---- reporting -----------------------------------------------------------------------------------------
    def stats(self) -> dict:
        return {**self.counters, "active_flows": len(self.flows), "blocked_hosts": sorted(self.blocked_hosts),
                "spoof_filters": sorted(self.spoof_filters), "state_bytes_per_flow": self.state_bytes,
                "tau": self.tau, "policy": self.policy, "ips": self.ips}

    def close(self) -> None:
        for h in self._hooks:
            h.remove()
        self._hooks.clear()


def pin_current_thread(core: int | None) -> bool:
    """Keep the calling thread on one CPU core, at raised priority: the stand-in for a gateway processor
    that does nothing else. It is also the only way to get stable timings on a CPU that mixes fast and slow
    cores, and it keeps a browser drawing the dashboard from being counted as gateway time. Returns False
    if the platform refuses."""
    if core is None:
        return False
    try:
        import os
        import sys

        if sys.platform == "win32":
            import ctypes

            k32 = ctypes.windll.kernel32
            k32.GetCurrentThread.restype = ctypes.c_void_p
            k32.SetThreadAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
            k32.SetThreadAffinityMask.restype = ctypes.c_size_t
            k32.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            k32.SetThreadPriority(k32.GetCurrentThread(), 2)          # THREAD_PRIORITY_HIGHEST
            return bool(k32.SetThreadAffinityMask(k32.GetCurrentThread(), 1 << core))
        os.sched_setaffinity(0, {core})
        return True
    except (OSError, AttributeError, ValueError):
        return False


def _state_bytes(state) -> int:
    if isinstance(state, torch.Tensor):
        return state.numel() * state.element_size()
    if isinstance(state, dict):
        return sum(_state_bytes(v) for v in state.values())
    if isinstance(state, (list, tuple)):
        return sum(_state_bytes(v) for v in state)
    return 0


def load_student(checkpoint: Path | None = None, normalization: Path | None = None):
    """(model, normalization statistics, class names, shortcut view) of the trained student."""
    from spiky.utils.checkpoint import load_checkpoint

    model, _name, ck = load_checkpoint(checkpoint or CHECKPOINT, "cpu")
    meta = json.loads(Path(normalization or NORMALIZATION).read_text(encoding="utf-8"))
    shortcut = (ck.get("config") or {}).get("data", {}).get("shortcut_features", "keep")
    assert len(meta["fine_classes"]) == ck["num_classes"], "normalization.json and the checkpoint disagree"
    assert len(meta["normalization"]["mean"]) == N_HEADER and BYTES_PER_PACKET == 64
    return model, meta["normalization"], meta["fine_classes"], shortcut
