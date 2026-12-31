"""Research pictures and item icons of the role armors, seen from the front, one
per look stage (levels 1-2, 3-4, 5-6): the Valkyrie and the Pilot side by side
on the researches, the bust of one of them on each armor.

  python tools/models/role_armor.py [--skip-render]

Blender renders each character alone (tools/models/build/role-armor/), at the
same scale. Written from them, for prototypes/role-armor.lua:
  graphics/technology/duo-stars-role-armor-<stage>.png
  graphics/icons/duo-stars-role-armor-<role>-<stage>.png
Render again after a change of families/armor_logistician.py (worn by the
Valkyrie) or families/armor_pilot.py.
"""

import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build", "role-armor")
STAGES = (1, 2, 3)
# look -> yaw in degrees: 180 faces the camera, both turn a little to the middle
VIEWS = {"armor-logistician": 200, "armor-pilot": 160}
PITCH = 12
SIZE = 1024
GAP = 330  # px between the two characters
HIPS = 560  # px from the top: an icon stops there, a whole body is too thin at 64 px


def render():
    """Inside Blender: one picture per look and stage."""
    import bpy
    from mathutils import Vector

    # render.py without its main(): the helpers, materials and families
    path = os.path.join(HERE, "render.py")
    source = open(path, encoding="utf-8").read()
    source = source[:source.rstrip().rfind("main()")]
    namespace = {"__file__": path, "__name__": "render_role_armor"}
    exec(compile(source, path, "exec"), namespace)
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VIEWS)
    for look in wanted:
        yaw = VIEWS[look]
        for stage in STAGES:
            root = namespace["build"](f"fam.{look}.{stage}")
            root.rotation_euler = (0, 0, math.radians(yaw))
            centre = Vector((0, 0, 1.02))
            namespace["sky"](0.8)
            namespace["sun"](4.5, travel=(0.5, 0.6, -0.65))
            namespace["fill"](centre, 1.2)
            data = bpy.data.cameras.new("camera")
            data.type = "ORTHO"
            data.ortho_scale = 2.2
            camera = bpy.data.objects.new("camera", data)
            bpy.context.scene.collection.objects.link(camera)
            tilt = math.radians(90 - PITCH)
            camera.location = centre + Vector((0, -math.sin(tilt), math.cos(tilt))) * 20
            camera.rotation_euler = (tilt, 0, 0)
            scene = bpy.context.scene
            scene.camera = camera
            scene.render.resolution_x = scene.render.resolution_y = SIZE
            scene.cycles.samples = 96
            namespace["render"](os.path.join(BUILD, f"{look}-{stage}.png"))


def compose():
    """Plain Python: the Valkyrie on the left, in front of the Pilot."""
    from PIL import Image
    import make

    for stage in STAGES:
        valkyrie, pilot = (Image.open(os.path.join(BUILD, f"{look}-{stage}.png")).convert("RGBA") for look in VIEWS)
        pair = Image.new("RGBA", (SIZE + GAP, SIZE), (0, 0, 0, 0))
        pair.alpha_composite(pilot, (GAP, 0))
        pair.alpha_composite(valkyrie, (0, 0))
        make.save(make.shrink(make.fit_square(pair), 256), f"technology/duo-stars-role-armor-{stage}.png")
        for role, picture in (("valkyrie", valkyrie), ("pilot", pilot)):
            bust = make.fit_square(picture.crop((0, 0, SIZE, HIPS)))
            make.save(make.icon_strip(bust), f"icons/duo-stars-role-armor-{role}-{stage}.png")


def main():
    if "--skip-render" not in sys.argv:
        import make

        # one Blender per look, side by side
        runs = [subprocess.Popen([make.BLENDER, "--background", "--factory-startup", "--python-exit-code", "1",
                                  "--python", os.path.abspath(__file__), "--", look]) for look in VIEWS]
        if any([run.wait() != 0 for run in runs]):
            sys.exit("Blender failed")
    compose()


if "bpy" in sys.modules:
    render()
elif __name__ == "__main__":
    main()
