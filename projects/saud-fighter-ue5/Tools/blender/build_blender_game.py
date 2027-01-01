#!/usr/bin/env python3
"""Build the playable Blender fight: scenes/SaudFight.blend.

    python3 Tools/blender/build_blender_game.py          (a Python with bpy 5.3)
    blender -b -P Tools/blender/build_blender_game.py

It reads the souq fight scene, the exported clips and the game's own tables,
and writes one .blend that holds everything: the place, the four men, their
clips, the numbers, and the game script (saud_fight.py).  Open it in Blender
and press Run in the script panel.
"""

import csv
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import saud_fight  # noqa: E402  the game itself, also used to check what is built

SCENE = os.path.join(HERE, "scenes", "SouqAlDawar_fight.blend")
OUT = os.path.join(HERE, "scenes", "SaudFight.blend")
DATA = os.path.join(ROOT, "Content", "Data")
ANIM = os.path.join(ROOT, "Content", "Animation")
TEXTURE_SIZE = 1024

GAITS = [p + d for p in ("Walk_", "Run_") for d in saud_fight.DIRS]
REACTIONS = ["Block", "Block_Hit_Light", "Block_Hit_Heavy", "Down", "Down_Side", "Down_Fold", "Death", "GetUp",
             "Hit_Head_Straight_Light", "Hit_Head_Straight", "Hit_Head_Side", "Hit_Body_Front", "Hit_Body_Side",
             "Hit_Leg"]
SAUD_CLIPS = ["Guard", "Parry", "Victory", "Jab", "Cross", "Hook", "Kick", "Knee", "Uppercut", "Elbow",
              "LowKick"] + REACTIONS + GAITS
STREET_CLIPS = ["Guard", "Parried", "Jab", "Cross", "Hook"] + REACTIONS + GAITS


# ------------------------------------------------------------- the numbers
def table(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig", newline="") as f:
        return {row["Name"]: row for row in csv.DictReader(f)}


def read_rules():
    """The game's own tables, turned into metres and seconds."""
    attacks = {n: {"damage": float(r["Damage"]), "startup": float(r["Startup"]), "active": float(r["Active"]),
                   "recovery": float(r["Recovery"]), "reach": float(r["Reach"]) / 100,
                   "lateral": float(r["DepthTolerance"]) / 100, "knockback": float(r["Knockback"]) / 100,
                   "stamina": float(r["StaminaCost"]), "heavy": r["bHeavy"].lower() == "true"}
               for n, r in table("DT_Attacks.csv").items()}
    rows = table("DT_Fighters.csv")
    fighters = {}
    for n in ("Saud", "Thug", "Brawler"):
        r = rows[n]
        fighters[n] = {"name": r["DisplayName"], "health": float(r["MaxHealth"]),
                       "power": float(r["PowerMultiplier"]), "speed": float(r["MoveSpeed"]) / 100,
                       "range": float(r["PreferredRange"]) / 100, "interval": float(r["AttackInterval"]),
                       "guard": float(r["GuardChance"]), "moves": re.findall(r'"([^"]+)"', r["Moves"])}
    with open(os.path.join(DATA, "Player.json"), encoding="utf-8-sig") as f:
        player = json.load(f)
    with open(os.path.join(DATA, "DT_Stages.json"), encoding="utf-8-sig") as f:
        souq = next(s for s in json.load(f) if s["Name"] == "SouqAlDawar")
    return {"attacks": attacks, "fighters": fighters, "stamina": float(player["BaseStamina"]),
            "waves": [w["Fighters"] for w in souq["Waves"]]}


# -------------------------------------------------------------------- rigs
def free_rig(rig):
    """Take the animator's controls off, so the clips can pose it directly."""
    for bone in rig.pose.bones:
        for c in list(bone.constraints):
            bone.constraints.remove(c)
        bone.rotation_mode = "QUATERNION"
        bone.matrix_basis = Matrix.Identity(4)
        bone.custom_shape = None
    rig.animation_data_clear()
    rig.data.animation_data_clear()
    rig.rotation_mode = "XYZ"
    rig.show_in_front = False


def clone(rig, name):
    """A second man of the same kind: his own pose, the same body."""
    new = rig.copy()
    new.name = name
    for coll in rig.users_collection:
        coll.objects.link(new)
    for child in list(rig.children):
        if child.type != "MESH":
            continue
        c = child.copy()
        c.name = name.replace("_Rig", "")
        for coll in child.users_collection:
            coll.objects.link(c)
        c.parent = new
        c.matrix_parent_inverse = child.matrix_parent_inverse.copy()
        for m in c.modifiers:
            if m.type == "ARMATURE" and m.object == rig:
                m.object = new
    return new


def own_materials(rig):
    """Each man's materials hang on his object, so one can flash alone."""
    mesh = next(c for c in rig.children if c.type == "MESH")
    assert any(m.type == "ARMATURE" and m.object == rig for m in mesh.modifiers), mesh.name
    for slot in mesh.material_slots:
        material = slot.material
        slot.link = "OBJECT"
        slot.material = material


def local_rests(armature):
    out = {}
    for b in armature.data.bones:
        out[b.name] = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
    return out


# ------------------------------------------------------------------- clips
def load_clip(path):
    """One FBX clip: every bone's place on every frame, in the man's own space."""
    before_objects, before_actions = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before_objects]
    arm = next(o for o in new if o.type == "ARMATURE")
    assert arm.matrix_world.to_scale().length - math.sqrt(3) < 1e-4, ("scaled import", path)
    first, last = (int(round(v)) for v in arm.animation_data.action.frame_range)
    frames = []
    for f in range(first, last + 1):
        bpy.context.scene.frame_set(f)
        frames.append({b.name: b.matrix.copy() for b in arm.pose.bones})
    parents = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
    for o in new:
        data = o.data
        bpy.data.objects.remove(o)
        if data and not data.users:
            bpy.data.armatures.remove(data)
    for a in set(bpy.data.actions) - before_actions:
        bpy.data.actions.remove(a)
    return frames, parents


