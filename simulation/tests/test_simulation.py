"""Tests of the gateway simulation that need no data: hand-built packets and a stand-in model.

    pytest simulation/tests
"""

from __future__ import annotations

import copy

import numpy as np
import pytest
import torch

dpkt = pytest.importorskip("dpkt")

from simulation import network, perturb  # noqa: E402
from simulation.gateway import Gateway  # noqa: E402
from simulation.replay import Pipeline, replay  # noqa: E402
from simulation.rules import RuleEngine  # noqa: E402
from simulation.scenario import Scenario, SimPacket, load, payload_of, save  # noqa: E402
from spiky.data.contract import N_HEADER  # noqa: E402
from spiky.data.flows.features import masked_bytes, packet_features  # noqa: E402
from spiky.data.pcap.reader import to_record  # noqa: E402
from spiky.models.base import StepOutput  # noqa: E402

SYN, ACK, PSH, FIN = dpkt.tcp.TH_SYN, dpkt.tcp.TH_ACK, dpkt.tcp.TH_PUSH, dpkt.tcp.TH_FIN
EDGE, ROUTER = network.EDGE_IP, network.ROUTER_IP
SENSOR, ATTACKER = "10.0.0.11", network.attacker_ip(0)
NAMES = ["Normal"] + [f"attack{i}" for i in range(1, 14)]
STATS = {"mean": [0.0] * N_HEADER, "std": [1.0] * N_HEADER, "transform": {}}


def _bytes(ip: str) -> bytes:
    return bytes(map(int, ip.split(".")))


def _mac(mac: str) -> bytes:
    return bytes.fromhex(mac.replace(":", ""))


def pkt(ts, src, dst, sport=40000, dport=80, flags=None, payload=b"", proto="tcp", src_mac=None, dst_mac=None):
    """A parsed packet record. By default every address uses its own interface (the MAC bound to it)."""
    if proto == "tcp":
        l4 = dpkt.tcp.TCP(sport=sport, dport=dport, flags=SYN if flags is None else flags, win=1024, seq=1, ack=1)
        l4.data = payload
        p = dpkt.ip.IP_PROTO_TCP
    else:
        l4 = dpkt.udp.UDP(sport=sport, dport=dport)
        l4.data = payload
        l4.ulen = len(l4)
        p = dpkt.ip.IP_PROTO_UDP
    ip = dpkt.ip.IP(src=_bytes(src), dst=_bytes(dst), p=p, ttl=64, id=1)
    ip.data = l4
    ip.len = len(ip)
    def mac_for(addr):
        return network.mac_of(addr) if network.is_lan(addr) else network.ROUTER_MAC
    eth = dpkt.ethernet.Ethernet(src=_mac(src_mac or mac_for(src)), dst=_mac(dst_mac or mac_for(dst)))
    eth.data = ip
    return to_record(ts, bytes(eth), dpkt.pcap.DLT_EN10MB)


def http(ts, src, request: bytes, sport=40000):
    return pkt(ts, src, EDGE, sport=sport, dport=80, flags=PSH | ACK, payload=request)


class StubModel(torch.nn.Module):
    """Stands in for the student: a flow is an attack (class 8, halting 0.99) from the packet whose first
    payload bytes contain b"EVIL"; otherwise Normal with halting `benign_halt`."""

    def __init__(self, benign_halt: float = 0.5):
        super().__init__()
        self.lin = torch.nn.Linear(1, 1)
        self.benign_halt = benign_halt
        self.steps = 0

    def init_state(self, batch_size, device):
        return torch.zeros(batch_size)

    def step(self, packet, state):
        self.steps += 1
        evil = b"EVIL" in bytes(packet.raw_bytes[0].tolist())
        state = torch.maximum(state, torch.tensor([float(evil)]))
        logits = torch.zeros(1, len(NAMES))
        logits[0, 8 if state[0] else 0] = 10.0
        return StepOutput(logits=logits, state=state, p_halt=torch.tensor([0.99 if state[0] else self.benign_halt]))


