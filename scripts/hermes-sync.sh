#!/usr/bin/env bash
# Make this repo's skills usable from Hermes Agent (Nous Research) — including
# Hermes running on DeepSeek (or any other provider Hermes supports).
#
# Skills live in this repo as plain `skills/<name>/SKILL.md` folders with
# name+description frontmatter, which is exactly the layout Hermes scans in
# $HERMES_HOME/skills/. This script links (default) or copies them there.
#
#   ./scripts/hermes-sync.sh                 # symlink all loadable skills into ~/.hermes/skills
#   ./scripts/hermes-sync.sh --copy          # copy instead of symlink (Windows / no symlink support)
#   ./scripts/hermes-sync.sh --preset core   # curated ~25 video skills (friendlier for small-context models)
#   ./scripts/hermes-sync.sh --only a,b,c    # just these skill folders
#   ./scripts/hermes-sync.sh --prefix pv-    # namespaced links (pv-ffmpeg-cli)
#   ./scripts/hermes-sync.sh --all           # also install duplicate-name variants (default: skip)
#   ./scripts/hermes-sync.sh --check         # verify only, install nothing
#   ./scripts/hermes-sync.sh --dry-run       # show what would happen
#   ./scripts/hermes-sync.sh --prune         # drop entries that no longer resolve
#   ./scripts/hermes-sync.sh --uninstall     # remove everything this script installed
#
# Env: HERMES_HOME (default ~/.hermes). Idempotent: re-run after a git pull.
set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="$REPO_DIR/skills"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
DEST_DIR="$HERMES_HOME/skills"
MANIFEST=".pro-video-editor-skills"        # manifest of installed entries, inside DEST_DIR

MODE="link"          # link | copy
PRESET="full"        # full | core
ONLY=""
PREFIX=""
INCLUDE_DUP=0
CHECK_ONLY=0
DRY_RUN=0
PRUNE=0
UNINSTALL=0

# Duplicate frontmatter `name:` collisions: second copy would shadow the first.
# Both are deprecated variants kept in the repo for reference (see skills/INDEX.md).
DUP_SKIP="soundtrack-iart lower-thirds-tiktok"

# Curated set: everything needed for a normal edit job, small enough that a
# 64k-context DeepSeek model can preload it with -s if it wants to.
CORE_SKILLS="video-editing ffmpeg-cli ffmpeg-master ffmpeg-video-editing
hyperframes hyperframes-cli hyperframes-registry remotion remotion-render
remotion-captions whisper media-use kinetic-typography lower-thirds color-motion
soundtrack sound-design clipper reverse-any-video reference-style-analysis
talking-head-b-roll video-delivery-specs quality-check find-skills hermes-agent"

while [ $# -gt 0 ]; do
  case "$1" in
    --copy) MODE="copy" ;;
    --link) MODE="link" ;;
    --preset) shift; PRESET="${1:-}" ;;
    --preset=*) PRESET="${1#*=}" ;;
    --only) shift; ONLY="${1:-}" ;;
    --only=*) ONLY="${1#*=}" ;;
    --prefix) shift; PREFIX="${1:-}" ;;
    --prefix=*) PREFIX="${1#*=}" ;;
    --all) INCLUDE_DUP=1 ;;
    --check) CHECK_ONLY=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --prune) PRUNE=1 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

case "$MODE" in link|copy) ;; *) bad "bad --mode: $MODE"; exit 2 ;; esac
case "$PRESET" in full|core) ;; *) bad "bad --preset '$PRESET' (full|core)"; exit 2 ;; esac

# ---------------------------------------------------------------- helpers
ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$1"; }
step() { printf '\n==> %s\n' "$1"; }

frontmatter_field() {  # frontmatter_field <file> <field>
  awk -v f="$2" '
    NR==1 && $0 !~ /^---[[:space:]]*$/ { exit }
    NR==1 { inside=1; next }
    inside && /^---[[:space:]]*$/ { exit }
    inside && $0 ~ ("^" f ":[[:space:]]*") {
      sub("^" f ":[[:space:]]*", ""); print; exit
    }' "$1"
}

sanitize_name() { printf '%s' "$1" | tr -d '"'"'" | sed 's/[[:space:]]*$//'; }

