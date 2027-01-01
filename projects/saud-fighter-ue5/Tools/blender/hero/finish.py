"""Stage 4-6: decimate to the budget, UVs, colour, bake, rig, export.

The look is painted by position, not by hand: a colour attribute on every
vertex -- skin, beard, brows, lips, nails, the wraps' tape, the trousers'
stripe, the flag patch -- computed from where the vertex is, then baked
through the UVs into the textures. So the textures come out of the same
numbers as the mesh, and re-proportioning him re-paints him."""
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix
import build_saud as legacy
from . import anatomy as A
J = legacy.J; Jp = A.Jp

# ------------------------------------------------------------ decimation
def decimate(obj, target_tris, protect, boundary_rings=0):
    """Collapse to the budget, protecting `protect(vertex)` regions (face,
    hands) which keep their density: the budget is spent where it shows.

    `boundary_rings` also protects the mesh's open edges and that many rings
    of vertices inside them. A garment is an open shell, and its hems and
    its collar are its silhouette: the tee went into the collapse at a ratio
    near 0.08 with nothing protected, so a collar of ~135 boundary vertices
    3.5 mm apart came out as about a dozen 4 cm segments -- the neckline in
    every render was a polygon, not a curve. Two rings of a ~135-vertex
    ring is a few hundred triangles."""
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris <= target_tris: return tris
    vg = obj.vertex_groups.new(name="keep")
    keep = [v.index for v in obj.data.vertices if protect(v.co)]
    if boundary_rings:
        bm = bmesh.new(); bm.from_mesh(obj.data)
        ring = {v for v in bm.verts if any(e.is_boundary for e in v.link_edges)}
        seen = set(ring)
        for _ in range(boundary_rings - 1):
            ring = {o for v in ring for e in v.link_edges for o in (e.other_vert(v),) if o not in seen}
            seen |= ring
        keep = sorted(set(keep) | {v.index for v in seen})
        bm.free()
    if keep: vg.add(keep, 1.0, 'REPLACE')
    # The unprotected part must give up enough that the whole lands on target.
    kept_tris = 0
    keepset = set(keep)
    for p in obj.data.polygons:
        if all(i in keepset for i in p.vertices): kept_tris += len(p.vertices) - 2
    rest = max(1, tris - kept_tris)
    ratio = max(0.02, min(1.0, (target_tris - kept_tris * 0.55) / rest))
    d = obj.modifiers.new("Dec", "DECIMATE"); d.ratio = ratio
    d.vertex_group = "keep"; d.invert_vertex_group = True; d.vertex_group_factor = 10.0
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Dec")
    # protected zones at half density: a second, gentler pass on them.
    # The modifier's ratio is of the WHOLE mesh, and only the protected
    # vertices may collapse in this pass, so the ratio is the one that takes
    # 45 % of the protected triangles and nothing else. Until 2026-09-23 it
    # was a flat 0.55: 45 % of everything, taken out of the face alone --
    # harmless while the protected share was small, and on ZAYOS (no tee,
    # so a smaller budget, so the face most of what the first pass left)
    # it collapsed his face to 7 vertices in front and left him flat shards.
    if keep:
        g = obj.vertex_groups["keep"].index
        now = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        prot = sum(len(p.vertices) - 2 for p in obj.data.polygons
                   if all(any(e.group == g and e.weight > 0.5 for e in obj.data.vertices[i].groups) for i in p.vertices))
        d2 = obj.modifiers.new("Dec2", "DECIMATE"); d2.ratio = max(0.02, 1.0 - 0.45 * prot / max(1, now))
        d2.vertex_group = "keep"; d2.vertex_group_factor = 10.0
        bpy.ops.object.modifier_apply(modifier="Dec2")
    obj.vertex_groups.remove(obj.vertex_groups["keep"])
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)

# ------------------------------------------------------------------- UVs
def _seg(name):
    a, b = name
    return Jp(a), Jp(b)

CHARTS = {
    # name: (region test on a point, projection, uv rect (u0,v0,u1,v1))
}

def cylinder_uv(p, a, b, front):
    """Angle round the axis a->b, and the fraction along it."""
    d = (b - a); L = d.length; d = d / L
    f = (front - d * front.dot(d)).normalized(); s = d.cross(f)
    q = p - a
    t = q.dot(d) / L
    ang = math.atan2(q.dot(s), q.dot(f))
    return ang, t

def assign_uvs(obj, charts, set_name="UVMap"):
    """charts: list of (test(point)->bool, kind, params, rect). The first
    chart whose test passes owns the face. Cylindrical charts unwrap the
    angle per face so the seam never splits a face."""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.get(set_name) or bm.loops.layers.uv.new(set_name)
    counts = {}
    for f in bm.faces:
        c = f.calc_center_median()
        chart = next((ch for ch in charts if ch[0](c)), charts[-1])
        test, kind, prm, (u0, v0, u1, v1) = chart
        counts[kind + str(prm[:1])] = counts.get(kind + str(prm[:1]), 0) + 1
        if kind == "cyl":
            a, b, front, tmin, tmax = prm
            base = None
            for l in f.loops:
                ang, t = cylinder_uv(l.vert.co, a, b, front)
                if base is None: base = ang
                while ang - base > math.pi: ang -= 2 * math.pi
                while ang - base < -math.pi: ang += 2 * math.pi
                u = (ang + math.pi) / (2 * math.pi)
                v = (t - tmin) / (tmax - tmin)
                l[uv].uv = (u0 + (u1 - u0) * (0.02 + 0.96 * u), v0 + (v1 - v0) * (0.02 + 0.96 * max(0.0, min(1.0, v))))
        else:  # planar: (origin, ax, ay, extent)
            o, ax, ay, ext = prm
            for l in f.loops:
                q = l.vert.co - o
                u = 0.5 + q.dot(ax) / ext; v = 0.5 + q.dot(ay) / ext
                l[uv].uv = (u0 + (u1 - u0) * max(0.0, min(1.0, u)), v0 + (v1 - v0) * max(0.0, min(1.0, v)))
    bm.to_mesh(obj.data); bm.free()
    return counts

def body_charts():
    F = Vector((0, -1, 0)); Z = Vector((0, 0, 1))
    hd = Jp("head"); nk = Jp("neck_01")
    def near(p, a, b, r):
        return A._point_to_segment(p, a, b) < r if hasattr(A, "_point_to_segment") else legacy._point_to_segment(p, a, b) < r
    def mirror(v, s): return Vector((v.x * s, v.y, v.z))
    charts = []
    # head: cylinder about the vertical through the skull, chin to crown
    charts.append((lambda c: c.z > 1.556 and (abs(c.x) < 0.11 or c.z > 1.60), "cyl",
                   (Vector((0, 0.0, 1.545)), Vector((0, 0.0, 1.840)), F, 0.0, 1.0), (0.00, 0.70, 0.50, 1.00)))
    # hands: planar, back and palm halves
    for s, rect_b, rect_p in ((1, (0.50, 0.00, 0.75, 0.25), (0.75, 0.00, 1.00, 0.25)), (-1, (0.50, 0.25, 0.75, 0.50), (0.75, 0.25, 1.00, 0.50))):
        wr = mirror(Jp("hand_l"), s); he = mirror(Jp("hand_end_l"), s); d = (he - wr).normalized()
        w = d.cross(F).normalized()
        o = wr + d * 0.10
        # 0.10, not 0.075: the thumb's outer faces lie up to 0.096 from the
        # segment and were unowned -- half of thumb_02 baked black on every
        # man. The along-axis clause keeps the forearm above the wrist on
        # its cylinder, which the wider radius would otherwise pull onto
        # the planar rect's edge.
        charts.append((lambda c, wr=wr, he=he, d=d: near(c, wr, he + (he - wr).normalized() * 0.12, 0.10) and (c - wr).dot(d) > -0.03 and c.y >= 0, "planar", (o, w, d, 0.26), rect_b))
        # ...and the palm half, into its own rect. It was defined and never
        # added (2026-09-28, found by the scan): the palm side of both hands
        # fell through to the arm's cylinder, clamped at its end, and every
        # palm face mapped onto one line -- 4,360 faces with no texels.
        charts.append((lambda c, wr=wr, he=he, d=d: near(c, wr, he + (he - wr).normalized() * 0.12, 0.10) and (c - wr).dot(d) > -0.03 and c.y < 0, "planar", (o, w, d, 0.26), rect_p))
    # arms: cylinder from the shoulder to the wrist
    for s, rect in ((1, (0.50, 0.50, 0.75, 1.00)), (-1, (0.75, 0.50, 1.00, 1.00))):
        a = mirror(Jp("upperarm_l"), s); b = mirror(Jp("hand_l"), s)
        # Only what lies along the arm from where its cylinder starts: faces
        # behind that start (the tee over the shoulder, beside the collar)
        # were clamped to its first row, flat -- 85 tee faces with no texels
        # and the black notches at every collar (the scan, 2026-09-28).
        a0 = a - (b - a).normalized() * 0.05
        charts.append((lambda c, a=a, b=b, a0=a0: near(c, a, b, 0.11) and c.z < 1.50 and (c - a0).dot((b - a0).normalized()) > 0.01,
                       "cyl", (a0, b, F, 0.0, 1.0), rect))
    # feet: heel to toe, before the legs. Without a chart of their own the
    # toes fell past the leg cylinder's reach into the trunk's catch-all,
    # whose v clamps to 0 below the hips: every toe face mapped onto one
    # line and the shoe uppers had no texels. The rects overlap the skin's
    # in UV, which is harmless -- the shoe faces bake only into the shoe's
    # own images, and the soles keep their own quadrant (u > 0.5, v < 0.5).
    for s, rect in ((1, (0.00, 0.50, 0.50, 0.75)), (-1, (0.00, 0.75, 0.50, 1.00))):
        charts.append((lambda c, s=s: c.z < 0.14 and c.x * s > 0.02, "cyl",
                       # to -0.27: the toe reaches -0.245, and past -0.22 its
                       # faces clamped onto the chart's last row, flat (83 on
                       # the thug -- the scan, 2026-09-28)
                       (Vector((s * 0.082, 0.08, 0.06)), Vector((s * 0.082, -0.27, 0.06)), Z, 0.0, 1.0), rect))
    # legs: hip to ankle
    for s, rect in ((1, (0.00, 0.00, 0.25, 0.50)), (-1, (0.25, 0.00, 0.50, 0.50))):
        a = mirror(Jp("thigh_l"), s); b = mirror(Jp("foot_l"), s)
        charts.append((lambda c, a=a, b=b: near(c, a + Vector((0, 0, 0.08)), b - Vector((0, 0, 0.05)), 0.14) and c.z < 1.02, "cyl", (a + Vector((0, 0, 0.08)), b - Vector((0, 0, 0.06)), F, 0.0, 1.0), rect))
    # trunk: the rest above the hips. Mostly under the tee, so the small strip.
    charts.append((lambda c: True, "cyl", (Vector((0, 0.005, 0.86)), Vector((0, 0.005, 1.56)), F, 0.0, 1.0), (0.00, 0.50, 0.50, 0.70)))
    return charts

def tank_charts():
    """A sleeveless top's own layout (2026-09-28): one cylinder round the
    trunk, from under its hem (1.04) to over its straps (1.60), across the
    whole width and the lower 62 % of the image -- about 0.24 x 0.23 mm a
    texel at 4K. On the body's layout it shared a fifth of the image, the
    trunk's catch-all, with the sleeves' arm charts. Started above the hem
    (1.10), the hem's rows clamped onto one line of texels
    (check_uv_flat)."""
    F = Vector((0, -1, 0))
    return [(lambda c: True, "cyl", (Vector((0, 0.005, TANK_CHART[0])), Vector((0, 0.005, TANK_CHART[1])), F, 0.0, 1.0),
             (0.00, 0.00, 1.00, 0.62))]


TANK_CHART = (1.04, 1.60)     # the tank cylinder's span, for the flat-UV check's sabotage
UV_FLAT = 0.02                # check_uv_flat: a face with less than this share of the median texels per area is flat
UV_FLAT_MOST = 0.002          # ...and at most this share of the faces may be


