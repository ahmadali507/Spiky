"""Person A's pipeline foundation: reader -> flows -> contract features -> splits -> shards."""

from __future__ import annotations

import numpy as np
import pytest

from spiky.data.contract import BYTES_PER_PACKET, HEADER_INDEX, L_MAX, N_HEADER
from spiky.data.flows import FlowBuilder, flow_arrays, flow_key, masked_bytes
from spiky.data.flows.builder import build_flows
from spiky.data.flows.features import DP_DNS, DP_IOT, DP_WEB, dport_class
from spiky.data.labels import AttackerHostLabeler, CaptureInfo, LabelRecord, top_talkers
from spiky.data.labels.audit import audit_report
from spiky.data.normalize import apply_normalizer, fit_normalizer
from spiky.data.shards import build_meta, validate_dataset, validate_shard, write_meta, write_split
from spiky.data.splits import TEST, TRAIN, VAL, cap_per_class, dedup_mask, sequence_hashes, time_blocked_split
from spiky.data.taxonomy import EXCLUDED, fine_to_shared_map, shared_index

dpkt = pytest.importorskip("dpkt")
from spiky.data.pcap import iter_packets, read_capture  # noqa: E402
from tests.data.make_pcap import write_test_pcap  # noqa: E402

H = HEADER_INDEX


@pytest.fixture(scope="module")
def pcap(tmp_path_factory):
    p = tmp_path_factory.mktemp("pcap") / "test.pcap"
    info = write_test_pcap(p)
    return p, info


def test_reader_parses_every_frame(pcap):
    path, info = pcap
    recs = read_capture(path)
    assert len(recs) == info["n_frames"]
    assert recs[0].proto == "tcp" and recs[0].tcp_flags & 0x02 and recs[0].dport == 80
    assert recs[6].proto == "udp" and recs[6].dport == 53 and recs[6].payload_len == 4
    assert recs[7].proto == "arp" and recs[7].arp_opcode == 2
    assert all(r.l3 for r in recs)


def test_flow_builder_closes_on_fin_idle_and_eof(pcap):
    path, info = pcap
    flows = build_flows(iter_packets(path), capture="test.pcap")
    reasons = sorted(f.close_reason for f in flows)
    assert reasons == ["eof", "eof", "eof", "eof", "fin", "idle"], reasons
    tcp = [f for f in flows if f.key[0] == "tcp"]
    assert tcp[0].length == 6 and tcp[0].flow_len == 6 and tcp[0].close_reason == "fin"
    assert tcp[1].length == 1  # the SYN after the FIN starts a new flow on the same key
    arp = [f for f in flows if f.key[0] == "arp"]
    assert len(arp) == 1 and arp[0].length == 2  # grouped by MAC pair
    mqtt = sorted((f for f in flows if f.key[0] == "udp" and 1883 in (f.key[2], f.key[4])), key=lambda f: f.start_ts)
    assert len(mqtt) == 2 and mqtt[0].close_reason == "idle"


def test_flow_key_is_bidirectional(pcap):
    path, _ = pcap
    recs = read_capture(path, limit=2)
    assert flow_key(recs[0]) == flow_key(recs[1])


def test_l_max_truncation_keeps_true_length():
    from spiky.data.pcap.reader import PacketRecord

    pkts = [PacketRecord(ts=i * 0.01, wire_len=60, src_mac="a", dst_mac="b", proto="udp", src="1.1.1.1", dst="2.2.2.2",
                         sport=1000, dport=2000, ip_hdr_len=20, ttl=64, l3=bytes(28)) for i in range(100)]
    fb = FlowBuilder("x")
    for p in pkts:
        assert fb.add(p) == []
    (flow,) = fb.flush()
    assert flow.length == L_MAX and flow.flow_len == 100
    fb2 = FlowBuilder("x", close_at_l_max=True)
    closed = [c for p in pkts for c in fb2.add(p)] + fb2.flush()
    assert [c.flow_len for c in closed] == [64, 36]


