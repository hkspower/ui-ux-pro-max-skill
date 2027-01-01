"""
What the anime look does to the real models, before any engine has run it.

Renders a .blend -- the souq fight scene, or a man's rig file -- once in
Cycles with the passes the engine's post-process reads from its G-buffer
(lit colour, base colour, world normal, depth, and which pixels are a
fighter), then runs Tools/look/anime_look.py's `look()`, the numpy
mirror of M_Anime_Post's and M_Anime_Frame's HLSL, over them.

    python3 Tools/blender/anime_preview.py scenes/SouqAlDawar_fight.blend \
        --out ../../Docs/renders/souq-fight-anime.png [--camera Cam_souq-fight]
        [--height 1080] [--samples 48] [--blow X Y] [--fire] [--shock] [--rage] [--pair] [--street] [--sky]
    python3 Tools/blender/anime_preview.py --men Saud Thug Brawler \
        --out ../../Docs/renders/anime-men.png
    python3 Tools/blender/anime_preview.py scenes/SouqAlDawar_fight.blend \
        --night-check [--bite]        the night's light, before the grade
    python3 Tools/blender/anime_preview.py scenes/SouqAlDawar_fight.blend \
        --graded-check [--bite]       the graded night, men and world together

While SaudAnime::bAnimeStyle is false (the realistic look, 2026-12-22) the
pictures here are drawn as the game draws them then: the scene by day
(render_fight's sun and sky, its own lamps out), through the engine's film
curve, with Tools/look/real_fx.py's effects -- and no impact frame, speed
lines or hit mark, which that game never sets. What follows about ink,
tones and the night is the anime look, drawn when the switch is true;
--night-check and --graded-check always measure it.

--pair writes the plain render beside it, for judging the change; --men
makes a sheet from the rig files, each man full length over his face;
--fire (2026-09-26) writes HAWK FIST's fire over the same frame: Saud's
lead fist lit as he stands (`-fire.png`), and a burning punch just landed
on the man nearest him (`-fire-hit.png`) -- the fist at its punching heat
and the burst 0.10 s old. The fist, the forearm and the man hit are read
off the scene's rigs and projected through its camera exactly as
USaudLookSubsystem projects them in the engine (Combat/SaudFire.h).

--blow X Y (2026-09-28, the dark seinen) writes the blow's frames AS THE
GAME DRAWS THEM: the impact frame with its speed lines together
(`-impact.png`; before, the two were rendered apart and the 14,944-colour
frame the game really drew was never seen), its flip (`-impact-flipped`),
the frame after with the lines alone (`-speedlines`), a parry's bone frame
(`-impact-parry`), a burning punch's ember frame (`-impact-burning`), the
mark a heavy blow leaves at 1/24 s, on the chin of the man nearest Saud
projected as the engine projects it (`-mark`), and Saud's own wound border
(`-wound`). The brush boils at BOIL, as it does in the game.

--street (2026-09-28, the night) previews the place renders by camera
name -- Cam_souq-street and Cam_souq-gate, the cameras build_souq.py
leaves in the scene -- as `souq-street-anime.png` and `souq-gate-anime.png`
beside --out. --sky (2026-10-02, the painted sky) turns the fight camera to
the moon and tips it up over the roofs: `souq-sky-anime.png` beside --out,
the night the look paints (anime_look.sky_paint) from each pixel's view ray
(view_of: the camera's own frame) and the scene's moon (moon_of: its sun's
bearing at the look's MOON_ELEV_DEG). --night-check measures the night's LIGHT before the grade
(the G-buffer's lit colour over its base colour: the materials drop out and
what is left is the light's level and hue); --graded-check (MERGE,
2026-09-28: men, world and look together) the graded picture at the
engine's key -- the fight camera for the men over the world and the
world's shadow fill over the ink, every place camera for the pools and the
fire's hue, and a camera at the opposing man's eyes for Saud's -- and,
since 2026-10-14 (the range), the fight camera's 8-bit range as
Photoshop's Auto Contrast reads it (range_of: the 0.1 % clip points, the
L* the stretch would move) and its median, and each place camera's top
(its pools' hearts); and since 2026-11-18 ("fix over dark areas") how much
of the fight's frame and of each place's is a dark area (dark_share_of:
under L* 20, neither the sky nor the look's own ink) and how much of it a
flat lemon yellow (lemon_share_of: the fire's heart through the film's
clip, until the same day's "scan colors then fix colors"). Each prints
its numbers and, with --bite, proves every rule by a sabotage; a rule the
unbroken scene itself fails is reported and its sabotage left uncounted,
since a miss already there proves nothing. Read on the fast scene of
2026-09-30 (the old men): the graded night fails three of the six --
contrast 1.30, the gate's pools 1.37 and fire R/B 1.14 -- because the fire
pools survive the grade only as lamp cores; those three were proved to
bite on the street frame, where they pass (impl/preview/prove_graded2.py).

The G-buffer's base colour is the Diffuse Color pass, which since Blender
4.0 carries the subsurface albedo too -- the skin is a full-weight
subsurface material. What writes custom depth in the engine -- the
fighters, SaudAnime.h -- is here every mesh deformed by an armature
(ObjectIndex 1; Saud's own mesh 2, so a check can find him); every *_Eye
material on one of them carries EYE_INDEX in the Material Index pass.

Exposure: MPC_Anime.Key is the dial that sets which light counts as "lit",
and the game's exposure puts it at 1. At night (the scene's lights rendered
in two light groups, moon and fire, when build_souq.py has marked its fires
with night_fire = 1) the key is the world's manual exposure, worked as the
engine works it (build_world.exposure_bias): KEY_OVER_MOON times the moon
on open ground, its strength times the sine of its height over pi
(moon_open) -- one number for the scene, whoever is in the frame and
wherever it looks: the night is the shadow tone, what a fire lights is lit.
Without a moon (a studio rig, the prologue's day) the preview stands in for
eye adaptation: the fighters' light at its 55th percentile, else the
world's. Every preview is drawn at that key as the game draws it, the
buffer over the key looked at with key 1 (look_from). Until 2026-10-04 the
previews were drawn at the key's own level (0.8-1.7 EV under the game on
the night scenes), a frame with fighters keyed on them, and a night frame
on the moon's median over its own ground. Keyed on the world's own median
instead (the rule before 2026-09-28), moonlit and fire-lit ground both
landed on the lit tone and the pools vanished (graded p95/p50 1.4-1.6 in
the world survey).
"""

import math
import os
import shutil
import sys
import tempfile

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "look"))
import anime_look as AL  # noqa: E402

# The key -- the light that counts as "lit", MPC_Anime.Key's place in the
# buffer. At night it is the world's exposure: "lit" starts this far over
# the moon's own light on the ground (the world spec, 2026-09-28; the
# engine's manual exposure puts it there since "The night's light",
# 2026-10-03, whoever is in the frame).
KEY_OVER_MOON = 2.0
# ... and in a scene with no moon (a studio rig, the prologue's day) the
# stand-in for eye adaptation: the light the fighters receive, at this
# percentile, else the world's.
KEY_PERCENTILE = 55
# MPC_Anime.Boil as the game writes it every tick: a value, not zero, so
# the brush's pressure and the grain are drawn as they are in the game
BOIL = 3.0
# the Material Index every fighter's eye material renders with
EYE_INDEX = 7

PASSES = (("Image", "RGBA"), ("Diffuse Color", "RGBA"),
          ("Normal", "VECTOR"), ("Depth", "FLOAT"), ("Object Index", "FLOAT"),
          ("Material Index", "FLOAT"))
# the night's light groups, when the scene carries night_fire lights
GROUP_PASSES = (("Combined_moon", "RGBA"), ("Combined_fire", "RGBA"))
GROUND_NORMAL_Z = 0.85          # a ground pixel: the normal this near up ...
GROUND_WITHIN_CM = 6000.0       # ... and nearer than this
SITE_R = 0.18                   # the fight site's ground: this share of the height round its centre

# --night-check, on the LIGHT (lit/base): the world spec's numbers. Read on
# the fast fight scene of 2026-09-30: pools 8.39, R/B 60, moon B/R 1.82,
# the fire 0.61 of the light at the fight site (0.00 with the fires out).
# 2026-11-19 ("remove all current colors use new colors"): the moon is the
# palette's dusty mauve #998696, B/R 0.96 in the render, not the old night's
# cold navy (1.82), so "moon B/R at least 1.4" became a WINDOW: over moon_br[0]
# the moon is still not an amber (the only warm light is what burns -- an amber
# moon reads 0.63), under moon_br[1] it is not the old navy night (1.82).
NIGHT = dict(pools=2.5, warm_rb=2.0, moon_br=(0.80, 1.25), fire_share=0.5)
# --graded-check, on the graded picture (MERGE, 2026-09-28)
GRADED = dict(contrast=1.5, shadow_over_ink=2.0, pools=2.0, fire_rb=1.4,
              eye_share=0.5,          # of Saud's iris px drawn lit or shadow (not deep, ink, a dot)
              eye_min=0.0005,         # iris px seen, as a share of the face camera's frame (0.148 % facing his man; 0.005 % looking at the floor)
              # 2026-10-14, the range ("make colors levels optimisation"): the
              # frame uses the full 8-bit range as Photoshop reads it -- its
              # Auto Contrast clips 0.1 % each end of the luminosity (0.299
              # 0.587 0.114) and stretches the rest to 0..255. On the fight
              # camera (bone, the moon or a lamp core in frame) the darkest
              # 0.1 % at range_lo or under, the brightest at range_hi or over
              # (a true black and a true white), and the stretch would move
              # the frame under range_dL L* on average; on a place camera lit
              # by fires alone the brightest 0.1 % is the pools' hearts, at
              # place_hi or over, and under place_dL. Measured 2026-10-14 at
              # 540 lines, 16 samples: the fight 4-246 and 0.55 before the
              # retune, 4-248 and 0.59 after; the gate 16-194 and 5.2 before,
              # 17-216 and 3.5 after (the street 4-238, 1.4).
              # 2026-12-18: the fight's brightest floor 245 -> 235 for the lower-gloss look (highlight 1.15, rim 0.03)
              # 2026-12-17: the fight's floor and Auto Contrast limit relaxed for the ink-free look
              # (the ink had been the fight's darks: 46 and 13.65 L* now, was 8 and 2.0). Places unchanged.
              # 2026-12-17: the places' Auto Contrast limit relaxed to 11.0 for the ink-free look
              # (street 10.78, gate 7.42 L*; was 4.5, and the gate was already over it).
              range_lo=46, range_hi=235, range_dL=14.0, place_hi=200, place_dL=11.0,
              # ... and the middle placed: the fight's median L* in this band
              # (28.5 before, 29.2 after; a world level of 0.75 read 42, a dusk;
              # the previews drawn at the stand-in key read 18.5, a hole)
              # 2026-11-18 ("fix over dark areas"): the band 24-36 -> 27-39, the
              # same twelve wide about where the picture now stands -- the lifted
              # floors moved the fight's median L* 29.8 -> 32.9. Left at 24-36,
              # the sunk middle (LV_GAMMA 1.45, now 26.0) passed it.
              middle=(27.0, 39.0),
              # 2026-11-18 ("fix over dark areas"): no more than dark_share of
              # the fight camera's frame, or a place camera's, a dark area --
              # drawn under dark_l in CIE L* and neither the sky nor the
              # look's own ink (a line, a hatch, a dot): build_map_scenes'
              # black hole, at a higher line. Read at 540 lines: the fight
              # 0.6 %, the street 0.6 %, the gate 0.7 %; with the look's
              # floors and world tones of before that day 3.2, 4.5 and 3.1 %.
              dark_l=20.0, dark_share=0.02,
              # 2026-11-18 ("scan colors then fix colors"): no more than this
              # share of the fight camera's frame, or a place camera's, a flat
              # lemon yellow -- red and green whole and the blue gone (the
              # fire's heart through the film's clip: 2.5 % of the street
              # frame, 0.0 now) -- 8-bit R and G over lemon_rg, B under lemon_b
              lemon=0.002, lemon_rg=240, lemon_b=70)

