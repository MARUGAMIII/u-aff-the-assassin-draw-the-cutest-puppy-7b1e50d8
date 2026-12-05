#!/usr/bin/env python3
"""Draw the Cutest Puppy -- one procedural puppy portrait, stdlib only.

A cream puppy with a huge tilted head, glossy oversized eyes, floppy
caramel ears, a coral bow and pink paw pads rests its chin and front
paws on a mint cushion, against a warm peach sky with a pastel rainbow,
bokeh, hearts, daisies and butterflies.  Every shape is an anti-aliased signed-distance
ellipse / capsule / heart rasterised into a pixel buffer, then encoded
as a PNG by hand (zlib + struct).  Deterministic, no network.
"""

import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def ellipse(cx, cy, rx, ry, color, rot=0.0, alpha=1.0, feather=2.0):
    """Anti-aliased filled ellipse (rot in radians)."""
    c, s = math.cos(rot), math.sin(rot)
    ex = math.sqrt((rx * c) ** 2 + (ry * s) ** 2) + feather + 2
    ey = math.sqrt((rx * s) ** 2 + (ry * c) ** 2) + feather + 2
    x0 = max(0, int(cx - ex)); x1 = min(W - 1, int(cx + ex) + 1)
    y0 = max(0, int(cy - ey)); y1 = min(H - 1, int(cy + ey) + 1)
    irx2 = 1.0 / (rx * rx); iry2 = 1.0 / (ry * ry)
    k = min(rx, ry) / (2.0 * feather)          # (1-q) -> coverage slope
    r, g, b = color
    for y in range(y0, y1 + 1):
        dy = y - cy
        row = y * W * 3
        for x in range(x0, x1 + 1):
            dx = x - cx
            u = dx * c + dy * s
            v = -dx * s + dy * c
            q = u * u * irx2 + v * v * iry2
            if q >= 1.0 + 1.0 / k:
                continue
            a = alpha if q <= 1.0 - 1.0 / k else alpha * clamp01(0.5 + (1.0 - q) * k * 0.5)
            if a <= 0.0:
                continue
            i = row + x * 3
            ia = 1.0 - a
            buf[i] = int(r * a + buf[i] * ia)
            buf[i + 1] = int(g * a + buf[i + 1] * ia)
            buf[i + 2] = int(b * a + buf[i + 2] * ia)


def circle(cx, cy, rad, color, alpha=1.0, feather=2.0):
    ellipse(cx, cy, rad, rad, color, 0.0, alpha, feather)


def capsule(xa, ya, xb, yb, rad, color, alpha=1.0, feather=2.0):
    """Anti-aliased thick line segment with round caps."""
    x0 = max(0, int(min(xa, xb) - rad - feather - 2))
    x1 = min(W - 1, int(max(xa, xb) + rad + feather + 2))
    y0 = max(0, int(min(ya, yb) - rad - feather - 2))
    y1 = min(H - 1, int(max(ya, yb) + rad + feather + 2))
    dx, dy = xb - xa, yb - ya
    len2 = dx * dx + dy * dy or 1.0
    r_in = max(0.0, rad - feather)
    r_out = rad + feather
    r, g, b = color
    for y in range(y0, y1 + 1):
        row = y * W * 3
        for x in range(x0, x1 + 1):
            t = ((x - xa) * dx + (y - ya) * dy) / len2
            t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
            px = xa + t * dx - x
            py = ya + t * dy - y
            d2 = px * px + py * py
            if d2 >= r_out * r_out:
                continue
            if d2 <= r_in * r_in:
                a = alpha
            else:
                a = alpha * clamp01(0.5 + (rad - math.sqrt(d2)) / (2.0 * feather))
            if a <= 0.0:
                continue
            i = row + x * 3
            ia = 1.0 - a
            buf[i] = int(r * a + buf[i] * ia)
            buf[i + 1] = int(g * a + buf[i + 1] * ia)
            buf[i + 2] = int(b * a + buf[i + 2] * ia)


