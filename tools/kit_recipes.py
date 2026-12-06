"""Picture recipes for the character series (lessons 7 to 15), following the video
workflow: every body part is its own object, built in edit mode at the world origin.

Each recipe yields once per lesson step. A step sets the part's mesh to how it looks
once the learner has done that step, using the stages below and tools/character.py.
"""
import math

import bmesh
import bpy

import character as ch

DEFAULT = (62, 0, 42)


# --- building blocks ----------------------------------------------------------------------

def slab(xs, zs, y_at, x_at=None, z_at=None, left=True, skip=()):
    """The surface of a box cut into columns (xs, across) and rows (zs, up).

    y_at(i, k, side) gives the depth of each point (side 0 front, 1 back); x_at and z_at
    can bend the columns and rows. left=False leaves the left side open (a mirrored half).
    skip holds faces to leave out: ("front"|"back"|"top"|"bottom", i[, k]).
    """
    nx, nz = len(xs) - 1, len(zs) - 1
    verts, idx = [], {}
    for i in range(nx + 1):
        for k in range(nz + 1):
            for side in (0, 1):
                idx[i, k, side] = len(verts)
                x = x_at(i, k) if x_at else xs[i]
                z = z_at(i, k) if z_at else zs[k]
                verts.append((x, y_at(i, k, side), z))
    faces = []
    add = lambda key, *ks: None if key in skip else faces.append(tuple(idx[q] for q in ks))
    for i in range(nx):
        for k in range(nz):
            add(("front", i, k), (i, k, 0), (i + 1, k, 0), (i + 1, k + 1, 0), (i, k + 1, 0))
            add(("back", i, k), (i, k, 1), (i, k + 1, 1), (i + 1, k + 1, 1), (i + 1, k, 1))
        add(("top", i), (i, nz, 0), (i + 1, nz, 0), (i + 1, nz, 1), (i, nz, 1))
        add(("bottom", i), (i, 0, 0), (i, 0, 1), (i + 1, 0, 1), (i + 1, 0, 0))
    for k in range(nz):
        add(("right", k), (nx, k, 0), (nx, k, 1), (nx, k + 1, 1), (nx, k + 1, 0))
        if left:
            add(("left", k), (0, k, 0), (0, k + 1, 0), (0, k + 1, 1), (0, k, 1))
    return verts, faces


def box(x0, x1, y0, y1, z0, z1):
    return slab((x0, x1), (z0, z1), lambda i, k, s: (y0, y1)[s])


def along_y(verts_faces):
    """A slab built across X, turned so its columns run front to back (for the shoe)."""
    verts, faces = verts_faces
    return [(y, x, z) for x, y, z in verts], faces


def set_shape(h, obj, shape, select=None):
    """Replace the mesh of obj (in edit mode) with this shape."""
    verts, faces = shape
    bm = bmesh.from_edit_mesh(obj.data)
    bm.clear()
    bv = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for el in list(bm.verts) + list(bm.faces):
        el.select = bool(select and select(el))
    bm.select_flush_mode()
    bmesh.update_edit_mesh(obj.data)


def new_part(h, primitive, **kwargs):
    """Add a primitive at the world origin, as Shift+A does with the 3D cursor there."""
    if h.active() is not None and h.active().mode != "OBJECT":
        h.mode("OBJECT")
    h.scene.cursor.location = (0, 0, 0)
    obj = h.add(primitive, **kwargs)
    obj.data.polygons.foreach_set("use_smooth", [False] * len(obj.data.polygons))
    return obj


def mirror(obj, clip=True):
    mod = obj.modifiers.new("Mirror", "MIRROR")
    mod.use_clip = clip
    return mod


def look(h, center, size, preset=None, angle=DEFAULT, xray=False):
    """Frame the picture on this spot, showing about size metres across."""
    h.preset, h.angle, h.frame = preset, angle, False
    space = h.ctx()["area"].spaces.active
    space.shading.show_xray = xray
    space.region_3d.view_location = center
    space.region_3d.view_distance = size * 1.8


