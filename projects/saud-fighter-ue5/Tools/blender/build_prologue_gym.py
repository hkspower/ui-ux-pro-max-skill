#!/usr/bin/env python3
"""The first level, modelled: TITLE NIGHT's cage, stands, gym, street and
hole (2026-12-22, Unreal only).

    python3 build_prologue_gym.py --build    bake, build, check, export, read back (bpy)
    python3 build_prologue_gym.py --check    the pieces built and checked, nothing written
    python3 build_prologue_gym.py --bite     each check broken once

WHERE everything stands is Tools/levels/build_prologue.py's plan(), and every
size here is read out of that file: this one says only what a piece looks
like. Each mesh is modelled at its row's own origin, facing +X, the same
either side of it, in metres; the files are centimetres (build_souq.Souq.
export_kind). The brick, concrete, steel, wood, seats, glass and lamps are
the city's own surfaces (Content/Textures/City), named in the slots; four are
new here and baked by the souq's bake into Content/Textures/Prologue: the
cage's canvas, its red padding, the road's asphalt and the dark at the
bottom of the hole.

NOT VERIFIED: no engine has imported any of it.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
MODELS = os.path.join(PROJECT, "Content", "Models", "Prologue")
TEXTURES = os.path.join(PROJECT, "Content", "Textures", "Prologue")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PROJECT, "Tools", "levels"))

import contextlib  # noqa: E402
import io  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import build_prologue as BP  # noqa: E402  (prints its plan when it is imported)

SETS = {
    "M_Prologue_Mat":     ("cloth0", dict(hex=("#b9b1a4",))),
    "M_Prologue_Pad":     ("cloth0", dict(hex=("#c8102e",), chroma="blood_chroma")),
    "M_Prologue_Asphalt": ("plaster", dict(hex=("#625a6a", "#4f4858"), soot=False)),
    "M_Prologue_Dark":    ("plaster", dict(hex=("#0b090c", "#060507"), soot=False)),
}
DARK_MAX = 0.0008          # the hole's dark: at most this bright (linear); over it the sun down the hole draws it lighter than the brick above
CITY = ("M_City_Concrete", "M_City_Brick", "M_City_Plaster", "M_City_Steel", "M_City_Corrugated", "M_City_Glass",
        "M_City_Lit", "M_City_Seat", "M_City_Lamp", "M_City_Wood")
BUDGET = 9000               # triangles, a mesh
ROOF_UP = 130.0             # the roof sheet over the walls' tops
_SAB = set()

CONC, BRICK, PLAS, STEEL, CORR, GLASS, LIT, SEAT, LAMP, WOOD = CITY
MAT, PAD, ASPH, DARK = SETS


def box(x0, x1, y0, y1, z0, z1, m):
    return dict(t="box", lx=(x0 + x1) / 2, ly=(y0 + y1) / 2, z0=z0, w=x1 - x0, d=y1 - y0, h=z1 - z0, m=m, yaw=0.0, batter=0.0)


def bar(a, b, r, m):
    return dict(t="bar", a=a, b=b, r=r, m=m)


def cyl(x, y, z0, r, h, m, segs=12, r_top=None):
    return dict(t="cyl", lx=x, ly=y, z0=z0, r=r, h=h, m=m, r_top=r if r_top is None else r_top, segs=segs)


def face(pts, m):
    """One polygon, seen from the side its points run counter-clockwise on."""
    return dict(t="face", pts=pts, m=m)


# ------------------------------------------------------------------- the cage
def mat():
    """The canvas he fights on: the cage's own octagon, its edge under the
    fence, with the red ring at the fight's edge."""
    def ring(r, z):
        return [(r * math.cos(math.pi * (2 * i + 1) / 8), r * math.sin(math.pi * (2 * i + 1) / 8), z) for i in range(8)]
    out, R = [], BP.CAGE_RADIUS - 4.0
    k = 1.0 / math.cos(math.pi / 8)
    r0, r1 = 1040.0 * k, 1062.0 * k
    a, b, c = ring(R, 1.0), ring(r1, 1.0), ring(r0, 1.0)
    for i in range(8):
        j = (i + 1) % 8
        out.append(face([b[i], a[i], a[j], b[j]], MAT))
        out.append(face([c[i], b[i], b[j], c[j]], PAD))
    out.append(face(c, MAT))
    return out


def post():
    """A steel post in a red pad to a man's chin, bare above it, capped."""
    H = BP.FENCE_H
    return [cyl(0, 0, 0, 16, 2.5, STEEL), cyl(0, 0, 2.5, 6, H + 18, STEEL), cyl(0, 0, 6, 13, H - 4, PAD),
            cyl(0, 0, H + 20.5, 9, 4, STEEL, r_top=4)]


