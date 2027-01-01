/**
 * What a press throws and at whom, executed (SaudStrikes.h): the punch chain,
 * the elbow and the knee in close, the low kick after a punch, a press kept
 * through a swing, and the stick's aim. And the data: every move it can choose
 * is a row of DT_Attacks, is in Saud's DT_Fighters row, and reaches as far as
 * the distance it is chosen under.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudStrikes.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}

namespace S = SaudStrikes;
using M = S::EMove;

static const float Window = 0.95f;		// SaudGameplay::ComboWindow
static const float Mid = 140.f;			// clear of both close ranges
static const float Far = 1e9f;			// nobody there

static void Punches()
{
    std::printf("THE PUNCHES\n");
    S::FChain C;
    const M A = S::Punch(C, Mid, Window), B = S::Punch(C, Mid, Window), H = S::Punch(C, Mid, Window),
            U = S::Punch(C, Mid, Window), Again = S::Punch(C, Mid, Window);
    Check(A == M::Jab && B == M::Cross && H == M::Hook && U == M::Uppercut && Again == M::Jab,
          "four punches in time: jab, cross, hook, uppercut, and round again");
    S::Tick(C, Window - 0.05f);
    Check(S::Punch(C, Mid, Window) == M::Cross, "a punch inside the window follows the last");
    S::Tick(C, Window + 0.05f);
    Check(S::Punch(C, Mid, Window) == M::Jab, "after the window the chain starts at the jab");

    S::FChain D;
    Check(S::Punch(D, S::ClinchCm - 1.f, Window) == M::Elbow, "a punch in the clinch is an elbow");
    Check(S::Punch(D, S::ClinchCm, Window) == M::Cross, "...and the chain runs on through it");
    S::FChain E;
    Check(S::Punch(E, S::ClinchCm, Window) == M::Jab, "at the clinch's edge it is still the punch");
    S::FChain F;
    Check(S::Punch(F, Far, Window) == M::Jab, "with nobody there it is the jab");
}

static void Kicks()
{
    std::printf("THE KICKS\n");
    S::FChain C;
    Check(S::Kick(C, S::KneeCm) == M::Kick, "a kick on its own is the round kick");
    Check(S::Kick(C, S::KneeCm - 1.f) == M::Knee, "in close it is the knee");
    Check(S::Kick(C, Far) == M::Kick, "with nobody there it is the round kick");

    S::FChain D;
    S::Punch(D, Mid, Window);
    S::Tick(D, 0.3f);
    Check(S::Kick(D, Mid) == M::LowKick, "a kick right after a punch is the low kick");
    Check(S::Kick(D, Mid) == M::Kick, "...once: the next is the round kick");
    Check(S::Punch(D, Mid, Window) == M::Cross, "...and the punches' chain runs on through the kicks");

    S::FChain E;
    S::Punch(E, Mid, Window);
    Check(S::Kick(E, S::KneeCm - 1.f) == M::LowKick, "after a punch, knee range still gives the low kick");
    S::Punch(E, Mid, Window);
    Check(S::Kick(E, S::ClinchCm - 1.f) == M::Knee, "...until the clinch, where it is the knee");

    S::FChain F;
    S::Punch(F, Mid, Window);
    S::Tick(F, Window + 0.05f);
    Check(S::Kick(F, Mid) == M::Kick, "a kick after the window is the round kick");
    S::FChain G;
    S::Punch(G, Mid, Window);
    S::Punch(G, Mid, Window);
    Check(S::Kick(G, Mid) == M::LowKick, "after two punches too");
}

static void KeptPress()
{
    std::printf("THE KEPT PRESS\n");
    using B = S::EBody;
    using D = S::EDo;
    Check(S::OnPress(B::Free) == D::Throw, "free: the press is thrown now");
    Check(S::OnPress(B::Swinging) == D::Keep, "swinging: the press is kept");
    Check(S::OnPress(B::Unable) == D::Ignore, "hit, down, dashing or dead: nothing, as before");
    S::FKept K;
    Check(S::OnTick(K, B::Free) == D::Wait && S::OnTick(K, B::Unable) == D::Wait, "nothing kept: nothing happens");
    K.Press = S::EPress::Punch;
    Check(S::OnTick(K, B::Swinging) == D::Wait, "kept while the swing runs");
    Check(S::OnTick(K, B::Free) == D::Throw, "thrown the moment he is free");
    Check(S::OnTick(K, B::Unable) == D::Drop, "a blow, a fall or a dash drops it");
    Check(std::string(S::RowName(M::LowKick)) == "LowKick" && std::string(S::RowName(M::Uppercut)) == "Uppercut"
          && std::string(S::RowName(M::Elbow)) == "Elbow" && std::string(S::RowName(M::Knee)) == "Knee",
          "the moves go by their table rows");
}

/** Where a man stands: Distance cm from Me, Bearing degrees off +X. */
static FVector At(const FVector& Me, float Distance, float Bearing)
{
    const float R = FMath::DegreesToRadians(Bearing);
    return Me + FVector(Distance * std::cos(R), Distance * std::sin(R), 0.0);
}
static FVector Push(float Bearing, float Tilt = 1.f)
{
    const float R = FMath::DegreesToRadians(Bearing);
    return FVector(Tilt * std::cos(R), Tilt * std::sin(R), 0.0);
}

