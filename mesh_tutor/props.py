"""The running lesson, stored on the scene so it is saved with the .blend file."""

import json

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)
from bpy.types import PropertyGroup

# Shortcuts are kept as one string because a PropertyGroup cannot hold a list.
SHORTCUT_SEP = "\t"

MODE_ITEMS = [
    ("OBJECT", "Object Mode", ""),
    ("EDIT", "Edit Mode", ""),
    ("SCULPT", "Sculpt Mode", ""),
    ("POSE", "Pose Mode", ""),
]


class MeshTutorStep(PropertyGroup):
    title: StringProperty()
    instruction: StringProperty()
    why: StringProperty()
    tool: StringProperty()
    shortcuts: StringProperty()
    mode: EnumProperty(items=MODE_ITEMS, default="OBJECT")
    tip: StringProperty()
    where: StringProperty()
    open: StringProperty()  # JSON, see lessons.py
    point_at: StringProperty()  # JSON, see lessons.py
    action: StringProperty()  # a button the step offers, see lessons.ACTIONS
    check: StringProperty()  # JSON, see lessons.CHECK_KEYS
    phase_index: IntProperty()
    done: BoolProperty()


class MeshTutorPhase(PropertyGroup):
    title: StringProperty()
    goal: StringProperty()


class MeshTutorState(PropertyGroup):
    lesson_id: StringProperty()
    lesson_title: StringProperty()
    lesson_summary: StringProperty()
    estimated_minutes: IntProperty()
    phases: CollectionProperty(type=MeshTutorPhase)
    steps: CollectionProperty(type=MeshTutorStep)
    current: IntProperty(min=0)
    show_outline: BoolProperty(name="Lesson outline", default=False)
    show_why: BoolProperty(name="Why this step", default=True)
    show_picture: BoolProperty(name="Picture", default=True)


def clear_lesson(state):
    state.lesson_id = ""
    state.lesson_title = ""
    state.lesson_summary = ""
    state.estimated_minutes = 0
    state.phases.clear()
    state.steps.clear()
    state.current = 0


def current_step(state):
    if not state.steps:
        return None
    return state.steps[min(state.current, len(state.steps) - 1)]


def load_lesson(state, lesson_id, lesson):
    """Fill the scene state from a lesson already checked by lessons.validate_lesson."""
    clear_lesson(state)
    state.lesson_id = lesson_id
    state.lesson_title = lesson["title"]
    state.lesson_summary = lesson["summary"]
    state.estimated_minutes = lesson["estimated_minutes"]
    for phase_index, phase in enumerate(lesson["phases"]):
        p = state.phases.add()
        p.title = phase["title"]
        p.goal = phase["goal"]
        for step in phase["steps"]:
            s = state.steps.add()
            s.title = step["title"]
            s.instruction = step["instruction"]
            s.why = step["why"]
            s.tool = step["tool"]
            s.shortcuts = SHORTCUT_SEP.join(step["shortcuts"])
            s.mode = step["mode"]
            s.tip = step["tip"]
            s.where = step["where"]
            s.open = json.dumps(step["open"]) if step["open"] else ""
            s.point_at = json.dumps(step["point_at"]) if step["point_at"] else ""
            s.check = json.dumps(step["check"]) if step["check"] else ""
            s.action = step.get("action", "")
            s.phase_index = phase_index


classes = (MeshTutorStep, MeshTutorPhase, MeshTutorState)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mesh_tutor = PointerProperty(type=MeshTutorState)


def unregister():
    del bpy.types.Scene.mesh_tutor
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
