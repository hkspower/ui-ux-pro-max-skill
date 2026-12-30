"""
Defence, as it shows: a guard that gives under a blow, the parry, the man parried.

2026-12-23, asked as "improve defense". What a guard already did when a blow
met it was all in the fight's numbers and in the in-game IK: a fifth of the
damage, stamina, a push, a sound, the covering glove taken to the blow and the
blow stopped on it, the feet held and stepped after the push (AFighterBase::
ReceiveHit, SaudIK's block). The man behind the guard did not move:
A_<Set>_Block breathed on as if nothing had landed. And a parry showed only on
the attacker, as a heavy hit he had not taken -- the man who made it stood in
his Block.

This adds, for every set build_motion builds (the clips, no number of the fight):

  A_<Set>_Block_Hit_Light    his guard gives under a blow it stops, and comes back:
  A_<Set>_Block_Hit_Heavy    the fists first (they are what is struck), the head and
                             chest behind them, the hips last; a heavy blow rocks him
                             further, sits him deeper and rolls his shoulders with it.
  A_Saud_Parry               the parry: his lead hand beats the blow across his centre
                             line and down, the shoulder in behind it, the rear fist
                             still at his brow. Saud alone: only the player ever opens
                             a parry window (ASaudCharacter's block press).
  A_<Set>_Parried            the man parried, for every set Saud can parry: his blow
                             carried across him to his left, the chest turned open
                             after it, both hands off his guard, his weight thrown back
                             and to that side -- and back in his guard as the game lets
                             him go. Not a hit: nothing struck him, and his arms go
                             first, where a blow runs through a man body first.

A twist here carries the shoulders with the chest (turned()). build_motion aims a
stance's clavicles in the world and puts every limb back on its aim over the moved
torso (motion_ik.fk_body), so a chest twisted under them leaves the shoulder joints
almost where they were: measured on the first parry, a 12.6 degree twist of the
spine turned the line of the shoulders 3.2. The strikes and the hit reactions are
left as they are; these clips turn the clavicles' aims by the twist they ask for.

How long each is, is the game's: SaudFeel.h's BlockGiveLight, BlockGiveHeavy,
ParrySeconds and ParriedSeconds, read out of the header (feel_seconds) the way
build_motion reads the engine's stuns; check() holds every clip to them.

Bound by build_motion (which runs as __main__): B is that module, H motion_hits.
"""
import os, math

B = None        # build_motion
H = None        # motion_hits

# who parries: his set has the Parry, every other set a Parried
PARRIES = ("Saud",)

# A guard under a blow, at its most -- Saud's size; a heavier man by his give
# (motion_hits.give: AL-SAQR 0.96, AL-WAHSH 0.83, ZAYOS 0.69).
#   lean     the spine, + forward, radians      hy hz    the hips back and down, metres
#   twist    the shoulders, + right forward     fin      the fists driven toward the head, metres
#   fdown    the fists driven down              squeeze  the elbows drawn in
# The Block holds its knuckles 15.9 cm in front of the head joint and its own
# check wants 14 (build_motion.BLOCK_CLEAR: the brow is 10 cm out), so the fists
# have under 2 cm to come in: a guard gives with the body behind it.
GIVE = {
    "light": dict(lean=-0.07, hy=0.015, hz=-0.012, twist=0.00, fin=0.008, fdown=0.010, squeeze=0.02),
    "heavy": dict(lean=-0.19, hy=0.045, hz=-0.032, twist=-0.10, fin=0.014, fdown=0.025, squeeze=0.04),
}
# when each part gives: (all of it this long after the blow, held until, then back by the clip's end), seconds
GIVE_WHEN = {
    "light": dict(fist=(0.033, 0.050), body=(0.050, 0.080), hips=(0.070, 0.100)),
    "heavy": dict(fist=(0.033, 0.070), body=(0.050, 0.110), hips=(0.070, 0.140)),
}
# what verify() holds a give to, Saud's size: the head back at least this far, cm
GIVE_BACK = {"light": 3.0, "heavy": 9.0}
GIVE_MORE = 1.8         # a heavy blow moves the head at least this many times a light one's