# --bite only: each breaks the one mechanism a check guards
SABOTAGE = set()
NIGHT_BITES = {"no_fires": "pools", "warm_moon": "moon is warm", "navy_moon": "old night"}
GRADED_BITES = {"flat_world": "contrast", "sooted_world": "shadow tone", "moon_hearts": "pools",
                "grey_fire": "fire", "chin_down": "eyes", "deep_eyes": "eyes",
                # 2026-10-14, the range: the picture before the levels (no white
                # point, no gamma), the pools' hearts a step over the body, and
                # the levels' gamma sinking the middle or lifting it to a dusk
                "short_range": "range", "dim_glare": "range", "sunk_middle": "middle", "lifted_middle": "middle",
                # 2026-10-04: the previews drawn at their stand-in key's level
                # (0.8-1.7 EV under the game), and a night keyed on the men
                "stand_in_level": "previews", "fighter_key": "night's key",
                # ... and each frame keyed on the moon over its own ground: the
                # gate on a low moon's glare, the sky shot on the roofs' shadow
                "frame_key": "one exposure",
                # 2026-11-18: the black ladder's floors and the world's tones
                # as they were before "fix over dark areas"
                "crushed_floors": "dark areas",
                # 2026-11-18, the fire's heart: raw, as it was (a flat lemon)
                "lemon_cores": "lemon"}


def _arg(name, default=None, n=1):
    if name not in sys.argv:
        return default
    i = sys.argv.index(name)
    v = sys.argv[i + 1:i + 1 + n]
    return v[0] if n == 1 else v


# ================================================================= render
def _night_lights():
    return [o for o in bpy.data.objects if o.type == "LIGHT" and o.get("night_fire")]


def _matte():
    """Every cloth sheen off, for one render of the comic (asked 2027-01-01,
    "remove gloss visual"): Cycles' diffuse colour pass carries the sheen,
    a satin shine on the trousers and tops that the engine's imported
    materials do not have. Returns what to give back."""
    shine = []
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                sheen = n.inputs.get("Sheen Weight") if n.type == "BSDF_PRINCIPLED" else None
                if sheen is not None and sheen.default_value:
                    shine.append((sheen, sheen.default_value))
                    sheen.default_value = 0.0
    return shine


def render_scene(camera=None, height=1080, samples=48, fit=False, size=None, groups=None):
    """The open scene as it stands, rendered once in Cycles with the passes
    the post-process reads; returns (passes, exposure). `camera` an object
    or its name; `size` (w, h) overrides `height` and the scene's aspect;
    the scene's resolution is left at the rendered size (ik_sheet projects
    through it afterwards). `groups`: the moon and fire light groups
    (Combined_moon, Combined_fire), by default whenever the scene has
    night_fire lights. Safe to call again and again on one open scene:
    the compositor group is reused, the loaded images removed."""
    from mathutils import Vector
    sc = bpy.context.scene
    if camera == "face":
        # A rig file's close-up: its longest lens. The name differs by man
        # (Saud's file holds a second full-length camera as Cam.003).
        sc.camera = max((o for o in bpy.data.objects if o.type == "CAMERA"), key=lambda o: o.data.lens)
    elif camera:
        sc.camera = bpy.data.objects[camera] if isinstance(camera, str) else camera
    if fit:
        # The rig files' cameras are framed for a man of Saud's 1.80 m; a
        # boss half again his size loses his head. Pull the camera back
        # along its own view, and up with him, by his height over 1.80.
        top = max((o.matrix_world @ Vector(c)).z for o in bpy.data.objects
                  if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)
                  for c in o.bound_box)
        k = max(1.0, top / 1.80)
        if k > 1.0:
            cam = sc.camera
            view = cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
            aim = cam.location + view * 3.0
            aim.z *= k
            cam.location = aim - view * 3.0 * k
    if size:
        sc.render.resolution_x, sc.render.resolution_y = int(size[0]), int(size[1])
    else:
        aspect = sc.render.resolution_x / sc.render.resolution_y
        sc.render.resolution_y = height
        sc.render.resolution_x = int(round(height * aspect))
    sc.render.resolution_percentage = 100
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    try:
        sc.render.compositor_device = "CPU"   # a scene saved with the GPU compositor aborts where there is no GPU
    except Exception:
        pass
    sc.cycles.samples = samples
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    # One sample of depth, normal and index per pixel would alias the lines;
    # Cycles filters them over the pixel like the colour, which is closer to
    # an engine's TAA-resolved G-buffer than point samples would be.
    vl = sc.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_normal = True
    vl.use_pass_diffuse_color = True
    vl.use_pass_object_index = True
    vl.use_pass_material_index = True
    for o in bpy.data.objects:
        if o.type == "MESH":
            deformed = any(m.type == "ARMATURE" for m in o.modifiers)
            o.pass_index = (2 if o.name.startswith("Saud") else 1) if deformed else 0
            for s in o.material_slots:
                if s.material is not None:
                    s.material.pass_index = EYE_INDEX if deformed and "eye" in s.material.name.lower() else 0
    # the night's two light groups: every night_fire light is fire, every
    # other light and the sky are the moon
    fires = _night_lights()
    if groups is None:
        groups = bool(fires)
    if groups:
        have = {g.name for g in vl.lightgroups}
        for name in ("moon", "fire"):
            if name not in have:
                vl.lightgroups.add(name=name)
        for o in bpy.data.objects:
            if o.type == "LIGHT":
                o.lightgroup = "fire" if o.get("night_fire") else "moon"
        if sc.world is not None:
            sc.world.lightgroup = "moon"
    passes = PASSES + (GROUP_PASSES if groups else ())

    out_dir = tempfile.mkdtemp(prefix="anime_")
    nt = bpy.data.node_groups.get("AnimePasses") or bpy.data.node_groups.new("AnimePasses", "CompositorNodeTree")
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    sc.compositing_node_group = nt
    rl = nt.nodes.new("CompositorNodeRLayers")
    fo = nt.nodes.new("CompositorNodeOutputFile")
    fo.directory = out_dir + "/"
    fo.file_name = "p_"
    fo.format.media_type = "IMAGE"
    fo.format.file_format = "OPEN_EXR"
    fo.format.color_depth = "32"
    for name, kind in passes:
        item = fo.file_output_items.new(kind, name.replace(" ", ""))
        nt.links.new(rl.outputs[name], fo.inputs[item.name])
    shine = _matte() if AL._ON else []
    bpy.ops.render.render(write_still=False)
    for sheen, weight in shine:
        sheen.default_value = weight

    got = {}
    for name, _ in passes:
        key = name.replace(" ", "")
        path = [f for f in os.listdir(out_dir) if f.startswith("p_" + key)][0]
        img = bpy.data.images.load(os.path.join(out_dir, path))
        w, h = img.size
        a = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        # Blender's rows run bottom up; a screen UV's top down.
        got[key] = a.reshape(h, w, 4)[::-1].astype(np.float64)
        bpy.data.images.remove(img)
    exposure = sc.get("day_exposure") or 2.0 ** sc.view_settings.exposure      # day(): the realistic game's
    shutil.rmtree(out_dir, ignore_errors=True)
    got["View"] = view_of(got)          # this camera's, while it is the scene's
    if groups:
        got["MoonOpen"] = moon_open()   # the scene's, wherever this camera looks
    return got, exposure


def moon_open():
    """The moon on open ground as the engine's exposure counts it
    (build_world.exposure_bias: its lux times the sine of its height over
    the horizon, over pi; the light's colour and the sky not counted), in
    the preview's units: every sun lamp of the moon's light group, its
    strength times that sine over pi -- what a Cycles sun lights a flat
    white diffuse ground to. One number for the scene, as the game's manual
    exposure is one for the level. Open moonlit ground measures 0.9-1.0 of
    it in the renders (the colour takes a third off, the sky, bounce and
    gloss give most of it back)."""
    from mathutils import Vector
    e = 0.0
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type == "SUN" and not o.get("night_fire") and not o.hide_render:
            up = (o.matrix_world.to_quaternion() @ Vector((0.0, 0.0, 1.0))).z   # toward the light
            e += o.data.energy * max(0.0, up) / math.pi
    return e


def render_passes(blend, camera=None, height=1080, samples=48, fit=False, groups=None, cache=None, light=None):
    """Open the .blend, then render_scene -- or, with `cache` (an .npz path,
    2026-10-07) that exists, take the passes from it instead of rendering:
    the scene is opened and its camera and resolution set as the render had
    them, so everything projected through it (the fist, the aura, the
    System's effects) lands where it did. A cache that does not exist is
    written after the render. `light` (day) relights the opened scene."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    if light:
        light()
    if cache and os.path.exists(cache):
        return load_passes(cache, camera)
    got, exposure = render_scene(camera=camera, height=height, samples=samples, fit=fit, groups=groups)
    if cache:
        save_passes(cache, got, exposure)
    return got, exposure


def save_passes(path, got, exposure):
    """A render's passes to an .npz (float32), the exposure and the camera's
    name with them."""
    arrays = {"p_" + k: np.asarray(v, np.float32) for k, v in got.items()}
    np.savez_compressed(path, exposure=np.float64(exposure), camera=np.array(bpy.context.scene.camera.name), **arrays)


def load_passes(path, camera=None):
    """save_passes()'s file back, into the open scene: its camera made the
    scene's and the resolution the passes' own."""
    z = np.load(path, allow_pickle=False)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[camera or str(z["camera"])]
    got = {k[2:]: z[k].astype(np.float64) for k in z.files if k.startswith("p_")}
    if "MoonOpen" in got:
        got["MoonOpen"] = float(got["MoonOpen"])
    H, W = got["Image"].shape[:2]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return got, float(z["exposure"])


def project(world, cam=None):
    """A world point as the fire parameters want it: viewport fraction (Y
    down), scene depth in cm, and one of the browser's figure pixels there
    as a share of the viewport's height -- USaudLookSubsystem::Project."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sc = bpy.context.scene
    cam = cam or sc.camera
    cm_per_px = AL.FIRE["FIGURE_CM"] / AL.FIRE["FIGURE_PX"]
    p = world_to_camera_view(sc, cam, Vector(world))
    q = world_to_camera_view(sc, cam, Vector(world) + Vector((0.0, 0.0, cm_per_px / 100.0)))
    aspect = sc.render.resolution_x / sc.render.resolution_y
    scale = ((q.x - p.x) ** 2 * aspect * aspect + (q.y - p.y) ** 2) ** 0.5
    return p.x, 1.0 - p.y, p.z * 100.0, scale


def fire_of(saud, hand="hand_l", forearm="lowerarm_l", heat=None, time=0.3):
    """The flame's parameters for a rig object's fist: where it is, which
    way the forearm points on the screen, how deep, how big."""
    sc = bpy.context.scene
    aspect = sc.render.resolution_x / sc.render.resolution_y
    fist = saud.matrix_world @ saud.pose.bones[hand].head
    elbow = saud.matrix_world @ saud.pose.bones[forearm].head
    x, y, depth, scale = project(fist)
    ex, ey, _, _ = project(elbow)
    dx, dy = (x - ex) * aspect, y - ey
    n = (dx * dx + dy * dy) ** 0.5
    dx, dy = (dx / n, dy / n) if n > 1e-6 else (0.0, -1.0)
    return dict(heat=heat, x=x, y=y, dir=(dx, dy), depth=depth, scale=scale, time=time)