def quad(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return pts


def stroke(pts, rad, color, alpha=1.0, feather=1.6):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], rad, color, alpha, feather)


def heart(cx, cy, s, color, alpha=1.0, rot=0.0):
    """Filled heart from its implicit curve, point down."""
    c, sn = math.cos(rot), math.sin(rot)
    ext = s * 1.45 + 3
    x0 = max(0, int(cx - ext)); x1 = min(W - 1, int(cx + ext) + 1)
    y0 = max(0, int(cy - ext)); y1 = min(H - 1, int(cy + ext) + 1)
    r, g, b = color
    k = s * 0.30
    for y in range(y0, y1 + 1):
        row = y * W * 3
        for x in range(x0, x1 + 1):
            dx, dy = x - cx, y - cy
            X = (dx * c + dy * sn) / s
            Y = -(-dx * sn + dy * c) / s
            f = (X * X + Y * Y - 1.0) ** 3 - X * X * Y ** 3
            a = alpha * clamp01(0.5 - f * k)
            if a <= 0.0:
                continue
            i = row + x * 3
            ia = 1.0 - a
            buf[i] = int(r * a + buf[i] * ia)
            buf[i + 1] = int(g * a + buf[i + 1] * ia)
            buf[i + 2] = int(b * a + buf[i + 2] * ia)


def sparkle(cx, cy, s, color, alpha=0.9):
    ellipse(cx, cy, s * 0.22, s, color, 0.0, alpha, 1.5)
    ellipse(cx, cy, s, s * 0.22, color, 0.0, alpha, 1.5)
    circle(cx, cy, s * 0.20, (255, 255, 255), alpha, 1.5)


def flower(cx, cy, s, petal, centre, alpha=1.0):
    for i in range(6):
        ang = i * math.pi / 3.0 + 0.4
        px = cx + math.cos(ang) * s * 0.72
        py = cy + math.sin(ang) * s * 0.72
        ellipse(px, py, s * 0.62, s * 0.40, petal, ang, alpha, 1.8)
    circle(cx, cy, s * 0.42, centre, alpha, 1.8)
    circle(cx - s * 0.12, cy - s * 0.12, s * 0.14, (255, 240, 200), alpha * 0.9, 1.5)


def butterfly(cx, cy, s, wing, alpha=0.95):
    ellipse(cx - s * 0.62, cy - s * 0.38, s * 0.72, s * 0.46, wing, -0.55, alpha, 1.8)
    ellipse(cx + s * 0.62, cy - s * 0.38, s * 0.72, s * 0.46, wing, 0.55, alpha, 1.8)
    ellipse(cx - s * 0.50, cy + s * 0.42, s * 0.54, s * 0.38, wing, 0.5, alpha * 0.85, 1.8)
    ellipse(cx + s * 0.50, cy + s * 0.42, s * 0.54, s * 0.38, wing, -0.5, alpha * 0.85, 1.8)
    circle(cx - s * 0.72, cy - s * 0.45, s * 0.16, (255, 255, 255), alpha * 0.8, 1.5)
    circle(cx + s * 0.72, cy - s * 0.45, s * 0.16, (255, 255, 255), alpha * 0.8, 1.5)
    capsule(cx, cy - s * 0.5, cx, cy + s * 0.6, s * 0.10, (90, 60, 70), alpha, 1.5)
    circle(cx, cy - s * 0.58, s * 0.16, (90, 60, 70), alpha, 1.5)
    stroke(quad((cx, cy - s * 0.62), (cx - s * 0.42, cy - s * 1.05),
                (cx - s * 0.72, cy - s * 1.0), 10), 1.5, (90, 60, 70), alpha * 0.75)
    stroke(quad((cx, cy - s * 0.62), (cx + s * 0.42, cy - s * 1.05),
                (cx + s * 0.72, cy - s * 1.0), 10), 1.5, (90, 60, 70), alpha * 0.75)


