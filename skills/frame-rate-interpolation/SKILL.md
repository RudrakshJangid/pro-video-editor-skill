---
name: frame-rate-interpolation
description: Convert 24 fps clips, including AI video from Kling, Veo, Runway or Flow, to 30 or 60 fps with RIFE motion interpolation instead of duplicated frames, keeping duration and audio. Use before cutting 24 fps footage into a 30 or 60 fps timeline, or when pans judder after an fps conversion.
---

# Frame rate interpolation

```bash
export RIFE_BIN=/path/to/rife-ncnn-vulkan     # or put it on PATH, or pass --rife
python <skill-dir>/scripts/rife_fps.py clip_24.mp4 clip_30.mp4 --fps 30
```

`ffmpeg -r 30` on a 24 fps clip repeats one frame in five, which shows as judder on pans and slow moves.
RIFE creates the in-between frames. Any GPU with Vulkan works. Download the binary with its models from
[nihui/rife-ncnn-vulkan](https://github.com/nihui/rife-ncnn-vulkan/releases).

Measured on one 10 s, 1280x720 clip, 24 to 30 fps:

| | Frames | Duration | Repeated frames |
|---|---|---|---|
| `ffmpeg fps=30` | 300 | 10.000 s | 60 |
| RIFE | 300 | 10.000 s | 0 |

The script keeps the color matrix and tags of the source. It refuses to overwrite a file, and writes nothing
if the duration drifts by more than about one frame.

## Look before converting a batch

Convert one clip and step through three consecutive frames of its fastest moment. Fast hands, crossing
limbs and on-screen text are where interpolation breaks. Add text after converting, not before.

## Limits

- Every frame is written to disk as PNG. Use it on clips, not on whole films.
- A clip with cuts inside gets a blended frame at each cut. Split it first.
- Uneven frame timing and HDR input are refused. Phone and screen recordings are often uneven. AI clips that
  declare 60 fps but hold 24 evenly spaced frames per second are accepted, with their real duration.
- The output is 8-bit H.264 yuv420p.
