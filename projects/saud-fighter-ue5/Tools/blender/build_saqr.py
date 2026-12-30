#!/usr/bin/env python3
"""AL-SAQR: a giant red kickboxing glove with a face and two legs.

Asked 2026-12-22, in place of the man the hero pipeline built. His name, his
numbers, his stage and his kicks stay; the body is this file's. The shape
is glove_sculpt.py's (signed distances, numpy); here it becomes a mesh on the
project's one skeleton, painted per texel in the colours he was given.

    python3 Tools/blender/build_saqr.py            the maps and the model on disk, checked (needs bpy for the model)
    <bpy python> Tools/blender/build_saqr.py --build [--fast] [--out DIR] [--no-render]
    <bpy python> Tools/blender/build_saqr.py --bite

THE SKELETON IS EVERY MAN'S (62 bones, exported as Saud_Rig), at his own
joints: joints(). His hips, knees and ankles are where they were asked for;
the leg is 1.131 of Saud's, so the head joint is too -- the engine reads a
man's size off its height (SaudIK::BodyScale). The spine is packed into the
cuff, which is what bends; the neck joint is under the jaw, and everything
over it is one stiff glove on the neck and head. The arm bones are there,
inside him, and carry nothing.

HIS NORMAL MAPS ARE DIRECTX (green down), as Unreal reads them and as the
island's animals and the ground are; the men's from the hero pipeline are
OpenGL's. The file the FBX carries is the map as it is; the material in
rigs/Saqr.blend turns the green back for Blender's own light.
"""

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (HERE, os.path.join(ROOT, "Tools", "look")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import glove_sculpt as G  # noqa: E402
import build_primates as PR  # noqa: E402  (its noise, its colour and its atlas helpers; no bpy at import)

NAME = "Saqr"
MODELS = os.path.join(ROOT, "Content", "Models")
TEXTURES = os.path.join(ROOT, "Content", "Textures")
RIGS = os.path.join(HERE, "rigs")
RENDERS = os.path.join(ROOT, "Docs", "renders")

# as asked, sRGB
COLOURS = dict(leather="94282a", seam="58191c", knuckle="a8574a", cuff="a8987c", band="7d1a20",
               trunks="1f2a44", skin="8f6249", tape="b9ad97", iris="d9861a")
# not asked for by number: what is inside a mouth, a shield, an eye
OURS = dict(mouth="4c1d1e", shield="c3b698", tongue="8a3a39", white="c9bfa8", pupil="26201d", eyelet="7c6a4c",
            thread="b59a78", stitch="33211d", nail="ab7d66")

TRIS = dict(glove=43500, leg=8600, trunks=11500)      # the budgets; laces, stitches, shield and eyes are what they are
TOTAL = (72000, 86000)
PARTS = dict(leather=0, lace=1, eyelet=2, stitch=3, shield=4, tongue=5)
SIZES = dict(Glove=4096, Skin=4096, Pants=2048, Eye=1024)
FLOOR_L = 12.0                      # nothing large under this L* (the look's rule)
SABOTAGE = set()

# ------------------------------------------------------------ the skeleton
LEG = 1.131                         # his leg over Saud's
PELVIS = (0.0, 0.020, 1.1262)
SPINE = dict(spine_01=1.230, spine_02=1.335, spine_03=1.440, neck_01=1.545)
HEAD_Z = 1.891
TOE_PIVOT = 0.0275                  # half way up his ball joint, where a man's own is over the floor
LEG_TOP = 0.945                     # the bare leg ends here, inside the trunks (their hem is at 0.80): higher, a raised thigh came through the cloth at the hip


def joints():
    """His joints by build_saud.J's names, metres. The neck and the head lean
    as the canonical ones do and the foot drops from ankle to ball at the
    canonical 16.3 degrees: every clip in the project turns them from there."""
    import build_saud as L
    C = {k: np.array(v[0]) for k, v in L.CANON.items()} if hasattr(L, "CANON") else {k: np.array(v[0]) for k, v in L.J.items()}
    J = {"pelvis": np.array(PELVIS)}
    for k, z in SPINE.items():
        J[k] = np.array((0.0, PELVIS[1], z))
    lean = (C["head"] - C["neck_01"])
    J["head"] = J["neck_01"] + lean * ((2.30 if "tall_spine" in SABOTAGE else HEAD_Z) - J["neck_01"][2]) / lean[2]
    up = C["head_end"] - C["head"]
    J["head_end"] = J["head"] + up * (2.59 - HEAD_Z) / up[2]
    J["jaw"] = J["neck_01"] + (C["jaw"] - C["neck_01"])
    drop = (C["foot_l"] - C["ball_l"])
    slope = 0.0 if "flat_foot" in SABOTAGE else drop[2] / drop[1]
    ankle = np.array(G.ANKLE)
    ball = ankle + np.array((0.0, -0.240, -0.240 * slope))
    # the knee's joint is a few millimetres inside the leg's own knee, on the
    # line from hip to ankle seen from the front: a knee bends in the plane its
    # pole is in, and off it the solver put it 4 mm from where it was posed
    knee, hip = np.array(G.KNEE), np.array(G.HIP)
    knee[0] = hip[0] + (ankle[0] - hip[0]) * (hip[2] - knee[2]) / (hip[2] - ankle[2])
    leg = dict(thigh=hip, calf=knee, foot=ankle, ball=ball, heel=np.array((0.195, 0.122, 0.046)),
               toe=np.array((0.195, -0.285, 0.020)), quad=np.array((0.183, 0.01, 0.875)), calf_belly=np.array((0.192, 0.02, 0.48)))
    for k in C:
        base = k[:-2]
        if not k.endswith("_l"):
            continue
        if base in leg:
            p = leg[base]
        else:                       # the arm hangs off the spine as Saud's does, at his size; it carries no mesh
            p = J["spine_03"] + (C[k] - C["spine_03"]) * LEG
        J[k] = np.array(p, float)
        J[base + "_r"] = J[k] * np.array((-1.0, 1.0, 1.0))
    return J


def set_joints():
    """build_saud.J made his: every tool that reads it after this (the rig,
    its controls, the stances) works at his size. His bare foot is thicker
    under the ball than a shoe is, and rolls about a point that much higher."""
    import build_saud as L
    import rig_full_ik as CR
    CR.TOE_PIVOT = TOE_PIVOT
    if not hasattr(L, "CANON"):
        L.CANON = {k: (v[0].copy(), v[1], v[2]) for k, v in L.J.items()}
    for k, p in joints().items():
        v = L.J[k][0]
        v.x, v.y, v.z = float(p[0]), float(p[1]), float(p[2])


def unset_joints():
    import build_saud as L
    import rig_full_ik as CR
    CR.TOE_PIVOT = 0.0
    for k, v in getattr(L, "CANON", {}).items():
        L.J[k][0].x, L.J[k][0].y, L.J[k][0].z = v[0].x, v[0].y, v[0].z


# the trunk's weights: each bone takes over from the one under it across
# this much either side of its joint
BEND = dict(spine_01=0.075, spine_02=0.070, spine_03=0.065)
# and the chest hands straight over to the head round the neck's joint: the
# neck carries nothing. A look turns the neck and the head apart, and with
# both in the glove its jaw was torn across at the line between them.
HEAD_FROM = (1.455, 1.645)


def torso_weights(P):
    """{bone: weight} by height. The thumb goes with the glove it is sewn to,
    not with the cuff it hangs beside."""
    z = P[:, 2].copy()
    out = np.sqrt(P[:, 0] ** 2 + (P[:, 1] - G.CUFF_Y) ** 2)
    beside = G.smooth(0.365, 0.405, out) * G.smooth(1.42, 1.46, z)
    z = z + (np.maximum(z, HEAD_FROM[1] + 0.01) - z) * beside
    if "face_shears" in SABOTAGE:
        z = SPINE["neck_01"] + (z - SPINE["neck_01"]) * 0.35
    up = [np.ones(len(z))]
    names = ["pelvis", "spine_01", "spine_02", "spine_03", "head"]
    for k in names[1:-1]:
        up.append(G.smooth(SPINE[k] - BEND[k], SPINE[k] + BEND[k], z))
    up.append(G.smooth(*HEAD_FROM, z))
    up.append(np.zeros(len(z)))
    return {k: np.maximum(up[i] - up[i + 1], 0.0) for i, k in enumerate(names)}


def leg_weights(P):
    """The bare leg: thigh, calf, foot, ball. x says whose."""
    J = joints()
    z, y = P[:, 2], P[:, 1]
    thigh = G.smooth(J["calf_l"][2] - 0.075, J["calf_l"][2] + 0.075, z)
    foot = G.smooth(J["foot_l"][2] + 0.052, J["foot_l"][2] - 0.030, z + 0.25 * np.minimum(y - 0.045, 0.0))
    ball = G.smooth(J["ball_l"][1] + 0.026, J["ball_l"][1] - 0.022, y) * foot
    return dict(thigh=thigh, calf=(1 - thigh) * (1 - foot), foot=(1 - thigh) * (foot - ball), ball=(1 - thigh) * ball)


def trunk_weights(P):
    """The trunks: the waist with the cuff in it, each leg with its thigh all
    the way round at the hem, the crotch held by the pelvis."""
    W = torso_weights(P)
    low = G.smooth(G.CROTCH, G.HEM + 0.045, P[:, 2])
    t = G.smooth(1.135, 0.925, P[:, 2]) * G.smooth(0.004 - 0.024 * low, 0.105 - 0.090 * low, np.abs(P[:, 0]))
    W = {k: w * (1 - t) for k, w in W.items()}
    W["thigh_l"] = np.where(P[:, 0] > 0, t, 0.0)
    W["thigh_r"] = np.where(P[:, 0] < 0, t, 0.0)
    return W


# -------------------------------------------------------------- the paint
def lin(name):
    return PR._srgb_lin(COLOURS.get(name) or OURS.get(name) or name)


def lstar(rgb):
    y = (np.asarray(rgb, float) * (0.2126, 0.7152, 0.0722)).sum(-1)
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t, np.float32)[:, None]


def fbm(P, metres, seed=0.0, octaves=2):
    out, amp, tot = 0.0, 1.0, 0.0
    for i in range(octaves):
        out = out + amp * PR.vnoise3((P + 0.37 * (seed + i)) / (metres * 0.5 ** i))
        tot += amp
        amp *= 0.5
    return out / tot


def ridged(P, metres, seed=0.0):
    """0..1, sharp valleys: the creases between a leather's pebbles."""
    return np.abs(2.0 * PR.vnoise3((P + 0.71 * seed) / metres) - 1.0)


