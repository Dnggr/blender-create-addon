"""Makes the step pictures by doing every lesson step in Blender and screenshotting the
viewport after each one. It also tests the lessons: after each step that has a check,
the scene must pass it, or the run fails.

Run with a display (not -b):
    blender --factory-startup --python tools/make_pictures.py
    blender --factory-startup --python tools/make_pictures.py -- 04_coffee_mug.json

Each lesson's steps are scripted in RECIPES below. A recipe is a generator that
does one step, then yields, so the number of yields must equal the number of steps.
"""

import json
import math
import os
import shutil
import sys
import traceback

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from mesh_tutor import checks, lessons, pictures  # noqa: E402
from mesh_tutor.ops import make_practice_scene  # noqa: E402

SIZE = 384
ZOOM_OUT = 1.35  # room around the model, so it fits the square crop
DEFAULT_ANGLE = (62, 0, 42)


class Helper:
    """Runs operators the way the learner would, in the 3D Viewport."""

    def __init__(self):
        self.angle = DEFAULT_ANGLE
        self.preset = None  # FRONT, RIGHT or TOP for a straight-on view
        self.zoom = 1.0
        self.pan = None
        self.frame = True  # fit everything in view after the step

    # --- context -----------------------------------------------------------------

    def ctx(self):
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
        region = next(r for r in area.regions if r.type == "WINDOW")
        return {"window": window, "screen": window.screen, "area": area, "region": region}

    def op(self, func, **kwargs):
        with bpy.context.temp_override(**self.ctx()):
            result = func(**kwargs)
        if "FINISHED" not in result:
            raise RuntimeError(f"{func.idname()} returned {result}")

    @property
    def scene(self):
        return self.ctx()["window"].scene

    @property
    def view_layer(self):
        return self.ctx()["window"].view_layer

    def active(self):
        return self.view_layer.objects.active

    def select(self, obj):
        for o in self.scene.objects:
            o.select_set(False)
        obj.select_set(True)
        self.view_layer.objects.active = obj
        return obj

    def first(self, name):
        found = sorted(checks.find_objects(self._context(), name), key=lambda o: o.name)
        return found[0]

    def _context(self):
        class C:  # just enough of a context for checks.find_objects
            scene = self.scene
        return C

    # --- object mode -------------------------------------------------------------

    def mode(self, mode):
        self.op(bpy.ops.object.mode_set, mode=mode)

    def add(self, primitive, **kwargs):
        self.op(getattr(bpy.ops.mesh, f"primitive_{primitive}_add"), **kwargs)
        return self.active()

    def move(self, value):
        self.op(bpy.ops.transform.translate, value=value)

    def scale(self, value):
        if isinstance(value, (int, float)):
            value = (value, value, value)
        self.op(bpy.ops.transform.resize, value=value)

    def rotate(self, degrees, axis):
        self.op(bpy.ops.transform.rotate, value=math.radians(degrees), orient_axis=axis)

    def select_all_objects(self):
        self.op(bpy.ops.object.select_all, action="SELECT")

    # --- edit mode ---------------------------------------------------------------

    def select_mode(self, kind):
        self.scene.tool_settings.mesh_select_mode = (kind == "VERTEX", kind == "EDGE", kind == "FACE")

    def _bm(self):
        obj = self.active()
        bm = bmesh.from_edit_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        return obj, bm

    def _select(self, kind, pred, limit=None):
        obj, bm = self._bm()
        for seq in (bm.verts, bm.edges, bm.faces):
            for el in seq:
                el.select = False
        seq = {"VERTEX": bm.verts, "EDGE": bm.edges, "FACE": bm.faces}[kind]
        chosen = [el for el in seq if pred(el)]
        if limit is not None:
            chosen = chosen[:limit]
        if not chosen:
            raise RuntimeError(f"nothing matched when selecting {kind}")
        for el in chosen:
            el.select_set(True)
        self.select_mode(kind)
        bm.select_flush_mode()
        bmesh.update_edit_mesh(obj.data)
        return chosen

    def select_verts(self, pred, limit=None):
        return self._select("VERTEX", pred, limit)

    def select_edges(self, pred, limit=None):
        return self._select("EDGE", pred, limit)

    def select_faces(self, pred, limit=None):
        return self._select("FACE", pred, limit)

    def top_face(self):
        _, bm = self._bm()
        top = max(bm.faces, key=lambda f: f.calc_center_median().z if f.normal.z > 0.9 else -1e9)
        return self.select_faces(lambda f: f is top)

    def edge_index(self, pred):
        _, bm = self._bm()
        bm.edges.index_update()
        return next(e.index for e in bm.edges if pred(e))

    def extrude(self, value):
        self.op(bpy.ops.mesh.extrude_region_move, TRANSFORM_OT_translate={"value": value})

    def loop_cut(self, edge_index, cuts=1):
        self.op(
            bpy.ops.mesh.loopcut_slide,
            MESH_OT_loopcut={"number_cuts": cuts, "edge_index": edge_index, "object_index": 0},
            TRANSFORM_OT_edge_slide={"value": 0},
        )

    # --- view --------------------------------------------------------------------

    def apply_view(self):
        ctx = self.ctx()
        rv3d = ctx["area"].spaces.active.region_3d
        if self.preset:
            self.op(bpy.ops.view3d.view_axis, type=self.preset)
        else:
            rv3d.view_perspective = "PERSP"
            rv3d.view_rotation = Euler([math.radians(a) for a in self.angle]).to_quaternion()
        if not self.frame:
            return
        if any(o.type == "MESH" for o in self.scene.objects):
            self.op(bpy.ops.view3d.view_all, center=False)
        else:
            rv3d.view_location = (0, 0, 0)
            rv3d.view_distance = 8
        rv3d.view_distance *= ZOOM_OUT * self.zoom
        if self.pan:
            rv3d.view_location = rv3d.view_location + Vector(self.pan)


