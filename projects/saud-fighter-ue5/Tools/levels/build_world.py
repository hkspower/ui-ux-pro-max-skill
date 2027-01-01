"""SAUD — Kuwait Fighter :: build the whole open world, ground and all
==============================================================================
Makes AL-HALQA as ONE Unreal map with its own geometry: the ring of eight
districts around the arena at the hub, the ground under all of it, the street
through each district, the blocks either side of that street, the rim around
each district with a gap at every way out, the roads between them -- and the
gameplay actors that make it playable.

WHY THIS EXISTS, NEXT TO Tools/fab/lay_out_world.py

That script lays the game over a map you bought: "The map is yours: its
ground, its buildings, its sky and its lighting stay exactly as imported.
This script only adds what the game needs to run in it." Which is the right
tool when you have a map -- and no map at all when you do not. Until this
file there was no way to get an open world out of this project without
sourcing one from Fab first.

So this builds the place as well as the game in it. The two are deliberately
the same world: districts are placed by the same ring derivation, at the same
DistrictExtent, with content on the same SaudArena::SpiralPoint spiral, so
laying the game over a Fab map and building this one put everything in the
same place. Use whichever you have; a Fab map will always look better than
engine cubes, and this one exists so that "better" is an upgrade rather than
a prerequisite.

THE PLACE IS DERIVED, NOT AUTHORED

Every district already knows its own stage -- how long it is, where its
fights trigger, what gates it holds and what they want -- and that was tuned
by hand in the browser build. None of it is thrown away here. The street IS
the spiral the sites were placed along, so the way through a district passes
everything the stage meant you to meet, in the order it meant you to meet it,
and a fight is always just off the road. What stands either side is a polar
lattice of plots, thinned by a per-theme density, with anything that would
stand on the street, inside a fight, or off the edge dropped.

This is the Unity port's Assets/Scripts/World/Landmarks.cs, in centimetres
instead of metres and placing Unreal actors instead of GameObjects: the same
vocabulary per theme, the same spacing, the same drop rules, the same hash.
A fourth copy of one derivation would be too many, but the alternative is a
Python file importing C#, so the two are kept deliberately identical and the
numbers below are the ones to change in BOTH when they change at all.

WHAT IS NOT HERE: the Unity port's three floors. Its districts have a cellar
and a roof; this build's do not, and inventing them here would be inventing
scope rather than porting it. Street level only, and the vocabulary tables
for the other two floors are left in place, unused, so the port is a small
job rather than a rewrite.

RUN IT INSIDE THE EDITOR, the same way as its siblings:

    exec(open(r"<project>/Tools/levels/build_world.py").read())

OUTSIDE THE EDITOR it prints what it would build, checks it, draws
Docs/world-map.png, and stops. That is how it was checked without an engine.
==============================================================================
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(PROJECT, "Content", "Data")
DOCS = os.path.join(PROJECT, "Docs")
MAPS_DIR = "/Game/Maps"
DATA_DIR = "/Game/Data"
LEVEL_NAME = "L_AlHalqa_World"
FOLDER = "SAUD"

# ---------------------------------------------------------------- the ring
# Same numbers as Tools/fab/lay_out_world.py, so the world is the same world
# whether it is built here or laid over a map from Fab. See the docstring.
LENGTH_TO_EXTENT = 1.7
MIN_EXTENT, MAX_EXTENT = 6000.0, 13000.0
GAP = 1600.0
EXIT_MARGIN = 200.0
SPAWN_RADIUS = 300.0
ACTOR_Z = 110.0
GROUND_Z = 0.0

# ------------------------------------------------------------- the street
STREET_HALF_WIDTH = 320.0      # Landmarks.StreetHalfWidth, cm
CLEARANCE = 160.0              # Landmarks.Clearance
PATH_SAMPLES = 140
PAVING_STEP = 500.0
RIM_SEGMENT = 900.0
RIM_GAP = 1100.0
SITE_RADIUS = 900.0            # how much room a fight or a gate keeps to itself

# ---------------------------------------------------------- the vocabulary
# Assets/Scripts/World/Landmarks.VocabularyFor, metres -> centimetres.
# block, tall, rim, paving, tall_is_post, spacing, density,
# min_w, max_w, min_h, max_h, tall_chance, tall_min, tall_max,
# rim_min, rim_max, yaw_jitter
def _vocab(block, tall, rim, paving, post, spacing, density,
           min_w, max_w, min_h, max_h, tall_chance, tall_min, tall_max,
           rim_min, rim_max, yaw_jitter):
    m = 100.0
    return dict(block=block, tall=tall, rim=rim, paving=paving, post=post,
                spacing=spacing * m, density=density,
                min_w=min_w * m, max_w=max_w * m, min_h=min_h * m, max_h=max_h * m,
                tall_chance=tall_chance, tall_min=tall_min * m, tall_max=tall_max * m,
                rim_min=rim_min * m, rim_max=rim_max * m, yaw_jitter=yaw_jitter)

VOCAB = {
    "Souq":       _vocab("stall", "warehouse", "wall", "flagstone", False, 10, 0.72, 2.6, 5.5, 2.6, 4.2, 0.12, 7, 10, 2.4, 3.2, 14),
    "Gym":        _vocab("hall", "chimney", "wall", "concrete", True, 15, 0.55, 5, 11, 4, 7, 0.10, 11, 15, 2.6, 3.4, 6),
    "Fishmarket": _vocab("shed", "crane", "quay", "boards", True, 13, 0.60, 3.5, 8, 3, 5, 0.14, 12, 18, 1.2, 1.8, 10),
    "Towers":     _vocab("block", "tower", "hoarding", "concrete", False, 21, 0.50, 7, 15, 6, 12, 0.42, 24, 52, 2.8, 3.6, 4),
    "Marina":     _vocab("front", "mast", "rail", "boards", True, 14, 0.58, 4, 9, 3.5, 6.5, 0.18, 10, 16, 1.0, 1.4, 8),
    "Failaka":    _vocab("ruin", "stone", "shore", "sand", False, 17, 0.45, 3, 8, 1.6, 4.5, 0.16, 5, 8, 1.0, 2.2, 26),
    "Highway":    _vocab("wreck", "pylon", "barrier", "asphalt", True, 18, 0.40, 2.4, 6, 1.6, 3.2, 0.24, 14, 22, 1.0, 1.4, 30),
    "Desert":     _vocab("tent", "rock", "dune", "sand", False, 24, 0.34, 3.5, 7, 2.2, 3.4, 0.30, 4, 9, 1.4, 2.6, 34),
    "Arena":      _vocab("seating", "floodlight", "bowl", "boards", True, 12, 0.66, 4, 9, 2.4, 5, 0.14, 16, 22, 5, 6, 6),
}
DEFAULT_VOCAB = _vocab("block", "tower", "wall", "concrete", False, 16, 0.55, 4, 9, 3, 6, 0.16, 10, 18, 2.4, 3.2, 12)

# One rig per theme, carried across from the browser build, as in
# build_levels.py. The open world is lit once, by the arena's rig, because it
# is one map with one sun -- per-district light comes from the fog and the
# post volume an artist adds later, not from nine suns fighting each other.
#
# 2026-09-26, the dark ("use darker theme style like Demon's Souls", this
# build): the one sun is a dim, cold overcast rather than the arena's warm
# day -- sun (1.00, 0.88, 0.70) at 6 lux -> an ashen blue-grey at 2, its
# disc spread to 8 degrees so shadows go soft as under cloud; the sky light
# 1.4 -> 0.5; the fog a dark cold grey (it was a warm dust, 0.86 0.72
# 0.56) and more than three times as thick. The same direction as before,
# so every shadow still falls the way it did.
#
# 2026-09-28, the night ("make all game like dark anime adult style"): the
# one light is the MOON. Same pitch and yaw, so every shadow still falls
# the same way; colder (0.72, 0.78, 0.88) -> (0.58, 0.68, 0.95), B/R 1.22
# -> 1.64; hard -- 8 degrees -> the moon's own 0.55, so a cast shadow is a
# shape the cel cut draws clean; the sky light 0.5 -> 0.30, so a shadow
# side falls to the dark tones and a fire's pool reads. 2.0 lux kept: it
# is the exposure anchor, and every fire's candela in the world is sized
# against it (build_souq.moon_ue). The fog is the night's own air, read from
# Tools/look/anime_look.py at run time (never copied): LEVEL_AIR's colour
# from LEVEL_AIR_NEAR_CM (the dark look's HAZE, which the comic does not
# change: this rig is the night's), fogd 0.040 -> 0.050, falling off with
# height 0.5. The look
# reads this table (anime_look._world_rig, with ast) for its own checks:
# keep it a dict(...) of literals and LOOK["..."] values. Unreal-only, not
# the browser's.
#
# 2026-11-19, Sodium Afterglow ("remove all current colors, use new colors"):
# the moon is the palette's moon, #998696, a dusty mauve (hue 330 in CIELAB),
# in place of the navy one -- (0.58, 0.68, 0.95) -> (0.830, 0.621, 0.795),
# the palette's own linear 0.319 0.238 0.305 scaled x2.61 to the same
# luminance (0.678), so the night is not a step brighter; lux, pitch, yaw,
# the 0.55-degree disc, the sky light and the fog distance stay. The fog was
# never typed here: it is LOOK["HAZE"], the look's air (the palette's fog,
# #3A2535, a dark plum), so it moved when the look did. There is no fill
# light in this rig -- the sky light is the fill, and what it captures is
# the look's sky -- so the afterglow's lit_tint #D8A890 has no light here to
# colour; check() 32 holds the moon to the palette's mauve and the air to
# its plum.
_LOOK_DIR = os.path.join(PROJECT, "Tools", "look")
if _LOOK_DIR not in sys.path:
    sys.path.insert(0, _LOOK_DIR)
from anime_look import LOOK   # noqa: E402  (plain Python at import)
WORLD_RIG = dict(pitch=-38, yaw=-125, sun=(0.830, 0.621, 0.795), lux=2.0, angle=0.55,
                 sky=0.30, fog=LOOK["LEVEL_AIR"], fogd=0.050, fog_start=LOOK["LEVEL_AIR_NEAR_CM"],
                 fog_falloff=0.5)
# 2026-12-22, realistic 3D (build_souq.REALISTIC): a low late-afternoon sun
# and thin pale haze in place of the moon and the plum fog. The night rig
# above is kept and used when the switch is off.
# `bias` is its manual exposure; `floor` the post process's ColorOffsetShadows,
# which lifts the shaded side of the darkest ground (the Towers', 0.016 linear)
# off black.
# 2026-12-31 ("improve visual"): the sun stands to the side of the souq's
# fight (yaw -125 -> -40) and models the men; its own colour is only just warm,
# since the engine's atmosphere already reddens a low sun (it was reddened
# twice); the exposure is the preview pictures' own (bias 0 -> -1.0); the haze
# a touch thicker and lighter, for distance; and there are clouds
# (CLOUD_MATERIAL, in build()). render_fight.daylight() reads all of this, so
# the preview is lit by the same numbers.
DAY_RIG = dict(pitch=-24, yaw=-40, sun=(1.000, 0.955, 0.900), lux=8.0, angle=0.55,
               sky=1.0, fog=(0.720, 0.800, 0.950), fogd=0.014, fog_start=2500.0,
               fog_falloff=0.2, bias=-1.0, floor=0.010)
# the engine's own cloud, spawned over the day's sky
CLOUD_MATERIAL = "/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst"
# The world's exposure (2026-10-03, "light and brightness optimization").
# The world had none: no post-process volume of its own, so its brightness
# was whatever the engine's default exposure made of a 2 lux moon, and
# nothing tied it to MPC_Anime.Key, the dial the look cuts light into tones
# by. (WORLD_RIG's expo, 1.02, was never read.) Now a fixed exposure that
# puts the moon on open ground at MOON_TONE of Key -- the preview's own rule
# for the night (anime_preview.py KEY_OVER_MOON: "lit" starts at twice the
# moon), so the night is the shadow tone, what a fire lights is lit, and the
# measured previews are the game's picture. Tools/look/lighting.py holds
# MOON_TONE to KEY_OVER_MOON and the volume build() spawns to exposure_bias().
MOON_TONE = 0.5


def exposure_bias(rig=None):
    """The world's manual exposure, as the post-process exposure bias (EV)
    with the physical camera off. Moonlit open ground receives lux*sin(pitch)
    and a white surface there is that over pi in luminance; UE's manual
    exposure at EV100 0 scales luminance by 2^bias / 1.2 (from memory, not
    from a run engine: the 1.2 is the 78/(100 x 0.65) of EV100's maximum
    luminance). Solved for MOON_TONE x Key."""
    r = WORLD_RIG if rig is None else rig
    ground = r["lux"] * math.sin(math.radians(-r["pitch"]))
    return math.log2(1.2 * MOON_TONE * LOOK["KEY"] * math.pi / ground)
# The air a fire lights (Unreal-only): the height fog volumetric, so every
# fire's light scatters into a halo, and a thin low mist under it. The mist
# numbers are the first thing to tune by eye in the editor. The albedo is
# what the air scatters a fire's light as (8-bit sRGB): the palette's moon
# #998696 at the luminance of the cold grey it replaces (140, 148, 158), so
# a fire's halo is the same size and the dust in it is mauve, not blue
# (2026-11-19).
AIR = dict(volumetric=True, scattering=0.6, albedo=(161, 141, 158), extinction=1.0, start_cm=100.0,
           view_m=60.0, mist=dict(density=0.06, falloff=0.5, offset=0.0))

# ------------------------------------------------------- the ground's colour
# THE BROWSER'S per-theme ground pair, [the way through, the ground], copied
# and held to it by check() 27: assets/themes.js THEMES.<theme>.ground since
# 2026-10-02 (index.html THEME.<theme>.ground before), read from the export
# of it, Content/Data/DT_Colors.csv's Theme_<Place>_Ground0 / 1.
THEME_GROUND = {
    "Souq": ("#a5713f", "#7c5230"), "Gym": ("#4a3b2c", "#332a20"), "Towers": ("#2a3552", "#1a2136"),
    "Failaka": ("#c3a173", "#8e7350"), "Desert": ("#c2a274", "#8b7047"), "Fishmarket": ("#9aa6a4", "#6e7877"),
    "Marina": ("#3b3350", "#241f33"), "Highway": ("#4a4a52", "#2c2c33"), "Arena": ("#5b4a63", "#38293f"),
}
COLORS_CSV = os.path.join(PROJECT, "Content", "Data", "DT_Colors.csv")
# What each primitive is painted as (Unreal-only): its role, and each role's
# colour from its theme's pair through the souq's one weathering
# (build_souq._worn: the same weathered band, the same ink floor) -- the way
# through the lighter of the pair, the ground and what stands tall the
# darker, blocks and the rim between. Water and iron are Unreal-only colours.
ROLE_OF_KIND = dict(
    flagstone="paving", concrete="paving", boards="paving", asphalt="paving", sand="paving", paving="paving",
    jetty="paving", boat_jetty="paving",
    ground="ground", plateau="ground",
    hall="block", shed="block", block="block", front="block", ruin="block", wreck="block", tent="block",
    seating="block",
    chimney="tall", crane="tall", tower="tall", mast="tall", stone="tall", pylon="tall", rock="tall",
    floodlight="tall",
    wall="rim", quay="rim", hoarding="rim", rail="rim", barrier="rim", dune="rim", bowl="rim", beach="rim",
    shallows="water",
    brazier="iron", pyre="iron",
    lamp="iron", lantern="iron",
)
# The street lamps (asked 2026-12-31, "improve visual"): the seven themed
# districts' streets, one every `every` cm, left and right by turns, `off`
# from the centre line -- just off the 320 cm of paving, inside the blocks'
# keep-out -- as a post the size of its plot, so build_city.py models it.
# The desert camp's are wooden lantern posts. Clear of the fights, the spurs
# out to them and the doors, the fires and the parked cars.
LAMP = dict(kind=dict(Desert="lantern"), every=1500.0, shift=(0.0, 250.0, -250.0, 500.0, -500.0),
            across=36.0, tall=420.0, off=352.0, site=80.0, spur=40.0, door=700.0, fire=150.0,
            solid=30.0, car=40.0, edge=100.0)
ROLES = dict(paving=(0,), ground=(1,), tall=(1,), block=(0, 1), rim=(0, 1))
# which of the palette's stone families (build_souq.HUES) a theme's stone is
# held to by check 29: what the browser paints a brown or a tan is warm
# (rose-umber, hue 350-30), what it paints a slate, a navy or a violet is
# cool (mauve, 293-330). The palette's wood and cloth are not here on purpose:
# the look's WORLD_DIR / CLOTH_DIR grade applies them at run time (HUES).
THEME_FAMILY = dict(Souq="warm", Gym="warm", Failaka="warm", Desert="warm",
                    Towers="cool", Fishmarket="cool", Marina="cool", Highway="cool", Arena="cool")
# the shallows, Unreal-only; held at the ink floor like everything. A deep
# green-black (hue 167 in CIELAB, linear 0.0125 0.0170 0.0150) since
# 2026-11-19, where it was a blue-grey slate (hue 254, 0.012 0.016 0.020):
# the one cool thing in a rose-umber world, with no blue in it, and the
# look's aubergine shadow tone over it is what makes it plum-black on screen.
WATER = (0.0125, 0.0170, 0.0150)
# the one cool hue in the world's rose-umber: the palette gives no water, so
# it is the teal-green chosen above (167, the approved picture sheet's), held
# to a window of 150-200 by check 29. Navy (the old slate, 254) is outside.
WATER_HUES = (150.0, 200.0)
OLD_SLATE_HUE = 254.0                # the water's old hue; water_miss names it only for a hue within 30 degrees of it
ROLE_ROUGH = dict(paving=0.85, ground=0.95, tall=0.90, block=0.90, rim=0.90, water=0.06, iron=0.60)
WAY_THROUGH = 1.20                   # the paving at least this many times its ground's luminance
FIRE_POST = dict(brazier=(60.0, 95.0), pyre=(7.0, 290.0))   # a derived district's fire as a post: across, tall (cm)


# ------------------------------------------------------------ the island
# JAZIRAT AL-HAJAR is built by Tools/levels/build_island.py -- shallows,
# beach, stone, rocks, jetties and animals -- and the open world uses that
# script's own terrain for its district rather than a second copy of it.
# Loaded under the module name "build_island", the one name that script's
# main block does not run under.
def _load_island():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_island", os.path.join(HERE, "build_island.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ISL = _load_island()


# ---------------------------------------------------------------- the souq
# SOUQ AL-DAWAR has real meshes, modelled by Tools/blender/build_souq.py from
# the browser's own drawing of it: arcaded stalls, mud-brick warehouses, the
# minaret, the rim wall, the gate wall, crates and barrels, a flagstone
# street. The world places those, from that script's own plan, instead of
# engine cubes. Its plan is plain Python; only its meshes need Blender.
def _load_souq():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_souq", os.path.join(HERE, "..", "blender", "build_souq.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SOUQ = _load_souq()


# ---------------------------------------------------------------- the cars
# Parked along the streets (Tools/levels/park_cars.py, 2026-10-01): placed
# here from each district's own street, fights, fires and blocks; built by
# the Unity tool (ahmed-fighter-unity/Assets/CarTool). They are their own
# list, P["cars"], and not scenery, so no rule above them moves: they are
# held by park_cars' own checks.
def _load_park():
    import importlib.util
    spec = importlib.util.spec_from_file_location("park_cars", os.path.join(HERE, "park_cars.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.use(SOUQ)
    return mod


PARK = _load_park()


# ------------------------------------------------------------ the portals
# The System's portals (Tools/blender/build_gates.py, 2026-10-07): every
# gate wears its kind's, the arena's door its own. Plain Python at import.
def _load_gates():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_gates", os.path.join(HERE, "..", "blender", "build_gates.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATES = _load_gates()
# The level's street mesh has its spurs out to the level's doors; the world's
# doors are elsewhere, so its street is its own mesh, made by
#     blender -b -P Tools/blender/build_souq.py -- --world
WORLD_STREET = "SM_Souq_Street_World"


def is_souq(stage):
    return stage["Name"] == SOUQ.STAGE_NAME


def is_island(stage):
    return stage["Name"] == ISL.STAGE_NAME


def reach_of(stage):
    """How far a district takes up room from its middle. Its extent, except
    on the island, whose shallows and the rocks standing in them reach past
    the stone the fights are on. The district is still its extent -- that is
    what AWaveDirector bounds and where its doors stand -- but the ring has
    to keep its neighbours off its water."""
    E = extent_of(stage)
    return E * ISL.SHALLOWS if is_island(stage) else E


# ------------------------------------------------------------------- data
def load():
    with open(os.path.join(DATA, "DT_Stages.json"), encoding="utf-8") as f:
        stages = json.load(f)
    with open(os.path.join(DATA, "DT_World.json"), encoding="utf-8") as f:
        world = json.load(f)
    return stages, world


def extent_of(stage):
    """SaudArena::DistrictExtent, in Python. See the docstring."""
    return max(MIN_EXTENT, min(MAX_EXTENT, float(stage["Length"]) * LENGTH_TO_EXTENT))


def spiral(t, extent, phase):
    """SaudArena::SpiralPoint, in Python."""
    angle = phase + t * 1.35 * 2.0 * math.pi
    radius = extent * (0.18 + 0.68 * t)
    return (math.cos(angle) * radius, math.sin(angle) * radius)


def hash01(n):
    """District.Hash01, in Python. Same integer hash, so a district looks the
    same in both open worlds."""
    x = n & 0xFFFFFFFF
    x ^= x >> 16; x = (x * 2246822519) & 0xFFFFFFFF
    x ^= x >> 13; x = (x * 3266489917) & 0xFFFFFFFF
    x ^= x >> 16
    return (x & 0xFFFFFF) / 16777215.0


def lerp(a, b, t):
    return a + (b - a) * t


def ring_order(world):
    areas = {a["Index"]: a for a in world["Areas"]}
    order = [world["StartArea"]]
    while True:
        east = areas[order[-1]].get("East")
        if not east or east["To"] in order:
            break
        order.append(east["To"])
    assert areas[order[-1]]["East"]["To"] == order[0], "the world graph is not a closed ring"
    return order


def place_ring(stages, world):
    """Tools/fab/lay_out_world.py's placement -- the arena on the centre, the
    ring districts on a circle that grows until none of them touch -- with
    one difference: "touch" is measured to the island's water rather than to
    its extent (reach_of). A Fab map brings its own ground and no sea for
    this to keep clear of, so the circle it grows is smaller than this one."""
    order = ring_order(world)
    arena_idx = next(a["Index"] for a in world["Areas"] if a["Index"] not in order and a.get("West"))
    origins = {arena_idx: (0.0, 0.0)}
    n = len(order)
    radius = 0.0
    while True:
        radius += 200.0
        trial = dict(origins)
        for slot, idx in enumerate(order):
            ang = math.pi / 2.0 - 2.0 * math.pi * slot / n
            trial[idx] = (radius * math.cos(ang), radius * math.sin(ang))
        discs = {i: (o[0], o[1], reach_of(stages[i])) for i, o in trial.items()}
        keys = list(discs)
        clash = any(math.hypot(discs[a][0] - discs[b][0], discs[a][1] - discs[b][1])
                    < discs[a][2] + discs[b][2] + GAP
                    for i, a in enumerate(keys) for b in keys[i + 1:])
        if not clash:
            return order, arena_idx, trial, radius


# --------------------------------------------------------------- the place
def path_of(extent, phase):
    """The spiral, sampled. The street runs along it."""
    return [spiral(i / float(PATH_SAMPLES - 1), extent, phase) for i in range(PATH_SAMPLES)]


def dist_to_path(path, x, y):
    """How far a point is from the street's centre line."""
    best = 1e18
    for i in range(1, len(path)):
        ax, ay = path[i - 1]; bx, by = path[i]
        abx, aby = bx - ax, by - ay
        len2 = abx * abx + aby * aby
        t = 0.0 if len2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / len2))
        dx, dy = x - (ax + abx * t), y - (ay + aby * t)
        best = min(best, math.hypot(dx, dy))
    return best


