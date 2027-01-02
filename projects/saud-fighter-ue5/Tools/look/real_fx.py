#!/usr/bin/env python3
"""The realistic style's effects (2026-12-22, "improve vfx"; 2026-12-23,
"improve hawk hit", "improve edges", "improve game vfx"): what M_Anime_Frame
draws in place of the flat ones when SaudAnime::bAnimeStyle is false. In the
comic (SaudAnime::bComicStyle) comic_fx.py's stand in for them: effects()
below hands over, and only the trail's path and white swoosh are still these.

    python3 Tools/look/real_fx.py            the checks
    python3 Tools/look/real_fx.py --bite     each check broken once
    python3 Tools/look/real_fx.py --hlsl     the shader's code, built with g++
                                             and run against this file's numpy

A clean blow by its tier (1 light, 2 heavy, 3 super): thin hot sparks that
cool as they fly, a soft flash at the contact, dust in the air, and, from a
heavy blow up, a ring of pushed air that bends the picture behind it; a
super hit also lifts a cloud off the ground. A blow a guard stops (4) throws
dust and a few pale sparks back at the man who threw it; a parry (5) a white
flash, a glint and a ring of light. HAWK FIST's flame is a torn, rising fire;
where a burning punch lands the fire is thrown out of the contact along the
punch, and the fist's path burns behind it. Saud's rage, the System's events
and his heavy blows' trail are soft light, no flat shape and no hard edge
among them. Light is added (a screen blend); dust, smoke and fire cover.

Everything is in figure pixels (148 px = 180 cm) about the point the game
projects, driven by the same MPC_Anime scalars as the anime version; the
lengths a blow lasts are SaudAnime::Shock's, the System's sizes and lengths
anime_look.LOOK's SYS_* and AURA_* (SaudAnime::SystemFx's). Each hlsl_*() is
mirrored line for line by the numpy function of the same name.
"""
import math
import sys

FX = {
    "LIFE": (0.25, 0.42, 0.75, 0.24, 0.40),    # SaudAnime::Shock::Seconds: light, heavy, super, a guard's stop, a parry
    "BEHIND_CM": 40.0,                     # a man this much nearer than the one hit covers it
    "SOFT_CM": 12.0,                       # ... and how gradually, so no surface is cut in a line
    # the air: a ring that bends what is behind it (heavy, super)
    "AIR_S": (0.22, 0.34),
    "AIR_R": ((8.0, 56.0), (10.0, 112.0)),
    "AIR_W": (4.0, 5.5),
    "AIR_PUSH": (0.8, 1.3),                # figure px of bend at its strongest
    "AIR_BEYOND_CM": 100.0,                # only the place behind the men bends, never a man
    "RING_THIN": 0.36,                     # the ring stands round the blow's line: seen side-on, this thin
    # the flash at the contact: a small hot core, and its light on what
    # stands near it (they keep their own colour and shade, only brighter)
    "FLASH_S": (0.08, 0.12, 0.22, 0.07, 0.16),
    "FLASH_R": (3.0, 4.5, 10.0, 3.5, 10.0),
    "FLASH_A": (1.00, 1.20, 1.40, 0.65, 1.10),
    "FLASH_COL": (1.00, 0.80, 0.52),
    # (2026-12-31: less of it and nearer the blow -- at 1.0 and 28 px a heavy blow washed the face it landed on)
    "LIGHT_R": (11.0, 17.0, 48.0, 9.0, 36.0),
    "LIGHT_A": (0.40, 0.50, 1.00, 0.28, 1.10),
    "LIGHT_CM": 120.0,
    # the impact at the contact (2026-12-31, "improve hits": a sharper flash at the fist, a light hit you can see):
    # thin tapered spikes of light out of it, round the blow's line, gone almost at once; and from a light or a heavy
    # hit, and off a guard, a small ring snapping out (a super has WAVE, a parry its own ring and glint: A 0)
    "STAR_S": (0.09, 0.11, 0.15, 0.07, 0.07),
    "STAR_N": (8, 8, 10, 6, 0),            # long and short by turns
    "STAR_L": (20.0, 28.0, 40.0, 14.0, 1.0),
    "STAR_W": (0.95, 1.15, 1.8, 0.95, 1.0),
    "STAR_A": (1.15, 1.25, 1.35, 0.95, 0.0),
    "STAR_IN": 0.24,                       # a spike starts this share of its length out from the contact
    "SNAP_S": (0.12, 0.15, 0.15, 0.09, 0.09),
    "SNAP_R0": (3.0, 4.0, 4.0, 3.0, 3.0), "SNAP_R1": (12.0, 17.0, 17.0, 10.0, 10.0),
    "SNAP_W": (1.0, 1.25, 1.0, 0.8, 0.8),
    "SNAP_A": (0.90, 0.85, 0.0, 0.60, 0.0),
    # a super hit's ring of pressure, seen (a share of the flash's colour)
    "WAVE_S": 0.20, "WAVE_R": (8.0, 82.0), "WAVE_W": 2.6, "WAVE_A": 0.42,
    # the sparks: in a fan about the blow (a share of the full turn either
    # side), which opens to all round as the blow points at the camera
    "N": (14, 26, 52, 10, 30),
    "FAN": (0.16, 0.22, 0.50, 0.24, 0.30),
    "FAN_SIDE": (0.25, 0.80),              # how side-on a blow is: all round under the first, its own fan over the second
    "SPEED": (215.0, 270.0, 390.0, 150.0, 270.0),
    "SPEED_MIN": 0.30,
    "DRAG": 4.0, "G": 340.0,
    "STREAK_S": (0.030, 0.036, 0.046, 0.030, 0.038),
    "W": (0.52, 0.54, 0.58, 0.34, 0.42),
    "W_VARY": (0.55, 1.60),                # ... times this, most of them thin
    "FROM_PX": 7.0,                        # they leave from about the contact, not all from its middle
    "SPARK_LIFE": (0.35, 1.0),
    "GLOW_W": 4.0, "GLOW_A": 0.17,
    # the finisher's: this share of its sparks burn in his rage's own colour
    "RAGE_SHARE": 0.40, "RAGE_COLD": (0.50, 0.05, 0.27),
    "LIGHT_S": 0.05,                       # a spark comes up to full in this
    "FORM": 5.0,                           # dust forms over 1/this of the blow's life
    "HOT": (1.00, 0.93, 0.74), "MID": (1.00, 0.56, 0.18), "COLD": (0.62, 0.13, 0.03),
    # a blow that did not land is pale, so stopped never reads as hit
    "GUARD_HOT": (1.00, 0.98, 0.93), "GUARD_MID": (0.96, 0.86, 0.70), "GUARD_COLD": (0.52, 0.42, 0.32),
    # a parry's ring of light and its glint
    "PARRY_S": 0.26, "PARRY_R": (6.0, 50.0), "PARRY_W": 2.4, "PARRY_A": 0.85,
    "GLINT_S": 0.15, "GLINT_L": 52.0, "GLINT_W": 0.9,
    # dust: puffs joined into one cloud and torn by noise
    "DUST_N": (6, 11, 16, 8, 5),
    "DUST_A": (0.17, 0.38, 0.72, 0.46, 0.22),
    "DUST_ON_MEN": 0.06,                   # ... this share of it over a man (2026-12-31: it lay over the face it struck)
    "DUST_BLAST": 0.30,                    # ... times this where a burst goes off too, and late: it lay over the fire as a grey ball
    "DUST_R": (5.0, 17.0),                 # a puff's radius, from and to
    "DUST_GO": 34.0, "DUST_RISE": 9.0,
    "DUST_COL": (0.88, 0.78, 0.64), "SMOKE_COL": (0.30, 0.26, 0.24),
    "LIT": (0.24, 0.80, 1.8), "LIT_R": 56.0,               # the place's light, read this far round the contact
    "TEAR_PX": 7.0,
    # the ground under a super hit: a wave of dust rolling out from his feet
    # (its front, how deep it is behind that, how high, its billows to the
    # radius), and grit thrown up out of it
    "GROUND_N": 10,                        # heights it is read at
    "GROUND_R": (12.0, 96.0), "GROUND_OUT": 2.6,
    "GROUND_DEEP": (6.0, 26.0), "GROUND_HIGH": (9.0, 25.0), "GROUND_EDGE": 0.5,
    # torn (2026-12-23): ONE noise over the whole cloud, in the cloud's own space, cuts it into billows and
    # wisps (edges of the cover, how much the noise decides); read a second time a little lower, for the light
    # on the top of each billow (how much lower in the noise's own cells, how strong); thinner as it dies
    "GROUND_BILLOW": (6.5, 1.5), "GROUND_TEAR": (0.25, 0.9, 0.1, 1.9), "GROUND_TOP": (0.35, 1.2), "GROUND_THIN": 0.6,
    "GROUND_EARTH": (0.55, 1.9), "GROUND_SQUASH": 0.28, "GROUND_A": 0.92, "GROUND_FADE": 1.1,
    "GROUND_NEAR_CM": 125.0, "GROUND_SOFT_CM": 70.0,       # the floor in front of him is nearer than he is: the cloud lies on it
    # over a man, only the dust that stands nearer than he does (2026-12-23): the far side of the ring passes behind his
    # legs -- it lay over them, its edge a straight line across his shins. Soft over this many cm
    "GROUND_MAN_SOFT_CM": 40.0,
    "GRIT_N": 14, "GRIT_OUT": (40.0, 135.0), "GRIT_UP": (70.0, 175.0), "GRIT_G": 520.0, "GRIT_R": (0.28, 0.75), "GRIT_A": 0.62, "GRIT_S": 0.022,
    # HAWK FIST's flame, on the fist
    "FLAME_LEN": 27.0, "FLAME_W": 8.0, "FLAME_ROOT": 4.0, "FLAME_TEAR": 5.0, "FLAME_RUN": 60.0,
    "FLAME_GLOW_R": 24.0, "FLAME_GLOW_A": 0.34, "FLAME_BEHIND_CM": 3.0, "FLAME_FULL_CM": 15.0,
    "FLAME_LIGHT": 0.95, "FLAME_LIGHT_R": 20.0, "FLAME_LIGHT_CM": 60.0,        # its light on the hand and the arm
    "FLAME_SWAY": 13.0, "FLAME_A": 0.92, "FLAME_ON_SAUD": 0.12, "FLAME_EDGE": 2.5,   # how far its tongues wave, how much it covers (laid over, not added:
    #   added to a bright sky it was a white candle)
    # the fire a burning punch throws out of the contact: its reach ahead of
    # the fist, beside it and behind it (at first and in the end, px), how
    # fast it opens (1/s, from LEAD s before the blow, so the freeze frame
    # shows it open), its rise, how the air winds it, its tongues, what
    # eats it away, the light it throws on what is near
    "BURN_S": 0.55, "BURN_LEAD": 0.05, "BURN_OUT": 8.0,
    "BURN_AHEAD": (39.0, 84.0), "BURN_SIDE": (20.0, 30.0), "BURN_BACK": (12.0, 15.0),
    "BURN_RISE": (8.0, 66.0), "BURN_WARP": (2.5, 9.0), "BURN_WCELL": 15.0,
    "BURN_K": 3.1, "BURN_LR": 26.0, "BURN_FLOW": 150.0, "BURN_TEAR": 7.0, "BURN_ERO": 0.74,
    "BURN_HEAT": (1.22, 0.50),
    # 2026-12-31 "fix fire vsf": licks finer round the contact and long the way they go, holes toward
    # their tips, thinning as it dies; and its colour by how hot, deep red to pale yellow
    "BURN_FIL": 5.0, "BURN_FIL_LR": 40.0, "BURN_HOLE": 0.45, "BURN_FADE": 0.30,
    "FIRE_HOT": (1.00, 0.90, 0.55), "FIRE_MID": (1.00, 0.50, 0.07), "FIRE_COLD": (0.80, 0.16, 0.02), "FIRE_DEEP": (0.45, 0.07, 0.01),
    # the rage finisher's blast is the same burst in his rage's colours (the
    # palette's Shadow in the middle), and leaves no smoke
    "BLAST_HOT": (1.00, 0.93, 0.96), "BLAST_COLD": (0.66, 0.06, 0.33), "BLAST_DEEP": (0.30, 0.02, 0.17),
    # over a man (2026-12-31: a fire that did not hide the man): only its hottest, thin; its own glow and heart
    # this much there too
    "BURN_EDGE": 0.24, "BURN_ON_MAN": 0.22, "BURN_MAN_CM": (45.0, 30.0), "BURN_ADD_MAN": 0.50,
    "BURN_LIGHT": 0.95, "BURN_LIGHT_R": 46.0, "BURN_LIGHT_CM": 120.0,
    "BURN_GLOW": 0.34, "BURN_GLOW_R": 30.0, "BURN_CORE_R": 4.5, "BURN_SMOKE": 0.55, "BURN_BOUND": 125.0,
    # the trail: a heavy blow's light, or the fire off a burning fist
    # (streaked along its length, as a fast limb smears)
    "TRAIL_W": 5.2, "TRAIL_CORE": 0.22, "TRAIL_GLOW": 1.9, "TRAIL_A": 0.72, "TRAIL_ON_HIM": 0.12,
    "TRAIL_ON_MAN": 0.0,                   # (2026-12-31 "fix pink hit": over any other man, it passes behind him)
    "TRAIL_FINE": (9.0, 2.4), "TRAIL_HOT": 0.34,
    "TRAIL_FIRE_W": 9.0, "TRAIL_TEAR": 3.2, "TRAIL_FIRE_N": 4.5, "TRAIL_FIRE_RUN": 14.0, "TRAIL_FIRE_SWAY": 7.0, "TRAIL_CUTS": 4, "TRAIL_FIRE_CLEAR": (4.0, 30.0),
    "TRAIL_BOUND": 40.0,                   # (a burning trail's glow has died away by then; 24 cut it off in a line)
    # the comic's swoosh, in place of a heavy blow's light while the look's
    # SWOOSH is 1 (2027-01-01): a flat white crescent, SWOOSH_W figure px to
    # its outer edge SWOOSH_PEAK of the way from the contact to the tail and
    # SWOOSH_IN of that inside the path, a sharp point at each end; outside it
    # a thin arc, SWOOSH_OUT further, over SWOOSH_ARC of its length. Flat:
    # no glow, no ink, nothing of it on him or on another man
    "SWOOSH_W": 6.5, "SWOOSH_PEAK": 0.3, "SWOOSH_IN": 0.3, "SWOOSH_OUT": 2.6, "SWOOSH_ARC_W": 0.85,
    "SWOOSH_ARC": (0.1, 0.7), "SWOOSH_A": 0.96, "SWOOSH_COL": (1.0, 0.975, 0.93), "SWOOSH_ON_HIM": 0.0,
    # Saud's rage: how far it reaches (times AURA_PX), its noise, how much it
    # covers, the light it lays on his own edge
    "AURA_REACH": 1.92, "AURA_CELL": 9.0, "AURA_COVER": 0.74, "AURA_LIGHT": 0.30,
    # his outline is read this often round a pixel, on a spiral (from, to: shares of the reach), the far reads counting
    # this much less than the near (2026-12-23, "improve border render": on three rings each ring drew his outline again)
    "AURA_TAPS": 48, "AURA_SPAN": (0.17, 1.16), "AURA_FAR": 0.4,
    "AURA_RIM": 0.35, "AURA_RIM_PX": 4.0, "AURA_SOFT_CM": 14.0,
    # it is only worked out in a box round his middle (AURA_BOX and this much more, figure px), and dies away over the
    # box's last AURA_FADE: a kicking leg reaches past it, and there the light stopped on a straight line
    "AURA_PAD": (45.0, 20.0), "AURA_FADE": 20.0,
    # the light on his own edge (the rage's, a skill's): this many reads spread evenly over a disc, and how fast it falls inward
    "EDGE_TAPS": 24, "EDGE_FALL": 1.4,
    "EYE_SOFT_CM": 2.0, "EYE_STREAK": (0.42, 0.26),        # the flare across them: how strong, how far (times EYE_FLARE)
    # a level's pillar, the rings, the rim, a gate's flash
    "PILLAR_COVER": 1.25, "PILLAR_POOL": 0.55, "PILLAR_STREAK": 0.62, "PILLAR_CORE": 0.34, "SYS_SOFT_CM": 20.0,
    "RING_BAND": 0.80, "RING_WAKE": 0.42, "RING_CORE": 0.95,
    "RIM_PX": 3.5, "RIM_A": 0.95,
    "GATE_SOFT_CM": 30.0, "GATE_RAY": 0.055, "GATE_RAY_GLOW": 0.16,
    # the screen's edge: a wound's blood and a quest's glow
    "WOUND_DEPTH": 2.4, "WOUND_CELL": 0.14,
}
_FLAGS = set()


def _f(v):
    s = "%.6g" % v
    return s if "." in s or "e" in s else s + ".0"          # (an int's too: 26 reads 26.0)


def _f3(c):
    return "float3(%s)" % ", ".join(_f(v) for v in c)


def _pick(t):
    """HLSL: a number by the blow's tier."""
    return "(ShockTier < 1.5 ? %s : (ShockTier < 2.5 ? %s : (ShockTier < 3.5 ? %s : (ShockTier < 4.5 ? %s : %s))))" % tuple(_f(v) for v in t)


def _reach(i):
    """How far (figure px) anything of a blow of tier i gets from the contact:
    no pixel past it runs the loops."""
    life, drag = FX["LIFE"][i], FX["DRAG"]
    spark = (FX["SPEED"][i] * (1.0 - math.exp(-drag * life)) / drag + 0.5 * FX["G"] * life * life
             + 3.0 * FX["GLOW_W"] * FX["W"][i] * FX["W_VARY"][1] + 0.71 * FX["FROM_PX"])
    dust = FX["DUST_GO"] + FX["DUST_RISE"] + 1.2 * FX["DUST_R"][1]
    light = max(2.6 * FX["FLASH_R"][i], 2.4 * FX["LIGHT_R"][i], 1.6 * FX["GLINT_L"] if i == 4 else 0.0, FX["WAVE_R"][1] + 4.0 * FX["WAVE_W"] if i == 2 else 0.0,
                FX["STAR_L"][i] + 3.0 * FX["STAR_W"][i], FX["SNAP_R1"][i] + 3.0 * FX["SNAP_W"][i])
    return math.ceil(max(spark, dust, light))


def _look():
    """anime_look's own numbers for the System, the rage and the wound."""
    import anime_look
    return anime_look.LOOK


def _cm_per_px():
    """One of the browser's figure pixels in cm (SaudFire::CmPerFigurePx)."""
    import anime_look
    return anime_look.FIRE["FIGURE_CM"] / anime_look.FIRE["FIGURE_PX"]


def _dict():
    two = lambda a, b: "(ShockTier < 2.5 ? %s : %s)" % (_f(a), _f(b))
    d = {k: _f(v) for k, v in FX.items() if isinstance(v, (int, float))}
    for k in ("LIFE", "FLASH_S", "FLASH_R", "FLASH_A", "LIGHT_R", "LIGHT_A", "N", "FAN", "SPEED", "W", "STREAK_S", "DUST_N", "DUST_A",
              "STAR_S", "STAR_N", "STAR_L", "STAR_W", "STAR_A", "SNAP_S", "SNAP_R0", "SNAP_R1", "SNAP_W", "SNAP_A"):
        d[k] = _pick(FX[k])
    d["REACH"] = _pick([_reach(i) for i in range(5)])
    d.update({k: _f3(FX[k]) for k in ("FLASH_COL", "HOT", "MID", "COLD", "GUARD_HOT", "GUARD_MID", "GUARD_COLD", "DUST_COL", "SMOKE_COL", "RAGE_COLD", "BLAST_HOT", "BLAST_COLD", "BLAST_DEEP", "FIRE_HOT", "FIRE_MID", "FIRE_COLD", "FIRE_DEEP")})
    for k in ("AIR_S", "AIR_W", "AIR_PUSH"):
        d[k] = two(*FX[k])
    d["AIR_R0"], d["AIR_R1"] = two(FX["AIR_R"][0][0], FX["AIR_R"][1][0]), two(FX["AIR_R"][0][1], FX["AIR_R"][1][1])
    for k in ("SPARK_LIFE", "FAN_SIDE", "PARRY_R", "DUST_R", "GROUND_R", "GROUND_DEEP", "GROUND_HIGH", "BURN_AHEAD", "BURN_SIDE", "BURN_BACK",
              "BURN_RISE", "BURN_WARP", "BURN_MAN_CM", "BURN_HEAT", "LIT", "WAVE_R", "W_VARY", "GRIT_OUT", "GRIT_UP", "GRIT_R",
              "TRAIL_FINE", "TRAIL_FIRE_CLEAR", "EYE_STREAK", "AURA_SPAN", "AURA_PAD", "GROUND_BILLOW", "GROUND_EARTH", "GROUND_TEAR", "GROUND_TOP",
              "SWOOSH_ARC"):
        for i, v in enumerate(FX[k]):
            d[k + str(i)] = _f(v)
    d["MAXN"], d["MAXD"], d["GN"], d["GRIT_I"] = str(max(FX["N"])), str(max(FX["DUST_N"])), str(FX["GROUND_N"]), str(FX["GRIT_N"])
    d["MAXSTAR"], d["STAR_NF"] = str(max(FX["STAR_N"])), "(ShockTier < 1.5 ? %s : (ShockTier < 2.5 ? %s : (ShockTier < 3.5 ? %s : (ShockTier < 4.5 ? %s : %s))))" % tuple(
        _f(float(max(v, 1))) for v in FX["STAR_N"])
    d["AURA_TAPS_I"], d["TRAIL_CUTS_I"], d["TRAIL_CUTS_F"] = str(FX["AURA_TAPS"]), str(FX["TRAIL_CUTS"]), _f(float(FX["TRAIL_CUTS"]))
    d["AURA_TAPS"] = _f(float(FX["AURA_TAPS"]))
    d["AURA_WEIGHT"] = _f(FX["AURA_TAPS"] * (1.0 - 0.5 * FX["AURA_FAR"]))          # what all its reads count together
    d["EDGE_TAPS_I"], d["EDGE_TAPS"], d["EDGE_HALF"] = str(FX["EDGE_TAPS"]), _f(float(FX["EDGE_TAPS"])), _f(0.5 * FX["EDGE_TAPS"])
    d["TURN"] = "%.10f" % TURN             # (six figures would put the far reads on the wrong pixel)
    d["GROUND_CM"] = _f(_cm_per_px())
    L = _look()
    for k, v in L.items():
        if k.startswith(("SYS_", "AURA_", "EYE_", "WOUND_", "HUD_")):
            if isinstance(v, tuple):
                for i, c in enumerate(v):
                    d["L_%s%d" % (k, i)] = _f(c)
            else:
                d["L_" + k] = _f(v)
    return d


TURN = math.pi * (3.0 - math.sqrt(5.0))        # the golden angle: a spiral that never lines up with itself


def _noise(out, p, seed, turned=False):
    """HLSL: `out`, three octaves of value noise at the float2 `p`. `turned`:
    each octave a radian and more round from the last, so the squares they are
    made of do not lie on one another."""
    at = p if not turned else "float2(dot(%s, float2(cos(0.6 + 1.1 * oc%s), -sin(0.6 + 1.1 * oc%s))), dot(%s, float2(sin(0.6 + 1.1 * oc%s), cos(0.6 + 1.1 * oc%s))))" % (p, out, out, p, out, out)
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
        }""" % {"o": out, "p": at, "s": seed}


def _fire_ramp_hlsl(t, deep, cold, mid, hot):
    """HLSL: _fire_ramp() of the float `t` between the four colours."""
    return ("(%(t)s < 0.25 ? lerp(%(d)s, %(c)s, 4.0 * %(t)s) : (%(t)s < 0.55 ? lerp(%(c)s, %(m)s, (%(t)s - 0.25) / 0.3) : lerp(%(m)s, %(h)s, saturate((%(t)s - 0.55) / 0.35))))"
            % {"t": t, "d": deep, "c": cold, "m": mid, "h": hot})


def _mask(out, thr, soft):
    """HLSL: `out`, 0..1, how far beyond `thr` cm the picture is here: over
    the pixel and its four neighbours, so a man's edge is not a stair, and
    over `soft` cm, so a floor or an arm is not cut in a line."""
    return """float %(o)s = 0.0;
    for (int j%(o)s = 0; j%(o)s < 5; j%(o)s++)
    {
        float2 Jo = j%(o)s == 0 ? float2(0.0, 0.0) : Dir8[max(j%(o)s - 1, 0)] * Spx;
        %(o)s += 0.2 * saturate((SceneTextureLookup(UV + Jo, 1, false).r - (%(t)s)) / %(s)s + 0.5);
    }""" % {"o": out, "t": thr, "s": soft}


def hlsl_air():
    """The scene, read through the ring of pushed air. Declares S, in place
    of the anime frame's plain read of it."""
    return r"""
// the picture behind the blow, bent by the ring of air it pushes out
float2 AirU = GetDefaultSceneTextureUV(Parameters, 14);
float2 AirV = GetViewportUV(Parameters);
float2 AirK = float2(ddx(AirU.x) / max(ddx(AirV.x), 1e-9), ddy(AirU.y) / max(ddy(AirV.y), 1e-9));   // the viewport's UV to the buffer's
float2 AirO = float2(0.0, 0.0);
if (ShockAge >= 0.0 && ShockTier > 1.5 && ShockTier < 3.5 && ShockAge < %(AIR_S)s)
{
    float AirA = View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w;
    float AirD = SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 1), 1, false).r;
    float2 Av = (AirV - float2(ShockX, ShockY)) * float2(AirA, 1.0) / max(ShockScale, 1e-6);
    // the ring stands round the blow's line: a circle from along it, thin from the side
    float As = saturate(length(float2(ShockDirX, ShockDirY)));
    float2 Aw = As > 0.001 ? float2(ShockDirX, ShockDirY) / As : float2(1.0, 0.0);
    float Ar = length(float2(dot(Av, Aw) / lerp(1.0, %(RING_THIN)s, As), dot(Av, float2(-Aw.y, Aw.x))));
    float Ak = ShockAge / %(AIR_S)s;
    float Aq = (Ar - lerp(%(AIR_R0)s, %(AIR_R1)s, 1.0 - (1.0 - Ak) * (1.0 - Ak))) / %(AIR_W)s;
    float Ab = -Aq * exp(-Aq * Aq) * 2.33 * %(AIR_PUSH)s * (1.0 - Ak) * (AirD > ShockDepth + %(AIR_BEYOND_CM)s ? 1.0 : 0.0);
    AirO = Av / max(length(Av), 1e-6) * Ab * max(ShockScale, 1e-6) / float2(AirA, 1.0);
    // and never read off a man, or he is drawn twice: all four pixels the filtered read below mixes are beyond him
    float2 AirG = GetDefaultSceneTextureUV(Parameters, 1) + (clamp(AirV + AirO, 0.001, 0.999) - AirV) * View.ViewSizeAndInvSize.xy * View.BufferSizeAndInvSize.zw;
    float AirN = 1e9;
    for (int a = 0; a < 4; a++)
        AirN = min(AirN, SceneTextureLookup(AirG + float2(a < 2 ? -0.5 : 0.5, (a == 0 || a == 2) ? -0.5 : 0.5) * View.BufferSizeAndInvSize.zw, 1, false).r);
    AirO *= AirN > ShockDepth + %(AIR_BEYOND_CM)s ? 1.0 : 0.0;
}
// (read filtered: between two pixels a point read steps, and the bend's lines went jagged)
float3 S = SceneTextureLookup(AirU + (clamp(AirV + AirO, 0.001, 0.999) - AirV) * (ShockAge >= 0.0 ? 1.0 : 0.0) * AirK, 14, true).rgb;
""" % _dict()