# --- the lessons, step by step ---------------------------------------------------------


def getting_around(h):
    cube = h.first("Cube")
    h.angle = (75, 0, -30)  # 1 orbit: seen from another side
    yield
    h.zoom = 0.8  # 2 zoom in
    yield
    h.pan = (0.9, 0, 0)  # 3 pan
    yield
    h.preset, h.zoom, h.pan = "FRONT", 1.0, None  # 4 preset views
    yield
    h.preset, h.angle = None, DEFAULT_ANGLE  # 5 focus on the cube
    h.select(cube)
    yield
    h.select(cube)  # 6 select, framed wide so the next moves stay in view
    h.zoom = 2.2
    yield
    h.frame = False  # 7 move along X; the camera holds still so the change shows
    h.move((2, 0, 0))
    yield
    h.rotate(45, "Z")  # 8 rotate
    yield
    h.scale(0.5)  # 9 scale
    yield
    cube.location, cube.rotation_euler, cube.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)  # 10 undo
    yield
    h.frame, h.zoom = True, 1.0  # 11 add a sphere and move it beside the cube
    h.add("uv_sphere")
    h.move((3, 0, 0))
    yield
    h.op(bpy.ops.object.delete)  # 12 delete it
    yield
    h.select(cube)  # 13 duplicate
    h.op(bpy.ops.object.duplicate_move, TRANSFORM_OT_translate={"value": (2.5, 0, 0)})
    yield


def edit_mode_basics(h):
    h.select(h.first("Cube"))  # 1 enter Edit Mode
    h.mode("EDIT")
    yield
    h.select_verts(lambda v: v.co.x > 0.9 and v.co.y < -0.9 and v.co.z > 0.9)  # 2 move a vertex
    h.move((0, 0, 0.6))
    yield
    h.select_edges(lambda e: all(v.co.y < -0.9 and v.co.z < -0.9 for v in e.verts))  # 3 edge
    h.move((0, 0, -0.4))
    yield
    h.top_face()  # 4 select a face
    yield
    h.extrude((0, 0, 1))  # 5 extrude
    yield
    h.op(bpy.ops.mesh.inset, thickness=0.25)  # 6 inset
    yield
    index = h.edge_index(  # 7 loop cut on a lower side edge
        lambda e: all(abs(v.co.x) > 0.9 and abs(v.co.y) > 0.9 for v in e.verts)
        and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-4
        and abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-4
        and max(v.co.z for v in e.verts) < 1.01
    )
    h.loop_cut(index)
    yield
    # 8 bevel the front edge at the top of the extrusion
    h.select_edges(lambda e: all(v.co.y < -0.99 and v.co.z > 1.5 for v in e.verts))
    h.op(bpy.ops.mesh.bevel, offset=0.15, segments=3, affect="EDGES")
    yield
    h.mode("OBJECT")  # 9 back to Object Mode
    yield


