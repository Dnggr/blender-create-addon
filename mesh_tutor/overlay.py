"""Draws the tutor on top of the 3D viewport: a step card, keycaps and a label above
the object the step is about. Also watches key presses so keycaps can light up."""

import json
import time

import blf
import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from . import checks, props

# --- shortcut labels -> Blender event types ---------------------------------------

MODIFIER_EVENTS = {
    "SHIFT": {"LEFT_SHIFT", "RIGHT_SHIFT"},
    "CTRL": {"LEFT_CTRL", "RIGHT_CTRL"},
    "ALT": {"LEFT_ALT", "RIGHT_ALT"},
}
NAMED_EVENTS = {
    "TAB": {"TAB"},
    "ENTER": {"RET", "NUMPAD_ENTER"},
    "ESC": {"ESC"},
    "SPACE": {"SPACE"},
    "CLICK": {"LEFTMOUSE"},
    "LEFT CLICK": {"LEFTMOUSE"},
    "RIGHT CLICK": {"RIGHTMOUSE"},
    "MIDDLE MOUSE": {"MIDDLEMOUSE"},
    "SCROLL WHEEL": {"WHEELUPMOUSE", "WHEELDOWNMOUSE"},
    "NUMPAD .": {"NUMPAD_PERIOD"},
    ".": {"PERIOD"},
}
DIGITS = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE"]


def events_for(label):
    """The event types that count as pressing this key label, or None for a value to type."""
    key = label.strip().upper()
    if key.endswith(" DRAG"):
        key = key[: -len(" DRAG")]
    if key in MODIFIER_EVENTS:
        return MODIFIER_EVENTS[key]
    if key in NAMED_EVENTS:
        return NAMED_EVENTS[key]
    if len(key) == 1 and key.isalpha():
        return {key}
    if len(key) == 1 and key.isdigit():
        return {DIGITS[int(key)]}
    if key.startswith("NUMPAD ") and key[7:].isdigit():
        return {"NUMPAD_" + key[7:]}
    if key.startswith("F") and key[1:].isdigit():
        return {key}
    return None  # something to type, such as 0.12


def keycaps(shortcuts):
    """Turn ["Shift+A", "0.12"] into [[("Shift", events), ("A", events)], [("0.12", None)]]."""
    combos = []
    for shortcut in shortcuts:
        parts = [p for p in shortcut.split("+") if p.strip()] if "+" in shortcut else [shortcut]
        combos.append([(p.strip(), events_for(p)) for p in parts])
    return combos


# --- key watching -------------------------------------------------------------------

LIT_SECONDS = 0.7
_pressed = {}  # event type -> time of the last press
_held = set()  # event types currently held down
watching = False


def note_event(event):
    if event.value == "PRESS":
        _pressed[event.type] = time.monotonic()
        _held.add(event.type)
    elif event.value == "RELEASE":
        _held.discard(event.type)


def recently_pressed(seconds=LIT_SECONDS + 0.3):
    now = time.monotonic()
    return bool(_held) or any(now - t < seconds for t in _pressed.values())


def is_lit(events):
    if not events:
        return False
    now = time.monotonic()
    return any(e in _held or now - _pressed.get(e, -10) < LIT_SECONDS for e in events)


# --- drawing helpers ----------------------------------------------------------------

FONT = 0
CARD_BG = (0.09, 0.09, 0.1, 0.88)
ACCENT = (0.96, 0.55, 0.18, 1.0)
CAP_BG = (0.2, 0.2, 0.22, 0.95)
CAP_LIT = (0.96, 0.55, 0.18, 1.0)
VALUE_BG = (0.14, 0.24, 0.36, 0.95)
TEXT = (0.95, 0.95, 0.95, 1.0)
MUTED = (0.75, 0.75, 0.78, 1.0)
DONE = (0.45, 0.82, 0.45, 1.0)

_shader = None


def _uniform_shader():
    global _shader
    if _shader is None:
        _shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    return _shader


def rect(x, y, w, h, color):
    shader = _uniform_shader()
    verts = ((x, y), (x + w, y), (x + w, y + h), (x, y + h))
    batch = batch_for_shader(shader, "TRIS", {"pos": verts}, indices=((0, 1, 2), (0, 2, 3)))
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def triangle(points, color):
    shader = _uniform_shader()
    batch = batch_for_shader(shader, "TRIS", {"pos": points})
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def text(x, y, string, size, color):
    blf.size(FONT, size)
    blf.color(FONT, *color)
    blf.position(FONT, x, y, 0)
    blf.draw(FONT, string)


def text_width(string, size):
    blf.size(FONT, size)
    return blf.dimensions(FONT, string)[0]


def wrap(string, size, width):
    lines, line = [], ""
    for word in string.split():
        candidate = f"{line} {word}".strip()
        if line and text_width(candidate, size) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def _visible_box(context):
    """Left and right edges of the viewport not covered by the toolbar or sidebar."""
    region = context.region
    left, right = 0, region.width
    if context.preferences.system.use_region_overlap:
        for r in context.area.regions:
            if r.width <= 1:
                continue
            if r.type == "UI":
                right = min(right, r.x - region.x)
            elif r.type == "TOOLS":
                left = max(left, r.x - region.x + r.width)
    return left, right


# --- the three overlays -------------------------------------------------------------


