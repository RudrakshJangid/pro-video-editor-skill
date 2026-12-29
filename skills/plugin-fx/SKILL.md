---
name: plugin-fx
description: The looks and motion effects of the big After Effects / Resolve plugin suites (Magic Bullet, Sapphire, Continuum, Deep Glow, Glitchify, Shooter Suite, ReTimer) rebuilt as tested FFmpeg filtergraphs. Use when asked to "apply your plugins", "make it cinematic", "add glow / film burn / glitch / VHS", "slow motion", "grade this raw video", or when a client references an AE plugin by name.
version: 1.0.0
---

# plugin-fx — plugin looks that actually run here

**Read this first if the user asks you to "install their AE/Resolve plugins".**
This sandbox is headless Linux with FFmpeg, Remotion and HyperFrames. There is no
After Effects, no DaVinci Resolve, no Wine, and no route from the sandbox to
`drive.google.com` (only GitHub, npm and PyPI are reachable — verify with
`curl -sI https://www.googleapis.com`, which fails). A `.fxr`/`.magentypeak`/AES
installer cannot be installed here even if it could be downloaded.

What the user actually wants is the **look**, and that is reproducible with
ffmpeg alone. Use the presets below instead of the plugin, and say plainly that
the plugin binary itself is not in the pipeline.

```bash
export PATH="$HOME/.local/bin:$PATH"          # bootstrap.sh puts ffmpeg here
S=skills/plugin-fx/scripts/fx.sh
$S list                                       # every preset
$S apply cine-teal raw.mp4 graded.mp4
$S apply deep-glow raw.mp4 out.mp4 --strength 0.5
$S apply cine-warm raw.mp4 out.mp4 --start 4 --duration 3     # windowed
$S overlay base.mp4 filmBurn.mp4 out.mp4 --blend screen --start 2 --duration 1.5
$S xfade clipA.mp4 clipB.mp4 out.mp4 dissolve --duration 0.6
```

## Plugin → local preset

| The plugin they named | Preset(s) here | Notes |
|---|---|---|
| Red Giant **Magic Bullet Looks / Mojo / Color** | `cine-teal`, `cine-warm`, `cine-night`, `bleach`, `vintage-16mm`, `korean-drama` | `curves` + `colorbalance` + `eq`; no node UI, one command |
| Red Giant **Denoiser / DenoiseNT** | `clean-corp` (`nlmeans`) | `nlmeans=s:7` for heavy grain, `smartblur` for skin |
| Boris FX **Sapphire** S_Glow / S_Bloom / S_ColorBoost | `glow-soft`, `deep-glow`, `lens-flare-wash`, `rgb-split` | bloom = blurred copy screen-blended |
| aescripts **Deep Glow** | `deep-glow` | 3 blur stages (σ 8/24/52) at falling opacity — the multi-stage trick that makes Deep Glow look soft instead of milky |
| Boris FX **Continuum** (Stylize, Light, Image Processing) | grades + `light-rays` + `sharpen-up` | `light-rays` = 3×3 edge kernel then wide blur |
| **Glitchify** / S_Physical | `broken-signal`, `rgb-split`, `datamosh`, `vhs` | `vhs` has real scanlines (`drawgrid h=3`) + `tmix` chroma smear |
| Red Giant **Shooter Suite** (Frame Fixer, Motion Blur) | `film-blend`, `shutter-180`, `stabilize`, `slowmo-2x/4x` | `deshake` only — no planar/point tracking |
| ReTimer / Twixtor | `speedramp`, `slowmo-2x`, `slowmo-4x` | optical flow via `minterpolate`, ~15–40× realtime |
| Element 3D, Particular, World, **Flow** | *not here* | use `threejs-animation`, `shader-glsl`, `particle-system`, `remotion` — ffmpeg has no 3D geometry |
| Resolve title/transition packs (TWXITOR, etc.) | `$S xfade …` + `kinetic-typography`, `lower-thirds`, `logo-animation`, `hyperframes` | see transition list below |
| Film burns, light leaks, ink/paper overlays | `$S overlay` | the user's Drive folders **FILM Burns**, **Textures**, **Overlays and Textures**, **INK Transition**, **Paper Crumple Assets**, **Motion Backgrounds** are exactly these — see skill `drive-library` |

