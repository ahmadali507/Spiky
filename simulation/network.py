"""The simulated IoT network: devices, addresses and the mapping from the captures onto it.

Edge-IIoTset was recorded on one testbed over several days: each sensor capture has its own subnet
(192.168.1.x, 192.168.7.x, ...), all of them with one sensor node publishing to one MQTT broker, and
the attack captures run between 192.168.0.170 (attacker) and 192.168.0.128 (the edge server). To replay
several captures as *one* network, every capture's hosts are mapped onto one address plan:

    10.0.0.1     router / DNS (uplink to the Internet)
    10.0.0.2     edge server: MQTT broker (1883), Modbus server (502), web dashboard (80)
    10.0.0.11+   one IoT device per sensor capture
    10.0.0.66+   the attacker's hosts (compromised machines inside the LAN; one per attack if a scenario
                 asks for it, so that blocking one attacker does not hide the next attack)
    10.0.9.x     other LAN hosts seen in the captures
    public IPs   unchanged (NTP, cloud services, and the forged sources of the floods)

Only the address fields of the packet records are rewritten. The model never sees addresses (the data
contract masks them), so its input is identical before and after; `simulation/tests` pins that.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

LAN = ipaddress.ip_network("10.0.0.0/16")
BROADCASTS = {"10.0.255.255", "255.255.255.255"}
ROUTER_IP, EDGE_IP = "10.0.0.1", "10.0.0.2"
ROUTER_MAC, EDGE_MAC = "02:00:0a:00:00:01", "02:00:0a:00:00:02"
N_ATTACKERS = 4                               # a scenario may use several attacker hosts (10.0.0.66 ...)

# the testbed's hardware (spiky/data/labels/edge_iiotset.py documents how these were pinned)
ORIG_ATTACKER_IP, ORIG_VICTIM_IP = "192.168.0.170", "192.168.0.128"
ORIG_ATTACKER_MAC = "d8:f2:ca:8e:17:69"      # also the machine the sensor nodes run on in normal traffic
ORIG_ROUTER_MAC = "48:f9:7c:f6:cb:a1"

IOT_SERVER_PORTS = {1883, 8883, 502, 5020}
WEB_PORT, DNS_PORT = 80, 53


@dataclass(frozen=True)
class Device:
    id: str
    name: str
    ip: str
    kind: str          # sensor | server | router | attacker | cloud | lan
    capture: str = ""  # the normal capture this device's traffic comes from


# device per normal capture (file stem) -> (id, display name, last address byte)
SENSORS = [
    ("Temperature_and_Humidity", "temp", "Temperature & humidity sensor", 11),
    ("Distance", "distance", "Ultrasonic distance sensor", 12),
    ("Flame_Sensor", "flame", "Flame sensor", 13),
    ("Heart_Rate", "heart", "Heart-rate sensor", 14),
    ("IR_Receiver", "ir", "IR receiver", 15),
    ("phValue", "ph", "pH sensor", 16),
    ("Soil_Moisture", "soil", "Soil-moisture sensor", 17),
    ("Sound_Sensor", "sound", "Sound sensor", 18),
    ("Water_Level", "water", "Water-level sensor", 19),
    ("Modbus", "modbus", "Modbus controller (PLC)", 20),
]

DEVICES: dict[str, Device] = {
    "router": Device("router", "Router / DNS", ROUTER_IP, "router"),
    "edge": Device("edge", "Edge server (MQTT, Modbus, web)", EDGE_IP, "server"),
    "internet": Device("internet", "Internet", "", "cloud"),
    "lan": Device("lan", "Other LAN hosts", "", "lan"),
}
for _stem, _id, _name, _b in SENSORS:
    DEVICES[_id] = Device(_id, _name, f"10.0.0.{_b}", "sensor", _stem)


def attacker_ip(n: int = 0) -> str:
    assert 0 <= n < N_ATTACKERS
    return f"10.0.0.{66 + n}"


for _n in range(N_ATTACKERS):
    DEVICES[f"attacker{_n}"] = Device(f"attacker{_n}", f"Attacker host {'ABCD'[_n]}", attacker_ip(_n), "attacker")
ATTACKER_IPS = {attacker_ip(n) for n in range(N_ATTACKERS)}

DEVICE_BY_IP = {d.ip: d.id for d in DEVICES.values() if d.ip}
SENSOR_BY_CAPTURE = {stem: _id for stem, _id, _n, _b in SENSORS}
PROTECTED = {ROUTER_IP, EDGE_IP}      # assets an automatic block must never cut off


def mac_of(ip: str) -> str:
    """Deterministic MAC of a simulated LAN address."""
    a = ipaddress.ip_address(ip).packed
    return "02:00:" + ":".join(f"{b:02x}" for b in a)


def is_lan(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip) in LAN
    except ValueError:
        return False


def is_group(ip: str) -> bool:
    """Multicast, broadcast, unspecified or link-local destination: LAN chatter, not a host."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return True                       # a MAC (ARP flows are keyed by MAC)
    return a.is_multicast or a.is_unspecified or a.is_link_local or ip in BROADCASTS


def device_of(ip: str) -> str:
    """Topology node an address is drawn at."""
    if ip in DEVICE_BY_IP:
        return DEVICE_BY_IP[ip]
    if is_group(ip) or is_lan(ip):
        return "lan"
    return "internet"


DEVICE_BY_MAC = {mac_of(d.ip): d.id for d in DEVICES.values() if d.ip}


