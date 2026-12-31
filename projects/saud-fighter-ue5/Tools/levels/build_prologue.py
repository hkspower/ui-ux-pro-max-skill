"""SAUD — Kuwait Fighter :: build L_Prologue
==============================================================================
The one level that is not one of the nine. Saud's life before he fell: a
title bout, then a short walk to the hole in the street. It is never on the
ring map and it is never revisited -- ASaudPrologueGameMode sends a player
who has already seen it straight into L_AlHalqa_World, the open world, in
the souq where every version of this game has always begun.

This is deliberately a SEPARATE script from build_levels.py rather than one
more row it plans. Three reasons:

  * build_levels.py generates from DT_Stages.json / DT_World.json, both
    exported from the browser build. This level answers to neither -- it has
    no row on the ring, no exits graph, no DisplayName the map screen will
    ever show -- and does not belong in a table the browser project owns.
  * build_levels.py's own blockout is still written to the strip this game
    stopped being on 2026-09-16: DEPTH_MIN/DEPTH_MAX, a back wall gates are
    set into, exits called West/East. None of that has been true of a fight
    since SaudArena.h. This script is written to the model that replaced
    it -- a circular arena wherever the wave wakes, SaudGameplay::ArenaRadius
    -- rather than inheriting a strip layout for a level that never had one.
    build_levels.py itself has not been brought up to date; that is a real
    gap, and fixing it is a separate job from this one.
  * The fight in it is one wave, one archetype, no gates and no crowd slots
    -- CrowdSlot/PushApart exist for a wave arriving from every direction,
    and a title bout is one man across the cage, not a wave.

RUN IT INSIDE THE EDITOR, the same way as build_levels.py:

    py "<path to project>/Tools/levels/build_prologue.py"

THE LOOK is modelled (2026-12-22): the cage, the stands, the gym's walls and
lights, the street and the hole are meshes from Tools/blender/
build_prologue_gym.py, one "Mesh" row each below. What a man walks on and
walks into stays engine cubes ("Floor" and "Wall" rows), hidden: the same
split build_world.py keeps for the city's plots.

OUTSIDE THE EDITOR it prints the plan and exits, which is how it was checked
without one.
==============================================================================
"""

import math
import os
import sys

MAPS_DIR = "/Game/Maps"
MESH_DIR = "/Game/Models/Prologue"
DATA_DIR = "/Game/Data"
LEVEL_NAME = "L_Prologue"
GAME_MODE_PATH = "/Script/SaudFighter.SaudPrologueGameMode"

# Saud's own gym, not one of the nine districts, so it takes its own rig
# rather than reaching into RIGS in build_levels.py -- dimmer than any street
# theme, an indoor cage under work lights. Cooler too, until 2026-11-19
# (Sodium Afterglow): the work lights were a cold white (0.91, 0.94, 1.00,
# 4.5 lux) in a pale blue haze (0.47, 0.59, 0.75); they are sodium now, the
# palette's afterglow #D8A890 half way from grey, and the haze its plum
# #3A2535 half way from grey, each at the old one's luminance (lux x luma
# 4.5 x 0.938 = 4.22 -> 5.4 x 0.788 = 4.26: a colour over 1 is not a light's,
# so the excess is in the lux). It was the same rig as RIGS["Gym"].
#
# Realistic since 2026-12-22 (the renders showed a pink floor, near-black
# walls and lamps that lit nothing: the sodium sun was 5.3 of the 7 lux on
# the mat). The lamps light the place now, a warm white LAMP; the sun is the
# night's soft fill over it all, and the haze is grey.
#
# `floor` is the post process's ColorOffsetShadows: the tops of the walls,
# above every lamp, stay off black.
RIG = dict(pitch=-78, yaw=-100, sun=(0.80, 0.88, 1.00), lux=3.0,
           sky=1.6, fog=(0.56, 0.60, 0.66), fogd=0.004, expo=0.98, floor=0.025)
LAMP = (1.00, 0.90, 0.76)                  # about 4500 K
STREET_LAMP = (1.00, 0.80, 0.56)           # warmer, about 3500 K

