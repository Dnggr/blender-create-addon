"""Loads the ready-made lessons in lessons/. No bpy imports, so it can be tested anywhere.

A lesson file is JSON: title, summary, estimated_minutes, and phases, each with a
title, a goal and steps. A step has title, instruction, why, tool, shortcuts, mode,
tip and an optional check (see CHECK_KEYS). Files are taught in filename order.
"""

import functools
import json
import os

LESSON_DIR = os.path.join(os.path.dirname(__file__), "lessons")
MODES = ("OBJECT", "EDIT", "SCULPT")

# What a step's "check" may ask about the scene. checks.py evaluates them.
CHECK_KEYS = {
    "mode": "the mode the learner is in: OBJECT, EDIT or SCULPT",
    "select_mode": "the Edit Mode select mode: VERTEX, EDGE or FACE",
    "object": "a mesh object with this name exists (Cylinder also matches Cylinder.001)",
    "no_object": "no mesh object has exactly this name",
    "modifier": "some mesh object has a modifier of this type, such as MIRROR",
}
_UPPERCASE_KEYS = {"mode", "select_mode", "modifier"}


class LessonError(Exception):
    """A failure with a message that is fit to show the user."""


@functools.lru_cache(maxsize=1)
def course():
    """The lessons in teaching order, as dicts with id, title, minutes and summary."""
    items = []
    for name in sorted(os.listdir(LESSON_DIR)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(LESSON_DIR, name), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        items.append(
            {
                "id": name,
                "title": _text(data.get("title")) or name,
                "minutes": data.get("estimated_minutes") or 0,
                "summary": _text(data.get("summary")),
            }
        )
    return tuple(items)


def load(lesson_id):
    if not lesson_id or os.path.basename(lesson_id) != lesson_id:
        raise LessonError("No such lesson.")
    try:
        with open(os.path.join(LESSON_DIR, lesson_id), encoding="utf-8") as f:
            return validate_lesson(json.load(f))
    except OSError:
        raise LessonError(f"Could not open the lesson {lesson_id}.")
    except ValueError as exc:
        raise LessonError(f"The lesson {lesson_id} is not valid JSON: {exc}")


def _text(value):
    if value is None:
        return ""
    return value if isinstance(value, str) else str(value)


def _clean_check(check):
    if not isinstance(check, dict):
        return {}
    cleaned = {}
    for key, value in check.items():
        if key in CHECK_KEYS and isinstance(value, str) and value:
            cleaned[key] = value.upper() if key in _UPPERCASE_KEYS else value
    return cleaned


def validate_lesson(lesson):
    """Return a clean copy of the lesson, or raise if nothing usable is in it.

    Lesson files are written by hand, so every field is checked and given a fallback.
    """
    if not isinstance(lesson, dict) or not isinstance(lesson.get("phases"), list):
        raise LessonError("The lesson has no phases.")
    phases = []
    for phase in lesson["phases"]:
        if not isinstance(phase, dict) or not isinstance(phase.get("steps"), list):
            continue
        steps = []
        for step in phase["steps"]:
            if not isinstance(step, dict):
                continue
            if not (step.get("title") or step.get("instruction")):
                continue
            keys = step.get("shortcuts")
            if isinstance(keys, str):
                keys = [keys]
            elif not isinstance(keys, list):
                keys = []
            mode = _text(step.get("mode")).strip().upper()
            steps.append(
                {
                    "title": _text(step.get("title")),
                    "instruction": _text(step.get("instruction")),
                    "why": _text(step.get("why")),
                    "tool": _text(step.get("tool")),
                    "shortcuts": [_text(k) for k in keys if k],
                    "mode": mode if mode in MODES else "OBJECT",
                    "tip": _text(step.get("tip")),
                    "check": _clean_check(step.get("check")),
                }
            )
        if steps:
            phases.append(
                {
                    "title": _text(phase.get("title")) or f"Phase {len(phases) + 1}",
                    "goal": _text(phase.get("goal")),
                    "steps": steps,
                }
            )
    if not phases:
        raise LessonError("The lesson has no steps.")
    try:
        minutes = int(lesson.get("estimated_minutes") or 0)
    except (TypeError, ValueError):
        minutes = 0
    return {
        "title": _text(lesson.get("title")) or "Lesson",
        "summary": _text(lesson.get("summary")),
        "estimated_minutes": minutes,
        "phases": phases,
    }
