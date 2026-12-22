/**
 * The enemy's read of the player, and the crowd's roles, executed.
 *
 * SaudBrain.h turns what an enemy can see into one intent, and a wave into
 * roles round the player. This checks the read against the attack table's
 * own timings (a jab is unreadable, a kick is not; a punish lands inside a
 * recovery or not at all), the fairness rules (one attacker from behind,
 * nobody through a teammate), and that every geometric answer turns with
 * the fight. States are held to EFighterState's order in SaudTypes.h.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudBrain.h"

#include <cstdio>
#include <cstring>
#include <cctype>
#include <cmath>
#include <string>
#include <vector>
#include <map>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}
static bool Near(float A, float B, float Eps = 1e-3f) { return std::fabs(A - B) <= Eps; }

using namespace SaudBrain;

static FVector Rotate(const FVector& V, float Radians)
{
    const float C = std::cos(Radians), S = std::sin(Radians);
    return FVector(V.X * C - V.Y * S, V.X * S + V.Y * C, V.Z);
}

/** DT_Attacks.csv: Name -> (Startup, Active, Recovery, Reach). */
struct FAtk { float Startup, Active, Recovery, Reach, Damage; };
static std::map<std::string, FAtk> Attacks;

static void LoadAttacks()
{
    FILE* F = std::fopen("Content/Data/DT_Attacks.csv", "rb");
    Check(F != nullptr, "DT_Attacks.csv found");
    if (!F) return;
    char Line[512];
    if (!std::fgets(Line, sizeof Line, F)) Line[0] = 0;
    while (std::fgets(Line, sizeof Line, F))
    {
        std::vector<std::string> C; std::string Cur;
        for (const char* P = Line; *P; ++P)
        {
            if (*P == ',') { C.push_back(Cur); Cur.clear(); }
            else if (*P != '\n' && *P != '\r') Cur += *P;
        }
        C.push_back(Cur);
        if (C.size() < 7) continue;
        Attacks[C[0]] = FAtk{ std::stof(C[3]), std::stof(C[4]), std::stof(C[5]), std::stof(C[6]), std::stof(C[2]) };
    }
    std::fclose(F);
}

// -------------------------------------------------------------------- read

/** He is throwing Name, Elapsed seconds in; I stand Distance ahead of him
    and Across to his left. In his line or not is the box's own answer. */
static FSeen Throwing(const char* Name, float Elapsed, bool bInLine, float Distance, float Across = 0.f)
{
    FSeen S;
    S.State = SAttack; S.bAttacking = true;
    S.Startup = Attacks[Name].Startup; S.Active = Attacks[Name].Active; S.Recovery = Attacks[Name].Recovery;
    S.Elapsed = Elapsed; S.bInHisLine = bInLine; S.Distance = Distance;
    S.HisReach = Attacks[Name].Reach; S.HisLateral = 80.f;      // every row's DepthTolerance
    S.MyForward = Distance; S.MyAcross = Across;
    return S;
}

static void States()
{
    std::printf("STATES  (SIdle..SDead are EFighterState's order)\n");
    FILE* F = std::fopen("Source/SaudFighter/Combat/SaudTypes.h", "rb");
    std::string Src;
    if (F) { char Buf[4096]; size_t N; while ((N = std::fread(Buf, 1, sizeof Buf, F)) > 0) Src.append(Buf, N); std::fclose(F); }
    const size_t At = Src.find("enum class EFighterState");
    const size_t End = Src.find("};", At);
    const char* Names[] = { "Idle", "Walk", "Attack", "Hit", "Block", "Dash", "Down", "Dead" };
    const int Mine[] = { SIdle, SWalk, SAttack, SHit, SBlock, SDash, SDown, SDead };
    bool Ok = At != std::string::npos && End != std::string::npos;
    size_t Pos = At;
    for (int I = 0; I < 8 && Ok; ++I)
    {
        const size_t Found = Src.find(Names[I], Pos);
        if (Found == std::string::npos || Found > End || Mine[I] != I) Ok = false;
        Pos = Found + std::strlen(Names[I]);
    }
    Check(Ok, "the mirror matches SaudTypes.h");
}

static void Phases()
{
    std::printf("PHASES  (the Cross: startup %.2f, active %.2f, recovery %.2f)\n",
                Attacks["Cross"].Startup, Attacks["Cross"].Active, Attacks["Cross"].Recovery);
    Check(PhaseOf(Throwing("Cross", 0.05f, true, 100.f)) == EPhase::WindUp, "winding up");
    Check(PhaseOf(Throwing("Cross", 0.12f, true, 100.f)) == EPhase::Active, "live");
    Check(PhaseOf(Throwing("Cross", 0.20f, true, 100.f)) == EPhase::Recovery, "recovering");
    FSeen Idle; Check(PhaseOf(Idle) == EPhase::None && RecoveryLeft(Idle) == 0.f, "not throwing: no phase, nothing left");
    Check(Near(RecoveryLeft(Throwing("Cross", 0.20f, true, 100.f)), 0.36f - 0.20f), "recovery left is the rest of the swing");
    Check(RecoveryLeft(Throwing("Cross", 0.50f, true, 100.f)) == 0.f, "...never negative");
    Check(Near(UntilActive(Throwing("Cross", 0.04f, true, 100.f)), 0.06f), "until active");
}

