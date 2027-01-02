#!/usr/bin/env python3
"""The numbers the load test's fight is built with, read from the project.

    python3 -B Tools/load/fight_numbers.py <project> > numbers.h

No game number is typed here: the attacks, the fighters and the waves come from
Content/Data, the fight styles from Tools/levels/build_data_assets.py's own
plan_styles(), and the named constants below are read out of the C++. A line
that is no longer there, two tables that disagree, or a change in a function
fight.cpp is a hand copy of (COPIED) stop the run with what is wrong.
"""
import builtins
import csv
import hashlib
import json
import os
import re
import sys

P = os.path.abspath(sys.argv[1])
DATA = os.path.join(P, "Content", "Data")
SRC = os.path.join(P, "Source", "SaudFighter")
BLOWS = ["Jab", "Cross", "Hook", "Kick", "Knee", "Special", "Uppercut", "Elbow", "LowKick"]
BANDS = {"Close": 1, "Mid": 2, "Long": 4, "Out": 8}
AFTERS = {"Stay": "EAfter::Stay", "StepOut": "EAfter::StepOut", "Plant": "EAfter::Plant"}
READ = []                   # (file, pattern) of every number lit() has read

# The functions fight.cpp is a hand copy of that decide who hits whom, where the
# men stand and how many swing, each with the print of the text it was copied
# from (comments, spacing and the numbers lit() reads left out of it). The copies
# for the HUD, the motion and the effects are not listed.
COPIED = {
    ("Combat/FighterBase.cpp", "AFighterBase"): """
        Tick=82366fab TickTimers=37c62528 IsBusy=b35ff30d StartAttack=1cd783bf TickAttack=908127bc
        ResolveAttackHits=6fe2dd5d ReceiveHit=7638ca62 FaceTowards=f5603140 SteerFree=247bb13c
        NearestOpponent=f718afd2 GatherOpponents=41080ec4 GatherTargets=36330b96 OnDeath=c1acf62a""",
    ("Combat/EnemyFighter.cpp", "AEnemyFighter"): """
        ConfigureFromDefinition=9c2ae0df Tick=fb4db7e0 EnterPhaseTwo=a37a0b4e OnHitLanded=b52e50a1
        GatherTargets=48f56537 GetPushScale=c352db3f""",
    ("Combat/SaudCharacter.cpp", "ASaudCharacter"): """
        Tick=f7a27a68 OnAttackStarted=3735485e OnHitLanded=1f2660fe GetOutgoingDamageMultiplier=7512ea89
        GetAttackReachBonus=83481a53 GetAttackKnockbackBonus=e1cccbff GatherTargets=ef059d72 TryDash=18a82b75
        Input_BlockStarted=c50aedc2 Input_Rage=67222f21""",
    ("Combat/FightStyleComponent.cpp", "UFightStyleComponent"): """
        BeginPlay=22690726 TickComponent=8fd05eda AddStrike=950ab5f8 AcquireOpponent=c4a126f5 TickRead=97ce0a0b
        TickDefence=ee99a374 TickOffence=c0819c86 TryThrow=e6fdbe18 TickFootwork=f2a12e3d EndCombination=0866b8d8
        TickSwingResult=8507ba24 HandleDamaged=5985612a NotifyHitLanded=96145f57 NotifyBlocked=cff784cc
        NotifyWhiffed=39556dd4""",
    ("World/WaveDirector.cpp", "AWaveDirector"): """
        BeginWave=2f3981ff ApplyArenaBounds=d9331780 SpawnFighter=3c2016a2 HandleEnemyDefeated=83dd2005
        TryClaimAttackToken=9fbc74af PlayerFrame=07da90cb LineToPlayerBlocked=55f7a6ce AssignCrowdRoles=8f2e3636""",
    ("Gameplay/SaudFightStyle.cpp", "USaudFightStyleData"): """
        BandFor=c551f89f""",
}


def stop(what):
    sys.exit("fight_numbers.py: " + what)


def text(*parts):
    with open(os.path.join(*parts), encoding="utf-8-sig") as f:
        return f.read()