# The parry. Where the beat ends, from the Block's own spot for his lead fist
# (metres; his front is -Y, his left +X): across his centre line to his right,
# out in front of his chin and down onto the blow's line (a punch is thrown at
# the chin, 10 cm in front of and under the head joint: motion_hits.TARGET). The
# palm comes round to face his right, the left shoulder in behind it. The first
# draft ended 9 cm under the Block's spot: on the picture the hand was still at
# his brow, over the blow it was meant to turn.
PARRY = dict(d=(-0.200, -0.170, -0.170), yaw=1.0, twist=-0.22, lean=0.03, hx=-0.008, hy=-0.010)
PARRY_WHEN = dict(hand=(0.050, 0.085), body=(0.070, 0.100))
PARRY_BEAT = 0.22       # m: the lead fist goes at least this far from his guard
PARRY_LOW = 0.02        # m: ...and its knuckles end no higher than this over the head joint (the Block's are 10 over)
PARRY_BY = 3            # ...and is nine tenths of the way there by this frame (67 ms after the blow)
PARRY_REAR = 0.03       # m: the rear fist stays this close to where the Block has it at his head
PARRY_TURN = 6.0        # degrees the shoulders turn in behind the beat, at least

# The man parried, at his most open -- motion_hits' own keys (REACT), Saud's
# size. Saud's lead hand carries the blow to Saud's right, which is the
# striker's left: a jab goes outside him and a cross across his own body, so
# either way his right shoulder is taken forward and round (twist +), his
# weight goes back and to that side, and both hands are off his guard.
PARRIED = dict(lean=-0.12, hx=0.030, hy=0.050, hz=-0.035, side=0.07, twist=0.45, pitch=0.08, roll=0.08,
               head_turn=0.20, throw=1.00, belly=0.0, ribs=0.0)
PARRIED_HIPS = 0.14     # radians the hips come round with the chest (build_motion's `turn`, + toward his left)
# ...and where his arms are carried to (world aims, as build_motion.HIT_AIMS is):
# the left knocked out wide of him and down, its elbow bent; the right across his
# own body, forward and down, as a punch beaten across him ends. The first draft
# threw them as a hit throws them (HIT_AIMS: both back and down, alike) on a
# hit's clock, and on the picture he was a man hit; the second had the left arm
# out dead straight and the right folded on his belly.
PARRIED_ARMS = dict(upperarm_l=(0.70, 0.30, -0.65), lowerarm_l=(0.55, -0.65, -0.52), hand_l=(0.55, -0.65, -0.52),
                    upperarm_r=(0.30, -0.70, -0.65), lowerarm_r=(0.72, -0.60, -0.35), hand_r=(0.72, -0.60, -0.35))
# when: the arms are what the parry took, so they go first -- over four frames,
# which keeps the further hand under motion_hits.HAND_STEP (two frames made it
# 52 cm in one); the chest follows them round, the hips last
PARRIED_WHEN = dict(arms=(0.133, 0.250), body=(0.167, 0.260), hips=(0.200, 0.280))
PARRIED_TURN = 14.0     # degrees his shoulders are turned open, at least (Saud's size)
# His hands are measured against his own head, as a guard is held: in the world a
# hand rides 10 cm on the chest's turn alone, and a man whose arms never left
# his guard, or left it for a blink, counted as open (the first --bite run).
PARRIED_HANDS = 0.20    # m: both hands this far off his guard at his most open
PARRIED_OFF = 0.15      # m: "off his guard", for counting how long he is open
PARRIED_OPEN = 0.23     # s: he is open at least this long -- half of what the game holds him
PARRIED_BACK = 4.0      # cm: his head goes back at least this far


def FPS():
    return B.FPS


