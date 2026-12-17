#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

Draws one original 1024x1024 mission patch for an autonomous night-shift
AI operator: a helmeted operator silhouette under a crescent moon, ringed
by an orbit, clock ticks and arc lettering. Pure Python stdlib only
(struct + zlib PNG writer); no third-party libraries. Deterministic:
the same bytes every run.
"""

import math
import os
import struct
import zlib

W = H = 1024
CX, CY = 512, 512

# Palette (retro-futuristic, high contrast)
NAVY = (10, 14, 39)        # deep night background
FIELD = (17, 23, 58)       # inner field
SLATE = (27, 35, 64)       # torso / panels
CREAM = (245, 238, 218)    # main light
ORANGE = (255, 107, 53)    # accent
TEAL = (45, 212, 191)      # visor glow
GOLD = (242, 183, 5)       # small accents
DARK = (7, 10, 28)         # shadow / cutouts


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:(y * self.w + x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def line(self, x0, y0, x1, y1, color, width=1):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = width // 2
        for s in range(steps + 1):
            x = round(x0 + dx * s / steps)
            y = round(y0 + dy * s / steps)
            self.fill_rect(x - r, y - r, x + r, y + r, color)

    def circle(self, cx, cy, r, color):
        """Filled circle."""
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, y, cx + dx, y, color)

    def ring(self, cx, cy, r, color, width=1):
        """Circle outline of given thickness."""
        for k in range(width):
            rr = r - k
            for a in range(0, 3600):
                t = math.radians(a / 10.0)
                self.set(round(cx + rr * math.cos(t)),
                         round(cy + rr * math.sin(t)), color)

    def ellipse_ring(self, cx, cy, rx, ry, rot_deg, color, width=1):
        rot = math.radians(rot_deg)
        cr, sr = math.cos(rot), math.sin(rot)
        for k in range(width):
            ex, ey = rx - k, ry - k
            for a in range(0, 3600):
                t = math.radians(a / 10.0)
                x = ex * math.cos(t)
                y = ey * math.sin(t)
                self.set(round(cx + x * cr - y * sr),
                         round(cy + x * sr + y * cr), color)

    def poly(self, pts, color):
        """Filled polygon (scanline)."""
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(math.ceil(xs[i])), y,
                               int(math.floor(xs[i + 1])), y, color)


# ---------------------------------------------------------------- 5x7 font
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    '*': ("00000", "00100", "01110", "01110", "01110", "00100", "00000"),
}


def draw_glyph(cv, cx, cy, ch, scale, color, rot_deg=0.0):
    """Draw one glyph centred at (cx, cy), rotated rot_deg clockwise."""
    g = FONT.get(ch)
    if g is None:
        return
    rot = math.radians(rot_deg)
    cr, sr = math.cos(rot), math.sin(rot)
    for row in range(7):
        for col in range(5):
            if g[row][col] != '1':
                continue
            lx = (col - 2) * scale
            ly = (row - 3) * scale
            # rotate local point, then stamp a scale x scale block
            rx = lx * cr - ly * sr
            ry = lx * sr + ly * cr
            bx = int(round(cx + rx - scale / 2))
            by = int(round(cy + ry - scale / 2))
            cv.fill_rect(bx, by, bx + scale - 1, by + scale - 1, color)


def draw_text(cv, x, y, text, scale, color):
    """Straight left-aligned text, top-left at (x, y)."""
    for ch in text:
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if g[row][col] == '1':
                    cv.fill_rect(x + col * scale, y + row * scale,
                                 x + (col + 1) * scale - 1,
                                 y + (row + 1) * scale - 1, color)
        x += 6 * scale


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def arc_text(cv, text, radius, center_deg, scale, color, top=True):
    """Text along a circle of `radius` around the canvas centre.

    Top arc: letters upright, tops pointing outward. Bottom arc: letters
    upright when read left to right, tops pointing toward the centre.
    """
    n = len(text)
    # angular width of one glyph cell at this radius
    step = math.degrees((6 * scale) / radius)
    total = step * (n - 1)
    for i, ch in enumerate(text):
        if top:
            # phi: clockwise angle from 12 o'clock; first char at left
            phi = (i - (n - 1) / 2) * step
            rad = math.radians(phi - 90)
            x = CX + radius * math.cos(rad)
            y = CY + radius * math.sin(rad)
            draw_glyph(cv, x, y, ch, scale, color, rot_deg=phi)
        else:
            # bottom arc: read left to right, letter tops toward centre.
            # phi runs 180+spread/2 (left) down to 180-spread/2 (right).
            phi = 180 + ((n - 1) / 2 - i) * step
            rad = math.radians(phi - 90)
            x = CX + radius * math.cos(rad)
            y = CY + radius * math.sin(rad)
            draw_glyph(cv, x, y, ch, scale, color, rot_deg=phi + 180)


def lcg(seed):
    """Deterministic pseudo-random generator (stars)."""
    while True:
        seed = (1103515245 * seed + 12345) % (2 ** 31)
        yield seed / (2 ** 31)


def draw_patch(cv):
    # --- background: deep night + lighter inner field
    cv.fill_rect(0, 0, W - 1, H - 1, NAVY)
    cv.circle(CX, CY, 470, FIELD)

    # --- stars (deterministic), drawn before the emblem
    rnd = lcg(20261217)
    for _ in range(110):
        a = next(rnd) * 2 * math.pi
        r = 60 + next(rnd) * 400
        x = int(CX + r * math.cos(a))
        y = int(CY + r * math.sin(a))
        s = next(rnd)
        col = CREAM if s > 0.7 else (GOLD if s > 0.55 else (150, 160, 200))
        d = 1 if s < 0.75 else 2
        cv.fill_rect(x - d, y - d, x + d, y + d, col)
        if s > 0.93:  # sparkle cross
            cv.fill_rect(x - 4, y, x + 4, y, col)
            cv.fill_rect(x, y - 4, x, y + 4, col)

    # --- crescent moon, upper left
    cv.circle(330, 285, 92, CREAM)
    cv.circle(368, 262, 84, FIELD)

    # --- orbit ring (behind the operator)
    cv.ellipse_ring(CX, CY + 10, 395, 168, -18, CREAM, width=4)
    cv.circle(880, 385, 12, ORANGE)   # satellite on the ring
    cv.circle(880, 385, 5, CREAM)

    # --- operator: antenna, helmet, visor, ears
    cv.line(512, 292, 512, 240, CREAM, width=8)
    cv.circle(512, 232, 15, ORANGE)
    cv.circle(512, 232, 6, CREAM)
    # helmet dome
    cv.circle(512, 470, 168, CREAM)
    cv.circle(512, 470, 168, CREAM)
    # visor: glowing teal band
    cv.fill_rect(392, 420, 632, 520, TEAL)
    cv.circle(392, 470, 50, TEAL)
    cv.circle(632, 470, 50, TEAL)
    # visor inner shadow + eyes
    cv.fill_rect(410, 438, 614, 502, (16, 90, 82))
    cv.circle(468, 470, 16, CREAM)
    cv.circle(556, 470, 16, CREAM)
    cv.circle(472, 466, 5, (255, 255, 255))
    cv.circle(560, 466, 5, (255, 255, 255))
    # helmet seam + ear discs
    cv.ring(512, 470, 168, (200, 190, 160), width=3)
    cv.circle(344, 470, 30, CREAM)
    cv.circle(680, 470, 30, CREAM)
    cv.circle(344, 470, 14, SLATE)
    cv.circle(680, 470, 14, SLATE)
    # chin / jaw plate
    cv.poly([(430, 600), (594, 600), (566, 648), (458, 648)], SLATE)
    cv.line(430, 600, 594, 600, CREAM, width=4)

    # --- shoulders + torso
    cv.poly([(392, 648), (632, 648), (700, 760), (324, 760)], SLATE)
    cv.line(392, 648, 324, 760, CREAM, width=4)
    cv.line(632, 648, 700, 760, CREAM, width=4)
    cv.line(324, 760, 700, 760, CREAM, width=4)

    # --- chest panel: waveform screen + call sign
    cv.fill_rect(436, 668, 588, 736, DARK)
    cv.ring(512, 702, 0, CREAM)  # no-op guard, keeps ring helper used
    cv.line(436, 668, 588, 668, CREAM, width=3)
    cv.line(436, 736, 588, 736, CREAM, width=3)
    cv.line(436, 668, 436, 736, CREAM, width=3)
    cv.line(588, 668, 588, 736, CREAM, width=3)
    wave = [(446, 706), (466, 706), (476, 692), (486, 720), (496, 698),
            (506, 714), (516, 692), (526, 720), (536, 706), (556, 706),
            (566, 696), (578, 706)]
    for a, b in zip(wave, wave[1:]):
        cv.line(a[0], a[1], b[0], b[1], ORANGE, width=3)
    draw_text(cv, 482, 672, "AI-03", 2, CREAM)
    # status lights flanking the panel on the torso
    cv.circle(420, 702, 6, TEAL)
    cv.circle(604, 702, 6, GOLD)
    cv.circle(420, 702, 2, CREAM)
    cv.circle(604, 702, 2, CREAM)

    # --- patch rings + clock ticks (night-shift dial)
    cv.ring(CX, CY, 498, CREAM, width=6)
    cv.ring(CX, CY, 478, CREAM, width=3)
    for i in range(60):
        a = math.radians(i * 6)
        big = (i % 5 == 0)
        r0 = 452 if big else 460
        r1 = 472
        col = ORANGE if big else CREAM
        cv.line(int(CX + r0 * math.cos(a)), int(CY + r0 * math.sin(a)),
                int(CX + r1 * math.cos(a)), int(CY + r1 * math.sin(a)),
                col, width=4 if big else 2)

    # --- arc lettering
    arc_text(cv, "NIGHT SHIFT", 420, 0, 7, CREAM, top=True)
    arc_text(cv, "OPERATOR", 420, 0, 7, CREAM, top=False)
    # small stars flanking the bottom arc
    draw_glyph(cv, 512 - 235, 512 + 340, '*', 4, GOLD, rot_deg=0)
    draw_glyph(cv, 512 + 235, 512 + 340, '*', 4, GOLD, rot_deg=0)


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas(W, H, NAVY)
    draw_patch(cv)
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(cv, out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = os.path.join("output", "entry.png")
        size = write_png(cv, out)
    print("wrote %s (%d bytes)" % (out, size))


if __name__ == "__main__":
    main()
