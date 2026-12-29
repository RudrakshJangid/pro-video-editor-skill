#!/usr/bin/env bash
# Reel Studio — one-command local dashboard
#   bash pipeline/serve.sh            # port 7860
#   PORT=8080 bash pipeline/serve.sh  # custom port
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"

command -v ffmpeg >/dev/null || { echo "ffmpeg chahiye — install karo (brew/apt)"; exit 1; }

$PY - <<'EOF' || { echo "deps install kar raha hoon…"; $PY -m pip install --quiet -r "$HERE/requirements.txt"; }
import fastapi, uvicorn, PIL, numpy
EOF

echo "→ http://localhost:${PORT:-7860}"
exec $PY "$HERE/server.py" --port "${PORT:-7860}"