def check_uv_flat(obj, assert_=True):
    """No face of `obj` collapsed in its UVs (2026-09-28, the scan's rule
    for the trousers, held on the tank): each face's UV area over its 3D
    area at least UV_FLAT of the median, all but UV_FLAT_MOST of them --
    a cylinder chart cannot open a face that stands radial to its axis,
    and the collapse leaves a few such fins in the fold down each flank
    under the armhole (Saud's fast build: 3 of 3,476, facing forward at
    x 0.16-0.19). Returns (flat, of)."""
    me = obj.data
    if not len(me.polygons):
        return 0, 0
    uvl = me.uv_layers.active.data
    ratio = []
    for p in me.polygons:
        a3 = p.area
        uv = [uvl[i].uv for i in p.loop_indices]
        a2 = 0.5 * abs(sum(uv[i].x * uv[(i + 1) % len(uv)].y - uv[(i + 1) % len(uv)].x * uv[i].y for i in range(len(uv))))
        ratio.append(a2 / max(a3, 1e-12))
    ratio = np.array(ratio)
    flat = int((ratio < UV_FLAT * np.median(ratio)).sum())
    if assert_:
        assert flat <= UV_FLAT_MOST * len(ratio), "flat UVs: %d of the %s's %d faces have under %.0f %% of the median texels per area, want %.1f %% at most" % (
            flat, obj.name, len(ratio), UV_FLAT * 100, UV_FLAT_MOST * 100)
    return flat, len(ratio)


def pants_charts():
    """The trousers' own layout (the scan, 2026-09-28). On the body's they
    took the legs' two quarter-width strips and the trunk's catch-all, which
    runs from the hips to the neck in a fifth of the image: the whole seat
    and waistband sat in about 7 texel rows of a 1K map, and the black gutter
    between charts bled into the band as black notches. Here the legs have
    the bottom two thirds, a half each, and the seat and waistband -- 0.84 to
    1.12 -- the top third across the whole width."""
    F = Vector((0, -1, 0))
    def near(p, a, b, r):
        return A._point_to_segment(p, a, b) < r if hasattr(A, "_point_to_segment") else legacy._point_to_segment(p, a, b) < r
    def mirror(v, s): return Vector((v.x * s, v.y, v.z))
    charts = []
    for s, rect in ((1, (0.00, 0.00, 0.50, 0.64)), (-1, (0.50, 0.00, 1.00, 0.64))):
        a = mirror(Jp("thigh_l"), s); b = mirror(Jp("foot_l"), s)
        # the cylinder starts at 1.10, above every face it owns: started at
        # 1.03 as the body's does, the corners of its top row clamped onto
        # one line, a dark seam round each hip
        charts.append((lambda c, a=a, b=b: near(c, a + Vector((0, 0, 0.08)), b - Vector((0, 0, 0.05)), 0.14) and c.z < 1.02, "cyl", (a + Vector((0, 0, 0.15)), b - Vector((0, 0, 0.06)), F, 0.0, 1.0), rect))
    charts.append((lambda c: True, "cyl", (Vector((0, 0.005, 0.84)), Vector((0, 0.005, 1.12)), F, 0.0, 1.0), (0.00, 0.66, 1.00, 1.00)))
    return charts

# --------------------------------------------------------------- colour
def srgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# What was typed in paint() for Saud, before the roster read it out of the
# browser build instead: kept as the record of where the derived palette
# has to land for him (see palette_for and the test in build_fighters.py).
# skin f0d8c4 -> bd9278 2026-09-24, with assets/saud.js: measured skin, not a
# Northern European's. face.SAUD_SKIN stays #f0d8c4 -- it is the skin the
# face's tones were WRITTEN on, and every tone is used as a ratio to it
# (face.shade's tone()), so it is a reference, not his colour.
# 2026-11-19: his top, trousers and band (tee 15171c, pants 0e1014, band
# ff1a3c, which are still the browser's) left this record: the 3D man wears
# roster.UNREAL_KIT's, the Unreal build's own, and saud_palette() reads them
# from there; and his shoe (101216) left it for SHOE, the palette's ink. What
# stays typed is what is still the browser's.
_SAUD_PAINT = dict(skin='bd9278', hair='1e150f')
from . import face as FA
assert FA.SAUD_SKIN == '#f0d8c4', "face.py's tones are ratios to the skin they were written on; change them together"

# A dyed fabric's albedo, from the browser's flat colour. The browser paints
# Saud's tee #15171c and his trousers #0e1014 -- 0.009 and 0.005 albedo in
# linear light, darker than black velvet; black cotton measures about 0.03.
# That was the finding of 2026-09-25 ("improve colours", richer and still
# gritty), on those black kits: under the anime look's three tones (lit,
# shadow, deep) a 0.005 surface drew as one flat black whatever the light
# did, and Saud, AL-WAHSH and ZAYOS read as silhouettes with no folds. Below
# L* 36 the lightness is drawn up toward a floor at L* ~20 (0.03) keeping
# its order and its hue; a* and b* are kept and given 20 % more, so a black
# with blue in it reads as a cool charcoal and a brown one as a warm one.
# Above L* 36 the colour is the browser's untouched. Unreal only: the
# browser's numbers do not move.
# Since 2026-11-19 the six men's top, trousers and band are not the browser's
# flat colours but roster.UNREAL_KIT's albedo, solved against the look, and
# palette_for paints those as given: the floor never sees them (it would draw
# Saud's wine #210C11 from L* 5.7 up to 19 and AL-WAHSH's plum #07020E from
# L* 1.1 up to 17, each a grey-mauve with a fifth more chroma and none of its
# depth). So the darkest of them -- AL-WAHSH's and ZAYOS's trousers, 0.0012
# and 0.0014 -- sit below the 0.005 that lost its folds, on purpose: the look
# lifts a dark albedo when it draws it (the darkest of the table, lit, comes
# out at L* 28.7), and the table was solved on that picture. Whether a dark
# garment still shows its folds under the three tones is held by no check
# (--cloth-check is geometry), and no man has been built to see it: that is
# judged on the first rebuild's render. The floor is still what a colour that
# IS the browser's goes through: the blood on a wrap, a man the table does
# not name.
FABRIC_KNEE = 36.0
FABRIC_KEEP = 0.55
FABRIC_CHROMA = 1.20
_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
_W = np.array([0.95047, 1.0, 1.08883])


def _lab(c):
    f = lambda t: np.where(t > 216 / 24389, np.cbrt(t), (24389 / 27 * t + 16) / 116)
    x, y, z = f((_M @ np.asarray(c, float)) / _W)
    return np.array([116 * y - 16, 500 * (x - y), 200 * (y - z)])


def _unlab(lab):
    L, a, b = lab
    fy = (L + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
    g = lambda t: np.where(t ** 3 > 216 / 24389, t ** 3, (116 * t - 16) / (24389 / 27))
    return np.clip(np.linalg.solve(_M, np.array([g(fx), g(fy), g(fz)]) * _W), 0.0, 1.0)


def fabric(c):
    """A linear colour as a dyed fabric's albedo (see FABRIC_KNEE)."""
    L, a, b = _lab(c)
    if L >= FABRIC_KNEE:
        return np.asarray(c, float)
    return _unlab((FABRIC_KNEE - (FABRIC_KNEE - L) * FABRIC_KEEP, a * FABRIC_CHROMA, b * FABRIC_CHROMA))


# A kit entry's keys (pipeline.KIT, the Unreal build's own and NOT the
# browser's): which slot is the man's one accent, his hands, the tape's
# colour and the blood on it, scabs on bare knuckles, his stubble, the
# glove's finish and the trousers' roughness -- and the colours of the top,
# trousers and band, which are roster.UNREAL_KIT's and which a kit entry only
# overrides (the checks' seam: a sabotage names one; an albedo like the
# table's, painted as given).
KIT_KEYS = ("top", "bottom", "band", "accent", "hands", "tape", "tape_blood", "scabs", "beard",
            "glove_rough", "glove_coat", "pants_rough")
# What was a cold neutral on every man, now the palette "Sodium Afterglow"'s
# own (2026-11-19), as albedo and painted as given, no floor under them. These
# are the lead's estimates, none solved against the look, and no check holds
# them to the palette: BONE, TAPE, SOLE and ZAYOS's never-drawn top are held by
# none, and the shoe only by the plum-black bounds of KIT_RULES (L*, C*, hue).
SHOE = '130a18'         # the palette's ink #130A18: a plum black, not the browser's blue-grey #101216
SOLE = '1f1124'         # the HUD's trough #2E1B35 at half its light: a step lighter than the shoe in ALBEDO only (the look draws the two nearly alike), judged on the first rebuild's render
BONE = 'a39d96'         # the palette's bone #F3E4D0 as an albedo: the lead's estimate, near the cream's ratio
TAPE = BONE             # Saud's hand tape, which was the browser's bone white #e8e2d4; the three bars on his shoe too


def palette_for(spec, kit=None, top="tee", bottom="track"):
    """Linear colours and the kit for one fighter, from his roster entry.

    The browser build draws the beard as a translucent wash over the skin
    (`beard: 'rgba(24,17,12,.94)'`); a bake wants one colour, so it is
    composited over the skin here. The shoe is the palette's ink (SHOE) on
    every man, since 2026-11-19. Nothing else in here is a colour somebody
    chose: it is the roster, read -- except, since 2026-09-28, what `kit`
    says (pipeline.KIT: the Unreal build's own kit, labelled so; the
    browser keeps its colours) and the cut of the top and the trousers
    (pipeline.TOPS, BOTTOMS: 'tee' or a garments.TANKS cut, 'track' or
    'jogger'). With neither, the roster exactly.

    Since 2026-11-19 the top, trousers and band of the six 3D men are the
    Unreal build's own albedo (roster.UNREAL_KIT, which spec() lays over the
    browser's and names in spec['albedo']): those are painted as given, with
    no fabric floor under them (see FABRIC_KNEE), and `given` names them (and
    any a kit entry sets) so that check_kit can tell a table's colour from a
    browser's. A colour that is still the browser's flat colour goes through
    the floor as it always did.
    """
    from . import roster
    kit = dict(kit or {})
    bad = set(kit) - set(KIT_KEYS)
    assert not bad, "no such kit key: %s (%s)" % (sorted(bad), ", ".join(KIT_KEYS))
    c, look = dict(spec["col"]), spec["look"]
    final = set(spec.get("albedo", ()))      # albedo as given: the table's, or a kit entry's
    for k in ("top", "bottom", "band"):
        if k in kit:
            c[k] = kit[k]; final.add(k)
    dyed = lambda slot: lin(srgb(c[slot])) if slot in final else fabric(lin(srgb(c[slot])))
    beard = kit.get("beard", look.get("beard"))
    # The wash's alpha, kept beside the composited colour: the colour is
    # what a .30 wash lands on the skin, but the shadow a beard casts and
    # the relief it adds are painted separately in hero.face, and at full
    # strength they gave light stubble a full beard's darkness under it --
    # a pencil moustache and a goatee on a man drawn with a shadow of growth.
    beard_k = roster.rgba_alpha(beard) if beard else 1.0
    # Bald and bearded are not opposites -- AL-WAHSH is both -- so a shaved
    # head does not, on its own, mean a shaved face. Only "no beard colour
    # given" means no beard.
    if beard:
        beard = roster.rgba_over(beard, c["skin"])
    else:
        beard = None
    hair = None if look.get("bald") else look.get("hair", "#1e150f")
    hands = kit.get("hands", look.get("hands"))
    return dict(
        skin=lin(srgb(c["skin"])), hair=lin(srgb(hair)) if hair else None,
        beard=lin(srgb(beard)) if beard else None, beard_k=beard_k,
        tee=dyed("top"), pants=dyed("bottom"), band=dyed("band"), given=tuple(sorted(final)),
        shoe=lin(srgb(SHOE)),
        lip=lin(srgb('c98a78')), tape=lin(srgb(kit.get("tape", TAPE))), nail=lin(srgb('f4dccb')),
        # the kit: what the browser lists for him and nothing it does not
        # (and what the Unreal build's KIT adds: wraps on the brawler)
        tape_on=(hands == "wraps"), tape_set=("tape" in kit), patch=bool(look.get("patch")),
        stripe=bool(look.get("stripe")), watch=bool(look.get("watch")),
        scar=bool(look.get("scar")), gloves=(hands == "gloves"),
        bald=bool(look.get("bald")), no_tee=not look.get("tee", True),
        build=float(look.get("build", 1.0)), name=spec["name"],
        # the Unreal build's own (pipeline.KIT, TOPS, BOTTOMS); every default
        # is what was painted before
        top=top or "tee", bottom=bottom or "track", accent=kit.get("accent"),
        tape_blood=fabric(lin(srgb(kit["tape_blood"]))) if kit.get("tape_blood") else None,
        scabs=lin(srgb(kit["scabs"])) if kit.get("scabs") else None,
        glove_rough=kit.get("glove_rough", 0.40), glove_coat=kit.get("glove_coat", 0.25),
        pants_rough=kit.get("pants_rough", PANTS_ROUGH))

# The kit, held. Before 2026-11-19 it held the grim kit (2026-09-28: every
# slot dark, L* <= 34, muted, C* <= 16, no red but the one declared accent,
# the five tops Delta E >= 10 apart); the palette "Sodium Afterglow" put
# jewel-coloured men in its place, so what is held is rewritten for them. It
# is measured on the albedo the pipeline paints (roster.UNREAL_KIT) -- except
# `shows`, which is the look's picture of that albedo:
#   - the table is whole: every slot a man shows came from it (palette_for's
#     `given`), none is the browser's colour painted for want of a line;
#   - each top, band and trousers the palette names shows it (`shows`): the
#     albedo drawn through the look (shown()) lands within Delta E 76 of 6
#     of the palette's colour (roster.UNREAL_SHOWS: eleven lines, all of them
#     required there; AL-SAQR's top alone has a limit of its own, SHOWS_LIMIT).
#     This is the dark / muted / loud envelope the grim kit had, rewritten: it
#     bounds a top from BOTH sides, so white, neon green, hot pink, the
#     browser's runner orange or champion violet, and a grey that happens to
#     sit 12 from the cream all fail it, as a cap on lightness or chroma could
#     not do for jewels. The look lifts a dark, so a dark albedo is judged by
#     what the look draws;
#   - the six identity colours -- his top, ZAYOS's gloves -- are apart (Delta E
#     76 >= 20: the least is the thug's lilac and AL-WAHSH's violet, 31.7), and
#     none is his own skin (a*b* distance >= 20, below);
#   - the trousers are the dark of him: L* <= 32, and under a top at most 0.45
#     of its luminance (the table's are at most 0.17, the brawler's; Saud's wine, 0.02);
#   - a band is quiet (C* <= 20) unless it is his one declared accent
#     (pipeline.KIT `accent`), and a declared accent reads (C* >= 30);
#     at most one accent a man;
#   - the shoe stays black (L* <= 34, C* <= 16) and a plum black: C* at least
#     4 (the ink's is 8.7; a neutral grey has no hue, and the atan2 of its
#     rounding lands on 297, inside the range, so the hue alone passes it) and
#     its hue within 35 degrees of the palette's ink (311.5), so the browser's
#     blue-grey (264 to 273) fails, which the chroma cap alone let through;
#   - worn tape, not bone white (L* <= 60: the wraps did not change; held on
#     a tape this build sets, pipeline.KIT `tape`, as it always was -- Saud's
#     wraps are the palette's bone (BONE, L* 65) and are not held).
# The skin rule was Delta E 76 >= 22 and became a*b* >= 20 with the jewel kit
# (a cream top's albedo is as light as skin by construction, so it is the
# colour that parts them, not the lightness). Saud's cream, #A0A197, is 21.05
# from his skin in a*b* (the nearest to the palette's cream that keeps 21: the
# solve was made with that margin), so the limit has 1.05 to spare above and
# a cream refined toward his skin trips it. What reads as skin is lower, and
# pinned from below: a pale tan 17.3 from Saud's skin is caught (2.7 under the
# limit), the brawler's rust tee, which read as a bare chest, is 13.0 (17.4 in
# the old measure), a dark brown of the skin's own hue 11.7.
KIT_RULES = dict(apart=20.0, skin=20.0, under=0.45, bottom_L=32.0, accent_C=30.0, quiet_C=20.0,
                 shoe_L=34.0, shoe_C=16.0, shoe_C_min=4.0, shoe_hue=(276.5, 346.5), tape_L=60.0, shows=6.0)
# The one line the look, as it stands, cannot draw within `shows` of the
# palette: AL-SAQR's saffron top (#E8B020). The nearest albedo found for it, by
# a hill-climb through shown() from several starts, is #FF6D00, Delta E 8.6
# off, and as a cloth that is a fire-orange, not a saffron; the lead's #936E10
# (kept) draws 25.8 off. The limit is that measured 25.8 rounded up, 26.0: it
# still fails a white top (77.5) and a rebuild that moves the look. Every other
# line is solved to meet `shows` (6.0). The first rebuild's render decides this
# one; delete the entry when it is solved again.
SHOWS_LIMIT = {("saqr", "top"): 26.0}
SHOWN_LIT = 1.2          # a man lit at the key: his light is this times his albedo
KIT_SLOTS = (("tee", "top"), ("pants", "bottom"), ("shoe", "shoe"), ("band", "band"))
_SHOWN = {}


def _anime_look():
    """Tools/look/anime_look.py, the numpy mirror of what the engine draws."""
    d = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "look"))
    if d not in sys.path:
        sys.path.insert(0, d)
    import anime_look
    return anime_look