def table(h):
    top = h.select(h.first("Cube"))  # 1
    yield
    h.scale((1, 1, 0.08))  # 2 flatten
    h.scale((1, 0.6, 1))
    yield
    h.op(bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)  # 3
    yield
    leg = h.add("cube")  # 4 one leg
    h.scale(0.08)
    h.scale((1, 1, 9))
    yield
    h.move((0.85, 0, 0))  # 5 to a corner
    h.move((0, 0.45, 0))
    h.move((0, 0, -0.8))
    yield
    mirror = leg.modifiers.new("Mirror", "MIRROR")  # 6 four legs
    mirror.use_axis = (True, True, False)
    mirror.mirror_object = top
    yield
    h.select(top)  # 7 bevel the top
    h.mode("EDIT")
    h.op(bpy.ops.mesh.select_all, action="SELECT")
    h.op(bpy.ops.mesh.bevel, offset=0.03, segments=3, affect="EDGES")
    yield
    h.mode("OBJECT")  # 8 smooth shading
    h.select_all_objects()
    h.op(bpy.ops.object.shade_auto_smooth)
    yield
    h.angle = (75, 0, -35)  # 9 check every side
    yield


def coffee_mug(h):
    h.add("cylinder", vertices=16)  # 1
    yield
    h.scale((1, 1, 1.2))  # 2 taller
    yield
    h.mode("EDIT")  # 3 select the top face
    h.top_face()
    yield
    h.op(bpy.ops.mesh.inset, thickness=0.1)  # 4 inset the rim
    yield
    h.extrude((0, 0, -2.0))  # 5 push the inside down
    yield
    index = h.edge_index(  # 6 two loop cuts around the outside wall
        lambda e: all(abs(v.co.xy.length - 1) < 1e-3 for v in e.verts)
        and (e.verts[0].co.xy - e.verts[1].co.xy).length < 1e-4
    )
    h.loop_cut(index, cuts=2)
    yield

    def outer_side(f, row):  # 7 extrude a top and a bottom face on the +X side
        c = f.calc_center_median()
        return abs(f.normal.z) < 0.1 and c.xy.length > 0.9 and c.x > 0.9 and c.y > 0 and (
            c.z > 0.5 if row == "top" else c.z < -0.5
        )

    h.select_faces(lambda f: outer_side(f, "top") or outer_side(f, "bottom"))
    h.extrude((0.6, 0, 0))
    yield
    h.op(bpy.ops.mesh.delete, type="FACE")  # 8 delete the ends and bridge
    h.op(bpy.ops.mesh.select_all, action="DESELECT")
    h.select_mode("EDGE")
    h.op(
        bpy.ops.mesh.select_non_manifold,
        extend=False, use_wire=False, use_boundary=True,
        use_multi_face=False, use_non_contiguous=False, use_verts=False,
    )
    h.op(bpy.ops.mesh.bridge_edge_loops)
    yield
    h.mode("OBJECT")  # 9 smooth it
    h.op(bpy.ops.object.subdivision_set, level=2, relative=False)
    h.op(bpy.ops.object.shade_smooth)
    yield


def low_poly_tree(h):
    h.add("cylinder", vertices=8)  # 1
    yield
    h.scale(0.25)  # 2 trunk
    h.scale((1, 1, 4))
    h.move((0, 0, 1))
    yield
    h.mode("EDIT")  # 3 taper the top
    h.top_face()
    h.scale(0.6)
    yield
    h.extrude((0, 0, 0.5))  # 4 extend upward
    h.scale(0.7)
    yield
    h.mode("OBJECT")  # 5 the canopy
    canopy = h.add("ico_sphere", subdivisions=2)
    h.move((0, 0, 2.8))
    h.scale(1.3)
    yield
    h.mode("EDIT")  # 6 lumpy, with proportional editing
    _, bm = h._bm()
    for index in (3, 17, 30):
        h.select_verts(lambda v, i=index: v.index == i)
        normal = bm.verts[index].normal.copy()
        h.op(
            bpy.ops.transform.translate,
            value=tuple(normal * 0.4),
            use_proportional_edit=True,
            proportional_size=0.9,
            proportional_edit_falloff="SMOOTH",
        )
    yield
    h.mode("OBJECT")  # 7 a second clump
    h.select(canopy)
    h.op(bpy.ops.object.duplicate_move, TRANSFORM_OT_translate={"value": (0.9, 0.3, 0.8)})
    h.scale(0.7)
    yield
    h.select_all_objects()  # 8 flat shading
    h.op(bpy.ops.object.shade_flat)
    yield
    h.preset = "FRONT"  # 9 check the outline
    yield


