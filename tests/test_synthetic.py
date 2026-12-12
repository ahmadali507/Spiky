import json

import numpy as np

from spiky.data.contract import BYTES_PER_PACKET, L_MAX, N_HEADER, SCHEMA_VERSION, SHARED_CLASSES
from spiky.data.dataset import NPZFlowDataset, collate_flows, load_shard
from spiky.data.synthetic import CLASSES, generate_flows, write_dataset


def test_generate_all_classes_present():
    flows = generate_flows(300, seed=0)
    labels = {f.label for f in flows}
    assert labels == set(range(len(CLASSES)))
    for f in flows:
        L = f.header.shape[0]
        assert 1 <= L <= L_MAX
        assert f.header.shape == (L, N_HEADER)
        assert f.raw_bytes.shape == (L, BYTES_PER_PACKET) and f.raw_bytes.dtype == np.uint8
        assert f.flow_len >= L
        assert f.header[0, 1] == 0.0  # packet 1 has no inter-arrival time
        assert not np.isnan(f.header).any()


def test_class_signatures():
    flows = generate_flows(600, seed=3)
    by = {c: [f for f in flows if f.label == i] for i, c in enumerate(CLASSES)}
    # floods are mostly 1-3 packets: the "keep 1-packet flows" case
    assert np.mean([f.header.shape[0] <= 3 for f in by["dos_ddos"]]) > 0.8
    # brute force is long and truncated: true flow length exceeds the stored sequence
    assert np.mean([f.flow_len > f.header.shape[0] for f in by["brute_force"]]) > 0.5
    # spoofing flows are ARP (proto_arp column index 8)
    assert all((f.header[:, 8] == 1).all() for f in by["spoofing_mitm"])
    # web injection carries a token in the payload bytes of at least one packet
    toks = [b"' OR 1=1", b"<script>", b"../../", b"UNION SEL", b"; DROP"]
    assert all(any(any(t in bytes(p.tobytes()) for t in toks) for p in f.raw_bytes) for f in by["web_injection"])


def test_write_dataset_contract(tmp_path):
    meta = write_dataset(tmp_path, n_flows=200, seed=0)
    assert meta["schema_version"] == SCHEMA_VERSION == 2
    assert meta["shared_classes"] == list(SHARED_CLASSES)
    assert json.loads((tmp_path / "meta.json").read_text())["n_flows"] == 200
    for split in ("train", "val", "test"):
        d = load_shard(tmp_path / f"{split}.npz")
        assert d["header"].dtype == np.float16
        assert d["header"].shape[1:] == (L_MAX, N_HEADER)
        pad = np.arange(L_MAX)[None, :] >= d["length"][:, None]
        assert (d["header"][pad] == 0).all() and (d["raw_bytes"][pad] == 0).all()
    ds = NPZFlowDataset(tmp_path / "train.npz")
    b = collate_flows([ds[i] for i in range(8)])
    b.validate()
    assert b.seq_len == int(b.length.max())
