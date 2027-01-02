---
name: pro-video-editor
description: Complete pro video-editing workspace. 139 agent skills (FFmpeg, HyperFrames, Remotion, iArt motion-skills + all 19 iArt packs, Blotato ContentSkills, OpenVibeCut motion, video reverse-engineering), the OpenMontage toolchain (166 tools), and a one-command bootstrap. Use whenever the user asks to edit, cut, trim, caption, reframe, grade, transcribe, compose, or repurpose video.
---

# Pro Video Editor — workspace entry point

> ## READ FIRST: [`RULES.md`](RULES.md)
> The user's locked rules — reference-match editing, **captions never on the face**, **never copy the
> reference's SFX/music (use `assets/sfx/`)**, **SFX+BGM always within ±2 frames**, **always the best
> b-roll**, **all 10 mandatory effects in every video** (see `workflows/reference-match/effects.json`).
> A fresh chat needs only: **`PROMPT.txt`**. These are standing instructions — never ask again, and
> never silently skip one.

Everything needed to edit video is in this repo and is committed to git, so it survives
new chats and new sandboxes. **Read this file first**, then open the specific skill's
`SKILL.md` before doing the work.

## 0. What is here

| Path | What it is |
|---|---|
| `skills/` | **140 agent skills**, one folder each (`SKILL.md` + assets), incl. the iArt `motion-skills` core skills, all 19 iArt packs, and Blotato ContentSkills' 19 skills. (18 redundant/broken skills pruned 2027-01-01 — see `skills/INDEX.md` §4; 2 added — §5, §6.) This is the main asset. |
| `AGENTS.md` | **Read me first.** Session entry point: read order, the locked rules in one screen, tools, honest limits. |
| `RULES.md` | **The user's locked rules** — read before any video job. Gates and the definition of done live here. |
| `PROMPT.txt` | The short prompt to paste into a fresh chat; it carries every standing rule. |
| `assets/sfx/` | The user's own SFX/BGM library (wins over the bundled one). Never the reference's audio. |
| `skills/INDEX.md` | Provenance table: every skill, its source repo and upstream path, plus the prune record (§4). |
| `workflows/reference-match/` | The reference-video workflow: pipeline doc, `style-spec` / `edl` templates, and `reference_match.py` (measure a video, lint the EDL, gate the output). |
| `workflows/b-roll-match/` | The generated-b-roll workflow: `broll-brief` template + the de-AI ffmpeg pass, so an insert survives sitting next to real footage. |
| `MEMORY.md` | **Permanent context ledger — read first in every new chat, before any command.** Everything saved so far: locked rules, workspace inventory, gate commands, research findings & decisions from earlier chats, ECC layer, and the save policy. Loaded by `python3 ecc/scripts/session-start.py`. |
| `ecc/` | **ECC reliability layer** (adapted from `affaan-m/ECC`, MIT): verification-loop, eval-harness, instincts + session memory (9 project instincts incl. boot protocol), 10 common rules + video bridge, 72 subagent playbooks, strategic-compact, security-review + AgentShield. Separate from `skills/` — does not change the 139-skill count. Start at `ecc/README.md`. |
| `scripts/bootstrap.sh` | Restores ffmpeg, ffprobe, Chromium, skills CLI, OpenMontage in a fresh sandbox. |
| `scripts/install-raea.sh` | Installs `raea` (Render Anything) from its GitHub release into `~/.local/bin`; `--check` reports what is present. The 16-file agent skill behind it is vendored at `skills/raea/`. |
| `scripts/install-media-tools.sh` | Rootless fallback: ffmpeg + ffprobe from the npm registry into `~/.local/bin`; `--with-python` adds the venv (pillow, opencv) that draws the graphic effect layers and tracks subjects. |
| `OpenMontage/` | The tool runtime (166 tools, 36 usable with zero API keys). Gitignored, cloned by bootstrap. |
| `contentskills/` | Blotato ContentSkills app runtime (the service its 19 skills drive via MCP). Gitignored, cloned by bootstrap; `--with-contentskills` runs its full setup. |
| `.agents/skills` | Symlink to `skills/` so the `skills` CLI can list/update everything. |
| `SKILL.md` | This file. |

Rule: a skill is instructions, not a binary. **Open `skills/<name>/SKILL.md` and follow it.**
Never claim a skill does something it does not describe.

## 1. Fresh sandbox — do this first

`ffmpeg`, `ffprobe`, Chromium and the Python venv do **not** survive between sandboxes.

