#!/usr/bin/env bash
# Install dependencies for the 3d-gen skill.
# Creates ./.venv and installs scripts/requirements.txt.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

PYVER="${PYTHON_VERSION:-3.12}"
REQ="scripts/requirements.txt"

echo "==> 3d-gen installer"
echo "    directory: $(pwd)"

if command -v uv >/dev/null 2>&1; then
    echo "==> using uv (recommended)"
    uv venv .venv --python "$PYVER" || uv venv .venv
    uv pip install --python .venv/bin/python -r "$REQ"
else
    echo "==> uv not found, falling back to python venv + pip"
    if ! command -v python3 >/dev/null 2>&1; then
        echo "ERROR: python3 not found. Install Python 3.10+ first." >&2
        exit 1
    fi
    python3 -m venv .venv
    .venv/bin/python -m pip install --upgrade pip
    .venv/bin/python -m pip install -r "$REQ"
fi

echo
echo "==> done."
echo "    try: ./scripts/run.sh --help"
