#!/usr/bin/env python3
"""Draw a tiny flour-dusted kitchen robot proudly holding a lopsided loaf.

Pure standard library. Renders at 2x and box-downsamples to 1024x1024,
then writes a deterministic PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(or /output/entry.png in the grader, ./output/entry.png locally).
"""

import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


INK = C("5a4034")
CREAM = C("f7efe2")
CREAM_D = C("d9c9b4")
SHELL_L = C("fdfaf3")
SHELL = C("e9e0d0")
SHELL_D = C("b8a88f")
WALL_TOP = C("f6e3c2")
WALL_BOT = C("e8c491")
TEAL = C("1f8a8c")
TEAL_D = C("14666b")
CORAL = C("ff7a66")
PINK = C("ffb3a0")
BREAD = C("d98a3d")
BREAD_D = C("a85f22")
BREAD_L = C("f2b25c")
CRUST = C("8a4d1c")
WOOD = C("b5763f")
WOOD_D = C("8a5527")
WHITE = C("ffffff")
FLOUR = C("fffdf4")
FACE = C("263238")
EYE = C("7ef0e0")
GOLD = C("ffc94d")


class Canvas:
    def __init__(self):
        self.px = bytearray(S * S * 3)

    def blend(self, x, y, color, a=1.0):
        if x < 0 or y < 0 or x >= S or y >= S:
            return
        i = (y * S + x) * 3
        if a >= 1.0:
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]
        else:
            b = 1.0 - a
            self.px[i] = int(self.px[i] * b + color[0] * a)
            self.px[i + 1] = int(self.px[i + 1] * b + color[1] * a)
            self.px[i + 2] = int(self.px[i + 2] * b + color[2] * a)

    def fill_gradient(self, top, bottom):
        for y in range(S):
            t = y / (S - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            row = bytes((r, g, b)) * S
            self.px[y * S * 3:(y + 1) * S * 3] = row

    def rect(self, x0, y0, x1, y1, color, a=1.0):
        x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
        x0 = max(0, x0); y0 = max(0, y0); x1 = min(S, x1); y1 = min(S, y1)
        if a >= 1.0:
            row = bytes(color) * (x1 - x0)
            for y in range(y0, y1):
                i = (y * S + x0) * 3
                self.px[i:i + len(row)] = row
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self.blend(x, y, color, a)

    def ellipse(self, cx, cy, rx, ry, color, a=1.0, rot=0.0):
        if rot == 0.0:
            cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
            b = 1.0 - a
            for y in range(max(0, int(cy - ry)), min(S, int(cy + ry) + 1)):
                v = (y - cy) / ry
                if v * v > 1.0:
                    continue
                hw = rx * math.sqrt(1.0 - v * v)
                xa = max(0, int(cx - hw)); xb = min(S, int(cx + hw) + 1)
                if a >= 1.0:
                    row = bytes(color) * (xb - xa)
                    j = (y * S + xa) * 3
                    self.px[j:j + len(row)] = row
                else:
                    j = (y * S + xa) * 3
                    for _ in range(xa, xb):
                        self.px[j] = int(self.px[j] * b + color[0] * a)
                        self.px[j + 1] = int(self.px[j + 1] * b + color[1] * a)
                        self.px[j + 2] = int(self.px[j + 2] * b + color[2] * a)
                        j += 3
            return
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        rad = math.hypot(rx, ry)
        x0 = max(0, int(cx - rad)); x1 = min(S, int(cx + rad) + 1)
        y0 = max(0, int(cy - rad)); y1 = min(S, int(cy + rad) + 1)
        cs, sn = math.cos(rot), math.sin(rot)
        for y in range(y0, y1):
            dy = y - cy
            for x in range(x0, x1):
                dx = x - cx
                u = (dx * cs + dy * sn) / rx
                v = (-dx * sn + dy * cs) / ry
                if u * u + v * v <= 1.0:
                    self.blend(x, y, color, a)

    def rrect(self, x0, y0, x1, y1, r, color, a=1.0):
        # rounded rectangle via distance to inner box
        x0, y0, x1, y1, r = (v * SS for v in (x0, y0, x1, y1, r))
        ix0, iy0, ix1, iy1 = x0 + r, y0 + r, x1 - r, y1 - r
        for y in range(max(0, int(y0)), min(S, int(y1) + 1)):
            cy = min(max(y, iy0), iy1)
            for x in range(max(0, int(x0)), min(S, int(x1) + 1)):
                cx = min(max(x, ix0), ix1)
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.blend(x, y, color, a)

    def capsule(self, x0, y0, x1, y1, w, color, a=1.0):
        x0, y0, x1, y1, w = (v * SS for v in (x0, y0, x1, y1, w))
        r = w / 2.0
        bx0 = max(0, int(min(x0, x1) - r)); bx1 = min(S, int(max(x0, x1) + r) + 1)
        by0 = max(0, int(min(y0, y1) - r)); by1 = min(S, int(max(y0, y1) + r) + 1)
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1.0
        for y in range(by0, by1):
            for x in range(bx0, bx1):
                t = ((x - x0) * dx + (y - y0) * dy) / L2
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                px, py = x0 + t * dx, y0 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    self.blend(x, y, color, a)

    def poly(self, pts, color, a=1.0):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(S, int(max(ys)) + 1)):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = max(0, int(nodes[i])); xb = min(S, int(nodes[i + 1]) + 1)
                if a >= 1.0:
                    row = bytes(color) * (xb - xa)
                    j = (y * S + xa) * 3
                    self.px[j:j + len(row)] = row
                else:
                    b = 1.0 - a
                    j = (y * S + xa) * 3
                    for _ in range(xa, xb):
                        self.px[j] = int(self.px[j] * b + color[0] * a)
                        self.px[j + 1] = int(self.px[j + 1] * b + color[1] * a)
                        self.px[j + 2] = int(self.px[j + 2] * b + color[2] * a)
                        j += 3

    def bezier(self, p0, p1, p2, p3, w, color, a=1.0):
        prev = p0
        for i in range(1, 41):
            t = i / 40.0
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            self.capsule(prev[0], prev[1], x, y, w, color, a)
            prev = (x, y)

    def arc(self, cx, cy, r, a0, a1, w, color, a=1.0):
        prev = None
        steps = 48
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(t), cy + r * math.sin(t))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], w, color, a)
            prev = p

    def ellipse_shade(self, cx, cy, rx, ry, light, base, dark, rot=0.0, a=1.0):
        """Ellipse with a soft light-to-dark falloff for a rounded, lit feel."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        rad = math.hypot(rx, ry)
        x0 = max(0, int(cx - rad)); x1 = min(S, int(cx + rad) + 1)
        y0 = max(0, int(cy - rad)); y1 = min(S, int(cy + rad) + 1)
        cs, sn = math.cos(rot), math.sin(rot)
        px = self.px
        lr, lg, lb = light
        br, bg, bb = base
        dr, dg, db = dark
        du = cs / rx
        dv = -sn / ry
        for y in range(y0, y1):
            dy = y - cy
            dx = x0 - cx
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            i = (y * S + x0) * 3
            for x in range(x0, x1):
                if u * u + v * v <= 1.0:
                    # light comes from the upper right (window side)
                    t = 0.5 + 0.42 * v - 0.30 * u
                    if t < 0.5:
                        k = t * 2 if t > 0 else 0.0
                        px[i] = int(lr + (br - lr) * k)
                        px[i + 1] = int(lg + (bg - lg) * k)
                        px[i + 2] = int(lb + (bb - lb) * k)
                    else:
                        k = (t - 0.5) * 2 if t < 1 else 1.0
                        px[i] = int(br + (dr - br) * k)
                        px[i + 1] = int(bg + (dg - bg) * k)
                        px[i + 2] = int(bb + (db - bb) * k)
                u += du
                v += dv
                i += 3

    def soft_ellipse(self, cx, cy, rx, ry, color, a=0.25, rot=0.0, layers=3):
        """Blurred-edge ellipse built from stacked translucent layers."""
        for i in range(layers, 0, -1):
            f = 1.0 + 0.16 * i
            self.ellipse(cx, cy, rx * f, ry * f, color, a=a / layers, rot=rot)
        self.ellipse(cx, cy, rx, ry, color, a=a * 0.7, rot=rot)

    def speckle(self, cx, cy, rx, ry, n, color, a=0.7, seed=7, rmax=4.0):
        """Deterministic flour-dust speckles inside an elliptical region."""
        state = seed * 2654435761 % (2 ** 32)
        for _ in range(n):
            state = (state * 1664525 + 1013904223) % (2 ** 32)
            ang = (state % 6283) / 1000.0
            state = (state * 1664525 + 1013904223) % (2 ** 32)
            rr = math.sqrt((state % 1000) / 1000.0)
            state = (state * 1664525 + 1013904223) % (2 ** 32)
            r = 1.2 + (state % 100) / 100.0 * rmax
            x = cx + math.cos(ang) * rr * rx
            y = cy + math.sin(ang) * rr * ry
            self.ellipse(x, y, r, r * 0.7, color, a=a)

    def downsample(self):
        out = bytearray(W * W * 3)
        for y in range(W):
            for x in range(W):
                i00 = ((2 * y) * S + 2 * x) * 3
                i01 = i00 + 3
                i10 = i00 + S * 3
                i11 = i10 + 3
                o = (y * W + x) * 3
                for k in range(3):
                    out[o + k] = (self.px[i00 + k] + self.px[i01 + k]
                                  + self.px[i10 + k] + self.px[i11 + k] + 2) // 4
        return out


def outlined_ellipse(cv, cx, cy, rx, ry, fill, rot=0.0, outline=7):
    cv.ellipse(cx, cy, rx + outline, ry + outline, INK, rot=rot)
    cv.ellipse(cx, cy, rx, ry, fill, rot=rot)


def draw():
    cv = Canvas()
    cv.fill_gradient(WALL_TOP, WALL_BOT)

    # warm tiled kitchen wall, kept soft so the robot stays the subject
    for ty in range(86, 700, 86):
        cv.capsule(0, ty, 830, ty, 3, C("c99a63"), a=0.28)
    for row, ty in enumerate(range(0, 700, 86)):
        off = 90 if row % 2 else 0
        for tx in range(off, 830, 180):
            cv.capsule(tx, ty, tx, ty + 86, 3, C("c99a63"), a=0.20)
    cv.soft_ellipse(500, 330, 560, 360, C("ffedb8"), a=0.30)

    # bright window on the right, greenery outside, warm light spilling in
    cv.rect(820, 0, 1024, 596, C("a97c50"))
    cv.rect(838, 0, 1024, 578, C("fff0c8"))
    for gx, gy, gr in ((930, 120, 90), (990, 300, 110), (900, 430, 80), (1010, 90, 70)):
        cv.soft_ellipse(gx, gy, gr, gr * 0.8, C("a8c686"), a=0.55)
    cv.soft_ellipse(945, 210, 130, 210, C("fff8dc"), a=0.65)
    cv.rect(924, 0, 940, 578, C("b98a5a"))
    cv.rect(838, 272, 1024, 288, C("b98a5a"))
    cv.poly([(838, 120), (1024, 40), (1024, 1024), (430, 1024)], C("fff3cf"), a=0.13)
    cv.poly([(838, 430), (1024, 360), (1024, 820), (620, 1024)], C("ffe9b8"), a=0.10)

    # shelf with a trailing plant and storage jars, upper left
    cv.soft_ellipse(215, 232, 230, 26, C("8a5a30"), a=0.35)
    cv.rect(0, 196, 438, 222, WOOD_D)
    cv.rect(0, 196, 438, 206, C("d29a5f"))
    cv.poly([(38, 118), (168, 118), (150, 198), (56, 198)], C("b4653f"))
    cv.poly([(38, 118), (168, 118), (162, 142), (44, 142)], C("c97a4e"))
    for lx, ly, lr, rot in ((70, 78, 52, -0.5), (128, 62, 58, 0.3), (178, 96, 44, 0.8),
                            (96, 34, 46, -0.1), (196, 150, 30, 1.0), (208, 208, 20, 1.2)):
        cv.ellipse_shade(lx, ly, lr, lr * 0.55, C("7fae5c"), C("557f3e"), C("39592a"), rot=rot)
    for jx, jw, jh in ((248, 76, 92), (336, 62, 76)):
        cv.rrect(jx, 198 - jh, jx + jw, 198, 14, CREAM_D)
        cv.rrect(jx + 5, 203 - jh, jx + jw - 5, 198, 11, C("efe3cd"))
        cv.ellipse(jx + jw / 2, 198 - jh, jw / 2, 12, C("cbb693"))
    # flour jar with cloth lid, mid left behind the bowl
    cv.rrect(14, 486, 158, 716, 22, C("d8c3a2"))
    cv.rrect(23, 496, 149, 706, 17, C("e9dcc2"))
    cv.ellipse(86, 636, 58, 70, FLOUR, a=0.85)
    cv.poly([(6, 492), (166, 492), (154, 536), (18, 536)], C("c9ae78"))

    # wooden counter in perspective, flour-dusted
    cv.poly([(0, 752), (1024, 698), (1024, 1024), (0, 1024)], C("c98d52"))
    cv.poly([(0, 752), (1024, 698), (1024, 742), (0, 800)], C("e0aa6a"))
    cv.poly([(0, 936), (1024, 884), (1024, 1024), (0, 1024)], C("a06a38"))
    cv.capsule(0, 936, 1024, 884, 6, C("7e5027"), a=0.7)
    for gy, ga in ((820, 0.35), (868, 0.30), (962, 0.35)):
        cv.capsule(30, gy, 990, gy - 48, 5, C("8a5527"), a=ga)
    for fx, fy, fr in ((300, 880, 190), (620, 862, 220), (860, 820, 150), (140, 930, 130)):
        cv.soft_ellipse(fx, fy, fr, fr * 0.20, FLOUR, a=0.26)
    cv.speckle(512, 872, 500, 92, 380, FLOUR, a=0.55, seed=11, rmax=3.4)

    # mixing bowl with a wooden spoon, foreground left
    cv.soft_ellipse(140, 928, 168, 30, C("6e4525"), a=0.40)
    cv.capsule(150, 786, 268, 672, 24, C("a97c50"))
    cv.ellipse(282, 662, 34, 20, C("c99a63"), rot=0.7)
    cv.poly([(-16, 786), (292, 786), (248, 922), (30, 922)], C("e6d7bc"))
    cv.poly([(-16, 786), (120, 786), (104, 922), (30, 922)], C("f4ead2"))
    cv.poly([(196, 786), (292, 786), (248, 922), (196, 922)], C("cbb693"), a=0.65)
    cv.ellipse(138, 786, 154, 40, C("b89a72"))
    cv.ellipse(138, 782, 144, 34, FLOUR)
    cv.speckle(138, 856, 120, 58, 130, C("c9b18c"), a=0.6, seed=23, rmax=2.4)
    # checked cloth, bottom-left corner
    cv.poly([(0, 936), (196, 916), (238, 986), (120, 1024), (0, 1024)], C("93a7b8"))
    for cx in range(18, 220, 42):
        cv.capsule(cx, 930, cx + 26, 1020, 9, C("e8eef2"), a=0.65)

    # ---- robot, centre-left, leaning under the loaf's weight ----
    cv.soft_ellipse(472, 934, 238, 38, C("6e4525"), a=0.42)
    # legs and rounded feet
    for lx in (404, 548):
        cv.ellipse_shade(lx, 852, 56, 74, SHELL_L, SHELL, SHELL_D)
        cv.ellipse_shade(lx, 922, 66, 30, SHELL_L, SHELL, C("9a8668"))
        cv.ellipse(lx, 936, 62, 14, C("8a7454"), a=0.55)
    # torso shell
    cv.ellipse_shade(478, 736, 158, 152, SHELL_L, SHELL, SHELL_D)
    # left arm hanging down, floury mitten hand
    cv.capsule(356, 676, 316, 792, 76, SHELL_D)
    cv.capsule(356, 676, 316, 792, 62, SHELL)
    cv.capsule(348, 684, 322, 780, 26, SHELL_L, a=0.8)
    cv.ellipse_shade(330, 838, 48, 56, SHELL_L, SHELL, SHELL_D)
    for fx in (306, 332, 356):
        cv.capsule(fx, 866, fx - 4, 896, 17, SHELL)
    # right arm reaching up to support the loaf
    cv.capsule(592, 678, 652, 584, 76, SHELL_D)
    cv.capsule(592, 678, 652, 584, 62, SHELL)
    cv.capsule(652, 584, 678, 500, 70, SHELL_D)
    cv.capsule(652, 584, 678, 500, 56, SHELL)
    cv.ellipse_shade(652, 584, 40, 40, SHELL_L, SHELL, SHELL_D)
    # cream apron over the torso, pocket with a spoon tucked in
    cv.poly([(398, 648), (560, 648), (598, 884), (362, 884)], C("f1e6cf"))
    cv.poly([(398, 648), (452, 648), (438, 884), (362, 884)], C("faf2df"))
    cv.poly([(516, 648), (560, 648), (598, 884), (540, 884)], C("dcc7a4"), a=0.8)
    cv.capsule(410, 652, 438, 592, 20, C("e2d0ac"))
    cv.capsule(548, 652, 522, 592, 20, C("e2d0ac"))
    cv.rrect(424, 762, 540, 858, 18, C("e8d9ba"))
    cv.rrect(424, 762, 540, 782, 9, C("d3ba8f"))
    cv.capsule(516, 766, 540, 700, 17, C("a97c50"))
    cv.ellipse(546, 690, 20, 27, C("c99a63"), rot=0.35)
    cv.speckle(480, 762, 104, 112, 260, FLOUR, a=0.75, seed=31, rmax=3.6)
    cv.speckle(352, 770, 52, 96, 90, FLOUR, a=0.65, seed=37, rmax=3.0)

    # head: rounded shell, dark face screen, proud happy eyes
    cv.ellipse_shade(462, 494, 172, 146, SHELL_L, SHELL, SHELL_D)
    cv.ellipse_shade(300, 518, 34, 48, C("f4ead2"), C("d9c9b4"), C("a08a68"))
    cv.ellipse(300, 518, 17, 27, C("b8a88f"))
    cv.rrect(346, 406, 588, 570, 82, C("1d262e"))
    cv.soft_ellipse(520, 452, 120, 62, C("4d6a72"), a=0.45)
    cv.arc(430, 500, 36, math.pi * 1.06, math.pi * 1.94, 17, C("54e0e8"))
    cv.arc(518, 500, 36, math.pi * 1.06, math.pi * 1.94, 17, C("54e0e8"))
    cv.soft_ellipse(430, 488, 44, 30, C("54e0e8"), a=0.22)
    cv.soft_ellipse(518, 488, 44, 30, C("54e0e8"), a=0.22)
    cv.ellipse(392, 532, 27, 15, PINK, a=0.55)
    cv.ellipse(560, 532, 27, 15, PINK, a=0.55)
    cv.speckle(462, 500, 158, 132, 150, FLOUR, a=0.55, seed=41, rmax=2.8)

    # tall chef hat leaning left under the loaf
    cv.ellipse_shade(318, 318, 112, 128, WHITE, C("f3ead8"), C("cbb693"), rot=0.38)
    cv.ellipse_shade(424, 244, 126, 112, WHITE, C("f6efdd"), C("d3ba8f"), rot=0.22)
    cv.ellipse_shade(512, 302, 96, 96, WHITE, C("f3ead8"), C("c9ae84"), rot=0.15)
    for hx, hy in ((352, 286), (438, 226), (500, 300)):
        cv.bezier((hx - 46, hy + 66), (hx - 20, hy), (hx + 24, hy - 34), (hx + 52, hy - 66),
                  7, C("d8c3a2"), a=0.65)
    cv.poly([(322, 358), (566, 292), (592, 370), (350, 438)], C("f8f1de"))
    cv.poly([(322, 358), (566, 292), (576, 328), (336, 396)], WHITE, a=0.85)
    cv.capsule(350, 438, 592, 370, 8, C("c9ae84"), a=0.8)
    cv.speckle(420, 300, 150, 128, 240, FLOUR, a=0.8, seed=43, rmax=3.4)
    # loaf's soft shadow across hat and head
    cv.soft_ellipse(560, 360, 150, 96, C("8a5a30"), a=0.30, rot=0.4)

    # ---- the oversized lopsided loaf, resting on the robot's shoulder ----
    for sx, sy in ((618, 92), (768, 58), (906, 110)):
        cv.bezier((sx, sy + 66), (sx - 34, sy + 32), (sx + 34, sy + 4), (sx, sy - 34),
                  15, WHITE, a=0.45)
    # droopy tip, lower right, merging into the main body
    cv.ellipse_shade(902, 428, 104, 78, C("e8a856"), C("c97e35"), C("7e4517"), rot=0.55)
    cv.ellipse(716, 322, 330, 196, CRUST, rot=0.30)
    cv.ellipse_shade(712, 316, 320, 186, C("f2bc72"), C("cf8a3e"), C("7e4517"), rot=0.30)
    cv.ellipse_shade(548, 286, 168, 150, C("f6c67e"), C("d99a4a"), C("8a4d1c"), rot=0.30)
    cv.ellipse_shade(852, 372, 168, 118, C("eeb264"), C("c47f34"), C("7e4517"), rot=0.42)
    cv.soft_ellipse(720, 452, 300, 74, C("6e3c14"), a=0.42, rot=0.30)
    # toasted patches and crust cracks
    for px, py, pr in ((560, 268, 74), (760, 300, 92), (880, 392, 62), (652, 392, 80)):
        cv.soft_ellipse(px, py, pr, pr * 0.55, C("9a5a24"), a=0.38, rot=0.3)
    for p0, p1, p2, p3 in (((520, 330), (600, 300), (660, 330), (740, 306)),
                           ((640, 420), (720, 392), (800, 420), (872, 392)),
                           ((470, 262), (540, 238), (610, 258), (686, 232))):
        cv.bezier(p0, p1, p2, p3, 6, C("7e4517"), a=0.55)
    # flour-dusted top
    for fx, fy, fr in ((596, 196, 120), (742, 226, 104), (500, 252, 78), (856, 316, 66)):
        cv.soft_ellipse(fx, fy, fr, fr * 0.42, FLOUR, a=0.62, rot=0.3)
    cv.speckle(700, 252, 270, 104, 340, FLOUR, a=0.8, seed=53, rmax=3.8)
    # scoring slashes: shadowed cut with a pale opened lip
    for sx, sy in ((548, 306), (676, 272), (800, 262)):
        cv.bezier((sx - 58, sy + 30), (sx - 18, sy - 6), (sx + 22, sy - 16), (sx + 58, sy - 30),
                  34, C("8a4d1c"), a=0.85)
        cv.bezier((sx - 56, sy + 22), (sx - 16, sy - 12), (sx + 24, sy - 22), (sx + 56, sy - 36),
                  26, C("ffe9c4"))
        cv.bezier((sx - 56, sy + 14), (sx - 16, sy - 18), (sx + 24, sy - 28), (sx + 56, sy - 40),
                  10, WHITE, a=0.85)
    # warm rim light along the top edge
    cv.bezier((452, 268), (580, 138), (820, 150), (968, 330), 13, C("ffd9a0"), a=0.75)

    # fingers gripping the loaf underside
    cv.ellipse_shade(682, 492, 46, 40, SHELL_L, SHELL, SHELL_D)
    for fx in (652, 680, 708):
        cv.capsule(fx, 500, fx + 8, 452, 25, SHELL_D)
        cv.capsule(fx, 500, fx + 8, 452, 18, SHELL)
    cv.speckle(682, 484, 48, 42, 60, FLOUR, a=0.8, seed=59, rmax=3.0)

    # flour footprints and a final warm glow
    for fx, fy in ((640, 916), (700, 892), (756, 922)):
        cv.ellipse(fx, fy, 26, 13, FLOUR, a=0.65, rot=-0.3)
        for tx in range(-2, 3):
            cv.ellipse(fx + tx * 11, fy - 16, 5, 7, FLOUR, a=0.6)
    cv.soft_ellipse(880, 180, 300, 300, C("ffdf9e"), a=0.20)
    cv.speckle(512, 512, 512, 512, 120, FLOUR, a=0.28, seed=61, rmax=2.2)

    return cv.downsample()


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        row = rgb[y * stride:(y + 1) * stride]
        raw.append(1)  # Sub filter: each byte minus the byte 3 positions left
        filt = bytearray(stride)
        for i, v in enumerate(row):
            left = row[i - 3] if i >= 3 else 0
            filt[i] = (v - left) & 0xFF
        raw += filt

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        out_dir = "/output" if os.path.isdir("/output") else os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), draw())


if __name__ == "__main__":
    main()
