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

PORT_NUM="${PORT:-7860}"
LAN=""
if command -v ipconfig >/dev/null 2>&1; then
  LAN="$(ipconfig getifaddr en0 2>/dev/null || true)"
elif command -v hostname >/dev/null 2>&1; then
  LAN="$(hostname -I 2>/dev/null | awk '{print $1}')"
fi
echo ""
echo "  Reel Studio chal raha hai:"
echo "    → http://localhost:${PORT_NUM}"
if [ -n "${LAN:-}" ]; then echo "    → http://${LAN}:${PORT_NUM}   (same wifi se phone/laptop)"; fi
echo ""
echo "  Browser tip: F = focus mode (video pura window) · ⤢ = fullscreen · T = timeline hide/show · Z = zoom"
echo "  Media: raw clips pipeline/media/ me rakho, ya project kholne par path poochha jayega."
echo ""
if [ "${OPEN:-0}" = "1" ]; then
  (command -v open >/dev/null && open "http://localhost:${PORT_NUM}") || \
  (command -v xdg-open >/dev/null && xdg-open "http://localhost:${PORT_NUM}") || true
fi
exec $PY "$HERE/server.py" --port "${PORT:-7860}"