# ---- palette -------------------------------------------------------------
CREAM = (255, 243, 222)
CREAM_LIGHT = (255, 251, 240)
CARAMEL = (201, 138, 91)
CARAMEL_DARK = (166, 104, 62)
CARAMEL_LIGHT = (226, 170, 120)
OUTLINE = (122, 79, 52)
CHOC = (74, 45, 32)
PINK = (255, 158, 178)
PINK_DEEP = (244, 114, 152)
CORAL = (255, 107, 139)
MINT = (168, 216, 192)
MINT_DARK = (110, 168, 140)
MINT_DEEP = (84, 138, 112)

# ---- head tilt transform --------------------------------------------------
HX, HY, TILT = 512.0, 465.0, -0.055
_tc, _ts = math.cos(TILT), math.sin(TILT)


def hp(x, y):
    dx, dy = x - HX, y - HY
    return (HX + dx * _tc - dy * _ts, HY + dx * _ts + dy * _tc)


def hellipse(x, y, rx, ry, color, rot=0.0, alpha=1.0, feather=2.0):
    cx, cy = hp(x, y)
    ellipse(cx, cy, rx, ry, color, rot + TILT, alpha, feather)


def hcircle(x, y, rad, color, alpha=1.0, feather=2.0):
    cx, cy = hp(x, y)
    circle(cx, cy, rad, color, alpha, feather)


def hstroke(pts, rad, color, alpha=1.0, feather=1.6):
    stroke([hp(x, y) for x, y in pts], rad, color, alpha, feather)


def hcapsule(xa, ya, xb, yb, rad, color, alpha=1.0, feather=2.0):
    ax, ay = hp(xa, ya)
    bx, by = hp(xb, yb)
    capsule(ax, ay, bx, by, rad, color, alpha, feather)


