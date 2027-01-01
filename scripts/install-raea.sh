#!/usr/bin/env bash
# Install raea ("Render Anything") — the TSX/Three.js video engine — into ~/.local, no root.
#
#   ./scripts/install-raea.sh              # latest release
#   ./scripts/install-raea.sh --version v0.3.1
#   ./scripts/install-raea.sh --check      # report only, install nothing
#
# It downloads the official release tarball from github.com/shinyobjectz/raea, verifies the
# published SHA-256, unpacks it to ~/.local/raea/<tag> and symlinks ~/.local/bin/raea.
#
# The engine itself is NOT vendored in this repo (75 MB binary, FSL-1.1-ALv2 licence). The agent
# skill that teaches an agent to use it IS vendored: skills/raea/ (see its README).
#
# Known blocker, stated instead of hidden: the release assets are served from
# release-assets.githubusercontent.com. A sandbox whose allow-list only covers github.com /
# api.github.com / codeload / npm / pypi cannot fetch them — the download fails with EOF and there is
# no npm package to fall back on (`registry.npmjs.org/raea` → 404). Then run this on the machine that
# will render, or download the tarball by hand and pass --from <file>.
set -uo pipefail

REPO="shinyobjectz/raea"
PREFIX="${RAEA_PREFIX:-$HOME/.local}"
DEST="$PREFIX/raea"
BIN_DIR="$PREFIX/bin"
TAG=""
CHECK=0
FROM=""

say()  { printf '  %s\n' "$*"; }
ok()   { printf '\033[32mok\033[0m   %s\n' "$*"; }
warn() { printf '\033[33mwarn\033[0m %s\n' "$*"; }
die()  { printf '\033[31mfail\033[0m %s\n' "$*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK=1; shift ;;
    --version) TAG="${2:-}"; shift 2 ;;
    --version=*) TAG="${1#*=}"; shift ;;
    --from) FROM="${2:-}"; shift 2 ;;
    --from=*) FROM="${1#*=}"; shift ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

asset_for() { # → asset name for this machine, or empty
  local os arch
  os="$(uname -s)"; arch="$(uname -m)"
  case "$os" in
    Linux)
      case "$arch" in x86_64|amd64) echo "linux-x86_64" ;; *) echo "" ;; esac ;;
    Darwin)
      case "$arch" in arm64|aarch64) echo "macos-arm64" ;; *) echo "" ;; esac ;;
    *) echo "" ;;
  esac
}

PLATFORM="$(asset_for)"

if [ "$CHECK" -eq 1 ]; then
  printf '\033[1mraea — Render Anything\033[0m\n'
  if command -v raea >/dev/null 2>&1; then
    ok "raea on PATH: $(command -v raea)"
    raea --version 2>/dev/null | head -1 | sed 's/^/     /'
  else
    warn "raea is not installed (no ~/.local/bin/raea)"
  fi
  [ -d "$DEST" ] && ok "install dir: $DEST" || say "install dir: $DEST (empty)"
  if [ -n "$PLATFORM" ]; then ok "this machine's release asset: raea-<version>-${PLATFORM}.tar.gz"
  else warn "no prebuilt release for $(uname -s)/$(uname -m) — Linux x86_64 and macOS arm64 only"; fi
  command -v ffmpeg >/dev/null 2>&1 && ok "ffmpeg present (raea renders through it)" \
    || warn "ffmpeg missing — run ./scripts/install-media-tools.sh first"
  [ -d "$(dirname "$0")/../skills/raea" ] && ok "agent skill vendored at skills/raea (read it before using raea)"
  exit 0
fi

printf '\033[1mraea — Render Anything\033[0m\n'
[ -n "$PLATFORM" ] || die "no prebuilt release for $(uname -s)/$(uname -m); upstream ships Linux x86_64 + macOS arm64 + Windows x86_64"
command -v ffmpeg >/dev/null 2>&1 || warn "ffmpeg not on PATH — raea renders through it, install it first (./scripts/install-media-tools.sh)"

if [ -z "$TAG" ]; then
  say "resolving the latest release…"
  TAG="$(curl -fsSL --max-time 30 "https://api.github.com/repos/$REPO/releases/latest" 2>/dev/null \
        | grep -o '"tag_name"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')"
  [ -n "$TAG" ] || die "could not read the latest release from api.github.com (blocked or rate-limited); pass --version vX.Y.Z"
fi
ok "target release: $TAG"

ASSET="raea-${TAG#v}-${PLATFORM}.tar.gz"
URL="https://github.com/$REPO/releases/download/$TAG/$ASSET"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT

if [ -n "$FROM" ]; then
  [ -f "$FROM" ] || die "--from $FROM does not exist"
  cp "$FROM" "$WORK/$ASSET"; ok "using the local tarball: $FROM"
else
  say "downloading $ASSET (~75 MB)…"
  if ! curl -fL --retry 3 --retry-delay 2 --max-time 600 -o "$WORK/$ASSET" "$URL" 2>"$WORK/curl.err"; then
    printf '\n'
    die "download failed.
  Most likely cause on a locked-down sandbox: the asset is served from
  release-assets.githubusercontent.com, which the network allow-list may not cover.
  Do one of these:
    1. run this script on the machine that will render (normal internet), or
    2. download $ASSET from https://github.com/$REPO/releases/tag/$TAG by hand
       and re-run: ./scripts/install-raea.sh --version $TAG --from <file>
  There is no npm fallback: registry.npmjs.org/raea returns 404.
  The agent skill still works from this repo: skills/raea/SKILL.md documents every command."
  fi
fi

if curl -fsSL --max-time 60 -o "$WORK/$ASSET.sha256" "$URL.sha256" 2>/dev/null && [ -s "$WORK/$ASSET.sha256" ]; then
  EXPECT="$(awk '{print $1}' "$WORK/$ASSET.sha256" | head -1)"
  GOT="$(sha256sum "$WORK/$ASSET" 2>/dev/null | awk '{print $1}')"
  [ -n "$EXPECT" ] && [ "$EXPECT" = "$GOT" ] && ok "sha256 verified" \
    || die "sha256 mismatch (expected ${EXPECT:-?}, got ${GOT:-?}) — refusing to install"
else
  warn "no .sha256 published for this asset — skipping the checksum check"
fi

mkdir -p "$DEST/$TAG" "$BIN_DIR"
if tar -xzf "$WORK/$ASSET" -C "$DEST/$TAG" 2>"$WORK/tar.err"; then
  ok "unpacked to $DEST/$TAG"
else
  head -3 "$WORK/tar.err" | sed 's/^/     /'; die "could not unpack $ASSET"
fi

RAEA_BIN="$(find "$DEST/$TAG" -maxdepth 2 -type f -name raea -perm -u+x | head -1)"
[ -n "$RAEA_BIN" ] || die "no 'raea' executable inside the tarball (contents: $(ls "$DEST/$TAG" | head -5 | tr '\n' ' '))"
chmod +x "$RAEA_BIN"
ln -sf "$RAEA_BIN" "$BIN_DIR/raea"
ok "linked $BIN_DIR/raea → $RAEA_BIN"
ln -sfn "$DEST/$TAG" "$DEST/current"

printf '\n\033[1msummary\033[0m\n'
say "raea        $BIN_DIR/raea  ($TAG)"
say "skill       $(cd "$(dirname "$0")/.." && pwd)/skills/raea/SKILL.md"
printf '\n  add to your shell:  export PATH="%s:$PATH"\n' "$BIN_DIR"
printf '  then:               raea help\n'
command -v ffmpeg >/dev/null 2>&1 || warn "ffmpeg still missing — raea needs it"