def feel_seconds():
    """How long the game shows each of these, read out of SaudFeel.h --
    parsed, not copied, as build_motion.engine_timings reads the C++."""
    import re
    src = open(os.path.join(B.SOURCE, "SaudFeel.h"), encoding="utf-8").read()
    out = {}
    for name in ("BlockGiveLight", "BlockGiveHeavy", "ParrySeconds", "ParriedSeconds"):
        m = re.search(r"constexpr\s+float\s+%s\s*=\s*([0-9.]+)f" % name, src)
        assert m, "SaudFeel.h no longer says how long %s is" % name
        out[name] = float(m.group(1))
    return out


# ======================================================================= plan
def plan(clips, who):
    """Everything this adds, from the guards build_motion already planned."""
    secs = feel_seconds()
    eng = B.engine_timings()
    out = []
    for key, gc in [(c["boss"], c) for c in clips if c["kind"] == "guard"]:
        out.append(H._from(gc, move="Block_Hit_Light", kind="blockhit", state="Block", seconds=secs["BlockGiveLight"], heavy=False))
        out.append(H._from(gc, move="Block_Hit_Heavy", kind="blockhit", state="Block", seconds=secs["BlockGiveHeavy"], heavy=True))
        if key in PARRIES:
            out.append(H._from(gc, move="Parry", kind="parry", state="Block", seconds=secs["ParrySeconds"]))
        else:
            # --bite "parried_short": as long as the heavy hit it used to borrow
            long_ = eng["hit_heavy"] if "parried_short" in B.SABOTAGE else secs["ParriedSeconds"]
            out.append(H._from(gc, move="Parried", kind="parried", state="Hit", seconds=long_))
    return out


def check(clips):
    """The plan's own rules for what this adds: each clip there, on its man's
    own guard, as long as the game shows it to within half a frame."""
    secs = feel_seconds()
    by = {c["name"]: c for c in clips}

    def held(name, want, what):
        c = by.get(name)
        assert c, "%s is not planned" % name
        got = c["frames"] / float(FPS())
        assert abs(got - want) <= 0.5 / FPS() + 1e-9, (
            "%s is %d frames (%.3f s); the game holds %s %.2f s (SaudFeel.h)" % (name, c["frames"], got, what, want))
        assert not c.get("loop"), "%s is a loop; it answers one blow" % name
        return c
    for key in sorted({c["boss"] for c in clips if c["kind"] == "guard"}):
        assert "A_%s_Block" % key in by, "%s's guard gives under a blow and he has no Block to give from" % key
        held("A_%s_Block_Hit_Light" % key, secs["BlockGiveLight"], "a guard's give under a light blow")
        held("A_%s_Block_Hit_Heavy" % key, secs["BlockGiveHeavy"], "a guard's give under a heavy blow")
        if key in PARRIES:
            held("A_%s_Parry" % key, secs["ParrySeconds"], "the parry")
        else:
            c = held("A_%s_Parried" % key, secs["ParriedSeconds"], "a man parried")
            heavy = by.get("A_%s_Hit_Heavy" % key)
            assert heavy and c["frames"] > heavy["frames"], "%s is no longer than the heavy hit it replaces" % c["name"]
    return True


# ============================================================ authoring
def bump(t, T, rise, hold):
    """A part's weight `t` seconds after the blow, over a clip whose last
    frame is at T: nothing at the blow, all of it `rise` after, held until
    `hold`, back to nothing at T -- on the browser's ease, as the hits are."""
    if t <= 0.0:
        return 0.0
    up = B.ease(min(1.0, t / rise))
    if "give_stuck" in B.SABOTAGE:        # --bite: it never comes back
        return up
    if t >= T:
        return 0.0
    return up * (1.0 - B.ease(max(0.0, (t - hold) / max(1e-6, T - hold))))


def spine(tw):
    """A twist of the shoulders shared up the spine, as a reaction's is."""
    return {"spine_01": tw * 0.30, "spine_02": tw * 0.35, "spine_03": tw * 0.35} if tw else None


