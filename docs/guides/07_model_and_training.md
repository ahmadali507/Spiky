# 07 · Model and training (plan Section 3, Phases 2–3, 5; owner B)

Built: the model contract (`spiky/models/base.py`), the FP32 teacher with `forward == step`
(`spiky/models/mamba/teacher.py`), the hybrid spike encoder, the corrected shift-leak scan with a
straight-through `k_t`, the soft-reset LIF, the halting head and its "correct and stays correct"
target, the shared training loop (`spiky/train/train_teacher.py`), per-flow spike recording.

Next: Spiking Mamba block v0 (float) and the non-selective variant through the same code path,
Stage 1 → 3 training, the INT8 conventional Mamba, ablations. ADRs in `docs/decisions/`.
