# Layer plans

`plan.json` lists layers **front to back**. The right order depends on the pose. Before filling it, look at what overlaps what: a hand on the hip is in front of the shorts; a lock of hair over the shoulder is in front of the jacket.

Each entry below is one call unless marked *(group)*. A group is several parts that never overlap, generated together and split by `box`.

## Basic: about 10 parts (puppet, parallax, simple breathing)

| # | Layer | keep | typical drop / occluders |
|---|---|---|---|
| 1 | `front_hair` | bangs and side locks that hang in front of the face and shoulders | face, ears, back hair, body / – |
| 2 | `ears` *(group: `ear_l`, `ear_r`)* | animal ears (or head accessories) | hair, head / front hair |
| 3 | `head` | face skin, eyes, brows, mouth, neck | all hair, ears / front hair |
| 4 | `hand_items` *(group: `hand_l`, `hand_r`, `prop`)* | hands, gloves, held items | arms, body / – |
| 5 | `outerwear` | jacket or coat with sleeves, collar, badges | hair, hands, body underneath / front hair, hands |
| 6 | `torso` | top, bare arms, waist | jacket, hair, hands / jacket, hair, hands |
| 7 | `legs` | shorts or skirt, legs, tights | shoes, torso, hands / hands, jacket hem |
| 8 | `shoes` *(group: `shoe_l`, `shoe_r`)* | footwear | legs / – |
| 9 | `tail` | tail | body, legs / body, legs |
| 10 | `back_hair` | hair behind the head and shoulders | everything else / head, body, jacket |

About 10 parts in 10 calls. Shared groups bring this down further.

## Live2D: about 24 parts

Split the basic `head` and limbs further. Faces need eyes closed/open later, so keep each eye in pieces.

- Face: `brow_l`, `brow_r` *(group)*, `eye_white_l/r`, `iris_l/r`, `lash_upper_l/r` *(groups by kind)*, `mouth`, `nose`, `face_skin` (eyes and mouth inpainted to bare skin), `neck`.
- Hair: `front_hair`, `side_hair_l`, `side_hair_r` *(group)*, `back_hair`, plus `ahoge` or ponytail pieces if they swing.
- Body: `upper_arm_l/r`, `forearm_l/r` *(groups)*, `torso`, `skirt` or `shorts`, `leg_l`, `leg_r` *(group)*.
- Ears and tail as in basic.

About 24 parts in about 14 calls. Watch the quota: around 12 images per reset window, so plan two sittings.

## Mecha or prop

Split along the joints that move: `hull`, `turret`, `barrels_l`, `barrels_r` *(group)*, `eye`/`sensor`, `legs`. The 4-layer drone test needed 4 calls and restacked to 0.2/255.

## Writing good `keep` / `drop`

- Name parts by what they look like in this image ("the cropped cream jacket with dark sleeves and the ID badge"), not by role ("outer layer").
- `drop` lists everything in front of the kept part and everything touching it. Over-listing costs nothing.
- `occluders` is only for the inpainting hint: "the left hand and the front hair".
- Left and right are the **viewer's** left and right. Say so in the plan's `subject` if it matters.