def gateway(**kw) -> Gateway:
    kw.setdefault("meter_every", 0)
    return Gateway(kw.pop("model", StubModel()), STATS, NAMES, shortcut="relative", **kw)


def scenario(packets, labels=None) -> Scenario:
    """A scenario of hand-built packets; `labels[i]` is the class of packet i's flow (flows by 5-tuple)."""
    from spiky.data.flows.builder import flow_key

    flows, sim = {}, []
    ids: dict = {}
    for i, r in enumerate(packets):
        fid = ids.setdefault(flow_key(r), len(ids))
        label = labels[i] if labels else 0
        flows.setdefault(fid, {"label": label, "split": "test", "capture": "t", "component": 0})
        sim.append(SimPacket(r, payload_of(r), fid, flows[fid]["label"], True))
    return Scenario("T", "test", "", NAMES, sim, flows, phases=[], meta={"components": [{"class": "Normal"}]})


# ---- address plan ----------------------------------------------------------------------------------------------
def test_interface_binding_is_the_inverse_of_mac_of():
    for ip in (EDGE, SENSOR, ATTACKER, "10.0.9.200"):
        assert network.bound_ip(network.mac_of(ip)) == ip
    assert network.bound_ip("02:ff:ca:8e:17:69") is None


def test_spoofed_sources():
    own = pkt(0, ATTACKER, EDGE)
    forged_public = pkt(0, "144.236.161.146", EDGE, src_mac=network.mac_of(ATTACKER))
    forged_lan = pkt(0, "10.0.9.145", EDGE, src_mac=network.mac_of(ATTACKER))
    from_internet = pkt(0, "8.8.8.8", EDGE)                      # arrives through the router
    assert not network.spoofed(own) and not network.spoofed(from_internet)
    assert network.spoofed(forged_public) and network.spoofed(forged_lan)
    assert network.source_device(forged_public) == "attacker0" == network.source_device(forged_lan)
    assert network.source_device(from_internet) == "internet"


def test_address_map_roles():
    amap = network.AddressMap("SQL_injection_attack", attacker=1)
    amap.learn([pkt(0, "192.168.0.170", "192.168.0.128", dport=80)])
    assert amap.ip("192.168.0.170") == network.attacker_ip(1) and amap.ip("192.168.0.128") == EDGE
    # every frame of the attacker's interface keeps that interface, whatever source it claims
    assert amap.mac(network.ORIG_ATTACKER_MAC, "9.9.9.9", "9.9.9.9") == network.mac_of(network.attacker_ip(1))
    assert amap.mac(network.ORIG_ROUTER_MAC, "9.9.9.9", "9.9.9.9") == network.ROUTER_MAC

    sensor = network.AddressMap("Temperature_and_Humidity")
    sensor.learn([pkt(0, "192.168.1.5", "192.168.1.9", dport=1883),
                  pkt(0, "192.168.1.5", "192.168.1.1", dport=53, proto="udp")])
    assert sensor.ip("192.168.1.9") == EDGE and sensor.ip("192.168.1.1") == ROUTER
    assert sensor.ip("192.168.1.5") == network.DEVICES["temp"].ip


def test_rewriting_addresses_does_not_change_the_model_input():
    """The model reads header features and masked bytes; neither depends on addresses."""
    a = pkt(1.0, "192.168.0.170", "192.168.0.128", flags=PSH | ACK, payload=b"GET /index.php?id=1 HTTP/1.1\r\n")
    b = copy.copy(a)
    b.src, b.dst = ATTACKER, EDGE
    b.src_mac, b.dst_mac = network.mac_of(ATTACKER), network.EDGE_MAC
    np.testing.assert_array_equal(masked_bytes(a), masked_bytes(b))
    np.testing.assert_array_equal(packet_features(a, 0.5, a.src), packet_features(b, 0.5, b.src))


