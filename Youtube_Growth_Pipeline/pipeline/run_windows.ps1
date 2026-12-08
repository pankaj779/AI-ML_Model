# Quick launcher for Windows path:
# C:\Users\user\Documents\Youtube_Growth_Pipeline\pipeline\run_windows.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
  python -m venv .venv
}

.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

if ($args.Count -eq 0) {
  python run_pipeline.py --project sky-blue-why
} else {
  python run_pipeline.py @args
}