FLOOR_TOP_Z = 0.0
SPAWN_X = 300.0
# Where the wave locks -- BeginWave centres the arena on the player, not on a
# fixed point, so this is only where he is standing when the level opens.
CAGE_CENTRE = (SPAWN_X, 0.0)
# The cage is an octagon standing on its flats, its corners on this circle.
# The flats are CAGE_FLAT out, and that is the number that matters: the fight
# clamps a man's middle to 1100 cm, and his capsule is 34 more, so a fence
# nearer than 1134 would stop him before the fight's own edge does. (Its posts
# stood on a circle of 1150 until 2026-12-22, which is flats at 1062.)
ARENA_RADIUS = 1100.0                      # SaudGameplay::ArenaRadius
CAPSULE_R, CAPSULE_H = 34.0, 176.0         # ACharacter's defaults
CAGE_RADIUS = 1250.0
CAGE_FLAT = CAGE_RADIUS * math.cos(math.pi / 8)
CAGE_SIDE = 2.0 * CAGE_RADIUS * math.sin(math.pi / 8)
FENCE_H = 200.0
FENCE_T = 12.0
STAND_Y = 1500.0
STAND_SIZE = (1400.0, 300.0, 300.0)
# The stage's own Length in DT_Prologue.json: how far he has to walk past the
# cage before AWaveDirector calls it cleared, and the roam circle's radius
# while the arena is not locked. Keep both in view of the exit below.
STAGE_LENGTH = 2800.0
# AWaveDirector calls the stage cleared once the player has walked past
# Length-360 from the DIRECTOR's own location -- which build_levels.py, and
# this script, place at the district origin, not at spawn. The exit itself
# sits further out still, at Length-EXIT_MARGIN, so "stage cleared" (and its
# Stage_Clear cue) fires before he ever reaches it -- the same relationship
# every one of the nine real stages keeps between those two numbers.
EXIT_MARGIN = 60.0
EXIT_X = STAGE_LENGTH - EXIT_MARGIN
FLOOR_MARGIN = 400.0   # clearance past the furthest thing standing on it
FLOOR_MIN_X = -1250.0
FLOOR_MAX_X = EXIT_X + FLOOR_MARGIN
FLOOR_MIN_Y = -STAND_Y - FLOOR_MARGIN
FLOOR_MAX_Y = STAND_Y + FLOOR_MARGIN

# The gym: four walls round the cage and its stands, open toward the street
# by a shutter as wide as the walk of the man who comes through it --
# AWaveDirector spawns the champion 1500 cm out on +X within 18 degrees, which
# is outside this wall, and he comes in by the shutter and the cage's door.
GYM_FRONT = 1600.0                         # the front wall's inner face
GYM_WALL_T = 30.0
GYM_WALL_H = 700.0
DOOR_HALF = 560.0
DOOR_H = 420.0
TRUSS_Z = 640.0                            # the lighting truss, its underside
CLEAR_Z = 540.0                            # the fight camera's highest eye and its probe: nothing hangs lower

# The street and the hole (2026-12-16, the story scan's N6: the fall had no
# street to walk and no hole to fall into, only an invisible trigger on solid
# floor). The street runs from the gym's shutter to the hole's lip, between
# two pavements and the fronts of the buildings either side, and a front
# closes its far end; the hole is a square gap in the ground round the exit,
# four slabs of ground round it, and a dark pit far below: a floor cannot be
# cut, so the hole is the gap between slabs.
HOLE_HALF = 160.0                          # a 3.2 m square
# The way out is the hole's whole shaft, from under its lip to the pit: a
# doorway's own trigger (60 x 700 x 300) let him drop past it off the lip or
# the sides, and took him off the solid road beside the hole.
EXIT_EXTENT = (160.0, 160.0, 400.0)
HOLE_X0, HOLE_X1 = EXIT_X - HOLE_HALF, EXIT_X + HOLE_HALF
STREET_WIDTH = 700.0
STREET_X0 = GYM_FRONT + GYM_WALL_T         # the shutter's outer face
STREET_THICK = 2.0                         # the road's surface, on the ground
KERB = 14.0                                # the pavements over the ground
PAVE_Y = 700.0                             # the building line
STREET_X1 = 3060.0                         # the front that closes the street
PIT_DEPTH = 950.0
BUILDING_H = {"South": (900.0, 1220.0), "North": (1220.0, 900.0), "End": 1540.0}

# The lamps, in candela, against the sun's 3.0 lux: the four over the cage
# put about 8 lux on its middle and 6 under each, a street lamp about 7
# under itself, the four over the aisles 11 under theirs.
LAMP_OUT = 350.0
LAMP_CD = 210.0
STREET_CD = 170.0
HALL_LAMP_Y = 1250.0
HALL_CD = 420.0
STREET_LAMP_ARM = 130.0


# What casts no shadow: the roof the sun's fill comes through, and the lamps
# themselves, which stand in their own light.
NO_SHADOW = ("SM_Prologue_Roof", "SM_Prologue_Truss", "SM_Prologue_HallLamp", "SM_Prologue_StreetLamp")