def turned(aims, tw):
    """`aims` with the shoulder girdle carried round by a twist of `tw`
    radians (+ the right shoulder forward, as build_motion's twist): the
    clavicles' world aims turned about the vertical with the chest."""
    if not tw:
        return aims
    from mathutils import Matrix, Vector
    R = Matrix.Rotation(tw, 3, "Z")
    out = dict(aims)
    for n in ("clavicle_l", "clavicle_r"):
        if n in out:
            out[n] = tuple(R @ Vector(out[n]))
    return out


def _planted(c, g):
    c["plant"] = {s: {f: (g["ball_" + s].copy(), 0.0) for f in range(c["frames"])} for s in B.SIDES}


def author_give(au, c, S):
    """His guard under a blow it stops: the Block's own pose at its first
    frame (block_parts), every part of the give added to it on its own
    clock, and nothing left of it on the last frame."""
    g, tuck, fist, elbow = B.block_parts(au, c, S)
    which = "heavy" if c["heavy"] and "heavy_as_light" not in B.SABOTAGE else "light"
    V, W = GIVE[which], dict(GIVE_WHEN[which])
    if "fists_late" in B.SABOTAGE:            # --bite: the fists give after everything behind them
        W["fist"] = (W["hips"][0] + 0.06, W["hips"][1] + 0.06)
    k = 0.0 if "stiff_guard" in B.SABOTAGE else H.give(c["boss"])
    fin = 0.05 if "fists_through" in B.SABOTAGE else V["fin"]
    side = {"l": 1.0, "r": -1.0}
    # --bite "off_block": it starts half a breath away from where the Block starts
    h0 = B.block_hips(math.pi if "off_block" in B.SABOTAGE else 0.0)
    N = c["frames"]
    T = (N - 1) / float(FPS())
    frames = []
    for f in range(N):
        t = f / float(FPS())
        wf, wb, wh = (k * bump(t, T, *W[n]) for n in ("fist", "body", "hips"))
        tw = V["twist"] * wb
        loc, world, _fk, _d = B.body_frame(
            au, g, turned(tuck, tw), B.planted_feet(g), lean=B.BLOCK_LEAN + V["lean"] * wb,
            hips=(h0[0], h0[1] + V["hy"] * wh, h0[2] + V["hz"] * wh), twist=spine(tw),
            hands={s: fist(s, (0.0, fin * wf, -V["fdown"] * wf)) for s in B.SIDES},
            hand_poles={s: elbow(s, (-V["squeeze"] * side[s] * wf, 0.0, 0.0)) for s in B.SIDES}, settle=B.SIDES)
        frames.append((loc, world))
    _planted(c, g)
    return frames


def author_parry(au, c, S):
    """The parry, from the Block he pressed for it: the lead hand out and
    across on its own clock, the body a moment behind it, back in the Block
    on the last frame."""
    g, tuck, fist, elbow = B.block_parts(au, c, S)
    h0 = B.block_hips(0.0)
    N = c["frames"]
    T = (N - 1) / float(FPS())
    frames = []
    for f in range(N):
        t = f / float(FPS())
        # --bite "late_beat": the hand gets there as the clip ends; "no_beat": a quarter of the way
        wh = bump(t, T, 0.20, 0.21) if "late_beat" in B.SABOTAGE else bump(t, T, *PARRY_WHEN["hand"])
        if "no_beat" in B.SABOTAGE:
            wh *= 0.25
        wb = bump(t, T, *PARRY_WHEN["body"])
        # --bite "parry_drops": the rear hand comes down off his head as the lead goes out
        rear = (0.0, 0.0, -0.20 * wb) if "parry_drops" in B.SABOTAGE else None
        # --bite "beat_straight": the hand goes out at the blow and not across it;
        # "parry_high": across, at his brow, over the blow
        d = (0.0, -0.26, -0.17) if "beat_straight" in B.SABOTAGE else PARRY["d"]
        if "parry_high" in B.SABOTAGE:
            d = (d[0], d[1], -0.03)
        # --bite "parry_arm_only": nothing of him behind the hand
        tw = 0.0 if "parry_arm_only" in B.SABOTAGE else PARRY["twist"] * wb
        loc, world, _fk, _d = B.body_frame(
            au, g, turned(tuck, tw), B.planted_feet(g), lean=B.BLOCK_LEAN + PARRY["lean"] * wb,
            hips=(h0[0] + PARRY["hx"] * wb, h0[1] + PARRY["hy"] * wb, h0[2]), twist=spine(tw),
            hands={"l": fist("l", tuple(v * wh for v in d), PARRY["yaw"] * wh), "r": fist("r", rear)},
            hand_poles={s: elbow(s) for s in B.SIDES}, settle=B.SIDES)
        frames.append((loc, world))
    _planted(c, g)
    return frames


