#!/usr/bin/env python3
"""Motion for Saud, the street men and the three bosses -- AL-WAHSH, AL-SAQR and ZAYOS.

    python3 build_motion.py              plan, check, describe, build, export
    python3 build_motion.py --who saud   only Saud (or --who bosses, --who street)
    python3 build_motion.py --check      the assertions only, no Blender work
    python3 build_motion.py --describe   what it would make, and why
    python3 build_motion.py --sheet      render a contact sheet of every clip
    python3 build_motion.py --bite       break each motion check's mechanism
                                         and prove the check notices
    python3 build_motion.py --out DIR    write somewhere else than the project

HOW IT IS POSED, since 2026-09-23: through the control rig, not bone by bone.
motion_ik.py strikes each frame's shape in FK exactly as this file always
did, then hands every limb to rig_full_ik's controls -- planted feet stay
where the guard put them, a jab and a cross travel a straight line, the
spinning kick turns on the ball of the support foot -- and bakes the result
onto the 62 bones. Posed in FK the feet skated: 30-35 cm on every kick and
knee, 44-54 cm on the spin, 9-13 cm under every cross and hook. See
motion_ik.py for the numbers and the method.

SAUD, since the same day. He had a rig and no motion at all. He gets every
strike his row in DT_Fighters.csv lists plus the finisher (Special), his
guard, and the states a fighter spends the rest of a fight in: walking (four
ways, because a facing is not a heading here), dashing (four ways), blocking,
taking a light and a heavy hit, going down and getting up. Their shapes are
the browser's own drawFighter (index.html:1504-1576) and their lengths are
the engine's own timers, read out of the C++ that runs them. (Since
2026-10-04 every set moves eight ways at two speeds -- Walk_* at WALK_SHARE
of his speed, Run_* at all of it -- turns in place and pivots out of a run:
see DIRS and TURN_SECONDS.)

WHY THIS EXISTS. The Unreal build has no animation at all. SaudTypes.h says
the montage is "Optional -- the game is fully playable without animation",
and it meant it: there is no AnimSequence, no montage and no animated FBX
anywhere in the project. The art direction asks for "weight, follow-through,
recovery you can read. Contact frames that land." None of that is in the
build, so the three title fights are three men sliding at each other.

WHERE THE NUMBERS COME FROM. Nothing here is invented that the project
already knows:

  WHEN      Content/Data/DT_Attacks.csv -- Startup, Active, Recovery per
            strike, in seconds. A clip is exactly su + ac + rc long and its
            contact frame is exactly at su. These came from the browser
            build's assets/hits.js and are not ours to change.
  WHO       Content/Data/DT_Fighters.csv -- each boss's Moves list, in order,
            plus MoveSpeed and AttackInterval.
  SHAPE     the browser build's own attackPose(), index.html:1347. It draws
            every fighter procedurally, so it IS the canonical motion: which
            limb throws, how far the torso leans, how far the hip drops, how
            far the body shifts, and for the spinning kick how many turns.
            Its numbers are quoted in MOVES below, with the line they came
            from.
  WHO THEY  ../../saud-fighter/CLAUDE.md -- the canon. ZAYOS "only ever
  ARE       punches"; AL-SAQR is "all legs, no patience"; AL-WAHSH is "what
            staying looks like when you are very good at it".

WHAT DOES NOT TRANSFER. The browser draws a fighter as two-bone limbs in a
flat side view -- upper arm 26 px, forearm 25, thigh 34, shank 32. Those are
a 2D stylisation's proportions, and this build's are measured off Winter's
tables. So the LENGTHS do not cross over and are not used. The ANGLES and the
TIMING do, because they are dimensionless, and the torso numbers do, because
lean and hip drop are the same quantity in both.

WHAT IT DOES NOT DO. It does not wire the clips into the game, because there
is nothing to wire them to. The only line in the project that plays a montage
is SaudAttackAbility.cpp:85, on the ability path -- and nothing in C++ ever
calls PressInput, so that path never runs. The bosses strike through
AFighterBase::StartAttack (EnemyFighter.cpp:169, FightStyleComponent.cpp:297),
which fires a sound and a Blueprint event and then advances a float in Tick;
it plays no animation of any kind. On top of that Attack->Montage is a
per-ATTACK pointer (SaudTypes.h:147) and a boss's jab is not Saud's jab, so
one pointer could not name both. Making that seam is an engine job on a
project that has never been compiled. The clips and a manifest are written;
what would read them is left alone and named here instead.
"""
import sys, os, csv, math, json, time
import motion_hits as H          # the hits; it reads this module back as H.B
H.B = sys.modules[__name__]
import motion_guard as G         # the defence (2026-12-23): a guard that gives, the parry, the man parried
G.B, G.H = sys.modules[__name__], H
import motion_glove as GL        # AL-SAQR's glove body (asked 2026-12-22): the slam, the floor, the win without arms
GL.B, GL.H = sys.modules[__name__], H

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(PROJECT, "Content", "Data")
FPS = 30


# ============================================================ the browser's
# attackPose(), index.html:1347, read off the source and quoted here.
#
#   lean     radians the torso leans forward. The browser's base is 0.06 and
#            each move adds to it; these are the ADDED part, so the sign is
#            the move's own contribution. Negative leans back, which is what
#            a kick does.
#   hip      the browser's p.hipY, in ITS pixels, negative meaning the hip
#            rises. 1 px is 2.4 cm everywhere in this project.
#   shift    p.shift, the body carrying forward into the strike, same pixels.
#   turns    p.spin as a fraction of a full revolution; only the spin kick
#            has one (t * 6.2832 * 1.15).
#   limb     which of the four limbs throws. STRIKE_LIMB, index.html:1383.
#
# `lead` is the left side and `rear` the right: GUARD in build_saud.py puts
# thigh_l forward (y -0.42, and -Y is the way he faces), which is orthodox.
MOVES = {
    #          lean    hip   shift  turns  limb
    "Jab":     (+0.10,   0,     9,   0.0, "lead_arm"),
    "Cross":   (+0.16,   0,    14,   0.0, "rear_arm"),
    "Hook":    (+0.22,   0,    12,   0.0, "rear_arm"),
    "Kick":    (-0.42,  -7,     0,   0.0, "rear_leg"),
    "Knee":    (+0.24, -10,     0,   0.0, "rear_leg"),
    # The browser spins 1.15 turns (t * 6.2832 * 1.15). In a flat side view
    # that reads as "more than all the way round" and the sprite is redrawn
    # from `facing` the moment the attack ends, so the 0.15 costs nothing.
    # In three dimensions it costs everything: the clip would finish with him
    # 54 degrees off his opponent. It turns exactly once here, which is what
    # a spinning back kick does anyway, and the departure is deliberate.
    "Special": (-0.30, -14,     0,  1.00, "rear_leg"),
    # Saud's alone (2027-01-01, asked as "improve fighting 3d" and settled
    # with "new moves"); the browser never draws them, so these are this
    # build's own.
    "Uppercut": (+0.04,   0,     6,   0.0, "lead_arm"),
    "Elbow":    (+0.10,   0,     6,   0.0, "rear_arm"),
    "LowKick":  (-0.20,  -3,     0,   0.0, "rear_leg"),
}

PX = 0.024          # one browser pixel, in metres. The project's constant.

# drawFighter, index.html:1517-1520: the hip sits at -62 and the shoulder at
# -106, so the torso is 44 px, and the shoulder is carried forward by
#     shX = p.shift + lean * 22
# Both of those move the SHOULDER, not the feet -- the browser draws the legs
# from the hip at a fixed x. Mapping `shift` to the root instead, as the
# first version of this did, walks the whole man forward 34 cm on a cross,
# feet and all, which is a lunge and not a punch.
TORSO_PX = 44.0
LEAN_PX = 22.0
BASE_LEAN = 0.06    # P_GUARD.lean, index.html:1345
# index.html:1515, verbatim:  Math.sin(t*2.4)*1.1  -- standing. (Moving it
# is sin(t*11)*2.2, which is a walk cycle and not what a guard clip is.)
IDLE_RATE = 2.4
IDLE_PX = 1.1
IDLE_SECONDS = 2.0 * math.pi / IDLE_RATE


def inclination(move):
    """How far the torso tips into a strike, in radians, from the browser's
    own shoulder offset. One number replaces its `lean` and `shift`, because
    in the browser they are one number by the time they are drawn."""
    lean, _hip, shift, _turns, _limb = MOVES[move]
    return math.atan2(shift + (BASE_LEAN + lean) * LEAN_PX, TORSO_PX) - \
        math.atan2(BASE_LEAN * LEAN_PX, TORSO_PX)


# ====================================================== the strike poses
# Written the way build_saud.GUARD and KICK are: a dict of world-space aims,
# one entry per bone, read as "where does this limb point". Each is the pose
# at full extension; the clip blends GUARD -> here -> GUARD on the browser's
# own curve. Saud faces -Y, +X is his left, Z is up.
#
# TWIST is the one thing an aim cannot say. Aiming a bone leaves its roll to
# to_track_quat, so a torso cannot be rotated about its own length -- and a
# cross with no hip in it is a cartoon. Each entry is extra radians about the
# bone's own axis, positive turning his RIGHT shoulder forward (measured on
# the clips 2026-09-26: the cross's +60 degrees brings the right shoulder
# round; the jab's negative twist the left).

SUPPORT_FOOT = (0.05, -0.55, -0.83)     # heel up, weight over the ball


# A strike's torso aims (spine_01-03, neck_01, head) are absolute, written
# for the boxer's upright guard: a jab's spine_03 aims 11.5 degrees forward.
# Thrown from a guard hunched further than that they STRAIGHTEN the back --
# measured on Saud's stance of 2026-09-28 (spine_03 22 degrees forward), the
# jab's lean fell from 10.4 cm to 2.9 and the knee's from 11.8 to 3.2. For
# the stances named here each torso aim a strike sets is instead the turn
# that takes the BOXER'S guard to it, applied to this man's own guard: he
# leans from his own hunch. Aims a strike does not set are left alone.
RELATIVE_TORSO = {"mma"}
TORSO = ("spine_01", "spine_02", "spine_03", "neck_01", "head")
# The stances whose walks and dashes are authored as a runner's (2026-09-30,
# "improve steps"): the planted foot rolls onto its ball as it goes behind
# the hip, the feet land under him, the hips sway over the support foot and
# turn with the stride, the swing clears the runtime's plant band, the
# sideways walk rises as the bound it is, and the dash leaves the floor --
# and whose clips every new check in verify() is applied to. Saud alone:
# every other set's walks were left as they were, their knees locked straight
# on every stride, until 2026-12-23 (MEN_STEPS, held by men_steps_check).
STEPS_SETS = {"mma"}
# The stances whose stepping knees go over to knee_track_pole and whose
# planted knees are held over their toes (knee_toe_check): Saud's, the three
# bosses' (2026-10-03) and the street men's (2026-12-23) -- every man's now.
KNEE_TRACK_SETS = STEPS_SETS | {"kickboxer", "glove", "peekaboo", "heavy", "boxer"}


# Each boss's own strike (2026-10-03, "improve all bosses' fight style"):
# one move of his own move list, thrown the way his stance throws it -- more
# body in it, through the torso's aims and turn only, so the striking limb's
# path, its timing and where it lands are the move's as before.
#   AL-WAHSH (peekaboo), the hook: rolled under from the crouch, the chest
#     down and round further.
#   AL-SAQR (the glove), the round kick: the hip turned right over.
#   ZAYOS (heavy), the cross: the whole shoulder driven through it.
# stance -> (move, torso aims, twist, (what, at least)); signature_check
# holds the turn at contact against the guard, degrees: the chest's (the
# line across the clavicles) or the hips' (across the thighs). Measured
# 2026-10-03: AL-WAHSH's hook chest 85 plain -> 94, ZAYOS's cross 66 -> 80;
# each "at least" is half way. AL-SAQR's kick is round since 2027-01-01 like
# everyone's: his hips 114 plain -> 128.
SIGNATURE = {
    "peekaboo":  ("Hook", dict(spine_02=(0.08, -0.28, 0.96), spine_03=(0.16, -0.32, 0.93)),
                  {"pelvis": 0.38, "spine_01": 0.34, "spine_02": 0.40, "spine_03": 0.46}, ("chest", 90.0)),
    "glove":     ("Kick", {}, {}, ("hips", 120.0)),         # his hips in the round kick: ROUND_SIGNATURE
    "heavy":     ("Cross", dict(spine_03=(0.0, -0.30, 0.95)),
                  {"pelvis": 0.32, "spine_01": 0.26, "spine_02": 0.32, "spine_03": 0.36}, ("chest", 73.0)),
}


KICK_LOWER = {"peekaboo": 0.24, "glove": 0.33}
# ... and the glove's spinning kick, which lands at the chest: on his longer
# legs it came in 27 cm over its mark on Saud (2026-12-30).
SPECIAL_LOWER = {"glove": 0.21}


# ---- Saud's round kick and his finisher (2026-12-23, "fix wronge kick pose")
#
# What was wrong, measured on the clips: the kick was a straight leg swung UP
# across his front (its last frame before contact went 5 cm forward, 13
# across and 72 up, and it met his man at the neck, 55 cm to one side), with
# the hips and chest facing front (-8 degrees), the support foot pointing at
# the man on a locked knee, the lead fist out in front and the rear arm
# hanging. The finisher was the same leg on a turn, both arms spread.
#
# What a round kick is, and what each entry below is for:
#   - the knee comes up FIRST, folded, out to his right ("via": the leg's
#     aims at the chamber, half way along its path), and the shin then goes
#     ROUND, level, into the ribs;
#   - the hips turn right over (pelvis -20 -> +88 degrees, the kicking hip at
#     the man), the chest after them (+55) and the face stays on the man;
#   - the support foot turns out on its ball, heel to the man, and that knee
#     stays soft;
#   - the pelvis tips so the kicking hip rides up and the body leans away
#     over the standing leg, one line from head to foot ("tilt": degrees,
#     and which way the top goes on the floor);
#   - the lead fist stays at the chin ("cover"), and the kicking side's arm
#     swings out and back past the hip.
# The aims are the pose AS IT LANDS, in the world. "carried" names the aims
# that turn with the chest instead (both collarbones, and in the finisher the
# covering arm, which has to go round with him).
#
# How it is held (2027-01-01, asked "fix girly kick make kick full manly"):
# rendered, the covering hand was bent back 43-58 degrees at the wrist, a
# hand laid on a cheek; the other arm hung down in front of the hip; the toes
# were pointed and the standing leg all but straight. Now the fist is at the
# jaw with a straight wrist ("tuck": where it goes, in the head's frame --
# out, up, ahead), the covering arm turns with the chest, the other arm is
# swung out past his side and behind him ("swing": where it is half way), the
# ankle is firm, the standing knee bends with the hips driven in over it, the
# body leans less and the leg carries on further (hold_check, arm_check).
# "feel" is FEEL's row and, after it, the leg's own path: the share of the
# startup it leaves the floor at, the share it is chambered at, and how
# sharply it goes from there.
def _turned(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


# everyone who kicks (2027-01-01, asked as "improve fighting 3d", settled with
# "enemy round kicks": the others' feet went almost straight up, 61-89 cm to a
# side of where they faced). ZAYOS ("heavy") only punches.
ROUND_SETS = {"mma", "boxer", "peekaboo", "glove"}
ROUND_CARRIED = ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "palm_l", "clavicle_r")
ROUND_ARM = ("clavicle_l", "upperarm_l", "lowerarm_l", "clavicle_r")
# the free arm half way along its path: out past his side. Straight from the
# guard to where it ends it went through his own chest.
ROUND_SWING = dict(upperarm_r=(-0.67, -0.20, -0.70), lowerarm_r=(-0.33, -0.62, -0.70), hand_r=(-0.33, -0.62, -0.70))
# The hips (2027-01-01, "inprove hips"): pushed through over the standing
# leg, not sat back behind it -- its thigh near upright, the shin taking the
# bend, the chest up and the kicking hip rolled over the other
ROUND_KICK = dict(
    thigh_r=(-0.12, -0.955, 0.255), calf_r=(-0.44, -0.85, 0.28), foot_r=(0.66, -0.75, 0.02),
    thigh_l=(0.05, 0.02, -0.998), calf_l=(-0.34, 0.18, -0.922), foot_l=(0.85, 0.08, -0.52),
    spine_01=(0.0, -0.01, 1.0), spine_02=(0.0, -0.03, 1.0), spine_03=(0.0, -0.04, 1.0),
    neck_01=(0.0, -0.06, 1.0), head=(0.0, -0.26, 0.97),
    upperarm_r=(-0.73, 0.44, -0.52), lowerarm_r=(-0.36, 0.80, -0.48), hand_r=(-0.36, 0.80, -0.48),
    palm_r=(0.78, 0.62, 0.0),
    via=dict(thigh_r=(-0.58, -0.74, 0.33), calf_r=(-0.78, 0.59, -0.20), foot_r=(0.0, -0.65, -0.76)),
    swing=ROUND_SWING, tilt=(23.0, (-0.24, 1.0)), cover="l", tuck=(0.11, -0.09, 0.17), carried=ROUND_ARM,
    feel=(0.16, 0.20, 0.20, 0.045, 0.022, (0.22, 0.65, 1.35)))
# the hips as they were, sat back behind the standing leg (--bite "sat_back")
ROUND_SAT = dict(thigh_l=(0.31, 0.02, -0.95), calf_l=(-0.26, 0.20, -0.945), tilt=(20.0, (0.0, 1.0)),
                 spine_01=(0.0, -0.04, 1.0), spine_02=(0.0, -0.10, 0.995), spine_03=(0.0, -0.12, 0.99))
# how it was held until then (--bite "dainty", hold_check)
ROUND_DAINTY = dict(
    calf_r=(-0.29, -0.90, 0.285), foot_r=(0.34, -0.82, 0.22), thigh_l=(0.16, 0.06, -0.985), calf_l=(-0.16, 0.10, -0.98),
    upperarm_r=(-0.44, 0.58, -0.69), lowerarm_r=(-0.40, 0.34, -0.85), hand_r=(-0.36, 0.26, -0.90),
    tuck=(0.09, -0.07, 0.15), carried=ROUND_CARRIED)
# the first try at it (--bite "first_try", arm_check): the free arm straight
# back from the guard, which is through his own chest and out of his back
ROUND_FIRST_TRY = dict(
    upperarm_r=(-0.22, 0.80, -0.56), lowerarm_r=(0.02, 0.86, -0.51), hand_r=(0.02, 0.86, -0.51), swing={})
ROUND_TWIST = {"pelvis": 1.885, "spine_01": (-0.366, 0.175), "spine_02": (-0.366, 0.175), "spine_03": (-0.366, 0.175)}
# Saud's low kick (2027-01-01, "new moves"): the round leg swung down into
# the man's lead thigh -- the hips turned less than for the ribs, the body
# more upright over a bent standing leg, the chamber low
LOW_KICK = dict(
    thigh_r=(-0.12, -0.84, -0.52), calf_r=(-0.24, -0.93, -0.28), foot_r=(0.60, -0.78, -0.18),
    thigh_l=(0.0, -0.30, -0.955), calf_l=(-0.26, 0.36, -0.895), foot_l=(0.70, -0.55, -0.45),
    spine_01=(0.0, 0.0, 1.0), spine_02=(0.0, -0.01, 1.0), spine_03=(0.0, -0.03, 1.0),
    neck_01=(0.0, -0.06, 1.0), head=(0.0, -0.20, 0.98),
    upperarm_r=(-0.66, 0.50, -0.56), lowerarm_r=(-0.28, 0.84, -0.46), hand_r=(-0.28, 0.84, -0.46),
    palm_r=(0.78, 0.62, 0.0),
    via=dict(thigh_r=(-0.56, -0.74, -0.38), calf_r=(-0.82, 0.46, -0.20), foot_r=(0.0, -0.65, -0.76)),
    swing=ROUND_SWING, tilt=(15.0, (-0.3, 1.0)), cover="l", tuck=(0.09, -0.09, 0.17), carried=ROUND_ARM,
    feel=(0.14, 0.14, 0.14, 0.036, 0.018, (0.20, 0.62, 1.30)))
LOW_SAT = dict(thigh_l=(0.14, -0.36, -0.92), calf_l=(-0.12, 0.30, -0.95), tilt=(13.0, (0.0, 1.0)),
               spine_01=(0.0, -0.01, 1.0), spine_02=(0.0, -0.03, 1.0), spine_03=(0.0, -0.06, 1.0))
LOW_TWIST = {"pelvis": 1.45, "spine_01": (-0.28, 0.14), "spine_02": (-0.28, 0.14), "spine_03": (-0.28, 0.14)}
# AL-SAQR's round kick turns the hips further over than the rest -- his own
# (SIGNATURE) -- and the spine gives the extra back, so the chest is where theirs is
ROUND_SIGNATURE = {"glove": {"pelvis": 2.105, "spine_01": (-0.439, 0.175), "spine_02": (-0.439, 0.175),
                             "spine_03": (-0.439, 0.175)}}
# The finisher is that kick carried right round: the same pose as it lands,
# leaning further, the free arm swinging back and riding the chest through
# the turn (straight down in front of him it read as hugging himself), and
# the leg held out through the sweep. The clip turns him about the support
# ball, so author_strike takes the turn he has made by his contact back out
# of the shape (unspun), and his head stays on the man until the turn takes
# it, then comes round ahead of the body (spin_look).
ROUND_FINISH = dict(
    ROUND_KICK,
    upperarm_r=(-0.55, 0.40, -0.73), lowerarm_r=(-0.35, 0.55, -0.76), hand_r=(-0.35, 0.55, -0.76),
    palm_r=(0.30, 0.95, 0.0), tilt=(24.0, (0.0, 1.0)),
    carried=ROUND_ARM + ("upperarm_r", "lowerarm_r", "hand_r", "palm_r"),
    feel=(0.16, 0.10, 0.00, 0.080, 0.000, (0.20, 0.60, 1.25)))


# what each body needs of the round kick and the finisher (2027-01-01):
# "drop", the kicking leg aimed lower -- AL-SAQR's glove body stands higher on
# longer legs, and without it they came in high over Saud's ribs (32 and 37 cm
# on the first round kick; with today's, 0.32 of drop had the kick 15 cm low);
# "heel", the support heel up further; a standing leg of its own (the tall
# guards' straighter, or their hips rise under the 8 cm a kick lifts them;
# AL-WAHSH's own, or his kick lands 25 cm to one side instead of 19); and
# "tuck", where the covering fist goes, further out for AL-WAHSH: at Saud's
# spot it went 3.8 cm into his own bigger jaw (measured on his mesh)
ROUND_FIT = {"glove": dict(thigh_l=(-0.03, 0.03, -0.999), calf_l=(-0.38, 0.18, -0.907), drop=0.17, heel=0.14),
             "boxer": dict(thigh_l=(0.03, 0.03, -0.999), calf_l=(-0.34, 0.18, -0.923), heel=0.23),
             "peekaboo": dict(thigh_l=(0.12, 0.02, -0.992), calf_l=(-0.30, 0.18, -0.937), heel=0.09,
                              tuck=(0.13, -0.05, 0.21))}


def fitted(shape, stance):
    """The round kick or finisher, as this stance's body throws it (ROUND_FIT)."""
    fit = ROUND_FIT.get(stance, {})
    out = dict(shape, **{k: v for k, v in fit.items() if k in shape})
    drop = fit.get("drop", 0.0) if "high_kick" not in SABOTAGE else 0.0
    for b in ("thigh_r", "calf_r", "foot_r"):
        x, y, z = out[b]; out[b] = (x, y, z - drop)
    x, y, z = out["foot_l"]; out["foot_l"] = (x, y, z - fit.get("heel", 0.0))
    return out


def unspun(shape, twist, turn, folded):
    """A shape written as it lands, for a clip that has turned the whole man
    `turn` radians by then (and `folded` by the chamber): the same shape
    before that turn."""
    out = {}
    for n, v in shape.items():
        if n in ("via", "swing"):
            v = {b: a if b in shape.get("carried", ()) else _turned(a, -folded) for b, a in (v or {}).items()}
        elif n == "tilt":
            v = (v[0], _turned((v[1][0], v[1][1], 0.0), -turn)[:2])
        elif isinstance(v, tuple) and len(v) == 3 and not n.startswith("tuck") and n not in shape.get("carried", ()):
            v = _turned(v, -turn)
        out[n] = v
    tw = dict(twist)
    tw["pelvis"] = tw["pelvis"] - turn
    return out, tw


def _strikes(base=None, stance=None):
    import build_saud as L
    G = dict(L.GUARD if base is None else base)
    if "upright" in SABOTAGE and stance == "mma":
        # --bite "upright": Saud stood on his stance as it was until
        # 2026-09-28, which the stance check has to tell from this one
        G = dict(L.MMA_GUARD_2026_09_26)
    if "craned" in SABOTAGE and stance == "mma":
        # --bite "craned": the stance as it was until 2026-09-30 -- the neck
        # bent 26 degrees with the skull extended on it, the lead fist 5.8 cm
        # under the chin, the rear wrist bent 16.5, the soles rolled -- which
        # the stance check's keys of that day (chest_bend and the rest,
        # build_saud.MMA_SPEC) have to tell from the solved one
        G = dict(L.MMA_GUARD_2026_09_28)
    if "guard" in SABOTAGE:
        # the guard's arms as they were until 2026-09-24
        for s, x in (("l", 1.0), ("r", -1.0)):
            G["upperarm_" + s] = (0.16 * x, -0.60, -0.80)
            G["lowerarm_" + s] = (-0.20 * x, -0.05, 0.98)
            G["hand_" + s] = (-0.10 * x, -0.05, 0.99)
    if "palms" in SABOTAGE:
        for k in L.PALMS:
            G.pop(k, None)

    def over(**kw):
        d = dict(G); d.update(kw); return d

    S = {}

    # ---- lead hand, straight, almost no body behind it
    S["Jab"] = (over(
        clavicle_l=(0.84, -0.52, 0.14),
        # The punch rises to the chin: aimed 14 degrees DOWN from the shoulder
        # it landed 32 cm under the head joint, at the chest (measured on the
        # shipped clips, 2026-09-26); a straight punch at a man his own size
        # lands at the jaw, a little above the shoulder it leaves.
        upperarm_l=(0.20, -0.96, +0.12),
        lowerarm_l=(0.08, -0.99, +0.08),
        hand_l=(0.04, -1.00, +0.06),
        palm_l=(0.0, 0.0, -1.0),               # the fist turns over: palm down at the end
        # the rear hand stays where the guard has it, at the jaw -- it used
        # to be put back "on the chin" by aims of its own, which were the
        # old guard's hands-beside-the-head
        spine_03=(0, -0.20, 0.98), neck_01=(0, -0.14, 0.99),
    ), {"spine_02": -0.10, "spine_03": -0.16})

    # ---- rear hand, the whole body turning into it
    S["Cross"] = (over(
        clavicle_r=(-0.80, -0.58, 0.14),
        upperarm_r=(-0.18, -0.96, +0.12),
        lowerarm_r=(-0.06, -0.99, +0.08),
        hand_r=(-0.03, -1.00, +0.06),
        palm_r=(0.0, 0.0, -1.0),               # palm down at the end
        # the lead hand stays in the guard, covering
        thigh_r=(-0.22, 0.10, -0.97),          # rear heel turns over
        calf_r=(-0.04, -0.06, -1.00),
        foot_r=(0.34, -0.80, -0.50),
        spine_03=(0, -0.22, 0.97), neck_01=(0, -0.12, 0.99),
    ), {"pelvis": 0.26, "spine_01": 0.22, "spine_02": 0.26, "spine_03": 0.30})

    # ---- rear hand again, but round instead of through
    S["Hook"] = (over(
        clavicle_r=(-0.72, -0.60, 0.34),
        upperarm_r=(-0.74, -0.66, +0.06),      # elbow out, level with the shoulder
        lowerarm_r=(0.16, -0.97, 0.18),        # the fist a little above it, at the jaw
        hand_r=(0.30, -0.94, 0.14),
        palm_r=(0.0, 0.20, -1.0),              # a horizontal fist, palm down
        # the lead hand stays in the guard
        thigh_r=(-0.24, 0.08, -0.97),
        foot_r=(0.40, -0.76, -0.51),
        spine_03=(0.10, -0.22, 0.97),
    ), {"pelvis": 0.34, "spine_01": 0.30, "spine_02": 0.36, "spine_03": 0.42})

    # ---- the round kick build_saud already had, kept verbatim
    # The support foot pivots onto its ball, heel up, which is what a kicker
    # does and which is also the only honest way the hip gets any height: the
    # legs cannot be longer than straight, so a flat-footed support leg buys
    # 4.8 cm and this buys 10.2. The browser cheats it by lifting hipY and
    # drawing the feet from the hip; a skeleton has to earn it.
    # 2026-12-16: the arms are the man's OWN guard's (both fists up) -- L.KICK
    # swung the rear arm back and down and left the lead fist at the throat --
    # and the kicking leg is extended (L.KICK's was a folded high chamber).
    kick = dict(L.KICK, foot_l=SUPPORT_FOOT,
                thigh_r=(0.46, -0.82, 0.34), calf_r=(0.60, -0.75, 0.28), foot_r=(0.72, -0.60, 0.34))
    for k in ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r", "palm_l", "palm_r"):
        if k in G:
            kick[k] = G[k]
    # the glove's own blade: the shared kick's -0.44 (the boxer's) ate half the
    # turn of his signature kick on his squarer stance (15 degrees of 23)
    if stance == "glove":
        kick["twist:pelvis"] = G["twist:pelvis"]
    # 2026-12-22 (the kick, "lead glove at the chin, kicking-side arm down"): the
    # rear arm swings DOWN and back for balance through the kick, not up with
    # the guard -- measured on the clip, its hand rose 1.45 -> 1.61 m at contact
    # Saud's alone (his stance): the street men's and the bosses' kicks are as they were.
    if stance == "mma":
        kick["upperarm_r"] = (-0.30, 0.35, -0.89)
        kick["lowerarm_r"] = (-0.10, -0.20, -0.97)
    # 2026-12-22 (the pairs): AL-WAHSH's and AL-SAQR's round kick at Saud's
    # ribs, where its mark is; at the shared height it came in 20 and 14 cm
    # over them, at his shoulder. The leg only: same frames, same support foot.
    # AL-SAQR's glove body stands higher on longer legs, so his is lower again
    # (0.17 as a man, then 15 cm over the ribs).
    if stance in KICK_LOWER and "high_kick" not in SABOTAGE:
        for b in ("thigh_r", "calf_r", "foot_r"):
            x, y, z = kick[b]; kick[b] = (x, y, z - KICK_LOWER[stance])
    S["Kick"] = (kick, {"pelvis": 0.30, "spine_01": 0.26, "spine_02": 0.22})

    # ---- rear knee, straight up the middle, both hands pulling down
    S["Knee"] = (over(
        thigh_r=(-0.16, -0.86, 0.48),
        calf_r=(-0.10, -0.12, -0.99),
        foot_r=(-0.06, -0.40, -0.91),
        thigh_l=(0.10, 0.04, -0.99),           # support leg straightens
        calf_l=(0.02, -0.02, -1.00),
        foot_l=SUPPORT_FOOT,
        upperarm_l=(0.34, -0.50, -0.79),       # hands pull the head down
        lowerarm_l=(0.10, -0.80, -0.59),
        upperarm_r=(-0.34, -0.50, -0.79),
        lowerarm_r=(-0.10, -0.80, -0.59),
        spine_02=(0, -0.30, 0.95), spine_03=(0, -0.34, 0.94),
        neck_01=(0, -0.24, 0.97),
    ), {})

    # ---- lead hand up from under, off a dip: elbow down in front of the
    # ribs, forearm upright, palm to himself (Saud's alone, 2027-01-01)
    S["Uppercut"] = (over(
        clavicle_l=(0.84, -0.50, 0.20),
        upperarm_l=(0.06, -0.90, -0.44),
        lowerarm_l=(0.00, -0.68, 0.73),
        hand_l=(0.00, -0.58, 0.81),
        palm_l=(0.0, 1.0, 0.0),
        thigh_l=(0.03, -0.40, -0.92),           # the lead leg drives him up
        calf_l=(0.07, 0.17, -0.98),
        spine_02=(0.0, -0.17, 0.98), spine_03=(0.0, -0.15, 0.99), neck_01=(0, -0.12, 0.99),
        # half way: the fist dropped to the ribs, the load
        via=dict(clavicle_l=(0.86, -0.46, 0.10), upperarm_l=(0.10, -0.34, -0.93),
                 lowerarm_l=(0.02, -0.90, 0.20), hand_l=(0.02, -0.86, 0.40), palm_l=(0.0, 1.0, 0.0)),
    ), {"pelvis": -0.12, "spine_01": -0.10, "spine_02": -0.16, "spine_03": -0.18})

    # ---- rear elbow, the arm folded: swung round level, the point of the
    # elbow leading across (Saud's alone, the clinch)
    S["Elbow"] = (over(
        clavicle_r=(-0.70, -0.68, 0.24),
        upperarm_r=(0.42, -0.86, 0.28),
        lowerarm_r=(0.76, 0.62, 0.20),           # forearm folded back past the chin
        hand_r=(0.80, 0.58, 0.16),
        palm_r=(0.0, 0.30, -1.0),
        thigh_r=(-0.22, 0.10, -0.97),            # the rear heel turns over
        calf_r=(-0.04, -0.06, -1.00),
        foot_r=(0.34, -0.80, -0.50),
        spine_03=(0.06, -0.20, 0.98), neck_01=(0, -0.12, 0.99),
        # half way: the elbow out to the side, level, the swing still to come
        via=dict(clavicle_r=(-0.84, -0.48, 0.24), upperarm_r=(-0.62, -0.74, 0.26),
                 lowerarm_r=(0.90, 0.40, 0.18), hand_r=(0.92, 0.36, 0.16), palm_r=(0.0, 0.30, -1.0)),
    ), {"pelvis": 0.30, "spine_01": 0.26, "spine_02": 0.30, "spine_03": 0.34})

    # ---- the spinning kick. The turn itself is carried by the root, below.
    S["Special"] = (over(
        thigh_r=(-0.52, -0.80, 0.30),
        calf_r=(-0.28, -0.94, 0.20),
        foot_r=(-0.20, -0.96, 0.18),
        thigh_l=(0.08, 0.16, -0.98),
        calf_l=(0.02, 0.00, -1.00),
        foot_l=SUPPORT_FOOT,
        upperarm_l=(0.62, -0.42, -0.66),       # arms in, the way a turn needs
        lowerarm_l=(0.20, -0.56, 0.80),
        upperarm_r=(-0.70, 0.30, -0.65),
        lowerarm_r=(-0.24, -0.40, 0.88),
        spine_02=(0.16, -0.16, 0.97), spine_03=(0.10, -0.10, 0.99),
    ), {"pelvis": 0.20})

    if stance in SPECIAL_LOWER and "high_kick" not in SABOTAGE:
        for b in ("thigh_r", "calf_r", "foot_r"):
            x, y, z = S["Special"][0][b]; S["Special"][0][b] = (x, y, z - SPECIAL_LOWER[stance])

    # ---- each boss's signature (SIGNATURE): his own strike, with more body
    if stance in SIGNATURE and "no_signature" not in SABOTAGE:
        mv, aims, twist, _held = SIGNATURE[stance]
        shape, tw = S[mv]
        S[mv] = (dict(shape, **aims), dict(tw, **twist))

    # ---- and the one that is not a strike: what he does between them
    S["Guard"] = (dict(G), {})
    if stance in RELATIVE_TORSO and "abs_torso" not in SABOTAGE:
        from mathutils import Vector
        for mv, (shape, _tw) in S.items():
            if mv == "Guard":
                continue
            for n in TORSO:
                if n in shape and n in G and tuple(shape[n]) != tuple(G[n]):
                    q = Vector(L.GUARD[n]).normalized().rotation_difference(Vector(shape[n]).normalized())
                    shape[n] = tuple((q @ Vector(G[n]).normalized()).normalized())
    straight = S.get("Kick")        # the kick before the round one: up from under
    if stance in ROUND_SETS and "old_kick" not in SABOTAGE:
        # written whole, as they land: after RELATIVE_TORSO, which is for the
        # shapes written on another man's guard
        turned = ROUND_SIGNATURE.get(stance) if "no_signature" not in SABOTAGE else None
        held = ROUND_DAINTY if "dainty" in SABOTAGE else ROUND_FIRST_TRY if "first_try" in SABOTAGE else \
            ROUND_SAT if "sat_back" in SABOTAGE else {}
        S["Kick"] = (fitted(dict(G, **dict(ROUND_KICK, **held)), stance), dict(turned or ROUND_TWIST))
        S["Special"] = (fitted(dict(G, landed=True, **ROUND_FINISH), stance), dict(ROUND_TWIST))
    if stance == "mma":                     # Saud's alone
        S["LowKick"] = (dict(G, **dict(LOW_KICK, **(LOW_SAT if "sat_back" in SABOTAGE else {}))), dict(LOW_TWIST))
        if "low_high" in SABOTAGE:          # --bite: a head kick in its place
            S["LowKick"] = (dict(G, **ROUND_KICK), dict(ROUND_TWIST))
        if "low_under" in SABOTAGE:         # --bite: the old straight-up kick
            S["LowKick"] = straight
    if "palms" in SABOTAGE:
        for shape, _tw in S.values():
            for k in L.PALMS:
                shape.pop(k, None)
    return S


# ================================================================ the bosses
# Everything here is read from DT_Fighters.csv at run time except the reading
# of the canon, which is a sentence each and is what the amplitude and the
# stance are FOR. `amp` scales how far a strike travels past the guard: a man
# half again the size does not throw a tidier punch, he throws a bigger one.
BOSSES = {
    "Boss": dict(kind="boss", canon=(
        "What staying looks like when you are very good at it. The complete "
        "fighter: hands and legs, and the most power in the game.")),
    "Saqr": dict(kind="saqr", canon=(
        "All legs, no patience. He fell too, years back, and gave up asking "
        "about it -- which is where the impatience comes from.")),
    "Zayos": dict(kind="zayos", canon=(
        "A boxing monster: gloves, a body half again the size of any man in "
        "the Halqa, long arms, slow. He only ever punches.")),
}

ENEMIES = os.path.abspath(os.path.join(PROJECT, "..", "saud-fighter", "assets", "enemies.js"))


def browser_build(kind):
    """`sc` and `look.build` for one archetype, out of the browser's roster.

    They are read from there and not written here because the UE5 export
    DROPS them: DT_Fighters.csv carries health, power, speed, range, interval,
    guard and the move list, and no column for how big the man is. All three
    bosses ride Saud's one rig at Saud's proportions, so ZAYOS being "half
    again the size" is actor scale in the engine -- but it is still the only
    number that says his strike should travel further past the guard than
    AL-SAQR's, so it comes from the source of truth rather than from a
    constant typed in here.
    """
    import re
    src = open(ENEMIES, encoding="utf-8").read()
    m = re.search(r"^\s*%s\s*:\s*\{" % kind, src, re.M)
    assert m, "no %s in %s" % (kind, ENEMIES)
    # brace-count to the end of the entry: `col:{...}` and `look:{...}` are
    # nested inside it, so a non-greedy match stops at the first of them.
    i = src.index("{", m.start())
    depth, j = 0, i
    while j < len(src):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    body = src[i:j + 1]
    sc = re.search(r"\bsc\s*:\s*([0-9.]+)", body)
    bd = re.search(r"\bbuild\s*:\s*([0-9.]+)", body)
    assert sc and bd, "%s has no sc/build in %s" % (kind, ENEMIES)
    return float(sc.group(1)), float(bd.group(1))


def character(kind):
    """How big he is, turned into how he throws.

    Amplitude is how far past the guard a strike goes and stance is how wide
    he stands. A third of the size difference, not all of it: the rig is the
    same rig, so the limbs are the same length, and what a bigger man
    actually does differently is commit further -- he does not grow an arm.
    """
    sc, build = browser_build(kind)
    return dict(sc=sc, build=build,
                amp=1.0 + (sc - 1.0) * 0.32,
                stance=1.0 + (build - 1.0) * 0.26,
                settle=0.04 + (sc - 1.0) * 0.26)

# Phase two. At half health the browser turns two of the three ENRAGED --
# index.html:3553, `isBoss = (e.kind === 'boss' || e.kind === 'saqr')`, so
# ZAYOS is deliberately not in it -- and gives them `special` plus spd x1.20
# and rate x0.70. The clip that changes is the one that appears: the spin
# kick. The speed-up is an interval between strikes, not a faster strike, so
# it changes no clip's length.
PHASE_TWO = ("Boss", "Saqr")

# ================================================================== Saud
SAUD = dict(key="Saud", canon=(
    "The one who fell. Eighteen, and already a professional: every strike "
    "the game gives him, and every state a fight puts him in."))


def saud_character():
    """His size out of his own roster file (assets/saud.js), through the
    same mapping character() gives the bosses."""
    sys.path.insert(0, HERE)
    from hero import roster
    s = roster.spec("saud")
    sc, build = float(s["sc"]), float(s["look"].get("build", 1.0))
    return dict(sc=sc, build=build, amp=1.0 + (sc - 1.0) * 0.32,
                stance=1.0 + (build - 1.0) * 0.26, settle=0.04 + (sc - 1.0) * 0.26)


SOURCE = os.path.join(PROJECT, "Source", "SaudFighter", "Combat")


def engine_timings():
    """How long the engine holds a fighter in each state, read out of the
    C++ that holds him there -- a clip that is longer than its state is
    cut off, and one that is shorter stands still at the end. Parsed, not
    copied, for the reason browser_phase_two() parses the browser."""
    import re
    base = open(os.path.join(SOURCE, "FighterBase.cpp"), encoding="utf-8").read()
    hero = open(os.path.join(SOURCE, "SaudCharacter.cpp"), encoding="utf-8").read()
    def one(pat, src, what):
        m = re.search(pat, src)
        assert m, "the engine no longer says how long %s lasts (%s)" % (what, pat)
        return [float(g) for g in m.groups()]
    heavy, light = one(r"HitStunRemaining\s*=\s*Attack\.bHeavy\s*\?\s*([0-9.]+)f\s*:\s*([0-9.]+)f", base, "a hit")
    death, down = one(r"DownRemaining\s*=\s*Health\s*<=\s*0\.f\s*\?\s*([0-9.]+)f\s*:\s*([0-9.]+)f", base, "a knockdown")
    getup, = one(r"InvulnerableRemaining\s*=\s*([0-9.]+)f;\s*//\s*brief mercy on getting up", base, "getting up")
    leap, dash = one(r"DashRemaining\s*=\s*bLeap\s*\?\s*([0-9.]+)f\s*:\s*([0-9.]+)f", hero, "a dash")
    return dict(hit_light=light, hit_heavy=heavy, down=down, death=death, getup=getup, dash=dash, leap=leap)


# drawFighter, index.html:1515-1522: a moving fighter bobs sin(t*11)*2.2 px
# and swings his legs sin(t*11)*0.42 rad -- one cycle of both legs every
# 2*pi/11 s. That is the walk's length; the stride is then whatever the
# engine's MoveSpeed covers in it, so the planted foot is still on the
# ground it landed on while the capsule moves over it.
WALK_RATE = 11.0
WALK_BOB_PX = 2.2
# Saud faces -Y and +X is his left. A heading is not a facing here, so the
# locomotion is a clip per heading: since 2026-10-04 ("360 locomotion", the
# spec's names) eight of them, relative to the facing, + toward his left --
# Fwd 0, FwdLeft 45, Left 90, BackLeft 135, Back 180, BackRight -135, Right
# -90, FwdRight -45 degrees -- for each of two tiers (below). The dash stays
# four ways (DASH_DIRS).
_D = math.sqrt(0.5)
DIRS = {"Fwd": (0.0, -1.0, 0.0), "FwdLeft": (_D, -_D, 0.0), "Left": (1.0, 0.0, 0.0),
        "BackLeft": (_D, _D, 0.0), "Back": (0.0, 1.0, 0.0), "BackRight": (-_D, _D, 0.0),
        "Right": (-1.0, 0.0, 0.0), "FwdRight": (-_D, -_D, 0.0)}
DIR_DEG = {"Fwd": 0, "FwdLeft": 45, "Left": 90, "BackLeft": 135, "Back": 180, "BackRight": -135,
           "Right": -90, "FwdRight": -45}
DASH_DIRS = ("Fwd", "Back", "Left", "Right")
# The two tiers (2026-10-04). RUN: his full speed (DT_Fighters MoveSpeed),
# the browser's 2*pi/11 s cycle -- what Walk_Fwd/Back/Left/Right were until
# that day, renamed Run_*, authored exactly as they were, plus the four
# diagonals. WALK: WALK_SHARE of that speed (SaudSteer::WalkShare), the feet
# alternating with both on the floor at every change of support in every
# direction, never both off it.
#
# The walk tier's cycle is not the browser's: one cycle a set covers
# WALK_STRIDE of floor, so its length is WALK_STRIDE / (WALK_SHARE x speed) --
# Saud and the street men 16 frames (0.53 s) at 153 cm/s, AL-WAHSH 15, AL-
# SAQR 12, ZAYOS 21. Why so short for a walk (a guard walk is 0.7-1.0 s, was
# the brief): sideways with no flight neither swing overlaps the other, so
# each moves the gap between the feet by the whole stride and the gap swings
# over v*T -- at 153 cm/s and 0.7 s, 1.07 m: on Saud's 40 cm guard, from 3
# cm crossed to a metre apart; and forward the planted foot rides v*T*duty
# = 0.64 m under him, which takes his hips 6 cm under the guard to keep the
# knee off its lock (the gait's arithmetic on the guards' own feet,
# 2026-10-04). 0.80 m a cycle keeps the feet apart with the side walk's
# stance spread no more than 5 cm (WALK_GAP), the forward ankle in reach.
WALK_SHARE = 0.45
WALK_STRIDE = 0.80         # m of floor a walk-tier cycle covers
WALK_DUTY = 0.60           # each foot on the floor 60 % of the walk's cycle: double support 2 x 10 %
WALK_TIER_CLEAR = 0.10     # the walk's swing lift (ankle), every set: a walk is not a runner's 30 cm
WALK_TIER_BOB = 0.012      # m: the walk sinks this much between the mid-stances, twice a cycle
WALK_FRONT = 0.08          # the walk's feet centred this far toward his front of the hips (the ankle
                           # is 15.5 cm behind the ball: centred on the ball the toe-off ankle left reach)
WALK_GAP = 0.12            # m: the least the feet's balls are kept apart across him in the plan (the
                           # check holds 8 cm, as it holds the run): a side or diagonal walk is spread
                           # this wide, symmetric about the hips, wherever its own stance is narrower
# The turns (2026-10-04): in place, from the guard, the body starting turned
# BACK by the turn (Turn_L90 starts 90 degrees to the right of the root's
# facing) and stepping round to face it, ending in the guard; and the run's
# Pivot_180. Their lengths are the game's (SaudSteer::TurnSeconds; check()
# reads the header and holds these to it): the steering holds the turn that
# long, so the clips match it to a frame. Signed degrees the body turns, +
# toward his left: Turn_180 goes round to his right, the open side of an
# orthodox stance (the lead foot never has to cross in front of the rear).
TURN_SECONDS = {"Turn_L90": 0.50, "Turn_R90": 0.50, "Turn_180": 0.70, "Pivot_180": 0.45}
TURN_DEG = {"Turn_L90": 90.0, "Turn_R90": -90.0, "Turn_180": -180.0, "Pivot_180": -180.0}
TURN_LIFT = 0.08           # a turning step's ankle lift
TURN_FOLLOW = 0.5          # a planted foot pivots on its ball by this share of the body's turn over it
TURN_TOL_DEG = 5.0         # a turn's body starts and ends within this of its angle
STEER_HEADER = os.path.join(PROJECT, "Source", "SaudFighter", "Combat", "SaudSteer.h")


def walk_frames(speed, stride=None):
    """The walk tier's cycle in frames for a man whose full speed is
    `speed` cm/s: WALK_STRIDE of floor at WALK_SHARE of it."""
    return max(8, int(round((stride or WALK_STRIDE) / (WALK_SHARE * speed / 100.0) * FPS)))


def steer_constants():
    """SaudSteer::TurnSeconds and WalkShare, read out of the header the game
    steers by (the movement track's, 2026-10-04) -- or None if it is not
    there. Parsed, not copied, as engine_timings reads the C++."""
    import re
    if not os.path.exists(STEER_HEADER):
        return None
    src = open(STEER_HEADER, encoding="utf-8").read()
    out = {}
    for name, enum in (("Turn_L90", "L90"), ("Turn_R90", "R90"), ("Turn_180", "Back180"), ("Pivot_180", "Pivot180")):
        m = re.search(r"ETurn::%s\s*\?\s*([0-9.]+)f" % enum, src)
        out[name] = float(m.group(1)) if m else None
    m = re.search(r"constexpr\s+float\s+WalkShare\s*=\s*([0-9.]+)f", src)
    out["WalkShare"] = float(m.group(1)) if m else None
    return out
# index.html:1506-1507, blocking: lean 0.16 against the guard's 0.06, the
# hip 3 px lower, both arms higher and tighter than the guard's.
BLOCK_LEAN = 0.16 - BASE_LEAN
BLOCK_HIP_PX = 3.0
# index.html:1509-1511, hit: hk = clamp(hitT / 0.28) with hitT counting down
# from 0.22 or 0.34; lean 0.06 - hk*0.5, hip hk*4 px lower, both arms thrown.
HIT_SPAN = 0.28
HIT_LEAN = 0.5
HIT_HIP_PX = 4.0
# index.html:1572-1575, down: the body turns back 1.30 rad over the knock-
# down. The browser also slides the drawing 30 px back, a picture's offset
# with no capsule under it; here he sits down and back half a metre and ends
# with his feet where he stood, which is where he has to get up from.
DOWN_TILT = 1.30


# ===================================================================== data
def read_csv(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def parse_moves(cell):
    """The Moves column is an Unreal array literal: ("Jab","Cross")."""
    return [p.strip().strip('"') for p in cell.strip('()').split(",") if p.strip()]


BROWSER = os.path.abspath(os.path.join(PROJECT, "..", "saud-fighter", "index.html"))


def browser_phase_two():
    """Which fighters the browser turns ENRAGED at half health, read out of
    the browser itself. It is the source of truth for every number in this
    project, and a constant copied out of it is a constant that goes stale
    quietly -- so this parses the line rather than trusting the copy."""
    import re
    with open(BROWSER, encoding="utf-8") as fh:
        for line in fh:
            if "isBoss" in line and "e.kind" in line:
                kinds = re.findall(r"e\.kind\s*===\s*'([a-z]+)'", line)
                return {k.capitalize() for k in kinds}
    raise AssertionError("the browser's isBoss line is gone from %s" % BROWSER)


FOLDER = {"bosses": "Bosses", "saud": "Saud", "street": "Street"}

# Since 2026-09-25 Saud stands as a mixed martial artist (build_saud.
# MMA_GUARD) and nobody else does. The street men -- the thug, the brawler,
# every man with no clips of his own -- used to play Saud's; they play these
# now: the same twenty clips, struck on the boxer's GUARD, and the engine
# looks here before it looks at Saud's (SaudMotionComponent::Find).
STREET = dict(key="Street", canon=(
    "The street men, and anyone else with no clip of his own: Saud's clips "
    "on the boxer's guard, since Saud alone stands as a mixed martial artist."))
# Saud's alone, thrown by his own combos (Combat/SaudStrikes.h): nobody else
# throws them, so the street men's copy of his set has none of them
SAUD_ONLY = ("Uppercut", "Elbow", "LowKick")
# which guard each set is struck from (build_saud.GUARDS / STANCE_OF)
GUARD_OF = {"Saud": "mma", "Saqr": "glove", "Boss": "peekaboo", "Zayos": "heavy"}


def _strike_clips(key, row, who, moves, attacks, phase_two_ok, folder):
    out, seen = [], []
    for mv in moves:
        if mv in seen:              # Zayos throws hook twice; one clip
            continue
        seen.append(mv)
        a = attacks[mv]
        su, ac, rc = float(a["Startup"]), float(a["Active"]), float(a["Recovery"])
        out.append(dict(
            boss=key, display=row["DisplayName"], arabic=row["DisplayNameArabic"],
            move=mv, kind="strike", state="Attack", su=su, ac=ac, rc=rc, seconds=su + ac + rc,
            frames=max(2, int(round((su + ac + rc) * FPS))),
            contact=int(round(su * FPS)),
            limb=MOVES[mv][4], phase_two=(phase_two_ok and mv == "Special"),
            amp=who["amp"], stance=who["stance"], settle=who["settle"],
            speed=float(row["MoveSpeed"]), interval=float(row["AttackInterval"]),
            name="A_%s_%s" % (key, mv), folder=folder, guard=GUARD_OF.get(key, "boxer")))
    # What he does when he is not throwing anything. The browser bobs a
    # standing fighter at Math.sin(f.anim * 2.4) * 1.1 (index.html:1515)
    # and that 2.4 is a constant -- every fighter in the game breathes at
    # the same rate whatever his speed. Three different cycle lengths
    # here, one per boss, was a number with no source behind it.
    cyc = IDLE_SECONDS
    out.append(dict(boss=key, display=row["DisplayName"], arabic=row["DisplayNameArabic"],
                    move="Guard", kind="guard", state="Idle", su=0.0, ac=0.0, rc=0.0, seconds=cyc,
                    frames=int(round(cyc * FPS)), contact=-1, limb=None,
                    phase_two=False, amp=who["amp"], stance=who["stance"],
                    settle=who["settle"], speed=float(row["MoveSpeed"]),
                    interval=float(row["AttackInterval"]),
                    name="A_%s_Guard" % key, loop=True, folder=folder,
                    guard=GUARD_OF.get(key, "boxer")))
    return out


def plan(who=("bosses", "saud", "street")):
    """Every clip that should exist, and what decides it. Reads the tables;
    invents nothing."""
    attacks = {r["Name"]: r for r in read_csv("DT_Attacks.csv")}
    fighters = {r["Name"]: r for r in read_csv("DT_Fighters.csv")}
    clips = []
    if "bosses" in who:
        for key, meta in BOSSES.items():
            row = fighters[key]
            moves = parse_moves(row["Moves"])
            if key in PHASE_TWO and "Special" not in moves:
                moves = moves + ["Special"]
            man = character(meta["kind"])
            clips += _strike_clips(key, row, man, moves, attacks, True, FOLDER["bosses"])
            clips += _boss_moves(key, row, man, FOLDER["bosses"])
    for set_, spec in (("saud", SAUD), ("street", STREET)):
        if set_ in who:
            clips += _hero_clips(spec["key"], FOLDER[set_], fighters, attacks)
    # the hits: reactions by blow, falls, combos, and both sides of a blow
    clips += H.plan(clips, who)
    # the defence (motion_guard): after everything else, so no clip that was
    # here before it moves in its manifest
    clips += G.plan(clips, who)
    return clips


def locomotion(state, speed, stride=None):
    """A set's locomotion (2026-10-04, "360 locomotion"): the walk tier and
    the run tier eight ways each, every loop of a tier on one cycle, the
    three turns in place and the run's pivot. `state` is the set's clip
    maker; `speed` his full speed, cm/s; `stride` his own walk's floor a
    cycle (BOSS_GAIT), or the shared WALK_STRIDE."""
    out = []
    n = walk_frames(speed, stride)
    if "two_cycles" in SABOTAGE:
        n_left = n + 2          # --bite "two_cycles": one walk of the tier on a cycle of its own
    for d in DIRS:
        nd = n_left if "two_cycles" in SABOTAGE and d == "Left" else n
        out.append(state("Walk_%s" % d, "walk", "Walk", nd / float(FPS), loop=True, dir=d, tier="walk",
                         speed=WALK_SHARE * speed, frames=nd))
    for d in DIRS:
        out.append(state("Run_%s" % d, "walk", "Run", 2.0 * math.pi / WALK_RATE, loop=True, dir=d, tier="run"))
    for name, secs in TURN_SECONDS.items():
        if "turn_long" in SABOTAGE and name == "Turn_L90":
            secs += 0.10        # --bite "turn_long": a turn the steering does not hold that long
        out.append(state(name, "pivot" if name.startswith("Pivot") else "turn", "Turn", secs,
                         turn=TURN_DEG[name], tier="run" if name.startswith("Pivot") else "walk"))
    return out


def _boss_moves(key, row, who, folder):
    """A boss's own walking, blocking and plain hits, in his own stance
    (2026-09-28, "full suite motions ik"). Until then he borrowed the street
    men's, struck on the boxer's guard, so his stance changed the moment he
    moved or blocked. His own speed sets his stride. No dashes: only Saud
    dashes in the engine (SaudCharacter), so a boss's would never play."""
    eng = engine_timings()
    out = []

    def state(name, kind, state_, seconds, loop=False, **kw):
        d = dict(boss=key, display=row["DisplayName"], arabic=row["DisplayNameArabic"],
                 move=name, kind=kind, state=state_, su=0.0, ac=0.0, rc=0.0, seconds=seconds,
                 frames=int(round(seconds * FPS)), contact=-1, limb=None, phase_two=False,
                 amp=who["amp"], stance=who["stance"], settle=who["settle"],
                 speed=float(row["MoveSpeed"]), interval=float(row["AttackInterval"]),
                 name="A_%s_%s" % (key, name), loop=loop, folder=folder, guard=GUARD_OF.get(key, "boxer"))
        d.update(kw)
        return d
    out += locomotion(state, float(row["MoveSpeed"]), BOSS_GAIT.get(GUARD_OF.get(key), {}).get("stride"))
    out.append(state("Block", "block", "Block", IDLE_SECONDS, loop=True))
    out.append(state("Hit_Light", "hit", "Hit", eng["hit_light"], weight=eng["hit_light"]))
    out.append(state("Hit_Heavy", "hit", "Hit", eng["hit_heavy"], weight=eng["hit_heavy"]))
    return out


def _hero_clips(key, folder, fighters, attacks):
    """Saud's clips -- his strikes and every state a fight holds him in --
    for a set: his own, or the street men's copy of them on the boxer's
    guard. Both are Saud's row and Saud's size; only the guard differs."""
    clips = []
    row = fighters[SAUD["key"]]
    me = saud_character()
    # His row's strikes, and the finisher. The player's finisher is
    # Special -- there is no Rage row (CLAUDE.md, "Known, not fixed") --
    # and it is his, not a phase two.
    moves = parse_moves(row["Moves"]) + ["Special"]
    if key != SAUD["key"]:
        moves = [m for m in moves if m not in SAUD_ONLY]
    clips += _strike_clips(key, row, me, moves, attacks, False, folder)
    eng = engine_timings()
    speed = float(row["MoveSpeed"])

    def state(name, kind, state_, seconds, loop=False, **kw):
        d = dict(boss=key, display=row["DisplayName"] if key == SAUD["key"] else "Street men",
                 arabic=row["DisplayNameArabic"] if key == SAUD["key"] else "",
                 move=name, kind=kind, state=state_, su=0.0, ac=0.0, rc=0.0, seconds=seconds,
                 frames=int(round(seconds * FPS)), contact=-1, limb=None, phase_two=False,
                 amp=me["amp"], stance=me["stance"], settle=me["settle"], speed=speed,
                 interval=float(row["AttackInterval"]), name="A_%s_%s" % (key, name),
                 loop=loop, folder=folder, guard=GUARD_OF.get(key, "boxer"))
        d.update(kw)
        return d
    clips += locomotion(state, speed)
    for d in DASH_DIRS:
        clips.append(state("Dash_%s" % d, "dash", "Dash", eng["dash"], dir=d))
    clips.append(state("Block", "block", "Block", IDLE_SECONDS, loop=True))
    clips.append(state("Hit_Light", "hit", "Hit", eng["hit_light"], weight=eng["hit_light"]))
    clips.append(state("Hit_Heavy", "hit", "Hit", eng["hit_heavy"], weight=eng["hit_heavy"]))
    clips.append(state("Down", "down", "Down", eng["down"]))
    clips.append(state("GetUp", "getup", "Idle", eng["getup"]))
    return clips


def check(clips):
    """The things that would be wrong and that a render would not tell you.
    Each of these has been made to fail by breaking what it guards."""
    attacks = {r["Name"]: r for r in read_csv("DT_Attacks.csv")}
    fighters = {r["Name"]: r for r in read_csv("DT_Fighters.csv")}
    bosses = any(c["boss"] in BOSSES for c in clips)
    heroes = [k for k in (SAUD["key"], STREET["key"]) if any(c["boss"] == k for c in clips)]

    # 1. every boss in the table that is a boss has clips here
    table_bosses = {r["Name"] for r in fighters.values() if r["bIsBoss"] == "true"}
    assert table_bosses == set(BOSSES), (
        "DT_Fighters marks %s as bosses; this builds %s" % (sorted(table_bosses), sorted(BOSSES)))

    # 2. every move a boss throws has a clip, and nothing else does
    for key in (BOSSES if bosses else ()):
        want = set(parse_moves(fighters[key]["Moves"]))
        if key in PHASE_TWO:
            want.add("Special")
        got = {c["move"] for c in clips if c["boss"] == key and c["kind"] == "strike"}
        assert want == got, "%s throws %s but has clips for %s" % (key, sorted(want), sorted(got))

    # 3. a clip is exactly as long as the attack table says, to within a frame
    for c in clips:
        if c["kind"] != "strike":
            continue
        a = attacks[c["move"]]
        want = float(a["Startup"]) + float(a["Active"]) + float(a["Recovery"])
        assert abs(c["seconds"] - want) < 1e-9, "%s is %.3fs against the table's %.3f" % (c["name"], c["seconds"], want)
        assert abs(c["frames"] / float(FPS) - want) <= 1.0 / FPS, (
            "%s rounds to %d frames, which is %.3fs off %.3f" % (c["name"], c["frames"], c["frames"] / float(FPS), want))

    # 4. the contact frame is inside the clip and is where startup ends
    for c in clips:
        if c["contact"] < 0:
            continue
        assert 0 <= c["contact"] < c["frames"], "%s contacts at frame %d of %d" % (c["name"], c["contact"], c["frames"])
        assert abs(c["contact"] / float(FPS) - c["su"]) <= 1.0 / FPS, (
            "%s contacts at %.3fs, startup ends at %.3f" % (c["name"], c["contact"] / float(FPS), c["su"]))

    # 5. the canon: ZAYOS only ever punches. If a leg clip ever appears for
    #    him, either the roster changed or somebody stopped reading.
    for c in clips:
        if c["boss"] == "Zayos":
            assert c["limb"] in (None, "lead_arm", "rear_arm"), (
                "ZAYOS has a %s clip (%s), and the canon says he only ever punches" % (c["limb"], c["name"]))

    # 6. Phase two is whoever the BROWSER enrages, read off the browser --
    #    not off PHASE_TWO above, which is a copy and which a check that
    #    compares the plan to it can never catch being wrong. The line is
    #    `var isBoss = (e.kind === 'boss' || e.kind === 'saqr');`
    assert set(PHASE_TWO) == browser_phase_two(), (
        "the browser enrages %s; PHASE_TWO says %s" % (sorted(browser_phase_two()), sorted(PHASE_TWO)))
    got2 = {c["boss"] for c in clips if c["phase_two"]}
    assert got2 == (set(PHASE_TWO) if bosses else set()), "phase two clips for %s, expected %s" % (sorted(got2), sorted(PHASE_TWO))

    # 6b. each man's clips are struck from his own stance, the same one the
    #     renders and the souq scene pose him in
    import build_saud as L
    for c in clips:
        want = L.STANCE_OF.get(c["boss"].lower(), "boxer")
        assert c["guard"] == want, "%s is on the %s guard; build_saud stands him on the %s" % (c["name"], c["guard"], want)

    # 7. no two clips share a name
    names = [c["name"] for c in clips]
    assert len(names) == len(set(names)), "duplicate clip names: %s" % sorted(
        n for n in set(names) if names.count(n) > 1)

    for hero in heroes:
        mine = [c for c in clips if c["boss"] == hero]
        # 11. Saud stands in the MMA guard and nobody else does
        want_guard = "mma" if hero == SAUD["key"] else "boxer"
        assert all(c["guard"] == want_guard for c in mine), "%s's clips are not all on the %s guard" % (hero, want_guard)
        # 8. every strike his row lists, and the finisher, and no other
        want = set(parse_moves(fighters[SAUD["key"]]["Moves"])) | {"Special"}
        if hero != SAUD["key"]:
            want -= set(SAUD_ONLY)
        got = {c["move"] for c in mine if c["kind"] == "strike"}
        assert want == got, "%s throws %s but has strike clips for %s" % (hero, sorted(want), sorted(got))
        # 9. every state the engine puts him in has its clip, as long as the
        #    engine holds him there, to within a frame -- read off the C++
        eng = engine_timings()
        need = {"Hit_Light": eng["hit_light"], "Hit_Heavy": eng["hit_heavy"],
                "Down": eng["down"], "GetUp": eng["getup"]}
        need.update({"Dash_%s" % d: eng["dash"] for d in DASH_DIRS})
        for name, secs in need.items():
            c = next((c for c in mine if c["move"] == name), None)
            assert c, "%s has no %s clip" % (hero, name)
            assert abs(c["frames"] / float(FPS) - secs) <= 1.0 / FPS, (
                "%s is %d frames; the engine holds that state %.2fs" % (c["name"], c["frames"], secs))
        # 10. his locomotion (check_locomotion)
        check_locomotion(clips, hero, float(fighters[SAUD["key"]]["MoveSpeed"]))
    # 12b. each boss walks, blocks and reels in his own stance, as long as
    #      the engine holds him there
    eng = engine_timings()
    for key in (BOSSES if bosses else ()):
        need = dict(Block=IDLE_SECONDS, Hit_Light=eng["hit_light"], Hit_Heavy=eng["hit_heavy"])
        for name, secs in need.items():
            c = next((c for c in clips if c["boss"] == key and c["move"] == name), None)
            assert c, "%s has no %s of his own" % (key, name)
            assert abs(c["frames"] / float(FPS) - secs) <= 1.0 / FPS, "%s is not %.2fs" % (c["name"], secs)
            assert c["guard"] == GUARD_OF[key], "%s is not on his own guard" % c["name"]
        check_locomotion(clips, key, float(fighters[key]["MoveSpeed"]))
    # 13. the turns' lengths and the walk's share are the game's own
    #     (SaudSteer.h), when the header is there to read
    steer = steer_constants()
    if steer is not None:
        for name, secs in TURN_SECONDS.items():
            assert steer[name] is not None and abs(steer[name] - secs) < 1e-6, (
                "SaudSteer.h holds %s for %ss; this authors it at %.2f" % (name, steer[name], secs))
        assert steer["WalkShare"] is not None and abs(steer["WalkShare"] - WALK_SHARE) < 1e-6, (
            "SaudSteer.h's WalkShare is %s; this strikes the walk tier at %.2f" % (steer["WalkShare"], WALK_SHARE))
    # 12. the hits (motion_hits.check)
    H.check(clips)
    # 14. the defence (motion_guard.check)
    G.check(clips)
    return True


def check_locomotion(clips, key, speed):
    """#10 (2026-10-04): set `key`'s locomotion -- both tiers eight ways, each
    a loop on his own guard, the run tier on the browser's 2*pi/11 s cycle at
    his full speed, the walk tier at WALK_SHARE of it on its own cycle, every
    loop of a tier on ONE cycle (so a change of heading can match phase:
    --bite "two_cycles"); the three turns and the pivot as long as the game
    holds them (TURN_SECONDS), to a frame (--bite "turn_long")."""
    mine = {c["move"]: c for c in clips if c["boss"] == key}
    for tier, state in (("walk", "Walk"), ("run", "Run")):
        loops = []
        for d in DIRS:
            c = mine.get("%s_%s" % (state, d))
            assert c, "%s has no %s_%s" % (key, state, d)
            assert c.get("loop") and c["kind"] == "walk" and c.get("tier") == tier, "%s is not a %s-tier loop" % (c["name"], tier)
            assert c["guard"] == GUARD_OF.get(key, "boxer"), "%s is not on his own guard" % c["name"]
            loops.append(c)
        cycles = sorted({c["frames"] for c in loops})
        assert len(cycles) == 1, "the %s tier of %s is on %d cycles (%s), not one: %s" % (
            tier, key, len(cycles), "/".join("%d" % n for n in cycles),
            ", ".join("%s %d" % (c["name"], c["frames"]) for c in loops if c["frames"] != loops[0]["frames"]))
        for c in loops:
            if tier == "run":
                assert abs(c["frames"] / float(FPS) - 2 * math.pi / WALK_RATE) <= 1.0 / FPS, (
                    "%s is not the browser's cycle" % c["name"])
                assert abs(c["speed"] - speed) < 1e-6, "%s is struck at %.0f cm/s, not his %.0f" % (c["name"], c["speed"], speed)
            else:
                want = walk_frames(speed, gait_of(c).get("stride"))
                assert c["frames"] == want, "%s is %d frames; the walk tier's cycle is %d" % (
                    c["name"], c["frames"], want)
                assert abs(c["speed"] - WALK_SHARE * speed) < 1e-6, "%s is struck at %.0f cm/s, not %.2f of his %.0f" % (
                    c["name"], c["speed"], WALK_SHARE, speed)
    for name, secs in TURN_SECONDS.items():
        c = mine.get(name)
        assert c, "%s has no %s" % (key, name)
        assert not c.get("loop") and c["kind"] in ("turn", "pivot"), "%s is not a one-shot turn" % c["name"]
        assert abs(c["frames"] / float(FPS) - secs) <= 0.5 / FPS + 1e-9, (
            "%s is %d frames (%.3f s); the game holds the turn %.2f s (TURN_SECONDS)" % (
                c["name"], c["frames"], c["frames"] / float(FPS), secs))


def describe(clips):
    print("MOTION -- %d clips on the shared 62-bone skeleton, posed through the IK rig\n" % len(clips))
    people = [(k, m["canon"], character(m["kind"])) for k, m in BOSSES.items()] + \
             [(SAUD["key"], SAUD["canon"], saud_character()),
              (STREET["key"], STREET["canon"], saud_character())]
    for key, canon, who in people:
        mine = [c for c in clips if c["boss"] == key]
        if not mine:
            continue
        d = mine[0]
        print("%s / %s  %s" % (d["display"], d["arabic"], "(phase two: special)" if key in PHASE_TWO else ""))
        print("   %s" % canon)
        print("   sc %.2f build %.2f -> amplitude x%.2f  stance x%.2f   speed %.0f  interval %.2fs" % (
            who["sc"], who["build"], who["amp"], who["stance"], d["speed"], d["interval"]))
        for c in mine:
            if c["kind"] == "strike":
                print("      %-20s %5.2fs %3d frames  contact on %2d  (%.2f/%.2f/%.2f)  %s" % (
                    c["name"], c["seconds"], c["frames"], c["contact"], c["su"], c["ac"], c["rc"], c["limb"]))
            else:
                extra = ""
                if c["kind"] == "walk":
                    extra = "  %s %.0f cm/s" % (c["dir"], c["speed"])
                elif c["kind"] in ("turn", "pivot"):
                    extra = "  %+.0f deg" % c["turn"]
                print("      %-20s %5.2fs %3d frames  %s%s%s" % (
                    c["name"], c["seconds"], c["frames"], c["state"], "  loop" if c.get("loop") else "", extra))
        print()
    total = sum(c["frames"] for c in clips)
    print("%d frames at %d fps -- %.1f seconds of motion" % (total, FPS, total / float(FPS)))


# ================================================================== the build
def ease(t):
    """The browser's own ease, index.html:111 -- easeInOutQuad, verbatim:

        t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2

    Not smoothstep, which the first version of this used and which is a
    different curve: they part company by three points of travel at the
    quarters. The strike ramps in over startup on this, holds flat through
    the active window and falls back over recovery, and copying it exactly
    is the reason a clip lands where the hitbox does."""
    t = max(0.0, min(1.0, t))
    return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def blend_k(t, su, ac, rc):
    """index.html:1495-1500, verbatim in shape."""
    if t < su:
        return ease(t / su) if su > 0 else 1.0
    if t < su + ac:
        return 1.0
    return 1.0 - ease(min(1.0, max(0.0, (t - su - ac) / rc))) if rc > 0 else 0.0


# ------------------------------------------------ how a strike is thrown
# 2026-12-22 ("make fighting hits and super hits full highest quality").
# Until then a strike was ONE number: blend_k() took the guard to the
# strike's shape and back, and the feet, the hips, the chest, the lean and
# the fist all moved on it together -- measured on Saud's clips, the hips,
# the chest and the fist were half way to contact within 0.1 frame of each
# other, nothing turned away first, the kick made 3 % of its travel in its
# last frame (the ease's own slow end) and nothing went past contact.
#
# The timing and the contact pose are still the browser's: every channel is
# 0 at the start, 1 at the contact frame and 0 at the end, so the frame the
# hitbox opens on is the frame the old clips had. What is new is between:
#
#   hips    the legs' aims and the pelvis's twist -- first
#   chest   the spine's aims, twist and lean, the hand that covers -- next
#   limb    the fist or the foot -- last, on a curve that is still
#           accelerating when it arrives (the snap)
#
# each wound the other way first by the strike's own share (FEEL's wind;
# the hips go back and down with it), the body carried a little PAST its
# contact while the strike is active and into the recovery (drive; an arc
# -- a hook, a kick -- carries its limb on too, `through`; a straight punch
# stays on the chin), and the limb home before the body is.
#
# A startup is 2-5 frames at 30 a second, so the wind-up is sized by it: a
# jab has none, and the finisher's is the deepest. FEEL's numbers are this
# build's judgement, not the browser's.
# Bigger since 2026-12-31 ("improve hits"): more wind-up and load, more of
# the body through the blow and an arc carried further on. The startup, the
# contact frame and the length of every strike are as they were.
#           wind   drive  through  sink(m)  back(m)
FEEL = {
    "Jab":     (0.00, 0.09, 0.00, 0.000, 0.000),
    "Cross":   (0.30, 0.18, 0.00, 0.018, 0.032),
    "Hook":    (0.40, 0.24, 0.22, 0.026, 0.042),
    "Kick":    (0.38, 0.20, 0.18, 0.036, 0.020),
    "Knee":    (0.30, 0.14, 0.10, 0.038, 0.020),
    "Special": (0.46, 0.14, 0.00, 0.085, 0.000),
    "Uppercut": (0.28, 0.16, 0.18, 0.055, 0.010, (0.0, 0.55, 1.4)),   # down to the ribs and up
    "Elbow":    (0.30, 0.22, 0.20, 0.022, 0.028, (0.0, 0.5, 1.0)),    # round, level
}
# the limb's curve into contact, u ** WHIP: a fist's is sharper than a leg's
# (at 1.8 a round kick's foot made 81 cm in its last frame, 24 m/s)
WHIP = {"lead_arm": 2.3, "rear_arm": 2.3, "rear_leg": 1.6}
# the finisher's turn: this far the other way first, then round
SPIN_WIND = math.radians(26.0)
SPIN_SLOW = 2.2         # how hard the turn slows after its contact (1 is linear)
HIPS_CHAIN = ("thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r", "twist:pelvis")
LIMB_BONES = {"lead_arm": ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "palm_l"),
              "rear_arm": ("clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "palm_r"),
              "rear_leg": ("thigh_r", "calf_r", "foot_r")}
TWIST_CHANNEL = {"pelvis": (1.0, 0.0), "spine_01": (0.5, 0.5)}      # (hips, chest) shares; the rest are the chest's


def _wind_until(tc):
    """The share of the startup the wind-up takes: its peak on the first
    frame after the guard, whatever the startup's length."""
    n = max(1.0, tc * FPS)
    return min(0.60, 1.8 / n)


def feel_of(shape, move):
    """FEEL's row for a strike, or the shape's own."""
    return shape.get("feel") or FEEL.get(move, (0.0, 0.0, 0.0, 0.0, 0.0))


def strike_curves(t, su, ac, rc, tc, move, feel=None):
    """Where each part of the body is at t seconds into a strike: a dict of
    hips, chest and limb (0 the guard, 1 the contact pose; under 0 wound
    back, over 1 carried through) and load (0-1, the wind-up alone, for the
    hips' sink and shift). `tc` is the contact FRAME's time -- the frame
    DT_Attacks' startup rounds to -- and on it every channel is exactly
    what blend_k was there (1, or 0.989-0.995 where the frame falls a hair
    before the startup ends): the contact pose is the old clips' to the
    bone, so every pair still lands where it did.

    --bite: "no_sequence" (all three on the limb's curve), "no_windup",
    "slow_snap" (the limb on the old ease), "let_go" (a punch falls off the
    chin while it is active), "no_drive", "slow_hand" (the limb comes home
    with the hips), and "one_curve": blend_k for everything, the clips as
    they were before 2026-12-22."""
    if "one_curve" in SABOTAGE:
        k = blend_k(t, su, ac, rc)
        return dict(hips=k, chest=k, limb=k, load=0.0)
    feel = feel or FEEL.get(move, (0.0, 0.0, 0.0, 0.0, 0.0))
    wind, drive, through = feel[:3]
    if "no_windup" in SABOTAGE:
        wind = 0.0
    if "no_drive" in SABOTAGE:
        drive = through = 0.0
    end = max(tc, su + ac)
    arrive = blend_k(tc, su, ac, rc)
    if t < tc:
        out = _startup_curves(t / tc, tc, wind, move, feel[5] if len(feel) > 5 else None)
        return {n: (v * arrive if n != "load" else v) for n, v in out.items()}
    if t < end:
        w = (t - tc) / (end - tc)
        push = math.sin(0.5 * math.pi * w)
        limb = arrive + (1.0 + through - arrive) * push
        if "let_go" in SABOTAGE:
            limb = arrive * (1.0 - 0.5 * w)
        body = arrive + (1.0 + drive - arrive) * push
        return dict(hips=body, chest=body, limb=limb, load=0.0)
    v = min(1.0, max(0.0, (t - end) / rc)) if rc > 0 else 1.0
    back = 0.72 if "slow_hand" not in SABOTAGE else 1.0
    return dict(hips=(1.0 + drive) * (1.0 - ease(v)),
                chest=(1.0 + drive) * (1.0 - ease((v - 0.08) / 0.92)),
                limb=(1.0 + through) * (1.0 - ease(v / back)), load=0.0)


def _startup_curves(u, tc, wind, move, path=None):
    """strike_curves' startup, u from 0 at the guard to 1 at the contact
    frame. `path` (a chambered kick's, ROUND_KICK): the share it leaves the
    floor at, the share it is chambered at (half way, 0.5) and the power it
    goes on from there with."""
    uw = _wind_until(tc) if wind else 0.0
    load = math.sin(math.pi * u / uw) if (uw and u < uw) else 0.0
    h0 = 0.5 * uw                       # the hips start for the target as the wind-up peaks
    l0 = h0 + 0.15
    limb = max(0.0, (u - l0) / (1.0 - l0)) ** WHIP.get(MOVES.get(move, (0, 0, 0, 0, None))[4], 1.8)
    if path:
        leave, fold, whip = path
        limb = 0.0 if u <= leave else 0.5 * (u - leave) / (fold - leave) if u < fold else \
            0.5 + 0.5 * ((u - fold) / (1.0 - fold)) ** whip
    if "slow_snap" in SABOTAGE:
        limb = ease(u)
    if "no_sequence" in SABOTAGE:
        return dict(hips=limb - wind * load, chest=limb - wind * load, limb=limb, load=load)
    hips = ease((u - h0) / (0.82 - h0)) - wind * load
    # the chest is still turning when the blow lands (half the ease,
    # half a curve that arrives at speed): on the ease alone the last
    # frame before contact was its slowest
    pc = max(0.0, min(1.0, (u - h0 - 0.10) / (1.0 - h0 - 0.10)))
    chest = 0.5 * ease(pc) + 0.5 * pc * pc - 0.7 * wind * load
    return dict(hips=hips, chest=chest, limb=limb, load=load)


def channel_aims(base, strike, cv, limb, stance):
    """aims_at(), a channel at a time: the striking limb's bones on cv's
    limb, the legs and the stance's blade on its hips, the rest on its
    chest."""
    # the wind-up is the twist, the lean and the hips' load, never a shape
    # run backwards: a kick's support leg aimed at -0.26 of the way to its
    # kicking pose bent 10 cm deeper and put the other foot under the floor
    a_h = aims_at(base, strike, max(0.0, cv["hips"]), stance)
    a_c = aims_at(base, strike, max(0.0, cv["chest"]), stance)
    k = max(0.0, cv["limb"])
    via = strike.get("via") if "no_chamber" not in SABOTAGE else None
    if via and k < 0.5:
        a_l = aims_at(base, via, 2.0 * k, stance)                    # up to the chamber
    elif via:
        a_l = aims_at(dict(base, **via), strike, 2.0 * k - 1.0, stance)     # and round from it
    else:
        a_l = aims_at(base, strike, k, stance)
    mine = LIMB_BONES.get(limb, ())
    out = {n: (a_l if n in mine else a_h if n in HIPS_CHAIN else a_c)[n] for n in base}
    sw = strike.get("swing")
    if sw:
        # an arm that has to go round him to get where it is going ("swing":
        # the round kick's free arm, out past his side and then back --
        # straight there it went through his own chest)
        c = max(0.0, cv["chest"])
        a_s = (aims_at(base, sw, 2.0 * c, stance) if c < 0.5
               else aims_at(dict(base, **sw), strike, 2.0 * c - 1.0, stance))
        out.update({n: a_s[n] for n in sw if n in out})
    if strike.get("carried") and strike.get("turn"):
        # what rides the chest rides it by the turn this strike gives it
        a = sum(channel_twist(strike["turn"], cv).values())
        for n in strike["carried"]:
            if n in out:
                out[n] = _turned(out[n], a)
    return out


def channel_twist(twist, cv):
    out = {}
    for nm, amt in twist.items():
        if isinstance(amt, tuple):          # its own share of each: (with the hips, with the chest)
            out[nm] = amt[0] * cv["hips"] + amt[1] * cv["chest"]
            continue
        wh, wc = TWIST_CHANNEL.get(nm, (0.0, 1.0))
        out[nm] = amt * (wh * cv["hips"] + wc * cv["chest"])
    return out


# The bones a tipped pelvis must not carry off their aims: both legs (the
# kick's height is the leg's, not the lean's) and the head.
TILT_KEEPS = ("thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r", "neck_01", "head")


def tip_over(au, shape, cv, aims):
    """A round kick's body over its standing leg: the pelvis and all above it
    tipped by the shape's "tilt" as far as the hips and the chest have come
    round, then the legs and the head put back on their aims."""
    if not shape.get("tilt") or "upright_kick" in SABOTAGE:
        return
    import rig_full_ik as CR
    from mathutils import Vector
    deg, way = shape["tilt"]
    w = 0.5 * max(0.0, cv["hips"]) + 0.5 * max(0.0, cv["chest"])
    if w < 1e-6:
        return
    au.tilt_hips(math.radians(deg) * w, Vector((0.0, 0.0, 1.0)).cross(Vector((way[0], way[1], 0.0))).normalized())
    CR._aim(au.rig, {n: aims[n] for n in TILT_KEEPS if n in aims})


def facing(pb, name):
    """Which way a bone of the frame being authored faces, radians from the
    man (-Y), + toward his left."""
    from mathutils import Vector
    b = pb[name]
    f = b.matrix.to_3x3() @ (b.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0)))
    return math.atan2(f.x, -f.y)


COVER_AHEAD = 15.0      # degrees the covering fist follows a face that has turned further left than the chest


def cheek(au, fk):
    """The head's frame the covering fist is placed in. When a spin brings
    the face round ahead of the shoulders the fist stays in front of the
    chest: at the far cheek, the arm would wrap round his own face."""
    from mathutils import Matrix
    a = facing(au.pb, "head") - facing(au.pb, "spine_03")
    a = (a + math.pi) % (2.0 * math.pi) - math.pi - math.radians(COVER_AHEAD)
    if a <= 0.0:
        return fk["head_m"]
    at = fk["head"]
    return Matrix.Translation(at) @ Matrix.Rotation(-a, 4, "Z") @ Matrix.Translation(-at) @ fk["head_m"]


SPIN_LOOK = (80.0, 250.0, 38.0)     # degrees of the turn he leaves the man at, is ahead of the body by, and how far ahead


def spin_look(turn):
    """The finisher's head: how far it is turned from the body's own turn,
    radians, + toward his left. It stays on the man until the turn is past
    what a neck gives, comes round ahead of the body, and is back on the man
    while the body is still arriving."""
    if "no_spotting" in SABOTAGE:
        return 0.0
    a = math.degrees(turn)
    off, on, ahead = SPIN_LOOK
    if a <= off:
        return -turn
    if a < on:
        w = (a - off) / (on - off)
        return math.radians(-off + (ahead + off) * w * w * (3.0 - 2.0 * w))
    return math.radians(min(ahead, max(0.0, 360.0 - a)))


def spin_angle(c, t):
    """How far a spinning strike has turned at t seconds. The browser's one
    turn over the clip, and at the contact frame exactly where the browser's
    linear turn has it -- but wound the other way first (SPIN_WIND), fastest
    into the contact, and slowing after it to the whole turn, landed.
    --bite "spin_linear": the turn linear, as before 2026-12-22;
    "spin_none": no turn at all."""
    turns = MOVES.get(c["move"], (0, 0, 0, 0.0, None))[3]
    if not turns or "spin_none" in SABOTAGE:
        return 0.0
    T = c["seconds"]
    whole = turns * 2.0 * math.pi
    if "spin_linear" in SABOTAGE or "one_curve" in SABOTAGE or c.get("contact", -1) <= 0:
        return whole * (t / T)
    tc = c["contact"] / float(FPS)
    at_contact = whole * tc / T
    if t < tc:
        u, uw = t / tc, _wind_until(tc)
        if u < uw:
            return -SPIN_WIND * math.sin(math.pi * u / uw) * (0.0 if "no_windup" in SABOTAGE else 1.0)
        return at_contact * ((u - uw) / (1.0 - uw)) ** 2
    w = min(1.0, (t - tc) / (T - tc))
    return at_contact + (whole - at_contact) * (1.0 - (1.0 - w) ** SPIN_SLOW)


def slerp_aim(a, b, k):
    """Between two directions, along the sphere. A straight lerp would drag
    the limb through the middle and slow it at the ends -- visible on a hook,
    which travels 100 degrees."""
    import mathutils
    va = mathutils.Vector(a).normalized()
    vb = mathutils.Vector(b).normalized()
    d = max(-1.0, min(1.0, va.dot(vb)))
    if d > 0.9995:
        return tuple((va + (vb - va) * k).normalized())
    ang = math.acos(d)
    s = math.sin(ang)
    return tuple((va * (math.sin((1 - k) * ang) / s) + vb * (math.sin(k * ang) / s)).normalized())


# ================================================================ authoring
# Every clip is posed through the control rig by motion_ik.Author; see that
# file for why and for what it measured on the FK clips this replaced.
SIDES = ("l", "r")
# The straight punches: the fist travels a line from the guard to where the
# FK shape would have put it. Posed in FK it swung on an arc about the
# shoulder, and a jab that arcs is a slap. The hook keeps its arc; it is one.
LINE = ("Jab", "Cross")
# The hand that covers while the other one throws, where the body turns into
# the blow: it turns with the chest rather than holding its world aim. The
# jab has almost no turn in it and keeps its rear hand as it is.
COVER = {"Cross": "l", "Hook": "l", "Uppercut": "r", "Elbow": "l"}
# --bite only: each entry breaks one mechanism a motion check guards
SABOTAGE = set()
# Where a punch lands (2026-09-27, "motions with hits"): the tip of the fist
# at contact, across his own frame -- the jab and the cross on the line to
# the man in front of him, the hook 5 cm to its right, on the point of that
# man's left jaw -- at the chin of a man in the same guard, 10 cm under the
# head joint (which is at the eye line on this skeleton: 1.672 at rest, the
# chin 1.572). Measured before, the jab landed 23 cm to his left and the
# cross 24 to his right, 7-15 cm under the chin: two punches that never met.
LAND_X = {"Jab": 0.0, "Cross": 0.0, "Hook": -0.05, "Uppercut": 0.0}
CHIN_UNDER_HEAD = 0.10
# ...and at WHOSE chin (2026-09-28). A punch used to land at the height of
# the thrower's own chin, "a man in the same guard" -- true of nobody: every
# pair (motion_hits.PAIRS) has Saud on one side, and the men stand in five
# different guards. Saud's head came down 2.1 cm with his stance of that day
# and the pairs' 8 cm chin mark failed about twenty times (a street man's
# jab 9 cm over Saud's chin). A set's jab, cross and hook now land on the
# chin of the men it is paired with, their grounded guard heads less
# CHIN_UNDER_HEAD, averaged when there are several (Saud's four opponents);
# a set with no pairs lands on its own. Captured once per build by
# author_all (capture_chins); `CHIN_OF` is each set's own.
VICTIM_CHIN, CHIN_OF = {}, {}
# ...and, for a set whose guard stands on its sole corners rather than its
# ball joints (Saud, 2026-09-30), the chin the ball grounding gave it: the
# summary says how far the chin rose, because every set whose punches land
# on it moved with it (verify's summary; 2.3 mm on Saud, 5 Street and 14
# boss punch clips 2.2-2.4 mm off Content -- physically right, not hidden)
CHIN_ON_BALL = {}
MOTION_SETS = ("Saud", "Street", "Boss", "Saqr", "Zayos")
CHIN_TOL = 0.015      # the fist's tip at contact, off the chin it is thrown at


def set_stance(key):
    """The stance factor a set's clips are struck at (plan's c["stance"])."""
    return (saud_character() if key in (SAUD["key"], STREET["key"]) else character(BOSSES[key]["kind"]))["stance"]


def capture_chins(au, S):
    """Each set's own chin, from its guard grounded as its clips ground it,
    and the chin each set's punches land on."""
    VICTIM_CHIN.clear(); CHIN_OF.clear(); CHIN_ON_BALL.clear()
    for key in MOTION_SETS:
        # the glove has no chin: Saud's punches are still struck at the chin
        # AL-SAQR had standing as a man (the in-game marks put them on the leather)
        stance = GUARD_OF.get(key, "boxer")
        guard, _ = S["kickboxer" if stance == "glove" else stance]["Guard"]
        g = au.capture_guard(aims_at(guard, guard, 0.0, set_stance(key)))
        CHIN_OF[key] = g["head"].z + g["dz"] - CHIN_UNDER_HEAD
        if g.get("soles") == "level":
            floor = au.pb["ball_l"].bone.head_local.z
            CHIN_ON_BALL[key] = g["head"].z + (floor - min(g["fk"]["ball_l"].z, g["fk"]["ball_r"].z)) - CHIN_UNDER_HEAD
    for key in MOTION_SETS:
        them = [v for a, v in H.PAIRS if a == key]
        VICTIM_CHIN[key] = sum(CHIN_OF[v] for v in them) / len(them) if them else CHIN_OF[key]


def landing(au, g, move, fk, s, key=None):
    """How far the fist must go, at its contact pose `fk`, for its tip to
    land where LAND_X and the chin say -- the chin of the men set `key` is
    thrown at (VICTIM_CHIN), or the thrower's own without one."""
    from mathutils import Vector
    m = fk["hand_" + s]
    tip = m @ Vector((0.0, au.pb["hand_" + s].length, 0.0))
    chin = VICTIM_CHIN.get(key) if "own_chin" not in SABOTAGE else None
    if chin is None:
        # --bite "own_chin": the thrower's own chin, as before 2026-09-28
        chin = g["head"].z + g["dz"] - CHIN_UNDER_HEAD
    want = Vector((LAND_X[move], tip.y, chin))
    d = want - tip
    # ...with the elbow as bent as the strike's own: moved across and up,
    # at its own depth the arm would lock straight (0.598 m of 0.599 on the
    # street man's cross), so the fist comes back along the line until the
    # shoulder is as far from the wrist as the strike put it
    sh, wr = fk["sh_" + s], m.translation
    reach = (wr - sh).length
    w2 = wr + d
    rest = reach * reach - (w2.x - sh.x) ** 2 - (w2.z - sh.z) ** 2
    if (w2 - sh).length > reach and rest > 0.0:
        d.y += (sh.y - math.sqrt(rest)) - w2.y
    return d


def aims_at(guard, strike, k, stance):
    """The guard blended toward a strike by k along the sphere, with the
    fighter's own stance width on the legs -- as the FK build always did."""
    import mathutils
    aims = {}
    for name, g in guard.items():
        s = strike.get(name, g)
        if name.startswith("twist:"):        # a stance's blade: a scalar
            aims[name] = g + (s - g) * k
            continue
        aims[name] = slerp_aim(g, s, k) if s != g else g
    if stance != 1.0:
        for side in ("_l", "_r"):
            for base in ("thigh", "calf"):
                nm = base + side
                if nm in aims:
                    v = mathutils.Vector(aims[nm]); v.x *= stance
                    aims[nm] = tuple(v.normalized())
    return aims


def bump(u, a, m, b):
    """0 outside [a, b], up to 1 at m and back down, on the browser's ease."""
    if u <= a or u >= b:
        return 0.0
    return ease((u - a) / (m - a)) if u < m else 1.0 - ease((u - m) / (b - m))


def strike_frame(au, g, aims, lean, twist, planted, lift=(0.0, 0.0, 0.0), hand_at=None, spin=None, carry=(),
                 over=None, look=0.0, wrist=None):
    """One frame of a strike: the FK shape, grounded as the FK build
    grounded it (the lowest planted foot on the guard's floor), then the
    legs handed to the rig -- planted feet exactly where the guard stands
    them, turned on the ball and rolled onto it as far as the FK shape
    turned and rolled them -- the hips lowered only if a planted leg cannot
    reach, and the arms handed over last, from the settled torso. `over` =
    (shape, cv) tips a round kick's body over its standing leg (tip_over);
    `look` turns the head on the neck, + toward his left. `wrist` = {side:
    0..1}, how far that hand is brought into line with its forearm."""
    import motion_ik as M
    from mathutils import Vector, Quaternion
    au.begin()
    au.fk_body(aims, lean=lean, twist=twist, carry=carry)
    if over:
        tip_over(au, over[0], over[1], aims)
    if look:
        for nm, share in (("neck_01", 0.40), ("head", 0.60)):
            au.pb[nm].rotation_quaternion = au.pb[nm].rotation_quaternion @ Quaternion((0, 1, 0), look * share)
        M.upd()
    fk = au.read()
    dz = g["ground"] - min(fk["ball_" + s].z for s in planted)
    au.move_hips((lift[0], lift[1], dz + lift[2]))
    fk = au.read()
    if len(planted) == 1 and "plant" not in SABOTAGE:
        # One foot on the floor: the weight goes over it. The FK shape put
        # the support foot where the support leg's aims left it -- 34 cm
        # back under the hips at the full extent of a round kick -- and the
        # FK build let it skate there. The foot is planted now, so the body
        # moves instead, by exactly that much: onto the lead leg, which is
        # what a rear-leg kick does with a man's weight.
        s = planted[0]
        move = g["ball_" + s] - fk["ball_" + s]
        au.move_hips((move.x, move.y, 0.0))
        fk = au.read()
    rolls = {}
    for s in SIDES:
        # A planted knee bends forward, the only way a knee bends -- its
        # pole out in front, as build_saud's own planted stances put it
        # (planted_pole). Read off the FK bend instead, the guard's rear
        # knee was 11 cm BEHIND the line from hip to ankle: 29 degrees of a
        # knee bent the wrong way, in every frame of every FK clip, and 9
        # more on the kick's support leg. A striking leg keeps its FK
        # chamber.
        if s in planted:
            # a round kick's support foot turns right out, and its knee goes
            # with its toes (knee_track_pole), not out in front of him
            out = abs(M.foot_turn(fk["foot_" + s], g["fk"]["foot_" + s])[0]) if over else 0.0
            pole = planted_pole(s, fk, g, track=min(1.0, out / math.radians(25.0)))
        else:
            pole = M.pole_from(fk["hip_" + s], fk["kn_" + s], fk["an_" + s], Vector((0.0, -1.0, 0.0)))
        if s in planted and "plant" not in SABOTAGE:
            yaw, roll = M.foot_turn(fk["foot_" + s], g["fk"]["foot_" + s])
            au.leg(s, au.planted(s, yaw, g), pole, roll)
            rolls[s] = roll
        else:
            m = fk["foot_" + s]
            under = g["ball_" + s].z - fk["ball_" + s].z
            if under > 0.0 and "plant" not in SABOTAGE:
                # a foot that is not planted is still not under the floor:
                # as the hips load down before a spin, the leg bends
                from mathutils import Matrix
                m = Matrix.Translation((0.0, 0.0, under)) @ m
            au.leg(s, m, pole)
            rolls[s] = 0.0
    drop = au.settle(list(planted))
    fk = au.read()
    for s in SIDES:
        m = fk["hand_" + s].copy()
        if hand_at and s in hand_at:
            m.translation = hand_at[s](fk) if callable(hand_at[s]) else hand_at[s]
        pole = M.pole_from(fk["sh_" + s], fk["el_" + s], fk["wr_" + s], Vector((0.0, 1.0, 0.0)))
        au.arm(s, m, pole)
        if wrist and wrist.get(s, 0.0) > 0.0 and "limp" not in SABOTAGE:
            # a fist put somewhere by hand keeps the turn the FK shape gave
            # it, whatever the forearm then does: 43 to 57 degrees of bent
            # wrist on the round kick's covering hand, which is a hand laid
            # on a cheek. Swung onto the forearm's line instead.
            from mathutils import Matrix
            M.upd()
            fore = au.pb["lowerarm_" + s].tail - au.pb["lowerarm_" + s].head
            hand = au.pb["hand_" + s].tail - au.pb["hand_" + s].head
            q = Quaternion().slerp(hand.rotation_difference(fore), min(1.0, wrist[s]))
            au.arm(s, Matrix.Translation(m.translation) @ (q.to_matrix() @ m.to_3x3()).to_4x4(), pole)
    if spin:
        au.pivot(*spin)
    loc, world = au.record()
    return loc, world, rolls, drop, fk


def author_strike(au, c, S):
    strike, twist = S[c["move"]]
    guard, _ = S["Guard"]
    lean, hip, shift, turns, limb = MOVES.get(c["move"], (0, 0, 0, 0.0, None))
    tip = inclination(c["move"]) if c["move"] in MOVES else 0.0
    feel = feel_of(strike, c["move"])
    # Saud's round kicks and finisher (ROUND_KICK, LOW_KICK); an arm with a
    # "via" (the elbow) swings through it but keeps its lean and its cover
    rounds = bool(strike.get("via")) and limb == "rear_leg"
    if rounds:
        tip = 0.0                           # their lean is their own tilt
        if strike.get("landed"):
            tc = c["contact"] / float(FPS)
            strike, twist = unspun(strike, twist, spin_angle(c, tc), spin_angle(c, tc * feel[5][1]))
        strike = dict(strike, turn=twist)
    g = au.capture_guard(aims_at(guard, guard, 0.0, c["stance"]))
    planted = [s for s in SIDES if not (limb == "rear_leg" and s == "r")]
    striker = {"lead_arm": "l", "rear_arm": "r"}.get(limb)
    cs = (COVER.get(c["move"]) or strike.get("cover")) if "cover" not in SABOTAGE else None
    cover = tuple(b + "_" + cs for b in ("clavicle", "upperarm", "lowerarm", "hand", "palm")) if cs and not rounds else ()
    # The covering fist tucks to the cheek as the body turns into the blow:
    # a fixed place in the HEAD's frame, from wherever the guard holds it
    # (an MMA lead hand is 44 cm out) to 15 cm in front of the cheekbone
    # at contact. Carried with the chest alone (COVER's aims), a 60 degree
    # turn swung it 40 cm out to the side of a head that -- since
    # 2026-09-26 -- keeps looking at the opponent.
    # --bite "tuck": the fist is carried with the chest (COVER) and never
    # tucked, so a cross's turn swings it 40 cm out to the side of the face.
    # ("cover" alone no longer breaks anything measurable: with the head
    # kept on the opponent, a fist left at the guard's world spot sits 11 cm
    # in front of the face, which is a cover.)
    tuck = None
    if cs and "tuck" not in SABOTAGE:
        from mathutils import Vector
        hm0 = g["fk"]["head_m"]
        g_local = hm0.inverted() @ g["fk"]["hand_" + cs].translation
        side, low, ahead = strike.get("tuck") or (0.09, -0.07, 0.15)      # a kick's own (ROUND_KICK)
        tuck_local = Vector(((1.0 if cs == "l" else -1.0) * side, low, ahead))
        tuck = (cs, g_local, tuck_local)
    other = None
    if cs and rounds and strike.get("tuck_other") and "tuck" not in SABOTAGE:
        # the finisher's second fist, at the other cheek
        from mathutils import Vector
        o = "r" if cs == "l" else "l"
        side, low, ahead = strike["tuck_other"]
        other = (o, g["fk"]["head_m"].inverted() @ g["fk"]["hand_" + o].translation,
                 Vector(((1.0 if o == "l" else -1.0) * side, low, ahead)))

    def pose(k, lift=(0.0, 0.0, 0.0), hand_at=None, spin=None, planted=planted, live=None, straight=False,
             wrist=None):
        """One frame at k -- a number moves every part together (the guard
        at 0, the contact pose at the fighter's amp), a dict of hips, chest
        and limb moves each on its own (strike_curves). `live` is the Guard
        loop's stance_life: what moves over its hips."""
        cv = k if isinstance(k, dict) else dict(hips=k, chest=k, limb=k)
        # straight: an arm's "via" (the uppercut's dip, the elbow's swing) is
        # the way in only; the hand comes home without going back round it
        way = {n: v for n, v in strike.items() if n != "via"} if straight else strike
        shape = channel_aims(guard, way, cv, limb, c["stance"])
        return strike_frame(au, g, live["aims"](shape) if live else shape, tip * cv["chest"],
                            channel_twist(twist, cv), planted, lift, hand_at, spin,
                            carry=cover, over=(strike, cv) if rounds else None,
                            look=spin_look(spin[1]) if rounds and spin else 0.0, wrist=wrist)

    ends, bend = None, None
    if c["move"] in LINE and "line" not in SABOTAGE:
        full = pose(c["amp"])[4]
        ends = (pose(0.0)[4]["hand_" + striker].translation.copy(),
                full["hand_" + striker].translation + landing(au, g, c["move"], full, striker, c["boss"]))
    elif c["move"] in LAND_X and c["move"] not in LINE:
        # the hook keeps its arc, bent onto the jaw as it arrives; the
        # uppercut's rise, onto the chin
        bend = landing(au, g, c["move"], pose(c["amp"])[4], striker, c["boss"])
    frames, plant, drops = [], {s: {} for s in planted}, []
    for f in range(c["frames"]):
        t = f / float(FPS)
        lift, live = (0.0, 0.0, 0.0), None
        if c["kind"] == "guard":
            # He breathes and shifts his weight. The browser bobs at
            # sin(t*2.4)*1.1 px standing; the sway is a quarter-cycle behind
            # it, so the weight goes round in a loop that closes -- the FK
            # build swayed a half sine, to one side and back and never to
            # the other. It moves the hips now, not the root: the root moved
            # the feet with it, 2.2 cm side to side under a standing man.
            # The breath sinks from the stance rather than rising above it:
            # the guard's legs are all but straight, and a hip that rises
            # 2.6 cm over planted feet has nowhere to go -- measured, the top
            # of every breath was cut flat at 0.7. The browser's height, one
            # amplitude lower -- and starting at the top, so the loop's first
            # frame is the neutral guard every other state starts and ends on.
            k = 0.0
            ph = 2.0 * math.pi * t / c["seconds"]
            lift = (math.sin(ph) * 0.9 * PX, 0.0, (math.cos(ph) - 1.0) * IDLE_PX * PX)
            cv = dict(hips=0.0, chest=0.0, limb=0.0, load=0.0)
            # ...and over the hips he is alive (GUARD_LIFE, 2026-12-23): the
            # chest, the shoulders, the head and the fists each a little, on
            # this same phase and 0 on this first frame
            live = stance_life(au, c, "guard", ph, {sd: g["clavicle_" + sd] for sd in SIDES})
        else:
            cv = strike_curves(t, c["su"], c["ac"], c["rc"], c["contact"] / float(FPS), c["move"], feel)
            # the load: the hips down, and back onto the rear foot (a leg
            # strike's are put over its support foot by strike_frame, so
            # its load is the sink alone)
            sink, back = feel[3:5]
            lift = (0.0, back * cv["load"], -sink * cv["load"])
        k = {n: cv[n] * c["amp"] for n in ("hips", "chest", "limb")}
        spin = (g["ball_l"], spin_angle(c, t)) if turns else None
        # a straight punch's fist never leaves its line, nor goes past the
        # chin on it: the body drives through behind a fist that stays
        hand_at = {striker: ends[0].lerp(ends[1], max(0.0, min(1.0, cv["limb"])))} if ends else {}
        if bend is not None:
            hand_at[striker] = (lambda fk, w=cv["limb"], s=striker: fk["hand_" + s].translation + bend * w)
        wrist = {}
        for t_ in (tuck, other):
            if t_:
                cs_, gl, tl = t_
                w = max(0.0, min(1.0, cv["chest"]))
                hand_at[cs_] = (lambda fk, w=w, gl=gl, tl=tl:
                                (cheek(au, fk) if spin else fk["head_m"]) @ gl.lerp(tl, w))
                if rounds:
                    wrist[cs_] = w                  # the punches keep theirs
        hand_at = hand_at or None
        if live:
            hand_at = {sd: (lambda fk, sd=sd, d=live["fist"][sd]: fk["hand_" + sd].translation + d) for sd in SIDES}
        # a kick's own foot is on the floor until it leaves it: through the
        # load both feet are planted (a spin's is not -- the turn takes it)
        now = planted
        if limb == "rear_leg" and not turns and c["kind"] == "strike" and cv["limb"] <= 0.0 and f < c["contact"]:
            now = list(SIDES)
        if c["kind"] == "guard" and f == 0:
            # the stance itself, with nothing alive in it: what the loop's
            # first frame has to be (stance_alive_check)
            pose(k, lift, None, spin, planted=now)
            c["neutral"] = stance_read(au.rig)
        home = limb != "rear_leg" and c["kind"] == "strike" and "via" in strike and \
            t >= max(c["contact"] / float(FPS), c["su"] + c["ac"])
        loc, world, rolls, drop, _fk = pose(k, lift, hand_at, spin, planted=now, live=live, straight=home,
                                           wrist=wrist)
        frames.append((loc, world))
        drops.append(drop)
        for s in now:
            plant.setdefault(s, {})[f] = (g["ball_" + s].copy(), rolls[s])
    c["plant"] = plant
    c["drop_cm"] = max(drops) * 100.0
    c["line"] = (striker, ends) if ends else None
    return frames


# ------------------------------------------------- the stance, alive
# (2026-12-23, "improve motion" / "improve moving"). Measured on the shipped
# loops, every set, Saud's included: in the Guard and in the Block the hips
# went round their loop (4.3 cm side to side and 4.0 to 5.3 down; the Block
# 2.9 and 5.3) and NOTHING over them moved against them -- the chest's pitch 0.00
# degrees over the loop, the head against the chest 0.00, each fist against
# the head 0.00 cm, the shoulders against the chest 0.00. A statue carried
# round on its own hips. What a man standing ready does over them, each on
# the loop's own phase and each exactly 0 on its first frame -- the frame
# the hits, the falls, the dashes and most strikes start from, and most of
# those come back to:
#   pitch   the chest tips forward that many degrees as he breathes out and
#           sinks, and the shoulders come down `drop` metres with it;
#   nod     the chin dips that many degrees with the same breath (the head is
#           held to the world otherwise: the eyes stay level on the man);
#   steady  the share of the hips' sway the spine takes back before the head
#           -- a head held steady over hips that shift -- and NEGATIVE for a
#           weave: AL-WAHSH's head goes further than his hips, the peek-a-boo
#           stance's own habit;
#   lag     how far the upper body trails the hips, in loops: weight first,
#           the rest after it, and a heavier man later;
#   lead, rear   each fist's own travel about its place (forward-and-back,
#           up-and-down, metres either way), the rear against the lead;
#   busy    how many times a loop the hands go round: 2 for the men whose
#           hands work, 1 for the two who hold them still;
#   want    the least the BAKED loop must show (stance_alive_check): the
#           chest's pitch in degrees, the shoulders' travel and the lead
#           fist's against the head in mm (`fist` in the Guard, where the
#           fist also rides the shoulder's breath; `block` in the Block,
#           where it is pinned to the forehead and has only its own), and
#           (lo, hi) for the head's sway as a share of the hips'.
# The amounts are on the shared skeleton, Saud's size; a man's own size
# scales them with him. They are small on purpose: a stance, not a dance.
GUARD_LIFE = {
    "mma":       dict(pitch=1.6, drop=0.006, nod=0.8, steady=0.45, lag=0.07, lead=(0.012, 0.007), rear=(0.005, 0.003), busy=2,
                      want=dict(pitch=1.0, drop=3.5, fist=14.0, block=7.0, head=(0.50, 0.60))),
    "boxer":     dict(pitch=1.7, drop=0.006, nod=0.9, steady=0.30, lag=0.08, lead=(0.010, 0.006), rear=(0.005, 0.003), busy=2,
                      want=dict(pitch=1.0, drop=3.5, fist=12.0, block=6.0, head=(0.66, 0.75))),
    "glove":     dict(pitch=1.1, drop=0.004, nod=0.5, steady=0.35, lag=0.04, lead=(0.020, 0.008), rear=(0.004, 0.003), busy=2,
                      want=dict(pitch=0.65, drop=2.4, fist=24.0, block=12.0, head=(0.60, 0.70))),
    "peekaboo":  dict(pitch=1.8, drop=0.007, nod=1.0, steady=-0.35, lag=0.06, lead=(0.004, 0.003), rear=(0.004, 0.003), busy=1,
                      want=dict(pitch=1.1, drop=4.2, fist=9.0, block=2.4, head=(1.25, 1.45))),
    "heavy":     dict(pitch=2.4, drop=0.010, nod=0.6, steady=0.20, lag=0.11, lead=(0.007, 0.005), rear=(0.005, 0.004), busy=1,
                      want=dict(pitch=1.5, drop=6.0, fist=14.0, block=4.2, head=(0.76, 0.85))),
}
# In the Block he is covered up and working: the chest a little less, the
# shoulders more, the fists half as far from the forehead they guard.
BLOCK_LIFE = dict(pitch=0.8, drop=1.25, fist=0.5)
# ...and the most any of it may be: over these it is a dance (--bite "jelly").
# Degrees, mm, mm, and mm a fist may go against the head in one frame.
LIFE_CAP = dict(pitch=4.0, drop=16.0, fist=50.0, step=5.0)
assert set(GUARD_LIFE) == {"boxer"} | set(GUARD_OF.values()), "every stance has its row in GUARD_LIFE"


def stance_life(au, c, kind, ph, clav):
    """What moves over the hips in a standing loop (GUARD_LIFE) at phase `ph`
    of it, radians; `kind` "guard" or "block" says whose hips' loop it rides
    (author_strike's: x = sin, z = cos - 1; block_hips': x = cos, z = sin - 1);
    `clav` = {side: the collarbone's own direction in that loop's first
    frame}, for the stances that aim none and let it ride the chest.
    Returns {"aims": a function taking the frame's aims to the living ones,
    "fist": {side: the fist's own move, metres, world axes}} -- or None for
    a stance with no row and under --bite "statue". Everything in it is 0 at
    ph = 0.  --bite "life_late" runs the curves 0.9 rad on, so the first
    frame is no longer the stance; "jelly" makes every amount six times its
    own; "life_same" stands every man in AL-SAQR's light row."""
    row = GUARD_LIFE.get(c.get("guard"))
    if not row or "statue" in SABOTAGE:
        return None
    from mathutils import Vector, Matrix
    if "life_same" in SABOTAGE:
        row = GUARD_LIFE["glove"]
    k = 6.0 if "jelly" in SABOTAGE else 1.0
    if "life_late" in SABOTAGE:
        ph = ph + 0.9
    block = kind == "block"
    sway = math.cos if block else math.sin                       # the hips' own side to side, a unit
    sink = (lambda q: (1.0 - math.sin(q)) / 2.0) if block else (lambda q: (1.0 - math.cos(q)) / 2.0)   # 0 at the top of the bob, 1 sunk
    amp = (0.6 if block else 0.9) * PX
    a = 2.0 * math.pi * row["lag"]
    # the head's place over the pelvis: the hips' sway taken back by `steady`
    # of it, later -- less the hips' own, which the spine has to make up
    head_x = k * amp * ((1.0 - row["steady"]) * (sway(ph - a) - sway(-a)) - (sway(ph) - sway(0.0)))
    breath = k * (sink(ph - 0.5 * a) - sink(-0.5 * a))
    n = row["busy"]
    u = (math.sin(n * ph - a) + math.sin(a), math.cos(n * ph - a) - math.cos(a))
    part = BLOCK_LIFE if block else dict(pitch=1.0, drop=1.0, fist=1.0)
    pitch = math.radians(row["pitch"]) * part["pitch"] * breath
    nod = math.radians(row["nod"]) * breath
    drop = row["drop"] * part["drop"] * breath
    pb = au.pb

    def aims(base):
        out = dict(base)
        rise = sum(pb[b].length * Vector(base[b]).normalized().z for b in ("spine_01", "spine_02", "spine_03"))
        turn = Matrix.Rotation(head_x / rise, 3, "Y") @ Matrix.Rotation(pitch, 3, "X")    # + Y: toward his left; + X: forward (he faces -Y)
        for b in ("spine_01", "spine_02", "spine_03"):
            out[b] = tuple((turn @ Vector(base[b])).normalized())
        for b, share in (("neck_01", 0.4), ("head", 1.0)):
            out[b] = tuple((Matrix.Rotation(nod * share, 3, "X") @ Vector(base[b])).normalized())
        for sd in SIDES:
            v = Vector(base.get("clavicle_" + sd) or clav[sd]).normalized()
            v.z -= drop / pb["clavicle_" + sd].length
            out["clavicle_" + sd] = tuple(v.normalized())
        return out
    f = k * part["fist"]
    fist = {"l": Vector((0.0, -row["lead"][0] * u[0], row["lead"][1] * u[1])) * f,
            "r": Vector((0.0, row["rear"][0] * u[0], -row["rear"][1] * u[1])) * f}
    return dict(aims=aims, fist=fist)


def stance_read(rig):
    """What stance_alive_check measures of a standing frame, off the posed
    rig (the authoring's or the baked action's): the chest's pitch in
    degrees (+ forward), the head and the pelvis across him, each shoulder's
    height over its collarbone's root and each fist from the head joint, mm."""
    pb, W = rig.pose.bones, rig.matrix_world

    def P(n):
        return (W @ pb[n].matrix).translation.copy()
    head = P("head")
    ch = (W @ pb["spine_03"].matrix).to_3x3().col[1].normalized()
    return dict(pitch=math.degrees(math.atan2(-ch.y, ch.z)), head_x=head.x * 1000.0, pelvis_x=P("pelvis").x * 1000.0,
                sh={sd: (P("upperarm_" + sd).z - P("clavicle_" + sd).z) * 1000.0 for sd in SIDES},
                fist={sd: (P("hand_" + sd) - head) * 1000.0 for sd in SIDES})


# ----------------------------------------------------------- the states
def body_frame(au, g, aims, feet, lean=0.0, hips=(0.0, 0.0, 0.0), tilt=0.0, side_tilt=0.0,
               post_aims=None, hands=None, hand_poles=None, settle=(), twist=None, head_turn=0.0,
               turn=0.0, max_reach=None, ground_soles=(), spin=None, repole=None):
    """One frame of anything that is not a strike: the guard's body shape,
    the hips moved and tipped (tilt + is back, side_tilt + toward his
    left, turn + about the vertical toward his left), the feet put where
    `feet` says, the arms from the body or from `hands`. Values in `feet`,
    `hands` and `hand_poles` may be functions of the FK read, for anything
    that has to follow the moved body. `twist` turns the spine as a
    strike's does; `head_turn` then turns the head on the neck, + toward
    his left (a blow turns the face; fk_body's twist keeps it forward).
    `ground_soles` names sides whose foot, if it is rolled onto its ball,
    is raised after the settle until the lowest corner of its sole model
    (build_saud.sole_points) is on the floor: the rig rolls a foot about
    the pivot under its ball and the model's toe corner, 2.1 cm ahead of
    it, swings under the floor -- 4.0 mm at the walks' roll of 0.5 (Saud's
    walks, 2026-09-30; the foot's yaw is the guard's every frame, so the
    dip is the roll's alone). The lift is measured, not modelled: one
    re-solve of that leg with the control that much higher. On a stance
    whose soles are not level the floor it is raised to is the depth the
    guard itself stands that sole at (g["sole_<side>"], motion_ik.
    capture_guard): only what the roll adds is taken out. `repole` =
    {side: pole function}: that knee's pole taken AGAIN, from where the
    hips and the foot ended up -- a foot rolled about a canted sole turns
    its own heading, and the pole made for the flat foot left the knee 20
    degrees inside its toes (every man's steps but Saud's, 2026-12-23).
    `spin` =
    (point, angle) turns the whole posed body about the vertical through
    that floor point (Author.pivot), after everything is placed."""
    import motion_ik as M
    import rig_full_ik as CR
    from mathutils import Vector, Quaternion, Matrix
    au.begin()
    au.fk_body(aims, lean=lean, twist=twist)
    au.move_hips((hips[0], hips[1], hips[2] + g["dz"]))
    if tilt:
        au.tilt_hips(-tilt, "X")         # about +X a turn carries up toward -Y, his front
    if side_tilt:
        au.tilt_hips(side_tilt, "Y")     # about +Y a turn carries up toward +X, his left
    if turn:
        au.tilt_hips(turn, "Z")          # about +Z his front (-Y) turns toward +X, his left
    if post_aims:
        CR._aim(au.rig, post_aims)
    if head_turn:
        for nm, share in (("neck_01", 0.35), ("head", 0.65)):
            pb = au.pb[nm]
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((0, 1, 0), head_turn * share)
        M.upd()
    fk = au.read()
    placed = {}
    for s, (m, pole, roll) in feet.items():
        placed[s] = (m(fk) if callable(m) else m, pole(fk) if callable(pole) else pole, roll)
        au.leg(s, *placed[s])
    drop = au.settle(settle, max_reach=max_reach) if settle else 0.0
    for s in ground_soles:
        m, pole, roll = placed[s]
        if roll > 1e-6:
            import build_saud as L
            low = min(p.z for _n, p in L.sole_points(au.rig, s))
            base = 0.0 if "sole_zero" in SABOTAGE else g.get("sole_" + s, 0.0)    # --bite "sole_zero": raised to z = 0, as Saud's level sole is
            if low < base:
                placed[s] = (Matrix.Translation((0.0, 0.0, base - low)) @ m, pole, roll)
                au.leg(s, *placed[s])
    if repole:
        now = au.read()
        for s, again in repole.items():
            m, _pole, roll = placed[s]
            au.leg(s, m, again(now), roll)
    fk = au.read()
    for s in SIDES:
        h = (hands or {}).get(s)
        m = h(fk) if callable(h) else (h if h is not None else fk["hand_" + s])
        p = (hand_poles or {}).get(s)
        p = p(fk) if callable(p) else p
        if p is None:
            p = M.pole_from(fk["sh_" + s], fk["el_" + s], fk["wr_" + s], Vector((0.0, 1.0, 0.0)))
        au.arm(s, m, p)
    if spin:
        # the whole body turned about the vertical through spin[0] (the
        # turns and the pivot, 2026-10-04): last, after every control is
        # placed in the body's own frame (Author.pivot)
        au.pivot(*spin)
    loc, world = au.record()
    return loc, world, fk, drop


def planted_pole(s, fk, g, up=0.0, at=None, track=0.0):
    """Where a planted knee's pole goes, from the frame's FK read `fk` --
    or, given `at` = (ankle, ball), from where the foot is actually put
    this frame (a walking foot is 34 cm from where the FK guard has it).

    Straight out in front of the leg (the man faces -Y), as build_saud's
    planted stances put it -- unless the guard `g` was captured from a
    stance that asks for `"knee_pole": "foot"` (build_saud.MMA_GUARD, Saud
    only, 2026-09-30): then build_saud.knee_pole puts it where the knee
    tracks over the toes, allowing an adult's tibial torsion. Straight
    forward whatever the foot's yaw, Saud's rear foot, turned out 35
    degrees, had its knee 18.6 cm inside the vertical plane through the
    foot's own axis in every clip that stood in his guard -- a 43 degree
    twist between shin and foot, a tibia no man has. The FK knee of the
    frame fixes the circle the knee moves on, so a walking hip 34 cm past
    a planted foot is solved on that frame's own geometry.

    --bite "knee" puts the pole BEHIND the leg (the same bend, mirrored
    behind the hip-ankle line), the way the guard, the walks and the dashes
    -- which take their poles from here, not from author_strike -- would
    bend a knee backwards if nothing held them. --bite "knee_fwd_pole" is
    the straight-forward pole on a stance that asked for the other."""
    from mathutils import Vector
    if g and g.get("knee_pole") in ("foot", "track") and "knee_fwd_pole" not in SABOTAGE:
        import build_saud as L
        ankle, ball = at if at else (fk["an_" + s], fk["ball_" + s])
        # "track" (the bosses' stances, 2026-10-03): knee_track_pole's knee,
        # standing and stepping alike
        solve = L.knee_pole if g["knee_pole"] == "foot" else L.knee_track_pole
        pole = solve(fk["hip_" + s], fk["kn_" + s], ankle, ball, back=("knee" in SABOTAGE))
        # a stepping foot (`track`, 0..1: how far it has left its guard
        # spot) hands its knee to knee_track_pole, the knee over its toes
        # however the leg leans (2026-10-03); the guard's own knee is kept
        if track > 0.0 and "knee_screw" not in SABOTAGE:
            tp = L.knee_track_pole(fk["hip_" + s], fk["kn_" + s], ankle, ball, back=("knee" in SABOTAGE))
            pole = pole.lerp(tp, track)
        return pole + Vector((0.0, 0.0, up))
    y = 0.6 if "knee" in SABOTAGE else -0.6
    return (fk["hip_" + s] + fk["an_" + s]) * 0.5 + Vector((0.0, y, up))


def knee_forward(s, up=0.0, g=None, at=None, track=0.0):
    """A planted knee's pole as a function of the frame's FK read: see
    planted_pole. Without a guard it is the straight-forward pole."""
    return lambda fk, s=s: planted_pole(s, fk, g, up, at, track)


# A stepping foot's knee goes over to knee_track_pole as the foot leaves its
# guard spot: none at the spot (the guard's knee, so a step starts and ends
# in the guard), all of it this far away (metres, on the floor).
TRACK_FROM, TRACK_FULL = 0.02, 0.08
# what steps_check holds a planted, bent knee to: degrees inside its toes,
# and outside them (the guard's rear knee, kept, reads 21 outside)
KNEE_STEP_IN, KNEE_STEP_OUT = 15.0, 25.0


def track_of(shift):
    """How far a stepping foot's knee has gone over to knee_track_pole,
    from how far the foot is from its guard spot on the floor."""
    d = math.hypot(shift.x, shift.y)
    t = max(0.0, min(1.0, (d - TRACK_FROM) / (TRACK_FULL - TRACK_FROM)))
    return t * t * (3.0 - 2.0 * t)


def planted_feet(g):
    return {s: (g["ctrl_foot_" + s], knee_forward(s, g=g), 0.0) for s in SIDES}


# A fall's knees leave the foot-tracking pole for the straight one over the
# first 10 cm the hips drop (metres; the pelvis height keyed in down_keys /
# getup_keys against the guard's own).
FLOOR_POLE_FADE = 0.10


def floor_pole(s, up, g, pz):
    """A fall's planted knee pole (floor_frame: Down, GetUp, Death and the
    other falls), as a function of the frame's FK read. Standing -- the
    keyed pelvis height `pz` within FLOOR_POLE_FADE of the guard's -- it is
    planted_pole's, the guard's own, so Down starts and GetUp ends in the
    guard as they always did; as the hips go down it fades to the straight
    pole, `mid(hip, ankle) + (0, -0.6, up)`, which every fall had until
    2026-09-30. build_saud.knee_pole solves a knee on the FORWARD half of
    its circle about the hip-ankle line, and on a man sitting on the floor
    that line is horizontal and its forward half points at the floor:
    measured with it left on through the falls, Down's knees ended 28.0 /
    26.4 cm up instead of 40.3 / 36.6, Death's 22.7 / 24.3 instead of
    31.2 / 29.4, and a knee jumped 8-12 cm between frames as the search
    flipped (GetUp f4-5, Death f9-13). A stance with no "knee_pole" key
    (every other man's) gets the straight pole either way, exactly as
    before.

    Not the straight pole throughout (asked by the second review, 2026-
    09-30, and measured): with knee_forward(g=None) on every frame Down's
    first frame and GetUp's last sit 13.7 cm from the guard at the rear
    knee (the guard's own pole is the foot-tracking one) and "GetUp does
    not end in the guard" fails; with this fade both are 0.61 cm from it,
    Down's knees end 40.4 / 36.9 cm up against Content's 40.3 / 36.6 and
    Death's 31.3 / 29.9 against 31.2 / 29.4 (the millimetres are the
    re-solved guard's feet), and the biggest knee move a frame is the
    keyed rear foot's slide, the same in Content (Down 11.6 / 11.1 cm,
    GetUp 36.3 / 34.4)."""
    if not (g and g.get("knee_pole") in ("foot", "track")):
        return knee_forward(s, up=up, g=g)
    gz = g["pelvis"].translation.z + g["dz"]
    w = max(0.0, min(1.0, 1.0 - (gz - pz) / FLOOR_POLE_FADE))

    def pole(fk, s=s, w=w):
        straight = planted_pole(s, fk, None, up)
        if w <= 0.0:
            return straight
        return straight.lerp(planted_pole(s, fk, g, up), w)
    return pole


def walk_offset(us, beta, amp):
    """Where a foot is along the heading, at its own phase `us`: on the
    ground for the first `beta` of the cycle, carried back under him at the
    speed he moves (so in the world it is still), then swung forward."""
    if us < beta:
        return amp * (0.5 - us / beta), 0.0, True
    w = (us - beta) / (1.0 - beta)
    return -amp * 0.5 + amp * ease(w), math.sin(math.pi * w), False


# ---- Saud's steps (2026-09-30, "improve steps ... body"; STEPS_SETS).
# Measured on the shipped Walk_Fwd/Back/Left/Right and Dash_* first: the lead
# knee locked at 3-4 degrees (leg reach 0.9996) on frames 5-8 of Walk_Fwd and
# 0-1 / 15-16 of Walk_Back, the rear on 14-15 / 8; the pelvis dropped 6.7 cm
# in ONE frame (201 cm/s; 7.2 Back, 6.7 / 8.0 Left / Right); the swing ankle
# rose 9.7-11.8 cm, inside the runtime's PLANTED band (SaudIK.h PlantHeight
# 10 / PlantFade 28) for the whole swing; the pelvis stood 29 cm inside the
# rear foot at its mid-stance; nothing above the pelvis moved; the sideways
# bound dipped 11 cm at take-off and never rose over the guard; the dash
# had both soles down 4 of 7 frames, reached 9.9 cm and leaned in 3 degrees.
# Cause of the lock and the jolt, in one sentence: the ball runs +/- 34 cm
# about the pelvis, so the ANKLE, 15.5 cm behind it, ran 52 cm behind the
# hip at toe-off, out of a 0.882 m leg's reach, and Author.settle pulled the
# hips down until it was in reach -- in one frame -- while a rigid foot
# (pitch fixed on all 17 frames) gave no push-off to shorten the leg.
WALK_CLEAR = 0.10          # every other set's swing lift until 2026-12-23 (MEN_STEPS, BOSS_GAIT since; now
                           # only --bite "men_stiff"'s): a foot that swings at 7 cm read as a shuffle
STEPS_CLEAR = 0.30         # Saud: the swing ankle over PlantFade (28 cm read from SaudIK.h) -- the
                           # sin(pi w) profile is sampled at w 0.45 / 0.55 (0.988), so 0.28 reads 27.7
STEPS_LIFT_PEAK = 0.35     # where in the swing the foot is highest: at 0.35 the heel is recovering
                           # behind the hip, where a runner's ankle is highest; peaked at mid-swing
                           # (sin(pi w)) the sheet read as a high-knee march, the foot hanging 30 cm
                           # up under a forward knee
STEPS_CENTRE_FWD = 0.10    # the feet's swing centre 10 cm toward his front: the lead ankle at toe-off
                           # 52 -> 42 cm behind its hip, the rear 43 -> 33 (touchdown 28 / 34 ahead)
STEPS_ROLL_FROM = 0.25     # the planted foot rolls onto its ball once its ankle is this far behind
STEPS_ROLL_OVER = 0.20     # the hip (sideways: this far from it, any way), fully over the next 20 cm --
STEPS_ROLL = 0.5           # to half of rig_full_ik.TOE_ROLL (27.5 degrees; the ankle rises ~6 cm)
STEPS_SOLE_PIVOT = 0.021   # m of sole ahead of the rig's toe pivot (MCH_toe, on the floor under the
                           # ball joint; the sole model's front edge 2.3 cm past J toe): a foot rolled
                           # onto its ball swings only that much of sole under the floor, by sin of
                           # the roll's angle -- the sole_on_floor allowance, 0.021 sin(roll TOE_ROLL)
                           # + 2 mm: 9.7 mm at the walks' STEPS_ROLL, 17.2 at a full roll. Measured on
                           # the guard's feet (roll_dip): rear -1.4 / -4.0 / -7.9 / -12.6 mm at 0.25 /
                           # 0.5 / 0.75 / 1.0, lead +2.2 / +0.2 / -3.0 / -7.3 -- and since 2026-09-30
                           # (second review) a rolled PLANTED foot of the walks is raised by its own
                           # dip (body_frame's ground_soles), so it reads 0.0 rather than -4.0
STEPS_RAIL_PULL = 0.08     # Fwd/Back: the rear foot's rail 8 cm toward the pelvis (28.6 -> 20.6 across)
STEPS_SWAY = 0.04          # Fwd/Back: the hips 4 cm toward the planted foot at its mid-stance
STEPS_BOUND_RISE = 0.05    # Left/Right: the pelvis 5 cm up at mid-flight in place of the bob (the
                           # check wants 4 over the standing height, the centimetre is the margin;
                           # a 0.27 s flight is 8.7 ballistic)
STEPS_HIP_TWIST = 0.055    # rad, +/- 3.2 degrees: the hips turn with the stride, the chest turns back
# How the rest of him goes with the stride (2026-12-22, "add more hip, shoulder
# and arm movement"), Saud's alone, by tier. Until then the walk tier had no
# more than a 1.2 cm bob, and in both his fists rode the chest as if nailed to
# it. `sway` the hips over the planted foot (the run's is STEPS_SWAY), `hips`
# their turn, `chest` the shoulders' turn the other way, `arm` each fist's
# travel fore and aft with its own shoulder, `drop` how far the fists sink with
# each step; the head stays on the man he faces. The feet, the headings and the
# speeds are as they were.
#                     sway   hips   chest  arm    drop   bob
STRIDE = {"run":  dict(sway=0.040, hips=STEPS_HIP_TWIST, chest=0.050, arm=0.040, drop=0.016, bob=None),
          "walk": dict(sway=0.026, hips=0.050, chest=0.040, arm=0.034, drop=0.014, bob=0.022)}
STRIDE_LAG = 0.07          # of a cycle: the fists come after the shoulders
STEPS_REACH_MARGIN = 0.010 # settle's cap sits this under MaxStretch; the check half as far under it
STEPS_LATERAL_RAIL = 0.20  # Left/Right: a foot's rail no further than this from the pelvis along the
                           # heading (the rear's was 28.6: at 43.5 cm of ground excursion it landed 60
                           # cm from its hip, out of reach, and the body crouched 10 cm in one frame);
                           # the rails stay 32 cm apart, over the shoulder-width 30
STEPS_CROUCH_SLOPE = 0.025 # m per frame: whatever crouch a far foot still needs (settle's own drop
                           # and its reach cap, measured on a first pass) is taken at no more than
                           # this a frame, the rise's own slope included (the check is 3.0)
DASH_ALONG = 0.10          # the hips 10 cm along the heading at the peak (was 5)
DASH_RISE = 0.045          # ...and 4.5 cm up (a 0.167 s flight is 3.4 cm ballistic; the check wants 3)
DASH_REACH = {"lead": 0.22, "trail": -0.04}   # the leading foot 22 cm past its spot at the peak (the
                           # check wants 20; 25 needed an 0.89 m leg), the trailing one 4 back
DASH_UP = 0.05             # both feet 5 cm up at the peak: 2.5 on the first and last airborne frames
DASH_INTO = 0.175          # rad, 10 degrees of hip tilt into the heading (the check wants 8 of lean)
ARM_CHAIN = ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "palm_l",
             "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "palm_r")

IK_HEADER = os.path.join(SOURCE, "SaudIK.h")


def ik_constants():
    """The runtime's own numbers, read out of Combat/SaudIK.h the way
    engine_timings reads the C++: PlantHeight and PlantFade (cm over the
    clip's floor: planted under the first, swinging over the second) and
    MaxStretch (the fraction of a leg's length TwoBone lets it reach)."""
    import re
    src = open(IK_HEADER, encoding="utf-8").read()
    out = {}
    for k in ("PlantHeight", "PlantFade", "MaxStretch"):
        m = re.search(r"constexpr\s+float\s+%s\s*=\s*([0-9.]+)f" % k, src)
        assert m, "SaudIK.h no longer says what %s is" % k
        out[k] = float(m.group(1))
    return out


def lift_profile(w, peak=STEPS_LIFT_PEAK):
    """A swing's lift, 0 at both ends and 1 at `peak` of the way through,
    flat at the top on both sides (a quarter sine up, a quarter cosine
    down)."""
    if w <= 0.0 or w >= 1.0:
        return 0.0
    if w < peak:
        return math.sin(0.5 * math.pi * w / peak)
    return math.cos(0.5 * math.pi * (w - peak) / (1.0 - peak))


def flight_window(beta, phase):
    """Of a sideways walk's cycle, the stretch where neither foot is on the
    ground, as (start, length) in cycle fractions -- or None."""
    n = 1000
    air = [not any(((i / float(n) + phase[s]) % 1.0) < beta for s in SIDES) for i in range(n)]
    if not any(air) or all(air):
        return None
    start = next(i for i in range(n) if air[i] and not air[i - 1])
    length = next(k for k in range(1, n + 1) if not air[(start + k) % n])
    return start / float(n), length / float(n)


def walk_gait(stride, w, lateral, heading, share=1.0):
    """The duty factor and each foot's phase. Forward and back: the feet
    half a cycle apart and on the ground 35 % of it each -- a run, which is
    what 341 cm/s at the browser's 11 rad/s is. Sideways the feet must never
    cross, so the foot on the side he is going leads and the other chases
    it, and the duty and lag are the pair that keep them furthest apart.
    `heading` is a DIRS name; a diagonal (2026-10-04) leads with the foot on
    its side too, and keeps its feet apart across him by `share` (|d.x|,
    0.707) of what they do along the heading."""
    if not lateral:
        return 0.35, {"l": 0.0, "r": 0.5}
    lead = "l" if DIRS[heading][0] > 0.0 else "r"
    trail = "r" if lead == "l" else "l"
    if "cross" in SABOTAGE:
        return 0.35, {lead: 0.0, trail: 0.5}
    best = None
    for beta in (0.45, 0.40, 0.35, 0.30, 0.25, 0.20):
        amp = stride * beta
        for i in range(2, 21):
            phi = i / 40.0
            if share == 1.0:
                sep = min(w + walk_offset(u / 60.0, beta, amp)[0] - walk_offset((u / 60.0 - phi) % 1.0, beta, amp)[0]
                          for u in range(60))
            else:
                sep = min(w + share * (walk_offset(u / 60.0, beta, amp)[0] - walk_offset((u / 60.0 - phi) % 1.0, beta, amp)[0])
                          for u in range(60))
            if best is None or sep > best[0] + 1e-4:
                best = (sep, beta, phi)
    _sep, beta, phi = best
    return beta, {lead: 0.0, trail: (-phi) % 1.0}


def gait_spread(beta, phase, amp, dx, n=120):
    """The least of x_l - x_r, over the cycle, that a plan whose feet stand
    at the same mean x would have: what its mean spacing across him must
    be widened by to keep WALK_GAP between them (2026-10-04). `dx` is the
    heading's share across him (d.x, signed)."""
    return min(dx * (walk_offset(((k / float(n)) + phase["l"]) % 1.0, beta, amp)[0] -
                     walk_offset(((k / float(n)) + phase["r"]) % 1.0, beta, amp)[0]) for k in range(n))


def walk_tier_gait(N, amp, dx, duty=None):
    """The walk tier's feet (2026-10-04): each on the floor WALK_DUTY of the
    cycle, the left landing at the cycle's start, the right lagging it by
    the lag that (a) never has both off the floor, (b) has both on it for at
    least one frame at each change of support, and (c) keeps the feet
    furthest apart across him -- half a cycle forward and back, where (c)
    is the same for every lag. --bite "walk_hop" puts both feet on one
    phase at a run's duty (a hop), "no_double" hands over on the frame
    with no both-down frame between."""
    beta = duty or WALK_DUTY
    if "walk_hop" in SABOTAGE:
        return 0.35, {"l": 0.0, "r": 0.0}
    if "no_double" in SABOTAGE:
        return 0.5, {"l": 0.0, "r": 0.5}
    best = None
    for i in range(1, 2 * N):
        lag = i / float(2 * N)
        down = [[((f / float(N)) + ph) % 1.0 < beta for ph in (0.0, lag)] for f in range(N)]
        if any(not (a or b) for a, b in down):
            continue                                    # (a) a frame with both feet up
        both = [a and b for a, b in down]
        runs = planted_runs({f for f in range(N) if both[f]}, N)
        if len(runs) < 2:
            continue                                    # (b) a change of support with no both-down frame
        sep = gait_spread(beta, {"l": 0.0, "r": lag}, amp, dx)
        key = (round(sep, 4), -abs(lag - 0.5))
        if best is None or key > best[0]:
            best = (key, lag)
    assert best, "no walk-tier lag keeps a foot down and both down at each change of support on %d frames" % N
    return beta, {"l": 0.0, "r": best[1]}


def swung(swing):
    """Each fist its own way off where the chest carries it (STRIDE)."""
    if not swing:
        return None

    def at(fk, s):
        m = fk["hand_" + s].copy()
        m.translation = m.translation + swing[s]
        return m
    return {s: (lambda fk, s=s: at(fk, s)) for s in SIDES}


def shouldered(aims, turn, palms=True):
    """The collarbones and the arms turned with the chest: an aim is a world
    direction, so a twist of the spine alone left the shoulders where they were.
    `palms` False keeps the way each palm faces (every man's steps but Saud's,
    2026-12-23): the arm turns with the shoulders and the fist stays palm-in --
    AL-SAQR's rear palm is 0.73 toward him in his guard, and 1.2 degrees of the
    chest took it under the 0.72 the guard's hands are held to."""
    if not turn:
        return aims
    from mathutils import Vector, Matrix
    R = Matrix.Rotation(turn, 3, "Z")
    keep = () if palms or "men_palms" in SABOTAGE else ("palm_l", "palm_r")     # --bite "men_palms": turned for everyone
    return {n: tuple(R @ Vector(v)) if n in ARM_CHAIN and n not in keep else v for n, v in aims.items()}


def walk_plan(au, c, S):
    """Everything a walk or run loop needs to strike a frame (author_walk,
    and the pivot's two run frames): returns a dict whose "strike"(f, crouch)
    poses frame f and whose "args"(f, crouch) says what it would pose.

    Two tiers since 2026-10-04 (c["tier"]): "run" -- Run_Fwd/Back/Left/Right
    authored exactly as Walk_* were (the runner's steps for Saud, every other
    set's as before until 2026-12-23, when MEN_STEPS gave each a runner's
    legs too), and the four diagonals, whose feet stand at explicit
    mean spots (below); "walk" -- every heading, at WALK_SHARE of his speed,
    walk_tier_gait's feet, a 10 cm swing, a gentle bob, the hips held under
    MaxStretch (Saud's; every man's since 2026-12-23) and the crouch spread
    for all."""
    from mathutils import Vector, Matrix
    guard, _ = S["Guard"]
    aims = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims)
    d = Vector(DIRS[c["dir"]])
    own = gait_of(c)                    # a boss's own way of moving; empty for everyone else
    low = own.get("low", 0.0)
    N = c["frames"]
    T = N / float(FPS)
    v = c["speed"] / 100.0
    tier = c.get("tier", "run")
    walk = tier == "walk"
    diag = abs(d.x) > 0.1 and abs(d.y) > 0.1
    lateral = abs(d.x) > 0.5
    # The leg that swings goes ahead of him or, backing away (Back and its two
    # diagonals), behind him, and his hips, his shoulders and his fists go with
    # the leg they answer. Until 2026-12-23 they were timed off the clock alone,
    # so every man who backed up swung each fist WITH the leg on its own side
    # (67-72 degrees apart, where going forward they are 108-113).
    way = -1.0 if d.y > 0.5 and "same_side" not in SABOTAGE else 1.0
    if lateral and not walk:
        low = 0.0       # lowered through a sideways run, the planted knee turned 17 degrees inside its toes
    if diag and not walk and "diag_cross" in SABOTAGE:
        # --bite "diag_cross": a run diagonal authored as the forward run
        # is -- each foot centred under the hips along the heading, half a
        # cycle apart -- which stands the bladed guard's feet on one line
        diag = lateral = False
    w = abs(g["ball_l"].x - g["ball_r"].x)
    # the feet's mean spots, for the walk tier and the run's diagonals
    # (2026-10-04): across him symmetric about the hips at the guard's own
    # spacing or wider (WALK_GAP between the balls at their closest);
    # along him, sideways where the guard stands them, forward and back
    # under the hips a little toward his front, a diagonal between
    explicit = walk or diag
    if walk:
        duty = own.get("duty", WALK_DUTY)
        beta, phase = walk_tier_gait(N, v * T * duty, d.x, duty)
    else:
        beta, phase = walk_gait(v * T, w, lateral, c["dir"], share=abs(d.x))
        if diag:
            # a diagonal's left foot lands on its first frame, whichever
            # foot leads, as in every walk-tier loop and Run_Fwd/Back
            # (Run_Right, authored as it always was, lands the right)
            phase = {s: (ph - phase["l"]) % 1.0 for s, ph in phase.items()}
    amp = v * T * beta
    # Saud's walks are a runner's (STEPS_SETS, the constants above); every
    # other set's are authored exactly as before, on this same code, with
    # every one of these switched off.
    steps = c["guard"] in STEPS_SETS
    # ...and since 2026-12-23 every other man's legs are a runner's too, under
    # his own carriage (MEN_STEPS): `man` is his row, `runner` is anyone
    # whose legs are held to the runner's rules.
    man = man_steps(c)
    runner = steps or man is not None
    stance_fixed = runner and "straight_stance" not in SABOTAGE
    clear = STEPS_CLEAR if steps and "low_swing" not in SABOTAGE else WALK_CLEAR
    if walk:
        clear = own.get("clear", WALK_TIER_CLEAR)
    elif own:
        clear = own["run_clear"]
    elif man:
        clear = man["clear"]
    # each foot swings about a centre: under the hips along the heading (a
    # runner's foot lands under him, not where the bladed guard had it), and
    # where the guard has it across the heading
    centre = {s: ((g["pelvis"].translation - g["ball_" + s]).dot(d) if not lateral else 0.0) for s in SIDES}
    pull = {s: Vector((0.0, 0.0, 0.0)) for s in SIDES}
    max_reach = None
    spread = 0.0
    if explicit:
        P = g["pelvis"].translation
        front = (WALK_FRONT if walk else (STEPS_CENTRE_FWD if stance_fixed else 0.0)) * abs(d.y)
        least = gait_spread(beta, phase, amp, d.x)
        half = max(0.5 * w, 0.5 * (WALK_GAP - least))
        if walk:
            half += 0.5 * own.get("wide", 0.0)
        if "narrow_walk" in SABOTAGE and walk:
            half = 0.5 * (0.02 - least)       # --bite "narrow_walk": the legs brought in onto each other
        spread = 2.0 * half
        for s in SIDES:
            gy = g["ball_" + s].y
            want = Vector((P.x + (half if s == "l" else -half),
                           gy + (P.y - front - gy) * abs(d.y), g["ball_" + s].z))
            centre[s] = 0.0
            pull[s] = want - g["ball_" + s]
            pull[s].z = 0.0
        if stance_fixed:
            max_reach = ik_constants()["MaxStretch"] - STEPS_REACH_MARGIN
    elif stance_fixed:
        # ...10 cm further toward his front, forward and back alike: with
        # the ankle 15.5 cm behind the ball and the hip 3 ahead of the
        # pelvis, the lead ankle at toe-off was 52 cm behind its hip, out of
        # a 0.882 m leg's reach; and the hips capped under MaxStretch, so a
        # foot that is still too far away brings the hips down instead of
        # locking the knee. Sideways, the rear foot's rail (28.6 cm from
        # the pelvis) is brought to STEPS_LATERAL_RAIL for the same reason.
        if not lateral:
            for s in SIDES:
                centre[s] += STEPS_CENTRE_FWD * Vector((0.0, -1.0, 0.0)).dot(d)
        else:
            for s in SIDES:
                away = (g["ball_" + s] - g["pelvis"].translation).dot(d)
                if abs(away) > STEPS_LATERAL_RAIL:
                    centre[s] -= (abs(away) - STEPS_LATERAL_RAIL) * (1.0 if away > 0 else -1.0)
        max_reach = ik_constants()["MaxStretch"] - STEPS_REACH_MARGIN
    if steps and not lateral and not explicit and "flat_pelvis" not in SABOTAGE:
        # the rear foot's rail toward the pelvis: at its mid-stance he stood
        # with the hips 28.6 cm inside the support foot
        across = g["pelvis"].translation - g["ball_r"]
        across = across - d * across.dot(d)
        across.z = 0.0
        pull["r"] = across.normalized() * STEPS_RAIL_PULL
    flight = flight_window(beta, phase) if runner and lateral and not walk else None
    toward = -1.0 if "sway_away" in SABOTAGE else 1.0       # --bite "sway_away": the hips go off the foot he stands on
    plant = {s: {} for s in SIDES}

    def args(f, crouch=0.0):
        """What frame f is struck from: the feet, the hips, the spine's
        twist and the rolled planted feet to ground; `crouch` lowers the
        hips by that much before the feet are placed (the second pass)."""
        u = f / float(N)
        feet, grounded, again = {}, [], {}
        for s in SIDES:
            us = (u + phase[s]) % 1.0
            off, lift, down = walk_offset(us, beta, amp)
            if runner and not down and not walk:
                lift = lift_profile((us - beta) / (1.0 - beta))
            shift = d * (centre[s] + off) + pull[s] + Vector((0.0, 0.0, clear * lift))
            roll = 0.0
            if stance_fixed:
                # The foot rolls onto its ball as it goes behind the hip --
                # by where it is, not by its phase, so in Walk_Back the
                # roll is on at touchdown (he runs backward onto the ball
                # with the leg out behind him) and comes off as the foot
                # passes under him; sideways, as it goes far from the hip
                # either way (the trailing foot of the bound pushes off 54
                # cm out). A swinging foot follows the same rule and is
                # flat again by the time it is under him.
                ankle = g["ctrl_foot_" + s].translation + shift
                hip = g["hip_" + s]
                far = math.hypot(ankle.x - hip.x, ankle.y - hip.y) if lateral else (ankle.y - hip.y)
                roll = STEPS_ROLL * max(0.0, min(1.0, (far - STEPS_ROLL_FROM) / STEPS_ROLL_OVER))
            # the knee's pole from where the foot IS this frame, not where
            # the FK guard has it (solved on the guard's leg, the touchdown
            # knee sat 18.5 cm outside the foot's line: the guard's foot is
            # 20 cm behind the hip, the landing one 34 ahead)
            here = (g["ctrl_foot_" + s].translation + shift, g["ball_" + s] + shift) if (runner or explicit) else None
            feet[s] = (Matrix.Translation(shift) @ g["ctrl_foot_" + s],
                       knee_forward(s, g=g, at=here, track=track_of(shift) if c["guard"] in KNEE_TRACK_SETS else 0.0), roll)
            if man and roll > 0.0 and g.get("knee_pole") in ("foot", "track") and "no_repole" not in SABOTAGE:
                # ...and taken again once the foot is rolled and grounded (body_frame's repole)
                again[s] = knee_forward(s, g=g, track=track_of(shift))
            if down:
                plant[s][f] = (g["ball_" + s] + d * (centre[s] + off) + pull[s], roll)
                if stance_fixed and roll > 0.0:
                    grounded.append(s)
        # the browser's moving bob, 2.2 px, at its lowest under each foot's
        # mid-stance and highest in the air -- twice a cycle, as a running
        # body does -- and sinking from the stance, not rising over it, for
        # the reason the guard's breath does. 2.2 px from top to bottom, not
        # either way: the browser's bob is once a cycle, and doubled into
        # two a cycle at its full height it ran him in a squat over knees
        # the guard already bends (judged on the contact sheet).
        bob = -WALK_BOB_PX * PX * 0.5 * (1.0 + math.cos(4.0 * math.pi * (u - beta / 2.0)))
        if walk:
            # the walk tier's: highest over each mid-stance, WALK_TIER_BOB
            # lower between them, where both feet are down
            dip = STRIDE["walk"]["bob"] if steps and "nailed" not in SABOTAGE else own.get("bob", WALK_TIER_BOB)
            bob = -dip * 0.5 * (1.0 - math.cos(4.0 * math.pi * (u - beta / 2.0)))
        if low:
            bob -= low
        hips, twist = (0.0, 0.0, bob), None
        if walk:
            hips = (0.0, 0.0, bob - crouch)
        elif runner:
            sway = 0.0
            if not lateral and "flat_pelvis" not in SABOTAGE:
                # the weight over the support foot: toward the lead (his
                # left, +X) at its mid-stance, toward the rear at its own
                sway = toward * (STEPS_SWAY if steps else man["run"]["sway"]) * math.cos(2.0 * math.pi * (u - beta / 2.0))
            if flight and "dip_bound" not in SABOTAGE:
                # the sideways walk is a bound -- both feet off for 8 of 17
                # frames -- and its body dipped through the flight instead
                # of rising: the pelvis goes up over the standing height
                # while both feet are off, on one sin^2 (gentle at the
                # edges, where the crouch below is steepest; the bob is
                # within a millimetre of 0 at both edges of the flight)
                fp = (u - flight[0]) % 1.0
                if fp < flight[1]:
                    bob = (STEPS_BOUND_RISE if steps else man["rise"]) * math.sin(math.pi * fp / flight[1]) ** 2
            hips = (sway, 0.0, bob - crouch)
            if not lateral and "still_hips" not in SABOTAGE:
                # the hips turn with the stride -- more blade as the left
                # leg swings, less as the right does -- and spine_02 turns
                # it back, so the shoulders and the face stay on the
                # opponent (fk_body's head correction is on the sum, 0);
                # backing away it is the other way about (`way`)
                a = -way * (STEPS_HIP_TWIST if steps else man["run"]["hips"]) * math.cos(2.0 * math.pi * (u - (1.0 + beta) / 2.0))
                twist = {"pelvis": a, "spine_02": -a}
        elif explicit:
            hips = (0.0, 0.0, bob - crouch)
        swing, chest = None, 0.0
        if runner and "nailed" not in SABOTAGE:
            # --bite "nailed": the chest and the fists as they were, riding
            # the hips. Sideways there is less of it: the legs do not swing
            # fore and aft under him. (Saud's amounts are STRIDE's, every
            # other man's his own row of MEN_STEPS.)
            st, share = (STRIDE[tier] if steps else man[tier]), abs(d.y)
            some = 0.4 + 0.6 * share
            wave = way * math.cos(2.0 * math.pi * (u - (1.0 + beta) / 2.0))
            late = way * math.cos(2.0 * math.pi * (u - (1.0 + beta) / 2.0 - STRIDE_LAG))
            if explicit and not walk:
                share *= 0.4        # a run's diagonal: more, and the rear knee leaves its toes
            if explicit:
                hips = (toward * st["sway"] * share * math.cos(2.0 * math.pi * (u - beta / 2.0)), 0.0, hips[2])
            turn = twist["pelvis"] if twist else (-st["hips"] * share * wave if explicit else 0.0)
            chest = (-1.0 if "with_hips" in SABOTAGE else 1.0) * st["chest"] * some * wave      # --bite "with_hips": turned with the hips
            twist = {"pelvis": turn, "spine_02": -turn + 0.5 * chest, "spine_03": 0.5 * chest}
            sink = -st["drop"] * 0.5 * (1.0 - math.cos(4.0 * math.pi * (u - beta / 2.0 - STRIDE_LAG)))
            swing = {"r": Vector((0.0, -st["arm"] * some * late, sink)), "l": Vector((0.0, st["arm"] * some * late, sink))}
        return dict(feet=feet, hips=hips, twist=twist, grounded=grounded, swing=swing, chest=chest, repole=again)

    def strike(f, crouch=0.0, spin=None):
        """One frame; `crouch` lowers the hips by that much before the
        feet are placed (the second pass, below)."""
        a = args(f, crouch)
        loc, world, _fk, drop = body_frame(au, g, shouldered(aims, a["chest"], palms=steps), a["feet"], hips=a["hips"], settle=SIDES,
                                           twist=a["twist"], max_reach=max_reach, ground_soles=a["grounded"], spin=spin,
                                           hands=swung(a["swing"]), repole=a["repole"])
        return loc, world, drop, au.reach_drop, a["hips"][2]

    # the crouch spread (below) for Saud's loops, and for every set's walk
    # tier and diagonals
    spread_crouch = stance_fixed or explicit
    return dict(g=g, aims=aims, N=N, args=args, strike=strike, plant=plant, beta=beta, phase=phase, amp=amp,
                max_reach=max_reach, spread_crouch=spread_crouch, spread=spread, d=d)


# Each boss's own way of moving (2026-12-22, "make saud bosses hitting style
# and moving"), by his stance, so nobody else's walk can change: Saud's
# (mma) and the street men's (boxer) are not in it and were struck as before
# (the street men's own steps are MEN_STEPS', 2026-12-23).
#   AL-WAHSH (peekaboo): short steps close to the floor, down in the crouch.
#   AL-SAQR (the glove): light -- the feet up quick, the body riding up and
#     down on them.
#   ZAYOS (heavy): planted -- the feet wide and longer on the floor, barely
#     lifted, the body level.
# walk tier: `stride` m of floor a cycle, `duty` the share of it each foot is
# down, `clear` the swing's lift, `bob` how far he sinks between mid-stances,
# `low` how much lower he carries himself, `wide` how much further apart the
# feet stand. Run tier (its cycle is the browser's): `low` and `run_clear`.
BOSS_GAIT = {
    "peekaboo":  dict(stride=0.60, duty=0.55, clear=0.060, bob=0.006, low=0.035, wide=0.00, run_clear=0.08),
    "glove":     dict(stride=0.80, duty=0.56, clear=0.130, bob=0.024, low=0.000, wide=0.00, run_clear=0.13),
    "heavy":     dict(stride=0.80, duty=0.68, clear=0.055, bob=0.006, low=0.015, wide=0.06, run_clear=0.08),
}


def gait_of(c):
    """His own gait's numbers, or the shared ones for a stance without any."""
    return BOSS_GAIT.get(c.get("guard"), {})


# Every man's steps (2026-12-23, "improve motion" / "improve moving"). Until
# then a runner's legs were Saud's alone (STEPS_SETS, above) and so was a body
# that walks with them (STRIDE). Measured on the 64 other walks and runs as
# they shipped, their FBX read back: a knee locked at 3 degrees on every
# stride of every man's run and of the street men's, AL-SAQR's and ZAYOS's
# walk (the leg at 0.9996 of its length); the hips fell 4-14 cm in ONE frame
# of every straight and sideways run (the diagonals 2.5), wherever a planted
# foot went out of reach (the settle took all of it out of the hips on that
# frame alone); and from the hips up nobody
# moved -- 0.0 cm of sway, 0.0 degrees of the shoulders, 0.0 cm of a fist.
#
# Each of them now has (a) the runner's legs -- the reach held under
# MaxStretch with the crouch that costs spread over the cycle, the feet
# landing under him, the foot rolled onto its ball as it goes behind him, the
# knee's pole from where the foot is, a sideways bound that rises where the
# legs leave it room -- and (b)
# his own way of carrying himself over them, a row here:
#   sway   m, the hips over the support foot (amplitude: each way)
#   hips   rad, the pelvis turning with the stride
#   chest  rad, the shoulders turning against it
#   arm    m, each fist fore and aft, against the leg on its side
#   drop   m, the fists sinking twice a cycle
#   rise   m, what the pelvis asks to go up in the middle of a sideways bound; the crouch the landing
#          legs cost is spread over the cycle after it and takes some or all of it back: the street men
#          get about 0.4 cm of their 4, AL-WAHSH 1.6-1.9 of 2, ZAYOS 1.5 of 1.5, and AL-SAQR, at 446
#          cm/s sideways, none of any (he runs sideways 9-26 cm under his stance), so his row asks for none
#   clear  m, the run's swing lift, for a man with no run_clear of his own (BOSS_GAIT)
#   want   what the baked bones must show forward and back, each (least, most
#          or None): the hips' sway cm, the shoulders' turn degrees, each
#          fist's travel cm (men_steps_check) -- close enough round his own
#          that no other man's row passes for it (tried, all 24 swaps)
# The street men (boxer): ordinary men running -- looser than a trained
# man, the shoulders rolling more than Saud's. AL-WAHSH (peekaboo): the
# peek-a-boo's roll, the shoulders going round over low steps (short ones at a
# walk) with the fists kept at the cheekbones. AL-SAQR (kickboxer): light and upright, the hips
# doing the turning. ZAYOS (heavy): his weight going from foot to foot over a
# wide base, slow shoulders, the arms nearly still.
MEN_STEPS = {
    "boxer":     dict(clear=0.22, rise=0.040, want=((5.0, None), (5.5, None), (8.0, None)),
                      run=dict(sway=0.034, hips=0.050, chest=0.065, arm=0.050, drop=0.020),
                      walk=dict(sway=0.026, hips=0.045, chest=0.052, arm=0.040, drop=0.016)),
    "peekaboo":  dict(rise=0.020, want=((5.0, None), (6.0, None), (2.0, 5.0)),
                      run=dict(sway=0.040, hips=0.040, chest=0.080, arm=0.014, drop=0.006),
                      walk=dict(sway=0.034, hips=0.035, chest=0.072, arm=0.012, drop=0.005)),
    "glove":     dict(rise=0.0, want=((2.8, 5.0), (3.0, None), (4.0, None)),
                      run=dict(sway=0.024, hips=0.055, chest=0.045, arm=0.034, drop=0.014),
                      walk=dict(sway=0.019, hips=0.048, chest=0.036, arm=0.028, drop=0.012)),
    "heavy":     dict(rise=0.015, want=((8.5, None), (4.0, None), (2.5, None)),
                      run=dict(sway=0.052, hips=0.030, chest=0.052, arm=0.022, drop=0.012),
                      walk=dict(sway=0.046, hips=0.028, chest=0.046, arm=0.020, drop=0.010)),
}


assert set(MEN_STEPS) == {"boxer"} | (set(GUARD_OF.values()) - STEPS_SETS), "every stance but Saud's has its row in MEN_STEPS"


def man_steps(c):
    """MEN_STEPS' row for the clip's stance -- or None: for Saud, whose steps
    are the runner's own (STEPS_SETS), and under --bite "men_stiff" (every
    other man as he was: only his legs walking, and no reach held on them).
    --bite "men_same" walks every man with AL-SAQR's carriage, the lightest."""
    if c.get("guard") in STEPS_SETS or "men_stiff" in SABOTAGE:
        return None
    row = MEN_STEPS.get(c.get("guard"))
    if row and "men_same" in SABOTAGE:
        row = dict(row, run=MEN_STEPS["glove"]["run"], walk=MEN_STEPS["glove"]["walk"])
    return row


def walk_passes(plan_):
    """The two passes a loop is struck in (author_walk): the first strikes
    every frame and learns the ceiling settle and the reach cap put on the
    hips; the second strikes every frame again under one curve that climbs
    or falls no faster than STEPS_CROUCH_SLOPE. Returns (out, crouch per
    frame, info)."""
    N, strike = plan_["N"], plan_["strike"]
    out = [strike(f) for f in range(N)]
    drops = [o[2] for o in out]
    # the reach cap's count is the FIRST pass's: the second pass strikes
    # every frame with the crouch already under it, so the cap has nothing
    # left to do there and read "0 frames" by construction
    capped = [o[3] for o in out]
    info = dict(reach_cap=(sum(1 for x in capped if x > 0.0005), max(capped) * 100.0),
                settled_cm=max(drops) * 100.0)
    crouch = [0.0] * N
    if plan_["spread_crouch"] and max(drops) > 0.001:
        # The crouch, spread: where a planted foot is out of the capped
        # reach settle brought the hips down on that frame alone -- the
        # sideways bound's far foot cost 5-10 cm in one frame. Each frame's
        # ceiling is known now (the height it was struck at, less what
        # settle took); the hips follow the highest curve under every
        # ceiling that climbs or falls no faster than STEPS_CROUCH_SLOPE a
        # frame, and every frame is struck again.
        cap = [o[4] - o[2] for o in out]
        z = [min(cap[k] + STEPS_CROUCH_SLOPE * min((f - k) % N, (k - f) % N) for k in range(N)) for f in range(N)]
        # the crouch is the first pass's hips over the curve (on the second
        # pass the hips ARE the curve, and it read 0.0 by construction)
        info["crouch_cm"] = max(o[4] - zf for o, zf in zip(out, z)) * 100.0
        crouch = [out[f][4] - z[f] for f in range(N)]
        out = [strike(f, crouch[f]) for f in range(N)]
        after = [o[3] for o in out]
        info["reach_cap_after"] = (sum(1 for x in after if x > 0.0005), max(after) * 100.0)
        info["settled_cm"] = max(o[2] for o in out) * 100.0
    return out, crouch, info


def author_walk(au, c, S):
    p = walk_plan(au, c, S)
    out, _crouch, info = walk_passes(p)
    frames = [(o[0], o[1]) for o in out]
    c["plant"] = p["plant"]
    c["gait"] = dict(duty=p["beta"], lag=p["phase"], stride_cm=p["amp"] * 100.0, spread_cm=p["spread"] * 100.0)
    c["stand_z"] = p["g"]["pelvis"].translation.z + p["g"]["dz"]
    c["reach_cap"] = info["reach_cap"]
    c["settled_cm"] = info["settled_cm"]
    for k in ("crouch_cm", "reach_cap_after"):
        if k in info:
            c[k] = info[k]
    return frames


# ------------------------------------------------------------- the turns
def turn_schedule(name, N):
    """A turn's steps (2026-10-04): (side, lift-off frame, landing frame,
    the foot's spot from, to) -- a spot is its guard spot turned that many
    degrees about the root -- and the frame the body's turn is done by.
    The foot on the side he turns to goes first (turning left the lead
    foot would otherwise be left behind across his front); Turn_180 goes
    round to his right in three steps, the rear foot half way, the lead
    foot all the way, the rear foot home."""
    a = TURN_DEG[name]
    first, second = ("l", "r") if a > 0 else ("r", "l")
    if abs(a) < 135.0:
        done = N - 4
        h = done // 2
        return [(first, 1, h + 1, -a, 0.0), (second, h + 1, done, -a, 0.0)], done
    done = N - 4
    k = done // 3
    return [(first, 1, k + 1, -a, -a / 2.0), (second, k + 1, 2 * k + 2, -a, 0.0),
            (first, 2 * k + 2, done, -a / 2.0, 0.0)], done


def foot_spot(f, sched, side):
    """Where foot `side` is on frame f: (its spot's angle about the root,
    degrees; how far through a step it is, 0..1, or None when planted)."""
    ang = None
    for s, f0, f1, a0, a1 in sched:
        if s != side:
            continue
        if ang is None:
            ang = a0
        if f < f0:
            return ang, None
        if f <= f1:
            w = (f - f0) / float(f1 - f0)
            if w <= 0.0 or w >= 1.0:
                return (a0 if w <= 0.0 else a1), None
            return a0 + (a1 - a0) * ease(w), w
        ang = a1
    return ang, None


def turn_foot(g, s, dev, rel_yaw, lift):
    """The foot control and the ball, in the body's own frame, of a foot
    whose spot is its guard spot turned `dev` radians about the root and
    whose own yaw is the guard's turned `rel_yaw` about its ball."""
    from mathutils import Matrix, Vector
    b = g["ball_" + s]
    at = Matrix.Rotation(dev, 4, "Z") @ Vector((b.x, b.y, b.z))
    m = (Matrix.Translation(Vector((at.x, at.y, b.z + lift))) @ Matrix.Rotation(rel_yaw, 4, "Z") @
         Matrix.Translation(-Vector((b.x, b.y, b.z))) @ g["ctrl_foot_" + s])
    return m, Vector((at.x, at.y, b.z + lift))


def author_turn(au, c, S):
    """Turn_L90 / Turn_R90 / Turn_180 (2026-10-04): in place, from the
    guard. The body starts turned back by the turn about the root (the game
    snaps his facing to the wish as the clip starts, so the first frame is
    where he stood) and comes round on the browser's ease to face the root's
    facing by `done`, the feet stepping round in turn_schedule's order --
    each foot's spot turned about the root, a planted foot pivoting on its
    ball by TURN_FOLLOW of the body's turn over it -- and the last frames
    are the guard. --bite "turn_still": the body never turns; "turn_short":
    the last step lands 25 degrees short and the body stays there."""
    from mathutils import Vector, Matrix
    guard, _ = S["Guard"]
    aims = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims)
    N = c["frames"]
    sched, done = turn_schedule(c["move"], N)
    A = TURN_DEG[c["move"]]
    if "turn_still" in SABOTAGE:
        A = 0.0
        sched = [(s, f0, f1, 0.0, 0.0) for s, f0, f1, _a0, _a1 in sched]
    short = 25.0 * (1.0 if A > 0 else -1.0) if "turn_short" in SABOTAGE else 0.0
    if short:
        sched = [(s, f0, f1, a0, (a1 - short if a1 == 0.0 else a1)) for s, f0, f1, a0, a1 in sched]
    steps = c["guard"] in STEPS_SETS
    max_reach = (ik_constants()["MaxStretch"] - STEPS_REACH_MARGIN) if steps else None
    frames, plant = [], {s: {} for s in SIDES}
    for f in range(N):
        th = -A * (1.0 - ease(min(1.0, f / float(done)))) - short
        feet, planted = {}, []
        for s in SIDES:
            ang, w = foot_spot(f, sched, s)
            dev = math.radians(ang - th)
            lift = TURN_LIFT * math.sin(math.pi * w) if w is not None else 0.0
            m, ball = turn_foot(g, s, dev, (1.0 - TURN_FOLLOW) * dev, lift)
            shift = ball - g["ball_" + s]
            here = (m.translation.copy(), ball)
            feet[s] = (m, knee_forward(s, g=g, at=here, track=track_of(shift) if c["guard"] in KNEE_TRACK_SETS else 0.0), 0.0)
            if w is None:
                planted.append(s)
                b = g["ball_" + s]
                plant[s][f] = (Matrix.Rotation(math.radians(ang), 4, "Z") @ Vector((b.x, b.y, b.z)), 0.0)
        loc, world, _fk, _d = body_frame(au, g, aims, feet, settle=planted, max_reach=max_reach,
                                         spin=((0.0, 0.0), math.radians(th)))
        frames.append((loc, world))
    c["plant"] = plant
    c["turn_steps"] = [(s, f0, f1) for s, f0, f1, _a, _b in sched]
    return frames


# The pivot's two run frames: it starts on Run_Fwd's PIVOT_FROM turned 180
# degrees (the left foot landing as he runs the old way) and ends on its
# PIVOT_TO (the right foot under him pushing off, the left swinging through),
# so the run carries on from there in its own phase.
PIVOT_FROM, PIVOT_TO = 0, 12
PIVOT_PLANT_R, PIVOT_LIFT_L = 6, 7       # the right foot lands, the left lifts (frames)
PIVOT_DIP = 0.03                         # m: the hips sink this much over the plant


def author_pivot(au, c, S):
    """Pivot_180 (2026-10-04), the run tier's reversal: from Run_Fwd facing
    back (the body turned 180 about the root -- the game snaps his facing
    as it starts), the landing left foot plants and he turns round to his
    right over it, pivoting on its ball; the right foot comes round and
    lands under him at Run_Fwd's PIVOT_TO spot, the left lifts and swings
    through, and the last frame IS Run_Fwd's PIVOT_TO -- the push-off into
    the run's own phase. Both end frames are struck by the run's own plan
    (walk_plan), so they are its frames to the bit. --bite "pivot_still":
    the body never turns; "pivot_off": it ends on another run frame;
    "pivot_snap": the hips take the whole of the plant on its own frames."""
    from mathutils import Vector, Matrix
    run = dict(c, move="Run_Fwd", name=c["name"].replace("Pivot_180", "Run_Fwd"), kind="walk", dir="Fwd",
               tier="run", loop=True, frames=int(round(2.0 * math.pi / WALK_RATE * FPS)))
    p = walk_plan(au, run, S)
    _out, crouch, _info = walk_passes(p)
    g, aims = p["g"], p["aims"]
    # --bite "pivot_off": the pivot ends on another of the run's frames than
    # the one it says it hands over on
    to = PIVOT_TO - 3 if "pivot_off" in SABOTAGE else PIVOT_TO
    a0, a1 = p["args"](PIVOT_FROM, crouch[PIVOT_FROM]), p["args"](to, crouch[to])
    assert PIVOT_FROM in p["plant"]["l"] and to in p["plant"]["r"], "the pivot's run frames are not left-down / right-down"
    N = c["frames"]
    th0 = -TURN_DEG[c["move"]] if "pivot_still" not in SABOTAGE else 0.0
    done = N - 2
    k = TURN_FOLLOW
    steps = c["guard"] in STEPS_SETS or man_steps(c) is not None
    max_reach = (ik_constants()["MaxStretch"] - STEPS_REACH_MARGIN) if steps else None

    def ball_of(a, s):
        return a["feet"][s][0].translation - g["ctrl_foot_" + s].translation + g["ball_" + s]

    def rot(deg, v):
        return Matrix.Rotation(math.radians(deg), 4, "Z") @ Vector((v.x, v.y, v.z))

    def foot(s, ball, yaw):
        """the foot control with its ball at `ball` (body frame) and its yaw
        turned `yaw` degrees from the guard's about the ball"""
        b = g["ball_" + s]
        return (Matrix.Translation(ball) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @
                Matrix.Translation(-Vector((b.x, b.y, b.z))) @ g["ctrl_foot_" + s])
    A = rot(th0, ball_of(a0, "l"))                  # the left ball's world spot from the first frame
    C = ball_of(a1, "r")                            # the right's, where the run has it at PIVOT_TO
    theta = [th0 * (1.0 - ease(min(1.0, f / float(done)))) for f in range(N)]
    plant = {s: {} for s in SIDES}

    def strike(f, sink=0.0):
        """One frame, as walk_plan's own strike gives it; `sink` lowers the
        hips by that much before the feet are placed (the second pass)."""
        th = theta[f]
        if f == 0:
            plant["l"][f] = (A.copy(), a0["feet"]["l"][2])
            return p["strike"](PIVOT_FROM, crouch[PIVOT_FROM], spin=((0.0, 0.0), math.radians(th)))
        if f == N - 1:
            plant["r"][f] = (C.copy(), a1["feet"]["r"][2])
            return p["strike"](to, crouch[to])
        feet, planted = {}, []
        # the left: planted where it landed, pivoting on its ball by
        # TURN_FOLLOW of the body's turn, then swung through to the run's
        if f <= PIVOT_LIFT_L:
            lb, ly, ll = rot(-th, A), (1.0 - k) * (th0 - th), None
        else:
            w = (f - PIVOT_LIFT_L) / float(N - 1 - PIVOT_LIFT_L)
            b0, y0 = rot(-theta[PIVOT_LIFT_L], A), (1.0 - k) * (th0 - theta[PIVOT_LIFT_L])
            lb, ly, ll = b0.lerp(ball_of(a1, "l"), ease(w)), y0 * (1.0 - ease(w)), w
        # the right: swung on from the run's first frame to land at the
        # run's PIVOT_TO spot, then planted there, pivoting the same way
        if f >= PIVOT_PLANT_R:
            rb, ry, rl = rot(-th, C), -(1.0 - k) * th, None
        else:
            w = f / float(PIVOT_PLANT_R)
            b1, y1 = rot(-theta[PIVOT_PLANT_R], C), -(1.0 - k) * theta[PIVOT_PLANT_R]
            rb, ry, rl = ball_of(a0, "r").lerp(b1, ease(w)), y1 * ease(w), w
        for s, ball, yaw, w in (("l", lb, ly, ll), ("r", rb, ry, rl)):
            if w is not None:
                ball = ball + Vector((0.0, 0.0, TURN_LIFT * math.sin(math.pi * w)))
            m = foot(s, ball, yaw)
            here = (m.translation.copy(), ball)
            feet[s] = (m, knee_forward(s, g=g, at=here, track=track_of(ball - g["ball_" + s]) if c["guard"] in KNEE_TRACK_SETS else 0.0), 0.0)
            if w is None:
                planted.append(s)
                plant[s][f] = ((A if s == "l" else C).copy(), 0.0)
        u = f / float(N - 1)
        hips = tuple(a0["hips"][i] + (a1["hips"][i] - a0["hips"][i]) * u for i in range(3))
        hips = (hips[0], hips[1], hips[2] - PIVOT_DIP * math.sin(math.pi * u) - sink)
        tw = None
        if a0["twist"] or a1["twist"]:
            keys = set(a0["twist"] or {}) | set(a1["twist"] or {})
            tw = {n: (a0["twist"] or {}).get(n, 0.0) * (1.0 - u) + (a1["twist"] or {}).get(n, 0.0) * u for n in keys}
        sw = {s: a0["swing"][s].lerp(a1["swing"][s], u) for s in SIDES} if a0["swing"] else None
        ch = a0["chest"] * (1.0 - u) + a1["chest"] * u
        loc, world, _fk, drop = body_frame(au, g, shouldered(aims, ch, palms=c["guard"] in STEPS_SETS), feet, hips=hips, twist=tw, settle=planted,
                                           max_reach=max_reach, hands=swung(sw),
                                           spin=((0.0, 0.0), math.radians(th)))
        return loc, world, drop, au.reach_drop, hips[2]

    # The hips go down into the plant and up out of it (2026-12-23). His feet
    # are far apart between the right's landing and the left's lift, and inside
    # the runner's reach that costs the hips 4-13 cm: taken on those two frames
    # alone he fell and popped up 9.1 cm in one frame on the street men, 12.0
    # on AL-SAQR. As in walk_passes, every frame's ceiling is learnt first and
    # the hips then follow one curve under all of them, rounded at the bottom;
    # its two ends are the run's own frames, so it is as steep as coming back
    # up to them asks.
    out = [strike(f) for f in range(N)]
    cap = [o[4] - o[2] for o in out]
    if "pivot_snap" not in SABOTAGE:
        far = [0.0, 0.6] + [d - 0.5 for d in range(2, N)]
        slope = max([STEPS_CROUCH_SLOPE] + [(cap[e] - cap[f]) / far[abs(e - f)] for e in (0, N - 1) for f in range(1, N - 1)])
        curve = [min(cap[k] + slope * far[abs(f - k)] for k in range(N)) for f in range(N)]
        if any(c1 - c2 > 1e-4 for c1, c2 in zip(cap, curve)):
            out = [strike(f, z[4] - low) if z[4] - low > 1e-4 else z for f, (z, low) in enumerate(zip(out, curve))]
        c["settled_cm"] = max(o[2] for o in out) * 100.0
    frames = [(o[0], o[1]) for o in out]
    c["plant"] = plant
    c["pivot_run"] = (PIVOT_FROM, PIVOT_TO)
    return frames


def author_dash(au, c, S):
    """The engine launches him along the stick and holds the state 0.24 s;
    the clip is the body doing it on the spot: a dip to load, both feet off
    the floor with the leading one reaching and the other trailing, the
    body leaning into the heading, and the catch back into the guard."""
    from mathutils import Vector, Matrix
    guard, _ = S["Guard"]
    aims = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims)
    d = Vector(DIRS[c["dir"]])
    lead = {"Fwd": "l", "Back": "r", "Left": "l", "Right": "r"}[c["dir"]]
    N = c["frames"]
    # Saud's dash leaves the floor (STEPS_SETS, 2026-09-30): measured, all
    # four had both soles down on frames 0-1 and 5-6 -- 4 of 7, 0.13 s --
    # while the engine's LaunchCharacter moves the capsule; the lead foot
    # reached 9.9 cm, the pelvis dipped and peaked 2.5 cm over the guard, and
    # the lean into the heading arrived as 3 degrees (Back leaned LESS
    # forward, never into its heading). Frame 0 is the guard (the load, both
    # planted), frames 1-5 are in the air on one half sine, frame 6 is the
    # catch, the guard again; the lean is the hips tilted into the heading,
    # one to one, as the sideways lean always was. The Street set's dashes
    # (the boxer's guard; no street man ever dashes) keep the old curve.
    steps = c["guard"] in STEPS_SETS and "feet_down_dash" not in SABOTAGE
    # SaudIK.h is read once a clip, not once a frame
    max_reach = (ik_constants()["MaxStretch"] - STEPS_REACH_MARGIN) if steps else None
    frames, plant, capped = [], {s: {} for s in SIDES}, []
    for f in range(N):
        u = f / float(N - 1)
        if steps:
            air = math.sin(math.pi * u)
            hips = d * (DASH_ALONG * air) + Vector((0.0, 0.0, DASH_RISE * air))
            into = DASH_INTO * air
            lean, tilt = 0.0, -into * -d.y     # body_frame's tilt is + back: forward (-Y) tilts in, back tilts away
            side = into * d.x                  # toward his left leans left
        else:
            load, air, land = bump(u, 0.0, 0.22, 0.45), bump(u, 0.22, 0.52, 0.82), bump(u, 0.70, 0.86, 1.0)
            hips = d * (0.05 * air) + Vector((0.0, 0.0, -0.05 * load + 0.025 * air - 0.035 * land))
            into = 0.14 * bump(u, 0.0, 0.40, 1.0)
            lean, tilt = into * -d.y, 0.0      # forward (-Y) leans in, back leans away
            side = into * d.x                  # toward his left leans left
        feet = {}
        for s in SIDES:
            if steps:
                reach = DASH_REACH["lead" if s == lead else "trail"]
                up = DASH_UP
            else:
                reach = 0.10 if s == lead else -0.07
                up = 0.07 if s == lead else 0.05
            shift = d * (reach * air) + Vector((0.0, 0.0, up * air))
            here = (g["ctrl_foot_" + s].translation + shift, g["ball_" + s] + shift) if steps else None
            feet[s] = (Matrix.Translation(shift) @ g["ctrl_foot_" + s],
                       knee_forward(s, g=g, at=here, track=track_of(shift) if c["guard"] in KNEE_TRACK_SETS else 0.0), 0.0)
            if air < 1e-6:
                plant[s][f] = (g["ball_" + s].copy(), 0.0)
        # the arms ride the body's tilt (hands up, as in the guard, in the
        # HEAD's frame, which is where hands_check reads them: held to their
        # world aims through a 10 degree forward tilt, the lead fist of the
        # 09-30 guard -- 3 cm over the eye line in the head frame -- read +9
        # against the check's +5, on Dash_Fwd frame 4) -- and only the PALMS
        # are held to their world aims through a forward or backward tilt:
        # tilted with the body they turned 10 degrees away from him (0.67
        # toward him against hands_check's 0.72). Through the side tilt
        # everything rides the body, as it always did: re-aimed there, the
        # left elbow read 1 cm outside its shoulder in the rolled head frame.
        arms = {n: aims[n] for n in ("palm_l", "palm_r") if n in aims} if steps and abs(d.y) > 0.5 else None
        loc, world, _fk, _d = body_frame(au, g, aims, feet, lean=lean, tilt=tilt, side_tilt=side,
                                         hips=tuple(hips), settle=SIDES if steps else [s for s in SIDES if air < 1e-6],
                                         post_aims=arms, max_reach=max_reach)
        frames.append((loc, world))
        capped.append(au.reach_drop if steps else 0.0)
    c["plant"] = plant
    c["lead"] = lead
    c["reach_cap"] = (sum(1 for x in capped if x > 0.0005), max(capped) * 100.0)
    return frames


# A strike that leans in leans the chest at least this much further than the
# guard already has it (degrees, spine_03 toward where the chest faces), at
# contact. Measured 2026-09-28 over all five sets' Jab, Cross, Hook and Knee:
# 12.7 at the least (AL-WAHSH's jab, whose peek-a-boo guard already holds
# the jab's chest aim) to 28-31 (the crosses); Saud's 18.6-28.0. With the
# strikes' torso aims absolute again (--bite "abs_torso") Saud's jab adds
# 2.6, his hook 4.7 and his knee 4.9 (his cross 9.2). 8 sits between: the
# sabotage's jab 5.4 under it, the clean's least 4.7 over. The check first
# written for this -- no less than the guard's lean less 3 degrees -- did not
# bite: the browser's lean, added on top, keeps even the sabotaged jab's
# chest 2.6 degrees over its guard.
LEAN_IN = 8.0

BLOCK_FWD = 0.19      # the block's wrists, in front of the head joint
BLOCK_CLEAR = 0.14    # the least any knuckle stands in front of it (the brow is 10 cm)


def author_block(au, c, S):
    """index.html:1506: arms higher and tighter, lean 0.16, the hip 3 px
    lower. The browser draws the arms up; the rig can say exactly where:
    both fists at the forehead, a hand's width apart, elbows down in front
    of the ribs -- the guard a hook or a straight meets."""
    g, tuck, fist, elbow = block_parts(au, c, S)
    N = c["frames"]
    frames, plant = [], {s: {} for s in SIDES}
    # the Block itself, with nothing alive in it: what its first frame has to
    # be (stance_alive_check), and where its collarbones are -- they ride
    # the Block's lean in every stance that aims none
    body_frame(au, g, tuck, planted_feet(g), lean=BLOCK_LEAN, hips=block_hips(0.0), hands={s: fist(s) for s in SIDES},
               hand_poles={s: elbow(s) for s in SIDES}, settle=SIDES)
    c["neutral"] = stance_read(au.rig)
    clav = {s: tuple((au.pb["clavicle_" + s].tail - au.pb["clavicle_" + s].head).normalized()) for s in SIDES}
    for f in range(N):
        ph = 2.0 * math.pi * f / float(N)
        # over the hips he is alive, as in the Guard (GUARD_LIFE, 2026-12-23)
        live = stance_life(au, c, "block", ph, clav)
        loc, world, _fk, _d = body_frame(au, g, live["aims"](tuck) if live else tuck, planted_feet(g), lean=BLOCK_LEAN, hips=block_hips(ph),
                                         hands={s: fist(s, tuple(live["fist"][s]) if live else None) for s in SIDES},
                                         hand_poles={s: elbow(s) for s in SIDES}, settle=SIDES)
        frames.append((loc, world))
        for s in SIDES:
            plant[s][f] = (g["ball_" + s].copy(), 0.0)
    c["plant"] = plant
    return frames


def block_hips(ph):
    """The Block's hips at phase `ph` of its breath, radians (0 is its first frame)."""
    return (math.cos(ph) * 0.6 * PX, 0.0, -BLOCK_HIP_PX * PX + (math.sin(ph) - 1.0) * IDLE_PX * PX)


def block_parts(au, c, S):
    """The Block's pose in parts, for author_block and for whatever else
    stands in it (motion_guard's gives and the parry, 2026-12-23): the guard
    captured, the tucked aims, and where a fist and an elbow go as functions
    of the frame's FK read. `fist(s, d)` and `elbow(s, d)`: `d` moves that
    one from where the Block has it, metres, in the world's axes (his front
    is -Y, his left +X); `fist(s, d, yaw)` also turns the hand about the
    vertical, radians, + bringing the lead palm round to face his right."""
    from mathutils import Vector, Matrix
    guard, _ = S["Guard"]
    aims = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims)
    # The wrists straight -- the knuckles on up the forearm's line, which
    # leans back toward the forehead here (measured, the guard's hand aims
    # left each wrist bent 40 degrees in the block) -- and the palms to the
    # face, the backs of the hands to the blow.
    #
    # Out in FRONT of the forehead (the scan, 2026-09-28): the wrist was
    # 11 cm in front of the head joint and the hand leant back 34 degrees
    # from it, so the knuckles stood 4.9 cm in front of a joint the brow is
    # 10 cm in front of -- both fists sunk into his forehead in every
    # Block. The wrist is BLOCK_FWD out now and the hand near upright.
    tuck = dict(aims, neck_01=(0.0, -0.16, 0.99), head=(0.0, -0.22, 0.975),
                hand_l=(-0.07, 0.22, 0.97), hand_r=(0.07, 0.22, 0.97),
                palm_l=(-0.30, 0.95, 0.0), palm_r=(0.30, 0.95, 0.0))
    if GL.is_glove(c):                  # no fists to put up: the glove tips forward over his face
        tuck = GL.block_aims(tuck)
    side = {"l": 1.0, "r": -1.0}

    def fist(s, d=None, yaw=0.0):
        def at(fk, s=s):
            m = fk["hand_" + s].copy()
            if yaw:
                m = Matrix.Rotation(yaw, 4, "Z") @ m
            m.translation = fk["head"] + Vector((0.075 * side[s], -(0.11 if "block_in" in SABOTAGE else BLOCK_FWD), 0.03))
            if d is not None:
                m.translation = m.translation + Vector(d)
            return m
        return at

    def elbow(s, d=None):
        if d is None:
            return lambda fk, s=s: fk["sh_" + s] + Vector((0.10 * side[s], -0.30, -0.60))
        return lambda fk, s=s: fk["sh_" + s] + Vector((0.10 * side[s], -0.30, -0.60)) + Vector(d)
    return g, tuck, fist, elbow


# index.html:1511: the arms thrown, [-0.5,-0.5] and [-0.9,-0.4] against the
# guard's folded-up pair -- back and down, loose. And the head goes back
# further than the chest does.
HIT_AIMS = dict(upperarm_l=(0.46, 0.20, -0.86), lowerarm_l=(0.30, -0.30, -0.90), hand_l=(0.25, -0.35, -0.90),
                upperarm_r=(-0.46, 0.20, -0.86), lowerarm_r=(-0.30, -0.30, -0.90), hand_r=(-0.25, -0.35, -0.90),
                neck_01=(0.0, 0.10, 0.99), head=(0.0, 0.22, 0.975))


def author_hit(au, c, S):
    """index.html:1509-1511, exactly: hk = clamp(hitT / 0.28) with hitT
    counting down from the state's own length, so a light hit starts at
    0.79 of the recoil and a heavy one at all of it; lean back hk * 0.5,
    the hip hk * 4 px lower. The browser snaps to it; here it takes the
    first 50 ms, because a head that teleports is not a head that was hit.
    The feet stay: the engine's knockback moves the man."""
    guard, _ = S["Guard"]
    aims_g = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims_g)
    dur = c["seconds"]
    frames, plant = [], {s: {} for s in SIDES}
    for f in range(c["frames"]):
        t = f / float(FPS)
        hk = min(1.0, max(0.0, (dur - t) / HIT_SPAN)) * ease(min(1.0, t / 0.05))
        # the arms after the body (motion_hits.arm_env, 2026-12-22), to the
        # same throw: they used to be all the way out with it in 50 ms
        T = (c["frames"] - 1) / float(FPS)
        ka = hk if "arms_snap" in SABOTAGE else H.ARM_THROW * min(1.0, dur / HIT_SPAN) * H.arm_env(t, T)
        kh = H.hang(t, T)
        H.rest_hands(au, g, aims_g)
        aims = aims_at(aims_g, {n: v for n, v in HIT_AIMS.items() if n not in H.THROWN}, hk, 1.0)
        aims = aims_at(aims, {n: v for n, v in HIT_AIMS.items() if n in H.THROWN}, ka, 1.0)

        def hand(fk, s, kh=kh):
            m = fk["hand_" + s].copy()
            m.translation = H.hung(g, s, kh, m.translation)
            return m
        loc, world, _fk, _d = body_frame(au, g, aims, planted_feet(g), lean=-HIT_LEAN * hk,
                                         hips=(0.0, 0.03 * hk, -HIT_HIP_PX * PX * hk),
                                         hands={s: (lambda fk, s=s: hand(fk, s)) for s in SIDES}, settle=SIDES)
        frames.append((loc, world))
        for s in SIDES:
            plant[s][f] = (g["ball_" + s].copy(), 0.0)
    c["plant"] = plant
    return frames


def down_keys(g):
    """Down: he sits down and back onto the floor and ends propped on his
    hands, the torso back DOWN_TILT from upright -- the browser's end angle.
    The lead foot stays where it stood; the rear one slides in beside it,
    because a man who sits straight back cannot leave a foot behind him.
    Heights are the pelvis's own above the floor; gz is where the guard
    stands it once grounded."""
    gz = g["pelvis"].translation.z + g["dz"]
    return [(0.00, dict(pz=gz, py=0.00, tilt=0.00, rear=0.0, hand=0.0, look=0.0)),
            (0.20, dict(pz=gz - 0.10, py=0.06, tilt=0.30, rear=0.0, hand=0.0, look=0.3)),
            (0.45, dict(pz=0.32, py=0.30, tilt=0.55, rear=1.0, hand=0.3, look=0.6)),
            (0.72, dict(pz=0.14, py=0.46, tilt=1.10, rear=1.0, hand=0.9, look=1.0)),
            (1.00, dict(pz=(0.02 if "sink" in SABOTAGE else 0.12), py=0.50, tilt=DOWN_TILT,
                        rear=1.0, hand=1.0, look=1.0))]


def getup_keys(g):
    """GetUp: from exactly where Down left him -- sit up, pull the rear foot
    back under the hips on the hands' push, rise leaning forward over the
    feet, and stand into the guard. 0.6 s, because that is the mercy the
    engine gives a man getting up (FighterBase.cpp: "brief mercy on getting
    up"); after it he can be hit, so after it he is standing."""
    end = dict(down_keys(g)[-1][1])
    if "getup" in SABOTAGE:
        end["tilt"] += 0.3
    gz = g["pelvis"].translation.z + g["dz"]
    return [(0.00, end),
            (0.30, dict(pz=0.16, py=0.42, tilt=0.45, rear=1.0, hand=1.0, look=0.8)),
            (0.62, dict(pz=0.55, py=0.14, tilt=-0.30, rear=0.0, hand=0.2, look=0.3)),
            (1.00, dict(pz=gz, py=0.00, tilt=0.00, rear=0.0, hand=0.0, look=0.0))]


def keyed(keys, u):
    for (u0, p0), (u1, p1) in zip(keys, keys[1:]):
        if u <= u1 or u1 == keys[-1][0]:
            w = ease((u - u0) / (u1 - u0)) if u1 > u0 else 1.0
            w = max(0.0, min(1.0, w))
            return {k: p0[k] + (p1[k] - p0[k]) * w for k in p0}
    return dict(keys[-1][1])


def author_floor(au, c, S, keys_of):
    """Down and GetUp, one mechanism: keyed hips (height, how far back, how
    far tipped), the lead foot planted where it stood, the rear foot slid
    between its guard spot and the lead's side, the hands pressed to two
    fixed points on the floor behind the hips, and the head brought back
    to looking forward as the torso goes back."""
    guard, _ = S["Guard"]
    aims = aims_at(guard, guard, 0.0, c["stance"])
    g = au.capture_guard(aims)
    keys = keys_of(g)
    if GL.is_glove(c):
        keys = GL.floor_keys(keys)
    N = c["frames"]
    frames, plant = [], {s: {} for s in SIDES}
    for f in range(N):
        u = f / float(N - 1)
        p = keyed(keys, u)
        prev = keyed(keys, max(0.0, u - 1.0 / (N - 1)))
        loc, world, moving_rear = floor_frame(au, g, aims, p, prev)
        frames.append((loc, world))
        plant["l"][f] = (g["ball_l"].copy(), 0.0)
        if not moving_rear:
            plant["r"][f] = (g["ball_r"] + floor_beside(g) * p["rear"], 0.0)
    c["plant"] = plant
    return frames


# The stances whose death lets the hunch go and whose win straightens out of
# it (motion_hits.death_keys, author_victory), 2026-09-28. Saud's neck is
# flexed 26 degrees and his head pitched 14: turned back with the torso as
# every fall turns the guard's neck, his dead head stayed 32-33 cm off the
# floor (the "lies dead" check is 30), and the win's 0.22 rad of chin-up
# over a tucked chin ended 3.8 degrees above level (11.2 in the old stance).
# The other stances are left exactly as they were.
RELEASE = {"mma"}


def relaxed(au):
    """A man standing easy, as aims: the boxer's upright neck and head
    (build_saud.GUARD) and the collarbones along their rest."""
    import build_saud as L
    out = {"neck_01": L.GUARD["neck_01"], "head": L.GUARD["head"]}
    for s in SIDES:
        b = au.rig.data.bones["clavicle_" + s]
        out["clavicle_" + s] = tuple((b.tail_local - b.head_local).normalized())
    return out


def floor_beside(g):
    """How far the rear foot slides in, to the lead's side, on the way down."""
    from mathutils import Vector
    return Vector((0.0, g["ball_l"].y + 0.05 - g["ball_r"].y, 0.0))


def floor_frame(au, g, aims, p, prev, extra=None):
    """One frame of the floor mechanism at the keyed values `p` (and the
    frame before's, `prev`, to tell a sliding rear foot). Keys a fall may
    add and Down does not have -- `side` (side_tilt), `turn` (the hips
    about the vertical), `fold` (the spine's lean, + forward) -- read 0
    when absent, so Down is posed exactly as it always was. `extra` is a
    blow's reaction laid over the fall (motion_hits), or None."""
    import mathutils
    from mathutils import Vector, Matrix
    x = extra or {}
    aims = x.get("aims", aims)
    if p.get("relax", 0.0) > 0.0:
        # the hunch let go (motion_hits.death_keys): the neck, the head and
        # the collarbones toward a man standing easy, before the tilt turns
        # them back with the torso
        aims = aims_at(aims, relaxed(au), p["relax"], 1.0)
    gp = g["pelvis"].translation
    side = {"l": 1.0, "r": -1.0}
    beside = floor_beside(g)
    floor = {s: Vector((0.28 * side[s], gp.y + 0.72, 0.05)) for s in SIDES}
    ahead = {"neck_01": (0.0, -0.45, 0.89), "head": (0.0, -0.35, 0.94)}
    moving_rear = abs(p["rear"] - prev["rear"]) > 1e-4
    rear_shift = beside * p["rear"] + Vector((0.0, 0.0, 0.025 if moving_rear else 0.0))
    up = 0.5 * min(1.0, p["tilt"] + 0.2)
    feet = {"l": (g["ctrl_foot_l"], floor_pole("l", up, g, p["pz"]), 0.0),
            "r": (Matrix.Translation(rear_shift) @ g["ctrl_foot_r"], floor_pole("r", up, g, p["pz"]), 0.0)}
    # the head: its guard aim turned back with the torso, then brought
    # round toward looking forward by `look`
    turn = mathutils.Matrix.Rotation(-p["tilt"], 3, "X")
    post = {}
    for nm, want in ahead.items():
        now = (turn @ mathutils.Vector(aims[nm])).normalized()
        post[nm] = tuple(slerp_aim(tuple(now), want, p["look"]))

    def hand(s, w=p["hand"]):
        def at(fk, s=s, w=w):
            m = fk["hand_" + s].copy()
            m.translation = fk["hand_" + s].translation.lerp(floor[s], w)
            return m
        return at

    def elbow(s):
        return lambda fk, s=s: fk["sh_" + s] + Vector((0.45 * side[s], 0.25, -0.10))
    if x.get("hands"):
        base = {s: hand(s) for s in SIDES}
        hands = {s: (lambda fk, s=s: x["hands"][s](fk, base[s](fk))) for s in SIDES}
    else:
        hands = {s: hand(s) for s in SIDES}
    loc, world, _fk, _d = body_frame(
        # pz is the pelvis's height: body_frame adds the guard's grounding
        # (dz) to what it is given, so it is taken out here -- it used
        # to sit every fall lower by it, 1.6 cm on the boxer's straight
        # legs and 5.6 on Saud's bent ones, through the floor
        au, g, aims, feet,
        lean=p.get("fold", 0.0) + x.get("lean", 0.0),
        hips=(x.get("hx", 0.0), p["py"] + x.get("hy", 0.0), p["pz"] - gp.z - g["dz"] + x.get("hz", 0.0)),
        tilt=p["tilt"], side_tilt=p.get("side", 0.0) + x.get("side", 0.0),
        turn=p.get("turn", 0.0), twist=x.get("twist"), head_turn=x.get("head_turn", 0.0),
        post_aims=post,
        hands=hands, hand_poles={s: elbow(s) for s in SIDES} if p["hand"] > 0.05 else None,
        settle=["l"])
    return loc, world, moving_rear


AUTHOR = {"strike": author_strike, "guard": author_strike, "walk": author_walk, "dash": author_dash,
          "turn": author_turn, "pivot": author_pivot,
          "block": author_block, "hit": author_hit,
          "down": lambda au, c, S: author_floor(au, c, S, down_keys),
          "getup": lambda au, c, S: author_floor(au, c, S, getup_keys)}
AUTHOR.update(H.AUTHOR)
AUTHOR.update(G.AUTHOR)


def author_all(clips):
    """Every clip, on one control rig, then baked to the 62 bones. Returns
    the rig (stripped) and [(clip, action, recorded frames)]."""
    import motion_ik as M
    t0 = time.time()
    rig = M.make_rig()
    if "knee" in SABOTAGE:
        for s in SIDES:
            rig.pose.bones["calf_" + s].use_ik_limit_x = False
    au = M.Author(rig)
    print("%6.1fs  rig: %d bones, control layer on" % (time.time() - t0, len(rig.data.bones)))
    import build_saud as L
    if any(c["guard"] in STEPS_SETS for c in clips):
        # Saud's steps stand on build_saud's alignment helpers (the POSTURE
        # track's P-0a, 2026-09-30): the sole corners, the level sole and
        # the knee-over-toes pole. Without them there is no honest way to
        # ground or check his feet, so say so here rather than fail inside
        # a check.
        missing = [n for n in ("knee_pole", "sole_points", "roll_sole") if not hasattr(L, n)]
        assert not missing, "build_saud has no %s yet (the POSTURE track's P-0a); Saud's steps cannot be authored or checked without them" % ", ".join(missing)
    S = {name: _strikes(g, name) for name, g in L.GUARDS.items()}
    capture_chins(au, S)
    print("%6.1fs  chins: %s; punches land on %s" % (time.time() - t0,
          ", ".join("%s %.3f" % (k, CHIN_OF[k]) for k in MOTION_SETS),
          ", ".join("%s's at %.3f" % (k, VICTIM_CHIN[k]) for k in MOTION_SETS)))
    authored = []
    for c in clips:
        frames = GL.author(au, c, S[c["guard"]]) if GL.is_glove(c) else None
        if frames is None:
            frames = AUTHOR[c["kind"]](au, c, S[c["guard"]])
        if GL.is_glove(c):              # a body that big: nothing of it under the floor
            frames = GL.prop(rig, c, frames)
        authored.append((c, frames))
    print("%6.1fs  authored %d clips through the IK rig" % (time.time() - t0, len(authored)))
    made = M.to_actions(rig, authored)
    err, where = M.bake_error(rig, made)
    print("%6.1fs  baked to the 62 bones: worst bone %.3f mm off the rig (%s)" % (time.time() - t0, err * 1000, where))
    assert err < 0.0005, "the bake does not reproduce the rig: %.2f mm at %s" % (err * 1000, where)
    return rig, made


def export_clip(rig, c, act, out_dir):
    """One clip to its FBX, armature only (build_stand_clip.py uses it too)."""
    import bpy
    rig.animation_data.action = act
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = c["frames"]
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(out_dir, c["name"] + ".fbx"),
        use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False,
        bake_anim=True, bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False, bake_anim_step=1.0,
        # every key kept: the exporter's default simplify (1.0) drops
        # keys it judges close enough, and on a planted foot "close
        # enough" measured 8 mm of slide in the file that was not in
        # the rig -- the read-back below is what found it
        bake_anim_simplify_factor=0.0,
        primary_bone_axis="Y", secondary_bone_axis="X",
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS")
    rig.animation_data.action = None


def build(clips, out_root, sheet=False):
    import bpy
    t0 = time.time()
    rig, made = author_all(clips)
    verify(rig, made)
    # ---- export, one FBX a clip, armature only: UE5 imports animation onto
    # a skeleton it already has, and the mesh is Saud's and already there.
    by_folder = {}
    for item in made:
        by_folder.setdefault(item[0]["folder"], []).append(item)
    for folder, items in by_folder.items():
        out_dir = os.path.join(out_root, folder)
        os.makedirs(out_dir, exist_ok=True)
        for c, act, _frames in items:
            export_clip(rig, c, act, out_dir)
        manifest = os.path.join(out_dir, "DT_%sMotion.csv" % ("Boss" if folder == "Bosses" else folder))
        with open(manifest, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["Name", "Fighter", "Attack", "File", "Seconds", "Frames",
                        "ContactFrame", "Limb", "bLoop", "bPhaseTwo", "State", "Direction", "Hits"])
            for c, _a, _f in items:
                w.writerow([c["name"], c["boss"], c["move"] if c["kind"] == "strike" else "",
                            c["name"] + ".fbx", "%.3f" % c["seconds"], c["frames"],
                            c["contact"], "body" if GL.is_slam(c) else c["limb"] or "", str(c.get("loop", False)).lower(),
                            str(c["phase_two"]).lower(), c["state"], direction_cell(c), H.hits_cell(c)])
        print("%6.1fs  %s: exported %d fbx + %s" % (time.time() - t0, folder, len(items), os.path.basename(manifest)))
        if sheet:
            # the pairs are drawn two men at a time, below, not here
            contact_sheet(rig, [i for i in items if i[0]["kind"] != "pair"], out_dir,
                          "%s-motion.png" % ("boss" if folder == "Bosses" else folder.lower()))
    pairs = H.write_pairs(made, out_root)
    if pairs:
        pairs_yaw_180(pairs)
        print("        %s: where each pair's victim stands" % os.path.relpath(pairs, PROJECT))
        if sheet:
            H.pair_sheet(rig, made, os.path.join(out_root, "pairs-motion.png"))
    readback(made, out_root)
    return made


def direction_cell(c):
    """The manifest's Direction (2026-10-04): a loop's or a dash's heading
    by its DIRS name (eight for the loops); a turn's signed degrees, +
    toward his left (Turn_L90 "+90", Turn_R90 "-90", Turn_180 and
    Pivot_180 "-180": round to his right)."""
    if c.get("dir"):
        return c["dir"]
    if c["kind"] in ("turn", "pivot"):
        return "%+.0f" % c["turn"]
    return ""


def pairs_yaw_180(path):
    """DT_Pairs.csv's Yaw column with a facing straight back at the
    attacker printed as 180.0, never -180.0: the solve's atan2 lands on
    +pi or -pi by the sign of a rounding error, and the writer's wrap
    (-180 <= yaw < 180) printed the same facing two ways -- the shipped
    table has 180.0 on one row and -180.0 on the next."""
    import csv
    rows = list(csv.reader(open(path, encoding="utf-8", newline="")))
    head, body = rows[0], rows[1:]
    yaw = head.index("Yaw")
    n = 0
    for r in body:
        if float(r[yaw]) == -180.0:
            r[yaw] = "180.0"
            n += 1
    if n:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([head] + body)
    return n


def readback(made, out_root):
    """Every exported file read back into an empty scene and every bone of
    every frame measured against what the rig had. Blender's importer puts
    the keys one frame later than they were written (its convention, not
    the file's), so authored frame f is read at f + 2. Last, because it
    empties the scene the rig lives in."""
    import bpy
    worst, where = 0.0, None
    for c, _act, frames in made:
        path = os.path.join(out_root, c["folder"], c["name"] + ".fbx")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=path)
        rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        for f, (_loc, world) in enumerate(frames):
            bpy.context.scene.frame_set(f + 2)
            bpy.context.view_layer.update()
            for n, w in world.items():
                e = ((rig.matrix_world @ rig.pose.bones[n].matrix).translation - w).length
                if e > worst:
                    worst, where = e, "%s frame %d %s" % (c["name"], f + 1, n)
    print("        read back %d fbx: worst bone %.2f mm off what was authored (%s)" % (len(made), worst * 1000, where))
    assert worst < 0.001, "an exported clip does not play back what was authored: %.1f mm at %s" % (worst * 1000, where)


TIP = {"lead_arm": "hand_end_l", "rear_arm": "hand_end_r", "rear_leg": "ball_r"}
# a move that lands on something else than its limb's end: the elbow's point
TIP_OF = {"Elbow": "lowerarm_r"}


def tip_of(c):
    return TIP_OF.get(c["move"], TIP[c["limb"]])


def hands_check(c, rig, fails):
    """The hand checks verify() runs on each clip. Distances are the
    skeleton's own, taken from its hand bone's length (0.075 m on Saud), so
    a boss half again his size is held to the same shape."""
    import bpy
    import build_saud as L
    from mathutils import Vector
    pb = rig.pose.bones
    W = rig.matrix_world
    hand_len = rig.data.bones["hand_l"].length
    k = hand_len / 0.075
    N = c["frames"]

    def go(f):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()

    def closed(s):
        tip = (W @ pb["index_03_" + s].tail - W @ pb["hand_" + s].tail).length
        thumb = (W @ pb["thumb_03_" + s].tail - W @ pb["middle_02_" + s].head).length
        return tip / hand_len, thumb / hand_len

    def guard_hand(s, strict=True, yaw=0.0):
        """Why this hand is not in a guard, or None. `yaw` (radians): how
        far the body is turned from the root's facing on this frame (the
        turns, 2026-10-04), which "toward him" turns with."""
        H = W @ pb["head"].head
        fist = W @ pb["hand_" + s].tail
        el, sh = W @ pb["lowerarm_" + s].head, W @ pb["upperarm_" + s].head
        # in the head's own frame -- its Y is up the neck, its Z the way the
        # face looks, its X across -- so a hook that turns the whole man is
        # measured against where he is facing, not against the world's axes
        # (a boss's hook carried the covering fist 17-20 cm across the
        # WORLD's X while it stayed in front of his own face)
        loc = (W @ pb["head"].matrix).inverted() @ fist
        fwd, across, dz = loc.z, abs(loc.x), loc.y
        # a strike's other hand only has to stay up and in front: the lean
        # carries the head out over it (10 cm in front of the face at a
        # jab's contact). 5 cm, since the covering hand turns with the chest
        # (COVER): held to the world, a cross left it 2 cm in front of the
        # face and a hook 1 cm behind it, 19-23 cm low
        lo_fwd, hi_across, lo_dz = (0.08, 0.13, -0.20) if strict else (0.05, 0.16, -0.25)
        # the glove's arm bones carry no mesh: where his fists are means nothing
        arms = not GL.is_glove(c)
        if arms and (fwd < lo_fwd * k or across > hi_across * k or not (lo_dz * k <= dz <= 0.05 * k)):
            return "the %s fist is not up in front of the face (%.0f cm forward, %.0f across, %+.0f up)" % (
                s, fwd * 100, across * 100, dz * 100)
        if not strict:
            # ...and tucked: the covering fist is at the cheek by contact
            # (author_strike's tuck, 15 cm out). Left at the guard's spot
            # while the shoulder goes back, a boxer's lead hand hangs 36 cm
            # out in front of the face at the end of a stiff arm.
            if arms and fwd > 0.26 * k:
                return "the %s fist hangs out in front of the face (%.0f cm forward) instead of tucking" % (s, fwd * 100)
            return None
        hm = (W @ pb["head"].matrix).inverted()
        if abs((hm @ el).x) > abs((hm @ sh).x) - 0.02 * k:
            return "the %s elbow flares: %.0f cm out against a shoulder at %.0f" % (
                s, abs((hm @ el).x) * 100, abs((hm @ sh).x) * 100)
        fa = (W @ pb["lowerarm_" + s].tail - el).normalized()
        hd = (fist - W @ pb["hand_" + s].head).normalized()
        bend = math.degrees(fa.angle(hd))
        if bend > 28.0:
            return "the %s wrist is bent %.0f degrees" % (s, bend)
        m = (W @ pb["hand_" + s].matrix).to_3x3()
        palm = (m @ L.palm_local(rig, s)).normalized()
        if yaw:
            from mathutils import Matrix
            palm = Matrix.Rotation(-yaw, 3, "Z") @ palm
        # rolled, the palms face 0.80-0.89 toward him; left at the roll the
        # aim alone gives them they are 28 and 51 degrees off it
        if palm.y < 0.72:
            return "the %s palm faces the opponent (%.2f toward him)" % (s, palm.y)
        return None

    for f in range(1, N + 1, 3):
        go(f)
        for s in SIDES:
            tip, thumb = closed(s)
            if tip > 0.30 or thumb > 0.90:
                fails.append("%s: the %s hand is open on frame %d (index tip %.2f, thumb %.2f hand lengths)" % (
                    c["name"], s, f, tip, thumb))
                return
    if c["kind"] in ("guard", "walk", "dash", "turn", "pivot"):
        end_yaw = body_yaw(rig, N) if c["kind"] in ("turn", "pivot") else None
        for f in range(1, N + 1, 3):
            yaw = math.radians(wrap180(body_yaw(rig, f) - end_yaw)) if end_yaw is not None else 0.0
            go(f)
            for s in SIDES:
                why = guard_hand(s, yaw=yaw)
                if why:
                    fails.append("%s: %s on frame %d" % (c["name"], why, f))
                    return
    elif c["limb"] in ("lead_arm", "rear_arm"):
        other = "r" if c["limb"] == "lead_arm" else "l"
        go(c["contact"] + 1)
        why = guard_hand(other, strict=False)
        if why:
            fails.append("%s: the hand not punching drops -- %s at contact" % (c["name"], why))


def planted_runs(frames, N):
    """The frames of `frames` (a set) as runs in cycle order, each a list
    of consecutive frame numbers -- a run that wraps the loop's end is one
    run, starting after the wrap."""
    have = sorted(frames)
    if not have:
        return []
    if len(have) == N:
        return [have]
    start = next(f for f in have if (f - 1) % N not in frames)
    runs, run, f = [], [], start
    for _ in range(N):
        if f in frames:
            run.append(f)
        elif run:
            runs.append(run); run = []
        f = (f + 1) % N
    if run:
        runs.append(run)
    return runs


def knee_toe_check(c, rig, fails):
    """The knee over its toes on every planted frame (KNEE_TRACK_SETS),
    read off the baked bones; run by steps_check for Saud and by verify()
    for every other man's guards, walks and blocks (--bite "boss knees",
    "street knees")."""
    import bpy
    from mathutils import Vector
    pb, W = rig.pose.bones, rig.matrix_world
    plant = c.get("plant") or {}

    def go(f):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()

    def P(n):
        return (W @ pb[n].matrix).translation.copy()

    # ---- the knee over its toes on every planted frame, sideways too
    # (--bite "knee_screw", 2026-10-03): the angle the knee's bend
    # makes with the foot's heading about the hip-to-ankle line, + when
    # the knee is inside the toes. The cm band above leaves sideways
    # out; this does not, and it caught the side step's planted knee
    # swinging 70 degrees outside to 73 inside over one stance.
    c["knee_toe"] = {}
    for s, marks in plant.items():
        o = "r" if s == "l" else "l"
        lo, hi = 0.0, 0.0
        for f in sorted(marks):
            go(f + 1)
            hip, kn, an, ball = P("thigh_" + s), P("calf_" + s), P("foot_" + s), P("ball_" + s)
            if math.degrees((kn - hip).angle(an - kn)) < 10.0:
                continue
            e = (an - hip).normalized()
            perp = lambda v: v - e * v.dot(e)
            kd, fd = perp(kn - hip), perp(Vector((ball.x - an.x, ball.y - an.y, 0.0)))
            if kd.length < 1e-6 or fd.length < 1e-6:
                continue
            kd.normalize(); fd.normalize()
            ang = math.degrees(fd.angle(kd)) * (1.0 if perp(P("thigh_" + o) - hip).dot(kd - fd) > 0.0 else -1.0)
            lo, hi = min(lo, ang), max(hi, ang)
        c["knee_toe"][s] = (lo, hi)
        if hi > KNEE_STEP_IN or -lo > KNEE_STEP_OUT:
            fails.append("%s: the planted %s knee turns %.0f degrees %s its toes (at most %.0f)" % (
                c["name"], s, hi if hi > KNEE_STEP_IN else -lo, "inside" if hi > KNEE_STEP_IN else "outside",
                KNEE_STEP_IN if hi > KNEE_STEP_IN else KNEE_STEP_OUT))


def signature_check(c, rig, fails):
    """A boss's own strike (SIGNATURE) turns the chest or the hips at
    contact at least as far as it says, against the guard's first frame.
    --bite "no_signature" throws the plain move."""
    import bpy
    pb, W = rig.pose.bones, rig.matrix_world
    what, least = SIGNATURE[c["guard"]][3]
    l, r = ("clavicle_l", "clavicle_r") if what == "chest" else ("thigh_l", "thigh_r")

    def yaw(f):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        d = (W @ pb[r].head) - (W @ pb[l].head)
        return math.degrees(math.atan2(d.y, d.x))
    turn = (yaw(c["contact"] + 1) - yaw(1) + 180.0) % 360.0 - 180.0
    c["signature"] = (what, turn)
    if turn < least:
        fails.append("%s: his own strike turns the %s %.0f degrees at contact, want %.0f" % (
            c["name"], what, turn, least))


def steps_check(c, rig, fails, ik):
    """The step checks (2026-09-30, "improve steps"), on Saud's guard,
    walks, dashes and block (STEPS_SETS), read off the baked bones like the
    rest of verify(). `ik` is SaudIK.h's own numbers (ik_constants). Each
    is proved to fail by a --bite case named beside it."""
    import bpy
    import build_saud as L
    import rig_full_ik as CR
    from mathutils import Vector
    pb, W, N = rig.pose.bones, rig.matrix_world, c["frames"]

    def go(f):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()

    def P(n):
        return (W @ pb[n].matrix).translation.copy()

    rest_foot = rig.data.bones["foot_l"].head_local.z
    span = pb["thigh_l"].length + pb["calf_l"].length
    plant = c.get("plant") or {}
    # ---- sole_on_floor (--bite "ball_ground"): each planted foot's lowest
    # sole corner on the floor, within 2 mm, on every planted frame. A foot
    # rolled onto its ball pivots on the floor under the ball (MCH_toe), so
    # only the STEPS_SOLE_PIVOT of sole ahead of the pivot can swing under
    # the floor, by the sine of the roll's angle; that much and no more
    # (the walks' rolled feet are raised onto the floor, and read 0).
    for s, marks in plant.items():
        for f, (_want, roll) in sorted(marks.items()):
            go(f + 1)
            low = min(p.z for _n, p in L.sole_points(rig, s))
            allow = STEPS_SOLE_PIVOT * math.sin(roll * CR.TOE_ROLL) + 0.002
            if low < -allow or (roll < 1e-6 and low > 0.002):
                fails.append("%s: the %s sole is %.1f mm %s the floor on frame %d" % (
                    c["name"], s, abs(low) * 1000.0, "through" if low < 0.0 else "over", f + 1))
                break
    if c["kind"] not in ("walk", "dash", "turn", "pivot"):
        return
    # ---- leg_reach (--bite "straight_stance"): no leg the runtime would
    # plant (its ankle under PlantFade) reaches past MaxStretch less 0.005
    worst = (0.0, "", 0)
    for f in range(1, N + 1):
        go(f)
        for s in SIDES:
            hip, ank = P("thigh_" + s), P("foot_" + s)
            if ank.z - rest_foot >= ik["PlantFade"] / 100.0:
                continue
            r = (hip - ank).length / span
            if r > worst[0]:
                worst = (r, s, f)
    c["reach"] = worst[0]
    if worst[0] > ik["MaxStretch"] - 0.005:
        fails.append("%s: the %s leg reaches %.4f of its length on frame %d, a locked knee (the runtime holds %.3f)" % (
            c["name"], worst[1], worst[0], worst[2], ik["MaxStretch"]))
    if c["kind"] in ("turn", "pivot"):
        # the turns (2026-10-04): their planted knees over their toes, as
        # every step's
        knee_toe_check(c, rig, fails)
        return
    d = Vector(DIRS[c["dir"]])
    lateral = abs(d.x) > 0.5
    # the run tier's rules are a runner's (2026-09-30); the walk tier
    # (2026-10-04) is held to the leg's own -- reach, knee, jolt, the knee
    # over the toes -- and to walk_tier_check's in verify(), not to the
    # runner's swing over the plant band, his weight over the support foot,
    # the hips' turn with the stride or the bound
    runner = c.get("tier", "run") == "run"
    if c["kind"] == "walk":
        # ---- walk_knee (--bite "straight_stance"): a runner's knee is never
        # straight -- 20-25 at contact, 35-45 mid-stance
        kmin = (180.0, "", 0)
        for f in range(1, N + 1):
            go(f)
            for s in SIDES:
                k = math.degrees((P("calf_" + s) - P("thigh_" + s)).angle(P("foot_" + s) - P("calf_" + s)))
                if k < kmin[0]:
                    kmin = (k, s, f)
        c["knee_min"] = kmin[0]
        if kmin[0] < 15.0:
            fails.append("%s: the %s knee locks at %.0f deg on frame %d" % (c["name"], kmin[1], kmin[0], kmin[2]))
        # ---- walk_jolt (--bite "straight_stance"): the pelvis never drops
        # or rises more than 3 cm in one frame, the wrap included
        pz = []
        for f in range(1, N + 1):
            go(f); pz.append(P("pelvis").z)
        jolt = max((abs(pz[(i + 1) % N] - pz[i]), i) for i in range(N))
        c["jolt_cm"] = jolt[0] * 100.0
        if jolt[0] > 0.030:
            fails.append("%s: the pelvis jolts %.1f cm in one frame (%d -> %d)" % (
                c["name"], jolt[0] * 100.0, jolt[1] + 1, (jolt[1] + 1) % N + 1))
        # ---- walk_clear (--bite "low_swing"): each foot's swing peak clears
        # the runtime's plant band, so a step or a slope never drags it
        for s in (SIDES if runner else ()):
            high = -1.0
            for f in range(1, N + 1):
                go(f); high = max(high, P("foot_" + s).z)
            high -= rest_foot
            c["clear_%s_cm" % s] = high * 100.0
            if high < ik["PlantFade"] / 100.0:
                fails.append("%s: the %s foot's swing clears only %.1f cm; the runtime plants under %.0f" % (
                    c["name"], s, high * 100.0, ik["PlantFade"]))
        # ---- knee over the toes on the planted frames (--bite
        # "knee_fwd_pole"), Fwd/Back: the planted knee's signed distance
        # from the vertical plane through the ankle along the foot's own
        # axis, + lateral (away from the other hip). The band is set from
        # the measurement (2026-09-30): the lead knee at touchdown reads
        # -9.8 (a foot 25 cm ahead, pointed 5 in, and a shin asked to head
        # 15 inside it), the rest -8..+4.7; the straight-forward pole reads
        # -12.6..-16.6 over the rear stance. Not sideways: a leg stretched
        # 45 cm across has its shin across the foot, whatever the pole.
        # The ceiling is +8, not the +5 the rear knee sat 0.3 cm under: a
        # walking hip 34 cm past the foot swings the circle the knee is
        # solved on, so a knee that is dead over the toes in the guard
        # reads a few cm outside the line at toe-off; the floor stays -12,
        # where the straight pole's -12.6 is what the case has to catch.
        c["knee_off"] = {}
        for s, marks in (plant.items() if not lateral else ()):
            o = "r" if s == "l" else "l"
            span_off = (0.0, 0.0)
            for f in sorted(marks):
                go(f + 1)
                hip, kn, an, ball = P("thigh_" + s), P("calf_" + s), P("foot_" + s), P("ball_" + s)
                a = Vector((ball.x - an.x, ball.y - an.y, 0.0)).normalized()
                n = Vector((-a.y, a.x, 0.0))
                if n.dot(P("thigh_" + o) - hip) > 0.0:
                    n = -n
                off = (kn - an).dot(n)
                span_off = (min(span_off[0], off), max(span_off[1], off))
                if not (-0.12 <= off <= 0.08):
                    fails.append("%s: the %s knee is %.1f cm %s the foot's line on frame %d" % (
                        c["name"], s, abs(off) * 100.0, "inside" if off < 0 else "outside", f + 1))
                    break
            c["knee_off"][s] = span_off
        knee_toe_check(c, rig, fails)
        if not lateral:
            # ---- walk_carried (--bite "nailed"): he walks with all of him --
            # the hips go 3.5 cm side to side, the shoulders turn 3 degrees
            # and each fist goes 4 cm fore and aft over the hips -- the
            # right way round (carried_way)
            rows = []
            for f in range(1, N + 1):
                go(f); rows.append(carried_row(P))
            c["carried"] = carried_much(rows)
            if c["carried"][0] < 3.5 or c["carried"][1] < 3.0 or c["carried"][2] < 4.0:
                fails.append("%s: only his legs walk -- the hips go %.1f cm side to side, the shoulders turn %.1f deg, a fist goes %.1f cm (want 3.5, 3, 4)" % (
                    (c["name"],) + c["carried"]))
            carried_way(c, rows, fails)
        if not runner:
            pass
        elif not lateral:
            # ---- walk_support (--bite "flat_pelvis"): the pelvis passes
            # within 20 cm of the support foot's ball during its stance --
            # at the nearest frame, since the sampled middle frame of a
            # 6-frame stance sits 6 cm off the true mid-stance, and in
            # Walk_Back that put the rear ball 16 cm ahead of the pelvis
            for s, marks in plant.items():
                for run in planted_runs(set(marks), N):
                    near = None
                    for f in run:
                        go(f + 1)
                        pel, ball = P("pelvis"), P("ball_" + s)
                        far = math.hypot(pel.x - ball.x, pel.y - ball.y)
                        if near is None or far < near[0]:
                            near = (far, f)
                    c["support_%s_cm" % s] = near[0] * 100.0
                    if near[0] > 0.20:
                        fails.append("%s: the pelvis is %.1f cm from the %s foot at its mid-stance (frame %d)" % (
                            c["name"], near[0] * 100.0, s, near[1] + 1))
            # ---- walk_hips (--bite "still_hips"): the hips turn 4-10
            # degrees with the stride, the shoulders no more than 9 (they
            # held within 3 until they turned against the hips, 2026-12-22)
            # and the face holds within 3
            rng = {k: [] for k in ("hips_blade", "shoulders_blade", "head_yaw")}
            for f in range(1, N + 1):
                go(f)
                m = L.measure_stance(rig)
                for k in rng:
                    rng[k].append(m[k])
            span_of = {k: max(v) - min(v) for k, v in rng.items()}
            c["hips_turn"] = span_of
            if not (4.0 <= span_of["hips_blade"] <= 10.0):
                fails.append("%s: the hips turn only %.1f deg over the stride (want 4..10)" % (c["name"], span_of["hips_blade"]))
            if span_of["shoulders_blade"] > 9.0 or span_of["head_yaw"] > 3.0:
                fails.append("%s: the shoulders turn %.1f deg and the face %.1f with the stride (want under 9 and 3)" % (
                    c["name"], span_of["shoulders_blade"], span_of["head_yaw"]))
        else:
            # ---- side_bound (--bite "dip_bound"): a bound rises -- the
            # pelvis at mid-flight over the standing height by 4 cm (the
            # rise is authored at 5: the centimetre is the margin). Not
            # over its own take-off: settle's crouch at the far foot puts
            # take-off 8-11 cm down, so a body that never rose would pass
            # that (measured 2026-09-30 on the shipped clip, +3.9 over its
            # take-off, -5.0 over standing).
            flight = [f for f in range(N) if not any(f in marks for marks in plant.values())]
            runs = planted_runs(set(flight), N)
            if runs:
                mid = runs[0][len(runs[0]) // 2]
                go(mid + 1)
                rise = P("pelvis").z - c["stand_z"]
                c["bound_rise_cm"] = rise * 100.0
                if rise < 0.04:
                    fails.append("%s: the pelvis at mid-flight (frame %d) is %.1f cm %s the standing height; a bound rises" % (
                        c["name"], mid + 1, abs(rise) * 100.0, "under" if rise < 0 else "over"))
    elif c["kind"] == "dash":
        # ---- dash_air (--bite "feet_down_dash"): in the air 5 of 7 frames
        # (both soles over 1 cm), the leading foot 20 cm past its spot, the
        # body 8 degrees further into the heading than the guard leans
        air, reach, lean = 0, 0.0, []
        lead = c["lead"]
        go(1)
        b0 = P("ball_" + lead)
        for f in range(1, N + 1):
            go(f)
            low = min(min(p.z for _n, p in L.sole_points(rig, s)) for s in SIDES)
            air += 1 if low > 0.01 else 0
            reach = max(reach, (P("ball_" + lead) - b0).dot(d))
            t = P("neck_01") - P("pelvis")
            lean.append(math.degrees(math.atan2(t.dot(d), t.z)))
        c["dash"] = dict(air=air, reach_cm=reach * 100.0, lean_deg=max(lean) - lean[0])
        if air < 5:
            fails.append("%s: in the air on only %d of %d frames (both soles over 1 cm)" % (c["name"], air, N))
        if reach < 0.20:
            fails.append("%s: the %s foot's reach along the heading is only %.1f cm" % (c["name"], lead, reach * 100.0))
        if max(lean) - lean[0] < 8.0:
            fails.append("%s: the lean added into the heading is only %.1f deg" % (c["name"], max(lean) - lean[0]))


def carried_way(c, rows, fails):
    """Which WAY a man carries himself over his steps, forward or back.
    How much is his own check's (steps_check for Saud, men_steps_check for
    the rest), and a range says nothing of direction (2026-12-23):
      - the hips go toward the foot he stands on, 2 cm of it at least
        (--bite "sway_away");
      - the shoulders turn against the hips (--bite "with_hips");
      - each fist goes against the foot on its own side whichever way he
        walks, their swings 95 degrees apart at least (--bite "same_side":
        timed off the clock alone, as they were, backing up reads 67-72).
    `rows`: a dict a frame -- the pelvis's x, the shoulders' and the hips'
    yaw, and each hand's and foot's y from the pelvis's."""
    N, plant = len(rows), c.get("plant") or {}

    def mean(v):
        return sum(v) / len(v)
    only = {s: [rows[f]["px"] for f in range(N) if f in plant.get(s, {}) and f not in plant.get("r" if s == "l" else "l", {})] for s in SIDES}
    if all(only.values()):
        over = mean(only["l"]) - mean(only["r"])         # his left is +X
        c["over_foot"] = over
        if over < 2.0:
            fails.append("%s: his hips do not go over the foot he stands on -- %.1f cm toward it, at least 2" % (c["name"], over))
    sh, hp = ([r[k] - mean([q[k] for q in rows]) for r in rows] for k in ("sh", "hp"))
    if max(hp) - min(hp) > 0.5 and sum(a * b for a, b in zip(sh, hp)) > 0.0:
        fails.append("%s: his shoulders turn with his hips, not against them" % c["name"])

    def swing(key, s):                                   # where in the cycle it is furthest back, degrees
        v = [r[key][s] for r in rows]
        return math.degrees(math.atan2(sum(x * math.sin(2.0 * math.pi * i / N) for i, x in enumerate(v)),
                                       sum(x * math.cos(2.0 * math.pi * i / N) for i, x in enumerate(v))))
    apart = {s: abs(wrap180(swing("hand", s) - swing("foot", s))) for s in SIDES}
    c["against"] = min(apart.values())
    if c["against"] < 95.0:
        fails.append("%s: each fist swings with the foot on its own side, not against it -- %.0f degrees apart, at least 95" % (c["name"], c["against"]))


def carried_row(P):
    """One frame's row for carried_way, off the baked bones (`P(name)` a
    joint's place, m): centimetres and degrees."""
    pel, a, b, m, n = P("pelvis"), P("upperarm_l"), P("upperarm_r"), P("thigh_l"), P("thigh_r")
    return dict(px=pel.x * 100.0, sh=math.degrees(math.atan2(a.y - b.y, a.x - b.x)), hp=math.degrees(math.atan2(m.y - n.y, m.x - n.x)),
                hand={s: (P("hand_" + s).y - pel.y) * 100.0 for s in SIDES}, foot={s: (P("foot_" + s).y - pel.y) * 100.0 for s in SIDES})


def own_bounds(want):
    """A row's `want`, for a line of text: "5 at least, 2 to 5"."""
    return ", ".join("%g at least" % lo if hi is None else "%g to %g" % (lo, hi) for lo, hi in want)


def carried_much(rows):
    """How much of it there is, off the same rows: the hips' sway cm, the
    shoulders' turn degrees, the lesser fist's travel over the hips cm."""
    def rng(v):
        return max(v) - min(v)
    return rng([r["px"] for r in rows]), rng([r["sh"] for r in rows]), min(rng([r["hand"][s] for r in rows]) for s in SIDES)


def men_steps_check(c, rig, fails, ik):
    """Every other man's steps (MEN_STEPS, 2026-12-23, "improve motion"), on
    the baked bones of his walks and runs -- the runner's own rules for the
    legs, and his own row's `want` for what he carries over them:
      - no leg the runtime would plant (its ankle under PlantFade) reaches
        past MaxStretch less 0.005, and no knee is under 15 degrees (--bite
        "men_stiff": his steps as they shipped, a knee at 3 degrees);
      - the pelvis never rises or falls more than 3 cm in one frame, the
        wrap included (--bite "men_stiff": AL-SAQR's run fell 12-14);
      - a foot the plan has down IS down, its ball within 5 mm of where it
        rests (--bite "sole_zero": rolled onto its ball and not let down,
        17-25 mm up; on the runs nothing saw it until 2026-12-23);
      - forward and back he walks with all of him, HIS way: the hips' sway,
        the shoulders' turn and each fist's travel over the hips inside his
        row's bounds (--bite "nailed": only the legs; --bite "men_same":
        every man with AL-SAQR's light carriage), and the right way round
        (carried_way).
    The swing's height is not held to the plant band as Saud's is: AL-WAHSH's
    and ZAYOS's low steps are theirs (BOSS_GAIT)."""
    import bpy
    from mathutils import Vector
    pb, W, N = rig.pose.bones, rig.matrix_world, c["frames"]

    def go(f):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()

    def P(n):
        return (W @ pb[n].matrix).translation.copy()

    rest_foot, rest_ball = (rig.data.bones[n].head_local.z for n in ("foot_l", "ball_l"))
    span = pb["thigh_l"].length + pb["calf_l"].length
    plant = c.get("plant") or {}
    worst, kmin, pz, rows, up = (0.0, "", 0), (180.0, "", 0), [], [], (0.0, "", 0)
    for f in range(1, N + 1):
        go(f)
        pz.append(P("pelvis").z); rows.append(carried_row(P))
        for s in SIDES:
            hip, kn, ank = P("thigh_" + s), P("calf_" + s), P("foot_" + s)
            if f - 1 in plant.get(s, {}):
                up = max(up, (P("ball_" + s).z - rest_ball, s, f))
            k = math.degrees((kn - hip).angle(ank - kn))
            if k < kmin[0]:
                kmin = (k, s, f)
            if ank.z - rest_foot < ik["PlantFade"] / 100.0:
                r = (hip - ank).length / span
                if r > worst[0]:
                    worst = (r, s, f)
    c["reach"], c["knee_min"] = worst[0], kmin[0]
    if up[0] > 0.005:
        fails.append("%s: the %s foot is meant down on frame %d and its ball is %.1f mm up" % (c["name"], up[1], up[2], up[0] * 1000.0))
    if worst[0] > ik["MaxStretch"] - 0.005:
        fails.append("%s: the %s leg reaches %.4f of its length on frame %d, a locked knee (the runtime holds %.3f)" % (
            c["name"], worst[1], worst[0], worst[2], ik["MaxStretch"]))
    if kmin[0] < 15.0:
        fails.append("%s: the %s knee locks at %.0f deg on frame %d" % (c["name"], kmin[1], kmin[0], kmin[2]))
    jolt = max((abs(pz[(i + 1) % N] - pz[i]), i) for i in range(N))
    c["jolt_cm"] = jolt[0] * 100.0
    if jolt[0] > 0.030:
        fails.append("%s: the pelvis jolts %.1f cm in one frame (%d -> %d)" % (
            c["name"], jolt[0] * 100.0, jolt[1] + 1, (jolt[1] + 1) % N + 1))
    if abs(Vector(DIRS[c["dir"]]).y) > 0.9:
        want = MEN_STEPS[c["guard"]]["want"]
        c["carried"] = carried_much(rows)
        if any(got < least or (most is not None and got > most) for got, (least, most) in zip(c["carried"], want)):
            fails.append("%s: he does not carry himself his own way -- the hips go %.1f cm side to side, the shoulders turn %.1f deg, "
                         "a fist goes %.1f cm (his own: %s)" % ((c["name"],) + c["carried"] + (own_bounds(want),)))
        carried_way(c, rows, fails)


def stance_alive_check(c, rig, fails):
    """The standing loops are alive (GUARD_LIFE, 2026-12-23), on the baked
    bones of every Guard and Block:
      - the first frame is the stance itself, to 0.3 mm (0.03 degrees of
        the chest): the hits, the falls, the dashes and most strikes start
        from it, and most of those come back to it
        (--bite "life_late");
      - over the hips he moves, HIS way: the chest's pitch, the shoulders'
        travel and the lead fist's against the head at least his row's
        `want` (--bite "statue": the loops as they shipped; "life_same":
        every man in AL-SAQR's light row), and his head's sway the share of
        his hips' that is his -- held steadier than the hips for everyone
        but AL-WAHSH, whose head weaves further than they do;
      - and no more than LIFE_CAP: a stance, not a dance (--bite "jelly"),
        with no fist going further against the head in one frame than a
        slow hand does, the loop's wrap included."""
    import bpy
    row = GUARD_LIFE.get(c["guard"])
    if not row:
        return
    N = c["frames"]
    rows = []
    for f in range(1, N + 1):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        rows.append(stance_read(rig))
    n0 = c.get("neutral")
    if n0:
        off = max([abs(rows[0]["pitch"] - n0["pitch"]) * 10.0,
                   abs((rows[0]["head_x"] - rows[0]["pelvis_x"]) - (n0["head_x"] - n0["pelvis_x"]))] +
                  [abs(rows[0]["sh"][s] - n0["sh"][s]) for s in SIDES] +
                  [(rows[0]["fist"][s] - n0["fist"][s]).length for s in SIDES])
        if off > 0.3:
            fails.append("%s: its first frame is not the stance it loops from -- %.1f mm off it" % (c["name"], off))

    def rng(v):
        return max(v) - min(v)
    part = BLOCK_LIFE if c["kind"] == "block" else dict(pitch=1.0, drop=1.0, fist=1.0)
    pitch = rng([r["pitch"] for r in rows])
    drop = [rng([r["sh"][s] for r in rows]) for s in SIDES]
    fist = {s: max(rng([r["fist"][s][i] for r in rows]) for i in range(3)) for s in SIDES}
    hips = rng([r["pelvis_x"] for r in rows])
    share = rng([r["head_x"] for r in rows]) / hips if hips > 0.01 else 1.0
    step = max((rows[(i + 1) % N]["fist"][s] - rows[i]["fist"][s]).length for i in range(N) for s in SIDES)
    c["alive"] = dict(pitch=pitch, drop=min(drop), fist=fist["l"], head=share, step=step)
    w = row["want"]
    want = (w["pitch"] * part["pitch"], w["drop"] * part["drop"], w["block"] if c["kind"] == "block" else w["fist"])
    if pitch < want[0] or min(drop) < want[1] or fist["l"] < want[2]:
        fails.append("%s: nothing over his hips moves the way he does -- the chest tips %.2f deg, the shoulders go %.1f mm, "
                     "the lead fist %.1f mm against the head (his own: %.3g, %.3g, %.3g at least)" % (
                         (c["name"], pitch, min(drop), fist["l"]) + want))
    if not (w["head"][0] <= share <= w["head"][1]):
        fails.append("%s: his head sways %.2f of his hips' sway; his own way is %g to %g" % ((c["name"], share) + tuple(w["head"])))
    if pitch > LIFE_CAP["pitch"] or max(drop) > LIFE_CAP["drop"] or max(fist.values()) > LIFE_CAP["fist"]:
        fails.append("%s: a stance, not a dance -- the chest tips %.1f deg, the shoulders go %.1f mm, a fist %.1f mm against "
                     "the head (at most %g, %g, %g)" % (c["name"], pitch, max(drop), max(fist.values()),
                                                        LIFE_CAP["pitch"], LIFE_CAP["drop"], LIFE_CAP["fist"]))
    elif step > LIFE_CAP["step"]:
        fails.append("%s: a fist jumps %.1f mm against the head in one frame (at most %g)" % (c["name"], step, LIFE_CAP["step"]))


def body_yaw(rig, f):
    """Which way the body faces on frame f of the current action: the
    pelvis's own forward (its rest pose's -Y, as the knee check reads it),
    flattened, in degrees from -Y, + toward +X (his left)."""
    import bpy
    from mathutils import Vector
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    pel = rig.pose.bones["pelvis"]
    local_fwd = pel.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0))
    fwd = (rig.matrix_world.to_3x3() @ pel.matrix.to_3x3()) @ local_fwd
    return math.degrees(math.atan2(fwd.x, -fwd.y))


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def walk_tier_check(c, rig, fails):
    """The walk tier's own rules (2026-10-04), on the baked bones: a walk
    never has both feet off the floor (--bite "walk_hop"); at every change
    of support both feet are on it together for a frame at least (--bite
    "no_double"); a foot the plan has down IS down, its ball within 1 cm
    of the floor."""
    import bpy
    pb, W, N = rig.pose.bones, rig.matrix_world, c["frames"]
    plant = c.get("plant") or {}
    floor = rig.data.bones["ball_l"].head_local.z
    down = {s: set() for s in SIDES}
    worst_air = (0.0, -1)
    for f in range(N):
        bpy.context.scene.frame_set(f + 1); bpy.context.view_layer.update()
        z = {s: (W @ pb["ball_" + s].head).z - floor for s in SIDES}
        for s in SIDES:
            if f in plant.get(s, {}):
                if z[s] > 0.01:
                    fails.append("%s: the %s foot is meant down on frame %d and is %.1f cm up" % (c["name"], s, f + 1, z[s] * 100))
                    return
                down[s].add(f)
        if not any(f in plant.get(s, {}) for s in SIDES) or min(z.values()) > 0.01:
            air = min(z.values())
            if air > worst_air[0] or worst_air[1] < 0:
                worst_air = (air, f)
    c["walk_air"] = worst_air
    if worst_air[1] >= 0:
        fails.append("%s: a walk with both feet off the floor on frame %d (the lower %.1f cm up) -- it hops" % (
            c["name"], worst_air[1] + 1, worst_air[0] * 100))
        return
    # each landing (a foot's planted run starting) finds the other still down
    both = down["l"] & down["r"]
    lands = []
    for s in SIDES:
        for run in planted_runs(down[s], N):
            lands.append((run[0], s, run[0] in both))
    c["double"] = (len(planted_runs(both, N)), len(both))
    for f, s, ok in sorted(lands):
        if not ok:
            fails.append("%s: the %s foot lands on frame %d with the other already off the floor -- no double support" % (
                c["name"], s, f + 1))
            return


def legs_apart_check(c, rig, fails):
    """His two legs never pass into each other (2026-10-04, for every
    locomotion clip): the trouser legs as capsules of his own widths along
    thigh, knee, shank and ankle (mocap.LEG_R, measured 2026-10-03 off his
    build), into each other by no more than mocap.LEG_CLEAR_MM on any
    frame. --bite "narrow_walk"."""
    import bpy
    import mocap as MC
    if GL.is_glove(c):
        GL.legs_apart(c, rig, fails)        # on his own hips and legs
        return
    pb, W, N = rig.pose.bones, rig.matrix_world, c["frames"]
    worst = (-1.0, 0)
    for f in range(1, N + 1):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        w = {n: W @ pb[n].head for s in SIDES for n in ("thigh_" + s, "calf_" + s, "foot_" + s)}
        ov = MC.leg_overlap(w)
        if ov > worst[0]:
            worst = (ov, f)
    c["legs_mm"] = worst[0] * 1000.0
    if worst[0] * 1000.0 > MC.LEG_CLEAR_MM:
        fails.append("%s: the legs pass %.1f mm into each other on frame %d (at most %.0f)" % (
            c["name"], worst[0] * 1000.0, worst[1], MC.LEG_CLEAR_MM))


def turn_check(c, rig, act, by_name, fails):
    """A turn's rules (2026-10-04), on the baked bones. Turn_*: the body
    starts turned by its angle back from the root's facing and ends facing
    it, each within TURN_TOL_DEG of the guard's own facing; it goes round
    the way it says by its angle (--bite "turn_still"); its first frame is
    the guard turned by that angle about the root and its last the guard,
    each within 1 cm (--bite "turn_short"). Pivot_180: the body turns 180
    over the clip (--bite "pivot_still"), its first frame is Run_Fwd's
    PIVOT_FROM turned 180 and its last Run_Fwd's PIVOT_TO, within 1 cm --
    the run goes on in its own phase; and between them he is on his run's
    legs: no knee under 15 degrees (--bite "men_stiff") and the hips never
    more than 3 cm in one frame (--bite "pivot_snap": 9 on the street men,
    12 on AL-SAQR, taken on the plant's own frames). Their planted feet are held by the
    plant check, their lengths by check() (--bite "turn_long")."""
    import bpy
    from mathutils import Matrix
    N = c["frames"]
    want = TURN_DEG[c["move"]]
    rig.animation_data.action = act
    yaws = [body_yaw(rig, f) for f in range(1, N + 1)]
    turned = sum(wrap180(yaws[i + 1] - yaws[i]) for i in range(N - 1))
    c["turned_deg"] = turned

    def pose(a, f):
        rig.animation_data.action = a
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        return {b.name: (rig.matrix_world @ b.matrix).translation.copy() for b in rig.pose.bones}

    def apart(a, b, deg=0.0):
        # the body's bones: root and the mannequin's ik_* bones hang off the
        # root, which never turns, and are not his body
        R = Matrix.Rotation(math.radians(deg), 3, "Z")
        return max(((R @ a[n]) - b[n]).length for n in a if n != "root" and not n.startswith("ik_"))
    what = "the pivot" if c["kind"] == "pivot" else "the body"
    if abs(turned - want) > TURN_TOL_DEG:
        fails.append("%s: %s turns %.0f deg over its length, want %.0f" % (c["name"], what, turned, want))
    if c["kind"] == "turn":
        guard = by_name.get("Guard@" + c["boss"])
        if not guard:
            fails.append("%s: no guard of his to measure the turn against" % c["name"])
            return
        rig.animation_data.action = guard[1]
        g_yaw = body_yaw(rig, 1)
        start, end = wrap180(yaws[0] - g_yaw), wrap180(yaws[-1] - g_yaw)
        c["turn_yaw"] = (start, end)
        if abs(wrap180(start + want)) > TURN_TOL_DEG:
            fails.append("%s: the body starts turned %.0f deg from the root's facing, want %.0f" % (c["name"], start, -want))
        if abs(end) > TURN_TOL_DEG:
            fails.append("%s: the body ends turned %.0f deg from the root's facing" % (c["name"], end))
        g1 = pose(guard[1], 1)
        first, last = pose(act, 1), pose(act, N)
        c["turn_ends_cm"] = (apart(g1, first, -want) * 100.0, apart(g1, last) * 100.0)
        if c["turn_ends_cm"][0] > 1.0:
            fails.append("%s: does not start in the guard turned %.0f deg: %.1f cm from it" % (c["name"], -want, c["turn_ends_cm"][0]))
        if c["turn_ends_cm"][1] > 1.0:
            fails.append("%s: ends %.1f cm from the guard" % (c["name"], c["turn_ends_cm"][1]))
    else:
        run = by_name.get("Run_Fwd@" + c["boss"])
        if not run:
            fails.append("%s: no Run_Fwd of his to measure the pivot against" % c["name"])
            return
        k0, k1 = c["pivot_run"]
        first, last = pose(act, 1), pose(act, N)
        c["pivot_ends_cm"] = (apart(pose(run[1], k0 + 1), first, -want) * 100.0, apart(pose(run[1], k1 + 1), last) * 100.0)
        if c["pivot_ends_cm"][0] > 1.0:
            fails.append("%s: does not start on Run_Fwd's frame %d turned %.0f deg: %.1f cm from it" % (
                c["name"], k0 + 1, -want, c["pivot_ends_cm"][0]))
        if c["pivot_ends_cm"][1] > 1.0:
            fails.append("%s: does not hand over into Run_Fwd's phase: %.1f cm from its frame %d" % (
                c["name"], c["pivot_ends_cm"][1], k1 + 1))
        at = [pose(act, f) for f in range(1, N + 1)]
        jolt = max((abs(b["pelvis"].z - a["pelvis"].z) * 100.0, i + 1) for i, (a, b) in enumerate(zip(at, at[1:])))
        knee = min((math.degrees((q["calf_" + s] - q["thigh_" + s]).angle(q["foot_" + s] - q["calf_" + s])), s, i + 1)
                   for i, q in enumerate(at) for s in SIDES)
        c["pivot_legs"] = (knee[0], jolt[0])
        if jolt[0] > 3.0:
            fails.append("%s: the pelvis jolts %.1f cm in one frame (%d -> %d)" % (c["name"], jolt[0], jolt[1], jolt[1] + 1))
        if knee[0] < 15.0:
            fails.append("%s: the %s knee locks at %.0f deg on frame %d" % (c["name"], knee[1], knee[0], knee[2]))


# ------------------------------------------------- how a strike is thrown
# 2026-12-22, "make fighting hits and super hits full highest quality":
# what a strike does between its guard and its contact, measured on the
# baked bones. strike_quality() fills c["q"]; quality_check() holds it.
def chest_yaw(rig, f):
    """Which way the chest faces on frame f: spine_03's own forward (its
    rest pose's -Y), flattened, degrees from -Y, + toward +X (his left)."""
    import bpy
    from mathutils import Vector
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    b = rig.pose.bones["spine_03"]
    local_fwd = b.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0))
    fwd = (rig.matrix_world.to_3x3() @ b.matrix.to_3x3()) @ local_fwd
    return math.degrees(math.atan2(fwd.x, -fwd.y))


def _half_time(p, upto):
    """The (fractional, 0-based) frame a progress curve last crosses a half
    on its way to 1 at index `upto`."""
    for i in range(upto - 1, -1, -1):
        if p[i] < 0.5 <= p[i + 1]:
            return i + (0.5 - p[i]) / (p[i + 1] - p[i])
    return 0.0


def strike_quality(rig, c):
    """The numbers quality_check() holds, read off the current action:

      seq          the frame the hips, the chest and the striking limb are
                   each half way to their contact (None where the strike
                   does not turn that part)
      windup_deg   how far the chest turns AWAY from the blow before it
      sink_cm      how far the hips sink in the startup (the load)
      back_cm      how far the hips go back onto the rear foot in it
      snap         the share of the limb's travel made in the last frame
                   before contact
      hold_mm      a straight punch: how far the fist leaves its contact
                   spot while the strike is active
      drive_deg    how far the chest turns on PAST its contact angle
      through_cm   an arc (hook, kick, knee): how far the limb carries on
                   from its contact spot while the strike is active (it
                   does not start home until the recovery)
      retract      half way through the recovery: the limb's share of the
                   way back, less the chest's
      travel_cm    the length of the path the limb's tip draws, whole clip
      spin_*       the finisher: the counter-turn before it, the turn by
                   the last frame, and the frame its fastest step ends on
    """
    import bpy
    N, cf = c["frames"], c["contact"]
    tip = tip_of(c)

    def at(f, bone):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        return (rig.matrix_world @ rig.pose.bones[bone].matrix).translation.copy()

    def unwrapped(fn):
        out, prev = [0.0], fn(rig, 1)
        for f in range(2, N + 1):
            cur = fn(rig, f)
            out.append(out[-1] + wrap180(cur - prev))
            prev = cur
        return out

    spin = [math.degrees(spin_angle(c, f / float(FPS))) for f in range(N)]
    hips = [a - b for a, b in zip(unwrapped(body_yaw), spin)]
    chest = [a - b for a, b in zip(unwrapped(chest_yaw), spin)]
    tips = [at(f, tip) for f in range(1, N + 1)]
    pel = [at(f, "pelvis") for f in range(1, N + 1)]
    q = {}
    last_active = min(N - 1, max(cf, int(math.ceil((c["su"] + c["ac"]) * FPS - 1e-6)) - 1))
    turning = MOVES[c["move"]][3] != 0.0
    d = tips[cf] - tips[0]
    tp = [(p - tips[0]).dot(d) / max(d.length_squared, 1e-12) for p in tips]
    hp = [h / hips[cf] for h in hips] if abs(hips[cf]) > 3.0 else None
    cp = [h / chest[cf] for h in chest] if abs(chest[cf]) > 3.0 else None
    if not turning:
        q["seq"] = (_half_time(hp, cf) if hp else None, _half_time(cp, cf) if cp else None, _half_time(tp, cf))
        q["snap"] = tp[cf] - tp[cf - 1]
        if cp:
            q["windup_deg"] = max(0.0, -min(cp[:cf + 1])) * abs(chest[cf])
            q["drive_deg"] = (max(cp[cf:min(N, last_active + 4)]) - 1.0) * abs(chest[cf])
        q["back_cm"] = (max(p.y for p in pel[:cf + 1]) - pel[0].y) * 100.0
        if c["move"] in LINE:
            q["hold_mm"] = max((tips[f] - tips[cf]).length for f in range(cf, last_active + 1)) * 1000.0
        else:
            q["through_cm"] = max((tips[f] - tips[cf]).length for f in range(cf, last_active + 1)) * 100.0
        fr = min(N - 1, last_active + max(1, int(round(0.5 * c["rc"] * FPS))))
        q["retract"] = ((1.0 - tp[fr]) - (1.0 - cp[fr])) if cp else None
    q["sink_cm"] = (pel[0].z - min(p.z for p in pel[:cf + 1])) * 100.0
    q["travel_cm"] = sum((tips[i + 1] - tips[i]).length for i in range(N - 1)) * 100.0
    if turning:
        whole = unwrapped(body_yaw)
        way = 1.0 if spin[cf] >= 0 else -1.0
        q["spin_wind_deg"] = max(0.0, -min(way * a for a in whole[:cf + 1]))
        q["spin_end_deg"] = way * whole[-1]
        steps = [way * (whole[i + 1] - whole[i]) for i in range(N - 1)]
        q["spin_peak"] = (steps.index(max(steps)) + 1, max(steps), sum(steps) / len(steps))
    return q


# ---- a round kick is one (2026-12-23, "fix wronge kick pose"). What
# round_check() holds of the kick and the finisher of a set in ROUND_SETS,
# and of the kick a combo ends in -- beside each, the clip as it was (the
# "old_kick" sabotage) and as it is:
R_UP = 0.45             # the most of its last step into contact that goes UP (0.98, the finisher 0.63 / 0.28, 0.20)
R_ACROSS = 0.60         # the least of it that goes across his front (0.18 / 0.83, 0.80)
R_IN = 0.30             # the least of it that goes into the man (+0.05, the finisher -0.15 / +0.48, +0.56)
R_SIDE = 0.30           # m: the furthest from the line he faces down that it lands (0.55, 0.83 / 0.10, 0.14)
R_CHAMBER = 75.0        # degrees the knee is folded at the most while the foot is in the air (58, 61 / 85, 85;
                        # the leg swung straight up, "no_chamber": 25, 41)
R_AIR = 0.20            # m: the ankle is "in the air" above this (it stands 0.10 on the floor)
R_LEAN = 12.0           # degrees the line from pelvis to head leans at contact (7.6, 8.0 / 18.0, 20.8;
                        # "upright_kick": 2.1, 1.9) ...
R_LEAN_AWAY = 30.0      # ... and how near to straight away from the foot (129, 106 / 8, 8)
R_SPOT = 10.0           # degrees: the finisher's face stays this near his man until the kick has landed
                        # (it turned with the body, 76 by contact / 3), and
R_SPOT_AHEAD = 2        # frames it is back on him before the chest is back in its guard (0 / 4)


def bone_yaw(rig, f, name):
    """Which way a bone faces on frame f (its rest pose's -Y, flattened):
    degrees from -Y, + toward +X (his left). body_yaw() and chest_yaw() are
    this for the pelvis and spine_03."""
    import bpy
    from mathutils import Vector
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    b = rig.pose.bones[name]
    fwd = (rig.matrix_world.to_3x3() @ b.matrix.to_3x3()) @ (b.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0)))
    return math.degrees(math.atan2(fwd.x, -fwd.y))


def round_check(rig, c, cf, fails, spin=False, label="kick"):
    """A round kick, read off the baked bones of the current action: `cf`
    its contact (0-based, as c["contact"]), `spin` the finisher's whole turn.
    It goes round into the man and not up at him; it lands in front of the
    kicker; the knee is folded before the shin goes; the body leans away
    over the standing leg; and a spinning one keeps its eyes on the man."""
    import bpy
    from mathutils import Vector
    name, N = c["name"], c["frames"]

    def at(f, bone):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        return (rig.matrix_world @ rig.pose.bones[bone].matrix).translation.copy()

    tip, before = at(cf + 1, "ball_r"), at(cf, "ball_r")
    step = tip - before
    q = c.setdefault("round", {})
    if step.length > 1e-6:
        way = step.normalized()
        q["way"] = (-way.y, -way.x, way.z)                  # into the man, to his right, up
        if way.z > R_UP or abs(way.x) < R_ACROSS or -way.y < R_IN:
            fails.append("%s: the %s comes up at its man, not round into him -- its last step goes %+.2f in, %.2f across and %+.2f up"
                         " (want %.2f in, %.2f across, no more than %.2f up)" % (name, label, -way.y, abs(way.x), way.z, R_IN, R_ACROSS, R_UP))
    q["side_cm"] = -tip.x * 100.0
    if abs(tip.x) > R_SIDE:
        fails.append("%s: the %s lands %.0f cm to one side of where he faces (no more than %.0f)" % (name, label, abs(tip.x) * 100, R_SIDE * 100))
    # the chamber: the knee's fold while the foot is in the air and before it lands
    fold = 0.0
    for f in range(1, cf + 1):
        hip, knee, ank = at(f, "thigh_r"), at(f, "calf_r"), at(f, "foot_r")
        if ank.z > R_AIR:
            fold = max(fold, 180.0 - math.degrees((hip - knee).angle(ank - knee)))
    q["chamber_deg"] = fold
    if fold < R_CHAMBER:
        fails.append("%s: the %s has no chamber -- the knee folds %.0f deg at the most before the shin goes, want %.0f" % (
            name, label, fold, R_CHAMBER))
    # the lean: pelvis to head against plumb, and away from the foot
    pel, head = at(cf + 1, "pelvis"), at(cf + 1, "head")
    line = head - pel
    lean = math.degrees(math.atan2(math.hypot(line.x, line.y), line.z))
    flat, foot = Vector((line.x, line.y, 0.0)), Vector((tip.x - pel.x, tip.y - pel.y, 0.0))
    off = math.degrees(flat.angle(-foot)) if flat.length > 1e-6 and foot.length > 1e-6 else 180.0
    q["lean_deg"], q["lean_off_deg"] = lean, off
    if lean < R_LEAN or off > R_LEAN_AWAY:
        fails.append("%s: the body does not lean away from the %s -- %.1f deg at contact, %.0f deg from straight away from the foot"
                     " (want %.0f, within %.0f)" % (name, label, lean, off, R_LEAN, R_LEAN_AWAY))
    if spin:
        head_yaw = [wrap180(bone_yaw(rig, f, "head")) for f in range(1, N + 1)]
        chest = [wrap180(bone_yaw(rig, f, "spine_03")) for f in range(1, N + 1)]
        early = max(abs(v) for v in head_yaw[:cf + 1])
        q["spot_deg"] = early
        if early > R_SPOT:
            fails.append("%s: he looks away from his man before the %s lands -- the face %.0f deg off him, no more than %.0f" % (
                name, label, early, R_SPOT))
        back = lambda v, home: next((f for f in range(cf + 1, N) if all(abs(wrap180(x - home)) < R_SPOT for x in v[f:])), N)
        ahead = back(chest, chest[0]) - back(head_yaw, 0.0)
        q["spot_ahead"] = ahead
        if ahead < R_SPOT_AHEAD:
            fails.append("%s: the head comes round no sooner than the chest -- back on his man %d frames before it, want %d" % (
                name, ahead, R_SPOT_AHEAD))


# What quality_check() wants, and from which strikes: a move's startup in
# frames decides what it has room for (a jab is two frames; it snaps and
# nothing else).
# (beside each: Saud's clips as they were / as they are, 2026-12-22)
Q_SEQ_HIPS = 0.25       # frames the hips are half way before the chest is (0.07, 0.08, 0.01 / 0.47, 0.54, 0.45)
Q_SEQ_HIPS_OF = ("Cross", "Hook", "Kick", "Uppercut", "Elbow", "LowKick")
Q_SEQ_LIMB = 0.12       # frames the chest is half way before the limb is (-0.10, -0.11 / 0.24, 0.50)
Q_SEQ_LIMB_OF = ("Cross", "Kick", "Uppercut", "LowKick")   # a hook's fist is carried by the chest, a jab is two
                                                           # frames; the elbow swings out first, so neither is it
# the share of the limb's travel in its last frame before contact
# (52, 21, 1, 3, 7 % / 78, 80, 31, 30, 36 %)
# -- every set: the old clips 51-52, 21, -3..4, 3, 7; the new 78-79, 80, 11-31, 28-30, 35-36
Q_SNAP = {"Jab": 0.65, "Cross": 0.50, "Hook": 0.08, "Kick": 0.20, "Knee": 0.20,
          "Uppercut": 0.30, "Elbow": 0.10, "LowKick": 0.20}
Q_WINDUP = {"Cross": 3.0, "Hook": 6.0, "Kick": 5.0,             # degrees the chest turns away first
            "Uppercut": 4.0, "Elbow": 6.0, "LowKick": 4.0}
Q_SINK = {"Knee": 0.4, "Kick": 0.4, "Special": 3.0,             # cm the hips load down first (the old clips 0.0-0.1;
          "Uppercut": 3.0, "LowKick": 1.0}                       # the new 0.6 on the boxer's straight legs to 2.2, the finisher 5.9)
Q_BACK = {"Cross": 0.8, "Hook": 1.5}                            # cm the hips go back onto the rear foot first
Q_HOLD_MM = 6.0         # a straight punch stays on the chin while it is active
Q_DRIVE = {"Cross": 2.0, "Hook": 3.0, "Kick": 2.0,              # degrees the chest turns on past contact
           "Uppercut": 2.0, "Elbow": 3.0, "LowKick": 2.0}
Q_THROUGH = {"Hook": 2.0, "Kick": 3.0,                          # cm the limb carries on past contact
             "Uppercut": 3.0, "Elbow": 3.0, "LowKick": 3.0}
Q_RETRACT = 0.10        # a straight punch's fist is this much further home than the chest, half way
                        # through the recovery (-0.03..-0.08 / +0.21..+0.37; a hook's is not held to it:
                        # its fist is measured along a chord its arc leaves, -0.15..+0.07)
Q_SPIN_WIND = 8.0       # degrees the finisher turns the other way first
Q_SPIN_END = 350.0      # degrees it has turned by its last frame (a whole turn, landed)


def quality_check(c, q, fails):
    name, mv = c["name"], c["move"]
    if "seq" in q:
        h, ch, t = q["seq"]
        if mv in Q_SEQ_HIPS_OF and h is not None and ch is not None and ch - h < Q_SEQ_HIPS:
            fails.append("%s: the hips do not lead the chest -- half way at frame %.2f against %.2f, want %.2f sooner" % (
                name, h, ch, Q_SEQ_HIPS))
        if mv in Q_SEQ_LIMB_OF and ch is not None and t - ch < Q_SEQ_LIMB:
            fails.append("%s: the chest does not lead the %s -- half way at frame %.2f against %.2f, want %.2f sooner" % (
                name, "fist" if c["limb"] != "rear_leg" else "leg", ch, t, Q_SEQ_LIMB))
        if mv in Q_SNAP and q["snap"] < Q_SNAP[mv]:
            fails.append("%s: no snap into contact -- %.0f %% of the travel in the last frame, want %.0f" % (
                name, q["snap"] * 100, Q_SNAP[mv] * 100))
    if mv in Q_WINDUP and q.get("windup_deg", 0.0) < Q_WINDUP[mv]:
        fails.append("%s: no wind-up -- the chest turns %.1f deg away before the blow, want %.1f" % (
            name, q.get("windup_deg", 0.0), Q_WINDUP[mv]))
    if mv in Q_SINK and q["sink_cm"] < Q_SINK[mv]:
        fails.append("%s: no load -- the hips sink %.1f cm before the blow, want %.1f" % (name, q["sink_cm"], Q_SINK[mv]))
    if mv in Q_BACK and q.get("back_cm", 0.0) < Q_BACK[mv]:
        fails.append("%s: no weight on the rear foot -- the hips go back %.1f cm before the blow, want %.1f" % (
            name, q.get("back_cm", 0.0), Q_BACK[mv]))
    if "hold_mm" in q and q["hold_mm"] > Q_HOLD_MM:
        fails.append("%s: the fist lets go of the chin -- %.1f mm off its contact while the strike is active" % (
            name, q["hold_mm"]))
    if mv in Q_DRIVE and q.get("drive_deg", 0.0) < Q_DRIVE[mv]:
        fails.append("%s: no drive through -- the chest turns %.1f deg past its contact, want %.1f" % (
            name, q.get("drive_deg", 0.0), Q_DRIVE[mv]))
    if mv in Q_THROUGH and q.get("through_cm", 0.0) < Q_THROUGH[mv]:
        fails.append("%s: no follow-through -- the limb carries %.1f cm past its contact, want %.1f" % (
            name, q.get("through_cm", 0.0), Q_THROUGH[mv]))
    if q.get("retract") is not None and mv in LINE and q["retract"] < Q_RETRACT:
        fails.append("%s: the hand comes back no sooner than the body -- %+.2f ahead of the chest half way home, want %.2f" % (
            name, q["retract"], Q_RETRACT))
    if "spin_wind_deg" in q:
        if q["spin_wind_deg"] < Q_SPIN_WIND:
            fails.append("%s: the finisher does not load -- it turns %.1f deg the other way first, want %.0f" % (
                name, q["spin_wind_deg"], Q_SPIN_WIND))
        if q["spin_end_deg"] < Q_SPIN_END:
            fails.append("%s: the finisher does not come round -- %.0f deg turned by its last frame, want %.0f" % (
                name, q["spin_end_deg"], Q_SPIN_END))
        if abs(q["spin_peak"][0] - c["contact"]) > 1 or q["spin_peak"][1] < 1.5 * q["spin_peak"][2]:
            fails.append("%s: the finisher is not fastest into its contact -- its fastest step (%.0f deg, the mean %.0f) "
                         "ends on frame %d, contact is %d" % (name, q["spin_peak"][1], q["spin_peak"][2],
                                                             q["spin_peak"][0], c["contact"]))


# ---- a low kick is one (2027-01-01): into the thigh of a man standing as
# he does, across and not up from below, sitting on the standing leg
LOW_AT = (0.45, 0.68)   # m: the ball's height at contact -- above the knee, below the hip
LOW_RISE = 7.0          # cm the hips may come up with it at the most


def low_check(c, at, rise, fails):
    cf = c["contact"] + 1
    ball, before = at(cf, "ball_r"), at(cf - 1, "ball_r")
    step = ball - before
    c["low_cm"] = ball.z * 100.0
    if not LOW_AT[0] <= ball.z <= LOW_AT[1]:
        fails.append("%s lands %.0f cm up, not on a thigh (%.0f-%.0f)" % (
            c["name"], ball.z * 100.0, LOW_AT[0] * 100.0, LOW_AT[1] * 100.0))
    if abs(step.x) < R_ACROSS * step.length:
        fails.append("%s comes up from under: %.0f %% of its last step goes across, want %.0f" % (
            c["name"], 100.0 * abs(step.x) / max(step.length, 1e-6), R_ACROSS * 100.0))
    if rise > LOW_RISE:
        fails.append("%s lifts the hip %.1f cm; a low kick sits into it (%.0f at the most)" % (
            c["name"], rise, LOW_RISE))


# ---- ... and held like a fighter's (2027-01-01, "fix girly kick make kick
# full manly"): beside each, the kick as it was and as it is
H_ANKLE = 45.0          # degrees the foot is off the shin's line at the least: firm, not pointed (32-42 / 49-68)
H_HAND_BACK = 0.25      # m the kicking side's hand is behind the hips at the least (0.06-0.12 / 0.26-0.30)
H_WRIST = 20.0          # degrees the covering hand is bent off its forearm at the most (43-58 / 6)
H_KNEE = 23.0           # degrees the standing knee is bent at the least (19-22 / 24-43)
H_HIP = 12.0            # degrees the standing hip is bent at the most: through, not sat back (16-30 / -5-9)
# No arm goes through him, on any frame: the forearms and hands stay outside
# an ellipse round the spine, this far across and this far front to back. A
# free arm sent straight from the guard to behind him went through his chest
# and out of his back, and nothing here noticed (1.13 and up clean / 0.20-0.76
# through, each also measured on the skin)
THRU_ACROSS, THRU_DEEP = 0.13, 0.09


def hip_fold(at, f):
    """How far he is folded at the standing hip, in the pelvis's own front to
    back plane: 0 is knee, hip and neck in one line, + is the butt out."""
    across = (at(f, "thigh_l") - at(f, "thigh_r")).normalized()
    flat = lambda v: (v - across * v.dot(across)).normalized()
    leg, trunk = flat(at(f, "thigh_l") - at(f, "calf_l")), flat(at(f, "neck_01") - at(f, "pelvis"))
    return math.degrees(math.atan2(leg.cross(trunk).dot(across), leg.dot(trunk)))


def hold_check(c, at, fails):
    """How a kick is held as it lands."""
    f, name = c["contact"] + 1, c["name"]
    ankle = math.degrees((at(f, "foot_r") - at(f, "calf_r")).angle(at(f, "ball_r") - at(f, "foot_r")))
    back = at(f, "hand_r").y - at(f, "pelvis").y            # forward is -Y
    fore = at(f, "hand_l") - at(f, "lowerarm_l")
    wrist = math.degrees(fore.angle(at(f, "middle_01_l") - at(f, "hand_l")))
    knee = math.degrees((at(f, "calf_l") - at(f, "thigh_l")).angle(at(f, "foot_l") - at(f, "calf_l")))
    hip = hip_fold(at, f)
    c["hold"] = dict(ankle=ankle, back_cm=back * 100.0, wrist=wrist, knee=knee, hip=hip)
    if hip > H_HIP:
        fails.append("%s sits back on the kick -- the standing hip bent %.0f deg, no more than %.0f" % (name, hip, H_HIP))
    if ankle < H_ANKLE:
        fails.append("%s points its toes -- the foot %.0f deg off the shin's line, want %.0f" % (name, ankle, H_ANKLE))
    if back < H_HAND_BACK:
        fails.append("%s: the kicking side's hand hangs by the hips -- %.0f cm behind them, want %.0f" % (
            name, back * 100.0, H_HAND_BACK * 100.0))
    if wrist > H_WRIST:
        fails.append("%s: the covering hand is bent at the wrist -- %.0f deg off the forearm, no more than %.0f" % (
            name, wrist, H_WRIST))
    if knee < H_KNEE:
        fails.append("%s: the standing leg is straight -- its knee bends %.0f deg, want %.0f" % (name, knee, H_KNEE))


def arm_check(c, rig, fails):
    """No arm through his own body, on any frame of a kick."""
    import bpy
    worst, when = 9.0, 0
    for f in range(1, c["frames"] + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        at = lambda n: (rig.matrix_world @ rig.pose.bones[n].matrix).translation.copy()
        spine = [at(n) for n in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01")]
        across = at("upperarm_l") - at("upperarm_r")
        for s in SIDES:
            el, wr, kn = at("lowerarm_" + s), at("hand_" + s), at("middle_01_" + s)
            for p in [el.lerp(wr, t) for t in (0.35, 0.55, 0.75, 1.0)] + [wr.lerp(kn, 0.6)]:
                for a, b in zip(spine, spine[1:]):
                    ab = b - a
                    t = (p - a).dot(ab) / ab.length_squared
                    if 0.0 <= t <= 1.0:
                        up = ab.normalized()
                        x = (across - up * across.dot(up)).normalized()
                        d = p - (a + ab * t)
                        r = math.hypot(d.dot(x) / THRU_ACROSS, d.dot(up.cross(x)) / THRU_DEEP)
                        if r < worst:
                            worst, when = r, f
    c["arm_clear"] = worst
    if worst < 1.0:
        fails.append("%s: an arm goes through his body -- %.2f of the way out from his spine on frame %d" % (
            c["name"], worst, when))


def verify(rig, made):
    """Does the motion do what it says, measured on what ships -- the baked
    62 bones, not the rig that posed them.

    The strike checks are the ones this file always had. It puts the fist
    or the foot where the frame says it is and measures how far forward of
    the guard it got. It is not decoration: it caught the root bone's axes
    being wrong -- the root points UP, so the forward shift was being
    written into the vertical and was driving him into the floor -- and it
    caught the torso twist dragging the already-aimed arm off target, which
    turned the hook 10 cm BACKWARDS.

    Added with the move onto the IK rig, and each proved to fail by --bite:
    every planted foot is still where the plan put it (a rolled foot's ball
    may move the 2.4 cm arc its roll about the floor allows, and nothing
    more); a jab and a cross go down a straight line; a loop closes; a walk
    lifts its feet and never crosses them; a dash leaves the floor and comes
    back to the guard; a block puts the fists at the forehead; a hit sends
    the head back, the heavy one further; Down ends on the floor and never
    goes through it; GetUp starts where Down ended and ends in the guard.

    Added 2026-12-22, how a strike is thrown (strike_quality, quality_check,
    each bitten by a "thrown:" case of --bite): the hips are half way to
    contact before the chest and the chest before the fist or foot; the
    chest turns away first and the hips load down and back; the limb snaps
    into contact; a straight punch stays on the chin while it is active; the
    body drives on past contact and an arc carries through; the fist is home
    before the body; and the finisher turns the other way first, is fastest
    into its contact, comes the whole way round and draws the longest path
    of any strike its man has. The numbers print as "Q <clip>" lines, before
    the assertion, so a failing build still shows them.

    Added 2026-09-28 with Saud's stance, each bitten the same way: the
    guard IS the stance meant (build_saud.MMA_SPEC through measure_stance,
    "upright"); a jab, cross and hook land on the chin they are thrown at
    (VICTIM_CHIN, "own_chin"); a strike leans from its own guard, not out
    of it (LEAN_IN, "abs_torso"); and in motion_hits, Saud's death lets the
    hunch go ("no_relax") and his win ends chin up ("no_chin").
    """
    import bpy
    import rig_full_ik as CR
    fails = []

    def at(frame, bone):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        return (rig.matrix_world @ rig.pose.bones[bone].matrix).translation.copy()

    def pose_of(act, frame):
        rig.animation_data.action = act
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        return {b.name: (rig.matrix_world @ b.matrix).translation.copy() for b in rig.pose.bones}

    def apart(a, b):
        return max((a[n] - b[n]).length for n in a)

    def chest_tilt(frame):
        """How far spine_03 leans toward where the chest faces (its own Z,
        flattened), degrees."""
        from mathutils import Vector
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        m = (rig.matrix_world @ rig.pose.bones["spine_03"].matrix).to_3x3()
        y, z = m.col[1], m.col[2]
        fh = Vector((z.x, z.y, 0.0)).normalized()
        return math.degrees(math.atan2(y.dot(fh), y.z))

    import build_saud as L
    specs = {"mma": L.MMA_SPEC}
    ik = ik_constants()
    by_name = {c["move"] + "@" + c["boss"]: (c, act) for c, act, _f in made}
    for c, act, frames in made:
        rig.animation_data.action = act
        N = c["frames"]
        # ---- planted feet stay planted
        worst = 0.0
        for s, marks in (c.get("plant") or {}).items():
            for f, (want, roll) in marks.items():
                got = at(f + 1, "ball_" + s)
                allow = 0.024 * 2.0 * math.sin(roll * CR.TOE_ROLL / 2.0) + 0.002
                slide = math.hypot(got.x - want.x, got.y - want.y)
                worst = max(worst, slide - allow + 0.002)
                if slide > allow:
                    fails.append("%s: the planted %s foot slides %.1f cm on frame %d" % (c["name"], s, slide * 100, f + 1))
                    break
        c["slide_mm"] = max(0.0, worst) * 1000.0
        # ---- knees bend the way knees bend: each knee's turn against its
        # rest, about its hinge, inside the side add_ik found by bending it
        # (the limits stay on the pose bones when the controls are stripped)
        for s in SIDES:
            calf, thigh = rig.pose.bones["calf_" + s], rig.pose.bones["thigh_" + s]
            rest = thigh.bone.matrix_local.inverted() @ calf.bone.matrix_local
            bad = None
            for f in range(1, N + 1, 2):
                bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
                x = (rest.inverted() @ (thigh.matrix.inverted() @ calf.matrix)).to_euler("XYZ").x
                if x < calf.ik_min_x - 0.02 or x > calf.ik_max_x + 0.02:
                    bad = (f, math.degrees(min(abs(x - calf.ik_min_x), abs(x - calf.ik_max_x))))
                    break
            if bad:
                fails.append("%s: the %s knee bends backwards, %.0f deg past straight on frame %d" % (
                    c["name"], s, bad[1], bad[0]))
            # ... and the knee stands in FRONT of the line from hip to
            # ankle, along the man's own facing (the pelvis's forward, read
            # off its rest pose, so the spin turns with him). A pole put
            # behind the knee turns the whole leg about that line and the
            # hinge's own angle never notices (2026-09-26: the knee
            # sabotage stopped biting the moment every stance had a forward
            # knee), which is why this is measured in the world as well.
            foot = rig.pose.bones["foot_" + s]
            pel = rig.pose.bones["pelvis"]
            local_fwd = pel.bone.matrix_local.to_3x3().inverted() @ __import__("mathutils").Vector((0.0, -1.0, 0.0))
            worst = (0.0, 0)
            for f in range(1, N + 1, 2):
                bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
                hip, kn, an = thigh.matrix.translation, calf.matrix.translation, foot.matrix.translation
                axis = (an - hip)
                if axis.length < 1e-6:
                    continue
                axis.normalize()
                # a STANDING leg only (the line within 50 degrees of plumb):
                # under a man sitting back on the floor, or out along a
                # kick, the line lies down and "behind it" means nothing;
                # the hinge check above still holds those
                if abs(axis.z) < 0.64:
                    continue
                off = (kn - hip) - axis * (kn - hip).dot(axis)
                fwd = (pel.matrix.to_3x3() @ local_fwd)
                fwd.z = 0.0
                if fwd.length < 1e-6:
                    continue
                fwd.normalize()
                behind = -off.dot(fwd)
                if behind > worst[0]:
                    worst = (behind, f)
            if worst[0] > 0.02:
                fails.append("%s: the %s knee is %.0f cm behind the line from hip to ankle on frame %d" % (
                    c["name"], s, worst[0] * 100.0, worst[1]))
        # ---- the hands (2026-09-24, "the best position for arm and hand"):
        # every frame of every clip is thrown with closed fists; in the
        # guard, a walk and a dash both fists are up in front of the face,
        # the elbows inside the shoulders, the wrists straight and the palms
        # toward him; and a strike's other hand stays up, covering.
        hands_check(c, rig, fails)
        # ---- loops close: the step from the last frame to the first is a
        # step like any other
        if c.get("loop"):
            first = pose_of(act, 1); last = pose_of(act, N)
            step = max(apart(pose_of(act, f + 1), pose_of(act, f)) for f in range(1, N))
            wrap = apart(first, last)
            if wrap > 1.5 * step + 0.002:
                fails.append("%s: the loop jumps %.1f cm from its last frame to its first (a step is %.1f)" % (
                    c["name"], wrap * 100, step * 100))
            rig.animation_data.action = act
        # ---- the standing loops are alive (2026-12-23): the Guard, the Block
        if c["kind"] in ("guard", "block"):
            stance_alive_check(c, rig, fails)
            rig.animation_data.action = act
        # ---- the stance is the one it is meant to be (2026-09-28): the
        # guard's first frame, measured as build_saud measures the rig
        # (measure_stance), against the stance's own intent (its SPEC)
        spec = specs.get(c["guard"])
        if c["kind"] == "guard" and spec:
            bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
            m = L.measure_stance(rig)
            c["stance_m"] = m
            miss = L.stance_misses(m, spec)
            if miss:
                fails.append("%s: not the stance it is meant to be -- %s" % (c["name"], "; ".join(
                    "%s %.2f, want %s..%s" % (k, v, "" if lo is None else lo, "" if hi is None else hi)
                    for k, v, lo, hi in miss)))
        # ---- the steps (2026-09-30): Saud's guard, walks, dashes and block
        if c["guard"] in STEPS_SETS and c["kind"] in ("guard", "walk", "dash", "block", "turn", "pivot"):
            steps_check(c, rig, fails, ik)
        elif c["guard"] in KNEE_TRACK_SETS and c["kind"] in ("guard", "walk", "dash", "block", "turn", "pivot"):
            knee_toe_check(c, rig, fails)
        # ---- every other man's steps (2026-12-23): his walks and runs
        if c["kind"] == "walk" and c["guard"] in MEN_STEPS:
            men_steps_check(c, rig, fails, ik)
        if c["kind"] == "strike" and c["guard"] in SIGNATURE and SIGNATURE[c["guard"]][0] == c["move"]:
            signature_check(c, rig, fails)
            rig.animation_data.action = act
        if c["kind"] == "strike" and not GL.is_slam(c):       # the slam has its own (motion_glove)
            tip = tip_of(c)
            guard = at(1, tip)
            contact = at(c["contact"] + 1, tip)
            end = at(N, tip)
            hip_g = at(1, "pelvis")
            hip_c = at(c["contact"] + 1, "pelvis")
            reach = (guard.y - contact.y) * 100.0       # forward is -Y
            rise = (hip_c.z - hip_g.z) * 100.0
            settle = (end - guard).length * 100.0
            c["reach_cm"], c["rise_cm"], c["settle_cm"] = reach, rise, settle
            # A strike has to travel. 12 cm is not a demanding bar -- it is the
            # bar that separates "he threw it" from "he thought about it".
            if reach < 12.0:
                fails.append("%s reaches only %.1f cm" % (c["name"], reach))
            # and it has to come back, or the next one starts from nowhere
            if settle > 22.0:
                fails.append("%s ends %.1f cm from its own guard" % (c["name"], settle))
            # he does not levitate. The browser can lift a hip and let the feet
            # follow because it is a drawing; a skeleton cannot.
            for f in (1, c["contact"] + 1, N):
                lowest = min(at(f, "ball_l").z, at(f, "ball_r").z)
                if lowest > 0.045:
                    fails.append("%s has both feet %.0f cm off the ground on frame %d"
                                 % (c["name"], lowest * 100, f))
            # a knee and a kick lift the hip; a punch does not. 8 cm, unchanged
            # since the FK build: the support foot rolling onto its ball buys
            # the rise honestly, and relaxing it would only hide the next
            # regression. The low kick is the other way (low_check): he sits
            # into it.
            if c["move"] == "LowKick":
                low_check(c, at, rise, fails)
            elif c["limb"] == "rear_leg" and rise < 8.0:
                fails.append("%s is a leg strike that lifts the hip %.1f cm" % (c["name"], rise))
            # and he leans the way the browser says he leans. A spine bone's
            # local X runs along world +X, so the obvious sign is the wrong one
            # and a jab ends up leaning away from the man it is aimed at.
            # Measured head against pelvis, not head against the world: since
            # the move onto the IK rig the body travels -- onto the support
            # foot for a kick -- and a man whose hips step forward 30 cm
            # while he leans back has a head that went forward. A spin is
            # turned back out first, about the vertical, by its own angle.
            lean = inclination(c["move"])
            if abs(lean) > 0.04:
                import mathutils
                ang = spin_angle(c, c["contact"] / float(FPS))
                rel_g = at(1, "head") - at(1, "pelvis")
                rel_c = mathutils.Matrix.Rotation(-ang, 3, "Z") @ (at(c["contact"] + 1, "head") - at(c["contact"] + 1, "pelvis"))
                went = (rel_g.y - rel_c.y) * 100.0          # + is forward
                c["lean_cm"] = went
                if lean > 0 and went < 2.0:
                    fails.append("%s should lean in and the head went %.1f cm" % (c["name"], went))
                if lean < 0 and went > -2.0:
                    fails.append("%s should lean away and the head went %.1f cm" % (c["name"], went))
                # ...and from his own guard, not out of it (2026-09-28): a
                # strike that leans in leans the chest LEAN_IN further than
                # the guard already has it -- measured toward where the
                # chest faces, so a cross's turn does not read as leaning
                # back. Written for an upright guard, the strikes' torso
                # aims straightened a hunched one (RELATIVE_TORSO).
                if lean > 0:
                    tg, tc = chest_tilt(1), chest_tilt(c["contact"] + 1)
                    c["tilt"] = (tg, tc)
                    if tc - tg < LEAN_IN:
                        fails.append("%s: the back straightens out of the guard -- spine_03 %.1f deg forward at "
                                     "contact against %.1f in the guard, want %.0f more" % (
                                         c["name"], tc, tg, LEAN_IN))
            # ---- it lands on the chin it is thrown at (VICTIM_CHIN)
            if c["move"] in LAND_X and VICTIM_CHIN.get(c["boss"]) is not None:
                dz = contact.z - VICTIM_CHIN[c["boss"]]
                c["chin_cm"] = dz * 100.0
                if abs(dz) > CHIN_TOL:
                    fails.append("%s: the fist lands %.1f cm %s the chin it is thrown at (%.3f m), want within %.1f" % (
                        c["name"], abs(dz) * 100, "over" if dz > 0 else "under", VICTIM_CHIN[c["boss"]], CHIN_TOL * 100))
            # a straight punch is straight: the wrist goes down the line from
            # the guard to the contact, off it by no more than 5 mm
            if c["move"] in LINE:
                s = {"lead_arm": "l", "rear_arm": "r"}[c["limb"]]
                a, b = at(1, "hand_" + s), at(c["contact"] + 1, "hand_" + s)
                off = 0.0
                for f in range(1, c["contact"] + 2):
                    p = at(f, "hand_" + s)
                    ab = b - a
                    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
                    off = max(off, (p - (a + ab * t)).length)
                c["line_mm"] = off * 1000.0
                if off > 0.005:
                    fails.append("%s: the fist runs %.1f cm off the straight line to its target" % (c["name"], off * 100))
            # ---- how it is thrown (2026-12-22): sequenced from the floor,
            # wound up, snapped, driven through and brought back
            c["q"] = strike_quality(rig, c)
            quality_check(c, c["q"], fails)
            # ---- a round kick is one (2026-12-23): Saud's kick and his finisher
            if c["guard"] in ROUND_SETS and c["limb"] == "rear_leg" and c["move"] in ("Kick", "Special"):
                rig.animation_data.action = act
                round_check(rig, c, c["contact"], fails, spin=c["move"] == "Special",
                            label="finisher" if c["move"] == "Special" else "kick")
            if c["guard"] in ROUND_SETS and c["move"] in ("Kick", "LowKick"):
                rig.animation_data.action = act
                hold_check(c, at, fails)
            if c["guard"] in ROUND_SETS and c["move"].endswith(("Kick", "Special")):
                rig.animation_data.action = act
                arm_check(c, rig, fails)
        elif c["kind"] == "walk":
            ground = min(at(1, "ball_l").z, at(1, "ball_r").z)
            for s in SIDES:
                high = max(at(f, "ball_" + s).z for f in range(1, N + 1)) - ground
                if high < 0.03:
                    fails.append("%s: the %s foot never lifts past %.1f cm -- it shuffles" % (c["name"], s, high * 100))
            gap = min(at(f, "ball_l").x - at(f, "ball_r").x for f in range(1, N + 1))
            c["gap_cm"] = gap * 100.0
            if gap < 0.08:
                fails.append("%s: the feet cross -- %.1f cm between them at the closest" % (c["name"], gap * 100))
            if c.get("tier") == "walk":
                walk_tier_check(c, rig, fails)
            legs_apart_check(c, rig, fails)
        elif c["kind"] in ("turn", "pivot"):
            turn_check(c, rig, act, by_name, fails)
            legs_apart_check(c, rig, fails)
            rig.animation_data.action = act
        elif c["kind"] == "dash":
            ground = min(at(1, "ball_l").z, at(1, "ball_r").z)
            air = max(min(at(f, "ball_l").z, at(f, "ball_r").z) - ground for f in range(1, N + 1))
            if air < 0.03:
                fails.append("%s: both feet leave the floor by only %.1f cm" % (c["name"], air * 100))
            back = apart(pose_of(act, 1), pose_of(act, N))
            if back > 0.01:
                fails.append("%s: ends %.1f cm from the guard it started in" % (c["name"], back * 100))
            guard = by_name.get("Guard@" + c["boss"])
            if guard and c["guard"] in STEPS_SETS:
                # ...and started in it: the first frame is the guard's
                start = apart(pose_of(guard[1], 1), pose_of(act, 1))
                if start > 0.01:
                    fails.append("%s: starts %.1f cm from the guard" % (c["name"], start * 100))
            rig.animation_data.action = act
        elif c["kind"] == "block":
            for f in range(1, N + 1, 6):
                head = at(f, "head")
                for s in SIDES:
                    fist = at(f, "hand_end_" + s)
                    if fist.z < head.z - 0.03 or fist.y > head.y:
                        fails.append("%s: the %s fist is not up at the forehead on frame %d" % (c["name"], s, f))
                        break
                    near = min(head.y - at(f, n + s).y for n in ("hand_", "middle_01_", "middle_03_"))
                    if near < BLOCK_CLEAR:
                        fails.append("%s: the %s fist is in the forehead on frame %d, %.1f cm in front of the head joint, want %.0f" % (
                            c["name"], s, f, near * 100, BLOCK_CLEAR * 100))
                        break
        elif c["kind"] == "hit":
            h0 = at(1, "head")
            c["head_back_cm"] = max((at(f, "head").y - h0.y) for f in range(1, N + 1)) * 100.0
            if c["head_back_cm"] < 6.0:
                fails.append("%s: the head goes back only %.1f cm" % (c["name"], c["head_back_cm"]))
        elif c["kind"] in ("down", "getup"):
            for f in range(1, N + 1):
                low = min(at(f, n).z for n in ("spine_01", "spine_02", "spine_03", "neck_01", "head"))
                pel = at(f, "pelvis").z
                if low < 0.06 or pel < 0.08:
                    fails.append("%s: goes through the floor on frame %d (spine %.1f cm, pelvis %.1f cm)" % (
                        c["name"], f, low * 100, pel * 100))
                    break
            if c["kind"] == "down" and not GL.is_glove(c):       # his is on his own body (motion_glove)
                pel, neck = at(N, "pelvis"), at(N, "neck_01")
                back = math.degrees((neck - pel).angle(__import__("mathutils").Vector((0, 0, 1))))
                c["down_deg"] = back
                if pel.z > 0.25 or back < 60.0 or neck.y < pel.y:
                    fails.append("%s: does not end on the floor (pelvis %.0f cm up, torso %.0f deg back)" % (
                        c["name"], pel.z * 100, back))
    # ---- the pairs
    for key in {c["boss"] for c, _a, _f in made}:
        light, heavy = by_name.get("Hit_Light@" + key), by_name.get("Hit_Heavy@" + key)
        if light and heavy and heavy[0]["head_back_cm"] <= light[0]["head_back_cm"]:
            fails.append("a heavy hit sends the head back no further than a light one")
        down, getup, guard = by_name.get("Down@" + key), by_name.get("GetUp@" + key), by_name.get("Guard@" + key)
        if down and getup:
            gap = apart(pose_of(down[1], down[0]["frames"]), pose_of(getup[1], 1))
            if gap > 0.01:
                fails.append("GetUp does not start where Down ends: %.1f cm apart" % (gap * 100))
        if getup and guard:
            gap = apart(pose_of(getup[1], getup[0]["frames"]), pose_of(guard[1], 1))
            if gap > 0.01:
                fails.append("GetUp does not end in the guard: %.1f cm from it" % (gap * 100))
    rig.animation_data.action = None
    GL.reaches(rig, made)
    H.verify(rig, made, fails)
    H.give_check(made, fails)
    G.verify(rig, made, fails)
    GL.verify(rig, made, fails)
    strikes = [c for c, _a, _f in made if c["kind"] == "strike"]
    # the finisher is the biggest move a man has: its tip draws a longer
    # path than any other strike of his
    for c in strikes:
        if c["move"] == "Special" and "q" in c:
            for o in strikes:
                if o["boss"] == c["boss"] and o is not c and "q" in o and o["q"]["travel_cm"] * 1.5 > c["q"]["travel_cm"]:
                    fails.append("%s: the finisher is not his biggest move -- its tip travels %.0f cm, %s's %.0f (want half again)" % (
                        c["name"], c["q"]["travel_cm"], o["name"], o["q"]["travel_cm"]))
    for c in strikes:
        q = c.get("q")
        if not q:
            continue
        bits = []
        if "seq" in q:
            bits.append("half way hips/chest/limb at frames %s" % "/".join("-" if v is None else "%.2f" % v for v in q["seq"]))
            bits.append("snap %.0f %%" % (q["snap"] * 100))
        for key, fmt in (("windup_deg", "wind-up %.1f deg"), ("sink_cm", "sink %.1f cm"), ("back_cm", "back %.1f cm"),
                         ("hold_mm", "hold %.1f mm"), ("drive_deg", "drive %+.1f deg"), ("through_cm", "through %+.1f cm"),
                         ("retract", "retract %+.2f"), ("travel_cm", "travel %.0f cm"), ("spin_wind_deg", "counter-turn %.1f deg"),
                         ("spin_end_deg", "turned %.0f deg")):
            if q.get(key) is not None:
                bits.append(fmt % q[key])
        if "spin_peak" in q:
            bits.append("fastest step %.0f deg ending frame %d" % (q["spin_peak"][1], q["spin_peak"][0]))
        print("        Q %s: %s" % (c["name"], "; ".join(bits)))
    assert not fails, "the motion does not move:\n  " + "\n  ".join(fails)
    if strikes:
        print("        every strike travels; the shortest reaches %.0f cm" % min(c["reach_cm"] for c in strikes))
    print("        planted feet: worst slide past the roll's own arc %.1f mm over %d clips" % (
        max(c.get("slide_mm", 0.0) for c, _a, _f in made), len(made)))
    lines = [c["line_mm"] for c in strikes if c.get("line_mm") is not None]
    if lines:
        print("        straight punches: worst %.1f mm off the line" % max(lines))
    chins = [c for c in strikes if c.get("chin_cm") is not None]
    if chins:
        w = max(chins, key=lambda c: abs(c["chin_cm"]))
        print("        punches land on the chin they are thrown at: worst %+.2f cm (%s)" % (w["chin_cm"], w["name"]))
    tilts = [c for c in strikes if c.get("tilt")]
    if tilts:
        w = min(tilts, key=lambda c: c["tilt"][1] - c["tilt"][0])
        print("        strikes lean from the guard: least %+.1f deg on the guard's lean (%s, %.1f -> %.1f), the check %+.0f" % (
            w["tilt"][1] - w["tilt"][0], w["name"], w["tilt"][0], w["tilt"][1], LEAN_IN))
    for c, _a, _f in made:
        if c.get("stance_m"):
            m = c["stance_m"]
            print("        %s: head %.3f m, %+.1f cm over the lead ankle, pitched %.1f down; shoulders %.1f/%.1f cm under it; "
                  "weight %.2f on the lead; knees %.1f/%.1f; hips bladed %.1f; spine_02 %.3f m" % (
                      c["name"], m["head_z"], m["head_over_lead_ankle"], m["head_pitch"], m["sh_l_under_head"],
                      m["sh_r_under_head"], m["weight_lead"], m["knee_l"], m["knee_r"], m["hips_blade"], m["spine02_z"]))
            # the alignment and posture keys (2026-09-30), whichever
            # measure_stance has
            more = [k for k in ("chest_bend", "skull_on_neck", "wrist_l", "wrist_r", "fist_l_over_chin", "fist_r_over_chin",
                                "shoulders_level", "sole_roll_l", "sole_roll_r", "knee_off_foot_line_l",
                                "knee_off_foot_line_r", "rear_heel") if k in m]
            if more:
                print("        %s: %s" % (c["name"], "; ".join("%s %.2f" % (k, m[k]) for k in more)))
    for key, on_ball in sorted(CHIN_ON_BALL.items()):
        landers = sorted({a for a, v in H.PAIRS if v == key and a != key})
        print("        %s's chin %.4f m, %+.1f mm from the %.4f his ball joints grounded him at (his soles stand on the floor);"
              " the %s punches land on it and moved with it" % (
                  key, CHIN_OF[key], (CHIN_OF[key] - on_ball) * 1000.0, on_ball, ", ".join(landers) or "no other set's"))
    steps = [c for c, _a, _f in made if c["guard"] in STEPS_SETS and c["kind"] in ("walk", "dash")]
    for c in steps:
        bits = ["leg reach %.4f" % c["reach"]]
        if c["kind"] == "walk":
            bits.append("knee %.0f deg at the least, pelvis step %.1f cm" % (c["knee_min"], c["jolt_cm"]))
            if "clear_l_cm" in c:
                bits.append("swing %.1f/%.1f cm" % (c["clear_l_cm"], c["clear_r_cm"]))
            if c.get("knee_off"):
                bits.append("knee off the foot's line %s" % ", ".join(
                    "%s %+.1f..%+.1f cm" % (s, v[0] * 100, v[1] * 100) for s, v in sorted(c["knee_off"].items())))
            if "support_l_cm" in c:
                bits.append("pelvis to the support foot %.1f/%.1f cm, hips turn %.1f deg (shoulders %.1f, face %.1f)" % (
                    c["support_l_cm"], c["support_r_cm"], c["hips_turn"]["hips_blade"], c["hips_turn"]["shoulders_blade"],
                    c["hips_turn"]["head_yaw"]))
            if "bound_rise_cm" in c:
                bits.append("mid-flight %+.1f cm over standing" % c["bound_rise_cm"])
        else:
            bits.append("in the air %d of %d, %s foot reaches %.1f cm, lean +%.1f deg" % (
                c["dash"]["air"], c["frames"], c["lead"], c["dash"]["reach_cm"], c["dash"]["lean_deg"]))
        if c.get("reach_cap"):
            bits.append("reach cap fired on %d frames of the first pass (%.1f cm at most)" % c["reach_cap"])
            if "reach_cap_after" in c:
                bits.append("crouch spread to %.1f cm, the cap then fired on %d frames (%.1f cm)" % (
                    (c["crouch_cm"],) + c["reach_cap_after"]))
        print("        %s: %s" % (c["name"], "; ".join(bits)))
    # the standing loops, alive (2026-12-23)
    for c in [c for c, _a, _f in made if c.get("alive")]:
        v = c["alive"]
        print("        %s: over the hips the chest tips %.2f deg, the shoulders go %.1f mm, the lead fist %.1f mm against the head "
              "(%.1f mm a frame at most), the head sways %.2f of the hips" % (
                  c["name"], v["pitch"], v["drop"], v["fist"], v["step"], v["head"]))
    # every other man's steps (2026-12-23)
    for c in [c for c, _a, _f in made if c["kind"] == "walk" and c["guard"] in MEN_STEPS and "knee_min" in c]:
        bits = ["leg reach %.4f, knee %.0f deg at the least, pelvis step %.1f cm" % (c["reach"], c["knee_min"], c["jolt_cm"])]
        if "carried" in c:
            bits.append("hips %.1f cm side to side, shoulders %.1f deg, a fist %.1f cm" % c["carried"]
                        + " (his own: %s); %+.1f cm toward the foot he stands on, each fist %.0f deg from its own foot" % (
                       own_bounds(MEN_STEPS[c["guard"]]["want"]), c.get("over_foot", float("nan")), c["against"]))
        if c.get("reach_cap") and "reach_cap_after" in c:
            bits.append("crouch spread to %.1f cm" % c["crouch_cm"])
        print("        %s: %s" % (c["name"], "; ".join(bits)))
    # the 360 locomotion (2026-10-04)
    loco = [c for c, _a, _f in made if c["kind"] in ("walk", "turn", "pivot")]
    for c in loco:
        bits = []
        if c["kind"] == "walk":
            gt = c["gait"]
            bits.append("%s tier %.0f cm/s, %d frames, duty %.2f, right %.3f behind the left, feet %.1f cm apart at the closest"
                        % (c.get("tier", "run"), c["speed"], c["frames"], gt["duty"], (gt["lag"]["r"] - gt["lag"]["l"]) % 1.0,
                           c["gap_cm"]))
            if gt.get("spread_cm"):
                bits.append("feet set %.1f cm apart across him" % gt["spread_cm"])
            if "double" in c:
                bits.append("both down at %d changes of support (%d frames)" % c["double"])
        else:
            bits.append("turns %+.1f deg" % c["turned_deg"])
            if "turn_yaw" in c:
                bits.append("starts %+.1f, ends %+.1f deg off the root's facing; %.2f / %.2f cm from the guard turned / the guard"
                            % (c["turn_yaw"] + c["turn_ends_cm"]))
            if "pivot_ends_cm" in c:
                bits.append("%.2f / %.2f cm from Run_Fwd's frames it starts and ends on" % c["pivot_ends_cm"])
        if "legs_mm" in c:
            bits.append("legs %+.1f mm into each other at the most" % c["legs_mm"])
        print("        %s: %s" % (c["name"], "; ".join(bits)))
    H.report(made)
    G.report(made)


# The bones worth drawing: the figure, not the fingers.
# The deform skeleton is the mannequin's: there is no head_end, no jaw and
# none of the shaping joints -- those live in the joint table but never
# became bones. `head` is the top of the chain and is drawn as its own
# segment, head to tail.
FIGURE = [("pelvis", "spine_01"), ("spine_01", "spine_02"), ("spine_02", "spine_03"),
          ("spine_03", "neck_01"), ("neck_01", "head"),
          ("spine_03", "clavicle_l"), ("clavicle_l", "upperarm_l"),
          ("upperarm_l", "lowerarm_l"), ("lowerarm_l", "hand_l"), ("hand_l", "hand_end_l"),
          ("spine_03", "clavicle_r"), ("clavicle_r", "upperarm_r"),
          ("upperarm_r", "lowerarm_r"), ("lowerarm_r", "hand_r"), ("hand_r", "hand_end_r"),
          ("pelvis", "thigh_l"), ("thigh_l", "calf_l"), ("calf_l", "foot_l"), ("foot_l", "ball_l"),
          ("pelvis", "thigh_r"), ("thigh_r", "calf_r"), ("calf_r", "foot_r"), ("foot_r", "ball_r")]
TERMINAL = ("hand_end_l", "hand_end_r", "ball_l", "ball_r")


def contact_sheet(rig, made, out_dir, filename):
    """A strip per clip, drawn as the skeleton itself.

    An armature does not render, and binding a mesh to judge timing is a
    ten-minute build for something an animator would not look at anyway: you
    read a strike off the rig. Each row is one clip sampled across its whole
    length, seen three-quarters from his right -- near the view the browser
    draws him in -- with the contact frame marked, the striking limb picked
    out, and every planted foot drawn as a ring where it is meant to be.
    """
    import bpy
    from PIL import Image, ImageDraw
    SH, SW, PAD = 190, 118, 4
    SAMPLES = 9

    def joints(frame):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        out = {}
        for b in rig.pose.bones:
            m = rig.matrix_world @ b.matrix
            out[b.name] = (m.translation.copy(), (m @ __import__("mathutils").Vector((0, b.length, 0))))
        return out

    rows = []
    for c, act, _frames in made:
        rig.animation_data.action = act
        cells = []
        # framed on the row's mean pelvis, not each frame's, so a man who
        # travels -- onto his support foot, falling, getting up -- is seen
        # to, and stays in the frame while he does
        sampled = [1 + int(round(i * (c["frames"] - 1) / float(SAMPLES - 1))) for i in range(SAMPLES)]
        base = sum((joints(f)["pelvis"][0] for f in sampled), __import__("mathutils").Vector()) / len(sampled)
        for i in range(SAMPLES):
            f = 1 + int(round(i * (c["frames"] - 1) / float(SAMPLES - 1)))
            J = joints(f)
            im = Image.new("RGB", (SW, SH), (14, 16, 22))
            d = ImageDraw.Draw(im)
            # Three-quarters, not side-on. A pure side view cannot tell a
            # bent torso from a shoulder line turned edge-on, and it fooled
            # me into reading the round kick's counter-rotating arm as a man
            # folded in half. At 35 degrees both read.
            ca, sa = math.cos(math.radians(35.0)), math.sin(math.radians(35.0))

            def px(v):
                u = (v.x - base.x) * sa - (v.y - base.y) * ca
                return (SW * 0.5 + u * 150.0, SH - 16 - v.z * 92.0)
            lit = {"lead_arm": ("upperarm_l", "lowerarm_l", "hand_l"),
                   "rear_arm": ("upperarm_r", "lowerarm_r", "hand_r"),
                   "rear_leg": ("thigh_r", "calf_r", "foot_r")}.get(c["limb"], ())
            d.line([(0, SH - 16), (SW, SH - 16)], fill=(34, 38, 50))
            for s, marks in (c.get("plant") or {}).items():
                if f - 1 in marks:
                    x, y = px(marks[f - 1][0])
                    d.ellipse([x - 6, y - 3, x + 6, y + 3], outline=(80, 170, 120))
            for a, b in FIGURE:
                if a not in J or b not in J:
                    continue
                col = (232, 186, 88) if a in lit else (150, 158, 178)
                w = 3 if a in lit else 2
                d.line([px(J[a][0]), px(J[b][0])], fill=col, width=w)
            if "head" in J:                      # the skull, drawn at its tail
                x, y = px(J["head"][1])
                d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(206, 212, 228))
            for nm in TERMINAL:
                if nm in J:
                    x, y = px(J[nm][0])
                    d.ellipse([x - 3.5, y - 3.5, x + 3.5, y + 3.5], fill=(206, 212, 228))
            if f == c["contact"] + 1 and c["contact"] >= 0:
                d.rectangle([0, 0, SW - 1, SH - 1], outline=(232, 74, 92), width=2)
                d.text((5, 4), "contact", fill=(232, 74, 92))
            else:
                d.text((5, 4), "%d" % f, fill=(96, 104, 124))
            cells.append(im)
        rows.append((c, cells))

    W = PAD + SAMPLES * (SW + PAD)
    H = PAD + len(rows) * (SH + 20 + PAD)
    sheet = Image.new("RGB", (W, H), (9, 10, 14))
    dd = ImageDraw.Draw(sheet)
    for r, (c, cells) in enumerate(rows):
        y = PAD + r * (SH + 20 + PAD)
        label = "%s  %s  %.2fs  %d frames" % (c["name"], c["display"], c["seconds"], c["frames"])
        if c["kind"] == "walk":
            label += "   %s tier, %s, %.0f cm/s" % (c.get("tier", "run"), c["dir"], c["speed"])
        elif c["kind"] in ("turn", "pivot"):
            label += "   turns %+.0f deg" % c["turn"]
        if c.get("reach_cm") is not None and c["limb"]:
            label += "   reach %.0f cm" % c["reach_cm"]
        dd.text((PAD + 2, y + 4), label, fill=(226, 228, 236))
        for i, im in enumerate(cells):
            sheet.paste(im, (PAD + i * (SW + PAD), y + 18))
    out = os.path.join(out_dir, filename)
    sheet.save(out)
    rig.animation_data.action = None
    print("        contact sheet %s (%dx%d)" % (os.path.basename(out), W, H))
    return out


# ======================================================================= bite
# sabotages that break the plan, not the motion: check() is what holds them
PLAN_SABOTAGE = {"two_cycles", "turn_long", "parried_short"}


def bite():
    """Each motion check added with the IK rig, made to fail by breaking the
    one thing it guards -- and the same clips, unbroken, passing. A check
    that cannot fail is not a check."""
    # Two cases break on the boxer's guard: Saud's MMA stance is solved with
    # its knees forward and its lead palm squared, so on it those two
    # mechanisms can fail without showing -- the boxer's cannot.
    every = {c["name"]: c for c in plan(("saud", "street", "bosses"))}
    cases = [
        ("planted feet",   "plant",  ["A_Saud_Cross", "A_Saud_Kick"],  "slides"),
        ("knees forward",  "knee",   ["A_Street_Guard"],                 "behind the line"),
        ("straight punch", "line",   ["A_Saud_Jab"],                   "off the straight line"),
        ("feet cross",     "cross",  ["A_Saud_Run_Left"],              "the feet cross"),
        ("through floor",  "sink",   ["A_Saud_Down"],                  "through the floor"),
        ("getup start",    "getup",  ["A_Saud_Down", "A_Saud_GetUp"],  "does not start where Down ends"),
        ("closed fists",   "fists",  ["A_Saud_Guard"],                 "hand is open"),
        ("guard hands",    "guard",  ["A_Saud_Guard"],                 "not up in front of the face"),
        ("palms in",       "palms",  ["A_Street_Guard"],                 "palm faces the opponent"),
        ("covering hand",  "tuck",   ["A_Street_Cross"],               "not up in front of the face"),
        # the hits (motion_hits)
        ("hands stay up",  "arms_drop",  ["A_Saud_Hit_Head_Straight", "A_Street_Hit_Head_Straight"], "drops to the waist"),
        ("reaction's way", "react_sign", ["A_Saud_Hit_Head_Side", "A_Saud_Hit_Body_Front"], "want 4"),
        ("arms follow",    "arms_snap",  ["A_Saud_Hit_Head_Straight", "A_Boss_Hit_Heavy"], "a hand jumps"),
        ("body leads",     "arms_snap",  ["A_Saud_Hit_Body_Front", "A_Street_Hit_Light"], "do not follow the body"),
        ("win is alive",   "still_win",  ["A_Saud_Victory"],            "stands still"),
        # every man's win, alive and his own (2026-12-23): motion_hits.WINS
        ("win: every man's is alive", "still_win", ["A_Street_Victory", "A_Boss_Victory", "A_Saqr_Victory", "A_Zayos_Victory"], "stands still"),
        ("win: his own way", "win_same", ["A_Zayos_Victory", "A_Saqr_Victory", "A_Boss_Victory"], "the win is not his own way"),
        ("win: the street man's", "win_same", ["A_Street_Victory"],     "the win is not his own way"),
        ("win: every pump",  "one_pump", ["A_Street_Victory"],          "in the air"),
        ("boss kick height", "high_kick", ["A_Boss_Kick", "A_Saqr_Kick", "A_Saud_Pair_Boss_Kick", "A_Saud_Pair_Saqr_Kick"], "above its mark"),
        ("fall ends as Down", "fall_end", ["A_Saud_Down", "A_Saud_Down_Side"], "does not end where Down ends"),
        ("combo lands",    "combo_short", ["A_Saud_Jab", "A_Saud_Cross", "A_Saud_Combo_Jab_Cross"], "alone it reaches"),
        ("pair lands",     "pair_far",  ["A_Street_Jab", "A_Saud_Pair_Street_Jab"], "misses its mark"),
        ("chests apart",   "pair_close", ["A_Street_Jab", "A_Saud_Pair_Street_Jab"], "the chests are"),
        # the end of a fight (motion_hits, 2026-09-28)
        ("death lies flat", "death_sit", ["A_Saud_Death"],             "does not lie dead"),
        ("victory raised", "victory_low", ["A_Street_Victory"],        "is not raised"),
        ("block in front", "block_in", ["A_Saud_Block"],               "in the forehead"),
        # Saud's stance of 2026-09-28
        ("stance",         "upright",  ["A_Saud_Guard"],                "not the stance it is meant to be"),
        ("punch height",   "own_chin", ["A_Saud_Jab", "A_Street_Jab"],  "the chin it is thrown at"),
        ("lean from guard", "abs_torso", ["A_Saud_Jab", "A_Saud_Cross", "A_Saud_Hook", "A_Saud_Knee"],
         "straightens out of the guard"),
        ("death relaxes",  "no_relax", ["A_Saud_Death"],                "does not lie dead"),
        ("victory chin",   "no_chin",  ["A_Saud_Victory"],              "the chin is not up"),
        # Saud's steps (2026-09-30, "improve steps"): steps_check
        ("sole on floor",  "ball_ground",     ["A_Saud_Guard"],         "sole is"),
        ("knee over toes", "knee_fwd_pole",   ["A_Saud_Run_Fwd"],       "the foot's line"),
        ("knee screw",     "knee_screw",      ["A_Saud_Run_Left"],      "its toes"),
        ("walk knee",      "straight_stance", ["A_Saud_Run_Fwd"],       "knee locks"),
        ("walk jolt",      "straight_stance", ["A_Saud_Run_Fwd"],       "pelvis jolts"),
        ("walk reach",     "straight_stance", ["A_Saud_Run_Fwd"],       "of its length"),
        ("walk support",   "flat_pelvis",     ["A_Saud_Run_Fwd"],       "at its mid-stance"),
        ("side bound",     "dip_bound",       ["A_Saud_Run_Left"],      "a bound rises"),
        ("dash air",       "feet_down_dash",  ["A_Saud_Dash_Fwd"],      "in the air on only"),
        ("dash reach",     "feet_down_dash",  ["A_Saud_Dash_Fwd"],      "reach along the heading"),
        ("dash lean",      "feet_down_dash",  ["A_Saud_Dash_Fwd"],      "lean added"),
        ("swing clears",   "low_swing",       ["A_Saud_Run_Fwd"],       "clears only"),
        ("hips turn",      "still_hips",      ["A_Saud_Run_Fwd"],       "hips turn only"),
        ("all of him walks", "nailed",        ["A_Saud_Walk_Fwd", "A_Saud_Run_Fwd"], "only his legs walk"),
        # how a strike is thrown (2026-12-22): strike_curves, spin_angle,
        # quality_check
        ("thrown: hips lead",      "no_sequence", ["A_Saud_Cross", "A_Saud_Hook", "A_Saud_Kick"], "the hips do not lead the chest"),
        ("thrown: chest leads",    "no_sequence", ["A_Saud_Cross", "A_Saud_Kick"],  "the chest does not lead the"),
        ("thrown: wind-up",        "no_windup",   ["A_Saud_Cross", "A_Saud_Hook", "A_Saud_Kick"], "no wind-up"),
        ("thrown: load",           "no_windup",   ["A_Saud_Knee", "A_Saud_Kick"],   "no load"),
        ("thrown: rear foot",      "no_windup",   ["A_Saud_Cross", "A_Saud_Hook"],  "no weight on the rear foot"),
        ("thrown: snap",           "slow_snap",   ["A_Saud_Jab", "A_Saud_Cross", "A_Saud_Kick"], "no snap into contact"),
        ("thrown: held",           "let_go",      ["A_Saud_Jab", "A_Saud_Cross"],   "lets go of the chin"),
        ("thrown: drive",          "no_drive",    ["A_Saud_Cross", "A_Saud_Hook"],  "no drive through"),
        ("thrown: follow-through", "no_drive",    ["A_Saud_Hook", "A_Saud_Kick"],   "no follow-through"),
        ("thrown: hand home",      "slow_hand",   ["A_Saud_Jab", "A_Saud_Cross"],   "comes back no sooner"),
        ("thrown: finisher loads", "no_windup",   ["A_Saud_Special"],               "the finisher does not load"),
        ("thrown: finisher sinks", "no_windup",   ["A_Saud_Special"],               "no load"),
        ("thrown: finisher round", "spin_linear", ["A_Saud_Special"],               "does not come round"),
        ("thrown: finisher fast",  "spin_linear", ["A_Saud_Special"],               "not fastest into its contact"),
        ("thrown: finisher big",   "spin_none",   ["A_Saud_Kick", "A_Saud_Special"], "not his biggest move"),
        ("thrown: as it was",      "one_curve",   ["A_Street_Cross", "A_Boss_Hook", "A_Saqr_Kick"], "do not lead"),
        # a low kick is one (2027-01-01): low_check
        ("low kick: on the thigh",  "low_high",  ["A_Saud_LowKick"],     "not on a thigh"),
        ("low kick: sits into it",  "low_high",  ["A_Saud_LowKick"],     "lifts the hip"),
        ("low kick: across",        "low_under", ["A_Saud_LowKick"],     "comes up from under"),
        # a round kick is one (2026-12-23, "fix wronge kick pose"): round_check
        ("round: not up",          "old_kick",     ["A_Saud_Kick", "A_Saud_Special"], "comes up at its man"),
        ("round: in front",        "old_kick",     ["A_Saud_Kick", "A_Saud_Special"], "to one side of where he faces"),
        ("round: chamber",         "no_chamber",   ["A_Saud_Kick", "A_Saud_Special"], "has no chamber"),
        ("round: leans away",      "upright_kick", ["A_Saud_Kick", "A_Saud_Special"], "does not lean away"),
        ("round: eyes on him",     "no_spotting",  ["A_Saud_Special"],                "looks away from his man"),
        ("round: head first",      "no_spotting",  ["A_Saud_Special"],                "no sooner than the chest"),
        ("round: the combo's",     "old_kick",     ["A_Saud_Jab", "A_Saud_Cross", "A_Saud_Kick", "A_Saud_Combo_Jab_Cross_Kick"], "Combo_Jab_Cross_Kick: the kick comes up"),
        # the other men's kicks, round since 2027-01-01: the old straight leg comes up
        ("round: street man's",    "old_kick",     ["A_Street_Kick"],                 "comes up at its man"),
        ("round: AL-WAHSH's",      "old_kick",     ["A_Boss_Kick"],                   "comes up at its man"),
        ("round: AL-SAQR's",       "old_kick",     ["A_Saqr_Kick"],                   "comes up at its man"),
        # held like a fighter's (2027-01-01): hold_check
        ("hold: toes",             "dainty",       ["A_Saud_Kick"],                   "points its toes"),
        ("hold: hand",             "dainty",       ["A_Saud_Kick"],                   "hangs by the hips"),
        ("hold: wrist",            "limp",         ["A_Saud_Kick"],                   "bent at the wrist"),
        ("hold: arm through him",  "first_try",    ["A_Saud_Kick"],                   "goes through his body"),
        ("hold: knee",             "dainty",       ["A_Saud_Kick"],                   "standing leg is straight"),
        ("hold: hips through",     "sat_back",     ["A_Saud_Kick"],                   "sits back on the kick"),
        ("hold: low kick hips",    "sat_back",     ["A_Saud_LowKick"],                "sits back on the kick"),
        # the bosses (2026-10-03): a heavier man is moved less by a blow
        ("boss knees",     "knee_fwd_pole", ["A_Boss_Guard", "A_Zayos_Run_Fwd", "A_Saqr_Run_Left"], "its toes"),
        ("street knees",   "knee_fwd_pole", ["A_Street_Guard", "A_Street_Block", "A_Street_Run_FwdRight"], "inside its toes"),
        ("boss signature", "no_signature", ["A_Boss_Hook", "A_Saqr_Kick", "A_Zayos_Cross"], "his own strike"),
        ("heavy men give", "no_give", ["A_Saud_Hit_Head_Straight", "A_Zayos_Hit_Head_Straight"], "for his weight"),
        # the defence (2026-12-23, "improve defense"): motion_guard's verify
        ("defence: guard gives",        "stiff_guard",    ["A_Saud_Block", "A_Saud_Block_Hit_Light", "A_Saud_Block_Hit_Heavy"], "his guard does not give"),
        ("defence: heavy is more",      "heavy_as_light", ["A_Saud_Block_Hit_Light", "A_Saud_Block_Hit_Heavy"], "no further than a light one"),
        ("defence: fists clear",        "fists_through",  ["A_Saud_Block_Hit_Heavy"],              "in the forehead"),
        ("defence: fists first",        "fists_late",     ["A_Street_Block_Hit_Heavy"],            "it goes first"),
        ("defence: give comes back",    "give_stuck",     ["A_Saud_Block_Hit_Light"],              "from the Block it started in"),
        ("defence: give from Block",    "off_block",      ["A_Saud_Block", "A_Saud_Block_Hit_Light"], "from the first frame of his Block"),
        ("defence: heavy men give less", "no_give",       ["A_Saud_Block_Hit_Heavy", "A_Zayos_Block_Hit_Heavy"], "for his weight"),
        ("defence: parry beats",        "no_beat",        ["A_Saud_Block", "A_Saud_Parry"],        "beats only"),
        ("defence: parry in time",      "late_beat",      ["A_Saud_Parry"],                        "is not out until frame"),
        ("defence: parry across",       "beat_straight",  ["A_Saud_Parry"],                        "does not cross his centre line"),
        ("defence: parry on the line",  "parry_high",     ["A_Saud_Parry"],                        "stays up at his brow"),
        ("defence: parry rear hand",    "parry_drops",    ["A_Saud_Parry"],                        "the rear fist leaves his head"),
        ("defence: parry shoulders",    "parry_arm_only", ["A_Saud_Parry"],                        "do not come in behind the beat"),
        ("defence: parried opens",      "parried_shut",   ["A_Street_Parried"],                    "his chest does not open"),
        ("defence: parried hands",      "parried_hands",  ["A_Street_Parried"],                    "do not leave his guard"),
        ("defence: parried stays open", "parried_blink",  ["A_Street_Parried"],                    "he is open for"),
        ("defence: parried thrown back", "parried_upright", ["A_Boss_Parried"],                    "not thrown back off his strike"),
        ("defence: parried arms first", "arms_late",      ["A_Saqr_Parried"],                      "takes his arms first"),
        ("defence: parried arms' speed", "arms_snatch",   ["A_Street_Parried"],                    "a hand jumps"),
        ("defence: parried recovers",   "give_stuck",     ["A_Zayos_Guard", "A_Zayos_Parried"],    "from the guard it started in"),
        ("defence: parried is his own", "parried_short",  ["A_Street_Parried"],                    "the game holds a man parried"),
        # every other man's steps (2026-12-23, "improve motion"): men_steps_check,
        # and the three things his rolled foot needed
        ("men: no locked leg",      "men_stiff",  ["A_Street_Run_Fwd", "A_Zayos_Walk_Fwd"],  "a locked knee"),
        ("men: knees bend",         "men_stiff",  ["A_Saqr_Run_Fwd", "A_Boss_Run_Back"],      "knee locks at"),
        ("men: no drop in a frame", "men_stiff",  ["A_Saqr_Run_Left", "A_Boss_Run_Fwd"],      "pelvis jolts"),
        ("men: all of him walks",   "nailed",     ["A_Street_Walk_Fwd", "A_Boss_Run_Fwd", "A_Saqr_Walk_Back"], "does not carry himself his own way"),
        ("men: his own carriage",   "men_same",   ["A_Zayos_Run_Fwd", "A_Boss_Walk_Fwd", "A_Street_Run_Back"], "does not carry himself his own way"),
        ("men: rolled foot down",   "sole_zero",  ["A_Boss_Walk_Left", "A_Street_Walk_Right"], "is meant down"),
        ("men: running foot down",  "sole_zero",  ["A_Boss_Run_Fwd"],                         "its ball is"),
        # which way, not only how much (2026-12-23): carried_way, Saud's steps too
        ("steps: hips over the foot", "sway_away", ["A_Saud_Run_Fwd", "A_Zayos_Walk_Fwd"],    "do not go over the foot"),
        ("steps: shoulders against", "with_hips", ["A_Saud_Walk_Fwd", "A_Boss_Run_Fwd"],      "turn with his hips"),
        ("steps: fists against",    "same_side",  ["A_Saud_Walk_Back", "A_Street_Run_Back"],  "with the foot on its own side"),
        ("men: knee on rolled foot", "no_repole", ["A_Boss_Run_Left", "A_Zayos_Walk_Left"],   "inside its toes"),
        ("men: palms stay in",      "men_palms",  ["A_Saqr_Run_Fwd", "A_Saqr_Pivot_180"],     "palm faces the opponent"),     # the turn is what bites; his run is what turn_check holds it to
        # the standing loops alive (2026-12-23): stance_alive_check
        ("alive: the guard breathes",   "statue",    ["A_Saud_Guard", "A_Saqr_Guard"],       "nothing over his hips moves"),
        ("alive: the block breathes",   "statue",    ["A_Street_Block", "A_Zayos_Block"],    "nothing over his hips moves"),
        ("alive: starts on the stance", "life_late", ["A_Saud_Guard", "A_Boss_Block"],       "first frame is not the stance"),
        ("alive: a big man's breath",   "life_same", ["A_Zayos_Guard"],                      "nothing over his hips moves the way he does"),
        ("alive: Saud's own head",      "life_same", ["A_Saud_Guard"],                       "his own way is"),
        ("alive: the street man's own", "life_same", ["A_Street_Guard"],                     "his own way is"),
        ("alive: the weave is his",     "life_same", ["A_Boss_Guard", "A_Boss_Block"],       "his own way is"),
        ("alive: a stance, not a dance", "jelly",    ["A_Saud_Guard", "A_Street_Block"],     "a stance, not a dance"),
        # 360 locomotion (2026-10-04): the walk tier, the diagonals, the
        # turns and the pivot -- and two rules of the plan, which check()
        # holds (PLAN_SABOTAGE: the plan itself is made broken)
        ("diagonal feet",  "diag_cross",  ["A_Saud_Run_FwdLeft"],            "the feet cross"),
        ("walk no flight", "walk_hop",    ["A_Saud_Walk_Left"],              "it hops"),
        ("walk double",    "no_double",   ["A_Saud_Walk_Fwd"],               "no double support"),
        # (on the forward walk since 2026-12-23: with every man's legs a runner's, a sideways
        # walk brought in to 2 cm keeps one foot ahead of the other and its legs clear)
        ("legs apart",     "narrow_walk", ["A_Street_Walk_Fwd"],             "into each other"),
        ("turn turns",     "turn_still",  ["A_Saud_Guard", "A_Saud_Turn_L90"], "over its length, want"),
        ("turn starts",    "turn_still",  ["A_Saud_Guard", "A_Saud_Turn_L90"], "the body starts turned"),
        ("turn from guard", "turn_still", ["A_Saud_Guard", "A_Saud_Turn_L90"], "does not start in the guard"),
        ("turn ends guard", "turn_short", ["A_Boss_Guard", "A_Boss_Turn_180"], "cm from the guard"),
        ("turn ends facing", "turn_short", ["A_Boss_Guard", "A_Boss_Turn_180"], "the body ends turned"),
        ("turn length",    "turn_long",   ["A_Saud_Guard", "A_Saud_Turn_L90"], "the game holds the turn"),
        ("pivot turns",    "pivot_still", ["A_Saud_Run_Fwd", "A_Saud_Pivot_180"], "the pivot turns"),
        ("pivot phase",    "pivot_off",   ["A_Street_Run_Fwd", "A_Street_Pivot_180"], "into Run_Fwd's phase"),
        ("pivot no drop",  "pivot_snap",  ["A_Street_Run_Fwd", "A_Street_Pivot_180"], "A_Street_Pivot_180: the pelvis jolts"),
        # AL-SAQR's glove (motion_glove), on his own body
        ("glove: off the floor",    "no_prop",    ["A_Saqr_Down"],                        "through the floor"),
        ("glove: sat up over knees", "sat_up",     ["A_Saqr_Down"],                        "does not lie down"),
        ("glove: the slam lands",   "short_slam", ["A_Saqr_Jab"],                          "the glove lands"),
        ("glove: he steps in",      "no_step",    ["A_Saqr_Jab"],                          "does not step in"),
        ("glove: two hops to win",  "no_hop",     ["A_Saqr_Victory"],                      "he hops"),
        ("glove: he covers",        "flat_block", ["A_Saqr_Guard", "A_Saqr_Block"],        "does not tip forward"),
        ("pivot knees",    "men_stiff",   ["A_Saqr_Run_Fwd", "A_Saqr_Pivot_180"],     "A_Saqr_Pivot_180: the l knee locks"),
        ("one cycle a tier", "two_cycles", ["A_Saud_Walk_Fwd"],             "cycles"),
    ]
    # The POSTURE track's keys, proved on the clip path (2026-09-30): each
    # needs a name from build_saud that lands with that track (the stance
    # of 2026-09-28 kept as a sabotage, the stance check's new keys), so
    # each waits, and says so, until it is there.
    import build_saud as L
    pending = [
        ("stance keys",    "craned",      ["A_Saud_Guard"], "chest_bend",
         lambda: hasattr(L, "MMA_GUARD_2026_09_28") and "chest_bend" in L.MMA_SPEC),
        ("soles level",    "rolled_sole", ["A_Saud_Guard"], "sole_roll_r",
         lambda: hasattr(L, "roll_sole") and "sole_roll_r" in L.MMA_SPEC),
    ]
    waiting = [label for label, _s, _n, _e, ready in pending if not ready()]
    cases += [(label, sab, names, expect) for label, sab, names, expect, ready in pending if ready()]
    if os.environ.get("BITE_ONLY"):
        cases = [cs for cs in cases if os.environ["BITE_ONLY"] in cs[0]]
    results = []
    for label, sab, names, expect in cases:
        for broken in (False, True):
            import motion_ik as M
            import rig_full_ik as CR
            SABOTAGE.clear(); M.SABOTAGE_HANDS.clear(); M.SABOTAGE_GROUND.clear(); CR.SABOTAGE.clear()
            if broken:
                SABOTAGE.add(sab)
                if sab == "fists":
                    M.SABOTAGE_HANDS.add("fists")
                if sab == "ball_ground":
                    M.SABOTAGE_GROUND.add("ball")
                if sab == "rolled_sole":
                    CR.SABOTAGE.add("rolled_sole")
            msg, src = None, every
            if sab in PLAN_SABOTAGE:
                # a rule of the plan: the plan made with the sabotage on (or
                # off), and check() run on all of it
                src = {c["name"]: c for c in plan(("saud", "street", "bosses"))}
                try:
                    check(list(src.values()))
                except AssertionError as e:
                    msg = "the plan does not hold:\n  " + str(e)
            if msg is None:
                clips = [dict(src[n]) for n in names]
                rig, made = author_all(clips)
                try:
                    verify(rig, made)
                except AssertionError as e:
                    msg = str(e)
            if broken:
                # the line the case matched (a sabotage may fail other
                # checks first; the line shown is the one that was wanted)
                lines = [ln.strip() for ln in (msg or "").split("\n")[1:]]
                hit = next((ln for ln in lines if expect in ln), None)
                results.append((label, msg is not None and expect in msg,
                                hit if hit else (lines[0] if lines else (msg or "did not bite"))))
            else:
                results.append((label + " (clean)", msg is None, msg.split("\n")[1].strip() if msg else "passes"))
    SABOTAGE.clear()
    import motion_ik as M
    import rig_full_ik as CR
    M.SABOTAGE_HANDS.clear(); M.SABOTAGE_GROUND.clear(); CR.SABOTAGE.clear()
    print("\n%-26s %s" % ("check", "when its mechanism is broken -- and when it is not"))
    for label, ok, msg in results:
        print("  %-30s %s  %s" % (label, "OK     " if ok else "WRONG  ", msg[:96]))
    n = sum(1 for _, ok, _ in results if ok)
    print("  %d of %d as they should be" % (n, len(results)))
    if waiting:
        print("  %d case%s waiting on build_saud (the POSTURE track): %s" % (
            len(waiting), "s" if len(waiting) > 1 else "", ", ".join(waiting)))
    return n == len(results)


# ======================================================================= main
def main():
    argv = sys.argv[1:]
    root = os.path.join(PROJECT, "Content", "Animation")
    if "--out" in argv:
        root = os.path.abspath(argv[argv.index("--out") + 1])
    who = ("bosses", "saud", "street")
    if "--who" in argv:
        who = (argv[argv.index("--who") + 1],)
        assert who[0] in FOLDER, "--who is one of %s" % sorted(FOLDER)

    clips = plan(who)
    check(clips)
    if "--check" in argv:
        print("checks pass: %d clips" % len(clips))
        return
    if "--bite" in argv:
        sys.exit(0 if bite() else 1)
    describe(clips)
    if "--describe" in argv:
        return
    build(clips, root, sheet="--sheet" in argv)


if __name__ == "__main__":
    main()
