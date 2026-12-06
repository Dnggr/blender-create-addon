"""The course character, part by part, as the learner models it in lessons 7 to 15.

Coordinates are metres, feet at z = 0, facing -Y (the front view). Parts that are
mirrored are given for the right half (x >= 0); the Mirror modifier makes the left.
Each part is a list of vertices and faces, so the picture recipes can build it in the
same stages the lessons do.
"""

import math

# --- shoe: a cube with two loop cuts, shaped to the reference ---------------------------
#   bottom ring z=0, sole line z=0.04, top; toe line at y=-0.06
SHOE_X = (0.065, 0.205)


def shoe():
    x0, x1 = SHOE_X
    ys = (-0.17, -0.06, 0.09)          # toe tip, toe line, heel
    top = (0.1, 0.15, 0.185)           # top height at toe tip, toe line, heel: chunky
    verts, faces = [], []
    idx = {}
    for i, y in enumerate(ys):
        for j, z in enumerate(("bottom", "sole", "top")):
            for k, x in enumerate((x0, x1)):
                zz = {"bottom": 0.0, "sole": 0.05, "top": top[i]}[z]
                xx = x
                if i == 0 and z == "top":  # the toe narrows and rounds over
                    xx = x0 + 0.015 if k == 0 else x1 - 0.015
                idx[i, j, k] = len(verts)
                verts.append((xx, y, zz))
    q = lambda *ks: faces.append(tuple(idx[k] for k in ks))
    for i in range(2):
        for j in range(2):
            q((i, j, 1), (i + 1, j, 1), (i + 1, j + 1, 1), (i, j + 1, 1))  # outer side
            q((i, j, 0), (i, j + 1, 0), (i + 1, j + 1, 0), (i + 1, j, 0))  # inner side
        q((i, 0, 0), (i + 1, 0, 0), (i + 1, 0, 1), (i, 0, 1))              # bottom
        q((i, 2, 0), (i, 2, 1), (i + 1, 2, 1), (i + 1, 2, 0))              # top
    for j in range(2):
        q((0, j, 0), (0, j, 1), (0, j + 1, 1), (0, j + 1, 0))              # toe
        q((2, j, 0), (2, j + 1, 0), (2, j + 1, 1), (2, j, 1))              # heel
    return verts, faces


# --- leg: a 5-sided cylinder with no caps, a knee loop -----------------------------------
LEG_CENTER = (0.135, -0.01)


def ring(cx, cy, z, rx, ry, n, phase=math.pi / 2):
    return [(cx + rx * math.cos(phase + 2 * math.pi * i / n), cy + ry * math.sin(phase + 2 * math.pi * i / n), z)
            for i in range(n)]


def tube(rings):
    """Faces joining rings of equal size, bottom to top, no caps."""
    verts = [v for r in rings for v in r]
    n = len(rings[0])
    faces = []
    for a in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((a * n + i, a * n + j, (a + 1) * n + j, (a + 1) * n + i))
    return verts, faces


def leg():
    cx, cy = LEG_CENTER
    return tube([
        ring(cx, cy, 0.14, 0.045, 0.045, 5),
        ring(cx, cy - 0.006, 0.34, 0.05, 0.047, 5),   # knee
        ring(cx, cy, 0.62, 0.068, 0.068, 5),
    ])


# --- shorts: half a box, mirrored, with a gap between the legs ---------------------------
def shorts():
    """Half the shorts. Vertices at x=0 sit on the mirror line."""
    # columns across x: middle, gap edge, outer; rows up z: hem, crotch, waist
    xs = (0.0, 0.035, 0.2)
    zs = (0.56, 0.66, 0.82)
    yf, yb = -0.115, 0.115
    width = {0.56: 0.235, 0.66: 0.215, 0.82: 0.175}
    verts, idx = [], {}
    for zi, z in enumerate(zs):
        for xi, x in enumerate(xs):
            for yi, y in enumerate((yf, yb)):
                xx = width[z] if xi == 2 else x
                yy = y * {0.56: 1.12, 0.66: 1.04, 0.82: 0.92}[z]
                idx[xi, zi, yi] = len(verts)
                verts.append((xx, yy, z))
    faces = []
    q = lambda *ks: faces.append(tuple(idx[k] for k in ks))
    for zi in range(2):
        for xi in range(2):
            if zi == 0 and xi == 0:
                continue  # the gap between the legs
            q((xi, zi, 0), (xi + 1, zi, 0), (xi + 1, zi + 1, 0), (xi, zi + 1, 0))   # front
            q((xi, zi, 1), (xi, zi + 1, 1), (xi + 1, zi + 1, 1), (xi + 1, zi, 1))   # back
        q((2, zi, 0), (2, zi, 1), (2, zi + 1, 1), (2, zi + 1, 0))                  # outer side
    q((1, 0, 0), (1, 0, 1), (2, 0, 1), (2, 0, 0))   # hem around the leg (bottom), open? closed bottom
    q((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))   # inner wall of the gap (bridged)
    q((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))   # crotch (bridged)
    q((0, 2, 0), (1, 2, 0), (1, 2, 1), (0, 2, 1))   # top
    q((1, 2, 0), (2, 2, 0), (2, 2, 1), (1, 2, 1))
    return verts, faces


