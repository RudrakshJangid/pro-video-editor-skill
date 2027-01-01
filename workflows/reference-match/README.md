# Reference-match workflow — edit my raw footage exactly like this reference video

**Use this when the person gives two files: a reference video and their own raw footage, and
wants the raw footage cut the way the reference is cut.** The reference supplies the **form**
(clock, rhythm, framing, grade, type, captions, sound placement); the raw footage supplies the
**content** (their face, product, words). Never copy the reference's footage, music, logo or
script into their video, and never rebuild the reference itself — that is `reverse-any-video`'s
job, and only when the reference *is* the deliverable.

> **First read [`../../RULES.md`](../../RULES.md)** — the user's locked rules (captions never on the
> face, never copy the reference's SFX/music, always the 10 mandatory effects, always the best b-roll).
> This workflow implements them; the gates below are those rules made checkable.

Files in this folder:

| File | What it is |
|---|---|
| `reference_match.py` | The measuring tape. `scan` a video into numbers, `check` your output against the reference, `lint-edl` the plan, `check-effects` the 10 mandatory effects. Pure python except `scan`. |
| `style-spec.template.json` | The contract. Fill it from the reference in Phase 2; Phases 4–8 read it, Phase 9 gates on it. |
| `edl.template.json` | The edit decision list. What actually gets rendered in Phase 5. |
| `EFFECTS.md` + `effects.json` | The 10 mandatory effects: recipes, placement, density guard, SFX pairing. |
| `scripts/caption_placement.py` | Picks a caption band that never touches the face (HR-2). |
| `scripts/cue_sync.py` | Proves every SFX is on its frame and no SFX is decoration (HR-4). |
| `scripts/render_effects.py` | Draws the 5 graphic effect layers (02/05/06/07/09) as PNGs — **no browser needed** — with face-aware placement. |
| `scripts/auto_track.py` | Tracks a subject through a shot (opencv) → keyframes for 04 and 08. |
| `tests/ffmpeg-recipes.sh` | Runs every effect recipe on generated footage and asserts the result is real. |
| `match-report.template.md` | What to hand over with the video. |

---

## TL;DR — the whole job in six commands

```bash
./scripts/bootstrap.sh --with-whisper                       # 0. tools
python3 workflows/reference-match/reference_match.py scan reference.mp4 -o ref/reference.scan.json   # 1-2. measure
#    then: reverse-engineer (frame sheets) -> style-spec.json
ffmpeg ... && faster-whisper ...                            # 3. conform raw + transcript
#    then: fill edl.json from the reference's shot list
python3 workflows/reference-match/reference_match.py lint-edl edl.json --ref ref/reference.scan.json --check-files  # 4. gate
#    5-8. assemble, grade, type/captions, sound (skills in §0)
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json final.mp4 --spec style-spec.json  # 9. gate
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json   # 9. all 10 effects (HR-6)
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx  # 9. sync (HR-4)
```

`check` exits `1` on a mismatch, so it works as a hard gate in a loop or a script. `selftest`
proves the gate itself is working before you trust it.

---

## 0. The skill budget — exactly one skill per job

The repo has 138 skills. For this task, **only these are in play**; picking one of each is what
keeps the result consistent. If two skills are listed for a job, the first is the default and the
second is the fallback when the first cannot run (missing tool, wrong format).

