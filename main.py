#!/usr/bin/env python3
"""The Penguin on the Night Shift at the Tiny Lighthouse.

A deterministic, stdlib-only drawing program. It renders one warm,
funny picture at 2x and box-downsamples to 1024x1024, then writes a
PNG (encoded by hand with zlib/struct) to /output/entry.png.
"""
import math
import os
import random
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def blend(px, py, col, alpha):
    if 0 <= px < CW and 0 <= py < CH:
        i = (py * CW + px) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        elif alpha > 0.0:
            a = alpha
            buf[i] = int(buf[i] * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def ellipse(cx, cy, rx, ry, col, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    r = max(rx, ry) + 2
    cr, sr = math.cos(rot), math.sin(rot)
    for py in range(int(cy - r), int(cy + r) + 1):
        for px in range(int(cx - r), int(cx + r) + 1):
            dx, dy = px - cx, py - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                blend(px, py, col, alpha)


def polygon(points, col, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for py in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= py < y2) or (y2 <= py < y1):
                nodes.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for px in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(px, py, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=1.0):
    """Thick round-capped segment (a capsule)."""
    x1, y1, x2, y2, hw = x1 * S, y1 * S, x2 * S, y2 * S, width * S / 2
    dx, dy = x2 - x1, y2 - y1
    ln2 = dx * dx + dy * dy or 1.0
    for py in range(int(min(y1, y2) - hw - 1), int(max(y1, y2) + hw + 2)):
        for px in range(int(min(x1, x2) - hw - 1), int(max(x1, x2) + hw + 2)):
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / ln2))
            ex, ey = px - (x1 + t * dx), py - (y1 + t * dy)
            if ex * ex + ey * ey <= hw * hw:
                blend(px, py, col, alpha)


def polyline(points, width, col, alpha=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=1.0, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, width, col, alpha)


def ring(cx, cy, r, width, col, alpha=1.0):
    arc(cx, cy, r, 0, math.tau, width, col, alpha)


def gradient(y0, y1, top, bottom):
    for y in range(int(y0 * S), int(y1 * S)):
        t = (y / S - y0) / max(1.0, y1 - y0)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        row = bytes(col) * CW
        buf[y * CW * 3:(y + 1) * CW * 3] = row


# Palette -----------------------------------------------------------------
NAVY_T, NAVY_B = (16, 24, 64), (52, 66, 122)
SEA_T, SEA_B = (24, 78, 102), (10, 38, 66)
CREAM = (255, 243, 214)
WARM = (255, 205, 92)
GLOW = (255, 214, 110)
RED = (216, 64, 62)
RED_D = (168, 42, 48)
INK = (24, 28, 48)
PENG = (34, 42, 68)
PENG_D = (22, 28, 50)
ORANGE = (246, 150, 54)
TEAL = (64, 170, 168)
ROCK = (58, 66, 96)
ROCK_D = (40, 46, 74)
SNOW = (232, 240, 252)
PINK = (250, 158, 150)
BLUE = (84, 120, 210)


def sky_and_sea():
    gradient(0, 700, NAVY_T, NAVY_B)
    gradient(700, 1024, SEA_T, SEA_B)
    rng = random.Random(20261227)
    for _ in range(190):
        x, y = rng.uniform(8, 1016), rng.uniform(8, 660)
        r = rng.uniform(1.2, 3.4)
        ellipse(x, y, r, r, (255, 248, 220), rng.uniform(0.35, 0.95))
        if r > 2.8:  # a few sparkle crosses
            line(x - 9, y, x + 9, y, 2.2, (255, 248, 220), 0.55)
            line(x, y - 9, x, y + 9, 2.2, (255, 248, 220), 0.55)
    # Crescent moon, top-left, with a sleepy closed eye. Drawn as one
    # crescent polygon (outer arc + offset inner arc), no dark disc.
    crescent = []
    for i in range(41):
        a = math.radians(58 + i * (304 - 58) / 40)
        crescent.append((148 + 74 * math.cos(a), 146 + 74 * math.sin(a)))
    for i in range(41):
        a = math.radians(304 - i * (304 - 58) / 40)
        crescent.append((186 + 64 * math.cos(a), 124 + 64 * math.sin(a)))
    polygon(crescent, (255, 232, 168))
    arc(120, 158, 17, math.pi * 0.15, math.pi * 0.85, 5, (196, 158, 84))
    ellipse(112, 186, 11, 7, PINK, 0.75)
    # Distant soft hills on the horizon.
    ellipse(90, 712, 230, 46, (36, 52, 96))
    ellipse(950, 714, 260, 52, (36, 52, 96))
    # Sea sparkle: short warm/cool wave strokes.
    rng = random.Random(77)
    for _ in range(120):
        x, y = rng.uniform(10, 980), rng.uniform(716, 1006)
        ln = rng.uniform(16, 52) * (0.5 + (y - 700) / 480)
        col = (150, 205, 220) if rng.random() < 0.7 else WARM
        line(x, y, x + ln, y, rng.uniform(3, 5.5), col, rng.uniform(0.18, 0.5))