def lit(path, pattern, groups=1):
    """The one value (or group of values) a line of the C++ holds."""
    found = set(re.findall(pattern, text(SRC, path) if not os.path.isabs(path) else text(path)))
    if len(found) != 1:
        stop("expected one value for /%s/ in %s, found %d: the code changed" % (pattern, path, len(found)))
    READ.append((path, pattern))
    value = found.pop()
    return value if groups == 1 else list(value)


def blank(match):
    """The match with its captured values struck out."""
    line, at = match.group(0), match.start()
    for g in range(match.re.groups, 0, -1):
        line = line[:match.start(g) - at] + "#" + line[match.end(g) - at:]
    return line


def same_code():
    """Stop if a function fight.cpp copies is not the text it was copied from."""
    changed = []
    for (path, cls), listed in COPIED.items():
        source = text(SRC, path)
        for name, want in (entry.split("=") for entry in listed.split()):
            found = re.findall(r"(?ms)^[A-Za-z][^\n]*\b%s::%s\(.*?^\}" % (cls, name), source)
            if len(found) != 1:
                changed.append("%s: no one function %s::%s" % (path, cls, name))
                continue
            body = found[0]
            for where, pattern in READ:
                if where == path:       # a number that is read may be retuned
                    body = re.sub(pattern, blank, body)
            body = " ".join(re.sub(r"//[^\n]*|/\*.*?\*/", " ", body, flags=re.S).split())
            now = hashlib.sha1(body.encode()).hexdigest()[:8]
            if now != want:
                changed.append("%s %s::%s (%s=%s)" % (path, cls, name, name, now))
    if changed:
        stop("the game's code is not what fight.cpp was copied from. Bring fight.cpp up to each of these,\n"
             "then put its new print (in brackets) in COPIED:\n  " + "\n  ".join(changed))