def plan():
    """Every actor the level needs, as plain data -- the same shape
    build_levels.py plans in, so a reader of one can read the other."""
    actors = []

    def add(kind, name, x=0.0, y=0.0, z=0.0, **props):
        actors.append(dict(kind=kind, name=name, x=x, y=y, z=z, props=props))

    # Ground: covers the cage behind spawn, the walk out, and the stands
    # either side, with FLOOR_MARGIN of clearance past all three -- checked
    # below rather than eyeballed, the same discipline lay_out_world.py
    # holds its own layout to.
    def slab(name, x0, x1, y0, y1):
        add("Floor", name, x=(x0 + x1) / 2, y=(y0 + y1) / 2, z=FLOOR_TOP_Z - 50,
            scale=((x1 - x0) / 100, (y1 - y0) / 100, 1.0))

    # The ground is four slabs round the hole, never one over it.
    slab("Ground_West", FLOOR_MIN_X, HOLE_X0, FLOOR_MIN_Y, FLOOR_MAX_Y)
    slab("Ground_East", HOLE_X1, FLOOR_MAX_X, FLOOR_MIN_Y, FLOOR_MAX_Y)
    slab("Ground_North", HOLE_X0, HOLE_X1, HOLE_HALF, FLOOR_MAX_Y)
    slab("Ground_South", HOLE_X0, HOLE_X1, FLOOR_MIN_Y, -HOLE_HALF)
    # The street: the road from the gym's shutter to the hole's lip, and a
    # pavement either side of it past the hole to the street's end.
    add("Floor", "Street", x=(STREET_X0 + HOLE_X0) / 2, y=0, z=FLOOR_TOP_Z + STREET_THICK / 2,
        scale=((HOLE_X0 - STREET_X0) / 100, STREET_WIDTH / 100, STREET_THICK / 100))
    for name, sy in (("Pavement_South", -1), ("Pavement_North", 1)):
        add("Floor", name, x=(STREET_X0 + STREET_X1) / 2, y=sy * (STREET_WIDTH / 2 + PAVE_Y) / 2, z=FLOOR_TOP_Z + KERB / 2,
            scale=((STREET_X1 - STREET_X0) / 100, (PAVE_Y - STREET_WIDTH / 2) / 100, KERB / 100))
    # The pit he falls into, far under the hole (dark, the dressing only).
    add("Floor", "Pit", x=EXIT_X, y=0, z=FLOOR_TOP_Z - PIT_DEPTH,
        scale=(HOLE_HALF * 3 / 100, HOLE_HALF * 3 / 100, 1.0))

    add("PlayerStart", "PlayerStart", x=SPAWN_X, y=0, z=FLOOR_TOP_Z + 110)

    # What stops a man, and is not drawn: `see` is whether the camera's own
    # sweep goes through it (a fence and a stand do not pull the camera in;
    # the mesh over them fades instead), and every one of these is hidden.
    def wall(name, x, y, z0, w, d, h, yaw=0.0, see=False):
        add("Wall", name, x=x, y=y, z=z0 + h / 2, scale=(w / 100, d / 100, h / 100), rotationYaw=yaw, see=see)

    def mesh(name, asset, x, y, z=FLOOR_TOP_Z, yaw=0.0, folder="Gym", over=None, fades=False):
        add("Mesh", name, x=x, y=y, z=z, mesh=asset, yaw=yaw, folder=folder, over=over, fades=fades)

    cx, cy = CAGE_CENTRE

    # The cage: eight posts, seven sides of fence and the eighth, on +X, left
    # open: the door, facing the street. Its two leaves stand folded back on
    # the outside of the sides next to it. ASaudCharacter::SetArenaCircle is
    # still what holds a man in the fight; the fence is just past it.
    mesh("Cage_Mat", "SM_Prologue_Mat", cx, cy, folder="Cage")
    for i in range(8):
        a = math.pi * (2 * i + 1) / 8
        mesh("CagePost_%d" % i, "SM_Prologue_Post", cx + CAGE_RADIUS * math.cos(a), cy + CAGE_RADIUS * math.sin(a),
             yaw=math.degrees(a), folder="Cage", fades=True)
    for i in range(1, 8):
        a = math.pi * i / 4
        x, y, yaw = cx + CAGE_FLAT * math.cos(a), cy + CAGE_FLAT * math.sin(a), math.degrees(a) + 90.0
        wall("CageSide_%d" % i, x, y, 0.0, CAGE_SIDE, FENCE_T, FENCE_H, yaw, see=True)
        mesh("CageFence_%d" % i, "SM_Prologue_Fence", x, y, yaw=yaw - 90.0, folder="Cage", over="CageSide_%d" % i, fades=True)
    for sy in (-1, 1):
        a = sy * math.pi / 4                                   # the side it is folded back on
        along = (math.sin(a) * -sy, math.cos(a) * sy)          # away from the door's corner
        q = CAGE_SIDE / 4
        mesh("CageDoor_%s" % ("South" if sy < 0 else "North"), "SM_Prologue_Gate",
             cx + CAGE_FLAT + along[0] * q + math.cos(a) * 26.0, sy * CAGE_SIDE / 2 + along[1] * q + math.sin(a) * 26.0,
             yaw=math.degrees(a), folder="Cage", fades=True)

    # A stand either side, implying the crowd a title bout draws without
    # needing a single one of them modelled. The mesh faces its own +X, as every
    # mesh here does, and is the same either side of it: an FBX's Y comes into
    # the engine turned over, and a mesh made so cannot arrive wrong.
    for name, sy in (("Stand_Near", -1), ("Stand_Far", 1)):
        wall(name, cx, sy * STAND_Y, 0.0, *STAND_SIZE, see=True)
        mesh(name + "_Mesh", "SM_Prologue_Stand", cx, sy * STAND_Y, yaw=-90.0 * sy, folder="Crowd", over=name, fades=True)

    # The gym's shell. Each wall's mesh is its inside face, looking along its
    # own +X: from outside there is nothing, so a view from over the gym looks
    # in, and what stops a man (and the camera) is the hidden cube behind it.
    T, H = GYM_WALL_T, GYM_WALL_H
    gx0, gy = FLOOR_MIN_X, FLOOR_MAX_Y
    mid, long_ = (gx0 + GYM_FRONT) / 2, GYM_FRONT - gx0
    wall("Gym_West", gx0 + T / 2, 0.0, 0.0, T, 2 * gy, H)
    mesh("Gym_West_Mesh", "SM_Prologue_WallEnd", gx0 + T, 0.0)
    for name, sy in (("Gym_South", -1), ("Gym_North", 1)):
        wall(name, mid, sy * (gy - T / 2), 0.0, long_, T, H)
        mesh(name + "_Mesh", "SM_Prologue_WallSide", mid + T / 2, sy * (gy - T), yaw=-90.0 * sy)
    fx, wing = GYM_FRONT + T / 2, gy - DOOR_HALF
    for name, sy in (("Gym_Front_South", -1), ("Gym_Front_North", 1)):
        wall(name, fx, sy * (DOOR_HALF + wing / 2), 0.0, T, wing, H)
    wall("Gym_Front_Head", fx, 0.0, DOOR_H, T, 2 * DOOR_HALF, H - DOOR_H)
    mesh("Gym_Front_Mesh", "SM_Prologue_Front", GYM_FRONT, 0.0, yaw=180.0)
    mesh("Gym_Floor", "SM_Prologue_Floor", mid, 0.0)
    mesh("Gym_Roof", "SM_Prologue_Roof", mid, 0.0, z=GYM_WALL_H)

    # The lights: a truss hung over the cage with four lamps on it, and two
    # street lamps. They are what lights the level (RIG), so the four over the
    # cage and the two in the street cast the shadows men stand on; the four
    # over the aisles do not, being only the walls' and the stands' light.
    mesh("Gym_Truss", "SM_Prologue_Truss", cx, cy, z=TRUSS_Z, folder="Lighting", fades=True)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        add("Spot", "Gym_Lamp_%d" % i, x=cx + sx * LAMP_OUT, y=cy + sy * LAMP_OUT, z=TRUSS_Z - 22.0,
            cd=LAMP_CD, color=LAMP, reach=1500.0, cone=62.0, shadow=True)
    # and four over the aisles, which are what lights the stands and the walls
    for i, (x, sy) in enumerate(((-300.0, -1), (900.0, -1), (900.0, 1), (-300.0, 1))):
        mesh("Hall_Lamp_%d_Mesh" % i, "SM_Prologue_HallLamp", x, sy * HALL_LAMP_Y, z=TRUSS_Z, folder="Lighting", fades=True)
        add("Spot", "Hall_Lamp_%d" % i, x=x, y=sy * HALL_LAMP_Y, z=TRUSS_Z - 22.0, cd=HALL_CD, color=LAMP, reach=2200.0, cone=80.0, shadow=False)
    for i, (x, sy) in enumerate(((1950.0, -1), (2380.0, 1))):
        y = sy * (STREET_WIDTH / 2 + 45.0)
        wall("StreetLamp_%d" % i, x, y, 0.0, 22.0, 22.0, 520.0, see=True)
        mesh("StreetLamp_%d_Mesh" % i, "SM_Prologue_StreetLamp", x, y, yaw=-90.0 * sy, folder="Street", fades=True)
        add("Spot", "Street_Light_%d" % i, x=x, y=y - sy * STREET_LAMP_ARM, z=500.0, cd=STREET_CD, color=STREET_LAMP, reach=1400.0, cone=68.0, shadow=True)

    # The street's own sides: two fronts a side and one across the end.
    fronts = (STREET_X1 - STREET_X0) / 2
    for side, sy in (("South", -1), ("North", 1)):
        for k in range(2):
            name = "Building_%s_%d" % (side, k)
            hgt = BUILDING_H[side][k]
            d = FLOOR_MAX_Y - PAVE_Y
            wall(name, STREET_X0 + fronts * (k + 0.5), sy * (PAVE_Y + d / 2), 0.0, fronts, d, hgt)
            mesh(name + "_Mesh", "SM_Prologue_Building_%s%d" % (side[0], k), STREET_X0 + fronts * (k + 0.5), sy * (PAVE_Y + d / 2),
                 yaw=-90.0 * sy, folder="Street", over=name)
    d = FLOOR_MAX_X - STREET_X1
    wall("Building_End", STREET_X1 + d / 2, 0.0, 0.0, d, 2 * PAVE_Y, BUILDING_H["End"])
    mesh("Building_End_Mesh", "SM_Prologue_Building_End", STREET_X1 + d / 2, 0.0, yaw=180.0, folder="Street", over="Building_End")
    mesh("Street_Mesh", "SM_Prologue_Street", EXIT_X, 0.0, folder="Street")
    mesh("Hole", "SM_Prologue_Hole", EXIT_X, 0.0, folder="Street")

    # At the district origin, not at spawn -- matches build_levels.py, and is
    # what LocalX()/the stage-cleared distance in DT_Prologue.json's Length
    # are measured from. The fight itself still locks around wherever the
    # player is actually standing; only the roam circle and "reached the far
    # end" are measured from here.
    add("WaveDirector", "WaveDirector", x=0.0, y=0, z=FLOOR_TOP_Z,
        StageRow="Prologue", StageTable="DT_Prologue")

    # The hole in the street. Side=East so AAreaExit checks the director's
    # arena lock before it opens -- the door off the cage he cannot use until
    # the bout is won, for free, because that check already exists.
    add("Exit", "Exit_TheHole", x=EXIT_X, y=0, z=FLOOR_TOP_Z - 450, extent=EXIT_EXTENT,
        Side="East", DestinationLevel="L_AlHalqa_World", DestinationStage="SouqAlDawar",
        RequiredAbility="None", AfterClearedStage="", ArriveAt="West")

    add("Sun", "Sun", x=STAGE_LENGTH / 2, y=0, z=1500,
        pitch=RIG["pitch"], yaw=RIG["yaw"], color=RIG["sun"], lux=RIG["lux"])
    add("SkyLight", "SkyLight", x=STAGE_LENGTH / 2, y=0, z=1200, intensity=RIG["sky"])
    add("SkyAtmosphere", "Sky", x=STAGE_LENGTH / 2, y=0, z=0)
    add("Fog", "Fog", x=STAGE_LENGTH / 2, y=0, z=0, color=RIG["fog"], density=RIG["fogd"])
    add("PostProcess", "Post", x=STAGE_LENGTH / 2, y=0, z=0, exposure=RIG["expo"], floor=RIG["floor"])
    return actors