def open_frame(au, g, aims_g, P, arms, turn=0.0):
    """motion_hits.stand_frame, with the arms carried to `arms` and not to a
    hit's own, and the hips turned `turn`: one frame of a man standing in
    his guard, moved by `P`."""
    x = H.react_extra(aims_g, dict(P, throw=0.0))
    aims = B.aims_at(x["aims"], arms, min(1.0, P["throw"]), 1.0) if P["throw"] > 0.0 else x["aims"]
    loc, world, _fk, _d = B.body_frame(au, g, aims, B.planted_feet(g), lean=x["lean"],
                                       hips=(x["hx"], x["hy"], x["hz"]), side_tilt=x["side"],
                                       twist=x["twist"], head_turn=x["head_turn"], turn=turn, settle=B.SIDES)
    return loc, world


def author_parried(au, c, S):
    """The man parried, standing where a hit reaction stands: his arms on
    their clock, his chest and head after them, his hips last."""
    aims, g = H._guard(au, c, S)
    k = H.give(c["boss"])
    N = c["frames"]
    T = (N - 1) / float(FPS())
    W = dict(PARRIED_WHEN)
    if "arms_late" in B.SABOTAGE:             # --bite: his arms after his body, as a man hit
        W["arms"], W["body"] = (0.233, 0.260), (0.050, 0.200)
    if "arms_snatch" in B.SABOTAGE:           # --bite: his arms there in one frame
        W["arms"] = (0.034, 0.250)
    frames = []
    for f in range(N):
        t = f / float(FPS())
        wa, wb, wh = (bump(t, T, *W[n]) for n in ("arms", "body", "hips"))
        if "parried_blink" in B.SABOTAGE:     # --bite: his hands are off his guard and back on it at once
            wa = bump(t, 0.24, 0.133, 0.134)
        P = {key: v * (wa if key in H.ARM_KEYS else wh if key in H.HIP_KEYS else wb) * (k if key in H.GIVE_KEYS else 1.0)
             for key, v in PARRIED.items()}
        turn = PARRIED_HIPS * wh * k
        if "parried_shut" in B.SABOTAGE:      # --bite: his chest is not turned open
            P["twist"] = P["head_turn"] = turn = 0.0
        if "parried_hands" in B.SABOTAGE:     # --bite: his hands stay on his guard
            P["throw"] = 0.0
        if "parried_upright" in B.SABOTAGE:   # --bite: he is not thrown back off his strike
            P["lean"] = P["hy"] = P["pitch"] = 0.0
        frames.append(open_frame(au, g, turned(aims, P["twist"]), P, PARRIED_ARMS, turn))
    _planted(c, g)
    return frames


AUTHOR = {"blockhit": author_give, "parry": author_parry, "parried": author_parried}


