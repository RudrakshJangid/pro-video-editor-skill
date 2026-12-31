#!/usr/bin/env bash
# sync-skills.sh — make the installed skill set permanently discoverable.
#
# The skills live in ./skills (188 folders). This script registers them with the
# global `skills` CLI so `skills ls` / `skills find`-style discovery works from
# any directory, and mirrors the list into ~/.config/skills/registry.json.
#
# Usage:
#   scripts/sync-skills.sh            # register (idempotent)
#   scripts/sync-skills.sh --verify   # only check, no writes
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_DIR="$REPO_ROOT/skills"
REG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/skills"
REG_FILE="$REG_DIR/registry.json"

verify() {
  local n
  n="$(find "$SKILLS_DIR" -maxdepth 2 -name SKILL.md | wc -l)"
  echo "skill folders with SKILL.md: $n"
  if command -v skills >/dev/null 2>&1; then
    local loaded skipped
    loaded="$(skills ls 2>/dev/null | grep -v '^$' | grep -v '^Agents:' | grep -v '^Project Skills' | grep -v '^ ' | wc -l)"
    skipped="$(skills ls 2>&1 | grep -c 'SKILL_SKIPPED' || true)"
    echo "skills CLI entries: $loaded ; skipped: $skipped"
  else
    echo "skills CLI: not installed"
  fi
}

if [ "${1:-}" = "--verify" ]; then
  verify
  exit 0
fi

mkdir -p "$REG_DIR"
TMP="$(mktemp)"
python3 - "$SKILLS_DIR" "$TMP" <<'PY'
import json, os, sys
skills_dir, out = sys.argv[1], sys.argv[2]
entries = []
for name in sorted(os.listdir(skills_dir)):
    p = os.path.join(skills_dir, name)
    if not os.path.isdir(p):
        continue
    sm = os.path.join(p, "SKILL.md")
    if not os.path.isfile(sm):
        continue
    desc = ""
    with open(sm, encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if line.startswith("description:"):
                desc = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
    entries.append({"name": name, "path": os.path.abspath(p), "description": desc[:300]})
json.dump({"version": 1, "source": os.path.abspath(skills_dir), "count": len(entries),
           "skills": entries}, open(out, "w"), indent=2)
print(f"registry: {len(entries)} skills -> {out}")
PY
mv "$TMP" "$REG_FILE"

echo
verify
echo
echo "Permanent discovery:"
echo "  • $REG_FILE"
echo "  • repo: $SKILLS_DIR"
echo "  • any machine: git clone <this repo> && scripts/sync-skills.sh"
