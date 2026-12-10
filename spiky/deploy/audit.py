"""Integer-only operator audit of an exported step graph (plan 6.2).

Passes when the graph contains only integer adds, shifts, compares, table lookups, the 8-bit
selectivity MACs and shape plumbing: no Exp, Sigmoid, Softplus, SiLU/Mul-on-state, Div or Log.
"""

from __future__ import annotations

from pathlib import Path

ALLOWED_INTEGER_OPS = frozenset({
    "Add", "Sub", "Neg", "BitShift", "And", "Or", "Xor", "Not", "Less", "LessOrEqual", "Greater",
    "GreaterOrEqual", "Equal", "Where", "Clip", "Max", "Min", "Abs", "Sign", "Gather", "GatherElements",
    "Cast", "Reshape", "Transpose", "Concat", "Split", "Slice", "Squeeze", "Unsqueeze", "Identity", "Constant",
    "ConstantOfShape", "Shape", "Expand", "Flatten", "ReduceSum", "MatMulInteger", "QLinearMatMul",
    "QLinearConv", "ConvInteger", "QuantizeLinear", "DequantizeLinear", "DynamicQuantizeLinear", "ArgMax",
    "Pad", "Tile", "Range", "CumSum",
})
FORBIDDEN_HINTS = frozenset({"Exp", "Log", "Sigmoid", "Softplus", "Softmax", "Tanh", "Div", "Pow", "Sqrt",
                             "Erf", "Gelu", "HardSigmoid", "LeakyRelu", "Mul", "MatMul", "Gemm", "Conv"})


def audit_onnx(path: str | Path, allowed: frozenset[str] = ALLOWED_INTEGER_OPS,
               allow_float_ops: frozenset[str] = frozenset()) -> dict:
    """Return {'ops': {op: count}, 'forbidden': {...}, 'passed': bool}."""
    import onnx

    model = onnx.load(str(path))
    counts: dict[str, int] = {}
    for node in model.graph.node:
        counts[node.op_type] = counts.get(node.op_type, 0) + 1
    ok = allowed | allow_float_ops
    forbidden = {op: n for op, n in counts.items() if op not in ok}
    return {"ops": dict(sorted(counts.items())), "forbidden": forbidden, "passed": not forbidden,
            "n_nodes": len(model.graph.node)}
