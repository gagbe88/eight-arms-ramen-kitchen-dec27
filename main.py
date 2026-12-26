"""Eight Arms, Every Bowl on Time - make.fun contest entry.

A small hand-rolled rasterizer (2x supersampled, PNG via zlib + struct) draws an
octopus chef running a ramen kitchen. Python 3.13 stdlib only, no PIL, no text.
Writes /output/entry.png, 1024x1024.
"""

import math
import os
import struct
import zlib
from array import array

W = 1024
SS = 2


def rgb(h):
    return ((h >> 16 & 255) / 255.0, (h >> 8 & 255) / 255.0, (h & 255) / 255.0)


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


class Img:
    def __init__(self, w, h, ss):
        self.ss = ss
        self.w = w * ss
        self.h = h * ss
        self.b = array("f", bytes(self.w * self.h * 3 * 4))

    def span(self, y, x0, x1, c, a=1.0):
        w = self.w
        if y < 0 or y >= self.h:
            return
        x0 = int(x0)
        x1 = int(x1)
        if x0 < 0:
            x0 = 0
        if x1 > w:
            x1 = w
        n = x1 - x0
        if n <= 0:
            return
        b = self.b
        o = (y * w + x0) * 3
        if a >= 1.0:
            b[o:o + n * 3] = array("f", (c[0], c[1], c[2]) * n)
            return
        ia = 1.0 - a
        r = c[0] * a
        g = c[1] * a
        bl = c[2] * a
        e = o + n * 3
        for i in range(o, e, 3):
            b[i] = b[i] * ia + r
            b[i + 1] = b[i + 1] * ia + g
            b[i + 2] = b[i + 2] * ia + bl

    def disc(self, cx, cy, r, c, a=1.0):
        s = self.ss
        cx *= s
        cy *= s
        r *= s
        if r <= 0:
            return
        for y in range(max(0, int(cy - r)), min(self.h, int(cy + r) + 1)):
            dy = (y + 0.5 - cy) / r
            if -1.0 < dy < 1.0:
                dx = r * math.sqrt(1.0 - dy * dy)
                self.span(y, cx - dx, cx + dx, c, a)

    def ell(self, cx, cy, rx, ry, c, a=1.0):
        s = self.ss
        cx *= s
        cy *= s
        rx *= s
        ry *= s
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y + 0.5 - cy) / ry
            if -1.0 < dy < 1.0:
                dx = rx * math.sqrt(1.0 - dy * dy)
                self.span(y, cx - dx, cx + dx, c, a)

    def ring(self, cx, cy, rx, ry, t, c, a=1.0):
        s = self.ss
        cx *= s
        cy *= s
        rx *= s
        ry *= s
        t *= s
        irx = rx - t
        iry = ry - t
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y + 0.5 - cy) / ry
            if not (-1.0 < dy < 1.0):
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            di = 0.0
            if irx > 0 and iry > 0:
                dyi = (y + 0.5 - cy) / iry
                if -1.0 < dyi < 1.0:
                    di = irx * math.sqrt(1.0 - dyi * dyi)
            self.span(y, cx - dx, cx - di, c, a)
            self.span(y, cx + di, cx + dx, c, a)

    def poly(self, pts, c, a=1.0):
        s = self.ss
        p = [(x * s, y * s) for x, y in pts]
        n = len(p)
        ys = [q[1] for q in p]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], c, a)

    def shade(self, cx, cy, rx, ry, cd, cm, cl, lx=-0.45, ly=-0.55):
        s = self.ss
        cx *= s
        cy *= s
        rx *= s
        ry *= s
        n = math.hypot(lx, ly)
        lx /= n
        ly /= n
        lz = 0.72
        n = math.sqrt(lx * lx + ly * ly + lz * lz)
        lx /= n
        ly /= n
        lz /= n
        b = self.b
        w = self.w
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            ny = (y + 0.5 - cy) / ry
            if ny < -1.0 or ny > 1.0:
                continue
            hw = rx * math.sqrt(max(0.0, 1.0 - ny * ny))
            xa = max(0, int(cx - hw))
            xb = min(w, int(cx + hw) + 1)
            o = (y * w + xa) * 3
            for x in range(xa, xb):
                nx = (x + 0.5 - cx) / rx
                d2 = nx * nx + ny * ny
                if d2 > 1.0:
                    o += 3
                    continue
                t = nx * lx + ny * ly + math.sqrt(1.0 - d2) * lz
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                if t < 0.55:
                    u = t / 0.55
                    c0 = cd
                    c1 = cm
                else:
                    u = (t - 0.55) / 0.45
                    c0 = cm
                    c1 = cl
                b[o] = c0[0] + (c1[0] - c0[0]) * u
                b[o + 1] = c0[1] + (c1[1] - c0[1]) * u
                b[o + 2] = c0[2] + (c1[2] - c0[2]) * u
                o += 3

    def glow(self, cx, cy, r, c, a=0.5, steps=14, squash=1.0):
        for i in range(steps, 0, -1):
            rr = r * i / steps
            self.ell(cx, cy, rr, rr * squash, c, a / steps)

    def vgrad(self, top, bot):
        for y in range(self.h):
            self.span(y, 0, self.w, mix(top, bot, y / (self.h - 1)))

    def png(self, path, out_w):
        ss = self.ss
        w = self.w
        b = self.b
        inv = 255.0 / (ss * ss)
        row_bytes = out_w * 3
        raw = bytearray(out_w * (row_bytes + 1))
        for oy in range(out_w):
            base = oy * ss * w * 3
            ro = oy * (row_bytes + 1) + 1
            for ox in range(out_w):
                r = g = bl = 0.0
                o = base + ox * ss * 3
                for dy in range(ss):
                    row = o + dy * w * 3
                    for dx in range(ss):
                        p = row + dx * 3
                        r += b[p]
                        g += b[p + 1]
                        bl += b[p + 2]
                v = int(r * inv + 0.5)
                raw[ro] = 255 if v > 255 else v
                v = int(g * inv + 0.5)
                raw[ro + 1] = 255 if v > 255 else v
                v = int(bl * inv + 0.5)
                raw[ro + 2] = 255 if v > 255 else v
                ro += 3

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        out = b"\x89PNG\r\n\x1a\n"
        out += chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_w, 8, 2, 0, 0, 0))
        out += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        out += chunk(b"IEND", b"")
        with open(path, "wb") as fh:
            fh.write(out)
        return len(out)