def fence(length):
    """One side: a padded rail along the top and the foot, two steel stiles,
    and a woven mesh between, each strand a flat ribbon seen from both sides."""
    H, L = BP.FENCE_H, length / 2.0 - 8.0
    out = [bar((0, -L, H - 6), (0, L, H - 6), 8.0, PAD), bar((0, -L, 9), (0, L, 9), 8.0, PAD)]
    for y in (-L / 3, L / 3):
        out.append(bar((0, y, 12), (0, y, H - 8), 2.2, STEEL))
    z0, z1, pitch, half = 14.0, H - 10.0, 17.0, 0.45
    h = z1 - z0
    n = int((2 * L + h) / pitch)
    for s in (1, -1):
        for i in range(1, n + 1):
            # a strand leaving the foot (or the end) at 45 degrees
            u0 = -L - h + i * pitch
            a, b = (u0, z0), (u0 + h, z1)
            if a[0] < -L: a = (-L, z0 + (-L - u0))
            if b[0] > L: b = (L, z1 - (u0 + h - L))
            if b[0] - a[0] < 4.0:
                continue
            x = 0.4 * s
            q = [(x, s * a[0], a[1] - half), (x, s * b[0], b[1] - half), (x, s * b[0], b[1] + half), (x, s * a[0], a[1] + half)]
            out += [face(q, STEEL), face(q[::-1], STEEL)]
    return out


# ----------------------------------------------------------------- the stands
def stand():
    """Five rows of seats on a steel frame, rising away from the cage, with a
    stair at each end and one through the middle, and a rail at the back."""
    W, D, H = BP.STAND_SIZE
    hx, hy, rows = D / 2, W / 2, 5
    run, rise = D / rows, 46.0
    out = []
    stairs = (-hy + 45.0, 0.0, hy - 45.0)
    for r in range(rows):
        x1 = hx - r * run
        x0, z = x1 - run, 24.0 + r * rise
        out.append(box(x0, x1, -hy, hy, z - 8, z, CONC))                      # the row's deck
        out.append(box(x1 - 3, x1, -hy, hy, z - rise if r else 0.0, z - 8, CORR))   # its riser
        for a, b in ((stairs[0] + 45, stairs[1] - 45), (stairs[1] + 45, stairs[2] - 45)):
            n = int((b - a) / 52.0)
            g = (b - a) / n
            for i in range(n):
                y = a + g * (i + 0.5)
                out.append(box(x0 + 6, x0 + 38, y - 21, y + 21, z + 18, z + 22, SEAT))
                out.append(box(x0 + 3, x0 + 7, y - 21, y + 21, z + 24, z + 46, SEAT))
                out.append(box(x0 + 12, x0 + 16, y - 3, y + 3, z, z + 18, STEEL))
        if r:
            for y in stairs:
                out.append(box(x1, x1 + run * 0.45, y - 38, y + 38, z - rise, z - rise / 2, CONC))
    top = 24.0 + (rows - 1) * rise
    for y in [(-hy + 4) + i * (W - 8) / 7 for i in range(8)]:
        out.append(bar((-hx + 4, y, 0), (-hx + 4, y, H - 4), 3.0, STEEL))
        out.append(bar((-hx + 4, y, 4), (hx - 8, y, 14), 2.5, STEEL))
    for z in (top + 40, H - 4):
        out.append(bar((-hx + 4, -hy + 4, z), (-hx + 4, hy - 4, z), 2.5, STEEL))
    for y in (-hy + 3, hy - 3):                                               # the ends' rails
        out.append(bar((hx - 6, y, 70), (-hx + 4, y, H - 4), 2.5, STEEL))
        out.append(bar((hx - 6, y, 0), (hx - 6, y, 70), 2.5, STEEL))
    return out