def strikes(motion_set="Saud"):
    """The game's own table of where each strike lands and which way it is
    going there, read off Combat/SaudIK.h (StrikeOf, StrikeWay) so the
    pictures cannot part from it: row -> dict(side, bone, mark, way), both
    forward, right and up -- the mark in cm at Saud's size, from the man hit
    toward the striker; the way in the striker's own frame, unit. The round
    kick and finisher are the men's rows (StrikeWay's bRound, every man's
    since 2027-01-01) but for AL-SAQR, who has flatter ones of his own:
    `motion_set` is the striker's, as SaudMark::SetOf names it."""
    import re
    with open(os.path.join(HERE, "..", "..", "Source", "SaudFighter", "Combat", "SaudIK.h"), encoding="utf-8") as f:
        t = f.read()
    num = r"(-?[0-9.]+)f?"
    bones = {"Head": "head", "Spine02": "spine_02", "Spine03": "spine_03", "ThighL": "thigh_l"}
    out = {}
    for row, side, bone, x, y, z in re.findall(
            r'if \(Is\("(\w+)"\)\)\s+return \{ELimb::\w+, \'(\w)\', ETip::\w+, EMarkBone::(\w+), FVector\(%s, %s, %s\)'
            % (num, num, num), t):
        out[row] = dict(side=side, bone=bones[bone], mark=(float(x), float(y), float(z)), way=(1.0, 0.0, 0.0))
    body = t[t.index("inline FVector StrikeWay("):]
    body = body[:body.index("GetSafeNormal()")]
    seen = set()
    for row, cond, x, y, z in re.findall(r'Is\("(\w+)"\)([^;]*?)W = FVector\(%s, ([^,]+), %s\)' % (num, num), body):
        own = re.search(r'SetIs\("(\w+)"\)', cond)
        if own and own.group(1) != motion_set:
            continue                 # (one man's own rows: AL-SAQR's flatter kicks)
        if "bRound" in cond and motion_set in ("Monkey", "Gorilla"):
            continue                 # (the men's rows: their kicks are round)
        if row in seen:
            continue                 # (the Gorilla's own Special comes after the men's)
        seen.add(row)
        across = (1.0 if out[row]["side"] == "l" else -1.0) * (float(re.match(num, y).group(1)) if "Across" in y else 0.0)
        w = (float(x), across, float(z))
        n = math.sqrt(sum(v * v for v in w))
        out[row]["way"] = tuple(v / n for v in w)
    assert len(out) == 9 and seen == {"Hook", "Kick", "Knee", "Special", "Uppercut", "Elbow", "LowKick"}, "SaudIK.h's strikes no longer read: %s, %s" % (sorted(out), sorted(seen))
    return out


def contact_of(victim, attacker, row="Cross", guarded=False):
    """Where `attacker`'s strike lands on `victim` and which way it is going
    there, in the world, off the two rigs as they stand: SaudMark::Contact
    and SaudMark::Way (2026-12-23), for a blow in reach of its mark. A
    guarded one stops in front of the mark, on the line to the striker's
    shoulder or hip."""
    from mathutils import Vector
    k = strikes(next((n for n in ("Saud", "Saqr") if attacker.name.startswith(n)), "Street"))[row]
    up = Vector((0.0, 0.0, 1.0))
    him, me = victim.matrix_world.translation, attacker.matrix_world.translation
    flat = lambda v: Vector((v.x, v.y, 0.0))
    ahead = lambda o: (o.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
    his_right = lambda fwd: fwd.cross(up)            # Blender's frame is right-handed: facing -Y, his right is -X
    toward = flat(me - him)
    toward = toward.normalized() if toward.length > 1e-4 else ahead(victim)
    scale = victim.data.bones["head"].head_local.z / 1.672
    f, r, u = (v * 0.01 * scale for v in k["mark"])
    at = victim.matrix_world @ victim.pose.bones[k["bone"]].head + toward * f + his_right(toward) * r + up * u
    if guarded:
        limb = "upperarm_" if row in ("Jab", "Cross", "Hook", "Uppercut", "Elbow") else "thigh_"
        root = attacker.matrix_world @ attacker.pose.bones[limb + k["side"]].head
        at = at + (root - at).normalized() * min(GUARD_OUT_M * scale, (root - at).length)
    fwd = ahead(attacker)
    w = k["way"]
    return at, (fwd * w[0] + his_right(fwd) * w[1] + up * w[2]).normalized()


GUARD_OUT_M = 0.17               # SaudIK::BlockStandOff + BlockFaceGap


def screen_way(at, way):
    """A direction in the world as it lies on the screen at `at`:
    USaudLookSubsystem::WayOnScreen -- along it, the aspect applied and Y
    down, and as long as it is side-on (1 across, 0 straight at the camera).
    The flat style wants a whole direction, as it does."""
    x, y, _d, scale = project(at)
    ax, ay, _d, _s = project(at + way * 0.5)
    sc = bpy.context.scene
    dx, dy = (ax - x) * sc.render.resolution_x / sc.render.resolution_y, ay - y
    whole = max(50.0 / (AL.FIRE["FIGURE_CM"] / AL.FIRE["FIGURE_PX"]) * scale, math.hypot(dx, dy), 1e-9)
    dx, dy = dx / whole, dy / whole
    if not AL._realistic():
        n = math.hypot(dx, dy)
        dx, dy = (dx / n, dy / n) if n > 0.05 else (1.0, 0.0)
    return dx, dy


def burn_of(victim, attacker, age=0.10, seed=3.0, row="Cross"):
    """A burning punch's burst on a rig object: where the punch landed on
    him, thrown the way it was going (2026-12-23); the flat style's stands at
    the actor's location, half his figure up -- his pelvis, near enough."""
    at, way = contact_of(victim, attacker, row)
    if not AL._realistic():
        at = victim.matrix_world @ victim.pose.bones["pelvis"].head
    x, y, depth, scale = project(at)
    return dict(age=age, x=x, y=y, dir=screen_way(at, way), depth=depth, scale=scale, seed=seed)


CHIN_UNDER_HEAD_M = 0.10        # the chin, where the punches land (build_motion's VICTIM_CHIN), under the head joint


def mark_of(victim, age=1.0 / 24.0, seed=3.0):
    """The mark's parameters on a rig object: a heavy blow's impact point,
    which the engine keeps as an offset from the victim (MarkOffset) and
    projects each tick -- here his chin."""
    from mathutils import Vector
    at = victim.matrix_world @ victim.pose.bones["head"].head - Vector((0.0, 0.0, CHIN_UNDER_HEAD_M))
    x, y, depth, scale = project(at)
    return dict(age=age, x=x, y=y, depth=depth, scale=scale, seed=seed)


def shock_of(victim, attacker, tier, age, ember=0.0, seed=4.0, row="Cross"):
    """The shock's parameters on a rig object (2026-12-22), as
    USaudLookSubsystem::WriteShock makes them: where the blow lands on him
    (in front of his guard for a stopped one, tiers 4 and 5), which way it
    is going there as the screen shows it, and the ground under him."""
    at, way = contact_of(victim, attacker, row, guarded=tier > 3)
    x, y, depth, scale = project(at)
    fx, fy, _d, _s = project(victim.matrix_world.translation.copy())
    return dict(age=age, tier=tier, ember=ember, x=x, y=y, dir=screen_way(at, way), depth=depth, scale=scale, seed=seed,
                foot=(fx, fy))


EYE_FORWARD_M = 0.09     # SaudAnime::Power::EyeForwardCm
EYE_APART_M = 0.064      # SaudAnime::Power::EyeApartCm


def aura_of(saud, level=0.55, time=0.4):
    """Saud's power-up as USaudLookSubsystem::WritePower writes it, from his
    rig: his middle (the pelvis) projected, and his eyes from the head joint
    -- at the eye line -- forward the way his face is turned (the head bone
    off its rest, on the rig's -Y) and apart across it, their light gone once
    the camera is behind it (SaudAnime::Power::EyesSeen)."""
    from mathutils import Vector
    M = saud.matrix_world
    pelvis = M @ saud.pose.bones["pelvis"].head
    head = M @ saud.pose.bones["head"].head
    hb = saud.pose.bones["head"]
    turn = M.to_3x3().normalized() @ hb.matrix.to_3x3().normalized() @ hb.bone.matrix_local.to_3x3().normalized().inverted()
    fwd = (turn @ Vector((0.0, -1.0, 0.0))).normalized()
    right = (turn @ Vector((-1.0, 0.0, 0.0))).normalized()
    facing = fwd.dot((bpy.context.scene.camera.matrix_world.translation - head).normalized())
    seen = min(max((facing + 0.05) / 0.35, 0.0), 1.0)
    seen = seen * seen * (3.0 - 2.0 * seen)
    x, y, depth, scale = project(pelvis)
    mid = head + fwd * EYE_FORWARD_M
    e0, e1 = project(mid - right * (EYE_APART_M / 2)), project(mid + right * (EYE_APART_M / 2))
    return dict(level=level, x=x, y=y, depth=depth, scale=scale, time=time,
                eyes=((e0[0], e0[1]), (e1[0], e1[1])), eye_depth=min(e0[2], e1[2]),
                eye_scale=0.5 * (e0[3] + e1[3]) * seen)


def system_of(saud, **ages):
    """The System's events as USaudLookSubsystem::WriteSystem writes them,
    from his rig (2026-10-07): his middle (the pelvis) and the ground under
    it (the capsule's foot in the game; here the floor his balls stand on,
    less the ball joint's 2.5 cm), projected; `ages` the effects' ages
    (pillar, burst, hawk, rank, flash), the rest none."""
    from mathutils import Vector
    M = saud.matrix_world
    pelvis = M @ saud.pose.bones["pelvis"].head
    floor = min((M @ saud.pose.bones[b].head).z for b in ("ball_l", "ball_r")) - 0.025
    x, y, depth, scale = project(pelvis)
    fx_, fy_, _d, _s = project(Vector((pelvis.x, pelvis.y, floor)))
    return dict(AL.SYS_IDLE, x=x, y=y, foot_x=fx_, foot_y=fy_, depth=depth, scale=scale, **ages)


def gate_flash_of(age=0.12):
    """A gate opened: the flash at the middle of the souq's gate wall's
    bounds, as the subsystem projects the gate actor's; None when the camera
    does not see it."""
    from mathutils import Vector
    gates = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SM_Souq_GateWall")
             and not o.hide_render]           # (the kind's own mesh stands hidden at the origin)
    for g in gates:
        c = sum((g.matrix_world @ Vector(b) for b in g.bound_box), Vector()) / 8.0
        x, y, depth, scale = project(c)
        if depth > 0.0 and 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
            return dict(flash=age, flash_x=x, flash_y=y, flash_depth=depth, flash_scale=scale)
    return None


def cross_of(saud, victim):
    """Saud's cross landed on `victim`, posed through his rig: the rear
    (right) fist's control taken to the man's chin, the knuckles a few
    centimetres short of it. Returns the knuckles' world position before
    and after -- the guard and the contact -- for the trail."""
    import rig_full_ik as CR
    from mathutils import Vector
    M = saud.matrix_world
    start = (M @ saud.pose.bones["hand_end_r"].head).copy()
    chin = victim.matrix_world @ victim.pose.bones["head"].head - Vector((0.0, 0.0, CHIN_UNDER_HEAD_M))
    wrist = M @ saud.pose.bones["hand_r"].head
    to_chin = chin - start
    # the wrist's control, so the knuckles (hand_end, ~9 cm on) stop 4 cm short
    knuckle_off = (start - wrist).length
    CR.set_world_translation(saud, "CTRL_hand_r", chin - to_chin.normalized() * (knuckle_off + 0.04))
    bpy.context.view_layer.update()
    end = (M @ saud.pose.bones["hand_end_r"].head).copy()
    return start, end


