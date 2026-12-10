# ADR 0004: One package per work area, registry-driven scripts, skeletons that fail loudly

Date: 2026-12-10. Status: accepted.

## Context
Two people start on day 1 with two contracts. Person A's areas (data, baselines, evaluation,
energy, deployment) span a dozen scripts that all need the same plumbing: a model built from a
config, a dataset loaded from shards, metrics computed the same way for every model. Without a
shared structure that plumbing is written twice and drifts.

## Decision
* `spiky/<area>/` per work area with a package docstring stating its scope and owner; CLIs in
  `scripts/<area>/`; configs in `configs/<area>/`; one test file per area.
* A single model registry (`spiky/baselines/registry.py`). Training, evaluation, energy and export
  resolve `model.name`; a baseline is added by registering a builder.
* Unfinished components exist as skeletons with the final signatures and raise
  `NotImplementedError` pointing at a `TODO(A)` / `TODO(B)` comment. The contract test-suite
  parametrizes over the registry and *skips* unimplemented models by name, so CI stays green and
  the to-do list is `grep TODO(`.
* Mechanical, contract-bound code is implemented up front (reader, flow builder, features, splits,
  shards, metrics, statistics, counters, export, audit); research-critical, dataset-specific code
  (labels, attacker identification, CSV joins, quantization choices) is left to its owner.

## Consequences
Person A starts at the labelling rules, not at folder layout. The cost is that skeleton signatures
may need to change; that is cheap because each has one call-site in a script and one test.
