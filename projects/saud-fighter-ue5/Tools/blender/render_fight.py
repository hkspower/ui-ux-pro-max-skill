#!/usr/bin/env python3
"""Saud fighting, posed through the IK controls, drawn in the game's look
(2026-12-22, asked as "make full render use blender full ik 3d game").

    python3 Tools/blender/render_fight.py video OUTDIR [--part I N] [--only F,F]
        frames fNNNN.png of the souq fight: Saud's strikes, a combination,
        the kick and the finisher, each with the man hit playing its pair
        clip and the look's hit effects. --part splits the frames over N
        processes.
    python3 Tools/blender/render_fight.py stills OUTDIR [--only Name,Name]
        one street-level picture of every level, the two men in it.
    python3 Tools/blender/render_fight.py effects OUTDIR
        draw the hit effects again over the passes the two above saved in
        OUTDIR/passes, without rendering.

The men are the souq fight scene's Saud and Brawler (the Brawler is Saud's
size, so the pair clips fit him exactly), posed each frame by
rig_full_ik.pose_from: the controls, not the deform bones.
"""
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Matrix, Vector

import anime_preview as AP
import ik_sheet as IK
import rig_full_ik as CR

sys.path.insert(0, os.path.join(HERE, "..", "look"))
import real_fx as FX

sys.path.insert(0, os.path.join(HERE, "..", "levels"))
from build_world import DAY_RIG      # the game's day: the sun, the haze, the exposure

PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
ANIM = os.path.join(PROJECT, "Content", "Animation")
FIGHT = os.path.join(HERE, "scenes", "SouqAlDawar_fight.blend")
MEN = ("Saud_0", "Saud_0_Rig", "Brawler_3", "Brawler_3_Rig")
FPS = 30.0

# (move, guard frames before it): the clips of DT_Pairs' Street_Pair_Saud_*
MOVES = (("Jab", 8), ("Cross", 4), ("Combo_Jab_Cross_Hook", 4), ("Kick", 6), ("Special", 6))
TIER = dict(Jab=1, Cross=2, Hook=2, Kick=2, Knee=2, Special=3)


def rows():
    with open(os.path.join(ANIM, "DT_Pairs.csv"), newline="") as f:
        return {r["Name"]: r for r in csv.DictReader(f)}


def saud_clip(name):
    return os.path.join(ANIM, "Saud", "A_Saud_%s.fbx" % name)


def street_clip(name):
    return os.path.join(ANIM, "Street", "A_Street_%s.fbx" % name)


def frames_of(path, rig):
    """Every authored frame of a clip, as matrices on `rig`."""
    rig.location, rig.rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)   # clips are read relative to the rig
    bpy.context.view_layer.update()
    before = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=path)
    act = next(a for a in bpy.data.actions if a not in before)
    n = int(round(act.frame_range[1] - act.frame_range[0])) + 1
    imp = [o for o in bpy.context.selected_objects]
    for o in imp:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.actions.remove(act)
    return IK.clip_frames(path, list(range(n)), rig)


def timeline(saud, victim):
    """One entry a video frame: (saud pose, victim pose, place, blows).
    `place` is DT_Pairs' row (where the man hit stands for this move);
    `blows` the (tier, age in frames, move) of every blow still on the screen."""
    pairs = rows()
    guard = frames_of(saud_clip("Guard"), saud)
    vguard = frames_of(street_clip("Guard"), victim)
    out = []
    for move, lead in MOVES:
        row = pairs["Street_Pair_Saud_" + move]
        a = frames_of(saud_clip(move), saud)
        v = frames_of(street_clip("Pair_Saud_" + move), victim)
        contacts = [int(c) for c in row["ContactFrames"].split()]
        names = row["Blows"].split()
        for i in range(lead):
            out.append((guard[i % len(guard)], vguard[i % len(vguard)], row, ()))
        for i in range(max(len(a), len(v))):
            blows = tuple((TIER[n], i - c, n) for c, n in zip(contacts, names) if c <= i)
            out.append((a[min(i, len(a) - 1)], v[min(i, len(v) - 1)], row, blows[-1:]))
    for i in range(10):
        out.append((guard[i % len(guard)], out[-1][1], out[-1][2], ()))
    return out


