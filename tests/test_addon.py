"""Run with:  blender -b --factory-startup --python tests/test_addon.py

Exercises everything except the live API call, which is replaced by a fake.
"""

import json
import os
import sys
import time
import traceback

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
TMP = os.path.join(ROOT, "tests", "_tmp")
os.makedirs(TMP, exist_ok=True)


def make_image(name, width, height, file_format, ext):
    image = bpy.data.images.new(name, width, height)
    path = os.path.join(TMP, name + ext)
    image.filepath_raw = path
    image.file_format = file_format
    image.save()
    bpy.data.images.remove(image)
    return path


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body


def main():
    import mesh_tutor
    from mesh_tutor import ai, ops, props

    mesh_tutor.register()
    scene = bpy.context.scene
    state = scene.mesh_tutor

    # --- every library lesson loads ---
    names = [item[0] for item in props.LIBRARY_ITEMS]
    assert len(names) >= 4 and "NONE" not in names, names
    for name in names:
        state.library = name
        assert bpy.ops.mesh_tutor.load_library() == {"FINISHED"}, name
        assert len(state.steps) >= 5, (name, len(state.steps))

    # --- navigation, on the coffee mug lesson ---
    state.library = "coffee_mug.json"
    assert bpy.ops.mesh_tutor.load_library() == {"FINISHED"}
    assert len(state.phases) == 3 and len(state.steps) == 9, (len(state.phases), len(state.steps))
    assert state.steps[2].phase_index == 1 and state.steps[2].mode == "EDIT"
    bpy.ops.mesh_tutor.step(direction=1)
    assert state.current == 1 and state.steps[0].done
    bpy.ops.mesh_tutor.step(direction=-1)
    bpy.ops.mesh_tutor.step(direction=-1)
    assert state.current == 0
    bpy.ops.mesh_tutor.jump(index=8)
    bpy.ops.mesh_tutor.step(direction=1)
    assert state.current == 8 and state.steps[8].done
    assert bpy.ops.mesh_tutor.jump(index=99) == {"CANCELLED"}

    # --- mode switching ---
    bpy.ops.mesh.primitive_cube_add()
    state.current = 2  # an EDIT step
    assert bpy.ops.mesh_tutor.set_mode() == {"FINISHED"}
    assert bpy.context.mode == "EDIT_MESH", bpy.context.mode
    bpy.ops.object.mode_set(mode="OBJECT")

    # --- image encoding: small PNG goes as-is, big TGA is converted and shrunk ---
    small = make_image("small", 64, 48, "PNG", ".png")
    data, media = ops.encode_image(small)
    assert media == "image/png" and len(data) > 50
    big = make_image("big", 4000, 2000, "TARGA", ".tga")
    count_before = len(bpy.data.images)
    data, media = ops.encode_image(big)
    assert media == "image/jpeg"
    import base64

    jpeg_path = os.path.join(TMP, "roundtrip.jpg")
    with open(jpeg_path, "wb") as f:
        f.write(base64.b64decode(data))
    check = bpy.data.images.load(jpeg_path)
    assert tuple(check.size) == (1568, 784), tuple(check.size)
    bpy.data.images.remove(check)
    assert len(bpy.data.images) == count_before, "encode_image leaked an image datablock"

    # --- reference image ---
    state.image_path = small
    assert bpy.ops.mesh_tutor.add_reference() == {"FINISHED"}
    assert bpy.ops.mesh_tutor.add_reference() == {"FINISHED"}  # replaces, not duplicates
    refs = [o for o in scene.objects if o.name.startswith(ops.REFERENCE_NAME)]
    assert len(refs) == 1 and refs[0].empty_display_type == "IMAGE" and refs[0].data

    # --- payload and response parsing ---
    payload = ai.build_payload("AAAA", "image/png", "BEGINNER", "low poly", "5.3.0")
    assert payload["model"] == "claude-opus-5-5"
    assert payload["messages"][0]["content"][0]["source"]["data"] == "AAAA"
    assert "low poly" in payload["messages"][0]["content"][1]["text"]
    assert "5.3.0" in payload["system"] and "{" not in payload["system"]
    json.dumps(payload)

    with open(os.path.join(ROOT, "mesh_tutor", "lessons", "coffee_mug.json")) as f:
        sample = json.load(f)
    ok_body = {"stop_reason": "end_turn", "content": [
        {"type": "thinking", "thinking": ""},
        {"type": "text", "text": json.dumps(sample)},
    ]}
    assert ai.parse_response(ok_body)["title"] == sample["title"]
    for bad in (
        {"stop_reason": "refusal", "content": []},
        {"stop_reason": "max_tokens", "content": [{"type": "text", "text": "{"}]},
        {"stop_reason": "end_turn", "content": [{"type": "text", "text": "not json"}]},
        {"stop_reason": "end_turn", "content": [{"type": "text", "text": '{"phases": []}'}]},
    ):
        try:
            ai.parse_response(bad)
        except ai.LessonError:
            pass
        else:
            raise AssertionError(f"expected LessonError for {bad}")

    # --- free chatbot path: prompt and pasted answers ---
    prompt = ai.build_chat_prompt("INTERMEDIATE", "only the chair", "5.3.0")
    assert "only the chair" in prompt and '"phases"' in prompt and "{level}" not in prompt
    assert "Numpad 3" in prompt  # the 2D-to-3D guidance is included
    pasted = ai.parse_pasted_lesson(
        "Sure! Here is your lesson:\n```json\n" + json.dumps(sample) + "\n```\nHave fun!"
    )
    assert pasted["title"] == sample["title"] and len(pasted["phases"]) == 3
    messy = ai.parse_pasted_lesson(json.dumps({
        "title": "Chair", "estimated_minutes": "about 30",
        "phases": [
            {"title": "Empty", "steps": []},
            {"steps": [
                {"title": "Add cube", "instruction": "Shift+A", "shortcuts": "Shift+A", "mode": "edit"},
                {"title": "Weird", "mode": "TEXTURE_PAINT"},
                "not a step",
            ]},
        ],
    }))
    assert messy["estimated_minutes"] == 0 and len(messy["phases"]) == 1
    steps = messy["phases"][0]["steps"]
    assert steps[0]["shortcuts"] == ["Shift+A"] and steps[0]["mode"] == "EDIT"
    assert steps[1]["mode"] == "OBJECT" and len(steps) == 2
    assert messy["phases"][0]["title"] == "Phase 1"
    for bad in ("", "I can't see a picture.", "{not json}", '{"phases": [{"steps": []}]}'):
        try:
            ai.parse_pasted_lesson(bad)
        except ai.LessonError:
            pass
        else:
            raise AssertionError(f"expected LessonError for {bad!r}")
    props.load_lesson(state, messy)
    assert len(state.steps) == 2

    # --- HTTP handling, with requests.post replaced ---
    import requests

    real_post = requests.post
    calls = []

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append((headers, json))
        if "fallbacks" in json:
            return FakeResponse(400, {"error": {"message": "fallbacks: not supported"}})
        return FakeResponse(200, ok_body)

    requests.post = fake_post
    try:
        lesson = ai.request_lesson("sk-test", dict(payload))
        assert lesson["title"] == sample["title"] and len(calls) == 2
        assert calls[0][0]["anthropic-beta"] == ai.FALLBACK_BETA
        assert "anthropic-beta" not in calls[1][0] and "fallbacks" not in calls[1][1]
        assert calls[0][0]["x-api-key"] == "sk-test"

        requests.post = lambda *a, **k: FakeResponse(401, {"error": {"message": "bad key"}})
        try:
            ai.request_lesson("sk-test", dict(payload))
        except ai.LessonError as exc:
            assert "API key" in str(exc)
        else:
            raise AssertionError("expected LessonError on 401")

        # --- the generate operator end to end, through its worker thread ---
        requests.post = lambda *a, **k: FakeResponse(200, ok_body)
        os.environ["ANTHROPIC_API_KEY"] = "sk-test"
        bpy.ops.mesh_tutor.clear()
        assert len(state.steps) == 0
        # Background mode has no window for a modal timer, so drive the pieces directly.
        b64, media = ops.encode_image(small)
        ops._job.update(result=None, error=None, started=time.monotonic())
        ops._worker("sk-test", ai.build_payload(b64, media, state.level, state.notes, bpy.app.version_string))
        assert ops._job["error"] is None, ops._job["error"]
        props.load_lesson(state, ops._job["result"])
        assert len(state.steps) == 9

        # Missing picture is reported, not raised.
        state.image_path = "/nonexistent/picture.png"
        try:
            result = bpy.ops.mesh_tutor.generate()
        except RuntimeError as exc:  # operators that report ERROR raise in scripts
            assert "Choose a picture" in str(exc), exc
        else:
            assert result == {"CANCELLED"}
        assert "Choose a picture" in ops.last_error
    finally:
        requests.post = real_post

    mesh_tutor.unregister()
    assert not hasattr(bpy.types.Scene, "mesh_tutor")
    print("ALL TESTS PASSED")


try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
