#!/usr/bin/env bash
# Bootstrap the final video-editing workspace.
#
#   ./bootstrap.sh                 # ffmpeg/ffprobe + OpenMontage (clone + make setup)
#   ./bootstrap.sh --tools-only    # only ffmpeg/ffprobe (fast; no OpenMontage clone)
#   ./bootstrap.sh --check         # report what is present, install nothing
#   ./bootstrap.sh --with-whisper  # also install faster-whisper for auto captions
#
# ffmpeg/ffprobe come from npm tarballs (binaries ship inside the packages), so no root
# and no distro mirrors are needed. OpenMontage is cloned (not committed) into ./OpenMontage.

set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
CHECK=0
TOOLS_ONLY=0
WITH_WHISPER=0
case "${1:-}" in
  --check) CHECK=1 ;;
  --tools-only) TOOLS_ONLY=1 ;;
  --with-whisper) WITH_WHISPER=1 ;;
  -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
  *) echo "usage: $0 [--check|--tools-only|--with-whisper]" >&2; exit 2 ;;
esac

ok()   { printf '  [ok]   %s\n' "$*"; }
warn() { printf '  [warn] %s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }

step "ffmpeg / ffprobe"
if have ffmpeg && have ffprobe; then
  ok "on PATH: $(ffmpeg -version | head -n1)"
elif [ -x "$BIN/ffmpeg" ] && [ -x "$BIN/ffprobe" ]; then
  export PATH="$BIN:$PATH"
  ok "from $BIN: $(ffmpeg -version | head -n1)"
elif [ "$CHECK" -eq 1 ]; then
  warn "missing — run ./bootstrap.sh"
else
  STAGE="$(mktemp -d)"
  trap 'rm -rf "$STAGE"' EXIT
  ( cd "$STAGE" && npm init -y >/dev/null 2>&1 &&
    npm install --no-fund --no-audit --silent \
      @ffmpeg-installer/ffmpeg @ffprobe-installer/ffprobe )
  mkdir -p "$HOME/.local/media-tools" "$BIN"
  for tool in ffmpeg ffprobe; do
    src="$(find "$STAGE/node_modules/@${tool}-installer" -maxdepth 3 -type f -name "$tool" | head -n1)"
    [ -n "$src" ] || { warn "$tool binary not found in npm package"; exit 1; }
    cp "$src" "$HOME/.local/media-tools/$tool"
    chmod +x "$HOME/.local/media-tools/$tool"
    ln -sf "$HOME/.local/media-tools/$tool" "$BIN/$tool"
  done
  export PATH="$BIN:$PATH"
  ok "installed: $(ffmpeg -version | head -n1)"
fi

if [ "$TOOLS_ONLY" -eq 0 ]; then
  step "OpenMontage runtime (166+ tools, reference-driven plans, raw-footage pipelines)"
  if [ -d "$ROOT/OpenMontage/.git" ]; then
    ok "already cloned at $ROOT/OpenMontage"
  elif [ "$CHECK" -eq 1 ]; then
    warn "not cloned — run ./bootstrap.sh"
  else
    git clone --depth 1 https://github.com/OpenMontageInc/OpenMontage.git "$ROOT/OpenMontage" | tail -n1
    ok "cloned"
  fi
  if [ -x "$ROOT/OpenMontage/.venv/bin/python" ]; then
    ok "setup already done"
  elif [ "$CHECK" -eq 1 ]; then
    warn "setup not done — run ./bootstrap.sh"
  else
    ( cd "$ROOT/OpenMontage" && make setup ) 2>&1 | tail -n8
    ok "make setup finished"
  fi
  if [ "$WITH_WHISPER" -eq 1 ] && [ "$CHECK" -eq 0 ]; then
    PY="$ROOT/OpenMontage/.venv/bin/python"
    if [ -x "$PY" ]; then
      "$PY" -m pip install -q faster-whisper && ok "faster-whisper installed" || warn "faster-whisper failed"
    else
      warn "OpenMontage venv missing — cannot install whisper"
    fi
  fi
fi

step "status"
printf '  ffmpeg   %s\n' "$(command -v ffmpeg || echo missing)"
printf '  ffprobe  %s\n' "$(command -v ffprobe || echo missing)"
printf '  node     %s\n' "$(command -v node || echo missing)"
printf '  OpenMontage %s\n' "$([ -d "$ROOT/OpenMontage/.git" ] && echo cloned || echo missing)"
printf '\n  export PATH="$HOME/.local/bin:$PATH"\n'
printf '  verify:   bash tests/self-test.sh\n'
