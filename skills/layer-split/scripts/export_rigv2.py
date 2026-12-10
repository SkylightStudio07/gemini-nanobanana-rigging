"""Export split layers as a Sprite Lab "Rigging V2" folder (manifest.json + rig-v2.json + layers/ + expressions/).

The folder can be imported in Unity with the Sprite Lab package
(RiggingV2Importer.ImportExtractedFolder / "Reimport Selected Rigging V2 Folder").

Usage:
    python -I export_rigv2.py RIG_MAP.json OUT_DIR

RIG_MAP.json:
{
  "canvas": [1024, 1536],
  "pixelsPerUnit": 100,
  "mesh": {"columns": 8, "rows": 8, "maxInfluences": 2},
  "parts": [                      # back to front, same order as the drawing
    {"id": "back_hair", "file": "Aneri/layers/back_hair.png"},
    {"id": "eye_close", "file": "Aneri_Face/parent_layers/eye_close.png", "expression": "eyeClose"},
    ...
  ],
  "bones": [{"name": "hips", "parent": null, "x": 518, "y": 650, "length": 110}, ...]
}

File paths are relative to the RIG_MAP file. Every image must be a full-canvas RGBA PNG
(the layer_tool `layers/` or `parent_layers/` output); it is trimmed to its alpha box.
Entries with "expression" become manifest expressions (parented to the head bone by the importer),
the rest become skinned parts. Canvas origin is top-left, y down.
"""
import json
import sys
from pathlib import Path

from PIL import Image

PAD = 2


def trim(img):
    box = img.getchannel("A").point(lambda a: 255 if a > 0 else 0).getbbox()
    if box is None:
        return None, None
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - PAD), max(0, y0 - PAD)
    x1, y1 = min(img.width, x1 + PAD), min(img.height, y1 + PAD)
    return img.crop((x0, y0, x1, y1)), (x0, y0, x1 - x0, y1 - y0)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    map_path = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    spec = json.loads(map_path.read_text(encoding="utf-8-sig"))
    base = map_path.parent
    cw, ch = spec["canvas"]
    bone_names = {b["name"] for b in spec["bones"]}
    for required in ("hips", "spine", "chest", "neck", "head"):
        if required not in bone_names:
            sys.exit(f"missing required bone: {required}")

    (out / "layers").mkdir(parents=True, exist_ok=True)
    (out / "expressions").mkdir(parents=True, exist_ok=True)
    parts, expressions, order = [], [], []
    count = len(spec["parts"])
    for index, entry in enumerate(spec["parts"]):
        src = (base / entry["file"]).resolve()
        img = Image.open(src).convert("RGBA")
        if img.size != (cw, ch):
            sys.exit(f"{src} is {img.size}, expected canvas {cw}x{ch}")
        crop, rect = trim(img)
        if crop is None:
            print(f"skip empty layer {entry['id']}")
            continue
        left, top, width, height = rect
        is_expr = "expression" in entry
        folder = "expressions" if is_expr else "layers"
        rel = f"{folder}/{entry['id']}.png"
        crop.save(out / rel)
        record = {"id": entry["id"], "file": rel, "left": left, "top": top, "width": width, "height": height}
        if is_expr:
            record.update({"side": None, "fade": entry["expression"]})
            expressions.append(record)
            order.append("expression:" + entry["id"])
        else:
            record.update({"runtimeName": entry["id"], "sourceLayerName": Path(entry["file"]).stem,
                           "depthMedian": round(1.0 - index / max(1, count - 1), 4)})
            parts.append(record)
            order.append("part:" + entry["id"])
        print(f"{entry['id']:16s} {folder:11s} {left:5d},{top:5d} {width:4d}x{height:<4d}")

    xs = [p["left"] for p in parts] + [p["left"] + p["width"] for p in parts]
    ys = [p["top"] for p in parts] + [p["top"] + p["height"] for p in parts]
    canvas = {"width": cw, "height": ch, "origin": "top-left"}
    manifest = {
        "schemaVersion": 1, "status": "ready", "canvas": canvas,
        "parts": parts, "expressions": expressions, "layerOrder": order,
        "unityPixelsPerUnit": spec.get("pixelsPerUnit", 100),
        "warnings": [], "source": "gemini-nanobanana-rigging",
    }
    rig = {
        "schemaVersion": 1, "kind": "unity-2d-animation-draft", "canvas": canvas,
        "bounds": {"left": min(xs), "top": min(ys), "right": max(xs), "bottom": max(ys)},
        "bones": spec["bones"],
        "mesh": spec.get("mesh", {"columns": 5, "rows": 5, "maxInfluences": 2}),
        "poseSource": "manual", "skirtBones": 0, "warnings": [],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "rig-v2.json").write_text(json.dumps(rig, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(parts)} parts, {len(expressions)} expressions, {len(spec['bones'])} bones -> {out}")


if __name__ == "__main__":
    main()
