/**
 * The anime look's moving parts, executed: which blows get an impact frame
 * and of what shape and tone, the mark where a heavy blow lands and the
 * wound border when it lands on the player, that the picture's state keeps
 * the bigger of two blows and runs out in real time, that the speed lines
 * redraw on twos -- and the HUD, since 2026-09-28 as what SaudHud::Build
 * actually DRAWS, not the rectangles it is laid out from: every vertex
 * inside the title-safe area and nothing in the fight, legible from a
 * couch, bars that read against their troughs, at every screen shape and
 * size a console or PC puts it on.
 *
 * Every check here has a sabotage in Tools/harness/bites.txt that
 * Tools/harness/bite.sh applies to a copy and proves is caught.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudFeel.h"
#include "../../../Source/SaudFighter/Combat/SaudAnime.h"

#include <cstdio>
#include <cmath>
#include <cstring>
#include <initializer_list>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}
static bool Near(float A, float B, float Eps = 1e-4f) { return std::fabs(A - B) <= Eps; }

using namespace SaudAnime;

static void Blows()
{
    std::printf("BLOWS\n");
    const FBlowLook Light = ForBlow(false, false, false, false);
    const FBlowLook Heavy = ForBlow(true, false, false, false);
    const FBlowLook Down = ForBlow(false, false, false, true);
    const FBlowLook Block = ForBlow(true, true, false, false);
    const FBlowLook Parry = ForBlow(false, false, true, false);

    Check(Light.Impact.Seconds == 0.f && Light.SpeedSeconds == 0.f, "a light hit gets no impact frame");
    Check(Block.Impact.Seconds == 0.f && Block.SpeedSeconds == 0.f, "a block gets none");
    Check(Near(Heavy.Impact.Seconds, Frame) && !Heavy.Impact.bInvertFirst, "a heavy hit: one frame, tone-lit");
    Check(Near(Down.Impact.Seconds, 2.f * Frame) && !Down.Impact.bInvertFirst && Down.Impact.bInvertSecond,
          "a knockdown: two frames, the second flipped");
    Check(Near(Parry.Impact.Seconds, 2.f * Frame) && Parry.Impact.bInvertFirst && !Parry.Impact.bInvertSecond,
          "a parry: two frames, the first flipped");
    Check(Down.SpeedSeconds > Heavy.SpeedSeconds, "a knockdown's speed lines outlast a heavy's");

    // The heavy's one frame is drawn inside its own freeze: the frame the
    // player sees stand still IS the ink frame.
    const SaudFeel::FBlowFeel HF = SaudFeel::ForBlow(true, false, false, false, false, true);
    Check(Heavy.Impact.Seconds <= HF.HitStop, "the heavy's impact frame fits inside its hitstop");
    // A knockdown with a knockdown's (heavy) hitstop overlaps its first frame.
    const SaudFeel::FBlowFeel DF = SaudFeel::ForBlow(true, false, false, true, false, true);
    Check(Frame <= DF.HitStop, "a knockdown's first impact frame is inside the freeze");

    // The tone: since 2026-10-03 (the System) a heavy blow's and a
    // knockdown's cerise (cyan until the palette of 2026-11-19), blood
    // before; a parry's bone. M_Anime_Frame reads
    // the number: 3 is the System's (anime_look.py checks the other side).
    Check(Heavy.Impact.Tone == ETone::System && Down.Impact.Tone == ETone::System
              && static_cast<int>(ETone::System) == 3,
          "a heavy hit and a knockdown are cut in the System's cerise");
    Check(Parry.Impact.Tone == ETone::Bone, "a parry is cut in bone");
    // The mark: only where a blow lands heavy.
    Check(Heavy.MarkLife > 0.f && Down.MarkLife > 0.f && Light.MarkLife == 0.f && Block.MarkLife == 0.f
              && Parry.MarkLife == 0.f,
          "the mark is only on heavy clean hits and knockdowns");
    // ...standing for the whole of the heavy freeze, the star gone before
    // the drops. (1/24 s is 0.042, under the freeze's 0.075.)
    Check(MarkHold >= SaudFeel::HitStopHeavy - 1e-6f, "the mark stands for the whole heavy freeze");
    Check(MarkHold < MarkSpark && MarkSpark < MarkSeconds, "the star goes before the drops");
    // The wound: only on the player, only when hit heavy or knocked down.
    const bool bWounds = ForBlow(true, false, false, false, true).WoundAmp > 0.f
                      && ForBlow(false, false, false, true, true).WoundAmp > 0.f;
    const bool bSpares = Heavy.WoundAmp == 0.f && Down.WoundAmp == 0.f
                      && ForBlow(false, false, false, false, true).WoundAmp == 0.f
                      && ForBlow(true, true, false, false, true).WoundAmp == 0.f
                      && ForBlow(false, false, true, false, true).WoundAmp == 0.f;
    Check(bWounds && bSpares, "the wound only when the player is hit heavy or knocked down");
}

static void State()
{
    std::printf("STATE\n");
    FState S;
    Check(S.ImpactValue() == 0.f && S.SpeedValue() == 0.f, "nothing at rest");

    S.Add(ForBlow(false, false, false, true));          // knockdown
    Check(S.ImpactValue() == 1.f && S.InvertValue() == 0.f, "knockdown: first frame straight");
    S.Tick(1.1f * Frame);
    Check(S.ImpactValue() == 1.f && S.InvertValue() == 1.f, "knockdown: second frame flipped");
    S.Tick(1.0f * Frame);
    Check(S.ImpactValue() == 0.f && S.InvertValue() == 0.f, "and then gone: a cut, not a fade");

    // Speed lines: full, then thinning, then gone, monotonically.
    FState V;
    V.Add(ForBlow(true, false, false, false));
    float Prev = 2.f, At80 = 1.f;
    bool Mono = true, Held = true;
    const float Total = V.SpeedTotal;
    for (int i = 0; i < 100; ++i)
    {
        const float T = V.SpeedElapsed / Total;
        const float Now = V.SpeedValue();
        if (Now > Prev + 1e-6f) Mono = false;
        if (T <= SpeedHold - 0.01f && !Near(Now, 1.f)) Held = false;
        if (i == 64) At80 = Now;                          // 80 % of their life
        Prev = Now;
        V.Tick(Total / 80.f);
    }
    Check(Mono, "the speed lines only ever thin");
    Check(Held, "they are full for the first share of their life");
    Check(At80 < 0.9f, "and thin before they go, not cut off");
    Check(V.SpeedValue() == 0.f, "and gone at the end");

    // Peaks: a light blow never cuts a running impact short; a new big one
    // restarts it.
    FState P;
    P.Add(ForBlow(false, false, false, true));
    P.Tick(0.5f * Frame);
    P.Add(ForBlow(false, false, false, false));          // light: nothing
    Check(P.ImpactValue() == 1.f && Near(P.ImpactElapsed, 0.5f * Frame), "a light blow leaves the impact alone");
    P.Add(ForBlow(true, false, true, false));            // parry, longer than what is left
    Check(Near(P.ImpactElapsed, 0.f) && P.Impact.bInvertFirst, "a parry replaces it from its start");
    FState Q;
    Q.Add(ForBlow(false, false, false, true));           // 2 frames
    Q.Add(ForBlow(true, false, false, false));           // 1 frame, shorter than the 2 left
    Check(Near(Q.Impact.Seconds, 2.f * Frame), "a shorter impact never replaces a longer one running");

    // On twos.
    FState T;
    int Changes = 0;
    float Last = T.Seed();
    for (int i = 0; i < 240; ++i)
    {
        T.Tick(1.f / 240.f);                             // one second at 240 Hz
        if (T.Seed() != Last) { ++Changes; Last = T.Seed(); }
    }
    Check(Changes >= 11 && Changes <= 12, "the seed changes 12 times a second: on twos");
    // The same at 30 Hz: it is real time, not frames rendered.
    FState T30;
    int C30 = 0;
    float L30 = T30.Seed();
    for (int i = 0; i < 30; ++i)
    {
        T30.Tick(1.f / 30.f);
        if (T30.Seed() != L30) { ++C30; L30 = T30.Seed(); }
    }
    Check(C30 >= 11 && C30 <= 12, "...whatever the frame rate");

    Check(std::strcmp(Param::Impact, "Impact") == 0 && std::strcmp(Param::SpeedSeed, "SpeedSeed") == 0,
          "parameter names (anime_look.py checks the other side)");
    // The brush and the grain boil on the same seed (2026-09-28): the name
    // M_Anime_Post and M_Anime_Frame read it by.
    Check(std::strcmp(Param::Boil, "Boil") == 0, "the boil is written as Boil (anime_look.py checks the other side)");

    // 2026-09-28. A burning punch: OnBurn arrives after OnBlow in the same
    // call, so the frame this blow started is on its first tick, and goes
    // ember; one already running is left alone, and so is a parry's bone.
    FState B;
    B.Add(ForBlow(true, false, false, false));
    B.MarkBurning();
    const bool bEmber = B.Impact.Tone == ETone::Ember && B.ToneValue() == 1.f;
    FState B2;
    B2.Add(ForBlow(false, false, false, true));
    B2.Tick(0.5f * Frame);
    B2.MarkBurning();
    FState B3;
    B3.Add(ForBlow(false, false, true, false));
    B3.MarkBurning();
    Check(bEmber && B2.Impact.Tone == ETone::System && B3.Impact.Tone == ETone::Bone && B3.ToneValue() == 2.f,
          "a burning punch's own frame goes ember, and nothing else does");
    FState Idle;
    Idle.MarkBurning();
    Check(Idle.ToneValue() == 0.f && Idle.Impact.Tone == ETone::Blood, "no impact, no tone");

    // The mark: none at rest, from 0 when a heavy blow lands, in real time,
    // gone at 6/24 s (written here, not read from the header); a new one
    // restarts it with a new seed.
    FState M;
    const bool bNone = M.MarkAge() < 0.f;
    M.Add(ForBlow(true, false, false, false));
    const bool bStarts = M.MarkAge() == 0.f;
    const float Seed1 = M.MarkSeed();
    for (int i = 0; i < 3; ++i) M.Tick(1.f / 24.f);
    const bool bRuns = Near(M.MarkAge(), 3.f / 24.f, 1e-5f);
    M.Tick(2.99f / 24.f);
    const bool bLasts = M.MarkAge() > 0.f;
    M.Tick(0.02f / 24.f);
    const bool bGone = M.MarkAge() < 0.f;
    Check(bNone && bStarts && bRuns && bLasts && bGone, "the mark runs in real time and is gone at 6/24 s");
    M.Add(ForBlow(false, false, false, false));          // light: no mark
    const bool bLightNone = M.MarkAge() < 0.f;
    M.Add(ForBlow(false, false, false, true));
    Check(bLightNone && M.MarkAge() == 0.f && M.MarkSeed() != Seed1, "a new mark restarts it, with a new seed");

    // The wound: held for one film frame, then only ever falling, straight,
    // to nothing at 0.30 s.
    FState W;
    W.Add(ForBlow(true, false, false, false, true));
    bool Hold = true, Falls = true, Straight = true;
    float PrevW = 2.f;
    for (int i = 0; i <= 84; ++i)                         // 0.35 s at 240 Hz
    {
        const float Tw = static_cast<float>(i) / 240.f;
        const float Now = W.WoundValue();
        if (Tw < Frame - 1e-4f && !Near(Now, 1.f)) Hold = false;
        if (Now > PrevW + 1e-6f) Falls = false;
        if (i == 36 && !Near(Now, 1.f - (0.15f - Frame) / (0.30f - Frame), 0.02f)) Straight = false;   // 0.15 s
        PrevW = Now;
        W.Tick(1.f / 240.f);
    }
    Check(Hold && Falls && Straight && W.WoundValue() == 0.f,
          "the wound is held one frame, then falls straight to nothing at 0.30 s");
    FState W2;
    W2.Add(ForBlow(true, false, false, false, true));
    for (int i = 0; i < 36; ++i) W2.Tick(1.f / 240.f);
    const float Running = W2.WoundValue();
    W2.Add(ForBlow(false, false, false, false, true));   // light, on the player
    W2.Add(ForBlow(true, false, false, false, false));   // heavy, on someone else
    const bool bKept = Near(W2.WoundValue(), Running);
    W2.Add(ForBlow(false, false, false, true, true));    // knocked down: a new wound
    Check(bKept && W2.WoundValue() == 1.f, "a lighter blow never cuts a running wound short");

    Check(std::strcmp(Param::ImpactTone, "ImpactTone") == 0 && std::strcmp(Param::Wound, "Wound") == 0
              && std::strcmp(Param::MarkAge, "MarkAge") == 0 && std::strcmp(Param::MarkSeed, "MarkSeed") == 0,
          "the tone, wound and mark parameter names (anime_look.py checks the other side)");
}

/** Saud's power-up (2026-10-03): the aura's level from his rage and the
    finisher, easing up in RiseSeconds and down in FallSeconds, never past
    what it is asked for; the stencil and the eyes' offsets the look and
    the subsystem share. (0.25 s and 0.60 s written here.) */