# ---- scenario files --------------------------------------------------------------------------------------------
def test_scenario_round_trip(tmp_path):
    packets = [pkt(0.0, SENSOR, EDGE, dport=1883), pkt(0.1, EDGE, SENSOR, sport=1883, dport=40000, flags=SYN | ACK),
               http(0.2, ATTACKER, b"GET /?q=" + b"x" * 700 + b" HTTP/1.1\r\n\r\n")]
    sc = scenario(packets, labels=[0, 0, 8])
    back = load(save(sc, tmp_path / "t.json.gz"))
    assert [(p.flow, p.label, p.test) for p in back.packets] == [(p.flow, p.label, p.test) for p in sc.packets]
    for x, y in zip(sc.packets, back.packets, strict=True):
        assert (x.rec.src, x.rec.dst, x.rec.sport, x.rec.dport, x.rec.tcp_flags, x.rec.payload_len) == \
               (y.rec.src, y.rec.dst, y.rec.sport, y.rec.dport, y.rec.tcp_flags, y.rec.payload_len)
        np.testing.assert_array_equal(masked_bytes(x.rec), masked_bytes(y.rec))     # the stored bytes are enough
        np.testing.assert_array_equal(packet_features(x.rec, None, x.rec.src), packet_features(y.rec, None, y.rec.src))
    assert back.packets[2].payload == sc.packets[2].payload and len(back.packets[2].payload) == 600


# ---- gateway ---------------------------------------------------------------------------------------------------
def test_gateway_alerts_blocks_and_drops():
    gw = gateway()
    v1 = gw.process(pkt(0.0, ATTACKER, EDGE))
    assert v1.action == "forward" and v1.alert is None and v1.t == 0
    v2 = gw.process(http(0.1, ATTACKER, b"EVIL"))
    assert v2.alert["class"] == 8 and v2.alert["packets"] == 2
    assert v2.block == {"kind": "host quarantine", "target": ATTACKER}
    assert v2.action == "drop"                                   # inline: the alerting packet is held
    v3 = gw.process(pkt(0.2, ATTACKER, EDGE, sport=41000))
    assert v3.action == "drop" and v3.t == -1                    # dropped by the filter, not inspected
    assert gw.process(pkt(0.3, SENSOR, EDGE, dport=1883)).action == "forward"


def test_gateway_alert_only_mode_drops_nothing():
    gw = gateway(ips=False)
    gw.process(pkt(0.0, ATTACKER, EDGE))
    v = gw.process(http(0.1, ATTACKER, b"EVIL"))
    assert v.alert is not None and v.block is None and v.action == "forward"
    assert gw.process(pkt(0.2, ATTACKER, EDGE, sport=41000)).action == "forward"


def test_gateway_never_quarantines_a_protected_asset():
    gw = gateway()
    # the flow starts at the edge server (an answer whose request was not seen): the peer is blocked instead
    v = gw.process(pkt(0.0, EDGE, ATTACKER, sport=80, dport=40000, flags=PSH | ACK, payload=b"EVIL"))
    assert v.block["target"] == ATTACKER
    assert EDGE not in gw.blocked_hosts and ROUTER not in gw.blocked_hosts


def test_gateway_holds_a_forging_interface_to_its_own_address():
    gw = gateway()
    nic = network.mac_of(ATTACKER)
    v = gw.process(pkt(0.0, "144.236.161.146", EDGE, flags=PSH | ACK, payload=b"EVIL", src_mac=nic))
    assert v.block == {"kind": "anti-spoofing filter", "target": nic}
    assert gw.process(pkt(0.1, "77.1.2.3", EDGE, src_mac=nic)).action == "drop"        # another forged source
    assert gw.process(pkt(0.2, "10.0.9.50", EDGE, src_mac=nic)).action == "drop"       # a forged LAN source
    assert gw.process(pkt(0.3, ATTACKER, EDGE)).action == "forward"                    # its own address still works
    assert gw.process(pkt(0.4, "8.8.8.8", EDGE)).action == "forward"                   # the real Internet too


