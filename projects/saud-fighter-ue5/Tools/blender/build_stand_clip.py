#!/usr/bin/env python3
"""Saud standing easy, as a clip (asked 2026-12-22: "make the relaxed standing
clip"): build_saud.STAND -- arms down, feet hip width apart -- breathing, on a
loop. The game plays it while he stands with no one to fight (SaudFeel::Pick).

    python3 build_stand_clip.py            write A_Saud_Stand.fbx and DT_SaudStand.csv
    python3 build_stand_clip.py --out DIR  the same, into DIR/Saud
    python3 build_stand_clip.py --check    the shipped clip read back and held to CHECKS
    python3 build_stand_clip.py --bite     the clip broken five ways, each caught

A file and a table of its own, as his motion capture has: build_motion.py's
clips are all struck from a guard and held to one, and this is not a guard. It
is authored on the same control rig and exported by the same settings, onto the
same skeleton; the rest pose is not touched. bpy as a module; seconds.
"""
import csv, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_motion as BM

NAME = "A_Saud_Stand"
# one breath over two of the browser's idle beats: a man at rest breathes at
# half the rate he does on his guard
SECONDS = 2.0 * BM.IDLE_SECONDS
FRAMES = int(round(SECONDS * BM.FPS))
# Raised 2026-12-22 ("improve 3d motion"): at 4, 6 and 14 mm nothing on him moved
# 1.5 mm in any frame, and at the game's camera he was a statue
SINK = 0.012        # metres the hips sink as he breathes out
SWAY = 0.028        # metres his weight goes to either side, once a loop
CHEST = 0.055       # how far the chest opens, as the spine aims' slope
HANG = 0.050        # how far his loose arms swing after his weight, the same way
GLANCE = 0.18       # radians his head turns to either side, once a loop
CLIP = dict(name=NAME, folder="Saud", frames=FRAMES, seconds=SECONDS)
BROKEN = set()


def author():
    import motion_ik as M, build_saud as L
    rig = M.make_rig(); au = M.Author(rig)
    fk = dict(L.STAND, knee_pole="foot")
    if "wide" in BROKEN:
        for s, x in (("l", 1), ("r", -1)):
            fk["upperarm_" + s] = fk["lowerarm_" + s] = (0.7 * x, 0.0, -0.7)
    if "together" in BROKEN:
        for s, x in (("l", 1), ("r", -1)):
            fk["thigh_" + s] = fk["calf_" + s] = (-0.01 * x, 0.0, -1.0)
    g = au.capture_guard(fk)
    frames = []
    for f in range(FRAMES):
        ph = 2.0 * math.pi * f / FRAMES
        out = 0.5 - 0.5 * math.cos(2.0 * ph)        # 0 full of breath, 1 breathed out: two breaths a loop
        go = ph + math.pi / 4                       # his weight turns mid-breath: never all of him still at once
        lag = math.sin(go - 0.7)                    # the arms come after the body
        if "still" in BROKEN: out = lag = 0.0
        if "jump" in BROKEN: out = f / FRAMES * 4.0
        aims = dict(fk)
        x, y, z = fk["spine_02"]; aims["spine_02"] = (x, y + CHEST * (1.0 - out), z)
        x, y, z = fk["neck_01"]; aims["neck_01"] = (x, y - 0.5 * CHEST * (1.0 - out), z)
        for s in BM.SIDES:
            for b in ("upperarm_", "lowerarm_"):
                x, y, z = fk[b + s]; aims[b + s] = (x + HANG * lag, y - 0.4 * HANG * (1.0 - out), z)
        feet = {s: (g["ctrl_foot_" + s], (lambda k, s=s: BM.planted_pole(s, k, g)), 0.0) for s in BM.SIDES}
        if "slide" in BROKEN:
            from mathutils import Matrix
            feet["l"] = (Matrix.Translation((0.02 * math.sin(ph), 0, 0)) @ g["ctrl_foot_l"],) + feet["l"][1:]
        BM.body_frame(au, g, aims, feet, head_turn=GLANCE * math.sin(go - 0.4) if "still" not in BROKEN else 0.0, hips=(SWAY * math.sin(go) if "still" not in BROKEN else 0.0, 0.0, -SINK * out), settle=BM.SIDES)
        for s in BM.SIDES:                           # the hands hang loose, not fists
            au.pb["CTRL_hand_" + s]["fist"] = L.STAND_HANDS
        rig.update_tag(); M.upd()
        frames.append(au.record())
    made = M.to_actions(rig, [(CLIP, frames)])
    err, where = M.bake_error(rig, made)
    assert err < 0.0005, "the bake does not reproduce the rig: %.2f mm at %s" % (err * 1000, where)
    return rig, made


