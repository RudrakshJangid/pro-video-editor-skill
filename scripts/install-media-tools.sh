#!/usr/bin/env bash
# install-media-tools.sh — get ffmpeg/ffprobe (+ optional python helpers) without root.
#
# Why this exists: the workflows in this repo need ffmpeg and ffprobe, and a fresh sandbox
# does not have them. `apt-get` needs root and network to a distro mirror; this script uses
# the npm registry instead, where the binaries ship *inside* the package tarball (no
# postinstall download, so it survives a restricted network).
#
#   ./scripts/install-media-tools.sh              # ffmpeg + ffprobe into ~/.local
#   ./scripts/install-media-tools.sh --with-python # + pillow/opencv: graphic effect layers with no
#                                                  #   browser, template tracking, free subject mattes
#   ./scripts/install-media-tools.sh --check      # report only, install nothing
#
# Result: ~/.local/media-tools/{ffmpeg,ffprobe} and symlinks in ~/.local/bin, which is the
# same place bootstrap.sh and the skills expect (export PATH="$HOME/.local/bin:$PATH").
# Idempotent: running it twice is harmless.

set -euo pipefail

WITH_PYTHON=0
CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --with-python) WITH_PYTHON=1 ;;
    --check) CHECK_ONLY=1 ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

PREFIX="${HOME}/.local"
TOOLS="${PREFIX}/media-tools"
BIN="${PREFIX}/bin"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

ok()   { printf '  \033[32mok\033[0m   %s\n' "$*"; }
warn() { printf '  \033[33mwarn\033[0m %s\n' "$*"; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }

have() { command -v "$1" >/dev/null 2>&1; }

step "ffmpeg / ffprobe"
if have ffmpeg && have ffprobe; then
  ok "already on PATH: $(ffmpeg -version 2>/dev/null | head -n1 | cut -c1-60)"
elif [ -x "${BIN}/ffmpeg" ] && [ -x "${BIN}/ffprobe" ]; then
  ok "already installed at ${BIN} (add to PATH: export PATH=\"\$HOME/.local/bin:\$PATH\")"
else
  if [ "$CHECK_ONLY" -eq 1 ]; then
    warn "missing — run without --check to install"
  else
    step "installing from the npm registry (binaries are inside the packages)"
    ( cd "$STAGE" && npm init -y >/dev/null 2>&1 &&
      npm install --no-fund --no-audit --silent \
        @ffmpeg-installer/ffmpeg @ffprobe-installer/ffprobe ) || {
      warn "npm install failed — check network to registry.npmjs.org"
      exit 1
    }
    mkdir -p "$TOOLS" "$BIN"
    for tool in ffmpeg ffprobe; do
      pkg="@${tool}-installer"
      src="$(find "$STAGE/node_modules/${pkg}" -maxdepth 3 -type f -name "$tool" | head -n1)"
      if [ -z "$src" ]; then warn "$tool binary not found in the package"; exit 1; fi
      cp "$src" "${TOOLS}/${tool}"
      chmod +x "${TOOLS}/${tool}"
      ln -sf "${TOOLS}/${tool}" "${BIN}/${tool}"
      ok "$tool → ${BIN}/${tool}"
    done
    export PATH="${BIN}:$PATH"
    ok "version: $("${BIN}/ffmpeg" -version 2>/dev/null | head -n1 | cut -c1-60)"
  fi
fi

if [ "$WITH_PYTHON" -eq 1 ] && [ "$CHECK_ONLY" -eq 0 ]; then
  step "python helpers (tracking + matte)"
  # A venv keeps this out of the system python (PEP 668 blocks a bare pip install).
  # pillow  → render the graphic effect layers without a browser (render_effects.py)
  # opencv  → template tracking (auto_track.py) and free mattes (make_matte.py)
  VENV="${TOOLS}/venv"
  python3 -m venv "$VENV" >/dev/null 2>&1 || warn "python3 -m venv failed"
  if [ -x "${VENV}/bin/pip" ]; then
    "${VENV}/bin/pip" install --quiet --upgrade pip >/dev/null 2>&1 || true
    if "${VENV}/bin/pip" install --quiet numpy pillow opencv-python-headless >/dev/null 2>&1; then
      ok "numpy + pillow + opencv installed in ${VENV}"
      printf '     use: %s/bin/python workflows/reference-match/scripts/auto_track.py ...\n' "$VENV"
    else
      warn "python helpers failed (network to pypi.org?) — graphic layers fall back to the browser, tracking to manual keyframes"
    fi
  fi
fi

step "summary"
printf '  ffmpeg   %s\n' "$(command -v ffmpeg || echo "missing — add $BIN to PATH")"
printf '  ffprobe  %s\n' "$(command -v ffprobe || echo "missing — add $BIN to PATH")"
printf '  chromium %s\n' "$(command -v chromium || command -v chromium-browser || echo "missing (only HyperFrames scenes need it)")"
printf '  node     %s\n' "$(command -v node || echo missing)"
printf '\n  add this to your shell:  export PATH="$HOME/.local/bin:$PATH"\n'
printf '  verify the workflows:    python3 workflows/reference-match/reference_match.py selftest\n'