def test_gateway_flow_table_is_bounded_and_decide_once_stops_reading():
    gw = gateway(max_flows=3)
    for i in range(10):
        gw.process(pkt(i * 0.01, SENSOR, EDGE, sport=50000 + i, dport=1883))
    assert len(gw.flows) == 3 and gw.counters["evicted"] == 7

    model = StubModel(benign_halt=0.99)
    gw = gateway(model=model, policy="decide_once")
    for i in range(5):
        gw.process(pkt(i * 0.01, SENSOR, EDGE, dport=1883, flags=ACK))
    assert model.steps == 1                                       # decided benign at the first packet

    model = StubModel(benign_halt=0.99)
    gw = gateway(model=model, policy="monitor")
    for i in range(5):
        gw.process(pkt(i * 0.01, SENSOR, EDGE, dport=1883, flags=ACK))
    assert model.steps == 5                                       # monitoring keeps reading


def test_gateway_closes_a_flow_on_fin():
    gw = gateway()
    gw.process(pkt(0.0, SENSOR, EDGE, dport=1883))
    assert len(gw.flows) == 1
    assert gw.process(pkt(0.1, SENSOR, EDGE, dport=1883, flags=FIN | ACK)).closed and len(gw.flows) == 0


# ---- rules -----------------------------------------------------------------------------------------------------
def test_rules_allow_the_networks_own_services():
    eng = RuleEngine()
    assert eng.process(pkt(0.0, SENSOR, EDGE, dport=1883)).action == "forward"
    assert eng.process(pkt(0.1, EDGE, SENSOR, sport=1883, dport=40000, flags=SYN | ACK)).action == "forward"
    assert eng.process(pkt(0.2, SENSOR, ROUTER, sport=5000, dport=53, proto="udp")).action == "forward"
    assert not eng.counters["dropped"]


def test_rules_firewall():
    eng = RuleEngine()
    v = eng.process(pkt(0.0, SENSOR, "10.0.0.12", dport=23))                     # device to device telnet
    assert v.hits == ["FW-02"] and v.action == "drop"
    v = eng.process(pkt(0.1, "144.236.161.146", EDGE, src_mac=network.mac_of(ATTACKER)))
    assert v.hits == ["FW-01"] and v.action == "drop"
    v = eng.process(pkt(0.2, "10.0.9.77", EDGE, src_mac=network.mac_of(ATTACKER)))
    assert v.hits == ["FW-01"]


@pytest.mark.parametrize("request_line, rule", [
    (b"GET /item.php?id=1%27%20UNION%20SELECT%20user,pass%20FROM%20users HTTP/1.1\r\nHost: x\r\n\r\n", "SIG-SQLI"),
    (b"GET /search?q=%3Cscript%3Ealert(1)%3C/script%3E HTTP/1.1\r\nHost: x\r\n\r\n", "SIG-XSS"),
    (b"GET /view?file=../../../../etc/passwd HTTP/1.1\r\nHost: x\r\n\r\n", "SIG-TRAV"),
    (b"GET / HTTP/1.1\r\nHost: x\r\nUser-Agent: sqlmap/1.4.7#stable (http://sqlmap.org)\r\n\r\n", "SIG-TOOL"),
    (b"TRACE / HTTP/1.1\r\nHost: x\r\n\r\n", "SIG-TRACE"),
])
def test_rules_signatures(request_line, rule):
    eng = RuleEngine()
    r = http(0.0, ATTACKER, request_line)
    v = eng.process(r, payload_of(r))
    assert rule in v.hits and v.action == "drop"
    assert v.block == {"kind": "host quarantine", "target": ATTACKER}
    assert eng.process(pkt(1.0, ATTACKER, EDGE, sport=41000)).action == "drop"   # quarantined