# ================================================================ checking
def verify(rig, made, fails):
    """What the defence has to do, measured on the baked bones.

      a give starts in the Block and ends in it; the head goes back, a heavy
      blow's further than a light one's, a heavier man's less; the fists give
      no later than the head; no knuckle goes into the forehead;
      the parry's lead fist is out in time, far enough and across his centre
      line, with the shoulders behind it and the rear fist still at his head;
      a man parried is turned open with both hands off his guard, for long
      enough, his arms out before his chest is round, his weight thrown
      back, and he is back in his guard on the last frame.
    Each is proved to fail by a --bite case of build_motion's.
    """
    import bpy

    def pose(act, frame):
        rig.animation_data.action = act
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        return {b.name: (rig.matrix_world @ b.matrix).translation.copy() for b in rig.pose.bones}

    def apart(a, b):
        return max((a[n] - b[n]).length for n in a)

    def yaw(p):
        """Which way the shoulders face, degrees, + turned to his left (the right shoulder forward)."""
        d = p["upperarm_r"] - p["upperarm_l"]
        return math.degrees(math.atan2(-d.y, -d.x))

    def step(path):
        return max((b[n] - a[n]).length for a, b in zip(path, path[1:]) for n in ("hand_l", "hand_r"))

    def rel(p, n):
        return p[n] - p["head"]

    by = {(c["boss"], c["move"]): (c, act) for c, act, _f in made}
    ik = None
    for c, act, _f in made:
        if c["kind"] not in AUTHOR:
            continue
        N = c["frames"]
        path = [pose(act, f) for f in range(1, N + 1)]
        p0 = path[0]
        c["g_step"] = step(path)
        if c["g_step"] > H.HAND_STEP:
            fails.append("%s: a hand jumps %.0f cm in one frame, at most %.0f" % (c["name"], c["g_step"] * 100, H.HAND_STEP * 100))
        home = "Block" if c["kind"] in ("blockhit", "parry") else "guard"
        if apart(path[-1], p0) > 0.01:
            fails.append("%s: ends %.1f cm from the %s it started in" % (c["name"], apart(path[-1], p0) * 100, home))
        block = by.get((c["boss"], "Block"))
        if home == "Block" and block:
            gap = apart(p0, pose(block[1], 1))
            if gap > 0.01:
                fails.append("%s: starts %.1f cm from the first frame of his Block" % (c["name"], gap * 100))
        # the feet a guard stands on, held as build_motion holds the Block's
        # (a man parried is a man hit, and stands as the reactions stand)
        if home == "Block" and c["guard"] in B.STEPS_SETS:
            ik = ik or B.ik_constants()
            rig.animation_data.action = act
            B.steps_check(c, rig, fails, ik)
        elif home == "Block" and c["guard"] in B.KNEE_TRACK_SETS:
            rig.animation_data.action = act
            B.knee_toe_check(c, rig, fails)
        if c["kind"] in ("blockhit", "parry"):
            # the fists that stay at his head stay clear of it (the Block's own rule, every frame)
            cover = B.SIDES if c["kind"] == "blockhit" else ("r",)
            near, bad = 1e9, None
            for i, p in enumerate(path):
                for s in cover:
                    fist = p["hand_end_" + s]
                    if fist.z < p["head"].z - 0.03 or fist.y > p["head"].y:
                        bad = bad or "%s: the %s fist is not up at the forehead on frame %d" % (c["name"], s, i + 1)
                    n_ = min(p["head"].y - p[n + s].y for n in ("hand_", "middle_01_", "middle_03_"))
                    if n_ < B.BLOCK_CLEAR:
                        bad = bad or "%s: the %s fist is in the forehead on frame %d, %.1f cm in front of the head joint, want %.0f" % (
                            c["name"], s, i + 1, n_ * 100, B.BLOCK_CLEAR * 100)
                    near = min(near, n_)
            if bad:
                fails.append(bad)
        if c["kind"] == "blockhit":
            back = [p["head"].y - p0["head"].y for p in path]
            fin = [sum((rel(p, "hand_" + s) - rel(p0, "hand_" + s)).length for s in B.SIDES) for p in path]
            at_head, at_fist = max(range(N), key=lambda i: back[i]), max(range(N), key=lambda i: fin[i])
            c["g_give"] = dict(back=back[at_head] * 100, frame=at_head, fist_frame=at_fist, near=near * 100,
                             sink=max(p0["pelvis"].z - p["pelvis"].z for p in path) * 100,
                             hips=max(p["pelvis"].y - p0["pelvis"].y for p in path) * 100,
                             turn=max(abs(yaw(p) - yaw(p0)) for p in path))
            want = GIVE_BACK["heavy" if c["heavy"] else "light"] * H.bulk_give(c["boss"])
            if c["g_give"]["back"] < want:
                fails.append("%s: his guard does not give -- the head goes back %.1f cm under the blow, want %.1f" % (
                    c["name"], c["g_give"]["back"], want))
            elif at_fist > at_head:
                fails.append("%s: his fists give on frame %d, his head on %d -- the guard is what is struck, it goes first" % (
                    c["name"], at_fist + 1, at_head + 1))
        elif c["kind"] == "parry":
            lead = [(rel(p, "hand_l") - rel(p0, "hand_l")).length for p in path]
            far = max(lead)
            by_ = next(i for i, v in enumerate(lead) if v >= 0.9 * far) if far > 1e-6 else N
            across = min(p["hand_end_l"].x - p["head"].x for p in path)
            rear = max((rel(p, "hand_r") - rel(p0, "hand_r")).length for p in path)
            turn = max(yaw(p0) - yaw(p) for p in path)          # the left shoulder forward: turned to his right
            c["g_parry"] = dict(beat=far * 100, by=by_, across=-across * 100, rear=rear * 100, turn=turn, near=near * 100)
            low = min(p["hand_end_l"].z - p["head"].z for p in path)
            c["g_parry"]["low"] = low * 100
            if far < PARRY_BEAT:
                fails.append("%s: the lead fist beats only %.0f cm out of his guard, want %.0f" % (c["name"], far * 100, PARRY_BEAT * 100))
            elif low > PARRY_LOW:
                fails.append("%s: the beat stays up at his brow -- the lead knuckles come no lower than %.0f cm over the head joint, want %.0f (a punch comes in at the chin)" % (
                    c["name"], low * 100, PARRY_LOW * 100))
            elif by_ + 1 > PARRY_BY:
                fails.append("%s: the beat is not out until frame %d, %.0f ms after the blow it turns -- want by frame %d" % (
                    c["name"], by_ + 1, by_ * 1000.0 / FPS(), PARRY_BY))
            if across > -0.02:
                fails.append("%s: the beat does not cross his centre line -- the lead fist gets %.0f cm to his %s of it" % (
                    c["name"], abs(across) * 100, "right" if across < 0 else "left"))
            if rear > PARRY_REAR:
                fails.append("%s: the rear fist leaves his head by %.0f cm while the lead parries, at most %.0f" % (
                    c["name"], rear * 100, PARRY_REAR * 100))
            if turn < PARRY_TURN:
                fails.append("%s: the shoulders do not come in behind the beat -- they turn %.1f deg, want %.0f" % (c["name"], turn, PARRY_TURN))
        elif c["kind"] == "parried":
            k = H.bulk_give(c["boss"])
            turn = [yaw(p) - yaw(p0) for p in path]
            off = [min((rel(p, "hand_" + s) - rel(p0, "hand_" + s)).length for s in B.SIDES) for p in path]
            back = [p["head"].y - p0["head"].y for p in path]
            open_ = sum(1 for v in off if v >= PARRIED_OFF)
            at_turn = next(i for i, v in enumerate(turn) if v >= 0.9 * max(turn)) if max(turn) > 1.0 else 0
            at_hand = next(i for i, v in enumerate(off) if v >= 0.9 * max(off)) if max(off) > 0.01 else 0
            c["g_parried"] = dict(turn=max(turn), hands=max(off) * 100, open=open_, back=max(back) * 100, chest=at_turn, hand=at_hand)
            if max(turn) < PARRIED_TURN * k:
                fails.append("%s: his chest does not open -- the shoulders turn %.0f deg, want %.0f" % (c["name"], max(turn), PARRIED_TURN * k))
            if max(off) < PARRIED_HANDS * k:
                fails.append("%s: his hands do not leave his guard -- %.0f cm off it at the most, want %.0f" % (
                    c["name"], max(off) * 100, PARRIED_HANDS * k * 100))
            elif open_ / float(FPS()) < PARRIED_OPEN:
                fails.append("%s: he is open for %d frames (%.2f s) of the %.2f s he is held, want %.2f" % (
                    c["name"], open_, open_ / float(FPS()), c["seconds"], PARRIED_OPEN))
            if max(back) * 100 < PARRIED_BACK * k:
                fails.append("%s: he is not thrown back off his strike -- the head goes back %.1f cm, want %.1f" % (
                    c["name"], max(back) * 100, PARRIED_BACK * k))
            if at_hand > at_turn and max(turn) >= PARRIED_TURN * k and max(off) >= PARRIED_HANDS * k:
                fails.append("%s: his arms are out on frame %d, his chest round on %d -- the parry takes his arms first, the body follows them" % (
                    c["name"], at_hand + 1, at_turn + 1))
    rig.animation_data.action = None
    # ---- a heavy blow moves a guard further than a light one, and a heavier man less
    for (key, move), (c, _a) in sorted(by.items()):
        if c["kind"] != "blockhit" or "g_give" not in c:
            continue
        light = by.get((key, "Block_Hit_Light"))
        if c["heavy"] and light and "g_give" in light[0] and c["g_give"]["back"] < GIVE_MORE * light[0]["g_give"]["back"]:
            fails.append("%s: a heavy blow moves his guard no further than a light one -- the head %.1f cm back against %.1f, want %.1f times" % (
                c["name"], c["g_give"]["back"], light[0]["g_give"]["back"], GIVE_MORE))
        ref = by.get(("Saud", move)) or by.get(("Street", move))
        if key in B.BOSSES and ref and ref[0].get("g_give", {}).get("back", 0.0) >= 1.0:
            ratio, want = c["g_give"]["back"] / ref[0]["g_give"]["back"], H.bulk_give(key)
            c["g_give"]["ratio"] = (ratio, want)
            if abs(ratio - want) > H.GIVE_TOL:
                fails.append("%s: his guard is moved %.2f of what the same blow moves %s's, want %.2f for his weight" % (
                    c["name"], ratio, ref[0]["boss"], want))


