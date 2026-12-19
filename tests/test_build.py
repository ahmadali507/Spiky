"""Real-dataset labelling rules and the parallel streaming build (spiky/data/build.py)."""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pytest

from spiky.data.flows.builder import ClosedFlow, build_flows, flow_key
from spiky.data.labels import edge_iiotset as edge
from spiky.data.labels.base import CaptureInfo
from spiky.data.pcap.reader import PacketRecord

dpkt = pytest.importorskip("dpkt")
from spiky.data.pcap import capture_time_range, iter_packets  # noqa: E402
from tests.data.make_pcap import write_test_pcap  # noqa: E402


def _pkt(src, dst, proto="tcp", sport=1000, dport=80, ts=0.0, src_mac="", dst_mac="", l3=b""):
    return PacketRecord(ts=ts, wire_len=60, src_mac=src_mac, dst_mac=dst_mac, proto=proto, src=src, dst=dst,
                        sport=sport, dport=dport, l3=l3)


def _flow(*pkts) -> ClosedFlow:
    p0 = pkts[0]
    return ClosedFlow(key=flow_key(p0), capture="c", start_ts=p0.ts, end_ts=pkts[-1].ts, packets=list(pkts),
                      flow_len=len(pkts), first_src=p0.src)


def _cap(label, name="x.pcap", **extra):
    return CaptureInfo(path=Path(name), dataset="d", capture_label=label, extra=extra)


# ------------------------------------------------------------------------------------------ Edge-IIoTset
def test_edge_capture_classes_from_archive_layout():
    root = Path("Edge-IIoTset dataset")
    files = {"Backdoor_attack.pcap": "Backdoor", "DDoS HTTP Flood Attacks.pcap": "DDoS_HTTP",
             "DDoS ICMP Flood Attacks.pcap": "DDoS_ICMP", "DDoS TCP SYN Flood Attacks.pcap": "DDoS_TCP",
             "DDoS UDP Flood Attacks.pcap": "DDoS_UDP", "MITM (ARP spoofing + DNS) Attack.pcap": "MITM",
             "OS Fingerprinting attack.pcap": "OS_Fingerprinting", "Password attacks.pcap": "Password",
             "Port Scanning attack.pcap": "Port_Scanning", "Ransomware attack.pcap": "Ransomware",
             "SQL injection attack.pcap": "SQL_injection", "Uploading attack.pcap": "Uploading",
             "Vulnerability scanner attack.pcap": "Vulnerability_scanner", "XSS attacks.pcap": "XSS"}
    for name, cls in files.items():
        assert edge.class_of_capture(root / "Attack traffic" / name) == cls
        assert cls in edge.FINE_CLASSES
    assert edge.class_of_capture(root / "Normal traffic" / "Modbus" / "Modbus.pcap") == "Normal"
    with pytest.raises(KeyError):
        edge.class_of_capture(root / "Attack traffic" / "Something new.pcap")


