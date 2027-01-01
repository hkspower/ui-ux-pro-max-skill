"""
The open world's seven city districts, as real 3D (2026-10-03, Riyadh).

Asked as "make the game full 3d map not 2d", settled with the author as the
Unreal build and "a richer 3D world": real 3D buildings, height and detail.
The souq (build_souq.py) and the stone island (build_island.py) were already
modelled; the other seven districts of L_AlHalqa_World -- the gym, the fish
market, the towers, the marina, the highway, the desert camp and the two
arenas -- were engine cubes and cylinders, one per plot, in their theme's
colour.

WHAT THIS BUILDS. Nothing is moved. build_world.plan() still decides every
plot -- where, how big, which way, what kind -- and every check it holds
the world to still holds, because every piece built here stands inside its
own plot's box (check() below). What changes is what stands on a plot: a
tower block is floors and slabs, a window grid (some lit), balconies, a
parapet, water tanks and plant on the roof; a high-rise a glass curtain on
a mullion grid with a crown and a mast; a gym hall brick with pilasters, a
roller door, high windows and a sawtooth roof; a fish shed posts and a
pitched iron roof over crates; a dock crane a lattice tower, a cab and a
jib; and so on for all 21 kinds the seven themes use (KINDS).

HOW. Every builder is pure Python: it returns primitives -- boxes, prisms,
cylinders, rocks, sand banks -- in the plot's own frame, centimetres, and
check() runs on those without Blender. Inside Blender (`--build`), each
district's primitives are merged, by sector (SECTORS round its middle, so
the engine can cull them), into one static mesh per sector with a material
slot per surface, baked with the souq's procedural materials (its
weathering, its ink floor) and written as Content/Models/City/
SM_City_<Stage>_<k>.fbx with Content/Textures/City/, plus a manifest
(City_placement.json). build_world.py, in the editor, places each sector
mesh at its district's middle and turns the old cubes into invisible
collision: the game still collides with exactly what it did.

    python3 Tools/blender/build_city.py --check       the plan's checks (no Blender)
    python3 Tools/blender/build_city.py --bite        each check broken once
    python3 Tools/blender/build_city.py --build [--fast]   meshes, materials, FBX, scenes/City.blend
    python3 Tools/blender/build_city.py --render [--samples 32]   each district through the anime look

Unverified, like the rest of the editor half: no engine has imported a
sector mesh. The colours are Unreal-only (the browser draws no buildings
like these) and go through the souq's one weathering, held at the ink floor.
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PROJECT, "Tools", "levels"))

import build_souq as BS   # noqa: E402
import build_world as BW  # noqa: E402

MODELS = os.path.join(PROJECT, "Content", "Models", "City")
TEXTURES = os.path.join(PROJECT, "Content", "Textures", "City")
RENDERS = os.path.join(PROJECT, "Docs", "renders")
SECTORS = 8
SLACK_CM = 2.0                  # a piece may stand this far outside its plot (rounding)
FLOOR_CM = 320.0                # one storey
BAY_CM = 300.0                  # one window bay
LIT_SHARE = (0.12, 0.40)        # of a block's windows, how many burn at night

# ------------------------------------------------------------- the surfaces
# The city's materials, the souq's material kinds over Unreal-only colours
# (the browser draws no such buildings), weathered by build_souq._worn and
# held at the ink floor like every other surface in the world.
CITY = {
    "M_City_Concrete":  ("plaster", dict(hex=("#8d8a83", "#6f6c66"), soot=True)),
    "M_City_Brick":     ("brick", dict(hex=("#7a3e2b", "#5e2f22", "#8a8378"), soot=True)),
    "M_City_Plaster":   ("plaster", dict(hex=("#b9b6ac", "#9c988c"), soot=True)),
    "M_City_Steel":     ("iron", dict(hex=("#4f5660", "#5c4a40"))),          # patina, not leopard rust (2026-12-31)
    "M_City_Rust":      ("iron", dict(hex=("#4a3a30", "#7a4a2a"))),          # a burnt-out car's
    "M_City_Corrugated": ("corrug", dict(hex=("#5d7476", "#6b5446"))),
    "M_City_Glass":     ("window", dict(hex=("#364d69", "#3c5673"))),       # lifted 2026-12-31: a day reflection
    "M_City_Lit":       ("lit", dict(hex=("#ffcf8a",))),
    "M_City_Canvas":    ("cloth0", dict(hex=("#3f3833",))),                  # lifted to the ink floor 2026-12-31
    "M_City_Stone":     ("mud", dict(hex=("#8b7a63", "#6c5d4b"), soot=False)),
    "M_City_Dune":      ("dune", dict(hex=(BW.THEME_GROUND["Desert"][0], "#d1b386"))),
    "M_City_Seat":      ("plaster", dict(hex=("#3f4f73", "#34425f"), soot=False)),
    "M_City_Lamp":      ("lamp", dict(hex=("#fff2d6",))),
    "M_City_Wood":      ("wood", dict(hex=("#6b4f36", "#4e3826"))),
    "M_City_Sadu":      ("cloth0", dict(hex=("#6e3427",))),                  # a Bedouin weave's muted red
}


def _hex_at(c, y):
    """Linear colour c brought to luminance y, its hue kept, as an sRGB hex
    rounded up so it never comes out under y."""
    s = y / max(BS._luma(c), 1e-9)

    def srgb(v):
        v = min(1.0, v * s)
        return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1.0 / 2.4) - 0.055
    return "#%02x%02x%02x" % tuple(min(255, int(math.ceil(srgb(v) * 255.0 - 1e-6))) for v in c[:3])


# THE STREET AND THE GROUND (2026-12-31, "improve visual"): each themed
# district's paving and ground, drawn as real surfaces -- concrete slabs,
# boards, asphalt, packed grit, sand -- in the theme's own pair
# (build_world.THEME_GROUND, the browser's), the street at least 1.3 times its
# ground. The browser paints five of them night-dark; by day their ground is
# held at DAY_FLOOR and taken part of the way to grey. At the ink floor a
# tower's or a stand's shadow went near-black (11.7 % of the Abraj Al-Malih map
# view under L* 16, the rule allows 5 %).
SURFACES = dict(Gym=("slab", "grit"), Fishmarket=("planks", "grit"), Towers=("slab", "grit"),
                Marina=("planks", "grit"), Highway=("asphalt", "grit"), Desert=("sand", "sand"),
                Arena=("planks", "grit"))
TILE_M = dict(Street=4.0, Ground=8.0)          # metres a tile
UNIT_M = dict(slab=2.0, planks=0.25)           # a slab's side, a board's width
DAY_FLOOR = 0.145                              # linear luminance
DAY_GREY = 0.45                                # ... so a lifted navy does not glow


def _floor_rows():
    out = {}
    floor = BS.ink_hold()
    for th, (street, ground) in SURFACES.items():
        pave, soil = (BS._lin(BS._hex(h))[:3] for h in BW.THEME_GROUND[th])
        if BS._luma(soil) < DAY_FLOOR:
            pave, soil = ([v + (BS._luma(c) - v) * DAY_GREY for v in c] for c in (pave, soil))
        g = max(BS._luma(soil), DAY_FLOOR)
        p = max(BS._luma(pave), 1.3 * g)
        for part, kind, c, y in (("Street", street, pave, p), ("Ground", ground, soil, g)):
            # the body, its variation, the joints and dark patches, the light stones
            k = (1.03, 0.86, 1.22, 0.72) if kind == "sand" else (1.08, 0.90, 0.68, 1.35)
            out["M_City_%s%s" % (th, part)] = (kind, dict(hex=tuple(_hex_at(c, max(floor, y * m)) for m in k),
                                                           tile=TILE_M[part], unit=UNIT_M.get(kind, 1.0)))
    return out


CITY.update(_floor_rows())
MATS = tuple(CITY)

_souq_tones = BS.tones


def city_tones(name):
    """build_souq.tones, with what the souq's material kinds read and only
    its own rows carry: a mortar (the third colour, or the souq's MORTAR
    of the second) and a soot (the souq's SOOT dark of the first)."""
    out = _souq_tones(name)
    if name in CITY:
        cols = BS.palette(name)
        out.setdefault("mortar", cols[2] if len(cols) > 2 else BS._toward(cols[min(1, len(cols) - 1)], BS.MORTAR))
        out.setdefault("soot", BS._toward(cols[0], BS.SOOT["dark"]))
    return out


BS.tones = city_tones
EMISSIVE = ("M_City_Lit", "M_City_Lamp")          # what burns at night: exempt from the floor


# ------------------------------------------------------------- primitives
def box(lx, ly, z0, w, d, h, m, yaw=0.0, batter=0.0):
    return dict(t="box", lx=lx, ly=ly, z0=z0, w=w, d=d, h=h, m=m, yaw=yaw, batter=batter)


def prism(lx, ly, z0, w, d, h, m, yaw=0.0, ridge=0.5):
    """A gable along local X: w along the ridge, d across, h to the ridge;
    `ridge` 0..1 where across the ridge stands (0.5 a gable, 1 a lean-to)."""
    return dict(t="prism", lx=lx, ly=ly, z0=z0, w=w, d=d, h=h, m=m, yaw=yaw, ridge=ridge)


def cyl(lx, ly, z0, r, h, m, r_top=None, segs=16):
    return dict(t="cyl", lx=lx, ly=ly, z0=z0, r=r, h=h, m=m, r_top=r if r_top is None else r_top, segs=segs)


def rock(lx, ly, z0, rx, ry, rz, m, seed):
    return dict(t="rock", lx=lx, ly=ly, z0=z0, rx=rx, ry=ry, rz=rz, m=m, seed=seed)


def bank(lx, ly, z0, rx, ry, h, m, ph1, ph2):
    """A sand bank along local Y: rx its half width across, ry its half length,
    h its highest; `ph1` and `ph2` (0-1) set how its crest rises and wanders."""
    return dict(t="bank", lx=lx, ly=ly, z0=z0, rx=rx, ry=ry, h=h, m=m, ph1=ph1, ph2=ph2)


def bar(a, b, r, m):
    """A thin straight member from point a to point b (x, y, z, local cm):
    a crane's lattice, a stay, a pole."""
    return dict(t="bar", a=a, b=b, r=r, m=m)


def h01(*k):
    return BW.hash01(int(sum((i + 1) * 7919 * v for i, v in enumerate(k))) % 2147483647)


# ------------------------------------------------------------- the kinds
# Each builder: (W, D, H, seed) in cm, the plot's own frame -- X along its
# width, Y along its depth, Z up from the ground, the middle at (0, 0) --
# and returns its primitives. `post` kinds get W = D = the post's diameter.

def _facade(W, D, H, floors_from, floor_h, wall, seed, lit=True, inset=8.0, sides=(0, 1, 2, 3), balcony=0.0):
    """A window grid on every side asked: per storey, per bay, a dark pane
    proud of the wall, some lit; slab bands between storeys."""
    out = []
    n_fl = int((H - floors_from) // floor_h)        # whole storeys only: none if there is no room for one
    for side in sides:
        along = W if side in (0, 2) else D
        n_bay = max(1, int(along // BAY_CM))
        bay = along / n_bay
        for f in range(n_fl):
            z = floors_from + f * floor_h
            out.append(_on_side(side, W, D, 0.0, along, 18.0, z - 10.0, 20.0, wall, proud=10.0))   # the slab band
            for b in range(n_bay):
                u = -along / 2 + bay * (b + 0.5)
                lit_here = lit and h01(seed, side, f, b) < 0.27
                m = "M_City_Lit" if lit_here else "M_City_Glass"
                out.append(_on_side(side, W, D, u, bay * 0.62, 6.0, z + 70.0, floor_h * 0.52, m, proud=3.0))
                if balcony and h01(seed, side, f, b, 9) < balcony and f > 0:
                    out.append(_on_side(side, W, D, u, bay * 0.8, 110.0, z, 14.0, wall, proud=110.0))
                    out.append(_on_side(side, W, D, u, bay * 0.8, 6.0, z + 14.0, 90.0, "M_City_Steel", proud=110.0))
    return out


def _on_side(side, W, D, u, length, depth, z0, h, m, proud):
    """A slab on one face of a W x D footprint: `u` along the face, standing
    `proud` out from the wall but never past the plot (it is cut back in
    by the same amount: the wall itself steps in)."""
    hw, hd = W / 2.0, D / 2.0
    off = -proud + depth / 2.0
    if side == 0:   return box(u, -hd - off, z0, length, depth, h, m)
    if side == 2:   return box(u, hd + off, z0, length, depth, h, m)
    if side == 1:   return box(hw + off, u, z0, depth, length, h, m)
    return box(-hw - off, u, z0, depth, length, h, m)


def k_block(W, D, H, s):
    """A tower block: the body stepped in to leave room for balconies, a
    window grid, slab bands, a parapet, water tanks and plant on the roof."""
    inset = 120.0
    bw, bd = W - 2 * inset, D - 2 * inset
    roof = H - 160.0
    # rendered, bare concrete or brick: a street is not one colour
    wall = ("M_City_Plaster", "M_City_Concrete", "M_City_Brick")[int(h01(s, 7) * 2.999)]
    out = [box(0, 0, 0, bw, bd, roof, wall)]
    out += _facade(bw, bd, roof, 40.0, FLOOR_CM, wall, s, balcony=0.35)
    out += [box(0, 0, roof, bw, bd, 110.0, wall)]          # parapet ring as a cap
    # the ground floor: a plinth, a door on each long side under an awning
    out.append(box(0, 0, 0, bw + 12.0, bd + 12.0, 45.0, "M_City_Stone"))
    for side in (0, 2):
        u = (h01(s, side) - 0.5) * bw * 0.4
        out.append(_on_side(side, bw, bd, u, 130.0, 10.0, 0.0, 240.0, "M_City_Steel", proud=10.0))
        out.append(_on_side(side, bw, bd, u, 260.0, 96.0, 262.0, 12.0, "M_City_Canvas", proud=96.0))
    out += [box(0, 0, roof + 110.0, bw - 60.0, bd - 60.0, 10.0, "M_City_Steel")]
    for i in range(2):
        out.append(cyl((i - 0.5) * bw * 0.4, bd * 0.15, roof + 120.0, 70.0, 40.0 if H < 300 else 150.0 - 110.0, "M_City_Steel"))
    out.append(box(-bw * 0.25, -bd * 0.2, roof + 120.0, 140.0, 90.0, 40.0, "M_City_Steel"))
    return out


def k_tower(W, D, H, s):
    """A high-rise: a glass curtain on a grid of mullions and spandrels, a
    stepped crown, a mast."""
    w, d = W * 0.86, D * 0.86
    crown = H * 0.90
    out = [box(0, 0, 0, w, d, crown, "M_City_Glass")]
    # spandrels every storey, mullions every bay, proud of the glass
    n_fl = int(crown // 360.0)
    for f in range(1, n_fl):
        out.append(box(0, 0, f * 360.0 - 12.0, w + 16.0, d + 16.0, 24.0, "M_City_Steel"))
    for side in range(4):
        along = w if side in (0, 2) else d
        n = max(2, int(along // 150.0))
        for k in range(1, n):
            u = -along / 2 + along * k / n
            out.append(_on_side(side, w + 16.0, d + 16.0, u, 10.0, 10.0, 0.0, crown, "M_City_Steel", proud=0.0))
    # lit floors, a few whole bands of them
    for f in range(1, n_fl):
        if h01(s, f) < 0.18:
            out.append(box(0, 0, f * 360.0 + 60.0, w + 4.0, d + 4.0, 200.0, "M_City_Lit"))
    out.append(box(0, 0, crown, w * 0.7, d * 0.7, (H - crown) * 0.55, "M_City_Concrete"))
    out.append(box(0, 0, crown + (H - crown) * 0.55, w * 0.4, d * 0.4, (H - crown) * 0.25, "M_City_Steel"))
    out.append(cyl(0, 0, crown + (H - crown) * 0.8, 12.0, (H - crown) * 0.2, "M_City_Steel", r_top=4.0, segs=8))
    return out


def k_hoarding(W, D, H, s):
    """A building site's hoarding round the rim: posts and long panels along
    it (local Y), the panels on the district's side (-X), a top rail."""
    out = []
    n = max(2, int(D // 240.0))
    for i in range(n + 1):
        out.append(box(0, -D / 2 + 6 + (D - 12) * i / n, 0, 12.0, 12.0, H, "M_City_Wood"))
    for i in range(n):
        y = -D / 2 + (i + 0.5) * D / n
        out.append(box(-8.0, y, 10.0, 4.0, D / n - 8.0, H - 20.0, "M_City_Corrugated" if h01(s, i) < 0.5 else "M_City_Wood"))
    out.append(box(0, 0, H - 10.0, 10.0, D, 10.0, "M_City_Steel"))
    return out


def k_hall(W, D, H, s):
    """A gym hall: brick walls between pilasters, a roller door and a man
    door on the front (local -Y), a band of high windows, a sawtooth roof."""
    eaves = H * 0.72
    out = [box(0, 0, 0, W - 40.0, D - 40.0, eaves, "M_City_Brick")]
    n = max(2, int(W // 400.0))
    for i in range(n + 1):
        x = -W / 2 + 25 + (W - 50) * i / n
        out += [box(x, -D / 2 + 20, 0, 50.0, 40.0, eaves, "M_City_Brick"),
                box(x, D / 2 - 20, 0, 50.0, 40.0, eaves, "M_City_Brick")]
    out.append(_on_side(0, W - 40, D - 40, 0.0, min(420.0, W * 0.35), 12.0, 0.0, min(380.0, eaves * 0.7), "M_City_Corrugated", proud=12.0))
    out.append(_on_side(0, W - 40, D - 40, W * 0.3, 100.0, 8.0, 0.0, 220.0, "M_City_Steel", proud=8.0))
    for side in (0, 1, 2, 3):
        along = (W if side in (0, 2) else D) - 40
        k = max(2, int(along // 260.0))
        for i in range(k):
            u = -along / 2 + along * (i + 0.5) / k
            m = "M_City_Lit" if h01(s, side, i) < 0.22 else "M_City_Glass"
            out.append(_on_side(side, W - 40, D - 40, u, along / k * 0.7, 6.0, eaves - 170.0, 110.0, m, proud=4.0))
    teeth = max(2, int(D // 500.0))
    for i in range(teeth):
        y = -D / 2 + 20 + (D - 40) * (i + 0.5) / teeth
        out.append(prism(0, y, eaves, W - 40.0, (D - 40) / teeth, H - eaves, "M_City_Corrugated", yaw=0.0, ridge=1.0))
    return out


def k_chimney(W, D, H, s):
    """A works chimney: a tapering brick stack, steel bands, a cap."""
    r = W / 2.0
    out = [cyl(0, 0, 0, r, H - 40.0, "M_City_Brick", r_top=r * 0.7, segs=20)]
    for z in range(400, int(H - 200), 500):
        rr = r - (r - r * 0.7) * z / (H - 40)
        out.append(cyl(0, 0, float(z), rr + 4.0, 20.0, "M_City_Steel", segs=20))
    out.append(cyl(0, 0, H - 40.0, r * 0.74, 40.0, "M_City_Concrete", segs=20))
    return out


def k_wall(W, D, H, s):
    """A yard wall round the rim (local Y): brick between piers, a concrete
    coping."""
    out = [box(0, 0, 0, W * 0.6, D, H - 20.0, "M_City_Brick")]
    n = max(2, int(D // 300.0))
    for i in range(n + 1):
        out.append(box(0, -D / 2 + 25 + (D - 50) * i / n, 0, W, 50.0, H - 20.0, "M_City_Brick"))
    out.append(box(0, 0, H - 20.0, W, D, 20.0, "M_City_Concrete"))
    return out


def k_shed(W, D, H, s):
    """A fish-market shed: posts, an open front, a back wall, a pitched
    corrugated roof, crates and a counter under it."""
    eaves = H * 0.68
    out = []
    for ix in (-1, 1):
        for iy in (-1, 1):
            out.append(box(ix * (W / 2 - 15), iy * (D / 2 - 15), 0, 20.0, 20.0, eaves, "M_City_Steel"))
    out.append(box(0, D / 2 - 15, 0, W - 30.0, 12.0, eaves, "M_City_Corrugated"))
    out.append(prism(0, 0, eaves, W, D, H - eaves, "M_City_Corrugated"))
    out.append(box(0, -D * 0.15, 0, W * 0.7, 70.0, 95.0, "M_City_Wood"))
    for i in range(3):
        if h01(s, i) < 0.7:
            out.append(box(-W * 0.35 + i * W * 0.3, D * 0.25, 0, 60.0, 50.0, 45.0 + 45.0 * h01(s, i, 2), "M_City_Wood"))
    return out


def k_crane(W, D, H, s):
    """A dock crane on its plot's post: four legs of a lattice tower, its
    braces, a cab, a jib out over the quay and a counterweight."""
    r = W / 2.0 - 10.0
    out = []
    corners = [(-r, -r), (r, -r), (r, r), (-r, r)]
    top = H * 0.78
    for x, y in corners:
        out.append(bar((x, y, 0.0), (x * 0.6, y * 0.6, top), 9.0, "M_City_Steel"))
    for k in range(6):
        z0, z1 = max(top * k / 6, 8.0), top * (k + 1) / 6     # the lowest brace clear of the ground
        f0, f1 = 1.0 - 0.4 * k / 6, 1.0 - 0.4 * (k + 1) / 6
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            out.append(bar((a[0] * f0, a[1] * f0, z0), (b[0] * f1, b[1] * f1, z1), 5.0, "M_City_Steel"))
    out.append(box(0, 0, top, r * 1.4, r * 1.4, 180.0, "M_City_Corrugated"))
    out.append(box(0, 0, top + 180.0, r * 1.5, r * 1.5, 12.0, "M_City_Steel"))
    span = r * 0.95
    out.append(bar((-span, 0.0, top + 200.0), (span, 0.0, top + 200.0), 14.0, "M_City_Steel"))
    out.append(bar((0.0, 0.0, H - 20.0), (span, 0.0, top + 200.0), 6.0, "M_City_Steel"))
    out.append(bar((0.0, 0.0, H - 20.0), (-span, 0.0, top + 200.0), 6.0, "M_City_Steel"))
    out.append(box(-span + 40.0, 0, top + 150.0, 70.0, 70.0, 60.0, "M_City_Concrete"))
    return out


def k_quay(W, D, H, s):
    """A quay edge round the rim (local Y): a concrete wall, a timber fender
    on the district's side (-X), bollards along the top."""
    out = [box(6.0, 0, 0, W - 12.0, D, H - 50.0, "M_City_Concrete"),
           box(0, 0, H - 50.0, W, D, 10.0, "M_City_Steel"),
           box(-W / 2 + 6, 0, 20.0, 12.0, D, H * 0.5, "M_City_Wood")]
    n = max(1, int(D // 300.0))
    for i in range(n):
        out.append(cyl(0, -D / 2 + (i + 0.5) * D / n, H - 40.0, 14.0, 40.0, "M_City_Steel", segs=10))
    return out


def _framed(panes):
    """A wide pane gets a bar down it and one across, so it reads as a window
    and not as a hoarding (by day a single lit one looked like a screen)."""
    bars = []
    for q in panes:
        if q["m"] not in ("M_City_Glass", "M_City_Lit") or max(q["w"], q["d"]) <= 140.0:
            continue
        x = q["w"] > q["d"]                             # on the front or the back
        bars.append(box(q["lx"], q["ly"], q["z0"], 8.0 if x else q["w"] + 4.0, q["d"] + 4.0 if x else 8.0,
                        q["h"], "M_City_Steel"))
        bars.append(box(q["lx"], q["ly"], q["z0"] + q["h"] * 0.7, q["w"] if x else q["w"] + 4.0,
                        q["d"] + 4.0 if x else q["d"], 7.0, "M_City_Steel"))
    return panes + bars


def k_front(W, D, H, s):
    """A marina front: a glazed ground floor behind piers, an awning, a
    plaster upper floor with windows, a sign band, a roof rail."""
    gf = min(380.0, H * 0.5)
    out = [box(0, 20, 0, W - 20.0, D - 60.0, H - 60.0, "M_City_Plaster")]
    n = max(2, int(W // 320.0))
    for i in range(n):
        x = -W / 2 + 10 + (W - 20) * (i + 0.5) / n
        m = "M_City_Lit" if h01(s, i) < 0.45 else "M_City_Glass"
        pw = (W - 20) / n * 0.8
        out.append(box(x, -D / 2 + 34, 20.0, pw, 8.0, gf - 60.0, m))
        out.append(box(x, -D / 2 + 29, 20.0, 7.0, 4.0, gf - 60.0, "M_City_Steel"))                     # the shop front's
        out.append(box(x, -D / 2 + 29, 20.0 + (gf - 60.0) * 0.72, pw, 4.0, 7.0, "M_City_Steel"))       # frame across it
    out.append(box(0, -D / 2 + 30, gf - 30.0, W - 20.0, 60.0, 50.0, "M_City_Steel"))     # the sign band
    out.append(box(0, -D / 2 + 30, gf - 70.0, W - 40.0, 60.0, 10.0, "M_City_Canvas"))   # the awning
    # a low front still has one storey of windows: above its sign band where
    # there is 1.5 m for one, and on its sides and back (the body stands 20
    # back of the middle) -- from the street it is as often them that shows
    body = H - 60.0
    up = body - gf - 20.0
    out += _framed(_facade(W - 20.0, D - 60.0, body, gf + 20.0, min(FLOOR_CM, up) if up >= 150.0 else FLOOR_CM,
                           "M_City_Plaster", s, sides=(0,)))
    around = [dict(q, ly=q["ly"] + 20.0) for q in
              _facade(W - 20.0, D - 60.0, body, 10.0, min(FLOOR_CM, body - 10.0), "M_City_Plaster", s + 1,
                      sides=(1, 2, 3))]
    door = _on_side(2, W - 20.0, D - 60.0, -W * 0.2, 100.0, 9.0, 0.0, 220.0, "M_City_Steel", proud=9.0)
    door = dict(door, ly=door["ly"] + 20.0)
    # the back door takes the place of the window it would have cut across
    out += _framed([q for q in around if not (q["m"] in ("M_City_Glass", "M_City_Lit") and q["z0"] < door["h"]
                                              and abs(q["ly"] - door["ly"]) < 10.0
                                              and abs(q["lx"] - door["lx"]) < (q["w"] + door["w"]) / 2.0)])
    out.append(door)
    out.append(box(0, 20, H - 60.0, W - 20.0, D - 60.0, 50.0, "M_City_Concrete"))
    # the door, between two panes, and the plant on the roof
    out.append(box(W * 0.12, -D / 2 + 33, 0.0, 110.0, 10.0, min(230.0, gf - 70.0), "M_City_Steel"))
    out.append(box(-W * 0.2, D * 0.1, H - 10.0, min(140.0, W * 0.3), 80.0, 10.0, "M_City_Steel"))
    return out


def k_mast(W, D, H, s):
    """A yacht's mast standing on the quay: the stick, its spreaders, the
    stays to the deck, the boom."""
    out = [cyl(0, 0, 0, 9.0, H, "M_City_Steel", r_top=5.0, segs=10)]
    r = W / 2.0 - 4.0
    out.append(bar((-r * 0.7, 0.0, H * 0.62), (r * 0.7, 0.0, H * 0.62), 3.0, "M_City_Steel"))
    for x in (-r, r):
        out.append(bar((x, 0.0, 30.0), (0.0, 0.0, H - 10.0), 1.2, "M_City_Steel"))
    out.append(bar((0.0, 0.0, 180.0), (0.0, r, 190.0), 5.0, "M_City_Steel"))
    return out


def k_rail(W, D, H, s):
    """A quayside rail round the rim (local Y): posts, a top rail, two mid
    wires."""
    out = []
    n = max(2, int(D // 200.0))
    for i in range(n + 1):
        out.append(box(0, -D / 2 + 4 + (D - 8) * i / n, 0, 8.0, 8.0, H, "M_City_Steel"))
    for z, t in ((H - 6.0, 6.0), (H * 0.6, 2.0), (H * 0.3, 2.0)):
        out.append(box(0, 0, z, t, D, t, "M_City_Steel"))
    return out


def k_wreck(W, D, H, s):
    """A burnt-out car on the highway: the shell, a caved cabin, no glass,
    the wheels gone to rims."""
    L, Wd = W, D * 0.55
    body = min(H * 0.55, 90.0)
    cab = min(H - body, 60.0)
    out = [box(0, 0, 25.0, L * 0.92, Wd, body - 25.0, "M_City_Rust"),
           box(-L * 0.05, 0, body, L * 0.45, Wd * 0.88, cab, "M_City_Rust", batter=8.0)]
    for side in (-1, 1):                    # the glass is gone: dark holes
        out.append(box(-L * 0.05, side * (Wd * 0.44 - 2.0), body + 8.0, L * 0.45 - 30.0, 4.0, cab - 18.0, "M_City_Glass"))
        out.append(box(-L * 0.05 + side * (L * 0.225 - 2.0), 0, body + 8.0, 4.0, Wd * 0.88 - 26.0, cab - 18.0, "M_City_Glass"))
    for ix in (-1, 1):
        for iy in (-1, 1):
            x = ix * L * 0.3
            out.append(bar((x, iy * (Wd / 2 - 12.0), 21.0), (x, iy * (Wd / 2 + 2.0), 21.0), 21.0, "M_City_Steel"))
    return out


def k_pylon(W, D, H, s):
    """A transmission pylon: four legs tapering to a waist, cross-arms."""
    r = W / 2.0 - 6.0
    out = []
    corners = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for x, y in corners:
        out.append(bar((x, y, 0.0), (x * 0.2, y * 0.2, H * 0.92), 6.0, "M_City_Steel"))
    for k in range(5):
        z = H * 0.92 * (k + 1) / 6
        f = 1.0 - 0.8 * (k + 1) / 6
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            out.append(bar((a[0] * f, a[1] * f, z), (b[0] * f, b[1] * f, z), 3.0, "M_City_Steel"))
    for z in (H * 0.7, H * 0.85):
        out.append(bar((-r, 0.0, z), (r, 0.0, z), 5.0, "M_City_Steel"))
    out.append(bar((0.0, 0.0, H * 0.92), (0.0, 0.0, H), 4.0, "M_City_Steel"))
    return out


def k_barrier(W, D, H, s):
    """A jersey barrier run round the rim (local Y): a wide foot, a narrow
    stem, the joins."""
    out = []
    n = max(1, int(D // 300.0))
    for i in range(n):
        y = -D / 2 + (i + 0.5) * D / n
        out.append(box(0, y, 0, W * 0.7, D / n - 6.0, H * 0.25, "M_City_Concrete"))
        out.append(box(0, y, H * 0.25, W * 0.35, D / n - 6.0, H * 0.75, "M_City_Concrete", batter=4.0))
    return out


def k_tent(W, D, H, s):
    """A Bedouin tent: goat-hair cloth on poles -- a pitched roof from the
    eaves up, a back wall and two sides, the front open, a rug inside and the
    guy ropes pegged out. It was one solid wedge until 2026-12-31."""
    eaves, w, d = H * 0.52, W * 0.86, D * 0.80
    out = [prism(0, 0, eaves, w, d, H * 0.96 - eaves, "M_City_Canvas", ridge=0.5),
           box(0, d / 2 - 4.0, 0.0, w, 8.0, eaves, "M_City_Canvas"),
           box(0, 0.0, 0.0, w * 0.8, d * 0.72, 3.0, "M_City_Seat")]          # the rug
    for x in (-w / 2 + 4.0, w / 2 - 4.0):
        out.append(box(x, d * 0.12, 0.0, 8.0, d * 0.76, eaves, "M_City_Canvas"))
    for i in range(3):
        x = -w / 2 + 14.0 + i * (w - 28.0) / 2.0
        out.append(cyl(x, -d / 2 + 8.0, 0.0, 5.0, eaves, "M_City_Wood", segs=8))
        out.append(cyl(x, 0.0, 0.0, 5.0, H * 0.96, "M_City_Wood", segs=8))
    for x in (-w / 2 + 14.0, w / 2 - 14.0):
        out.append(bar((x, -d / 2 + 8.0, eaves - 6.0), (x, -D / 2 + 8.0, 2.0), 1.5, "M_City_Wood"))
    # the sadu weave: a red band with a pale line round the walls, and a
    # valance over the open front
    out += [box(0, d / 2 + 1.0, eaves * 0.45, w - 2.0, 2.0, eaves * 0.22, "M_City_Sadu"),
            box(0, d / 2 + 2.5, eaves * 0.54, w - 2.0, 1.0, eaves * 0.04, "M_City_Plaster"),
            box(0, -d / 2 + 1.0, eaves - 24.0, w, 2.0, 24.0, "M_City_Sadu"),
            box(0, -d / 2 - 0.5, eaves - 15.0, w, 1.0, 4.0, "M_City_Plaster")]
    for side in (-1, 1):
        x = side * (w / 2 + 1.0)
        out += [box(x, d * 0.12, eaves * 0.45, 2.0, d * 0.76, eaves * 0.22, "M_City_Sadu"),
                box(x + side * 1.5, d * 0.12, eaves * 0.54, 1.0, d * 0.76, eaves * 0.04, "M_City_Plaster")]
    return out


def k_lamp(W, D, H, s):
    """A street lamp: a concrete foot, a steel post, an arm out over the
    street (local +X) and a lamp head on it, unlit by day."""
    r = W / 2.0
    return [box(0, 0, 0, r * 1.5, r * 1.5, 16.0, "M_City_Concrete"),
            cyl(0, 0, 16.0, r * 0.55, 40.0, "M_City_Steel", segs=12),
            cyl(0, 0, 56.0, r * 0.36, H - 96.0, "M_City_Steel", r_top=r * 0.26, segs=10),
            bar((0.0, 0.0, H - 42.0), (13.0, 0.0, H - 18.0), 2.5, "M_City_Steel"),
            box(12.0, 0, H - 56.0, 15.0, 15.0, 5.0, "M_City_Steel"),
            box(12.0, 0, H - 51.0, 13.0, 13.0, 30.0, "M_City_Plaster"),
            box(12.0, 0, H - 21.0, 19.0, 19.0, 7.0, "M_City_Steel")]


def k_lantern(W, D, H, s):
    """The desert camp's lantern post: a wooden post footed in stones, a peg
    out toward the path (local +X), a hurricane lantern hung from it."""
    out = []
    for i in range(3):
        a = 2.0 * math.pi * (i + 0.4 * h01(s, i)) / 3.0
        out.append(rock(8.0 * math.cos(a), 8.0 * math.sin(a), 0.0, 8.0, 8.0, 11.0, "M_City_Stone", s + i))
    hang = H * 0.68
    out += [cyl(0, 0, 0, 5.5, H * 0.78, "M_City_Wood", r_top=4.0, segs=8),
            bar((0.0, 0.0, H * 0.74), (17.0, 0.0, H * 0.74), 2.5, "M_City_Wood"),
            bar((14.0, 0.0, H * 0.74), (14.0, 0.0, hang), 0.8, "M_City_Steel"),
            box(14.0, 0, hang - 6.0, 14.0, 14.0, 6.0, "M_City_Steel"),
            box(14.0, 0, hang - 30.0, 11.0, 11.0, 24.0, "M_City_Plaster"),
            box(14.0, 0, hang - 35.0, 14.0, 14.0, 5.0, "M_City_Steel")]
    return out


def k_rock(W, D, H, s):
    """A desert outcrop: two or three weathered stones."""
    # squat, as a weathered outcrop is: no taller than it is wide
    H = min(H, 0.8 * min(W, D))
    out = [rock(0, 0, 0.0, W * 0.42, D * 0.38, H, "M_City_Stone", s)]
    if h01(s, 1) < 0.7:
        out.append(rock(W * 0.22, -D * 0.18, 0.0, W * 0.2, D * 0.18, H * 0.5, "M_City_Stone", s + 1))
    return out


def k_dune(W, D, H, s):
    """A dune bank along the camp's edge (local Y): one ridge of sand the length
    of the plot, its crest rising, falling and wandering, low at the ends so
    neighbours read as one bank. (Until 2026-12-31 it was domes, which read as
    loaves.)"""
    return [bank(0.0, 0.0, 0.0, W * 0.5, D * 0.5, H * (0.55 + 0.3 * h01(s, 0)), "M_City_Dune",
                 h01(s, 1), h01(s, 2))]


def k_seating(W, D, H, s):
    """Arena stands: tiers stepping up away from the district's middle (local
    +X faces it), a bench plank on each, split by an aisle of half steps, and
    a back wall. (Until 2026-12-31 the tiers ran sideways, and the benches
    were solid blue blocks with one block through the front: from the street
    they read as cubes.)"""
    tiers = max(3, int(H // 60.0))
    rise, run = H / tiers, W / tiers
    gap = 90.0
    half = (D - 20.0 - gap) / 2.0
    out = []
    for t in range(tiers):
        x = W / 2 - (t + 0.5) * run
        top = H * t / tiers + rise * 0.6
        out.append(box(x, 0, 0.0, run, D, top, "M_City_Concrete"))
        seat_x = x + run * 0.12
        for side in (-1, 1):
            y = side * (gap / 2 + half / 2)
            out.append(box(seat_x, y, top, run * 0.12, half, 12.0, "M_City_Steel"))        # the bench's iron
            out.append(box(seat_x, y, top + 12.0, run * 0.42, half, 7.0, "M_City_Seat"))   # its plank
        out.append(box(x + run * 0.36, 0, top, run * 0.28, gap - 20.0, rise * 0.35, "M_City_Concrete"))   # the aisle's half step
    out.append(box(-W / 2 + 10, 0, 0, 20.0, D, H, "M_City_Concrete"))
    return out


def k_floodlight(W, D, H, s):
    """A floodlight mast: the column, a platform, the bank of lamps facing
    the floor (local -Y)."""
    r = W / 2.0
    out = [cyl(0, 0, 0, r * 0.35, H - 160.0, "M_City_Steel", r_top=r * 0.22, segs=12),
           box(0, 0, H - 170.0, r * 1.6, r * 1.2, 12.0, "M_City_Steel"),
           box(0, -r * 0.1, H - 160.0, r * 1.7, 30.0, 150.0, "M_City_Steel")]
    for i in range(3):
        for j in range(2):
            out.append(box(-r * 0.55 + i * r * 0.55, -r * 0.1 - 18.0, H - 140.0 + j * 65.0, r * 0.45, 8.0, 50.0, "M_City_Lamp"))
    return out


def k_bowl(W, D, H, s):
    """A segment of the arena's bowl round the rim (local Y): a wall with
    ribs, a gate and a window in every bay, a lit band of the concourse on the
    district's side (-X), the top tier's lip."""
    out = [box(0, 0, 0, W * 0.5, D, H - 40.0, "M_City_Concrete")]
    n = max(2, int(D // 300.0))
    for i in range(n + 1):
        out.append(box(0, -D / 2 + 20 + (D - 40) * i / n, 0, W, 40.0, H - 40.0, "M_City_Concrete"))
    out.append(box(0, 0, H - 40.0, W, D, 40.0, "M_City_Steel"))
    bay = (D - 40.0) / n
    face = W * 0.25 + 2.0
    out.append(box(-face, 0, H * 0.45, 4.0, D - 40.0, 40.0, "M_City_Lit"))
    for i in range(n):
        y = -D / 2 + 20 + bay * (i + 0.5)
        out.append(box(-face, y, 0.0, 4.0, bay * 0.45, H * 0.30, "M_City_Glass"))
        out.append(box(-face, y, H * 0.62, 4.0, bay * 0.30, H * 0.14, "M_City_Glass"))
        out.append(box(face, y, 0.0, 4.0, bay * 0.35, H * 0.24, "M_City_Glass"))
    return out



KINDS = dict(block=k_block, tower=k_tower, hoarding=k_hoarding, hall=k_hall, chimney=k_chimney, wall=k_wall,
             shed=k_shed, crane=k_crane, quay=k_quay, front=k_front, mast=k_mast, rail=k_rail,
             wreck=k_wreck, pylon=k_pylon, barrier=k_barrier, tent=k_tent, rock=k_rock, dune=k_dune,
             seating=k_seating, floodlight=k_floodlight, bowl=k_bowl, lamp=k_lamp, lantern=k_lantern)
THEMES = ("Gym", "Fishmarket", "Towers", "Marina", "Highway", "Desert", "Arena")
# the least each kind is made of: one box is a cube, which is what this replaces
DETAIL = dict(block=16, tower=20, hoarding=6, hall=14, chimney=3, wall=4, shed=7, crane=20, quay=3, front=8,
              mast=4, rail=5, wreck=5, pylon=20, barrier=2, tent=12, rock=1, dune=1, seating=8, floodlight=6, bowl=4,
              lamp=7, lantern=8)


# ------------------------------------------------------------- the plan
_SAB = set()


def pieces_of(row):
    """A plot's primitives, in its own frame (cm)."""
    post = row["shape"] == "post"
    W, D, H = (row["sx"], row["sx"], row["sz"]) if post else (row["sx"], row["sy"], row["sz"])
    s = int(abs(row["x"]) * 3 + abs(row["y"]) * 7) % 100003
    out = KINDS[row["kind"]](W, D, H, s)
    if "one_box" in _SAB:
        out = [box(0, 0, 0, W, D, H, out[0]["m"])]
    if "overhang" in _SAB and row["kind"] == "block":
        out.append(box(W * 0.6, 0, 0, W * 0.5, D, H * 0.5, "M_City_Concrete"))
    if "sunk" in _SAB and row["kind"] == "hall":
        out = [dict(p, z0=p["z0"] - 120.0) if "z0" in p else p for p in out]
    if "floating" in _SAB and row["kind"] == "shed":
        out = [dict(p, z0=p["z0"] + 80.0) if "z0" in p else p for p in out]
    if "unknown_mat" in _SAB and row["kind"] == "tower":
        out.append(box(0, 0, 0, 10, 10, 10, "M_City_Gold"))
    if "fins" in _SAB and row["kind"] == "hoarding":
        out = [dict(p, ly=p["ly"] * 0.05, d=min(p["d"], p["w"])) for p in out]
    if "dark_city" in _SAB:
        out = [dict(p, m="M_City_Glass") if p["m"] == "M_City_Lit" else p for p in out]
    return out


def _extent(p):
    """A primitive's local bounds: (x0, x1, y0, y1, z0, z1)."""
    t = p["t"]
    if t == "bar":
        # a cylinder round the line a-b: its radius reaches out square to
        # the axis, so along an axis it reaches r * sqrt(1 - (that axis's
        # share of the line)^2) -- nothing below the foot of an upright leg
        (ax, ay, az), (bx, by, bz), r = p["a"], p["b"], p["r"]
        L = max(math.dist(p["a"], p["b"]), 1e-9)
        ex, ey, ez = (r * math.sqrt(max(0.0, 1.0 - (q / L) ** 2)) for q in (bx - ax, by - ay, bz - az))
        return min(ax, bx) - ex, max(ax, bx) + ex, min(ay, by) - ey, max(ay, by) + ey, min(az, bz) - ez, max(az, bz) + ez
    if t == "cyl":
        R = max(p["r"], p["r_top"])
        return p["lx"] - R, p["lx"] + R, p["ly"] - R, p["ly"] + R, p["z0"], p["z0"] + p["h"]
    if t in ("rock", "bank"):
        rx, ry = p["rx"], p["ry"]
        hz = p["rz"] if t == "rock" else p["h"]
        return p["lx"] - rx, p["lx"] + rx, p["ly"] - ry, p["ly"] + ry, p["z0"], p["z0"] + hz
    a = math.radians(p.get("yaw", 0.0))
    c, s = abs(math.cos(a)), abs(math.sin(a))
    hw = p["w"] / 2 * c + p["d"] / 2 * s
    hd = p["w"] / 2 * s + p["d"] / 2 * c
    return p["lx"] - hw, p["lx"] + hw, p["ly"] - hd, p["ly"] + hd, p["z0"], p["z0"] + p["h"]


def city_rows(P):
    """The plots this builds on: every solid piece of the seven city
    districts whose kind is a building's, with its district."""
    rows = []
    for i, p in enumerate(P["scenery"]):
        d = p.get("district")
        if d is None or not p.get("solid") or p["kind"] not in KINDS:
            continue
        D = P["districts"][d]
        if D["stage"]["Theme"] not in THEMES:
            continue
        rows.append(dict(p, row=i))
    return rows


def plan():
    stages, world = BW.load()
    P = BW.plan(stages, world)
    rows = city_rows(P)
    out = dict(P=P, rows=rows, districts={})
    for r in rows:
        D = P["districts"][r["district"]]
        key = D["stage"]["Name"]
        dd = out["districts"].setdefault(key, dict(name=key, theme=D["stage"]["Theme"], ox=D["ox"], oy=D["oy"],
                                                    extent=D["extent"], rows=[]))
        # its sector round the district's middle
        ang = math.atan2(r["y"] - D["oy"], r["x"] - D["ox"]) % (2 * math.pi)
        r["sector"] = int(ang / (2 * math.pi) * SECTORS) % SECTORS
        r["pieces"] = pieces_of(r)
        dd["rows"].append(r)
    out["floors"] = floor_rows(P, out["districts"])
    return out


def floor_rows(P, districts):
    """Each themed district's ground disc and paving, which the city's ground
    and street meshes replace (build_world hides them, collision kept), with
    the street's own line and spurs on the district."""
    floors = []
    for idx, D in sorted(P["districts"].items()):
        d = districts.get(D["stage"]["Name"])
        if d is None or D["stage"]["Theme"] not in SURFACES:
            continue
        d["idx"] = idx
        d["path"] = D["path"]
        d["spurs"] = [s for s in D["night"]["street"] if s["width"] != BW.STREET_HALF_WIDTH * 2.0]
        if "no_spurs" in _SAB:
            d["spurs"] = []
        for i, p in enumerate(P["scenery"]):
            if p.get("district") != idx:
                continue
            part = ("Ground" if p["kind"] == "ground" else
                    "Street" if p["kind"] == D["vocab"]["paving"] and not p["solid"] else None)
            if part and not ("no_ground" in _SAB and part == "Ground"):
                floors.append(dict(row=i, kind=p["kind"], district=idx, sector=part, p=p))
    return floors


def ribbon(pts):
    """A polyline's cross-sections (x, y, mx, my, arc), cm: the point `off`
    from the centre line is (x + mx off, y + my off), off > 0 to the left,
    mitred so both edges run true through a bend."""
    pts = [pts[0]] + [b for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 1.0]
    dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in zip(pts, pts[1:])]
    out, arc = [], 0.0
    for i, (x, y) in enumerate(pts):
        if i:
            arc += math.dist(pts[i - 1], pts[i])
        a, b = dirs[max(i - 1, 0)], dirs[min(i, len(dirs) - 1)]
        mx, my = -(a[1] + b[1]), a[0] + b[0]
        n = math.hypot(mx, my) or 1.0
        mx, my = mx / n, my / n
        k = 1.0 / max(0.5, -mx * a[1] + my * a[0])
        out.append((x, y, mx * k, my * k, arc))
    return out


def along(sec, s):
    """The cross-section at arc length s, between two of ribbon()'s."""
    for a, b in zip(sec, sec[1:]):
        if a[4] <= s <= b[4]:
            t = (s - a[4]) / max(b[4] - a[4], 1e-9)
            return tuple(u + (v - u) * t for u, v in zip(a, b))
    return sec[-1]


# the street, cm over the ground disc's top: the ground a hair over the roads'
# own tops, the spurs under the street they leave, the paint over it
Z_GROUND, Z_SPUR, Z_STREET, Z_PAINT = 0.4, 1.0, 1.5, 1.75
EDGE = dict(slab=("M_City_Concrete", 16.0, 7.0), asphalt=("M_City_Concrete", 16.0, 7.0),
            planks=("M_City_Wood", 12.0, 6.0))       # a kerb or an edge beam: (surface, width, height)


def street_quads(d, kind):
    """The street of a district as quads: (surface, [4 x (x, y, z) cm], [4 x
    (u, v) tiles]). The path at STREET_HALF_WIDTH, its spurs, a kerb or an
    edge beam along the path (none where a spur leaves it), and a highway's
    lane paint. A board walk's boards run across it, everything else along."""
    half = BW.STREET_HALF_WIDTH
    tile = TILE_M["Street"] * 100.0
    road = "M_City_%sStreet" % d["theme"]
    out = []

    def uv(arc, off):
        return (-off / tile, arc / tile) if kind == "planks" else (arc / tile, off / tile)

    def band(sec, lo, hi, z, surf):
        for a, b in zip(sec, sec[1:]):
            q = ((a, lo), (b, lo), (b, hi), (a, hi))                 # counter-clockwise from above
            out.append((surf, [(s[0] + s[2] * o, s[1] + s[3] * o, z) for s, o in q], [uv(s[4], o) for s, o in q]))

    def beam(a, b, lo, hi, h, surf):
        band((a, b), lo, hi, h, surf)
        for o, flip in ((lo, False), (hi, True)):
            q = [(a, 0.0), (b, 0.0), (b, h), (a, h)]
            if flip:
                q.reverse()
            out.append((surf, [(s[0] + s[2] * o, s[1] + s[3] * o, z) for s, z in q],
                        [(s[4] / tile, z / tile) for s, z in q]))

    sec = ribbon(d["path"])
    band(sec, -half, half, Z_STREET, road)
    for k, sp in enumerate(d["spurs"]):
        band(ribbon([sp["a"], sp["b"]]), -sp["width"] / 2.0, sp["width"] / 2.0, Z_SPUR + 0.05 * k, road)

    def mouth(a, b, off):
        x = (a[0] + a[2] * off + b[0] + b[2] * off) / 2.0
        y = (a[1] + a[3] * off + b[1] + b[3] * off) / 2.0
        return any(BW.dist_to_path([sp["a"], sp["b"]], x, y) < sp["width"] / 2.0 + 20.0 for sp in d["spurs"])

    if kind in EDGE:
        surf, w, h = EDGE[kind]
        for lo, hi in ((half - w, half), (-half, -half + w)):
            for a, b in zip(sec, sec[1:]):
                if not mouth(a, b, (lo + hi) / 2.0):
                    beam(a, b, lo, hi, h, surf)
    if kind == "asphalt":
        end = sec[-1][4]
        s = 150.0
        while s < end:                                    # a dashed centre line, 3 m on 3 m off
            s1 = min(s + 300.0, end)
            sub_ = [along(sec, s)] + [c for c in sec if s < c[4] < s1] + [along(sec, s1)]
            band(sub_, -7.0, 7.0, Z_PAINT, "M_City_Plaster")
            s += 600.0
        for off in (half - 45.0, -half + 45.0):            # and the edge lines
            for a, b in zip(sec, sec[1:]):
                if not mouth(a, b, off):
                    band((a, b), off - 6.0, off + 6.0, Z_PAINT, "M_City_Plaster")
    return out


# ------------------------------------------------------------- the checks
def check(C=None):
    """What a city plot must be: built of its kind's pieces, inside its own
    box, on the ground, of known surfaces, more than a cube, lit in part at
    night; and every kind the seven themes use has a builder."""
    C = C or plan()
    fails = []
    used = {(D["stage"]["Theme"], p["kind"]) for p in C["P"]["scenery"]
            if p.get("district") is not None and p.get("solid")
            for D in [C["P"]["districts"][p["district"]]]}
    for th in THEMES:
        v = BW.VOCAB[th]
        for role in ("block", "tall", "rim"):
            k = v[role]
            if (th, k) in used and k not in KINDS:
                fails.append("%s's %s (%s) has no builder: it would stay a cube" % (th, role, k))
    if not C["rows"]:
        fails.append("no city plots found")
    lit_rooms = glass = 0
    for r in C["rows"]:
        post = r["shape"] == "post"
        W, D, H = (r["sx"], r["sx"], r["sz"]) if post else (r["sx"], r["sy"], r["sz"])
        ps = r["pieces"]
        if len(ps) < DETAIL[r["kind"]]:
            fails.append("a %s is %d pieces, under the %d that make it more than a cube" % (r["kind"], len(ps), DETAIL[r["kind"]]))
        lo_z = min(_extent(p)[4] for p in ps)
        if abs(lo_z) > SLACK_CM:
            fails.append("a %s stands %s the ground by %.0f cm" % (r["kind"], "under" if lo_z < 0 else "over", abs(lo_z)))
        for p in ps:
            x0, x1, y0, y1, z0, z1 = _extent(p)
            if post:
                if max(math.hypot(x, y) for x in (x0, x1) for y in (y0, y1)) > W / 2 * math.sqrt(2) + SLACK_CM:
                    fails.append("a %s reaches out of its post's plot" % r["kind"])
                    break
            elif x0 < -W / 2 - SLACK_CM or x1 > W / 2 + SLACK_CM or y0 < -D / 2 - SLACK_CM or y1 > D / 2 + SLACK_CM:
                fails.append("a %s's piece stands out of its plot (%.0f..%.0f x %.0f..%.0f in %.0f x %.0f)"
                             % (r["kind"], x0, x1, y0, y1, W, D))
                break
            if z0 < -SLACK_CM or z1 > H + SLACK_CM:
                fails.append("a %s's piece is taller than its plot (%.0f..%.0f of %.0f)" % (r["kind"], z0, z1, H))
                break
            if p["m"] not in CITY:
                fails.append("a %s is made of %s, which is no city surface" % (r["kind"], p["m"]))
                break
        if BW.ROLE_OF_KIND.get(r["kind"]) == "rim" and D > W:          # its long side runs round the rim
            ys = [v for p in ps for v in _extent(p)[2:4]]
            if max(ys) - min(ys) < 0.8 * D:
                fails.append("a %s stands across the rim like a fin (%.0f of its %.0f cm along it)"
                             % (r["kind"], max(ys) - min(ys), D))
        if r["kind"] in ("block", "hall", "front", "tower"):
            lit_rooms += sum(p["m"] == "M_City_Lit" for p in ps)
            glass += sum(p["m"] in ("M_City_Lit", "M_City_Glass") for p in ps)
    half = BW.STREET_HALF_WIDTH
    for name, d in sorted(C["districts"].items()):
        mine = [f for f in C["floors"] if f["district"] == d.get("idx")]
        if not {"Ground", "Street"} <= {f["sector"] for f in mine}:
            fails.append("%s has no ground or no street to lay" % name)
            continue
        for f in mine:                  # nothing hidden that the meshes do not cover
            x, y = f["p"]["x"] - d["ox"], f["p"]["y"] - d["oy"]
            if f["sector"] == "Ground" and f["p"]["sx"] / 2.0 > d["extent"] + SLACK_CM:
                fails.append("%s's ground is wider than the disc laid over it" % name)
            elif f["sector"] == "Street" and BW.dist_to_path(d["path"], x, y) > half + SLACK_CM and not any(
                    BW.dist_to_path([s["a"], s["b"]], x, y) <= s["width"] / 2.0 + SLACK_CM for s in d["spurs"]):
                fails.append("%s: a piece of paving lies off the street mesh" % name)
                break
    share = lit_rooms / max(glass, 1)
    if not (LIT_SHARE[0] <= share <= LIT_SHARE[1]):
        fails.append("%.2f of the windows burn at night, outside %.2f-%.2f" % (share, LIT_SHARE[0], LIT_SHARE[1]))
    # every surface's colours held at the ink floor (the emissive excepted)
    floor = BS.ink_floor()
    for name, (kind, row) in CITY.items():
        if name in EMISSIVE:
            continue
        for c in [BS._worn(h) for h in row["hex"]]:
            if BS._luma(c) < floor - 1e-6:
                fails.append("%s weathers to %.4f, under the ink floor %.3f" % (name, BS._luma(c), floor))
    # the built meshes are this plan's: a world re-planned since the last
    # --build would leave buildings on plots that have moved
    man = os.path.join(MODELS, "City_placement.json")
    if os.path.exists(man) and "skip_manifest" not in _SAB:
        built = {(c["row"], c["kind"]) for c in json.load(open(man))["plots"]}
        planned = {(r["row"], r["kind"]) for r in C["rows"] + C["floors"]}
        if "moved_plot" in _SAB:
            planned = set(list(planned)[1:]) | {(10 ** 6, "block")}
        if built != planned:
            fails.append("Content/Models/City was built for another plan (%d plots differ): run --build"
                         % len(built ^ planned))
    if "dark_floor" in _SAB:
        fails += [] if BS._luma(BS._worn("#000000")) >= floor else ["(sabotage) a black surface"]
    return fails


def bite():
    cases = ["one_box", "overhang", "sunk", "floating", "unknown_mat", "dark_city", "no_builder",
             "no_ground", "no_spurs", "fins"]
    if os.path.exists(os.path.join(MODELS, "City_placement.json")):
        cases.append("moved_plot")
    caught = 0
    for b in cases:
        _SAB.clear()
        _SAB.add(b)
        keep = KINDS.pop("crane") if b == "no_builder" else None
        try:
            f = check()
        finally:
            if keep:
                KINDS["crane"] = keep
            _SAB.clear()
        caught += bool(f)
        print("  %-12s %s" % (b, ("caught: " + f[0]) if f else "NOT caught"))
    clean = check()
    print("%d of %d sabotages caught; the clean plan %s" % (caught, len(cases), "passes" if not clean else "FAILS: " + clean[0]))
    return caught == len(cases) and not clean


def describe(C):
    n = sum(len(r["pieces"]) for r in C["rows"])
    print("city: %d plots in %d districts, %d pieces" % (len(C["rows"]), len(C["districts"]), n))
    from collections import Counter
    for name, d in sorted(C["districts"].items()):
        k = Counter(r["kind"] for r in d["rows"])
        print("  %-18s %-10s %s" % (name, d["theme"], ", ".join("%s %d" % kv for kv in sorted(k.items()))))


# ------------------------------------------------------------- Blender
class City(BS.Souq):
    """The souq's Blender half -- its materials, its bake, its export -- with
    the city's own surfaces and meshes."""

    def __init__(self, C, fast=False):
        import bpy
        self.bpy = bpy; self.C = C; self.fast = fast
        self.models, self.textures, self.renders = MODELS, TEXTURES, RENDERS
        for d in (self.models, self.textures, self.renders): os.makedirs(d, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
        self.mats = {}; self.kinds = {}; self.placed = []; self.baked_floor = {}
        for name, (kind, row) in CITY.items():
            BS.PALETTE[name] = row
        self.P = dict(street_mesh="")
        self.TILE_PX = {n: 512 for n in CITY if n.endswith("Ground")}     # seen from further, baked smaller

    def material(self, name, kind):
        bpy = self.bpy
        if kind in ("window", "lit", "lamp"):
            mat = bpy.data.materials.new(name); mat.use_nodes = True
            b = mat.node_tree.nodes["Principled BSDF"]
            cols = BS.palette(name)
            if kind == "window":
                # dark glass: the souq's weathering on the navy source hex (#1d2a3d), glossy
                b.inputs["Base Color"].default_value = cols[0]; b.inputs["Roughness"].default_value = 0.12
                b.inputs["Metallic"].default_value = 0.3
            else:
                c = BS._lin(BS._hex(CITY[name][1]["hex"][0]))
                b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = 0.4
                if "Emission Color" in b.inputs:
                    b.inputs["Emission Color"].default_value = c
                    # by day a lit room is only a little brighter than its wall
                    b.inputs["Emission Strength"].default_value = 0.8 if kind == "lit" else 12.0
            self.mats[name] = mat
            return mat
        return BS.Souq.material(self, name, kind)

    BAKE_EXEMPT = EMISSIVE

    def _prim(self, bm, p, ox, oy, yaw, mi):
        """One primitive into bm, at the plot (ox, oy, yaw), metres."""
        import bmesh
        from mathutils import Matrix, Vector
        before = set(bm.verts)
        m = mi[p["m"]]
        t = p["t"]
        cm = 0.01
        if t == "box":
            self._box(bm, 0, 0, p["z0"] * cm, p["w"] * cm, p["d"] * cm, p["h"] * cm, m, batter=p["batter"] * cm, yaw=p["yaw"])
            lx, ly = p["lx"], p["ly"]
        elif t == "prism":
            w, d, h = p["w"] * cm, p["d"] * cm, p["h"] * cm
            z0, rk = p["z0"] * cm, p["ridge"]
            yr = -d / 2 + d * rk
            vs = [bm.verts.new(v) for v in ((-w / 2, -d / 2, z0), (-w / 2, d / 2, z0), (-w / 2, yr, z0 + h),
                                            (w / 2, -d / 2, z0), (w / 2, d / 2, z0), (w / 2, yr, z0 + h))]
            for f in ((0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4), (0, 1, 4, 3)):
                bm.faces.new([vs[i] for i in f]).material_index = m
            lx, ly = p["lx"], p["ly"]
            if p["yaw"]:
                bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(p["yaw"]), 3, "Z"))
        elif t == "cyl":
            self._cyl(bm, 0, 0, p["z0"] * cm, p["r"] * cm, p["h"] * cm, m, segs=p["segs"], r_top=p["r_top"] * cm)
            lx, ly = p["lx"], p["ly"]
        elif t == "bar":
            a, b = Vector(p["a"]) * cm, Vector(p["b"]) * cm
            L = (b - a).length
            self._cyl(bm, 0, 0, 0.0, p["r"] * cm, L, m, segs=6)
            new = [v for v in bm.verts if v not in before]
            rot = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=Matrix.Translation(a) @ rot, verts=new)
            lx = ly = 0.0
        elif t == "rock":
            rx, ry, hz = p["rx"] * cm, p["ry"] * cm, p["rz"] * cm
            self._dome(bm, 0, 0, p["z0"] * cm, 1.0, m, segs=10, rings=6)
            new = [v for v in bm.verts if v not in before]
            for v in new:
                k = 0.78 + 0.22 * BW.hash01(int((v.co.x * 97 + v.co.y * 57 + v.co.z * 31 + p["seed"]) * 1000) % 99991)
                v.co.x *= rx * k; v.co.y *= ry * k
                v.co.z = p["z0"] * cm + (v.co.z - p["z0"] * cm) * hz
            lx, ly = p["lx"], p["ly"]
        elif t == "bank":
            rx, ry, h, z0 = p["rx"] * cm, p["ry"] * cm, p["h"] * cm, p["z0"] * cm
            rows = []
            for i in range(23):
                u = -1.0 + 2.0 * i / 22.0
                end = 1.0 - 0.6 * (max(0.0, abs(u) - 0.6) / 0.4) ** 2
                crest = h * end * (0.72 + 0.28 * math.sin(2.0 * math.pi * (0.8 * u + p["ph1"])))
                off = 0.3 * rx * math.sin(2.0 * math.pi * (0.6 * u + p["ph2"]))
                xs = [-rx + 2.0 * rx * j / 8.0 for j in range(9)]
                up = [(x + rx) / (off + rx) if x < off else (rx - x) / (rx - off) for x in xs]
                rows.append([bm.verts.new((x, u * ry, z0 + crest * math.sin(min(1.0, max(0.0, t)) * math.pi / 2.0) ** 1.6))
                             for x, t in zip(xs, up)])
            for a, b in zip(rows, rows[1:]):
                for j in range(8):
                    f = bm.faces.new((a[j], a[j + 1], b[j + 1], b[j])); f.material_index = m; f.smooth = True
            for cap in (list(reversed(rows[0])), rows[-1]):        # the two ends, closed
                bm.faces.new(cap).material_index = m
            lx, ly = p["lx"], p["ly"]
        else:
            raise KeyError(t)
        new = [v for v in bm.verts if v not in before]
        M = (Matrix.Translation((ox, oy, 0.0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
             @ Matrix.Translation((lx * cm, ly * cm, 0.0)))
        bmesh.ops.transform(bm, matrix=M, verts=new)

    def build_sectors(self):
        import bmesh
        for name, (kind, _) in CITY.items():
            self.material(name, kind)
        out = {}
        for dname, d in sorted(self.C["districts"].items()):
            for k in range(SECTORS):
                rows = [r for r in d["rows"] if r["sector"] == k]
                if not rows:
                    continue
                used = sorted({p["m"] for r in rows for p in r["pieces"]})
                mi = {m: i for i, m in enumerate(used)}
                bm = bmesh.new()
                for r in rows:
                    for p in r["pieces"]:
                        self._prim(bm, p, (r["x"] - d["ox"]) / 100.0, (r["y"] - d["oy"]) / 100.0, r["yaw"], mi)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
                mesh_name = "SM_City_%s_%d" % (dname, k)
                o = self._new(mesh_name, bm, [self.mats[m] for m in used])
                self.kinds[mesh_name] = o
                out[mesh_name] = dict(district=dname, sector=k, plots=len(rows), tris=sum(len(f.vertices) - 2 for f in o.data.polygons),
                                      materials=used)
            if d["theme"] in SURFACES:
                out.update(self.build_floor(dname, d))
        return out

    def build_floor(self, dname, d):
        """The district's ground disc and street, about its middle:
        SM_City_<district>_Ground and _Street."""
        import bmesh
        out = {}
        ground = "M_City_%sGround" % d["theme"]
        bm = bmesh.new()
        E, ns = d["extent"] / 100.0, 96
        nr = max(2, int(E // 20.0))
        z = Z_GROUND / 100.0
        mid = bm.verts.new((0.0, 0.0, z))
        rings = [[bm.verts.new((E * j / nr * math.cos(2 * math.pi * i / ns), E * j / nr * math.sin(2 * math.pi * i / ns), z))
                  for i in range(ns)] for j in range(1, nr + 1)]
        for i in range(ns):
            bm.faces.new((mid, rings[0][i], rings[0][(i + 1) % ns]))
            for a, b in zip(rings, rings[1:]):
                bm.faces.new((a[i], b[i], b[(i + 1) % ns], a[(i + 1) % ns]))
        name = "SM_City_%s_Ground" % dname
        o = self._new(name, bm, [self.mats[ground]], uv_tile=CITY[ground][1]["tile"])
        self.kinds[name] = o
        out[name] = dict(district=dname, sector="Ground", materials=[ground],
                         plots=sum(f["district"] == d["idx"] and f["sector"] == "Ground" for f in self.C["floors"]),
                         tris=sum(len(f.vertices) - 2 for f in o.data.polygons))

        quads = street_quads(d, SURFACES[d["theme"]][0])
        used = sorted({q[0] for q in quads})
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("UVMap")
        for surf, pts, uvs in quads:
            f = bm.faces.new([bm.verts.new((x / 100.0, y / 100.0, z / 100.0)) for x, y, z in pts])
            f.material_index = used.index(surf)
            for loop, uv in zip(f.loops, uvs):
                loop[layer].uv = uv
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bm.normal_update()
        name = "SM_City_%s_Street" % dname
        me = self.bpy.data.meshes.new(name)
        bm.to_mesh(me); bm.free(); me.update()
        for m in used:
            me.materials.append(self.mats[m])
        o = self.bpy.data.objects.new(name, me)
        self.bpy.context.scene.collection.objects.link(o)
        self.kinds[name] = o
        out[name] = dict(district=dname, sector="Street", materials=used,
                         plots=sum(f["district"] == d["idx"] and f["sector"] == "Street" for f in self.C["floors"]),
                         tris=sum(len(f.vertices) - 2 for f in me.polygons))
        return out

    def export_all(self, sectors):
        written = {}
        for name in self.kinds:
            o = self.kinds[name]
            written[name] = os.path.getsize(self.export_kind(name))
            o.hide_viewport = False; o.hide_render = False
        # one read back whole: its height and vertex count
        bpy = self.bpy
        name = max(sectors, key=lambda n: sectors[n]["tris"])
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(self.models, name + ".fbx"))
        back = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        assert len(back) == 1, "%s read back as %d meshes" % (name, len(back))
        got = len(back[0].data.vertices); want = len(self.kinds[name].data.vertices)
        zs = [v.co.z for v in self.kinds[name].data.vertices]
        for o in back: bpy.data.objects.remove(o, do_unlink=True)
        assert got == want, "%s reads back with %d vertices, not %d" % (name, got, want)
        man = dict(units="centimetres, Z up; each sector mesh's origin is its district's middle",
                   districts={k: dict(theme=d["theme"], x=d["ox"], y=d["oy"], extent=d["extent"])
                              for k, d in self.C["districts"].items()},
                   sectors=sectors, plots=[dict(row=r["row"], kind=r["kind"], district=r["district"], sector=r["sector"])
                                          for r in self.C["rows"] + self.C["floors"]],
                   readback=dict(mesh=name, verts=got, height_m=max(zs) - min(zs)))
        with open(os.path.join(self.models, "City_placement.json"), "w", encoding="utf-8") as fh:
            json.dump(man, fh, indent=1)
        return written

    def render_district(self, dname, out, cam_from=(-0.62, -0.55, 0.16), aim=(0.0, 0.0, 0.05), lens=28, res=(1600, 900)):
        """A plain Cycles view of one district's sectors, under the moon and
        a sky -- what the anime preview reads its passes from."""
        bpy = self.bpy
        d = self.C["districts"][dname]
        for name, o in self.kinds.items():
            vis = name.startswith("SM_City_%s_" % dname)
            o.hide_render = not vis; o.hide_viewport = not vis
            o.location = (0, 0, 0)
        E = d["extent"] / 100.0
        sc = bpy.context.scene
        cam = bpy.data.objects.get("CityCam")
        if cam is None:
            cam = bpy.data.objects.new("CityCam", bpy.data.cameras.new("CityCam")); sc.collection.objects.link(cam)
        cam.data.lens = lens
        from mathutils import Vector
        cam.location = Vector(cam_from) * E
        cam.rotation_euler = (Vector(aim) * E - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.clip_end = E * 4
        sc.camera = cam
        if "CityMoon" not in bpy.data.objects:
            moon = bpy.data.objects.new("CityMoon", bpy.data.lights.new("CityMoon", "SUN")); sc.collection.objects.link(moon)
            moon.data.energy = 1.2; moon.data.color = BW.WORLD_RIG["sun"]; moon.data.angle = math.radians(0.55)
            moon.rotation_euler = (math.radians(52), 0, math.radians(-125))
        if sc.world is None:
            sc.world = bpy.data.worlds.new("CityWorld")
        sc.world.use_nodes = True
        # the sky (2026-11-19: it was a navy (0.02, 0.03, 0.06)): the palette's
        # sky_horizon #5A3345 at the navy's luminance, 0.030
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.062, 0.020, 0.036, 1)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.3
        sc.render.engine = "CYCLES"; sc.cycles.samples = 16 if self.fast else 64
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        return out


def viewpoint(d):
    """Where a district's preview stands: on its street, a little over a man's
    height, looking along it -- the spot and way with the most building in
    view, sunlit faces first, and at least 90 m of road still ahead, or the
    street seems to stop short. (2026-12-31; it stood off the district's
    biggest building before, with no street in the picture.) District metres."""
    yaw = math.radians(BW.DAY_RIG["yaw"])
    sun = (math.cos(yaw), math.sin(yaw))            # the way the light travels
    sec = ribbon(d["path"])
    plots = [(r["x"] - d["ox"], r["y"] - d["oy"], max(r["sx"], r["sy"]), r["sz"]) for r in d["rows"]]
    best, s = None, 0.0
    while s <= sec[-1][4]:
        here = along(sec, s)
        for way in (1.0, -1.0):
            if (sec[-1][4] - s if way > 0 else s) < 9000.0:
                continue
            there = along(sec, min(max(s + way * 2500.0, 0.0), sec[-1][4]))
            n = math.hypot(there[0] - here[0], there[1] - here[1])
            if n < 1500.0:
                continue
            ux, uy = (there[0] - here[0]) / n, (there[1] - here[1]) / n
            score = 0.0
            for px, py, w, h in plots:
                ahead = (px - here[0]) * ux + (py - here[1]) * uy
                side = abs((py - here[1]) * ux - (px - here[0]) * uy)
                if -w < ahead < 800.0 and side < w / 2 + 150.0:
                    break                               # something in the eye's face
                if 800.0 <= ahead < 9000.0 and side - w / 2 < 0.75 * ahead:     # inside the lens
                    score += min(0.02, w * h / (ahead * ahead + side * side))
            else:
                score *= 0.3 + 0.7 * max(0.0, ux * sun[0] + uy * sun[1])
                if best is None or score > best[0]:
                    best = (score, here, (ux, uy))
        s += 500.0
    _, here, (ux, uy) = best
    eye = (here[0] / 100.0, here[1] / 100.0, 3.0)
    return eye, (eye[0] + ux * 25.0, eye[1] + uy * 25.0, 4.2)


def render(samples=32, height=720):
    """Each district from the saved scene (scenes/City.blend), as the game
    draws it (anime_preview.render_scene and game_from: by day while it is
    realistic, the anime night when not), and a sheet of all seven:
    Docs/renders/city-<District>-anime.png, city-districts.png."""
    import bpy
    import numpy as np
    from PIL import Image
    import anime_preview as AP
    import build_map_scenes as MS
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "scenes", "City.blend"))
    C = plan()
    sc = bpy.context.scene
    tiles = []
    for dname, d in sorted(C["districts"].items()):
        for o in bpy.data.objects:
            if o.name.startswith("SM_City_"):
                vis = o.name.startswith("SM_City_%s_" % dname)
                o.hide_render = not vis; o.hide_viewport = not vis
        E = d["extent"] / 100.0
        old = bpy.data.objects.get("CityGround")       # the flat disc of before 2026-12-31
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        # the baked ground material (the bake renames; Blender may have suffixed it)
        want = "M_City_%sGround" % d["theme"]
        gmat = next(m for m in bpy.data.materials if m.name.split(".")[0] == want and "procedural" not in m.name)
        cam = bpy.data.objects.get("CityCam") or bpy.data.objects.new("CityCam", bpy.data.cameras.new("CityCam"))
        if cam.name not in sc.collection.objects:
            sc.collection.objects.link(cam)
        eye, aim = viewpoint(d)
        cam.data.lens = 24
        cam.location = Vector(eye)
        cam.rotation_euler = (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
        # the night, the world's own (build_map_scenes): WORLD_RIG's moon --
        # its bearing, colour and disc -- the world preview's sky, and each of
        # the district's fires sized against that moon on open ground (4 pi I
        # E_moon, as the engine sizes its candela against the rig's lux) and
        # ended where spawn_night ends it. Until 2026-10-04 the moon here
        # stood 90 degrees off the rig's bearing, there was no sky, and the
        # fires were the souq's, sized for its 24-degree render moon.
        for o in [o for o in bpy.data.objects if o.get("night_fire")]:
            bpy.data.objects.remove(o, do_unlink=True)
        E_moon = MS.moon_ground(BW.WORLD_RIG)
        fire_pools = MS.attenuation_pools()[0]
        for i, p in enumerate(q for q in C["P"]["scenery"] if q.get("fire") and q["district"] is not None
                              and C["P"]["districts"][q["district"]]["stage"]["Name"] == dname):
            f = p["fire"]
            L = bpy.data.lights.new("Fire_%02d" % i, "POINT")
            L.energy = 4.0 * math.pi * f["I"] * E_moon
            L.shadow_soft_size = 0.15
            L.use_temperature = True; L.temperature = f["temp"]
            MS._engine_falloff(L, f["pool"] * fire_pools)
            o = bpy.data.objects.new("Fire_%02d" % i, L)
            o.location = ((p["x"] - d["ox"]) / 100.0, (p["y"] - d["oy"]) / 100.0, f["z"] / 100.0 + f["h"])
            o["night_fire"] = 1; sc.collection.objects.link(o)
        cam.data.clip_end = E * 4
        sc.camera = cam
        for o in [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]:
            bpy.data.objects.remove(o, do_unlink=True)
        MS._sun("CityMoon", MS.rig_travel(BW.WORLD_RIG), BW.WORLD_RIG["sun"], MS.MOON_ENERGY, BW.WORLD_RIG["angle"])
        MS._sky(BS._lin(BS._hex(BS.MOON["sky"])), BS.MOON["sky_strength"])
        sc.render.resolution_x, sc.render.resolution_y = int(height * 16 / 9), height
        if AP.AL._realistic():
            # the game's day, from its own sun (DAY_RIG), in place of the moon,
            # the sky and the fires -- and ground to the horizon, or the day sky
            # reads as a sea past the district's disc
            AP.day(sun_from=-Vector(MS.rig_travel(BW.DAY_RIG)))
            far = bpy.data.objects.get("CityFar")
            if far is None:
                bpy.ops.mesh.primitive_circle_add(vertices=96, radius=3000.0, fill_type="NGON", location=(0.0, 0.0, -0.02))
                far = bpy.context.object; far.name = "CityFar"
            far.data.materials.clear(); far.data.materials.append(gmat)
            uv = far.data.uv_layers.get("UVMap") or far.data.uv_layers.new(name="UVMap")
            tile = CITY[want][1]["tile"]                    # repeated, not stretched over 6 km
            for loop, co in zip(far.data.loops, uv.data):
                v = far.data.vertices[loop.vertex_index].co
                co.uv = (v.x / tile, v.y / tile)
            cam.data.clip_end = 4000.0
        got, exposure = AP.render_scene(camera=cam, height=height, samples=samples)
        pic, m = AP.game_from(got, exposure)
        out = os.path.join(RENDERS, "city-%s-anime.png" % dname)
        Image.fromarray(pic).save(out)
        print("  %s (%s): %s, key %.3f (%s)" % (dname, d["theme"], out, m["key"], m["key_rule"]))
        tiles.append(np.asarray(Image.fromarray(pic).resize((640, 360))))
    while len(tiles) % 2:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)]
    sheet = os.path.join(RENDERS, "city-districts.png")
    Image.fromarray(np.vstack(rows)).save(sheet)
    print("city: %s" % sheet)


def build(fast=False):
    C = plan()
    _SAB.add("skip_manifest")          # the manifest is what this writes: a stale one must not stop it
    try:
        fails = check(C)
    finally:
        _SAB.discard("skip_manifest")
    assert not fails, "the city plan fails its own checks: %s" % fails[0]
    city = City(C, fast=fast)
    sectors = city.build_sectors()
    city.bake_tiles()
    city.check_bake()
    written = city.export_all(sectors)
    scene = os.path.join(HERE, "scenes", "City.blend")
    city.bpy.ops.wm.save_as_mainfile(filepath=scene)
    tris = sum(s["tris"] for s in sectors.values())
    print("city: %d sector meshes, %d triangles, %d materials; %s" % (len(sectors), tris, len(city.mats), scene))
    return city


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--bite" in args:
        sys.exit(0 if bite() else 1)
    if "--render" in args:
        render(samples=int(args[args.index("--samples") + 1]) if "--samples" in args else 32)
        sys.exit(0)
    if "--build" in args:
        try:
            import bpy  # noqa: F401
        except ImportError:
            print("--build runs inside Blender's Python (bpy)")
            sys.exit(2)
        build(fast="--fast" in args)
        sys.exit(0)
    C = plan()
    describe(C)
    f = check(C)
    for m in f[:20]:
        print("MISS " + m)
    print("city plan: %s" % ("every plot built of its kind, inside its own box, on the ground" if not f else "%d broken" % len(f)))
    sys.exit(1 if f else 0)
