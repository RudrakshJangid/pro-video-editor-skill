# MEMORY.md — Permanent context ledger (READ FIRST IN EVERY NEW CHAT)

> **User instruction, 2027-01-02 (Hinglish):**
> *"ye sab hamesha ke liye save kardo taki new chat ma koi command dena sa pahle tum sari important
> chiza jo mena aaj tak save karwai thi voh sab ek baar padh lo fir aage jo command diya hai uspe kaam karo."*
>
> **Binding protocol for every new chat:** before answering, running any command, or starting any
> work, run the boot command once and read its **entire** output. Only then execute the user's
> command. No skipping, no "I'll check later", no asking the user to re-explain saved context.

## 0. Boot command (first action of every new chat)

```bash
python3 ecc/scripts/session-start.py
```

In one pass it prints: this permanent ledger (`MEMORY.md`) → recent session summaries
(`ecc/memory/sessions/`) → top instincts (`ecc/memory/instincts/`) → recent handoffs
(`ecc/memory/handoffs/`). Use `--full` to lift all caps. Secrets are redacted, never printed.
If the script cannot be run, read `MEMORY.md` + `AGENTS.md` + `RULES.md` directly.

After reading, follow the standing read order in `AGENTS.md` and open the specific skill's
`SKILL.md` before doing the work. **Chat in Hinglish (Roman); every repo file/code/commit in English.**

---

## 1. Standing user rules — never re-litigate (`RULES.md` is authority)

This repo has one job: **copy a reference edit onto the user's raw footage, every time, the
same way.** HR-1 … HR-9 in `RULES.md` are locked; if any other doc or ECC rule conflicts,
`RULES.md` wins without exception.

| Rule | Locked requirement |
|---|---|
| **HR-1** | Output matches the reference: duration ±3 %, shot count ±1, mean shot length ±10 %, same fps → `reference_match.py check` = `MATCH` |
| **HR-2** | **Captions NEVER on the main character's face** — 0 % overlap, not "mostly off"; change the shot layout (reframe / split / card) instead → `caption_placement.py` = `OK` |
| **HR-3** | **Never copy the reference's SFX or BGM.** Use only the user's library `assets/sfx/` first, then `skills/media-use/audio/assets/sfx/` |
| **HR-4** | Every SFX/BGM cue within **±2 frames** of its picture event → `cue_sync.py check` = `IN SYNC` |
| **HR-5** | Best b-roll: real/stock first; generated inserts pass the de-AI pass in `workflows/b-roll-match/` + strip test |
| **HR-6** | **All 10 mandatory effects in every video**, reference or no reference: 01 Teal Silhouette, 02 Comic Bubble, 03 Negative Flash, 04 Tracking Box, 05 Comic Panels, 06 Newspaper, 07 Marker Circle, 08 Sign Behind Her, 09 Neon Script, 10 Whip Blur → `check-effects` = `READY` |
| **HR-7** | Effects/captions never fight: ≥2.5 s apart, none on the face, none in the caption band while a caption is up |
| **HR-8** | **Never deliver a FAIL**: −14 LUFS ±1.5, true peak ≤ −1 dBTP, no black/frozen frames, no dead air, safe areas respected |
| **HR-9** | **Report exact (measured) vs approximate (estimate) separately** — never blur the two; list every substituted font, re-timed shot, generated insert |

Additional standing habits saved by the user:
- Save all work products in the repo (EDL, style-spec, plan, report) so a fresh chat finds them.
- Never fake a capability that a tool cannot deliver — say the honest limit.
- Never silently skip a locked rule; if one genuinely cannot be met, name it and why.
- Never put secrets/API keys in repo files; `OpenMontage/.env` is gitignored; rotate, don't hide, if leaked.

---

## 2. Workspace identity & what is committed

- Repo: `RudrakshJangid/pro-video-editor-skill`, branch `arena/faf55385-pro-video-editor-skill`.
- Entry files (read order): `AGENTS.md` → `RULES.md` → `SKILL.md` →
  `workflows/reference-match/README.md` → `workflows/reference-match/EFFECTS.md` →
  `ecc/rules/video-editing.md`. Paste-in kickoff: `PROMPT.txt`.
