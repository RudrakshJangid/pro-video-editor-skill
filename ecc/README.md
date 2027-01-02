# ECC integration — agent harness layer for this workspace

This folder is the **ECC (agent harness) layer** of `pro-video-editor-skill`, adapted from
[affaan-m/ECC](https://github.com/affaan-m/ECC) (MIT license, "Everything Claude Code" —
the agent harness performance optimization system: skills, instincts, memory, security,
research-first development for Claude Code, Codex, OpenCode, Cursor and beyond).

It does **not** replace anything in this repo. `RULES.md` (HR-1 … HR-9) stays the authority;
`skills/` (139 video skills) stays the editing asset. This layer makes the *agent* that runs
the editing more reliable: fewer mistakes, memory across sessions, consistent standards,
delegation, context management, and security habits.

> **Honest scope note:** ECC does not make the underlying model smarter or faster. It changes
> the agent's *workflow* — checklists, verification gates, memory files, delegation playbooks.
> That is where the "fewer mistakes / more consistent" gain comes from.

## What is here, and what each piece does for you

| Your need | ECC piece | Where |
|---|---|---|
| **Kam galtiyan** — export se pehle khud check | `verification-loop` skill + `scripts/verify-export.sh` | `ecc/skills/verification-loop/`, `ecc/scripts/verify-export.sh` |
| **Kam galtiyan** — pass/fail criteria pehle se tay | `eval-harness` skill (video evals included) | `ecc/skills/eval-harness/` |
| **Memory** — pichle session ki learning yaad | instincts + session hooks | `ecc/skills/continuous-learning/`, `ecc/scripts/session-start.py`, `ecc/scripts/session-end.py`, `ecc/memory/` |
| **Consistency** — har baar same standards | ECC common rules + video bridge rules | `ecc/rules/common/`, `ecc/rules/video-editing.md` |
| **Delegation** — complex kaam tukdon mein | 72 agent playbooks | `ecc/agents/` (+ `ecc/agents/README.md` routing) |
| **Context management** — lambe sessions | `strategic-compact` skill | `ecc/skills/strategic-compact/` |
| **Security** — scripts/API keys safe | `security-review` + `security-scan` (AgentShield) + secret scan | `ecc/skills/security-review/`, `ecc/skills/security-scan/`, `ecc/scripts/security-scan.sh` |

## Session lifecycle (how the agent uses this)

**Session start** — read all saved context in one bounded pass, **before any command** (user's
standing instruction, `MEMORY.md`):

```bash
python3 ecc/scripts/session-start.py          # MEMORY.md ledger + recent summaries + instincts + handoffs
python3 ecc/scripts/session-start.py --full   # deep read, no caps
```

**During work** — follow `ecc/rules/video-editing.md` (ECC rules + HR-1 … HR-9 bridge) and
open the relevant `ecc/skills/*/SKILL.md` before the matching kind of work. Delegate complex
pieces using `ecc/agents/README.md` routing (in Arena the main agent adopts the agent
playbook for that piece; in Claude Code/Codex the same files work as real subagents).

**Before delivery** — run the verification gate, never deliver a FAIL:

```bash
bash ecc/scripts/verify-export.sh             # video gates + loudness + secret scan
bash ecc/scripts/security-scan.sh             # secret scan (+ AgentShield if installed)
```

**Session end** — save what was learned so the next session starts smarter:

```bash
python3 ecc/scripts/session-end.py --summary "what was done, what was learned"
```

Instincts (atomic learned behaviors with confidence scores) are managed with:

```bash
bash ecc/scripts/instincts status             # list instincts (project + global)
bash ecc/scripts/instincts evolve             # cluster instincts into skills
```

## Provenance and adaptation

- Source: `affaan-m/ECC` @ `main` (MIT). Copied files keep their upstream content; every
  adaptation is marked with a `> Adapted for pro-video-editor-skill` note at the top of the
  file, and new files say so in their header.
- `ecc/scripts/instinct-cli.py` is **byte-identical to upstream** — repo-local storage is
  achieved through the `CLV2_HOMUNCULUS_DIR` env var set by the `ecc/scripts/instincts`
  wrapper, not by editing the file.
- `ecc/skills/` is deliberately **separate from `skills/`** so the 139-skill count and the
  `skills ls` verification in `SKILL.md` §6 stay intact.
- Hooks in `ecc/hooks/` are a **lifecycle contract**, not auto-run scripts: Arena does not
  run Claude Code hooks. The manual commands above are the Arena equivalents. In Claude
  Code/Codex, `hooks/hooks.json` from upstream can be wired directly.

## What was NOT copied (and why)

- The other ~320 ECC skills (framework-specific coding patterns, cloud, mobile, etc.) —
  irrelevant to a video-editing workspace; copying them would bloat context.
- ECC's Node hook implementations (`scripts/hooks/*.js`) — Claude Code-specific; replaced
  by the Python session scripts above.
- ECC's video skills (`video-editing`, `videodb`, `fal-ai-media`, …) — this workspace
  already has deeper equivalents (`ffmpeg-master`, `whisper`, `hyperframes`, …).
  ECC's `video-editing` pipeline ideas were folded into `ecc/rules/video-editing.md`.
