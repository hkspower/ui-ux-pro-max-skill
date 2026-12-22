#!/usr/bin/env python3
"""The realistic style's hit effects and fire (2026-12-22, "improve vfx"):
what M_Anime_Frame draws in place of the flat rings, star and tongues when
SaudAnime::bAnimeStyle is false.

    python3 Tools/look/real_fx.py            the checks
    python3 Tools/look/real_fx.py --bite     each check broken once

A clean blow by its tier (1 light, 2 heavy, 3 super): thin hot sparks that
cool as they fly, a soft flash at the contact, dust in the air, and, from a
heavy blow up, a ring of pushed air that bends the picture behind it; a
super hit also lifts a cloud off the ground. HAWK FIST's flame is a torn,
rising fire. Light is added (a screen blend); dust covers.

Everything is in figure pixels (148 px = 180 cm) about the point the game
projects, driven by the same MPC_Anime scalars as the anime version; the
lengths a blow lasts (0.25 / 0.42 / 0.75 s) are SaudAnime::Shock's. Each
hlsl_*() is mirrored line for line by the numpy function of the same name.
"""
import math
import sys

FX = {
    "LIFE": (0.25, 0.42, 0.75),            # SaudAnime::Shock::Seconds
    "BEHIND_CM": 40.0,                     # a man this much nearer than the one hit covers it
    # the air: a ring that bends what is behind it (heavy, super)
    "AIR_S": (0.22, 0.34),
    "AIR_R": ((8.0, 62.0), (10.0, 125.0)),
    "AIR_W": (7.0, 12.0),
    "AIR_PUSH": (2.2, 3.6),                # figure px of bend at its strongest
    "AIR_BEYOND_CM": 100.0,                # only the place behind the men bends, never a man
    # the flash at the contact
    "FLASH_S": (0.09, 0.13, 0.20),
    "FLASH_R": (7.0, 12.0, 21.0),
    "FLASH_A": (0.55, 0.75, 0.95),
    "FLASH_COL": (1.00, 0.80, 0.52),
    # the sparks
    "N": (10, 22, 44),
    "FAN": (0.16, 0.22, 0.50),
    "SPEED": (190.0, 250.0, 340.0),
    "SPEED_MIN": 0.30,
    "DRAG": 4.0, "G": 340.0,
    "STREAK_S": 0.036,
    "W": (0.50, 0.62, 0.78),
    "SPARK_LIFE": (0.35, 1.0),
    "GLOW_W": 4.0, "GLOW_A": 0.30,
    "LIGHT_S": 0.05,                       # a spark comes up to full in this
    "FORM": 5.0,                           # dust forms over 1/this of the blow's life
    "HOT": (1.00, 0.93, 0.74), "MID": (1.00, 0.56, 0.18), "COLD": (0.62, 0.13, 0.03),
    # dust: puffs joined into one cloud and torn by noise
    "DUST_N": (6, 11, 16),
    "DUST_A": (0.30, 0.62, 0.72),
    "DUST_R": (5.0, 17.0),                 # a puff's radius, from and to
    "DUST_GO": 34.0, "DUST_RISE": 9.0,
    "DUST_COL": (0.88, 0.78, 0.64), "SMOKE_COL": (0.30, 0.26, 0.24),
    "TEAR_PX": 7.0,
    # the ground's cloud under a super hit
    "GROUND_N": 26,
    "GROUND_R": (10.0, 92.0),
    "GROUND_PUFF": (9.0, 25.0),
    "GROUND_RISE": 15.0, "GROUND_SQUASH": 0.28, "GROUND_A": 0.88,
    # HAWK FIST's flame, on the fist
    "FLAME_LEN": 27.0, "FLAME_W": 8.0, "FLAME_ROOT": 4.0, "FLAME_TEAR": 5.0, "FLAME_RUN": 60.0,
    "FLAME_GLOW_R": 24.0, "FLAME_GLOW_A": 0.34, "FLAME_BEHIND_CM": 3.0, "FLAME_FULL_CM": 15.0,
    # the burst on the man it burns
    "BURN_S": 0.50, "BURN_R": (8.0, 30.0), "BURN_RISE": 18.0,
}
_FLAGS = set()


def _f(v):
    s = "%.6g" % v
    return s if "." in s or "e" in s else s + ".0"


def _f3(c):
    return "float3(%s)" % ", ".join(_f(v) for v in c)


def _dict():
    pick = lambda t: "(ShockTier < 1.5 ? %s : (ShockTier < 2.5 ? %s : %s))" % tuple(_f(v) for v in t)
    two = lambda a, b: "(ShockTier < 2.5 ? %s : %s)" % (_f(a), _f(b))
    d = {k: _f(v) for k, v in FX.items() if isinstance(v, (int, float))}
    for k in ("LIFE", "FLASH_S", "FLASH_R", "FLASH_A", "N", "FAN", "SPEED", "W", "DUST_N", "DUST_A"):
        d[k] = pick(FX[k])
    d.update({k: _f3(FX[k]) for k in ("FLASH_COL", "HOT", "MID", "COLD", "DUST_COL", "SMOKE_COL")})
    for k in ("AIR_S", "AIR_W", "AIR_PUSH"):
        d[k] = two(*FX[k])
    d["AIR_R0"], d["AIR_R1"] = two(FX["AIR_R"][0][0], FX["AIR_R"][1][0]), two(FX["AIR_R"][0][1], FX["AIR_R"][1][1])
    for k in ("SPARK_LIFE", "DUST_R", "GROUND_R", "GROUND_PUFF", "BURN_R"):
        d[k + "0"], d[k + "1"] = _f(FX[k][0]), _f(FX[k][1])
    d["MAXN"], d["MAXD"], d["GN"] = str(max(FX["N"])), str(max(FX["DUST_N"])), str(FX["GROUND_N"])
    return d