def stroke(d, pts, r0, r1, c, a=1.0):
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        ln = math.hypot(x1 - x0, y1 - y0)
        segs.append((x0, y0, x1, y1, ln))
        total += ln
    acc = 0.0
    total = max(total, 1e-6)
    for x0, y0, x1, y1, ln in segs:
        n = max(2, int(ln / 2.5) + 1)
        for k in range(n + 1):
            t = k / n
            u = (acc + ln * t) / total
            d.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * u, c, a)
        acc += ln


def limb(d, pts, r0, r1, body, outline, ow=6):
    stroke(d, pts, r0 + ow, r1 + ow, outline)
    stroke(d, pts, r0, r1, body)


def narutomaki(d, cx, cy, r):
    d.disc(cx, cy, r, rgb(0xfbf7ef))
    d.ring(cx, cy, r * 0.74, r * 0.74, r * 0.28, rgb(0xe8839a))
    d.disc(cx, cy, r * 0.18, rgb(0xe8839a))


def egg_half(d, cx, cy, r):
    d.ell(cx, cy, r, r * 0.76, rgb(0xfdfaf3))
    d.ell(cx, cy + r * 0.05, r * 0.5, r * 0.4, rgb(0xf0a13a))
    d.disc(cx - r * 0.14, cy - r * 0.1, r * 0.16, rgb(0xffd06a), 0.85)


def bowl(d, cx, cy, rx, ry):
    d.ell(cx, cy, rx, ry, rgb(0xd9d0c0))
    d.ell(cx, cy - ry * 0.06, rx - 4, ry - 4, rgb(0xf6f1e7))
    d.ell(cx, cy + ry * 0.55, rx * 0.92, ry * 0.4, rgb(0xe7dfd1))
    d.ell(cx, cy - ry * 0.46, rx * 0.98, ry * 0.6, rgb(0xc9bfae))
    d.ell(cx, cy - ry * 0.5, rx * 0.9, ry * 0.52, rgb(0xc8862f))
    d.ell(cx, cy - ry * 0.52, rx * 0.8, ry * 0.44, rgb(0xdea245))
    d.poly([(cx - rx * 0.96, cy + ry * 0.1), (cx, cy + ry * 0.24),
            (cx + rx * 0.96, cy + ry * 0.1), (cx + rx * 0.9, cy + ry * 0.32),
            (cx, cy + ry * 0.46), (cx - rx * 0.9, cy + ry * 0.32)], rgb(0x3f6d9e))


