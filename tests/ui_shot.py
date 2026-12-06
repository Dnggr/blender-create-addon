"""Opens Blender, drives the Mesh Tutor panel and saves screenshots to tests/_tmp.

Run with:  blender --python tests/ui_shot.py   (needs the extension installed)
"""
import os
import time

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp")
os.makedirs(OUT, exist_ok=True)
stage = {"n": 0}


def view3d():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area


def override():
    win, area = view3d()
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, area=area, region=region)


def shot(name):
    win, area = view3d()
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=os.path.join(OUT, name))


def tick():
    win, area = view3d()
    n = stage["n"]
    stage["n"] += 1
    if n == 0:
        # Loading the startup file closes the splash screen.
        with bpy.context.temp_override(window=win):
            bpy.ops.wm.read_homefile()
    elif n == 1:
        area.spaces.active.show_region_ui = True
    elif n == 2:
        region = next(r for r in area.regions if r.type == "UI")
        region.active_panel_category = "Mesh Tutor"
        area.tag_redraw()
    elif n == 3:
        shot("course.png")
        with override():
            bpy.ops.mesh_tutor.start_lesson(lesson_id="04_coffee_mug.json")
            bpy.ops.mesh.primitive_cylinder_add(vertices=16)
            bpy.ops.mesh_tutor.step(direction=1)
    elif n == 4:
        # Pretend S was just pressed, so its keycap lights up.
        pkg = next(k for k in bpy.context.preferences.addons.keys() if k.endswith("mesh_tutor"))
        overlay = __import__(pkg + ".overlay", fromlist=["overlay"])
        overlay._pressed["S"] = time.monotonic() + 30
        area.tag_redraw()
        print("UISHOT scene:", win.scene.name, "watching keys:", overlay.watching)
    elif n == 5:
        shot("lesson.png")
        with override():
            bpy.ops.mesh_tutor.show_where()
    elif n == 6:
        shot("show_me.png")
        with override():
            bpy.ops.mesh_tutor.start_lesson(lesson_id="07_character_setup.json")
            bpy.ops.mesh_tutor.jump(index=2)
            bpy.ops.mesh_tutor.add_references()
            bpy.ops.view3d.view_axis(type="FRONT")
            bpy.ops.view3d.view_all()
    elif n == 7:
        shot("character.png")
        print("UISHOT done")
        bpy.ops.wm.quit_blender()
        return None
    return 1.0


bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
