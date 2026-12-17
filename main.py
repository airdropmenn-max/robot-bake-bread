#!/usr/bin/env python3
"""Friendly robot proudly presenting a hilariously lopsided sourdough loaf.

Deterministic, stdlib-only renderer. Draws at 2x and box-downsamples to a
1024x1024 PNG so edges, gradients and lettering stay smooth at 300 px.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        ia = 255 - alpha
        for k in range(i, i + n * 3, 3):
            buf[k] = (col[0] * alpha + buf[k] * ia) // 255
            buf[k + 1] = (col[1] * alpha + buf[k + 1] * ia) // 255
            buf[k + 2] = (col[2] * alpha + buf[k + 2] * ia) // 255


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col, alpha)


def poly(pts, col, alpha=255):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col, alpha)


def chaikin(pts, iters=2):
    for _ in range(iters):
        out = []
        for i in range(len(pts)):
            a = pts[i]; b = pts[(i + 1) % len(pts)]
            out.append((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25))
            out.append((a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))
        pts = out
    return pts


def line(x1, y1, x2, y2, w, col, alpha=255):
    d = max(abs(x2 - x1), abs(y2 - y1), 1)
    steps = int(d / max(2.0, w * 0.32)) + 1
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col, alpha)


def path(pts, w, col, alpha=255):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, col, alpha=255):
    pts = []
    n = 48
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    path(pts, w, col, alpha)


def rot(pts, cx, cy, deg):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa,
             cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


class RNG:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7fffffff
        return self.s / 0x7fffffff


# ---------------------------------------------------------------- palette
CREAM, PEACH, WALL_LO = C("fff3d6"), C("ffd9a8"), C("f7b98a")
TEAL, TEAL_D, MINT, MINT_L = C("1f7a7d"), C("14555e"), C("7fd1c0"), C("c8f2e4")
CORAL, RED, GOLD, GOLD_D = C("ff7a5c"), C("d94f3d"), C("e8a33d"), C("a85f1c")
BREAD, BREAD_L, CRUST = C("e09a3e"), C("f6c46b"), C("9c5518")
INK, WHITE, FLOUR = C("263238"), C("ffffff"), C("fffaf0")
WOOD, WOOD_D = C("b5763c"), C("7d4c22")

rng = RNG(20261217)


def flour_patch(cx, cy, r, alpha=235):
    """Jagged fibrous flour splat (not a cloud): spiky star polygon."""
    pts = []
    n = 14
    for i in range(n * 2):
        a = math.pi * i / n
        rr = r * (0.68 + 0.34 * rng.next()) if i % 2 else r * (0.88 + 0.24 * rng.next())
        pts.append((cx + rr * math.cos(a) * 1.25, cy + rr * math.sin(a) * 0.62))
    poly(pts, FLOUR, alpha)
    for _ in range(9):
        a = rng.next() * 6.283; d = r * (0.7 + rng.next() * 0.9)
        ellipse(cx + d * math.cos(a) * 1.3, cy + d * math.sin(a) * 0.6,
                2.5 + rng.next() * 3.5, 2 + rng.next() * 2.5, FLOUR, 200)


def steam(cx, cy, hgt, phase):
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((cx + math.sin(t * 5.2 + phase) * 16 * (0.4 + t),
                    cy - hgt * t))
    path(pts, 13, WHITE, 95)
    path(pts, 6, WHITE, 130)


# ---------------------------------------------------------------- backdrop
def backdrop():
    top, mid, bot = C("fff0cf"), C("ffd7a3"), C("f9bd8b")
    for y in range(0, 742 * S):
        t = y / (742 * S)
        col = mix(top, mid, t * 1.6) if t < 0.625 else mix(mid, bot, (t - .625) / .375)
        span(y, 0, W - 1, col)
    # soft radial warmth behind the hero
    for r in range(560, 60, -72):
        ellipse(500, 430, r, r * 0.82, C("fff8e2"), 30)
    # backsplash tiles
    for x in range(0, 1025, 128):
        rect(x, 300, 3, 442, C("e8a877"), 90)
    for y in range(300, 743, 110):
        rect(0, y, 1024, 3, C("e8a877"), 90)
    # floor: warm planks in perspective
    for y in range(742 * S, H):
        t = (y / S - 742) / 282
        span(y, 0, W - 1, mix(C("c97e4e"), C("9a5830"), t))
    for i, x in enumerate(range(-260, 1300, 190)):
        line(512 + (x - 512) * 0.42, 742, x, 1024, 5, C("7d4423"), 160)
    for y, wdt in ((782, 4), (838, 5), (908, 6), (992, 7)):
        rect(0, y, 1024, wdt, C("7d4423"), 140)
    rect(0, 736, 1024, 10, C("a8663a"))


def sign():
    # hanging wooden plaque, top-left, chunky readable lettering
    line(96, 0, 122, 58, 7, WOOD_D)
    line(348, 0, 326, 58, 7, WOOD_D)
    rrect(34, 54, 382, 124, 26, WOOD_D)
    rrect(44, 64, 362, 104, 20, C("d99a55"))
    rrect(44, 64, 362, 38, 20, C("eab06c"), 160)
    for x in (70, 380):
        ellipse(x, 116, 9, 9, WOOD_D)
        ellipse(x - 3, 113, 3.5, 3.5, C("e8c08a"))
    # stroke letters F R E S H !
    letters = {
        'F': [[(0, 0), (0, 1)], [(0, 0), (.78, 0)], [(0, .48), (.62, .48)]],
        'R': [[(0, 0), (0, 1)], [(0, 0), (.55, 0), (.78, .2), (.72, .42), (.5, .52), (0, .52)],
              [(.45, .52), (.8, 1)]],
        'E': [[(.75, 0), (0, 0), (0, 1), (.78, 1)], [(0, .5), (.6, .5)]],
        'S': [[(.78, .12), (.45, 0), (.12, .14), (.18, .38), (.55, .52), (.82, .66),
               (.72, .9), (.38, 1), (.05, .86)]],
        'H': [[(0, 0), (0, 1)], [(.8, 0), (.8, 1)], [(0, .5), (.8, .5)]],
        '!': [[(.4, 0), (.4, .68)]],
    }
    word = "FRESH!"
    lw, lh, gap, x0, y0 = 42, 70, 11, 82, 82
    for i, ch in enumerate(word):
        ox = x0 + i * (lw + gap)
        for stroke in letters[ch]:
            pts = [(ox + px * lw, y0 + py * lh) for px, py in stroke]
            path([(x + 3, y + 4) for x, y in pts], 15, WOOD_D)
            path(pts, 15, C("fff6df"))
        if ch == '!':
            ellipse(ox + .4 * lw, y0 + lh * .94, 8.5, 8.5, WOOD_D)
            ellipse(ox + .4 * lw - 2, y0 + lh * .94 - 3, 8.5, 8.5, C("fff6df"))


def shelf_and_jars():
    rect(742, 212, 252, 16, WOOD)
    rect(742, 224, 252, 6, WOOD_D)
    for x, col, hgt in ((772, C("f2b04e"), 74), (838, C("e2725b"), 58),
                        (900, C("8fc7a5"), 82), (958, C("f6d8a8"), 52)):
        rrect(x - 24, 212 - hgt, 48, hgt, 10, col)
        rrect(x - 24, 212 - hgt, 16, hgt, 8, WHITE, 70)
        rect(x - 27, 204 - hgt, 54, 13, WOOD_D)
    # little potted herb
    poly([(640, 212), (652, 168), (692, 168), (704, 212)], CORAL)
    for a in range(-60, 61, 24):
        ex = 672 + 34 * math.sin(math.radians(a))
        ey = 168 - 42 * math.cos(math.radians(a))
        line(672, 172, ex, ey, 7, C("4d9a5f"))
        ellipse(ex, ey, 11, 7, C("67b877"))


def oven():
    ellipse(852, 812, 168, 26, C("5e3317"), 110)          # floor shadow
    rrect(716, 500, 272, 302, 26, TEAL_D)
    rrect(716, 500, 272, 302, 26, TEAL, 0)
    rrect(728, 512, 248, 278, 20, TEAL)
    rrect(728, 512, 248, 60, 20, C("2b9296"), 150)
    # glowing window with a second little loaf silhouette inside
    rrect(752, 606, 200, 132, 18, C("3a2415"))
    for i in range(9):
        rrect(760 + i * 3, 614 + i * 3, 184 - i * 6, 116 - i * 6, 14,
              mix(C("ff9a2e"), C("ffd23e"), i / 8))
    ellipse(852, 706, 66, 34, C("8a4a16"))
    ellipse(852, 696, 58, 28, C("b96f24"))
    arc(820, 694, 26, 12, 200, 330, 6, C("ffd9a0"))
    arc(872, 690, 22, 10, 200, 330, 6, C("ffd9a0"))
    rect(752, 606, 200, 14, C("ffffff"), 70)
    # handle + knobs + timer dial
    rrect(748, 580, 208, 15, 7, C("cfd8dc"))
    rrect(748, 580, 208, 6, 3, WHITE, 170)
    for x in (770, 822, 930):
        ellipse(x, 548, 17, 17, C("eceff1"))
        ellipse(x, 548, 12, 12, C("90a4ae"))
        line(x, 548, x + 8, 539, 5, INK)
    ellipse(878, 548, 26, 26, WHITE)
    ellipse(878, 548, 26, 26, C("000000"), 0)
    arc(878, 548, 21, 21, -90, 60, 7, CORAL)
    line(878, 548, 878, 530, 5, INK)
    line(878, 548, 892, 556, 5, INK)
    ellipse(878, 548, 4.5, 4.5, INK)
    for x in (752, 952):
        rect(x, 796, 22, 26, TEAL_D)


def counter():
    ellipse(178, 846, 190, 24, C("5e3317"), 110)
    rrect(28, 648, 312, 196, 18, C("a8663a"))
    rrect(28, 648, 312, 30, 14, C("c98a52"))
    for x in (66, 168, 268):
        rrect(x, 700, 62, 104, 10, C("96582e"))
        ellipse(x + 31, 752, 6, 6, GOLD)
    # mixing bowl with dough
    ellipse(150, 640, 96, 20, C("7d4c22"), 90)
    poly(chaikin([(58, 596), (242, 596), (222, 656), (78, 656)], 1), CORAL)
    poly(chaikin([(58, 596), (120, 596), (104, 656), (78, 656)], 1), C("ff9a7d"))
    ellipse(150, 596, 92, 21, C("c94f38"))
    ellipse(150, 592, 80, 18, C("f3dfba"))                # dough
    ellipse(118, 584, 34, 14, C("f9ecd2"))
    ellipse(188, 588, 26, 11, C("ecd3a8"))
    # wooden spoon resting in bowl
    line(196, 584, 252, 500, 13, WOOD)
    ellipse(258, 492, 17, 23, C("d99a55"))
    ellipse(258, 492, 10, 15, C("b5763c"))
    flour_patch(292, 676, 26, 190)
    # rolling pin leaning against the counter front, silhouetted on the brown
    line(96, 842, 224, 700, 34, C("8a5a30"))
    line(92, 838, 220, 696, 30, C("e3b47c"))
    line(100, 826, 216, 700, 11, C("f6dcb0"))
    line(74, 862, 96, 838, 16, WOOD_D)
    line(220, 698, 242, 674, 16, WOOD_D)
    ellipse(72, 864, 10, 10, WOOD_D)
    ellipse(244, 672, 10, 10, WOOD_D)
    flour_patch(150, 776, 22, 205)
    # flour sack on the floor between robot and oven, fully visible
    ellipse(648, 866, 62, 14, C("5e3317"), 110)
    poly(chaikin([(596, 862), (602, 758), (630, 730), (672, 738), (690, 862)], 2),
         C("e8dcc2"))
    poly(chaikin([(630, 730), (672, 738), (680, 786), (634, 782)], 1), C("d8c8a6"))
    ellipse(650, 736, 36, 14, FLOUR)
    flour_patch(650, 742, 24, 220)
    arc(646, 812, 25, 25, 0, 360, 5, C("b59a6a"))
    line(626, 812, 666, 812, 5, C("b59a6a"))


# ---------------------------------------------------------------- the loaf
def loaf_and_tray():
    # steam first (behind loaf top edge reads fine either way)
    steam(664, 216, 112, 0.4)
    steam(756, 196, 136, 2.2)
    steam(842, 238, 100, 4.1)
    # tray
    ellipse(752, 436, 206, 32, C("78909c"))
    ellipse(752, 428, 206, 32, C("cfd8dc"))
    ellipse(752, 426, 185, 25, C("eceff1"))
    ellipse(752, 430, 185, 23, C("b0bec5"), 120)
    # hilariously lopsided loaf: giant left dome, collapsed drooping right tail
    raw = [(574, 424), (562, 348), (592, 272), (656, 224), (736, 212),
           (808, 240), (852, 292), (890, 322), (940, 348), (968, 396),
           (956, 452), (916, 478), (876, 452), (820, 438), (660, 440),
           (596, 436)]
    body = chaikin(raw, 3)
    ellipse(752, 438, 196, 24, C("7a4a20"), 130)           # loaf contact shadow
    poly([(x, y + 10) for x, y in body], CRUST)            # crust base shadow
    poly(body, BREAD)
    # baked gradient: layered inset domes, light from upper-left
    for i in range(7):
        t = i / 6
        cx, cy = 748 - 84 * t, 356 - 62 * t
        pts = [(cx + (x - 752) * (1 - .34 * t), cy + (y - 356) * (1 - .40 * t))
               for x, y in body]
        poly(pts, mix(BREAD, BREAD_L, t * .85), 120)
    # toasted patches
    ellipse(646, 296, 70, 38, C("c47a26"), 110)
    ellipse(826, 314, 48, 26, C("c47a26"), 100)
    ellipse(922, 404, 34, 24, C("b96f24"), 120)
    # scoring slashes: short curved opened cuts, not sticks
    for cx, cy, rx in ((646, 278, 46), (748, 262, 52), (838, 298, 38)):
        arc(cx, cy + 16, rx, 26, 205, 335, 16, C("a85f1c"), 170)
        arc(cx, cy + 12, rx, 26, 205, 335, 14, C("ffe3ae"))
        arc(cx, cy + 10, rx * .72, 19, 215, 325, 6, C("fff3d0"))
    # flour dusting on crust + a few seeds
    flour_patch(676, 246, 28, 150)
    flour_patch(876, 348, 18, 140)
    for x, y in ((612, 340), (700, 326), (788, 344), (892, 386), (652, 384)):
        ellipse(x, y, 7, 4, C("7d4c22"), 170)
    # warm rim light along the dome + deep shade under the belly of the loaf
    arc(712, 330, 148, 112, 195, 320, 10, C("ffd98f"), 200)
    arc(716, 352, 168, 96, 25, 150, 12, C("a85f1c"), 110)
    # droop crease where the tail gives up
    arc(880, 372, 42, 40, 290, 95, 7, C("a85f1c"), 160)
    arc(916, 430, 34, 26, 300, 80, 6, C("a85f1c"), 140)
    # tray front rim over loaf base (tail still flops over the right edge)
    arc(752, 428, 206, 32, 8, 172, 9, C("90a4ae"))
    arc(752, 426, 206, 32, 20, 160, 4, WHITE, 180)


# ---------------------------------------------------------------- robot
def robot():
    ellipse(452, 902, 212, 30, C("5e3317"), 120)           # ground shadow
    flour_patch(322, 898, 52, 215)
    flour_patch(612, 912, 44, 205)
    flour_patch(468, 936, 66, 180)

    # ---- legs & shoes (little, earnest)
    rrect(392, 800, 42, 66, 16, TEAL_D)
    rrect(478, 800, 42, 66, 16, TEAL_D)
    for x in (368, 462):
        poly(chaikin([(x, 862), (x + 8, 838), (x + 66, 836), (x + 92, 856),
                      (x + 90, 878), (x + 4, 880)], 2), RED)
        rect(x + 2, 868, 90, 12, WHITE)
        ellipse(x + 30, 850, 18, 8, C("ff9a7d"), 170)

    # ---- arms raised high, holding the tray (drawn before body top)
    # far arm (left, behind head) reaching up-right
    path([(392, 612), (470, 520), (566, 462)], 44, TEAL_D)
    path([(392, 612), (470, 520), (566, 462)], 30, TEAL)
    # near arm (right) stretched proudly to the tray
    path([(528, 616), (618, 536), (700, 472)], 48, TEAL_D)
    path([(528, 616), (618, 536), (700, 472)], 33, C("2b9296"))
    for x, y in ((470, 520), (618, 536)):                  # elbow joints
        ellipse(x, y, 27, 27, TEAL_D)
        ellipse(x, y, 17, 17, GOLD)
        ellipse(x, y, 7, 7, TEAL_D)
    # mitten hands gripping under the tray
    for x, y in ((572, 458), (706, 468)):
        ellipse(x, y, 30, 24, C("eceff1"))
        ellipse(x, y, 30, 24, C("000000"), 0)
        arc(x, y + 2, 24, 17, 15, 165, 5, C("90a4ae"))
        for dx in (-16, 0, 16):
            line(x + dx, y - 16, x + dx, y - 2, 5, C("b0bec5"))

    # ---- body: squat rounded trapezoid, mint metal
    body = chaikin([(352, 596), (556, 596), (584, 796), (560, 838),
                    (348, 838), (326, 796)], 2)
    poly(body, MINT)
    poly(chaikin([(352, 596), (420, 596), (404, 838), (348, 838), (326, 796)], 2),
         MINT_L, 170)
    poly(chaikin([(500, 596), (556, 596), (584, 796), (560, 838), (512, 838)], 2),
         C("5cb8a4"), 160)
    # belly panel + heart light
    rrect(404, 640, 104, 66, 18, TEAL_D)
    rrect(412, 648, 88, 50, 13, C("1d3a40"))
    hx, hy = 456, 676
    poly(chaikin([(hx, hy + 20), (hx - 22, hy - 2), (hx - 12, hy - 18),
                  (hx, hy - 6), (hx + 12, hy - 18), (hx + 22, hy - 2)], 2), CORAL)
    ellipse(hx - 9, hy - 8, 6, 4, C("ffb59d"))
    for i, col in enumerate((GOLD, CORAL, C("8fc7a5"))):
        ellipse(424 + i * 32, 728, 9, 9, col)

    # ---- apron over the belly, floury, with pocket + wheat sprig
    apron = chaikin([(392, 622), (522, 622), (546, 812), (528, 840),
                     (388, 840), (370, 812)], 2)
    poly(apron, C("fff6e8"))
    poly(chaikin([(392, 622), (440, 622), (428, 840), (388, 840), (370, 812)], 2),
         WHITE, 160)
    path([(392, 622), (522, 622)], 10, CORAL)              # apron strap band
    path([(404, 624), (380, 566)], 13, CORAL)              # neck straps
    path([(510, 624), (534, 566)], 13, CORAL)
    rrect(420, 742, 76, 62, 12, C("ffe9c9"))
    arc(458, 742, 38, 14, 0, 180, 6, C("e0b978"))
    # wheat sprig printed on pocket
    line(458, 796, 458, 754, 5, GOLD_D)
    for i in range(4):
        y = 762 + i * 9
        ellipse(446, y, 10, 5, GOLD)
        ellipse(470, y, 10, 5, GOLD)
    flour_patch(414, 690, 30, 220)
    flour_patch(516, 786, 26, 210)
    flour_patch(462, 824, 34, 190)
    # stitched apron border + glowing heart badge on the chest
    for t in range(9):
        x = 398 + t * 15
        line(x, 640, x + 8, 640, 4, C("e8a877"))
        line(x, 826, x + 8, 826, 4, C("e8a877"))
    ellipse(457, 688, 34, 34, C("ffe0d1"))
    ellipse(457, 688, 28, 28, WHITE)
    hx, hy = 457, 690
    poly(chaikin([(hx, hy + 17), (hx - 19, hy - 2), (hx - 10, hy - 15),
                  (hx, hy - 5), (hx + 10, hy - 15), (hx + 19, hy - 2)], 2), CORAL)
    ellipse(hx - 8, hy - 7, 5, 3.5, C("ffb59d"))

    # ---- neck + head: big rounded square, cream face
    rect(424, 556, 64, 48, TEAL_D)
    for i in range(3):
        rect(424, 566 + i * 13, 64, 5, C("0f3d44"))
    rrect(292, 272, 328, 308, 84, TEAL_D)                  # head shell shadow edge
    rrect(292, 264, 328, 308, 84, MINT)
    rrect(292, 264, 120, 308, 60, MINT_L, 150)
    rrect(520, 264, 100, 308, 50, C("5cb8a4"), 150)
    # ear caps
    for x in (284, 628):
        ellipse(x, 420, 24, 38, TEAL_D)
        ellipse(x, 420, 15, 27, GOLD)
        ellipse(x, 420, 7, 14, CORAL)
    # face screen
    rrect(330, 306, 252, 228, 66, C("fff8ea"))
    rrect(330, 306, 252, 70, 34, WHITE, 150)
    # eyes: huge, glancing up-right at the loaf, sparkly with pride
    for cx in (402, 512):
        ellipse(cx, 404, 34, 44, INK)
        ellipse(cx + 11, 388, 15, 19, WHITE)
        ellipse(cx - 9, 420, 8, 10, WHITE)
        ellipse(cx + 16, 402, 5, 6, C("bfe8ff"))
    # raised happy brows
    arc(402, 344, 36, 20, 195, 335, 11, TEAL_D)
    arc(512, 344, 36, 20, 205, 345, 11, TEAL_D)
    # rosy cheeks
    ellipse(362, 466, 30, 18, C("ffb59d"), 210)
    ellipse(552, 466, 30, 18, C("ffb59d"), 210)
    ellipse(362, 462, 18, 10, C("ffc9b0"), 200)
    ellipse(552, 462, 18, 10, C("ffc9b0"), 200)
    # wide open proud grin
    poly(chaikin([(406, 458), (508, 458), (492, 512), (456, 526), (422, 512)], 2),
         C("7a2e22"))
    poly(chaikin([(416, 460), (498, 460), (490, 480), (424, 480)], 1), WHITE)
    ellipse(457, 508, 26, 13, C("ff8a75"))
    arc(457, 456, 52, 30, 18, 162, 8, INK)
    # tiny nose dot
    ellipse(457, 438, 7, 5, C("e0a184"))
    # flour smudge across one cheek + forehead
    flour_patch(548, 420, 24, 205)
    flour_patch(372, 330, 20, 180)

    # ---- chef hat, tilted rakishly, flour-dusted
    hat = [(318, 292), (306, 214), (348, 152), (420, 128), (496, 140),
           (548, 188), (556, 258), (540, 300), (430, 316), (348, 308)]
    hat = rot(chaikin(hat, 2), 436, 300, -9)
    poly([(x + 6, y + 10) for x, y in hat], C("d8e2e0"))
    poly(hat, WHITE)
    for cx, cy, r in ((368, 196, 52), (448, 168, 60), (522, 210, 46)):
        cx, cy = rot([(cx, cy)], 436, 300, -9)[0]
        ellipse(cx, cy, r, r * 0.86, WHITE)
        arc(cx, cy + 6, r * 0.72, r * 0.6, 25, 155, 7, C("cfdedd"))
    band = rot([(322, 268), (552, 252), (556, 306), (330, 322)], 436, 300, -9)
    poly(band, C("f2f6f5"))
    poly(rot([(322, 268), (552, 252), (554, 274), (326, 290)], 436, 300, -9),
         C("dfe9e7"))
    flour_patch(420, 196, 34, 225)
    flour_patch(520, 252, 22, 205)
    # antenna peeking beside the hat, star tip
    path([(596, 300), (632, 232)], 10, TEAL_D)
    sx, sy = 638, 220
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 26 if i % 2 == 0 else 11
        star.append((sx + r * math.cos(a), sy + r * math.sin(a)))
    poly(star, GOLD)
    ellipse(sx - 5, sy - 6, 6, 6, C("ffe3ae"))

    # proud-effort sweat drop flying off beside the hat
    poly(chaikin([(262, 238), (282, 282), (262, 302), (242, 282)], 2), C("7fd4f2"))
    ellipse(254, 282, 6, 10, WHITE, 220)
    # soft chin shadow onto the apron top
    ellipse(456, 606, 92, 18, C("b5763c"), 70)
    # flour on shoulders / arms
    flour_patch(356, 606, 24, 215)
    flour_patch(560, 612, 20, 200)
    flour_patch(618, 530, 18, 190)


def second_arm_and_hands():
    """Far arm reaching across under the chin so BOTH hands hold the tray."""
    path([(398, 628), (492, 552), (600, 466)], 46, TEAL_D)
    path([(398, 628), (492, 552), (600, 466)], 31, TEAL)
    path([(420, 606), (500, 540), (588, 472)], 9, MINT_L, 170)
    ellipse(492, 552, 26, 26, TEAL_D)
    ellipse(492, 552, 16, 16, GOLD)
    ellipse(492, 552, 7, 7, TEAL_D)
    flour_patch(540, 512, 17, 200)
    # both mitten hands visibly gripping the tray's front rim
    for x, y in ((606, 452), (712, 462)):
        ellipse(x, y, 31, 25, C("90a4ae"))
        ellipse(x, y - 4, 31, 25, C("eceff1"))
        ellipse(x - 8, y - 12, 16, 10, WHITE)
        for dx in (-17, 0, 17):
            line(x + dx, y - 22, x + dx, y - 6, 5, C("b0bec5"))
        arc(x, y + 4, 24, 16, 20, 160, 5, C("90a4ae"))


def sparkles():
    for cx, cy, r in ((238, 300, 20), (612, 150, 16), (958, 356, 18),
                      (150, 470, 14), (884, 118, 13)):
        poly([(cx, cy - r), (cx + r * .26, cy - r * .26), (cx + r, cy),
              (cx + r * .26, cy + r * .26), (cx, cy + r),
              (cx - r * .26, cy + r * .26), (cx - r, cy),
              (cx - r * .26, cy - r * .26)], C("ffb84d"), 225)
        ellipse(cx, cy, r * .18, r * .18, WHITE)


def vignette():
    for i in range(13):
        a = int(6.4 * (13 - i))
        rect(0, i * 3, 1024, 3, C("7a3c14"), a // 3)
        rect(0, 1024 - i * 3 - 3, 1024, 3, C("5e2c0e"), a // 2)
        rect(i * 3, 0, 3, 1024, C("7a3c14"), a // 3)
        rect(1024 - i * 3 - 3, 0, 3, 1024, C("7a3c14"), a // 3)


def render():
    backdrop()
    shelf_and_jars()
    sign()
    oven()
    counter()
    robot()          # arms/hands first inside; tray drawn after to sit on hands
    loaf_and_tray()
    second_arm_and_hands()
    sparkles()
    vignette()
    # box downsample 2x -> 1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y * 3072:(y + 1) * 3072]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(png)


if __name__ == "__main__":
    render()
