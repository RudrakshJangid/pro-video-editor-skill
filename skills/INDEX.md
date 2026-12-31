# Installed Agent Skills

Agent skills installed in this workspace. Every folder under `skills/` is a self-contained
Agent Skill (`SKILL.md` + assets) and is committed to git, so it persists across sessions.

**Total: 188 skills.** (156 installed 2026-12-28; 32 added 2026-12-31 — see section 8.)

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

## 1c. iArt motion-skills (2026-12-28)

Source: [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) (MIT, v2.0.0),
mirror commit `eaa73411fc299ef205c89ada88f0d74f018378d1`. Canonical install is
`npx skills add iart-ai/motion-skills`; here the 10 core skills are vendored into
`skills/` (same pattern as §1–3, so they persist in git and are picked up via the
`.agents/skills` symlink). Upstream `skills/` is a daily sync from the pack repos in
`skills.sync.json` — those pack repos remain the source of truth.

| Skill | Status in this install | Upstream pack repo (per `skills.sync.json`) |
|---|---|---|
| `explainer-video` | **newly installed** | `iart-ai/explainer-video-skills` |
| `repo-launch-video` | **newly installed** | `iart-ai/explainer-video-skills` |
| `remotion-video` | **newly installed** | `iart-ai/motion-design-skills` |
| `javascript-animation` | **newly installed** (v0.4.1) | `iart-ai/javascript-animation-skills` |
| `animated-infographic` | already installed, byte-identical — skipped | `iart-ai/data-animation-skills` |
| `chart-animation` | already installed, byte-identical — skipped | `iart-ai/data-animation-skills` |
| `talking-head-b-roll` | already installed, byte-identical — skipped | `iart-ai/b-roll-skills` |
| `lower-thirds` | already installed, byte-identical — skipped | `iart-ai/lower-thirds-skills` |
| `motion-art-direction` | already installed; **backfilled** missing `scripts/` verify toolkit | `iart-ai/motion-design-skills` |
| `animation-principles` | already installed; **backfilled** missing `scripts/` verify toolkit | `iart-ai/motion-design-skills` |

Notes: every file is byte-identical to upstream (`diff -r` clean). At first only these
10 core skills were installed; the 19 packs below were then installed in full (§1d,
same day) — nothing from the `iart-ai/motion-skills` ecosystem is left out.

## 1d. iArt packs — full install (2026-12-28, follow-up: nothing skipped)

All 19 packs listed in upstream `.claude-plugin/marketplace.json`, each installed with
`npx skills add iart-ai/<pack>` upstream and vendored here as `skills/<name>/` (depth-1
clones at the commits shown). **All 57 pack skills are present and verified byte-identical**
(script compared every pack file against `skills/`): 39 were new folders, 16 were already
present (§1c core + earlier installs), and 2 name collisions were installed as suffixed
folders (see Name mapping notes). Where a pack keeps its verify toolkit at repo level
(`<pack>/scripts/`), it was merged into `skills/<name>/scripts/` without overwriting
(upstream `sync-skills.mjs` rule) — including backfilling `kinetic-typography`,
`beat-sync-editing`, `color-motion`, `logo-animation`, `motion-background` and
`shot-composition`, whose earlier copies lacked it. The 0-byte `README.md` placeholders
in the earlier copies were backfilled too, so no pack file is missing anywhere.
(Pack `showcase.gif`/`showcase.html` demos are not skills and were not copied, as with
every other install in this repo.)

