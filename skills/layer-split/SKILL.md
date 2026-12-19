---
name: layer-split
description: Split one finished illustration (character standing art, mecha, prop) into pixel-aligned RGBA parts — hair, ears, face, clothing, limbs, tail — for Live2D-style rigs, Spine, parallax or puppet animation, using Google's Gemini image models, either free through the Antigravity CLI (agy, subscription quota) or paid per image on Vertex AI / AI Studio (about $0.05 per part). Also turns the parts into a bone rig (idle sway, breathing, blink, gestures) that plays in the bundled browser viewer and imports in Unity. Use when the user asks to separate, decompose, cut or layer an illustration into parts (파츠 분리, 레이어 분절, 파츠 분해), to rig a split character (리깅), or when a Gemini app attempt gave duplicated, redrawn or misaligned parts.
---

# Layer split (Gemini via Vertex AI or agy)

One image call per layer group, all on the source's own canvas. Then a script puts the **source's own pixels** back wherever a part is visible, so the model's paint survives only where a part was hidden. Resolution, line art and colour come from the original; the model only supplies what was occluded.

- `scripts/layer_tool.py`: `init`, `prompts`, `build`, `stack` (Pillow + numpy).
- `scripts/run_agy.py`: runs the image calls through agy (free, subscription quota, about 12 images per few hours).
- `scripts/run_vertex.py`: runs them on Vertex AI with a service-account JSON (or AI Studio with `--studio` and `GEMINI_API_KEY`). Paid per image; prints the estimate first and needs `--yes`.
- `scripts/export_rigv2.py`: turns full-canvas layers plus a bone map (`RIG_MAP.json`) into a rig folder (`manifest.json`, `rig-v2.json`, `layers/`, `expressions/`).
- `scripts/expression_patch.py`: cuts an expression patch (changed eye, mouth) out of an edited copy of the face: only the pixels that differ inside a box.
- `references/layer-plans.md`: ready plans (basic 10 parts, Live2D ~24 parts, mecha/prop) and how to order them.
- `references/prompting.md`: the prompt template, why each line is there, and the failure gallery.
- `references/rig-map.md`: how to write `RIG_MAP.json` — which bone names and layer ids make a part move, expression layers, and what to check in the viewer.
- `references/expressions-and-fixes.md`: expression patches from one edit call, in-between eye frames, emoticon faces, and fixes for hair that separates or swings too much.

## Rules

1. **Money.** With agy: never buy credits or upgrade; on a 429 / `RESOURCE_EXHAUSTED`, stop and tell the user when it resets (`agy usage`). With Vertex / AI Studio: show the estimate (`run_vertex.py` without `--yes`) and run only what the user approved; `--max-usd` (default 5) refuses bigger runs.
1a. **Credentials.** Pass a service-account JSON only by path (`--credentials` / `GOOGLE_APPLICATION_CREDENTIALS`). Never open, print, copy or commit it. Never ask the user to paste a key into the chat.
2. **One job at a time, no automatic re-runs.** Every call spends quota. Re-run a single failed or bad group only after the user agrees (`--only name`).
3. **Show the plan before generating.** The layer list, its front-to-back order and the call count are the user's call.
4. **Never read agy's private folders** (`~/.gemini/**`, credential or token files). agy copies its own outputs into `WORK/generated/`; that is the only place this skill reads images from.
5. **No `--dangerously-skip-permissions`.** `run_agy.py` passes a per-run allow list (`read_file(*)`, `command(*)`) in `--settings` only; nothing is saved to agy's settings.
6. The source image goes to Google. Don't send images the user has not cleared for that.

## Workflow

### 1. Init

```
python scripts/layer_tool.py init path/to/art.png work/art
```

Pads the source to the nearest aspect ratio the image tool accepts (1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9) and writes `work/art/source.png` and a `plan.json` skeleton. If it says the source has an opaque background, cut the background off first, or add a backmost `background` layer.

### 2. Plan

Look at the image and fill `plan.json` (`references/layer-plans.md` has templates):

- `subject`: one line describing the picture.
- `calls`: one entry per image generation. `keep` names exactly what stays; `drop` names what must go (list everything that sits on top of or touches the kept parts); `occluders` says what covered the kept parts, so the model knows where to inpaint.
- `layers`: **front to back**. Each layer names its `call`. Several small parts that never overlap (left ear + right ear, two boots) may share one call; each then needs a `box` `[x0, y0, x1, y1]` in canvas pixels (or 0..1) roughly around it.

Show the user the layer list and the number of calls. Then:

```
python scripts/layer_tool.py prompts work/art

# Vertex AI (paid): set "background": "magenta" or "green" in plan.json first
python scripts/run_vertex.py work/art --credentials KEY.json          # estimate only, spends nothing
python scripts/run_vertex.py work/art --credentials KEY.json --yes    # after the user approved the estimate

# agy (subscription quota)
python scripts/run_agy.py work/art --dry-run     # read what agy will be told
python scripts/run_agy.py work/art               # run in the background; minutes per call
```