def place(saud, victim, row, at, yaw):
    """Saud at `at` facing `yaw` (0: toward -Y), the man hit where the pair
    row puts him: forward and to Saud's right of him, turned by its yaw."""
    rot = Matrix.Rotation(yaw, 3, "Z")
    fwd, right = rot @ Vector((0.0, -1.0, 0.0)), rot @ Vector((-1.0, 0.0, 0.0))
    for o, pos, turn in ((saud, at, yaw),
                         (victim, at + fwd * (float(row["ForwardCm"]) / 100.0) + right * (float(row["RightCm"]) / 100.0),
                          yaw - math.radians(float(row["Yaw"])))):
        o.rotation_mode = "XYZ"
        o.location = pos
        o.rotation_euler = (0.0, 0.0, turn)
    bpy.context.view_layer.update()


# The preview's units (2026-12-31, "improve visual"): a lux of DAY_RIG's is
# half a watt per square metre here (its 8 lux the 4 W sun the fight pictures
# were always lit by), and the exposure is the game's own for it -- 2^bias /
# 1.2 a lux -- so the preview and the level are one light.
W_PER_LUX = 0.5
# The engine's SkyAtmosphere reddens the sun on its way down; the preview's sun
# has to be reddened the same way. Zenith optical depth per R, G, B from the
# component's default coefficients (Rayleigh over 8 km, Mie over 1.2 km, ozone),
# written here from memory of them: an approximation, not a run engine's.
SKY_TAU = (0.0617, 0.1418, 0.2713)
# The sky as the camera sees it, and as it lights the shade. Measured on a flat
# card: at SKY_LIGHT the sky gives open ground a bit under half what the low sun
# does, about a clear evening's share (it gave three quarters until 2026-12-31,
# and the sun behind the camera washed every shadow out).
SKY_VIEW, SKY_LIGHT = 0.10, 0.060
# fair-weather cloud: where the noise starts to be cloud and where it is solid
CLOUD_COVER, CLOUD_SCALE = (0.49, 0.68), 0.55


def transmittance(elevation_deg):
    """The sun's colour left after the atmosphere at this height (Kasten and
    Young's air mass)."""
    am = 1.0 / (math.sin(math.radians(elevation_deg)) + 0.50572 * (elevation_deg + 6.07995) ** -1.6364)
    return tuple(math.exp(-t * am) for t in SKY_TAU)


def sun_way(rig=None):
    """The direction to DAY_RIG's sun, in the Blender scenes' frame (they use
    Unreal's numbers as they are)."""
    r = rig or DAY_RIG
    p, y = math.radians(r["pitch"]), math.radians(r["yaw"])
    return -Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))


EXPOSURE = 2.0 ** DAY_RIG["bias"] / 1.2 / W_PER_LUX     # one for every frame, so the video does not pulse


