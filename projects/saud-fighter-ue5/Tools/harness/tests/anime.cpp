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
#include "../../../Source/SaudFighter/Combat/SaudCamera.h"
#include "../../../Source/SaudFighter/Combat/SaudFire.h"
#include "../../../Source/SaudFighter/Combat/SaudMenu.h"
#include "../../../Source/SaudFighter/Combat/SaudSystem.h"
#include "../behind.h"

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
/** The colour of the trough in a bar's box. */
static FRgba TroughOf(const FRect& Bar)
{
    for (int t = 0; t < List.NumTris; ++t)
    {
        const FHudTri& T = List.Tris[t];
        const float CX = (T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f, CY = (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f;
        if (T.Part == EHudPart::Trough && CX > Bar.X && CX < Bar.X + Bar.W && CY > Bar.Y && CY < Bar.Y + Bar.H) return T.V[0].C;
    }
    return Colour::Health;   // none drawn: nothing for the bar to stand out from
}
/** The worst case the HUD can be in: everything up, low health (danger),
    full rage pulsing, HAWK FIST carried at the top level's MP, a long count
    at its punch, an enraged boss. */
/** A state drawn with the System's windows: these rules are theirs, and the
    comic's HUD (bComicStyle) has its own below (ComicHud()). */
static FHudState SystemHud()
{
    FHudState S;
    S.bComic = false;
    return S;
}
static FHudState Worst(int Combo = 99, float Clock = 0.f)
{
    FHudState S = SystemHud();
    S.Health = 0.25f; S.Ghost = 0.5f; S.Stamina = 0.6f; S.Rage = 1.f; S.bRageReady = true;
    S.Kits = 3; S.bHawk = true; S.Mana = 0.5f; S.ManaPunch = 14.f / 116.f;
    S.Combo = Combo; S.SinceCombo = 0.f;
    S.bBoss = true; S.BossHealth = 0.5f; S.BossGhost = 0.7f; S.bBossEnraged = true; S.BossSince = 1.f;
    S.Clock = Clock;
    return S;
}
/** The words SaudHUD.cpp gives a text, the longest where they vary. */
static const char* WordOf(const FHudText& X)
{
    switch (X.Slot)
    {
    case EHudText::Name: return "SAUD";
    case EHudText::Ready: return "READY";
    case EHudText::Mana: return "MP";
    case EHudText::BossName: return "SILVERBACK";
    case EHudText::Title:
        return X.Value == static_cast<int>(ETitle::Status) ? "STATUS" : X.Value == static_cast<int>(ETitle::Combo) ? "COMBO" : "WARNING";
    default: return X.Value > 99 ? "999" : X.Value > 9 ? "99" : "9";   // a count
    }
}
/** The box a text's line fills, as wide as its letters' advances. */
static FRect WordBox(const FHudText& X)
{
    const float W = SaudSystem::TextWidth(WordOf(X), X.Height);
    return {X.bCentre ? X.At.X - 0.5f * W : X.At.X, X.At.Y, W, X.Height};
}
static FBox BoxOf(const FRect& R)
{
    FBox B;
    Add(B, {R.X, R.Y}); Add(B, {R.X + R.W, R.Y + R.H});
    return B;
}
/** Every bar drawn, framed: one box a frame. */
static int BarBoxes(FBox* Out, int Room, EHudGroup G)
{
    int N = 0;
    for (int t = 0; t + 1 < List.NumTris && N < Room; ++t)
        if (List.Tris[t].Group == G && List.Tris[t].Part == EHudPart::Keyline)
        {
            Out[N] = FBox();
            for (int k : {t, t + 1}) for (const FHudVert& V : List.Tris[k].V) Add(Out[N], V.P);
            ++N; ++t;   // a frame is a quad, two triangles
        }
    return N;
}
/** A man's box on the screen in the game's own camera (SaudCamera.h): the
    top of his head to his shoes, as wide as a guard with the feet apart
    (0.48 of his height). Root is his actor's, the middle of his capsule, 88
    cm over the ground. Past 16:9 the view opens sideways and keeps its
    height (SaudFeel::WideFov). */
static FBox ManBox(const FPage& P, const SaudCamera::FView& V, const FVector& Root, double Tall)
{
    const double Rad = 3.14159265358979 / 180.0;
    const double Cy = std::cos(V.Yaw * Rad), Sy = std::sin(V.Yaw * Rad), Cp = std::cos(V.Pitch * Rad), Sp = std::sin(V.Pitch * Rad);
    const FVector Fwd(Cp * Cy, Cp * Sy, Sp), Right(-Sy, Cy, 0.0), Up(-Sp * Cy, -Sp * Sy, Cp);
    const double Focal = 0.5 * std::fmin(P.ScreenW, P.ScreenH * 16.0 / 9.0) / std::tan(0.5 * SaudCamera::HFovDeg * Rad);
    FBox B;
    for (double Z : {Tall - 88.0, -88.0})
    {
        const FVector D = Root + FVector(0.0, 0.0, Z) - SaudCamera::EyeOf(V.Focus, V.Yaw, V.Pitch, V.Arm);
        const double K = Focal / FVector::DotProduct(D, Fwd);                         // screen px a cm, as far off as he is
        const double X = 0.5 * P.ScreenW + K * FVector::DotProduct(D, Right);
        const double Y = 0.5 * P.ScreenH - K * FVector::DotProduct(D, Up) + (Z < 0.0 ? K * 12.0 : 0.0);   // the toes, nearer than the ankle
        Add(B, {static_cast<float>(X - K * 0.24 * Tall), static_cast<float>(Y)});
        Add(B, {static_cast<float>(X + K * 0.24 * Tall), static_cast<float>(Y)});
    }
    return B;
}
/** The share of a man a window is over. */
static float ShareOver(const FBox& Man, const FBox& Win)
{
    const float W = std::fmin(Man.X1, Win.X1) - std::fmax(Man.X0, Win.X0), H = std::fmin(Man.Y1, Win.Y1) - std::fmax(Man.Y0, Win.Y0);
    return W > 0.f && H > 0.f ? W * H / ((Man.X1 - Man.X0) * (Man.Y1 - Man.Y0)) : 0.f;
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
        // every count the window can carry, at its punch, with the pulses at
        // every point of their cycle: nothing any of them draws leaves
        // title-safe (the street bars follow the men, as before)
        for (int Combo = 2; Combo <= 99; ++Combo)
        {
            FHudState S = Worst(Combo, 0.05f * static_cast<float>(Combo % 28));
            S.bRageReady = Combo % 2 == 1;   // the full rage's bar, and the five cells
            Build(P, S, List);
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
                // vermilion) at least 4.5:1 against it, the rest 7:1. Two words stand
                // dark on solid blocks of their own, with no edge: READY, and STATUS
                // in danger ("behind", below, holds them to what is really under them)
                const bool bMayBeDark = X.Slot == EHudText::Ready || (X.Slot == EHudText::Title && X.Value == static_cast<int>(ETitle::Status));
                Stroked = Stroked && (X.Stroke == 0.f
                                          ? bMayBeDark && Contrast(X.Colour, Colour::Panel) < 1.5f
                                          : X.Stroke >= 2.f * P.ScreenH / 720.f - 0.01f
                                                && Contrast(X.Colour, Colour::Panel) >= (X.Slot == EHudText::Title ? 4.5f : 7.f));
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
    // outside its panel; and its heading, however small the window: without
    // it and its line a window is only a bar
    {
        const FPage P = FPage::For(1920, 1080);
        Build(P, Worst(99, 0.5f), List);
        const FBox Br = PartBox(EHudPart::Bracket), Pn = PartBox(EHudPart::Panel);
        Check(CountPart(EHudPart::Bracket) == 3 * 8 && Br.Any && Pn.Any
              && Br.X0 < Pn.X0 && Br.X1 > Pn.X1 && Br.Y0 < Pn.Y0 && Br.Y1 > Pn.Y1,
              "every window carries its corner marks, outside its panel");
        bool Headed = CountPart(EHudPart::Head) == 3 * 2;
        for (EHudGroup G : {EHudGroup::Player, EHudGroup::Combo, EHudGroup::Boss}) Headed = Headed && FindText(EHudText::Title, G, false);
        Check(Headed, "every window has its heading, parted by a line from the rest of it");
    }

    // how much of the screen it takes: the panels and their glow,
    // alpha-weighted, at most 8 % of a 1080p screen (10.5 % until 2026-12-23,
    // of panels a fifth see-through and near twice as big)
    {
        const FPage P = FPage::For(1920, 1080);
        Build(P, Worst(99, 0.5f), List);
        float Back = 0.f, All = 0.f;
        Coverage(P, 3, Back, All);
        std::printf("  coverage at 1080p, alpha-weighted: %.1f %% the backing, %.1f %% everything\n",
                    100.f * Back, 100.f * All);
        Check(Back <= 0.08f, "the HUD's backing takes at most 8 % of the screen");
    }

    // every word against what is really behind it, over white and over black,
    // mixed both ways (behind.h): in both states of the rage, and with his
    // window edged in danger and not. And no two words in one place.
    {
        float Least = 1e9f;
        bool Room = true;
        for (const auto& Sh : Shapes)
            for (int k = 0; k < 4; ++k)
            {
                const FPage P = FPage::For(Sh[0], Sh[1]);
                FHudState S = Worst(99, 0.5f);
                S.bRageReady = k % 2 == 1;
                S.Health = k >= 2 ? 0.25f : 0.9f;
                Build(P, S, List);
                for (int t = 0; t < List.NumTexts; ++t)
                {
                    const FRect B = WordBox(List.Texts[t]);
                    // a word with no edge is capitals on a block shorter than its line:
                    // what is behind it is what is behind the capitals
                    FRect Caps = B;
                    if (List.Texts[t].Stroke == 0.f) { Caps.Y += 0.15f * B.H; Caps.H = 0.70f * B.H; }
                    Least = std::fmin(Least, Behind::Least(List, List.Texts[t].Colour, Caps, std::fmax(1.f, P.Px(1.f))));
                    for (int u = 0; u < t; ++u) Room = Room && !Overlap(BoxOf(B), BoxOf(WordBox(List.Texts[u])));
                }
            }
        std::printf("  every word against what is really behind it, over white and over black: %.2f:1 at the least\n", Least);
        Check(Least >= 4.5f, "every word is 4.5:1 against what is really behind it, over white and over black");
        Check(Room, "no two words of the HUD share a place");
    }

    // the boss's window stands on nobody: one on one, at any distance and
    // from any side, no part of it, its glow included, reaches either man in
    // the game's own camera; and all through the finisher's close swing it is
    // over a tenth of him at most
    {
        bool Off = true;
        float Finisher = 0.f, Lowest = 0.f;
        for (const auto& Sh : {Shapes[0], Shapes[4], Shapes[5]})
        {
            const FPage P = FPage::For(Sh[0], Sh[1]);
            Build(P, Worst(0), List);
            const FBox Win = GroupBox(EHudGroup::Boss);
            for (int Gap = 90; Gap <= 260; Gap += 10)
                for (int From = 0; From < 360; From += 30)
                {
                    const FVector Saud, Boss(Gap, 0.0, 0.0);
                    SaudCamera::FState Cam;
                    Cam.View.Yaw = static_cast<float>(From);
                    SaudCamera::FInputs In;
                    In.Dt = 1.f / 60.f; In.Opponents = &Boss; In.NumOpponents = 1;
                    SaudCamera::FView V;
                    for (int k = 0; k < 240; ++k) V = Cam.Tick(In);
                    const FBox Me = ManBox(P, V, Saud, 180.0), Him = ManBox(P, V, Boss, 195.0);
                    Off = Off && Win.Any && ShareOver(Me, Win) == 0.f && ShareOver(Him, Win) == 0.f;
                    Lowest = std::fmax(Lowest, Me.Y1 / P.ScreenH * PageH);
                    if (Gap > 211) continue;   // past the finisher's reach (DT_Attacks.csv, Special)
                    Cam.StartOrbit(SaudCamera::EOrbit::Finisher);
                    for (float T = 0.f; T < SaudCamera::FinisherOrbit.Seconds; T += In.Dt)
                        Finisher = std::fmax(Finisher, ShareOver(ManBox(P, Cam.Tick(In), Saud, 180.0), Win));
                }
        }
        std::printf("  the boss's window: one on one his shoes come down to %.0f of the 1080 lines; in the finisher it is over %.1f %% of him at the most\n",
                    Lowest, 100.f * Finisher);
        Check(Off, "one on one, the boss's window is over neither man, at 16:9, 21:9 and 4:3");
        Check(Finisher <= 0.10f, "in the finisher the boss's window is over a tenth of him at most");
    }

    // what the eye finds first: full, his health is three times any other
    // bar of STATUS; full or with a sliver left, it stands out from the plum
    // the most, its frame and what is gone of it counted, while everything
    // else is full; a boss's is over half as wide as his window; and between
    // any two bars there is bare plum
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        bool First = true, Parted = true;
        for (int k = 0; k < 4; ++k)
        {
            const bool bReady = k % 2 == 1, bSliver = k >= 2;
            FHudState S = Worst(0, 0.75f / RagePulseHz);   // the full rage's block at its brightest
            S.Health = S.Ghost = bSliver ? 0.02f : 1.f;
            S.Stamina = S.Rage = S.Mana = S.BossHealth = 1.f;
            S.bRageReady = bReady;
            Build(P, S, List);
            const FRect Pip0 = PipRect(P, L, 8, 0), Pip7 = PipRect(P, L, 8, 7);
            const FRect Bars[4] = {L.Health, L.Stamina,
                                   {L.Rage[0].X, L.Rage[0].Y, L.Rage[RageBlocks - 1].X + L.Rage[RageBlocks - 1].W - L.Rage[0].X, L.Rage[0].H},
                                   {Pip0.X, Pip0.Y, Pip7.X + Pip7.W - Pip0.X, Pip0.H}};
            float Size[4] = {}, Pull[4] = {}, BossWide = 0.f;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                if (T.Part != EHudPart::Fill) continue;
                const float CX = (T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f, CY = (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f;
                for (int b = 0; b < 4; ++b)
                    if (CX > Bars[b].X && CX < Bars[b].X + Bars[b].W && CY > Bars[b].Y && CY < Bars[b].Y + Bars[b].H)
                        Size[b] += 0.5f * Cross(T.V[0].P, T.V[1].P, T.V[2].P);
                if (T.Group == EHudGroup::Boss) BossWide = std::fmax(BossWide, T.V[2].P.X - T.V[0].P.X);
            }
            for (int b = 0; b < 4; ++b) Pull[b] = 0.001f * Behind::Pull(List, Grow(Bars[b], 3.f));
            for (int b = 1; b < 4; ++b) First = First && Size[b] > 0.f && (bSliver || Size[0] >= 3.f * Size[b]) && Pull[0] >= 1.15f * Pull[b];
            First = First && BossWide > 0.5f * L.Boss.W;
            std::printf("  what pulls the eye, his health %s%s: health %.0f, stamina %.0f, rage %.0f, MP %.0f\n", bSliver ? "a sliver" : "full",
                        bReady ? ", the finisher ready" : "", Pull[0], Pull[1], Pull[2], Pull[3]);
            FBox Frames[24];
            const int N = BarBoxes(Frames, 24, EHudGroup::Player);
            for (int a = 0; a < N; ++a)
                for (int b = 0; b < a; ++b)
                {
                    const float Across = std::fmax(Frames[a].X0 - Frames[b].X1, Frames[b].X0 - Frames[a].X1);
                    const float Down = std::fmax(Frames[a].Y0 - Frames[b].Y1, Frames[b].Y0 - Frames[a].Y1);
                    Parted = Parted && std::fmax(Across, Down) >= P.Px(4.f) - 0.01f;
                }
            Parted = Parted && N == (bReady ? 2 : 2 + RageBlocks) + 8;   // the full rage's block has no frame
        }
        Check(First, "his health is three times any other bar of STATUS, and pulls the eye the most, full or a sliver; a boss's is over half his window");
        Check(Parted, "there is bare plum between any two bars of STATUS, 4 page px or more");
    }

    // every bar reads against its trough (WCAG 2.1 1.4.11, 3:1), each in its
    // own colour (health: Health, stamina: Ash, rage: Gold), and the trail
    // against the health it drains to. (Until the palette of 2026-11-19 they
    // were Danger, System and Shadow, and Colour::Ash and Gold drew nothing.)
    const float CHealth = Contrast(Colour::Health, Colour::Trough), CStam = Contrast(Colour::Ash, Colour::Trough);
    const float CRage = Contrast(Colour::Gold, Colour::Trough), CTrail = Contrast(Colour::Ice, Colour::Health);
    Build(FPage::For(1920, 1080), Worst(), List);   // in danger, where his health's trough reddens
    const float CLow = Contrast(Colour::Health, TroughOf(Lay(FPage::For(1920, 1080)).Health));
    std::printf("  contrast: health %.2f (%.2f in danger), stamina %.2f, rage %.2f against the trough; the trail %.2f against the health\n",
                CHealth, CLow, CStam, CRage, CTrail);
    Check(CHealth >= 3.f && CLow >= 3.f && CStam >= 3.f && CRage >= 3.f && CTrail >= 3.f,
          "every bar is 3:1 against its trough, and the trail against the health");

    // capacity: the worst case, twelve street bars on top, fits with room
    {
        const FPage P = FPage::For(3840, 2160);
        FHudState S = Worst(99, 0.5f);
        S.bRageReady = false;   // five cells are more shapes than the one bar they close into
        S.NumStreet = MaxStreetBars;
        for (int i = 0; i < MaxStreetBars; ++i) S.Street[i] = {400.f + 250.f * static_cast<float>(i), 900.f, 0.4f, 0.8f};
        S.NumWarn = MaxWarnRings;
        for (int i = 0; i < MaxWarnRings; ++i) S.Warn[i] = {400.f + 700.f * static_cast<float>(i), 1200.f, 200.f};
        Build(P, S, List);
        std::printf("  worst case: %d triangles (%d without the street bars and rings), capacity %d\n",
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
                FHudState S = SystemHud(); S.Kits = K;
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

    // a press refused for want of stamina: the stamina line swells and turns
    // danger's colour, holds, and is itself again by DeniedSeconds -- never
    // into the health above it or the rage below
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        FBox Box;
        FRgba Col;
        auto LineAt = [&](float Since) {
            FHudState S = SystemHud();
            S.Stamina = 0.05f;
            S.SinceDenied = Since;
            Build(P, S, List);
            Box = FBox();
            Col = Colour::Health;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                const float CX = (T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f, CY = (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f;
                if (T.Part != EHudPart::Trough || CX < L.Stamina.X || CX > L.Stamina.X + L.Stamina.W
                    || std::fabs(CY - (L.Stamina.Y + 0.5f * L.Stamina.H)) > L.Stamina.H) continue;
                for (const FHudVert& V : T.V) Add(Box, V.P);
                Col = T.V[0].C;
            }
        };
        LineAt(1000.f);
        const float Rest = Box.Y1 - Box.Y0;
        const bool bQuiet = Box.Any && SameRgbLoose(Col, Colour::Trough) && Near(Rest, L.Stamina.H, 0.1f);
        LineAt(0.f);
        const float Full = Box.Y1 - Box.Y0;
        const bool bBurns = SameRgbLoose(Col, Colour::Danger) && Full > Rest + 2.f * P.Px(DeniedSwell) - 0.1f;
        const bool bClear = Box.Y0 > L.Health.Y + L.Health.H && Box.Y1 < L.Rage[0].Y;
        LineAt(0.9f * DeniedHold);
        const bool bHolds = SameRgbLoose(Col, Colour::Danger) && Near(Box.Y1 - Box.Y0, Full, 0.01f);
        LineAt(0.5f * (DeniedHold + DeniedSeconds));
        const bool bFades = !SameRgbLoose(Col, Colour::Danger) && !SameRgbLoose(Col, Colour::Trough)
                            && Box.Y1 - Box.Y0 > Rest + 0.5f && Box.Y1 - Box.Y0 < Full - 0.5f;
        LineAt(DeniedSeconds);
        const bool bSettles = SameRgbLoose(Col, Colour::Trough) && Near(Box.Y1 - Box.Y0, Rest, 0.01f);
        Check(bQuiet && bSettles, "the stamina line is its own thin self unless a press was just refused");
        Check(bBurns && bHolds && bFades, "a refused press burns the stamina line: swollen and in danger's colour, then fading");
        Check(bClear, "the swollen stamina line stays clear of the health above and the rage below");
    }

    // the ring round a man winding up a heavy strike: on him, at its radius,
    // in danger's colour, pulsing; under the HUD's own windows
    {
        const FPage P = FPage::For(1920, 1080);
        FHudState S = SystemHud();
        S.Clock = 0.f;
        Build(P, S, List);
        const bool bNone = CountPart(EHudPart::Warn) == 0;
        S.NumWarn = 1;
        S.Warn[0] = {960.f, 540.f, 100.f};
        Build(P, S, List);
        const FBox B = PartBox(EHudPart::Warn);
        bool Round = CountPart(EHudPart::Warn) == 2 * WarnSegments && Near(B.X0, 860.f, 0.1f) && Near(B.X1, 1060.f, 0.1f)
                     && Near(B.Y0, 440.f, 0.1f) && Near(B.Y1, 640.f, 0.1f);
        bool Wound = true, Red = true;
        for (int t = 0; t < List.NumTris; ++t)
        {
            const FHudTri& T = List.Tris[t];
            if (T.Part != EHudPart::Warn) continue;
            if (!(Cross(T.V[0].P, T.V[1].P, T.V[2].P) > 1e-3f)) Wound = false;
            for (const FHudVert& V : T.V)
            {
                const float D = std::hypot(V.P.X - 960.f, V.P.Y - 540.f);
                if (!Near(D, 100.f, 0.05f) && !Near(D, 100.f - P.Px(WarnLinePx), 0.05f)) Round = false;
                if (!SameRgbLoose(V.C, Colour::Danger)) Red = false;
            }
        }
        const bool bUnder = List.Tris[0].Part == EHudPart::Warn;
        auto AlphaAt = [&](float Clock) {
            S.Clock = Clock;
            Build(P, S, List);
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Part == EHudPart::Warn) return List.Tris[t].V[0].C.A;
            return -1.f;
        };
        const float Bright = AlphaAt(3.14159265f / 60.f), Dim = AlphaAt(3.f * 3.14159265f / 60.f);
        const bool bPulses = Near(Bright, WarnAlpha, 0.001f) && Near(Dim, 0.6f * WarnAlpha, 0.001f);
        S.Warn[0] = {960.f, 540.f, 2.f};
        Build(P, S, List);
        const bool bTiny = CountPart(EHudPart::Warn) == 0;
        S.NumWarn = 10;
        for (int i = 0; i < MaxWarnRings; ++i) S.Warn[i] = {200.f + 300.f * static_cast<float>(i), 500.f, 80.f};
        Build(P, S, List);
        const bool bCapped = CountPart(EHudPart::Warn) == MaxWarnRings * 2 * WarnSegments && !List.bOverflow;
        Check(bNone && Round && Wound && Red && bPulses, "a ring round a man winding up a heavy strike, danger's colour, pulsing");
        Check(bUnder && bTiny && bCapped, "warning rings draw under the windows, none too small to read, four at most");
    }

    // his MP: nothing until he carries HAWK FIST; then, at every level's most
    // and every MP he can have, one whole bright pip for each punch he can
    // still burn (SaudFire::Lit's own cost), a place for each he can hold,
    // all of it inside STATUS and clear of his rage
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        bool None = true, Counted = true, Inside = true;
        int Top = 0;
        for (int Level = 1; Level <= SaudMenu::Ladder::MaxLevel; ++Level)
        {
            const float Max = SaudFire::MaxMana + static_cast<float>(SaudMenu::Stats::LevelMana(Level));
            for (float Mp = 0.f; Mp <= Max; Mp += 1.f)
                for (bool bHawk : {false, true})
                {
                    FHudState S = SystemHud();
                    S.bHawk = bHawk; S.Mana = Mp / Max; S.ManaPunch = SaudFire::ManaCost / Max;
                    Build(P, S, List);
                    int Whole = 0, Places = 0;
                    for (int t = 0; t < List.NumTris; ++t)
                    {
                        const FHudTri& T = List.Tris[t];
                        if (!SameRgbLoose(T.V[0].C, Colour::Shadow)) continue;   // nothing else of the HUD is in his power's pink
                        Whole += T.Part == EHudPart::Fill && T.V[0].C.A >= 0.999f;
                        Places += T.Part == EHudPart::Keyline;
                        for (const FHudVert& V : T.V)
                            Inside = Inside && V.P.X > L.Rage[RageBlocks - 1].X + L.Rage[RageBlocks - 1].W + P.Px(12.f) && V.P.X < L.Player.X + L.Player.W
                                     && V.P.Y > L.Player.Y + P.Px(HeadH) && V.P.Y < L.Player.Y + L.Player.H;
                    }
                    const FHudText* Word = FindText(EHudText::Mana);
                    if (!bHawk) { None = None && Whole == 0 && Places == 0 && !Word; continue; }
                    int Can = 0;
                    while (SaudFire::Lit(true, Mp - static_cast<float>(Can) * SaudFire::ManaCost)) ++Can;
                    Counted = Counted && Word && Whole == 2 * Can && Places == 2 * static_cast<int>(Max / SaudFire::ManaCost);
                    Inside = Inside && Word && Word->At.X > L.Rage[RageBlocks - 1].X + L.Rage[RageBlocks - 1].W + P.Px(12.f);
                    Top = Places / 2;
                }
        }
        std::printf("  his MP: a pip a burning punch, 2 of them at level 1 and %d at the top\n", Top);
        {
            // two punches and a half: the third pip is filled half across, dim
            const float Max = SaudFire::MaxMana + static_cast<float>(SaudMenu::Stats::LevelMana(SaudMenu::Ladder::MaxLevel));
            FHudState S = SystemHud();
            S.bHawk = true; S.ManaPunch = SaudFire::ManaCost / Max; S.Mana = 2.5f * S.ManaPunch;
            Build(P, S, List);
            float X0 = 1e9f, X1 = -1e9f;
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Part == EHudPart::Fill && SameRgbLoose(List.Tris[t].V[0].C, Colour::Shadow) && List.Tris[t].V[0].C.A < 0.9f)
                    for (const FHudVert& V : List.Tris[t].V) { X0 = std::fmin(X0, V.P.X); X1 = std::fmax(X1, V.P.X); }
            const FRect R = PipRect(P, L, Punches(1.f, S.ManaPunch), 2);
            Check(Near(X0, R.X, 0.5f) && Near(X1 - X0, 0.5f * R.W, 0.5f), "the pip still charging is dim, and filled only as far as its punch is");
        }
        Check(None, "without HAWK FIST no MP is drawn");
        Check(Counted, "with it, a bright pip for every punch he can still burn, and a place for every one he can hold");
        Check(Inside, "...inside STATUS, clear of his rage");
    }

    // the finisher ready is told from nearly ready in one still picture, at
    // any point of its beat: where the five cells were, one solid block in the
    // rage's own colour, saying READY in dark letters. His name stays. While
    // health is in danger the block is dimmed.
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        const FRect& Last = L.Rage[RageBlocks - 1];
        const FRect Row = {L.Rage[0].X, Last.Y, Last.X + Last.W - L.Rage[0].X, Last.H};
        bool Nearly = true, Full = true, Dimmed = true;
        for (int k = 0; k < 40; ++k)
            for (bool bLow : {false, true})
                for (bool bReady : {false, true})
                {
                    FHudState S = Worst(0, 0.05f * static_cast<float>(k));
                    S.Health = bLow ? 0.25f : 0.9f;
                    S.bRageReady = bReady;
                    S.Rage = bReady ? 1.f : 0.999f;
                    Build(P, S, List);
                    int Shapes = 0;
                    float X0 = 1e9f, X1 = -1e9f, Widest = 0.f;
                    bool Amber = true;
                    float Weight = -1.f;
                    for (int t = 0; t < List.NumTris; ++t)
                    {
                        const FHudTri& T = List.Tris[t];
                        const float CY = (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f, CX = (T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f;
                        if (T.Group != EHudGroup::Player || T.Part != EHudPart::Fill || CY < Row.Y || CY > Row.Y + Row.H || CX > Row.X + Row.W) continue;
                        ++Shapes;
                        float A = 1e9f, B = -1e9f;
                        for (const FHudVert& V : T.V) { A = std::fmin(A, V.P.X); B = std::fmax(B, V.P.X); }
                        X0 = std::fmin(X0, A); X1 = std::fmax(X1, B); Widest = std::fmax(Widest, B - A);
                        Amber = Amber && T.V[0].C.R > 2.f * T.V[0].C.G && T.V[0].C.G > T.V[0].C.B && T.V[0].C.R > 0.5f;
                        Weight = T.V[0].C.A;
                    }
                    const FHudText* Ready = FindText(EHudText::Ready);
                    if (!bReady)
                        Nearly = Nearly && !Ready && FindText(EHudText::Name) && Shapes == 2 * RageBlocks && Amber && Widest <= L.Rage[0].W + 0.5f;
                    else
                    {
                        Full = Full && Ready && Ready->Stroke == 0.f && SameRgbLoose(Ready->Colour, Colour::Ink) && FindText(EHudText::Name)
                               && Shapes == 6 && Amber && Near(X0, Row.X, 0.5f) && Near(X1, Row.X + Row.W, 0.5f)
                               && Ready->At.X > X0 && Ready->At.X < X1;
                        Dimmed = Dimmed && Near(Weight, bLow ? ReadyDim : 1.f, 1e-5f);
                    }
                }
        Check(Nearly && Full, "the finisher ready is told from nearly ready in a still picture: one solid amber block saying READY where five cells were, his name kept");
        Check(Dimmed, "the block is dimmed while his health is in danger, and only then");
    }

    // danger: at 30 % health or under the player's window is edged in
    // danger's vermilion, and pulses, and what is gone of his health turns a
    // dark red; above, the System's cerise and the trough's own plum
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
            Calm = Calm && EdgeOf(EHudGroup::Player, E) && SameRgbLoose(E, Colour::System)
                        && SameRgbLoose(TroughOf(Lay(P).Health), Colour::Trough);
            S.Health = 0.30f;
            Build(P, S, List);
            Warns = Warns && EdgeOf(EHudGroup::Player, E) && SameRgbLoose(E, Colour::Danger)
                          && TroughOf(Lay(P).Health).R > 2.f * Colour::Trough.R;
            const float G = GlowOf(EHudGroup::Player);
            Lo = std::fmin(Lo, G); Hi = std::fmax(Hi, G);
        }
        Pulses = Hi - Lo > 0.1f;
        {
            // the sign that is not missed: STATUS's own cell solid danger, the
            // word dark on it; calm, no cell, and the word lettered in the edge
            bool Cell = true;
            for (bool bLow : {false, true})
            {
                FHudState S = Worst(0, 0.f);
                S.bBoss = false;
                S.Health = bLow ? 0.25f : 0.9f;
                Build(P, S, List);
                const FLayout L = Lay(P);
                float Right = -1.f;
                for (int t = 0; t < List.NumTris; ++t)
                    if (List.Tris[t].Part == EHudPart::Cell && SameRgbLoose(List.Tris[t].V[0].C, Colour::Danger) && List.Tris[t].V[0].C.A >= 0.999f)
                        for (const FHudVert& V : List.Tris[t].V) Right = std::fmax(Right, V.P.X);
                const FHudText* Word = nullptr;
                for (int t = 0; t < List.NumTexts; ++t)
                    if (List.Texts[t].Slot == EHudText::Title && List.Texts[t].Value == static_cast<int>(ETitle::Status)) Word = &List.Texts[t];
                Cell = Cell && Word && (bLow ? Near(Right, L.Player.X + P.Px(DividerAt), 0.5f) && Word->Stroke == 0.f && SameRgbLoose(Word->Colour, Colour::Ink)
                                             : Right < 0.f && Word->Stroke > 0.f && SameRgbLoose(Word->Colour, Colour::System));
            }
            Check(Cell, "in danger STATUS stands dark on a solid cell of its own, not the whole width; calm, there is none");
        }
        Check(Calm && Warns, "at 30 % health or under the player's window is edged in danger and his health's trough is red; above, they are the System's cerise and plain plum");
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

    // The COMBO window: only from two hits, and the count inside it, under
    // its heading, 16 page px clear of each side: two digits and three, at
    // their punch too, and never more than 999
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = Lay(P);
        FHudState S = Worst(1, 0.f);
        Build(P, S, List);
        bool Only = GroupBox(EHudGroup::Combo).Any == false;
        bool Inside = true;
        const struct { int Count; float Since; } Cases[] = {{99, 0.f}, {99, 0.05f}, {99, 1.f}, {100, 0.f}, {100, 1.f}, {999, 0.f}};
        for (const auto& C : Cases)
        {
            S = Worst(C.Count, 0.f);
            S.SinceCombo = C.Since;
            Build(P, S, List);
            const FHudText* N = FindText(EHudText::Count);
            const FRect B = N ? WordBox(*N) : FRect();
            Inside = Inside && N && B.X >= L.Combo.X + P.Px(16.f) && B.X + B.W <= L.Combo.X + L.Combo.W - P.Px(16.f)
                     && B.Y >= L.Combo.Y + P.Px(HeadH) && B.Y + B.H <= L.Combo.Y + L.Combo.H;
        }
        Check(Only && Inside, "the COMBO window shows from two hits, its count inside it under its heading, at its punch too");
        Build(P, Worst(5000, 0.f), List);
        const FHudText* Most = FindText(EHudText::Count);
        Check(Most && Most->Value == 999, "past 999 the count shown stays 999");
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

// ------------------------------------------------------------ the comic's HUD
// bComicStyle (asked 2027-01-01, "same this"): the HUD as a cel-shaded comic
// draws it. The rules above are the System's windows'; these are the comic's.
static FHudState ComicWorst(int Combo = 99, float Clock = 0.f)
{
    FHudState S = Worst(Combo, Clock);
    S.bComic = true;
    return S;
}
static FPoint Mid(const FHudTri& T)
{
    return {(T.V[0].P.X + T.V[1].P.X + T.V[2].P.X) / 3.f, (T.V[0].P.Y + T.V[1].P.Y + T.V[2].P.Y) / 3.f};
}
/** Which of STATUS's four bars a triangle is of -- 0 health, 1 stamina, 2
    rage, 3 MP -- or none: its fill, its trough or its cream frame. A frame's
    black is the plate's own and is left out. */
static int ComicBarOf(const FPage& P, const FLayout& L, const FHudTri& T)
{
    if (T.Group != EHudGroup::Player) return -1;
    if (T.Part != EHudPart::Fill && T.Part != EHudPart::Trough && T.Part != EHudPart::Keyline) return -1;
    if (T.Part == EHudPart::Keyline && SameRgbLoose(T.V[0].C, Colour::Ink)) return -1;
    const FPoint C = Mid(T);
    if (C.Y < L.Stamina.Y) return 0;
    if (C.Y < L.Rage[0].Y) return 1;
    return C.X < L.Pips.X - P.Px(20.f) ? 2 : 3;
}
static float SegGap(const FPoint& P, const FPoint& A, const FPoint& B)
{
    const float X = B.X - A.X, Y = B.Y - A.Y;
    const float T = std::fmin(1.f, std::fmax(0.f, ((P.X - A.X) * X + (P.Y - A.Y) * Y) / std::fmax(X * X + Y * Y, 1e-9f)));
    return std::hypot(P.X - A.X - T * X, P.Y - A.Y - T * Y);
}
/** The gap between two triangles; 0 when a corner of one is in the other. */
static float TriGap(const FHudTri& A, const FHudTri& B)
{
    float D = 1e9f;
    for (int i = 0; i < 3; ++i)
    {
        const FPoint& Pa = A.V[i].P;
        const FPoint& Pb = B.V[i].P;
        if (Cross(B.V[0].P, B.V[1].P, Pa) >= 0.f && Cross(B.V[1].P, B.V[2].P, Pa) >= 0.f && Cross(B.V[2].P, B.V[0].P, Pa) >= 0.f) return 0.f;
        if (Cross(A.V[0].P, A.V[1].P, Pb) >= 0.f && Cross(A.V[1].P, A.V[2].P, Pb) >= 0.f && Cross(A.V[2].P, A.V[0].P, Pb) >= 0.f) return 0.f;
        for (int j = 0; j < 3; ++j)
        {
            D = std::fmin(D, SegGap(Pa, B.V[j].P, B.V[(j + 1) % 3].P));
            D = std::fmin(D, SegGap(Pb, A.V[j].P, A.V[(j + 1) % 3].P));
        }
    }
    return D;
}
/** The least gap between any two bars' triangles, of the bars of Only (a bit
    a bar). */
static float BarGap(const FPage& P, const FLayout& L, int Only)
{
    float Least = 1e9f;
    for (int t = 0; t < List.NumTris; ++t)
    {
        const int A = ComicBarOf(P, L, List.Tris[t]);
        if (A < 0) continue;
        for (int u = 0; u < t; ++u)
        {
            const int B = ComicBarOf(P, L, List.Tris[u]);
            if (B >= 0 && B != A && ((1 << A | 1 << B) & Only) == (1 << A | 1 << B)) Least = std::fmin(Least, TriGap(List.Tris[t], List.Tris[u]));
        }
    }
    return Least;
}

static void ComicHud()
{
    std::printf("comic HUD  (what Build draws with bComic)\n");
    Check(FHudState().bComic == SaudAnime::bComicStyle, "the game's HUD is the comic's when bComicStyle is on");

    // the same ground rules as the System's, every shape of screen
    bool NoNaN = true, AllIn = true, TextIn = true, Apart = true, Clear = true, Legible = true, Wound = true, Lettered = true;
    bool Within = true;
    for (const auto& Sh : Shapes)
    {
        const FPage P = FPage::For(Sh[0], Sh[1]);
        Build(P, Worst(99, 0.5f), List);
        const FBox Was = GroupBox(EHudGroup::Boss);
        for (int Combo = 2; Combo <= 99; ++Combo)
        {
            FHudState S = ComicWorst(Combo, 0.05f * static_cast<float>(Combo % 28));
            S.bRageReady = Combo % 2 == 1;
            S.Health = Combo % 3 == 0 ? 0.9f : 0.25f;
            S.BossSince = Combo % 5 == 0 ? 0.25f : 1.f;
            S.Kits = Combo % 4;
            Build(P, S, List);
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                for (const FHudVert& V : T.V)
                {
                    if (!(V.P.X == V.P.X) || !(V.P.Y == V.P.Y)) NoNaN = false;
                    if (T.Group != EHudGroup::Street && !InSafe(P, V.P.X, V.P.Y)) AllIn = false;
                }
                if (!(Cross(T.V[0].P, T.V[1].P, T.V[2].P) > 1e-3f)) Wound = false;
            }
            for (int t = 0; t < List.NumTexts; ++t)
            {
                const FHudText& X = List.Texts[t];
                const FRect W = WordBox(X);
                const FBox B = GroupBox(X.Group);
                TextIn = TextIn && InSafe(P, W.X, W.Y) && InSafe(P, W.X + W.W, W.Y + W.H)
                         && W.X >= B.X0 && W.X + W.W <= B.X1 && W.Y >= B.Y0 && W.Y + W.H <= B.Y1 + 0.5f;
                Legible = Legible && X.Height >= MinTextShare * P.ScreenH - 0.01f;
                // with an edge, as the System's words are; without one, black
                // print on a cream strip or a gold block
                Lettered = Lettered && (X.Stroke > 0.f ? X.Stroke >= 2.f * P.ScreenH / 720.f - 0.01f && Contrast(X.Colour, Colour::Panel) >= 4.5f
                                                       : SameRgbLoose(X.Colour, Colour::Ink));
            }
            const FBox Pl = GroupBox(EHudGroup::Player), Co = GroupBox(EHudGroup::Combo), Bo = GroupBox(EHudGroup::Boss);
            Apart = Apart && Pl.Any && Co.Any && Bo.Any && !Overlap(Pl, Co) && !Overlap(Pl, Bo) && !Overlap(Co, Bo);
            // the boss's plate stays inside where the System's window stood, and
            // so over neither man (that window's own rule, above)
            Within = Within && Bo.X0 >= Was.X0 - 0.5f && Bo.X1 <= Was.X1 + 0.5f && Bo.Y0 >= Was.Y0 - 0.5f && Bo.Y1 <= Was.Y1 + 0.5f;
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
        }
        FHudState Rest = ComicWorst(99);
        Rest.SinceCombo = 10.f;
        Build(P, Rest, List);
        for (int t = 0; t < List.NumTexts; ++t) Legible = Legible && List.Texts[t].Height >= MinTextShare * P.ScreenH - 0.01f;
    }
    Check(NoNaN && Wound, "comic: every triangle is a number, wound one way, none degenerate");
    Check(AllIn && TextIn, "comic: every vertex and word is title-safe, and every word on its own plate");
    Check(Apart && Clear, "comic: the three corners keep apart, and nothing is drawn in the fight");
    Check(Within, "comic: the boss's plate stands inside where the System's window stood");
    Check(Legible && Lettered, "comic: no word under 1/36 of the screen; each edged, or black print on cream or gold");

    // every word against what is really behind it, over white and black
    {
        float Least = 1e9f;
        bool Room = true;
        for (const auto& Sh : Shapes)
            for (int k = 0; k < 4; ++k)
            {
                const FPage P = FPage::For(Sh[0], Sh[1]);
                FHudState S = ComicWorst(99, 0.5f);
                S.bRageReady = k % 2 == 1;
                S.Health = k >= 2 ? 0.25f : 0.9f;
                if (k == 3) S.Combo = 999;   // three digits, on the same plate
                Build(P, S, List);
                for (int t = 0; t < List.NumTexts; ++t)
                {
                    const FRect B = WordBox(List.Texts[t]);
                    FRect Caps = B;
                    if (List.Texts[t].Stroke == 0.f) { Caps.Y += 0.15f * B.H; Caps.H = 0.70f * B.H; }
                    const float C = Behind::Least(List, List.Texts[t].Colour, Caps, std::fmax(1.f, P.Px(1.f)));
                    if (C < 4.5f) std::printf("  comic word \"%s\" %.2f:1 at %gx%g\n", WordOf(List.Texts[t]), C, Sh[0], Sh[1]);
                    Least = std::fmin(Least, C);
                    for (int u = 0; u < t; ++u) Room = Room && !Overlap(BoxOf(B), BoxOf(WordBox(List.Texts[u])));
                }
            }
        std::printf("  comic: every word against what is behind it: %.2f:1 at the least\n", Least);
        Check(Least >= 4.5f && Room, "comic: every word is 4.5:1 against what is really behind it, and no two share a place");
    }

    // how much of the screen, and the room in the draw list
    {
        const FPage P = FPage::For(1920, 1080);
        Build(P, ComicWorst(99, 0.5f), List);
        float Back = 0.f, All = 0.f;
        Coverage(P, 3, Back, All);
        std::printf("  comic coverage at 1080p: %.1f %% the plates, %.1f %% everything\n", 100.f * Back, 100.f * All);
        Check(Back <= 0.08f, "comic: the plates take at most 8 % of the screen");
        FHudState S = ComicWorst(99, 0.5f);
        S.bRageReady = false;
        S.NumStreet = MaxStreetBars;
        for (int i = 0; i < MaxStreetBars; ++i) S.Street[i] = {400.f + 250.f * static_cast<float>(i), 900.f, 0.4f, 0.8f};
        S.NumWarn = MaxWarnRings;
        for (int i = 0; i < MaxWarnRings; ++i) S.Warn[i] = {400.f + 700.f * static_cast<float>(i), 1200.f, 200.f};
        Build(FPage::For(3840, 2160), S, List);
        std::printf("  comic worst case: %d triangles of %d\n", List.NumTris, MaxTris);
        Check(!List.bOverflow && List.NumTris * 4 <= MaxTris * 3, "comic: the worst case fits the draw list with room to spare");
    }

    // health is found first; the bars are parted; each is cut in eight
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = LayComic(P);
        bool First = true, Parted = true;
        for (int k = 0; k < 4; ++k)
        {
            const bool bReady = k % 2 == 1, bSliver = k >= 2;
            FHudState S = ComicWorst(0, 0.75f / RagePulseHz);
            S.Health = S.Ghost = bSliver ? 0.02f : 1.f;
            S.Stamina = S.Rage = S.Mana = S.BossHealth = 1.f;
            S.bRageReady = bReady;
            Build(P, S, List);
            float Size[4] = {};
            FBox Bars[4];
            for (int t = 0; t < List.NumTris; ++t)
            {
                const int b = ComicBarOf(P, L, List.Tris[t]);
                if (b < 0) continue;
                const FHudTri& T = List.Tris[t];
                if (T.Part == EHudPart::Fill) Size[b] += 0.5f * Cross(T.V[0].P, T.V[1].P, T.V[2].P);
                for (const FHudVert& V : T.V) Add(Bars[b], V.P);
            }
            float Pull[4] = {};
            for (int b = 0; b < 4; ++b)
                Pull[b] = 0.001f * Behind::Pull(List, {Bars[b].X0, Bars[b].Y0, Bars[b].X1 - Bars[b].X0, Bars[b].Y1 - Bars[b].Y0});
            for (int b = 1; b < 4; ++b) First = First && Size[b] > 0.f && (bSliver || Size[0] >= 3.f * Size[b]) && Pull[0] >= 1.15f * Pull[b];
            Parted = Parted && BarGap(P, L, 15) >= P.Px(4.f) - 0.01f;
            std::printf("  comic, what pulls the eye, his health %s%s: health %.0f, stamina %.0f, rage %.0f, MP %.0f (gap %.1f)\n",
                        bSliver ? "a sliver" : "full", bReady ? ", the finisher ready" : "", Pull[0], Pull[1], Pull[2], Pull[3], BarGap(P, L, 15));
        }
        Check(First, "comic: his health is three times any other bar, and pulls the eye the most, full or a sliver");
        Check(Parted, "comic: there is dark between any two bars of STATUS, 4 page px or more");
        FHudState S = ComicWorst(0, 0.f);
        Build(P, S, List);
        int Player = 0, Boss = 0;
        for (int t = 0; t < List.NumTris; ++t)
            if (List.Tris[t].Part == EHudPart::Cell)
            {
                Player += List.Tris[t].Group == EHudGroup::Player;
                Boss += List.Tris[t].Group == EHudGroup::Boss;
            }
        Check(Player == 2 * (Comic::Segments - 1) && Boss == Player && Comic::Segments == 8, "comic: each health bar is cut in eight");
    }

    // every bar against its trough, the trail against the health
    {
        const float Lime = Contrast(Colour::Lime, Colour::Trough), Cyan = Contrast(Colour::Cyan, Colour::Trough);
        const float Gold = Contrast(Colour::Gold, Colour::Trough), Pink = Contrast(Colour::Shadow, Colour::Trough);
        const float Gone = Contrast(Colour::Lime, Colour::Blood), Danger = Contrast(Colour::Health, Colour::Ice);
        const float Red = Contrast(Colour::Health, LerpColour(Colour::Trough, Colour::Blood, DangerTrough));
        std::printf("  comic contrast: health %.2f (%.2f in danger), stamina %.2f, rage %.2f, MP %.2f against the trough; the trail %.2f (%.2f in danger)\n",
                    Lime, Red, Cyan, Gold, Pink, Gone, Danger);
        Check(Lime >= 3.f && Red >= 3.f && Cyan >= 3.f && Gold >= 3.f && Pink >= 3.f && Gone >= 3.f && Danger >= 3.f,
              "comic: every bar is 3:1 against its trough, and the trail against the health");
    }

    // danger: lime and a cream line above 30 %; at and under it, the fill is
    // red, the gone is reddened, and the line round his panel turns danger's
    // and pulses
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = LayComic(P);
        bool Calm = true, Warns = true;
        float Lo = 1e9f, Hi = 0.f;
        for (int k = 0; k < 40; ++k)
        {
            for (bool bLow : {false, true})
            {
                FHudState S = ComicWorst(0, 0.05f * static_cast<float>(k));
                S.bBoss = false;
                S.Health = bLow ? 0.30f : 0.31f;
                Build(P, S, List);
                const FRgba Want = bLow ? Colour::Danger : Colour::Ice;
                int Edges = 0;
                for (int t = 0; t < List.NumTris; ++t)
                {
                    const FHudTri& T = List.Tris[t];
                    if (T.Group != EHudGroup::Player) continue;
                    if (T.Part == EHudPart::Edge)
                    {
                        ++Edges;
                        (bLow ? Warns : Calm) = (bLow ? Warns : Calm) && SameRgbLoose(T.V[0].C, Want);
                        if (bLow) { Lo = std::fmin(Lo, T.V[0].C.A); Hi = std::fmax(Hi, T.V[0].C.A); }
                    }
                    const int b = ComicBarOf(P, L, T);
                    if (b != 0) continue;
                    if (T.Part == EHudPart::Fill)
                        (bLow ? Warns : Calm) = (bLow ? Warns : Calm) && SameRgbLoose(T.V[0].C, bLow ? Colour::Health : Colour::Lime);
                    if (T.Part == EHudPart::Trough)
                        (bLow ? Warns : Calm) = (bLow ? Warns : Calm) && (bLow ? T.V[0].C.R > 2.f * Colour::Trough.R : SameRgbLoose(T.V[0].C, Colour::Trough));
                }
                (bLow ? Warns : Calm) = (bLow ? Warns : Calm) && Edges > 0;
            }
        }
        Check(Calm && Warns, "comic: at 30 % health or under, his health turns red and his panel is lined in danger; above, lime and cream");
        Check(Hi - Lo > 0.1f, "comic: ...and the line pulses");
    }

    // a refused press swells the stamina line in danger's colour, then it is
    // itself again; full rage is one gold block saying READY where five were;
    // the kits; his MP; the boss's wipe
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = LayComic(P);
        auto Line = [&](float Since, FRgba& Col) {
            FHudState S = ComicWorst(0, 0.f);
            S.Stamina = 0.05f;
            S.SinceDenied = Since;
            Build(P, S, List);
            FBox B;
            for (int t = 0; t < List.NumTris; ++t)
                if (List.Tris[t].Part == EHudPart::Trough && ComicBarOf(P, L, List.Tris[t]) == 1)
                {
                    for (const FHudVert& V : List.Tris[t].V) Add(B, V.P);
                    Col = List.Tris[t].V[0].C;
                }
            return B.Y1 - B.Y0;
        };
        FRgba C;
        const float Rest = Line(1000.f, C);
        bool bQuiet = SameRgbLoose(C, Colour::Trough) && Near(Rest, L.Stamina.H, 0.1f);
        const float Full = Line(0.f, C);
        const bool bBurns = SameRgbLoose(C, Colour::Danger) && Full > Rest + 2.f * P.Px(DeniedSwell) - 0.1f;
        const bool bRoom = BarGap(P, L, 7) >= P.Px(1.f);
        const bool bSettles = Near(Line(DeniedSeconds, C), Rest, 0.01f) && SameRgbLoose(C, Colour::Trough);
        if (!(bQuiet && bBurns && bRoom && bSettles))
            std::printf("  comic denied: quiet %d (%.1f, %.1f) burns %d (%.1f) room %d settles %d\n", bQuiet, Rest, L.Stamina.H, bBurns, Full, bRoom, bSettles);
        Check(bQuiet && bBurns && bRoom && bSettles, "comic: a refused press swells the stamina line in danger's colour, clear of the bars by it");

        bool Nearly = true, Ready = true;
        for (bool bLow : {false, true})
            for (bool bReady : {false, true})
            {
                FHudState S = ComicWorst(0, 0.05f);
                S.Health = bLow ? 0.25f : 0.9f;
                S.bRageReady = bReady;
                S.Rage = bReady ? 1.f : 0.999f;
                Build(P, S, List);
                int N = 0;
                float X0 = 1e9f, X1 = -1e9f, Weight = -1.f;
                bool Amber = true;
                for (int t = 0; t < List.NumTris; ++t)
                {
                    const FHudTri& T = List.Tris[t];
                    if (T.Part != EHudPart::Fill || ComicBarOf(P, L, T) != 2) continue;
                    ++N;
                    for (const FHudVert& V : T.V) { X0 = std::fmin(X0, V.P.X); X1 = std::fmax(X1, V.P.X); }
                    Amber = Amber && T.V[0].C.R > 2.f * T.V[0].C.G && T.V[0].C.G > T.V[0].C.B;
                    Weight = T.V[0].C.A;
                }
                const FHudText* Word = FindText(EHudText::Ready);
                if (!bReady) Nearly = Nearly && !Word && N == 2 * RageBlocks && Amber;
                else
                    Ready = Ready && Word && Word->Stroke == 0.f && N == 2 && Amber && Near(X0, L.Rage[0].X, P.Px(4.f))
                            && Near(X1, L.Rage[RageBlocks - 1].X + L.Rage[RageBlocks - 1].W, P.Px(4.f))
                            && Near(Weight, bLow ? ReadyDim : 1.f, 1e-5f);
            }
        Check(Nearly && Ready, "comic: full rage is one gold block saying READY where five were, dimmed in danger");

        bool Kits = true;
        for (int K = 0; K <= 3; ++K)
        {
            FHudState S;
            S.bComic = true;
            S.Kits = K;
            Build(P, S, List);
            int Tris = 0;
            for (int t = 0; t < List.NumTris; ++t)
            {
                if (List.Tris[t].Part != EHudPart::Kit) continue;
                ++Tris;
                for (const FHudVert& V : List.Tris[t].V)
                    Kits = Kits && V.P.X > P.Left() + P.Px(352.f) && V.P.X < P.Left() + P.Px(436.f) && V.P.Y > P.Top() && V.P.Y < L.Health.Y;
            }
            const FHudText* Word = FindText(EHudText::Kits);
            Kits = Kits && Tris == (K > 0 ? 6 : 0) && (K > 0 ? Word && Word->Value == K : !Word);
        }
        Check(Kits, "comic: carried kits show a cross and their count on their own tag; none, nothing");

        bool Mp = true;
        for (int Level : {1, SaudMenu::Ladder::MaxLevel})
        {
            const float Max = SaudFire::MaxMana + static_cast<float>(SaudMenu::Stats::LevelMana(Level));
            for (float M = 0.f; M <= Max; M += 1.f)
                for (bool bHawk : {false, true})
                {
                    FHudState S;
                    S.bComic = true;
                    S.bHawk = bHawk; S.Mana = M / Max; S.ManaPunch = SaudFire::ManaCost / Max;
                    Build(P, S, List);
                    int Whole = 0, Places = 0;
                    for (int t = 0; t < List.NumTris; ++t)
                    {
                        const FHudTri& T = List.Tris[t];
                        if (ComicBarOf(P, L, T) != 3) continue;
                        Whole += T.Part == EHudPart::Fill && SameRgbLoose(T.V[0].C, Colour::Shadow) && T.V[0].C.A >= 0.999f;
                        Places += T.Part == EHudPart::Trough;
                        for (const FHudVert& V : T.V) Mp = Mp && V.P.X < L.Player.X + L.Player.W && V.P.Y < L.Player.Y + L.Player.H;
                    }
                    const FHudText* Word = FindText(EHudText::Mana);
                    int Can = 0;
                    while (bHawk && SaudFire::Lit(true, M - static_cast<float>(Can) * SaudFire::ManaCost)) ++Can;
                    Mp = Mp && (bHawk ? Word && Whole == 2 * Can && Places == 2 * static_cast<int>(Max / SaudFire::ManaCost)
                                      : !Word && Whole == 0 && Places == 0);
                }
        }
        Check(Mp, "comic: with HAWK FIST, a bright pip for every punch he can still burn, a place for each he can hold; without it, none");

        float Was = -1.f, At10 = 0.f, At40 = 0.f;
        bool Grows = true, Cut = true, Honest = true;
        for (int k = 0; k <= 50; ++k)
        {
            const float Tb = 0.01f * static_cast<float>(k);
            FHudState S = ComicWorst(0, 0.f);
            S.BossSince = Tb;
            Build(P, S, List);
            FBox Plate;
            float Drawn = -1.f;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                if (T.Group != EHudGroup::Boss) continue;
                for (const FHudVert& V : T.V)
                {
                    if (T.Part == EHudPart::Panel) Add(Plate, V.P);
                    if (T.Part == EHudPart::Fill) Drawn = std::fmax(Drawn, V.P.X);
                }
            }
            const float Wd = Plate.Any ? Plate.X1 - L.Boss.X : 0.f;
            Grows = Grows && Wd >= Was - 1e-3f;
            Was = Wd;
            if (k == 10) At10 = Wd;
            if (k == 40) At40 = Wd;
            const bool bShown = FindText(EHudText::BossName) && FindText(EHudText::Title, EHudGroup::Boss, false);
            const bool bHidden = !FindText(EHudText::BossName) && !FindText(EHudText::Title, EHudGroup::Boss, false);
            Cut = Cut && (Tb < 0.20f - 1e-4f ? bHidden : (Tb > 0.20f + 1e-4f ? bShown : true));
            const float End = L.Boss.X + P.Px(Comic::BossBar.At(S.BossHealth, 0.f).X);
            const float Want = std::fmin(End, L.Boss.X + Wd);
            if (Drawn >= 0.f) Honest = Honest && std::fabs(Drawn - Want) <= 0.5f;
            else Honest = Honest && Want <= L.BossBar.X + P.Px(Comic::BossBar.TL.X - Comic::BossBar.BL.X) + 1.5f;
        }
        Check(Grows && At10 < 0.9f * L.Boss.W && At40 >= L.Boss.W - 0.5f, "comic: the boss's plate wipes open over 0.40 s and never closes");
        Check(Cut && Honest, "comic: his name cuts in at 0.20 s, and his bar is clipped as the plate opens, never squeezed");
    }

    // each bar in its own slot: Lime health, Cyan stamina, Gold rage, Shadow
    // MP, Health for the boss
    {
        const FPage P = FPage::For(1920, 1080);
        const FLayout L = LayComic(P);
        const char* const Keys[5] = {"Lime", "Cyan", "Gold", "Shadow", "Health"};
        const FRgba Own[5] = {{0.0f, 0.4f, 0.1f, 1.f}, {0.1f, 0.1f, 0.9f, 1.f}, {0.9f, 0.5f, 0.0f, 1.f}, {0.2f, 0.7f, 0.9f, 1.f}, {0.8f, 0.0f, 0.8f, 1.f}};
        FRgba WasC[5];
        bool bSlots = true;
        for (int i = 0; i < 5; ++i) bSlots = bSlots && PaletteSlot(Keys[i]);
        if (bSlots)
        {
            for (int i = 0; i < 5; ++i) { WasC[i] = *PaletteSlot(Keys[i]); *PaletteSlot(Keys[i]) = Own[i]; }
            FHudState S = ComicWorst(0, 0.f);
            S.Health = 0.9f;
            S.bRageReady = false;
            Build(P, S, List);
            int Seen[5] = {};
            bool Right = true;
            for (int t = 0; t < List.NumTris; ++t)
            {
                const FHudTri& T = List.Tris[t];
                if (T.Part != EHudPart::Fill || T.Group == EHudGroup::Street) continue;
                const int b = T.Group == EHudGroup::Boss ? 4 : ComicBarOf(P, L, T);
                if (b < 0) { Right = false; continue; }
                ++Seen[b];
                for (const FHudVert& V : T.V) Right = Right && SameRgb(V.C, Own[b]);
            }
            for (int i = 0; i < 5; ++i) *PaletteSlot(Keys[i]) = WasC[i];
            Check(Right && Seen[0] && Seen[1] && Seen[2] && Seen[3] && Seen[4],
                  "comic: health, stamina, rage, MP and the boss's bar are each drawn in their own slot: Lime, Cyan, Gold, Shadow, Health");
        }
        else Check(false, "comic: every bar's colour has a slot");
    }
}