static void PowerUp()
{
    std::printf("POWER\n");
    using namespace SaudAnime::Power;
    Check(Target(false, false) == 0.f && Near(Target(true, false), 0.55f) && Target(true, true) == 1.f
              && Target(false, true) == 1.f,
          "no aura without full rage; full rage burns at 0.55, the finisher at full");
    FPower P;
    bool Climbs = true, Capped = true;
    float Prev = 0.f;
    for (int i = 0; i < 60; ++i)                          // 0.25 s at 240 Hz
    {
        P.Tick(1.f, 1.f / 240.f);
        Climbs = Climbs && P.Level > Prev;
        Capped = Capped && P.Level <= 1.f + 1e-6f;
        Prev = P.Level;
    }
    const bool bUpIn = Near(P.Level, 1.f, 1e-4f);
    FPower O;                                             // one long frame: it stops at what it is asked
    O.Tick(Ready, 0.2f);
    Capped = Capped && Near(O.Level, Ready, 1e-6f);
    P.Tick(Ready, 0.1f);
    const bool bHolds = P.Level < 1.f && P.Level > Ready;
    for (int i = 0; i < 240; ++i) P.Tick(Ready, 1.f / 240.f);
    const bool bSettles = Near(P.Level, Ready, 1e-5f);
    Check(Climbs && Capped && bUpIn && bHolds && bSettles,
          "the aura rises to what it is asked in 0.25 s and falls back slowly, never past it");
    FPower Q;
    Q.Level = 1.f;
    bool Falls = true;
    for (int i = 0; i < 144; ++i)                         // 0.60 s at 240 Hz
    {
        const float Was = Q.Level;
        Q.Tick(0.f, 1.f / 240.f);
        Falls = Falls && Q.Level < Was;
    }
    Check(Falls && Q.Level < 1e-4f && Q.Level >= 0.f, "...and goes out over 0.60 s");
    FPower C;
    C.Tick(0.f, 0.5f);
    C.Tick(0.f, 0.25f);
    Check(Near(C.Clock, 0.75f) && C.Level == 0.f, "its clock runs in real time whether it burns or not");
    Check(SaudStencil == 1 && EyeApartCm > 5.f && EyeApartCm < 8.f && EyeForwardCm > 6.f && EyeForwardCm < 12.f,
          "the stencil the look reads, and his eyes a face's width apart in front of the head joint");
    // his eyes' light by the way his face is turned: all of it to a camera in
    // front, none to one behind, the head's own turn away smooth
    bool bFades = EyesSeen(1.f) == 1.f && EyesSeen(0.35f) == 1.f && EyesSeen(-0.05f) == 0.f && EyesSeen(-1.f) == 0.f;
    float Seen = 1.f;
    for (int Deg = 0; Deg <= 180; ++Deg)
    {
        const float Now = EyesSeen(std::cos(static_cast<float>(Deg) * 3.14159265f / 180.f));
        bFades = bFades && Now <= Seen + 1e-6f && Seen - Now < 0.08f;
        Seen = Now;
    }
    Check(bFades, "his eyes' light goes out smoothly as he turns his face away, and none shows through the back of his head");
    Check(std::strcmp(SaudAnime::Param::Aura, "Aura") == 0 && std::strcmp(SaudAnime::Param::AuraTime, "AuraTime") == 0
              && std::strcmp(SaudAnime::Param::EyeScale, "EyeScale") == 0
              && std::strcmp(SaudAnime::Param::SystemColour, "SystemColour") == 0,
          "the power-up's parameter names (anime_look.py checks the other side)");
}

/** The System's events in the picture (2026-10-07): each its own slot, from
    0 when it happens, in real time, gone at its own length (written here,
    not read from the header: a level's pillar 1.2 s, a skill's ring 0.50 s
    and its rim 0.60, a rank's ring 0.90, a quest's edge 0.80, a gate's flash
    0.45), a second of one kind restarting it and leaving the others alone;
    HAWK FIST's skill marked; the names the materials read. */
