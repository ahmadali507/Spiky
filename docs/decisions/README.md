# Decision records

Short notes on choices that are not obvious from the plan or the code. One file per decision,
numbered. Add one whenever a design question is settled in a sync.

| # | Decision |
|---|----------|
| [0001](0001-own-lif.md) | Own LIF / ATan surrogate implementation; SpikingJelly only for the SNN baseline |
| [0002](0002-sign-magnitude-shift.md) | Integer leak uses sign-magnitude shift `u − sign(u)(|u| >> k)` |
| [0003](0003-halting-head-detached.md) | Halting head reads detached logits |
| [0004](0004-repo-layout-and-skeletons.md) | One package per work area, registry-driven scripts, skeletons that fail loudly |
| [0005](0005-spiking-block-v0.md) | Spiking block v0: spikes into every projection, BN before each LIF, dense readout on the residual, S4D-style non-selective control |