def check(actors):
    """Nothing placed stands off the ground it needs, the street is whole from
    the cage door to the hole's lip, and nothing walkable covers the hole --
    the same kinds of assertion lay_out_world.py runs over its own layout,
    because a blockout that floats a wall over nothing, or paves a hole, is a
    bug whether or not anyone ever opens it in an editor to see."""
    def box(a):
        sx, sy = a["props"]["scale"][0] * 100 / 2, a["props"]["scale"][1] * 100 / 2
        return a["x"] - sx, a["x"] + sx, a["y"] - sy, a["y"] + sy
    slabs = [box(a) for a in actors if a["name"].startswith("Ground_")]
    assert len(slabs) == 4, "the ground is four slabs round the hole"

    def on_ground(x, y):
        return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in slabs)

    def over_hole(x, y):
        return HOLE_X0 < x < HOLE_X1 and -HOLE_HALF < y < HOLE_HALF

    for a in actors:
        if a["kind"] in ("Spot", "Mesh", "Sun", "SkyLight", "SkyAtmosphere", "Fog", "PostProcess", "Floor"):
            continue   # not things that stand on the ground
        if a["name"] == "Exit_TheHole":
            continue   # it stands over the hole, on purpose: checked below
        assert on_ground(a["x"], a["y"]), "%s at (%.0f, %.0f) is off the ground" % (a["name"], a["x"], a["y"])
    # The hole: no ground over it, and the exit trigger is inside it.
    exit_a = next(a for a in actors if a["name"] == "Exit_TheHole")
    assert over_hole(exit_a["x"], exit_a["y"]), "the exit is not over the hole"
    assert not on_ground(exit_a["x"], exit_a["y"]), "the exit stands on solid ground: nothing to fall through"
    # Wherever he drops in he is in it, and nowhere on the road is he.
    ex, ey, ez = exit_a["props"]["extent"]
    assert ex >= HOLE_HALF and ey >= HOLE_HALF, "he can fall past the exit"
    assert exit_a["z"] + ez <= FLOOR_TOP_Z, "the exit reaches over the road: walking past the hole takes him"
    assert exit_a["z"] - ez <= FLOOR_TOP_Z - PIT_DEPTH + 2 * CAPSULE_H, "he can land in the pit under the exit"
    assert HOLE_X0 >= next(a for a in actors if a["kind"] == "WaveDirector")["x"] + STAGE_LENGTH - 360.0, "he can fall before the stage is cleared"
    for a in actors:
        if a["kind"] == "Floor" and a["name"] != "Pit" and a["z"] > FLOOR_TOP_Z - 20:
            x0, x1, y0, y1 = box(a)
            assert x1 <= HOLE_X0 or x0 >= HOLE_X1 or y1 <= -HOLE_HALF or y0 >= HOLE_HALF, (
                "%s is laid over the hole" % a["name"])
    # The street: starts at the cage door, ends at the hole's lip, and is all
    # on ground -- continuous, not a paving that stops short or crosses the gap.
    street = next(a for a in actors if a["name"] == "Street")
    sx0, sx1, sy0, sy1 = box(street)
    assert sx0 <= STREET_X0 + 1e-6, "the street starts after the gym's door"
    assert abs(sx1 - HOLE_X0) < 1e-6, "the street does not reach the hole's lip (x=%.0f, lip %.0f)" % (sx1, HOLE_X0)
    assert sy0 < 0 < sy1, "the street does not run along the door's line"
    for xx in (sx0, (sx0 + sx1) / 2, sx1 - 1.0):
        for yy in (sy0 + 1.0, 0.0, sy1 - 1.0):
            assert on_ground(xx, yy), "the street at (%.0f, %.0f) is not on ground" % (xx, yy)
    check_room(actors)
    # The exit has to be outside the fight circle, or the cage door would open
    # onto the exit before the bout starts.
    dist = ((exit_a["x"] - CAGE_CENTRE[0]) ** 2 + (exit_a["y"] - CAGE_CENTRE[1]) ** 2) ** 0.5
    assert dist > CAGE_RADIUS, "the exit sits inside the fight circle"
    # AWaveDirector's "stage cleared" fires at Director.X + Length - 360; the
    # exit must sit past that, or the level ends with him standing on the
    # exit before the Stage_Clear cue -- or worse than a cue out of order,
    # AAreaExit whisks him into L_AlHalqa_World before it can ever fire at all.
    director = next(a for a in actors if a["kind"] == "WaveDirector")
    clear_x = director["x"] + STAGE_LENGTH - 360.0
    assert exit_a["x"] >= clear_x, (
        "the exit at x=%.0f sits before the clear threshold at x=%.0f -- "
        "AWaveDirector will never call this stage cleared" % (exit_a["x"], clear_x))
    print("checked: everything stands on ground, the street runs whole from the gym's door to")
    print("the hole's lip, nothing is laid over the hole, the exit is inside it, outside the")
    print("cage, and stage-clear fires before he can reach it; the fence clears the fight's edge,")
    print("the champion's way in is open, he can walk to the hole and nowhere off the ground.")