def openness(F, P, N):
    """1 in the open, 0 in a crease: the field a little way out."""
    o = 0.0
    for d, w in ((0.010, 0.30), (0.024, 0.30), (0.055, 0.25), (0.110, 0.15)):
        o = o + w * np.clip(F.at(P + N * d) / d, 0.0, 1.0)
    return o


def dashes(s, along, off, wide, gap=0.0092, long=0.0062):
    """A row of thread: 1 on a stitch, 0 between; `off` metres from its line."""
    u = np.abs(((s / gap) % 1.0) - 0.5) * gap
    return G.smooth(long / 2 + 0.0005, long / 2 - 0.0009, u) * G.smooth(wide + 0.0004, wide - 0.0006, np.abs(off)) * along


class Seam:
    """The back panel's seam as a line on the hide, for the thread beside it."""

    def __init__(self, V):
        d = G.back_panel(V)
        keep = (np.abs(d) < 0.0045) & (V[:, 2] > 1.58) & (G.rope(V[:, 0], V[:, 1], V[:, 2], G.THUMB, G.THUMB_R, 8) > 0.012)
        Q = V[keep]
        a = np.arctan2(Q[:, 0], Q[:, 2] - 1.80)
        b = np.digitize(a, np.linspace(-2.9, 2.9, 420))
        ids = np.unique(b)
        pts = np.array([np.median(Q[b == i], 0) for i in ids])
        # the thumb's own hide is over it where they cross; a jump there is walked straight
        self.P = pts
        self.s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])

    def along(self, P):
        out = np.zeros(len(P), np.float32)
        for k in range(0, len(P), 20000):
            q = P[k:k + 20000]
            d2 = ((q[:, None, :] - self.P[None]) ** 2).sum(-1)
            i = d2.argmin(1)
            i = np.clip(i, 1, len(self.P) - 2)
            t = self.P[i + 1] - self.P[i - 1]
            t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            out[k:k + 20000] = self.s[i] + ((q - self.P[i]) * t).sum(1)
        return out


