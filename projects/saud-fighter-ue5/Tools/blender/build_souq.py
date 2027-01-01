#!/usr/bin/env python3
"""SOUQ AL-DAWAR, built: the first area as real meshes, from the tables.

    python3 build_souq.py                plan, check, build the meshes, bake,
                                         place, export, draw the map, render
    python3 build_souq.py --check        the plan and its checks only (no Blender)
    python3 build_souq.py --describe     what it would build, and why
    python3 build_souq.py --bite         break the plan and prove check() notices
    python3 build_souq.py --bite-meshes  break the meshes and the bake (bpy, no
                                         export) and prove check_meshes() and
                                         check_bake() notice
    python3 build_souq.py --fast         512 px textures, quick renders
    python3 build_souq.py --no-render    everything but the Cycles renders
    python3 build_souq.py --scene        also the fight: the three fighters
                                         posed in the souq (needs their .blend
                                         in rigs/, from build_fighters.py)
    python3 build_souq.py --out DIR      write somewhere else than the project

WHAT THIS IS. Tools/levels/build_levels.py blocks out L_SouqAlDawar with
engine cubes, and Tools/levels/build_world.py assembles the same district
out of cubes and cylinders as part of the open world -- "every part carries
the slot name an artist would replace it through", because there was no DCC
tool in this repository. There is one now: Tools/blender builds the hero.
This builds the place he lands in, the same way -- in Blender, as modelled
meshes with materials and UVs, exported for Unreal -- and it is the first
piece of the world that is not a primitive.

THE PLACE IS DERIVED, NEVER AUTHORED. Every position here comes through the
same three derivations everything else uses, duplicated here for the reason
every other tool duplicates them (none of them can import another's source
file, and build_levels.py / build_world.py run their whole plan at import):
DistrictExtent for how big the district is, SpiralPoint for the street and
where along it each fight and the gate happen, Hash01 for the lattice of
plots either side. check() then runs build_levels.py's own plan for stage 0
in a subprocess and asserts that every wave, the gate and the three doors
land at the SAME coordinates -- the district and its map cannot disagree.
What stands on the plots is build_world.py's Souq vocabulary, verbatim:
stalls 2.6-5.5 m wide and 2.6-4.2 m high on a 10 m lattice at 72 per cent
density, warehouses 7-10 m at one in eight, a rim wall 2.4-3.2 m gapped at
every way out, flagstone paving on the street.

WHAT THE MESHES LOOK LIKE comes from the browser build's own painting of
the souq (index.html, THEME.souq), which is the canonical art: the arcade
bay of two piers and a low parabolic arch with a coloured banner hung in it
and a lantern at the apex (the mid layer, :2075), mud-brick blocks with a
dome or a crenellated parapet (the far layer), the minaret placed rather
than sprinkled (:2909), worn flagstones on the ground, the cracked wall of a
sealed route (drawGate, :3896), and crates and barrels down the street
(buildProps, :3620), with their colours. Sizes drawn in pixels are taken to
metres through the figure: a standing fighter is drawn 148 px tall for
1.80 m, so a 52 px crate is 63 cm.

NUMBERS THE BROWSER DOES NOT OWN, all of them modelling choices and listed
so nobody mistakes them for canon: a mud brick is 40 x 20 cm and a
flagstone 50 x 50 (the browser's 132 px ground grid is a depth-band
drawing, not a slab); a pier is battered 4 cm; the shop recess behind the
arch is 60 cm deep with a wooden shutter at the back; crenellations are
40 cm wide on a 40 cm gap; the lantern hangs 25 cm; the rim wall is 1.2 m
thick; the ground is sand off the street. The sun for the renders is
build_levels.py's Souq rig (24 degrees up) put where he walks in from.

THE NIGHT (2026-09-28, "make all game like dark anime adult style", the
Unreal build; every number below is this build's, not the browser's). The
souq is weathered stone under a hard moon, lit only by what burns. Since
2026-11-19 (Sodium Afterglow, "remove all current colors, use new colors")
the moon is a dusty mauve and the stone leans rose-umber, not navy:
    the palette   every browser colour through WEATHER's curve -- chroma
                  pulled to grey, an aubergine-warm cast, luminance a power
                  (0.29) of the browser's from the ink floor up -- so the
                  darkest stone in the world's shadow tone is still twice
                  the ink (ink_floor(), read from Tools/look/anime_look.py);
                  soot streaks, a damp plinth at every wall's foot, rust,
                  mortar and puddles, each a tone held at that floor
    the light     MOON: 0.55 degrees, the palette's mauve (hue 330), sky
                  #62384b x 0.25 (the palette's sky_horizon); a pyre
                  (a fire basket up a pole) either side of every fight and
                  the gate, a brazier every 30 m, two at every way out, a
                  lantern lit in every stall that faces the street -- each
                  fire's intensity from the pool it must light, in Blender
                  watts and UE candela against the same moon (NIGHT)
    the street    kerb dressing at the browser's own density per metre
                  (DRESS), half its crates broken, torn banners (TATTER),
                  torn awnings on the tall stalls (AWNING), puddles by the
                  fires (PUDDLE)
check() holds all of it (10-23), bite() breaks each; check_meshes (24-26)
and check_bake are broken by --bite-meshes. The editor half spawns the same
rows as lights (spawn_night), for the open world (build_world.py).

WHAT LEAVES:
    Content/Models/Souq/SM_Souq_*.fbx      one static mesh per kind, at the
                                           origin, in metres for FBX_SCALE_UNITS
    Content/Models/Souq/SouqAlDawar.gltf   the whole district placed: every
                                           instance as a node sharing its kind's
                                           mesh -- THE 3D model of the area,
                                           openable in any viewer
    Content/Models/Souq/SouqAlDawar_placement.json
                                           every instance (kind, mesh, cm, yaw,
                                           scale) and the gameplay actors it was
                                           checked against
    Content/Textures/Souq/T_Souq_*         the baked, tileable materials
    Docs/souq-map.png                      the plan, drawn, like world-map.png
    Docs/renders/souq-*.png                Cycles, so someone can look at it

RUN INSIDE THE UNREAL EDITOR and it imports the FBXs and puts them into
L_SouqAlDawar, the level build_levels.py made: its Ground cube replaced by
the ground and the street, its AbilityGate carrying the gate wall, every
gameplay actor left where that script put it. Read-reviewed, not run: no
engine has ever built this project.
"""
import os, sys, json, math, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(PROJECT, "Content", "Data")
DOCS = os.path.join(PROJECT, "Docs")
LEVELS = os.path.join(PROJECT, "Tools", "levels")
BROWSER = os.path.abspath(os.path.join(PROJECT, "..", "saud-fighter"))
STAGE_NAME = "SouqAlDawar"
LEVEL_NAME = "L_SouqAlDawar"
MAPS_DIR = "/Game/Maps"
DATA_DIR = "/Game/Data"
MESH_DIR = "/Game/Models/Souq"
FOLDER = "SAUD"

# ------------------------------------------------- the shared derivations
# Duplicated from Combat/SaudArena.h and Tools/levels/*.py on purpose: see
# the docstring. check() proves the copies agree.
LENGTH_TO_EXTENT = 1.7
MIN_EXTENT, MAX_EXTENT = 6000.0, 13000.0
EXIT_MARGIN = 200.0
STREET_HALF_WIDTH = 320.0      # cm, build_world.STREET_HALF_WIDTH
STREET_Z_CM = 3.0              # cm, the flagstones stand this proud of the sand; what stands on them stands at it
CLEARANCE = 160.0
SPUR_TUCK = 0.05                # m, how far a spur runs on under the ribbon at its join
PATH_SAMPLES = 140
SITE_RADIUS = 900.0
RIM_SEGMENT = 900.0
RIM_GAP = 1100.0
BEARING = {"West": 180.0, "East": 0.0, "Door": 90.0}
GATE_BOX = (160.0, 60.0, 300.0)   # AbilityGate's cube in build_levels.py: 1.6 x 0.6 x 3.0 m
PX = 2.4                          # cm per browser pixel, the project's constant, for DISTANCES

# build_world.VOCAB["Souq"], centimetres
SOUQ = dict(block="stall", tall="warehouse", rim="wall", paving="flagstone", post=False,
            spacing=1000.0, density=0.72, min_w=260.0, max_w=550.0, min_h=260.0, max_h=420.0,
            tall_chance=0.12, tall_min=700.0, tall_max=1000.0, rim_min=240.0, rim_max=320.0, yaw_jitter=14)

# The browser's souq, index.html THEME.souq and the shapes it calls
BROWSER_ART = dict(
    figure_px=148.0,               # a standing fighter: feet at 0, head top at shY-42 = -148
    bay_w=266.0, pier_w=26.0, pier_h=190.0, arch_peak=229.0, arch_outer=245.0,   # the arcade bay, :2075
    banner_w=60.0, banner_h=92.0, banner_x=40.0, lantern_r=7.0, lantern_x=133.0,
    banners=("#c8102e", "#007a3d", "#e0b34a"),                                    # [i % 3]
    lantern="#ffdc8c",                                                            # rgba(255,220,140,.9)
    brick="#b9784a", brick_dark="#a96a3f", pier="#8e5a33", arch="#a56a3c", skyline="#c98a5c",
    ground=("#a5713f", "#7c5230"), ground_light="#e0b077", ground_dark="#4a2c10",
    wall_gate="#9b8460", crate="#8a6236", crate_edge="#5e4224", barrel="#5d6874",
    crate_px=(52.0, 50.0), barrel_px=(44.0, 56.0),
    minaret_px=280.0, far_building_px=161.0,    # 250-310 tall against roofs of 84-158 + a 40 foot
    dome_chance=0.55,                            # far layer: hashv > 0.55 gets a dome, else crenellations
)
CM_PER_DRAWN_PX = 180.0 / BROWSER_ART["figure_px"]

# modelling choices, see the docstring
BRICK = (0.40, 0.20)
SLAB = 0.50
TILE = 2.0                 # metres of world per texture tile
BATTER = 0.04
RECESS = 0.60
CRENEL = (0.40, 0.40, 0.30)   # width, gap, height
LANTERN_DROP = 0.25
WALL_THICK = 1.20
SUN_PITCH = 24.0           # build_levels RIGS["Souq"].pitch

# ====================================================== the night, 2026-09-28
# Asked as "make all game like dark anime adult style" (the Unreal build).
# EVERY TABLE IN THIS BLOCK IS UNREAL-ONLY, NOT THE BROWSER'S: the browser
# paints its souq by day and owns none of these numbers, and none of its own
# (BROWSER_ART, THEME, buildProps' hash and step) moves. The hash seeds
# +36 (a browser crate broken), salt + 9 (an awning) and the idx * 4051 /
# idx * 6007 / idx * 7121 streams (fires, dressing, puddles) are this
# build's too.
#
# The look this souq is graded through is Tools/look/anime_look.py; its
# numbers are read from it here, at import, never copied.
LOOK_DIR = os.path.join(PROJECT, "Tools", "look")
if LOOK_DIR not in sys.path:
    sys.path.insert(0, LOOK_DIR)
import anime_look as _AL     # noqa: E402  (plain Python; numpy only when it renders)
LOOK = _AL.LOOK


def _luma(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# THE PALETTE'S HUES (Sodium Afterglow, 2026-11-19), the one thing the colour
# checks below hold a colour to now that the night is no longer navy: where
# in CIELAB (D65), in degrees, each family of the palette sits. The light and
# the sky: the moon #998696 is 330, the fog #3A2535 334, the sky's horizon
# #5A3345 350, the moon's halo #7E4A63 349 -- mauve to rose. The world: the
# ground #63494D is 9, the brick #6F484C 15, the wall #765D5E 18 (rose-umber)
# and the metal #504356 316 (its coolest stone). Each WINDOW is a wrapping
# arc lo..hi that holds the palette's family and shuts out the old one.
#   light  300-360: the family less 30 to the rose end. No navy (the old
#          night: 250-280) or amber (the old fire: 60-85) is inside.
#   warm   350-30: the stone the browser paints brown or tan -- the souq's
#          mud, plaster, flagstone, sand, wood and gate wall, the Gym's,
#          Failaka's, Desert's and Souq's grounds -- which comes out 356-20
#          (the Gym's ground the lowest, the souq's dark ground the highest),
#          the palette's ground, brick and wall (9-18) among it. The edges
#          are 6 degrees under the Gym and 10 over the souq's ground. The old
#          mud (37-49) and a magenta (343) are outside.
#   cool   293-330: the stone it paints slate, navy or violet -- the iron,
#          Towers, Marina, Fishmarket, Highway, Arena -- which comes out
#          299-320, the palette's metal (316) among it; the edges are 6
#          degrees under Towers and 10 over the Arena. The old navy (Towers
#          at 281, the slate at 266) and a pink (343) are outside.
# One 100-degree window for all stone, as this was until the second reading
# (2026-11-19), let a magenta mud (343) through; two, and the chroma floor
# below, do not. The palette's wood #5C4035 (hue 48) and cloth #5A3A66 (318)
# are in neither window on purpose: the look's WORLD_DIR / CLOTH_DIR grade
# pulls wood and cloth to the palette at run time, so the builders keep their
# own dye variety (the souq's wood is cast to the stone's 16-18; its banners
# keep the browser's red, green and gold).
HUES = dict(light=(300.0, 360.0), warm=(350.0, 30.0), cool=(293.0, 330.0))
# a stone with less chroma than this (read at luminance 0.25, see tint_of) is
# a grey, which has no hue to hold and is not the palette's: the lowest in use
# is 8.3 (the gate wall, Fishmarket), the palette's own ground 17.4 (#63494D
# read the same way, at luminance 0.25; at its own luminance it is 11.9)
STONE_CHROMA = 5.0


def _lab(c):
    """CIELAB (D65) of a linear sRGB colour, plain Python (no numpy here)."""
    m = ((0.4124564, 0.3575761, 0.1804375), (0.2126729, 0.7151522, 0.0721750), (0.0193339, 0.1191920, 0.9503041))
    wp = (0.95047, 1.0, 1.08883)
    xyz = [sum(m[i][j] * c[j] for j in range(3)) / wp[i] for i in range(3)]
    f = [t ** (1.0 / 3.0) if t > 216.0 / 24389.0 else (24389.0 / 27.0 * t + 16.0) / 116.0 for t in xyz]
    return 116.0 * f[1] - 16.0, 500.0 * (f[0] - f[1]), 200.0 * (f[1] - f[2])


def tint_of(c, at=0.25):
    """(hue in CIELAB degrees, chroma) of a linear colour's DIRECTION: the
    colour scaled to luminance `at` first, so a fog a fiftieth as bright as
    the moon and a moon of the same tint read the same hue and a chroma that
    means the same thing. A black has no tint: (0, 0)."""
    y = _luma(c)
    if y <= 1e-12:
        return 0.0, 0.0
    _L, a, b = _lab([v * at / y for v in c[:3]])
    return math.degrees(math.atan2(b, a)) % 360.0, math.hypot(a, b)


def in_hues(hue, window):
    """Is `hue` inside the arc window = (lo, hi) degrees, which may wrap 360?"""
    return (hue - window[0]) % 360.0 <= (window[1] - window[0]) % 360.0


# the moon's chroma, read at luminance 0.25 (tint_of): the palette's own is
# 11.7. Under the low end it is a white light, over the high end a neon.
MOON_CHROMA = (6.0, 25.0)


def moon_miss(c):
    """Why `c` (a linear light colour) is not the palette's moon, or None.
    The palette's moon is a dusty mauve; the old night's was a navy (B/R
    1.6, hue 276) and the only amber light is what burns (hue 60-80).
    build_souq.check 18 and build_world.check 32 both hold their moon to it."""
    hue, chroma = tint_of(c)
    if chroma < MOON_CHROMA[0]:
        return "the moon's chroma is %.1f (hue %.0f): a white light; the palette's is a dusty mauve, %.0f-%.0f" % (chroma, hue, *MOON_CHROMA)
    if chroma > MOON_CHROMA[1]:
        return "the moon's chroma is %.1f (hue %.0f): a neon; the palette's is a dusty mauve, %.0f-%.0f" % (chroma, hue, *MOON_CHROMA)
    if not in_hues(hue, HUES["light"]):
        return "the moon is hue %.0f (chroma %.1f), not the palette's dusty mauve (hue %.0f-%.0f): not an amber (the only warm light is what burns) and not the old night's navy" \
            % (hue, chroma, *HUES["light"])
    return None


def stone_miss(c, what, family):
    """Why the weathered colour `c` (linear) is not the palette's stone, or
    None: it needs the chroma of a stone (STONE_CHROMA: not a grey) and a hue
    inside its family's window (`family`, "warm" -- HUES["warm"], rose-umber --
    or "cool", mauve: the caller says, there is no default). A brown mud is
    50-60 and the old navy slate 250-280; a magenta
    is under the warm window and a pink over the cool one. The message says
    which way it missed, so a sabotage can say which rule it broke.
    build_souq.check_palette and build_world.check 29 both read it."""
    hue, chroma = tint_of(c)
    if chroma < STONE_CHROMA:
        return "%s is grey (chroma %.1f, under %.0f): the palette's stone is rose-umber, and a weathering takes a colour down, not out" \
            % (what, chroma, STONE_CHROMA)
    lo, hi = HUES[family]
    if in_hues(hue, (lo, hi)):
        return None
    behind = (lo - hue) % 360.0 < (hue - hi) % 360.0             # nearer the window's low edge than its high
    kind = ("a magenta or a navy" if behind else "a brown mud or an olive") if family == "warm" \
        else ("a navy or a slate" if behind else "a pink or a magenta")
    return "%s is hue %.0f (chroma %.1f): %s, not the palette's %s stone (hue %.0f-%.0f)" \
        % (what, hue, chroma, kind, "rose-umber" if family == "warm" else "mauve", lo, hi)


# The least the floor may be: what the souq's, the island's and the cars'
# colours were baked at (2026-11-19). Lifting the look's shadow tone lowers the
# derived floor, and a darker stone would then take back the whole of the lift
# (2026-12-17's x1.31 came to x1.00), so the floor rises with the look but
# never falls under this (2026-12-22).
FLOOR_MIN = 0.038


def ink_floor(L=None):
    """The darkest albedo the world may have, from the look: a wall at it
    and in the world's SHADOW tone still comes to twice the ink (MERGE,
    2026-09-28: 2 lum(INK) / (Q_SHADOW_WORLD x WORLD_LEVEL)), and lit, four
    times it. With the dark seinen's look (INK luma 0.00195, Q_SHADOW_WORLD
    0.12, WORLD_LEVEL 0.55) the shadow rule is the one that binds: 0.0591,
    rounded up to 0.060. It was 0.015 when only the lit tone was held, and
    the world spec's 0.016-0.080 soot band sat mostly under it."""
    L = LOOK if L is None else L
    ink = _luma(L["INK"])
    lit = 4.0 * ink / (L["Q_LIT"] * L["WORLD_LEVEL"])
    shade = 2.0 * ink / (L["Q_SHADOW_WORLD"] * L["WORLD_LEVEL"])
    return max(FLOOR_MIN, math.ceil(max(lit, shade) * 1000.0 - 1e-9) / 1000.0)


def _world_rig():
    """build_world.WORLD_RIG's literal values, read with ast (build_world
    imports this file, so this cannot import it): the world's moon, whose
    ground illuminance every UE candela here is sized against. The value it
    takes from the look (fog = LOOK["LEVEL_AIR"]) is resolved against LOOK."""
    import ast
    tree = ast.parse(open(os.path.join(LEVELS, "build_world.py"), encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "WORLD_RIG" for t in node.targets):
            rig = {}
            for k in node.value.keywords:
                try:
                    rig[k.arg] = ast.literal_eval(k.value)
                except ValueError:
                    key = getattr(getattr(k.value, "slice", None), "value", None)
                    if key in LOOK:
                        rig[k.arg] = LOOK[key]
            return rig
    raise AssertionError("build_world.py has no WORLD_RIG")


# THE PALETTE. The browser's colours, weathered to dark stone by one curve
# for the whole world (build_world colours its districts through it too):
# in linear light each colour's chroma is pulled toward its grey, a cast is
# laid on, and its luminance y goes to LO x (y / y_lo) ^ gamma. A
# power keeps the browser's order and every one of its contrasts in
# proportion (each ratio r becomes r ^ gamma); the world spec's affine
# tanh curve could not, once LO rose to the ink floor: with LO 0.060 it
# left Gym's and Towers' way through 1.02-1.07 x their ground. y_lo is the
# darkest colour the browser paints a place (Towers' ground #1a2136, luma
# 0.0157), so it lands on LO; gamma 0.29 is the least that keeps every
# district's way through 1.20 x its ground (Gym needs 0.276), and it puts
# the palest source (the sun-bleached stone #e0b077) at 0.164, under HI.
# Unreal-only, not the browser's.
#
# THE CAST (2026-11-19, Sodium Afterglow: "remove all current colors, use new
# colors"). It was a cold navy one, (0.92, 0.98, 1.08): red down, blue up,
# which took the souq's mud-brick to hue 37-49 and Towers' navy ground to 281.
# It is aubergine-warm now, (1.05, 0.86, 1.06): green down by a seventh, red
# and blue up a twentieth -- the direction the palette's world sits in (the
# ground #63494D has G/R 0.53, the brick #6F484C 0.41; the cloth #5A3A66 and
# the metal #504356 lean the same way, to violet). It moves the souq's mud,
# plaster, flagstone and sand from hue 37-49 to 11-20 (the palette's stone is
# 9-18), and its greys and blues to 299-320 (mauve), at a CIELAB chroma of
# 4-12 in the stone's own luminance (the palette's ground is 11.9): still a
# weathering, which darkens and takes the chroma out of the browser's
# colours, not a paint. The final hue is Tools/look/anime_look.py's world
# albedo grade's to finish (it pulls every surface toward the palette's world
# family), so a baked texture does not need rebaking for it; this only stops
# the weathering pulling the other way, and is what a rebake or an
# engine-built material (build_world's roles) starts from. A NEUTRAL cast
# would leave the mud-brick at hue 52 (R/B 1.60), the old brown, for the
# grade to turn the whole way. The cast is the STONE's, an argument of _worn
# (cast=True for stone, dust, rust and the stone-chroma slots): a dye -- cloth
# and vegetation at cloth_chroma or blood_chroma, a car's paint -- is
# cast=False and keeps the hue it was painted.
WEATHER = dict(lo=ink_floor(), y_lo=0.015, gamma=0.29, hi=0.17,
               chroma=0.28, cast=(1.05, 0.86, 1.06),
               cloth_chroma=0.42, blood_chroma=0.85)
# 2026-12-22, "remove graphics style and create full improve" (realistic 3D):
# True keeps every colour as painted -- no weathering -- and stands down the
# rules that hold the night palette. False is the dark anime, unchanged.
REALISTIC = True
CRACK = "#140e0a"      # a hole, not a surface: kept as dark as the browser paints it, never weathered
RUST = "#6b3a1f"       # Unreal-only: the browser's barrel hoops have no rust

# What each material is painted with, by name. material() reads its colours
# from here and check() holds these same rows to the band, so the two
# cannot disagree. A row's colours are browser hexes (weathered by _worn);
# "chroma" names the WEATHER chroma a cloth takes. Unreal-only rows are
# marked. The lantern's glass is not here: what burns keeps its colour.
PALETTE = {
    "M_Souq_Mud":       dict(hex=(BROWSER_ART["brick"], BROWSER_ART["brick_dark"]), soot=True),
    "M_Souq_Plaster":   dict(hex=(BROWSER_ART["skyline"], BROWSER_ART["brick"]), soot=True),
    "M_Souq_MudBrick":  dict(hex=(BROWSER_ART["brick"], BROWSER_ART["brick_dark"], BROWSER_ART["pier"]), soot=True),
    "M_Souq_GateWall":  dict(hex=(BROWSER_ART["wall_gate"], "#8c7656", "#6d5c44"), soot=True),
    "M_Souq_Flagstone": dict(hex=(BROWSER_ART["ground"][0], BROWSER_ART["ground"][1], BROWSER_ART["ground_dark"])),
    "M_Souq_Sand":      dict(hex=(BROWSER_ART["ground"][0], BROWSER_ART["ground"][1], BROWSER_ART["ground_light"], BROWSER_ART["ground_dark"])),
    "M_Souq_Wood":      dict(hex=(BROWSER_ART["crate"], BROWSER_ART["crate_edge"])),
    "M_Souq_Iron":      dict(hex=(BROWSER_ART["barrel"], RUST), family="cool"),  # RUST: Unreal-only; slate, the one cool stone (HUES)
    "M_Souq_Damp":      dict(hex=(BROWSER_ART["pier"], BROWSER_ART["ground_light"])),   # Unreal-only
    "M_Souq_Puddle":    dict(hex=(BROWSER_ART["ground"][0], BROWSER_ART["ground"][1])), # Unreal-only
    "M_Souq_Cloth0":    dict(hex=(BROWSER_ART["banners"][0],), chroma="blood_chroma"),
    "M_Souq_Cloth1":    dict(hex=(BROWSER_ART["banners"][1],), chroma="cloth_chroma"),
    "M_Souq_Cloth2":    dict(hex=(BROWSER_ART["banners"][2],), chroma="cloth_chroma"),
    # 2026-12-31 ("improve visual"): the stalls' goods, the rugs and the
    # palms; all Unreal-only
    "M_Souq_Sack":      dict(hex=("#a89368", "#8a7550")),
    "M_Souq_Clay":      dict(hex=("#9e6a50", "#83533d")),
    "M_Souq_Rug":       dict(hex=("#7c4a3e", "#cbb996", "#3a3330"), chroma="cloth_chroma"),
    "M_Souq_PalmLeaf":  dict(hex=("#66743c", "#4b5c2e"), chroma="cloth_chroma"),
}
# 2026-12-31 ("improve visual"; while the game is realistic only): the souq's
# stone, sand and wood as a Gulf sun leaves them -- paler and less coloured
# than the browser's flat paint, which is orange under a low sun -- by CIELAB
# chroma x and lightness +; the hue stays the browser's. He asked for less
# warm colour and saturation in December: this only ever takes colour out.
BLEACH = {
    "M_Souq_Mud": (0.75, 6.0), "M_Souq_Plaster": (0.65, 9.0), "M_Souq_MudBrick": (0.78, 4.0),
    "M_Souq_GateWall": (0.85, 4.0), "M_Souq_Flagstone": (0.55, 10.0), "M_Souq_Sand": (0.72, 7.0),
    "M_Souq_Wood": (0.85, 0.0), "M_Souq_Damp": (0.75, 4.0), "M_Souq_Cloth0": (0.85, 0.0),
    "M_Souq_Cloth1": (0.85, 0.0), "M_Souq_Cloth2": (0.80, -2.0),
}
# Grime, all of it a colour to mix toward, never a multiply: a multiply
# of the darkest stone would take it under the ink floor. Soot streaks run
# down the walls (the torus vector's across pair x7, its down pair x0.8, so
# the noise changes fast across and slowly down), SOOT["dark"] of the
# wall's own tone where the streak ramp (lo..hi, about 30 % of a wall) is
# full; the wall's foot is damp (DAMP x the pier, a salt speckle of the
# bleached stone where the noise is over 0.72); the flagstones' mortar is
# MORTAR x the trodden dark; a puddle PUDDLE_TONE x the flagstone; iron
# rusts where a noise at RUST_AT["scale"] a tile is over RUST_AT["above"].
# Every one is held at the floor: none goes under WEATHER["lo"].
SOOT = dict(across=7.0, down=0.8, lo=0.55, hi=0.70, dark=0.50)
DAMP = dict(tone=0.55, salt_above=0.72, salt=0.40, salt_tone=0.8)
MORTAR = 0.70
PUDDLE_TONE = 0.35
RUST_AT = dict(scale=5.0, above=0.48)
WEAR = dict(flagstone=0.35, brick=0.25)      # how far the grime noise takes a slab toward its soot
# roughness, per material; flagstone's is a range, low in the hollows,
# where water stands, so a fire streaks across a wet street
ROUGH = dict(flagstone=(0.55, 0.85), puddle=0.04, damp=0.95, iron=0.45, rust=0.90, metallic=0.55,
             ember=0.80, brick=0.88, mud=0.92, plaster=0.85, sand=0.95, cloth=0.72, wood=0.62, gatewall=0.90,
             sack=0.95, clay=0.70, rug=0.92, leaf=0.70, slab=0.82, planks=0.72, asphalt=0.88, grit=0.95)
EMBER = dict(base=(0.02, 0.01, 0.005), emission=(1.0, 0.30, 0.06), strength=8.0)   # what burns: exempt from the floor

# The night: where fire stands, and how bright. A fire's intensity comes
# from the pool it must light, not a guess: a point at height h over the
# ground gives it I h / (rho^2 + h^2)^1.5, in units of the moon's own
# ground irradiance, so a pool of radius R (where the fire equals the moon)
# needs I = (R^2 + h^2)^1.5 / h. A pyre is sized so the two either side of
# a fight, at_m from its centre, give it `share` of the moon each. Blender
# watts are 4 pi I x the render moon's ground irradiance; UE candela are
# I x WORLD_RIG's (lux x sin of its pitch). Unreal-only, not the browser's.
NIGHT = dict(
    moon_pitch=SUN_PITCH,
    brazier=dict(h=1.20, pool_m=4.5, half=30.0, mesh="SM_Souq_Brazier"),
    pyre=dict(h=2.90, share=0.70, at_m=10.3, half=25.0, mesh="SM_Souq_Cresset"),
    lantern=dict(pool_m=2.0, aim_down=40.0, cone=55.0, lit_within_m=10.0),
    street_step_m=30.0, step_jitter=0.25, min_gap_m=12.0, fight_clear_m=1.0, prop_clear_m=1.5,
    door_off_m=1.2, door_in_m=1.0, off_street_cm=30.0, site_margin_cm=30.0,
    temp_k=1800.0, lantern_hex=BROWSER_ART["lantern"], smoke=dict(r_m=0.6, h_m=4.0, extinction=0.5),
    budget=dict(shadowed=32, lights=96, smoke=32), lit_share=(0.20, 0.50), dark_run_m=40.0)
FIRE_KINDS = ("brazier", "pyre")
# What the night's lights cost (2026-10-03, "light and brightness
# optimization"; Source/SaudFighter/Combat/SaudLight.h, held to it by
# Tools/look/lighting.py): every light is drawn while its pool is at least
# `degrees` across from the eye and fades over the last `fade` of that; a
# fire spawned shadowed carries `tag`, and the game lets only the nearest
# few of those cast (USaudLightSubsystem).
LIGHT_CULL = dict(degrees=2.5, fade=0.25, tag="SaudShadow")


def draw_distance_cm(pool_m):
    """How far a light whose pool is pool_m in radius is drawn, cm."""
    return pool_m * 100.0 / math.tan(math.radians(LIGHT_CULL["degrees"]))
# the render moon: the souq sun's direction, harder, a little dimmer. Its
# colour (2026-11-19, Sodium Afterglow) is the palette's moon #998696, a dusty
# mauve (hue 330), at the luminance the cold one had (0.60, 0.70, 0.96 -> luma
# 0.698: x2.68 of the palette's own linear 0.319 0.238 0.305), so the night is
# not a step brighter; the sky, the fill under it, is the palette's sky_horizon
# #5A3345 (hue 350) at the luminance of the old slate #3a4656 (0.0595: x1.20).
# There is no separate warm fill light in this scene -- the fires are the only
# warm light, and the sky is the fill -- so the afterglow's lit_tint #D8A890
# has no light here to colour.
MOON = dict(energy=1.2, colour=(0.854, 0.639, 0.817), angle=0.55, sky="#62384b", sky_strength=0.25)
# kerb dressing at the browser's own density per metre of street (one prop
# per 265 px of its 72 m run, at the 0.70 its hash keeps): the browser's six
# keep their places, the rest are laid by this build's hash
DRESS = dict(every_m=265.0 * PX / 100.0 / 0.70, jitter=0.30, fire_clear_m=2.5, gap_cm=20.0,
             kinds=(("crate", 0.35), ("crate_broken", 0.30), ("barrel", 0.35)), per_100m=(8.0, 14.0))
# the water: a lobed edge (waves and a little jitter on `body`, never inside
# `inlet` or past 1 + wobble), thinning away over its outer rings (radius,
# wetness), and `film` of it over the flagstones, so their joints show through.
# Only the middle is open water: across `turn` (wetness) it goes from wet
# stone -- darker, rough (`damp_rough`), hardly reflecting (`damp_spec`) -- to
# the mirror (`spec`); spec levels are Blender's Specular IOR Level. With the
# mirror run out to the edge the sky in it cut a hard blue shape into the
# street that read as a hole (2026-12-31, "fix 2").
PUDDLE = dict(near_fire_m=(2.0, 6.0), every_m=22.0, r_cm=(40.0, 110.0), aspect=(0.5, 1.0), z_cm=0.3,
              wobble=0.10, sides=48, darker=0.55, gloss=0.10, film=0.76,
              body=0.80, lobes=((1, 0.06), (2, 0.15), (4, 0.10), (7, 0.04)), jitter=0.010, inlet=0.55,
              rings=((0.36, 1.0), (0.88, 0.40), (1.0, 0.0)),
              turn=(0.55, 0.95), damp_rough=0.60, damp_spec=0.12, spec=0.28)
TATTER = dict(strips=7, cut=(0.0, 0.38), slit=0.01, tip=0.04)
AWNING = dict(out=1.10, drop=0.35, tongues=9, tongue=(0.0, 0.30), tip=0.03, share=0.40, below_top=0.10,
              min_clear_cm=220.0, variant_h=380.0, clear_street_cm=30.0)
PLINTH = dict(h=0.40, proud=0.012)
# 2026-12-31 ("improve visual"; all Unreal-only): roof beam ends over the
# stalls and along the warehouses, shuttered windows, goods standing in the
# stalls' bays, and date palms in the plots the market left empty
BEAM = dict(r=0.055, out=0.30, every=0.62)
PALM = dict(trunks=(5.2, 6.2, 7.2), trunk_r=0.23, crown_r=2.2, fronds=12, leaflets=16, share=0.75,
            clear_street_cm=100.0, clear_fire_cm=100.0, clear_wall_cm=40.0, rim_cm=260.0, least=8)


def _load_gates():
    """The System's portals (Tools/blender/build_gates.py): which portal a
    gate and the arena's door wear, and the rules they stand by. Plain
    Python at import."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_gates", os.path.join(HERE, "build_gates.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATES = _load_gates()


def extent_of(stage):
    return max(MIN_EXTENT, min(MAX_EXTENT, float(stage["Length"]) * LENGTH_TO_EXTENT))

def spiral(t, extent, phase):
    angle = phase + t * 1.35 * 2.0 * math.pi
    radius = extent * (0.18 + 0.68 * t)
    return (math.cos(angle) * radius, math.sin(angle) * radius)

def hash01(n):
    x = n & 0xFFFFFFFF
    x ^= x >> 16; x = (x * 2246822519) & 0xFFFFFFFF
    x ^= x >> 13; x = (x * 3266489917) & 0xFFFFFFFF
    x ^= x >> 16
    return (x & 0xFFFFFF) / 16777215.0

def hashv(i, seed=0):
    """index.html:hashv, the browser's own scatter."""
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return x - math.floor(x)

def lerp(a, b, t): return a + (b - a) * t

def dist_to_path(path, x, y):
    best = 1e18
    for i in range(1, len(path)):
        ax, ay = path[i - 1]; bx, by = path[i]
        abx, aby = bx - ax, by - ay
        len2 = abx * abx + aby * aby
        t = 0.0 if len2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / len2))
        best = min(best, math.hypot(x - (ax + abx * t), y - (ay + aby * t)))
    return best