def beams():
    # Two warm cones from the lamp, soft-edged by stacked alphas.
    for grow, a in ((46, 0.16), (26, 0.20), (8, 0.24)):
        polygon([(452, 348), (-20, 214 - grow), (-20, 486 + grow)],
                (255, 178, 66), a)
        polygon([(452, 348), (1044, 196 - grow), (1044, 492 + grow)],
                (255, 178, 66), a)
    for r, a in ((210, 0.10), (150, 0.13), (96, 0.18), (56, 0.26)):
        ellipse(452, 348, r, r * 0.92, GLOW, a)


def sleepy_boat(cx, cy, scale, hull, sail, flip=1):
    # Hull
    polygon([(cx - 88 * scale, cy), (cx + 88 * scale, cy),
             (cx + 58 * scale, cy + 44 * scale),
             (cx - 52 * scale, cy + 44 * scale)], hull)
    line(cx - 88 * scale, cy, cx + 88 * scale, cy, 10 * scale, CREAM)
    # Mast and a droopy sail that is clearly half asleep.
    line(cx, cy, cx, cy - 128 * scale, 8 * scale, (110, 76, 52))
    polygon([(cx + 6 * flip * scale, cy - 124 * scale),
             (cx + 6 * flip * scale, cy - 14 * scale),
             (cx + 74 * flip * scale, cy - 20 * scale),
             (cx + 44 * flip * scale, cy - 66 * scale)], sail)
    polygon([(cx - 6 * flip * scale, cy - 104 * scale),
             (cx - 6 * flip * scale, cy - 14 * scale),
             (cx - 52 * flip * scale, cy - 18 * scale)], CREAM)
    # Closed eye + tiny smile painted on the big sail.
    ex = cx + 30 * flip * scale
    arc(ex, cy - 66 * scale, 13 * scale, math.pi * 0.1, math.pi * 0.9,
        4.5 * scale, INK)
    arc(ex, cy - 44 * scale, 8 * scale, math.pi * 0.15, math.pi * 0.85,
        4 * scale, INK)
    ellipse(ex + 20 * flip * scale, cy - 50 * scale, 8 * scale, 5 * scale,
            PINK, 0.8)
    # Porthole glow + wake
    ellipse(cx - 34 * scale, cy + 20 * scale, 9 * scale, 9 * scale, WARM)
    ellipse(cx + 30 * scale, cy + 20 * scale, 9 * scale, 9 * scale, WARM)
    for i, wdt in enumerate((120, 86, 52)):
        arc(cx, cy + 52 * scale + i * 13 * scale, wdt * scale,
            math.pi * 0.12, math.pi * 0.88, 4.5 * scale,
            (170, 220, 232), 0.55 - i * 0.13, ry=16 * scale)


def zzz(x, y, size, col=(214, 228, 255)):
    for i, s in enumerate((0.62, 0.85, 1.15)):
        zx, zy, w = x + i * size * 0.85, y - i * size * 0.95, size * s
        polyline([(zx, zy), (zx + w, zy), (zx, zy + w), (zx + w, zy + w)],
                 max(4.0, w * 0.16), col, 0.92)


def island():
    polygon([(238, 880), (330, 792), (470, 758), (650, 756), (790, 800),
             (852, 884), (800, 946), (300, 946)], ROCK)
    polygon([(238, 880), (330, 792), (470, 758), (520, 946), (300, 946)],
             ROCK_D, 0.55)
    # Snowy cap the lighthouse and penguin stand on.
    polygon([(318, 800), (470, 758), (650, 756), (792, 802), (760, 832),
             (620, 802), (470, 804), (352, 830)], SNOW)
    ellipse(452, 806, 104, 20, (255, 255, 255), 0.95)
    ellipse(700, 820, 150, 24, (255, 255, 255), 0.95)
    ellipse(420, 916, 90, 18, SNOW, 0.5)
    ellipse(700, 928, 110, 16, SNOW, 0.4)
    # Little ice floes.
    for x, y, rx in ((150, 928, 92), (902, 936, 104), (70, 866, 54),
                     (958, 858, 62)):
        ellipse(x, y, rx, rx * 0.22, SNOW, 0.92)
        ellipse(x, y - 6, rx * 0.72, rx * 0.16, (255, 255, 255), 0.9)