def paint_glove(P, N, part, S):
    """Colour (linear), roughness and relief (metres) of the glove's own
    material. S: the shapes (their fields, the seam's line, the mouth's y)."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    F = S["glove"]
    n = len(P)
    hide = part == PARTS["leather"]
    open_ = openness(F, P, N)
    broad = fbm(P, 0.16, 3.0)
    mid = fbm(P, 0.034, 5.0)
    pebble = 0.62 * ridged(P, 0.0027, 1.0) + 0.38 * ridged(P, 0.0052, 2.0)
    fine = PR.vnoise3(P / 0.0014)
    # ---- the leather
    red, dark, knuckle = lin("leather"), lin("seam"), lin("knuckle")
    c = np.broadcast_to(red, (n, 3)).astype(np.float32).copy()
    bp = G.back_panel(P)
    thumb = G.rope(x, y, z, G.THUMB, G.THUMB_R, 12)
    off_thumb = G.smooth(0.004, 0.012, thumb)
    back = G.smooth(-0.0006, 0.0006, bp) * off_thumb * G.smooth(1.532, 1.536, z)
    c = mix(c, np.broadcast_to(dark, c.shape), back)
    # its welt, piped in the seam's colour, and the channels between the fingers
    piped = G.smooth(0.0088, 0.0066, np.abs(bp)) * off_thumb * G.smooth(1.545, 1.555, z)
    ch = np.min([np.abs(x - x0 * (1.0 + 0.10 * (y + 0.25))) for x0 in G.FINGER_X], 0)
    on_roll = G.smooth(2.235, 2.30, z + 0.5 * np.maximum(-y - 0.30, 0)) * G.smooth(0.07, 0.03, y)
    piped = np.maximum(piped, G.smooth(0.0052, 0.0034, ch) * on_roll * (1 - back))
    ts = G.thumb_seam(P)
    on_thumb = G.smooth(0.016, 0.010, thumb) * G.smooth(0.012, 0.024, S["body_at"](P))
    piped = np.maximum(piped, G.smooth(0.0068, 0.0048, np.abs(ts)) * on_thumb)
    c = mix(c, np.broadcast_to(dark, c.shape), piped)
    # wear: the knuckles scuffed pale, less at the thumb's end, the nose, the brow
    lobe = np.abs(((x / 0.232) % 1.0) - 0.5) * 0.232                     # off the middle of the nearest finger, not off a channel
    k1 = np.exp(-(((z - 2.455) / 0.085) ** 2 + (np.maximum(y + 0.36, 0) / 0.10) ** 2)) * G.smooth(0.094, 0.026, lobe) * G.smooth(0.44, 0.38, np.abs(x)) * G.smooth(-0.10, -0.22, y)
    k2 = np.exp(-((x - 0.55) / 0.10) ** 2 - ((y + 0.38) / 0.07) ** 2 - ((z - 2.17) / 0.09) ** 2) * on_thumb * 0.8
    tip = S["nose"][-1]
    k3 = np.exp(-(((P - (tip + np.array((0, -0.03, 0.005)))) / np.array((0.036, 0.03, 0.036))) ** 2).sum(1)) * 0.8
    worn = G.smooth(0.10, 0.70, np.maximum(np.maximum(k1, k2), k3))      # worn through in the middle, broken at its edge
    scuffed = np.clip(worn * (0.80 + 1.00 * mid) + 0.22 * worn * (fine - 0.5), 0, 1) * (1 - piped)
    c = mix(c, np.broadcast_to(knuckle, c.shape), scuffed * (1 - back))
    # its own unevenness: broad patches, the pebble's valleys darker
    c = c * (0.90 + 0.17 * broad + 0.10 * (mid - 0.5) + 0.060 * (pebble - 0.45))[:, None]
    rough = 0.585 + 0.085 * (broad - 0.5) + 0.070 * (0.5 - pebble) + 0.12 * scuffed + 0.05 * back
    h = 0.00016 * pebble + 0.00055 * (mid - 0.5) - 0.00006 * scuffed * fine
    # ---- the face
    front = G.smooth(-0.16, -0.24, y)
    d, _ = G.mouth_shape(x, z)
    ys = S["ym"] + 1.15 * x ** 2
    lips = np.exp(-((d - 0.010) / 0.0115) ** 2) * front * G.smooth(0.030, 0.010, y - ys) * G.smooth(0.05, 0.03, np.abs(z - G.MOUTH_Z + 1.45 * x ** 2) - 0.045)
    c = c * (1 - 0.30 * lips[:, None] * np.array((0.72, 1.0, 0.95), np.float32))
    rough = rough - 0.06 * lips
    h = h + lips * 0.00028 * (PR.aniso(P, np.broadcast_to(np.array((0, 0.25, 0.97), np.float32), P.shape), 0.03, 0.0042) - 0.5)
    inside = G.smooth(0.003, -0.004, d) * G.smooth(0.004, 0.020, y - ys) * front
    c = mix(c, np.broadcast_to(lin("mouth"), c.shape) * (0.85 + 0.3 * mid)[:, None], inside)
    rough = rough + (0.60 - rough) * inside
    h = h * (1 - inside)
    for s in (1, -1):
        e = S["eyes"][s]
        r = np.linalg.norm(P - e, axis=1)
        lid = G.smooth(G.EYE_R + 0.026, G.EYE_R + 0.013, r) * front
        up, lo = G.lid_lines(x, s)
        rim = np.minimum(np.abs(z - e[2] - up), np.abs(z - e[2] - lo))
        c = c * (1 - 0.20 * lid)[:, None]
        c = mix(c, np.broadcast_to(dark, c.shape), G.smooth(0.0075, 0.0025, rim) * lid * 0.85)
        h = h + lid * 0.00022 * (PR.aniso(P, np.broadcast_to(np.array((0.95, 0.1, 0.3 * s), np.float32), P.shape), 0.03, 0.0030) - 0.5)
    for s in (1, -1):
        q = P - np.array((tip[0] * 0.8 + 0.036 * s, tip[1] + 0.040, tip[2] - 0.026))
        c = mix(c, np.broadcast_to(lin("mouth"), c.shape), G.smooth(1.25, 0.8, np.sqrt((q[:, 0] / 0.0125) ** 2 + (q[:, 1] / 0.02) ** 2 + (q[:, 2] / 0.018) ** 2)))
    # the split: raw, pink at its edges, dark down the middle
    q = np.full(n, 1.0, np.float32)
    lo, hi = S["split"].min(0) - 0.03, S["split"].max(0) + 0.03
    near = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
    for k in range(0, len(near), 200000):
        i = near[k:k + 200000]
        q[i] = np.linalg.norm(P[i][:, None, :] - S["split"][None], axis=2).min(1)
    c = mix(c, np.broadcast_to(knuckle * 0.92, c.shape), G.smooth(0.017, 0.010, q) * 0.75)
    c = mix(c, np.broadcast_to(lin("mouth"), c.shape), G.smooth(0.0058, 0.0034, q))
    # ---- the cuff: heavy canvas, two bands, sewn to the glove at its top
    rr = np.sqrt(x ** 2 + (y - G.CUFF_Y) ** 2)
    on_cuff = G.smooth(1.5355, 1.5345, z) * G.smooth(0.378, 0.372, rr)
    a = np.arctan2(x, -(y - G.CUFF_Y)) * G.CUFF_R
    warp, weft = np.abs(np.sin(a / 0.0032 * math.pi)), np.abs(np.sin(z / 0.0032 * math.pi))
    over = ((np.floor(a / 0.0032) + np.floor(z / 0.0032)) % 2)
    weave = np.where(over > 0.5, warp ** 0.6, weft ** 0.6)
    canvas = lin("cuff") * (0.92 + 0.16 * broad + 0.10 * (weave - 0.55) + 0.08 * (mid - 0.5))[:, None]
    grubby = np.clip(G.smooth(0.45, 0.80, fbm(P, 0.07, 9.0)) * 0.30 + 0.35 * (1 - open_), 0, 0.6)
    canvas = canvas * (1 - grubby[:, None] * np.array((0.42, 0.50, 0.62), np.float32))
    band = np.zeros(n, np.float32)
    for z0, hh in G.CUFF_BANDS:
        band = np.maximum(band, G.smooth(hh + 0.0012, hh - 0.0002, np.abs(z - z0)))
    slot = G.smooth(0.004, -0.001, np.abs(x) - G.TONGUE_X) * G.smooth(0.0, -0.05, y) * G.smooth(1.200, 1.206, z) * G.smooth(1.502, 1.496, z)
    band = band * (1 - slot)
    c = mix(c, canvas, on_cuff)
    c = mix(c, lin("band") * (0.90 + 0.20 * broad + 0.06 * (pebble - 0.5))[:, None], on_cuff * band)
    c = mix(c, canvas * np.array((0.60, 0.58, 0.56), np.float32), on_cuff * slot)
    plain = on_cuff * (1 - band)
    rough = rough + (0.86 - rough) * plain + (0.62 - rough) * on_cuff * band
    h = h * (1 - plain) + plain * 0.00026 * weave
    # ---- thread
    rows = np.zeros(n, np.float32)
    near = np.nonzero(hide & (np.abs(np.abs(bp) - 0.0165) < 0.0035) & (off_thumb > 0.5) & (z > 1.55))[0]
    if len(near):
        rows[near] = dashes(S["seam"].along(P[near]), 1.0, np.abs(bp[near]) - 0.0165, 0.0013)
    arc = np.arctan2(z - 2.36, -(y + 0.10)) * 0.32
    rows = np.maximum(rows, dashes(arc, on_roll * (1 - back), ch - 0.0105, 0.0012))
    ta = S["thumb_s"](P)
    rows = np.maximum(rows, dashes(ta, on_thumb, np.abs(ts) - 0.0115, 0.0012))
    ring = np.arctan2(x, -(y - G.CUFF_Y)) * 0.33
    for z0, hh in G.CUFF_BANDS:
        rows = np.maximum(rows, dashes(ring, on_cuff * (1 - slot), np.abs(z - z0) - (hh - 0.0045), 0.0012))
    rows = np.maximum(rows, dashes(ring, on_cuff * 0 + G.smooth(0.378, 0.372, rr), z - 1.5455, 0.0012) * G.smooth(1.540, 1.543, z))
    c = mix(c, np.broadcast_to(lin("thread"), c.shape) * (0.72 + 0.4 * fine)[:, None], rows * 0.92)
    rough = rough + (0.80 - rough) * rows
    h = h + 0.00055 * rows
    # ---- dirt where hands do not reach, and the light a crease loses
    shut = np.clip(1.0 - open_, 0, 1)
    c = c * (1 - 0.46 * (shut * hide)[:, None] * np.array((0.86, 1.0, 1.0), np.float32))
    # ---- the loose pieces
    def piece(name, col, r, tex=None, relief=0.0):
        nonlocal c, rough, h
        m = part == PARTS[name]
        if m.any():
            t = np.ones(n, np.float32) if tex is None else tex
            c[m] = (np.asarray(col, np.float32) * t[:, None])[m]
            rough[m] = r
            h[m] = (relief * (t - t[m].mean()))[m]
    twist = 0.86 + 0.24 * np.abs(np.sin((x + z * 1.3 + y) / 0.0030 * math.pi)) - 0.10 * (1 - mid)
    piece("lace", lin("tape"), 0.86, twist, 0.0006)
    piece("eyelet", lin("eyelet"), 0.50, 0.85 + 0.3 * mid)
    piece("stitch", lin("stitch"), 0.80, 0.85 + 0.3 * fine)
    zz = z - (G.MOUTH_Z + 0.026 - G.MOUTH_DROP * x ** 2 * 0.72)
    piece("shield", lin("shield"), 0.50, 0.96 + 0.08 * mid - 0.26 * G.smooth(0.012, 0.026, zz) - 0.12 * np.exp(-((zz + 0.006) / 0.0022) ** 2))
    piece("tongue", lin("tongue"), 0.46, 0.85 + 0.3 * mid)
    if "gloss" in SABOTAGE:
        rough = rough * 0.45
    if "black" in SABOTAGE:
        c = np.where((back > 0.5)[:, None], c * 0.25, c)
    return c.astype(np.float32), np.clip(rough, 0.04, 1).astype(np.float32), h.astype(np.float32)


def paint_skin(P, N, part, S):
    """The legs: his skin, his veins, the tape, the nails."""
    Q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)
    x, y, z = Q.T
    F = S["leg"]
    Nq = N * np.stack([np.sign(P[:, 0]), np.ones(len(P)), np.ones(len(P))], 1)
    open_ = openness(F, Q, Nq)
    broad, mid = fbm(P, 0.11, 2.0), fbm(P, 0.022, 4.0)
    fine = PR.vnoise3(P / 0.0011)
    pore = ridged(P, 0.0016, 3.0)
    c = np.broadcast_to(lin("skin"), P.shape).astype(np.float32).copy()
    # blood near the surface: the knees, the heels, the toes; and mottling
    red = np.exp(-((z - 0.635) / 0.050) ** 2) * G.smooth(-0.02, -0.06, y) + G.smooth(-0.20, -0.27, y) * G.smooth(0.10, 0.05, z) + G.smooth(0.09, 0.12, y) * G.smooth(0.10, 0.06, z)
    c = c * (1 + (0.16 * red + 0.10 * (mid - 0.5))[:, None] * np.array((0.9, -0.55, -0.45), np.float32))
    c = c * (0.93 + 0.14 * broad + 0.05 * (fine - 0.5) + 0.05 * (pore - 0.5))[:, None]
    # veins down the inside of the calf and over the foot
    lines = np.abs(PR.vnoise3((P + 0.012 * np.stack([mid, broad, mid], 1)) / np.array((0.030, 0.030, 0.085), np.float32)) - 0.5) * 2
    where = G.smooth(0.56, 0.48, z) * G.smooth(0.27, 0.33, z) * G.smooth(0.0, 0.03, y) + G.smooth(0.05, 0.08, z) * G.smooth(-0.04, -0.09, y) * G.smooth(-0.20, -0.16, y)
    vein = G.smooth(0.085, 0.02, lines) * np.clip(where, 0, 1)
    c = c * (1 - 0.10 * vein[:, None] * np.array((1.0, 0.35, 0.25), np.float32))
    h = 0.00007 * pore + 0.00050 * vein + 0.00022 * (mid - 0.5)
    rough = 0.560 + 0.060 * (broad - 0.5) + 0.05 * (0.5 - pore) + 0.05 * red
    # the sole, thicker and paler; the nails
    sole = G.smooth(0.016, 0.006, z)
    c = mix(c, c * np.array((1.10, 1.02, 0.95), np.float32), sole)
    for xb, xt, yt, r in G.TOES:
        p = np.sqrt(((x - xt) / (r * 0.74)) ** 2 + ((y - (yt + r * 0.62)) / (r * 0.86)) ** 2)
        nail = G.smooth(1.05, 0.92, p) * G.smooth(r * 1.15, r * 1.45, z) * G.smooth(0.15, 0.45, Nq[:, 2])
        c = mix(c, np.broadcast_to(lin("nail"), c.shape) * (0.95 + 0.1 * mid)[:, None], nail * 0.9)
        rough = rough + (0.42 - rough) * nail
        h = h + 0.0004 * nail
        c = c * (1 - 0.22 * (G.smooth(1.25, 1.05, p) - G.smooth(1.05, 0.92, p)) * G.smooth(r * 1.1, r * 1.4, z))[:, None]
    # tape: turns laid over each other, grubby at the floor
    m = G.tape_mask(Q)
    turn = ((z + 0.10 * (x - 0.195)) / 0.026) % 1.0
    edge = np.exp(-(np.minimum(turn, 1 - turn) / 0.035) ** 2) * G.smooth(0.135, 0.150, z)
    ang = np.arctan2(y - 0.045, x - 0.195) * 0.055
    cloth = np.abs(np.sin(ang / 0.0011 * math.pi)) * 0.5 + np.abs(np.sin(z / 0.0011 * math.pi)) * 0.5
    tc = lin("tape") * (0.92 + 0.10 * broad + 0.10 * (cloth - 0.5) - 0.24 * edge + 0.10 * (mid - 0.5))[:, None]
    tc = tc * (1 - (0.30 * G.smooth(0.06, 0.012, z) + 0.12 * G.smooth(0.55, 0.8, fbm(P, 0.05, 8.0)))[:, None] * np.array((0.55, 0.65, 0.8), np.float32))
    c = mix(c, tc, m)
    rough = rough + (0.84 - rough) * m
    h = h * (1 - m) + m * (0.00012 * cloth - 0.0004 * edge)
    c = c * (1 - 0.42 * np.clip(1 - open_, 0, 1))[:, None]
    if "gloss" in SABOTAGE:
        rough = rough * 0.45
    return c.astype(np.float32), np.clip(rough, 0.04, 1).astype(np.float32), h.astype(np.float32)


def paint_pants(P, N, part, S):
    """The trunks: navy cloth, a red stripe down each side, a ribbed waist."""
    x, y, z = P.T
    F = S["trunks"]
    # out of the cloth's own thickness the field is short: its openness is taken wide
    out = np.clip(0.4 * F.at(P + N * 0.02) / 0.02 + 0.6 * F.at(P + N * 0.06) / 0.06, 0, 1)
    broad, mid = fbm(P, 0.12, 6.0), fbm(P, 0.03, 7.0)
    a = np.arctan2(y - G.CUFF_Y, x)
    twill = np.abs(np.sin((a * 0.34 + z) / 0.0024 * math.pi))
    c = lin("trunks") * (0.94 + 0.16 * broad + 0.12 * (twill - 0.6) + 0.08 * (mid - 0.5))[:, None]
    rough = 0.72 + 0.06 * (broad - 0.5) + 0.04 * (0.6 - twill)
    h = 0.00012 * twill
    red = lin("band") * (0.92 + 0.16 * broad + 0.08 * (twill - 0.6))[:, None]
    hem = G.HEM + 0.022 * G.smooth(0.25, 0.36, np.abs(x)) * G.smooth(0.10, 0.0, np.abs(y - 0.016))
    below = G.smooth(1.1665, 1.1650, z)
    stripe = G.smooth(0.0262, 0.0250, np.abs(y - 0.016 - 0.05 * (1.0 - z))) * G.smooth(0.20, 0.23, np.abs(x)) * below
    trim = G.smooth(hem + 0.0128, hem + 0.0116, z)
    c = mix(c, red, np.maximum(stripe, trim))
    waist = G.smooth(1.1650, 1.1665, z)
    rib = np.abs(np.sin(a * 0.34 / 0.0052 * math.pi))
    c = c * (1 + waist * (0.30 + 0.30 * (rib - 0.6)))[:, None]
    h = h * (1 - waist) + waist * 0.0005 * rib
    line = np.zeros(len(P), np.float32)
    ring = a * 0.35
    line = np.maximum(line, dashes(ring, 1.0, z - hem - 0.0165, 0.0010, 0.0060, 0.0040))
    line = np.maximum(line, dashes(ring, 1.0, z - 1.1605, 0.0010, 0.0060, 0.0040))
    line = np.maximum(line, dashes(z, G.smooth(0.20, 0.23, np.abs(x)) * below, np.abs(y - 0.016 - 0.05 * (1.0 - z)) - 0.0290, 0.0010, 0.0060, 0.0040))
    c = mix(c, c * 1.9 + 0.012, line * 0.8)
    h = h + 0.0003 * line
    # inside, and in the folds
    c = c * (1 - 0.36 * np.clip(1 - out, 0, 1))[:, None]
    if "gloss" in SABOTAGE:
        rough = rough * 0.45
    return c.astype(np.float32), np.clip(rough, 0.04, 1).astype(np.float32), h.astype(np.float32)


EYE_MAP = 0.47                      # the texture's radius a quarter turn off the gaze


def paint_eye(n):
    """The eye, seen down its own gaze: angle from it is distance from the
    middle of the square."""
    v, u = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1) - 0.5
    r = np.sqrt(u * u + v * v) / EYE_MAP * (math.pi / 2)
    a = np.arctan2(v, u)
    ti, tp = math.asin(G.IRIS_R / G.EYE_R), math.asin(G.PUPIL_R / G.EYE_R)
    X = np.stack([u.ravel(), v.ravel(), np.zeros(n * n, np.float32)], 1)
    ray = np.stack([np.cos(a).ravel(), np.sin(a).ravel(), (r * 0.55).ravel()], 1)
    fib = PR.vnoise3(ray * np.array((13, 13, 3.0), np.float32) + 7).reshape(n, n)
    fib2 = PR.vnoise3(ray * np.array((31, 31, 5.0), np.float32) + 3).reshape(n, n)
    white = np.broadcast_to(lin("white"), (n, n, 3)).astype(np.float32).copy()
    blot = fbm(X, 0.16, 2.0).reshape(n, n)
    white *= (0.92 + 0.16 * blot)[..., None]
    veins = np.abs(PR.vnoise3(X / np.array((0.055, 0.020, 1), np.float32) + 11).reshape(n, n) - 0.5) * 2
    veins = G.smooth(0.10, 0.015, veins) * G.smooth(ti * 1.10, ti * 1.9, r)
    white = white * (1 - 0.55 * veins[..., None] * np.array((0.25, 0.85, 0.85), np.float32))
    white = white * (1 - 0.30 * G.smooth(0.70, 1.15, r)[..., None] * np.array((0.6, 1.0, 1.0), np.float32))
    t = np.clip((r - tp) / (ti - tp), 0, 1)
    iris = lin("iris") * (0.94 + 0.55 * (fib - 0.5) + 0.35 * (fib2 - 0.5) + 0.10 * (t - 0.5))[..., None]
    iris = iris * (1 - 0.62 * G.smooth(0.84, 1.0, t))[..., None] * (1 - 0.35 * G.smooth(0.14, 0.0, t))[..., None]
    c = white + (iris - white) * G.smooth(ti * 1.030, ti * 0.985, r)[..., None]
    c = c + (lin("pupil") - c) * G.smooth(tp * 1.05, tp * 0.93, r)[..., None]
    rough = 0.30 + 0.05 * blot
    return c.astype(np.float32), rough.astype(np.float32)


# ====================================================================== mesh
class Saqr:
    def __init__(self, fast=False, out=None, coarse=None):
        """`fast`: 1K maps and a coarser field. `out`: a scratch folder in
        place of Content (its Models and Textures/Saqr are made there)."""
        import bpy
        self.bpy = bpy
        self.fast = fast
        self.h = coarse or (0.006 if fast else 0.004)
        self.size = {k: max(256, v // 4) if fast else v for k, v in SIZES.items()}
        self.models = os.path.join(out, "Models") if out else MODELS
        self.tex = os.path.join(out, "Textures", NAME) if out else os.path.join(TEXTURES, NAME)
        self.rigs = out or RIGS
        self.t0 = time.time()

    def stamp(self, msg):
        print("%6.1fs  %s" % (time.time() - self.t0, msg), flush=True)

    # ---- shapes
    def shapes(self):
        S = {}
        F, face_y = G.glove(self.h)
        V, Q = F.mesh()
        S["glove"], S["hi"] = F, (V, Q)
        S["ym"] = float(face_y(0.0, G.MOUTH_Z)[0])
        S["eyes"] = {s: G.eye_centre(face_y, s) for s in (1, -1)}
        S["nose"] = G.nose_points(face_y)[0]
        S["split"] = G.spline(G.split_points(F), 60).astype(np.float32)
        S["seam"] = Seam(V)
        body = G.Field.__new__(G.Field)
        body.lo, body.h, body.n, body.f = F.lo, F.h, F.n, F.body
        S["body_at"] = body.at
        rope = G.spline(G.THUMB, 40)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rope, axis=0), axis=1))])
        S["thumb_s"] = lambda P: arc_along(P, rope, arc, G.THUMB_R[1])
        fine = min(self.h, 0.004)
        S["pieces"] = dict(lace=G.laces(), eyelet=G.eyelets(), stitch=G.stitches(F),
                           shield=G.gum_shield(face_y, 0.0045).mesh(), tongue=G.tongue(face_y, 0.0060).mesh())
        S["leg"] = G.leg(fine)
        S["leg_hi"] = S["leg"].mesh()
        S["trunks"] = G.trunks(min(self.h, 0.0035))
        S["trunks_hi"] = S["trunks"].mesh()
        self.S = S
        self.stamp("shapes: glove %d faces, a leg %d, trunks %d" % (len(Q), len(S["leg_hi"][1]), len(S["trunks_hi"][1])))
        return S

    def _obj(self, name, V, Q):
        bpy = self.bpy
        me = bpy.data.meshes.new(name)
        tri = Q[:, 2] == Q[:, 3]
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        loops = np.concatenate([Q[~tri].ravel(), Q[tri][:, :3].ravel()]).astype(np.int32)
        start = np.concatenate([np.arange((~tri).sum()) * 4, (~tri).sum() * 4 + np.arange(tri.sum()) * 3]).astype(np.int32)
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(len(start))
        me.polygons.foreach_set("loop_start", start)
        me.update(calc_edges=True)
        me.validate()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        self._active(o)
        bpy.ops.object.shade_smooth()
        return o

    def _active(self, *objs):
        bpy = self.bpy
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]

    def _co(self, o):
        a = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", a)
        return a.reshape(-1, 3)

    def reduce(self, o, tris, keep=None):
        """Down to `tris` triangles; `keep(P)` in 0..1 says where they stay."""
        bpy = self.bpy
        now = sum(len(p.vertices) - 2 for p in o.data.polygons)
        md = o.modifiers.new("dec", "DECIMATE")
        md.ratio = min(1.0, tris / now)
        md.use_collapse_triangulate = True
        if keep is not None:
            g = o.vertex_groups.new(name="keep")
            w = np.round(np.clip(keep(self._co(o)), 0, 1) * 20) / 20
            for v in np.unique(w):
                g.add(np.nonzero(w == v)[0].tolist(), float(v), "REPLACE")
            md.vertex_group = "keep"
            md.invert_vertex_group = True
            md.vertex_group_factor = 1.0
        self._active(o)
        bpy.ops.object.modifier_apply(modifier="dec")
        o.vertex_groups.clear()
        if "needles" not in SABOTAGE:
            self._blunt(o)
        return sum(len(p.vertices) - 2 for p in o.data.polygons)

    def _blunt(self, o):
        """The reduction leaves needles where a place is flat: three points on
        a line. Where he bends, one turns on edge and shows as a slit in the
        cloth. A needle's long side is turned to the corner next door; one
        with a side too short to turn has that side closed."""
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_degenerate(bm, dist=0.0011, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])

        def thin(a, b, c):
            return (b - a).cross(c - a).length / max((a - b).length_squared, (b - c).length_squared, (c - a).length_squared, 1e-14)
        for turn in range(16):
            done = 0
            for f in list(bm.faces):
                if not f.is_valid or thin(*[v.co for v in f.verts]) > NEEDLE * 1.5:
                    continue
                by = sorted(f.edges, key=lambda e: e.calc_length())
                short, long = by[0], by[-1]
                a, b = short.verts
                if short.calc_length() < 0.004:
                    ring = {e.other_vert(a) for e in a.link_edges} & {e.other_vert(b) for e in b.link_edges}
                    if (len(ring) == 2 and len(short.link_faces) == 2) or turn > 3:     # where the cloth touches itself, last
                        bmesh.ops.pointmerge(bm, verts=[a, b], merge_co=(a.co + b.co) / 2)
                        done += 1
                        continue
                if len(long.link_faces) != 2:
                    continue
                a, b = long.verts
                g = next(x for x in long.link_faces if x is not f)
                c = next(v for v in f.verts if v not in (a, b))
                d = next(v for v in g.verts if v not in (a, b))
                if any(e.other_vert(c) is d for e in c.link_edges):
                    continue
                n1, n2 = (d.co - a.co).cross(c.co - a.co), (b.co - d.co).cross(c.co - d.co)
                was, now = min(thin(a.co, b.co, c.co), thin(a.co, b.co, d.co)), min(thin(a.co, d.co, c.co), thin(d.co, b.co, c.co))
                if now > was * 1.2 and n1.dot(n2) > 0.7 * n1.length * n2.length and bmesh.utils.edge_rotate(long) is not None:
                    done += 1
            if not done and turn > 3:
                break
        seen = {}
        for f in list(bm.faces):       # two faces back to back on the same three points hold nothing: the export drops one
            k = frozenset(f.verts)
            if k in seen:
                bmesh.ops.delete(bm, geom=[f, seen.pop(k)], context="FACES")
            else:
                seen[k] = f
        bm.normal_update()
        bm.to_mesh(o.data)
        bm.free()

    def meshes(self):
        """The four materials' meshes, reduced, their parts marked."""
        S = self.S
        g = self._obj("glove", *S["hi"])

        def keep(P):
            x, y, z = P.T
            face = G.smooth(0.34, 0.26, np.abs(x)) * G.smooth(-0.16, -0.26, y) * G.smooth(1.54, 1.60, z) * G.smooth(2.20, 2.12, z)
            fine = np.zeros(len(P))
            for s in (1, -1):
                fine = np.maximum(fine, G.smooth(0.10, 0.078, np.linalg.norm(P - S["eyes"][s], axis=1)))
            d, _ = G.mouth_shape(x, z)
            fine = np.maximum(fine, G.smooth(0.04, 0.02, np.abs(d)) * G.smooth(-0.2, -0.28, y))
            fine = np.maximum(fine, G.smooth(0.040, 0.022, np.linalg.norm(P[:, None] - S["split"][None, ::6], axis=2).min(1)))
            return 0.22 + 0.50 * face + 0.28 * fine
        n = self.reduce(g, TRIS["glove"], keep)
        pieces = [(g, "leather")]
        for k, (V, Q) in S["pieces"].items():
            o = self._obj(k, V, Q)
            if k in ("shield", "tongue"):
                self.reduce(o, 1500 if k == "shield" else 420)
            pieces.append((o, k))
        for o, k in pieces:
            a = o.data.attributes.new("part", "FLOAT", "POINT")
            a.data.foreach_set("value", np.full(len(o.data.vertices), PARTS[k], np.float32))
        self._active(*[o for o, _ in pieces])
        self.bpy.ops.object.join()
        g.name = "Glove"
        # a leg, and its mirror
        V, Q = S["leg_hi"]
        o = self._obj("Skin", V, Q)
        cut = self._co(o)[:, 2] > (1.10 if "long_leg" in SABOTAGE else LEG_TOP)
        self._delete(o, cut)
        n2 = self.reduce(o, TRIS["leg"] * (3 if "fat" in SABOTAGE else 1), lambda P: 0.30 + 0.45 * G.smooth(0.16, 0.10, P[:, 2]) + 0.25 * G.smooth(-0.18, -0.22, P[:, 1]) * G.smooth(0.12, 0.08, P[:, 2]))
        m = o.copy()
        m.data = o.data.copy()
        self.bpy.context.scene.collection.objects.link(m)
        co = self._co(m)
        co[:, 0] *= -1
        m.data.vertices.foreach_set("co", co.ravel())
        if "inside_out" not in SABOTAGE:
            m.data.flip_normals()
        self._active(o, m)
        self.bpy.ops.object.join()
        t = self._obj("Pants", *S["trunks_hi"])
        n3 = self.reduce(t, TRIS["trunks"])
        for ob in (o, t):
            ob.data.attributes.new("part", "FLOAT", "POINT")
        # the eyes: the front of each ball, its map down its gaze
        eyes = []
        for s in (1, -1):
            V, Q, uv = eye_ball(S["eyes"][s], s)
            e = self._obj("eye", V, Q)
            lay = e.data.uv_layers.new(name="UVMap")
            vi = np.empty(len(e.data.loops), np.int32)
            e.data.loops.foreach_get("vertex_index", vi)
            lay.data.foreach_set("uv", uv[vi].astype(np.float32).ravel())
            e.data.attributes.new("part", "FLOAT", "POINT")
            eyes.append(e)
        self._active(*eyes)
        self.bpy.ops.object.join()
        eyes[0].name = "Eye"
        self.parts = dict(Glove=g, Skin=o, Pants=t, Eye=eyes[0])
        self.stamp("meshes: %s triangles (glove's hide %d, a leg %d, trunks %d)" % (
            sum(sum(len(p.vertices) - 2 for p in q.data.polygons) for q in self.parts.values()), n, n2, n3))
        return self.parts

    def _delete(self, o, mask):
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(mask)[0]], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()

    def unwrap(self):
        bpy = self.bpy
        for k in ("Glove", "Skin", "Pants"):
            o = self.parts[k]
            self._active(o)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode="OBJECT")
            if k == "Glove":
                self._grow_face(o)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.select_all(action="SELECT")
            # fitted by their outlines the charts fill 5 % more of the square, and take minutes
            bpy.ops.uv.pack_islands(rotate=True, margin=0.0022, margin_method="FRACTION", shape_method="AABB" if self.fast else "CONVEX")
            bpy.ops.object.mode_set(mode="OBJECT")
        self.stamp("unwrapped")

    def _grow_face(self, o, by=1.45):
        """The face's charts, bigger: that is where he is looked at."""
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        # charts, by loops that share a vertex and a place
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", vi)
        key = np.round(uv * 1e5).astype(np.int64)
        _, node = np.unique(np.stack([vi, key[:, 0], key[:, 1]], 1), axis=0, return_inverse=True)
        node = node.ravel()
        parent = np.arange(node.max() + 1)

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        ls = np.array([p.loop_start for p in me.polygons])
        lt = np.array([p.loop_total for p in me.polygons])
        for s, t in zip(ls, lt):
            r = find(node[s])
            for q in node[s + 1:s + t]:
                parent[find(q)] = r
        chart = np.array([find(a) for a in range(len(parent))])[node]
        co = self._co(o)[vi]
        face = (np.abs(co[:, 0]) < 0.30) & (co[:, 1] < -0.22) & (co[:, 2] > 1.56) & (co[:, 2] < 2.18)
        for ch in np.unique(chart):
            m = chart == ch
            if face[m].mean() > 0.5:
                mid = uv[m].mean(0)
                uv[m] = mid + (uv[m] - mid) * by
        me.uv_layers.active.data.foreach_set("uv", uv.ravel())

    # ---- the texels
    def _bake(self, o, n, source):
        """Every texel of o's chart as a float: 'Object', 'Normal', or a named
        attribute of the mesh."""
        bpy = self.bpy
        img = bpy.data.images.new("bake", n, n, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        mat = bpy.data.materials.new("bake")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        if source in ("Object", "Normal"):
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(tc.outputs[source], em.inputs["Color"])
        else:
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = source
            nt.links.new(at.outputs["Vector"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        nt.nodes.active = node
        o.data.materials.clear()
        o.data.materials.append(mat)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 1
        sc.cycles.device = "CPU"
        self._active(o)
        bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
        a = np.empty(n * n * 4, np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
        o.data.materials.clear()
        bpy.data.materials.remove(mat)
        return a.reshape(n, n, 4)[..., :3]

    def _tangents(self, o):
        me = o.data
        me.calc_tangents()
        t = np.empty(len(me.loops) * 3, np.float32)
        me.loops.foreach_get("tangent", t)
        s = np.empty(len(me.loops), np.float32)
        me.loops.foreach_get("bitangent_sign", s)
        me.free_tangents()
        a = me.attributes.new("tan3", "FLOAT_VECTOR", "CORNER")
        a.data.foreach_set("vector", t)
        return float((s > 0).mean())

    def textures(self, only=None):
        from PIL import Image
        os.makedirs(self.tex, exist_ok=True)
        if not (only and hasattr(self, "maps")):         # some painted again: the others stay as they are
            self.maps, self.masks, self.region = {}, {}, {}
        fields = dict(Glove=("glove", paint_glove), Skin=("leg", paint_skin), Pants=("trunks", paint_pants))
        for k, (field, fn) in fields.items():
            if only and k not in only:
                continue
            o, n = self.parts[k], self.size[k]
            hand = self._tangents(o)
            pos, nrm, tan = (self._bake(o, n, s) for s in ("Object", "Normal", "tan3"))
            part = self._bake(o, n, "part")[..., 0]
            o.data.attributes.remove(o.data.attributes["tan3"])
            assert not 0.002 < hand < 0.998, "%s's charts are turned over in places (%.3f)" % (k, hand)
            hand = hand > 0.5                                    # (a sliver with no area has no hand)
            mask = np.linalg.norm(nrm, axis=2) > 0.5
            idx = np.nonzero(mask.ravel())[0]
            col, rough, high = np.zeros((n * n, 3), np.float32), np.zeros(n * n, np.float32), np.zeros(n * n, np.float32)
            nts = np.zeros((n * n, 3), np.float32)
            nts[:, 2] = 1.0
            F = self.S[field]
            for i in range(0, len(idx), 1_000_000):
                sl = idx[i:i + 1_000_000]
                P, N, T, pt = pos.reshape(-1, 3)[sl], nrm.reshape(-1, 3)[sl], tan.reshape(-1, 3)[sl], np.round(part.ravel()[sl]).astype(int)
                N = N / np.linalg.norm(N, axis=1, keepdims=True)
                T = T - N * (T * N).sum(1, keepdims=True)
                T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6)
                B = np.cross(N, T) * (1.0 if hand else -1.0)
                # out to the shape itself, and its own normal: what the reduction flattened comes back in the map
                side = np.sign(P[:, 0]) if k == "Skin" else np.ones(len(P), np.float32)
                flip = np.stack([side, np.ones(len(P)), np.ones(len(P))], 1).astype(np.float32)
                hide = pt == 0
                H = F.grad(P * flip, F.h * 0.9) * flip
                ok = hide & ((H * N).sum(1) > 0.35)
                H = np.where(ok[:, None], H, N)
                d = np.where(ok, np.clip(F.at(P * flip), -0.006, 0.006), 0.0)
                P2 = P - H * d[:, None]
                c, r, hh = fn(P2, H, pt, self.S)
                col[sl], rough[sl], high[sl] = c, r, hh
                nts[sl] = np.stack([(T * H).sum(1), (B * H).sum(1), np.maximum((N * H).sum(1), 0.05)], 1)
            col, rough, high, nts = col.reshape(n, n, 3), rough.reshape(n, n), high.reshape(n, n), nts.reshape(n, n, 3)
            col, rough, high, nts = (PR.dilate(a, mask, 16) for a in (col, rough, high, nts))
            area = sum(p.area for p in o.data.polygons)
            texel = math.sqrt(area / max(float(mask.sum()), 1.0))
            d = PR.normal_from_height(high, texel, 1.0) * 2 - 1
            m = np.stack([nts[..., 0] / nts[..., 2] + d[..., 0] / d[..., 2], nts[..., 1] / nts[..., 2] + d[..., 1] / d[..., 2], np.ones((n, n), np.float32)], -1)
            m /= np.linalg.norm(m, axis=2, keepdims=True)
            if "unnormal" in SABOTAGE:
                m[..., 2] *= 0.8
            if "opengl" not in SABOTAGE:
                m[..., 1] *= -1                              # DirectX: green down
            self.masks[k] = mask
            self.region[k] = (pos, np.round(part).astype(int))
            self._write(k, col, rough, m * 0.5 + 0.5)
            self.stamp("%s: %.2f mm a texel, %.0f %% of the square used" % (k, texel * 1000, mask.mean() * 100))
        if not only or "Eye" in only:
            c, r = paint_eye(self.size["Eye"])
            self._write("Eye", c, r, None)
            self.masks["Eye"] = np.ones(r.shape, bool)

    def _write(self, k, col, rough, nrm):
        from PIL import Image
        if "dull" in SABOTAGE and k == "Glove":
            col = col * np.array((0.62, 1.4, 1.4), np.float32)
        srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 1e-9), 1 / 2.4) - 0.055)
        maps = dict(BaseColor=srgb, Roughness=rough)
        if nrm is not None:
            maps["Normal"] = nrm
        self.maps[k] = {}
        for role, a in maps.items():
            a = np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
            self.maps[k][role] = a
            if role == "Roughness":
                a = np.repeat(a[..., None], 3, 2)
            Image.fromarray(np.flipud(a)).save(os.path.join(self.tex, "T_%s_%s_%s.png" % (NAME, k, role)), optimize=not self.fast)

    def material(self, k):
        bpy = self.bpy
        m = bpy.data.materials.new("%s_%s" % (NAME, k))
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        for role in self.maps[k]:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(self.tex, "T_%s_%s_%s.png" % (NAME, k, role)))
            t.image.colorspace_settings.name = "sRGB" if role == "BaseColor" else "Non-Color"
            t.label = role
            if role == "Normal":
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nt.links.new(t.outputs["Color"], nm.inputs["Color"])
                nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
            else:
                nt.links.new(t.outputs["Color"], b.inputs["Base Color" if role == "BaseColor" else "Roughness"])
        if k == "Skin":
            b.inputs["Subsurface Weight"].default_value = 0.6
            b.inputs["Subsurface Radius"].default_value = (0.00367, 0.00137, 0.00068)
            b.inputs["Subsurface Scale"].default_value = 1.0
        return m

    # ---- the rig
    def join(self):
        o = []
        for k in ("Glove", "Skin", "Pants", "Eye"):
            ob = self.parts[k].copy()                    # the parts stay as they are, to be joined again
            ob.data = self.parts[k].data.copy()
            self.bpy.context.scene.collection.objects.link(ob)
            o.append(ob)
            P = self._co(ob).astype(float)
            if k == "Skin":
                w = leg_weights(P)
                w = {"%s_%s" % (b, s): np.where((P[:, 0] > 0) == (s == "l"), v, 0.0) for b, v in w.items() for s in "lr"}
                if "leak" in SABOTAGE:
                    far = (P[:, 0] < 0) & (P[:, 2] < 0.4)
                    w["thigh_l"] = np.where(far, 0.4, w["thigh_l"])
                    for b in ("calf_r", "foot_r", "ball_r"):
                        w[b] = np.where(far, w[b] * 0.6, w[b])
            elif k == "Pants":
                w = trunk_weights(P)
            elif k == "Eye":
                w = {"head": np.ones(len(P))}
            else:
                w = torso_weights(P)
                if "arm_mesh" in SABOTAGE:
                    far = P[:, 0] > 0.60
                    w = {b: np.where(far, 0.0, v) for b, v in w.items()}
                    w["upperarm_l"] = np.where(far, 1.0, 0.0)
            ob.vertex_groups.clear()
            for b, v in w.items():
                hit = np.nonzero(v > 1e-3)[0]
                if not len(hit):
                    continue
                g = ob.vertex_groups.new(name=b)
                q = np.round(v[hit], 3)
                for u in np.unique(q):
                    g.add(hit[q == u].tolist(), float(u), "REPLACE")
            ob.data.materials.clear()
            ob.data.materials.append(self.material(k))
            part = np.empty(len(P), np.float32)
            ob.data.attributes["part"].data.foreach_get("value", part)
            if k == "Glove":
                self.hide = np.nonzero(part == PARTS["leather"])[0]     # first in the joined mesh, so these are its own too
            ob.data.attributes.remove(ob.data.attributes["part"])
        self._active(*o)
        self.bpy.ops.object.join()
        mesh = o[0]
        mesh.name = mesh.data.name = NAME
        self._active(mesh)
        self.bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        self.bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        self.mesh = mesh
        return mesh

    def rig(self):
        import build_saud as L
        from hero import rig_export as R
        jl = hand_joints()
        set_joints()
        rig = L.build_armature()
        rig.name = NAME + "_Rig"
        nf = R.add_finger_bones(rig, jl)
        mesh = self.mesh
        mesh.parent = rig
        md = mesh.modifiers.new("Armature", "ARMATURE")
        md.object = rig
        L.add_ik(rig)
        self.arm = rig
        self.stamp("rigged: %d bones (%d finger)" % (len(rig.data.bones), nf))
        return rig