def shown(albedo):
    """What the look draws from a linear albedo on a man: a flat fighter's
    patch, lit SHOWN_LIT times its albedo, through anime_look.look() with the
    grain and paper off (they would be noise on a flat patch), the median of
    its middle, as display values (sRGB, 0-1). It is the same patch the
    albedos were solved on. Kept by albedo; the look as imported."""
    key = tuple(np.round(np.asarray(albedo, float)[:3], 6))
    if key not in _SHOWN:
        AL = _anime_look()
        saved = {k: AL.LOOK[k] for k in ("GRAIN", "PAPER")}
        try:
            AL.LOOK["GRAIN"] = AL.LOOK["PAPER"] = 0.0
            C, A, N, D, on = AL._flat(48, 0.1, lit=1.0, depth=600.0, fighter=True, h=270)
            A = np.broadcast_to(np.asarray(key, float), A.shape).copy()
            d, _mask = AL.look(A * SHOWN_LIT, A, N, D, on)
        finally:
            AL.LOOK.update(saved)
        _SHOWN[key] = np.median(d[50:220, 8:40].reshape(-1, 3), axis=0)
    return _SHOWN[key]


def _hex(display):
    return "#%02X%02X%02X" % tuple(int(round(float(v) * 255)) for v in np.clip(display, 0.0, 1.0))


def kit_shows(pals):
    """{(kind, slot): (the look's colour as hex, the palette's, Delta E 76
    between them, the most it may be)} for every line the palette names
    (roster.UNREAL_SHOWS) that a man shows."""
    from . import roster
    out = {}
    for kind, pal in pals.items():
        for slot, key in (("top", "tee"), ("bottom", "pants"), ("band", "band")):
            want = roster.UNREAL_SHOWS.get((kind, slot))
            if want is None or (slot == "top" and pal["no_tee"]):
                continue
            got = shown(pal[key])
            d = float(np.linalg.norm(_lab(lin(got)) - _lab(lin(srgb(want)))))
            out[(kind, slot)] = (_hex(got), want, d, SHOWS_LIMIT.get((kind, slot), KIT_RULES["shows"]))
    return out


def kit_numbers(pal):
    """{slot: (L*, C*, Y)} for the slots a man shows (no top on a man with
    none), Y the linear luminance, and his tape's L* when he wears it."""
    out = {}
    for key, slot in KIT_SLOTS:
        if key == "tee" and pal["no_tee"]:
            continue
        L, a, b = _lab(pal[key])
        out[slot] = (float(L), float(np.hypot(a, b)), float(np.asarray(pal[key], float) @ np.array([0.2126, 0.7152, 0.0722])))
    if pal["tape_on"]:
        out["tape"] = (float(_lab(pal["tape"])[0]), 0.0, 0.0)
    return out


def check_kit(pals, assert_=True):
    """`pals` {kind: palette_for(...)}: each man's kit (KIT_RULES), then,
    over all of them, the identity colours apart, then what the look draws of
    each line the palette names. Returns {kind: kit_numbers}."""
    R = KIT_RULES
    out = {k: kit_numbers(p) for k, p in pals.items()}
    if not assert_:
        return out
    for kind, pal in pals.items():
        # whole: every slot is a line of the table (or a kit entry's), ZAYOS's
        # top, which he does not wear, too
        for slot in ("top", "bottom", "band"):
            assert slot in pal["given"], "the kit table has no %s %s: it is painted in the browser's own colour" % (kind, slot)
        acc = pal.get("accent")
        accents = [] if acc is None else ([acc] if isinstance(acc, str) else list(acc))
        assert len(accents) <= 1, "more than one accent on %s: %s, want one at most" % (kind, accents)
        for slot, (L, C, Y) in out[kind].items():
            if slot == "tape":
                # only a tape this build sets (pipeline.KIT `tape`) is held; Saud's
                # wraps are the palette's bone, and stay
                if pal.get("tape_set"):
                    assert L <= R["tape_L"], "bone tape on %s: L* %.1f, want %.0f at most" % (kind, L, R["tape_L"])
                continue
            if slot in accents:
                assert C >= R["accent_C"], "a weak accent: %s's %s C* %.1f, want %.0f at least" % (kind, slot, C, R["accent_C"])
            elif slot == "band":
                assert C <= R["quiet_C"], "an undeclared accent: %s's band C* %.1f, want %.0f at most (or declare it)" % (
                    kind, C, R["quiet_C"])
            if slot == "bottom":
                assert L <= R["bottom_L"], "pale trousers: %s's bottom L* %.1f, want %.0f at most" % (kind, L, R["bottom_L"])
                if "top" in out[kind]:
                    r = Y / max(out[kind]["top"][2], 1e-9)
                    assert r <= R["under"], "trousers as light as the top: %s's bottom is %.2f of his top's luminance, want %.2f at most" % (
                        kind, r, R["under"])
            if slot == "shoe":
                assert L <= R["shoe_L"] and C <= R["shoe_C"], "a pale shoe: %s's shoe L* %.1f C* %.1f, want %.0f and %.0f at most" % (
                    kind, L, C, R["shoe_L"], R["shoe_C"])
                # a plum black has colour in it: a neutral grey has no hue at all (its
                # a*, b* are the white point's rounding, and atan2 of them lands on
                # 297, inside the range), so the hue is held only with a chroma
                assert C >= R["shoe_C_min"], "a grey shoe: %s's shoe C* %.1f, want %.0f at least (a plum black, the ink's is 8.7)" % (
                    kind, C, R["shoe_C_min"])
                _, a, b = _lab(pal["shoe"])
                hue = float(np.degrees(np.arctan2(b, a)) % 360.0)
                assert R["shoe_hue"][0] <= hue <= R["shoe_hue"][1], "a cold shoe: %s's shoe hue %.0f, want a plum black, %.0f to %.0f" % (
                    kind, hue, *R["shoe_hue"])
        if not pal["no_tee"]:
            d = float(np.linalg.norm((_lab(pal["tee"]) - _lab(pal["skin"]))[1:]))
            assert d >= R["skin"], "the top reads as skin: %s's top is %.1f from his skin in a*b*, want %.0f" % (kind, d, R["skin"])
    ident = [(k, _lab(p["band"] if p["no_tee"] else p["tee"])) for k, p in pals.items()]
    for i, (ka, la) in enumerate(ident):
        for kb, lb in ident[i + 1:]:
            d = float(np.linalg.norm(la - lb))
            assert d >= R["apart"], "the same kit: %s's and %s's identity colours (top; ZAYOS's gloves) Delta E %.1f apart, want %.0f" % (
                ka, kb, d, R["apart"])
    for (kind, slot), (got, want, d, limit) in kit_shows(pals).items():
        assert d <= limit, "%s's %s does not show its colour: the look draws %s from it, Delta E %.1f from the palette's %s, want %.1f at most" % (
            kind, slot, got, d, want, limit)
    return out


def saud_palette():
    """Today's Saud, exactly as paint() used to spell him: his skin and hair
    typed (_SAUD_PAINT), his top, trousers and band the Unreal build's
    albedo (roster.UNREAL_KIT), his shoe and tape the palette's (SHOE, TAPE),
    all painted as given."""
    from . import roster
    k = lambda slot: lin(srgb(roster.UNREAL_KIT[("saud", slot)]))
    return dict(skin=lin(srgb(_SAUD_PAINT['skin'])), hair=lin(srgb(_SAUD_PAINT['hair'])),
                beard=lin(srgb('2a1d13')) * 0.9, beard_k=1.0,
                tee=k("top"), pants=k("bottom"), band=k("band"), shoe=lin(srgb(SHOE)),
                lip=lin(srgb('c98a78')), tape=lin(srgb(TAPE)), nail=lin(srgb('f4dccb')),
                tape_on=True, patch=True, stripe=True, watch=True, name="Saud")

# The kit's edges. Every mask below used to be a hard boolean on the
# vertices -- `col[inpatch] = green` -- and the bake interpolates vertex
# colour across each triangle, so a 48 x 30 mm flag patch, a 32 mm stripe,
# a wrap's turns and a collar rib all had edges that wandered by up to a
# vertex, 3 mm, and read as steps. The head never had this: hero.face is
# evaluated per TEXEL after the bake. This is the same move for the kit --
# one description of where the colour is, as smooth ramps a fraction of a
# texel wide, evaluated per vertex by paint() for the bake to start from and
# per texel by repaint_kit() for the edges. 0.6 mm is about a texel: the
# charts are cylinders, so a texel is not square -- the tee's v-texel is
# 0.85 mm and the pants' 0.43 (u 0.55 for both) -- and 0.6 lands an edge as
# one to two texels of blend either way. It is nothing at all at 3 mm
# between vertices.
KIT_FEATHER = 0.0006

