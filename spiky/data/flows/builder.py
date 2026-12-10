"""Bidirectional flow construction (plan Section 2.2).

* Key: sorted endpoints + protocol (5-tuple for IP; MAC pair for ARP so spoofing stays visible).
* Close on FIN/RST, after `idle_s` (120 s) without a packet, or at the end of the capture.
* Only the first `l_max` (64) packets are stored; `flow_len` keeps counting so the true length
  is known (plan: "Store the true flow length L_flow alongside the truncated sequence").
  Set `close_at_l_max=True` to start a new flow instead, if that reading of the plan is preferred.
* One-packet flows are kept: a spoofed flood *is* a one-packet flow.

Owner: Person A. The builder is deliberately dataset-agnostic; labelling happens afterwards on
`ClosedFlow` objects, which keep the endpoints and capture name that labels need.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from spiky.data.contract import L_MAX
from spiky.data.pcap.reader import PROTO_ARP, PROTO_TCP, PacketRecord

FIN, SYN, RST = 0x01, 0x02, 0x04
IDLE_TIMEOUT_S = 120.0

FlowKey = tuple[str, str, int, str, int]  # (proto, endpoint_a, port_a, endpoint_b, port_b), a <= b


def flow_key(p: PacketRecord) -> FlowKey:
    a, b = (p.src, p.sport), (p.dst, p.dport)
    if p.proto == PROTO_ARP:
        a, b = (p.src_mac or p.src, 0), (p.dst_mac or p.dst, 0)
    if a > b:
        a, b = b, a
    return (p.proto, a[0], a[1], b[0], b[1])


@dataclass
class ClosedFlow:
    key: FlowKey
    capture: str                       # capture file name (never fed to the model)
    start_ts: float
    end_ts: float
    packets: list[PacketRecord]        # at most l_max stored packets
    flow_len: int                      # true number of packets
    first_src: str                     # endpoint that sent packet 1 (defines direction = 1)
    close_reason: str = ""             # fin | rst | idle | l_max | eof

    @property
    def length(self) -> int:
        return len(self.packets)

    @property
    def endpoints(self) -> tuple[str, str]:
        return self.key[1], self.key[3]


@dataclass
class _Open:
    key: FlowKey
    packets: list[PacketRecord] = field(default_factory=list)
    start_ts: float = 0.0
    last_ts: float = 0.0
    flow_len: int = 0
    first_src: str = ""


class FlowBuilder:
    def __init__(self, capture: str, l_max: int = L_MAX, idle_s: float = IDLE_TIMEOUT_S,
                 close_at_l_max: bool = False, expire_every: int = 10_000):
        self.capture = capture
        self.l_max = l_max
        self.idle_s = idle_s
        self.close_at_l_max = close_at_l_max
        self.expire_every = expire_every
        self._open: dict[FlowKey, _Open] = {}
        self._seen = 0
        self.n_packets = 0

    def _close(self, st: _Open, reason: str) -> ClosedFlow:
        self._open.pop(st.key, None)
        return ClosedFlow(key=st.key, capture=self.capture, start_ts=st.start_ts, end_ts=st.last_ts,
                          packets=st.packets, flow_len=st.flow_len, first_src=st.first_src, close_reason=reason)

    def add(self, p: PacketRecord) -> list[ClosedFlow]:
        """Add one packet; returns the flows this packet closed (usually none)."""
        self.n_packets += 1
        closed: list[ClosedFlow] = []
        key = flow_key(p)
        st = self._open.get(key)
        if st is not None and p.ts - st.last_ts > self.idle_s:
            closed.append(self._close(st, "idle"))
            st = None
        if st is None:
            st = _Open(key=key, start_ts=p.ts, first_src=p.src if p.proto != PROTO_ARP else (p.src_mac or p.src))
            self._open[key] = st
        st.last_ts = p.ts
        st.flow_len += 1
        if len(st.packets) < self.l_max:
            st.packets.append(p)
        if p.proto == PROTO_TCP and p.tcp_flags & (FIN | RST):
            closed.append(self._close(st, "fin" if p.tcp_flags & FIN else "rst"))
        elif self.close_at_l_max and len(st.packets) >= self.l_max:
            closed.append(self._close(st, "l_max"))
        self._seen += 1
        if self._seen % self.expire_every == 0:
            closed.extend(self.expire(p.ts))
        return closed

    def expire(self, now: float) -> list[ClosedFlow]:
        """Close every flow idle for longer than `idle_s` as of `now`."""
        stale = [st for st in self._open.values() if now - st.last_ts > self.idle_s]
        return [self._close(st, "idle") for st in stale]

    def flush(self) -> list[ClosedFlow]:
        """End of capture: close everything that is still open."""
        return [self._close(st, "eof") for st in list(self._open.values())]

    @property
    def n_open(self) -> int:
        return len(self._open)


def build_flows(packets, capture: str, **kwargs) -> list[ClosedFlow]:
    """Convenience: run the builder over an iterable of packets and return all flows."""
    fb = FlowBuilder(capture, **kwargs)
    out: list[ClosedFlow] = []
    for p in packets:
        out.extend(fb.add(p))
    out.extend(fb.flush())
    return out