def sky_world(sun_to):
    """The sky over the game's day: the physical sky with its sun at `sun_to`,
    broken cumulus and thin streaks over it, and below the horizon the haze the
    far ground fades into."""
    w = bpy.data.worlds.new("Day")
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)

    def node(kind, **kw):
        n = N.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(socket, v):
        if isinstance(v, (int, float)):
            socket.default_value = v
        elif isinstance(v, (tuple, list, Vector)):
            socket.default_value = tuple(v) + ((1.0,) if socket.type == "RGBA" and len(v) == 3 else ())
        else:
            L.new(v, socket)

    def calc(op, a, b=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        put(n.inputs[0], a)
        if b is not None:
            put(n.inputs[1], b)
        return n.outputs[0]

    def vmath(op, a, b=None, scale=None):
        n = node("ShaderNodeVectorMath", operation=op)
        put(n.inputs[0], a)
        if b is not None:
            put(n.inputs[1], b)
        if scale is not None:
            n.inputs["Scale"].default_value = scale
        return n.outputs[0]

    def smooth(x, lo, hi):
        n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        put(n.inputs["Value"], x)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    def noise(v, scale, detail, rough, distort):
        n = node("ShaderNodeTexNoise", noise_dimensions="3D")
        put(n.inputs["Vector"], v)
        for k, val in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", distort)):
            n.inputs[k].default_value = val
        return n.outputs["Fac"]

    def mix(f, a, b):
        n = node("ShaderNodeMix", data_type="RGBA", clamp_factor=True)
        put(n.inputs["Factor"], f)
        put(n.inputs[6], a)
        put(n.inputs[7], b)
        return n.outputs[2]

    s = Vector(sun_to).normalized()
    az = math.atan2(s.y, s.x)
    sky = node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING", sun_disc=False)
    sky.sun_elevation = math.asin(max(-1.0, min(1.0, s.z)))
    sky.sun_rotation = (math.pi / 2 - az) % (2 * math.pi)     # clockwise from +Y

    d = vmath("NORMALIZE", node("ShaderNodeTexCoord").outputs["Generated"])
    sep = node("ShaderNodeSeparateXYZ")
    put(sep.inputs[0], d)
    z = sep.outputs["Z"]
    den = calc("ADD", calc("MAXIMUM", z, 0.0), 0.10)      # the cloud layer as a low dome, not to infinity
    p = node("ShaderNodeCombineXYZ")
    put(p.inputs["X"], calc("DIVIDE", sep.outputs["X"], den))
    put(p.inputs["Y"], calc("DIVIDE", sep.outputs["Y"], den))
    p = p.outputs[0]
    n1 = noise(p, CLOUD_SCALE, 9.0, 0.62, 0.35)
    puff = smooth(n1, *CLOUD_COVER)
    turn = node("ShaderNodeVectorRotate", rotation_type="Z_AXIS")
    put(turn.inputs["Vector"], p)
    turn.inputs["Angle"].default_value = az + 0.6
    streak = calc("MULTIPLY", smooth(noise(vmath("MULTIPLY", turn.outputs[0], (0.22, 1.35, 1.0)), 1.0, 6.0, 0.66, 0.6),
                                     0.52, 0.74), 0.45)
    # ... and a low line of small cumulus round the horizon, wider than tall,
    # which is all the sky a street camera sees
    far = calc("MULTIPLY", smooth(noise(vmath("MULTIPLY", d, (3.2, 3.2, 17.0)), 1.0, 8.0, 0.60, 0.3), 0.50, 0.66),
               calc("MULTIPLY", smooth(z, 0.012, 0.035), calc("SUBTRACT", 1.0, smooth(z, 0.085, 0.16))))
    mask = calc("MAXIMUM", calc("MULTIPLY", calc("MAXIMUM", puff, streak), smooth(z, 0.03, 0.16)), far)
    # lit toward the sun, blue-grey away from it: the noise a step sunward
    off = Vector((s.x, s.y, 0.0)).normalized() * 0.16
    n2 = noise(vmath("ADD", p, (off.x, off.y, 0.0)), CLOUD_SCALE, 9.0, 0.62, 0.35)
    litness = calc("ADD", calc("MULTIPLY", calc("SUBTRACT", n1, n2), 5.0), 0.55, clamp=True)
    cloud = vmath("SCALE", mix(litness, (0.46, 0.53, 0.66), (1.00, 0.97, 0.93)), scale=9.0)
    col = mix(calc("MULTIPLY", mask, 0.92), sky.outputs[0], cloud)
    col = mix(smooth(calc("MULTIPLY", z, -1.0), -0.012, 0.004), col, (7.0, 7.6, 8.4))

    lp = node("ShaderNodeLightPath")
    strength = calc("ADD", SKY_VIEW, calc("MULTIPLY", lp.outputs["Is Diffuse Ray"], SKY_LIGHT - SKY_VIEW))
    bg = node("ShaderNodeBackground")
    put(bg.inputs["Color"], col)
    put(bg.inputs["Strength"], strength)
    put(node("ShaderNodeOutputWorld").inputs["Surface"], bg.outputs[0])
    return w


def daylight(sun_from=None):
    """The realistic picture's light: the scene's own lights out, and the
    game's day in (build_world.DAY_RIG): its sun, reddened as the engine's
    atmosphere reddens it, and a clouded sky. `sun_from`: the sun stood that
    way instead (a studio sheet's)."""
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    to = Vector(sun_from).normalized() if sun_from is not None else sun_way()
    sc.world = sky_world(to)
    r = DAY_RIG
    colour = tuple(c * t for c, t in zip(r["sun"], transmittance(math.degrees(math.asin(to.z)))))
    top = max(colour)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = r["lux"] * W_PER_LUX * top
    sun.color = tuple(c / top for c in colour)
    sun.angle = math.radians(r["angle"])
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = to.to_track_quat("Z", "Y").to_euler()


def passes(got, saud, victim, blows):
    """What the effects are drawn over: the render through the engine's tone
    curve -- no anime passes -- its depth in cm, and each blow's shock."""
    return dict(pic=(AP.AL.to_display(got["Image"][..., :3] * EXPOSURE) * 65535.0).astype("uint16"),
                depth=(got["Depth"][..., 0] * 100.0).astype("float32"),
                blows=json.dumps([AP.shock_of(victim, saud, tier=tier, age=age / FPS, row=row) for tier, age, row in blows]))


def shown(p):
    """The picture with the realistic look's hit effects (Tools/look/real_fx.py):
    it is drawn without the comic, so its blows are too."""
    out, D = p["pic"].astype(float) / 65535.0, p["depth"].astype(float)
    on = AP.AL._ON
    AP.AL.apply_style(False)
    try:
        for sh in json.loads(str(p["blows"])):
            out = FX.effects(out, D, sh)
    finally:
        AP.AL.apply_style(on)
    return AP.AL.to_8bit(out)


def keep(path, p):
    """The finished picture at `path`, its passes beside it."""
    from PIL import Image
    d = os.path.join(os.path.dirname(path), "passes")
    os.makedirs(d, exist_ok=True)
    np.savez_compressed(os.path.join(d, os.path.basename(path)[:-4] + ".npz"), **p)
    Image.fromarray(shown(p)).save(path)


def effects(out):
    from PIL import Image
    d = os.path.join(out, "passes")
    for name in sorted(os.listdir(d)):
        Image.fromarray(shown(np.load(os.path.join(d, name)))).save(os.path.join(out, name[:-4] + ".png"))


def video(out, part, parts, only):
    bpy.ops.wm.open_mainfile(filepath=FIGHT)
    saud, victim = bpy.data.objects["Saud_0_Rig"], bpy.data.objects["Brawler_3_Rig"]
    for name in ("Thug_1", "Thug_2"):
        bpy.data.objects[name].hide_render = True
    daylight()
    at, yaw = saud.location.copy(), saud.rotation_euler.z
    line = timeline(saud, victim)
    print("%d frames, %.1f s at %d a second" % (len(line), len(line) / FPS, FPS), flush=True)
    cam = bpy.data.objects["Cam_souq-fight"]
    home = cam.location.copy()
    # the camera slides with the middle of the two men, eased over half a second
    mids = []
    for _a, _v, row, _b in line:
        fwd = Matrix.Rotation(yaw, 3, "Z") @ Vector((0.0, -1.0, 0.0))
        right = Matrix.Rotation(yaw, 3, "Z") @ Vector((-1.0, 0.0, 0.0))
        mids.append((fwd * (float(row["ForwardCm"]) / 200.0) + right * (float(row["RightCm"]) / 200.0)))
    for i, (a, v, row, blows) in enumerate(line):
        if i % parts != part or (only and i not in only):
            continue
        path = os.path.join(out, "f%04d.png" % i)
        if os.path.exists(path):
            continue
        near = mids[max(0, i - 7):i + 8]
        cam.location = home + sum(near, Vector()) / len(near) - mids[0]
        CR.pose_from(saud, a)         # posing resets the man to the origin:
        CR.pose_from(victim, v)       # pose first, then place
        place(saud, victim, row, at, yaw)
        got, e = AP.render_scene(camera=cam, size=(960, 540), samples=16, groups=False)
        keep(path, passes(got, saud, victim, blows))
        print("frame %d" % i, flush=True)


# ------------------------------------------------------------- the stills
STILL_MOVES = ("Cross", "Hook", "Kick", "Knee", "Jab", "Special")


def bring_men():
    with bpy.data.libraries.load(FIGHT, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in MEN]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    return bpy.data.objects["Saud_0_Rig"], bpy.data.objects["Brawler_3_Rig"]


def ground_at(x, y, top=60.0):
    """The lowest surface under (x, y) that faces up: the floor, not a roof."""
    dg = bpy.context.evaluated_depsgraph_get()
    z, floor = top, None
    for _ in range(12):
        hit, loc, nrm, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, z)), Vector((0.0, 0.0, -1.0)))
        if not hit:
            break
        if nrm.z > 0.7:
            floor = loc.z
        z = loc.z - 0.05
    return floor


