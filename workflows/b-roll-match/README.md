# B-roll workflow — generate inserts for my raw footage that don't look AI-made

**Use this when the raw footage has a hole** (no shot of the product macro, the process step, the
establishing view) **and no real footage exists.** Generating is the fallback, not the default: check
own footage, then stock, then generate.

The hard part is not generating a clip — it is making that clip **survive sitting next to your real
footage**. A gorgeous AI clip that is 60 fps, razor sharp, grainless and lit from nowhere reads as
fake in one second. This workflow exists to prevent exactly that.

Installed for this job: **`skills/ai-ad-prompt-guide`** (MIT, from
[creatify-ai/ai-ad-prompt-guide](https://github.com/creatify-ai/ai-ad-prompt-guide)) — the prompt side:
SLCT framework, 5 hallucination rules, UGC/product formulas that "don't look AI generated", the
pass³ quality test, and model-specific guidance (Sora 2, Veo 3, Kling, Seedance, Nano Banana Pro).

| Job | Skill / tool | Why |
|---|---|---|
| Write the prompt | **`ai-ad-prompt-guide`** | the only skill here that is about generation prompts, and it is built around not looking AI |
| Generate / source the clip | **`media-use`** (`npx hyperframes media-use generate --type video`) · `capture-broll` (real app footage — always better than faking an app) · `generate` (ContentSkills, needs your kie.ai key) | one entry point per source type |
| De-AI post pass | **`ffmpeg-master`** + the recipe in §4 | grain, micro-shake, softness, colour, fps — the difference between "AI" and "footage" |
| Taste check | **`taste`** (`references/tells.md`) | the tells list that says what makes an edit look generated |
| Cut it in | `workflows/reference-match` (Phase 4–5) | the slot comes from a hole in the EDL, not from vibes |

Output of this workflow: `broll-brief.json` (filled from the template) + generated clips that are
**indistinguishable in a strip test** (§5).

---

## 1. Measure the raw footage first (the "according to raw video" part)

```bash
python3 workflows/reference-match/reference_match.py scan work/master.mp4 -o work/raw.scan.json
ffprobe -v error -show_entries stream=width,height,r_frame_rate,bit_rate -of default=nw=1 work/master.mp4

# colour + contrast + grain of the real footage, sampled at 3 moments
ffmpeg -hide_banner -i work/master.mp4 -vf "select='eq(n,30)+eq(n,120)+eq(n,300)',signalstats,metadata=print" -f null - 2>&1 | grep -E "YAVG|YMIN|YMAX|SATAVG|HUEAVG"

# three real frames to look at (this is what you copy, not the numbers alone)
mkdir -p work/raw-frames && ffmpeg -i work/master.mp4 -vf "fps=1/2" work/raw-frames/f_%03d.png
```

Then fill `raw_camera`, `raw_light` and `raw_look` in `broll-brief.json`. The rule:

> **Copy the raw clip's imperfections.** If the real footage is a slightly noisy phone clip with
> crushed shadows, the generated insert must be a slightly noisy phone-looking clip with crushed
> shadows. "Better looking" = "looks pasted in".

Never generate at a resolution, fps or aspect the raw footage is not: a 4K 60 fps insert inside
1080p 30 fps phone footage is the single loudest tell.

---

## 2. Write the prompt with `ai-ad-prompt-guide`

Read `skills/ai-ad-prompt-guide/SKILL.md` (Part 1) and `references/broll-generator.md`. Apply, in order:

1. **SLCT** — Subject, Lighting/Look, Camera, Technical. Fill `prompt_build.slct` first; the
   sentences write themselves from it.
2. **The 5 hallucination rules** — state spatial layout, max 3 entities, no negatives (describe what
   *is* there), anchor with a real-world reference ("lighting like an overcast north-facing window",
   not "nice lighting"), give quantities. Tick them in `anti_hallucination_applied`.
3. **Match the raw, in the prompt itself**: device class, focal-length look, depth of field, grain,
   "phone camera quality, not cinematic", the same time of day and key direction. The skill's UGC
   formulas already do this — reuse their phrasing instead of inventing new adjectives.
4. **Keep people out.** The skill's own guidance: hands-only, or blurred background, or no people.
   Faces and hands are where AI shows first; if the shot needs a face, shoot it for real.
5. **Text and logos never in the prompt** — they come as overlays in post. That is both a
   hallucination fix and a legal one.
6. **Pick the model from the matrix**, not from habit: `references/model-catalog.md` and the
   selection matrix in `SKILL.md`. Product macro from a still → image first (Nano Banana Pro), then
   animate; motion from a real photo → image-to-video beats text-to-video every time, because the
   source photo carries the real texture.

Cheapest quality jump available: **image-to-video from a real frame** of your own footage
(`--first-frame`). The model then has the real light, the real colour and the real product — it only
has to move. Note `media-use` refuses `--aspect` together with `--first-frame`, so crop the frame to
the target aspect before you pass it; `--seconds` sets the length, and every paid call is
idempotent (running it again picks up the same job instead of paying twice).

---

## 3. Generate

```bash
# sign in once: npx hyperframes auth status
# real frame as the source (best quality): crop it to the target aspect FIRST, because
# --aspect is refused together with --first-frame
ffmpeg -i work/raw-frames/f_004.png -vf "crop=ih*9/16:ih" work/gen/first-01.png

npx hyperframes media-use generate --type video \
  --first-frame work/gen/first-01.png \
  --prompt "$(cat work/prompt-01.txt)" --seconds 4 --out work/gen/01.mp4 --plan   # --plan first: prints cost
# drop --plan to actually make it. Text-to-video (no real frame): replace --first-frame with --aspect 9:16

# still first, then animate it (the skill's own recommendation for product shots)
npx hyperframes media-use generate --type image --reference work/gen/first-01.png \
  --prompt "same shot, clean background, no text or logos" --out work/gen/plate-01.png --plan
```

Alternatives, in order of preference for realism:

| Situation | Use |
|---|---|
| Real app/site/UI on screen | `capture-broll` — record it. A generated UI is always spotted. |
| Product exists physically | photograph it yourself, then image-to-video (`ai-ad-prompt-guide` model matrix) |
| Product/person does not exist | text-to-video, and plan the de-AI pass more aggressively |
| ContentSkills service is running | `generate` (needs your own kie.ai key) |

Generate **2–3 takes per slot** and keep the best after §4–§5. Never accept take 1 because it looked
nice at a glance.

---

## 4. The de-AI pass (this is the part that decides whether it works)

Run every generated clip through this before it goes near the timeline. Nothing here is cosmetic —
each filter removes a specific tell.

```bash
RAW_W=1080; RAW_H=1920; RAW_FPS=30      # from work/raw.scan.json — never guess

ffmpeg -i work/gen/01.mp4 -vf "\
scale=${RAW_W}:${RAW_H}:force_original_aspect_ratio=increase,crop=${RAW_W}:${RAW_H},fps=${RAW_FPS},\
scale=iw*0.72:ih*0.72:flags=bicubic,scale=${RAW_W}:${RAW_H}:flags=bicubic,\
crop=iw-10:ih-10:'(iw-10)/2+3.5*sin(t*6.1)':'(ih-10)/2+2.5*sin(t*4.7)',scale=${RAW_W}:${RAW_H},\
eq=contrast=1.02:saturation=0.98,\
rgbashift=rh=1:bh=-1,\
noise=c0s=6:c0f=t+u:allf=t+u" \
  -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -r ${RAW_FPS} -an work/gen/01-clean.mp4
```

What each part kills:

| Filter | Tell it removes |
|---|---|
| `scale…:force_original_aspect_ratio=increase,crop` | wrong aspect / letterboxed insert |
| `fps=${RAW_FPS}` | **60 fps smoothness** — the loudest AI tell. Match the raw rate exactly (29.97 stays `30000/1001`). |
| `scale=0.72 → back` | AI's fake 4K crispness; real phone footage is softer. 0.7–0.8 matches most raws. |
| `crop` + `sin(t)` shake | tripod-perfect stillness. Real handheld drifts; 2–4 px is enough. Locked-off raw? drop this line. |
| `eq=contrast=1.02:saturation=0.98` | the over-saturated, over-contrasted default model look. Tune to `raw_look`. |
| `rgbashift=rh=1:bh=-1` | zero chromatic fringe — cheap lenses have it, AI never does |
| `noise=c0s=6:c0f=t+u:allf=t+u` | **grainless plastic surfaces**. Temporal noise (`t+u`) matches a phone sensor better than static grain. Tune `c0s` to `raw_look.grain`; drop to 3–4 for clean footage. |
| `-crf 20 -pix_fmt yuv420p` | "too clean" bitrate feel; social platforms recompress anyway, so encode like a camera, not a master |

Then **colour-match to the raw** — measure, do not eyeball:

```bash
# means of raw vs generated (YAVG/SATAVG from signalstats), then correct the difference
ffmpeg -hide_banner -i work/gen/01-clean.mp4 -vf "signalstats,metadata=print" -f null - 2>&1 | grep -E "YAVG|SATAVG" | head -2
# apply the delta as eq=brightness=…:saturation=…:gamma=… (small steps, re-measure)
```

Extras only if the raw has them: slight bloom/halation (blur + screen blend), rolling-shutter wobble,
lens flare. Adding a "cinematic" treatment the raw does not have is how an edit starts looking like
three different videos.

---

## 5. QC — the strip test (the only honest gate)

1. `skills/ai-ad-prompt-guide` §1.6 **pass³**: physics, details (hands/text/faces/edges), brand +
   "could a viewer tell this is AI?" — recorded in `broll-brief.qc`.
2. `skills/taste/references/tells.md`: check the tells one by one and write down what you fixed.
3. **Strip test:** put 2 real clips and the generated one side by side in one strip, same size and
   speed. Show it to 2–3 people (or look at it yourself after a 10-minute break) and ask **which one
   is fake**. Give the frame a number before they answer.
4. Pass = nobody finds it, or it takes guessing. If it is found instantly: go back to §2 (prompt) and
   §4 (grain/shake/fps), in that order — a bad prompt cannot be filtered into looking real.
5. Only then cut it into the timeline (`workflows/reference-match` Phase 5) and re-run the match gate.

---

## 6. When NOT to generate

| Situation | Do this instead |
|---|---|
| The product/person exists | shoot it on a phone. 30 seconds of real footage beats an hour of prompting |
| It is an app or website | `capture-broll` — real screen recording |
| The shot is on screen for under 1 second | a still + push-in (`ffmpeg` zoompan) is undetectable and free |
| The slot is decorative (texture, gradient, light) | make it in code (`hyperframes`, `color-motion`) — no model, no tells |
| Legal risk (real person, logo, medical claim) | do not generate; overlay or redesign the shot |

**Ethics and disclosure:** no real person's likeness, no brand logo in a prompt, and check the
platform's rule on synthetic media before posting. If a generated shot is doing real work in the
edit (a product claim, a demo), say so in the delivery note — `match-report.template.md` has the row
for it.

---

## 7. One-screen summary

```
measure raw  → broll-brief.json      (resolution, fps, DOF, light, colour, grain, shake)
prompt       → ai-ad-prompt-guide    (SLCT + 5 rules + raw-matched technical line, image-to-video if possible)
generate     → media-use             (2–3 takes; capture-broll for anything real)
de-AI        → ffmpeg-master         (fps, soften, shake, fringe, grain, colour-match, encode)
gate         → pass³ + tells + strip test  (someone must fail to spot it)
cut in       → reference-match EDL   (then re-run the match gate)
```
