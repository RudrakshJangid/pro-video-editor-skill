# Pro Video Editor — Hermes context

Hermes: this repo is a **skill library + video-editing toolchain**, not an app to build.
Working rule: **route to a skill, read its `SKILL.md`, then do the work.**

Works the same on any Hermes provider — including **DeepSeek** (`provider: deepseek`,
`DEEPSEEK_API_KEY`), Claude, GPT, Gemini, or a local model. Nothing here depends on a
specific model.

## 1. Layout

| Path | What it is |
|---|---|
| `skills/` | 156 skills, one folder each: `skills/<name>/SKILL.md` (+ assets, `references/`, `templates/`). Plain Agent Skills format — identical to what Hermes scans in `$HERMES_HOME/skills/`. |
| `skills/INDEX.md` | Provenance: every skill, upstream repo, upstream path. |
| `SKILL.md` | The full workspace router (task → skills table, ffmpeg recipes, OpenMontage, verification). Read it when the request is a real editing job. |
| `scripts/hermes-sync.sh` | Installs these skills into Hermes' skill dir (link or copy). |
| `scripts/hermes-deepseek.sh` | One command: Hermes Agent → DeepSeek provider + key + core skill set. |
| `scripts/bootstrap.sh` | Fresh-sandbox toolchain: ffmpeg, ffprobe, Chromium, skills CLI, OpenMontage. |
| `OpenMontage/`, `contentskills/` | Gitignored runtimes cloned by bootstrap (166 tools / Blotato app). Not committed. |

## 2. Install these skills into Hermes (once per machine)

```bash
./scripts/hermes-sync.sh              # symlink 154 loadable skills into ~/.hermes/skills
./scripts/hermes-sync.sh --copy       # copy instead (no symlink support / Windows)
./scripts/hermes-sync.sh --preset core  # curated 25 video skills only
./scripts/hermes-sync.sh --check      # verify, install nothing
./scripts/hermes-sync.sh --uninstall  # clean removal (manifest-based)
```

- `HERMES_HOME` is respected (`HERMES_HOME=/path/to/profile ./scripts/hermes-sync.sh`),
  so per-profile installs work.
- Symlinks mean `git pull` updates the skills instantly — no re-install.
- 154 of 156 are linked: `lower-thirds-tiktok` and `soundtrack-iart` declare the same
  frontmatter `name:` as `lower-thirds` / `soundtrack` (deprecated variants), so they are
  skipped to avoid shadowing. `--all` installs all 156 anyway.
- A few folders declare an upstream `name:` that differs from the folder
  (`remotion` → `remotion-best-practices`, `video-editing` → `video-editing-skill`,
  `reference-style-analysis` → `filmcraft-reference-style-analysis`,
  `weftcut-mcp-editing` → `weftcut-mcp`). **Hermes lists them under the declared name.**

After installing: `hermes skills list` (or `/reload-skills` inside a session).

## 2b. Hermes Agent running on DeepSeek (one command)

```bash
export DEEPSEEK_API_KEY=...            # https://platform.deepseek.com/api_keys
./scripts/hermes-deepseek.sh           # provider + key + core skills
./scripts/hermes-deepseek.sh --check   # report only
./scripts/hermes-deepseek.sh --dry-run # show the commands
./scripts/hermes-deepseek.sh --model deepseek-reasoner --full   # other model, all 154 skills
```

It runs `hermes config set model.provider deepseek`, `model.default deepseek-chat`,
`model.context_length 65536`, `compression.enabled true`, writes `DEEPSEEK_API_KEY` into
`$HERMES_HOME/.env` with `chmod 600` (never echoed, never committed, never on a command
line), then links the **core** 25 skills. Verify with `hermes doctor`, `hermes status --full`.

Manual equivalent:

```bash
hermes setup                            # or: hermes model  → provider "deepseek"
hermes config set model.provider deepseek
hermes config set model.default deepseek-chat
echo 'DEEPSEEK_API_KEY=...' >> ~/.hermes/.env && chmod 600 ~/.hermes/.env
hermes doctor
```

