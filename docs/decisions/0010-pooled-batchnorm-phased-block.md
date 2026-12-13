# ADR 0010 — BatchNorm statistics pooled over real packets; the spiking block runs in phases

**Status:** accepted, 13 Dec 2026. Supersedes the "BN per packet inside the time loop" part of ADR 0005.

**Context.** Stage 1 of the spiking student on Edge-IIoTset (Kaggle Version 7, commit 5459b6e, 20 epochs)
failed while the teacher reached 0.874 test macro-F1:

| model | train loss (last epoch) | best val macro-F1 | test macro-F1 |
|---|---:|---:|---:|
| mamba_teacher | 0.049 | 0.886 | 0.874 |
| spiking_ssm_nonselective | 0.094 | 0.307 | 0.295 |
| spiking_mamba | 0.80 (0.24 at epoch 2, then rising) | 0.141 | 0.160 |

The non-selective control fitted its training data (loss close to the teacher's) but not in eval mode.
Re-scoring its checkpoint on 3,072 **training** flows gave macro-F1 0.31 in eval mode against 0.66 with
BatchNorm in training mode (batch statistics); on validation flows 0.31 against 0.41.

The cause is in the v0 block (ADR 0005). The two BatchNorms inside the time loop (after the conv and after
the SSM readout) were called once per packet. In training, each packet position was therefore normalised with
its own batch statistics, and those statistics change a lot from packet 1 to packet 64: the readout grows as
the state fills, and at late positions most flows are padding. In eval, one running average over all
positions replaced them. The network learned to rely on the per-position normalisation, and eval did not
compute the function that had been trained. Per-packet batch statistics also made a flow's prediction depend
on the other flows in its batch, which cannot happen in streaming deployment.

**Decision.**

* **Every BatchNorm of the block pools its statistics over all real packets of the batch**, so it uses the
  same statistics whether the model is in training or eval mode. Padded packets are excluded from the statistics
  (`masked_bn`); they are normalised with the same transform, as eval does with the running averages. The
  model passes `batch.mask()` to every block.
* **The block's whole-sequence forward runs in phases.** The time-parallel parts run on the whole sequence at
  once: input projections, causal depthwise conv, the BNs, selectivity and shift amounts. Only the
  recurrences loop over packets: the four LIFs and the shift-leak scan. This is possible because, with the
  default `reset_on="output"`, nothing after a BN feeds back into an earlier recurrence. So in eval mode
  it is the same function as `_core_step` run packet by packet, which `step` (deployment) still does.
  The model-contract tests check forward against step.
* The `reset_on="state"` ablation feeds the post-BN output spikes back into the state. It keeps the per-packet
  loop (`_forward_per_packet`) and its train/eval caveat. The caveat is recorded here and in the code.
* Regression tests (`tests/test_spiking_block.py`):
  * `masked_bn` equals BatchNorm over the real packets, running averages included.
  * Once the running averages hold a batch's statistics, eval reproduces the training-mode forward exactly,
    for the selective and the non-selective block. The v0 per-packet path fails this test.

**Consequences.**

* **The Version 7 Stage 1 checkpoints of both spiking models are void.** Stage 1 is retrained with this
  block before any Stage 2 run, and Stage 2 starts from the new checkpoints. The teacher and the
  non-spiking baselines are unaffected.
* Fewer operations per training step: 69k against 137k aten ops (batch 32, 52 packets, CPU profile). The
  per-packet loop was launch-bound on Kaggle's T4s, so training gets faster too.
* In eval mode every BN is still a per-channel affine map, so the Stage 3 folding into the projections and
  LIF thresholds is unchanged.
