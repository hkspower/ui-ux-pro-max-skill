"""AL-SAQR's glove body, as shapes: signed distances on a grid (numpy only).

build_saqr.py builds him from this. Everything that says where a thing is
lives here once -- the asked ellipsoids, the face, the seams, the laces, the
legs -- and the mesh, the weights and the paint all read it, so a seam that
is moved takes its welt, its stitches and its colour with it.

Metres, Z up, he faces -Y, his left is +X.
"""

import math

import numpy as np

# ---------------------------------------------------------------- the shape
# as asked, 2026-12-22: centre, radii
PALM = ((0.0, 0.03, 1.86), (0.43, 0.37, 0.40))
KNUCKLES = ((0.0, 0.03, 2.20), (0.52, 0.43, 0.40))
FINGERS = ((0.0, -0.25, 2.40), (0.45, 0.29, 0.22))     # curled over: his brow
JAW = ((0.0, -0.05, 1.60), (0.35, 0.33, 0.18))
THUMB = ((0.40, -0.02, 1.66), (0.60, -0.14, 1.94), (0.555, -0.29, 2.12))
THUMB_R = (0.150, 0.140, 0.125)
CUFF_Z = (1.07, 1.60)
CUFF_R = 0.325
CUFF_Y = 0.02
TRUNKS_Z = (0.80, 1.21)
HIP, KNEE, ANKLE = (0.175, 0.02, 1.12), (0.19, 0.0, 0.63), (0.195, 0.045, 0.125)
HEIGHT = 2.60

# the face, on the front
EYE = (0.150, 1.980)            # x, z
EYE_R = 0.070                   # the ball
EYE_OPEN = 0.0275               # half the opening's height at the middle
EYE_WIDE = 0.066                # half its width
IRIS_R, PUPIL_R = 0.0300, 0.0125
EYE_TILT = 0.27                 # rise per metre outward of the lids' lines: a frown
NOSE = ((0.000, 2.045, 0.006, 0.031),       # x, z, how far the axis stands off the face, radius
        (0.012, 2.000, 0.040, 0.034),
        (0.032, 1.958, 0.080, 0.039),       # the break: a knot, out to his left
        (0.006, 1.916, 0.098, 0.036),
        (-0.024, 1.874, 0.132, 0.041),      # and back past the middle
        (-0.034, 1.834, 0.132, 0.046))      # the hook's tip
MOUTH_Z = 1.670
MOUTH_W, MOUTH_H = 0.136, 0.050             # half width, half height
MOUTH_DROP = 1.45                           # the corners hang: z falls by this times x^2
SPLIT = ((0.138, 2.134), (0.159, 2.090), (0.184, 2.047))   # x, z: the cut across his left brow
SPLIT_STITCHES = 5

# the leather's panels: the back panel is where this is over 0
BACK_Y, BACK_Z = 0.105, 2.36
FINGER_X = (-0.232, 0.0, 0.232)             # the channels between the four fingers
CUFF_BANDS = ((1.238, 0.020), (1.508, 0.017))   # z, half height
LACE_Z = (1.292, 1.340, 1.388, 1.436)       # the eyelets' rows
LACE_X = 0.052
TONGUE_X = 0.036


