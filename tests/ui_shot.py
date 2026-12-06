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
        try:
            region.active_panel_category = "Mesh Tutor"
        except Exception as exc:
            print("UISHOT could not select tab:", exc)
        area.tag_redraw()
    elif n == 2:
        shot("setup.png")
        wm = bpy.context.window_manager
        with bpy.context.temp_override(window=win, area=area):
            bpy.ops.mesh_tutor.copy_prompt()
            print("UISHOT prompt copied:", len(wm.clipboard), "chars")
            lesson_path = os.path.join(os.path.dirname(OUT), "..", "mesh_tutor", "lessons", "table.json")
            with open(lesson_path) as f:
                wm.clipboard = "Here you go!\n```json\n" + f.read() + "\n```"
            bpy.ops.mesh_tutor.paste_lesson()
            print("UISHOT pasted:", bpy.context.scene.mesh_tutor.lesson_title,
                  len(bpy.context.scene.mesh_tutor.steps), "steps")
            bpy.context.scene.mesh_tutor.library = "coffee_mug.json"
            bpy.ops.mesh_tutor.load_library()
            bpy.ops.mesh_tutor.step(direction=1)
            bpy.ops.mesh_tutor.step(direction=1)
        bpy.context.scene.mesh_tutor.show_outline = True
        area.tag_redraw()
    elif n == 3:
        shot("lesson.png")
        print("UISHOT done")
        bpy.ops.wm.quit_blender()
        return None
    return 1.0


bpy.app.timers.register(tick, first_interval=2.0)