def lighthouse():
    cx = 452
    # Tapered striped tower (the "tiny" one: the penguin is its height).
    stripes = [(CREAM, 392, 456), (RED, 456, 522), (CREAM, 522, 588),
               (RED, 588, 654), (CREAM, 654, 722), (RED, 722, 798)]
    for col, yt, yb in stripes:
        ht = 54 + (yt - 392) * 0.045
        hb = 54 + (yb - 392) * 0.045
        polygon([(cx - ht, yt), (cx + ht, yt), (cx + hb, yb), (cx - hb, yb)],
                 col)
    # Shading on the right flank.
    polygon([(cx + 18, 392), (cx + 54, 392), (cx + 72, 798), (cx + 30, 798)],
             INK, 0.13)
    # Door + warm windows.
    polygon([(cx - 26, 798), (cx - 26, 736), (cx, 714), (cx + 26, 736),
             (cx + 26, 798)], (96, 58, 44))
    ellipse(cx + 14, 768, 4.5, 4.5, WARM)
    for wy in (492, 624):
        ellipse(cx, wy, 17, 23, WARM)
        ring(cx, wy, 19, 5, INK, 0.85)
        line(cx, wy - 20, cx, wy + 20, 4, INK, 0.8)
    # Gallery platform + railing.
    polygon([(cx - 84, 396), (cx + 84, 396), (cx + 70, 420), (cx - 70, 420)],
             INK)
    for i in range(-3, 4):
        line(cx + i * 22, 396, cx + i * 22, 372, 5, INK)
    line(cx - 76, 374, cx + 76, 374, 6, INK)
    # Lamp room: glass, glowing lamp, roof.
    polygon([(cx - 48, 396), (cx + 48, 396), (cx + 42, 306), (cx - 42, 306)],
             (255, 226, 150))
    ellipse(cx, 350, 32, 40, (255, 244, 190))
    polygon([(cx - 16, 382), (cx + 16, 382), (cx + 9, 340), (cx, 318),
             (cx - 9, 340)], (255, 176, 66))
    ellipse(cx, 366, 8, 15, (255, 240, 200))
    for dx in (-46, -16, 16, 46):
        line(cx + dx, 308, cx + dx * 1.08, 394, 6, INK)
    line(cx - 50, 306, cx + 50, 306, 8, INK)
    polygon([(cx - 66, 310), (cx + 66, 310), (cx, 228)], RED_D)
    ellipse(cx, 224, 11, 11, WARM)
    line(cx, 224, cx, 196, 5, INK)
    # A tiny flag, drooping sleepily.
    polygon([(cx, 196), (cx + 44, 204), (cx, 216)], TEAL)


def crank_wheel():
    # The hand-crank the penguin turns to keep the lamp lit.
    cx, cy = 530, 620
    ring(cx, cy, 52, 11, (120, 82, 54))
    for a in (0.4, 0.4 + math.pi / 2, 0.4 + math.pi, 0.4 + 3 * math.pi / 2):
        line(cx, cy, cx + 50 * math.cos(a), cy + 50 * math.sin(a), 8,
             (120, 82, 54))
    ellipse(cx, cy, 13, 13, INK)
    hx, hy = cx + 50 * math.cos(-0.7), cy + 50 * math.sin(-0.7)
    line(hx, hy, hx + 26, hy - 8, 10, INK)
    ellipse(hx + 30, hy - 9, 11, 11, RED)
    # Belt from wheel up toward the lamp room.
    line(cx - 34, cy - 40, 498, 410, 6, (90, 62, 44), 0.9)
    line(cx + 2, cy - 52, 520, 412, 6, (90, 62, 44), 0.9)


