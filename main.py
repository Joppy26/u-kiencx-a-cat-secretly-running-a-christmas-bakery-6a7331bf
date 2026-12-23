#!/usr/bin/env python3
"""A Cat Secretly Running a Christmas Bakery.

Pure-stdlib deterministic renderer: hand-written PNG (zlib + struct),
2x supersampling, no external assets.
"""
import math
import os
import struct
import zlib
from pathlib import Path

SS = 2
W = H = 1024
# Output-size guard: the bounty entry must stay exactly 1024x1024.
assert (W, H) == (1024, 1024), f"entry must be 1024x1024, got {W}x{H}"
SW = SH = W * SS
buf = bytearray(SW * SH * 3)


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def put(x, y, col):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(col)


def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(SH, y1)):
        i = (y * SW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not (0 <= y < SH):
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(SW, int(cx + dx) + 1)
        i = (y * SW + x0) * 3
        buf[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def ring(cx, cy, r, thick, col):
    cx, cy, r, thick = cx * SS, cy * SS, r * SS, thick * SS
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - thick <= d <= r:
                put(x, y, col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not (0 <= y < SH):
            continue
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[i])), min(SW, int(nodes[i + 1]) + 1)
            j = (y * SW + x0) * 3
            buf[j:j + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def line(x0, y0, x1, y1, thick, col):
    x0, y0, x1, y1, thick = x0 * SS, y0 * SS, x1 * SS, y1 * SS, thick * SS
    pad = thick / 2 + 2
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    for y in range(int(min(y0, y1) - pad), int(max(y0, y1) + pad) + 1):
        for x in range(int(min(x0, x1) - pad), int(max(x0, x1) + pad) + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= thick / 2:
                put(x, y, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def arc(cx, cy, r, a0, a1, thick, col):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, col)
        prev = p


# palette
WALL_T, WALL_B = C("173f3a"), C("3a2418")
WOOD, WOOD_D, WOOD_L = C("8a5527"), C("5d3717"), C("c98d4b")
CREAM, FLOUR = C("fff3d6"), C("fffaf0")
ORANGE, ORANGE_D, ORANGE_L = C("f08c2e"), C("c25e14"), C("ffb35c")
PINK, RED, GREEN, GREEN_D = C("f4a7b9"), C("c62f3b"), C("2e7d46"), C("1c5530")
GOLD, TEAL, DARK = C("f2c14e"), C("2a9d8f"), C("2b1a12")
NIGHT, MOON = C("14264d"), C("ffe9a8")


def background():
    for y in range(SH):
        t = y / SH
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        i = y * SW * 3
        buf[i:i + SW * 3] = bytes(col) * SW
    # warm glow behind the cat
    for r, col in ((430, C("4a3520")), (360, C("5c4023")), (290, C("6e4b26"))):
        circle(535, 540, r, col)


def window():
    # moon window, top left: it is the middle of the night
    rrect(66, 92, 308, 392, 26, WOOD_D)
    rrect(84, 110, 290, 374, 18, NIGHT)
    for x, y, r in ((120, 160, 4), (160, 300, 3), (255, 320, 4), (110, 250, 3),
                    (270, 150, 3), (200, 135, 3), (140, 345, 3)):
        circle(x, y, r, CREAM)
    circle(228, 185, 42, MOON)
    circle(252, 172, 38, NIGHT)  # crescent bite
    # snowy rooftops
    poly([(84, 374), (84, 330), (150, 300), (215, 330), (290, 305), (290, 374)], C("dcecf5"))
    rect(180, 110, 194, 374, WOOD_D)
    rect(84, 232, 290, 246, WOOD_D)
    # hanging sign with a crescent: closed for the night (no lettering)
    line(330, 120, 330, 168, 5, GOLD)
    line(402, 120, 402, 168, 5, GOLD)
    rrect(318, 166, 414, 252, 14, C("6b4423"))
    rrect(328, 176, 404, 242, 10, C("8a5a30"))
    circle(356, 209, 24, MOON)
    circle(370, 200, 21, C("8a5a30"))
    circle(392, 192, 4, CREAM)
    circle(396, 224, 3, CREAM)


def oven():
    # glowing oven, left, loaves baking inside
    rrect(48, 470, 318, 828, 30, C("4a3428"))
    rrect(66, 488, 300, 810, 24, C("5d4232"))
    rrect(96, 540, 270, 730, 60, C("33190a"))
    rrect(110, 554, 256, 716, 50, C("e86a17"))
    rrect(126, 578, 240, 700, 42, C("f79c2e"))
    ellipse(183, 668, 74, 34, C("ffd166"))
    for x in (140, 183, 226):  # loaves silhouetted in the firelight
        ellipse(x, 640, 34, 22, C("a85b1e"))
        line(x - 14, 632, x + 2, 624, 5, C("7c3f10"))
        line(x + 2, 634, x + 16, 626, 5, C("7c3f10"))
    for x, h in ((135, 60), (183, 84), (231, 58)):  # flames
        poly([(x - 16, 712), (x, 712 - h), (x + 16, 712)], C("ffdf6b"))
    rect(96, 742, 270, 758, DARK)
    circle(183, 512, 13, GOLD)
    line(183, 512, 192, 503, 5, DARK)
    # stovepipe
    rect(150, 408, 216, 478, C("3c2a20"))


def shelf():
    # right shelf: jars, gingerbread house, candy canes
    rect(742, 430, 986, 448, WOOD_D)
    rect(742, 430, 986, 438, WOOD_L)
    for x, col, h in ((782, RED, 74), (846, TEAL, 92), (912, GOLD, 66)):
        rrect(x - 26, 430 - h, x + 26, 430, 12, C("e8f2f2"))
        rrect(x - 26, 430 - h + 26, x + 26, 430, 12, col)
        rect(x - 28, 430 - h - 12, x + 28, 430 - h + 4, WOOD_D)
        for dx, dy in ((-12, -18), (10, -34), (0, -52)):
            circle(x + dx, 430 + dy, 7, CREAM)
    # tiny gingerbread house on the shelf
    rect(940, 372, 984, 430, C("9c5a24"))
    poly([(932, 374), (962, 338), (992, 374)], C("7c4416"))
    line(934, 372, 962, 340, 7, FLOUR)
    line(990, 372, 962, 340, 7, FLOUR)
    rrect(953, 398, 971, 430, 8, C("5d3717"))
    circle(962, 386, 6, GOLD)


def garland_and_wreath():
    # swagged garland with bulbs across the top
    for seg in range(3):
        x0 = 30 + seg * 330
        for i in range(41):
            t = i / 40
            x = x0 + t * 330
            y = 34 + math.sin(t * math.pi) * 74
            circle(x, y, 17, GREEN_D if i % 2 else GREEN)
        for i in range(1, 8):
            t = i / 8
            x = x0 + t * 330
            y = 34 + math.sin(t * math.pi) * 74
            col = (RED, GOLD, TEAL, PINK)[(i + seg) % 4]
            circle(x, y + 20, 13, col)
            circle(x - 4, y + 15, 4, CREAM)
    # wreath, top right
    cx, cy = 876, 238
    for i in range(26):
        a = i / 26 * 2 * math.pi
        circle(cx + 82 * math.cos(a), cy + 82 * math.sin(a), 27, GREEN if i % 2 else GREEN_D)
    for i in range(10):
        a = i / 10 * 2 * math.pi + 0.3
        circle(cx + 82 * math.cos(a), cy + 82 * math.sin(a), 10, RED if i % 2 else GOLD)
    # bow
    poly([(cx, cy + 92), (cx - 46, cy + 66), (cx - 40, cy + 118)], RED)
    poly([(cx, cy + 92), (cx + 46, cy + 66), (cx + 40, cy + 118)], RED)
    circle(cx, cy + 92, 14, C("9e2230"))


def cat():
    cx = 540
    # tail curling out behind the counter, striped, tip up
    arc(742, 800, 96, -40, 150, 44, ORANGE)
    arc(742, 800, 96, -40, 8, 44, ORANGE_D)
    circle(812, 724, 26, ORANGE_L)
    # body
    ellipse(cx, 772, 238, 212, ORANGE)
    ellipse(cx, 800, 238, 190, ORANGE)
    # apron
    poly([(cx - 128, 640), (cx + 128, 640), (cx + 168, 880), (cx - 168, 880)], CREAM)
    poly([(cx - 128, 640), (cx + 128, 640), (cx + 140, 720), (cx - 140, 720)], C("ffe9c4"))
    line(cx - 128, 648, cx - 158, 598, 15, CREAM)   # short shoulder straps
    line(cx + 128, 648, cx + 158, 598, 15, CREAM)
    rrect(cx - 62, 760, cx + 62, 848, 16, C("ffe9c4"))  # pocket
    # candy cane in the pocket
    line(cx + 26, 800, cx + 44, 724, 17, FLOUR)
    for t in (0.15, 0.4, 0.65, 0.9):
        x = cx + 26 + 18 * t
        y = 800 - 76 * t
        line(x - 8, y + 5, x + 8, y - 5, 8, RED)
    arc(cx + 30, 722, 20, 180, 360, 17, FLOUR)
    arc(cx + 30, 722, 20, 215, 265, 8, RED)
    # red neckerchief
    poly([(cx - 92, 612), (cx + 92, 612), (cx, 700)], RED)
    circle(cx, 618, 20, C("9e2230"))
    # ears
    poly([(cx - 168, 420), (cx - 196, 268), (cx - 62, 340)], ORANGE)
    poly([(cx + 168, 420), (cx + 196, 268), (cx + 62, 340)], ORANGE)
    poly([(cx - 156, 396), (cx - 174, 302), (cx - 88, 348)], PINK)
    poly([(cx + 156, 396), (cx + 174, 302), (cx + 88, 348)], PINK)
    # head
    circle(cx, 472, 186, ORANGE)
    ellipse(cx, 520, 150, 118, ORANGE_L)
    # forehead stripes
    for dx in (-64, 0, 64):
        line(cx + dx, 312, cx + dx * 0.8, 366, 17, ORANGE_D)
    for s in (-1, 1):  # cheek stripes
        line(cx + s * 168, 486, cx + s * 124, 500, 13, ORANGE_D)
        line(cx + s * 162, 532, cx + s * 120, 538, 13, ORANGE_D)
    # baker hat, slightly tilted, flour-dusted
    for dx, dy, r in ((-96, 300, 66), (-34, 268, 78), (38, 262, 82), (104, 296, 64), (0, 300, 84)):
        circle(cx + dx, dy, r, FLOUR)
    rrect(cx - 138, 318, cx + 142, 384, 26, FLOUR)
    rect(cx - 138, 356, cx + 142, 384, C("e8dcc4"))
    circle(cx - 70, 292, 10, C("f3e3bd"))
    circle(cx + 58, 276, 8, C("f3e3bd"))
    # caught-in-the-act face: wide eyes straight at the viewer
    for s in (-1, 1):
        ellipse(cx + s * 74, 478, 47, 56, FLOUR)
        ellipse(cx + s * 70, 486, 27, 36, C("2f7d4f"))
        ellipse(cx + s * 70, 488, 14, 27, DARK)
        circle(cx + s * 62, 468, 9, FLOUR)
        arc(cx + s * 74, 424, 44, 205, 335, 11, ORANGE_D)  # raised brows
    # muzzle, nose, small round "oops" mouth
    ellipse(cx, 566, 76, 52, CREAM)
    poly([(cx - 20, 540), (cx + 20, 540), (cx, 564)], C("e56b8c"))
    ellipse(cx, 596, 17, 21, C("7c2d3e"))
    ellipse(cx, 604, 10, 9, PINK)
    for s in (-1, 1):  # whiskers, one dusted with flour
        for dy, tilt in ((-8, -16), (10, 0), (28, 16)):
            line(cx + s * 58, 562 + dy, cx + s * 196, 562 + dy + tilt, 5,
                 FLOUR if (s < 0 and dy == 10) else C("fff8ea"))
    # faint flour smudges on the cheeks
    ellipse(cx - 132, 512, 20, 11, C("ffd9a8"))
    ellipse(cx + 128, 430, 16, 10, C("ffd9a8"))


def arms_and_tools():
    cx = 540
    # left arm down to the rolling pin on the dough
    line(cx - 190, 700, 356, 812, 76, ORANGE)
    line(cx - 190, 700, 356, 812, 76, ORANGE)
    for t in (0.35, 0.6):
        x = cx - 190 + (356 - (cx - 190)) * t
        y = 700 + 112 * t
        line(x - 16, y - 26, x + 20, y + 24, 13, ORANGE_D)
    # right arm raised, holding a tray of cookies up high
    line(cx + 196, 690, 788, 600, 76, ORANGE)
    for t in (0.4, 0.65):
        x = cx + 196 + (788 - (cx + 196)) * t
        y = 690 - 90 * t
        line(x - 24, y - 14, x + 18, y + 26, 13, ORANGE_D)
    # tray
    ellipse(830, 566, 138, 34, C("b9c4cc"))
    ellipse(830, 556, 138, 34, C("e3ebef"))
    for dx, dy in ((-78, -6), (-26, -16), (30, -14), (82, -4), (2, 4), (-54, 8), (58, 8)):
        circle(830 + dx, 548 + dy, 27, C("c98a45"))
        circle(830 + dx, 544 + dy, 24, C("e0a55c"))
        for ox, oy in ((-9, -6), (8, -2), (-2, 9), (11, 8)):
            circle(830 + dx + ox, 544 + dy + oy, 4, C("5d3717"))
    # paw gripping the tray edge
    ellipse(772, 592, 44, 34, ORANGE_L)
    for dx in (-22, 0, 22):
        line(772 + dx, 574, 772 + dx, 596, 6, ORANGE_D)
    # steam wisps off the fresh cookies: soft S-curves, not letter shapes
    for x in (776, 836, 892):
        prev = None
        for i in range(25):
            t = i / 24
            p = (x + math.sin(t * math.pi * 2.2) * 9, 502 - t * 46)
            if prev:
                line(prev[0], prev[1], p[0], p[1], 6, C("e8dcc2"))
            prev = p


def counter():
    # counter top and front
    poly([(0, 826), (1024, 826), (1024, 1024), (0, 1024)], WOOD)
    poly([(0, 800), (1024, 800), (1024, 856), (0, 856)], WOOD_L)
    rect(0, 846, 1024, 858, WOOD_D)
    for x in (128, 384, 640, 896):
        rrect(x - 96, 884, x + 96, 992, 14, C("7a4a20"))
        rrect(x - 80, 898, x + 80, 978, 10, WOOD)
    # flour dusted all over the counter
    for x, y, rx in ((180, 830, 118), (430, 840, 150), (700, 828, 126), (920, 842, 98)):
        ellipse(x, y, rx, 12, C("f3e6c8"))
    ellipse(430, 832, 104, 9, C("fbf0d4"))
    # paw prints tracked through the flour: the giveaway
    for x, y, s in ((150, 836, 1), (238, 848, -1), (640, 842, 1), (728, 852, -1), (900, 834, 1)):
        ellipse(x, y, 15, 11, C("e9d9bd"))
        for dx in (-16, -6, 5, 15):
            ellipse(x + dx, y - 13, 5, 7, C("e9d9bd"))
    # rolled-out dough with a star cut, under the rolling pin
    ellipse(360, 824, 168, 30, C("f6ddae"))
    ellipse(360, 818, 168, 28, C("ffe9bf"))
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 30 if i % 2 == 0 else 13
        star.append((452 + r * math.cos(a), 816 + r * math.sin(a) * 0.55))
    poly(star, WOOD_L)
    # rolling pin, paw still on it
    rrect(212, 764, 508, 816, 26, C("d9a35f"))
    rect(212, 764, 508, 782, C("ecc084"))
    rrect(168, 778, 218, 802, 12, WOOD_D)
    rrect(502, 778, 552, 802, 12, WOOD_D)
    ellipse(340, 776, 52, 36, ORANGE_L)  # the caught paw
    for dx in (-30, -10, 10, 30):
        line(340 + dx, 752, 340 + dx, 782, 7, ORANGE_D)
    ellipse(340, 748, 34, 12, FLOUR)
    # mixing bowl, eggs, flour sack on the counter
    poly([(84, 800), (216, 800), (192, 856), (108, 856)], TEAL)
    ellipse(150, 800, 66, 15, C("57c4b8"))
    ellipse(150, 796, 52, 11, CREAM)
    line(176, 792, 232, 726, 13, WOOD_D)  # spoon
    ellipse(240, 718, 17, 23, WOOD_L)
    for x in (596, 640):
        ellipse(x, 828, 20, 15, FLOUR)
        ellipse(x, 824, 19, 13, C("fff3d6"))
    # gingerbread person cooling at the right end
    gx, gy = 946, 792
    circle(gx, gy - 34, 17, C("a85b1e"))
    line(gx, gy - 18, gx, gy + 26, 30, C("a85b1e"))
    line(gx - 30, gy - 6, gx + 30, gy - 6, 15, C("a85b1e"))
    line(gx, gy + 22, gx - 20, gy + 52, 15, C("a85b1e"))
    line(gx, gy + 22, gx + 20, gy + 52, 15, C("a85b1e"))
    circle(gx - 6, gy - 38, 3, FLOUR)
    circle(gx + 6, gy - 38, 3, FLOUR)
    arc(gx, gy - 32, 8, 20, 160, 4, FLOUR)
    for dy in (-6, 8, 20):
        circle(gx, gy + dy, 4, RED)
    # holly sprig on the counter front
    for dx, dy in ((-24, 0), (0, -12), (24, 0)):
        ellipse(512 + dx, 922 + dy, 26, 12, GREEN)
    for dx, dy in ((-10, 10), (10, 10), (0, 20)):
        circle(512 + dx, 922 + dy, 9, RED)


def sparkles():
    for x, y, r in ((452, 168, 13), (700, 150, 11), (96, 440, 10), (962, 512, 12), (660, 330, 9)):
        poly([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y), (x + r * 0.28, y + r * 0.28),
              (x, y + r), (x - r * 0.28, y + r * 0.28), (x - r, y), (x - r * 0.28, y - r * 0.28)], GOLD)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    scan = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def main():
    background()
    window()
    oven()
    shelf()
    garland_and_wreath()
    cat()
    arms_and_tools()
    counter()
    sparkles()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    write_png(out_dir / "entry.png", downsample())
    print(f"wrote {out_dir / 'entry.png'}")


if __name__ == "__main__":
    main()