def retarget(frames, parents, rig, source_hips):
    """The clip as pose channels for this rig: [frame, bone, location 3 + rotation 4].

    Every bone takes the clip's turn against its parent and keeps its own
    length; only the pelvis moves, scaled to this man's hip height.  The clips
    were all struck on Saud's skeleton, whose hips stand at source_hips."""
    rest = local_rests(rig)
    order = [b.name for b in rig.pose.bones]
    scale = rest["pelvis"].translation.length / source_hips
    out = np.zeros((len(frames), len(order), 7), np.float32)
    out[:, :, 3] = 1.0
    last = [None] * len(order)
    for fi, pose in enumerate(frames):
        for i, name in enumerate(order):
            if name not in pose:
                continue
            parent = parents[name]
            local = (pose[parent].inverted_safe() @ pose[name]) if parent else pose[name].copy()
            local.translation = local.translation * scale if name == "pelvis" else rest[name].translation
            basis = rest[name].inverted_safe() @ local
            q = basis.to_quaternion()
            if last[i] is not None and q.dot(last[i]) < 0:
                q.negate()
            last[i] = q
            out[fi, i, :3] = basis.translation
            out[fi, i, 3:] = q
    return out, scale


def ground_speed(frames):
    """How fast a walk covers ground: how fast its planted foot goes back."""
    speeds = []
    for foot in ("ball_l", "ball_r"):
        p = [pose[foot].translation for pose in frames]
        floor = min(v.z for v in p)
        speeds += [math.hypot(b.x - a.x, b.y - a.y) * 30.0 for a, b in zip(p, p[1:])
                   if a.z < floor + 0.02 and b.z < floor + 0.02]
    return float(np.median(speeds)) if speeds else 0.0


def posed_error(rig, channels, pose):
    """How far this rig's joints land from the clip's, in metres."""
    bones = rig.pose.bones
    bones.foreach_set("location", np.ascontiguousarray(channels[:, :3]).ravel())
    bones.foreach_set("rotation_quaternion", np.ascontiguousarray(channels[:, 3:]).ravel())
    rig.update_tag()
    bpy.context.view_layer.update()
    worst = max((bones[n].matrix.translation - pose[n].translation).length
                for n in pose if not n.startswith("ik_"))
    for b in bones:
        b.matrix_basis = Matrix.Identity(4)
    return worst


def bake_clips(rigs):
    """rigs: {"Saud": rig, "Thug": rig, "Brawler": rig}."""
    clips, gait, worst = {}, {}, 0.0
    source_hips = local_rests(rigs["Saud"])["pelvis"].translation.length
    sets = [("Saud", SAUD_CLIPS, ["Saud"]), ("Street", STREET_CLIPS, ["Thug", "Brawler"])]
    for folder, names, who in sets:
        for name in names:
            path = os.path.join(ANIM, folder, "A_%s_%s.fbx" % (folder, name))
            frames, parents = load_clip(path)
            speed = ground_speed(frames) if name in GAITS else 0.0
            for man in who:
                channels, scale = retarget(frames, parents, rigs[man], source_hips)
                clips[man + "/" + name] = channels
                if name in GAITS:
                    gait[man + "/" + name] = round(speed * scale, 3)
                if man == "Saud" and name in ("Guard", "Jab", "Kick", "Down"):
                    mid = len(frames) // 2
                    worst = max(worst, posed_error(rigs[man], channels[mid], frames[mid]))
        print("clips:", folder, len(names))
    print("retarget error on Saud: %.1f mm" % (worst * 1000))
    assert worst < 0.01, "the clips do not sit on the rig"
    return clips, gait


