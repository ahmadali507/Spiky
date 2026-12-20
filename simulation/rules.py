"""A deterministic, rule-based NIDS/IPS: the conventional baseline the learned detector is compared with.

It stands for what a gateway does today without machine learning, in three layers:

* **Firewall** (stateful, deny by default). An anti-spoofing ingress filter (FW-01) and an allow-list of
  the services this IoT network needs (FW-02): devices publish to the edge server over MQTT/Modbus,
  operators reach its web dashboard, everyone resolves names at the router, and LAN housekeeping
  (ARP, neighbour discovery, mDNS, ...) is allowed. Everything else is denied.
* **Signatures** on the start of the HTTP request, in the style of the open rule sets (Emerging Threats
  scanner User-Agents, OWASP CRS injection patterns): SQL injection, XSS, path traversal, web shells,
  HTTP TRACE, known attack tools.
* **Thresholds** over sliding windows: SYN / ICMP / UDP floods, HTTP request floods, login brute force,
  port scans and half-open (stealth) scans, odd TCP flag combinations.

It is a representative rule set written for this simulation, not Suricata or Snort, and the report says
so. The rules come from general knowledge of these attack families and were adjusted after looking at
these captures, the way a deployed rule set is tuned to its site. That favours the rules: they have seen
the attack tools they are scored on, which is exactly the situation a signature set is good at.

With `ips=True` the firewall drops what it denies, an alert quarantines its source host (never a
protected asset), and a flood threshold rate-limits the matching packets. With `ips=False` everything is
forwarded and only logged, which gives the detection numbers.
"""

from __future__ import annotations

import re
from collections import defaultdict, deque
from dataclasses import dataclass, field
from urllib.parse import unquote_plus

from simulation import network
from spiky.data.flows.builder import FIN, RST, SYN, flow_key
from spiky.data.pcap.reader import PROTO_ARP, PROTO_ICMP, PROTO_TCP, PROTO_UDP, PacketRecord

ACK = 0x10

# ---- firewall policy ----------------------------------------------------------------------------------------
EDGE_SERVICES_TCP = {1883, 8883, 502, 80, 443}        # MQTT, MQTT/TLS, Modbus, web dashboard
ROUTER_SERVICES = {(PROTO_UDP, 53), (PROTO_TCP, 53), (PROTO_UDP, 67), (PROTO_UDP, 123)}
INTERNET_SERVICES = {(PROTO_TCP, 443), (PROTO_TCP, 80), (PROTO_UDP, 123), (PROTO_UDP, 53)}
NAME_PORTS = {5353, 5355, 137, 138, 1900}             # mDNS, LLMNR, NetBIOS, SSDP: asked by multicast, answered unicast
CONN_IDLE_S, CONN_CLOSE_S = 120.0, 30.0

# ---- signatures ---------------------------------------------------------------------------------------------
HTTP_METHODS = (b"GET ", b"POST ", b"HEAD ", b"PUT ", b"DELETE ", b"OPTIONS ", b"TRACE ", b"TRACK ", b"PATCH ")
TOOL_AGENTS = re.compile(r"sqlmap|nikto|nmap|hydra|dirbuster|gobuster|wpscan|masscan|zgrab|nessus|openvas|"
                         r"acunetix|w3af|havij|metasploit|burp", re.I)
SQLI = re.compile(r"union(\s|/\*.*?\*/|\+)+(all\s+)?select|select\s.+\sfrom\s|waitfor\s+delay|\bsleep\s*\(|"
                  r"benchmark\s*\(|pg_sleep|dbms_pipe|information_schema|\bor\s+\d+\s*=\s*\d+|"
                  r"'\s*(or|and)\s+['\d(]|\bcast\s*\(|\bconvert\s*\(|\bchr\s*\(\d+\)|\bchar\s*\(\d+|"
                  r";\s*(drop|insert|update|delete|select)\s|xp_cmdshell|\border\s+by\s+\d+|--\s|/\*!\d", re.I | re.S)