# ------------------------------------------------------------- small maths
def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def rot(axis, deg):
    """A rotation matrix about x, y or z."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array({"x": ((1, 0, 0), (0, c, -s), (0, s, c)),
                     "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)),
                     "z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis], np.float32)


def ell(X, Y, Z, c, r, R=None):
    """An ellipsoid's distance (the usual first-order bound)."""
    x, y, z = X - c[0], Y - c[1], Z - c[2]
    if R is not None:
        x, y, z = (R[0, 0] * x + R[1, 0] * y + R[2, 0] * z,
                   R[0, 1] * x + R[1, 1] * y + R[2, 1] * z,
                   R[0, 2] * x + R[1, 2] * y + R[2, 2] * z)
    k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
    k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def cone(X, Y, Z, a, b, r1, r2):
    """A capsule whose radius runs from r1 to r2."""
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    d = b - a
    t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / max(float(d @ d), 1e-12), 0.0, 1.0)
    return np.sqrt((X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 + (Z - a[2] - t * d[2]) ** 2) - (r1 + (r2 - r1) * t)


def chain(X, Y, Z, pts, rad, k=0.0):
    """Capsules end to end. Many short ones with k 0 make a smooth rope; a
    blend over a joint that hardly bends would swell it into a ring."""
    d = None
    for i in range(len(pts) - 1):
        e = cone(X, Y, Z, pts[i], pts[i + 1], rad[i], rad[i + 1])
        d = e if d is None else smin(d, e, k)
    return d


def rope(X, Y, Z, pts, rad, n=18):
    """A round rope through pts, its radius running through rad."""
    return chain(X, Y, Z, spline(pts, n), np.interp(np.linspace(0, len(pts) - 1, n), range(len(pts)), rad))


def spline(pts, n):
    """n points along a Catmull-Rom curve through pts."""
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    m = len(pts) - 1
    for u in np.linspace(0, m, n):
        i = min(int(u), m - 1)
        t = u - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


class Field:
    """A signed distance on a grid, negative inside; shapes are added to the
    part of it they reach."""

    def __init__(self, lo, hi, h):
        self.lo = np.asarray(lo, np.float32)
        self.h = float(h)
        self.n = np.ceil((np.asarray(hi, float) - np.asarray(lo, float)) / h).astype(int) + 1
        self.f = np.full(self.n, 0.5, np.float32)

    def block(self, lo, hi):
        lo = self.lo if lo is None else np.asarray(lo, float)
        hi = self.lo + self.h * self.n if hi is None else np.asarray(hi, float)
        a = np.clip(np.floor((lo - self.lo) / self.h).astype(int), 0, self.n)
        b = np.clip(np.ceil((hi - self.lo) / self.h).astype(int) + 1, 0, self.n)
        ax = [(self.lo[i] + self.h * np.arange(a[i], b[i])).astype(np.float32) for i in range(3)]
        return (tuple(slice(a[i], b[i]) for i in range(3)),
                ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])

    def add(self, fn, lo=None, hi=None, k=0.0):
        s, X, Y, Z = self.block(lo, hi)
        self.f[s] = smin(self.f[s], fn(X, Y, Z), k)

    def cut(self, fn, lo=None, hi=None, k=0.0):
        s, X, Y, Z = self.block(lo, hi)
        self.f[s] = smax(self.f[s], -fn(X, Y, Z), k)

    def keep(self, fn, lo=None, hi=None, k=0.0):
        s, X, Y, Z = self.block(lo, hi)
        self.f[s] = smax(self.f[s], fn(X, Y, Z), k)

    def swell(self, fn, lo=None, hi=None):
        """Move the surface out by fn metres (in where it is negative)."""
        s, X, Y, Z = self.block(lo, hi)
        self.f[s] = self.f[s] - fn(X, Y, Z)

    def at(self, P):
        """The field at points (trilinear)."""
        q = (np.asarray(P, np.float32) - self.lo) / self.h
        i = np.clip(np.floor(q).astype(int), 0, self.n - 2)
        t = np.clip(q - i, 0.0, 1.0)
        out = np.zeros(len(q), np.float32)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                    out += w * self.f[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def grad(self, P, e=None):
        e = e or self.h
        g = np.stack([self.at(P + d) - self.at(P - d) for d in np.eye(3, dtype=np.float32) * e], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def front(self, x, z, y0=-0.75):
        """The first surface met going back (+Y) from y0 at (x, z)."""
        x, z = np.atleast_1d(x).astype(float), np.atleast_1d(z).astype(float)
        y = np.full(len(x), y0)
        for _ in range(400):
            d = self.at(np.stack([x, y, z], 1))
            if (d < 1e-4).all():
                break
            y = y + np.clip(d, 0.0, 0.05) * 0.8
        return y

    def onto(self, P, lift=0.0, steps=12):
        """Points moved along the gradient onto the surface, `lift` off it."""
        P = np.array(P, np.float32)
        for _ in range(steps):
            P -= self.grad(P) * (self.at(P) - lift)[:, None]
        return P

    def mesh(self, close=True):
        """Its surface as quads (surface nets): vertices, faces."""
        f = self.f
        if close:                         # a surface cut by the grid's edge is closed there
            f = f.copy()
            for ax in range(3):
                for i in (0, -1):
                    s = [slice(None)] * 3
                    s[ax] = i
                    f[tuple(s)] = np.maximum(f[tuple(s)], self.h * 0.5)
        inside = f < 0
        c = np.zeros(tuple(self.n - 1), np.uint8)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    c += inside[dx:self.n[0] - 1 + dx, dy:self.n[1] - 1 + dy, dz:self.n[2] - 1 + dz]
        I, J, K = np.nonzero((c > 0) & (c < 8))
        m = len(I)
        corners = [(dx, dy, dz) for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
        vals = np.stack([f[I + a, J + b, K + d] for a, b, d in corners], 1)
        P = np.zeros((m, 3), np.float32)
        cnt = np.zeros(m, np.float32)
        for a in range(8):
            for b in range(a + 1, 8):
                ca, cb = np.array(corners[a]), np.array(corners[b])
                if np.abs(ca - cb).sum() != 1:
                    continue
                va, vb = vals[:, a], vals[:, b]
                x = np.nonzero((va < 0) != (vb < 0))[0]
                t = va[x] / (va[x] - vb[x])
                P[x] += ca + t[:, None] * (cb - ca)
                cnt[x] += 1
        P = P / cnt[:, None] + np.stack([I, J, K], 1)
        V = self.lo + self.h * P
        ids = np.full(tuple(self.n - 1), -1, np.int32)
        ids[I, J, K] = np.arange(m)
        faces = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            s0 = [slice(None)] * 3
            s1 = [slice(None)] * 3
            s0[ax], s1[ax] = slice(None, -1), slice(1, None)
            e = inside[tuple(s0)] != inside[tuple(s1)]
            E = np.stack(np.nonzero(e), 1)
            ok = (E[:, u] > 0) & (E[:, v] > 0) & (E[:, u] < self.n[u] - 1) & (E[:, v] < self.n[v] - 1)
            E = E[ok]
            du, dv = np.zeros(3, int), np.zeros(3, int)
            du[u], dv[v] = 1, 1
            q = [ids[tuple((E - o).T)] for o in (du + dv, dv, 0 * du, du)]
            q = np.stack(q, 1)
            low_in = inside[tuple(E.T)]
            q[~low_in] = q[~low_in][:, ::-1]
            faces.append(q)
        return V, np.concatenate(faces)


# --------------------------------------------------------------- the glove
def back_panel(P):
    """Over 0 on the back panel, 0 along its seam (metres)."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    return smin(y - BACK_Y, BACK_Z - z + 0.30 * (y - 0.20), 0.08)


def thumb_seam(P):
    """0 along the thumb's own seam (metres): the plane its bend lies in cuts
    its hide up one side, over the end and down the other."""
    a, b, c = (np.array(q) for q in THUMB)
    n = np.cross(b - a, c - a)
    n = n / np.linalg.norm(n)
    return (P[..., 0] - b[0]) * n[0] + (P[..., 1] - b[1]) * n[1] + (P[..., 2] - b[2]) * n[2]


def glove(h):
    """The whole glove but its loose pieces: Field, and the face's own
    surface before any feature was put on it (a function y(x, z))."""
    F = Field((-0.60, -0.64, 1.02), (0.80, 0.52, 2.70), h)
    for (c, r), k in ((PALM, 0), (KNUCKLES, 0.10), (FINGERS, 0.085), (JAW, 0.085)):
        F.add(lambda X, Y, Z, c=c, r=r: ell(X, Y, Z, c, r), k=k)
    F.body = F.f.copy()                  # without the thumb: what is on the thumb is off this
    # the thumb, its base creased against the palm
    F.add(lambda X, Y, Z: rope(X, Y, Z, THUMB, THUMB_R, 40), (0.18, -0.50, 1.44), (0.80, 0.24, 2.32), k=0.045)
    # the web that ties it to the palm
    F.add(lambda X, Y, Z: ell(X, Y, Z, (0.425, 0.005, 1.80), (0.105, 0.105, 0.17), rot("y", 28)), (0.18, -0.30, 1.50), (0.72, 0.24, 2.10), k=0.05)
    # the cuff: a stuffed tube, a little proud between its bands
    zc, zh = sum(CUFF_Z) / 2, (CUFF_Z[1] - CUFF_Z[0]) / 2

    def cuff(X, Y, Z):
        r = np.sqrt(X ** 2 + (Y - CUFF_Y) ** 2)
        side = r - CUFF_R - 0.006 * np.cos((Z - 1.375) / 0.135 * math.pi / 2) + 0.075 * smooth(1.185, 1.10, Z)
        return smax(side, np.abs(Z - zc) - zh, 0.02)
    F.add(cuff, (-0.40, -0.40, 1.02), (0.40, 0.45, 1.66), k=0.022)
    # nothing over his height
    F.keep(lambda X, Y, Z: Z - HEIGHT, (-0.6, -0.64, 2.5), (0.6, 0.52, 2.70), k=0.03)

    # ---- the leather's channels and creases, before the face
    def channels(X, Y, Z):
        out = np.zeros(np.broadcast(X, Y, Z).shape, np.float32)
        # over the finger roll and the knuckles, dying out down the back
        w = smooth(2.20, 2.32, Z + 0.5 * np.maximum(-Y - 0.30, 0)) * smooth(0.10, -0.06, Y)
        for x0 in FINGER_X:
            bend = x0 * (1.0 + 0.10 * (Y + 0.25))
            out = out - 0.013 * np.exp(-((X - bend) / 0.017) ** 2) * w
        # each finger rounds between its channels: 1 in a channel, -1 at a finger's middle
        lobes = np.cos((X / 0.232) * math.pi * 2)
        out = out + 0.0045 * (0.5 - 0.5 * lobes) * w * smooth(0.47, 0.36, np.abs(X))
        return out
    F.swell(channels, (-0.60, -0.64, 2.05), (0.60, 0.14, 2.70))
    face0 = F.f.copy()

    def face_y(x, z):
        G = Field.__new__(Field)
        G.lo, G.h, G.n, G.f = F.lo, F.h, F.n, face0
        return G.front(x, z)
    face(F, face_y)

    # ---- the panels' welts
    def welt(X, Y, Z):
        P = np.stack(np.broadcast_arrays(X, Y, Z), -1)
        d = back_panel(P)
        keep = smooth(1.60, 1.64, Z)
        # the thumb is one piece of leather: its own seam runs on it instead
        keep = keep * smooth(-0.004, 0.02, rope(X, Y, Z, THUMB, THUMB_R, 8))
        return (0.0065 * np.exp(-(d / 0.0075) ** 2) - 0.004 * np.exp(-((np.abs(d) - 0.016) / 0.005) ** 2)) * keep
    F.swell(welt, (-0.60, -0.30, 1.58), (0.70, 0.52, 2.64))

    def thumb_welt(X, Y, Z):
        d = thumb_seam(np.stack(np.broadcast_arrays(X, Y, Z), -1))
        s, _, _, _ = F.block(*box)
        clear = smooth(0.010, 0.026, F.body[s]) * smooth(0.03, 0.01, np.abs(rope(X, Y, Z, THUMB, THUMB_R, 12)))
        return (0.0050 * np.exp(-(d / 0.0062) ** 2) - 0.0032 * np.exp(-((np.abs(d) - 0.0135) / 0.0045) ** 2)) * clear
    box = ((0.30, -0.50, 1.46), (0.80, 0.20, 2.30))
    F.swell(thumb_welt, *box)
    # the cuff's bands and the slot its laces close
    def bands(X, Y, Z):
        out = np.zeros(np.broadcast(X, Y, Z).shape, np.float32)
        for z0, hh in CUFF_BANDS:
            out = out + 0.007 * smooth(hh + 0.003, hh - 0.003, np.abs(Z - z0))
        near = smooth(0.004, -0.004, np.abs(X) - TONGUE_X) * smooth(0.10, -0.05, Y)
        out = out * smooth(0.372, 0.355, np.sqrt(X ** 2 + (Y - CUFF_Y) ** 2))
        return out * (1 - near) - 0.013 * near * smooth(1.20, 1.21, Z) * smooth(1.50, 1.48, Z)
    F.swell(bands, (-0.40, -0.42, 1.10), (0.40, 0.45, 1.60))
    return F, face_y


def nose_points(face_y):
    pts, rad = [], []
    for x, z, off, r in NOSE:
        pts.append((x, float(face_y(0.0, z)[0]) - off, z))
        rad.append(r)
    P = spline(pts, 24)
    return P, np.interp(np.linspace(0, len(NOSE) - 1, 24), range(len(NOSE)), rad)


def eye_centre(face_y, side):
    x = EYE[0] * side
    return np.array((x, float(face_y(x, EYE[1])[0]) + EYE_R + 0.010, EYE[1]))


def lid_lines(X, side):
    """The upper and the lower lid's height over the eye's middle at x."""
    u = (X * side - EYE[0])
    curve = 1.0 - (u / EYE_WIDE) ** 2
    up = EYE_OPEN * 0.78 * np.maximum(curve, 0.0) ** 0.7 + EYE_TILT * u - 0.001
    lo = -EYE_OPEN * 1.05 * np.maximum(curve, 0.0) ** 0.7 + 0.10 * u - 0.001
    return up, lo


def mouth_shape(X, Z):
    """Under 0 inside the mouth's opening (about metres), and the height
    over the mouth's own middle line."""
    zz = Z - (MOUTH_Z - MOUTH_DROP * X ** 2)
    top = MOUTH_H * (0.88 + 0.34 * np.exp(-((np.abs(X) - 0.060) / 0.030) ** 2))   # a snarl: the lip lifts over the dog teeth
    low = MOUTH_H * 0.95
    hh = np.where(zz > 0, top, low)
    q = np.sqrt((np.abs(X) / MOUTH_W) ** 2.6 + (np.abs(zz) / hh) ** 2.2 + 1e-9)
    r = np.sqrt(X ** 2 + zz ** 2)
    return np.where(q > 1.0, r * (1.0 - 1.0 / q), (q - 1.0) * MOUTH_H * 0.85), zz


def face(F, face_y):
    """The features, on the leather's own surface."""
    for s in (1, -1):
        c = eye_centre(face_y, s)
        ys = c[1] - EYE_R - 0.010
        lo, hi = c - 0.20, c + 0.20
        # the socket: a hollow the brow stands over
        F.cut(lambda X, Y, Z: ell(X, Y, Z, (c[0], ys - 0.014, c[2] + 0.004), (0.084, 0.046, 0.052), rot("y", -14 * s)), lo, hi, k=0.045)
        # the cheek under it
        yc = float(face_y(0.200 * s, 1.872)[0])
        F.add(lambda X, Y, Z: ell(X, Y, Z, (0.200 * s, yc + 0.020, 1.872), (0.105, 0.046, 0.055), rot("z", 24 * s) @ rot("y", 18 * s)),
              lo - 0.1, hi + 0.1, k=0.085)
        # the lids: a shell on the ball, opened between two lines

        def lids(X, Y, Z):
            ball = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2)
            up, low = lid_lines(X, s)
            zz = Z - c[2]
            upper = smax(ball - EYE_R - 0.0125, up - zz, 0.006)
            lower = smax(ball - EYE_R - 0.0095, zz - low, 0.006)
            return np.minimum(upper, lower)
        F.add(lids, lo, hi, k=0.012)
        # the room the ball needs
        F.cut(lambda X, Y, Z: np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - EYE_R - 0.0008, lo, hi, k=0.002)
        # the brow: a thick fold, low at the nose
        q = [(x * s, float(face_y(x * s, z)[0]) - off, z) for x, z, off in
             ((0.030, 2.022, 0.018), (0.095, 2.046, 0.040), (0.180, 2.088, 0.036), (0.285, 2.128, -0.022))]
        F.add(lambda X, Y, Z: rope(X, Y, Z, q, (0.031, 0.042, 0.041, 0.030)), lo - 0.1, hi + 0.15, k=0.045)
        # the bag under the eye
        F.swell(lambda X, Y, Z: 0.0055 * np.exp(-((Z - (c[2] - 0.049 + 0.18 * (X * s - 0.15))) / 0.0085) ** 2 - ((X * s - 0.145) / 0.045) ** 2)
                * smooth(-0.10, -0.25, Y), lo, hi)
    # the frown: two folds between the brows
    F.swell(lambda X, Y, Z: -0.010 * np.exp(-((np.abs(X) - 0.017) / 0.0065) ** 2 - ((Z - 2.062) / 0.034) ** 2) * smooth(-0.1, -0.25, Y),
            (-0.08, -0.60, 1.96), (0.08, 0.0, 2.17))
    # the nose
    P, rad = nose_points(face_y)
    # what it stands on: the same line, wider and half as far out
    base = P.copy()
    base[:, 0] *= 0.5
    base[:, 1] += np.interp(np.linspace(0, len(NOSE) - 1, len(P)), range(len(NOSE)), [v[2] for v in NOSE]) * 0.55 + 0.012
    base[:, 2] = np.maximum(base[:, 2], 1.852)
    F.add(lambda X, Y, Z: chain(X, Y, Z, base, rad * 1.12), (-0.16, -0.62, 1.74), (0.16, 0.0, 2.10), k=0.035)
    F.add(lambda X, Y, Z: chain(X, Y, Z, P, rad), (-0.16, -0.62, 1.74), (0.16, 0.0, 2.10), k=0.026)
    tip = P[-1]
    for s in (1, -1):
        w = (tip[0] * 0.8 + 0.046 * s, tip[1] + 0.060, tip[2] + 0.014)
        F.add(lambda X, Y, Z: ell(X, Y, Z, w, (0.031, 0.056, 0.033), rot("z", 12 * s)), (-0.16, -0.62, 1.74), (0.16, 0.0, 2.0), k=0.030)
    for s in (1, -1):
        n = (tip[0] * 0.8 + 0.036 * s, tip[1] + 0.040, tip[2] - 0.026)
        F.cut(lambda X, Y, Z: ell(X, Y, Z, n, (0.0125, 0.020, 0.018), rot("x", 25)), (-0.16, -0.62, 1.74), (0.16, 0.0, 2.0), k=0.008)
    # the break: a dent across the bridge under its knot
    F.swell(lambda X, Y, Z: -0.0055 * np.exp(-((Z - 1.927 - 0.35 * (X - 0.02)) / 0.006) ** 2) * smooth(-0.36, -0.39, Y),
            (-0.10, -0.62, 1.88), (0.10, -0.30, 1.97))
    # the folds from the nose to the mouth's corners
    for s in (1, -1):
        q = [(0.076 * s, 1.868), (0.120 * s, 1.812), (0.158 * s, 1.742), (0.176 * s, 1.690)]
        q = np.array([(x, float(face_y(x, z)[0]) - 0.002, z) for x, z in q])
        F.cut(lambda X, Y, Z: rope(X, Y, Z, q, (0.004, 0.009, 0.007, 0.001)), (-0.27, -0.62, 1.62), (0.27, 0.0, 1.92), k=0.026)
    # the mouth
    ym = float(face_y(0.0, MOUTH_Z)[0])

    def lip(X, Y, Z):
        d, _ = mouth_shape(X, Z)
        ys = ym + 1.15 * X ** 2
        return np.sqrt((d - 0.010) ** 2 + (0.92 * (Y - ys + 0.004)) ** 2) - 0.0165
    F.add(lip, (-0.26, -0.62, 1.50), (0.26, 0.0, 1.84), k=0.020)

    def hole(X, Y, Z):
        d, _ = mouth_shape(X, Z)
        return smax(d, Y - (ym + 0.135 - 3.0 * X ** 2), 0.03)
    F.cut(hole, (-0.26, -0.62, 1.50), (0.26, 0.0, 1.84), k=0.012)
    # the split in his left brow: a cut, its two edges swollen
    q = split_points(F)
    box = (0.06, -0.62, 1.94), (0.30, -0.2, 2.20)
    line = lambda X, Y, Z: chain(X, Y, Z, spline(q, 13), [0.0] * 13)
    ends = lambda Z: smooth(SPLIT[2][1] - 0.004, SPLIT[2][1] + 0.012, Z) * smooth(SPLIT[0][1] + 0.004, SPLIT[0][1] - 0.012, Z)
    F.swell(lambda X, Y, Z: (0.0062 * np.exp(-((line(X, Y, Z) - 0.0135) / 0.0065) ** 2) - 0.0125 * np.exp(-(line(X, Y, Z) / 0.0052) ** 2)) * ends(Z), *box)


def split_points(F):
    """The split's line on the brow: five points, kept from before it is cut."""
    if not hasattr(F, "split"):
        xz = spline([(a, 0.0, b) for a, b in SPLIT], 7)
        y = F.front(xz[:, 0], xz[:, 2])
        F.split = np.stack([xz[:, 0], y + 0.001, xz[:, 2]], 1)
    return F.split


def tube(pts, rad, sides=8, flat=1.0, up=(0, -1, 0), caps=True):
    """A rope as a mesh: vertices, quads and end fans (as degenerate quads).
    `flat` squeezes it along `up`, the way a lace lies."""
    P = np.asarray(pts, float)
    n = len(P)
    rad = np.broadcast_to(np.asarray(rad, float), (n,))
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    U = np.asarray(up, float)[None] - (T @ np.asarray(up, float))[:, None] * T
    bad = np.linalg.norm(U, axis=1) < 1e-3
    U[bad] = np.cross(T[bad], (1.0, 0.3, 0.2))
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    W = np.cross(T, U)
    a = np.arange(sides) * 2 * math.pi / sides
    V = (P[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] * flat + np.sin(a)[None, :, None] * W[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    j2 = (j + 1) % sides
    Q = np.stack([i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j], -1).reshape(-1, 4)
    if caps:
        tip = np.vstack([P[0] - T[0] * rad[0] * 0.6, P[-1] + T[-1] * rad[-1] * 0.6])
        k = len(V)
        V = np.vstack([V, tip])
        j = np.arange(sides)
        Q = np.vstack([Q, np.stack([np.full(sides, k), (j + 1) % sides, j, j], 1),
                       np.stack([np.full(sides, k + 1), (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides, (n - 1) * sides + (j + 1) % sides], 1)])
    return V, Q


def join(pieces):
    V, Q, k = [], [], 0
    for v, q in pieces:
        V.append(v)
        Q.append(q + k)
        k += len(v)
    return np.concatenate(V), np.concatenate(Q)


def on_cuff(x, z, lift):
    """A point on the cuff's front, `lift` off it."""
    r = CUFF_R + 0.006 * math.cos((z - 1.375) / 0.135 * math.pi / 2) + lift
    return np.array((x, CUFF_Y - math.sqrt(max(r * r - x * x, 0.0)), z))


def laces():
    """The lacing up the cuff's front: crossed rows, a knot at the bottom and
    its two ends over the waistband."""
    out, r = [], 0.0068
    for i in range(len(LACE_Z) - 1):
        for s in (1, -1):
            up = 0.0 if s > 0 else 0.0095
            q = [on_cuff(-LACE_X * s, LACE_Z[i], 0.001), on_cuff(-LACE_X * 0.62 * s, LACE_Z[i] + (LACE_Z[i + 1] - LACE_Z[i]) * 0.19, 0.0085 + up * 0.4),
                 on_cuff(0.0, (LACE_Z[i] + LACE_Z[i + 1]) / 2, 0.0065 + up), on_cuff(LACE_X * 0.62 * s, LACE_Z[i + 1] - (LACE_Z[i + 1] - LACE_Z[i]) * 0.19, 0.0085 + up * 0.4),
                 on_cuff(LACE_X * s, LACE_Z[i + 1], 0.001)]
            out.append(tube(spline(q, 13), r, 7, 0.62))
    # the bar at the top, and the bottom's, tied
    for z in (LACE_Z[-1] + 0.001, LACE_Z[0] - 0.001):
        q = [on_cuff(-LACE_X, z, 0.001), on_cuff(-LACE_X * 0.6, z, 0.0085), on_cuff(0, z, 0.0075), on_cuff(LACE_X * 0.6, z, 0.0085), on_cuff(LACE_X, z, 0.001)]
        out.append(tube(spline(q, 11), r, 7, 0.62))
    z = LACE_Z[0] - 0.004
    k = [on_cuff(0.012 * math.cos(a) * (1.0 + 0.2 * math.sin(2 * a)), z + 0.009 * math.sin(a), 0.016 + 0.005 * math.sin(2 * a)) for a in np.linspace(0, 2 * math.pi, 9)]
    out.append(tube(spline(k, 17), r * 0.98, 7, 0.8))
    for s, l in ((1, 0.100), (-1, 0.078)):
        q = [on_cuff(0.004 * s, z, 0.016), on_cuff(0.022 * s, z - 0.018, 0.018), on_cuff(0.034 * s, z - 0.055, 0.0215), on_cuff(0.030 * s, z - l, 0.0245)]
        out.append(tube(spline(q, 11), np.interp(np.linspace(0, 1, 11), (0, 0.86, 0.88, 1), (r, r, r * 0.72, r * 0.62)), 7, 0.7))
    return join(out)


def eyelets():
    out = []
    for z in LACE_Z:
        for s in (1, -1):
            c = on_cuff(LACE_X * s, z, 0.0015)
            nrm = np.array((c[0], c[1] - CUFF_Y, 0.0))
            nrm /= np.linalg.norm(nrm)
            t = np.cross((0, 0, 1.0), nrm)
            ring = [c + 0.0112 * (math.cos(a) * t + math.sin(a) * np.array((0, 0, 1.0))) for a in np.linspace(0, 2 * math.pi, 15)[:-1]]
            V, Q = tube(ring + ring[:1], 0.0036, 6, 0.8, up=nrm, caps=False)
            out.append((V, Q))
    return join(out)


def stitches(F):
    """The thread that holds the split in his left brow shut: straight bars
    over the cut, a knot on one side, its two ends left short."""
    q = spline(split_points(F), 4 * SPLIT_STITCHES + 1)
    out = []
    for i in range(SPLIT_STITCHES):
        c, d = q[4 * i + 2], q[4 * i + 4] - q[4 * i]
        d = d / np.linalg.norm(d)
        n = np.array((0.10, -0.96, 0.18)) + 0.25 * (i - 2) * np.array((0.02, 0.0, -0.10))
        n = n - d * (n @ d)
        n /= np.linalg.norm(n)
        w = np.cross(d, n) + d * (0.20 if i % 2 else -0.14)
        w /= np.linalg.norm(w)
        # where each end goes in: met from the front, on the swollen edge
        ends = []
        for s in (-1, 1):
            p = c + w * 0.0205 * s
            for _ in range(20):
                p = p - n * float(F.at(p[None])[0]) * 0.8
            ends.append(p)
        a, b = ends
        rise = 0.0042
        p = np.array([a - n * 0.004, a + (b - a) * 0.06 + n * rise * 0.8, (a + b) / 2 + n * (rise + 0.0035), b + (a - b) * 0.06 + n * rise * 0.8, b - n * 0.004])
        out.append(tube(spline(p, 13), 0.0029, 7, 1.0, up=n))
        k = p[1] if i % 2 else p[3]
        out.append(tube(np.array([k - d * 0.0040, k - d * 0.002, k + d * 0.002, k + d * 0.0040]) + n * 0.0012, (0.0024, 0.0042, 0.0042, 0.0024), 7, 0.9, up=n))
        away = (-w if i % 2 else w)
        for e in (0.7, -0.5):
            out.append(tube(np.array([k + n * 0.002, k + n * 0.0065 + away * 0.005 + d * 0.006 * e, k + n * 0.0075 + away * 0.012 + d * 0.012 * e]), 0.0017, 5, 1.0, up=d))
    return join(out)


def gum_shield(face_y, h):
    """The gum shield: a moulded arch on his upper teeth."""
    ym = float(face_y(0.0, MOUTH_Z)[0])
    F = Field((-0.145, ym - 0.01, 1.60), (0.145, ym + 0.14, 1.75), h)

    def arch(X, Y, Z):
        ys = ym + 0.026 + 3.1 * X ** 2
        teeth = 0.0011 * np.abs(np.sin(X / 0.0300 * math.pi)) - 0.0016 * np.exp(-((Z - MOUTH_Z - 0.020 + MOUTH_DROP * X ** 2 * 0.72) / 0.0028) ** 2)
        thick = np.abs(Y - ys - 0.008) / np.sqrt(1 + (6.2 * X) ** 2) - 0.0120 - teeth
        mid = MOUTH_Z + 0.026 - MOUTH_DROP * X ** 2 * 0.72
        edge = 0.0022 * np.abs(np.sin(X / 0.0300 * math.pi))
        tall = np.abs(Z - mid) - 0.0245 - edge
        return smax(smax(thick, tall, 0.008), np.abs(X) - 0.126, 0.01)
    F.add(arch)
    return F


def tongue(face_y, h):
    ym = float(face_y(0.0, MOUTH_Z)[0])
    F = Field((-0.10, ym, 1.58), (0.10, ym + 0.16, 1.68), h)
    F.add(lambda X, Y, Z: ell(X, Y, Z, (0.0, ym + 0.078, 1.628), (0.068, 0.056, 0.020)))
    F.swell(lambda X, Y, Z: -0.004 * np.exp(-(X / 0.007) ** 2))
    return F


# ---------------------------------------------------------------- the legs
def _side(p, s):
    return (p[0] * s, p[1], p[2])


def leg(h):
    """His left leg, bare: Field. The right is its mirror."""
    F = Field((0.03, -0.36, -0.02), (0.38, 0.24, 1.12), h)
    hip, knee, ank = HIP, KNEE, ANKLE
    lerp = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    # thigh
    F.add(lambda X, Y, Z: rope(X, Y, Z, [(0.180, 0.02, 1.10), (0.184, 0.016, 0.92), (0.190, 0.008, 0.73), (0.190, 0.004, 0.62)],
                               (0.128, 0.118, 0.083, 0.068)))
    # knee to ankle
    F.add(lambda X, Y, Z: rope(X, Y, Z, [(0.190, 0.004, 0.62), (0.192, 0.022, 0.47), (0.195, 0.034, 0.30), (0.195, 0.044, 0.12)],
                               (0.066, 0.071, 0.052, 0.045)), k=0.03)
    M = [  # centre, radii, tilt(axis, deg), blend: the muscles, out on what the bones carry
        # quadriceps: the long one down the front, the outer, the inner's teardrop
        ((0.188, -0.084, 0.860), (0.054, 0.050, 0.180), ("x", 3), 0.040),
        ((0.270, -0.024, 0.850), (0.050, 0.074, 0.170), ("y", 5), 0.040),
        ((0.122, -0.052, 0.735), (0.042, 0.052, 0.082), ("y", -10), 0.030),
        # inner thigh
        ((0.098, 0.020, 0.945), (0.052, 0.080, 0.150), ("y", -8), 0.045),
        # hamstrings: two cords of muscle behind
        ((0.228, 0.098, 0.850), (0.048, 0.050, 0.170), ("x", -4), 0.036),
        ((0.146, 0.100, 0.850), (0.046, 0.050, 0.170), ("x", -4), 0.036),
        # calf: the inner head lower and bigger
        ((0.148, 0.076, 0.462), (0.050, 0.058, 0.118), ("x", -4), 0.034),
        ((0.230, 0.072, 0.488), (0.046, 0.054, 0.106), ("x", -4), 0.034),
        # soleus and the shin's own muscle
        ((0.192, 0.060, 0.335), (0.060, 0.044, 0.100), ("x", -4), 0.036),
        ((0.220, -0.024, 0.455), (0.032, 0.036, 0.130), ("x", 6), 0.030),
    ]
    for c, r, t, k in M:
        F.add(lambda X, Y, Z, c=c, r=r, t=t: ell(X, Y, Z, c, r, rot(*t)), np.array(c) - 0.24, np.array(c) + 0.24, k=k)
    # the knee: cap, tendon under it, the shin's head
    F.add(lambda X, Y, Z: ell(X, Y, Z, (0.189, -0.060, 0.640), (0.040, 0.029, 0.045)), (0.05, -0.2, 0.5), (0.33, 0.1, 0.78), k=0.022)
    F.add(lambda X, Y, Z: cone(X, Y, Z, (0.189, -0.058, 0.60), (0.190, -0.044, 0.545), 0.017, 0.019), (0.05, -0.2, 0.45), (0.33, 0.1, 0.7), k=0.022)
    # the back of the knee is a hollow
    F.cut(lambda X, Y, Z: ell(X, Y, Z, (0.190, 0.112, 0.632), (0.034, 0.036, 0.060)), (0.05, 0.0, 0.5), (0.33, 0.24, 0.76), k=0.035)
    # the shin's edge, the heel's cord, the ankle's two knobs
    F.add(lambda X, Y, Z: cone(X, Y, Z, (0.184, -0.040, 0.53), (0.188, 0.002, 0.17), 0.019, 0.016), (0.05, -0.2, 0.1), (0.33, 0.2, 0.62), k=0.026)
    F.add(lambda X, Y, Z: cone(X, Y, Z, (0.194, 0.090, 0.32), (0.196, 0.100, 0.08), 0.019, 0.021), (0.05, -0.1, 0.0), (0.33, 0.24, 0.42), k=0.026)
    F.add(lambda X, Y, Z: ell(X, Y, Z, (0.240, 0.050, 0.120), (0.017, 0.021, 0.024)), (0.15, -0.1, 0.0), (0.34, 0.2, 0.25), k=0.018)
    F.add(lambda X, Y, Z: ell(X, Y, Z, (0.150, 0.036, 0.132), (0.017, 0.022, 0.026)), (0.05, -0.1, 0.0), (0.25, 0.2, 0.25), k=0.018)
    foot(F)
    tape(F)
    return F


TOES = (  # x at the ball, x at the tip, y of the tip, radius
    (0.150, 0.150, -0.292, 0.0205), (0.180, 0.184, -0.288, 0.0150), (0.204, 0.212, -0.274, 0.0140),
    (0.226, 0.237, -0.254, 0.0132), (0.246, 0.259, -0.228, 0.0125))
FOOT_TOP = 0.012


def foot(F):
    lo, hi = (0.03, -0.36, -0.02), (0.38, 0.24, 0.26)
    add = lambda fn, k: F.add(fn, lo, hi, k=k)
    # heel, the arch's inner and outer edge, the ball's pad, the instep
    add(lambda X, Y, Z: ell(X, Y, Z, (0.195, 0.082, 0.046), (0.047, 0.054, 0.047)), 0.030)
    add(lambda X, Y, Z: chain(X, Y, Z, [(0.196, 0.030, 0.110), (0.192, -0.060, 0.082), (0.190, -0.150, 0.050)], (0.044, 0.041, 0.034), 0.03), 0.035)
    add(lambda X, Y, Z: chain(X, Y, Z, [(0.216, 0.060, 0.036), (0.234, -0.060, 0.030), (0.238, -0.170, 0.028)], (0.036, 0.029, 0.027), 0.02), 0.030)
    add(lambda X, Y, Z: chain(X, Y, Z, [(0.172, 0.040, 0.052), (0.158, -0.080, 0.052), (0.156, -0.180, 0.036)], (0.034, 0.026, 0.032), 0.02), 0.030)
    add(lambda X, Y, Z: ell(X, Y, Z, (0.196, -0.180, 0.032), (0.066, 0.052, 0.030)), 0.028)
    # five toes, each two pads
    for i, (xb, xt, yt, r) in enumerate(TOES):
        yb = -0.196 + 0.012 * max(0, i - 1)
        mid = ((xb + xt) / 2, (yb + yt) / 2 + 0.004, r + 0.009)
        add(lambda X, Y, Z: chain(X, Y, Z, [(xb, yb, 0.032), mid, (xt, yt + r, r * 0.98)], (r * 1.12, r * 0.94, r), 0.008), 0.010)
    # flat on the floor, its edge rounded
    F.keep(lambda X, Y, Z: 0.0 - Z, lo, hi, k=0.012)


TAPE_LEG = (0.150, 0.262)            # the wrap up the ankle, z
TAPE_FOOT = (-0.112, -0.030)         # and round the foot, y


def tape_mask(P):
    """1 on the tape: the ankle's wrap, the turn round the foot, and the
    strap that crosses between them. Works on both legs."""
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    wavy = 0.004 * np.sin(np.arctan2(y - 0.045, x - 0.195) * 3.0 + 1.0)
    up = smooth(TAPE_LEG[0] - 0.0015, TAPE_LEG[0] + 0.0015, z + 0.55 * np.minimum(y - 0.045, 0) + wavy) * smooth(TAPE_LEG[1] + 0.0015, TAPE_LEG[1] - 0.0015, z + wavy)
    rnd = smooth(TAPE_FOOT[0] - 0.0015, TAPE_FOOT[0] + 0.0015, y - 0.25 * (z - 0.05)) * smooth(TAPE_FOOT[1] + 0.0015, TAPE_FOOT[1] - 0.0015, y - 0.25 * (z - 0.05)) * smooth(0.13, 0.12, z)
    # over the instep, front of the ankle: from the foot's turn to the leg's
    s = (z - 0.075) * 0.62 - (-(y + 0.045)) * -0.62
    strap = smooth(0.0, 0.004, z - 0.068 + 0.55 * (y + 0.045)) * smooth(0.036, 0.030, y) * smooth(0.200, 0.190, z) * smooth(-0.090, -0.080, y)
    return np.maximum(np.maximum(up, rnd), strap)


def tape(F):
    def lift(X, Y, Z):
        P = np.stack(np.broadcast_arrays(X, Y, Z), -1)
        m = tape_mask(P)
        # turns of tape laid over each other, up the leg
        turn = 0.0011 * (((Z + 0.10 * (X - 0.195)) / 0.026) % 1.0) * smooth(0.13, 0.15, Z)
        return m * (0.0034 + turn)
    F.swell(lift, (0.03, -0.20, 0.0), (0.38, 0.24, 0.30))


# -------------------------------------------------------------- the trunks
WAIST_R = 0.340
HEM = 0.80
CROTCH = 0.955


def trunks(h):
    """His trunks: a thin shell, loose on the thighs."""
    F = Field((-0.44, -0.36, 0.76), (0.44, 0.40, 1.24), h)

    def outer(X, Y, Z, grow=0.0):
        # the hips' barrel, under the waistband, narrowing to the thighs
        zz = np.clip((1.21 - Z) / 0.30, 0.0, 1.0)
        rx = WAIST_R + 0.026 * np.sin(zz * math.pi * 0.62)
        ry = WAIST_R - 0.095 * smooth(0.0, 1.0, zz)
        r = np.sqrt((X / rx) ** 2 + ((Y - CUFF_Y) / ry) ** 2)
        barrel = (r - 1.0) * np.minimum(rx, ry)
        d = smax(barrel, CROTCH + 0.010 - Z, 0.06)
        legs = None
        for s in (1, -1):
            # a leg of the trunks: a cone, wide at its hem, apart from the other
            t = np.clip((1.06 - Z) / 0.26, -0.3, 1.0)
            cx, cy = (0.186 + 0.010 * t) * s, 0.016 - 0.004 * t
            a, b = 0.166 + 0.014 * t, 0.196 - 0.004 * t
            q = np.sqrt(((X - cx) / a) ** 2 + ((Y - cy) / b) ** 2)
            tube = (q - 1.0) * np.minimum(a, b)
            tube = smax(tube, Z - 1.10, 0.05)
            legs = tube if legs is None else smin(legs, tube, 0.010)
        return smin(d, legs, 0.055) - grow

    def folds(X, Y, Z):
        """Cloth: folds that run from the crotch and the hip to the hem."""
        s = np.sign(X)
        a = np.arctan2(Y - 0.016, np.abs(X) - 0.185)
        low = smooth(1.12, 0.90, Z)
        f = 0.0065 * np.sin(a * 5.0 + 7.0 * (Z - 0.8) + 0.7 * s + 1.5 * np.sin(a * 2 + s)) * low
        f = f + 0.0040 * np.sin(a * 9.0 - 11.0 * Z + 1.9 * s) * low
        # drawn in under the waistband
        f = f + 0.0030 * np.sin(np.arctan2(Y - CUFF_Y, X) * 34.0) * smooth(1.10, 1.16, Z) * smooth(1.172, 1.160, Z)
        return f

    def shell(X, Y, Z):
        o = outer(X, Y, Z) - folds(X, Y, Z)
        i = o + 0.010
        hem = HEM + 0.022 * smooth(0.25, 0.36, np.abs(X)) * smooth(0.10, 0.0, np.abs(Y - 0.016))     # a notch at the side seam
        d = smax(o, -i, 0.003)
        d = smax(d, hem - Z, 0.004)
        return smax(d, Z - TRUNKS_Z[1], 0.006)
    F.add(shell)
    # the waistband stands proud, and the hem's stitched edge
    F.swell(lambda X, Y, Z: 0.0055 * smooth(1.166, 1.170, Z) + 0.0018 * smooth(HEM + 0.030, HEM + 0.026, Z))
    return F