| Job | Skill (use this) | Why this one | Fallback |
|---|---|---|---|
| Measure the reference | `reference_match.py` (this folder) + `npx hyperframes measure cuts` | numbers, frame-accurate, repeatable | `ffmpeg-master` (scene filter) |
| Read the reference (meaning) | **`reverse-engineer`** | self-contained frame-by-frame breakdown: hook, style, colours, type, captions, transitions, sound, pace → reusable report | `rea-video` (only if its `rea-video` CLI is installed; its `references/*` are not shipped) |
| Shot geometry & frame sheets | **`shot-composition`** | grids, safe areas, camera moves, plus `scripts/contact-sheet.sh`, `probe-mp4.sh`, `seek-shot.sh` | — |
| Taste / art direction | **`taste`** | stops the "AI-made" look: type, colour, layout, motion, tells | `motion-art-direction` |
| Raw footage conform & assemble | **`ffmpeg-master`** | codecs, `filter_complex`, fps/size conform, hardware accel | `pro-editor` (OpenVibeCut runtime), `weftcut-mcp-editing` (desktop app only) |
| Transcript with word timestamps | **`video-editing`** | faster-whisper word timestamps + the cut-on-timestamp method | `whisper` |
| Rhythm, J/L cuts, speed ramps | **`beat-sync-editing`** | the editing-rhythm skill: cut on beat, match cuts, retiming, timeline planning | `pro-editor` `references/cutting.md` |
| Hook & retention order | **`pro-editor`** | retention hooks, speech-synced cuts, reframing, word-timed captions | — |
| Grade / look | **`color-motion`** | grade for mood, OKLCH palettes, interpolating colour, management | `ffmpeg-master` (`eq`, `curves`), `media-use` (`luts/`) |
| Reframe to the reference aspect | OpenMontage `auto_reframe` | active-speaker crop | `ffmpeg-master` (scale+crop) |
| Type / titles / straps | **`kinetic-typography`** (motion text) · **`lower-thirds`** (name straps, bugs) | measured ink boxes, reveal recipes, alpha WebM/ProRes output | `hyperframes` |
| Captions on screen | **`remotion-captions`** | word-timed captions in React; matches burned-in caption styles | `lower-thirds` + HTML overlay, `ffmpeg` `subtitles=` |
| Any HTML/GSAP motion scene | **`hyperframes`** + **`hyperframes-cli`** | render MP4 from HTML; `measure`/`diff`/`check`/`render` | a HyperFrames block skill, if the reference scene is one of the 7 |
| BGM that fits the cuts | **`soundtrack-iart`** | code-synthesised or library score, plus `scripts/sync-check.mjs` (cuts land on the beat, no startle) | `media-use` |
| Levels, risers, hits, SFX | **`sound-design`** (`scripts/sound_measure.py`) | structured loudness pass on a locked cut | `media-use` (ships `audio/assets/sfx/*.mp3`), `ffmpeg` `loudnorm` |
| Missing b-roll of a real app/site | **`capture-broll`** | real recordings instead of pretending | — |
| QC of the finished file | `reference_match.py check` + `visual_qa` + `video-delivery-specs/references/qc-checklist.md` | numbers first, then eyes | `quality-check` (ContentSkills service only) |
| The 10 mandatory effects | **`EFFECTS.md`** recipes: `hyperframes` (HTML/GSAP scenes), `lower-thirds` (alpha overlays), `kinetic-typography` (text), `ffmpeg-master` (frame-level 01/03/10) | fixed recipes beat invention, and they are already tuned to be face-safe |
| Caption band that avoids the face | **`scripts/caption_placement.py`** | HR-2 as arithmetic, not judgement |
| SFX/BGM from the user's library, in sync | **`assets/sfx/`** + `scripts/cue_sync.py` | HR-3/HR-4: never the reference's audio, every cue within ±2 frames |
| Platform specs before export | **`video-delivery-specs`** | Reels/TikTok/YouTube bitrates, safe areas, repurposing | root `SKILL.md` §3 export spec |

**Do not reach for these on this task** (wrong tool, pruned, or broken — the whole point of the
prune): `reverse-any-video` unless the reference itself must be rebuilt as a HyperFrames project;
`make-video` / `edit-first-draft` / `apply-graphics` / `quality-check` unless the person actually
runs the ContentSkills MCP service; `style-sampling` (makes a *new episode* in a style, does not
match a specific video); `ascii-video`, `manim-video`, `loudness-only ffmpeg one-liners` — none of
them measure, so they cannot match.

**One agent holds the whole film.** Do not fan out a subagent per shot: the match lives in the
cross-shot rhythm, and subagents lose it. Subagents are fine for isolated read-only jobs (one
frame sheet, one transcription) whose result you fold back in.

---

## 1. Phase 0 — Intake (5 minutes, do not skip)

```bash
./scripts/bootstrap.sh --with-whisper     # ffmpeg, chroma, faster-whisper (~3 min)
export REMOTION_BROWSER_EXECUTABLE="$HOME/.local/bin/chromium"
export HYPERFRAMES_BROWSER_PATH="$HOME/.local/bin/chromium"
```

Ask exactly three things, then start (do not stall on more):

1. **Which parts are fixed?** ("same everything", or "same cut rhythm but my own colours/fonts").
2. **Where will it be posted?** — this sets aspect, duration ceiling and safe areas.
3. **Rights:** "this reference is mine / licensed to copy the edit, not the content" — yes/no.

Record the answers in `style-spec.json` → `meta`, `legal`. If rights are "no", keep the *form*
only (timing/framing/motion) and say so in the delivery note.