def _noise(out, p, seed):
    """HLSL: `out`, three octaves of value noise at the float2 `p`."""
    return """float %(o)s = 0.0;
        for (int oc%(o)s = 0; oc%(o)s < 3; oc%(o)s++)
        {
            float2 Np = %(p)s * (oc%(o)s == 0 ? 1.0 : (oc%(o)s == 1 ? 2.03 : 4.01)) + 17.0 * oc%(o)s;
            float2 N0 = floor(Np);
            float2 Nf = Np - N0;
            Nf = Nf * Nf * (3.0 - 2.0 * Nf);
            float2 N1 = N0 + 1.0;
            N0 -= 289.0 * floor(N0 / 289.0);
            N1 -= 289.0 * floor(N1 / 289.0);
            float4 Nh = frac(sin(float4(N0.x, N1.x, N0.x, N1.x) * 12.9898 + float4(N0.y, N0.y, N1.y, N1.y) * 78.233 + %(s)s * 4.1414) * 43758.5453);
            %(o)s += (oc%(o)s == 0 ? 0.5 : (oc%(o)s == 1 ? 0.3 : 0.2)) * lerp(lerp(Nh.x, Nh.y, Nf.x), lerp(Nh.z, Nh.w, Nf.x), Nf.y);
        }""" % {"o": out, "p": p, "s": seed}


def hlsl_air():
    """The scene, read through the ring of pushed air. Declares S, in place
    of the anime frame's plain read of it."""
    return r"""
// the picture behind the blow, bent by the ring of air it pushes out
float2 AirU = GetDefaultSceneTextureUV(Parameters, 14);
float2 AirV = GetViewportUV(Parameters);
float2 AirK = float2(ddx(AirU.x) / max(ddx(AirV.x), 1e-9), ddy(AirU.y) / max(ddy(AirV.y), 1e-9));   // the viewport's UV to the buffer's
float2 AirO = float2(0.0, 0.0);
if (ShockAge >= 0.0 && ShockTier > 1.5 && ShockAge < %(AIR_S)s)
{
    float AirA = View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w;
    float AirD = SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 1), 1, false).r;
    float2 Av = (AirV - float2(ShockX, ShockY)) * float2(AirA, 1.0) / max(ShockScale, 1e-6);
    float Ar = length(Av);
    float Ak = ShockAge / %(AIR_S)s;
    float Aq = (Ar - lerp(%(AIR_R0)s, %(AIR_R1)s, 1.0 - (1.0 - Ak) * (1.0 - Ak))) / %(AIR_W)s;
    float Ab = -Aq * exp(-Aq * Aq) * 2.33 * %(AIR_PUSH)s * (1.0 - Ak) * (AirD > ShockDepth + %(AIR_BEYOND_CM)s ? 1.0 : 0.0);
    AirO = Av / max(Ar, 1e-6) * Ab * max(ShockScale, 1e-6) / float2(AirA, 1.0);
    // and never read off a man, or he is drawn twice
    float2 AirG = (clamp(AirV + AirO, 0.001, 0.999) - AirV) * View.ViewSizeAndInvSize.xy * View.BufferSizeAndInvSize.zw;
    AirO *= SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 1) + AirG, 1, false).r > ShockDepth + %(AIR_BEYOND_CM)s ? 1.0 : 0.0;
}
float3 S = SceneTextureLookup(AirU + (clamp(AirV + AirO, 0.001, 0.999) - AirV) * (ShockAge >= 0.0 ? 1.0 : 0.0) * AirK, 14, false).rgb;
""" % _dict()


