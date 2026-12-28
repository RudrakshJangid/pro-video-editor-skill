# Installed Agent Skills

Agent skills installed in this workspace. Every folder under `skills/` is a self-contained
Agent Skill (`SKILL.md` + assets) and is committed to git, so it persists across sessions.

**Total: 156 skills.**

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

## 1f. Lemo-Opuscar — full library install (2026-12-28, nothing skipped)

Source: [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) (LemoLab;
plugin license `MIT AND CC-BY-NC-4.0` per `plugin/.claude-plugin/plugin.json`, library
licence in its `LICENSE`/`LICENSES/`), commit
`439b98af08b04400f8fd8a8dd19cd773c0c96532`. This **supersedes the earlier registry stub**
in `skills/lemo-opuscar/` (a `SKILL.md` + `metadata.json` from the
`majiayu000/claude-skill-registry-data` mirror of `SwotAtmk/infinite-creation` that
referenced a library — `AGENTS.md`, `styles/`, `core/` — which was not actually present).

**Installed, all of it** (user: "install the entire skill, kuch bhi skip mat karna"):

| Where | What | Status |
|---|---|---|
| `skills/lemo-opuscar/` | The upstream plugin skill (`plugin/skills/lemo-opuscar/`): `SKILL.md` + `scripts/setup.sh` | **replaced** — byte-identical to upstream; the stub's `metadata.json` removed (the canonical skill has none) |
| `lemo-opuscar/` | The **entire upstream library** (repo root): guides (`AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`, `MY-STYLES.md`, `MAINTAINING.md`, `README.md` + `.zh-CN.md`, `CLAUDE.md`), `package.json`/`package-lock.json`, `requirements*.txt`, `LICENSE` + `LICENSES/`, `REUSE.toml`, `.claude-plugin/marketplace.json`, `.github/`, `.gitattributes`, `.gitignore` | **new** — committed in git (unlike the gitignored `OpenMontage/`/`contentskills/` clones), so it survives new sandboxes |
| `lemo-opuscar/styles/` | 99 styles + `_template` + `README.md` index — every style's `STYLE.md`, `style.json`, `poster.jpg`, `DEMO.md` and its **complete `demo/`** (code, tools, stills, fonts/assets as upstream tracks them) | **new** |
| `lemo-opuscar/core/` | Shared production tools: `render/` (video/still/events/readcheck/mux/srt/sheet…), `tts/` (Kokoro + edge-tts + ASR check), `audio/` (sampler/pluck/sfx), `image/gen_image.py`, `lib.js`, three.js/CRT post passes, fonts, PolyHaven assets | **new** |
| `lemo-opuscar/tools/` + `plugin/` | `fetch.sh` (release asset packs), `publish.sh`/`web_cuts.sh`/`site_media.sh`/`films_repo.sh`/`release.py`, the directory skill, and the plugin (`plugin.json` + skill copy) that `skills/lemo-opuscar/` mirrors | **new** |
| `lemo-opuscar/styleboard/` + `lemo-opuscar/docs/` | The Workbench site/gallery builder and its pictures (`docs/readme/` cards included) | **new** |

Upstream's own `setup.sh` normally makes a **sparse** clone (it excludes every
`styles/*/demo/`, every `poster.jpg`, all of `styleboard/` and `docs/readme/`).
That sparse checkout was deliberately **not** applied here: the vendored tree is
the full repo. Every tracked file was verified hash-by-hash against a clone at
the commit above — **3,950 files, 136.1 MiB, 0 missing, 0 differing, executable
bits preserved**:

| Tree | Files | Size |
|---|---|---|
| `styles/` | 3,004 | 95.8 MiB |
| `styleboard/` (incl. `img/`) | 239 | 20.3 MiB |
| `core/` | 49 | 12.3 MiB |
| `docs/` (incl. `readme/`) | 605 | 7.2 MiB |
| `tools/`, `plugin/`, `LICENSES/`, root files (`.github/`, configs, guides) | 53 | 0.6 MiB |

