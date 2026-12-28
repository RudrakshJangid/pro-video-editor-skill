---
name: pro-video-editor
description: Complete pro video-editing workspace. 87 agent skills (FFmpeg, HyperFrames, Remotion, OpenVibeCut motion, video reverse-engineering), the OpenMontage toolchain (166 tools), and a one-command bootstrap. Use whenever the user asks to edit, cut, trim, caption, reframe, grade, transcribe, compose, or repurpose video.
---

# Pro Video Editor — workspace entry point

Everything needed to edit video is in this repo and is committed to git, so it survives
new chats and new sandboxes. **Read this file first**, then open the specific skill's
`SKILL.md` before doing the work.

## 0. What is here

| Path | What it is |
|---|---|
| `skills/` | **87 agent skills**, one folder each (`SKILL.md` + assets). This is the main asset. |
| `skills/INDEX.md` | Provenance table: every skill, its source repo and upstream path. |
| `scripts/bootstrap.sh` | Restores ffmpeg, ffprobe, Chromium, skills CLI, OpenMontage in a fresh sandbox. |
| `OpenMontage/` | The tool runtime (166 tools, 36 usable with zero API keys). Gitignored, cloned by bootstrap. |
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
```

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
`kinetic-typography` · `lower-thirds` · `logo-animation` · `motion-background` ·
`animated-infographic` · `chart-animation` · `animation-principles` · `motion-art-direction`

**Drop-in HyperFrames blocks (ready-made scenes)**
`canopy-part-title` · `code-slice-hero` · `cuboid-carousel` · `frost-sequence-camera-orbit` ·
`glass-shard-title` · `orbit-card` · `wireframe-portal-title`

**Remotion (React) pipeline**
`remotion` · `remotion-to-hyperframes` · `remotion-captions` · `remotion-render` · `agent-wrapped`

**Colour & look**
`color-motion` · `taste` · `motion-art-direction` · `style-sampling`

**Sound**
`soundtrack` · `media-use` · `whisper`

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
skills ls | head -n3          # must list 87 project skills, no SKIP warnings
ls -d skills/*/ | wc -l       # 87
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