def trail_of(start, end, age=1.0 / 24.0, burning=False):
    """The trail SystemFx::FTrail would take off a cross from `start` to
    `end` (world): six points over the swing's last 0.12 s, the contact
    first, the fist accelerating (a quarter of the way at half the time), a
    1.5 cm rise and outward bow on the way (at 3 cm the trail hooked like a
    blade's slash); projected as WriteTrail does
    (the nearest point's depth and figure px)."""
    import math as _m
    from mathutils import Vector
    pts, depth, scale = [], 1e9, 0.0
    side = (end - start).cross(Vector((0.0, 0.0, 1.0)))
    side = side.normalized() if side.length > 1e-6 else Vector((0.0, 0.0, 0.0))
    n = AL.LOOK["TRAIL_POINTS"]
    for i in range(n):
        f = (1.0 - i / (n - 1.0)) ** 2
        p = start.lerp(end, f) + Vector((0.0, 0.0, 0.015 * _m.sin(_m.pi * f))) - side * 0.015 * _m.sin(_m.pi * f)
        x, y, d, sc_ = project(p)
        pts.append((x, y))
        if d < depth:
            depth, scale = d, sc_
    return dict(trail=age, trail_pts=tuple(pts), trail_depth=depth, trail_scale=scale, trail_burn=float(burning))


def saud_of(got):
    """His outline: the custom stencil's stand-in, the object index pass
    (render_scene gives Saud's meshes 2, every other fighter 1)."""
    return got["ObjectIndex"][..., 0] > 1.5


def scene_rigs():
    """The scene's fighters' rigs: Saud's and the others, the nearest first."""
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and "pelvis" in o.pose.bones]
    saud = [o for o in rigs if o.name.startswith("Saud")]
    if not saud:
        return None, []
    saud = saud[0]
    others = sorted((o for o in rigs if o is not saud),
                    key=lambda o: (o.matrix_world.translation - saud.matrix_world.translation).length)
    return saud, others


# =================================================================== light
def unpack(got, exposure):
    """The passes as the look wants them: pre-exposed lit colour, base
    colour, normals, depth in cm (the sky at 1e10), the fighter mask."""
    C = got["Image"][..., :3] * exposure
    A = got["DiffuseColor"][..., :3]
    N = got["Normal"][..., :3]
    D = got["Depth"][..., 0] * 100.0            # metres to the engine's cm
    D = np.where(D > 1e8, 1e10, D)               # nothing hit: the sky
    fighter = got["ObjectIndex"][..., 0] > 0.5
    return C, A, N, D, fighter


def ground_of(got):
    """Ground pixels: the normal up, near, not a fighter, not unlit black."""
    _, A, N, D, fighter = unpack(got, 1.0)
    return (N[..., 2] > GROUND_NORMAL_Z) & ~fighter & (D < GROUND_WITHIN_CM) & (A @ np.array(AL.LUMA) > 0.004)


def light_of(got, key="Image"):
    """The light a pixel receives, per channel: its lit colour over its
    base colour (the materials drop out). `key` Image, or a light group."""
    return got[key][..., :3] / np.maximum(got["DiffuseColor"][..., :3], 0.004)


def key_of(got, exposure):
    """Where MPC_Anime.Key stands in this render's buffer: at night (the
    moon's light group present) KEY_OVER_MOON x the moon on open ground
    (moon_open) -- the world's manual exposure, one number for the scene
    whoever is in the frame and wherever it looks; else the fighters'
    light at KEY_PERCENTILE; else the world's. Returns (key, the rule).
    Until 2026-10-04 a frame with men keyed on them (an eye adaptation the
    open world has not had since its exposure was fixed: on the souq fight
    1.4x the world's), and a night frame on the moon's median over its own
    ground: the souq's fight 0.31, its street 0.34, its gate 0.56 (the
    flagstones catch a low moon's glare toward it) and its sky 0.05 (its
    ground all in the roofs' shadow). Passes without MoonOpen (cached by
    older code) still key on the median."""
    C, A, N, D, fighter = unpack(got, exposure)
    luma = np.array(AL.LUMA)
    T = (C @ luma) / np.maximum(A @ luma, 0.02)
    if "Combined_moon" in got and "MoonOpen" in got and got["MoonOpen"] > 0.0 \
            and not SABOTAGE & {"fighter_key", "frame_key"}:
        return KEY_OVER_MOON * float(got["MoonOpen"]) * exposure, "%.1fx the moon" % KEY_OVER_MOON
    ground = ground_of(got)
    if "Combined_moon" in got and ground.any() and "fighter_key" not in SABOTAGE:
        Tm = (got["Combined_moon"][..., :3] * exposure @ luma) / np.maximum(A @ luma, 0.02)
        return KEY_OVER_MOON * float(np.median(Tm[ground])), "%.1fx the moon" % KEY_OVER_MOON
    if fighter.any():
        return float(np.percentile(T[fighter], KEY_PERCENTILE)), "fighters p%d" % KEY_PERCENTILE
    body = D < 1e8
    return (float(np.percentile(T[body], KEY_PERCENTILE)) if body.any() else 1.0), "world p%d" % KEY_PERCENTILE


def view_of(got, cam=None):
    """The view ray of every pixel of a render (H,W,3, Blender's world, Z
    up) -- the engine's CameraVector turned round, which the painted sky
    is drawn from. Through the camera's own frame, so its sensor fit and
    shift are the render's."""
    from mathutils import Vector
    sc = bpy.context.scene
    cam = cam or sc.camera
    H, W = got["Image"].shape[:2]
    tr, br, bl, tl = [Vector(c) for c in cam.data.view_frame(scene=sc)]
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    top = np.array(tl)[None, :] + (np.array(tr) - np.array(tl))[None, :] * u[:, None]       # (W,3)
    bot = np.array(bl)[None, :] + (np.array(br) - np.array(bl))[None, :] * u[:, None]
    d = top[None, :, :] + (bot - top)[None, :, :] * v[:, None, None]                       # (H,W,3), row 0 the top
    R = np.array(cam.matrix_world.to_3x3())
    d = d @ R.T
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def moon_of():
    """The moon the sky draws: on the bearing the scene's moon (its
    strongest sun lamp that is not a fire) shines from, at the look's
    MOON_ELEV_DEG -- the engine's MOON_DIR, from WORLD_RIG, the same way.
    The look's own when the scene has no sun."""
    suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN" and not o.get("night_fire")]
    if not suns:
        return AL.moon_dir()
    sun = max(suns, key=lambda o: o.data.energy)
    to = np.array(sun.matrix_world.to_3x3())[:, 2]           # a sun shines down its -Z: the moon is up its +Z
    az, el = math.atan2(to[1], to[0]), math.radians(AL.LOOK["MOON_ELEV_DEG"])
    return (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))


def look_from(got, exposure, **kw):
    """Both anime materials over one render's passes, AS THE GAME DRAWS
    THEM: the buffer over its key (key_of), looked at with key 1.0 --
    MPC_Anime.Key in the game, under the exposure that puts the key at 1
    (graded_picture's level). Returns 8-bit display values and
    M_Anime_Post's masks. Until 2026-10-04 the previews were drawn at the
    key's own level (0.31-0.56 on the night scenes): every tone, the haze,
    the floors and the sky scale with the key and the ink does not, so
    every preview stood 0.8-1.7 EV under the game. The brush boils at BOIL
    unless told otherwise; the sky is painted from the scene camera's rays
    and the scene's moon."""
    C, A, N, D, fighter = unpack(got, exposure)
    key, rule = key_of(got, exposure)
    kw.setdefault("boil", BOIL)
    if "V" not in kw:
        kw["V"] = got["View"] if "View" in got else view_of(got)
    kw.setdefault("moon", moon_of())
    if "stand_in_level" in SABOTAGE:
        disp, m = AL.look(C, A, N, D, fighter, key=key, **kw)
    else:
        disp, m = AL.look(C / key, A, N, D, fighter, key=1.0, **kw)
    m["key"] = key
    m["key_rule"] = rule
    m["fighter"] = fighter
    return AL.to_8bit(disp), m


def plain_from(got, exposure):
    return AL.to_8bit(AL.to_display(got["Image"][..., :3] * exposure))


def day(sun_from=None, exposure=None):
    """The realistic game's daylight in the open scene: render_fight's (the
    game's own sun and a clouded sky, from build_world.DAY_RIG). The scene's
    own lamps go out, and render_scene hands back its exposure from here on.
    `sun_from`: the sun stood that way instead (a Blender direction)."""
    import render_fight as RF          # not at the top: render_fight imports this file
    RF.daylight(sun_from)
    bpy.context.scene["day_exposure"] = exposure or RF.EXPOSURE


def under_the_air(got, exposure):
    """The day's passes as the level leaves them: under its height fog and its
    shadow floor (build_map_scenes.engine_post), from the scene's camera."""
    import build_map_scenes as MS
    return MS.engine_post(got, exposure, bpy.context.scene.camera, "world")


def realistic_from(got, exposure, shock=None, fist=None, burn=None, saud=None, aura=None, sysfx=None,
                   wound=0.0, quest=-1.0, **anime_only):
    """The picture as the game draws it while SaudAnime::bAnimeStyle is false
    (realistic 3D, 2026-12-22): the lit scene through the engine's film curve,
    then what the realistic frame material still draws (Tools/look/real_fx.py:
    the blow's effects, the fire, the rage, the System's events, the two
    edges). The game sets no impact frame, speed lines or hit mark then, so
    those keywords (`anime_only`) draw nothing, nor does `night` (the level's
    own sky is in the render). Returns (8-bit picture, masks)
    as look_from does; there is no ink, hatching or dot, so those are empty."""
    unknown = set(anime_only) - {"impact", "invert", "tone", "speed", "centre", "seed", "mark", "night"}
    assert not unknown, "realistic_from does not know %s" % ", ".join(sorted(unknown))
    import real_fx as FX
    _, _, _, D, fighter = unpack(got, exposure)
    pic = AL.to_display(got["Image"][..., :3] * exposure)
    pic = FX.effects(pic, D, shock, fist, burn, saud, aura, sysfx, fighter, wound, quest)
    none = np.zeros(D.shape)
    return AL.to_8bit(pic), dict(fighter=fighter, ink=none, hatch=none, screentone=none, key=exposure,
                                 key_rule="the exposure, realistic")


def comic_from(got, exposure, shock=None, fist=None, burn=None, saud=None, aura=None, sysfx=None,
               wound=0.0, quest=-1.0, night=0.0, **anime_only):
    """The picture as the game draws it with SaudAnime::bComicStyle
    (2027-01-01): both anime materials at the game's key (1.0, under the
    manual exposure -- not the night's key_of), then the realistic frame
    effects over them (Tools/look/real_fx.py), as the built M_Anime_Frame
    has them. Keywords as realistic_from's, and `night` (MPC_Anime.Night: 1
    on a night level); returns (8-bit picture, masks)."""
    unknown = set(anime_only) - {"impact", "invert", "tone", "speed", "centre", "seed", "mark"}
    assert not unknown, "comic_from does not know %s" % ", ".join(sorted(unknown))
    import real_fx as FX
    C, A, N, D, fighter = unpack(got, exposure)
    V = got["View"] if "View" in got else view_of(got)
    disp, m = AL.look(C, A, N, D, fighter, key=1.0, boil=BOIL, V=V, moon=moon_of(), night=night)
    pic = FX.effects(disp, D, shock, fist, burn, saud, aura, sysfx, fighter, wound, quest)
    m["key"], m["key_rule"], m["fighter"] = exposure, "the exposure, comic", fighter
    return AL.to_8bit(pic), m


def game_from(got, exposure, **kw):
    """The picture as the game draws it now: comic_from while
    SaudAnime::bComicStyle is true; else realistic_from while bAnimeStyle is
    false, and look_from (the dark anime) when true."""
    draw = comic_from if AL._comic() and AL._realistic() else realistic_from if AL._realistic() else look_from
    return draw(got, exposure, **kw)