static void SystemEvents()
{
    std::printf("SYSTEM\n");
    using namespace SaudAnime::SystemFx;
    using SaudAnime::ESystemFx;
    const ESystemFx All[] = {ESystemFx::LevelUp, ESystemFx::SkillAcquired, ESystemFx::RankUp,
                             ESystemFx::QuestComplete, ESystemFx::GateOpened};
    const float Want[] = {1.20f, 0.60f, 0.90f, 0.80f, 0.45f};
    FEvents Rest;
    bool bNone = true;
    for (ESystemFx Fx : All) bNone = bNone && Rest.AgeOf(Fx) < 0.f;
    Rest.Add(ESystemFx::None);
    for (ESystemFx Fx : All) bNone = bNone && Rest.AgeOf(Fx) < 0.f;
    Check(bNone && !Rest.AnyOnSaud(), "nothing shows at rest, and None shows nothing");

    bool bLengths = true, bRuns = true;
    for (int k = 0; k < 5; ++k)
    {
        FEvents S;
        S.Add(All[k]);
        const bool bStart = S.AgeOf(All[k]) == 0.f;
        float T = 0.f;
        bool bAlive = true;
        for (int i = 0; i < 360; ++i)                         // 1.5 s at 240 Hz
        {
            S.Tick(1.f / 240.f);
            T += 1.f / 240.f;
            const float A = S.AgeOf(All[k]);
            if (A >= 0.f && !Near(A, T, 1e-4f)) bRuns = false;
            if (A < 0.f && bAlive)
            {
                bAlive = false;
                if (!Near(T, Want[k], 1.5f / 240.f)) bLengths = false;
            }
        }
        bLengths = bLengths && bStart && !bAlive;
    }
    Check(bRuns, "each System effect's age runs in real seconds");
    Check(bLengths, "each lasts its own length: the pillar 1.2 s, the skill 0.6, the rank 0.9, the quest 0.8, the flash 0.45");
    Check(BurstSeconds < RimSeconds + 1e-6f && RankSeconds > BurstSeconds && Near(SecondsOf(ESystemFx::SkillAcquired), 0.60f),
          "a skill's slot lasts its rim, and a rank's ring is slower than a skill's");

    FEvents Both;
    Both.Add(ESystemFx::LevelUp);
    for (int i = 0; i < 48; ++i) Both.Tick(1.f / 240.f);      // 0.2 s
    Both.Add(ESystemFx::QuestComplete);
    const bool bKept = Near(Both.AgeOf(ESystemFx::LevelUp), 0.2f, 1e-4f) && Both.AgeOf(ESystemFx::QuestComplete) == 0.f;
    Both.Add(ESystemFx::LevelUp);
    Check(bKept && Both.AgeOf(ESystemFx::LevelUp) == 0.f && Both.AgeOf(ESystemFx::QuestComplete) == 0.f,
          "each event its own slot; a second of one kind restarts it");

    FEvents H;
    H.Add(ESystemFx::SkillAcquired, true);
    const bool bHawk = H.HawkValue() == 1.f;
    H.Add(ESystemFx::LevelUp);
    const bool bOnlySkill = H.HawkValue() == 1.f;
    H.Add(ESystemFx::SkillAcquired);
    Check(bHawk && bOnlySkill && H.HawkValue() == 0.f, "HAWK FIST's skill is marked, and the next skill is not");

    Check(OnSaud(ESystemFx::LevelUp) && OnSaud(ESystemFx::SkillAcquired) && OnSaud(ESystemFx::RankUp)
              && !OnSaud(ESystemFx::QuestComplete) && !OnSaud(ESystemFx::GateOpened),
          "a level, a skill and a rank are drawn about Saud; a quest round the screen, a gate at the gate");
    FEvents On;
    On.Add(ESystemFx::QuestComplete);
    On.Add(ESystemFx::GateOpened);
    const bool bOff = !On.AnyOnSaud();
    On.Add(ESystemFx::RankUp);
    Check(bOff && On.AnyOnSaud(), "he is projected only while something is drawn about him");

    Check(std::strcmp(SaudAnime::Param::SysPillarAge, "SysPillarAge") == 0
              && std::strcmp(SaudAnime::Param::SysBurstHawk, "SysBurstHawk") == 0
              && std::strcmp(SaudAnime::Param::SysFlashScale, "SysFlashScale") == 0
              && std::strcmp(SaudAnime::Param::TrailX[5], "TrailX5") == 0
              && std::strcmp(SaudAnime::Param::TrailY[0], "TrailY0") == 0
              && std::strcmp(SaudAnime::Param::TrailBurn, "TrailBurn") == 0,
          "the System's parameter names (anime_look.py checks the other side)");
}

/** The System's energy on his strikes (2026-10-07): Saud's heavy blows only,
    never a parried one or an enemy's; the trail is the last 0.12 s of the
    striking limb's path at even times, the contact first, shown for 0.36 s
    in real time. (0.36 s written here: the look holds it whole past the
    mark's star and then draws it back.) */
static void Trail()
{
    std::printf("TRAIL\n");
    using namespace SaudAnime::SystemFx;
    Check(TrailFor(true, true, false) && !TrailFor(false, true, false) && !TrailFor(true, false, false)
              && !TrailFor(true, true, true),
          "the trail is on Saud's own heavy blows, never a light, a parried or an enemy's");
    Check(TrailFor(true, false, false, true) && TrailFor(true, true, false, true) && !TrailFor(false, false, false, true)
              && !TrailFor(true, false, true, true),
          "...and on every burning punch of his that was not parried, a light one's too");
    FTrail R;
    R.Push(FVector(0.0, 0.0, 150.0), 0.f);
    const bool bOne = !R.Capture() && R.Age < 0.f;
    R.Push(FVector(0.0, 0.0, 150.0), 0.05f);
    R.Push(FVector(0.2, 0.0, 150.0), 0.10f);
    Check(bOne && !R.Capture() && R.Age < 0.f, "one sample, or a limb that has not moved, is no path: no trail");
    // the fist travels 60 cm forward over 0.20 s at 60 Hz, faster as it goes
    FTrail S;
    for (int i = 0; i <= 12; ++i)
    {
        const float T = static_cast<float>(i) / 60.f;
        const double K = static_cast<double>(T / 0.2f);
        S.Push(FVector(60.0 * K * K, 0.0, 150.0), T);
    }
    const bool bTook = S.Capture();
    bool Ordered = true, Even = true;
    for (int i = 0; i + 1 < TrailPoints; ++i)
    {
        Ordered = Ordered && S.Points[i].X > S.Points[i + 1].X;
        const double Ti = 0.2 - 0.12 * i / (TrailPoints - 1.0);
        Even = Even && std::fabs(S.Points[i].X - 60.0 * (Ti / 0.2) * (Ti / 0.2)) < 0.8;
    }
    const double T5 = 0.2 - 0.12;
    Check(bTook && Near(static_cast<float>(S.Points[0].X), 60.f, 1e-3f) && Ordered
              && std::fabs(S.Points[TrailPoints - 1].X - 60.0 * (T5 / 0.2) * (T5 / 0.2)) < 0.8 && Even,
          "the trail is the last 0.12 s of the limb's path at even times, the contact first");
    bool Runs = true;
    float T = 0.f;
    while (S.Age >= 0.f && T < 1.f)
    {
        Runs = Runs && Near(S.Age, T, 1e-4f);
        S.Tick(1.f / 240.f);
        T += 1.f / 240.f;
    }
    Check(Runs && Near(T, 0.36f, 1.5f / 240.f), "it shows for 0.36 s in real time");
    {
        FTrail G;
        auto Swing = [&G](bool bBurning)
        {
            G.Forget();
            for (int i = 0; i <= 6; ++i) G.Push(FVector(8.0 * i, 0.0, 150.0), static_cast<float>(i) / 60.f);
            return G.Capture(bBurning);
        };
        const bool bCold = Swing(false) && !G.bFire;
        const bool bHot = Swing(true) && G.bFire;
        const bool bColdAgain = Swing(false) && !G.bFire;
        Check(bCold && bHot && bColdAgain, "a burning punch's trail is of fire, and the next cold one's is not");
    }
    FTrail F;
    F.Push(FVector(0.0, 0.0, 0.0), 0.f);
    F.Push(FVector(10.0, 0.0, 0.0), 0.05f);
    F.Forget();
    F.Push(FVector(50.0, 0.0, 0.0), 0.06f);
    Check(!F.Capture(), "a swing over forgets its path: the next one starts its own");
}

using namespace SaudHud;

// ------------------------------------------------------------ HUD helpers
static const float Shapes[][2] = {{1920, 1080}, {1280, 720}, {3840, 2160}, {2560, 1080},
                                  {3440, 1440}, {1600, 1200}, {1680, 1050}};
static FDrawList List;