def _gap(a, x, y):
    """How far (x, y) is from a wall row's footprint, turned as it stands."""
    sx, sy = a["props"]["scale"][0] * 50.0, a["props"]["scale"][1] * 50.0
    t = math.radians(a["props"].get("rotationYaw", 0.0))
    dx, dy = x - a["x"], y - a["y"]
    u, v = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
    return math.hypot(max(abs(u) - sx, 0.0), max(abs(v) - sy, 0.0))


def check_room(actors):
    """The walls against the men who move between them."""
    # a wall whose foot is over a man's head (the shutter's head) stops nobody
    walls = [a for a in actors if a["kind"] == "Wall" and a["z"] - a["props"]["scale"][2] * 50.0 < CAPSULE_H]

    def free(x, y):
        return all(_gap(a, x, y) >= CAPSULE_R for a in walls)

    # the fight's own circle, a capsule wide past its edge
    for k in range(360):
        for r in (ARENA_RADIUS, ARENA_RADIUS / 2):
            x, y = CAGE_CENTRE[0] + r * math.cos(math.radians(k)), CAGE_CENTRE[1] + r * math.sin(math.radians(k))
            assert free(x, y), "a wall stands inside the fight's circle at %d degrees" % k
    # the champion: spawned 1500 out within 18 degrees of +X (AWaveDirector's
    # SpawnRing), stepped to the circle on his first tick
    for k in range(-18, 19):
        for r in range(int(ARENA_RADIUS), 1501, 20):
            x, y = CAGE_CENTRE[0] + r * math.cos(math.radians(k)), CAGE_CENTRE[1] + r * math.sin(math.radians(k))
            assert free(x, y), "a wall stands in the champion's way in at (%.0f, %.0f)" % (x, y)
    # what hangs, hangs over the camera
    for a in actors:
        if a["name"] in ("Gym_Truss", "Gym_Roof") or a["name"].startswith(("Gym_Lamp", "Hall_Lamp")):
            assert a["z"] >= CLEAR_Z, "%s hangs at %.0f, into the fight camera" % (a["name"], a["z"])
    # everywhere he can walk from the cage: to the hole, and never to an edge
    step = 20
    x0, x1, y0, y1 = FLOOR_MIN_X, FLOOR_MAX_X, FLOOR_MIN_Y, FLOOR_MAX_Y
    start = (int(SPAWN_X), 0)
    seen, todo, lip = {start}, [start], False
    while todo:
        x, y = todo.pop()
        assert x0 + step < x < x1 - step and y0 + step < y < y1 - step, "he can walk off the ground at (%d, %d)" % (x, y)
        if HOLE_X0 < x < HOLE_X1 and -HOLE_HALF < y < HOLE_HALF:
            lip = True
            continue
        for n in ((x + step, y), (x - step, y), (x, y + step), (x, y - step)):
            if n not in seen and free(*n):
                seen.add(n); todo.append(n)
    assert lip, "he cannot walk from the cage to the hole"
    # every mesh laid over a wall row is on it
    by = {a["name"]: a for a in actors}
    for a in actors:
        if a["kind"] == "Mesh" and a["props"]["over"]:
            w = by[a["props"]["over"]]
            assert abs(a["x"] - w["x"]) < 1e-6 and abs(a["y"] - w["y"]) < 1e-6, "%s is not on its own collision" % a["name"]


