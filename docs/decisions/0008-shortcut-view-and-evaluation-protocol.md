# ADR 0008 — One input view for every model (relative TTL / window), and one evaluation protocol

**Status:** accepted, 13 Dec 2026. Builds on ADR 0007, which kept TTL and the TCP window as header features 4
and 10 and left the choice of how models see them open. This ADR replaces the model flag
`mask_shortcut_features` in the training configs.

**Context.** Two questions came up before the first Kaggle runs.

1. *How should models see TTL and TCP window?* Both testbeds have one or two attacker machines, so the absolute
   values name the attacker's operating system: a model can score well by recognising the host instead of the
   attack, and that does not carry over to another network. ADR 0007's teacher configs dropped the two
   features through a model flag, while the baselines kept them. Models compared under different inputs
   are not a fair comparison, and dropping the features also throws away real signal: a TTL that changes inside
   a flow (spoofing, a relaying MITM host) and TCP window dynamics (zero windows, scaling during a flood).
2. *How should results be scored?* The baseline runner scored only fine labels on the dataset's own splits. The plan also
   needs metrics at natural class proportions (the splits are capped, ADR 0007) and the cross-dataset
   protocol for RQ4. The macro-F1 also averaged over every class index, so a class absent from a split
   counted as F1 0.

**Decision.**

1. *One data view, chosen in the data config, applied for every model.* `data.shortcut_features` is one of
   `keep | drop | relative`. `spiky.data.dataset.load_shard` applies it after loading (and after an optional
   re-scaling), so the teacher, the student, every baseline, the evaluation harness and the energy script
   see the same input. The harness and energy scripts read the view from the checkpoint's config. The default
   (`configs/default.yaml`) is **`relative`**: each packet's TTL and window minus the value of the first packet in
   the same direction of the flow. A host's own level cancels, and only changes inside the flow remain. The view is
   causal: it needs only the first packet of each direction, so it works in streaming deployment (the
   switch keeps two bytes per direction). It is computed on the normalised values, which are an affine (or
   log-then-affine) view of the raw ones, so it is the same as differencing the raw values and then
   scaling. Padding is left as it is. `keep` and `drop` stay available as ablations (plan 2.5). The model flag
   `mask_shortcut_features` stays for back-compatibility and is `false` in every config.
2. *Macro-F1 over the classes present in the truth or the predictions* (scikit-learn's default), with
   optional sample weights. `spiky.metrics.classification.macro_f1` and the XGBoost `fast_macro_f1` both
   follow it. A class with no flow in a split no longer pulls the average down.
3. *Weighted metrics next to the plain ones.* Every evaluation also reports metrics weighted by the per-flow
   `weight` (occurrence counts × natural/written; ADR 0007), which estimate the metrics at the testbed's
   natural class proportions. The results tables have a "Macro-F1 at natural proportions" table.
4. *Cross-dataset protocol (RQ4) in the runner.* With `data.label_key: shared_label`, a job trains on the six
   shared classes (flows outside the shared taxonomy, `-1`, are left out) and is tested on its own splits.
   It is also tested on the test split of every other dataset whose shards are built (`cross_<dataset>`). Each
   cross test set is re-scaled to the source dataset's training statistics (`renormalize`), then passed through
   the same view, and scored on the classes the source train split has. `run_baselines.py --label-key
   shared_label` writes these runs to `<run_root>_shared`; the results table gains a cross-dataset section.

**Evidence** (`docs/reports/shard_probe.md`: gradient-boosted trees on per-flow summaries of the first 16
packets; macro-F1 on test):

| | keep | drop | relative |
|---|---:|---:|---:|
| Edge-IIoTset in-distribution | 0.825 | 0.835 | 0.839 |
| TON_IoT in-distribution | 0.891 | 0.844 | 0.847 |
| Edge-IIoTset → TON_IoT (shared classes) | 0.208 | 0.263 | 0.293 |
| TON_IoT → Edge-IIoTset (shared classes) | 0.224 | 0.245 | 0.244 |

On TON_IoT, `keep` is 0.04-0.05 higher in-distribution. With only raw TTL and window the probe reaches 0.771
on TON_IoT and 0.691 on Edge-IIoTset, so most of that gain is host identity. The gain also goes the wrong way
across datasets: `keep` transfers worst in both directions. `relative` matches or beats `drop`
everywhere, and transfers best from Edge-IIoTset. The plan weights seen and unseen data equally, and
the product has to work on networks it was not trained on, so `relative` is the default.

**Consequences.**

* Every reported number names its view (`shortcut_features` in each `result.json` and evaluation file). The
  paper's headline numbers use `relative`; the shortcut ablation reports `keep` and `drop` beside it.
* Numbers from before this ADR (macro-F1 over all class indices, teacher with the model-level mask) are not
  comparable with later ones and are not reported.
* Cross-dataset numbers need the target's shards built; CIC-IoT2023 joins the cross tests once it is built.
* `relative` loses the first packet's absolute TTL. If an attack is only visible through it (for example, a
  scanner that sets a fixed TTL), that attack goes undetected. We accept this. Per-class F1 under `keep` against
  `relative` in the ablation shows where it matters.
