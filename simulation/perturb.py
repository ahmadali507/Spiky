"""Evasion: the same attack traffic, changed the way an attacker who knows the defence would change it.

Each function returns a new scenario; ground truth (flow ids, labels, test flags) is untouched, so the
runs before and after are compared flow by flow.

    rewrite_user_agent   the attack tool stops announcing itself (same-length browser User-Agent).
                         Aimed at the signatures. The model's 64 input bytes end before that header.
    slow_and_low         the attacker waits between connections (their starts x factor further apart).
                         Aimed at the rate thresholds. Timing inside each connection is unchanged.
    stretch_flows        every attack connection is slowed down (gaps between its packets x factor).
                         Aimed at the model, whose header features include the inter-arrival time.

These are replays of recorded packets, so only changes that keep every packet's length and position are
possible: the payload is not re-encoded, and the server's answers are not re-generated. After a change of
timing, flows that the 5-tuple flow builder would no longer cut the way the ground truth describes (a port
reused while the slowed connection is still open, a gap longer than the idle timeout) are left out, so the
comparison is between the same flows before and after.
"""

from __future__ import annotations

import copy
import re

from simulation.rules import HTTP_METHODS, TOOL_AGENTS
from simulation.scenario import Scenario, SimPacket
from spiky.data.flows.builder import flow_key

NEW_CONNECTION_GAP_S = 5.0
BROWSER_AGENT = b"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
_AGENT = re.compile(rb"(?im)^(user-agent:[ \t]*)([^\r\n]*)")


def _clone(sc: Scenario, packets: list[SimPacket], suffix: str, what: str) -> Scenario:
    return Scenario(name=f"{sc.name}+{suffix}", title=f"{sc.title} ({what})", description=sc.description,
                    class_names=sc.class_names, packets=packets, flows=sc.flows, phases=sc.phases,
                    meta={**sc.meta, "perturbation": what})


def rewrite_user_agent(sc: Scenario) -> tuple[Scenario, int]:
    """Replace attack-tool User-Agents in attack packets by a browser's, byte for byte the same length."""
    out, changed = [], 0
    for sp in sc.packets:
        m = _AGENT.search(sp.payload) if sp.label and sp.payload.startswith(HTTP_METHODS) else None
        if m is None or not TOOL_AGENTS.search(m.group(2).decode("latin1")):
            out.append(sp)
            continue
        n = m.end(2) - m.start(2)
        new = (BROWSER_AGENT * (n // len(BROWSER_AGENT) + 1))[:n]
        payload = sp.payload[:m.start(2)] + new + sp.payload[m.end(2):]
        rec = copy.copy(sp.rec)
        # the same bytes in the kept part of the packet (they lie after the 64 bytes the model reads)
        head = rec.ip_hdr_len + ((rec.l3[rec.ip_hdr_len + 12] >> 4) * 4 if len(rec.l3) > rec.ip_hdr_len + 12 else 20)
        l3 = bytearray(rec.l3)
        for k in range(n):
            if head + m.start(2) + k < len(l3):
                l3[head + m.start(2) + k] = new[k]
        rec.l3 = bytes(l3)
        out.append(SimPacket(rec, payload, sp.flow, sp.label, sp.test))
        changed += 1
    return _clone(sc, out, "ua", "attack tool hides its User-Agent"), changed


def _retime(sc: Scenario, shift) -> list[SimPacket]:
    """New packet list with `shift(sp, connection_start, component_start) -> new timestamp` applied to
    attack packets, in time order again.

    The unit is the connection, not the labelled flow: the flow builder cuts a TCP connection at its first
    FIN or RST, so the packets after it are a flow of their own, and moving them separately would reorder
    the connection. A connection starts at a SYN, or after `NEW_CONNECTION_GAP_S` of silence on its 5-tuple."""
    comp_start: dict[int, float] = {}
    open_conn: dict[tuple, tuple[float, float]] = {}       # 5-tuple -> (connection start, last packet)
    starts = []
    for sp in sc.packets:
        if not sp.label:
            starts.append(0.0)
            continue
        r = sp.rec
        comp_start.setdefault(sc.flows[sp.flow]["component"], r.ts)
        key = flow_key(r)
        cur = open_conn.get(key)
        syn = r.proto == "tcp" and (r.tcp_flags & 0x12) == 0x02
        if cur is None or syn or r.ts - cur[1] > NEW_CONNECTION_GAP_S:
            cur = (r.ts, r.ts)
        open_conn[key] = (cur[0], r.ts)
        starts.append(cur[0])
    out = []
    for sp, c0 in zip(sc.packets, starts, strict=True):
        if not sp.label:
            out.append(sp)
            continue
        rec = copy.copy(sp.rec)
        rec.ts = shift(sp, c0, comp_start[sc.flows[sp.flow]["component"]])
        out.append(SimPacket(rec, sp.payload, sp.flow, sp.label, sp.test))
    out.sort(key=lambda sp: sp.rec.ts)             # stable: packets of one flow keep their order
    return out


def _retimed(sc: Scenario, shift, suffix: str, what: str) -> Scenario:
    from simulation.scenarios.build import _consistent

    flows = dict(sc.flows)
    packets, left_out = _consistent(_retime(sc, shift), flows)
    out = _clone(sc, packets, suffix, what)
    out.flows = flows
    out.meta["flows_left_out"] = left_out
    return out


def slow_and_low(sc: Scenario, factor: float = 20.0) -> Scenario:
    """Attack connections start `factor` times further apart; each keeps its own timing."""
    def shift(sp, f0, c0):
        return c0 + (f0 - c0) * factor + (sp.rec.ts - f0)
    return _retimed(sc, shift, f"slow{factor:g}", f"attack flows {factor:g}x further apart")


def stretch_flows(sc: Scenario, factor: float = 10.0) -> Scenario:
    """Gaps between the packets of every attack connection are `factor` times longer; its start stays."""
    def shift(sp, f0, c0):
        return f0 + (sp.rec.ts - f0) * factor
    return _retimed(sc, shift, f"stretch{factor:g}", f"attack flows {factor:g}x slower")
