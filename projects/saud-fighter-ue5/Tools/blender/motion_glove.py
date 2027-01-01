"""AL-SAQR's glove (asked 2026-12-22: "a giant red kickboxing glove with a
face and two legs, in place of the human one ... jab, cross and knee become
one slam with a new clip: step in on the left leg and throw the whole glove
forward from the hips").

His clips are authored on the shared skeleton like every other man's. In the
game the engine turns HIS bones with those turns and scales the pelvis to his
height (CLAUDE.md, translation retargeting). What a man with no arms and a
2.6 m body needs on top of that is here: the slam, the block that tips the
glove forward, the floor under a body this big, the win without arms -- and
their checks, made on HIS joints with that same arithmetic (on_him), because
where a glove goes cannot be read off Saud's bones.

Loaded by build_motion.py, which binds B (itself) and H (motion_hits) as it
does for motion_hits and motion_guard. --bite names, all of build_motion's
SABOTAGE: "no_prop" (nothing keeps the glove off the floor), "short_slam"
(the slam half as far forward), "no_step" (the lead foot stays), "no_hop"
(the win without its hops), "flat_block" (the glove stays upright in the
Block), "sat_up" (his head turned to look forward as he falls, as a man's
is: the glove stays upright over his knees).
"""

import math

B = None        # build_motion, bound by it (it runs as __main__)
H = None        # motion_hits

SET = "glove"                       # his stance's name, c["guard"]
SLAMS = ("Jab", "Cross", "Knee")    # the three rows one slam clip-shape serves, each on its own timing

# ---------------------------------------------------------------- the slam
# Degrees forward of upright at contact, each joint's bone in the world: the
# pelvis, the three spine bones, the head (which carries the glove). About 65
# from hips to head, as asked. The neck and head bones rest 5.3 forward and
# 3.7 back of upright.
PITCH = (14.0, 24.0, 36.0, 49.0, 65.0)
NECK_REST, HEAD_REST = 5.3, -3.7
# The hips and the step on Saud's skeleton, metres (his are these x his pelvis
# over Saud's, about 1.18): forward is -Y. The front of the glove then lands
# 1.47 up, as asked, 1.4 ahead of where he stands.
HIPS = (-0.085, -0.017)             # y, z
STEP = 0.17                         # the lead foot, forward
STEP_UP = 0.06                      # its arc
HEEL = 0.15                         # the rear foot rolled onto its ball, 0..1
MAX_REACH = 0.985                   # no locked knee at the bottom of it

# ---------------------------------------------------------------- the block
# The glove tipped forward so its knuckles face the man, the face behind them
# (bone aims, the world's axes; the guard's own are about half these).
BLOCK = {"spine_01": (0.0, -0.11, 0.994), "spine_02": (0.0, -0.23, 0.973), "spine_03": (0.0, -0.34, 0.940),
         "neck_01": (0.0, -0.50, 0.866), "head": (0.0, -0.40, 0.917)}

# the front of the glove, the top of the knuckles, on his rest body
FRONT = (0.0, -0.402, 2.587)


def is_glove(c):
    return c.get("guard") == SET


def is_slam(c):
    return is_glove(c) and c.get("kind") == "strike" and c.get("move") in SLAMS


# ============================================================ his own body
_HIS = {}


def rest_of(rig):
    """{bone: (parent, its rest in its parent's frame)} of the rig's armature,
    in the order parents come before children."""
    out = {}
    for b in rig.data.bones:        # Blender keeps parents first
        p = b.parent
        out[b.name] = (p.name if p else None, (p.matrix_local.inverted() @ b.matrix_local) if p else b.matrix_local.copy())
    return out


