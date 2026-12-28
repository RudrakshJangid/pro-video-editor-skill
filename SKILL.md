---
name: pro-video-editor
description: Complete pro video-editing workspace. 156 agent skills (FFmpeg, HyperFrames, Remotion, iArt motion-skills + all 19 iArt packs, Blotato ContentSkills, OpenVibeCut motion, video reverse-engineering), the OpenMontage toolchain (166 tools), the full Lemo-Opuscar code-rendered film library (99 styles), and a one-command bootstrap. Use whenever the user asks to edit, cut, trim, caption, reframe, grade, transcribe, compose, or repurpose video — or to make a film entirely in code in a named style.
---

# Pro Video Editor — workspace entry point

Everything needed to edit video is in this repo and is committed to git, so it survives
new chats and new sandboxes. **Read this file first**, then open the specific skill's
`SKILL.md` before doing the work.

## 0. What is here

| Path | What it is |
|---|---|
| `skills/` | **156 agent skills**, one folder each (`SKILL.md` + assets), incl. the 10 iArt `motion-skills` core skills, all 57 skills from iArt's 19 packs, and Blotato ContentSkills' 24 skills. This is the main asset. |
| `skills/INDEX.md` | Provenance table: every skill, its source repo and upstream path. |
| `scripts/bootstrap.sh` | Restores ffmpeg, ffprobe, Chromium, skills CLI, OpenMontage in a fresh sandbox. |
| `OpenMontage/` | The tool runtime (166 tools, 36 usable with zero API keys). Gitignored, cloned by bootstrap. |
| `contentskills/` | Blotato ContentSkills app runtime (the service its 24 skills drive via MCP). Gitignored, cloned by bootstrap; `--with-contentskills` runs its full setup. |
| `lemo-opuscar/` | **Lemo-Opuscar library, vendored in full** (`lemomo-ai/lemo-opuscar` @ `439b98a`, all 3,950 tracked files byte-identical — no sparse checkout, nothing skipped): `AGENTS.md`/`DIRECTOR.md`/`TECHNIQUE.md`/`MY-STYLES.md` guides, `styles/` (99 styles + `_template`, each `STYLE.md` + `style.json` + `poster.jpg` + a complete code demo), `core/` (render/TTS/audio/image tools), `tools/`, `plugin/`, `styleboard/`, `docs/`. Its skill entry point is `skills/lemo-opuscar/` (upstream plugin skill, byte-identical). Only runtime installs (`node_modules/`, `.venv/`) and release asset packs are not committed — restored by its `setup.sh deps` / `tools/fetch.sh` (§4c). |
| `.agents/skills` | Symlink to `skills/` so the `skills` CLI can list/update everything. |
| `SKILL.md` | This file. |

Rule: a skill is instructions, not a binary. **Open `skills/<name>/SKILL.md` and follow it.**
Never claim a skill does something it does not describe.

## 1. Fresh sandbox — do this first

`ffmpeg`, `ffprobe`, Chromium and the Python venv do **not** survive between sandboxes.

```bash
./scripts/bootstrap.sh                 # tools + OpenMontage (~3 min)
./scripts/bootstrap.sh --check         # verify only, installs nothing
./scripts/bootstrap.sh --with-whisper  # + faster-whisper (transcripts / auto captions)
./scripts/bootstrap.sh --with-contentskills  # + ContentSkills full setup (Node 22+, ffmpeg, uv; ~1–2.5 GB)
./scripts/bootstrap.sh --with-lemo     # + Lemo-Opuscar deps, all tiers, + voice/HDRI/instrument packs (a few GB)
```

The Lemo-Opuscar library (§0, §4c) is committed, so a fresh clone already has it;
`--with-lemo` only installs its runtime deps and downloads its release packs.

After any render, export the browser paths (Remotion + HyperFrames need them):

```bash
export REMOTION_BROWSER_EXECUTABLE="$HOME/.local/bin/chromium"
export HYPERFRAMES_BROWSER_PATH="$HOME/.local/bin/chromium"
```

## 2. Task → skill routing

Open the listed skill before starting that kind of work.

