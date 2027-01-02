#!/usr/bin/env bash
# security-scan.sh — wrapper for ecc/scripts/security_scan.py (redacted secret scan).
#
# Adapted for pro-video-editor-skill from affaan-m/ECC security-review / security-scan
# (MIT). Reports file:line only, NEVER prints matched text. Optionally runs AgentShield.
#
# Usage:
#   bash ecc/scripts/security-scan.sh [--quiet] [--json] [--agentshield]

set -uo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY_ARGS=(); AGENTSHIELD=0
for arg in "$@"; do
  case "$arg" in
    --quiet|--json) PY_ARGS+=("$arg") ;;
    --agentshield) AGENTSHIELD=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

python3 "$REPO_ROOT/ecc/scripts/security_scan.py" "${PY_ARGS[@]}"
RC=$?

if [ "$AGENTSHIELD" -eq 1 ]; then
  if command -v npx >/dev/null 2>&1; then
    echo "[security-scan] running AgentShield (optional, may download a package)..."
    npx --yes ecc-agentshield scan || RC=1
  else
    echo "[security-scan] AgentShield requested but npx is not available (skipped)"
  fi
fi
exit "$RC"