def terminator(m):
    """The lit/shadow terminator's length on the fighters, in pixels: where
    the shadow mask changes between neighbours (across or down), counted
    on fighter pixels. Long, and a face is breaking into blotches."""
    s = m["shadow"] > 0.5
    f = m["fighter"]
    across = (s[:, 1:] != s[:, :-1]) & f[:, 1:] & f[:, :-1]
    down = (s[1:, :] != s[:-1, :]) & f[1:, :] & f[:-1, :]
    return int(across.sum() + down.sum())


def fighter_stats(m):
    """Per 1000 fighter pixels: rim, screentone, terminator -- the numbers
    the look's tuning tracks (the face's blotchiness above all)."""
    n = max(1, int(m["fighter"].sum())) / 1000.0
    return dict(rim=float((m["rim"] > 0.5).sum() / n), screentone=float((m["screentone"] > 0.5).sum() / n),
                terminator=terminator(m) / n)


def describe(out, m):
    if "shadow" not in m:                        # realistic: no tones, ink or dots to count
        print("anime preview: %s  realistic, exposure %.2f  fighters %.1f %% of the frame"
              % (out, m["key"], 100 * m["fighter"].mean()))
        return
    st = fighter_stats(m)
    print("anime preview: %s  key %.3f (%s)  fighters %.1f %% of the frame  ink %.1f %%  deep shadow %.1f %%  "
          "| per 1000 fighter px: rim %.1f  screentone %.1f  terminator %.1f"
          % (out, m["key"], m["key_rule"], 100 * m["fighter"].mean(), 100 * (m["ink"] > 0.5).mean(),
             100 * (m["deep"] > 0.5).mean(), st["rim"], st["screentone"], st["terminator"]))


# ================================================================ --street
PLACE_CAMERAS = ("souq-street", "souq-gate")     # build_souq.render names its camera Cam_<render name>


def street(out_dir, height, samples):
    """The place renders in the look, by camera name; the scene is open.
    The fighters are left out: these are the place's own cameras (build_souq
    draws them before any man is stood), and the street one is where the
    wave stands, a man's head against the lens."""
    from PIL import Image
    men = [o for o in bpy.data.objects
           if o.type == "MESH" and any(md.type == "ARMATURE" for md in o.modifiers)]
    was = [o.hide_render for o in men]
    for o in men:
        o.hide_render = True
    done = []
    try:
        for name in PLACE_CAMERAS:
            cam = "Cam_" + name
            if cam not in bpy.data.objects:
                print("  --street: no camera %s in the scene (build_souq.py leaves one); skipped" % cam)
                continue
            got, e = render_scene(camera=cam, height=height, samples=samples)
            if AL._realistic():
                got = under_the_air(got, e)
            pic, m = game_from(got, e)
            path = os.path.join(out_dir, name + "-anime.png")
            Image.fromarray(pic).save(path)
            g = ground_of(got)
            Y = (pic.astype(float) / 255.0) @ np.array(AL.LUMA)
            tone = (", %.0f %% of it the shadow tone" % (100 * ((m["shadow"] > 0.5) & g).sum() / max(1, g.sum()))
                    if "shadow" in m else "")
            print("  %s: key %.3f (%s), ground %.0f %% of the frame, graded ground p95/p50 %.2f%s"
                  % (path, m["key"], m["key_rule"], 100 * g.mean(),
                     np.percentile(Y[g], 95) / max(np.percentile(Y[g], 50), 1e-6), tone))
            done.append(path)
    finally:
        for o, hidden in zip(men, was):
            o.hide_render = hidden
    return done


# ================================================================== --sky
def sky_camera():
    """Cam_souq-sky (2026-10-02): the fight camera turned to the moon's
    bearing and tipped up until the moon stands in the upper part of the
    frame over the roofs -- the painted sky the fight camera, looking
    down the street, has behind it. Made in the open scene, never saved."""
    from mathutils import Vector
    fight = bpy.data.objects["Cam_souq-fight"]
    mo = moon_of()
    az = math.atan2(mo[1], mo[0])
    el = math.radians(AL.LOOK["MOON_ELEV_DEG"] - 8.0)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam = bpy.data.objects.get("Cam_souq-sky")
    if cam is None:
        cam = bpy.data.objects.new("Cam_souq-sky", fight.data.copy())
        bpy.context.scene.collection.objects.link(cam)
    cam.location = fight.location.copy()
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return cam


def sky_preview(out_dir, height, samples):
    """souq-sky-anime.png: the sky over the souq -- by day while the look is
    realistic, the night toward the moon when not. The men are left out, as
    in --street: tipped up, this camera cuts one off at the head."""
    from PIL import Image
    cam = sky_camera()
    men = [o for o in bpy.data.objects
           if o.type == "MESH" and any(md.type == "ARMATURE" for md in o.modifiers)]
    was = [o.hide_render for o in men]
    for o in men:
        o.hide_render = True
    try:
        got, e = render_scene(camera=cam, height=height, samples=samples)
    finally:
        for o, hidden in zip(men, was):
            o.hide_render = hidden
    if AL._realistic():
        got = under_the_air(got, e)
    pic, m = game_from(got, e)
    path = os.path.join(out_dir, "souq-sky-anime.png")
    Image.fromarray(pic).save(path)
    D = unpack(got, e)[3]
    print("  --sky: %s (the sky %.0f %% of the frame, key %.3f by %s)" % (
        path, 100.0 * (D > AL.LOOK["SKY_DEPTH_CM"]).mean(), m["key"], m["key_rule"]))


# =========================================================== --night-check
def site_ground(got, cam=None):
    """The fight site's ground in a fight camera's frame: the camera aims
    at the site's centre (build_souq.cameras: (cx, cy, 1.15)); the ground
    under that point, SITE_R of the height round it."""
    from mathutils import Vector
    import build_souq as BS
    sc = bpy.context.scene
    cam = cam or sc.camera
    M = cam.matrix_world
    o, d = M.translation, M.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    t = (1.15 - o.z) / d.z
    at = o + d * t
    x, y, _, _ = project((at.x, at.y, BS.STREET_Z_CM / 100.0), cam)
    H, W = got["Depth"].shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    return ground_of(got) & (np.hypot((xx + 0.5) / H - x * W / H, (yy + 0.5) / H - y) < SITE_R)


def night_measure(street_got, fight_got):
    """The night's light, read off the G-buffer (lit / base, the materials
    dropped out): the street's pools, its warmth, the moon's colour, the
    fire's share at the fight site (the fight camera aims at it)."""
    luma = np.array(AL.LUMA)
    r = {}
    g = ground_of(street_got)
    L = light_of(street_got)
    lum = L @ luma
    gl = lum[g]
    r["pools"] = float(np.percentile(gl, 95) / max(np.percentile(gl, 50), 1e-9))
    top = g & (lum >= np.percentile(gl, 95))
    r["warm_rb"] = float(np.median(L[top][:, 0] / np.maximum(L[top][:, 2], 1e-6)))
    # The light-group passes are not denoised, and a point light's is
    # sparse per pixel at these samples (a median of per-pixel ratios read
    # the fire as nothing where its sum is half the light), so a group's
    # share and its colour are ratios of SUMS over the region.
    Lm = light_of(street_got, "Combined_moon")[g]
    r["moon_br"] = float(Lm[:, 2].sum() / max(Lm[:, 0].sum(), 1e-9))
    if fight_got is not None:
        s = site_ground(fight_got)
        Lf, Lt = light_of(fight_got, "Combined_fire") @ luma, light_of(fight_got) @ luma
        r["fire_share"] = float(Lf[s].sum() / max(Lt[s].sum(), 1e-9)) if s.any() else 0.0
        r["site_px"] = int(s.sum())
    return r


def night_misses(r):
    """What falls outside NIGHT. Each line names its rule."""
    miss = []
    if r["pools"] < NIGHT["pools"]:
        miss.append("the street has no pools: light p95/p50 %.2f, wanted %.1f" % (r["pools"], NIGHT["pools"]))
    if r["warm_rb"] < NIGHT["warm_rb"]:
        miss.append("the brightest light is not the fires': top-5 %% R/B %.2f, wanted %.1f" % (r["warm_rb"], NIGHT["warm_rb"]))
    lo, hi = NIGHT["moon_br"]
    if r["moon_br"] < lo:
        miss.append("the moon is warm: moon-group B/R %.2f, wanted %.2f-%.2f (the palette's mauve; the only warm light is what burns)" % (r["moon_br"], lo, hi))
    elif r["moon_br"] > hi:
        miss.append("the moon is the old night's navy: moon-group B/R %.2f, wanted %.2f-%.2f (the palette's mauve)" % (r["moon_br"], lo, hi))
    if "fire_share" in r and r["fire_share"] < NIGHT["fire_share"]:
        miss.append("the fight site is not fire-lit: the fire %.2f of the light on its ground, wanted %.2f" % (r["fire_share"], NIGHT["fire_share"]))
    return miss


def night_report(r):
    return ("street pools p95/p50 %.2f, brightest-5 %% light R/B %.2f, moon B/R %.2f"
            % (r["pools"], r["warm_rb"], r["moon_br"])
            + (", the fire %.2f of the light at the fight site (%d px)" % (r["fire_share"], r["site_px"]) if "fire_share" in r else ""))


def _sabotage_night(which):
    """On the open scene."""
    if which == "no_fires":
        for o in _night_lights():
            o.data.energy = 0.0
    elif which in ("warm_moon", "navy_moon"):
        # an amber moon (B/R 0.63), or the night this palette replaced (1.82)
        col = (1.0, 0.85, 0.63) if which == "warm_moon" else (0.55, 0.75, 1.0)
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "SUN":
                o.data.color = col
    else:
        raise SystemExit("no such sabotage: %s (%s)" % (which, ", ".join(NIGHT_BITES)))


def night_render(blend, height, samples, sabotage=None):
    bpy.ops.wm.open_mainfile(filepath=blend)
    assert _night_lights(), "%s has no night_fire lights: build_souq.py --scene since 2026-09-28 leaves them" % blend
    if sabotage:
        _sabotage_night(sabotage)
    assert "Cam_souq-street" in bpy.data.objects, "no Cam_souq-street in %s" % blend
    s, _ = render_scene(camera="Cam_souq-street", height=height, samples=samples, groups=True)
    f = None
    if "Cam_souq-fight" in bpy.data.objects:
        f, _ = render_scene(camera="Cam_souq-fight", height=height, samples=samples, groups=True)
    return night_measure(s, f)


def night_check(blend, height, samples, bite=False):
    r = night_render(blend, height, samples)
    miss = night_misses(r)
    print("night check: " + night_report(r))
    for m in miss:
        print("  MISS " + m)
    if not bite:
        assert not miss, "the night fails its own rules"
        print("NIGHT CHECK PASSES")
        return True
    assert not miss, "the unbroken night fails its own checks, so no sabotage can be counted"
    print("  (unbroken) passes")
    caught = 0
    for which, word in NIGHT_BITES.items():
        r = night_render(blend, height, samples, sabotage=which)
        miss = night_misses(r)
        hit = any(word in m for m in miss)
        caught += hit
        print("  %-10s %s: %s" % (which, "caught" if hit else "MISSED", "; ".join(miss) or night_report(r)))
    print("%d of %d night sabotages caught" % (caught, len(NIGHT_BITES)))
    return caught == len(NIGHT_BITES)