static void Reaction()
{
    std::printf("REACTION  (an attack is seen only after the reaction time)\n");
    // A jab's whole startup is 0.07 s: nobody sees it coming, so it is
    // only ever met by the browser's blind guard roll, never a step. A
    // kick's is 0.16: the quick (0.08) see it with time to step, the slow
    // (0.22) never see its wind-up at all.
    FReadDials Quick; Quick.ReactionSeconds = 0.08f; Quick.GuardChance = 1.f; Quick.SlipShare = 1.f;
    FReadDials Slow;  Slow.ReactionSeconds = 0.22f;  Slow.GuardChance = 1.f;  Slow.SlipShare = 1.f;
    const float JabStart = Attacks["Jab"].Startup, KickStart = Attacks["Kick"].Startup;
    Check(JabStart < Quick.ReactionSeconds, "the jab's startup is under everyone's reaction");
    Check(KickStart - SlipNeedsSeconds > Quick.ReactionSeconds && KickStart < Slow.ReactionSeconds,
          "the kick's wind-up is between the quick and the slow");
    Check(Read(Throwing("Jab", JabStart - 0.001f, true, 100.f), Quick, 0.f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard,
          "a jab is met by the blind guard (the browser's rule), never a step");
    // Near the edge of his box (70 of its 80 cm across), where a step clears it.
    Quick.MySpeed = Slow.MySpeed = 400.f;
    Check(Read(Throwing("Kick", 0.09f, true, 150.f, 70.f), Quick, 0.f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Slip,
          "a kick is stepped off by the quick");
    Check(Read(Throwing("Kick", 0.09f, true, 150.f, 70.f), Slow, 0.f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard,
          "...and only guarded by the slow");
    Check(!Noticed(Throwing("Kick", 0.05f, true, 150.f), 0.12f) && Noticed(Throwing("Kick", 0.12f, true, 150.f), 0.12f),
          "noticed at exactly the reaction time");
    // The punish needs the read too: the slow never punish a kick's
    // recovery seen only 0.20 s in... they do, since a kick runs 0.53 s.
    // What they cannot punish is a jab: its whole swing is 0.26 s and the
    // slow see it at 0.22 with 0.04 s left.
    FReadDials SlowP = Slow; SlowP.PunishChance = 1.f;
    Check(Read(Throwing("Jab", 0.23f, false, 100.f), SlowP, 1.f, 0.f, 0.07f, 130.f, true, 0) != EIntent::Punish,
          "the slow cannot punish a jab: by the time they see it, it is over");
    FReadDials QuickP = Quick; QuickP.PunishChance = 1.f;
    Check(Read(Throwing("Jab", 0.14f, false, 100.f), QuickP, 1.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Punish,
          "the quick can, in the 0.12 s of its recovery");
}

static void Defence()
{
    std::printf("DEFENCE  (guard, slip, or eat it)\n");
    FReadDials D; D.ReactionSeconds = 0.08f; D.GuardChance = 0.40f; D.SlipShare = 0.5f; D.MySpeed = 400.f;
    const FSeen Kick = Throwing("Kick", 0.11f, true, 150.f, 70.f);    // 0.05 s of wind-up left
    Check(Read(Kick, D, 0.39f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "roll under the guard chance: guards");
    Check(Read(Kick, D, 0.41f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Free, "roll over it: eats it (the browser's rule)");
    // Slip: takes the low half of the guard rolls, only with 60 ms of wind-up
    // left, and only where a step clears the box: 0.07 s at 400 cm/s is 28
    // cm, which clears 80 cm of half-width from 70 across and not from 0.
    const FSeen Early = Throwing("Kick", 0.09f, true, 150.f, 70.f);   // 0.07 s left, near the edge
    Check(Read(Early, D, 0.10f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Slip, "low roll with time, near the edge: slips");
    Check(Read(Early, D, 0.30f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "higher roll with time: guards");
    Check(Read(Kick, D, 0.10f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "low roll, no time: guards, never slips late");
    const FSeen Last = Throwing("Kick", Attacks["Kick"].Startup - 0.03f, true, 150.f, 70.f);
    Check(Read(Last, D, 0.10f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "30 ms of wind-up left: no time to step");
    const FSeen Middle = Throwing("Kick", 0.09f, true, 150.f, 0.f);    // dead centre of his line
    Check(Read(Middle, D, 0.10f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "in the middle of his line: 28 cm clears nothing, guards");
    FReadDials Heavy = D; Heavy.SlipShare = 0.f;
    Check(Read(Early, Heavy, 0.0f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Guard, "heavy feet never slip");

    // Which way: the shorter of across the box and back out of its reach.
    Check(SlipWay(Early, 400.f) == ESlip::Across, "near the side: across");
    Check(SlipWay(Middle, 400.f) == ESlip::None, "in the middle, in reach: no way out in time");
    const FSeen Deep = Throwing("Kick", 0.09f, true, Attacks["Kick"].Reach + 60.f - 20.f, 0.f);   // 20 cm inside the reach's end
    Check(SlipWay(Deep, 400.f) == ESlip::Back, "at the end of his reach: back");
    Check(SlipWay(Deep, 200.f) == ESlip::None, "...unless the feet are too slow for even that");
    FSeen Live = Early; Live.Elapsed = Attacks["Kick"].Startup + 0.01f;
    Check(SlipWay(Live, 900.f) == ESlip::None, "a strike already live is not stepped off");
    Check(Near(SlipDirection(FVector(1.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f), ESlip::Back).X, 1.f), "back is along his facing, away from him");
    // The margin: a step to the box's very edge is not a step out of it.
    FSeen Edge = Throwing("Kick", 0.09f, true, 150.f, 80.f - 0.07f * 400.f);
    Check(SlipWay(Edge, 400.f) == ESlip::None, "a step that only reaches the edge is no slip");
    // Not in his line: nothing to guard.
    const FSeen Wide = Throwing("Kick", 0.11f, false, 150.f);
    Check(Read(Wide, D, 0.f, 1.f, 0.07f, 130.f, true, 0) != EIntent::Guard, "a strike not aimed at me is not guarded");
    // Slip direction: across his facing, to my own side.
    const FVector HisFacing(1.f, 0.f, 0.f);
    FVector Step = SlipDirection(HisFacing, FVector(100.f, 15.f, 0.f));
    Check(Near(Step.Y, 1.f) && Near(Step.X, 0.f), "I am a little to his left: slip further left");
    Step = SlipDirection(HisFacing, FVector(100.f, -15.f, 0.f));
    Check(Near(Step.Y, -1.f), "a little to his right: slip right");
    // ...and at every facing: a unit step across his facing, to my own side.
    int Bad = 0;
    for (int A = 0; A < 360; A += 10)
    {
        const float Rad = A * 3.14159265f / 180.f;
        const FVector Fc = Rotate(HisFacing, Rad);
        const FVector Across(-Fc.Y, Fc.X, 0.f);
        for (int Side = -1; Side <= 1; Side += 2)
        {
            const FVector HimToMe = Rotate(FVector(100.f, 15.f * Side, 0.f), Rad);
            const FVector S = SlipDirection(Fc, HimToMe);
            if (!Near(FVector::DotProduct(S, Fc), 0.f)) ++Bad;
            if (!Near(S.Size2D(), 1.f)) ++Bad;
            if (FVector::DotProduct(S, Across) * FVector::DotProduct(HimToMe, Across) <= 0.f) ++Bad;
            const FVector B = SlipDirection(Fc, HimToMe, ESlip::Back);
            if (!Near(FVector::DotProduct(B, Fc), 1.f)) ++Bad;
        }
    }
    Check(Bad == 0, "a slip is across his facing, to my side, or back along it, at every facing");
}

static void Punish()
{
    std::printf("PUNISH  (land inside his recovery, or not at all)\n");
    FReadDials D; D.ReactionSeconds = 0.10f; D.PunishChance = 1.f;
    // A kick at 0.30 s in: 0.23 s of recovery left. A jab (0.07) punishes; a
    // kick (0.16) punishes; nothing punishes with 0.05 left.
    const float KickTotal = Attacks["Kick"].Startup + Attacks["Kick"].Active + Attacks["Kick"].Recovery;
    FSeen Late = Throwing("Kick", 0.30f, false, 120.f);
    Check(Near(RecoveryLeft(Late), KickTotal - 0.30f), "recovery left");
    Check(Read(Late, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, true, 0) == EIntent::Punish, "a jab punishes a kick's recovery");
    Check(Read(Late, D, 1.f, 0.f, Attacks["Kick"].Startup, 178.f, true, 0) == EIntent::Punish, "so does a kick, just");
    FSeen Nearly = Throwing("Kick", KickTotal - 0.03f, false, 120.f);
    Check(Read(Nearly, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, true, 0) != EIntent::Punish, "30 ms left: too late even for a jab");
    FSeen Just = Throwing("Kick", KickTotal - 0.06f, false, 120.f);
    Check(Read(Just, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, true, 0) == EIntent::Punish, "60 ms left: a jab still lands in it");
    Check(CanPunish(0.10f, 0.07f, 120.f, 130.f) && !CanPunish(0.10f, 0.16f, 120.f, 178.f), "the window is startup against recovery left");
    Check(!CanPunish(0.20f, 0.07f, 300.f, 130.f), "out of reach: no punish");
    Check(!CanPunish(0.f, 0.07f, 100.f, 130.f), "nothing to punish when he is free");
    // A whiff: he is live and I am not in his line -- the window opens at once.
    FSeen Whiff = Throwing("Kick", 0.18f, false, 120.f);
    Check(Read(Whiff, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, true, 0) == EIntent::Punish, "a whiff is punished while he is still swinging");
    FSeen Live = Throwing("Kick", 0.18f, true, 120.f);
    Check(Read(Live, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, true, 0) != EIntent::Punish, "...but not a strike that is landing on me");
    Check(Read(Late, D, 1.f, 0.f, Attacks["Jab"].Startup, 130.f, false, 0) != EIntent::Punish, "nothing legal from here: no punish");
    D.PunishChance = 0.3f;
    Check(Read(Late, D, 1.f, 0.5f, Attacks["Jab"].Startup, 130.f, true, 0) == EIntent::Free, "the punish chance is a chance");
    // The window is seen only after the reaction time, like everything else.
    FReadDials Q; Q.ReactionSeconds = 0.08f; Q.PunishChance = 1.f;
    Check(Read(Throwing("Jab", 0.075f, false, 100.f), Q, 1.f, 0.f, 0.07f, 130.f, true, 0) != EIntent::Punish,
          "a whiff seen before the reaction time is not punished");
    Check(Read(Throwing("Jab", 0.08f, false, 100.f), Q, 1.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Punish,
          "...and is, once the reaction time has passed");
    FReadDials Sl; Sl.ReactionSeconds = 0.20f; Sl.PunishChance = 1.f;
    Check(Read(Throwing("Kick", 0.19f, false, 120.f), Sl, 1.f, 0.f, 0.07f, 130.f, true, 0) != EIntent::Punish,
          "a kick's whiff at 0.19 s is not yet seen by a 0.20 s eye");
    Check(Read(Throwing("Kick", 0.21f, false, 120.f), Sl, 1.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Punish,
          "...and is at 0.21");
}

static void Other()
{
    std::printf("PRESS, FLANK, WAIT\n");
    FReadDials D; D.GuardRespect = 0.5f;
    FSeen S;
    S.State = SHit; S.Distance = 100.f;
    Check(Read(S, D, 1.f, 1.f, 0.07f, 130.f, true, 0) == EIntent::Press, "he is stunned: press");
    Check(Read(S, D, 1.f, 1.f, 0.07f, 130.f, false, 0) == EIntent::Free, "...if anything is legal from here");
    S = FSeen(); S.State = SDash;
    Check(Read(S, D, 0.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Wait, "he is dashing: wait");
    S.State = SDown;
    Check(Read(S, D, 0.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Wait, "he is down: wait");
    S.State = SDead;
    Check(Read(S, D, 0.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Free, "he is dead: nothing");
    S = FSeen(); S.State = SBlock; S.bBlocking = true; S.bFacingMe = true;
    Check(Read(S, D, 1.f, 0.4f, 0.07f, 130.f, true, 0) == EIntent::Flank, "his guard faces me: go round it");
    Check(Read(S, D, 1.f, 0.6f, 0.07f, 130.f, true, 0) == EIntent::Free, "...or not, on the roll");
    S.bFacingMe = false;
    Check(Read(S, D, 1.f, 0.4f, 0.07f, 130.f, true, 0) == EIntent::Free, "his guard is turned away: it covers nothing of mine");
    // Respect grows with every strike the guard has stopped.
    Check(Near(GuardRespectNow(0.5f, 0), 0.5f) && Near(GuardRespectNow(0.5f, 2), 0.94f) && GuardRespectNow(0.5f, 5) <= 0.95f,
          "a guard that keeps stopping me earns respect, to a cap");
    S.bFacingMe = true;
    Check(Read(S, D, 1.f, 0.9f, 0.07f, 130.f, true, 3) == EIntent::Flank, "three blocked in a row: almost always round it");
    // Reading beats the guard rule: a raised guard does not stop a punish.
    // (A blocking man is not attacking, so this is the press case.)
    S = FSeen(); S.State = SHit; S.bBlocking = true; S.bFacingMe = true;
    Check(Read(S, D, 1.f, 0.f, 0.07f, 130.f, true, 0) == EIntent::Press, "stunned beats guarding");
}

// ------------------------------------------------------------------- crowd

static void Roles()
{
    std::printf("ROLES  (a wave round him, off his facing)\n");
    // Somewhere in the world, not at the origin: at (0,0,0) a function that
    // forgot to subtract his position would pass every check below.
    const FVector Him(4200.f, -1700.f, 90.f);
    // Bearings: front, flanks, back, wide.
    Check(RoleBearing(0) == 0.f && RoleBearing(3) == 180.f && RoleBearing(1) == -RoleBearing(2), "the six bearings");
    Check(RoleLane(0) == 0.f && RoleLane(6) > 0.f && RoleBearing(6) == RoleBearing(0), "the seventh repeats the first, further out");

    // Bearing: left is positive.
    const FVector F(1.f, 0.f, 0.f);
    Check(Near(BearingOf(Him, F, Him + FVector(100.f, 0.f, 0.f)), 0.f), "ahead is 0");
    Check(Near(BearingOf(Him, F, Him + FVector(0.f, 100.f, 0.f)), 90.f), "his left is +90");
    Check(Near(FMath::Abs(BearingOf(Him, F, Him + FVector(-100.f, 0.f, 0.f))), 180.f), "behind is 180");
    Check(Near(WrapDegrees(370.f), 10.f) && Near(WrapDegrees(-190.f), 170.f) && Near(WrapDegrees(180.f), 180.f), "wrap");

    // A spot is at its range and its bearing.
    int Bad = 0;
    for (int A = 0; A < 360; A += 15)
    {
        const FVector Fc = Rotate(F, A * 3.14159265f / 180.f);
        for (int R = 0; R < RoleCount; ++R)
        {
            const FVector S = RoleSpot(Him, Fc, RoleBearing(R), 200.f, 0.f);
            if (!Near((S - Him).Size2D(), 200.f, 1e-2f)) ++Bad;
            if (!Near(FMath::Abs(WrapDegrees(BearingOf(Him, Fc, S) - RoleBearing(R))), 0.f, 0.05f)) ++Bad;
        }
    }
    Check(Bad == 0, "every role spot is its range out at its bearing, at every facing");

    // Six from one side: all six roles given, no two alike, the one already
    // in front gets the front, and the assignment turns with the facing.
    FVector P[6];
    for (int I = 0; I < 6; ++I) P[I] = Him + FVector(600.f + I * 40.f, -200.f + I * 80.f, 0.f);
    int Role[6];
    AssignRoles(Him, F, P, 6, Role);
    bool Distinct = true; int Seen = 0;
    for (int I = 0; I < 6; ++I) { if (Role[I] < 0) Distinct = false; Seen |= 1 << Role[I]; }
    Check(Distinct && Seen == 63, "six fighters, six different roles");
    int FrontI = -1; float BestErr = 1e9f;
    for (int I = 0; I < 6; ++I) { const float E = FMath::Abs(BearingOf(Him, F, P[I])); if (E < BestErr) { BestErr = E; FrontI = I; } }
    Check(Role[FrontI] == 0, "the one nearest his front is the presser");
    Bad = 0;
    for (int A = 0; A < 360; A += 30)
    {
        const float Rad = A * 3.14159265f / 180.f;
        FVector Q[6]; int R2[6];
        for (int I = 0; I < 6; ++I) Q[I] = Him + Rotate(P[I] - Him, Rad);
        AssignRoles(Him, Rotate(F, Rad), Q, 6, R2);
        for (int I = 0; I < 6; ++I) if (R2[I] != Role[I]) ++Bad;
    }
    Check(Bad == 0, "the roles turn with the fight");
    // Eight: two take the outer lane.
    FVector P8[8]; int R8[8];
    for (int I = 0; I < 8; ++I) P8[I] = Him + Rotate(FVector(500.f, 0.f, 0.f), I * 0.7f);
    AssignRoles(Him, F, P8, 8, R8);
    int Outer = 0; for (int I = 0; I < 8; ++I) if (R8[I] >= RoleCount) ++Outer;
    Check(Outer == 2, "eight fighters: two on the outer ring");

    // Steering: toward the role, dead band inside 12 degrees.
    Check(RoleSteer(0.f, 5.f) == 0.f, "inside the dead band: the style circles as it likes");
    Check(RoleSteer(0.f, 110.f) == 1.f && RoleSteer(0.f, -110.f) == -1.f, "far off: full steer, to the left for a left bearing");
    Check(RoleSteer(170.f, -170.f) > 0.f, "the short way round the back");
    Check(Near(RoleSteer(0.f, 30.f), 0.5f), "half steer at 30 degrees");
    // With a memory: in at 12, out at 4, so the band's edge is not twitched on.
    bool St = false;
    Check(RoleSteerHeld(0.f, 10.f, St) == 0.f && !St, "inside the band, not steering: stays put");
    Check(RoleSteerHeld(0.f, 14.f, St) > 0.f && St, "past the band: starts steering");
    Check(RoleSteerHeld(0.f, 8.f, St) > 0.f && St, "back inside 12 but not yet 4: keeps steering");
    Check(RoleSteerHeld(0.f, 3.f, St) == 0.f && !St, "inside 4: settled");
    Check(RoleSteerHeld(0.f, 10.f, St) == 0.f && !St, "...and 10 does not start it again");
    // A step along RoundHim raises my bearing, at every facing and position.
    Bad = 0;
    for (int A = 0; A < 360; A += 20)
    {
        const FVector Fc = Rotate(F, A * 3.14159265f / 180.f);
        for (int B = -170; B <= 170; B += 40)
        {
            const FVector Me = RoleSpot(Him, Fc, static_cast<float>(B), 250.f, 0.f);
            const FVector T = RoundHim(Him, Me);
            const FVector Me2 = Me + T * 20.f;
            if (WrapDegrees(BearingOf(Him, Fc, Me2) - BearingOf(Him, Fc, Me)) <= 0.f) ++Bad;
            if (!Near(T.Size2D(), 1.f)) ++Bad;
        }
    }
    Check(Bad == 0, "a step round him raises the bearing, everywhere");
}

static void Lines()
{
    std::printf("LINES  (nobody stands in a teammate's)\n");
    // Off the origin, for the same reason as the roles.
    const FVector Me(2500.f, -900.f, 0.f), Him = Me + FVector(300.f, 0.f, 0.f);
    Check(LineBlocked(Me, Him, Me + FVector(150.f, 20.f, 0.f), 60.f), "a man 20 cm off the middle of my line blocks it");
    Check(!LineBlocked(Me, Him, Me + FVector(150.f, 80.f, 0.f), 60.f), "80 cm off: clear");
    Check(!LineBlocked(Me, Him, Me + FVector(-50.f, 0.f, 0.f), 60.f), "behind me: clear");
    Check(!LineBlocked(Me, Him, Me + FVector(350.f, 0.f, 0.f), 60.f), "beyond him: clear");
    Check(!LineBlocked(Me, Me, Me, 60.f), "on top of him: no line");
    FVector Step = ClearLineStep(Me, Him, Me + FVector(150.f, 20.f, 0.f));
    Check(Near(Step.Y, -1.f) && Near(Step.X, 0.f), "he is on my left: step right");
    Step = ClearLineStep(Me, Him, Me + FVector(150.f, -20.f, 0.f));
    Check(Near(Step.Y, 1.f), "on my right: step left");
    int Bad = 0;
    for (int A = 0; A < 360; A += 10)
    {
        const float Rad = A * 3.14159265f / 180.f;
        const FVector O = Me + Rotate(FVector(150.f, 20.f, 0.f), Rad);
        const FVector H = Me + Rotate(FVector(300.f, 0.f, 0.f), Rad);
        if (!LineBlocked(Me, H, O, 60.f)) ++Bad;
        if (LineBlocked(Me, H, Me + Rotate(FVector(150.f, 80.f, 0.f), Rad), 60.f)) ++Bad;
        const FVector S = ClearLineStep(Me, H, O);
        if (FVector::Dist(S, Rotate(FVector(0.f, -1.f, 0.f), Rad)) > 1e-3f) ++Bad;
    }
    Check(Bad == 0, "blocked lines and the step off them turn with the fight");
}

static void Tokens()
{
    std::printf("TOKENS  (who gets to swing)\n");
    Check(AttackScore(130.f, 130.f, 0.f, true) > AttackScore(200.f, 130.f, 0.f, true), "nearer the range scores higher");
    Check(AttackScore(130.f, 130.f, 0.f, true) > AttackScore(130.f, 130.f, 180.f, true), "the front scores over the back");
    Check(AttackScore(130.f, 130.f, 0.f, false) == 0.f, "a blocked line scores nothing");
    Check(AttackScore(400.f, 130.f, 0.f, true) > 0.f && AttackScore(400.f, 130.f, 180.f, true) == 0.f,
          "well out of range, only the front bonus is left");
    Check(IsBehind(150.f) && IsBehind(-150.f) && !IsBehind(90.f), "behind is past 120 degrees");
    Check(MayAttack(1.f, false, 0, 0, 2), "a free slot: yes");
    Check(!MayAttack(1.f, false, 2, 0, 2), "both taken: no");
    Check(!MayAttack(0.f, false, 0, 0, 2), "unplaced: no");
    Check(MayAttack(1.f, true, 1, 0, 2), "one from behind is allowed");
    Check(!MayAttack(1.f, true, 1, 1, 2), "a second from behind is not");
}


// --------------------------------------------------------------- phase two

/** The browser's isBoss line, read rather than copied: which kinds it
    enrages, as their rows' names (kind 'boss' is row Boss). */
static std::vector<std::string> BrowserPhaseTwo()
{
    std::vector<std::string> Rows;
    FILE* F = std::fopen("../saud-fighter/index.html", "rb");
    Check(F != nullptr, "the browser's index.html found");
    if (!F) return Rows;
    char Line[4096];
    while (std::fgets(Line, sizeof Line, F))
    {
        const char* At = std::strstr(Line, "var isBoss");
        if (!At) continue;
        for (const char* P = At; (P = std::strstr(P, "e.kind === '")); )
        {
            P += std::strlen("e.kind === '");
            std::string K;
            while (*P && *P != '\'') K += *P++;
            if (!K.empty()) K[0] = (char)std::toupper((unsigned char)K[0]);
            Rows.push_back(K);
        }
        break;
    }
    std::fclose(F);
    return Rows;
}

static void PhaseTwo()
{
    std::printf("PHASE TWO\n");
    const std::vector<std::string> Browser = BrowserPhaseTwo();
    Check(!Browser.empty(), "the browser's isBoss line is there");
    auto InBrowser = [&](const std::string& R) { for (const auto& B : Browser) if (B == R) return true; return false; };
    // Every boss row in DT_Fighters: phase two exactly where the browser has it.
    FILE* F = std::fopen("Content/Data/DT_Fighters.csv", "rb");
    Check(F != nullptr, "DT_Fighters.csv found");
    int Bosses = 0;
    if (F)
    {
        char Line[1024];
        if (!std::fgets(Line, sizeof Line, F)) Line[0] = 0;
        while (std::fgets(Line, sizeof Line, F))
        {
            std::vector<std::string> C; std::string Cur; bool Q = false;
            for (const char* P = Line; *P && *P != '\n' && *P != '\r'; ++P)
            {
                if (*P == '"') Q = !Q;
                else if (*P == ',' && !Q) { C.push_back(Cur); Cur.clear(); }
                else Cur += *P;
            }
            C.push_back(Cur);
            if (C.size() < 11) continue;
            const bool bBoss = C[10] == "true";
            const bool Want = bBoss && InBrowser(C[0]);
            if (bBoss) ++Bosses;
            const std::string Msg = C[0] + (Want ? " has a phase two, as in the browser" : " has no phase two, as in the browser");
            Check(HasPhaseTwo(C[0].c_str()) == Want || !bBoss, Msg.c_str());
        }
        std::fclose(F);
    }
    Check(Bosses == 3, "three boss rows");
    Check(HasPhaseTwo("Boss") && HasPhaseTwo("Saqr") && !HasPhaseTwo("Zayos"),
          "AL-WAHSH and AL-SAQR enrage at half health; ZAYOS does not");
    Check(!HasPhaseTwo(nullptr) && !HasPhaseTwo("") && !HasPhaseTwo("Bos") && !HasPhaseTwo("Bosses"),
          "a name is matched whole");
}

// ------------------------------------------------------ the bosses' styles

/** One boss's own hitting and moving, as Tools/levels/build_data_assets.py
    writes it into Content/Data/DT_BossStyles.csv. */
struct FBossStyle
{
    std::string After;
    float Interval = 0.f, RowInterval = 0.f, Push = 1.f, Preferred = 0.f, Reset = 0.f;
    std::vector<std::vector<std::string>> Blows;
    std::vector<float> Weights;
};

static std::vector<std::string> Split(const std::string& S, char By)
{
    std::vector<std::string> Out; std::string Cur;
    for (char Ch : S) { if (Ch == By) { Out.push_back(Cur); Cur.clear(); } else if (Ch != '\n' && Ch != '\r') Cur += Ch; }
    Out.push_back(Cur);
    return Out;
}

static std::map<std::string, FBossStyle> LoadBossStyles()
{
    std::map<std::string, FBossStyle> Out;
    FILE* F = std::fopen("Content/Data/DT_BossStyles.csv", "rb");
    Check(F != nullptr, "DT_BossStyles.csv found");
    if (!F) return Out;
    char Line[1024];
    if (!std::fgets(Line, sizeof Line, F)) Line[0] = 0;
    while (std::fgets(Line, sizeof Line, F))
    {
        const std::vector<std::string> C = Split(Line, ',');
        if (C.size() < 8) continue;
        FBossStyle B;
        B.After = C[1]; B.Interval = std::stof(C[2]); B.RowInterval = std::stof(C[3]);
        B.Push = std::stof(C[4]); B.Preferred = std::stof(C[5]); B.Reset = std::stof(C[6]);
        for (const std::string& One : Split(C[7], ';'))
        {
            const std::vector<std::string> Parts = Split(One, ':');
            if (Parts.size() != 2) continue;
            B.Blows.push_back(Split(Parts[0], '+'));
            B.Weights.push_back(std::stof(Parts[1]));
        }
        Out[C[0]] = B;
    }
    std::fclose(F);
    return Out;
}

/** Each boss's move list and row interval, out of DT_Fighters.csv. */
static std::map<std::string, std::string> BossMoves()
{
    std::map<std::string, std::string> Out;
    FILE* F = std::fopen("Content/Data/DT_Fighters.csv", "rb");
    if (!F) return Out;
    char Line[1024];
    if (!std::fgets(Line, sizeof Line, F)) Line[0] = 0;
    while (std::fgets(Line, sizeof Line, F))
    {
        std::vector<std::string> C; std::string Cur; bool Q = false;
        for (const char* P = Line; *P && *P != '\n' && *P != '\r'; ++P)
        {
            if (*P == '"') { Q = !Q; Cur += *P; }
            else if (*P == ',' && !Q) { C.push_back(Cur); Cur.clear(); }
            else Cur += *P;
        }
        C.push_back(Cur);
        if (C.size() >= 13 && C[10] == "true") Out[C[0]] = C[12];
    }
    std::fclose(F);
    return Out;
}

static bool Is(const std::vector<std::string>& Blows, std::initializer_list<const char*> Want)
{
    if (Blows.size() != Want.size()) return false;
    size_t i = 0;
    for (const char* W : Want) { if (Blows[i++] != W) return false; }
    return true;
}

static float Seconds(const std::string& Row)
{
    const FAtk& A = Attacks[Row];
    return A.Startup + A.Active + A.Recovery;
}

/** Damage a second with every blow landing: the loop before 2026-12-22
    (B null) or his combinations, frame by frame at 60 Hz from the Mid band,
    as FightStyleComponent runs them. The PRESS is in both: a man still
    stunned by the last blow is hit once more at once, cooldown or not. The
    openers, their weights and chances are build_data_assets.STRIKE_BANDS
    over his move list (a move listed twice weighs twice). */
static float Dps(const std::string& Moves, float RowInterval, const FBossStyle* B)
{
    struct FBand { const char* Name; float Weight, Opens; };
    const FBand Mid[] = { {"Jab", 1.6f, 0.75f}, {"Cross", 1.1f, 0.35f}, {"Hook", 0.9f, 0.20f}, {"Kick", 1.0f, 0.15f} };
    float W[4] = { 0.f, 0.f, 0.f, 0.f };
    for (int i = 0; i < 4; ++i)
    {
        const std::string Quoted = std::string("\"\"") + Mid[i].Name + "\"\"";
        for (size_t At = Moves.find(Quoted); At != std::string::npos; At = Moves.find(Quoted, At + 1)) W[i] += Mid[i].Weight;
    }
    unsigned Seed = 12345u;
    auto Roll = [&Seed]() { Seed = Seed * 1664525u + 1013904223u; return static_cast<float>(Seed >> 8) / 16777216.f; };
    const float Jit = std::fmax(0.15f, std::fmin(0.45f, 0.55f - RowInterval * 0.12f));
    const float Interval = B ? B->Interval : RowInterval, Dt = 1.f / 60.f;
    float Cool = 0.f, Stun = 0.f, Busy = 0.f, ToLand = -1.f, LandDmg = 0.f, LandStun = 0.f;
    double Dealt = 0.0; int Follow = 0; size_t Next = 0; bool Pressed = false;
    const std::vector<std::string>* Now = nullptr;
    const int Frames = 60 * 20000;
    for (int F = 0; F < Frames; ++F)
    {
        Cool = std::fmax(0.f, Cool - Dt); Stun = std::fmax(0.f, Stun - Dt); Busy -= Dt;
        if (ToLand > 0.f && (ToLand -= Dt) <= 0.f) { Dealt += LandDmg; Stun = std::fmax(Stun, LandStun); }
        if (Stun <= 0.f) Pressed = false;
        if (Busy > 0.f) continue;
        const bool Press = Stun > 0.f && !Pressed;
        std::string M;
        auto Beat = [&]() { return CombinationCooldown(Interval, 1.f - Jit + 2.f * Jit * Roll(), 1.f); };
        if (Now)
        {
            M = (*Now)[Next++];
        }
        else if (!Press && Cool > 0.f) continue;
        else if (!B && Follow > 0) { M = Mid[PickWeighted(W, 4, Roll())].Name; --Follow; Cool = 0.06f; }
        else if (B && !Press)
        {
            Now = &B->Blows[PickWeighted(B->Weights.data(), static_cast<int>(B->Weights.size()), Roll())];
            Next = 1; M = (*Now)[0]; Cool = Beat();
        }
        else
        {
            const int i = PickWeighted(W, 4, Roll());
            M = Mid[i].Name; Pressed = Pressed || Press;
            Follow = Roll() < Mid[i].Opens ? (Roll() < 0.5f ? 1 : 2) : 0;
            Cool = Beat();
        }
        if (Now && Next >= Now->size()) { Cool = RestAfterLast(Cool, Seconds(M)); Now = nullptr; }
        const FAtk& A = Attacks[M];
        Busy = Seconds(M); ToLand = A.Startup; LandDmg = A.Damage;
        LandStun = (M == "Jab" || M == "Cross") ? 0.22f : 0.34f;
    }
    return static_cast<float>(Dealt / (Frames / 60.0));
}

static EAfter AfterOf(const std::string& Name)
{
    return Name == "StepOut" ? EAfter::StepOut : (Name == "Plant" ? EAfter::Plant : EAfter::Stay);
}

static void BossStyles()
{
    // The rules, on their own.
    {
        const float W[] = { 4.f, 3.f, 0.f, 1.f };
        Check(PickWeighted(W, 4, 0.f) == 0 && PickWeighted(W, 4, 0.49f) == 0, "a roll under the first weight's share picks the first");
        Check(PickWeighted(W, 4, 0.51f) == 1 && PickWeighted(W, 4, 0.87f) == 1, "the next share picks the next");
        Check(PickWeighted(W, 4, 0.88f) == 3 && PickWeighted(W, 4, 0.9999f) == 3 && PickWeighted(W, 4, 1.f) == 3,
              "a weight of nothing is never picked, and the top of the roll is the last");
        const float None[] = { 0.f, 0.f };
        Check(PickWeighted(None, 2, 0.5f) == -1 && PickWeighted(W, 0, 0.5f) == -1, "nothing to pick is no pick");
        Check(Near(RestAfterLast(0.9f, 0.3f), 0.9f) && Near(RestAfterLast(0.05f, 0.5f), 0.5f + MinRestSeconds) && Near(RestAfterLast(-1.f, 0.f), MinRestSeconds),
              "the rest is what is left of the interval, and never under the least");
        Check(Near(CombinationCooldown(2.f, 1.f, 1.f), 2.f) && Near(CombinationCooldown(2.f, 1.2f, 1.f), 2.4f),
              "the interval and its jitter are the time from one combination to the next");
        Check(Near(PushTaken(500.f, 1.f), 500.f) && Near(PushTaken(500.f, 0.5f), 250.f) && Near(PushTaken(500.f, -1.f), 0.f),
              "a blow pushes him by his style's share of it");
    }

    const std::map<std::string, FBossStyle> Styles = LoadBossStyles();
    const std::map<std::string, std::string> Moves = BossMoves();
    Check(Styles.size() == 3 && Styles.count("Boss") && Styles.count("Saqr") && Styles.count("Zayos"),
          "all three bosses have a style of their own, and nobody else");
    if (Styles.size() != 3 || Moves.size() != 3) return;
    const FBossStyle& Wahsh = Styles.at("Boss");
    const FBossStyle& Saqr = Styles.at("Saqr");
    const FBossStyle& Zayos = Styles.at("Zayos");

    // Order: what each throws, in what order, and which most.
    Check(Wahsh.Blows.size() == 4 && Is(Wahsh.Blows[0], {"Jab", "Cross", "Hook"}) && Is(Wahsh.Blows[1], {"Jab", "Cross", "Knee"})
          && Is(Wahsh.Blows[2], {"Hook"}) && Is(Wahsh.Blows[3], {"Kick"}),
          "AL-WAHSH: Jab-Cross-Hook, Jab-Cross-Knee, a hook, a kick, in that order");
    Check(Wahsh.Weights.size() == 4 && Wahsh.Weights[0] >= Wahsh.Weights[1] && Wahsh.Weights[1] > Wahsh.Weights[2]
          && Wahsh.Weights[2] > Wahsh.Weights[3] && Wahsh.Weights[3] > 0.f,
          "AL-WAHSH: the combinations most, one hook sometimes, a kick rarely");
    Check(Saqr.Blows.size() == 3 && Is(Saqr.Blows[0], {"Kick"}) && Is(Saqr.Blows[1], {"Jab", "Kick"}) && Is(Saqr.Blows[2], {"Jab", "Cross", "Kick"}),
          "AL-SAQR: a Kick, Jab-Kick, Jab-Cross-Kick, in that order");
    Check(Saqr.Weights.size() == 3 && Saqr.Weights[0] >= Saqr.Weights[1] && Saqr.Weights[1] > Saqr.Weights[2] && Saqr.Weights[2] > 0.f,
          "AL-SAQR: one kick or Jab-Kick most, Jab-Cross-Kick sometimes");
    Check(Zayos.Blows.size() == 3 && Is(Zayos.Blows[0], {"Hook", "Cross"}) && Is(Zayos.Blows[1], {"Jab", "Cross", "Hook"}) && Is(Zayos.Blows[2], {"Cross"}),
          "ZAYOS: Hook-Cross, Jab-Cross-Hook, a Cross, in that order");
    Check(Zayos.Weights.size() == 3 && Zayos.Weights[0] > Zayos.Weights[1] && Zayos.Weights[1] > Zayos.Weights[2] && Zayos.Weights[2] > 0.f,
          "ZAYOS: Hook-Cross most");
    bool Kicks = false, Ends = true, Listed = true;
    for (const auto& B : Zayos.Blows) for (const std::string& M : B) Kicks = Kicks || M == "Kick" || M == "Knee" || M == "Special";
    Check(!Kicks, "ZAYOS only ever punches");
    for (const auto& B : Saqr.Blows) Ends = Ends && !B.empty() && B.back() == "Kick";
    Check(Ends, "every one of AL-SAQR's ends on the kick");
    for (const auto& S : Styles)
        for (const auto& B : S.second.Blows)
            for (const std::string& M : B)
                Listed = Listed && Attacks.count(M) && Moves.at(S.first).find("\"\"" + M + "\"\"") != std::string::npos;
    Check(Listed, "every blow of a combination is a move on his own row");
    for (const auto& S : Styles)
    {
        // The weighted pick walks his combinations in the order written.
        const FBossStyle& B = S.second;
        float Total = 0.f, At = 0.f; bool InOrder = !B.Weights.empty();
        for (float W : B.Weights) Total += W;
        for (size_t i = 0; i < B.Weights.size(); ++i)
        {
            InOrder = InOrder && PickWeighted(B.Weights.data(), static_cast<int>(B.Weights.size()), (At + 0.5f * B.Weights[i]) / Total) == static_cast<int>(i);
            At += B.Weights[i];
        }
        Check(InOrder, (S.first + ": a roll through his weights picks his combinations in order").c_str());
    }

    // Rest: from one combination to the next, and after the last blow.
    Check(Saqr.Interval < Wahsh.Interval && Wahsh.Interval < Zayos.Interval,
          "AL-SAQR rests least, ZAYOS most");
    for (const auto& S : Styles)
    {
        const FBossStyle& B = S.second;
        bool Breath = true;
        for (const auto& Blows : B.Blows)
        {
            float Lead = 0.f;
            for (size_t k = 0; k + 1 < Blows.size(); ++k) Lead += Seconds(Blows[k]) + 0.06f;
            Breath = Breath && RestAfterLast(CombinationCooldown(B.Interval, 1.f, 1.f / 0.70f) - Lead, Seconds(Blows.back())) >= Seconds(Blows.back()) + MinRestSeconds - 1e-3f;
        }
        Check(Breath, (S.first + ": a breath follows every combination, in phase two as well").c_str());
        const float Two = CombinationCooldown(B.Interval, 1.f, 1.f / 0.70f);
        Check(HasPhaseTwo(S.first.c_str()) ? Near(Two, B.Interval * 0.70f) : true,
              (S.first + ": his phase two rests 0.70 of the time").c_str());
        const float Was = Dps(Moves.at(S.first), B.RowInterval, nullptr), Now = Dps(Moves.at(S.first), B.RowInterval, &B);
        std::printf("  %-6s damage a second, all landing, before power: %.1f -> %.1f (%+.0f%%)\n", S.first.c_str(), Was, Now, 100.f * (Now / Was - 1.f));
        Check(Was > 0.f && std::fabs(Now / Was - 1.f) <= 0.10f,
              (S.first + ": his damage a second is within 10% of what it was").c_str());
    }
    Check(!HasPhaseTwo("Zayos"), "ZAYOS has no phase two to rest less in");

    // Distance: what the feet do after one.
    Check(Wahsh.After == "Stay" && Saqr.After == "StepOut" && Zayos.After == "Plant",
          "AL-WAHSH stays, AL-SAQR steps out, ZAYOS plants");
    {
        const float Wanted = AfterWanted(AfterOf(Wahsh.After), Wahsh.Preferred, Wahsh.Reset, 140.f);
        Check(Wanted < Wahsh.Preferred && Wanted > 0.5f * Wahsh.Preferred && AfterMoves(AfterOf(Wahsh.After)),
              "AL-WAHSH stays inside his own range after hitting");
        Check(Near(AfterSeconds(AfterOf(Wahsh.After), 0.9f, 0.4f), 0.9f) && AfterSide(AfterOf(Wahsh.After), 1.f) == 1.f,
              "...for the whole rest, on the side he was on");
    }
    {
        const float Wanted = AfterWanted(AfterOf(Saqr.After), Saqr.Preferred, Saqr.Reset, 120.f);
        Check(Near(Wanted, Saqr.Reset) && Wanted > Saqr.Preferred * 1.3f && AfterMoves(AfterOf(Saqr.After)),
              "AL-SAQR steps out past his range after hitting");
        Check(Wanted <= Saqr.Preferred * 1.85f && Wanted <= Attacks["Kick"].Reach + 60.f,
              "...and is still at kicking range out there");
        Check(AfterSide(AfterOf(Saqr.After), 1.f) == -1.f && AfterSide(AfterOf(Saqr.After), -1.f) == 1.f,
              "...and changes side");
        bool Out = true, Held = true;
        for (const auto& Blows : Saqr.Blows)
        {
            const float Last = Seconds(Blows.back());
            float Lead = 0.f;
            for (size_t k = 0; k + 1 < Blows.size(); ++k) Lead += Seconds(Blows[k]) + 0.06f;
            const float Rest = RestAfterLast(CombinationCooldown(Saqr.Interval, 1.f, 1.f) - Lead, Last);
            Out = Out && AfterSeconds(EAfter::StepOut, Rest, Last) >= Last + MinRestSeconds - 1e-3f;
        }
        for (const auto& S : Styles) for (const auto& Blows : S.second.Blows) for (const std::string& M : Blows)
            Held = Held && ComboHoldSeconds > Seconds(M) + 0.2f;
        Check(Out, "...with time to do it once the kick is over");
        Check(Held, "a combination is not let go while its own blow is still in the air");
        Check(Near(AfterWanted(EAfter::StepOut, 130.f, 0.f, 100.f), 130.f), "a step out with nowhere to step to is his own range");
    }
    {
        const EAfter A = AfterOf(Zayos.After);
        Check(!AfterMoves(A) && Near(AfterWanted(A, Zayos.Preferred, Zayos.Reset, 97.f), 97.f),
              "ZAYOS stands where he threw it");
        Check(Near(AfterSeconds(A, 1.5f, 0.36f), 0.36f + PlantSeconds) && Near(AfterSeconds(A, 0.2f, 0.36f), 0.2f) && AfterSide(A, 1.f) == 1.f,
              "...for the plant and no longer than the rest");
    }
    Check(Wahsh.Push < 0.7f && Zayos.Push < 0.7f && Saqr.Push > Wahsh.Push && Saqr.Push > Zayos.Push && Saqr.Push <= 1.2f,
          "hits barely move AL-WAHSH and ZAYOS, and move AL-SAQR most");
}

int main()
{
    LoadAttacks();
    States(); Phases(); Reaction(); Defence(); Punish(); Other(); Roles(); Lines(); Tokens(); PhaseTwo(); BossStyles();
    std::printf(Fails ? "\n%d FAILED\n" : "\nall brain checks passed\n", Fails);
    return Fails ? 1 : 0;
}
