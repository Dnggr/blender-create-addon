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
    from mesh_tutor import checks, lessons, ops, overlay, pictures

    PROPERTIES_TABS = {
        item.identifier for item in bpy.types.SpaceProperties.bl_rna.properties["context"].enum_items
    } | {"MODIFIER", "DATA", "MATERIAL"}

    mesh_tutor.register()
    context = bpy.context
    scene = context.scene
    state = scene.mesh_tutor

    # --- the course: every lesson loads, in order, with only known check keys ---
    course = lessons.course()
    ids = [item["id"] for item in course]
    assert ids == sorted(ids) and len(ids) == 13, ids
    assert ids[0] == "01_getting_around.json"
    for lesson_id in ids:
        with open(os.path.join(lessons.LESSON_DIR, lesson_id)) as f:
            raw = json.load(f)
        start = raw.get("start")
        assert start in lessons.STARTS or start[6:] in ids[: ids.index(lesson_id)], lesson_id
        if start.startswith("after:"):
            assert os.path.isfile(ops.checkpoint_path(start[6:])), f"{lesson_id}: no checkpoint for {start}"
        number = 0
        for phase in raw["phases"]:
            for step in phase["steps"]:
                number += 1
                where = f"{lesson_id} step {number} ({step['title']})"
                assert set(step.get("check", {})) <= set(lessons.CHECK_KEYS), where
                assert step["mode"] in lessons.MODES, where
                assert step.get("action", "") in ("",) + tuple(lessons.ACTIONS), where
                if step.get("action"):
                    assert hasattr(bpy.ops.mesh_tutor, step["action"]), where
                assert step.get("where"), f"{where} has no 'where'"
                menu = step.get("open", {}).get("menu")
                assert menu is None or hasattr(bpy.types, menu), f"{where}: no menu {menu}"
                tab = step.get("open", {}).get("properties")
                assert tab is None or tab in PROPERTIES_TABS, f"{where}: no tab {tab}"
                assert os.path.isfile(pictures.path_for(lesson_id, number)), f"{where} has no picture"
                for combo in overlay.keycaps(step["shortcuts"]):
                    for label, events in combo:
                        typed = events is None
                        assert not typed or label.lstrip("-").replace(".", "", 1).isdigit(), f"{where}: unknown key {label!r}"
        assert bpy.ops.mesh_tutor.start_lesson(lesson_id=lesson_id, new_scene=False) == {"FINISHED"}
        assert state.lesson_id == lesson_id and len(state.steps) >= 5, lesson_id
    try:
        bpy.ops.mesh_tutor.start_lesson(lesson_id="../ai.py")
    except RuntimeError as exc:
        assert "No such lesson" in str(exc)
    else:
        raise AssertionError("expected a bad lesson id to fail")

    # --- navigation ---
    bpy.ops.mesh_tutor.start_lesson(lesson_id="04_coffee_mug.json", new_scene=False)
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
    assert check(object="Cylinder") and not check(object="Cylinder", count=2)
    bpy.ops.mesh.primitive_cylinder_add()  # becomes Cylinder.001
    assert check(object="Cylinder", count=2) and not check(no_object="Cylinder")
    assert checks.base_name("Cylinder.001") == "Cylinder" and checks.base_name("Cube") == "Cube"
    assert checks.pointed_object(context, "Cylinder") == context.active_object
    assert checks.pointed_object(context, "Nothing") is None
    assert check(mode="OBJECT") and not check(mode="EDIT")
    scene.view_settings.view_transform = "Standard"
    assert check(view_transform="Standard") and not check(view_transform="AgX")
    assert not check(references="yes") and not check(rig="metarig")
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
    assert steps[0]["open"] == {} and steps[0]["point_at"] == {} and messy["start"] == "cube"
    odd = lessons.validate_lesson({"start": "EMPTY", "phases": [{"steps": [{
        "title": "t", "open": {"menu": "VIEW3D_MT_mesh_add", "extra": 1},
        "point_at": {"object": "Cube"}, "check": {"count": 2},
    }]}]})
    step = odd["phases"][0]["steps"][0]
    assert odd["start"] == "empty" and step["open"] == {"menu": "VIEW3D_MT_mesh_add"}
    assert step["point_at"] == {"object": "Cube", "text": ""} and step["check"] == {}

    # --- keycaps ---
    caps = overlay.keycaps(["Shift+A", "Ctrl+Shift+Z", "0.12", "Numpad 1", "Middle Mouse drag", "3"])
    assert [label for label, _ in caps[0]] == ["Shift", "A"]
    assert caps[0][0][1] == {"LEFT_SHIFT", "RIGHT_SHIFT"} and caps[0][1][1] == {"A"}
    assert len(caps[1]) == 3 and caps[2][0][1] is None
    assert caps[3][0][1] == {"NUMPAD_1"} and caps[4][0][1] == {"MIDDLEMOUSE"} and caps[5][0][1] == {"THREE"}
    expect_error(lessons.validate_lesson, {"phases": [{"steps": []}]})
    expect_error(lessons.validate_lesson, "nope")
    expect_error(lessons.load, "missing.json")

    # --- practice scenes: a new scene per lesson, the learner's scene untouched ---
    if context.window is not None:
        before = set(bpy.data.scenes)
        bpy.ops.mesh_tutor.start_lesson(lesson_id="03_table.json")
        practice = context.window.scene
        assert practice not in before and practice.name.startswith("Practice: ")
        assert practice.mesh_tutor.lesson_id == "03_table.json" and not scene.mesh_tutor.steps
        cubes = checks.find_objects(context, "Cube")
        assert len(cubes) == 1 and context.view_layer.objects.active == cubes[0]
        bpy.ops.mesh_tutor.start_lesson(lesson_id="04_coffee_mug.json")  # starts empty
        assert not context.window.scene.objects
        # A lesson that carries on starts from the saved model, with the reference pictures.
        bpy.ops.mesh_tutor.start_lesson(lesson_id="12_character_colour.json")
        names = {checks.base_name(o.name) for o in context.window.scene.objects}
        assert {"Shoe", "Leg", "Shorts", "Torso", "Arm", "Hand", "Neck", "Face", "Hair"} <= names, names
        bpy.ops.mesh_tutor.start_lesson(lesson_id="10_character_face.json")
        assert check(references="yes") and check(object="Neck")
        for obj in context.window.scene.objects:
            obj.select_set(obj.type == "MESH")
        assert bpy.ops.mesh_tutor.use_palette() == {"FINISHED"} and check(materials=1)
        image = bpy.data.materials["Palette"].node_tree.nodes.active.image
        assert image.size[0] == 512, image.filepath
        context.window.scene = scene
    else:
        print("no window in this Blender, practice scenes not tested")

    mesh_tutor.unregister()
    assert not hasattr(bpy.types.Scene, "mesh_tutor")
    print("ALL TESTS PASSED")


try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
