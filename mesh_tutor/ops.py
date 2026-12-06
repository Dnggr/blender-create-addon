import bpy
from bpy.props import IntProperty, StringProperty
from bpy.types import Operator

from . import lessons, props

# Used when the add-on is loaded without its preferences (as in the tests).
_completed_fallback = set()


def get_prefs(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def completed_ids(context):
    prefs = get_prefs(context)
    if prefs is None:
        return set(_completed_fallback)
    return {i for i in prefs.completed.split(",") if i}


def mark_completed(context, lesson_id):
    prefs = get_prefs(context)
    if prefs is None:
        _completed_fallback.add(lesson_id)
        return
    done = completed_ids(context) | {lesson_id}
    prefs.completed = ",".join(sorted(done))
    context.preferences.is_dirty = True  # so the progress is saved with the preferences


def lesson_finished(state):
    return bool(state.steps) and all(s.done for s in state.steps)


class MESHTUTOR_OT_start_lesson(Operator):
    bl_idname = "mesh_tutor.start_lesson"
    bl_label = "Start Lesson"
    bl_options = {"REGISTER", "UNDO"}

    lesson_id: StringProperty()

    @classmethod
    def description(cls, context, properties):
        for item in lessons.course():
            if item["id"] == properties.lesson_id:
                return item["summary"]
        return "Start this lesson"

    def execute(self, context):
        try:
            lesson = lessons.load(self.lesson_id)
        except lessons.LessonError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        props.load_lesson(context.scene.mesh_tutor, self.lesson_id, lesson)
        return {"FINISHED"}


class MESHTUTOR_OT_step(Operator):
    bl_idname = "mesh_tutor.step"
    bl_label = "Next Step"
    bl_description = "Move through the lesson"

    direction: IntProperty(default=1)

    def execute(self, context):
        state = context.scene.mesh_tutor
        if not state.steps:
            return {"CANCELLED"}
        if self.direction > 0:
            state.steps[state.current].done = True
            if lesson_finished(state) and state.lesson_id:
                mark_completed(context, state.lesson_id)
        state.current = max(0, min(len(state.steps) - 1, state.current + self.direction))
        return {"FINISHED"}


class MESHTUTOR_OT_jump(Operator):
    bl_idname = "mesh_tutor.jump"
    bl_label = "Go to Step"
    bl_description = "Jump to this step"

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


class MESHTUTOR_OT_leave(Operator):
    bl_idname = "mesh_tutor.leave"
    bl_label = "Leave Lesson"
    bl_description = "Go back to the course. Your model is not touched"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if lesson_finished(context.scene.mesh_tutor):
            return self.execute(context)
        return context.window_manager.invoke_confirm(
            self, event, title="Leave this lesson?", message="Your place in the lesson is lost."
        )

    def execute(self, context):
        props.clear_lesson(context.scene.mesh_tutor)
        return {"FINISHED"}


class MESHTUTOR_OT_reset_progress(Operator):
    bl_idname = "mesh_tutor.reset_progress"
    bl_label = "Reset Course Progress"
    bl_description = "Mark every lesson as not done"

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is not None:
            prefs.completed = ""
            context.preferences.is_dirty = True
        _completed_fallback.clear()
        return {"FINISHED"}


classes = (
    MESHTUTOR_OT_start_lesson,
    MESHTUTOR_OT_step,
    MESHTUTOR_OT_jump,
    MESHTUTOR_OT_set_mode,
    MESHTUTOR_OT_leave,
    MESHTUTOR_OT_reset_progress,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