**Gate G0:** both files exist and play, target platform known, rights recorded.

---

## 2. Phase 1 — Measure the reference (numbers, not opinions)

```bash
mkdir -p work ref
python3 workflows/reference-match/reference_match.py scan reference.mp4 -o ref/reference.scan.json
# motion-graphics reference? prefer the frame-accurate cut list:
npx hyperframes measure cuts reference.mp4 > ref/cuts.json
python3 workflows/reference-match/reference_match.py scan reference.mp4 \
        --cuts-file ref/cuts.json -o ref/reference.scan.json

# frame sheets: 8 frames per shot, one PNG per shot
bash skills/shot-composition/scripts/probe-mp4.sh reference.mp4
bash skills/shot-composition/scripts/contact-sheet.sh reference.mp4 8 ref/frames
```

`scan` writes: duration, fps (NTSC keeps `30000/1001`), size/aspect, cut list, shot lengths,
mean/median shot length, a 10-bucket **rhythm profile** (the *shape* of the pacing) and integrated
loudness. Read `ref/reference.scan.json` — those numbers are the target for everything later.

**Gate G1:** `ref/reference.scan.json` exists, `shot_count ≥ 2`, `mean_shot_s` is plausible, and
you have looked at the frame sheets (identify false cuts: flashes and whips).

---

## 3. Phase 2 — Read the reference (meaning) → fill the style spec

Follow `skills/reverse-engineer/SKILL.md` end to end. It reports, frame by frame: the hook (first
3 s: what is shown, said, done), colours, type, captions, layouts, graphics, transitions, sound,
pace. Then, per shot, transcribe into `style-spec.json`:

- `clock.shots[]` — one row per shot from `reference.scan.json`: role, framing, camera move,
  on-screen text, transition in, speed, the sound event. **Copy `start_s`/`end_s` from the scan,
  never from memory.**
- `grade` — look, contrast, saturation, temperature, grain; save 3 stills to `ref/frames/grade_*.png`.
- `typography` — size text **from its ink**, not by eye (`skills/reverse-any-video/references/match.md`
  §Size, type and position: crop the line, compare ink boxes, fix size then tracking, then weight;
  name the substitute font).
- `captions` — style, cadence, max words, highlight colour, position, safe area.
- `sound` — BGM genre/BPM/mood, SFX cues with the frame event they land on, loudness target.

Where the reference is ambiguous, put `null` and add a line to `open_questions` — ask once, in one
message, not per field.

**Gate G2:** every field in `style-spec.json` traces to `reference.scan.json`, a named frame, or
`open_questions`. No field filled "because it usually is".

---

## 4. Phase 3 — Audit and prepare the raw footage

```bash
# one master, one rate, one size, one colour space — before any creative work
ffmpeg -i raw/IMG_0001.MOV -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" \
       -c:v libx264 -preset fast -crf 18 -c:a aac -b:a 192k -movflags +faststart work/master.mp4
ffprobe -v error -show_streams -show_format work/master.mp4 | head -40   # verify, do not assume

# word timestamps (needed for speech-synced cuts and word-by-word captions)
#   follow skills/video-editing/SKILL.md (faster-whisper) -> work/transcript.json
```

Rules that save hours later:

- Conform **to the reference's fps and aspect**, not to the phone's default. If the raw is 60 fps
  and the reference is 30, conform now; mixed rates are visible at every cut.
- Keep the raw audio as one continuous track; cut picture against it, mute clip audio in the
  timeline (see `reverse-any-video` §"The sound is the original's" for the principle).
- Record each source's usable in/out range and any bad frames (shakes, blurs, dead air) in
  `work/sources.json` — the EDL may not source outside it.
- Raw from a URL, or need an insert that does not exist? `clipper` (long link → vertical clips) /
  `capture-broll` (real screen recordings). Do not fake product footage with stock.

**Gate G3:** `work/master.mp4` is 1 fps, 1 size, plays to the end; `work/transcript.json` covers it;
`sources.json` lists usable ranges.

---

## 5. Phase 4 — Build the EDL (the actual "same to same")

This is the step that makes it a match: **copy shot *n*'s form from the reference onto the best
available stretch of raw footage of the same length.**

1. Open `edl.template.json` → `timeline[]`. For each reference shot, pick the raw stretch whose
   content best plays that shot's *role* (hook/setup/proof/turn/payoff/CTA) and whose length fits
   its `len_s` (or plan a speed ramp: `beat-sync-editing`).
