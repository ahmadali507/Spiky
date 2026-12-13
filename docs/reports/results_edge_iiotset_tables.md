## Test split, edge_iiotset, seed 0

Best-validation checkpoint; test read once. Macro-F1 over the classes present (ADR 0008); weighted = natural class proportions; halting at tau = 0.9.

| stage | model | params | val macro-F1 | test macro-F1 | weighted | F1@1 | F1@4 | F1@8 | halting F1 | packets read | spike rate | Stage 1 gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| stage1 | transformer | 142479 | 0.893 | 0.890 | 0.885 | 0.549 | 0.837 | 0.890 | 0.869 | 1.7 | — | — |
| stage1 | mamba_fixed_k | 169295 | 0.889 | 0.880 | 0.862 | 0.556 | 0.855 | 0.880 | 0.883 | 1.6 | — | — |
| stage1 | mamba_teacher | 169295 | 0.886 | 0.874 | 0.871 | 0.549 | 0.843 | 0.874 | 0.868 | 1.7 | — | — |
| stage1 | cnn_lstm | 163471 | 0.893 | 0.860 | 0.854 | 0.544 | 0.825 | 0.860 | 0.859 | 1.6 | — | — |
| stage1 | xgboost_prefix | — | 0.905 | 0.853 | 0.840 | 0.544 | 0.845 | 0.853 | 0.860 | 2.3 | — | — |
| stage2 | spiking_ssm_nonselective | 168745 | 0.819 | 0.810 | 0.810 | 0.557 | 0.795 | 0.810 | 0.817 | 1.7 | 0.228 | pass |
| stage2 | spiking_mamba | 172841 | 0.829 | 0.805 | 0.796 | 0.557 | 0.791 | 0.805 | 0.798 | 1.6 | 0.230 | pass |
| stage1 | spiking_mamba | 172841 | 0.829 | 0.800 | 0.790 | 0.547 | 0.787 | 0.800 | 0.821 | 1.7 | 0.179 | pass |
| stage1 | spiking_ssm_nonselective | 168745 | 0.822 | 0.800 | 0.787 | 0.557 | 0.787 | 0.800 | 0.805 | 1.8 | 0.181 | pass |
| stage1 | snn | 124375 | 0.823 | 0.798 | 0.789 | 0.543 | 0.784 | 0.798 | 0.799 | 1.7 | 0.080 | pass |

Per-class test F1:

| stage | model | Normal | DDoS_UDP | DDoS_ICMP | DDoS_TCP | DDoS_HTTP | Port_Scanning | OS_Fingerprinting | Vulnerability_scanner | SQL_injection | XSS | Uploading | Password | Backdoor | Ransomware |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stage1 | transformer | 1.00 | 1.00 | 1.00 | 1.00 | 0.96 | 1.00 | 1.00 | 0.96 | 0.97 | 0.94 | 0.91 | 1.00 | 0.00 | 0.72 |
| stage1 | mamba_fixed_k | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 0.84 | 0.97 | 0.97 | 0.85 | 0.92 | 0.99 | 0.00 | 0.79 |
| stage1 | mamba_teacher | 1.00 | 1.00 | 1.00 | 1.00 | 0.85 | 1.00 | 1.00 | 0.93 | 0.97 | 0.91 | 0.92 | 0.98 | 0.01 | 0.66 |
| stage1 | cnn_lstm | 1.00 | 1.00 | 1.00 | 1.00 | 0.74 | 1.00 | 1.00 | 0.58 | 0.95 | 0.95 | 0.75 | 1.00 | 0.35 | 0.73 |
| stage1 | xgboost_prefix | 1.00 | 0.90 | 1.00 | 1.00 | 0.74 | 1.00 | 1.00 | 0.56 | 0.96 | 0.98 | 0.91 | 1.00 | 0.39 | 0.50 |
| stage2 | spiking_ssm_nonselective | 1.00 | 1.00 | 1.00 | 1.00 | 0.82 | 1.00 | 1.00 | 0.96 | 0.75 | 0.96 | 0.87 | 0.97 | 0.00 | 0.00 |
| stage2 | spiking_mamba | 1.00 | 1.00 | 1.00 | 1.00 | 0.78 | 1.00 | 1.00 | 0.87 | 0.71 | 0.92 | 0.89 | 0.99 | 0.00 | 0.09 |
| stage1 | spiking_mamba | 1.00 | 1.00 | 1.00 | 1.00 | 0.77 | 0.98 | 1.00 | 0.87 | 0.71 | 0.95 | 0.89 | 0.99 | 0.00 | 0.04 |
| stage1 | spiking_ssm_nonselective | 1.00 | 1.00 | 1.00 | 1.00 | 0.78 | 0.97 | 0.96 | 0.95 | 0.60 | 0.94 | 0.66 | 0.98 | 0.35 | 0.00 |
| stage1 | snn | 1.00 | 1.00 | 1.00 | 1.00 | 0.81 | 1.00 | 0.93 | 0.66 | 0.85 | 0.94 | 0.89 | 0.99 | 0.00 | 0.09 |