# --- torso: waist, chest and shoulders, a collar, neck hole ------------------------------
def torso():
    rows = [  # z, half width, half depth (front), half depth (back)
        (0.79, 0.165, 0.105, 0.1),
        (0.93, 0.175, 0.11, 0.1),
        (1.08, 0.19, 0.12, 0.105),
        (1.2, 0.15, 0.09, 0.09),
    ]
    xs = (0.0, 0.06, 1.0)  # middle, collar edge, side (scaled by the half width)
    verts, idx = [], {}
    for r, (z, w, df, db) in enumerate(rows):
        for xi, xf in enumerate(xs):
            for yi, d in enumerate((-df, db)):
                x = w if xi == 2 else xf
                idx[xi, r, yi] = len(verts)
                verts.append((x, d, z))
    faces = []
    q = lambda *ks: faces.append(tuple(idx[k] for k in ks))
    for r in range(3):
        for xi in range(2):
            q((xi, r, 0), (xi + 1, r, 0), (xi + 1, r + 1, 0), (xi, r + 1, 0))
            q((xi, r, 1), (xi, r + 1, 1), (xi + 1, r + 1, 1), (xi + 1, r, 1))
        q((2, r, 0), (2, r, 1), (2, r + 1, 1), (2, r + 1, 0))
    q((1, 3, 0), (2, 3, 0), (2, 3, 1), (1, 3, 1))  # shoulder top; the middle part is the neck hole
    # collar: the edge of the neck hole extruded up, front dipped into a V
    n = len(verts)
    collar = [(0.0, -0.085, 1.2), (0.06, -0.08, 1.235), (0.06, 0.09, 1.25), (0.0, 0.09, 1.25)]
    verts += collar
    q2 = lambda *ks: faces.append(ks)
    q2(idx[0, 3, 0], idx[1, 3, 0], n + 1, n + 0)
    q2(idx[1, 3, 0], idx[1, 3, 1], n + 2, n + 1)
    q2(idx[1, 3, 1], idx[0, 3, 1], n + 3, n + 2)
    return verts, faces


# --- arm and mitten hand: boxes along the arm, A-pose ------------------------------------
SHOULDER = (0.2, 0.0, 1.15)
WRIST = (0.43, 0.0, 0.8)


