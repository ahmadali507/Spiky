"""Latency, throughput and RAM of the exported step on one CPU core (plan 6.2; run this on the Pi).

    python scripts/deploy/bench_pi.py runs/<name>/step.onnx --threads 1 --n 2000

Reports ms per packet (median, p95), packets per second, peak RSS and the model file size.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from spiky.deploy.bench import benchmark_callable


def main(argv: list[str]) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("onnx")
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--batch", type=int, default=1, help="flows per call (report batch-of-flows throughput too)")
    a = ap.parse_args(argv)
    import onnxruntime as ort

    so = ort.SessionOptions()
    so.intra_op_num_threads = a.threads
    so.inter_op_num_threads = 1
    sess = ort.InferenceSession(a.onnx, so, providers=["CPUExecutionProvider"])
    feeds = {}
    for inp in sess.get_inputs():
        shape = [a.batch if (d is None or isinstance(d, str)) else d for d in inp.shape]
        dtype = {"tensor(float)": np.float32, "tensor(uint8)": np.uint8, "tensor(int64)": np.int64,
                 "tensor(int32)": np.int32, "tensor(int16)": np.int16, "tensor(int8)": np.int8}[inp.type]
        feeds[inp.name] = np.zeros(shape, dtype=dtype)
    res = benchmark_callable(lambda: sess.run(None, feeds), n=a.n)
    res.update({"threads": a.threads, "batch": a.batch, "packets_per_s": res["calls_per_s"] * a.batch,
                "model_file_kb": Path(a.onnx).stat().st_size / 1024})
    out = Path(a.onnx).with_suffix(f".bench_t{a.threads}_b{a.batch}.json")
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
    return res


if __name__ == "__main__":
    main(sys.argv[1:])