def nearest_on_path(path, x, y):
    return min(path, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)

def _leaves_ribbon(p, u, edge, j, reach=8):
    """Distance along the ray p + u*s at which it first crosses either edge
    of the ribbon, looking only at the edge segments within `reach` samples
    of path vertex j (the spiral's next turn is not this spur's edge). The
    ribbon's own half width if it crosses neither."""
    best = None
    for side in (1, -1):
        E = edge[side]
        for k in range(max(1, j - reach), min(len(E) - 1, j + reach) + 1):
            (x0, y0), (x1, y1) = E[k - 1], E[k]
            dx, dy = x1 - x0, y1 - y0
            den = u[0] * dy - u[1] * dx
            if abs(den) < 1e-9: continue
            tx, ty = x0 - p[0], y0 - p[1]
            sd = (tx * dy - ty * dx) / den; r = (tx * u[1] - ty * u[0]) / den
            if sd > 1e-6 and -1e-6 <= r <= 1.0 + 1e-6 and (best is None or sd < best):
                best = sd
    return best if best is not None else STREET_HALF_WIDTH / 100.0


def banner_of(r, m):
    """A stall's banner as an instance row of its own: the browser's banner
    hung in the arcade bay (THEME.souq), sized to the stall in the stall's
    frame and taken to the world through the stall's yaw and scale ONCE.
    The first version parented it to the stall in Blender and multiplied
    by the scale as well, so 43 of 216 hung in front of the piers -- and it
    was never a row, so the manifest and the editor had no banners at all.
    Centimetres, degrees, and a scale that is the banner's own metres on a
    one-metre quad."""
    A = BROWSER_ART
    w, d, h = m["w"], m["d"], m["h"]
    pier_h = h * A["pier_h"] / A["arch_outer"]
    bw = w * A["banner_w"] / A["bay_w"]; bh = h * A["banner_h"] / A["arch_outer"]
    bx = -w * 0.5 + w * (A["banner_x"] + A["banner_w"] * 0.5) / A["bay_w"]
    bz = pier_h + (h * A["arch_peak"] / A["arch_outer"] - pier_h) * 0.5 - bh * 0.5
    by = -d * 0.5 + RECESS * 100.0 * 0.45
    sx, sy, sz = r["scale"]
    lx, ly, lz = bx * sx, by * sy, bz * sz
    a = math.radians(r["yaw"]); c, s_ = math.cos(a), math.sin(a)
    return dict(slot="Structures", mesh="SM_Souq_Banner%d%s" % (r["banner"], r.get("tear", "a")), kind="banner",
                x=r["x"] + lx * c - ly * s_, y=r["y"] + lx * s_ + ly * c, z=lz, yaw=r["yaw"],
                scale=(bw / 100.0 * sx, 1.0, bh / 100.0 * sz))


def facing(x, y, tx, ty):
    """Yaw in degrees that points a mesh's front (its local -Y) at (tx, ty)."""
    return math.degrees(math.atan2(tx - x, -(ty - y)))


# ------------------------------------------------ the night: light and cloth
def moon_blender():
    """The render moon's irradiance on the ground, W/m^2 (Cycles sun units)."""
    return MOON["energy"] * math.sin(math.radians(NIGHT["moon_pitch"]))


def moon_ue(rig=None):
    """WORLD_RIG's moon on the ground, lux: its illuminance times the sine
    of its elevation. Every candela in the world is sized against this."""
    rig = _world_rig() if rig is None else rig
    return rig["lux"] * math.sin(math.radians(-rig["pitch"]))


def intensity(kind):
    """A fire's intensity in moon-ground-irradiance x m^2 (see NIGHT)."""
    k = NIGHT[kind]
    if kind == "pyre":
        return k["share"] * (k["at_m"] ** 2 + k["h"] ** 2) ** 1.5 / k["h"]
    return (k["pool_m"] ** 2 + k["h"] ** 2) ** 1.5 / k["h"]


def pool_of(I, h):
    """The radius (m) inside which a point of intensity I at height h out-lights the moon."""
    return math.sqrt(max(0.0, (I * h) ** (2.0 / 3.0) - h * h))


def watts(I):
    """Cycles point-light power for intensity I: 4 pi I x the render moon."""
    return 4.0 * math.pi * I * moon_blender()


def candela(I, rig=None):
    return I * moon_ue(rig)


def ground_light(fires, x, y):
    """What the fires give the ground at (x, y) cm, in moons."""
    e = 0.0
    for f in fires:
        rho2 = ((f["x"] - x) / 100.0) ** 2 + ((f["y"] - y) / 100.0) ** 2
        e += f["I"] * f["h"] / (rho2 + f["h"] ** 2) ** 1.5
    return e


def _arc(path):
    s = [0.0]
    for i in range(1, len(path)):
        s.append(s[-1] + math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
    return s


def _at(path, s_, s):
    """The point and unit tangent at arc length s along the path."""
    s = max(0.0, min(s_[-1], s))
    i = 1
    while i < len(s_) - 1 and s_[i] < s:
        i += 1
    (ax, ay), (bx, by) = path[i - 1], path[i]
    seg = (s_[i] - s_[i - 1]) or 1.0; u = (s - s_[i - 1]) / seg
    return ax + (bx - ax) * u, ay + (by - ay) * u, (bx - ax) / seg, (by - ay) / seg


def _kerb(path, s_, s, side, half, off_street=False):
    """Where a thing `half` across stands at arc length s on one side:
    on the street at the kerb (its half-width, at least 40 cm, in from the
    edge, as the browser's props stand), or -- a derived district, whose
    street is paving the world keeps clear of solids -- just off it."""
    x, y, tx, ty = _at(path, s_, s)
    lx, ly = -ty, tx
    if off_street:
        across = side * (STREET_HALF_WIDTH + half + NIGHT["off_street_cm"])
    else:
        across = side * (STREET_HALF_WIDTH - max(40.0, half))
    return x + lx * across, y + ly * across, math.degrees(math.atan2(ty, tx))


def _seg_dist(x, y, a, b):
    (ax, ay), (bx, by) = a, b
    abx, aby = bx - ax, by - ay; l2 = abx * abx + aby * aby
    t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / l2))
    return math.hypot(x - (ax + abx * t), y - (ay + aby * t))


def _spurs(Q):
    """The paving that leaves the spiral: (a, b, half width) per spur."""
    return [(s["a"], s["b"], s["width"] * 0.5) for s in Q.get("street", [])[len(Q["path"]) - 1:]]


def _rect_dist(x, y, r):
    """From a point to a box (x, y, yaw, sx, sy) on the ground, cm."""
    a = math.radians(r[2]); dx, dy = x - r[0], y - r[1]
    lx, ly = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return math.hypot(max(0.0, abs(lx) - r[3] * 0.5), max(0.0, abs(ly) - r[4] * 0.5))


def hem(n, cut, seed):
    """A torn hem: how far up (0..1 of the cloth, or metres) each of n
    tongues is cut, by this build's hash."""
    lo, hi = cut
    return [lo + (hi - lo) * hash01(seed + k * 31) for k in range(n)]


def banner_hem(i, tear):
    return hem(TATTER["strips"], TATTER["cut"], 7717 + i * 173 + (0 if tear == "a" else 89))


def awning_hem(i):
    return hem(AWNING["tongues"], AWNING["tongue"], 8123 + i * 173)


def lantern_local(w, d, h):
    """The lantern glass's centre in a stall's own frame (metres), from the
    browser's bay numbers -- the ONE place build_stall and the night take it
    from. Returns (x, y, z, glass radius)."""
    A = BROWSER_ART
    lx = -w * 0.5 + w * A["lantern_x"] / A["bay_w"]
    lr = A["lantern_r"] * CM_PER_DRAWN_PX / 100.0
    apex = h * A["arch_peak"] / A["arch_outer"]
    return lx, -d * 0.5 + RECESS * 0.45, apex - LANTERN_DROP - lr * 1.1, lr


def _to_world(r, lx, ly, lz):
    """A point in a placed row's own frame (cm) through its scale and yaw, once."""
    sx, sy, sz = r["scale"]
    a = math.radians(r["yaw"]); c, s_ = math.cos(a), math.sin(a)
    lx, ly, lz = lx * sx, ly * sy, lz * sz
    return r["x"] + lx * c - ly * s_, r["y"] + lx * s_ + ly * c, lz


def awning_of(r, m):
    """A stall's torn awning as an instance row, like banner_of: hung from
    the parapet (AWNING below_top under the stall's top), running out
    AWNING out and down AWNING drop over the plot's front, placed through
    the stall's yaw and scale once. The mesh is a metre wide and its out
    and drop are metres, so only its width takes the stall's."""
    x, y, z = _to_world(r, 0.0, -m["d"] * 0.5, m["h"] - AWNING["below_top"] * 100.0)
    return dict(slot="Cloth", mesh="SM_Souq_Awning%d" % r["banner"], kind="awning", x=x, y=y, z=z,
                yaw=r["yaw"], scale=(m["w"] / 100.0 * r["scale"][0], 1.0, 1.0), stall_h=m["h"] * r["scale"][2],
                variant_h=m["h"])


def _fire(kind, x, y, z, yaw, rig, **kw):
    k = NIGHT[kind]; I = intensity(kind)
    return dict(kind=kind, mesh=k["mesh"], x=x, y=y, z=z, yaw=yaw, scale=(1.0, 1.0, 1.0),
                h=k["h"], half=k["half"], I=I, pool=pool_of(I, k["h"]), watts=watts(I), cd=candela(I, rig),
                temp=NIGHT["temp_k"], shadow=True, smoke=dict(NIGHT["smoke"]), **kw)


def night(P, off_street=False, rig=None):
    """Where fire stands, and the lanterns that are lit -- the souq's, and
    (off_street) a derived district's, by the same rules:

    1. a pyre either side of every fight and the gate, on the street at
       arc length +-(r + half + fight_clear) from it, walked out until clear
       of the fight (SITE_RADIUS, check 6's), alternate kerbs;
    2. a brazier every street_step_m +- step_jitter, a hashed kerb, skipped
       in a fight, within prop_clear_m of a prop, min_gap_m of another fire,
       or in the mouth of a spur;
    3. two braziers at every way out, either side of its spur, door_in_m
       inside the rim;
    4. a lantern lit in each stall whose front is within lit_within_m of the
       centre line, at its glass, aimed out of its arch.

    P needs path, sites, doors, props and idx; street (the spurs), solids
    ((x, y, half), what a fire may not stand in) and, for lanterns, blocks
    and meshes, when it has them."""
    rig = _world_rig() if rig is None else rig
    path, sites = P["path"], P["sites"]
    s_ = _arc(path); total = s_[-1]
    spurs = _spurs(P); solids = P.get("solids", [])
    z = 0.0 if off_street else STREET_Z_CM
    fires = []

    def clear(x, y, half):
        if any(math.hypot(s["x"] - x, s["y"] - y) <= SITE_RADIUS + half + NIGHT["site_margin_cm"] for s in sites):
            return False
        if any(_seg_dist(x, y, a, b) < w + half + NIGHT["site_margin_cm"] for a, b, w in spurs):
            return False
        return not any(math.hypot(sx - x, sy - y) < sh + half + NIGHT["site_margin_cm"] for sx, sy, sh in solids)

    def near_prop(x, y, d):
        return any(math.hypot(p["x"] - x, p["y"] - y) < d for p in P["props"])

    # 1. the fights and the gate
    for s in sites:
        i0 = min(range(len(path)), key=lambda k: (path[k][0] - s["x"]) ** 2 + (path[k][1] - s["y"]) ** 2)
        half = NIGHT["pyre"]["half"]
        for sign in (-1, 1):
            ss = s_[i0] + sign * (s["r"] + half + NIGHT["fight_clear_m"] * 100.0)
            for _ in range(80):
                x, y, yaw = _kerb(path, s_, ss, sign, half, off_street)
                if clear(x, y, half):
                    break
                ss += sign * 50.0
            else:
                continue
            if 0.0 < ss < total:
                fires.append(_fire("pyre", x, y, z, yaw, rig, s=ss, site=(s["kind"], s["i"])))
    # 2. the street between
    step = NIGHT["street_step_m"] * 100.0; half = NIGHT["brazier"]["half"]
    ss, n = step * 0.5, 0
    while ss < total - 500.0:
        j = (hash01(P["idx"] * 4051 + n * 29 + 5) - 0.5) * 2.0 * NIGHT["step_jitter"]
        at_s = ss + j * step
        side = 1.0 if hash01(P["idx"] * 4051 + n * 29 + 6) < 0.5 else -1.0
        x, y, yaw = _kerb(path, s_, at_s, side, half, off_street)
        if clear(x, y, half) and not near_prop(x, y, NIGHT["prop_clear_m"] * 100.0) \
                and all(abs(f["s"] - at_s) > NIGHT["min_gap_m"] * 100.0 for f in fires):
            fires.append(_fire("brazier", x, y, z, yaw, rig, s=at_s))
        ss += step; n += 1
    # 3. every way out
    door_fires = []
    for side, (dx, dy) in sorted(P["doors"].items()):
        r = math.hypot(dx, dy); tx, ty = -dy / r, dx / r; ux, uy = dx / r, dy / r
        off = STREET_HALF_WIDTH * 1.6 * 0.5 + half + NIGHT["door_off_m"] * 100.0
        for sg in (-1, 1):
            x = dx + tx * off * sg - ux * NIGHT["door_in_m"] * 100.0
            y = dy + ty * off * sg - uy * NIGHT["door_in_m"] * 100.0
            door_fires.append(_fire("brazier", x, y, 0.0, math.degrees(math.atan2(uy, ux)), rig, door=side))
    # 4. the lanterns
    lanterns = []
    L = NIGHT["lantern"]
    for bi, b in enumerate(P.get("blocks", [])):
        if b["kind"] != "stall":
            continue
        m = P["meshes"][b["mesh"]]
        fx, fy, _ = _to_world(b, 0.0, -m["d"] * 0.5, 0.0)
        if dist_to_path(path, fx, fy) >= L["lit_within_m"] * 100.0:
            continue
        lx, ly, lz, _ = lantern_local(m["w"] / 100.0, m["d"] / 100.0, m["h"] / 100.0)
        x, y, gz = _to_world(b, lx * 100.0, ly * 100.0, lz * 100.0)
        h = gz / 100.0
        I = (L["pool_m"] ** 2 + h * h) ** 1.5 / h
        lanterns.append(dict(kind="lantern", x=x, y=y, z=gz, yaw=b["yaw"], pitch=-L["aim_down"], cone=L["cone"],
                             h=h, I=I, watts=watts(I), cd=candela(I, rig), stall=bi, shadow=False,
                             hex=NIGHT["lantern_hex"]))
    return fires, door_fires, lanterns


def _dress(P):
    """Kerb props at the browser's density per metre (DRESS), after the
    fires: skipped in a fight, near a fire, on another prop, in a spur's
    mouth or in a block."""
    path, sites = P["path"], P["sites"]; s_ = _arc(path); total = s_[-1]
    spurs = _spurs(P); every = DRESS["every_m"] * 100.0
    fires = [p for p in P["props"] if p["kind"] in FIRE_KINDS]
    kinds, acc = [], 0.0
    for k, w in DRESS["kinds"]:
        acc += w; kinds.append((acc, k))
    mesh_of = dict(crate="SM_Souq_Crate", crate_broken="SM_Souq_CrateBroken", barrel="SM_Souq_Barrel")
    out = []
    ss, n = every * 0.5, 0
    while ss < total - 160.0 * PX:
        seed = P["idx"] * 6007 + n * 37
        at_s = ss + (hash01(seed + 1) - 0.5) * 2.0 * DRESS["jitter"] * every
        side = 1.0 if hash01(seed + 2) < 0.5 else -1.0
        kind = next(k for a, k in kinds if hash01(seed + 3) * acc <= a)
        m = P["meshes"][mesh_of[kind]]; half = max(m["w"], m["d"]) * 0.5
        x, y, yaw = _kerb(path, s_, at_s, side, half)
        ok = all(math.hypot(s["x"] - x, s["y"] - y) > SITE_RADIUS + half for s in sites)
        ok = ok and all(math.hypot(f["x"] - x, f["y"] - y) >= DRESS["fire_clear_m"] * 100.0 for f in fires)
        ok = ok and all(math.hypot(p["x"] - x, p["y"] - y) > half + max(P["meshes"][p["mesh"]]["w"], P["meshes"][p["mesh"]]["d"]) * 0.5
                        + DRESS["gap_cm"] for p in P["props"] + out)
        ok = ok and all(_seg_dist(x, y, a, b) >= w + half for a, b, w in spurs)
        ok = ok and all(math.hypot(b["x"] - x, b["y"] - y) > max(b["w"], b["dep"]) * 0.5 for b in P["blocks"])
        if ok:
            out.append(dict(kind=kind, mesh=mesh_of[kind], x=x, y=y, z=STREET_Z_CM, scale=(1.0, 1.0, 1.0),
                            yaw=yaw + (hash01(seed + 4) - 0.5) * 30.0, t=at_s / total, dressing=True))
        ss += every; n += 1
    return out


def puddle_outline():
    """The water's edge at scale 1 (a metre across): lobes from a few waves
    and a little jitter on hashed phases, never past the reach the placement
    allows, 0.5 * (1 + wobble)."""
    n = PUDDLE["sides"]; reach = 0.5 * (1.0 + PUDDLE["wobble"])
    pts = []
    for k in range(n):
        a = 2.0 * math.pi * k / n
        f = PUDDLE["body"] + sum(amp * math.sin(m * a + 2.0 * math.pi * hash01(9901 + m * 13)) for m, amp in PUDDLE["lobes"])
        f += PUDDLE["jitter"] * (2.0 * hash01(9907 + k * 13) - 1.0)
        r = reach * min(1.0, max(PUDDLE["inlet"], f))
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return pts


def _puddles(P):
    """Wet stone: one puddle beside each street fire, so it holds the fire,
    and hashed extras every PUDDLE every_m, wholly on the flagstones."""
    path = P["path"]; s_ = _arc(path); total = s_[-1]
    fires = [p for p in P["props"] if p["kind"] in FIRE_KINDS]
    spots = [(f["s"], f["x"], f["y"], k) for k, f in enumerate(fires)]
    k0 = len(spots); ss = PUDDLE["every_m"] * 100.0 * 0.5
    while ss < total - 300.0:
        spots.append((ss, None, None, len(spots))); ss += PUDDLE["every_m"] * 100.0
    out = []
    for s0, fx, fy, k in spots:
        seed = P["idx"] * 7121 + k * 53
        r = lerp(*PUDDLE["r_cm"], hash01(seed + 1)); asp = lerp(*PUDDLE["aspect"], hash01(seed + 2))
        reach = r * (1.0 + PUDDLE["wobble"])
        if fx is None:
            at_s = s0 + (hash01(seed + 3) - 0.5) * PUDDLE["every_m"] * 100.0 * 0.5
            across = (hash01(seed + 4) * 2.0 - 1.0) * (STREET_HALF_WIDTH - 10.0 - reach)
        else:
            d = lerp(*PUDDLE["near_fire_m"], hash01(seed + 3)) * 100.0
            at_s = s0 + (d if hash01(seed + 5) < 0.5 else -d)
            x0, y0, tx, ty = _at(path, s_, s0)
            side = 1.0 if (fx - x0) * -ty + (fy - y0) * tx > 0 else -1.0     # the fire's own kerb
            across = side * hash01(seed + 4) * (STREET_HALF_WIDTH - 10.0 - reach)
        x, y, tx, ty = _at(path, s_, at_s)
        x, y = x - ty * across, y + tx * across
        if dist_to_path(path, x, y) + reach > STREET_HALF_WIDTH - 10.0:
            continue                         # where the spiral bends, the kerb is nearer than it looks
        if any(math.hypot(p["x"] - x, p["y"] - y) < reach + max(P["meshes"][p["mesh"]]["w"], P["meshes"][p["mesh"]]["d"]) * 0.5
               for p in P["props"]):
            continue
        if any(math.hypot(q["x"] - x, q["y"] - y) < reach + q["reach"] for q in out):
            continue
        out.append(dict(slot="Wet", kind="puddle", mesh="SM_Souq_Puddle", x=x, y=y, z=STREET_Z_CM + PUDDLE["z_cm"],
                        yaw=math.degrees(math.atan2(ty, tx)) + (hash01(seed + 6) - 0.5) * 60.0,
                        scale=(2.0 * r / 100.0, 2.0 * r * asp / 100.0, 1.0), reach=reach, near_fire=fx is not None))
    return out


# ------------------------------------------------------------------- data
def load():
    with open(os.path.join(DATA, "DT_Stages.json"), encoding="utf-8") as f:
        stages = json.load(f)
    with open(os.path.join(DATA, "DT_World.json"), encoding="utf-8") as f:
        world = json.load(f)
    stage = next(s for s in stages if s["Name"] == STAGE_NAME)
    return stages, world, stage