def hlsl_shock():
    """The dust, the flash and the sparks of a blow. D, VUV, Aspect and Out
    already in scope."""
    d = _dict()
    d["NOISE_G"] = _noise("Ng", "(Gv + float2(0.0, 22.0 * ShockAge)) / %s" % d["TEAR_PX"], "ShockSeed")
    d["NOISE_C"] = _noise("Nc", "(Sv - Dir * 30.0 * ShockAge) / %s" % d["TEAR_PX"], "(ShockSeed + 3.0)")
    return r"""
// 7e. a blow, realistic (2026-12-22, Tools/look/real_fx.py): dust off the
// ground and off the contact, a flash, hot sparks. Figure px about the
// contact; never over a man well nearer than the one hit.
if (ShockAge >= 0.0 && ShockTier > 0.5 && ShockAge < %(LIFE)s)
{
    float Ks = max(ShockScale, 1e-6);
    float PxF = View.ViewSizeAndInvSize.w / Ks;                  // one screen pixel, in figure px
    float2 Sv = (VUV - float2(ShockX, ShockY)) * float2(Aspect, 1.0) / Ks;
    float2 Dir = float2(ShockDirX, ShockDirY);
    float Sb = D > ShockDepth - %(BEHIND_CM)s ? 1.0 : 0.0;
    float Life = %(LIFE)s;
    float K = ShockAge / Life;
    // dust takes the light of the place it is in
    float Lit = 0.16 + 1.13 * saturate(dot(Out, float3(0.2126, 0.7152, 0.0722)) * 2.2);
    float3 DustC = (ShockEmber > 0.5 ? %(SMOKE_COL)s : %(DUST_COL)s) * Lit;
    if (ShockTier > 2.5)
    {
        float2 Gv = (VUV - float2(ShockFootX, ShockFootY)) * float2(Aspect, 1.0) / Ks;
        %(NOISE_G)s
        float Eg = 1.0 - (1.0 - K) * (1.0 - K);
        float Dg = 0.0;
        for (int g = 0; g < %(GN)s; g++)
        {
            float G1 = frac(sin(g * 12.9898 + ShockSeed * 78.233 + 11.0 * 37.719) * 43758.5453);
            float G2 = frac(sin(g * 12.9898 + ShockSeed * 78.233 + 12.0 * 37.719) * 43758.5453);
            float Ga = 6.2831853 * (g + G1) / %(GN)s;
            float Gr = lerp(%(GROUND_R0)s, %(GROUND_R1)s, Eg) * (0.55 + 0.45 * G2);
            float2 Gp = float2(cos(Ga) * Gr, sin(Ga) * Gr * %(GROUND_SQUASH)s - %(GROUND_RISE)s * Eg * (0.3 + 0.7 * G2));
            float Gs = lerp(%(GROUND_PUFF0)s, %(GROUND_PUFF1)s, Eg) * (0.7 + 0.6 * G1);
            float Gq = saturate(1.0 - dot(Gv - Gp, Gv - Gp) / (Gs * Gs));
            Dg += Gq * Gq;
        }
        Out = lerp(Out, DustC * (0.78 + 0.44 * Ng), smoothstep(0.18, 1.15, Dg * (0.25 + 1.5 * Ng)) * %(GROUND_A)s * (1.0 - K) * saturate(%(FORM)s * K) * Sb);
    }
    %(NOISE_C)s
    float Ec = 1.0 - (1.0 - K) * (1.0 - K);
    float Dc = 0.0;
    float Sd = atan2(ShockDirY, ShockDirX);
    for (int c = 0; c < %(MAXD)s; c++)
    {
        if (c < %(DUST_N)s)
        {
            float C1 = frac(sin(c * 12.9898 + ShockSeed * 78.233 + 21.0 * 37.719) * 43758.5453);
            float C2 = frac(sin(c * 12.9898 + ShockSeed * 78.233 + 22.0 * 37.719) * 43758.5453);
            float Ca = Sd + (2.0 * C1 - 1.0) * %(FAN)s * 6.2831853;
            float2 Cp = float2(cos(Ca), sin(Ca)) * %(DUST_GO)s * Ec * (0.25 + 0.75 * C2) - float2(0.0, %(DUST_RISE)s * K);
            float Cs = lerp(%(DUST_R0)s, %(DUST_R1)s, Ec) * (0.6 + 0.6 * C1);
            float Cq = saturate(1.0 - dot(Sv - Cp, Sv - Cp) / (Cs * Cs));
            Dc += Cq * Cq;
        }
    }
    Out = lerp(Out, DustC * (0.78 + 0.44 * Nc), smoothstep(0.18, 1.15, Dc * (0.25 + 1.5 * Nc)) * %(DUST_A)s * (1.0 - K) * saturate(%(FORM)s * K) * Sb);
    // light, added: the flash, then the sparks
    float3 Add = float3(0.0, 0.0, 0.0);
    if (ShockAge < %(FLASH_S)s)
    {
        float Fk = 1.0 - ShockAge / %(FLASH_S)s;
        Add += %(FLASH_COL)s * %(FLASH_A)s * Fk * Fk * exp(-dot(Sv, Sv) / (%(FLASH_R)s * %(FLASH_R)s));
    }
    for (int s = 0; s < %(MAXN)s; s++)
    {
        if (s < %(N)s)
        {
            float H1 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 1.0 * 37.719) * 43758.5453);
            float H2 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 2.0 * 37.719) * 43758.5453);
            float H3 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 3.0 * 37.719) * 43758.5453);
            float Sl = Life * lerp(%(SPARK_LIFE0)s, %(SPARK_LIFE1)s, H3);
            if (ShockAge < Sl)
            {
                float2 Go = float2(cos(Sd + (2.0 * H1 - 1.0) * %(FAN)s * 6.2831853), sin(Sd + (2.0 * H1 - 1.0) * %(FAN)s * 6.2831853))
                          * %(SPEED)s * lerp(%(SPEED_MIN)s, 1.0, H2);
                float Tb = max(ShockAge - %(STREAK_S)s, 0.0);
                float2 At = Go * (1.0 - exp(-%(DRAG)s * ShockAge)) / %(DRAG)s + float2(0.0, 0.5 * %(G)s * ShockAge * ShockAge);
                float2 Bk = Go * (1.0 - exp(-%(DRAG)s * Tb)) / %(DRAG)s + float2(0.0, 0.5 * %(G)s * Tb * Tb);
                float2 Sg = At - Bk;
                float Hs = saturate(dot(Sv - Bk, Sg) / max(dot(Sg, Sg), 1e-6));
                float Sq = length(Sv - Bk - Sg * Hs) / max(%(W)s * (0.45 + 0.55 * Hs), 1.2 * PxF);
                float Heat = 1.0 - ShockAge / Sl;
                float3 Sc = Heat > 0.5 ? lerp(%(MID)s, %(HOT)s, 2.0 * Heat - 1.0) : lerp(%(COLD)s, %(MID)s, 2.0 * Heat);
                Add += Sc * (exp(-Sq * Sq) + %(GLOW_A)s * exp(-Sq * Sq / (%(GLOW_W)s * %(GLOW_W)s))) * (0.25 + 0.75 * Hs) * saturate(3.0 * Heat) * saturate(0.1 + ShockAge / %(LIGHT_S)s);
            }
        }
    }
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Add * Sb));
}
""" % d


