#!/usr/bin/env python3
"""The comic's effects (2027-01-02, "fix sfv"): what M_Anime_Frame draws for a
blow, fire, Saud's rage and the System's events while SaudAnime::bComicStyle
is true, in place of real_fx.py's.

    python3 Tools/look/comic_fx.py            the checks
    python3 Tools/look/comic_fx.py --say      ... and what each of them measured
    python3 Tools/look/comic_fx.py --bite     each check broken once
    python3 Tools/look/comic_fx.py --hlsl     the shader's code, built with g++
                                              and run against this file's numpy

Until then the comic wore the realistic style's sparks, glow and smoke over a
world of flat colour and black line. These are drawn the way the world is: a
few flat colours (COLOURS), every shape in a line of ink, round dots thinning
out past its edge; no glow, and nothing half there.

A blow is a jagged star at the contact, chips flying off the way it went and
a crescent running out; from a heavy blow up a burst stands behind the two
men, and a super hit rolls dust off the ground. They are the colours of fire;
what a guard stops, and a parry, are bone. HAWK FIST is six tongues of flame
on the fist, a burst of fire behind the man where it lands, with puffs of
smoke, and one crescent of flame along the fist's path. Saud's rage is flames
standing on his own outline. A level is a ring on the ground with shards of
light standing out of it; a skill and a rank three crescents and chips; a gate
opened a star in a ring.

Everything else is real_fx.py's: what each effect is told, how long it lasts,
the figure pixels (148 px = 180 cm) it is measured in, the path of a trail and
the comic's white swoosh. Its effects() and anime_look._real_frame() hand over
to these when LOOK["COMIC_FX"] is 1. Each hlsl_*() is mirrored by the numpy
function of the same name.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import real_fx as R  # noqa: E402

CFX = {
    "INK": 2.4, "INK_CHIP": 1.5, "INK_FIRE": 1.8,
    "CREAM": (1.00, 0.97, 0.86), "YELLOW": (1.00, 0.82, 0.16), "ORANGE": (1.00, 0.46, 0.06), "RED": (0.86, 0.13, 0.07),
    "BONE": (0.98, 0.95, 0.88), "STONE": (0.80, 0.74, 0.66),
    "BLUSH": (1.00, 0.90, 0.94), "PLUM": (0.47, 0.03, 0.29),
    "SAND_LIT": (0.97, 0.84, 0.60), "SAND_SHADE": (0.78, 0.55, 0.37),
    "SMOKE_LIT": (0.50, 0.43, 0.44), "SMOKE_SHADE": (0.29, 0.22, 0.27),
    "MEN_CM": 90.0,
    "NEAR_CM": 55.0,                       # a blow is hidden only by what is this much nearer than it: the two men's own arms come 46
    "DUST_NEAR_CM": 300.0,                 # ... and his dust: the ground it rolls over comes 2.9 m nearer under the lowest camera
    "CUT_CM": 2.0,                         # how sharply a shape is cut by what stands in front of it: half there, it was a grey one
    # dots round a burst
    "DOT_PX": 12.0, "DOT_R": 6.2, "DOT_REACH": 8.5,
    # the star at the contact: light, heavy, super, guard, parry
    "STAR_N": (8, 9, 11, 7, 4), "STAR_L": (11.0, 14.0, 17.0, 9.0, 21.0), "STAR_W": (3.8, 4.9, 5.9, 3.2, 3.0), "STAR_SHORT": (0.66, 0.66, 0.66, 0.66, 0.42),
    "STAR_HOLD": (0.045, 0.060, 0.080, 0.035, 0.060), "STAR_END": (0.12, 0.16, 0.21, 0.10, 0.17), "STAR_LEAN": 0.25,
    # the burst behind the men
    "BACK_N": (0, 13, 17, 0, 0), "BACK_L": (1.0, 40.0, 70.0, 1.0, 1.0), "BACK_W": (1.0, 8.2, 12.5, 1.0, 1.0), "BACK_SHORT": 0.62, "BACK_LEAN": 0.22,
    "BACK_HOLD": (0.0, 0.065, 0.085, 0.0, 0.0), "BACK_END": (0.01, 0.17, 0.24, 0.01, 0.01),
    # the chips
    "N": (7, 11, 18, 5, 10), "W": (0.85, 1.0, 1.25, 0.7, 0.8), "LONG": 5.0,
    # the ring
    "SNAP_R0": (6.0, 8.0, 10.0, 4.0, 8.0), "SNAP_R1": (20.0, 31.0, 48.0, 15.0, 46.0), "SNAP_S": (0.13, 0.17, 0.22, 0.11, 0.24), "SNAP_W": (1.2, 1.6, 2.2, 1.0, 2.0),
    # a super hit's ground
    "PUFF_N": 15, "PUFF_R": (4.0, 11.5), "PUFF_DRAW": 0.75, "BLAST_N": 14, "GRIT_N": 9, "GRIT_W": (1.0, 2.0), "GROUND_BOX": (134.0, 66.0),
    # the flame on the fist
    "FLAME_BODY": 8.2, "FLAME_N": 6, "FLAME_L": 30.0, "FLAME_W": 4.6, "FLAME_SIDE": 6.2, "FLAME_UP": 1.2, "LICK_N": 3, "FLAME_BOX": 72.0,
    # the burst of fire
    "BURN_N": 15, "BURN_L": (30.0, 72.0), "BURN_W": (9.0, 11.5), "BURN_BEND": 0.42, "BURN_RISE": 22.0, "BURN_HOLD": 0.20, "SMOKE_N": 6, "SMOKE_R": (5.0, 11.0), "BURN_BOX": (130.0, 130.0, -38.0),
    # the rage
    "AURA_BOX": (152.0, 122.0, -12.0), "AURA_H": 27.0, "AURA_CELL": 11.5, "AURA_LEAN": 0.55, "AURA_HEART": -36.0, "AURA_FAN": 34.0, "AURA_IN": 5.0, "AURA_FADE": 16.0, "AURA_STEPS": 10, "AURA_STEP": 2.8, "AURA_HALVE": 3, "AURA_TAPS": 8, "AURA_TAP_PX": 1.9,
    "AURA_RATE": 5.5, "AURA_SWAY": 2.4, "AURA_RIM_PX": 1.5, "EYE_L": 4.6, "EYE_W": 1.0,
    # the System's events
    "SHARD_N": 9, "SHARD_W": 7.5, "SHARD_RISE_N": 9, "SHARD_BOX": (74.0, 205.0, -165.0), "RING_CHIPS": 10,
    "GATE_W": 0.15,
    # a burning punch's trail
    "TEETH": 7.0, "TOOTH": 1.05, "TOOTH_LEAN": 1.5,
}

TIERED = ("STAR_N", "STAR_L", "STAR_W", "STAR_SHORT", "STAR_HOLD", "STAR_END", "BACK_N", "BACK_L", "BACK_W", "BACK_HOLD", "BACK_END",
          "N", "W", "SNAP_R0", "SNAP_R1", "SNAP_S", "SNAP_W")            # one number for each kind of blow
COLOURS = ("CREAM", "YELLOW", "ORANGE", "RED", "BONE", "STONE", "BLUSH", "PLUM", "SAND_LIT", "SAND_SHADE", "SMOKE_LIT", "SMOKE_SHADE")


# ------------------------------------------- what has one seed for ever: both halves read these
def _tongues():
    """The flame on the fist: (where across it, -1..1; its length, a share of FLAME_L; how often a second it breathes;
    when; its width, a share of FLAME_W; when it sways)."""
    n, rows = CFX["FLAME_N"], []
    for m in range(n):
        h1, h2 = R._hsh(m, 3.0, 81.0), R._hsh(m, 3.0, 82.0)
        at = (2.0 * m + 1.0) / n - 1.0
        rows.append((at, 0.46 + 0.50 * (1.0 - abs(at)) + 0.22 * h1, 1.9 * (0.8 + 0.5 * h2), h1, 0.75 + 0.35 * h2, h2))
    return rows


def _shards():
    """A level's shards: (where across the ring, in its widths; its height, a share of the pillar's; how much of that
    it stands at; when it shakes; its width; how far its foot is toward us, the ring's back and front by turns)."""
    n, rows = CFX["SHARD_N"], []
    for i in range(n):
        h1, h2 = R._hsh(i, 2.0, 21.0), R._hsh(i, 2.0, 22.0)
        m = (2.0 * i + 1.0) / n - 1.0
        rows.append((m * 0.92, 1.0 - 0.52 * abs(m) - 0.20 * (i % 2), 0.86 + 0.20 * h1, h2, CFX["SHARD_W"] * (0.8 + 0.4 * h2) * (1.0 - 0.3 * abs(m)),
                     (11.0 if i % 2 else -9.0) * math.sqrt(max(1.0 - m * m, 0.0))))
    return rows


def _risers():
    """The chips that go up with them: (where across; when; how fast; how big)."""
    rows = []
    for i in range(CFX["SHARD_RISE_N"]):
        h1, h2, h3 = (R._hsh(i, 2.0, k) for k in (23.0, 24.0, 25.0))
        rows.append(((2.0 * h1 - 1.0) * 1.35, h2, 1.3 + 0.7 * h3, 1.1 + 0.9 * h3))
    return rows


def _ring_chips():
    """The chips a skill's ring throws out, then a rank's: (the way each flies, how far out of the ring, how big)."""
    n, rows = CFX["RING_CHIPS"], []
    for r in (0, 1):
        for i in range(n):
            h1, h2 = R._hsh(i, 2.0 + r, 26.0), R._hsh(i, 2.0 + r, 27.0)
            a = 6.2831853 * (i + 0.7 * h1) / n
            rows.append((math.cos(a), math.sin(a), 0.80 + 0.40 * h2, (0.9 + 0.8 * h2) * (1.25 if r else 1.0)))
    return rows


# ------------------------------------------------------------------- HLSL
# A Custom node is one function with no others in it, so each shape is a piece of text these write in where it is
# wanted, its own names (Sp.., Ch.., Rg.., Bk.., Tg..) in its own braces.
def _x(v):
    """A number in full: a read that lands by a texel's edge, or a hash, has to come out as numpy's does."""
    s = "%.17g" % v
    return s if "." in s or "e" in s else s + ".0"


def _rows(name, rows):
    """HLSL: a constant array of float2, float3 or float4."""
    k = len(rows[0])
    return "const float%d %s[%d] = { %s };" % (k, name, len(rows), ", ".join("float%d(%s)" % (k, ", ".join(_x(v) for v in r)) for r in rows))


def _hash(out, i, seed, keys):
    """HLSL: real_fx's _hsh() of `i` for two to four keys at once."""
    n = len(keys)
    return "float%d %s = frac(sin(%s * 12.9898 + %s * 78.233 + float%d(%s)) * 43758.5453);" % (n, out, i, seed, n, ", ".join(_x(k * 37.719) for k in keys))


def _dict():
    d = R._dict()
    L = R._look()
    for k, v in CFX.items():
        if k in COLOURS:
            d["C_" + k] = R._f3(v)
        elif k in TIERED:
            d["C_" + k] = R._pick(v)
        elif isinstance(v, tuple):
            d.update({"C_%s%d" % (k, i): _x(c) for i, c in enumerate(v)})
        else:
            d["C_" + k] = _x(v)
    for k in ("BLAST_N", "PUFF_N", "GRIT_N", "SMOKE_N", "BURN_N", "FLAME_N", "LICK_N", "SHARD_N", "SHARD_RISE_N", "RING_CHIPS", "AURA_TAPS", "AURA_STEPS", "AURA_HALVE"):
        d["I_" + k] = str(CFX[k])
    for k in ("INK", "INK_CHIP", "INK_FIRE", "AURA_TAP_PX"):
        d["C_" + k] = _x(CFX[k] / 1080.0)           # (1080-line pixels: shares of the picture's height)
    d["I_MAXN"], d["I_MAXBACK"], d["I_MAXSTAR"] = str(max(CFX["N"])), str(max(CFX["BACK_N"])), str(max(CFX["STAR_N"]))
    d["BACK_FAR"] = R._pick([1.42 * v + CFX["DOT_REACH"] / 0.45 + 1.0 for v in CFX["BACK_L"]])
    d["KEPT_PX"] = _x(L["LINE_FIGHTER_PX"] * L["OUTER_SHARE"])
    d["CM"] = _x(R._cm_per_px())
    d["TURN"] = _x(R.TURN)
    for k in ("BURST", "RANK"):
        d[k + "_FAR"] = _x(1.25 * L["SYS_%s_R" % k][1] + 8.0)
    return d


def _cv(d, pf):
    """HLSL: _cov()."""
    return "saturate(0.5 - (%s) / %s)" % (d, pf)


def _put(col, a):
    """HLSL: _lay()."""
    return "Out = lerp(Out, %s, %s);" % (col, a)


def _kept_hlsl(thr):
    """HLSL: _kept() of the men nearer than `thr` cm, off what hlsl_fire() read once."""
    return "max((KeptD.x < %(t)s ? 0.5 : 0.0) + (KeptD.y < %(t)s ? 0.5 : 0.0), (Fighter && D < %(t)s) ? 1.0 : 0.0)" % {"t": thr}


def _dots_hlsl(d, reach, size):
    """HLSL: _dots(), `DotAt` how far this pixel is from its dot's middle."""
    r = "%s * sqrt(saturate(1.0 - %s / (%s)))" % (size, d, reach)
    return "saturate((%(r)s - DotAt) * Lines + 0.5) * saturate(%(r)s - 0.3)" % {"r": r}


def _spike_hlsl(d, v, u, L, W, start, pf, T=0.9, bend=None, belly="0.0", sway="0.0", when="0.0"):
    """HLSL: one row of _spikes(): the float `d` down to the spike along `u`."""
    side = "dot(%s, float2(-%s.y, %s.x))" % (v, u, u)
    if bend:
        side += " - %s * SpP * (%s * SpP + %s * sin(6.2831853 * (1.1 * SpP + %s)))" % (L, bend, sway, when)
    lean = "%s / %s%s%s" % (W, L, "" if belly == "0.0" else " * (1.0 + 0.5 * %s)" % belly, " + 0.5 * abs(%s)" % bend if bend else "")
    return """if (%(W)s * (1.0 - %(s)s) > %(pf)s)                              // (run out to less than a pixel's width it is none)
            {
                float SpA = dot(%(v)s, %(u)s);
                float SpX = SpA / %(L)s;
                float SpP = max(SpX, 0.0);
                float SpC = abs(%(side)s);
                %(d)s = min(%(d)s, max(max((SpC - %(W)s * (1.0 - SpX)%(belly)s) / length(float2(1.0, %(lean)s)), (SpC - (SpA - %(s)s * %(L)s) * %(T)s) / %(Tn)s), (SpA - %(L)s) * 0.45));
            }""" % {"v": v, "u": u, "L": L, "W": W, "s": start, "side": side, "d": d, "lean": lean, "T": _x(T), "Tn": _x(math.hypot(1.0, T)), "pf": pf,
                    "belly": "" if belly == "0.0" else " * (1.0 + %s * SpP)" % belly}


def _star_hlsl(d, v, n, most, L, W, start, pf, sd, way, hk, short, lean, loose="1.0"):
    """HLSL: _spikes() of _star_rows(): `n` points round `sd`, every other one `short`, longer along `way`."""
    return """for (int StI = 0; StI < %(most)s; StI++)
        {
            if (StI < %(n)s)
            {
                %(hash)s
                float StA = %(sd)s + 6.2831853 * (StI + 0.5 * %(loose)s * (StH.x - 0.5)) / %(n)s;
                float2 StU = float2(cos(StA), sin(StA));
                float StL = %(L)s * ((StI == 0 || StI == 2 || StI == 4 || StI == 6 || StI == 8 || StI == 10 || StI == 12 || StI == 14 || StI == 16) ? 1.0 : %(short)s) * (1.0 + %(loose)s * (0.32 * StH.y - 0.16)) * (1.0 + %(lean)s * dot(StU, %(way)s));
                float StW = %(W)s * (0.55 + 0.45 * StL / %(L)s);
                %(spike)s
            }
        }""" % {"most": most, "n": n, "L": L, "W": W, "sd": sd, "way": way, "short": short, "loose": loose, "lean": lean,
                "hash": _hash("StH", "StI", "ShockSeed", (31.0 + hk, 32.0 + hk)), "spike": _spike_hlsl(d, v, "StU", "StL", "StW", start, pf)}


def _paint_hlsl(d, pf, ink, bands, show):
    """HLSL: _paint(): a line of ink round the shape, then one flat colour inside another."""
    return "\n        ".join([_put("InkD", "%s * %s" % (_cv("%s - %s" % (d, ink), pf), show))] +
                             [_put(c, "%s * %s" % (_cv(d if q is None else "%s + %s" % (d, q), pf), show)) for q, c in bands])


def _chip_hlsl(v, at, way, ln, w, col, show, pf, ink):
    """HLSL: _chip(): a flat kite, its head at `at`, `ln` long the way it flies."""
    return """{
                float2 ChV = %(v)s - %(at)s;
                float ChL = %(ln)s;
                float ChW = %(w)s;
                float ChA = dot(ChV, %(u)s) + ChL;
                float ChC = abs(dot(ChV, float2(-%(u)s.y, %(u)s.x)));
                float ChD = max(max((ChC - ChW / (0.68 * ChL) * ChA) / length(float2(1.0, ChW / (0.68 * ChL))), (ChC - ChW / (0.32 * ChL) * (ChL - ChA)) / length(float2(1.0, ChW / (0.32 * ChL)))),
                                max(-ChA, ChA - ChL) * 0.45);
                float ChO = %(show)s * saturate(2.0 * ChW / %(pf)s - 1.0);          // (thinner than a pixel it is gone)
                %(a)s
                %(b)s
            }""" % {"v": v, "at": at, "u": way, "ln": ln, "w": w, "show": show, "pf": pf,
                    "a": _put("InkD", _cv("ChD - min(%s, 0.7 * ChW)" % ink, pf) + " * ChO"), "b": _put(col, _cv("ChD", pf) + " * ChO")}


def _ring_hlsl(v, pf, ink, rr, hw, turn, cols, show):
    """HLSL: _ring(): three crescents on a circle, the line round them thinning as they do. (Nothing is worked out away
    from it: at its very middle there is no angle to ask for.)"""
    return """{
                float RgR = length(%(v)s);
                float RgM = %(rr)s;
                float RgH = %(hw)s;
                if (abs(RgR - RgM) < RgH + %(ink)s + %(pf)s && RgR > 1e-3)
                {
                    float RgI = min(%(ink)s, RgH);
                    float RgO = saturate(2.0 * RgH / %(pf)s - 1.0) * %(show)s;
                    float RgW = (RgH + 2.0 * RgI) * pow(max(sin(3.14159265 * frac(atan2(%(v)s.y, %(v)s.x) / 6.2831853 * 3.0 + %(turn)s)), 1e-6), 0.7) - 2.0 * RgI;
                    float RgD = abs(RgR - RgM) - RgW;
                    %(a)s
                    %(b)s%(c)s
                }
            }""" % {"v": v, "rr": rr, "hw": hw, "turn": turn, "pf": pf, "ink": ink, "show": show,
                    "a": _put("InkD", _cv("RgD - 0.8 * RgI", pf) + " * RgO"), "b": _put(cols[0], _cv("RgD", pf) + " * RgO"),
                    "c": "" if len(cols) < 2 else "\n                    " + _put(cols[1], "(RgW > 0.0 ? %s : 0.0) * RgO" % _cv("abs(RgR - RgM + 0.25 * RgH) - 0.42 * RgW", pf))}


def _tongue_hlsl(out, q, cell, k):
    """HLSL: _tongue(): the float `out`, how high the flame stands at `q` along his edge."""
    return """float %(o)s;
                {
                    float TgC = floor((%(q)s) / %(cell)s);
                    float TgF = (%(q)s) / %(cell)s - TgC;
                    float2 TgH = frac(sin(TgC * 12.9898 + float2(%(k0)s, %(k1)s)) * 43758.5453);
                    float TgJ = AuraTime * %(rate)s + 10.0 * TgH.x;
                    float TgI = floor(TgJ);
                    float TgT = TgJ - TgI;
                    TgT = TgT * TgT * (3.0 - 2.0 * TgT);
                    // (the clock never stops: unwrapped it runs the hash out of a float)
                    float2 TgW = float2(TgI, TgI + 1.0);
                    TgW -= 97.0 * floor(TgW / 97.0);
                    float2 TgR = frac(sin((TgC + 57.0 * TgW) * 12.9898 + %(k2)s) * 43758.5453);
                    float TgP = 0.5 + 0.36 * (TgH.y - 0.5);
                    %(o)s = (0.30 + 0.70 * lerp(TgR.x, TgR.y, TgT)) * pow(max(TgF < TgP ? TgF / TgP : (1.0 - TgF) / (1.0 - TgP), 1e-6), 1.2);
                }""" % {"o": out, "q": q, "cell": cell, "k0": _x(k * 37.719), "k1": _x((k + 1.0) * 37.719), "k2": _x((k + 2.0) * 37.719), "rate": _x(CFX["AURA_RATE"])}


def hlsl_air():
    """The scene as it is: a drawn blow does not bend the picture behind it."""
    return "float3 S = SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 14), 14, false).rgb;\n"


