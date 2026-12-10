# ADR 0001 — Own LIF / surrogate implementation instead of SpikingJelly nodes

**Status:** accepted, 10 Dec 2026 (Person B)

**Context.** The plan says "ATan surrogate gradient in SpikingJelly". SpikingJelly's neuron
nodes carry single-step/multi-step mode switching, internal state reset conventions and a
CuPy backend that make (a) a stateless `step(packet, state)` interface awkward and (b) ONNX
export for the Phase 6 integer audit messy.

**Decision.** `spiky/models/spiking/neurons.py` implements the ATan surrogate (alpha = 2, the
SpikingJelly default) and a soft-reset LIF in ~40 lines with an explicit membrane passed in
and out. SpikingJelly remains an optional dependency for Person A's standard-SNN baseline, and
its surrogate is numerically identical so results stay comparable.

**Consequences.** We own correctness: `tests/test_encoder.py::test_lif_soft_reset_and_surrogate`
checks the forward dynamics and the surrogate's peak gradient.