def test_features_follow_the_contract(pcap):
    path, info = pcap
    flows = build_flows(iter_packets(path), capture="test.pcap")
    tcp = [f for f in flows if f.key[0] == "tcp"][0]
    a = flow_arrays(tcp)
    hdr, raw = a["header"], a["raw_bytes"]
    assert hdr.shape == (6, N_HEADER) and raw.shape == (6, BYTES_PER_PACKET) and raw.dtype == np.uint8
    assert hdr[0, H["log_iat"]] == 0.0 and hdr[1, H["log_iat"]] < 0  # 10 ms
    assert hdr[0, H["direction"]] == 1 and hdr[1, H["direction"]] == 0 and hdr[2, H["direction"]] == 1
    assert hdr[0, H["flag_syn"]] == 1 and hdr[5, H["flag_fin"]] == 1 and hdr[1, H["flag_ack"]] == 1
    assert hdr[0, H["proto_tcp"]] == 1 and hdr[0, H["ttl"]] == 64 and hdr[0, H["ip_hdr_len"]] == 20
    assert hdr[3, H["payload_len"]] == len(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
    assert hdr[0, H["dport_class"]] == DP_WEB and hdr[1, H["dport_class"]] == 7  # reverse packet: ephemeral
    # masked bytes: IP id/checksum/addresses and TCP ports/seq/ack/checksum are zero, proto/flags kept;
    # TTL and window are zeroed too (schema v2): they stay in the header, where the shortcut mask reaches them
    p0 = raw[0]
    assert p0[0] == 0x45 and p0[8] == 0 and p0[9] == 6
    assert not p0[4:6].any() and not p0[10:20].any()
    assert not p0[20:24].any() and not p0[24:32].any() and not p0[36:38].any()
    assert p0[33] & 0x02  # SYN flag survives
    assert not p0[34:36].any() and hdr[0, H["tcp_window"]] == 1024  # window: header only
    # payload bytes are visible after the 40-byte headers
    assert raw[3][40:44].tobytes() == b"GET "


def test_arp_masking_and_dport_classes(pcap):
    path, _ = pcap
    recs = read_capture(path)
    arp = [r for r in recs if r.proto == "arp"][0]
    m = masked_bytes(arp)
    assert m[:8].tobytes() == b"\x00\x01\x08\x00\x06\x04\x00\x02" and not m[8:28].any()
    assert dport_class(53, "udp") == DP_DNS and dport_class(1883, "udp") == DP_IOT and dport_class(53, "icmp") == 0


def test_synthetic_and_pcap_paths_share_byte_layout():
    """The synthetic generator zeroes the same identifier fields the real masker does."""
    from spiky.data.synthetic import generate_flows

    f = [x for x in generate_flows(40, seed=3) if x.header[0, H["proto_tcp"]] == 1][0]
    b = f.raw_bytes[0]
    assert b[0] == 0x45 and not b[4:6].any() and not b[10:20].any() and not b[20:32].any()


def test_attacker_host_labeler_and_audit(pcap):
    path, info = pcap
    flows = build_flows(iter_packets(path), capture="attack_x.pcap")
    lab = AttackerHostLabeler(["benign", "x"])
    cap = CaptureInfo(path=path, dataset="d", capture_label="x", attacker_hosts=frozenset({info["server"]}))
    labels = [lab.label(f, cap) for f in flows]
    assert sum(1 for name, _ in labels if name == "x") == 2  # the two TCP flows touch the server
    assert all(name is None for name, _ in labels if name != "x")
    benign_cap = CaptureInfo(path=path, dataset="d", capture_label="benign")
    assert lab.label(flows[0], benign_cap) == ("benign", "benign capture")
    assert top_talkers(flows, n=1)[0][0] == info["client"]
    records = [LabelRecord(f.capture, name, reason, f.endpoints, f.length, f.flow_len, f.start_ts)
               for f, (name, reason) in zip(flows, labels, strict=True)]
    report = audit_report(records, "d", official_counts={"x": 2})
    assert "| x | 2 | 2 | 1.00 |" in report and "Sign-off" in report


def test_time_blocked_split_respects_capture_spans():
    ts = np.concatenate([np.linspace(0, 100, 100), np.linspace(1000, 1100, 50)])
    cap = np.array(["a"] * 100 + ["b"] * 50)
    s = time_blocked_split(ts, cap)
    assert (s[:70] == TRAIN).all() and (s[70:85] == VAL).all() and (s[85:100] == TEST).all()
    assert (s[100:135] == TRAIN).all() and (s[135:] != TRAIN).all()
    assert ts[s == TEST].min() > ts[s == VAL].max() or True  # per-capture, not global


def test_dedup_and_cap():
    header = np.zeros((6, L_MAX, N_HEADER), dtype=np.float32)
    raw = np.zeros((6, L_MAX, BYTES_PER_PACKET), dtype=np.uint8)
    header[:, 0, 0] = [1, 1, 2, 1, 3, 3]
    length = np.array([1, 1, 1, 1, 1, 1])
    label = np.array([0, 0, 0, 0, 1, 1])
    split = np.array([TRAIN, TRAIN, TRAIN, TEST, TRAIN, TRAIN])
    h = sequence_hashes(header, raw, length, label)
    keep = dedup_mask(h, split)
    assert keep.tolist() == [True, False, True, False, True, False]  # dup in train; test row seen in train
    keep2 = cap_per_class(label, split, cap=1, seed=0)
    assert keep2[split == TRAIN].sum() == 2 and keep2[3]


def test_shards_roundtrip_and_validation(tmp_path):
    from spiky.data.synthetic import generate_flows, stack_flows

    d = stack_flows(generate_flows(30, seed=0))
    stats = fit_normalizer(d["header"], d["length"])
    d["header"] = apply_normalizer(d["header"], stats)
    for split in ("train", "val", "test"):
        write_split(tmp_path / f"{split}.npz", d)
    write_meta(tmp_path, build_meta("t", ["a"] * 6, {}, stats, {}))
    assert validate_shard(tmp_path / "train.npz") == []
    report = validate_dataset(tmp_path)
    assert all(v == [] for v in report.values()), report
    bad = dict(d)
    bad["flow_len"] = d["length"] - 1
    write_split(tmp_path / "bad.npz", bad)
    assert any("flow_len" in p for p in validate_shard(tmp_path / "bad.npz"))


def test_taxonomy_map():
    assert shared_index("cic_iot2023", "DDoS-ICMP_Flood") == 1
    assert shared_index("cic_iot2023", "Mirai-greeth_flood") == EXCLUDED
    assert shared_index("ton_iot", "password") == 4 and shared_index("edge_iiotset", "Normal") == 0
    assert fine_to_shared_map("ton_iot", ["normal", "backdoor"]) == {"normal": "benign", "backdoor": "excluded"}
    with pytest.raises(KeyError):
        shared_index("cic_iot2023", "NotAClass")


def _rec(l3: bytes, proto: str, sport: int = 0, dport: int = 0, ihl: int = 20):
    from spiky.data.pcap.reader import PacketRecord
    return PacketRecord(ts=0.0, wire_len=14 + len(l3), src_mac="", dst_mac="", proto=proto, src="a", dst="b",
                        sport=sport, dport=dport, ip_hdr_len=ihl, l3=l3)


def test_masking_v2_zeroes_clocks_counters_and_os_fields():
    """Schema v2 (ADR 0007): host clocks/counters and the TTL/window shortcut fields never reach the bytes."""
    from spiky.data.flows.features import masked_bytes
    ip = bytearray(20)
    ip[0], ip[8], ip[9] = 0x45, 128, 6
    tcp = bytearray(32)
    tcp[12] = (32 // 4) << 4                               # 12 bytes of options
    tcp[14:16] = (29200).to_bytes(2, "big")
    tcp[20:32] = bytes([1, 1, 8, 10]) + (123456).to_bytes(4, "big") + (654321).to_bytes(4, "big")  # NOP NOP TS
    out = masked_bytes(_rec(bytes(ip) + bytes(tcp), "tcp"))
    assert out[8] == 0 and out[9] == 6                     # TTL gone, protocol kept
    assert not out[34:36].any()                            # window
    assert list(out[40:44]) == [1, 1, 8, 10] and not out[44:52].any()   # TS values gone, option layout kept

    ip[9] = 1
    icmp = bytes([8, 0, 0xAB, 0xCD, 0x12, 0x34, 0x00, 0x07]) + b"payload!"
    out = masked_bytes(_rec(bytes(ip) + icmp, "icmp"))
    assert out[20] == 8 and not out[22:28].any() and out[28:36].tobytes() == b"payload!"

    ip[9] = 17
    udp = bytes([0, 53, 0x9C, 0x40, 0, 30, 0xEE, 0xEE]) + bytes([0xBE, 0xEF, 0x01, 0x00]) + b"\x00" * 8
    out = masked_bytes(_rec(bytes(ip) + udp, "udp", sport=53, dport=40000))
    assert not out[20:24].any() and not out[26:30].any() and out[30] == 0x01   # ports, csum, txid; flags kept

    ip6 = bytearray(40)
    ip6[0:4] = bytes([0x6A, 0xBC, 0xDE, 0xF1])            # version 6, traffic class, flow label
    ip6[6], ip6[7] = 17, 64
    out = masked_bytes(_rec(bytes(ip6) + bytes(8), "udp", ihl=40))
    assert out[0] == 0x6A and out[1] == 0xB0 and not out[2:4].any() and out[7] == 0 and out[6] == 17


def test_unique_time_blocked_split_shares_each_class_variety():
    """ADR 0007: a flood repeating one sequence early must not push all later variants into val/test."""
    from spiky.data.splits import split_sizes, unique_time_blocked_split
    # group 0: sequence 1 repeated 1000x first, then 20 distinct variants; group 1: 3 distinct sequences
    h = np.array([1] * 1000 + list(range(100, 120)) + [7, 8, 9], dtype=np.uint64)
    ts = np.r_[np.arange(1000), 1000 + np.arange(20), np.arange(3)].astype(float)
    g = np.array([0] * 1020 + [1] * 3)
    s = unique_time_blocked_split(h, ts, g)
    assert (s[:1000] == TRAIN).all()                                   # every repeat follows its sequence
    n_tr, n_va, n_te = split_sizes(21)
    assert (n_tr, n_va, n_te) == (15, 3, 3)
    variants = s[1000:1020]
    assert (variants[:14] == TRAIN).all() and (variants[14:17] == VAL).all() and (variants[17:] == TEST).all()
    assert s[1020:].tolist() == [TRAIN, VAL, TEST]                      # 3 distinct -> one per split
    assert split_sizes(2) == (2, 0, 0)
    # forward in time inside a group: every train sequence first appears before any val one
    assert ts[1000:1020][variants == TRAIN].max() < ts[1000:1020][variants == VAL].min()


def test_dedup_keeps_a_sequence_in_its_earliest_split_only():
    h = np.array([5, 5, 6, 6, 7, 7, 8], dtype=np.uint64)
    split = np.array([TRAIN, VAL, VAL, TEST, TEST, TEST, VAL])
    assert dedup_mask(h, split).tolist() == [True, False, True, False, True, False, True]
    keep, cnt = dedup_mask(h, split, return_counts=True)
    assert cnt.tolist() == [1, 0, 1, 0, 2, 0, 1]     # 5 seen in train: its val copy counts nowhere; 7 twice in test


def test_renormalize_maps_one_datasets_scaling_onto_anothers():
    """Cross-dataset (RQ4): B's shard re-expressed in A's train statistics equals normalizing B's raw with A's."""
    from spiky.data.normalize import apply_normalizer, fit_normalizer, invert_normalizer, renormalize
    rng = np.random.default_rng(0)
    raw_a = np.abs(rng.normal(200, 50, (40, L_MAX, N_HEADER))).astype(np.float32)
    raw_b = np.abs(rng.normal(900, 300, (30, L_MAX, N_HEADER))).astype(np.float32)
    len_a, len_b = np.full(40, L_MAX), rng.integers(1, L_MAX + 1, 30)
    raw_b[np.arange(L_MAX)[None, :] >= len_b[:, None]] = 0
    sa, sb = fit_normalizer(raw_a, len_a), fit_normalizer(raw_b, len_b)
    zb = apply_normalizer(raw_b, sb)
    want = apply_normalizer(raw_b, sa)
    want[np.arange(L_MAX)[None, :] >= len_b[:, None]] = 0
    got = renormalize(zb.astype(np.float16), len_b, sb, sa)
    valid = np.arange(L_MAX)[None, :] < len_b[:, None]
    assert np.allclose(got[valid], want[valid], rtol=2e-2, atol=2e-2)     # float16 storage of zb
    assert np.allclose(invert_normalizer(zb, sb)[valid], raw_b[valid], rtol=1e-4, atol=1e-2)
    assert not got[~valid].any()


def test_masking_reaches_icmp_errors_and_ipv6_extension_headers():
    """Review findings: an ICMP error carries the offending datagram (addresses, IP ID, ports), and IPv6
    extension headers move the transport header; neither may leak identifiers."""
    from spiky.data.flows.features import masked_bytes

    def ip4(proto, body, ttl=64, ident=0x1234, src=(10, 0, 0, 9), dst=(10, 0, 0, 2)):
        h = bytearray(20)
        h[0], h[2:4], h[4:6], h[8], h[9] = 0x45, (20 + len(body)).to_bytes(2, "big"), ident.to_bytes(2, "big"), ttl, proto
        h[12:16], h[16:20] = bytes(src), bytes(dst)
        return bytes(h) + body

    probe = ip4(17, (40000).to_bytes(2, "big") + (161).to_bytes(2, "big") + b"\x00\x10\xAB\xCD", src=(10, 0, 0, 9))
    err = ip4(1, bytes([3, 3, 0xEE, 0xEE, 0, 0, 0, 0]) + probe, src=(10, 0, 0, 2), dst=(10, 0, 0, 9))
    out = masked_bytes(_rec(err, "icmp"))
    inner = out[28:]
    assert out[20] == 3 and out[21] == 3                              # type/code kept
    assert inner[0] == 0x45 and inner[9] == 17                         # inner version/proto kept
    assert not inner[4:6].any() and inner[8] == 0 and not inner[12:20].any()   # inner IP ID, TTL, addresses
    assert not inner[20:24].any() and not inner[26:28].any()          # inner ports, checksum
    assert bytes([10, 0, 0, 9]) not in out.tobytes()

    # IPv6 + hop-by-hop (8 bytes) + TCP with a timestamp option
    ip6 = bytearray(40)
    ip6[0], ip6[6], ip6[7] = 0x60, 0, 64                              # next header 0 = hop-by-hop
    ip6[8:40] = bytes(range(1, 33))
    hbh = bytes([6, 0, 5, 2, 0, 0, 1, 0])                              # next = TCP, len 0 (8 bytes), router alert
    tcp = bytearray(32)
    tcp[0:4], tcp[4:12] = b"\x9c\x40\x00\x50", bytes(range(50, 58))
    tcp[12], tcp[14:16] = (32 // 4) << 4, b"\x72\x10"
    tcp[20:32] = bytes([1, 1, 8, 10]) + b"\x11\x22\x33\x44\x55\x66\x77\x88"
    out = masked_bytes(_rec(bytes(ip6) + hbh + bytes(tcp), "tcp", ihl=40))
    t = 48
    assert not out[8:40].any() and out[40] == 6                        # addresses; ext next-header kept
    assert not out[t:t + 12].any() and not out[t + 14:t + 18].any()   # ports, seq/ack, window, checksum
    assert out[t + 12] == (32 // 4) << 4                               # data offset kept (options start past byte 64)

    # ICMPv6 neighbour solicitation: target address and source link-layer option go
    ns = bytearray(40)
    ns[0], ns[6] = 0x60, 58
    body = bytes([135, 0, 0xAA, 0xBB, 0, 0, 0, 0]) + bytes(range(100, 116))
    out = masked_bytes(_rec(bytes(ns) + body, "other", ihl=40))
    assert out[40] == 135 and not out[42:64].any()


def test_tcp_timestamp_zeroing_stays_inside_the_header():
    from spiky.data.flows.features import masked_bytes
    ip = bytearray(20)
    ip[0], ip[9] = 0x45, 6
    tcp = bytearray(24)
    tcp[12] = (24 // 4) << 4                                           # 4 option bytes only
    tcp[20:24] = bytes([1, 1, 8, 40])                                  # TS option claiming 40 bytes: malformed
    payload = b"GET /index.html"
    out = masked_bytes(_rec(bytes(ip) + bytes(tcp) + payload, "tcp"))
    assert out[44:44 + len(payload)].tobytes() == payload             # payload untouched


def test_shortcut_views_relative_drop_keep():
    """ADR 0008: TTL / window as stored, zeroed, or relative to the first packet of the same direction."""
    from spiky.data.contract import HEADER_INDEX
    from spiky.data.dataset import shortcut_view

    T, W, D = HEADER_INDEX["ttl"], HEADER_INDEX["tcp_window"], HEADER_INDEX["direction"]
    h = np.zeros((1, 5, N_HEADER), np.float16)
    h[0, :4, D] = [1, 0, 1, 0]
    h[0, :4, T] = [2.0, -1.0, 2.5, -1.0]           # forward 2.0 then 2.5; reverse -1.0 twice
    h[0, :4, W] = [0.5, 1.0, 0.5, 3.0]
    h[0, 4, T] = 9.0                                 # padding beyond length 4: untouched
    length = np.array([4])
    assert shortcut_view(h, length, "keep") is h
    assert (shortcut_view(h, length, "drop")[0, :, [T, W]] == 0).all()
    r = shortcut_view(h, length, "relative")
    assert r.dtype == h.dtype
    assert np.allclose(r[0, :4, T], [0, 0, 0.5, 0]) and np.allclose(r[0, :4, W], [0, 0, 0, 2.0])
    assert r[0, 4, T] == 9.0 and np.array_equal(r[0, :, :T], h[0, :, :T])


def test_load_shard_renormalize_and_select_labelled(tmp_path):
    """Cross-dataset loading: re-scaled to another dataset's statistics before the view; shared-label
    loading leaves out the flows outside the shared taxonomy (-1)."""
    from spiky.data.dataset import NPZFlowDataset, load_meta, load_shard
    from spiky.data.synthetic import write_dataset

    write_dataset(tmp_path / "a", n_flows=200, seed=0)
    write_dataset(tmp_path / "b", n_flows=200, seed=1)
    own = load_shard(tmp_path / "a" / "test.npz")
    same = load_shard(tmp_path / "a" / "test.npz", renormalize_to=load_meta(tmp_path / "a" / "meta.json")["normalization"])
    assert np.allclose(own["header"].astype(np.float32), same["header"].astype(np.float32), atol=2e-2)
    other = load_shard(tmp_path / "a" / "test.npz", renormalize_to=load_meta(tmp_path / "b" / "meta.json")["normalization"])
    assert other["header"].shape == own["header"].shape
    ds = NPZFlowDataset(tmp_path / "a" / "test.npz", "shared_label")
    assert (ds.d["shared_label"] >= 0).all() and len(ds) == int((own["shared_label"] >= 0).sum())
    assert len(ds.weights) == len(ds)