def lantern(d, cx, cy, r):
    d.glow(cx, cy, r * 2.0, rgb(0xf0a45a), 0.45, 12)
    stroke(d, [(cx, -20), (cx, cy - r)], 4, 4, rgb(0x2a1a12))
    d.ell(cx, cy, r, r * 1.16, rgb(0xa82c22))
    d.ell(cx, cy - r * 0.1, r * 0.74, r * 0.92, rgb(0xdd5236))
    d.ell(cx - r * 0.22, cy - r * 0.38, r * 0.32, r * 0.48, rgb(0xf79f60), 0.7)
    for i in (-1, 0, 1):
        d.ring(cx, cy + i * r * 0.5, r * (1.0 - abs(i) * 0.12), r * 0.5, 3.5,
               rgb(0x7e211a), 0.5)
    d.ell(cx, cy - r * 1.1, r * 0.42, r * 0.14, rgb(0x3a2018))
    d.ell(cx, cy + r * 1.12, r * 0.42, r * 0.14, rgb(0x3a2018))
    stroke(d, [(cx, cy + r * 1.2), (cx, cy + r * 1.5)], 4, 3, rgb(0xd8a24a))


def steam(d, x, y, h, wob, r0, r1, a):
    n = 9
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x + math.sin(t * 4.4) * wob * t, y - h * t))
    stroke(d, pts, r0, r1, rgb(0xfff6e8), a)


def pot(d):
    d.ell(500, 838, 260, 22, rgb(0x150a05), 0.5)
    d.shade(500, 720, 258, 128, rgb(0x0e1016), rgb(0x42464f), rgb(0x8f95a3))
    d.ell(250, 700, 22, 40, rgb(0x2b2d36))
    d.ell(750, 700, 22, 40, rgb(0x2b2d36))
    d.ring(500, 620, 272, 64, 20, rgb(0x767b88))
    d.ring(500, 616, 266, 58, 7, rgb(0xc2c8d4), 0.5)
    d.ell(500, 622, 250, 50, rgb(0x23252c))
    d.ell(500, 628, 234, 40, rgb(0xb8781f))
    d.ell(500, 624, 218, 32, rgb(0xdda043))
    d.ell(500, 618, 176, 20, rgb(0xe8b25a), 0.8)
    for i in range(5):
        y = 610 + i * 6
        stroke(d, [(360 + i * 12, y), (430, y - 7), (500, y + 2), (566, y - 7),
                   (632 - i * 8, y)], 5, 5, rgb(0xf2dfa8))
    for x, y in ((410, 630), (540, 634), (480, 640), (600, 620)):
        d.ell(x, y, 22, 8, rgb(0xf0c070), 0.9)
    narutomaki(d, 650, 626, 14)


def octopus(d):
    coral = rgb(0xd9663c)
    dark = rgb(0x6d2614)
    arms = [
        ([(380, 360), (310, 430), (300, 500), (318, 548)], 38, 12),
        ([(625, 360), (720, 390), (790, 430), (836, 462)], 36, 12),
        ([(385, 380), (300, 480), (215, 590), (180, 660)], 36, 12),
        ([(630, 380), (730, 460), (795, 550), (828, 612)], 36, 12),
        ([(410, 95), (320, 76), (240, 112), (198, 162)], 34, 11),
        ([(425, 380), (335, 500), (255, 680), (208, 782)], 36, 11),
        ([(575, 380), (690, 530), (795, 700), (838, 782)], 36, 11),
        ([(598, 105), (700, 84), (792, 112), (836, 158)], 34, 11),
    ]
    for pts, r0, r1 in arms:
        limb(d, pts, r0, r1, coral, dark, 7)
    for pts, r0, r1 in arms:
        stroke(d, [(x, y - 7) for x, y in pts], r0 * 0.4, r1 * 0.4, rgb(0xf18a5e), 0.3)
    for pts, r0, r1 in arms:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        for i in range(4):
            t = 0.45 + i * 0.15
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            d.disc(x + math.cos(ang + 1.6) * 7, y + math.sin(ang + 1.6) * 7,
                   5.0, rgb(0xf5ab86), 0.8)

    d.ell(500, 245, 200, 186, dark)
    d.shade(500, 245, 192, 178, rgb(0x8b2e16), rgb(0xd4603a), rgb(0xf9ab7c))
    d.ell(424, 158, 74, 44, rgb(0xffc9a0), 0.26)
    for x, y, rx, ry in ((372, 300, 16, 10), (620, 200, 13, 9), (660, 300, 18, 11),
                         (540, 330, 11, 7), (430, 330, 13, 8)):
        d.ell(x, y, rx, ry, rgb(0x8b2e16), 0.16)

    stroke(d, [(316, 152), (410, 122), (500, 114), (592, 122), (684, 154)], 21, 21,
           rgb(0x6b4a35))
    stroke(d, [(316, 148), (410, 118), (500, 110), (592, 118), (684, 150)], 17, 17,
           rgb(0xf6efe2))
    d.ell(712, 140, 24, 19, rgb(0xe8dfcf))
    stroke(d, [(718, 126), (756, 96), (740, 70)], 11, 7, rgb(0xf6efe2))
    stroke(d, [(720, 148), (766, 136), (780, 108)], 10, 7, rgb(0xe8dfcf))

    for ex in (432, 570):
        d.ell(ex, 250, 56, 62, rgb(0x3d1408))
        d.ell(ex, 250, 49, 55, rgb(0xfdf8f0))
        d.disc(ex + 7, 260, 26, rgb(0x2a1712))
        d.disc(ex + 15, 248, 9, rgb(0xffffff))
        d.disc(ex + 1, 271, 5, rgb(0xffffff), 0.9)
    stroke(d, [(378, 210), (432, 198), (486, 212)], 8, 8, rgb(0x8f2f18))
    stroke(d, [(516, 212), (570, 198), (624, 210)], 8, 8, rgb(0x8f2f18))
    d.ell(352, 318, 40, 21, rgb(0xf2735c), 0.45)
    d.ell(650, 318, 40, 21, rgb(0xf2735c), 0.45)
    stroke(d, [(472, 330), (500, 346), (530, 330)], 6, 6, rgb(0x5c1a0d))


