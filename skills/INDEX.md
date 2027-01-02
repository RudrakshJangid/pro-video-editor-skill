# Installed Agent Skills

Agent skills installed in this workspace. Every folder under `skills/` is a self-contained
Agent Skill (`SKILL.md` + assets) and is committed to git, so it persists across sessions.

**Total: 139 skills.** (156 installed 2026-12-28; 18 pruned 2027-01-01 — see §4; 1 added 2027-01-01 — see §5.)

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
declares `"skills": "./skills/"`). **19 of 24 skills kept** (5 `automate-*` beginner flows pruned — see §4; run the underlying playbooks directly), byte-identical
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
| `setup` | Set up ContentSkills on this computer and connect an agent to it | **new** — upstream setup flow (see Runtime above) |

## 2. Important additions — video production (15)

| Skill | Source |
|---|---|
| `clipper` | manoswe/OpenVibeCut |
| `taste` | manoswe/OpenVibeCut |
| `beat-sync-editing` | manoswe/OpenVibeCut |
| `kinetic-typography` | manoswe/OpenVibeCut |
| `lower-thirds` | manoswe/OpenVibeCut |
| `shot-composition` | manoswe/OpenVibeCut |
| `talking-head-b-roll` | manoswe/OpenVibeCut |
| `motion-art-direction` | manoswe/OpenVibeCut |
| `color-motion` | manoswe/OpenVibeCut |
| `chart-animation` | manoswe/OpenVibeCut |
| `animation-principles` | manoswe/OpenVibeCut |
| `logo-animation` | manoswe/OpenVibeCut |
| `motion-background` | manoswe/OpenVibeCut |
| `animated-infographic` | manoswe/OpenVibeCut |
| `remotion-captions` | saixsanthosh/codex_skills |

## 3. Hermes Agent set (60)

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
| `ffmpeg-master` | modbender/skill-library-mcp | `data/ffmpeg-master` |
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
| `remotion-to-hyperframes` | heygen-com/hyperframes | `skills/remotion-to-hyperframes` |
| `requesting-code-review` | hadooyy/hadooyy-cli | `skills/software-development/requesting-code-review` |
| `reverse-any-video` | heygen-com/hyperframes | `skills/reverse-any-video` |
| `simplify-code` | hadooyy/hadooyy-cli | `skills/software-development/simplify-code` |
| `songwriting-and-ai-music` | hadooyy/hadooyy-cli | `skills/creative/songwriting-and-ai-music` |
| `spike` | hadooyy/hadooyy-cli | `skills/software-development/spike` |
| `style-sampling` | heygen-com/hyperframes | `skills/style-sampling` |
| `systematic-debugging` | hadooyy/hadooyy-cli | `skills/software-development/systematic-debugging` |
| `test-driven-development` | hadooyy/hadooyy-cli | `skills/software-development/test-driven-development` |
| `video-editing` | majiayu000/claude-skill-registry-data | `bash/video-editing-skill` |
| `video-shotcraft` | majiayu000/claude-skill-registry-data | `design/video-shotcraft-dsh` |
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
| FFmpeg Video Editing | `skills/ffmpeg-master` (`skills/ffmpeg-video-editing` and `skills/ffmpeg-cli` pruned as subsets, see §4) |
| weftcut-mcp-editing | `skills/weftcut-mcp-editing` (upstream `weftcut-mcp`) |
| Remotion | `skills/remotion-video` (iArt; `skills/remotion` pruned — broken router, missing `rules/`, see §4) |
| soundtrack (iart-ai/javascript-animation-skills) | `skills/soundtrack-iart` (canonical; `skills/soundtrack` pruned — 99.1% identical, iArt copy is superset with `references/ai-music.md`, see §4) |
| lower-thirds (iart-ai/tiktok-video-skills) | `skills/lower-thirds-tiktok` (pruned — upstream marks this variant deprecated in favour of `skills/lower-thirds`, see §4) |
| manim (iart-ai/manim-skills) | `skills/manim` (pruned — duplicate of `skills/manim-video`, which is more comprehensive, see §4) |

## Already present elsewhere