If the sandbox has no root, `bootstrap.sh` falls back to `scripts/install-media-tools.sh`, which pulls
ffmpeg/ffprobe out of npm tarballs (no apt, no wheel builds) and puts them in `~/.local/bin`. Then:

```bash
export PATH="$HOME/.local/bin:$PATH"
./scripts/install-media-tools.sh --with-python   # + pillow/opencv venv: effect layers, tracking, mattes
```

```bash
./scripts/bootstrap.sh                 # tools + OpenMontage (~3 min)
./scripts/bootstrap.sh --check         # verify only, installs nothing
./scripts/bootstrap.sh --with-whisper  # + faster-whisper (transcripts / auto captions)
./scripts/bootstrap.sh --with-contentskills  # + ContentSkills full setup (Node 22+, ffmpeg, uv; ~1–2.5 GB)
```

**Chromium cannot always be installed.** A downloaded Chromium needs `libnspr4`/`libnss3` from apt, so
on a rootless box only the browser-free paths work. Do not promise a HyperFrames/Remotion render on
that machine: `workflows/reference-match/EFFECTS.md` §"Without a browser" produces effects 02, 05, 06,
07, 09 as Pillow layers composited by ffmpeg, 01/03/10 are pure ffmpeg, and 04 tracks with opencv.
Only 08 (sign behind her) still needs a real matte, i.e. the API or a machine with a browser.

After any render, export the browser paths (Remotion + HyperFrames need them):

```bash
export REMOTION_BROWSER_EXECUTABLE="$HOME/.local/bin/chromium"
export HYPERFRAMES_BROWSER_PATH="$HOME/.local/bin/chromium"
```

## 2. Task → skill routing

Open the listed skill before starting that kind of work.

**Reference video → edit MY footage the same way** (the most requested job)
`RULES.md` then `workflows/reference-match/README.md` — the fixed 9-phase pipeline, one best skill
per job, machine gates. Effects: `workflows/reference-match/EFFECTS.md` (10 mandatory). Caption band:
`scripts/caption_placement.py`. Sound: `assets/sfx/` + `scripts/cue_sync.py`. Do not improvise the
order and do not skip a gate.

**Motion graphics, 3D scene, kinetic type — drawn in code**
`skills/raea/SKILL.md` (Render Anything: one `.tsx` scene → video, frame-deterministic) + its pages
`workflow.md`, `generate.md` and, for word-cut footage, `cut`. Install the engine with
`scripts/install-raea.sh`; if the release host is blocked, the skill still documents every command.
A raea render is an insert like any other: de-AI pass before it sits next to real footage.

**Generate a b-roll insert for MY raw footage (must not look AI-made)**
`workflows/b-roll-match/README.md` — brief from the raw footage, prompt with `ai-ad-prompt-guide`,
generate with `media-use` (or `capture-broll` for anything real), then the de-AI ffmpeg pass.
Check own + stock footage first; generating is the fallback.

**Ingest & research a video**
`reverse-any-video` · `reverse-engineer` · `rea-video` · `video-shotcraft` ·
`style-sampling` · `shot-composition` · `youtube-content` · `clipper` · `taste`

**Cut / assemble / edit**
`video-editing` · `ffmpeg-master` · `pro-editor` ·
`weftcut-mcp-editing` · `beat-sync-editing` · `talking-head-b-roll`

**Captions & transcripts**
`remotion-captions` · `whisper` · `video-editing` (word-timestamp workflow)

**Motion graphics & titles**
`hyperframes` · `hyperframes-cli` · `hyperframes-registry` · `media-use` ·
`kinetic-typography` · `lower-thirds` · `logo-animation` · `motion-background` ·
`animated-infographic` · `chart-animation` · `animation-principles` · `motion-art-direction` ·
`explainer-video` · `repo-launch-video` · `javascript-animation` (iArt motion-skills)

**Drop-in HyperFrames blocks (ready-made scenes)**
`canopy-part-title` · `code-slice-hero` · `cuboid-carousel` · `frost-sequence-camera-orbit` ·
`glass-shard-title` · `orbit-card` · `wireframe-portal-title`

**Remotion (React) pipeline**
`remotion-video` (iArt) · `remotion-to-hyperframes` · `remotion-captions` · `agent-wrapped`

**iArt packs — short-form, ads, ecommerce, YouTube**
`short-form-video` · `caption-animation` · `countdown-video` · `text-message-animation` ·
`audiogram` · `youtube-intro-outro` · `ad-creative-video` · `launch-video` ·
`testimonial-video` · `product-demo-video` · `promo-video` · `photo-slideshow`

