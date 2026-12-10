"""Per-flow operation counter through forward hooks (plan 6.1, RQ3).

Counts, per sample in the batch, for every nn.Linear / nn.Conv1d:
  * MACs  = output elements x fan-in, when the input is dense (non-spiking path)
  * SOPs  = non-zero input entries x fan-out, when the input is a spike tensor (values in {-1, 0, 1})

Per-flow accounting means counts are kept per sample and per packet (time step), so halting can
truncate them at L_halt and sparsity x halting interact correctly. The spike-vs-dense decision is a
heuristic (ternary values); a model can override it by setting `module.spike_input = True/False`.

Owner: Person A. Implemented: hook plumbing, per-sample MAC/SOP totals for Linear/Conv1d, energy under
both conventions. TODO(A): per-time-step attribution for the step() path, custom ops of the spiking
block (the shift-leak update is adds and shifts only: count them as ACs), and the memory estimate.
"""

from __future__ import annotations

from collections import defaultdict

import torch
from torch import Tensor, nn

from spiky.energy.constants import energy_pj


def _is_spike_tensor(x: Tensor) -> bool:
    if x.dtype in (torch.bool, torch.int8, torch.uint8):
        return True
    if not x.is_floating_point():
        return False
    xs = x.flatten()[:4096]
    return bool(((xs == 0) | (xs == 1) | (xs == -1)).all())


class OpCounter:
    """Context manager: `with OpCounter(model) as c: model(batch)`; then `c.per_sample()`."""

    def __init__(self, model: nn.Module):
        self.model = model
        self._handles = []
        # per module: counts of the current batch (B,), and closed batches as a list of (B_i,)
        self.macs: dict[str, Tensor] = {}
        self.sops: dict[str, Tensor] = {}
        self._done_macs: dict[str, list[Tensor]] = defaultdict(list)
        self._done_sops: dict[str, list[Tensor]] = defaultdict(list)

    def _add(self, store: dict[str, Tensor], name: str, per_sample: Tensor) -> None:
        cur = store.get(name)
        if cur is not None and cur.shape[0] != per_sample.shape[0]:
            self.next_batch()            # safety net: a new batch size means a new batch
            cur = None
        store[name] = per_sample.detach().cpu() if cur is None else cur + per_sample.detach().cpu()

    def next_batch(self) -> None:
        """Close the current batch so the next one's per-flow counts are concatenated, not added.
        Call it after every batch (`forward`, or the `step` loop over one batch)."""
        for name, c in self.macs.items():
            self._done_macs[name].append(c)
        for name, c in self.sops.items():
            self._done_sops[name].append(c)
        self.macs.clear()
        self.sops.clear()

    def _all(self, done: dict[str, list[Tensor]], cur: dict[str, Tensor]) -> dict[str, Tensor]:
        out = {}
        for name in set(done) | set(cur):
            parts = list(done.get(name, [])) + ([cur[name]] if name in cur else [])
            out[name] = torch.cat(parts)
        return out

    def _hook(self, name: str):
        def fn(module: nn.Module, inputs, output: Tensor):
            x = inputs[0]
            B = x.shape[0]
            spike = getattr(module, "spike_input", None)
            if spike is None:
                spike = _is_spike_tensor(x)
            if isinstance(module, nn.Linear):
                fan_in, fan_out = module.in_features, module.out_features
                if spike:
                    nnz = (x != 0).reshape(B, -1).sum(1).float()
                    self._add(self.sops, name, nnz * fan_out)
                else:
                    n_vec = x.reshape(B, -1).shape[1] // fan_in
                    self._add(self.macs, name, torch.full((B,), float(n_vec * fan_in * fan_out)))
            elif isinstance(module, nn.Conv1d):
                k = module.kernel_size[0]
                fan_in = module.in_channels // module.groups * k
                out_elems = output.reshape(B, -1).shape[1]
                if spike:
                    nnz = (x != 0).reshape(B, -1).sum(1).float()
                    self._add(self.sops, name, nnz * k * (module.out_channels // module.groups))
                else:
                    self._add(self.macs, name, torch.full((B,), float(out_elems * fan_in)))
        return fn

    def __enter__(self) -> OpCounter:
        for name, m in self.model.named_modules():
            if isinstance(m, (nn.Linear, nn.Conv1d)):
                self._handles.append(m.register_forward_hook(self._hook(name)))
        return self

    def __exit__(self, *exc) -> None:
        for h in self._handles:
            h.remove()
        self._handles.clear()

    def per_sample(self) -> dict[str, Tensor]:
        """(N,) MACs and SOPs per flow over every batch seen so far."""
        macs = self._all(self._done_macs, self.macs)
        sops = self._all(self._done_sops, self.sops)
        return {"macs": sum(macs.values()) if macs else torch.zeros(0),
                "sops": sum(sops.values()) if sops else torch.zeros(0)}

    def per_module(self) -> dict[str, dict[str, float]]:
        """Mean MACs / SOPs per flow for every hooked module (the op table of docs/reports)."""
        macs = self._all(self._done_macs, self.macs)
        sops = self._all(self._done_sops, self.sops)
        return {name: {"macs": float(macs[name].mean()) if name in macs else 0.0,
                       "sops": float(sops[name].mean()) if name in sops else 0.0}
                for name in set(macs) | set(sops)}

    def energy_per_sample_pj(self, convention: str = "int8") -> Tensor:
        p = self.per_sample()
        macs = p["macs"] if p["macs"].numel() else torch.zeros_like(p["sops"])
        sops = p["sops"] if p["sops"].numel() else torch.zeros_like(macs)
        return torch.tensor([energy_pj(float(m), float(s), convention) for m, s in zip(macs, sops, strict=True)])

    def summary(self) -> dict[str, float]:
        p = self.per_sample()
        out = {}
        for k, v in p.items():
            out[f"{k}_mean"] = float(v.mean()) if v.numel() else 0.0
        for conv in ("fp32", "int8"):
            e = self.energy_per_sample_pj(conv)
            out[f"energy_{conv}_pj_mean"] = float(e.mean()) if e.numel() else 0.0
        return out
