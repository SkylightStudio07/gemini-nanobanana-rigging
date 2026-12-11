# gemini-nanobanana-rigging

A Claude Code plugin that splits one finished illustration into pixel-aligned RGBA parts (hair, ears, face, clothing, limbs, tail…) and exports them as a rig-ready folder. For Live2D-style rigs, Spine, parallax or puppet animation.

The image model is Google's Gemini image model ("Nano Banana"). Two backends are supported, and the rest of the pipeline is the same for both:

| Backend | Script | Cost | Output | Notes |
|---|---|---|---|---|
| **Vertex AI / AI Studio** | `run_vertex.py` | paid per image, about $0.05 per call at 2K | RGB JPG, keyed from a magenta or green background | stable, about 40 s per image, needs a service account or API key |
| **Antigravity CLI (`agy`)** | `run_agy.py` | no per-image billing, spends the agy subscription's image quota | real RGBA PNG when asked for | small quota (about a dozen images per few hours), headless runs can be flaky |

**[Open the viewer](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/)**: five characters rigged from this skill's output, playing in your browser. Pick one from the template list.

[![The viewer with the sample rig and its bones shown](showcase/viewer.png)](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/)

The viewer with bones shown. The names on the bones are what decides how each part moves.

[한국어 README](README.ko.md)

## Showcase

Five characters from the author's game. Each started as a single finished illustration, was split into layers with this skill, and was rigged in Unity from the exported folder: breathing, blinking, hair sway and small gestures.

| Lobby | Armory |
|---|---|
| ![Rigged character in the lobby screen](showcase/lobby.gif) | ![Rigged character in the armory screen](showcase/armory.gif) |

| Shop | Archive |
|---|---|
| ![Rigged character in the shop screen](showcase/shop.gif) | ![Rigged character in the archive screen](showcase/archive.gif) |

![Rigged character in an in-run event screen](showcase/blessing.gif)

## How it differs from "ask the model for all the layers"

1. **One image call per layer group**, each on the source's own canvas, always with the original as the only reference.
2. **The original's pixels win.** Wherever a part is visible in the source, the script copies the source pixels into that layer. The model's paint survives only where the part was hidden (inpainting), colour-matched to the visible part. Resolution, line art and colour stay the original's.
3. **It checks itself.** Restacking all layers is compared against the source (`diff.png`, mean difference), and each layer gets a "was this redrawn?" score.

A 4-layer mecha test (agy backend) restacked to a mean difference of 0.2/255 against the source.

## What is in the repo

- `skills/layer-split/SKILL.md`: the skill Claude Code follows (rules, workflow, review table).
- `scripts/layer_tool.py`: `init`, `prompts`, `build`, `stack`. The pixel side: padding, keying, alignment, splitting, source-pixel refinement, restack check, contact sheet.
- `scripts/run_vertex.py`: runs the image calls on Vertex AI or AI Studio. Prints a cost estimate first and spends nothing without `--yes`.
- `scripts/run_agy.py`: runs the image calls through the Antigravity CLI.
- `scripts/export_rigv2.py`: turns the split layers plus a bone map into a rig folder (`manifest.json`, `rig-v2.json`, `layers/`, `expressions/`).
- `viewer/`: a browser page that plays the exported rig folder (no install, no build).
- `references/`: ready layer plans (10 parts, Live2D about 24 parts, mecha) and the prompt template with its failure gallery.

## Requirements