// Title-safe is the broadcast standard, 90 % of each dimension -- written
// here rather than read from the header, so a header that forgot it fails.
static bool InSafe(const FPage& P, float X, float Y)
{
    const float E = 0.5f, MX = 0.05f * P.ScreenW, MY = 0.05f * P.ScreenH;
    return X >= MX - E && Y >= MY - E && X <= P.ScreenW - MX + E && Y <= P.ScreenH - MY + E;
}
static float Cross(const FPoint& A, const FPoint& B, const FPoint& C)
{
    return (B.X - A.X) * (C.Y - A.Y) - (B.Y - A.Y) * (C.X - A.X);
}
/** WCAG 2.1 contrast of two linear colours. */
static float Contrast(const FRgba& A, const FRgba& B)
{
    const float La = 0.2126f * A.R + 0.7152f * A.G + 0.0722f * A.B;
    const float Lb = 0.2126f * B.R + 0.7152f * B.G + 0.0722f * B.B;
    return (std::fmax(La, Lb) + 0.05f) / (std::fmin(La, Lb) + 0.05f);
}
struct FBox { float X0 = 1e9f, Y0 = 1e9f, X1 = -1e9f, Y1 = -1e9f; bool Any = false; };
static void Add(FBox& B, const FPoint& P)
{
    B.X0 = std::fmin(B.X0, P.X); B.Y0 = std::fmin(B.Y0, P.Y);
    B.X1 = std::fmax(B.X1, P.X); B.Y1 = std::fmax(B.Y1, P.Y); B.Any = true;
}
static bool Overlap(const FBox& A, const FBox& B)
{
    return A.Any && B.Any && A.X0 < B.X1 && B.X0 < A.X1 && A.Y0 < B.Y1 && B.Y0 < A.Y1;
}
static FBox GroupBox(EHudGroup G)
{
    FBox B;
    for (int t = 0; t < List.NumTris; ++t)
        if (List.Tris[t].Group == G)
            for (const FHudVert& V : List.Tris[t].V) Add(B, V.P);
    return B;
}
static FBox PartBox(EHudPart Pt)
{
    FBox B;
    for (int t = 0; t < List.NumTris; ++t)
        if (List.Tris[t].Part == Pt)
            for (const FHudVert& V : List.Tris[t].V) Add(B, V.P);
    return B;
}
static int CountPart(EHudPart Pt)
{
    int N = 0;
    for (int t = 0; t < List.NumTris; ++t) N += List.Tris[t].Part == Pt;
    return N;
}
static const FHudText* FindText(EHudText Slot, EHudGroup G = EHudGroup::Street, bool AnyGroup = true)
{
    for (int t = 0; t < List.NumTexts; ++t)
        if (List.Texts[t].Slot == Slot && (AnyGroup || List.Texts[t].Group == G)) return &List.Texts[t];
    return nullptr;
}
/** The worst case the HUD can be in: everything up, low health (danger),
    full rage pulsing, a long count at its punch, an enraged boss. */
static FHudState Worst(int Combo = 99, float Clock = 0.f)
{
    FHudState S;
    S.Health = 0.25f; S.Ghost = 0.5f; S.Stamina = 0.6f; S.Rage = 1.f; S.bRageReady = true;
    S.Combo = Combo; S.SinceCombo = 0.f;
    S.bBoss = true; S.BossHealth = 0.5f; S.BossGhost = 0.7f; S.bBossEnraged = true; S.BossSince = 1.f;
    S.Clock = Clock;
    return S;
}
/** Composited alpha, sampled every Step screen px: what share of the
    screen the HUD darkens, alpha-weighted (1 - the product of (1 - alpha)
    over every triangle a sample is in) -- of its backing shapes, and of
    everything it draws. */
static bool Backing(EHudPart Pt)
{
    return Pt == EHudPart::Panel || Pt == EHudPart::Head || Pt == EHudPart::Glow;
}
static void Coverage(const FPage& P, int Step, float& OutBacking, float& OutAll)
{
    double SumB = 0.0, SumA = 0.0;
    int N = 0;
    for (float Y = 0.5f * static_cast<float>(Step); Y < P.ScreenH; Y += static_cast<float>(Step))
        for (float X = 0.5f * static_cast<float>(Step); X < P.ScreenW; X += static_cast<float>(Step))
        {
            ++N;
            float ClearB = 1.f, ClearA = 1.f;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                const FPoint& A = T.V[0].P; const FPoint& B = T.V[1].P; const FPoint& C = T.V[2].P;
                if (X < std::fmin(A.X, std::fmin(B.X, C.X)) || X > std::fmax(A.X, std::fmax(B.X, C.X))
                    || Y < std::fmin(A.Y, std::fmin(B.Y, C.Y)) || Y > std::fmax(A.Y, std::fmax(B.Y, C.Y)))
                    continue;
                const FPoint Pt = {X, Y};
                const float D = Cross(A, B, C);
                const float L0 = Cross(B, C, Pt) / D, L1 = Cross(C, A, Pt) / D, L2 = 1.f - L0 - L1;
                if (L0 < 0.f || L1 < 0.f || L2 < 0.f) continue;
                const float Alpha = L0 * T.V[0].C.A + L1 * T.V[1].C.A + L2 * T.V[2].C.A;
                ClearA *= 1.f - Alpha;
                if (Backing(T.Part)) ClearB *= 1.f - Alpha;
            }
            SumB += 1.0 - ClearB;
            SumA += 1.0 - ClearA;
        }
    OutBacking = static_cast<float>(SumB / N);
    OutAll = static_cast<float>(SumA / N);
}
static bool SameRgbLoose(const FRgba& A, const FRgba& B)
{
    return std::fabs(A.R - B.R) < 1e-4f && std::fabs(A.G - B.G) < 1e-4f && std::fabs(A.B - B.B) < 1e-4f;
}