def hlsl_shock():
    """The dust, the light and the sparks of a blow. D, UV, VUV, Aspect,
    Dir8, Spx, AirU, AirV, AirK, ShadowD and Out already in scope."""
    d = _dict()
    d["GN_F"], d["GRIT_F"] = _f(float(FX["GROUND_N"])), _f(float(FX["GRIT_N"]))
    d["NOISE_G"] = _noise("Ng", "Gn", "ShockSeed")
    d["NOISE_H"] = _noise("Nlow", "(Gn + float2(0.0, %s))" % d["GROUND_TOP0"], "ShockSeed")
    d["NOISE_W"] = _noise("Nw", "(Gm / max(length(Gm), 1e-3) * 1.9 + 20.0)", "(ShockSeed + 6.0)")
    d["NOISE_C"] = _noise("Nc", "(Sv - Dir * 30.0 * ShockAge) / %s" % d["TEAR_PX"], "(ShockSeed + 3.0)")
    d["MASK"] = _mask("Sb", "ShockDepth - %s" % d["BEHIND_CM"], d["SOFT_CM"])
    d["MASK_G"] = _mask("Gb", "ShockDepth - %s" % d["GROUND_NEAR_CM"], d["GROUND_SOFT_CM"])
    return r"""
// 7e. a blow, realistic (Tools/look/real_fx.py): its light on what stands
// near, dust off the contact, a small hot flash, thin sparks -- pale ones
// thrown back at him who threw it when a guard stopped it, and a parry's
// ring and glint. A super hit also rolls a wave of dust and grit out over
// the ground, stands a ring of pressure round its line, and while his rage
// burns throws sparks of its colour. Figure px about the contact; never
// over a man well nearer than the one hit.
if (ShockAge >= 0.0 && ShockTier > 0.5 && ShockAge < %(LIFE)s)
{
    float Ks = max(ShockScale, 1e-6);
    float PxF = View.ViewSizeAndInvSize.w / Ks;                  // one screen pixel, in figure px
    float2 Sv = (VUV - float2(ShockX, ShockY)) * float2(Aspect, 1.0) / Ks;
    float2 Gv = (VUV - float2(ShockFootX, ShockFootY)) * float2(Aspect, 1.0) / Ks;
    float2 Dir = float2(ShockDirX, ShockDirY);
    float Life = %(LIFE)s;
    float K = ShockAge / Life;
    bool Guard = ShockTier > 3.5;
    bool Super = ShockTier > 2.5 && !Guard;
    bool Rage = Super && ShockEmber < 0.5 && Aura > 0.0;         // the finisher, his rage still lit
    float3 Hot = Guard ? %(GUARD_HOT)s : %(HOT)s;
    float3 Mid = Guard ? %(GUARD_MID)s : %(MID)s;
    float3 Cold = Guard ? %(GUARD_COLD)s : %(COLD)s;
    bool OnGround = Super && abs(Gv.x) < 1.5 * %(GROUND_R1)s && abs(Gv.y) < 90.0;
    bool AtBlow = dot(Sv, Sv) < %(REACH)s * %(REACH)s;
    float3 DustC = float3(0.0, 0.0, 0.0);
    if (OnGround || AtBlow)
    {
        // dust takes the light of the place it is in: eight reads round the
        // contact, one light for all of it, so a puff is not white over the
        // sky and black over a man
        float Lum = 0.0;
        for (int l = 0; l < 8; l++)
        {
            float2 Lp = clamp(float2(ShockX, ShockY) + float2(cos(0.78539816 * l), sin(0.78539816 * l)) * %(LIT_R)s * Ks / float2(Aspect, 1.0), 0.01, 0.99);
            Lum += 0.125 * dot(SceneTextureLookup(AirU + (Lp - AirV) * AirK, 14, true).rgb, float3(0.2126, 0.7152, 0.0722));
        }
        DustC = (ShockEmber > 0.5 ? %(SMOKE_COL)s : %(DUST_COL)s) * (%(LIT0)s + %(LIT1)s * saturate(%(LIT2)s * Lum));
    }
    if (OnGround)
    {
        %(MASK_G)s
        float Gman = 0.0;                                        // (how much of this pixel is a man)
        for (int m = 0; m < 5; m++)
        {
            float2 Mo = m == 0 ? float2(0.0, 0.0) : Dir8[max(m - 1, 0)] * Spx;
            Gman += SceneTextureLookup(UV + Mo, 13, false).r < SceneTextureLookup(UV + Mo, 1, false).r + 2.0 ? 0.2 : 0.0;
        }
        // its colour: half the dust's, half the ground's own round his feet
        float3 Earth = float3(0.0, 0.0, 0.0);
        for (int w = 0; w < 8; w++)
        {
            float2 Ep = clamp(float2(ShockFootX, ShockFootY) + float2(cos(0.78539816 * w + 0.4), sin(0.78539816 * w + 0.4) * %(GROUND_SQUASH)s) * 48.0 * Ks / float2(Aspect, 1.0), 0.01, 0.99);
            Earth += 0.125 * SceneTextureLookup(AirU + (Ep - AirV) * AirK, 14, true).rgb;
        }
        Earth = lerp(DustC, Earth * %(GROUND_EARTH1)s, %(GROUND_EARTH0)s);
        // a wave of dust off his feet, read at a few heights over the ground:
        // thickest at its front, thin behind it; then torn into billows by one
        // noise that grows with it, each billow lit from above
        float Eg = 1.0 - pow(1.0 - K, %(GROUND_OUT)s);
        float Rg = lerp(%(GROUND_R0)s, %(GROUND_R1)s, Eg);
        float Hg = lerp(%(GROUND_HIGH0)s, %(GROUND_HIGH1)s, Eg);
        float Tg = lerp(%(GROUND_DEEP0)s, %(GROUND_DEEP1)s, K);
        float2 Gm = float2(Gv.x, (Gv.y + 0.4 * Hg) / %(GROUND_SQUASH)s);
        %(NOISE_W)s
        float Rf = Rg * (0.74 + 0.52 * Nw);                      // (its front runs further some ways than others)
        float Dg = 0.0, Cg = 0.0;
        for (int g = 0; g < %(GN)s; g++)
        {
            float Gh = (g + 0.5) / %(GN_F)s;
            float2 Gp = float2(Gv.x, (Gv.y + Gh * Hg) / %(GROUND_SQUASH)s);     // the ground this height stands over
            float Gf = length(Gp) - Rf;
            float Gq = (Gf < 0.0 ? exp(Gf / Tg) : exp(-Gf * Gf / (%(GROUND_EDGE)s * Tg * Tg))) * (1.0 - Gh * Gh) * (7.0 / %(GN_F)s);
            // over a man, only what stands nearer than he does: the ring's far side goes behind his legs
            Gq *= 1.0 - Gman * (1.0 - saturate(1.0 + (D - (ShockDepth - Gp.y * %(GROUND_CM)s)) / %(GROUND_MAN_SOFT_CM)s));
            Dg += Gq;
            Cg += Gq * Gh;
        }
        Cg /= max(Dg, 1e-4);                                     // (how high the dust seen here stands, 0..1)
        float2 Gn = float2(Gm.x, Gm.y * %(GROUND_SQUASH)s * %(GROUND_BILLOW1)s) / Rg * %(GROUND_BILLOW0)s + float2(9.0, -1.2 * K);
        %(NOISE_G)s
        %(NOISE_H)s
        float Gt = smoothstep(%(GROUND_TEAR0)s, %(GROUND_TEAR1)s, Dg * (1.0 - %(GROUND_THIN)s * K) * (%(GROUND_TEAR2)s + %(GROUND_TEAR3)s * Ng));
        Out = lerp(Out, Earth * (0.58 + 0.62 * Cg + 0.50 * (Ng - 0.5) + %(GROUND_TOP1)s * (Nlow - Ng)), Gt * %(GROUND_A)s * pow(1.0 - K, %(GROUND_FADE)s) * saturate(%(FORM)s * K) * Gb);
        // grit, thrown up out of it; it lies where it falls
        float Gd = 0.0;
        for (int b = 0; b < %(GRIT_I)s; b++)
        {
            float B1 = frac(sin(b * 12.9898 + ShockSeed * 78.233 + 13.0 * 37.719) * 43758.5453);
            float B2 = frac(sin(b * 12.9898 + ShockSeed * 78.233 + 14.0 * 37.719) * 43758.5453);
            float B3 = frac(sin(b * 12.9898 + ShockSeed * 78.233 + 15.0 * 37.719) * 43758.5453);
            float B4 = frac(sin(b * 12.9898 + ShockSeed * 78.233 + 16.0 * 37.719) * 43758.5453);
            float Bu = lerp(%(GRIT_UP0)s, %(GRIT_UP1)s, B2);
            float Bt = min(ShockAge, 2.0 * Bu / %(GRIT_G)s);
            float Bb = ShockAge > Bt ? Bt : max(Bt - %(GRIT_S)s, 0.0);          // (smeared while it flies)
            float Ba = 6.2831853 * (b + B1) / %(GRIT_F)s;
            float Bv = lerp(%(GRIT_OUT0)s, %(GRIT_OUT1)s, B3);
            float2 Bp = float2(cos(Ba) * (8.0 + Bv * Bt), sin(Ba) * (8.0 + Bv * Bt) * %(GROUND_SQUASH)s - Bu * Bt + 0.5 * %(GRIT_G)s * Bt * Bt);
            float2 Bq = float2(cos(Ba) * (8.0 + Bv * Bb), sin(Ba) * (8.0 + Bv * Bb) * %(GROUND_SQUASH)s - Bu * Bb + 0.5 * %(GRIT_G)s * Bb * Bb);
            float Bh2 = saturate(dot(Gv - Bq, Bp - Bq) / max(dot(Bp - Bq, Bp - Bq), 1e-6));
            Gd = max(Gd, (1.0 - smoothstep(0.7, 1.3, length(Gv - Bq - (Bp - Bq) * Bh2) / max(lerp(%(GRIT_R0)s, %(GRIT_R1)s, B4), 1.1 * PxF))) * (0.4 + 0.6 * B4));
        }
        Out = lerp(Out, Earth * 0.42, Gd * %(GRIT_A)s * saturate(4.0 * (1.0 - K)) * Gb);
    }
    if (AtBlow)
    {
        %(MASK)s
        // the way it is thrown: along the blow, or back off a guard; the fan
        // opens as the blow points at the camera (Dir's length: 1 across it)
        float Side = saturate(length(Dir));
        float Sd = (Side > 0.001 ? atan2(ShockDirY, ShockDirX) : 0.0) + (Guard ? 3.14159265 : 0.0);
        float Fan = lerp(0.5, %(FAN)s, smoothstep(%(FAN_SIDE0)s, %(FAN_SIDE1)s, Side)) * 6.2831853;
        float3 FlashC = Guard ? Hot : (Rage ? lerp(%(FLASH_COL)s, ShadowD, 0.30) : %(FLASH_COL)s);
        float Fk = saturate(1.0 - ShockAge / %(FLASH_S)s);
        // its light on what stands near: more of their own colour, so a man
        // keeps his shade and no fog lies over him
        float Ln = %(LIGHT_A)s * saturate(1.0 - abs(D - ShockDepth) / %(LIGHT_CM)s) * Fk * Fk * exp(-dot(Sv, Sv) / (%(LIGHT_R)s * %(LIGHT_R)s));
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Out * FlashC * Ln));
        %(NOISE_C)s
        float Ec = 1.0 - (1.0 - K) * (1.0 - K);
        float Dc = 0.0;
        for (int c = 0; c < %(MAXD)s; c++)
        {
            if (c < %(DUST_N)s)
            {
                float C1 = frac(sin(c * 12.9898 + ShockSeed * 78.233 + 21.0 * 37.719) * 43758.5453);
                float C2 = frac(sin(c * 12.9898 + ShockSeed * 78.233 + 22.0 * 37.719) * 43758.5453);
                float Ca = Sd + (2.0 * C1 - 1.0) * Fan;
                float2 Cp = float2(cos(Ca), sin(Ca)) * %(DUST_GO)s * Ec * (0.25 + 0.75 * C2) - float2(0.0, %(DUST_RISE)s * K);
                float Cs = lerp(%(DUST_R0)s, %(DUST_R1)s, Ec) * (0.6 + 0.6 * C1);
                float Cq = saturate(1.0 - dot(Sv - Cp, Sv - Cp) / (Cs * Cs));
                Dc += Cq * Cq;
            }
        }
        float Dman = 0.0;                                        // (how much of this pixel is a man: the dust keeps off him)
        for (int q = 0; q < 5; q++)
        {
            float2 Qo = q == 0 ? float2(0.0, 0.0) : Dir8[max(q - 1, 0)] * Spx;
            Dman += SceneTextureLookup(UV + Qo, 13, false).r < SceneTextureLookup(UV + Qo, 1, false).r + 2.0 ? 0.2 : 0.0;
        }
        Out = lerp(Out, DustC * (0.78 + 0.44 * Nc), smoothstep(0.18, 1.15, Dc * (0.25 + 1.5 * Nc)) * %(DUST_A)s * (1.0 - K) * saturate(%(FORM)s * K) * Sb
                                                    * (1.0 - Dman * (1.0 - %(DUST_ON_MEN)s))
                                                    * (ShockEmber > 0.5 || Rage ? %(DUST_BLAST)s * smoothstep(0.15, 0.40, K) : 1.0));
        // light, added: the flash's hot core, the rings, then the sparks
        float3 Add = FlashC * %(FLASH_A)s * Fk * Fk * exp(-dot(Sv, Sv) / (%(FLASH_R)s * %(FLASH_R)s));
        if (Super && ShockAge < %(WAVE_S)s)
        {
            float Wk = ShockAge / %(WAVE_S)s;
            float2 Wy = Side > 0.001 ? Dir / length(Dir) : float2(1.0, 0.0);
            float Wl = length(float2(dot(Sv, Wy) / lerp(1.0, %(RING_THIN)s, Side), dot(Sv, float2(-Wy.y, Wy.x))));
            float Wq = (Wl - lerp(%(WAVE_R0)s, %(WAVE_R1)s, 1.0 - (1.0 - Wk) * (1.0 - Wk))) / max(%(WAVE_W)s * (1.0 - 0.5 * Wk), 1.2 * PxF);
            Add += FlashC * %(WAVE_A)s * (1.0 - Wk) * (1.0 - Wk) * (0.35 + 1.3 * Nc) * exp(-Wq * Wq);
        }
        if (ShockTier > 4.5 && ShockAge < %(PARRY_S)s)
        {
            float Pk = ShockAge / %(PARRY_S)s;
            float Pq = (length(Sv) - lerp(%(PARRY_R0)s, %(PARRY_R1)s, 1.0 - (1.0 - Pk) * (1.0 - Pk))) / max(%(PARRY_W)s * (1.0 - 0.6 * Pk), 1.2 * PxF);
            Add += Hot * %(PARRY_A)s * (1.0 - Pk) * (1.0 - Pk) * exp(-Pq * Pq);
            float Gk = saturate(1.0 - ShockAge / %(GLINT_S)s);
            float2 Gl = float2(0.94 * Sv.x + 0.34 * Sv.y, 0.94 * Sv.y - 0.34 * Sv.x);
            float Gw = max(%(GLINT_W)s, 1.1 * PxF);
            Add += Hot * Gk * (exp(-Gl.y * Gl.y / (Gw * Gw) - abs(Gl.x) / (0.34 * %(GLINT_L)s)) + exp(-Gl.x * Gl.x / (Gw * Gw) - abs(Gl.y) / (0.17 * %(GLINT_L)s)));
        }
        float Tk = saturate(1.0 - ShockAge / %(STAR_S)s);
        if (Tk > 0.0)
        {
            float Grow = 0.80 + 0.20 * saturate(ShockAge / 0.025);   // (all but full length on the frame the freeze holds)
            float Star = 0.0;                                    // (the brightest spike here: added up, they blotted out)
            for (int t = 0; t < %(MAXSTAR)s; t++)
            {
                if (t < %(STAR_N)s)
                {
                    float J1 = frac(sin(t * 12.9898 + ShockSeed * 78.233 + 31.0 * 37.719) * 43758.5453);
                    float J2 = frac(sin(t * 12.9898 + ShockSeed * 78.233 + 32.0 * 37.719) * 43758.5453);
                    float Ta = Sd + 1.5708 + 6.2831853 * (t + 0.6 * J1) / %(STAR_NF)s;
                    float Tl = %(STAR_L)s * ((t %% 2 == 0 ? 0.75 : 0.35) + 0.25 * J2) * Grow;
                    float2 Td = float2(cos(Ta), sin(Ta));
                    // (from a little out of the contact, so its middle keeps the flash's warmth)
                    float T0 = min(max(%(STAR_IN)s * Tl, 2.0 * %(STAR_W)s), 0.6 * Tl);
                    float Th = saturate((dot(Sv, Td) - T0) / (Tl - T0));
                    float Tq = length(Sv - Td * (T0 + (Tl - T0) * Th)) / max(%(STAR_W)s * (1.0 - Th), 0.9 * PxF);
                    Star = max(Star, (1.0 - 0.6 * Th) * exp(-Tq * Tq));
                }
            }
            Add += Hot * %(STAR_A)s * Tk * Star;
        }
        if (ShockAge < %(SNAP_S)s)
        {
            float Nk = ShockAge / %(SNAP_S)s;
            float Nq = (length(Sv) - lerp(%(SNAP_R0)s, %(SNAP_R1)s, 1.0 - (1.0 - Nk) * (1.0 - Nk))) / max(%(SNAP_W)s * (1.0 - 0.5 * Nk), 1.2 * PxF);
            Add += FlashC * %(SNAP_A)s * (1.0 - Nk) * (1.0 - Nk) * exp(-Nq * Nq);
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
                    float H4 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 4.0 * 37.719) * 43758.5453);
                    float H5 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 5.0 * 37.719) * 43758.5453);
                    bool Sr = Rage && H5 < %(RAGE_SHARE)s;
                    float2 Go = float2(cos(Sd + (2.0 * H1 - 1.0) * Fan), sin(Sd + (2.0 * H1 - 1.0) * Fan)) * %(SPEED)s * lerp(%(SPEED_MIN)s, 1.0, H2);
                    float2 Fr = float2(cos(6.2831853 * H4), sin(6.2831853 * H4)) * 0.5 * %(FROM_PX)s * H3;
                    float Tb = max(ShockAge - %(STREAK_S)s, 0.0);
                    float2 At = Fr + Go * (1.0 - exp(-%(DRAG)s * ShockAge)) / %(DRAG)s + float2(0.0, 0.5 * %(G)s * ShockAge * ShockAge);
                    float2 Bk = Fr + Go * (1.0 - exp(-%(DRAG)s * Tb)) / %(DRAG)s + float2(0.0, 0.5 * %(G)s * Tb * Tb);
                    float2 Sg = At - Bk;
                    float Hs = saturate(dot(Sv - Bk, Sg) / max(dot(Sg, Sg), 1e-6));
                    float Sq = length(Sv - Bk - Sg * Hs) / max(%(W)s * lerp(%(W_VARY0)s, %(W_VARY1)s, H4 * H4) * (0.45 + 0.55 * Hs), 1.2 * PxF);
                    float Heat = 1.0 - ShockAge / Sl;
                    float3 Sm = Sr ? ShadowD : Mid;
                    float3 Sc = Heat > 0.5 ? lerp(Sm, Hot, 2.0 * Heat - 1.0) : lerp(Sr ? %(RAGE_COLD)s : Cold, Sm, 2.0 * Heat);
                    Add += Sc * (exp(-Sq * Sq) + %(GLOW_A)s * exp(-Sq * Sq / (%(GLOW_W)s * %(GLOW_W)s))) * (0.25 + 0.75 * Hs) * saturate(3.0 * Heat) * saturate(0.1 + ShockAge / %(LIGHT_S)s);
                }
            }
        }
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Add * Sb));
    }
}
""" % d


def hlsl_fire():
    """HAWK FIST, realistic: the flame on the fist, and the fire a burning
    punch throws out of the contact. The FIRE_PARAMS, D, UV, VUV, Aspect and
    Out in scope; Saud's outline from the custom stencil (scene texture 25).
    Declares Dir8 and Spx, which every later step reads."""
    d = _dict()
    d["NOISE_F"] = _noise("Nq", "float2((Fp.x - Frun) / (2.2 * %s), Fp.y / (1.1 * %s))" % (d["FLAME_TEAR"], d["FLAME_TEAR"]), "5.0")
    d["NOISE_G"] = _noise("Nq2", "float2((Fp.x - 1.7 * Frun) / %s, Fp.y / (0.7 * %s))" % (d["FLAME_TEAR"], d["FLAME_TEAR"]), "6.0")
    d["NOISE_1"] = _noise("Bn1", "float2(Bv.x, Bv.y + Bg) / %s" % d["BURN_WCELL"], "(BurnSeed + 1.0)")
    d["NOISE_2"] = _noise("Bn2", "(float2(Bv.x, Bv.y + Bg) / %s + float2(31.0, 17.0))" % d["BURN_WCELL"], "(BurnSeed + 2.0)")
    d["NOISE_3"] = _noise("Bn3", "(Bc * Bm + 40.0)", "(BurnSeed + 3.0)")
    d["NOISE_4"] = _noise("Bn4", "(Bc * Bm2 + float2(11.0, 23.0))", "(BurnSeed + 4.0)")
    d["NOISE_5"] = _noise("Bn5", "float2(Bq.x, Bq.y + 2.2 * Bg) / %s" % d["BURN_TEAR"], "(BurnSeed + 5.0)")
    d["MASK"] = _mask("Bb", "BurnDepth - %s" % d["BEHIND_CM"], d["SOFT_CM"])
    d["RAMP_F"] = _fire_ramp_hlsl("Ft", d["FIRE_DEEP"], d["FIRE_COLD"], d["FIRE_MID"], d["FIRE_HOT"])
    d["RAMP_B"] = _fire_ramp_hlsl("Heat", "BDeep", "BCold", "BMid", "BHot")
    return r"""
// 8. HAWK FIST, realistic (Tools/look/real_fx.py): tongues of flame off the
// back of the fist, red to yellow, and their light on what is round it; and
// where a burning punch lands, fire thrown out of the contact along the punch
const float2 Dir8[8] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),       // (every step after this reads it)
                         float2(0.7071,0.7071), float2(-0.7071,0.7071),
                         float2(0.7071,-0.7071), float2(-0.7071,-0.7071) };
float2 Spx = View.BufferSizeAndInvSize.zw;                  // one buffer px, in buffer UV
if (FireHeat > 0.0)
{
    float2 Fd = float2(FireDirX, FireDirY);
    float2 Fv = (VUV - float2(FireX, FireY)) * float2(Aspect, 1.0) / max(FireScale, 1e-6);
    float2 Fp = float2(dot(Fv, Fd), dot(Fv, float2(-Fd.y, Fd.x)));
    // two layers of noise running out along it, the finer the faster
    float Frun = %(FLAME_RUN)s * FireTime;
    %(NOISE_F)s
    %(NOISE_G)s
    float Fu = (Fp.x + %(FLAME_ROOT)s) / (%(FLAME_LEN)s * FireHeat + %(FLAME_ROOT)s);
    float Fus = saturate(Fu);
    float Fw = %(FLAME_W)s * FireHeat * pow(saturate(1.0 - Fu), 0.55) * smoothstep(-0.25, 0.2, Fu);
    float Fy = abs(Fp.y + (Nq - 0.5) * %(FLAME_SWAY)s * Fus) / max(Fw, 1e-6);
    float Fi = saturate(saturate(1.0 - Fy * Fy) * 1.3 - Fus * (1.9 * Nq2 + 0.15)) * smoothstep(-0.25, -0.05, Fu) * (1.0 - smoothstep(0.9, 1.0, Fu));
    float Ft = saturate(pow(max(Fi, 0.0), 1.5) * (1.15 - 0.65 * Fus) * (0.55 + 0.9 * Nq2));
    float3 Fc = %(RAMP_F)s;
    float3 Fg = %(FIRE_MID)s * (%(FLAME_GLOW_A)s * FireHeat * exp(-dot(Fv, Fv) / (%(FLAME_GLOW_R)s * %(FLAME_GLOW_R)s)));
    // its light on the hand and the arm it burns behind
    float Fl = %(FLAME_LIGHT)s * FireHeat * saturate(1.0 - abs(D - FireDepth) / %(FLAME_LIGHT_CM)s) * exp(-dot(Fv, Fv) / (%(FLAME_LIGHT_R)s * %(FLAME_LIGHT_R)s));
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Out * float3(1.0, 0.50, 0.18) * Fl));
    // behind the hand, over the pixel and its four neighbours: read at the
    // pixel alone, the hand's edge stayed as dark as the wall behind it, in
    // steps. And hardly over Saud himself: his forearm lies behind the fist,
    // and the arm was see-through
    float Fo = 0.0;          // behind it
    float Fm = 0.0;          // what of the flame it may take
    float Fo0 = 0.0;         // (both at the pixel itself)
    float Fm0 = 0.0;
    for (int f = 0; f < 5; f++)
    {
        float2 Fj = (f == 0 ? float2(0.0, 0.0) : Dir8[max(f - 1, 0)]) * Spx;
        float Fok = smoothstep(%(FLAME_BEHIND_CM)s, %(FLAME_FULL_CM)s, SceneTextureLookup(UV + Fj, 1, false).r - FireDepth);
        float Fmk = Fok * (abs(SceneTextureLookup(UV + Fj, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? %(FLAME_ON_SAUD)s : 1.0);
        if (f == 0) { Fo0 = Fok; Fm0 = Fmk; }
        Fo += 0.2 * Fok;
        Fm += 0.2 * Fmk;
    }
    // (a pixel behind takes all it may, and his edge's pixel half way to its
    // neighbour's: taken as the mean alone, the sky in those pixels showed
    // round his face and knuckles as a pale fringe)
    Fo = max(Fo, Fo0);
    Fm = saturate(Fm0 + %(FLAME_EDGE)s * max(Fm - Fm0, 0.0));
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Fg * Fo));
    // the flame laid over, not screened (a screen washed it out on a bright
    // sky to a white candle), and hardly over Saud himself: his forearm lies
    // behind the fist, and the arm was see-through
    Out = lerp(Out, Fc, %(FLAME_A)s * smoothstep(0.0, 0.35, Fi) * Fm);
}
if (BurnAge >= 0.0 && BurnAge < %(BURN_S)s)
{
    float2 Bv = (VUV - float2(BurnX, BurnY)) * float2(Aspect, 1.0) / max(BurnScale, 1e-6);
    float Bl = length(Bv);
    if (Bl < %(BURN_BOUND)s)
    {
        %(MASK)s
        float Bk = BurnAge / %(BURN_S)s;
        // fire, or the rage finisher's blast in his rage's colours
        bool Blast = BurnRage > 0.5;
        float3 BDeep = Blast ? %(BLAST_DEEP)s : %(FIRE_DEEP)s;
        float3 BCold = Blast ? %(BLAST_COLD)s : %(FIRE_COLD)s;
        float3 BMid = Blast ? ShadowD : %(FIRE_MID)s;
        float3 BHot = Blast ? %(BLAST_HOT)s : %(FIRE_HOT)s;
        float Be = 1.0 - exp(-%(BURN_OUT)s * (BurnAge + %(BURN_LEAD)s));
        float Bg = 60.0 * BurnAge;
        // the punch on the screen: its length is how side-on it is (0: at the
        // camera, and the fire opens all round)
        float Bf = saturate(length(float2(BurnDirX, BurnDirY)));
        float2 Bu = Bf > 0.001 ? float2(BurnDirX, BurnDirY) / Bf : float2(0.0, -1.0);
        // what has left the fist rises, and the air winds it, more as it ages
        %(NOISE_1)s
        %(NOISE_2)s
        float2 Bq = float2(Bv.x, Bv.y + lerp(%(BURN_RISE0)s, %(BURN_RISE1)s, Bk) * Bk * clamp(Bl / 30.0, 0.2, 1.0))
                  + 2.0 * lerp(%(BURN_WARP0)s, %(BURN_WARP1)s, min(1.0, 1.5 * Bk)) * (float2(Bn1, Bn2) - 0.5);
        float Br = length(Bq) + 1e-4;
        float2 Bc = Bq / Br;
        // how far it reaches this way: far ahead of the fist, less beside it, hardly behind
        float Bd = dot(Bc, Bu);
        float Bs = lerp(%(BURN_SIDE0)s, %(BURN_SIDE1)s, Be);
        float Bt = Bd > 0.0 ? lerp(Bs, lerp(Bs, lerp(%(BURN_AHEAD0)s, %(BURN_AHEAD1)s, Be), Bf), pow(saturate(Bd), 2.2))
                            : lerp(Bs, lerp(Bs, lerp(%(BURN_BACK0)s, %(BURN_BACK1)s, Be), Bf), pow(saturate(-Bd), 0.8));
        // tongues drawn out the way they go, over a churning core
        float Bwent = Br - %(BURN_FLOW)s * (BurnAge + %(BURN_LEAD)s);
        float Bm = %(BURN_K)s + Bwent / %(BURN_LR)s;
        float Bm2 = %(BURN_FIL)s + Bwent / %(BURN_FIL_LR)s;
        %(NOISE_3)s
        %(NOISE_4)s
        %(NOISE_5)s
        float Bh = saturate(1.0 - Br / (Bt * (0.40 + 1.15 * Bn3)));
        // (licks all the way in met at one point, a star in the middle of the fire)
        float Blick = lerp(Bn5, Bn4, smoothstep(0.15, 0.60, Br / Bt));
        // what is there: the body licked into tongues, holed toward its tips, eaten as it ages
        float Bi = saturate(pow(Bh, 0.6) * (0.50 + 1.00 * Blick) - %(BURN_HOLE)s * (1.0 - Bh) * Bn5 + 0.7 * (Bn5 - 0.5) * Bh - %(BURN_ERO)s * pow(Bk, 1.25));
        // how hot: along the middle of each lick, at the contact, and while young
        float Bvein = 1.0 - abs(2.0 * Blick - 1.0);
        float Heat = saturate((pow(Bi, 1.4) * (0.35 + 0.65 * Bvein * Bvein) + 0.45 * saturate(1.0 - Br / (0.55 * Bt)) * Bn5 * (1.0 - Bk)) * (%(BURN_HEAT0)s - %(BURN_HEAT1)s * Bk));
        float3 Fire = %(RAMP_B)s;
        // its light on what stands near it
        float Bn = saturate(1.0 - abs(D - BurnDepth) / %(BURN_LIGHT_CM)s) * pow(saturate(1.0 - 1.4 * Bk), 1.5) * exp(-Bl * Bl / (%(BURN_LIGHT_R)s * %(BURN_LIGHT_R)s));
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Out * (Blast ? ShadowD : float3(1.0, 0.50, 0.18)) * %(BURN_LIGHT)s * Bn));
        // the man it is on: no tongues over him, only its heat (fire drawn
        // across his face painted it out). Only his own pixels, and his last
        // one less than the rest: read as a mean, the sky beside him got none
        // of the fire, a pale rim round his head
        float Mc = saturate((BurnDepth + %(BURN_MAN_CM0)s - D) / %(BURN_MAN_CM1)s);
        float Man = 0.2 * Mc;
        for (int h = 1; h < 5; h++)
            Man += 0.2 * saturate((BurnDepth + %(BURN_MAN_CM0)s - SceneTextureLookup(UV + Dir8[h - 1] * Spx, 1, false).r) / %(BURN_MAN_CM1)s);
        Man = min(Man * Man * Man * Man, Mc);
        float Smoke = saturate(pow(Bh, 0.6) * (0.3 + 1.1 * Bn5) - 0.15) * min(1.0, 3.0 * Bk) * (1.0 - Bk) * (Blast ? 0.0 : %(BURN_SMOKE)s);
        Out = lerp(Out, 0.62 * %(SMOKE_COL)s, Smoke * Bb * (1.0 - Man));
        float Balpha = smoothstep(0.0, %(BURN_EDGE)s, Bi) * (1.0 - %(BURN_FADE)s * smoothstep(0.45, 1.0, Bk));
        Out = lerp(Out, Fire, Balpha * (1.0 - Man) * Bb);
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(BMid * (%(BURN_ON_MAN)s * saturate(1.0 - Br / Bt) * (1.0 - Bk) * Man * Bb)));
        float Bo = saturate(1.0 - 1.3 * Bk);
        float3 Ba = BMid * %(BURN_GLOW)s * Bo * Bo * exp(-Bl * Bl / (%(BURN_GLOW_R)s * %(BURN_GLOW_R)s))
                  + BHot * saturate(1.0 - 3.0 * Bk) * exp(-Bl * Bl / (%(BURN_CORE_R)s * %(BURN_CORE_R)s));
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(Ba * Bb * (1.0 - Man * (1.0 - %(BURN_ADD_MAN)s))));
    }
}
""" % d