def penguin():
    cx = 700
    # Tail + feet first.
    polygon([(cx - 92, 742), (cx - 150, 806), (cx - 70, 812)], PENG_D)
    ellipse(cx - 58, 824, 52, 17, ORANGE)
    ellipse(cx + 66, 824, 52, 17, ORANGE)
    for fx in (cx - 58, cx + 66):
        for d in (-26, 0, 26):
            line(fx + d, 818, fx + d, 834, 5, (196, 104, 34))
    # Scarf tail streaming behind him (body drawn over its base).
    polygon([(cx + 70, 536), (cx + 212, 552), (cx + 226, 598),
             (cx + 88, 590)], RED)
    polygon([(cx + 172, 548), (cx + 198, 552), (cx + 208, 594),
             (cx + 182, 590)], CREAM)
    for i in range(4):
        line(cx + 222, 562 + i * 10, cx + 244, 568 + i * 10, 5, RED)
    # Body: one big friendly egg, nearly as tall as the lighthouse.
    ellipse(cx, 622, 140, 208, PENG)
    ellipse(cx + 40, 640, 110, 196, PENG_D, 0.45)      # soft shade
    ellipse(cx - 8, 660, 86, 158, CREAM)               # belly
    ellipse(cx - 8, 700, 64, 112, (255, 250, 236))
    # Left flipper reaching out to the crank handle (drawn over the belly
    # edge so the duty reads at a glance).
    line(cx - 44, 602, 592, 586, 44, PENG)
    ellipse(588, 584, 28, 21, PENG, 1.0, rot=-0.3)
    ellipse(580, 575, 10, 6, (110, 126, 168), 0.9, rot=-0.3)
    # Right flipper holding a steaming mug out to the side.
    line(cx + 108, 576, cx + 168, 648, 46, PENG)
    ellipse(cx + 172, 656, 26, 21, PENG, 1.0, rot=0.5)
    # Face: white mask, sleepy-but-determined eyes, beak, cheeks.
    ellipse(cx - 6, 452, 86, 78, CREAM)
    ellipse(cx - 44, 446, 15, 19, INK)
    ellipse(cx + 34, 446, 15, 19, INK)
    ellipse(cx - 39, 439, 5, 6, (255, 255, 255))
    ellipse(cx + 39, 439, 5, 6, (255, 255, 255))
    # Heavy eyelids: cream lids lowered over the top of each eye, so the
    # eyes read as sleepy half-moons. The night shift is real, but he is
    # winning.
    polygon([(cx - 62, 424), (cx - 26, 424), (cx - 27, 444), (cx - 61, 446)],
             CREAM)
    polygon([(cx + 16, 424), (cx + 52, 424), (cx + 51, 446), (cx + 17, 444)],
             CREAM)
    line(cx - 61, 445, cx - 27, 443, 5.5, INK)
    line(cx + 17, 443, cx + 51, 445, 5.5, INK)
    arc(cx - 44, 452, 15, math.pi * 0.1, math.pi * 0.9, 4.5, INK)
    arc(cx + 34, 452, 15, math.pi * 0.1, math.pi * 0.9, 4.5, INK)
    # Soft raised brows: tired, not cross.
    arc(cx - 44, 424, 20, math.pi * 1.12, math.pi * 1.78, 6, INK, ry=13)
    arc(cx + 34, 424, 20, math.pi * 1.22, math.pi * 1.88, 6, INK, ry=13)
    # Beak: a cheerful open smile.
    polygon([(cx - 26, 478), (cx + 18, 478), (cx - 4, 506)], ORANGE)
    polygon([(cx - 16, 494), (cx + 10, 494), (cx - 4, 514)], (214, 112, 40))
    ellipse(cx - 72, 486, 17, 11, PINK, 0.85)
    ellipse(cx + 62, 486, 17, 11, PINK, 0.85)
    # Striped nightcap, flopped over, pompom included.
    polygon([(cx - 88, 408), (cx + 80, 398), (cx + 62, 344), (cx - 30, 322),
             (cx - 84, 356)], BLUE)
    polygon([(cx - 84, 382), (cx + 74, 372), (cx + 70, 350), (cx - 76, 358)],
             (120, 156, 232))
    line(cx + 40, 336, cx + 128, 300, 40, BLUE)
    line(cx + 78, 318, cx + 112, 306, 42, (120, 156, 232))
    ellipse(cx + 140, 296, 24, 24, CREAM)
    polygon([(cx - 86, 388), (cx + 78, 381), (cx + 82, 406),
             (cx - 82, 413)], (150, 178, 238))         # cap brim band
    # Red scarf: a snug wrap with one end hanging down the belly (its
    # streaming tail was drawn behind the body, above).
    polygon([(cx - 78, 512), (cx + 72, 504), (cx + 84, 548),
             (cx - 66, 560)], RED)
    polygon([(cx - 66, 544), (cx + 84, 534), (cx + 84, 548),
             (cx - 66, 560)], RED_D, 0.6)
    line(cx - 52, 512, cx - 46, 554, 9, CREAM, 0.85)
    line(cx + 38, 508, cx + 44, 548, 9, CREAM, 0.85)
    # Hanging scarf end with stripes and fringe.
    polygon([(cx + 30, 552), (cx + 76, 548), (cx + 70, 648),
             (cx + 26, 640)], RED)
    polygon([(cx + 28, 606), (cx + 73, 602), (cx + 71, 626),
             (cx + 27, 630)], CREAM)
    for i in range(4):
        line(cx + 32 + i * 12, 644, cx + 30 + i * 12, 664, 5, RED)
    # The mug of something hot, steam curling into a heart-ish swirl.
    mx, my = cx + 196, 636
    polygon([(mx - 34, my - 30), (mx + 34, my - 30), (mx + 28, my + 36),
             (mx - 28, my + 36)], TEAL)
    ellipse(mx, my - 30, 34, 10, (46, 128, 128))
    ellipse(mx, my - 31, 27, 7, (122, 78, 48))
    arc(mx + 44, my + 2, 20, -math.pi / 2, math.pi / 2, 9, TEAL)
    ellipse(mx, my + 4, 13, 11, CREAM)
    polygon([(mx - 8, my - 2), (mx + 8, my - 2), (mx, my + 12)], RED)
    for dx, ph in ((-20, 0.0), (16, 1.6)):
        pts = [(mx + dx + 8 * math.sin(ph + i * 0.6), my - 46 - i * 10)
               for i in range(5)]
        polyline(pts, 7.5, (240, 247, 255), 0.95)


