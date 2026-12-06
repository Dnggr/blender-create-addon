"""Mesh Tutor: turn a reference picture into a step-by-step modeling lesson."""

import bpy
from bpy.props import EnumProperty, StringProperty
from bpy.types import AddonPreferences

from . import ops, props, ui


class MeshTutorPreferences(AddonPreferences):
    bl_idname = __package__

    api_key: StringProperty(
        name="Anthropic API Key",
        description="Used to send your picture to Claude. Stored in your Blender preferences",
        subtype="PASSWORD",
    )
    model: EnumProperty(
        name="Model",
        items=[
            ("claude-opus-5-5", "Claude Opus 5.5", "Best lessons"),
            ("claude-sonnet-5-5", "Claude Sonnet 5.5", "Faster and about half the price"),
        ],
        default="claude-opus-5-5",
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "api_key")
        layout.prop(self, "model")
        col = layout.column(align=True)
        col.label(text="Get a key at platform.claude.com. Each lesson is one paid API request.")
        col.label(text="If the field is empty, the ANTHROPIC_API_KEY environment variable is used.")


def register():
    bpy.utils.register_class(MeshTutorPreferences)
    props.register()
    ops.register()
    ui.register()


def unregister():
    ui.unregister()
    ops.unregister()
    props.unregister()
    bpy.utils.unregister_class(MeshTutorPreferences)