def describe(actors):
    print("\n%s  (Saud's life before he fell, %d cm, never on the ring map)" %
          (LEVEL_NAME, STAGE_LENGTH))
    for a in actors:
        extra = ", ".join("%s=%s" % (k, v) for k, v in a["props"].items()
                          if k in ("StageRow", "StageTable", "DestinationLevel",
                                   "RequiredAbility", "Side", "ArriveAt"))
        print("   %-12s %-16s x=%7.0f y=%6.0f z=%5.0f  %s" %
              (a["kind"], a["name"], a["x"], a["y"], a["z"], extra))
    print("\nWaveDirector reads Prologue from Content/Data/DT_Prologue.json,")
    print("a hand-authored table -- like DT_Sounds.csv, it is not exported")
    print("from the browser build and Tools/export/export.mjs never touches it.")


def import_meshes(names):
    """Inside the editor: the level's meshes (Tools/blender/
    build_prologue_gym.py) into MESH_DIR, their surfaces set as surfaces.py
    sets every other one. Read-reviewed, not run."""
    import unreal  # noqa: E402
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    tasks = []
    for name in names:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(root, "Content", "Models", "Prologue", name + ".fbx"); t.destination_path = MESH_DIR
        t.automated = True; t.save = True; t.replace_existing = True
        ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = True; ui.import_textures = True
        ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        t.options = ui; tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    sys.path.insert(0, os.path.join(root, "Tools", "look"))
    import surfaces  # noqa: E402
    surfaces.build()
    return {name: unreal.load_asset("%s/%s" % (MESH_DIR, name)) for name in names}