def his(rig):
    """His skeleton as the game uses it: each bone's rest turn from the shared
    one, its offset from HIS joints (the engine's "Skeleton" translation), and
    his pelvis over Saud's (the engine's "AnimationScaled"). And his mesh's
    bind, for skinning points."""
    if _HIS:
        return _HIS
    from mathutils import Vector, Matrix
    import build_saqr as S
    saud = rest_of(rig)
    bones = {b.name: b for b in rig.data.bones}
    joints = S.joints()
    heads = {}
    for name, (par, local) in saud.items():
        if name in joints:
            heads[name] = Vector(tuple(float(v) for v in joints[name]))
        elif par is None or name.startswith("ik_"):
            heads[name] = bones[name].head_local.copy()
        else:
            # a bone his joint table does not name (the fingers): the shared
            # offset at his leg's scale, as build_saqr hangs the arms
            heads[name] = heads[par] + (bones[name].head_local - bones[par].head_local) * S.LEG
    bind = {}
    local = {}
    for name, (par, l) in saud.items():
        m = bones[name].matrix_local.copy()
        m.translation = heads[name]
        bind[name] = m
        t = l.copy()
        if par and name != "pelvis" and not name.startswith("ik_"):
            t.translation = (bind[par].inverted() @ m).translation
        local[name] = (par, t)
    _HIS.update(local=local, bind=bind, k=heads["pelvis"].length / bones["pelvis"].head_local.length)
    return _HIS


def fk(loc, table, k=1.0, engine=False):
    """World matrices (armature space) from one frame's pose {bone: (location,
    quaternion)} on a {bone: (parent, rest in its parent's frame)} table.
    Plain: what Blender shows. `engine`: as the game poses another man's
    skeleton with a shared clip -- each bone turned as the clip turns it, at
    HIS rest offset, the pelvis' whole offset scaled by k, the ik bones as
    the clip has them."""
    from mathutils import Matrix
    out = {}
    for name, (par, rest) in table.items():
        l, q = loc.get(name, ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0)))
        m = rest @ Matrix.Translation(l) @ _quat(q).to_matrix().to_4x4()
        if par is not None:
            if engine and name == "pelvis":
                m.translation = m.translation * k
            elif engine and not name.startswith("ik_"):
                m.translation = rest.translation
            m = out[par] @ m
        out[name] = m
    return out


def _quat(q):
    from mathutils import Quaternion
    return Quaternion(tuple(q))


def on_him(rig, loc):
    """One frame on his skeleton, as the game poses it: {bone: world matrix}."""
    h = his(rig)
    return fk(loc, h["local"], h["k"], engine=True)


def skin_at(rig, pose, point, bone="head"):
    """Where a point of his rest body, carried wholly by `bone`, is in `pose`."""
    from mathutils import Vector
    h = his(rig)
    return pose[bone] @ h["bind"][bone].inverted() @ Vector(point)


def front(rig, loc):
    """The front of the glove, on his body."""
    return skin_at(rig, on_him(rig, loc), FRONT)


_SAMPLES = {}


def samples():
    """Points over the surface of his glove and cuff, at rest, and their
    weights (build_saqr's own): what has to stay over the floor, and what a
    kicking leg has to stay out of."""
    if _SAMPLES:
        return _SAMPLES
    import numpy as np
    import build_saqr as S
    import glove_sculpt as G
    pts = []
    u = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    v = np.linspace(-0.5 * math.pi, 0.5 * math.pi, 21)
    for c, r in (G.PALM, G.KNUCKLES, G.FINGERS, G.JAW):
        for a in v:
            for b in u:
                pts.append((c[0] + r[0] * math.cos(a) * math.cos(b), c[1] + r[1] * math.cos(a) * math.sin(b),
                            c[2] + r[2] * math.sin(a)))
    for (a, b), (ra, rb) in zip(zip(G.THUMB, G.THUMB[1:]), zip(G.THUMB_R, G.THUMB_R[1:])):
        a, b = np.array(a), np.array(b)
        axis = (b - a) / np.linalg.norm(b - a)
        side = np.cross(axis, (0.0, 1.0, 0.0))
        side /= np.linalg.norm(side)
        other = np.cross(axis, side)
        for w in np.linspace(0.0, 1.0, 9):
            r = ra + (rb - ra) * w
            for t in np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False):
                pts.append(tuple(a + (b - a) * w + r * (math.cos(t) * side + math.sin(t) * other)))
    for z in np.linspace(G.CUFF_Z[0], G.CUFF_Z[1], 12):
        for t in np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False):
            pts.append((G.CUFF_R * math.cos(t), G.CUFF_Y + G.CUFF_R * math.sin(t), z))
    P = np.array(pts)
    # a point inside another of the parts is not on the surface
    keep = np.ones(len(P), bool)
    for c, r in (G.PALM, G.KNUCKLES, G.FINGERS, G.JAW):
        d = (((P - np.array(c)) / np.array(r)) ** 2).sum(1)
        keep &= d > 0.97
    P = P[keep]
    W = S.torso_weights(P)
    _SAMPLES.update(P=P, W={k: np.asarray(v) for k, v in W.items()})
    return _SAMPLES