def hand_joints():
    """The finger joints every man's hand is built on, at his: they hang
    inside him and move nothing, but the skeleton has them. Read before
    set_joints()."""
    import bpy
    import build_saud as L
    from hero import anatomy as A
    from mathutils import Vector
    was = set(bpy.data.objects)
    _, jl = A.hand()
    for o in set(bpy.data.objects) - was:           # the hand itself: he has none
        bpy.data.objects.remove(o, do_unlink=True)
    wrist, his = L.J["hand_l"][0].copy(), Vector(joints()["hand_l"])
    return {k: [his + (Vector(p) - wrist) * LEG for p in v] for k, v in jl.items()}


def arc_along(P, rope, arc, r):
    """How far along the thumb's outline a point is: its rope's length, and on
    round the end."""
    out = np.zeros(len(P), np.float32)
    for k in range(0, len(P), 50000):
        q = P[k:k + 50000]
        d2 = ((q[:, None, :] - rope[None]) ** 2).sum(-1)
        i = np.clip(d2.argmin(1), 1, len(rope) - 2)
        t = rope[i + 1] - rope[i - 1]
        t = t / np.linalg.norm(t, axis=1, keepdims=True)
        v = q - rope[i]
        along = (v * t).sum(1)
        out[k:k + 50000] = arc[i] + np.where(along > 0, np.arcsin(np.clip(along / r, -1, 1)) * r, along)
    return out


