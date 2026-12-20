#!/usr/bin/env python3
"""Draw a dramatically guilty cat beside a knocked-over coffee mug.

Pure standard library. Renders at 2x and box-downsamples to a deterministic
1024x1024 PNG so edges stay smooth without any imaging dependency.
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersampling factor
W = H = 1024
IW, IH = W * S, H * S

INK = (58, 36, 28)
WALL_TOP = (250, 231, 190)
WALL_BOT = (243, 205, 150)
TABLE = (150, 94, 58)
TABLE_DARK = (116, 68, 40)
TABLE_LINE = (128, 78, 46)
ORANGE = (238, 145, 62)
ORANGE_DARK = (205, 105, 38)
CREAM = (255, 238, 205)
PINK = (244, 150, 155)
RED = (205, 52, 52)
RED_DARK = (158, 34, 40)
COFFEE = (92, 52, 30)
COFFEE_LIGHT = (140, 88, 50)
WHITE = (255, 252, 245)
SWEAT = (110, 190, 230)

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


class Canvas:
    def __init__(self):
        self.px = bytearray(IW * IH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= IH:
            return
        x0 = max(0, x0)
        x1 = min(IW - 1, x1)
        if x1 < x0:
            return
        row = y * IW * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * S), int((y + h) * S)):
            self._span(yy, int(x * S), int((x + w) * S) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = ((yy / S) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * S), int((cx + dx) * S), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i] * S), int(nodes[i + 1] * S), color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        pts = []
        n = 48
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, width=7):
        self.ellipse(cx, cy, rx + width, ry + width, INK)
        self.ellipse(cx, cy, rx, ry, fill)

    def text(self, msg, cx, y, scale, color):
        cw = 6 * scale
        x = cx - (len(msg) * cw - scale) / 2
        for ch in msg:
            glyph = FONT[ch]
            for r, row in enumerate(glyph):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.rect(x + c * scale, y + r * scale, scale, scale, color)
            x += cw


def draw():
    c = Canvas()
    # wall gradient + table
    for y in range(0, 716, 4):
        t = y / 716
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        c.rect(0, y, W, 4, col)
    c.rect(0, 716, W, H - 716, TABLE)
    c.rect(0, 716, W, 14, TABLE_DARK)
    for y in (790, 872, 954):
        c.rect(0, y, W, 5, TABLE_LINE)
    for x in range(60, W, 190):
        c.line(x, 730, x - 40, 1024, 4, TABLE_LINE)

    # framed picture, slightly crooked, on the wall
    c.poly([(58, 92), (268, 66), (282, 238), (72, 264)], INK)
    c.poly([(72, 104), (256, 82), (268, 226), (84, 248)], (190, 222, 226))
    c.circle(150, 150, 34, (250, 205, 90))
    c.poly([(84, 248), (160, 176), (220, 248)], (110, 170, 120))
    c.poly([(160, 248), (224, 186), (268, 226), (268, 248)], (86, 145, 102))

    # coffee spill first, so the cat and mug sit in it
    for cx, cy, rx, ry in [(700, 812, 250, 58), (560, 848, 190, 48),
                           (820, 862, 170, 44), (430, 884, 130, 34),
                           (660, 780, 150, 34)]:
        c.ellipse(cx, cy, rx, ry, COFFEE)
    c.ellipse(640, 824, 150, 26, COFFEE_LIGHT)
    c.ellipse(790, 852, 90, 16, COFFEE_LIGHT)
    for cx, cy, r in [(372, 838, 15), (330, 884, 10), (958, 796, 13),
                      (908, 902, 16), (492, 770, 9), (300, 790, 8)]:
        c.circle(cx, cy, r, COFFEE)

    # tail curling around the right side, tip in the spill
    c.polyline([(590, 830), (700, 884), (820, 884), (896, 830)], 54, INK)
    c.polyline([(590, 830), (700, 884), (820, 884), (896, 830)], 40, ORANGE)
    for x, y in [(700, 884), (780, 878), (850, 852)]:
        c.line(x - 8, y - 18, x + 6, y + 18, 13, ORANGE_DARK)

    # body
    c.outlined_ellipse(415, 738, 228, 196, ORANGE, 8)
    c.ellipse(415, 782, 128, 128, CREAM)
    # feet
    c.outlined_ellipse(282, 916, 88, 42, ORANGE, 7)
    c.outlined_ellipse(552, 916, 88, 42, ORANGE, 7)
    for fx in (282, 552):
        for dx in (-38, 0, 38):
            c.line(fx + dx, 892, fx + dx, 916, 6, INK)

    # flattened guilty ears, tips drooping sideways and down
    c.poly([(286, 296), (96, 392), (176, 516), (262, 476)], INK)
    c.poly([(544, 296), (734, 392), (654, 516), (568, 476)], INK)
    c.poly([(272, 316), (128, 396), (188, 490), (254, 456)], ORANGE)
    c.poly([(558, 316), (702, 396), (642, 490), (576, 456)], ORANGE)
    c.poly([(248, 348), (166, 400), (202, 456)], PINK)
    c.poly([(582, 348), (664, 400), (628, 456)], PINK)

    # head
    c.outlined_ellipse(415, 462, 252, 212, ORANGE, 8)
    c.ellipse(415, 560, 150, 96, CREAM)
    # forehead and cheek stripes
    for x in (345, 415, 485):
        c.line(x, 268, x, 330, 17, ORANGE_DARK)
    for sx, sy, ex, ey in [(196, 470, 258, 486), (200, 540, 262, 536),
                           (634, 470, 572, 486), (630, 540, 568, 536)]:
        c.line(sx, sy, ex, ey, 15, ORANGE_DARK)

    # huge guilty eyes, pupils slid up and away from the mug
    for ex in (322, 508):
        c.outlined_ellipse(ex, 452, 66, 82, WHITE, 7)
        c.circle(ex - 30, 414, 21, INK)
        c.circle(ex - 37, 406, 7, WHITE)
    # raised worried brows
    c.arc(322, 372, 62, 34, 200, 335, 11, INK)
    c.arc(508, 372, 62, 34, 205, 340, 11, INK)
    # nose and wobbly mouth
    c.poly([(388, 528), (442, 528), (415, 556)], INK)
    c.poly([(394, 531), (436, 531), (415, 551)], PINK)
    wave = [(352 + i * 14, 592 + (10 if i % 2 else -6)) for i in range(10)]
    c.polyline(wave, 8, INK)
    # drooping whiskers
    for sx, sy, ex, ey in [(300, 540, 168, 566), (300, 572, 180, 622),
                           (530, 540, 662, 566), (530, 572, 650, 622)]:
        c.line(sx, sy, ex, ey, 6, INK)
    # blush
    c.ellipse(238, 566, 42, 20, PINK)
    c.ellipse(592, 566, 42, 20, PINK)
    # nervous sweat drops flying off
    for sx, sy in [(150, 300), (688, 286), (716, 352)]:
        c.poly([(sx, sy - 34), (sx - 17, sy + 12), (sx + 17, sy + 12)], INK)
        c.poly([(sx, sy - 26), (sx - 12, sy + 8), (sx + 12, sy + 8)], SWEAT)
        c.circle(sx, sy + 10, 13, SWEAT)

    # raised surrender arms and paws, drawn over the head's edge
    c.line(258, 706, 146, 536, 76, INK)
    c.line(258, 706, 146, 536, 60, ORANGE)
    c.line(576, 700, 692, 528, 76, INK)
    c.line(576, 700, 692, 528, 60, ORANGE)
    for px, py in [(134, 502), (704, 494)]:
        c.outlined_ellipse(px, py, 58, 64, CREAM, 7)
        c.ellipse(px, py + 20, 25, 19, PINK)
        for dx, dy in [(-36, -24), (-13, -38), (13, -38), (36, -24)]:
            c.ellipse(px + dx, py + dy, 11, 14, PINK)

    # foreground spill spreading toward the viewer, with paw prints in it
    c.ellipse(716, 884, 268, 62, COFFEE)
    c.ellipse(560, 916, 180, 42, COFFEE)
    c.ellipse(690, 876, 150, 24, COFFEE_LIGHT)
    for px, py in [(612, 892), (700, 916), (792, 890)]:
        c.ellipse(px, py, 20, 14, (66, 36, 20))
        for dx in (-22, -8, 8, 22):
            c.circle(px + dx, py - 20, 7, (66, 36, 20))
    # coffee still pouring from the mug's mouth into the puddle
    c.poly([(724, 742), (756, 752), (700, 848), (648, 836)], COFFEE)

    # knocked-over mug on its side, mouth toward the cat
    c.arc(912, 704, 62, 58, -95, 105, 30, INK)
    c.arc(912, 704, 62, 58, -95, 105, 17, RED)
    c.poly([(742, 642), (922, 668), (922, 778), (742, 808)], INK)
    c.poly([(750, 652), (914, 677), (914, 769), (750, 796)], RED)
    c.poly([(750, 704), (914, 722), (914, 748), (750, 736)], WHITE)
    c.ellipse(746, 725, 34, 84, INK)
    c.ellipse(746, 725, 25, 74, (250, 240, 225))
    c.ellipse(746, 725, 17, 60, COFFEE)
    c.ellipse(740, 700, 8, 26, COFFEE_LIGHT)
    # impact ticks where the mug just landed
    for x1, y1, x2, y2 in [(700, 612, 676, 584), (760, 600, 752, 564),
                           (966, 612, 990, 584)]:
        c.line(x1, y1, x2, y2, 9, INK)

    # speech bubble with the alibi
    c.poly([(548, 176), (624, 244), (680, 166)], INK)
    c.poly([(554, 168), (622, 232), (672, 160)], WHITE)
    c.rect(396, 30, 600, 152, INK)
    c.rect(404, 38, 584, 136, WHITE)
    c.text("IT WAS ALREADY", 696, 58, 6, INK)
    c.text("LIKE THAT.", 696, 112, 6, RED_DARK)
    return c


def png_bytes(canvas):
    raw = bytearray()
    px = canvas.px
    for y in range(H):
        raw.append(0)
        top = (2 * y) * IW * 3
        bot = (2 * y + 1) * IW * 3
        for x in range(W):
            i = top + 6 * x
            j = bot + 6 * x
            for ch in range(3):
                raw.append((px[i + ch] + px[i + 3 + ch] +
                            px[j + ch] + px[j + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(draw())
    if os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
