"""SAUD — Kuwait Fighter :: tables -> Data Assets
==============================================================================
The gameplay layer runs on Data Assets, because an asset can hold a gameplay
tag, an ability class and a montage reference, and a DataTable row cannot.
The NUMBERS still come from the browser project, though, and they always will
— so this generates the assets from Content/Data rather than asking anyone to
type them twice.

    assets/*.js  ──(export.mjs)──>  Content/Data/*.csv  ──(this)──>  /Game/Data/DA_*

Editing a generated asset by hand works until the next run overwrites it. If a
number is wrong, it is wrong in the browser project; fix it there, re-export,
re-run this.

What it decides that the CSV cannot:

  The tag. DT_Attacks says an attack's family is "Box"; the asset carries
  Saud.Attack.Box.Jab, which is a family AND an identity in one value, and
  is why a cracked wall can ask for any punch.

  The cue tags. Which impact a strike plays is a property of the strike, and
  is derived here from whether it is heavy rather than authored per row.

  The fight styles. DT_Fighters says an archetype's reach, rhythm and move
  list; a style says what it does with them -- where it stands, how it moves
  while it waits, and which of its moves is worth throwing from where it is.
  That is derived here from the same row rather than authored, so the styles
  cannot drift away from the numbers they came from.

RUN IT INSIDE THE EDITOR, same as build_levels.py:

    exec(open(r"<project>/Tools/levels/build_data_assets.py").read())

Outside the editor it prints what it would make and exits, which is how it was
checked without an engine.
==============================================================================
"""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(PROJECT, "Content", "Data")
OUT = "/Game/Data/Generated"

# The browser's attack keys against the tags the gameplay layer dispatches on.
# An attack here with no entry is a hard stop rather than an untagged asset:
# an untagged attack is one no gate will ever accept, and that failure is
# invisible until someone cannot break a wall.
ATTACK_TAGS = {
    "Jab":     "Saud.Attack.Box.Jab",
    "Cross":   "Saud.Attack.Box.Cross",
    "Hook":    "Saud.Attack.Box.Hook",
    "Kick":    "Saud.Attack.Kick.Roundhouse",
    "Knee":    "Saud.Attack.Kick.Knee",
    "Special": "Saud.Attack.Rage",
    "Uppercut": "Saud.Attack.Box.Uppercut",
    "Elbow":    "Saud.Attack.Box.Elbow",
    "LowKick":  "Saud.Attack.Kick.Low",
}
TALENT_TAGS = {
    "Vault":     "Saud.Talent.Vault",
    "DashLeap":  "Saud.Talent.DashLeap",
    "PowerKick": "Saud.Talent.PowerKick",
    "Haymaker":  "Saud.Talent.Haymaker",
    "HawkFist":  "Saud.Talent.HawkFist",
    # Not in the browser build's talents.js: these two exist only in the
    # engine port so far, and are declared here so the assets can be made.
    "Jump":      "Saud.Talent.Jump",
    "Climb":     "Saud.Talent.Climb",
}
# Talents the engine adds. Kept beside the table rather than in it, because
# the table is generated from the browser project and this is not.
ENGINE_ONLY_TALENTS = [
    dict(Name="Jump", DisplayName="JUMP", DisplayNameArabic="قفزة عالية",
         Icon="⤒", ManaCost=0,
         Description="Get over things. Until you find it, your feet stay on the floor."),
    dict(Name="Climb", DisplayName="CLIMB", DisplayNameArabic="تسلق",
         Icon="⇡", ManaCost=0,
         Description="Pull up onto any ledge, not only the ones someone left for you."),
]


def read(name):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        raise SystemExit("missing %s — run: node Tools/export/export.mjs --api" % path)
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(row, key, default=0.0):
    try:
        return float(row.get(key, default))
    except (TypeError, ValueError):
        return default