def hlsl_fire():
    """HAWK FIST, drawn: the flame on the fist, and the fire a burning punch throws out behind the men. The same inputs
    and scope as real_fx's. Declares Dir8 and Spx as it does, and what the comic's other steps read: where each effect
    can be, the dot this pixel is in, and how much of it is a man or his ink."""
    d = _dict()
    t = _tongues()
    d["TONGUES"] = _rows("FlA", [r[:4] for r in t]) + "\n    " + _rows("FlB", [r[4:] for r in t])
    d["LICKS"] = "const float FlC[%d] = { %s };" % (CFX["LICK_N"], ", ".join(_x(R._hsh(m, 3.0, 85.0)) for m in range(CFX["LICK_N"])))
    d["LICK_SEED"] = _x(3.0 * 78.233)
    d["LICK_KEY"] = _x(86.0 * 37.719)
    d["MASK_B"] = R._mask("BuB", "BurnDepth - %s" % d["BEHIND_CM"], d["C_CUT_CM"])
    d["KEPT_B"] = _kept_hlsl("(BurnDepth + %s)" % d["C_MEN_CM"])
    d["MASK_F"] = R._mask("FlB2", "(FireDepth + %s)" % d["FLAME_BEHIND_CM"], d["C_CUT_CM"])
    d["KEPT_F"] = _kept_hlsl("(FireDepth + %s)" % d["C_MEN_CM"])
    d["HASH_S"] = _hash("SmH", "m", "BurnSeed", (61.0, 62.0, 63.0))
    d["HASH_B"] = _hash("BuH", "n", "BurnSeed", (71.0, 72.0, 73.0, 74.0))
    d["SPIKE_B"] = _spike_hlsl("BuD", "BuV", "BuU", "BuL", "BuW", "BuS", "BuPf", 0.75, "(-BuU.x * %s * (0.6 + 0.8 * BuH.w))" % d["C_BURN_BEND"], "1.1", "0.07", "BuH.w - 1.5 * BurnAge")
    d["DOTS_B"] = _put("(BuRage ? BuC1 : BuC0)", "%s * BuO" % _dots_hlsl("BuD", _x(1.2 * CFX["DOT_REACH"]), "(%s * min(1.0, 2.2 * (1.0 - BuK)))" % d["C_DOT_R"]))
    d["PAINT_B"] = _paint_hlsl("BuD", "BuPf", "BuInk * clamp(3.0 * (1.0 - BuK), 0.0, 1.0)", ((None, "BuC0"), ("1.5 * BuT", "BuC1"), ("3.9 * BuT", "BuC2"), ("7.0 * BuT", "BuC3")), "BuO")
    d["DOTS_F"] = _put(d["C_ORANGE"], "%s * FlO" % _dots_hlsl("FlD", "9.0", _x(0.9 * CFX["DOT_R"])))
    d["PAINT_F"] = _paint_hlsl("FlD", "FlPf", "FlInk", ((None, d["C_RED"]), ("1.1", d["C_ORANGE"]), ("2.9", d["C_YELLOW"]), ("5.6", d["C_CREAM"])), "FlO")
    d["INK_S"] = _put("InkD", _cv("SmD - BuInk", "BuPf") + " * BuO")
    d["SHADE_S"] = _put(d["C_SMOKE_SHADE"], _cv("SmD", "BuPf") + " * BuO")
    d["LIT_S"] = _put(d["C_SMOKE_LIT"], _cv("max(SmD, SmT)", "BuPf") + " * BuO")
    d["CURL_S"] = _put(d["C_SMOKE_SHADE"], _cv("max(SmC, SmD)", "BuPf") + " * BuO")
    return r"""
// the comic's effects (Tools/look/comic_fx.py): flat shapes with a line of ink
// round them, one hard band of colour inside another, a screen of dots where
// each ends -- and never on a man nearer than they are, nor on his own ink
const float2 Dir8[8] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),       // (every step after this reads it)
                         float2(0.7071,0.7071), float2(-0.7071,0.7071),
                         float2(0.7071,-0.7071), float2(-0.7071,-0.7071) };
float2 Spx = View.BufferSizeAndInvSize.zw;                  // one buffer px, in buffer UV
// where each of them can be (figure px from its own middle): nothing else is worked out anywhere else
float2 FigA = float2(Aspect, 1.0);
float2 FistV = (VUV - float2(FireX, FireY)) * FigA / max(FireScale, 1e-6);
bool FistOn = FireHeat > 0.0 && max(abs(FistV.x), abs(FistV.y)) < %(C_FLAME_BOX)s;
float2 BurstV = (VUV - float2(BurnX, BurnY)) * FigA / max(BurnScale, 1e-6);
bool BurstOn = BurnAge >= 0.0 && BurnAge < %(BURN_S)s && abs(BurstV.x) < %(C_BURN_BOX0)s && abs(BurstV.y - (%(C_BURN_BOX2)s)) < %(C_BURN_BOX1)s;
float2 BlowV = (VUV - float2(ShockX, ShockY)) * FigA / max(ShockScale, 1e-6);
float2 FootV = (VUV - float2(ShockFootX, ShockFootY)) * FigA / max(ShockScale, 1e-6);
bool BlowOn = ShockAge >= 0.0 && ShockTier > 0.5 && ShockAge < %(LIFE)s;
bool GroundOn = BlowOn && ShockTier > 2.5 && ShockTier < 3.5 && abs(FootV.x) < %(C_GROUND_BOX0)s && abs(FootV.y) < %(C_GROUND_BOX1)s;
bool BackOn = BlowOn && ShockTier > 1.5 && ShockTier < 3.5 && ShockEmber < 0.5 && (ShockTier < 2.5 || Aura <= 0.0)
           && ShockAge < %(C_BACK_END)s && max(abs(BlowV.x), abs(BlowV.y)) < %(BACK_FAR)s;
float2 SysV = (VUV - float2(SysX, SysY)) * FigA / max(SysScale, 1e-6);
float2 SysF = (VUV - float2(SysFootX, SysFootY)) * FigA / max(SysScale, 1e-6);
bool ShardOn = SysScale > 0.0 && SysPillarAge >= 0.0 && SysPillarAge < %(L_SYS_PILLAR_S)s && abs(SysF.x) < %(C_SHARD_BOX0)s && abs(SysF.y - (%(C_SHARD_BOX2)s)) < %(C_SHARD_BOX1)s;
bool RingOn = SysScale > 0.0 && ((SysBurstAge >= 0.0 && SysBurstAge < %(L_SYS_BURST_S)s && max(abs(SysV.x), abs(SysV.y)) < %(BURST_FAR)s)
                              || (SysRankAge >= 0.0 && SysRankAge < %(L_SYS_RANK_S)s && max(abs(SysV.x), abs(SysV.y)) < %(RANK_FAR)s));
float2 TailV = VUV * FigA / max(TrailScale, 1e-6);
float2 TailLo = min(min(min(float2(TrailX0, TrailY0), float2(TrailX1, TrailY1)), min(float2(TrailX2, TrailY2), float2(TrailX3, TrailY3))), min(float2(TrailX4, TrailY4), float2(TrailX5, TrailY5))) * FigA / max(TrailScale, 1e-6) - %(TRAIL_BOUND)s;
float2 TailHi = max(max(max(float2(TrailX0, TrailY0), float2(TrailX1, TrailY1)), max(float2(TrailX2, TrailY2), float2(TrailX3, TrailY3))), max(float2(TrailX4, TrailY4), float2(TrailX5, TrailY5))) * FigA / max(TrailScale, 1e-6) + %(TRAIL_BOUND)s;
bool TailOn = TrailBurn > 0.5 && TrailAge >= 0.0 && TrailAge < %(L_SYS_TRAIL_S)s && TrailScale > 0.0 && TailV.x > TailLo.x && TailV.y > TailLo.y && TailV.x < TailHi.x && TailV.y < TailHi.y;
// how far this pixel is from the middle of its dot, 1080-line px
float DotAt = length(frac(float2(Pg.x + Pg.y, Pg.x - Pg.y) * 0.70710678 / %(C_DOT_PX)s) - 0.5) * %(C_DOT_PX)s;
// the nearest man on each of two rings of reads, half a pixel inside the line
// he wears and half a pixel outside it, where he stands nearer than this pixel;
// and whether Saud is on them
float2 KeptD = float2(1e9, 1e9);
float KeptS = 0.0;
if (FistOn || BurstOn || GroundOn || BackOn || ShardOn || RingOn || TailOn)
{
    float2 KpS = float2(0.0, 0.0);
    for (int k = 0; k < 16; k++)
    {
        float2 KpU = UV + floor(0.5 + float2(cos(0.78539816339744831 * k), sin(0.78539816339744831 * k)) * max(%(KEPT_PX)s * Lines + (k < 8 ? -0.5 : 0.5), 0.0)) * Spx;
        float KpD = SceneTextureLookup(KpU, 1, false).r;
        if (KpD < D)
        {
            if (SceneTextureLookup(KpU, 13, false).r < KpD + 2.0)
                KeptD = min(KeptD, k < 8 ? float2(KpD, 1e9) : float2(1e9, KpD));
            if (abs(SceneTextureLookup(KpU, 25, false).r - %(L_AURA_STENCIL)s) < 0.5)
                KpS = max(KpS, k < 8 ? float2(1.0, 0.0) : float2(0.0, 1.0));
        }
    }
    KeptS = max(0.5 * (KpS.x + KpS.y), abs(SceneTextureLookup(UV, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 1.0 : 0.0);
}
// 8. HAWK FIST: where a burning punch lands, fire thrown out behind the men,
// torn through from the middle, then puffs of dark smoke off it
if (BurstOn)
{
    float BuPf = View.ViewSizeAndInvSize.w / BurnScale;            // one screen pixel, in figure px
    float BuInk = %(C_INK_FIRE)s / BurnScale;
    float BuK = BurnAge / %(BURN_S)s;
    float BuE = 1.0 - exp(-%(BURN_OUT)s * (BurnAge + %(BURN_LEAD)s));
    float BuF = min(1.0, length(float2(BurnDirX, BurnDirY)));      // (how side-on the punch is: end-on the fire is round)
    float BuA0 = BuF > 0.001 ? atan2(BurnDirY, BurnDirX) : -1.5707963;
    bool BuRage = BurnRage > 0.5;
    float3 BuC0 = BuRage ? %(C_PLUM)s : %(C_RED)s;
    float3 BuC1 = BuRage ? SystemD : %(C_ORANGE)s;
    float3 BuC2 = BuRage ? ShadowD : %(C_YELLOW)s;
    float3 BuC3 = BuRage ? %(C_BLUSH)s : %(C_CREAM)s;
    %(MASK_B)s
    float BuO = BuB * (1.0 - %(KEPT_B)s);
    if (BuO > 0.0)
    {
        const float3 SmP[4] = { float3(0.0, 0.60, 1.0), float3(0.95, 0.98, 0.66), float3(1.25, 0.22, 0.60), float3(2.10, 0.30, 0.38) };
        for (int m = 0; m < %(I_SMOKE_N)s; m++)
        {
            %(HASH_S)s
            float SmK = saturate((BuK - 0.18 - 0.20 * SmH.z) / 0.62);
            float SmR = lerp(%(C_SMOKE_R0)s, %(C_SMOKE_R1)s, SmH.x) * sin(3.14159265 * pow(max(SmK, 1e-6), 0.7));
            if (!BuRage && SmR >= 0.4)
            {
                // four puffs in one outline: lit tops, dark undersides, a curl
                float2 SmV = BurstV - float2(cos(BuA0) * 22.0 * BuF * BuE + 46.0 * (SmH.y - 0.5), sin(BuA0) * 22.0 * BuF * BuE - 14.0 - 46.0 * SmK);
                float SmW = SmH.x > 0.5 ? 1.0 : -1.0;
                float SmD = 1e6, SmT = 1e6, SmC = 1e6;
                for (int p = 0; p < 4; p++)
                {
                    float2 SmQ = SmV + float2(SmP[p].x * 0.35 * SmW, SmP[p].x * -0.94 + SmP[p].y) * SmR;
                    float Sm1 = SmP[p].z * SmR;
                    SmD = min(SmD, length(SmQ) - Sm1);
                    SmT = min(SmT, length(SmQ + float2(0.20, 0.30) * Sm1) - 0.84 * Sm1);
                    SmC = min(SmC, max(max(abs(length(SmQ + float2(-0.06 * SmW, 0.04) * Sm1) - 0.52 * Sm1) - 0.055 * Sm1, 0.10 * Sm1 - SmQ.x * SmW), SmQ.y - 0.30 * Sm1));
                }
                %(INK_S)s
                %(SHADE_S)s
                %(LIT_S)s
                %(CURL_S)s
            }
        }
        float2 BuV = BurstV + float2(0.0, %(C_BURN_RISE)s * BuK * BuK);
        float BuD = 1e6;
        for (int n = 0; n < %(I_BURN_N)s; n++)
        {
            %(HASH_B)s
            float BuA = BuA0 + 3.14159265 * ((2.0 * n + 1.0 + 1.1 * (BuH.x - 0.5)) / %(C_BURN_N)s - 1.0);
            float2 BuU = float2(cos(BuA), sin(BuA));
            float BuG = lerp(0.72, 0.40 + 0.72 * (0.5 + 0.5 * cos(BuA - BuA0)), BuF) * (1.0 + 0.22 * max(-BuU.y, 0.0)) * (1.0 - 0.35 * max(BuU.y, 0.0));
            float BuL = lerp(%(C_BURN_L0)s, %(C_BURN_L1)s, BuE) * BuG * (0.74 + 0.5 * BuH.y);
            float BuW = lerp(%(C_BURN_W0)s, %(C_BURN_W1)s, BuE) * (0.72 + 0.5 * BuH.z) * (0.6 + 0.4 * BuG) * (1.0 - 0.55 * max(BuK - 0.25, 0.0) / 0.75);
            float Bu0 = %(C_BURN_HOLD)s + 0.10 * BuH.w;
            float BuS = -0.35 + 1.36 * pow(max(saturate((BuK - Bu0) / (0.72 + 0.28 * BuH.x - Bu0)), 1e-6), 0.85);
            %(SPIKE_B)s
        }
        float BuT = 1.0 - 0.5 * BuK;
        %(DOTS_B)s
        %(PAINT_B)s
    }
}
// and the flame on the fist: six tongues swept back off it, licks breaking off their tips
if (FistOn)
{
    %(TONGUES)s
    %(LICKS)s
    float FlPf = View.ViewSizeAndInvSize.w / max(FireScale, 1e-6);
    float FlInk = %(C_INK_FIRE)s / max(FireScale, 1e-6);
    float FlG = 0.55 + 0.45 * min(FireHeat, 1.25);
    float2 FlU = float2(FireDirX, FireDirY - %(C_FLAME_UP)s);
    FlU /= max(length(FlU), 1e-3);
    float2 FlP = float2(dot(FistV, FlU), dot(FistV, float2(-FlU.y, FlU.x)));
    float FlD = length(FlP) - %(C_FLAME_BODY)s * FlG;
    for (int m = 0; m < %(I_FLAME_N)s; m++)
    {
        float FlL = %(C_FLAME_L)s * FlG * FlA[m].y * (0.86 + 0.14 * sin(6.2831853 * (FlA[m].z * FireTime + FlA[m].w)));
        float FlW = %(C_FLAME_W)s * FlG * FlB[m].x;
        float FlX = FlP.x / FlL;
        float FlQ = max(FlX, 0.0);
        float FlS = abs(FlP.y - %(C_FLAME_SIDE)s * FlA[m].x * FlG - FlL * FlQ * (0.13 * sin(6.2831853 * (0.9 * FlQ - 1.6 * FireTime + FlB[m].y)) + 0.10 * FlA[m].x * FlQ));
        FlD = min(FlD, max((FlS - FlW * (1.0 - FlX) * (1.0 + FlQ)) / length(float2(1.0, 1.5 * FlW / FlL)), -FlP.x - 2.0));
    }
    for (int l = 0; l < %(I_LICK_N)s; l++)
    {
        float FlT = 1.3 * FireTime + l / %(C_LICK_N)s;
        float FlJ = floor(FlT);
        FlT -= FlJ;
        float FlH = frac(sin((l + 7.0 * (FlJ - 13.0 * floor(FlJ / 13.0))) * 12.9898 + %(LICK_SEED)s + %(LICK_KEY)s) * 43758.5453);
        float FlR = 2.3 * FlG * (1.0 - FlT) * min(1.0, 5.0 * FlT);
        if (FlR >= 0.15)
        {
            float FlE = FlP.x - %(C_FLAME_L)s * FlG * (0.66 + 0.62 * FlT) + 1.6 * FlR;
            float FlF = FlE / (4.6 * FlR);
            float FlN = abs(FlP.y - (FlH - 0.5) * 15.0 * FlG - 2.0 * sin(6.2831853 * (FlT + FlC[l])));
            FlD = min(FlD, max((FlN - 1.3 * FlR * (1.0 - FlF) * (1.0 + max(FlF, 0.0))) * 0.9, FlN - FlE * 0.9));
        }
    }
    // only on what stands behind the fist, never on him, and never on the man he is hitting
    %(MASK_F)s
    float FlO = FlB2 * (1.0 - max(KeptS, %(KEPT_F)s));
    %(DOTS_F)s
    %(PAINT_F)s
}
""" % d


