# Installed Agent Skills

Agent skills installed in this workspace. Every folder under `skills/` is a self-contained
Agent Skill (`SKILL.md` + assets) and is committed to git, so it persists across sessions.

**Total: 87 skills.**

## 1. Vercel Labs (installed first, 2026-12-28)

- Skill `skills/find-skills` — canonical copy of [vercel-labs/skills](https://github.com/vercel-labs/skills)
  (`skills/find-skills`). Replaced the earlier third-party mirror copy of the same skill.
- CLI `skills` v1.12.2 installed globally from npm (`/usr/local/bin/skills`).
  Commands: `skills add <owner/repo> --skill <name>`, `skills find`, `skills use <owner/repo>@<skill>`.

## 1b. Requested video-editing batch (2026-12-28)

You asked for these 13 — 8 were already installed and were **skipped**, 1 was newly installed,
3 have no public source:

| # | Requested | Status |
|---|---|---|
| 1 | `reference-style-analysis` | already installed — skipped |
| 2 | `style-sampling` | already installed — skipped |
| 3 | `reverse-any-video` | already installed — skipped |
| 4 | `rea-video` | **newly installed** (`majiayu000/claude-skill-registry-data` / `productivity/rea-video`) |
| 5 | `vertical-reel-editing` | not found publicly |
| 6 | `pro-editor` | already installed — skipped |
| 7 | `video-editing` | already installed — skipped |
| 8 | `ffmpeg-cli` | already installed — skipped |
| 9 | `ffmpeg-master` | already installed — skipped |
| 10 | `weftcut-mcp-editing` | already installed — skipped |
| 11 | `talking-head-pro-editor` | not found publicly |
| 12 | `video/video-shotcraft` | already installed as `video-shotcraft` — skipped |
| 13 | `automated-ai-video-pipeline` | not found publicly |

## 2. Important additions — video production (17)

| Skill | Source |
|---|---|
| `clipper` | manoswe/OpenVibeCut |
| `taste` | manoswe/OpenVibeCut |
| `beat-sync-editing` | manoswe/OpenVibeCut |
| `kinetic-typography` | manoswe/OpenVibeCut |
| `lower-thirds` | manoswe/OpenVibeCut |
| `shot-composition` | manoswe/OpenVibeCut |
| `soundtrack` | manoswe/OpenVibeCut |
| `talking-head-b-roll` | manoswe/OpenVibeCut |
| `motion-art-direction` | manoswe/OpenVibeCut |
| `color-motion` | manoswe/OpenVibeCut |
| `chart-animation` | manoswe/OpenVibeCut |
| `animation-principles` | manoswe/OpenVibeCut |
| `logo-animation` | manoswe/OpenVibeCut |
| `motion-background` | manoswe/OpenVibeCut |
| `animated-infographic` | manoswe/OpenVibeCut |
| `remotion-captions` | saixsanthosh/codex_skills |
| `remotion-render` | saixsanthosh/codex_skills |

## 3. Hermes Agent set (69)

| Skill | Source repo | Upstream path |
|---|---|---|
| `agent-wrapped` | heygen-com/hyperframes | `skills/community/agent-wrapped` |
| `architecture-diagram` | hadooyy/hadooyy-cli | `skills/creative/architecture-diagram` |
| `arxiv` | hadooyy/hadooyy-cli | `skills/research/arxiv` |
| `ascii-video` | hadooyy/hadooyy-cli | `skills/creative/ascii-video` |
| `baoyu-infographic` | hadooyy/hadooyy-cli | `skills/creative/baoyu-infographic` |
| `blocked-page-recovery` | hadooyy/hadooyy-cli | `skills/web/blocked-page-recovery` |
| `canopy-part-title` | heygen-com/hyperframes | `registry/blocks/canopy-part-title` |
| `claude-code` | hadooyy/hadooyy-cli | `skills/autonomous-ai-agents/claude-code` |
| `claude-design` | hadooyy/hadooyy-cli | `skills/creative/claude-design` |
| `code-slice-hero` | heygen-com/hyperframes | `registry/blocks/code-slice-hero` |
| `codebase-inspection` | hadooyy/hadooyy-cli | `skills/software-development/codebase-inspection` |
| `codex` | hadooyy/hadooyy-cli | `skills/autonomous-ai-agents/codex` |
| `competitor-news-monitor` | hadooyy/hadooyy-cli | `skills/research/competitor-news-monitor` |
| `computer-use` | hadooyy/hadooyy-cli | `skills/autonomous-ai-agents/computer-use` |
| `cuboid-carousel` | heygen-com/hyperframes | `registry/blocks/cuboid-carousel` |
| `document-to-action-items` | hadooyy/hadooyy-cli | `skills/productivity/document-to-action-items` |
| `dogfood` | hadooyy/hadooyy-cli | `skills/software-development/dogfood` |
| `email-inbox-triage` | hadooyy/hadooyy-cli | `skills/email/email-inbox-triage` |
| `ffmpeg-cli` | sundial-org/awesome-openclaw-skills | `skills/ffmpeg-cli` |
| `ffmpeg-master` | modbender/skill-library-mcp | `data/ffmpeg-master` |
| `ffmpeg-video-editing` | leandronsp/dotfiles | `claude/.claude/skills/ffmpeg-video-editing` |
| `figma` | heygen-com/hyperframes | `skills/figma` |
| `find-skills` | majiayu000/claude-skill-registry-data | `data/find-skills` |
| `frost-sequence-camera-orbit` | heygen-com/hyperframes | `registry/blocks/frost-sequence-camera-orbit` |
| `github` | hadooyy/hadooyy-cli | `skills/software-development/github` |
| `glass-shard-title` | heygen-com/hyperframes | `registry/blocks/glass-shard-title` |
| `grounded-citations` | hadooyy/hadooyy-cli | `skills/research/grounded-citations` |
| `hermes-agent` | hadooyy/hadooyy-cli | `skills/autonomous-ai-agents/hermes-agent` |
| `himalaya` | hadooyy/hadooyy-cli | `skills/email/himalaya` |
| `humanizer` | hadooyy/hadooyy-cli | `skills/creative/humanizer` |
| `hyperframes` | hadooyy/hadooyy-cli | `skills/creative/hyperframes` |
| `hyperframes-cli` | heygen-com/hyperframes | `skills/hyperframes-cli` |
| `hyperframes-registry` | heygen-com/hyperframes | `skills/hyperframes-registry` |
| `lemo-opuscar` | majiayu000/claude-skill-registry-data | `bash/lemo-opuscar` |
| `manim-video` | hadooyy/hadooyy-cli | `skills/creative/manim-video` |
| `maps` | hadooyy/hadooyy-cli | `skills/productivity/maps` |
| `mcp-for-blender` | aditya-13115/openCODE | `.agents/skills/mcp-for-blender` |
| `media-use` | heygen-com/hyperframes | `skills/media-use` |
| `meeting-action-items` | hadooyy/hadooyy-cli | `skills/productivity/meeting-action-items` |
| `microsoft-office` | majiayu000/claude-skill-registry-data | `documents/microsoft-office` |
| `obsidian` | hadooyy/hadooyy-cli | `skills/note-taking/obsidian` |
| `orbit-card` | heygen-com/hyperframes | `registry/blocks/orbit-card` |
| `p5js` | hadooyy/hadooyy-cli | `skills/creative/p5js` |
| `pdf` | hadooyy/hadooyy-cli | `skills/productivity/pdf` |
| `popular-web-designs` | hadooyy/hadooyy-cli | `skills/creative/popular-web-designs` |
| `pro-editor` | manoswe/OpenVibeCut | `skills/pro-editor` |
| `product-price-monitor` | hadooyy/hadooyy-cli | `skills/productivity/product-price-monitor` |
| `reference-style-analysis` | aryanpyx/VersaPyx-Studio | `.agents/skills/filmcraft-reference-style-analysis` |
| `remotion` | majiayu000/claude-skill-registry-data | `creative/remotion` |
| `remotion-to-hyperframes` | heygen-com/hyperframes | `skills/remotion-to-hyperframes` |
| `requesting-code-review` | hadooyy/hadooyy-cli | `skills/software-development/requesting-code-review` |
| `reverse-any-video` | heygen-com/hyperframes | `skills/reverse-any-video` |
| `simplify-code` | hadooyy/hadooyy-cli | `skills/software-development/simplify-code` |
| `songwriting-and-ai-music` | hadooyy/hadooyy-cli | `skills/creative/songwriting-and-ai-music` |
| `spike` | hadooyy/hadooyy-cli | `skills/software-development/spike` |
| `style-sampling` | heygen-com/hyperframes | `skills/style-sampling` |
| `systematic-debugging` | hadooyy/hadooyy-cli | `skills/software-development/systematic-debugging` |
| `test-create` | majiayu000/claude-skill-registry-data | `testing/test-create` |
| `test-driven-development` | hadooyy/hadooyy-cli | `skills/software-development/test-driven-development` |
| `test-skill-2` | theskylighter/hermes-skills-clean | `skills/software-development/test-skill-2` |
| `test-skill-3` | theskylighter/hermes-skills-clean | `skills/software-development/test-skill-3` |
| `video-editing` | majiayu000/claude-skill-registry-data | `bash/video-editing-skill` |
| `video-shotcraft` | majiayu000/claude-skill-registry-data | `design/video-shotcraft-dsh` |
| `video-style-transfer` | Thomas-lee31/awra-skills | `skills/video-style-transfer` |
| `weekly-review-planning` | hadooyy/hadooyy-cli | `skills/productivity/weekly-review-planning` |
| `weftcut-mcp-editing` | WeftCut/WeftCut-site | `.well-known/agent-skills/weftcut-mcp` |
| `whisper` | majiayu000/claude-skill-registry-data | `ai-ml/whisper` |
| `wireframe-portal-title` | heygen-com/hyperframes | `registry/blocks/wireframe-portal-title` |
| `youtube-content` | hadooyy/hadooyy-cli | `skills/media/youtube-content` |

## Not installed — no public source found (8)

Zero results on GitHub code search, and absent from the 116k-skill registry mirror — almost
certainly local/private skills from your own Hermes install:

- `ai-video-stack`
- `ai-video-editing-pipeline`
- `automated-ai-video-pipeline`
- `talking-head-pro-editor`
- `vertical-reel-editing`
- `order-test`
- `n8n-sheets-whatsapp-automation`
- `web-open-higgsfield`

## Name mapping notes

| You asked for | Installed as |
|---|---|
| autonomous-ai-agents (claude-code, codex, computer-use, hermes-agent) | 4 separate skills |
| creative/hyperframes | `skills/hyperframes` |
| video/video-shotcraft | `skills/video-shotcraft` |
| FFmpeg Video Editing | `skills/ffmpeg-video-editing` |
| weftcut-mcp-editing | `skills/weftcut-mcp-editing` (upstream `weftcut-mcp`) |
| Remotion | `skills/remotion` (upstream `remotion-best-practices`) |

## Already present elsewhere

`OpenMontage/.agents/skills/` (93 bundled skills) also covers `hyperframes`, `hyperframes-cli`,
`hyperframes-registry`, `media-use`, `remotion`, `remotion-to-hyperframes`.