def sword(h):
    h.zoom = 0.7  # the sword is tall and thin, so get closer
    h.select(h.first("Cube"))  # 1 clear the scene
    h.op(bpy.ops.object.delete)
    yield
    h.preset = "FRONT"  # 2 front view
    yield
    h.add("plane")  # 3 a plane standing up
    h.rotate(90, "X")
    yield
    h.scale((0.12, 1, 1))  # 4 the blade's shape
    h.scale((1, 1, 1.5))
    yield
    h.op(bpy.ops.object.transform_apply, location=False, rotation=True, scale=True)  # 5
    yield
    h.mode("EDIT")  # 6 the point
    _, bm = h._bm()
    top = max(v.co.z for v in bm.verts)
    h.select_edges(lambda e: all(abs(v.co.z - top) < 1e-4 for v in e.verts))
    h.op(bpy.ops.mesh.merge, type="CENTER")
    h.select_mode("EDGE")
    yield
    h.mode("OBJECT")  # 7 Solidify
    blade = h.active()
    solidify = blade.modifiers.new("Solidify", "SOLIDIFY")
    h.preset = None
    yield
    solidify.thickness = 0.04  # 8 thickness
    solidify.offset = 0
    yield
    h.preset = "RIGHT"  # 9 from the side
    yield
    h.preset = None  # 10 the guard
    h.add("cube")
    h.scale(0.08)
    h.scale((4, 1, 1))
    h.move((0, 0, -1.5))
    yield
    h.add("cylinder", vertices=12)  # 11 the grip
    h.scale(0.06)
    h.scale((1, 1, 6))
    h.move((0, 0, -1.95))
    yield
    h.add("uv_sphere")  # 12 the pommel
    h.scale(0.1)
    h.move((0, 0, -2.35))
    yield
    h.select_all_objects()  # 13 shade
    h.op(bpy.ops.object.shade_auto_smooth)
    yield


# --- character lessons ---------------------------------------------------------------------

EPS = 1e-3


def along(axis):
    """Edge test: the edge runs along this axis (0, 1 or 2)."""
    def test(e):
        a, b = e.verts[0].co, e.verts[1].co
        return all(abs(a[i] - b[i]) < EPS for i in range(3) if i != axis) and abs(a[axis] - b[axis]) > EPS
    return test


def center(f):
    return f.calc_center_median()


def mirror_setup(h, body, top_z, front_y):
    """Steps shared by the mirrored lessons: cut down the middle, delete half, Mirror."""
    h.mode("EDIT")
    h.loop_cut(h.edge_index(lambda e: along(0)(e) and all(v.co.z > top_z - EPS and v.co.y < front_y + EPS for v in e.verts)))
    yield
    h.select_verts(lambda v: v.co.x < -EPS)
    h.op(bpy.ops.mesh.delete, type="VERT")
    h.select_mode("VERTEX")
    yield
    mirror = body.modifiers.new("Mirror", "MIRROR")
    mirror.use_clip = True
    yield


def slide_loop(h, x_from, x_to):
    """Move the loop just cut at x_from to x_to, as sliding it would."""
    h.select_verts(lambda v: abs(v.co.x - x_from) < EPS)
    h.move((x_to - x_from, 0, 0))