def clear(a, b):
    d = b - a
    dg = bpy.context.evaluated_depsgraph_get()
    return not bpy.context.scene.ray_cast(dg, a, d.normalized(), distance=d.length)[0]


def stage(fire):
    """A spot by a fire where two men have room and a camera sees them:
    (Saud's place, his yaw, the camera's place and aim), or None."""
    for reach in (2.6, 3.4, 4.5, 6.0):
        for k in range(16):
            ang = k * math.tau / 16.0
            mid = Vector((fire.x + math.cos(ang) * reach, fire.y + math.sin(ang) * reach, 0.0))
            z = ground_at(mid.x, mid.y, fire.z + 2.0)
            if z is None:
                continue
            mid.z = z
            out = Vector((math.cos(ang), math.sin(ang), 0.0))      # away from the fire
            side = Vector((-out.y, out.x, 0.0))
            eye = mid + out * 4.2 + side * 0.9 + Vector((0.0, 0.0, 1.55))
            ends = [mid + side * s + Vector((0.0, 0.0, h)) for s in (-0.8, 0.0, 0.8) for h in (0.4, 1.0, 1.7)]
            if all(clear(eye, e) for e in ends):
                yaw = math.atan2(side.y, side.x) + math.pi / 2.0   # Saud faces along `side`
                return mid - side * 0.5, yaw, eye, mid + Vector((0.0, 0.0, 1.0))
    return None


