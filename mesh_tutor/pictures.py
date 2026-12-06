"""The step pictures in pictures/<lesson>/<step number>.jpg, made by tools/make_pictures.py."""

import os

import bpy.utils.previews

PICTURE_DIR = os.path.join(os.path.dirname(__file__), "pictures")
_previews = None


def path_for(lesson_id, step_number):
    stem = os.path.splitext(lesson_id)[0]
    return os.path.join(PICTURE_DIR, stem, f"{step_number:02d}.jpg")


def icon_id(lesson_id, step_number):
    """The preview icon for a step's picture, or 0 if it has none."""
    if _previews is None:
        return 0
    path = path_for(lesson_id, step_number)
    if not os.path.isfile(path):
        return 0
    if path not in _previews:
        _previews.load(path, path, "IMAGE")
    return _previews[path].icon_id


def register():
    global _previews
    _previews = bpy.utils.previews.new()


def unregister():
    global _previews
    if _previews is not None:
        bpy.utils.previews.remove(_previews)
        _previews = None