def nearest_on_path(path, x, y):
    best, bestd = path[0], 1e18
    for p in path:
        d = (p[0] - x) ** 2 + (p[1] - y) ** 2
        if d < bestd:
            bestd, best = d, p
    return best


def paving(ax, ay, bx, by, width, kind, into):
    """Paving from a to b, in lengths of at most PAVING_STEP -- cut up rather
    than laid as one slab, so a thirty-metre spur follows the ground and
    streams as more than one thing."""
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    if length < 5.0:
        return
    steps = max(1, int(round(length / PAVING_STEP)))
    yaw = math.degrees(math.atan2(dy, dx))
    for i in range(steps):
        fx, fy = ax + dx * (i / steps), ay + dy * (i / steps)
        tx, ty = ax + dx * ((i + 1) / steps), ay + dy * ((i + 1) / steps)
        into.append(dict(kind=kind, shape="box", solid=False,
                         x=(fx + tx) * 0.5, y=(fy + ty) * 0.5, z=GROUND_Z + 3.0,
                         sx=length / steps + width * 0.5, sy=width, sz=6.0, yaw=yaw))


def sites_of(stage, extent, phase, area):
    """Everything in a district worth walking to, at the fraction along the
    stage it was tuned to happen at. The same reinterpretation the Unity port
    makes: 'distance along the stage' becomes 'how far around the district'."""
    L = max(1.0, float(stage["Length"]))
    out = []
    for wi, w in enumerate(stage.get("Waves", [])):
        if w["TriggerDistance"] < 0:
            continue
        t = min(1.0, max(0.0, w["TriggerDistance"] / L))
        sx, sy = spiral(t, extent, phase)
        out.append(dict(kind="wave", i=wi, x=sx, y=sy, r=SITE_RADIUS))
    for gi, g in enumerate(stage.get("Gates", [])):
        t = min(1.0, max(0.0, g["Distance"] / L))
        sx, sy = spiral(t, extent, phase + 0.5)
        out.append(dict(kind="gate", i=gi, x=sx, y=sy, r=SITE_RADIUS * 0.7, gate=g))
    return out


def blocks_of(extent, phase, area_index, path, sites, v, into):
    """What stands either side of the way: a polar lattice out from the
    middle, thinned by the theme's density, with anything standing on the
    street, in a fight, or off the edge dropped."""
    inner = extent - (v["max_w"] * 0.5 + 300.0)
    ring = 0
    r = extent * 0.13
    while r < extent * 0.99:
        n = max(6, int(round(2.0 * math.pi * r / v["spacing"])))
        for k in range(n):
            salt = area_index * 7919 + ring * 131 + k * 17
            wobble = (hash01(salt) - 0.5) * (2.0 * math.pi / n) * 0.8
            angle = k * 2.0 * math.pi / n + wobble
            radius = r + (hash01(salt + 1) - 0.5) * v["spacing"] * 0.35
            x, y = math.cos(angle) * radius, math.sin(angle) * radius

            if hash01(salt + 2) > v["density"]:
                continue
            if math.hypot(x, y) > inner:
                continue

            tall = hash01(salt + 3) < v["tall_chance"]
            w = lerp(v["min_w"], v["max_w"], hash01(salt + 4))
            dep = lerp(v["min_w"], v["max_w"], hash01(salt + 5))
            h = (lerp(v["tall_min"], v["tall_max"], hash01(salt + 6)) if tall
                 else lerp(v["min_h"], v["max_h"], hash01(salt + 6)))
            half = max(w, dep) * 0.5

            if dist_to_path(path, x, y) < STREET_HALF_WIDTH + half + CLEARANCE:
                continue
            if any(math.hypot(s["x"] - x, s["y"] - y) < s["r"] + half + CLEARANCE for s in sites):
                continue

            post = tall and v["post"]
            into.append(dict(
                kind=v["tall"] if tall else v["block"],
                shape="post" if post else "box", solid=True,
                x=x, y=y, z=GROUND_Z + h * 0.5,
                sx=(w * 0.5 if post else w), sy=(w * 0.5 if post else dep), sz=h,
                yaw=math.degrees(math.atan2(-y, -x)) + (hash01(salt + 7) - 0.5) * v["yaw_jitter"]))
        r += v["spacing"]
        ring += 1


def rim_of(extent, doors, v, area_index, into):
    """The district's edge, so the field ends in something rather than
    stopping -- gapped at every way out, because a gap in a wall is what
    makes a road findable from inside it."""
    e = extent - 100.0
    n = max(8, int(round(2.0 * math.pi * e / RIM_SEGMENT)))
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        x, y = math.cos(ang) * e, math.sin(ang) * e
        if any(math.hypot(d[0] - x, d[1] - y) < RIM_GAP for d in doors):
            continue                    # the way out is a gap in the wall
        h = lerp(v["rim_min"], v["rim_max"], hash01(area_index * 31 + i))
        into.append(dict(kind=v["rim"], shape="box", solid=True,
                         x=x, y=y, z=GROUND_Z + h * 0.5,
                         sx=120.0, sy=RIM_SEGMENT * 0.92, sz=h,
                         yaw=math.degrees(ang)))