XSS = re.compile(r"<\s*script|javascript\s*:|\bon(error|load|mouseover|click|focus)\s*=|"
                 r"<\s*(img|svg|iframe|body)\b[^>]*(src|on\w+)\s*=|alert\s*\(|document\.(cookie|location)|"
                 r"<\s*/\s*script", re.I)
TRAVERSAL = re.compile(r"\.\./|\.\.\\|/etc/(passwd|shadow)|boot\.ini|cmd\.exe|/proc/self|%00", re.I)
WEBSHELL = re.compile(r"/(uploads?|files|tmp|images)/[^\s?]*\.(php\d?|phtml|jsp|aspx?|cgi|sh)\b|"
                      r"filename=\"[^\"]*\.(php\d?|phtml|jsp|aspx?|cgi|sh)\"|(cmd|exec|shell|passthru)=", re.I)
LOGIN_PATH = re.compile(r"/[^\s?]*(login|signin|auth|session|wp-login)[^\s?]*", re.I)

# ---- thresholds: (count, window in seconds) -----------------------------------------------------------------
THR = {
    "syn_flood": (100, 1.0),        # SYNs to one destination
    "icmp_flood": (50, 1.0),        # ICMP packets to one destination
    "udp_flood": (300, 1.0),        # UDP packets to one destination
    "http_flood": (60, 10.0),       # HTTP requests from one source
    "login": (10, 60.0),            # login requests from one source
    "portscan": (15, 60.0),         # distinct (destination, port) pairs from one source
    "half_open": (10, 60.0),        # connections one source opened and never completed
}
HALF_OPEN_AFTER_S = 2.0             # a SYN that is not followed by the client's ACK within this time
ALERT_HOLDOFF_S = 30.0              # one alert per (rule, subject) per this time; hits are still counted

RULES = {
    "FW-01": ("Forged source address (anti-spoofing filter)", "spoofing"),
    "FW-02": ("Connection outside the allowed services", "policy"),
    "SIG-SQLI": ("SQL injection pattern in an HTTP request", "web attack"),
    "SIG-XSS": ("Cross-site scripting pattern in an HTTP request", "web attack"),
    "SIG-TRAV": ("Path traversal / file disclosure attempt", "web attack"),
    "SIG-SHELL": ("Web shell upload or call", "web attack"),
    "SIG-TRACE": ("HTTP TRACE / TRACK request", "web attack"),
    "SIG-TOOL": ("Known attack tool User-Agent", "attack tool"),
    "SIG-FLAGS": ("Illegal TCP flag combination (scan probe)", "reconnaissance"),
    "THR-SYN": ("SYN flood", "denial of service"),
    "THR-ICMP": ("ICMP flood", "denial of service"),
    "THR-UDP": ("UDP flood", "denial of service"),
    "THR-HTTP": ("HTTP request flood", "denial of service"),
    "THR-LOGIN": ("Login brute force", "brute force"),
    "THR-SCAN": ("Port scan (many destinations or ports)", "reconnaissance"),
    "THR-HALF": ("Half-open scan (connections never completed)", "reconnaissance"),
}


@dataclass
class RuleVerdict:
    action: str = "forward"                       # forward | drop
    reason: str = ""
    hits: list[str] = field(default_factory=list)      # rule ids this packet matched (ground for scoring)
    alerts: list[dict] = field(default_factory=list)   # new alerts (after the hold-off), for the alert feed
    block: dict | None = None


class _Window:
    """Timestamps (and optional values) inside a sliding window."""

    __slots__ = ("q", "span")

    def __init__(self, span: float):
        self.q: deque = deque()
        self.span = span

    def add(self, ts: float, value=None) -> None:
        self.q.append((ts, value))
        self.prune(ts)

    def prune(self, ts: float) -> None:
        q, lo = self.q, ts - self.span
        while q and q[0][0] < lo:
            q.popleft()

    def __len__(self) -> int:
        return len(self.q)

    def distinct(self) -> int:
        return len({v for _, v in self.q})