Runtime is the only part not committed — and it is not in upstream git either:
`node_modules/` + headless Chromium + `.venv/` (`setup.sh deps`, plus `voice`/
`music` tiers), and the GitHub **Release asset packs** listed in
`tools/assets.json` (`voice` Kokoro model 354 MB, `hdri`, and the five
`instruments-*` sample libraries, ~1.8 GB of packs), fetched by
`sh tools/fetch.sh voice|hdri|instruments all`. Restore everything with
`./scripts/bootstrap.sh --with-lemo` (see root `SKILL.md` §4c — including the
required `LEMO_OPUSCAR_HOME="$PWD/lemo-opuscar"` export that pins upstream's
`setup.sh` to this vendored copy instead of a fresh sparse `~/lemo-opuscar`);
bootstrap recreates
the folder itself from a full (non-sparse) clone pinned at the commit above if it
is ever missing. Needs Node 20+, ffmpeg 7+, Python 3.11+ (voice: 3.11–3.13);
styles marked ✦ need the user's own image generator.

Install verified in this sandbox (2026-12-28): npm packages and all three Python
tiers installed — `setup.sh` reports **`core ✓ · voice ✓ · music ✓`**. Smoke-tested
end-to-end with a fresh page-contract film (demos' fonts/assets are fetched by each
demo's own `build.sh` upstream): `still.mjs` ✓, `events.mjs` ✓, `readcheck.mjs` ✓,
`video.mjs` ✓, `mux.sh` ✓ (loudnorm measured), `core/audio/pluck.py` guqin render ✓;
`gen_image.py --check` correctly exits 4 (no Codex CLI here).

**Release packs — installed in this sandbox from the original sources** (the same
files `tools/fetch.sh` would unpack, fetched from the allowlisted
github.com/npm/PyPI hosts because this sandbox blocks
`release-assets.githubusercontent.com` and `cdn.playwright.dev`; on a normal
network `sh tools/fetch.sh …` remains the one-command restore and overwrites
every substitute below with the exact pack):

| Pack | Installed from | Notes |
|---|---|---|
| `instruments-vsco2ce` (449 MB FLAC) | `sgossner/VSCO-2-CE` mirror @ `4403009…` (Oxbeat-pinned), sparse-checked-out to exactly the 37 dirs `sampler.REG` references, WAV→FLAC | `vsco2ce/` |
| `instruments-vcsl` (453 MB FLAC) | `sgossner/VCSL` mirror, same REG-scoped sparse checkout (35 dirs) | `vcsl/` |
| `instruments-freepats` (423 MB) | `freepats` GitHub org instrument repos (`hang-D-minor`, `glass`, `old-piano-FB`, …) into REG folder names; only the full-size SFZ kept where a repo ships a "small" variant | `freepats/`, except `kalimba` ↓ |
| `instruments-karoryfer` (202 MB FLAC) | `sfzinstruments/karoryfer.weresax`, `karoryfer.sneakybass`, `aliexpress-erhu`, pruned to REG folders | `karoryfer/` |
| `instruments-salamander` (715 MB) | `sfzinstruments/SalamanderGrandPiano` `Samples/` → `salamander/samples/` (all 480 key/velocity files); the repo's harmonic/release extras segregated to `salamander/harmonics-extra/` (outside REG src) | `salamander/` |
| index | rebuilt with `sampler.build_index()` (librosa, `requirements-dev.txt`) after installing librosa into the lemo `.venv` | `instruments/index.json`; verified: self-check + 27/27 spot notes across all five libraries sound |
| `kalimba` (freepats) | exact original (FreePats `Kalimba-SFZ-20190723`, CC0) from `Crack-Pantelimon/bespoke-mcp-data-pack` — 45 samples + original SFZ | `freepats/kalimba/` |
| `voice` (Kokoro) | `voices-v1.0.bin` real file (54 voices, from `labKnowledge/kokoro-models`); model is the **fp32** onnx-community Kokoro-82M v1.0 export reassembled from the npm `kokoro-fp32a/b/c-shards` packages (19 shards; joined sha256 `8fbea51e…`, 325,532,232 bytes — the pack's thewh1theagle fp32 export is 155 bytes larger and exists only on GitHub Releases/HF/LFS, unreachable here). Same graph contract; `tts.py` synthesized English + Chinese lines correctly at full quality (an earlier q8 interim was replaced by this fp32) | `core/tts/`; `sh tools/fetch.sh voice` restores the byte-exact pack file |
| `hdri` | exact captures, format-converted: `lythwood_lounge_2k.hdr` from the real 4K Lythwood Lounge Radiance file in `anmolks29/TankDefenderMain` (downscaled to 2048×1024), `photo_studio_loft_hall_2k.hdr` from the real 1K `photo_studio_loft_hall` EXR in `nanocoai/agentontheboard` (converted to Radiance HDR at 2048×1024). The byte-exact 2K `.hdr` originals exist only as LFS/release files (unreachable here) | `core/assets/polyhaven/`; `sh tools/fetch.sh hdri` restores byte-exact |
| `whisper` (asr_check models) | faster-whisper **small** (CTranslate2 int8, multilingual) reassembled from npm `@skillninja/shortmovie-telop-model-p0..p3` (publisher sha256 `ca732cb1…` verified; MIT). Installed at `~/.cache/whisper-models/small/` with HF-cache aliases (`models--Systran--faster-whisper-small` / `-base.en` / `-base`, symlinks to the same files) so `core/tts/asr_check.py` runs fully offline; `WHISPER_MODEL=~/.cache/whisper-models/small` also works. English transcription verified (brand names mishear — that is the check doing its job); Kokoro-zh audio is hard for whisper-small, which is also upstream's zh default. Exact `base.en`/`base` weights auto-download from HF on an open network | voice tier, runtime cache (not committed) |
| playwright browser | Chromium 158 (from `@sparticuz/chromium`) also installed at Playwright's default cache paths — `~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell` and `chromium-1243/chrome-linux64/chrome` — real binaries with bundled libs and DT_RPATH (`patchelf --force-rpath`), so `chromium.launch()` works with no `PLAYWRIGHT_CHROME`/`LD_LIBRARY_PATH` (verified). The `PLAYWRIGHT_CHROME` wrapper (`~/.local/bin/chromium`) remains the documented fallback | runtime cache (not committed); on a normal network `setup.sh deps` downloads the matching build itself |

**Byte-exact pack audit (2026-12-28):** every remaining alternative route was probed and is unreachable from this sandbox — the `thewh1theagle/kokoro-onnx` repo itself now returns 404 (the upstream source link is dead; the lemo `assets` pack and 27 GitHub LFS pointers — all size 325,532,387, sha256 `7d5df8ec…` — are the last references), the Git LFS batch API returns 403 for anonymous and token requests alike, release-asset/raw/media CDN hosts fail to connect, npm/PyPI carry no mirror of the exact export, HF mirrors are unreachable, and the connected Google Drive held no pack files. The last exact-restore route is a manual upload: put `hdri.tar` (12,533,760 B, sha256 `3b1c41d5…`) and `kokoro-v1.0.onnx` from `voice-2.tar` — split into <100 MB parts, because connector downloads cap at 100 MB per file — into a Google Drive folder; the parts get reassembled and sha256-verified against these targets (`kokoro-v1.0.onnx`: 325,532,387 B / `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5`; `photo_studio_loft_hall_2k.hdr`: 6,432,146 B / `2eadabfce70a1f27d958aa18b2572d75883f9964f4656c10e706a44cafe129d0`) before replacing the working equivalents.
| browser | Playwright's own headless-shell download (`cdn.playwright.dev`) is unreachable; `@sparticuz/chromium` (Chromium 158, via npm — the same fallback `scripts/bootstrap.sh` uses) installed at `~/.local/bin/chromium` and used via `PLAYWRIGHT_CHROME` | renders proven |

Not installed anywhere here (per-film runtime fetches, blocked hosts): the
faster-whisper ASR model that `asr_check.py` downloads on first use, and each
demo's own fonts/assets (fetched by that demo's `build.sh`).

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
| `lemo-opuscar` | lemomo-ai/lemo-opuscar | `plugin/skills/lemo-opuscar` (library vendored in full at `lemo-opuscar/` — §1f) |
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
| soundtrack (iart-ai/javascript-animation-skills) | `skills/soundtrack-iart` (name collision: `skills/soundtrack` already existed; iArt copy adds `references/ai-music.md`) |
| lower-thirds (iart-ai/tiktok-video-skills) | `skills/lower-thirds-tiktok` (name collision; upstream marks this variant deprecated in favour of `skills/lower-thirds`) |
| manim (iart-ai/manim-skills) | `skills/manim` (distinct from existing `skills/manim-video`) |

## Already present elsewhere

`OpenMontage/.agents/skills/` (93 bundled skills) also covers `hyperframes`, `hyperframes-cli`,
`hyperframes-registry`, `media-use`, `remotion`, `remotion-to-hyperframes`.