def low_poly_character(h):
    body = h.select(h.first("Cube"))  # 1 torso
    h.scale((0.5, 1, 1))
    h.scale((1, 0.3, 1))
    h.scale((1, 1, 0.6))
    yield
    h.op(bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)  # 2
    yield
    yield from mirror_setup(h, body, top_z=0.6, front_y=-0.3)  # 3-5
    bottom_front = lambda e: along(0)(e) and all(v.co.z < -0.6 + EPS and v.co.y < -0.3 + EPS for v in e.verts)
    h.loop_cut(h.edge_index(bottom_front))  # 6 leg line, slid toward the middle
    slide_loop(h, 0.25, 0.15)
    yield
    h.select_faces(lambda f: f.normal.z < -0.9 and center(f).x > 0.15)  # 7 leg
    h.extrude((0, 0, -0.9))
    yield
    h.extrude((0, 0, -0.15))  # 8 ankle and foot
    h.select_faces(lambda f: f.normal.y < -0.9 and center(f).z < -1.55)
    h.extrude((0, -0.25, 0))
    yield
    side_edge = lambda e: along(2)(e) and all(v.co.x > 0.5 - EPS and v.co.y < -0.3 + EPS and v.co.z > -0.6 - EPS for v in e.verts)
    h.loop_cut(h.edge_index(side_edge))  # 9 shoulder line
    h.select_verts(lambda v: abs(v.co.z) < EPS)
    h.move((0, 0, 0.25))
    yield
    h.select_faces(lambda f: f.normal.x > 0.9 and center(f).z > 0.3)  # 10 arm
    h.extrude((0.8, 0, 0))
    yield
    h.scale(0.7)  # 11 wrist
    yield
    h.select_faces(lambda f: f.normal.z > 0.9 and center(f).x < 0.15 and center(f).z > 0.55)  # 12 neck
    h.extrude((0, 0, 0.1))
    h.scale(0.6)
    yield
    h.extrude((0, 0, 0.05))  # 13 head
    h.scale(2)
    h.extrude((0, 0, 0.4))
    yield
    h.mode("OBJECT")  # 14
    yield


def hand(h):
    palm = h.select(h.first("Cube"))  # 1 palm
    h.scale(0.5)
    h.scale((1, 0.3, 1))
    yield
    h.op(bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)  # 2
    yield
    h.mode("EDIT")  # 3 four columns
    h.loop_cut(h.edge_index(lambda e: along(0)(e) and all(v.co.z > 0.5 - EPS and v.co.y < -0.15 + EPS for v in e.verts)), cuts=3)
    yield
    h.select_faces(lambda f: f.normal.z > 0.9)  # 4 the four top faces
    yield
    h.op(bpy.ops.mesh.inset, thickness=0.03, use_individual=True)  # 5 separate them
    yield
    h.scene.tool_settings.transform_pivot_point = "INDIVIDUAL_ORIGINS"  # 6
    yield
    h.extrude((0, 0, 0.45))  # 7-9 three segments
    h.scale(0.9)
    yield
    h.extrude((0, 0, 0.35))
    h.scale(0.85)
    yield
    h.extrude((0, 0, 0.25))
    h.scale(0.8)
    yield
    h.loop_cut(h.edge_index(lambda e: along(2)(e) and all(v.co.x < -0.5 + EPS and v.co.y < -0.15 + EPS and v.co.z < 0.5 + EPS for v in e.verts)))  # 10
    yield
    h.select_faces(lambda f: f.normal.x < -0.9 and center(f).z < 0 and center(f).x < -0.49)  # 11 thumb
    h.extrude((-0.3, 0, 0))
    h.extrude((-0.3, 0, 0))
    h.scale(0.8)
    yield
    h.select_faces(lambda f: f.normal.z < -0.9 and center(f).z < -0.49)  # 12 wrist
    h.extrude((0, 0, -0.4))
    yield
    h.scene.tool_settings.transform_pivot_point = "MEDIAN_POINT"
    h.mode("OBJECT")  # 13 smooth
    h.op(bpy.ops.object.subdivision_set, level=2, relative=False)
    h.op(bpy.ops.object.shade_smooth)
    yield
    h.angle = (70, 0, 20)  # 14 look at it
    yield