def table(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def plan_styles():
    """build_data_assets.py's own derivation, run without its last part (which
    writes a table) and with every write refused."""
    path = os.path.join(P, "Tools", "levels", "build_data_assets.py")
    source = text(path)
    cut = source.find("\nif __name__")
    if cut < 0:
        stop("build_data_assets.py has no 'if __name__' line to stop before")
    real_open = builtins.open

    def read_only(file, mode="r", *args, **kwargs):
        if set(mode) & set("wax+"):
            raise PermissionError("fight_numbers.py writes nothing: " + str(file))
        return real_open(file, mode, *args, **kwargs)

    builtins.open = read_only
    try:
        space = {"__file__": path, "__name__": "build_data_assets"}
        exec(compile(source[:cut], path, "exec"), space)
        return space["plan_styles"]()
    finally:
        builtins.open = real_open


def f(x):
    s = repr(float(x))
    return s + "f"


def main():
    types = "Combat/SaudTypes.h"
    base_h, base = "Combat/FighterBase.h", "Combat/FighterBase.cpp"
    enemy, saud = "Combat/EnemyFighter.cpp", "Combat/SaudCharacter.cpp"
    style, game = "Combat/FightStyleComponent.cpp", "Game/SaudGameInstance.cpp"
    out = []

    def const(name, value, kind="float"):
        out.append("constexpr %s %s = %s;" % (kind, name, f(value) if kind == "float" else value))

    for name in ("ArenaRadius", "SpawnRing", "BlockDamageMultiplier", "BlockStaminaCost", "BlockPushShare",
                 "ParryWindow", "ComboWindow", "ComboResetTime", "RageMax", "CrowdLineWidth", "StaminaRegenPerSecond"):
        const(name, lit(types, r"constexpr float %s = ([\d.]+)f;" % name))
    const("MaxAttackers", lit(types, r"constexpr int32 MaxSimultaneousAttackers = (\d+);"), "int")
    const("StaminaMax", lit(base_h, r"float MaxStamina = ([\d.]+)f;"))
    const("BossKnockdown", lit(base_h, r"static constexpr float BossKnockdownChance = ([\d.]+)f;"))
    const("Knockdown", lit(base, r"bResistsKnockdown \? BossKnockdownChance : ([\d.]+)f;"))
    const("BlockDrain", lit(base, r"const float Regen = bBlocking \? -([\d.]+)f :"))
    const("ParryInvulnerable", lit(base, r"ParryWindowRemaining\s*=\s*0\.f;\s*InvulnerableRemaining\s*=\s*([\d.]+)f;"))
    const("ParryStamina", lit(base, r"Stamina = FMath::Min\(MaxStamina, Stamina \+ ([\d.]+)f\);"))
    const("ParryStun", lit(base, r"Attacker->HitStunRemaining = ([\d.]+)f;"))
    const("ParryPush", lit(base, r"Attacker->LaunchCharacter\(Facing \* ([\d.]+)f"))
    low, high = lit(base, r"Damage \*= FMath::FRandRange\(([\d.]+)f, ([\d.]+)f\);", 2)
    const("DamageLow", low), const("DamageHigh", high)
    heavy, light = lit(base, r"HitStunRemaining = Attack\.bHeavy \? ([\d.]+)f : ([\d.]+)f;", 2)
    const("StunHeavy", heavy), const("StunLight", light)
    dead, up = lit(base, r"DownRemaining = Health <= 0\.f \? ([\d.]+)f : ([\d.]+)f;", 2)
    const("DownDead", dead), const("DownAlive", up)
    const("GetUpInvulnerable", lit(base, r"InvulnerableRemaining = ([\d.]+)f;\s*// brief mercy"))
    heavy, light = lit(base, r"const float Lunge = CurrentAttack->bHeavy \? ([\d.]+)f : ([\d.]+)f;", 2)
    const("LungeHeavy", heavy), const("LungeLight", light)
    const("Acceleration", lit(base, r"Move->MaxAcceleration = ([\d.]+)f;"))
    const("Braking", lit(base, r"Move->BrakingDecelerationWalking = ([\d.]+)f;"))
    const("Gravity", lit(os.path.join(P, "Config", "DefaultEngine.ini"), r"DefaultGravityZ=(-[\d.]+)"))
    const("FrozenTime", lit("Game/SaudFeelSubsystem.h", r"static constexpr float FrozenDilation = ([\d.]+)f;"))
    const("RagePerDamage", lit(saud, r"Rage \+ Hit\.Damage \* ([\d.]+)f"))
    const("RageInvulnerable", lit(saud, r"Rage = 0\.f;\s*InvulnerableRemaining = ([\d.]+)f;"))
    const("DashStamina", lit(saud, r"Stamina -= ([\d.]+)f;\s*State = EFighterState::Dash;"))
    const("DashSeconds", lit(saud, r"DashRemaining = bLeap \? [\d.]+f : ([\d.]+)f;"))
    const("DashInvulnerable", lit(saud, r"InvulnerableRemaining = bLeap \? [\d.]+f : ([\d.]+)f;"))
    leap, dash = lit(saud, r"LaunchCharacter\(Dir \* \(bLeap \? ([\d.]+)f : ([\d.]+)f\)", 2)
    const("LeapSpeed", leap), const("DashSpeed", dash)
    low, high = lit(style, r"AttackCooldown = FMath::FRandRange\(([\d.]+)f, ([\d.]+)f\);", 2)
    const("FirstCooldownLow", low), const("FirstCooldownHigh", high)
    const("TierStep", lit(enemy, r"const float TierBoost = 1\.f \+ Tier \* ([\d.]+)f;"))
    const("EnemyStamina", lit(enemy, r"MaxStamina = Stamina = ([\d.]+)f;"))
    const("PhaseTwoPower", lit(enemy, r"PowerMultiplier \*= ([\d.]+)f;"))
    const("PhaseTwoInterval", lit(enemy, r"FightStyle->Haste = 1\.f / ([\d.]+)f;"))
    const("PhaseTwoInvulnerable", lit(enemy, r"InvulnerableRemaining = ([\d.]+)f;"))
    const("PhaseTwoSpeed", lit(enemy, r"Move->MaxWalkSpeed \*= ([\d.]+)f;"))
    const("FinisherWeight", lit(enemy, r"Finisher\.Weight = ([\d.]+)f;"))
    finisher = re.findall(r"ERangeBand::(\w+)", lit(enemy, r"Finisher\.Bands = \{([^}]*)\};"))
    const("FinisherBands", sum(BANDS[b] for b in finisher), "int")
    band = "Gameplay/SaudFightStyle.cpp"
    const("BandFloor", lit(band, r"const float R = FMath::Max\(([\d.]+)f, PreferredRange\);"))
    for name, which in (("BandClose", "Close"), ("BandMid", "Mid"), ("BandLong", "Long")):
        const(name, lit(band, r"Distance <= R \* ([\d.]+)f\) \{ return ERangeBand::%s;" % which))
    damage, health = lit(game, r"default:\s*Def\.DisplayName[^\n]*\n\s*Def\.EnemyDamage\s*=\s*([\d.]+)f;\s*"
                               r"Def\.EnemyHealth\s*=\s*([\d.]+)f;", 2)
    const("DifficultyDamage", damage), const("DifficultyHealth", health)
    if lit("Game/SaudSaveGame.h", r"int32 DifficultyIndex = (\d+);") != "1":
        stop("a new profile no longer starts on the middle difficulty")
    # one capsule is set in the code, to SaudArena::BodyRadius, which fight.cpp asks too
    sized = [line.strip() for d, _, names in os.walk(SRC) for n in names if n.endswith(".cpp")
             for line in text(d, n).splitlines()
             if re.search(r"SetCapsule|InitCapsuleSize|SetCapsuleHalfHeight|SetCapsuleRadius", line)]
    if sized != ["Capsule->SetCapsuleRadius(Radius);"]:
        stop("the code sets a capsule size the test does not know: %s" % sized)

    # ---- the attacks
    rows = {r["Name"]: r for r in table("DT_Attacks.csv")}
    if sorted(rows) != sorted(BLOWS):
        stop("DT_Attacks.csv has %s; the test knows %s" % (sorted(rows), BLOWS))
    blows = []
    for name in BLOWS:
        r = rows[name]
        blows.append('    { "%s", %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s },' % (
            name, f(r["Damage"]), f(r["Startup"]), f(r["Active"]), f(r["Recovery"]), f(r["Reach"]),
            f(r["DepthTolerance"]), f(r["Knockback"]), f(r["StaminaCost"]), str(r["Family"] == "Box").lower(),
            r["bHeavy"].lower(), r["bMultiHit"].lower()))
    out.append("static const FBlowDef BlowTable[NumBlows] =\n{\n" + "\n".join(blows) + "\n};")

    # ---- the fighters and their styles
    people = table("DT_Fighters.csv") + table("DT_IslandFighters.csv")
    by_name = {r["Name"]: r for r in people}
    styles = plan_styles()
    names = [s["asset"][len("DA_Style_"):] for s in styles]
    if names != [r["Name"] for r in people if r["Name"] != "Saud"]:
        stop("plan_styles() gives %s for the fighters in the tables" % names)
    entries = []
    for name, s in zip(names, styles):
        r = by_name[name]
        weight, bands, opens = [0.0] * len(BLOWS), [0] * len(BLOWS), [0.0] * len(BLOWS)
        for k in s["Strikes"]:
            b = BLOWS.index(k["AttackRow"])
            weight[b] = k["Weight"]
            bands[b] = sum(BANDS[x] for x in k["Bands"])
            opens[b] = k["OpensCombination"]
        combos = []
        for c in s["Combinations"]:
            if len(c["Blows"]) > 3:
                stop("%s has a combination longer than three blows" % name)
            three = [BLOWS.index(x) for x in c["Blows"]] + [0] * (3 - len(c["Blows"]))
            combos.append("{ { %s }, %d, %s }" % (", ".join(map(str, three)), len(c["Blows"]), f(c["Weight"])))
        if len(combos) > 4:
            stop("%s has more than four combinations" % name)
        yes = {True: "true", False: "false"}
        row = ['"%s"' % name, f(r["MaxHealth"]), f(r["PowerMultiplier"]), f(r["MoveSpeed"]),
               yes[r["bIsBoss"].lower() == "true"], f(s["PreferredRange"]), f(s["RangeDiscipline"]),
               f(s["ResetDistance"]), f(s["BounceRate"]), f(s["BounceAmplitude"]), f(s["CircleTendency"]),
               f(s["CircleSwitchTime"]), f(s["AttackInterval"]), f(s["RhythmJitter"]), str(s["MaxComboLength"]),
               f(s["GuardChance"]), yes[s["bGuardsWhileAdvancing"]], f(s["ReactionSeconds"]), f(s["SlipShare"]),
               f(s["PunishChance"]), f(s["GuardRespect"]), f(s["CounterChance"]), f(s["PushScale"]),
               AFTERS[s["After"]], "{ %s }" % ", ".join(map(f, weight)), "{ %s }" % ", ".join(map(str, bands)),
               "{ %s }" % ", ".join(map(f, opens)), "{ %s }" % ", ".join(combos), str(len(combos))]
        entries.append("    { " + ", ".join(row) + " },")
    const("NumStyles", len(entries), "int")
    out.append("static const FStyle Styles[NumStyles] =\n{\n" + "\n".join(entries) + "\n};")

    # ---- Saud: his row, his constructor and Player.json must agree
    player = json.loads(text(DATA, "Player.json"))
    mine = {r["Name"]: r for r in table("DT_Fighters.csv")}["Saud"]
    health = float(lit(saud, r"MaxHealth = ([\d.]+)f;\s*MaxStamina"))
    if float(mine["MaxHealth"]) != health or float(player["BaseHealth"]) != health:
        stop("Saud's health differs: DT_Fighters %s, Player.json %s, code %s"
             % (mine["MaxHealth"], player["BaseHealth"], health))
    if float(mine["MoveSpeed"]) != float(player["BaseMoveSpeed"]):
        stop("Saud's speed differs: DT_Fighters %s, Player.json %s" % (mine["MoveSpeed"], player["BaseMoveSpeed"]))
    const("SaudHealth", health)
    const("SaudSpeed", mine["MoveSpeed"])

    # ---- the waves, with the beaten men in the world when each one starts
    stages = sorted((s for s in json.loads(text(DATA, "DT_Stages.json")) if not s.get("bSurvival")),
                    key=lambda s: s["Index"])
    if [s["Index"] for s in stages] != list(range(len(stages))):
        stop("the story stages' Index numbers are not 0..%d" % (len(stages) - 1))
    waves = []

    def add(place, stage, near, far, inside):
        for i, wave in enumerate(stage["Waves"]):
            men = wave["Fighters"]
            unknown = [m for m in men if m not in names]
            if unknown or not 0 < len(men) <= 8:
                stop("%s wave %d: %s is not a wave this test can stand up" % (stage["Name"], i + 1, men))
            tier = wave.get("TierOverride", -1)
            tier = tier if tier >= 0 else stage["Tier"]
            kinds = [names.index(m) for m in men] + [0] * (8 - len(men))
            waves.append('    { "%s", %d, %d, %d, { %s }, %d, %d, %d, %s },' % (
                stage["Name"], place, i + 1, len(men), ", ".join(map(str, kinds)), tier, near, far,
                "true" if inside else "false"))
            near += len(men)
        return near

    far = 0
    for s in json.loads(text(DATA, "DT_Prologue.json")):
        add(0, s, 0, 0, False)
    for s in stages:
        far += add(1, s, 0, far, False)       # one world: the earlier districts' dead are in it too
    far = 0
    for s in json.loads(text(DATA, "DT_MonkeyIsland.json")):
        far += add(2, s, 0, far, True)        # a clearing's own dead lie where they fell
    const("NumDistricts", len(stages), "int")
    const("NumWaves", len(waves), "int")
    out.append("static const FWaveSpec Waves[NumWaves] =\n{\n" + "\n".join(waves) + "\n};")

    same_code()         # after the last lit(): it leaves the read numbers out
    print("// Written by Tools/load/fight_numbers.py from %s. Do not edit.\n" % "Content/Data and the C++")
    print("\n".join(out))


main()
