#!/usr/bin/env python3
"""Run the image calls of a layer-split plan on Vertex AI (Gemini image models). Paid per image.

Auth: a service-account JSON via --credentials or GOOGLE_APPLICATION_CREDENTIALS
(Application Default Credentials). The key file is handed to google-auth by path; this script
never opens, prints or copies it. Alternatively an AI Studio key in GEMINI_API_KEY with --studio.

  python run_vertex.py WORK                       # show the cost estimate, run nothing
  python run_vertex.py WORK --yes                 # run every call
  python run_vertex.py WORK --yes --only tail     # one call (smoke test)

Stops at the first failed call. Never retries on its own. Logs every call with its estimated cost.
"""
import argparse
import json
import os
import sys
import time

# USD per generated image (standard tier), checked 2026-12. Input image + prompt add < $0.002.
# Third-party reported list prices; Vertex global endpoint = Gemini API rates. Verify on the billing page.
PRICE = {
    "gemini-nano-banana-3": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113, "8K": 0.3402},
    "gemini-3-pro-image": {"1K": 0.134, "2K": 0.134, "4K": 0.24},
    "gemini-3.1-flash-image": {"1K": 0.067, "2K": 0.101, "4K": 0.151},
    "gemini-2.5-flash-image": {"1K": 0.039},
}
DEFAULT_MODEL = "gemini-nano-banana-3"  # model ids differ per project/region: list them with client.models.list()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--only", help="comma separated call names")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--size", default="2K", help="1K | 2K | 4K (Gemini 3 models)")
    ap.add_argument("--location", default="global")
    ap.add_argument("--project", help="defaults to the project of the credentials")
    ap.add_argument("--credentials", help="service-account JSON path (sets GOOGLE_APPLICATION_CREDENTIALS)")
    ap.add_argument("--studio", action="store_true", help="use AI Studio (GEMINI_API_KEY) instead of Vertex")
    ap.add_argument("--max-usd", type=float, default=5.0, help="refuse to start above this estimate")
    ap.add_argument("--yes", action="store_true", help="actually spend money")
    args = ap.parse_args()

    work = os.path.abspath(args.work)
    with open(os.path.join(work, "plan.json"), encoding="utf-8-sig") as f:
        plan = json.load(f)
    calls = plan["calls"]
    if args.only:
        want = [s.strip() for s in args.only.split(",") if s.strip()]
        unknown = set(want) - {c["name"] for c in calls}
        if unknown:
            sys.exit(f"unknown calls: {', '.join(sorted(unknown))}")
        calls = [c for c in calls if c["name"] in want]
    if plan.get("background", "alpha") == "alpha" and not any(c.get("background") for c in calls):
        print("note: Gemini API images have no alpha channel; set plan background to 'magenta' or 'green'.")

    unit = PRICE.get(args.model, {}).get(args.size) or PRICE.get(args.model, {}).get("1K")
    est = None if unit is None else unit * len(calls)
    print(f"{len(calls)} call(s) on {args.model} ({args.size}): {', '.join(c['name'] for c in calls)}")
    print("estimate: " + ("unknown price for this model" if est is None else f"${est:.2f} (${unit:.3f} per image)"))
    if est is not None and est > args.max_usd:
        sys.exit(f"estimate above --max-usd {args.max_usd}; raise it explicitly if intended")
    if not args.yes:
        print("dry run. add --yes to spend.")
        return

    if args.credentials:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.path.abspath(args.credentials)
    from google import genai
    from google.genai import types

    if args.studio:
        if not os.environ.get("GEMINI_API_KEY"):
            sys.exit("GEMINI_API_KEY is not set")
        client = genai.Client()
    else:
        project = args.project or os.environ.get("GOOGLE_CLOUD_PROJECT")
        if not project:
            import google.auth
            _, project = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        if not project:
            sys.exit("no project id: pass --project")
        client = genai.Client(vertexai=True, project=project, location=args.location)

    with open(os.path.join(work, plan["source"]), "rb") as f:
        source_bytes = f.read()
    gen = os.path.join(work, "generated")
    logs = os.path.join(work, "logs")
    os.makedirs(gen, exist_ok=True)
    os.makedirs(logs, exist_ok=True)
    log_path = os.path.join(logs, f"vertex_{time.strftime('%Y%m%d_%H%M%S')}.json")
    log = {"model": args.model, "size": args.size, "calls": [], "estimated_usd": 0.0}

    image_cfg = {"aspect_ratio": plan["aspect"]}
    if not args.model.startswith("gemini-2"):
        image_cfg["image_size"] = args.size
    config = types.GenerateContentConfig(response_modalities=["IMAGE"], image_config=types.ImageConfig(**image_cfg))

    failed = False
    for c in calls:
        with open(os.path.join(work, "prompts", c["name"] + ".txt"), encoding="utf-8") as f:
            prompt = f.read()
        t0 = time.time()
        entry = {"name": c["name"]}
        try:
            resp = client.models.generate_content(
                model=args.model,
                contents=[types.Part.from_bytes(data=source_bytes, mime_type="image/png"), prompt],
                config=config)
            img = None
            text = []
            for cand in resp.candidates or []:
                for part in (cand.content.parts if cand.content else []) or []:
                    if part.inline_data and part.inline_data.data:
                        img = part.inline_data
                    elif part.text:
                        text.append(part.text)
            if img is None:
                reason = resp.candidates[0].finish_reason if resp.candidates else getattr(resp, "prompt_feedback", None)
                raise RuntimeError(f"no image returned ({reason}); text: {' '.join(text)[:300]}")
            ext = ".png" if "png" in (img.mime_type or "") else ".jpg"
            out = os.path.join(gen, c["name"] + ext)
            with open(out, "wb") as f:
                f.write(img.data)
            entry.update(status="ok", file=os.path.basename(out), seconds=round(time.time() - t0, 1),
                         usd=unit or 0.0, usage=str(getattr(resp, "usage_metadata", "")))
            log["estimated_usd"] += unit or 0.0
            print(f"  {c['name']}: ok ({entry['seconds']}s) -> {os.path.basename(out)}")
        except Exception as e:  # stop at the first failure, never retry
            entry.update(status="failed", error=f"{type(e).__name__}: {e}"[:800])
            print(f"  {c['name']}: FAILED {entry['error']}")
            failed = True
        log["calls"].append(entry)
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=2)
        if failed:
            break
    print(f"spent about ${log['estimated_usd']:.2f}; log {log_path}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
