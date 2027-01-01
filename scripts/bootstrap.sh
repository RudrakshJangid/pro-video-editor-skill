#!/usr/bin/env bash
# Restore the full video-editing toolchain for this repo.
#
# A fresh sandbox has NO ffmpeg, NO ffprobe, NO Chromium, and no OpenMontage
# install. Debian mirrors and remotion.media / media.githubusercontent.com are
# unreachable from here, so everything is pulled from npm + PyPI instead.
#
#   ./scripts/bootstrap.sh              # tools + OpenMontage (≈3 min) + ContentSkills clone
#   ./scripts/bootstrap.sh --check      # verify only, install nothing
#   ./scripts/bootstrap.sh --with-whisper   # also install faster-whisper (captions)
#   ./scripts/bootstrap.sh --with-contentskills  # also run ContentSkills' full npm setup (≈1–2.5 GB)
#   ./scripts/bootstrap.sh --with-videoagent     # also clone VideoAgent (HKUDS) + its python venv
#
# Idempotent: safe to re-run, skips whatever already exists.
set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="$HOME/.local/bin"
OPT_DIR="$HOME/.local/opt"
LIB_DIR="$OPT_DIR/chromium-libs"
CHECK_ONLY=0
WITH_WHISPER=0
WITH_CONTENTSKILLS=0
WITH_VIDEOAGENT=0

for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    --with-whisper) WITH_WHISPER=1 ;;
    --with-contentskills) WITH_CONTENTSKILLS=1 ;;
    --with-videoagent) WITH_VIDEOAGENT=1 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
  esac
done

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }
step() { printf '\n==> %s\n' "$1"; }

mkdir -p "$BIN_DIR" "$OPT_DIR"

# ---------------------------------------------------------------- ffmpeg + ffprobe
step "FFmpeg / FFprobe"
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
  ok "already on PATH: $(ffmpeg -version 2>/dev/null | head -n1 | cut -d' ' -f1-3)"
else
  if [ "$CHECK_ONLY" -eq 0 ]; then
    python3 -m pip install --user --break-system-packages -q imageio-ffmpeg static-ffmpeg >/dev/null 2>&1 || \
      python3 -m pip install --user --break-system-packages -q imageio-ffmpeg
    FFMPEG_BIN="$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())' 2>/dev/null)"
    [ -n "${FFMPEG_BIN:-}" ] && ln -sf "$FFMPEG_BIN" "$BIN_DIR/ffmpeg"

    npm install -g --silent ffprobe-static >/dev/null 2>&1
    FFPROBE_BIN="$(npm root -g)/ffprobe-static/bin/linux/x64/ffprobe"
    [ -x "$FFPROBE_BIN" ] && ln -sf "$FFPROBE_BIN" "$BIN_DIR/ffprobe"
  fi
  export PATH="$BIN_DIR:$PATH"
  if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
    ok "ffmpeg $(ffmpeg -version | head -n1 | cut -d' ' -f3) + ffprobe installed to $BIN_DIR"
  else
    warn "ffmpeg/ffprobe still missing — install manually"
  fi
fi
export PATH="$BIN_DIR:$PATH"

# ---------------------------------------------------------------- ffmpeg / ffprobe
# System ffmpeg first; if it is missing (a sandbox without apt access), fall back to the
# no-root installer. Everything in workflows/ depends on these two binaries.
step "ffmpeg / ffprobe"
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
  ok "ffmpeg $(ffmpeg -version 2>/dev/null | head -n1 | awk '{print $3}')"
elif [ "$CHECK_ONLY" -eq 1 ]; then
  warn "ffmpeg/ffprobe missing — run ./scripts/install-media-tools.sh"
else
  if "$REPO_DIR/scripts/install-media-tools.sh" >/dev/null 2>&1; then
    export PATH="$HOME/.local/bin:$PATH"
    ok "ffmpeg/ffprobe installed to ~/.local/bin (add that to PATH)"
  else
    warn "could not install ffmpeg — every render will fail until this is fixed"
  fi
fi

# ---------------------------------------------------------------- raea (Render Anything)
# Optional engine for motion graphics, 3D scenes and word-cut footage. The binary comes from the
# GitHub release (~75 MB); the agent skill is vendored in this repo, so `skills/raea` works even
# when the download cannot run.
step "raea — Render Anything (optional engine)"
if command -v raea >/dev/null 2>&1; then
  ok "raea $(raea --version 2>/dev/null | head -n1)"
elif [ "$CHECK_ONLY" -eq 1 ]; then
  [ -f "$REPO_DIR/skills/raea/SKILL.md" ] && ok "skill vendored; binary not installed (./scripts/install-raea.sh)"
else
  if "$REPO_DIR/scripts/install-raea.sh" >/dev/null 2>&1; then
    export PATH="$HOME/.local/bin:$PATH"
    ok "raea installed to ~/.local/bin"
  else
    warn "raea binary not installed (release host may be blocked); skills/raea still documents every command"
  fi
