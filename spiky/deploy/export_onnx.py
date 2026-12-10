"""Export a model's single-packet `step` to ONNX (plan Phase 6).

`StepWrapper` flattens the opaque state into a tuple of tensors so that ONNX sees a pure function
(packet, *state_in) -> (logits, p_halt, *state_out). Every StreamingModel gets this for free as long
as its state is a (nested) dict / list / tuple of tensors (None leaves are allowed).

Owner: Person A. INT8 quantization of the exported graph (onnxruntime.quantization) is TODO(A).
"""

from __future__ import annotations

from pathlib import Path

import torch
from torch import Tensor, nn

from spiky.data.contract import Packet
from spiky.models.base import StreamingModel


def flatten_state(state) -> tuple[list[Tensor], object]:
    """Return (tensors in a fixed order, a spec to rebuild the structure)."""
    if state is None:
        return [], "N"
    if isinstance(state, Tensor):
        return [state], "T"
    if isinstance(state, dict):
        keys = sorted(state)
        parts, spec = [], {}
        for k in keys:
            t, s = flatten_state(state[k])
            parts += t
            spec[k] = s
        return parts, spec
    if isinstance(state, (list, tuple)):
        parts, spec = [], []
        for v in state:
            t, s = flatten_state(v)
            parts += t
            spec.append(s)
        return parts, (type(state).__name__, spec)
    raise TypeError(f"unsupported state leaf {type(state)}")


def unflatten_state(tensors: list[Tensor], spec):
    it = iter(tensors)

    def rebuild(s):
        if s == "N":
            return None
        if s == "T":
            return next(it)
        if isinstance(s, dict):
            return {k: rebuild(v) for k, v in s.items()}
        kind, items = s
        vals = [rebuild(v) for v in items]
        return tuple(vals) if kind == "tuple" else vals
    return rebuild(spec)


class StepWrapper(nn.Module):
    def __init__(self, model: StreamingModel, example_state):
        super().__init__()
        self.model = model
        _, self.spec = flatten_state(example_state)

    def forward(self, header: Tensor, raw_bytes: Tensor, t: Tensor, *state: Tensor):
        st = unflatten_state(list(state), self.spec)
        out = self.model.step(Packet(header=header, raw_bytes=raw_bytes, t=t), st)
        new_state, _ = flatten_state(out.state)
        return (out.logits, out.p_halt, *new_state)


def export_step(model: StreamingModel, path: str | Path, example: Packet, opset: int = 17) -> Path:
    model.eval()
    state = model.init_state(example.header.shape[0], example.header.device)
    flat, _ = flatten_state(state)
    wrapper = StepWrapper(model, state)
    names_in = ["header", "raw_bytes", "t"] + [f"state_in_{i}" for i in range(len(flat))]
    names_out = ["logits", "p_halt"] + [f"state_out_{i}" for i in range(len(flat))]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(wrapper, (example.header, example.raw_bytes, example.t, *flat), str(path),
                      input_names=names_in, output_names=names_out, opset_version=opset, dynamo=False)
    return path
