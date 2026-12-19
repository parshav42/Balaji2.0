#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
source .venv/bin/activate
if ! python -c "import balaji.cli" 2>/dev/null; then python -m pip install -e .; fi
balaji web