# --- stages of each part ------------------------------------------------------------------

def shoe_stage(stage):
    x0, x1 = ch.SHOE_X
    if stage == "cube":
        return box(-0.1, 0.1, -0.1, 0.1, -0.1, 0.1)
    if stage == "front":
        return box(x0, x1, -0.1, 0.1, 0.0, 0.185)
    if stage == "side":
        return box(x0, x1, -0.17, 0.09, 0.0, 0.185)
    if stage == "sole":  # columns across y, rows up z
        return along_y(slab((-0.17, 0.09), (0.0, 0.05, 0.185), lambda i, k, s: (x0, x1)[s]))
    return ch.shoe()


def leg_stage(stage):
    cx, cy = ch.LEG_CENTER
    if stage == "placed":
        return ch.tube([ch.ring(cx, cy, 0.14, 0.06, 0.06, 5), ch.ring(cx, cy, 0.62, 0.06, 0.06, 5)])
    if stage == "front":
        return ch.tube([ch.ring(cx, cy, 0.14, 0.045, 0.06, 5), ch.ring(cx, cy, 0.62, 0.068, 0.06, 5)])
    if stage == "side":
        return ch.tube([ch.ring(cx, cy, 0.14, 0.045, 0.045, 5), ch.ring(cx, cy, 0.62, 0.068, 0.068, 5)])
    return ch.leg()


ZS = [0.56, 0.82]  # the rows of the shorts at the current stage


def shorts_stage(stage):
    yf, yb = -0.115, 0.115
    depth = lambda i, k, s: (yf, yb)[s] * {0.56: 1.12, 0.66: 1.04, 0.82: 0.92}[ZS[k]]
    if stage == "box":
        return box(-0.2, 0.2, yf, yb, 0.56, 0.82)
    if stage == "cut":
        return slab((-0.2, 0.0, 0.2), (0.56, 0.82), lambda i, k, s: (yf, yb)[s])
    if stage == "half":
        return slab((0.0, 0.2), (0.56, 0.82), lambda i, k, s: (yf, yb)[s], left=False)
    zs = (0.56, 0.82) if stage == "shaped" else (0.56, 0.66, 0.82)
    ZS[:] = zs
    widths = {0.56: 0.235, 0.66: 0.215, 0.82: 0.175}
    if stage == "shaped":
        return slab((0.0, 0.2), zs, depth, x_at=lambda i, k: (0.0, widths[zs[k]])[i] if i else 0.0, left=False)
    xs = (0.0, 0.035, 0.2)
    x_at = lambda i, k: widths[zs[k]] if i == 2 else xs[i]
    if stage == "loops":
        return slab(xs, zs, depth, x_at=x_at, left=False)
    if stage == "gap":
        return slab(xs, zs, depth, x_at=x_at, left=False,
                    skip={("front", 0, 0), ("back", 0, 0), ("bottom", 0)})
    return ch.shorts()


def torso_stage(stage):
    rows = [(0.79, 0.165, 0.105, 0.1), (0.93, 0.175, 0.11, 0.1), (1.08, 0.19, 0.12, 0.105), (1.2, 0.15, 0.09, 0.09)]
    flat = lambda i, k, s: (-0.1, 0.1)[s]
    if stage == "waist":
        return box(-0.165, 0.165, -0.1, 0.1, 0.79, 0.93)
    if stage == "chest":
        return slab((-1, 1), (0.79, 0.93, 1.08), flat, x_at=lambda i, k: (-1, 1)[i] * rows[k][1])
    if stage == "shoulders":
        return slab((-1, 1), (0.79, 0.93, 1.08, 1.2), flat, x_at=lambda i, k: (-1, 1)[i] * rows[k][1])
    zs = tuple(r[0] for r in rows)
    depth = lambda i, k, s: (-rows[k][2], rows[k][3])[s]
    if stage == "side":
        return slab((-1, 1), zs, depth, x_at=lambda i, k: (-1, 1)[i] * rows[k][1])
    if stage == "half":
        return slab((0, 1), zs, depth, x_at=lambda i, k: (0.0, rows[k][1])[i], left=False)
    if stage == "collar_cut":
        return slab((0, 0.06, 1), zs, depth, x_at=lambda i, k: (0.0, 0.06, rows[k][1])[i], left=False,
                    skip={("top", 0), ("bottom", 0), ("bottom", 1)})
    return ch.torso()


