"""Turn evaluation JSON rows into the paper's tables: seed aggregation and Markdown rendering."""

from __future__ import annotations

from collections import defaultdict

import numpy as np


def aggregate_seeds(rows: list[dict], keys: tuple[str, ...] = ("model", "dataset"), metric: str = "macro_f1"):
    """rows: [{model, dataset, seed, <metric>...}] -> {(model, dataset): (mean, std, n)}."""
    groups: dict[tuple, list[float]] = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(float(r[metric]))
    return {k: (float(np.mean(v)), float(np.std(v, ddof=1)) if len(v) > 1 else 0.0, len(v)) for k, v in groups.items()}


def markdown_table(agg: dict[tuple, tuple[float, float, int]], row_key: int = 0, col_key: int = 1,
                   fmt: str = "{:.3f} ± {:.3f}") -> str:
    rows = sorted({k[row_key] for k in agg})
    cols = sorted({k[col_key] for k in agg})
    lines = ["| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for r in rows:
        cells = []
        for c in cols:
            key = tuple(r if i == row_key else c for i in range(2))
            cells.append(fmt.format(*agg[key][:2]) if key in agg else "")
        lines.append(f"| {r} | " + " | ".join(cells) + " |")
    return "\n".join(lines)