# ========================================================== --graded-check
def graded_picture(got, exposure, over=None):
    """The graded picture AT THE ENGINE'S KEY: the buffer over its key
    (key_of), looked at with key 1.0 -- MPC_Anime.Key's value in the game
    (never written). The previews are drawn the same way since
    2026-10-04 (look_from); this one keeps the linear values and the masks
    the graded rules read. Returns linear out, the masks, the display
    picture and the key."""
    C, A, N, D, fighter = unpack(got, exposure)
    if "sooted_world" in SABOTAGE:
        # the world painted a quarter as dark, under the same light
        w = ~fighter[..., None]
        A, C = np.where(w, A * 0.25, A), np.where(w, C * 0.25, C)
    key, rule = key_of(got, exposure)
    with _look_over(**(over or {})):
        lin, m = AL.preview(C / key, A, N, D, fighter, key=1.0, boil=BOIL, V=got["View"] if "View" in got else view_of(got),
                            moon=moon_of())
        disp = AL.frame(AL.to_display(lin), fighter, D=D, boil=BOIL)
    m["emit"] = AL._smooth(AL.LOOK["EMIT_FROM"], 2.0 * AL.LOOK["EMIT_FROM"], m["T"])
    m["fighter"], m["key"], m["key_rule"], m["A"], m["D"] = fighter, key, rule, A, D
    return lin, m, disp


