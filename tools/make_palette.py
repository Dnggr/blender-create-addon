"""Paints mesh_tutor/palette.png: the colour swatches and face the course character is
textured with (lesson 14). The face is drawn to match the face mesh in tools/character.py
seen from the front, so Project from View lines it up.

Run with:  python3 tools/make_palette.py   (needs Pillow; only for making the picture)
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "mesh_tutor", "palette.png")

SWATCH = 64
SWATCHES = [  # name, colour; 8 to a row, filling the top half
    ("Skin", (246, 206, 170)), ("Skin shade", (219, 165, 135)), ("Hair", (110, 62, 36)), ("Hair shade", (72, 38, 22)),
    ("Hair shine", (156, 98, 58)), ("Black", (22, 18, 20)), ("White", (242, 240, 232)), ("Lips", (214, 120, 112)),
    ("Jacket", (245, 194, 58)), ("Jacket shade", (205, 148, 36)), ("Jacket dark", (153, 102, 26)), ("Shirt", (240, 236, 228)),
    ("Shorts", (48, 62, 116)), ("Shorts shade", (32, 41, 82)), ("Shoes", (205, 48, 38)), ("Shoe shade", (148, 28, 22)),
    ("Sole", (236, 234, 226)), ("Socks", (250, 250, 245)), ("Grey", (128, 128, 132)), ("Green", (86, 158, 92)),
    ("Sky", (110, 170, 220)), ("Purple", (128, 88, 170)), ("Pink", (236, 140, 170)), ("Orange", (236, 128, 52)),
]
SKIN = SWATCHES[0][1]

# The face square (bottom left) shows this part of the face, seen from the front.
FACE_BOX = (0, 256, 256, 512)  # left, top, right, bottom in pixels
FACE_X = (-0.15, 0.15)
FACE_Z = (1.19, 1.49)


def to_px(x, z):
    left, top, right, bottom = FACE_BOX
    u = left + (x - FACE_X[0]) / (FACE_X[1] - FACE_X[0]) * (right - left)
    v = top + (FACE_Z[1] - z) / (FACE_Z[1] - FACE_Z[0]) * (bottom - top)
    return u, v


def ellipse(draw, x, z, rx, rz, fill):
    (u0, v0), (u1, v1) = to_px(x - rx, z + rz), to_px(x + rx, z - rz)
    draw.ellipse((u0, v0, u1, v1), fill=fill)


def main():
    img = Image.new("RGB", (512, 512), (90, 90, 96))
    draw = ImageDraw.Draw(img)
    for i, (name, colour) in enumerate(SWATCHES):
        x, y = (i % 8) * SWATCH, (i // 8) * SWATCH
        draw.rectangle((x, y, x + SWATCH - 1, y + SWATCH - 1), fill=colour)
        label = (0, 0, 0) if sum(colour) > 380 else (255, 255, 255)
        draw.text((x + 3, y + SWATCH - 12), name, fill=label)  # names at the edge, away from the middle

    # The face: skin, brows, eyes, blush and a small mouth.
    draw.rectangle(FACE_BOX, fill=SKIN)
    blush = (238, 172, 156)
    for side in (-1, 1):
        ellipse(draw, side * 0.085, 1.31, 0.022, 0.012, blush)
        ex, ez = side * 0.058, 1.37
        ellipse(draw, ex, ez, 0.024, 0.031, (255, 255, 255))           # white of the eye
        ellipse(draw, ex, ez - 0.004, 0.018, 0.027, (92, 52, 30))      # iris
        ellipse(draw, ex, ez - 0.004, 0.009, 0.014, (22, 14, 12))      # pupil
        ellipse(draw, ex - side * 0.007, ez + 0.01, 0.005, 0.006, (255, 255, 255))  # shine
        lash = [to_px(ex - 0.028, ez + 0.022), to_px(ex, ez + 0.036), to_px(ex + 0.028, ez + 0.022)]
        draw.line(lash, fill=(22, 18, 20), width=5)                     # upper lash
        brow = [to_px(ex - side * 0.02, 1.443), to_px(ex + side * 0.025, 1.436)]
        draw.line(brow, fill=(72, 38, 22), width=4)
    draw.line([to_px(-0.016, 1.255), to_px(0.0, 1.25), to_px(0.016, 1.255)], fill=(150, 70, 64), width=3)
    draw.line([to_px(-0.004, 1.315), to_px(0.004, 1.31)], fill=SWATCHES[1][1], width=3)  # nose shadow
    img.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
