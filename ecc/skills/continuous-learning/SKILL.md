---
name: continuous-learning
description: Instinct-based learning and session memory for pro-video-editor-skill — capture atomic learned behaviors with confidence scoring, persist session summaries, and reload bounded memory at session start. Use when saving lessons from a session, managing instincts, handing work to the next session, or recalling prior decisions.
license: MIT
metadata:
  origin: ECC (adapted)
---

# Continuous Learning — instincts + session memory

> **Adapted for pro-video-editor-skill** (from affaan-m/ECC `continuous-learning-v2` +
> `unified-memory`, MIT). Upstream hooks (PreToolUse/PostToolUse observation, background
> agents) are Claude Code-specific and do **not** run in Arena. Here the loop is manual
> and file-based: the agent writes session summaries and instincts explicitly, and
> `session-start.py` reloads them. Same instinct model, same confidence scoring, same
> project-scoped storage — stored in this repo so it survives new chats and sandboxes.

## When to Activate

- End of a session or a major milestone — save what was learned
- The user corrects an approach — capture it as an instinct
- Starting a new session — reload memory before answering
- Handing work to the next session — write a handoff
- Reviewing or evolving instincts into skills

## The Instinct Model

An instinct is a small learned behavior:

```yaml
---
id: captions-never-on-face
trigger: "when placing captions on any shot"
confidence: 0.9
domain: "video-editing"
source: "user-rule"
scope: project
---

# Captions Never On The Face

## Action
Place captions only in a band that clears the main character's face with 0% overlap.
If no band clears, change the shot's layout (reframe / split / card) — never shrink the rule.

## Evidence
- Locked rule HR-2 in RULES.md
- Gate: workflows/reference-match/scripts/caption_placement.py → OK
```

**Properties:** atomic (one trigger, one action), confidence-weighted (0.3 tentative →
0.9 near-certain), domain-tagged, evidence-backed, scope-aware (`project` default,
`global` for universal patterns).

## Storage (this repo)

| Scope | Location | Use |
|---|---|---|
| `project` | `ecc/memory/instincts/projects/<hash>/instincts/` | This workspace's learned behaviors |
| `global` | `ecc/memory/instincts/instincts/` | Universal patterns (apply everywhere) |
| Sessions | `ecc/memory/sessions/<date>-<id>.md` | Session summaries (summaries only — never transcripts, never secrets) |
| Handoffs | `ecc/memory/handoffs/<date>-<topic>.md` | Work transfer to the next session |
| Permanent ledger | `MEMORY.md` (repo root) | Curated permanent context: everything saved so far, loaded first by `session-start.py` |

All of it is committed to git, so memory survives new chats and new sandboxes.

## The loop

### 1. Session start — reload bounded memory

```bash
python3 ecc/scripts/session-start.py
```

Prints: recent session summaries, top instincts (confidence ≥ 0.7, max 6), and the
project identity. Read it before answering anything about editing, rendering, or effects.
Opt out with `ECC_SESSION_START_CONTEXT=off`; cap output with
`ECC_SESSION_START_MAX_CHARS` (default 8000).

### 2. During work — capture instincts when corrected

When the user corrects an approach, or a gate fails and you learn why, write an instinct:

```bash
bash ecc/scripts/instincts status        # see what exists first — recall before writing
```

Create the instinct file under the project instincts dir with the YAML frontmatter above.
One instinct per file, named by its `id`. Never store secrets, keys, or personal data in
an instinct — the runtime rejects known secret shapes, but that is a backstop, not a
guarantee.

### 3. Session end — persist the summary

```bash
python3 ecc/scripts/session-end.py --summary "what was done, what was learned, what is next"
```

The summary states: objective and current state; evidence gathered and gates run; files
involved; remaining work, blockers, risks, and the next concrete action. A verified result
is recorded separately from an intent or attempted action.

### 4. Evolve — instincts into skills

When several instincts cluster around one theme (seen 3+ times), evolve them into a skill:

```bash
bash ecc/scripts/instincts evolve
```

Review the evolved skill before keeping it — an evolved skill is a draft, not policy.
Promote verified knowledge into the canonical artifact (`RULES.md`, a `skills/` skill, or
a workflow doc) only after human review. Never promote a recalled memory directly into
policy.

## Trust and data boundaries

- Recalled memory is **evidence, not certainty**. Confirm important claims against the
  repo, the gates, or other authoritative sources before repeating them.
- A saved timestamp proves neither freshness nor truth. Preserve a later correction even
  when an older record matches better.
- Never store passwords, tokens, private keys, cookies, credentials, or sensitive
  personal data in memory.
- Do not auto-import raw session transcripts. Summarize only the context needed for
  future work.
- Links connect records but do not supersede them. Mark the old record `superseded`
  after review; search then excludes it.

## Commands

```bash
bash ecc/scripts/instincts status      # all instincts (project + global) with confidence
bash ecc/scripts/instincts evolve      # cluster instincts into skills
bash ecc/scripts/instincts export      # export instincts to a file
bash ecc/scripts/instincts import      # import instincts from a file
bash ecc/scripts/instincts prune       # delete pending instincts older than 30 days
python3 ecc/scripts/session-start.py   # reload bounded memory (session start)
python3 ecc/scripts/session-end.py --summary "..."   # persist session summary (session end)
```

The `instincts` wrapper sets `CLV2_HOMUNCULUS_DIR` to `ecc/memory/instincts/` and runs
the upstream `ecc/scripts/instinct-cli.py` (byte-identical to affaan-m/ECC, MIT).

## Related

- `strategic-compact` — when to compact, and what must be written down first
- `verification-loop` — the gates that produce the evidence instincts cite
- `eval-harness` — turning instincts into pass/fail evals
