"""Run with:  blender -b --factory-startup --python tests/test_addon.py"""

import json
import os
import sys
import traceback

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def expect_error(func, *args):
    from mesh_tutor import lessons

    try:
        func(*args)
    except lessons.LessonError:
        return
    raise AssertionError(f"expected LessonError from {func.__name__}{args}")


def main():
    import mesh_tutor
    from mesh_tutor import checks, lessons, ops

    mesh_tutor.register()
    context = bpy.context
    scene = context.scene
    state = scene.mesh_tutor

    # --- the course: every lesson loads, in order, with only known check keys ---
    course = lessons.course()
    ids = [item["id"] for item in course]
    assert ids == sorted(ids) and len(ids) == 6, ids
    assert ids[0] == "01_getting_around.json"
    for lesson_id in ids:
        with open(os.path.join(lessons.LESSON_DIR, lesson_id)) as f:
            raw = json.load(f)
        for phase in raw["phases"]:
            for step in phase["steps"]:
                assert set(step.get("check", {})) <= set(lessons.CHECK_KEYS), (lesson_id, step["title"])
                assert step["mode"] in lessons.MODES, (lesson_id, step["title"])
        assert bpy.ops.mesh_tutor.start_lesson(lesson_id=lesson_id) == {"FINISHED"}
        assert state.lesson_id == lesson_id and len(state.steps) >= 5, lesson_id
    try:
        bpy.ops.mesh_tutor.start_lesson(lesson_id="../ai.py")
    except RuntimeError as exc:
        assert "No such lesson" in str(exc)
    else:
        raise AssertionError("expected a bad lesson id to fail")

    # --- navigation ---
    bpy.ops.mesh_tutor.start_lesson(lesson_id="04_coffee_mug.json")
    assert len(state.phases) == 3 and len(state.steps) == 9
    bpy.ops.mesh_tutor.step(direction=1)
    assert state.current == 1 and state.steps[0].done
    bpy.ops.mesh_tutor.step(direction=-1)
    bpy.ops.mesh_tutor.step(direction=-1)
    assert state.current == 0
    bpy.ops.mesh_tutor.jump(index=8)
    assert state.current == 8
    assert bpy.ops.mesh_tutor.jump(index=99) == {"CANCELLED"}

    # --- live checks against the factory scene (it has a mesh called Cube) ---
    def check(**kwargs):
        return checks.step_done(context, json.dumps(kwargs))

    assert checks.step_done(context, "") is None
    assert check(object="Cube") and not check(object="Cylinder")
    assert check(no_object="Cylinder") and not check(no_object="Cube")
    bpy.ops.mesh.primitive_cylinder_add()
    assert check(object="Cylinder")
    bpy.ops.mesh.primitive_cylinder_add()  # becomes Cylinder.001
    assert check(object="Cylinder") and check(object="Cylinder.001")
    assert check(mode="OBJECT") and not check(mode="EDIT")
    assert not check(modifier="MIRROR")
    context.active_object.modifiers.new("Mirror", "MIRROR")
    assert check(modifier="MIRROR")
    bpy.ops.object.mode_set(mode="EDIT")
    context.tool_settings.mesh_select_mode = (False, False, True)
    assert check(mode="EDIT", select_mode="FACE")
    assert not check(mode="EDIT", select_mode="EDGE")
    assert not check(mode="EDIT", select_mode="FACE", object="Nothing")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Mode switching from the panel button.
    state.current = 2  # an EDIT step in the mug lesson
    assert bpy.ops.mesh_tutor.set_mode() == {"FINISHED"}
    assert context.mode == "EDIT_MESH", context.mode
    bpy.ops.object.mode_set(mode="OBJECT")

    # --- finishing a lesson records it in the course progress ---
    assert "04_coffee_mug.json" not in ops.completed_ids(context)
    state.current = 0
    for _ in range(len(state.steps)):
        bpy.ops.mesh_tutor.step(direction=1)
    assert ops.lesson_finished(state)
    assert "04_coffee_mug.json" in ops.completed_ids(context)
    bpy.ops.mesh_tutor.leave()
    assert not state.steps and not state.lesson_id
    bpy.ops.mesh_tutor.reset_progress()
    assert not ops.completed_ids(context)

    # --- hand-written lessons are cleaned up rather than trusted ---
    messy = lessons.validate_lesson({
        "title": "Chair", "estimated_minutes": "about 30",
        "phases": [
            {"title": "Empty", "steps": []},
            {"steps": [
                {"title": "Add cube", "shortcuts": "Shift+A", "mode": "edit",
                 "check": {"object": "Cube", "mode": "edit", "bogus": "x", "modifier": 3}},
                {"title": "Weird", "mode": "TEXTURE_PAINT", "check": "not a dict"},
                "not a step",
            ]},
        ],
    })
    assert messy["estimated_minutes"] == 0 and len(messy["phases"]) == 1
    steps = messy["phases"][0]["steps"]
    assert len(steps) == 2 and messy["phases"][0]["title"] == "Phase 1"
    assert steps[0]["shortcuts"] == ["Shift+A"] and steps[0]["mode"] == "EDIT"
    assert steps[0]["check"] == {"object": "Cube", "mode": "EDIT"}
    assert steps[1]["mode"] == "OBJECT" and steps[1]["check"] == {}
    expect_error(lessons.validate_lesson, {"phases": [{"steps": []}]})
    expect_error(lessons.validate_lesson, "nope")
    expect_error(lessons.load, "missing.json")

    mesh_tutor.unregister()
    assert not hasattr(bpy.types.Scene, "mesh_tutor")
    print("ALL TESTS PASSED")


try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