def hlsl_power():
    """Saud's rage and his eyes, drawn. The same inputs and scope as real_fx's, and declares what it does."""
    d = _dict()
    d["MASK"] = R._mask("AuB", "AuraDepth - %s" % d["BEHIND_CM"], d["C_CUT_CM"])
    d["MASK_E"] = R._mask("EyB", "EyeDepth - %s" % d["L_EYE_BEHIND_CM"], d["EYE_SOFT_CM"])
    K = CFX["AURA_LEAN"]
    d["IN"], d["KN"], d["FAN_K"] = _x(1.0 / math.hypot(1.0, K)), _x(K / math.hypot(1.0, K)), _x(CFX["AURA_FAN"] * math.atan(K))
    him = lambda p: "abs(SceneTextureLookup(UV + (%s - AuV) * AuraScale / FigA * VtoB, 25, false).r - %s) < 0.5" % (p, d["L_AURA_STENCIL"])
    d["HIM_W"], d["HIM_S"], d["HIM_H"] = him("(WkP + AuG * (WkS + %s))" % d["C_AURA_STEP"]), him("(FmP + FmG * (FmS + %s))" % d["C_AURA_STEP"]), him("(FmP + FmG * (FmS + FmW))")
    d["TONGUE_1"] = _tongue_hlsl("Fm1", "FmT", d["C_AURA_CELL"], 91.0)
    d["TONGUE_2"] = _tongue_hlsl("Fm2", "FmT + %s" % _x(0.45 * CFX["AURA_CELL"]), _x(0.7 * CFX["AURA_CELL"]), 95.0)
    d["SPIKE"] = _spike_hlsl("EyD", "EyV", "EyU", "EyL", "EyW", "(-0.35)", "0.0")
    d["EYE_A"], d["EYE_B"] = _put("SystemD", _cv("EyD - 0.45", "EyPf") + " * EyB"), _put(d["C_BLUSH"], _cv("EyD", "EyPf") + " * EyB")
    return r"""
// 8c. Saud's rage, drawn: flames standing on his outline, fanned out of his
// chest over his head and shoulders and leaning out from his sides, flat pink
// in cerise in a line of ink. From a pixel, straight back down its flame's
// line to him: it is flame if he is met within the height a flame has there.
// So every piece of it touches him, and it goes with a leg that kicks
float2 VtoB = View.ViewSizeAndInvSize.xy * View.BufferSizeAndInvSize.zw;
float SelfC = 0.0;
if (Aura > 0.0 || SysPillarAge >= 0.0 || SysBurstAge >= 0.0 || SysRankAge >= 0.0 || TrailAge >= 0.0)
{
    for (int q = 0; q < 5; q++)
        SelfC += abs(SceneTextureLookup(UV + (q == 0 ? float2(0.0, 0.0) : Dir8[max(q - 1, 0)]) * Spx, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.2 : 0.0;
}
if (Aura > 0.0 && AuraScale > 0.0)
{
    float2 AuV = (VUV - float2(AuraX, AuraY)) * FigA / AuraScale;
    if (abs(AuV.x) < %(C_AURA_BOX0)s && abs(AuV.y - (%(C_AURA_BOX2)s)) < %(C_AURA_BOX1)s)
    {
        %(MASK)s
        if (SelfC < 0.999 && AuB > 0.0)
        {
            float AuTap = %(C_AURA_TAP_PX)s / AuraScale;
            // most of the box is out of every flame's reach: three lines down through the pixel say so
            float AuS = AuV.x < 0.0 ? -1.0 : 1.0;
            float2 AuC = float2(AuV.x, AuV.y - (%(C_AURA_HEART)s));
            float2 AuG = (abs(AuC.x) + %(C_AURA_LEAN)s * AuC.y) * %(IN)s < 0.0 ? -AuC / max(length(AuC), 1e-3) : float2(-AuS * %(KN)s, %(IN)s);
            bool AuNear = false;
            for (int w = 0; w < 3; w++)
            {
                float2 WkP = AuV + float2(-AuG.y, AuG.x) * (w == 0 ? 0.0 : (w == 1 ? -AuTap : AuTap));
                float WkS = 0.0;
                for (int u = 0; u < %(I_AURA_STEPS)s && !AuNear; u++)
                {
                    AuNear = %(HIM_W)s;
                    WkS += %(C_AURA_STEP)s;
                }
            }
            if (AuNear)
            {
                float AuHi = %(C_AURA_H)s * (0.35 + 0.65 * min(Aura, 1.0));
                float AuOut = 0.0, AuIn = 0.0;
                for (int n = 0; n < %(I_AURA_TAPS)s; n++)
                {
                    float FmA = 6.2831853 * (n + 0.5) / %(C_AURA_TAPS)s;
                    float2 FmP = AuV + float2(cos(FmA), sin(FmA)) * AuTap * ((n == 0 || n == 2 || n == 4 || n == 6) ? 1.0 : 0.45);
                    // the line a flame stands on through here, and where along his edge that is
                    float FmQ = FmP.x < 0.0 ? -1.0 : 1.0;
                    float2 FmC = float2(FmP.x, FmP.y - (%(C_AURA_HEART)s));
                    float FmL = (abs(FmC.x) + %(C_AURA_LEAN)s * FmC.y) * %(IN)s;
                    bool FmF = FmL < 0.0;
                    float2 FmG = FmF ? -FmC / max(length(FmC), 1e-3) : float2(-FmQ * %(KN)s, %(IN)s);
                    float FmE = FmQ * (FmF ? %(C_AURA_FAN)s * atan2(abs(FmC.x), max(-FmC.y, 1e-3)) : %(FAN_K)s + FmL);
                    float FmS = 0.0;
                    bool FmM = false;
                    for (int v = 0; v < %(I_AURA_STEPS)s; v++)
                    {
                        if (%(HIM_S)s) { FmM = true; break; }
                        FmS += %(C_AURA_STEP)s;
                    }
                    if (FmM)
                    {
                        float FmW = %(C_AURA_STEP)s;
                        for (int h = 0; h < %(I_AURA_HALVE)s; h++)
                        {
                            FmW *= 0.5;
                            if (!(%(HIM_H)s)) FmS += FmW;
                        }
                        // no flame across his middle (a leg on the far side of it is not this side's), none at the box's own sides
                        float FmH = AuHi * (FmF ? 1.0 : saturate(FmQ * (FmP.x + FmG.x * FmS) / %(C_AURA_IN)s))
                                  * saturate((%(C_AURA_BOX0)s - abs(FmP.x)) / %(C_AURA_FADE)s) * saturate((%(C_AURA_BOX1)s - abs(FmP.y - (%(C_AURA_BOX2)s))) / %(C_AURA_FADE)s);
                        float FmT = FmE + %(C_AURA_SWAY)s * sin(6.2831853 * (FmS / 30.0 - 1.5 * AuraTime) + 0.10 * FmE) * FmS / %(C_AURA_H)s;
                        %(TONGUE_1)s
                        %(TONGUE_2)s
                        FmH *= max(Fm1, 0.55 * Fm2);
                        AuOut += FmS < FmH ? 1.0 : 0.0;
                        AuIn += FmS < 0.42 * FmH - 0.5 ? 1.0 : 0.0;
                    }
                }
                AuOut /= %(C_AURA_TAPS)s;
                AuIn /= %(C_AURA_TAPS)s;
                float AuO = AuB * (1.0 - SelfC);
                Out = lerp(Out, SystemD, AuOut * AuO);
                Out = lerp(Out, ShadowD, AuIn * AuO);
                Out = lerp(Out, InkD, saturate(5.0 * AuOut * (1.0 - AuOut)) * AuO);
            }
        }
        if (SelfC > 0.999)
        {
            // his own edge, flat pink, inside his ink
            float AuE = 0.0;
            for (int m = 0; m < 24; m++)
            {
                float2 AuR = float2(cos(%(TURN)s * m), sin(%(TURN)s * m)) * sqrt((m + 0.5) / 24.0) * %(C_AURA_RIM_PX)s * (0.6 + 0.4 * min(Aura, 1.0)) * AuraScale / FigA;
                AuE += abs(SceneTextureLookup(UV + AuR * VtoB, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.0 : 1.0;
            }
            AuE /= 24.0;
            Out = lerp(Out, ShadowD, saturate((AuE - 0.14) * 12.0) * saturate((0.40 - AuE) * 12.0) * AuB);
        }
    }
}
// his eyes: two small four-pointed stars
if (Aura > 0.0 && EyeScale > 0.0)
{
    float EyPf = View.ViewSizeAndInvSize.w / EyeScale;
    for (int e = 0; e < 2; e++)
    {
        float2 EyV = (VUV - (e == 0 ? float2(EyeX0, EyeY0) : float2(EyeX1, EyeY1))) * FigA / EyeScale;
        if (max(abs(EyV.x), abs(EyV.y)) < 12.0)
        {
            %(MASK_E)s
            float EyG = 0.6 + 0.4 * saturate(Aura);
            float EyD = 1e6;
            for (int i = 0; i < 4; i++)
            {
                float2 EyU = float2(cos(1.5707963 * i), sin(1.5707963 * i));
                float EyL = %(C_EYE_L)s * EyG * ((i == 0 || i == 2) ? 1.0 : 0.5);
                float EyW = %(C_EYE_W)s * EyG;
                %(SPIKE)s
            }
            %(EYE_A)s
            %(EYE_B)s
        }
    }
}
""" % d


def hlsl_system(swoosh=True):
    """The System's events and a strike's trail, drawn. The same inputs and scope as real_fx's: its own text for the
    trail's path and the swoosh, with the burning punch's trail drawn as one crescent of flame."""
    d = _dict()
    sh, ri, rg = _shards(), _risers(), _ring_chips()
    d["SHARDS"] = _rows("ShA", [r[:4] for r in sh]) + "\n            " + _rows("ShB", [r[4:] for r in sh])
    d["RISERS"], d["CHIPS"] = _rows("RsA", ri), _rows("RcA", rg)
    d["MASK"] = R._mask("SyB", "SysDepth - %s" % d["L_SYS_BEHIND_CM"], d["C_CUT_CM"])
    d["MASK_G"] = R._mask("GtB", "SysFlashDepth - %s" % d["L_SYS_GATE_BEHIND_CM"], d["C_CUT_CM"])
    d["KEPT"] = _kept_hlsl("(SysDepth + %s)" % d["L_SYS_FIGHTER_BEHIND_CM"])
    d["DOTS_S"] = _put("SystemD", "%s * SyO" % _dots_hlsl("ShD", d["C_DOT_REACH"], "(%s * ShG)" % d["C_DOT_R"]))
    d["PAINT_S"] = _paint_hlsl("ShD", "SyPf", "(SyInk * min(1.0, 3.0 * ShG))", ((None, "SystemD"), ("1.7", "ShadowD"), ("4.0", d["C_BLUSH"])), "SyO")
    d["RING_INK"], d["RING_A"] = _put("InkD", _cv("abs(ShR) - ShW - ShI", "SyPf") + " * ShO"), _put("SystemD", _cv("abs(ShR) - ShW", "SyPf") + " * ShO")
    d["RING_B"] = _put(d["C_BLUSH"], _cv("abs(ShR) - 0.38 * ShW", "SyPf") + " * ShO")
    d["CHIP_S"] = _chip_hlsl("SysF", "RsP", "RsU", "(6.0 * RsW)", "RsW", "RsC", "SyO", "SyPf", "0.7 * SyInk")
    d["CHIP_R"] = _chip_hlsl("SysV", "(RcU * RcG)", "RcU", "(8.0 * RcW)", "RcW", "RcC", "SyO", "SyPf", "0.7 * SyInk")
    d["RING"] = _ring_hlsl("SysV", "SyPf", "SyInk", "RcR", "0.62 * RcH", "0.1 + 0.4 * RcT", ("RcC1", "RcC2"), "SyO")
    d["RING_G"] = _ring_hlsl("GtV", "GtPf", "GtInk", "lerp(%s, %s, 1.0 - (1.0 - GtT) * (1.0 - GtT))" % (d["L_SYS_FLASH_RING0"], d["L_SYS_FLASH_RING1"]), "%s * (1.0 - GtT)" % _x(1.2 * R._look()["SYS_FLASH_RING_W"]),
                            "0.1 + 0.3 * GtT", ("SystemD", d["C_BLUSH"]), "GtB")
    gate = []
    for i in range(8):
        a, k = -1.5707963 + 6.2831853 * i / 8.0, 1.0 if i % 2 == 0 else R._look()["SYS_FLASH_SHORT"]
        gate.append((math.cos(a), math.sin(a), k, CFX["GATE_W"] * (0.55 + 0.45 * k)))
    d["GATE"] = _rows("GtA", gate)
    d["SPIKE_G"] = _spike_hlsl("GtD", "GtV", "GtU", "GtL", "GtW", "(-0.35)", "GtPf")
    d["DOTS_G"] = _put("SystemD", "%s * GtB" % _dots_hlsl("GtD", _x(1.4 * CFX["DOT_REACH"]), "(%s * min(1.0, 1.5 * GtK))" % d["C_DOT_R"]))
    d["PAINT_G"] = _paint_hlsl("GtD", "GtPf", "GtInk", ((None, "SystemD"), ("0.045 * GtR", "ShadowD"), ("0.085 * GtR", d["C_BLUSH"])), "GtB")
    events = r"""
// 8d. the System's events, drawn. A level: a ring on the ground and shards of
// light standing up out of it, chips going up. A skill, a rank: three crescents
// running out, and chips. A gate: a star. Never on him, nor on a man beside him
if (ShardOn || RingOn)
{
    %(MASK)s
    float SyO = SyB * (1.0 - %(KEPT)s) * (1.0 - KeptS);
    float SyPf = View.ViewSizeAndInvSize.w / SysScale;             // one screen pixel, in figure px
    float SyInk = %(C_INK)s / SysScale;
    if (ShardOn && SyO > 0.0)
    {
        %(SHARDS)s
        %(RISERS)s
        float ShU = saturate(SysPillarAge / %(L_SYS_PILLAR_UP_S)s);
        float ShP = %(L_SYS_PILLAR_H)s * (1.0 - (1.0 - ShU) * (1.0 - ShU)) + 1e-3;
        float ShG = saturate((%(L_SYS_PILLAR_S)s - SysPillarAge) / %(L_SYS_PILLAR_OUT_S)s);
        // the ring on the ground, broad on the side toward us
        float ShT = min(SysPillarAge / 0.5, 1.0);
        float2 ShE = float2(SysF.x, SysF.y / 0.28);
        float ShL = max(length(ShE), 1e-3);
        float ShR = (ShL - 1.30 * %(L_SYS_PILLAR_W)s * (0.45 + 0.55 * (1.0 - (1.0 - ShT) * (1.0 - ShT)))) * ShL / max(length(float2(ShE.x, ShE.y / 0.28)), 1e-3);
        float ShW = 2.9 * ShG * (0.60 + 0.40 * ShE.y / ShL);
        float ShI = min(SyInk, ShW);
        float ShO = SyO * saturate(2.0 * ShW / SyPf - 1.0);
        float ShD = 1e6;
        for (int i = 0; i < %(I_SHARD_N)s; i++)
        {
            float ShH = ShP * ShA[i].y * (ShA[i].z + 0.06 * sin(6.2831853 * (3.2 * SysPillarAge + ShA[i].w)));
            float ShY = (ShB[i].y - SysF.y - (1.0 - ShG) * ShH) / (ShH * max(ShG, 1e-3));
            float ShN = ShB[i].x * ShG * min(saturate(ShY / 0.09), pow(clamp((1.0 - ShY) / 0.91, 1e-6, 1.0), 0.8));
            float2 ShV = float2((abs(SysF.x - ShA[i].x * %(L_SYS_PILLAR_W)s) - ShN) * 0.95, max(-ShY, ShY - 1.0) * ShH * ShG * 0.45);
            ShD = ShB[i].x * ShG > SyPf ? min(ShD, min(max(ShV.x, ShV.y), 0.0) + length(max(ShV, float2(0.0, 0.0)))) : ShD;
        }
        // (the shards' dots under it: over it they cut its line into dashes)
        %(DOTS_S)s
        %(RING_INK)s
        %(RING_A)s
        %(RING_B)s
        %(PAINT_S)s
        for (int j = 0; j < %(I_SHARD_RISE_N)s; j++)
        {
            float RsT = frac(SysPillarAge / %(L_SYS_PILLAR_S)s * RsA[j].z + RsA[j].y);
            float RsW = RsA[j].w * min(1.0, 6.0 * RsT) * min(1.0, 3.0 * (1.0 - RsT)) * min(1.0, 2.0 * ShG) * min(1.0, 5.0 * ShU);
            if (RsW >= 0.1)
            {
                float2 RsP = float2(RsA[j].x * %(L_SYS_PILLAR_W)s, -0.85 * %(L_SYS_PILLAR_H)s * RsT);
                float2 RsU = float2(0.0, -1.0);
                float3 RsC = (j == 1 || j == 3 || j == 5 || j == 7) ? %(C_BLUSH)s : ShadowD;
                %(CHIP_S)s
            }
        }
    }
    if (RingOn && SyO > 0.0)
    {
        %(CHIPS)s
        for (int r = 0; r < 2; r++)
        {
            float RcA0 = r == 0 ? SysBurstAge : SysRankAge;
            float RcS = r == 0 ? %(L_SYS_BURST_S)s : %(L_SYS_RANK_S)s;
            if (RcA0 >= 0.0 && RcA0 < RcS)
            {
                float RcT = RcA0 / RcS;
                float RcO = 1.0 - (1.0 - RcT) * (1.0 - RcT) * (1.0 - RcT);
                float RcR = r == 0 ? lerp(%(L_SYS_BURST_R0)s, %(L_SYS_BURST_R1)s, RcO) : lerp(%(L_SYS_RANK_R0)s, %(L_SYS_RANK_R1)s, RcO);
                float RcH = (r == 0 ? lerp(%(L_SYS_BURST_W0)s, %(L_SYS_BURST_W1)s, RcT) : lerp(%(L_SYS_RANK_W0)s, %(L_SYS_RANK_W1)s, RcT)) * (1.0 - RcT * RcT);
                bool RcHawk = r == 0 && SysBurstHawk > 0.5;
                float3 RcC1 = RcHawk ? %(C_ORANGE)s : SystemD;
                float3 RcC2 = RcHawk ? %(C_YELLOW)s : %(C_BLUSH)s;
                for (int c = 0; c < %(I_RING_CHIPS)s; c++)
                {
                    float4 RcQ = RcA[r * %(I_RING_CHIPS)s + c];
                    float2 RcU = float2(RcQ.x, RcQ.y);
                    float RcG = RcR * RcQ.z;
                    float RcW = RcQ.w * min(1.0, 2.2 * (1.0 - RcT));
                    float3 RcC = (c == 1 || c == 3 || c == 5 || c == 7 || c == 9) ? RcC2 : RcC1;
                    %(CHIP_R)s
                }
                %(RING)s
            }
        }
    }
}
// a skill's light on his own edge
if (SysScale > 0.0 && SysBurstAge >= 0.0 && SysBurstAge < %(L_SYS_RIM_S)s && SelfC > 0.999 && abs(SysV.x) < %(L_AURA_BOX0)s && abs(SysV.y) < %(L_AURA_BOX1)s)
{
    %(MASK)s
    float RmE = 0.0;
    for (int m = 0; m < 24; m++)
    {
        float2 RmO = float2(cos(%(TURN)s * m), sin(%(TURN)s * m)) * sqrt((m + 0.5) / 24.0) * (2.4 * %(C_AURA_RIM_PX)s * (1.0 - SysBurstAge / %(L_SYS_RIM_S)s) + 0.05) * SysScale / FigA;
        RmE += abs(SceneTextureLookup(UV + RmO * VtoB, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.0 : 1.0;
    }
    RmE /= 24.0;
    Out = lerp(Out, SysBurstHawk > 0.5 ? %(C_YELLOW)s : ShadowD, saturate((RmE - 0.14) * 12.0) * saturate((0.40 - RmE) * 12.0) * SyB);
}
// a gate opened: a ring of light and a star at its point
if (SysFlashAge >= 0.0 && SysFlashAge < %(L_SYS_FLASH_S)s && SysFlashScale > 0.0)
{
    float2 GtV = (VUV - float2(SysFlashX, SysFlashY)) * FigA / SysFlashScale;
    float GtPf = View.ViewSizeAndInvSize.w / SysFlashScale;
    float GtInk = %(C_INK)s / SysFlashScale;
    if (max(abs(GtV.x), abs(GtV.y)) < %(L_SYS_FLASH_RING1)s + 1.2 * %(L_SYS_FLASH_RING_W)s + GtInk + GtPf)
    {
        %(GATE)s
        %(MASK_G)s
        float GtK = SysFlashAge < %(L_SYS_FLASH_HOLD_S)s ? SysFlashAge / %(L_SYS_FLASH_HOLD_S)s
                                                        : 1.0 - (SysFlashAge - %(L_SYS_FLASH_HOLD_S)s) / (%(L_SYS_FLASH_S)s - %(L_SYS_FLASH_HOLD_S)s);
        float GtT = SysFlashAge / %(L_SYS_FLASH_S)s;
        float GtR = %(L_SYS_FLASH_PX)s * max(GtK, 1e-3);
        float GtD = 1e6;
        for (int w = 0; w < 8; w++)
        {
            float2 GtU = float2(GtA[w].x, GtA[w].y);
            float GtL = GtR * GtA[w].z;
            float GtW = GtR * GtA[w].w;
            %(SPIKE_G)s
        }
        %(DOTS_G)s
        %(RING_G)s
        %(PAINT_G)s
    }
}
""" % d
    # the trail: real_fx's path and its swoosh, line for line; the burning punch's own branch drawn
    trail = R.hlsl_system(swoosh=swoosh)
    trail = trail[trail.index("// 8e. the trail"):]
    a = trail.index("        if (TFire)\n        {\n            // licks of fire")
    b = trail.index("        else\n        {\n", a)
    d["KEPT_T"] = _kept_hlsl("1e9")
    d["GAMMA"] = _x(math.log(0.5) / math.log(R.FX["SWOOSH_PEAK"]))
    d["KEY_T"] = _x(7.0 * 37.719)
    d["MASK_C"] = R._mask("TcB", "TrailDepth - %s" % d["BEHIND_CM"], d["C_CUT_CM"])
    d["DOTS_T"] = _put(d["C_ORANGE"], "%s * TcO * TcA" % _dots_hlsl("TcD", _x(0.7 * CFX["DOT_REACH"]), "(%s * Keep * saturate(5.0 * (1.0 - TcS)))" % _x(0.9 * CFX["DOT_R"])))
    d["PAINT_T"] = _paint_hlsl("TcD", "TPf", "TcInk", ((None, d["C_RED"]), ("1.0", d["C_ORANGE"]), ("2.5", d["C_YELLOW"]), ("4.3", d["C_CREAM"])), "TcO")
    fire = r"""        if (TFire)
        {
            // one crescent of flame, licks on its outer edge leaning back to the tail; behind every man
            float TcN = (Tq[2].x - Tq[0].x) * (Tq[5].y - Tq[2].y) - (Tq[2].y - Tq[0].y) * (Tq[5].x - Tq[2].x) < 0.0 ? -1.0 : 1.0;
            // the nearest point of the smooth path itself, one step on from its cuts': the licks stand on it, and how
            // fast it runs past here says how steep their sides are (off the cuts their line was a smear)
            int TcI = (int)min(floor(Tsh * 5.0), 4.0);
            float TcH = Tsh * 5.0 - TcI;
            float2 TcK = Tq[max(TcI - 1, 0)], TcK2 = Tq[min(TcI + 1, 5)], TcK3 = Tq[min(TcI + 2, 5)];
            float2 TcX = 0.5 * (TcK2 - TcK), TcY = 0.5 * (2.0 * TcK - 5.0 * Tq[TcI] + 4.0 * TcK2 - TcK3), TcZ = 0.5 * (3.0 * Tq[TcI] - TcK - 3.0 * TcK2 + TcK3);
            float2 TcV = float2(0.0, 0.0), TcJ = float2(0.0, 0.0);
            float TcM = 1.0;
            for (int n = 0; n < 2; n++)
            {
                TcV = Tq[TcI] + ((TcZ * TcH + TcY) * TcH + TcX) * TcH - Tp;
                TcJ = (3.0 * TcH * TcZ + 2.0 * TcY) * TcH + TcX;
                TcM = max(dot(TcJ, TcJ) + dot(TcV, 6.0 * TcH * TcZ + 2.0 * TcY), 0.2 * dot(TcJ, TcJ));
                if (n == 0)
                    TcH = clamp(TcI + TcH + clamp(-dot(TcV, TcJ) / TcM, -0.25, 0.25), 0.0, 5.0) - TcI;
            }
            float TcL = (TcI + TcH) / 5.0;
            float TcQ = -TcN * (TcJ.y * TcV.x - TcJ.x * TcV.y < 0.0 ? -1.0 : 1.0) * length(TcV);      // how far outside the path, by the path's own turn
            float TcA = TcL < Keep ? 1.0 : 0.0;
            float TcS = saturate(TcL / max(Keep, 1e-6));
            float TcW = %(W)s * (0.35 + 0.65 * Keep) * pow(max(sin(3.14159265 * pow(max(TcS, 1e-6), %(GAMMA)s)), 0.0), 0.8) * TcA;
            float TcT = %(C_TOOTH)s * TcW;
            float TcP = max(TcT + 0.5 * TcW, 1e-3);
            float TcR = (TcQ - 0.5 * TcW) / TcP;
            float TcU = TcL * %(C_TEETH)s - 2.2 * TrailAge * %(C_TEETH)s - 0.5 * %(C_TOOTH_LEAN)s * saturate(TcR);
            float TcC = floor(TcU);
            TcT *= 0.55 + 0.45 * frac(sin(TcC * 12.9898 + %(KEY_T)s) * 43758.5453);
            float TcE = max(1.0 - abs(2.0 * (TcU - TcC) - 1.0), 1e-6);
            float TcG = (TcU - TcC < 0.5 ? 2.3 : -2.3) * TcT * pow(TcE, 0.15);
            float TcD = max((TcQ - TcW * 0.55 - TcT * pow(TcE, 1.15))
                            / max(length(float2(1.0 + (TcR > 0.0 && TcR < 1.0 ? 0.5 * %(C_TOOTH_LEAN)s / TcP : 0.0) * TcG, 0.2 * TcG * %(C_TEETH)s * length(TcJ) / TcM)), 0.35), -TcQ - 0.55 * TcW);
            TcD = max(TcL < Keep ? TcD : 1e3, 0.45 * (1.0 - length(Tp - Tq[0])));
            %(MASK_C)s
            float TcO = TcB * (1.0 - %(KEPT_T)s);
            float TcInk = %(C_INK_FIRE)s / TrailScale;
            %(DOTS_T)s
            %(PAINT_T)s
        }
""" % dict(d, W=_x(1.25 * R.FX["SWOOSH_W"]))
    trail = trail[:a] + fire + trail[b:]
    return events + trail


