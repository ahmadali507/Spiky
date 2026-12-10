#!/usr/bin/env bash
# Linux / Raspberry Pi / CI setup. Run from the repo root:  bash scripts/setup_env.sh [cpu|cu128]
set -euo pipefail
FLAVOUR="${1:-cu128}"
PY="${PYTHON:-python3.12}"
[ -d .venv ] || "$PY" -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch --index-url "https://download.pytorch.org/whl/${FLAVOUR}"
python -m pip install -e ".[all]"
python -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
