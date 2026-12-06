"""Lesson data, stored on the scene so it is saved with the .blend file."""

import json
import os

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
]

LESSON_DIR = os.path.join(os.path.dirname(__file__), "lessons")


def _scan_library():
    items = []
    for name in sorted(os.listdir(LESSON_DIR)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(LESSON_DIR, name), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        minutes = data.get("estimated_minutes")
        label = data.get("title", name)
        if minutes:
            label += f" ({minutes} min)"
        items.append((name, label, data.get("summary", "")))
    return items or [("NONE", "No lessons found", "")]


# Built once and kept at module level: Blender needs enum item strings to stay alive.
LIBRARY_ITEMS = _scan_library()


class MeshTutorStep(PropertyGroup):
    title: StringProperty()
    instruction: StringProperty()
    why: StringProperty()
    tool: StringProperty()
    shortcuts: StringProperty()
    mode: EnumProperty(items=MODE_ITEMS, default="OBJECT")
    tip: StringProperty()
    phase_index: IntProperty()
    done: BoolProperty()


class MeshTutorPhase(PropertyGroup):
    title: StringProperty()
    goal: StringProperty()


class MeshTutorState(PropertyGroup):
    image_path: StringProperty(
        name="Picture",
        description="The reference picture of what you want to model",
        subtype="FILE_PATH",
    )
    level: EnumProperty(
        name="My level",
        description="How much the lesson explains",
        items=[
            ("BEGINNER", "Beginner", "Every key press is spelled out"),
            ("INTERMEDIATE", "Intermediate", "Skips the basics"),
            ("ADVANCED", "Advanced", "Terse, focused on workflow and topology"),
        ],
        default="BEGINNER",
    )
    notes: StringProperty(
        name="Notes",
        description="Optional: anything the tutor should know, such as "
        "'low-poly for a game' or 'only the chair, not the table'",
    )

    library: EnumProperty(
        name="Lesson",
        description="A ready-made lesson that needs no picture and no API key",
        items=LIBRARY_ITEMS,
    )

    lesson_title: StringProperty()
    lesson_summary: StringProperty()
    estimated_minutes: IntProperty()
    phases: CollectionProperty(type=MeshTutorPhase)
    steps: CollectionProperty(type=MeshTutorStep)
    current: IntProperty(min=0)
    show_outline: BoolProperty(name="Lesson outline", default=False)
    show_why: BoolProperty(name="Why this step", default=True)


def clear_lesson(state):
    state.lesson_title = ""
    state.lesson_summary = ""
    state.estimated_minutes = 0
    state.phases.clear()
    state.steps.clear()
    state.current = 0


def load_lesson(state, lesson):
    """Fill the scene state from a lesson dict (see ai.LESSON_SCHEMA)."""
    clear_lesson(state)
    state.lesson_title = str(lesson.get("title", "Lesson"))
    state.lesson_summary = str(lesson.get("summary", ""))
    state.estimated_minutes = int(lesson.get("estimated_minutes") or 0)
    valid_modes = {item[0] for item in MODE_ITEMS}
    for phase_index, phase in enumerate(lesson["phases"]):
        p = state.phases.add()
        p.title = str(phase.get("title", f"Phase {phase_index + 1}"))
        p.goal = str(phase.get("goal", ""))
        for step in phase["steps"]:
            s = state.steps.add()
            s.title = str(step.get("title", ""))
            s.instruction = str(step.get("instruction", ""))
            s.why = str(step.get("why", ""))
            s.tool = str(step.get("tool", ""))
            s.shortcuts = SHORTCUT_SEP.join(str(k) for k in step.get("shortcuts") or [])
            mode = step.get("mode")
            s.mode = mode if mode in valid_modes else "OBJECT"
            s.tip = str(step.get("tip", ""))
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
