# Spiking Mamba student: trained checkpoints (Edge-IIoTset)

Selective spiking state-space student from the Spiky project (github.com/ahmadali507/Spiky, private).
Trained on Kaggle (2 x T4) on Edge-IIoTset, seed 0. Bundle made on 20 December 2026.

## Files

| File | What it is |
|---|---|
| `spiking_mamba_stage2.pt` | **Final model.** Stage 2 (distilled from the Mamba teacher, preset weights), best validation epoch 10. Test macro-F1 0.805, validation 0.829. |
| `spiking_mamba_stage1.pt` | Stage 1 (labels only), best validation epoch 11. Test macro-F1 0.800, validation 0.829. |
| `stage2_config.yaml` | Full training configuration of the Stage 2 run |
| `stage2_eval_test.json`, `stage2_eval_val.json`, `stage2_result.json` | Its evaluation results (per class, F1 after k packets, halting) |
| `normalization.json` | Class names, the 19 header features and the scaling statistics fitted on the training split. New traffic must be preprocessed with these. |

Each `.pt` file is a dict with `model` (state dict), `config` (training config), `num_classes` (14), `epoch` and `val`.

## Loading

Needs the `spiky` package from the repository (code at commit 98a2567 or later; checked loading with 89e170b) and PyTorch.

```python
from spiky.utils.checkpoint import load_checkpoint
model, name, ck = load_checkpoint("spiking_mamba_stage2.pt", device="cpu")   # in eval mode
# model(batch) gives per-packet class logits and halting probabilities; model.step(packet, state) runs one packet.
```

Input per packet: 19 normalised header features (TTL and TCP window relative to the flow's first packet in the
same direction, `data.shortcut_features: relative`) and 64 masked bytes; at most 64 packets per flow. The
preprocessing is `scripts/data/build_dataset.py` in the repository.

## Classes

0 Normal, 1 DDoS_UDP, 2 DDoS_ICMP, 3 DDoS_TCP, 4 DDoS_HTTP, 5 Port_Scanning, 6 OS_Fingerprinting, 7 Vulnerability_scanner, 8 SQL_injection, 9 XSS, 10 Uploading, 11 Password, 12 Backdoor, 13 Ransomware

## Results (test, seed 0)

- Macro-F1 0.805 (teacher 0.874); spiking layers active on 23% of steps.
- Early detection with the alert threshold chosen on validation (tau = 0.95): on flows of 5+ packets the first
  alert names the correct attack on 93.3% of flows, after 3.3 packets on average; 0 false alarms in 50,000
  benign flows. Details: `docs/Spiky_Project_Report_Edge-IIoTset.docx`, Section 6.6.
