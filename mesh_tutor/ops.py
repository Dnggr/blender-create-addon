import json
import math
import os

import bmesh
import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty
from bpy.types import Operator

from . import checks, lessons, overlay, props

HERE = os.path.dirname(__file__)
CHECKPOINT_DIR = os.path.join(HERE, "checkpoints")  # each lesson's result, for lessons that carry on
REFERENCE_DIR = os.path.join(HERE, "references")
PALETTE_PATH = os.path.join(HERE, "palette.png")

# The reference pictures are rendered by tools/make_references.py with these sizes, so the
# character in them is life size in the scene: feet at 0, centred on the middle line.
REFERENCE_SIZE = 1.9  # metres the picture covers, top to bottom
REFERENCE_CENTER = 0.9  # height of the picture's centre
REFERENCES = (
    ("Reference Front", "front.png", (0.0, 1.0, REFERENCE_CENTER), (math.radians(90), 0.0, 0.0)),
    ("Reference Side", "side.png", (-1.0, 0.0, REFERENCE_CENTER), (math.radians(90), 0.0, math.radians(90))),
)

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


def checkpoint_path(lesson_id):
    return os.path.join(CHECKPOINT_DIR, os.path.splitext(lesson_id)[0] + ".blend")


def make_practice_scene(context, title, start, references=False):
    """A scene for the lesson, so the learner's other work is never in the way.

    A lesson that starts "after:<id>" carries on in that lesson's practice scene if the
    learner has it, or else starts from the saved result of that lesson.
    """
    if context.mode != "OBJECT" and context.active_object is not None:
        bpy.ops.object.mode_set(mode="OBJECT")
    scene = None
    if start.startswith("after:"):
        previous = start[6:]
        try:
            previous_title = lessons.load(previous)["title"]
        except lessons.LessonError:
            previous_title = None
        scene = bpy.data.scenes.get(f"Practice: {previous_title}") if previous_title else None
        if scene is not None:
            scene.name = f"Practice: {title}"
    if scene is None:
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
    elif start.startswith("after:") and not any(o.type == "MESH" for o in scene.objects):
        load_checkpoint(scene, start[6:])
    if references:
        add_references(scene)
    return scene


def load_checkpoint(scene, lesson_id):
    """Bring in the objects saved at the end of a lesson."""
    path = checkpoint_path(lesson_id)
    if not os.path.isfile(path):
        return
    with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    for obj in data_to.objects:
        if obj is not None:
            scene.collection.objects.link(obj)
    for image in bpy.data.images:  # the palette was saved with the path on the machine that made it
        if os.path.basename(image.filepath) == os.path.basename(PALETTE_PATH) and image.filepath != PALETTE_PATH:
            image.filepath = PALETTE_PATH
            image.reload()


def add_references(scene):
    """The front and side reference pictures, life size behind the model, as Image > Reference makes them."""
    for name, filename, location, rotation in REFERENCES:
        if name in scene.objects:
            continue
        path = os.path.join(REFERENCE_DIR, filename)
        if not os.path.isfile(path):
            continue
        empty = bpy.data.objects.new(name, None)
        empty.empty_display_type = "IMAGE"
        empty.data = bpy.data.images.load(path, check_existing=True)
        empty.empty_display_size = REFERENCE_SIZE
        empty.location = location
        empty.rotation_euler = rotation
        empty.use_empty_image_alpha = True
        empty.color[3] = 0.5
        empty.show_empty_image_perspective = False  # only in the front and side views
        empty.hide_select = True  # so clicking the model never picks the picture
        scene.collection.objects.link(empty)


def palette_material():
    """An unlit material showing the palette texture, as the video's Emission + Image Texture."""
    mat = bpy.data.materials.get("Palette")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Palette")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(PALETTE_PATH, check_existing=True)
    texture.interpolation = "Closest"  # crisp pixels, the PS1 look
    output.location, emission.location, texture.location = (300, 0), (100, 0), (-250, 0)
    links.new(texture.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    nodes.active = texture
    return mat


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
            scene = make_practice_scene(context, lesson["title"], lesson["start"], lesson["references"])
        else:
            scene = context.scene
        props.load_lesson(scene.mesh_tutor, self.lesson_id, lesson)
        return {"FINISHED"}


class MESHTUTOR_OT_add_references(Operator):
    bl_idname = "mesh_tutor.add_references"
    bl_label = "Add the Reference Pictures"
    bl_description = "Add the course's front and side reference pictures, life size, as Image > Reference does"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        add_references(context.scene)
        if not all(n in context.scene.objects for n in checks.REFERENCE_NAMES):
            self.report({"ERROR"}, "The reference pictures are missing from the add-on.")
            return {"CANCELLED"}
        return {"FINISHED"}


class MESHTUTOR_OT_use_palette(Operator):
    bl_idname = "mesh_tutor.use_palette"
    bl_label = "Use the Palette Texture"
    bl_description = "Give the selected objects a material that shows the course's palette texture"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        meshes = [o for o in context.selected_objects if o.type == "MESH"]
        if not meshes:
            self.report({"ERROR"}, "Select the objects to colour first.")
            return {"CANCELLED"}
        if not os.path.isfile(PALETTE_PATH):
            self.report({"ERROR"}, "The palette texture is missing from the add-on.")
            return {"CANCELLED"}
        mat = palette_material()
        for obj in meshes:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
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
    MESHTUTOR_OT_add_references,
    MESHTUTOR_OT_use_palette,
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
