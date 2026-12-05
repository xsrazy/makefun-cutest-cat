#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry - make.fun bounty
u-mfnakmal-cutest-cat-photo-contest-a8f65d39

A cute orange tabby kitten portrait, drawn entirely in code with the
Python standard library only (no PIL, no network, no image assets).

The renderer is a small hand-rolled rasterizer: a raw RGB byte buffer,
scanline-filled ellipses / circles / polygons, soft radial-gradient
circles for bokeh and blush, thin line drawing for whiskers and the
mouth, and a manual PNG encoder (zlib + struct, filter 0 per row).

Fully deterministic: fixed constants, no randomness, no time, no
environment input. Two runs produce byte-identical output.

Run:  python3 main.py
Output: /output/entry.png  (1024x1024, < 1 MiB)
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 226)
CREAM_MID = (255, 231, 205)
PEACH_BOT = (250, 203, 158)
HEAD = (245, 166, 91)
HEAD_LIGHT = (247, 176, 105)
HEAD_DARK = (228, 138, 58)
STRIPE = (214, 122, 44)
CREAM_FUR = (255, 244, 230)
INNER_EAR = (255, 171, 191)
INNER_EAR_DARK = (244, 138, 165)
IRIS = (238, 165, 45)
IRIS_DARK = (176, 108, 18)
PUPIL = (32, 22, 16)
NOSE = (255, 130, 150)
NOSE_DARK = (235, 105, 128)
BLUSH = (255, 149, 149)
BOW = (255, 143, 177)
BOW_DARK = (228, 98, 140)
MOUTH = (150, 82, 60)
WHISKER = (196, 164, 138)
WHITE = (255, 255, 255)

# The pixel buffer: W * H * 3 bytes, row-major RGB.
buf = bytearray(W * H * 3)


# ---------------------------------------------------------------- helpers
def _idx(x, y):
    return (y * W + x) * 3


