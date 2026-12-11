# Rig map

`export_rigv2.py RIG_MAP.json OUT_DIR` turns the full-canvas layers into a rig folder (`manifest.json`, `rig-v2.json`, `layers/`, `expressions/`). The folder plays in `viewer/` (browser) and imports in Unity with the Sprite Lab package (https://github.com/SkylightStudio07/SpriteLab-Packages).

Nothing in the rig is animated by hand. The player decides how each layer moves from **the layer's `id` and the bone names**. Writing the map is mostly choosing those names.

## The file

```json
{
  "canvas": [1024, 1536],
  "pixelsPerUnit": 100,
  "mesh": {"columns": 8, "rows": 8, "maxInfluences": 2},
  "parts": [
    {"id": "back_hair", "file": "art/layers/back_hair.png"},
    {"id": "face", "file": "art/layers/face_skin.png"},
    {"id": "eyewhite_1", "file": "art/layers/eye_white_l.png"},
    {"id": "eye_close", "file": "art_face/layers/eye_close.png", "expression": "eyeClose"},
    {"id": "front_hair", "file": "art/layers/front_hair.png"}
  ],
  "bones": [
    {"name": "hips", "parent": null, "x": 518, "y": 650, "length": 110},
    {"name": "spine", "parent": "hips", "x": 520, "y": 545, "length": 110}
  ]
}
```

- `canvas`: the size of `source.png`. Every layer file must be that size (use `layers/`, not `parts/`). Origin top-left, y down.
- `parts`: **back to front** — the reverse of `plan.json`. `file` is relative to the map. `id` is the name the player sees; it need not match the file name, so rename here instead of renaming files.
- An entry with `"expression"` goes to `expressions/` and is drawn as a flat overlay on the head. Put it in the list where it should be drawn (a closed eye goes above the eye layers, below the front hair).
- `bones`: `x`, `y` is the joint the bone turns around, in canvas pixels. `length` is how far it reaches toward the next joint; it only affects which pixels the bone pulls. `hips` first, parents before children.
- `mesh`: 8 × 8 is a good default. A long part that bends a lot (floor-length hair) can go higher.

## Bones

Read the joints off the picture: open `source.png`, note the pixel position of each joint.

| Bone | What it does |
|---|---|
| `hips`, `spine`, `chest`, `neck`, `head` | Required. Body sway, breathing, head follow. |
| `shoulder_l/r`, `arm_l/r`, `hand_l/r` | Arm sway, the wave gesture. Shoulder = shoulder joint, arm = elbow, hand = wrist. |
| `leg_l/r`, `knee_l/r`, `foot_l/r` | Weight shift while standing: the hips slide to one side and tilt, the feet stay. Put `foot_l/r` at the ankles; that is the spot that stays planted. |
| `skirt_c`, `skirt_l`, `skirt_r` | Skirt sway. |
| `ear_l`, `ear_r` | Animal ears that twitch now and then. Parent `head`. |
| `bust` | Follows breathing a little late. Parent `chest`. |
| `thigh_front`, `shin_swing`, `foot_front` | A crossed leg whose shin swings slowly. |
| `swing_<name>`, `swing_<name>_tip` | A tail or ribbon: the root sways, the tip follows late. |
| `flutter_<name>` | A floating prop (butterfly): drifts and flaps. |
| `hair_<part id>` | Replaces the automatic hair bone of that part, e.g. `hair_tail` with parent `hips` to hang a tail from the hips. |

`_l` is the **left of the picture** (smaller x), not the character's left. A hand or arm layer follows the arm on the side of `hips.x` its centre falls on.

Leave out bones the picture has no use for; missing ones are skipped. A seated character needs no `leg_*`.

## Layer ids

The first rule that matches wins.

| id | Follows |
|---|---|
| `swing_<name>`, `flutter_<name>`, `ear_l`, `ear_r` | The bone of the same name. |
| contains `hair`, or has the word `tail` (`tail`, `fox_tail`) | Gets its own root and tip bone and sways. Hair hangs from `head`, a tail from `hips`. |
| starts with `prop_` | Stays still (a sofa, an animal on the floor). |
| contains `bust` | `bust` and `chest`. |
| `leg_front` | The crossed-leg bones. |
| contains `eye`, `iride`, `lash`, `brow`, `nose`, `mouth`; or is `face`, `head` | `head`. |
| contains `neck` | `neck`, `chest`. |
| starts with `coat` | Torso; the hem follows the hips. |
| contains `hand` or `arm` | The arm on its side. |
| contains `leg`, `foot`, `shoe` | Leg bones. |
| contains `bottom`, `skirt` | Hips, legs, skirt bones. |
| contains `top`, `object` | Torso, shoulders, hands. |
| anything else | The nearest of the body bones (hips to head, legs). |

Eyes that can close: name the open-eye layers so they start with `eyewhite`, `irides`, `eyelash` (`eyewhite_1`, `irides_2`, `eyelash_1`). Those are hidden while the eyes are closed or smiling. The plan names in `layer-plans.md` (`eye_white_l`, `iris_l`, `lash_upper_l`) do not match, so give them these ids in the map.

Split one drawing into several parts when the pieces must move differently: each long lock of hair as its own `*_hair_*` part, a held item that should stay with the hand as part of the hand layer.

## Expressions

| id | `"expression"` | Used for |
|---|---|---|
| `eye_close` (or `eye_close_l`, `eye_close_r`) | `eyeClose` | Blink. |
| `eye_smile` | `eyeSmile` | Smiling eyes, laugh gesture. |
| `mouth_open` | `mouthOpen` | Talking. |
| `mouth_close` | `mouthClose` | Shown while the mouth is not open. |

Each is one more image call: same canvas, keep only that feature redrawn in the new state, everything else dropped. A rig with none of them still plays; it just never blinks.

## Check

1. `python scripts/export_rigv2.py RIG_MAP.json out/rig` — read the printed part list for empty or oversized layers.
2. Open `viewer/index.html` and drop `out/rig` on it (or the hosted page: https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/). Files stay in the browser.
3. Turn on **Bones** and **Mesh**. Look for:

| Seen | Cause | Fix |
|---|---|---|
| A part moves with the body instead of on its own (a ribbon, a tail) | Its id matches no rule, so it took the body bones | Rename the id (`swing_<name>` with bones of that name, or a `*_hair_*` / `tail` id). |
| A part that should stay still sways | It is weighted to the body | Give it a `prop_` id. |
| A part tears or stretches at a joint | The joint is off, or `length` reaches into the neighbour | Move `x`, `y`; shorten `length`. |
| A hand follows the wrong arm | Its centre is on the other side of `hips.x` | Add the side's bones, or split the layer. |
| Hair swings from the wrong place | The automatic root sits at 20 % of the part's height | Add a `hair_<part id>` bone where it should hang. |
| Eyes show through a blink | Open-eye layers lack the `eyewhite` / `irides` / `eyelash` prefix | Rename the ids. |
| A gap opens when the head turns | Nothing was painted under the moving part | Re-run that layer's call so the hidden area is inpainted. |

Show the user the viewer (or screenshots of it at rest, mid-gesture and with eyes closed) before calling the rig done.
