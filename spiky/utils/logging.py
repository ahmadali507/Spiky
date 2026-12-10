"""Minimal experiment logger: JSONL + CSV on disk, optional Weights & Biases mirror.

W&B is opt-in (track.wandb: true) so the code never needs network access to run.
"""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Any


class RunLogger:
    def __init__(self, run_dir: str | Path, config: dict[str, Any] | None = None,
                 use_wandb: bool = False, project: str = "spiky", run_name: str | None = None):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._jsonl = open(self.run_dir / "metrics.jsonl", "a", encoding="utf-8")
        self._csv_path = self.run_dir / "metrics.csv"
        self._csv_fields: list[str] | None = None
        self._wandb = None
        if config is not None:
            (self.run_dir / "config.json").write_text(json.dumps(config, indent=2, default=str))
        if use_wandb:
            try:
                import wandb  # type: ignore

                self._wandb = wandb.init(project=project, name=run_name, config=config,
                                         dir=str(self.run_dir))
            except Exception as e:  # pragma: no cover - network / optional dep
                print(f"[RunLogger] wandb disabled: {e}")

    def log(self, metrics: dict[str, Any], step: int | None = None) -> None:
        row = {"time": time.time(), **({"step": step} if step is not None else {}), **metrics}
        self._jsonl.write(json.dumps(row, default=float) + "\n")
        self._jsonl.flush()
        write_header = self._csv_fields is None
        if write_header:
            self._csv_fields = list(row.keys())
        with open(self._csv_path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self._csv_fields, extrasaction="ignore")
            if write_header:
                w.writeheader()
            w.writerow(row)
        if self._wandb is not None:
            self._wandb.log(metrics, step=step)

    def close(self) -> None:
        self._jsonl.close()
        if self._wandb is not None:
            self._wandb.finish()