def props():
    # Alarm clock on the rock: 3 a.m., obviously.
    cx, cy = 862, 884
    ellipse(cx - 34, cy - 40, 15, 15, WARM)
    ellipse(cx + 34, cy - 40, 15, 15, WARM)
    ellipse(cx, cy, 46, 46, RED)
    ellipse(cx, cy, 37, 37, CREAM)
    for a in range(0, 360, 30):
        r0 = 30 if a % 90 else 27
        line(cx + r0 * math.cos(math.radians(a)),
             cy + r0 * math.sin(math.radians(a)),
             cx + 34 * math.cos(math.radians(a)),
             cy + 34 * math.sin(math.radians(a)), 3.5, INK)
    line(cx, cy, cx, cy - 26, 6, INK)                    # minute hand: 12
    line(cx, cy, cx + 20, cy + 4, 7, INK)                # hour hand: ~3
    ellipse(cx, cy, 5, 5, RED_D)
    line(cx - 26, cy + 40, cx - 34, cy + 56, 7, INK)
    line(cx + 26, cy + 40, cx + 34, cy + 56, 7, INK)
    # A thermos and a spare oil can by the penguin's feet.
    polygon([(556, 856), (592, 856), (596, 920), (552, 920)], TEAL)
    polygon([(562, 832), (586, 832), (592, 856), (556, 856)], (46, 128, 128))
    ellipse(574, 888, 13, 11, CREAM)
    polygon([(300, 884), (348, 884), (356, 928), (292, 928)], (150, 96, 52))
    polygon([(348, 884), (386, 858), (396, 868), (356, 900)], (150, 96, 52))
    ellipse(398, 866, 6, 6, WARM)
    arc(324, 884, 20, math.pi, math.tau, 8, (110, 68, 38))


def draw():
    sky_and_sea()
    beams()
    sleepy_boat(168, 772, 0.92, RED_D, (250, 214, 150), flip=1)
    zzz(238, 606, 30)
    island()
    # Golden lamp-light shimmering on the water below the island.
    rng = random.Random(4242)
    for _ in range(26):
        y = rng.uniform(952, 1012)
        x = 452 + rng.gauss(0, 90)
        line(x, y, x + rng.uniform(22, 58), y, 4.5, WARM, 0.35)
    lighthouse()
    crank_wheel()
    penguin()
    sleepy_boat(924, 792, 0.72, (38, 96, 110), (196, 226, 240), flip=-1)
    props()


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            j = ((2 * y) * CW + 2 * x) * 3
            k = j + CW * 3
            for c in range(3):
                out[i + c] = (buf[j + c] + buf[j + 3 + c] +
                              buf[k + c] + buf[k + 3 + c]) // 4
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    pixels = downsample()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".probe")
        with open(probe, "wb") as fh:
            fh.write(b"")
        os.remove(probe)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, pixels)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