static void Hud()
{
    std::printf("HUD  (what Build draws)\n");
    bool AllIn = true, TextIn = true, Apart = true, Clear = true, Legible = true, Stroked = true, Wound = true;
    bool Edged = true, NoNaN = true;
    int Worst99 = 0;
    for (const auto& Sh : Shapes)
    {
        const FPage P = FPage::For(Sh[0], Sh[1]);
        // every count the splat can carry, at its punch, with the drips at
        // every point of their cycle: nothing any of them draws leaves
        // title-safe (the street bars follow the men, as before)
        for (int Combo = 2; Combo <= 99; ++Combo)
        {
            Build(P, Worst(Combo, 0.05f * static_cast<float>(Combo % 28)), List);
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                for (const FHudVert& V : T.V)
                {
                    if (!(V.P.X == V.P.X) || !(V.P.Y == V.P.Y)) NoNaN = false;
                    if (T.Group != EHudGroup::Street && !InSafe(P, V.P.X, V.P.Y)) AllIn = false;
                }
                // inverted or degenerate (screen winding: every shape is
                // wound the same way round)
                if (!(Cross(T.V[0].P, T.V[1].P, T.V[2].P) > 1e-3f)) Wound = false;
            }
            for (int t = 0; t < List.NumTexts; ++t)
            {
                const FHudText& X = List.Texts[t];
                TextIn = TextIn && InSafe(P, X.At.X, X.At.Y) && InSafe(P, X.At.X, X.At.Y + X.Height);
                // on its own backing: its anchor inside its group's shapes
                const FBox B = GroupBox(X.Group);
                TextIn = TextIn && X.At.X >= B.X0 && X.At.X <= B.X1 && X.At.Y >= B.Y0 && X.At.Y + X.Height <= B.Y1 + 0.5f;
                Legible = Legible && X.Height >= MinTextShare * P.ScreenH - 0.01f;
                // every letter edged in the HUD's plum; a heading (cerise, or danger's
                // vermilion) at least 4.5:1 against it, the rest 7:1
                Stroked = Stroked && X.Stroke >= 2.f * P.ScreenH / 720.f - 0.01f
                                  && Contrast(X.Colour, Colour::Panel) >= (X.Slot == EHudText::Title ? 4.5f : 7.f);
            }
            // the three groups apart, and nothing in the fight (the middle
            // 40 % across, 60 % down)
            const FBox Pl = GroupBox(EHudGroup::Player), Co = GroupBox(EHudGroup::Combo), Bo = GroupBox(EHudGroup::Boss);
            Apart = Apart && Pl.Any && Co.Any && Bo.Any && !Overlap(Pl, Co) && !Overlap(Pl, Bo) && !Overlap(Co, Bo);
            FBox Fight;
            Fight.X0 = 0.30f * P.ScreenW; Fight.X1 = 0.70f * P.ScreenW;
            Fight.Y0 = 0.20f * P.ScreenH; Fight.Y1 = 0.80f * P.ScreenH; Fight.Any = true;
            for (int t = 0; t < List.NumTris; ++t)
            {
                if (List.Tris[t].Group == EHudGroup::Street) continue;
                FBox T;
                for (const FHudVert& V : List.Tris[t].V) Add(T, V.P);
                if (Overlap(T, Fight)) Clear = false;
            }
            if (Combo == 99) Worst99 = List.NumTris;
        }
        // a count at rest draws smaller than at its punch: legible there too
        FHudState Rest = Worst(99);
        Rest.SinceCombo = 10.f;
        Build(P, Rest, List);
        for (int t = 0; t < List.NumTexts; ++t) Legible = Legible && List.Texts[t].Height >= MinTextShare * P.ScreenH - 0.01f;

        // every window: a solid edge at least 2 screen px at 720 lines, and
        // a glow fading out from it to nothing
        for (EHudGroup G : {EHudGroup::Player, EHudGroup::Combo, EHudGroup::Boss})
        {
            int Edges = 0, Glows = 0;
            bool Fades = true;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                if (T.Group != G) continue;
                if (T.Part == EHudPart::Edge)
                {
                    ++Edges;
                    for (const FHudVert& V : T.V) Edged = Edged && V.C.A >= 0.999f;
                }
                if (T.Part == EHudPart::Glow)
                {
                    ++Glows;
                    float Lo = 1.f, Hi = 0.f;
                    for (const FHudVert& V : T.V) { Lo = std::fmin(Lo, V.C.A); Hi = std::fmax(Hi, V.C.A); }
                    Fades = Fades && Lo <= 1e-4f && Hi > 0.05f;
                }
            }
            Edged = Edged && Edges >= 12 && Glows >= 12 && Fades;
        }
        Edged = Edged && EdgePx * P.ScreenH / PageH >= 1.33f * P.ScreenH / 1080.f - 0.01f;
    }
    Check(NoNaN, "the HUD's shapes are numbers");
    Check(AllIn, "every vertex the HUD draws is inside the title-safe area, at every screen shape");
    Check(TextIn, "every text is inside title-safe, on its own backing");
    Check(Apart, "the player's corner, the combo and the boss's banner never overlap");
    Check(Clear, "nothing is drawn in the fight (the middle 40 % across, 60 % down)");
    Check(Legible, "no text the player reads is under 1/36 of the screen");
    Check(Stroked, "every text has an plum edge of 2 screen px at 720 lines, 7:1 against its fill");
    Check(Wound, "no triangle is inverted or degenerate");
    Check(Edged, "every window has a solid edge and a glow fading out from it to nothing");

    // the cream corner marks: two at each window's uncut corners, standing
    // outside its panel
    {
        const FPage P = FPage::For(1920, 1080);
        Build(P, Worst(99, 0.5f), List);
        const FBox Br = PartBox(EHudPart::Bracket), Pn = PartBox(EHudPart::Panel);
        Check(CountPart(EHudPart::Bracket) == 3 * 8 && Br.Any && Pn.Any
              && Br.X0 < Pn.X0 && Br.X1 > Pn.X1 && Br.Y0 < Pn.Y0 && Br.Y1 > Pn.Y1,
              "every window carries its corner marks, outside its panel");
    }

    // how much of the screen it takes: the washes, the band and the splat,
    // alpha-weighted, at most 10.5 % of a 1080p screen (the dark fantasy's
    // plates and seal were 8.8 %)
    {
        const FPage P = FPage::For(1920, 1080);
        Build(P, Worst(99, 0.5f), List);
        float Back = 0.f, All = 0.f;
        Coverage(P, 3, Back, All);
        std::printf("  coverage at 1080p, alpha-weighted: %.1f %% the backing, %.1f %% everything\n",
                    100.f * Back, 100.f * All);
        Check(Back <= 0.105f, "the HUD's backing takes at most 10.5 % of the screen");
    }

    // every bar reads against its trough (WCAG 2.1 1.4.11, 3:1), each in its
    // own colour (health: Health, stamina: Ash, rage: Gold), and the trail
    // against the health it drains to. (Until the palette of 2026-11-19 they
    // were Danger, System and Shadow, and Colour::Ash and Gold drew nothing.)
    const float CHealth = Contrast(Colour::Health, Colour::Trough), CStam = Contrast(Colour::Ash, Colour::Trough);
    const float CRage = Contrast(Colour::Gold, Colour::Trough), CTrail = Contrast(Colour::Ice, Colour::Health);
    std::printf("  contrast: health %.2f, stamina %.2f, rage %.2f against the trough; the trail %.2f against the health\n",
                CHealth, CStam, CRage, CTrail);
    Check(CHealth >= 3.f && CStam >= 3.f && CRage >= 3.f && CTrail >= 3.f,
          "every bar is 3:1 against its trough, and the trail against the health");

    // capacity: the worst case, twelve street bars on top, fits with room
    {
        const FPage P = FPage::For(3840, 2160);
        FHudState S = Worst(99, 0.5f);
        S.NumStreet = MaxStreetBars;
        for (int i = 0; i < MaxStreetBars; ++i) S.Street[i] = {400.f + 250.f * static_cast<float>(i), 900.f, 0.4f, 0.8f};
        Build(P, S, List);
        std::printf("  worst case: %d triangles (%d without the street bars), capacity %d\n",
                    List.NumTris, Worst99, MaxTris);
        Check(!List.bOverflow && List.NumTris * 4 <= MaxTris * 3, "the worst case fits the draw list with room to spare");
    }

    // the repair kits: nothing with none; with some, the cross and its count
    // inside STATUS's heading, right of the word, at every screen shape
    {
        bool None = true, Drawn = true, Inside = true, Read = true;
        const float Shapes[4][2] = {{1920, 1080}, {1280, 720}, {1024, 768}, {3440, 1440}};
        for (const auto& Sh : Shapes)
        {
            const FPage P = FPage::For(Sh[0], Sh[1]);
            const FLayout L = Lay(P);
            for (int K = 0; K <= 3; ++K)
            {
                FHudState S; S.Kits = K;
                Build(P, S, List);
                int Tris = 0, Texts = 0;
                float CrossRight = 0.f;
                for (int t = 0; t < List.NumTris; ++t)
                {
                    if (List.Tris[t].Part != EHudPart::Kit) continue;
                    ++Tris;
                    for (const FHudVert& V : List.Tris[t].V)
                    {
                        CrossRight = std::fmax(CrossRight, V.P.X);
                        if (V.P.X < L.PlayerTitle.X + 6.f * 0.7f * P.Px(TitleText) || V.P.X > L.Player.X + L.Player.W
                            || V.P.Y < L.Player.Y || V.P.Y > L.Player.Y + P.Px(HeadH)) Inside = false;
                    }
                }
                for (int t = 0; t < List.NumTexts; ++t)
                {
                    const FHudText& T = List.Texts[t];
                    if (T.Slot != EHudText::Kits) continue;
                    ++Texts;
                    Read = Read && T.Value == K && T.Height >= MinTextShare * P.ScreenH - 0.01f && T.At.X > CrossRight
                           && T.At.X + 0.7f * T.Height <= L.Player.X + L.Player.W;
                }
                if (K == 0) None = None && Tris == 0 && Texts == 0;
                else Drawn = Drawn && Tris == 6 && Texts == 1;
            }
        }
        Check(None, "no kit carried draws nothing");
        Check(Drawn && Inside && Read, "carried kits show a cross and their count inside STATUS's heading, legible");
    }

    // danger: at 30 % health or under the player's window is edged in
    // danger's vermilion, and pulses; above, in the System's cerise
    {
        const FPage P = FPage::For(1920, 1080);
        auto EdgeOf = [](EHudGroup G, FRgba& Out) {
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Group == G && List.Tris[t].Part == EHudPart::Edge) { Out = List.Tris[t].V[0].C; return true; }
            return false;
        };
        auto GlowOf = [](EHudGroup G) {
            float A = 0.f;
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Group == G && List.Tris[t].Part == EHudPart::Glow)
                    for (const FHudVert& V : List.Tris[t].V) A = std::fmax(A, V.C.A);
            return A;
        };
        bool Calm = true, Warns = true, Pulses = false;
        float Lo = 1e9f, Hi = 0.f;
        for (int k = 0; k < 40; ++k)
        {
            FHudState S = Worst(0, 0.05f * static_cast<float>(k));
            S.bBoss = false;
            FRgba E;
            S.Health = 0.31f;
            Build(P, S, List);
            Calm = Calm && EdgeOf(EHudGroup::Player, E) && SameRgbLoose(E, Colour::System);
            S.Health = 0.30f;
            Build(P, S, List);
            Warns = Warns && EdgeOf(EHudGroup::Player, E) && SameRgbLoose(E, Colour::Danger);
            const float G = GlowOf(EHudGroup::Player);
            Lo = std::fmin(Lo, G); Hi = std::fmax(Hi, G);
        }
        Pulses = Hi - Lo > 0.1f;
        Check(Calm && Warns, "at 30 % health or under the player's window is edged in danger; above, in the System's cerise");
        Check(Pulses, "...and its glow pulses");
    }

    // the boss's banner: it wipes open over 0.40 s and never closes, his
    // name and the slash cut in at 0.20 s, and the bar is clipped by it,
    // never squeezed into it: what shows of the bar is his true health
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        float Was = -1.f, At10 = 0.f, At40 = 0.f;
        bool Grows = true, Cut = true, Honest = true;
        for (int k = 0; k <= 50; ++k)
        {
            const float Tb = 0.01f * static_cast<float>(k);
            FHudState S = Worst(0, 0.f);
            S.BossSince = Tb;
            Build(P, S, List);
            FBox B;
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Group == EHudGroup::Boss && List.Tris[t].Part == EHudPart::Panel)
                    for (const FHudVert& V : List.Tris[t].V) Add(B, V.P);
            const float Wd = B.Any ? B.X1 - L.Boss.X : 0.f;
            Grows = Grows && Wd >= Was - 1e-3f;
            Was = Wd;
            if (k == 10) At10 = Wd;
            if (k == 40) At40 = Wd;
            const FHudText* Heading = FindText(EHudText::Title, EHudGroup::Boss, false);
            const bool bShown = FindText(EHudText::BossName) && Heading;
            const bool bHidden = !FindText(EHudText::BossName) && !Heading;
            // (0.20 s written here, not read from the header)
            Cut = Cut && (Tb < 0.20f - 1e-4f ? bHidden : (Tb > 0.20f + 1e-4f ? bShown : true));
            // the fill ends where his health does, or where the band has
            // opened to, whichever is first
            const float S0 = 0.f, End = L.BossBar.X + L.BossBar.W * S.BossHealth;
            const float Want = std::fmin(End, L.Boss.X + Wd - P.Px(PadPx));
            float Drawn = -1.f;
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Group == EHudGroup::Boss && List.Tris[t].Part == EHudPart::Fill)
                    for (const FHudVert& V : List.Tris[t].V) Drawn = std::fmax(Drawn, V.P.X);
            if (Drawn >= 0.f) Honest = Honest && std::fabs(Drawn - Want) <= 0.5f;
            else Honest = Honest && Want <= L.BossBar.X + S0 + 1.5f;
        }
        Check(Grows && At10 < 0.9f * L.Boss.W && At40 >= L.Boss.W - 0.5f,
              "the boss's WARNING window wipes open over 0.40 s and never closes");
        Check(Cut, "his name and its heading cut in at 0.20 s");
        Check(Honest, "the boss's bar is clipped as the window opens, never squeezed");
    }

    // A bar's quad: full width at 1, a line at 0, square like the System's.
    FPoint Q[4];
    const FRect R = {100, 50, 400, 40};
    BarQuad(R, 1.f, Q);
    Check(Near(Q[2].X, R.X + R.W) && Near(Q[1].X, Q[0].X), "a full bar reaches its end, square");
    BarQuad(R, 0.f, Q);
    Check(Near(Q[3].X, Q[0].X) && Near(Q[2].X, Q[1].X), "an empty bar is a line");
    BarQuad(R, 7.f, Q);
    Check(Near(Q[2].X, R.X + R.W), "fill is clamped");

    // The ghost: holds, then drains to the bar, never under it; heals jump.
    FGhost G;
    G.Tick(1.f, 0.016f);
    G.Tick(0.6f, 0.016f);
    Check(Near(G.Value, 1.f), "the ghost stays where the bar was...");
    for (int i = 0; i < 20; ++i) G.Tick(0.6f, 0.016f);   // 0.32 s
    Check(Near(G.Value, 1.f), "...for the beat");
    bool Never = true;
    for (int i = 0; i < 200; ++i) { G.Tick(0.6f, 0.016f); Never = Never && G.Value >= 0.6f - 1e-6f; }
    Check(Never && Near(G.Value, 0.6f), "then drains down to it and never under");
    G.Tick(0.9f, 0.016f);
    Check(Near(G.Value, 0.9f), "a heal is followed at once");
    G.Tick(0.5f, 0.016f);
    for (int i = 0; i < 10; ++i) G.Tick(0.5f, 0.016f);
    G.Tick(0.3f, 0.016f);                                // a second cut mid-beat
    Check(Near(G.Value, 0.9f) && Near(G.Hold, FGhost::HoldSeconds - 0.016f), "a new cut restarts the beat");

    // Rage blocks add up to the rage, and fill in order.
    bool Sums = true, InOrder = true;
    for (int k = 0; k <= 50; ++k)
    {
        const float Rg = static_cast<float>(k) / 50.f;
        float Sum = 0.f;
        for (int i = 0; i < RageBlocks; ++i)
        {
            Sum += RageBlock(Rg, i);
            if (i && RageBlock(Rg, i) > 0.f && RageBlock(Rg, i - 1) < 1.f) InOrder = false;
        }
        Sums = Sums && Near(Sum / RageBlocks, Rg, 1e-5f);
    }
    Check(Sums && InOrder, "the rage blocks are the rage, filled left to right");

    // The COMBO window: only from two hits, and the count between its
    // heading and HITS, at its punch too
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        FHudState S = Worst(1, 0.f);
        Build(P, S, List);
        bool Only = GroupBox(EHudGroup::Combo).Any == false;
        bool Between = true;
        for (float Since : {0.f, 0.05f, 1.f})
        {
            S = Worst(99, 0.f);
            S.SinceCombo = Since;
            Build(P, S, List);
            const FHudText* N = FindText(EHudText::Count);
            const FHudText* H = FindText(EHudText::Hits);
            Between = Between && N && H && N->At.Y >= L.Combo.Y + P.Px(HeadH) - 0.5f && N->At.Y + N->Height <= H->At.Y + 0.5f;
        }
        Check(Only && Between, "the COMBO window shows from two hits, its count between its heading and HITS");
    }
    // text is rastered at the size it is drawn: the line within half an em
    // pixel of the height asked, the em a whole number of pixels
    for (float Line : {105.f, 117.f, 136.f})
    {
        bool Fits = true, Whole = true;
        for (float H = 8.f; H < 400.f; H += 0.37f)
        {
            const float Em = FontPoints(H, Line) / 0.75f;
            Fits = Fits && FMath::Abs(Em * Line / 100.f - H) <= 0.5f * Line / 100.f + 0.01f;
            Whole = Whole && FMath::Abs(Em - static_cast<float>(static_cast<int>(Em + 0.5f))) < 0.001f;
        }
        Check(Fits, "a text's font is as tall as the text");
        Check(Whole, "a text's font is a whole number of pixels");
    }
    Check(FontPoints(0.f, 0.f) >= 0.75f, "a text of no height still has a font");
    Check(Near(ComboPunch(0.f), 1.35f) && ComboPunch(1.f) < 1.001f, "the count punches and settles");
}