def stylized_head(h):
    head = h.select(h.first("Cube"))  # 1 more geometry
    h.mode("EDIT")
    h.op(bpy.ops.mesh.select_all, action="SELECT")
    h.op(bpy.ops.mesh.subdivide, number_cuts=3)
    yield
    h.select_verts(lambda v: v.co.x < -EPS)  # 2 delete half
    h.op(bpy.ops.mesh.delete, type="VERT")
    yield
    mirror = head.modifiers.new("Mirror", "MIRROR")  # 3
    mirror.use_clip = True
    yield
    h.mode("OBJECT")  # 4 round it off
    h.op(bpy.ops.object.subdivision_set, level=2, relative=False)
    h.op(bpy.ops.object.shade_smooth)
    h.mode("EDIT")
    yield
    h.op(bpy.ops.mesh.select_all, action="SELECT")  # 5 taller
    h.scale((1, 1, 1.25))
    yield
    h.select_verts(lambda v: v.co.z < -1.25 + EPS)  # 6 narrow the chin
    h.scale((0.7, 0.7, 1))
    yield
    front_face = lambda x0, z0: (lambda f: f.normal.y < -0.9 and x0 < center(f).x < x0 + 0.5 and z0 < center(f).z < z0 + 0.625)
    h.select_faces(front_face(0.5, 0))  # 7 eye
    h.op(bpy.ops.mesh.inset, thickness=0.08)
    yield
    h.extrude((0, 0.1, 0))  # 8 socket in
    yield
    h.select_faces(front_face(0, -0.625))  # 9 nose
    h.extrude((0, -0.25, 0))
    h.scale(0.6)
    yield
    h.select_faces(lambda f: f.normal.x > 0.9 and 0 < center(f).y < 0.5 and -0.625 < center(f).z < 0)  # 10 ear
    h.op(bpy.ops.mesh.inset, thickness=0.05)
    h.extrude((0.15, 0, 0))
    yield
    h.select_faces(lambda f: f.normal.z < -0.9 and center(f).x < 0.4 and -0.5 < center(f).y < 0.5 and center(f).z < -1.2)  # 11 neck
    h.extrude((0, 0, -0.6))
    yield
    h.mode("OBJECT")  # 12
    h.angle = (75, 0, 30)
    yield


def human_base_mesh(h):
    body = h.select(h.first("Cube"))  # 1 torso
    h.scale(0.4)
    h.scale((1, 0.55, 1))
    h.scale((1, 1, 1.4))
    yield
    h.op(bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)  # 2
    yield
    yield from mirror_setup(h, body, top_z=0.56, front_y=-0.22)  # 3-5
    h.loop_cut(h.edge_index(lambda e: along(2)(e) and all(v.co.x > 0.4 - EPS and v.co.y < -0.22 + EPS for v in e.verts)), cuts=2)  # 6
    yield
    h.loop_cut(h.edge_index(lambda e: along(0)(e) and all(v.co.z < -0.56 + EPS and v.co.y < -0.22 + EPS for v in e.verts)))  # 7 leg line
    slide_loop(h, 0.2, 0.1)
    yield
    h.select_faces(lambda f: f.normal.z < -0.9 and center(f).x > 0.1)  # 8 thigh
    h.extrude((0, 0, -0.8))
    h.scale(0.85)
    yield
    h.extrude((0, 0, -0.8))  # 9 shin
    h.scale(0.85)
    yield
    h.extrude((0, 0, -0.1))  # 10 foot
    lowest = min(center(f).z for f in h._bm()[1].faces)
    h.select_faces(lambda f: f.normal.y < -0.9 and center(f).z < lowest + 0.1)
    h.extrude((0, -0.3, 0))
    yield
    h.select_faces(lambda f: f.normal.x > 0.9 and center(f).z > 0.25 and center(f).x > 0.39)  # 11 upper arm
    h.extrude((0.6, 0, 0))
    h.scale(0.85)
    yield
    h.extrude((0.55, 0, 0))  # 12 forearm
    h.scale(0.8)
    yield
    h.extrude((0.25, 0, 0))  # 13 hand
    h.scale((1, 0.5, 1))
    yield
    h.select_faces(lambda f: f.normal.z > 0.9 and center(f).x < 0.1 and center(f).z > 0.5)  # 14 neck
    h.extrude((0, 0, 0.12))
    h.scale(0.8)
    yield
    h.extrude((0, 0, 0.06))  # 15 head
    h.scale(1.8)
    h.extrude((0, 0, 0.4))
    yield
    h.mode("OBJECT")  # 16 smooth
    h.op(bpy.ops.object.subdivision_set, level=2, relative=False)
    h.op(bpy.ops.object.shade_smooth)
    yield
    h.preset = "FRONT"  # 17 proportions
    yield


