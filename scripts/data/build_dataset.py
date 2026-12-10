"""PCAPs -> labelled, split, normalized data-contract shards + label audit (plan Phase 1).

    python scripts/data/build_dataset.py configs/data/edge_iiotset.yaml [key=value ...]

Pipeline:  iter_packets -> FlowBuilder -> Labeler -> flow_arrays -> time-blocked split ->
           de-dup -> per-class cap -> normalize on train -> write_split / meta.json -> audit report.

Everything here is generic. The dataset-specific pieces live in spiky/data/labels/<dataset>.py and
are marked TODO(A). The script fails loudly at the first one that is not implemented yet.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

from spiky.data.contract import BYTES_PER_PACKET, L_MAX, N_HEADER
from spiky.data.flows import FlowBuilder, flow_arrays
from spiky.data.labels.audit import audit_report, write_audit
from spiky.data.labels.base import LabelRecord
from spiky.data.labels.registry import build as build_labeler
from spiky.data.normalize import apply_normalizer, fit_normalizer
from spiky.data.pcap import iter_packets
from spiky.data.shards import SPLITS, build_meta, validate_dataset, write_meta, write_split
from spiky.data.splits import SPLIT_NAMES, cap_per_class, dedup_mask, sequence_hashes, split_counts, time_blocked_split
from spiky.data.taxonomy import fine_to_shared_map, shared_index
from spiky.utils.config import load_config


def main(argv: list[str]) -> dict:
    cfg = load_config(argv[0], argv[1:])
    d = cfg.data
    out_dir = Path(d.out_dir)
    labeler, captures = build_labeler(d.name, d.raw_dir, **dict(d.get("labeler", {})))
    fine = list(labeler.fine_classes)
    fine_idx = {c: i for i, c in enumerate(fine)}
    max_caps = d.get("max_captures")
    if max_caps:
        captures = captures[:max_caps]

    acc: dict[str, list] = {k: [] for k in ("headers", "raws", "lengths", "flow_lens", "labels", "starts", "cap_ids",
                                             "records")}
    headers, raws, lengths, flow_lens, labels, starts, cap_ids, records = acc.values()
    t0 = time.time()
    for ci, cap in enumerate(captures):
        fb = FlowBuilder(cap.name, l_max=L_MAX, idle_s=d.get("idle_s", 120.0),
                         close_at_l_max=d.get("close_at_l_max", False))
        n_pk = 0
        for pkt in iter_packets(cap.path):
            n_pk += 1
            for flow in fb.add(pkt):
                _consume(flow, cap, labeler, fine_idx, acc, ci)
        for flow in fb.flush():
            _consume(flow, cap, labeler, fine_idx, acc, ci)
        print(f"[build] {ci + 1}/{len(captures)} {cap.name}: {n_pk:,} packets, {len(records):,} flows so far "
              f"({time.time() - t0:.0f}s)")

    n = len(labels)
    if n == 0:
        raise SystemExit("no flows were labelled; check the labeler and the raw directory")
    header = np.zeros((n, L_MAX, N_HEADER), dtype=np.float32)
    raw = np.zeros((n, L_MAX, BYTES_PER_PACKET), dtype=np.uint8)
    for i, (h, r) in enumerate(zip(headers, raws, strict=True)):
        header[i, : len(h)] = h
        raw[i, : len(r)] = r
    length = np.array(lengths, dtype=np.int64)
    flow_len = np.array(flow_lens, dtype=np.int64)
    label = np.array(labels, dtype=np.int64)
    shared = np.array([shared_index(d.name, fine[c]) for c in label], dtype=np.int64)

    split = time_blocked_split(np.array(starts), np.array(cap_ids), tuple(d.get("fractions", (0.7, 0.15, 0.15))))
    keep = dedup_mask(sequence_hashes(header, raw, length, label), split)
    keep &= cap_per_class(label, split, int(d.get("cap_per_class", 50_000)), seed=int(cfg.seed))
    print(f"[build] {n:,} flows -> {keep.sum():,} after de-dup and caps")
    sel = {name: np.flatnonzero(keep & (split == s)) for s, name in enumerate(SPLIT_NAMES)}

    stats = fit_normalizer(header[sel["train"]], length[sel["train"]])
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in SPLITS:
        idx = sel[name]
        write_split(out_dir / f"{name}.npz", {
            "header": apply_normalizer(header[idx], stats), "raw_bytes": raw[idx], "length": length[idx],
            "flow_len": flow_len[idx], "label": label[idx], "shared_label": shared[idx]})
    counts = split_counts(label[keep], split[keep], len(fine))
    meta = build_meta(d.name, fine, fine_to_shared_map(d.name, fine), stats, counts,
                      captures=[c.name for c in captures], split="time-blocked 70/15/15 per capture",
                      cap_per_class=int(d.get("cap_per_class", 50_000)), n_flows_before_dedup=int(n))
    write_meta(out_dir, meta)
    report = validate_dataset(out_dir)
    problems = {k: v for k, v in report.items() if v}
    if problems:
        raise SystemExit(f"contract validation failed: {problems}")
    audit_path = Path(d.get("audit_path", f"docs/reports/{d.name}_label_audit.md"))
    write_audit(audit_path, audit_report(records, d.name, sample_per_class=int(d.get("audit_sample", 50))))
    print(f"[build] wrote {out_dir} (validated) and {audit_path}")
    return meta


def _consume(flow, cap, labeler, fine_idx, acc: dict[str, list], ci: int) -> None:
    name, reason = labeler.label(flow, cap)
    acc["records"].append(LabelRecord(cap.name, name, reason, flow.endpoints, flow.length, flow.flow_len,
                                      flow.start_ts))
    if name is None:
        return
    a = flow_arrays(flow)
    acc["headers"].append(a["header"])
    acc["raws"].append(a["raw_bytes"])
    acc["lengths"].append(a["length"])
    acc["flow_lens"].append(a["flow_len"])
    acc["labels"].append(fine_idx[name])
    acc["starts"].append(flow.start_ts)
    acc["cap_ids"].append(ci)


if __name__ == "__main__":
    main(sys.argv[1:])
