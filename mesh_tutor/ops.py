import base64
import json
import os
import threading
import time

import bpy
from bpy.props import IntProperty
from bpy.types import Operator

from . import ai, props

REFERENCE_NAME = "Mesh Tutor Reference"
MAX_IMAGE_SIDE = 1568
MAX_RAW_BYTES = 3_500_000
DIRECT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

# The running request. Kept out of the scene so a file saved mid-request does
# not reopen in a permanently "busy" state.
_job = {"thread": None, "result": None, "error": None, "started": 0.0}
last_error = ""


def is_busy():
    return _job["thread"] is not None


def elapsed_seconds():
    return int(time.monotonic() - _job["started"])


def get_prefs(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def get_api_key(context):
    prefs = get_prefs(context)
    key = prefs.api_key.strip() if prefs else ""
    return key or os.environ.get("ANTHROPIC_API_KEY", "").strip()


def encode_image(path):
    """Return (base64 string, media type) for the picture, shrinking it if needed."""
    ext = os.path.splitext(path)[1].lower()
    if ext in DIRECT_TYPES and os.path.getsize(path) <= MAX_RAW_BYTES:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii"), DIRECT_TYPES[ext]

    # Anything else (large files, TGA, EXR, ...) goes through Blender's own
    # image code and comes out as a reasonably sized JPEG.
    image = bpy.data.images.load(path, check_existing=False)
    tmp = os.path.join(bpy.app.tempdir, "mesh_tutor_upload.jpg")
    try:
        width, height = image.size
        if not width or not height:
            raise ai.LessonError("Blender could not read that picture.")
        scale = MAX_IMAGE_SIDE / max(width, height)
        if scale < 1:
            image.scale(max(1, round(width * scale)), max(1, round(height * scale)))
        image.filepath_raw = tmp
        image.file_format = "JPEG"
        image.save()
        with open(tmp, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii"), "image/jpeg"
    finally:
        bpy.data.images.remove(image)
        if os.path.exists(tmp):
            os.remove(tmp)


def add_reference(context, path):
    """Put the picture in the scene as a see-through image facing the front view."""
    existing = bpy.data.objects.get(REFERENCE_NAME)
    if existing:
        bpy.data.objects.remove(existing)
    image = bpy.data.images.load(path, check_existing=True)
    obj = bpy.data.objects.new(REFERENCE_NAME, None)
    obj.empty_display_type = "IMAGE"
    obj.data = image
    obj.empty_display_size = 4.0
    obj.rotation_euler = (1.5707963, 0.0, 0.0)
    obj.empty_image_depth = "BACK"
    obj.use_empty_image_alpha = True
    obj.color[3] = 0.5
    obj.hide_select = True  # so the learner cannot grab it by accident
    context.scene.collection.objects.link(obj)
    return obj


def _redraw(context):
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _worker(api_key, payload):
    try:
        _job["result"] = ai.request_lesson(api_key, payload)
    except ai.LessonError as exc:
        _job["error"] = str(exc)
    except Exception as exc:  # shown in the panel rather than lost in a thread
        _job["error"] = f"Unexpected error: {exc}"


class MESHTUTOR_OT_generate(Operator):
    bl_idname = "mesh_tutor.generate"
    bl_label = "Create Lesson"
    bl_description = "Send the picture to Claude and get a step-by-step modeling lesson"

    _timer = None

    @classmethod
    def poll(cls, context):
        return not is_busy()

    def _fail(self, message):
        global last_error
        last_error = message
        self.report({"ERROR"}, message)
        return {"CANCELLED"}

    def execute(self, context):
        global last_error
        last_error = ""
        state = context.scene.mesh_tutor
        path = bpy.path.abspath(state.image_path)
        if not state.image_path or not os.path.isfile(path):
            return self._fail("Choose a picture first.")
        if not getattr(bpy.app, "online_access", True):
            return self._fail(
                "Blender is offline. Turn on Preferences > System > Network > Allow Online Access."
            )
        api_key = get_api_key(context)
        if not api_key:
            return self._fail("Add your Anthropic API key in the Mesh Tutor add-on preferences.")

        try:
            image_b64, media_type = encode_image(path)
        except ai.LessonError as exc:
            return self._fail(str(exc))
        except (OSError, RuntimeError) as exc:
            return self._fail(f"Could not read the picture: {exc}")

        prefs = get_prefs(context)
        payload = ai.build_payload(
            image_b64,
            media_type,
            state.level,
            state.notes,
            bpy.app.version_string,
            prefs.model if prefs else ai.DEFAULT_MODEL,
        )
        _job.update(result=None, error=None, started=time.monotonic())
        _job["thread"] = threading.Thread(target=_worker, args=(api_key, payload), daemon=True)
        _job["thread"].start()

        self._timer = context.window_manager.event_timer_add(0.5, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        global last_error
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        _redraw(context)
        if _job["thread"].is_alive():
            return {"PASS_THROUGH"}

        context.window_manager.event_timer_remove(self._timer)
        _job["thread"] = None
        if _job["error"]:
            last_error = _job["error"]
            self.report({"ERROR"}, last_error)
            return {"CANCELLED"}

        start_lesson(context, _job["result"])
        self.report({"INFO"}, f"Lesson ready: {context.scene.mesh_tutor.lesson_title}")
        return {"FINISHED"}


def start_lesson(context, lesson):
    """Load a lesson and, if a picture was chosen, put it in the viewport."""
    state = context.scene.mesh_tutor
    props.load_lesson(state, lesson)
    path = bpy.path.abspath(state.image_path) if state.image_path else ""
    if os.path.isfile(path):
        try:
            add_reference(context, path)
        except RuntimeError:
            pass  # the lesson is still usable without the background image


class MESHTUTOR_OT_copy_prompt(Operator):
    bl_idname = "mesh_tutor.copy_prompt"
    bl_label = "Copy Prompt"
    bl_description = (
        "Copy a prompt to paste into any AI chatbot that accepts pictures, "
        "for free lessons without an API key"
    )

    def execute(self, context):
        global last_error
        last_error = ""
        state = context.scene.mesh_tutor
        context.window_manager.clipboard = ai.build_chat_prompt(
            state.level, state.notes, bpy.app.version_string
        )
        self.report({"INFO"}, "Prompt copied. Paste it into the chatbot and attach your picture.")
        return {"FINISHED"}


class MESHTUTOR_OT_paste_lesson(Operator):
    bl_idname = "mesh_tutor.paste_lesson"
    bl_label = "Paste Lesson"
    bl_description = "Read the chatbot's answer from the clipboard and start the lesson"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        global last_error
        try:
            lesson = ai.parse_pasted_lesson(context.window_manager.clipboard)
        except ai.LessonError as exc:
            last_error = str(exc)
            self.report({"ERROR"}, last_error)
            return {"CANCELLED"}
        last_error = ""
        start_lesson(context, lesson)
        self.report({"INFO"}, f"Lesson ready: {context.scene.mesh_tutor.lesson_title}")
        return {"FINISHED"}


class MESHTUTOR_OT_load_library(Operator):
    bl_idname = "mesh_tutor.load_library"
    bl_label = "Start Lesson"
    bl_description = "Start the chosen ready-made lesson. Free, and works offline"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        global last_error
        state = context.scene.mesh_tutor
        path = os.path.join(props.LESSON_DIR, state.library)
        try:
            with open(path, encoding="utf-8") as f:
                lesson = ai.validate_lesson(json.load(f))
        except (OSError, ValueError, ai.LessonError) as exc:
            self.report({"ERROR"}, f"Could not load that lesson: {exc}")
            return {"CANCELLED"}
        last_error = ""
        props.load_lesson(state, lesson)
        return {"FINISHED"}


class MESHTUTOR_OT_step(Operator):
    bl_idname = "mesh_tutor.step"
    bl_label = "Next Step"
    bl_description = "Move through the lesson"
    bl_options = {"REGISTER", "UNDO"}

    direction: IntProperty(default=1)

    def execute(self, context):
        state = context.scene.mesh_tutor
        if not state.steps:
            return {"CANCELLED"}
        if self.direction > 0:
            state.steps[state.current].done = True
        state.current = max(0, min(len(state.steps) - 1, state.current + self.direction))
        return {"FINISHED"}


class MESHTUTOR_OT_jump(Operator):
    bl_idname = "mesh_tutor.jump"
    bl_label = "Go to Step"
    bl_description = "Jump to this step"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty()

    def execute(self, context):
        state = context.scene.mesh_tutor
        if not 0 <= self.index < len(state.steps):
            return {"CANCELLED"}
        state.current = self.index
        return {"FINISHED"}


class MESHTUTOR_OT_set_mode(Operator):
    bl_idname = "mesh_tutor.set_mode"
    bl_label = "Switch Mode"
    bl_description = "Switch to the mode this step needs"

    @classmethod
    def poll(cls, context):
        return context.active_object is not None

    def execute(self, context):
        state = context.scene.mesh_tutor
        mode = state.steps[state.current].mode
        try:
            bpy.ops.object.mode_set(mode=mode)
        except (RuntimeError, TypeError):
            self.report({"WARNING"}, "Select your mesh object first, then try again.")
            return {"CANCELLED"}
        return {"FINISHED"}


class MESHTUTOR_OT_add_reference(Operator):
    bl_idname = "mesh_tutor.add_reference"
    bl_label = "Show Picture in Viewport"
    bl_description = "Place the picture in the scene, facing the front view (Numpad 1)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        path = bpy.path.abspath(context.scene.mesh_tutor.image_path)
        if not os.path.isfile(path):
            self.report({"ERROR"}, "Choose a picture first.")
            return {"CANCELLED"}
        try:
            add_reference(context, path)
        except RuntimeError as exc:
            self.report({"ERROR"}, f"Could not load the picture: {exc}")
            return {"CANCELLED"}
        return {"FINISHED"}


class MESHTUTOR_OT_clear(Operator):
    bl_idname = "mesh_tutor.clear"
    bl_label = "Start Over"
    bl_description = "Discard this lesson so you can create a new one. Your mesh is not touched"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        props.clear_lesson(context.scene.mesh_tutor)
        return {"FINISHED"}


classes = (
    MESHTUTOR_OT_generate,
    MESHTUTOR_OT_copy_prompt,
    MESHTUTOR_OT_paste_lesson,
    MESHTUTOR_OT_load_library,
    MESHTUTOR_OT_step,
    MESHTUTOR_OT_jump,
    MESHTUTOR_OT_set_mode,
    MESHTUTOR_OT_add_reference,
    MESHTUTOR_OT_clear,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