def test_edge_rules_pair_flood_mitm_and_background():
    lab = edge.EdgeIIoTLabeler()
    v, a, mac = edge.VICTIM_IP, "192.168.0.170", edge.ATTACKER_MAC
    assert lab.label(_flow(_pkt(v, "192.168.0.101")), _cap("Normal"))[0] == "Normal"
    assert lab.label(_flow(_pkt(a, v)), _cap("XSS"))[0] == "XSS"
    # a victim flow to another host in an attack capture is unknown: dropped, never Normal
    assert lab.label(_flow(_pkt(v, "192.168.0.101")), _cap("XSS"))[0] is None
    assert lab.label(_flow(_pkt(a, "224.0.0.251", proto="udp")), _cap("XSS"))[0] is None
    assert lab.label(_flow(_pkt("fe80::1", "fe80::2")), _cap("XSS"))[0] is None
    spoofed = _flow(_pkt("45.1.2.3", v, proto="udp", src_mac=mac))
    assert lab.label(spoofed, _cap("DDoS_UDP"))[0] == "DDoS_UDP"
    assert lab.label(spoofed, _cap("XSS"))[0] is None                      # spoof rule only in floods
    # the attacker machine's other testbed address is not a forged source
    assert lab.label(_flow(_pkt("192.168.0.101", v, proto="udp", src_mac=mac)), _cap("DDoS_UDP"))[0] is None
    # a forged-looking source from another MAC (e.g. the router) is not the attacker
    assert lab.label(_flow(_pkt("45.1.2.3", v, src_mac="48:f9:7c:f6:cb:a1")), _cap("DDoS_TCP"))[0] is None

    def arp(sender_ip):
        l3 = bytes(14) + bytes(map(int, sender_ip.split("."))) + bytes(10)
        return _flow(_pkt(mac, "dc:a6:32:fb:69:b5", proto="arp", src_mac=mac, l3=l3))

    assert edge.arp_sender_ip(arp("192.168.0.1").packets[0].l3) == "192.168.0.1"
    assert lab.label(arp("192.168.0.1"), _cap("MITM"))[0] == "MITM"        # claims the gateway's IP
    assert lab.label(arp("192.168.0.170"), _cap("MITM"))[0] is None         # its own IP: ordinary ARP
    assert lab.label(arp("192.168.0.1"), _cap("XSS"))[0] is None


def test_capture_time_range_matches_a_full_pass(tmp_path):
    p = tmp_path / "t.pcap"
    write_test_pcap(p)
    ts = [r.ts for r in iter_packets(p)]
    assert capture_time_range(p) == pytest.approx((min(ts), max(ts)))


# ------------------------------------------------------------------------------------------ build
def _write_edge_like(root: Path) -> None:
    """A tiny Edge-IIoTset-shaped archive: one normal sensor capture, one XSS and one UDP-flood capture."""

    def eth(ip, src_mac="aa:aa:aa:aa:aa:01"):
        e = dpkt.ethernet.Ethernet(src=bytes.fromhex(src_mac.replace(":", "")), dst=b"\x02" * 6)
        e.data = ip
        return bytes(e)

    def ip4(s):
        return bytes(map(int, s.split(".")))

    def tcp(src, dst, sport, dport, flags, payload=b""):
        t = dpkt.tcp.TCP(sport=sport, dport=dport, flags=flags, win=512)
        t.data = payload
        ip = dpkt.ip.IP(src=ip4(src), dst=ip4(dst), p=dpkt.ip.IP_PROTO_TCP, ttl=64)
        ip.data = t
        ip.len = len(ip)
        return eth(ip)

    def udp(src, dst, payload, mac):
        u = dpkt.udp.UDP(sport=1234, dport=9999)
        u.data = payload
        u.ulen = len(u)
        ip = dpkt.ip.IP(src=ip4(src), dst=ip4(dst), p=dpkt.ip.IP_PROTO_UDP, ttl=64)
        ip.data = u
        ip.len = len(ip)
        return eth(ip, mac)

    def write(path: Path, frames):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            w = dpkt.pcap.Writer(f)
            for ts, fr in frames:
                w.writepkt(fr, ts=ts)

    A, V = "192.168.0.170", "192.168.0.128"
    F, S, PA = dpkt.tcp.TH_FIN | dpkt.tcp.TH_ACK, dpkt.tcp.TH_SYN, dpkt.tcp.TH_PUSH | dpkt.tcp.TH_ACK

    def sessions(src, dst, n, t0, tag):
        frames = []
        for i in range(n):
            t = t0 + 10.0 * i
            body = f"{tag} {i % 7}".encode() * (1 + i % 3)   # repeats -> exact duplicates for the de-dup
            frames += [(t, tcp(src, dst, 40000 + i, 80, S)), (t + 0.01, tcp(src, dst, 40000 + i, 80, PA, body)),
                       (t + 0.02, tcp(src, dst, 40000 + i, 80, F))]
        return frames

    write(root / "Normal traffic" / "Sensor" / "Sensor.pcap", sessions(V, "192.168.0.101", 40, 0.0, "temp"))
    xss = sessions(A, V, 30, 0.0, "<script>") + [(5.0, udp(A, "224.0.0.251", b"mdns", "aa:aa:aa:aa:aa:03"))]
    write(root / "Attack traffic" / "XSS attacks.pcap", sorted(xss, key=lambda x: x[0]))
    flood = [(0.5 * i, udp(f"45.0.{i // 250}.{i % 250}", V, b"x" * (i % 5), edge.ATTACKER_MAC)) for i in range(60)]
    flood.append((1.0, udp("192.168.0.101", V, b"sensor", edge.ATTACKER_MAC)))   # not forged -> dropped
    write(root / "Attack traffic" / "DDoS UDP Flood Attacks.pcap", sorted(flood, key=lambda x: x[0]))


