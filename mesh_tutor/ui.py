import textwrap

import bpy
from bpy.types import Panel

from . import ops, props

# What bpy.context.mode reports for each lesson mode.
CONTEXT_MODES = {"OBJECT": {"OBJECT"}, "EDIT": {"EDIT_MESH"}, "SCULPT": {"SCULPT"}}
MODE_LABELS = {item[0]: item[1] for item in props.MODE_ITEMS}


def wrapped(layout, context, text, icon="NONE"):
    """Labels do not wrap on their own, so break the text to fit the sidebar."""
    if not text:
        return
    region = context.region
    scale = context.preferences.system.ui_scale
    chars = max(24, int(((region.width if region else 300) - 40) / (6.5 * scale)))
    if icon != "NONE":
        chars -= 5  # the icon column takes room too
    col = layout.column(align=True)
    col.scale_y = 0.85
    first = True
    for paragraph in text.splitlines():
        for line in textwrap.wrap(paragraph, chars) or [""]:
            if icon == "NONE":
                col.label(text=line)
            else:
                # BLANK1 keeps continuation lines aligned under the first one.
                col.label(text=line, icon=icon if first else "BLANK1")
            first = False


class MESHTUTOR_PT_main(Panel):
    bl_idname = "MESHTUTOR_PT_main"
    bl_label = "Mesh Tutor"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Mesh Tutor"

    def draw(self, context):
        state = context.scene.mesh_tutor
        if state.steps:
            self.draw_lesson(context, state)
        else:
            self.draw_setup(context, state)

    def draw_setup(self, context, state):
        layout = self.layout
        col = layout.column()
        col.label(text="What do you want to model?")
        col.prop(state, "image_path", text="")
        col.prop(state, "level")
        col.prop(state, "notes")

        if ops.is_busy():
            box = layout.box()
            box.label(text=f"Writing your lesson... {ops.elapsed_seconds()}s", icon="SORTTIME")
            wrapped(box, context, "This usually takes under a minute. You can keep using Blender.")
            return

        if ops.last_error:
            wrapped(layout.box(), context, ops.last_error, icon="ERROR")

        # Whichever way the learner can actually use goes first.
        has_key = bool(ops.get_api_key(context))
        if has_key:
            self.draw_api(context, has_key)
        self.draw_chatbot(context)
        self.draw_library(context, state)
        if not has_key:
            self.draw_api(context, has_key)

    def draw_api(self, context, has_key):
        box = self.layout.box()
        box.label(text="One click, with an API key", icon="OUTLINER_OB_LIGHT")
        row = box.row()
        row.scale_y = 1.4
        row.enabled = has_key
        row.operator("mesh_tutor.generate", icon="PLAY")
        if not has_key:
            wrapped(
                box,
                context,
                "Paid. Add an Anthropic API key in Preferences > Add-ons > Mesh Tutor "
                "to turn this on.",
            )

    def draw_chatbot(self, context):
        box = self.layout.box()
        box.label(text="Free: use an AI chatbot", icon="COPYDOWN")
        box.operator("mesh_tutor.copy_prompt", text="1. Copy Prompt", icon="COPYDOWN")
        wrapped(
            box,
            context,
            "2. Open a chatbot that accepts pictures, such as the free plan at "
            "claude.ai. Paste the prompt, attach your picture and send.",
        )
        wrapped(box, context, "3. Copy the chatbot's whole answer, then:")
        row = box.row()
        row.scale_y = 1.3
        row.operator("mesh_tutor.paste_lesson", text="Paste Lesson", icon="PASTEDOWN")

    def draw_library(self, context, state):
        box = self.layout.box()
        box.label(text="Free: ready-made lessons", icon="BOOKMARKS")
        box.prop(state, "library", text="")
        box.operator("mesh_tutor.load_library", icon="PLAY")

    def draw_lesson(self, context, state):
        layout = self.layout
        steps = state.steps
        index = min(state.current, len(steps) - 1)
        step = steps[index]
        phase = state.phases[step.phase_index]
        done = sum(1 for s in steps if s.done)

        layout.label(text=state.lesson_title, icon="MESH_MONKEY")
        layout.progress(
            factor=done / len(steps), text=f"{done} of {len(steps)} steps done"
        )

        box = layout.box()
        box.label(
            text=f"Phase {step.phase_index + 1} of {len(state.phases)}: {phase.title}",
            icon="SEQUENCE",
        )
        wrapped(box, context, phase.goal)

        box = layout.box()
        box.label(
            text=f"Step {index + 1}: {step.title}",
            icon="CHECKMARK" if step.done else "RADIOBUT_OFF",
        )
        wrapped(box, context, step.instruction)

        keys = [k for k in step.shortcuts.split(props.SHORTCUT_SEP) if k]
        if keys:
            wrapped(box, context, "   ".join(keys), icon="EVENT_RETURN")
        if step.tool:
            box.label(text=step.tool, icon="TOOL_SETTINGS")
        if context.mode not in CONTEXT_MODES[step.mode]:
            box.operator(
                "mesh_tutor.set_mode",
                text=f"Switch to {MODE_LABELS[step.mode]}",
                icon="ERROR",
            )
        if step.tip:
            wrapped(box.box(), context, step.tip, icon="LIGHT")

        if step.why:
            header, body = layout.panel_prop(state, "show_why")
            header.label(text="Why this step")
            if body:
                wrapped(body, context, step.why)

        row = layout.row(align=True)
        row.scale_y = 1.4
        back = row.row(align=True)
        back.enabled = index > 0
        back.operator("mesh_tutor.step", text="Back", icon="TRIA_LEFT").direction = -1
        last = index == len(steps) - 1
        row.operator(
            "mesh_tutor.step",
            text="Finish" if last else "Done, Next",
            icon="CHECKMARK" if last else "TRIA_RIGHT",
        ).direction = 1
        if done == len(steps):
            layout.label(text="Lesson complete. Nice work!", icon="FUND")

        header, body = layout.panel_prop(state, "show_outline")
        header.label(text="Lesson outline")
        if body:
            wrapped(body, context, state.lesson_summary)
            if state.estimated_minutes:
                body.label(text=f"About {state.estimated_minutes} minutes", icon="TIME")
            col = body.column(align=True)
            shown_phase = -1
            for i, s in enumerate(steps):
                if s.phase_index != shown_phase:
                    shown_phase = s.phase_index
                    col.separator()
                    col.label(text=state.phases[shown_phase].title)
                col.operator(
                    "mesh_tutor.jump",
                    text=f"{i + 1}. {s.title}",
                    icon="CHECKMARK" if s.done else "DOT",
                    depress=(i == index),
                    emboss=(i == index),
                ).index = i

        layout.separator()
        row = layout.row(align=True)
        if state.image_path:
            row.operator("mesh_tutor.add_reference", text="Show Picture", icon="IMAGE_DATA")
        row.operator("mesh_tutor.clear", icon="TRASH")


def register():
    bpy.utils.register_class(MESHTUTOR_PT_main)


def unregister():
    bpy.utils.unregister_class(MESHTUTOR_PT_main)