def hlsl_fire():
    """HAWK FIST, realistic: the flame on the fist and the burst on the man
    it burns. The FIRE_PARAMS, D, VUV, Aspect and Out in scope."""
    d = _dict()
    d["NOISE_F"] = _noise("Nq", "float2(Fp.x - %s * FireTime, Fp.y) / %s" % (d["FLAME_RUN"], d["FLAME_TEAR"]), "5.0")
    d["NOISE_B"] = _noise("Nb", "(Bv + float2(0.0, 40.0 * BurnAge)) / %s" % d["TEAR_PX"], "BurnSeed")
    return r"""
// 8. HAWK FIST, realistic (2026-12-22, Tools/look/real_fx.py): a torn flame
// off the back of the fist, its light on what is round it, and the burst
// of fire on the man a burning punch hit
const float2 Dir8[8] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),       // (the power-up and the System use it)
                         float2(0.7071,0.7071), float2(-0.7071,0.7071),
                         float2(0.7071,-0.7071), float2(-0.7071,-0.7071) };
if (FireHeat > 0.0)
{
    float2 Fd = float2(FireDirX, FireDirY);
    float2 Fv = (VUV - float2(FireX, FireY)) * float2(Aspect, 1.0) / max(FireScale, 1e-6);
    float2 Fp = float2(dot(Fv, Fd), dot(Fv, float2(-Fd.y, Fd.x)));
    %(NOISE_F)s
    float Fu = (Fp.x + %(FLAME_ROOT)s) / (%(FLAME_LEN)s * FireHeat + %(FLAME_ROOT)s);
    float Fw = %(FLAME_W)s * FireHeat * pow(saturate(1.0 - Fu), 0.6) * smoothstep(-0.25, 0.15, Fu);
    float Fy = abs(Fp.y + (Nq - 0.5) * 9.0 * saturate(Fu)) / max(Fw, 1e-6);
    float Fi = saturate(saturate(1.0 - Fy * Fy) * 1.2 - saturate(Fu) * 1.5 * Nq) * smoothstep(-0.25, -0.05, Fu) * (1.0 - smoothstep(0.9, 1.0, Fu));
    float3 Fc = Fi > 0.5 ? lerp(%(MID)s, %(HOT)s, 2.0 * Fi - 1.0) : lerp(%(COLD)s, %(MID)s, 2.0 * Fi);
    float3 Fa = Fc * smoothstep(0.0, 0.35, Fi) + %(MID)s * %(FLAME_GLOW_A)s * FireHeat * exp(-dot(Fv, Fv) / (%(FLAME_GLOW_R)s * %(FLAME_GLOW_R)s));
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Fa * smoothstep(%(FLAME_BEHIND_CM)s, %(FLAME_FULL_CM)s, D - FireDepth)));
}
if (BurnAge >= 0.0 && BurnAge < %(BURN_S)s)
{
    float2 Bv = (VUV - float2(BurnX, BurnY)) * float2(Aspect, 1.0) / max(BurnScale, 1e-6);
    float Bk0 = BurnAge / %(BURN_S)s;
    %(NOISE_B)s
    float Br = lerp(%(BURN_R0)s, %(BURN_R1)s, 1.0 - (1.0 - Bk0) * (1.0 - Bk0));
    float Bq = saturate(1.0 - length(Bv + float2(0.0, %(BURN_RISE)s * Bk0)) / Br);
    float Bi = saturate(Bq * 2.2 * (1.0 - Bk0) - 0.9 * Nb * (0.3 + Bk0));
    float3 Bc = Bi > 0.5 ? lerp(%(MID)s, %(HOT)s, 2.0 * Bi - 1.0) : lerp(%(COLD)s, %(MID)s, 2.0 * Bi);
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Bc * smoothstep(0.0, 0.35, Bi) * (D > BurnDepth - %(BEHIND_CM)s ? 1.0 : 0.0)));
}
""" % d


# ------------------------------------------------------------ numpy mirror
def _lerp(a, b, t):
    return a + (b - a) * t