**iArt packs — explainer variants, diagram, map, presentation**
`diagram-animation` · `isometric-animation` · `whiteboard-animation` · `wrapped-video` ·
`map-animation` · `presentation-video` · `generative-illustration` · `manim-video`

**iArt packs — web & WebGL animation** (also Design & graphics)
`gsap-web` · `lottie-animation` · `svg-animation` · `micro-interaction` ·
`page-transition-animation` · `60fps-animation` · `accessible-animation` · `ascii-animation` ·
`glassmorphism` · `threejs-animation` · `shader-glsl` · `particle-system`

**iArt packs — freelance, studio workflow & talking-head**
`creative-brief` · `motion-pricing` · `client-revisions` · `brand-motion-guidelines` ·
`video-delivery-specs` · `talking-head` · `after-effects`

**ContentSkills by Blotato — video production** (via its MCP service, §4b)
`make-video` · `edit-first-draft` · `capture-broll` · `apply-graphics` · `reaction-video` ·
`reverse-engineer` · `sound-design` · `quality-check` · `generate` (needs own kie.ai key)

**ContentSkills by Blotato — writing, brands & scheduling**
`brand-brief` · `content-coach` · `post-writer` · `post-grader` · `viral-hooks` ·
`repurpose` · `seo-agent` · `post-scheduler` · `personal-brand-os` · `setup`

**Colour & look**
`color-motion` · `taste` · `motion-art-direction` · `style-sampling`

**Sound**
`soundtrack-iart` · `media-use` · `whisper`

**Design & graphics**
`claude-design` · `popular-web-designs` · `baoyu-infographic` · `architecture-diagram` ·
`p5js` · `humanizer` · `manim-video` · `ascii-video` · `figma`

**Agent workflow (general)**
`systematic-debugging` · `test-driven-development` · `simplify-code` · `requesting-code-review` ·
`spike` · `dogfood` · `codebase-inspection` · `github` · `find-skills`
(plus the `autonomous-ai-agents` set: `claude-code`, `codex`, `computer-use`, `hermes-agent`)

**Docs & admin**
`pdf` · `microsoft-office` · `obsidian` · `maps` · `arxiv` · `weekly-review-planning` ·
`meeting-action-items` · `document-to-action-items` · `email-inbox-triage` · `himalaya` ·
`product-price-monitor` · `competitor-news-monitor` · `grounded-citations` · `blocked-page-recovery`

Full list with sources: `skills/INDEX.md`.

## 3. Canonical editing workflows

**Silence / dead-air removal**
```bash
ffmpeg -i in.mp4 -af "silenceremove=start_periods=1:start_silence=0.1:start_threshold=-50dB,\
areverse,silenceremove=start_periods=1:start_silence=0.1:start_threshold=-50dB,areverse" \
  -c:v copy -c:a aac out.mp4
```
For cut-on-the-timeline precision use the `video-editing` skill's transcript-timestamp method
(faster-whisper word timestamps → drop spans → concat with `filter_complex`).

**Vertical 9:16 reframe**
```bash
ffmpeg -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" \
  -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 128k -movflags +faststart out.mp4
```
Active-speaker crop → OpenMontage `auto_reframe` tool (see §4).

**Grade / look**
```bash
ffmpeg -i in.mp4 -vf "eq=saturation=1.12:contrast=1.05:gamma=1.02,unsharp=5:5:0.6" \
  -c:v libx264 -preset fast -crf 20 -c:a copy out.mp4
```
LUT workflow → `media-use` (ships LUTs in `skills/media-use/luts`).

**Burn captions**
```bash
ffmpeg -i in.mp4 -vf "subtitles=captions.srt:force_style='Fontname=Inter,Fontsize=18,\
Bold=1,Outline=1,Shadow=0,MarginV=60'" -c:v libx264 -preset fast -crf 20 -c:a copy out.mp4
```

**Export spec for this workspace** — 1080×1920 (or 1920×1080), 30 fps, `libx264 -preset fast`,
CRF 18–22, AAC 128–192 kbps, `-movflags +faststart`.

## 3b. Reference video → same-to-same edit (the standard pipeline)

When the person hands over a **reference video** plus **their own raw footage** and wants the raw
footage cut like the reference, follow `workflows/reference-match/README.md` — not free-form
editing. Six gates, one best skill per job:

