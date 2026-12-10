# Model contract v0.1 (owner: Person B)

Source of truth: `spiky/models/base.py`. Frozen at gate H0 together with the data contract.

Every model — teacher Mamba, Spiking Mamba, non-selective spiking SSM, fixed first-k Mamba,
and Person A's baselines (XGBoost wrapper, CNN-LSTM, causal Transformer, standard SNN) —
is a `StreamingModel` with exactly two entry points:

```python
out = model(batch, return_states=False)   # -> ModelOutput
#   out.logits  (B, L, C)   class logits after each packet
#   out.p_halt  (B, L)      P(current answer is final)   (plan Section 3.7)
#   out.states  list of per-layer SSM states (B, L, d_inner, d_state), only if return_states

state = model.init_state(batch_size, device)          # O(1)-in-L per-flow memory
step  = model.step(packet, state)                      # -> StepOutput(logits (B,C), state, p_halt (B,))
```

`packet` is `spiky.data.contract.Packet` (header (B,19), raw_bytes (B,64), t (B,) 0-based).
`Batch.packet(t)` slices a batch into packets; `StreamingModel.forward_by_steps` is the
reference loop and **`forward` must equal it to 1e-5** (tests/test_teacher.py). The evaluation
harness, the energy counter, the τ-sweep and the ONNX export only call these two methods.

## Spike accounting
A module whose forward output *is spikes* sets `is_spiking = True` (`SpikingModuleMixin`).
`spiky.metrics.spikes.SpikeRecorder(model)` attaches hooks to all such modules and records
**per-flow** spike counts and numel (RQ3 needs per-flow, not averaged over the test set, so
sparsity and halting interact correctly). Non-spiking MAC paths (encoder first layer, Δ/B/C
projections, Δ·B, C·u readout, halting head) are counted by Person A's MAC counter from module
shapes; they are not spikes and must not be marked `is_spiking`.

## Halting
`p_halt(t)` is produced by `HaltingHead` from `[softmax(logits_t), margin, log(t+1), extra]`,
with logits detached. Target: `spiky.train.targets.halting_targets` = 1 iff the prediction is
correct and stays correct for the rest of the flow. The harness alerts at the first t with
`p_halt > τ` or at flow end; sweeping τ gives the RQ2 curve. Models without a trained halting
head (XGBoost, fixed first-k) return a margin-based `p_halt` so the same code path works.

## Teacher Mamba (`spiky/models/mamba/teacher.py`)
Pure PyTorch, n_layers 4, d_model 64, d_inner 128, d_state 16, dt_rank 4, conv k 4;
≈130.6K parameters in the blocks, ≈170K total with the byte embedding and heads.
Sequential selective scan (L ≤ 64). `MambaBlock.scan` is the reference the student's
shift-leak scan must match state for state (Section 3.6); `return_states=True` returns h_t.

## Student (Spiking Mamba) — to be filled in weeks 2–3
Same interface. State per layer: `u` (B, d_inner, d_state) INT16-representable, conv ring
buffer (B, d_inner, 3), output LIF membrane (B, d_inner). Encoder state: previous header.