2. Snap cuts to speech: `video-editing` word timestamps. If the reference cuts mid-phrase, cut
   mid-phrase at the same word offset (±1 frame). If it cuts on a beat, cut on the beat
   (`beat-sync-editing`).
3. Choose the *transition the reference uses* at that boundary — J-cut/L-cut included — with its
   frame count (`transition_frames`); a 4-frame dissolve must be 4 frames, not "a dissolve".
4. Frame the shot the way the reference frames it: same framing, same camera move
   (`shot-composition`); where the raw cannot move, get the move by push-in on the still
   (`reframe.mode = punch-in`).
5. Fill `word_timed_cuts.snapped_cuts` as proof, then `checks.*`.
6. **Plan the 10 mandatory effects here** (not later — they cost timing): pick a home for each in
   `effects-plan.json`, following the density guard in `EFFECTS.md` (≥2.5 s apart, off the face, off the
   caption band, never two on one frame unless paired on different layers). Every effect gets a frame
   number and an SFX from the library.
7. **Write the event list and cue map** here too: `events.json` (every cut, text pop, effect hit,
   whip) and `cues.json` (one cue per event, ±2 frames). The sound pass in Phase 8 only mixes what
   this map says — it does not invent cues.

**Gate G4:** run the linter before rendering — it catches gaps, overlaps, an incomplete row, a
missing source and a wrong shot count in one second:

```bash
python3 workflows/reference-match/reference_match.py lint-edl edl.json \
        --ref ref/reference.scan.json --spec style-spec.json --check-files
```

`READY` (exit 0) means: rows continuous over `0 .. clock.duration_s`, `len_s` agrees with in/out,
every row filled with real numbers, every source file present, and the duration / shot count /
mean shot length land inside the reference's tolerances. `NOT READY` (exit 1) is not negotiable —
fix the EDL, do not render.

---

## 6. Phase 5 — Cut and assemble

```bash
# per-shot extraction + concat via filter_complex (exact frames, no re-encode drift)
#   build the command from the EDL, one trim per row, then:
#   -filter_complex "[0:v]trim=start=12.4:end=13.4,setpts=PTS-STARTPTS[v0]; ... [v0][v1]concat=n=N:v=1:a=0[v]"
# follow skills/ffmpeg-master/SKILL.md for the filtergraph; write the command to work/build.sh
```

- Render a **half-size draft first** (`scale=540:960`): the rhythm is judged in motion, and drafts
  cost a tenth of the time.
- Keep `work/build.sh` generated from the EDL, so a timing fix is a one-line change plus a re-run —
  never a manual re-trim.
- Runtime check right after the first draft:

```bash
python3 workflows/reference-match/reference_match.py scan work/draft.mp4 -o work/draft.scan.json
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json work/draft.scan.json
```

**Gate G5:** `duration`, `shot count`, `mean shot length`, `rhythm shape`, `fps` all PASS. If not,
fix the EDL — do not "fix it in the grade".

---

## 7. Phase 6 — Match the look

1. Compare 3 reference stills with 3 of yours at the same shot positions, side by side.
2. Fit the grade with `color-motion` (mood, OKLCH palettes) — and measure, do not guess:
   `ffmpeg -i x -vf signalstats -f null -` for YUV averages, or match black/white points from the
   stills' histograms.
3. Apply with `ffmpeg -vf "eq=...,curves=..."` to the **whole timeline after the cut** (one grade
   for the film, not per shot) unless the reference clearly changes look per act.
4. Grain/vignette/softness: only what the reference actually has. `taste/references/tells.md`
   lists the tells that make an edit look generated — read it before adding "polish".
5. Reframe per shot for vertical: OpenMontage `auto_reframe`, then eyeball each shot's crop.

**Gate G6:** 3 side-by-side stills agree on contrast, saturation, temperature and black level; the
grade is applied film-wide; no clipped skin highlights.

---

## 8. Phase 7 — Match type, captions and graphics

- **Type**: size from measured ink boxes (`style-spec.typography`), then tracking, then weight.
  Pick the family by traits, try 2–3 candidates at the measured size, and log the substitute in
  `approximations`. `kinetic-typography` for motion text, `lower-thirds` for straps/bugs (alpha
  WebM or ProRes 4444 output).
