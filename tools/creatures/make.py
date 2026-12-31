"""Renders a creature with Blender, then packs its sprite sheets.

Usage:
  python tools/creatures/make.py <creature> [--probe] [--quick] [--only <animation>] [--resume] [--preview out.png] [--blender path]

--probe   lists the model's actions and renders direction 0 only (build/<creature>/probe/)
--quick   4 directions, to check the look before the full 16-direction render
--only    re-renders one animation (run, attack, die...) and keeps the others
--resume  continues an interrupted render, keeping the frames already made
The nests ("nest" in creatures.json) are modelled by nests.py: --probe and --only only.
The model goes in art-sources/<creature>/ (any depth) (.glb, .gltf, .fbx or
.blend), its settings in tools/creatures/creatures.json.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"

ap = argparse.ArgumentParser()
ap.add_argument("creature")
ap.add_argument("--probe", action="store_true")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--only")
ap.add_argument("--resume", action="store_true")
ap.add_argument("--preview")
ap.add_argument("--blender", default=BLENDER)
args = ap.parse_args()

build = os.path.join(HERE, "build", args.creature)
if args.resume and os.path.isdir(build):
    # the frame being written when the render stopped may be truncated
    frames = [os.path.join(root, f) for root, _, files in os.walk(build) for f in files if f.endswith(".png")]
    if frames:
        os.remove(max(frames, key=os.path.getmtime))
elif not args.probe and os.path.isdir(build):
    for entry in os.listdir(build):
        if entry != "probe" and (args.only is None or entry == args.only):
            shutil.rmtree(os.path.join(build, entry))

flags = [f for f in ("--probe", "--quick", "--resume") if getattr(args, f[2:])]
with open(os.path.join(HERE, "creatures.json"), encoding="utf-8") as f:
    script = "nests.py" if json.load(f)[args.creature].get("nest") else "render.py"
command = [args.blender, "--background", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, script), "--",
           args.creature] + flags + (["--only", args.only] if args.only else [])
if subprocess.call(command) != 0:
    sys.exit("Blender failed")
if not args.probe:
    sys.path.insert(0, HERE)
    from assemble import assemble
    assemble(args.creature, args.preview)