def along_arm(t, side, up, a=SHOULDER, b=WRIST):
    """A point t of the way down the arm, offset sideways (in the arm's plane) and in Y."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    length = math.hypot(dx, dz)
    ux, uz = dx / length, dz / length       # down the arm
    px, pz = -uz, ux                         # across the arm, in the XZ plane
    return (a[0] + dx * t + px * side, up, a[2] + dz * t + pz * side)


def box_rings(sections):
    """Rings of 4 around the arm: (t, half width across, half depth)."""
    rings = []
    for t, w, d in sections:
        rings.append([along_arm(t, s * w, e * d) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return rings


def arm():
    verts, faces = tube(box_rings([(0.0, 0.058, 0.058), (0.48, 0.055, 0.058), (0.85, 0.068, 0.07), (1.0, 0.078, 0.078)]))
    n = len(verts)
    faces.append((0, 3, 2, 1))  # shoulder end; the wrist end stays open, a bell sleeve
    return verts, faces


def hand():
    a, b = WRIST, (WRIST[0] + 0.07, 0, WRIST[2] - 0.14)
    rings = []
    for t, w, d in ((0.0, 0.04, 0.035), (0.55, 0.048, 0.04)):
        rings.append([along_arm(t, s * w, e * d, a, b) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    verts, faces = tube(rings)
    # the tip: front pair and back pair merged at their centres
    tip_f = along_arm(1.0, 0, -0.03, a, b)
    tip_b = along_arm(1.0, 0, 0.03, a, b)
    n = len(verts)
    verts += [tip_f, tip_b]
    faces += [(4, 5, n), (6, 7, n + 1), (5, 6, n + 1, n), (7, 4, n, n + 1), (0, 3, 2, 1)]
    return verts, faces


# --- neck: a 3-sided cylinder ------------------------------------------------------------
def neck():
    return tube([ring(0, 0.01, 1.17, 0.05, 0.05, 3, phase=-math.pi / 2), ring(0, 0.01, 1.31, 0.045, 0.045, 3, phase=-math.pi / 2)])


# --- the head is drawn big, anime style: face and hair are scaled up around the chin
HEAD_SCALE = 1.3
HEAD_PIVOT = (0.0, 0.0, 1.22)


def head(v):
    x, y, z = v
    px, py, pz = HEAD_PIVOT
    return (px + (x - px) * HEAD_SCALE, py + (y - py) * HEAD_SCALE, pz + (z - pz) * HEAD_SCALE)


def head_shape(shape):
    verts, faces = shape
    return [head(v) for v in verts], faces


# --- face: half a mask, cut with the knife, given depth ----------------------------------
FACE_POINTS = {
    "brow0": (0.0, -0.105, 1.47), "brow1": (0.06, -0.1, 1.47), "brow2": (0.125, -0.055, 1.46),
    "eye0": (0.0, -0.11, 1.4), "eye1": (0.065, -0.1, 1.39), "eye2": (0.125, -0.045, 1.39),
    "nose": (0.0, -0.14, 1.33),
    "cheek0": (0.0, -0.11, 1.3), "cheek1": (0.07, -0.098, 1.32), "cheek2": (0.115, -0.03, 1.31),
    "mouth0": (0.0, -0.105, 1.26), "mouth1": (0.055, -0.085, 1.25),
    "chin": (0.0, -0.095, 1.215), "jaw": (0.1, -0.0, 1.255),
    "under0": (0.0, 0.0, 1.25), "under1": (0.07, 0.035, 1.275),
}
FACE_FACES = (
    ("brow0", "eye0", "eye1", "brow1"), ("brow1", "eye1", "eye2", "brow2"),
    ("eye0", "nose", "cheek1", "eye1"), ("eye1", "cheek1", "cheek2", "eye2"),
    ("nose", "cheek0", "cheek1"),
    ("cheek0", "mouth0", "mouth1", "cheek1"), ("cheek1", "mouth1", "jaw", "cheek2"),
    ("mouth0", "chin", "mouth1"), ("mouth1", "chin", "jaw"),
    ("chin", "under0", "under1", "jaw"),
)


def face(flat=False):
    names = list(FACE_POINTS)
    verts = [(x, -0.1 if flat else y, z) for x, y, z in FACE_POINTS.values()]
    faces = [tuple(names.index(n) for n in f) for f in FACE_FACES]
    if flat:  # before it has depth there is no under-jaw
        faces = faces[:-1]
    return head_shape((verts, faces))


# --- hair: a cap from a cube, bangs, side locks and back spikes --------------------------
def hair():
    # The cap: a half box, bottom open, cut into front/middle/back and inner/outer columns.
    P = {
        # top
        "t0f": (0.0, -0.115, 1.6), "t1f": (0.09, -0.105, 1.6), "t2f": (0.15, -0.06, 1.55),
        "t0m": (0.0, 0.03, 1.65), "t1m": (0.1, 0.03, 1.63), "t2m": (0.165, 0.03, 1.56),
        "t0b": (0.0, 0.16, 1.58), "t1b": (0.1, 0.15, 1.57), "t2b": (0.155, 0.13, 1.52),
        # lower edge of the cap
        "f0": (0.0, -0.125, 1.49), "f1": (0.09, -0.115, 1.49), "f2": (0.155, -0.065, 1.45),
        "s2m": (0.17, 0.03, 1.4), "b2": (0.16, 0.14, 1.36), "b1": (0.1, 0.17, 1.33), "b0": (0.0, 0.18, 1.33),
        # bangs (points)
        "bang0": (0.035, -0.13, 1.4), "bang1": (0.11, -0.11, 1.41),
        # side lock in front of the ear
        "lock": (0.15, -0.04, 1.24),
        # back spikes
        "spk1": (0.13, 0.15, 1.22), "spk0": (0.04, 0.17, 1.2),
    }
    F = (
        ("t0f", "t0m", "t1m", "t1f"), ("t1f", "t1m", "t2m", "t2f"),
        ("t0m", "t0b", "t1b", "t1m"), ("t1m", "t1b", "t2b", "t2m"),
        ("f0", "t0f", "t1f", "f1"), ("f1", "t1f", "t2f", "f2"),               # front of the cap
        ("f2", "t2f", "t2m", "s2m"), ("s2m", "t2m", "t2b", "b2"),            # side
        ("b0", "b1", "t1b", "t0b"), ("b1", "b2", "t2b", "t1b"),              # back
        ("f0", "f1", "bang0"), ("f1", "f2", "bang1"),                         # bangs
        ("f2", "s2m", "lock"),                                                # side lock
        ("b2", "b1", "spk1"), ("b1", "b0", "spk0"),                           # back spikes
    )
    names = list(P)
    return head_shape(([P[n] for n in names], [tuple(names.index(n) for n in f) for f in F]))


PARTS = {  # name: (builder, mirrored by a Mirror modifier)
    "Shoe": (shoe, True), "Leg": (leg, True), "Shorts": (shorts, True), "Torso": (torso, True),
    "Arm": (arm, True), "Hand": (hand, True), "Neck": (neck, False), "Face": (face, True), "Hair": (hair, True),
}


TOP = head((0, 0, 1.65))[2]  # top of the hair