def eye_ball(c, s, rings=15, sides=40, reach=80.0):
    """The front of an eye: vertices, faces, and each vertex's place in its
    map. The gaze is ahead, a little down and a little in."""
    g = np.array((-0.06 * s, -1.0, -0.12))
    g /= np.linalg.norm(g)
    u = np.cross((0.0, 0.0, 1.0), -g)
    u /= np.linalg.norm(u)                       # his left on the map's right
    w = np.cross(-g, u)
    V, uv, Q = [c + g * G.EYE_R], [(0.5, 0.5)], []
    for i in range(1, rings + 1):
        th = math.radians(reach) * i / rings
        for j in range(sides):
            a = 2 * math.pi * j / sides
            V.append(c + G.EYE_R * (math.cos(th) * g + math.sin(th) * (math.cos(a) * u + math.sin(a) * w)))
            r = th / (math.pi / 2) * EYE_MAP
            uv.append((0.5 + r * math.cos(a), 0.5 + r * math.sin(a)))
    k = lambda i, j: 1 + (i - 1) * sides + j % sides
    for j in range(sides):
        Q.append((0, k(1, j), k(1, j + 1), k(1, j + 1)))
        for i in range(1, rings):
            Q.append((k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)))
    V, Q = np.array(V), np.array(Q)
    a, b, d = V[Q[0][0]], V[Q[0][1]], V[Q[0][2]]
    if np.cross(b - a, d - a) @ g < 0:
        Q = Q[:, ::-1].copy()
        t = Q[:, 0] == Q[:, 1]
        Q[t] = Q[t][:, [1, 2, 3, 3]]
    return V, Q, np.array(uv)


