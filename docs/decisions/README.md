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
| [0006](0006-real-data-build-and-labels.md) | Real-data build: parallel streaming extraction with a per-capture cache; Edge-IIoTset and TON_IoT label rules from the captures (attacker range 192.168.1.30-39) |
| [0007](0007-split-dedup-weights-masking-v2.md) | Schema v2 masking (TTL, window, host clocks and counters, ICMP-quoted datagrams); time-blocked split over distinct sequences per recording; classes under 5 distinct flows per split left out; occurrence weights; TON_IoT CSV index and tie rule |
| [0008](0008-shortcut-view-and-evaluation-protocol.md) | One input view for every model (`data.shortcut_features: relative` TTL / window); macro-F1 over present classes; weighted metrics; cross-dataset protocol in the runner |
| [0009](0009-edge-iiotset-only.md) | Edge-IIoTset only: TON_IoT neither trained nor tested on; batches on fine labels; Stage 1 students in the first batch |
| [0010](0010-pooled-batchnorm-phased-block.md) | Spiking block BNs pool statistics over real packets (train = eval); whole-sequence forward in phases; Version 7 Stage 1 retrained |
| [0011](0011-softplus-dt.md) | dt = clamp(softplus(raw)) as in the teacher: the identity-slope clamp made the dt gradient grow like 1/dt and destabilised the selective student |
| [0012](0012-rq2-early-detection-metrics.md) | RQ2 early detection: attack alarm = halt with an attack class; monitor policy headline, decide-once for comparison; benign false alarms per flow and per packet; headline table on flows of 5+ packets; tau chosen on validation only (FAR budget); stratified bootstrap CIs |
| [0013](0013-remove-unused-datasets-and-search.md) | Remove what Edge-IIoTset runs do not use: TON_IoT / CIC-IoT2023 code and configs, the baseline random search, zero-day and unused configs; the cross-dataset path stays |