// The HUD draws the LIVE palette, the one the game fills from
// DT_LookColors.csv (2026-10-03): a colour set through PaletteSlot is the
// colour drawn, every one of the fifteen has a slot, and the defaults are
// what the palette starts as. (Since 2026-11-19 each bar has its own slot:
// health, stamina and rage are drawn in Health, Ash and Gold; MP, since
// 2026-12-23, in Shadow, HAWK FIST's own pink.)
static void Palette()
{
    static FDrawList L;
    const FPage P = FPage::For(1920, 1080);
    const char* Names[] = {"Ink", "Bone", "Blood", "Ember", "Trough", "Ash", "Gold", "System", "Panel", "Shadow", "Danger", "Ice", "Health", "Lime", "Cyan"};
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
    // Ash, Gold and Shadow to four colours of their own and every fill of the
    // HUD is the one of the bar it is -- the player's health, his stamina, each
    // rage cell, each pip of his MP, the boss's bar and a street man's; and,
    // with the System, Danger and Ice set to three of their own, so is every
    // frame and edge: the two men's health in Ice, the stamina's in Ash, each
    // rage cell's in Gold, each pip's in Shadow, a street man's bar's in the
    // System, the boss's window in Danger and his WARNING heading in Danger
    {
        const FRgba Gr{0.0f, 0.4f, 0.1f, 1.f}, Bl{0.1f, 0.1f, 0.9f, 1.f}, Or{0.9f, 0.5f, 0.0f, 1.f};
        const FRgba Sy{0.8f, 0.0f, 0.8f, 1.f}, Dg{0.9f, 0.9f, 0.0f, 1.f}, Pk{0.2f, 0.7f, 0.9f, 1.f}, Cr{0.6f, 0.7f, 0.5f, 1.f};
        FHudState Mix = Worst(99, 0.5f);
        Mix.bRageReady = false;   // a full rage is one bar framed in Ice: Hud() has its own check for it
        Mix.NumStreet = 1;
        Mix.Street[0] = {400.f, 900.f, 0.4f, 0.8f};
        FRgba* const SH = PaletteSlot("Health"); FRgba* const SA = PaletteSlot("Ash"); FRgba* const SG = PaletteSlot("Gold");
        FRgba* const SS = PaletteSlot("System"); FRgba* const SD = PaletteSlot("Danger");
        FRgba* const SP = PaletteSlot("Shadow"); FRgba* const SI = PaletteSlot("Ice");
        const char* const BarsSay = "health, stamina, rage and MP are each drawn in their own slot: Health, Ash, Gold and Shadow; the boss's bar and a street man's in Health";
        const char* const FramesSay = "every frame and edge is drawn in its own slot: a man's health Ice, the stamina's Ash, a rage cell's Gold, a pip's Shadow, a street man's bar's the System, the boss's window and WARNING Danger";
        if (!SH || !SA || !SG || !SS || !SD || !SP || !SI)
        {
            Check(false, BarsSay);
            Check(false, FramesSay);
            return;
        }
        const FRgba WasH = *SH, WasA = *SA, WasG = *SG, WasS = *SS, WasD = *SD, WasP = *SP, WasI = *SI;
        *SH = Gr; *SA = Bl; *SG = Or; *SS = Sy; *SD = Dg; *SP = Pk; *SI = Cr;
        Build(P, Mix, L);
        const FLayout Ly = Lay(P);
        auto In = [](const FRect& R, float X, float Y) { return X >= R.X - 0.5f && X <= R.X + R.W + 0.5f && Y >= R.Y - 0.5f && Y <= R.Y + R.H + 0.5f; };
        const FRect Pip0 = PipRect(P, Ly, 8, 0), Pip7 = PipRect(P, Ly, 8, 7);
        const FRect Pips = {Pip0.X, Pip0.Y, Pip7.X + Pip7.W - Pip0.X, Pip0.H};
        int NHealth = 0, NStamina = 0, NRage = 0, NMana = 0, NBoss = 0, NStreet = 0;
        int NHealthFrames = 0, NStaminaFrame = 0, NRageFrame = 0, NManaFrame = 0, NStreetFrame = 0, NBossEdge = 0, NWarning = 0;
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
                else if (In(Pips, CX, CY)) { Want = &Pk; ++NMana; }
                else for (int i = 0; i < RageBlocks; ++i) if (In(Ly.Rage[i], CX, CY)) { Want = &Or; ++NRage; }
                for (const FHudVert& V : T.V) bBars = bBars && Want && SameRgb(V.C, *Want);
                continue;
            }
            // the frames and edges: RGB only (a frame carries an alpha of its own, a window's glow fades to 0)
            if (T.Part == EHudPart::Keyline)
            {
                if (T.Group == EHudGroup::Street) { Want = &Sy; ++NStreetFrame; }
                else if (T.Group == EHudGroup::Boss || In(Ly.Health, CX, CY)) { Want = &Cr; ++NHealthFrames; }
                else if (In(Ly.Stamina, CX, CY)) { Want = &Bl; ++NStaminaFrame; }
                else if (In(Pips, CX, CY)) { Want = &Pk; ++NManaFrame; }
                else for (int i = 0; i < RageBlocks; ++i) if (In(Ly.Rage[i], CX, CY)) { Want = &Or; ++NRageFrame; }
                bFrames = bFrames && Want;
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
        *SH = WasH; *SA = WasA; *SG = WasG; *SS = WasS; *SD = WasD; *SP = WasP; *SI = WasI;
        std::printf("  fills by bar: health %d, stamina %d, rage %d, MP %d, boss %d, street %d triangles\n", NHealth, NStamina, NRage, NMana, NBoss, NStreet);
        std::printf("  frames and edges: health %d, stamina %d, rage %d, MP %d, street %d, boss window %d triangles, %d WARNING heading\n",
                    NHealthFrames, NStaminaFrame, NRageFrame, NManaFrame, NStreetFrame, NBossEdge, NWarning);
        Check(bBars && NHealth > 0 && NStamina > 0 && NRage >= 2 * RageBlocks && NMana > 0 && NBoss > 0 && NStreet > 0, BarsSay);
        Check(bFrames && NHealthFrames == 4 && NStaminaFrame > 0 && NRageFrame >= 2 * RageBlocks && NManaFrame > 0 && NStreetFrame > 0
              && NBossEdge > 0 && NWarning == 1, FramesSay);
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
    ComicHud();
    Palette();
    if (Fails) { std::printf("%d anime check(s) failed\n", Fails); return 1; }
    std::printf("all anime checks passed\n");
    return 0;
}