def fill_span(y, x0, x1, color):
    """Fill one horizontal run [x0, x1] on row y with a solid color."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    r, g, b = color
    start = _idx(x0, y)
    run = bytes((r, g, b)) * (x1 - x0 + 1)
    buf[start:start + len(run)] = run


def fill_ellipse(cx, cy, rx, ry, color):
    """Scanline-filled ellipse (also a circle when rx == ry)."""
    if rx <= 0 or ry <= 0:
        return
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0.0:
            continue
        dx = int(rx * math.sqrt(t))
        fill_span(y, cx - dx, cx + dx, color)


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def soft_circle(cx, cy, r, color, max_alpha):
    """Filled circle whose alpha fades quadratically to 0 at the edge.

    Used for bokeh dots, blush and the corner vignette: the soft falloff
    is what keeps the portrait gentle instead of flat clip-art.
    """
    r0, g0, b0 = color
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        for x in range(max(0, cx - r), min(W, cx + r + 1)):
            dx = x - cx
            dist = math.sqrt(dx * dx + dy * dy)
            if dist >= r:
                continue
            a = max_alpha * (1.0 - dist / r) ** 2
            if a <= 0.0:
                continue
            i = _idx(x, y)
            buf[i] = int(r0 * a + buf[i] * (1.0 - a))
            buf[i + 1] = int(g0 * a + buf[i + 1] * (1.0 - a))
            buf[i + 2] = int(b0 * a + buf[i + 2] * (1.0 - a))


def fill_polygon(points, color):
    """Scanline-filled polygon (convex or concave, non self-intersecting)."""
    ys = [p[1] for p in points]
    y_min = max(0, min(ys))
    y_max = min(H - 1, max(ys))
    n = len(points)
    for y in range(y_min, y_max + 1):
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if y1 == y2:
                continue
            if (y >= min(y1, y2)) and (y < max(y1, y2)):
                t = (y - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_span(y, int(round(xs[k])), int(round(xs[k + 1])), color)


def draw_line(x0, y0, x1, y1, color, width=3):
    """Thin anti-alias-free line, drawn as a chain of small discs."""
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    rad = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        fill_circle(x, y, rad, color)


def bezier_dot(x0, y0, cx, cy, x1, y1, color, width=5):
    """Quadratic bezier curve drawn as a chain of small discs."""
    rad = max(1, width // 2)
    for s in range(41):
        t = s / 40.0
        u = 1.0 - t
        x = int(round(u * u * x0 + 2 * u * t * cx + t * t * x1))
        y = int(round(u * u * y0 + 2 * u * t * cy + t * t * y1))
        fill_circle(x, y, rad, color)


# ---------------------------------------------------------------- background
def draw_background():
    """Warm vertical gradient (cream -> peach) with a soft corner vignette."""
    for y in range(H):
        t = y / (H - 1)
        if t < 0.5:
            u = t / 0.5
            r = int(CREAM_TOP[0] + (CREAM_MID[0] - CREAM_TOP[0]) * u)
            g = int(CREAM_TOP[1] + (CREAM_MID[1] - CREAM_TOP[1]) * u)
            b = int(CREAM_TOP[2] + (CREAM_MID[2] - CREAM_TOP[2]) * u)
        else:
            u = (t - 0.5) / 0.5
            r = int(CREAM_MID[0] + (PEACH_BOT[0] - CREAM_MID[0]) * u)
            g = int(CREAM_MID[1] + (PEACH_BOT[1] - CREAM_MID[1]) * u)
            b = int(CREAM_MID[2] + (PEACH_BOT[2] - CREAM_MID[2]) * u)
        fill_span(y, 0, W - 1, (r, g, b))
    # Gentle vignette: soft dark-brown glows tucked into the corners.
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        soft_circle(cx, cy, 430, (122, 72, 38), 0.16)


def draw_bokeh():
    """Soft out-of-focus light dots, kept near the edges so the face stays clean."""
    dots = [
        (150, 170, 72, (255, 255, 255), 0.20),
        (880, 140, 56, (255, 205, 220), 0.22),
        (115, 760, 82, (255, 214, 140), 0.16),
        (905, 800, 66, (255, 255, 255), 0.18),
        (830, 430, 38, (255, 255, 255), 0.16),
        (185, 430, 34, (255, 205, 220), 0.16),
        (930, 560, 44, (255, 214, 140), 0.14),
        (90, 540, 40, (255, 255, 255), 0.14),
        (512, 90, 48, (255, 255, 255), 0.13),
        (700, 930, 52, (255, 205, 220), 0.13),
        (310, 940, 44, (255, 255, 255), 0.12),
    ]
    for cx, cy, r, color, alpha in dots:
        soft_circle(cx, cy, r, color, alpha)


# ---------------------------------------------------------------- the kitten
def draw_ears():
    # Left ear (viewer left) and right ear: orange triangles, pink inside.
    fill_polygon([(268, 372), (296, 168), (448, 302)], HEAD)
    fill_polygon([(756, 372), (728, 168), (576, 302)], HEAD)
    fill_polygon([(302, 330), (316, 214), (412, 296)], INNER_EAR)
    fill_polygon([(722, 330), (708, 214), (612, 296)], INNER_EAR_DARK)


def draw_head():
    # Big round head, plus a lighter forehead patch for a soft 3D feel.
    fill_ellipse(512, 520, 306, 288, HEAD)
    fill_ellipse(512, 462, 248, 205, HEAD_LIGHT)
    # Fluffy cheek tufts peeking out at the sides of the face.
    for cx, cy, r in ((228, 560, 62), (252, 640, 66), (796, 560, 62),
                      (772, 640, 66), (300, 700, 58), (724, 700, 58)):
        fill_circle(cx, cy, r, HEAD)
    # Tabby stripes on the forehead: small and soft, not bold bars.
    for cx in (452, 512, 572):
        fill_ellipse(cx, 312, 15, 42, STRIPE)


def draw_chest():
    # Fluffy cream chest below the chin: a wide body ellipse plus a row
    # of overlapping discs along its top edge for a soft fur scallop.
    # Kept low and small so the face stays the hero of the portrait.
    fill_ellipse(512, 1000, 320, 180, CREAM_FUR)
    for cx, cy, r in ((330, 830, 90), (430, 844, 96), (512, 852, 100),
                      (594, 844, 96), (694, 830, 90)):
        fill_circle(cx, cy, r, CREAM_FUR)


def draw_eye(cx, cy):
    """One big sparkling eye: amber iris, dark rim, slit pupil, highlights."""
    # Dark rim, then iris, then a slightly lighter iris core.
    fill_ellipse(cx, cy, 64, 76, IRIS_DARK)
    fill_ellipse(cx, cy, 58, 70, IRIS)
    fill_ellipse(cx, cy - 6, 46, 56, (246, 184, 74))
    # Vertical slit pupil.
    fill_ellipse(cx, cy + 2, 20, 56, PUPIL)
    # Big sparkle highlight (upper left) + small one (lower right).
    fill_circle(cx - 22, cy - 30, 20, WHITE)
    fill_circle(cx + 24, cy + 30, 9, WHITE)
    # No upper-lid cap: covering the top of the iris made the kitten
    # look sleepy / stern in the first render. Full round eyes read cute.


def draw_face():
    # Blush first (under the whiskers, over the fur).
    soft_circle(332, 606, 56, BLUSH, 0.62)
    soft_circle(692, 606, 56, BLUSH, 0.62)
    draw_eye(395, 500)
    draw_eye(629, 500)
    # Tiny nose: a small pink triangle with a glossy dot.
    fill_polygon([(490, 586), (534, 586), (512, 614)], NOSE)
    fill_circle(503, 592, 6, (255, 190, 205))
    # Mouth: philtrum line down, then two little curves (a tiny "w").
    draw_line(512, 614, 512, 634, MOUTH, 5)
    bezier_dot(512, 634, 488, 656, 466, 640, MOUTH, 5)
    bezier_dot(512, 634, 536, 656, 558, 640, MOUTH, 5)
    # Whiskers: three fine lines fanning out on each cheek, kept short
    # so they do not stab into the background past the face.
    for x0, y0, x1, y1 in (
            (318, 566, 208, 544), (318, 592, 200, 592), (322, 618, 212, 644),
            (706, 566, 816, 544), (706, 592, 824, 592), (702, 618, 812, 644)):
        draw_line(x0, y0, x1, y1, WHISKER, 3)


def draw_bow():
    """Small pink bow on the right ear (viewer right) - the charm accent."""
    bx, by = 700, 246
    # Rounded loops (ellipses read as a bow; sharp triangles looked
    # like a pinwheel in the first render), plus a small knot.
    fill_ellipse(bx - 40, by, 38, 26, BOW)
    fill_ellipse(bx + 40, by, 38, 26, BOW)
    fill_polygon([(bx, by), (bx - 26, by + 50), (bx + 4, by + 46)], BOW_DARK)
    fill_circle(bx, by, 16, BOW_DARK)
    fill_circle(bx - 5, by - 5, 5, (255, 200, 220))


# ---------------------------------------------------------------- PNG encode
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png():
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    row_len = W * 3
    for y in range(H):
        raw.append(0)  # filter: None
        raw += buf[y * row_len:(y + 1) * row_len]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    draw_background()
    draw_bokeh()
    draw_ears()
    draw_head()
    draw_chest()
    draw_face()
    draw_bow()
    png = encode_png()
    os.makedirs("/output", exist_ok=True)
    path = "/output/entry.png"
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(png), W, H))


if __name__ == "__main__":
    main()
