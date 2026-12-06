"""Mesh Tutor: an offline, step-by-step course in mesh modeling."""

import bpy
from bpy.props import StringProperty
from bpy.types import AddonPreferences

from . import lessons, ops, props, ui


class MeshTutorPreferences(AddonPreferences):
    bl_idname = __package__

    # Kept in the preferences rather than a .blend file so progress follows the
    # learner from file to file.
    completed: StringProperty(description="Finished lesson ids, comma separated")

    def draw(self, context):
        layout = self.layout
        total = len(lessons.course())
        done = len(ops.completed_ids(context) & {item["id"] for item in lessons.course()})
        layout.label(text=f"Course progress: {done} of {total} lessons done")
        layout.operator("mesh_tutor.reset_progress", icon="LOOP_BACK")


def _redraw_sidebar():
    """Redraw the sidebar so a step's tick appears as soon as the learner does it."""
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for region in area.regions:
                    if region.type == "UI":
                        region.tag_redraw()
    return 0.5


def register():
    bpy.utils.register_class(MeshTutorPreferences)
    props.register()
    ops.register()
    ui.register()
    bpy.app.timers.register(_redraw_sidebar, first_interval=1.0, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_redraw_sidebar):
        bpy.app.timers.unregister(_redraw_sidebar)
    ui.unregister()
    ops.unregister()
    props.unregister()
    bpy.utils.unregister_class(MeshTutorPreferences)