fi

# ---------------------------------------------------------------- skills CLI
step "Skills CLI (vercel-labs/skills)"
if command -v skills >/dev/null 2>&1; then
  ok "skills $(skills --version 2>/dev/null | tail -n1)"
elif [ "$CHECK_ONLY" -eq 0 ]; then
  npm install -g --silent skills >/dev/null 2>&1 && ok "skills CLI installed" || warn "skills CLI install failed"
else
  warn "skills CLI missing"
fi

# ---------------------------------------------------------------- Chromium
# Remotion + HyperFrames both need Chrome; their auto-download hosts are blocked,
# so extract Chromium from the @sparticuz/chromium npm tarball and add the NSS
# shared libraries it needs.
step "Chromium (for Remotion / HyperFrames renders)"
if [ -x "$OPT_DIR/chromium" ] && [ -x "$BIN_DIR/chromium" ]; then
  ok "already installed: $("$BIN_DIR/chromium" --version 2>/dev/null)"
elif [ "$CHECK_ONLY" -eq 0 ]; then
  TMP_CHROME="$(mktemp -d)"
  ( cd "$TMP_CHROME" && npm init -y >/dev/null 2>&1 && \
    npm install --silent @sparticuz/chromium >/dev/null 2>&1 ) || warn "npm install @sparticuz/chromium failed"
  if [ -d "$TMP_CHROME/node_modules/@sparticuz/chromium" ]; then
    ( cd "$TMP_CHROME" && node - <<'NODE'
const fs = require('fs'); const zlib = require('zlib');
const chromium = require('@sparticuz/chromium');
(async () => {
  const opt = process.env.HOME + '/.local/opt';
  fs.mkdirSync(opt + '/chromium-libs', { recursive: true });
  const tar = zlib.brotliDecompressSync(
    fs.readFileSync('node_modules/@sparticuz/chromium/bin/al2023.tar.br'));
  fs.writeFileSync('/tmp/al2023.tar', tar);
  const exe = await (chromium.default ?? chromium).executablePath('/tmp');
  fs.copyFileSync(exe, opt + '/chromium');
  fs.chmodSync(opt + '/chromium', 0o755);
})();
NODE
    ) && mkdir -p "$LIB_DIR" && tar -xf /tmp/al2023.tar -C "$LIB_DIR" 2>/dev/null
    rm -f /tmp/al2023.tar /tmp/chromium
    cat > "$BIN_DIR/chromium" <<EOF
#!/bin/sh
export LD_LIBRARY_PATH=$LIB_DIR/lib:\${LD_LIBRARY_PATH}
exec $OPT_DIR/chromium "\$@"
EOF
    chmod +x "$BIN_DIR/chromium"
    [ -x "$OPT_DIR/chromium" ] && ok "chromium $("$BIN_DIR/chromium" --version 2>/dev/null)" || warn "chromium extraction failed"
  fi
  rm -rf "$TMP_CHROME"
else
  warn "chromium missing"
fi

export REMOTION_BROWSER_EXECUTABLE="$BIN_DIR/chromium"
export HYPERFRAMES_BROWSER_PATH="$BIN_DIR/chromium"

# ---------------------------------------------------------------- OpenMontage
step "OpenMontage (166 tools: scene detect, reframe, grade, captions, compose)"
if [ -x "$REPO_DIR/OpenMontage/.venv/bin/python" ] && [ -d "$REPO_DIR/OpenMontage/remotion-composer/node_modules" ]; then
  ok "already set up"
elif [ "$CHECK_ONLY" -eq 0 ]; then
  if [ ! -d "$REPO_DIR/OpenMontage/.git" ]; then
    git clone --depth 1 https://github.com/OpenMontageInc/OpenMontage.git "$REPO_DIR/OpenMontage" 2>&1 | tail -n1
  fi
  ( cd "$REPO_DIR/OpenMontage" && make setup ) 2>&1 | tail -n5
  ok "OpenMontage ready"
else
  warn "OpenMontage not set up — run this script without --check"
fi

# ---------------------------------------------------------------- ContentSkills (Blotato runtime)
# The 19 ContentSkills skills in skills/ are playbooks for this app/service
# (MCP tools contentskills_*). Like OpenMontage it is cloned, not committed.
step "ContentSkills runtime (Blotato app; clone, plus full setup with --with-contentskills)"
if [ -d "$REPO_DIR/contentskills/skills" ]; then
  ok "already cloned"
elif [ "$CHECK_ONLY" -eq 0 ]; then
  git clone --depth 1 https://github.com/blotato/contentskills.git "$REPO_DIR/contentskills" 2>&1 | tail -n1
  [ -d "$REPO_DIR/contentskills/skills" ] && ok "contentskills cloned" || warn "contentskills clone failed"
else
  warn "contentskills not cloned — run this script without --check"
