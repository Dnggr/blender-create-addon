"""Shared bits for writing the lesson files."""
import json

TRANSFORM_OBJ = {"menu": "VIEW3D_MT_transform_object"}
TRANSFORM = {"menu": "VIEW3D_MT_transform"}
APPLY = {"menu": "VIEW3D_MT_object_apply"}
EDGES = {"menu": "VIEW3D_MT_edit_mesh_edges"}
FACES = {"menu": "VIEW3D_MT_edit_mesh_faces"}
DELETE = {"menu": "VIEW3D_MT_edit_mesh_delete"}
ADD = {"menu": "VIEW3D_MT_mesh_add"}
VIEWPOINT = {"menu": "VIEW3D_MT_view_viewpoint"}
MODS = {"properties": "MODIFIER"}
MATS = {"properties": "MATERIAL"}

EDIT = {"mode": "EDIT"}
EDIT_VERT = {"mode": "EDIT", "select_mode": "VERTEX"}
EDIT_FACE = {"mode": "EDIT", "select_mode": "FACE"}
OBJECT = {"mode": "OBJECT"}

W_SCALE_OBJ = "Object > Transform > Scale (3D Viewport header)"
W_APPLY = "Object > Apply > Scale (3D Viewport header)"
W_LOOP = "Edge > Loop Cut and Slide, or the Loop Cut tool in the left toolbar"
W_EXTRUDE = "Face > Extrude Faces (3D Viewport header, in Edit Mode)"
W_EXTRUDE_NORMALS = "Face > Extrude Faces Along Normals (3D Viewport header, in Edit Mode)"
W_INSET = "Face > Inset Faces (3D Viewport header, in Edit Mode)"
W_DELETE = "Mesh > Delete > Vertices (3D Viewport header, in Edit Mode)"
W_MIRROR = "Properties editor (right) > Modifiers tab (blue wrench) > Add Modifier > Generate > Mirror"
W_SCALE = "Mesh > Transform > Scale (3D Viewport header, in Edit Mode)"
W_MOVE = "Mesh > Transform > Move (3D Viewport header, in Edit Mode)"
W_MATERIAL = "Properties editor (right) > Material tab (red sphere icon, near the bottom)"
W_MODE = "The mode menu at the left of the 3D Viewport header"


def step(title, instruction, why, tool, shortcuts, mode, where, tip="", open=None, label=None, at=None, check=None, obj="Cube"):
    s = {"title": title, "instruction": instruction, "why": why, "tool": tool,
         "shortcuts": shortcuts, "mode": mode, "tip": tip, "where": where}
    if open:
        s["open"] = open
    if label:
        s["point_at"] = {"object": obj, "text": label}
        if at:
            s["point_at"]["at"] = list(at)
    if check:
        s["check"] = check
    return s


def apply_scale():
    return step("Apply the scale", "Press Ctrl+A and choose Scale.",
                "Extrude, inset and the Mirror modifier all work in real sizes. Stretched scale distorts them.",
                "Apply Scale", ["Ctrl+A"], "OBJECT", W_APPLY, open=APPLY, label="Ctrl+A > Scale")


def cut_middle():
    return step("Cut down the middle",
                "Press Tab for Edit Mode. Press Ctrl+R and hover over the top front edge until a yellow line runs down "
                "the middle. Click, then right-click to keep it exactly centred.",
                "A cut exactly down the middle is the line the two halves will mirror across.",
                "Loop Cut", ["Tab", "Ctrl+R", "Right Click"], "EDIT", W_LOOP, open=EDGES,
                label="Ctrl+R, hover my top edge", check=EDIT)


def delete_half(what="the mesh"):
    return step("Delete the left half",
                f"Press Numpad 1 for the front view and Alt+Z to see through {what}. Press 1 for vertex select, drag a box "
                "around every vertex left of the middle line, then press X and choose Vertices.",
                "You only model one side of something symmetrical. The other side will be generated for you.",
                "Delete Vertices", ["Numpad 1", "Alt+Z", "1", "Left Click drag", "X"], "EDIT", W_DELETE,
                tip="X-ray (Alt+Z) lets the box catch the vertices at the back too.",
                open=DELETE, check=EDIT_VERT)


def add_mirror():
    return step("Add a Mirror modifier",
                "In the Properties editor open the Modifiers tab (blue wrench), click Add Modifier and choose Generate > "
                "Mirror. Keep Axis on X and turn on Clipping. Press Alt+Z to turn X-ray off.",
                "The Mirror modifier shows the missing half as a live copy of the one you edit. Clipping keeps the middle "
                "vertices on the mirror line, so the halves never come apart.",
                "Mirror modifier", ["Alt+Z"], "EDIT", W_MIRROR, open=MODS,
                tip="Forget Clipping and the halves can drift apart when you move things near the middle.",
                check={"modifier": "MIRROR"})


def first_colour(name, colour, why, check_n=1):
    return step(f"{name} colour",
                f"Open the Material tab (red sphere) in the Properties editor and click New. Click the Base Color swatch and "
                f"pick {colour}. Press Z and choose Material Preview to see colours in the viewport.",
                why, "Material", ["Z"], "EDIT", W_MATERIAL, open=MATS,
                tip="Name the material by double-clicking its name (for example Skin). It makes the list easy to read later.",
                check={"materials": check_n})


def assign_colour(what, colour, n):
    return (f"With {what} selected, click + to the right of the material list to add a slot, click New, set Base Color "
            f"to {colour}, and click Assign.", {"materials": n})


def save(name, lesson):
    json.dump(lesson, open(name, "w"), indent=2)
    print(name, sum(len(p["steps"]) for p in lesson["phases"]), "steps")