# ------------------------------------------------------------------- plan
def district_ground(d, idx, scenery):
    """A district of the city: a ground disc, the street along the spiral with
    spurs to its sites and its doors, blocks either side, a rim gapped at
    every way out."""
    ox, oy, E, phase = d["ox"], d["oy"], d["extent"], d["phase"]
    v, path, sites, doors = d["vocab"], d["path"], d["sites"], d["doors"]

    # --- the ground under the district
    scenery.append(dict(kind="ground", shape="disc", solid=True,
                        x=ox, y=oy, z=GROUND_Z - 50.0,
                        sx=E * 2.0, sy=E * 2.0, sz=100.0, yaw=0.0, district=idx))

    here = []
    # --- the street: the spiral, then a spur out to everything on it
    for i in range(1, len(path)):
        paving(ox + path[i - 1][0], oy + path[i - 1][1],
               ox + path[i][0], oy + path[i][1],
               STREET_HALF_WIDTH * 2.0, v["paving"], here)
    for s in sites:
        nx, ny = nearest_on_path(path, s["x"], s["y"])
        if math.hypot(s["x"] - nx, s["y"] - ny) < 100.0:
            continue
        paving(ox + nx, oy + ny, ox + s["x"], oy + s["y"],
               STREET_HALF_WIDTH * 1.3, v["paving"], here)
    # --- and out to each door, so a way out is on the road
    for dx, dy, *_ in doors:
        nx, ny = nearest_on_path(path, dx, dy)
        paving(ox + nx, oy + ny, ox + dx, oy + dy, STREET_HALF_WIDTH * 1.6, v["paving"], here)

    local = []
    blocks_of(E, phase, idx, path, sites, v, local)
    rim_of(E, [(dd[0], dd[1]) for dd in doors], v, idx, local)

    # --- the night (2026-09-28): the souq's rules, with each fire just off
    #     the paving (where this world already lets a solid stand) -- a
    #     pyre either side of every fight and the gate, a brazier every 30 m,
    #     two at every way out. Each fire is a post (FIRE_POST), solid, with
    #     its light row on it; build() caps it in embers and lights it.
    street = [dict(a=path[i - 1], b=path[i], width=STREET_HALF_WIDTH * 2.0) for i in range(1, len(path))]
    for s_ in sites:
        nx, ny = nearest_on_path(path, s_["x"], s_["y"])
        if math.hypot(s_["x"] - nx, s_["y"] - ny) >= 100.0:
            street.append(dict(a=(nx, ny), b=(s_["x"], s_["y"]), width=STREET_HALF_WIDTH * 1.3))
    for dx, dy, *_ in doors:
        street.append(dict(a=nearest_on_path(path, dx, dy), b=(dx, dy), width=STREET_HALF_WIDTH * 1.6))
    rim_rects = [(p["x"], p["y"], p["yaw"], p["sx"], p["sy"]) for p in local if p["kind"] == v["rim"]]
    Q = dict(name=d["stage"]["Name"], path=path, sites=sites, idx=idx, props=[], street=street,
             doors={side: (dx, dy) for dx, dy, side, *_ in doors},
             solids=[(p["x"], p["y"], max(p["sx"], p["sy"]) * 0.5) for p in local if p["kind"] != v["rim"]],
             rim_rects=rim_rects)
    fires, door_fires, lanterns = SOUQ.night(Q, off_street=True, rig=WORLD_RIG)
    Q.update(fires=fires, door_fires=door_fires, lanterns=lanterns)
    d["night"] = Q
    for f in fires + door_fires:
        across, tall = FIRE_POST[f["kind"]]
        local.append(dict(kind=f["kind"], shape="post", solid=True, x=f["x"], y=f["y"], z=GROUND_Z + tall * 0.5,
                          sx=across, sy=across, sz=tall, yaw=0.0, fire=f))

    for p in local:
        p["x"] += ox; p["y"] += oy
    here.extend(local)
    for p in here:
        p["district"] = idx
    scenery.extend(here)


def lamps_of(d, idx, scenery, cars):
    """The street lamps of a themed district (LAMP), in world coordinates.
    A spot taken by a fight, a spur, a door, a fire, a solid or a parked car
    is tried again a little up and down the street and on the other side;
    one that finds nowhere clear goes without."""
    L = LAMP
    path, Q = d["path"], d["night"]
    kind = L["kind"].get(d["stage"]["Theme"], "lamp")
    half = L["across"] * 0.5
    arc = [0.0]
    for i in range(1, len(path)):
        arc.append(arc[-1] + math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
    spurs = [s for s in Q["street"] if s["width"] != STREET_HALF_WIDTH * 2.0]
    fires = Q["fires"] + Q["door_fires"]
    solids = [(p["x"] - d["ox"], p["y"] - d["oy"], max(p["sx"], p["sy"]) * 0.5)
              for p in scenery if p.get("district") == idx and p["solid"] and p["kind"] != "ground"]
    parked = [c["rect"] for c in cars if c.get("district") == idx]

    def at(s):
        i = next(k for k in range(1, len(path)) if arc[k] >= s)
        (ax, ay), (bx, by) = path[i - 1], path[i]
        t = (s - arc[i - 1]) / max(arc[i] - arc[i - 1], 1e-9)
        n = math.hypot(bx - ax, by - ay) or 1.0
        return ax + (bx - ax) * t, ay + (by - ay) * t, (bx - ax) / n, (by - ay) / n

    def spur_gap(x, y, s):
        (ax, ay), (bx, by) = s["a"], s["b"]
        return dist_to_path([(ax, ay), (bx, by)], x, y) - s["width"] * 0.5

    def clear(x, y):
        if math.hypot(x, y) > d["extent"] - L["edge"]:
            return False
        if dist_to_path(path, x, y) < STREET_HALF_WIDTH + half:
            return False
        if any(math.hypot(st["x"] - x, st["y"] - y) < st["r"] + L["site"] for st in d["sites"]):
            return False
        if any(spur_gap(x, y, s) < half + L["spur"] for s in spurs):
            return False
        if any(math.hypot(dd[0] - x, dd[1] - y) < L["door"] for dd in d["doors"]):
            return False
        if any(math.hypot(f["x"] - x, f["y"] - y) < L["fire"] + half for f in fires):
            return False
        if any(math.hypot(sx - x, sy - y) < sh + half + L["solid"] for sx, sy, sh in solids):
            return False
        return not any(SOUQ._rect_dist(x + d["ox"], y + d["oy"], r) < half + L["car"] for r in parked)

    out, side, s = [], 1.0, L["every"] * 0.5
    while s < arc[-1]:
        for shift, sd in [(f, k) for f in L["shift"] for k in (side, -side)]:
            if not 0.0 < s + shift < arc[-1]:
                continue
            px, py, tx, ty = at(s + shift)
            x, y = px - ty * sd * L["off"], py + tx * sd * L["off"]
            if clear(x, y):
                out.append(dict(kind=kind, shape="post", solid=True, x=x + d["ox"], y=y + d["oy"],
                                z=GROUND_Z + L["tall"] * 0.5, sx=L["across"], sy=L["across"], sz=L["tall"],
                                yaw=math.degrees(math.atan2(-tx * sd, ty * sd)), district=idx))
                break
        side, s = -side, s + L["every"]
    return out


def island(d, idx, scenery, animals):
    """JAZIRAT AL-HAJAR as build_island.py builds it -- the same terrain, the
    same rocks, the same animals -- around the doors this world gives it
    rather than the fixed ones its standalone level has.

    Two things differ from that level, both because this is one map: the
    open sea its level draws out to three extents is left out (it would lie
    under the neighbouring districts; the shallows are the water here, and
    reach_of() keeps the ring off them), and the fights and the gate are on
    the island's own spiral, where its ruins and its animals were placed to
    keep clear of them, rather than on the half-turn the city districts put
    their gates on."""
    stage, E, phase = d["stage"], d["extent"], d["phase"]
    ox, oy = d["ox"], d["oy"]
    doors = [(dx, dy, side, link) for dx, dy, side, link, *_ in d["doors"]]

    local = []
    rocks, path, isites = ISL.terrain(stage, E, phase, doors, local)
    local = [p for p in local if p["kind"] != "sea"]
    solids = [(p["x"], p["y"], max(p["sx"], p["sy"]) * 0.5) for p in local
              if p["solid"] and p["kind"] in (ISL.RUIN["block"], ISL.RUIN["tall"])]
    beasts = ISL.fauna(E, phase, path, isites, doors, rocks, solids)

    # The island's sites, in the world's form: waves then gates, as
    # ISL.sites_of lists them, with the same radii.
    L = float(stage["Length"])
    sites = []
    for wi, w in enumerate(stage.get("Waves", [])):
        x, y = ISL.spiral(min(1.0, w["TriggerDistance"] / L), E, phase)
        sites.append(dict(kind="wave", i=wi, x=x, y=y, r=SITE_RADIUS))
    for gi, g in enumerate(stage.get("Gates", [])):
        x, y = ISL.spiral(min(1.0, g["Distance"] / L), E, phase)
        sites.append(dict(kind="gate", i=gi, x=x, y=y, r=SITE_RADIUS * 0.7, gate=g))
    assert [(round(a["x"]), round(a["y"])) for a in sites] == \
           [(round(b["x"]), round(b["y"])) for b in isites], "island sites disagree"

    # What build_island.check() needs to prove this island the way it proves
    # its own level, in the district's local frame.
    d["island"] = dict(
        stage=stage, extent=E, phase=phase, path=path, sites=isites,
        doors=doors, rocks=rocks, scenery=[dict(p) for p in local],
        animals=[dict(a) for a in beasts],
        actors=[dict(kind="Exit", name="Exit_%s" % side, x=dx, y=dy,
                     props=dict(Side=side)) for dx, dy, side, _ in doors],
        bearing={dd[2]: math.degrees(dd[6]) for dd in d["doors"]})
    d["path"], d["sites"] = path, sites
    d["vocab"] = dict(d["vocab"], paving="paving", rim=None)

    for p in local:
        p["x"] += ox; p["y"] += oy; p["district"] = idx
    scenery.extend(local)
    for a in beasts:
        a["x"] += ox; a["y"] += oy; a["district"] = idx
    animals.extend(beasts)


# ------------------------------------------------------------ the boat
# The way to the monkey island (2026-10-03, Unreal only: L_MonkeyIsland, a
# level of its own off the ring, Tools/levels/build_monkey_island_level.py).
# A boom moored at the end of a jetty of its own, run out from the stone
# island's stone into its shallows on the bearing furthest from every door,
# clear of the rocks standing in the water; the way aboard is an AreaExit on
# the jetty's end that opens the island level (?ArriveAt=West, its
# PlayerStart on its pier). The boat home lands back here by ?ArriveAt=Resume,
# in the middle of this district (ASaudGameMode::ResumeInDistrict).
ISLAND_LEVEL = "L_MonkeyIsland"
ISLAND_FIRST_STAGE = "Island_Clearing_1"
BOAT = dict(length=1400.0, beam=400.0, draft=120.0, jetty_out=1350.0, jetty_w=460.0,
            rock_clear=100.0, door_sep=40.0)


def boat_place(d, bearing_deg):
    """The boat's jetty, hull and exit for a bearing, in the district's frame."""
    E = d["extent"]
    a = math.radians(bearing_deg)
    u = (math.cos(a), math.sin(a))
    t = (-u[1], u[0])
    r0, r1 = ISL.PLATEAU * E - 200.0, E + BOAT["jetty_out"]
    rc = r1 - 0.30 * BOAT["length"]
    side = BOAT["jetty_w"] * 0.5 + BOAT["beam"] * 0.5 + 30.0
    hull = (u[0] * rc + t[0] * side, u[1] * rc + t[1] * side)
    return dict(bearing=bearing_deg, r0=r0, r1=r1, hull=hull, u=u,
                exit=(u[0] * (r1 - 150.0), u[1] * (r1 - 150.0)),
                z=ISL.SHALLOW_Z + BOAT["draft"] + 5.0)


def boat_clearance(d, b):
    """The least gap between the hull (a segment along the jetty, its beam
    either side) and any rock in the shallows, centimetres."""
    hx, hy = b["hull"]
    ux, uy = b["u"]
    L = BOAT["length"] * 0.5
    ax, ay, bx, by = hx - ux * L, hy - uy * L, hx + ux * L, hy + uy * L
    worst = 1e9
    for r in d["island"]["rocks"]:
        px, py = r["x"] - ax, r["y"] - ay
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, (px * dx + py * dy) / (dx * dx + dy * dy)))
        gap = math.hypot(px - dx * t, py - dy * t) - BOAT["beam"] * 0.5 - r["r"]
        worst = min(worst, gap)
    return worst


def island_boat(d, idx, scenery, act):
    """Moor the boat: the bearing furthest from every door whose hull clears
    every rock; its jetty boards, the boat and the way aboard."""
    doors = [math.degrees(math.atan2(dy, dx)) for dx, dy, *_ in d["doors"]]
    best = None
    for k in range(72):
        b = boat_place(d, k * 5.0)
        sep = min(abs((b["bearing"] - x + 180.0) % 360.0 - 180.0) for x in doors)
        if boat_clearance(d, b) >= BOAT["rock_clear"] and (best is None or sep > best[0]):
            best = (sep, b)
    assert best, "no bearing round the stone island moors the boat clear of its rocks"
    b = best[1]
    ox, oy = d["ox"], d["oy"]
    n = max(2, int((b["r1"] - b["r0"]) / 420.0))
    for j in range(n + 1):
        rr = lerp(b["r0"], b["r1"], j / float(n))
        scenery.append(dict(kind="boat_jetty", shape="box", x=ox + b["u"][0] * rr, y=oy + b["u"][1] * rr,
                            z=ISL.SHORE_Z - 30.0, sx=460.0, sy=620.0, sz=60.0, yaw=b["bearing"],
                            solid=True, district=idx))
    act("Boat", "Boat_to_MonkeyIsland", ox + b["hull"][0], oy + b["hull"][1], b["z"], Yaw=b["bearing"],
        Mesh="SM_Island_Boat")
    act("LevelExit", "Exit_JaziratAlHajar_Boat_to_MonkeyIsland", ox + b["exit"][0], oy + b["exit"][1],
        GROUND_Z + 300.0, DestinationLevel=ISLAND_LEVEL, DestinationStage=ISLAND_FIRST_STAGE, ArriveAt="West")
    d["boat"] = b


def check_boat(P):
    """The boat moored right: off every door, its hull clear of the rocks and
    on the water (past the waterline, inside the shallows, its keel off the
    seabed), its jetty whole from the stone to the way aboard, and one way
    aboard, to the island level."""
    d = next(x for x in P["districts"].values() if "island" in x)
    b = d["boat"]
    E = d["extent"]
    doors = [math.degrees(math.atan2(dy, dx)) for dx, dy, *_ in d["doors"]]
    sep = min(abs((b["bearing"] - x + 180.0) % 360.0 - 180.0) for x in doors)
    assert sep >= BOAT["door_sep"], "the boat is moored %.0f degrees from a door, want %.0f" % (sep, BOAT["door_sep"])
    assert boat_clearance(d, b) >= BOAT["rock_clear"] - 1.0, "the boat is moored on a rock (%.0f cm clear)" % boat_clearance(d, b)
    rin = math.hypot(*b["hull"]) - BOAT["length"] * 0.5
    rout = math.hypot(*b["hull"]) + BOAT["length"] * 0.5
    assert rin >= ISL.SURF * E and rout <= ISL.SHALLOWS * E, \
        "the boat is not on the water: %.0f-%.0f cm out, the water %.0f-%.0f" % (rin, rout, ISL.SURF * E, ISL.SHALLOWS * E)
    assert b["z"] - BOAT["draft"] >= ISL.SHALLOW_Z, "the boat's keel is in the seabed"
    boards = sorted(math.hypot(p["x"] - d["ox"], p["y"] - d["oy"]) for p in P["scenery"] if p["kind"] == "boat_jetty")
    assert boards and boards[0] <= ISL.PLATEAU * E and boards[-1] >= math.hypot(*b["exit"]) and \
        max(y - x for x, y in zip(boards, boards[1:])) <= 600.0, "the boat's jetty does not reach from the stone to the way aboard"
    ways = [a for a in P["actors"] if a["kind"] == "LevelExit"]
    assert len(ways) == 1 and ways[0]["props"]["DestinationLevel"] == ISLAND_LEVEL, "the boat has no single way aboard"


