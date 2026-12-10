"""Label audit report (plan Section 2.3): the artefact Person B signs off before training.

Produces a Markdown report with per-class flow counts, dropped-flow fraction per capture,
and a random sample of flows per class for manual inspection (50 by default).
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path

from spiky.data.labels.base import LabelRecord


def audit_report(records: list[LabelRecord], dataset: str, official_counts: dict[str, int] | None = None,
                 sample_per_class: int = 50, seed: int = 0) -> str:
    rng = random.Random(seed)
    kept = [r for r in records if r.fine_label is not None]
    per_class = Counter(r.fine_label for r in kept)
    per_capture_total = Counter(r.capture for r in records)
    per_capture_dropped = Counter(r.capture for r in records if r.fine_label is None)
    reasons = Counter(r.reason for r in records)

    lines = [f"# Label audit: {dataset}", "",
             f"Flows seen: {len(records):,}  ·  kept: {len(kept):,}  ·  dropped: {len(records) - len(kept):,}", "",
             "## Flows per class", "", "| class | flows | official CSV | ratio |", "|---|---:|---:|---:|"]
    for cls, n in sorted(per_class.items(), key=lambda kv: -kv[1]):
        off = (official_counts or {}).get(cls)
        ratio = f"{n / off:.2f}" if off else ""
        lines.append(f"| {cls} | {n:,} | {off if off is not None else ''} | {ratio} |")
    lines += ["", "## Label reasons", "", "| reason | flows |", "|---|---:|"]
    lines += [f"| {r} | {n:,} |" for r, n in reasons.most_common()]
    lines += ["", "## Dropped fraction per capture", "", "| capture | flows | dropped | fraction |",
              "|---|---:|---:|---:|"]
    for cap, tot in sorted(per_capture_total.items()):
        d = per_capture_dropped.get(cap, 0)
        lines.append(f"| {cap} | {tot:,} | {d:,} | {d / tot:.3f} |")
    lines += ["", f"## Random sample ({sample_per_class} per class) for manual inspection", ""]
    by_class: dict[str, list[LabelRecord]] = defaultdict(list)
    for r in kept:
        by_class[r.fine_label].append(r)
    for cls in sorted(by_class):
        rows = by_class[cls]
        sample = rng.sample(rows, min(sample_per_class, len(rows)))
        lines += [f"### {cls}", "", "| capture | endpoints | length | flow_len | start_ts | reason | ok? |",
                  "|---|---|---:|---:|---:|---|---|"]
        lines += [f"| {r.capture} | {r.endpoints[0]} <-> {r.endpoints[1]} | {r.length} | {r.flow_len} | "
                  f"{r.start_ts:.3f} | {r.reason} |  |" for r in sample]
        lines.append("")
    lines += ["## Sign-off", "", "- [ ] counts match the official CSV within expectation (explain any gap)",
              "- [ ] 50 flows per class inspected, mislabels noted above", "- [ ] dropped fractions are explained",
              "", "Reviewed by: ____  Date: ____"]
    return "\n".join(lines)


def write_audit(path: str | Path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
