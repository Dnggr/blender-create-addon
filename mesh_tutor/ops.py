import json

import bmesh
import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty
from bpy.types import Operator

from . import lessons, overlay, props

# Used when the add-on is loaded without its preferences (as in the tests).
_completed_fallback = set()

# Events too frequent or meaningless to show as key presses.
IGNORED_EVENTS = {
    "MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "TRACKPADPAN", "TRACKPADZOOM", "MOUSEROTATE",
    "TIMER", "TIMER0", "TIMER1", "TIMER2", "TIMER_JOBS", "TIMER_AUTOSAVE",
    "TIMER_REPORT", "TIMERREGION", "WINDOW_DEACTIVATE", "ACTIONZONE_AREA",
    "ACTIONZONE_REGION", "ACTIONZONE_FULLSCREEN", "NONE",
}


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


def make_practice_scene(context, title, start):
    """A new scene for the lesson, so the learner's other work is never in the way."""
    if context.mode != "OBJECT" and context.active_object is not None:
        bpy.ops.object.mode_set(mode="OBJECT")
    scene = bpy.data.scenes.new(f"Practice: {title}")
    context.window.scene = scene
    if start == "cube":
        mesh = bpy.data.meshes.new("Cube")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new("Cube", mesh)
        scene.collection.objects.link(obj)
        view_layer = scene.view_layers[0]
        view_layer.objects.active = obj
        obj.select_set(True, view_layer=view_layer)
    return scene


def view3d_window_region(context):
    """The 3D Viewport's main region, preferring the one the button was pressed in."""
    areas = [context.area] if context.area and context.area.type == "VIEW_3D" else []
    areas += [a for a in context.screen.areas if a.type == "VIEW_3D"]
    for area in areas:
        for region in area.regions:
            if region.type == "WINDOW":
                return area, region
    return None, None


class MESHTUTOR_OT_start_lesson(Operator):
    bl_idname = "mesh_tutor.start_lesson"
    bl_label = "Start Lesson"
    bl_options = {"REGISTER", "UNDO"}

    lesson_id: StringProperty()
    new_scene: BoolProperty(
        name="Practice Scene",
        description="Open the lesson in a new scene of its own",
        default=True,
        options={"SKIP_SAVE"},
    )

    @classmethod
    def description(cls, context, properties):
        for item in lessons.course():
            if item["id"] == properties.lesson_id:
                return item["summary"] + "\n\nOpens in a new practice scene, so your other work is untouched"
        return "Start this lesson"

    def execute(self, context):
        try:
            lesson = lessons.load(self.lesson_id)
        except lessons.LessonError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if self.new_scene and context.window is not None:
            scene = make_practice_scene(context, lesson["title"], lesson["start"])
        else:
            scene = context.scene
        props.load_lesson(scene.mesh_tutor, self.lesson_id, lesson)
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
        step = props.current_step(context.scene.mesh_tutor)
        try:
            bpy.ops.object.mode_set(mode=step.mode)
        except (RuntimeError, TypeError, AttributeError):
            self.report({"WARNING"}, "Select your mesh object first, then try again.")
            return {"CANCELLED"}
        return {"FINISHED"}


class MESHTUTOR_OT_show_where(Operator):
    bl_idname = "mesh_tutor.show_where"
    bl_label = "Show Me"
    bl_description = "Open the menu or editor tab where this command lives"

    @classmethod
    def poll(cls, context):
        step = props.current_step(context.scene.mesh_tutor)
        return step is not None and bool(step.open)

    def execute(self, context):
        target = json.loads(props.current_step(context.scene.mesh_tutor).open)
        if "menu" in target:
            menu = target["menu"]
            if not hasattr(bpy.types, menu):
                self.report({"ERROR"}, f"This version of Blender has no menu called {menu}.")
                return {"CANCELLED"}
            area, region = view3d_window_region(context)
            if area is None:
                self.report({"ERROR"}, "Open a 3D Viewport first.")
                return {"CANCELLED"}
            with context.temp_override(area=area, region=region):
                bpy.ops.wm.call_menu(name=menu)
            return {"FINISHED"}

        tab = target.get("properties")
        opened = False
        for area in context.screen.areas:
            if area.type != "PROPERTIES":
                continue
            try:
                area.spaces.active.context = tab
                opened = True
            except TypeError:
                pass  # that tab is not available, usually because nothing is selected
        if not opened:
            self.report(
                {"WARNING"},
                "Select your object first, and make sure a Properties editor is open.",
            )
            return {"CANCELLED"}
        self.report({"INFO"}, "Opened the tab in the Properties editor on the right.")
        return {"FINISHED"}


class MESHTUTOR_OT_key_watch(Operator):
    """Runs in the background during a lesson and notes key presses, passing every
    event on untouched, so the keycaps in the viewport can light up."""

    bl_idname = "mesh_tutor.key_watch"
    bl_label = "Watch Key Presses"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        if overlay.watching:
            return {"CANCELLED"}
        overlay.watching = True
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        prefs = get_prefs(context)
        state = getattr(context.scene, "mesh_tutor", None)
        wanted = prefs is None or prefs.show_key_presses
        if not overlay.watching or not wanted or not (state and state.steps):
            overlay.watching = False
            return {"CANCELLED", "PASS_THROUGH"}
        if event.type not in IGNORED_EVENTS:
            overlay.note_event(event)
            for area in context.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
        return {"PASS_THROUGH"}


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
    MESHTUTOR_OT_show_where,
    MESHTUTOR_OT_key_watch,
    MESHTUTOR_OT_leave,
    MESHTUTOR_OT_reset_progress,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