# ------------------------------------------------------------------- the gym
def _wall(length, hole=None):
    """A wall's inside face: brick to a man's height and a half with a red
    band over it, plaster above, a steel column every five metres, high
    windows between them. `hole`: (half width, height) of a doorway."""
    H, L = BP.GYM_WALL_H, length / 2.0
    out = []

    def sheet(y0, y1, z0, z1, m):
        out.append(face([(0, y0, z0), (0, y1, z0), (0, y1, z1), (0, y0, z1)], m))

    spans = [(-L, L)] if not hole else [(-L, -hole[0]), (hole[0], L)]
    for y0, y1 in spans:
        sheet(y0, y1, 0.0, 250.0, BRICK)
        out.append(box(0, 3, y0, y1, 250, 268, PAD))
        out.append(box(0, 4, y0, y1, 0, 16, CONC))
        sheet(y0, y1, 268.0, H + ROOF_UP, PLAS)               # up to the roof sheet
    if hole:
        w, h = hole
        sheet(-w, w, h, H + ROOF_UP, PLAS)
        T = BP.GYM_WALL_T
        for s in (-1, 1):                                                     # the doorway's frame
            out.append(box(-T - 4, 10, s * w - (0 if s < 0 else -0) - (26 if s < 0 else 0), s * w + (26 if s > 0 else 0), 0, h + 26, STEEL))
        out.append(box(-T - 4, 10, -w, w, h, h + 26, STEEL))
        out.append(bar((26, -w - 10, h + 50), (26, w + 10, h + 50), 26.0, CORR))    # the shutter, rolled up
    n = max(2, int(length // 500))
    bay = length / n
    for i in range(n + 1):
        y = -L + i * bay
        if hole and abs(y) < hole[0] + 30:
            continue
        a, b = max(-L, y - 11), min(L, y + 11)
        out.append(box(0, 5, a, b, 0, H, STEEL)); out.append(box(5, 20, max(-L, y - 3), min(L, y + 3), 0, H, STEEL))
        out.append(box(20, 25, a, b, 0, H, STEEL))
    for i in range(n):
        y = -L + (i + 0.5) * bay
        if hole and abs(y) < hole[0]:
            continue
        w = bay * 0.30
        out.append(box(0, 3, y - w, y + w, 430, 560, GLASS))
        for dy in (-w, -w / 3, w / 3, w):
            out.append(box(0, 7, y + dy - 3, y + dy + 3, 424, 566, STEEL))
        for z in (424, 492, 560):
            out.append(box(0, 7, y - w - 3, y + w + 3, z, z + 6, STEEL))
    return out


def wall_end():
    return _wall(2 * (BP.FLOOR_MAX_Y - BP.GYM_WALL_T))


def wall_side():
    return _wall(BP.GYM_FRONT - BP.FLOOR_MIN_X - BP.GYM_WALL_T)


def front():
    """The front wall: its inside as the others, its outside the street's --
    brick, and the shutter's frame."""
    H, L, T = BP.GYM_WALL_H, BP.FLOOR_MAX_Y - BP.GYM_WALL_T, BP.GYM_WALL_T
    w, h = BP.DOOR_HALF, BP.DOOR_H
    out = _wall(2 * L, (w, h))

    def sheet(y0, y1, z0, z1, m):
        out.append(face([(-T, y1, z0), (-T, y0, z0), (-T, y0, z1), (-T, y1, z1)], m))
    top = H + ROOF_UP
    sheet(-L, -w, 0, top, BRICK); sheet(w, L, 0, top, BRICK); sheet(-w, w, h, top, BRICK)
    out.append(box(-T - 8, -1, -L, L, H + ROOF_UP, H + ROOF_UP + 22, CONC))      # the coping
    return out


def floor():
    """The hall's floor: concrete slabs, a joint's width apart, over a dark bed."""
    L, W = (BP.GYM_FRONT + BP.GYM_WALL_T - BP.FLOOR_MIN_X), 2 * BP.FLOOR_MAX_Y
    x0, y0 = -(BP.GYM_FRONT - BP.FLOOR_MIN_X) / 2, -W / 2
    nx, ny, j = 6, 8, 0.7
    out = [face([(x0, y0, -0.6), (x0 + L, y0, -0.6), (x0 + L, -y0, -0.6), (x0, -y0, -0.6)], ASPH)]
    for i in range(nx):
        for k in range(ny):
            a, b = x0 + L * i / nx + j, x0 + L * (i + 1) / nx - j
            c, d = y0 + W * k / ny + j, y0 + W * (k + 1) / ny - j
            out.append(face([(a, c, 0.3), (b, c, 0.3), (b, d, 0.3), (a, d, 0.3)], CONC))
    return out


def roof():
    """The roof from below: corrugated sheet on steel purlins and trusses."""
    L, W = BP.GYM_FRONT - BP.FLOOR_MIN_X, 2 * BP.FLOOR_MAX_Y
    hx, hy = L / 2, W / 2
    z = ROOF_UP
    out = [face([(-hx, -hy, z), (-hx, hy, z), (hx, hy, z), (hx, -hy, z)], CORR)]
    for i in range(9):
        y = -hy + W * (i + 0.5) / 9
        out.append(box(-hx, hx, y - 5, y + 5, z - 16, z - 1, STEEL))
    for i in range(5):
        x = -hx + L * (i + 0.5) / 5
        out.append(box(x - 9, x + 9, -hy, hy, z - 34, z - 16, STEEL)); out.append(box(x - 9, x + 9, -hy, hy, 0, 14, STEEL))
        n = 14
        for k in range(n):
            a, b = -hy + W * k / n, -hy + W * (k + 1) / n
            up = k % 2 == 0
            out.append(bar((x, a, 12 if up else z - 32), (x, b, z - 32 if up else 12), 4.0, STEEL))
    return out


def truss():
    """The lights over the cage: a square of box truss on four hangers, a
    lamp in its housing at each corner's inside, wide lamps along two sides."""
    R, w = BP.LAMP_OUT + 60.0, 18.0
    out = []
    for z in (0.0, 34.0):
        for s in (-1, 1):
            for e in (-1, 1):
                p = R + e * w
                out.append(bar((-R - w, s * p, z), (R + w, s * p, z), 2.6, STEEL))
                out.append(bar((s * p, -R - w, z), (s * p, R + w, z), 2.6, STEEL))
    n = 12
    for s in (-1, 1):
        for i in range(n):
            a, b = -R + 2 * R * i / n, -R + 2 * R * (i + 1) / n
            lo, hi = (0.0, 34.0) if i % 2 else (34.0, 0.0)
            for e in (-1, 1):
                p = s * R + e * w
                out.append(bar((a, p, lo), (b, p, hi), 1.4, STEEL)); out.append(bar((p, a, lo), (p, b, hi), 1.4, STEEL))
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(bar((sx * R, sy * R, 34), (sx * R, sy * R, BP.GYM_WALL_H - BP.TRUSS_Z + ROOF_UP), 1.6, STEEL))
            x, y = sx * BP.LAMP_OUT, sy * BP.LAMP_OUT
            out.append(bar((x, y, 6), (sx * (R - w), sy * (R - w), 6), 2.6, STEEL))
            out.append(cyl(x, y, -14, 38, 26, STEEL, segs=16, r_top=14))
            out.append(cyl(x, y, -17, 32, 3.5, LAMP, segs=16))
    return out


# ---------------------------------------------------------------- the street
def hall_lamp():
    """A lamp on a chain from the roof, over the aisle by a stand."""
    up = BP.GYM_WALL_H - BP.TRUSS_Z
    return [bar((0, 0, 10), (0, 0, up + ROOF_UP), 1.2, STEEL), cyl(0, 0, -14, 38, 26, STEEL, segs=16, r_top=14), cyl(0, 0, -17, 32, 3.5, LAMP, segs=16)]


def street_lamp():
    A = BP.STREET_LAMP_ARM
    return [cyl(0, 0, 0, 16, 22, CONC, r_top=13), cyl(0, 0, 22, 8, 490, STEEL, r_top=5),
            bar((0, 0, 508), (A * 0.6, 0, 524), 3.5, STEEL), bar((A * 0.6, 0, 524), (A - 20, 0, 520), 3.5, STEEL),
            box(A - 34, A + 26, -13, 13, 510, 524, STEEL), box(A - 26, A + 18, -9, 9, 506.5, 510, LAMP)]


def street():
    """The road, cut round the hole and broken at its edge, its middle line,
    a kerb and a paved footway either side, and a drain at each kerb."""
    E = BP.EXIT_X
    x0, x1, h = BP.STREET_X0 - E, BP.STREET_X1 - E, BP.HOLE_HALF - 1.0         # to the shaft's own face
    ry, py, z, k = BP.STREET_WIDTH / 2, BP.PAVE_Y, BP.STREET_THICK, BP.KERB
    out = []

    def road(a, b, c, d):
        out.append(face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], ASPH))
    # its end at the gym's door, closed: the road's and both footways'
    out.append(face([(x0, ry, -2.0), (x0, -ry, -2.0), (x0, -ry, z), (x0, ry, z)], ASPH))
    for a, b in ((-py, -ry), (ry, py)):
        out.append(face([(x0, b, -2.0), (x0, a, -2.0), (x0, a, k), (x0, b, k)], CONC))
    road(x0, -h, -ry, ry); road(h, x1, -ry, ry); road(-h, h, h, ry); road(-h, h, -ry, -h)
    x = x0 + 60
    while x + 120 < -h - 20:                                                  # the middle line, worn
        out.append(face([(x, -6, z + 0.3), (x + 120, -6, z + 0.3), (x + 120, 6, z + 0.3), (x, 6, z + 0.3)], PLAS))
        x += 220
    # the road broken round the hole: cracks out from its corners and sides
    for i in range(18):
        a = 2 * math.pi * (i + 0.35 * math.sin(i * 7.1)) / 18
        r0 = h / max(abs(math.cos(a)), abs(math.sin(a))) + 1.0
        L = 60.0 + 55.0 * abs(math.sin(i * 3.7))
        p = [(r0 * math.cos(a), r0 * math.sin(a))]
        for s in range(1, 4):
            r, b = r0 + L * s / 3, a + 0.09 * math.sin(i * 5.3 + s * 2.1)
            p.append((r * math.cos(b), r * math.sin(b)))
        for s in range(3):
            w0, w1 = 3.4 * (1 - s / 3.0), 3.4 * (1 - (s + 1) / 3.0)
            (ax, ay), (bx, by) = p[s], p[s + 1]
            nx, ny = -(by - ay), bx - ax
            q = math.hypot(nx, ny); nx, ny = nx / q, ny / q
            pts = [(ax - nx * w0, ay - ny * w0, z + 0.2), (bx - nx * w1, by - ny * w1, z + 0.2), (bx + nx * w1, by + ny * w1, z + 0.2),
                   (ax + nx * w0, ay + ny * w0, z + 0.2)]
            out.append(face([pts[0], pts[1], pts[3]] if w1 < 1e-6 else pts, DARK))
    for s in (-1, 1):
        a, b = (ry, ry + 16) if s > 0 else (-ry - 16, -ry)
        n = int((x1 - x0) / 100)
        for i in range(n):                                                    # the kerb, stone by stone
            u0, u1 = x0 + (x1 - x0) * i / n + 0.6, x0 + (x1 - x0) * (i + 1) / n - 0.6
            out.append(box(u0, u1, a, b, 0, k + 0.6, CONC))
        c, d = (ry + 16, py) if s > 0 else (-py, -ry - 16)
        out.append(face([(x0, c, k - 1.0), (x1, c, k - 1.0), (x1, d, k - 1.0), (x0, d, k - 1.0)], ASPH))
        m = 5
        for i in range(n):                                                    # the footway's flags
            for v in range(m):
                u0, u1 = x0 + (x1 - x0) * i / n + 0.6, x0 + (x1 - x0) * (i + 1) / n - 0.6
                v0, v1 = c + (d - c) * v / m + 0.6, c + (d - c) * (v + 1) / m - 0.6
                out.append(face([(u0, v0, k), (u1, v0, k), (u1, v1, k), (u0, v1, k)], CONC))
        for x in (x0 + 260, x0 + 700):                                        # a drain in the gutter
            y0, y1 = (ry - 34, ry - 2) if s > 0 else (-ry + 2, -ry + 34)
            out.append(face([(x, y0, z + 0.2), (x + 60, y0, z + 0.2), (x + 60, y1, z + 0.2), (x, y1, z + 0.2)], DARK))
            for i in range(7):
                out.append(box(x + 2 + i * 9, x + 6 + i * 9, y0, y1, z + 0.2, z + 1.2, STEEL))
    return out