static void Aim()
{
    std::printf("THE AIM\n");
    const FVector Places[] = { FVector(0.0, 0.0, 0.0), FVector(3400.0, -2100.0, 90.0) };
    const float Bearings[] = { 0.f, 90.f, 180.f, -90.f, 37.f, -143.f };
    bool bRest = true, bPushed = true, bNearer = true, bOther = true, bTrade = true, bCone = true,
         bBehind = true, bFar = true, bInside = true, bUp = true, bNone = true;
    for (const FVector& Me : Places)
    {
        for (float B : Bearings)
        {
            // A man to the side and nearer; another where the stick points and further.
            const FVector Men[] = { At(Me, 100.f, B + 90.f), At(Me, 220.f, B) };
            if (S::AimAt(Me, FVector(0.0, 0.0, 0.0), Men, 2) != -1) bRest = false;
            if (S::AimAt(Me, Push(B, 0.1f), Men, 2) != -1) bRest = false;			// drift, not a push
            if (S::AimAt(Me, Push(B, 0.3f), Men, 2) != 1) bPushed = false;			// a light push is enough
            if (S::AimAt(Me, Push(B), Men, 2) != 1) bPushed = false;
            if (S::AimAt(Me, Push(B + 90.f), Men, 2) != 0) bNearer = false;
            if (S::AimAt(Me, Push(B - 90.f), Men, 2) != -1) bOther = false;		// nobody that way
            // 10 degrees nearer the stick is worth more than 30 cm nearer him, and less than 60.
            const FVector Close[] = { At(Me, 150.f, B + 20.f), At(Me, 180.f - 1.f, B + 10.f) };
            const FVector Wide[] = { At(Me, 150.f, B + 20.f), At(Me, 190.f, B + 10.f) };
            if (S::AimAt(Me, Push(B), Close, 2) != 1 || S::AimAt(Me, Push(B), Wide, 2) != 0) bTrade = false;
            const FVector In[] = { At(Me, 150.f, B + 58.f) }, Out[] = { At(Me, 150.f, B + 62.f) };
            const FVector InOther[] = { At(Me, 150.f, B - 58.f) }, OutOther[] = { At(Me, 150.f, B - 62.f) };
            if (S::AimAt(Me, Push(B), In, 1) != 0 || S::AimAt(Me, Push(B), InOther, 1) != 0
                || S::AimAt(Me, Push(B), Out, 1) != -1 || S::AimAt(Me, Push(B), OutOther, 1) != -1) bCone = false;
            const FVector Back[] = { At(Me, 100.f, B + 180.f) };
            if (S::AimAt(Me, Push(B), Back, 1) != -1) bBehind = false;
            const FVector Near[] = { At(Me, S::AimCm - 1.f, B) }, Gone[] = { At(Me, S::AimCm + 1.f, B) };
            if (S::AimAt(Me, Push(B), Near, 1) != 0 || S::AimAt(Me, Push(B), Gone, 1) != -1) bFar = false;
            const FVector On[] = { Me };
            if (S::AimAt(Me, Push(B), On, 1) != 0) bInside = false;
            // height is not distance: a man on a step is not further off
            const FVector Up[] = { At(Me, 220.f, B) + FVector(0.0, 0.0, 500.0) };
            if (S::AimAt(Me, Push(B), Up, 1) != 0) bUp = false;
            if (S::AimAt(Me, Push(B), Men, 0) != -1) bNone = false;
        }
    }
    Check(bRest, "the stick at rest aims at nobody (the nearest, as before)");
    Check(bPushed, "the stick picks the man that way, over a nearer one to the side");
    Check(bNearer, "...and the other one when it points at him");
    Check(bOther, "nobody that way: nobody picked");
    Check(bTrade, "10 degrees nearer the stick beats 30 cm nearer him, not 60");
    Check(bCone, "60 degrees either side of the stick, and no further");
    Check(bBehind, "never the man behind the stick");
    Check(bFar, "not past 4 m");
    Check(bInside, "a man on top of him is every way");
    Check(bUp, "height is not distance");
    Check(bNone, "nobody there: nobody");
}