Ask which backend the user wants if they have not said. Vertex is steadier; agy costs nothing per image but its quota is small.

### 3. Build

```
python scripts/layer_tool.py build work/art
```

For each generated image it keys the background (real alpha if agy returned it, else chroma with spill clamp), scales it to the canvas, tests a small alignment shift (kept only if pixels then agree better), splits shared calls by box, then refines:

- visible pixels of a layer = the source's pixels,
- hidden pixels = the model's inpainting, colour-matched to the visible part,
- outer silhouette alpha = the source's alpha,
- a 2 px guard around every front part's soft edge (its outline lives in the source there) and a feathered seam between source and inpainted pixels,
- whatever of the source no layer took (drop shadow, glow) becomes a backmost `residual` layer, so the stack adds back up to the source.

Shared calls are split by `box`; a component that spans two boxes (overlapping boots) is split per pixel.

Writes `layers/*.png` (full canvas), `parts/*.png` (cropped), `layers.json` (x, y, w, h, z from the back, centre pivot), `restacked.png`, `diff.png`, `contact_sheet.png`, `report.json`.

### 4. Review

Open `contact_sheet.png` and `diff.png` yourself. Read the report:

| Signal | Meaning | Action |
|---|---|---|
| `fidelity diff` > 28 on a layer | the model redrew it (style, shape or position changed) | check the part; re-run that call with a stricter `keep` |
| restack `mean diff` > 3 or `% over 24` > 2 | layers don't add back up to the source | find the hot area in `diff.png` |
| `uncovered px` large | something in the source belongs to no layer | add it to a call's `keep` |
| a part appears in two layers | `drop` was missing that part | add it to `drop` of the wrong call |
| inpainted area has new strands, straps, ornaments | invention | name the forbidden thing in `drop`, re-run |

Hand fixes: edit `layers/<name>.png`, then `layer_tool.py stack work/art` re-exports without calling anything.

Report to the user: the contact sheet, the restack numbers, how many image calls were spent, and anything flagged.

### 5. Rig (when the user wants the parts to move)

Read `references/rig-map.md` first. The rig has no hand animation: each layer moves according to its `id` and the bone names, so the map is mostly naming.

1. Write `RIG_MAP.json`: canvas size, the parts **back to front** (the reverse of `plan.json`) with ids the player recognises, and the joints read off `source.png` in canvas pixels.
2. Blink, smiling eyes and an open mouth are extra layers (`eye_close`, `eye_smile`, `mouth_open`), one image call each. Ask before spending them; a rig without them still plays.
3. Export and check:

```
python scripts/export_rigv2.py RIG_MAP.json out/rig
```

Open `viewer/index.html` from this repository (or https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/) and drop `out/rig` on it. Turn on Bones and Mesh, play each gesture, close the eyes. Fix names and joints in the map and export again; no image calls are needed for that.

For Unity, the folder imports with the Sprite Lab package: https://github.com/SkylightStudio07/SpriteLab-Packages

## Vertex facts (checked 2026-12)

- Model ids differ per project and region. List them: `genai.Client(vertexai=True, project=..., location="global").models.list(config={"query_base": True})`. Seen: `gemini-nano-banana-3`, `gemini-3-pro-image`, `gemini-3.1-flash-image`, `gemini-2.5-flash-image` (us-central1). `*-preview` names may 404.
- Output is an RGB JPG at the requested `image_size` (2K on 2:3 = 1664×2496). No alpha, so plans for Vertex use `"background": "magenta"` (or green).
- Roughly 40 s per image. Reported list prices per image: Nano Banana 3 ≈ $0.05 (2K), Gemini 3 Pro Image ≈ $0.134 (2K). A 10–14 part character costs about $0.5–2.
- A 404 or permission error costs nothing; the first real image proves access.

## agy facts (checked 2026-12, CLI 1.5.x)

- Image work runs through the built-in `image-generator` subagent → `generate_image(AspectRatio, ImageName, ImagePaths, Prompt)`. At most 3 reference images per call. The model name is not exposed.
- Default output is a 1024-class JPG. Asking in the prompt for "TRUE transparent background, alpha channel, PNG, no checkerboard" returns a real RGBA PNG (faint alpha 1..7 speckle; `build` clips it).
- Headless `-p` silently denies tools it cannot ask about and still exits 0. Without `command(*)` the run "succeeds" with no files.
- The image quota is small (about a dozen images, then a 429 with a reset of a few hours). Weekly use: `agy usage`.
- Same-canvas decomposition holds position well: a 4-layer mecha test restacked to 0.2/255 mean difference against the source.