fi
if [ "$WITH_CONTENTSKILLS" -eq 1 ] && [ -d "$REPO_DIR/contentskills/skills" ] && [ "$CHECK_ONLY" -eq 0 ]; then
  command -v uv >/dev/null 2>&1 || python3 -m pip install --user --break-system-packages -q uv >/dev/null 2>&1
  export PATH="$BIN_DIR:$PATH"
  ( cd "$REPO_DIR/contentskills" && npm run setup ) 2>&1 | tail -n5
  if [ "${PIPESTATUS[0]}" -eq 0 ]; then
    ok "ContentSkills set up — run 'cd contentskills && npm start', then open http://localhost:3000"
  else
    warn "ContentSkills setup failed — run 'cd contentskills && npm run setup' after installing Node 22+, ffmpeg and uv"
  fi
elif [ "$WITH_CONTENTSKILLS" -eq 1 ]; then
  warn "clone ContentSkills first (run without --check), then re-run with --with-contentskills"
fi

# ---------------------------------------------------------------- VideoAgent (HKUDS)
# Understanding/measurement side: shot boundaries with no API key, timestamped transcripts and
# semantic clip search when a key is present. Cloned + venv-ed, never committed (300 MB).
# `scenes` needs an ffmpeg with the scdet filter, which the npm build above lacks — see
# skills/videoagent/README.md for the imageio-ffmpeg PATH fix.
step "VideoAgent (HKUDS — shot detection, transcripts, semantic search)"
if [ -x "$REPO_DIR/VideoAgent/.venv/bin/videoagent" ]; then
  ok "already installed ($("$REPO_DIR/VideoAgent/.venv/bin/videoagent" --version 2>/dev/null | tail -n1))"
elif [ "$CHECK_ONLY" -eq 1 ]; then
  warn "not installed — run ./scripts/bootstrap.sh --with-videoagent"
elif [ "$WITH_VIDEOAGENT" -eq 0 ]; then
  warn "skipped (pass --with-videoagent to clone it)"
else
  if [ ! -d "$REPO_DIR/VideoAgent/.git" ]; then
    git clone --depth 1 https://github.com/HKUDS/VideoAgent.git "$REPO_DIR/VideoAgent" 2>&1 | tail -n1
  fi
  if [ -d "$REPO_DIR/VideoAgent" ]; then
    ( cd "$REPO_DIR/VideoAgent" && python3 -m venv .venv >/dev/null 2>&1 && \
      ./.venv/bin/pip install -q -e . ) 2>&1 | tail -n3
    [ -x "$REPO_DIR/VideoAgent/.venv/bin/videoagent" ] \
      && ok "VideoAgent ready at $REPO_DIR/VideoAgent/.venv/bin/videoagent" \
      || warn "VideoAgent clone/pip install failed — the skill still documents every command"
  fi
fi

# ---------------------------------------------------------------- faster-whisper
step "faster-whisper (optional — transcript + auto captions)"
PY="$REPO_DIR/OpenMontage/.venv/bin/python"
if [ -x "$PY" ] && "$PY" -c "import faster_whisper" >/dev/null 2>&1; then
  ok "already installed"
elif [ "$WITH_WHISPER" -eq 1 ] && [ -x "$PY" ] && [ "$CHECK_ONLY" -eq 0 ]; then
  "$PY" -m pip install -q faster-whisper 2>&1 | tail -n2 && ok "faster-whisper installed" || warn "faster-whisper install failed"
elif [ "$WITH_WHISPER" -eq 1 ]; then
  warn "install OpenMontage first, then re-run with --with-whisper"
else
  warn "skipped (pass --with-whisper to enable auto captions)"
fi

# ---------------------------------------------------------------- summary
step "Summary"
printf '  ffmpeg      %s\n' "$(command -v ffmpeg || echo missing)"
printf '  ffprobe     %s\n' "$(command -v ffprobe || echo missing)"
printf '  chromium    %s\n' "$("$BIN_DIR/chromium" --version 2>/dev/null || echo missing)"
printf '  skills CLI  %s\n' "$(command -v skills || echo missing)"
printf '  contentskills %s\n' "$([ -d "$REPO_DIR/contentskills/skills" ] && echo "$REPO_DIR/contentskills" || echo 'not cloned (see --with-contentskills)')"
printf '  videoagent  %s\n' "$([ -x "$REPO_DIR/VideoAgent/.venv/bin/videoagent" ] && echo "$REPO_DIR/VideoAgent" || echo 'not installed (see --with-videoagent)')"
printf '  skills dir  %s skill(s) in %s/skills\n' "$(ls -d "$REPO_DIR"/skills/*/ 2>/dev/null | wc -l)" "$REPO_DIR"
printf '\nExport before rendering:\n  export REMOTION_BROWSER_EXECUTABLE=%s/chromium\n  export HYPERFRAMES_BROWSER_PATH=%s/chromium\n' "$BIN_DIR" "$BIN_DIR"