# ------------------------------------------------------------------- plan
def plan(bearing=None, street_mesh="SM_Souq_Street"):
    """`bearing` is where each way out faces, in degrees; left out, the
    standalone level's BEARING. The open world (Tools/levels/build_world.py)
    passes its own, and names its street mesh apart, because the street is
    baked into one mesh with its spurs out to the doors and the world's
    doors are somewhere else."""
    bearing = dict(BEARING if bearing is None else bearing)
    stages, world, stage = load()
    idx = stage["Index"]
    L = max(1.0, float(stage["Length"]))
    E = extent_of(stage)
    phase = hash01(idx * 977 + 13) * 2.0 * math.pi
    v = SOUQ
    path = [spiral(i / float(PATH_SAMPLES - 1), E, phase) for i in range(PATH_SAMPLES)]

    # --- the game's own actors for this level, as build_levels.plan_level places them
    actors = []
    def act(kind, name, x, y, z, **props): actors.append(dict(kind=kind, name=name, x=x, y=y, z=z, props=props))
    act("WaveDirector", "WaveDirector", 0.0, 0.0, 0.0, StageRow=stage["Name"])
    sites = []
    for wi, w in enumerate(stage.get("Waves", [])):
        if w["TriggerDistance"] < 0: continue
        t = min(1.0, max(0.0, w["TriggerDistance"] / L)); sx, sy = spiral(t, E, phase)
        act("WaveMarker", "Wave_%d_trigger" % (wi + 1), sx, sy, 2.0, fighters=len(w["Fighters"]))
        sites.append(dict(kind="wave", i=wi, x=sx, y=sy, r=SITE_RADIUS, t=t, fighters=list(w["Fighters"])))
    gate = None
    for gi, g in enumerate(stage.get("Gates", [])):
        t = min(1.0, max(0.0, g["Distance"] / L)); sx, sy = spiral(t, E, phase + 0.5)
        act("Gate", "Gate_%d_%s" % (gi + 1, g["Type"]), sx, sy, 150.0, GateType=g["Type"], RewardAbility=g["RewardAbility"],
            RewardExperience=g["RewardExperience"], GateId="%s_gate%d" % (stage["Name"], gi + 1), **GATES.gate_props(g["Type"]))
        sites.append(dict(kind="gate", i=gi, x=sx, y=sy, r=SITE_RADIUS * 0.7, gate=g, t=t))
        nx, ny = nearest_on_path(path, sx, sy)
        gate = dict(x=sx, y=sy, yaw=facing(sx, sy, nx, ny), type=g["Type"])
    area = next((a for a in world["Areas"] if a["Index"] == idx), None)
    doors = {}
    for side, back in (("West", "East"), ("East", "West"), ("Door", "West")):
        link = area.get(side) if area else None
        if not link: continue
        dest = stages[link["To"]]; rad = math.radians(bearing[side]); r = E - EXIT_MARGIN
        x, y = math.cos(rad) * r, math.sin(rad) * r
        after = stages[link["AfterCleared"]]["Name"] if link["AfterCleared"] >= 0 else ""
        act("Exit", "Exit_%s_to_%s" % (side, dest["Name"]), x, y, 300.0, Side=side, DestinationLevel="L_" + dest["Name"],
            DestinationStage=dest["Name"], RequiredAbility=link["RequiredAbility"], AfterClearedStage=after, ArriveAt=back,
            **GATES.exit_props(dest["Name"], stages))
        doors[side] = (x, y)
    sx, sy = doors["West"] if "West" in doors else (300.0, 0.0)
    act("PlayerStart", "PlayerStart", sx, sy, 110.0)

    # --- the street: the spiral and a spur to everything on it, as build_world paves it
    street = [dict(a=path[i - 1], b=path[i], width=STREET_HALF_WIDTH * 2.0) for i in range(1, len(path))]
    for s in sites:
        nx, ny = nearest_on_path(path, s["x"], s["y"])
        if math.hypot(s["x"] - nx, s["y"] - ny) >= 100.0:
            street.append(dict(a=(nx, ny), b=(s["x"], s["y"]), width=STREET_HALF_WIDTH * 1.3))
    for dx, dy in doors.values():
        nx, ny = nearest_on_path(path, dx, dy)
        street.append(dict(a=(nx, ny), b=(dx, dy), width=STREET_HALF_WIDTH * 1.6))

    # --- the plots: build_world.blocks_of, verbatim in its numbers, plus what
    #     this needs of each -- which stall variant, and facing the street
    blocks = []
    inner = E - (v["max_w"] * 0.5 + 300.0)
    ring, r = 0, E * 0.13
    while r < E * 0.99:
        n = max(6, int(round(2.0 * math.pi * r / v["spacing"])))
        for k in range(n):
            salt = idx * 7919 + ring * 131 + k * 17
            wobble = (hash01(salt) - 0.5) * (2.0 * math.pi / n) * 0.8
            angle = k * 2.0 * math.pi / n + wobble
            radius = r + (hash01(salt + 1) - 0.5) * v["spacing"] * 0.35
            x, y = math.cos(angle) * radius, math.sin(angle) * radius
            if hash01(salt + 2) > v["density"]: continue
            if math.hypot(x, y) > inner: continue
            tall = hash01(salt + 3) < v["tall_chance"]
            w = lerp(v["min_w"], v["max_w"], hash01(salt + 4))
            dep = lerp(v["min_w"], v["max_w"], hash01(salt + 5))
            h = (lerp(v["tall_min"], v["tall_max"], hash01(salt + 6)) if tall else lerp(v["min_h"], v["max_h"], hash01(salt + 6)))
            half = max(w, dep) * 0.5
            if dist_to_path(path, x, y) < STREET_HALF_WIDTH + half + CLEARANCE: continue
            if any(math.hypot(s["x"] - x, s["y"] - y) < s["r"] + half + CLEARANCE for s in sites): continue
            nx, ny = nearest_on_path(path, x, y)
            yaw = facing(x, y, nx, ny) + (hash01(salt + 7) - 0.5) * v["yaw_jitter"]
            blocks.append(dict(kind=v["tall"] if tall else v["block"], x=x, y=y, w=w, dep=dep, h=h, yaw=yaw,
                               salt=salt, dome=hash01(salt + 8) > BROWSER_ART["dome_chance"], banner=k % 3))
        r += v["spacing"]; ring += 1

    # --- the minaret: placed, not sprinkled. The first tall plot the lattice
    #     made becomes it; the rest stay warehouses.
    minaret = None
    for b in blocks:
        if b["kind"] == "warehouse":
            minaret = dict(x=b["x"], y=b["y"], salt=b["salt"]); b["kind"] = "minaret"; break

    # --- the rim, gapped at every way out
    rim = []
    e = E - 100.0
    n = max(8, int(round(2.0 * math.pi * e / RIM_SEGMENT)))
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        x, y = math.cos(ang) * e, math.sin(ang) * e
        if any(math.hypot(d[0] - x, d[1] - y) < RIM_GAP for d in doors.values()): continue
        h = lerp(v["rim_min"], v["rim_max"], hash01(idx * 31 + i))
        # The wall mesh runs along its local X and fronts -Y, like every
        # kind here; turned a quarter less than its bearing it runs along
        # the rim and fronts the street. Until 2026-09-23 it was turned to
        # the bearing itself, and all 78 walls stood out from the district
        # like fins -- check() 3 holds it now.
        rim.append(dict(x=x, y=y, yaw=math.degrees(ang) - 90.0, h=h))

    # --- the props: index.html buildProps, in the browser's own pixels and
    #     hash, then along the spiral. "Crates and barrels LINE the streets"
    #     (the browser's own comment on buildProps): its z is the depth of a
    #     flat playfield, 0 at the back wall, 1 at the front, and a crate
    #     anywhere across it is in the fight, because in the browser you
    #     smash it mid-fight. This build has no breakable prop and a static
    #     crate in the lane is a wall, so z picks the SIDE of the street --
    #     back is the left of the way through -- and the crate stands at the
    #     kerb, its own half-width in from the edge.
    props = []
    seed = (idx + 1) * 7
    len_px = L / PX
    x_px = 430.0
    while x_px < len_px - 160.0:
        if hashv(x_px, seed + 31) >= 0.30:
            xj = x_px + hashv(x_px, seed + 32) * 110.0
            z = 0.16 + hashv(x_px, seed + 33) * 0.72
            kind = "crate" if hashv(x_px, seed + 34) < 0.5 else "barrel"
            t = min(1.0, xj / len_px)
            cx, cy = spiral(t, E, phase)
            ax, ay = spiral(min(1.0, t + 0.002), E, phase); dx, dy = ax - cx, ay - cy
            dl = math.hypot(dx, dy) or 1.0; lx, ly = -dy / dl, dx / dl           # the left normal
            side = -1.0 if z < 0.5 else 1.0
            across = side * (STREET_HALF_WIDTH - 40.0)
            # half the browser's crates are broken (Unreal-only: seed + 36)
            if kind == "crate" and hashv(x_px, seed + 36) < 0.5:
                kind = "crate_broken"
            props.append(dict(kind=kind, x=cx - lx * across, y=cy - ly * across, z=STREET_Z_CM,
                              yaw=math.degrees(math.atan2(dy, dx)) + (hashv(x_px, seed + 35) - 0.5) * 30.0, t=t))
        x_px += 265.0

    # --- the mesh kinds, and which each plot takes
    meshes = {}
    # A plot is 2.6-5.5 m wide and, independently, 2.6-5.5 m deep (the
    # lattice draws them separately), 2.6-4.2 m high or 7-10 for a warehouse.
    # A variant per (width, depth, height) bucket keeps the residual scale on
    # every axis inside 0.80-1.25, which is what check() holds it to: a
    # brick stretched a quarter reads as a brick, one stretched double does
    # not. Twelve stall variants and twelve warehouse variants.
    WIDTHS, DEPTHS = (300.0, 400.0, 500.0), (300.0, 450.0)
    STALL_H, WARE_H = (300.0, 380.0), 850.0
    def near(vals, x): return min(vals, key=lambda a: abs(a - x))
    def variant(kind, w, dep, h, dome=False):
        vw, vd = near(WIDTHS, w), near(DEPTHS, dep)
        if kind == "stall":
            vh = near(STALL_H, h)
            name = "SM_Souq_Stall_W%dD%dH%d" % (vw / 100, vd / 10, vh / 10)
            meshes.setdefault(name, dict(kind="stall", w=vw, d=vd, h=vh))
            return name, (w / vw, dep / vd, h / vh)
        if kind == "warehouse":
            vh = WARE_H
            name = "SM_Souq_Warehouse_W%dD%d_%s" % (vw / 100, vd / 10, "Dome" if dome else "Crenel")
            meshes.setdefault(name, dict(kind="warehouse", w=vw, d=vd, h=vh, dome=dome))
            return name, (w / vw, dep / vd, h / vh)
        raise KeyError(kind)
    for b in blocks:
        if b["kind"] == "minaret":
            b["mesh"], b["scale"] = "SM_Souq_Minaret", (1.0, 1.0, 1.0)
        else:
            b["mesh"], b["scale"] = variant(b["kind"], b["w"], b["dep"], b["h"], b.get("dome", False))
    for w in rim:
        vh = 240.0 if w["h"] < 280.0 else 320.0
        w["mesh"], w["scale"] = "SM_Souq_Wall_H%d" % (vh / 10), (1.0, 1.0, w["h"] / vh)
        meshes.setdefault(w["mesh"], dict(kind="wall", w=RIM_SEGMENT * 0.92, d=WALL_THICK * 100.0, h=vh))
    tall_mid = 0.5 * (v["tall_min"] + v["tall_max"])
    minaret_h = tall_mid * BROWSER_ART["minaret_px"] / BROWSER_ART["far_building_px"]
    # the browser's minaret(x, y, h) takes h as the SHAFT and draws the cap
    # to 1.16 h and the finial to 1.22 h; the mesh's own height is the whole
    meshes["SM_Souq_Minaret"] = dict(kind="minaret", w=minaret_h * 0.164, d=minaret_h * 0.164, h=minaret_h * 1.22, shaft=minaret_h)
    if minaret: minaret["h"] = minaret_h
    meshes["SM_Souq_GateWall"] = dict(kind="gate", w=GATE_BOX[0], d=GATE_BOX[1], h=GATE_BOX[2])
    cw, ch = (p * CM_PER_DRAWN_PX for p in BROWSER_ART["crate_px"])
    bw, bh = (p * CM_PER_DRAWN_PX for p in BROWSER_ART["barrel_px"])
    meshes["SM_Souq_Crate"] = dict(kind="crate", w=cw, d=cw, h=ch)
    # the browser's crate, broken: its footprint exactly, the lid gone (the
    # night; Unreal-only), no taller than the crate
    meshes["SM_Souq_CrateBroken"] = dict(kind="crate_broken", w=cw, d=cw, h=ch * 0.80)
    meshes["SM_Souq_Barrel"] = dict(kind="barrel", w=bw, d=bw, h=bh)
    meshes["SM_Souq_Ground"] = dict(kind="ground", w=E * 2, d=E * 2, h=0.0)
    # the three banner colours, each torn two ways (a, b): a one-metre quad
    # each, cut into TATTER strips, scaled per stall
    for i in range(3):
        for tear in "ab":
            meshes["SM_Souq_Banner%d%s" % (i, tear)] = dict(kind="banner", w=100.0, d=0.0, colour=i, tear=tear,
                                                            h=(1.0 - min(banner_hem(i, tear)) + TATTER["tip"]) * 100.0)
        # an awning per colour: a metre wide, AWNING out and drop in metres
        meshes["SM_Souq_Awning%d" % i] = dict(kind="awning", w=100.0, d=AWNING["out"] * 100.0,
                                              h=(AWNING["drop"] + max(awning_hem(i)) + AWNING["tip"]) * 100.0, colour=i)
    meshes[street_mesh] = dict(kind="street", w=E * 2, d=E * 2, h=3.0)
    # what burns, and the wet: an iron bowl on three legs, a fire basket up a
    # pole, a puddle a metre across at scale 1 (all Unreal-only)
    meshes["SM_Souq_Brazier"] = dict(kind="brazier", w=NIGHT["brazier"]["half"] * 2.0, d=NIGHT["brazier"]["half"] * 2.0, h=95.0)
    meshes["SM_Souq_Cresset"] = dict(kind="cresset", w=NIGHT["pyre"]["half"] * 2.0, d=NIGHT["pyre"]["half"] * 2.0, h=290.0)
    meshes["SM_Souq_Puddle"] = dict(kind="puddle", w=100.0, d=100.0, h=0.0)
    for i, th in enumerate(PALM["trunks"]):
        meshes["SM_Souq_PalmTrunk%d" % i] = dict(kind="palm_trunk", w=PALM["trunk_r"] * 200.0, d=PALM["trunk_r"] * 200.0,
                                                 h=th * 100.0, variant=i)
        meshes["SM_Souq_PalmCrown%d" % i] = dict(kind="palm_crown", w=PALM["crown_r"] * 200.0, d=PALM["crown_r"] * 200.0,
                                                 h=100.0, variant=i)
    for p in props:
        p["mesh"] = {"crate": "SM_Souq_Crate", "crate_broken": "SM_Souq_CrateBroken"}.get(p["kind"], "SM_Souq_Barrel")
        p["scale"] = (1.0, 1.0, 1.0)
    # a crate in a fight is a wall in it: dropped by build_world's own block
    # test (a site's radius plus the thing's half-width), like a plot would be
    props = [p for p in props if all(math.hypot(s["x"] - p["x"], s["y"] - p["y"]) > SITE_RADIUS + max(meshes[p["mesh"]]["w"], meshes[p["mesh"]]["d"]) * 0.5
                                     for s in sites)]
    if gate:
        gate["mesh"], gate["scale"] = "SM_Souq_GateWall", (1.0, 1.0, 1.0)
    # the stalls' cloth: which tear a banner takes (the salt's parity) and
    # which stalls hang an awning (salt + 9, only the tall variant, whose
    # awning clears a man's head)
    for b in blocks:
        if b["kind"] == "stall":
            b["tear"] = "ab"[b["salt"] % 2]
            b["awning"] = hash01(b["salt"] + 9) < AWNING["share"] and meshes[b["mesh"]]["h"] == AWNING["variant_h"]

    P = dict(stage=stage, idx=idx, E=E, phase=phase, path=path, sites=sites, doors=doors, actors=actors,
             street=street, blocks=blocks, rim=rim, props=props, gate=gate, minaret=minaret, meshes=meshes, vocab=v,
             bearing=bearing, street_mesh=street_mesh)
    # --- the night: fires where crates may stand, the doors lit, the
    #     lanterns that face the street lit, the kerb dressed, the stone wet
    P["solids"] = [(b["x"], b["y"], max(b["w"], b["dep"]) * 0.5) for b in blocks]
    if gate:
        P["solids"].append((gate["x"], gate["y"], max(GATE_BOX[0], GATE_BOX[1]) * 0.5))
    fires, P["door_fires"], P["lanterns"] = night(P)
    P["props"] = props + fires
    P["props"] += _dress(P)
    P["puddles"] = _puddles(P)
    P["palms"] = _palms(P)
    P["rim_rects"] = [(w["x"], w["y"], w["yaw"], RIM_SEGMENT * 0.92, WALL_THICK * 100.0) for w in rim]
    return P


def palm_fault(P, q, others=()):
    """Why a palm may not stand here, or None -- the one rule set: _palms
    places by it and check() holds every palm to it. Centimetres. Its crown
    hangs over nothing a man walks on or fights in."""
    E, R = P["E"], PALM["crown_r"] * 100.0
    x, y = q["x"], q["y"]
    if math.hypot(x, y) > E - PALM["rim_cm"]:
        return "into the rim"
    for s in P["street"]:
        if _seg_dist(x, y, s["a"], s["b"]) < s["width"] * 0.5 + R + PALM["clear_street_cm"]:
            return "over the street"
    for s in P["sites"]:
        if math.hypot(s["x"] - x, s["y"] - y) < s["r"] + R:
            return "over a fight"
    for f in [p for p in P["props"] if p["kind"] in FIRE_KINDS] + P.get("door_fires", []):
        if math.hypot(f["x"] - x, f["y"] - y) < R + f["half"] + PALM["clear_fire_cm"]:
            return "over a fire"
    for dx, dy in P["doors"].values():
        if math.hypot(dx - x, dy - y) < RIM_GAP * 0.5 + R:
            return "in a way out"
    for b in P["blocks"]:
        # the trunk clear of the plot's corners; a tall building clear of the crown too
        clear = math.hypot(b["w"], b["dep"]) * 0.5 + (PALM["clear_wall_cm"] if b["kind"] == "stall" else R * 0.8)
        if math.hypot(b["x"] - x, b["y"] - y) < clear:
            return "in a %s" % b["kind"]
    g = P["gate"]
    if g and math.hypot(g["x"] - x, g["y"] - y) < max(GATE_BOX[0], GATE_BOX[1]) * 0.5 + R:
        return "on the gate"
    for o in others:
        if o is not q and math.hypot(o["x"] - x, o["y"] - y) < 1.6 * R:
            return "on another palm"
    return None


def _palms(P):
    """Date palms in the lattice's empty plots (the ones the density left
    out), their own salts, three heights."""
    E, v, idx = P["E"], P["vocab"], P["idx"]
    out = []
    ring, r = 0, E * 0.13
    while r < E * 0.99:
        n = max(6, int(round(2.0 * math.pi * r / v["spacing"])))
        for k in range(n):
            salt = idx * 7919 + ring * 131 + k * 17
            if hash01(salt + 2) <= v["density"] or hash01(salt + 11) > PALM["share"]:
                continue
            angle = k * 2.0 * math.pi / n + (hash01(salt + 12) - 0.5) * (2.0 * math.pi / n)
            radius = r + (hash01(salt + 13) - 0.5) * v["spacing"] * 0.6
            q = dict(x=math.cos(angle) * radius, y=math.sin(angle) * radius, yaw=hash01(salt + 14) * 360.0,
                     variant=int(hash01(salt + 15) * 3.0) % 3)
            if palm_fault(P, q, out) is None:
                out.append(q)
        r += v["spacing"]; ring += 1
    return out


def instances(P):
    """Everything placed, one row each: what the manifest and the glTF carry."""
    out = [dict(slot="Ground", mesh="SM_Souq_Ground", x=0.0, y=0.0, z=0.0, yaw=0.0, scale=(1, 1, 1)),
           dict(slot="Street", mesh=P["street_mesh"], x=0.0, y=0.0, z=0.0, yaw=0.0, scale=(1, 1, 1))]
    for b in P["blocks"]:
        out.append(dict(slot="Structures" if b["kind"] != "minaret" else "Landmark", mesh=b["mesh"],
                        x=b["x"], y=b["y"], z=0.0, yaw=b["yaw"], scale=b["scale"], kind=b["kind"], banner=b.get("banner", 0),
                        tear=b.get("tear", "a")))
        if b["kind"] == "stall":
            stall = out[-1]
            out.append(banner_of(stall, P["meshes"][b["mesh"]]))
            if b.get("awning"):
                out.append(awning_of(stall, P["meshes"][b["mesh"]]))
    for w in P["rim"]:
        out.append(dict(slot="Rim", mesh=w["mesh"], x=w["x"], y=w["y"], z=0.0, yaw=w["yaw"], scale=w["scale"], kind="wall"))
    for p in P["props"] + P.get("door_fires", []):
        out.append(dict(slot="Props", mesh=p["mesh"], x=p["x"], y=p["y"], z=p["z"], yaw=p["yaw"], scale=p["scale"], kind=p["kind"]))
    for q in P.get("palms", []):
        out.append(dict(slot="Trees", mesh="SM_Souq_PalmTrunk%d" % q["variant"], x=q["x"], y=q["y"], z=0.0,
                        yaw=q["yaw"], scale=(1.0, 1.0, 1.0), kind="palm_trunk"))
        out.append(dict(slot="Canopy", mesh="SM_Souq_PalmCrown%d" % q["variant"], x=q["x"], y=q["y"],
                        z=PALM["trunks"][q["variant"]] * 100.0, yaw=q["yaw"], scale=(1.0, 1.0, 1.0), kind="palm_crown"))
    for q in P.get("puddles", []):
        out.append(dict(slot=q.get("slot", "Wet"), mesh=q["mesh"], x=q["x"], y=q["y"], z=q["z"], yaw=q["yaw"], scale=q["scale"], kind="puddle"))
    if P["gate"]:
        g = P["gate"]
        out.append(dict(slot="Gates", mesh=g["mesh"], x=g["x"], y=g["y"], z=0.0, yaw=g["yaw"], scale=g["scale"], kind="gate"))
    return out


# ------------------------------------------------------------------ check
def _build_levels_stage0():
    """build_levels.py's own plan for this stage, run in a subprocess (the
    module runs its whole plan at import) and read back as JSON."""
    code = ("import sys, json; sys.path.insert(0, %r); import io, contextlib\n"
            "buf = io.StringIO()\n"
            "with contextlib.redirect_stdout(buf):\n"
            "    import build_levels as BL\n"
            "    stages, world = BL.load(); st = next(s for s in stages if s['Name'] == %r)\n"
            "    actors, E, phase = BL.plan_level(st, world, stages)\n"
            "print('@@' + json.dumps(dict(E=E, phase=phase, actors=actors)))\n") % (LEVELS, STAGE_NAME)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=LEVELS)
    line = next((l for l in out.stdout.split("\n") if l.startswith("@@")), None)
    assert line, "build_levels.py did not answer:\n" + out.stderr[-800:]
    return json.loads(line[2:])


def check(P, against_levels=True):
    """Proved to bite, every one -- see bite()."""
    E, path, sites = P["E"], P["path"], P["sites"]
    # 1. the district and its map agree: build_levels' plan for the same stage
    if against_levels:
        theirs = _build_levels_stage0()
        assert abs(theirs["E"] - E) < 1e-6 and abs(theirs["phase"] - P["phase"]) < 1e-9, "extent or phase differs from build_levels.py"
        mine = {a["name"]: (a["x"], a["y"]) for a in P["actors"]}
        for a in theirs["actors"]:
            if a["kind"] in ("WaveMarker", "Gate", "Exit", "PlayerStart"):
                assert a["name"] in mine, "build_levels.py places %s and this plan does not" % a["name"]
                dx = math.hypot(mine[a["name"]][0] - a["x"], mine[a["name"]][1] - a["y"])
                assert dx < 1.0, "%s is %.0f cm from where build_levels.py puts it" % (a["name"], dx)
    # 2. nothing solid on the street, in a fight, or off the edge
    on_street = in_fight = off_edge = 0
    for b in P["blocks"]:
        half = max(b["w"], b["dep"]) * 0.5
        if math.hypot(b["x"], b["y"]) + half > E: off_edge += 1
        if dist_to_path(path, b["x"], b["y"]) < STREET_HALF_WIDTH + half: on_street += 1
        if any(math.hypot(s["x"] - b["x"], s["y"] - b["y"]) < s["r"] + half for s in sites): in_fight += 1
    assert off_edge == 0, "%d blocks stand off the edge" % off_edge
    assert on_street == 0, "%d blocks stand in the street" % on_street
    assert in_fight == 0, "%d blocks stand where a fight happens" % in_fight
    # 3. every way out is a gap in the rim
    for side, (dx, dy) in P["doors"].items():
        near = [w for w in P["rim"] if math.hypot(w["x"] - dx, w["y"] - dy) < 400.0]
        assert not near, "the %s door is walled up" % side
        r = math.hypot(dx, dy); assert abs(r - (E - EXIT_MARGIN)) < 1.0, "the %s door is not on the rim" % side
    for w in P["rim"]:      # ...and a rim wall runs along the rim, facing in
        a = math.radians(w["yaw"]); r = math.hypot(w["x"], w["y"])
        along = abs(math.cos(a) * w["x"] + math.sin(a) * w["y"]) / r          # its length . the radial
        front = (math.sin(a) * w["x"] - math.cos(a) * w["y"]) / r             # its -Y . the radial
        assert along < 0.01 and front < -0.99, "a rim wall at (%.0f, %.0f) does not run along the rim facing in" % (w["x"], w["y"])
    # 4. the way through stays inside
    for k in range(101):
        r = math.hypot(*spiral(k / 100.0, E, P["phase"]))
        assert 0.17 * E < r < 0.87 * E, "the way through leaves the district at t=%.2f" % (k / 100.0)
    # 5. the sizes drawn in the browser came through the figure, not the distance constant
    m = P["meshes"]["SM_Souq_Crate"]
    assert abs(m["w"] - BROWSER_ART["crate_px"][0] * CM_PER_DRAWN_PX) < 1e-6, "the crate is not the browser's crate"
    # 20. (the night) a broken crate is the browser's crate, broken: its footprint exactly, no taller
    cb = P["meshes"]["SM_Souq_CrateBroken"]
    assert abs(cb["w"] - m["w"]) < 1e-6 and abs(cb["d"] - m["d"]) < 1e-6, \
        "the broken crate is %.0f x %.0f cm, not the browser's crate's %.0f" % (cb["w"], cb["d"], m["w"])
    assert cb["h"] <= m["h"], "the broken crate stands taller than a whole one"
    # 6. every prop is at the kerb -- on the street, out of its middle lane, and out of every fight
    for p in P["props"]:
        m = P["meshes"][p["mesh"]]; half = max(m["w"], m["d"]) * 0.5
        for s in sites:
            assert math.hypot(s["x"] - p["x"], s["y"] - p["y"]) > SITE_RADIUS + half, "a %s stands in a fight (%s %d)" % (p["kind"], s["kind"], s.get("i", 0))
        assert p["z"] == STREET_Z_CM, "a %s stands %.0f cm under the street" % (p["kind"], STREET_Z_CM - p["z"])
        d = dist_to_path(path, p["x"], p["y"])
        assert d + half <= STREET_HALF_WIDTH + 1.0, "a %s stands %.0f cm off the street's centre line" % (p["kind"], d)
        assert d - half >= STREET_HALF_WIDTH * 0.5, "a %s stands in the middle of the street, %.0f cm from its centre line" % (p["kind"], d)
        for b in P["blocks"]:
            assert math.hypot(b["x"] - p["x"], b["y"] - p["y"]) > max(b["w"], b["dep"]) * 0.5, "a %s is inside a %s" % (p["kind"], b["kind"])
    # 7. the gate: off the street (a sealed route is beside the road), inside the district, the actor's own box
    if P["gate"]:
        g = P["gate"]; m = P["meshes"][g["mesh"]]
        assert dist_to_path(path, g["x"], g["y"]) > STREET_HALF_WIDTH, "the gate stands in the street"
        assert math.hypot(g["x"], g["y"]) < E, "the gate is off the edge"
        assert (m["w"], m["d"], m["h"]) == GATE_BOX, "the gate wall is not the AbilityGate's box"
    # 8. the minaret is the tallest thing, and there is exactly one
    tallest = max(P["meshes"].items(), key=lambda kv: kv[1]["h"])[0]
    assert tallest == "SM_Souq_Minaret", "the tallest mesh is %s, not the minaret" % tallest
    assert sum(1 for b in P["blocks"] if b["kind"] == "minaret") == 1, "there must be exactly one minaret"
    # 9. a variant is never far from the plot it stands on
    for b in P["blocks"]:
        for sc in b["scale"]:
            assert 0.80 <= sc <= 1.25, "%s at (%.0f, %.0f) is scaled %.2f from its variant" % (b["kind"], b["x"], b["y"], sc)
    # 10. the palette is weathered stone, over the ink
    check_palette()
    # 11. fires and the dressing stand where crates may: check 6 above
    #     walks P["props"], and the street's fires and kerb dressing are in it
    assert any(p["kind"] in FIRE_KINDS for p in P["props"]), "no fire stands on the street"
    # 12-17. the night: every fight and door lit, pools not floodlight, the
    #        lit lanterns the lanterns, a light budget, the units
    stats = check_night(night_of(P))
    # 18. warm fire, a mauve hard moon (a cold hard moon until 2026-11-19:
    #     "B/R at least 1.4", which the palette's moon, B/R 0.96, is not)
    assert NIGHT["temp_k"] <= 2200.0, "the fire burns at %.0f K, not a flame's 1800" % NIGHT["temp_k"]
    lan = _lin(_hex(NIGHT["lantern_hex"]))
    assert lan[0] / lan[2] >= 3.0, "the lantern's light is not the browser's warm #ffdc8c (R/B %.1f)" % (lan[0] / lan[2])
    why = moon_miss(MOON["colour"])
    assert why is None, why
    assert MOON["angle"] <= 1.0, "the moon is soft (%.1f degrees): its cast shadows smear under the cel cut" % MOON["angle"]
    # 19. the street is lined at the browser's density per metre
    kerb = [p for p in P["props"] if p["kind"] in ("crate", "crate_broken", "barrel")]
    per = len(kerb) / max(1.0, stats["between_m"]) * 100.0
    lo, hi = DRESS["per_100m"]
    assert lo <= per <= hi, "the street is bare: %.1f kerb props per 100 m between fights (the browser's 11)" % per \
        if per < lo else "the street is cluttered: %.1f kerb props per 100 m (the browser's 11)" % per
    # 21. puddles lie on the flagstones, darker and glossier than the street, and wade-through
    rows = instances(P)
    for q in (r for r in rows if r.get("kind") == "puddle"):
        reach = max(q["scale"][0], q["scale"][1]) * 50.0 * (1.0 + PUDDLE["wobble"])
        d = dist_to_path(P["path"], q["x"], q["y"])
        assert d + reach <= STREET_HALF_WIDTH - 10.0 + 1e-6, "a puddle hangs over the sand, %.0f cm out" % (d + reach)
        assert abs(q["z"] - (STREET_Z_CM + PUDDLE["z_cm"])) < 1e-6, "a puddle is not on the flagstones' face"
        assert q["slot"] == "Wet", "a puddle is solid"
    flag = palette("M_Souq_Flagstone"); flag_y = (_luma(flag[0]) + _luma(flag[1])) * 0.5
    seen = PUDDLE["film"] * _luma(tones("M_Souq_Puddle")["puddle"]) + (1.0 - PUDDLE["film"]) * flag_y    # through the water
    assert seen <= PUDDLE["darker"] * flag_y, "a puddle is as light as the street"
    assert ROUGH["puddle"] <= PUDDLE["gloss"] and ROUGH["flagstone"][0] >= 0.50, \
        "a puddle does not shine (roughness %.2f against the street's %.2f)" % (ROUGH["puddle"], ROUGH["flagstone"][0])
    # 22. an awning hangs over its own plot, clear of the street and a man's head
    for a in (r for r in rows if r.get("kind") == "awning"):
        low = a["z"] - P["meshes"][a["mesh"]]["h"] - STREET_Z_CM
        assert low >= AWNING["min_clear_cm"], "an awning hangs to %.2f m over the street" % (low / 100.0)
        assert a["variant_h"] == AWNING["variant_h"], "an awning hangs on a %.0f cm stall" % a["variant_h"]
        yr = math.radians(a["yaw"]); c_, s_ = math.cos(yr), math.sin(yr)
        for u in (-0.5, -0.25, 0.0, 0.25, 0.5):
            lx, ly = u * a["scale"][0] * 100.0, -AWNING["out"] * 100.0
            x, y = a["x"] + lx * c_ - ly * s_, a["y"] + lx * s_ + ly * c_
            assert dist_to_path(P["path"], x, y) >= STREET_HALF_WIDTH + AWNING["clear_street_cm"], \
                "an awning reaches over the street, %.0f cm from its centre line" % dist_to_path(P["path"], x, y)
            for s in P["sites"]:
                assert math.hypot(s["x"] - x, s["y"] - y) > s["r"], "an awning hangs into the %s %d fight" % (s["kind"], s["i"])
    # 23. the cloth is torn
    for i in range(3):
        for label, cut, height in (("banner %d%s" % (i, "a"), [1.0 - c for c in banner_hem(i, "a")], 1.0),
                                   ("banner %d%s" % (i, "b"), [1.0 - c for c in banner_hem(i, "b")], 1.0),
                                   ("awning %d" % i, [AWNING["drop"] + t for t in awning_hem(i)], AWNING["drop"] + AWNING["tongue"][1])):
            assert len(cut) >= 5 and max(cut) - min(cut) >= 0.15 * height, \
                "the %s hangs clean: %d tongues within %.2f of each other" % (label, len(cut), max(cut) - min(cut))
    # 34. the System's portals (build_gates): the gate wears its kind's, the
    #     arena's door its own and no street exit one, the door's portal
    #     across its way clear of every fight and of the fires beside it
    # 37. (2026-12-31) the palms stand in the empty plots, their crowns over
    #     nothing a man walks on or fights in: the rules that place them
    assert len(P["palms"]) >= PALM["least"], "only %d palms stand" % len(P["palms"])
    for q in P["palms"]:
        why = palm_fault(P, q, P["palms"])
        assert why is None, "a palm stands %s at (%.0f, %.0f)" % (why, q["x"], q["y"])
    miss = GATES.placement_misses(P["actors"], load()[0], middle=lambda a: (0.0, 0.0),
                                  fights=lambda a: [(s["x"], s["y"], s["r"]) for s in sites if s["kind"] == "wave"],
                                  solids=lambda a: [(f["x"], f["y"], f["half"]) for f in P["door_fires"]],
                                  expect_doors=sum(1 for a in P["actors"] if a["kind"] == "Exit"
                                                   and GATES.is_arena_door(a["props"]["DestinationStage"], load()[0])),
                                  where="the souq: ")
    assert not miss, miss[0]
    print("checked: %snothing solid stands in" % ("the plan agrees with build_levels.py to the centimetre, " if against_levels else ""))
    print("the street or a fight or off the edge, every door is a gap, the way through stays in,")
    print("every crate is on the street, the gate is beside the road in its actor's box, one minaret.")
    print("The night: weathered stone over the ink (floor %.3f), %d fires and %d at the doors, every fight and"
          % (WEATHER["lo"], stats["fires"], stats["door_fires"]))
    print("door lit, %.0f %% of the way between fights in %d pools (longest dark run %d m), %d lights"
          % (stats["lit"] * 100.0, stats["pools"], stats["dark_run_m"], stats["lights"]))
    print("(%d shadowed), %.1f kerb props per 100 m, puddles on the flagstones, the cloth torn." % (stats["shadowed"], per))
    print("The portals: the gate wears its kind's, the arena's door its own, clear of every fight and fire.")


