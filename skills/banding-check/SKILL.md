---
name: banding-check
description: Measure color banding (visible rings and steps in dark gradients, glows, vignettes and skies) in a video with Netflix's CAMBI index after a streaming-class VP9 encode, and apply a fix that survives compression. Use before uploading dark or gradient-heavy video, when a gradient looks fine in the editor but shows rings on YouTube, or when adding grain to a background.
---

# Banding check

```bash
python <skill-dir>/scripts/banding_check.py video.mp4 --start 600 --dur 6
```

Needs ffmpeg built with libvmaf. Prints the CAMBI index of a slice before and after a VP9 encode at
2.5 Mbps and 1080p. Exit 1 when the encoded mean is over `--max` (default 5).

Reading used here: under 5 no visible banding, 5 to 10 mild, over 10 obvious. Measure three or four
slices of a long video, always including its darkest gradient.

## The fix, measured

Dark radial gradient, 8-bit, near black with a warm glow:

| Background | CAMBI after VP9 |
|---|---|
| Plain gradient | 22.1 |
| Fine grain that changes every frame | 18.3 |
| Dither below one 8-bit level | 21.8 |
| Static coarse texture (gaussian, sigma 3 px, +-2 levels) | 0.15 |

And in a browser-rendered scene (Remotion):

| Grain layer | CAMBI after VP9 |
|---|---|
| `mix-blend-mode: overlay`, `baseFrequency` 0.9, 5.5% | 20.7 |
| `mix-blend-mode: normal`, `baseFrequency` 0.25, 5%, static | 0.31 |

1. The rings are born at render, in the 8-bit gradient. Fix the source, not the upload settings.
2. Fine animated grain is removed by the encoder. Coarse static texture survives.
3. `overlay` grain does almost nothing near black, because overlay multiplies by the base color.

```html
<svg width="0" height="0"><filter id="grain">
  <feTurbulence type="fractalNoise" baseFrequency="0.25" numOctaves="2" seed="11"/>
</filter></svg>
<div style="position:absolute;inset:0;filter:url(#grain);opacity:.05;mix-blend-mode:normal"></div>
```

The price: a normal blend lifts the blacks (mean luma 14.1 to 17.5 in that scene). Whether the haze is
acceptable is a design decision. Measure your own scene again after adding it.

## Limits

- The encode approximates a platform; it is not YouTube's encoder.
- The numbers above come from one set of scenes. Use them as a direction, not as a promise.
- CAMBI measures banding only. GREEN says nothing about blocking, blur or noise.
