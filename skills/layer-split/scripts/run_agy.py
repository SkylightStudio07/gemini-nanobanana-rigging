#!/usr/bin/env python3
"""Run the image calls of a layer-split plan through the Antigravity CLI (agy).

agy has no direct image tool: its built-in `image-generator` subagent calls `generate_image`
(AspectRatio, ImageName, ImagePaths, Prompt). Results are written to agy's own artifact folder,
which this script never reads; agy is told to copy each result into WORK/generated/ itself.

  python run_agy.py WORK                 # every call in plan.json, in order
  python run_agy.py WORK --only hair,tail
  python run_agy.py WORK --dry-run       # print the agy prompt, run nothing

One agy run = one conversation, calls run one after another. A failed call (quota 429 etc.)
stops the run; nothing is retried automatically.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

# agy headless mode silently denies tools it cannot prompt for (and still exits 0).
# The image subagent needs file reads; copying results out needs a shell command.
SETTINGS = {"permissions": {"allow": ["read_file(*)", "command(*)"]}}

ORDER = """You are running layer-separation image calls for a script. Follow these rules exactly.

Reference image (attach it to EVERY call, as the only ImagePaths entry): {source}
Output folder: {gen}

For each call below, in this order:
  1. Use the image-generator subagent to call generate_image exactly ONCE with
     AspectRatio = {aspect}, ImageName = the call name, ImagePaths = [the reference image],
     Prompt = the prompt text given for that call, verbatim (do not shorten, translate or add to it).
  2. Copy the produced image file byte-for-byte into the output folder as <call name>.<original extension>
     (use a shell copy command; keep .png if the tool produced .png).
  3. Do not edit, convert, resize or composite any image.

If any call fails (quota / 429 / RESOURCE_EXHAUSTED / safety block / tool error): STOP immediately,
do not retry, do not try the next call.

When finished (or stopped), write {gen}/manifest.json:
  {{"calls": [{{"name": ..., "file": ..., "status": "ok" | "failed" | "not_run", "error": ...}}], "generate_image_calls": <number>}}
Then reply with one line per call: name, status, file.

Do not create or change any other file.

CALLS
{calls}
"""


def find_agy():
    exe = shutil.which("agy") or shutil.which("agy.exe")
    if not exe:
        sys.exit("agy (Antigravity CLI) not found on PATH")
    return exe


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--only", help="comma separated call names")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--timeout", type=int, default=3600, help="seconds for the whole agy run")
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

    blocks = []
    for c in calls:
        p = os.path.join(work, "prompts", c["name"] + ".txt")
        if not os.path.exists(p):
            sys.exit(f"missing {p}; run layer_tool.py prompts first")
        with open(p, encoding="utf-8") as f:
            text = f.read().strip()
        blocks.append(f"--- call: {c['name']} ---\n{text}\n--- end {c['name']} ---")

    gen = os.path.join(work, "generated")
    os.makedirs(gen, exist_ok=True)
    prompt = ORDER.format(source=os.path.join(work, plan["source"]), gen=gen, aspect=plan["aspect"],
                          calls="\n\n".join(blocks))
    if args.dry_run:
        print(prompt)
        print(f"\n[{len(calls)} image generation(s)]")
        return

    logs = os.path.join(work, "logs")
    os.makedirs(logs, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(logs, f"agy_{stamp}.txt")
    cmd = [find_agy(), "-p", prompt, "--mode", "accept-edits", "--settings", json.dumps(SETTINGS), "--add-dir", work]
    print(f"agy: {len(calls)} call(s): {', '.join(c['name'] for c in calls)}")
    try:
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=args.timeout)
        out = (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        out = f"TIMEOUT after {args.timeout}s\n{e.stdout or ''}"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(out)

    quota = re.search(r"429|RESOURCE_EXHAUSTED|quota", out, re.I)
    denied = re.search(r"auto-denied|permission", out, re.I)
    have = {os.path.splitext(n)[0] for n in os.listdir(gen) if not n.endswith(".json")}
    missing = [c["name"] for c in calls if c["name"] not in have]
    print(out.strip()[-1500:])
    print(f"\nlog: {log_path}")
    print(f"generated: {len(calls) - len(missing)}/{len(calls)}" + (f"; missing: {', '.join(missing)}" if missing else ""))
    if quota:
        print("QUOTA: the image quota looks exhausted. Check `agy usage`; wait for the reset, do not retry now.")
    if denied and missing:
        print("PERMISSION: a tool was denied in headless mode; see the log.")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