def _spec(tmp_path, root, workers, **kw):
    from spiky.data.build import BuildSpec

    kw.setdefault("min_flows_per_split", 1)   # the tiny archive has few flows per class; exclusion has its own test
    return BuildSpec(name="edge_iiotset", raw_dir=str(root), out_dir=str(tmp_path / "out"),
                     interim_dir=str(tmp_path / "interim"), workers=workers,
                     audit_path=str(tmp_path / "audit.md"), **kw)


def _cnt(meta, split, name, key="class_counts"):
    """Count of a class by name (classes left out of the build count 0)."""
    fc = meta["fine_classes"]
    return meta[key][split][fc.index(name)] if name in fc else 0


def test_streaming_build_matches_in_memory_semantics(tmp_path):
    from spiky.data.build import build
    from spiky.data.flows import flow_arrays
    from spiky.data.shards import validate_dataset
    from spiky.data.splits import dedup_mask, sequence_hashes, unique_time_blocked_split

    root = tmp_path / "Edge-IIoTset dataset"
    _write_edge_like(root)
    spec = _spec(tmp_path, root, workers=2, cap_per_class=10**6, eval_cap_per_class=None)
    meta = build(spec, log=lambda m: None)
    assert validate_dataset(spec.out_dir) == {"meta.json": [], "train.npz": [], "val.npz": [], "test.npz": []}

    # reference: the original in-memory pipeline over the same flows
    lab = edge.EdgeIIoTLabeler()
    fine = edge.FINE_CLASSES
    rows = []
    for ci, cap in enumerate(edge.captures(root)):
        for f in build_flows(iter_packets(cap.path), cap.name):
            name, _ = lab.label(f, cap)
            if name is not None:
                rows.append((flow_arrays(f), fine.index(name), f.start_ts, ci))
    n = len(rows)
    header = np.zeros((n, 64, 19), np.float32)
    raw = np.zeros((n, 64, 64), np.uint8)
    length = np.array([r[0]["length"] for r in rows])
    for i, r in enumerate(rows):
        header[i, : length[i]] = r[0]["header"]
        raw[i, : length[i]] = r[0]["raw_bytes"]
    label = np.array([r[1] for r in rows])
    hashes = sequence_hashes(header, raw, length, label)
    group = np.array([r[3] for r in rows]) * len(fine) + label
    split = unique_time_blocked_split(hashes, np.array([r[2] for r in rows]), group)
    keep = dedup_mask(hashes, split)
    present = [c for c in range(len(fine)) if all((keep & (split == s) & (label == c)).any() for s in range(3))]
    assert meta["fine_classes"] == [fine[c] for c in present]       # classes with no flow in some split left out
    for s, name in enumerate(("train", "val", "test")):
        ref = np.bincount(label[keep & (split == s)], minlength=len(fine))[present].tolist()
        assert meta["class_counts"][name] == ref, name
        assert meta["natural_counts_after_dedup"][name] == ref, name
    in_present = np.isin(label, present)
    assert meta["n_flows_labelled"] == n and meta["n_flows_after_dedup"] == int((keep & in_present).sum())
    assert sum(meta["class_counts"]["train"]) > 0 and _cnt(meta, "train", "DDoS_UDP") > 0
    _, occ = dedup_mask(hashes, split, return_counts=True)
    for s, name in enumerate(("train", "val", "test")):
        with np.load(Path(spec.out_dir) / f"{name}.npz") as z:  # uncapped: every distinct flow stands for itself
            assert np.allclose(z["weight_distinct"], 1.0) and z["capture_id"].max() < len(meta["captures"])
            w = np.bincount(z["label"], z["weight"].astype(np.float64), minlength=len(present))
        sel = keep & (split == s)                               # `weight` adds back the repeats dedup removed
        ref = [int(occ[sel & (label == c)].sum()) for c in present]
        assert np.allclose(w, ref) and meta["natural_occurrence_counts"][name] == ref, name
    assert Path(spec.audit_path).exists()
    assert "background (multicast" in Path(spec.audit_path).read_text(encoding="utf-8")

    # second run: every capture comes from the cache, and the shards are identical
    with np.load(Path(spec.out_dir) / "train.npz") as z:
        before = {k: z[k].copy() for k in z.files}
    logs = []
    build(spec, log=logs.append)
    assert sum("cached" in m for m in logs) == 3
    with np.load(Path(spec.out_dir) / "train.npz") as z:
        assert all(np.array_equal(before[k], z[k]) for k in z.files)