# ===================================================================== checks
GLTF_SLOTS = ["Saqr_Glove", "Saqr_Skin", "Saqr_Pants", "Saqr_Eye"]
# what each map must show of the colours he was given: (colour, the least share
# of the set's texels nearest it, of its set's own list)
SHOWS = dict(
    Glove=(("leather", 0.25), ("seam", 0.08), ("cuff", 0.08), ("band", 0.010), ("knuckle", 0.004)),
    Skin=(("skin", 0.45), ("tape", 0.05)),
    Pants=(("trunks", 0.45), ("band", 0.02)),
    Eye=(("iris", 0.02),))
NEAR = 14.0                         # a texel this near a colour (Delta E 76) is that colour's
OFF = 4.0                           # and their median may be this far off it
GLOSS = dict(Glove=0.42, Skin=0.40, Pants=0.50, Eye=0.24)     # nothing under this but one texel in fifty
SHOWN_SHARE = 0.03                  # of a set's texels, how many may draw under FLOOR_L


def lab(rgb):
    c = np.asarray(rgb, np.float32)
    M = np.array(((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722), (0.0193, 0.1192, 0.9505)), np.float32)
    t = c @ M.T / np.array((0.95047, 1.0, 1.08883), np.float32)
    f = np.where(t > 216 / 24389, np.cbrt(t), (t * 24389 / 27 + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def handed(m):
    """Over 0 when a normal map's green points down (DirectX), under 0 when it
    points up. The slopes of one surface have no curl; read with the wrong
    hand they have."""
    v = m.astype(np.float32) / 127.5 - 1.0
    z = np.maximum(v[..., 2], 0.05)
    a, b = -v[..., 0] / z, -v[..., 1] / z                      # dh/du and, if green is up, dh/dv (rows run up)
    da, db = np.diff(a, axis=0)[:, :-1], np.diff(b, axis=1)[:-1]
    up, down = np.minimum(np.abs(da - db), 0.5).mean(), np.minimum(np.abs(da + db), 0.5).mean()
    return float((up - down) / max(up + down, 1e-9))


def check_maps(folder, sizes, only=None):
    """The maps on disk: size, colours, gloss, the floor, the normals. Reads
    nothing but the files."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    f = []
    for k, shows in SHOWS.items():
        if only and k not in only:
            continue
        maps = {}
        for role in ("BaseColor", "Roughness") + (("Normal",) if k != "Eye" else ()):
            path = os.path.join(folder, "T_%s_%s_%s.png" % (NAME, k, role))
            if not os.path.isfile(path):
                f.append("%s: no %s" % (k, os.path.basename(path)))
                continue
            maps[role] = np.flipud(np.asarray(Image.open(path)))
            if maps[role].shape[:2] != (sizes[k], sizes[k]):
                f.append("%s: %s is %s, want %d square" % (k, role, maps[role].shape[:2], sizes[k]))
        if len(maps) < (2 if k == "Eye" else 3):
            continue
        step = max(1, sizes[k] // 1024)
        px = maps["BaseColor"][::step, ::step].reshape(-1, 3)
        px = px[px.sum(1) > 0]                          # the ground between the charts
        c = px.astype(np.float32) / 255.0
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        L = lab(c)
        want = {n: lab(lin(n)) for n, _ in shows}
        others = {n: lab(lin(n)) for n in list(COLOURS) + list(OURS)}
        d = np.stack([np.linalg.norm(L - v, axis=1) for v in others.values()], 1)
        first = np.array(list(others))[d.argmin(1)]
        for n, least in shows:
            m = (first == n) & (d.min(1) < NEAR)
            if m.mean() < least:
                f.append("%s: %.1f %% of it is %s's colour, want %.1f" % (k, m.mean() * 100, n, least * 100))
                continue
            off = float(np.linalg.norm(np.median(L[m], 0) - want[n]))
            if off > OFF:
                f.append("%s: the %s is Delta E %.1f off #%s" % (k, n, off, COLOURS[n]))
        dark = float((L[:, 0] < FLOOR_L).mean())
        if dark > SHOWN_SHARE and k != "Eye":
            f.append("%s: %.1f %% of it is under L* %.0f" % (k, dark * 100, FLOOR_L))
        r = maps["Roughness"]
        if r.ndim == 3:
            if (r.max(2) != r.min(2)).any():
                f.append("%s: its roughness is not grey" % k)
            r = r[..., 0]
        r = r[::step, ::step][maps["BaseColor"][::step, ::step].sum(2) > 0] / 255.0
        low = float(np.percentile(r, 2))
        if low < GLOSS[k]:
            f.append("%s: glossy, roughness %.2f at its second percentile (the least is %.2f)" % (k, low, GLOSS[k]))
        if "Normal" in maps:
            m = maps["Normal"]
            v = m[::step, ::step].astype(np.float32) / 127.5 - 1.0
            e = np.abs(np.linalg.norm(v, axis=2) - 1.0)
            if e.mean() > 0.02 or np.percentile(e, 99) > 0.05:
                f.append("%s: its normals are not unit length (%.3f off in the mean)" % (k, e.mean()))
            if handed(m) < 0.02:
                f.append("%s: its normal map's green points up (OpenGL); Unreal reads it down (%.3f)" % (k, handed(m)))
    return f


def check_gltf(path):
    """The model on disk, from its glTF alone."""
    g = json.load(open(path))
    A = g["accessors"]
    f = []
    names = [g["materials"][p["material"]]["name"] for m in g["meshes"] for p in m["primitives"]]
    if sorted(names) != sorted(GLTF_SLOTS):
        f.append("the model's materials are %s" % names)
    tris = sum(A[p["indices"]]["count"] // 3 for m in g["meshes"] for p in m["primitives"])
    if not TOTAL[0] <= tris <= TOTAL[1]:
        f.append("the model is %d triangles, want %d to %d" % (tris, *TOTAL))
    if len(g["skins"][0]["joints"]) != 62:
        f.append("the model has %d joints, want 62" % len(g["skins"][0]["joints"]))
    pos = [A[p["attributes"]["POSITION"]] for m in g["meshes"] for p in m["primitives"]]
    lo, hi = min(a["min"][1] for a in pos), max(a["max"][1] for a in pos)
    if abs(lo) > 0.004 or abs(hi - G.HEIGHT) > 0.012:
        f.append("the model stands from %.3f to %.3f m, want 0 to %.2f" % (lo, hi, G.HEIGHT))
    return f, tris


def mesh_arrays(mesh):
    me = mesh.data
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    names = [g.name for g in mesh.vertex_groups]
    W = np.zeros((len(P), len(names)), np.float32)
    for v in me.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    M = np.empty(len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("material_index", M)
    return P, W, names, T.reshape(-1, 3), M


NEEDLE = 0.05                        # a triangle's height over its long side: under this it is three points on a line


def needles(P, T, longer=0.012):
    """Which triangles are all but a line, and long enough to show."""
    e = P[T]
    side = np.linalg.norm(e - np.roll(e, 1, 1), axis=2).max(1)
    return (np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) < NEEDLE * side ** 2) & (side > longer)


def check_body(s):
    """The built man: his size, his shape, his skeleton, his weights."""
    from mathutils import Vector
    import build_saud as L
    f = []
    P, W, names, T, M = mesh_arrays(s.mesh)
    slots = [m.name for m in s.mesh.data.materials]
    if slots != GLTF_SLOTS:
        f.append("his materials are %s" % slots)
    if not TOTAL[0] <= len(T) <= TOTAL[1]:
        f.append("%d triangles, want %d to %d" % (len(T), *TOTAL))
    # ---- the size and the shape asked for
    if abs(P[:, 2].min()) > 0.004 or abs(P[:, 2].max() - G.HEIGHT) > 0.012:
        f.append("he stands from %.3f to %.3f m, want 0 to %.2f" % (P[:, 2].min(), P[:, 2].max(), G.HEIGHT))
    near = lambda z, d=0.012: np.abs(P[:, 2] - z) < d
    for what, got, want, tol in (
            ("the knuckles' half width", -P[near(2.20), 0].min(), 0.52, 0.015),
            ("the knuckles' back", P[near(2.20), 1].max(), 0.46, 0.015),
            ("the palm's back", P[near(1.86), 1].max(), 0.40, 0.030),
            ("the cuff's radius", np.sqrt(P[near(1.36), 0] ** 2 + (P[near(1.36), 1] - G.CUFF_Y) ** 2).max(), 0.334, 0.022),
            ("the thumb's reach to his left", P[:, 0].max(), 0.742, 0.020),
            ("the fingers' reach", -P[near(2.40), 1].min(), 0.540, 0.015),
            ("the nose's reach", -P[near(1.834, 0.03), 1].min(), 0.518, 0.015)):
        if abs(got - want) > tol:
            f.append("%s is %.3f m, want %.3f" % (what, got, want))
    # ---- which way the faces look: out of the shape they were cut from
    c = P[T].mean(1)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    hide = np.zeros(len(P), bool)
    hide[s.hide] = True                              # its laces and stitches stand on it, facing every way
    for k, field, mat in (("the glove", "glove", 0), ("the legs", "leg", 1), ("the trunks", "trunks", 2)):
        m = (M == mat) & (hide[T].all(1) | (mat != 0))
        q, w = c[m].copy(), n[m]
        if field == "leg":
            w = w * np.stack([np.sign(q[:, 0]), np.ones(len(q)), np.ones(len(q))], 1)
            q[:, 0] = np.abs(q[:, 0])
        F = s.S[field]
        on = np.abs(F.at(q)) < 0.004
        out = ((F.at(q + w * 0.003) - F.at(q - w * 0.003)) > 0)[on].mean()
        if out < 0.985:
            f.append("%s: %.1f %% of the faces look inside out" % (k, (1 - out) * 100))
    thin = needles(P, T)
    if thin.any():
        f.append("%d needles in the mesh (%s), %.0f mm the longest: where he bends one turns on edge and shows as a slit" % (
            thin.sum(), ", ".join("%s %d" % (GLTF_SLOTS[m], (M[thin] == m).sum()) for m in np.unique(M[thin])),
            1000 * np.linalg.norm(P[T[thin]] - np.roll(P[T[thin]], 1, 1), axis=2).max()))
    # ---- the weights
    tot = W.sum(1)
    if (np.abs(tot - 1) > 0.01).any():
        f.append("%d vertices' weights do not add up to 1" % (np.abs(tot - 1) > 0.01).sum())
    arm = [i for i, k in enumerate(names) if k.startswith(("clavicle", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))]
    if arm and (W[:, arm].sum(1) > 0.001).any():
        f.append("%d vertices hang on an arm bone: his arms carry no mesh" % (W[:, arm].sum(1) > 0.001).sum())
    for sd, mine in (("l", P[:, 0] < -0.002), ("r", P[:, 0] > 0.002)):
        other = [i for i, k in enumerate(names) if k in ("thigh_" + sd, "calf_" + sd, "foot_" + sd, "ball_" + sd)]
        bad = mine & (W[:, other].sum(1) > 0.001)
        if bad.any():
            f.append("%d vertices of one leg hang on the other leg" % bad.sum())
    top = P[:, 2] > HEAD_FROM[1] + 0.002
    held = W[top, names.index("head")].min()
    if held < 0.995:
        f.append("the glove over his jaw is not rigid: a vertex is %.0f %% on the head" % (held * 100))
    # ---- the skeleton
    b = s.arm.data.bones
    C = {k: v[0] for k, v in L.CANON.items()}
    size = b["head"].head_local.z / C["head"].z
    if abs(size - LEG) > 0.002:
        f.append("the head joint makes him %.3f of Saud to the engine, and his leg is %.3f" % (size, LEG))
    for k, want, tol in (("thigh_l", G.HIP, 0.001), ("calf_l", G.KNEE, 0.006), ("foot_l", G.ANKLE, 0.001)):
        if (b[k].head_local - Vector(want)).length > tol:
            f.append("%s is at %s, asked at %s" % (k, tuple(round(v, 3) for v in b[k].head_local), want))
    lean = lambda a, c: math.degrees((a[1] - a[0]).angle(c[1] - c[0]))
    for k, e in (("pelvis", "spine_01"), ("spine_01", "spine_02"), ("spine_02", "spine_03"), ("spine_03", "neck_01"), ("neck_01", "head"), ("foot_l", "ball_l")):
        d = lean((b[k].head_local, b[e].head_local), (C[k], C[e]))
        if d > 0.3:
            f.append("%s's pitch is %.1f degrees off the skeleton the clips are struck on" % (k, d))
    # ---- a raised thigh stays inside the cloth
    out = leg_through(P, W, names, T, M, {k: np.array(b[k].head_local) for k in ("pelvis", "thigh_l")})
    if out > 0.02:
        f.append("the raised leg comes through the cloth at %.0f %% of its top" % (out * 100))
    return f


def leg_through(P, W, names, T, M, at, deg=100.0, out=25.0):
    """The left thigh raised `deg` and turned `out`: how much of the bare leg
    just inside the trunks is no longer covered by them."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    R = G.rot("y", -out) @ G.rot("x", -deg)
    legs = [names.index(k) for k in ("thigh_l", "calf_l", "foot_l", "ball_l") if k in names]
    w = W[:, legs].sum(1)[:, None]
    Q = P * (1 - w) + ((P - at["thigh_l"]) @ R.T + at["thigh_l"]) * w
    cloth = BVHTree.FromPolygons([Vector(v) for v in Q], [tuple(map(int, t)) for t in T[M == 2]])
    skin = np.unique(T[M == 1])
    skin = skin[(P[skin, 0] > 0) & (P[skin, 2] > G.HEM + 0.035)]
    axis = np.array((G.HIP[0], G.HIP[1], 0.0))
    d = P[skin] - axis
    d[:, 2] = 0
    d = (d / np.linalg.norm(d, axis=1, keepdims=True)) @ R.T
    bare = [cloth.ray_cast(Vector(Q[i] + v * 0.0005), Vector(v), 0.30)[0] is None for i, v in zip(skin[::3], d[::3])]
    return float(np.mean(bare))


# ===================================================================== export
def green(s, blender):
    """Blender lights a map whose green is up, and his are down. `blender`:
    turned back between the file and the light. Else straight, for export."""
    for m in s.mesh.data.materials:
        nt = m.node_tree
        t = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.label == "Normal"), None)
        if t is None:
            continue
        nm = next(n for n in nt.nodes if n.type == "NORMAL_MAP")
        for n in [n for n in nt.nodes if n.label == "green"]:
            nt.nodes.remove(n)
        if blender:
            v = nt.nodes.new("ShaderNodeVectorMath")
            v.operation, v.label = "MULTIPLY_ADD", "green"
            v.inputs[1].default_value, v.inputs[2].default_value = (1, -1, 1), (0, 1, 0)
            nt.links.new(t.outputs["Color"], v.inputs[0])
            nt.links.new(v.outputs["Vector"], nm.inputs["Color"])
        else:
            nt.links.new(t.outputs["Color"], nm.inputs["Color"])