def _smooth(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hsh(i, seed, k):
    v = math.sin(i * 12.9898 + seed * 78.233 + k * 37.719) * 43758.5453
    return v - math.floor(v)


def _nz(x, y, seed):
    import numpy as np
    out = 0.0
    for o, (f, w) in enumerate(((1.0, 0.5), (2.03, 0.3), (4.01, 0.2))):
        px, py = x * f + 17.0 * o, y * f + 17.0 * o
        x0, y0 = np.floor(px), np.floor(py)
        fx, fy = px - x0, py - y0
        fx, fy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
        x1, y1 = x0 + 1.0, y0 + 1.0
        x0, y0, x1, y1 = (v - 289.0 * np.floor(v / 289.0) for v in (x0, y0, x1, y1))

        def h(a, b):
            v = np.sin(a * 12.9898 + b * 78.233 + seed * 4.1414) * 43758.5453
            return v - np.floor(v)
        out = out + w * _lerp(_lerp(h(x0, y0), h(x1, y0), fx), _lerp(h(x0, y1), h(x1, y1), fx), fy)
    return out


def _ramp(t):
    import numpy as np
    t = np.asarray(t, float)[..., None]
    hot, mid, cold = (np.array(FX[k]) for k in ("HOT", "MID", "COLD"))
    return np.where(t > 0.5, _lerp(mid, hot, 2.0 * t - 1.0), _lerp(cold, mid, 2.0 * t))


def _screen(out, add):
    import numpy as np
    return 1.0 - (1.0 - np.clip(out, 0.0, 1.0)) * (1.0 - np.clip(add, 0.0, 1.0))


def _grid(shape, x, y, scale):
    import numpy as np
    H, W = shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    k = max(scale, 1e-6)
    return ((xx + 0.5) / W - x) * (W / H) / k, ((yy + 0.5) / H - y) / k


def air(S, D, sh):
    """hlsl_air(): S as read through the ring of pushed air."""
    import numpy as np
    tier, age = int(round(sh["tier"])), sh["age"]
    if tier < 2 or age < 0.0 or age >= FX["AIR_S"][min(tier, 3) - 2] or "no_air" in _FLAGS:
        return S
    i = min(tier, 3) - 2
    H, W = S.shape[:2]
    ax, ay = _grid(S.shape, sh["x"], sh["y"], sh["scale"])
    r = np.hypot(ax, ay)
    k = age / FX["AIR_S"][i]
    q = (r - _lerp(*FX["AIR_R"][i], 1.0 - (1.0 - k) ** 2)) / FX["AIR_W"][i]
    b = -q * np.exp(-q * q) * 2.33 * FX["AIR_PUSH"][i] * (1.0 - k) * (D > sh["depth"] + (-1e9 if "bends_men" in _FLAGS else FX["AIR_BEYOND_CM"]))
    ks = max(sh["scale"], 1e-6)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = np.clip((xx + 0.5) / W + ax / np.maximum(r, 1e-6) * b * ks / (W / H), 0.001, 0.999) * W - 0.5
    v = np.clip((yy + 0.5) / H + ay / np.maximum(r, 1e-6) * b * ks, 0.001, 0.999) * H - 0.5
    u, v = np.clip(u, 0, W - 1.001), np.clip(v, 0, H - 1.001)
    x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fx, fy = (u - x0)[..., None], (v - y0)[..., None]
    # never read off a man (all four pixels it reads are beyond him)
    ok = np.minimum(np.minimum(D[y0, x0], D[y0, x0 + 1]), np.minimum(D[y0 + 1, x0], D[y0 + 1, x0 + 1])) > sh["depth"] + FX["AIR_BEYOND_CM"]
    if "ghosts" in _FLAGS:
        ok = np.ones_like(ok)
    bent = _lerp(_lerp(S[y0, x0], S[y0, x0 + 1], fx), _lerp(S[y0 + 1, x0], S[y0 + 1, x0 + 1], fx), fy)
    return np.where((ok | ("bends_men" in _FLAGS))[..., None], bent, S)


def shock(out, D, sh):
    """hlsl_shock()."""
    import numpy as np
    tier, age = int(round(sh["tier"])), sh["age"]
    if age < 0.0 or tier < 1 or age >= FX["LIFE"][min(tier, 3) - 1]:
        return out
    i = min(tier, 3) - 1
    life, seed = FX["LIFE"][i], sh["seed"]
    vx, vy = _grid(out.shape, sh["x"], sh["y"], sh["scale"])
    dx, dy = sh["dir"]
    sb = (D > sh["depth"] - FX["BEHIND_CM"]).astype(float)
    if "through_men" in _FLAGS:
        sb = np.ones_like(sb)
    k = age / life
    lit = 0.16 + 1.13 * np.clip(out @ np.array((0.2126, 0.7152, 0.0722)) * 2.2, 0.0, 1.0)
    if "glowing_dust" in _FLAGS:
        lit = np.ones_like(lit)
    col = np.array(FX["SMOKE_COL"] if sh.get("ember", 0.0) > 0.5 else FX["DUST_COL"]) * lit[..., None]
    e = 1.0 - (1.0 - k) ** 2
    cover = lambda dens, n: _smooth(0.18, 1.15, dens * (0.25 + (0.75 if "smooth_dust" in _FLAGS else 1.5 * n)))
    if tier >= 3 and "no_ground" not in _FLAGS:
        gx, gy = _grid(out.shape, *sh["foot"], sh["scale"])
        n = _nz(gx / FX["TEAR_PX"], (gy + 22.0 * age) / FX["TEAR_PX"], seed)
        dens = 0.0
        for g in range(FX["GROUND_N"]):
            g1, g2 = _hsh(g, seed, 11.0), _hsh(g, seed, 12.0)
            a = 2.0 * math.pi * (g + g1) / FX["GROUND_N"]
            r = _lerp(*FX["GROUND_R"], e) * (0.55 + 0.45 * g2)
            px, py = math.cos(a) * r, math.sin(a) * r * FX["GROUND_SQUASH"] - FX["GROUND_RISE"] * e * (0.3 + 0.7 * g2)
            s = _lerp(*FX["GROUND_PUFF"], e) * (0.7 + 0.6 * g1)
            dens = dens + np.clip(1.0 - ((gx - px) ** 2 + (gy - py) ** 2) / (s * s), 0.0, 1.0) ** 2
        a = cover(dens, n) * FX["GROUND_A"] * (1.0 - k) * min(1.0, FX["FORM"] * k) * sb
        out = _lerp(out, col * (0.78 + 0.44 * n)[..., None], a[..., None])
    n = _nz((vx - dx * 30.0 * age) / FX["TEAR_PX"], (vy - dy * 30.0 * age) / FX["TEAR_PX"], seed + 3.0)
    dens = np.zeros_like(vx)
    sd = math.atan2(dy, dx)
    fan = 0.5 if "all_round" in _FLAGS else FX["FAN"][i]
    for c in range(FX["DUST_N"][i]):
        c1, c2 = _hsh(c, seed, 21.0), _hsh(c, seed, 22.0)
        a = sd + (2.0 * c1 - 1.0) * fan * 2.0 * math.pi
        go = FX["DUST_GO"] * e * (0.25 + 0.75 * c2)
        px, py = math.cos(a) * go, math.sin(a) * go - FX["DUST_RISE"] * k
        s = _lerp(*FX["DUST_R"], e) * (0.6 + 0.6 * c1)
        dens = dens + np.clip(1.0 - ((vx - px) ** 2 + (vy - py) ** 2) / (s * s), 0.0, 1.0) ** 2
    a = cover(dens, n) * FX["DUST_A"][i] * (1.0 - k) * min(1.0, FX["FORM"] * k) * sb
    if "no_dust" not in _FLAGS:
        out = _lerp(out, col * (0.78 + 0.44 * n)[..., None], a[..., None])
    add = np.zeros_like(out)
    if age < FX["FLASH_S"][i] and "no_flash" not in _FLAGS:
        fk = 1.0 - age / FX["FLASH_S"][i]
        add += np.array(FX["FLASH_COL"]) * (FX["FLASH_A"][i] * fk * fk * np.exp(-(vx * vx + vy * vy) / FX["FLASH_R"][i] ** 2))[..., None]
    drag, grav = FX["DRAG"], FX["G"]
    for s in range(FX["N"][i]):
        h1, h2, h3 = (_hsh(s, seed, kk) for kk in (1.0, 2.0, 3.0))
        sl = life * _lerp(*FX["SPARK_LIFE"], h3)
        if age >= sl:
            continue
        a = sd + (2.0 * h1 - 1.0) * fan * 2.0 * math.pi
        sp = FX["SPEED"][i] * _lerp(FX["SPEED_MIN"], 1.0, h2)
        t = 0.02 if "still_sparks" in _FLAGS else age
        where = lambda q: (math.cos(a) * sp * (1.0 - math.exp(-drag * q)) / drag,
                           math.sin(a) * sp * (1.0 - math.exp(-drag * q)) / drag + 0.5 * grav * q * q)
        at, bk = where(t), where(max(t - FX["STREAK_S"], 0.0))
        gx, gy = at[0] - bk[0], at[1] - bk[1]
        hs = np.clip(((vx - bk[0]) * gx + (vy - bk[1]) * gy) / max(gx * gx + gy * gy, 1e-6), 0.0, 1.0)
        pxf = (1.0 / out.shape[0]) / max(sh["scale"], 1e-6)
        wid = FX["W"][i] * (0.45 + 0.55 * hs) if "hard_edges" in _FLAGS else np.maximum(FX["W"][i] * (0.45 + 0.55 * hs), 1.2 * pxf)
        q = np.hypot(vx - bk[0] - gx * hs, vy - bk[1] - gy * hs) / wid
        heat = 1.0 if "never_cools" in _FLAGS else 1.0 - age / sl
        glow = np.exp(-q * q) + FX["GLOW_A"] * np.exp(-q * q / FX["GLOW_W"] ** 2)
        add += _ramp(heat) * (glow * (0.25 + 0.75 * hs) * min(1.0, 3.0 * heat) * min(1.0, 0.1 + age / FX["LIGHT_S"]))[..., None]
    return _screen(out, add * sb[..., None])


def fire(out, D, fist=None, burn=None):
    """hlsl_fire()."""
    import numpy as np
    if fist is not None and fist["heat"] > 0.0:
        heat = fist["heat"]
        vx, vy = _grid(out.shape, fist["x"], fist["y"], fist["scale"])
        dx, dy = fist["dir"]
        px, py = vx * dx + vy * dy, -vx * dy + vy * dx
        n = _nz((px - FX["FLAME_RUN"] * fist["time"]) / FX["FLAME_TEAR"], py / FX["FLAME_TEAR"], 5.0)
        u = (px + FX["FLAME_ROOT"]) / (FX["FLAME_LEN"] * heat + FX["FLAME_ROOT"])
        w = FX["FLAME_W"] * heat * np.clip(1.0 - u, 0.0, 1.0) ** 0.6 * _smooth(-0.25, 0.15, u)
        us = np.clip(u, 0.0, 1.0)
        y = np.abs(py + (n - 0.5) * 9.0 * us) / np.maximum(w, 1e-6)
        ends = ((u > -0.25) & (u < 1.0)) if "hard_edges" in _FLAGS else (_smooth(-0.25, -0.05, u) * (1.0 - _smooth(0.9, 1.0, u)))
        fi = np.clip(np.clip(1.0 - y * y, 0.0, 1.0) * 1.2 - us * 1.5 * n, 0.0, 1.0) * ends
        add = (_ramp(fi) * _smooth(0.0, 0.35, fi)[..., None]
               + np.array(FX["MID"]) * (FX["FLAME_GLOW_A"] * heat * np.exp(-(vx * vx + vy * vy) / FX["FLAME_GLOW_R"] ** 2))[..., None])
        on = _smooth(FX["FLAME_BEHIND_CM"], FX["FLAME_FULL_CM"], D - fist["depth"])
        out = _screen(out, add * (np.ones_like(on) if "fire_on_hand" in _FLAGS else on)[..., None])
    if burn is not None and 0.0 <= burn["age"] < FX["BURN_S"]:
        vx, vy = _grid(out.shape, burn["x"], burn["y"], burn["scale"])
        k = burn["age"] / FX["BURN_S"]
        n = _nz(vx / FX["TEAR_PX"], (vy + 40.0 * burn["age"]) / FX["TEAR_PX"], burn["seed"])
        r = _lerp(*FX["BURN_R"], 1.0 - (1.0 - k) ** 2)
        q = np.clip(1.0 - np.hypot(vx, vy + FX["BURN_RISE"] * k) / r, 0.0, 1.0)
        bi = np.clip(q * 2.2 * (1.0 - k) - 0.9 * n * (0.3 + k), 0.0, 1.0)
        out = _screen(out, _ramp(bi) * (_smooth(0.0, 0.35, bi) * (D > burn["depth"] - FX["BEHIND_CM"]))[..., None])
    return out


def effects(S, D, sh=None, fist=None, burn=None):
    """Everything above on a display-valued picture, in the frame's order."""
    out = air(S, D, sh) if sh else S
    if fist or burn:
        out = fire(out, D, fist, burn)
    return shock(out, D, sh) if sh else out


# ------------------------------------------------------------------ checks
BITES = ("no_air", "no_flash", "no_dust", "no_ground", "all_round", "still_sparks", "never_cools", "smooth_dust",
         "glowing_dust", "through_men", "bends_men", "ghosts", "hard_edges", "fire_on_hand")


def check():
    import numpy as np
    H, W = 240, 320
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    grey = np.full((H, W, 3), 0.25)
    lines = np.repeat((0.2 + 0.2 * (np.floor(xx / 6.0) % 2))[..., None], 3, axis=2)      # stripes, to see the bend
    far, near = np.full((H, W), 1400.0), np.full((H, W), 500.0)
    base = dict(x=0.5, y=0.45, dir=(1.0, 0.0), depth=900.0, scale=0.0042, seed=4.0, foot=(0.5, 0.86), ember=0.0)
    sh = lambda **k: dict(base, **k)
    rx, ry = _grid((H, W), 0.5, 0.45, 0.0042)
    rad = np.hypot(rx, ry)
    diff = lambda a, b: np.abs(a - b).max(axis=2)
    for tier, life in zip((1, 2, 3), FX["LIFE"]):
        assert (diff(shock(grey, far, sh(tier=tier, age=0.2 * life)), grey) > 0.02).sum() > 60, "tier %d draws nothing" % tier
        assert diff(effects(grey, far, sh(tier=tier, age=life)), grey).max() == 0.0, "tier %d outlives its time" % tier
        assert diff(effects(grey, near, sh(tier=tier, age=0.2 * life)), grey).max() == 0.0, "a nearer man does not hide a blow"
    # the air bends the picture, on its ring only, and only from a heavy blow
    b = diff(air(lines, far, sh(tier=2, age=0.08)), lines)
    k = 0.08 / FX["AIR_S"][0]
    ring = _lerp(*FX["AIR_R"][0], 1.0 - (1.0 - k) ** 2)
    assert b.max() > 0.05, "a heavy blow does not bend the air"
    assert b[np.abs(rad - ring) > 4.0 * FX["AIR_W"][0]].max() < 0.01, "the air bends away from its ring"
    assert diff(air(lines, far, sh(tier=1, age=0.05)), lines).max() == 0.0, "a light blow bends the air"
    men = np.full((H, W), 930.0)
    assert diff(air(lines, men, sh(tier=3, age=0.10)), lines).max() == 0.0, "the air bends a man beside the blow"
    half = np.where(rx > 30.0, 930.0, 1400.0)             # a white man standing where the ring passes
    man = np.where((rx > 30.0)[..., None], 1.0, lines)
    assert (air(man, half, sh(tier=3, age=0.10))[rx < 29.0].max()) < 0.5, "the bent air draws a man twice"
    # the flash: brightest at the contact, warm, gone in its time
    keep = FX["N"]
    FX["N"] = (0, 0, 0)                  # the flash alone: the sparks brighten the contact too
    try:
        f0 = shock(grey, far, sh(tier=2, age=0.0))
    finally:
        FX["N"] = keep
    at = f0[int(0.45 * H), W // 2]
    assert at.min() > 0.5 and at[0] > at[2], "no warm flash at the contact (%s)" % np.round(at, 2)
    # sparks: along a light blow, flying out, cooling
    hot = lambda f: (f[..., 0] - f[..., 2]) > 0.10
    l1, l2 = hot(shock(grey, far, sh(tier=1, age=0.03))), hot(shock(grey, far, sh(tier=1, age=0.11)))
    ang = np.degrees(np.abs(np.arctan2(ry, rx)))
    go = l2 & (rad > 7.0)
    assert go.sum() > 6 and ang[go].max() < 360.0 * FX["FAN"][0] + 25.0, "a light blow's sparks are not along it"
    assert np.median(rad[l2]) > 1.5 * np.median(rad[l1]), "the sparks do not fly out"
    def warmth(age):
        f = shock(np.zeros((H, W, 3)), far, sh(tier=3, age=age))
        m = (f[..., 0] > 0.30) & (f[..., 0] - f[..., 2] > 0.15)
        return (f[m][:, 1] / f[m][:, 0]).mean()
    assert warmth(0.42) < warmth(0.18) - 0.05, "the sparks do not cool"
    # dust: there, torn and not a smooth disc, and dark in a dark place
    side = (rad < 22.0) & (rx > 0.0)

    def dust(pic, **k):              # the dust alone: no sparks, no flash
        keep = FX["N"], FX["FLASH_A"]
        FX["N"], FX["FLASH_A"] = (0, 0, 0), (0.0, 0.0, 0.0)
        try:
            return shock(pic, far, sh(**k))
        finally:
            FX["N"], FX["FLASH_A"] = keep
    d = diff(dust(grey, tier=2, age=0.16), grey)
    assert (d[side] > 0.04).mean() > 0.30, "a heavy blow lifts no dust"
    gx, gy = _grid((H, W), 0.5, 0.86, 0.0042)
    under = (np.abs(gx) < 95.0) & (np.abs(gy) < 32.0) & (rad > 45.0)
    g = dust(grey, tier=3, age=0.25)
    assert (diff(g, grey)[under] > 0.06).mean() > 0.25, "a super hit lifts no dust off the ground"
    assert (diff(dust(grey, tier=2, age=0.2), grey)[under] > 0.06).mean() < 0.02, "a heavy hit lifts the ground: a super hit's"
    lum = g.mean(axis=2)
    rough = np.abs(np.diff(lum, 2, axis=1))[under[:, 2:]].mean()
    assert rough > 0.0037, "the dust is a smooth blob, not torn (%.4f)" % rough
    dark = np.full((H, W, 3), 0.03)
    assert np.percentile(dust(dark, tier=3, age=0.25).mean(axis=2)[under], 95) < 0.20, "dust glows in the dark"
    # the fire: off the back of the fist, never on it; and the burst
    fist = dict(heat=1.0, x=0.5, y=0.5, dir=(0.0, -1.0), depth=600.0, scale=0.0042, time=0.3)
    fr = fire(grey, far, fist)
    fx, fy = _grid((H, W), 0.5, 0.5, 0.0042)
    up = diff(fr, grey) > 0.35
    assert up.sum() > 80 and fy[up].min() < -14.0 and fy[up].max() < 10.0, "the flame does not run along the forearm"
    assert diff(fire(grey, near, fist), grey).max() == 0.0, "the flame is drawn over the hand"
    burn = lambda a: fire(grey, far, None, dict(age=a, x=0.5, y=0.5, depth=900.0, scale=0.0042, seed=3.0))
    assert diff(burn(0.08), grey).max() > 0.5 and diff(burn(FX["BURN_S"]), grey).max() == 0.0, "the burst does not flare and die"
    # thin sparks: a light blow's sparks at this scale cover a few screen pixels each, not slivers that alias
    sp = shock(np.zeros((H, W, 3)), far, sh(tier=1, age=0.06))[..., 0]
    cover = (sp > 0.1 * sp.max()).sum()
    assert cover >= 250, "a light blow's sparks are too thin to see (%d px at 6 %% of the way)" % cover
    code = hlsl_air() + hlsl_shock() + hlsl_fire()
    assert "%(" not in code and code.count("{") == code.count("}") and code.count("(") == code.count(")"), "the HLSL is malformed"


if __name__ == "__main__":
    check()
    print("realistic effects: the checks pass")
    if "--bite" in sys.argv:
        caught = 0
        for b in BITES:
            _FLAGS.clear()
            _FLAGS.add(b)
            try:
                check()
                print("  %-13s NOT caught" % b)
            except AssertionError as err:
                caught += 1
                print("  %-13s caught: %s" % (b, err))
        print("%d of %d sabotages caught" % (caught, len(BITES)))
        sys.exit(0 if caught == len(BITES) else 1)