- **Captions — never on the face (HR-2)**: choose the band with arithmetic, not by eye.
  1. Measure the face box per shot (5–8 samples; `visual_qa` or a tracker) → `faces.json`.
  2. `python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces faces.json -o work/caption-band.json`
  3. `OK` → use that y-range for the whole shot. `NEEDS_LAYOUT_FIX` → change the shot's layout
     (reframe/punch-in so the face sits in the upper 45 %, split screen, card layout). **Never** shrink
     the font to squeeze it in, and never accept "only a little overlap".
  4. Style from the reference (mode, max words, highlight colour, box/shadow); keep the whole block
     inside the platform safe area (`video-delivery-specs/references/safe-areas.md`).
- **Scenes**: anything the reference draws in HTML/GSAP → `hyperframes` (one composition per
  scene, `npx hyperframes check` before render). If a reference scene *is* one of the 7 installed
  blocks, use that block instead of redrawing it.
- **Never** bake captions into the raw master; keep them a layer (SRT or overlay) so a wording fix
  costs nothing.

- **The 10 mandatory effects (HR-6, HR-7)**: build each one from `EFFECTS.md` — as a layer, on its
  planned frame, never over the face, never in the caption band while a caption is up. 01/03/10 are
  frame filters applied before compositing; 04 is `drawbox` driven by `auto_track.py`; 02/05/06/07/09
  are drawn layers.
- **No browser? Use the layer fallback.** `scripts/render_effects.py` draws those five with Pillow
  and `ffmpeg` composites them (`EFFECTS.md` §"Without a browser", verified by
  `tests/ffmpeg-recipes.sh`). Only 08 (sign behind her) still needs a real matte, so it needs the
  API or a machine with a browser — say so at intake instead of discovering it at delivery.
  Placement is not taste: the bubble's box comes from the measured face boxes
  (`02-bubble-placement.json`), and the neon line parks in the largest face-free band.
- If a planned effect cannot fit its shot safely, move its frame — do not drop it and do not squash
  it onto the face.

**Gate G7:** `caption_placement.py` returns `OK` for every shot; `check-effects` returns `READY`;
typography ink boxes within a few px of the reference; no graphic covers the eyes/mouth/CTA; every
effect is visible once at phone size.

---

## 9. Phase 8 — Match the sound

**HR-3: the reference's SFX and music are never copied** — not the files, not the timing lifted
wholesale, not "similar enough". Match the *idea* (a whoosh at that cut), never the recording.

1. **SFX come from the user's library only**, in this order: `assets/sfx/` (their own files win) →
   `skills/media-use/audio/assets/sfx/`. The mapping per effect is fixed in `effects.json`
   (`impact-bass-1` for teal silhouette, `pop` for comic bubble, `whoosh` for whip blur, …).
2. **BGM from the library or `soundtrack-iart`** — genre/BPM/mood from `style-spec.sound.bgm`; if the
   reference's cuts land on beats, ours must too (`cue_sync.py` reports the on-beat %). Never the
   reference's track, and never a track that fights the voice.
3. **Mix to the cue map from Phase 4** — one cue per picture event, ±2 frames, no cue without an
   event. `sound-design` (`scripts/sound_measure.py`) shapes the bed per section and ducks it 4–6 dB
   under voice.
4. **Prove the sync before loudness:**

```bash
python3 workflows/reference-match/scripts/cue_sync.py check \
        --events events.json --cues cues.json --fps 30 --music bgm.json --sfx-root assets/sfx
#   "IN SYNC" required: every cue within ±2 frames, no orphan cue, no missing cue
```

5. Loudness to target, measured not guessed:

```bash
ffmpeg -i final.mp4 -af loudnorm=print_format=json -f null -   # read input_i
# -14 LUFS integrated, true peak ≤ -1 dBTP (platform standard); then re-check with scan
```

6. If the raw has no usable voice, say it and use captions + music, not a fake VO.

**Gate G8:** `cue_sync.py` returns `IN SYNC` (±2 frames, no orphans); integrated loudness −14 LUFS
(±1.5 of the target), true peak ≤ −1 dBTP, music ducked under voice, and
`skills/soundtrack-iart/scripts/sync-check.mjs` reports no startle at cuts.

---

## 10. Phase 9 — QC and deliver

```bash
python3 workflows/reference-match/reference_match.py scan final.mp4 -o work/final.scan.json
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json work/final.scan.json \
        --spec style-spec.json          # exit 1 => not deliverable
python3 workflows/reference-match/reference_match.py selftest    # sanity: the gate itself works
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json     # 10/10 effects
python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces faces.json
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30
```