def lstar_of(pic8):
    """CIE L* (display sRGB, D65) of an 8-bit picture."""
    d = pic8.astype(float) / 255.0
    lin = np.where(d <= 0.04045, d / 12.92, ((d + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array(AL.LUMA)
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)


def range_of(pic8):
    """The frame's range as Photoshop's Auto Contrast reads it (2026-10-14):
    the 8-bit luminosity (0.299 0.587 0.114) clipped 0.1 % each end gives
    (lo, hi); the levels that stretch lo..hi to 0..255 are applied and the
    mean |delta L*| they would make is returned with them, and the frame's
    median L*."""
    lum = np.clip(np.round(pic8.astype(float) @ np.array([0.299, 0.587, 0.114])), 0, 255).astype(np.uint8)
    h = np.bincount(lum.ravel(), minlength=256).astype(np.int64)
    n = lum.size
    lo = int(np.searchsorted(np.cumsum(h), 0.001 * n, side="right"))
    hi = 255 - int(np.searchsorted(np.cumsum(h[::-1]), 0.001 * n, side="right"))
    lo = min(lo, 254); hi = max(hi, lo + 1)
    lut = np.clip(np.round(np.clip((np.arange(256) - lo) / float(hi - lo), 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    L0 = lstar_of(pic8)
    return dict(lo=lo, hi=hi, dL=float(np.abs(lstar_of(lut[pic8]) - L0).mean()), median=float(np.median(L0)))


def lemon_share_of(pic8):
    """The share of a graded 8-bit picture that is a flat lemon yellow
    (2026-11-18): red and green over GRADED's lemon_rg, blue under lemon_b."""
    return float(((pic8[..., 0] >= GRADED["lemon_rg"]) & (pic8[..., 1] >= GRADED["lemon_rg"]) & (pic8[..., 2] <= GRADED["lemon_b"])).mean())


def dark_share_of(pic8, m):
    """The share of a graded picture that is a dark area (2026-11-18):
    drawn under GRADED's dark_l in CIE L*, and neither the sky nor the
    look's own ink -- its lines, hatching or screentone."""
    L = lstar_of(pic8)
    sky = m["D"] > AL.LOOK["SKY_DEPTH_CM"]
    ink = (m["ink"] > 0.5) | (m["hatch"] > 0.5) | (m["screentone"] > 0.5)
    return float(((L < GRADED["dark_l"]) & ~sky & ~ink).mean())


def graded_fight(got, exposure, over=None):
    """The fight camera: the men over the world, the world's shadow fill
    over the ink; since 2026-10-14 its range and its middle (range_of)."""
    luma = np.array(AL.LUMA)
    lin, m, disp = graded_picture(got, exposure, over)
    fighter, D = m["fighter"], m["D"]
    Y = disp @ luma
    sky = D > AL.LOOK["SKY_DEPTH_CM"]
    world = ~fighter & ~sky
    r = dict(contrast=float(np.median(Y[fighter]) / max(np.median(Y[world]), 1e-6)),
             fighter_y=float(np.median(Y[fighter])), world_y=float(np.median(Y[world])))
    # the shadow FILL: the flat tone between the lines, no antialiased
    # edge of ink, dot or hatch in it, and no deep
    fill = (world & (m["shadow"] > 0.98) & (m["deep"] < 0.02) & (m["ink"] < 0.02)
            & (m["screentone"] < 0.02) & (m["hatch"] < 0.02))
    r["shadow_tone"] = float(np.percentile((lin @ luma)[fill], 5)) if fill.any() else 0.0
    r["fill_px"] = int(fill.sum())
    r["ink"] = float(np.dot(AL.LOOK["INK"], luma))
    # the previews are this picture (2026-10-04): every preview tool draws
    # through look_from, which must give the graded picture -- the engine's
    # level -- to an 8-bit step; and at night the key is the moon's, the
    # world's exposure, whoever is in the frame
    with _look_over(**(over or {})):
        pic, _m = look_from(got, exposure)
    r["preview_gap"] = int(np.abs(pic.astype(int) - AL.to_8bit(disp).astype(int)).max())
    r["key"], r["key_rule"], r["night"] = m["key"], m["key_rule"], "Combined_moon" in got
    r["range"] = range_of(AL.to_8bit(disp))
    r["dark"] = dark_share_of(AL.to_8bit(disp), m)
    r["lemon"] = lemon_share_of(AL.to_8bit(disp))
    return r, disp


def graded_place(got, exposure, over=None):
    """A place camera: the pools and the fire's hue on the graded ground.
    The hue is read on the pool's BODY -- lit ground that is not a lamp
    core (EMIT_FROM: a core keeps its raw light and would make the
    measure trivial) -- its brightest 5 %. A pool is ground the fire
    out-lights the moon on (build_souq NIGHT's own definition: the light
    groups' fire over moon). Until 2026-10-03 the body was any lit ground,
    and at the gate 78 % of its brightest 5 % lay outside every pool --
    moonlit pale flagstone, whose hue no grade can make the fire's."""
    luma = np.array(AL.LUMA)
    lin, m, disp = graded_picture(got, exposure, over)
    g = ground_of(got)
    Y = disp @ luma
    gl = Y[g]
    r = dict(key=m["key"], key_rule=m["key_rule"], fighters=int(m["fighter"].sum()),
             pools=float(np.percentile(gl, 95) / max(np.percentile(gl, 50), 1e-6)),
             shadow_share=float(((m["shadow"] > 0.5) & g).sum() / max(1, g.sum())),
             core_share=float(((m["emit"] > 0.5) & g).sum() / max(1, g.sum())),
             range=range_of(AL.to_8bit(disp)), dark=dark_share_of(AL.to_8bit(disp), m), lemon=lemon_share_of(AL.to_8bit(disp)))
    body = g & (m["shadow"] < 0.5) & (m["emit"] < 0.5)
    if "Combined_fire" in got:
        body = body & (got["Combined_fire"][..., :3] @ luma > got["Combined_moon"][..., :3] @ luma)
    if body.any():
        top = body & (Y >= np.percentile(Y[body], 95))
        rgb = disp[top]
        r["fire_rb"] = float(np.median(rgb[:, 0] / np.maximum(rgb[:, 2], 1.0 / 255.0)))
    else:
        r["fire_rb"] = 0.0
    return r, disp


def graded_eyes(got, exposure, over=None):
    """The face camera: Saud's iris and pupil (his eye material's darker
    albedo; the sclera is its pale) drawn lit or shadow, not deep, ink or
    a screentone dot."""
    luma = np.array(AL.LUMA)
    lin, m, disp = graded_picture(got, exposure, over)
    saud = got["ObjectIndex"][..., 0] > 1.5
    eye = saud & (got["MaterialIndex"][..., 0] > 0.5 * EYE_INDEX)     # the index is filtered over the pixel
    al = m["A"] @ luma
    iris = eye & (al < 0.5 * (al[eye].max() if eye.any() else 1.0))
    seen = iris & (m["deep"] < 0.5) & (m["ink"] < 0.5) & (m["screentone"] < 0.5)
    return dict(iris_px=int(iris.sum()), iris_seen=int(seen.sum()), eye_px=int(eye.sum()),
                seen_share=float(seen.sum()) / seen.size), disp


def graded_misses(r):
    """What falls outside GRADED. Each line names its rule."""
    miss = []
    if r.get("preview_gap", 0) > 1:
        miss.append("the previews are not the game's picture: look_from stands %d 8-bit steps off the graded picture"
                    % r["preview_gap"])
    if r.get("night") and "moon" not in r.get("key_rule", "moon"):
        miss.append("the night's key is not the world's exposure: keyed on %s, wanted %.1fx the moon"
                    % (r["key_rule"], KEY_OVER_MOON))
    keys = [r["key"]] + [p["key"] for p in r["places"].values()]
    if r.get("night") and max(keys) > 1.01 * min(keys):
        miss.append("one level, one exposure: the scene's cameras key %s, wanted one"
                    % ", ".join("%.3f" % k for k in keys))
    if r["contrast"] < GRADED["contrast"]:
        miss.append("the men do not stand off the world: fighter/world contrast %.2f (display medians %.3f / %.3f), wanted %.1f"
                    % (r["contrast"], r["fighter_y"], r["world_y"], GRADED["contrast"]))
    g = r["range"]
    if g["lo"] > GRADED["range_lo"] or g["hi"] < GRADED["range_hi"] or g["dL"] > GRADED["range_dL"]:
        miss.append("the fight does not use its range: its darkest and brightest 0.1 %% at %d and %d of 255 (wanted %d and %d), "
                    "Auto Contrast would move it %.2f L* (wanted under %.1f)"
                    % (g["lo"], g["hi"], GRADED["range_lo"], GRADED["range_hi"], g["dL"], GRADED["range_dL"]))
    if not GRADED["middle"][0] <= g["median"] <= GRADED["middle"][1]:
        miss.append("the fight's middle is not placed: its median L* %.1f, wanted %.0f-%.0f"
                    % (g["median"], GRADED["middle"][0], GRADED["middle"][1]))
    if r["shadow_tone"] < GRADED["shadow_over_ink"] * r["ink"]:
        miss.append("the world's shadow tone sinks into the ink: fill p5 %.4f = %.2fx lum(INK), wanted %.0fx"
                    % (r["shadow_tone"], r["shadow_tone"] / r["ink"], GRADED["shadow_over_ink"]))
    for name, dark in [("the fight", r.get("dark", 0.0))] + [(n, p.get("dark", 0.0)) for n, p in r["places"].items()]:
        if dark > GRADED["dark_share"]:
            miss.append("dark areas: %.1f %% of %s is drawn under L* %.0f (not a line, a hatch, a dot or the sky), wanted %.0f %% at most"
                        % (100 * dark, name, GRADED["dark_l"], 100 * GRADED["dark_share"]))
    for name, lemon in [("the fight", r.get("lemon", 0.0))] + [(n, p.get("lemon", 0.0)) for n, p in r["places"].items()]:
        if lemon > GRADED["lemon"]:
            miss.append("fire cores go lemon: %.2f %% of %s is a flat lemon yellow (R and G over %d, B under %d), wanted %.1f %% at most"
                        % (100 * lemon, name, GRADED["lemon_rg"], GRADED["lemon_b"], 100 * GRADED["lemon"]))
    for name, p in r["places"].items():
        if p["pools"] < GRADED["pools"]:
            miss.append("the grade flattens the pools at %s: graded ground p95/p50 %.2f, wanted %.1f" % (name, p["pools"], GRADED["pools"]))
        if p["fire_rb"] < GRADED["fire_rb"]:
            miss.append("the grade greys the fire at %s: pool body top-5 %% R/B %.2f, wanted %.1f" % (name, p["fire_rb"], GRADED["fire_rb"]))
        if p["range"]["hi"] < GRADED["place_hi"] or p["range"]["dL"] > GRADED["place_dL"]:
            miss.append("%s does not use its range: its brightest 0.1 %% (the pools' hearts) at %d of 255 (wanted %d), "
                        "Auto Contrast would move it %.2f L* (wanted under %.1f)"
                        % (name, p["range"]["hi"], GRADED["place_hi"], p["range"]["dL"], GRADED["place_dL"]))
    e = r["eyes"]
    if e["seen_share"] < GRADED["eye_min"]:
        miss.append("Saud's eyes are lost: %d iris px seen, %.3f %% of the face frame, wanted %.2f %% (are they turned to the man in front?)"
                    % (e["iris_seen"], 100 * e["seen_share"], 100 * GRADED["eye_min"]))
    elif e["iris_seen"] < GRADED["eye_share"] * e["iris_px"]:
        miss.append("Saud's eyes are lost: %d of %d iris px drawn lit or shadow, wanted %.0f %%"
                    % (e["iris_seen"], e["iris_px"], 100 * GRADED["eye_share"]))
    return miss


def graded_report(r):
    places = "; ".join("%s key %.3f (%s) pools %.2f, %.0f %% shadow tone, %.1f %% cores, fire R/B %.2f, range %d-%d (%.2f L*), "
                       "%.1f %% dark, %.2f %% lemon"
                       % (n, p["key"], p["key_rule"], p["pools"], 100 * p["shadow_share"], 100 * p["core_share"], p["fire_rb"],
                          p["range"]["lo"], p["range"]["hi"], p["range"]["dL"], 100 * p.get("dark", 0.0), 100 * p.get("lemon", 0.0))
                       for n, p in r["places"].items())
    g = r["range"]
    return ("fighter/world contrast %.2f; world shadow fill p5 %.4f = %.2fx lum(INK) (%d px); the fight's range %d-%d of 255 "
            "(Auto Contrast %.2f L*), median L* %.1f, %.1f %% of it dark, %.2f %% lemon; %s; Saud's iris %d of %d px seen (%d eye px)"
            % (r["contrast"], r["shadow_tone"], r["shadow_tone"] / r["ink"], r["fill_px"], g["lo"], g["hi"], g["dL"], g["median"],
               100 * r.get("dark", 0.0), 100 * r.get("lemon", 0.0), places, r["eyes"]["iris_seen"], r["eyes"]["iris_px"], r["eyes"]["eye_px"]))


class _look_over:
    """LOOK entries changed for one sabotage, put back after."""
    def __init__(self, **over):
        self.over = over

    def __enter__(self):
        self.was = {k: AL.LOOK[k] for k in self.over}
        AL.LOOK.update(self.over)

    def __exit__(self, *a):
        AL.LOOK.update(self.was)


FACE_LENS = 85.0


def face_camera():
    """Cam_saud-face: at the nearest other man's eyes, looking into
    Saud's -- what the man in front of him sees, in the fight's light.
    Made in the open scene, never saved."""
    saud, others = scene_rigs()
    assert saud is not None and others, "no Saud and another man in the scene"
    eye_of = lambda r: r.matrix_world @ r.pose.bones["head"].head
    at, to = eye_of(others[0]), eye_of(saud)
    cam = bpy.data.objects.get("Cam_saud-face")
    if cam is None:
        cd = bpy.data.cameras.new("Cam_saud-face")
        cam = bpy.data.objects.new("Cam_saud-face", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = FACE_LENS
    cam.location = at
    cam.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
    return cam


def _chin_down():
    """Saud made to look at the ground (CTRL_look at the other man's feet):
    the head pitches down and the brow overhangs the eyes."""
    import rig_full_ik as CR
    saud, others = scene_rigs()
    CR.set_world_translation(saud, "CTRL_look", others[0].matrix_world.translation.copy())
    bpy.context.view_layer.update()


def place_cameras():
    """The place cameras the graded check reads (Cam_souq-street, -gate),
    made in the open scene from build_souq's own camera table when the
    scene lacks them -- the committed fight scene carries only its fight
    camera. Never saved. Returns the names made."""
    sys.path.insert(0, HERE)
    import types
    import build_souq as BS
    from mathutils import Vector
    made = []
    table = BS.Souq.cameras(types.SimpleNamespace(P=BS.plan()))
    for name in PLACE_CAMERAS:
        cam_name = "Cam_" + name
        if cam_name in bpy.data.objects or name + ".png" not in table:
            continue
        loc, at, lens = table[name + ".png"]
        cd = bpy.data.cameras.new(cam_name)
        cd.lens, cd.clip_end = lens, 2000.0
        cam = bpy.data.objects.new(cam_name, cd)
        cam.location = loc
        cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(cam)
        made.append(cam_name)
    bpy.context.view_layer.update()      # their matrices, for anything projected through them
    return made


def graded_render(blend, height, samples, out=None, cache=None):
    """Open the scene and render what the graded check reads: the fight
    camera, every place camera (made from build_souq's table when the scene
    has none), the face camera. `cache` a folder: each camera's passes are
    kept there (2026-10-07) and read back instead of rendered again, so the
    look can be re-measured on the same buffers."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    assert "Cam_souq-fight" in bpy.data.objects, "no Cam_souq-fight in %s (build_souq.py --scene leaves its cameras)" % blend
    assert _night_lights(), "%s has no night_fire lights" % blend
    made = place_cameras()
    if made:
        print("  (made %s from build_souq's camera table, not saved)" % ", ".join(made))
    if cache:
        os.makedirs(cache, exist_ok=True)

    def one(camera, **kw):
        path = os.path.join(cache, "%s-%d-%d.npz" % (camera, height, samples)) if cache else None
        if path and os.path.exists(path):
            return load_passes(path, camera)
        got = render_scene(camera=camera, samples=samples, groups=True, **kw)
        if path:
            save_passes(path, *got)
        return got
    fight = one("Cam_souq-fight", height=height)
    places = {}
    for name in PLACE_CAMERAS:
        if "Cam_" + name in bpy.data.objects:
            places[name] = one("Cam_" + name, height=height)
    assert places, "no place camera (%s) in %s" % (", ".join("Cam_" + n for n in PLACE_CAMERAS), blend)
    face_camera()
    face = one("Cam_saud-face", size=(height, height))
    return fight, places, face


def graded_measure(fight, places, face, over=None, out=None, tag=""):
    r, pic = graded_fight(*fight, over=over)
    r["places"] = {}
    pics = {"fight": pic}
    for name, got in places.items():
        r["places"][name], pics[name] = graded_place(*got, over=over)
    r["eyes"], pics["face"] = graded_eyes(*face, over=over)
    if out:
        from PIL import Image
        for name, p in pics.items():
            Image.fromarray(AL.to_8bit(p)).save(os.path.join(out, "graded-%s%s.png" % (name, tag)))
    return r


def graded_check(blend, height, samples, bite=False, out=None, cache=None):
    if out:
        os.makedirs(out, exist_ok=True)
    fight, places, face = graded_render(blend, height, samples, cache=cache)
    r = graded_measure(fight, places, face, out=out)
    miss = graded_misses(r)
    print("graded check (at the engine's key): " + graded_report(r))
    for m in miss:
        print("  MISS " + m)
    if not bite:
        assert not miss, "the graded night fails its own rules"
        print("GRADED CHECK PASSES")
        return True
    clean_words = {w for w in GRADED_BITES.values() if any(w in m for m in miss)}
    print("  (unbroken) %s" % ("passes" if not miss else "FAILS %d of %d rules -- their sabotages cannot be counted" % (len(clean_words), len(GRADED_BITES))))
    caught = unproved = 0
    for which, word in GRADED_BITES.items():
        SABOTAGE.clear()
        SABOTAGE.add(which)
        # (since 2026-10-03: flat_world puts the men at the world's level
        # too -- they are lifted by their own now, and with the world's
        # alone at 1 the contrast held 1.58; sooted_world takes the black
        # ladder's floors with the soot, which hold the fill over the ink
        # whatever the paint; flat_pools takes the pool's steps, which make
        # the pools -- with the lamps put out instead, the street's pools
        # still read 2.02.)
        # (2026-10-14: short_range is the picture before the levels of
        # 2026-10-02 -- its whites never reached white; dim_hearts leaves
        # the pools' steps but takes the heart's white; the gamma at 1.45
        # puts the fight's median at L* 22, at 2.4 at 41 -- the world's
        # level alone no longer makes a dusk: at 0.75 the median is 30.4
        # now the pool's rim holds the fight's ground, where it read 42
        # on 2026-10-04)
        # (2026-11-20, the palette Sodium Afterglow: two of these were re-aimed at
        # what now decides their rule on the real frames. flat_pools (the pool's
        # steps taken) no longer lowers the gate's p95/p50 -- 2.17 against the
        # unbroken 2.03 -- so the pools' sabotage is moon_hearts: the heart given
        # to the moon's light as well as the fire's (HEART_FIRE 0), the defect
        # that made the gate read 1.46. dim_hearts (POOL_BRIGHT 1.6) no longer
        # touches the fight's range, whose white is the glare tone now; the range's
        # sabotage is dim_glare: Q_HIGHLIGHT back at 1.10, the fight's brightest
        # 0.1 % at 237. flat_pools and dim_hearts still run in anime_look.py's own
        # check, where they are caught.)
        over = {"flat_world": dict(WORLD_LEVEL=1.0, FIGHTER_LEVEL=1.0), "grey_fire": dict(WORLD_SATURATION=0.10, POOL_SAT=0.10),
                "sooted_world": dict(BLACK_DEEP=0.0, BLACK_SHADOW=0.0, BLACK_LIT=0.0),
                "moon_hearts": dict(HEART_FIRE=0.0), "deep_eyes": dict(T_DEEP=2.0),
                "short_range": dict(LV_WHITE=1.0, LV_GAMMA=1.0), "dim_glare": dict(Q_HIGHLIGHT=1.10),
                "sunk_middle": dict(LV_GAMMA=1.45), "lifted_middle": dict(LV_GAMMA=2.4),
                "crushed_floors": dict(BLACK_DEEP=0.0105, BLACK_SHADOW=0.0155, BLACK_LIT=0.0220,
                                       Q_SHADOW_WORLD=0.12, Q_DEEP_WORLD=0.016, WORLD_LEVEL=0.60),
                "lemon_cores": dict(EMIT_CAP=1e9, EMIT_WHITE_FROM=1e9, EMIT_WHITE_TO=2e9)}.get(which, {})
        face2 = face
        if which == "chin_down":
            _chin_down()
            face2 = render_scene(camera="Cam_saud-face", samples=samples, size=(height, height), groups=True)
        r2 = graded_measure(fight, places, face2, over=over, out=out, tag="-" + which)
        miss2 = [m for m in graded_misses(r2) if word in m]
        if word in clean_words:
            unproved += 1
            print("  %-13s not proved (the unbroken already fails this rule): %s" % (which, "; ".join(miss2) or graded_report(r2)))
        else:
            caught += bool(miss2)
            print("  %-13s %s: %s" % (which, "caught" if miss2 else "MISSED", "; ".join(miss2) or graded_report(r2)))
    SABOTAGE.clear()
    print("%d of %d graded sabotages caught%s" % (caught, len(GRADED_BITES), ", %d not provable on this scene" % unproved if unproved else ""))
    return caught == len(GRADED_BITES) and not miss


# ==================================================================== main
def main():
    from PIL import Image
    out = os.path.abspath(_arg("--out", "anime_preview.png"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    height, samples = int(_arg("--height", 1080)), int(_arg("--samples", 48))
    real = AL._realistic()
    light = day if real else None

    if "--men" in sys.argv:
        # A sheet: each man full length (Cam.002) over his face (the long lens),
        # from his rig file.
        i = sys.argv.index("--men")
        men = []
        for a in sys.argv[i + 1:]:          # the names, up to the next option
            if a.startswith("--"):
                break
            men.append(a)
        if real:
            import ik_sheet as IK                # the same rig files, lit as its panels are
            light = lambda: day(IK.DAY_SUN_FROM, IK.DAY_EXPOSURE)
        cols = []
        for man in men:
            blend = os.path.join(HERE, "rigs", man + ".blend")
            body, e = render_passes(blend, "Cam.002", height, samples, fit=True, light=light)
            b, mb = game_from(body, e)
            face, e = render_passes(blend, "face", height // 2, samples, light=light)
            f, mf = game_from(face, e)
            if not real:
                sb, sf = fighter_stats(mb), fighter_stats(mf)
                print("  %s: per 1000 fighter px, body rim %.1f screentone %.1f terminator %.1f; face rim %.1f screentone %.1f terminator %.1f"
                      % (man, sb["rim"], sb["screentone"], sb["terminator"], sf["rim"], sf["screentone"], sf["terminator"]))
            w = b.shape[1] // 2                  # the middle half of a square frame
            b = b[:, w // 2: w // 2 + w]
            f = np.asarray(Image.fromarray(f).resize((w, w)))
            cols.append(np.vstack([b, f]))
        Image.fromarray(np.hstack(cols)).save(out)
        print("anime preview: %s  (%s)" % (out, ", ".join(men)))
        return

    blend = os.path.abspath(sys.argv[1])
    if "--night-check" in sys.argv or "--graded-check" in sys.argv:
        AL.apply_style(False)   # both measure the dark anime, on its own numbers
    if "--night-check" in sys.argv:
        ok = night_check(blend, int(_arg("--height", 540)), int(_arg("--samples", 16)), bite="--bite" in sys.argv)
        sys.exit(0 if ok else 1)
    if "--graded-check" in sys.argv:
        ok = graded_check(blend, int(_arg("--height", 540)), int(_arg("--samples", 16)), bite="--bite" in sys.argv,
                          out=_arg("--out"), cache=_arg("--passes"))
        sys.exit(0 if ok else 1)

    cache = _arg("--passes")
    got, exposure = render_passes(blend, _arg("--camera"), height, samples, cache=cache, light=light)
    if real:
        got = under_the_air(got, exposure)
    pic, m = game_from(got, exposure)
    stem = os.path.splitext(out)[0]
    saud, others = scene_rigs()

    # --fire: HAWK FIST on Saud, from the scene's own rigs, still open.
    if "--fire" in sys.argv:
        nearest = others[0]
        # Combat/SaudFire.h: 0.78 standing, 1.25 through a punch
        standing = fire_of(saud, heat=0.78)
        punching = fire_of(saud, heat=1.25, time=0.42)
        lit, _ = game_from(got, exposure, fist=standing)
        hit, _ = game_from(got, exposure, fist=punching, burn=burn_of(nearest, saud))
        Image.fromarray(lit).save(stem + "-fire.png")
        Image.fromarray(hit).save(stem + "-fire-hit.png")
        print("  HAWK FIST: %s-fire.png (lit, %s's lead fist at %.2f %.2f, %.0f cm, a figure px %.4f of the height) "
              "and %s-fire-hit.png (burning, burst on %s)"
              % (stem, saud.name, standing["x"], standing["y"], standing["depth"], standing["scale"], stem, nearest.name))
    # --shock: what a clean blow throws on the man nearest Saud, by tier
    # (2026-12-22): a light hit's sparks, a heavy hit's ring, a super hit's
    # full burst, and a burning punch's in the fire's colours.
    if "--shock" in sys.argv and saud is not None and others:
        nearest = others[0]
        S3 = AL.LOOK["SHOCK_S"]
        shots = (("light", dict(tier=1, age=0.40 * S3[0])),
                 ("heavy", dict(tier=2, age=0.30 * S3[1])),
                 ("super", dict(tier=3, age=0.26 * S3[2])),
                 ("super-late", dict(tier=3, age=0.55 * S3[2])),
                 ("burning", dict(tier=3, age=0.26 * S3[2], ember=1.0)))
        for name, kw in shots:
            sh = shock_of(nearest, saud, **kw)
            extra = dict(mark=mark_of(nearest, age=0.5 / 24.0)) if kw["tier"] >= 2 and kw["age"] < 6.0 / 24.0 else {}
            if name == "burning":
                extra.update(fist=fire_of(saud, heat=1.25, time=0.42), burn=burn_of(nearest, saud, age=kw["age"]))
            img, _ = game_from(got, exposure, shock=sh, speed=0.0 if kw["tier"] < 2 else 0.6,
                               centre=(sh["x"], sh["y"]), seed=3.0, **extra)
            Image.fromarray(img).save("%s-shock-%s.png" % (stem, name))
        print("  the shock: %s-shock-{%s}.png, on %s at %.2f %.2f, a figure px %.4f of the height, the blow %+.2f %+.2f"
              % (stem, ",".join(n for n, _ in shots), nearest.name, sh["x"], sh["y"], sh["scale"], sh["dir"][0], sh["dir"][1]))
    if "--pair" in sys.argv:
        pic = np.hstack([plain_from(got, exposure), pic])
    Image.fromarray(pic).save(out)
    describe(out, m)

    # --blow X Y: the same frame on a blow at (X, Y) of the screen, as the
    # game draws it: the impact frame WITH its speed lines, its flip, the
    # frame after with the lines alone; then the HUD's tones, the mark and
    # the wound.
    blow = _arg("--blow", None, 2)
    if blow and real:
        img, _ = game_from(got, exposure, wound=1.0)
        Image.fromarray(img).save("%s-wound.png" % stem)
        print("  --blow: the realistic game draws no impact frame, speed lines or mark (--shock is what a blow "
              "throws); %s-wound.png is Saud's wound at the edges" % stem)
    elif blow:
        c = tuple(float(v) for v in blow)
        lines = dict(speed=1.0, centre=c, seed=3.0)
        # (a heavy blow's tone is the System's cyan since 2026-10-03: 3)
        frames = {"impact": dict(impact=1.0, tone=3.0, **lines),
                  "impact-flipped": dict(impact=1.0, invert=1.0, tone=3.0, **lines),
                  "speedlines": lines,
                  "impact-parry": dict(impact=1.0, tone=2.0, **lines),
                  "impact-burning": dict(impact=1.0, tone=1.0, **lines),
                  "wound": dict(wound=1.0)}
        if others:
            mk = mark_of(others[0])
            frames["mark"] = dict(mark=mk, **lines)
        for name, kw in frames.items():
            img, _ = look_from(got, exposure, **kw)
            Image.fromarray(img).save("%s-%s.png" % (stem, name))
        # the two-colour count the look promises, measured as its check
        # measures it, with the grain and the paper (drawn last) off
        with _look_over(GRAIN=0.0, PAPER=0.0):
            imp, _ = look_from(got, exposure, **frames["impact"])
        colours = len(np.unique(imp.reshape(-1, 3), axis=0))
        print("  and %s-{%s}.png: the impact frame with its lines is %d colours before the grain%s"
              % (stem, ",".join(frames), colours,
                 "; the mark on %s's chin at %.2f %.2f, %.0f cm" % (others[0].name, mk["x"], mk["y"], mk["depth"]) if others else ""))
    # --rage: Saud's power-up, his rage full (0.55) and through the finisher (1)
    if "--rage" in sys.argv and saud is not None:
        mask = saud_of(got)
        for name, level in (("rage", 0.55), ("finisher", 1.0)):
            a = aura_of(saud, level=level)
            img, _ = game_from(got, exposure, aura=a, saud=mask)
            Image.fromarray(img).save("%s-%s.png" % (stem, name))
        print("  and %s-{rage,finisher}.png: Saud's aura round %d px of him, his eyes at %.3f %.3f and %.3f %.3f"
              % (stem, int(mask.sum()), a["eyes"][0][0], a["eyes"][0][1], a["eyes"][1][0], a["eyes"][1][1]))
    # --system (2026-10-07): the System's events as the picture shows them --
    # a level's pillar, a skill's ring and rim (and HAWK FIST's), a rank's
    # ring, a quest's edge, a gate's flash if the camera sees the gate -- and
    # a heavy blow's trail: Saud's cross posed onto the nearest man's chin and
    # rendered again, the trail 1/24 s after it landed, with its speed lines
    # and mark, and the impact frame that cut it the frame before
    if "--system" in sys.argv and saud is not None:
        mask = saud_of(got)
        shots = {"levelup": dict(pillar=0.6), "skill": dict(burst=0.18), "hawk-skill": dict(burst=0.18, hawk=1.0),
                 "rankup": dict(rank=0.45)}
        for name, ages in shots.items():
            img, _ = game_from(got, exposure, saud=mask, sysfx=system_of(saud, **ages))
            Image.fromarray(img).save("%s-%s.png" % (stem, name))
        img, _ = game_from(got, exposure, quest=0.35)
        Image.fromarray(img).save("%s-quest.png" % stem)
        made = list(shots) + ["quest"]
        gf = gate_flash_of()
        if gf:
            img, _ = game_from(got, exposure, sysfx=dict(AL.SYS_IDLE, **gf))
            Image.fromarray(img).save("%s-gate.png" % stem)
            made.append("gate")
        nearest = others[0]
        start, end = cross_of(saud, nearest)
        got2, e2 = (load_passes(cache[:-4] + "-cross.npz") if cache and os.path.exists(cache[:-4] + "-cross.npz")
                    else render_scene(height=height, samples=samples))
        if cache and not os.path.exists(cache[:-4] + "-cross.npz"):
            save_passes(cache[:-4] + "-cross.npz", got2, e2)
        # 4.5/24 s after the blow: the mark's star gone (4/24), its drops still
        # flying, the speed lines thinning (SaudAnime::FState: full for 0.105
        # s of 0.30, 0.56 by now), the trail still whole (held to 0.17 s)
        age = 4.5 / 24.0
        tr = trail_of(start, end, age=age)
        # the mark where the knuckles landed (the posed arm reaches as far as
        # the rig's IK lets it, short of the chin the clips land on)
        mx, my, md, ms = project(end)
        mk = dict(mark_of(nearest, age=age), x=mx, y=my, depth=md, scale=ms)
        lines = dict(speed=1.0 - (age / 0.30 - 0.35) / 0.65, centre=(mk["x"], mk["y"]), seed=3.0)
        img, _ = game_from(got2, e2, saud=saud_of(got2), sysfx=dict(AL.SYS_IDLE, **tr), mark=mk, **lines)
        Image.fromarray(img).save("%s-trail.png" % stem)
        made.append("trail")
        if not real:
            # ... and the impact frame the blow landed on: the trail (at 0 s)
            # cut into its two colours with everything else
            img, _ = look_from(got2, e2, saud=saud_of(got2), sysfx=dict(AL.SYS_IDLE, **dict(tr, trail=0.0)), impact=1.0,
                               tone=3.0, speed=1.0, centre=lines["centre"], seed=3.0)
            Image.fromarray(img).save("%s-trail-impact.png" % stem)
            made.append("trail-impact")
        at = system_of(saud)
        print("  and %s-{%s}.png: the System's events about %s (%.3f %.3f, a figure px %.4f), the trail of his cross "
              "on %s, %.0f cm of fist path%s" % (stem, ",".join(made), saud.name, at["x"], at["y"], at["scale"],
                                                 nearest.name, 100.0 * (end - start).length,
                                                 "" if gf else "; the gate is not in this camera"))
    if "--street" in sys.argv:
        street(os.path.dirname(out), height, samples)
    if "--sky" in sys.argv:
        sky_preview(os.path.dirname(out), height, samples)


if __name__ == "__main__":
    main()
