# Pro-editor kit — the type, effects and models that travel with the skill

Everything here is what a render actually loads, so a project can be re-rendered on a fresh machine
without reaching for the Drive asset library. `work/reel-001/build.py` resolves these paths first and
falls back to `contentskills/library/...` only if a tracked copy is missing.

## Type (`fonts/`) — four roles, no more

| File | Role | Used for |
| --- | --- | --- |
| `Anton-Regular.ttf` | **display** — uppercase, −0.03 em | the big red words (MASSIVE LOSS, LOSSES, behind-head type) |
| `Inter-ExtraBold.ttf` | **caption** — sentence case | the running white captions, one line at 70 % height |
| `SpaceMono-Bold.ttf` | **label** | kickers, ticker rows, "YOUR PRICE" |
| `Yellowtail-Regular.ttf` | **script accent** | one accent line per reel, never two |

All four are Google Fonts under the SIL Open Font License 1.1. The OFL texts are kept beside the
files copied from the same library folders (`anton-LICENSE.txt`, `inter-LICENSE.txt`,
`spacemono-LICENSE.txt`); `Yellowtail-Regular.ttf` carries the same licence, and its upstream
file is `themes/gta6/fonts/files/` in the Drive library.

## Sound effects (`sfx/`)

Synthesised, licence-clean one-shots (`catalog.json` describes each). The picks that earned their
place on reel-001: `impact` + `sub_drop` on the flash into a graphic, `stamp` on a hard verdict word,
`blip_up` as a behind-head word resolves, `riser` only under the red thesis card. Gains per type are
in `work/reel-001/build.py` → `sound()`. Do not stack two of the same family in one shot.

## Models (`models/`)

| File | What it does | Licence |
| --- | --- | --- |
| `face_detection_yunet_2026may.onnx` | head top / chin per shot → the head-normalised crop and the fixed caption line | OpenVINO YOLO-NAS-face sample model, Apache-2.0 (`YUNET-LICENSE`) |
| `pphumanseg.onnx` | 192×192 subject alpha → the word behind the head | PaddlePaddle pphumanseg, Apache-2.0 (`SEGLICENSE`), renamed from `human_segmentation_pphumanseg_2023mar.onnx` |
| `manifest.json`, `SEGmanifest.json` | the library manifests they arrived with, for provenance | — |

Both run offline through `opencv` / `onnxruntime`; no download happens at edit time.

## Music is *not* here

Beds stay in `skills/drive-library/music/` (17 licence-clean tracks, 13 `ok` + 4 `credit`), indexed
by `skills/drive-library/library.json` and chosen with `scripts/pick.py`. reel-001 uses
`mixkit-driving-ambition-32.m4a` — the only bed in the index that is calm enough to sit under a dry,
low-energy delivery without turning it into a trailer.