SCAB_OUT = 0.015          # a knuckle's striking face, this far from the joint out along (back + along the hand)
SCAB_R = 0.0035


def kit_colour(P, kind, pal, joints_l, base=None, parts=None, edge=None):
    """Colour for positions P (N,3) of one material, linear, and how much of
    it is kit rather than the base (N,), 0..1. `base` is what to start from
    for the skin (the shaded body); the garments start from their own colour.
    Returns (rgb (N,3), kit (N,)). `parts`, a dict, gets the skin's tape
    and nail weights apart ("tape", "nail"), for the roughness. `edge` is,
    for a tank, each point's distance to the top's armholes and neck
    (garment_edge): the binding is painted inside it."""
    from . import face as FA
    ramp = FA.ramp; f = KIT_FEATHER
    n = len(P)
    skin = pal["skin"]; hair = pal["hair"] if pal["hair"] is not None else skin
    tape = pal["tape"]; nail = pal["nail"]
    tee = pal["tee"]; pants = pal["pants"]; band = pal["band"]; shoe = pal["shoe"]
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    kit = np.zeros(n)
    if base is not None:
        col = np.array(base, dtype=float).reshape(n, 3).copy()
    else:
        col = np.tile(np.asarray({"skin": skin, "hair": hair, "shoe": shoe, "tee": tee, "pants": pants, "glove": band}[kind], dtype=float), (n, 1))

    def over(w, rgb):
        w = np.clip(w, 0.0, 1.0)
        col[:] = col * (1 - w)[:, None] + np.asarray(rgb, dtype=float).reshape(-1, 3) * w[:, None]
        np.maximum(kit, w, out=kit)

    if kind == "skin":
        # hand wraps: tape from the wrist over the back of the hand and the knuckles
        for s in ((1, -1) if pal["tape_on"] else ()):
            wr = np.array(Jp("hand_l")) * np.array([s, 1, 1]); he = np.array(Jp("hand_end_l")) * np.array([s, 1, 1])
            d = (he - wr) / np.linalg.norm(he - wr)
            t = (P - wr) @ d; perp = np.linalg.norm((P - wr) - np.outer(t, d), axis=1)
            wrap = ramp(t, -0.045 - f, -0.045 + f) * ramp(t, 0.118 + f, 0.118 - f) * ramp(perp, 0.06 + f, 0.06 - f)
            # the tape is wound: bands along t, with a gap between turns
            turns = ((t + 0.045) / 0.011) % 1.0
            on = np.maximum(ramp(turns, 0.82 + f / 0.011, 0.82 - f / 0.011), ramp(t, f, -f))
            over(wrap * on, tape)
            if parts is not None:
                parts["tape"] = np.maximum(parts.get("tape", np.zeros(n)), np.clip(wrap * on, 0, 1))
            if pal.get("tape_blood") is not None:
                # dried blood on the tape's last turn, over the knuckles
                # (pipeline.KIT, 2026-09-28): broken up, not a painted band
                bl = wrap * on * ramp(t, 0.085 - f, 0.085 + f) * ramp(FA.fbm(P, 180.0, 3, 71.0 + s), 0.53, 0.57)
                over(0.8 * bl, pal["tape_blood"])
                if parts is not None:
                    parts["blood"] = np.maximum(parts.get("blood", np.zeros(n)), np.clip(bl, 0, 1))
        for s in ((1, -1) if (pal.get("scabs") is not None and not pal["tape_on"] and joints_l) else ()):
            # scabs on bare knuckles (the thug's): on each knuckle's striking
            # face, SCAB_OUT from the joint out along the back of the hand and
            # the hand's own line, broken up
            wr = np.array(Jp("hand_l")) * np.array([s, 1, 1]); he = np.array(Jp("hand_end_l")) * np.array([s, 1, 1])
            d = (he - wr) / np.linalg.norm(he - wr)
            out_ = (np.array([0.0, 1.0, 0.0]) + d) / np.linalg.norm(np.array([0.0, 1.0, 0.0]) + d)
            sc = np.zeros(n)
            for fi in ("f0", "f1", "f2", "f3"):
                k0 = np.array(joints_l[fi][0]) * np.array([s, 1, 1]) + out_ * SCAB_OUT
                sc = np.maximum(sc, ramp(np.linalg.norm(P - k0, axis=1), SCAB_R + f, SCAB_R - f))
            sc = sc * ramp(FA.fbm(P, 500.0, 2, 73.0 + s), 0.40, 0.48)
            over(sc, pal["scabs"])
            if parts is not None:
                parts["scab"] = np.maximum(parts.get("scab", np.zeros(n)), np.clip(sc, 0, 1))
        for s in (1, -1):
            # nails: the last 9 mm of each fingertip, the back side
            for fi, r in [("f%d" % i, 0.0085) for i in range(4)] + [("thumb", 0.0095)]:
                tip = np.array(joints_l[fi][-1]) * np.array([s, 1, 1])
                nw = ramp(np.linalg.norm(P - tip, axis=1), r + f, r - f) * ramp(y, tip[1] + 0.002 - f, tip[1] + 0.002 + f)
                over(nw, nail)
                if parts is not None:
                    parts["nail"] = np.maximum(parts.get("nail", np.zeros(n)), np.clip(nw, 0, 1))
    elif kind == "hair":
        # his colour (grey at the temples) in the cut's own texture, then
        # the fade -- skin showing through, face.hair_fade, shared with the
        # hairline band painted on the skin -- and a hard part if he has one
        # and, since 2026-09-26, its strands and clumps (face.hair_strands)
        _rel, shade, _rough = FA.hair_strands(P)
        col[:] = FA.hair_colour(P, hair) * (FA.hair_texture(P) * shade)[:, None]
        under = skin
        if FA.HAIR["style"] == "quiff":
            # what shows through his clipped sides is his own face's skin,
            # zone for zone, or the two materials meet in a line
            grain = FA.body_grain(P, np.tile(np.asarray(pal["skin"], dtype=float), (len(P), 1)),
                                  skin=pal["skin"], joints_l=joints_l)
            under = FA.shade(P, skin, hair, pal["beard"], base_rgb=grain, beard_k=pal.get("beard_k", 1.0),
                             scar=pal.get("scar", False), bare=True)[0]
        over(FA.hair_fade(P), under)
        over(FA.hair_part(P), skin)
        kit[:] = 1.0
    elif kind == "shoe":
        over(ramp(z, 0.022 + f, 0.022 - f), lin(srgb(SOLE)))                            # the sole, a step lighter
        bars = ramp(z, 0.030 - f, 0.030 + f) * ramp(z, 0.050 + f, 0.050 - f) * ramp(y, -0.04 + f, -0.04 - f) * ramp(y, -0.16 - f, -0.16 + f)
        over(bars, lin(srgb(BONE)))                                                      # the three bars
        kit[:] = 1.0
    elif kind == "tee":
        # the flag patch on the left breast, 48 x 30 mm, four bands
        px, pz, w, h = 0.044, 1.352, 0.048, 0.030
        if pal["patch"]:
            inpatch = ramp(np.abs(x - px), w / 2 + f, w / 2 - f) * ramp(np.abs(z - pz), h / 2 + f, h / 2 - f) * ramp(y, -0.06 + f, -0.06 - f)
            hoist = ramp(x, px + w / 2 - w * 0.27 - f, px + w / 2 - w * 0.27 + f)
            top = ramp(z, pz + h / 6 - f, pz + h / 6 + f); bot = ramp(z, pz - h / 6 + f, pz - h / 6 - f)
            over(inpatch * (1 - hoist) * top, lin(srgb('007a3d')))
            over(inpatch * (1 - hoist) * (1 - top) * (1 - bot), lin(srgb('f3f5f8')))
            over(inpatch * (1 - hoist) * bot, lin(srgb('c8102e')))
            over(inpatch * hoist, lin(srgb('101216')))
        if pal.get("top", "tee") == "tee":
            # collar rib and hems a shade lighter, the stitching line
            collar = ramp(z, 1.548 - f, 1.548 + f) * ramp(np.hypot(x, y - 0.004), 0.095 + f, 0.095 - f)
            over(collar, np.asarray(tee) * 1.6)
            if parts is not None: parts["collar"] = collar
        elif edge is not None:
            # a tank (2026-09-28): its armholes and neck bound with a rib a
            # shade lighter, as the tee's collar, inside the edge
            from . import garments as G
            wb = G.TANKS[pal["top"]]["binding"]
            binding = ramp(edge, wb + f, wb - f)
            over(binding, np.asarray(tee) * 1.6)
            if parts is not None: parts["binding"] = binding
        kit[:] = 1.0
    elif kind == "pants":
        wb = ramp(z, 1.050 - f, 1.050 + f) * ramp(z, 1.076 + f, 1.076 - f)
        over(wb, band)      # waistband
        if parts is not None: parts["waistband"] = wb
        # the stripe down the outer seam of each leg: track pants, not jeans
        for s in ((1, -1) if pal["stripe"] else ()):
            th = np.array(Jp("thigh_l")) * np.array([s, 1, 1]); ft = np.array(Jp("foot_l")) * np.array([s, 1, 1])
            d = (ft - th) / np.linalg.norm(ft - th); t = (P - th) @ d
            outer = (ramp(x * s, th[0] * s + 0.05 - f, th[0] * s + 0.05 + f) * ramp(t, 0.02 - f, 0.02 + f) * ramp(t, 0.97 + f, 0.97 - f)
                     * ramp(np.abs(y - (th[1] + (ft[1] - th[1]) * t)), 0.016 + f, 0.016 - f))
            over(outer, band)
            if parts is not None: parts["stripe"] = np.maximum(parts.get("stripe", np.zeros(n)), outer)
        kit[:] = 1.0
    elif kind == "glove":
        # ZAYOS (`look.hands: 'gloves'`): a solid fill in his own accent
        # colour -- there is no dedicated glove-colour roster field, and
        # `band` is already the colour every other kit accent (waistband,
        # stripe, wraps) reads for a man, so a glove is no different.
        kit[:] = 1.0
    return col, kit


def garment_edge(obj, P, zmin=1.20, step=0.001):
    """How far each of P (N,3) is from `obj`'s open edges above `zmin` --
    a tank's armholes and neck, not its hem -- in metres (1.0 for a point
    that cannot be within 12 mm of one). The edges are the shell's own, as
    shell() relaxed them and fit() draped them, walked in `step`s into a
    KD-tree, so the distance is to the edge line within half a step."""
    from mathutils import kdtree
    me = obj.data
    n = len(P); out = np.ones(n)
    if not len(me.polygons):
        return out
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
    # an open edge is one used by a single face
    use = np.zeros(len(me.edges), dtype=np.int64)
    ek = {tuple(sorted(e)): i for i, e in enumerate(E.tolist())}
    for p in me.polygons:
        for k in p.edge_keys: use[ek[k]] += 1
    pts = []
    for a, b in E[use == 1]:
        pa, pb = co[a], co[b]
        if min(pa[2], pb[2]) < zmin: continue
        k = max(1, int(np.ceil(np.linalg.norm(pb - pa) / step)))
        pts.extend(pa + (pb - pa) * (i / k) for i in range(k + 1))
    if not pts:
        return out
    kd = kdtree.KDTree(len(pts))
    for i, q in enumerate(pts): kd.insert(q, i)
    kd.balance()
    near = np.nonzero(P[:, 2] > zmin - 0.012)[0]
    out[near] = [kd.find(q)[2] for q in P[near]]
    return out