def bound_ip(mac: str) -> str | None:
    """The address a LAN interface was given (the gateway's DHCP-snooping table). In the simulation every
    LAN interface's MAC is derived from its address, so the table is the inverse of `mac_of`."""
    if not mac.startswith("02:00:"):
        return None
    return ".".join(str(int(b, 16)) for b in mac.split(":")[2:])


def spoofed(rec) -> bool:
    """IP source guard: an IPv4 source that its interface cannot own. The interface is bound to another
    address, or the address is not on this LAN and the frame did not come from the router, or it is a
    broadcast or multicast address."""
    if rec.proto == "arp" or not rec.src_mac or rec.src_mac == ROUTER_MAC:
        return False
    try:
        a = ipaddress.ip_address(rec.src)
    except ValueError:
        return False
    if a.version != 4 or a.is_unspecified or a.is_link_local:
        return False                      # IPv6 is not bound here; 0.0.0.0 and 169.254/16 are a host starting up
    if a.is_multicast or rec.src in BROADCASTS:
        return True                       # never a legitimate source
    bound = bound_ip(rec.src_mac)
    return (bound is not None and bound != rec.src) or a not in LAN


def source_device(rec) -> str:
    """Topology node a packet is drawn as leaving. A forged public source is drawn at the interface the
    frame really entered on (its source MAC), which is how a flood from inside the LAN shows up."""
    dev = device_of(rec.src)
    if dev == "internet":
        via = DEVICE_BY_MAC.get(getattr(rec, "src_mac", ""), "router")
        return dev if via == "router" else via
    if dev == "lan" and spoofed(rec):
        return DEVICE_BY_MAC.get(rec.src_mac, dev)
    return dev


class AddressMap:
    """Original capture address -> simulated address, for one capture.

    Roles come from the traffic itself: the endpoint that serves an IoT port (MQTT, Modbus) or the web
    port is the edge server, the DNS server is the router, the testbed's attacker is the attacker, and in
    a sensor capture every other private host that talks to the edge server is that capture's device."""

    def __init__(self, capture_stem: str, attacker: int = 0):
        self.capture = capture_stem
        self.device_ip = DEVICES[SENSOR_BY_CAPTURE[capture_stem]].ip if capture_stem in SENSOR_BY_CAPTURE else None
        self.attacker_ip = attacker_ip(attacker)
        self.map: dict[str, str] = {ORIG_ATTACKER_IP: self.attacker_ip}
        if self.device_ip is None:
            self.map[ORIG_VICTIM_IP] = EDGE_IP        # attack captures: the victim is the edge server
        self._servers, self._routers, self._clients = set(), set(), set()

    def observe(self, p) -> None:
        """Role evidence from one packet record of the capture (any packet, chosen for the scenario or not)."""
        if p.proto not in ("tcp", "udp"):
            return
        for ip, port, peer in ((p.src, p.sport, p.dst), (p.dst, p.dport, p.src)):
            if port in IOT_SERVER_PORTS or (port == WEB_PORT and p.proto == "tcp"):
                self._servers.add(ip)
                self._clients.add(peer)
            elif port == DNS_PORT and _private(ip):
                self._routers.add(ip)

    def finalize(self) -> None:
        """Fix the roles: servers of the IoT and web ports are the edge server, DNS servers the router, and
        in a sensor capture the private clients of the edge server are that capture's device."""
        for ip in sorted(self._servers):
            if _private(ip):
                self.map.setdefault(ip, EDGE_IP)
        for ip in sorted(self._routers):
            self.map.setdefault(ip, ROUTER_IP)
        if self.device_ip:
            for ip in sorted(self._clients):
                if _private(ip):
                    self.map.setdefault(ip, self.device_ip)

    def learn(self, packets) -> None:
        for p in packets:
            self.observe(p)
        self.finalize()

    def ip(self, addr: str) -> str:
        if addr in self.map:
            return self.map[addr]
        try:
            a = ipaddress.ip_address(addr)
        except ValueError:
            return addr                                   # a MAC address (ARP flow endpoints)
        if a.version == 4 and a.is_private and not a.is_link_local:
            b = a.packed
            if b[3] == 255:
                return "10.0.255.255"                     # subnet broadcast
            self.map[addr] = f"10.0.9.{b[3]}"             # another LAN host
            return self.map[addr]
        return addr                                       # public, multicast, IPv6: unchanged

    def mac(self, orig_mac: str, sim_ip: str, orig_ip: str) -> str:
        """Simulated source/destination MAC of a frame. In an attack capture, every frame of the attacker's
        interface keeps that interface, whatever source address it claims (the floods forge theirs). Any
        other LAN address gets its own MAC, and a public address keeps the hop it came through."""
        if not orig_mac:
            return ""
        if orig_mac == "ff:ff:ff:ff:ff:ff" or orig_mac.startswith(("01:00:5e", "33:33")):
            return orig_mac
        if orig_mac == ORIG_ATTACKER_MAC and self.device_ip is None:
            return mac_of(self.attacker_ip)               # (in a sensor capture this machine is the sensor node)
        if is_lan(sim_ip):
            return mac_of(sim_ip)
        if orig_mac == ORIG_ROUTER_MAC:
            return ROUTER_MAC
        return "02:ff:" + orig_mac[6:]                    # some other interface, kept distinct


def _private(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.version == 4 and a.is_private and not a.is_link_local and not a.is_multicast
