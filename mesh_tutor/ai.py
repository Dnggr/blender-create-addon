"""Talks to the Claude API. No bpy imports, so this can be tested outside Blender.

Raw HTTP through `requests` (bundled with Blender) rather than the Anthropic
SDK: the SDK and its compiled dependencies are not available in Blender's
Python, and an extension cannot pip-install them.
"""

import json

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
DEFAULT_MODEL = "claude-opus-5-5"

LEVELS = {
    "BEGINNER": (
        "A beginner who has opened Blender only a few times. Spell out every "
        "key press and say where menus are. Prefer the simplest technique that works."
    ),
    "INTERMEDIATE": (
        "Comfortable with navigation, Edit Mode and the basic tools. Skip the "
        "basics and spend the words on technique and topology."
    ),
    "ADVANCED": (
        "An experienced modeler. Be terse, and focus on efficient workflow and "
        "clean topology choices."
    ),
}

_STEP = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "instruction": {"type": "string"},
        "why": {"type": "string"},
        "tool": {"type": "string"},
        "shortcuts": {"type": "array", "items": {"type": "string"}},
        "mode": {"type": "string", "enum": ["OBJECT", "EDIT", "SCULPT"]},
        "tip": {"type": "string"},
    },
    "required": ["title", "instruction", "why", "tool", "shortcuts", "mode", "tip"],
    "additionalProperties": False,
}

_PHASE = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "goal": {"type": "string"},
        "steps": {"type": "array", "items": _STEP},
    },
    "required": ["title", "goal", "steps"],
    "additionalProperties": False,
}

LESSON_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "estimated_minutes": {"type": "integer"},
        "phases": {"type": "array", "items": _PHASE},
    },
    "required": ["title", "summary", "estimated_minutes", "phases"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """\
You are a patient Blender modeling instructor. The learner gives you a reference \
picture of something they want to build as a mesh. Write the lesson that takes them \
from an empty scene to a finished mesh of that subject, modeled by hand, so that they \
learn the technique along the way. A Blender add-on shows your steps one at a time in \
a sidebar while the learner works in the 3D viewport, so they read one step, do it, \
and move on.

The learner: {level}
They are using Blender {version}. Use that version's default keymap and its menu and \
tool names.

Shaping the lesson:
- Phases are milestones where the model visibly changes, such as blocking out the \
overall shape, building the main forms, adding details, and cleaning up. Use between \
three and seven phases with three to eight steps each; a simple subject needs fewer.
- One step is one action the learner can carry out and then see the result of. Give \
concrete numbers where they help (how many loop cuts, roughly how far to scale), \
judged from the proportions in the picture.
- Start from the primitive that best matches the subject, and say why you chose it.
- The add-on places the picture in the scene as a background image facing the front \
view, so the learner can press Numpad 1 to see it behind their mesh. Decide what kind \
of picture it is and say so in the summary. A flat drawing, icon, or straight-on front \
or side view can be traced: have the learner match the outline against it. A photo or \
drawing taken at an angle cannot be traced, because perspective distorts it; tell the \
learner to use it only as a guide to proportions and to judge by eye.
- A picture is flat and the mesh is not, and going from one to the other is the part \
learners find hardest, so teach it explicitly. The picture gives two dimensions; you \
supply the third. Work out the depth from what the subject is (a mug is as deep as it \
is wide, a sword is thin, a face curves back from the nose), state it as a proportion \
of something the learner can see, such as "about half as deep as it is wide", and say \
that it is your estimate. Give depth its own steps: after the outline matches from the \
front, send the learner to the side view (Numpad 3) and the top view (Numpad 7) to \
shape the thickness there, and have them orbit to check the form before moving on. \
Pick the technique that suits how this shape gains depth, such as extruding a traced \
outline, starting from a solid primitive, spinning a profile for round objects, or a \
Mirror modifier for symmetric ones, and explain the choice.
- Where the picture hides a side of the subject, such as the back, say so and tell \
the learner what to assume.
- Cover mesh modeling only. Leave out materials, lighting and rendering.

The fields of each step:
- instruction: what to do, in one to three sentences.
- why: what this step teaches, or why this approach suits this shape.
- tool: the Blender tool or operator the step uses.
- shortcuts: the keys to press, in order, each as its own entry, written like "Tab", \
"Ctrl+R" or "Shift+A".
- mode: the mode the learner must be in while doing the step.
- tip: a common mistake to avoid at this step, or an empty string if there is none.

The summary describes what you see in the picture and the overall approach, in two or \
three sentences. Write everything as plain text without markdown, because the sidebar \
shows the raw characters.\
"""


class LessonError(Exception):
    """A failure with a message that is fit to show the user."""


def build_payload(image_b64, media_type, level, notes, blender_version, model=DEFAULT_MODEL):
    ask = "Here is my reference picture. Write the lesson for modeling it."
    if notes.strip():
        ask += "\n\nNotes from me: " + notes.strip()
    return {
        "model": model,
        "max_tokens": 16000,
        "system": SYSTEM_PROMPT.format(
            level=LEVELS.get(level, LEVELS["BEGINNER"]), version=blender_version
        ),
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": image_b64},
                    },
                    {"type": "text", "text": ask},
                ],
            }
        ],
        "output_config": {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": LESSON_SCHEMA},
        },
        # If a safety classifier declines the request, the API retries it on
        # another model inside the same call.
        "fallbacks": "default",
    }