def sample(rig, first):
    """Every frame's joint heads and tails, metres."""
    import bpy
    out = []
    for f in range(FRAMES):
        bpy.context.scene.frame_set(f + first); bpy.context.view_layer.update()
        W = rig.matrix_world
        out.append({b.name: (W @ b.matrix).translation.copy() for b in rig.pose.bones})
    return out


def measure(P):
    """What the loop is, in cm: the ankles over the hip joints' width, the
    wrists (below the hip joint, over the shoulders' width), the feet's
    slide, the head's travel, and the wrap against a step."""
    A = P[0]
    far = lambda a, b: max((a[n] - b[n]).length for n in a) * 100
    step = max(far(P[i], P[i + 1]) for i in range(len(P) - 1))
    return dict(
        feet=(A["foot_l"].x - A["foot_r"].x) / (A["thigh_l"].x - A["thigh_r"].x),
        low=min(p["thigh_" + s].z - p["hand_" + s].z for p in P for s in "lr") * 100,
        wide=max(abs(p["hand_" + s].x) / abs(p["upperarm_" + s].x) for p in P for s in "lr"),
        slide=max((p[b] - A[b]).length for p in P for b in ("foot_l", "foot_r", "ball_l", "ball_r")) * 100,
        still=100.0 * sum(far(P[i], P[i + 1]) < 0.15 for i in range(len(P) - 1)) / (len(P) - 1),
        breath=max(far({"h": p["head"]}, {"h": A["head"]}) for p in P),
        step=step, wrap=far(P[-1], P[0]),
        behind=max(p["calf_" + s].y
                   - (p["thigh_" + s].y + (p["foot_" + s].y - p["thigh_" + s].y)
                      * (p["thigh_" + s].z - p["calf_" + s].z) / (p["thigh_" + s].z - p["foot_" + s].z)) for p in P for s in "lr") * 100)


CHECKS = [("feet", 1.2, 1.7, "feet not hip width apart"), ("low", 4.0, 30.0, "the arms are not down"),
          ("wide", 0.9, 1.45, "the arms are not by his sides"), ("slide", 0.0, 0.2, "a foot slides"),
          ("breath", 1.5, 6.0, "he does not breathe"), ("still", 0.0, 25.0, "he is a statue, percent of frames"), ("behind", -6.0, 0.0, "a knee bends backwards")]


def misses(m):
    out = ["%s: %s %.2f, want %.2f to %.2f" % (why, k, m[k], lo, hi) for k, lo, hi, why in CHECKS if not lo <= m[k] <= hi]
    if m["wrap"] > 1.5 * m["step"] + 0.05:
        out.append("the loop jumps: %.2f cm from its last frame to its first, a step is %.2f" % (m["wrap"], m["step"]))
    return out


def shipped(root):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(root, "Saud", NAME + ".fbx"))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    return measure(sample(rig, int(round(rig.animation_data.action.frame_range[0]))))


def report(m):
    print("  " + "  ".join("%s %.2f" % kv for kv in m.items()))


def bite():
    caught = 0
    cases = [("wide", "arms are not"), ("together", "hip width"), ("still", "breathe"), ("jump", "loop jumps"), ("slide", "foot slides")]
    for how, word in cases:
        BROKEN.clear(); BROKEN.add(how)
        rig, made = author(); rig.animation_data.action = made[0][1]
        bad = misses(measure(sample(rig, 1)))
        ok = any(word in b for b in bad); caught += ok
        print("  %-9s %s  %s" % (how, "caught" if ok else "NOT CAUGHT", "; ".join(bad)))
    BROKEN.clear(); print("  %d of %d stand clip sabotages caught" % (caught, len(cases)))
    return caught == len(cases)


def main():
    import bpy
    argv = sys.argv[1:]
    root = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(BM.PROJECT, "Content", "Animation")
    if "--bite" in argv: sys.exit(0 if bite() else 1)
    if "--check" not in argv:
        rig, made = author()
        rig.animation_data.action = made[0][1]
        bad = misses(measure(sample(rig, 1))); assert not bad, "; ".join(bad)
        out = os.path.join(root, "Saud"); os.makedirs(out, exist_ok=True)
        BM.export_clip(rig, CLIP, made[0][1], out)
        with open(os.path.join(out, "DT_SaudStand.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(["Name", "File", "Seconds", "Frames", "bLoop", "What"])
            w.writerow([NAME, NAME + ".fbx", "%.3f" % SECONDS, FRAMES, "true", "standing easy, no one to fight"])
        BM.readback(made, root)
    m = shipped(root); report(m)
    bad = misses(m); assert not bad, "; ".join(bad)
    print("stand clip: %d frames, %.3f s, passes" % (FRAMES, SECONDS))


if __name__ == "__main__":
    main()