# ---------------------------------------------------------------- textures
def base_image_node(material):
    tree = material.node_tree
    shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if tree else None
    if not shader:
        return None, None
    todo, seen = [l.from_node for l in shader.inputs["Base Color"].links], set()
    while todo:
        node = todo.pop(0)
        if node.type == "TEX_IMAGE" and node.image:
            return node, shader
        if node.name not in seen:
            seen.add(node.name)
            todo += [l.from_node for s in node.inputs for l in s.links]
    return None, shader


def small_copy(image, folder):
    """The picture at TEXTURE_SIZE, packed into the file."""
    w, h = image.size
    assert w and h, ("unreadable texture", image.filepath)
    k = min(1.0, TEXTURE_SIZE / max(w, h))
    if k < 1.0:
        image.scale(max(1, round(w * k)), max(1, round(h * k)))
    pixels = np.empty(image.size[0] * image.size[1] * image.channels, np.float32)
    image.pixels.foreach_get(pixels)
    see_through = image.channels == 4 and float(pixels[3::4].min()) < 0.98
    ext, kind = (".png", "PNG") if see_through else (".jpg", "JPEG")
    path = os.path.join(folder, re.sub(r"[^A-Za-z0-9_-]", "_", os.path.splitext(image.name)[0]) + ext)
    image.file_format = kind
    image.save(filepath=path, quality=92)
    small = bpy.data.images.load(path)
    small.pack()
    return small


def flat_look(folder):
    """Keep only each material's colour: Blender's solid view draws that."""
    done = {}
    for material in list(bpy.data.materials):
        node, shader = base_image_node(material)
        if node:
            image = node.image
            if image.name not in done:
                done[image.name] = small_copy(image, folder)
            node.image = done[image.name]
            tree = material.node_tree
            tree.nodes.active = node
            for other in [n for n in tree.nodes if n.type == "TEX_IMAGE" and n != node]:
                tree.nodes.remove(other)
        elif shader:
            colour = list(shader.inputs["Base Color"].default_value)[:3]
            glow = shader.inputs.get("Emission Color")
            strength = shader.inputs.get("Emission Strength")
            if glow and strength and strength.default_value > 0 and max(list(glow.default_value)[:3]) > 0.05:
                colour = list(glow.default_value)[:3]
            material.diffuse_color = (*colour, 1.0)
            for other in [n for n in material.node_tree.nodes if n.type == "TEX_IMAGE"]:
                material.node_tree.nodes.remove(other)
    for image in list(bpy.data.images):
        if image.users == 0 and image.type == "IMAGE":
            bpy.data.images.remove(image)
    for image in bpy.data.images:
        if image.name in {i.name for i in done.values()}:
            image.filepath = "//textures/" + os.path.basename(image.filepath)   # packed: no folder needed
    return len(done)