# ------------------------------------------------------------ the repair kits
# One on the ground in each of the ring's eight districts, none in the arena
# (2026-12-22, Unreal only; ARepairKit, World/RepairKit.h). It lies on the
# street's centre line, so he walks into it, at the point furthest from every
# fight, gate and door that is clear of everything solid.
KIT = dict(clear=150.0, from_site=300.0, from_door=600.0)


def kit_clear(P, d, idx, x, y):
    """The least gap, centimetres, from a point in the district's frame to
    anything solid or parked there (each taken as its widest circle)."""
    wx, wy = d["ox"] + x, d["oy"] + y
    gap = min([math.hypot(p["x"] - wx, p["y"] - wy) - max(p["sx"], p["sy"]) * 0.5 for p in P["scenery"]
               if p["district"] == idx and p["solid"] and p["kind"] not in ("ground", "plateau", "beach", "shallows", "sea")] or [1e9])
    return min([gap] + [math.hypot(c["x"] - x, c["y"] - y) - c["L"] * 0.5 for c in P["cars"] if c["district"] == idx])


def kit_quiet(d, x, y):
    """How far the point is outside the nearest fight or gate, and from the nearest door."""
    return (min(math.hypot(s["x"] - x, s["y"] - y) - s["r"] for s in d["sites"]),
            min(math.hypot(o[0] - x, o[1] - y) for o in d["doors"]))


def place_kits(P):
    for idx in P["order"]:
        d = P["districts"][idx]
        best = None
        for x, y in d["path"]:
            if "island" in d and math.hypot(x, y) > ISL.PLATEAU * d["extent"] - 300.0:
                continue                      # on the stone, not the beach
            site, door = kit_quiet(d, x, y)
            if site < KIT["from_site"] or door < KIT["from_door"] or kit_clear(P, d, idx, x, y) < KIT["clear"]:
                continue
            if best is None or min(site, door) > best[0]:
                best = (min(site, door), x, y)
        assert best, "%s has nowhere clear on its street for a repair kit" % d["stage"]["Name"]
        P["actors"].append(dict(kind="RepairKit", name="RepairKit_%s" % d["stage"]["Name"],
                                x=d["ox"] + best[1], y=d["oy"] + best[2], z=GROUND_Z, props=dict(District=idx)))


def check_kits(P):
    """One kit in every ring district and none elsewhere, each on the street,
    outside every fight and gate, off the doors, clear of everything solid."""
    kits = [a for a in P["actors"] if a["kind"] == "RepairKit"]
    assert sorted(a["props"]["District"] for a in kits) == sorted(P["order"]), \
        "the repair kits are not one to a district: %s" % sorted(a["props"]["District"] for a in kits)
    for a in kits:
        d = P["districts"][a["props"]["District"]]
        x, y = a["x"] - d["ox"], a["y"] - d["oy"]
        site, door = kit_quiet(d, x, y)
        assert dist_to_path(d["path"], x, y) <= STREET_HALF_WIDTH, "%s is off the street" % a["name"]
        assert site >= KIT["from_site"], "%s lies in a fight or at a gate" % a["name"]
        assert door >= KIT["from_door"], "%s lies in a doorway" % a["name"]
        assert kit_clear(P, d, a["props"]["District"], x, y) >= KIT["clear"], "%s lies inside something solid" % a["name"]


def souq(d, idx, scenery):
    """SOUQ AL-DAWAR as build_souq.py models it, around this world's doors.
    Its stalls, warehouses, minaret, props and gate are exactly the level's
    -- none of them depends on where a door is -- and its rim is re-gapped and
    its street re-spurred for the doors here. Its fights, its gate and its
    ways out must land where this world puts them; souq() holds them to it
    to the centimetre, so nothing the game reads moves."""
    ox, oy = d["ox"], d["oy"]
    bearing = {side: math.degrees(b) for _, _, side, _, _, _, b in d["doors"]}
    SP = SOUQ.plan(bearing=bearing, street_mesh=WORLD_STREET)
    assert abs(SP["E"] - d["extent"]) < 1e-6 and abs(SP["phase"] - d["phase"]) < 1e-9, \
        "the souq's extent or phase differs from the world's"
    for dx, dy, side, *_ in d["doors"]:
        sx, sy = SP["doors"][side]
        assert math.hypot(sx - dx, sy - dy) < 1.0, "the souq's %s door is not the world's" % side
    mine = sorted((s["kind"], s["i"], round(s["x"]), round(s["y"])) for s in SP["sites"])
    ours = sorted((s["kind"], s["i"], round(s["x"]), round(s["y"])) for s in d["sites"])
    assert mine == ours, "the souq's fights and gate are not where the world puts them"
    d["souq"] = SP
    d["vocab"] = dict(d["vocab"], rim="wall")
    M = SP["meshes"]
    for r in SOUQ.instances(SP):
        m = M[r["mesh"]]
        ground = r["slot"] == "Ground"
        scenery.append(dict(
            kind="ground" if ground else ("street" if r["slot"] == "Street" else r.get("kind", r["slot"].lower())),
            shape="disc" if ground else "mesh", mesh=r["mesh"], slot=r["slot"],
            solid=r["slot"] not in ("Street", "Ground") or ground,
            x=ox + r["x"], y=oy + r["y"], z=r["z"], yaw=r["yaw"], scale=tuple(r["scale"]),
            sx=m["w"] * r["scale"][0], sy=max(m["d"], 1.0) * r["scale"][1],
            sz=m["h"] * r["scale"][2], district=idx))


def plan(stages, world):
    order, arena_idx, origins, radius = place_ring(stages, world)
    areas = {a["Index"]: a for a in world["Areas"]}
    districts, actors, scenery, animals, cars = {}, [], [], [], []
    lamps = []

    def act(kind, name, x, y, z=0.0, **props):
        actors.append(dict(kind=kind, name=name, x=x, y=y, z=z, props=props))

    for idx in [arena_idx] + order:
        stage = stages[idx]
        ox, oy = origins[idx]
        E = extent_of(stage)
        phase = hash01(idx * 977 + 13) * 2.0 * math.pi
        v = VOCAB.get(stage["Theme"], DEFAULT_VOCAB)
        path = path_of(E, phase)
        sites = sites_of(stage, E, phase, areas.get(idx))

        # --- the doors, on the rim, facing where they lead
        doors = []
        area = areas.get(idx)
        if area:
            for side, key in (("West", "West"), ("East", "East"), ("Door", "Door")):
                link = area.get(key)
                if not link or link["To"] not in origins:
                    continue
                tx, ty = origins[link["To"]]
                bearing = math.atan2(ty - oy, tx - ox)
                r = E - EXIT_MARGIN
                dx, dy = math.cos(bearing) * r, math.sin(bearing) * r
                dest = stages[link["To"]]
                after = stages[link["AfterCleared"]]["Name"] if link["AfterCleared"] >= 0 else ""
                doors.append((dx, dy, side, link, dest, after, bearing))

        d = districts[idx] = dict(stage=stage, ox=ox, oy=oy, extent=E, phase=phase,
                                  path=path, sites=sites, doors=doors, vocab=v)
        if is_island(stage):
            island(d, idx, scenery, animals)
            island_boat(d, idx, scenery, act)
        elif is_souq(stage):
            souq(d, idx, scenery)
        else:
            district_ground(d, idx, scenery)
        cars.extend(PARK.park_district(d, idx))
        if not is_island(stage) and not is_souq(stage):
            lamps.extend(lamps_of(d, idx, scenery, cars))        # after the cars, which keep their spots
        sites = d["sites"]

        # --- the gameplay actors, as Tools/fab/lay_out_world.py places them
        act("WaveDirector", "Director_%s" % stage["Name"], ox, oy, GROUND_Z,
            StageRow=stage["Name"])
        if idx == world["StartArea"]:
            act("PlayerStart", "PlayerStart", ox + SPAWN_RADIUS, oy, GROUND_Z + ACTOR_Z)
        for s in sites:
            if s["kind"] == "wave":
                act("WaveMarker", "%s_wave%d" % (stage["Name"], s["i"] + 1),
                    ox + s["x"], oy + s["y"], GROUND_Z + 2.0)
            else:
                g = s["gate"]
                act("Gate", "%s_gate%d_%s" % (stage["Name"], s["i"] + 1, g["Type"]),
                    ox + s["x"], oy + s["y"], GROUND_Z + 150.0,
                    GateType=g["Type"], RewardAbility=g["RewardAbility"],
                    RewardExperience=g["RewardExperience"],
                    GateId="%s_gate%d" % (stage["Name"], s["i"] + 1), **GATES.gate_props(g["Type"]))
        for dx, dy, side, link, dest, after, bearing in doors:
            act("Exit", "Exit_%s_%s_to_%s" % (stage["Name"], side, dest["Name"]),
                ox + dx, oy + dy, GROUND_Z + 300.0,
                Side=side, From=idx, To=link["To"], DestinationStage=dest["Name"],
                RequiredAbility=link["RequiredAbility"], AfterClearedStage=after,
                **GATES.exit_props(dest["Name"], stages))

    # --- the roads between districts: door to door, across the ring.
    #     With ground under them: a district's own ground is a disc of its own
    #     extent, so the gap between two of them is a hole, and a road laid
    #     across it is paving over nothing. Found by drawing the map and
    #     looking at it; check() asserts it now.
    for idx, d in districts.items():
        for dx, dy, side, link, dest, after, bearing in d["doors"]:
            other = districts.get(link["To"])
            if not other or link["To"] < idx:
                continue                     # one road per pair, not two
            back = next((o for o in other["doors"] if o[3]["To"] == idx), None)
            if not back:
                continue
            v = d["vocab"]
            ax, ay = d["ox"] + dx, d["oy"] + dy
            bx, by = other["ox"] + back[0], other["oy"] + back[1]
            span = math.hypot(bx - ax, by - ay)
            scenery.append(dict(kind="ground", shape="box", solid=True,
                                x=(ax + bx) * 0.5, y=(ay + by) * 0.5, z=GROUND_Z - 50.0,
                                sx=span, sy=STREET_HALF_WIDTH * 5.0, sz=100.0,
                                yaw=math.degrees(math.atan2(by - ay, bx - ax)),
                                district=None, road=(idx, link["To"])))
            n0 = len(scenery)
            paving(ax, ay, bx, by, STREET_HALF_WIDTH * 1.6, v["paving"], scenery)
            for p in scenery[n0:]:
                p["road"] = (idx, link["To"])      # coloured as the district it leaves

    # --- every doorway opens onto the one that answers it
    exits = [a for a in actors if a["kind"] == "Exit"]
    for e in exits:
        back = [o for o in exits
                if o["props"]["From"] == e["props"]["To"] and o["props"]["To"] == e["props"]["From"]]
        assert len(back) == 1, "link %s has no single way back" % e["name"]
        e["props"]["DestinationExit"] = back[0]["name"]

    scenery.extend(lamps)                 # last, so no other piece's row moves
    for p in scenery:
        p.setdefault("district", None)
    P = dict(order=order, arena=arena_idx, origins=origins, radius=radius,
             districts=districts, actors=actors, scenery=scenery,
             animals=animals, cars=cars, stages=stages)
    place_kits(P)
    return P


# ------------------------------------------------------------ the colours
def theme_of(p, P):
    """The theme a scenery piece is painted in: its district's, or, for a
    road, the district it leaves."""
    if p.get("district") is not None:
        return P["districts"][p["district"]]["stage"]["Theme"]
    if p.get("road"):
        return P["districts"][p["road"][0]]["stage"]["Theme"]
    return None


def role_colour(theme, role):
    """A role's linear colour in a theme, through the souq's weathering."""
    if role == "water":
        return SOUQ._toward(WATER + (1.0,), 1.0)[:3]          # held at the floor
    if role == "iron":
        return SOUQ._worn(SOUQ.BROWSER_ART["barrel"])[:3]
    cols = [SOUQ._worn(THEME_GROUND[theme][i])[:3] for i in ROLES[role]]
    return tuple(sum(c[k] for c in cols) / len(cols) for k in range(3))


def materials_of(P):
    """(theme, role) -> (linear colour, roughness) for every primitive the
    world builds: what build() makes a material instance of."""
    out = {}
    for p in P["scenery"]:
        if p.get("mesh") or p["kind"] not in ROLE_OF_KIND:
            continue
        theme, role = theme_of(p, P), ROLE_OF_KIND[p["kind"]]
        out[(theme, role)] = (role_colour(theme, role), ROLE_ROUGH[role])
    return out


def _browser_grounds():
    """The browser's ground pair per place, read from the exported data
    (check 27): Content/Data/DT_Colors.csv's Theme_<Place>_Ground0 / 1,
    which `Tools/export/export.mjs` writes from assets/themes.js. It read
    index.html's THEME.<theme>.ground until 2026-10-03; the places' colours
    left index.html for themes.js on 2026-10-02 and this crashed on it."""
    import csv
    rows = {r["Name"]: r["Hex"].lower() for r in csv.DictReader(open(COLORS_CSV, encoding="utf-8"))}
    got = {}
    for theme in THEME_GROUND:
        pair = tuple(rows.get("Theme_%s_Ground%d" % (theme, i)) for i in (0, 1))
        assert all(pair), "DT_Colors.csv has no Theme_%s_Ground0/1" % theme
        got[theme] = pair
    return got


# the air's chroma, read at luminance 0.25 (SOUQ.tint_of): the palette's fog
# #3A2535 is 31 (hue 334), the old navy air 24 (hue 277). Under the low end
# it is a grey haze, over the high end a coloured smoke.
AIR_CHROMA = (10.0, 60.0)


