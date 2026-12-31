---
name: pro-video-editor
description: Complete pro video-editing workspace. 188 agent skills (FFmpeg, HyperFrames, Remotion, iArt motion-skills + all 19 iArt packs, Blotato ContentSkills, OpenVibeCut motion, video reverse-engineering, plus fast/quality-gated editing, render optimisation, QA gates, fast debugging and alternative-solution skills), the OpenMontage toolchain (166 tools), and a one-command bootstrap. Use whenever the user asks to edit, cut, trim, caption, reframe, grade, transcribe, compose, or repurpose video.
---

# Pro Video Editor — workspace entry point

Everything needed to edit video is in this repo and is committed to git, so it survives
new chats and new sandboxes. **Read this file first**, then open the specific skill's
`SKILL.md` before doing the work.

## 0. What is here

| Path | What it is |
|---|---|
| `skills/` | **188 agent skills**, one folder each (`SKILL.md` + assets), incl. the 10 iArt `motion-skills` core skills, all 57 skills from iArt's 19 packs, Blotato ContentSkills' 24 skills, and the 2026-12-31 fast-editing / quality-gate / debugging / alternative-solutions batch. This is the main asset. |
| `skills/INDEX.md` | Provenance table: every skill, its source repo and upstream path. |
| `scripts/bootstrap.sh` | Restores ffmpeg, ffprobe, Chromium, skills CLI, OpenMontage in a fresh sandbox. |
| `OpenMontage/` | The tool runtime (166 tools, 36 usable with zero API keys). Gitignored, cloned by bootstrap. |
| `contentskills/` | Blotato ContentSkills app runtime (the service its 24 skills drive via MCP). Gitignored, cloned by bootstrap; `--with-contentskills` runs its full setup. |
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
```

After any render, export the browser paths (Remotion + HyperFrames need them):

```bash
export REMOTION_BROWSER_EXECUTABLE="$HOME/.local/bin/chromium"
export HYPERFRAMES_BROWSER_PATH="$HOME/.local/bin/chromium"
```

## 2. Task → skill routing

Open the listed skill before starting that kind of work.

**Ultra-fast editing without quality loss — START HERE when speed matters**
`fast-quality-edit` · `render-optimisation` · `video-studio` · `cut-silences` ·
`cut-mistakes` · `edit-video` · `short-form-edit` · `local-video-toolkit` ·
`local-subtitle-editor` · `video-recap` · `video-reference` · `creator-meme-audio`

**Quality gates (never ship a bad edit)**
`banding-check` · `frame-rate-interpolation` · `poster-frame` · `reading-time-gate` ·
`voice-cut-check` · `verification-before-completion` · `character-animation-qa` ·
`quality-check` · `real-sfx`

**Advanced shot craft & motion**
`video-shotcraft-pro` (124 shot cards + workbench + JianYing export) · `hyperframes-video-beats` ·
`style-library` · `motion-showreel` · `video-storytelling` · `hyperframes-to-after-effects`

**Fast bug finding & alternative solutions**
`debug` · `bug-solver-pro` · `dispatching-parallel-agents` · `systematic-debugging` ·
`brainstorming` · `six-hats` · `discuss` · `find-skills`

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

**Fast lane (measure → single-pass edit → quality gates)**
Open `skills/fast-quality-edit/SKILL.md` first. Probe once, use `cut-silences` /
`cut-mistakes` EDLs for talking-head cuts, `render-optimisation` to predict and benchmark
slow renders, then run the mandatory gates (`voice-cut-check`, `reading-time-gate`,
`banding-check`, `frame-rate-interpolation`, `poster-frame`, `video_ops.py qc`, sampled-frame
inspection) before calling the edit done. Never ship a draft or an untested speed-up.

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

## 4c. Permanent skill registry (discovery from anywhere)

`scripts/sync-skills.sh` registers all 188 skills in `~/.config/skills/registry.json`
(name + absolute path + description), so they stay discoverable from any directory and
across restarts. It is idempotent and runs automatically at the end of
`scripts/bootstrap.sh`.

```bash
scripts/sync-skills.sh            # register now
scripts/sync-skills.sh --verify   # check only
python3 -c 'import json;print(json.load(open("/home/user/.config/skills/registry.json"))["count"])'
```

The skills are committed to git, so on any other machine: clone the repo, then run
`./scripts/bootstrap.sh` — tools + registry + OpenMontage all restored.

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
skills ls | head -n3          # must list 188 project skills, no SKIP warnings
ls -d skills/*/ | wc -l       # 188
scripts/sync-skills.sh --verify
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