def check_palette():
    """10 (and build_world 29): every colour a material can bake to lies in
    the weathered band [the ink floor, HI], the browser's order is kept, stone
    is the palette's rose-umber or, for the iron, its mauve (a chroma over
    STONE_CHROMA and a hue inside its family's window, HUES, purity at most
    0.55) and not a grey, a brown mud, a navy or a magenta, a cloth is faded
    (purity at most 0.55) and the red stays the look's accent. Until
    2026-11-19 stone was "grey" -- R/B at most 1.50 -- which the palette's
    own stone (the ground #63494D is R/B 1.69, the brick #6F484C 2.2) is not."""
    if REALISTIC:
        return          # the night palette's rules: nothing is weathered
    floor = ink_floor(); names = {v: k for k, v in BROWSER_ART.items() if isinstance(v, str)}
    # a power keeps the order of what it weathers only while it rises
    assert WEATHER["gamma"] > 0.0, "the weathering does not keep the browser's order (gamma %.2f)" % WEATHER["gamma"]
    for name in PALETTE:
        for key, c in tones(name).items():
            y = _luma(c)
            hexes = PALETTE[name]["hex"]
            what = names.get(hexes[int(key[-1])], hexes[int(key[-1])]) if key.startswith("colour") else key
            assert y >= floor - 1e-9, "%s's %s is %.4f, as dark as the ink: in the world's shadow it would be under %.1fx the ink (floor %.3f)" \
                % (name, what, y, 2.0, floor)
            assert y <= WEATHER["hi"], "%s is %.2f, paler than weathered stone (at most %.2f)" % (what, y, WEATHER["hi"])
    for name, row in PALETTE.items():
        for h, c in zip(row["hex"], palette(name)):
            what = names.get(h, h); pur = 1.0 - min(c[:3]) / max(max(c[:3]), 1e-9)
            if name == "M_Souq_Cloth0":
                red = (c[0] - max(c[1], c[2])) / c[0]
                assert red >= LOOK["ACCENT_FROM"], "the red banner is %.2f pure: red is no longer the look's accent (%.2f)" \
                    % (red, LOOK["ACCENT_FROM"])
            elif "chroma" in row:
                assert pur <= 0.55, "the %s banner shouts (purity %.2f)" % (
                    ("red", "green", "gold")[BROWSER_ART["banners"].index(h)] if h in BROWSER_ART["banners"] else h, pur)
            else:
                if h != RUST:
                    why = stone_miss(c, what, row.get("family", "warm"))
                    assert why is None, why
                assert pur <= 0.55, "%s is %.2f pure: paint, not stone" % (what, pur)


def night_of(P):
    """The souq's night, as check_night reads it."""
    return dict(name="the souq", path=P["path"], sites=P["sites"], doors=P["doors"], street=P["street"],
                fires=[p for p in P["props"] if p["kind"] in FIRE_KINDS], door_fires=P["door_fires"],
                lanterns=P["lanterns"], rim_rects=P["rim_rects"], blocks=P["blocks"], meshes=P["meshes"])


def check_night(Q, off_street=False, rig=None):
    """12-17, for the souq and (build_world 31) each derived district."""
    name = Q["name"]; path = Q["path"]
    fires, door_fires = Q["fires"], Q["door_fires"]; allf = fires + door_fires
    # 12. every fight and the gate lit, no fire in one
    for s in Q["sites"]:
        e = ground_light(allf, s["x"], s["y"])
        assert e >= 1.0, "%s: %s %d is fought by moonlight alone (%.2f of the moon)" % (name, s["kind"], s["i"] + 1, e)
        for f in allf:
            assert math.hypot(f["x"] - s["x"], f["y"] - s["y"]) > s["r"] + f["half"], \
                "%s: a %s stands in the %s %d fight" % (name, f["kind"], s["kind"], s["i"] + 1)
    # 13. pools, not floodlight: the centre line between fights, every metre
    s_ = _arc(path); flags = []
    for k in range(int(s_[-1] / 100.0)):
        x, y, _, _ = _at(path, s_, k * 100.0)
        if any(math.hypot(s["x"] - x, s["y"] - y) < s["r"] for s in Q["sites"]):
            flags.append(None); continue
        flags.append(ground_light(allf, x, y) >= 1.0)
    runs, cur, pools, prev = [], 0, 0, False
    for fl in flags:
        if fl is None:
            runs.append(cur); cur = 0; prev = False; continue     # a fight ends a run: it is lit
        if fl:
            runs.append(cur); cur = 0; pools += 0 if prev else 1
        else:
            cur += 1
        prev = fl
    runs.append(cur)
    seen = [f for f in flags if f is not None]
    share = sum(seen) / float(max(1, len(seen)))
    lo, hi = NIGHT["lit_share"]
    assert share <= hi, "%s is floodlit: %.0f %% of the way between fights out-lights the moon" % (name, share * 100.0)
    assert share >= lo, "%s is dark: %.0f %% of the way between fights out-lights the moon" % (name, share * 100.0)
    assert max(runs) <= NIGHT["dark_run_m"], "%s has an %d m dark run between fights" % (name, max(runs))
    # 14. every way out is marked, and not blocked
    for side, (dx, dy) in sorted(Q["doors"].items()):
        near = [f for f in door_fires if math.hypot(f["x"] - dx, f["y"] - dy) <= 600.0]
        assert len(near) >= 2, "%s: the %s door is dark" % (name, side)
        a = nearest_on_path(path, dx, dy)
        for f in near:
            clear = _seg_dist(f["x"], f["y"], a, (dx, dy)) - STREET_HALF_WIDTH * 0.8 - f["half"]
            assert clear >= 50.0, "%s: a fire stands in the way out at the %s door (%.0f cm off its spur)" % (name, side, clear)
            for r in Q["rim_rects"]:
                assert _rect_dist(f["x"], f["y"], r) - f["half"] >= 100.0, "%s: a fire at the %s door is against the rim wall" % (name, side)
    # 15. the lit lanterns are the lanterns: at the glass, out of the arch, only those that face the street
    if Q.get("blocks"):
        want = set()
        for bi, b in enumerate(Q["blocks"]):
            if b["kind"] != "stall":
                continue
            m = Q["meshes"][b["mesh"]]
            fx, fy, _ = _to_world(b, 0.0, -m["d"] * 0.5, 0.0)
            if dist_to_path(path, fx, fy) < NIGHT["lantern"]["lit_within_m"] * 100.0:
                want.add(bi)
        assert {l["stall"] for l in Q["lanterns"]} == want, \
            "%s: %d lanterns are lit, not the %d whose stalls face the street" % (name, len(Q["lanterns"]), len(want))
        for l in Q["lanterns"]:
            b = Q["blocks"][l["stall"]]; m = Q["meshes"][b["mesh"]]
            lx, ly, lz, lr = lantern_local(m["w"] / 100.0, m["d"] / 100.0, m["h"] / 100.0)
            gx, gy, gz = _to_world(b, lx * 100.0, ly * 100.0, lz * 100.0)
            off = math.sqrt((gx - l["x"]) ** 2 + (gy - l["y"]) ** 2 + (gz - l["z"]) ** 2)
            assert off <= lr * 100.0 + 1e-6, "%s: a lantern's light is %.0f cm from its glass" % (name, off)
            ya, pa = math.radians(l["yaw"]), math.radians(l["pitch"]); yb = math.radians(b["yaw"])
            aim = (math.sin(ya) * math.cos(pa), -math.cos(ya) * math.cos(pa), math.sin(pa))
            assert aim[0] * math.sin(yb) - aim[1] * math.cos(yb) >= 0.6 and aim[2] < -0.3, \
                "%s: a lantern lights its own shutter, not the street" % name
    # 16. the light budget
    lights = allf + Q["lanterns"]
    shadowed = sum(1 for l in lights if l["shadow"]); smoke = sum(1 for l in lights if l.get("smoke"))
    B = NIGHT["budget"]
    assert len(lights) <= B["lights"] and shadowed <= B["shadowed"] and smoke <= B["smoke"], \
        "%s has %d lights (%d shadowed, %d smoke volumes): over %d / %d / %d" % (name, len(lights), shadowed, smoke,
                                                                                B["lights"], B["shadowed"], B["smoke"])
    # 17. the units: each fire's pool, back from its Blender watts and its UE candela
    mb, mu = moon_blender(), moon_ue(rig)
    for f in allf:
        want = NIGHT[f["kind"]].get("pool_m") or pool_of(intensity(f["kind"]), f["h"])
        for what, I in (("Blender watts", f["watts"] / (4.0 * math.pi * mb)), ("UE candela", f["cd"] / mu)):
            got = pool_of(I, f["h"])
            assert abs(got / want - 1.0) <= 0.01, "%s: a %s's %s make a %.1f m pool, not %.1f m (%.1fx)" \
                % (name, f["kind"], what, got, want, want / max(got, 1e-9))
    return dict(fires=len(fires), door_fires=len(door_fires), lit=share, pools=pools, dark_run_m=max(runs),
                lights=len(lights), shadowed=shadowed, smoke=smoke, between_m=float(len(seen)))


class _override:
    """Tables changed for one sabotage and put back after: (table, key,
    value) with a table a dict (NIGHT, WEATHER, ...) or globals()."""
    def __init__(self, changes):
        self.changes = changes; self.saved = []
    def __enter__(self):
        for t, k, v in self.changes:
            self.saved.append((t, k, t[k])); t[k] = v
    def __exit__(self, *exc):
        for t, k, v in reversed(self.saved):
            t[k] = v


def bite(verbose=True):
    """Each check, broken on purpose: (label, bit, the check's own words)."""
    import copy
    cases = []
    base = plan()
    def case(label, mutate, expect, tables=()):
        with _override(list(tables)):
            P = plan() if tables else copy.deepcopy(base)
            mutate(P)
            try:
                check(P, against_levels=("levels" in label)); cases.append((label, False, "did not bite"))
            except AssertionError as e:
                cases.append((label, expect in str(e), str(e)[:110]))
    def move_wave(P): a = next(a for a in P["actors"] if a["kind"] == "WaveMarker"); a["x"] += 50.0
    def onto_street(P): b = P["blocks"][0]; nx, ny = nearest_on_path(P["path"], b["x"], b["y"]); b["x"], b["y"] = nx, ny
    def into_fight(P):
        # inside the first wave's circle (r 900) but beside the street, not on
        # it: 650 cm out along the street's normal. On the site itself the
        # street check would fire first and mask this one.
        s = P["sites"][0]; b = P["blocks"][1]
        ax, ay = spiral(max(0.0, s["t"] - 0.002), P["E"], P["phase"]); bx, by = spiral(min(1.0, s["t"] + 0.002), P["E"], P["phase"])
        dx, dy = bx - ax, by - ay; dl = math.hypot(dx, dy) or 1.0
        b["x"], b["y"] = s["x"] - dy / dl * 650.0, s["y"] + dx / dl * 650.0
        b["w"] = b["dep"] = 300.0
    def off_edge(P): b = P["blocks"][2]; b["x"] = P["E"] + 10.0; b["y"] = 0.0
    def wall_door(P): dx, dy = P["doors"]["East"]; P["rim"].append(dict(x=dx, y=dy, yaw=0.0, h=300.0, mesh="SM_Souq_Wall_H32", scale=(1, 1, 1)))
    def wall_fin(P): P["rim"][0]["yaw"] += 90.0
    def crate_off(P): p = P["props"][0]; p["x"] += 900.0
    def crate_in_fight(P): s = next(s for s in P["sites"] if s["kind"] == "wave"); p = P["props"][0]; p["x"], p["y"] = s["x"] + 200.0, s["y"]
    def crate_sunk(P): P["props"][0]["z"] = 0.0
    def crate_in_lane(P): p = P["props"][0]; p["x"], p["y"] = nearest_on_path(P["path"], p["x"], p["y"])
    def gate_on_street(P): g = P["gate"]; nx, ny = nearest_on_path(P["path"], g["x"], g["y"]); g["x"], g["y"] = nx, ny
    def gate_box(P): P["meshes"]["SM_Souq_GateWall"]["w"] = 200.0
    def two_minarets(P): P["blocks"][3]["kind"] = "minaret"
    def short_minaret(P): P["meshes"]["SM_Souq_Minaret"]["h"] = 100.0
    def bad_variant(P): P["blocks"][0]["scale"] = (1.5, 1.0, 1.0)
    def crate_by_distance(P): P["meshes"]["SM_Souq_Crate"]["w"] = BROWSER_ART["crate_px"][0] * PX
    case("agrees with build_levels", move_wave, "from where build_levels")
    case("block on the street", onto_street, "in the street")
    case("block in a fight", into_fight, "fight")
    case("block off the edge", off_edge, "off the edge")
    case("door walled up", wall_door, "walled up")
    case("rim wall as a fin", wall_fin, "run along the rim")
    case("crate off the street", crate_off, "off the street")
    case("crate in the lane", crate_in_lane, "middle of the street")
    case("gate on the street", gate_on_street, "gate stands in the street")
    case("gate not the actor's box", gate_box, "AbilityGate")
    case("two minarets", two_minarets, "exactly one")
    case("minaret not tallest", short_minaret, "tallest")
    case("variant too far from plot", bad_variant, "scaled")
    case("crate sized by distance", crate_by_distance, "browser's crate")
    case("crate in a fight", crate_in_fight, "in a fight")
    case("crate under the street", crate_sunk, "under the street")
    def palm_in_street(P):
        q = P["palms"][0]; q["x"], q["y"] = nearest_on_path(P["path"], q["x"], q["y"])
    case("a palm over the street", palm_in_street, "over the street")
    # --- the night, 2026-09-28
    W, N, G = WEATHER, NIGHT, globals()
    none = lambda P: None
    # 10. the palette
    case("pale souq (gamma 0.45)", none, "paler than weathered stone", [(W, "gamma", 0.45)])
    case("inky souq (lo 0.002)", none, "as dark as the ink", [(W, "lo", 0.002)])
    case("brown souq", none, "a brown mud", [(W, "cast", (1.10, 1.0, 0.88)), (W, "chroma", 0.5)])
    case("old cold cast (the mud goes brown)", none, "a brown mud", [(W, "cast", (0.92, 0.98, 1.08))])
    # the warm window's low edge, the cool window's two, and the chroma floor: the cool
    # sabotages put a hex on the iron (the one cool souq stone) that the real cast leaves
    # at hue 283 (navy) and 343 (pink), the warm stone untouched and inside its window
    for what, hexc, want in (("navy iron (the cool stone gone blue)", "#00608a", "a navy or a slate"),
                             ("pink iron (the cool stone gone pink)", "#8a3060", "a pink or a magenta")):
        case(what, none, want, [(BROWSER_ART, "barrel", hexc), (PALETTE, "M_Souq_Iron", dict(hex=(hexc, RUST), family="cool"))])
    case("pink souq (a magenta cast)", none, "a magenta or a navy", [(W, "cast", (1.05, 0.86, 1.35))])
    case("grey souq (no chroma, no cast)", none, "is grey", [(W, "chroma", 0.0), (W, "cast", (1.0, 1.0, 1.0))])
    # a red cast that keeps every warm stone inside the warm window (measured: hue 350-1) at a
    # purity of 0.66-0.73, so the purity rule is reached, not shadowed by the hue rule (the old
    # magenta cast, 2.0 0.5 2.0, is hue 341 now, and fails the hue rule first). It is the first row
    # checked, M_Souq_Mud (hue 358, purity 0.73), that reaches the purity rule; the cool iron is
    # sent to hue 332.6 (purity 0.60), outside its own window (293-330), but is checked later
    case("painted stone (a loud red cast)", none, "paint, not stone", [(W, "cast", (1.2, 0.45, 0.9))])
    case("loud cloth", none, "banner shouts", [(W, "cloth_chroma", 1.0)])
    case("red lost", none, "no longer the look's accent", [(W, "blood_chroma", 0.4)])
    case("order inverted (gamma < 0)", none, "order", [(W, "gamma", -0.1)])
    def unclamped(c, k):
        return tuple(v * k for v in c[:3]) + (1.0,)
    case("grime not held at the floor", none, "as dark as the ink", [(G, "_toward", unclamped)])
    # 11. fires stand where crates may
    def fires_of(P): return [p for p in P["props"] if p["kind"] in FIRE_KINDS]
    def no_fires(P): P["props"] = [p for p in P["props"] if p["kind"] not in FIRE_KINDS]
    def brazier_in_lane(P):
        f = next(f for f in fires_of(P) if f["kind"] == "brazier"); f["x"], f["y"] = nearest_on_path(P["path"], f["x"], f["y"])
    def brazier_in_fight(P):
        s = next(s for s in P["sites"] if s["kind"] == "wave" and s["i"] == 0); f = next(f for f in fires_of(P) if f["kind"] == "brazier")
        f["x"], f["y"] = s["x"] + 200.0, s["y"]
    case("no fire on the street", no_fires, "no fire stands")
    case("brazier in the lane", brazier_in_lane, "middle of the street")
    case("brazier in a fight", brazier_in_fight, "in a fight")
    # 12. every fight lit
    def dark_fight(P): P["props"] = [p for p in P["props"] if p.get("site") != ("wave", 1)]
    case("dark fight (wave 2's pyres)", dark_fight, "wave 2 is fought by moonlight alone")
    # 13. pools, not floodlight
    case("floodlit (a fire every 6 m)", none, "floodlit", [(N, "street_step_m", 6.0), (N, "min_gap_m", 0.0)])
    case("dark street (every 90 m)", none, "dark run", [(N, "street_step_m", 90.0)])
    case("dim braziers (1.5 m pools)", none, "is dark", [(N["brazier"], "pool_m", 1.5), (N, "street_step_m", 16.0), (N, "min_gap_m", 0.0)])
    def dark_run(P):
        fs = sorted((f for f in fires_of(P) if f["kind"] == "brazier"), key=lambda f: f["s"])
        k = max(range(len(fs) - 1), key=lambda i: fs[i + 1]["s"] - fs[i]["s"])
        drop = {id(fs[k]), id(fs[k + 1])}
        P["props"] = [p for p in P["props"] if id(p) not in drop]
    case("one long dark stretch", dark_run, "dark run")
    # 14. the ways out
    def unlit_door(P): P["door_fires"].remove(next(f for f in P["door_fires"] if f["door"] == "East"))
    def fire_in_doorway(P):
        # onto the spur's centre line, 3 m in from the door
        f = next(f for f in P["door_fires"] if f["door"] == "East"); dx, dy = P["doors"]["East"]
        ax, ay = nearest_on_path(P["path"], dx, dy); L = math.hypot(dx - ax, dy - ay)
        f["x"], f["y"] = dx + (ax - dx) / L * 300.0, dy + (ay - dy) / L * 300.0
    def fire_on_rim(P):
        # 5.9 m from a door toward its nearest rim wall's nearest point:
        # still the door's fire, now at the wall (the door whose wall is
        # nearest: 7.0 m, where the gap is 11 m either side of a door)
        side = min(P["doors"], key=lambda k: min(_rect_dist(P["doors"][k][0], P["doors"][k][1], r) for r in P["rim_rects"]))
        f = next(f for f in P["door_fires"] if f["door"] == side); dx, dy = P["doors"][side]
        def nearest_pt(r):
            a = math.radians(r[2]); ux, uy = math.cos(a), math.sin(a)
            t = max(-r[3] * 0.5, min(r[3] * 0.5, (dx - r[0]) * ux + (dy - r[1]) * uy))
            return r[0] + ux * t, r[1] + uy * t
        px, py = min((nearest_pt(r) for r in P["rim_rects"]), key=lambda q: math.hypot(q[0] - dx, q[1] - dy))
        L = math.hypot(px - dx, py - dy); f["x"], f["y"] = dx + (px - dx) / L * 590.0, dy + (py - dy) / L * 590.0
    case("unlit door", unlit_door, "the East door is dark")
    case("fire in the doorway", fire_in_doorway, "stands in the way out")
    case("door fire against the rim", fire_on_rim, "against the rim wall")
    # 15. the lanterns
    def lantern_astray(P): P["lanterns"][0]["x"] += 100.0
    def lantern_into_wall(P): P["lanterns"][0]["yaw"] += 180.0
    def lantern_unlit(P): P["lanterns"].pop(0)
    case("lantern astray (+1 m)", lantern_astray, "from its glass")
    case("lantern into its wall", lantern_into_wall, "lights its own shutter")
    case("a street lantern unlit", lantern_unlit, "lanterns are lit, not the")
    # 16. the budget
    case("every lantern lit", none, "lights (", [(N["lantern"], "lit_within_m", 1e6)])
    # 17. the units
    def watts_as_candela(P):
        for f in fires_of(P): f["watts"] = f["I"] * moon_blender()
    def candela_as_lux(P):
        for f in fires_of(P): f["cd"] = f["I"]
    case("watts as candela (no 4 pi)", watts_as_candela, "Blender watts make a")
    case("candela without the moon", candela_as_lux, "UE candela make a")
    # 18. warm fire, a mauve hard moon
    case("amber moon", none, "the moon is hue", [(MOON, "colour", (1.0, 0.85, 0.63))])
    case("navy moon (the old night's)", none, "the moon is hue", [(MOON, "colour", (0.60, 0.70, 0.96))])
    case("white moon", none, "a white light", [(MOON, "colour", (1.0, 1.0, 1.0))])
    case("neon moon", none, "a neon", [(MOON, "colour", (1.0, 0.2, 0.9))])
    case("soft moon (12 degrees)", none, "the moon is soft", [(MOON, "angle", 12.0)])
    case("white-hot fire (6500 K)", none, "burns at", [(N, "temp_k", 6500.0)])
    case("cold lantern", none, "lantern's light", [(N, "lantern_hex", "#8cb4ff")])
    # 19. the street lined
    case("bare street (no dressing)", none, "the street is bare", [(DRESS, "every_m", 1e6)])
    case("cluttered street (every 3 m)", none, "cluttered", [(DRESS, "every_m", 3.0), (DRESS, "gap_cm", 0.0)])
    # 20. the broken crate
    def broken_by_distance(P): P["meshes"]["SM_Souq_CrateBroken"]["w"] = BROWSER_ART["crate_px"][0] * PX
    def broken_tall(P): P["meshes"]["SM_Souq_CrateBroken"]["h"] = P["meshes"]["SM_Souq_Crate"]["h"] + 5.0
    case("broken crate by distance", broken_by_distance, "the broken crate is")
    case("broken crate taller", broken_tall, "taller than a whole one")
    # 21. puddles
    def puddle_on_sand(P):
        q = P["puddles"][0]; x, y = nearest_on_path(P["path"], q["x"], q["y"]); dx, dy = q["x"] - x, q["y"] - y
        d = math.hypot(dx, dy) or 1.0; q["x"], q["y"] = x + dx / d * 400.0, y + dy / d * 400.0
    def puddle_sunk(P): P["puddles"][0]["z"] = STREET_Z_CM - 1.0
    def puddle_solid(P): P["puddles"][0]["slot"] = "Props"
    case("puddle on the sand (4 m out)", puddle_on_sand, "hangs over the sand")
    case("puddle under the flagstones", puddle_sunk, "not on the flagstones")
    case("solid puddle", puddle_solid, "a puddle is solid")
    case("matte puddle", none, "does not shine", [(ROUGH, "puddle", 0.8)])
    case("light puddle", none, "as light as the street", [(G, "PUDDLE_TONE", 1.0)])
    case("puddle too thin to see", none, "as light as the street", [(PUDDLE, "film", 0.3)])
    # 22. awnings
    def awning_low(P):
        b = min((b for b in P["blocks"] if b["kind"] == "stall" and P["meshes"][b["mesh"]]["h"] != AWNING["variant_h"]), key=lambda b: b["scale"][2])
        b["awning"] = True
    def awning_short_variant(P):
        b = max((b for b in P["blocks"] if b["kind"] == "stall" and P["meshes"][b["mesh"]]["h"] != AWNING["variant_h"]), key=lambda b: b["scale"][2])
        b["awning"] = True
    case("awning over the street (out 4 m)", none, "reaches over the street", [(AWNING, "out", 4.0)])
    case("awning at head height", awning_low, "hangs to 1.")
    case("awning on a short variant", awning_short_variant, "hangs on a 300 cm stall")
    case("awning into a fight (out 10 m)", none, "fight", [(AWNING, "out", 10.0), (AWNING, "clear_street_cm", -1e6)])
    # 23. torn cloth
    case("clean hem", none, "hangs clean", [(TATTER, "cut", (0.0, 0.0))])
    case("clean awning", none, "hangs clean", [(AWNING, "tongue", (0.0, 0.0))])
    # 34. the portals
    def gate_bare(P): next(a for a in P["actors"] if a["kind"] == "Gate")["props"].pop("Portal")
    def door_bare(P): next(a for a in P["actors"] if a["props"].get("ArenaDoor"))["props"]["ArenaDoor"] = False
    case("gate without its portal", gate_bare, "has no portal")
    case("arena door without its portal", door_bare, "the arena's door")
    if verbose:
        print("\n%-28s %s" % ("check", "when the plan is broken"))
        for label, ok, msg in cases:
            print("  %-34s %s  %s" % (label, "BITES " if ok else "SILENT", msg))
        n = sum(1 for _, ok, _ in cases if ok); print("  %d of %d bite" % (n, len(cases)))
    return all(ok for _, ok, _ in cases)


def bite_meshes(verbose=True):
    """check_meshes() (24-26) and check_bake() (10, on the baked texels),
    each broken on purpose, in bpy: every kind built, and for the bake
    cases every material baked at 32 px, into a scratch folder."""
    import tempfile, shutil
    P = plan(); out = tempfile.mkdtemp(prefix="souq_bite_")
    cases = []
    def run(label, flags, expect, bake=False, tables=()):
        with _override(list(tables)):
            S = Souq(P, out=out, fast=True); S.SABOTAGE = set(flags)
            try:
                S.build_kinds(); S.check_meshes()
                if bake:
                    S.bake_tiles(size=32); S.check_bake()
                cases.append((label, expect is None, "passes"))
            except AssertionError as e:
                cases.append((label, expect is not None and expect in str(e), str(e)[:110]))
    def unclamped(c, k):
        return tuple(v * k for v in c[:3]) + (1.0,)
    run("(unbroken, baked)", (), None, bake=True)
    run("no plinth", {"no_plinth"}, "stands in no damp plinth")
    run("plinth round a third", {"short_plinth"}, "fronts")
    run("plinth up the wall", {"tall_plinth"}, "damp band reaches")
    run("banner wound in", {"banner_wound_in"}, "wound away from the street")
    run("awning wound up", {"awning_wound_up"}, "wound away from the street")
    run("banner 20 x 20", {"banner_budget"}, "over its 32 budget")
    run("hard-edged puddle", (), "a puddle's edge is hard", tables=[(PUDDLE, "rings", ((0.62, 1.0), (1.0, 1.0)))])
    run("grime under the floor (baked)", (), "under the ink floor", bake=True, tables=[(globals(), "_toward", unclamped)])
    shutil.rmtree(out, ignore_errors=True)
    if verbose:
        print("\n%-34s %s" % ("check_meshes / check_bake", "when the meshes are broken"))
        for label, ok, msg in cases:
            print("  %-32s %s  %s" % (label, "BITES " if ok and label[0] != "(" else ("PASSES" if ok else "SILENT"), msg))
        print("  unbroken %s; %d of %d bite" % ("passes" if cases[0][1] else "FAILS", sum(1 for c in cases[1:] if c[1]), len(cases) - 1))
    return all(ok for _, ok, _ in cases)


def describe(P):
    st = P["stage"]
    kinds = {}
    for b in P["blocks"]: kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
    print("\n%s (%s): %d cm long, a district %.0f m across, phase %.3f rad" % (
        st["DisplayName"], st["Name"], st["Length"], P["E"] * 2 / 100.0, P["phase"]))
    print("  the way through: %d samples of the spiral, %d spurs" % (PATH_SAMPLES, len(P["street"]) - PATH_SAMPLES + 1))
    for s in P["sites"]:
        print("  %-5s t=%.3f at (%6.0f, %6.0f)  %s" % (s["kind"], s.get("t", 0), s["x"], s["y"],
              " ".join(s.get("fighters", [])) if s["kind"] == "wave" else s["gate"]["Type"]))
    for side, (x, y) in P["doors"].items():
        print("  door %-5s at (%6.0f, %6.0f), bearing %.0f" % (side, x, y, P["bearing"][side]))
    print("  plots: " + ", ".join("%s %d" % kv for kv in sorted(kinds.items())) + "; rim %d segments" % len(P["rim"]))
    fires = [p for p in P["props"] if p["kind"] in FIRE_KINDS]
    kerb = [p for p in P["props"] if p["kind"] not in FIRE_KINDS]
    print("  the night: %d pyres and %d braziers on the street, %d at the doors, %d lanterns lit of %d; %d lights, %d shadowed"
          % (sum(f["kind"] == "pyre" for f in fires), sum(f["kind"] == "brazier" for f in fires), len(P["door_fires"]),
             len(P["lanterns"]), sum(1 for b in P["blocks"] if b["kind"] == "stall"),
             len(fires) + len(P["door_fires"]) + len(P["lanterns"]), len(fires) + len(P["door_fires"])))
    b0, p0 = intensity("brazier"), intensity("pyre"); l0 = P["lanterns"][0] if P["lanterns"] else None
    print("    brazier %.0f cd / %.0f W (pool %.1f m), pyre %.0f cd / %.0f W (pool %.1f m)%s"
          % (candela(b0), watts(b0), pool_of(b0, NIGHT["brazier"]["h"]), candela(p0), watts(p0), pool_of(p0, NIGHT["pyre"]["h"]),
             ", a lantern %.1f cd / %.0f W at %.2f m" % (l0["cd"], l0["watts"], l0["h"]) if l0 else ""))
    print("  the kerb: %d props (%d the browser's; %d crates, %d broken, %d barrels); %d puddles; %d awnings"
          % (len(kerb), sum(1 for p in kerb if not p.get("dressing")), sum(p["kind"] == "crate" for p in kerb),
             sum(p["kind"] == "crate_broken" for p in kerb), sum(p["kind"] == "barrel" for p in kerb), len(P["puddles"]),
             sum(1 for b in P["blocks"] if b.get("awning"))))
    print("  %d date palms in the empty plots" % len(P["palms"]))
    if P["minaret"]:
        print("  minaret at (%.0f, %.0f), %.1f m" % (P["minaret"]["x"], P["minaret"]["y"], P["minaret"]["h"] / 100.0))
    if P["gate"]:
        print("  gate %s at (%.0f, %.0f), facing the street" % (P["gate"]["type"], P["gate"]["x"], P["gate"]["y"]))
    print("  mesh kinds (%d):" % len(P["meshes"]))
    use = {}
    for i in instances(P): use[i["mesh"]] = use.get(i["mesh"], 0) + 1
    for name, m in sorted(P["meshes"].items()):
        print("    %-26s %-9s %6.2f x %6.2f x %5.2f m  x%d" % (name, m["kind"], m["w"] / 100, m["d"] / 100, m["h"] / 100, use.get(name, 0)))


