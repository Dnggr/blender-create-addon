"""Looks at the scene to tell whether the learner has done the current step."""

import json

# What bpy.context.mode reports for each lesson mode.
CONTEXT_MODES = {"OBJECT": {"OBJECT"}, "EDIT": {"EDIT_MESH"}, "SCULPT": {"SCULPT"}}
SELECT_MODES = ("VERTEX", "EDGE", "FACE")


def step_done(context, check_json):
    """True if the scene matches the step's check, False if not, None if it has no check."""
    if not check_json:
        return None
    try:
        check = json.loads(check_json)
    except ValueError:
        return None
    if not check:
        return None

    meshes = [o for o in context.scene.objects if o.type == "MESH"]
    names = {o.name for o in meshes}
    for key, value in check.items():
        if key == "mode":
            if context.mode not in CONTEXT_MODES.get(value, ()):
                return False
        elif key == "select_mode":
            flags = context.tool_settings.mesh_select_mode
            if value not in SELECT_MODES or not flags[SELECT_MODES.index(value)]:
                return False
        elif key == "object":
            if not any(n == value or n.startswith(value + ".") for n in names):
                return False
        elif key == "no_object":
            if value in names:
                return False
        elif key == "modifier":
            if not any(m.type == value for o in meshes for m in o.modifiers):
                return False
    return True
