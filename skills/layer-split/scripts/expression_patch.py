"""Cut an expression patch out of an edited copy of a picture.

    python expression_patch.py BASE EDITED OUT.png --box X0 Y0 X1 Y1 [--thr 20] [--grow 5] [--feather 1.5]

BASE is the untouched picture (or a crop of it). EDITED is the same picture after one image-edit call
that changed only a feature (an eye, the mouth). OUT gets BASE's size: EDITED's pixels where the two
differ inside the box, transparent everywhere else. Laid over BASE it shows the new expression, and the
model's drift outside the box is thrown away.

It prints the mean difference outside the box. A large number means the edit moved or recoloured the
whole picture, and the patch will not line up.
"""
import argparse

import numpy as np
from PIL import Image, ImageFilter


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("edited")
    ap.add_argument("out")
    ap.add_argument("--box", type=int, nargs=4, required=True, metavar=("X0", "Y0", "X1", "Y1"),
                    help="area in BASE pixels that may change")
    ap.add_argument("--thr", type=float, default=20, help="summed RGB difference that counts as changed (default 20)")
    ap.add_argument("--grow", type=int, default=5, help="widen the changed area by this many pixels (default 5, odd)")
    ap.add_argument("--feather", type=float, default=1.5, help="blur radius of the patch edge (default 1.5)")
    a = ap.parse_args()

    base = Image.open(a.base).convert("RGB")
    edited = Image.open(a.edited).convert("RGB")
    if edited.size != base.size:
        edited = edited.resize(base.size, Image.LANCZOS)
    b = np.asarray(base).astype(np.float32)
    e = np.asarray(edited).astype(np.float32)
    diff = np.abs(b - e).sum(2)
    x0, y0, x1, y1 = a.box

    outside = diff.copy()
    outside[y0:y1, x0:x1] = 0
    print(f"mean difference outside the box: {outside.mean():.2f}")

    changed = np.zeros(diff.shape, np.uint8)
    changed[y0:y1, x0:x1] = (diff[y0:y1, x0:x1] > a.thr) * 255
    mask = Image.fromarray(changed)
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))  # drop single-pixel noise
    grow = a.grow | 1
    mask = mask.filter(ImageFilter.MaxFilter(grow)).filter(ImageFilter.GaussianBlur(a.feather))

    # fade to nothing toward the box edge, so a patch never ends in a hard line
    edge = np.zeros(diff.shape, np.float32)
    edge[y0:y1, x0:x1] = 255
    edge = np.asarray(Image.fromarray(edge.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    alpha = np.asarray(mask).astype(np.float32) * np.clip(edge * 1.6 - 0.3, 0, 1)

    out = np.dstack([e, alpha]).astype(np.uint8)
    if not (out[..., 3] > 0).any():
        raise SystemExit("nothing changed inside the box")
    ys, xs = np.nonzero(out[..., 3])
    Image.fromarray(out, "RGBA").save(a.out)
    print(f"saved {a.out}  patch area x {xs.min()}..{xs.max()}  y {ys.min()}..{ys.max()}")


if __name__ == "__main__":
    main()
