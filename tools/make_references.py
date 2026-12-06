"""Renders the front and side reference pictures of the course character
(mesh_tutor/references/front.png and side.png), like a turnaround drawing.

Run with:  blender -b --factory-startup --python tools/make_references.py

The pictures cover ops.REFERENCE_SIZE metres around ops.REFERENCE_CENTER, so the
add-on can place them life size behind the model.
"""
import math
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import character  # noqa: E402
from mesh_tutor import ops  # noqa: E402

COLOURS = {
    "Shoe": (205, 48, 38), "Leg": (246, 206, 170), "Shorts": (48, 62, 116), "Torso": (245, 194, 58),
    "Arm": (245, 194, 58), "Hand": (246, 206, 170), "Neck": (219, 165, 135), "Face": (246, 206, 170),
    "Hair": (110, 62, 36),
}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for name, (build, mirrored) in character.PARTS.items():
        verts, faces = build()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.validate()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        if mirrored:
            obj.modifiers.new("Mirror", "MIRROR").use_clip = True
        obj.color = (*(c / 255 for c in COLOURS[name]), 1)
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light, shading.color_type = "FLAT", "OBJECT"
    shading.show_object_outline, shading.object_outline_color = True, (0.1, 0.08, 0.08)
    shading.show_cavity = False
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("Paper")
    scene.world.color = (1, 1, 1)
    shading.background_type = "WORLD"
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type, cam.data.ortho_scale = "ORTHO", ops.REFERENCE_SIZE
    out_dir = os.path.join(ROOT, "mesh_tutor", "references")
    os.makedirs(out_dir, exist_ok=True)
    for filename, location, rotation in (
        ("front.png", (0, -5, ops.REFERENCE_CENTER), (90, 0, 0)),
        ("side.png", (5, 0, ops.REFERENCE_CENTER), (90, 0, 90)),
    ):
        cam.location = location
        cam.rotation_euler = [math.radians(a) for a in rotation]
        scene.render.filepath = os.path.join(out_dir, filename)
        bpy.ops.render.render(write_still=True)
    print("REFERENCES DONE")


main()