def test_caps_and_reservoir_bound_the_output(tmp_path):
    from spiky.data.build import build

    root = tmp_path / "Edge-IIoTset dataset"
    _write_edge_like(root)
    spec = _spec(tmp_path, root, workers=1, cap_per_class=5, eval_cap_per_class=2, reservoir_per_class=8)
    meta = build(spec, log=lambda m: None)
    assert max(meta["class_counts"]["train"]) <= 5
    assert max(meta["class_counts"]["val"] + meta["class_counts"]["test"]) <= 2
    # weights: each written flow stands for natural / written flows of its (capture, class, split)
    for split in ("train", "val", "test"):
        with np.load(Path(spec.out_dir) / f"{split}.npz") as z:
            w, y = z["weight_distinct"].astype(np.float64), z["label"]
        for c, nat in enumerate(meta["natural_counts_after_dedup"][split]):
            lost = sum(meta["unrepresented_natural_flows"][why][split][c] for why in ("no_stored_copy", "cap"))
            assert abs(w[y == c].sum() + lost - nat) < 1e-3 * max(nat, 1) + 1e-6, (split, c)
    for d in Path(spec.interim_dir).iterdir():
        with np.load(d / "flows.npz") as z:
            for c in np.unique(z["label"]):
                assert (z["label"] == c).sum() <= 8
        s = json.loads((d / "audit.json").read_text(encoding="utf-8"))
        assert all(v <= 8 for v in s["stored_per_class"].values())