def draw(P, path):
    """A top-down picture of the plan, like Docs/world-map.png."""
    from PIL import Image, ImageDraw
    E = P["E"]; W = 1600; sc = W / (2.0 * E + 800.0)
    im = Image.new("RGB", (W, W), (16, 15, 14)); g = ImageDraw.Draw(im)
    def to(x, y): return (W / 2 + x * sc, W / 2 - y * sc)
    g.ellipse([to(-E, E), to(E, -E)], fill=(52, 42, 30), outline=(90, 74, 52))
    for s in P["street"]:
        g.line([to(*s["a"]), to(*s["b"])], fill=(150, 120, 80), width=max(1, int(s["width"] * sc)))
    for w in P["rim"]:
        g.ellipse([to(w["x"] - 60, w["y"] + 60), to(w["x"] + 60, w["y"] - 60)], fill=(120, 104, 84))
    for b in P["blocks"]:
        col = {"stall": (176, 132, 88), "warehouse": (196, 154, 84), "minaret": (255, 230, 150)}[b["kind"]]
        a = math.radians(b["yaw"]); hw, hd = b["w"] * 0.5, b["dep"] * 0.5
        pts = [to(b["x"] + cx * math.cos(a) - cy * math.sin(a), b["y"] + cx * math.sin(a) + cy * math.cos(a))
               for cx, cy in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        g.polygon(pts, fill=col)
        if b["kind"] == "minaret":
            g.ellipse([to(b["x"] - 500, b["y"] + 500), to(b["x"] + 500, b["y"] - 500)], outline=(255, 230, 150))
    for q in P.get("puddles", []):
        # a puddle is the wet rose-umber of the palette's ground #63494D (99, 73, 77); it was a slate (90, 110, 130) until 2026-11-19
        x, y = to(q["x"], q["y"]); r = max(1.5, q["scale"][0] * 50.0 * sc); g.ellipse([x - r, y - r, x + r, y + r], fill=(99, 73, 77))
    for q in P.get("palms", []):
        x, y = to(q["x"], q["y"]); r = PALM["crown_r"] * 100.0 * sc
        g.ellipse([x - r, y - r, x + r, y + r], outline=(104, 128, 64))
    for p in P["props"] + P.get("door_fires", []):
        x, y = to(p["x"], p["y"])
        if p["kind"] in FIRE_KINDS:
            r = p["pool"] * 100.0 * sc; g.ellipse([x - r, y - r, x + r, y + r], outline=(150, 70, 20))
            g.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 140, 40))
        else:
            # a barrel is iron, so its dot is the palette's mauve (CIELAB hue 309, the iron's) lifted to read on the plan; it was a slate (150, 170, 190) until 2026-11-19
            g.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(220, 190, 120) if p["kind"].startswith("crate") else (170, 150, 193))
    for l in P.get("lanterns", []):
        x, y = to(l["x"], l["y"]); g.point((x, y), fill=(255, 220, 140))
    for s in P["sites"]:
        x, y = to(s["x"], s["y"]); r = s["r"] * sc
        # the gate's site and the gate are the System's cerise #FF2E92 (cyan (90, 200, 255) until 2026-11-19)
        g.ellipse([x - r, y - r, x + r, y + r], outline=(250, 170, 90) if s["kind"] == "wave" else (255, 46, 146))
    if P["gate"]:
        x, y = to(P["gate"]["x"], P["gate"]["y"]); g.rectangle([x - 4, y - 4, x + 4, y + 4], fill=(255, 46, 146))
    for side, (dx, dy) in P["doors"].items():
        x, y = to(dx, dy); g.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(120, 255, 120)); g.text((x + 8, y - 6), side, fill=(200, 255, 200))
    g.text((16, 16), "SOUQ AL-DAWAR, built: the street on the spiral, stalls and warehouses either side, the rim gapped", fill=(220, 220, 220))
    g.text((16, 32), "at every way out, crates down the street, the cracked wall beside the road, one minaret.", fill=(220, 220, 220))
    g.text((16, 48), "The night: fires (orange, ringed by the pool where each out-lights the moon), lit lanterns, puddles (wet rose-umber).",
           fill=(220, 220, 220))
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path); print("drew", path)


# ================================================================== Blender
def _hex(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)

def _lin(rgba):
    return tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in rgba[:3]) + (1.0,)


# The dark, 2026-09-26 ("use darker theme style like Demon's Souls", the
# Unreal build): the souq weathered. The browser's colours do not move --
# they are its painting of the souq and its source of truth -- the Unreal
# souq takes each of them through one transform, the way hero/finish.fabric
# takes the kit. 2026-09-26 it was linear (chroma 0.40, level 0.50, a
# cold cast), which left mud-brick brown (R/B 1.83) and could not hold the
# pale sources down without pushing the dark grounds under the ink. Since
# 2026-09-28 it is WEATHER's curve (above): chroma 0.28, a cast, and the
# luminance a power of the browser's from the ink floor up (the cast was a
# colder one until 2026-11-19, an aubergine-warm one since). The lantern is
# not weathered: what burns keeps its colour.
def _worn(h, chroma=None, cast=True, natural=None):
    """A browser colour, weathered: linear RGBA (see WEATHER). `cast` says
    whether the stone's aubergine cast goes on it. It is an argument, not a
    guess from the chroma (it was `chroma == WEATHER["chroma"]` until the
    second reading, 2026-11-19, which took the cast off a car's paint by an
    accident of its 0.42): True for stone, dust, rust and the slots weathered
    at the stone's chroma; False for a DYE -- a cloth, a leaf, a car's paint,
    a lamp's red -- which keeps the hue it was painted, because the look's
    CLOTH_DIR grade pulls dyes to the palette at run time and the cast would
    take the island's grass out of green (island_surfaces: a* under -1)."""
    if REALISTIC if natural is None else natural:
        return _lin(_hex(h))
    c = _lin(_hex(h))[:3]
    y = _luma(c)
    k = WEATHER["chroma"] if chroma is None else chroma
    t_ = WEATHER["cast"] if cast else (1.0, 1.0, 1.0)
    g = [max(0.0, (y + (v - y) * k) * t) for v, t in zip(c, t_)]
    want = WEATHER["lo"] * (max(y, 1e-6) / WEATHER["y_lo"]) ** WEATHER["gamma"]
    s = want / max(_luma(g), 1e-9)
    return tuple(v * s for v in g) + (1.0,)


def ink_hold(floor=None):
    """Where a grime tone is held: the floor, one 8-bit sRGB step up. The
    bake writes 8-bit sRGB and its darkest half-percent of texels dither one
    code under the flat colour, so a tone held AT the floor (0.060, code
    69.3) baked to 0.057 and passed check_bake only by its tolerance
    (0.0004 to spare on the puddle at --fast). Held at the first code whose
    lower neighbour is still at or over the floor (code 71, 0.0630 linear),
    the darkest texel lands on the floor with no tolerance spent."""
    floor = ink_floor() if floor is None else floor
    def lin(s): return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    c = 1
    while lin((c - 1) / 255.0) < floor:
        c += 1
    return lin(c / 255.0)


def _toward(c, k):
    """A darker tone of the weathered colour c: k of its luminance, same
    hue, never under the floor (held one 8-bit step over it, ink_hold).
    Soot, damp, mortar and a puddle are this."""
    y = _luma(c)
    s = max(ink_hold(), k * y) / max(y, 1e-9)
    return tuple(v * s for v in c[:3]) + (1.0,)


def palette(name):
    """A material's weathered colours, in PALETTE's order: linear RGBA."""
    row = PALETTE[name]
    k = WEATHER[row["chroma"]] if "chroma" in row else None
    cols = [_worn(h, k, cast="chroma" not in row) for h in row["hex"]]       # a row with its own chroma is a dye
    if REALISTIC and name in BLEACH:
        cols = [_bleach(c, *BLEACH[name]) for c in cols]
    return cols


def _bleach(c, chroma, lift):
    """A browser colour as the sun has left it: CIELAB chroma x `chroma`,
    lightness + `lift`. The hue is the browser's."""
    L, a, b = _lab(c[:3])
    L, a, b = min(95.0, L + lift), a * chroma, b * chroma
    fy = (L + 16.0) / 116.0
    fx, fz = fy + a / 500.0, fy - b / 200.0
    inv = lambda f: f ** 3 if f ** 3 > 216.0 / 24389.0 else (116.0 * f - 16.0) * 27.0 / 24389.0
    X, Y, Z = 0.95047 * inv(fx), inv(fy), 1.08883 * inv(fz)
    rgb = (3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z,
           -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z,
           0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z)
    return tuple(min(1.0, max(0.0, v)) for v in rgb) + (1.0,)


def tones(name):
    """Every colour a material's bake can reach, darkest grime included --
    what check() holds to the floor and material() paints with."""
    cols = palette(name)
    out = {"colour%d" % i: c for i, c in enumerate(cols)}
    if PALETTE[name].get("soot"):
        out["soot"] = _toward(cols[0], SOOT["dark"])
    if name == "M_Souq_Flagstone":
        out["mortar"] = _toward(cols[2], MORTAR)
        out["soot"] = _toward(cols[1], 1.0 - WEAR["flagstone"])
    if name == "M_Souq_MudBrick":
        out["mortar"] = cols[2]
    if name == "M_Souq_Damp":
        out["damp"] = _toward(cols[0], DAMP["tone"])
        out["salt"] = _toward(cols[1], DAMP["salt_tone"])
        del out["colour0"], out["colour1"]
    if name == "M_Souq_Puddle":
        flag = palette("M_Souq_Flagstone")
        out = {"puddle": _toward(tuple((a + b) * 0.5 for a, b in zip(flag[0][:3], flag[1][:3])), PUDDLE_TONE)}
    return out