def report(made):
    for c, _a, _f in made:
        if c.get("g_give"):
            v = c["g_give"]
            print("        %-28s the head %4.1f cm back on frame %d (the fists give on %d), hips %.1f back %.1f down, shoulders %.0f deg, knuckles %.1f cm clear%s" % (
                c["name"], v["back"], v["frame"] + 1, v["fist_frame"] + 1, v["hips"], v["sink"], v["turn"], v["near"],
                "; %.2f of Saud's, his weight asks %.2f" % v["ratio"] if "ratio" in v else ""))
        if c.get("g_parry"):
            v = c["g_parry"]
            print("        %-28s the lead fist beats %.0f cm, out by frame %d, %.0f cm across his centre line, its knuckles %+.0f cm against the head joint; shoulders %.0f deg; the rear fist moves %.1f cm, %.1f clear" % (
                c["name"], v["beat"], v["by"] + 1, v["across"], v.get("low", 0.0), v["turn"], v["rear"], v["near"]))
        if c.get("g_parried"):
            v = c["g_parried"]
            print("        %-28s shoulders %.0f deg open (round by frame %d), both hands %.0f cm off the guard (out by frame %d), open %d frames, the head %.1f cm back" % (
                c["name"], v["turn"], v["chest"] + 1, v["hands"], v["hand"] + 1, v["open"], v["back"]))