`OpenMontage/.agents/skills/` (93 bundled skills) also covers `hyperframes`, `hyperframes-cli`,
`hyperframes-registry`, `media-use`, `remotion`, `remotion-to-hyperframes` (upstream copies —
not affected by this repo's prune; note `remotion` there has the `rules/` files our pruned copy lacked).

## 4. Pruned skills (2027-01-01) — 18 removed, 156 → 138

Each skill below was deleted only because a better kept alternative already does the same
job (or the skill was deprecated / broken / a placeholder and could never run). Nothing
unique was removed. To restore any of them: `git show HEAD:skills/<name>` (or
`git checkout HEAD -- skills/<name>` before committing this prune).

| Removed skill | Why removed | Kept alternative (better) |
|---|---|---|
| `soundtrack` | 99.1% byte-identical to `soundtrack-iart`; iArt copy is a strict superset (+ `references/ai-music.md`). Duplicate frontmatter name `soundtrack` in both folders. | `soundtrack-iart` (renamed frontmatter `name` to `soundtrack-iart`; `javascript-animation` refs updated) |
| `lower-thirds-tiktok` | Explicitly **Deprecated** upstream ("prefer `lower-thirds`"); wrong frontmatter name (`lower-thirds`). | `lower-thirds` |
| `test-skill-2` | Placeholder: 15 lines, "Test.", author `YOUR_NAME`. No capability. | — (nothing to replace; `test-driven-development` covers real testing) |
| `test-skill-3` | Same placeholder as `test-skill-2` (98.3% identical). | — (same as above) |
| `test-create` | PHP/Laravel-only test specialist; irrelevant to video editing. | `test-driven-development` (general TDD) |
| `video-style-transfer` | **Broken:** requires `sora-video-gen` + `video-ai-edit`, neither installed — can never run. | `style-sampling` + `reverse-engineer` + `rea-video` |
| `ffmpeg-video-editing` | Portuguese subset (cut/trim/add-audio/loop/combine only) of the FFmpeg guide. | `ffmpeg-master` (codecs, filters, `filter_complex`, hardware accel, metadata) |
| `ffmpeg-cli` | Thin shell-script wrappers (`cut.sh`, `merge.sh`, …) around the same FFmpeg commands. | `ffmpeg-master` (same commands as documented one-liners) |
| `remotion` | **Broken:** `SKILL.md` is a router to `rules/*.md`, but the folder has no `rules/` — every link is dead. | `remotion-video` (complete 213-line guide) |
| `remotion-render` | 73-line subset: just `npx remotion render` flags + license/still notes, already in `remotion-video` + root `SKILL.md` §5. | `remotion-video` |
| `manim` | Duplicate of `manim-video` (both Manim CE math animation). `manim-video` is more comprehensive (275 vs 136 lines, 13 refs vs 3, production pipeline + creative standard). | `manim-video` |
| `reference-style-analysis` | **Stub/broken:** 48-line generic template referencing a non-existent FilmCraft engine (`engine/orchestration/skill_exec.py`, `filmcraft-dynamic-skill-router`). No actual analysis method. | `style-sampling` + `reverse-engineer` + `rea-video` |
| `lemo-opuscar` | **Broken/incomplete:** folder has only `SKILL.md` + `metadata.json`; references `AGENTS.md`, `styles/`, `core/render/*.mjs`, `core/tts/*.py` (all missing) and `opuscar_*` tools not in this repo. | `hyperframes` + `remotion-video` (code-rendered video) |
| `automate-youtube` | Meta-orchestrator, ~90% identical to the other 4 `automate-*` (only platform name differs). Adds no editing knowledge — just calls `brand-brief` → `viral-hooks` → `make-video` → `post-writer` → `post-scheduler` in order. | Run those 5 playbooks directly (all kept) |
| `automate-instagram` | Same as above (Instagram variant). | Same 5 playbooks directly |
| `automate-facebook` | Same as above (Facebook variant). | Same 5 playbooks directly |
| `automate-twitter` | Same as above (X/Twitter variant). | Same 5 playbooks directly |
| `automate-linkedin` | Same as above (LinkedIn variant). | Same 5 playbooks directly |

Kept on purpose (unique capability, no better alternative — not deleted despite overlap):
`video-editing` vs `pro-editor` vs `edit-first-draft` vs `make-video` (standalone vs
OpenVibeCut vs Borumi vs ContentSkills runtimes), `reverse-any-video` vs `reverse-engineer`
vs `rea-video` (HyperFrames rebuild vs ContentSkills breakdown vs forensic classification),
`hyperframes` vs `hyperframes-cli` vs `hyperframes-registry` vs `media-use` (compose vs CLI
vs 450-block library vs media sourcing), all 7 HyperFrames blocks (distinct scenes),
all iArt format packs (distinct video formats), and all non-video skills (unique, no
duplicate — kept so nothing is lost; they don't confuse video routing because their
descriptions are clearly non-video).

## 5. Added after the prune (2027-01-01)

| Skill | Source | Upstream path | Files | License |
|---|---|---|---|---|
| `ai-ad-prompt-guide` | [creatify-ai/ai-ad-prompt-guide](https://github.com/creatify-ai/ai-ad-prompt-guide) @ `115b3988d89a9d21d1114e59611f82b4612ab660` | `SKILL.md`, `references/*.md`, `LICENSE` | 7 files (`SKILL.md` + `broll-generator`, `model-catalog`, `model-eval-framework`, `nano-banana-pro`, `sora-2`, `veo-3`, `LICENSE`) | MIT (© 2026 Creatify AI) |

**Why this one:** found through `find-skills` (`npx skills find` failed — the skills.sh registry is
not reachable from this sandbox, so GitHub search was used instead). It is the only candidate that
covers both halves of "generate b-roll that doesn't look AI": prompts written to avoid AI tells
(SLCT, 5 hallucination rules, UGC/product formulas that read as "phone camera, not cinematic") and
the pass³ quality test that asks "could a viewer tell this is AI?". It ships its own
`references/broll-generator.md`, which is exactly the job. Rejected alternatives: `film-studio-skills`
(213★, no license — cannot vendor), `Seedance2-skill` (143★, single-vendor API, Chinese-first),
`remotion-superpowers` (236★, Remotion-centric), `motion-director` (106★, branded motion graphics,
not photoreal footage).

Workflow that uses it: `workflows/b-roll-match/README.md` — measure the raw footage, prompt with
its own camera/light/grain, then the ffmpeg de-AI pass and a strip-test gate.

## 6. raea — Render Anything (2027-01-01)

| Skill | Source | Upstream path | Files | License |
|---|---|---|---|---|
| `raea` | [shinyobjectz/raea](https://github.com/shinyobjectz/raea) @ `b93fc4a0676b26431537b3cb64536d27299cd49a` (release `v0.3.1`, 9.9k ★) | `skills/raea/*.md` | 16 files: `SKILL.md` + `workflow`, `work`, `report`, `ideate`, `research`, `identity`, `cast`, `generate`, `apps`, `phone`, `mcp`, `own`, `refused`, `undone` (+ this repo's `README.md`) | **FSL-1.1-ALv2** (© 2026 Shane Murphy) — use/redistribute, but not to build a competing product; converts to Apache 2.0 two years after each release |

**Why this one:** requested by the user. It is the only skill in this repo that draws motion
graphics and 3D from code with frame-deterministic output, and its `cut` mode picks footage by
**words** instead of timecodes — useful for caption-synced cuts. Files are byte-identical to
upstream; nothing was rewritten, so diffs against upstream stay readable. Licence note: FSL is not
an OSI licence, so this skill is vendored as documentation for an engine the user installs, not as
code redistributed under MIT.

Engine install: `scripts/install-raea.sh` (see `skills/raea/README.md`). It is deliberately *not*
vendored — the tarball is 75 MB and the licence governs the binary, not just the text.

## 7. ECC harness layer (2027-01-02) — NOT counted in `skills/`

Requested by the user to add six reliability systems from [affaan-m/ECC](https://github.com/affaan-m/ECC)
(MIT, "Everything Claude Code" agent harness). They live under `ecc/`, deliberately **outside
`skills/`**, so the 139-skill count and `skills ls` verification in `SKILL.md` §6 stay intact.

| Upstream path | Workspace path | Adaptation |
|---|---|---|
| `skills/verification-loop/SKILL.md` | `ecc/skills/verification-loop/SKILL.md` | Phase 6 (video export gates) appended; runner `ecc/scripts/verify-export.sh` |
| `skills/eval-harness/SKILL.md` | `ecc/skills/eval-harness/SKILL.md` | Video capability/regression evals appended; definitions in `ecc/evals/` |
| `skills/continuous-learning-v2/scripts/instinct-cli.py` | `ecc/scripts/instinct-cli.py` | **Byte-identical**; repo-local storage via `CLV2_HOMUNCULUS_DIR` in `ecc/scripts/instincts` wrapper |
| `skills/unified-memory/SKILL.md`, `hooks/memory-persistence/` | `ecc/skills/continuous-learning/SKILL.md`, `ecc/scripts/session-start.py`, `session-end.py`, `ecc/memory/` | Replaced Claude Code hooks + npm Memory Vault with file-based session/instinct memory (8 project instincts: 7 seeded + 1 session-learning) |
| `rules/common/*.md` (10 files) | `ecc/rules/common/*.md` | Byte-identical; `ecc/rules/video-editing.md` bridges them to HR-1 … HR-9 |
| `agents/*.md` (72 files) | `ecc/agents/*.md` | Byte-identical; `ecc/agents/README.md` maps playbooks to the 9-phase pipeline |
| `skills/strategic-compact/SKILL.md` | `ecc/skills/strategic-compact/SKILL.md` | Phase-boundary video-session guidance appended |
| `skills/security-review/SKILL.md`, `skills/security-scan/SKILL.md` | `ecc/skills/security-review/SKILL.md`, `ecc/skills/security-scan/SKILL.md` | Workspace security section appended; redacted scanner `ecc/scripts/security_scan.py` + AgentShield optional |

Full index and honest scope notes: `ecc/README.md`. Lifecycle contract: `ecc/hooks/hooks.json`
(Arena does not run Claude Code hooks; commands are manual equivalents).

### Permanent boot ledger (2027-01-02)

`MEMORY.md` at the repo root is the permanent context ledger created on the user's request:
everything important saved so far (locked rules, workspace inventory, gate commands, research
findings and decisions, ECC layer, save policy). Every new chat runs
`python3 ecc/scripts/session-start.py` **before any command**; that script prints `MEMORY.md`
first, then `ecc/memory/sessions/`, instincts, and `ecc/memory/handoffs/` in one pass.
The boot protocol is enforced by the `read-boot-context-first` project instinct (0.9).
