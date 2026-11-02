"""Builds a simple six-legged test bug with walk, attack and death actions
(run inside Blender), saved to art-sources/test-bug/test-bug.blend.
It checks the render chain without a downloaded model.

  blender --background --factory-startup --python tools/creatures/test_creature.py
"""

import math
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    return m


shell, glow = material("shell", (0.25, 0.25, 0.25)), material("veins", (1, 1, 1))

arm_data = bpy.data.armatures.new("bug")
rig = bpy.data.objects.new("bug", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
root = arm_data.edit_bones.new("root")
root.head, root.tail = (0, -0.6, 0.5), (0, 0.6, 0.5)
legs = []
for i, y in enumerate((-0.4, 0, 0.4)):
    for side in (-1, 1):
        bone = arm_data.edit_bones.new(f"leg{i}{'LR'[side > 0]}")
        bone.head, bone.tail = (0.25 * side, y, 0.5), (0.9 * side, y + 0.1, 0.0)
        bone.parent = root
        legs.append(bone.name)
head = arm_data.edit_bones.new("head")
head.head, head.tail = (0, 0.6, 0.5), (0, 1.0, 0.55)
head.parent = root
bpy.ops.object.mode_set(mode="OBJECT")


def at_bone(bone):
    b = arm_data.bones[bone]
    return b.head_local, b.tail_local


for name in ["root"] + legs + ["head"]:
    h, t = at_bone(name)
    mid = (h + t) / 2
    if name == "root":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=mid, scale=(0.7, 1.3, 0.6))
        mat = shell
    elif name == "head":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=mid)
        mat = glow
    else:
        length = (t - h).length
        bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=length, location=mid)
        obj = bpy.context.active_object
        obj.rotation_euler = (t - h).to_track_quat("Z", "Y").to_euler()
        mat = shell
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = name
    bpy.context.view_layer.update()
    obj.matrix_world = world

rig.animation_data_create()


def action(name, keys):
    act = bpy.data.actions.new(name)
    rig.animation_data.action = act
    for frame, poses in keys:
        for bone, (rx, rz, lz) in poses.items():
            pb = rig.pose.bones[bone]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (rx, 0, rz)
            pb.location = (0, lz, 0) if bone == "root" else (0, 0, 0)
            pb.keyframe_insert("rotation_euler", frame=frame)
            pb.keyframe_insert("location", frame=frame)
    act.use_fake_user = True
    return act


def walk(phase):
    poses = {"root": (0, 0, 0), "head": (0, 0, 0)}
    for i, name in enumerate(legs):
        swing = math.sin(phase + (i % 2) * math.pi + (i // 2) * 0.6)
        poses[name] = (0.35 * swing, 0, 0)
    return poses


action("walk", [(f, walk(f / 24 * 2 * math.pi)) for f in range(1, 26, 4)])
action("attack", [(1, {"head": (0, 0, 0), "root": (0, 0, 0)}), (8, {"head": (-0.6, 0, 0), "root": (0.2, 0, 0)}),
                  (12, {"head": (0.5, 0, 0), "root": (-0.2, 0, 0)}), (20, {"head": (0, 0, 0), "root": (0, 0, 0)})])
dead = {name: (-0.9, 0, 0) for name in legs}
dead.update({"root": (0, 0.8, -0.3), "head": (0.6, 0, 0)})
action("death", [(1, walk(0)), (20, dead)])

out = os.path.join(os.path.dirname(os.path.dirname(HERE)), "art-sources", "test-bug")
os.makedirs(out, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "test-bug.blend"))
print("saved test bug")