- [Claude Code](https://claude.com/claude-code) (the skill runs inside it; the scripts also run on their own)
- Python 3.10+ with `Pillow` and `numpy`
- One backend:
  - Vertex AI: `pip install google-genai`, plus a service-account JSON (`--credentials` or `GOOGLE_APPLICATION_CREDENTIALS`). Or AI Studio: `GEMINI_API_KEY` and `--studio`.
  - agy: the Antigravity CLI on `PATH`, signed in.

## Install

As a plugin:

```
/plugin marketplace add SkylightStudio07/gemini-nanobanana-rigging
/plugin install gemini-nanobanana-rigging@gemini-nanobanana-rigging
```

Or copy `skills/layer-split/` into `~/.claude/skills/` (or a project's `.claude/skills/`).

## Use

Ask Claude Code something like "split this character into parts for Live2D: path/to/art.png". The skill:

1. pads the image to an aspect the image model accepts and writes a `plan.json`,
2. proposes a front-to-back layer plan and shows you the number of image calls (and, on Vertex, the cost estimate),
3. runs the calls on the backend you chose, one at a time, with no automatic retries,
4. keys, aligns, splits and refines the results,
5. shows you `contact_sheet.png` and the restack numbers.

Output in `work/<name>/`:

| File | Content |
|---|---|
| `layers/*.png` | full-canvas RGBA per layer |
| `parts/*.png` | the same, cropped (8 px padding) |
| `layers.json` | x, y, w, h, z (0 = backmost), centre pivot |
| `restacked.png`, `diff.png` | all layers stacked, and the difference to the source |
| `contact_sheet.png` | every layer on a checkerboard |
| `report.json` | per-layer and restack numbers |

The scripts on their own:

```
python skills/layer-split/scripts/layer_tool.py init art.png work/art
# edit work/art/plan.json  (for Vertex set "background": "magenta" or "green")
python skills/layer-split/scripts/layer_tool.py prompts work/art

# backend A: Vertex AI (paid)
python skills/layer-split/scripts/run_vertex.py work/art --credentials path/to/key.json          # estimate only
python skills/layer-split/scripts/run_vertex.py work/art --credentials path/to/key.json --yes    # spend

# backend B: Antigravity CLI (subscription quota)
python skills/layer-split/scripts/run_agy.py work/art

python skills/layer-split/scripts/layer_tool.py build work/art
```

### Rig export

`export_rigv2.py RIG_MAP.json OUT_DIR` takes full-canvas layers and a hand-written bone map (canvas size, parts back to front, bones with parent, position and length; `hips`, `spine`, `chest`, `neck`, `head` are required) and writes:

- `layers/` and `expressions/`: each layer trimmed to its alpha box,
- `manifest.json`: part rectangles, draw order, expression overlays (e.g. closed eyes),
- `rig-v2.json`: bones and mesh settings.

The folder is the "Rigging V2" format read by the author's Sprite Lab Unity package, which lives in [SpriteLab-Packages](https://github.com/SkylightStudio07/SpriteLab-Packages). The JSON is plain and easy to read from any other importer.

### Viewer

`viewer/` is a static page that plays an exported rig folder in the browser, so you can check a rig and show it to someone without Unity. Use the [hosted copy](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/) or open `viewer/index.html` (a double-click is enough), then drop the rig folder, or a ZIP of it, onto the page.

- It rebuilds what the Unity importer builds: one grid mesh per part, two-bone skin weights chosen from the part id, and a root and tip bone for every hair and tail part.
- It plays the same motion: breathing, body and head sway, hair, ears, tails and ribbons, floating props, blinking, and the tilt and laugh gestures.
- Bone and mesh overlays, a checkbox per layer, and sliders for the motion amounts help when you are writing the bone map.
- Files are read inside the browser. Nothing is uploaded.
- On a web server, `?rig=<folder url>` or `?zip=<zip url>` loads a hosted rig. The rigs listed in `viewer/templates/index.json` appear as template buttons, each with the motion amounts it uses in the game, and the first one is loaded on its own (`?template=<id>` picks another). They are the author's game characters, there to show the format and what different rigs look like (standing, seated, tail, ribbons, floating props); they are not free art to reuse.

The sliders start at the Unity package's defaults. Amounts tuned per character in a Unity scene are not stored in the rig folder, so the viewer does not know them.

## Limits

- Vertex AI returns no alpha channel, so those plans key from a flat magenta or green background. Model ids differ per project and region; list them before the first run.
- The agy image quota is small. A 24-part Live2D split takes about 14 calls, so plan two sittings on agy.
- The agy image tool takes at most 3 reference images per call; this skill uses one.
- The source image is sent to Google on either backend.
- No PSD writer yet; `layers.json` and the PNGs import into most tools. PRs welcome.

## Safety defaults

- Vertex: nothing is spent without `--yes`; `--max-usd` (default 5) refuses bigger runs. A service-account key is passed by path only. The scripts never open, print or copy it, and `.gitignore` blocks common key file names.
- agy: never buys credits, never reads agy's private folders or credential files, never uses `--dangerously-skip-permissions`. Tool permissions are passed per run through `--settings` and are not saved.
- Both: one job at a time, a failed call stops the run, nothing is retried automatically.

## License

The code (the skill, its scripts and the viewer) is under the [MIT License](LICENSE).

The template rigs in `viewer/templates/` and the recordings in `showcase/` are artwork from the author's game. They are not covered by the MIT license and may not be reused.
