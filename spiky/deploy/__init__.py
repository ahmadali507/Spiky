"""Edge deployment (plan Phase 6, owner: Person A): ONNX export of step(), integer audit, Pi benchmark."""

from spiky.deploy.audit import ALLOWED_INTEGER_OPS, audit_onnx
from spiky.deploy.bench import benchmark_callable
from spiky.deploy.export_onnx import StepWrapper, export_step

__all__ = ["ALLOWED_INTEGER_OPS", "audit_onnx", "benchmark_callable", "StepWrapper", "export_step"]
