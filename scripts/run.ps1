# Convenience wrapper for Windows PowerShell.
$ErrorActionPreference = "Stop"
$py = Join-Path (Split-Path -Parent $PSScriptRoot) ".venv\Scripts\python.exe"
& $py (Join-Path $PSScriptRoot "generate3d.py") @args
