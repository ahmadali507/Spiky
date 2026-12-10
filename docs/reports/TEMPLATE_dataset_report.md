# Dataset report: <dataset>

Built from: `configs/data/<dataset>.yaml` at commit `<sha>` on <date>.

## Captures used
| capture | class | packets | flows | dropped |
|---|---|---:|---:|---:|

## Flows per class and split
(`meta.json: class_counts`)

## Flow-length distribution per class
Stored length (1..64) and true length; fraction of one-packet flows per class. Needed to interpret
RQ2: a class whose flows are mostly one packet long cannot show an early-exit advantage.

## De-duplication and caps
Flows before / after de-dup; classes capped at 50k; classes under 1k flows (report CIs for these).

## Shortcut features
Train once with and once without TTL / TCP window (`model.mask_shortcut_features=true`); gap in
macro-F1. If large, drop them for RQ4.

## Known issues