def test_constant_train_feature_cannot_overflow_float16(tmp_path):
    """A feature constant on train used to get std 1e-6, so any other value became inf in float16."""
    from spiky.data.contract import HEADER_INDEX
    from spiky.data.normalize import apply_normalizer, fit_normalizer
    from spiky.data.shards import validate_shard, write_split

    h = np.zeros((4, 64, 19), np.float32)
    h[:, :, HEADER_INDEX["ip_hdr_len"]] = 20.0
    length = np.full(4, 64)
    stats = fit_normalizer(h, length)
    val = h.copy()
    val[:, :, HEADER_INDEX["ip_hdr_len"]] = 60.0
    z = apply_normalizer(val, stats)
    assert np.isfinite(z.astype(np.float16)).all() and abs(z[0, 0, HEADER_INDEX["ip_hdr_len"]]) == 40.0
    bad = {"header": np.full((1, 64, 19), 1e6, np.float32), "raw_bytes": np.zeros((1, 64, 64), np.uint8),
           "length": np.array([64]), "flow_len": np.array([64]), "label": np.array([0]),
           "shared_label": np.array([0])}
    with np.errstate(over="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        write_split(tmp_path / "bad.npz", bad)
    assert any("inf" in p for p in validate_shard(tmp_path / "bad.npz"))


def test_flow_order_split_survives_idle_gaps():
    """One early flow, then a burst at the end of a long capture (Edge-IIoTset ransomware)."""
    from spiky.data.splits import TEST, TRAIN, VAL, time_blocked_split

    ts = np.concatenate([[0.0], 1_000_000.0 + np.arange(99.0)])
    cap = np.zeros(100, int)
    by_span = time_blocked_split(ts, cap, by="span")
    assert (by_span == TRAIN).sum() == 1                     # the degenerate split this replaces
    by_flows = time_blocked_split(ts, cap, by="flows")
    assert [(by_flows == s).sum() for s in (TRAIN, VAL, TEST)] == [70, 15, 15]
    assert ts[by_flows == TRAIN].max() < ts[by_flows == VAL].min() <= ts[by_flows == VAL].max() < ts[by_flows == TEST].min()


def test_truncated_capture_is_detected_and_skipped(tmp_path):
    """A download that stopped early keeps its final name; the build must skip it, not crash or use it."""
    from spiky.data.build import build
    from spiky.data.pcap import capture_integrity

    root = tmp_path / "Edge-IIoTset dataset"
    _write_edge_like(root)
    for p in root.rglob("*.pcap"):
        assert capture_integrity(p)[0], p
    xss = root / "Attack traffic" / "XSS attacks.pcap"
    data = xss.read_bytes()
    xss.write_bytes(data[: len(data) - 7])
    ok, n, detail = capture_integrity(xss)
    assert not ok and n > 0 and "cut" in detail
    assert sum(1 for _ in iter_packets(xss, max_records=n)) == n
    logs = []
    meta = build(_spec(tmp_path, root, workers=1, on_truncated="skip"), log=logs.append)
    assert any("SKIPPED" in m for m in logs)
    assert list(meta["skipped_captures"]) == ["XSS attacks.pcap"]
    assert _cnt(meta, "train", "XSS") == 0
    logs = []
    meta = build(_spec(tmp_path, root, workers=1, on_truncated="prefix"), log=logs.append)
    assert any("PARTIAL FILE" in m for m in logs) and list(meta["partial_captures"]) == ["XSS attacks.pcap"]
    assert _cnt(meta, "train", "XSS") > 0
    assert "Incomplete captures" in Path(tmp_path / "audit.md").read_text(encoding="utf-8")
    xss.write_bytes(data)                                   # the fixed file is picked up on the next run
    meta = build(_spec(tmp_path, root, workers=1), log=lambda m: None)
    assert meta["skipped_captures"] == {} and meta["partial_captures"] == {}


def test_a_failing_capture_is_named_and_the_others_still_extract(tmp_path, monkeypatch):
    """One capture's exception used to stop the progress log silently while the pool ran on; now it is
    logged with the capture's name at once, the others finish (and are cached), and the build then fails."""
    import spiky.data.build as B

    root = tmp_path / "Edge-IIoTset dataset"
    _write_edge_like(root)
    real = B.extract_capture

    def flaky(spec, cap, force=False):
        if cap.path.name == "XSS attacks.pcap":
            raise ValueError("boom")
        return real(spec, cap, force)

    monkeypatch.setattr(B, "extract_capture", flaky)
    logs = []
    with pytest.raises(RuntimeError, match="XSS attacks.pcap"):
        B.build(_spec(tmp_path, root, workers=1), log=logs.append)
    assert any("FAILED XSS attacks.pcap: ValueError: boom" in m for m in logs)
    n_caps = len(list(root.rglob("*.pcap")))
    assert sum(m.startswith("[extract] ") and "FAILED" not in m for m in logs) == n_caps - 1
    monkeypatch.setattr(B, "extract_capture", real)
    logs = []
    B.build(_spec(tmp_path, root, workers=1), log=logs.append)          # re-run: only the failed one is new
    assert sum("(cached;" in m for m in logs) == n_caps - 1


def test_time_range_of_a_truncated_pcapng_stops_at_the_cut(tmp_path):
    """TON_IoT normal_9.pcap is a pcapng whose last block was cut by the download: the time range the CSV
    labeler indexes must come from the complete records only (a full read raises NeedData)."""
    import dpkt

    from spiky.data.build import _time_range
    from spiky.data.pcap import capture_integrity, capture_time_range

    path = tmp_path / "cut.pcapng"
    with open(path, "wb") as f:
        w = dpkt.pcapng.Writer(f)
        for i in range(5):
            tcp = dpkt.tcp.TCP(sport=1000 + i, dport=80, flags=dpkt.tcp.TH_SYN)
            ip = dpkt.ip.IP(src=bytes([10, 0, 0, 1]), dst=bytes([10, 0, 0, 2]), p=6, data=tcp)
            eth = dpkt.ethernet.Ethernet(src=b"\x00" * 6, dst=b"\x01" * 6, type=dpkt.ethernet.ETH_TYPE_IP, data=ip)
            w.writepkt(bytes(eth), ts=100.0 + i)
    assert _time_range(path, None) == (100.0, 104.0)
    path.write_bytes(path.read_bytes()[:-9])                  # cut inside the last block
    ok, n, _ = capture_integrity(path)
    assert not ok and n == 4
    with pytest.raises(dpkt.NeedData):
        capture_time_range(path)
    assert _time_range(path, n) == (100.0, 103.0)


def test_classes_too_small_to_measure_are_left_out(tmp_path):
    """ADR 0007: a class with fewer than min_flows_per_split distinct flows in any split is left out, labels
    are re-indexed densely, and meta.json says what was left out and why."""
    from spiky.data.build import build
    from spiky.data.shards import validate_dataset
    from spiky.data.taxonomy import shared_index

    root = tmp_path / "Edge-IIoTset dataset"
    _write_edge_like(root)
    full = build(_spec(tmp_path, root, workers=1, cap_per_class=10**6), log=lambda m: None)
    smallest = {n: min(full["natural_counts_after_dedup"][s][i] for s in ("train", "val", "test"))
                for i, n in enumerate(full["fine_classes"])}
    t = min(smallest.values()) + 1
    out = tmp_path / "out2"
    spec = _spec(tmp_path, root, workers=1, cap_per_class=10**6, min_flows_per_split=t)
    spec.out_dir = str(out)
    meta = build(spec, log=lambda m: None)
    gone = {n for n, v in smallest.items() if v < t}
    assert gone and set(meta["excluded_classes"]) >= gone
    assert set(meta["fine_classes"]) == {n for n in full["fine_classes"] if n not in gone}
    assert validate_dataset(out) == {"meta.json": [], "train.npz": [], "val.npz": [], "test.npz": []}
    with np.load(out / "train.npz") as z:
        y, ys = z["label"], z["shared_label"]
    assert set(np.unique(y)) == set(range(len(meta["fine_classes"])))
    assert all(ys[i] == shared_index("edge_iiotset", meta["fine_classes"][y[i]]) for i in range(len(y)))


def test_proportional_quota():
    from spiky.data.build import _proportional_quota
    q = _proportional_quota([900, 100], [1000, 1000], 100)
    assert q.tolist() == [90, 10]                               # proportional to natural counts
    q = _proportional_quota([900, 100], [20, 1000], 100)
    assert q.tolist() == [20, 80] and q.sum() == 100            # a capture short of stored flows: others fill in
    assert _proportional_quota([5, 5], [3, 4], 100).tolist() == [3, 4]   # everything fits: take all
    assert _proportional_quota([1, 1, 1], [5, 5, 5], 2).sum() == 2
    assert _proportional_quota([10, 0], [10, 10], 5).tolist() == [5, 0]
    q = _proportional_quota([1_000_000, 900_000, 30, 20], [60_000, 60_000, 30, 20], 50_000)
    assert q.sum() == 50_000 and (q > 0).all()                 # review finding: small captures keep a slot