def hlsl_power():
    """Saud's rage and his eyes, realistic. The POWER_PARAMS, D, UV, VUV,
    Aspect, Dir8, Spx, SystemD, IceD, ShadowD and Out in scope; his outline
    from the custom stencil (scene texture 25). Declares SelfC, how much of
    this pixel is him, which the System's steps read."""
    d = _dict()
    d["NOISE_A"] = _noise("Na", "float2(Av.x, Av.y + AuraTime * %s * 1.6) / %s" % (d["L_AURA_RISE"], d["AURA_CELL"]), "9.0", True)
    d["NOISE_B"] = _noise("Nb", "float2(Av.x / (0.45 * %s), (Av.y + AuraTime * %s * 2.6) / (0.62 * %s))" % (d["AURA_CELL"], d["L_AURA_RISE"], d["AURA_CELL"]), "12.0", True)
    d["MASK"] = _mask("Ab", "AuraDepth - %s" % d["BEHIND_CM"], d["AURA_SOFT_CM"])
    d["MASK_E"] = _mask("Eb", "EyeDepth - %s" % d["L_EYE_BEHIND_CM"], d["EYE_SOFT_CM"])
    return r"""
// 8c. Saud's rage, realistic (Tools/look/real_fx.py): light that burns off
// his outline in torn, rising wisps and lies along his own edge; and his
// eyes, a glow and a flare. Never on him but for that edge, never on a man
// nearer the camera
float2 VtoB = View.ViewSizeAndInvSize.xy * View.BufferSizeAndInvSize.zw;
float SelfC = 0.0;
if (Aura > 0.0 || SysPillarAge >= 0.0 || SysBurstAge >= 0.0 || SysRankAge >= 0.0 || TrailAge >= 0.0)
{
    for (int q = 0; q < 5; q++)
        SelfC += abs(SceneTextureLookup(UV + (q == 0 ? float2(0.0, 0.0) : Dir8[max(q - 1, 0)]) * Spx, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.2 : 0.0;
}
if (Aura > 0.0 && AuraScale > 0.0)
{
    float2 Av = (VUV - float2(AuraX, AuraY)) * float2(Aspect, 1.0) / AuraScale;
    float2 Box = float2(%(L_AURA_BOX0)s + %(AURA_PAD0)s, %(L_AURA_BOX1)s + %(AURA_PAD1)s);
    if (abs(Av.x) < Box.x && abs(Av.y) < Box.y)
    {
        // (the stencil is his outline through any man in front of him too, so his own edge is masked as the wisps are)
        %(MASK)s
        // (and the light dies away before the box's sides, so a long reach is never cut on a straight line)
        Ab *= (1.0 - smoothstep(Box.x - %(AURA_FADE)s, Box.x, abs(Av.x))) * (1.0 - smoothstep(Box.y - %(AURA_FADE)s, Box.y, abs(Av.y)));
        if (SelfC < 0.999)
        {
            %(NOISE_A)s
            %(NOISE_B)s
            float Wd = %(L_AURA_PX)s * %(AURA_REACH)s * Aura * (0.30 + 2.0 * Na * Na);
            float Near = 0.0;
            // his outline, on a spiral, the far reads counting less: every read its own small step, no ring of them a copy of him
            for (int k = 0; k < %(AURA_TAPS_I)s; k++)
            {
                float Uk = (k + 0.5) / %(AURA_TAPS)s;
                float2 Off = float2(cos(%(TURN)s * k), sin(%(TURN)s * k) + %(L_AURA_LIFT)s) * lerp(%(AURA_SPAN0)s, %(AURA_SPAN1)s, Uk) * Wd * AuraScale / float2(Aspect, 1.0);
                Near += abs(SceneTextureLookup(UV + Off * VtoB, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 1.0 - %(AURA_FAR)s * Uk : 0.0;
            }
            Near = saturate(2.0 * Near / %(AURA_WEIGHT)s);
            float Wisp = smoothstep(0.02, 0.85, Near * (0.40 + 1.25 * Nb)) * Ab * (1.0 - SelfC);
            float3 AuraC = lerp(ShadowD, IceD, smoothstep(0.55, 1.05, Near * (0.7 + 0.6 * Nb)) * %(L_AURA_CORE_MIX)s);
            Out = lerp(Out, AuraC, Wisp * %(AURA_COVER)s * min(1.0, 0.55 + 0.45 * Aura));
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(ShadowD * %(AURA_LIGHT)s * Wisp));
        }
        if (SelfC > 0.0)
        {
            // (spread over a disc: on two rings it was five flat stripes along his leg)
            float Edge = 0.0;
            for (int m = 0; m < %(EDGE_TAPS_I)s; m++)
            {
                float2 Om = float2(cos(%(TURN)s * m), sin(%(TURN)s * m)) * sqrt((m + 0.5) / %(EDGE_TAPS)s) * %(AURA_RIM_PX)s * AuraScale / float2(Aspect, 1.0);
                Edge += abs(SceneTextureLookup(UV + Om * VtoB, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.0 : 1.0;
            }
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(ShadowD * pow(saturate(Edge / %(EDGE_HALF)s), %(EDGE_FALL)s) * %(AURA_RIM)s * Aura * SelfC * Ab));
        }
    }
}
if (Aura > 0.0 && EyeScale > 0.0)
{
    float Grow = 0.6 + 0.4 * saturate(Aura);
    float PxE = View.ViewSizeAndInvSize.w / EyeScale;
    float2 Mv = (VUV - 0.5 * float2(EyeX0 + EyeX1, EyeY0 + EyeY1)) * float2(Aspect, 1.0) / EyeScale;
    if (dot(Mv, Mv) < 60.0 * 60.0)
    {
        %(MASK_E)s
        for (int e = 0; e < 2; e++)
        {
            float2 Ev = (VUV - (e == 0 ? float2(EyeX0, EyeY0) : float2(EyeX1, EyeY1))) * float2(Aspect, 1.0) / EyeScale;
            float Rh = %(L_EYE_HALO)s * Grow * 1.25;
            float Rc = max(%(L_EYE_CORE)s * Grow, 1.2 * PxE);
            float Rf = max(0.55 * %(L_EYE_FLARE_W)s * Grow, PxE);
            float Ew = exp(-dot(Ev, Ev) / (Rc * Rc)) + %(EYE_STREAK0)s * exp(-Ev.y * Ev.y / (Rf * Rf) - abs(Ev.x) / (%(EYE_STREAK1)s * %(L_EYE_FLARE)s * Grow));
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate((ShadowD * 0.75 * exp(-dot(Ev, Ev) / (Rh * Rh)) + IceD * Ew) * Eb));
        }
    }
}
""" % d


# the trail of a heavy blow that is not a burning punch's, as the C++ takes it
TRAIL_LIGHT_HLSL = r"""        else
        {
            // streaked along the way it went, as a fast limb smears: evenly lit it was a neon tube
            %(NOISE_V)s
            float Tg = exp(-Te * Te / (%(TRAIL_GLOW)s * %(TRAIL_GLOW)s));
            float Tm = Tdist / max(%(TRAIL_CORE)s * Tw, 0.8 * TPf);
            Out = lerp(Out, SystemD, saturate(%(TRAIL_A)s * exp(-Te * Te) * (0.15 + 1.7 * Nt3 * Nt3 * 1.6)) * TAl * Tshow);
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate((IceD * %(TRAIL_HOT)s * exp(-Tm * Tm) + SystemD * (0.04 + 0.45 * saturate(Out)) * Tg) * TAl * Tshow));
        }
"""

# ... and the comic's (system()'s swoosh line for line)
TRAIL_SWOOSH_HLSL = r"""        else
        {
            // the comic's swoosh: the path's own turn says which side is outside
            float Kturn = (Tq[2].x - Tq[0].x) * (Tq[5].y - Tq[2].y) - (Tq[2].y - Tq[0].y) * (Tq[5].x - Tq[2].x) < 0.0 ? -1.0 : 1.0;
            float Ko = -Kturn * Tsd * Tdist;
            float Ks = saturate(Tsh / max(Keep, 1e-6));
            float Kthin = 0.35 + 0.65 * saturate(Keep);
            float Klive = Tsh < Keep ? 1.0 : 0.0;
            float Kw = %(SWOOSH_W)s * Kthin * pow(max(sin(3.14159265 * pow(max(Ks, 1e-6), %(SWOOSH_G)s)), 0.0), 0.8) * Klive;
            float Kr = max(length(Tp - Tq[0]) - %(L_SYS_TRAIL_CLEAR)s, 0.0);
            float Kb = min(Kw, 0.9 * Kr);
            float Kc = saturate((Kb - Ko) / TPf + 0.5) * saturate((Ko + %(SWOOSH_IN)s * Kb) / TPf + 0.5) * saturate(Kb / TPf);
            float Ku = saturate((Ks - %(SWOOSH_ARC0)s) / (%(SWOOSH_ARC1)s - %(SWOOSH_ARC0)s));
            float Ka = min(%(SWOOSH_ARC_W)s * Kthin * sin(3.14159265 * Ku), 0.5 * Kr) * Klive;
            Kc = max(Kc, saturate((Ka - abs(Ko - Kw - %(SWOOSH_OUT)s)) / TPf + 0.5) * saturate(Ka / (0.5 * TPf)));
            Out = lerp(Out, %(SWOOSH_COL)s, Kc * %(SWOOSH_A)s * saturate(3.0 * Left) * Tshow);
        }
"""


def hlsl_system(swoosh=None):
    """The System's events and the trail, realistic. The SYS_PARAMS; D, UV,
    VUV, Aspect, Fighter, Dir8, Spx, VtoB, SelfC and the palette in scope.
    `swoosh`: the comic's trail for the light one (None: the look's SWOOSH)."""
    d = _dict()
    swoosh = _look()["SWOOSH"] > 0.5 if swoosh is None else swoosh
    d["ON_HIM"] = d["SWOOSH_ON_HIM" if swoosh else "TRAIL_ON_HIM"]
    d["SWOOSH_G"] = _f(math.log(0.5) / math.log(FX["SWOOSH_PEAK"]))
    d["SWOOSH_COL"] = _f3(FX["SWOOSH_COL"])
    d["NOISE_P"] = _noise("Np1", "float2(Pv.x / 7.0, (Pv.y + %s * SysPillarAge) / 70.0)" % d["L_SYS_PILLAR_RISE"], "21.0")
    d["NOISE_Q"] = _noise("Np2", "float2(Pv.x / 2.2, (Pv.y + 1.3 * %s * SysPillarAge) / 26.0)" % d["L_SYS_PILLAR_RISE"], "22.0")
    d["NOISE_R"] = _noise("Nr", "(Rv / max(Ar, 1e-3) * 2.6 + float2(9.0, 9.0 - 2.0 * RAge))", "(31.0 + r)")
    d["NOISE_W"] = _noise("Nw", "float2(Tsh * %s * 0.8 - Trun * 1.3, 40.5)" % d["TRAIL_FIRE_N"], "9.0")
    d["NOISE_T"] = _noise("Nt1", "float2(Tsh * %s - Trun, Toff / %s + 40.0)" % (d["TRAIL_FIRE_N"], d["TRAIL_TEAR"]), "7.0")
    d["NOISE_V"] = _noise("Nt3", "float2(Tsh * %s + 3.0, Tsd * Tdist / %s + 40.0)" % (d["TRAIL_FINE0"], d["TRAIL_FINE1"]), "6.0")
    d["NOISE_U"] = _noise("Nt2", "float2(Tsh * 2.1 * %s - 1.6 * Trun, Toff / (0.5 * %s) + 40.0)" % (d["TRAIL_FIRE_N"], d["TRAIL_TEAR"]), "8.0")
    d["RAMP_T"] = _fire_ramp_hlsl("Tz", d["FIRE_DEEP"], d["FIRE_COLD"], d["FIRE_MID"], d["FIRE_HOT"])
    d["MASK"] = _mask("SysB", "SysDepth - %s" % d["L_SYS_BEHIND_CM"], d["SYS_SOFT_CM"])
    d["MASK_G"] = _mask("GateB", "SysFlashDepth - %s" % d["L_SYS_GATE_BEHIND_CM"], d["GATE_SOFT_CM"])
    d["MASK_T"] = _mask("TrailB", "TrailDepth - %s" % d["BEHIND_CM"], d["SOFT_CM"])
    d["LIGHT"] = (TRAIL_SWOOSH_HLSL if swoosh else TRAIL_LIGHT_HLSL) % d
    return r"""
// 8d. the System's events, realistic (Tools/look/real_fx.py): the same
// colours, sizes and lengths, as light -- a column with soft sides and
// streaks rising in it, rings with a wake, a lens star at a gate. Never on
// him (his own edge is lit instead) and never on a man beside him
if (SysScale > 0.0 && (SysPillarAge >= 0.0 || SysBurstAge >= 0.0 || SysRankAge >= 0.0))
{
    %(MASK)s
    float SysShow = SysB * (1.0 - SelfC) * ((Fighter && D < SysDepth + %(L_SYS_FIGHTER_BEHIND_CM)s) ? 0.0 : 1.0);
    float SysPf = View.ViewSizeAndInvSize.w / SysScale;           // one screen pixel, in figure px
    // a level: the pillar rising from the ground round him
    if (SysPillarAge >= 0.0 && SysPillarAge < %(L_SYS_PILLAR_S)s)
    {
        float2 Pv = (VUV - float2(SysFootX, SysFootY)) * float2(Aspect, 1.0) / SysScale;
        float Up = saturate(SysPillarAge / %(L_SYS_PILLAR_UP_S)s);
        float Ph = %(L_SYS_PILLAR_H)s * (1.0 - (1.0 - Up) * (1.0 - Up)) + 1e-3;
        float Gone = saturate((%(L_SYS_PILLAR_S)s - SysPillarAge) / %(L_SYS_PILLAR_OUT_S)s);
        float Pw = %(L_SYS_PILLAR_W)s * (0.35 + 0.65 * Gone);
        float2 Pr = float2(%(L_SYS_PILLAR_BASE0)s, %(L_SYS_PILLAR_BASE0)s * %(L_SYS_PILLAR_BASE1)s) * Pw;
        %(NOISE_P)s
        %(NOISE_Q)s
        float Ends = (1.0 - smoothstep(0.30 * Ph, Ph, -Pv.y)) * (1.0 - smoothstep(-2.0, 0.55 * Pr.y, Pv.y));
        float Shaft = exp(-Pv.x * Pv.x / (0.36 * Pw * Pw)) * Ends * (0.35 + 1.15 * Np1);
        float Pool = exp(-1.9 * dot(Pv / Pr, Pv / Pr));
        float White = %(PILLAR_STREAK)s * smoothstep(0.60, 0.80, Np2) * exp(-Pv.x * Pv.x / (0.5625 * Pw * Pw)) * Ends
                    + %(PILLAR_CORE)s * exp(-Pv.x * Pv.x / (0.04 * Pw * Pw)) * Ends;
        Out = lerp(Out, SystemD, clamp(%(PILLAR_COVER)s * %(L_SYS_PILLAR_A)s * Shaft, 0.0, 0.80) * Gone * SysShow);
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate((SystemD * (%(PILLAR_POOL)s * Pool + 0.30 * Shaft) + IceD * White) * Gone * SysShow));
    }
    // a skill's ring off his middle, then a rank's, wider and slower
    float2 Rv = (VUV - float2(SysX, SysY)) * float2(Aspect, 1.0) / SysScale;
    float Ar = length(Rv);
    for (int r = 0; r < 2; r++)
    {
        float RAge = r == 0 ? SysBurstAge : SysRankAge;
        float RLife = r == 0 ? %(L_SYS_BURST_S)s : %(L_SYS_RANK_S)s;
        if (RAge >= 0.0 && RAge < RLife)
        {
            float Rt = RAge / RLife;
            float Re3 = 1.0 - (1.0 - Rt) * (1.0 - Rt) * (1.0 - Rt);
            float Rr = r == 0 ? lerp(%(L_SYS_BURST_R0)s, %(L_SYS_BURST_R1)s, Re3) : lerp(%(L_SYS_RANK_R0)s, %(L_SYS_RANK_R1)s, Re3);
            float Rw = r == 0 ? lerp(%(L_SYS_BURST_W0)s, %(L_SYS_BURST_W1)s, Rt) : lerp(%(L_SYS_RANK_W0)s, %(L_SYS_RANK_W1)s, Rt);
            bool RHawk = r == 0 && SysBurstHawk > 0.5;
            float3 Rc1 = RHawk ? ShadowD : SystemD;
            float3 Rc2 = RHawk ? EmberD : IceD;
            float Rd = Ar - Rr;
            %(NOISE_R)s
            float Rq = Rd / max(0.50 * Rw, 1.3 * SysPf);
            float Ri = Rd / max(0.20 * Rw, 0.9 * SysPf);
            float Wake = (Rd < 0.0 ? exp(Rd / (1.6 * Rw + 0.16 * Rr)) : exp(-Rd * Rd / (0.25 * Rw * Rw))) * (0.25 + 1.2 * Nr);
            float Rf = (1.0 - Rt * Rt) * SysShow;
            // (uneven round it, as light is: an even one is a drawn hoop)
            Out = lerp(Out, Rc1, clamp(%(RING_BAND)s * exp(-Rq * Rq) * (0.45 + 1.1 * Nr) + %(RING_WAKE)s * Wake, 0.0, 0.92) * Rf);
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate((Rc2 * %(RING_CORE)s * exp(-Ri * Ri) * (0.40 + 1.2 * Nr) + Rc1 * 0.25 * Wake) * Rf));
        }
    }
    // a skill's light on his own edge
    if (SysBurstAge >= 0.0 && SysBurstAge < %(L_SYS_RIM_S)s && SelfC > 0.0 && abs(Rv.x) < %(L_AURA_BOX0)s && abs(Rv.y) < %(L_AURA_BOX1)s)
    {
        float Edge = 0.0;
        for (int m = 0; m < %(EDGE_TAPS_I)s; m++)
        {
            float2 Om = float2(cos(%(TURN)s * m), sin(%(TURN)s * m)) * sqrt((m + 0.5) / %(EDGE_TAPS)s) * %(RIM_PX)s * SysScale / float2(Aspect, 1.0);
            Edge += abs(SceneTextureLookup(UV + Om * VtoB, 25, false).r - %(L_AURA_STENCIL)s) < 0.5 ? 0.0 : 1.0;
        }
        float3 RimC = SysBurstHawk > 0.5 ? EmberD : lerp(SystemD, IceD, %(L_SYS_RIM_MIX)s);
        Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(RimC * pow(saturate(Edge / %(EDGE_HALF)s), %(EDGE_FALL)s) * (1.0 - SysBurstAge / %(L_SYS_RIM_S)s) * %(RIM_A)s * SelfC * SysB));
    }
}
// a gate opened: a lens star and a ring of light at its point
if (SysFlashAge >= 0.0 && SysFlashAge < %(L_SYS_FLASH_S)s && SysFlashScale > 0.0)
{
    %(MASK_G)s
    float2 Lv2 = (VUV - float2(SysFlashX, SysFlashY)) * float2(Aspect, 1.0) / SysFlashScale;
    float Lr = length(Lv2);
    float LPf = View.ViewSizeAndInvSize.w / SysFlashScale;
    float Gk = SysFlashAge < %(L_SYS_FLASH_HOLD_S)s ? SysFlashAge / %(L_SYS_FLASH_HOLD_S)s
                                                    : 1.0 - (SysFlashAge - %(L_SYS_FLASH_HOLD_S)s) / (%(L_SYS_FLASH_S)s - %(L_SYS_FLASH_HOLD_S)s);
    float Gt = SysFlashAge / %(L_SYS_FLASH_S)s;
    float Lg2 = lerp(%(L_SYS_FLASH_RING0)s, %(L_SYS_FLASH_RING1)s, 1.0 - (1.0 - Gt) * (1.0 - Gt));
    float Ld = Lr - Lg2;
    float Lb = Ld / max(0.6 * (%(L_SYS_FLASH_RING_W)s * (1.0 - Gt) + 1.0), 1.3 * LPf);
    float Lw = Ld < 0.0 ? exp(Ld / (0.13 * Lg2 + 2.0)) : 0.0;
    float Rg = %(L_SYS_FLASH_PX)s * max(Gk, 1e-3);
    float Star = 0.0, Halo = 0.0;
    for (int w = 0; w < 4; w++)
    {
        float2 Wd2 = float2(cos(0.78539816 * w), sin(0.78539816 * w));
        float Wu = dot(Lv2, Wd2);
        float Wv = dot(Lv2, float2(-Wd2.y, Wd2.x));
        float Wt = saturate(1.0 - abs(Wu) / (Rg * ((w == 0 || w == 2) ? 1.0 : %(L_SYS_FLASH_SHORT)s)));
        float Wn = Wv / max(%(GATE_RAY)s * Rg * Wt, 1.1 * LPf);
        float Wm = Wv / (%(GATE_RAY_GLOW)s * Rg * Wt + 2.0 * LPf);
        Star += exp(-Wn * Wn) * pow(max(Wt, 1e-6), 1.2);
        Halo += exp(-Wm * Wm) * Wt;
    }
    float Lc = Lr / (%(L_SYS_FLASH_CORE)s * Rg);
    float Lo = Lr / (0.72 * Rg);
    Out = lerp(Out, SystemD, clamp((0.85 * exp(-Lb * Lb) + 0.30 * Lw) * (1.0 - Gt), 0.0, 0.90) * GateB);
    Out = lerp(Out, SystemD, clamp(0.55 * exp(-Lo * Lo) + 0.45 * Halo, 0.0, 0.85) * min(1.0, 1.4 * Gk) * GateB);
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(IceD * saturate(Star + 1.2 * exp(-Lc * Lc)) * min(1.0, 1.6 * Gk) * GateB));
}
// 8e. the trail: the path his striking limb took, a smooth curve through its
// six points, the contact first; thinning and fading to its tail, which
// draws back into the contact. A heavy blow's is the System's light, a
// burning punch's is fire. Hardly on him: it is behind him or it is his limb
if (TrailAge >= 0.0 && TrailAge < %(L_SYS_TRAIL_S)s && TrailScale > 0.0)
{
    float2 Tk = float2(Aspect, 1.0) / TrailScale;
    float2 Tq[6] = { float2(TrailX0, TrailY0) * Tk, float2(TrailX1, TrailY1) * Tk, float2(TrailX2, TrailY2) * Tk,
                     float2(TrailX3, TrailY3) * Tk, float2(TrailX4, TrailY4) * Tk, float2(TrailX5, TrailY5) * Tk };
    float2 Tp = VUV * Tk;
    float2 Tlo = min(min(min(Tq[0], Tq[1]), min(Tq[2], Tq[3])), min(Tq[4], Tq[5])) - %(TRAIL_BOUND)s;
    float2 Thi = max(max(max(Tq[0], Tq[1]), max(Tq[2], Tq[3])), max(Tq[4], Tq[5])) + %(TRAIL_BOUND)s;
    if (Tp.x > Tlo.x && Tp.y > Tlo.y && Tp.x < Thi.x && Tp.y < Thi.y)
    {
        %(MASK_T)s
        float TPf = View.ViewSizeAndInvSize.w / TrailScale;
        float Keep = 1.0 - max(TrailAge - %(L_SYS_TRAIL_HOLD_S)s, 0.0) / (%(L_SYS_TRAIL_S)s - %(L_SYS_TRAIL_HOLD_S)s);
        float Left = 1.0 - TrailAge / %(L_SYS_TRAIL_S)s;
        float Tdist = 1e9, Tsh = 0.0, Tsd = 1.0;
        float2 Ta = Tq[0];
        for (int i = 0; i < 5; i++)
        {
            float2 P0 = Tq[max(i - 1, 0)], P1 = Tq[i], P2 = Tq[min(i + 1, 5)], P3 = Tq[min(i + 2, 5)];
            for (int u = 1; u <= %(TRAIL_CUTS_I)s; u++)
            {
                float Tt = u / %(TRAIL_CUTS_F)s;
                float2 Tb = 0.5 * (2.0 * P1 + (P2 - P0) * Tt + (2.0 * P0 - 5.0 * P1 + 4.0 * P2 - P3) * Tt * Tt + (3.0 * P1 - P0 - 3.0 * P2 + P3) * Tt * Tt * Tt);
                float2 Ts2 = Tb - Ta;
                float Th = saturate(dot(Tp - Ta, Ts2) / max(dot(Ts2, Ts2), 1e-6));
                float Td = length(Tp - Ta - Ts2 * Th);
                if (Td < Tdist) { Tdist = Td; Tsh = (i + (u - 1.0 + Th) / %(TRAIL_CUTS_F)s) / 5.0; Tsd = Ts2.x * (Tp.y - Ta.y) - Ts2.y * (Tp.x - Ta.x) < 0.0 ? -1.0 : 1.0; }
                Ta = Tb;
            }
        }
        bool TFire = TrailBurn > 0.5;
        float Tl = saturate(1.0 - Tsh / max(Keep, 1e-6));
        float Tw = max((TFire ? %(TRAIL_FIRE_W)s : %(TRAIL_W)s) * pow(max(Tl, 1e-6), 0.75), 1.2 * TPf);
        // (a burning one melts into the burst it ends in: cut off round, its end lay over the burst's heart as a plug)
        float Tshow = TrailB * smoothstep(TFire ? %(TRAIL_FIRE_CLEAR0)s : %(L_SYS_TRAIL_CLEAR)s - 2.0, TFire ? %(TRAIL_FIRE_CLEAR1)s : %(L_SYS_TRAIL_CLEAR)s + 2.0, length(Tp - Tq[0]))
                    * (1.0 - (TFire ? 1.0 : 1.0 - %(ON_HIM)s) * SelfC);
        if (!TFire)
        {
            float Tman = 0.0;          // (how much of this pixel is another man: the light passes behind him)
            for (int q = 0; q < 5; q++)
            {
                float2 Qo = q == 0 ? float2(0.0, 0.0) : Dir8[max(q - 1, 0)] * Spx;
                Tman += SceneTextureLookup(UV + Qo, 13, false).r < SceneTextureLookup(UV + Qo, 1, false).r + 2.0 ? 0.2 : 0.0;
            }
            Tshow *= 1.0 - saturate(Tman - SelfC) * (1.0 - %(TRAIL_ON_MAN)s);
        }
        float TAl = pow(max(Tl, 1e-6), 1.1) * Left;
        float Te = Tdist / Tw;
        if (TFire)
        {
            // licks of fire drawn out along the path, streaming back from the
            // contact and waving toward the tail; yellow where the fist is, red
            // where it has been
            float Trun = %(TRAIL_FIRE_RUN)s * TrailAge;
            %(NOISE_W)s
            float Toff = Tsd * Tdist + (Nw - 0.5) * %(TRAIL_FIRE_SWAY)s * saturate(2.0 * Tsh);
            float Tef = abs(Toff) / Tw;
            %(NOISE_T)s
            %(NOISE_U)s
            float Ti = saturate(saturate(1.0 - Tef * Tef) * 1.45 * (0.40 + 0.60 * Tl) - (1.00 - 0.45 * Tl) * (0.65 * Nt1 + 0.35 * Nt2) + 0.05) * pow(max(Left, 1e-6), 0.6);
            float Tz = saturate(Ti * (1.05 - 0.50 * saturate(Tsh)));
            float3 Tc = %(RAMP_T)s;
            // (gone where the trail has drawn back: left a pixel wide, it lay over the sky as a scratch)
            Out = lerp(Out, Tc, smoothstep(0.0, 0.35, Ti) * smoothstep(0.0, 0.25, Tl) * 0.95 * Tshow);
            Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(%(FIRE_MID)s * exp(-Te * Te / 3.61) * 0.24 * TAl * Tshow));
        }
%(LIGHT)s    }
}
""" % d