| Phase | Job | Skill / tool | Gate |
|---|---|---|---|
| 0 | setup, 3 questions, rights | `scripts/bootstrap.sh --with-whisper` | G0 |
| 1 | measure the reference | `reference_match.py scan` + `npx hyperframes measure cuts` | G1 |
| 2 | read it: shots, grade, type, sound | `reverse-engineer` + `shot-composition` → `style-spec.json` | G2 |
| 3 | conform raw + word timestamps | `ffmpeg-master` + `video-editing` | G3 |
| 4 | map ref shots onto raw spans + plan effects/events/cues | `beat-sync-editing` + `pro-editor` → `edl.json`, `effects-plan.json`, `events.json`, `cues.json` | G4 `lint-edl` + `check-effects` |
| 5 | assemble | `ffmpeg-master` (`filter_complex`) | G5 `check` |
| 6 | look | `color-motion` + `taste` + `media-use` LUTs | G6 |
| 7 | type, captions, **10 effects** | `kinetic-typography` / `lower-thirds` / `remotion-captions` / `hyperframes` + `EFFECTS.md` | G7 `caption_placement.py` + `check-effects` |
| 8 | music, SFX, loudness (**library only**) | `assets/sfx/` + `soundtrack-iart` + `sound-design` | G8 `cue_sync.py` |
| 9 | QC + deliver | `reference_match.py check` + `visual_qa` + `video-delivery-specs` | G9 |
| — | missing insert with no real footage | `workflows/b-roll-match/README.md` (`ai-ad-prompt-guide` + `media-use` + de-AI pass) | strip test |

```bash
python3 workflows/reference-match/reference_match.py scan reference.mp4 -o ref/reference.scan.json
python3 workflows/reference-match/reference_match.py lint-edl edl.json --ref ref/reference.scan.json --check-files
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json final.mp4 --spec style-spec.json
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json          # all 10 effects
python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces work/faces.json
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30
```

Rule for this job: **reference supplies the form, the raw footage supplies the content.** Never copy
the reference's footage, music, logo or words, and never rebuild the reference itself — that is
`reverse-any-video`, and only when the reference *is* the deliverable.

## 3c. Generated b-roll that does not look AI-made

`ai-ad-prompt-guide` (MIT, creatify-ai) is installed for this: SLCT prompts, the 5 hallucination
rules, UGC/product formulas written to not look generated, the pass³ quality test, and model
guidance (Sora 2, Veo 3, Kling, Seedance, Nano Banana Pro). The workflow that surrounds it is
`workflows/b-roll-match/README.md`:

1. **Measure the raw footage** — resolution, exact fps, depth of field, key direction, colour,
   grain, shake → `broll-brief.json`. Copy its imperfections; "better looking" means "pasted in".
2. **Prompt with the raw's own camera** — device class, focal-length look, "phone camera quality,
   not cinematic"; image-to-video from a real frame (`--first-frame`; crop it to the target aspect first, `--aspect` is refused with it) beats text-to-video every time.
3. **De-AI pass with ffmpeg** — match fps (60 fps smoothness is the loudest tell), soften
   (`scale` 0.72 → back), micro-shake, `rgbashift` fringe, temporal grain, colour-match, encode
   like a camera. Recipe in the README §4.
4. **Gate: strip test** — 2 real clips + 1 generated, someone must fail to spot it. Then cut in via
   the reference-match EDL and re-run the match gate.

Never generate a face, a hand holding the product, a logo or on-screen text: those are the first
things a viewer catches. Real footage, `capture-broll`, or a graphic overlay instead.

**B-roll is always added** (HR-5): real footage first, then `capture-broll`, and only then generation
with the de-AI pass — in the reference's slots, so the rhythm does not move.

## 4. OpenMontage tools (after bootstrap)

```bash
cd OpenMontage
.venv/bin/python -c "from tools.tool_registry import registry; registry.discover(); \
import json; print(json.dumps(registry.provider_menu(), indent=2))"     # what can I use?
```

Zero-key tools that matter for editing: `scene_detect`, `video_analyzer`, `audio_probe`,
`audio_energy`, `auto_reframe`, `color_grade`, `audio_enhance`, `audio_mixer`, `video_compose`,
`subtitle_gen`, `remotion_caption_burn`, `hyperframes_compose`, `green_screen_composite`,
`frame_sampler`, `visual_qa`, `export_bundle`.

API-key tools (FAL, Pexels, ElevenLabs, OpenAI…) stay disabled until keys are put in
`OpenMontage/.env`. Never add keys without the user explicitly providing them.