def hlsl_shock():
    """A blow, drawn. The same inputs and scope as real_fx's, and what hlsl_fire() declares."""
    d = _dict()
    d["MASK"] = R._mask("BlB", "ShockDepth - %s" % d["C_NEAR_CM"], d["C_CUT_CM"])
    d["MASK_G"] = R._mask("GrB", "ShockDepth - %s" % d["C_DUST_NEAR_CM"], d["C_CUT_CM"])
    d["KEPT_S"], d["KEPT_P"], d["KEPT_B"] = _kept_hlsl("(ShockDepth + 200.0)"), _kept_hlsl("(ShockDepth - PfH * 0.5 * GrR * %s)" % d["CM"]), _kept_hlsl("(ShockDepth + %s)" % d["C_MEN_CM"])
    d["CHIP_S"] = _chip_hlsl("FootV", "(SkU * Sk1)", "SkN", "((Sk1 - Sk0) * SkL)", "SkW", "GrLit", "SkO", "BlPf", "0.0")
    d["HASH_S"] = _hash("SkH", "b", "ShockSeed", (56.0, 57.0))
    d["HASH_P"] = _hash("PfK", "(p + 20.0 * g)", "ShockSeed", (51.0, 52.0, 53.0))
    d["PUFF_INK"] = _put("InkD", _cv("PfD - BlInk * min(1.0, 4.0 * (1.0 - BlK))", "BlPf") + " * PfO")
    d["PUFF_SHADE"], d["PUFF_LIT"] = _put("GrShade", _cv("PfD", "BlPf") + " * PfO"), _put("GrLit", _cv("max(PfD, PfT)", "BlPf") + " * PfO")
    d["PUFF_CURL"] = _put("GrShade", _cv("max(PfC, PfD)", "BlPf") + " * PfO")
    d["HASH_G"] = _hash("GtH", "r", "ShockSeed", (13.0, 14.0, 15.0, 16.0))
    d["CHIP_G"] = _chip_hlsl("FootV", "GtP", "GtU", "(2.6 * GtW)", "GtW", "GrShade", "GrB", "BlPf", "BlChip")
    d["STAR_B"] = _star_hlsl("BkD", "BlowV", d["C_BACK_N"], d["I_MAXBACK"], "BkL", "BkW", "BkS", "BlPf", "(BlA + 0.2)", "BlWay", 2.0, d["C_BACK_SHORT"], d["C_BACK_LEAN"])
    out_of = lambda hold, end: "-0.35 + 1.35 * (1.0 - pow(max(1.0 - saturate((ShockAge - %s) / (%s - %s)), 1e-6), 1.6))" % (hold, end, hold)
    d["OUT_B"], d["OUT_S"] = out_of(d["C_BACK_HOLD"], d["C_BACK_END"]), out_of(d["C_STAR_HOLD"], d["C_STAR_END"])
    d["DOTS_B"] = _put("(BlSuper ? %s : %s)" % (d["C_RED"], d["C_ORANGE"]), "%s * BkO" % _dots_hlsl("BkD", d["C_DOT_REACH"], "(%s * min(1.0, 2.0 * (1.0 - BkS)))" % d["C_DOT_R"]))
    d["PAINT_B"] = _paint_hlsl("BkD", "BlPf", "BlInk * clamp(3.0 * (1.0 - BkS), 0.0, 1.0)", ((None, "(BlSuper ? %s : %s)" % (d["C_RED"], d["C_ORANGE"])), ("0.10 * BkW + 0.5", "(BlSuper ? %s : %s)" % (d["C_ORANGE"], d["C_YELLOW"]))), "BkO")
    d["HEART_B"] = _put(d["C_YELLOW"], _cv("BkD + 0.34 * BkW", "BlPf") + " * BkO")
    d["HASH_C"] = _hash("SpH", "c", "ShockSeed", (1.0, 2.0, 3.0, 4.0))
    d["KEY_5"] = _x(5.0 * 37.719)
    d["CHIP_C"] = _chip_hlsl("BlowV", "SpP0", "SpU", "SpL", "SpW", "SpCol", "BlB", "BlPf", "BlChip")
    d["STAR_C"] = _star_hlsl("CtD", "BlowV", d["C_STAR_N"], d["I_MAXSTAR"], "CtL", "CtW", "CtS", "BlPf", "(CtParry ? 1.5707963 : BlA)", "(CtParry ? float2(0.0, 0.0) : BlWay)", 0.0, d["C_STAR_SHORT"], d["C_STAR_LEAN"], "(CtParry ? 0.0 : 1.0)")
    thin = "BlInk * clamp(3.0 * (1.0 - CtS), 0.0, 1.0)"
    d["PAINT_G"] = _paint_hlsl("CtD", "BlPf", thin, ((None, d["C_STONE"]), ("0.16 * CtW", d["C_BONE"])), "BlB").replace("\n", "\n    ")
    d["PAINT_L"] = _paint_hlsl("CtD", "BlPf", thin, ((None, d["C_ORANGE"]), ("0.14 * CtW", d["C_YELLOW"]), ("0.44 * CtW", d["C_CREAM"])), "BlB").replace("\n", "\n    ")
    d["PAINT_H"] = _paint_hlsl("CtD", "BlPf", thin, ((None, d["C_RED"]), ("0.10 * CtW", d["C_ORANGE"]), ("0.24 * CtW", d["C_YELLOW"]), ("0.48 * CtW", d["C_CREAM"])), "BlB").replace("\n", "\n    ")
    d["RING"] = _ring_hlsl("BlowV", "BlPf", "BlInk", "lerp(%s, %s, 1.0 - (1.0 - RnT) * (1.0 - RnT))" % (d["C_SNAP_R0"], d["C_SNAP_R1"]), "%s * (1.0 - 0.75 * RnT) * min(1.0, 5.0 * (1.0 - RnT))" % d["C_SNAP_W"],
                          "frac(sin(ShockSeed * 78.233 + %s) * 43758.5453) + 0.5 * RnT" % _x(41.0 * 37.719), ("(BlGuard ? %s : %s)" % (d["C_BONE"], d["C_CREAM"]),), "BlB")
    return r"""
// 7e. a blow, drawn: a star at the contact that has run out of itself before
// the face is hidden, flat chips, three crescents of a ring. Behind the men a
// heavy blow's burst of spikes. Under a super hit puffs of sand roll out from
// his feet, lit above and dark below, streaks of the blast between them and
// chips of the ground thrown up. A guard's stop is a small bone one thrown
// back at him who threw it, a parry an upright four-pointed glint
if (BlowOn)
{
    float BlPf = View.ViewSizeAndInvSize.w / max(ShockScale, 1e-6);          // one screen pixel, in figure px
    float BlInk = %(C_INK)s / max(ShockScale, 1e-6);
    float BlChip = %(C_INK_CHIP)s / max(ShockScale, 1e-6);
    float BlK = ShockAge / %(LIFE)s;
    float2 BlWay = float2(ShockDirX, ShockDirY);
    float BlSide = min(1.0, length(BlWay));                                 // (how side-on the blow is)
    bool BlGuard = ShockTier > 3.5;
    bool BlSuper = ShockTier > 2.5 && !BlGuard;
    bool BlRage = BlSuper && ShockEmber < 0.5 && Aura > 0.0;                 // the finisher, his rage still lit
    float BlA = (BlSide > 0.001 ? atan2(ShockDirY, ShockDirX) : 0.0) + (BlGuard ? 3.14159265 : 0.0);
    %(MASK)s
    if (GroundOn)
    {
        %(MASK_G)s
        float GrE = 1.0 - pow(1.0 - BlK, %(GROUND_OUT)s);
        float GrR = lerp(%(GROUND_R0)s, %(GROUND_R1)s, GrE);
        float3 GrLit = ShockEmber > 0.5 ? %(C_SMOKE_LIT)s : %(C_SAND_LIT)s;
        float3 GrShade = ShockEmber > 0.5 ? %(C_SMOKE_SHADE)s : %(C_SAND_SHADE)s;
        // streaks the blast drives over the ground
        float SkO = GrB * (1.0 - %(KEPT_S)s);
        for (int b = 0; b < %(I_BLAST_N)s; b++)
        {
            %(HASH_S)s
            float SkA = 6.2831853 * (b + 0.8 * SkH.x) / %(C_BLAST_N)s;
            float2 SkU = float2(cos(SkA), sin(SkA) * %(GROUND_SQUASH)s);
            float SkL = length(SkU);
            float2 SkN = SkU / SkL;
            float Sk1 = GrR * (0.72 + 0.20 * SkH.y);
            float Sk0 = Sk1 * (0.30 + 0.55 * BlK);
            float SkW = (0.55 + 0.75 * SkH.x) * min(1.0, 8.0 * BlK) * min(1.0, 1.8 * (1.0 - BlK));
            %(CHIP_S)s
        }
        // the puffs: the far side of the ring behind his legs, then the near side
        for (int g = 0; g < 2; g++)
        {
            float PfH = g == 0 ? -1.0 : 1.0;
            float PfO = GrB * (1.0 - %(KEPT_P)s);
            float PfD = 1e6, PfT = 1e6, PfC = 1e6;
            for (int p = 0; p < %(I_PUFF_N)s; p++)
            {
                %(HASH_P)s
                float PfA = PfH * 3.14159265 * (p + 0.5 + 0.6 * (PfK.x - 0.5)) / %(C_PUFF_N)s;
                float PfG = GrR * (0.86 + 0.28 * PfK.y);
                // gathered into three clouds round the ring, small wisps between them; as they die the wisps
                // go first and each cloud draws in to its own middle
                float Pf3 = (3.0 * PfA + 2.4 * ShockSeed) / 6.2831853 - 0.25;
                float PfB = 0.5 + 0.5 * cos(6.2831853 * Pf3);
                PfA -= %(C_PUFF_DRAW)s * saturate((BlK - 0.35) / 0.65) * (Pf3 - floor(Pf3 + 0.5)) * 2.0943951;
                float PfR = lerp(%(C_PUFF_R0)s, %(C_PUFF_R1)s, GrE) * (0.30 + 0.95 * PfB) * (0.65 + 0.60 * PfK.z) * min(1.0, 7.0 * BlK) * (g == 0 ? 0.75 : 1.0)
                          * saturate(2.6 * (1.0 - BlK) * (0.70 + 0.60 * PfK.x) * (0.45 + 0.65 * PfB) - 0.15);
                PfR *= saturate((PfR - 0.7) / 0.8);
                if (PfR >= 0.3)
                {
                    float2 PfV = FootV - float2(cos(PfA), sin(PfA) * %(GROUND_SQUASH)s) * PfG;
                    float PfY = PfV.y + (0.40 + PfK.y * PfB) * PfR;
                    float PfW = cos(PfA) >= 0.0 ? 1.0 : -1.0;
                    PfD = min(PfD, max(length(float2(PfV.x, PfY)) - PfR, PfV.y - 0.15 * PfR));
                    PfT = min(PfT, length(float2(PfV.x + 0.14 * PfR, PfY + 0.36 * PfR)) - 0.94 * PfR);
                    if (PfK.z * PfB > 0.35)
                        PfC = min(PfC, max(max(abs(length(float2(PfV.x - 0.06 * PfR * PfW, PfY + 0.10 * PfR)) - 0.50 * PfR) - 0.055 * PfR, 0.10 * PfR - PfV.x * PfW), PfY - 0.25 * PfR));
                }
            }
            %(PUFF_INK)s
            %(PUFF_SHADE)s
            %(PUFF_LIT)s
            %(PUFF_CURL)s
        }
        // and chips of the ground
        for (int r = 0; r < %(I_GRIT_N)s; r++)
        {
            %(HASH_G)s
            float GtF = lerp(%(GRIT_UP0)s, %(GRIT_UP1)s, GtH.y);
            float GtT = min(ShockAge, 2.0 * GtF / %(GRIT_G)s);
            float GtA = 6.2831853 * (r + GtH.x) / %(C_GRIT_N)s;
            float GtO = 8.0 + lerp(%(GRIT_OUT0)s, %(GRIT_OUT1)s, GtH.z) * GtT;
            float2 GtP = float2(cos(GtA) * GtO, sin(GtA) * GtO * %(GROUND_SQUASH)s - GtF * GtT + 0.5 * %(GRIT_G)s * GtT * GtT);
            float GtW = lerp(%(C_GRIT_W0)s, %(C_GRIT_W1)s, GtH.w) * min(1.0, 3.0 * (1.0 - BlK));
            float GtS = GtA + 9.0 * (GtH.x - 0.5) * GtT;
            float2 GtU = float2(cos(GtS), sin(GtS));
            %(CHIP_G)s
        }
    }
    if (BackOn)
    {
        float BkS = %(OUT_B)s;
        float BkL = %(C_BACK_L)s * (0.72 + 0.28 * min(ShockAge / 0.03, 1.0));
        float BkW = %(C_BACK_W)s;
        float BkD = 1e6;
        %(STAR_B)s
        float BkO = BlB * (1.0 - %(KEPT_B)s);
        %(DOTS_B)s
        %(PAINT_B)s
        if (BlSuper)
            %(HEART_B)s
    }
    // the sparks, under the star until they have left it
    if (max(abs(BlowV.x), abs(BlowV.y)) < %(REACH)s)
    {
        float SpF = (0.5 + (%(FAN)s - 0.5) * smoothstep(%(FAN_SIDE0)s, %(FAN_SIDE1)s, BlSide)) * 6.2831853;
        float SpE = exp(-%(DRAG)s * ShockAge);
        for (int c = 0; c < %(I_MAXN)s; c++)
        {
            %(HASH_C)s
            float SpS = %(LIFE)s * (0.45 + 0.55 * SpH.z);
            if (c < %(C_N)s && ShockAge < SpS)
            {
                float SpT = BlA + (2.0 * SpH.x - 1.0) * SpF;
                float SpV = %(SPEED)s * (0.45 + 0.55 * SpH.y);
                float2 SpP0 = float2(cos(SpT), sin(SpT)) * (SpV * (1.0 - SpE) / %(DRAG)s) + float2(0.0, 0.5 * %(G)s * ShockAge * ShockAge);
                float2 SpG = float2(cos(SpT), sin(SpT)) * (SpV * SpE) + float2(0.0, %(G)s * ShockAge);
                float SpN = max(length(SpG), 1e-3);
                float2 SpU = SpG / SpN;
                float SpHeat = 1.0 - ShockAge / SpS;
                float SpW = %(C_W)s * (0.7 + 0.7 * SpH.w) * min(1.0, 2.5 * SpHeat);
                float SpL = max(%(C_LONG)s * SpW, %(STREAK_S)s * SpN * min(1.0, 2.5 * SpHeat));
                bool SpPink = BlRage && frac(sin(c * 12.9898 + ShockSeed * 78.233 + %(KEY_5)s) * 43758.5453) < %(RAGE_SHARE)s;
                float3 SpCol = BlGuard ? (SpHeat > 0.5 ? %(C_BONE)s : %(C_STONE)s)
                             : (SpPink ? (SpHeat > 0.62 ? %(C_BLUSH)s : (SpHeat > 0.35 ? ShadowD : SystemD))
                                       : (SpHeat > 0.66 ? %(C_CREAM)s : (SpHeat > 0.45 ? %(C_YELLOW)s : (SpHeat > 0.2 ? %(C_ORANGE)s : %(C_RED)s))));
                %(CHIP_C)s
            }
        }
    }
    // the star at the contact
    if (ShockAge < %(C_STAR_END)s && max(abs(BlowV.x), abs(BlowV.y)) < 1.46 * %(C_STAR_L)s + 2.3 * (BlInk + 0.5 * BlPf))
    {
        bool CtParry = ShockTier > 4.5;
        float CtS = %(OUT_S)s;
        float CtL = %(C_STAR_L)s * (0.70 + 0.30 * min(ShockAge / 0.025, 1.0));
        float CtW = %(C_STAR_W)s;
        float CtD = 1e6;
        %(STAR_C)s
        if (BlGuard)
        {
            %(PAINT_G)s
        }
        else if (ShockTier < 1.5)
        {
            %(PAINT_L)s
        }
        else
        {
            %(PAINT_H)s
        }
    }
    // the ring: three crescents
    if (ShockAge < %(C_SNAP_S)s)
    {
        float RnT = ShockAge / %(C_SNAP_S)s;
        %(RING)s
    }
}
""" % d


# ------------------------------------------------------------ numpy mirror
def _c(k):
    import numpy as np
    return np.array(CFX[k])


def _cov(d, pf):
    import numpy as np
    return np.clip(0.5 - d / pf, 0.0, 1.0)


def _lay(o, col, a):
    import numpy as np
    return o + (np.asarray(col) - o) * a[..., None]


def _win(shape, x, y, s, rx, ry, oy=0.0):
    """The part of the picture within rx, ry figure px of (x, y + oy): its slice, and the figure px from (x, y)."""
    import numpy as np
    H, W = shape[:2]
    a = W / H
    x0, x1 = int(math.floor((x - rx * s / a) * W)) - 1, int(math.ceil((x + rx * s / a) * W)) + 1
    y0, y1 = int(math.floor((y + (oy - ry) * s) * H)) - 1, int(math.ceil((y + (oy + ry) * s) * H)) + 1
    x0, x1, y0, y1 = max(x0, 0), min(x1, W), max(y0, 0), min(y1, H)
    if x0 >= x1 or y0 >= y1:
        return None
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    return (slice(y0, y1), slice(x0, x1)), ((xx + 0.5) / W - x) * a / s, ((yy + 0.5) / H - y) / s


def _kept(D, fighter, thr):
    """How much of a pixel is a man nearer than `thr`, or the ink round him."""
    import numpy as np
    import anime_look as AL
    L = AL.LOOK
    ro = L["LINE_FIGHTER_PX"] * L["OUTER_SHARE"] * D.shape[0] / 1080.0
    f = fighter & (D < thr)
    out = np.zeros(D.shape)
    for k in (0, 1):
        rk = max(ro + (-0.5 if k == 0 else 0.5), 0.0)
        o = np.zeros(D.shape, bool)
        for i in range(8):
            a = math.pi * i / 4.0
            dx, dy = int(math.floor(0.5 + math.cos(a) * rk)), int(math.floor(0.5 + math.sin(a) * rk))
            o |= R._shift(f, dx, dy) & (R._shift(D, dx, dy) < D)
        out += 0.5 * o
    return np.maximum(out, f.astype(float))


def _dots(shape, at, d, reach, size):
    """The dot screen outside a shape's edge: `d` figure px beyond it, the dots gone at `reach`."""
    import numpy as np
    H, W = shape[:2]
    lines = H / 1080.0
    yy, xx = np.mgrid[at[0], at[1]].astype(float)
    px, py = (xx + 0.5) / lines, (yy + 0.5) / lines
    tx, ty = (px + py) * 0.70710678 / CFX["DOT_PX"], (px - py) * 0.70710678 / CFX["DOT_PX"]
    tr = np.hypot(tx - np.floor(tx) - 0.5, ty - np.floor(ty) - 0.5) * CFX["DOT_PX"]
    r = size * np.sqrt(np.clip(1.0 - d / reach, 0.0, 1.0))
    return np.clip((r - tr) * lines + 0.5, 0.0, 1.0) * np.clip(r - 0.3, 0.0, 1.0)