def _post(api_key, payload, timeout):
    import requests

    headers = {
        "content-type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": API_VERSION,
    }
    if "fallbacks" in payload:
        headers["anthropic-beta"] = FALLBACK_BETA
    try:
        return requests.post(API_URL, headers=headers, json=payload, timeout=(15, timeout))
    except requests.exceptions.Timeout:
        raise LessonError("The request timed out. Try again.")
    except requests.exceptions.RequestException as exc:
        raise LessonError(f"Could not reach the Claude API: {exc}")


def _error_message(response):
    try:
        return response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return response.text[:300]


def request_lesson(api_key, payload, timeout=600):
    """Send the request and return the lesson as a dict. Blocks; run it in a thread."""
    response = _post(api_key, payload, timeout)
    if response.status_code == 400 and "fallback" in _error_message(response).lower():
        # The account or model does not accept the fallbacks parameter.
        payload = {k: v for k, v in payload.items() if k != "fallbacks"}
        response = _post(api_key, payload, timeout)

    status = response.status_code
    if status == 401:
        raise LessonError("The API key was rejected. Check it in the add-on preferences.")
    if status == 429:
        raise LessonError("Rate limited by the Claude API. Wait a minute and try again.")
    if status >= 500:
        raise LessonError(f"The Claude API is having trouble (HTTP {status}). Try again shortly.")
    if status != 200:
        raise LessonError(f"Claude API error (HTTP {status}): {_error_message(response)}")
    try:
        body = response.json()
    except ValueError:
        raise LessonError("The Claude API returned a response that is not JSON.")
    return parse_response(body)


def parse_response(body):
    stop = body.get("stop_reason")
    if stop == "refusal":
        raise LessonError("Claude declined to write a lesson for this picture. Try a different one.")
    if stop == "max_tokens":
        raise LessonError("The lesson was cut off before it finished. Try again or use a simpler picture.")
    text = next((b.get("text", "") for b in body.get("content", []) if b.get("type") == "text"), "")
    try:
        lesson = json.loads(text)
    except ValueError:
        raise LessonError("Claude's reply was not a valid lesson. Try again.")
    return validate_lesson(lesson)


_EXAMPLE = {
    "title": "Short name of the model",
    "summary": "Two or three sentences on what you see in the picture and the approach.",
    "estimated_minutes": 30,
    "phases": [
        {
            "title": "Phase name",
            "goal": "What the model looks like at the end of this phase.",
            "steps": [
                {
                    "title": "Step name",
                    "instruction": "What to do.",
                    "why": "What this teaches.",
                    "tool": "Add > Mesh > Cylinder",
                    "shortcuts": ["Shift+A"],
                    "mode": "OBJECT",
                    "tip": "",
                }
            ],
        }
    ],
}

CHAT_FORMAT = """\
Reply with only one JSON object and nothing before or after it, so the add-on can \
read it. Use exactly this shape, with as many phases and steps as the lesson needs. \
"mode" must be "OBJECT", "EDIT" or "SCULPT", and "tip" may be an empty string.

{example}"""


def build_chat_prompt(level, notes, blender_version):
    """The prompt for the free path: pasted into any chatbot along with the picture."""
    parts = [
        SYSTEM_PROMPT.format(level=LEVELS.get(level, LEVELS["BEGINNER"]), version=blender_version),
        "I have attached my reference picture. Write the lesson for modeling it.",
    ]
    if notes.strip():
        parts.append("Notes from me: " + notes.strip())
    parts.append(CHAT_FORMAT.format(example=json.dumps(_EXAMPLE, indent=2)))
    return "\n\n".join(parts)


def parse_pasted_lesson(text):
    """Pull the lesson out of a chatbot's answer, which may wrap it in prose or ``` fences."""
    text = text or ""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LessonError(
            "There is no lesson on the clipboard. Copy the chatbot's whole answer, "
            "then click Paste Lesson again."
        )
    try:
        lesson = json.loads(text[start : end + 1])
    except ValueError:
        raise LessonError(
            "The chatbot's answer is not a readable lesson. Ask it to reply with only "
            "the JSON, copy the answer again and retry."
        )
    return validate_lesson(lesson)


def _text(value):
    if value is None:
        return ""
    return value if isinstance(value, str) else str(value)


MODES = ("OBJECT", "EDIT", "SCULPT")


def validate_lesson(lesson):
    """Return a clean copy of the lesson, or raise if nothing usable is in it.

    API answers already match the schema; chatbot answers and hand-written
    lessons may not, so every field is checked and given a fallback.
    """
    if not isinstance(lesson, dict) or not isinstance(lesson.get("phases"), list):
        raise LessonError("The lesson has no phases. Try again.")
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
        raise LessonError("The lesson has no steps. Try again.")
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