# -------------------------------------------------------------- the window
def split_for_script(window):
    """The 3D view, with the script panel cut from its left side."""
    area = max((a for a in window.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    before = {a.as_pointer() for a in window.screen.areas}
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=window, area=area, region=region):
        bpy.ops.screen.area_split(direction="VERTICAL", factor=0.30)
    new = [a for a in window.screen.areas if a.as_pointer() not in before]
    assert len(new) == 1, "the 3D view did not split"
    pair = sorted([area, new[0]], key=lambda a: a.x)
    return pair[0], pair[1]          # left becomes the script, right stays 3D


def water(colour=(0.17, 0.26, 0.34)):
    """A puddle's own picture is wet mud: with nothing to reflect, as here, it
    reads as a hole in the street.  Show it as flat water."""
    for material in bpy.data.materials:
        if "Puddle" in material.name and material.node_tree:
            for node in [n for n in material.node_tree.nodes if n.type == "TEX_IMAGE"]:
                material.node_tree.nodes.remove(node)
            material.diffuse_color = (*colour, 1.0)


def build_window(source):
    window = bpy.context.window_manager.windows[0]
    window.workspace = bpy.data.workspaces["Layout"]
    left, right = split_for_script(window)
    text = bpy.data.texts.new("saud_fight.py")
    arabic_line = next(l for l in source.splitlines() if "العب" in l)
    shown = arabic_line.replace(arabic_line.lstrip("# "), saud_fight.arabic(arabic_line.lstrip("# ")))
    text.write(source.replace(arabic_line, shown))
    text.cursor_set(0)
    left.type = "TEXT_EDITOR"
    left.show_menus = False              # so the run button fits in the header
    panel = left.spaces.active
    panel.text = text
    panel.show_word_wrap = True
    panel.show_line_numbers = False
    panel.show_syntax_highlight = True
    panel.font_size = 13
    panel.top = 0
    saud_fight.setup_view(right.spaces.active)
    return right.spaces.active


def main():
    bpy.ops.wm.open_mainfile(filepath=SCENE, load_ui=True)
    scene = bpy.context.scene
    scene.render.fps = 30                    # the clips' own rate

    rigs = {name: bpy.data.objects[name] for name in ("Saud_0_Rig", "Thug_1_Rig", "Thug_2_Rig", "Brawler_3_Rig")}
    for rig in rigs.values():
        free_rig(rig)
    rigs["Brawler_4_Rig"] = clone(rigs["Brawler_3_Rig"], "Brawler_4_Rig")
    for rig in rigs.values():
        own_materials(rig)
    bpy.context.view_layer.update()

    for obj in list(bpy.data.objects):
        if obj.type in {"LIGHT", "CAMERA"} or any(c.name == "WGT" for c in obj.users_collection):
            bpy.data.objects.remove(obj)

    rules = read_rules()
    clips, gait = bake_clips({"Saud": rigs["Saud_0_Rig"], "Thug": rigs["Thug_1_Rig"],
                              "Brawler": rigs["Brawler_3_Rig"]})
    order = [b.name for b in rigs["Saud_0_Rig"].pose.bones]
    for name, rig in rigs.items():
        assert [b.name for b in rig.pose.bones] == order, name + " has other bones"
    upper = []
    for name in order:
        b = rigs["Saud_0_Rig"].data.bones[name]
        while b and b.name != "spine_01":
            b = b.parent
        upper.append(b is not None)

    saud = rigs["Saud_0_Rig"]
    rules["arena"] = {"centre": [round(saud.location.x, 3), round(saud.location.y, 3)], "radius": 9.0,
                      "spawn": 8.0, "ground": round(saud.location.z, 3), "yaw": 90.0}
    rules["rigs"] = {"Saud": "Saud_0_Rig", "Thug": ["Thug_1_Rig", "Thug_2_Rig"],
                     "Brawler": ["Brawler_3_Rig", "Brawler_4_Rig"]}
    rules["anim"] = {"bones": order, "gait": gait, "upper": upper}
    blob = io.BytesIO()
    np.savez_compressed(blob, **clips)
    scene["saud_rules"] = json.dumps(rules, ensure_ascii=False)
    scene["saud_clips"] = blob.getvalue()
    print("clips packed: %.1f MB" % (len(blob.getvalue()) / 1e6))

    folder = tempfile.mkdtemp(prefix="saud_tex_")
    try:
        print("textures:", flat_look(folder))
        water()
        scene.frame_set(1)
        flash = bpy.data.materials.new("SaudFlash")
        flash.diffuse_color = (1.0, 1.0, 1.0, 1.0)
        flash.use_fake_user = True

        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure, scene.view_settings.gamma = 0.0, 1.0
        with open(os.path.join(HERE, "saud_fight.py"), encoding="utf-8") as f:
            space = build_window(f.read())

        opening_picture(scene, space)
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    check_saved()


def opening_picture(scene, space):
    """How the file looks when it opens: the men squared up in the street."""
    game = saud_fight.Game(scene)
    ahead = Vector((0.0, 1.0))
    game.player.reset(game.centre, ahead)
    men = [game.pool["Thug"][0], game.pool["Thug"][1], game.pool["Brawler"][0]]
    for man, (x, y) in zip(men, ((-1.5, 2.3), (1.7, 2.9), (0.15, 3.9))):
        pos = game.centre + Vector((x, y))
        man.reset(pos, (game.centre - pos).normalized())
    for man in game.pool["Thug"] + game.pool["Brawler"]:
        man.show(man in men)
    game.enemies = men
    game.camera = saud_fight.Camera(game, math.radians(90))
    for _ in range(90):
        game.camera.update(1 / 30)
    for f in [game.player] + men:
        f.animate(1 / 30)
    game.apply(space.region_3d, space, 1 / 30)


def check_saved():
    """Open what was written and make sure the game comes up from it."""
    bpy.ops.wm.open_mainfile(filepath=OUT, load_ui=True)
    scene = bpy.context.scene
    assert isinstance(scene["saud_clips"], bytes), type(scene["saud_clips"])
    game = saud_fight.Game(scene)
    assert len(game.enemies) == 2 and game.player.mesh
    for _ in range(60):
        game.step(1 / 60)
    loose = [i.name for i in bpy.data.images if i.type == "IMAGE" and not i.packed_file]
    assert not loose, ("textures not inside the file", loose)
    assert not bpy.data.libraries, "the file points at other files"
    assert "saud_fight.py" in bpy.data.texts
    print("saved", OUT, "%.1f MB" % (os.path.getsize(OUT) / 1e6))


if __name__ == "__main__":
    main()