def air_miss(c):
    """Why the fog colour `c` (linear) is not the palette's dark plum, or
    None: its hue must lie in SOUQ.HUES["light"] (mauve to rose) with the
    chroma of a plum, not a grey, a navy (the old night's, hue 277) or a
    warm brown (hue 70)."""
    hue, chroma = SOUQ.tint_of(c)
    if chroma < AIR_CHROMA[0]:
        return "the air's chroma is %.1f (hue %.0f): a grey haze, not the palette's dark plum (%.0f-%.0f)" % (chroma, hue, *AIR_CHROMA)
    if chroma > AIR_CHROMA[1]:
        return "the air's chroma is %.1f (hue %.0f): a coloured smoke, not the palette's dark plum (%.0f-%.0f)" % (chroma, hue, *AIR_CHROMA)
    if not SOUQ.in_hues(hue, SOUQ.HUES["light"]):
        return "the air is hue %.0f (chroma %.1f), not the palette's dark plum (hue %.0f-%.0f): not a navy, not a warm brown" \
            % (hue, chroma, *SOUQ.HUES["light"])
    return None


def water_miss(c):
    """Why the water colour `c` (linear) is not the world's teal-green, or
    None: it needs a stone's chroma (SOUQ.STONE_CHROMA: a grey has no hue, and
    reads as one inside any window) and a hue in WATER_HUES (SOUQ.tint_of)."""
    hue, chroma = SOUQ.tint_of(c)
    if chroma < SOUQ.STONE_CHROMA:
        return "the water is grey (chroma %.1f, under %.0f): not the world's teal-green (hue %.0f-%.0f)" \
            % (chroma, SOUQ.STONE_CHROMA, *WATER_HUES)
    if not SOUQ.in_hues(hue, WATER_HUES):
        navy = abs((hue - OLD_SLATE_HUE + 180.0) % 360.0 - 180.0) <= 30.0
        return "the water is hue %.0f (chroma %.1f), not the world's teal-green (hue %.0f-%.0f)%s" \
            % (hue, chroma, *WATER_HUES, ": not the old navy slate (%.0f)" % OLD_SLATE_HUE if navy else "")
    return None


# ------------------------------------------------------------------ check
def check(P):
    """The same discipline Tools/fab/lay_out_world.py holds its layout to,
    over a world that now has ground under it as well as actors on it."""
    D = P["districts"]
    keys = list(D)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            da, db = D[a], D[b]
            gap = (math.hypot(da["ox"] - db["ox"], da["oy"] - db["oy"])
                   - reach_of(da["stage"]) - reach_of(db["stage"]))
            assert gap > 0, "districts %d and %d overlap" % (a, b)

    # The souq is proven by build_souq.py's own check, over the plan this
    # world made of it (souq() has already held its fights, gate and doors
    # to this world's to the centimetre).
    for idx, d in D.items():
        if "souq" in d:
            SOUQ.check(d["souq"], against_levels=False)

    # The island is proven by the island's own check, in its own frame, with
    # the bearings this world gave its doors: its ruins off the street, off
    # the fights and on the stone; every jetty whole from the stone to its
    # exit; every exit on the rim at its bearing; every animal on the ground
    # it belongs to. And nothing of it stands on a neighbour.
    for idx, d in D.items():
        if "island" not in d:
            continue
        ISL.check(d["island"])
        # Measured from the pieces themselves, water included, and held to
        # the same clear GAP the ring keeps between any two districts.
        for p in P["scenery"]:
            if p["district"] != idx:
                continue
            half = max(p["sx"], p["sy"]) * 0.5
            for j, o in D.items():
                if j != idx:
                    assert math.hypot(p["x"] - o["ox"], p["y"] - o["oy"]) >= \
                        o["extent"] + half + GAP - 1.0, \
                        "the island's %s is not clear of %s" % (p["kind"], o["stage"]["Name"])

    check_boat(P)

    # Nothing solid stands on the street, in a fight, or off its district.
    on_street = in_fight = off_edge = 0
    for p in P["scenery"]:
        if not p["solid"] or p["district"] is None or p["kind"] == "ground":
            continue
        d = D[p["district"]]
        if "island" in d or "souq" in d:
            continue                      # proven above, by that place's own rules
        lx, ly = p["x"] - d["ox"], p["y"] - d["oy"]
        if math.hypot(lx, ly) > d["extent"] + 1.0:
            off_edge += 1
        half = max(p["sx"], p["sy"]) * 0.5
        if p["kind"] != d["vocab"]["rim"]:
            if dist_to_path(d["path"], lx, ly) < STREET_HALF_WIDTH + half:
                on_street += 1
            if any(math.hypot(s["x"] - lx, s["y"] - ly) < s["r"] for s in d["sites"]):
                in_fight += 1
    assert off_edge == 0, "%d things stand off the edge of their district" % off_edge
    assert on_street == 0, "%d things stand in the street" % on_street
    assert in_fight == 0, "%d things stand where a fight happens" % in_fight

    # The street lamps: every themed district has them, and none stands in a
    # parked car (the streets, fights and edge are held above, as any solid).
    for idx, d in D.items():
        if "souq" in d or "island" in d:
            continue
        mine = [p for p in P["scenery"] if p["district"] == idx and p["kind"] in ("lamp", "lantern")]
        length = sum(math.hypot(d["path"][i][0] - d["path"][i - 1][0], d["path"][i][1] - d["path"][i - 1][1])
                     for i in range(1, len(d["path"])))
        assert len(mine) >= 0.5 * length / LAMP["every"], "%s has %d street lamps for %.0f m of street" % (
            d["stage"]["Name"], len(mine), length / 100.0)
        parked = [c["rect"] for c in P["cars"] if c["district"] == idx]
        hit = sum(any(SOUQ._rect_dist(p["x"], p["y"], r) < p["sx"] * 0.5 for r in parked) for p in mine)
        assert hit == 0, "%d street lamps stand in a parked car" % hit

    # Every way out is a gap in its own rim, or it cannot be walked through.
    blocked = 0
    for idx, d in D.items():
        for dx, dy, *_ in d["doors"]:
            for p in P["scenery"]:
                if p["district"] != idx or p["kind"] != d["vocab"]["rim"]:
                    continue
                if math.hypot(p["x"] - d["ox"] - dx, p["y"] - d["oy"] - dy) < 400.0:
                    blocked += 1
    assert blocked == 0, "%d ways out are walled up" % blocked

    # Nothing you can walk on is laid over a hole: every piece of paving
    # stands either on a district's own ground disc or on the strip carried
    # under a road between two of them.
    grounds = [p for p in P["scenery"] if p["kind"] == "ground"]
    discs = [(p["x"], p["y"], p["sx"] * 0.5) for p in grounds if p["shape"] == "disc"]
    discs += [(p["x"], p["y"], p["sx"] * 0.5) for p in P["scenery"] if p["kind"] == "plateau"]
    strips = [(p["x"], p["y"], p["sx"] * 0.5, p["sy"] * 0.5, math.radians(p["yaw"]))
              for p in grounds if p["shape"] == "box"]
    floating = 0
    for p in P["scenery"]:
        if p["solid"] or p["kind"] in ("ground", "shallows", "sea"):
            continue                      # paving is the only walkable thing
        if any(math.hypot(p["x"] - cx, p["y"] - cy) <= r for cx, cy, r in discs):
            continue
        on_strip = False
        for sx, sy, half_len, half_wide, ang in strips:
            dx, dy = p["x"] - sx, p["y"] - sy
            along = dx * math.cos(ang) + dy * math.sin(ang)
            across = -dx * math.sin(ang) + dy * math.cos(ang)
            if abs(along) <= half_len and abs(across) <= half_wide:
                on_strip = True
                break
        if not on_strip:
            floating += 1
    assert floating == 0, "%d pieces of paving are laid over nothing" % floating

    # And the doorways pair up.
    names = {a["name"] for a in P["actors"] if a["kind"] == "Exit"}
    for a in P["actors"]:
        if a["kind"] == "Exit":
            assert a["props"]["DestinationExit"] in names, a["name"]

    # --- the night, 2026-09-28 -------------------------------------------
    # 28. no primitive builds engine-grey: every one resolves to a role
    grey = {}
    for p in P["scenery"]:
        if not p.get("mesh") and p["kind"] not in ROLE_OF_KIND:
            grey[p["kind"]] = grey.get(p["kind"], 0) + 1
    assert not grey, ", ".join("%d %ss" % (n, k) for k, n in sorted(grey.items())) + " would build engine-grey"
    # 29. every district's palette is in the souq's weathered band, over the ink,
    #     and the palette's stone in hue and chroma, its theme's family: not a
    #     grey, a brown mud, a navy or a magenta (it was "R/B at most 1.50:
    #     brown mud, not soot stone" until 2026-11-19, which the palette's own
    #     ground -- R/B 1.69 -- would fail); the water the world's teal-green
    if not SOUQ.REALISTIC:        # 29-30 hold the night palette
        floor = SOUQ.ink_floor()
        for (theme, role), (col, _r) in sorted(materials_of(P).items(), key=str):
            y = SOUQ._luma(col)
            if role == "iron":
                continue                                   # the souq's iron, held by its own check
            assert y >= floor - 1e-9, "%s's %s is %.4f, as dark as the ink (floor %.3f)" % (theme, role, y, floor)
            assert y <= SOUQ.WEATHER["hi"], "%s's %s is %.3f, paler than weathered stone (at most %.2f)" % (theme, role, y, SOUQ.WEATHER["hi"])
            pur = 1.0 - min(col) / max(max(col), 1e-9)
            assert pur <= 0.55, "%s's %s is %.2f pure: paint, not stone" % (theme, role, pur)
            if role == "water":
                why = water_miss(col)
            else:
                assert theme in THEME_FAMILY, "%s has no stone family (THEME_FAMILY)" % theme
                why = SOUQ.stone_miss(col, "%s's %s" % (theme, role), THEME_FAMILY[theme])
            assert why is None, why
        # 30. the way through reads: in every district its paving is lighter than its ground
        for idx, d in D.items():
            theme = d["stage"]["Theme"]
            if theme == "Souq":
                continue                                   # the souq's street is flagstone meshes, its own check's
            k = SOUQ._luma(role_colour(theme, "paving")) / SOUQ._luma(role_colour(theme, "ground"))
            assert k >= WAY_THROUGH, "the way through %s does not read: its paving is %.2fx its ground (at least %.2f)" \
                % (d["stage"]["Name"], k, WAY_THROUGH)
    # 27. THEME_GROUND is the browser's
    for theme, pair in _browser_grounds().items():
        assert tuple(h.lower() for h in THEME_GROUND[theme]) == pair, \
            "THEME_GROUND %s is %s, not the browser's %s (DT_Colors.csv Theme_%s_Ground0/1)" % (theme, THEME_GROUND[theme], pair, theme)
    # 32. the fog is the look's air, a dark plum; the moon the palette's
    # dusty mauve, and hard. WORLD_RIG takes
    # its fog from LOOK["LEVEL_AIR"] and its start from LOOK["LEVEL_AIR_NEAR_CM"] by
    # construction, so what this guards is the day someone types a colour or
    # a distance into WORLD_RIG instead (as the warm-fog and fog-from-afar
    # sabotages do): the world and the grade would then be two airs. It is
    # the ONE fog-hue check (MERGE 2026-09-28): anime_look reads WORLD_RIG
    # for its own rig checks (angle, sky) and has no fog-hue check of its own.
    # Until 2026-11-19 it also held the fog and the moon COLD ("the moon is
    # cold, only fire is warm", B/R at least 1.4); the palette's moon has B/R
    # 0.96, so the rule is the palette's hue now (SOUQ.moon_miss, air_miss).
    r = WORLD_RIG; haze = LOOK["LEVEL_AIR"]
    nf, nh = [c / sum(r["fog"]) for c in r["fog"]], [c / sum(haze) for c in haze]
    off = max(abs(a - b) / b for a, b in zip(nf, nh))
    assert off <= 0.03, "the fog's hue is %.0f %% off the look's air (LEVEL_AIR %s): two airs" % (off * 100.0, haze)
    assert abs(r["fog_start"] - LOOK["LEVEL_AIR_NEAR_CM"]) < 1e-6, "the fog starts at %.0f cm, the look's air at %.0f" \
        % (r["fog_start"], LOOK["LEVEL_AIR_NEAR_CM"])
    why = SOUQ.moon_miss(r["sun"])
    assert why is None, "the world's light: " + why
    why = air_miss(r["fog"])
    assert why is None, why
    assert r["angle"] <= 1.0, "the moon is soft (%.1f degrees): its shadows smear under the cel cut" % r["angle"]
    # 33. the light budget, every district: the souq, the derived, their doors
    B = SOUQ.NIGHT["budget"]
    for idx, d in D.items():
        Q = d.get("night") or (SOUQ.night_of(d["souq"]) if "souq" in d else None)
        if Q is None:
            continue                                   # the island: moonlight only (a named follow-up)
        lights = Q["fires"] + Q["door_fires"] + Q["lanterns"]
        shadowed = sum(1 for l in lights if l["shadow"]); smoke = sum(1 for l in lights if l.get("smoke"))
        assert len(lights) <= B["lights"] and shadowed <= B["shadowed"] and smoke <= B["smoke"], \
            "%s has %d lights, %d shadowed, %d smoke volumes: over the budget %d / %d / %d" \
            % (d["stage"]["Name"], len(lights), shadowed, smoke, B["lights"], B["shadowed"], B["smoke"])
    # 31. every derived district's night, by the souq's rules (12-17), and
    #     its fires off the paving and out of every block
    for idx, d in D.items():
        if "night" not in d:
            continue
        Q = d["night"]
        SOUQ.check_night(Q, off_street=True, rig=WORLD_RIG)
        blocks = [p for p in P["scenery"] if p["district"] == idx and p["solid"] and not p.get("fire")
                  and p["kind"] not in ("ground", d["vocab"]["rim"])]
        for f in Q["fires"] + Q["door_fires"]:
            for a, b, w in SOUQ._spurs(Q):
                assert SOUQ._seg_dist(f["x"], f["y"], a, b) >= w + f["half"], \
                    "%s: a %s stands on the paving out to a site or a door" % (Q["name"], f["kind"])
            for p in blocks:
                assert math.hypot(p["x"] - d["ox"] - f["x"], p["y"] - d["oy"] - f["y"]) >= max(p["sx"], p["sy"]) * 0.5 + f["half"], \
                    "%s: a %s stands inside a %s" % (Q["name"], f["kind"], p["kind"])

    # 35. the System's portals (build_gates): every gate wears its kind's,
    #     the arena's door its own and no street exit one -- one arena door
    #     in the whole world -- the door's portal across its way clear of its
    #     district's fights and of the fires beside the door
    def _fires_of(a):
        d = D[a["props"]["From"]]
        Q = d.get("night") or (SOUQ.night_of(d["souq"]) if "souq" in d else None)
        return [(d["ox"] + f["x"], d["oy"] + f["y"], f["half"]) for f in (Q["door_fires"] if Q else [])]
    miss = GATES.placement_misses(
        P["actors"], P["stages"],
        middle=lambda a: (D[a["props"]["From"]]["ox"], D[a["props"]["From"]]["oy"]),
        fights=lambda a: [(D[a["props"]["From"]]["ox"] + s["x"], D[a["props"]["From"]]["oy"] + s["y"], s["r"])
                          for s in D[a["props"]["From"]]["sites"] if s["kind"] == "wave"],
        solids=_fires_of, expect_doors=1, where="the world: ")
    assert not miss, miss[0]

    # 34. the parked cars (park_cars.py): at the kerb, out of every fight,
    #     fire, block, spur, rim and way out, the lane left, and cars.json
    #     the tables' own
    n_cars = PARK.check(P)

    # 36. the repair kits
    check_kits(P)

    print("checked: no district overlaps another, nothing solid stands in a street or a")
    print("fight or off an edge, every way out is a gap in its own rim, and every")
    print("doorway opens onto the one that answers it. The island passes its own")
    print("checks at the bearings this world gives it, and stands on no neighbour.")
    print("The night: no primitive builds engine-grey, every district's colours are the browser's")
    print("grounds in the weathered band over the ink and the palette's rose-umber or mauve, every way through reads, the fog is the")
    print("look's air, a dark plum, under a hard mauve moon, and every district's fires light its fights and doors in pools,")
    print("within the light budget.")
    print("The cars: %d parked, every one at its kerb, clear of every fight, fire, block and way out." % n_cars)
    print("The repair kits: one in each of the %d districts, on the street, clear of every fight, gate and door." % len(P["order"]))
    print("The portals: every gate wears its kind's, the one arena door its own, clear of every fight and fire.")


