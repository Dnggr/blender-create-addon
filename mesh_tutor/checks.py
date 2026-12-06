"""Looks at the scene to tell whether the learner has done the current step."""

import json
import re

# What bpy.context.mode reports for each lesson mode.
CONTEXT_MODES = {"OBJECT": {"OBJECT"}, "EDIT": {"EDIT_MESH"}, "SCULPT": {"SCULPT"}}
SELECT_MODES = ("VERTEX", "EDGE", "FACE")
_SUFFIX = re.compile(r"\.\d{3,}$")


def base_name(name):
    """Cube.001 -> Cube. Practice scenes share names with the rest of the file."""
    return _SUFFIX.sub("", name)


def find_objects(context, name):
    """Mesh objects in the scene called `name`, ignoring Blender's numeric suffix."""
    return [o for o in context.scene.objects if o.type == "MESH" and base_name(o.name) == name]


def pointed_object(context, name):
    """The object a step's label points at: the active one if it matches, else the first."""
    matches = find_objects(context, name)
    active = context.view_layer.objects.active
    if active in matches:
        return active
    return matches[0] if matches else None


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

    for key, value in check.items():
        if key == "mode":
            if context.mode not in CONTEXT_MODES.get(value, ()):
                return False
        elif key == "select_mode":
            flags = context.tool_settings.mesh_select_mode
            if value not in SELECT_MODES or not flags[SELECT_MODES.index(value)]:
                return False
        elif key == "object":
            if len(find_objects(context, value)) < check.get("count", 1):
                return False
        elif key == "no_object":
            if find_objects(context, value):
                return False
        elif key == "modifier":
            meshes = [o for o in context.scene.objects if o.type == "MESH"]
            if not any(m.type == value for o in meshes for m in o.modifiers):
                return False
    return True
