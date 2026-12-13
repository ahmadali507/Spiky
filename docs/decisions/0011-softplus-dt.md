# ADR 0011 — dt through softplus, as in the teacher

**Status:** accepted, 13 Dec 2026. Replaces the identity-slope clamp for dt of ADR 0005 (plan 3.3).

**Context.** With the BatchNorm fix of ADR 0010, the non-selective control trained stably. `spiking_mamba`
still did not. On 6,000 real Edge-IIoTset flows its training loss rose in the third epoch (0.211 to 0.268)
while the learning rate was annealing. Version 7 (20 epochs) showed the same: 0.24 at epoch 2, then 0.80.
An instrumented run located the cause:

* The gradient norm before clipping averaged about 800 in the first 25 steps and 20–70 later, with
  peaks above 4,000. Training clips the norm to 1.0, so the largest gradient sets the direction of every step.
* That gradient was `dt_proj`'s: 94–99 % of the norm in most windows after the first epoch. Every other
  parameter's step shrank accordingly.
* 30–47 % of the raw dt values sat below `dt_floor`.

The shift amount is k = −log2(1 − exp(dt·A)), and d k / d dt ≈ 1/(dt·ln 2) grows without bound as dt gets
small. The teacher computes dt = softplus(raw), whose slope is ≈ dt for small dt, so the raw gradient is
O(1). ADR 0005 replaced softplus with clamp(raw) to avoid a transcendental op on the hardware. That clamp
has slope 1 everywhere, so the raw gradient grows like 1/dt: at dt = 0.005 it is 288 against 1.4 through
softplus (`tests/test_spiking_block.py`). In the non-selective control, dt is a single parameter per channel
and the effect is milder; in the selective student it reaches `dt_proj` from every flow and packet.

**Decision.** dt = clamp(softplus(raw), dt_floor, dt_clip), with the straight-through clamp as before. Raw
values are initialised to the inverse softplus of a log-uniform dt in [dt_min, dt_max], as the teacher does.
It is a config flag, `model.dt_param`: `softplus` is the default; `clamp` is v0, kept for ablations and for
old checkpoints. The selective student and the non-selective control use the same setting, so RQ1 still
compares selectivity alone.

**Consequences.**

* Hardware cost is unchanged. At inference, dt and k are already planned as 256-entry tables indexed by the
  8-bit pre-activation (plan 3.3, Stage 3). The table can hold softplus as easily as a clamp. The float
  student already uses Exp and Log2 to compute k, so the integer-only audit (`spiky/deploy/audit.py`) applies
  only after Stage 3 replaces this chain with tables, as before.
* Raw dt now relates to dt exactly as in the teacher. That is one less difference between the dynamics Stage
  2 aligns.
* With ADR 0010, this voids the Version 7 Stage 1 checkpoints of both spiking models, which are retrained
  with both changes.
