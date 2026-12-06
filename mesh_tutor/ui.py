import textwrap

import bpy
from bpy.types import Panel

from . import checks, lessons, ops, pictures, props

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
            self.draw_course(context)

    def draw_course(self, context):
        layout = self.layout
        course = lessons.course()
        done = ops.completed_ids(context)
        finished = sum(1 for item in course if item["id"] in done)

        layout.label(text="Learn mesh modeling", icon="MESH_MONKEY")
        if course:
            layout.progress(
                factor=finished / len(course), text=f"{finished} of {len(course)} lessons done"
            )

        next_up = next((item for item in course if item["id"] not in done), None)
        if next_up:
            box = layout.box()
            box.label(text="Next up", icon="PLAY")
            box.label(text=next_up["title"])
            wrapped(box, context, next_up["summary"])
            row = box.row()
            row.scale_y = 1.4
            row.operator("mesh_tutor.start_lesson", text="Start", icon="PLAY").lesson_id = next_up["id"]
        elif course:
            layout.label(text="Course complete. Well done!", icon="FUND")

        layout.separator()
        layout.label(text="All lessons")
        col = layout.column(align=True)
        for number, item in enumerate(course, 1):
            text = f"{number}. {item['title']}"
            if item["minutes"]:
                text += f"  ({item['minutes']} min)"
            col.operator(
                "mesh_tutor.start_lesson",
                text=text,
                icon="CHECKMARK" if item["id"] in done else "DOT",
            ).lesson_id = item["id"]

    def draw_lesson(self, context, state):
        layout = self.layout
        steps = state.steps
        index = min(state.current, len(steps) - 1)
        step = steps[index]
        phase = state.phases[step.phase_index]
        done = sum(1 for s in steps if s.done)

        layout.label(text=state.lesson_title, icon="MESH_MONKEY")
        layout.progress(factor=done / len(steps), text=f"{done} of {len(steps)} steps done")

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
        if step.where:
            wrapped(box, context, step.where, icon="VIEWZOOM")
        if step.open:
            box.operator("mesh_tutor.show_where", icon="HAND")
        if step.action:
            box.operator(f"mesh_tutor.{step.action}", icon="IMPORT")
        if context.mode not in checks.CONTEXT_MODES[step.mode]:
            box.operator(
                "mesh_tutor.set_mode",
                text=f"Switch to {MODE_LABELS[step.mode]}",
                icon="ERROR",
            )
        if step.tip:
            wrapped(box.box(), context, step.tip, icon="LIGHT")
        if checks.step_done(context, step.check):
            wrapped(box, context, "Looks right. Click Done, Next when finished.", icon="CHECKBOX_HLT")

        icon = pictures.icon_id(state.lesson_id, index + 1)
        if icon:
            header, body = layout.panel_prop(state, "show_picture")
            header.label(text="What it should look like")
            if body:
                width = (context.region.width / context.preferences.system.ui_scale) - 30
                body.template_icon(icon_value=icon, scale=max(5.0, width / 20))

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

        if ops.lesson_finished(state):
            box = layout.box()
            box.label(text="Lesson complete. Nice work!", icon="FUND")
            row = box.row()
            row.scale_y = 1.3
            row.operator("mesh_tutor.leave", text="Back to Course", icon="FORWARD")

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

        prefs = ops.get_prefs(context)
        if prefs is not None:
            layout.separator()
            layout.label(text="Help in the viewport:")
            row = layout.row(align=True)
            row.prop(prefs, "show_card", toggle=True)
            row.prop(prefs, "show_keys", toggle=True)
            row.prop(prefs, "show_pointer", toggle=True)

        if not ops.lesson_finished(state):
            layout.separator()
            layout.operator("mesh_tutor.leave", icon="LOOP_BACK")


def register():
    bpy.utils.register_class(MESHTUTOR_PT_main)


def unregister():
    bpy.utils.unregister_class(MESHTUTOR_PT_main)