def renders(s, folder, small=False):
    """The four pictures every man has, in the studio every man stands in."""
    import build_saud as L
    from mathutils import Vector
    rig, mesh = s.arm, s.mesh
    L.build_studio()
    t = G.HEIGHT / 1.80
    k = 1 if small else 2

    def shot(filename, cam, look, lens, res):
        L.add_camera(cam, look_at=Vector(look), lens=lens)
        L.render(os.path.join(folder, "saqr-%s-3d.png" % filename), samples=24 if small else 64, res=(res[0] * k, res[1] * k))
    guard = L.guard_for(NAME.lower())
    targets, poles, report = L.limb_targets(rig, mesh, guard, plant=("l", "r"))
    L.print_pose_report("guard", ("l", "r"), report)
    L.pose(rig, guard, targets, poles, drop=report.get("body_drop", 0.0))
    shot("guard", (1.55 * t, -3.35 * t, 1.24 * t), (0, 0, 0.90 * t), 62, (760, 1000))
    targets, poles, report = L.limb_targets(rig, mesh, L.KICK, plant=("l",))
    L.print_pose_report("kick", ("l",), report)
    L.pose(rig, L.KICK, targets, poles, drop=report.get("body_drop", 0.0))
    shot("kick", (3.00 * t, -2.45 * t, 1.22 * t), (0.14 * t, 0, 0.96 * t), 58, (760, 1000))
    L.mute_ik(rig, True)
    L.pose(rig, {})
    shot("apose", (0.35 * t, -3.60 * t, 1.05 * t), (0, 0, 0.90 * t), 58, (760, 1000))
    shot("face", (1.25, -2.70, 2.02), (0.03, -0.20, 1.93), 78, (760, 760))
    L.mute_ik(rig, False)


