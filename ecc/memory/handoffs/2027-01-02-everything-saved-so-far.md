# Handoff — everything saved so far (2027-01-02)

User asked: *"ye sab hamesha ke liye save kardo taki new chat ma koi command dena sa pahle
tum sari important chiza jo mena aaj tak save karwai thi voh sab ek baar padh lo fir aage jo
command diya hai uspe kaam karo."*

## What to do at the start of every new chat (before ANY command)

1. Run `python3 ecc/scripts/session-start.py` once and read the **entire** output.
2. It loads `MEMORY.md` (permanent ledger of everything saved so far), recent session
   summaries, top instincts, and recent handoffs — in one pass.
3. Then follow `AGENTS.md` read order (including `RULES.md` HR-1 … HR-9) and execute the
   user's command. Never ask the user to re-explain saved context.

## Chronological record of what the user saved today

1. **Standing editing rules** (pre-existing, locked): `RULES.md` HR-1 … HR-9 + gates +
   definition of done; Hinglish chat / English repo files; save work products in the repo.
2. **Research: `12britz/awesome-free-models`** — CC0 curated AI model/API directory
   (3,444★, 21 categories, 355+ entries, 19 ⚠️ warnings), not an editor; no raw-video editing
   entry; only indirect sub-task discovery (FLUX Video Edit, HyperFrames, ComfyUI,
   Faster-Whisper/Groq Whisper, TTS). Decision: editing stays here.
3. **Research: `affaan-m/ECC`** — MIT agent harness (333,309★, 72 agents / 330 skills /
   99 commands), not a video editor. Decision: copy only the 6 reliability systems, not its
   video skills or ~320 framework skills; hooks are Claude Code-specific, so port as manual
   session procedures.
4. **Integration of the 6 ECC reliability systems** under `ecc/`: verification-loop +
   `verify-export.sh`, eval-harness + `ecc/evals/`, instincts + session hooks/memory
   (8 project instincts), 10 common rules + video bridge, 72 subagent playbooks +
   9-phase routing, strategic-compact, security-review + AgentShield + redacted
   `security_scan.py`. Wired into `AGENTS.md`, `SKILL.md`, `PROMPT.txt`, `skills/INDEX.md` §7.
5. **Permanent boot ledger** (`MEMORY.md`, this request) + `session-start.py` loading it
   first + boot-protocol instinct.

Everything above is summarised, with exact facts, in `MEMORY.md` — the single source to read
first in every new chat.