def draw():
    # ---- background: warm peach gradient ---------------------------------
    top = (255, 238, 219)
    mid = (255, 222, 196)
    bot = (255, 205, 180)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            u = t / 0.55
            col = tuple(int(top[i] + (mid[i] - top[i]) * u) for i in range(3))
        else:
            u = (t - 0.55) / 0.45
            col = tuple(int(mid[i] + (bot[i] - mid[i]) * u) for i in range(3))
        row = bytes(col) * W
        buf[y * W * 3:(y + 1) * W * 3] = row

    # sun halo + bokeh
    ellipse(512, 440, 470, 440, (255, 250, 232), 0, 0.55, 130)
    ellipse(512, 440, 350, 325, (255, 252, 240), 0, 0.45, 90)
    for (x, y, r, a) in [(120, 130, 52, .30), (905, 150, 66, .28), (845, 90, 34, .35),
                         (185, 300, 30, .30), (930, 420, 42, .25), (80, 520, 38, .22),
                         (300, 90, 26, .32), (700, 70, 30, .30), (960, 640, 30, .20),
                         (60, 700, 34, .20)]:
        circle(x, y, r, (255, 255, 248), a, 16)
    # distant soft hills
    ellipse(60, 1010, 430, 240, (196, 226, 196), 0, 0.55, 60)
    ellipse(970, 1020, 440, 250, (188, 222, 200), 0, 0.55, 60)
    # faint pastel rainbow arching behind the puppy
    for rad, col in [(800, (255, 168, 190)), (768, (255, 196, 150)),
                     (736, (255, 228, 150)), (704, (178, 226, 190)),
                     (672, (178, 205, 240))]:
        pts = [(512 + math.cos(math.pi + i / 180.0 * math.pi) * rad,
                930 + math.sin(math.pi + i / 180.0 * math.pi) * rad * 0.94)
               for i in range(181)]
        stroke(pts, 14, col, 0.27, 7)

    # floating hearts + sparkles (behind puppy)
    heart(158, 428, 26, PINK, 0.75, -0.18)
    heart(878, 545, 22, (255, 176, 196), 0.75, 0.20)
    heart(852, 255, 16, PINK, 0.6, 0.12)
    heart(205, 180, 15, (255, 190, 205), 0.65, -0.15)
    sparkle(255, 330, 22, (255, 205, 110), 0.85)
    sparkle(790, 400, 18, (255, 205, 110), 0.8)
    sparkle(700, 150, 16, (255, 215, 130), 0.75)
    sparkle(330, 130, 15, (255, 215, 130), 0.7)
    butterfly(132, 248, 38, (196, 168, 235))
    butterfly(902, 282, 34, (252, 146, 128))

    # ---- cushion -----------------------------------------------------------
    ellipse(512, 1025, 575, 345, MINT_DEEP, 0, 1.0, 2.5)          # outline
    ellipse(512, 1015, 565, 338, MINT, 0, 1.0, 2.5)               # body
    ellipse(512, 950, 480, 260, (190, 230, 208), 0, 0.65, 70)     # top light
    # polka dots, clipped to the cushion ellipse
    for gy in range(730, 1030, 74):
        for gx in range(70, 980, 74):
            ox = 37 if (gy // 74) % 2 else 0
            x = gx + ox
            q = ((x - 512) / 540.0) ** 2 + ((gy - 1015) / 315.0) ** 2
            if q < 0.92:
                circle(x, gy, 13, (255, 255, 250), 0.28, 3)
    # blanket fold curves
    stroke(quad((120, 880), (300, 940), (470, 955), 24), 7, MINT_DARK, 0.35, 5)
    stroke(quad((905, 880), (725, 940), (555, 955), 24), 7, MINT_DARK, 0.35, 5)
    # stitched trim along the cushion's top edge
    for i in range(25):
        ang = math.pi + (i / 24.0) * math.pi          # upper arc
        x = 512 + math.cos(ang) * 520
        y = 1015 + math.sin(ang) * 300
        if y < 985:
            circle(x, y, 6, (255, 252, 238), 0.85, 1.6)
    # soft shadow where chin + paws rest
    ellipse(512, 745, 330, 95, (90, 140, 112), 0, 0.30, 55)
    # faint paw-print pattern on the cushion sides
    for (pxx, pyy, ang) in [(150, 845, -0.4), (878, 845, 0.4)]:
        ellipse(pxx, pyy, 21, 16, (255, 255, 250), ang, 0.35, 3)
        for k in (-1, 0, 1):
            ellipse(pxx + k * 20, pyy - 24 - (6 if k == 0 else 0), 8, 11,
                    (255, 255, 250), k * 0.3, 0.35, 3)

    # ---- ears (behind head) ------------------------------------------------
    for side in (-1, 1):
        ex = 512 + side * 298
        rot = side * -0.30
        fill = CARAMEL if side < 0 else (211, 150, 102)
        hellipse(ex, 478, 112, 242, OUTLINE, rot, 1.0, 2.5)
        hellipse(ex, 478, 104, 234, fill, rot, 1.0, 2.5)
        # scalloped fur along the bottom edge
        for k in range(5):
            fx = ex + (k - 2) * 40 + side * 6
            fy = 478 + 218 - abs(k - 2) * 16
            hcircle(fx, fy, 34, fill, 1.0, 2.0)
        # inner ear, shifted outward so the head does not swallow it
        hellipse(ex + side * 30, 505, 52, 158, (240, 196, 164), rot, 0.95, 6)
        hellipse(ex + side * 36, 525, 34, 115, (248, 210, 182), rot, 0.8, 8)
        # fur strokes
        for k in range(4):
            sx = ex + (k - 1.5) * 34
            hstroke(quad((sx, 390 + (k % 2) * 36), (sx + side * 7, 480),
                         (sx + side * 12, 565), 16), 3.6, CARAMEL_DARK, 0.20)

    # ---- head ---------------------------------------------------------------
    # cheek fluff outline bumps
    for side in (-1, 1):
        for (ox, oy, r) in [(318, 540, 52), (305, 625, 48), (262, 692, 42)]:
            hcircle(512 + side * ox, oy, r + 6, OUTLINE)
    hellipse(512, 465, 337, 292, OUTLINE, 0, 1.0, 2.5)
    # forehead tuft first, so the head fill swallows its base
    for (ox, oy, rx, ry, rot) in [(-52, 204, 30, 54, -0.45), (0, 192, 34, 64, 0.0),
                                  (52, 204, 30, 54, 0.45)]:
        hellipse(512 + ox, oy, rx + 6, ry + 6, OUTLINE, rot, 1.0, 2.5)
    for (ox, oy, rx, ry, rot) in [(-52, 206, 30, 54, -0.45), (0, 194, 34, 64, 0.0),
                                  (52, 206, 30, 54, 0.45)]:
        hellipse(512 + ox, oy, rx, ry, CREAM, rot, 1.0, 2.5)
    hellipse(512, 465, 330, 285, CREAM, 0, 1.0, 2.5)
    for side in (-1, 1):
        for (ox, oy, r) in [(318, 540, 52), (305, 625, 48), (262, 692, 42)]:
            hcircle(512 + side * ox, oy, r, CREAM)
    # caramel patch over the viewer's-left eye (organic blob)
    hellipse(370, 428, 118, 136, CARAMEL, -0.18, 1.0, 3.0)
    for (ox, oy, r) in [(-94, -54, 34), (-46, -104, 37), (32, -112, 36),
                        (94, -46, 33), (96, 44, 31), (32, 108, 35),
                        (-54, 100, 36), (-106, 28, 33)]:
        hcircle(370 + ox, 428 + oy, r, CARAMEL)
    hellipse(370, 428, 104, 122, (211, 150, 102), -0.18, 0.55, 26)   # patch light
    # soft head shading + highlight
    hellipse(512, 688, 238, 96, (222, 176, 128), 0, 0.30, 55)
    hellipse(408, 300, 190, 120, (255, 255, 250), -0.35, 0.45, 70)
    hellipse(800, 520, 80, 170, (226, 186, 140), 0.2, 0.22, 55)

    # ---- muzzle --------------------------------------------------------------
    hellipse(512, 612, 158, 100, (238, 214, 182), 0, 0.55, 18)
    hellipse(512, 602, 152, 96, CREAM_LIGHT, 0, 1.0, 3.0)
    hcircle(428, 612, 62, CREAM_LIGHT)
    hcircle(596, 612, 62, CREAM_LIGHT)

    # ---- blush ----------------------------------------------------------------
    for side in (-1, 1):
        hellipse(512 + side * 230, 600, 64, 36, PINK, side * 0.15, 0.55, 24)
        for k in range(3):
            bx = 512 + side * (213 + k * 20)
            hcapsule(bx, 588 + k * 3, bx + side * 12, 606 + k * 3,
                     3.4, PINK_DEEP, 0.45)

    # ---- eyes ------------------------------------------------------------------
    for side in (-1, 1):
        ex, ey = 512 + side * 132, 482
        # tan brow dot
        hellipse(ex, ey - 118, 30, 15, CARAMEL_LIGHT if side < 0 else CARAMEL,
                 side * -0.12, 0.95, 3.0)
        # eye body
        hellipse(ex, ey, 70, 86, (43, 26, 20), side * 0.05, 1.0, 2.0)
        hellipse(ex, ey + 4, 62, 78, (84, 50, 34), side * 0.05, 1.0, 2.5)
        hellipse(ex, ey + 34, 44, 38, (156, 98, 56), 0, 0.85, 14)     # amber glow
        hellipse(ex - side * 4, ey - 6, 36, 50, (30, 18, 14), 0, 1.0, 2.5)  # pupil
        # glossy highlights
        hcircle(ex - 20, ey - 34, 18, (255, 255, 255), 1.0, 1.6)
        hcircle(ex + 16, ey + 22, 8, (255, 255, 255), 0.95, 1.6)
        hcircle(ex + 24, ey - 14, 5, (255, 244, 225), 0.9, 1.4)
        hellipse(ex, ey + 58, 30, 12, (255, 214, 180), 0, 0.35, 8)    # lower sheen
        # upper eyelid line + lashes
        hstroke(quad((ex - 66, ey - 40), (ex, ey - 97), (ex + 66, ey - 40), 24),
                7.5, CHOC, 0.95)
        for k in range(3):
            lx = ex + side * (60 + k * 4)
            ly = ey - 52 + k * 16
            hcapsule(lx, ly, lx + side * 20, ly - 12 + k * 5, 4.2, CHOC, 0.9)

    # ---- nose, mouth, tongue ----------------------------------------------------
    nx, ny = hp(512, 558)
    heart(nx, ny + 6, 46, (88, 52, 44), 1.0, TILT)
    heart(nx, ny + 2, 42, (70, 42, 36), 1.0, TILT)
    hellipse(492, 540, 17, 10, (255, 235, 228), -0.4, 0.85, 3.0)
    hcircle(492, 562, 6, (46, 28, 24), 0.8, 2.0)
    hcircle(532, 562, 6, (46, 28, 24), 0.8, 2.0)
    hcapsule(512, 592, 512, 612, 4.5, CHOC, 0.9)
    # little "w" mouth
    hstroke(quad((512, 612), (482, 640), (452, 618), 20), 6.0, CHOC, 0.95)
    hstroke(quad((512, 612), (542, 640), (572, 618), 20), 6.0, CHOC, 0.95)
    # tongue blep
    hellipse(512, 652, 37, 46, PINK_DEEP, 0, 1.0, 2.0)
    hellipse(512, 650, 32, 42, (255, 150, 172), 0, 1.0, 2.0)
    hellipse(500, 632, 11, 16, (255, 196, 210), -0.3, 0.9, 4.0)
    hcapsule(512, 626, 512, 672, 3.4, PINK_DEEP, 0.65)
    # freckles
    for side in (-1, 1):
        for (ox, oy) in [(88, 596), (112, 612), (84, 622)]:
            hcircle(512 + side * ox, oy, 4.5, CARAMEL, 0.55, 1.6)

    # ---- chest fluff spilling over the cushion between the legs -----------------
    for (ox, oy, r) in [(-96, 742, 44), (-48, 762, 48), (0, 770, 50),
                        (48, 762, 48), (96, 742, 44)]:
        circle(512 + ox, oy, r + 6, OUTLINE)
    for (ox, oy, r) in [(-96, 742, 44), (-48, 762, 48), (0, 770, 50),
                        (48, 762, 48), (96, 742, 44)]:
        circle(512 + ox, oy, r, CREAM_LIGHT)
    ellipse(512, 800, 130, 42, (238, 214, 182), 0, 0.35, 26)
    for k in (-1, 0, 1):
        stroke(quad((512 + k * 52, 764), (512 + k * 56, 786),
                    (512 + k * 52, 806), 10), 3.6, (214, 176, 138), 0.28)

    # ---- front legs + paws draped over the cushion ------------------------------
    for side in (-1, 1):
        px = 512 + side * 182
        ellipse(px, 808, 96, 104, (90, 140, 112), 0, 0.28, 34)       # paw shadow
        capsule(px + side * 24, 688, px, 768, 68, OUTLINE, 1.0, 2.5)  # leg outline
        capsule(px + side * 24, 688, px, 768, 61, CREAM, 1.0, 2.5)    # leg
        capsule(px + side * 46, 700, px + side * 34, 766, 18,
                (238, 214, 182), 0.5, 13)                             # leg shade
        if side < 0:                                                  # caramel leg spot
            ellipse(px - 8, 728, 36, 46, CARAMEL, 0.25, 0.85, 5)
        ellipse(px, 802, 90, 100, OUTLINE, side * 0.06, 1.0, 2.5)    # paw outline
        ellipse(px, 802, 83, 93, CREAM, side * 0.06, 1.0, 2.5)       # paw
        ellipse(px - 26, 752, 40, 34, (255, 255, 250), -0.4, 0.5, 16)
        # toe separation lines
        for k in (-1, 0, 1):
            stroke(quad((px + k * 38, 722), (px + k * 40, 746),
                        (px + k * 38, 766), 10), 4.0, (196, 156, 116), 0.8)
        # toe beans
        for (ox, oy, rx, ry, rot) in [(-46, -38, 17, 23, -0.35), (-16, -56, 18, 25, -0.12),
                                      (16, -56, 18, 25, 0.12), (46, -38, 17, 23, 0.35)]:
            ellipse(px + ox, 802 + oy, rx + 3, ry + 3, PINK_DEEP, rot, 0.9, 2.0)
            ellipse(px + ox, 802 + oy, rx, ry, PINK, rot, 1.0, 2.0)
            ellipse(px + ox - 5, 802 + oy - 8, 6, 9, (255, 205, 218), rot, 0.9, 2.5)
        # main pad
        ellipse(px, 834, 40, 33, PINK_DEEP, 0, 0.9, 2.0)
        ellipse(px, 832, 36, 30, PINK, 0, 1.0, 2.0)
        ellipse(px - 13, 820, 13, 9, (255, 205, 218), -0.4, 0.9, 3.0)

    # ---- coral bow on the right ear ---------------------------------------------
    bx, by = hp(758, 246)
    for side in (-1, 1):
        ellipse(bx + side * 46, by - 6, 52, 34, (214, 74, 108), side * 0.55, 1.0, 2.0)
        ellipse(bx + side * 46, by - 8, 46, 29, CORAL, side * 0.55, 1.0, 2.0)
        ellipse(bx + side * 34, by + 38, 20, 34, CORAL, side * -0.35, 1.0, 2.0)
        stroke(quad((bx + side * 8, by - 4), (bx + side * 44, by - 20),
                    (bx + side * 78, by - 26), 14), 4.0, (214, 74, 108), 0.7)
    circle(bx, by, 21, (214, 74, 108), 1.0, 2.0)
    circle(bx, by, 17, (255, 130, 160), 1.0, 2.0)
    circle(bx - 6, by - 6, 6, (255, 205, 218), 0.95, 1.6)
    sparkle(bx + 88, by - 52, 15, (255, 205, 110), 0.9)

    # ---- foreground: daisies, grass, sparkles -------------------------------------
    for (x, y, s, petal) in [(96, 918, 34, (255, 255, 252)), (168, 972, 27, (255, 214, 228)),
                             (928, 918, 34, (255, 255, 252)), (856, 972, 27, (255, 228, 190)),
                             (52, 982, 24, (255, 214, 228)), (974, 982, 24, (255, 255, 252))]:
        capsule(x, y + s, x, 1024, 5, (96, 160, 110), 0.9, 2.0)
        flower(x, y, s, petal, (255, 196, 86))
    for i in range(30):
        gx = 18 + i * 35 + (12 if i % 2 else -5)
        if 250 < gx < 775:
            continue
        lean = 20 if i % 3 else -17
        top = 958 + (i % 4) * 13
        stroke(quad((gx, 1024), (gx + lean * 0.35, (1024 + top) // 2),
                    (gx + lean, top), 12),
               3.6, (104, 172, 118), 0.75, 2.0)
    sparkle(168, 612, 17, (255, 205, 110), 0.8)
    sparkle(862, 712, 15, (255, 205, 110), 0.75)
    heart(512, 968, 20, (255, 150, 172), 0.85, 0.0)

    # gentle vignette
    for (x, y) in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        ellipse(x, y, 430, 430, (170, 110, 80), 0, 0.10, 190)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print(f"wrote /output/entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
