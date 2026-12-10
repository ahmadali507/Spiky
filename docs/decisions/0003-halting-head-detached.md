# ADR 0003 — Halting head reads detached logits

**Status:** accepted, 10 Dec 2026 (Person B)

**Context.** The halting head (plan Section 3.7, replacing the ACT ponder cost) is trained
with BCE against "prediction is correct and stays correct". If its gradient flowed into the
backbone, the classifier would be pushed to be confidently wrong early (a confidently wrong
prediction that *stays* wrong is a perfectly consistent halting target of 0).

**Decision.** `HaltingHead` detaches the logits (and the spike-count summary) it reads. The
backbone is trained only by the per-packet CE (and later KD / state alignment). λ_halt then
only scales how fast the small head fits, not the representation.

**Consequences.** The halting head is cheap to retrain or re-tune after the backbone is frozen,
which is exactly what the τ-sweep in RQ2 and the ablation "with / without halting head" need.
