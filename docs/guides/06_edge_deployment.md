# 06 · Edge deployment (plan Phase 6, Section 6.2)

| step | code | status |
|---|---|---|
| export `step()` to ONNX with the state flattened to tensors | `spiky/deploy/export_onnx.py` | done for any model whose state is dicts / lists / tuples of tensors |
| integer-only operator audit | `spiky/deploy/audit.py` | done; the FP32 teacher is the negative control and fails as expected |
| latency / throughput / RAM benchmark | `spiky/deploy/bench.py`, `scripts/deploy/bench_pi.py` | done; run on the Pi with one core pinned |
| Pi environment | `scripts/deploy/setup_pi.sh` | numpy + onnxruntime only, no torch |

```bash
python scripts/deploy/export_step.py runs/<name>/best.pt           # -> step.onnx + step.audit.json
taskset -c 2 python scripts/deploy/bench_pi.py runs/<name>/step.onnx --threads 1 --batch 1
```

**Open items (`TODO(A)`):** INT8 quantization of the exported graph (`onnxruntime.quantization`,
static, calibrated on the validation split) before the audit and the benchmark; model file size and
state-per-flow bytes in the report (plan 6.2 expects ≈130 KB and ≈18 KB); the batch-of-flows
throughput table for batch sizes in `configs/deploy/pi.yaml`.

**Targets:** < 1 ms per packet, > 1,000 packets/s on one core. A failed target is a reported result.
