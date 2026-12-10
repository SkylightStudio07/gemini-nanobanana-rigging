# Prompting for layer separation

`layer_tool.py prompts` fills this template per call:

```
Layer separation of the attached illustration ({subject}).
Output exactly ONE image on the SAME canvas as the reference: aspect ratio {aspect}, the subject at the exact same position, scale and pose. Do not crop, zoom, recenter, reframe or flip.
KEEP ONLY: {keep}.
REMOVE completely: everything else, including {drop}.
Copy the kept parts from the reference exactly: same line art, colors, shading, highlights and details. Do not redraw, restyle, recolor, simplify, or add anything that is not in the reference (no new strands, accessories, straps or ornaments).
Where a kept part was hidden behind something that is now removed ({occluders}), continue it naturally so it looks complete, matching the visible part; change nothing else.
Background: TRUE transparent background, alpha channel, PNG, no checkerboard pattern.
No text, no watermark, no signature, no border, no drop shadow.
```

## Why each line is there

| Line | Failure it prevents |
|---|---|
| same canvas, position, scale, pose; no crop/zoom/recenter | The model "helpfully" centres a small part (an eye, a boot) and fills the frame with it. Alignment is then lost. |
| KEEP ONLY + names | Vague words ("hair layer") make it group by material: tail fur went into the hair layer. |
| REMOVE ... including {drop} | Without naming them, things in front of the kept part stay (hair over a jacket collar, a hand over the hip). |
| copy exactly, no redraw | Otherwise each layer is a new painting: the base layer kept a full head of hair while the hair layer had different hair. |
| no new strands / accessories | Inpainting likes to add a long lock or a strap where it had to fill a hole. |
| continue hidden parts naturally | Without it the hidden area stays a hole or is filled with background. |
| transparent PNG | In agy this switches the output from JPG to real RGBA. |
| no watermark, no text | Name tags and signatures get copied into every layer otherwise. |

## Per-call choices

- **One reference only: the original.** Never feed a previous layer back in. Errors compound.
- **One call = one image.** Asking for "all layers" in one go is what produced the mess in the gallery below.
- **Order the calls front to back.** Write `drop` for a back layer by listing everything in front of it.
- **Background:** keep `alpha` unless agy stops returning PNG. Then use `magenta` (`#FF00FF`) for warm/neutral palettes, `green` for pink/purple ones. Never black or white: they collide with line art, black clothes and white shirts.
- **Small parts:** group several small non-overlapping parts in one call (ears, boots, hands) and give each a `box`. A lone tiny part is more likely to be re-centred.

## Failure gallery (Gemini app, one request "separate the parts")

1. Backgrounds differed per output: white, black, white. No transparency.
2. The body layer still had the whole head of hair and ears; the hair layer had them again.
3. The tail was put in the hair layer.
4. The hair layer grew a long side lock that does not exist in the original.
5. The jacket was reshaped where the body used to be; sleeves ended in odd cuffs.
6. A watermark star in a corner of every output. Check the corners of agy outputs too; if one appears, erase it from that layer (it is outside the subject) and run `stack`.

Canvas size and position were preserved, which is why the same model works once each layer is asked for separately.
