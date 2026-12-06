"""Opens Blender, shows the Mesh Tutor panel and saves screenshots to tests/_tmp.

Run with:  blender --python tests/ui_shot.py   (needs the extension installed)
"""
import os

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp")
os.makedirs(OUT, exist_ok=True)
stage = {"n": 0}


def view3d():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area


def shot(name):
    win, area = view3d()
    with bpy.context.temp_override(window=win, area=area):
        bpy.ops.screen.screenshot(filepath=os.path.join(OUT, name))


def tick():
    win, area = view3d()
    n = stage["n"]
    stage["n"] += 1
    if n == 0:
        area.spaces.active.show_region_ui = True
    elif n == 1:
        region = next(r for r in area.regions if r.type == "UI")
        region.active_panel_category = "Mesh Tutor"
        area.tag_redraw()
    elif n == 2:
        shot("course.png")
        with bpy.context.temp_override(window=win, area=area):
            bpy.ops.mesh_tutor.start_lesson(lesson_id="04_coffee_mug.json")
            bpy.ops.mesh.primitive_cylinder_add()  # does step 1, so its check should tick
        print("UISHOT step 1 check:", bpy.context.scene.mesh_tutor.steps[0].check)
    elif n == 3:
        shot("lesson.png")
        print("UISHOT done")
        bpy.ops.wm.quit_blender()
        return None
    return 1.0


bpy.app.timers.register(tick, first_interval=2.0)