def test_rules_ignore_an_ordinary_request_and_alert_only_mode_drops_nothing():
    eng = RuleEngine()
    r = http(0.0, SENSOR, b"GET /dashboard?page=2 HTTP/1.1\r\nHost: x\r\nUser-Agent: Mozilla/5.0\r\n\r\n")
    assert eng.process(r, payload_of(r)).hits == []
    ids = RuleEngine(ips=False)
    r = http(0.0, ATTACKER, b"GET /?id=1%20UNION%20SELECT%201 HTTP/1.1\r\n\r\n")
    v = ids.process(r, payload_of(r))
    assert "SIG-SQLI" in v.hits and v.action == "forward" and v.block is None


def test_rules_syn_flood_threshold():
    eng = RuleEngine(ips=False)
    fired = [i for i in range(150) if "THR-SYN" in eng.process(pkt(i * 0.001, ATTACKER, EDGE, sport=20000 + i)).hits]
    assert fired[0] == 99 and fired[-1] == 149                    # from the 100th SYN inside one second


# ---- replay ----------------------------------------------------------------------------------------------------
def test_replay_does_not_send_the_answer_to_a_dropped_request():
    packets = [
        http(0.0, ATTACKER, b"EVIL"),                                              # alerts at once, is dropped
        pkt(0.1, EDGE, ATTACKER, sport=80, dport=40000, flags=PSH | ACK, payload=b"HTTP/1.1 200 OK"),
        pkt(0.2, SENSOR, EDGE, dport=1883), pkt(0.3, EDGE, SENSOR, sport=1883, dport=40000, flags=SYN | ACK),
    ]
    packets[0].tcp_flags = SYN                                                     # the flow's opening packet
    sc = scenario(packets, labels=[8, 8, 0, 0])
    r = replay(sc, Pipeline("spiky", ips=True, gateway=gateway()))
    assert r.unsent.tolist() == [False, True, False, False]
    attack, benign = r.flows[0], r.flows[1]
    assert (attack["n"], attack["dropped"], attack["forwarded"], attack["unsent"]) == (1, 1, 0, 1)
    assert (benign["n"], benign["forwarded"], benign["unsent"]) == (2, 2, 0)
    assert attack["spiky_at"] == 1 and attack["spiky_class"] == 8 and benign["spiky_at"] is None

    r = replay(sc, Pipeline("spiky", ips=False, gateway=gateway(ips=False)))      # alert only: nothing changes
    assert not r.unsent.any() and r.flows[0]["forwarded"] == 2


def test_replay_jumps_straight_to_a_time():
    """A jump leaves out every packet before the target: none reaches the gateway, none is scored."""
    import time

    packets = [http(0.0, ATTACKER, b"EVIL")] + [pkt(30.0 + i, SENSOR, EDGE, dport=1883) for i in range(4)]
    packets[0].tcp_flags = SYN
    sc = scenario(packets, labels=[8, 0, 0, 0, 0])
    seen = []
    t0 = time.perf_counter()
    r = replay(sc, Pipeline("spiky", ips=True, gateway=gateway()), realtime=True, speed=1.0, seek=lambda: 31.5,
               on_packet=lambda i, sp, o, lag, fr: seen.append(time.perf_counter() - t0))
    assert len(seen) == 2 and not r.alerts and 0 not in r.flows     # the attack at 0 s and two packets left out
    assert r.flows[1]["n"] == 2
    assert seen[0] < 0.4                                # the replay lands on the first packet past the target
    assert 0.8 < seen[1] - seen[0] < 1.5                # and from there packets are paced again


def test_both_detectors_share_one_block():
    """A host blocked by the model is dropped before the rules look at it again."""
    packets = [http(0.0, ATTACKER, b"EVIL")]
    packets += [pkt(0.1 + i * 0.001, ATTACKER, EDGE, sport=30000 + i) for i in range(200)]
    sc = scenario(packets, labels=[8] * 201)
    pipe = Pipeline("both", ips=True, gateway=gateway())
    r = replay(sc, pipe)
    assert sum(f["forwarded"] for f in r.flows.values()) == 0
    assert [a["det"] for a in r.alerts] == ["spiky"]                              # no SYN-flood alert afterwards
    assert pipe.rules.counters["packets"] == 1