def export(s):
    """The animator's file, then what ships, read back."""
    import rig_full_ik as CR
    from hero import rig_export as R
    from hero.pipeline import MANNEQUIN
    bpy = s.bpy
    rig, mesh = s.arm, s.mesh
    os.makedirs(s.models, exist_ok=True)
    CR.build(rig, mesh)
    CR.verify(rig, mesh, scale=LEG)
    s.stamp("control rig verified")
    blend = os.path.join(s.rigs, NAME + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, relative_remap=True, compress=False)
    s.stamp("saved %s" % os.path.relpath(blend, ROOT))
    green(s, False)
    CR.strip_for_export(rig, mesh)
    have = {b.name for b in rig.data.bones}
    f = []
    if have != MANNEQUIN:
        f.append("the export skeleton is not the mannequin's: extra %s, missing %s" % (sorted(have - MANNEQUIN), sorted(MANNEQUIN - have)))
    rig.name, rig.data.name = "Saud_Rig", "SaudSkeleton"
    his = {b.name: np.array(b.head_local) for b in rig.data.bones}
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    gltf, fbx, _ = R.export_all(rig, mesh, s.models, None, s.tex, None, name=NAME)
    if R.gltf_bone_names(gltf) != MANNEQUIN:
        f.append("the glTF's skeleton is not the mannequin's")
    f += check_gltf(gltf)[0]
    # the FBX, which is what Unreal imports
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    back = [o for o in bpy.data.objects if o.type == "MESH"]
    if arm.name != "Saud_Rig" or len(back) != 1:
        f.append("the FBX came back as %s with %d meshes" % (arm.name, len(back)))
    M = arm.matrix_world
    off = max((np.linalg.norm(np.array(M @ arm.data.bones[k].head_local) - p) for k, p in his.items() if k in arm.data.bones), default=9.0)
    if {b.name for b in arm.data.bones} != MANNEQUIN or off > 0.0005:
        f.append("the FBX's bones came back %.1f mm off" % (off * 1000))
    n = sum(len(p.vertices) - 2 for p in back[0].data.polygons)
    if n != tris or [m.name for m in back[0].data.materials] != GLTF_SLOTS:
        f.append("the FBX came back with %d triangles of %d, materials %s" % (n, tris, [m.name for m in back[0].data.materials]))
    s.stamp("exported and read back: %d triangles, 62 bones (%.2f mm off at most), FBX %.2f MB" % (tris, off * 1000, os.path.getsize(fbx) / 1e6))
    return f


def make(fast=False, out=None, coarse=None):
    s = Saqr(fast=fast, out=out, coarse=coarse)
    s.bpy.ops.wm.read_factory_settings(use_empty=True)
    s.shapes()
    s.meshes()
    s.unwrap()
    s.textures()
    s.join()
    s.rig()
    for o in s.parts.values():                      # joined; only the man goes on
        s.bpy.data.objects.remove(o, do_unlink=True)
    return s


BITES = [  # what is broken, the switch, what must be said, what to make again
    ("a shiny man", "gloss", "glossy", "maps"),
    ("the back panel near black", "black", "under L*", "maps"),
    ("the leather washed out", "dull", "leather", "maps"),
    ("normals not unit length", "unnormal", "unit length", "maps"),
    ("green up in the normal map", "opengl", "green points up", "maps"),
    ("the face shears", "face_shears", "not rigid", "body"),
    ("one leg on the other's bones", "leak", "the other leg", "body"),
    ("mesh on an arm bone", "arm_mesh", "arm bone", "body"),
    ("a leg inside out", "inside_out", "inside out", "mesh"),
    ("the leg too long in the trunks", "long_leg", "through the cloth", "mesh"),
    ("too many triangles", "fat", "triangles", "mesh"),
    ("needles left in the mesh", "needles", "needles", "mesh"),
    ("a spine as tall as he is", "tall_spine", "to the engine", "body"),
    ("a level foot bone", "flat_foot", "pitch", "body"),
]


def bite():
    """Every rule broken once, at 512 texels into a scratch folder."""
    import shutil
    import tempfile
    scratch = tempfile.mkdtemp(prefix="saqr_bite_")
    caught = 0
    try:
        s = Saqr(fast=True, out=scratch)
        s.size = {k: 512 for k in SIZES}
        s.bpy.ops.wm.read_factory_settings(use_empty=True)
        s.shapes()

        def again(what):
            if what == "maps":
                s.textures(only=("Glove",))
                return check_maps(s.tex, s.size, only=("Glove",))
            import build_saud as L
            for o in list(s.bpy.data.objects):
                if what == "mesh" or o not in s.parts.values():
                    s.bpy.data.objects.remove(o, do_unlink=True)
            if hasattr(L, "CANON"):
                unset_joints()
            if what == "mesh":
                s.meshes()
                s.unwrap()
                if not getattr(s, "maps", None):
                    s.textures()
            s.join()
            s.rig()
            return check_body(s)
        f = again("mesh") + check_maps(s.tex, s.size)
        if f:
            print("the unbroken man fails, so no sabotage can be counted:\n  " + "\n  ".join(f))
            return 1
        print("  %-34s passes" % "unbroken", flush=True)
        for what, flag, want, stage in BITES:
            SABOTAGE.clear()
            SABOTAGE.add(flag)
            f = again(stage)
            hit = [m for m in f if want in m]
            caught += bool(hit)
            print("  %-34s %s  %s" % (what, "caught" if hit else "MISSED", (hit or f or ["(passed)"])[0]), flush=True)
    finally:
        SABOTAGE.clear()
        shutil.rmtree(scratch, ignore_errors=True)
    print("%d of %d caught" % (caught, len(BITES)))
    return 0 if caught == len(BITES) else 1


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if not ({"--build", "--bite"} & set(args)):
        f, tris = check_gltf(os.path.join(MODELS, NAME + ".gltf"))
        f += check_maps(os.path.join(TEXTURES, NAME), SIZES)
        print("\n".join("MISS " + m for m in f) or "AL-SAQR: the model (%d triangles, 62 joints) and his maps on disk: checks pass" % tris)
        sys.exit(1 if f else 0)
    try:
        import bpy  # noqa: F401
    except ImportError:
        print("--build and --bite run with bpy (pip install bpy)")
        sys.exit(2)
    if "--bite" in args:
        sys.exit(bite())
    out = args[args.index("--out") + 1] if "--out" in args else None
    if "--fast" in args and not out:
        print("--fast makes small maps: give it --out DIR, it does not write to Content")
        sys.exit(2)
    s = make(fast="--fast" in args, out=out)
    f = check_body(s) + check_maps(s.tex, s.size)
    if f:
        print("FAILED:\n  " + "\n  ".join(f))
        if not out:
            sys.exit(1)
    green(s, True)
    if "--no-render" not in args:
        renders(s, out or RENDERS, small="--fast" in args)
        s.stamp("rendered")
    f += export(s)
    print("FAILED:\n  " + "\n  ".join(f) if f else "checks pass: his size and shape, every face outward, the weights, the glove rigid over the jaw, "
          "no mesh on an arm, the skeleton the clips are struck on, the leg inside the cloth, the colours, the gloss, the floor, the normals; read back")
    sys.exit(1 if f else 0)


if __name__ == "__main__":
    main()