def build(actors):
    import unreal  # noqa: E402  (only importable inside the editor)

    ELL = unreal.EditorLevelLibrary
    EAL = unreal.EditorAssetLibrary
    cube = unreal.load_asset("/Engine/BasicShapes/Cube")

    prologue_table_path = "%s/DT_Prologue" % DATA_DIR
    fighter_table_path = "%s/DT_Fighters" % DATA_DIR
    prologue_table = unreal.load_asset(prologue_table_path) if EAL.does_asset_exist(prologue_table_path) else None
    fighter_table = unreal.load_asset(fighter_table_path) if EAL.does_asset_exist(fighter_table_path) else None
    if not prologue_table:
        unreal.log_warning("%s is not imported yet -- import Content/Data/DT_Prologue.json "
                           "into %s before running this, or the director will have no row to read."
                           % (prologue_table_path, DATA_DIR))

    def spawn(cls, a, yaw=0.0):
        loc = unreal.Vector(a["x"], a["y"], a["z"])
        actor = ELL.spawn_actor_from_class(cls, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        actor.set_actor_label(a["name"])
        return actor

    def mesh_cube(actor, scale):
        comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        comp.set_static_mesh(cube)
        actor.set_actor_scale3d(unreal.Vector(*scale))

    path = "%s/%s" % (MAPS_DIR, LEVEL_NAME)
    unreal.log("Building %s" % path)
    meshes = import_meshes(sorted({a["props"]["mesh"] for a in actors if a["kind"] == "Mesh"}))
    ELL.new_level(path)

    for a in actors:
        k, p = a["kind"], a["props"]
        if k in ("Floor", "Wall"):
            actor = spawn(unreal.StaticMeshActor, a, yaw=p.get("rotationYaw", 0.0))
            mesh_cube(actor, p["scale"])
            actor.set_mobility(unreal.ComponentMobility.STATIC)
            # collision only: the meshes are what is seen
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            actor.set_actor_hidden_in_game(True)
            comp.set_visibility(False)
            if p.get("see"):
                comp.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
            actor.set_folder_path("Collision")
        elif k == "Mesh":
            actor = spawn(unreal.StaticMeshActor, a, yaw=p["yaw"])
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            comp.set_static_mesh(meshes[p["mesh"]])
            actor.set_mobility(unreal.ComponentMobility.STATIC)
            if p["fades"]:
                # nothing is stopped by it, and the camera's fade, which looks
                # for objects rather than for what blocks, still finds it
                comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
                comp.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
            else:
                comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            if a["props"]["mesh"] in NO_SHADOW:
                comp.set_cast_shadow(False)      # NO_SHADOW says why
            actor.set_folder_path(p["folder"])
        elif k == "Spot":
            actor = spawn(unreal.SpotLight, a)
            actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0), False)
            light = actor.get_component_by_class(unreal.SpotLightComponent)
            light.set_mobility(unreal.ComponentMobility.MOVABLE)
            light.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
            light.set_intensity(p["cd"])
            light.set_light_color(unreal.LinearColor(*p["color"]))
            light.set_attenuation_radius(p["reach"])
            light.set_outer_cone_angle(p["cone"]); light.set_inner_cone_angle(p["cone"] * 0.6)
            light.set_cast_shadows(p["shadow"])
            actor.set_folder_path("Lighting")
        elif k == "PlayerStart":
            spawn(unreal.PlayerStart, a)
        elif k == "WaveDirector":
            actor = spawn(unreal.WaveDirector, a)
            actor.set_editor_property("stage_row", unreal.Name(p["StageRow"]))
            if prologue_table: actor.set_editor_property("stage_table", prologue_table)
            if fighter_table:  actor.set_editor_property("fighter_table", fighter_table)
        elif k == "Exit":
            actor = spawn(unreal.AreaExit, a)
            actor.set_editor_property("side", getattr(unreal.AreaSide, p["Side"].upper()))
            actor.set_editor_property("arrive_at", getattr(unreal.AreaSide, p["ArriveAt"].upper()))
            actor.set_editor_property("destination_level", unreal.Name(p["DestinationLevel"]))
            actor.set_editor_property("destination_stage", unreal.Name(p["DestinationStage"]))
            actor.set_editor_property("required_ability", getattr(unreal.Ability, p["RequiredAbility"].upper()))
            actor.set_editor_property("after_cleared_stage", unreal.Name(p["AfterClearedStage"]))
            actor.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*p["extent"]))
            actor.set_folder_path("Exits")
        elif k == "Sun":
            actor = spawn(unreal.DirectionalLight, a)
            actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=p["pitch"], yaw=p["yaw"]), False)
            light = actor.get_component_by_class(unreal.DirectionalLightComponent)
            light.set_intensity(p["lux"])
            light.set_light_color(unreal.LinearColor(*p["color"]))
            light.set_editor_property("atmosphere_sun_light", True)
            actor.set_folder_path("Lighting")
        elif k == "SkyLight":
            actor = spawn(unreal.SkyLight, a)
            sl = actor.get_component_by_class(unreal.SkyLightComponent)
            sl.set_intensity(p["intensity"])
            sl.set_editor_property("real_time_capture", True)
            actor.set_folder_path("Lighting")
        elif k == "SkyAtmosphere":
            spawn(unreal.SkyAtmosphere, a).set_folder_path("Lighting")
        elif k == "Fog":
            actor = spawn(unreal.ExponentialHeightFog, a)
            fog = actor.get_component_by_class(unreal.ExponentialHeightFogComponent)
            fog.set_editor_property("fog_density", p["density"])
            fog.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*p["color"]))
            actor.set_folder_path("Lighting")
        elif k == "PostProcess":
            actor = spawn(unreal.PostProcessVolume, a)
            actor.set_editor_property("unbound", True)
            s = actor.get_editor_property("settings")
            s.set_editor_property("override_bloom_intensity", True)
            s.set_editor_property("bloom_intensity", 0.45)
            s.set_editor_property("override_auto_exposure_method", True)
            s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            # the bias is the exposure, not a physical camera's (2026-10-03;
            # build_levels.py says why)
            s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
            s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
            s.set_editor_property("override_auto_exposure_bias", True)
            s.set_editor_property("auto_exposure_bias", (p["exposure"] - 1.0) * 2.0)
            s.set_editor_property("override_color_offset_shadows", True)
            s.set_editor_property("color_offset_shadows", unreal.Vector4(0.0, 0.0, 0.0, p["floor"]))
            s.set_editor_property("override_motion_blur_amount", True)
            s.set_editor_property("motion_blur_amount", 0.0)
            actor.set_editor_property("settings", s)
            actor.set_folder_path("Lighting")

    # This level's GameMode is ASaudPrologueGameMode, not the project
    # default -- it must not write a stage clear into the same economy the
    # other nine share. This is the one call in this file least likely to be
    # right first try: "Game Mode Override" in World Settings is exposed to
    # Python as AWorldSettings.default_game_mode as of 5.4, but that has
    # moved before and neither this script nor build_levels.py has ever run
    # against a real editor to confirm it.
    world = ELL.get_editor_world()
    settings = world.get_world_settings()
    game_mode_class = unreal.load_class(None, GAME_MODE_PATH)
    if game_mode_class:
        settings.set_editor_property("default_game_mode", game_mode_class)
    else:
        unreal.log_warning("Could not load %s -- set L_Prologue's Game Mode Override "
                           "by hand in World Settings." % GAME_MODE_PATH)

    if not ELL.save_current_level():
        unreal.log_error("Could not save %s" % path)
    else:
        unreal.log("Saved %s with %d actors" % (path, len(actors)))


if __name__ == "__main__" or True:
    _actors = plan()
    check(_actors)
    try:
        import unreal  # noqa: F401
        _in_editor = True
    except ImportError:
        _in_editor = False

    if _in_editor:
        build(_actors)
    else:
        describe(_actors)
        print("\n%d actors planned for %s. Run this inside the Unreal editor to build it." %
              (len(_actors), LEVEL_NAME))