def _spikes(vx, vy, rows, pf, T=0.9):
    """How far outside a burst of spikes each point is; a spike run out to less than a pixel's width is none."""
    import numpy as np
    d = np.full_like(vx, 1e6)
    for ux, uy, L, W, s, b, cv, sw, ph in rows:
        if W * (1.0 - s) <= pf:
            continue
        a, c = vx * ux + vy * uy, -vx * uy + vy * ux
        x = a / L
        xp = np.maximum(x, 0.0)
        if b or sw:
            c = c - L * xp * (b * xp + sw * np.sin(6.2831853 * (1.1 * xp + ph)))
        c = np.abs(c)
        k1 = 1.0 / math.hypot(1.0, W / L * (1.0 + 0.5 * cv) + 0.5 * abs(b))
        d = np.minimum(d, np.maximum(np.maximum((c - W * (1.0 - x) * (1.0 + cv * xp)) * k1, (c - (a - s * L) * T) / math.hypot(1.0, T)), (a - L) * 0.45))
    return d


def _star_rows(n, L, W, s, sd, way, seed, hk, short, lean, loose=1.0):
    rows = []
    for i in range(n):
        h1, h2 = R._hsh(i, seed, 31.0 + hk), R._hsh(i, seed, 32.0 + hk)
        a0 = sd + 6.2831853 * (i + 0.5 * loose * (h1 - 0.5)) / n
        ux, uy = math.cos(a0), math.sin(a0)
        li = L * (1.0 if i % 2 == 0 else short) * (1.0 + loose * (0.32 * h2 - 0.16)) * (1.0 + lean * (ux * way[0] + uy * way[1]))
        rows.append((ux, uy, li, W * (0.55 + 0.45 * li / L), s, 0.0, 0.0, 0.0, 0.0))
    return rows


def _out_of(age, hold, end):
    """Where the spikes start, a share of their length: whole until `hold`, then run out to the tips by `end`."""
    t = min(max((age - hold) / (end - hold), 0.0), 1.0)
    return -0.35 + 1.35 * (1.0 - max(1.0 - t, 1e-6) ** 1.6)


def _thin(ink, s):
    """The line of spikes that start `s` of the way out: gone with the last of them."""
    return ink * min(max(3.0 * (1.0 - s), 0.0), 1.0)


def _paint(o, d, pf, ink, inkc, bands, show):
    o = _lay(o, inkc, _cov(d - ink, pf) * show)
    for q, c in bands:
        o = _lay(o, c, _cov(d + q, pf) * show)
    return o


def _ring(o, vx, vy, pf, ink, rr, hw, turn, cols, show, inkc):
    """Three crescents on a circle of radius rr. The line round them thins as they do, or it was left when they had gone."""
    import numpy as np
    ink = min(ink, hw)
    show = show * min(max(2.0 * hw / pf - 1.0, 0.0), 1.0)          # (thinner than a pixel it is gone)
    r = np.hypot(vx, vy)
    q = np.arctan2(vy, vx) / 6.2831853 * 3.0 + turn
    q = q - np.floor(q)
    w = (hw + 2.0 * ink) * np.maximum(np.sin(3.14159265 * q), 1e-6) ** 0.7 - 2.0 * ink
    d = np.abs(r - rr) - w
    o = _lay(o, inkc, _cov(d - 0.8 * ink, pf) * show)
    o = _lay(o, cols[0], _cov(d, pf) * show)
    if len(cols) > 1:
        o = _lay(o, cols[1], _cov(np.abs(r - rr + 0.25 * hw) - 0.42 * w, pf) * (w > 0) * show)
    return o


def _chip(o, vx, vy, pf, ink, A, way, ln, w, col, show, inkc):
    """A flat kite, its head at A, `ln` long the way it flies."""
    import numpy as np
    ux, uy = way
    a = (vx - A[0]) * ux + (vy - A[1]) * uy + ln
    c = np.abs(-(vx - A[0]) * uy + (vy - A[1]) * ux)
    s1, s2 = w / (0.68 * ln), w / (0.32 * ln)
    d = np.maximum(np.maximum((c - s1 * a) / math.hypot(1.0, s1), (c - s2 * (ln - a)) / math.hypot(1.0, s2)), np.maximum(-a, a - ln) * 0.45)
    ink = min(ink, 0.7 * w)
    show = show * min(max(2.0 * w / pf - 1.0, 0.0), 1.0)          # (thinner than a pixel it is gone)
    o = _lay(o, inkc, _cov(d - ink, pf) * show)
    return _lay(o, col, _cov(d, pf) * show)


def _bank(o, vx, vy, r, way, pf, ink, lit, shade, show, inkc):
    """A cloud of four puffs in one outline, the big one first along `way`: lit tops, dark undersides, a curl."""
    import numpy as np
    d, top, curl = (np.full_like(vx, 1e6) for _ in range(3))
    flip = 1.0 if way[0] >= 0.0 else -1.0
    for back, up, pr in ((0.0, 0.60, 1.0), (0.95, 0.98, 0.66), (1.25, 0.22, 0.60), (2.10, 0.30, 0.38)):
        x, y, q = vx + back * way[0] * r, vy + (back * way[1] + up) * r, pr * r
        d = np.minimum(d, np.hypot(x, y) - q)
        top = np.minimum(top, np.hypot(x + 0.20 * q, y + 0.30 * q) - 0.84 * q)
        e = np.hypot(x - 0.06 * q * flip, y + 0.04 * q)
        curl = np.minimum(curl, np.maximum(np.maximum(np.abs(e - 0.52 * q) - 0.055 * q, 0.10 * q - x * flip), y - 0.30 * q))
    o = _lay(o, inkc, _cov(d - ink, pf) * show)
    o = _lay(o, shade, _cov(d, pf) * show)
    o = _lay(o, lit, _cov(np.maximum(d, top), pf) * show)
    return _lay(o, shade, _cov(np.maximum(curl, d), pf) * show)


def shock(out, D, sh, rage=0.0, fighter=None):
    import numpy as np
    tier, age = int(round(sh["tier"])), sh["age"]
    F = R.FX
    if age < 0.0 or tier < 1 or age >= F["LIFE"][min(tier, 5) - 1]:
        return out
    i = min(tier, 5) - 1
    guard = tier > 3
    ember = sh.get("ember", 0.0) > 0.5
    rage = tier == 3 and not ember and rage > 0.0
    life, seed = F["LIFE"][i], sh["seed"]
    H, W = D.shape
    s = max(sh["scale"], 1e-6)
    pf = 1.0 / H / s
    ink, chip = CFX["INK"] / 1080.0 / s, CFX["INK_CHIP"] / 1080.0 / s
    P = R._colours()
    inkc = np.array(_ink())
    way = sh["dir"]
    side = min(1.0, math.hypot(*way))
    sd = (math.atan2(way[1], way[0]) if side > 0.001 else 0.0) + (3.14159265 if guard else 0.0)
    sb = R._mask_of(D, sh["depth"] - CFX["NEAR_CM"], CFX["CUT_CM"])
    fighter = np.zeros(D.shape, bool) if fighter is None else fighter
    k = age / life
    out = out.copy()
    # the ground under a super hit: round puffs rolling out from his feet, and chips of it thrown up
    if tier == 3:
        e = 1.0 - (1.0 - k) ** F["GROUND_OUT"]
        rg = R._lerp(*F["GROUND_R"], e)
        w = _win(D.shape, *sh["foot"], s, *CFX["GROUND_BOX"])
        if w:
            at, gx, gy = w
            near = R._mask_of(D, sh["depth"] - CFX["DUST_NEAR_CM"], CFX["CUT_CM"])[at]
            o = out[at]
            cm = R._cm_per_px()
            lit, shade = (_c("SMOKE_LIT"), _c("SMOKE_SHADE")) if ember else (_c("SAND_LIT"), _c("SAND_SHADE"))
            # streaks the blast drives over the ground
            for b in range(CFX["BLAST_N"]):
                h1, h2 = R._hsh(b, seed, 56.0), R._hsh(b, seed, 57.0)
                a = 6.2831853 * (b + 0.8 * h1) / CFX["BLAST_N"]
                u = (math.cos(a), math.sin(a) * F["GROUND_SQUASH"])
                r1 = rg * (0.72 + 0.20 * h2)
                r0 = r1 * (0.30 + 0.55 * k)
                ul = math.hypot(*u)
                ww = (0.55 + 0.75 * h1) * min(1.0, 8.0 * k) * min(1.0, 1.8 * (1.0 - k))
                show = near * (1.0 - _kept(D, fighter, sh["depth"] + 200.0)[at]) if b == 0 else show
                o = _chip(o, gx, gy, pf, 0.0, (u[0] * r1, u[1] * r1), (u[0] / ul, u[1] / ul), (r1 - r0) * ul, ww, lit, show, inkc)
            for front in (0, 1):
                half = (1.0 if front else -1.0)
                show = near * (1.0 - _kept(D, fighter, sh["depth"] - half * 0.5 * rg * cm)[at])
                b, top, curl = (np.full_like(gx, 1e6) for _ in range(3))
                for j in range(CFX["PUFF_N"]):
                    h1, h2, h3 = (R._hsh(j + 20.0 * front, seed, kk) for kk in (51.0, 52.0, 53.0))
                    a = half * 3.14159265 * (j + 0.5 + 0.6 * (h1 - 0.5)) / CFX["PUFF_N"]
                    ro = rg * (0.86 + 0.28 * h2)
                    # gathered into three clouds round the ring, small wisps between them; as they die the wisps go first
                    # and each cloud draws in to its own middle, or it came apart into a ring of marbles
                    at3 = (3.0 * a + 2.4 * seed) / 6.2831853 - 0.25
                    bank = 0.5 + 0.5 * math.cos(6.2831853 * at3)
                    a -= CFX["PUFF_DRAW"] * min(max((k - 0.35) / 0.65, 0.0), 1.0) * (at3 - math.floor(at3 + 0.5)) * 2.0943951
                    r = (R._lerp(*CFX["PUFF_R"], e) * (0.30 + 0.95 * bank) * (0.65 + 0.60 * h3) * min(1.0, 7.0 * k) * (1.0 if front else 0.75)
                         * min(max(2.6 * (1.0 - k) * (0.70 + 0.60 * h1) * (0.45 + 0.65 * bank) - 0.15, 0.0), 1.0))
                    r *= min(max((r - 0.7) / 0.8, 0.0), 1.0)          # (no beads)
                    if r < 0.3:
                        continue
                    x, yb = gx - math.cos(a) * ro, gy - math.sin(a) * ro * F["GROUND_SQUASH"]
                    y = yb + (0.40 + 1.00 * h2 * bank) * r
                    b = np.minimum(b, np.maximum(np.hypot(x, y) - r, yb - 0.15 * r))
                    top = np.minimum(top, np.hypot(x + 0.14 * r, y + 0.36 * r) - 0.94 * r)
                    fl = 1.0 if math.cos(a) >= 0.0 else -1.0
                    q = np.hypot(x - 0.06 * r * fl, y + 0.10 * r)
                    curl = np.minimum(curl, np.maximum(np.maximum(np.abs(q - 0.50 * r) - 0.055 * r, 0.10 * r - x * fl), y - 0.25 * r) + (0.0 if h3 * bank > 0.35 else 1e6))
                o = _lay(o, inkc, _cov(b - ink * min(1.0, 4.0 * (1.0 - k)), pf) * show)
                o = _lay(o, shade, _cov(b, pf) * show)
                o = _lay(o, lit, _cov(np.maximum(b, top), pf) * show)
                o = _lay(o, shade, _cov(np.maximum(curl, b), pf) * show)
            for b in range(CFX["GRIT_N"]):
                b1, b2, b3, b4 = (R._hsh(b, seed, kk) for kk in (13.0, 14.0, 15.0, 16.0))
                up = R._lerp(*F["GRIT_UP"], b2)
                bt = min(age, 2.0 * up / F["GRIT_G"])
                ba, bv = 6.2831853 * (b + b1) / CFX["GRIT_N"], R._lerp(*F["GRIT_OUT"], b3)
                px, py = math.cos(ba) * (8.0 + bv * bt), math.sin(ba) * (8.0 + bv * bt) * F["GROUND_SQUASH"] - up * bt + 0.5 * F["GRIT_G"] * bt * bt
                gw = R._lerp(*CFX["GRIT_W"], b4) * min(1.0, 3.0 * (1.0 - k))
                ta = ba + 9.0 * (b1 - 0.5) * bt
                o = _chip(o, gx, gy, pf, chip, (px, py), (math.cos(ta), math.sin(ta)), 2.6 * gw, gw, shade, near, inkc)
            out[at] = o
    # the burst, behind the men
    if CFX["BACK_N"][i] and age < CFX["BACK_END"][i] and not ember and not rage:
        L = CFX["BACK_L"][i] * (0.72 + 0.28 * min(age / 0.03, 1.0))
        far = 1.42 * CFX["BACK_L"][i] + CFX["DOT_REACH"] / 0.45 + 1.0
        w = _win(D.shape, sh["x"], sh["y"], s, far, far)
        if w:
            at, vx, vy = w
            run = _out_of(age, CFX["BACK_HOLD"][i], CFX["BACK_END"][i])
            d = _spikes(vx, vy, _star_rows(CFX["BACK_N"][i], L, CFX["BACK_W"][i], run, sd + 0.2, way, seed, 2.0, CFX["BACK_SHORT"], CFX["BACK_LEAN"]), pf)
            show = sb[at] * (1.0 - _kept(D, fighter, sh["depth"] + CFX["MEN_CM"])[at])
            WW = CFX["BACK_W"][i]
            if i == 2:
                bands = ((0.0, _c("RED")), (0.10 * WW + 0.5, _c("ORANGE")), (0.34 * WW, _c("YELLOW")))
                dots = _c("RED")
            else:
                bands = ((0.0, _c("ORANGE")), (0.10 * WW + 0.5, _c("YELLOW")))
                dots = _c("ORANGE")
            o = out[at]
            o = _lay(o, dots, _dots(D.shape, at, d, CFX["DOT_REACH"], CFX["DOT_R"] * min(1.0, 2.0 * (1.0 - run))) * show)
            out[at] = _paint(o, d, pf, _thin(ink, run), inkc, bands, show)
    # the sparks: flat chips, under the star until they have left it
    fan = (0.5 + (F["FAN"][i] - 0.5) * float(R._smooth(*F["FAN_SIDE"], side))) * 6.2831853
    reach = R._reach(i)
    w = _win(D.shape, sh["x"], sh["y"], s, reach, reach)
    if w:
        at, vx, vy = w
        o, show = out[at], sb[at]
        for c in range(CFX["N"][i]):
            h1, h2, h3, h4, h5 = (R._hsh(c, seed, kk) for kk in (1.0, 2.0, 3.0, 4.0, 5.0))
            sl = life * (0.45 + 0.55 * h3)
            if age >= sl:
                continue
            a = sd + (2.0 * h1 - 1.0) * fan
            sp = F["SPEED"][i] * (0.45 + 0.55 * h2)
            go = sp * (1.0 - math.exp(-F["DRAG"] * age)) / F["DRAG"]
            A = (math.cos(a) * go, math.sin(a) * go + 0.5 * F["G"] * age * age)
            vel = (math.cos(a) * sp * math.exp(-F["DRAG"] * age), math.sin(a) * sp * math.exp(-F["DRAG"] * age) + F["G"] * age)
            vl = max(math.hypot(*vel), 1e-3)
            heat = 1.0 - age / sl
            ww = CFX["W"][i] * (0.7 + 0.7 * h4) * min(1.0, 2.5 * heat)
            ln = max(CFX["LONG"] * ww, F["STREAK_S"][i] * vl * min(1.0, 2.5 * heat))
            if guard:
                col = _c("BONE") if heat > 0.5 else _c("STONE")
            elif rage and h5 < F["RAGE_SHARE"]:
                col = _c("BLUSH") if heat > 0.62 else P["shadow"] if heat > 0.35 else P["system"]
            else:
                col = _c("CREAM") if heat > 0.66 else _c("YELLOW") if heat > 0.45 else _c("ORANGE") if heat > 0.2 else _c("RED")
            o = _chip(o, vx, vy, pf, chip, A, (vel[0] / vl, vel[1] / vl), ln, ww, col, show, inkc)
        out[at] = o
    # the star at the contact
    if age < CFX["STAR_END"][i]:
        L = CFX["STAR_L"][i] * (0.70 + 0.30 * min(age / 0.025, 1.0))
        far = 1.46 * CFX["STAR_L"][i] + 2.3 * (ink + 0.5 * pf)
        w = _win(D.shape, sh["x"], sh["y"], s, far, far)
        if w:
            at, vx, vy = w
            parry = tier == 5
            run = _out_of(age, CFX["STAR_HOLD"][i], CFX["STAR_END"][i])
            rows = _star_rows(CFX["STAR_N"][i], L, CFX["STAR_W"][i], run, 1.5707963 if parry else sd, (0.0, 0.0) if parry else way, seed, 0.0, CFX["STAR_SHORT"][i], CFX["STAR_LEAN"], 0.0 if parry else 1.0)
            d = _spikes(vx, vy, rows, pf)
            WW = CFX["STAR_W"][i]
            if guard:
                bands = ((0.0, _c("STONE")), (0.16 * WW, _c("BONE")))
            elif i == 0:
                bands = ((0.0, _c("ORANGE")), (0.14 * WW, _c("YELLOW")), (0.44 * WW, _c("CREAM")))
            else:
                bands = ((0.0, _c("RED")), (0.10 * WW, _c("ORANGE")), (0.24 * WW, _c("YELLOW")), (0.48 * WW, _c("CREAM")))
            out[at] = _paint(out[at], d, pf, _thin(ink, run), inkc, bands, sb[at])
    # the ring: three crescents
    if age < CFX["SNAP_S"][i]:
        t = age / CFX["SNAP_S"][i]
        r0, r1 = CFX["SNAP_R0"][i], CFX["SNAP_R1"][i]
        far = r1 + CFX["SNAP_W"][i] + ink + pf
        w = _win(D.shape, sh["x"], sh["y"], s, far, far)
        if w:
            at, vx, vy = w
            out[at] = _ring(out[at], vx, vy, pf, ink, r0 + (r1 - r0) * (1.0 - (1.0 - t) ** 2), CFX["SNAP_W"][i] * (1.0 - 0.75 * t) * min(1.0, 5.0 * (1.0 - t)), R._hsh(0, seed, 41.0) + 0.5 * t, (_c("BONE" if guard else "CREAM"),), sb[at], inkc)
    return out


def _ink():
    import anime_look as AL
    return AL.display(AL.LOOK["INK"])


