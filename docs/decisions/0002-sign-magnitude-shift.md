# ADR 0002 — Integer leak uses a sign-magnitude shift

**Status:** accepted, 10 Dec 2026 (Person B)

**Context.** The corrected recurrence is `u ← u − (u >> k)` (plan Section 3.4). An arithmetic
right shift of a negative two's-complement integer rounds toward −∞, so `−3 >> 1 = −2` while
`3 >> 1 = 1`. After one step, `3 → 2` but `−3 → −1`: negative states lose magnitude faster than
positive ones (and `−1 → 0` in a single step for every k). The decay would be biased by the
sign of the state, which the float teacher's `h_t = Ā h_{t−1} + …` never is.

**Decision.** `shift_leak_step_int` computes `u − sign(u)·(|u| >> k)`, which is symmetric and
reaches zero. On hardware this is one extra sign test; it does not change the multiplier-free
claim. The float training path `u − u·2^-k` is exact for integer-valued u and matches the
integer path within one unit (`tests/test_shift_leak.py`).

**Consequences.** The Stage 3 integer audit must check for the sign-magnitude form, and the C /
ONNX kernel in Phase 6 implements this exact operation.
