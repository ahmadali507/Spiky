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


def audit_report_from_summaries(summaries: list[dict], dataset: str, meta: dict | None = None,
                                official_counts: dict[str, int] | None = None) -> str:
    """Audit report from the per-capture summaries of the streaming build (spiky/data/build.py)."""
    per_class: Counter = Counter()
    reasons: Counter = Counter()
    pairs: dict[str, Counter] = defaultdict(Counter)
    samples: dict[str, list] = defaultdict(list)
    for s in summaries:
        per_class.update(s["per_class"])
        reasons.update(s["reasons"])
        for k, lst in s["top_pairs"].items():
            pairs[k].update(dict((p, n) for p, n in lst))
        for k, lst in s["samples"].items():
            samples[k].extend((s["capture"], r) for r in lst)
    flows = sum(s["flows"] for s in summaries)
    dropped = sum(s["dropped"] for s in summaries)
    lines = [f"# Label audit: {dataset}", ""]
    if meta:
        lines += [f"Built {meta.get('built')} from commit `{meta.get('git_commit')}`, "
                  f"{len(summaries)} captures, labeler settings `{meta.get('labeler')}`.", ""]
    partial = {s["capture"]: s["partial"] for s in summaries if s.get("partial")}
    skipped = (meta or {}).get("skipped_captures") or {}
    if partial or skipped:
        lines += ["**Incomplete captures.** Truncated files are used up to the cut (or left out, listed as skipped); "
                  "re-download them to restore the missing traffic:", ""]
        lines += [f"- `{c}`: {d}" for c, d in partial.items()]
        lines += [f"- `{c}`: SKIPPED, {d}" for c, d in skipped.items()]
        lines.append("")
    lines += [f"Flows seen: {flows:,}  ·  labelled: {flows - dropped:,}  ·  dropped: {dropped:,}", "",
              "## Flows per class (all labelled flows, before de-dup and caps)", "",
              "| class | flows | official CSV | ratio |", "|---|---:|---:|---:|"]
    for cls, n in sorted(((k, v) for k, v in per_class.items() if k != "(dropped)"), key=lambda kv: -kv[1]):
        off = (official_counts or {}).get(cls)
        lines.append(f"| {cls} | {n:,} | {off if off is not None else ''} | {f'{n / off:.2f}' if off else ''} |")
    if meta:
        fine = meta["fine_classes"]
        lines += ["", "## Shards written (after time-blocked split, de-dup and caps)", "",
                  "| class | train | val | test | natural train | natural val | natural test |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        cc, nat = meta["class_counts"], meta.get("natural_counts_after_dedup", {})
        for i, c in enumerate(fine):
            row = [cc[s][i] for s in ("train", "val", "test")] + [nat.get(s, [0] * len(fine))[i]
                                                                  for s in ("train", "val", "test")]
            lines.append(f"| {c} | " + " | ".join(f"{x:,}" for x in row) + " |")
        if meta.get("split"):
            lines += ["", f"Split: {meta['split']}. Sampling: {meta.get('sampling', 'uniform')}. "
                          f"Each written flow carries `weight` = {meta.get('weight', 'n/a')}."]
        for why, per in (meta.get("unrepresented_natural_flows") or {}).items():
            lost = {sp: sum(v) for sp, v in per.items() if sum(v)}
            if lost:
                lines += ["", f"Distinct flows not represented by any weight ({why}): "
                          + ", ".join(f"{sp} {n:,}" for sp, n in lost.items())]
        occ = meta.get("natural_occurrence_counts")
        if occ:
            lines += ["", "Natural flows with repeats (what `weight` sums to), per split: "
                      + ", ".join(f"{sp} {sum(v):,}" for sp, v in occ.items())]
        excluded = meta.get("excluded_classes") or {}
        lines += ["", "## Classes left out (too few distinct flows to train on and measure)", ""]
        if excluded:
            lines += [f"Rule: fewer than {meta.get('min_flows_per_split')} distinct flows in some split.", "",
                      "| class | train | val | test |", "|---|---:|---:|---:|"]
            lines += [f"| {c} | {v['train']:,} | {v['val']:,} | {v['test']:,} |" for c, v in excluded.items()]
        else:
            lines.append("None.")
        amb = meta.get("ambiguity")
        if amb:
            tot = {sp: sum(v) for sp, v in amb["flows_per_split_and_class"].items()}
            lines += ["", "## Identical inputs with different labels (label noise / irreducible error)", "",
                      f"{amb['distinct_ambiguous_inputs']:,} of {amb['distinct_inputs']:,} distinct inputs occur "
                      f"under more than one label. Written-eligible flows affected: "
                      + ", ".join(f"{sp} {n:,}" for sp, n in tot.items()) + ".", "",
                      "| class | train | val | test |", "|---|---:|---:|---:|"]
            for i, c in enumerate(fine):
                row = [amb["flows_per_split_and_class"][sp][i] for sp in ("train", "val", "test")]
                if any(row):
                    lines.append(f"| {c} | " + " | ".join(f"{x:,}" for x in row) + " |")
            lines += ["", "Most common label sets (distinct inputs):", ""]
            lines += [f"- {k}: {v:,}" for k, v in amb["top_label_sets"].items()]
    csv_rows = {r: n for r, n in reasons.items() if r.startswith("csv")}
    if csv_rows:
        joinable = sum(csv_rows.values())     # flows that went to the CSV (ARP never does: Zeek logs no ARP)
        matched = sum(n for r, n in csv_rows.items() if r.startswith("csv match"))
        agree = sum(n for r, n in csv_rows.items() if r.startswith("csv match") and r.endswith("ip-range agrees"))
        ties = sum(n for r, n in csv_rows.items() if r.startswith("csv match (tie)"))
        rate = matched / max(joinable, 1)
        lines += ["", "## CSV join check (plan 2.3: match rate > 90%; confusion with the IP-range rule)", "",
                  f"- flows matched to a CSV row: {matched:,} of {joinable:,} joinable flows ({rate:.1%}; "
                  f"{flows - dropped:,} labelled in all)",
                  f"- nearest rows disagreed (tie rule applied): {ties:,}",
                  f"- of those, IP-range rule gives the same class: {agree:,} ({agree / max(matched, 1):.1%})", "",
                  "| CSV class vs IP-range rule | flows |", "|---|---:|"]
        lines += [f"| {r} | {n:,} |" for r, n in sorted(csv_rows.items(), key=lambda kv: -kv[1])
                  if r.startswith("csv match")]
    lines += ["", "## Label reasons (which rule decided)", "", "| reason | flows |", "|---|---:|"]
    lines += [f"| {r} | {n:,} |" for r, n in reasons.most_common()]
    lines += ["", "## Per capture", "", "| capture | label | packets | flows | labelled | dropped | fraction dropped |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for s in summaries:
        lab = s.get("capture_label") or s.get("extra", {}).get("event_type", "")
        frac = s["dropped"] / s["flows"] if s["flows"] else 0.0
        lines.append(f"| {s['capture']} | {lab} | {s['packets']:,} | {s['flows']:,} | {s['kept']:,} | "
                     f"{s['dropped']:,} | {frac:.3f} |")
    lines += ["", "## Top endpoint pairs per class (spot hosts that should not be there)", ""]
    for cls in sorted(pairs):
        lines += [f"**{cls}**: " + ", ".join(f"`{p}` {n:,}" for p, n in pairs[cls].most_common(10)), ""]
    lines += ["## Random sample per class for manual inspection", ""]
    for cls in sorted(samples):
        rows = samples[cls]
        lines += [f"### {cls}", "", "| capture | endpoints | proto | length | flow_len | start_ts | reason | ok? |",
                  "|---|---|---|---:|---:|---:|---|---|"]
        lines += [f"| {cap} | {r['endpoints'][0]} <-> {r['endpoints'][1]} | {r['proto']} | {r['length']} | "
                  f"{r['flow_len']} | {r['start_ts']:.3f} | {r['reason']} |  |" for cap, r in rows[:200]]
        lines.append("")
    lines += ["## Sign-off", "", "- [ ] counts match the official CSV within expectation (explain any gap)",
              "- [ ] the sample per class inspected, mislabels noted above",
              "- [ ] dropped fractions and the reasons table are explained",
              "- [ ] the classes left out and the label-noise table are acceptable", "",
              "Reviewed by: ____  Date: ____"]
    return "\n".join(lines)


def write_audit(path: str | Path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
