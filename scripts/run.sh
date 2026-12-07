#!/usr/bin/env bash
# Convenience wrapper: uses the skill's virtualenv automatically.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$DIR/../.venv/bin/python" "$DIR/generate3d.py" "$@"
