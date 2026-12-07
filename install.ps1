#Requires -Version 5.1
# Install dependencies for the 3d-gen skill on Windows.
# Creates .\.venv and installs scripts\requirements.txt.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$req = "scripts\requirements.txt"
Write-Host "==> 3d-gen installer"
Write-Host "    directory: $PSScriptRoot"

if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host "==> using uv (recommended)"
    uv venv .venv --python 3.12
    uv pip install --python ".venv\Scripts\python.exe" -r $req
} else {
    Write-Host "==> uv not found, falling back to python venv + pip"
    $py = $null
    foreach ($c in @("py", "python")) {
        if (Get-Command $c -ErrorAction SilentlyContinue) { $py = $c; break }
    }
    if (-not $py) {
        throw "Python not found. Install Python 3.12 from https://www.python.org/downloads/ (check 'Add python.exe to PATH')."
    }
    if ($py -eq "py") {
        py -3.12 -m venv .venv
    } else {
        python -m venv .venv
    }
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r $req
}

Write-Host ""
Write-Host "==> done."
Write-Host "    try: .\scripts\run.ps1 --help"