def fire(out, D, fist=None, burn=None, saud=None, fighter=None):
    import numpy as np
    H, W = D.shape
    inkc = np.array(_ink())
    P = R._colours()
    F = R.FX
    fighter = np.zeros(D.shape, bool) if fighter is None else fighter
    out = out.copy()
    hot = (_c("RED"), _c("ORANGE"), _c("YELLOW"), _c("CREAM"))
    if burn is not None and 0.0 <= burn["age"] < F["BURN_S"]:
        age, seed, s = burn["age"], burn["seed"], burn["scale"]
        blast = burn.get("rage", 0.0) > 0.5
        cols = (_c("PLUM"), P["system"], P["shadow"], _c("BLUSH")) if blast else hot
        pf, ink = 1.0 / H / s, CFX["INK_FIRE"] / 1080.0 / s
        k = age / F["BURN_S"]
        e = 1.0 - math.exp(-F["BURN_OUT"] * (age + F["BURN_LEAD"]))
        w = _win(D.shape, burn["x"], burn["y"], s, *CFX["BURN_BOX"])
        if w:
            at, vx, vy = w
            dx, dy = burn["dir"]
            f = min(1.0, math.hypot(dx, dy))
            a0 = math.atan2(dy, dx) if f > 0.001 else -1.5707963
            bb = R._mask_of(D, burn["depth"] - F["BEHIND_CM"], CFX["CUT_CM"])[at]
            show = bb * (1.0 - _kept(D, fighter, burn["depth"] + CFX["MEN_CM"])[at])
            o = out[at]
            # smoke after the fire, never after the rage's
            if not blast:
                for m in range(CFX["SMOKE_N"]):
                    h1, h2, h3 = (R._hsh(m, seed, kk) for kk in (61.0, 62.0, 63.0))
                    t = min(max((k - 0.18 - 0.20 * h3) / 0.62, 0.0), 1.0)
                    r = R._lerp(*CFX["SMOKE_R"], h1) * math.sin(3.14159265 * max(t, 1e-6) ** 0.7)
                    if r < 0.4:
                        continue
                    cx = math.cos(a0) * 22.0 * f * e + 46.0 * (h2 - 0.5)
                    cy = math.sin(a0) * 22.0 * f * e - 14.0 - 46.0 * t
                    o = _bank(o, vx - cx, vy - cy, r, (0.35 if h1 > 0.5 else -0.35, -0.94), pf, ink, _c("SMOKE_LIT"), _c("SMOKE_SHADE"), show, inkc)
            rows = []
            n = CFX["BURN_N"]
            for m in range(n):
                h1, h2, h3, h4 = (R._hsh(m, seed, kk) for kk in (71.0, 72.0, 73.0, 74.0))
                a = a0 + 3.14159265 * ((2.0 * m + 1.0 + 1.1 * (h1 - 0.5)) / n - 1.0)
                ux, uy = math.cos(a), math.sin(a)
                ahead = 0.5 + 0.5 * math.cos(a - a0)
                g = R._lerp(0.72, 0.40 + 0.72 * ahead, f) * (1.0 + 0.22 * max(-uy, 0.0)) * (1.0 - 0.35 * max(uy, 0.0))
                L = R._lerp(*CFX["BURN_L"], e) * g * (0.74 + 0.5 * h2)
                WW = R._lerp(*CFX["BURN_W"], e) * (0.72 + 0.5 * h3) * (0.6 + 0.4 * g) * (1.0 - 0.55 * max(k - 0.25, 0.0) / 0.75)
                start = CFX["BURN_HOLD"] + 0.10 * h4
                t = min(max((k - start) / (0.72 + 0.28 * h1 - start), 0.0), 1.0)
                rows.append((ux, uy, L, WW, -0.35 + 1.36 * max(t, 1e-6) ** 0.85, -ux * CFX["BURN_BEND"] * (0.6 + 0.8 * h4), 1.1, 0.07, h4 - 1.5 * age))
            d = _spikes(vx, vy + CFX["BURN_RISE"] * k * k, rows, pf, 0.75)
            o = _lay(o, cols[1] if blast else cols[0], _dots(D.shape, at, d, CFX["DOT_REACH"] * 1.2, CFX["DOT_R"] * min(1.0, 2.2 * (1.0 - k))) * show)
            thin = 1.0 - 0.5 * k
            out[at] = _paint(o, d, pf, _thin(ink, k), inkc, ((0.0, cols[0]), (1.5 * thin, cols[1]), (3.9 * thin, cols[2]), (7.0 * thin, cols[3])), show)
    if fist is not None and fist["heat"] > 0.0:
        heat, s, t = fist["heat"], fist["scale"], fist["time"]
        pf, ink = 1.0 / H / s, CFX["INK_FIRE"] / 1080.0 / s
        w = _win(D.shape, fist["x"], fist["y"], s, CFX["FLAME_BOX"], CFX["FLAME_BOX"])
        if w:
            at, vx, vy = w
            fx, fy = fist["dir"]
            fy = fy - CFX["FLAME_UP"]
            fl = max(math.hypot(fx, fy), 1e-3)
            ux, uy = fx / fl, fy / fl
            g = 0.55 + 0.45 * min(heat, 1.25)
            px, py = vx * ux + vy * uy, -vx * uy + vy * ux
            d = np.hypot(px, py) - CFX["FLAME_BODY"] * g
            for side, long_, rate, h1, wide, h2 in _tongues():
                L = CFX["FLAME_L"] * g * long_ * (0.86 + 0.14 * math.sin(6.2831853 * (rate * t + h1)))
                WW = CFX["FLAME_W"] * g * wide
                x = px / L
                xp = np.maximum(x, 0.0)
                c = np.abs(py - CFX["FLAME_SIDE"] * side * g - L * xp * (0.13 * np.sin(6.2831853 * (0.9 * xp - 1.6 * t + h2)) + 0.10 * side * xp))
                dd = np.maximum((c - WW * (1.0 - x) * (1.0 + 1.0 * xp)) / math.hypot(1.0, 1.5 * WW / L), -px - 2.0)
                d = np.minimum(d, dd)
            # licks breaking off the top
            for m in range(CFX["LICK_N"]):
                h1 = R._hsh(m, 3.0, 85.0)                  # (the same three for ever: how each one weaves)
                p = 1.3 * t + m / CFX["LICK_N"]
                j = math.floor(p)
                p -= j
                h2 = R._hsh(m + 7.0 * (j % 13), 3.0, 86.0)
                r = 2.3 * g * (1.0 - p) * min(1.0, 5.0 * p)
                if r < 0.15:
                    continue
                cx, cy = CFX["FLAME_L"] * g * (0.66 + 0.62 * p), (h2 - 0.5) * 15.0 * g + 2.0 * math.sin(6.2831853 * (p + h1))
                a = px - cx + 1.6 * r
                x = a / (4.6 * r)
                c = np.abs(py - cy)
                d = np.minimum(d, np.maximum((c - 1.3 * r * (1.0 - x) * (1.0 + 1.0 * np.maximum(x, 0.0))) * 0.9, c - a * 0.9))
            own = np.maximum(_kept(D, fighter if saud is None else saud, 1e9), _kept(D, fighter, fist["depth"] + CFX["MEN_CM"]))
            show = (R._mask_of(D, fist["depth"] + F["FLAME_BEHIND_CM"], CFX["CUT_CM"]) * (1.0 - own))[at]
            o = out[at]
            o = _lay(o, hot[1], _dots(D.shape, at, d, 9.0, CFX["DOT_R"] * 0.9) * show)
            out[at] = _paint(o, d, pf, ink, inkc, ((0.0, hot[0]), (1.1, hot[1]), (2.9, hot[2]), (5.6, hot[3])), show)
    return out


def _him(saud, cx, cy, sx, X, Y):
    """Is he at figure px X, Y from (cx, cy)?"""
    import numpy as np
    H, W = saud.shape
    return saud[np.clip(np.floor(cy * H + Y * sx * H).astype(int), 0, H - 1), np.clip(np.floor(cx * W + X * sx * H).astype(int), 0, W - 1)]


def _tongue(q, t, cell, k):
    """How high the flame stands at q along his edge, 0..1: one point a cell, each its own height, changing."""
    import numpy as np
    def h(i, kk):
        v = np.sin(i * 12.9898 + kk * 37.719) * 43758.5453
        return v - np.floor(v)
    c = np.floor(q / cell)
    f = q / cell - c
    h1, h2 = h(c, k), h(c, k + 1.0)
    j = t * CFX["AURA_RATE"] + 10.0 * h1
    jf = np.floor(j)
    jt = j - jf
    jt = jt * jt * (3.0 - 2.0 * jt)
    wrap = lambda v: v - 97.0 * np.floor(v / 97.0)      # (the clock never stops: unwrapped it runs the hash out of a float)
    r = R._lerp(h(c + 57.0 * wrap(jf), k + 2.0), h(c + 57.0 * wrap(jf + 1.0), k + 2.0), jt)
    peak = 0.5 + 0.36 * (h2 - 0.5)
    return (0.30 + 0.70 * r) * np.maximum(np.where(f < peak, f / peak, (1.0 - f) / (1.0 - peak)), 1e-6) ** 1.2


def _line(X, Y):
    """The straight line a flame stands on through figure px X, Y from his middle: (the way back down it to him, which
    line it is, his side of it, is it one of the fan over his shoulders)."""
    import numpy as np
    K = CFX["AURA_LEAN"]
    n = math.hypot(1.0, K)
    side = np.where(X < 0.0, -1.0, 1.0)
    dy = Y - CFX["AURA_HEART"]
    low = (np.abs(X) + K * dy) / n                 # how far under the line that parts the fan from the sides
    l = np.maximum(np.hypot(X, dy), 1e-3)
    fan = low < 0.0
    gx, gy = np.where(fan, -X / l, -side * K / n), np.where(fan, -dy / l, 1.0 / n)
    return gx, gy, side * np.where(fan, CFX["AURA_FAN"] * np.arctan2(np.abs(X), np.maximum(-dy, 1e-3)), CFX["AURA_FAN"] * math.atan(K) + low), side, fan


def _walk(saud, aura, X, Y, gx, gy):
    """Down the line in whole steps: (is he met, how far it went before he was)."""
    import numpy as np
    gone, met = np.zeros(X.shape), np.zeros(X.shape, bool)
    for _ in range(CFX["AURA_STEPS"]):
        met |= _him(saud, aura["x"], aura["y"], aura["scale"], X + gx * (gone + CFX["AURA_STEP"]), Y + gy * (gone + CFX["AURA_STEP"]))
        gone = np.where(met, gone, gone + CFX["AURA_STEP"])
    return met, gone


def _flame(saud, aura, X, Y, hi):
    """(outer, inner): is the flame of his rage at figure px X, Y? Flames stand along straight lines: fanned out of his
    chest over his head and shoulders, leaning out from his sides. From the point, back down its line to him: it is
    flame where he is met within the height a flame has there."""
    import numpy as np
    gx, gy, q, side, fan = _line(X, Y)
    met, gone = _walk(saud, aura, X, Y, gx, gy)
    w = CFX["AURA_STEP"]
    for _ in range(CFX["AURA_HALVE"]):
        w *= 0.5
        gone = np.where(_him(saud, aura["x"], aura["y"], aura["scale"], X + gx * (gone + w), Y + gy * (gone + w)), gone, gone + w)
    # no flame across his middle: a leg on the far side of it is not this side's
    hi = hi * np.where(fan, 1.0, np.clip(side * (X + gx * gone) / CFX["AURA_IN"], 0.0, 1.0))
    # and none at the box's own sides: it ends in a point there, never on a straight line
    bx, by, mid = CFX["AURA_BOX"]
    hi = hi * np.clip((bx - np.abs(X)) / CFX["AURA_FADE"], 0.0, 1.0) * np.clip((by - np.abs(Y - mid)) / CFX["AURA_FADE"], 0.0, 1.0)
    t = aura.get("time", 0.0)
    q = q + CFX["AURA_SWAY"] * np.sin(6.2831853 * (gone / 30.0 - 1.5 * t) + 0.10 * q) * gone / CFX["AURA_H"]
    h = hi * np.maximum(_tongue(q, t, CFX["AURA_CELL"], 91.0), 0.55 * _tongue(q + 0.45 * CFX["AURA_CELL"], t, 0.7 * CFX["AURA_CELL"], 95.0))
    return met & (gone < h), met & (gone < 0.42 * h - 0.5)


def _rim(saud, scale, px, H):
    """How near his own edge, from inside: the share of a disc of `px` figure px round the pixel that is not him, 0..0.5."""
    out = 0.0
    n = 24
    for m in range(n):
        a, r = R.TURN * m, math.sqrt((m + 0.5) / n)
        out = out + ~R._taps(saud, math.cos(a) * r * px * scale * H, math.sin(a) * r * px * scale * H)
    return out / n


def power(out, D, saud, aura):
    import numpy as np
    L, P = R._look(), R._colours()
    level = aura.get("level", 0.0)
    if level <= 0.0:
        return out
    H, W = D.shape
    inkc = np.array(_ink())
    out = out.copy()
    if aura["scale"] > 0.0:
        s = aura["scale"]
        pf = 1.0 / H / s
        w = _win(D.shape, aura["x"], aura["y"], s, *CFX["AURA_BOX"])
        if w:
            at, ax, ay = w
            selfc = R._self(saud)[at]
            ab = R._mask_of(D, aura["depth"] - R.FX["BEHIND_CM"], CFX["CUT_CM"])[at]
            hi = CFX["AURA_H"] * (0.35 + 0.65 * min(level, 1.0))
            n = CFX["AURA_TAPS"]
            tap = CFX["AURA_TAP_PX"] / 1080.0 / s
            # most of the box is out of every flame's reach: three lines down through the pixel say so
            gx, gy = _line(ax, ay)[:2]
            at_him = np.zeros(ax.shape, bool)
            for k in (0.0, -tap, tap):
                at_him |= _walk(saud, aura, ax - gy * k, ay + gx * k, gx, gy)[0]
            m, c = np.zeros(ax.shape), np.zeros(ax.shape)
            for k in range(n):
                a = 6.2831853 * (k + 0.5) / n
                r = tap * (1.0 if k % 2 == 0 else 0.45)
                f, g = _flame(saud, aura, ax[at_him] + math.cos(a) * r, ay[at_him] + math.sin(a) * r, hi)
                m[at_him] += f / n
                c[at_him] += g / n
            show = ab * (1.0 - selfc)
            o = out[at]
            o = _lay(o, P["system"], m * show)
            o = _lay(o, P["shadow"], c * show)
            o = _lay(o, inkc, np.clip(4.0 * m * (1.0 - m) * 1.25, 0.0, 1.0) * show)
            # his own edge, flat pink, inside his ink
            e = _rim(saud, s, CFX["AURA_RIM_PX"] * (0.6 + 0.4 * min(level, 1.0)), H)[at]
            o = _lay(o, P["shadow"], np.clip((e - 0.14) * 12.0, 0.0, 1.0) * np.clip((0.40 - e) * 12.0, 0.0, 1.0) * (selfc > 0.999) * ab)
            out[at] = o
    if aura.get("eye_scale", 0.0) > 0.0 and "eyes" in aura:
        s = aura["eye_scale"]
        pf = 1.0 / H / s
        grow = 0.6 + 0.4 * min(max(level, 0.0), 1.0)
        shown = R._mask_of(D, aura["eye_depth"] - L["EYE_BEHIND_CM"], R.FX["EYE_SOFT_CM"])
        for ex, ey in aura["eyes"]:
            w = _win(D.shape, ex, ey, s, 12.0, 12.0)
            if not w:
                continue
            at, vx, vy = w
            rows = [(math.cos(1.5707963 * i), math.sin(1.5707963 * i), CFX["EYE_L"] * grow * (1.0 if i % 2 == 0 else 0.5), CFX["EYE_W"] * grow, -0.35, 0.0, 0.0, 0.0, 0.0) for i in range(4)]
            d = _spikes(vx, vy, rows, 0.0)                      # (they burn however far off he is)
            o = _lay(out[at], P["system"], _cov(d - 0.45, pf) * shown[at])
            out[at] = _lay(o, _c("BLUSH"), _cov(d, pf) * shown[at])
    return out


def _squashed(vx, vy, sq, r):
    """(distance to a circle of radius r lying on the ground, how much toward us that side of it is, -1..1)."""
    import numpy as np
    y = vy / sq
    l = np.maximum(np.hypot(vx, y), 1e-3)
    return (l - r) * l / np.maximum(np.hypot(vx, y / sq), 1e-3), y / l