RECIPES = {
    "01_getting_around.json": getting_around,
    "02_edit_mode_basics.json": edit_mode_basics,
    "03_table.json": table,
    "04_coffee_mug.json": coffee_mug,
    "05_low_poly_tree.json": low_poly_tree,
    "06_sword.json": sword,
    "07_low_poly_character.json": low_poly_character,
    "08_hand.json": hand,
    "09_stylized_head.json": stylized_head,
    "10_human_base_mesh.json": human_base_mesh,
}


# --- screenshots ------------------------------------------------------------------------


def screenshot(h, path):
    ctx = h.ctx()
    area, region = ctx["area"], ctx["region"]
    tmp = os.path.join(bpy.app.tempdir, "mesh_tutor_shot.png")
    with bpy.context.temp_override(**ctx):
        bpy.ops.screen.screenshot_area(filepath=tmp)
    shot = bpy.data.images.load(tmp)
    w, h_ = shot.size
    px = np.empty(w * h_ * 4, dtype=np.float32)
    shot.pixels.foreach_get(px)
    bpy.data.images.remove(shot)
    px = px.reshape(h_, w, 4)

    # Keep only the viewport itself (not the header), then its centre square.
    rx, ry = region.x - area.x, region.y - area.y
    view = px[ry : ry + region.height, rx : rx + region.width]
    side = min(view.shape[0], view.shape[1])
    y0 = (view.shape[0] - side) // 2
    x0 = (view.shape[1] - side) // 2
    square = np.ascontiguousarray(view[y0 : y0 + side, x0 : x0 + side])

    out = bpy.data.images.new("mesh_tutor_picture", side, side)
    out.pixels.foreach_set(square.ravel())
    out.scale(SIZE, SIZE)
    out.filepath_raw = path
    out.file_format = "JPEG"
    out.save(quality=85)
    bpy.data.images.remove(out)
    os.remove(tmp)


# --- driver -----------------------------------------------------------------------------


def run(lesson_ids, failures):
    for lesson_id in lesson_ids:
        lesson = lessons.load(lesson_id)
        steps = [s for phase in lesson["phases"] for s in phase["steps"]]
        h = Helper()
        with bpy.context.temp_override(**h.ctx()):
            make_practice_scene(bpy.context, lesson["title"], lesson["start"])
        space = h.ctx()["area"].spaces.active
        space.show_region_toolbar = False
        space.show_region_ui = False
        space.show_region_header = False
        space.show_region_tool_header = False
        space.show_gizmo_navigate = False
        space.overlay.show_text = False
        space.overlay.show_stats = False

        out_dir = os.path.join(pictures.PICTURE_DIR, os.path.splitext(lesson_id)[0])
        shutil.rmtree(out_dir, ignore_errors=True)
        os.makedirs(out_dir)

        recipe = RECIPES[lesson_id](h)
        for number, step in enumerate(steps, 1):
            try:
                next(recipe)
            except StopIteration:
                failures.append(f"{lesson_id}: recipe ends before step {number}")
                break
            h.apply_view()
            yield 0.4  # let the viewport redraw
            if step["check"]:
                with bpy.context.temp_override(**h.ctx()):
                    ok = checks.step_done(bpy.context, json.dumps(step["check"]))
                if not ok:
                    failures.append(f"{lesson_id} step {number} ({step['title']}): check {step['check']} failed")
            screenshot(h, pictures.path_for(lesson_id, number))
            print(f"PICTURES {lesson_id} step {number}: {step['title']}")
        else:
            if next(recipe, "done") != "done":
                failures.append(f"{lesson_id}: recipe has more steps than the lesson")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    lesson_ids = argv or list(RECIPES)
    failures = []
    bpy.context.preferences.view.smooth_view = 0
    state = {"gen": None}

    def tick():
        try:
            if state["gen"] is None:
                # Loading the startup file closes the splash screen.
                with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
                    bpy.ops.wm.read_homefile(use_factory_startup=True)
                bpy.context.preferences.view.smooth_view = 0
                state["gen"] = run(lesson_ids, failures)
                return 0.5
            return next(state["gen"])
        except StopIteration:
            pass
        except Exception:
            traceback.print_exc()
            failures.append("crashed")
        for failure in failures:
            print("PICTURES FAILED:", failure)
        print("PICTURES DONE" if not failures else f"PICTURES {len(failures)} FAILURES")
        sys.stdout.flush()
        os._exit(1 if failures else 0)

    bpy.app.timers.register(tick, first_interval=1.0, persistent=True)


main()
