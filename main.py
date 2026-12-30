#!/usr/bin/env python3
"""One image: a cat who definitely didn't touch the sofa.

Pure-stdlib procedural illustration. Draws at 2x and box-downsamples for
anti-aliasing, then encodes PNG with zlib/struct. Deterministic.

Revision notes (thumbnail-first pass): the evidence is drawn BIG and
high-contrast so the joke reads at a glance -- wide claw slashes with
white stuffing bursting out of them, a large cat-shaped dent with a
pale sunken rim on the seat cushion, a shredded armrest right beside
the cat, a toppled cushion on the floor, and fur everywhere. Against
all that, the cat sits bolt upright with huge pleading eyes rolled
away from the sofa and a golden halo. One frame, no text, no panels.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

# palette
INK = (52, 34, 28)
WALL_TOP = (252, 240, 216)
WALL_BOT = (244, 220, 184)
FLOOR = (178, 126, 84)
FLOOR_D = (150, 102, 64)
RUG = (198, 84, 72)
RUG_D = (166, 62, 54)
TEAL = (22, 126, 132)
TEAL_L = (44, 158, 162)
TEAL_D = (14, 94, 102)
TEAL_XD = (8, 62, 72)
MUSTARD = (240, 174, 52)
MUSTARD_D = (204, 138, 30)
ORANGE = (248, 150, 52)
ORANGE_D = (212, 106, 28)
CREAM = (255, 241, 216)
PINK = (248, 150, 158)
WHITE = (255, 252, 246)
STUFF = (252, 248, 238)
STUFF_D = (204, 196, 180)
GOLD = (252, 198, 44)
GOLD_D = (212, 152, 18)


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)

    def _set(self, x, y, c, a=1.0):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            if a >= 1.0:
                self.px[i:i + 3] = bytes(c)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + c[k] * a)

    def rect(self, x0, y0, x1, y1, c, a=1.0):
        x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
        row = bytes(c) * max(0, x1 - x0)
        for y in range(max(0, y0), min(SH, y1)):
            i = (y * SW + max(0, x0)) * 3
            if a >= 1.0:
                self.px[i:i + len(row)] = row
            else:
                for x in range(max(0, x0), min(SW, x1)):
                    self._set(x, y, c, a)

    def ellipse(self, cx, cy, rx, ry, c, a=1.0, outline=None, ow=5):
        x0, x1 = int((cx - rx - ow) * SS), int((cx + rx + ow) * SS)
        y0, y1 = int((cy - ry - ow) * SS), int((cy + ry + ow) * SS)
        for y in range(max(0, y0), min(SH, y1 + 1)):
            fy = (y / SS - cy) / ry
            for x in range(max(0, x0), min(SW, x1 + 1)):
                fx = (x / SS - cx) / rx
                d = fx * fx + fy * fy
                if d <= 1.0:
                    self._set(x, y, c, a)
                elif outline and d <= (1 + ow / min(rx, ry)) ** 2:
                    self._set(x, y, outline, a)

    def rrect(self, x0, y0, x1, y1, r, c, a=1.0, outline=None, ow=5):
        X0, X1 = int((x0 - ow) * SS), int((x1 + ow) * SS)
        Y0, Y1 = int((y0 - ow) * SS), int((y1 + ow) * SS)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
        for y in range(max(0, Y0), min(SH, Y1 + 1)):
            py = y / SS
            qy = abs(py - cy) - hy
            for x in range(max(0, X0), min(SW, X1 + 1)):
                px = x / SS
                qx = abs(px - cx) - hx
                d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r
                if d <= 0:
                    self._set(x, y, c, a)
                elif outline and d <= ow:
                    self._set(x, y, outline, a)

    def polygon(self, pts, c, a=1.0, outline=None, ow=5):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
        n = len(pts)
        for y in range(max(0, y0), min(SH, y1 + 1)):
            fy = y / SS
            nodes = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= fy < y_b) or (y_b <= fy < y_a):
                    nodes.append(x_a + (fy - y_a) / (y_b - y_a) * (x_b - x_a))
            nodes.sort()
            for j in range(0, len(nodes) - 1, 2):
                xa, xb = int(nodes[j] * SS), int(nodes[j + 1] * SS)
                for x in range(max(0, xa), min(SW, xb + 1)):
                    self._set(x, y, c, a)
        if outline:
            for i in range(n):
                self.line(pts[i], pts[(i + 1) % n], ow, outline, a)

    def line(self, p, q, w, c, a=1.0):
        r = w / 2
        x0 = int((min(p[0], q[0]) - r - 1) * SS)
        x1 = int((max(p[0], q[0]) + r + 1) * SS)
        y0 = int((min(p[1], q[1]) - r - 1) * SS)
        y1 = int((max(p[1], q[1]) + r + 1) * SS)
        dx, dy = q[0] - p[0], q[1] - p[1]
        L2 = dx * dx + dy * dy or 1.0
        for y in range(max(0, y0), min(SH, y1 + 1)):
            fy = y / SS
            for x in range(max(0, x0), min(SW, x1 + 1)):
                fx = x / SS
                t = max(0.0, min(1.0, ((fx - p[0]) * dx + (fy - p[1]) * dy) / L2))
                if math.hypot(fx - (p[0] + t * dx), fy - (p[1] + t * dy)) <= r:
                    self._set(x, y, c, a)

    def polyline(self, pts, w, c, a=1.0):
        for i in range(len(pts) - 1):
            self.line(pts[i], pts[i + 1], w, c, a)

    def arc(self, cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
        steps = 60
        pts = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.polyline(pts, w, c, alpha)

    def ring(self, cx, cy, rx, ry, w, c, a=1.0):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, w, c, a)


def fur_tuft(cv, x, y, s=1.0, c=ORANGE):
    """A clump of shed fur: fluffy blob, dark hair strokes, pale halo so
    orange fur still reads against the teal sofa at thumbnail size."""
    s *= 1.5
    for dx, dy, r in [(-11, 3, 11), (0, -5, 13), (11, 3, 11), (0, 5, 12)]:
        cv.ellipse(x + dx * s, y + dy * s, (r + 1.2) * s, (r + 1.2) * 0.72 * s,
                   CREAM)
    for dx, dy, r in [(-11, 3, 10), (0, -5, 12), (11, 3, 10), (0, 5, 11)]:
        cv.ellipse(x + dx * s, y + dy * s, r * s, r * 0.72 * s, c)
    # long dark hair strokes so the clump reads as fur, not pastry
    for dx, dy in [(-13, 2), (-6, -4), (1, -7), (8, -4), (13, 2), (-3, 3)]:
        cv.arc(x + dx * s, y + dy * s, 8 * s, 6 * s,
               math.pi * 1.02, math.pi * 1.98, 3.6 * s, ORANGE_D)


def stuffing(cv, x, y, s=1.0):
    """A big puff of escaped cushion stuffing, ink-outlined so the white
    burst pops against both sofa and floor."""
    s *= 1.25
    for dx, dy, r in [(-16, 4, 15), (0, -8, 19), (17, 3, 15), (0, 8, 16)]:
        cv.ellipse(x + dx * s, y + dy * s + 4, r * s, r * 0.8 * s, STUFF_D)
    for dx, dy, r in [(-16, 4, 15), (0, -8, 19), (17, 3, 15), (0, 8, 16)]:
        cv.ellipse(x + dx * s, y + dy * s, r * s, r * 0.8 * s, STUFF,
                   outline=INK, ow=3)


def claw_tear(cv, x, y, length=120, ang=0.5, gap=30, n=4,
              dark=TEAL_XD, edge_c=TEAL_L):
    """Parallel claw slashes, drawn WIDE: near-black slit, pale frayed
    lip, and white stuffing bursting out of the middle slashes. This is
    the evidence; it must read from across the room."""
    ca, sa = math.cos(ang), math.sin(ang)
    px_, py_ = -sa, ca
    for i in range(n):
        off = (i - (n - 1) / 2) * gap
        sx, sy = x + px_ * off, y + py_ * off
        # long, slim, tapered slash: pointed at both ends like a claw
        # actually dragged through fabric, widest just past the middle
        pts = []
        steps = 10
        for j in range(steps + 1):
            t = j / steps
            bend = 13 * math.sin(math.pi * t)
            wdt = 9.5 * math.sin(math.pi * t ** 0.85) + 0.4
            pts.append((sx + ca * length * t + px_ * (bend + wdt),
                        sy + sa * length * t + py_ * (bend + wdt)))
        for j in range(steps, -1, -1):
            t = j / steps
            bend = 13 * math.sin(math.pi * t)
            wdt = 9.5 * math.sin(math.pi * t ** 0.85) + 0.4
            pts.append((sx + ca * length * t + px_ * (bend - wdt),
                        sy + sa * length * t + py_ * (bend - wdt)))
        cv.polygon(pts, dark)
        # pale frayed lip along the upper edge of the slash
        edge = []
        for j in range(steps + 1):
            t = j / steps
            bend = 13 * math.sin(math.pi * t)
            wdt = 9.5 * math.sin(math.pi * t ** 0.85) + 3.5
            edge.append((sx + ca * length * t + px_ * (bend + wdt),
                         sy + sa * length * t + py_ * (bend + wdt)))
        cv.polyline(edge, 4.5, edge_c)
        # thin pale centre line: torn fibres catching the light
        centre = []
        for j in range(steps + 1):
            t = j / steps
            bend = 13 * math.sin(math.pi * t)
            centre.append((sx + ca * length * t + px_ * bend,
                           sy + sa * length * t + py_ * bend))
        cv.polyline(centre, 2.6, edge_c)
    # stuffing escapes generously from the middle of the tear
    stuffing(cv, x + ca * length * 0.5, y + sa * length * 0.5, 0.85)
    stuffing(cv, x + ca * length * 0.78 + px_ * gap * 0.4,
             y + sa * length * 0.78 + py_ * gap * 0.4, 0.6)


def draw():
    cv = Canvas()

    # ---- room ----
    for y in range(0, 800, 4):
        t = y / 800
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        cv.rect(0, y, W, y + 4, c)
    cv.rect(0, 800, W, H, FLOOR)
    for x in range(-200, 1200, 170):
        cv.line((x, 800), (x - 90, 1024), 5, FLOOR_D)
    cv.line((0, 800), (1024, 800), 6, FLOOR_D)
    cv.ellipse(540, 932, 472, 82, RUG, outline=RUG_D, ow=7)
    cv.ellipse(540, 932, 402, 62, RUG_D, a=0.35)

    # crooked picture frame (also disturbed), top right
    cv.polygon([(700, 74), (920, 116), (898, 264), (678, 222)], (140, 92, 52),
               outline=INK, ow=6)
    cv.polygon([(722, 100), (896, 134), (878, 240), (702, 206)], (178, 220, 232))
    cv.ellipse(802, 158, 34, 30, GOLD)                     # sun in picture
    cv.polygon([(714, 214), (790, 150), (848, 196), (882, 168), (874, 236)],
               (96, 168, 110))
    # wall clock, left top, also askew
    cv.ellipse(126, 126, 62, 62, WHITE, outline=INK, ow=8)
    cv.line((126, 126), (126, 86), 9, INK)
    cv.line((126, 126), (156, 140), 9, INK)
    cv.ellipse(126, 126, 8, 8, INK)

    # ---- sofa shadow + legs ----
    cv.ellipse(668, 840, 352, 42, (0, 0, 0), a=0.18)
    for lx in (394, 918):
        cv.rrect(lx, 756, lx + 34, 840, 8, (96, 60, 38), outline=INK, ow=5)

    # ---- sofa back ----
    cv.rrect(372, 282, 974, 642, 56, TEAL, outline=INK, ow=8)
    cv.rrect(396, 308, 950, 618, 44, TEAL_L, a=0.55)
    # back cushions
    cv.rrect(428, 328, 654, 594, 38, TEAL_L, outline=TEAL_D, ow=7)
    cv.rrect(674, 328, 920, 594, 38, TEAL_L, outline=TEAL_D, ow=7)
    for bx, by in [(541, 500), (797, 420), (797, 510)]:
        cv.ellipse(bx, by, 11, 11, TEAL_D)
    # huge claw tears across the left back cushion
    claw_tear(cv, 462, 356, length=168, ang=0.62, gap=34, n=4)
    fur_tuft(cv, 884, 368, 1.0)

    # ---- seat base + cushions ----
    cv.rrect(372, 600, 974, 784, 34, TEAL_D, outline=INK, ow=8)
    # right seat cushion: fur-covered, one tear, stuffing spilling
    cv.rrect(668, 574, 926, 702, 30, TEAL_L, outline=INK, ow=7)
    cv.rrect(688, 590, 906, 640, 22, WHITE, a=0.14)
    claw_tear(cv, 716, 606, length=118, ang=0.34, gap=28, n=3)
    fur_tuft(cv, 862, 664, 1.1)
    fur_tuft(cv, 742, 676, 0.95)

    # left seat cushion: the crime scene -- a big cat-shaped dent
    cv.rrect(418, 574, 662, 702, 30, TEAL_L, outline=INK, ow=7)
    dent = TEAL_XD
    # pale sunken rim, offset down-right, so the dent reads as pressed in
    cv.ellipse(578, 662, 94, 46, WHITE, a=0.5)
    cv.ellipse(506, 632, 48, 40, WHITE, a=0.5)
    # the dent itself: curled body, head, ears, tail -- unmistakably a cat,
    # shifted right so head and both ears clear the armrest completely
    cv.ellipse(574, 650, 92, 44, dent, outline=INK, ow=4)
    cv.ellipse(504, 620, 46, 38, dent, outline=INK, ow=4)
    cv.polygon([(466, 602), (472, 560), (502, 594)], dent, outline=INK, ow=4)
    cv.polygon([(512, 592), (540, 558), (546, 600)], dent, outline=INK, ow=4)
    cv.arc(648, 654, 32, 27, -1.25, 1.65, 20, dent)        # curled tail dent
    cv.ellipse(574, 642, 70, 30, TEAL_D, a=0.5)            # inner shading
    # two closed-eye curves pressed into the head dent: it napped here
    cv.arc(490, 620, 11, 8, 0.2, math.pi - 0.2, 5, TEAL_L)
    cv.arc(518, 620, 11, 8, 0.2, math.pi - 0.2, 5, TEAL_L)
    fur_tuft(cv, 618, 600, 1.1)
    fur_tuft(cv, 500, 688, 1.0)
    stuffing(cv, 640, 692, 0.85)

    # ---- armrests ----
    cv.rrect(334, 450, 464, 784, 44, TEAL, outline=INK, ow=8)
    cv.rrect(354, 470, 444, 560, 34, TEAL_L, a=0.7)
    cv.rrect(882, 450, 1004, 784, 44, TEAL, outline=INK, ow=8)
    cv.rrect(902, 470, 984, 560, 34, TEAL_L, a=0.7)
    # shredded front of the left armrest, inches from the cat
    claw_tear(cv, 364, 584, length=148, ang=1.18, gap=29, n=4)
    stuffing(cv, 406, 752, 1.05)
    fur_tuft(cv, 398, 498, 1.15)
    fur_tuft(cv, 946, 636, 1.0)
    stuffing(cv, 948, 758, 0.9)

    # ---- toppled cushion on the floor ----
    cv.ellipse(708, 946, 192, 30, (0, 0, 0), a=0.18)
    # thick side faces so it reads as a cushion, not a mat
    cv.polygon([(558, 862), (636, 950), (636, 982), (558, 894)], MUSTARD_D,
               outline=INK, ow=7)
    cv.polygon([(636, 950), (874, 884), (874, 916), (636, 982)], MUSTARD_D,
               outline=INK, ow=7)
    cv.polygon([(558, 862), (794, 804), (874, 884), (636, 950)], MUSTARD,
               outline=INK, ow=8)
    cv.polygon([(592, 862), (784, 820), (840, 880), (648, 924)], MUSTARD_D,
               a=0.45)
    cv.ellipse(716, 876, 15, 13, MUSTARD_D, outline=INK, ow=5)
    claw_tear(cv, 600, 838, length=132, ang=0.42, gap=27, n=3,
              dark=(116, 74, 14), edge_c=(255, 216, 122))
    stuffing(cv, 838, 928, 1.05)
    fur_tuft(cv, 662, 918, 1.1)
    # escaped stuffing trail + fur on the rug
    stuffing(cv, 518, 886, 0.95)
    stuffing(cv, 450, 820, 0.75)
    fur_tuft(cv, 560, 956, 1.0)
    fur_tuft(cv, 922, 862, 0.95)
    fur_tuft(cv, 376, 930, 0.95)

    # ================= THE CAT =================
    # sitting bolt upright, front-left, facing the viewer, halo of innocence
    cv.ellipse(212, 920, 170, 34, (0, 0, 0), a=0.20)
    # tail curled around the side, tip dusted with stuffing
    cv.arc(232, 850, 174, 68, -0.35, math.pi - 0.4, 54, INK)
    cv.arc(232, 850, 174, 68, -0.35, math.pi - 0.4, 43, ORANGE)
    for t in (0.15, 0.6, 1.05, 1.5, 1.95, 2.4):
        x = 232 + 174 * math.cos(t)
        y = 850 + 68 * math.sin(t)
        cv.line((x - 8, y - 19), (x + 8, y + 19), 14, ORANGE_D)
    stuffing(cv, 402, 858, 0.7)

    # body
    cv.ellipse(212, 724, 140, 170, ORANGE, outline=INK, ow=8)
    cv.ellipse(212, 764, 90, 120, CREAM)                   # belly
    for sx, sy in [(114, 638), (104, 706), (310, 638), (320, 706)]:
        cv.line((sx - 16, sy), (sx + 16, sy + 9), 14, ORANGE_D)
    # hind paws splayed at the base
    cv.ellipse(106, 886, 58, 31, ORANGE, outline=INK, ow=7)
    cv.ellipse(318, 886, 58, 31, ORANGE, outline=INK, ow=7)
    for px_ in (86, 112, 298, 322):
        cv.line((px_, 868), (px_, 890), 5, INK)
    # front legs straight down, paws together like a choirboy
    cv.rrect(156, 700, 206, 894, 24, ORANGE, outline=INK, ow=7)
    cv.rrect(218, 700, 268, 894, 24, ORANGE, outline=INK, ow=7)
    cv.ellipse(181, 892, 31, 21, CREAM, outline=INK, ow=6)
    cv.ellipse(243, 892, 31, 21, CREAM, outline=INK, ow=6)
    # one damning tuft of stuffing stuck to the paw
    stuffing(cv, 266, 872, 0.6)

    # ears
    cv.polygon([(102, 374), (86, 234), (198, 306)], ORANGE, outline=INK, ow=8)
    cv.polygon([(322, 374), (338, 234), (226, 306)], ORANGE, outline=INK, ow=8)
    cv.polygon([(115, 344), (107, 268), (174, 312)], PINK)
    cv.polygon([(309, 344), (317, 268), (250, 312)], PINK)

    # head
    cv.ellipse(212, 442, 154, 140, ORANGE, outline=INK, ow=8)
    # forehead stripes
    for sx in (158, 212, 266):
        cv.line((sx, 314), (sx, 356), 16, ORANGE_D)
    cv.line((82, 430), (124, 442), 14, ORANGE_D)
    cv.line((342, 430), (300, 442), 14, ORANGE_D)
    # cream muzzle
    cv.ellipse(212, 524, 94, 63, CREAM)

    # ENORMOUS innocent eyes, pupils rolled up-and-away from the sofa
    for ex in (144, 280):
        cv.ellipse(ex, 438, 58, 71, WHITE, outline=INK, ow=7)
        cv.ellipse(ex - 18, 410, 29, 37, (36, 28, 32))    # pupil, up-left
        cv.ellipse(ex - 29, 392, 12, 15, WHITE)           # sparkle
        cv.ellipse(ex - 7, 428, 6, 8, WHITE)
    # raised, pleading brows, high with wounded innocence
    cv.arc(144, 366, 50, 32, math.pi * 1.1, math.pi * 1.9, 11, INK)
    cv.arc(280, 366, 50, 32, math.pi * 1.1, math.pi * 1.9, 11, INK)
    # blush
    cv.ellipse(94, 510, 31, 18, PINK, a=0.75)
    cv.ellipse(330, 510, 31, 18, PINK, a=0.75)
    # nose + tiny innocent mouth
    cv.polygon([(195, 501), (229, 501), (212, 522)], PINK, outline=INK, ow=5)
    cv.arc(195, 522, 18, 15, 0.15, math.pi - 0.4, 7, INK)
    cv.arc(229, 522, 18, 15, 0.4, math.pi - 0.15, 7, INK)
    # whiskers
    for wy, tilt in [(492, -15), (515, 0), (538, 15)]:
        cv.line((116, wy), (24, wy + tilt), 5, INK)
        cv.line((308, wy), (400, wy + tilt), 5, INK)

    # halo, floating at a saintly tilt, thick enough to read small
    cv.ring(212, 216, 96, 31, 20, GOLD_D)
    cv.ring(212, 209, 96, 31, 17, GOLD)
    for sx, sy, s in [(74, 192, 1.05), (356, 184, 0.85), (322, 256, 0.7)]:
        cv.polygon([(sx, sy - 21 * s), (sx + 6 * s, sy - 6 * s),
                    (sx + 21 * s, sy), (sx + 6 * s, sy + 6 * s),
                    (sx, sy + 21 * s), (sx - 6 * s, sy + 6 * s),
                    (sx - 21 * s, sy), (sx - 6 * s, sy - 6 * s)], GOLD)

    # fur tufts drifting in the air between cat and sofa
    fur_tuft(cv, 388, 388, 0.9)
    fur_tuft(cv, 434, 296, 0.75)
    fur_tuft(cv, 354, 518, 0.8)

    return cv


def downsample(cv):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for k in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * SW + x * SS) * 3 + k
                    for dx in range(SS):
                        s += cv.px[base + dx * 3]
                out[i + k] = s // (SS * SS)
    return out


def encode_png(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(downsample(draw()))
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(png)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as f:
            f.write(png)


if __name__ == "__main__":
    main()