// ------------------------------------------------------------------ the data
static std::string Slurp(const char* Path)
{
    FILE* F = std::fopen(Path, "rb");
    if (!F) return std::string();
    std::string Out;
    char Buf[4096];
    size_t N;
    while ((N = std::fread(Buf, 1, sizeof Buf, F)) > 0) Out.append(Buf, N);
    std::fclose(F);
    return Out;
}

/** The line of a table whose first field is Name, or nothing. */
static std::string Row(const std::string& Csv, const char* Name)
{
    const size_t At = Csv.find(std::string("\n") + Name + ",");
    if (At == std::string::npos) return std::string();
    const size_t End = Csv.find('\n', At + 1);
    return Csv.substr(At + 1, End == std::string::npos ? std::string::npos : End - At - 1);
}

/** DT_Attacks' Reach, the seventh field. */
static float ReachOf(const std::string& Line)
{
    size_t At = 0;
    for (int I = 0; I < 6 && At != std::string::npos; ++I)
    {
        At = Line.find(',', At);
        if (At != std::string::npos) ++At;
    }
    return At == std::string::npos ? -1.f : static_cast<float>(std::atof(Line.c_str() + At));
}

static void Data()
{
    std::printf("THE TABLES\n");
    const std::string Attacks = Slurp("Content/Data/DT_Attacks.csv"), Fighters = Slurp("Content/Data/DT_Fighters.csv");
    Check(!Attacks.empty() && !Fighters.empty(), "DT_Attacks.csv and DT_Fighters.csv found");
    const std::string Saud = Row(Fighters, "Saud");
    const M All[] = { M::Jab, M::Cross, M::Hook, M::Uppercut, M::Elbow, M::Kick, M::LowKick, M::Knee };
    for (M Move : All)
    {
        const std::string Name = S::RowName(Move), Line = Row(Attacks, Name.c_str());
        Check(!Line.empty(), (Name + ": a row of DT_Attacks").c_str());
        Check(Saud.find("\"\"" + Name + "\"\"") != std::string::npos, (Name + ": in Saud's Moves").c_str());
    }
    Check(ReachOf(Row(Attacks, "Elbow")) >= S::ClinchCm, "the elbow reaches the clinch it is thrown in");
    Check(ReachOf(Row(Attacks, "Knee")) >= S::ClinchCm, "the knee reaches the clinch too");
    Check(ReachOf(Row(Attacks, "LowKick")) >= S::KneeCm, "the low kick reaches past knee range");
    Check(ReachOf(Row(Attacks, "Uppercut")) >= S::ClinchCm, "the uppercut reaches past the clinch");
}

int main()
{
    Punches();
    Kicks();
    KeptPress();
    Aim();
    Data();
    std::printf(Fails ? "  %d failed\n" : "  all good\n", Fails);
    return Fails ? 1 : 0;
}
