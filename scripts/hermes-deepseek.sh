#!/usr/bin/env bash
# Point Hermes Agent (Nous Research) at DeepSeek and make this repo's skills
# available to it. Two job: provider config + skill install.
#
#   DEEPSEEK_API_KEY=sk-... ./scripts/hermes-deepseek.sh
#   ./scripts/hermes-deepseek.sh --check                  # report only, change nothing
#   ./scripts/hermes-deepseek.sh --dry-run                # print the commands only
#   ./scripts/hermes-deepseek.sh --model deepseek-reasoner
#   ./scripts/hermes-deepseek.sh --context-length 65536
#   ./scripts/hermes-deepseek.sh --with-skills            # also link skills (preset core)
#   ./scripts/hermes-deepseek.sh --no-skills              # provider config only
#
# What it does:
#   1. `hermes config set model.provider deepseek` + model.default + context_length
#   2. writes DEEPSEEK_API_KEY to $HERMES_HOME/.env (chmod 600) if you export it —
#      the key is never echoed, never stored in the repo, never passed on a command line
#   3. links this repo's skills into $HERMES_HOME/skills (preset "core" by default,
#      because DeepSeek's 64k window prefers a small, hot skill set; --full for 154)
#   4. prints the verification steps
#
# Env: HERMES_HOME (default ~/.hermes), DEEPSEEK_API_KEY.
set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
ENV_FILE="$HERMES_HOME/.env"
CONFIG_FILE="$HERMES_HOME/config.yaml"
MANIFEST="$HERMES_HOME/skills/.pro-video-editor-skills"

MODEL="deepseek-chat"
CTX="65536"
BASE_URL=""
DO_KEYS=1
DO_SKILLS=1
SKILL_PRESET="core"
CHECK_ONLY=0
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --model) shift; MODEL="${1:-}" ;;
    --model=*) MODEL="${1#*=}" ;;
    --context-length) shift; CTX="${1:-}" ;;
    --context-length=*) CTX="${1#*=}" ;;
    --base-url) shift; BASE_URL="${1:-}" ;;
    --base-url=*) BASE_URL="${1#*=}" ;;
    --no-key) DO_KEYS=0 ;;
    --with-skills) DO_SKILLS=1 ;;
    --no-skills) DO_SKILLS=0 ;;
    --full) SKILL_PRESET="full" ;;
    --core) SKILL_PRESET="core" ;;
    --check) CHECK_ONLY=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,21p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$1"; }
step() { printf '\n==> %s\n' "$1"; }

run() {  # run <cmd...> — respects --dry-run
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '  would run: %s\n' "$*"; return 0
  fi
  "$@"
}

MISSING_CLI=0
if ! command -v hermes >/dev/null 2>&1; then
  MISSING_CLI=1
fi

# ---------------------------------------------------------------- 0. report
if [ "$CHECK_ONLY" -eq 1 ]; then
  step "Hermes + DeepSeek status"
  if [ "$MISSING_CLI" -eq 1 ]; then
    bad "hermes CLI not on PATH — install: curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash"
  else
    ok "hermes CLI: $(command -v hermes)"
  fi
  if [ -f "$CONFIG_FILE" ]; then
    prov="$(awk '/^model:/{m=1;next} m&&/^[^[:space:]]/{m=0} m&&/^[[:space:]]+provider:/{print $2;exit}' "$CONFIG_FILE")"
    def="$(awk '/^model:/{m=1;next} m&&/^[^[:space:]]/{m=0} m&&/^[[:space:]]+default:/{print $2;exit}' "$CONFIG_FILE")"
    ctx="$(awk '/^model:/{m=1;next} m&&/^[^[:space:]]/{m=0} m&&/^[[:space:]]+context_length:/{print $2;exit}' "$CONFIG_FILE")"
    printf '  config      %s (provider: %s, default: %s, context_length: %s)\n' \
      "$CONFIG_FILE" "${prov:-unset}" "${def:-unset}" "${ctx:-unset}"
    [ "${prov:-}" = "deepseek" ] && ok "provider is deepseek" || warn "provider is not deepseek — run this script without --check"
  else
    warn "no config at $CONFIG_FILE yet — run this script without --check"
  fi
  if [ -f "$ENV_FILE" ] && grep -q '^DEEPSEEK_API_KEY=..*' "$ENV_FILE" 2>/dev/null; then
    ok "DEEPSEEK_API_KEY present in $ENV_FILE (value not shown)"
  elif [ -n "${DEEPSEEK_API_KEY:-}" ]; then
    ok "DEEPSEEK_API_KEY exported in this shell (not yet in $ENV_FILE)"
  else
    warn "no DEEPSEEK_API_KEY (export it, or add it to $ENV_FILE yourself)"
  fi
  if [ -f "$MANIFEST" ]; then
    ok "skills linked: $(grep -c . "$MANIFEST") entr(ies) in $HERMES_HOME/skills"
  else
    warn "no skills linked yet — ./scripts/hermes-sync.sh --preset core"
  fi
  printf '\n  Verify: hermes doctor && hermes skills list && hermes status\n'
  exit 0
