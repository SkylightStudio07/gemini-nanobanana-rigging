# Expressions and rig fixes

What worked, and what did not, while adding expressions to two rigs and repairing their hair. Read `rig-map.md` first; this file starts where a rig already plays.

## Expression patches from one edit call

A layer call redraws a feature on an empty canvas, and it rarely lands on the same pixels as the face. For a changed eye or mouth, edit the face instead and keep only what changed.

1. Crop a square around the head from `source.png` at a known offset and scale (for example 480 px of canvas scaled up to 960). Put it on a flat background.
2. One image-edit call on that crop, `1:1`, `1K`. The prompt has three parts:
   - what changes, in measurable terms: "lower the upper eyelid by a little more than half of the eye opening", "only the lower third of the iris stays visible";
   - what must not move: "keep the lower eyelid and the cheek exactly where they are", the same lash shape, thickness and colour;
   - the usual lock: "keep everything else pixel-identical: mouth, eyebrow, nose, ear, face outline, hair, skin tone, lighting, framing, scale and the flat background", plus "no thin dark outline, no stray lashes, no double lines, no text".
3. `python scripts/expression_patch.py BASE EDITED OUT.png --box X0 Y0 X1 Y1` keeps the edited pixels that differ from the base inside the box. Read the printed difference outside the box: in the runs so far it was 4 to 9 for a good edit. Lay the patch over the base and look at it before going on.
4. Scale the patch back to the canvas and add it to the rig as an expression layer, above the head and below the front hair.

A patch holds **only the pixels that differ from the open face**. Two consequences:

- Two patches drawn together mix into a face that is neither. Give every patch its own time window, with no overlap.
- Cross-fading a patch shows doubled lines (two eyelids, two mouth lines) for the length of the fade. Switch instantly. Smoothness comes from in-between patches, not from alpha.

Squashing an eye patch in code does not work either: the open eye painted on the head shows around it.

## In-betweens

Open → closed → smile in three sprites reads as a snap. One or two in-betweens of two or three frames each fix it, if they obey one rule: **an in-between must lie between its two neighbours.** A "half smile" that is as open as the resting eye makes the eye close, pop open, then narrow again. That reads worse than no in-between.

Make each in-between from the neighbour it is closest to:

| Patch | Edit from | Ask for | Hold at 60 fps |
|---|---|---|---|
| closing, halfway | the open face | upper lid a little more than halfway down, lower lid unchanged, no catchlight | 2 frames |
| closed | the open face | — | 5 to 8 frames |
| opening into the smile, halfway | the **finished smile** | keep the raised lower lid, bring the upper lid down until the opening is half of the smile's | 3 frames |
| smile | the open face | lower lid and cheek pushed up, upper lid untouched | stays |

Cut every patch against the open face, including the one edited from the smile: the head underneath is always the open face.

If only one in-between is affordable, make the one that opens into the smile.

Say "never larger or rounder than now" in the prompt. Without it the model tends to redraw a wide, lively eye.

## Whole-face emoticon expressions

A flat cartoon face (crossed eyes, a glare, swirls) is one patch that covers eyes and mouth together.

- Give each its own id (`expr_glare`, `expr_cry`) and keep them hidden; the game shows one by name. Fading these in over about 0.1 s is fine, because the patch covers the whole face area and nothing shows through. Fading out, the normal eyes appear under it for a moment; keep that fade short.
- The patch replaces cheek blush and eye shading with flat colour. That is the look; do not try to keep the shading.
- `viewer/` knows only the ids in the table in `rig-map.md` and draws any other expression layer at full strength, all at once. Leave emoticon layers out of a folder meant for the viewer.

## Hair that separates when it moves

Hair parts sway by different amounts. Wherever two of them meet edge to edge, a gap of skin or background opens.

| Seen | Fix |
|---|---|
| A gap between the fringe and a side lock | Widen the **lower** layer under the upper one: grow its alpha by 20 px or so, only where the upper layer is opaque, and fill the new pixels with the nearest hair colour of that lock. Nothing changes at rest. |
| A thin dotted line where one hair layer was cut without an outline | Feather that edge over about 5 px, only where another hair layer lies beneath it. |
| Specks along a small part (earmuff, ribbon) | Leftover fringe from the split. Erase the stray pixels outside the part's body in the layer file. |
| A wide back-hair piece tilts like a seesaw | One wide piece turns about its middle, so both ends swing up and down. Cut it into a left and a right piece and give each a `hair_<id>` bone near its own outer end. Moving the pivot of the single piece changes almost nothing. |
| An arm stays visible behind the shoulder when the body sways | The arm is one piece hanging from the torso. Split it into upper arm and forearm on their own bones. |

Asking the model for a "wider lock with overlap" returned nearly the same image. For overlap, pixel work on the existing layer is cheaper and exact.

To redo one call, rename the old `generated/<call>` file first, then run with `--only <call>`; otherwise the old result can be picked up again.

## Checking motion

A still screenshot hides all of the above.

1. Capture the real player (the viewer or the game) at 30 fps or more across the change.
2. Crop tightly on the feature and lay the frames out in order. For an eye, its size must only shrink, then only grow.
3. Look for the open eye showing around a patch, doubled lines, a colour step at the patch edge, and hair gaps at the far end of a sway.
4. Show the user a short clip (normal speed, then quarter speed), not the frame sheet alone.
