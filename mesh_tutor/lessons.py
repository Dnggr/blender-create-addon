"""Loads the ready-made lessons in lessons/. No bpy imports, so it can be tested anywhere.

A lesson file is JSON: title, summary, estimated_minutes, start (what the practice scene
starts with: "cube", "empty", or "after:<lesson id>" to carry on from that lesson's
result), references (true to show the course's reference pictures) and phases, each
with a title, a goal and steps.

A step has title, instruction, why, tool, shortcuts, mode and tip, and optionally:
  where     where the command is found in Blender's menus, as plain text
  open      what the Show Me button opens: {"menu": <menu class>} or
            {"properties": <Properties editor tab, such as MODIFIER>}
  point_at  a label drawn above an object in the viewport: {"object": <name>, "text": <label>}
  check     what the scene looks like once the step is done (see CHECK_KEYS)

Files are taught in filename order.
"""

import functools
import json
import os

LESSON_DIR = os.path.join(os.path.dirname(__file__), "lessons")
MODES = ("OBJECT", "EDIT", "SCULPT", "POSE")

STARTS = ("cube", "empty")

# What a step's "check" may ask about the scene. checks.py evaluates them. Object
# names are compared without Blender's numeric suffix, so "Cube" covers Cube.001.
CHECK_KEYS = {
    "mode": "the mode the learner is in: OBJECT, EDIT or SCULPT",
    "select_mode": "the Edit Mode select mode: VERTEX, EDGE or FACE",
    "object": "a mesh object with this name exists",
    "count": "with object: at least this many of them exist",
    "no_object": "no mesh object has this name",
    "modifier": "some mesh object has a modifier of this type, such as MIRROR",
    "materials": "some mesh object has at least this many materials (colours)",
    "rig": "an armature object with this name exists, such as metarig",
    "references": "the reference pictures are in the scene (any value)",
    "view_transform": "Color Management's View Transform, such as Standard",
}

# Buttons a step can show, which do the step's fiddly part for the learner.
ACTIONS = {
    "add_references": "Add the Reference Pictures",
    "use_palette": "Use the Palette Texture",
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
        if key in ("count", "materials"):
            if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
                cleaned[key] = value
        elif key in CHECK_KEYS and isinstance(value, str) and value:
            cleaned[key] = value.upper() if key in _UPPERCASE_KEYS else value
    if "count" in cleaned and "object" not in cleaned:
        del cleaned["count"]
    return cleaned


def _safe_id(lesson_id):
    return bool(lesson_id) and lesson_id.endswith(".json") and not any(c in lesson_id for c in "/\\:")


def _clean_open(value):
    if not isinstance(value, dict):
        return {}
    for key in ("menu", "properties"):
        if isinstance(value.get(key), str) and value[key]:
            return {key: value[key]}
    return {}


def _clean_point(value):
    if not isinstance(value, dict) or not isinstance(value.get("object"), str):
        return {}
    cleaned = {"object": value["object"], "text": _text(value.get("text"))}
    at = value.get("at")
    if (
        isinstance(at, list)
        and len(at) == 3
        and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in at)
    ):
        cleaned["at"] = [float(c) for c in at]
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
                    "where": _text(step.get("where")),
                    "open": _clean_open(step.get("open")),
                    "point_at": _clean_point(step.get("point_at")),
                    "check": _clean_check(step.get("check")),
                    "action": step["action"] if step.get("action") in ACTIONS else "",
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
    start = _text(lesson.get("start"))
    if start.lower() in STARTS:
        start = start.lower()
    elif not (start.startswith("after:") and _safe_id(start[6:])):
        start = "cube"
    return {
        "start": start,
        "references": lesson.get("references") is True,
        "title": _text(lesson.get("title")) or "Lesson",
        "summary": _text(lesson.get("summary")),
        "estimated_minutes": minutes,
        "phases": phases,
    }