**Ingest & research a video**
`reference-style-analysis` · `reverse-any-video` · `rea-video` · `video-shotcraft` ·
`style-sampling` · `shot-composition` · `youtube-content` · `clipper` · `taste`

**Cut / assemble / edit**
`video-editing` · `ffmpeg-cli` · `ffmpeg-master` · `ffmpeg-video-editing` · `pro-editor` ·
`weftcut-mcp-editing` · `beat-sync-editing` · `talking-head-b-roll`

**Captions & transcripts**
`remotion-captions` · `whisper` · `video-editing` (word-timestamp workflow)

**Motion graphics & titles**
`hyperframes` · `hyperframes-cli` · `hyperframes-registry` · `media-use` ·
`kinetic-typography` · `lower-thirds` · `lower-thirds-tiktok` (deprecated TikTok variant folder) · `logo-animation` · `motion-background` ·
`animated-infographic` · `chart-animation` · `animation-principles` · `motion-art-direction` ·
`explainer-video` · `repo-launch-video` · `javascript-animation` (iArt motion-skills)

**Code-rendered film in a named style (Lemo-Opuscar, §4c)**
`lemo-opuscar` — direct and produce a short film entirely in code (no ComfyUI, no
video generation) in one of 99 styles (impasto oil painting, ukiyo-e, shadow
puppetry, satellite briefing, exploded teardown, …), or help the user pick/create
a style. Read `skills/lemo-opuscar/SKILL.md`, then `lemo-opuscar/AGENTS.md`. This
is for making a new film in a style — not for trimming/editing an existing video.

**Drop-in HyperFrames blocks (ready-made scenes)**
`canopy-part-title` · `code-slice-hero` · `cuboid-carousel` · `frost-sequence-camera-orbit` ·
`glass-shard-title` · `orbit-card` · `wireframe-portal-title`

**Remotion (React) pipeline**
`remotion` · `remotion-video` (iArt) · `remotion-to-hyperframes` · `remotion-captions` · `remotion-render` · `agent-wrapped`

**iArt packs — short-form, ads, ecommerce, YouTube**
`short-form-video` · `caption-animation` · `countdown-video` · `text-message-animation` ·
`audiogram` · `youtube-intro-outro` · `ad-creative-video` · `launch-video` ·
`testimonial-video` · `product-demo-video` · `promo-video` · `photo-slideshow`

**iArt packs — explainer variants, diagram, map, presentation**
`diagram-animation` · `isometric-animation` · `whiteboard-animation` · `wrapped-video` ·
`map-animation` · `presentation-video` · `generative-illustration` · `manim` (iArt; cf. `manim-video`)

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

**ContentSkills by Blotato — writing, brands, scheduling & automation**
`brand-brief` · `content-coach` · `post-writer` · `post-grader` · `viral-hooks` ·
`repurpose` · `seo-agent` · `post-scheduler` · `personal-brand-os` · `setup` ·
`automate-youtube` · `automate-instagram` · `automate-facebook` · `automate-twitter` · `automate-linkedin`

**Colour & look**
`color-motion` · `taste` · `motion-art-direction` · `style-sampling`

**Sound**
`soundtrack` · `soundtrack-iart` (iArt folder variant, adds AI-music refs) · `media-use` · `whisper`

**Design & graphics**
`claude-design` · `popular-web-designs` · `baoyu-infographic` · `architecture-diagram` ·
`p5js` · `humanizer` · `manim-video` · `ascii-video` · `lemo-opuscar` · `figma`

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

The 24 ContentSkills skills (§2) are playbooks for the app in `contentskills/`
(gitignored upstream clone, like OpenMontage — not committed). Clone/restore it with
bootstrap, run its full setup only when you actually want the service:

```bash
./scripts/bootstrap.sh --with-contentskills   # clone + npm run setup (Node 22+, ffmpeg, uv)
cd contentskills && npm start                 # web UI at http://localhost:3000, MCP for agents
```