## 4b. ContentSkills runtime (Blotato, optional)

The 19 ContentSkills skills (§2) are playbooks for the app in `contentskills/`
(gitignored upstream clone, like OpenMontage — not committed). Clone/restore it with
bootstrap, run its full setup only when you actually want the service:

```bash
./scripts/bootstrap.sh --with-contentskills   # clone + npm run setup (Node 22+, ffmpeg, uv)
cd contentskills && npm start                 # web UI at http://localhost:3000, MCP for agents
```

`make-video` and friends then drive it through `contentskills_*` MCP tools (local or
hosted service). Prerequisites/caveats from upstream: `generate` needs your own paid
kie.ai key on your own machine; `post-scheduler` needs a
Blotato account and connected platform accounts. Upstream-root paths the skills mention
(`pipeline/…`, `library/…`) live in that clone; `settings/user.json` and `style/profile.json`
are generated per user by the app, not install assets.

## 5. Remotion / HyperFrames renders

```bash
cd OpenMontage/remotion-composer
npx remotion render src/index.tsx <Composition> out.mp4 \
  --browser-executable="$HOME/.local/bin/chromium" --codec h264
npx hyperframes doctor     # HyperFrames runtime health
```

## 6. Verify the install

```bash
ffmpeg -version | head -n1; ffprobe -version | head -n1
"$HOME/.local/bin/chromium" --version
python3 workflows/reference-match/reference_match.py selftest     # all gates work
python3 workflows/reference-match/scripts/caption_placement.py selftest
python3 workflows/reference-match/scripts/cue_sync.py selftest
skills ls | head -n3          # must list 139 project skills, no SKIP warnings
ls -d skills/*/ | wc -l       # 139
```

## 6b. ECC reliability layer (`ecc/`)

Adapted from `affaan-m/ECC` (MIT) so the agent follows the same quality process every
session. Entry point: `ecc/README.md`; rules bridge: `ecc/rules/video-editing.md`
(`RULES.md` HR-1 … HR-9 always wins). ECC hooks do not auto-run in Arena — the commands
below are the manual equivalents declared in `ecc/hooks/hooks.json`.

```bash
python3 ecc/scripts/session-start.py                    # FIRST action of every new chat, before ANY command:
                                                        # prints MEMORY.md (permanent ledger) + sessions + instincts
python3 ecc/scripts/session-start.py --full             # deep read (no caps)
bash ecc/scripts/instincts status                        # recall learned instincts (9 project instincts)
bash ecc/scripts/security-scan.sh                        # before commit (file:line only, redacted)
bash ecc/scripts/verify-export.sh --all                  # before delivery (HR gates + loudness + recipes)
python3 ecc/scripts/session-end.py --summary "..."       # session end: persist learning
```

| Need | Piece |
|---|---|
| Fewer mistakes | `ecc/skills/verification-loop/SKILL.md` + `ecc/scripts/verify-export.sh` |
| Evals / pass-fail criteria | `ecc/skills/eval-harness/SKILL.md` + `ecc/evals/` |
| Memory | `ecc/skills/continuous-learning/SKILL.md`, `ecc/memory/` (instincts + sessions) |
| Consistency | `ecc/rules/common/` (10 files) + `ecc/rules/video-editing.md` |
| Delegation | `ecc/agents/` (72 playbooks) + `ecc/agents/README.md` routing |
| Context management | `ecc/skills/strategic-compact/SKILL.md` |
| Security | `ecc/skills/security-review/SKILL.md`, `ecc/skills/security-scan/SKILL.md` (AgentShield) |

## 7. Android / mobile fallback

On the phone (Termux) skip the bootstrap and use the original mobile rules:
`pkg install ffmpeg yt-dlp -y`, `pip install -U faster-whisper` (**tiny/base model only**),
`npm i -g hyperframes`, render 1080p @ 30 fps with `libx264 -preset fast`.

## 8. Known gaps

These three were requested but have **no public source** — do not pretend they exist:
`talking-head-pro-editor`, `vertical-reel-editing`, `automated-ai-video-pipeline`.
Closest installed equivalents: `talking-head-b-roll` + `pro-editor` + `video-editing`;
`clipper` + `shot-composition`; OpenMontage `pipeline_defs/` + `video_compose`.

`weftcut-mcp-editing` needs the WeftCut desktop app; `mcp-for-blender` needs Blender + its MCP
server; `figma` needs a Figma token. Those cannot run in this sandbox.