| Pack (commit) | Skills | Status |
|---|---|---|
| `tiktok-video-skills` (`51e1a78`) | 4 | **new:** `caption-animation`, `countdown-video`, `short-form-video`; `lower-thirds` → `skills/lower-thirds-tiktok/` (collision) |
| `text-message-video-skills` (`f19d6d8`) | 1 | **new:** `text-message-animation` |
| `youtube-video-skills` (`56115b5`) | 2 | **new:** `audiogram`, `youtube-intro-outro` |
| `ecommerce-video-skills` (`18bdc66`) | 3 | **new:** `photo-slideshow`, `product-demo-video`, `promo-video` |
| `ad-video-skills` (`b4375b4`) | 3 | **new:** `ad-creative-video`, `launch-video`, `testimonial-video` |
| `data-animation-skills` (`49b0d47`) | 3 | **new:** `presentation-video`; already present: `animated-infographic`, `chart-animation` |
| `explainer-video-skills` (`9daaea4`) | 6 | **new:** `diagram-animation`, `isometric-animation`, `whiteboard-animation`, `wrapped-video`; already present: `explainer-video`, `repo-launch-video` |
| `map-animation-skills` (`b612231`) | 1 | **new:** `map-animation` |
| `web-animation-skills` (`4aeef54`) | 9 | **new:** `60fps-animation`, `accessible-animation`, `ascii-animation`, `glassmorphism`, `gsap-web`, `lottie-animation`, `micro-interaction`, `page-transition-animation`, `svg-animation` |
| `motion-design-skills` (`1af5229`) | 9 | **new:** `after-effects`; already present: `animation-principles`, `beat-sync-editing`, `color-motion`, `logo-animation`, `motion-art-direction`, `motion-background`, `remotion-video`, `shot-composition` |
| `kinetic-typography-skills` (`d87bc83`) | 1 | already present: `kinetic-typography` |
| `freelance-motion-skills` (`fbee875`) | 5 | **new:** `brand-motion-guidelines`, `client-revisions`, `creative-brief`, `motion-pricing`, `video-delivery-specs` |
| `webgl-animation-skills` (`e4430a8`) | 3 | **new:** `particle-system`, `shader-glsl`, `threejs-animation` |
| `manim-skills` (`94205f2`) | 1 | **new:** `manim` (distinct from existing `manim-video`) |
| `generative-illustration-skills` (`0663e9c`) | 1 | **new:** `generative-illustration` |
| `javascript-animation-skills` (`096fc18`) | 2 | already present: `javascript-animation`; `soundtrack` → `skills/soundtrack-iart/` (collision) |
| `lower-thirds-skills` (`58d3623`) | 1 | already present: `lower-thirds` |
| `b-roll-skills` (`bcd5674`) | 1 | already present: `talking-head-b-roll` |
| `talking-head-skills` (`eac1f6b`) | 1 | **new:** `talking-head` |

Verification note: every `scripts/`/`references/`/`templates/` path referenced from these
57 `SKILL.md`s resolves inside its folder, except `photo-slideshow`'s
`scripts/build-manifest.mjs` — that is a project-local snippet the agent writes (its full
builder is documented in the installed `skills/photo-slideshow/references/templating-folder.md`);
the file exists nowhere upstream.

## 1e. Blotato ContentSkills — full install (2026-12-28, nothing skipped)

Source: [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, plugin
v1.0.0, commit `59438e477ae1563e23326bc7b1a96326fbcf72ec`; upstream `plugin.json`
declares `"skills": "./skills/"`). **All 24 skills newly installed**, byte-identical
(verified file-by-file, incl. `generate`'s dotfiles), no name collisions. These skills
are playbooks for the ContentSkills service (MCP tools `contentskills_*`, local or
hosted), and a few also target upstream's Borumi/hosted variants — vendored as-is.

Runtime: the full upstream repo is cloned at `contentskills/` and **gitignored** (same
treatment as `OpenMontage/`; it is ~230 MB with library/example media, and gallery files
are Git LFS placeholders until upstream setup fetches them). `scripts/bootstrap.sh`
clones it by default and `--with-contentskills` additionally runs upstream's full
`npm run setup` (Node ≥22, FFmpeg, uv; ≈1–2.5 GB), after which `npm start` serves the
web UI at `http://localhost:3000`. Skill references to upstream-root paths
(`pipeline/languages.json`, `pipeline/qa.py`, `docs/REFERENCE.md`, …) resolve in that
clone; `settings/user.json` / `style/profile.json` etc. are per-user files the app
generates at runtime (upstream-gitignored), not install assets.

| Skill | Use | Status / needs |
|---|---|---|
| `make-video` | Short vertical videos with the ContentSkills service: storyboard, talking-head edit (cut/transcribe/layouts/zooms/captions/effects), themes | **new** — via `contentskills_*` MCP |
| `edit-first-draft` | First-draft cut of a talking-head/screen-recording video (mistakes, filler, pauses) | **new** |
| `capture-broll` | Capture real website/app interactions as B-roll for a script | **new** |
| `apply-graphics` | Graphics pass for a locked long-form video, then final export | **new** |
| `reaction-video` | Short-form reaction video from 2–3 user clips (hook face → body/demo) | **new** |
| `reverse-engineer` | Reverse-engineer a liked video/image frame by frame (hook + style) | **new** |
| `sound-design` | Sound pass for a locked long-form video: per-section music, level-shaped beds, SFX | **new** |
| `quality-check` | Check a finished video (captions on face, safe zones…) and fix/remake until it passes | **new** |
| `generate` | AI-generated footage, image-to-video via kie.ai | **new** — needs user's own kie.ai key (paid, runs on user's machine) |
| `brand-brief` | Capture/update a small-business owner's brand brief for the writers | **new** |
| `content-coach` | Beginner marketer, end-to-end from "what do I post" to a scheduled post | **new** |
| `post-writer` | Complete post (hook + body + CTA) sized for the target platform | **new** |
| `post-grader` | Grade a post for virality (hook strength is 50% of the score) | **new** |
| `viral-hooks` | Library of 100 proven viral hook frameworks in 13 categories | **new** |
| `repurpose` | One long input → LinkedIn posts, X threads and short-form scripts | **new** |
| `seo-agent` | SEO for social/web in 4 modes; free HTML/CSS/SVG → PNG image renders | **new** |
| `post-scheduler` | Schedule a finished post via the Blotato API | **new** — needs Blotato account + connected platforms |
| `personal-brand-os` | Weekly Personal Brand OS: 7-day content calendars (Brand Studio) | **new** |
| `automate-youtube` | Beginner, step-by-step YouTube channel automation | **new** — platform accounts required |
| `automate-instagram` | Beginner, step-by-step Instagram automation | **new** — platform accounts required |
| `automate-facebook` | Beginner, step-by-step Facebook Page automation | **new** — platform accounts required |
| `automate-twitter` | Beginner, step-by-step X (Twitter) automation | **new** — platform accounts required |
| `automate-linkedin` | Beginner, step-by-step LinkedIn automation | **new** — platform accounts required |
| `setup` | Set up ContentSkills on this computer and connect an agent to it | **new** — upstream setup flow (see Runtime above) |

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