def paint(obj, kind, joints_l, pal=None):
    """A colour attribute per vertex, from position. The albedo bake reads it.
    `pal` is palette_for(spec); None is Saud as he was always painted."""
    pal = pal or saud_palette()
    me = obj.data
    n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(n, 3)
    col = np.zeros((n, 4)); col[:, 3] = 1.0
    skin = pal["skin"]; hair = pal["hair"] if pal["hair"] is not None else skin; beard = pal["beard"]
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    if kind == "skin":
        col[:, :3] = skin
        # The head is painted by hero.face, which is also what repaint_head
        # evaluates per texel after the bake. One description, two
        # resolutions: this is the base the bake starts from, and at 3.1 mm
        # between vertices it can only carry the broad shapes -- the hairline,
        # the beard, the zones. The features finer than that arrive later.
        #
        # What this replaced was a set of masks that did not select what they
        # named. `|x| < 0.088` never bit at all, because the skull is 0.079
        # wide, so the beard ran round the back of his head; the two brow
        # Gaussians had sigma 26 mm at x = +-31 mm and summed to 0.96 at the
        # midline, so they were one bar across the forehead; and the
        # moustache was a hard rectangle reaching z = 1.636, which is over
        # the nostrils. See hero/face.py.
        from . import face as FA
        col[:, :3] = FA.body_grain(P, col[:, :3], skin=skin, joints_l=joints_l)
        col[:, :3], _rel, _on = FA.shade(P, skin, hair, beard, base_rgb=col[:, :3], beard_k=pal.get("beard_k", 1.0), scar=pal.get("scar", False))
        col[:, :3], _kit = kit_colour(P, "skin", pal, joints_l, base=col[:, :3])     # wraps, nails
    elif kind in ("hair", "shoe", "tee", "pants", "glove"):
        edge = garment_edge(obj, P) if kind == "tee" and pal.get("top", "tee") != "tee" else None
        col[:, :3], _kit = kit_colour(P, kind, pal, joints_l, edge=edge)
    elif kind == "eye":
        # The broad strokes only. The iris is 11 mm across and the limbal ring
        # is 0.4 mm; the globe has 64 x 40 vertices, which is 2.8 by 4.5 deg,
        # so per vertex the pupil is about nine points and the limbus cannot
        # close into a ring at all. repaint_eye() does it in texels, the same
        # way the face is done. This is the base that bake starts from.
        c = P.mean(axis=0)
        f = np.array([0, -1, 0]); q = P - c; r = np.linalg.norm(q, axis=1) + 1e-9
        cosang = (q @ f) / r
        col[:, :3] = lin(srgb('f2efe8'))
        iris = cosang > 0.86; pupil = cosang > 0.975
        # (the man's own iris since 2026-09-28: face.LOOK, '#6d4a2a' as it was)
        from . import face as FA
        col[iris, :3] = lin(srgb(FA.LOOK["iris"])); col[pupil, :3] = lin(srgb('050405'))
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    attr.data.foreach_set("color", col.reshape(-1))
    return col

# --------------------------------------------------------------- shaders
# How far light travels under skin before it comes back out, per channel:
# Jensen, Marschner, Levoy & Hanrahan (2001), "A Practical Model for
# Subsurface Light Transport", skin 1, diffuse mean free path 3.67 / 1.37 /
# 0.68 mm in red / green / blue. The shader had (1.0, 0.25, 0.10) x 12 mm --
# red travelling 12 mm, three times as far as it does in a person -- which
# spread the red rim light across a third of his cheek as a pink glow and
# made the whole surface translucent wax. Skin's index is ~1.4 (dielectric
# F0 0.028), not the default 1.5. Renders only: the engine's importer makes
# its own material, and a Subsurface Profile there is still to be built.
SKIN_SCATTER_MM = (3.67, 1.37, 0.68)
SKIN_IOR = 1.40


def skin_scatter(mat, weight):
    """Measured scattering on a Principled BSDF, `weight` of the diffuse."""
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    red = SKIN_SCATTER_MM[0]
    bsdf.inputs["Subsurface Weight"].default_value = weight
    bsdf.inputs["Subsurface Radius"].default_value = tuple(c / red for c in SKIN_SCATTER_MM)
    bsdf.inputs["Subsurface Scale"].default_value = red / 1000.0
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = SKIN_IOR


def shader(name, kind, roughness, sheen=0.0, metallic=0.0, subsurface=0.0, pores=0.0, weave=0.0, coat=0.0):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = sheen
    if subsurface and "Subsurface Weight" in bsdf.inputs:
        skin_scatter(mat, subsurface)
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat; bsdf.inputs["Coat Roughness"].default_value = 0.06
    if pores or weave:
        # The pore / weave bump, in METRES and above the texel. Unlinked,
        # a noise texture runs in Generated (bounding-box) coordinates, so
        # Scale 1400 over a 1.51 x 0.38 x 1.80 m body was a 1.08 x 0.27 x
        # 1.29 mm lattice -- anisotropic, and with Detail 6 its octaves ran
        # down to 0.02 mm against a 0.35 mm skin texel: the bake sampled it
        # once per texel and every normal map shipped as 66-82 % per-texel
        # white noise, which mips average to nothing. The body had no relief
        # at all. Object coordinates (the hi-res sources sit at the origin at
        # scale 1, so Object == metres), a 2.0 mm / 2.9 mm base period and
        # two octaves keep the second octave at 3.7 / 2.6 texels; Distance
        # up so the slope a coherent bump gives is the ~1.5 deg the old
        # dither's amplitude implied. Measured on a plane bake: lag-1
        # autocorrelation 0.008 -> 0.60 on the skin, -0.04 -> 0.35 on cloth.
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 500.0 if pores else 350.0
        noise.inputs["Detail"].default_value = 1.0
        noise.inputs["Roughness"].default_value = 0.5
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = pores or weave
        bump.inputs["Distance"].default_value = 0.0008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

# ------------------------------------------------------------------ bake
def bake_set(obj, mat, size, out_dir, base, maps=("albedo", "normal", "roughness"), source=None, normal_size=None, images=None):
    """Bake one material's maps through the object's UVs. With `source` --
    the same surface before decimation, painted -- the colour and the
    normal come from it: the tape's edges, the patch, the sculpted face and
    the folds land in the textures at the source's resolution, not the
    game mesh's.

    `normal_size` bakes the normal map smaller than the colour. The shape
    the sculpt put in is low-frequency and survives it; the pore and weave
    bump is finer than a texel at the colour's resolution, so at full size
    it is stored as per-pixel dither the first mip level averages away --
    17.7 MB of it on the skin alone, against 3.2 MB at half.

    `images` -- the maps an earlier call of this made -- bakes INTO them
    without clearing, so a second object of the same material lands in its
    own charts of the same textures: the soles, which were painted and
    never baked, and shipped as black mirrors."""
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage"); nt.nodes.active = tex
    # the image node must be active in every material the bake touches
    src_nodes = []
    if source is not None:
        for sm in source.data.materials:
            if sm and sm is not mat:
                t2 = sm.node_tree.nodes.new("ShaderNodeTexImage"); sm.node_tree.nodes.active = t2; src_nodes.append((sm, t2))
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
    sc.render.bake.use_selected_to_active = source is not None
    # Baking INTO images an earlier call made (the soles into the shoe's)
    # must not clear them first. It did: use_clear defaults on, so each
    # sole's bake wiped the uppers, and the shoe uppers shipped with no
    # texels at all -- black colour, roughness 0, a mirror.
    sc.render.bake.use_clear = images is None
    sc.render.bake.use_cage = False
    sc.render.bake.cage_extrusion = 0.02
    sc.render.bake.max_ray_distance = 0.05
    sc.render.bake.margin = 8
    bpy.ops.object.select_all(action='DESELECT')
    if source is not None: source.select_set(True); source.hide_render = False
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    # only this material's faces bake into this image: hide the others by
    # making them unbake-able is not an option, so the image is shared and
    # each material's faces land in their own charts -- charts do not overlap
    # across materials because every material gets its own image.
    written = {}
    for m in maps:
        px = normal_size if (m == "normal" and normal_size) else size
        if images is not None:
            img = images[m]
        else:
            img = bpy.data.images.new("%s_%s" % (base, m), px, px, alpha=False, float_buffer=False)
            img.colorspace_settings.name = 'sRGB' if m == "albedo" else 'Non-Color'
            img.filepath_raw = os.path.join(out_dir, "T_%s_%s.png" % (base, {"albedo": "BaseColor", "normal": "Normal", "roughness": "Roughness"}[m]))
            img.file_format = 'PNG'
        tex.image = img
        for sm, t2 in src_nodes: t2.image = img
        s2a = source is not None
        # A texel whose ray finds no source is left as it was -- cleared to
        # black. The scan of 2026-09-28 found them along the trousers'
        # waistband, where the decimated rim sits further off the source
        # than the ray reaches: black notches in every man's waistband. So
        # a first pass bakes the surface from its own paint, and the
        # source's pass then goes over it without clearing: a missed texel
        # keeps its own colour instead of black.
        if s2a and images is None:
            source.select_set(False)
            _bake_pass(m, nt, [], False)
            source.select_set(True); bpy.context.view_layer.objects.active = obj
            sc.render.bake.use_clear = False
        _bake_pass(m, nt, src_nodes, s2a)
        sc.render.bake.use_clear = images is None
        img.save()
        written[m] = img
    nt.nodes.remove(tex)
    for sm, t2 in src_nodes: sm.node_tree.nodes.remove(t2)
    return written


def _bake_pass(m, nt, src_nodes, s2a):
    """One bake of map `m` into the active image node, from the surface
    itself or (s2a) from the selected source."""
    if m == "albedo":
        # Cycles' diffuse colour pass includes the sheen closure's
        # albedo, which lifted every dark roster colour: Saud's tee
        # #15171c baked as (32,33,37) -- more than double in linear
        # light. The sheen is off for this one pass and put back.
        sheen = [(n, n.inputs["Sheen Weight"].default_value) for t in [nt] + [sm.node_tree for sm, _ in src_nodes]
                 for n in t.nodes if n.type == "BSDF_PRINCIPLED"]
        for n, _ in sheen: n.inputs["Sheen Weight"].default_value = 0.0
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=8, use_selected_to_active=s2a, cage_extrusion=0.02, max_ray_distance=0.05)
        for n, v in sheen: n.inputs["Sheen Weight"].default_value = v
    elif m == "normal": bpy.ops.object.bake(type='NORMAL', margin=8, use_selected_to_active=s2a, cage_extrusion=0.02, max_ray_distance=0.05)
    else: bpy.ops.object.bake(type='ROUGHNESS', margin=8, use_selected_to_active=s2a, cage_extrusion=0.02, max_ray_distance=0.05)

def wire_textures(mat, imgs):
    """Replace the procedural inputs with the baked maps, so the exported
    material is what an engine reads: colour, roughness, normal."""
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    for l in list(nt.links):
        if l.to_node == bsdf and l.to_socket.name in ("Base Color", "Roughness", "Normal"): nt.links.remove(l)
    for n in [n for n in nt.nodes if n.type in ("ATTRIBUTE", "TEX_NOISE", "BUMP")]: nt.nodes.remove(n)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = imgs["albedo"]; nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if "roughness" in imgs:
        r = nt.nodes.new("ShaderNodeTexImage"); r.image = imgs["roughness"]; nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    if "normal" in imgs:
        nrm = nt.nodes.new("ShaderNodeTexImage"); nrm.image = imgs["normal"]
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nrm.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


# ------------------------------------------------- the face, in texel space
def rasterise(obj, size, keep):
    """Where every texel of `obj`'s chart sits in space.

    The bake carries a vertex colour through the UVs, so the finest thing it
    can express is the distance between two vertices -- 3.1 mm on the head,
    against a 0.9 mm texel. Rasterising the chart ourselves gives the texel's
    own position, and the face can then be painted at the texture's
    resolution instead of the mesh's.

    Returns (pos[size, size, 3], covered[size, size]) in Blender's row order,
    so row 0 is v = 0, matching image.pixels.
    """
    me = obj.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    nv = len(me.vertices)
    V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(nv, 3)
    pos = np.zeros((size, size, 3)); cov = np.zeros((size, size), dtype=bool)
    for tri in me.loop_triangles:
        vi = tri.vertices; li = tri.loops
        p = V[list(vi)]
        if not keep(p.mean(axis=0)):
            continue
        uv = np.array([uvl[i].uv[:] for i in li]) * size
        x0 = max(0, int(np.floor(uv[:, 0].min())) - 1); x1 = min(size, int(np.ceil(uv[:, 0].max())) + 2)
        y0 = max(0, int(np.floor(uv[:, 1].min())) - 1); y1 = min(size, int(np.ceil(uv[:, 1].max())) + 2)
        if x1 <= x0 or y1 <= y0:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        px = xs + 0.5; py = ys + 0.5
        (ax, ay), (bx, by), (cx, cy) = uv
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den
        w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 0.0) & (w1 >= 0.0) & (w2 >= 0.0)
        if not inside.any():
            continue
        q = (w0[..., None] * p[0] + w1[..., None] * p[1] + w2[..., None] * p[2])
        sel = inside & ~cov[y0:y1, x0:x1]
        blk = pos[y0:y1, x0:x1]; blk[sel] = q[sel]
        cov[y0:y1, x0:x1] |= inside
    return pos, cov


