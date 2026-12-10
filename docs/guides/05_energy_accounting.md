# 05 · Energy accounting (plan Section 6, RQ3)

**Rule:** report both conventions, headline the INT8 one, say that all energies are estimates.

| piece | code | status |
|---|---|---|
| Horowitz constants, conventions A (FP32) and B (INT8 + 32-bit accumulate), SRAM estimate | `spiky/energy/constants.py` | done, pinned by `tests/test_energy_deploy.py` |
| per-sample MAC / SOP counter through forward hooks on `Linear` / `Conv1d`; spike inputs detected as ternary tensors or declared with `module.spike_input` | `spiky/energy/counter.py` | done for whole-sequence forward |
| spike counts per module per flow | `spiky/metrics/spikes.py::SpikeRecorder` (B) | done |
| CLI | `scripts/energy/run_energy.py` | writes `energy_<split>.json` next to the checkpoint |

**Open items (`TODO(A)`):** per-time-step attribution so counts stop at `L_halt` for the chosen τ
(run the counter through `forward_by_steps` or hook `step`); add the arithmetic that lives outside
`nn.Linear` / `nn.Conv1d` (see below); the memory-access estimate.

**What the spiking model exposes for you (ADR 0005).** Every projection in
`spiky/models/spiking/block.py` is an `nn.Linear` or `nn.Conv1d` whose *input is spikes*, so the
hook counter sees them as SOPs: `input_proj`, `in_proj`, `conv1d` (called once per packet on a
ring buffer), `x_proj`, `out_proj`. `dt_proj` reads a dense 4-wide vector (MACs, tiny). The
classifier and the halting head are dense (MACs, tiny). The only arithmetic the hooks cannot see
is the scan itself; `model.manual_ops_per_packet()` returns it per packet and per flow:
`mac` = `(dt_t B_t)` outer product and `<C_t, u_t>` readout (2·d_inner·d_state per block, INT8×INT16
in Stage 3), `acc` = the shift-leak update (shift + two adds per state element) and `D c_t`.
Multiply by the number of packets actually processed (the halting packet, not `L`) and add to the
hook totals. Every spiking module (LIFs, gate, encoder) fires its hook in both `forward` and `step`
mode, so `SpikeRecorder` gives per-flow spike counts on either path.

**Review gate (week 7):** Person B reviews this code against plan Section 6.1 before any RQ3 number
is produced. Write the op table per model (which module counts as MAC, which as AC) into
`docs/reports/energy_op_table.md` so the review is a diff of two tables, not of code.