## 8. Speed + quality batch (2026-12-31)

You asked (Hinglish) for skills that make editing *ultra fast* without ever ruining the
video, that push video-editing capability further, that find and fix bugs fast, and that
give power to search out **alternative solutions**.

Discovery: the official `skills find` / skills.sh search endpoint was unreachable from
this sandbox, so candidates were discovered and vetted through the GitHub API
(`search/repositories`, `search/code`, `git/trees?recursive=1`), downloaded as codeload
tarballs, and each `SKILL.md` was inspected locally before vendoring. Only skills with a
real quality gate or a concrete speed mechanism were kept — no "fast" skill that skips
verification.

32 skills added:

| Skill | Purpose | Source |
|---|---|---|
| `fast-quality-edit` | **New orchestrator lane**: probe once → single-pass `filter_complex` → stream-copy only when keyframe-safe → CRF 18–20 + `fast` preset; mandatory gates (technical, voice cuts, reading time, banding, fps, loudness/sync, poster, sampled frames) before a done verdict | written for this workspace |
| `video-studio` | First class of its own: `video_ops.py` (probe/trim/reframe/caption/proxy/contact-sheet/qc/overlay/concat/silence/scenes/speed/render-project) with originals preserved and stream-copy only when safe | `playlikeboy/video-studio` |
| `render-optimisation` | Predicts render time from a short sample, budgets, benchmarks presets, flags suspicious frames; never claims an unmeasured speed-up | `cbevss/claude-render-optimisation` |
| `banding-check` | CAMBI + libvmaf banding detection, exits non-zero above `--max 5` | `jhuse25/ai-video-quality-skills` |
| `frame-rate-interpolation` | Frame-rate conversion quality gate | `jhuse25/ai-video-quality-skills` |
| `poster-frame` | Picks and bakes the best poster frame (face/motion scoring, `--crf`) | `jhuse25/ai-video-quality-skills` |
| `reading-time-gate` | Caps caption characters-per-second so on-screen text is actually readable | `jhuse25/ai-video-quality-skills` |
| `voice-cut-check` | Rejects edits that cut mid-utterance / clip voice | `jhuse25/ai-video-quality-skills` |
| `verification-before-completion` | Mandatory pre-delivery checklist discipline | `jhuse25/ai-video-quality-skills` |
| `real-sfx` | Sound design from the user's own real recorded sound libraries | `jhuse25/ai-video-quality-skills` |
| `cut-silences` | Silence/dead-air removal with a safe EDL (never destructive by default) | `realseven577/local-video-skills` |
| `cut-mistakes` | Finds filler/mistake cut candidates, review-gated, keeps context + reason | `realseven577/local-video-skills` |
| `edit-video` | Full edit contract: MP4 + edit decisions + retimed transcript + composition + `VERIFY.md` | `nateherkai/herk-edit-kit` |
| `style-library` | Style/creative library for motion work | `nateherkai/herk-edit-kit` |
| `hyperframes-video-beats` | Beat-synced HyperFrames video composition | `nateherkai/herk-edit-kit` |
| `motion-showreel` | 10–30 s motion-design showreel generator (Opus-style chapters + HUD) | `nateherkai/herk-edit-kit` |
| `short-form-edit` | Short-form vertical edit planner + validator | `realseven577/local-video-skills` |
| `local-video-toolkit` | Local FFmpeg/FFprobe toolkit with safety checks | `realseven577/local-video-skills` |
| `local-subtitle-editor` | Local subtitle edit/retime workflow | `realseven577/local-video-skills` |
| `video-recap` | Fast recap/summary video pipeline | `zenstory-ai/video-recap-skills` |
| `video-reference` | Reference-driven video look-matching | `zenstory-ai/video-recap-skills` |
| `creator-meme-audio` | Meme/audio accents for creator edits | `Clipwing/skills` |
| `video-shotcraft-pro` | 124 shot cards + workbench + JianYing export; pruned to 14 MB (media/demo assets omitted) | `Vincentwei1021/video-shotcraft` (name collision → `-pro`) |
| `character-animation-qa` | Character animation QA checklist | `OpenMontageInc/OpenMontage` |
| `hyperframes-to-after-effects` | HyperFrames → After Effects handoff | `nateherkai/herk-edit-kit` |
| `debug` | Trace-first debug discipline (reproduce → diagnose → fix → regression-proof) | `ujjwal502/debugduck` |
| `bug-solver-pro` | Quick/Standard/Critical bug-solving modes with regression proof | `Rhyru9/bug-solver-pro` |
| `dispatching-parallel-agents` | Parallel agent dispatch for wide investigation | `obra/superpowers` |
| `brainstorming` | Structured brainstorming before committing to an approach | `obra/superpowers` |
| `six-hats` | 3-round White/Red/Yellow/Black/Green/Blue debate ending in a recommendation | `juanallo/six-hats-skill` |
| `discuss` | Evidence-backed option generation, no fixed template | `ChanMo/skill-discuss` |

