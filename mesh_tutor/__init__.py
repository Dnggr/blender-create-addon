"""Mesh Tutor: an offline, step-by-step course in mesh modeling."""

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, StringProperty
from bpy.types import AddonPreferences

from . import lessons, ops, overlay, pictures, props, ui


class MeshTutorPreferences(AddonPreferences):
    bl_idname = __package__

    # Kept in the preferences rather than a .blend file so progress follows the
    # learner from file to file.
    completed: StringProperty(description="Finished lesson ids, comma separated")

    show_card: BoolProperty(
        name="Step Card",
        description="Show the current step at the top of the 3D Viewport",
        default=True,
    )
    show_keys: BoolProperty(
        name="Keys",
        description="Show the keys to press at the bottom right of the 3D Viewport",
        default=True,
    )
    show_pointer: BoolProperty(
        name="Labels",
        description="Show a label above the object the step is about",
        default=True,
    )
    show_key_presses: BoolProperty(
        name="Light Up Keys",
        description="Light up the keys on screen as you press them. "
        "Blender's autosave waits while this is on during a lesson",
        default=True,
    )

    def draw(self, context):
        layout = self.layout
        total = len(lessons.course())
        done = len(ops.completed_ids(context) & {item["id"] for item in lessons.course()})
        layout.label(text=f"Course progress: {done} of {total} lessons done")
        layout.operator("mesh_tutor.reset_progress", icon="LOOP_BACK")
        layout.separator()
        layout.label(text="Help drawn in the 3D Viewport during a lesson:")
        col = layout.column()
        col.prop(self, "show_card")
        col.prop(self, "show_keys")
        col.prop(self, "show_key_presses")
        col.prop(self, "show_pointer")


def _lesson_running(window):
    state = getattr(window.scene, "mesh_tutor", None)
    return bool(state and state.steps)


def _tick():
    """Keep the sidebar and viewport help up to date, and the key watcher running."""
    context = bpy.context
    prefs = ops.get_prefs(context)
    lit = overlay.recently_pressed()
    for window in context.window_manager.windows:
        running = _lesson_running(window)
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type == "UI" or (region.type == "WINDOW" and running and lit):
                    region.tag_redraw()
        if running and not overlay.watching and (prefs is None or prefs.show_key_presses):
            with context.temp_override(window=window):
                bpy.ops.mesh_tutor.key_watch("INVOKE_DEFAULT")
    return 0.25


@persistent
def _on_load(_):
    overlay.watching = False  # loading a file ends every running modal operator


def register():
    bpy.utils.register_class(MeshTutorPreferences)
    props.register()
    ops.register()
    ui.register()
    pictures.register()
    overlay.register()
    bpy.app.handlers.load_post.append(_on_load)
    bpy.app.timers.register(_tick, first_interval=1.0, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    overlay.unregister()
    pictures.unregister()
    ui.unregister()
    ops.unregister()
    props.unregister()
    bpy.utils.unregister_class(MeshTutorPreferences)