# ---- evasion ---------------------------------------------------------------------------------------------------
def test_user_agent_rewrite_keeps_lengths_and_the_model_input():
    req = b"GET /index.php?id=1 HTTP/1.1\r\nHost: 10.0.0.2\r\nUser-Agent: sqlmap/1.4.7#stable (http://sqlmap.org)\r\n\r\n"
    sc = scenario([http(0.0, ATTACKER, req), pkt(0.1, SENSOR, EDGE, dport=1883)], labels=[8, 0])
    out, n = perturb.rewrite_user_agent(sc)
    a, b = sc.packets[0], out.packets[0]
    assert n == 1 and len(b.payload) == len(a.payload) and b"sqlmap" not in b.payload and b"Mozilla" in b.payload
    assert len(b.rec.l3) == len(a.rec.l3)
    np.testing.assert_array_equal(masked_bytes(a.rec), masked_bytes(b.rec))
    eng = RuleEngine(ips=False)
    assert "SIG-TOOL" in eng.process(a.rec, a.payload).hits
    assert "SIG-TOOL" not in RuleEngine(ips=False).process(b.rec, b.payload).hits
    assert out.packets[1] is sc.packets[1]                                         # benign traffic untouched


def test_retiming_keeps_flows_and_order():
    packets = [pkt(10.0, ATTACKER, EDGE, sport=1000), pkt(10.5, ATTACKER, EDGE, sport=1000, flags=ACK),
               pkt(11.0, ATTACKER, EDGE, sport=1001), pkt(11.2, SENSOR, EDGE, dport=1883)]
    sc = scenario(packets, labels=[8, 8, 8, 0])
    slow = perturb.slow_and_low(sc, 20.0)
    by_flow = {}
    for sp in slow.packets:
        by_flow.setdefault(sp.flow, []).append(sp.rec.ts)
    assert by_flow[0] == pytest.approx([10.0, 10.5])              # first flow where it was, same timing inside
    assert by_flow[1] == pytest.approx([30.0])                    # 1 s after the first flow became 20 s
    assert by_flow[2] == pytest.approx([11.2])                    # benign untouched
    assert [sp.rec.ts for sp in slow.packets] == sorted(sp.rec.ts for sp in slow.packets)
    stretched = perturb.stretch_flows(sc, 10.0)
    assert sorted(sp.rec.ts for sp in stretched.packets if sp.flow == 0) == pytest.approx([10.0, 15.0])


def test_stretching_moves_a_connection_as_one_piece():
    """The flow builder cuts a connection at its FIN, so its last packets are a labelled flow of their own.
    Slowing the connection must keep them behind the FIN, or the flows no longer match the ground truth."""
    recs = [pkt(10.0, ATTACKER, EDGE, sport=1000), pkt(10.1, ATTACKER, EDGE, sport=1000, flags=FIN | ACK),
            pkt(10.2, EDGE, ATTACKER, sport=80, dport=1000, flags=FIN | ACK),
            pkt(10.3, ATTACKER, EDGE, sport=1000, flags=ACK)]
    ids = [0, 0, 1, 2]                    # as the flow builder cuts it: every FIN closes a flow
    flows = {f: {"label": 8, "split": "test", "capture": "t", "component": 0} for f in set(ids)}
    sim = [SimPacket(r, b"", f, 8, True) for r, f in zip(recs, ids, strict=True)]
    sc = Scenario("T", "test", "", NAMES, sim, flows, meta={"components": [{"class": "attack8"}]})
    out = perturb.stretch_flows(sc, 10.0)
    assert [sp.rec.ts for sp in out.packets] == pytest.approx([10.0, 11.0, 12.0, 13.0])
    assert [sp.flow for sp in out.packets] == ids and out.meta["flows_left_out"] == 0