class Souq:
    """The Blender half: materials, meshes, placement, export, renders."""

    def __init__(self, P, out=None, fast=False):
        import bpy
        self.bpy = bpy; self.P = P; self.fast = fast
        self.models = os.path.join(out, "Models", "Souq") if out else os.path.join(PROJECT, "Content", "Models", "Souq")
        self.textures = os.path.join(out, "Textures", "Souq") if out else os.path.join(PROJECT, "Content", "Textures", "Souq")
        self.renders = os.path.join(out, "renders") if out else os.path.join(DOCS, "renders")
        self.docs = out or DOCS
        for d in (self.models, self.textures, self.renders): os.makedirs(d, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
        self.mats = {}; self.kinds = {}; self.placed = []; self.baked_floor = {}

    # ------------------------------------------------------------ materials
    def _periodic(self, nt, uv_out):
        """UV (0..1) -> a point on a 4-torus, so a noise texture sampled there
        repeats exactly across the tile. Returns (vector, w) sockets."""
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv_out, sep.inputs[0])
        outs = []
        for i in (0, 1):
            m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = 2.0 * math.pi
            nt.links.new(sep.outputs[i], m.inputs[0])
            c = nt.nodes.new("ShaderNodeMath"); c.operation = "COSINE"; nt.links.new(m.outputs[0], c.inputs[0])
            s = nt.nodes.new("ShaderNodeMath"); s.operation = "SINE"; nt.links.new(m.outputs[0], s.inputs[0])
            outs.append((c.outputs[0], s.outputs[0]))
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(outs[0][0], comb.inputs[0]); nt.links.new(outs[0][1], comb.inputs[1]); nt.links.new(outs[1][0], comb.inputs[2])
        return comb.outputs[0], outs[1][1]

    def _noise(self, nt, uv_out, scale, detail=3.0):
        vec, w = self._periodic(nt, uv_out)
        n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        nt.links.new(vec, n.inputs["Vector"]); nt.links.new(w, n.inputs["W"])
        return n.outputs["Fac"]

    def _streaks(self, nt, uv_out, across, down):
        """Periodic noise that changes fast across a wall and slowly down
        it: the torus vector's across pair scaled by `across`, its down pair
        by `down` -- a bigger circle in noise space is more noise round it,
        and it still closes, so the tile still repeats. Soot runs."""
        vec, w = self._periodic(nt, uv_out)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs[0])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        for i, k in ((0, across), (1, across), (2, down)):
            m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = k
            nt.links.new(sep.outputs[i], m.inputs[0]); nt.links.new(m.outputs[0], comb.inputs[i])
        mw = nt.nodes.new("ShaderNodeMath"); mw.operation = "MULTIPLY"; mw.inputs[1].default_value = down
        nt.links.new(w, mw.inputs[0])
        n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 4.0
        nt.links.new(comb.outputs[0], n.inputs["Vector"]); nt.links.new(mw.outputs[0], n.inputs["W"])
        return n.outputs["Fac"]

    def material(self, name, kind):
        """A procedural material in tile space: UV * TILE is metres. Every
        colour comes from PALETTE through tones(), the same rows check()
        holds to the weathered band; grime mixes toward a tone held at the floor,
        so nothing here bakes darker than the ink allows."""
        bpy = self.bpy
        if name in self.mats: return self.mats[name]
        mat = bpy.data.materials.new(name); mat.use_nodes = True
        nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
        metres = nt.nodes.new("ShaderNodeVectorMath"); metres.operation = "SCALE"; metres.inputs["Scale"].default_value = TILE
        nt.links.new(uv.outputs["UV"], metres.inputs[0])
        T = tones(name) if name in PALETTE else {}
        def mix(a, b, fac):
            m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"
            for sock, v in (("A", a), ("B", b)):
                if isinstance(v, tuple): m.inputs[sock].default_value = v
                else: nt.links.new(v, m.inputs[sock])
            if isinstance(fac, float): m.inputs["Factor"].default_value = fac
            else: nt.links.new(fac, m.inputs["Factor"])
            return m.outputs["Result"]
        def ramp(fac, lo, hi):
            r = nt.nodes.new("ShaderNodeMapRange"); r.clamp = True
            r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi
            nt.links.new(fac, r.inputs["Value"]); return r.outputs["Result"]
        def scaled(fac, k):
            m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = k
            nt.links.new(fac, m.inputs[0]); return m.outputs[0]
        def soot(col):
            """SOOT's streaks down a wall, toward the wall's own soot tone."""
            if "soot" not in T: return col
            st = self._streaks(nt, uv.outputs["UV"], SOOT["across"], SOOT["down"])
            return mix(col, T["soot"], ramp(st, SOOT["lo"], SOOT["hi"]))
        def bump(height, strength, dist=0.004):
            b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist
            nt.links.new(height, b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        def node(op, a, b=None):
            m = nt.nodes.new("ShaderNodeMath"); m.operation = op
            for i, v in enumerate((a, b)):
                if v is None: continue
                if isinstance(v, (int, float)): m.inputs[i].default_value = v
                else: nt.links.new(v, m.inputs[i])
            return m.outputs[0]
        def smooth(v, lo, hi):
            r = nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.clamp = True
            r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi
            nt.links.new(v, r.inputs["Value"]); return r.outputs["Result"]
        def voronoi(scale, feature="F1"):
            vec, w = self._periodic(nt, uv.outputs["UV"])
            v = nt.nodes.new("ShaderNodeTexVoronoi"); v.voronoi_dimensions = "4D"; v.feature = feature
            v.inputs["Scale"].default_value = scale
            nt.links.new(vec, v.inputs["Vector"]); nt.links.new(w, v.inputs["W"])
            return v
        def mxy():
            """(x, y) in metres on the tile."""
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(metres.outputs[0], sep.inputs[0])
            return sep.outputs[0], sep.outputs[1]
        def bond(W, H, x, y, joint):
            """A running bond of W x H stones that repeats with the tile:
            (the joint's mask, a random number per stone, how far in from the
            nearest joint in metres). Counted here rather than by the brick
            texture, whose tones do not close across the tile's edge."""
            row = node("FLOOR", node("DIVIDE", y, H))
            odd = node("FLOORED_MODULO", row, 2.0)
            xx = node("ADD", x, node("MULTIPLY", odd, W * 0.5))
            col = node("FLOOR", node("DIVIDE", xx, W))
            fx = node("MULTIPLY", node("FRACT", node("DIVIDE", xx, W)), W)
            fy = node("MULTIPLY", node("FRACT", node("DIVIDE", y, H)), H)
            edge = node("MINIMUM", node("MINIMUM", fx, node("SUBTRACT", W, fx)), node("MINIMUM", fy, node("SUBTRACT", H, fy)))
            jm = node("SUBTRACT", 1.0, smooth(edge, joint * 0.5, joint * 1.5))
            key = node("ADD", node("MULTIPLY", node("FLOORED_MODULO", col, round(TILE / W)), 12.9898),
                       node("MULTIPLY", node("FLOORED_MODULO", row, round(TILE / H)), 78.233))
            rnd = node("FRACT", node("MULTIPLY", node("SINE", key), 437.5453))
            return jm, rnd, edge
        def crack(scale, width, gate):
            """Thin wandering lines, only where a noise is over `gate`."""
            v = voronoi(scale, "DISTANCE_TO_EDGE")
            line = node("SUBTRACT", 1.0, smooth(v.outputs["Distance"], width * 0.4, width))
            where = smooth(self._noise(nt, uv.outputs["UV"], 1.7, 3.0), gate, gate + 0.06)
            return node("MULTIPLY", line, where)

        if kind == "brick":
            br = nt.nodes.new("ShaderNodeTexBrick")
            nt.links.new(metres.outputs[0], br.inputs["Vector"])
            br.inputs["Scale"].default_value = 1.0
            br.inputs["Brick Width"].default_value = BRICK[0]; br.inputs["Row Height"].default_value = BRICK[1]
            br.inputs["Mortar Size"].default_value = 0.012; br.offset = 0.5; br.offset_frequency = 2
            br.inputs["Color1"].default_value = T["colour0"]; br.inputs["Color2"].default_value = T["colour1"]
            br.inputs["Mortar"].default_value = T["mortar"]; br.inputs["Bias"].default_value = 0.0
            grime = self._noise(nt, uv.outputs["UV"], 6.0)
            inv = node("SUBTRACT", 1.0, ramp(grime, 0.3, 0.7))
            nt.links.new(soot(mix(br.outputs["Color"], T["soot"], scaled(inv, WEAR["brick"]))), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["brick"]
            fine = self._noise(nt, uv.outputs["UV"], 40.0, 2.0)
            bump(node("SUBTRACT", 1.0, node("ADD", br.outputs["Fac"], scaled(fine, 0.15))), 0.9, 0.006)
        elif kind == "flagstone":
            # 2026-12-31: dressed limestone flags, hand-cut -- 2/3 by 1/2 m in a
            # running bond, their joints wandering, each stone its own tone,
            # worn at the edges, a crack here and there; the square dark-mortared
            # slabs before it read as bathroom tile
            x, y = mxy()
            x = node("ADD", x, node("MULTIPLY", node("SUBTRACT", self._noise(nt, uv.outputs["UV"], 3.0, 4.0), 0.5), 0.07))
            y = node("ADD", y, node("MULTIPLY", node("SUBTRACT", self._noise(nt, uv.outputs["UV"], 3.3, 4.0), 0.5), 0.07))
            joint, rnd, edge = bond(TILE / 3.0, TILE / 4.0, x, y, 0.010)
            col = mix(T["colour0"], T["colour1"], rnd)
            worn = node("SUBTRACT", 1.0, smooth(edge, 0.012, 0.09))
            col = mix(col, T["colour2"], scaled(worn, 0.16))
            grime = self._noise(nt, uv.outputs["UV"], 5.0, 6.0)
            col = mix(col, T["soot"], scaled(node("SUBTRACT", 1.0, ramp(grime, 0.3, 0.62)), WEAR["flagstone"]))
            speck = smooth(self._noise(nt, uv.outputs["UV"], 22.0, 2.0), 0.56, 0.72)
            col = mix(col, T["colour2"], scaled(speck, 0.22))
            line = crack(1.3, 0.022, 0.56)
            col = mix(col, T["mortar"], node("MAXIMUM", joint, scaled(line, 0.8)))
            nt.links.new(col, bsdf.inputs["Base Color"])
            # wet in the hollows: roughness low where the grime is low, so a fire streaks across the street
            rr = nt.nodes.new("ShaderNodeMapRange"); rr.clamp = True
            rr.inputs["To Min"].default_value = ROUGH["flagstone"][0]; rr.inputs["To Max"].default_value = ROUGH["flagstone"][1]
            nt.links.new(ramp(grime, 0.3, 0.7), rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
            fine = self._noise(nt, uv.outputs["UV"], 30.0, 3.0)
            h = node("SUBTRACT", scaled(fine, 0.25), node("ADD", joint, scaled(line, 0.5)))
            bump(node("ADD", h, scaled(smooth(edge, 0.0, 0.05), 0.35)), 0.8, 0.008)
        elif kind == "mud":
            n = self._noise(nt, uv.outputs["UV"], 5.0)
            col = mix(T["colour0"], T["colour1"], n)
            # where the render has fallen away, the mud brick under it
            x, y = mxy()
            joint, rnd, _ = bond(BRICK[0], BRICK[1], x, y, 0.010)
            MB = tones("M_Souq_MudBrick")
            bricks = mix(mix(MB["colour0"], MB["colour1"], rnd), MB["mortar"], joint)
            hole = self._noise(nt, uv.outputs["UV"], 1.25, 5.0)
            patch = smooth(hole, 0.620, 0.632)
            rim = node("MULTIPLY", smooth(hole, 0.600, 0.620), node("SUBTRACT", 1.0, patch))
            col = mix(col, T["colour1"], rim)
            col = mix(col, bricks, patch)
            line = crack(1.1, 0.014, 0.55)
            col = mix(col, T["soot"] if "soot" in T else T["colour1"], scaled(line, 0.9))
            nt.links.new(soot(col), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["mud"]
            # a rendered wall: coarse trowel marks and a fine grit, the brick sunk under it
            coarse = self._noise(nt, uv.outputs["UV"], 14.0, 2.0); fine = self._noise(nt, uv.outputs["UV"], 90.0, 2.0)
            h = node("ADD", coarse, scaled(fine, 0.35))
            h = node("SUBTRACT", h, scaled(patch, 1.6))
            h = node("SUBTRACT", h, node("ADD", node("MULTIPLY", joint, patch), scaled(line, 0.8)))
            bump(h, 0.45, 0.008)
        elif kind == "plaster":
            n = self._noise(nt, uv.outputs["UV"], 9.0)
            col = mix(T["colour0"], T["colour1"], n)
            line = crack(1.6, 0.012, 0.58)
            nt.links.new(soot(mix(col, T["soot"], scaled(line, 0.8))), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["plaster"]; bump(self._noise(nt, uv.outputs["UV"], 30.0, 2.0), 0.35, 0.003)
        elif kind == "sand":
            # 2026-12-31: pale drifts, trodden patches and a few pebbles, soft-
            # edged; two hard-edged blotch layers over the ground read as dirt noise
            col = mix(T["colour0"], T["colour1"], ramp(self._noise(nt, uv.outputs["UV"], 1.1, 6.0), 0.38, 0.62))
            drift = smooth(self._noise(nt, uv.outputs["UV"], 0.8, 6.0), 0.50, 0.72)
            col = mix(col, T["colour2"], scaled(drift, 0.30))
            trod = smooth(self._noise(nt, uv.outputs["UV"], 1.9, 5.0), 0.54, 0.74)
            col = mix(col, T["colour3"], scaled(trod, 0.22))
            grain = self._noise(nt, uv.outputs["UV"], 24.0, 2.0)
            col = mix(col, T["colour3"], scaled(smooth(grain, 0.55, 0.75), 0.14))
            v = voronoi(9.0)
            rgb = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(v.outputs["Color"], rgb.inputs[0])
            peb = node("MULTIPLY", node("GREATER_THAN", rgb.outputs[0], 0.62),
                       node("SUBTRACT", 1.0, smooth(v.outputs["Distance"], 0.17, 0.25)))
            col = mix(col, mix(T["colour3"], T["colour2"], rgb.outputs[1]), scaled(peb, 0.85))
            nt.links.new(col, bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["sand"]
            bump(node("ADD", scaled(grain, 0.35), node("ADD", peb, scaled(drift, 0.4))), 0.45, 0.012)
        elif kind.startswith("cloth"):
            wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 240.0 / TILE; nt.links.new(uv.outputs["UV"], wave.inputs["Vector"])
            wave2 = nt.nodes.new("ShaderNodeTexWave"); wave2.wave_type = "BANDS"; wave2.bands_direction = "Y"
            wave2.inputs["Scale"].default_value = 240.0 / TILE; nt.links.new(uv.outputs["UV"], wave2.inputs["Vector"])
            weave = nt.nodes.new("ShaderNodeMath"); weave.operation = "MULTIPLY"
            nt.links.new(wave.outputs["Fac"], weave.inputs[0]); nt.links.new(wave2.outputs["Fac"], weave.inputs[1])
            bsdf.inputs["Base Color"].default_value = T["colour0"]; bsdf.inputs["Roughness"].default_value = ROUGH["cloth"]
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.4
            bump(weave.outputs[0], 0.25, 0.0008)
        elif kind == "wood":
            # planks a sixth of a metre wide, their joints shadowed, the grain
            # running down them
            x, y = mxy()
            W = TILE / 12.0
            col_i = node("FLOORED_MODULO", node("FLOOR", node("DIVIDE", x, W)), 12.0)
            rnd = node("FRACT", node("MULTIPLY", node("SINE", node("MULTIPLY", col_i, 12.9898)), 437.5453))
            fx = node("FRACT", node("DIVIDE", x, W))
            gap = node("SUBTRACT", 1.0, smooth(node("MINIMUM", fx, node("SUBTRACT", 1.0, fx)), 0.02, 0.07))
            wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 30.0 / TILE; wave.inputs["Distortion"].default_value = 9.0
            wave.inputs["Detail"].default_value = 3.0; wave.inputs["Detail Scale"].default_value = 0.6
            nt.links.new(uv.outputs["UV"], wave.inputs["Vector"])
            col = mix(T["colour0"], T["colour1"], node("MULTIPLY", wave.outputs["Fac"], 0.55))
            col = mix(col, T["colour1"], scaled(rnd, 0.45))
            col = mix(col, T["colour1"], gap)
            nt.links.new(col, bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["wood"]
            bump(node("SUBTRACT", scaled(wave.outputs["Fac"], 0.3), gap), 0.6, 0.004)
        elif kind == "sack":
            wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 90.0 / TILE; nt.links.new(uv.outputs["UV"], wave.inputs["Vector"])
            wave2 = nt.nodes.new("ShaderNodeTexWave"); wave2.wave_type = "BANDS"; wave2.bands_direction = "Y"
            wave2.inputs["Scale"].default_value = 90.0 / TILE; nt.links.new(uv.outputs["UV"], wave2.inputs["Vector"])
            weave = node("MULTIPLY", wave.outputs["Fac"], wave2.outputs["Fac"])
            n = self._noise(nt, uv.outputs["UV"], 8.0, 4.0)
            col = mix(T["colour0"], T["colour1"], ramp(n, 0.35, 0.65))
            nt.links.new(mix(col, T["colour1"], scaled(weave, 0.5)), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["sack"]; bump(weave, 0.5, 0.003)
        elif kind == "clay":
            n = self._noise(nt, uv.outputs["UV"], 10.0, 4.0)
            nt.links.new(mix(T["colour0"], T["colour1"], ramp(n, 0.35, 0.65)), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["clay"]; bump(self._noise(nt, uv.outputs["UV"], 50.0, 2.0), 0.2, 0.002)
        elif kind == "rug":
            # a woven rug: bands of dyed wool, a row of small points in the pale one
            x, y = mxy()
            v_ = node("FRACT", node("DIVIDE", y, TILE / 4.0))
            def band(lo, hi):
                return node("MULTIPLY", node("GREATER_THAN", v_, lo), node("LESS_THAN", v_, hi))
            col = mix(T["colour0"], T["colour1"], node("MAXIMUM", band(0.10, 0.16), band(0.56, 0.60)))
            col = mix(col, T["colour2"], node("MAXIMUM", band(0.0, 0.10), band(0.60, 0.70)))
            tri = node("MULTIPLY", node("ABSOLUTE", node("SUBTRACT", node("FRACT", node("DIVIDE", x, TILE / 24.0)), 0.5)), 2.0)
            up = node("DIVIDE", node("SUBTRACT", v_, 0.70), 0.10)
            teeth = node("MULTIPLY", band(0.70, 0.80), node("GREATER_THAN", node("SUBTRACT", 1.0, tri), up))
            col = mix(col, T["colour1"], teeth)
            nt.links.new(col, bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["rug"]
            bump(self._noise(nt, uv.outputs["UV"], 60.0, 2.0), 0.4, 0.004)
        elif kind == "leaf":
            n = self._noise(nt, uv.outputs["UV"], 7.0, 3.0)
            nt.links.new(mix(T["colour0"], T["colour1"], ramp(n, 0.35, 0.65)), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["leaf"]
        elif kind == "iron":
            # rust where a noise is over RUST_AT above; one metallic value,
            # since the bake carries one (0.85 -> ROUGH metallic 0.55)
            rn = self._noise(nt, uv.outputs["UV"], RUST_AT["scale"])
            rm = ramp(rn, RUST_AT["above"], RUST_AT["above"] + 0.04)
            nt.links.new(mix(T["colour0"], T["colour1"], rm), bsdf.inputs["Base Color"])
            rr = nt.nodes.new("ShaderNodeMapRange"); rr.clamp = True
            rr.inputs["To Min"].default_value = ROUGH["iron"]; rr.inputs["To Max"].default_value = ROUGH["rust"]
            nt.links.new(rm, rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
            bsdf.inputs["Metallic"].default_value = ROUGH["metallic"]
            bump(rn, 0.3, 0.002)
        elif kind == "corrug":
            # 2026-12-31: corrugated sheet -- twelve ribs to the tile running
            # down it, rust in runs. The city's blotchy iron read as camouflage.
            x, _ = mxy()
            rib = node("SINE", node("MULTIPLY", x, 2.0 * math.pi * 12.0 / TILE))
            rust = smooth(self._streaks(nt, uv.outputs["UV"], 2.0, 0.35), 0.52, 0.66)
            col = mix(T["colour0"], T["colour1"], rust)
            trough = smooth(node("MULTIPLY", rib, -1.0), 0.0, 1.0)
            nt.links.new(mix(col, (0.0, 0.0, 0.0, 1.0), scaled(trough, 0.35)), bsdf.inputs["Base Color"])
            rr = nt.nodes.new("ShaderNodeMapRange"); rr.clamp = True
            rr.inputs["To Min"].default_value = ROUGH["iron"]; rr.inputs["To Max"].default_value = ROUGH["rust"]
            nt.links.new(rust, rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
            bsdf.inputs["Metallic"].default_value = ROUGH["metallic"]
            bump(rib, 0.8, 0.012)
        elif kind == "dune":
            # 2026-12-31: a drift's face -- wind ripples along it, no pebbles
            _, y = mxy()
            warp = scaled(self._noise(nt, uv.outputs["UV"], 1.3, 2.0), 5.0)
            rip = node("SINE", node("ADD", node("MULTIPLY", y, 2.0 * math.pi * 9.0 / TILE), warp))
            col = mix(T["colour0"], T["colour1"], ramp(self._noise(nt, uv.outputs["UV"], 0.7, 3.0), 0.35, 0.65))
            nt.links.new(mix(col, T["colour1"], scaled(smooth(rip, 0.2, 1.0), 0.3)), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["sand"]
            bump(rip, 0.25, 0.01)
        elif kind == "damp":
            # the wall's wet foot: the pier's stone, darker, with a salt bloom
            n = self._noise(nt, uv.outputs["UV"], 12.0)
            salt = ramp(n, DAMP["salt_above"], DAMP["salt_above"] + 0.03)
            nt.links.new(mix(T["damp"], T["salt"], scaled(salt, DAMP["salt"])), bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH["damp"]; bump(self._noise(nt, uv.outputs["UV"], 30.0, 2.0), 0.3, 0.003)
        elif kind == "puddle":
            bsdf.inputs["Base Color"].default_value = T["puddle"]; bsdf.inputs["Roughness"].default_value = ROUGH["puddle"]
        elif kind == "ember":
            # what burns: exempt from the floor, its light is its own
            bsdf.inputs["Base Color"].default_value = EMBER["base"] + (1.0,); bsdf.inputs["Roughness"].default_value = ROUGH["ember"]
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = EMBER["emission"] + (1.0,)
                bsdf.inputs["Emission Strength"].default_value = EMBER["strength"]
        elif kind == "glass":
            A = BROWSER_ART
            bsdf.inputs["Base Color"].default_value = _lin(_hex(A["lantern"])); bsdf.inputs["Roughness"].default_value = 0.2
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = _lin(_hex(A["lantern"])); bsdf.inputs["Emission Strength"].default_value = 3.0
        elif kind == "gatewall":
            # the browser's cracked wall is a paler mud than the arcade: #9b8460
            br = nt.nodes.new("ShaderNodeTexBrick"); nt.links.new(metres.outputs[0], br.inputs["Vector"])
            br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = BRICK[0]; br.inputs["Row Height"].default_value = BRICK[1]
            br.inputs["Mortar Size"].default_value = 0.012; br.offset = 0.5; br.offset_frequency = 2
            br.inputs["Color1"].default_value = T["colour0"]; br.inputs["Color2"].default_value = T["colour1"]
            br.inputs["Mortar"].default_value = T["colour2"]
            nt.links.new(soot(br.outputs["Color"]), bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = ROUGH["gatewall"]
            inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; nt.links.new(br.outputs["Fac"], inv.inputs[1])
            bump(inv.outputs[0], 0.9, 0.006)
        elif kind in ("slab", "planks", "asphalt", "grit"):
            # the open world's streets and ground (build_city.FLOORS), 2026-12-31:
            # laid on their own UVs at the row's tile (metres a tile), so every
            # size below is in metres and repeats with the tile
            row = PALETTE[name]; tm = row["tile"]
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sep.inputs[0])
            x = node("MULTIPLY", sep.outputs[0], tm); y = node("MULTIPLY", sep.outputs[1], tm)
            def nz(size, detail=3.0):
                """Periodic noise whose features are about `size` metres."""
                return self._noise(nt, uv.outputs["UV"], tm / (2.0 * math.pi * size), detail)
            def hashed(a, b):
                key = node("ADD", node("MULTIPLY", a, 12.9898), node("MULTIPLY", b, 78.233))
                return node("FRACT", node("MULTIPLY", node("SINE", key), 437.5453))
            def cells(v, size):
                """(the index of v's cell, how far in from its nearest edge), the
                cells about `size` metres, a whole number of them to the tile."""
                n = max(1, round(tm / size)); s = tm / n
                i = node("FLOORED_MODULO", node("FLOOR", node("DIVIDE", v, s)), float(n))
                f = node("MULTIPLY", node("FRACT", node("DIVIDE", v, s)), s)
                return i, node("MINIMUM", f, node("SUBTRACT", s, f))
            c0, c1, c2, c3 = (T["colour%d" % i] for i in range(4))
            col = mix(c0, c1, ramp(nz(1.6, 5.0), 0.38, 0.62))
            if kind == "slab":            # cast concrete: saw-cut joints, a crack here and there
                ci, ex = cells(x, row["unit"]); ri, ey = cells(y, row["unit"])
                col = mix(col, c1, scaled(hashed(ci, ri), 0.7))
                grain = smooth(nz(0.02, 2.0), 0.55, 0.75)
                col = mix(col, c3, scaled(grain, 0.30))
                col = mix(col, c3, scaled(smooth(nz(0.7, 4.0), 0.56, 0.72), 0.25))
                line = crack(tm / (2.0 * math.pi * 1.2), 0.02, 0.57)
                joint = node("SUBTRACT", 1.0, smooth(node("MINIMUM", ex, ey), 0.006, 0.016))
                col = mix(col, c2, node("MAXIMUM", joint, scaled(line, 0.8)))
                h = node("SUBTRACT", scaled(grain, 0.2), node("ADD", joint, scaled(line, 0.5)))
                strength, dist = 0.5, 0.006
            elif kind == "planks":        # boards `unit` wide, their butt joints staggered
                ri, ey = cells(y, row["unit"])
                si, ex = cells(node("ADD", x, node("MULTIPLY", hashed(ri, 3.0), tm / 2.0)), tm / 2.0)
                col = mix(c0, c1, hashed(ri, si))
                grain = smooth(self._streaks(nt, uv.outputs["UV"], tm / (2.0 * math.pi * 0.9),
                                             tm / (2.0 * math.pi * 0.03)), 0.50, 0.66)
                col = mix(col, c2, scaled(grain, 0.35))
                col = mix(col, c3, scaled(smooth(nz(0.8, 4.0), 0.55, 0.74), 0.30))
                gap = node("SUBTRACT", 1.0, smooth(node("MINIMUM", ex, ey), 0.004, 0.012))
                col = mix(col, c2, gap)
                h = node("SUBTRACT", scaled(grain, 0.2), gap)
                strength, dist = 0.6, 0.006
            elif kind == "asphalt":       # stones in tar, a repair patch, cracks
                stones = smooth(nz(0.015, 2.0), 0.56, 0.70)
                col = mix(col, c3, scaled(stones, 0.45))
                col = mix(col, c2, scaled(smooth(nz(0.6, 3.0), 0.56, 0.72), 0.35))   # soft: a hard patch repeats to the eye
                line = crack(tm / (2.0 * math.pi * 0.9), 0.012, 0.54)
                col = mix(col, c2, scaled(line, 0.85))
                h = node("SUBTRACT", scaled(stones, 0.6), scaled(line, 0.8))
                strength, dist = 0.45, 0.006
            else:                         # grit: packed earth and small stones
                col = mix(col, c3, scaled(smooth(nz(0.6, 4.0), 0.55, 0.75), 0.35))
                col = mix(col, c2, scaled(smooth(nz(0.3, 3.0), 0.60, 0.70), 0.6))
                v = voronoi(tm / (2.0 * math.pi * 0.06))
                rgb = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(v.outputs["Color"], rgb.inputs[0])
                peb = node("MULTIPLY", node("GREATER_THAN", rgb.outputs[0], 0.72),
                           node("SUBTRACT", 1.0, smooth(v.outputs["Distance"], 0.25, 0.35)))
                col = mix(col, mix(c3, c2, rgb.outputs[1]), scaled(peb, 0.8))
                grain = smooth(nz(0.02, 2.0), 0.55, 0.75)
                col = mix(col, c2, scaled(grain, 0.20))
                h = node("ADD", scaled(grain, 0.3), peb)
                strength, dist = 0.5, 0.012
            nt.links.new(col, bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = ROUGH[kind]
            bump(h, strength, dist * TILE / tm)      # the bake's plane is one tile wide
        elif kind == "crack":
            # a hole, not a surface: as dark as the browser paints it
            bsdf.inputs["Base Color"].default_value = _lin(_hex(CRACK)); bsdf.inputs["Roughness"].default_value = 1.0
        self.mats[name] = mat
        return mat

    def bake_tiles(self, size=None):
        """Every material baked once, on a tile, to textures that repeat --
        the noise is sampled on a torus, the bricks fit the tile whole -- so
        one 1K tile is 2 mm per texel on every wall in the district."""
        bpy = self.bpy
        size = size or (512 if self.fast else 1024)
        bpy.ops.mesh.primitive_plane_add(size=1.0); tile = bpy.context.object; tile.name = "BakeTile"
        # a plane's default UVs run 0..1 across it, which is exactly the tile
        sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
        sc.render.bake.margin = 4; sc.render.bake.use_selected_to_active = False
        out = {}
        for name, mat in list(self.mats.items()):
            tile.data.materials.clear(); tile.data.materials.append(mat)
            nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
            tex = nt.nodes.new("ShaderNodeTexImage"); nt.nodes.active = tex
            imgs = {}
            px_ = min(size, getattr(self, "TILE_PX", {}).get(name, size))
            for m, suffix in (("albedo", "BaseColor"), ("normal", "Normal"), ("roughness", "Roughness")):
                img = bpy.data.images.new("%s_%s" % (name, m), px_, px_, alpha=False, float_buffer=False)
                img.colorspace_settings.name = "sRGB" if m == "albedo" else "Non-Color"
                img.filepath_raw = os.path.join(self.textures, "T_%s_%s.png" % (name.replace("M_", ""), suffix)); img.file_format = "PNG"
                tex.image = img
                bpy.ops.object.select_all(action="DESELECT"); tile.select_set(True); bpy.context.view_layer.objects.active = tile
                if m == "albedo":
                    # emission would bake into the colour; the lantern's glow is the engine's to make.
                    # Cycles' diffuse colour is the base times (1 - metallic), plus the sheen's
                    # albedo (the hero's bake found the same): both off for this pass, or the
                    # iron bakes at 0.45 of itself and the cloth lighter (2026-09-28)
                    keep = {k: bsdf.inputs[k].default_value for k in ("Metallic", "Sheen Weight") if k in bsdf.inputs}
                    for k in keep: bsdf.inputs[k].default_value = 0.0
                    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=4)
                    for k, v in keep.items(): bsdf.inputs[k].default_value = v
                elif m == "normal":
                    bpy.ops.object.bake(type="NORMAL", margin=4)
                else:
                    bpy.ops.object.bake(type="ROUGHNESS", margin=4)
                img.save(); imgs[m] = img
                if m == "albedo":
                    # the floor, measured on what was baked: the darkest half-percent's luminance
                    import numpy as np
                    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
                    lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
                    self.baked_floor[name] = float(np.percentile(lin @ np.array([0.2126, 0.7152, 0.0722]), 0.5))
            nt.nodes.remove(tex)
            # the shipped material: the three maps, on the mesh's own UVs
            baked = bpy.data.materials.new(name + "_baked"); baked.use_nodes = True
            bn = baked.node_tree; bb = bn.nodes["Principled BSDF"]
            uvn = bn.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
            for m, sock in (("albedo", "Base Color"), ("roughness", "Roughness")):
                t = bn.nodes.new("ShaderNodeTexImage"); t.image = imgs[m]; t.extension = "REPEAT"
                bn.links.new(uvn.outputs["UV"], t.inputs["Vector"]); bn.links.new(t.outputs["Color"], bb.inputs[sock])
            t = bn.nodes.new("ShaderNodeTexImage"); t.image = imgs["normal"]; t.extension = "REPEAT"
            nm = bn.nodes.new("ShaderNodeNormalMap"); bn.links.new(uvn.outputs["UV"], t.inputs["Vector"])
            bn.links.new(t.outputs["Color"], nm.inputs["Color"]); bn.links.new(nm.outputs["Normal"], bb.inputs["Normal"])
            bb.inputs["Metallic"].default_value = bsdf.inputs["Metallic"].default_value
            if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].default_value > 0:
                bb.inputs["Emission Color"].default_value = bsdf.inputs["Emission Color"].default_value
                bb.inputs["Emission Strength"].default_value = bsdf.inputs["Emission Strength"].default_value
            baked.name = name          # the procedural one keeps its node tree under another name
            mat.name = name + "_procedural"
            if name == "M_Souq_Puddle":
                self.wet_film(baked)
            out[name] = baked
        bpy.data.objects.remove(tile, do_unlink=True)
        # every mesh built so far swaps to the baked material
        for o in bpy.data.objects:
            if o.type == "MESH":
                for slot in o.material_slots:
                    if slot.material and slot.material.name.endswith("_procedural"):
                        slot.material = out[slot.material.name.replace("_procedural", "")]
        self.mats = out
        return out

    BAKE_EXEMPT = ("M_Souq_Crack", "M_Souq_Glass", "M_Souq_Ember")     # a hole, and what burns
    SABOTAGE = set()      # --bite-meshes: what the builders get wrong on purpose

    def check_bake(self, tol=0.003):
        """10, on the bake itself: every material's darkest half-percent of
        baked albedo is at the ink floor or over it (tol: one 8-bit sRGB step
        near 0.06 linear is 0.002). The crack is a hole and the ember and the
        lantern's glass burn: exempt."""
        if REALISTIC:
            return {k: round(v, 4) for k, v in self.baked_floor.items()}
        floor = ink_floor()
        for name, y in sorted(self.baked_floor.items()):
            if name in self.BAKE_EXEMPT:
                continue
            assert y >= floor - tol, "%s bakes to %.4f in its darkest texels, under the ink floor %.3f" % (name, y, floor)
        return {k: round(v, 4) for k, v in self.baked_floor.items()}

    # --------------------------------------------------------------- meshes
    def _new(self, name, bm, materials, uv_tile=TILE, smooth=False):
        """A mesh object from a bmesh, with box-projected UVs in metres/tile
        and its material slots. Faces carry `mat` as an int layer index."""
        import bmesh
        bpy = self.bpy
        uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
        bm.normal_update()
        for f in bm.faces:
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                if ax == 2:   u, w = p.x, p.y
                elif ax == 0: u, w = p.y, p.z
                else:         u, w = p.x, p.z
                l[uv].uv = (u / uv_tile, w / uv_tile)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update()
        for m in materials: me.materials.append(m)
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        return o

    def _box(self, bm, cx, cy, z0, w, d, h, mat, batter=0.0, yaw=0.0):
        """A box on the floor at (cx, cy), `batter` insets the top on every side."""
        import bmesh
        from mathutils import Vector, Matrix
        hw, hd = w * 0.5, d * 0.5
        verts = [bm.verts.new((sx * hw, sy * hd, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        verts += [bm.verts.new((sx * (hw - batter), sy * (hd - batter), z0 + h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        made = []
        for f in faces:
            face = bm.faces.new([verts[i] for i in f]); face.material_index = mat; made.append(face)
        if yaw or cx or cy:
            M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            bmesh.ops.transform(bm, matrix=M, verts=verts)
        return made

    def _plinth(self, bm, cx, cy, w, d, mat, yaw=0.0):
        """The damp band at a building's foot: PLINTH h tall, PLINTH proud
        of the wall on every side, no floor (it stands on the ground)."""
        if "no_plinth" in self.SABOTAGE:
            return []
        p, h = PLINTH["proud"], PLINTH["h"] * (1.6 if "tall_plinth" in self.SABOTAGE else 1.0)
        if "short_plinth" in self.SABOTAGE:        # round only the left third of the building
            cx, w = cx - w / 3.0, w / 3.0
        made = self._box(bm, cx, cy, 0.0, w + 2.0 * p, d + 2.0 * p, h, mat, yaw=yaw)
        bm.faces.remove(made[0])                  # the bottom
        return made

    def _slat(self, bm, centre, size, mat, deg_about_y):
        """A thin box centred at `centre`, turned about its own Y (the face
        normal) by `deg_about_y`: a crate's diagonal brace."""
        import bmesh
        from mathutils import Matrix
        w, d, h = size
        faces = self._box(bm, 0, 0, -h * 0.5, w, d, h, mat)
        verts = list({v for f in faces for v in f.verts})
        M = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(deg_about_y), 4, "Y")
        bmesh.ops.transform(bm, matrix=M, verts=verts)

    def _cyl(self, bm, cx, cy, z0, r, h, mat, segs=24, r_top=None):
        import bmesh
        r_top = r if r_top is None else r_top
        lo = [bm.verts.new((cx + math.cos(2 * math.pi * i / segs) * r, cy + math.sin(2 * math.pi * i / segs) * r, z0)) for i in range(segs)]
        hi = [bm.verts.new((cx + math.cos(2 * math.pi * i / segs) * r_top, cy + math.sin(2 * math.pi * i / segs) * r_top, z0 + h)) for i in range(segs)]
        for i in range(segs):
            f = bm.faces.new((lo[i], lo[(i + 1) % segs], hi[(i + 1) % segs], hi[i])); f.material_index = mat
        if r > 1e-6:
            f = bm.faces.new(list(reversed(lo))); f.material_index = mat
        if r_top > 1e-6:
            f = bm.faces.new(hi); f.material_index = mat

    def _disc(self, bm, cx, cy, z, r, mat, segs=16):
        """One flat n-gon facing up: an ember bed."""
        f = bm.faces.new([bm.verts.new((cx + math.cos(2 * math.pi * i / segs) * r, cy + math.sin(2 * math.pi * i / segs) * r, z))
                          for i in range(segs)])
        f.material_index = mat
        return f

    def _dome(self, bm, cx, cy, z0, r, mat, segs=24, rings=8, squash=1.0):
        prev = None
        for j in range(rings + 1):
            phi = (math.pi / 2) * j / rings
            rr, zz = r * math.cos(phi), z0 + r * math.sin(phi) * squash
            ring = [bm.verts.new((cx + math.cos(2 * math.pi * i / segs) * rr, cy + math.sin(2 * math.pi * i / segs) * rr, zz)) for i in range(segs)] if j < rings else None
            if prev is not None:
                for i in range(segs):
                    if ring is None:
                        apex = bm.verts.new((cx, cy, zz)) if i == 0 else apex
                        f = bm.faces.new((prev[i], prev[(i + 1) % segs], apex))
                    else:
                        f = bm.faces.new((prev[i], prev[(i + 1) % segs], ring[(i + 1) % segs], ring[i]))
                    f.material_index = mat
            prev = ring

    def _rod(self, bm, p0, p1, r, mat, segs=8):
        """A capped cylinder from p0 to p1, whichever way it points."""
        from mathutils import Vector
        p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a)
        lo, hi = [[bm.verts.new(p + (a * math.cos(2 * math.pi * i / segs) + b * math.sin(2 * math.pi * i / segs)) * r)
                   for i in range(segs)] for p in (p0, p1)]
        for i in range(segs):
            f = bm.faces.new((lo[i], lo[(i + 1) % segs], hi[(i + 1) % segs], hi[i])); f.material_index = mat
        f = bm.faces.new(list(reversed(lo))); f.material_index = mat
        f = bm.faces.new(hi); f.material_index = mat

    def _lathe(self, bm, cx, cy, z0, profile, mat, segs=10):
        """A body of revolution standing at (cx, cy): rings (r, z above z0)
        from the bottom up, the bottom closed."""
        rings = [[bm.verts.new((cx + math.cos(2 * math.pi * i / segs) * r, cy + math.sin(2 * math.pi * i / segs) * r, z0 + z))
                  for i in range(segs)] for r, z in profile]
        f = bm.faces.new(list(reversed(rings[0]))); f.material_index = mat
        for lo, hi in zip(rings, rings[1:]):
            for i in range(segs):
                f = bm.faces.new((lo[i], lo[(i + 1) % segs], hi[(i + 1) % segs], hi[i])); f.material_index = mat

    def _window(self, bm, side, u, z0, face, wood, sill, dark):
        """A shuttered window on a wall `face` metres out from the middle,
        on side "front" (-Y), "left" (-X) or "right" (+X), `u` along it:
        a dark opening, two shutter leaves, a lintel and a sill."""
        yaw = {"front": 0.0, "left": -90.0, "right": 90.0}[side]
        a = math.radians(yaw)
        def put(du, z, w, t, h, mat, out):
            lx, ly = u + du, -(face + out)
            self._box(bm, lx * math.cos(a) - ly * math.sin(a), lx * math.sin(a) + ly * math.cos(a), z, w, t, h, mat, yaw=yaw)
        put(0.0, z0, 0.70, 0.04, 0.95, dark, 0.0)
        for s_ in (-1, 1):
            put(s_ * 0.17, z0 + 0.02, 0.31, 0.05, 0.91, wood, 0.03)
        put(0.0, z0 + 0.95, 0.90, 0.10, 0.12, wood, 0.02)
        put(0.0, z0 - 0.07, 0.86, 0.10, 0.07, sill, 0.02)

    def _goods(self, bm, name, w, d, pier_w, pier_h, mats):
        """What the stall sells, standing in its bay (between the piers, in
        front of the shutter, never over the plot's front): clay pots, sacks
        of spice, a rolled rug, and on some stalls a rug hung on a pier. Each
        variant its own, from its name."""
        sack, clay, rug, leaf, sand, crack, wood = [mats.index(m) for m in (
            self.material("M_Souq_Sack", "sack"), self.material("M_Souq_Clay", "clay"),
            self.material("M_Souq_Rug", "rug"), self.material("M_Souq_PalmLeaf", "leaf"),
            self.material("M_Souq_Sand", "sand"), self.material("M_Souq_Crack", "crack"),
            self.material("M_Souq_Wood", "wood"))]
        seed = sum((i + 1) * ord(c) for i, c in enumerate(name))
        y = -d * 0.5 + 0.28
        x0, x1 = -w * 0.5 + pier_w + 0.08, w * 0.5 - pier_w - 0.08
        n = max(1, int((x1 - x0) / 0.55))
        step = (x1 - x0) / n
        jar = ((0.09, 0.0), (0.17, 0.12), (0.19, 0.30), (0.14, 0.45), (0.08, 0.52), (0.11, 0.58))
        def pot(cx, cy, k):
            self._lathe(bm, cx, cy, 0.0, [(r * k, z * k) for r, z in jar], clay)
            self._disc(bm, cx, cy, 0.565 * k, 0.09 * k, crack, segs=10)
        for i in range(n):
            h = hash01(seed + i * 7)
            cx = x0 + step * (i + 0.5) + (hash01(seed + i * 7 + 1) - 0.5) * 0.08
            if h < 0.20:
                pot(cx, y + 0.02, 1.0 + (hash01(seed + i * 7 + 2) - 0.5) * 0.3)
            elif h < 0.36:
                pot(cx - 0.12, y - 0.06, 0.62); pot(cx + 0.11, y + 0.08, 0.72)
            elif h < 0.68:
                self._lathe(bm, cx, y, 0.0, ((0.18, 0.0), (0.23, 0.10), (0.22, 0.30), (0.17, 0.42), (0.21, 0.47)), sack)
                spice = (clay, leaf, sand)[int(hash01(seed + i * 7 + 3) * 3.0) % 3]
                self._lathe(bm, cx, y, 0.43, ((0.18, 0.0), (0.12, 0.08), (0.02, 0.13)), spice)
            elif h < 0.78:
                self._rod(bm, (cx - 0.05, y + 0.14, 0.02), (cx + 0.05, y + 0.18, 1.22), 0.085, rug, segs=10)
        if hash01(seed + 101) < 0.45:
            side = -1.0 if hash01(seed + 102) < 0.5 else 1.0
            rw = max(0.55, pier_w * 1.4)
            cx = side * (w * 0.5 - rw * 0.5 - 0.02)
            top = pier_h - 0.05
            self._box(bm, cx, -d * 0.5 - 0.035, top - 1.40, rw, 0.02, 1.40, rug)
            self._rod(bm, (cx - rw * 0.5, -d * 0.5 - 0.05, top), (cx + rw * 0.5, -d * 0.5 - 0.05, top), 0.018, wood, segs=6)

    def build_palm_trunk(self, name, h):
        """A date palm's trunk: rings of old leaf bases, each stepping in and
        out again, tapering to the crown."""
        import bmesh
        wood = self.material("M_Souq_Wood", "wood")
        bm = bmesh.new()
        r0, n = PALM["trunk_r"], int(h / 0.45)
        s = h / n
        profile = [(r0, 0.0)]
        for i in range(n):
            r = r0 * (1.0 - 0.28 * i / n)
            profile.append((r * 0.84, (i + 1) * s - 0.02))
            profile.append((r0 * (1.0 - 0.28 * (i + 1) / n), (i + 1) * s))
        self._lathe(bm, 0.0, 0.0, 0.0, profile, 0, segs=8)
        o = self._new(name, bm, [wood]); self.kinds[name] = o; return o

    def build_palm_crown(self, name, variant):
        """The crown at the trunk's top: the cut leaf bases and fronds that
        arch up and droop, each a rib with leaflets down both sides, faced
        both ways (a one-sided engine material culls the back). The fronds at
        0 and 180 degrees reach exactly crown_r."""
        import bmesh
        from mathutils import Vector
        leaf = self.material("M_Souq_PalmLeaf", "leaf"); wood = self.material("M_Souq_Wood", "wood")
        bm = bmesh.new()
        R, N, M = PALM["crown_r"], PALM["fronds"], PALM["leaflets"]
        self._lathe(bm, 0.0, 0.0, -0.40, ((0.17, 0.0), (0.29, 0.30), (0.20, 0.50)), 1, segs=8)
        def face(pts):
            f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = 0
            g = bm.faces.new([bm.verts.new(p - Vector((0.0, 0.0, 0.004))) for p in reversed(pts)]); g.material_index = 0
        for k in range(N):
            seed = 5000 + variant * 97 + k * 13
            az = 2.0 * math.pi * k / N + ((hash01(seed) - 0.5) * 0.2 if k % (N // 2) else 0.0)
            up = k % 2 == 0
            a, b = (1.9, 2.4) if up else (1.0 + 0.3 * hash01(seed + 1), 2.8)
            fwd = Vector((math.cos(az), math.sin(az), 0.0)); left = Vector((-math.sin(az), math.cos(az), 0.0))
            rib = lambda t: fwd * (R * t) + Vector((0.0, 0.0, 0.1 + a * t - b * t * t))
            for i in range(8):
                t0, t1 = i / 8.0, (i + 1) / 8.0
                w0, w1 = 0.045 * (1.0 - t0) + 0.008, 0.045 * (1.0 - t1) + 0.008
                face([rib(t0) + left * w0, rib(t0) - left * w0, rib(t1) - left * w1, rib(t1) + left * w1])
            for i in range(M):
                t = (i + 1.0) / (M + 1.0)
                L = max(0.16, 0.62 * (1.0 - 2.2 * (t - 0.45) ** 2))
                p0, p1 = rib(t), rib(min(1.0, t + 0.05))
                for side in (1.0, -1.0):
                    d = (left * side * 0.85 + fwd * 0.5).normalized()
                    tip = p0 + d * L + Vector((0.0, 0.0, -0.28 * L - 0.04))
                    face([p0, p1, tip] if side > 0 else [p0, tip, p1])
        o = self._new(name, bm, [leaf, wood]); self.kinds[name] = o; return o

    def _crenels(self, bm, w, d, z0, mat, batter):
        cw, gap, ch = CRENEL
        hw, hd = w * 0.5 - batter, d * 0.5 - batter
        for x in self._steps(-hw, hw, cw, gap):
            self._box(bm, x, -hd + 0.15, z0, cw, 0.30, ch, mat); self._box(bm, x, hd - 0.15, z0, cw, 0.30, ch, mat)
        for y in self._steps(-hd + cw, hd - cw, cw, gap):
            self._box(bm, -hw + 0.15, y, z0, 0.30, cw, ch, mat); self._box(bm, hw - 0.15, y, z0, 0.30, cw, ch, mat)

    @staticmethod
    def _steps(a, b, w, gap):
        n = max(1, int((b - a + gap) // (w + gap)))
        span = n * w + (n - 1) * gap; start = (a + b) * 0.5 - span * 0.5 + w * 0.5
        return [start + i * (w + gap) for i in range(n)]

    def _arch_profile(self, w, h):
        """The browser's arcade bay: two piers and a low parabolic arch,
        normalised to a stall (w, h). Returns pier width, pier height, and
        the arch's inner curve as (x, z) points from left pier top to right."""
        A = BROWSER_ART
        pier_w = w * A["pier_w"] / A["bay_w"]
        pier_h = h * A["pier_h"] / A["arch_outer"]
        peak = h * A["arch_peak"] / A["arch_outer"]
        pts = []
        for i in range(13):
            u = i / 12.0; x = -w * 0.5 + pier_w + u * (w - 2 * pier_w)
            z = pier_h + (peak - pier_h) * 4.0 * u * (1.0 - u)          # a parabola, as quadraticCurveTo draws
            pts.append((x, z))
        return pier_w, pier_h, pts

    def build_stall(self, name, w, d, h):
        """The arcade bay in front of a mud block: piers, the arch, a recess
        with a wooden shutter, the banner hung in it, the lantern at the apex."""
        import bmesh
        bpy = self.bpy
        # The browser paints a souq building as one flat mud colour (#b9784a,
        # the far layer) with no courses drawn: rendered mud, not fired
        # brick. Brick shows only where the browser draws courses -- the
        # cracked wall -- and on the rim.
        mud = self.material("M_Souq_Mud", "mud"); plaster = self.material("M_Souq_Plaster", "plaster")
        wood = self.material("M_Souq_Wood", "wood"); iron = self.material("M_Souq_Iron", "iron"); glass = self.material("M_Souq_Glass", "glass")
        damp = self.material("M_Souq_Damp", "damp")
        crack = self.material("M_Souq_Crack", "crack")
        mats = [mud, plaster, wood, iron, glass, damp, crack] + [self.material("M_Souq_Sack", "sack"),
            self.material("M_Souq_Clay", "clay"), self.material("M_Souq_Rug", "rug"),
            self.material("M_Souq_PalmLeaf", "leaf"), self.material("M_Souq_Sand", "sand")]
        bm = bmesh.new()
        pier_w, pier_h, arch = self._arch_profile(w, h)
        # the body, its front pulled back by the recess; the parapet lip on top
        self._box(bm, 0, RECESS * 0.5, 0.0, w, d - RECESS, h, 0, batter=BATTER)
        self._plinth(bm, 0, RECESS * 0.5, w, d - RECESS, 5)
        self._box(bm, 0, 0, h, w + 0.10, d + 0.10, 0.12, 1)
        # the piers, full depth of the recess, in front of the body
        for sx in (-1, 1):
            self._box(bm, sx * (w * 0.5 - pier_w * 0.5), -d * 0.5 + RECESS * 0.5, 0.0, pier_w, RECESS, pier_h, 0, batter=BATTER * 0.5)
            self._plinth(bm, sx * (w * 0.5 - pier_w * 0.5), -d * 0.5 + RECESS * 0.5, pier_w, RECESS, 5)
        # the arch: a solid above the parabola, from pier top to the parapet, the recess deep
        yf, yb = -d * 0.5, -d * 0.5 + RECESS
        top = h
        left = bm.verts.new((-w * 0.5 + pier_w, yf, pier_h)); right = bm.verts.new((w * 0.5 - pier_w, yf, pier_h))
        curve_f = [bm.verts.new((x, yf, z)) for x, z in arch]
        curve_b = [bm.verts.new((x, yb, z)) for x, z in arch]
        tl_f, tr_f = bm.verts.new((-w * 0.5 + pier_w, yf, top)), bm.verts.new((w * 0.5 - pier_w, yf, top))
        tl_b, tr_b = bm.verts.new((-w * 0.5 + pier_w, yb, top)), bm.verts.new((w * 0.5 - pier_w, yb, top))
        f = bm.faces.new([tl_f] + curve_f + [tr_f]); f.material_index = 0            # the front spandrel
        f = bm.faces.new(list(reversed([tl_b] + curve_b + [tr_b]))); f.material_index = 0
        for i in range(len(arch) - 1):                                                # the soffit
            f = bm.faces.new((curve_f[i], curve_b[i], curve_b[i + 1], curve_f[i + 1])); f.material_index = 0
        f = bm.faces.new((tl_f, tl_b, curve_b[0], curve_f[0])); f.material_index = 0
        f = bm.faces.new((tr_f, curve_f[-1], curve_b[-1], tr_b)); f.material_index = 0
        f = bm.faces.new((tl_f, tr_f, tr_b, tl_b)); f.material_index = 0
        bm.verts.remove(left); bm.verts.remove(right)
        # the shutter at the back of the recess: wood, a hand's width in from the arch
        self._box(bm, 0, yb - 0.04, 0.02, w - 2 * pier_w - 0.10, 0.06, pier_h - 0.04, 2)
        # the banner is placed with the stall as its own mesh, coloured by the
        # plot's index, so a stall variant is not tripled for a rectangle of
        # cloth. The lantern at the apex, on a short rod, is here.
        # (the lantern's place is lantern_local's, which the night lights it at)
        A = BROWSER_ART
        lx, yb2, gz, lr = lantern_local(w, d, h)
        apex = h * A["arch_peak"] / A["arch_outer"]
        self._cyl(bm, lx, yb2, apex - LANTERN_DROP, 0.008, LANTERN_DROP, 3, segs=8)
        self._cyl(bm, lx, yb2, gz - lr * 1.1, lr * 0.75, lr * 2.2, 4, segs=12, r_top=lr)
        self._cyl(bm, lx, yb2, gz - lr * 1.1 - 0.02, lr * 0.5, 0.02, 3, segs=12)
        # 2026-12-31: the roof's beam ends through the parapet, a small window
        # on each side wall, and the goods in the bay
        n = max(3, int(w / BEAM["every"]))
        for i in range(n):
            x = -w * 0.5 + 0.30 + (w - 0.60) * i / (n - 1)
            self._rod(bm, (x, -d * 0.5 + 0.02, h - 0.02), (x, -d * 0.5 - BEAM["out"], h - 0.02), BEAM["r"], 2)
        for side, u in (("left", -RECESS * 0.5), ("right", RECESS * 0.5)):
            self._window(bm, side, u, h * 0.55, w * 0.5 - BATTER * 0.75, 2, 1, 6)
        self._goods(bm, name, w, d, pier_w, pier_h, mats)
        o = self._new(name, bm, mats)
        self.kinds[name] = o
        return o

    def build_warehouse(self, name, w, d, h, dome):
        import bmesh
        mud = self.material("M_Souq_Mud", "mud"); plaster = self.material("M_Souq_Plaster", "plaster"); wood = self.material("M_Souq_Wood", "wood")
        damp = self.material("M_Souq_Damp", "damp")
        bm = bmesh.new()
        self._box(bm, 0, 0, 0.0, w, d, h, 0, batter=BATTER * 1.5)
        self._plinth(bm, 0, 0, w, d, 3)
        if dome:
            drum = min(w, d) * 0.28
            self._cyl(bm, 0, 0, h, drum, 0.5, 1, segs=32)
            self._dome(bm, 0, 0, h + 0.5, drum, 1, segs=32, rings=10, squash=1.34)   # the browser's dome is 1.34 r tall
            self._cyl(bm, 0, 0, h + 0.5 + drum * 1.34, drum * 0.05, drum * 0.30, 1, segs=8)
        else:
            self._crenels(bm, w, d, h, 0, BATTER * 1.5)
        # a door on the front
        self._box(bm, 0, -d * 0.5 + 0.03, 0.02, 1.2, 0.08, 2.2, 2)
        # 2026-12-31: shuttered windows in two rows, and beam ends under the
        # roof front and back (none on the sides: the plot is the width)
        crack = self.material("M_Souq_Crack", "crack")
        face = lambda span, z: span * 0.5 - BATTER * 1.5 * z / h
        for z0, ux in ((3.1, (-w * 0.25, w * 0.25)), (5.4, (-w * 0.25, 0.0, w * 0.25) if w >= 4.9 else (-w * 0.25, w * 0.25))):
            for u in ux:
                self._window(bm, "front", u, z0, face(d, z0 + 0.5), 2, 1, 4)
            for side in ("left", "right"):
                self._window(bm, side, 0.0 if d < 4.0 else (d * 0.2 if z0 > 4.0 else -d * 0.2), z0, face(w, z0 + 0.5), 2, 1, 4)
        z, n = h - 0.45, max(3, int(w / BEAM["every"]))
        for sy in (-1.0, 1.0):
            for i in range(n):
                x = -w * 0.5 + 0.35 + (w - 0.70) * i / (n - 1)
                self._rod(bm, (x, sy * (face(d, z) - 0.04), z), (x, sy * (face(d, z) + BEAM["out"]), z), BEAM["r"], 2)
        o = self._new(name, bm, [mud, plaster, wood, damp, crack]); self.kinds[name] = o; return o

    def build_wall(self, name, L, thick, h):
        import bmesh
        brick = self.material("M_Souq_MudBrick", "brick"); damp = self.material("M_Souq_Damp", "damp")
        bm = bmesh.new()
        self._box(bm, 0, 0, 0.0, L, thick, h, 0, batter=0.06)
        self._plinth(bm, 0, 0, L, thick, 1)
        self._crenels(bm, L, thick, h, 0, 0.06)
        o = self._new(name, bm, [brick, damp]); self.kinds[name] = o; return o

    def build_minaret(self, name, h):
        """index.html:minaret(): a shaft 0.096 h wide, a balcony at 0.72 h,
        a cap to 1.16 h, a finial to 1.22 h."""
        import bmesh
        mud = self.material("M_Souq_Mud", "mud"); plaster = self.material("M_Souq_Plaster", "plaster")
        damp = self.material("M_Souq_Damp", "damp")
        bm = bmesh.new()
        r = 0.048 * h
        self._box(bm, 0, 0, 0.0, r * 2.6, r * 2.6, 0.6, 0)
        self._plinth(bm, 0, 0, r * 2.6, r * 2.6, 2)
        self._cyl(bm, 0, 0, 0.6, r, h - 0.6, 0, segs=32)
        self._cyl(bm, 0, 0, 0.72 * h, 0.082 * h, 0.045 * h, 1, segs=32)
        self._dome(bm, 0, 0, h, 0.075 * h, 1, segs=32, rings=10, squash=0.16 * h / (0.075 * h))
        self._cyl(bm, 0, 0, 1.16 * h - 0.02, 0.012 * h, 0.06 * h + 0.02, 1, segs=8)
        o = self._new(name, bm, [mud, plaster, damp], smooth=True); self.kinds[name] = o; return o

    def build_gate(self, name, w, d, h):
        """drawGate 'wall': mud brick with a crack running down it, the
        browser's polyline scaled to the AbilityGate's box."""
        import bmesh
        wall = self.material("M_Souq_GateWall", "gatewall"); crack = self.material("M_Souq_Crack", "crack")
        damp = self.material("M_Souq_Damp", "damp")
        bm = bmesh.new()
        self._box(bm, 0, 0, 0.0, w, d, h, 0)
        self._plinth(bm, 0, 0, w, d, 2)
        # (-4,-74) (3,-54) (-6,-34) (4,-14) (-2,0) in a 60 x 76 box, from the top down
        pts = [(-4, -74), (3, -54), (-6, -34), (4, -14), (-2, 0)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            ax, az = x0 / 60.0 * w, (76 + y0) / 76.0 * h; bx, bz = x1 / 60.0 * w, (76 + y1) / 76.0 * h
            L = math.hypot(bx - ax, bz - az); ang = math.degrees(math.atan2(bz - az, bx - ax))
            cx, cz = (ax + bx) * 0.5, (az + bz) * 0.5
            from mathutils import Matrix
            verts = []
            for sx, sz in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                verts.append((sx * L, sz * 0.03))
            face_pts = [bm.verts.new((cx + vx * math.cos(math.radians(ang)) - vz * math.sin(math.radians(ang)), -d * 0.5 - 0.002,
                                      cz + vx * math.sin(math.radians(ang)) + vz * math.cos(math.radians(ang)))) for vx, vz in verts]
            f = bm.faces.new(face_pts); f.material_index = 1          # wound to -Y, the wall's front; reversed() faced into the wall
        o = self._new(name, bm, [wall, crack, damp]); self.kinds[name] = o; return o

    def build_crate(self, name, s, h):
        import bmesh
        wood = self.material("M_Souq_Wood", "wood")
        bm = bmesh.new()
        self._box(bm, 0, 0, 0.0, s, s, h, 0)
        e = 0.06
        for sy in (-1, 1):
            y = sy * (s * 0.5 + 0.01)
            for x in (-s * 0.5 + e * 0.5, s * 0.5 - e * 0.5):
                self._box(bm, x, y, 0.0, e, 0.02, h, 0)
            self._box(bm, 0, y, h - e, s, 0.02, e, 0); self._box(bm, 0, y, 0.0, s, 0.02, e, 0)
            for ang in (45.0, -45.0):
                self._slat(bm, (0, y, h * 0.5), (math.hypot(s, h) - 2 * e, 0.02, e), 0, ang)
        o = self._new(name, bm, [wood], uv_tile=TILE); self.kinds[name] = o; return o

    def build_barrel(self, name, dia, h):
        import bmesh
        wood = self.material("M_Souq_Wood", "wood"); iron = self.material("M_Souq_Iron", "iron")
        bm = bmesh.new()
        r = dia * 0.5
        self._cyl(bm, 0, 0, 0.0, r * 0.94, h, 0, segs=20)
        for z in (h * 0.14, h * 0.5, h * 0.86):
            self._cyl(bm, 0, 0, z - 0.02, r, 0.04, 1, segs=20)
        o = self._new(name, bm, [wood, iron], smooth=True); self.kinds[name] = o; return o

    def build_ground(self, name, E):
        import bmesh
        sand = self.material("M_Souq_Sand", "sand")
        bm = bmesh.new()
        segs = 96
        c = bm.verts.new((0, 0, 0)); ring = [bm.verts.new((math.cos(2 * math.pi * i / segs) * E, math.sin(2 * math.pi * i / segs) * E, 0)) for i in range(segs)]
        for i in range(segs):
            bm.faces.new((c, ring[i], ring[(i + 1) % segs]))
        o = self._new(name, bm, [sand]); self.kinds[name] = o; return o

    def build_street(self, name, P):
        """The way through, as a ribbon on the spiral, plus a spur to every
        site and door -- the same segments build_world paves, as one mesh.

        A spur starts at the ribbon's EDGE, not on the path. The first
        version began every spur on the centre line, so half of each lay on
        the ribbon, coplanar with it, and where two faces lie on each other a
        renderer's shadow ray off one strikes the other at zero distance:
        the overlap rendered black under any light (and would z-fight in the
        engine). Each spur is now cut where its two sides cross the ribbon's
        edge, tucked SPUR_TUCK under it and 1 mm lower so the join is covered
        and nothing lies on anything; a spur that never leaves the ribbon is
        not built."""
        import bmesh
        flag = self.material("M_Souq_Flagstone", "flagstone")
        bm = bmesh.new()
        z = STREET_Z_CM / 100.0
        # the spiral as one strip, so its edges are continuous
        pts = [(x / 100.0, y / 100.0) for x, y in P["path"]]
        hw = STREET_HALF_WIDTH / 100.0
        left, right, edge = [], [], {1: [], -1: []}
        for i, (x, y) in enumerate(pts):
            x0, y0 = pts[max(0, i - 1)]; x1, y1 = pts[min(len(pts) - 1, i + 1)]
            dx, dy = x1 - x0, y1 - y0; dl = math.hypot(dx, dy) or 1.0; nx, ny = -dy / dl, dx / dl
            edge[1].append((x + nx * hw, y + ny * hw)); edge[-1].append((x - nx * hw, y - ny * hw))
            left.append(bm.verts.new((edge[1][-1][0], edge[1][-1][1], z))); right.append(bm.verts.new((edge[-1][-1][0], edge[-1][-1][1], z)))
        for i in range(1, len(pts)):
            bm.faces.new((left[i - 1], right[i - 1], right[i], left[i]))
        # the spurs
        self.spurs = dict(built=0, inside=0)
        for s in P["street"][PATH_SAMPLES - 1:]:
            (ax, ay), (bx, by) = s["a"], s["b"]; ax, ay, bx, by = ax / 100.0, ay / 100.0, bx / 100.0, by / 100.0
            dx, dy = bx - ax, by - ay; dl = math.hypot(dx, dy) or 1.0; ux, uy = dx / dl, dy / dl; nx, ny = -uy, ux; w = s["width"] / 200.0
            j = min(range(len(pts)), key=lambda k: (pts[k][0] - ax) ** 2 + (pts[k][1] - ay) ** 2)
            near = []
            for sgn in (1, -1):
                px, py = ax + nx * w * sgn, ay + ny * w * sgn
                s0 = _leaves_ribbon((px, py), (ux, uy), edge, j)
                near.append((px + ux * (s0 - SPUR_TUCK), py + uy * (s0 - SPUR_TUCK), s0))
            if min(n[2] for n in near) - SPUR_TUCK >= dl:
                self.spurs["inside"] += 1; continue     # the site sits on the street already
            zs = z - 0.001
            vs = [bm.verts.new((near[0][0], near[0][1], zs)), bm.verts.new((near[1][0], near[1][1], zs)),
                  bm.verts.new((bx - nx * w, by - ny * w, zs)), bm.verts.new((bx + nx * w, by + ny * w, zs))]
            bm.faces.new(vs); self.spurs["built"] += 1
        o = self._new(name, bm, [flag]); self.kinds[name] = o; return o

    def _face(self, bm, pts, mat, flip=False):
        vs = [bm.verts.new(p) for p in (reversed(pts) if flip else pts)]
        f = bm.faces.new(vs); f.material_index = mat
        return f

    def build_banner(self, name, i, tear):
        """The cloth hung in the arch, torn: a one-metre quad cut into
        TATTER strips a slit apart, each hem raised by banner_hem (the same
        numbers check() holds), with a torn point in the middle of each.
        Its front -Y like every kind, scaled to the banner's size per stall
        by its row. Wound so its normal is -Y: the first version faced the
        shutter."""
        import bmesh
        cloth = self.material("M_Souq_Cloth%d" % i, "cloth%d" % i)
        bm = bmesh.new()
        n = TATTER["strips"]; slit = TATTER["slit"] * 0.5; wrong = "banner_wound_in" in self.SABOTAGE
        if "banner_budget" in self.SABOTAGE:
            for gx in range(20):
                for gz in range(20):
                    x0, z0 = -0.5 + gx / 20.0, -0.5 + gz / 20.0
                    self._face(bm, [(x0, 0, z0), (x0 + 0.05, 0, z0), (x0 + 0.05, 0, z0 + 0.05), (x0, 0, z0 + 0.05)], 0, wrong)
        else:
            for k, cut in enumerate(banner_hem(i, tear)):
                x0 = -0.5 + k / float(n) + (slit if k else 0.0); x1 = -0.5 + (k + 1) / float(n) - (slit if k < n - 1 else 0.0)
                zb = -0.5 + cut
                self._face(bm, [(x0, 0, zb), ((x0 + x1) * 0.5, 0, zb - TATTER["tip"]), (x1, 0, zb), (x1, 0, 0.5), (x0, 0, 0.5)], 0, wrong)
        o = self._new(name, bm, [cloth]); self.kinds[name] = o; return o

    def build_awning(self, name, i):
        """Torn cloth off a stall's parapet: from the attach line (the row's
        origin) out AWNING out and down AWNING drop in nine columns, each
        with a ragged tongue hanging off its outer edge by awning_hem. A
        metre wide; its row scales only the width. Wound to face the street
        below it (out and down), which is the side anyone sees."""
        import bmesh
        cloth = self.material("M_Souq_Cloth%d" % i, "cloth%d" % i)
        bm = bmesh.new()
        n = AWNING["tongues"]; o, dr = AWNING["out"], AWNING["drop"]; wrong = "awning_wound_up" in self.SABOTAGE
        for k, t in enumerate(awning_hem(i)):
            x0, x1 = -0.5 + k / float(n), -0.5 + (k + 1) / float(n)
            self._face(bm, [(x0, 0, 0), (x1, 0, 0), (x1, -o, -dr), (x0, -o, -dr)], 0, wrong)
            if t > 0.01:
                g = 0.004
                self._face(bm, [(x0 + g, -o, -dr), (x0 + g, -o, -dr - t), ((x0 + x1) * 0.5, -o, -dr - t - AWNING["tip"]),
                                (x1 - g, -o, -dr - t), (x1 - g, -o, -dr)], 0, wrong)
        o_ = self._new(name, bm, [cloth]); self.kinds[name] = o_; return o_

    def build_brazier(self, name):
        """An iron bowl, r 0.20 at the foot to 0.30 at the rim, the rim at
        0.95 m, on three legs, an ember bed just under the rim."""
        import bmesh
        iron = self.material("M_Souq_Iron", "iron"); ember = self.material("M_Souq_Ember", "ember")
        bm = bmesh.new()
        from mathutils import Matrix
        segs = 16
        self._cyl(bm, 0, 0, 0.70, 0.20, 0.25, 0, segs=segs, r_top=0.30)
        top = [f for f in bm.faces if len(f.verts) == segs and abs(f.calc_center_median().z - 0.95) < 1e-6]
        for f in top: bm.faces.remove(f)                      # an open bowl...
        self._disc(bm, 0, 0, 0.92, 0.285, 1, segs=segs)      # ...filled with embers
        for k in range(3):                                    # three legs, splayed
            made = self._box(bm, 0.0, 0.0, 0.0, 0.035, 0.035, 0.74, 0)
            vs = list({v for f in made for v in f.verts})
            M = Matrix.Rotation(2.0 * math.pi * k / 3.0, 4, "Z") @ Matrix.Translation((0.24, 0.0, 0.0)) @ Matrix.Rotation(math.radians(-8.0), 4, "Y")
            bmesh.ops.transform(bm, matrix=M, verts=vs)
        o = self._new(name, bm, [iron, ember]); self.kinds[name] = o; return o

    def build_cresset(self, name):
        """A fire basket up a pole: a 7 cm iron pole 2.7 m tall on a foot
        plate, a six-bar basket r 0.22 round an ember bed at 2.75 m."""
        import bmesh
        iron = self.material("M_Souq_Iron", "iron"); ember = self.material("M_Souq_Ember", "ember")
        bm = bmesh.new()
        self._cyl(bm, 0, 0, 0.0, 0.25, 0.03, 0, segs=12)
        self._cyl(bm, 0, 0, 0.03, 0.035, 2.67, 0, segs=8)
        self._cyl(bm, 0, 0, 2.62, 0.22, 0.03, 0, segs=12)
        self._disc(bm, 0, 0, 2.75, 0.20, 1, segs=12)
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0
            self._box(bm, math.cos(a) * 0.21, math.sin(a) * 0.21, 2.62, 0.02, 0.02, 0.28, 0, yaw=math.degrees(a))
        o = self._new(name, bm, [iron, ember]); self.kinds[name] = o; return o

    def build_crate_broken(self, name, s, h):
        """The browser's crate, broken: its footprint exactly (four corner
        posts at the corners), the lid gone, two side boards missing, the
        brace snapped, one board lying across what is left."""
        import bmesh
        wood = self.material("M_Souq_Wood", "wood")
        bm = bmesh.new()
        e = 0.06
        self._box(bm, 0, 0, 0.0, s, s, 0.03, 0)                                        # the floor
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):             # the posts, two snapped short
            self._box(bm, sx * (s - e) * 0.5, sy * (s - e) * 0.5, 0.0, e, e, h if k % 2 == 0 else h * 0.62, 0)
        for z in (0.03, h * 0.40, h * 0.78):                                            # the back: three boards
            self._box(bm, 0, (s - 0.02) * 0.5, z, s - 2 * e, 0.02, 0.12, 0)
        self._box(bm, -(s - 0.02) * 0.5, 0, 0.03, 0.02, s - 2 * e, 0.12, 0)          # a side: one board left of three
        self._box(bm, 0, -(s - 0.02) * 0.5, 0.03, s - 2 * e, 0.02, 0.12, 0)          # the front: its bottom board
        self._slat(bm, (0.0, -(s - 0.02) * 0.5 - 0.012, h * 0.30), (s * 0.55, 0.02, e), 0, 35.0)   # the brace, snapped
        self._slat(bm, (0.02, 0.0, h * 0.62), (math.hypot(s, s) * 0.62, 0.12, 0.02), 0, 0.0)       # a board lying across
        bm.verts.ensure_lookup_table()
        from mathutils import Matrix
        last = list(bm.verts)[-8:]
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, h * 0.62)) @ Matrix.Rotation(math.radians(38.0), 4, "Z")
                            @ Matrix.Translation((0, 0, -h * 0.62)), verts=last)
        o = self._new(name, bm, [wood], uv_tile=TILE); self.kinds[name] = o; return o

    def build_puddle(self, name):
        """Standing water a metre across at scale 1, flat, facing up: a lobed
        outline (puddle_outline) and a rim the water thins away over, held as
        vertex colour "Wet" (alpha 1 in the water, 0 at its edge)."""
        import bmesh
        wet = self.material("M_Souq_Puddle", "puddle")
        bm = bmesh.new()
        alpha = bm.loops.layers.float_color.new("Wet")
        edge = puddle_outline(); n = len(edge)
        centre = bm.verts.new((0, 0, 0)); wetness = {centre: 1.0}
        rings = []
        for frac, w in PUDDLE["rings"]:
            ring = [bm.verts.new((x * frac, y * frac, 0.0)) for x, y in edge]
            wetness.update((v, w) for v in ring); rings.append(ring)
        faces = [(centre, rings[0][k], rings[0][(k + 1) % n]) for k in range(n)]
        for a, b in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n
                faces += [(a[k], b[k], b[j]), (a[k], b[j], a[j])]
        for vs in faces:
            f = bm.faces.new(vs); f.material_index = 0
            for l in f.loops:
                l[alpha] = (1.0, 1.0, 1.0, wetness[l.vert])
        o = self._new(name, bm, [wet]); self.kinds[name] = o; return o

    def wet_film(self, mat):
        """The puddle is water over the flagstones, not a slab on them: the
        shipped material lets the street show through it, by PUDDLE film in
        the water and nothing at all at its edge."""
        nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
        attr = nt.nodes.new("ShaderNodeVertexColor"); attr.layer_name = "Wet"
        m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = PUDDLE["film"]
        nt.links.new(attr.outputs["Alpha"], m.inputs[0]); nt.links.new(m.outputs[0], bsdf.inputs["Alpha"])
        bsdf.inputs["IOR"].default_value = 1.33          # water, not glass
        # wet stone at the rim, open water in the middle (PUDDLE turn)
        water = nt.nodes.new("ShaderNodeMapRange"); water.interpolation_type = "SMOOTHSTEP"
        water.inputs["From Min"].default_value, water.inputs["From Max"].default_value = PUDDLE["turn"]
        nt.links.new(attr.outputs["Alpha"], water.inputs["Value"])
        rough = nt.nodes.new("ShaderNodeMix"); rough.name = "DampRough"; rough.data_type = "FLOAT"
        pins = {i.identifier: i for i in rough.inputs}
        pins["A_Float"].default_value = PUDDLE["damp_rough"]
        nt.links.new(bsdf.inputs["Roughness"].links[0].from_socket, pins["B_Float"])
        nt.links.new(water.outputs["Result"], pins["Factor_Float"])
        nt.links.new(next(o for o in rough.outputs if o.identifier == "Result_Float"), bsdf.inputs["Roughness"])
        spec = nt.nodes.new("ShaderNodeMapRange")
        spec.inputs["To Min"].default_value, spec.inputs["To Max"].default_value = PUDDLE["damp_spec"], PUDDLE["spec"]
        nt.links.new(water.outputs["Result"], spec.inputs["Value"])
        nt.links.new(spec.outputs["Result"], bsdf.inputs["Specular IOR Level"])

    def build_kinds(self):
        P = self.P
        for name, m in P["meshes"].items():
            w, d, h = m["w"] / 100.0, m["d"] / 100.0, m["h"] / 100.0
            k = m["kind"]
            if k == "stall":       self.build_stall(name, w, d, h)
            elif k == "warehouse": self.build_warehouse(name, w, d, h, m["dome"])
            elif k == "wall":      self.build_wall(name, w, d, h)
            elif k == "minaret":   self.build_minaret(name, m["shaft"] / 100.0)
            elif k == "gate":      self.build_gate(name, w, d, h)
            elif k == "crate":     self.build_crate(name, w, h)
            elif k == "crate_broken": self.build_crate_broken(name, w, h)
            elif k == "barrel":    self.build_barrel(name, w, h)
            elif k == "ground":    self.build_ground(name, P["E"] / 100.0)
            elif k == "street":    self.build_street(name, P)
            elif k == "banner":    self.build_banner(name, m["colour"], m["tear"])
            elif k == "awning":    self.build_awning(name, m["colour"])
            elif k == "brazier":   self.build_brazier(name)
            elif k == "cresset":   self.build_cresset(name)
            elif k == "puddle":    self.build_puddle(name)
            elif k == "palm_trunk": self.build_palm_trunk(name, h)
            elif k == "palm_crown": self.build_palm_crown(name, m["variant"])
            else: raise KeyError(k)
        return self.kinds

    # ------------------------------------------------------------ placement
    def place(self):
        """Every instance as a linked duplicate of its kind, in metres."""
        bpy = self.bpy
        coll = bpy.data.collections.new("SouqAlDawar"); bpy.context.scene.collection.children.link(coll)
        rows = instances(self.P)
        for i, r in enumerate(rows):
            src = self.kinds[r["mesh"]]
            if r["mesh"] in ("SM_Souq_Ground", self.P["street_mesh"]):
                o = src; bpy.context.scene.collection.objects.unlink(o); coll.objects.link(o)
            else:
                o = bpy.data.objects.new("%s_%03d" % (r["mesh"], i), src.data); coll.objects.link(o)
                if r["mesh"] == "SM_Souq_Puddle":
                    o.visible_shadow = False    # water casts none; it would shade the stones seen through it
            o.location = (r["x"] / 100.0, r["y"] / 100.0, r["z"] / 100.0)
            o.rotation_euler = (0, 0, math.radians(r["yaw"])); o.scale = tuple(r["scale"])
            r["object"] = o.name; self.placed.append(o)
        # the kinds themselves stay at the origin, out of the way and hidden
        for name, o in self.kinds.items():
            if o.name not in coll.objects:
                o.hide_render = True; o.hide_viewport = True; o.location = (0, 0, -50.0)
        return rows

    # --------------------------------------------------------------- export
    def _gltf_wet(self):
        """For the glTF export only: its exporter writes a vertex alpha only
        when the material uses the vertex colour too, while the FBX one keeps
        a texture only when it is wired straight in. So the water's colour is
        multiplied by "Wet" (white, so nothing changes) and unwired after.
        Returns the undo."""
        mat = self.mats.get("M_Souq_Puddle")
        nt = mat.node_tree if mat else None
        attr = next((n for n in nt.nodes if n.type == "VERTEX_COLOR"), None) if nt else None
        if attr is None:
            return lambda: None
        bsdf = nt.nodes["Principled BSDF"]; src = bsdf.inputs["Base Color"].links[0].from_socket
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        pins = {i.identifier: i for i in mix.inputs}; pins["Factor_Float"].default_value = 1.0
        nt.links.new(src, pins["A_Color"]); nt.links.new(attr.outputs["Color"], pins["B_Color"])
        nt.links.new(next(o for o in mix.outputs if o.identifier == "Result_Color"), bsdf.inputs["Base Color"])

        def undo():
            nt.links.new(src, bsdf.inputs["Base Color"]); nt.nodes.remove(mix)
        return undo

    def _straight_roughness(self):
        """For the exports: the FBX and glTF keep a map only when it is wired
        straight in, so the water's roughness goes back to its texture while
        they are written (Unreal's M_Puddle makes the damp rim itself).
        Returns the undo."""
        mat = self.mats.get("M_Souq_Puddle")
        nt = mat.node_tree if mat else None
        mix = nt.nodes.get("DampRough") if nt else None
        if mix is None:
            return lambda: None
        bsdf = nt.nodes["Principled BSDF"]
        tex = next(i for i in mix.inputs if i.identifier == "B_Float").links[0].from_socket
        out = next(o for o in mix.outputs if o.identifier == "Result_Float")
        nt.links.new(tex, bsdf.inputs["Roughness"])

        def undo():
            nt.links.new(out, bsdf.inputs["Roughness"])
        return undo

    def export_kind(self, name):
        """One kind's FBX, at the origin. Returns its path."""
        bpy = self.bpy
        o = self.kinds[name]
        o.hide_viewport = False; o.hide_render = False; loc = tuple(o.location); o.location = (0, 0, 0)
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        path = os.path.join(self.models, name + ".fbx")
        # Centimetres and the Z-up-to-Y-up change baked into the vertex
        # data, FBX scale 1.0: a file every importer reads the same. The
        # hero and the clips keep FBX_SCALE_UNITS (metres, scale 100) on
        # a shared skeleton, and a rigged mesh cannot bake its transform;
        # a static one can, and then nothing depends on how an importer
        # treats UnitScaleFactor. The read-back below holds it to that.
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                                 apply_scale_options="FBX_SCALE_NONE", bake_space_transform=True, mesh_smooth_type="FACE",
                                 use_mesh_modifiers=True, path_mode="RELATIVE", embed_textures=False, bake_anim=False)
        o.location = loc
        if name not in ("SM_Souq_Ground", self.P["street_mesh"]):
            o.hide_viewport = True; o.hide_render = True
        return path

    def export(self):
        bpy = self.bpy
        written = {}
        rewire = self._straight_roughness()
        for name in self.kinds:
            written[name] = os.path.getsize(self.export_kind(name))
        # one of them read back: the minaret comes in at its own height
        # and vertex count, or the export is not what it says
        before = set(bpy.data.objects); tall = self.P["meshes"]["SM_Souq_Minaret"]
        bpy.ops.import_scene.fbx(filepath=os.path.join(self.models, "SM_Souq_Minaret.fbx"))
        back = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        assert len(back) == 1, "the minaret's FBX read back as %d meshes" % len(back)
        zs = [(back[0].matrix_world @ v.co).z for v in back[0].data.vertices]
        got_h, got_n = max(zs) - min(zs), len(back[0].data.vertices)
        want_n = len(self.kinds["SM_Souq_Minaret"].data.vertices)
        for o in back: bpy.data.objects.remove(o, do_unlink=True)
        assert abs(got_h - tall["h"] / 100.0) < 0.01, "the minaret's FBX reads back %.2f m tall, not %.2f" % (got_h, tall["h"] / 100.0)
        assert got_n == want_n, "the minaret's FBX reads back with %d vertices, not %d" % (got_n, want_n)
        self.fbx_readback = dict(height_m=got_h, verts=got_n)
        # the whole district, placed, as one glTF
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.placed: o.select_set(True)
        gltf = os.path.join(self.models, "SouqAlDawar.gltf")
        unwire = self._gltf_wet()
        bpy.ops.export_scene.gltf(filepath=gltf, export_format="GLTF_SEPARATE", use_selection=True, export_yup=True,
                                  export_apply=False, export_keep_originals=True)
        unwire()
        rewire()
        written["SouqAlDawar.gltf"] = os.path.getsize(gltf)
        # the manifest
        rows = instances(self.P)
        man = dict(stage=self.P["stage"]["Name"], level=LEVEL_NAME, extent_cm=self.P["E"], phase=self.P["phase"],
                   units="centimetres, Z up, origin at the district's middle; yaw in degrees about Z; the mesh's front is its local -Y",
                   meshes={k: dict(kind=m["kind"], w_cm=m["w"], d_cm=m["d"], h_cm=m["h"], fbx="SM_%s.fbx" % k[3:] if not k.startswith("SM_") else k + ".fbx")
                           for k, m in self.P["meshes"].items()},
                   instances=[{k: v for k, v in r.items() if k != "object"} for r in rows],
                   actors=self.P["actors"],
                   # the night (Unreal-only): the tables, and every light the editor spawns (spawn_night)
                   night=dict(NIGHT=NIGHT, MOON=MOON, moon_blender_w_m2=moon_blender(), moon_ue_lux=moon_ue(),
                              fires=[p for p in self.P["props"] if p["kind"] in FIRE_KINDS], door_fires=self.P["door_fires"],
                              lanterns=self.P["lanterns"]))
        with open(os.path.join(self.models, "SouqAlDawar_placement.json"), "w", encoding="utf-8") as fh:
            json.dump(man, fh, indent=1)
        return written, gltf

    def verify_gltf(self, gltf):
        j = json.load(open(gltf))
        base = os.path.dirname(gltf)
        missing = [i.get("uri") for i in j.get("images", []) if "uri" not in i or not os.path.exists(os.path.join(base, i["uri"]))]
        assert not missing, "the glTF points at textures that are not there: %s" % missing[:4]
        acc = j["accessors"]
        tris = sum(acc[p["indices"]]["count"] // 3 for m in j["meshes"] for p in m["primitives"] if "indices" in p)
        nodes = [n for n in j["nodes"] if "mesh" in n]
        ys = [acc[p["attributes"]["POSITION"]]["max"][1] for m in j["meshes"] for p in m["primitives"]]
        return dict(meshes=len(j["meshes"]), nodes=len(nodes), tris=tris, images=len(j.get("images", [])), tallest_m=max(ys))

    BUILDINGS = ("stall", "warehouse", "wall", "minaret", "gate")
    MASONRY = ("M_Souq_Mud", "M_Souq_Plaster", "M_Souq_MudBrick", "M_Souq_GateWall")

    def check_meshes(self):
        """What a mesh has to be to leave: UVs, a material, a footprint that
        is its plot's, a triangle count under budget, no loose geometry --
        and since 2026-09-28 (the night): 24, every building stands in its
        damp plinth; 25, cloth faces its street."""
        import bmesh
        budget = {"ground": 400, "street": 2000, "stall": 6000, "warehouse": 6000, "wall": 1500, "minaret": 4000, "banner": 32,
                  "gate": 200, "crate": 400, "barrel": 600, "awning": 64, "brazier": 600, "cresset": 400, "crate_broken": 500,
                  "puddle": 260, "palm_trunk": 600, "palm_crown": 2400}
        report = {}
        for name, m in self.P["meshes"].items():
            o = self.kinds[name]; me = o.data
            assert me.uv_layers, "%s has no UVs" % name
            assert me.materials, "%s has no material" % name
            tris = sum(len(p.vertices) - 2 for p in me.polygons)
            assert tris <= budget[m["kind"]], "%s is %d tris, over its %d budget" % (name, tris, budget[m["kind"]])
            xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
            w, d, h = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
            if m["kind"] not in ("ground", "street"):
                tol = 0.20 if m["kind"] in ("stall", "warehouse") else 0.12
                assert abs(w - m["w"] / 100.0) <= tol + 0.35 * (m["kind"] == "stall"), "%s is %.2f m wide, its plot %.2f" % (name, w, m["w"] / 100.0)
                assert h >= m["h"] / 100.0 - 0.01, "%s is %.2f m tall, its plot %.2f" % (name, h, m["h"] / 100.0)
            loose = sum(1 for v in me.vertices if not any(v.index in p.vertices for p in me.polygons))
            assert loose == 0, "%s has %d loose vertices" % (name, loose)
            mats = [mm.name.split(".")[0].replace("_procedural", "") for mm in me.materials]
            if m["kind"] in self.BUILDINGS:
                report_plinth = self._plinth_cover(name, me, mats)
            else:
                report_plinth = None
            if m["kind"] == "puddle":
                wet = [0.0] * len(me.loops)
                if "Wet" in me.color_attributes:
                    wet = [d.color[3] for d in me.color_attributes["Wet"].data]
                sides = {}
                for p in me.polygons:
                    for e in p.edge_keys:
                        sides[e] = sides.get(e, 0) + 1
                rim = {v for e, c in sides.items() if c == 1 for v in e}
                hard = max([wet[i] for i, l in enumerate(me.loops) if l.vertex_index in rim], default=1.0)
                assert hard <= 0.01 and max(wet) >= 0.99, "%s: a puddle's edge is hard (%.2f wet at the rim)" % (name, hard)
            if m["kind"] in ("banner", "awning"):
                want = (0.0, -1.0, 0.0) if m["kind"] == "banner" else (0.0, -0.7071, -0.7071)
                bad = sum(1 for p in me.polygons if p.normal.dot(want) <= 0.0)
                assert bad == 0, "%s: %d of its faces are wound away from the street (a one-sided engine material culls them)" % (name, bad)
            report[name] = dict(tris=tris, w=round(w, 2), d=round(d, 2), h=round(h, 2))
            if report_plinth is not None:
                report[name]["plinth"] = round(report_plinth, 3)
        return report

    def _plinth_cover(self, name, me, mats):
        """24: M_Souq_Damp faces exist, every one of them under PLINTH h + 1
        cm, and they front at least 90 % of the masonry that meets the
        ground: points along the foot of every masonry wall face, 20 cm up,
        each covered if a damp face with the same facing lies within 3 cm
        outside it and spans it."""
        from mathutils import Vector
        di = [i for i, n in enumerate(mats) if n == "M_Souq_Damp"]
        mi = [i for i, n in enumerate(mats) if n in self.MASONRY]
        damp = [p for p in me.polygons if p.material_index in di]
        assert damp, "%s stands in no damp plinth" % name
        top = max(me.vertices[v].co.z for p in damp for v in p.vertices)
        assert top <= PLINTH["h"] + 0.01, "%s's damp band reaches %.2f m, over the plinth's %.2f" % (name, top, PLINTH["h"])
        walls = [p for p in me.polygons if p.material_index in mi and abs(p.normal.z) < 0.2
                 and min(me.vertices[v].co.z for v in p.vertices) < 0.05]
        dfaces = []
        for p in damp:
            if abs(p.normal.z) > 0.2: continue
            vs = [me.vertices[v].co for v in p.vertices]; n = p.normal.copy()
            t = Vector((-n.y, n.x, 0.0)).normalized()
            us = [v.dot(t) for v in vs]
            dfaces.append((n, vs[0].dot(n), min(us), max(us), t))
        total = covered = 0
        for p in walls:
            vs = [me.vertices[v].co for v in p.vertices]
            foot = [v for v in vs if v.z < 0.05]
            if len(foot) < 2: continue
            a, b = min(foot, key=lambda v: v.x + v.y * 1e-3), max(foot, key=lambda v: v.x + v.y * 1e-3)
            for k in range(10):
                q = a.lerp(b, (k + 0.5) / 10.0); q = Vector((q.x, q.y, 0.2))
                total += 1
                for n, off, u0, u1, t in dfaces:
                    if n.dot(p.normal) > 0.99 and -0.005 <= q.dot(n) - off + PLINTH["proud"] <= 0.03 and u0 - 1e-4 <= q.dot(t) <= u1 + 1e-4:
                        covered += 1; break
        share = covered / float(max(1, total))
        assert share >= 0.90, "%s's damp plinth fronts %.0f %% of its masonry's foot, not 90 %%" % (name, share * 100.0)
        return share

    # -------------------------------------------------------------- renders
    def sun(self):
        """The moon: build_levels' Souq rig's direction, 24 degrees up from
        where he walks in (the West door), down the length of the market.
        2026-09-26 (the dark) it was a dim ashen overcast (energy 1.6,
        (0.74, 0.80, 0.90), a 12-degree disc, sky #4a545c x 0.35); since
        2026-09-28 it is MOON: a little dimmer (1.2), and hard -- the moon's
        own 0.55-degree disc, so a cast shadow is a shape the cel cut draws
        clean, not a smear it cuts into a wobbly band -- under a darker sky
        (x 0.25: moon to shade about 10:1); a cold navy moon and slate sky
        (B/R 1.60, #3a4656) until 2026-11-19, the palette's mauve moon and
        its plum sky (#62384b, the sky_horizon at the slate's luminance)
        since. The warm light is the fires' (lights()). The open world's
        own moon is build_world.py's WORLD_RIG."""
        bpy = self.bpy
        from mathutils import Vector
        light = bpy.data.lights.new("Moon", type="SUN"); light.energy = MOON["energy"]; light.color = MOON["colour"]
        light.angle = math.radians(MOON["angle"])
        o = bpy.data.objects.new("Moon", light); bpy.context.scene.collection.objects.link(o)
        wx, wy = self.P["doors"].get("West", (-1.0, 0.0)); az = math.atan2(wy, wx)
        el = math.radians(NIGHT["moon_pitch"])
        d = Vector((-math.cos(az) * math.cos(el), -math.sin(az) * math.cos(el), -math.sin(el)))   # the light travels from the door inward
        o.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
        world = bpy.data.worlds.new("Souq"); bpy.context.scene.world = world; world.use_nodes = True
        bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = _lin(_hex(MOON["sky"])); bg.inputs[1].default_value = MOON["sky_strength"]
        return o

    def lights(self):
        """The night's lights, from the plan -- the same rows the editor
        spawns (spawn_night), so the renders and the engine cannot disagree
        about where a light is: a point light per fire at its height, its
        colour the blackbody at NIGHT temp_k and its power its watts; a spot
        per lit lantern out of its arch, the browser's lantern colour. Each
        carries night_fire = 1 so a preview can put it in a light group.
        No smoke here: the world spec's Principled Volume column (density
        0.25 x noise round the fire) rendered as a solid glowing ellipsoid
        over each cresset, and still read as a blob at 0.08 with soft edges
        (the fast build, 2026-09-28), so, as that spec's own fallback says,
        smoke is the engine's only (spawn_night's LocalFogVolume)."""
        bpy = self.bpy
        from mathutils import Vector
        P = self.P
        coll = bpy.data.collections.new("Night"); bpy.context.scene.collection.children.link(coll)
        fires = [p for p in P["props"] if p["kind"] in FIRE_KINDS] + P["door_fires"]
        made = []
        for i, f in enumerate(fires):
            L = bpy.data.lights.new("Fire_%02d" % i, "POINT"); L.energy = f["watts"]; L.shadow_soft_size = 0.15
            L.color = (1.0, 1.0, 1.0); L.use_temperature = True; L.temperature = f["temp"]
            o = bpy.data.objects.new("Fire_%02d" % i, L); o.location = (f["x"] / 100.0, f["y"] / 100.0, f["z"] / 100.0 + f["h"])
            o["night_fire"] = 1; coll.objects.link(o); made.append(o)
        lan = _lin(_hex(NIGHT["lantern_hex"]))[:3]
        for i, l in enumerate(P["lanterns"]):
            L = bpy.data.lights.new("Lantern_%02d" % i, "SPOT"); L.energy = l["watts"]; L.color = lan
            L.spot_size = math.radians(2.0 * l["cone"]); L.spot_blend = 0.4; L.shadow_soft_size = 0.05
            o = bpy.data.objects.new("Lantern_%02d" % i, L); o.location = (l["x"] / 100.0, l["y"] / 100.0, l["z"] / 100.0)
            ya, pa = math.radians(l["yaw"]), math.radians(l["pitch"])
            aim = Vector((math.sin(ya) * math.cos(pa), -math.cos(ya) * math.cos(pa), math.sin(pa)))
            o.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
            o["night_fire"] = 1; coll.objects.link(o); made.append(o)
        self.night_lights = dict(lights=len(made))
        return made

    def render(self, name, cam_loc, look_at, lens=35, res=(1600, 900), samples=None):
        bpy = self.bpy
        from mathutils import Vector
        cam_name = "Cam_" + os.path.splitext(name)[0]          # previews address a camera by its render's name
        cam_data = bpy.data.cameras.new(cam_name); cam_data.lens = lens; cam_data.clip_end = 2000.0
        cam = bpy.data.objects.new(cam_name, cam_data); cam.location = cam_loc
        cam.rotation_euler = (Vector(look_at) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
        sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
        sc.cycles.samples = samples or (16 if self.fast else 48); sc.cycles.use_denoising = True
        sc.render.resolution_x, sc.render.resolution_y = res; sc.render.image_settings.file_format = "PNG"
        # As build_saud.render: Khronos PBR Neutral keeps the game's sRGB
        # colours as themselves and rolls highlights off instead of clipping
        try: sc.view_settings.view_transform = "Khronos PBR Neutral"
        except TypeError: sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.render.filepath = os.path.join(self.renders, name); bpy.ops.render.render(write_still=True)
        return sc.render.filepath           # the camera stays: the .blend is opened and rendered from

    def cameras(self):
        """Where each render looks from and at (metres): the three places
        and the fight."""
        P = self.P; E = P["E"] / 100.0
        out = {"souq-overview.png": ((E * 0.9, -E * 1.1, E * 0.75), (0, 0, 0), 28)}
        s = next(s for s in P["sites"] if s["kind"] == "wave" and s["i"] == 1)
        nx, ny = nearest_on_path(P["path"], s["x"], s["y"]); ax, ay = spiral(min(1.0, s["t"] + 0.03), E * 100, P["phase"])
        out["souq-street.png"] = ((nx / 100.0, ny / 100.0, 1.65), (ax / 100.0, ay / 100.0, 1.4), 26)
        if P["gate"]:
            g = P["gate"]; a = math.radians(g["yaw"])
            out["souq-gate.png"] = ((g["x"] / 100.0 + math.sin(a) * 7.5 + math.cos(a) * 3.0, g["y"] / 100.0 - math.cos(a) * 7.5 + math.sin(a) * 3.0, 1.6),
                                    (g["x"] / 100.0, g["y"] / 100.0, 1.4), 32)
        cx, cy = s["x"] / 100.0, s["y"] / 100.0
        bx, by = spiral(min(1.0, s["t"] + 0.01), P["E"], P["phase"]); dx, dy = bx / 100.0 - cx, by / 100.0 - cy
        dl = math.hypot(dx, dy) or 1.0; fx, fy = dx / dl, dy / dl; lx, ly = -fy, fx
        out["souq-fight.png"] = ((cx - fx * 2.2 + lx * 4.8, cy - fy * 2.2 + ly * 4.8, 1.7), (cx, cy, 1.15), 40)
        return out

    def renders_of_the_place(self):
        out = []
        for name, (loc, at, lens) in self.cameras().items():
            if name != "souq-fight.png":
                out.append(self.render(name, loc, at, lens=lens))
        return out

    # ---------------------------------------------------------------- scene
    def scene(self, fighters_dir, blend_out, render_name="souq-fight.png"):
        """The fight at wave 2: Saud and the wave's men, posed through their
        control rigs, in the built souq."""
        bpy = self.bpy
        from mathutils import Vector
        import build_saud as legacy, rig_full_ik as CR
        P = self.P
        site = next(s for s in P["sites"] if s["kind"] == "wave" and s["i"] == 1)
        cx, cy = site["x"] / 100.0, site["y"] / 100.0
        ax, ay = spiral(min(1.0, site["t"] + 0.01), P["E"], P["phase"]); dx, dy = ax / 100.0 - cx, ay / 100.0 - cy
        dl = math.hypot(dx, dy) or 1.0; fx, fy = dx / dl, dy / dl; lx, ly = -fy, fx
        # The browser's own formation, index.html:3597 and :3998-3999: enemy
        # j stands at his own reach * 0.70 plus a lane of (j >> 1) * 30 px from
        # Saud, in front of him for even j and behind for odd, in browser
        # pixels taken to centimetres by PX. Saud is at the wave. Nothing
        # here is chosen.
        from hero import roster
        men = [("Saud", (0.0, 0.0))]
        for j, kind in enumerate(site["fighters"]):
            d = (roster.spec(kind.lower())["reach"] * 0.70 + (j >> 1) * 30.0) * PX / 100.0
            men.append((kind, (d if j % 2 == 0 else -d, 0.0)))
        rigs = []
        for i, (kind, (fwd, side)) in enumerate(men):
            blend = os.path.join(fighters_dir, "%s.blend" % kind)
            assert os.path.exists(blend), "no %s -- run build_fighters.py first" % blend
            with bpy.data.libraries.load(blend, link=False) as (src, dst):
                dst.objects = list(src.objects)
            objs = [o for o in dst.objects if o is not None]
            rig = next(o for o in objs if o.type == "ARMATURE"); mesh = next(o for o in objs if o.type == "MESH" and o.parent == rig)
            for o in objs:
                if o.name.startswith("WGT_"):
                    wc = bpy.data.collections.get("WGT") or bpy.data.collections.new("WGT")
                    if wc.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(wc); wc.hide_viewport = True; wc.hide_render = True
                    if o.name not in wc.objects: wc.objects.link(o)
                elif o in (rig, mesh):
                    bpy.context.scene.collection.objects.link(o)
            rig.name = "%s_%d_Rig" % (kind, i); mesh.name = "%s_%d" % (kind, i)
            x, y = cx + fx * fwd + lx * side, cy + fy * fwd + ly * side
            # every man squares up to Saud; Saud squares up to the first of them
            f0 = men[1][1][0]
            face_x, face_y = (cx + fx * f0, cy + fy * f0) if kind == "Saud" else (cx, cy)
            rig.location = (x, y, STREET_Z_CM / 100.0); rig.rotation_euler = (0, 0, math.radians(facing(x, y, face_x, face_y)))
            bpy.context.view_layer.update()
            CR.stance(rig, legacy.guard_for(kind), mesh)
            for s in ("l", "r"):
                CR.set_prop(rig, "CTRL_hand_%s" % s, "fist", 1.0)
            rigs.append((kind, rig, mesh))
        # everyone looks at the man in front of him
        heads = {r.name: (r.matrix_world @ r.pose.bones["head"].matrix).translation.copy() for _, r, _ in rigs}
        for kind, rig, mesh in rigs:
            other = next(r for k, r, _ in rigs if (k == "Saud") != (kind == "Saud"))
            # Saud looks at the man's sternum (his head joint less 0.30 m, about
            # 11 degrees down at 1.5 m), not his head: look = 1 at the head
            # levelled his gaze and undid the guard's chin tuck (the stance, 2026-09-28)
            CR.set_world_translation(rig, "CTRL_look", heads[other.name] - Vector((0.0, 0.0, 0.30)) if kind == "Saud" else heads[other.name])
            CR.set_prop(rig, "CTRL_head", "look", 1.0)
        # every man stands ON the street: his lowest evaluated vertex at the
        # flagstones, not in them
        dg = bpy.context.evaluated_depsgraph_get()
        for kind, rig, mesh in rigs:
            ev = mesh.evaluated_get(dg)
            low = min((mesh.matrix_world @ v.co).z for v in ev.data.vertices)
            assert low >= STREET_Z_CM / 100.0 - 0.001, "%s stands %.0f mm into the street" % (kind, (STREET_Z_CM / 100.0 - low) * 1000)
        cam = (cx - fx * 2.2 + lx * 4.8, cy - fy * 2.2 + ly * 4.8, 1.7)
        out = self.render(render_name, cam, (cx, cy, 1.15), lens=40, res=(1600, 900), samples=24 if self.fast else 96)
        os.makedirs(os.path.dirname(blend_out), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend_out)     # after the render, so the camera it framed is in the file
        return out, blend_out


# =================================================================== editor
def import_meshes(names):
    """Inside the editor: every kind's FBX into MESH_DIR, once, and the
    assets back by name. The open world furnishes its souq with the same."""
    import unreal  # noqa: E402  (only importable inside the editor)
    models = os.path.join(PROJECT, "Content", "Models", "Souq")
    tasks = []
    for name in names:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(models, name + ".fbx"); t.destination_path = MESH_DIR
        t.automated = True; t.save = True; t.replace_existing = True
        ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = True; ui.import_textures = True
        ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        ui.static_mesh_import_data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        t.options = ui; tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    # every texture set as its data was written and every slot on its
    # M_Surface instance: the FBX importer's own materials read data maps
    # as sRGB colour (Tools/look/surfaces.py, 2026-10-03)
    sys.path.insert(0, LOOK_DIR)
    import surfaces  # noqa: E402
    surfaces.build()
    return {name: unreal.load_asset("%s/%s" % (MESH_DIR, name)) for name in names}


NO_COLLISION = ("Wet", "Cloth", "Canopy")      # a puddle is walked through, an awning and a palm's crown hang overhead


def spawn_night(spawn, fires, lanterns, ox=0.0, oy=0.0, rig=None, folder="Night"):
    """Inside the editor: the night's lights from the plan's own rows, the
    same rows lights() puts in the Blender renders -- a PointLight per fire
    in candela (each row's cd, sized against WORLD_RIG's moon), 1800 K, its
    attenuation three pools out, shadowed, lighting the fog; a
    LocalFogVolume (UE 5.3+) column of smoke over it; an unshadowed
    SpotLight per lit lantern out of its arch, in the browser's lantern
    colour. Every light Movable (nothing here is ever baked, and the game
    switches the fires' shadows: USaudLightSubsystem), drawn only as far as
    LIGHT_CULL says; a shadowed fire tagged LIGHT_CULL["tag"]. `spawn` is
    the caller's (it names its Rotator arguments).
    Returns (lights, smoke volumes). Read-reviewed, not run: no engine has
    opened this project, and the property names are UE 5.4's as documented."""
    import unreal  # noqa: E402  (only importable inside the editor)
    lights = volumes = 0
    for i, f in enumerate(fires):
        x, y, z = ox + f["x"], oy + f["y"], f["z"] + f["h"] * 100.0
        a = spawn(unreal.PointLight, "Fire_%02d_%s" % (i, f["kind"]), x, y, z, folder=folder)
        c = a.get_component_by_class(unreal.PointLightComponent)
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        c.set_intensity(f["cd"])
        c.set_editor_property("use_temperature", True); c.set_editor_property("temperature", f["temp"])
        c.set_attenuation_radius(f["pool"] * 3.0 * 100.0)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        far = draw_distance_cm(f["pool"])
        c.set_editor_property("max_draw_distance", far)
        c.set_editor_property("max_distance_fade_range", far * LIGHT_CULL["fade"])
        c.set_cast_shadows(bool(f["shadow"]))
        if f["shadow"]:
            a.set_editor_property("tags", [unreal.Name(LIGHT_CULL["tag"])])
        c.set_editor_property("volumetric_scattering_intensity", 3.0)
        c.set_editor_property("source_radius", 15.0)
        lights += 1
        sm = f.get("smoke")
        if sm and hasattr(unreal, "LocalFogVolume"):
            v = spawn(unreal.LocalFogVolume, "Smoke_%02d" % i, x, y, z + sm["h_m"] * 50.0, folder=folder)
            v.set_actor_scale3d(unreal.Vector(sm["r_m"], sm["r_m"], sm["h_m"] * 0.5))    # a unit sphere of 1 m radius, scaled
            vc = v.get_component_by_class(unreal.LocalFogVolumeComponent)
            vc.set_editor_property("radial_fog_extinction", sm["extinction"])
            vc.set_editor_property("fog_albedo", unreal.LinearColor(0.25, 0.23, 0.22, 1.0))
            vc.set_editor_property("fog_phase_g", 0.6)
            volumes += 1
    col = _lin(_hex(NIGHT["lantern_hex"]))
    for i, l in enumerate(lanterns):
        a = spawn(unreal.SpotLight, "Lantern_%02d" % i, ox + l["x"], oy + l["y"], l["z"], folder=folder)
        # UE's light shines along the actor's X: yaw so X is the arch's front (the stall's local -Y)
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=l["pitch"], yaw=l["yaw"] - 90.0), False)
        c = a.get_component_by_class(unreal.SpotLightComponent)
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        c.set_intensity(l["cd"])
        c.set_light_color(unreal.LinearColor(col[0], col[1], col[2], 1.0))
        c.set_inner_cone_angle(30.0); c.set_outer_cone_angle(l["cone"])
        c.set_attenuation_radius(NIGHT["lantern"]["pool_m"] * 3.0 * 100.0)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        far = draw_distance_cm(NIGHT["lantern"]["pool_m"])
        c.set_editor_property("max_draw_distance", far)
        c.set_editor_property("max_distance_fade_range", far * LIGHT_CULL["fade"])
        c.set_cast_shadows(False)
        lights += 1
    return lights, volumes


def build_in_editor(P):
    """Inside the editor: the meshes go into L_SouqAlDawar, the level
    Tools/levels/build_levels.py made for this stage. Its Ground cube goes
    and the built ground and street stand where it stood; its AbilityGate
    keeps its class, its rows and its trigger and carries the gate wall
    instead of a cube; every other actor -- the directors, the exits, the
    player start, the lights, the fog, the post volume -- is left exactly
    as that script placed it. check() has already proved this plan puts the
    waves, the gate and the doors where that level has them, so nothing is
    spawned twice and nothing moves."""
    import unreal  # noqa: E402  (only importable inside the editor)
    # the subsystems: EditorLevelLibrary is deprecated since 5.0 and the
    # other level scripts' calls to it are theirs to change, not this one's
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    EAL = unreal.EditorAssetLibrary
    mesh = import_meshes(P["meshes"])
    # --- the level build_levels.py made, as it left it
    path = "%s/%s" % (MAPS_DIR, LEVEL_NAME)
    assert EAL.does_asset_exist(path), "%s is not built: run Tools/levels/build_levels.py in the editor first" % path
    unreal.log("Furnishing %s" % path); LES.load_level(path)
    have = EAS.get_all_level_actors()
    ground = next((a for a in have if a.get_actor_label() == "Ground"), None)
    if ground is not None:
        EAS.destroy_actor(ground)          # the engine cube; the sand disc and the street replace it
    # unreal.Rotator's positional order is (roll, pitch, yaw); named, so a
    # yaw cannot land in the pitch
    def spawn(cls, name, x, y, z, yaw=0.0, folder="World"):
        a = EAS.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.set_actor_label(name); a.set_folder_path("%s/%s" % (FOLDER, folder)); return a
    for i, r in enumerate(instances(P)):
        if r["slot"] == "Gates":
            continue                        # the AbilityGate below carries the wall
        a = spawn(unreal.StaticMeshActor, "%s_%03d" % (r["mesh"], i), r["x"], r["y"], r["z"], r["yaw"], folder=r["slot"])
        c = a.get_component_by_class(unreal.StaticMeshComponent); c.set_static_mesh(mesh[r["mesh"]])
        a.set_actor_scale3d(unreal.Vector(*r["scale"])); a.set_mobility(unreal.ComponentMobility.STATIC)
        if r["slot"] in ("Street", "Ground"): c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        if r["slot"] in NO_COLLISION: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if P["gate"]:
        g = P["gate"]
        gate = next((a for a in have if isinstance(a, unreal.AbilityGate)), None)
        assert gate is not None, "%s has no AbilityGate for the wall to stand on" % path
        gate.set_actor_location(unreal.Vector(g["x"], g["y"], 0.0), False, False)   # the wall's origin is its foot, the cube's was its centre
        gate.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=g["yaw"]), False)
        gate.set_actor_scale3d(unreal.Vector(*g["scale"]))
        gate.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(mesh["SM_Souq_GateWall"])
        # the portal rides on the wall; the wall's origin is its foot, the
        # portal's the box's middle (build_gates)
        GATES.attach_gate(gate, g["type"], GATES.import_meshes(), foot=True)
    if not LES.save_current_level():
        unreal.log_error("Could not save %s" % path)


# ============================================================ the open world
def world_plan():
    """The souq as the open world has it: Tools/levels/build_world.py's own
    plan of this district -- its doors at the bearings its neighbours fix --
    checked by that script, which runs this file's check() on it too."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_world", os.path.join(LEVELS, "build_world.py"))
    W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
    stages, world = W.load(); WP = W.plan(stages, world); W.check(WP)
    return next(d for d in WP["districts"].values() if d["stage"]["Name"] == STAGE_NAME)["souq"]


def build_world_street(out=None):
    """Blender: the one mesh the open world's souq does not share with the
    level -- its street, whose spurs run out to the world's doors -- built
    exactly as the level's is, exported and read back. Every other mesh the
    world places is the level's own, already in Content/Models/Souq."""
    P = world_plan()
    S = Souq(P, out=out, fast=True)
    name = P["street_mesh"]
    o = S.build_street(name, P)
    path = S.export_kind(name)
    bpy = S.bpy
    want_n = len(o.data.vertices)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    back = [b for b in bpy.data.objects if b not in before and b.type == "MESH"]
    assert len(back) == 1, "%s read back as %d meshes" % (name, len(back))
    xs = [(back[0].matrix_world @ v.co).x for v in back[0].data.vertices]
    ys = [(back[0].matrix_world @ v.co).y for v in back[0].data.vertices]
    got_n = len(back[0].data.vertices)
    assert got_n == want_n, "%s reads back with %d vertices, not %d" % (name, got_n, want_n)
    reach = max(max(abs(v) for v in xs), max(abs(v) for v in ys))
    assert reach <= P["E"] / 100.0, "%s reaches %.1f m, past the district's %.1f" % (name, reach, P["E"] / 100.0)
    print("%s: %d spurs built (%d already on the street), %d vertices, read back whole, %.2f MB"
          % (os.path.basename(path), S.spurs["built"], S.spurs["inside"], got_n, os.path.getsize(path) / 1e6))


# ===================================================================== main
def main():
    a = sys.argv[1:]
    if "--world" in a:
        build_world_street(os.path.abspath(a[a.index("--out") + 1]) if "--out" in a else None)
        return
    if "--bite-meshes" in a:
        sys.exit(0 if bite_meshes() else 1)
    P = plan()
    if "--bite" in a:
        sys.exit(0 if bite() else 1)
    check(P)
    if "--check" in a:
        return
    describe(P)
    if "--describe" in a:
        return
    out = os.path.abspath(a[a.index("--out") + 1]) if "--out" in a else None
    draw(P, os.path.join(out or DOCS, "souq-map.png"))
    try:
        import unreal  # noqa: F401
        in_editor = True
    except ImportError:
        in_editor = False
    if in_editor:
        build_in_editor(P); return
    t0 = time.time()
    def stamp(msg): print("%6.1fs  %s" % (time.time() - t0, msg))
    S = Souq(P, out=out, fast="--fast" in a)
    S.build_kinds(); stamp("built %d mesh kinds" % len(S.kinds))
    S.bake_tiles(); stamp("baked %d materials to tiles" % len(S.mats))
    fl = S.check_bake(); stamp("the bake holds the ink floor %.3f: darkest texels %s" % (WEATHER["lo"], ", ".join(
        "%s %.3f" % (k.replace("M_Souq_", ""), v) for k, v in sorted(fl.items()))))
    rep = S.check_meshes(); stamp("checked the meshes: " + ", ".join("%s %d" % (k.replace("SM_Souq_", ""), v["tris"]) for k, v in rep.items()))
    S.place(); stamp("placed %d instances" % len(S.placed))
    S.sun()
    S.lights()
    stamp("the night: the moon and %d lights (smoke is the engine's)" % S.night_lights["lights"])
    written, gltf = S.export(); stamp("exported %d files, %.1f MB" % (len(written), sum(written.values()) / 1e6))
    rt = S.verify_gltf(gltf); stamp("glTF read back: %d meshes, %d nodes, %d tris, %d images, tallest %.1f m" % (
        rt["meshes"], rt["nodes"], rt["tris"], rt["images"], rt["tallest_m"]))
    assert rt["nodes"] == len(S.placed), "the glTF has %d nodes for %d placed objects" % (rt["nodes"], len(S.placed))
    assert rt["meshes"] == len({o.data.name for o in S.placed}), "the glTF has %d meshes for %d kinds placed" % (rt["meshes"], len({o.data.name for o in S.placed}))
    stamp("the minaret's FBX read back: %.2f m, %d vertices" % (S.fbx_readback["height_m"], S.fbx_readback["verts"]))
    if "--no-render" not in a:
        for r in S.renders_of_the_place(): stamp("rendered %s" % os.path.basename(r))
    if "--scene" in a:
        fighters = os.path.join(HERE, "rigs")
        blend_out = os.path.join(out or os.path.join(HERE, "scenes"), "SouqAlDawar_fight.blend")
        r, b = S.scene(fighters, blend_out); stamp("the fight: %s, %s" % (os.path.basename(r), b))
    stamp("done")


if __name__ == "__main__":
    main()