def stills(out, only):
    import build_map_scenes as BM
    pairs = rows()
    jobs = (("world", [v for v in BM.SHEET_ORDER if v not in ("Prologue", "World") and not v.startswith("Monkey")]),
            ("prologue", ["Prologue"]), ("island", ["MonkeyIsland"]))
    n = 0
    for scene, names in jobs:
        names = [v for v in names if not only or v in only]
        if not names:
            continue
        BM._open(scene)
        lamps = [(o.matrix_world.translation.copy(), bool(o.get("night_fire")), o.get("district"), o.data.type)
                 for o in bpy.data.objects if o.type == "LIGHT"]       # read before daylight() takes them out
        daylight()
        saud, victim = bring_men()
        cam = bpy.data.objects.new("Cam_still", bpy.data.cameras.new("Cam_still"))
        cam.data.lens = 40.0
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.view_layer.update()
        for name in names:
            move = STILL_MOVES[n % len(STILL_MOVES)]
            n += 1
            row = pairs["Street_Pair_Saud_" + move]
            c = int(row["ContactFrames"].split()[0])
            a = frames_of(saud_clip(move), saud)[c]
            v = frames_of(street_clip("Pair_Saud_" + move), victim)[c + 1]
            fires = [at for at, fire, where, _t in lamps if fire and (scene != "world" or where == name)]
            if not fires:
                fires = [at for at, _f, _w, kind in lamps if kind != "SUN"]
            fires.sort(key=lambda p: (round(p.x), round(p.y)))
            spot = None
            for k in range(len(fires)):
                fire = fires[(len(fires) // 2 + k) % len(fires)]
                spot = stage(fire)
                if spot:
                    break
            if not spot:
                print("no clear spot: %s" % name, flush=True)
                continue
            at, yaw, eye, aim = spot
            cam.location = eye
            cam.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
            CR.pose_from(saud, a)
            CR.pose_from(victim, v)
            place(saud, victim, row, at, yaw)
            got, e = AP.render_scene(camera=cam, size=(1280, 720), samples=32, groups=False)
            keep(os.path.join(out, "level-%s.png" % name),
                 passes(got, saud, victim, ((TIER[row["Blows"].split()[0]], 2, row["Blows"].split()[0]),)))
            print("level %s (%s)" % (name, move), flush=True)


def main():
    args = sys.argv[1:]
    what, out = args[0], args[1]
    os.makedirs(out, exist_ok=True)
    only = args[args.index("--only") + 1].split(",") if "--only" in args else None
    part, parts = 0, 1
    if "--part" in args:
        i = args.index("--part")
        part, parts = int(args[i + 1]), int(args[i + 2])
    if what == "video":
        video(out, part, parts, set(int(x) for x in only) if only else None)
    elif what == "effects":
        effects(out)
    else:
        stills(out, only)


if __name__ == "__main__":
    main()
