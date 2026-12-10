# ADR 0005 — Spiking Mamba block v0: where the spikes, the norms and the readout sit

**Status:** accepted, 11 Dec 2026 (Person B)

**Context.** Plan Section 3 fixes the recurrence (shift-leak scan, ADR 0002), the output
neuron (threshold and soft reset on the output, not the state) and the gate (binary mask), but
leaves four things open that decide whether the energy claims hold and whether Stage 3 can be
integer-only: which projections receive spikes, how activations are normalised, what the
classifier reads, and how the non-selective control is parameterised.

**Decisions.**

1. *Every `nn.Linear` and the depthwise conv receive spikes.* The block input is the residual
   stream passed through BatchNorm and a LIF (`lif_in`), so `in_proj` sees binary spikes. A
   second LIF (`lif_x`) sits between `in_proj` and the conv so the conv is also accumulate-only
   (the plan says both "receive spikes"; without `lif_x` the conv would run on a dense tensor).
   `x_proj` reads the conv spikes, `out_proj` reads the gated output spikes. The only multiplies
   left are `(dt_t B_t) c_t`, `<C_t, u_t>` and `D c_t`, exposed by
   `SpikingMambaBlock.manual_ops_per_packet()` for Person A's energy counter, which sees the rest
   through hooks. `spike_before_conv=False` is the ablation that puts the conv back on MACs.
2. *BatchNorm before every LIF, slow running average inside the time loop.* The risk table's
   mitigation for dead or saturated spikes. The three BNs on the input side are ordinary
   time-distributed BNs. The two inside the loop (after the conv, after the readout) are called
   once per packet; their running statistics use momentum 0.01 so eval statistics average over
   packet positions instead of tracking the last few packets of the last batch. In eval mode each
   BN is a per-channel affine map that folds into the preceding projection and the LIF threshold
   (Stage 3). Consequence: spike rates in eval mode are only meaningful once the running
   statistics have seen a few batches; tests check init rates in train mode.
3. *The classifier is a d_model x C linear on the residual stream.* The residual stream is the
   sum over blocks of `out_proj(spikes)`, i.e. an integer accumulation of output spikes, which
   is the plan's "accumulated output spikes give class logits". The readout is the only dense
   matmul besides the halting head (64 x 6 per packet, negligible) and has no LayerNorm, so
   nothing in the step path needs a square root or a division.
4. *The non-selective control uses S4D-style parameters.* `selective=False` replaces the
   `x_proj` / `dt_proj` projections by a per-channel `dt` and per-channel, per-state `B` and
   `C` parameters with the same shapes the scan consumes; the shift amounts `k` become constants
   per (channel, state). Parameter count differs by about 2.4 percent (168.0K vs 172.1K); every
   other module, width and the encoder are identical, so RQ1 compares selectivity and nothing
   else.
5. *`dt` through a straight-through clamp, not softplus.* `dt = clamp(x, 1e-4, 0.5)` in the
   forward pass (piecewise linear, integer-friendly), identity gradient in the backward pass so
   a channel that drifts below the floor can recover. `dt_proj` weights are initialised ten
   times smaller than in the teacher because the clamp has no soft region.
6. *`reset_on="state"` ablation semantics.* The output neuron becomes a stateless threshold on
   the readout and the SSM state rows of the channels that fired are zeroed (hard reset of the
   state). This is the "reset on the state itself" variant the plan keeps for Phase 5.

**Consequences.** `forward` runs the same `_core_step` the streaming `step` calls, so the two
paths agree by construction (tests check 1e-4 anyway, under every ablation flag). The step is
launch-bound on the GPU (about 3.5 s per batch of 64 flows x 64 packets for forward and backward,
58K kernel launches); synthetic-scale training is fine, Stage 1 on the real datasets will want
CUDA graphs or `torch.compile` on `_core_step`, tracked in docs/guides/07_model_and_training.md.
