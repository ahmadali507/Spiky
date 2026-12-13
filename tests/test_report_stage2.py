"""The Stage 2 report reads the chained tuning search (rounds.json): validation numbers only, every run listed,
the reference and the winner of each round marked, and the values carried into the final runs stated."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ROUNDS = {
    "chosen": {"train.distill.lambda_kd": 2.0, "train.distill.lambda_state": 0.1},
    "winner_run": "runs/stage2_tune/r1_kd/kd2.0",
    "rounds": [
        {"round": "r1_kd", "key": "train.distill.lambda_kd", "winner": 2.0, "runs": [
            {"value": 1.0, "run": "a", "val_macro_f1": 0.80, "reference": True},
            {"value": 0.5, "run": "b", "val_macro_f1": 0.79},
            {"value": 2.0, "run": "c", "val_macro_f1": 0.83}]},
        {"round": "r2_state", "key": "train.distill.lambda_state", "winner": 0.1, "runs": [
            {"value": 0.1, "run": "c", "val_macro_f1": 0.83, "reference": True},
            {"value": 0.0, "run": "d", "val_macro_f1": None},
            {"value": 0.3, "run": "e", "val_macro_f1": 0.831}]},
    ],
}


def _report():
    spec = importlib.util.spec_from_file_location("report_stage2", ROOT / "scripts" / "train" / "report_stage2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_rounds_table_marks_reference_winner_and_failures():
    text = "\n".join(_report().rounds_lines(ROUNDS))
    assert "| r1_kd | `train.distill.lambda_kd` | 1.0 | 0.8000 | reference |" in text
    assert "| r1_kd | `train.distill.lambda_kd` | 2.0 | 0.8300 | chosen |" in text
    assert "| r2_state | `train.distill.lambda_state` | 0.1 | 0.8300 | reference, chosen |" in text   # tie kept ref
    assert "| r2_state | `train.distill.lambda_state` | 0.0 | failed |" in text
    assert "`train.distill.lambda_kd` = 2.0" in text and "test" not in text.lower()


def test_report_cli_uses_rounds_json(tmp_path):
    (tmp_path / "tune").mkdir()
    (tmp_path / "tune" / "rounds.json").write_text(json.dumps(ROUNDS), encoding="utf-8")
    out = tmp_path / "r.md"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "train" / "report_stage2.py"), "--out", str(out),
                    "--tuning", str(tmp_path / "tune")], check=True, capture_output=True)
    assert "## Stage 2 tuning" in out.read_text(encoding="utf-8")
