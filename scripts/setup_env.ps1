# Windows setup. Run from the repo root:  powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
# Creates .venv (Python 3.12), installs PyTorch with CUDA 12.8 wheels, then the package in editable mode.
$ErrorActionPreference = "Stop"
if (-not (Test-Path ".venv")) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -e ".[all]"
.\.venv\Scripts\python.exe -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