- Everything needed is committed to git so it survives new chats and new sandboxes.
- `skills/` — the video-editing asset (139 skills per `skills/INDEX.md` and `SKILL.md` §0;
  `ls -d skills/*/ | wc -l` currently returns **140 dirs** — pre-existing discrepancy noted
  earlier, do not silently change the documented count). Provenance table: `skills/INDEX.md`.
- `.agents/skills` → `../skills` symlink. `assets/sfx/` = user's own SFX/BGM library.
- `workflows/reference-match/` — 9-phase pipeline, `reference_match.py`, templates,
  `scripts/caption_placement.py`, `scripts/cue_sync.py`, `scripts/render_effects.py`,
  `tests/ffmpeg-recipes.sh`. `workflows/b-roll-match/` — de-AI b-roll pass.
- `scripts/bootstrap.sh`, `install-media-tools.sh`, `install-raea.sh` — tool installers.
- `OpenMontage/` (166 tools) and `contentskills/` are gitignored runtimes cloned by bootstrap.
- `ecc/` — ECC reliability layer (§4), deliberately outside `skills/`.

### Toolchain reality (do not re-discover)
`ffmpeg`, `ffprobe`, Chromium and the Python venv **do not survive between sandboxes**. In every
new session: `export PATH="$HOME/.local/bin:$PATH"` and
`./scripts/install-media-tools.sh --with-python` (rootless fallback). Then run the tripwire
`./workflows/reference-match/tests/ffmpeg-recipes.sh` before touching user footage.
- No Chromium on a rootless box → HTML/CSS scenes don't render; effects 02/05/06/07/09 use
  `workflows/reference-match/scripts/render_effects.py` (Pillow layers) + ffmpeg composite.
- Effect 08 Sign Behind Her needs a real matte (`media-use generate --type cutout` or opencv
  GrabCut) — never ship a crawling matte.
- The `raea` binary may not download (release host often blocked); `skills/raea/` documents
  every command.

### Gate commands (definition of done, on the delivered file)
```bash
python3 workflows/reference-match/reference_match.py selftest
python3 workflows/reference-match/reference_match.py lint-edl edl.json --ref ref/reference.scan.json --check-files
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json final.mp4 --spec style-spec.json
python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces faces.json
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx
./workflows/reference-match/tests/ffmpeg-recipes.sh
bash ecc/scripts/verify-export.sh --all        # runs all applicable above + loudness + secret scan
```
Delivery = `final.mp4` + `MATCH-REPORT.md` (from `workflows/reference-match/match-report.template.md`),
plus the strip test for any generated insert. Loudness −14 LUFS ±1.5 / ≤ −1 dBTP.

---

## 3. Important research & decisions saved from earlier chats

### `12britz/awesome-free-models` (asked 2027-01-02)
- Curated **directory/list, not software** — CC0 1.0, 3,444★, 450 forks, 131 open issues,
  pushed 2026-12-30; 21 categories, 355+ entries / ~400 links, 19 `⚠️` free-tier warnings
  ("Last checked: December 21, 2026"). `docs/index.html` is a lightweight landing page with
  broken/stub internal links; cloning gives offline grep and `git pull` updates.
- **No FFmpeg / raw-video-cut / caption / editor entry.** Only indirect AI sub-task discovery:
  `FLUX Video Edit` (paid per second, ≤15 s / 50 MiB), `HyperFrames` (98K★, HTML→MP4),
  `ComfyUI`, `Faster-Whisper` / `Groq Whisper`, TTS models (`Qwen3-TTS`, `Chatterbox`, …),
  `Off Grid AI Desktop`. **Decision:** actual editing stays in `pro-video-editor-skill`; this
  repo is only a model/API discovery catalog (no keys, weights, GPU, or engine included).

### `affaan-m/ECC` (asked 2027-01-02)
- "Everything Claude Code" — **agent harness performance optimization system**, not a video
  editor. 333,309★, 48,494 forks, MIT, JS, pushed 2027-01-02, ~114 MB clone, 72 agents /
  330 skills / 99 commands. Install upstream via `npx ecc-universal@2.2.3 setup`;
  official sources: GitHub repo, npm `ecc-universal` / `ecc-agentshield`, plugin `ecc@ecc`, ecc.tools.
- 8 video-relevant upstream skills: `video-editing`, `remotion-video-creation`, `videodb`,
  `fal-ai-media`, `short-video-distribution`, `tasteforge-video`, `manim-video`, `content-engine`.
