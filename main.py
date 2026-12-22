#!/usr/bin/env python3
"""One Image: A Cat Working the Night Shift at a Convenience Store.

Pure-stdlib deterministic renderer. Draws a bold flat illustration of a
sleepy orange tabby cashier at 3 a.m. -- tiny cap, name tag, one paw on
the scanner, till beeping -- and writes it as a 1024x1024 PNG.

No third-party packages: the PNG encoder below is zlib + struct only.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
INK = (27, 36, 48)          # outlines
WALL = (178, 232, 216)      # mint wall
WALL_D = (150, 214, 196)
FLOOR = (38, 92, 102)
FLOOR_D = (30, 74, 84)
BANNER = (18, 58, 74)
CREAM = (255, 246, 224)
WHITE = (255, 255, 255)
NIGHT = (16, 24, 64)
NIGHT_D = (10, 16, 44)
MOON = (255, 224, 130)
NEON = (255, 92, 168)
NEON_D = (196, 38, 110)
TEAL = (0, 150, 150)
TEAL_D = (0, 112, 118)
ORANGE = (245, 146, 44)
ORANGE_D = (214, 106, 24)
ORANGE_L = (255, 196, 110)
PINK = (255, 150, 160)
RED = (235, 52, 64)
WOOD = (232, 178, 106)
WOOD_D = (198, 140, 74)
SLATE = (52, 64, 84)
SLATE_D = (36, 46, 64)
SCREEN = (178, 255, 214)
YELLOW = (255, 205, 60)
BROWN = (146, 92, 52)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y), int(y + h)):
            self._span(yy, int(x), int(x + w) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, y_lo=None, y_hi=None):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            if y_lo is not None and yy < y_lo:
                continue
            if y_hi is not None and yy > y_hi:
                continue
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.circle(cx, cy, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def thick_line(self, x1, y1, x2, y2, width, color):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], width, color)

    def ellipse_outline(self, cx, cy, rx, ry, width, color,
                        a0=0.0, a1=2 * math.pi):
        steps = max(24, int((rx + ry) * abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def blend_ellipse(self, cx, cy, rx, ry, color, alpha):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            if yy < 0 or yy >= self.h:
                continue
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for xx in range(max(0, int(cx - dx)), min(self.w - 1, int(cx + dx)) + 1):
                i = (yy * self.w + xx) * 3
                for c in range(3):
                    self.px[i + c] = int(self.px[i + c] * (1 - alpha)
                                         + color[c] * alpha)

    def blend_polygon(self, pts, color, alpha):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            if yy < 0 or yy >= self.h:
                continue
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for xx in range(max(0, int(nodes[i])),
                                min(self.w - 1, int(nodes[i + 1])) + 1):
                    j = (yy * self.w + xx) * 3
                    for c in range(3):
                        self.px[j + c] = int(self.px[j + c] * (1 - alpha)
                                             + color[c] * alpha)


# ---------------------------------------------------------------- font
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "$": ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00000", "00100"],
    ":": ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
    " ": ["00000"] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """x, y = top-left. Each glyph is 5x7 cells of `scale` px."""
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    cv.rect(x + col_i * scale, y + row_i * scale,
                            scale, scale, color)
        x += 6 * scale


def draw_text_c(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_width(s, scale) // 2, y, s, scale, color)


# ---------------------------------------------------------------- helpers
def outlined_rrect(cv, x, y, w, h, r, fill, ow=7):
    cv.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    cv.rrect(x, y, w, h, r, fill)


def star(cv, cx, cy, r, color):
    cv.thick_line(cx - r, cy, cx + r, cy, 5, color)
    cv.thick_line(cx, cy - r, cx, cy + r, 5, color)
    cv.circle(cx, cy, 4, color)


def paw_print(cv, cx, cy, s, color):
    cv.ellipse(cx, cy + 8 * s, 15 * s, 12 * s, color)
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        cv.ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8.5 * s, color)


# ---------------------------------------------------------------- scene
def draw():
    cv = Canvas(W, H, WALL)

    # wall stripes + floor
    for x in range(0, W, 128):
        cv.rect(x, 92, 58, 668, WALL_D)
    cv.rect(0, 760, W, 264, FLOOR)
    for i in range(9):  # floor tile perspective lines
        cv.thick_line(512 + (i - 4) * 90, 760, 512 + (i - 4) * 210, 1024,
                      6, FLOOR_D)
    cv.rect(0, 856, W, 7, FLOOR_D)
    cv.rect(0, 952, W, 7, FLOOR_D)
    cv.rect(0, 752, W, 10, INK)

    # ---- top banner
    cv.rect(0, 0, W, 96, BANNER)
    cv.rect(0, 96, W, 8, INK)
    paw_print(cv, 66, 46, 1.15, YELLOW)
    draw_text(cv, 122, 24, "NIGHT MART", 7, CREAM)
    outlined_rrect(cv, 806, 18, 178, 60, 30, RED, ow=5)
    draw_text_c(cv, 895, 31, "24H", 5, WHITE)

    # ---- window (left): night, moon, OPEN neon
    outlined_rrect(cv, 36, 128, 268, 392, 26, NIGHT, ow=9)
    for sx, sy, sr in ((84, 182, 9), (150, 152, 7), (262, 300, 8),
                       (70, 330, 7), (196, 196, 6), (120, 262, 6)):
        star(cv, sx, sy, sr, (255, 240, 180))
    cv.circle(238, 192, 42, MOON)                 # crescent moon
    cv.circle(262, 178, 38, NIGHT)
    # rooftops silhouette
    cv.polygon([(44, 520), (44, 452), (110, 452), (110, 420), (176, 420),
                (176, 466), (238, 466), (238, 438), (296, 438), (296, 520)],
               NIGHT_D)
    for wx, wy in ((66, 478), (132, 448), (200, 488), (258, 472)):
        cv.rect(wx, wy, 16, 20, (255, 214, 110))
    cv.rect(162, 128, 10, 392, INK)               # mullions
    cv.rect(36, 316, 268, 10, INK)
    # OPEN neon sign
    outlined_rrect(cv, 50, 358, 202, 78, 20, (24, 18, 54), ow=6)
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        draw_text_c(cv, 151 + dx, 376 + dy, "OPEN", 6, NEON_D)
    draw_text_c(cv, 151, 376, "OPEN", 6, NEON)

    # ---- snack shelves (right)
    outlined_rrect(cv, 706, 124, 282, 436, 18, (250, 238, 210), ow=9)
    packet_cols = [(235, 72, 84), (255, 170, 40), (70, 170, 240),
                   (120, 210, 90), (170, 110, 240), (255, 110, 170)]
    for row in range(3):
        shelf_y = 252 + row * 138
        for col in range(4):
            px = 726 + col * 64
            colr = packet_cols[(row * 4 + col) % len(packet_cols)]
            if (row + col) % 3 == 2:              # bottle
                cv.rrect(px + 12, shelf_y - 88, 34, 88, 10, colr)
                cv.rect(px + 22, shelf_y - 108, 14, 24, colr)
                cv.rect(px + 20, shelf_y - 116, 18, 12, INK)
                cv.rect(px + 12, shelf_y - 58, 34, 26, WHITE)
                cv.circle(px + 29, shelf_y - 45, 8, colr)
            elif (row + col) % 3 == 1:            # can
                cv.rrect(px + 6, shelf_y - 80, 46, 80, 8, colr)
                cv.ellipse(px + 29, shelf_y - 80, 23, 8, (210, 218, 226))
                cv.rect(px + 6, shelf_y - 52, 46, 20, WHITE)
                cv.circle(px + 29, shelf_y - 42, 7, colr)
            else:                                 # snack packet
                cv.rrect(px + 2, shelf_y - 96, 54, 96, 9, colr)
                cv.rect(px + 2, shelf_y - 96, 54, 14, INK)
                cv.circle(px + 29, shelf_y - 52, 17, WHITE)
                cv.circle(px + 29, shelf_y - 52, 10, YELLOW)
                cv.rect(px + 12, shelf_y - 24, 34, 8, WHITE)
        cv.rect(714, shelf_y, 266, 14, WOOD_D)    # shelf board
        cv.rect(714, shelf_y + 14, 266, 6, INK)
        for col in range(4):                      # price tags
            cv.rrect(736 + col * 64, shelf_y + 24, 34, 18, 4, YELLOW)

    # ---- wall clock: 3:00 sharp
    cv.circle(405, 190, 66, INK)
    cv.circle(405, 190, 57, WHITE)
    for k in range(12):
        a = k * math.pi / 6
        r1 = 44 if k % 3 == 0 else 49
        cv.thick_line(405 + r1 * math.sin(a), 190 - r1 * math.cos(a),
                      405 + 53 * math.sin(a), 190 - 53 * math.cos(a),
                      6 if k % 3 == 0 else 4, INK)
    cv.thick_line(405, 190, 405, 150, 11, INK)    # minute hand up
    cv.thick_line(405, 190, 441, 190, 13, RED)    # hour hand at 3
    cv.circle(405, 190, 9, INK)
    outlined_rrect(cv, 478, 146, 124, 56, 16, CREAM, ow=5)
    draw_text_c(cv, 540, 160, "3 AM", 4, RED)

    # hanging lamps + warm glow
    for lx in (272, 656):
        cv.thick_line(lx, 104, lx, 140, 7, INK)
        cv.polygon([(lx - 46, 182), (lx + 46, 182), (lx + 20, 138),
                    (lx - 20, 138)], TEAL_D)
        cv.ellipse(lx, 184, 46, 10, YELLOW)
    cv.blend_ellipse(470, 470, 430, 380, (255, 236, 170), 0.16)

    # ============================================================ CAT
    # tail curling up on the left, striped
    tail = [(300, 726), (232, 700), (196, 626), (204, 548), (248, 498)]
    cv.polyline(tail, 58, INK)
    cv.polyline(tail, 44, ORANGE)
    for tx, ty in ((214, 660), (202, 586), (222, 526)):
        cv.thick_line(tx - 20, ty + 12, tx + 20, ty - 12, 13, ORANGE_D)
    cv.circle(248, 498, 23, ORANGE)
    cv.thick_line(228, 512, 266, 488, 12, ORANGE_D)

    # body in uniform (behind counter)
    cv.polygon([(318, 760), (330, 612), (392, 566), (556, 566),
                (618, 612), (630, 760)], INK)
    cv.polygon([(332, 760), (342, 620), (398, 580), (550, 580),
                (606, 620), (616, 760)], TEAL)
    cv.ellipse(474, 706, 86, 92, CREAM)           # belly / shirt front
    cv.polygon([(420, 578), (474, 640), (528, 578), (500, 566),
                (474, 596), (448, 566)], WHITE)   # collar
    for by in (664, 706):                          # buttons
        cv.circle(474, by, 8, INK)
    # name tag
    outlined_rrect(cv, 362, 658, 118, 44, 10, WHITE, ow=5)
    draw_text_c(cv, 421, 669, "MOCHI", 3, TEAL_D)

    # ears
    for sgn in (-1, 1):
        ex = 474 + sgn * 148
        cv.polygon([(ex - 78, 392), (ex - sgn * 6, 238), (ex + 88, 360)],
                   INK)
        cv.polygon([(ex - 58, 380), (ex - sgn * 2, 268), (ex + 66, 354)],
                   ORANGE)
        cv.polygon([(ex - 34, 366), (ex + sgn * 2, 296), (ex + 40, 350)],
                   PINK)

    # head
    cv.ellipse(474, 462, 204, 182, INK)
    cv.ellipse(474, 462, 192, 170, ORANGE)
    cv.ellipse(474, 540, 118, 84, ORANGE_L)       # muzzle patch
    # forehead + cheek stripes
    for dx in (-64, 0, 64):
        cv.thick_line(474 + dx, 306, 474 + dx * 0.8, 356, 17, ORANGE_D)
    for sgn in (-1, 1):
        cv.thick_line(474 + sgn * 178, 470, 474 + sgn * 132, 482, 15,
                      ORANGE_D)
        cv.thick_line(474 + sgn * 172, 522, 474 + sgn * 130, 522, 15,
                      ORANGE_D)
    cv.blend_ellipse(356, 540, 42, 24, PINK, 0.55)   # blush
    cv.blend_ellipse(592, 540, 42, 24, PINK, 0.55)

    # sleepy half-open eyes
    for sgn in (-1, 1):
        ex = 474 + sgn * 82
        cv.ellipse(ex, 468, 34, 40, INK)
        cv.circle(ex + 11, 486, 9, WHITE)
        cv.ellipse(ex, 436, 40, 34, ORANGE)       # heavy eyelid
        cv.ellipse_outline(ex, 468, 37, 42, 9, INK,
                           math.pi * 1.08, math.pi * 1.92)
        cv.thick_line(ex - 36, 452, ex + 36, 452, 10, INK)  # lid line
    # nose + mouth
    cv.polygon([(456, 528), (492, 528), (474, 550)], (214, 84, 104))
    cv.ellipse_outline(456, 550, 19, 15, 7, INK, 0.1, math.pi * 0.95)
    cv.ellipse_outline(492, 550, 19, 15, 7, INK, 0.05, math.pi * 0.9)
    # whiskers
    for sgn in (-1, 1):
        for wy, tilt in ((522, -16), (546, 0), (570, 16)):
            cv.thick_line(474 + sgn * 96, wy, 474 + sgn * 196, wy + tilt,
                          6, (120, 84, 60))

    # tiny staff cap between the ears
    cv.ellipse(474, 322, 128, 74, INK, y_hi=322)
    cv.ellipse(474, 322, 117, 65, TEAL, y_hi=322)
    cv.ellipse(474, 326, 150, 26, INK)
    cv.ellipse(474, 322, 150, 24, TEAL_D)
    cv.circle(474, 252, 14, YELLOW)
    paw_print(cv, 474, 292, 0.85, WHITE)

    # sleepy Zzz drifting up
    for zx, zy, zs in ((618, 302, 4), (646, 264, 5), (676, 218, 5)):
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            draw_text(cv, zx + dx, zy + dy, "Z", zs, CREAM)
        draw_text(cv, zx, zy, "Z", zs, TEAL_D)

    # ============================================================ COUNTER
    cv.rrect(64, 706, 896, 54, 16, INK)           # counter top slab
    cv.rrect(72, 712, 880, 42, 13, WOOD)
    cv.rect(96, 754, 832, 196, TEAL_D)            # counter front
    cv.rect(96, 754, 832, 12, INK)
    for px in (150, 640):                          # front panels
        outlined_rrect(cv, px, 792, 220, 118, 14, TEAL, ow=6)
    paw_print(cv, 260, 852, 1.5, CREAM)
    outlined_rrect(cv, 392, 800, 240, 102, 16, CREAM, ow=6)
    draw_text_c(cv, 512, 824, "THANK", 5, TEAL_D)
    draw_text_c(cv, 512, 864, "YOU!", 5, TEAL_D)
    paw_print(cv, 750, 852, 1.5, CREAM)
    cv.rect(96, 938, 832, 14, INK)

    # ---- coffee cup (left paw's best friend)
    for sx in (196, 232):                          # steam
        pts = [(sx + 14 * math.sin(t / 22), 612 - t) for t in range(0, 74, 8)]
        cv.polyline(pts, 8, (150, 190, 200))
    cv.polygon([(168, 640), (262, 640), (250, 724), (180, 724)], INK)
    cv.polygon([(176, 646), (254, 646), (244, 716), (186, 716)], WHITE)
    cv.polygon([(180, 668), (250, 668), (246, 700), (184, 700)], BROWN)
    cv.rrect(162, 622, 106, 22, 9, SLATE)
    paw_print(cv, 215, 684, 0.62, CREAM)

    # left paw resting on the counter by the coffee
    cv.thick_line(348, 648, 300, 700, 62, INK)
    cv.thick_line(348, 648, 300, 700, 48, ORANGE)
    cv.ellipse(296, 706, 46, 30, INK)
    cv.ellipse(296, 704, 40, 25, ORANGE)
    for dx in (-20, 0, 20):
        cv.thick_line(296 + dx, 688, 296 + dx, 704, 6, ORANGE_D)

    # ============================================================ TILL
    # register body + screen
    outlined_rrect(cv, 700, 548, 224, 168, 18, SLATE, ow=8)
    outlined_rrect(cv, 726, 438, 176, 126, 16, SLATE_D, ow=8)
    cv.rrect(742, 454, 144, 94, 10, SCREEN)
    draw_text_c(cv, 814, 468, "BEEP!", 4, TEAL_D)
    draw_text_c(cv, 814, 504, "$3.00", 4, INK)
    cv.rect(786, 564, 56, 20, SLATE_D)            # screen neck
    # keypad
    key_cols = [YELLOW, (120, 210, 90), (255, 110, 170), (70, 170, 240)]
    for r in range(3):
        for c in range(4):
            cv.rrect(722 + c * 48, 592 + r * 38, 38, 28, 7,
                     key_cols[(r + c) % 4])
    # drawer slot
    cv.rect(716, 690, 192, 12, INK)
    cv.rrect(782, 696, 60, 12, 6, YELLOW)
    # endless receipt curling out of the top
    receipt = [(884, 560), (896, 640), (880, 724), (902, 806), (884, 884)]
    cv.polyline(receipt, 52, INK)
    cv.polyline(receipt, 42, WHITE)
    for i in range(9):
        ry = 592 + i * 34
        rx = 890 + (10 if i % 2 else -8)
        cv.thick_line(rx - 13, ry, rx + 13, ry, 6, (170, 180, 190))
    draw_text_c(cv, 888, 852, "$", 3, TEAL_D)

    # ---- scanner + tuna can under the right paw
    # can being scanned
    cv.rrect(548, 626, 108, 94, 10, INK)
    cv.rrect(554, 632, 96, 82, 8, (70, 150, 230))
    cv.ellipse(602, 632, 48, 13, (210, 218, 226))
    cv.ellipse(602, 632, 36, 9, (170, 182, 196))
    # fish on the label
    cv.ellipse(594, 670, 26, 14, WHITE)
    cv.polygon([(616, 670), (638, 655), (638, 685)], WHITE)
    cv.circle(582, 666, 4, INK)
    # barcode facing the scanner
    cv.rect(560, 690, 84, 18, WHITE)
    bx = 564
    for bw in (3, 6, 2, 5, 3, 2, 6, 3, 2, 5):
        cv.rect(bx, 692, bw, 14, INK)
        bx += bw + 3
    # scanner base with red glass
    cv.polygon([(676, 720), (692, 668), (742, 668), (752, 720)], INK)
    cv.polygon([(686, 714), (698, 676), (736, 676), (744, 714)], SLATE)
    cv.polygon([(700, 706), (706, 684), (730, 684), (734, 706)], RED)
    # red beam: scanner -> barcode
    cv.blend_polygon([(706, 692), (660, 682), (660, 714), (706, 704)],
                     RED, 0.45)
    cv.thick_line(704, 696, 662, 700, 7, RED)
    for sx, sy in ((664, 664), (648, 690), (664, 724)):  # beep sparkles
        star(cv, sx, sy, 11, RED)

    # right arm + paw pressing the can down
    cv.thick_line(592, 630, 640, 648, 64, INK)
    cv.thick_line(592, 630, 640, 648, 50, ORANGE)
    cv.ellipse(636, 640, 48, 34, INK)
    cv.ellipse(636, 638, 42, 29, ORANGE)
    for dx in (-22, 0, 22):
        cv.thick_line(636 + dx, 620, 636 + dx, 638, 6, ORANGE_D)

    # paper bag waiting on the left of the counter
    cv.polygon([(96, 720), (104, 636), (176, 636), (184, 720)], INK)
    cv.polygon([(104, 714), (110, 644), (170, 644), (176, 714)],
               (222, 184, 128))
    cv.rect(104, 644, 72, 16, (198, 152, 96))
    paw_print(cv, 140, 686, 0.8, BROWN)

    # frame
    cv.rect(0, 0, W, 10, INK)
    cv.rect(0, H - 10, W, 10, INK)
    cv.rect(0, 0, 10, H, INK)
    cv.rect(W - 10, 0, 10, H, INK)
    return cv


# ---------------------------------------------------------------- PNG out
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)                              # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    cv = draw()
    here = os.path.dirname(os.path.abspath(__file__))
    written = []
    errors = []
    for path in ("/output/entry.png", os.path.join(here, "entry.png")):
        try:
            written.append((path, write_png(cv, path)))
        except OSError as exc:
            # Best-effort per target: in the sandbox the repo dir may be
            # read-only (only /output is writable); locally /output may
            # not exist. Either write succeeding is enough.
            errors.append("%s: %s" % (path, exc))
    if not written:
        raise OSError("could not write entry.png anywhere: "
                      + "; ".join(errors))
    for path, size in written:
        print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