def system(out, D, saud, fx, fighter=None):
    import numpy as np
    import anime_look as AL
    L, P = R._look(), R._colours()
    fx = {**AL.SYS_IDLE, "trail_burn": 0.0, **fx}
    H, W = D.shape
    saud = np.zeros((H, W), bool) if saud is None else saud
    fighter = np.zeros((H, W), bool) if fighter is None else fighter
    inkc = np.array(_ink())
    out = out.copy()
    s = fx["scale"]
    if s > 0.0 and max(fx["pillar"], fx["burst"], fx["rank"]) >= 0.0:
        pf, ink = 1.0 / H / s, CFX["INK"] / 1080.0 / s
        sysb = R._mask_of(D, fx["depth"] - L["SYS_BEHIND_CM"], CFX["CUT_CM"])
        show = sysb * (1.0 - _kept(D, fighter, fx["depth"] + L["SYS_FIGHTER_BEHIND_CM"])) * (1.0 - _kept(D, saud, 1e9))
        age = fx["pillar"]
        if 0.0 <= age < L["SYS_PILLAR_S"]:
            up = min(age / L["SYS_PILLAR_UP_S"], 1.0)
            ph = L["SYS_PILLAR_H"] * (1.0 - (1.0 - up) ** 2) + 1e-3
            gone = min(max((L["SYS_PILLAR_S"] - age) / L["SYS_PILLAR_OUT_S"], 0.0), 1.0)
            pw = L["SYS_PILLAR_W"]
            w = _win(D.shape, fx["foot_x"], fx["foot_y"], s, *CFX["SHARD_BOX"])
            if w:
                at, vx, vy = w
                o, sh = out[at], show[at]
                # the ring on the ground...
                rg = 1.30 * pw * (0.45 + 0.55 * (1.0 - (1.0 - min(age / 0.5, 1.0)) ** 2))
                dd, to_us = _squashed(vx, vy, 0.28, rg)
                wd = 2.9 * gone * (0.60 + 0.40 * to_us)
                thin = sh * np.clip(2.0 * wd / pf - 1.0, 0.0, 1.0)
                # the shards of light standing up out of it; they go up, each into its own tip (thinned where they stood,
                # they were black sticks at the end, and then not there)
                d = np.full_like(vx, 1e6)
                for at_x, tall, lift, h2, wide_, y0 in _shards():
                    x0 = at_x * pw
                    hh = ph * tall * (lift + 0.06 * math.sin(6.2831853 * (3.2 * age + h2)))
                    ww = wide_ * gone
                    if ww <= pf:
                        continue
                    y = (y0 - vy - (1.0 - gone) * hh) / (hh * max(gone, 1e-3))
                    wide = ww * np.minimum(np.clip(y / 0.09, 0.0, 1.0), np.clip((1.0 - y) / 0.91, 1e-6, 1.0) ** 0.8)
                    across, past = (np.abs(vx - x0) - wide) * 0.95, np.maximum(-y, y - 1.0) * hh * gone * 0.45
                    # (round its point, not square over it: the dots stood in one block with a flat top)
                    d = np.minimum(d, np.minimum(np.maximum(across, past), 0.0) + np.hypot(np.maximum(across, 0.0), np.maximum(past, 0.0)))
                # ...drawn over their dots, which cut its line into dashes, and under the shards
                o = _lay(o, P["system"], _dots(D.shape, at, d, CFX["DOT_REACH"], CFX["DOT_R"] * gone) * sh)
                o = _lay(o, inkc, _cov(np.abs(dd) - wd - np.minimum(ink, wd), pf) * thin)
                o = _lay(o, P["system"], _cov(np.abs(dd) - wd, pf) * thin)
                o = _lay(o, _c("BLUSH"), _cov(np.abs(dd) - 0.38 * wd, pf) * thin)
                o = _paint(o, d, pf, ink * min(1.0, 3.0 * gone), inkc, ((0.0, P["system"]), (1.7, P["shadow"]), (4.0, _c("BLUSH"))), sh)
                # and chips of it going up
                for i, (at_x, h2, rate, size) in enumerate(_risers()):
                    t = age / L["SYS_PILLAR_S"] * rate + h2
                    t = t - math.floor(t)
                    cx, cy = at_x * pw, -L["SYS_PILLAR_H"] * 0.85 * t
                    ww = size * min(1.0, 6.0 * t) * min(1.0, 3.0 * (1.0 - t)) * min(1.0, 2.0 * gone) * min(1.0, 5.0 * up)
                    if ww < 0.1:
                        continue
                    o = _chip(o, vx, vy, pf, 0.7 * ink, (cx, cy), (0.0, -1.0), 6.0 * ww, ww, _c("BLUSH") if i % 2 else P["shadow"], sh, inkc)
                out[at] = o
        for r in (0, 1):
            age, life = (fx["burst"], L["SYS_BURST_S"]) if r == 0 else (fx["rank"], L["SYS_RANK_S"])
            if not 0.0 <= age < life:
                continue
            t = age / life
            e3 = 1.0 - (1.0 - t) ** 3
            rr = R._lerp(*(L["SYS_BURST_R"] if r == 0 else L["SYS_RANK_R"]), e3)
            rw = R._lerp(*(L["SYS_BURST_W"] if r == 0 else L["SYS_RANK_W"]), t) * (1.0 - t * t)
            hawk = r == 0 and fx["hawk"] > 0.5
            c1, c2 = (_c("ORANGE"), _c("YELLOW")) if hawk else (P["system"], _c("BLUSH"))
            far = (L["SYS_BURST_R"] if r == 0 else L["SYS_RANK_R"])[1] * 1.25 + 8.0
            w = _win(D.shape, fx["x"], fx["y"], s, far, far)
            if not w:
                continue
            at, vx, vy = w
            o, sh = out[at], show[at]
            for i, (ux, uy, out_, size) in enumerate(_ring_chips()[CFX["RING_CHIPS"] * r:CFX["RING_CHIPS"] * (r + 1)]):
                go, ww = rr * out_, size * min(1.0, 2.2 * (1.0 - t))
                o = _chip(o, vx, vy, pf, 0.7 * ink, (ux * go, uy * go), (ux, uy), 8.0 * ww, ww, c2 if i % 2 else c1, sh, inkc)
            out[at] = _ring(o, vx, vy, pf, ink, rr, 0.62 * rw, 0.1 + 0.4 * t, (c1, c2), sh, inkc)
        age = fx["burst"]
        if 0.0 <= age < L["SYS_RIM_S"]:
            w = _win(D.shape, fx["x"], fx["y"], s, *L["AURA_BOX"])
            if w:
                at, vx, vy = w
                hawk = fx["hawk"] > 0.5
                left = 1.0 - age / L["SYS_RIM_S"]
                e = _rim(saud, s, 2.4 * CFX["AURA_RIM_PX"] * left + 0.05, H)[at]
                out[at] = _lay(out[at], _c("YELLOW") if hawk else P["shadow"], np.clip((e - 0.14) * 12.0, 0.0, 1.0) * np.clip((0.40 - e) * 12.0, 0.0, 1.0) * (R._self(saud)[at] > 0.999) * sysb[at])
    age, s = fx["flash"], fx["flash_scale"]
    if 0.0 <= age < L["SYS_FLASH_S"] and s > 0.0:
        pf, ink = 1.0 / H / s, CFX["INK"] / 1080.0 / s
        gb = R._mask_of(D, fx["flash_depth"] - L["SYS_GATE_BEHIND_CM"], CFX["CUT_CM"])
        hold = L["SYS_FLASH_HOLD_S"]
        gk = age / hold if age < hold else 1.0 - (age - hold) / (L["SYS_FLASH_S"] - hold)
        gt = age / L["SYS_FLASH_S"]
        r0, r1 = L["SYS_FLASH_RING"]
        far = r1 + 1.2 * L["SYS_FLASH_RING_W"] + ink + pf
        w = _win(D.shape, fx["flash_x"], fx["flash_y"], s, far, far)
        if w:
            at, vx, vy = w
            o, sh = out[at], gb[at]
            rg = L["SYS_FLASH_PX"] * max(gk, 1e-3)
            d = _spikes(vx, vy, _star_rows(8, rg, CFX["GATE_W"] * rg, -0.35, -1.5707963, (0.0, 0.0), 0.0, 0.0, L["SYS_FLASH_SHORT"], 0.0, 0.0), pf)
            o = _lay(o, P["system"], _dots(D.shape, at, d, 1.4 * CFX["DOT_REACH"], CFX["DOT_R"] * min(1.0, 1.5 * gk)) * sh)
            o = _ring(o, vx, vy, pf, ink, r0 + (r1 - r0) * (1.0 - (1.0 - gt) ** 2), 1.2 * L["SYS_FLASH_RING_W"] * (1.0 - gt), 0.1 + 0.3 * gt, (P["system"], _c("BLUSH")), sh, inkc)
            out[at] = _paint(o, d, pf, ink, inkc, ((0.0, P["system"]), (0.045 * rg, P["shadow"]), (0.085 * rg, _c("BLUSH"))), sh)
    if fx["trail_burn"] <= 0.5:
        if fx["trail"] >= 0.0:
            out = R.system(out, D, saud, {**fx, "pillar": -1.0, "burst": -1.0, "rank": -1.0, "flash": -1.0}, fighter)
        return out
    age, s = fx["trail"], fx["trail_scale"]
    if 0.0 <= age < L["SYS_TRAIL_S"] and s > 0.0:
        pf, ink = 1.0 / H / s, CFX["INK_FIRE"] / 1080.0 / s
        pts = np.array([(x * W / H / s, y / s) for x, y in fx["trail_pts"]])
        lo, hi = pts.min(axis=0) - R.FX["TRAIL_BOUND"], pts.max(axis=0) + R.FX["TRAIL_BOUND"]
        x0, x1 = max(int(lo[0] * s * H), 0), min(int(hi[0] * s * H) + 1, W)
        y0, y1 = max(int(lo[1] * s * H), 0), min(int(hi[1] * s * H) + 1, H)
        if x0 < x1 and y0 < y1:
            at = (slice(y0, y1), slice(x0, x1))
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
            tx, ty = (xx + 0.5) / H / s, (yy + 0.5) / H / s
            keep = 1.0 - max(age - L["SYS_TRAIL_HOLD_S"], 0.0) / (L["SYS_TRAIL_S"] - L["SYS_TRAIL_HOLD_S"])
            q = R._curve(pts, R.FX["TRAIL_CUTS"])
            dist, along = np.full(tx.shape, 1e9), np.zeros(tx.shape)
            for (a, u0), (b, u1) in zip(q, q[1:]):
                g = b - a
                h = np.clip(((tx - a[0]) * g[0] + (ty - a[1]) * g[1]) / max(float(g @ g), 1e-6), 0.0, 1.0)
                d = np.hypot(tx - a[0] - g[0] * h, ty - a[1] - g[1] * h)
                near = d < dist
                dist, along = np.where(near, d, dist), np.where(near, u0 + (u1 - u0) * h, along)
            turn = -1.0 if (pts[2][0] - pts[0][0]) * (pts[5][1] - pts[2][1]) - (pts[2][1] - pts[0][1]) * (pts[5][0] - pts[2][0]) < 0.0 else 1.0
            # the nearest point of the smooth path itself, one step on from its cuts': the licks stand on it, and how fast
            # it runs past here says how steep their sides are (off the cuts their line was a smear)
            i = np.minimum(np.floor(along * 5.0), 4.0).astype(int)
            t = along * 5.0 - i
            p0, p1, p2, p3 = (pts[np.clip(i + k, 0, 5)] for k in (-1, 0, 1, 2))
            e1, e2, e3 = 0.5 * (p2 - p0), 0.5 * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3), 0.5 * (3.0 * p1 - p0 - 3.0 * p2 + p3)
            here = np.stack([tx, ty], axis=-1)
            dot = lambda a, b: (a * b).sum(axis=-1)
            for k in range(2):
                tt = t[..., None]
                off = p1 + ((e3 * tt + e2) * tt + e1) * tt - here
                run = (3.0 * tt * e3 + 2.0 * e2) * tt + e1
                rate = np.maximum(dot(run, run) + dot(off, 6.0 * tt * e3 + 2.0 * e2), 0.2 * dot(run, run))
                if k == 0:
                    t = np.clip(i + t + np.clip(-dot(off, run) / rate, -0.25, 0.25), 0.0, 5.0) - i
            along = (i + t) / 5.0
            o_ = -turn * np.where(run[..., 1] * off[..., 0] - run[..., 0] * off[..., 1] < 0.0, -1.0, 1.0) * np.hypot(off[..., 0], off[..., 1])
            fast = 0.2 * np.hypot(run[..., 0], run[..., 1]) / rate          # of the path, a figure px along it from here
            ks = np.clip(along / max(keep, 1e-6), 0.0, 1.0)
            live = along < keep
            g = math.log(0.5) / math.log(R.FX["SWOOSH_PEAK"])
            belly = np.maximum(np.sin(3.14159265 * np.maximum(ks, 1e-6) ** g), 0.0) ** 0.8
            thin = 0.35 + 0.65 * keep
            ww = 1.25 * R.FX["SWOOSH_W"] * thin * belly * live
            # the licks on its outer edge, leaning back to the tail
            th = CFX["TOOTH"] * ww
            deep = np.maximum(th + 0.5 * ww, 1e-3)
            out_ = (o_ - 0.5 * ww) / deep
            u = along * CFX["TEETH"] - 2.2 * age * CFX["TEETH"] - 0.5 * CFX["TOOTH_LEAN"] * np.clip(out_, 0.0, 1.0)
            c = np.floor(u)
            f = u - c
            v = np.sin(c * 12.9898 + 7.0 * 37.719) * 43758.5453
            v = v - np.floor(v)
            tall = th * (0.55 + 0.45 * v)
            tent = np.maximum(1.0 - np.abs(2.0 * f - 1.0), 1e-6)
            rise = np.where(f < 0.5, 2.3, -2.3) * tall * tent ** 0.15
            slope = np.hypot(1.0 + np.where((out_ > 0.0) & (out_ < 1.0), 0.5 * CFX["TOOTH_LEAN"] / deep, 0.0) * rise, rise * CFX["TEETH"] * fast)
            d = np.maximum((o_ - ww * 0.55 - tall * tent ** 1.15) / np.maximum(slope, 0.35), -o_ - 0.55 * ww)
            d = np.where(live, d, 1e3)
            far = np.hypot(tx - q[0][0][0], ty - q[0][0][1])
            d = np.maximum(d, 0.45 * (1.0 - far))
            show = R._mask_of(D, fx["trail_depth"] - R.FX["BEHIND_CM"], CFX["CUT_CM"])[at] * (1.0 - _kept(D, fighter, 1e9)[at])
            # (the dots die out toward the tail: cut where the path ends, they stopped on a straight line)
            o = _lay(out[at], _c("ORANGE"), _dots(D.shape, at, d, 0.7 * CFX["DOT_REACH"], CFX["DOT_R"] * 0.9 * keep * np.clip(5.0 * (1.0 - ks), 0.0, 1.0)) * show * live)
            out[at] = _paint(o, d, pf, ink, inkc, ((0.0, _c("RED")), (1.0, _c("ORANGE")), (2.5, _c("YELLOW")), (4.3, _c("CREAM"))), show)
    return out


def edges(out, wound=0.0, quest=-1.0):
    """The wound and a quest done: the comic's own flat ones, as the anime look has always drawn them."""
    import anime_look as AL
    if wound > 0.0:
        out = AL.wound_step(out, wound)
    return AL.quest_step(out, quest) if quest >= 0.0 else out


def effects(S, D, sh=None, fist=None, burn=None, saud=None, aura=None, sysfx=None, fighter=None, wound=0.0, quest=-1.0):
    """Every effect over picture `S`, in the shader's own order. It takes what real_fx.effects() takes: `D` the depth, in
    cm; `saud`, `fighter` the pixels that are him, and that are anyone; the rest what the game tells each effect."""
    import numpy as np
    out = S
    if fist or burn:
        out = fire(out, D, fist, burn, saud, fighter)
    his = np.zeros(D.shape, bool) if saud is None else saud
    if aura:
        out = power(out, D, his, aura)
    if sysfx:
        out = system(out, D, his, sysfx, fighter)
    if sh:
        out = shock(out, D, sh, aura.get("level", 0.0) if aura else 0.0, fighter)
    return edges(out, wound, quest) if wound > 0.0 or quest >= 0.0 else out


# ------------------------------------------------------------------ checks
SAY = False                                # --say: what each check measured


def _say(rule, text):
    if SAY:
        print("   %-8s %s" % (rule, text), flush=True)


def _place(H=540, W=440, s=0.0040, low=False):
    """A test picture: a wall 14 m off, the ground running toward the camera (`low`: the lowest the camera goes), and on it
    the man hit, the contact at his jaw."""
    import numpy as np
    from types import SimpleNamespace
    p = SimpleNamespace(H=H, W=W, s=s, depth=568.0)
    p.x, p.y = R._grid((H, W), 0.5, 0.40, s)
    h0, k = (63.3, 35938.0) if low else (112.7, 64355.0)          # (measured on the Blender scenes' own depth)
    p.wall = np.full((H, W), 1400.0)
    p.ground = np.minimum(1400.0, k / np.maximum(h0 + p.y - 115.0, 20.0))
    p.man = ((np.hypot(p.x - 3.0, p.y + 4.0) < 9.0) | (np.abs(p.x - 4.0) < 13.0) & (p.y > 4.0) & (p.y < 62.0)
             | (np.abs(np.abs(p.x - 4.0) - 8.0) < 4.5) & (p.y >= 62.0) & (p.y < 115.0))
    return p


def _shown(p):
    """Each effect by name: (a moment it shows well, what effects() takes for it at any moment, how long it lasts)."""
    s, d = p.s, p.depth
    sh = dict(x=0.5, y=0.40, depth=d, scale=s, foot=(0.5, 0.40 + 115.0 * s), dir=(1.0, 0.0), seed=4.0, ember=0.0)
    burn = dict(x=0.5, y=0.40, depth=d, scale=s, seed=3.0, dir=(1.0, 0.0))
    at = dict(x=0.5, y=0.40 + 57.0 * s, foot_x=0.5, foot_y=0.40 + 115.0 * s, depth=d, scale=s)
    gate = dict(flash_x=0.5, flash_y=0.40, flash_depth=900.0, flash_scale=s)
    eye, a = 0.40 - 5.0 * s, s * p.H / p.W
    bend = tuple((0.5 - 10.0 * i * a, 0.40 - 2.5 * i * (4 - i) * s) for i in range(6))
    L, F = R._look(), R.FX
    hit = lambda tier: (lambda t: dict(sh=dict(sh, tier=tier, age=t)), F["LIFE"][tier - 1])
    sysfx = lambda key, life, **k: (lambda t: dict(sysfx=dict(k, **{key: t})), life)
    return {
        "light": (0.03, *hit(1)), "heavy": (0.05, *hit(2)), "super": (0.07, *hit(3)), "stop": (0.02, *hit(4)), "parry": (0.04, *hit(5)), "dust": (0.34, *hit(3)),
        "fist": (0.4, lambda t: dict(fist=dict(heat=1.25, x=0.5, y=0.40, dir=(0.96, -0.28), depth=d, scale=s, time=t)), None),
        "fire": (0.09, lambda t: dict(burn=dict(burn, age=t)), F["BURN_S"]), "blast": (0.09, lambda t: dict(burn=dict(burn, age=t, rage=1.0)), F["BURN_S"]),
        "rage": (0.4, lambda t: dict(aura=dict(level=1.0, x=0.5, y=0.40 + 57.0 * s, depth=d, scale=s, time=t, eyes=((0.5 + 0.5 * a, eye), (0.5 + 5.5 * a, eye)), eye_depth=d, eye_scale=s)), None),
        "level": (0.40, *sysfx("pillar", L["SYS_PILLAR_S"], **at)), "skill": (0.15, *sysfx("burst", L["SYS_RIM_S"], **at)), "hawk": (0.15, *sysfx("burst", L["SYS_RIM_S"], hawk=1.0, **at)),
        "rank": (0.30, *sysfx("rank", L["SYS_RANK_S"], **at)), "gate": (0.10, *sysfx("flash", L["SYS_FLASH_S"], **gate)),
        "trail": (0.10, *sysfx("trail", L["SYS_TRAIL_S"], trail_pts=bend, trail_depth=d, trail_scale=s, trail_burn=1.0)),
    }


HIS = ("rage", "level", "skill", "hawk", "rank")          # what is laid round Saud himself


def _paint_of(args, D, men=None, saud=None, dots=True):
    """(how much of each pixel an effect covers, its own colour there): what it draws on black, against on white."""
    import numpy as np
    keep = CFX["DOT_R"]
    try:
        CFX["DOT_R"] = keep if dots else 0.0
        a, b = (effects(np.full(D.shape + (3,), v), D, saud=saud, fighter=men, **args) for v in (0.0, 1.0))
    finally:
        CFX["DOT_R"] = keep
    c = np.clip(1.0 - (b - a).mean(axis=2), 0.0, 1.0)
    return c, a / np.maximum(c, 1e-6)[..., None]


def _wide(m, n=1):
    """A mask grown by n px."""
    for _ in range(n):
        m = m | R._shift(m, 1, 0) | R._shift(m, -1, 0)
        m = m | R._shift(m, 0, 1) | R._shift(m, 0, -1)
    return m


def _is(col, *cols):
    """Where a colour is one of these."""
    import numpy as np
    return np.min([np.abs(col - np.array(c)).max(axis=2) for c in cols], axis=0) < 0.02


def rule_flat(names):
    """Flat colours with hard edges, each shape in an ink line of an even width: nothing half there, no glow."""
    P = R._colours()
    flat = [_c(k) for k in COLOURS] + [P["system"], P["shadow"], _ink()]
    for n in names:
        big = n in ("heavy", "dust", "level", "gate", "fire")
        p = _place(1080, 880 if n == "rage" else 640 if big or n in HIS else 440, 0.0024 if big else 0.0036)
        t, of, _ = _shown(p)[n]
        him = p.man if n in HIS else None
        D = (p.ground if n in HIS or n == "dust" else p.wall) + 0.0
        if him is not None:
            D[him] = p.depth
        c, col = _paint_of(of(t), D, him, him, dots=False)
        bare, solid = c < 0.02, (c > 0.98) & _is(col, *flat)
        ink = solid & _is(col, _ink())
        off = True if him is None else ~him                     # (the light on his own edge has no line: it is light)
        edge = solid & _wide(ink | bare, 2) & off
        soft = (~bare & ~_wide(bare | solid, 2)).sum() / max((~bare).sum(), 1)
        naked = (solid & ~ink & _wide(bare, 1) & off).sum() / max(edge.sum(), 1)
        fat = (~_wide(~ink, 2)).sum() / max(ink.sum(), 1)
        _say("flat", "%-6s half there %.4f  no line %.4f  line over 4 px %.4f  of %d px of ink" % (n, soft, naked, fat, ink.sum()))
        assert soft < 0.01, "%s: %.1f %% of it is neither clear nor one of the comic's flat colours" % (n, 100 * soft)
        assert naked < 0.06, "%s: %.0f %% of its edge has no ink line" % (n, 100 * naked)
        assert fat < 0.01, "%s: its ink line is over 4 px wide" % n


def rule_ends(names):
    """No part of an effect blinks off: each has shrunk to nothing by its own end, its ink line with it."""
    import numpy as np
    p = _place(s=0.0030)
    L, rows, parts = R._look(), _shown(p), []
    for i, n in enumerate(("light", "heavy", "super", "stop", "parry")):
        parts += [(n, CFX[k][i]) for k in ("STAR_END", "SNAP_S", "BACK_END") if k != "BACK_END" or CFX["BACK_N"][i]] + [(n, R.FX["LIFE"][i])]
    parts += [("fire", R.FX["BURN_S"]), ("blast", R.FX["BURN_S"]), ("level", L["SYS_PILLAR_S"]), ("skill", L["SYS_BURST_S"]), ("hawk", L["SYS_BURST_S"]), ("skill", L["SYS_RIM_S"]),
              ("rank", L["SYS_RANK_S"]), ("gate", L["SYS_FLASH_S"]), ("trail", L["SYS_TRAIL_S"])]
    for n, end in parts:
        if n not in names:
            continue
        _, of, life = rows[n]
        him = p.man if n in HIS else None
        D = np.where(p.man, p.depth, p.ground)
        # (what is left of the rest of it is still drawing in: only what goes beyond that has blinked off)
        was, a, b = (_paint_of(of(t), D, p.man, him, dots=False)[0].sum() for t in (end - 0.006, end - 0.002, end + 0.002))
        gone = a - b - max(was - a, 0.0)
        _say("ends", "%-6s at %.2f: %.0f px gone at once of %.0f" % (n, end, gone, a))
        assert gone < 25.0, "%s: %.0f px of it blink off at %.2f s" % (n, gone, end)
        assert end < life or b == 0.0, "%s: drawn past its life" % n


def rule_nearer(names=("heavy", "parry", "fist", "fire", "blast", "trail", "rage", "level", "rank", "gate", "dust")):
    """What stands nearer than an effect hides it; the two men's own arms, up to 46 cm nearer than a blow, do not; and the
    ground his dust rolls over never cuts it, from the lowest camera either."""
    import numpy as np
    p = _place()
    rows = _shown(p)
    inside = ~_wide(~p.man, 2)
    hides = {"heavy": 60.0, "parry": 60.0, "fist": 6.0, "level": 95.0, "rank": 95.0, "gate": 155.0}
    for n in names:
        t, of, _ = rows[n]
        if n == "dust":
            p = _place(s=0.0030, low=True)
            a, b = (effects(np.full(p.man.shape + (3,), 0.5), D, **_shown(p)[n][1](t)) for D in (p.wall, p.ground))
            _say("nearer", "dust   %.4f changed by the ground" % np.abs(a - b).max())
            assert np.abs(a - b).max() < 0.004, "dust: the ground in front of him cuts it"
            continue
        near, d = hides.get(n, 45.0), 900.0 if n == "gate" else p.depth
        # (not one of the fighters: a cart, a post)
        c = _paint_of(of(t), np.where(p.man, d - near, p.wall), None, np.roll(p.man, 30, axis=1) if n == "rage" else None)[0]
        _say("nearer", "%-6s %.4f over what stands %d cm nearer" % (n, c[inside].mean(), near))
        assert c[inside].max() < 0.01, "%s: seen through what stands %d cm nearer" % (n, near)
        if n in ("heavy", "parry"):
            a, b = (effects(np.full(p.man.shape + (3,), 0.5), np.where(p.man, p.depth - g, p.wall), fighter=p.man, **of(t)) for g in (0.0, 46.0))
            _say("nearer", "%-6s %.4f changed by an arm 46 cm nearer" % (n, np.abs(a - b).max()))
            assert np.abs(a - b).max() < 0.004, "%s: a man's own arm cuts it" % n


def rule_men(names=("fist", "fire", "blast", "trail", "level", "skill", "rank", "rage", "light", "heavy", "super", "stop", "parry")):
    """No fire, flame or ring lies over a man; a blow's star is off the face it struck before half the blow is over."""
    import numpy as np
    p = _place()
    D = np.where(p.man, p.depth, p.wall)
    face = np.hypot(p.x - 3.0, p.y + 4.0) < 9.0
    for n in names:
        t, of, life = _shown(p)[n]
        if n in ("light", "heavy", "super", "stop", "parry"):
            first, later = (_paint_of(of(a), D, p.man)[0] for a in (t, 0.55 * life))
            _say("men", "%-6s over the face %.3f, then %.3f, and the man %.3f" % (n, first[face].mean(), later[face].mean(), later[p.man].mean()))
            assert later[face].mean() < 0.08 and later[p.man].mean() < 0.04, "%s: still over the man it struck halfway through" % n
            continue
        him = p.man if n in HIS else None
        # (the light on his own edge, and his eyes, are his)
        body = ~_wide(~p.man, 5 if n in HIS else 1) & (np.hypot(p.x - 3.0, p.y + 5.0) > (10.0 if n == "rage" else 0.0))
        for a in (t,) if life is None else (t, 0.5 * life):
            c = _paint_of(of(a), D, p.man, him)[0]
            _say("men", "%-6s at %.2f: %.4f over him, most %.3f, of %d" % (n, a, c[body].mean(), c[body].max(), c.sum()))
            assert c[body].mean() < 0.002, "%s: over a man" % n


