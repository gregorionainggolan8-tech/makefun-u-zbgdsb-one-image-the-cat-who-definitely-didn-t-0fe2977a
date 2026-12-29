#!/usr/bin/env python3
"""One image: a cat who definitely didn't touch the sofa.

Pure-stdlib procedural illustration. Draws at 2x and box-downsamples for
anti-aliasing, then encodes PNG with zlib/struct. Deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

# palette
INK = (58, 38, 32)
WALL_TOP = (250, 238, 214)
WALL_BOT = (243, 219, 184)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 64)
RUG = (196, 84, 72)
RUG_D = (168, 64, 56)
TEAL = (24, 128, 134)
TEAL_L = (42, 156, 160)
TEAL_D = (16, 96, 104)
TEAL_XD = (10, 68, 78)
MUSTARD = (238, 172, 52)
MUSTARD_D = (205, 140, 32)
ORANGE = (246, 148, 52)
ORANGE_D = (214, 108, 30)
CREAM = (255, 240, 214)
PINK = (248, 150, 158)
WHITE = (255, 252, 246)
STUFF = (250, 246, 236)
STUFF_D = (206, 198, 182)
GOLD = (250, 196, 44)
GOLD_D = (214, 154, 20)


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


def fur_tuft(cv, x, y, s=1.0, c=ORANGE, ang=0.0):
    """A clump of shed fur: a fluffy blob with hair strokes on top."""
    s *= 1.35
    for dx, dy, r in [(-11, 3, 10), (0, -5, 12), (11, 3, 10), (0, 5, 11)]:
        cv.ellipse(x + dx * s, y + dy * s, r * s, r * 0.72 * s, c)
    for dx, dy in [(-10, 0), (-3, -6), (5, -4), (11, 1)]:
        cv.arc(x + dx * s, y + dy * s, 7 * s, 5 * s,
               math.pi * 1.05, math.pi * 1.95, 3.2 * s, ORANGE_D)


def stuffing(cv, x, y, s=1.0):
    """A puff of escaped cushion stuffing."""
    for dx, dy, r in [(-16, 4, 15), (0, -8, 19), (17, 3, 15), (0, 8, 16)]:
        cv.ellipse(x + dx * s, y + dy * s + 3, r * s, r * 0.8 * s, STUFF_D)
    for dx, dy, r in [(-16, 4, 15), (0, -8, 19), (17, 3, 15), (0, 8, 16)]:
        cv.ellipse(x + dx * s, y + dy * s, r * s, r * 0.8 * s, STUFF)


def claw_tear(cv, x, y, length=110, ang=0.5, gap=26, n=4,
              dark=TEAL_XD, edge_c=TEAL_L):
    """Parallel claw slashes: dark slit, stuffing peeking, frayed edges."""
    ca, sa = math.cos(ang), math.sin(ang)
    px_, py_ = -sa, ca
    for i in range(n):
        off = (i - (n - 1) / 2) * gap
        sx, sy = x + px_ * off, y + py_ * off
        # each slash is a gently curved, tapered crescent
        pts = []
        steps = 8
        for j in range(steps + 1):
            t = j / steps
            bend = 14 * math.sin(math.pi * t)
            wdt = 8.5 * math.sin(math.pi * min(1.0, t * 1.15)) + 0.5
            pts.append((sx + ca * length * t + px_ * (bend + wdt),
                        sy + sa * length * t + py_ * (bend + wdt)))
        for j in range(steps, -1, -1):
            t = j / steps
            bend = 14 * math.sin(math.pi * t)
            wdt = 8.5 * math.sin(math.pi * min(1.0, t * 1.15)) + 0.5
            pts.append((sx + ca * length * t + px_ * (bend - wdt),
                        sy + sa * length * t + py_ * (bend - wdt)))
        cv.polygon(pts, dark)
        # pale frayed edge along one side of the slash
        edge = []
        for j in range(steps + 1):
            t = j / steps
            bend = 14 * math.sin(math.pi * t)
            wdt = 8.5 * math.sin(math.pi * min(1.0, t * 1.15)) + 3
            edge.append((sx + ca * length * t + px_ * (bend + wdt),
                         sy + sa * length * t + py_ * (bend + wdt)))
        cv.polyline(edge, 3.5, edge_c)
    # stuffing escapes from the middle slash only
    stuffing(cv, x + ca * length * 0.55 + px_ * 12,
             y + sa * length * 0.55 + py_ * 12, 0.5)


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
    cv.ellipse(540, 930, 470, 82, RUG, outline=RUG_D, ow=6)
    cv.ellipse(540, 930, 400, 62, RUG_D, a=0.35)

    # crooked picture frame (also disturbed), top right
    cv.polygon([(700, 78), (918, 118), (898, 262), (680, 222)], (140, 92, 52),
               outline=INK, ow=5)
    cv.polygon([(722, 102), (894, 134), (878, 238), (704, 206)], (178, 220, 232))
    cv.ellipse(800, 158, 34, 30, GOLD)                     # sun in picture
    cv.polygon([(716, 212), (790, 150), (848, 196), (880, 168), (874, 234)],
               (96, 168, 110))
    # wall clock, left top, also askew
    cv.ellipse(128, 128, 62, 62, WHITE, outline=INK, ow=7)
    cv.line((128, 128), (128, 88), 8, INK)
    cv.line((128, 128), (158, 142), 8, INK)
    cv.ellipse(128, 128, 8, 8, INK)

    # ---- sofa shadow + legs ----
    cv.ellipse(665, 838, 350, 42, (0, 0, 0), a=0.18)
    for lx in (392, 918):
        cv.rrect(lx, 756, lx + 34, 838, 8, (96, 60, 38), outline=INK, ow=4)

    # ---- sofa back ----
    cv.rrect(372, 286, 972, 640, 56, TEAL, outline=INK, ow=7)
    cv.rrect(396, 310, 948, 616, 44, TEAL_L, a=0.55)
    # back cushions
    cv.rrect(428, 330, 652, 592, 38, TEAL_L, outline=TEAL_D, ow=6)
    cv.rrect(672, 330, 918, 592, 38, TEAL_L, outline=TEAL_D, ow=6)
    for bx, by in [(540, 420), (540, 510), (795, 420), (795, 510)]:
        cv.ellipse(bx, by, 11, 11, TEAL_D)
    # claw tears across the left back cushion
    claw_tear(cv, 470, 372, length=150, ang=0.62, gap=30, n=4)
    fur_tuft(cv, 640, 560, 1.1)
    fur_tuft(cv, 880, 372, 0.9)

    # ---- seat base + cushions ----
    cv.rrect(372, 600, 972, 782, 34, TEAL_D, outline=INK, ow=7)
    # right seat cushion: merely fur-covered
    cv.rrect(668, 576, 924, 700, 30, TEAL_L, outline=INK, ow=6)
    cv.rrect(688, 592, 904, 640, 22, WHITE, a=0.14)
    fur_tuft(cv, 740, 636, 1.2)
    fur_tuft(cv, 846, 612, 1.0)
    fur_tuft(cv, 796, 668, 0.9)
    stuffing(cv, 892, 664, 0.8)

    # left seat cushion: the crime scene, with a cat-shaped dent
    cv.rrect(420, 576, 660, 700, 30, TEAL_L, outline=INK, ow=6)
    # dent silhouette (darker, sunken): body, head, ears, curled tail
    dent = TEAL_XD
    # pale rim first, offset down, so the dent reads as sunken into the cushion
    cv.ellipse(562, 656, 88, 42, WHITE, a=0.35)
    cv.ellipse(494, 628, 42, 36, WHITE, a=0.35)
    cv.ellipse(560, 646, 86, 40, dent, a=0.9)              # body dent
    cv.ellipse(492, 618, 40, 34, dent, a=0.9)              # head dent
    cv.polygon([(460, 600), (466, 566), (490, 594)], dent)
    cv.polygon([(500, 592), (524, 564), (528, 598)], dent)
    cv.arc(634, 650, 32, 25, -1.2, 1.6, 17, dent, alpha=0.9)  # tail dent
    cv.ellipse(560, 638, 68, 29, TEAL_D, a=0.45)           # inner shading
    # two closed-eye curves pressed into the head dent: it napped here
    cv.arc(480, 618, 10, 7, 0.2, math.pi - 0.2, 4, TEAL_L)
    cv.arc(506, 618, 10, 7, 0.2, math.pi - 0.2, 4, TEAL_L)
    claw_tear(cv, 452, 656, length=105, ang=0.28, gap=24, n=3)
    fur_tuft(cv, 612, 606, 1.15)
    fur_tuft(cv, 492, 682, 1.0)
    stuffing(cv, 636, 688, 0.9)

    # ---- armrests ----
    cv.rrect(336, 452, 462, 782, 44, TEAL, outline=INK, ow=7)
    cv.rrect(356, 472, 442, 560, 34, TEAL_L, a=0.7)
    cv.rrect(882, 452, 1002, 782, 44, TEAL, outline=INK, ow=7)
    cv.rrect(902, 472, 982, 560, 34, TEAL_L, a=0.7)
    # shredded front of the left armrest, right beside the cat
    claw_tear(cv, 368, 596, length=130, ang=1.15, gap=25, n=4)
    stuffing(cv, 404, 742, 1.0)
    fur_tuft(cv, 398, 500, 1.1)
    fur_tuft(cv, 944, 640, 0.9)
    stuffing(cv, 946, 756, 0.85)

    # ---- toppled cushion on the floor ----
    cv.ellipse(706, 944, 190, 30, (0, 0, 0), a=0.18)
    # thick side face so it reads as a cushion, not a mat
    cv.polygon([(560, 862), (636, 948), (636, 978), (560, 892)], MUSTARD_D,
               outline=INK, ow=6)
    cv.polygon([(636, 948), (872, 884), (872, 914), (636, 978)], MUSTARD_D,
               outline=INK, ow=6)
    cv.polygon([(560, 862), (792, 806), (872, 884), (636, 948)], MUSTARD,
               outline=INK, ow=7)
    cv.polygon([(592, 862), (782, 822), (838, 880), (648, 922)], MUSTARD_D,
               a=0.45)
    cv.ellipse(716, 876, 15, 13, MUSTARD_D, outline=INK, ow=4)
    claw_tear(cv, 618, 852, length=110, ang=0.42, gap=24, n=3,
              dark=(120, 78, 16), edge_c=(255, 214, 120))
    stuffing(cv, 820, 918, 1.0)
    fur_tuft(cv, 664, 916, 1.1)
    # escaped stuffing trail + fur on the rug
    stuffing(cv, 520, 884, 0.9)
    stuffing(cv, 452, 822, 0.7)
    fur_tuft(cv, 560, 952, 1.0)
    fur_tuft(cv, 918, 862, 0.9)
    fur_tuft(cv, 380, 928, 0.9)

    # ================= THE CAT =================
    # sitting upright, front-left, facing the viewer, halo of innocence
    cv.ellipse(212, 918, 168, 34, (0, 0, 0), a=0.20)
    # tail curled around the side, tip dusted with stuffing
    cv.arc(232, 848, 172, 68, -0.35, math.pi - 0.4, 50, INK)
    cv.arc(232, 848, 172, 68, -0.35, math.pi - 0.4, 40, ORANGE)
    for t in (0.15, 0.6, 1.05, 1.5, 1.95, 2.4):
        x = 232 + 172 * math.cos(t)
        y = 848 + 68 * math.sin(t)
        cv.line((x - 8, y - 18), (x + 8, y + 18), 13, ORANGE_D)
    stuffing(cv, 398, 856, 0.65)

    # body
    cv.ellipse(212, 724, 138, 168, ORANGE, outline=INK, ow=7)
    cv.ellipse(212, 762, 88, 118, CREAM)                   # belly
    for sx, sy in [(116, 640), (106, 706), (308, 640), (318, 706)]:
        cv.line((sx - 15, sy), (sx + 15, sy + 9), 13, ORANGE_D)
    # hind paws splayed at the base
    cv.ellipse(108, 884, 56, 30, ORANGE, outline=INK, ow=6)
    cv.ellipse(316, 884, 56, 30, ORANGE, outline=INK, ow=6)
    for px_ in (88, 112, 296, 320):
        cv.line((px_, 866), (px_, 888), 5, INK)
    # front legs straight down, paws together like a choirboy
    cv.rrect(158, 700, 206, 892, 24, ORANGE, outline=INK, ow=6)
    cv.rrect(218, 700, 266, 892, 24, ORANGE, outline=INK, ow=6)
    cv.ellipse(182, 890, 30, 20, CREAM, outline=INK, ow=5)
    cv.ellipse(242, 890, 30, 20, CREAM, outline=INK, ow=5)
    # one damning tuft of stuffing stuck to the paw
    stuffing(cv, 262, 872, 0.55)

    # ears
    cv.polygon([(104, 372), (88, 238), (196, 306)], ORANGE, outline=INK, ow=7)
    cv.polygon([(320, 372), (336, 238), (228, 306)], ORANGE, outline=INK, ow=7)
    cv.polygon([(116, 344), (108, 272), (172, 312)], PINK)
    cv.polygon([(308, 344), (316, 272), (252, 312)], PINK)

    # head
    cv.ellipse(212, 442, 152, 138, ORANGE, outline=INK, ow=7)
    # forehead stripes
    for sx in (160, 212, 264):
        cv.line((sx, 316), (sx, 356), 15, ORANGE_D)
    cv.line((84, 430), (124, 442), 13, ORANGE_D)
    cv.line((340, 430), (300, 442), 13, ORANGE_D)
    # cream muzzle
    cv.ellipse(212, 522, 92, 62, CREAM)

    # HUGE innocent eyes, pupils rolled up-and-away from the sofa
    for ex in (146, 278):
        cv.ellipse(ex, 438, 54, 66, WHITE, outline=INK, ow=6)
        cv.ellipse(ex - 16, 412, 27, 34, (38, 30, 34))    # pupil, up-left
        cv.ellipse(ex - 26, 396, 11, 14, WHITE)           # sparkle
        cv.ellipse(ex - 6, 428, 6, 8, WHITE)
    # raised, pleading brows
    cv.arc(146, 372, 46, 30, math.pi * 1.12, math.pi * 1.88, 10, INK)
    cv.arc(278, 372, 46, 30, math.pi * 1.12, math.pi * 1.88, 10, INK)
    # blush
    cv.ellipse(96, 508, 30, 17, PINK, a=0.75)
    cv.ellipse(328, 508, 30, 17, PINK, a=0.75)
    # nose + tiny innocent mouth
    cv.polygon([(196, 500), (228, 500), (212, 520)], PINK, outline=INK, ow=4)
    cv.arc(196, 520, 17, 14, 0.15, math.pi - 0.4, 6, INK)
    cv.arc(228, 520, 17, 14, 0.4, math.pi - 0.15, 6, INK)
    # whiskers
    for wy, tilt in [(492, -14), (514, 0), (536, 14)]:
        cv.line((118, wy), (28, wy + tilt), 5, INK)
        cv.line((306, wy), (396, wy + tilt), 5, INK)

    # halo, floating at a saintly tilt
    cv.ring(212, 218, 92, 30, 17, GOLD_D)
    cv.ring(212, 212, 92, 30, 15, GOLD)
    for sx, sy, s in [(78, 196, 1.0), (352, 188, 0.8), (318, 258, 0.65)]:
        cv.polygon([(sx, sy - 20 * s), (sx + 6 * s, sy - 6 * s),
                    (sx + 20 * s, sy), (sx + 6 * s, sy + 6 * s),
                    (sx, sy + 20 * s), (sx - 6 * s, sy + 6 * s),
                    (sx - 20 * s, sy), (sx - 6 * s, sy - 6 * s)], GOLD)

    # a few fur tufts drifting in the air between cat and sofa
    fur_tuft(cv, 386, 392, 0.85)
    fur_tuft(cv, 430, 300, 0.7)
    fur_tuft(cv, 356, 520, 0.75)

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
