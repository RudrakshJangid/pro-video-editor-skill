---
name: fast-quality-edit
description: Ultra-fast, quality-gated video editing lane for this workspace. Use whenever speed matters (reels, shorts, talking-head trims, batch exports) so the edit finishes fast WITHOUT sacrificing picture, sound, caption accuracy or A/V sync. Routes to installed speed, QA, debugging and alternative-solution skills.
---

# Fast, quality-gated edit lane

**Principle: go fast on the mechanical steps, never skip the quality gates.**
Measure before optimizing; stream-copy only when it is genuinely safe; always inspect the actual encoded output before saying "done".

## 0. Setup + one-pass probe (~30 s)

```bash
<repo-root>/scripts/bootstrap.sh --check          # verify ffmpeg, ffprobe, Chromium, skills CLI
export PATH="$HOME/.local/bin:$PATH"
ffprobe -v quiet -print_format json -show_format -show_streams in.mp4
```

Probe **once** and reuse the metadata. Fix the deliverable spec up front: aspect ratio, fps, target duration, platform, language, captions, and quality bar.

If the brief is ambiguous or the obvious path looks risky, spend one round on `../discuss/SKILL.md` or `../brainstorming/SKILL.md` to lay out 2–3 genuinely different approaches with trade-offs, pick one, then move without further stalls.

## 1. Pick the fastest quality-preserving path

| Job | Fast lane | Skill(s) |
|---|---|---|
| Silence / dead-air removal | EDL from word timestamps → single-pass render | `cut-silences`, `edit-video` |
| Stutters, repeats, retakes | Mechanical candidate detection + **review-gated** cut approval | `cut-mistakes` |
| Talking-head / reel / short | Transcript-driven cut → beat sheet → verified render | `video-studio`, `short-form-edit`, `video-recap`, `edit-video` |
| Trim, concat, reframe, speed | One `filter_complex` pass, stream-copy only when keyframe-aligned | `video-studio`, root `SKILL.md` §3 |
| Captions / subtitles | Word timestamps (faster-whisper) → burn/preset style | `local-subtitle-editor`, `remotion-captions`, `whisper` |
| Titles, overlays, motion cards | HyperFrames beats + reusable style cards | `hyperframes-video-beats`, `style-library`, `video-shotcraft-pro` |
| Slow render / many clips | Sample 6–10 frames → predict → benchmark presets → chunk & resume | `render-optimisation`, `local-video-toolkit` |
| Music, SFX, loudness | Beat-synced cues, level-shaped bed, -14 LUFS | `real-sfx`, `soundtrack`, `video-studio` |
| Colour / look | LUT or measured eq; never crush gradients | `color-motion`, `media-use`, `banding-check` |

**Speed rules that do not damage quality**

1. Probe once; batch independent shots with `xargs -P` (or `dispatching-parallel-agents` for independent agent investigations).
2. Use `-c copy` **only** when cuts land on keyframes and no filter is applied. Otherwise re-encode **once** with `libx264 -preset fast -crf 18-20` (AAC 128–192k, `-movflags +faststart`). Never chain lossy intermediate renders.
3. Combine cuts, filters and overlays into a single `filter_complex` pass.
4. Draft at reduced resolution / fast preset for review; final at full resolution CRF 18–20. **Never ship the draft.**
5. Try hardware encoders (`h264_nvenc`, `h264_videotoolbox`, `h264_qsv`) only after `render-optimisation` benchmarks show equal visual quality at the target bitrate.
6. Do not claim a render is faster or done until it is timed on this machine and the file exists.

## 2. Quality gates (mandatory before delivery)

| Gate | What it catches | Skill |
|---|---|---|
| Technical | codec, resolution, fps, duration, audio stream, black/frozen/corrupt frames | `ffprobe`, `render-optimisation` (`find_bad_frames.py`), `character-animation-qa` |
| Edit / cuts | clipped words, bad jump cuts, missing emphasis | `voice-cut-check`, `cut-mistakes` |
| Text | on-screen reading time, safe zones, caption legibility | `reading-time-gate`, `quality-check` |
| Colour | banding in dark gradients / glows after compression | `banding-check` |
| Motion | frame-rate judder, interpolation need | `frame-rate-interpolation` |
| Sound | loudness (~-14 LUFS), clipping, A/V sync, cut-boundary clicks | `video-studio`, `real-sfx` |
| Cover | representative poster frame | `poster-frame` |
| Visual | actually inspect sampled frames and listen across cut boundaries | `verification-before-completion`, `quality-check` |

A failed gate sends you back to the **earliest** stage that caused it (source → EDL → filter → encode), then re-run every affected gate. Fast never means shipping a broken edit.

## 3. Bugs and unexpected failures

Use `debug` (reproduce → trace → localize → root cause → minimal fix → proof) or `bug-solver-pro` (flow mapping, testable hypotheses, regression checks). For 2+ independent failures, `dispatching-parallel-agents`. Finish with `verification-before-completion`.

## 4. Alternative solutions & discovering new capabilities

`discuss` (evidence-backed option exploration), `brainstorming` (lay out approaches before committing), `six-hats` (Green hat = alternatives, Black hat = risks, Blue hat = recommendation). When a capability is missing, invoke `find-skills` — search the registry, verify install count / source reputation / security audit, then install only with user confirmation. In this sandbox `skills find` cannot reach `skills.sh`, so GitHub discovery via `gh api` is the documented fallback.

## 5. Workspace export default

1080×1920 (vertical) or 1920×1080 (landscape), 30 fps, `libx264 -preset fast -crf 18–22`, AAC 128–192 kbps, `-movflags +faststart`.