def truthy(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def plan_attacks():
    out = []
    for row in read("DT_Attacks.csv"):
        name = row["Name"]
        tag = ATTACK_TAGS.get(name)
        if not tag:
            raise SystemExit(
                "attack '%s' has no gameplay tag. Add it to ATTACK_TAGS here and to\n"
                "SaudGameplayTags.h, then re-run." % name)
        heavy = truthy(row.get("bHeavy"))
        out.append(dict(
            asset="DA_Attack_%s" % name,
            AttackTag=tag,
            DisplayName=name,
            Startup=num(row, "Startup"), Active=num(row, "Active"),
            Recovery=num(row, "Recovery"),
            Damage=num(row, "Damage"), Reach=num(row, "Reach"),
            DepthTolerance=num(row, "DepthTolerance", 80),
            Knockback=num(row, "Knockback"),
            StaminaCost=num(row, "StaminaCost"),
            ManaCost=0.0,
            bHeavy=heavy,
            bMultiHit=truthy(row.get("bMultiHit")),
            # Bosses shrug most knockdowns off; the chance lives on the strike
            # and the resistance on the fighter, so neither has to know the other.
            KnockdownChance=0.45 if heavy else 0.0,
            WhooshCue="Saud.Cue.Whoosh.Heavy" if heavy else "Saud.Cue.Whoosh.Light",
            ImpactCue="Saud.Cue.Hit.Heavy" if heavy else "Saud.Cue.Hit.Light",
            MotionWarpDistance=num(row, "Reach") * 0.6,
        ))
    return out


def plan_talents():
    rows = read("DT_Talents.csv")
    rows = rows + [dict(r) for r in ENGINE_ONLY_TALENTS]
    out = []
    for row in rows:
        name = row["Name"]
        tag = TALENT_TAGS.get(name)
        if not tag:
            raise SystemExit("talent '%s' has no gameplay tag." % name)
        out.append(dict(
            asset="DA_Talent_%s" % name,
            TalentTag=tag,
            DisplayName=row.get("DisplayName", name),
            DisplayNameArabic=row.get("DisplayNameArabic", ""),
            Icon=row.get("Icon", ""),
            Description=row.get("Description", ""),
            ManaCost=num(row, "ManaCost"),
        ))
    return out


# ---------------------------------------------------------------- styles
#
# Where each move is worth throwing from, and how likely it is to be the
# start of something rather than the whole of it.
#
# Bands are the move's own property, not the archetype's: a knee is a close-
# range strike whoever throws it, and an archetype that only knows knees is an
# archetype that has to get inside to do anything at all. That is what makes
# a grappler read as a grappler.
STRIKE_BANDS = {
    #          bands it can be thrown from       weight  opener chance
    "Jab":     (["Mid", "Close"],                  1.6,   0.75),
    "Cross":   (["Mid"],                           1.1,   0.35),
    "Hook":    (["Mid", "Close"],                  0.9,   0.20),
    "Kick":    (["Long", "Mid"],                   1.0,   0.15),
    "Knee":    (["Close"],                         1.2,   0.30),
    "Special": (["Mid", "Close"],                  0.5,   0.00),
    "Rage":    (["Mid", "Close"],                  0.5,   0.00),
}


# Each boss's own way of fighting, on top of what his row derives (Unreal
# only, 2026-10-03, asked as "improve all bosses' fight style"). The rows
# leave the three alike where it shows most -- all three walk in and stand
# (RangeDiscipline 0.15: the health floor) -- and each stands his own way in
# his clips (build_saud.GUARDS), so his style says the same:
#   AL-WAHSH, the peek-a-boo: walks the player down behind the high guard,
#     circling less, and answers back from it -- the counter-puncher.
#   AL-SAQR, the kickboxer: holds the kicking range he stands at and
#     circles out on light feet.
#   ZAYOS, square and slow: swings into a guard rather than going round it,
#     answers back, and barely circles.
# Each value stays inside the range its dial's own derivation keeps to
# (DIAL_RANGE); plan_styles() refuses anything else.
BOSS_DIALS = {
    "Boss":  dict(CounterChance=0.45, PunishChance=0.80, CircleTendency=0.40,
                  AttackInterval=1.25, PushScale=0.55),
    "Saqr":  dict(RangeDiscipline=0.80, CounterChance=0.15,
                  AttackInterval=0.95, ResetDistance=218.0, PushScale=1.0),
    "Zayos": dict(GuardRespect=0.35, CounterChance=0.40, CircleTendency=0.05,
                  AttackInterval=1.3, PushScale=0.45),
}
DIAL_RANGE = dict(CounterChance=(0.05, 0.55), PunishChance=(0.3, 0.8), CircleTendency=(0.05, 0.8),
                  RangeDiscipline=(0.15, 0.9), GuardRespect=(0.3, 0.85), SlipShare=(0.0, 0.6),
                  # 2026-12-22, with BOSS_COMBOS below
                  AttackInterval=(0.5, 3.0), ResetDistance=(0.0, 400.0), PushScale=(0.3, 1.2))

# Each boss's own hitting and moving (Unreal only, 2026-12-22, asked as "make
# saud bosses hitting style and moving"). Until now a boss opened with any
# legal strike and followed up with any other, a whole interval later; these
# are his combinations, in order, with how often each is the one; what his
# feet do once one is thrown; and the dials that go with it:
#   AL-WAHSH, crouched pressure: Jab-Cross-Hook or Jab-Cross-Knee, sometimes
#     one hook, rarely a kick. Stays in close after it. Hits barely move him.
#   AL-SAQR, in and out: one Kick or Jab-Kick, sometimes Jab-Cross-Kick, then
#     steps out to ResetDistance and changes the side he circles to. Hits
#     move him as they move any man -- the most of the three.
#   ZAYOS, a slow straight walk in: Hook-Cross most, then Jab-Cross-Hook or
#     one Cross; stands where he threw it. Punches only. Hits hardly move him.
# AttackInterval is from the start of one combination to the start of the
# next (it was one blow's). It is set so each boss's damage a second, every
# blow landing, stays within DPS_TOLERANCE of what the old loop dealt on his
# row's own interval -- boss_dps() works both out and plan_styles() refuses a
# boss outside it. Health, power, speed, strike damage, reach and timing are
# his row's and the attack table's, untouched.
BOSS_COMBOS = {
    "Boss":  dict(After="Stay", Combinations=[
        (("Jab", "Cross", "Hook"), 4), (("Jab", "Cross", "Knee"), 3), (("Hook",), 2), (("Kick",), 1)]),
    "Saqr":  dict(After="StepOut", Combinations=[
        (("Kick",), 4), (("Jab", "Kick"), 4), (("Jab", "Cross", "Kick"), 2)]),
    "Zayos": dict(After="Plant", Combinations=[
        (("Hook", "Cross"), 5), (("Jab", "Cross", "Hook"), 3), (("Cross",), 2)]),
}
AFTERS = ("Stay", "StepOut", "Plant")       # EStyleAfter's order, and SaudBrain::EAfter's
DPS_TOLERANCE = 0.10
MIN_REST = 0.30                             # SaudBrain::MinRestSeconds
BOSS_STYLES = "DT_BossStyles.csv"           # written by this tool for the harness (brain.cpp)


def _attack_table():
    return {r["Name"]: r for r in read("DT_Attacks.csv")}


def boss_dps(strikes, old_interval, combos, new_interval, seconds=6000.0):
    """(before, after): damage a second with every blow landing, power left
    out (it multiplies both). Both loops of FightStyleComponent, frame by
    frame at 60 Hz from where he stands (the Mid band), on a fixed seed.
    Counted in both: the PRESS -- a man still stunned by the last blow is hit
    once more at once, cooldown or not -- which is a third to a half of what
    a boss deals when everything lands; a formula without it said rests of
    1.75 / 1.20 / 1.95 s kept the damage where they cut it by 19-28 %.
    Not counted: guards, misses, punishes and the attack tokens."""
    import random
    atk = {m: tuple(num(r, k) for k in ("Damage", "Startup", "Active", "Recovery")) + (truthy(r["bHeavy"]),)
           for m, r in _attack_table().items()}
    mid = [k for k in strikes if "Mid" in k["Bands"]]
    names, weights = [k["AttackRow"] for k in mid], [k["Weight"] for k in mid]
    opens = {k["AttackRow"]: k["OpensCombination"] for k in mid}
    whole = lambda m: sum(atk[m][1:4])
    jitter = round(max(0.15, min(0.45, 0.55 - old_interval * 0.12)), 2)

    def run(new):
        r, dt = random.Random(7), 1.0 / 60.0
        t = cool = stun = busy = dealt = 0.0
        lands, follow, rest_of, pressed = None, 0, [], False
        interval = new_interval if new else old_interval
        while t < seconds:
            t += dt; cool = max(0.0, cool - dt); stun = max(0.0, stun - dt); busy -= dt
            if lands and t >= lands[0]:
                dealt += lands[1]; stun = max(stun, lands[2]); lands = None
            if stun <= 0.0:
                pressed = False
            if busy > 0.0:
                continue
            press = stun > 0.0 and not pressed
            if rest_of:
                m = rest_of.pop(0)
                if not rest_of:
                    cool = max(cool, whole(m) + MIN_REST)
            elif not press and cool > 0.0:
                continue
            elif not new and follow > 0:
                m = r.choices(names, weights)[0]; follow -= 1; cool = 0.06
            elif new and not press:
                rest_of = list(r.choices([b for b, _ in combos], [w for _, w in combos])[0])
                m = rest_of.pop(0); cool = interval * r.uniform(1 - jitter, 1 + jitter)
                if not rest_of:
                    cool = max(cool, whole(m) + MIN_REST)
            else:
                m = r.choices(names, weights)[0]; pressed = pressed or press
                follow = r.randint(1, 2) if r.random() < opens[m] else 0
                cool = interval * r.uniform(1 - jitter, 1 + jitter)
            busy = whole(m)
            lands = (t + atk[m][1], atk[m][0], 0.34 if atk[m][4] else 0.22)
        return dealt / t
    return run(False), run(True)


def plan_styles():
    """One style per enemy archetype, derived from its own row.

    Nothing here is a hand-tuned personality. Each dial is read off numbers
    the browser project already carries -- reach, rhythm, guard, hit-and-run,
    speed, boss -- because a style that disagrees with the numbers is a style
    that makes the fighter feel broken rather than distinct.
    """
    out = []
    # the ring's fighters, then a level's own (the monkey island's creatures,
    # DT_IslandFighters.csv: hand-authored, Unreal-only), styled the same way
    island = read("DT_IslandFighters.csv") if os.path.exists(os.path.join(DATA, "DT_IslandFighters.csv")) else []
    for row in read("DT_Fighters.csv") + island:
        name = row["Name"]
        if name == "Saud":
            continue                    # the player is not driven by a style

        moves = [m.strip().strip('"') for m in
                 row.get("Moves", "").strip("()").split(",") if m.strip()]
        # A move listed twice is the browser project's way of saying "throw
        # this one more often". Collapsing the repeat into the weight says
        # the same thing where the selection can see it.
        strikes = []
        for m in moves:
            if m not in STRIKE_BANDS:
                raise SystemExit(
                    "move '%s' (fighter %s) has no range bands. Add it to\n"
                    "STRIKE_BANDS here and re-run." % (m, name))
            existing = next((k for k in strikes if k["AttackRow"] == m), None)
            if existing:
                existing["Weight"] = round(existing["Weight"] + STRIKE_BANDS[m][1], 2)
                continue
            bands, weight, opener = STRIKE_BANDS[m]
            strikes.append(dict(AttackRow=m, Bands=list(bands),
                                Weight=weight, OpensCombination=opener))
        if not strikes:
            raise SystemExit("fighter '%s' has no moves to build a style from" % name)

        reach = num(row, "PreferredRange", 130)
        rate = num(row, "AttackInterval", 1.55)
        speed = num(row, "MoveSpeed", 240)
        hit_run = truthy(row.get("bHitAndRun"))
        boss = truthy(row.get("bIsBoss"))
        health = num(row, "MaxHealth", 46)

        # A fighter that strikes and leaves holds its distance and bounces;
        # one that does not walks in and stands there. That single flag is
        # most of the difference between a runner and a bouncer.
        discipline = 0.9 if hit_run else max(0.15, min(0.85, 1.0 - health / 300.0))
        has_long = any("Long" in st["Bands"] for st in strikes)

        out.append(dict(
            asset="DA_Style_%s" % name,
            DisplayName=row.get("DisplayName", name),
            # A boss stands where the browser stands him: 0.70 of his reach
            # (saud-fighter/index.html, the enemy's wanted x). Kickers stand
            # a little further out than their reach suggests, because a kick
            # thrown from punching distance is a kick that jams -- which is
            # the mistake the old uniform AI made all night -- but a boss's
            # punches and kicks were authored to land from the browser's
            # distance, so his stand-off is the browser's, not the kicker's.
            PreferredRange=round(reach * (0.70 if boss else (1.12 if has_long else 0.95)), 1),
            RangeDiscipline=round(discipline, 2),
            ResetDistance=round(reach * 2.6, 1) if hit_run else 0.0,
            # Light and fast bounces; heavy and slow plants its feet.
            BounceRate=round(min(2.2, speed / 260.0), 2) if speed > 260 else 0.0,
            BounceAmplitude=round(reach * 0.22, 1) if speed > 260 else 0.0,
            # Faster feet circle more; a wall of a fighter barely does.
            CircleTendency=round(max(0.05, min(0.8, (speed - 200) / 260.0)), 2),
            CircleSwitchTime=round(max(0.8, 4.0 - speed / 130.0), 2),
            Strikes=strikes,
            AttackInterval=rate if rate > 0 else 1.55,
            # A slow archetype telegraphs; the jitter is what stops the fast
            # ones from reading as a metronome.
            RhythmJitter=round(max(0.15, min(0.45, 0.55 - rate * 0.12)), 2),
            MaxComboLength=3 if boss else (2 if len(strikes) > 2 else 1),
            GuardChance=num(row, "GuardChance", 0.12),
            # Anything that closes behind a guard rather than waiting behind
            # one: the heavies, and the bosses.
            bGuardsWhileAdvancing=bool(boss or health >= 90),
            # Answering back straight away is the brawler's habit, not the
            # careful fighter's -- so it falls as guard rises.
            CounterChance=round(max(0.05, min(0.55,
                0.40 - num(row, "GuardChance", 0.12) * 0.5)), 2),
            # How it reads the player (Combat/SaudBrain.h). A slow rhythm is
            # a slow eye: the reaction runs with the interval, a boss's is a
            # shade quicker, and light feet quicken it -- the same speed
            # that gives the feet their SlipShare below -- down to 0.08 s.
            # A 0.07 s jab is under all of them; a 0.16 s kick's wind-up
            # can be seen with the 0.06 s a step needs (SlipNeedsSeconds)
            # only by an eye at or under 0.10, which is the quick ones.
            ReactionSeconds=round(max(0.08, min(0.26,
                0.10 + rate * 0.07 - (0.03 if boss else 0.0)
                - max(0.0, speed - 280.0) * 0.0011)), 3),
            # Light feet step off a line; heavy feet block it.
            SlipShare=round(max(0.0, min(0.6, (speed - 280.0) / 300.0)), 2),
            # His own combinations, what his feet do after one and how far a
            # blow moves him: nothing, and everything as before, for a
            # style BOSS_COMBOS and BOSS_DIALS do not name.
            Combinations=[], After="Stay", PushScale=1.0,
            # Fast archetypes take a window they see more often.
            PunishChance=round(max(0.3, min(0.8, 0.25 + speed / 800.0)), 2),
            # A careful fighter respects a guard; a brawler swings into it.
            GuardRespect=round(max(0.3, min(0.85,
                0.35 + num(row, "GuardChance", 0.12) * 0.8)), 2),
            Notes=("Generated from DT_Fighters row '%s'. Edit the browser "
                   "project, re-export, re-run." % name) if row not in island else
                  ("Generated from DT_IslandFighters row '%s' (hand-authored, Unreal-only). "
                   "Edit that table and re-run." % name),
        ))
        own = BOSS_DIALS.get(name, {})
        if own and not boss:
            raise SystemExit("BOSS_DIALS names '%s', which is not a boss row" % name)
        for dial, v in own.items():
            if dial not in DIAL_RANGE or dial not in out[-1]:
                raise SystemExit("BOSS_DIALS: '%s' is not a dial this sets" % dial)
            lo, hi = DIAL_RANGE[dial]
            if not lo <= v <= hi:
                raise SystemExit("BOSS_DIALS: %s's %s %.2f is outside %.2f-%.2f" % (name, dial, v, lo, hi))
            out[-1][dial] = v
        if own:
            out[-1]["Notes"] += " His own dials (BOSS_DIALS): %s." % ", ".join(
                "%s %.2f" % kv for kv in sorted(own.items()))
        mine = BOSS_COMBOS.get(name)
        if mine:
            if not boss:
                raise SystemExit("BOSS_COMBOS names '%s', which is not a boss row" % name)
            if mine["After"] not in AFTERS:
                raise SystemExit("BOSS_COMBOS: %s's After '%s' is not one of %s" % (name, mine["After"], AFTERS))
            has = {k["AttackRow"] for k in strikes}
            for blows, wt in mine["Combinations"]:
                if not blows or wt <= 0 or any(b not in has for b in blows):
                    raise SystemExit("BOSS_COMBOS: %s's %s uses a move his row does not list (%s), or weighs nothing"
                                     % (name, "-".join(blows), sorted(has)))
            if mine["After"] == "StepOut" and out[-1]["ResetDistance"] <= out[-1]["PreferredRange"]:
                raise SystemExit("BOSS_COMBOS: %s steps out, and has no ResetDistance past his range" % name)
            was, now = boss_dps(strikes, rate if rate > 0 else 1.55, mine["Combinations"], out[-1]["AttackInterval"])
            if abs(now / was - 1.0) > DPS_TOLERANCE:
                raise SystemExit("BOSS_COMBOS: %s deals %.2f a second, was %.2f: over %d%% away. Change his "
                                 "AttackInterval in BOSS_DIALS." % (name, now, was, DPS_TOLERANCE * 100))
            out[-1]["Combinations"] = [dict(Blows=list(b), Weight=float(wt)) for b, wt in mine["Combinations"]]
            out[-1]["After"] = mine["After"]
            out[-1]["MaxComboLength"] = max(len(b) for b, _ in mine["Combinations"])
            out[-1]["RowInterval"] = rate
            out[-1]["Notes"] += " His own combinations (BOSS_COMBOS): %s; after one he %s." % (
                ", ".join("%s x%g" % ("-".join(b), wt) for b, wt in mine["Combinations"]),
                {"Stay": "stays in close", "StepOut": "steps out and changes side", "Plant": "stands where he is"}[mine["After"]])
    missing = (set(BOSS_DIALS) | set(BOSS_COMBOS)) - {st["asset"][len("DA_Style_"):] for st in out}
    if missing:
        raise SystemExit("BOSS_DIALS names rows DT_Fighters does not have: %s" % sorted(missing))
    return out


def describe(attacks, talents, styles):
    print("\n%s/  — %d attacks" % (OUT, len(attacks)))
    for a in attacks:
        print("   %-22s %-28s dmg %-5s reach %-5s %s%s"
              % (a["asset"], a["AttackTag"], a["Damage"], a["Reach"],
                 "HEAVY " if a["bHeavy"] else "", "MULTI" if a["bMultiHit"] else ""))
    print("\n%s/  — %d talents" % (OUT, len(talents)))
    for t in talents:
        engine = "  (engine only)" if t["asset"].endswith(("Jump", "Climb")) else ""
        print("   %-22s %-26s %s%s" % (t["asset"], t["TalentTag"], t["DisplayName"], engine))

    print("\n%s/  — %d fight styles" % (OUT, len(styles)))
    for st in styles:
        print("   %-22s range %-6s discipline %-5s bounce %-5s circle %-5s combo %d"
              % (st["asset"], st["PreferredRange"], st["RangeDiscipline"],
                 st["BounceRate"], st["CircleTendency"], st["MaxComboLength"]))
        print("        reads at %ss  slip %-4s punish %-4s respects a guard %s"
              % (st["ReactionSeconds"], st["SlipShare"], st["PunishChance"],
                 st["GuardRespect"]))
        for k in st["Strikes"]:
            print("        %-10s %-22s w %-5s opener %s"
                  % (k["AttackRow"], "/".join(k["Bands"]), k["Weight"],
                     k["OpensCombination"]))
        for c in st["Combinations"]:
            print("        combination %-18s w %s" % ("-".join(c["Blows"]), c["Weight"]))
        if st["Combinations"]:
            print("        every %ss, then %s; takes %s of a push"
                  % (st["AttackInterval"], st["After"], st["PushScale"]))


def boss_styles_text(styles):
    """The bosses' own hitting and moving, as the harness reads it
    (Tools/harness/tests/brain.cpp): generated, never edited by hand."""
    rows = ["Name,After,AttackInterval,RowInterval,PushScale,PreferredRange,ResetDistance,Combinations"]
    for st in styles:
        if not st["Combinations"]:
            continue
        rows.append("%s,%s,%s,%s,%s,%s,%s,%s" % (
            st["asset"][len("DA_Style_"):], st["After"], st["AttackInterval"], st["RowInterval"],
            st["PushScale"], st["PreferredRange"], st["ResetDistance"],
            ";".join("%s:%g" % ("+".join(c["Blows"]), c["Weight"]) for c in st["Combinations"])))
    return "\n".join(rows) + "\n"


def build(attacks, talents, styles):
    import unreal  # noqa: E402

    EAL = unreal.EditorAssetLibrary
    AT = unreal.AssetToolsHelpers.get_asset_tools()

    def make(asset_name, cls):
        path = "%s/%s" % (OUT, asset_name)
        if EAL.does_asset_exist(path):
            EAL.delete_asset(path)      # generated: this script owns them
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", cls)
        return AT.create_asset(asset_name, OUT, cls, factory)

    for a in attacks:
        asset = make(a["asset"], unreal.SaudAttackData)
        asset.set_editor_property("attack_tag", unreal.GameplayTag(a["AttackTag"]))
        asset.set_editor_property("display_name", unreal.Text(a["DisplayName"]))
        for key in ("Startup", "Active", "Recovery", "Damage", "Reach",
                    "DepthTolerance", "Knockback", "StaminaCost", "ManaCost",
                    "KnockdownChance", "MotionWarpDistance"):
            asset.set_editor_property(_snake(key), float(a[key]))
        asset.set_editor_property("b_heavy", bool(a["bHeavy"]))
        asset.set_editor_property("b_multi_hit", bool(a["bMultiHit"]))
        asset.set_editor_property("whoosh_cue", unreal.GameplayTag(a["WhooshCue"]))
        asset.set_editor_property("impact_cue", unreal.GameplayTag(a["ImpactCue"]))
        EAL.save_asset("%s/%s" % (OUT, a["asset"]))

    for t in talents:
        asset = make(t["asset"], unreal.SaudTalentData)
        asset.set_editor_property("talent_tag", unreal.GameplayTag(t["TalentTag"]))
        asset.set_editor_property("display_name", unreal.Text(t["DisplayName"]))
        asset.set_editor_property("display_name_arabic", unreal.Text(t["DisplayNameArabic"]))
        asset.set_editor_property("icon", t["Icon"])
        asset.set_editor_property("description", unreal.Text(t["Description"]))
        asset.set_editor_property("mana_cost", float(t["ManaCost"]))
        EAL.save_asset("%s/%s" % (OUT, t["asset"]))

    BAND = dict(Out=unreal.RangeBand.OUT, Long=unreal.RangeBand.LONG,
                Mid=unreal.RangeBand.MID, Close=unreal.RangeBand.CLOSE)

    for st in styles:
        asset = make(st["asset"], unreal.SaudFightStyleData)
        asset.set_editor_property("display_name", unreal.Text(st["DisplayName"]))
        asset.set_editor_property("notes", st["Notes"])
        for key in ("PreferredRange", "RangeDiscipline", "ResetDistance",
                    "BounceRate", "BounceAmplitude", "CircleTendency",
                    "CircleSwitchTime", "AttackInterval", "RhythmJitter",
                    "GuardChance", "CounterChance",
                    "ReactionSeconds", "SlipShare", "PunishChance", "GuardRespect"):
            asset.set_editor_property(_snake(key), float(st[key]))
        asset.set_editor_property("max_combo_length", int(st["MaxComboLength"]))
        asset.set_editor_property("b_guards_while_advancing",
                                  bool(st["bGuardsWhileAdvancing"]))
        asset.set_editor_property("push_scale", float(st["PushScale"]))
        asset.set_editor_property("after", dict(Stay=unreal.StyleAfter.STAY, StepOut=unreal.StyleAfter.STEP_OUT,
                                                Plant=unreal.StyleAfter.PLANT)[st["After"]])
        combinations = []
        for c in st["Combinations"]:
            combination = unreal.StyleCombination()
            combination.set_editor_property("blows", [unreal.Name(b) for b in c["Blows"]])
            combination.set_editor_property("weight", float(c["Weight"]))
            combinations.append(combination)
        asset.set_editor_property("combinations", combinations)

        strikes = []
        for k in st["Strikes"]:
            strike = unreal.StyleStrike()
            strike.set_editor_property("attack_row", unreal.Name(k["AttackRow"]))
            strike.set_editor_property("bands", [BAND[b] for b in k["Bands"]])
            strike.set_editor_property("weight", float(k["Weight"]))
            strike.set_editor_property("opens_combination", float(k["OpensCombination"]))
            strikes.append(strike)
        asset.set_editor_property("strikes", strikes)
        EAL.save_asset("%s/%s" % (OUT, st["asset"]))

    unreal.log("Built %d attack, %d talent and %d style assets into %s"
               % (len(attacks), len(talents), len(styles), OUT))


def _snake(name):
    out = ""
    for i, c in enumerate(name):
        if c.isupper() and i and not name[i - 1].isupper():
            out += "_"
        out += c.lower()
    return out


if __name__ == "__main__" or True:
    _attacks = plan_attacks()
    _talents = plan_talents()
    _styles = plan_styles()
    import sys as _sys
    _path = os.path.join(DATA, BOSS_STYLES)
    _text = boss_styles_text(_styles)
    if "--check" in _sys.argv:
        if not os.path.exists(_path) or open(_path, encoding="utf-8").read() != _text:
            raise SystemExit("%s is not what this tool writes: run it without --check" % BOSS_STYLES)
    else:
        with open(_path, "w", encoding="utf-8", newline="\n") as _f:
            _f.write(_text)
    try:
        import unreal  # noqa: F401
        build(_attacks, _talents, _styles)
    except ImportError:
        describe(_attacks, _talents, _styles)
        print("\n%d assets planned. Run inside the Unreal editor to build them."
              % (len(_attacks) + len(_talents) + len(_styles)))