Notes:

- `skills/edit-video/herk-support/` holds herk's shared `docs/`, `scripts/*.mjs`,
  `scripts/style-library/`, `style-library/` and `style-templates/`, because herk's skills
  reference them from the repo root. Path references inside `edit-video`, `style-library`,
  `cut-mistakes`, `cut-silences`, `motion-showreel`, `short-form-edit`,
  `video-storytelling`, `creator-meme-audio` and `fast-quality-edit` were rewritten to the
  installed layout.
- `video-storytelling`'s external `scripts/qa-*.mjs` / `integrate.mjs` are not present in
  this workspace; its SKILL.md now points at the installed gates plus
  `npx hyperframes lint` and sampled-frame inspection.
- `motion-showreel`, `real-sfx`, `product-demo-video` and `seo-agent` had unquoted YAML
  `description` values containing colons; `skills ls` silently skipped them. All four are
  now quoted and load cleanly (0 skips).
- Verified: 121 new `.py` files and 52 new `.js/.mjs` files compile; `video_ops.py qc`
  and `probe` run against a generated test clip; `__pycache__` removed.
- Toolchain shims live at `~/.local/bin/{ffmpeg,ffprobe}` (imageio-ffmpeg 9.0.2,
  ffprobe-static 4.0.2). Add `export PATH="$HOME/.local/bin:$PATH"` before invoking them.

## Name mapping notes

| You asked for | Installed as |
|---|---|
| autonomous-ai-agents (claude-code, codex, computer-use, hermes-agent) | 4 separate skills |
| creative/hyperframes | `skills/hyperframes` |
| video/video-shotcraft | `skills/video-shotcraft` |
| FFmpeg Video Editing | `skills/ffmpeg-video-editing` |
| weftcut-mcp-editing | `skills/weftcut-mcp-editing` (upstream `weftcut-mcp`) |
| Remotion | `skills/remotion` (upstream `remotion-best-practices`) |
| soundtrack (iart-ai/javascript-animation-skills) | `skills/soundtrack-iart` (name collision: `skills/soundtrack` already existed; iArt copy adds `references/ai-music.md`) |
| lower-thirds (iart-ai/tiktok-video-skills) | `skills/lower-thirds-tiktok` (name collision; upstream marks this variant deprecated in favour of `skills/lower-thirds`) |
| manim (iart-ai/manim-skills) | `skills/manim` (distinct from existing `skills/manim-video`) |

## Already present elsewhere

`OpenMontage/.agents/skills/` (93 bundled skills) also covers `hyperframes`, `hyperframes-cli`,
`hyperframes-registry`, `media-use`, `remotion`, `remotion-to-hyperframes`.