def hlsl_edges():
    """The screen's own edge, realistic: a wound's blood, and a quest's glow.
    VUV, Aspect, Imp, BloodD, SystemD, IceD and Out in scope."""
    d = _dict()
    d["NOISE_W"] = _noise("Nw", "(VUV * float2(Aspect, 1.0) / %s)" % d["WOUND_CELL"], "7.0")
    return r"""
// 9. the wound, when the player is hit hard, realistic: blood pressed in from
// the screen's edge, deeper in some places than others, no line where it ends
if (Wound > 0.0 && Imp < 0.5)
{
    float Ex = min(min(VUV.x, 1.0 - VUV.x) * Aspect, min(VUV.y, 1.0 - VUV.y));
    %(NOISE_W)s
    float Band = %(WOUND_DEPTH)s * (%(L_WOUND_BAND)s + %(L_WOUND_TEAR)s * 2.0 * Nw) * (0.35 + 0.65 * Wound);
    float Wa = saturate(1.0 - Ex / Band);
    Out = lerp(Out, BloodD, %(L_WOUND_ALPHA)s * Wa * Wa * (3.0 - 2.0 * Wa));
}

// 8d. a quest done, realistic: a glow in from the screen's edge
if (SysQuestAge >= 0.0 && SysQuestAge < %(L_SYS_QUEST_S)s && Imp < 0.5)
{
    float Qb = max(2.0 * %(L_SYS_QUEST_BAND)s * min(saturate(SysQuestAge / %(L_SYS_QUEST_IN_S)s), saturate((%(L_SYS_QUEST_S)s - SysQuestAge) / %(L_SYS_QUEST_OUT_S)s)), 1e-6);
    float Qe = min(min(VUV.x, 1.0 - VUV.x) * Aspect, min(VUV.y, 1.0 - VUV.y)) / Qb;
    Out = lerp(Out, SystemD, %(L_SYS_QUEST_A)s * exp(-4.0 * Qe * Qe));
    Out = 1.0 - (1.0 - saturate(Out)) * (1.0 - saturate(IceD * 0.80 * exp(-Qe * Qe / (%(L_SYS_QUEST_LINE)s * %(L_SYS_QUEST_LINE)s))));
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


def _nz(x, y, seed, turned=False):
    """_noise()."""
    import numpy as np
    out = 0.0
    for o, (f, w) in enumerate(((1.0, 0.5), (2.03, 0.3), (4.01, 0.2))):
        c, s = (math.cos(0.6 + 1.1 * o), math.sin(0.6 + 1.1 * o)) if turned and "square_noise" not in _FLAGS else (1.0, 0.0)
        if turned and "tilted_noise" in _FLAGS:        # every layer turned alike: squares again, on their corners
            c, s = math.cos(0.25 * math.pi), math.sin(0.25 * math.pi)
        px, py = (x * c - y * s) * f + 17.0 * o, (x * s + y * c) * f + 17.0 * o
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


def _ramp(t, cols=("HOT", "MID", "COLD")):
    import numpy as np
    return _ramp_of(t, tuple(np.array(FX[k]) for k in cols))


def _ramp_of(t, cols):
    import numpy as np
    t = np.asarray(t, float)[..., None]
    hot, mid, cold = cols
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


_FIVE = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))


def _shift(a, dx, dy):
    """`a` read dx, dy whole pixels away, its edge held."""
    import numpy as np
    H, W = a.shape[:2]
    return a[np.clip(np.arange(H) + dy, 0, H - 1)][:, np.clip(np.arange(W) + dx, 0, W - 1)]


def _mask_of(D, thr, soft):
    """_mask()."""
    import numpy as np
    if "stair_edges" in _FLAGS:
        return (D > thr).astype(float)
    return sum(np.clip((_shift(D, *o) - thr) / soft + 0.5, 0.0, 1.0) for o in _FIVE) / 5.0


def _self(saud):
    """How much of each pixel is Saud (hlsl_power()'s SelfC)."""
    return saud.astype(float) if "stair_edges" in _FLAGS else sum(_shift(saud.astype(float), *o) for o in _FIVE) / 5.0


def _taps(saud, ox, oy):
    """His outline read ox, oy pixels away (arrays or numbers): the texel the
    offset lands in, as the shader's point read."""
    import numpy as np
    H, W = saud.shape
    yi, xi = np.mgrid[0:H, 0:W]
    ys, xs = yi + np.floor(0.5 + oy).astype(int), xi + np.floor(0.5 + ox).astype(int)
    return saud[np.clip(ys, 0, H - 1), np.clip(xs, 0, W - 1)]


def _round_line(ax, ay, way):
    """How far out a pixel is on rings standing round the blow's line."""
    import numpy as np
    s = min(1.0, math.hypot(*way))
    wx, wy = (way[0] / s, way[1] / s) if s > 0.001 else (1.0, 0.0)
    if "flat_ring" in _FLAGS:
        s = 0.0
    return np.hypot((ax * wx + ay * wy) / _lerp(1.0, FX["RING_THIN"], s), -ax * wy + ay * wx)


def _read(S, u, v):
    """S read at the viewport's (u, v), filtered."""
    H, W = S.shape[:2]
    x, y = u * W - 0.5, v * H - 0.5
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    p = lambda i, j: S[min(max(j, 0), H - 1), min(max(i, 0), W - 1)]
    return _lerp(_lerp(p(x0, y0), p(x0 + 1, y0), fx), _lerp(p(x0, y0 + 1), p(x0 + 1, y0 + 1), fx), fy)


def air(S, D, sh):
    """hlsl_air(): S as read through the ring of pushed air."""
    import numpy as np
    tier, age = int(round(sh["tier"])), sh["age"]
    if tier not in (2, 3) or age < 0.0 or age >= FX["AIR_S"][tier - 2] or "no_air" in _FLAGS:
        return S
    i = tier - 2
    H, W = S.shape[:2]
    ax, ay = _grid(S.shape, sh["x"], sh["y"], sh["scale"])
    r = _round_line(ax, ay, sh["dir"])
    l = np.hypot(ax, ay)
    k = age / FX["AIR_S"][i]
    q = (r - _lerp(*FX["AIR_R"][i], 1.0 - (1.0 - k) ** 2)) / FX["AIR_W"][i]
    b = -q * np.exp(-q * q) * 2.33 * FX["AIR_PUSH"][i] * (1.0 - k) * (D > sh["depth"] + (-1e9 if "bends_men" in _FLAGS else FX["AIR_BEYOND_CM"]))
    ks = max(sh["scale"], 1e-6)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = np.clip((xx + 0.5) / W + ax / np.maximum(l, 1e-6) * b * ks / (W / H), 0.001, 0.999) * W - 0.5
    v = np.clip((yy + 0.5) / H + ay / np.maximum(l, 1e-6) * b * ks, 0.001, 0.999) * H - 0.5
    u, v = np.clip(u, 0, W - 1.001), np.clip(v, 0, H - 1.001)
    x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fx, fy = (u - x0)[..., None], (v - y0)[..., None]
    # never read off a man (all four pixels it reads are beyond him)
    ok = np.minimum(np.minimum(D[y0, x0], D[y0, x0 + 1]), np.minimum(D[y0 + 1, x0], D[y0 + 1, x0 + 1])) > sh["depth"] + FX["AIR_BEYOND_CM"]
    if "ghosts" in _FLAGS:
        ok = np.ones_like(ok)
    bent = _lerp(_lerp(S[y0, x0], S[y0, x0 + 1], fx), _lerp(S[y0 + 1, x0], S[y0 + 1, x0 + 1], fx), fy)
    return np.where((ok | ("bends_men" in _FLAGS))[..., None], bent, S)


def shock(out, D, sh, S=None, rage=0.0, fighter=None):
    """hlsl_shock(): `S` the scene as it was before any effect, whose light
    the dust takes, `rage` the level of his aura, `fighter` every man's
    outline (the ground's dust goes behind the legs it is not in front of)."""
    import numpy as np
    S = out if S is None else S
    tier, age = int(round(sh["tier"])), sh["age"]
    if age < 0.0 or tier < 1 or age >= FX["LIFE"][min(tier, 5) - 1]:
        return out
    i = min(tier, 5) - 1
    guard = tier > 3 and "guard_as_hit" not in _FLAGS
    ember = sh.get("ember", 0.0) > 0.5
    rage = tier == 3 and not ember and rage > 0.0 and "gold_rage" not in _FLAGS
    life, seed = FX["LIFE"][i], sh["seed"]
    H, W = out.shape[:2]
    ks = max(sh["scale"], 1e-6)
    pxf = (1.0 / H) / ks
    vx, vy = _grid(out.shape, sh["x"], sh["y"], sh["scale"])
    dx, dy = sh["dir"]
    k = age / life
    luma = np.array((0.2126, 0.7152, 0.0722))
    lum = sum(0.125 * float(_read(S, min(max(sh["x"] + math.cos(0.78539816 * l) * FX["LIT_R"] * ks / (W / H), 0.01), 0.99),
                                  min(max(sh["y"] + math.sin(0.78539816 * l) * FX["LIT_R"] * ks, 0.01), 0.99)) @ luma) for l in range(8))
    lit = FX["LIT"][0] + FX["LIT"][1] * min(max(FX["LIT"][2] * lum, 0.0), 1.0)
    if "glowing_dust" in _FLAGS:
        lit = 1.0
    if "patchy_dust" in _FLAGS:                          # (as it was until 2026-12-23: every pixel its own light)
        lit = (0.16 + 1.13 * np.clip((out @ luma) * 2.2, 0.0, 1.0))[..., None]
    col = np.array(FX["SMOKE_COL"] if ember else FX["DUST_COL"]) * lit
    cover = lambda dens, n: _smooth(0.18, 1.15, dens * (0.25 + (0.75 if "smooth_dust" in _FLAGS else 1.5 * n)))
    if tier == 3 and "no_ground" not in _FLAGS:
        gx, gy = _grid(out.shape, *sh["foot"], sh["scale"])
        gb = _mask_of(D, sh["depth"] - (FX["BEHIND_CM"] if "cut_ground" in _FLAGS else FX["GROUND_NEAR_CM"]),
                      1.0 if "cut_ground" in _FLAGS else FX["GROUND_SOFT_CM"])
        gb = gb * ((np.abs(gx) < 1.5 * FX["GROUND_R"][1]) & (np.abs(gy) < 90.0))
        e = 1.0 - (1.0 - (0.4 if "still_ground" in _FLAGS else k)) ** FX["GROUND_OUT"]
        rg, hg = _lerp(*FX["GROUND_R"], e), _lerp(*FX["GROUND_HIGH"], e)
        tg = _lerp(*FX["GROUND_DEEP"], k)
        mx, my = gx, (gy + 0.4 * hg) / FX["GROUND_SQUASH"]
        ml = np.maximum(np.hypot(mx, my), 1e-3)
        rf = rg * (0.74 + 0.52 * _nz(mx / ml * 1.9 + 20.0, my / ml * 1.9 + 20.0, seed + 6.0))
        dens, high = 0.0, 0.0
        man = 0.0 if fighter is None or "dust_over_legs" in _FLAGS else _self(fighter)
        cm = _cm_per_px()
        for g in range(FX["GROUND_N"]):
            h = (g + 0.5) / FX["GROUND_N"]
            px, py = gx, (gy + h * hg) / FX["GROUND_SQUASH"]
            f = np.hypot(px, py) - rf
            q = np.where(f < 0.0, np.exp(np.minimum(f, 0.0) / tg), np.exp(-f * f / (FX["GROUND_EDGE"] * tg * tg))) * (1.0 - h * h) * (7.0 / FX["GROUND_N"])
            ahead = np.clip(1.0 + (D - (sh["depth"] - py * cm)) / FX["GROUND_MAN_SOFT_CM"], 0.0, 1.0)
            q = q * (1.0 - man * (1.0 - (0.0 if "dust_behind_men" in _FLAGS else ahead)))
            dens = dens + q
            high = high + q * h
        high = high / np.maximum(dens, 1e-4)
        nx = mx / rg * FX["GROUND_BILLOW"][0] + 9.0
        ny = my * FX["GROUND_SQUASH"] * FX["GROUND_BILLOW"][1] / rg * FX["GROUND_BILLOW"][0] - 1.2 * k
        n, nh = _nz(nx, ny, seed), _nz(nx, ny + FX["GROUND_TOP"][0], seed)
        if "smooth_dust" in _FLAGS:
            n = nh = np.full_like(n, 0.5)
        torn = _smooth(FX["GROUND_TEAR"][0], FX["GROUND_TEAR"][1], dens * (1.0 - FX["GROUND_THIN"] * k) * (FX["GROUND_TEAR"][2] + FX["GROUND_TEAR"][3] * n))
        tone = 0.58 + 0.62 * high + 0.50 * (n - 0.5) + FX["GROUND_TOP"][1] * (nh - n)
        earth = sum(0.125 * _read(S, min(max(sh["foot"][0] + math.cos(0.78539816 * w + 0.4) * 48.0 * ks / (W / H), 0.01), 0.99),
                                  min(max(sh["foot"][1] + math.sin(0.78539816 * w + 0.4) * FX["GROUND_SQUASH"] * 48.0 * ks, 0.01), 0.99)) for w in range(8))
        earth = _lerp(np.broadcast_to(col, (3,)) if np.ndim(col) == 1 else col, earth * FX["GROUND_EARTH"][1], FX["GROUND_EARTH"][0])
        a = torn * FX["GROUND_A"] * (1.0 - k) ** FX["GROUND_FADE"] * min(1.0, FX["FORM"] * k) * gb
        out = _lerp(out, earth * tone[..., None], a[..., None])
        bits = np.zeros((H, W))
        for b in range(0 if "no_grit" in _FLAGS else FX["GRIT_N"]):
            b1, b2, b3, b4 = (_hsh(b, seed, kk) for kk in (13.0, 14.0, 15.0, 16.0))
            up = _lerp(*FX["GRIT_UP"], b2)
            bt = min(age, 2.0 * up / FX["GRIT_G"])
            b0 = bt if age > bt else max(bt - FX["GRIT_S"], 0.0)
            ba, bv = 6.2831853 * (b + b1) / FX["GRIT_N"], _lerp(*FX["GRIT_OUT"], b3)
            fly = lambda q: (math.cos(ba) * (8.0 + bv * q), math.sin(ba) * (8.0 + bv * q) * FX["GROUND_SQUASH"] - up * q + 0.5 * FX["GRIT_G"] * q * q)
            (px, py), (qx, qy) = fly(bt), fly(b0)
            sx, sy = px - qx, py - qy
            hs = np.clip(((gx - qx) * sx + (gy - qy) * sy) / max(sx * sx + sy * sy, 1e-6), 0.0, 1.0)
            bits = np.maximum(bits, (1.0 - _smooth(0.7, 1.3, np.hypot(gx - qx - sx * hs, gy - qy - sy * hs) / max(_lerp(*FX["GRIT_R"], b4), 1.1 * pxf))) * (0.4 + 0.6 * b4))
        out = _lerp(out, earth * 0.42, (bits * FX["GRIT_A"] * min(1.0, 4.0 * (1.0 - k)) * gb)[..., None])
    sb = _mask_of(D, sh["depth"] - FX["BEHIND_CM"], FX["SOFT_CM"])
    if "through_men" in _FLAGS:
        sb = np.ones_like(sb)
    was = out
    within = np.ones((H, W), bool) if "no_reach" in _FLAGS else vx * vx + vy * vy < _reach(i) ** 2
    sb = sb * within
    side = min(1.0, math.hypot(dx, dy))
    sd = (math.atan2(dy, dx) if side > 0.001 else 0.0) + (3.14159265 if guard and "guard_forward" not in _FLAGS else 0.0)
    fan = (0.5 if "all_round" in _FLAGS else _lerp(0.5, FX["FAN"][i], 1.0 if "blind_fan" in _FLAGS else float(_smooth(*FX["FAN_SIDE"], side)))) * 6.2831853
    cols = ("GUARD_HOT", "GUARD_MID", "GUARD_COLD") if guard else ("HOT", "MID", "COLD")
    hot = np.array(FX[cols[0]])
    pink = _colours()["shadow"]
    flash = hot if guard else (_lerp(np.array(FX["FLASH_COL"]), pink, 0.30) if rage else np.array(FX["FLASH_COL"]))
    fk = 0.0 if "no_flash" in _FLAGS else min(max(1.0 - age / FX["FLASH_S"][i], 0.0), 1.0)
    ln = FX["LIGHT_A"][i] * np.clip(1.0 - np.abs(D - sh["depth"]) / FX["LIGHT_CM"], 0.0, 1.0) * fk * fk * np.exp(-(vx * vx + vy * vy) / FX["LIGHT_R"][i] ** 2)
    if "no_light" not in _FLAGS:
        out = _screen(out, (0.45 * flash if "fog_light" in _FLAGS else out * flash) * ln[..., None])
    n = _nz((vx - dx * 30.0 * age) / FX["TEAR_PX"], (vy - dy * 30.0 * age) / FX["TEAR_PX"], seed + 3.0)
    e = 1.0 - (1.0 - k) ** 2
    dens = np.zeros_like(vx)
    for c in range(FX["DUST_N"][i]):
        c1, c2 = _hsh(c, seed, 21.0), _hsh(c, seed, 22.0)
        a = sd + (2.0 * c1 - 1.0) * fan
        go = FX["DUST_GO"] * e * (0.25 + 0.75 * c2)
        px, py = math.cos(a) * go, math.sin(a) * go - FX["DUST_RISE"] * k
        s = _lerp(*FX["DUST_R"], e) * (0.6 + 0.6 * c1)
        dens = dens + np.clip(1.0 - ((vx - px) ** 2 + (vy - py) ** 2) / (s * s), 0.0, 1.0) ** 2
    a = cover(dens, n) * FX["DUST_A"][i] * (1.0 - k) * min(1.0, FX["FORM"] * k) * sb
    if (ember or rage) and "ball_of_smoke" not in _FLAGS:
        a = a * FX["DUST_BLAST"] * float(_smooth(0.15, 0.40, k))
    if fighter is not None and "dust_on_face" not in _FLAGS:
        a = a * (1.0 - _self(fighter) * (1.0 - FX["DUST_ON_MEN"]))
    if "no_dust" not in _FLAGS:
        out = _lerp(out, col * (0.78 + 0.44 * n)[..., None], a[..., None])
    add = flash * (FX["FLASH_A"][i] * fk * fk * np.exp(-(vx * vx + vy * vy) / FX["FLASH_R"][i] ** 2))[..., None]
    if tier == 3 and age < FX["WAVE_S"] and "no_wave" not in _FLAGS:
        wk = age / FX["WAVE_S"]
        wq = (_round_line(vx, vy, sh["dir"]) - _lerp(*FX["WAVE_R"], 1.0 - (1.0 - wk) ** 2)) / max(FX["WAVE_W"] * (1.0 - 0.5 * wk), 1.2 * pxf)
        add = add + flash * (FX["WAVE_A"] * (1.0 - wk) ** 2 * (0.35 + 1.3 * n) * np.exp(-wq * wq))[..., None]
    if tier == 5 and age < FX["PARRY_S"] and "no_parry_ring" not in _FLAGS:
        pk = age / FX["PARRY_S"]
        pq = (np.hypot(vx, vy) - _lerp(*FX["PARRY_R"], 1.0 - (1.0 - pk) ** 2)) / max(FX["PARRY_W"] * (1.0 - 0.6 * pk), 1.2 * pxf)
        add = add + hot * (FX["PARRY_A"] * (1.0 - pk) ** 2 * np.exp(-pq * pq))[..., None]
        gk = min(max(1.0 - age / FX["GLINT_S"], 0.0), 1.0)
        lx, ly = 0.94 * vx + 0.34 * vy, 0.94 * vy - 0.34 * vx
        gw = max(FX["GLINT_W"], 1.1 * pxf)
        add = add + hot * (gk * (np.exp(-ly * ly / (gw * gw) - np.abs(lx) / (0.34 * FX["GLINT_L"]))
                                 + np.exp(-lx * lx / (gw * gw) - np.abs(ly) / (0.17 * FX["GLINT_L"]))))[..., None]
    tk = min(max(1.0 - age / FX["STAR_S"][i], 0.0), 1.0)
    if tk > 0.0 and "no_star" not in _FLAGS:
        grow = 0.80 + 0.20 * min(max(age / 0.025, 0.0), 1.0)
        star = np.zeros_like(vx)
        for t in range(FX["STAR_N"][i]):
            j1, j2 = _hsh(t, seed, 31.0), _hsh(t, seed, 32.0)
            ta = sd + 1.5708 + 6.2831853 * (t + 0.6 * j1) / FX["STAR_N"][i]
            tl = FX["STAR_L"][i] * ((0.75 if t % 2 == 0 else 0.35) + 0.25 * j2) * grow
            tx, ty = math.cos(ta), math.sin(ta)
            t0 = min(max(FX["STAR_IN"] * tl, 2.0 * FX["STAR_W"][i]), 0.6 * tl)
            th = np.clip((vx * tx + vy * ty - t0) / (tl - t0), 0.0, 1.0)
            tq = np.hypot(vx - tx * (t0 + (tl - t0) * th), vy - ty * (t0 + (tl - t0) * th)) / np.maximum(FX["STAR_W"][i] * (1.0 - th), 0.9 * pxf)
            star = np.maximum(star, (1.0 - 0.6 * th) * np.exp(-tq * tq))
        add = add + hot * (FX["STAR_A"][i] * tk * star)[..., None]
    if age < FX["SNAP_S"][i] and "no_snap" not in _FLAGS:
        nk = age / FX["SNAP_S"][i]
        nq = (np.hypot(vx, vy) - _lerp(FX["SNAP_R0"][i], FX["SNAP_R1"][i], 1.0 - (1.0 - nk) ** 2)) / max(FX["SNAP_W"][i] * (1.0 - 0.5 * nk), 1.2 * pxf)
        add = add + flash * (FX["SNAP_A"][i] * (1.0 - nk) ** 2 * np.exp(-nq * nq))[..., None]
    drag, grav = FX["DRAG"], FX["G"]
    for s in range(FX["N"][i]):
        h1, h2, h3, h4, h5 = (_hsh(s, seed, kk) for kk in (1.0, 2.0, 3.0, 4.0, 5.0))
        sl = life * _lerp(*FX["SPARK_LIFE"], h3)
        if age >= sl:
            continue
        a = sd + (2.0 * h1 - 1.0) * fan
        sp = FX["SPEED"][i] * _lerp(FX["SPEED_MIN"], 1.0, h2)
        off = 0.5 * FX["FROM_PX"] * h3
        t = 0.02 if "still_sparks" in _FLAGS else age
        where = lambda q: (math.cos(6.2831853 * h4) * off + math.cos(a) * sp * (1.0 - math.exp(-drag * q)) / drag,
                           math.sin(6.2831853 * h4) * off + math.sin(a) * sp * (1.0 - math.exp(-drag * q)) / drag + 0.5 * grav * q * q)
        at, bk = where(t), where(max(t - FX["STREAK_S"][i], 0.0))
        gx, gy = at[0] - bk[0], at[1] - bk[1]
        hs = np.clip(((vx - bk[0]) * gx + (vy - bk[1]) * gy) / max(gx * gx + gy * gy, 1e-6), 0.0, 1.0)
        wid = FX["W"][i] * _lerp(*FX["W_VARY"], h4 * h4) * (0.45 + 0.55 * hs)
        q = np.hypot(vx - bk[0] - gx * hs, vy - bk[1] - gy * hs) / (wid if "hard_edges" in _FLAGS else np.maximum(wid, 1.2 * pxf))
        heat = 1.0 if "never_cools" in _FLAGS else 1.0 - age / sl
        glow = np.exp(-q * q) + FX["GLOW_A"] * np.exp(-q * q / FX["GLOW_W"] ** 2)
        mid, cold = (pink, np.array(FX["RAGE_COLD"])) if rage and h5 < FX["RAGE_SHARE"] else (np.array(FX[cols[1]]), np.array(FX[cols[2]]))
        c = _lerp(mid, hot, 2.0 * heat - 1.0) if heat > 0.5 else _lerp(cold, mid, 2.0 * heat)
        add = add + c * (glow * (0.25 + 0.75 * hs) * min(1.0, 3.0 * heat) * min(1.0, 0.1 + age / FX["LIGHT_S"]))[..., None]
    return np.where(within[..., None], _screen(out, add * sb[..., None]), was)


def _fire_ramp(t, cols):
    """hlsl_fire()'s FIRE ramp: how hot -> colour, deep, cold, mid, hot at 0, 0.25, 0.55 and 0.90."""
    import numpy as np
    t = np.asarray(t, float)[..., None]
    deep, cold, mid, hot = cols
    return np.where(t < 0.25, _lerp(deep, cold, 4.0 * t),
                    np.where(t < 0.55, _lerp(cold, mid, (t - 0.25) / 0.3), _lerp(mid, hot, np.clip((t - 0.55) / 0.35, 0.0, 1.0))))


def fire(out, D, fist=None, burn=None, saud=None):
    """hlsl_fire()."""
    import numpy as np
    fiery = tuple(np.array(FX[c]) for c in ("FIRE_DEEP", "FIRE_COLD", "FIRE_MID", "FIRE_HOT"))
    if fist is not None and fist["heat"] > 0.0:
        heat = fist["heat"]
        vx, vy = _grid(out.shape, fist["x"], fist["y"], fist["scale"])
        dx, dy = fist["dir"]
        px, py = vx * dx + vy * dy, -vx * dy + vy * dx
        run = FX["FLAME_RUN"] * fist["time"]
        n1 = _nz((px - run) / (2.2 * FX["FLAME_TEAR"]), py / (1.1 * FX["FLAME_TEAR"]), 5.0)
        n2 = _nz((px - 1.7 * run) / FX["FLAME_TEAR"], py / (0.7 * FX["FLAME_TEAR"]), 6.0)
        u = (px + FX["FLAME_ROOT"]) / (FX["FLAME_LEN"] * heat + FX["FLAME_ROOT"])
        us = np.clip(u, 0.0, 1.0)
        w = FX["FLAME_W"] * heat * np.clip(1.0 - u, 0.0, 1.0) ** 0.55 * _smooth(-0.25, 0.2, u)
        sway = 0.0 if "stiff_flame" in _FLAGS else (n1 - 0.5) * FX["FLAME_SWAY"] * us
        y = np.abs(py + sway) / np.maximum(w, 1e-6)
        ends = ((u > -0.25) & (u < 1.0)) if "hard_edges" in _FLAGS else (_smooth(-0.25, -0.05, u) * (1.0 - _smooth(0.9, 1.0, u)))
        fi = np.clip(np.clip(1.0 - y * y, 0.0, 1.0) * 1.3 - us * (1.9 * n2 + 0.15), 0.0, 1.0) * ends
        col = _fire_ramp(np.clip(fi ** 1.5 * (1.15 - 0.65 * us) * (0.55 + 0.9 * n2), 0.0, 1.0), fiery)
        glow = np.array(FX["FIRE_MID"]) * (FX["FLAME_GLOW_A"] * heat * np.exp(-(vx * vx + vy * vy) / FX["FLAME_GLOW_R"] ** 2))[..., None]
        if "cold_hand" not in _FLAGS:
            near = FX["FLAME_LIGHT"] * heat * np.clip(1.0 - np.abs(D - fist["depth"]) / FX["FLAME_LIGHT_CM"], 0.0, 1.0) * np.exp(-(vx * vx + vy * vy) / FX["FLAME_LIGHT_R"] ** 2)
            out = _screen(out, out * np.array((1.0, 0.50, 0.18)) * near[..., None])
        five = _FIVE[:1] if "stair_flame" in _FLAGS else _FIVE
        behind = [_smooth(FX["FLAME_BEHIND_CM"], FX["FLAME_FULL_CM"], _shift(D, *o) - fist["depth"]) for o in five]
        # (over Saud himself hardly at all: drawn over his forearm, which lies behind the fist, the arm was see-through)
        mine = None if saud is None or "flame_on_arm" in _FLAGS else saud.astype(float)
        takes = behind if mine is None else [b * (1.0 - (1.0 - FX["FLAME_ON_SAUD"]) * _shift(mine, *o)) for b, o in zip(behind, five)]
        on = np.maximum(sum(behind) / len(five), behind[0])
        mean = sum(takes) / len(five)
        # (a pixel behind takes all it may, and his edge's pixel half way to its neighbour's: taken as the mean
        # alone, the sky in those pixels showed round his face and knuckles as a pale fringe)
        may = mean if "pale_fringe" in _FLAGS else np.clip(takes[0] + FX["FLAME_EDGE"] * np.maximum(mean - takes[0], 0.0), 0.0, 1.0)
        if "fire_on_hand" in _FLAGS:
            on, may = np.ones_like(on), np.ones_like(may)
        out = _screen(out, glow * on[..., None])
        a = (FX["FLAME_A"] * _smooth(0.0, 0.35, fi) * may)[..., None]
        out = _screen(out, col * a) if "white_flame" in _FLAGS else _lerp(out, col, a)
    if burn is not None and 0.0 <= burn["age"] < FX["BURN_S"]:
        age, seed = burn["age"], burn["seed"]
        blast = burn.get("rage", 0.0) > 0.5 and "fiery_blast" not in _FLAGS
        pink = _colours()["shadow"]
        cols = (np.array(FX["BLAST_DEEP"]), np.array(FX["BLAST_COLD"]), pink, np.array(FX["BLAST_HOT"])) if blast else fiery
        vx, vy = _grid(out.shape, burn["x"], burn["y"], burn["scale"])
        l = np.hypot(vx, vy)
        inside = l < FX["BURN_BOUND"]
        bb = np.ones_like(l) if "burn_through_men" in _FLAGS else _mask_of(D, burn["depth"] - FX["BEHIND_CM"], FX["SOFT_CM"])
        k = age / FX["BURN_S"]
        lead = 0.0 if "late_fire" in _FLAGS else FX["BURN_LEAD"]
        e = 1.0 - math.exp(-FX["BURN_OUT"] * (age + lead))
        g = 60.0 * age
        dx, dy = (0.0, 0.0) if "round_fire" in _FLAGS else burn["dir"]
        f = min(1.0, math.hypot(dx, dy))
        ux, uy = (dx / f, dy / f) if f > 0.001 else (0.0, -1.0)
        n1 = _nz(vx / FX["BURN_WCELL"], (vy + g) / FX["BURN_WCELL"], seed + 1.0)
        n2 = _nz(vx / FX["BURN_WCELL"] + 31.0, (vy + g) / FX["BURN_WCELL"] + 17.0, seed + 2.0)
        wind = 2.0 * _lerp(*FX["BURN_WARP"], min(1.0, 1.5 * k))
        qx = vx + wind * (n1 - 0.5)
        qy = vy + _lerp(*FX["BURN_RISE"], k) * k * np.clip(l / 30.0, 0.2, 1.0) + wind * (n2 - 0.5)
        r = np.hypot(qx, qy) + 1e-4
        cx, cy = qx / r, qy / r
        c = cx * ux + cy * uy
        sd = _lerp(*FX["BURN_SIDE"], e)
        ahead, back = _lerp(sd, _lerp(*FX["BURN_AHEAD"], e), f), _lerp(sd, _lerp(*FX["BURN_BACK"], e), f)
        reach = np.where(c > 0.0, _lerp(sd, ahead, np.clip(c, 0.0, 1.0) ** 2.2), _lerp(sd, back, np.clip(-c, 0.0, 1.0) ** 0.8))
        went = r - FX["BURN_FLOW"] * (age + FX["BURN_LEAD"])
        m = FX["BURN_K"] + went / FX["BURN_LR"]
        m2 = FX["BURN_FIL"] + went / FX["BURN_FIL_LR"]
        n3 = _nz(cx * m + 40.0, cy * m + 40.0, seed + 3.0)
        n4 = _nz(cx * m2 + 11.0, cy * m2 + 23.0, seed + 4.0)
        n5 = _nz(qx / FX["BURN_TEAR"], (qy + 2.2 * g) / FX["BURN_TEAR"], seed + 5.0)
        if "smooth_fire" in _FLAGS:
            n3 = n4 = n5 = np.full_like(l, 0.5)
        h = np.clip(1.0 - r / (reach * (0.40 + 1.15 * n3)), 0.0, 1.0)
        # its texture: churning at the contact, drawn out into licks away from it (licks all the
        # way in met at one point, a star in the middle of the fire)
        lick = _lerp(n5, n4, _smooth(0.15, 0.60, r / reach))
        # what is there: the body licked into tongues, holed toward its tips, eaten as it ages
        t = np.clip(h ** 0.6 * (0.50 + 1.00 * lick) * (1.25 if "no_holes" in _FLAGS else 1.0)
                    - (0.0 if "no_holes" in _FLAGS else FX["BURN_HOLE"] * (1.0 - h) * n5) + 0.7 * (n5 - 0.5) * h - FX["BURN_ERO"] * k ** 1.25, 0.0, 1.0)
        # how hot: along the middle of each lick, at the contact, and while young
        vein = 1.0 - np.abs(2.0 * lick - 1.0)
        heat = np.clip((t ** 1.4 * (0.35 + 0.65 * vein * vein) + 0.45 * np.clip(1.0 - r / (0.55 * reach), 0.0, 1.0) * n5 * (1.0 - k))
                       * (FX["BURN_HEAT"][0] - FX["BURN_HEAT"][1] * k), 0.0, 1.0)
        near = (np.clip(1.0 - np.abs(D - burn["depth"]) / FX["BURN_LIGHT_CM"], 0.0, 1.0) * max(0.0, 1.0 - 1.4 * k) ** 1.5
                * np.exp(-l * l / FX["BURN_LIGHT_R"] ** 2))
        if "no_fire_light" in _FLAGS:
            near = near * 0.0
        was = out
        out = _screen(out, out * (pink if blast else np.array((1.0, 0.50, 0.18))) * (FX["BURN_LIGHT"] * near)[..., None])
        round_ = ((0, 0),) if "hard_man" in _FLAGS else _FIVE
        reads = 2 if "halo_man" in _FLAGS else 1
        near_him = lambda o: np.clip((burn["depth"] + FX["BURN_MAN_CM"][0] - _shift(D, reads * o[0], reads * o[1])) / FX["BURN_MAN_CM"][1], 0.0, 1.0)
        man = sum(near_him(o) for o in round_) / len(round_)
        if "halo_man" not in _FLAGS:
            # (only the man's own pixels, and his last one less than the rest: read as a mean, the sky beside him got
            # none of the fire -- a pale rim round his head)
            man = np.minimum(man ** 4, near_him((0, 0)))
        if "hides_man" in _FLAGS:
            man = man * 0.0
        smoke = np.clip(h ** 0.6 * (0.3 + 1.1 * n5) - 0.15, 0.0, 1.0) * min(1.0, 3.0 * k) * (1.0 - k) * (0.0 if blast else FX["BURN_SMOKE"])
        out = _lerp(out, 0.62 * np.array(FX["SMOKE_COL"]), (smoke * bb * (1.0 - man))[..., None])
        alpha = _smooth(0.0, FX["BURN_EDGE"], t) * (1.0 - FX["BURN_FADE"] * _smooth(0.45, 1.0, k))
        if "thin_fire" in _FLAGS:
            out = _screen(out, _fire_ramp(heat, cols) * (alpha * bb)[..., None])
        else:
            out = _lerp(out, _fire_ramp(heat, cols), (alpha * (1.0 - man) * bb)[..., None])
            # on the man it is on, no tongues: only the heat of it, smooth, so his face is not painted over
            a_man = 0.75 if "thick_over_man" in _FLAGS else FX["BURN_ON_MAN"]
            out = _screen(out, cols[2] * (a_man * np.clip(1.0 - r / reach, 0.0, 1.0) * (1.0 - k) * man * bb)[..., None])
        o = min(max(1.0 - 1.3 * k, 0.0), 1.0)
        add = (cols[2] * (FX["BURN_GLOW"] * o * o * np.exp(-l * l / FX["BURN_GLOW_R"] ** 2))[..., None]
               + cols[3] * (min(max(1.0 - 3.0 * k, 0.0), 1.0) * np.exp(-l * l / FX["BURN_CORE_R"] ** 2))[..., None])
        out = np.where(inside[..., None], _screen(out, add * (bb * (1.0 - man * (1.0 - FX["BURN_ADD_MAN"])))[..., None]), was)
    return out


def _colours():
    """The palette as the frame material draws it (display values)."""
    import numpy as np
    import anime_look as AL
    return {k: np.array(AL.display(AL.LOOK[v])) for k, v in
            (("system", "HUD_SYSTEM"), ("ice", "HUD_ICE"), ("shadow", "HUD_SHADOW"), ("ember", "EMBER"), ("blood", "BLOOD"))}


def _edge(saud, px, scale, W, H):
    """The light on his own edge, 0..1: how much of a disc of `px` figure
    pixels round this one is not him (half of it at his outline)."""
    import numpy as np
    n, out = FX["EDGE_TAPS"], 0.0
    for m in range(n):
        a, r = TURN * m, math.sqrt((m + 0.5) / n)
        if "ringed_edge" in _FLAGS:              # two rings of twelve, as until 2026-12-23
            a, r = 2.0 * math.pi * m / 12.0 + (0.0 if m < 12 else math.pi / 12.0), 0.45 if m < 12 else 1.0
        out = out + ~_taps(saud, math.cos(a) * r * px * scale * H, math.sin(a) * r * px * scale * H)
    return np.clip(out / (0.5 * n), 0.0, 1.0) ** FX["EDGE_FALL"]


def _round(saud, wd, lift):
    """How much of him stands about each pixel, 0..1: his outline read on a
    spiral out to `wd` screen pixels, a little below the pixel (hlsl_power()'s
    Near)."""
    import numpy as np
    n, far, (r0, r1) = FX["AURA_TAPS"], FX["AURA_FAR"], FX["AURA_SPAN"]
    near = np.zeros(saud.shape)
    for k in range(n):
        u = (k + 0.5) / n
        a, r, w = TURN * k, r0 + (r1 - r0) * u, 1.0 - far * u
        if "ringed_rage" in _FLAGS:              # three rings of sixteen, as until 2026-12-23
            a, r, w = 2.0 * math.pi * (k % 16 + 0.5 * (k // 16)) / 16.0, (0.34, 0.68, 1.0)[k // 16], 1.0 - 0.5 * far
        if "spoked_rage" in _FLAGS:              # the reads on four spokes only
            a = 0.5 * math.pi * k
        near += w * _taps(saud, math.cos(a) * r * wd, (math.sin(a) + lift) * r * wd)
    return np.clip(2.0 * near / (n * (1.0 - 0.5 * far)), 0.0, 1.0)


def _flames(ax, ay, t):
    """The two noises the wisps are made of, at these figure px from him."""
    L = _look()
    na = _nz(ax / FX["AURA_CELL"], (ay + t * L["AURA_RISE"] * 1.6) / FX["AURA_CELL"], 9.0, True)
    nb = _nz(ax / (0.45 * FX["AURA_CELL"]), (ay + t * L["AURA_RISE"] * 2.6) / (0.62 * FX["AURA_CELL"]), 12.0, True)
    return na, nb


def power(out, D, saud, aura):
    """hlsl_power(): `saud` his outline (H,W bool), `aura` anime_look's
    power_step()'s dict."""
    import numpy as np
    L, C = _look(), _colours()
    level = aura.get("level", 0.0)
    if level <= 0.0:
        return out
    H, W = D.shape
    selfc = _self(saud)
    if aura["scale"] > 0.0:
        s = aura["scale"]
        ax, ay = _grid(D.shape, aura["x"], aura["y"], s)
        pad = (20.0, 20.0) if "tight_box" in _FLAGS else FX["AURA_PAD"]
        bx, by = L["AURA_BOX"][0] + pad[0], L["AURA_BOX"][1] + pad[1]
        box = (np.abs(ax) < bx) & (np.abs(ay) < by)
        ab = np.ones((H, W)) if "aura_through_men" in _FLAGS else _mask_of(D, aura["depth"] - FX["BEHIND_CM"], FX["AURA_SOFT_CM"])
        if "cut_box" not in _FLAGS:
            ab = ab * (1.0 - _smooth(bx - FX["AURA_FADE"], bx, np.abs(ax))) * (1.0 - _smooth(by - FX["AURA_FADE"], by, np.abs(ay)))
        t = aura.get("time", 0.0)
        na, nb = _flames(ax, ay, t)
        wd = L["AURA_PX"] * FX["AURA_REACH"] * level * (0.30 + 2.0 * na * na)
        near = _round(saud, wd * s * H, L["AURA_LIFT"])
        if "flat_aura" in _FLAGS:
            near, nb = (near > 0.02).astype(float), np.full_like(nb, 0.5)
        off = np.ones((H, W)) if "aura_on_saud" in _FLAGS else 1.0 - selfc
        wisp = _smooth(0.02, 0.85, near * (0.40 + 1.25 * nb)) * ab * off * box
        col = _lerp(C["shadow"], C["ice"], (_smooth(0.55, 1.05, near * (0.7 + 0.6 * nb)) * L["AURA_CORE_MIX"])[..., None])
        out = _lerp(out, col, (wisp * FX["AURA_COVER"] * min(1.0, 0.55 + 0.45 * level))[..., None])
        out = np.where((box & (selfc < 0.999))[..., None], _screen(out, C["shadow"] * (FX["AURA_LIGHT"] * wisp)[..., None]), out)
        rim = _edge(saud, FX["AURA_RIM_PX"], s, W, H) * FX["AURA_RIM"] * level * selfc * ab
        out = np.where((box & (selfc > 0.0))[..., None], _screen(out, C["shadow"] * rim[..., None]), out)
    if aura.get("eye_scale", 0.0) > 0.0 and "eyes" in aura:
        s = aura["eye_scale"]
        shown = np.ones((H, W)) if "eyes_through_hands" in _FLAGS else _mask_of(D, aura["eye_depth"] - L["EYE_BEHIND_CM"], FX["EYE_SOFT_CM"])
        grow = 0.6 + 0.4 * min(max(level, 0.0), 1.0)
        pxe = 1.0 / H / s
        (x0, y0), (x1, y1) = aura["eyes"]
        mx, my = _grid(D.shape, 0.5 * (x0 + x1), 0.5 * (y0 + y1), s)
        close = mx * mx + my * my < 3600.0
        lit = out
        for ex, ey in aura["eyes"]:
            vx, vy = _grid(D.shape, ex, ey, s)
            rr = vx * vx + vy * vy
            rh, rc = L["EYE_HALO"] * grow * 1.25, max(L["EYE_CORE"] * grow, 1.2 * pxe)
            rf = max(0.55 * L["EYE_FLARE_W"] * grow, pxe)
            w = np.exp(-rr / (rc * rc)) + FX["EYE_STREAK"][0] * np.exp(-vy * vy / (rf * rf) - np.abs(vx) / (FX["EYE_STREAK"][1] * L["EYE_FLARE"] * grow))
            lit = _screen(lit, (C["shadow"] * (0.75 * np.exp(-rr / (rh * rh)))[..., None] + C["ice"] * w[..., None]) * shown[..., None])
        out = np.where(close[..., None], lit, out)
    return out


def _curve(pts, cuts):
    """The smooth line through the trail's points: Catmull-Rom, cut."""
    import numpy as np
    p, n = [np.array(q, float) for q in pts], len(pts)
    out = [(p[0], 0.0)]
    for i in range(n - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[min(i + 1, n - 1)], p[min(i + 2, n - 1)]
        for u in range(1, cuts + 1):
            t = u / cuts
            q = b + (c - b) * t if "cornered_trail" in _FLAGS else \
                0.5 * (2.0 * b + (c - a) * t + (2.0 * a - 5.0 * b + 4.0 * c - d) * t * t + (3.0 * b - a - 3.0 * c + d) * t ** 3)
            out.append((q, (i + t) / (n - 1.0)))
    return out


def system(out, D, saud, fx, fighter=None):
    """hlsl_system(): `fx` a dict of anime_look.SYS_IDLE's keys, and
    trail_burn, 1 when the trail is a burning punch's."""
    import numpy as np
    import anime_look as AL
    L, C = _look(), _colours()
    fx = {**AL.SYS_IDLE, "trail_burn": 0.0, **fx}
    H, W = D.shape
    saud = np.zeros((H, W), bool) if saud is None else saud
    alive = max(fx["pillar"], fx["burst"], fx["rank"], fx["trail"]) >= 0.0
    selfc = _self(saud) if alive else np.zeros((H, W))
    s = fx["scale"]
    if s > 0.0 and max(fx["pillar"], fx["burst"], fx["rank"]) >= 0.0:
        pf = 1.0 / H / s
        sysb = np.ones((H, W)) if "pillar_through_men" in _FLAGS else _mask_of(D, fx["depth"] - L["SYS_BEHIND_CM"], FX["SYS_SOFT_CM"])
        show = sysb * (1.0 if "pillar_on_saud" in _FLAGS else 1.0 - selfc)
        if fighter is not None and "sys_on_men" not in _FLAGS:
            show = show * ~((fighter > 0) & (D < fx["depth"] + L["SYS_FIGHTER_BEHIND_CM"]))
        age = fx["pillar"]
        if 0.0 <= age < L["SYS_PILLAR_S"]:
            px, py = _grid(D.shape, fx["foot_x"], fx["foot_y"], s)
            up = min(max(age / L["SYS_PILLAR_UP_S"], 0.0), 1.0)
            ph = L["SYS_PILLAR_H"] * (1.0 - (1.0 - up) ** 2) + 1e-3
            gone = min(max((L["SYS_PILLAR_S"] - age) / L["SYS_PILLAR_OUT_S"], 0.0), 1.0)
            pw = L["SYS_PILLAR_W"] * (0.35 + 0.65 * gone)
            br, bs = L["SYS_PILLAR_BASE"]
            prx, pry = br * pw, br * bs * pw
            n1 = _nz(px / 7.0, (py + L["SYS_PILLAR_RISE"] * age) / 70.0, 21.0)
            n2 = _nz(px / 2.2, (py + 1.3 * L["SYS_PILLAR_RISE"] * age) / 26.0, 22.0)
            ends = (1.0 - _smooth(0.30 * ph, ph, -py)) * (1.0 - _smooth(-2.0, 0.55 * pry, py))
            column = np.exp(-px * px / (0.36 * pw * pw))
            if "hard_pillar" in _FLAGS:
                column = (np.abs(px) < pw).astype(float)
            shaft = column * ends * (0.35 + 1.15 * n1)
            pool = np.exp(-1.9 * ((px / prx) ** 2 + (py / pry) ** 2))
            white = (FX["PILLAR_STREAK"] * _smooth(0.60, 0.80, n2) * np.exp(-px * px / (0.5625 * pw * pw)) * ends
                     + FX["PILLAR_CORE"] * np.exp(-px * px / (0.04 * pw * pw)) * ends)
            out = _lerp(out, C["system"], (np.clip(FX["PILLAR_COVER"] * L["SYS_PILLAR_A"] * shaft, 0.0, 0.80) * gone * show)[..., None])
            out = _screen(out, (C["system"] * (FX["PILLAR_POOL"] * pool + 0.30 * shaft)[..., None] + C["ice"] * white[..., None]) * (gone * show)[..., None])
        vx, vy = _grid(D.shape, fx["x"], fx["y"], s)
        ar = np.hypot(vx, vy)
        for r in (0, 1):
            age = fx["burst"] if r == 0 else fx["rank"]
            life = L["SYS_BURST_S"] if r == 0 else L["SYS_RANK_S"]
            if not 0.0 <= age < life:
                continue
            t = age / life
            e3 = 1.0 - (1.0 - t) ** 3
            rr = _lerp(*(L["SYS_BURST_R"] if r == 0 else L["SYS_RANK_R"]), e3)
            rw = _lerp(*(L["SYS_BURST_W"] if r == 0 else L["SYS_RANK_W"]), t)
            hawk = r == 0 and fx["hawk"] > 0.5 and "cerise_hawk" not in _FLAGS
            c1, c2 = (C["shadow"], C["ember"]) if hawk else (C["system"], C["ice"])
            rd = ar - rr
            am = np.maximum(ar, 1e-3)
            n = _nz(vx / am * 2.6 + 9.0, vy / am * 2.6 + 9.0 - 2.0 * age, 31.0 + r)
            q, i = rd / max(0.50 * rw, 1.3 * pf), rd / max(0.20 * rw, 0.9 * pf)
            band = (np.abs(rd) < 0.5 * rw).astype(float) if "hard_ring" in _FLAGS else np.exp(-q * q)
            wake = np.where(rd < 0.0, np.exp(np.minimum(rd, 0.0) / (1.6 * rw + 0.16 * rr)), np.exp(-rd * rd / (0.25 * rw * rw))) * (0.25 + 1.2 * n)
            fade = (1.0 - t * t) * show
            out = _lerp(out, c1, (np.clip(FX["RING_BAND"] * band * (0.45 + 1.1 * n) + FX["RING_WAKE"] * wake, 0.0, 0.92) * fade)[..., None])
            out = _screen(out, (c2 * (FX["RING_CORE"] * np.exp(-i * i) * (0.40 + 1.2 * n))[..., None] + c1 * (0.25 * wake)[..., None]) * fade[..., None])
        age = fx["burst"]
        if 0.0 <= age < L["SYS_RIM_S"]:
            on = (selfc > 0.0) & (np.abs(vx) < L["AURA_BOX"][0]) & (np.abs(vy) < L["AURA_BOX"][1])
            c = C["ember"] if fx["hawk"] > 0.5 and "cerise_hawk" not in _FLAGS else _lerp(C["system"], C["ice"], L["SYS_RIM_MIX"])
            rim = _edge(saud, FX["RIM_PX"], s, W, H) * (1.0 - age / L["SYS_RIM_S"]) * FX["RIM_A"] * selfc * sysb
            out = np.where(on[..., None], _screen(out, c * rim[..., None]), out)
    age, s = fx["flash"], fx["flash_scale"]
    if 0.0 <= age < L["SYS_FLASH_S"] and s > 0.0:
        gb = np.ones((H, W)) if "flash_through_men" in _FLAGS else _mask_of(D, fx["flash_depth"] - L["SYS_GATE_BEHIND_CM"], FX["GATE_SOFT_CM"])
        gx, gy = _grid(D.shape, fx["flash_x"], fx["flash_y"], s)
        gr, pf = np.hypot(gx, gy), 1.0 / H / s
        hold = L["SYS_FLASH_HOLD_S"]
        gk = age / hold if age < hold else 1.0 - (age - hold) / (L["SYS_FLASH_S"] - hold)
        gt = age / L["SYS_FLASH_S"]
        ring = _lerp(*L["SYS_FLASH_RING"], 1.0 - (1.0 - gt) ** 2)
        d = gr - ring
        b = d / max(0.6 * (L["SYS_FLASH_RING_W"] * (1.0 - gt) + 1.0), 1.3 * pf)
        w = np.where(d < 0.0, np.exp(np.minimum(d, 0.0) / (0.13 * ring + 2.0)), 0.0)
        rg = L["SYS_FLASH_PX"] * max(gk, 1e-3)
        star = halo = 0.0
        for q in range(4):
            cx, cy = math.cos(0.78539816 * q), math.sin(0.78539816 * q)
            u, v = gx * cx + gy * cy, -gx * cy + gy * cx
            t = np.clip(1.0 - np.abs(u) / (rg * (1.0 if q in (0, 2) else L["SYS_FLASH_SHORT"])), 0.0, 1.0)
            n = v / np.maximum(FX["GATE_RAY"] * rg * t, 1.1 * pf)
            m = v / (FX["GATE_RAY_GLOW"] * rg * t + 2.0 * pf)
            star = star + np.exp(-n * n) * np.maximum(t, 1e-6) ** 1.2
            halo = halo + np.exp(-m * m) * t
        c, o = gr / (L["SYS_FLASH_CORE"] * rg), gr / (0.72 * rg)
        out = _lerp(out, C["system"], (np.clip((0.85 * np.exp(-b * b) + 0.30 * w) * (1.0 - gt), 0.0, 0.90) * gb)[..., None])
        out = _lerp(out, C["system"], (np.clip(0.55 * np.exp(-o * o) + 0.45 * halo, 0.0, 0.85) * min(1.0, 1.4 * gk) * gb)[..., None])
        out = _screen(out, C["ice"] * (np.clip(star + 1.2 * np.exp(-c * c), 0.0, 1.0) * min(1.0, 1.6 * gk) * gb)[..., None])
    age, s = fx["trail"], fx["trail_scale"]
    if 0.0 <= age < L["SYS_TRAIL_S"] and s > 0.0:
        q = _curve([(x * W / H / s, y / s) for x, y in fx["trail_pts"]], FX["TRAIL_CUTS"])
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        tx, ty = (xx + 0.5) / H / s, (yy + 0.5) / H / s
        pts = np.array([(x * W / H / s, y / s) for x, y in fx["trail_pts"]])
        bound = 24.0 if "tight_trail_box" in _FLAGS else FX["TRAIL_BOUND"]      # (as it was until 2026-12-23)
        lo, hi = pts.min(axis=0) - bound, pts.max(axis=0) + bound
        box = (tx > lo[0]) & (ty > lo[1]) & (tx < hi[0]) & (ty < hi[1])
        tb = np.ones((H, W)) if "trail_through_men" in _FLAGS else _mask_of(D, fx["trail_depth"] - FX["BEHIND_CM"], FX["SOFT_CM"])
        pf = 1.0 / H / s
        keep = 1.0 if "still_trail" in _FLAGS else 1.0 - max(age - L["SYS_TRAIL_HOLD_S"], 0.0) / (L["SYS_TRAIL_S"] - L["SYS_TRAIL_HOLD_S"])
        left = 1.0 - age / L["SYS_TRAIL_S"]
        dist, along, sign = np.full((H, W), 1e9), np.zeros((H, W)), np.ones((H, W))
        for (a, u0), (b, u1) in zip(q, q[1:]):
            g = b - a
            h = np.clip(((tx - a[0]) * g[0] + (ty - a[1]) * g[1]) / max(float(g @ g), 1e-6), 0.0, 1.0)
            d = np.hypot(tx - a[0] - g[0] * h, ty - a[1] - g[1] * h)
            near = d < dist
            sign = np.where(near, np.where(g[0] * (ty - a[1]) - g[1] * (tx - a[0]) < 0.0, -1.0, 1.0), sign)
            dist, along = np.where(near, d, dist), np.where(near, u0 + (u1 - u0) * h, along)
        burn = fx["trail_burn"] > 0.5 and "pink_fire" not in _FLAGS
        life = np.clip(1.0 - along / max(keep, 1e-6), 0.0, 1.0)
        full = np.ones_like(life) if "untapered_trail" in _FLAGS else np.maximum(life, 1e-6)
        wide = np.maximum((FX["TRAIL_FIRE_W"] if burn else FX["TRAIL_W"]) * full ** 0.75, 1.2 * pf)
        clear = _smooth(*(FX["TRAIL_FIRE_CLEAR"] if burn and "blunt_trail" not in _FLAGS else (L["SYS_TRAIL_CLEAR"] - 2.0, L["SYS_TRAIL_CLEAR"] + 2.0)),
                        np.hypot(tx - q[0][0][0], ty - q[0][0][1]))
        swoosh = L["SWOOSH"] > 0.5 and not burn                   # (the comic's, for the light one)
        on_him = FX["SWOOSH_ON_HIM" if swoosh else "TRAIL_ON_HIM"]
        show = tb * clear * (1.0 - (0.0 if ("swoosh_on_him" if swoosh else "trail_on_him") in _FLAGS else (1.0 if burn else 1.0 - on_him)) * selfc) * box
        if fighter is not None and not burn and "trail_on_men" not in _FLAGS:
            show = show * (1.0 - np.clip(_self(fighter > 0) - selfc, 0.0, 1.0) * (1.0 - FX["TRAIL_ON_MAN"]))
        al = np.maximum(life, 1e-6) ** 1.1 * left
        e = dist / wide
        if burn:
            # licks of fire drawn out along the path, streaming back from the contact and waving toward
            # the tail; yellow where the fist is, red where it has been
            run = FX["TRAIL_FIRE_RUN"] * age
            wave = _nz(along * FX["TRAIL_FIRE_N"] * 0.8 - run * 1.3, np.full_like(along, 40.5), 9.0)
            off = sign * dist + (wave - 0.5) * FX["TRAIL_FIRE_SWAY"] * np.clip(2.0 * along, 0.0, 1.0)
            ef = np.abs(off) / wide
            n1 = _nz(along * FX["TRAIL_FIRE_N"] - run, off / FX["TRAIL_TEAR"] + 40.0, 7.0)
            n2 = _nz(along * 2.1 * FX["TRAIL_FIRE_N"] - 1.6 * run, off / (0.5 * FX["TRAIL_TEAR"]) + 40.0, 8.0)
            if "smudge_fire" in _FLAGS:      # (blobs on the screen, not licks along the path)
                n1 = _nz(tx / FX["TRAIL_TEAR"], (ty + 70.0 * age) / FX["TRAIL_TEAR"], 7.0)
                n2 = _nz(tx / (0.4 * FX["TRAIL_TEAR"]), (ty + 110.0 * age) / (0.4 * FX["TRAIL_TEAR"]), 8.0)
            t = np.clip(np.clip(1.0 - ef * ef, 0.0, 1.0) * 1.45 * (0.40 + 0.60 * life) - (1.00 - 0.45 * life) * (0.65 * n1 + 0.35 * n2) + 0.05, 0.0, 1.0) * max(left, 1e-6) ** 0.6
            col = _fire_ramp(np.clip(t * (1.05 - 0.50 * np.clip(along, 0.0, 1.0)), 0.0, 1.0), tuple(np.array(FX[c]) for c in ("FIRE_DEEP", "FIRE_COLD", "FIRE_MID", "FIRE_HOT")))
            # (gone where the trail has drawn back: left a pixel wide, it lay over the sky as a scratch)
            new = _lerp(out, col, (_smooth(0.0, 0.35, t) * (1.0 if "scratch_fire" in _FLAGS else _smooth(0.0, 0.25, life)) * 0.95 * show)[..., None])
            new = _screen(new, np.array(FX["FIRE_MID"]) * (np.exp(-e * e / 3.61) * 0.24 * al * show)[..., None])
        elif swoosh:
            # the comic's: a flat white crescent, thickest SWOOSH_PEAK down it, and a thin arc outside it
            turn = -1.0 if (pts[2][0] - pts[0][0]) * (pts[5][1] - pts[2][1]) - (pts[2][1] - pts[0][1]) * (pts[5][0] - pts[2][0]) < 0.0 else 1.0
            if "arc_inside" in _FLAGS:
                turn = -turn
            o = -turn * sign * dist
            ks = np.clip(along / max(keep, 1e-6), 0.0, 1.0)
            thin = 0.35 + 0.65 * min(max(keep, 0.0), 1.0)
            live = (along < keep).astype(float)
            g = math.log(0.5) / math.log(FX["SWOOSH_PEAK"])
            belly = np.maximum(np.sin(math.pi * np.maximum(ks, 1e-6) ** g), 0.0) ** 0.8
            ww = FX["SWOOSH_W"] * thin * (1.0 if "blunt_swoosh" in _FLAGS else belly) * live
            r = np.maximum(np.hypot(tx - q[0][0][0], ty - q[0][0][1]) - L["SYS_TRAIL_CLEAR"], 0.0)
            b = np.minimum(ww, 0.9 * r)
            aa = pf * (12.0 if "soft_swoosh" in _FLAGS else 1.0)
            cov = np.clip((b - o) / aa + 0.5, 0.0, 1.0) * np.clip((o + FX["SWOOSH_IN"] * b) / aa + 0.5, 0.0, 1.0) * np.clip(b / aa, 0.0, 1.0)
            u = np.clip((ks - FX["SWOOSH_ARC"][0]) / (FX["SWOOSH_ARC"][1] - FX["SWOOSH_ARC"][0]), 0.0, 1.0)
            wa = np.minimum(FX["SWOOSH_ARC_W"] * thin * np.sin(math.pi * u), 0.5 * r) * live
            if "no_outer_arc" not in _FLAGS:
                cov = np.maximum(cov, np.clip((wa - np.abs(o - ww - FX["SWOOSH_OUT"])) / aa + 0.5, 0.0, 1.0) * np.clip(wa / (0.5 * aa), 0.0, 1.0))
            new = _lerp(out, np.array(FX["SWOOSH_COL"]), (cov * FX["SWOOSH_A"] * min(max(3.0 * left, 0.0), 1.0) * show)[..., None])
        else:
            g = np.exp(-e * e / FX["TRAIL_GLOW"] ** 2)
            m = dist / np.maximum(FX["TRAIL_CORE"] * wide, 0.8 * pf)
            body = (e < 1.0).astype(float) if "hard_trail" in _FLAGS else np.exp(-e * e)
            fine = _nz(along * FX["TRAIL_FINE"][0] + 3.0, sign * dist / FX["TRAIL_FINE"][1] + 40.0, 6.0)
            fine = 0.9 if "neon_trail" in _FLAGS or "hard_trail" in _FLAGS else 0.15 + 1.7 * fine * fine * 1.6
            new = _lerp(out, C["system"], (np.clip(FX["TRAIL_A"] * body * fine, 0.0, 1.0) * al * show)[..., None])
            new = _screen(new, (C["ice"] * (FX["TRAIL_HOT"] * np.exp(-m * m))[..., None] + C["system"] * (0.04 + 0.45 * np.clip(new, 0.0, 1.0)) * g[..., None]) * (al * show)[..., None])
        out = np.where(box[..., None], new, out)
    return out


def edges(out, wound=0.0, quest=-1.0):
    """hlsl_edges(): the wound (0..1) and the quest's age."""
    import numpy as np
    L, C = _look(), _colours()
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u, v, asp = (xx + 0.5) / W, (yy + 0.5) / H, W / H
    e = np.minimum(np.minimum(u, 1.0 - u) * asp, np.minimum(v, 1.0 - v))
    if wound > 0.0:
        n = _nz(u * asp / FX["WOUND_CELL"], v / FX["WOUND_CELL"], 7.0)
        band = FX["WOUND_DEPTH"] * (L["WOUND_BAND"] + L["WOUND_TEAR"] * 2.0 * n) * (0.35 + 0.65 * wound)
        a = np.clip(1.0 - e / band, 0.0, 1.0)
        a = (a > 0.0).astype(float) if "torn_wound" in _FLAGS else a * a * (3.0 - 2.0 * a)
        out = _lerp(out, C["blood"], (L["WOUND_ALPHA"] * a)[..., None])
    if 0.0 <= quest < L["SYS_QUEST_S"]:
        b = max(2.0 * L["SYS_QUEST_BAND"] * min(min(quest / L["SYS_QUEST_IN_S"], 1.0), min((L["SYS_QUEST_S"] - quest) / L["SYS_QUEST_OUT_S"], 1.0)), 1e-6)
        q = e / b
        out = _lerp(out, C["system"], (L["SYS_QUEST_A"] * np.exp(-4.0 * q * q))[..., None])
        out = _screen(out, C["ice"] * (0.80 * np.exp(-q * q / (L["SYS_QUEST_LINE"] ** 2)))[..., None])
    return out


def effects(S, D, sh=None, fist=None, burn=None, saud=None, aura=None, sysfx=None, fighter=None, wound=0.0, quest=-1.0):
    """Everything above on a display-valued picture, in the frame's order --
    in the comic, comic_fx.py's drawn effects in place of it. `saud` his
    outline and `fighter` every man's (H,W bool), for the rage, the System's
    events and the trail."""
    import numpy as np
    if _look()["COMIC_FX"] > 0.5:
        import comic_fx
        return comic_fx.effects(S, D, sh, fist, burn, saud, aura, sysfx, fighter, wound, quest)
    out = air(S, D, sh) if sh else S
    if fist or burn:
        out = fire(out, D, fist, burn, saud)
    his = np.zeros(D.shape, bool) if saud is None else saud
    if aura:
        out = power(out, D, his, aura)
    if sysfx:
        out = system(out, D, his, sysfx, fighter)
    if sh:
        out = shock(out, D, sh, S, aura.get("level", 0.0) if aura else 0.0, fighter)
    return edges(out, wound, quest) if wound > 0.0 or quest >= 0.0 else out


# ------------------------------------------------------------------ checks
BITES = ("no_air", "no_flash", "no_dust", "no_ground", "all_round", "still_sparks", "never_cools", "smooth_dust",
         "glowing_dust", "through_men", "bends_men", "ghosts", "hard_edges", "fire_on_hand",
         # 2026-12-23
         "stair_edges", "cut_ground", "blind_fan", "short_reach", "guard_as_hit", "guard_forward", "no_parry_ring",
         "round_fire", "late_fire", "thin_fire", "hides_man", "smooth_fire", "no_fire_light", "burn_through_men",
         "aura_on_saud", "aura_through_men", "flat_aura", "eyes_through_hands", "hard_pillar", "hard_ring",
         "pillar_on_saud", "pillar_through_men", "sys_on_men", "cerise_hawk", "flash_through_men",
         "hard_trail", "cornered_trail", "still_trail", "untapered_trail", "trail_through_men", "trail_on_him", "trail_on_men", "pink_fire",
         "torn_wound",
         # ... "improve super hits"
         "flat_ring", "no_light", "fog_light", "patchy_dust", "ball_of_smoke", "still_ground", "no_grit", "no_wave", "gold_rage",
         "fiery_blast", "stair_flame", "cold_hand", "neon_trail", "blunt_trail", "tight_trail_box",
         "dust_over_legs", "dust_behind_men",
         # ... "improve game border render"
         "ringed_rage", "ringed_edge", "square_noise", "tilted_noise", "spoked_rage", "cut_box", "tight_box",
         # 2026-12-31, "improve hits"
         "no_star", "no_snap", "dust_on_face", "thick_over_man", "hard_man",
         # ... "fix fire vsf"
         "white_flame", "flame_on_arm", "pale_fringe", "stiff_flame", "no_holes", "halo_man", "smudge_fire", "scratch_fire",
         # 2027-01-01, the comic's swoosh
         "blunt_swoosh", "no_outer_arc", "arc_inside", "soft_swoosh", "swoosh_on_him")


def _alone(pic, D, sh, S=None, rage=0.0, on=(), fighter=None):
    """shock() with only the parts named in `on` (FX's *_A keys, and N)."""
    parts = ("N", "FLASH_A", "STAR_A", "SNAP_A", "LIGHT_A", "DUST_A", "GROUND_A", "GRIT_A", "WAVE_A", "PARRY_A")
    keep = {k: FX[k] for k in parts}
    try:
        for k in parts:
            if k not in on:
                FX[k] = tuple(type(v)(0) for v in FX[k]) if isinstance(FX[k], tuple) else 0.0
        return shock(pic, D, sh, S, rage, fighter)
    finally:
        FX.update(keep)


def check():
    """The light trail and everything else on the look without the comic,
    the comic's swoosh with it; the style the header asks for put back."""
    import anime_look as AL
    on = AL._ON
    try:
        AL.apply_style(False)
        _check_light()
        AL.apply_style(True)
        _check_swoosh()
    finally:
        AL.apply_style(on)


def _check_swoosh():
    """The comic's trail: a flat white crescent, a sharp point at each end, a
    thin arc outside its bend, hidden by anyone, drawn back and gone."""
    import numpy as np
    H, W = 240, 320
    s = 0.016
    px = s * H                                     # one figure pixel, in screen pixels
    grey = np.full((H, W, 3), 0.25)
    nobody = np.zeros((H, W), bool)
    far, near = np.full((H, W), 1400.0), np.full((H, W), 500.0)
    diff = lambda a, b: np.abs(a - b).max(axis=2)
    line = tuple((0.80 - 0.12 * i, 0.5) for i in range(6))       # straight, the contact first
    tr = dict(trail=0.05, trail_pts=line, trail_depth=600.0, trail_scale=s)
    o = system(grey, far, nobody, tr)
    lit = diff(o, grey) > 0.02
    flat = np.abs(o - np.array(FX["SWOOSH_COL"])).max(axis=2) < 0.05
    assert lit.sum() > 600 and flat.sum() > 0.75 * lit.sum(), "the swoosh is not flat white (%.2f of it)" % (flat.sum() / max(lit.sum(), 1))
    assert (np.abs(_grid((H, W), 0.5, 0.5, s)[1])[lit]).max() < 11.0, "the swoosh glows past its own arc"

    def runs(col):
        """The lit runs down one column: (first row, length)."""
        on = np.flatnonzero(np.diff(np.concatenate(([0], col.astype(int), [0]))))
        return [(a, b - a) for a, b in zip(on[::2], on[1::2])]

    def body(t):
        """Thickness of the crescent itself, `t` of the way from contact to tail."""
        col = lit[:, int(round((0.80 - 0.60 * t) * W))]
        return max([n for a, n in runs(col) if a <= 0.5 * H + px and a + n >= 0.5 * H - px] or [0])
    belly = body(0.3)
    assert belly > 5.0 * px, "the swoosh is thin in its belly (%.1f px)" % (belly / px)
    assert body(0.97) < 0.3 * belly and body(0.1) < 0.4 * belly, \
        "the swoosh is blunt at an end (%.2f at the tail, %.2f at the head)" % (body(0.97) / belly, body(0.1) / belly)
    two = runs(lit[:, int(round((0.80 - 0.60 * 0.35) * W))])
    assert len(two) == 2 and min(n for _, n in two) < 0.4 * max(n for _, n in two), "the swoosh has no thin arc beside it (%d runs)" % len(two)
    # the arc is outside the bend: a half circle about the middle
    R = 14.0
    bend = tuple(((0.5 * W + R * px * math.cos(math.radians(30.0 * i))) / W, (0.5 * H + R * px * math.sin(math.radians(30.0 * i))) / H) for i in range(6))
    lb = diff(system(grey, far, nobody, dict(tr, trail_pts=bend)), grey) > 0.5
    rad = np.hypot(*_grid((H, W), 0.5, 0.5, s))
    assert (lb & (rad > R + FX["SWOOSH_W"] + 1.0)).sum() > 100 and (lb & (rad < R - 0.6 * FX["SWOOSH_W"])).sum() == 0, \
        "the swoosh's arc is not outside its bend"
    # drawn under nobody: not over a nearer man, him, or the man it crosses
    assert diff(system(grey, near, nobody, tr), grey).max() == 0.0, "the swoosh is drawn over a nearer man"
    assert diff(system(grey, far, ~nobody, tr), grey).max() < 0.02, "the swoosh is drawn over him"
    other = np.zeros((H, W), bool)
    other[:, W // 2:] = True
    ot = diff(system(grey, far, nobody, tr, fighter=other), grey)
    assert ot[:, W // 2 + 3:].max() < 0.01 and ot[:, :W // 2 - 3].max() > 0.5, "the swoosh is drawn over the man it crosses"
    # held whole, then drawn back into the contact
    assert diff(system(grey, far, nobody, dict(tr, trail=0.15)), o).max() < 0.01, "the swoosh changes while it is held"
    late = diff(system(grey, far, nobody, dict(tr, trail=0.30)), grey)
    assert late[:, :int(0.55 * W)].max() < 0.01 and late.max() > 0.2, "the swoosh's tail is not drawn back"
    fr = system(grey, far, nobody, dict(tr, trail_burn=1.0))
    m = diff(fr, grey) > 0.2
    assert m.sum() > 60 and (fr[m][:, 1] > fr[m][:, 2]).mean() > 0.9, "a burning punch's trail is not fire in the comic"


def _check_light():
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
    for tier, life in enumerate(FX["LIFE"], 1):
        assert (diff(shock(grey, far, sh(tier=tier, age=0.2 * life)), grey) > 0.02).sum() > 60, "tier %d draws nothing" % tier
        assert diff(effects(grey, far, sh(tier=tier, age=life)), grey).max() == 0.0, "tier %d outlives its time" % tier
        assert diff(effects(grey, near, sh(tier=tier, age=0.2 * life)), grey).max() == 0.0, "a nearer man does not hide a blow"
    # the air bends the picture, on its ring only, and only from a heavy blow
    b = diff(air(lines, far, sh(tier=2, age=0.08)), lines)
    k = 0.08 / FX["AIR_S"][0]
    ring = _lerp(*FX["AIR_R"][0], 1.0 - (1.0 - k) ** 2)
    thin = np.hypot(rx / FX["RING_THIN"], ry)            # (this blow goes across the picture: its ring is seen from the side)
    assert b.max() > 0.03, "a heavy blow does not bend the air"
    assert b[np.abs(thin - ring) > 4.0 * FX["AIR_W"][0]].max() < 0.01, "the air bends away from its ring, which stands round the blow's line"
    for tier in (1, 4, 5):
        assert diff(air(lines, far, sh(tier=tier, age=0.05)), lines).max() == 0.0, "a blow of tier %d bends the air" % tier
    men = np.full((H, W), 930.0)
    assert diff(air(lines, men, sh(tier=3, age=0.10)), lines).max() == 0.0, "the air bends a man beside the blow"
    # (2026-12-23: the ring stands round the blow's line now, RING_THIN as far along it, so the man stands
    # that much nearer for it to pass him; and it bends the air by a pixel, so his ghost would lie in the
    # pixel beside him. With him 30 px away and that pixel left out, as it was, breaking this showed nothing.)
    edge = 30.0 * FX["RING_THIN"]
    half = np.where(rx > edge, 930.0, 1400.0)             # a white man standing where the ring passes
    man = np.where((rx > edge)[..., None], 1.0, lines)
    assert max(air(man, half, sh(tier=3, age=a))[rx < edge].max() for a in (0.034, 0.040)) < 0.5, "the bent air draws a man twice"
    # the flash: brightest at the contact, warm, gone in its time
    keep = FX["N"]
    FX["N"] = (0, 0, 0, 0, 0)            # the flash alone: the sparks brighten the contact too
    try:
        f0 = shock(grey, far, sh(tier=2, age=0.0))
    finally:
        FX["N"] = keep
    at = f0[int(0.45 * H), W // 2]
    assert at.min() > 0.5 and at[0] > at[2], "no warm flash at the contact (%s)" % np.round(at, 2)
    # 2026-12-31: thin spikes out of the contact as it lands (and off a guard), its middle left to the flash; a parry
    # keeps its glint and has none
    for tier in (1, 2, 3, 4):
        L = FX["STAR_L"][tier - 1]
        st = diff(_alone(grey, far, sh(tier=tier, age=0.01), on=("STAR_A",)), grey)
        round_ = (rad > 0.35 * L) & (rad < 0.6 * L)
        assert (st[round_] > 0.2).sum() > 4 and (st[round_] > 0.2).mean() < 0.55 and st[rad < 1.0].max() < 0.2, \
            "tier %d lands with no spikes out of the contact" % tier
    assert diff(_alone(grey, far, sh(tier=5, age=0.01), on=("STAR_A",)), _alone(grey, far, sh(tier=5, age=0.01))).max() == 0.0, "a parry throws the spikes too"
    # ... and a small ring snapping out of a light and a heavy hit
    for tier in (1, 2):
        age = 0.5 * FX["SNAP_S"][tier - 1]
        nr = diff(_alone(grey, far, sh(tier=tier, age=age), on=("SNAP_A",)), grey)
        want = _lerp(FX["SNAP_R0"][tier - 1], FX["SNAP_R1"][tier - 1], 0.75)
        assert nr[np.abs(rad - want) < 1.0].mean() > 0.12 and nr[np.abs(rad - want) > 4.0].max() < 0.02, "no ring snaps out of a tier %d blow" % tier
    # ... and its dust keeps off the man it is on (and any other): it lay over the face it struck
    him = (np.abs(rx) < 30.0) & (np.abs(ry) < 30.0)
    inner = (np.abs(rx) < 26.0) & (np.abs(ry) < 26.0)
    for tier in (1, 2):
        on = lambda f: diff(_alone(grey, far, sh(tier=tier, age=0.3 * FX["LIFE"][tier - 1]), on=("DUST_A",), fighter=f), grey)[inner].max()
        assert on(None) > 0.03 and on(him) < 0.2 * on(None), "a tier %d blow's dust lies over the man it struck" % tier
    # sparks: along a light blow, flying out, cooling
    hot = lambda f: (f[..., 0] - f[..., 2]) > 0.10
    l1, l2 = hot(shock(grey, far, sh(tier=1, age=0.03))), hot(shock(grey, far, sh(tier=1, age=0.11)))
    ang = np.degrees(np.abs(np.arctan2(ry, rx)))
    go = l2 & (rad > 7.0)
    assert go.sum() > 6 and ang[go].max() < 360.0 * FX["FAN"][0] + 25.0, "a light blow's sparks are not along it"
    assert np.median(rad[l2]) > 1.5 * np.median(rad[l1]), "the sparks do not fly out"
    end_on = hot(shock(grey, far, sh(tier=1, age=0.11, dir=(0.1, 0.0)))) & (rad > 7.0)
    assert (ang[end_on] > 100.0).sum() > 6, "a blow at the camera throws its sparks to one side"

    def warmth(age):
        f = shock(np.zeros((H, W, 3)), far, sh(tier=3, age=age))
        m = (f[..., 0] > 0.30) & (f[..., 0] - f[..., 2] > 0.15)
        return (f[m][:, 1] / f[m][:, 0]).mean()
    assert warmth(0.42) < warmth(0.18) - 0.05, "the sparks do not cool"
    # a blow a guard stops: pale, and back at the man who threw it; a parry: a white ring of light, wider as it goes
    black = np.zeros((H, W, 3))
    for tier, age in ((4, 0.09), (5, 0.12)):
        g = shock(black, far, sh(tier=tier, age=age))
        m = g[..., 0] > 0.25
        assert m.sum() > 30 and (g[m][:, 2] / g[m][:, 0]).mean() > 0.55, "a stopped blow (tier %d) is as orange as a landed one" % tier
    g = shock(black, far, sh(tier=4, age=0.09))[..., 0]
    assert (g * (rx < -6.0)).sum() > 3.0 * (g * (rx > 6.0)).sum(), "a guard does not throw a blow's sparks back"
    keep = FX["N"], FX["GLINT_S"]
    FX["N"], FX["GLINT_S"] = (0, 0, 0, 0, 0), 1e-6
    try:
        for age in (0.05, 0.12):
            g = shock(black, far, sh(tier=5, age=age))[..., 0] * (rad > 10.0)
            want = _lerp(*FX["PARRY_R"], 1.0 - (1.0 - age / FX["PARRY_S"]) ** 2)
            assert g.max() > 0.15 and abs(rad.flat[g.argmax()] - want) < 2.5, "a parry has no ring of light at %.0f px" % want
    finally:
        FX["N"], FX["GLINT_S"] = keep
    # nothing of a blow is cut off where the loops stop
    keep = dict(FX)
    try:
        for i, life in enumerate(FX["LIFE"]):
            for share in (0.5, 0.96):
                f = shock(grey, far, sh(tier=i + 1, age=share * life))
                if "short_reach" in _FLAGS:
                    rim = np.abs(rad - 0.45 * _reach(i)) < 1.5
                else:
                    rim = np.abs(rad - _reach(i)) < 1.5
                keepg, FX["GROUND_A"] = FX["GROUND_A"], 0.0
                f = shock(grey, far, sh(tier=i + 1, age=share * life))
                FX["GROUND_A"] = keepg
                if rim.any():
                    assert diff(f, grey)[rim].max() < 0.02, "tier %d is cut off at its reach" % (i + 1)
    finally:
        FX.update(keep)
    # its light: what stands near is brighter in its own colours, a man's
    # stripes as far apart as they were, no fog over him
    only = lambda pic, D=far, S=None, rage=0.0, on=(), fighter=None, **k: _alone(pic, D, sh(**k), S, rage, on, fighter)
    coat = np.repeat((0.10 + 0.20 * (np.floor(xx / 6.0) % 2))[..., None], 3, axis=2)
    lit = only(coat, np.full((H, W), 905.0), on=("LIGHT_A",), tier=3, age=0.03).mean(axis=2)
    band = (rad > 14.0) & (rad < 34.0)
    pale, dark_ = lit[band & (coat[..., 0] > 0.2)].mean(), lit[band & (coat[..., 0] < 0.2)].mean()
    assert pale > 1.25 * 0.30, "a super hit throws no light on the man it hits"
    assert pale / dark_ > 2.2, "a hit's light lies over the man as fog (his light and dark %.1f apart, of 3)" % (pale / dark_)
    # dust: one colour whatever is behind it (what it covers shows through in
    # proportion), the light of the place it is in
    three = [only(np.full((H, W, 3), v), S=coat, on=("DUST_A",), tier=2, age=0.16) for v in (0.06, 0.40, 0.74)]
    assert diff(three[1], 0.5 * (three[0] + three[2])).max() < 0.005, "a puff of dust is one colour over the sky and another over a man"
    white = np.ones((H, W, 3))
    near_ = rad < 16.0
    assert diff(only(white, on=("DUST_A",), tier=3, age=0.09, ember=1.0), white)[near_].max() < 0.02, "smoke lies over the fire of a burning punch as it lands"
    # a super hit's ring of pressure, round the blow's line
    w = only(black, on=("WAVE_A",), tier=3, age=0.08)[..., 0]
    want = _lerp(*FX["WAVE_R"], 1.0 - (1.0 - 0.08 / FX["WAVE_S"]) ** 2)
    assert w.max() > 0.08 and w[np.abs(thin - want) > 3.0 * FX["WAVE_W"]].max() < 0.02, "a super hit stands no ring of pressure round its line"
    # the finisher's sparks: some in his rage's colour, only while it burns, and none in a burning punch's
    pinks = lambda f: ((f[..., 2] > f[..., 1] + 0.06) & (f[..., 0] > 0.25)).sum()
    golds = lambda f: ((f[..., 1] > f[..., 2] + 0.06) & (f[..., 0] > 0.25)).sum()
    f1, f0, f2 = (only(black, rage=r, on=("N",), tier=3, age=0.20, ember=q) for r, q in ((1.0, 0.0), (0.0, 0.0), (1.0, 1.0)))
    assert pinks(f1) > 40 and golds(f1) > 40, "the finisher's sparks are not his rage's (%d pink, %d gold)" % (pinks(f1), golds(f1))
    assert pinks(f0) == 0 and pinks(f2) == 0, "a cold super hit's sparks, or a burning punch's, are his rage's"
    # dust: there, torn and not a smooth disc, and dark in a dark place
    side = (rad < 22.0) & (rx > 0.0)

    dust = lambda pic, D=far, **k: only(pic, D, on=("DUST_A", "GROUND_A"), **k)      # the dust alone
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
    # ... and it lies on the floor in front of him: the floor runs nearer the
    # camera down the picture, and the cloud is not cut across it in a line
    floor = 900.0 - 1.22 * 3.3 * np.maximum(gy, -20.0)
    g = diff(dust(grey, floor, tier=3, age=0.25), grey)
    ahead = (np.abs(gx) < 60.0) & (gy > 11.0) & (gy < 24.0)
    assert g[ahead].max() > 0.5 * diff(dust(grey, tier=3, age=0.25), grey)[ahead].max(), "the cloud is cut off in front of him"
    # ... and it goes behind the legs it is not in front of (2026-12-23): a man on the foot point, his legs as deep as
    # the blow. The ring's far side lay over them, its edge a straight line across his shins (0.07 of them; now 0.000);
    # what rolls out in front of him still hides his feet (0.090 of them, the bare floor 0.091)
    legs = (np.abs(gx) < 9.0) & (gy < 3.0)
    stand = np.where(legs, 900.0, floor)
    shin, feet = legs & (np.abs(gx) < 6.0) & (gy > -30.0) & (gy < -10.0), legs & (np.abs(gx) < 6.0) & (gy > -4.0) & (gy < 2.0)
    ring = lambda D_, men, a: diff(only(grey, D_, on=("GROUND_A",), fighter=men, tier=3, age=a), grey)
    over = max(ring(stand, legs, a)[shin].mean() for a in (0.10, 0.25))
    assert over < 0.02, "the ring of dust lies over the legs of the man it is behind (%.3f of them)" % over
    at_feet = (ring(stand, legs, 0.10)[feet].mean(), ring(floor, None, 0.10)[feet].mean())
    assert at_feet[0] > 0.6 * at_feet[1], "the dust in front of a man is gone from his feet (%.3f, the bare floor %.3f)" % at_feet
    # ... it rolls out from his feet, and grit flies up out of it and falls
    out_ = [np.abs(gx)[diff(only(grey, on=("GROUND_A",), tier=3, age=a), grey) > 0.05].max() for a in (0.10, 0.42)]
    assert out_[1] > out_[0] + 25.0, "the dust off the ground does not roll out (%.0f px, then %.0f)" % tuple(out_)
    grit = [diff(only(grey, on=("GRIT_A",), tier=3, age=a), grey) > 0.02 for a in (0.10, 0.66)]
    assert grit[0].sum() > 12 and gy[grit[0]].min() < -12.0, "a super hit throws up no grit"
    assert not grit[1].any() or gy[grit[1]].min() > -32.0, "the grit does not fall"
    # no edge is a stair: across a man's outline an effect goes through steps between
    wall = np.where(xx < 170, 1400.0, 500.0)
    m = _mask_of(wall, 860.0, FX["SOFT_CM"])[:, 160:180]
    assert ((m > 0.05) & (m < 0.95)).any(), "a man's edge against an effect is a stair"
    # the fire: off the back of the fist, never on it
    fist = dict(heat=1.0, x=0.5, y=0.5, dir=(0.0, -1.0), depth=600.0, scale=0.0042, time=0.3)
    fr = fire(grey, far, fist)
    fx, fy = _grid((H, W), 0.5, 0.5, 0.0042)
    fr_r = np.hypot(fx, fy)
    up = diff(fr, grey) > 0.35
    assert up.sum() > 80 and fy[up].min() < -14.0 and fy[up].max() < 10.0, "the flame does not run along the forearm"
    assert diff(fire(grey, near, fist), grey).max() == 0.0, "the flame is drawn over the hand"
    # its light on the hand, and the hand's edge against it no stair
    hand = fire(grey, np.full((H, W), 600.0), fist)[fr_r < 8.0]
    assert (hand[:, 0] - hand[:, 2]).mean() > 0.06, "the hand is cold in front of its own fire"
    cut = diff(fire(grey, np.where(xx < 160, 1400.0, 500.0), fist), grey)
    full = diff(fire(grey, far, fist), grey)
    share = (cut / np.maximum(full, 1e-6))[(full > 0.35) & (xx > 156) & (xx < 164)]
    assert ((share > 0.1) & (share < 0.9)).any(), "the hand's edge against the flame is a stair"
    # (2026-12-31, "fix fire vsf") on the brightest sky it keeps its red and orange -- screened, it
    # was a white candle -- and it is hardly drawn over Saud's own arm behind the fist
    pale = np.zeros((H, W, 3)) + np.array((0.70, 0.84, 0.92))
    o = fire(pale, far, dict(fist, heat=1.25))
    m = diff(o, pale) > 0.2
    assert m.sum() > 200 and (o[m][:, 0] - o[m][:, 2]).mean() > 0.35, "the flame is a white candle against the sky"
    arm = (np.abs(fx) < 8.0) & (fy < -4.0) & (fy > -30.0)
    back = np.where(arm, 640.0, 1400.0)
    over, bare = (diff(fire(grey, back, fist, None, who), grey) for who in (arm, None))
    zone = arm & (bare > 0.2)
    assert zone.sum() > 80 and over[zone].mean() < 0.75 * bare[zone].mean(), "the flame lies over Saud's own arm"
    # ... and no pale fringe of sky between it and what stands in front of it, him included: the sky beside
    # him takes the whole flame, and the pixel on his edge, half sky, takes much of it
    free = fire(grey, far, fist)
    lit = diff(free, grey)[:, 160] > 0.3
    for D_, who in ((np.where(xx < 160, 1400.0, 500.0), None), (np.where(xx < 160, 1400.0, 640.0), xx >= 160)):
        cut = fire(grey, D_, fist, None, who)
        rim = np.abs(cut - free)[:, 156:160].max()
        edge = np.median(diff(cut, grey)[lit, 160] / diff(free, grey)[lit, 160])
        assert rim < 0.02 and edge > 0.4, "a pale fringe of sky between the flame and what stands in front of it (%.3f, %.2f)" % (rim, edge)
    # ... and it wanders as it runs out, not a candle's straight tongue
    gx, gy = _grid((H, W), 0.5, 0.5, 0.007)
    rows = (gy[:, 0] < -9.0) & (gy[:, 0] > -26.0)
    mids = []
    for t in np.linspace(0.0, 1.5, 24):
        d = diff(fire(grey, far, dict(fist, heat=1.25, scale=0.007, time=float(t))), grey)
        w = np.where(d > 0.15, d, 0.0)[rows]
        mids.append((gx[rows] * w).sum(axis=1) / np.maximum(w.sum(axis=1), 1e-9))
    assert np.abs(mids).mean() > 0.25, "the flame stands straight as a candle (%.2f)" % np.abs(mids).mean()
    # the fire a burning punch throws: along the punch, open already as it
    # lands, over a bright sky as over a dark wall, torn, lighting what is
    # near, thin on the man himself, hidden by a man in front, and gone
    burn = lambda a, pic=grey, D=far, **k: fire(pic, D, None, dict(dict(age=a, x=0.5, y=0.5, depth=900.0, scale=0.0042, seed=3.0, dir=(1.0, 0.0)), **k))
    assert diff(burn(0.08), grey).max() > 0.5 and diff(burn(FX["BURN_S"]), grey).max() == 0.0, "the fire does not flare and die"
    lit = diff(burn(0.05), grey) > 0.25
    assert np.percentile(fx[lit], 98) > 2.2 * -np.percentile(fx[lit], 2), "the fire is not thrown along the punch"
    open_ = np.mean([(diff(burn(0.0, seed=float(q)), grey) > 0.25).sum() for q in range(1, 7)])
    assert open_ > 1700, "the frame a burning punch freezes on hardly shows its fire (%.0f px)" % open_
    sky = np.zeros((H, W, 3)) + np.array((0.70, 0.84, 0.92))
    f = burn(0.10, sky)
    m = diff(f, sky) > 0.12
    assert m.sum() > 900 and (f[m][:, 0] - f[m][:, 2]).mean() > 0.35, "the fire pales on a bright sky"
    e = f[..., 1]
    rough = np.abs(np.diff(e, 2, axis=1))[m[:, 2:]].mean()
    assert rough > 0.03, "the fire is a smooth ball, not torn (%.4f)" % rough
    # ... holed into tongues ahead of the contact, not one solid shape
    ahead = (fx > 25.0) & (fx < 60.0) & (np.abs(fy) < 18.0)
    gaps = np.mean([(diff(burn(0.15, seed=float(q)), grey)[ahead] < 0.12).mean() for q in range(1, 7)])
    assert gaps > 0.24, "the burst is one solid shape, no gaps between its tongues (%.2f of it)" % gaps
    dull = np.full((H, W, 3), 0.12)
    wall = burn(0.03, dull, np.full((H, W), 930.0))
    m = (fr_r > 34.0) & (fr_r < 46.0) & (fx < 0.0)
    assert (wall[m][:, 0] - wall[m][:, 2]).mean() > 0.050, "the fire throws no light on what is near it"
    # (2026-12-31, "improve hits": a fire that does not hide the man -- from 0.70 of it over him)
    for age, limit in ((0.03, 0.40), (0.12, 0.28)):
        behind = diff(burn(age), grey)
        on_him = diff(burn(age, grey, np.full((H, W), 905.0)), grey)
        zone = behind > 0.25
        assert on_him[zone].mean() < limit * behind[zone].mean(), "the fire hides the man it is on"
    cut = diff(burn(0.12, grey, np.where(xx < 160, 905.0, 1400.0)), grey)
    at_edge = (xx > 156) & (xx < 164) & (behind - on_him > 0.2)
    share = ((behind - cut) / np.maximum(behind - on_him, 1e-6))[at_edge]      # (0: as behind him, 1: as on him)
    assert ((share > 0.12) & (share < 0.88)).sum() > 10, "the man's outline against the fire is a hard cut-out"
    # ... and no pale rim round him: beside his outline the fire is what it is with nobody there
    for age in (0.03, 0.12, 0.30):
        rim = np.abs(burn(age, grey, np.where(xx >= 160, 905.0, 1400.0)) - burn(age))[:, 156:160].max()
        assert rim < 0.02, "a pale rim round the man in the fire (%.3f)" % rim
    assert diff(burn(0.12, grey, near), grey).max() == 0.0, "a nearer man does not hide the fire"
    keep, FX["BURN_BOUND"] = FX["BURN_BOUND"], 1e9
    whole = burn(0.45)
    FX["BURN_BOUND"] = keep
    assert diff(whole, burn(0.45)).max() < 0.03, "the fire is cut off at its bound"
    # the finisher's blast: the same burst, in his rage's colour, no smoke
    f = burn(0.10, rage=1.0)
    m = diff(f, grey) > 0.25
    assert m.sum() > 900 and (f[m][:, 2] - f[m][:, 1]).mean() > 0.10, "the finisher's blast is fire, not his rage"
    # thin sparks: a light blow's sparks at this scale cover a few screen pixels each, not slivers that alias
    sp = shock(np.zeros((H, W, 3)), far, sh(tier=1, age=0.06))[..., 0]
    cover = (sp > 0.1 * sp.max()).sum()
    assert cover >= 250, "a light blow's sparks are too thin to see (%d px at 6 %% of the way)" % cover
    check_soft(grey, far, near, diff)
    code = hlsl_air() + hlsl_shock() + hlsl_fire() + hlsl_power() + hlsl_system() + hlsl_edges()
    assert "%(" not in code and code.count("{") == code.count("}") and code.count("(") == code.count(")"), "the HLSL is malformed"


def check_soft(grey, far, near, diff):
    """Saud's rage, the System's events, the trail and the screen's edge:
    light with no hard edge, where it belongs."""
    import numpy as np
    import anime_look as AL
    L, C = _look(), _colours()
    H, W = far.shape

    def step(out, at=None):
        """The biggest step between two pixels, as a share of the effect's own height."""
        d = (out - grey).sum(axis=2) if at is None else np.where(at, (out - grey).sum(axis=2), 0.0)
        return max(np.abs(np.diff(d, axis=0)).max(), np.abs(np.diff(d, axis=1)).max()) / max(np.abs(d).max(), 1e-9)
    # his rage. He is a box 26 px wide and 76 tall (figure px), 6 m away
    s = 0.0070
    vx, vy = _grid((H, W), 0.5, 0.52, s)
    saud = (np.abs(vx) < 13.0) & (np.abs(vy) < 38.0)
    D = np.where(saud, 600.0, 1400.0)
    aura = dict(level=1.0, x=0.5, y=0.52, depth=600.0, scale=s, time=0.4)
    a = power(grey, D, saud, aura)
    d = diff(a, grey)
    out = ~saud & (np.maximum(np.abs(vx) - 13.0, np.abs(vy) - 38.0) < 14.0)
    assert (d[out] > 0.10).mean() > 0.25, "his rage does not burn round him"
    tone = d[out][d[out] > 0.05]
    top = tone.max()
    assert ((tone > 0.25 * top) & (tone < 0.75 * top)).mean() > 0.30, "his rage is a flat band, not light"
    assert d[(np.abs(vx) < 7.0) & (np.abs(vy) < 32.0)].max() < 0.02, "his rage is drawn over him"
    assert (d * (vy < -38.0)).sum() > 1.5 * (d * (vy > 38.0)).sum(), "his rage does not rise"
    assert diff(power(grey, near, saud, aura), grey)[~saud].max() == 0.0, "a nearer man does not hide his rage"
    eye = dict(aura, scale=0.0, eyes=((0.49, 0.4), (0.51, 0.4)), eye_depth=600.0, eye_scale=s)
    assert diff(power(grey, far, saud * False, eye), grey).max() > 0.4, "his eyes do not glow"
    assert diff(power(grey, near, saud * False, eye), grey).max() == 0.0, "his eyes glow through a hand"
    # ... and no ring of copies of him in it (2026-12-23, "improve game border render"): outside a straight side, at any
    # angle, the glow's outer part falls with no step; the light on his own edge takes many shades; and the noise the
    # flames are made of is not made of squares
    yh, xh = np.mgrid[0:200, 0:200].astype(float) - 99.5

    def side(deg):
        a = math.radians(deg)
        d = xh * math.cos(a) + yh * math.sin(a)                 # how far outside his side a pixel is
        return d, d < 0.0
    worst = 0.0
    for deg in (0.0, 7.0, 15.0, 22.5, 30.0, 37.5, 45.0, 52.5, 60.0, 67.5, 75.0, 82.5, 90.0):
        d, him = side(deg)
        near_ = _round(him, 40.0, 0.0)
        p = np.array([near_[np.floor(d) == k].mean() for k in range(14, 60)])
        worst = max(worst, -np.diff(p).min())
    assert worst < 0.14, "his glow has a step in it, a ring of copies of him (%.2f of it in one pixel)" % worst
    for deg in (0.0, 90.0):
        d, him = side(deg)
        e = _edge(him, 40.0, 1.0 / 200.0, 200, 200)[(d < 0.0) & (d > -48.0)]
        shades = len(np.unique(np.round(e, 4)))
        assert shades >= 10, "the light on his own edge comes in bands (%d shades)" % shades
    # (and round something small it is as strong every way, not in spokes)
    round_ = np.hypot(xh, yh)
    near_ = _round(round_ < 10.0, 40.0, 0.0)
    way = np.degrees(np.arctan2(yh, xh))
    by = np.array([near_[(round_ > 14.0) & (round_ < 24.0) & (way >= a) & (way < a + 15.0)].mean() for a in range(-180, 180, 15)])
    assert by.min() > 0.6 * by.max(), "his glow comes off him in spokes (%.2f of its strongest way in its weakest)" % (by.min() / by.max())
    # (the flames' noise, as power() draws it: no four ways its slopes like best, up and across or on the corners)
    yn, xn = np.mgrid[0:600, 0:600] * (FX["AURA_CELL"] / 40.0)
    for i, n in enumerate(_flames(xn, yn, 0.4)):
        gy, gx = np.gradient(n)
        gx, gy = (gx, gy) if i == 0 else (gx * 0.45, gy * 0.62)          # (in the noise's own cells)
        g2, way = gx * gx + gy * gy, np.arctan2(gy, gx)
        square = abs((g2 * np.exp(4j * way)).sum()) / g2.sum()
        assert square < 0.09, "the flames are made of squares (their slopes like four ways: %.3f)" % square
    # (a limb stretched past where the box used to end keeps its light, and the light never stops on a straight line)
    vl, _ = _grid((200, 420), 0.5, 0.5, 0.0070)
    _, hl = _grid((200, 420), 0.5, 0.5, 0.0070)
    reach = ((np.abs(vl) < 13.0) & (np.abs(hl) < 38.0)) | ((vl > 0.0) & (vl < 108.0) & (np.abs(hl) < 6.0))
    flat = np.full((200, 420, 3), 0.25)
    deep = np.where(reach, 600.0, 1400.0)
    inside = np.abs(vl) < _look()["AURA_BOX"][0] + FX["AURA_PAD"][0]
    side = inside[:, 1:] != inside[:, :-1]                                     # (the two columns either side of the box's edge)
    worst = 0.0
    for when in (0.4, 1.1, 1.9, 2.6, 3.3, 4.2):
        d = diff(power(flat, deep, reach, dict(level=1.0, x=0.5, y=0.5, depth=600.0, scale=0.0070, time=when)), flat)
        tip = d[(vl > 90.0) & (vl < 106.0) & (np.abs(hl) > 6.0) & (np.abs(hl) < 20.0)]
        assert (tip > 0.05).mean() > 0.3, "a stretched limb loses its light (%.2f of the air beside its end is lit)" % (tip > 0.05).mean()
        worst = max(worst, np.abs(np.diff(d, axis=1))[side].max())
    assert worst < 0.05, "the box cuts his glow off on a straight line (%.2f in one pixel)" % worst
    # the System's events: soft, off him, off a man beside him, behind a man in front
    at = dict(x=0.5, y=0.52, foot_x=0.5, foot_y=0.78, depth=600.0, scale=s)
    nobody = np.zeros((H, W), bool)
    for name, ages in (("pillar", dict(pillar=0.5)), ("ring", dict(burst=0.12)), ("rank ring", dict(rank=0.10))):
        fx = dict(at, **ages)
        o = system(grey, far, nobody, fx)
        assert diff(o, grey).max() > 0.25, "the %s is not drawn" % name
        # its edge, from twice as near: a soft one spans pixels, a hard one is still one. (The pillar's
        # is its side: its streaks are fine, so it is read over all its rows.)
        o = system(grey, far, nobody, dict(fx, scale=2.0 * s))
        cut = step(o if name != "pillar" else np.broadcast_to(o[60:170].mean(axis=0, keepdims=True), o.shape))
        assert cut < 0.20, "the %s has a hard edge (%.2f of it in one pixel)" % (name, cut)
        assert diff(system(grey, near, nobody, fx), grey).max() == 0.0, "a nearer man does not hide the %s" % name
        him = diff(system(grey, D, saud, fx), grey)[(np.abs(vx) < 7.0) & (np.abs(vy) < 32.0)]
        assert him.max() < 0.02, "the %s is drawn over him" % name
        beside = np.where(vx > 20.0, 620.0, 1400.0)
        assert diff(system(grey, beside, nobody, fx, vx > 20.0), grey)[vx > 22.0].max() < 0.02, "the %s is drawn on the man beside him" % name
    ember, cerise = system(grey, far, nobody, dict(at, burst=0.2, hawk=1.0)), system(grey, far, nobody, dict(at, burst=0.2))
    m = diff(ember, grey) > 0.15
    assert ember[m][:, 1].mean() > cerise[m][:, 1].mean() + 0.02, "HAWK FIST's skill is drawn as any other"
    gate = dict(flash=0.10, flash_x=0.5, flash_y=0.5, flash_depth=900.0, flash_scale=s)
    o = system(grey, far, nobody, gate)
    assert diff(o, grey).max() > 0.5 and step(o) < 0.25, "a gate's flash is missing or hard (%.2f)" % step(o)
    assert diff(system(grey, near, nobody, gate), grey).max() == 0.0, "a nearer man does not hide a gate's flash"
    # the trail: a smooth line through its points, thinning to nothing,
    # drawn back, hardly on him, never over a nearer man; a burning punch's is fire
    s2 = 0.016
    pts = ((0.75, 0.30), (0.70, 0.55), (0.55, 0.70), (0.40, 0.72), (0.28, 0.66), (0.22, 0.55))
    tr = dict(trail=0.05, trail_pts=pts, trail_depth=600.0, trail_scale=s2)
    o = system(grey, far, nobody, tr)
    d = diff(o, grey)
    assert d.max() > 0.30 and step(o) < 0.22, "the trail is missing or hard (%.2f)" % step(o)
    turn = lambda q: max(abs(math.remainder(math.atan2(*(c - b)[::-1]) - math.atan2(*(b - a)[::-1]), 2.0 * math.pi))
                         for (a, _), (b, _), (c, _) in zip(q, q[1:], q[2:]))
    q = _curve([(x * W / H / s2, y / s2) for x, y in pts], FX["TRAIL_CUTS"])
    assert math.degrees(turn(q)) < 24.0, "the trail has a corner of %.0f degrees" % math.degrees(turn(q))
    flat = diff(system(grey, far, nobody, dict(tr, trail_pts=tuple((0.80 - 0.12 * i, 0.5) for i in range(6)))), grey)
    row = lambda x: (flat[:, int(x * W)] > 0.5 * flat[:, int(x * W)].max()).sum()
    assert row(0.68) > 2.0 * row(0.32), "the trail does not thin toward its tail"
    late = diff(system(grey, far, nobody, dict(tr, trail=0.30)), grey)
    tail = np.hypot(vx - (0.25 - 0.5) * W / H / s, vy - (0.62 - 0.52) / s) < 9.0
    assert late[tail].max() < 0.10 * max(d[tail].max(), 1e-9), "the trail's tail is not drawn back"
    assert diff(system(grey, near, nobody, tr), grey).max() == 0.0, "the trail is drawn over a nearer man"
    assert diff(system(grey, far, nobody | True, tr), grey).max() < 0.25 * d.max(), "the trail is drawn over him"
    other = np.zeros((H, W), bool)
    other[:, W // 2:] = True
    ot = diff(system(grey, far, nobody, tr, fighter=other), grey)
    assert ot[:, W // 2 + 3:].max() < 0.01 and np.allclose(ot[:, :W // 2 - 3], d[:, :W // 2 - 3]) and ot[:, :W // 2 - 3].max() > 0.2, \
        "the trail tints the man it crosses"
    fr = system(grey, far, nobody, dict(tr, trail_burn=1.0))
    m = diff(fr, grey) > 0.2
    assert m.sum() > 60 and (fr[m][:, 1] > fr[m][:, 2]).mean() > 0.9, "a burning punch's trail is not fire"
    # streaked, not a tube of neon; and a burning one melts into the burst it ends in
    line = dict(tr, trail_pts=tuple((0.80 - 0.12 * i, 0.5) for i in range(6)), trail=0.02)
    peaks = 0
    for x in (0.64, 0.66, 0.68, 0.70, 0.72):
        c = diff(system(grey, far, nobody, line), grey)[:, int(x * W)]
        peaks += int(((c[1:-1] > c[:-2]) & (c[1:-1] >= c[2:]) & (c[1:-1] > 0.15 * c.max())).sum())
    assert peaks >= 8, "the trail is evenly lit, a tube of neon (%d streaks in five cuts)" % peaks
    c = diff(system(grey, far, nobody, dict(line, trail_burn=1.0)), grey)
    lx = _grid((H, W), 0.80, 0.5, s2)[0]
    at_, off_ = c[:, :][(np.abs(lx) < 7.0)].max(), c[(lx < -24.0) & (lx > -34.0)].max()
    assert at_ < 0.45 * off_, "a burning trail ends in a plug over the burst's heart (%.2f of it)" % (at_ / off_)
    # (2026-12-31, "fix fire vsf") licks drawn out along the path, changing faster across it than along ...
    d = (system(grey, far, nobody, dict(line, trail_burn=1.0)) - grey)[..., 0]
    lit, lo, hi = np.abs(d) > 0.08, int(0.35 * W), int(0.72 * W)
    across = np.abs(np.diff(d, axis=0))[:, lo:hi][lit[1:, lo:hi]].mean()
    along = np.abs(np.diff(d, axis=1))[:, lo:hi][lit[:, lo:hi]].mean()
    assert across > 2.1 * along, "the burning trail is a smudge, not licks of fire along the path (%.2f)" % (across / along)
    # ... and drawn back it leaves nothing: a pixel-wide line of it lay over the sky
    left = diff(system(grey, far, nobody, dict(line, trail_burn=1.0, trail=0.22)), grey)
    end = np.hypot(*_grid((H, W), *line["trail_pts"][-1], s2)) < 14.0
    assert left[end].max() < 0.02, "a drawn-back burning trail leaves a scratch of light (%.3f)" % left[end].max()
    # ... and no trail is cut off in a line where its box ends: in a dark place its light has died away to
    # less than one of a screen's 256 levels wherever a lit pixel stands beside an unlit one
    dark = np.full((H, W, 3), 0.03)
    for burn in (0.0, 1.0):
        d = diff(system(dark, far, nobody, dict(trail=0.02, trail_pts=tuple((0.62 - 0.05 * i, 0.5) for i in range(6)), trail_depth=600.0,
                                                 trail_scale=0.007, trail_burn=burn)), dark)
        lit = d > 0.0
        rim = lit & ~(np.roll(lit, 1, 0) & np.roll(lit, -1, 0) & np.roll(lit, 1, 1) & np.roll(lit, -1, 1))
        assert d.max() > 0.3 and (d[rim].max() if rim.any() else 0.0) < 0.004, \
            "a %s trail's light is cut off in a line where its box ends (%.3f)" % ("burning" if burn else "plain", d[rim].max())
    # the screen's edge: a wound and a quest, soft
    for name, kw in (("wound", dict(wound=1.0)), ("quest's glow", dict(quest=0.2))):
        o = edges(grey, **kw)
        d = diff(o, grey)
        assert d[0].max() > 0.15 and d[H // 2, W // 2] < 0.01, "the %s is not at the screen's edge" % name
        assert step(o) < 0.55, "the %s has a hard edge (%.2f)" % (name, step(o))


# --------------------------------------------------- the shader, run as C++
SHIM = r"""
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <map>
namespace shader {             // (its own names: at file scope pow() would be the C library's)
typedef double F;
#define float F
struct float2 { F x, y; float2() : x(0), y(0) {} float2(F a) : x(a), y(a) {} float2(F a, F b) : x(a), y(b) {} };
struct float3 { union { F x, r; }; union { F y, g; }; union { F z, b; }; float3() : x(0), y(0), z(0) {} float3(F a) : x(a), y(a), z(a) {}
                float3(F a, F c, F d) : x(a), y(c), z(d) {} float3 rgb() const { return *this; } };
struct float4 { union { F x, r; }; union { F y, g; }; union { F z, b; }; union { F w, a; }; float4() : x(0), y(0), z(0), w(0) {}
                float4(F p, F q, F s, F t) : x(p), y(q), z(s), w(t) {}
                float2 xy() const { return float2(x, y); } float2 zw() const { return float2(z, w); } float3 rgb() const { return float3(x, y, z); } };
#define OPS(op) \
inline float2 operator op(float2 a, float2 b) { return float2(a.x op b.x, a.y op b.y); } \
inline float3 operator op(float3 a, float3 b) { return float3(a.x op b.x, a.y op b.y, a.z op b.z); } \
inline float4 operator op(float4 a, float4 b) { return float4(a.x op b.x, a.y op b.y, a.z op b.z, a.w op b.w); } \
inline float2 operator op(float2 a, F b) { return a op float2(b); } inline float2 operator op(F a, float2 b) { return float2(a) op b; } \
inline float3 operator op(float3 a, F b) { return a op float3(b); } inline float3 operator op(F a, float3 b) { return float3(a) op b; } \
inline float4 operator op(float4 a, F b) { return a op float4(b, b, b, b); } inline float4 operator op(F a, float4 b) { return float4(a, a, a, a) op b; } \
inline float2& operator op##=(float2& a, float2 b) { a = a op b; return a; } inline float3& operator op##=(float3& a, float3 b) { a = a op b; return a; } \
inline float2& operator op##=(float2& a, F b) { a = a op b; return a; } inline float3& operator op##=(float3& a, F b) { a = a op b; return a; }
OPS(+) OPS(-) OPS(*) OPS(/)
inline float2 operator-(float2 a) { return float2(-a.x, -a.y); }
inline float3 operator-(float3 a) { return float3(-a.x, -a.y, -a.z); }
#define EACH(name) inline float2 name(float2 v) { return float2(name(v.x), name(v.y)); } inline float3 name(float3 v) { return float3(name(v.x), name(v.y), name(v.z)); } \
inline float4 name(float4 v) { return float4(name(v.x), name(v.y), name(v.z), name(v.w)); }
inline F frac(F v) { return v - std::floor(v); }
inline F saturate(F v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
inline F floor(F v) { return std::floor(v); } inline F sin(F v) { return std::sin(v); } inline F cos(F v) { return std::cos(v); }
inline F exp(F v) { return std::exp(v); } inline F abs(F v) { return std::fabs(v); } inline F atan2(F a, F b) { return std::atan2(a, b); }
inline F fmod(F a, F b) { return std::fmod(a, b); } inline F sqrt(F a) { return std::sqrt(a); }
EACH(frac) EACH(saturate) EACH(floor) EACH(sin) EACH(abs)
inline F pow(F a, F b) { return std::pow(a, b); }
inline float3 pow(float3 a, F b) { return float3(std::pow(a.x, b), std::pow(a.y, b), std::pow(a.z, b)); }
inline F step(F e, F v) { return v >= e ? 1 : 0; }
inline float3 step(F e, float3 v) { return float3(step(e, v.x), step(e, v.y), step(e, v.z)); }
inline F min(F a, F b) { return a < b ? a : b; } inline F max(F a, F b) { return a > b ? a : b; }
inline int min(int a, int b) { return a < b ? a : b; } inline int max(int a, int b) { return a > b ? a : b; }
inline float2 min(float2 a, float2 b) { return float2(min(a.x, b.x), min(a.y, b.y)); }
inline float2 max(float2 a, float2 b) { return float2(max(a.x, b.x), max(a.y, b.y)); }
inline float3 max(float3 a, F b) { return float3(max(a.x, b), max(a.y, b), max(a.z, b)); }
inline F clamp(F v, F a, F b) { return min(max(v, a), b); }
inline float2 clamp(float2 v, F a, F b) { return float2(clamp(v.x, a, b), clamp(v.y, a, b)); }
inline F dot(float2 a, float2 b) { return a.x * b.x + a.y * b.y; } inline F dot(float3 a, float3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline F length(float2 a) { return std::sqrt(dot(a, a)); }
inline F lerp(F a, F b, F t) { return a + (b - a) * t; }
inline float3 lerp(float3 a, float3 b, F t) { return a + (b - a) * t; } inline float3 lerp(float3 a, float3 b, float3 t) { return a + (b - a) * t; }
inline F smoothstep(F a, F b, F v) { F t = saturate((v - a) / (b - a)); return t * t * (3 - 2 * t); }
inline float3 smoothstep(F a, F b, float3 v) { return float3(smoothstep(a, b, v.x), smoothstep(a, b, v.y), smoothstep(a, b, v.z)); }
struct FView { float4 ViewSizeAndInvSize, BufferSizeAndInvSize; } View;
int W, H; std::vector<F> Pic, Dep, Sten, Cust; float2 Here; const int Parameters = 0;
F at(const std::vector<F>& a, F u, F v) { int x = (int)std::floor(u * W), y = (int)std::floor(v * H); x = min(max(x, 0), W - 1); y = min(max(y, 0), H - 1); return a[y * W + x]; }
float2 GetViewportUV(int) { return Here; }
float2 GetDefaultSceneTextureUV(int, int) { return Here; }
float4 SceneTextureLookup(float2 uv, int id, bool filtered) {
    if (id == 1) { F d = at(Dep, uv.x, uv.y); return float4(d, d, d, d); }
    if (id == 13) { F d = at(Cust, uv.x, uv.y); return float4(d, d, d, d); }
    if (id == 25) { F d = at(Sten, uv.x, uv.y); return float4(d, d, d, d); }
    F fx = uv.x * W - 0.5, fy = uv.y * H - 0.5; int x = (int)std::floor(fx), y = (int)std::floor(fy); fx -= x; fy -= y;
    if (!filtered) { fx = fx < 0.5 ? 0 : 1; fy = fy < 0.5 ? 0 : 1; }
    float4 o(0, 0, 0, 1); F* p = &o.x;
    F v[3]; for (int c = 0; c < 3; c++) { auto P = [&](int i, int j) { i = min(max(i, 0), W - 1); j = min(max(j, 0), H - 1); return Pic[(j * W + i) * 3 + c]; };
        v[c] = lerp(lerp(P(x, y), P(x + 1, y), fx), lerp(P(x, y + 1), P(x + 1, y + 1), fx), fy); }
    return float4(v[0], v[1], v[2], 1); }
"""


def as_cpp(code):
    """A Custom node's HLSL as C++ the shim compiles: swizzles made calls,
    the screen's derivatives (the buffer is the viewport here) made 1."""
    import re
    code = re.sub(r"\.(xy|zw|rgb)\b", r".\1()", code)
    code = re.sub(r"float2 AirK = .*", "float2 AirK = float2(1.0, 1.0);", code)
    return code


def run_hlsl(cases, W=320, H=240):
    """The effects' HLSL built with g++ and run on `cases` (each a dict of the
    picture, depth, stencil, fighter mask and the MPC scalars): the pictures."""
    import os
    import subprocess
    import tempfile
    import numpy as np
    import anime_look as AL
    names = [n for n, _ in AL.MPC_SCALARS]
    colours = "".join("const float4 %s(%s, 1.0);\n" % (n, ", ".join("%.17g" % v for v in AL.LOOK[k])) for n, k in AL.MPC_VECTORS)
    grain, AL.LOOK["GRAIN"] = AL.LOOK["GRAIN"], 0.0           # (the grain is not an effect: off, so that only they are compared)
    on, AL._ON = AL._ON, False          # (nor the comic's own corners and levels: the frame's, not an effect's)
    try:
        body = AL.hlsl_frame()
    finally:
        AL.LOOK["GRAIN"], AL._ON = grain, on
    src = SHIM + "".join("F %s = 0;\n" % n for n in names) + colours + "float3 frame()\n{\n" + as_cpp(body) + "}\n" + """
#undef float
}
using namespace shader;
int main(int n, char** v) {
    FILE* f = fopen(v[1], "rb"); FILE* o = fopen(v[2], "wb"); int N; std::map<std::string, double*> M;
""" + "".join('    M["%s"] = &%s;\n' % (n, n) for n in names) + """
    if (fread(&N, 4, 1, f) != 1 || fread(&W, 4, 1, f) != 1 || fread(&H, 4, 1, f) != 1) return 2;
    View.ViewSizeAndInvSize = View.BufferSizeAndInvSize = float4(W, H, 1.0 / W, 1.0 / H);
    Pic.resize(W * H * 3); Dep.resize(W * H); Sten.resize(W * H); Cust.resize(W * H);
    for (int k = 0; k < N; k++) {
        int P; if (fread(&P, 4, 1, f) != 1) return 2;
        for (int i = 0; i < P; i++) { char name[32]; double val; if (fread(name, 1, 32, f) != 32 || fread(&val, 8, 1, f) != 1) return 2; if (!M.count(name)) { printf("no scalar %s\\n", name); return 3; } *M[name] = val; }
        if (fread(Pic.data(), 8, Pic.size(), f) != Pic.size() || fread(Dep.data(), 8, Dep.size(), f) != Dep.size()
            || fread(Sten.data(), 8, Sten.size(), f) != Sten.size() || fread(Cust.data(), 8, Cust.size(), f) != Cust.size()) return 2;
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { Here = float2((x + 0.5) / W, (y + 0.5) / H); float3 c = frame(); double q[3] = {c.x, c.y, c.z}; fwrite(q, 8, 3, o); }
    }
    fclose(o); return 0; }
"""
    with tempfile.TemporaryDirectory() as t:
        p = lambda n: os.path.join(t, n)
        with open(p("fx.cpp"), "w") as f:
            f.write(src)
        r = subprocess.run(["g++", "-std=c++17", "-O2", "-w", "-o", p("fx"), p("fx.cpp")], capture_output=True, text=True)
        assert r.returncode == 0, "the effects' HLSL does not build:\n" + r.stderr[:3000]
        idle = dict(AL.MPC_SCALARS)
        with open(p("in"), "wb") as f:
            np.array([len(cases), W, H], "int32").tofile(f)
            for c in cases:
                vals = dict(idle, **c["scalars"])
                np.array([len(vals)], "int32").tofile(f)
                for n, v in vals.items():
                    f.write(n.encode().ljust(32, b"\0"))
                    np.array([v], "float64").tofile(f)
                for a in (c["S"], c["D"], c["saud"], np.where(c["men"], c["D"], 1e9)):
                    np.asarray(a, "float64").tofile(f)
        r = subprocess.run([p("fx"), p("in"), p("out")], capture_output=True, text=True)
        assert r.returncode == 0, "the effects' HLSL does not run: %s" % r.stdout
        return np.fromfile(p("out")).reshape(len(cases), H, W, 3)


def _moments(s=0.0070):
    """What check_hlsl() draws: every effect at some moment of its life."""
    pts = ((0.60, 0.40), (0.56, 0.55), (0.48, 0.66), (0.40, 0.70), (0.33, 0.68), (0.30, 0.60))
    hit = dict(x=0.60, y=0.40, depth=615.0, scale=s, seed=5.0, foot=(0.66, 0.80), ember=0.0)
    for tier, age, way in ((1, 0.05, (1.0, 0.0)), (2, 0.09, (0.6, -0.4)), (3, 0.12, (0.15, 0.05)), (4, 0.06, (1.0, 0.0)), (5, 0.08, (0.8, 0.1))):
        yield dict(sh=dict(hit, tier=tier, age=age, dir=way))
    yield dict(fist=dict(heat=1.25, x=0.50, y=0.38, dir=(0.96, -0.28), depth=604.0, scale=s, time=0.4))
    for age, way in ((0.0, (1.0, 0.0)), (0.12, (0.7, -0.3)), (0.33, (0.0, 0.0))):
        yield dict(burn=dict(age=age, x=0.60, y=0.40, depth=615.0, scale=s, seed=3.0, dir=way), sh=dict(hit, tier=3, age=age, dir=(1.0, 0.0), ember=1.0))
    rage = dict(level=1.0, x=0.42, y=0.52, depth=600.0, scale=s, time=0.7, eyes=((0.41, 0.33), (0.43, 0.33)), eye_depth=602.0, eye_scale=s)
    yield dict(aura=rage)
    yield dict(aura=dict(rage, x=-0.08))                  # (him near the box's side: its soft edge)
    yield dict(aura=rage, burn=dict(age=0.09, x=0.60, y=0.40, depth=615.0, scale=s, seed=3.0, dir=(0.5, -0.6), rage=1.0), sh=dict(hit, tier=3, age=0.17, dir=(0.5, -0.6)))
    at = dict(x=0.42, y=0.52, foot_x=0.42, foot_y=0.79, depth=600.0, scale=s)
    yield dict(sysfx=dict(at, pillar=0.55))
    yield dict(sysfx=dict(at, burst=0.2, hawk=1.0, rank=0.3))
    yield dict(sysfx=dict(flash=0.12, flash_x=0.5, flash_y=0.4, flash_depth=900.0, flash_scale=s))
    for burnt in (0.0, 1.0):
        yield dict(sysfx=dict(trail=0.22, trail_pts=pts, trail_depth=605.0, trail_scale=s, trail_burn=burnt))
    yield dict(sysfx=dict(trail=0.05, trail_pts=pts, trail_depth=605.0, trail_scale=s))
    yield dict(sysfx=dict(trail=0.08, trail_pts=tuple((0.62 - 0.05 * i, 0.45) for i in range(6)), trail_depth=605.0, trail_scale=2.0 * s))
    yield dict(wound=0.7, quest=0.3)


def check_hlsl(rows=None, W=320, H=240):
    """The shader and its numpy mirror draw the same picture: (cases, the
    worst pixel's difference). `rows` are other moments to draw than
    _moments(), each a dict of what effects() takes: the comic's."""
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    S = np.stack((0.30 + 0.25 * xx / W, 0.35 + 0.30 * yy / H, 0.30 + 0.3 * np.sin(xx / 9.0) ** 2), axis=2)
    s = 0.0070
    vx, vy = _grid((H, W), 0.42, 0.52, s)
    wx, wy = _grid((H, W), 0.66, 0.52, s)
    saud = (np.abs(vx) < 11.0) & (np.abs(vy) < 38.0) | (np.hypot(vx - 18.0, vy + 22.0) < 6.0)
    man = (np.abs(wx) < 12.0) & (np.abs(wy) < 38.0) & ~saud
    floor = 170.0 * H / 240.0
    D = np.where(saud, 600.0 + 3.0 * vx, np.where(man, 620.0 - 2.0 * wy, np.where(yy > floor, 1400.0 - 9.0 * (yy - floor) * 240.0 / H, 1400.0)))
    import anime_look as AL
    cases, want = [], []

    def case(sh=None, fist=None, burn=None, aura=None, sysfx=None, wound=0.0, quest=-1.0):
        q = {}
        if sh:
            q.update(ShockAge=sh["age"], ShockTier=sh["tier"], ShockEmber=sh["ember"], ShockX=sh["x"], ShockY=sh["y"], ShockDirX=sh["dir"][0],
                     ShockDirY=sh["dir"][1], ShockDepth=sh["depth"], ShockScale=sh["scale"], ShockSeed=sh["seed"], ShockFootX=sh["foot"][0], ShockFootY=sh["foot"][1])
        if fist:
            q.update(FireHeat=fist["heat"], FireX=fist["x"], FireY=fist["y"], FireDirX=fist["dir"][0], FireDirY=fist["dir"][1], FireDepth=fist["depth"],
                     FireScale=fist["scale"], FireTime=fist["time"])
        if burn:
            q.update(BurnAge=burn["age"], BurnX=burn["x"], BurnY=burn["y"], BurnDepth=burn["depth"], BurnScale=burn["scale"], BurnSeed=burn["seed"],
                     BurnDirX=burn["dir"][0], BurnDirY=burn["dir"][1], BurnRage=burn.get("rage", 0.0))
        if aura:
            q.update(Aura=aura["level"], AuraX=aura["x"], AuraY=aura["y"], AuraDepth=aura["depth"], AuraScale=aura["scale"], AuraTime=aura["time"],
                     EyeX0=aura["eyes"][0][0], EyeY0=aura["eyes"][0][1], EyeX1=aura["eyes"][1][0], EyeY1=aura["eyes"][1][1], EyeDepth=aura["eye_depth"], EyeScale=aura["eye_scale"])
        if sysfx:
            f = {**AL.SYS_IDLE, "trail_burn": 0.0, **sysfx}
            q.update(SysPillarAge=f["pillar"], SysBurstAge=f["burst"], SysBurstHawk=f["hawk"], SysRankAge=f["rank"], SysFlashAge=f["flash"], SysX=f["x"], SysY=f["y"],
                     SysFootX=f["foot_x"], SysFootY=f["foot_y"], SysDepth=f["depth"], SysScale=f["scale"], SysFlashX=f["flash_x"], SysFlashY=f["flash_y"],
                     SysFlashDepth=f["flash_depth"], SysFlashScale=f["flash_scale"], TrailAge=f["trail"], TrailDepth=f["trail_depth"], TrailScale=f["trail_scale"],
                     TrailBurn=f["trail_burn"])
            for i, (x, y) in enumerate(f["trail_pts"]):
                q["TrailX%d" % i], q["TrailY%d" % i] = x, y
        q.update(Wound=wound, SysQuestAge=quest)
        cases.append(dict(S=S, D=D, saud=saud, men=saud | man, scalars=q))
        want.append(effects(S, D, sh, fist, burn, saud, aura, sysfx, saud | man, wound, quest))
    for r in rows or _moments():
        case(**r)
    got = run_hlsl(cases, W, H)
    worst = [float(np.abs(np.clip(g, 0, 1) - np.clip(w, 0, 1)).max()) for g, w in zip(got, want)]
    # (its numbers are written to six figures; a quarter of one of a screen's 256 levels is the limit)
    assert max(worst) < 0.001, "the shader and its mirror part by %s" % ", ".join("%.5f" % v for v in worst)
    return len(cases), max(worst)


if __name__ == "__main__":
    check()
    print("realistic effects: the checks pass")
    if "--hlsl" in sys.argv:
        import anime_look as AL
        on = AL._ON
        for comic in (False, True):
            AL.apply_style(comic)
            print("the shader's code%s, built and run: %d pictures the same as the mirror's (worst pixel %.1e)"
                  % (((" with the comic's swoosh" if comic else ""),) + check_hlsl()))
        AL.apply_style(on)
    if "--bite" in sys.argv:
        caught = 0
        for b in BITES:
            _FLAGS.clear()
            _FLAGS.add(b)
            try:
                check()
                print("  %-18s NOT caught" % b)
            except AssertionError as err:
                caught += 1
                print("  %-18s caught: %s" % (b, err))
        print("%d of %d sabotages caught" % (caught, len(BITES)))
        sys.exit(0 if caught == len(BITES) else 1)
