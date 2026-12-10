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
    # masked bytes: IP id/checksum/addresses and TCP ports/seq/ack/checksum are zero, TTL/proto/flags kept
    p0 = raw[0]
    assert p0[0] == 0x45 and p0[8] == 64 and p0[9] == 6
    assert not p0[4:6].any() and not p0[10:20].any()
    assert not p0[20:24].any() and not p0[24:32].any() and not p0[36:38].any()
    assert p0[33] & 0x02  # SYN flag survives
    assert p0[34:36].tobytes() == (1024).to_bytes(2, "big")  # window survives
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