`xfade` transition names that were verified working: `fade fadeblack wiperight
slideup circleopen dissolve pixelize hlslice radial` (ffmpeg ships ~50 more —
`ffmpeg -h filter=xfade` prints the full enum).

## Verified on this machine

All 22 presets + `overlay` + `xfade` + windowed apply + `--strength` render clean
on ffmpeg `n9.0.2` with a 640×360/30 test clip (`scripts/selftest.sh`). Mean luma
(YAVG) and mean saturation (SATAVG) measured with `signalstats` over the whole
clip — this is how you prove a grade did what you claimed instead of guessing:

| | src | cine-teal | cine-warm | cine-night | clean-corp | bleach | vintage-16mm | korean-drama |
|---|---|---|---|---|---|---|---|---|
| YAVG | 125.3 | 124.2 | 98.4 | 119.2 | 125.8 | 120.5 | 83.1 | 133.5 |
| SATAVG | 111.9 | 103.7 | 74.9 | 85.5 | 111.7 | 55.4 | 52.3 | 105.8 |

| | glow-soft | deep-glow | light-rays | flare-wash | rgb-split | datamosh | vhs | broken-signal |
|---|---|---|---|---|---|---|---|---|
| YAVG | 138.9 | 150.8 | 129.4 | 132.8 | 126.0 | 126.2 | 115.4 | 126.3 |
| SATAVG | 108.7 | 105.6 | 104.8 | 109.2 | 108.1 | 109.7 | 100.5 | 129.3 |

Reading it: a grade that does not move YAVG/SATAVG at all did nothing — check the
preset name before blaming the footage. Motion presets (`shutter-180`,
`film-blend`, `stabilize`, `sharpen-up`, `speedramp`, `slowmo-*`) leave luma
untouched by design.

## Picking a look for raw footage

Decide from measurements, not vibes. Probe first:

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,codec_name,pix_fmt -of default=nw=1 IN
ffmpeg -hide_banner -nostats -i IN -vf signalstats,metadata=print:key=lavfi.signalstats.YAVG -f null - 2>&1 | tail -20
ffmpeg -hide_banner -i IN -af ebur128 -f null - 2>&1 | tail -12      # loudness of synced audio
```

- Talking head / phone raw, flat and noisy → `clean-corp`, then `cine-teal --strength 0.5`.
- Night / street / moody B-roll → `cine-night`; add `deep-glow --strength 0.5` for neon.
- Product, food, real-estate → `korean-drama` (lifted, soft) or `cine-warm`.
- Action, gym, gaming → `cine-teal` + `broken-signal` in a 0.3 s window on each cut.
- Flashback / memory → `vintage-16mm` + a film-burn `overlay` at the in-point.

**Order matters:** denoise → grade → glow → grain/overlays → text/captions → encode.
Glow and grain before a grade eat the grade; captions after a glow get mushy edges.
`--start/--duration` exist so a look can be a *moment* (a hit, a flashback) instead
of a whole-clip filter.

## Two presets at once

Chain by feeding output to input, and keep total strength ≤ 1.5 — each preset is
tuned to look right at full strength on its own:

```bash
$S apply clean-corp raw.mp4 /tmp/a.mp4 && $S apply cine-teal /tmp/a.mp4 out.mp4 --strength 0.7
```

Or hand-roll one graph: open `scripts/fx.sh`, copy the `VF=` line of each preset
into a single `-vf` chain.

## What ffmpeg genuinely cannot substitute

- **3D objects / cameras** (Element 3D) → `threejs-animation`, `shader-glsl`, `remotion`.
- **Particle systems** (Particular, World, Flow) → `particle-system`, `shader-glsl` (fbm flow).
- **Point/planar tracking, corner-pin, object removal** → no ffmpeg equivalent; do it in
  the browser comp (`hyperframes`, `remotion`) or hand it back to the user's NLE.
- **Neural denoise/upscale** (RealESRGAN, DenoiseNT) → only classical filters here
  (`nlmeans`, `lanczos` + `unsharp`). Say so rather than overselling.

Never claim a plugin ran. Say which preset produced which look.