static bool SameRgb(const FRgba& A, const FRgba& B)
{
    return Near(A.R, B.R, 1e-5f) && Near(A.G, B.G, 1e-5f) && Near(A.B, B.B, 1e-5f);
}

// The HUD draws the LIVE palette, the one the game fills from
// DT_LookColors.csv (2026-10-03): a colour set through PaletteSlot is the
// colour drawn, every one of the thirteen has a slot, and the defaults are
// what the palette starts as. (Since 2026-11-19 each bar has its own slot:
// health, stamina and rage are drawn in Health, Ash and Gold.)
static void Palette()
{
    static FDrawList L;
    const FPage P = FPage::For(1920, 1080);
    const char* Names[] = {"Ink", "Bone", "Blood", "Ember", "Trough", "Ash", "Gold", "System", "Panel", "Shadow", "Danger", "Ice", "Health"};
    bool bSlots = true;
    for (const char* N : Names) bSlots = bSlots && PaletteSlot(N) != nullptr;
    Check(bSlots && PaletteSlot("Pink") == nullptr, "every palette colour has a slot by its data name, and nothing else does");
    Check(PaletteSlotCount == static_cast<int>(sizeof(Names) / sizeof(Names[0])),
          "the slot table is one row a colour, and PaletteSlotCount (the game's \"of N\") is its length");
    Check(SameRgb(LivePalette().Blood, Defaults::Blood) && SameRgb(Colour::Bone, Defaults::Bone)
              && SameRgb(LivePalette().Health, Defaults::Health),
          "the palette starts as the defaults");
    const FRgba Saved = *PaletteSlot("Danger");
    const FRgba Green{0.0f, 0.4f, 0.1f, 1.f};
    *PaletteSlot("Danger") = Green;
    Build(P, Worst(99, 0.5f), L);
    bool bGreen = false, bOld = false;
    for (int t = 0; t < L.NumTris; ++t)
        for (const FHudVert& V : L.Tris[t].V)
        {
            bGreen = bGreen || SameRgb(V.C, Green);
            bOld = bOld || SameRgb(V.C, Defaults::Danger);
        }
    *PaletteSlot("Danger") = Saved;
    Check(bGreen && !bOld, "a danger set in the live palette is the danger the HUD draws");
    Check(SameRgb(Colour::Danger, Defaults::Danger), "and the palette put back is the default again");
    // each bar is drawn in its own slot, and nothing else is a bar: set Health,
    // Ash and Gold to three colours of their own and every fill of the HUD is
    // the one of the bar it is -- the player's health, his stamina, each rage
    // cell, the boss's bar and a street man's; and, with the System and Danger
    // set to two of their own, so is every frame and edge: the stamina's in Ash,
    // each rage cell's in Gold, a street man's bar's in the System, the boss's
    // window in Danger and his WARNING heading in Danger
    {
        const FRgba Gr{0.0f, 0.4f, 0.1f, 1.f}, Bl{0.1f, 0.1f, 0.9f, 1.f}, Or{0.9f, 0.5f, 0.0f, 1.f};
        const FRgba Sy{0.8f, 0.0f, 0.8f, 1.f}, Dg{0.9f, 0.9f, 0.0f, 1.f};
        FHudState Mix = Worst(99, 0.5f);
        Mix.bRageReady = false;   // a full rage pulses toward cream: its cells are not the slot's own colour then
        Mix.NumStreet = 1;
        Mix.Street[0] = {400.f, 900.f, 0.4f, 0.8f};
        FRgba* const SH = PaletteSlot("Health"); FRgba* const SA = PaletteSlot("Ash"); FRgba* const SG = PaletteSlot("Gold");
        FRgba* const SS = PaletteSlot("System"); FRgba* const SD = PaletteSlot("Danger");
        if (!SH || !SA || !SG || !SS || !SD)
        {
            Check(false, "health, stamina and rage are each drawn in their own slot: Health, Ash and Gold; the boss's bar and a street man's in Health");
            Check(false, "every frame and edge is drawn in its own slot: the stamina's Ash, a rage cell's Gold, a street man's bar's the System, the boss's window and WARNING Danger");
            return;
        }
        const FRgba WasH = *SH, WasA = *SA, WasG = *SG, WasS = *SS, WasD = *SD;
        *SH = Gr; *SA = Bl; *SG = Or; *SS = Sy; *SD = Dg;
        Build(P, Mix, L);
        const FLayout Ly = Lay(P);
        auto In = [](const FRect& R, float X, float Y) { return X >= R.X - 0.5f && X <= R.X + R.W + 0.5f && Y >= R.Y - 0.5f && Y <= R.Y + R.H + 0.5f; };
        int NHealth = 0, NStamina = 0, NRage = 0, NBoss = 0, NStreet = 0;
        int NStaminaFrame = 0, NRageFrame = 0, NStreetFrame = 0, NBossEdge = 0, NWarning = 0;
        bool bBars = true, bFrames = true;
        for (int t = 0; t < L.NumTris; ++t)
        {
            const FHudTri& T = L.Tris[t];
            const float CX = (T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f, CY = (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f;
            const FRgba* Want = nullptr;
            if (T.Part == EHudPart::Fill)
            {
                if (T.Group == EHudGroup::Street) { Want = &Gr; ++NStreet; }
                else if (T.Group == EHudGroup::Boss) { Want = &Gr; ++NBoss; }
                else if (In(Ly.Health, CX, CY)) { Want = &Gr; ++NHealth; }
                else if (In(Ly.Stamina, CX, CY)) { Want = &Bl; ++NStamina; }
                else for (int i = 0; i < RageBlocks; ++i) if (In(Ly.Rage[i], CX, CY)) { Want = &Or; ++NRage; }
                for (const FHudVert& V : T.V) bBars = bBars && Want && SameRgb(V.C, *Want);
                continue;
            }
            // the frames and edges: RGB only (a frame carries alpha 0.6 or 0.9, a window's glow fades to 0).
            // The player's health frame (the window's edge colour) and the boss's bar frame are not examined.
            if (T.Part == EHudPart::Keyline)
            {
                if (T.Group == EHudGroup::Street) { Want = &Sy; ++NStreetFrame; }
                else if (T.Group == EHudGroup::Player && In(Ly.Stamina, CX, CY)) { Want = &Bl; ++NStaminaFrame; }
                else if (T.Group == EHudGroup::Player)
                    for (int i = 0; i < RageBlocks; ++i) if (In(Ly.Rage[i], CX, CY)) { Want = &Or; ++NRageFrame; }
            }
            else if (T.Part == EHudPart::Edge && T.Group == EHudGroup::Boss) { Want = &Dg; ++NBossEdge; }
            if (Want) for (const FHudVert& V : T.V) bFrames = bFrames && SameRgb(V.C, *Want);
        }
        for (int t = 0; t < L.NumTexts; ++t)
        {
            const FHudText& X = L.Texts[t];
            if (X.Slot != EHudText::Title || X.Value != static_cast<int>(ETitle::Warning)) continue;
            ++NWarning;
            bFrames = bFrames && X.Group == EHudGroup::Boss && SameRgb(X.Colour, Dg);
        }
        *SH = WasH; *SA = WasA; *SG = WasG; *SS = WasS; *SD = WasD;
        std::printf("  fills by bar: health %d, stamina %d, rage %d, boss %d, street %d triangles\n", NHealth, NStamina, NRage, NBoss, NStreet);
        std::printf("  frames and edges: stamina %d, rage %d, street %d, boss window %d triangles, %d WARNING heading\n",
                    NStaminaFrame, NRageFrame, NStreetFrame, NBossEdge, NWarning);
        Check(bBars && NHealth > 0 && NStamina > 0 && NRage >= 2 * RageBlocks && NBoss > 0 && NStreet > 0,
              "health, stamina and rage are each drawn in their own slot: Health, Ash and Gold; the boss's bar and a street man's in Health");
        Check(bFrames && NStaminaFrame > 0 && NRageFrame >= 2 * RageBlocks && NStreetFrame > 0 && NBossEdge > 0 && NWarning == 1,
              "every frame and edge is drawn in its own slot: the stamina's Ash, a rage cell's Gold, a street man's bar's the System, the boss's window and WARNING Danger");
    }
    std::printf("  the live palette: %d slots; a danger set through it drawn, and each bar in its own\n", PaletteSlotCount);
}

// The shock (2026-12-22): what a blow throws off the contact, by its tier --
// sparks on a light hit, more on a heavy one, the full burst on a super hit
// (the finisher, a burning punch), and in the realistic look (2026-12-23) a
// few off a guard that stops it and a ring of light off a parry. The numbers
// written here are the spec's, not read back from the header.
static void ShockFx()
{
    using namespace SaudAnime;
    const FBlowLook Light = ForBlow(false, false, false, false);
    const FBlowLook Heavy = ForBlow(true, false, false, false);
    const FBlowLook Down = ForBlow(false, false, false, true);
    const FBlowLook Block = ForBlow(true, true, false, false);
    const FBlowLook Parry = ForBlow(false, false, true, false);
    const FBlowLook Super = ForBlow(true, false, false, false, false, true);
    Check(Light.ShockTier == 1 && Heavy.ShockTier == 2 && Down.ShockTier == 2 && Super.ShockTier == 3,
          "every clean blow throws a shock: light 1, heavy and knockdown 2, super 3");
    const int WantBlock = bAnimeStyle ? 0 : 4, WantParry = bAnimeStyle ? 0 : 5;
    Check(Block.ShockTier == WantBlock && Parry.ShockTier == WantParry
              && ForBlow(true, true, false, false, false, true).ShockTier == WantBlock
              && ForBlow(true, false, true, false, false, true).ShockTier == WantParry
              && ForBlow(false, true, true, false).ShockTier == WantParry,
          "a stopped blow throws no landed one's shock: a guard its own, a parry its own, a finisher's included");
    Check(Light.Impact.Seconds == 0.f && Light.SpeedSeconds == 0.f && Light.MarkLife == 0.f,
          "a light hit's shock is all it gets: no frame, no lines, no mark");
    Check(Near(Super.Impact.Seconds, 2.f / 24.f) && Super.Impact.bInvertSecond && !Super.Impact.bInvertFirst
              && Super.Impact.Tone == ETone::System && Super.MarkLife > 0.f
              && Super.SpeedSeconds > Down.SpeedSeconds,
          "a super hit is a knockdown's cut with a mark and longer speed lines");
    Check(Near(Shock::Seconds(1), 0.25f) && Near(Shock::Seconds(2), 0.42f) && Near(Shock::Seconds(3), 0.75f)
              && Shock::Seconds(0) == 0.f,
          "the shock lasts 0.25, 0.42 and 0.75 s by tier");
    Check(Near(Shock::Seconds(4), 0.24f) && Near(Shock::Seconds(5), 0.40f) && Shock::Seconds(6) == 0.f,
          "...a guard's stop 0.24 s, a parry 0.40");

    // In real time, from 0, gone at its tier's length; a new seed each.
    FState S;
    const bool bNone = S.ShockAge() < 0.f && S.ShockTierValue() == 0.f;
    S.Add(Heavy);
    const bool bStarts = S.ShockAge() == 0.f && S.ShockTierValue() == 2.f && S.ShockEmberValue() == 0.f;
    const float Seed1 = S.ShockSeed();
    S.Tick(0.20f);
    const bool bRuns = Near(S.ShockAge(), 0.20f, 1e-5f);
    S.Tick(0.215f);
    const bool bLasts = S.ShockAge() > 0.f;
    S.Tick(0.01f);
    const bool bGone = S.ShockAge() < 0.f && S.ShockTierValue() == 0.f;
    Check(bNone && bStarts && bRuns && bLasts && bGone, "the shock runs in real time and is gone at its tier's length");
    S.Add(Light);
    Check(S.ShockAge() == 0.f && S.ShockTierValue() == 1.f && S.ShockSeed() != Seed1,
          "a new shock starts again, with a new seed");

    // A smaller shock never cuts a bigger one off; an equal or bigger one does.
    FState B;
    B.Add(Super);
    B.Tick(0.10f);
    const float SeedB = B.ShockSeed();
    B.Add(Light);
    B.Add(Heavy);
    const bool bKept = Near(B.ShockAge(), 0.10f, 1e-5f) && B.ShockTierValue() == 3.f && B.ShockSeed() == SeedB;
    B.Add(Super);
    Check(bKept && B.ShockAge() == 0.f && B.ShockSeed() != SeedB,
          "a smaller shock never cuts a bigger one off; an equal one restarts it");
    FState B2;
    B2.Add(Light);
    B2.Tick(0.30f);                                      // the light one is over
    B2.Add(Super);
    B2.Tick(0.74f);
    const bool bStill = B2.ShockAge() > 0.f;
    B2.Tick(0.02f);
    B2.Add(Light);
    Check(bStill && B2.ShockAge() == 0.f && B2.ShockTierValue() == 1.f, "once a shock is over, any blow throws the next");
    {
        // by weight, not by number: a guard's stop is a light hit's, a
        // parry a finisher's
        FBlowLook Stop, Turned;
        Stop.ShockTier = 4;
        Turned.ShockTier = 5;
        auto After = [](const FBlowLook& First, const FBlowLook& Then)
        {
            FState X;
            X.Add(First);
            X.Tick(0.05f);
            X.Add(Then);
            return static_cast<int>(X.ShockTierValue());
        };
        Check(After(Heavy, Stop) == 2 && After(Super, Stop) == 3 && After(Turned, Stop) == 5 && After(Turned, Heavy) == 5,
              "a guard's stop never cuts a landed heavy one off, and nothing small cuts a parry's");
        Check(After(Stop, Light) == 1 && After(Light, Stop) == 4 && After(Stop, Heavy) == 2 && After(Super, Turned) == 5
                  && After(Turned, Super) == 3,
              "...a blow of its own weight or more starts again over either");
    }

    // A burning punch: the shock the same blow just threw is a super hit's,
    // in the fire's colours; one already running is left alone, and a
    // burning punch that was stopped keeps the guard's, or the parry's.
    FState F;
    F.Add(Light);
    F.MarkBurning();
    const bool bLit = F.ShockTierValue() == 3.f && F.ShockEmberValue() == 1.f && F.ShockAge() == 0.f;
    F.Tick(0.74f);
    const bool bFull = F.ShockAge() > 0.f;               // a super hit's length, not a light one's
    FState F2;
    F2.Add(Heavy);
    F2.Tick(0.05f);
    F2.MarkBurning();
    FState F3, F5;
    FBlowLook OnGuard, OnParry;
    OnGuard.ShockTier = 4;
    OnParry.ShockTier = 5;
    F3.Add(OnGuard);
    F3.MarkBurning();
    F5.Add(OnParry);
    F5.MarkBurning();
    Check(bLit && bFull, "a burning punch's shock is a super hit's, in the fire's colours");
    Check(F2.ShockTierValue() == 2.f && F2.ShockEmberValue() == 0.f,
          "a shock already running is not turned to fire");
    Check(F3.ShockTierValue() == 4.f && F3.ShockEmberValue() == 0.f && F5.ShockTierValue() == 5.f && F5.ShockEmberValue() == 0.f,
          "a burning punch that was stopped keeps the guard's shock, or the parry's");
    FState F4;
    F4.Add(Light);
    F4.MarkBurning();
    F4.Tick(0.10f);
    F4.Add(Super);
    Check(F4.ShockEmberValue() == 0.f && F4.ShockTierValue() == 3.f, "the next shock is not the fire's unless it burns too");

    // The names the material reads.
    using namespace SaudAnime::Param;
    const SaudChar* Names[] = {ShockAge, ShockTier, ShockEmber, ShockX, ShockY, ShockDirX, ShockDirY,
                               ShockDepth, ShockScale, ShockSeed, ShockFootX, ShockFootY};
    const SaudChar* Want[] = {SAUD_TEXT("ShockAge"), SAUD_TEXT("ShockTier"), SAUD_TEXT("ShockEmber"), SAUD_TEXT("ShockX"),
                              SAUD_TEXT("ShockY"), SAUD_TEXT("ShockDirX"), SAUD_TEXT("ShockDirY"), SAUD_TEXT("ShockDepth"),
                              SAUD_TEXT("ShockScale"), SAUD_TEXT("ShockSeed"), SAUD_TEXT("ShockFootX"), SAUD_TEXT("ShockFootY")};
    bool bNames = true;
    for (int i = 0; i < 12; ++i)
    {
        const SaudChar* A = Names[i];
        const SaudChar* W = Want[i];
        while (*A && *W && *A == *W) { ++A; ++W; }
        if (*A || *W) bNames = false;
    }
    Check(bNames, "the shock's twelve scalars are written under their own names");
}

// Which way a blow goes on the screen (2026-12-23), against a camera worked
// out here: a pinhole 5 m away, 70 degrees wide at 16:9, half a metre of the
// blow's own direction projected as the subsystem does it.
static void ScreenWays()
{
    std::printf("THE BLOW'S WAY ON THE SCREEN\n");
    const float Aspect = 16.f / 9.f, Tan = std::tan(35.f * 3.14159265f / 180.f), Cm = 50.f, CmPerPx = 180.f / 148.f;
    // ahead of the camera (depth), to its right, up; out: viewport share, Y down
    auto OnScreen = [&](const FVector& P, float& X, float& Y)
    {
        X = 0.5f + 0.5f * static_cast<float>(P.Y / P.X) / Tan;
        Y = 0.5f - 0.5f * static_cast<float>(P.Z / P.X) / Tan * Aspect;
    };
    auto Way = [&](const FVector& At, const FVector& Dir, float& OutX, float& OutY)
    {
        float X = 0.f, Y = 0.f, AX = 0.f, AY = 0.f;
        OnScreen(At, X, Y);
        OnScreen(At + Dir * Cm, AX, AY);
        const float Scale = 0.5f * Aspect / Tan / static_cast<float>(At.X) * CmPerPx;      // one figure pixel, of the viewport's height
        ScreenWay((AX - X) * Aspect, AY - Y, Cm, CmPerPx, Scale, OutX, OutY);
    };
    const FVector At(500.f, 0.f, 0.f);
    float X = 0.f, Y = 0.f;
    Way(At, FVector(0.f, 1.f, 0.f), X, Y);
    const bool bAcross = Near(X, 1.f, 1e-3f) && Near(Y, 0.f, 1e-3f);
    Way(At, FVector(0.f, 0.f, 1.f), X, Y);
    const bool bUp = Near(X, 0.f, 1e-3f) && Near(Y, -1.f, 1e-3f);
    Check(bAcross && bUp, "a blow across the picture is a whole one, along it, up and across alike whatever the picture's shape");
    Way(At, FVector(1.f, 0.f, 0.f), X, Y);
    const float Away = std::sqrt(X * X + Y * Y);
    Way(At, FVector(-1.f, 0.f, 0.f), X, Y);
    const float Toward = std::sqrt(X * X + Y * Y);
    Way(At, FVector(0.f, 0.f, 0.f), X, Y);
    Check(Away < 1e-3f && Toward < 1e-3f && X == 0.f && Y == 0.f, "one straight at the camera, straight away from it or with no way at all is none");
    bool bShare = true;
    for (int Deg = 5; Deg < 90; Deg += 5)                 // turned from across to straight away: its share is its cosine
    {
        const float A = static_cast<float>(Deg) * 3.14159265f / 180.f;
        Way(At, FVector(std::sin(A), std::cos(A), 0.f), X, Y);
        bShare = bShare && std::fabs(X - std::cos(A)) < 0.10f && Near(Y, 0.f, 1e-3f) && X * X + Y * Y <= 1.f + 1e-5f;
        Way(At, FVector(-std::sin(A), std::cos(A), 0.f), X, Y);   // towards the camera: a little longer, never over 1
        bShare = bShare && X > std::cos(A) - 0.01f && X * X + Y * Y <= 1.f + 1e-5f;
    }
    Check(bShare, "...and between the two it is as long as it is side-on, never longer than one");
}

int main()
{
    Blows();
    State();
    ShockFx();
    ScreenWays();
    PowerUp();
    SystemEvents();
    Trail();
    Hud();
    Palette();
    if (Fails) { std::printf("%d anime check(s) failed\n", Fails); return 1; }
    std::printf("all anime checks passed\n");
    return 0;
}