# ------------------------------------------------------------------ bite
def bite(verbose=True):
    """Every check here proved to bite, run as `python3 build_world.py
    --bite`: each case breaks one thing (a table for the whole plan, or the
    plan after it is made) and the check meant to catch it must say so in
    its own words. The first three are the sabotages this file's checks were
    once proved with by hand (CLAUDE.md, "The game is played on one seamless
    world"); the rest guard the night (27-33)."""
    import io
    import contextlib
    cases = []
    G, T, R = globals(), THEME_GROUND, WORLD_RIG
    stages, world = load()
    # the unbroken world has to pass first, or no sabotage can be counted:
    # since 2026-11-19 check 32 holds the look's air (LOOK["LEVEL_AIR"]) to the
    # palette's plum, so a look still on the old navy fails every case at it,
    # and check 34 holds cars.json to the weathering, so a change to that
    # needs `park_cars.py --json` before this: patch, park_cars.py --json,
    # then --bite
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            check(plan(stages, world))
    except AssertionError as e:
        print("the unbroken world fails its own check, so no sabotage can be counted: %s" % e)
        return False

    def case(label, expect, tables=(), mutate=None, forbid=None):
        """`forbid`: text the message must not hold (a clause said where it should not be)."""
        with SOUQ._override(list(tables)):
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    P = plan(stages, world)
                    if mutate:
                        mutate(P)
                    check(P)
                    cases.append((label, False, "did not bite"))
                except AssertionError as e:
                    cases.append((label, expect in str(e) and not (forbid and forbid in str(e)), str(e)[:110]))

    def district(P, name):
        return next(d for d in P["districts"].values() if d["stage"]["Name"] == name)

    def island_of(P):
        return next(d for d in P["districts"].values() if "island" in d)
    # --- the three sabotages this file's checks were first proved with, by hand
    case("ring measured to the island's stone", "is not clear of", [(G, "reach_of", lambda st: extent_of(st))])
    def doors_off(P):
        I = island_of(P)["island"]; side = sorted(I["bearing"])[0]; I["bearing"][side] += 10.0
    case("island doors off by 10 degrees", "wrong bearing", mutate=doors_off)
    def board_gone(P):
        I = island_of(P)["island"]
        boards = [p for p in I["scenery"] if p["kind"] == "jetty"]
        side = boards[len(boards) // 2]; ang = math.atan2(side["y"], side["x"])
        run = sorted((p for p in boards if abs(math.atan2(p["y"], p["x"]) - ang) < 0.01), key=lambda p: math.hypot(p["x"], p["y"]))
        I["scenery"].remove(run[len(run) // 2])
    case("a missing jetty board", "hole in it", mutate=board_gone)
    # --- the boat to the monkey island
    def boat_at_door(P):
        d = island_of(P); dx, dy = d["doors"][0][:2]
        d["boat"] = boat_place(d, math.degrees(math.atan2(dy, dx)))
    case("the boat at a door", "from a door", mutate=boat_at_door)
    def boat_on_rock(P):
        d = island_of(P); r = d["island"]["rocks"][0]; b = d["boat"]; b["hull"] = (r["x"], r["y"])
    case("the boat on a rock", "on a rock", mutate=boat_on_rock)
    def boat_jetty_short(P):
        P["scenery"] = [p for p in P["scenery"] if not (p["kind"] == "boat_jetty"
                        and math.hypot(p["x"] - island_of(P)["ox"], p["y"] - island_of(P)["oy"]) > island_of(P)["extent"])]
    case("the boat's jetty short", "does not reach", mutate=boat_jetty_short)
    # --- 27-30: the colours
    case("theme drift (Towers, one digit)", "not the browser's", [(T, "Towers", ("#2a3553", "#1a2136"))])
    roles = {k: v for k, v in ROLE_OF_KIND.items() if k != "barrier"}
    case("unpainted barrier", "84 barriers would build engine-grey", [(G, "ROLE_OF_KIND", roles)])
    # the weathering's curve tops out at 0.132 for a pure white source, under
    # WEATHER["hi"] (0.17), so no browser hex can reach it: the bite lowers the
    # bound to just over the palest real role (0.100) and puts a white in it
    case("pale desert", "paler than weathered stone", [(T, "Desert", ("#f4ecd8", "#e8dcc0")), (SOUQ.WEATHER, "hi", 0.11)])
    case("inky marina", "as dark as the ink", [(T, "Marina", ("#3b3350", "#050308"))])
    case("painted gym (red)", "paint, not stone", [(T, "Gym", ("#ff2000", "#c01800"))])
    # check 29's hue and chroma rules, one family and one side each. The cast turns a navy
    # hex to violet (Towers' #2a3552 weathers to hue 299), so the navy and the pinks are
    # hexes the real cast leaves at hue 283 (Towers), 338-340 (the Gym, Marina), the rest untouched
    case("olive gym (brown mud)", "a brown mud", [(T, "Gym", ("#808020", "#585810"))])
    case("magenta gym (hue 338)", "a magenta or a navy", [(T, "Gym", ("#6a3a50", "#4a2a3a"))])
    case("navy Towers (the cool stone gone blue)", "a navy or a slate", [(T, "Towers", ("#00608a", "#004868"))])
    case("pink Marina (the cool stone gone pink)", "a pink or a magenta", [(T, "Marina", ("#6a3a50", "#4a2a3a"))])
    grey = (0.08, 0.08, 0.08)
    case("grey world (no chroma at all)", "is grey", [(G, "role_colour", lambda theme, role: grey)])
    case("a theme with no stone family", "has no stone family", [(G, "THEME_FAMILY", {k: v for k, v in THEME_FAMILY.items() if k != "Gym"})])
    # the water has no stone's rule: its own window (the old slate is hue 254)
    # the message names the old navy slate only for a hue near it (the first), not for a green one (the second)
    case("navy water (the old slate)", "not the old navy slate (254)", [(G, "WATER", (0.012, 0.016, 0.020))])
    case("green water (not called navy)", "the water is hue 131", [(G, "WATER", (0.014, 0.017, 0.012))], forbid="navy")
    # the 30-degree reach of that clause is pinned from both sides: an azure 40 degrees off the slate is not called navy, a slate-blue 21 degrees off is
    case("azure water (hue 214, not called navy)", "the water is hue 214", [(G, "WATER", (0.0095, 0.0165, 0.0180))], forbid="navy")
    case("slate-blue water (hue 233, called navy)", "not the old navy slate (254)", [(G, "WATER", (0.0105, 0.0175, 0.0210))])
    case("grey water (a grey has no hue to hold)", "the water is grey", [(G, "WATER", (0.016, 0.016, 0.016))])
    # the whole world on the old cold cast: the mud goes brown (the souq's own check says so first)
    case("old cold cast (the mud goes brown)", "a brown mud", [(SOUQ.WEATHER, "cast", (0.92, 0.98, 1.08))])
    case("street as ground", "does not read", [(ROLES, "paving", (1,))])
    # --- 31: each derived district's night
    def dark_fight(P):
        Q = district(P, "BaytAlDarb")["night"]
        Q["fires"] = [f for f in Q["fires"] if f.get("site") != ("wave", 2)]
    case("dark fight (BaytAlDarb wave 3)", "wave 3 is fought by moonlight alone", mutate=dark_fight)
    def fire_on_paving(P):
        d = district(P, "BaytAlDarb")
        post = next(p for p in P["scenery"] if p.get("fire") and p["district"] == d["stage"]["Index"])
        x, y = nearest_on_path(d["path"], post["x"] - d["ox"], post["y"] - d["oy"]); post["x"], post["y"] = d["ox"] + x, d["oy"] + y
    case("fire on the paving", "things stand in the street", mutate=fire_on_paving)
    def lamp_in_car(P):
        d = district(P, "BaytAlDarb"); c = next(c for c in P["cars"] if c["district"] == d["stage"]["Index"])
        p = next(p for p in P["scenery"] if p["kind"] == "lamp" and p["district"] == d["stage"]["Index"])
        p["x"], p["y"] = c["x"], c["y"]
    case("a lamp in a parked car", "stand in a parked car", mutate=lamp_in_car)
    def no_lamps(P):
        d = district(P, "BaytAlDarb")
        P["scenery"] = [p for p in P["scenery"] if not (p["kind"] == "lamp" and p["district"] == d["stage"]["Index"])]
    case("a district without lamps", "street lamps for", mutate=no_lamps)
    def fire_on_spur(P):
        Q = district(P, "BaytAlDarb")["night"]; a, b, w = SOUQ._spurs(Q)[-1]
        f = Q["fires"][len(Q["fires"]) // 2]; f["x"], f["y"] = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
    case("fire on a door's paving", "stands on the paving out to", mutate=fire_on_spur)
    def fire_in_block(P):
        d = district(P, "BaytAlDarb"); Q = d["night"]
        b = next(p for p in P["scenery"] if p["district"] == d["stage"]["Index"] and p["kind"] == d["vocab"]["block"])
        f = Q["fires"][len(Q["fires"]) // 2]; f["x"], f["y"] = b["x"] - d["ox"], b["y"] - d["oy"]
    case("fire inside a block", "stands inside a", mutate=fire_in_block)
    # --- 32: the air and the moon
    NAVY_AIR = (0.036, 0.050, 0.088)           # the look's HAZE until 2026-11-19: the old night's air
    case("warm fog", "two airs", [(R, "fog", (0.58, 0.47, 0.38))])
    case("navy fog in the world only", "two airs", [(R, "fog", NAVY_AIR)])
    case("navy air (the look's and the world's)", "not the palette's dark plum", [(R, "fog", NAVY_AIR), (LOOK, "LEVEL_AIR", NAVY_AIR)])
    case("grey air (the look's and the world's)", "a grey haze", [(R, "fog", (0.05, 0.05, 0.05)), (LOOK, "LEVEL_AIR", (0.05, 0.05, 0.05))])
    SMOKE = (0.20, 0.01, 0.12)
    case("coloured smoke (the look's and the world's)", "a coloured smoke", [(R, "fog", SMOKE), (LOOK, "LEVEL_AIR", SMOKE)])
    case("fog from afar (15 m)", "the fog starts", [(R, "fog_start", 1500.0)])
    case("an amber sun, not the moon", "the moon is hue", [(R, "sun", (1.00, 0.88, 0.70)), (R, "angle", 8.0)])
    case("navy moon (the old night's)", "the moon is hue", [(R, "sun", (0.58, 0.68, 0.95))])
    case("neon moon", "a neon", [(R, "sun", (1.0, 0.2, 0.9))])
    case("soft moon (8 degrees)", "the moon is soft", [(R, "angle", 8.0)])
    # --- 33: the budget
    def fires_x4(P):
        Q = district(P, "AlTariqAlMasdud")["night"]; Q["fires"] = [dict(f) for f in Q["fires"] for _ in range(4)]
    case("fires x4 (AlTariqAlMasdud)", "over the budget", mutate=fires_x4)
    # --- 35: the portals
    def gate_bare(P):
        next(a for a in P["actors"] if a["kind"] == "Gate" and "Masdud" in a["name"])["props"].pop("Portal")
    case("a gate without its portal", "has no portal", mutate=gate_bare)
    def door_bare(P):
        next(a for a in P["actors"] if a["props"].get("ArenaDoor"))["props"]["ArenaDoor"] = False
    case("the arena's door without its portal", "the arena's door", mutate=door_bare)
    # --- 36: the repair kits
    def kit_of(P):
        return next(a for a in P["actors"] if a["kind"] == "RepairKit")
    def kit_lost(P): P["actors"].remove(kit_of(P))
    case("a district without its repair kit", "not one to a district", mutate=kit_lost)
    def kit_moved(at):
        def go(P):
            a = kit_of(P); d = P["districts"][a["props"]["District"]]
            x, y = at(P, d); a["x"], a["y"] = d["ox"] + x, d["oy"] + y
        return go
    case("a repair kit in a fight", "in a fight", mutate=kit_moved(lambda P, d: (d["sites"][0]["x"], d["sites"][0]["y"])))
    case("a repair kit off the street", "off the street", mutate=kit_moved(lambda P, d: (d["extent"] * 2.0, 0.0)))
    def kit_on_prop(P):                       # onto a thing that already lies in the street
        for a in P["actors"]:
            if a["kind"] != "RepairKit":
                continue
            idx = a["props"]["District"]; d = P["districts"][idx]
            for p in P["scenery"]:
                x, y = p["x"] - d["ox"], p["y"] - d["oy"]
                if p["district"] == idx and p["solid"] and dist_to_path(d["path"], x, y) <= STREET_HALF_WIDTH \
                        and max(p["sx"], p["sy"]) < 600.0 and kit_quiet(d, x, y)[0] >= KIT["from_site"] and kit_quiet(d, x, y)[1] >= KIT["from_door"]:
                    a["x"], a["y"] = p["x"], p["y"]
                    return
        raise RuntimeError("no prop in any street to put a kit on")
    case("a repair kit inside a prop", "inside something solid", mutate=kit_on_prop)
    if verbose:
        print("\n%-38s %s" % ("check", "when the world is broken"))
        for label, ok, msg in cases:
            print("  %-36s %s  %s" % (label, "BITES " if ok else "SILENT", msg))
        print("  %d of %d bite" % (sum(1 for c in cases if c[1]), len(cases)))
    return all(ok for _, ok, _ in cases)


# --------------------------------------------------------------- describe
def describe(P):
    across = P["radius"] * 2.0 + 2.0 * max(d["extent"] for d in P["districts"].values())
    print("\nAL-HALQA, one map: %d districts round the arena, %.0f m across"
          % (len(P["districts"]), across / 100.0))
    print("%d scenery pieces, %d gameplay actors, %d animals on the island\n"
          % (len(P["scenery"]), len(P["actors"]), len(P["animals"])))
    print("  district            middle                 across   street  blocks   rim")
    for idx in [P["arena"]] + P["order"]:
        d = P["districts"][idx]
        mine = [p for p in P["scenery"] if p["district"] == idx]
        rim = d["vocab"]["rim"]
        paving_n = sum(1 for p in mine if p["kind"] in (d["vocab"]["paving"], "street"))
        rim_n = sum(1 for p in mine if p["kind"] == rim)
        block_n = sum(1 for p in mine if p["solid"] and p["kind"] not in
                      ("ground", rim, "plateau", "beach", "jetty", "boat_jetty", "banner", "crate", "barrel"))
        print("  %-18s (%8.0f, %8.0f) %7.0f m %7d %7d %5d"
              % (d["stage"]["Name"], d["ox"], d["oy"], d["extent"] * 2.0 / 100.0,
                 paving_n, block_n, rim_n))
    roads = sum(1 for p in P["scenery"] if p.get("road") and p["kind"] == "ground")
    print("\n  %d roads between districts, each with ground carried under it" % roads)
    # the night, per district
    print("\n  the night (moon %.3f lux on the ground; a brazier %.0f cd, a pyre %.0f cd):"
          % (SOUQ.moon_ue(WORLD_RIG), SOUQ.candela(SOUQ.intensity("brazier"), WORLD_RIG), SOUQ.candela(SOUQ.intensity("pyre"), WORLD_RIG)))
    print("  district            fires doors lanterns lights shadowed  lit   dark run  fights (x moon)")
    total = 0
    for idx in [P["arena"]] + P["order"]:
        d = P["districts"][idx]
        Q = d.get("night") or (SOUQ.night_of(d["souq"]) if "souq" in d else None)
        if Q is None:
            print("  %-18s  moonlight only (the island: a named follow-up)" % d["stage"]["Name"]); continue
        st = SOUQ.check_night(Q, off_street="night" in d, rig=WORLD_RIG)
        light = [SOUQ.ground_light(Q["fires"] + Q["door_fires"], s["x"], s["y"]) for s in Q["sites"]]
        total += st["fires"] + st["door_fires"]
        print("  %-18s %5d %5d %8d %6d %8d %4.0f %%  %5d m   %.2f-%.2f"
              % (d["stage"]["Name"], st["fires"], st["door_fires"], len(Q["lanterns"]), st["lights"], st["shadowed"],
                 st["lit"] * 100.0, st["dark_run_m"], min(light), max(light)))
    print("  %d fires in all" % total)
    mats = materials_of(P)
    print("\n  %d material instances of M_World_Prim, (theme, role) -> linear luma:" % len(mats))
    for theme in sorted({t for t, _ in mats}):
        print("    %-10s " % theme + ", ".join("%s %.3f" % (r, SOUQ._luma(c)) for (t, r), (c, _) in sorted(mats.items()) if t == theme))
    kinds = {}
    for p in P["scenery"]:
        kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
    print("\n  what it is made of: " +
          ", ".join("%s %d" % (k, n) for k, n in sorted(kinds.items(), key=lambda kv: -kv[1])))


def draw(P, path):
    """A top-down picture of the world, to check it by eye."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("(PIL not available; no picture)"); return
    D = P["districts"]
    reach = P["radius"] + max(d["extent"] for d in D.values()) + 2000.0
    W = 1600
    scale = W / (reach * 2.0)
    H = W
    im = Image.new("RGB", (W, H), (16, 15, 14))
    g = ImageDraw.Draw(im)
    def to(x, y): return (W / 2 + x * scale, H / 2 - y * scale)

    for p in P["scenery"]:                      # the ground under the roads
        if p["kind"] != "ground" or p["shape"] != "box":
            continue
        ang = math.radians(p["yaw"])
        hx, hy = p["sx"] * 0.5, p["sy"] * 0.5
        corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        pts = [to(p["x"] + cx * math.cos(ang) - cy * math.sin(ang),
                  p["y"] + cx * math.sin(ang) + cy * math.cos(ang)) for cx, cy in corners]
        g.polygon(pts, fill=(26, 25, 22))
    for idx, d in D.items():
        ox, oy, E = d["ox"], d["oy"], d["extent"]
        if "island" in d:
            # water, beach and stone, outside in, as the island draws itself
            for p in sorted((p for p in P["scenery"] if p["district"] == idx
                             and p["shape"] == "disc"), key=lambda p: -p["sx"]):
                r = p["sx"] * 0.5
                col = {"shallows": (26, 50, 44), "beach": (110, 98, 76),
                       "plateau": (74, 70, 62)}[p["kind"]]
                g.ellipse([to(ox - r, oy + r), to(ox + r, oy - r)], fill=col)
            continue
        # ground
        g.ellipse([to(ox - E, oy + E), to(ox + E, oy - E)], fill=(30, 28, 25),
                  outline=(70, 62, 52))
    # scenery
    for d in D.values():                        # the souq's street is one mesh: draw its segments
        if "souq" in d:
            for seg in d["souq"]["street"]:
                (ax, ay), (bx, by) = seg["a"], seg["b"]
                n = max(1, int(math.hypot(bx - ax, by - ay) / PAVING_STEP))
                for k in range(n + 1):
                    g.point(to(d["ox"] + lerp(ax, bx, k / n), d["oy"] + lerp(ay, by, k / n)),
                            fill=(120, 108, 86))
    for p in P["scenery"]:
        if p["kind"] == "ground" or p["shape"] == "disc" or p.get("slot") == "Street":
            continue
        if p.get("slot") == "Rim":              # a wall is a line along its local X, not a blob
            ang = math.radians(p["yaw"])
            h = p["sx"] * 0.5
            g.line([to(p["x"] - math.cos(ang) * h, p["y"] - math.sin(ang) * h),
                    to(p["x"] + math.cos(ang) * h, p["y"] + math.sin(ang) * h)],
                   fill=(96, 92, 84), width=2)
            continue
        x, y = to(p["x"], p["y"])
        if p["kind"] in ("brazier", "pyre"):                  # the night's fires, orange
            g.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 140, 40))
            continue
        if not p["solid"]:
            g.point((x, y), fill=(120, 108, 86))              # paving
        else:
            r = max(1.0, p["sx"] * scale * 0.5)
            tall = p["sz"] > 1200.0
            col = (196, 154, 84) if tall else (96, 92, 84)
            g.ellipse([x - r, y - r, x + r, y + r], fill=col)
    for an in P["animals"]:
        x, y = to(an["x"], an["y"])
        g.point((x, y), fill=ISL.ANIMALS[an["species"]]["col"])
    # actors
    for a in P["actors"]:
        x, y = to(a["x"], a["y"])
        # a gate is the System's cerise #FF2E92 (it was cyan (90, 200, 255) until 2026-11-19)
        col = {"WaveDirector": (255, 255, 255), "Gate": (255, 46, 146),
               "Exit": (120, 255, 120), "PlayerStart": (255, 120, 255),
               "WaveMarker": (250, 170, 90), "Boat": (240, 220, 160), "LevelExit": (255, 230, 80),
               "RepairKit": (246, 234, 219)}[a["kind"]]
        r = 4 if a["kind"] in ("Exit", "PlayerStart", "LevelExit", "Boat") else 3
        g.ellipse([x - r, y - r, x + r, y + r], fill=col)
    for idx in [P["arena"]] + P["order"]:
        d = D[idx]
        g.text(to(d["ox"] - d["extent"] * 0.6, d["oy"] + d["extent"] + 900.0),
               d["stage"]["Name"], fill=(235, 230, 220))
    g.text((16, 16), "AL-HALQA, built rather than imported: eight districts round the arena, "
                     "street on the spiral, blocks either side, rim gapped at every way out.",
           fill=(200, 200, 200))
    g.text((16, 32), "JAZIRAT AL-HAJAR is build_island.py's island -- shallows, beach, stone, "
                     "rocks, jetties, animals -- round this world's doors.",
           fill=(200, 200, 200))
    g.text((16, 48), "The night: every fire orange -- a pyre either side of each fight, a brazier every 30 m, "
                     "two at each way out. The island is moonlit only.", fill=(200, 200, 200))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    print("drew", path)


# ----------------------------------------------------------------- editor
MAT_DIR = "/Game/Materials/World"


def _world_materials(P):
    """Inside the editor: M_World_Prim (a VectorParameter 'Base' into the
    base colour, a ScalarParameter 'Rough' into roughness), M_World_Ember
    (what burns: emissive), and one MaterialInstanceConstant of the first
    per (theme, role) the world builds -- so no primitive stands in the
    engine's default grey. Read-reviewed, not run."""
    import unreal  # noqa: E402  (only importable inside the editor)
    EAL = unreal.EditorAssetLibrary
    MEL = unreal.MaterialEditingLibrary
    AT = unreal.AssetToolsHelpers.get_asset_tools()

    def asset(name, cls, factory):
        path = "%s/%s" % (MAT_DIR, name)
        if EAL.does_asset_exist(path):
            return unreal.load_asset(path), False
        return AT.create_asset(name, MAT_DIR, cls, factory), True

    prim, new = asset("M_World_Prim", unreal.Material, unreal.MaterialFactoryNew())
    if new:
        base = MEL.create_material_expression(prim, unreal.MaterialExpressionVectorParameter, -400, 0)
        base.set_editor_property("parameter_name", "Base")
        rough = MEL.create_material_expression(prim, unreal.MaterialExpressionScalarParameter, -400, 200)
        rough.set_editor_property("parameter_name", "Rough")
        MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(prim)
    ember, new = asset("M_World_Ember", unreal.Material, unreal.MaterialFactoryNew())
    if new:
        e = SOUQ.EMBER
        col = MEL.create_material_expression(ember, unreal.MaterialExpressionConstant3Vector, -400, 0)
        col.set_editor_property("constant", unreal.LinearColor(*(e["base"] + (1.0,))))
        glow = MEL.create_material_expression(ember, unreal.MaterialExpressionConstant3Vector, -400, 200)
        glow.set_editor_property("constant", unreal.LinearColor(*tuple(c * e["strength"] for c in e["emission"]) + (1.0,)))
        MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(ember)
    # the camera's fade (Tools/look/camera_fade.py): a wall between the
    # camera and Saud dithers away, new materials or old
    import camera_fade
    if camera_fade.add_fade(prim):
        MEL.recompile_material(prim); EAL.save_loaded_asset(prim)
    if camera_fade.add_fade(ember):
        MEL.recompile_material(ember); EAL.save_loaded_asset(ember)
    mis = {}
    for (theme, role), (colour, rough) in sorted(materials_of(P).items(), key=str):
        mi, _new = asset("MI_World_%s_%s" % (theme, role), unreal.MaterialInstanceConstant,
                         unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, prim)
        MEL.set_material_instance_vector_parameter_value(mi, "Base", unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Rough", rough)
        EAL.save_loaded_asset(mi)
        mis[(theme, role)] = mi
    return mis, ember


def import_city(names):
    """Inside the editor: the city's sector meshes (Tools/blender/build_city.py)
    into /Game/Models/City, and their surfaces set as surfaces.py sets every
    other one. Read-reviewed, not run."""
    import unreal  # noqa: E402
    models = os.path.join(PROJECT, "Content", "Models", "City")
    tasks = []
    for name in names:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(models, name + ".fbx"); t.destination_path = "/Game/Models/City"
        t.automated = True; t.save = True; t.replace_existing = True
        ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = True; ui.import_textures = True
        ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        t.options = ui; tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    sys.path.insert(0, _LOOK_DIR)
    import surfaces  # noqa: E402
    surfaces.build()
    return {name: unreal.load_asset("/Game/Models/City/%s" % name) for name in names}


def import_island(names):
    """Inside the editor: the monkey island's prop meshes
    (Tools/blender/build_island_props.py) into /Game/Models/Island, their
    surfaces set by surfaces.py. Read-reviewed, not run."""
    import unreal  # noqa: E402
    models = os.path.join(PROJECT, "Content", "Models", "Island")
    tasks = []
    for name in names:
        if unreal.EditorAssetLibrary.does_asset_exist("/Game/Models/Island/%s" % name):
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(models, name + ".fbx"); t.destination_path = "/Game/Models/Island"
        t.automated = True; t.save = True; t.replace_existing = True
        ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = True; ui.import_textures = True
        ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        t.options = ui; tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
        sys.path.insert(0, _LOOK_DIR)
        import surfaces  # noqa: E402
        surfaces.build()
    return {name: unreal.load_asset("/Game/Models/Island/%s" % name) for name in names}


def build(P):
    import unreal  # noqa: E402  (only importable inside the editor)

    ELL = unreal.EditorLevelLibrary
    EAL = unreal.EditorAssetLibrary
    mesh = {k: unreal.load_asset("/Engine/BasicShapes/%s" % v)
            for k, v in ISL.MESHES.items()}
    cube = mesh["box"]

    tables = {}
    for t in ("DT_Stages", "DT_Fighters", "DT_Attacks"):
        p = "%s/%s" % (DATA_DIR, t)
        tables[t] = unreal.load_asset(p) if EAL.does_asset_exist(p) else None
        if not tables[t]:
            unreal.log_warning("%s is not imported yet; the directors will be placed without it." % t)

    path = "%s/%s" % (MAPS_DIR, LEVEL_NAME)
    unreal.log("Building %s" % path)
    ELL.new_level(path)

    def spawn(cls, name, x, y, z, yaw=0.0, folder=None):
        # unreal.Rotator's positional order is (roll, pitch, yaw) -- named, so
        # a yaw cannot land in the pitch. Until 2026-09-23 it was
        # Rotator(0, yaw, 0), which would have tipped every turned block,
        # wall and road of the world onto its side.
        a = ELL.spawn_actor_from_class(cls, unreal.Vector(x, y, z),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.set_actor_label(name)
        a.set_folder_path("%s/%s" % (FOLDER, folder or "World"))
        return a

    # every primitive in its theme's colour (2026-09-28): the engine's grey
    # is six to eight times paler than the souq's stone
    mis, ember = _world_materials(P)

    def piece(name, shape, x, y, z, sx, sy, sz, yaw, solid, folder, material=None):
        a = spawn(unreal.StaticMeshActor, name, x, y, z, yaw, folder=folder)
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        comp.set_static_mesh(mesh[shape])
        a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
        a.set_mobility(unreal.ComponentMobility.STATIC)
        if material is not None:
            comp.set_material(0, material)
        if not solid:
            comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return a

    island_folder = {"shallows": "Island/Water", "beach": "Island/Ground",
                     "plateau": "Island/Ground", "rock": "Island/Rocks",
                     "jetty": "Island/Ways", "boat_jetty": "Boat", "paving": "Island/Street"}

    # --- the souq's own meshes, imported from Content/Models/Souq the way
    #     build_souq.py imports them for its level
    souq_names = sorted({p["mesh"] for p in P["scenery"] if p.get("mesh")})
    if souq_names:
        mesh.update(SOUQ.import_meshes(souq_names))

    # --- the seven city districts as real 3D (2026-10-03,
    #     Tools/blender/build_city.py): a district's buildings are its
    #     sector meshes, placed at its middle; the plots' cubes stay where
    #     they were as invisible collision, so the game collides with
    #     exactly what it did and the meshes collide with nothing
    city_json = os.path.join(PROJECT, "Content", "Models", "City", "City_placement.json")
    city = json.load(open(city_json)) if os.path.exists(city_json) else None
    covered = {c["row"] for c in city["plots"]} if city else set()
    if city:
        mesh.update(import_city(sorted(city["sectors"])))
        for name, sec in sorted(city["sectors"].items()):
            d = city["districts"][sec["district"]]
            a = spawn(unreal.StaticMeshActor, name, d["x"], d["y"], GROUND_Z, 0.0, folder="City/%s" % sec["district"])
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            c.set_static_mesh(mesh[name])
            a.set_mobility(unreal.ComponentMobility.STATIC)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

    # --- the place
    for i, p in enumerate(P["scenery"]):
        if p.get("mesh"):
            if p["slot"] == "Gates":
                continue                # the souq's AbilityGate carries its wall, below
            a = spawn(unreal.StaticMeshActor, "%s_%d" % (p["mesh"], i), p["x"], p["y"], p["z"],
                      p["yaw"], folder="Souq/%s" % p["slot"])
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            c.set_static_mesh(mesh[p["mesh"]])
            a.set_actor_scale3d(unreal.Vector(*p["scale"]))
            a.set_mobility(unreal.ComponentMobility.STATIC)
            if p["slot"] in ("Street", "Ground"):
                c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
            if p["slot"] in SOUQ.NO_COLLISION:
                c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            continue
        if p["district"] is not None and "island" in P["districts"][p["district"]]:
            folder = island_folder.get(p["kind"], "Island/Ruins")
        else:
            folder = ("Ground" if p["kind"] == "ground" else
                      ("Street" if not p["solid"] else "Structures"))
        mi = mis.get((theme_of(p, P), ROLE_OF_KIND.get(p["kind"])))
        if p.get("fire"):
            folder = "Night"
        a = piece("%s_%d" % (p["kind"], i), p["shape"], p["x"], p["y"], p["z"],
                  p["sx"], p["sy"], p["sz"], p.get("yaw", 0.0), p["solid"], folder, mi)
        if i in covered:
            # a city plot: its building is the sector mesh; the cube is its collision
            a.set_actor_hidden_in_game(True)
            a.get_component_by_class(unreal.StaticMeshComponent).set_visibility(False)
            a.set_folder_path("%s/City/Collision" % FOLDER)
        if p.get("fire"):
            # the fire's top: an ember bed on the post's cap
            piece("%s_%d_embers" % (p["kind"], i), "disc", p["x"], p["y"], p["z"] + p["sz"] * 0.5 + 1.0,
                  p["sx"] * 0.9, p["sy"] * 0.9, 2.0, 0.0, False, folder, ember)

    # --- the island's animals, as build_island.py makes them: one empty
    #     actor per animal with its parts attached, ambient only
    for i, an in enumerate(P["animals"]):
        label = "%s_%02d" % (an["species"], i)
        folder = "Island/Animals/%s" % an["species"]
        root = spawn(unreal.Actor, label, an["x"], an["y"], an["z"], an["yaw"], folder=folder)
        try:
            root.set_actor_tag(0, unreal.Name("Ambient"))
        except Exception:
            pass                       # tags are set differently across versions
        for part in ISL.animal_pieces(an):
            bit = piece("%s_%s" % (label, part["slot"]), part["shape"],
                        part["x"], part["y"], part["z"], part["sx"], part["sy"], part["sz"],
                        part["yaw"], False, folder)
            bit.attach_to_actor(root, "", unreal.AttachmentRule.KEEP_WORLD,
                                unreal.AttachmentRule.KEEP_WORLD,
                                unreal.AttachmentRule.KEEP_WORLD, False)

    souq_gate = {}
    for d in P["districts"].values():
        if "souq" in d and d["souq"]["gate"]:
            g = dict(d["souq"]["gate"])
            g["x"] += d["ox"]; g["y"] += d["oy"]
            souq_gate["%s_gate1" % d["stage"]["Name"]] = g

    # --- the game in it. These must exist wherever the player is, so they
    #     are the one thing here World Partition may not stream out.
    portals = GATES.import_meshes()          # the System's portals and their material
    sys.path.insert(0, os.path.join(HERE, "..", "blender"))
    from build_repair_kit import import_mesh as import_kit      # Tools/blender/build_repair_kit.py
    kit_mesh = import_kit()
    made = {}
    for a in P["actors"]:
        k, pr = a["kind"], a["props"]
        if k == "WaveDirector":
            act = spawn(unreal.WaveDirector, a["name"], a["x"], a["y"], a["z"], folder="Directors")
            act.set_editor_property("stage_row", unreal.Name(pr["StageRow"]))
            if tables["DT_Stages"]:   act.set_editor_property("stage_table", tables["DT_Stages"])
            if tables["DT_Fighters"]: act.set_editor_property("fighter_table", tables["DT_Fighters"])
            if tables["DT_Attacks"]:  act.set_editor_property("attack_table", tables["DT_Attacks"])
        elif k == "PlayerStart":
            act = spawn(unreal.PlayerStart, a["name"], a["x"], a["y"], a["z"], folder="Directors")
        elif k == "WaveMarker":
            act = spawn(unreal.StaticMeshActor, a["name"], a["x"], a["y"], a["z"], folder="Markers")
            act.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(cube)
            act.set_actor_scale3d(unreal.Vector(1.2, 1.2, 0.04))
        elif k == "Gate":
            act = spawn(unreal.AbilityGate, a["name"], a["x"], a["y"], a["z"], folder="Gates")
            act.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(cube)
            act.set_actor_scale3d(unreal.Vector(1.6, 0.6, 3.0))
            act.set_editor_property("gate_type", getattr(unreal.GateType, pr["GateType"].upper()))
            act.set_editor_property("reward_ability", getattr(unreal.Ability, _enum_name(pr["RewardAbility"])))
            act.set_editor_property("reward_experience", int(pr["RewardExperience"]))
            act.set_editor_property("gate_id", unreal.Name(pr["GateId"]))
            wall = souq_gate.get(pr["GateId"])
            if wall:
                # the souq's gate is its cracked wall, not a cube: the wall's
                # origin is its foot, where the cube's was its centre
                act.set_actor_location(unreal.Vector(wall["x"], wall["y"], 0.0), False, False)
                act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=wall["yaw"]), False)
                act.set_actor_scale3d(unreal.Vector(*wall["scale"]))
                act.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(mesh[wall["mesh"]])
            # its portal: the cube's origin is the box's middle, the wall's its foot
            GATES.attach_gate(act, pr["GateType"], portals, foot=bool(wall))
        elif k == "Boat":
            boat = import_island([pr["Mesh"]])[pr["Mesh"]]
            act = spawn(unreal.StaticMeshActor, a["name"], a["x"], a["y"], a["z"], pr["Yaw"], folder="Boat")
            act.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(boat)
            act.set_mobility(unreal.ComponentMobility.STATIC)
        elif k == "RepairKit":
            act = spawn(unreal.RepairKit, a["name"], a["x"], a["y"], a["z"], folder="RepairKits")
            act.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(kit_mesh)
        elif k == "LevelExit":
            act = spawn(unreal.AreaExit, a["name"], a["x"], a["y"], a["z"], folder="Boat")
            act.set_editor_property("destination_level", unreal.Name(pr["DestinationLevel"]))
            act.set_editor_property("destination_stage", unreal.Name(pr["DestinationStage"]))
            act.set_editor_property("arrive_at", getattr(unreal.AreaSide, pr["ArriveAt"].upper()))
        elif k == "Exit":
            act = spawn(unreal.AreaExit, a["name"], a["x"], a["y"], a["z"], folder="Exits")
            act.set_editor_property("side", getattr(unreal.AreaSide, pr["Side"].upper()))
            act.set_editor_property("destination_stage", unreal.Name(pr["DestinationStage"]))
            act.set_editor_property("required_ability", getattr(unreal.Ability, _enum_name(pr["RequiredAbility"])))
            act.set_editor_property("after_cleared_stage", unreal.Name(pr["AfterClearedStage"]))
            if pr.get("ArenaDoor"):
                GATES.attach_door(act, portals)
            made[a["name"]] = act
        else:
            continue
        # (a repair kit too: one streamed out and in again would be back after he took it)
        if k in ("WaveDirector", "PlayerStart", "Gate", "Exit", "LevelExit", "RepairKit"):
            try:
                act.set_editor_property("is_spatially_loaded", False)
            except Exception:
                pass

    for a in P["actors"]:
        if a["kind"] == "Exit":
            made[a["name"]].set_editor_property("destination_exit", made[a["props"]["DestinationExit"]])

    # --- one moon over the whole ring (realistic: one late-afternoon sun)
    real = SOUQ.REALISTIC
    r = DAY_RIG if real else WORLD_RIG
    sun = spawn(unreal.DirectionalLight, "Moon", 0, 0, 20000, folder="Lighting")
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=r["pitch"], yaw=r["yaw"]), False)
    light = sun.get_component_by_class(unreal.DirectionalLightComponent)
    light.set_intensity(r["lux"])
    light.set_light_color(unreal.LinearColor(*r["sun"]))
    light.set_editor_property("light_source_angle", r["angle"])   # the moon's disc: hard shadows
    light.set_editor_property("atmosphere_sun_light", True)
    sky = spawn(unreal.SkyLight, "SkyLight", 0, 0, 18000, folder="Lighting")
    sl = sky.get_component_by_class(unreal.SkyLightComponent)
    sl.set_intensity(r["sky"])
    sl.set_editor_property("real_time_capture", True)
    spawn(unreal.SkyAtmosphere, "Sky", 0, 0, 0, folder="Lighting")
    if real:                                    # fair-weather cloud; the sky light captures it too
        cloud = spawn(unreal.VolumetricCloud, "Clouds", 0, 0, 0, folder="Lighting")
        try:
            mat = unreal.load_asset(CLOUD_MATERIAL)
            if mat:
                cloud.get_component_by_class(unreal.VolumetricCloudComponent).set_editor_property("material", mat)
        except Exception as e:                  # the actor's own default material stands
            unreal.log_warning("clouds: %s" % e)
    # the exposure: fixed, the moon at MOON_TONE of Key (exposure_bias); the
    # look's own volume (USaudLookSubsystem, priority 10) sets no exposure,
    # so this one's holds under it
    post = spawn(unreal.PostProcessVolume, "Exposure", 0, 0, 0, folder="Lighting")
    post.set_editor_property("unbound", True)
    pp = post.get_editor_property("settings")
    pp.set_editor_property("override_auto_exposure_method", True)
    pp.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    pp.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    pp.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    pp.set_editor_property("override_auto_exposure_bias", True)
    pp.set_editor_property("auto_exposure_bias", r["bias"] if real else exposure_bias())
    if real:                                                # the anime look has floors of its own
        pp.set_editor_property("override_color_offset_shadows", True)
        pp.set_editor_property("color_offset_shadows", unreal.Vector4(0.0, 0.0, 0.0, r["floor"]))
    post.set_editor_property("settings", pp)
    fog = spawn(unreal.ExponentialHeightFog, "Fog", 0, 0, 0, folder="Lighting")
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fc.set_editor_property("fog_density", r["fogd"])
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*r["fog"]))
    fc.set_editor_property("start_distance", r["fog_start"])
    fc.set_editor_property("fog_height_falloff", r["fog_falloff"])
    # the air a fire lights: volumetric, and a thin low mist (AIR)
    fc.set_editor_property("enable_volumetric_fog", AIR["volumetric"] and not real)
    fc.set_editor_property("volumetric_fog_scattering_distribution", AIR["scattering"])
    fc.set_editor_property("volumetric_fog_albedo", unreal.Color(r=AIR["albedo"][0], g=AIR["albedo"][1], b=AIR["albedo"][2], a=255))
    fc.set_editor_property("volumetric_fog_extinction_scale", AIR["extinction"])
    fc.set_editor_property("volumetric_fog_start_distance", AIR["start_cm"])
    fc.set_editor_property("volumetric_fog_distance", AIR["view_m"] * 100.0)
    mist = fc.get_editor_property("second_fog_data")
    mist.set_editor_property("fog_density", 0.0 if real else AIR["mist"]["density"])
    mist.set_editor_property("fog_height_falloff", AIR["mist"]["falloff"])
    mist.set_editor_property("fog_height_offset", AIR["mist"]["offset"])
    fc.set_editor_property("second_fog_data", mist)

    # --- the night's lights, every district that has them: the souq's
    #     fires and lanterns from its own plan, a derived district's from
    #     its night; the same rows the checks proved
    night_lights = night_smoke = 0
    for d in P["districts"].values():
        Q = d.get("night") or (SOUQ.night_of(d["souq"]) if "souq" in d else None)
        if Q is None or real:       # by day no night lights are lit
            continue
        n, v = SOUQ.spawn_night(spawn, Q["fires"] + Q["door_fires"], Q["lanterns"], d["ox"], d["oy"],
                                folder="Night/%s" % d["stage"]["Name"])
        night_lights += n; night_smoke += v
    unreal.log("The night: %d lights, %d smoke volumes" % (night_lights, night_smoke))

    # --- the parked cars, as the Unity tool built them (park_cars.py)
    PARK.build_in_editor(P, spawn)

    if not ELL.save_current_level():
        unreal.log_error("Could not save %s" % path)
    else:
        unreal.log("Saved %s: %d scenery, %d animals, %d actors"
                   % (path, len(P["scenery"]), len(P["animals"]), len(P["actors"])))


def _enum_name(s):
    out = ""
    for i, c in enumerate(s):
        if c.isupper() and i and not s[i - 1].isupper():
            out += "_"
        out += c.upper()
    return out


# ------------------------------------------------------------------- main
# Runs when executed -- as a script, or exec()'d inside the editor. Skipped
# only when build_souq.py --world loads this file by its own name to read
# the souq's plan out of it.
if __name__ != "build_world":
    if "--bite" in sys.argv:
        _t0 = __import__("time").time()
        _ok = bite()
        print("  (%.0f s)" % (__import__("time").time() - _t0))
        sys.exit(0 if _ok else 1)
    _stages, _world = load()
    _plan = plan(_stages, _world)
    check(_plan)
    try:
        import unreal  # noqa: F401
        _in_editor = True
    except ImportError:
        _in_editor = False

    if _in_editor:
        build(_plan)
    else:
        describe(_plan)
        draw(_plan, os.path.join(DOCS, "world-map.png"))
        print("\nRun this inside the Unreal editor to build %s." % LEVEL_NAME)