list_skill_dirs() {
  if [ -n "$ONLY" ]; then
    printf '%s\n' "$ONLY" | tr ',' '\n' | sed 's/[[:space:]]//g' | while read -r s; do
      [ -n "$s" ] && printf '%s\n' "$s"
    done
  elif [ "$PRESET" = "core" ]; then
    printf '%s\n' $CORE_SKILLS
  else
    # sort by bare folder name (a trailing "/" would sort "x-tiktok" before "x")
    for d in "$SRC_DIR"/*/; do basename "$d"; done | sort
  fi
}

# ---------------------------------------------------------------- uninstall
if [ "$UNINSTALL" -eq 1 ]; then
  step "Uninstall from $DEST_DIR"
  if [ -f "$DEST_DIR/$MANIFEST" ]; then
    removed=0
    while read -r name; do
      [ -z "$name" ] && continue
      target="$DEST_DIR/$name"
      if [ -e "$target" ] || [ -L "$target" ]; then
        if [ "$DRY_RUN" -eq 1 ]; then
          echo "  would remove $target"
        else
          rm -rf "$target" && removed=$((removed+1))
        fi
      fi
    done < "$DEST_DIR/$MANIFEST"
    [ "$DRY_RUN" -eq 1 ] || { rm -f "$DEST_DIR/$MANIFEST"; ok "removed $removed entr(ies) installed by this script"; }
  else
    warn "no manifest at $DEST_DIR/$MANIFEST — nothing was installed by this script"
  fi
  printf '\n  Reload inside a Hermes session with /reload-skills (or restart hermes).\n'
  exit 0
fi

# ---------------------------------------------------------------- validate source
step "Source skills ($SRC_DIR)"
if [ ! -d "$SRC_DIR" ]; then bad "skills/ not found — run from a checkout of this repo"; exit 1; fi

selected=()
declare -A seen_name=()
dup_report=()
invalid=0
for name in $(list_skill_dirs); do
  dir="$SRC_DIR/$name"
  if [ ! -f "$dir/SKILL.md" ]; then
    bad "no SKILL.md in skills/$name — skipped"
    invalid=$((invalid+1)); continue
  fi
  skill_name="$(sanitize_name "$(frontmatter_field "$dir/SKILL.md" name)")"
  desc="$(sanitize_name "$(frontmatter_field "$dir/SKILL.md" description)")"
  if [ -z "$skill_name" ] || [ -z "$desc" ]; then
    bad "skills/$name — frontmatter missing name: or description: (Hermes cannot index it) — skipped"
    invalid=$((invalid+1)); continue
  fi
  if [ ${#desc} -gt 1024 ]; then
    warn "skills/$name — description is ${#desc} chars (>1024 recommended; some clients truncate)"
  fi
  if [ "$skill_name" != "$name" ]; then
    warn "skills/$name — frontmatter name is '$skill_name' (Hermes lists it as '$skill_name')"
  fi
  key="$skill_name"
  if [ -n "${seen_name[$key]:-}" ]; then
    dup_report+=("$name shadows ${seen_name[$key]} (both declare name: $skill_name)")
    case " $DUP_SKIP " in
      *" $name "*) [ "$INCLUDE_DUP" -eq 1 ] || { ok "skipped duplicate: $name (use --all to include)"; continue; } ;;
      *) [ "$INCLUDE_DUP" -eq 1 ] || { warn "skipped duplicate: $name (use --all to include)"; continue; } ;;
    esac
  else
    seen_name[$key]="$name"
  fi
  selected+=("$name")
done
ok "${#selected[@]} skill(s) selected$( [ -n "$ONLY" ] && echo " from --only" )$( [ "$PRESET" = core ] && echo " (preset: core)" )"
[ "$invalid" -gt 0 ] && warn "$invalid entr(ies) skipped as unloadable"

# ---------------------------------------------------------------- install
step "Hermes skills dir ($DEST_DIR)"
if ! command -v hermes >/dev/null 2>&1; then
  warn "hermes CLI not on PATH — linking anyway; install it with:"
  printf '     curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash\n'
fi
if [ ! -d "$DEST_DIR" ]; then
  if [ "$CHECK_ONLY" -eq 1 ] || [ "$DRY_RUN" -eq 1 ]; then
    warn "does not exist yet (script would create it)"
  else
    mkdir -p "$DEST_DIR" && ok "created $DEST_DIR"
  fi
fi

installed=0; updated=0; skipped=0
new_manifest=""

# Entries we installed previously (safe to replace); anything else is foreign.
declare -A ours=()
if [ -f "$DEST_DIR/$MANIFEST" ]; then
  while read -r e; do [ -n "$e" ] && ours["$e"]=1; done < "$DEST_DIR/$MANIFEST"
fi

for name in "${selected[@]}"; do
  dir="$SRC_DIR/$name"
  entry="${PREFIX}${name}"
  target="$DEST_DIR/$entry"
  new_manifest+="$entry"$'\n'

  if [ -L "$target" ] && [ "$(readlink -f "$target" 2>/dev/null)" = "$(readlink -f "$dir" 2>/dev/null)" ] && [ "$MODE" = "link" ]; then
    skipped=$((skipped+1)); continue
  fi
  if [ -d "$target" ] && [ ! -L "$target" ] && [ "$MODE" = "copy" ] && [ -f "$target/SKILL.md" ]; then
    skipped=$((skipped+1)); continue
  fi
  if [ -e "$target" ] || [ -L "$target" ]; then
    if [ -L "$target" ] && [ "$(readlink "$target" 2>/dev/null)" = "$dir" ]; then
      skipped=$((skipped+1)); continue
    fi
    # Only replace our own links/copies: a link into this repo, or a manifest entry.
    replace=0
    if [ -L "$target" ]; then
      case "$(readlink "$target" 2>/dev/null)" in "$SRC_DIR"/*) replace=1 ;; esac
    fi
    [ -n "${ours[$entry]:-}" ] && replace=1
    if [ "$replace" -eq 1 ]; then
      { [ "$DRY_RUN" -eq 0 ] && [ "$CHECK_ONLY" -eq 0 ]; } && rm -rf "$target"
      updated=$((updated+1))
    else
      warn "exists and is not ours: $target — left untouched (rename it or use --prefix)"
      skipped=$((skipped+1)); continue
    fi
  else
    installed=$((installed+1))
  fi

  if [ "$DRY_RUN" -eq 1 ] || [ "$CHECK_ONLY" -eq 1 ]; then continue; fi
  if [ "$MODE" = "copy" ]; then
    cp -R "$dir" "$target"
  else
    ln -s "$dir" "$target" 2>/dev/null || { warn "symlink failed for $entry — falling back to copy"; cp -R "$dir" "$target"; }
  fi
done

if [ "$CHECK_ONLY" -eq 0 ] && [ "$DRY_RUN" -eq 0 ]; then
  printf '%s' "$new_manifest" > "$DEST_DIR/$MANIFEST"
  ok "$installed new, $updated refreshed, $skipped unchanged ($MODE mode)"
fi

# ---------------------------------------------------------------- prune
if [ "$PRUNE" -eq 1 ]; then
  step "Prune dangling entries"
  pruned=0
  for entry in "$DEST_DIR"/*; do
    [ -L "$entry" ] || continue
    dest="$(readlink "$entry")"
    case "$dest" in
      "$SRC_DIR"/*)
        if [ ! -e "$dest" ]; then
          if [ "$DRY_RUN" -eq 1 ]; then echo "  would remove $entry"; else rm -f "$entry" && pruned=$((pruned+1)); fi
        fi ;;
    esac
  done
  ok "pruned $pruned dangling link(s)"
fi

# ---------------------------------------------------------------- report
step "Verify"
if [ -d "$DEST_DIR" ]; then
  total=$(find -L "$DEST_DIR" -maxdepth 2 -name SKILL.md 2>/dev/null | wc -l | tr -d ' ')
  printf '  SKILL.md files visible in %s: %s\n' "$DEST_DIR" "$total"
  if [ -s "$DEST_DIR/$MANIFEST" ]; then
    printf '  installed by this script: %s\n' "$(grep -c . "$DEST_DIR/$MANIFEST")"
  fi
fi
if [ ${#dup_report[@]} -gt 0 ] && [ "$INCLUDE_DUP" -eq 0 ]; then
  printf '\n  Duplicate name: collisions avoided (install one of each pair only):\n'
  for line in "${dup_report[@]}"; do printf '    - %s\n' "$line"; done
fi

if [ "${PVE_QUIET:-0}" = "1" ]; then
  exit 0
fi

cat <<EOF

  Inside Hermes:
    hermes skills list                 # should show the skills above
    /reload-skills                     # inside a running session
    hermes -s ffmpeg-cli,video-editing # preload a few skills for this run
    hermes bundles                     # optional: group them under one /alias

  DeepSeek provider:
    hermes model                       # pick provider "deepseek", alias "deepseek"
    echo 'DEEPSEEK_API_KEY=...' >> $HERMES_HOME/.env
    hermes doctor                      # verify keys + deps

  Skills are loaded on demand from their descriptions, so installing all 156 is
  fine. If you prefer a small, always-fast set on a 64k-context model:
    ./scripts/hermes-sync.sh --uninstall && ./scripts/hermes-sync.sh --preset core
EOF