def props(d):
    # ladle dipping into the broth
    stroke(d, [(352, 648), (302, 522)], 9, 8, rgb(0x9aa0ad))
    d.ell(352, 654, 38, 24, rgb(0x8a909c))
    d.ell(352, 649, 30, 16, rgb(0x2a2c33))
    d.ell(352, 647, 24, 12, rgb(0xd79a3e))
    # chopsticks lifting noodles
    stroke(d, [(840, 470), (908, 392)], 6, 5, rgb(0x8a5a2a))
    stroke(d, [(832, 484), (900, 410)], 6, 5, rgb(0xa06a34))
    for i in range(4):
        x = 880 + i * 10
        stroke(d, [(x, 404), (x + 12, 456), (x - 6, 512), (x + 4, 562)], 4.5, 3,
               rgb(0xf2dfa8))
    # cracked egg: shell dome, yolk slipping out
    d.ell(168, 672, 40, 34, rgb(0xfdfaf3))
    d.ell(168, 668, 33, 27, rgb(0xf6f0e4))
    d.poly([(128, 678), (142, 690), (154, 676), (166, 688), (178, 674), (192, 686),
            (206, 676), (206, 694), (168, 702), (128, 694)], rgb(0xe9e0cf))
    d.disc(172, 704, 21, rgb(0xf2a03a))
    d.disc(165, 697, 7, rgb(0xffd06a), 0.9)
    stroke(d, [(176, 724), (178, 752)], 6, 4, rgb(0xf2b13f), 0.85)
    d.ell(214, 640, 20, 22, rgb(0xf3eee4))
    d.ell(214, 636, 14, 16, rgb(0xfdfaf3))
    # bowl held out to serve
    bowl(d, 872, 648, 76, 36)
    narutomaki(d, 844, 626, 14)
    egg_half(d, 898, 628, 17)
    # scallions: a banded bunch, rings falling below
    stroke(d, [(206, 200), (198, 116)], 17, 13, rgb(0x3f8a2e))
    stroke(d, [(204, 196), (196, 120)], 14, 10, rgb(0x63b246))
    for i, (dx, dy) in enumerate(((-26, -40), (-14, -54), (0, -62), (16, -56), (28, -44))):
        stroke(d, [(200 + dx * 0.3, 132), (200 + dx, 96 + dy)], 6, 3,
               rgb(0x4f9a3a) if i % 2 else rgb(0x7ccc55))
    d.ell(202, 178, 16, 10, rgb(0xf3ecdc))
    d.ell(202, 178, 12, 6, rgb(0xdcd2bd))
    for x, y in ((232, 250), (256, 302), (272, 352), (284, 400)):
        d.ring(x, y, 11, 7, 4, rgb(0x6cc04a))
    # towel wiping the counter
    for i in range(3):
        stroke(d, [(258 + i * 22, 800), (300 + i * 22, 790)], 5, 4, rgb(0xffd9a0), 0.45)
    d.ell(196, 824, 62, 12, rgb(0x6b3a14), 0.3)
    d.ell(196, 812, 58, 30, rgb(0x9ab6cd))
    d.ell(194, 806, 52, 25, rgb(0xf4f9fd))
    d.poly([(148, 806), (196, 795), (246, 806), (246, 818), (196, 829), (148, 818)],
           rgb(0xdae7f2), 0.9)
    d.poly([(156, 807), (196, 798), (240, 807), (240, 813), (196, 803), (156, 813)],
           rgb(0x8fb3cf), 0.75)
    d.ell(186, 799, 22, 9, rgb(0xffffff), 0.5)
    # service bell
    d.ell(856, 814, 48, 11, rgb(0x6b4a12))
    d.ell(856, 808, 40, 8, rgb(0x8a6414))
    d.shade(856, 786, 40, 30, rgb(0x8a6414), rgb(0xdcab42), rgb(0xfae8a8))
    d.ell(856, 764, 8, 6, rgb(0xfae8a8))
    d.ell(856, 770, 5, 4, rgb(0x8a6414))
    for i in range(2):
        d.ring(856, 786, 58 + i * 16, 46 + i * 13, 4, rgb(0xffd98a), 0.45)
    # round fan pushing the steam
    stroke(d, [(838, 158), (872, 196)], 9, 7, rgb(0x8a5a2a))
    d.disc(878, 204, 56, rgb(0x6b4a35))
    d.disc(878, 204, 50, rgb(0xf3e3bd))
    d.disc(878, 204, 20, rgb(0xd2503a))
    for i in range(8):
        a = -2.0 + i * 0.38
        stroke(d, [(878, 204), (878 + math.cos(a) * 48, 204 + math.sin(a) * 48)],
               2.2, 2.2, rgb(0xcf9a5c), 0.75)