def rule_colours():
    """A blow is fire or bone, never pink, except out of his rage; the System's rings are his pink, HAWK FIST's orange."""
    import numpy as np
    p = _place(s=0.0030)
    D = np.where(p.man, p.depth, p.ground)
    of = {n: f(t) for n, (t, f, _) in _shown(p).items()}
    of["smoke"] = _shown(p)["fire"][1](0.30)
    of["ash"] = _shown(p)["blast"][1](0.30)
    of["rage hit"] = dict(sh=dict(of["super"]["sh"], age=0.16), aura=dict(of["rage"]["aura"], scale=0.0, eye_scale=0.0))
    share = {}
    for n in of:
        him = p.man if n in HIS else None
        c, col = _paint_of(of[n], D, p.man, him)
        m = (c > 0.98) & ~_is(col, _ink())
        r, g, b = (col[..., i][m] for i in range(3))
        share[n] = tuple(float(v.mean()) for v in ((b > g + 0.03) & (r - g > 0.2), (r > b + 0.35) & (g > b), (np.abs(r - b) < 0.16) & (r - g < 0.1)))
        _say("colours", "%-8s pink %.2f  fire %.2f  pale or grey %.2f" % ((n,) + share[n]))
    for n in ("light", "heavy", "super", "stop", "parry", "dust", "fist", "fire", "smoke", "hawk", "trail"):
        assert share[n][0] == 0.0, "%s: pink" % n
    for n in ("light", "heavy", "super", "fist", "fire", "hawk", "trail"):
        assert share[n][1] > 0.3 and share[n][1] + share[n][2] > 0.85, "%s: not the colour of fire" % n
    for n in ("stop", "parry"):
        assert share[n][2] > 0.95, "%s: a blow that did not land looks like one that did" % n
    for n in ("blast", "ash", "rage", "level", "skill", "rank", "gate"):
        assert share[n][1] == 0.0 and share[n][0] > 0.3, "%s: not his power's pink" % n
    assert share["rage hit"][0] > 0.0, "the finisher's own chips are not his rage's"


def rule_whole(names=None):
    """No effect is cut off in a line where the box it is drawn in ends."""
    import numpy as np
    p = _place(s=0.0024)
    rows = _shown(p)
    win, bound = _win, R.FX["TRAIL_BOUND"]
    moments = [(n, t) for n, (t, _, _) in rows.items()] + [("super", 0.20), ("super", 0.55), ("fire", 0.28), ("fire", 0.42), ("level", 0.9), ("rank", 0.7), ("skill", 0.45), ("gate", 0.3), ("fist", 1.1), ("rage", 1.3), ("trail", 0.25)]
    for n, t in moments:
        if names and n not in names:
            continue
        him = p.man if n in HIS else None
        D = np.where(p.man, p.depth, p.ground)
        got = []
        for wide in (1.0, 1.5):
            try:
                globals()["_win"] = lambda shape, x, y, s, rx, ry, oy=0.0: win(shape, x, y, s, rx * wide, ry * wide, oy)
                R.FX["TRAIL_BOUND"] = bound * wide
                got.append(effects(np.full(p.man.shape + (3,), 0.5), D, saud=him, fighter=p.man, **rows[n][1](t)))
            finally:
                globals()["_win"], R.FX["TRAIL_BOUND"] = win, bound
        d = np.abs(got[0] - got[1]).max(axis=2)
        _say("whole", "%-6s at %.2f: %.4f, %d px" % (n, t, d.max(), (d > 0.004).sum()))
        assert d.max() < 0.004, "%s at %.2f s: cut off by its box, %d px of it" % (n, t, (d > 0.004).sum())


def rule_dots():
    """Round dots with hard edges, smaller the further out, gone before they end on a line: at their reach, and at a
    burning trail's tail."""
    import numpy as np
    H, W = 1080, 400
    at = (slice(0, H), slice(0, W))
    d = np.broadcast_to(np.arange(H)[:, None] / H * 1.5 * CFX["DOT_REACH"], (H, W))
    c = _dots((H, W), at, d, CFX["DOT_REACH"], CFX["DOT_R"])
    rows = [c[int(a * H / 1.5):int(b * H / 1.5)].mean() for a, b in ((0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 0.97))]
    soft = ((c > 0.1) & (c < 0.9)).sum() / (c > 0.5).sum()
    _say("dots", "cover by reach %s, past it %.4f, half there %.2f" % (" ".join("%.2f" % r for r in rows), c[int(H / 1.5):].max(), soft))
    assert all(a > b + 0.02 for a, b in zip(rows, rows[1:])) and rows[-1] < 0.12, "the dots do not shrink on the way out"
    assert c[int(H / 1.5):].max() == 0.0, "dots past their reach"
    assert soft < 0.35, "the dots are smudges"
    p = _place(1080, 440)
    a = p.s * p.H / p.W
    pts = tuple((0.5 + (40.0 - 16.0 * i) * a, 0.40) for i in range(6))
    hold, life = R._look()["SYS_TRAIL_HOLD_S"], R._look()["SYS_TRAIL_S"]
    for t in (0.10, 0.25):
        f = dict(sysfx=dict(_shown(p)["trail"][1](t)["sysfx"], trail_pts=pts))
        dots = _paint_of(f, p.wall)[0] - _paint_of(f, p.wall, dots=False)[0]
        along = (40.0 - p.x) / 80.0 / (1.0 - max(t - hold, 0.0) / (life - hold))
        tail, body = (float(dots[(along > lo) & (along < hi) & (np.abs(p.y) < 20.0)].mean()) for lo, hi in ((0.95, 1.0), (0.3, 0.7)))
        _say("dots", "trail at %.2f: %.3f over its middle, %.3f at its tail" % (t, body, tail))
        assert body > 0.02, "a burning trail has no dots"
        assert tail < 0.15 * body, "a burning trail's dots end on a line"


def rule_rage():
    """Every flame of his rage stands on him: no piece of it hangs loose, and it is a whole flame at any moment."""
    import numpy as np
    p = _place(700, 400)
    D = np.where(p.man, p.depth, p.wall)
    for level, t in ((0.55, 0.2), (1.0, 0.0), (1.0, 0.43), (1.0, 7.9)):
        args = dict(aura=dict(_shown(p)["rage"][1](t)["aura"], level=level, eye_scale=0.0))
        flame = (_paint_of(args, D, p.man, p.man)[0] > 0.3) & ~p.man
        on = _wide(p.man, 3)
        for _ in range(140):
            more = on | _wide(on, 1) & flame
            if (more == on).all():
                break
            on = more
        loose, high = (flame & ~on).sum() / max(flame.sum(), 1), -p.y[flame].min() - 13.0
        _say("rage", "level %.2f at %.2f: %.4f loose of %d, %.0f px over his head" % (level, t, loose, flame.sum(), high))
        assert loose < 0.005, "his rage: %.1f %% of it hangs loose of him" % (100 * loose)
        assert flame.sum() > (0.10 if level < 1.0 else 0.2) * p.man.sum() and high > 5.0, "his rage is hardly there"


def rule_switch():
    """Both halves draw these in the comic, and the realistic ones with it off."""
    import numpy as np
    import anime_look as AL
    p = _place()
    args = _shown(p)["heavy"][1](0.05)
    S = np.full(p.man.shape + (3,), 0.5)
    mine, theirs = effects(S, p.wall, **args), R.shock(R.air(S, p.wall, args["sh"]), p.wall, args["sh"])
    AL.LOOK["COMIC_FX"], was = 0.0, AL.LOOK["COMIC_FX"]
    try:
        off, code_off = R.effects(S, p.wall, **args), AL.hlsl_frame()
    finally:
        AL.LOOK["COMIC_FX"] = was
    on, code_on = R.effects(S, p.wall, **args), AL.hlsl_frame()
    assert np.array_equal(on, mine), "the comic is on and real_fx.effects() does not draw its effects"
    assert np.array_equal(off, theirs), "the comic is off and its effects are drawn"
    assert hlsl_shock().strip() in code_on and R.hlsl_shock().strip() not in code_on, "the comic is on and the shader does not draw its effects"
    assert R.hlsl_shock().strip() in code_off and hlsl_shock().strip() not in code_off, "the comic is off and the shader draws its effects"


def rule_hlsl():
    """(For --bite: check_hlsl() on a few of its pictures.)"""
    R.check_hlsl(list(_moments())[:5])


JOBS = (("flat", ("heavy", "dust", "fire")), ("flat", ("level", "gate", "parry", "fist")), ("flat", ("rage", "hawk", "trail")),
        ("ends", ("light", "heavy", "super")), ("ends", ("stop", "parry", "fire", "blast", "level", "skill", "hawk", "rank", "gate", "trail")),
        ("whole",), ("colours",), ("men",), ("nearer",), ("rage",), ("dots",), ("switch",))


def _rule(job):
    globals()["rule_" + job[0]](*job[1:])


def _in_comic(of, jobs):
    """`of` each of these in the comic, three side by side; the style the header asks for put back."""
    import multiprocessing
    import anime_look as AL
    on = AL._ON
    AL.apply_style(True)
    try:
        with multiprocessing.get_context("fork").Pool(3) as pool:
            return pool.map(of, jobs, 1)
    finally:
        AL.apply_style(on)


def check():
    """Every rule above."""
    _in_comic(_rule, JOBS)


def _bites():
    """Each check broken once: the rule that has to notice, what it has to say, and what is put in the wrong (where it is
    kept, and the wrong of it)."""
    import numpy as np
    import anime_look as AL
    me, theirs = globals(), vars(R)
    ring, dots, him, events = _ring, _dots, _him, system
    return {
        "soft_shapes": (("flat", ("heavy",)), "neither clear nor", me, {"_cov": lambda d, pf: np.clip(0.5 - d / (9.0 * pf), 0.0, 1.0)}),
        "no_ink": (("flat", ("heavy",)), "has no ink line", CFX, {"INK": 0.0, "INK_CHIP": 0.0}),
        "heavy_ink": (("flat", ("heavy",)), "over 4 px wide", CFX, {"INK": 8.0}),
        "ring_blinks_off": (("ends", ("heavy",)), "blink off", me, {"_ring": lambda o, vx, vy, pf, ink, rr, hw, *k: ring(o, vx, vy, pf, ink, rr, max(hw, 0.8), *k)}),
        "through_men": (("nearer", ("heavy",)), "seen through", theirs, {"_mask_of": lambda D, thr, soft: np.ones(D.shape)}),
        "cut_by_arms": (("nearer", ("heavy",)), "own arm cuts it", CFX, {"NEAR_CM": 20.0}),
        "cut_by_ground": (("nearer", ("dust",)), "the ground in front", CFX, {"DUST_NEAR_CM": 60.0}),
        "fire_on_men": (("men", ("fire",)), "over a man", me, {"_kept": lambda D, fighter, thr: np.zeros(D.shape)}),
        "star_stays": (("men", ("heavy",)), "still over the man", CFX, {"STAR_HOLD": (0.20, 0.35, 0.60, 0.20, 0.33), "STAR_END": (0.24, 0.41, 0.74, 0.23, 0.39)}),
        "pink_hits": (("colours",), ": pink", CFX, {"ORANGE": (1.00, 0.18, 0.57)}),
        "pink_hawk": (("colours",), "hawk: pink", me, {"system": lambda out, D, saud, fx, fighter=None: events(out, D, saud, dict(fx, hawk=0.0), fighter)}),
        "golden_guard": (("colours",), "did not land", CFX, {"BONE": CFX["YELLOW"]}),
        "small_box": (("whole", ("fire",)), "cut off by its box", CFX, {"BURN_BOX": (70.0, 70.0, -38.0)}),
        "endless_dots": (("dots",), "do not shrink", me, {"_dots": lambda shape, at, d, reach, size: dots(shape, at, 0.0 * d, reach, size)}),
        "dots_on_a_line": (("dots",), "end on a line", me, {"_dots": lambda shape, at, d, reach, size: dots(shape, at, d, reach, np.max(size))}),
        "left_behind": (("rage",), "hangs loose", me, {"_him": lambda saud, cx, *k: him(saud, cx + 0.33, *k)}),
        "realistic_left": (("switch",), "does not draw its effects", AL.LOOK, {"COMIC_FX": 0.0}),
        "shader_apart": (("hlsl",), "its mirror part", me, {"_cv": lambda d, pf: "saturate(0.2 - (%s) / %s)" % (d, pf)}),
    }


def _bite(name):
    """One of them: (its name, was it noticed by the right rule, what the rule said)."""
    job, words, where, wrong = _bites()[name]
    keep = {k: where[k] for k in wrong}
    where.update(wrong)
    try:
        _rule(job)
        return name, False, "nothing noticed it"
    except AssertionError as err:
        return name, words in str(err), str(err)
    finally:
        where.update(keep)


# --------------------------------------------------- the shader, run as C++
def _moments(s=0.0070):
    """More for real_fx.check_hlsl() to hold the shader and its mirror to than its own twenty: every kind of blow through
    its life, every event early and late, and all of them at once, at random."""
    import numpy as np
    hit = dict(x=0.60, y=0.40, depth=615.0, scale=s, foot=(0.66, 0.80), ember=0.0)
    fist = dict(heat=1.0, x=0.50, y=0.38, dir=(0.96, -0.28), depth=604.0, scale=s, time=0.0)
    burn = dict(x=0.60, y=0.40, depth=615.0, scale=s, dir=(1.0, 0.0))
    rage = dict(level=1.0, x=0.42, y=0.52, depth=600.0, scale=s, time=0.0, eyes=((0.41, 0.33), (0.43, 0.33)), eye_depth=602.0, eye_scale=s)
    at = dict(x=0.42, y=0.52, foot_x=0.42, foot_y=0.79, depth=600.0, scale=s)
    gate = dict(flash_x=0.5, flash_y=0.4, flash_depth=900.0, flash_scale=s)
    bend = ((0.60, 0.40), (0.56, 0.55), (0.48, 0.66), (0.40, 0.70), (0.33, 0.68), (0.30, 0.60))
    trail = lambda age, pts=bend, **k: dict(dict(trail=age, trail_pts=pts, trail_depth=605.0, trail_scale=s, trail_burn=1.0), **k)
    other = tuple((1.0 - x, y) for x, y in bend)
    for tier, life in enumerate(R.FX["LIFE"], 1):
        for share, way in ((0.04, (-1.0, 0.0)), (0.30, (0.0, 0.0)), (0.55, (0.3, -0.8)), (0.93, (1.0, 0.0))):
            yield dict(sh=dict(hit, tier=tier, age=share * life, dir=way, seed=tier + 7.0 * share))
    for age in (0.03, 0.40):
        yield dict(sh=dict(hit, tier=3, age=age, dir=(0.9, -0.3), seed=2.0, ember=1.0))
        yield dict(sh=dict(hit, tier=3, age=age, dir=(0.9, -0.3), seed=2.0), aura=dict(rage, level=0.55, time=3.1))
    for heat, t, way in ((0.35, 0.9, (-1.0, 0.1)), (1.0, 5.3, (0.0, 1.0)), (1.25, 12.7, (0.1, -1.0))):
        yield dict(fist=dict(fist, heat=heat, time=t, dir=way))
    for age, red, way in ((0.02, 0.0, (-0.8, 0.4)), (0.26, 0.0, (1.0, 0.0)), (0.46, 0.0, (0.4, 0.1)), (0.04, 1.0, (1.0, 0.0)), (0.30, 1.0, (0.0, -1.0))):
        yield dict(burn=dict(burn, age=age, seed=11.0 * age + 1.0, dir=way, rage=red))
    for level, t in ((0.15, 0.3), (0.55, 2.6), (1.0, 31.4)):
        yield dict(aura=dict(rage, level=level, time=t))
    for age in (0.04, 0.24, 0.97, 1.16):
        yield dict(sysfx=dict(at, pillar=age))
    for a, h, b in ((0.03, 0.0, -1.0), (0.44, 1.0, 0.04), (0.56, 0.0, 0.82), (0.16, 0.0, -1.0)):
        yield dict(sysfx=dict(at, burst=a, hawk=h, rank=b))
    for age, deep in ((0.02, 900.0), (0.07, 640.0), (0.40, 1600.0)):
        yield dict(sysfx=dict(gate, flash=age, flash_depth=deep))
    for age, pts in ((0.01, bend), (0.16, other), (0.24, other), (0.33, bend), (0.06, tuple((0.62 - 0.05 * i, 0.45) for i in range(6)))):
        yield dict(sysfx=trail(age, pts))
    rng = np.random.default_rng(20270102)
    for k in range(10):
        r = lambda a, b: float(rng.uniform(a, b))
        way = lambda: (lambda a, l: (l * math.cos(a), l * math.sin(a)))(r(-3.14, 3.14), r(0.0, 1.0))
        p = (r(0.3, 0.8), r(0.3, 0.6))
        size = s * r(0.6, 1.3)
        tier = int(rng.integers(1, 6))
        blow = dict(hit, tier=tier, age=r(0.0, 1.0) * R.FX["LIFE"][tier - 1], dir=way(), seed=r(0.0, 9.0), x=p[0], y=p[1], scale=size, ember=float(k % 3 == 1), depth=r(560.0, 760.0))
        walk = [(r(0.2, 0.8), r(0.2, 0.8))]
        for i in range(5):
            walk.append((walk[-1][0] + r(-0.1, 0.1), walk[-1][1] + r(-0.1, 0.1)))
        yield dict(sh=blow, fist=dict(fist, heat=r(0.1, 1.25), time=r(0.0, 60.0), dir=way(), x=r(0.3, 0.7), y=r(0.3, 0.6)),
                   burn=dict(burn, age=r(0.0, 0.48), seed=r(0.0, 9.0), dir=way(), x=p[0], y=p[1], scale=size, rage=float(k % 2)),
                   aura=dict(rage, level=r(0.0, 1.0), time=r(0.0, 60.0)),
                   sysfx=dict(at, **gate, **trail(r(0.0, 0.36), tuple(walk), trail_burn=float(k % 4 > 0)), pillar=r(-0.5, 1.2), burst=r(-0.3, 0.6), hawk=float(k % 2), rank=r(-0.5, 0.9), flash=r(-0.3, 0.45)),
                   wound=r(0.0, 1.0), quest=r(-0.5, 0.8))


def _large(s=0.0034):
    """A few at 1080 lines, as the game draws them: how far the ink round a man keeps the fire off him is nothing at 240."""
    hit = dict(x=0.60, y=0.40, depth=615.0, scale=s, foot=(0.66, 0.66), dir=(1.0, 0.0), seed=4.0, ember=0.0)
    burn = dict(x=0.60, y=0.40, depth=615.0, scale=s, dir=(1.0, 0.0), seed=3.0)
    bend = ((0.60, 0.40), (0.56, 0.48), (0.50, 0.55), (0.42, 0.58), (0.33, 0.57), (0.28, 0.52))
    yield dict(sh=dict(hit, tier=2, age=0.05))
    yield dict(sh=dict(hit, tier=3, age=0.11, ember=1.0), burn=dict(burn, age=0.09), fist=dict(heat=1.25, x=0.50, y=0.38, dir=(0.96, -0.28), depth=604.0, scale=s, time=0.8),
               sysfx=dict(trail=0.11, trail_pts=bend, trail_depth=605.0, trail_scale=s, trail_burn=1.0))
    yield dict(aura=dict(level=1.0, x=0.42, y=0.52, depth=600.0, scale=s, time=0.7, eyes=((0.41, 0.33), (0.43, 0.33)), eye_depth=602.0, eye_scale=s),
               sysfx=dict(x=0.42, y=0.52, foot_x=0.42, foot_y=0.79, depth=600.0, scale=s, pillar=0.45, burst=0.18, rank=0.25))


def _same(k):
    """One lot of check_hlsl()'s pictures: how many, and the worst pixel's difference."""
    rows = list(_moments())
    return R.check_hlsl(list(_large()), 480, 1080) if k == 2 else R.check_hlsl(rows[k::2])


def check_hlsl():
    """The comic's shader and its mirror draw the same pictures, those above beside real_fx's own: (pictures, the worst
    pixel's difference)."""
    got = _in_comic(_same, (2, 0, 1))
    return sum(n for n, _ in got), max(w for _, w in got)


def main(args):
    global SAY
    SAY = "--say" in args
    check()
    print("the comic's effects: the checks pass")
    if "--hlsl" in args:
        print("the shader's code, built and run: %d pictures the same as the mirror's (worst pixel %.1e)" % check_hlsl())
    if "--bite" in args:
        got = _in_comic(_bite, list(_bites()))
        for name, caught, said in got:
            print("  %-16s %s: %s" % (name, "caught" if caught else "NOT caught", said.splitlines()[0]))
        print("%d of %d sabotages caught" % (sum(c for _, c, _ in got), len(got)))
        return 0 if all(c for _, c, _ in got) else 1
    return 0


if __name__ == "__main__":
    import comic_fx                        # (the one that anime_look.py and real_fx.py load, not a second copy of it)
    sys.exit(comic_fx.main(sys.argv[1:]))