def draw_card(context, state, step, scale, left, right):
    index = min(state.current, len(state.steps) - 1)
    width = min(560 * scale, right - left - 40 * scale)
    if width < 200 * scale:
        return
    pad = 12 * scale
    title_size = 15 * scale
    body_size = 12.5 * scale
    title = f"Step {index + 1} of {len(state.steps)}: {step.title}"
    body = wrap(step.instruction, body_size, width - 2 * pad)[:4]
    done = checks.step_done(context, step.check)
    line_h = body_size * 1.45
    height = pad * 2 + title_size * 1.6 + line_h * len(body) + (line_h if done else 0)
    x = left + (right - left - width) / 2
    y = context.region.height - height - 50 * scale
    rect(x, y, width, height, CARD_BG)
    rect(x, y, 4 * scale, height, DONE if done else ACCENT)
    cursor = y + height - pad - title_size
    text(x + pad, cursor, title, title_size, TEXT)
    cursor -= title_size * 0.6
    for line in body:
        cursor -= line_h
        text(x + pad, cursor, line, body_size, MUTED)
    if done:
        cursor -= line_h
        text(x + pad, cursor, "Looks right. Click Done, Next in the sidebar.", body_size, DONE)


def draw_keys(context, step, scale, left, right):
    keys = [k for k in step.shortcuts.split(props.SHORTCUT_SEP) if k]
    if not keys:
        return
    size = 14 * scale
    pad = 9 * scale
    cap_h = size + 2 * pad
    gap = 6 * scale
    plus_w = text_width("+", size) + 2 * gap

    # Lay the combos out in rows from the right edge, wrapping when a row is full.
    max_w = min(700 * scale, right - left - 40 * scale)
    rows, row, row_w = [], [], 0
    for combo in keycaps(keys):
        widths = [max(cap_h, text_width(label, size) + 2 * pad) for label, _ in combo]
        combo_w = sum(widths) + plus_w * (len(combo) - 1)
        if row and row_w + combo_w + 3 * gap > max_w:
            rows.append((row, row_w))
            row, row_w = [], 0
        row.append((combo, widths))
        row_w += combo_w + (3 * gap if len(row) > 1 else 0)
    rows.append((row, row_w))

    y = 24 * scale + (len(rows) - 1) * (cap_h + gap)
    text(right - 20 * scale - text_width("Press:", 11 * scale), y + cap_h + 6 * scale, "Press:", 11 * scale, MUTED)
    for row, row_w in rows:
        x = right - 20 * scale - row_w
        for n, (combo, widths) in enumerate(row):
            if n:
                x += 3 * gap
            for i, ((label, events), w) in enumerate(zip(combo, widths)):
                if i:
                    text(x + gap, y + pad, "+", size, MUTED)
                    x += plus_w
                if events is None:
                    color = VALUE_BG  # a value to type rather than a key
                else:
                    color = CAP_LIT if is_lit(events) else CAP_BG
                rect(x, y, w, cap_h, color)
                rect(x, y, w, 2 * scale, (0, 0, 0, 0.35))
                text(x + (w - text_width(label, size)) / 2, y + pad, label, size, TEXT)
                x += w
        y -= cap_h + gap


def draw_pointer(context, step, scale):
    if not step.point_at:
        return
    try:
        point = json.loads(step.point_at)
    except ValueError:
        return
    obj = checks.pointed_object(context, point.get("object", ""))
    rv3d = context.region_data
    if obj is None or rv3d is None:
        return
    at = point.get("at")
    if at:
        # A spot on the mesh, such as the vertex to grab: the arrow touches it.
        target = obj.matrix_world @ Vector(at)
    else:
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        target = Vector(
            (
                sum(c.x for c in corners) / 8,
                sum(c.y for c in corners) / 8,
                max(c.z for c in corners),
            )
        )
    spot = location_3d_to_region_2d(context.region, rv3d, target)
    if spot is None:
        return
    label = point.get("text") or step.title
    size = 13 * scale
    pad = 8 * scale
    w = text_width(label, size) + 2 * pad
    h = size + 2 * pad
    tip = 12 * scale
    x = spot.x - w / 2
    y = spot.y + (2 * scale if at else 18 * scale) + tip
    rect(x, y, w, h, ACCENT)
    if at:
        dot = 4 * scale
        rect(spot.x - dot, spot.y - dot, 2 * dot, 2 * dot, ACCENT)
    triangle(((spot.x - tip, y), (spot.x + tip, y), (spot.x, y - tip)), ACCENT)
    text(x + pad, y + pad, label, size, (0.08, 0.08, 0.08, 1.0))


def _draw_callback():
    draw(bpy.context)


def draw(context):
    scene = context.scene
    state = getattr(scene, "mesh_tutor", None)
    step = props.current_step(state) if state else None
    if step is None:
        return
    prefs = _prefs(context)
    scale = context.preferences.system.ui_scale
    left, right = _visible_box(context)
    gpu.state.blend_set("ALPHA")
    try:
        if prefs is None or prefs.show_pointer:
            draw_pointer(context, step, scale)
        if prefs is None or prefs.show_card:
            draw_card(context, state, step, scale, left, right)
        if prefs is None or prefs.show_keys:
            draw_keys(context, step, scale, left, right)
    finally:
        gpu.state.blend_set("NONE")


def _prefs(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


_handle = None


def register():
    global _handle
    _handle = bpy.types.SpaceView3D.draw_handler_add(_draw_callback, (), "WINDOW", "POST_PIXEL")


def unregister():
    global _handle, watching
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, "WINDOW")
        _handle = None
    watching = False