def skin_samples(rig, pose, floor_only=False):
    """The glove's and cuff's sample points in `pose`, on his body."""
    import numpy as np
    h, s = his(rig), samples()
    P = np.c_[s["P"], np.ones(len(s["P"]))]
    out = np.zeros((len(P), 4))
    tot = np.zeros(len(P))
    for bone, w in s["W"].items():
        m = np.nonzero(w > 1e-5)[0]
        if not len(m):
            continue
        T = np.array(pose[bone] @ h["bind"][bone].inverted())
        out[m] += w[m, None] * (P[m] @ T.T)
        tot[m] += w[m]
    return out[:, :3] / tot[:, None]


def lowest(rig, loc):
    return float(skin_samples(rig, on_him(rig, loc))[:, 2].min())


def posed_now(rig):
    """{bone: (location, quaternion)} of the rig as it stands this frame."""
    out = {}
    for b in rig.pose.bones:
        loc, q, _s = b.matrix_basis.decompose()
        out[b.name] = (loc, q)
    return out


def legs_apart(c, rig, fails):
    """build_motion.legs_apart_check for the glove: his legs, on his own
    hips, at his own widths (LEG x Saud's)."""
    import bpy
    import mocap as MC
    import build_saqr as S
    worst = (-1.0, 0)
    for f in range(1, c["frames"] + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        p = on_him(rig, posed_now(rig))
        w = {n: p[n].translation / S.LEG for n in ("thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r")}
        ov = MC.leg_overlap(w) * S.LEG
        if ov > worst[0]:
            worst = (ov, f)
    c["legs_mm"] = worst[0] * 1000.0
    if worst[0] * 1000.0 > MC.LEG_CLEAR_MM:
        fails.append("%s: the legs pass %.1f mm into each other on frame %d (at most %.0f)" % (
            c["name"], worst[0] * 1000.0, worst[1], MC.LEG_CLEAR_MM))


# ================================================================ the slam
def contact_aims(guard_aims):
    """The guard with the trunk and head as they are at contact: aims in the
    world BEFORE the pelvis is tipped by PITCH[0] (body_frame's tilt)."""
    def fwd(deg):
        r = math.radians(deg)
        return (0.0, -math.sin(r), math.cos(r))
    k = 0.5 if "short_slam" in B.SABOTAGE else 1.0
    p0, p1, p2, p3, p5 = (p * k for p in PITCH)
    return dict(guard_aims, spine_01=fwd(p1 - p0), spine_02=fwd(p2 - p0), spine_03=fwd(p3 - p0),
                neck_01=fwd(p5 - p0 + NECK_REST), head=fwd(p5 - p0 + HEAD_REST))


TRUNK = ("spine_01", "spine_02", "spine_03", "neck_01", "head")


def slam_aims(guard_aims, contact, k):
    """The guard's aims with the trunk and head k of the way to contact (under
    0: drawn back)."""
    a = dict(guard_aims)
    for n in TRUNK:
        a[n] = B.slerp_aim(guard_aims[n], contact[n], k)
    return a


def tilt_of(k):
    """The pelvis' tip at k, body_frame's sign (+ is back)."""
    return -math.radians(PITCH[0] * (0.5 if "short_slam" in B.SABOTAGE else 1.0)) * k


def step_at(t, start, hold_end, back_end, contact):
    """The lead foot's (share of the step, lift): forward from `start`, down
    on the contact time, there until `hold_end`, home by `back_end`."""
    if "no_step" in B.SABOTAGE or t <= start or t >= back_end:
        return 0.0, 0.0
    if t < contact:
        u = (t - start) / (contact - start)
        return B.ease(u), STEP_UP * math.sin(math.pi * u)
    if t <= hold_end:
        return 1.0, 0.0
    u = (t - hold_end) / (back_end - hold_end)
    return 1.0 - B.ease(u), STEP_UP * math.sin(math.pi * u)


def lead_foot(au, g, s, lift):
    """The guard's lead foot control, `s` of the step forward and `lift` up."""
    from mathutils import Matrix
    return Matrix.Translation((0.0, -STEP * s, lift)) @ au.planted("l", 0.0, g)


def author_slam(au, c, S):
    """One slam: the lead leg steps in as the hips start, the trunk and the
    glove pitch forward over it onto the contact frame, carry on a little
    through the active window, and come back as the foot steps home."""
    from mathutils import Matrix
    guard, _ = S["Guard"]
    G = B.aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(G)
    top = contact_aims(G)
    move = c["move"]
    feel = B.feel_of({}, move)
    tc = c["contact"] / float(B.FPS)
    end = max(tc, c["su"] + c["ac"])
    frames, plant = [], {"l": {}, "r": {}}
    for f in range(c["frames"]):
        t = f / float(B.FPS)
        cv = B.strike_curves(t, c["su"], c["ac"], c["rc"], tc, move, feel)
        if t >= end:        # home sooner than a fist: a trunk left out a little is a glove far from its guard
            home = (1.0 + feel[1]) * (1.0 - B.ease(min(1.0, (t - end) / (0.75 * c["rc"]))))
            cv = dict(cv, hips=home, chest=home)
        sink, back = feel[3:5]
        k = cv["chest"]
        s, lift = step_at(t, 0.0, end, end + c["rc"] * 0.85, tc)
        hy, hz = HIPS
        h = max(0.0, cv["hips"])
        feet = {"l": (lead_foot(au, g, s, lift), B.knee_forward("l", g=g, track=B.track_of(_shift(s))), 0.0),
                "r": (g["ctrl_foot_r"], B.knee_forward("r", g=g), HEEL * max(0.0, min(1.0, k)))}
        loc, world, _fk, _d = B.body_frame(au, g, slam_aims(G, top, k), feet,
                                           hips=(0.0, hy * h + back * cv["load"], hz * h - sink * cv["load"]),
                                           tilt=tilt_of(k), settle=("l", "r"), max_reach=MAX_REACH)
        frames.append((loc, world))
        if s in (0.0, 1.0):
            plant["l"][f] = (g["ball_l"] + _shift(s), 0.0)
        plant["r"][f] = (g["ball_r"].copy(), feet["r"][2])
    c["plant"] = plant
    c["line"] = None
    return frames


def _shift(s):
    from mathutils import Vector
    return Vector((0.0, -STEP * s, 0.0))


# ================================================================ the block
def block_aims(tuck):
    """The Block's tucked aims with the glove tipped forward (BLOCK)."""
    if "flat_block" in B.SABOTAGE:
        return tuck
    return dict(tuck, **BLOCK)


# ================================================================ the floor
MAX_PROP = math.radians(80.0)
FLOOR_TOL = -0.008          # a press into the floor of under a centimetre is the glove's padding
# A glove cannot lie as flat as a man: its cuff is 0.33 m round the pelvis, so
# that stays up at least that far (on Saud's skeleton, metres), and where a man
# ends propped on his hands he goes on back until the glove is on the floor.
PZ_MIN = 0.285
LAID_BACK = 1.48            # radians back from upright
# A man going down turns his head to keep looking forward, chin off the floor.
# His glove IS his head, so turned like that it stood up over his knees while
# the rest of him lay down (seen 2026-12-30): only this much of it is kept.
GLOVE_LOOK = 0.12


def floor_keys(keys):
    """A fall's or a get-up's keys (build_motion.down_keys, motion_hits) for a
    body this big: the hips no lower than his cuff is round, and a man laid
    down is laid on the glove."""
    if "no_prop" in B.SABOTAGE:
        return keys
    out = []
    for u, p in keys:
        p = dict(p)
        p["pz"] = max(p["pz"], PZ_MIN)
        if p["tilt"] >= B.DOWN_TILT - 0.01:
            p["tilt"] = max(p["tilt"], LAID_BACK)
        if "sat_up" not in B.SABOTAGE:
            p["look"] *= GLOVE_LOOK
        out.append((u, p))
    return out


def prop(rig, c, frames):
    """A body this big cannot lie flat past its own radius: where a frame has
    the glove or the cuff under the floor, the trunk is turned up about the
    lowest spine joint, toward upright, by no more than it takes. Standing
    frames are untouched. Returns the frames and the most it turned, degrees."""
    from mathutils import Vector, Matrix
    if "no_prop" in B.SABOTAGE:
        return frames
    saud = rest_of(rig)
    under = []
    for name, (par, _l) in saud.items():
        p = name
        while p and p != "spine_01":
            p = saud[p][0]
        if p:
            under.append(name)

    def turned(loc, angle):
        """`loc` with spine_01 turned `angle` toward upright, in the world."""
        W = fk(loc, saud)
        pos = on_him(rig, loc)
        along = pos["head"].translation - pos["spine_01"].translation
        axis = along.cross(Vector((0.0, 0.0, 1.0)))
        if axis.length < 1e-6:
            axis = Vector((1.0, 0.0, 0.0))
        R = Matrix.Rotation(angle, 3, axis.normalized())
        par, rest = saud["spine_01"]
        base = (W[par] @ rest).to_3x3()
        q = loc["spine_01"][1]
        new = base.inverted() @ R @ base @ _quat(q).to_matrix()
        out = dict(loc)
        nq = new.to_quaternion()
        if nq.dot(_quat(q)) < 0.0:
            nq.negate()
        out["spine_01"] = (loc["spine_01"][0], nq)
        return out

    angles = []
    for loc, _world in frames:
        if lowest(rig, loc) >= FLOOR_TOL:
            angles.append(0.0)
            continue
        lo, hi = 0.0, MAX_PROP
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if lowest(rig, turned(loc, mid)) >= FLOOR_TOL:
                hi = mid
            else:
                lo = mid
        angles.append(hi)
    # smoothed, never under what a frame needs; the first and last frames as
    # they are, so a clip still ends where the next one starts
    smooth = list(angles)
    for i in range(1, len(angles) - 1):
        smooth[i] = max(angles[i], (angles[i - 1] + angles[i] + angles[i + 1]) / 3.0)
    out = []
    for (loc, world), a in zip(frames, smooth):
        if a <= 0.0:
            out.append((loc, world))
            continue
        nl = turned(loc, a)
        W = fk(nl, saud)
        nw = dict(world)
        for name in under:
            if name in nw:
                nw[name] = W[name].translation.copy()
        out.append((nl, nw))
    c["prop_deg"] = math.degrees(max(smooth)) if smooth else 0.0
    return out


# ================================================================ the win
def author_victory(au, c, S):
    """No arm to raise: he dips, hops twice with the glove riding high, then
    leans back on his heels, chin up, turned to show the thumb on his left
    side -- and breathes there."""
    from mathutils import Matrix
    guard, _ = S["Guard"]
    G = B.aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(G)
    up = dict(G, spine_01=(0.0, 0.05, 1.0), spine_02=(0.0, 0.10, 0.995), spine_03=(0.0, 0.15, 0.988),
              neck_01=(0.0, 0.17, 0.985), head=(0.0, 0.24, 0.971))
    frames, plant = [], {s: {} for s in B.SIDES}
    air = 0.0 if "no_hop" in B.SABOTAGE else 1.0
    for f in range(c["frames"]):
        t = f / float(B.FPS)
        if "still_win" in B.SABOTAGE:
            t = min(t, 0.9)
        dip = B.bump(t, 0.0, 0.22, 0.40) + 0.7 * B.bump(t, 0.60, 0.70, 0.80) + 0.8 * B.bump(t, 1.04, 1.16, 1.28)
        hop = B.bump(t, 0.34, 0.50, 0.68) * 0.09 + B.bump(t, 0.76, 0.94, 1.12) * 0.13
        proud = B.ease(min(1.0, max(0.0, (t - 1.16) / 0.34)))
        breath = math.sin(2.0 * math.pi * max(0.0, t - 1.16) / 0.9) * proud
        a = dict(G)
        for n in TRUNK:
            a[n] = B.slerp_aim(G[n], up[n], proud + 0.10 * breath)
        rise = hop * air
        feet = {s: (Matrix.Translation((0.0, 0.0, rise)) @ g["ctrl_foot_" + s], B.knee_forward(s, g=g), 0.45 * min(1.0, rise / 0.07))
                for s in B.SIDES}
        loc, world, _fk, _d = B.body_frame(au, g, a, feet, hips=(0.012 * breath, 0.0, rise - 0.055 * dip + 0.006 * breath),
                                           turn=-math.radians(24.0) * proud, side_tilt=-math.radians(7.0) * proud,
                                           tilt=math.radians(5.0) * proud, settle=B.SIDES if rise <= 0.0 else ())
        frames.append((loc, world))
        if rise <= 0.0:
            for s in B.SIDES:
                plant[s][f] = (g["ball_" + s].copy(), 0.0)
    c["plant"] = plant
    c["raised"] = ()
    return frames


# ================================================================ combos
# In a combo a slam comes off the hips as it does alone, with half the step:
# the lead foot goes out under it and is home again before a kick takes the
# other leg.
COMBO_STEP = 0.5


def combo_shape(G, move):
    """A slam as one strike of a combo (motion_hits.author_combo)."""
    top = contact_aims(G)
    return dict(delta={n: top[n] for n in TRUNK}, twist={}, tip=0.0, limb=None, feel=B.feel_of({}, move),
                rounds=False, cover=None, slam=True)


def envelope(t, a, b, c, d):
    """(share of a step, its lift 0..1): out from a to b, held to c, home by d."""
    if "no_step" in B.SABOTAGE or t <= a or t >= d:
        return 0.0, 0.0
    if t < b:
        u = (t - a) / (b - a)
        return B.ease(u), math.sin(math.pi * u)
    if t <= c:
        return 1.0, 0.0
    u = (t - c) / (d - c)
    return 1.0 - B.ease(u), math.sin(math.pi * u)


# ================================================================ pairs
# Where a blow lands on HIM: the glove at the height a man's chin is struck,
# the cuff for the ribs and the body.
ON_GLOVE = {"Jab": ("neck_01", (0.02, -0.38, 0.04), 0.08), "Cross": ("neck_01", (0.02, -0.38, 0.04), 0.08),
            "Hook": ("neck_01", (0.10, -0.37, 0.04), 0.08), "Kick": ("spine_02", (0.34, -0.02, -0.03), 0.12),
            "Knee": ("spine_02", (0.0, -0.34, 0.02), 0.12), "Special": ("spine_02", (0.0, -0.34, 0.08), 0.13),
            "Uppercut": ("neck_01", (0.02, -0.38, 0.04), 0.08), "Elbow": ("neck_01", (0.10, -0.37, 0.04), 0.08),
            "LowKick": ("thigh_l", (0.08, -0.22, -0.50), 0.12)}      # his lead leg, by the knee: he stands taller


def target(table, attacker, victim, move):
    """A pair's mark: on his body when he is struck; his slams all come in at
    a man's chin."""
    if victim == "Saqr":
        return ON_GLOVE[move]
    if attacker == "Saqr" and move in SLAMS:
        return table["Jab"]
    return table[move]


def points(rig, loc, bones):
    """{bone: where it is} on his body."""
    p = on_him(rig, loc)
    return {n: p[n].translation.copy() for n in bones}


def reaches(rig, made):
    """Each slam's reach, the glove front's travel forward, before anything
    compares a combo with it."""
    for c, _a, frames in made:
        if is_slam(c):
            c["reach_cm"] = (front(rig, frames[0][0]).y - front(rig, frames[c["contact"]][0]).y) * 100.0


def author(au, c, S):
    """The frames of a glove clip this file strikes itself, or None."""
    if is_slam(c):
        return author_slam(au, c, S)
    if is_glove(c) and c["kind"] == "victory":
        return author_victory(au, c, S)
    return None


# ================================================================ the checks
def pitch_of(m):
    """How far a bone matrix' length axis tips forward of upright, degrees."""
    y = m.to_3x3().col[1]
    return math.degrees(math.atan2(-y.y, y.z))


def slam_check(rig, c, frames, fails):
    """One slam, on his body: the glove lands 1.47 up and well ahead, about 65
    degrees from the guard; the lead foot steps in for it and comes home."""
    poses = [on_him(rig, loc) for loc, _w in frames]
    hit = poses[c["contact"]]
    tip0, tip = skin_at(rig, poses[0], FRONT), skin_at(rig, hit, FRONT)
    travel = (tip0.y - tip.y) * 100.0
    c["reach_cm"] = travel
    away = max((poses[-1][n].translation - poses[0][n].translation).length for n in ("head", "pelvis", "ball_l", "ball_r"))
    if away > 0.05:
        fails.append("%s: ends %.0f cm from the guard it started in" % (c["name"], away * 100.0))
    turn = pitch_of(hit["head"]) - pitch_of(poses[0]["head"])
    step = (poses[0]["ball_l"].translation.y - hit["ball_l"].translation.y) * 100.0
    home = (poses[-1]["ball_l"].translation - poses[0]["ball_l"].translation).length * 100.0
    c["slam"] = dict(up=tip.z, ahead=-tip.y, travel=travel, turn=turn, step=step)
    if abs(tip.z - 1.47) > 0.05 or -tip.y < 1.25:
        fails.append("%s: the glove lands %.2f up and %.2f ahead, want 1.47 +- 0.05 and 1.25 at least" % (c["name"], tip.z, -tip.y))
    if not 50.0 <= turn <= 75.0:
        fails.append("%s: the glove turns %.0f deg from the guard at contact, want about 65 (50 to 75)" % (c["name"], turn))
    if step < 14.0:
        fails.append("%s: he does not step in -- the lead foot goes %.0f cm, want 14" % (c["name"], step))
    if home > 3.0:
        fails.append("%s: the lead foot ends %.0f cm from where it started" % (c["name"], home))
    # planted through the hit
    last = min(c["frames"] - 1, int(round((c["su"] + c["ac"]) * B.FPS)))
    for s in "lr":
        a = poses[c["contact"]]["ball_" + s].translation
        slide = max(math.hypot(poses[f]["ball_" + s].translation.x - a.x, poses[f]["ball_" + s].translation.y - a.y)
                    for f in range(c["contact"], last + 1))
        c.setdefault("slide_him_cm", []).append(slide * 100.0)
        if slide > 0.015:
            fails.append("%s: on his body the %s foot slides %.1f cm while the glove is on the man" % (c["name"], s, slide * 100.0))


def kick_check(rig, c, frames, fails):
    """A kick's leg stays out of the cuff and the glove: from the knee down,
    7 cm clear of their surface."""
    import numpy as np
    worst, at = 9.0, 0
    for i, (loc, _w) in enumerate(frames):
        pose = on_him(rig, loc)
        pts = skin_samples(rig, pose)
        knee, ankle, ball = (np.array(pose[n].translation) for n in ("calf_r", "foot_r", "ball_r"))
        for a, b in ((knee, ankle), (ankle, ball)):
            for w in np.linspace(0.0, 1.0, 9):
                d = float(np.sqrt(((pts - (a + (b - a) * w)) ** 2).sum(1)).min())
                if d < worst:
                    worst, at = d, i + 1
    c["leg_clear_cm"] = worst * 100.0
    if worst < 0.07:
        fails.append("%s: the kicking leg comes %.0f cm from the glove's surface on frame %d, want 7" % (c["name"], worst * 100.0, at))


def guard_check(rig, c, frames, fails):
    """The guard asked: the left leg leads, the weight back, the chin in."""
    p = on_him(rig, frames[0][0])
    lead, rear, hips = (p[n].translation for n in ("ball_l", "ball_r", "pelvis"))
    ahead = (rear.y - lead.y) * 100.0
    front_share = (rear.y - hips.y) / max(rear.y - lead.y, 1e-6)
    chin = pitch_of(p["head"])
    c["stance_him"] = dict(ahead=ahead, front=front_share, chin=chin)
    if ahead < 20.0:
        fails.append("%s: the left foot is %.0f cm ahead of the right, want 20" % (c["name"], ahead))
    if front_share > 0.45:
        fails.append("%s: the weight is not back -- the hips %.0f %% of the way to the lead foot" % (c["name"], front_share * 100.0))
    if not 0.0 <= chin <= 25.0:
        fails.append("%s: the chin is not in -- the glove pitched %.0f deg" % (c["name"], chin))


def victory_check(rig, c, frames, fails):
    """Two hops, and he ends leaning back, chin up."""
    poses = [on_him(rig, loc) for loc, _w in frames]
    low = min(poses[0]["ball_l"].translation.z, poses[0]["ball_r"].translation.z)
    up = [min(p["ball_l"].translation.z, p["ball_r"].translation.z) > low + 0.04 for p in poses]
    hops = sum(1 for i in range(1, len(up)) if up[i] and not up[i - 1])
    chin = pitch_of(poses[-1]["head"]) - pitch_of(poses[0]["head"])
    c["win_him"] = dict(hops=hops, back=-chin)
    if hops < 2:
        fails.append("%s: he hops %d time%s, his win is two" % (c["name"], hops, "" if hops == 1 else "s"))
    if chin > -15.0:
        fails.append("%s: he ends %.0f deg back of the guard, want 15" % (c["name"], -chin))


def block_check(rig, c, frames, by, fails):
    """The glove tipped forward over the face."""
    guard = by.get("Guard")
    if not guard:
        return
    tip = pitch_of(on_him(rig, frames[0][0])["head"]) - pitch_of(on_him(rig, guard[0][0])["head"])
    c["block_him"] = tip
    if tip < 15.0:
        fails.append("%s: the glove does not tip forward to cover him -- %.0f deg more than the guard, want 15" % (c["name"], tip))


def down_check(rig, c, frames, fails, dead=False):
    """He goes down onto the glove's back and lies there: the hips as low as
    his cuff is round, the trunk as flat as the glove lets it, the glove on
    the floor."""
    loc = frames[-1][0]
    p = on_him(rig, loc)
    pelvis, neck = p["pelvis"].translation, p["neck_01"].translation
    back = math.degrees((neck - pelvis).angle(_up()))
    rest = lowest(rig, loc)
    # the glove's own length, not only the trunk under it: it is what he sees
    own = p["head"].to_3x3().col[1].normalized()
    glove = math.degrees(own.angle(_up()))
    c["down_him"] = dict(pelvis=pelvis.z * 100, back=back, glove=glove, rest=rest * 100)
    if back < (65.0 if dead else 55.0) or pelvis.z > 0.45 or rest > 0.05 or neck.y < pelvis.y \
            or glove < (65.0 if dead else 55.0) or own.y < 0.0:
        fails.append("%s: does not lie %s -- the trunk %.0f deg back, the glove %.0f, the pelvis %.0f cm up, the glove %.0f cm off the floor" % (
            c["name"], "dead" if dead else "down", back, glove, pelvis.z * 100, rest * 100))


def _up():
    from mathutils import Vector
    return Vector((0.0, 0.0, 1.0))


def verify(rig, made, fails):
    """Every glove clip on his own body: nothing of the glove under the floor,
    and each move's own shape."""
    mine = [(c, frames) for c, _a, frames in made if is_glove(c)]
    by = {c["move"]: frames for c, frames in mine}
    deepest = 0.0
    for c, frames in mine:
        low = min(lowest(rig, loc) for loc, _w in frames)
        c["glove_low_cm"] = low * 100.0
        deepest = min(deepest, low)
        if low < -0.02:
            fails.append("%s: the glove goes through the floor, %.0f cm under it" % (c["name"], -low * 100.0))
        if c["kind"] == "strike" and c["move"] in ("Kick", "Special"):
            kick_check(rig, c, frames, fails)
        if c["kind"] == "combo" and any(m["move"] == "Kick" for m in c["seq"]):
            kick_check(rig, c, frames, fails)
        if is_slam(c):
            slam_check(rig, c, frames, fails)
        if c["kind"] == "guard":
            guard_check(rig, c, frames, fails)
        if c["kind"] == "victory":
            victory_check(rig, c, frames, fails)
        if c["kind"] == "block":
            block_check(rig, c, frames, by, fails)
        if c["kind"] in ("down", "death"):
            down_check(rig, c, frames, fails, dead=c["kind"] == "death")
    for c, frames in mine:
        if "slam" in c:
            s = c["slam"]
            print("        G %s: glove lands %.2f up %.2f ahead, turned %.0f deg, steps %.0f cm" % (
                c["name"], s["up"], s["ahead"], s["turn"], s["step"]))
        if "leg_clear_cm" in c:
            print("        G %s: kicking leg %.0f cm clear of the glove" % (c["name"], c["leg_clear_cm"]))
        if "down_him" in c:
            d = c["down_him"]
            print("        G %s: on the floor, trunk %.0f deg back, pelvis %.0f cm up, glove %.0f cm off it" % (
                c["name"], d["back"], d["pelvis"], d["rest"]))
        if c.get("prop_deg"):
            print("        G %s: trunk held off the floor, %.0f deg at most" % (c["name"], c["prop_deg"]))
    if mine:
        print("        AL-SAQR's glove: %d clips on his own joints, nothing more than %.1f cm into the floor" % (len(mine), -deepest * 100.0))