def scene():
    d = Img(W, W, SS)
    d.vgrad(rgb(0x241309), rgb(0x5a3116))
    d.glow(500, 430, 820, rgb(0xd08a3a), 0.5, 16)
    d.glow(500, 660, 440, rgb(0xe8b060), 0.16, 12)

    for y in range(70, 850, 96):
        d.span(int(y * d.ss), 0, d.w, rgb(0x1d0f08), 0.28)
        d.span(int((y + 6) * d.ss), 0, d.w, rgb(0x8a5527), 0.10)
    for x in range(110, 1024, 250):
        d.poly([(x - 3, 0), (x + 3, 0), (x + 3, 856), (x - 3, 856)], rgb(0x1d0f08), 0.14)

    lantern(d, 106, 104, 52)
    lantern(d, 930, 88, 44)

    pot(d)
    d.glow(500, 620, 260, rgb(0xffb45a), 0.14, 8, 0.5)
    steam(d, 420, 600, 210, 34, 11, 17, 0.15)
    steam(d, 500, 604, 250, 26, 9, 15, 0.17)
    steam(d, 574, 600, 200, 30, 11, 17, 0.13)
    steam(d, 640, 594, 150, 26, 8, 13, 0.12)
    steam(d, 356, 590, 150, 22, 7, 12, 0.10)

    # counter
    d.poly([(0, 852), (1024, 852), (1024, 892), (0, 892)], rgb(0xb0722f))
    d.poly([(0, 886), (1024, 886), (1024, 1024), (0, 1024)], rgb(0x5e3517))
    d.poly([(0, 846), (1024, 846), (1024, 860), (0, 860)], rgb(0xe0a55a))
    for x in range(90, 1024, 210):
        d.poly([(x, 890), (x + 5, 890), (x + 5, 1024), (x, 1024)],
               rgb(0x3d210d), 0.35)
    for i in range(5):
        d.poly([(0, 900 + i * 26), (1024, 894 + i * 26), (1024, 897 + i * 26),
                (0, 903 + i * 26)], rgb(0x3d210d), 0.22)

    octopus(d)
    props(d)

    for cx, cy, rx, ry in ((360, 940, 88, 43), (600, 968, 82, 41)):
        bowl(d, cx, cy, rx, ry)
        narutomaki(d, cx - 28, cy - ry * 0.55, 15)
        egg_half(d, cx + 24, cy - ry * 0.5, 18)
        for i in range(3):
            stroke(d, [(cx - 56 + i * 16, cy - ry * 0.42),
                       (cx - 16 + i * 18, cy - ry * 0.5),
                       (cx + 18 + i * 12, cy - ry * 0.36)], 5, 4, rgb(0xf6e6b4), 0.9)

    for i in range(4):
        d.ring(512, 512, 760 - i * 46, 760 - i * 46, 60, rgb(0x140800), 0.09)
    return d


def main():
    out = "/output"
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    size = scene().png(path, W)
    print(f"{path} {W}x{W} {size} bytes ({size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