`make-video` and friends then drive it through `contentskills_*` MCP tools (local or
hosted service). Prerequisites/caveats from upstream: `generate` needs your own paid
kie.ai key on your own machine; `post-scheduler` and the `automate-*` skills need a
Blotato account and connected platform accounts. Upstream-root paths the skills mention
(`pipeline/…`, `library/…`) live in that clone; `settings/user.json` and `style/profile.json`
are generated per user by the app, not install assets.

## 4c. Lemo-Opuscar library (committed in full — `lemo-opuscar/`, §0)

The `lemo-opuscar` skill (`skills/lemo-opuscar/SKILL.md`, upstream plugin skill
byte-identical) drives the library vendored at `lemo-opuscar/` — **all 3,950 tracked
upstream files** (`lemomo-ai/lemo-opuscar` @ `439b98a`), demos, posters, stills,
fonts, styleboard and docs included; no sparse checkout. Provenance and the
byte-identity check: `skills/INDEX.md` §1f. Runtime deps and asset packs are the
only things not in git (upstream keeps them out too) and restore in minutes:

```bash
export LEMO_OPUSCAR_HOME="$PWD/lemo-opuscar"       # $LIB — REQUIRED in this repo (see note below)
cd lemo-opuscar
sh plugin/skills/lemo-opuscar/scripts/setup.sh    # prints LIB=<this folder>; lists missing system tools
sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice music   # npm + headless Chromium + .venv, all tiers (+ Kokoro voice model)
sh tools/fetch.sh hdri && sh tools/fetch.sh instruments all       # HDRI + all 5 instrument libraries (release packs)
node core/render/still.mjs styles/watercolor/demo 1.5             # smoke test: renders a review still
```

Note: upstream's `setup.sh` detects "the clone we are standing in" via
`git rev-parse --show-toplevel` — in this repo that resolves to the workspace root,
not to `lemo-opuscar/`, so without `LEMO_OPUSCAR_HOME` it would fetch a fresh
*sparse* copy to `~/lemo-opuscar`. The export above pins it to the vendored library;
`./scripts/bootstrap.sh --with-lemo` runs the `deps` + `fetch.sh` lines for you.
If Playwright's browser download is unreachable, point `PLAYWRIGHT_CHROME` at any
local Chromium (e.g. the `@sparticuz/chromium` one bootstrap installs) — the render
tools honour it (`core/render/browser.mjs`). In the sandbox where this was verified,
all tiers and packs are installed (the release packs from their original sources —
see `skills/INDEX.md` §1f for provenance and the documented substitutes), the
Whisper ASR model is installed offline, and Chromium sits at Playwright's default
cache paths (launches with no env vars); on a normal network the `fetch.sh`
commands above restore the exact upstream pack files byte-for-byte.

Workflow: follow `lemo-opuscar/AGENTS.md` (`Start` → style → one round of questions
→ `TREATMENT.md` → produce → deliver per `DIRECTOR.md` §11; building detail in
`TECHNIQUE.md`, tool commands in `core/README.md`). Never edit `core/` or `styles/`
for a user's film — work in the project folder. Needs Node 20+, ffmpeg 7+ and
Python 3.11+ (voice tier: 3.11–3.13); on a GPU-less VM use `LEMO_ANGLE=swiftshader`.
Styles marked ✦ (`text-flash-cuts`, `comic-history`, `manga-panels`) additionally
need an image generator the user provides (`python3 core/image/gen_image.py --check`).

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
skills ls | head -n3          # must list 156 project skills, no SKIP warnings
ls -d skills/*/ | wc -l       # 156
ls lemo-opuscar/styles/*/STYLE.md | wc -l   # 100 (99 styles + _template)
LEMO_OPUSCAR_HOME="$PWD/lemo-opuscar" sh lemo-opuscar/plugin/skills/lemo-opuscar/scripts/setup.sh | tail -n1   # LIB=<repo>/lemo-opuscar
```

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

Lemo-Opuscar's ✦ styles need the user's own image generator (Codex CLI signed in, or
another image tool); its 3D/WebGL styles need a GPU to render at speed
(`LEMO_ANGLE=swiftshader` works on GPU-less VMs, slowly). Its Kokoro voice model and
instrument libraries are release packs fetched by `tools/fetch.sh`, not git content.
