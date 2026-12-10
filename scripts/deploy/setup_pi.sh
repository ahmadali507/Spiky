#!/usr/bin/env bash
# Raspberry Pi 4/5 (64-bit OS): minimal environment for scripts/deploy/bench_pi.py. No torch needed.
set -euo pipefail
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip
python3 -m venv .venv-pi && source .venv-pi/bin/activate
pip install --upgrade pip
pip install numpy onnxruntime psutil
echo "pin one core:  taskset -c 2 python scripts/deploy/bench_pi.py runs/<name>/step.onnx --threads 1"