def hole():
    """The hole, all of it below the road: the broken road's thickness, the
    concrete under it, old brick below that, and then the dark, to a floor
    nobody sees. Its faces look inward and stand a hand inside the ground's own."""
    h, z = BP.HOLE_HALF - 1.0, BP.STREET_THICK
    bottom = -BP.PIT_DEPTH + 50.0
    out = []
    bands = [(z, -14.0, ASPH, 0.0), (-14.0, -110.0, CONC, 3.0), (-110.0, -260.0, BRICK, 0.0), (-260.0, bottom, DARK, 0.0)]
    if "no_dark" in _SAB:
        bands[-1] = bands[-1][:2] + (BRICK, 0.0)
    for z1, z0, m, inset in bands:
        r = h - inset
        c = [(-r, -r), (r, -r), (r, r), (-r, r)]
        for i in range(4):
            (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
            out.append(face([(bx, by, z0), (ax, ay, z0), (ax, ay, z1), (bx, by, z1)], m))
        if inset:                                                             # the ledge a band makes
            for i in range(4):
                (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
                k = h / r
                out.append(face([(ax, ay, z1), (ax * k, ay * k, z1), (bx * k, by * k, z1), (bx, by, z1)], m))
    d = BP.HOLE_HALF * 1.5
    out.append(face([(-d, -d, bottom + 1), (d, -d, bottom + 1), (d, d, bottom + 1), (-d, d, bottom + 1)], DARK))
    # the broken edge: lumps of road still held to it, nowhere near enough to stand on
    for i in range(28):
        s, u = i % 4, (((i * 0.618) % 1.0) * 2 - 1) * (h - 14)
        reach, w = 4.0 + 7.0 * ((i * 0.377) % 1.0), 9.0 + 12.0 * ((i * 0.291) % 1.0)
        a, b = max(-h, u - w), min(h, u + w)
        tip = u + 0.4 * w * math.sin(i * 2.3)
        def at(t, r, zz):
            return [(t, -h + r, zz), (h - r, t, zz), (-t, h - r, zz), (-h + r, -t, zz)][s]
        top = [at(a, 0, z), at(b, 0, z), at(tip, reach, z)]
        low = at(u, 0, -13.0)
        out += [face(top, ASPH), face([top[1], low, top[2]], ASPH), face([top[2], low, top[0]], ASPH)]
    # the bars the concrete was poured round, cut
    for i in range(12):
        s, u = i % 4, -h * 0.7 + 1.4 * h * ((i * 0.618 + 0.2) % 1.0)
        L = 12.0 + 16.0 * ((i * 0.43) % 1.0)
        a = [(u, -h + 3, -40.0), (h - 3, u, -40.0), (-u, h - 3, -40.0), (-h + 3, -u, -40.0)][s]
        dx, dy = [(0, 1), (-1, 0), (0, -1), (1, 0)][s]
        out.append(bar(a, (a[0] + dx * L, a[1] + dy * L, -40.0 - 0.35 * L), 0.9, STEEL))
    return out


def building(width, depth, height, seed, corners=False):
    """A front on the street: a shuttered ground floor, storeys of windows
    with sills over it, slab bands and a parapet. Only the street's side is
    dressed: the rest is never seen."""
    from build_city import h01
    hx, hy = depth / 2, width / 2
    f0, storey = 380.0, 280.0
    out = [box(-hx, hx - 6, -hy, hy, 0, height - 60, PLAS), box(-hx, hx - 2, -hy, hy, height - 60, height, CONC),
           box(-hx, hx, -hy, hy, f0 - 40, f0 - 12, CONC)]
    n = max(2, int(width // 240))
    bay = width / n
    for i in range(n):
        y = -hy + bay * (i + 0.5)
        if i != n // 2:                                              # a shutter in a frame
            out.append(box(hx - 6, hx - 4, y - bay * 0.38, y + bay * 0.38, 14, 290, CORR))
            for s in (-1, 1):
                out.append(box(hx - 6, hx - 1, y + s * bay * 0.38 - 4, y + s * bay * 0.38 + 4, 14, 296, STEEL))
            out.append(box(hx - 6, hx, y - bay * 0.42, y + bay * 0.42, 290, 316, STEEL))
        else:                                                                 # a door
            out.append(box(hx - 6, hx - 4, y - 48, y + 48, 14, 236, WOOD)); out.append(box(hx - 6, hx - 2, y - 56, y + 56, 236, 248, CONC))
            for s in (-1, 1):
                out.append(box(hx - 6, hx - 2, y + s * 52 - 4, y + s * 52 + 4, 14, 236, CONC))
        for f in range(int((height - 70 - f0) // storey)):
            z = f0 + f * storey + 60
            lit = h01(seed, f, i) < 0.22
            out.append(box(hx - 6, hx - 4, y - 52, y + 52, z, z + 150, LIT if lit else GLASS))
            for a, b, c, d in ((-58, 58, z + 150, z + 160), (-64, 64, z - 12, z), (-58, -50, z, z + 150), (50, 58, z, z + 150), (-2.5, 2.5, z, z + 150)):
                out.append(box(hx - 6, hx - (0 if a == -64 else 2), y + a, y + b, c, d, CONC if a == -64 else STEEL))
    out.append(box(-hx, hx - 1, -hy, hy, 0, 14, CONC))
    if corners:                                                                # the street's end: its corners closed against the side fronts
        for s in (-1, 1):
            out.append(box(hx - 24, hx + 8, s * hy - 12, s * hy + 12, 0, height, CONC))
    return out


def pieces():
    """{mesh: its primitives}, every mesh the plan names."""
    B, wide, deep = BP.BUILDING_H, (BP.STREET_X1 - BP.STREET_X0) / 2, BP.FLOOR_MAX_Y - BP.PAVE_Y
    out = {"SM_Prologue_Mat": mat(), "SM_Prologue_Post": post(), "SM_Prologue_Fence": fence(BP.CAGE_SIDE),
           "SM_Prologue_Gate": fence(BP.CAGE_SIDE / 2), "SM_Prologue_Stand": stand(), "SM_Prologue_WallEnd": wall_end(),
           "SM_Prologue_WallSide": wall_side(), "SM_Prologue_Front": front(), "SM_Prologue_Floor": floor(),
           "SM_Prologue_Roof": roof(), "SM_Prologue_Truss": truss(), "SM_Prologue_StreetLamp": street_lamp(), "SM_Prologue_HallLamp": hall_lamp(),
           "SM_Prologue_Street": street(), "SM_Prologue_Hole": hole(),
           "SM_Prologue_Building_End": building(2 * BP.PAVE_Y, BP.FLOOR_MAX_X - BP.STREET_X1, B["End"], 41, corners=True)}
    for i, (side, k) in enumerate((("South", 0), ("South", 1), ("North", 0), ("North", 1))):
        out["SM_Prologue_Building_%s%d" % (side[0], k)] = building(wide, deep, B[side][k], 17 + i * 6)
    if "one_sided" in _SAB:
        out["SM_Prologue_Stand"].append(box(0, 10, BP.STAND_SIZE[0] / 2, BP.STAND_SIZE[0] / 2 + 60, 0, 40, STEEL))
    if "lost" in _SAB:
        out.pop("SM_Prologue_Truss")
    if "heavy" in _SAB:
        out["SM_Prologue_Post"] = out["SM_Prologue_Post"] * 60
    if "low_lamp" in _SAB:
        out["SM_Prologue_Truss"].append(cyl(0, 0, -140, 30, 20, LAMP))
    if "lip" in _SAB:
        out["SM_Prologue_Hole"].append(box(-160, -100, -100, 100, 0, 2, ASPH))
    if "low_shutter" in _SAB:
        out["SM_Prologue_Front"].append(box(0, 5, -200, 200, 120, 420, CORR))
    if "wide_stand" in _SAB:
        out["SM_Prologue_Stand"].append(box(150, 230, -100, 100, 0, 40, CONC))
    return out


def extent(P):
    """((x0, y0, z0), (x1, y1, z1)) of a mesh's primitives, cm."""
    lo, hi = [1e9] * 3, [-1e9] * 3
    for p in P:
        if p["t"] == "face": pts = p["pts"]
        elif p["t"] == "bar": pts = [tuple(v + s * p["r"] for v in q) for q in (p["a"], p["b"]) for s in (-1, 1)]
        else:
            rx, ry = (p["w"] / 2, p["d"] / 2) if p["t"] == "box" else (max(p["r"], p["r_top"]),) * 2
            pts = [(p["lx"] - rx, p["ly"] - ry, p["z0"]), (p["lx"] + rx, p["ly"] + ry, p["z0"] + p["h"])]
        for q in pts:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], q[i]), max(hi[i], q[i])
    return lo, hi


def misses(P):
    """What is wrong with the pieces against the plan they stand in."""
    miss, acts = [], BP.plan()
    want = {a["props"]["mesh"] for a in acts if a["kind"] == "Mesh"}
    if want != set(P):
        miss.append("the plan names %s, the tool makes %s" % (sorted(want - set(P)), sorted(set(P) - want)))
    by = {a["name"]: a for a in acts}
    for n, prims in sorted(P.items()):
        lo, hi = extent(prims)
        if abs(lo[1] + hi[1]) > 3.0:
            miss.append("%s is not the same either side of its own +X (y %.0f..%.0f)" % (n, lo[1], hi[1]))
        bad = {p["m"] for p in prims} - set(SETS) - set(CITY)
        if bad:
            miss.append("%s uses %s" % (n, sorted(bad)))
    for a in acts:
        if a["kind"] != "Mesh" or a["props"]["mesh"] not in P:
            continue
        lo, hi = extent(P[a["props"]["mesh"]])
        if a["props"]["over"]:                       # seen where it is walked into, within a hand
            w = by[a["props"]["over"]]
            q = round(math.radians(a["props"]["yaw"] - w["props"].get("rotationYaw", 0.0)) / (math.pi / 2)) % 2
            sx, sy = (v * 50.0 for v in w["props"]["scale"][:2])
            if q: sx, sy = sy, sx
            top = w["z"] + w["props"]["scale"][2] * 50.0
            if max(abs(hi[0] - sx), abs(lo[0] + sx), abs(hi[1] - sy), abs(lo[1] + sy), abs(hi[2] - top)) > 12.0:
                miss.append("%s is %s..%s, its collision %.0f x %.0f x %.0f" % (a["name"], [round(v) for v in lo], [round(v) for v in hi], 2 * sx, 2 * sy, top))
        if a["name"] in ("Gym_Truss", "Gym_Roof") and a["z"] + lo[2] < BP.CLEAR_Z:
            miss.append("%s hangs to %.0f, into the fight camera (%.0f)" % (a["name"], a["z"] + lo[2], BP.CLEAR_Z))
    # nothing laid over the hole but the crumbs of its edge
    for n in ("SM_Prologue_Hole", "SM_Prologue_Street"):
        for p in P.get(n, []):
            lo, hi = extent([p])
            r = BP.HOLE_HALF - 14.0
            if hi[2] > -30.0 and lo[0] < r and hi[0] > -r and lo[1] < r and hi[1] > -r and lo[2] > -20.0:
                miss.append("%s lies over the hole (x %.0f..%.0f)" % (n, lo[0], hi[0]))
                break
    deep = [p for p in P.get("SM_Prologue_Hole", []) if extent([p])[0][2] < -300.0]
    if not deep or any(p["m"] != DARK for p in deep):
        miss.append("the hole is not dark below three metres")
    # the shutter's way through
    for p in P.get("SM_Prologue_Front", []):
        lo, hi = extent([p])
        if lo[2] < BP.DOOR_H - 1.0 and lo[1] < BP.DOOR_HALF - 1.0 and hi[1] > -BP.DOOR_HALF + 1.0:
            miss.append("the gym's door is blocked from %.0f cm up" % lo[2])
            break
    return miss


def bite():
    cases = (("one_sided", "either side"), ("lost", "the plan names"), ("heavy", "triangles"), ("no_dark", "not dark"),
             ("low_lamp", "into the fight camera"), ("lip", "lies over the hole"), ("low_shutter", "door is blocked"),
             ("wide_stand", "its collision"))
    clean = misses(pieces()) + _tri_misses(pieces())
    caught = 0
    for flag, says in cases:
        _SAB.add(flag)
        got = misses(pieces()) + _tri_misses(pieces())
        _SAB.discard(flag)
        ok = any(says in g for g in got)
        caught += ok
        print("  %-12s %s" % (flag, "caught: " + next(g for g in got if says in g)[:110] if ok else "MISSED"))
    print("%d of %d caught; unbroken: %s" % (caught, len(cases), "passes" if not clean else clean))
    return caught == len(cases) and not clean


def tris(prims):
    n = 0
    for p in prims:
        n += {"box": 12, "bar": 20}.get(p["t"], 0)
        if p["t"] == "cyl": n += 4 * p["segs"] - 4
        if p["t"] == "face": n += len(p["pts"]) - 2
    return n


def _tri_misses(P):
    return ["%s is %d triangles, over %d" % (n, tris(p), BUDGET) for n, p in sorted(P.items()) if tris(p) > BUDGET]


# ------------------------------------------------------------------ Blender
def build(fast=False, out=None):
    import bpy
    import bmesh
    import build_city as BC
    import build_souq as BS
    from mathutils import Vector

    class Gym(BC.City):
        def __init__(self):
            self.bpy = bpy; self.fast = fast
            self.models, self.textures = (os.path.join(out, "Models"), os.path.join(out, "Textures")) if out else (MODELS, TEXTURES)
            for d in (self.models, self.textures): os.makedirs(d, exist_ok=True)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
            self.mats, self.kinds, self.placed, self.baked_floor = {}, {}, [], {}
            self.P = dict(street_mesh="")
            BC.CITY.update(SETS)                       # city_tones reads a material's row there
            for name, (_k, row) in SETS.items():
                BS.PALETTE[name] = row
        BAKE_EXEMPT = ("M_Prologue_Dark",)

        def _prim(self, bm, p, ox, oy, yaw, mi):
            if p["t"] != "face":
                return super()._prim(bm, p, ox, oy, yaw, mi)
            bm.faces.new([bm.verts.new(Vector(v) * 0.01) for v in p["pts"]]).material_index = mi[p["m"]]

    g = Gym()
    for name, (kind, _row) in SETS.items():
        g.material(name, kind)
    g.bake_tiles()
    # the dark is a hole's: _worn holds every colour at the world's floor, so
    # it is brought down here, on the baked map and nowhere else
    _darken(g)
    print("baked floors:", g.check_bake())
    for name in CITY:
        g.mats[name] = bpy.data.materials.new(name)    # the city's set, by its slot's name
    P = pieces()
    man = {}
    for name, prims in P.items():
        used = sorted({p["m"] for p in prims})
        bm = bmesh.new()
        for p in prims:
            g._prim(bm, p, 0.0, 0.0, 0.0, {m: i for i, m in enumerate(used)})
        o = g._new(name, bm, [g.mats[m] for m in used])
        g.kinds[name] = o
        lo, hi = extent(prims)
        man[name] = dict(tris=sum(len(f.vertices) - 2 for f in o.data.polygons), verts=len(o.data.vertices), materials=used,
                         size_cm=[round(b - a, 1) for a, b in zip(lo, hi)])
        dims = [v * 100 for v in o.dimensions]
        # (extent() gives a bar its radius along its own length too)
        assert all(-0.1 < (h - l) - a < 18.0 for a, h, l in zip(dims, hi, lo)), "%s is built %s, planned %s" % (name, dims, man[name]["size_cm"])
    for name in P:
        path = g.export_kind(name)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        bpy.context.view_layer.update()
        back = [b for b in bpy.data.objects if b not in before and b.type == "MESH"]
        src = g.kinds[name]
        assert len(back) == 1 and len(back[0].data.vertices) == len(src.data.vertices), "%s reads back wrong" % name
        got = [back[0].matrix_world @ v.co for v in back[0].data.vertices]     # as it stands: its own axes are the file's
        off = max(abs(f(q[i] for q in got) - f(v.co[i] for v in src.data.vertices)) for f in (min, max) for i in range(3))
        assert off < 0.001, "%s reads back %.3f m out" % (name, off)
        for b in back: bpy.data.objects.remove(b, do_unlink=True)
    with open(os.path.join(g.models, "Prologue_meshes.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(units="centimetres, Z up; each mesh at its row's origin in Tools/levels/build_prologue.py, facing +X", meshes=man), fh, indent=1)
    for n, m in sorted(man.items()):
        print("  %-28s %5d tris  %s" % (n, m["tris"], " x ".join("%.0f" % v for v in m["size_cm"])))
    print("%d meshes, %d triangles; every one read back whole" % (len(man), sum(m["tris"] for m in man.values())))
    return man


def _darken(g):
    import numpy as np
    from PIL import Image
    path = os.path.join(g.textures, "T_Prologue_Dark_BaseColor.png")
    a = np.asarray(Image.open(path).convert("RGB"), float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    lum = lin @ np.array([0.2126, 0.7152, 0.0722])
    lin *= DARK_MAX * 0.6 / float(np.percentile(lum, 99.5))
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    Image.fromarray(np.uint8(np.round(np.clip(s, 0, 1) * 255))).save(path)
    top = float(np.percentile(lin @ np.array([0.2126, 0.7152, 0.0722]), 99.5))
    assert top <= DARK_MAX, "the hole's dark is %.4f" % top
    for img in g.bpy.data.images:
        if os.path.basename(img.filepath_raw) == os.path.basename(path):
            img.reload()
    g.baked_floor["M_Prologue_Dark"] = top


def main():
    a = sys.argv
    if "--bite" in a:
        sys.exit(0 if bite() else 1)
    if "--build" not in a and "--check" not in a:
        print(__doc__); return
    P = pieces()
    miss = misses(P) + _tri_misses(P)
    if miss:
        print("FAILED:\n  " + "\n  ".join(miss)); sys.exit(1)
    print("checked: %d meshes, the plan's own; %d triangles" % (len(P), sum(tris(p) for p in P.values())))
    if "--build" in a:
        build(fast="--fast" in a, out=os.path.abspath(a[a.index("--out") + 1]) if "--out" in a else None)


if __name__ == "__main__":
    main()