def zone(ip: str) -> str:
    if ip == network.EDGE_IP:
        return "edge"
    if ip == network.ROUTER_IP:
        return "router"
    if network.is_group(ip):
        return "group"
    return "lan" if network.is_lan(ip) else "internet"


def service_allowed(proto: str, src: str, dst: str, dport: int) -> bool:
    """FW-02: may `src` open a connection to `dst`:`dport`? (replies are handled by connection tracking)"""
    zs, zd = zone(src), zone(dst)
    if zd == "group":
        return zs != "internet"                       # LAN housekeeping: discovery, broadcast, multicast
    if proto == PROTO_ICMP:
        return zs != "internet"                       # diagnostics inside the LAN
    if proto == PROTO_UDP and dport in NAME_PORTS and zs != "internet" and zd != "internet":
        return True                                   # name resolution inside the LAN
    if zs in ("lan", "router") and zd == "edge":
        return proto == PROTO_TCP and dport in EDGE_SERVICES_TCP
    if zs in ("lan", "edge") and zd == "router":
        return (proto, dport) in ROUTER_SERVICES
    if zs in ("lan", "edge") and zd == "internet":
        return (proto, dport) in INTERNET_SERVICES
    return False                                      # device to device, inbound from the Internet, edge to LAN


class RuleEngine:
    def __init__(self, ips: bool = True, firewall: bool = True, signatures: bool = True, thresholds: bool = True,
                 block_ttl_s: float = 600.0):
        self.ips, self.firewall, self.signatures, self.thresholds = ips, firewall, signatures, thresholds
        self.block_ttl_s = block_ttl_s
        self.conns: dict[tuple, float] = {}                      # allowed connections -> expiry
        self.blocked_hosts: dict[str, float] = {}
        self.win: dict[tuple, _Window] = {}
        self.pending_syn: dict[tuple, float] = {}                # (src, sport, dst, dport) -> time of the SYN
        self.half_open: dict[str, _Window] = {}
        self.last_alert: dict[tuple, float] = {}
        self.counters = defaultdict(int)

    # ---- helpers ---------------------------------------------------------------------------------------
    def _window(self, kind: str, subject) -> _Window:
        w = self.win.get((kind, subject))
        if w is None:
            w = self.win[(kind, subject)] = _Window(THR[kind][1])
        return w

    def _hit(self, v: RuleVerdict, rule: str, p: PacketRecord, subject: str, detail: str = "") -> None:
        v.hits.append(rule)
        self.counters[rule] += 1
        key = (rule, subject)
        if p.ts - self.last_alert.get(key, -1e18) >= ALERT_HOLDOFF_S:
            self.last_alert[key] = p.ts
            name, category = RULES[rule]
            v.alerts.append({"rule": rule, "name": name, "category": category, "src": p.src, "dst": p.dst,
                             "subject": subject, "detail": detail})

    def _quarantine(self, v: RuleVerdict, host: str, now: float) -> None:
        if self.ips and host not in network.PROTECTED and network.is_lan(host) and host not in self.blocked_hosts:
            self.blocked_hosts[host] = now + self.block_ttl_s
            v.block = {"kind": "host quarantine", "target": host}

    # ---- firewall --------------------------------------------------------------------------------------
    def _firewall(self, p: PacketRecord, v: RuleVerdict) -> bool:
        """True when the packet is denied."""
        if p.proto == PROTO_ARP:
            return False
        if network.spoofed(p):
            self._hit(v, "FW-01", p, p.src_mac, f"source {p.src} does not belong to the interface it came from")
            return True
        key = flow_key(p)
        exp = self.conns.get(key)
        closing = p.proto == PROTO_TCP and bool(p.tcp_flags & (FIN | RST))
        if exp is not None and p.ts <= exp:
            self.conns[key] = p.ts + (CONN_CLOSE_S if closing else CONN_IDLE_S)
            return False
        if p.proto == PROTO_TCP and p.tcp_flags & SYN and p.tcp_flags & ACK:
            ok = service_allowed(p.proto, p.dst, p.src, p.sport)          # a SYN-ACK: the sender is the server
        elif p.proto == PROTO_TCP and not p.tcp_flags & SYN:
            # mid-stream pickup (no state for this connection): allowed if it is an allowed service either way
            ok = service_allowed(p.proto, p.src, p.dst, p.dport) or service_allowed(p.proto, p.dst, p.src, p.sport)
        elif p.proto == PROTO_UDP:
            # a UDP answer whose request was not seen (asked by multicast, or before the capture window)
            ok = service_allowed(p.proto, p.src, p.dst, p.dport) or \
                ((zone(p.src) in ("router", "internet") or p.sport in NAME_PORTS)
                 and service_allowed(p.proto, p.dst, p.src, p.sport))
        else:
            ok = service_allowed(p.proto, p.src, p.dst, p.dport)
        if ok:
            self.conns[key] = p.ts + (CONN_CLOSE_S if closing else CONN_IDLE_S)
            if len(self.conns) > 200_000:
                self.conns = {k: e for k, e in self.conns.items() if e >= p.ts}
            return False
        port = f":{p.dport}" if p.proto in (PROTO_TCP, PROTO_UDP) else ""
        self._hit(v, "FW-02", p, p.src, f"{p.proto} {p.src} -> {p.dst}{port} is not an allowed service")
        return True

    # ---- signatures ------------------------------------------------------------------------------------
    def _http(self, p: PacketRecord, payload: bytes, v: RuleVerdict) -> None:
        if not payload.startswith(HTTP_METHODS):
            return
        head = payload.decode("latin1")
        line, _, rest = head.partition("\r\n")
        method, _, uri = line.partition(" ")
        uri = uri.rsplit(" HTTP/", 1)[0]
        headers, _, body = rest.partition("\r\n\r\n")
        text = unquote_plus(unquote_plus(uri + " " + body))
        if self.signatures:
            if method in ("TRACE", "TRACK"):
                self._hit(v, "SIG-TRACE", p, p.src, line[:80])
            agent = next((h for h in headers.split("\r\n") if h.lower().startswith("user-agent:")), "")
            m = TOOL_AGENTS.search(agent)
            if m:
                self._hit(v, "SIG-TOOL", p, p.src, agent[:80])
            for rule, rx in (("SIG-SQLI", SQLI), ("SIG-XSS", XSS), ("SIG-TRAV", TRAVERSAL)):
                m = rx.search(text)
                if m:
                    self._hit(v, rule, p, p.src, m.group(0)[:60])
            m = WEBSHELL.search(uri + " " + rest)
            if m:
                self._hit(v, "SIG-SHELL", p, p.src, m.group(0)[:60])
        if self.thresholds:
            w = self._window("http_flood", p.src)
            w.add(p.ts)
            if len(w) >= THR["http_flood"][0]:
                self._hit(v, "THR-HTTP", p, p.src, f"{len(w)} requests in {THR['http_flood'][1]:g} s")
            if LOGIN_PATH.search(uri):
                w = self._window("login", p.src)
                w.add(p.ts)
                if len(w) >= THR["login"][0]:
                    self._hit(v, "THR-LOGIN", p, p.src, f"{len(w)} login requests in {THR['login'][1]:g} s")

    # ---- thresholds on headers -------------------------------------------------------------------------
    def _rates(self, p: PacketRecord, v: RuleVerdict) -> bool:
        """True when a flood rule says this packet is over the rate (rate limited in IPS mode)."""
        over = False
        if p.proto == PROTO_TCP:
            fl = p.tcp_flags
            if fl == 0 or fl & (SYN | FIN) == (SYN | FIN) or fl & (SYN | RST) == (SYN | RST) or fl in (0x01, 0x29):
                self._hit(v, "SIG-FLAGS", p, p.src, f"flags 0x{fl:02x}")
            if fl & SYN and not fl & ACK:
                w = self._window("syn_flood", p.dst)
                w.add(p.ts)
                if len(w) >= THR["syn_flood"][0]:
                    self._hit(v, "THR-SYN", p, p.dst, f"{len(w)} SYNs in {THR['syn_flood'][1]:g} s to {p.dst}")
                    over = True
                self.pending_syn[(p.src, p.sport, p.dst, p.dport)] = p.ts
                self._scan(p, v)
                self._half_open(p, v)
            elif fl & ACK and not fl & RST:
                self.pending_syn.pop((p.src, p.sport, p.dst, p.dport), None)      # the client completed it
        elif p.proto == PROTO_ICMP and not network.is_group(p.dst) and len(p.l3) > 40 and p.l3[0] >> 4 == 4:
            w = self._window("icmp_flood", p.dst)
            w.add(p.ts)
            if len(w) >= THR["icmp_flood"][0]:
                self._hit(v, "THR-ICMP", p, p.dst, f"{len(w)} ICMP packets in {THR['icmp_flood'][1]:g} s to {p.dst}")
                over = True
        elif p.proto == PROTO_UDP and not network.is_group(p.dst):
            w = self._window("udp_flood", p.dst)
            w.add(p.ts)
            if len(w) >= THR["udp_flood"][0]:
                self._hit(v, "THR-UDP", p, p.dst, f"{len(w)} UDP packets in {THR['udp_flood'][1]:g} s to {p.dst}")
                over = True
            self._scan(p, v)
        return over

    def _scan(self, p: PacketRecord, v: RuleVerdict) -> None:
        w = self._window("portscan", p.src)
        w.add(p.ts, (p.dst, p.dport))
        if w.distinct() >= THR["portscan"][0]:
            self._hit(v, "THR-SCAN", p, p.src, f"{w.distinct()} destinations/ports in {THR['portscan'][1]:g} s")

    def _half_open(self, p: PacketRecord, v: RuleVerdict) -> None:
        """Count this source's SYNs that were never completed by its own ACK."""
        stale = [k for k, ts in self.pending_syn.items() if p.ts - ts > HALF_OPEN_AFTER_S]
        for k in stale:
            del self.pending_syn[k]
            w = self.half_open.get(k[0])
            if w is None:
                w = self.half_open[k[0]] = _Window(THR["half_open"][1])
            w.add(p.ts)
        w = self.half_open.get(p.src)
        if w is not None:
            w.prune(p.ts)
            if len(w) >= THR["half_open"][0]:
                self._hit(v, "THR-HALF", p, p.src, f"{len(w)} connections never completed in {THR['half_open'][1]:g} s")

    # ---- one packet ------------------------------------------------------------------------------------
    def process(self, p: PacketRecord, payload: bytes = b"") -> RuleVerdict:
        v = RuleVerdict()
        self.counters["packets"] += 1
        if self.blocked_hosts:
            for ip in (p.src, p.dst):
                exp = self.blocked_hosts.get(ip)
                if exp is not None:
                    if p.ts < exp:
                        self.counters["dropped"] += 1
                        return RuleVerdict("drop", f"host {ip} quarantined")
                    del self.blocked_hosts[ip]
        denied = self.firewall and self._firewall(p, v)
        over = False
        if not denied:
            if self.thresholds or self.signatures:
                over = self._rates(p, v) if self.thresholds else False
                if payload and p.proto == PROTO_TCP:
                    self._http(p, payload, v)
        if v.hits and self.ips:
            ids = [h for h in v.hits if not h.startswith("FW-") and h not in ("THR-SYN", "THR-ICMP", "THR-UDP")]
            if ids:
                self._quarantine(v, p.src, p.ts)          # a signature or per-source threshold: block the source
            if denied or over or ids:
                v.action = "drop"
                v.reason = RULES[v.hits[0]][0]
                self.counters["dropped"] += 1
        return v

    def stats(self) -> dict:
        return {**self.counters, "blocked_hosts": sorted(self.blocked_hosts), "connections": len(self.conns),
                "ips": self.ips}