- **Decision:** do **not** copy ECC's video skills (this workspace is deeper: `ffmpeg-master`,
  `whisper`, `hyperframes`, reference-match workflow) and do **not** copy the other ~320
  framework-specific skills (context bloat). Copy only the 6 reliability systems (§4).
- **Decision:** ECC hooks are Claude Code Node scripts; they do **not** auto-run in Arena.
  Port them as documented manual session procedures + standalone Python scripts, never assume
  they fire automatically.

---

## 4. ECC reliability layer (`ecc/`, integrated 2027-01-02, MIT)

Full index: `ecc/README.md`; rules bridge: `ecc/rules/video-editing.md`; provenance:
`skills/INDEX.md` §7; lifecycle contract: `ecc/hooks/hooks.json`.

| User need | What is installed | Command / when |
|---|---|---|
| **Kam galtiyan** | `ecc/skills/verification-loop/SKILL.md` (Phase 6 video gates), `ecc/scripts/verify-export.sh` | `bash ecc/scripts/verify-export.sh --all` before delivery |
| **Pass/fail pehle** | `ecc/skills/eval-harness/SKILL.md`, `ecc/evals/reference-match.md`, `ecc/evals/toolchain-regression.md` | read at job start; regression `pass^3 = 1.00` |
| **Memory** | `ecc/skills/continuous-learning/SKILL.md`, `ecc/scripts/session-start.py`, `session-end.py`, `instincts` wrapper (upstream `instinct-cli.py` byte-identical), `ecc/memory/` | `session-start.py` at start; `session-end.py --summary "..."` at end; `bash ecc/scripts/instincts status` to recall |
| **Consistency** | `ecc/rules/common/` (10 upstream files) + `ecc/rules/video-editing.md` bridge | every job; `RULES.md` always wins |
| **Delegation** | `ecc/agents/*.md` (72 playbooks) + `ecc/agents/README.md` (9-phase mapping) | adopt matching playbook; one owner, one file, one gate, no fire-and-forget |
| **Context** | `ecc/skills/strategic-compact/SKILL.md` | compact only at phase boundaries after writing plan files + session summary |
| **Security** | `ecc/skills/security-review/SKILL.md`, `ecc/skills/security-scan/SKILL.md` (AgentShield optional), `ecc/scripts/security_scan.py` | `bash ecc/scripts/security-scan.sh` before commit — **file:line only, match text never printed** |

**Honest limits:** the model itself did not become smarter/faster — gain is from workflow, gates
and memory. AgentShield (`npx ecc-agentshield scan`) needs Node + network and is optional.
`ecc/memory/instincts/projects.json` + `.projects.json.lock` are gitignored (machine paths);
the instinct `.md` files themselves are committed. Last verified baseline on 2027-01-02:
gate selftests 3/3 PASS; `verify-export.sh` PASS=4, FAIL=0, SKIP=7 (no job files supplied);
`security-scan.sh` high=0, info=1 (existing public write-only PostHog telemetry key), warnings=0;
`RULES.md` diff empty.

---

## 5. How to save something permanently from now on

When the user says **"save this permanently" / "yaad rakh" / "hamesha ke liye save karo"**:
1. Append the durable fact/decision to **this file** (`MEMORY.md`) in the right section — this
   is what every new chat reads first.
2. Run `python3 ecc/scripts/session-end.py --summary "..."` to record the session event.
3. If it is a behavioral rule (trigger → action), also add a project instinct under
   `ecc/memory/instincts/projects/b5a82db43841/instincts/personal/` (or
   `python3 ecc/scripts/session-end.py --instinct "id|trigger|action|0.9"`).
   Currently 9 project instincts, incl. `read-boot-context-first` (0.9) which enforces this
   exact boot protocol.
4. For a work handoff to the next chat, write `ecc/memory/handoffs/<date>-<topic>.md`.
5. Re-run `python3 ecc/scripts/session-start.py` to verify the loaded context is complete.

**Never store** API keys, tokens, passwords, private keys, cookies, or personal data here.
Recalled memory is evidence, not certainty — confirm important claims against `RULES.md`,
the gates, or other authoritative sources before relying on them.

---

*Last updated: 2027-01-02 — permanent boot ledger created on user request, covering everything
saved so far in this workspace.*
