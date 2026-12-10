# 05 · Energy accounting (plan Section 6, RQ3)

**Rule:** report both conventions, headline the INT8 one, say that all energies are estimates.

| piece | code | status |
|---|---|---|
| Horowitz constants, conventions A (FP32) and B (INT8 + 32-bit accumulate), SRAM estimate | `spiky/energy/constants.py` | done, pinned by `tests/test_energy_deploy.py` |
| per-sample MAC / SOP counter through forward hooks on `Linear` / `Conv1d`; spike inputs detected as ternary tensors or declared with `module.spike_input` | `spiky/energy/counter.py` | done for whole-sequence forward |
| spike counts per module per flow | `spiky/metrics/spikes.py::SpikeRecorder` (B) | done |
| CLI | `scripts/energy/run_energy.py` | writes `energy_<split>.json` next to the checkpoint |

**Open items (`TODO(A)`):** per-time-step attribution so counts stop at `L_halt` for the chosen τ
(run the counter through `forward_by_steps` or hook `step`); count the shift-leak update as
accumulates (adds and shifts only; the 8-bit selectivity generator is the only MAC path); join spike
rates with fan-out to get SOPs for the spiking block's custom modules; the memory-access estimate.

**Review gate (week 7):** Person B reviews this code against plan Section 6.1 before any RQ3 number
is produced. Write the op table per model (which module counts as MAC, which as AC) into
`docs/reports/energy_op_table.md` so the review is a diff of two tables, not of code.