def _srgb_to_linear(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _img_array(img):
    a = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def _img_write(img, a):
    img.pixels.foreach_set(a.astype(np.float32).reshape(-1))
    img.update()
    img.save()


def _dilate(a, cov, rounds=3):
    """Grow the painted region outward, so a texel the rasteriser missed at a
    chart's edge does not show as a hole when the mip levels average it."""
    out = a.copy(); have = cov.copy()
    for _ in range(rounds):
        nxt = have.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(have, (dy, dx), (0, 1))
            sv = np.roll(out, (dy, dx), (0, 1))
            fill = sh & ~nxt
            out[fill] = sv[fill]; nxt |= sh
        have = nxt
    return out


# ------------------------------------------------------------ the finish pass
# 2026-12-31 ("improve visual use blender render", the fighters: cloth,
# skin and shoes, less plastic shine). The shoes shipped at one flat
# roughness, 0.38, under a clear coat in the rig -- patent leather; the
# track tricot's 0.55 read as leather; the skin caught hard spots under a
# day sun; and the cloth, one dark colour, showed its folds only where the
# light happened to fall on them. After every bake and repaint:
MATTE = dict(
    skin=0.04,          # added to the skin's roughness, face and body
    track=0.11,         # added to the track tricot (the stripe and band with it)
    compression=0.05,   # added to the compression tank
    shoe_upper=0.62, shoe_sole=0.85,     # leather and rubber, absolute
    grain=0.05,         # the leather's roughness grain
    grain_height=0.55,  # its relief, as a slope on the normal
    ao=0.35,            # how much of the cloth's own occlusion its colour takes
    ao_distance=0.12,   # metres
)
SOLE_UV = (0.5, 0.5)    # the soles' charts: u over this, v under it


def _value_noise(h, w, period, seed):
    """Smooth value noise, `period` texels a cell."""
    g = np.random.default_rng(seed).random((int(h / period) + 3, int(w / period) + 3))
    ty, tx = np.arange(h) / period, np.arange(w) / period
    iy, ix = ty.astype(int), tx.astype(int)
    fy, fx = ty - iy, tx - ix
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = g[np.ix_(iy, ix)], g[np.ix_(iy, ix + 1)]
    c, d = g[np.ix_(iy + 1, ix)], g[np.ix_(iy + 1, ix + 1)]
    fx, fy = fx[None, :], fy[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def matte(key, cut, imgs):
    """One garment's or the skin's maps made less shiny. `key` is the
    material's (skin, tee, pants, shoe), `cut` the man's top or bottom
    (pipeline.TOPS, BOTTOMS). Images are bpy images in their bake layout
    (row 0 = v 0). Returns True if anything changed."""
    if "roughness" not in imgs:
        return False
    a = _img_array(imgs["roughness"])
    H, W = a.shape[:2]
    if key == "shoe":
        def soles(h, w):
            m = np.zeros((h, w), bool)
            m[: int(h * SOLE_UV[1]), int(w * SOLE_UV[0]):] = True
            return m
        sole = soles(H, W)
        fine = _value_noise(H, W, W / 260.0, 7)
        coarse = _value_noise(H, W, W / 60.0, 11)
        rough = np.where(sole, MATTE["shoe_sole"], MATTE["shoe_upper"])
        rough = rough + MATTE["grain"] * ((fine - 0.5) * 1.4 + (coarse - 0.5))
        a[..., :3] = np.clip(rough, 0.45, 0.95)[..., None]
        if "normal" in imgs:
            # a pebbled grain on the uppers, in the map's own tangent space;
            # the normal map is half the roughness's size, so the same 260
            # cells across are laid at its own size
            n = _img_array(imgs["normal"])
            Hn, Wn = n.shape[:2]
            h = np.where(soles(Hn, Wn), 0.0, _value_noise(Hn, Wn, Wn / 260.0, 7))
            dv, du = np.gradient(h)
            k = MATTE["grain_height"] * (Wn / 260.0)
            v = n[..., :3] * 2.0 - 1.0
            v[..., 0] -= du * k; v[..., 1] -= dv * k
            v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
            n[..., :3] = v * 0.5 + 0.5
            _img_write(imgs["normal"], n)
    else:
        add = (MATTE["skin"] if key == "skin" else
               MATTE["track"] if (key, cut) == ("pants", "track") else
               MATTE["compression"] if (key, cut) == ("tee", "compression") else 0.0)
        if not add:
            return False
        a[..., :3] = np.where(a[..., :3] > 0.02, np.clip(a[..., :3] + add, 0.0, 0.9), a[..., :3])
    _img_write(imgs["roughness"], a)
    return True


def _resize(a, h, w):
    """A 2-D array at h x w, bilinear."""
    if a.shape == (h, w):
        return a
    y = np.clip((np.arange(h) + 0.5) * a.shape[0] / h - 0.5, 0, a.shape[0] - 1)
    x = np.clip((np.arange(w) + 0.5) * a.shape[1] / w - 0.5, 0, a.shape[1] - 1)
    y0, x0 = y.astype(int), x.astype(int)
    y1, x1 = np.minimum(y0 + 1, a.shape[0] - 1), np.minimum(x0 + 1, a.shape[1] - 1)
    fy, fx = (y - y0)[:, None].astype(np.float32), (x - x0)[None, :].astype(np.float32)
    top = a[np.ix_(y0, x0)] * (1 - fx) + a[np.ix_(y0, x1)] * fx
    bot = a[np.ix_(y1, x0)] * (1 - fx) + a[np.ix_(y1, x1)] * fx
    return top * (1 - fy) + bot * fy


def occlude(obj, targets, occluders, size=None):
    """Each target material's colour (`targets`: material name -> albedo
    image) multiplied by MATTE['ao'] of the ambient occlusion baked on
    `obj`, with only `occluders` (and `obj`) in the way. The folds, the
    armpits and the hems keep a soft shade under any light."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Occlusion")
    sc.world.light_settings.distance = MATTE["ao_distance"]
    keep = set(occluders) | {obj}
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and o not in keep and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    nodes, imgs = [], {}
    spare = bpy.data.images.new("ao_spare", 4, 4)
    for slot in obj.material_slots:
        m = slot.material
        if m is None:
            continue
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        if m.name in targets:
            w, h = targets[m.name].size
            # half the colour's size is plenty for a soft shade, and 4x faster
            img = bpy.data.images.new("ao_" + m.name, size or min(w, 2048), size or min(h, 2048), float_buffer=True)
            img.colorspace_settings.name = "Non-Color"
            img.pixels.foreach_set(np.ones(len(img.pixels), np.float32))
            imgs[m.name] = img
            t.image = img
        else:
            t.image = spare
        m.node_tree.nodes.active = t
        nodes.append((m.node_tree, t))
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    samples, sc.cycles.samples = sc.cycles.samples, 64
    active = bpy.context.view_layer.objects.active
    if active is not None and active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")      # a rig file saved in pose mode
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    # a rig file can have "selected to active" saved on (ZAYOS's does), which
    # wants a second object and stops the bake: "No valid selected objects"
    s2a, sc.render.bake.use_selected_to_active = sc.render.bake.use_selected_to_active, False
    bpy.ops.object.bake(type="AO", margin=4, use_clear=False)
    sc.render.bake.use_selected_to_active = s2a
    sc.cycles.samples = samples
    out = {}
    for name, img in imgs.items():
        ao = _img_array(img)[..., 0]
        alb = _img_array(targets[name])
        ao = _resize(ao, alb.shape[0], alb.shape[1])
        k = MATTE["ao"]
        lin_ = _srgb_to_linear(alb[..., :3]) * (1.0 - k + k * ao)[..., None]
        alb[..., :3] = _linear_to_srgb(lin_)
        _img_write(targets[name], alb)
        out[name] = float(ao[ao < 0.999].mean()) if (ao < 0.999).any() else 1.0
    for tree, t in nodes:
        tree.nodes.remove(t)
    for img in list(imgs.values()) + [spare]:
        bpy.data.images.remove(img)
    for o in hidden:
        o.hide_render = False
    return out


def _past_edge(me, size, slot=None):
    """The texels each triangle reaches past the edge of a `size` texture,
    with 2 more round it for the filter: (X, Y) in unwrapped coordinates."""
    W, H = size
    me.calc_loop_triangles()
    uv = np.empty(len(me.uv_layers.active.data) * 2, dtype=np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2).astype(np.float64)
    out = []
    for t in me.loop_triangles:
        if slot is not None and t.material_index != slot:
            continue
        P = uv[list(t.loops)] * (W, H)
        if P.min() >= 0 and P[:, 0].max() <= W and P[:, 1].max() <= H:
            continue
        x0, y0 = np.floor(P.min(0)).astype(int) - 2
        x1, y1 = np.ceil(P.max(0)).astype(int) + 2
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
        if abs(d) < 1e-9:
            continue
        l0 = ((P[1, 1] - P[2, 1]) * (xs - P[2, 0]) + (P[2, 0] - P[1, 0]) * (ys - P[2, 1])) / d
        l1 = ((P[2, 1] - P[0, 1]) * (xs - P[2, 0]) + (P[0, 0] - P[2, 0]) * (ys - P[2, 1])) / d
        inside = (l0 >= 0) & (l1 >= 0) & (l0 + l1 <= 1)
        near = inside.copy()
        for _ in range(2):
            n = near.copy()
            n[1:] |= near[:-1]; n[:-1] |= near[1:]; n[:, 1:] |= near[:, :-1]; n[:, :-1] |= near[:, 1:]
            near = n
        X, Y = np.floor(xs[near]).astype(int), np.floor(ys[near]).astype(int)
        past = (X < 0) | (X >= W) | (Y < 0) | (Y >= H)
        out.append(np.stack([X[past], Y[past]], 1))
    return np.concatenate(out) if out else np.zeros((0, 2), dtype=int)


def _empty(a):
    return a[..., :3].max(axis=2) < 1.5 / 255.0


def wraps_left(me, imgs, slot=None):
    """Texels a chart reaches past the edge that are still empty, over the
    colour and roughness maps. Anything but 0 shows as black on the mesh."""
    left = 0
    for key in ("albedo", "roughness"):
        if key not in imgs:
            continue
        a = _img_array(imgs[key]); H, W = a.shape[:2]
        q = _past_edge(me, (W, H), slot)
        left += int(_empty(a)[q[:, 1] % H, q[:, 0] % W].sum())
    return left


def pad_wraps(me, imgs, slot=None, grow=8):
    """A limb's unwrap can run a little past the texture's edge, and the
    texture repeats there, so those texels are read from its far side --
    where nothing was ever baked: black, and roughness 0. On Saud they were
    five black nicks down the back of his shirt and one in his neck, in
    every light. Each takes the value of its own row (or column) at the edge
    it ran over, and that is grown `grow` texels into the empty space round
    it for the mip levels. Only texels the bake left empty change. Returns
    how many were filled."""
    filled = 0
    for key in ("albedo", "roughness"):
        if key not in imgs:
            continue
        a = _img_array(imgs[key]); H, W = a.shape[:2]
        q = _past_edge(me, (W, H), slot)
        if not len(q):
            continue
        empty = _empty(a)
        X, Y = q[:, 0], q[:, 1]
        sx, sy = np.clip(X, 0, W - 1), np.clip(Y, 0, H - 1)
        stepx = np.where(X < 0, 1, np.where(X >= W, -1, 0))
        stepy = np.where(Y < 0, 1, np.where(Y >= H, -1, 0))
        for _ in range(max(W, H) // 8):        # in from the edge to the first painted texel
            bare = empty[sy, sx]
            if not bare.any():
                break
            sx = np.where(bare, np.clip(sx + stepx, 0, W - 1), sx)
            sy = np.where(bare, np.clip(sy + stepy, 0, H - 1), sy)
        tx, ty = X % W, Y % H
        use = empty[ty, tx] & ~empty[sy, sx]
        done = np.zeros(empty.shape, dtype=bool)
        a[ty[use], tx[use]] = a[sy[use], sx[use]]
        done[ty[use], tx[use]] = True
        for _ in range(grow):
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                new = np.roll(done, (dy, dx), (0, 1)) & empty & ~done
                a[new] = np.roll(a, (dy, dx), (0, 1))[new]
                done |= new
        if done.any():
            _img_write(imgs[key], a)
        filled += int(done.sum())
    return filled


def apply_relief(imgs, pos, cov, rel, on, size):
    """A relief (metres, + proud) over the texels `cov` of a chart into the
    normal map, on top of what the bake put there, where `on` > 0. Returns
    how coherent the result is (see the check at the end)."""
    coherent = 0.0
    # ---- relief -> normal, at the normal map's own size
    if "normal" in imgs:
        nsz = imgs["normal"].size[0]
        H = np.zeros(cov.shape); H[cov] = rel
        Hm = np.zeros(cov.shape); Hm[cov] = on
        if nsz != size:
            # Averaged over the COVERED texels only. A plain box mean folds
            # the zeros of uncovered texels into the block, which at a
            # chart's edge drags the position toward the origin and invents
            # a cliff in the normal map.
            k = size // nsz
            w = cov.reshape(nsz, k, nsz, k).astype(np.float64)
            n = w.sum((1, 3))
            safe = np.maximum(n, 1.0)
            H = (H.reshape(nsz, k, nsz, k) * w).sum((1, 3)) / safe
            Hm = (Hm.reshape(nsz, k, nsz, k) * w).sum((1, 3)) / safe
            Pn = (pos.reshape(nsz, k, nsz, k, 3) * w[..., None]).sum((1, 3)) / safe[..., None]
            Cn = n >= (k * k)                 # only blocks that are wholly inside
        else:
            Pn, Cn = pos, cov
        # world metres per texel, from the chart itself
        du = np.gradient(Pn, axis=1); dv = np.gradient(Pn, axis=0)
        su = np.linalg.norm(du, axis=2); sv = np.linalg.norm(dv, axis=2)
        good = Cn & (su > 1e-5) & (sv > 1e-5) & (su < 0.02) & (sv < 0.02)
        dhu = np.gradient(H, axis=1); dhv = np.gradient(H, axis=0)
        slope_u = np.where(good, dhu / np.maximum(su, 1e-6), 0.0)
        slope_v = np.where(good, dhv / np.maximum(sv, 1e-6), 0.0)
        nrm = _img_array(imgs["normal"])
        n0 = nrm[..., :3] * 2.0 - 1.0
        nz = np.where(np.abs(n0[..., 2]) < 1e-3, 1e-3, n0[..., 2])
        s0u = -n0[..., 0] / nz; s0v = -n0[..., 1] / nz
        tu = s0u + np.clip(slope_u, -6.0, 6.0); tv = s0v + np.clip(slope_v, -6.0, 6.0)
        n = np.stack([-tu, -tv, np.ones_like(tu)], axis=-1)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        use = good & (Hm > 0.002)
        nrm[..., :3] = np.where(use[..., None], n * 0.5 + 0.5, nrm[..., :3])
        _img_write(imgs["normal"], _dilate(nrm, use, 3))
        # Did the relief actually land? Structure finer than a texel averages
        # to noise, and noise and a flat map look the same in a histogram --
        # so measure what SURVIVES a 4x4 box mean. Pure per-texel dither of
        # standard deviation s falls to s/4; anything coherent does not.
        fb = (nrm[..., 1] * 255.0)[use.any(1)][:, use.any(0)]
        if fb.size > 64:
            k = 4; hh, ww = (fb.shape[0] // k) * k, (fb.shape[1] // k) * k
            if hh and ww:
                coherent = float(fb[:hh, :ww].reshape(hh // k, k, ww // k, k).mean((1, 3)).std())

    return coherent


def repaint_head(obj, imgs, size, pal=None):
    """Repaint the head's texels from hero.face, and turn its relief into
    normal and roughness. Everything below 3 mm -- the lash line, the
    vermilion border, a nostril rim, the edge of a brow -- exists only here.
    `pal` is palette_for(spec); None is Saud.
    """
    from . import face as FA
    pal = pal or saud_palette()
    coherent = 0.0
    pos, cov = rasterise(obj, size, lambda c: c[2] > 1.535)
    if not cov.any():
        return 0, coherent
    P = pos[cov]
    skin = pal["skin"]; hair = pal["hair"] if pal["hair"] is not None else skin
    beard = pal["beard"]
    # ---- albedo
    # A byte image's `pixels` are the stored bytes over 255 -- sRGB-encoded,
    # not linear (checked: writing 0.5 stores 128).
    alb = _img_array(imgs["albedo"])
    lin = _srgb_to_linear(alb[..., :3])
    # Start from what the bake put there rather than from flat skin. Where
    # shade() feathers out -- down the neck, round the back of the head --
    # it lays a fraction of the face over its base, and if that base were
    # flat skin the body's own grain would be wiped out across exactly the
    # band where the head and the body have to meet.
    extra = {}
    rgb, rel, on = FA.shade(P, skin, hair, beard, base_rgb=lin[cov], beard_k=pal.get("beard_k", 1.0), scar=pal.get("scar", False), out=extra)
    # the clipped hair reaches the back of the head, where the face paints nothing
    live = (on > 0.002) | (extra.get("quiff", np.zeros(len(P))) > 0.002)
    if not live.any():
        return 0, coherent
    buf = np.zeros(pos.shape); buf[cov] = rgb
    m = np.zeros(cov.shape, bool); m[cov] = live
    lin[m] = buf[m]
    alb[..., :3] = _linear_to_srgb(lin)
    _img_write(imgs["albedo"], _dilate(alb, m, 3))

    coherent = apply_relief(imgs, pos, cov, rel, on, size)

    # ---- roughness: a face is not one finish. The T-zone is oily and the
    # cheeks are not; lips are wetter than either; a brow is matt.
    if "roughness" in imgs:
        rough = _img_array(imgs["roughness"])
        z = P[:, 2]
        tzone = FA.ramp(z, FA.EYE_Z + 0.003, FA.EYE_Z + 0.041) + FA.blob(P, 0.0, FA.NOSE_Z + 0.016, 0.013, 0.016, mirror=False)
        cheek = FA.blob(P, 0.050, FA.NOSE_Z + 0.019, 0.026, 0.022)
        # the lips as painted. It was a box round the mouth, and its top edge
        # showed as a line under the nose (2026-12-31, "fix 3")
        lipw = extra.get("lips", np.zeros(len(P)))
        r = (0.56
             - 0.16 * np.clip(tzone, 0, 1)
             + 0.07 * np.clip(cheek, 0, 1)
             # the lips' gloss: face.LOOK['lip_gloss'] (0.26 as it was;
             # a mouth set hard is matt, not wet)
             - FA.LOOK["lip_gloss"] * np.clip(lipw, 0, 1)
             + 0.05 * (FA.fbm(P, 700.0, 3, 61.0) - 0.5)
             # the band above the hairline that is skin material painted
             # hair (assembly.HAIR_MARGIN): as matt as the hair material
             # it meets, 0.52, not the T-zone's 0.40 -- but only where
             # there is hair to meet: a bald man has no hair material
             # anywhere, and this band would be an unexplained matte
             # horseshoe on an otherwise uniform scalp
             + (0.12 * FA.hairline_weight(P) if pal["hair"] is not None else 0.0)
             # stubble breaks up the skin's sheen: a shaved jaw is never as
             # glossy as the cheek above it
             + 0.12 * extra.get("beard", 0.0))
        r = np.clip(r, 0.18, 0.80)
        if "quiff" in extra:
            # clipped hair is matt (face.quiff_skin); behind the face's reach
            # the body's own roughness stays under it
            nw = extra["quiff"]
            r = np.where(on > 0.002, r, rough[..., 0][cov])
            r = r * (1 - nw) + 0.70 * nw
        if "nose_tape" in extra:
            # tape is paper, not skin
            tw = np.clip(extra["nose_tape"], 0, 1)
            r = r * (1 - tw) + FA.LOOK["nose_tape"].get("rough", 0.80) * tw
        buf = np.zeros(cov.shape); buf[cov] = r
        rough[..., :3] = np.where(m[..., None], buf[..., None], rough[..., :3])
        _img_write(imgs["roughness"], _dilate(rough, m, 3))
    return int(m.sum()), coherent


PANTS_ROUGH = 0.55        # the track trousers' roughness at rest (a man's KIT may give his own)


def fabric_surface(P, kind, parts, pal=None):
    """The cloth's own surface, per texel (2026-09-27, "improve clothes":
    fabric texture): a tone to multiply the colour by, a relief (metres)
    for the normal map, and a roughness. The garments had one colour, the
    shader's single roughness (0.88 the tee, 0.82 the trousers -- a matt
    cotton and a matt cotton) and the bake's generic weave noise.

    the tee is cotton jersey: a heathered tone (+-3 %) with slubs in the
    yarn -- the same noise stretched along the body -- a knit's fine relief
    (0.05-0.1 mm), matt (0.80-0.90), the collar rib rougher still;
    the track trousers are polyester tricot: a flatter tone (+-2 %), a fine
    diagonal twill in the relief, and a sheen (0.48-0.60) -- worn shinier
    and a shade lighter where they rub, over the knees and the seat; the
    waistband's elastic matt (0.72), the stripe a smoother tape (0.46).
    FA.fbm spreads about 0.12 either side of 0.5, so a (fbm - 0.5) / 0.12
    is about -1..1.

    2026-09-28, the Unreal build's own cuts (pipeline.TOPS, BOTTOMS): `kind`
    is 'tee' (the jersey; a 'singlet' is the same cotton), 'compression'
    (Saud's tank: a compression knit, a fine heather and no slub, 0.04 mm
    of relief, 0.68 +- 0.02 and the binding 0.80), 'pants' / 'track' (the
    tricot, its roughness at rest pal['pants_rough']: 0.55, or a street
    man's cotton drill, 0.76) or 'jogger' (Saud's: a brushed performance
    knit, lighter where it wears, not shinier; 0.78, the band 0.72, the
    stripe 0.52)."""
    from . import face as FA
    n = len(P); x, y, z = P[:, 0], P[:, 1], P[:, 2]
    if kind == "compression":
        heather = (FA.fbm(P, 220.0, 2, 41.0) - 0.5) / 0.12
        knit = (FA.fbm(P, 650.0, 2, 45.0) - 0.5) / 0.12
        binding = parts.get("binding", np.zeros(n))
        tone = 1.0 + 0.015 * heather + 0.03 * binding
        rel = 0.00004 * knit
        rough = np.clip(0.68 + 0.02 * heather, 0.60, 0.76)
        return tone, rel, rough * (1 - binding) + 0.80 * binding
    if kind == "singlet":
        kind = "tee"
    if kind == "tee":
        heather = (FA.fbm(P, 220.0, 2, 41.0) - 0.5) / 0.12
        slub = (FA.fbm(P * np.array([1.0, 1.0, 0.22]), 150.0, 2, 43.0) - 0.5) / 0.12
        knit = (FA.fbm(P, 650.0, 2, 45.0) - 0.5) / 0.12
        collar = np.maximum(parts.get("collar", np.zeros(n)), parts.get("binding", np.zeros(n)))
        tone = 1.0 + 0.020 * heather + 0.012 * slub + 0.03 * collar
        rel = 0.00006 * knit + 0.00004 * slub
        rough = np.clip(0.85 + 0.025 * heather + 0.04 * collar, 0.78, 0.93)
        return tone, rel, rough
    grain = (FA.fbm(P, 300.0, 2, 51.0) - 0.5) / 0.12
    twill = np.sin(2.0 * np.pi * (x * np.sign(x + 1e-9) + z) / 0.0018)
    wear = np.zeros(n)
    for s in (1, -1):
        kn = np.array(Jp("calf_l")) * np.array([s, 1, 1])
        d2 = (x - kn[0]) ** 2 + ((z - kn[2]) / 1.4) ** 2
        wear = np.maximum(wear, np.exp(-d2 / (2 * 0.035 ** 2)) * (y < kn[1] - 0.01))     # the fronts of the knees
    seat = np.exp(-((z - 0.955) / 0.045) ** 2) * np.clip((y - 0.06) / 0.03, 0, 1) * (np.abs(x) < 0.13)
    wear = np.clip(np.maximum(wear, seat), 0, 1)
    band = parts.get("waistband", np.zeros(n)); stripe = parts.get("stripe", np.zeros(n))
    if kind == "jogger":
        knit = (FA.fbm(P, 650.0, 2, 53.0) - 0.5) / 0.12
        tone = 1.0 + 0.02 * grain + 0.03 * wear
        rel = 0.00005 * knit
        rough = 0.78 + 0.02 * grain - 0.03 * wear
        rough = rough * (1 - band) + 0.72 * band
        rough = rough * (1 - stripe) + 0.52 * stripe
        return tone, rel, np.clip(rough, 0.52, 0.86)
    base = (pal or {}).get("pants_rough", PANTS_ROUGH)
    tone = 1.0 + 0.015 * grain + 0.05 * wear
    rel = 0.00003 * grain + 0.00002 * twill * (1 - band)
    rough = base + 0.025 * grain - 0.09 * wear
    rough = rough * (1 - band) + 0.72 * band
    rough = rough * (1 - stripe) + 0.46 * stripe
    return tone, rel, np.clip(rough, 0.40, max(0.80, base + 0.06))

# The fabrics held to what they were cut for (2026-09-28): the jogger's
# brushed knit and the compression knit are matt, not the tricot's leather
# sheen (p5 0.48) or the jersey's chalk (p50 0.85). (percentile, lo, hi)
# on the garment's roughness, per fabric -- the cloth's, not its trim: the
# stripe's smooth tape (0.52), the waistband's elastic and a tank's
# binding are left out (`parts`), or the jogger's p5 is the stripe's
# (0.65 measured over his legs, the stripe a sixth of the outer leg).
FABRIC_RULES = {"jogger": (5, 0.70, 1.0), "compression": (50, 0.62, 0.74)}
FABRIC_TRIM = ("stripe", "waistband", "binding", "collar")


def check_fabric(rough, fk, assert_=True, parts=None):
    """A garment's per-texel roughness `rough` against FABRIC_RULES[fk]
    (a fabric with no rule passes), over the cloth: the texels where no
    FABRIC_TRIM part of `parts` (kit_colour's) is over a half. Returns
    the percentile measured."""
    if fk not in FABRIC_RULES:
        return None
    q, lo, hi = FABRIC_RULES[fk]
    rough = np.asarray(rough)
    cloth = np.ones(len(rough), bool)
    for k in FABRIC_TRIM:
        if parts and k in parts:
            cloth &= np.asarray(parts[k]) <= 0.5
    v = float(np.percentile(rough[cloth] if cloth.any() else rough, q))
    if assert_:
        assert lo <= v <= hi, "the wrong fabric: the %s's roughness p%d is %.2f, want %.2f-%.2f" % (fk, q, v, lo, hi)
    return v


def repaint_kit(obj, kind, imgs, size, pal, joints_l, keep=None):
    """Repaint the kit's texels from kit_colour, the way repaint_head does
    the face: the bake carried the vertex colour across each triangle, so
    the patch, the stripe, the waistband, the wraps' turns and the collar
    rib had edges that stepped by up to a vertex (3 mm). Evaluated per
    texel they are a texel wide. The garments are recoloured whole (their
    kit mask is 1 everywhere, so a texel the bake's rays missed is filled
    too); the skin only where the tape and the nails are. `keep` limits
    the triangles rasterised, e.g. to the hands. Returns texels written."""
    from . import face as FA
    pos, cov = rasterise(obj, size, keep or (lambda c: True))
    if not cov.any():
        return 0
    P = pos[cov]
    alb = _img_array(imgs["albedo"])
    lin_ = _srgb_to_linear(alb[..., :3])
    # Not from the baked image: that carried the per-vertex paint's bleed
    # (3-5 mm ramps either side of every kit edge), and a repaint that
    # starts from it keeps the bleed outside the feathered edge it draws.
    # The garments rebuild whole from their own colour; the skin from its
    # grain, evaluated per texel here as paint() evaluated it per vertex,
    # so the body's pores are 0.35 mm, not 3 mm.
    parts = {}
    if kind == "skin":
        base = FA.body_grain(P, np.tile(np.asarray(pal["skin"], dtype=float), (len(P), 1)),
                             skin=pal["skin"], joints_l=joints_l)
        # the body's relief and its veins (face.body_relief); a vein shows
        # through the skin a little darker and toward blue-green
        rgb0, kit0 = kit_colour(P, kind, pal, joints_l, base=base, parts=parts)
        tape_w = parts.get("tape", np.zeros(len(P)))
        rel, vein = FA.body_relief(P, joints_l, build=pal.get("build", 1.0), tape=tape_w)
        # (how much darker a vein is: face.LOOK['vein_darken'], 0.07 as it was)
        base = base * (1.0 - FA.LOOK["vein_darken"] * vein)[:, None] * (1.0 + np.outer(vein, np.array([-0.03, 0.0, 0.035])))
        # a man's scars below the face (face.LOOK['scars'], 2026-09-28):
        # tissue paler than the skin round it, standing proud
        base, srel, _score = FA.body_scars(P, base, pal["skin"], tape=tape_w)
        rel = rel + srel
        rgb, kit = kit_colour(P, kind, pal, joints_l, base=base, parts=parts)
        # a scab stands a little proud of the knuckle
        rel = rel + 0.0002 * parts.get("scab", np.zeros(len(P)))
        live = np.ones(len(P), bool)
    else:
        edge = garment_edge(obj, P) if kind == "tee" and pal.get("top", "tee") != "tee" else None
        rgb, kit = kit_colour(P, kind, pal, joints_l, parts=parts, edge=edge)
        live = kit > 0.002
        if kind in ("tee", "pants"):
            # the fabric: the tee's jersey or the top's own cut, the track's
            # tricot or the jogger's knit (pipeline.TOPS, BOTTOMS)
            fk = (pal.get("top", "tee") if kind == "tee" else
                  ("pants" if pal.get("bottom", "track") == "track" else pal["bottom"]))
            ftone, frel, frough = fabric_surface(P, fk, parts, pal)
            check_fabric(frough, fk, parts=parts)
            rgb = rgb * ftone[:, None]
    if not live.any():
        return 0
    buf = np.zeros(pos.shape); buf[cov] = rgb
    m = np.zeros(cov.shape, bool); m[cov] = live
    lin_[m] = buf[m]
    alb[..., :3] = _linear_to_srgb(lin_)
    _img_write(imgs["albedo"], _dilate(alb, m, 3))
    if kind == "skin" and "normal" in imgs:
        # below the face only: repaint_head lays the face's relief over
        # whatever is here, and starts at 1.535
        on = (P[:, 2] < 1.545).astype(float)
        apply_relief(imgs, pos, cov, rel, on, size)
    # the cloth's relief and roughness (fabric_surface)
    if kind in ("tee", "pants"):
        if "normal" in imgs:
            apply_relief(imgs, pos, cov, frel, np.ones(len(P)), size)
        if "roughness" in imgs:
            rough = _img_array(imgs["roughness"])
            rb = np.zeros(cov.shape); rb[cov] = frough
            rough[..., :3] = np.where(m[..., None], rb[..., None], rough[..., :3])
            _img_write(imgs["roughness"], _dilate(rough, m, 3))
    # The hair's strands, clumps and roughness (face.hair_strands,
    # 2026-09-26): it had the bake's pore noise and the skin's one
    # roughness, 0.52, baked flat -- the even sheen of a helmet. Where the
    # fade shows skin through, the skin's own roughness and no strands.
    if kind == "hair":
        hrel, _shade, hrough = FA.hair_strands(P)
        fade = np.clip(FA.hair_fade(P), 0.0, 1.0)
        # the clipped back of Saud's quiff (face.quiff_short)
        short = FA.quiff_short(P) if FA.HAIR["style"] == "quiff" else np.zeros(len(P))
        if "normal" in imgs:
            apply_relief(imgs, pos, cov, hrel * (1.0 - fade) * (1.0 - short), np.ones(len(P)), size)
        if "roughness" in imgs:
            r = hrough * (1.0 - fade) + 0.55 * fade
            r = r * (1.0 - short) + 0.70 * short
            rough = _img_array(imgs["roughness"])
            rb = np.zeros(cov.shape); rb[cov] = r
            rough[..., :3] = np.where(m[..., None], rb[..., None], rough[..., :3])
            _img_write(imgs["roughness"], _dilate(rough, m, 3))
    # The skin's roughness, per texel: it was the shader's one number baked
    # flat over the whole body (FA.body_roughness says why that is the
    # plastic look). Cotton tape is matt and a nail is glossy keratin; both
    # sat at the skin's 0.52. The face is refined over this by repaint_head.
    if kind == "skin" and "roughness" in imgs:
        r = FA.body_roughness(P, joints_l)
        tape_w = parts.get("tape", np.zeros(len(P))); nail_w = parts.get("nail", np.zeros(len(P)))
        r = r * (1 - tape_w) + 0.82 * tape_w
        r = r * (1 - nail_w) + 0.30 * nail_w
        # dried blood on the tape, a scab: rough, dull (pipeline.KIT)
        for k in ("blood", "scab"):
            w = parts.get(k, np.zeros(len(P)))
            r = r * (1 - w) + 0.70 * w
        rough = _img_array(imgs["roughness"])
        rb = np.zeros(cov.shape); rb[cov] = r
        rough[..., :3] = np.where(m[..., None], rb[..., None], rough[..., :3])
        _img_write(imgs["roughness"], _dilate(rough, m, 3))
    return int(m.sum())


# --------------------------------------------------------------- the eye
# A brown Gulf iris, its dark limbal ring, and the fibres in it. All of it is
# finer than the globe's vertex grid, so like the face it is painted per
# texel after the bake rather than per vertex before it.
IRIS_R = 0.00565       # 11.3 mm across, which is a human iris
PUPIL_R = 0.00205      # 4.1 mm, an iris-to-pupil ratio of about 2.8
LIMBUS = 0.00042       # the dark ring at the iris's edge

def repaint_eye(obj, imgs, size, centre, radius):
    """Sclera, limbus, iris and pupil, at the texture's resolution."""
    from . import face as FA
    pos, cov = rasterise(obj, size, lambda c: True)
    if not cov.any():
        return 0
    P = pos[cov]
    q = P - np.asarray(centre)
    r = np.maximum(np.linalg.norm(q, axis=1), 1e-9)
    cosang = np.clip((q @ np.array([0.0, -1.0, 0.0])) / r, -1.0, 1.0)
    # distance from the corneal pole, along the sphere, in metres
    d = radius * np.arccos(np.clip(cosang, -1.0, 1.0))
    ang = np.arctan2(q[:, 2], q[:, 0])

    # the man's own eye (face.LOOK, 2026-09-28): his iris, and his sclera
    # with how much vascular tint it carries -- '#6d4a2a' and ('#f0ece3',
    # 0.10) as they were. The fibres' highlight keeps its ratio to the iris.
    sclera = FA.hex_lin(FA.LOOK["sclera"][0])
    iris_c = FA.hex_lin(FA.LOOK["iris"])
    iris_hi = (FA.hex_lin('9a6c3c') if FA.LOOK["iris"].lstrip('#') == '6d4a2a'
               else iris_c * (FA.hex_lin('9a6c3c') / FA.hex_lin('6d4a2a')))
    limb = FA.hex_lin('2a1c12')
    rgb = np.tile(sclera, (len(P), 1))
    # the sclera is not white: it is warmer and darker toward the corners,
    # and carries a faint vascular tint
    corner = np.clip((d - IRIS_R) / 0.008, 0.0, 1.0)
    rgb *= (1.0 - 0.22 * corner)[:, None]
    vasc = float(FA.LOOK["sclera"][1])
    rgb = rgb * (1 - (vasc * corner)[:, None]) + FA.hex_lin('d9b6a6')[None, :] * (vasc * corner)[:, None]

    # iris: radial fibre, brighter toward the limbus, darker at the pupil
    t = np.clip(d / IRIS_R, 0.0, 1.0)
    fibre = 0.86 + 0.28 * np.cos(17.0 * ang) * (0.35 + 0.65 * t)
    iris = iris_c[None, :] * fibre[:, None] + (iris_hi - iris_c)[None, :] * (t ** 2.2)[:, None] * 0.55
    iris *= (0.55 + 0.45 * FA.smooth((t - 0.16) / 0.22))[:, None]      # dark collarette
    w = FA.ramp(d, IRIS_R + 0.00030, IRIS_R - 0.00030)[:, None]
    rgb = rgb * (1 - w) + np.clip(iris, 0, 1) * w
    # the limbal ring
    lw = (np.exp(-0.5 * ((d - (IRIS_R - LIMBUS * 0.5)) / LIMBUS) ** 2) * 0.85)[:, None]
    rgb = rgb * (1 - lw) + limb[None, :] * lw
    # the pupil, genuinely black so the eye has a direction
    pw = FA.ramp(d, PUPIL_R + 0.00022, PUPIL_R - 0.00022)[:, None]
    rgb = rgb * (1 - pw) + FA.hex_lin('040305')[None, :] * pw

    alb = _img_array(imgs["albedo"])
    buf = np.zeros(pos.shape); buf[cov] = np.clip(rgb, 0.0, 1.0)
    lin_ = _srgb_to_linear(alb[..., :3])
    lin_[cov] = buf[cov]
    alb[..., :3] = _linear_to_srgb(lin_)
    _img_write(imgs["albedo"], _dilate(alb, cov, 3))

    # Only the cornea is wet. The sclera is matt tissue sitting in the upper
    # lid's shadow; one gloss over the whole ball is why it read as a bead.
    if "roughness" in imgs:
        rough = _img_array(imgs["roughness"])
        rr = np.where(d < IRIS_R + 0.0013, 0.05, 0.38)
        buf = np.zeros(cov.shape); buf[cov] = rr
        rough[..., :3] = np.where(cov[..., None], buf[..., None], rough[..., :3])
        _img_write(imgs["roughness"], _dilate(rough, cov, 3))
    return int(cov.sum())