Then the part numbers cannot do:

1. Open the reference and the output **side by side at the same timestamps** — every cut, plus the
   middle of every shot. HyperFrames project? `npx hyperframes diff reference.mp4 final.mp4`.
2. Run `visual_qa` (OpenMontage, zero-key) plus the `video-delivery-specs/references/qc-checklist.md`
   list: black frames, frozen frames, dead air, captions off-screen, captions on the face, wrong
   duration for platform.
3. Export per `video-delivery-specs/references/platform-specs.md`.
4. Deliver with a short note (`work/MATCH-REPORT.md`): the diff's numbers, what is exact, what is
   approximate (substituted font, re-timed shot, stock SFX), and the two or three places a human
   should look before posting.

**Gate G9 (final):** `MATCH` verdict from `check`, every G-checklist item above passed, and the
report lists the approximations. Anything else: fix and re-run — never hand over a FAIL.

---

## 11. Deliverables tree

```
ref/reference.mp4                 the reference (untouched)
ref/reference.scan.json           Phase 1 numbers
ref/cuts.json                     frame-accurate cut list (optional, motion-graphics refs)
ref/frames/shot_*.png             frame sheets, 8 per shot
work/master.mp4                   conformed raw footage (1 fps, 1 size)
work/transcript.json              word timestamps
work/sources.json                 usable in/out per source
work/faces.json                   face boxes per shot (for the caption band)
work/caption-band.json            the face-free caption band per shot
effects-plan.json                 the 10 effects with frames + SFX
events.json                       every picture event (cut, text pop, effect hit)
cues.json                         one SFX cue per event, ±2 frames
bgm.json                          the bed's bpm / first beat / loudness target
style-spec.json                   Phase 2 contract (from the template)
edl.json                          Phase 3 plan (from the template)
work/build.sh                     generated ffmpeg command(s)
work/draft.mp4                    half-size rhythm check
work/final.scan.json              Phase 9 numbers
final.mp4                         the deliverable
work/MATCH-REPORT.md              exact vs approximate, and what to look at
```

---

## 12. When the raw footage cannot match the reference

| Problem | Do this (and say it in the report) |
|---|---|
| Raw is shorter than the reference | Stretch: speed ramps 0.85–1.1 on B-roll, hold the payoff shot longer, trim the reference's slowest shot. Never pad with black. |
| Raw has no equivalent of a reference shot (e.g. a product reveal) | Substitute an insert or a graphic (`hyperframes`, `lower-thirds`); for a generated insert use `workflows/b-roll-match/README.md` (prompt + de-AI pass + strip test) so it does not read as AI. If impossible, drop the shot and **re-time the surrounding shots** so the rhythm profile still matches. |
| Different fps (60 vs 30) | Conform to the reference's rate in Phase 3. Mixed rates read as "amateur" at every cut. |
| Raw audio is unusable | Captions + music, tighter cuts (the reference's rhythm still holds); state that no VO was added. |
| Reference is motion graphics, raw is a talking head | Copy the clock and the text/graphic beats onto the head, not the graphics' geometry; `lower-thirds`/`kinetic-typography` for the overlay layer. |
| Reference uses music we cannot license | Same BPM and mood from `assets/music` / `media-use` / `soundtrack-iart`; keep every SFX hit on the same frame (HR-3: never the reference's track). |
| There is no face-free caption band for a shot | Change the layout for that shot (reframe so the face is upper-45 %, split screen, card), then re-run `caption_placement.py`. Shrinking the font or accepting overlap is not an option (HR-2). |
| Runtime is too short to space 10 effects | Pair them on one moment across different layers (`--allow-pairs`): whip-blur+negative-flash on a cut, marker-circle+comic-bubble on a word. Dropping an effect is not an option (HR-6). |

---

## 13. Five mistakes this workflow exists to prevent

1. **Editing by feel first, measuring never** — then "close enough" is 4 seconds long and the
   rhythm is gone. Measure (Phase 1) before cutting (Phase 5).
2. **Rendering before the EDL is complete** — every manual re-trim is a chance to drift from the
   reference's clock.
3. **Grading per shot** — the reference has one look; per-shot grades make it look assembled from
   three videos.
4. **Eyeballing type size** — a 4% size error on a headline is the most visible mismatch there is.
   Measure ink.
5. **Calling it done on numbers alone** — `MATCH` on paper with the caption on the chin is still a
   fail. Side-by-side, then deliver.
