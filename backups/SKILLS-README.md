# pro-video-editor-skill — Skills Backup (2026-12-31)

**188 agent skills** vendored into `skills/`, committed to git and mirrored to the
branch `arena/37746b09-pro-video-editor-skill`.

## Restore on any machine

```bash
git clone https://github.com/RudrakshJangid/pro-video-editor-skill.git
cd pro-video-editor-skill
./scripts/bootstrap.sh          # ffmpeg/ffprobe/chromium + skills CLI + OpenMontage
scripts/sync-skills.sh          # register all skills in ~/.config/skills/registry.json
```

Or, without git, from the Drive backup:

```bash
tar xzf pro-video-editor-skills-backup-2026-12-31.tar.gz -C skills
scripts/sync-skills.sh
```

## Backups

| Artifact | Where | Size |
|---|---|---|
| `skills-backup-2026-12-31.tar.gz` | Drive: [download](https://drive.google.com/uc?id=1K6dA9KmpyyccvQv41WQYSAlGxDT5e6-N&export=download) · id `1K6dA9KmpyyccvQv41WQYSAlGxDT5e6-N` | 24 MB |
| Same archive | workspace `backups/skills-2026-12-31.tar.gz` | 24 MB |
| sha256 | `f599c9e674d74f2dc731888d14f37b9827f5ed42d3014a3bb3959ad1f8ab2c22` | — |
| Git | `origin/arena/37746b09-pro-video-editor-skill` @ `e5b6ce9` | — |

## The 32 skills added this session

**Fast lane (speed without quality loss)**
`fast-quality-edit` (orchestrator), `video-studio`, `render-optimisation`, `cut-silences`,
`cut-mistakes`, `edit-video`, `short-form-edit`, `local-video-toolkit`,
`local-subtitle-editor`, `video-recap`, `video-reference`, `creator-meme-audio`

**Quality gates**
`banding-check`, `frame-rate-interpolation`, `poster-frame`, `reading-time-gate`,
`voice-cut-check`, `verification-before-completion`, `real-sfx`, `character-animation-qa`

**Advanced shot craft**
`video-shotcraft-pro`, `hyperframes-video-beats`, `style-library`, `motion-showreel`,
`video-storytelling`, `hyperframes-to-after-effects`

**Debugging**
`debug`, `bug-solver-pro`, `dispatching-parallel-agents`

**Alternative solutions**
`brainstorming`, `six-hats`, `discuss`

Full provenance table: `skills/INDEX.md` (section 8).

## Mandatory rule when speed is requested

Open `skills/fast-quality-edit/SKILL.md` first. Probe once → single-pass edit → run the
gates (`voice-cut-check`, `reading-time-gate`, `banding-check`,
`frame-rate-interpolation`, `poster-frame`, `video_ops.py qc`, sampled-frame inspection)
before calling anything done. Never ship a draft and never claim an unmeasured speed-up.

## Known gaps

`talking-head-pro-editor`, `vertical-reel-editing`, `automated-ai-video-pipeline` have no
public source. `weftcut-mcp-editing` needs the WeftCut desktop app, `mcp-for-blender` needs
Blender, `figma` needs a Figma token — none can run in a bare sandbox.