fi

# ---------------------------------------------------------------- 1. preflight
step "Preflight"
mkdir -p "$HERMES_HOME" 2>/dev/null || true
if [ "$MISSING_CLI" -eq 1 ]; then
  bad "hermes CLI not on PATH"
  printf '  install it first:\n     curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash\n'
  printf '  then re-run: %s\n' "$0"
  exit 1
fi
ok "hermes CLI: $(command -v hermes)"
ok "HERMES_HOME: $HERMES_HOME"

# ---------------------------------------------------------------- 2. model config
step "Model config → provider deepseek, model $MODEL, context_length $CTX"
run hermes config set model.provider deepseek
run hermes config set model.default "$MODEL"
run hermes config set model.context_length "$CTX"
if [ -n "$BASE_URL" ]; then
  run hermes config set model.base_url "$BASE_URL"
fi
run hermes config set compression.enabled true
if [ "$DRY_RUN" -eq 0 ]; then
  ok "config written to $CONFIG_FILE (model.provider=deepseek)"
else
  ok "nothing written (--dry-run)"
fi

# ---------------------------------------------------------------- 3. api key
step "DeepSeek API key"
if [ "$DO_KEYS" -eq 0 ]; then
  warn "skipped (--no-key) — add DEEPSEEK_API_KEY to $ENV_FILE yourself"
elif [ -f "$ENV_FILE" ] && grep -q '^DEEPSEEK_API_KEY=..*' "$ENV_FILE" 2>/dev/null; then
  ok "DEEPSEEK_API_KEY already in $ENV_FILE (left as is)"
elif [ -n "${DEEPSEEK_API_KEY:-}" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '  would write DEEPSEEK_API_KEY to %s (chmod 600)\n' "$ENV_FILE"
  else
    touch "$ENV_FILE" && chmod 600 "$ENV_FILE"
    # drop any empty placeholder line, then append the real key
    grep -v '^DEEPSEEK_API_KEY=$' "$ENV_FILE" > "$ENV_FILE.tmp" 2>/dev/null || : > "$ENV_FILE.tmp"
    printf 'DEEPSEEK_API_KEY=%s\n' "$DEEPSEEK_API_KEY" >> "$ENV_FILE.tmp"
    mv "$ENV_FILE.tmp" "$ENV_FILE" && chmod 600 "$ENV_FILE"
    ok "key stored in $ENV_FILE (0600) — never echoed, never committed"
  fi
else
  warn "DEEPSEEK_API_KEY is not set in this shell"
  printf '     export DEEPSEEK_API_KEY=...   # from https://platform.deepseek.com/api_keys\n'
  printf '     then re-run: %s\n' "$0"
  printf '     or paste it into %s yourself (keep that file 0600)\n' "$ENV_FILE"
fi

# ---------------------------------------------------------------- 4. skills
step "Skills for this repo"
if [ "$DO_SKILLS" -eq 0 ]; then
  warn "skipped (--no-skills) — run ./scripts/hermes-sync.sh later"
elif [ "$SKILL_PRESET" = "core" ]; then
  PVE_QUIET=1 run "$REPO_DIR/scripts/hermes-sync.sh" --preset core
else
  PVE_QUIET=1 run "$REPO_DIR/scripts/hermes-sync.sh"
fi
if [ "$SKILL_PRESET" = "core" ] && [ "$DO_SKILLS" -eq 1 ]; then
  printf '  core preset = 25 hot video skills. All 154: ./scripts/hermes-sync.sh --uninstall && ./scripts/hermes-sync.sh\n'
fi

# ---------------------------------------------------------------- 5. next steps
step "Next"
cat <<EOF
  hermes doctor                       # deps + config + key sanity
  hermes status --full                # provider/model actually in use
  hermes -s ffmpeg-cli,video-editing "trim 0:12–0:31 and burn captions"
  /model deepseek-reasoner            # inside a session, per-session switch
  hermes fallback add openrouter      # optional safety net (needs its own key)

  Context budget: DeepSeek is a 64k window. Keep the core skill set + compression
  on (set above); use 'hermes -s <skill>' to preload only what a task needs.
  Skill bodies are read on demand from ~/.hermes/skills, so nothing is preloaded
  unless the model asks for it.
EOF
