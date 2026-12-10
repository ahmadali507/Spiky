"""Export a checkpoint's step() to ONNX and run the integer-only audit (plan Phase 6).

    python scripts/deploy/export_step.py runs/teacher_synthetic/best.pt --out runs/teacher_synthetic/step.onnx

The FP32 teacher is *expected* to fail the audit (Exp, Softplus, Mul); it is the negative control.
TODO(A): INT8 quantization of the graph with onnxruntime.quantization before the audit and the Pi run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch

from spiky.data.contract import BYTES_PER_PACKET, N_HEADER, Packet
from spiky.deploy.audit import audit_onnx
from spiky.deploy.export_onnx import export_step
from spiky.utils.checkpoint import load_checkpoint


def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkpoint")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    model, name, _ = load_checkpoint(a.checkpoint, "cpu")
    example = Packet(header=torch.zeros(1, N_HEADER), raw_bytes=torch.zeros(1, BYTES_PER_PACKET, dtype=torch.uint8),
                     t=torch.zeros(1, dtype=torch.long))
    out = Path(a.out) if a.out else Path(a.checkpoint).parent / "step.onnx"
    export_step(model, out, example)
    report = audit_onnx(out)
    (out.with_suffix(".audit.json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[export] {name} -> {out} ({report['n_nodes']} nodes); integer-only audit "
          f"{'PASSED' if report['passed'] else 'FAILED: ' + str(report['forbidden'])}")
    return report


if __name__ == "__main__":
    main(sys.argv[1:])