DeepSeek is a **64k-context** window: keep `compression.enabled: true`, prefer
`./scripts/hermes-sync.sh --preset core` (25 skills) over all 154, and preload only what a
task needs with `hermes -s <skill>`. Skill bodies are read from disk on demand, so a big
library does not by itself eat the window. Optional safety net: `hermes fallback add openrouter`.

## 3. Using them in a session

```bash
hermes -s ffmpeg-cli,video-editing "cut 0:12–0:31 out of clip.mp4 and add captions"
hermes --skills hyperframes            # repeatable / comma-separated
```

Inside a session: `/skills` (search/manage), `/bundles`, `/reload-skills`.

Skills are discovered from their `description:` frontmatter and only their **body** is
loaded when relevant — installing all 154 does not flood the context. On a small-context
model (DeepSeek 64k), prefer `--preset core` and/or preload 1–3 skills with `-s`.

## 4. Routing (short version)

- **Ingest / analyse a video** → `reverse-any-video`, `reference-style-analysis`, `clipper`, `video-shotcraft`
- **Cut, assemble, trim, silence removal** → `video-editing`, `ffmpeg-cli`, `ffmpeg-master`, `ffmpeg-video-editing`, `beat-sync-editing`
- **Captions / transcripts** → `whisper`, `remotion-captions`, `video-editing`
- **Titles, motion graphics, hyperframes** → `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `kinetic-typography`, `lower-thirds`, `media-use`
- **Remotion / React renders** → `remotion`, `remotion-render`, `remotion-to-hyperframes`
- **Short-form / ads / explainers** → `short-form-video`, `caption-animation`, `promo-video`, `testimonial-video`, `explainer-video`, `map-animation`, `diagram-animation`
- **Colour, sound, delivery** → `color-motion`, `soundtrack`, `sound-design`, `video-delivery-specs`, `quality-check`
- **Design / docs / admin** → `claude-design`, `figma`, `pdf`, `obsidian`, `humanizer`, `grounded-citations`
- **Agent workflow** → `hermes-agent` (this file's subject), `claude-code`, `codex`, `find-skills`, `systematic-debugging`

Full table (task → many skills): `SKILL.md` §2. Full provenance: `skills/INDEX.md`.

## 5. Hard rules

1. **Open the skill before claiming behaviour.** A skill is instructions, not a binary.
   Never say a skill does something its `SKILL.md` does not describe.
2. **Run `./scripts/bootstrap.sh --check` before any render.** `ffmpeg`, `ffprobe`,
   Chromium and the OpenMontage venv do not survive new sandboxes.
   Install with `./scripts/bootstrap.sh` (~3 min); add `--with-whisper` for captions.
3. Export before Remotion/HyperFrames renders:
   `REMOTION_BROWSER_EXECUTABLE=$HOME/.local/bin/chromium`,
   `HYPERFRAMES_BROWSER_PATH=$HOME/.local/bin/chromium`.
4. **Never add API keys** to `OpenMontage/.env` or `~/.hermes/.env` unless the user
   supplied them. Keyless tools work: `scene_detect`, `auto_reframe`, `color_grade`,
   `audio_enhance`, `video_compose`, `subtitle_gen`, `visual_qa`, `frame_sampler`.
5. Export spec: 1080×1920 or 1920×1080, 30 fps, `libx264 -preset fast`, CRF 18–22,
   AAC 128–192 kbps, `-movflags +faststart`.
6. Skills that cannot run here: `weftcut-mcp-editing` (needs WeftCut desktop app),
   `mcp-for-blender` (Blender + MCP), `figma` (token). Say so instead of pretending.
7. Three requested skills have **no public source** and do not exist:
   `talking-head-pro-editor`, `vertical-reel-editing`, `automated-ai-video-pipeline`.
   Closest: `talking-head-b-roll` + `pro-editor` + `video-editing`; `clipper`;
   OpenMontage `pipeline_defs/` + `video_compose`.