def arm_box():
    verts, faces = ch.tube(ch.box_rings([(0.0, 0.06, 0.06), (1.0, 0.06, 0.06)]))
    return verts, faces + [(0, 3, 2, 1), (4, 5, 6, 7)]


def arm_loops():
    verts, faces = ch.tube(ch.box_rings([(0.0, 0.05, 0.05), (0.48, 0.05, 0.05), (1.0, 0.05, 0.05)]))
    return verts, faces + [(0, 3, 2, 1), (8, 9, 10, 11)]


def hand_box():
    a, b = ch.WRIST, (ch.WRIST[0] + 0.07, 0, ch.WRIST[2] - 0.14)
    rings = [[ch.along_arm(t, s * w, e * d, a, b) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
             for t, w, d in ((0.0, 0.04, 0.035), (0.55, 0.048, 0.04))]
    verts, faces = ch.tube(rings)
    return verts, faces + [(0, 3, 2, 1), (4, 5, 6, 7)]


def hand_extruded():
    a, b = ch.WRIST, (ch.WRIST[0] + 0.07, 0, ch.WRIST[2] - 0.14)
    rings = [[ch.along_arm(t, s * w, e * d, a, b) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
             for t, w, d in ((0.0, 0.04, 0.035), (0.55, 0.048, 0.04), (1.0, 0.045, 0.035))]
    verts, faces = ch.tube(rings)
    return verts, faces + [(0, 3, 2, 1), (8, 9, 10, 11)]


def face_stage(stage):
    return ch.head_shape(_face_stage(stage)) if stage in ("plane", "cut", "half", "outline") else _face_stage(stage)


def _face_stage(stage):
    if stage == "plane":
        return [(-0.13, -0.1, 1.21), (0.13, -0.1, 1.21), (0.13, -0.1, 1.49), (-0.13, -0.1, 1.49)], [(0, 1, 2, 3)]
    if stage == "cut":
        v = [(-0.13, -0.1, 1.21), (0, -0.1, 1.21), (0.13, -0.1, 1.21), (-0.13, -0.1, 1.49), (0, -0.1, 1.49), (0.13, -0.1, 1.49)]
        return v, [(0, 1, 4, 3), (1, 2, 5, 4)]
    if stage == "half":
        return [(0, -0.1, 1.21), (0.13, -0.1, 1.21), (0.13, -0.1, 1.49), (0, -0.1, 1.49)], [(0, 1, 2, 3)]
    if stage == "outline":  # the half plane, its corners moved to the face outline
        return [(0, -0.1, 1.215), (0.1, -0.1, 1.255), (0.125, -0.1, 1.46), (0, -0.1, 1.47)], [(0, 1, 2, 3)]
    if stage == "knife":
        return ch.face(flat=True)
    if stage == "depth":
        v, f = ch.face()
        return v, f[:-1]
    return ch.face()


def hair_cap_box():
    return ch.head_shape(box(-0.16, 0.16, -0.12, 0.17, 1.36, 1.62))


def hair_stage(stage):
    if stage == "open":
        return ch.head_shape(slab((-0.16, 0.16), (1.36, 1.62), lambda i, k, s: (-0.12, 0.17)[s], skip={("bottom", 0)}))
    if stage == "half":
        return ch.head_shape(slab((0.0, 0.16), (1.36, 1.62), lambda i, k, s: (-0.12, 0.17)[s], left=False,
                                  skip={("bottom", 0)}))
    if stage == "loops":
        # one cut front to back (x = 0.09) and one across (y = 0.03): the cap's 2 x 2 top
        verts, faces = ch.hair()
        return verts, faces[:10]
    verts, faces = ch.hair()
    keep = {"cap": 10, "bangs": 12, "lock": 13}.get(stage, len(faces))
    return verts, faces[:keep]


# --- helpers for the recipes ----------------------------------------------------------

def part(h, name, primitive, shape, **kwargs):
    """Shift+A a primitive, rename it, Tab into Edit Mode and give it its first shape."""
    obj = new_part(h, primitive, **kwargs)
    obj.name = obj.data.name = name
    h.mode("EDIT")
    set_shape(h, obj, shape)
    return obj


def edit(h, name, shape, kind=None):
    """Bring this part into Edit Mode and set its shape."""
    obj = bpy.data.objects[name]
    if h.active() is not obj or obj.mode != "EDIT":
        if h.active() is not None and h.active().mode != "OBJECT":
            h.mode("OBJECT")
        h.select(obj)
        h.mode("EDIT")
    if kind:
        h.select_mode(kind)
    set_shape(h, obj, shape)
    return obj


def object_mode(h):
    if h.active() is not None and h.active().mode != "OBJECT":
        h.mode("OBJECT")


BODY = (0.0, 0.0, 0.85)
WHOLE = 2.0


def whole(h, xray=False, preset=None, angle=DEFAULT):
    look(h, BODY, WHOLE, preset=preset, angle=angle, xray=xray)


# --- lesson 7: setup, shoe, leg -----------------------------------------------------------

def character_setup(h):
    from mesh_tutor import ops
    scene = h.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    h.preset, h.frame = None, True
    yield
    bpy.data.objects.remove(h.first("Cube"))
    whole(h)
    yield
    ops.add_references(scene)
    whole(h, preset="FRONT")
    yield
    whole(h, preset="RIGHT")
    yield
    SHOE_C = (0.13, -0.04, 0.08)
    part(h, "Shoe", "cube", shoe_stage("cube"))
    look(h, SHOE_C, 0.6)
    yield
    look(h, SHOE_C, 0.5, preset="FRONT", xray=True)
    yield
    edit(h, "Shoe", shoe_stage("front"), "VERTEX")
    yield
    edit(h, "Shoe", shoe_stage("side"), "VERTEX")
    look(h, SHOE_C, 0.5, preset="RIGHT", xray=True)
    yield
    edit(h, "Shoe", shoe_stage("sole"))
    yield
    edit(h, "Shoe", shoe_stage("final"))
    look(h, SHOE_C, 0.55)
    yield
    LEG_C = (0.1, 0.0, 0.4)
    part(h, "Leg", "cylinder", leg_stage("placed"), vertices=5, end_fill_type="NOTHING")
    look(h, LEG_C, 1.0)
    yield
    edit(h, "Leg", leg_stage("front"), "VERTEX")
    look(h, LEG_C, 0.9, preset="FRONT", xray=True)
    yield
    edit(h, "Leg", leg_stage("side"), "VERTEX")
    look(h, LEG_C, 0.9, preset="RIGHT", xray=True)
    yield
    edit(h, "Leg", leg_stage("final"))
    object_mode(h)
    look(h, LEG_C, 0.95)
    yield


# --- lesson 8: shorts, torso --------------------------------------------------------------

def character_body(h):
    SC = (0.0, 0.0, 0.68)
    part(h, "Shorts", "cube", shorts_stage("box"))
    look(h, SC, 0.8, preset="FRONT", xray=True)
    yield
    edit(h, "Shorts", shorts_stage("cut"))
    yield
    edit(h, "Shorts", shorts_stage("half"), "FACE")
    yield
    mirror(bpy.data.objects["Shorts"])
    look(h, SC, 0.8, xray=False)
    yield
    edit(h, "Shorts", shorts_stage("shaped"), "VERTEX")
    look(h, SC, 0.8, preset="FRONT", xray=True)
    yield
    edit(h, "Shorts", shorts_stage("loops"))
    yield
    edit(h, "Shorts", shorts_stage("gap"), "FACE")
    look(h, SC, 0.8, angle=(105, 0, 25))
    yield
    edit(h, "Shorts", shorts_stage("final"), "EDGE")
    yield
    TC = (0.0, 0.0, 1.0)
    part(h, "Torso", "cube", torso_stage("waist"))
    look(h, TC, 0.9, preset="FRONT", xray=True)
    yield
    edit(h, "Torso", torso_stage("chest"), "FACE")
    yield
    edit(h, "Torso", torso_stage("shoulders"), "FACE")
    yield
    edit(h, "Torso", torso_stage("side"), "VERTEX")
    look(h, TC, 0.9, preset="RIGHT", xray=True)
    yield
    edit(h, "Torso", torso_stage("half"))
    mirror(bpy.data.objects["Torso"])
    look(h, TC, 0.9, preset="FRONT", xray=True)
    yield
    edit(h, "Torso", torso_stage("collar_cut"), "FACE")
    look(h, TC, 0.9, angle=(50, 0, 30))
    yield
    edit(h, "Torso", torso_stage("final"))
    look(h, TC, 1.0)
    yield


# --- lesson 9: arm, hand, neck ------------------------------------------------------------

def arm_final():
    return ch.arm()


def character_arms(h):
    AC = (0.32, 0.0, 0.95)
    part(h, "Arm", "cube", arm_box())
    look(h, AC, 0.8, preset="FRONT", xray=True)
    yield
    h.select_mode("FACE")
    yield
    edit(h, "Arm", arm_final())
    yield
    HC = (0.47, 0.0, 0.73)
    part(h, "Hand", "cube", hand_box())
    look(h, HC, 0.4, preset="FRONT", xray=True)
    yield
    edit(h, "Hand", hand_extruded(), "FACE")
    yield
    edit(h, "Hand", ch.hand(), "VERTEX")
    look(h, HC, 0.4)
    yield
    part(h, "Neck", "cylinder", ch.neck(), vertices=3, end_fill_type="NOTHING")
    look(h, (0, 0, 1.25), 0.6, preset="FRONT", xray=True)
    yield
    object_mode(h)
    whole(h)
    yield


# --- lesson 10: face ------------------------------------------------------------------------

def character_face(h):
    FC = (0.0, -0.1, 1.35)
    part(h, "Face", "plane", face_stage("plane"))
    look(h, FC, 0.5, preset="FRONT", xray=True)
    yield
    edit(h, "Face", face_stage("cut"))
    yield
    edit(h, "Face", face_stage("half"))
    mirror(bpy.data.objects["Face"])
    yield
    edit(h, "Face", face_stage("outline"), "VERTEX")
    yield
    edit(h, "Face", face_stage("knife"))
    yield
    edit(h, "Face", face_stage("depth"), "VERTEX")
    look(h, FC, 0.5, preset="RIGHT", xray=True)
    yield
    edit(h, "Face", face_stage("final"), "EDGE")
    look(h, FC, 0.45, angle=(100, 0, 30))
    yield
    object_mode(h)
    look(h, (0, 0, 1.3), 0.6, angle=(80, 0, 30))
    yield


# --- lesson 11: hair --------------------------------------------------------------------------

def character_hair(h):
    HC = (0.0, 0.0, 1.45)
    part(h, "Hair", "cube", hair_cap_box())
    look(h, HC, 0.6, preset="FRONT", xray=True)
    yield
    edit(h, "Hair", hair_stage("open"), "FACE")
    look(h, HC, 0.6, angle=(120, 0, 30))
    yield
    edit(h, "Hair", hair_stage("half"))
    mirror(bpy.data.objects["Hair"])
    look(h, HC, 0.6, preset="FRONT", xray=True)
    yield
    edit(h, "Hair", hair_stage("loops"))
    look(h, HC, 0.6, angle=(70, 0, 30))
    yield
    edit(h, "Hair", hair_stage("bangs"), "EDGE")
    look(h, HC, 0.6, angle=(85, 0, 20))
    yield
    edit(h, "Hair", hair_stage("lock"))
    yield
    edit(h, "Hair", hair_stage("final"))
    look(h, HC, 0.6, angle=(80, 0, 150))
    yield
    object_mode(h)
    for name in ("Shoe", "Leg", "Arm", "Hand"):
        mirror(bpy.data.objects[name])
    whole(h)
    yield
    whole(h, angle=(80, 0, 25))
    yield


# --- lesson 12: colour --------------------------------------------------------------------------

SWATCH_NAMES = ["Skin", "Skin shade", "Hair", "Hair shade", "Hair shine", "Black", "White", "Lips",
                "Jacket", "Jacket shade", "Jacket dark", "Shirt", "Shorts", "Shorts shade", "Shoes", "Shoe shade",
                "Sole", "Socks"]


def swatch_uv(name):
    i = SWATCH_NAMES.index(name)
    return ((i % 8) * 64 + 32) / 512, 1 - ((i // 8) * 64 + 32) / 512


def face_uv(x, z):
    """Where a front-view point lands on the face drawing (see tools/make_palette.py)."""
    px, _, pz = ch.HEAD_PIVOT  # the drawing matches the face before it was scaled up
    x, z = px + (x - px) / ch.HEAD_SCALE, pz + (z - pz) / ch.HEAD_SCALE
    u = (x + 0.15) / 0.3 * 0.5
    v = (z - 1.19) / 0.3 * 0.5
    return u, v


def set_uvs(h, obj, uv_for):
    """uv_for(face, loop) gives the loop's UV, or None to leave it."""
    object_mode(h)
    h.select(obj)
    h.mode("EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            uv = uv_for(f, loop)
            if uv is not None:
                loop[layer].uv = uv
    bmesh.update_edit_mesh(obj.data)


PARTS = ("Shoe", "Leg", "Shorts", "Torso", "Arm", "Hand", "Neck", "Face", "Hair")


def flat(name):
    return lambda f, loop: swatch_uv(name)


def character_colour(h):
    from mesh_tutor import ops
    object_mode(h)
    mat = ops.palette_material()
    for name in PARTS:
        obj = bpy.data.objects[name]
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        set_uvs(h, obj, lambda f, loop: ((loop.vert.co.x + 0.5) % 1, loop.vert.co.z % 1))
    object_mode(h)
    shading = h.ctx()["area"].spaces.active.shading
    shading.type, shading.light, shading.color_type = "SOLID", "FLAT", "TEXTURE"
    whole(h)
    yield
    whole(h)
    yield
    set_uvs(h, bpy.data.objects["Face"], lambda f, loop: face_uv(loop.vert.co.x, loop.vert.co.z))
    look(h, (0, 0, 1.35), 0.5, preset="FRONT")
    yield
    for name in ("Leg", "Hand", "Neck"):
        set_uvs(h, bpy.data.objects[name], flat("Skin"))
    whole(h)
    yield
    set_uvs(h, bpy.data.objects["Shorts"],
            lambda f, loop: swatch_uv("Shorts shade" if f.normal.y > 0.5 or f.normal.z < -0.5 else "Shorts"))
    look(h, (0, 0, 0.7), 0.9)
    yield
    set_uvs(h, bpy.data.objects["Torso"], lambda f, loop: swatch_uv("Jacket shade" if f.normal.x > 0.7 else "Jacket"))
    set_uvs(h, bpy.data.objects["Arm"], lambda f, loop: swatch_uv("Jacket shade" if f.normal.z < -0.3 else "Jacket"))
    look(h, (0, 0, 1.0), 1.0)
    yield
    set_uvs(h, bpy.data.objects["Shoe"],
            lambda f, loop: swatch_uv("Sole" if max(l.vert.co.z for l in f.loops) < 0.06 else "Shoes"))
    look(h, (0, -0.04, 0.1), 0.6)
    yield
    set_uvs(h, bpy.data.objects["Hair"],
            lambda f, loop: swatch_uv("Hair shade" if f.normal.y > 0.4 or f.normal.z < -0.3 else "Hair"))
    look(h, (0, 0, 1.4), 0.7, angle=(75, 0, 140))
    yield
    object_mode(h)
    whole(h, angle=(80, 0, 25))
    yield


# --- lesson 13: rig -------------------------------------------------------------------------------

def character_rig(h):
    import addon_utils
    addon_utils.enable("rigify", default_set=True)
    object_mode(h)
    whole(h)
    yield
    h.scene.cursor.location = (0, 0, 0)
    h.op(bpy.ops.object.armature_basic_human_metarig_add)
    meta = h.active()
    meta.name = "metarig"
    whole(h, preset="FRONT")
    yield
    meta.show_in_front = True
    yield
    top = max(b.tail_local.z for b in meta.data.bones)
    meta.scale = [ch.TOP / top] * 3
    h.op(bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    yield
    h.mode("EDIT")
    bones = meta.data.edit_bones
    knee = (ch.LEG_CENTER[0], ch.LEG_CENTER[1] - 0.02, 0.34)
    elbow = ch.along_arm(0.48, 0, 0.015)
    tip = ch.along_arm(1.0, 0, 0, ch.WRIST, (ch.WRIST[0] + 0.07, 0, ch.WRIST[2] - 0.14))
    for side, s in (("L", 1), ("R", -1)):
        m = lambda p: (p[0] * s, p[1], p[2])
        sx, sy, sz = ch.SHOULDER
        bones[f"upper_arm.{side}"].head = m((sx - 0.02, 0.0, sz))
        bones[f"upper_arm.{side}"].tail = m(elbow)
        bones[f"forearm.{side}"].tail = m(ch.WRIST)
        bones[f"hand.{side}"].tail = m(tip)
        bones[f"thigh.{side}"].head = m((ch.LEG_CENTER[0], 0.0, 0.7))
        bones[f"thigh.{side}"].tail = m(knee)
        bones[f"shin.{side}"].tail = m((ch.LEG_CENTER[0], 0.0, 0.09))
        bones[f"foot.{side}"].tail = m((ch.LEG_CENTER[0], -0.15, 0.03))
    yield
    h.mode("OBJECT")
    h.op(bpy.ops.pose.rigify_generate)
    rig = next(o for o in h.scene.objects if o.type == "ARMATURE" and o is not meta)
    rig.show_in_front = True
    meta.hide_set(True)
    yield
    object_mode(h)
    for o in h.scene.objects:
        o.select_set(o.name in PARTS)
    rig.select_set(True)
    h.view_layer.objects.active = rig
    h.op(bpy.ops.object.parent_set, type="ARMATURE_AUTO")
    yield
    h.select(rig)
    h.mode("POSE")
    pb = rig.pose.bones
    pb["hand_ik.L"].location = (0.0, -0.15, 0.25)
    pb["foot_ik.R"].location = (0.0, -0.1, 0.12)
    whole(h, angle=(80, 0, 25))
    yield


RECIPES = {
    "07_character_setup.json": character_setup,
    "08_character_body.json": character_body,
    "09_character_arms.json": character_arms,
    "10_character_face.json": character_face,
    "11_character_hair.json": character_hair,
    "12_character_colour.json": character_colour,
    "13_character_rig.json": character_rig,
}
