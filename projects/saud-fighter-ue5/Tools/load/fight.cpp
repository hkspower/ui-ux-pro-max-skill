/**
 * The load test of the fight's own maths, without the engine.
 *
 *   fight VERDICTS [--timed]
 *
 * Built and run by run.sh, which first writes numbers.h from the project
 * (fight_numbers.py). Three parts:
 *
 *   waves        every wave of the prologue, the story and the monkey island,
 *                one at a time, at 60 frames a second, until all are down, with
 *                the men beaten before it still in the world
 *   crowds       13, 28, 48 and 100 men, replaced as they fall
 *   frame rates  every wave again at 60, 30, 20, 15 and 10 frames a second, and
 *                at 60 with one 0.2 s frame each second
 *
 * A wave's frames are never quite alike (RunWave): perfectly steady ones find
 * the same places in every blow's window, and can miss a loss or make one total.
 *
 * Called as the engine's classes call them: the engine-free functions in
 * Source/SaudFighter/Combat/Saud*.h. Copied by hand from the classes: the order
 * of a frame and the logic round those calls (over each function below is the
 * name of the one it copies; fight_numbers.py refuses to build the fight when
 * one of those that decide a verdict has changed). Stood in for: Saud's pad,
 * movement and capsules, the animation's pose, the ground. Not here at all: drawing, sound, physics,
 * the engine's own animation. So this is a floor under the frame, not the frame.
 */
#include "HarnessTypes.h"
#include "../../Source/SaudFighter/Combat/SaudAnime.h"
#include "../../Source/SaudFighter/Combat/SaudArena.h"
#include "../../Source/SaudFighter/Combat/SaudBrain.h"
#include "../../Source/SaudFighter/Combat/SaudCamera.h"
#include "../../Source/SaudFighter/Combat/SaudFeel.h"
#include "../../Source/SaudFighter/Combat/SaudFire.h"
#include "../../Source/SaudFighter/Combat/SaudIK.h"
#include "../../Source/SaudFighter/Combat/SaudLight.h"
#include "../../Source/SaudFighter/Combat/SaudMix.h"
#include "../../Source/SaudFighter/Combat/SaudPlants.h"
#include "../../Source/SaudFighter/Combat/SaudStances.h"
#include "../../Source/SaudFighter/Combat/SaudSteer.h"
#include "../../Source/SaudFighter/Combat/SaudStrikes.h"
#include "../../Source/SaudFighter/Combat/SaudSystem.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

using namespace SaudBrain;      // SIdle..SDead, EIntent, EAfter and the read
using SaudFeel::EClip;
using SaudSteer::ETurn;

// ================================================================ the numbers

const FVector Up(0.0, 0.0, 1.0);

/** The bands a style throws from (ERangeBand), as bits. */
enum EBand { Close = 1, Mid = 2, Long = 4, Out = 8 };
enum EBlowRow { Jab, Cross, Hook, Kick, Knee, Special, Uppercut, Elbow, LowKick, NumBlows };

/** A row of Content/Data/DT_Attacks.csv. */
struct FBlowDef
{
    const char* Row;
    float Damage, Startup, Active, Recovery, Reach, Lateral, Push, Stamina;
    bool bPunch, bHeavy, bMultiHit;  // bPunch: the Box family, the one HAWK FIST lights
    float Total() const { return Startup + Active + Recovery; }
};

struct FComboDef { int Blows[3]; int Num; float Weight; };

/** A fighter's row and the style build_data_assets.py makes of it. */
struct FStyle
{
    const char* Row;                // his motion set's name too
    float Health, Power, Speed;
    bool bBoss;
    float Range, Discipline, Reset, BounceRate, BounceCm, Circle, Switch, Interval, Jitter;
    int MaxCombo;
    float Guard;
    bool bGuardsWhileAdvancing;
    float Reaction, Slip, Punish, Respect, Counter, PushScale;
    EAfter After;
    float Weight[NumBlows];         // 0 for a blow he has not
    int Bands[NumBlows];
    float Opens[NumBlows];
    FComboDef Combos[4];
    int NumCombos;
};

/** One wave of Content/Data, and the beaten men in the world when it starts. */
struct FWaveSpec
{
    const char* Stage;
    int Place;                      // 0 the prologue, 1 the story, 2 the monkey island
    int Wave, Num, Kinds[8], Tier, DeadNear, DeadFar;
    bool bInside;                   // the near dead lie where they fell, not pulled to the rim
};

#include "numbers.h"

constexpr int NumSets = NumStyles + 1;          // Saud's is 0, a style's is its index + 1

// stand-ins for what is the engine's or the level's, not the fight's
constexpr float HalfHeight = 88.f;              // ACharacter's own capsule: the code sets no height
constexpr float CapsuleRadius = 34.f;           // its radius; SaudArena::BodyRadius widens one man's
constexpr float Pi = 3.14159265f;
constexpr float WorldRing = 37000.f;            // where the other districts are, cm: only "far"
constexpr int FiresNear = 27;                   // fires the light picker is given

// ================================================================ the stopwatch and the dice

/** Milliseconds of one frame: Lap counts the time since the last mark, Skip
    drops it (what stands in for the engine). */
struct FStopwatch
{
    using FClock = std::chrono::steady_clock;
    FClock::time_point Last;
    double Ms = 0.0;

    void Start() { Ms = 0.0; Last = FClock::now(); }
    void Lap()
    {
        const FClock::time_point Now = FClock::now();
        Ms += std::chrono::duration<double, std::milli>(Now - Last).count();
        Last = Now;
    }
    void Skip() { Last = FClock::now(); }
};

/** The same rolls every run for the same seed. */
struct FDice
{
    unsigned State = 1;
    float Roll()        // 0 to under 1
    {
        State ^= State << 13;
        State ^= State >> 17;
        State ^= State << 5;
        return static_cast<float>(State >> 8) / 16777216.f;
    }
    float Between(float A, float B) { return A + (B - A) * Roll(); }
    int Whole(int A, int B) { return std::min(B, A + static_cast<int>(Roll() * static_cast<float>(B - A + 1))); }
};

/** Keeps the compiler from dropping a value the game would hand to a material. */
static volatile float Sink = 0.f;

// ================================================================ one man

/** A pose as it is drawn, in his mesh's own frame (cm, X his facing, Y his
    right, Z up). The stances are all written at Saud's size, so here a scale on
    the mesh makes each man his own; in the game each has a mesh of his size. */
struct FPose
{
    SaudStances::FJoints J;
    FVector Elbow[2], Hand[2], Knuckles[2];

    /** Do(P) for every joint. */
    template <typename FDo> void Each(FDo Do)
    {
        Do(J.Pelvis); Do(J.Neck); Do(J.Head);
        for (FVector& P : J.Spine) Do(P);
        for (int S = 0; S < 2; ++S)
        {
            Do(J.Hip[S]); Do(J.Knee[S]); Do(J.Ankle[S]); Do(J.Ball[S]);
            Do(J.Shoulder[S]); Do(Elbow[S]); Do(Hand[S]); Do(Knuckles[S]);
        }
    }
};

/** What USaudMotionComponent, USaudMotionAnimInstance and its proxy keep for
    one man between frames. */
struct FBody
{
    // the clip
    SaudFeel::FTurnHold TurnHold;
    EClip Shown = EClip::Guard;
    bool bShown = false;
    int PlayingName = -1, PlayingSerial = 0;
    SaudIK::FCrossfade Fade;
    double Clock = 0.0;
    // the game thread's
    SaudIK::FLean Lean;
    SaudIK::FShove Shove;
    float AirTime = 0.f, ShuffleSeconds = 0.f;
    SaudIK::FStrikeTrack Track;
    SaudIK::FStrike Strike;
    SaudIK::FRamp StrikeGuarded;
    int Victim = -1;
    FVector StrikeMark, StrikeLow;
    SaudIK::FBlockTrack Block;
    int BlockMan = -1, BlockRow = -1, BlockSide = 0;
    float BlockClock = 0.f;
    bool bBlockHigh = false;
    FVector BlockMeet;
    SaudIK::FRamp Guard[2];
    SaudIK::FTurn Turn;
    float LastYaw = 0.f;
    FVector LastAt;
    bool bTurnKnown = false;
    int LookAt = -1;
    bool bLookAtThreat = false;
    const SaudStances::FStance* Stance = nullptr;
    // the worker threads'
    SaudIK::FFeetState Feet;
    SaudIK::FPostureState Posture;
    SaudIK::FGate Gate;
    SaudIK::FFootTrack Heel[2], Ball[2];
    double LastClock = -1.0, DrawnClock = 0.0;
    bool bDrawn = false;
};

/** What the game thread hands the worker threads for one man (FSaudIKFrame). */
struct FHandover
{
    double Clock = 0.0;
    bool bFeetWanted = false, bHoldFeet = false, bSettleFeet = false, bTeleported = false, bStopping = false;
    float ReleaseSeconds = 0.f, StepSeconds = 0.f;
    FVector Velocity;
    float ClipDown[2] = { -1.f, -1.f };
    FVector LeanAxis;
    float LeanDegrees = 0.f;
    int StrikeLeg = -1;
    FVector TraceAt[2][2];                      // where the heel and the ball of each foot are traced
    SaudIK::FGroundPoint Ground[2][2];
    SaudIK::ETip StrikeTip = SaudIK::ETip::None;
    int StrikeSide = 0;
    FVector StrikeMark, StrikeLow;
    float StrikeSkin = 0.f, StrikeAlpha = 0.f;
    bool bBlockHigh = false;
    int BlockSide = 0;
    FVector BlockMeet;
    float BlockAlpha = 0.f;
    float HipsYaw = 0.f, ChainYaw[SaudIK::ChainBones] = {}, ChainPitch[SaudIK::ChainBones] = {};
    FVector ChainAxis[SaudIK::ChainBones];
    bool bChain = false;
    float GuardAlpha[2] = { 0.f, 0.f };
    bool bPosture = false, bPostureTwist = false;
    float Gait = 0.f, Stand = 0.f;
};

struct FMan
{
    // who he is
    const FStyle* Style = nullptr;              // none: Saud
    const char* Set = "Saud";
    int SetId = 0;
    float Size = 1.f, MaxHealth = SaudHealth, Power = 1.f, RunSpeed = SaudSpeed;
    FVector Arena;                              // the middle of the circle he is kept in
    bool bInSight = true;                       // a dead man of another district is ticked and not drawn
    bool bPhaseTwo = false;                     // stronger at half health, and hard to knock down

    // AFighterBase
    FVector At, Velocity, Facing = FVector(1.0, 0.0, 0.0);
    FVector Input, Launch;                      // what he asked of the movement this frame
    bool bLaunched = false;
    float AirLeft = 0.f;
    int State = SIdle;
    bool bBlocking = false, bFree = false, bBlockGiveHeavy = false, bLastHitHeavy = false, bParriedReel = false;
    float Health = SaudHealth, Stamina = StaminaMax, MaxStamina = StaminaMax;
    int Row = -1;                               // the strike he is in
    float Elapsed = 0.f;
    std::vector<int> HitThisSwing;
    bool bLiveSwing = false, bPastWindow = false;    // did a frame fall inside this swing's window
    float Stun = 0.f, Down = 0.f, Invulnerable = 0.f, ParryWindow = 0.f, GettingUp = 0.f;
    float BlockGive = 0.f, ParryShow = 0.f, Flash = 0.f, FlashShown = 0.f, Dash = 0.f;
    int LastHitRow = -1, MotionSerial = 0;
    SaudSteer::FTurnState Loco;
    bool bEnraged = false;

    // UFightStyleComponent
    float Cooldown = 0.f, ResetLeft = 0.f, AfterLeft = 0.f, ComboHold = 0.f, AcquireLeft = 0.f, SlipLeft = 0.f;
    float GuardRollLeft = 0.f, GuardRoll = 1.f, OffenceRoll = 1.f, Haste = 1.f;
    float CircleLeft = 0.f, CircleWay = 1.f, BouncePhase = 0.f, AfterDistance = 0.f;
    float Distance = 0.f;
    int Band = Out, Fastest = -1, BlockedInARow = 0, ComboLeft = 0, ComboPick = -1, ComboIndex = 0;
    EIntent Intent = EIntent::Free;
    FVector SlipWay;
    bool bWasAttacking = false, bSwingPending = false, bSlippedThisSwing = false, bPressedThisStun = false;
    bool bFlankHold = false, bRoleSteering = false;
    bool bThinks = false, bWalks = false;       // this frame: his own to decide, his feet to move
    int Blocker = -1;                           // the teammate on his line to Saud, this frame

    // AWaveDirector::AssignCrowdRoles
    bool bHasRole = false;
    float RoleAt = 0.f, RoleOut = 0.f;

    // ASaudHUD's mark on him
    float SinceHurt = 1000.f, HudHealth = -1.f;
    SaudHud::FGhost Ghost;

    // the motion
    FBody Body;
    FHandover Hand;
    FPose Pose;
};

static bool IsAlive(const FMan& M) { return M.State != SDead; }
static bool IsBusy(const FMan& M) { return M.State == SAttack || M.State == SHit || M.State == SDown || M.State == SDead; }
static bool CanBeStruck(const FMan& M) { return IsAlive(M) && M.State != SDown && M.Invulnerable <= 0.f; }

/** The mesh's transform: his feet on the ground under the capsule. */
static SaudIK::FBasis MeshOf(const FMan& M)
{
    SaudIK::FBasis B;
    B.Origin = M.At - FVector(0.0, 0.0, HalfHeight);
    B.X = M.Facing;
    B.Y = FVector(-M.Facing.Y, M.Facing.X, 0.0);
    B.Z = Up;
    B.Scale = M.Size;
    return B;
}

/** GetSocketLocation: a joint of the pose he was last drawn in, where he is now. */
static FVector Socket(const FMan& M, const FVector& Joint) { return SaudIK::ToWorld(MeshOf(M), Joint); }

static const FVector& BoneAt(const FMan& M, SaudIK::EMarkBone Bone)
{
    return Bone == SaudIK::EMarkBone::Head ? M.Pose.J.Head
         : Bone == SaudIK::EMarkBone::Spine02 ? M.Pose.J.Spine[1] : M.Pose.J.Spine[2];
}

/** The joint a limb is thrown from: the upper arm's or the thigh's. */
static FVector LimbRoot(const FMan& M, SaudIK::ELimb Limb, char Side)
{
    const int S = Side == 'r' ? 1 : 0;
    return Socket(M, Limb == SaudIK::ELimb::Arm ? M.Pose.J.Shoulder[S] : M.Pose.J.Hip[S]);
}

// ================================================================ the clips

/** Every set's clips, found once as USaudMotionComponent::Find finds them: his
    own set, then the street men's, then Saud's; Saud borrows from nobody. A
    clip is its row in SaudPlants. */
struct FClipBook
{
    static constexpr int NumClips = SaudPlants::NumClips;
    static constexpr int NumPicks = static_cast<int>(EClip::HitLeg) + 1;

    const SaudPlants::FClip* Plants[NumClips];
    bool bTurns[NumClips] = {}, bGait[NumClips] = {}, bStand[NumClips] = {};
    float TurnYaw[NumClips] = {};
    int TurnDone[NumClips] = {};
    int Of[NumSets][NumPicks];                  // -1: neither his nor borrowed
    int OfBlow[NumSets][NumBlows];

    static const char* SetName(int Set) { return Set == 0 ? "Saud" : Styles[Set - 1].Row; }

    static int Find(int Set, const char* Name)
    {
        const std::string Own = SetName(Set);
        const bool bCreature = Own == "Monkey" || Own == "Gorilla";     // another skeleton
        for (const char* From : { SetName(Set), "Street", "Saud" })
        {
            const std::string Whole = std::string("A_") + From + "_" + Name;
            if (const SaudPlants::FClip* C = SaudPlants::Find(Whole.c_str())) return static_cast<int>(C - SaudPlants::Clips);
            if (Set == 0 || bCreature) break;
        }
        return -1;
    }

    FClipBook()
    {
        for (int I = 0; I < NumClips; ++I)
        {
            const std::string Name = SaudPlants::Clips[I].Name;
            Plants[I] = &SaudPlants::Clips[I];
            bGait[I] = Name.find("_Mocap_") != std::string::npos;
            bStand[I] = Name.size() > 6 && Name.compare(Name.size() - 6, 6, "_Stand") == 0;
        }
        for (int Set = 0; Set < NumSets; ++Set)
        {
            for (int P = 0; P < NumPicks; ++P)
            {
                const EClip C = static_cast<EClip>(P);
                const int I = Of[Set][P] = Find(Set, SaudFeel::ClipSuffix(C));
                if (I < 0 || !SaudFeel::IsTurnClip(C)) continue;
                bTurns[I] = true;
                TurnYaw[I] = SaudFeel::TurnStartYaw(C);
                TurnDone[I] = SaudFeel::TurnDoneBefore(C);
            }
            for (int B = 0; B < NumBlows; ++B) OfBlow[Set][B] = Find(Set, BlowTable[B].Row);
        }
    }
};

// ================================================================ the fight

static SaudHud::FDrawList HudList;              // big, and the game's own are members too
static SaudSystem::FSysList SysList;
static SaudSystem::FModel System;

/** One blow that landed, for what hears of it after (USaudFeelSubsystem::OnBlow). */
struct FBlowEvent
{
    int Victim, Attacker, Row;
    bool bBlocked, bParried, bKnockdown, bBurning, bDying;
    FVector At;
};

/** What a run saw, for the pass rules. */
struct FCounts
{
    int MostSwinging = 0, MostBehind = 0, MostBars = 0, Overflows = 0;
    int BadNumbers = 0, OutOfArena = 0, Beaten = 0, SaudDown = 0;
    double FurthestOut = 0.0;
    long long Came[NumBlows] = {}, Lost[NumBlows] = {};     // swings past their window; those no frame fell inside

    void Add(const FCounts& O)
    {
        MostSwinging = std::max(MostSwinging, O.MostSwinging);
        MostBehind = std::max(MostBehind, O.MostBehind);
        MostBars = std::max(MostBars, O.MostBars);
        Overflows += O.Overflows;
        BadNumbers += O.BadNumbers;
        OutOfArena += O.OutOfArena;
        Beaten += O.Beaten;
        SaudDown += O.SaudDown;
        FurthestOut = std::fmax(FurthestOut, O.FurthestOut);
        for (int B = 0; B < NumBlows; ++B)
        {
            Came[B] += O.Came[B];
            Lost[B] += O.Lost[B];
        }
    }
};

struct FFight
{
    FClipBook Book;
    FDice Dice;
    FStopwatch Watch;
    FCounts Count;
    std::vector<FMan> Men;                      // Saud first; then the living and the dead, in no order
    std::vector<int> Holders;                   // who has an attack token
    std::vector<int> Beaten;                    // enemies who died this frame
    std::vector<FBlowEvent> Blows;
    FVector Centre = FVector(26163.0, 26163.0, 0.0);    // a district's middle, out in the world as the real ones are
    FVector Districts[NumDistricts];
    int NextMan = 0;
    bool bCrowd = false, bHawkSpent = false;

    // lists used again every frame, so a frame allocates nothing here
    std::vector<int> Live, Roles, Whose;
    std::vector<FVector> Spots;
    std::vector<SaudIK::FLookCandidate> Looks;
    std::vector<SaudIK::FBlowSeen> Seen;

    // Saud's own (ASaudCharacter)
    float Mana = SaudFire::MaxMana, Rage = 0.f, ComboLeft = 0.f;
    int Combo = 0;
    bool bBurning = false;
    SaudFire::FState Fire;
    SaudCamera::FState Cam;
    SaudCamera::FView View;
    float Arm = 0.f, Fades[2] = { 0.f, 0.f };
    FVector Eye, EyeFwd = FVector(1.0, 0.0, 0.0), EyeRight = FVector(0.0, 1.0, 0.0), EyeUp = FVector(0.0, 0.0, 1.0);

    // his pad (made up)
    FVector Push;                               // where he pushes the stick, in the world
    float PadWait = .5f, PadGuard = 0.f, PadTime = 0.f, LookX = 0.f;
    int PadChain = 0, PadStep = 0, PadRolledFor = -1, PadRolledSerial = -1, PadPressedSerial = -1;
    SaudStrikes::FChain PadCombo;               // ASaudCharacter::Chain: which blow a press throws
    SaudStrikes::FKept Kept;                    // a press made mid-swing, thrown when he is free
    bool bLastManSlowed = false;                // AWaveDirector: the slow motion, once a wave
    int Denials = 0, LastDenials = 0;           // ASaudCharacter: strikes refused for want of stamina
    float SinceDenied = 1000.f;

    // once for the game
    SaudFeel::FState Feel;
    SaudAnime::FState Look;
    SaudAnime::Power::FPower Power;
    SaudAnime::SystemFx::FEvents SysFx;
    SaudAnime::SystemFx::FTrail Trail;
    int TrailSerial = -1;
    SaudMix::FDip Dip;
    float RealClock = 0.f, LightClock = 0.f;
    FVector Fires[FiresNear];
    float FireDist[FiresNear] = {};
    bool bFireWas[FiresNear] = {}, bFireCasts[FiresNear] = {};

    // the HUD's
    SaudHud::FPage Page = SaudHud::FPage::For(1920.f, 1080.f);
    SaudHud::FGhost PlayerGhost, BossGhost;
    int BossMan = -1, LastCombo = 0;
    float SinceCombo = 1000.f, BossFoundAt = 0.f;

    // ------------------------------------------------------------ setting up

    /** A wave (Kinds) with the beaten men before it (Near, Far), or a crowd. */
    FFight(const std::vector<int>& Kinds, int Tier, const std::vector<int>& Near, const std::vector<int>& Far,
           bool bInside, bool bInCrowd, unsigned Seed) : bCrowd(bInCrowd)
    {
        Dice.State = Seed * 2654435761u + 1u;
        if (Dice.State == 0) Dice.State = 1;
        System = SaudSystem::FModel();          // the game's one window queue, fresh for each fight
        for (int I = 0; I < NumDistricts; ++I)
        {
            const float A = Pi * .25f + 2.f * Pi * static_cast<float>(I) / NumDistricts;
            Districts[I] = FVector(WorldRing * std::cos(A), WorldRing * std::sin(A), 0.0);
        }
        const int Num = static_cast<int>(Kinds.size());
        Men.resize(1 + Kinds.size() + Near.size() + Far.size());
        FMan& Saud = Men[0];
        Saud.Arena = Centre;
        Saud.At = Centre;
        Settle(Saud);
        NextMan = Num;
        for (int I = 0; I < Num; ++I) Enter(1 + I, 360.f * static_cast<float>(I) / static_cast<float>(Num), Kinds[static_cast<size_t>(I)], Tier);
        int Index = 1 + Num;
        for (size_t I = 0; I < Near.size(); ++I) LayDead(Index++, static_cast<int>(I), Near[I], true, bInside);
        for (size_t I = 0; I < Far.size(); ++I) LayDead(Index++, static_cast<int>(I), Far[I], false, false);
        for (int I = 0; I < FiresNear; ++I)
        {
            const float A = 2.4f * static_cast<float>(I), R = 700.f + 130.f * static_cast<float>(I);
            Fires[I] = Centre + FVector(R * std::cos(A), R * std::sin(A), 240.0);
        }
        System.SetQuestOpen(true);
        System.QuestShow = 1.f;
        SaudSystem::Put(System.Quest.Title, 40, "QUEST");
        SaudSystem::Put(System.Quest.Head, 64, "FIND THE WAY UP");
        SaudSystem::Put(System.Quest.Status, 24, "IN PROGRESS");
    }

    /** A man set down where he is: the pose he is first drawn in. */
    void Settle(FMan& M)
    {
        M.At.Z = GroundZ(M.At.X, M.At.Y) + HalfHeight;
        M.Body.Stance = SaudIK::StanceFor(M.Set);
        M.Body.ShuffleSeconds = SaudIK::ShuffleFor(M.Set);
        MakePose(M);
    }

    /** AWaveDirector::SpawnFighter, on the ring round the fight. */
    void Enter(int Index, float Degrees, int Which, int Tier)
    {
        FMan M;
        BeOf(M, Which, Tier);
        const float A = FMath::DegreesToRadians(Degrees + Dice.Between(-18.f, 18.f));
        M.Arena = Centre;
        M.At = Centre + FVector(SpawnRing * std::cos(A), SpawnRing * std::sin(A), 0.0);
        M.Facing = SaudArena::Direction(M.At, Men[0].At, FVector(1.0, 0.0, 0.0));
        M.CircleWay = Dice.Roll() < .5f ? 1.f : -1.f;       // UFightStyleComponent::BeginPlay
        M.Cooldown = Dice.Between(FirstCooldownLow, FirstCooldownHigh);
        Settle(M);
        Men[static_cast<size_t>(Index)] = M;

        // nobody goes on looking at, or striking, the man this place was
        FBody& S = Men[0].Body;
        if (S.Victim == Index) S.Victim = -1;
        if (S.LookAt == Index) S.LookAt = -1;
        if (S.BlockMan == Index) S.BlockMan = -1;
        if (BossMan == Index) BossMan = -1;
        Holders.erase(std::remove(Holders.begin(), Holders.end(), Index), Holders.end());
    }

    /** AEnemyFighter::ConfigureFromDefinition, on Pro (a new profile's). */
    static void BeOf(FMan& M, int Which, int Tier)
    {
        const FStyle& S = Styles[Which];
        const float TierBoost = 1.f + static_cast<float>(Tier) * TierStep;
        M.Style = &S;
        M.Set = S.Row;
        M.SetId = Which + 1;
        M.Health = M.MaxHealth = std::max(1.f, std::round(S.Health * TierBoost * DifficultyHealth));
        M.Power = S.Power * TierBoost * DifficultyDamage;
        M.RunSpeed = S.Speed;
        M.Stamina = M.MaxStamina = EnemyStamina;
        M.bPhaseTwo = S.bBoss && SaudBrain::HasPhaseTwo(S.Row);
    }

    /** A man beaten before this wave. None is ever taken away: OnDeath makes
        him dead and collisionless, and nothing destroys him. This district's
        have been pulled to the new circle's rim (ApplyArenaBounds); a monkey
        clearing's lie inside it; the others are in their own districts, out of
        sight: ticked, not drawn. */
    void LayDead(int Index, int Nth, int Which, bool bNear, bool bInside)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        BeOf(M, Which, 0);
        M.State = SDead;
        M.Health = 0.f;
        M.LastHitRow = Cross;
        M.bInSight = bNear;
        M.Arena = bNear ? Centre : Districts[1 + Nth % (NumDistricts - 1)];
        const float A = 2.4f * static_cast<float>(Nth), R = bInside ? 350.f + 60.f * static_cast<float>(Nth % 8) : ArenaRadius;
        M.At = M.Arena + FVector(R * std::cos(A), R * std::sin(A), 0.0);
        Settle(M);
    }

    // ============================================================ what stands in for the engine: never timed

    /** The ground: a few centimetres up and down, two degrees at the steepest. */
    static double GroundZ(double X, double Y) { return 3.0 * std::sin(X * .011) + 2.0 * std::cos(Y * .017); }
    static FVector GroundNormal(double X, double Y)
    {
        return FVector(-.033 * std::cos(X * .011), .034 * std::sin(Y * .017), 1.0).GetSafeNormal();
    }

    /** The nearest man alive to Saud; or the nearest on his feet. */
    int NearestEnemy(bool bStanding = false) const
    {
        int Best = -1;
        float BestGap = std::numeric_limits<float>::max();
        for (size_t I = 1; I < Men.size(); ++I)
        {
            const float Gap = SaudArena::Flat(Men[I].At - Men[0].At);
            if (IsAlive(Men[I]) && (!bStanding || Men[I].State != SDown) && Gap < BestGap)
            {
                BestGap = Gap;
                Best = static_cast<int>(I);
            }
        }
        return Best;
    }

    static constexpr SaudStrikes::EPress P = SaudStrikes::EPress::Punch, K = SaudStrikes::EPress::Kick,
                                         E = SaudStrikes::EPress::None;
    static constexpr SaudStrikes::EPress Chains[4][5] = { { P, P, P, P, E }, { P, P, K, E, E }, { P, P, P, K, E },
                                                          { K, E, E, E, E } };

    void NextPress()
    {
        if (Chains[PadChain][++PadStep] == E)
        {
            PadChain = Dice.Whole(0, 3);
            PadStep = 0;
            PadWait = Dice.Between(.1f, .4f);
        }
    }

    /** The row a press throws at a man Gap away, as SaudStrikes names it. */
    static int BlowOf(SaudStrikes::EPress Button, SaudStrikes::FChain& Chain, float Gap)
    {
        static const int Rows[] = { Jab, Cross, Hook, Uppercut, Elbow, Kick, LowKick, Knee };   // EMove's order
        const SaudStrikes::EMove Move = Button == SaudStrikes::EPress::Kick
            ? SaudStrikes::Kick(Chain, Gap) : SaudStrikes::Punch(Chain, Gap, ComboWindow);
        return Rows[static_cast<int>(Move)];
    }

    /** ASaudCharacter::ThrowStrike, the man already faced. */
    bool ThrowStrike(SaudStrikes::EPress Button, float Gap) { return StartAttack(0, BlowOf(Button, PadCombo, Gap)); }

    /** ASaudCharacter::Tick after Super: the combo's window runs down, and a
        press kept through the swing goes. */
    void TickStrikes(float Dt)
    {
        FMan& S = Men[0];
        SaudStrikes::Tick(PadCombo, Dt);
        const SaudStrikes::EBody Body = S.State == SAttack ? SaudStrikes::EBody::Swinging
            : IsBusy(S) || S.State == SDash ? SaudStrikes::EBody::Unable : SaudStrikes::EBody::Free;
        switch (SaudStrikes::OnTick(Kept, Body))
        {
            case SaudStrikes::EDo::Throw:
            {
                const SaudStrikes::EPress Button = Kept.Press;
                Kept = SaudStrikes::FKept();
                int Near = NearestEnemy(true);
                if (Near < 0) Near = NearestEnemy(false);
                float Gap = std::numeric_limits<float>::max();
                if (Near >= 0)
                {
                    const FVector Him = Men[static_cast<size_t>(Near)].At;
                    Gap = SaudArena::Flat(Him - S.At);
                    FaceTowards(S, Him);
                }
                ThrowStrike(Button, Gap);
                break;
            }
            case SaudStrikes::EDo::Drop:
                Kept = SaudStrikes::FKept();
                break;
            default:
                break;
        }
    }

    /** The player: he goes for the nearest man on his feet and presses punch and
        kick in chains, half the time before the last blow is over, takes most of
        the blows he sees coming on his guard, steps out of some, and lets his
        rage go when it is full. */
    void PlayPad(float Dt)
    {
        FMan& S = Men[0];
        PadTime += Dt;
        PadWait -= Dt;
        PadGuard -= Dt;
        Push = FVector::ZeroVector;
        LookX = std::fmod(PadTime, 9.f) < .6f ? .5f : 0.f;      // the camera nudged now and then
        if (S.bBlocking && PadGuard <= 0.f)
        {
            S.bBlocking = false;
            PadWait = 0.f;              // and straight back at him
        }
        if (S.State == SAttack && Kept.Press == E && PadPressedSerial != S.MotionSerial)
        {
            PadPressedSerial = S.MotionSerial;      // one thought a swing
            if (Dice.Roll() < .5f)
            {
                Kept.Press = Chains[PadChain][PadStep];
                NextPress();
            }
        }
        if (IsBusy(S) || S.State == SDash) return;

        // a blow coming: one decision for each swing
        for (size_t I = 1; I < Men.size() && !S.bBlocking; ++I)
        {
            const FMan& M = Men[I];
            if (M.State != SAttack || (PadRolledFor == static_cast<int>(I) && PadRolledSerial == M.MotionSerial)) continue;
            const FBlowDef& B = BlowTable[M.Row];
            if (!SaudArena::InHitbox(M.At, M.Facing, S.At, B.Reach, B.Lateral) || M.Elapsed > B.Startup) continue;
            PadRolledFor = static_cast<int>(I);
            PadRolledSerial = M.MotionSerial;
            const float Roll = Dice.Roll();
            if (Roll < .70f)
            {
                FaceTowards(S, M.At);
                S.bBlocking = true;
                Kept = SaudStrikes::FKept();       // Input_BlockStarted
                S.ParryWindow = Roll < .08f ? ParryWindow : 0.f;       // most guards are up too early to parry
                PadGuard = .40f;
            }
            else if (Roll < .90f && S.Stamina >= DashStamina)
            {
                S.Stamina -= DashStamina;
                S.State = SDash;
                Kept = SaudStrikes::FKept();       // Input_Dash
                S.Dash = DashSeconds;
                S.Invulnerable = DashInvulnerable;
                ++S.MotionSerial;
                LaunchHim(S, SaudArena::Direction(M.At, S.At, S.Facing) * DashSpeed);
                return;
            }
        }
        const int Near = NearestEnemy(true);
        if (S.bBlocking || Near < 0) return;

        const FVector Him = Men[static_cast<size_t>(Near)].At;
        const FVector Way = SaudArena::Direction(S.At, Him, S.Facing);
        const float Gap = SaudArena::Flat(Him - S.At);
        if (Rage >= RageMax && Gap < 170.f)
        {
            FaceTowards(S, Him);
            if (StartAttack(0, Special))
            {
                Rage = 0.f;
                S.Invulnerable = RageInvulnerable;
                Cam.StartOrbit(SaudCamera::EOrbit::Finisher);
            }
            return;
        }
        const SaudStrikes::EPress Next = Chains[PadChain][PadStep];
        SaudStrikes::FChain Peek = PadCombo;        // what the press would throw, the chain not moved
        if (PadWait <= 0.f && Gap < BlowTable[BlowOf(Next, Peek, Gap)].Reach - 8.f)
        {
            FaceTowards(S, Him);
            if (ThrowStrike(Next, Gap))
            {
                NextPress();
                return;
            }
            PadWait = .3f;              // out of breath
        }
        if (Gap > 100.f) Push = Way;
        else Push = FVector(-Way.Y, Way.X, 0.0) * (.6 * std::sin(PadTime * .9f));       // in reach: round him
    }

    /** AEnemyFighter::ConfigureFromDefinition: a body wider than a man's gets a capsule as wide. */
    static float RadiusOf(const FMan& M)
    {
        const float Wide = SaudArena::BodyRadius(M.Set);
        return Wide > 0.f ? Wide : CapsuleRadius;
    }

    static void LaunchHim(FMan& M, const FVector& Speed)
    {
        M.Launch = Speed;
        M.bLaunched = true;
    }

    /** UCharacterMovementComponent and the capsules, stood in for: speed eased
        to what he asked for, a launch a few frames in the air, in steps of at
        most 0.05 s as the engine takes them, and nobody inside anybody. */
    void MoveMen(float Dt)
    {
        const int Steps = std::max(1, static_cast<int>(std::ceil(Dt / .05f - .001f)));
        const float Step = Dt / static_cast<float>(Steps);
        for (FMan& M : Men)
        {
            if (!M.bInSight) continue;
            if (M.bLaunched)
            {
                M.Velocity = M.Launch;
                M.AirLeft = .05f;
                M.bLaunched = false;
            }
            for (int K = 0; K < Steps; ++K)
            {
                if (M.AirLeft > 0.f)
                {
                    M.AirLeft = FMath::Max(0.f, M.AirLeft - Step);
                    M.Velocity.Z += Gravity * Step;
                }
                else
                {
                    M.Velocity.Z = 0.0;
                    const FVector Want = M.Input * M.RunSpeed, Change = Want - M.Velocity;
                    const double Most = (M.Input.IsNearlyZero() ? Braking : Acceleration) * Step, Size = Change.Size();
                    M.Velocity = Size <= Most ? Want : M.Velocity + Change * (Most / Size);
                }
                M.At += FVector(M.Velocity.X, M.Velocity.Y, 0.0) * Step;
            }
            M.Input = FVector::ZeroVector;
        }
        for (size_t A = 0; A < Men.size(); ++A)
        {
            for (size_t B = A + 1; IsAlive(Men[A]) && B < Men.size(); ++B)
            {
                if (!IsAlive(Men[B])) continue;
                const FVector Was = Men[A].At;
                const float Gap = RadiusOf(Men[A]) + RadiusOf(Men[B]);
                Men[A].At = SaudArena::PushApart(Was, Men[B].At, Gap);
                Men[B].At = SaudArena::PushApart(Men[B].At, Was, Gap);
            }
        }
        for (FMan& M : Men) M.At.Z = GroundZ(M.At.X, M.At.Y) + HalfHeight;
    }

    /** How far foot S of a clip is through its time down or up at a frame,
        0..1, and how much of the clip it is down. */
    static float FootShare(const SaudPlants::FClip& C, int S, float Frame, float& OutDownShare)
    {
        const int N = C.Frames, F = static_cast<int>(Frame) % N;
        const bool bDown = C.Foot[S][F] != '.';
        int Back = 0, On = 1, NumDown = 0;
        while (Back + On < N && (C.Foot[S][(F - Back - 1 + N) % N] != '.') == bDown) ++Back;
        while (Back + On < N && (C.Foot[S][(F + On) % N] != '.') == bDown) ++On;
        for (int I = 0; I < N; ++I) NumDown += C.Foot[S][I] != '.' ? 1 : 0;
        OutDownShare = static_cast<float>(NumDown) / static_cast<float>(N);
        return FMath::Clamp((static_cast<float>(Back) + Frame - std::floor(Frame)) / static_cast<float>(Back + On), 0.f, 1.f);
    }

    /** The animation: his stance's own joints, the feet taken along his heading
        as the clip that plays has them down and up, a limb out in a strike,
        the trunk back in a reel, all of him on the floor when he is down. */
    /** The joints a stand-in pose starts from: his stance's; the island's
        creatures have none (SaudIK::StanceFor), so the street men's. */
    static const SaudStances::FJoints& RestOf(const FBody& B)
    {
        return B.Stance ? B.Stance->Joints : SaudStances::Find("Street")->Joints;
    }

    void MakePose(FMan& M) const
    {
        const FBody& B = M.Body;
        FPose& P = M.Pose;
        const SaudStances::FJoints& Rest = RestOf(B);
        P.J = Rest;

        if (B.Fade.Num > 0 && M.State != SAttack && M.Velocity.Size2D() >= SaudFeel::WalkThreshold)
        {
            const SaudPlants::FClip& C = *Book.Plants[B.Fade.Layers[0].Clip];
            const FVector Way = SaudIK::DirToMesh(MeshOf(M), FVector(M.Velocity.X, M.Velocity.Y, 0.0)).GetSafeNormal();
            for (int S = 0; S < 2; ++S)
            {
                float DownShare = 0.f;
                const float Frame = B.Fade.Layers[0].Time * SaudPlants::Fps;
                const float Share = FootShare(C, S, Frame, DownShare);
                const bool bDown = C.Foot[S][static_cast<int>(Frame) % C.Frames] != '.';
                const float Half = FMath::Min(42.f, .5f * C.Stride * DownShare);        // a longer step than this is out of a stance's reach
                const float Along = bDown ? Half * (1.f - 2.f * Share) : Half * (2.f * SaudIK::SmoothStep(Share) - 1.f);
                const FVector Step = Way * Along + Up * (bDown || C.Stride <= 0.f ? 0.0 : 12.0 * std::sin(Pi * Share));
                P.J.Ankle[S] += Step;
                P.J.Ball[S] += Step;
            }
        }
        if (M.State == SHit)
        {
            SaudIK::TurnJoints(P.J, SaudIK::EPostureBone::Pelvis, FVector(0.0, 1.0, 0.0), -14.f * FMath::Sin(Pi * FMath::Min(1.f, M.Stun / .34f)));
        }

        const bool bSwing = M.State == SAttack && M.Row >= 0;
        const SaudIK::FStrike Kind = bSwing ? SaudIK::StrikeOf(BlowTable[M.Row].Row, M.Set) : SaudIK::FStrike();
        float Reached = 0.f;        // how far out the strike is, 0..1
        if (bSwing)
        {
            const FBlowDef& D = BlowTable[M.Row];
            Reached = M.Elapsed < D.Startup ? SaudIK::SmoothStep(M.Elapsed / D.Startup)
                    : 1.f - SaudIK::SmoothStep(FMath::Clamp((M.Elapsed - D.Startup - D.Active) / D.Recovery, 0.f, 1.f));
        }
        for (int S = 0; S < 2; ++S)
        {
            const double Side = S ? 1.0 : -1.0;
            const bool bThrown = (Kind.Side == 'r') == (S == 1);
            const FVector& Shoulder = P.J.Shoulder[S];
            FVector Fist = P.J.Head + (M.bBlocking ? FVector(17.0, 8.0 * Side, 4.0) : FVector(S ? 22.0 : 40.0, 10.0 * Side, -10.0));
            if (Kind.Limb == SaudIK::ELimb::Arm && bThrown) Fist = Fist + (Shoulder + FVector(52.0, -14.0 * Side, 8.0) - Fist) * Reached;
            const FVector Hang = Shoulder + FVector(0.0, 0.0, -29.0);
            const SaudIK::FTwoBone Arm2 = SaudIK::TwoBone(Shoulder, Hang, Hang + FVector(27.0, 0.0, 0.0), Fist, Shoulder + FVector(5.0, 12.0 * Side, -60.0));
            P.Elbow[S] = Arm2.Mid;
            P.Hand[S] = Arm2.End;
            P.Knuckles[S] = Arm2.End + (Arm2.End - Arm2.Mid).GetSafeNormal() * 9.0;

            FVector Foot = P.J.Ball[S] - P.J.Ankle[S];
            if (Kind.Limb == SaudIK::ELimb::Leg && bThrown)
            {
                const bool bKnee = Kind.Tip == SaudIK::ETip::Knee;
                const FVector Ankle = P.J.Hip[S] + (bKnee ? FVector(22.0, 0.0, -30.0) : FVector(80.0, -6.0 * Side, 12.0));
                P.J.Ankle[S] = P.J.Ankle[S] + (Ankle - P.J.Ankle[S]) * Reached;
                if (!bKnee) Foot = SaudIK::Swing(Foot, FVector(1.0, 0.0, 0.0), Up, .6f * Reached);
            }
            const FVector KneeNow = P.J.Hip[S] + (Rest.Knee[S] - Rest.Hip[S]);
            const SaudIK::FTwoBone Leg = SaudIK::TwoBone(P.J.Hip[S], KneeNow, KneeNow + (Rest.Ankle[S] - Rest.Knee[S]), P.J.Ankle[S],
                                                         P.J.Hip[S] + FVector(60.0, 8.0 * Side, -40.0));
            P.J.Knee[S] = Leg.Mid;
            P.J.Ankle[S] = Leg.End;
            P.J.Ball[S] = Leg.End + Foot;
        }

        const float Lying = M.State == SDead ? 1.f
                          : M.State == SDown ? SaudIK::SmoothStep(FMath::Clamp((.85f - M.Down) / .4f, 0.f, 1.f))
                          : SaudIK::SmoothStep(FMath::Clamp(M.GettingUp / SaudFeel::GetUpSeconds, 0.f, 1.f));
        if (Lying > 0.f)
        {
            P.Each([Lying](FVector& Q) { Q = Q + (FVector(60.0 - Q.Z, Q.Y, 14.0 + .25 * std::fmax(0.0, Q.X)) - Q) * Lying; });
        }
        if (FMath::Abs(M.Hand.HipsYaw) > .01f)      // the whole body behind a facing that snapped round
        {
            const float R = FMath::DegreesToRadians(M.Hand.HipsYaw);
            P.Each([R](FVector& Q) { Q = SaudIK::RotateAbout(Q, Up, R); });
            P.J.HeadSide = SaudIK::RotateAbout(P.J.HeadSide, Up, R);
        }
    }

    /** The four line traces under his feet (UpdateFeet), stood in for. */
    void TraceGround(FMan& M)
    {
        for (int S = 0; S < 2; ++S)
        {
            for (int K = 0; K < 2; ++K)
            {
                SaudIK::FGroundPoint& G = M.Hand.Ground[S][K];
                G = SaudIK::FGroundPoint();
                if (!M.Hand.bFeetWanted) continue;
                const FVector& At = M.Hand.TraceAt[S][K];
                G.bHit = true;
                G.Point = FVector(At.X, At.Y, GroundZ(At.X, At.Y));
                G.Normal = GroundNormal(At.X, At.Y);
            }
        }
    }

    // ============================================================ the brain

    /** AFighterBase::TickTimers. */
    void TickTimers(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        M.Invulnerable = FMath::Max(0.f, M.Invulnerable - Dt);
        M.ParryWindow = FMath::Max(0.f, M.ParryWindow - Dt);
        M.GettingUp = FMath::Max(0.f, M.GettingUp - Dt);
        const bool bStands = M.State == SIdle || M.State == SWalk || M.State == SBlock;
        M.BlockGive = bStands ? FMath::Max(0.f, M.BlockGive - Dt) : 0.f;
        M.ParryShow = bStands ? FMath::Max(0.f, M.ParryShow - Dt) : 0.f;
        if (M.State == SHit)
        {
            M.Stun -= Dt;
            if (M.Stun <= 0.f) M.State = SIdle;
        }
        else if (M.State == SDown)
        {
            M.Down -= Dt;
            if (M.Down > 0.f) return;
            if (M.Health <= 0.f && Index != 0)
            {
                M.State = SDead;
                Beaten.push_back(Index);
                return;
            }
            if (M.Health <= 0.f)        // the game ends here; the load test's Saud stands up whole
            {
                M.Health = M.MaxHealth;
                ++Count.SaudDown;
            }
            M.State = SIdle;
            M.Invulnerable = GetUpInvulnerable;
            M.GettingUp = SaudFeel::GetUpSeconds;
        }
    }

    /** AFighterBase::Tick, for every man in the world, the dead ones too. */
    void TickFighter(int Index, float Dt)
    {
        TickTimers(Index, Dt);
        FMan& M = Men[static_cast<size_t>(Index)];
        // NearestOpponent: Saud goes through every enemy there is, an enemy has only Saud
        float Nearest = std::numeric_limits<float>::max();
        const size_t First = Index == 0 ? 1 : 0, End = Index == 0 ? Men.size() : 1;
        for (size_t I = First; I < End; ++I)
        {
            if (IsAlive(Men[I])) Nearest = FMath::Min(Nearest, SaudArena::Flat(Men[I].At - M.At));
        }
        M.bFree = SaudSteer::FreeHeld(Nearest, M.bFree);
        if (IsBusy(M) || M.State == SDash) SaudSteer::CancelTurn(M.Loco);
        else SaudSteer::TickTurn(M.Loco, Dt);
        if (M.State == SAttack) TickAttack(Index, Dt);
        M.Stamina = FMath::Clamp(M.Stamina + (M.bBlocking ? -BlockDrain : StaminaRegenPerSecond) * Dt, 0.f, M.MaxStamina);
        M.Flash = FMath::Max(0.f, M.Flash - Dt);
        M.FlashShown = SaudFeel::FlashAmount(M.Flash);
        if (Index == 0)
        {
            TickStrikes(Dt);
            return;
        }
        // AEnemyFighter::Tick
        if (M.bPhaseTwo && !M.bEnraged && M.Health <= M.MaxHealth * .5f && IsAlive(M))
        {
            M.bEnraged = true;
            M.Power *= PhaseTwoPower;
            M.RunSpeed *= PhaseTwoSpeed;
            M.Haste = 1.f / PhaseTwoInterval;
            M.Invulnerable = PhaseTwoInvulnerable;
        }
        M.At = SaudArena::ClampToCircle(M.At, M.Arena, ArenaRadius);
    }

    /** AFighterBase::StartAttack; for Saud, whether the punch burns. */
    bool StartAttack(int Index, int Row)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        if (IsBusy(M) || M.State == SDash) return false;
        if (M.Stamina < BlowTable[Row].Stamina)
        {
            if (Index == 0) ++Denials;      // OnStaminaRefused: the HUD's bar flashes
            return false;
        }
        M.Stamina -= BlowTable[Row].Stamina;
        M.Row = Row;
        M.Elapsed = 0.f;
        M.bBlocking = false;
        M.HitThisSwing.clear();
        M.State = SAttack;
        ++M.MotionSerial;
        M.bLiveSwing = M.bPastWindow = false;
        if (Index == 0)     // HAWK FIST carried, no upgrades
        {
            bBurning = SaudFire::Burning(SaudFire::Lit(true, Mana), SaudFire::IsPunch(BlowTable[Row].bPunch, BlowTable[Row].Row));
            bHawkSpent = false;
        }
        return true;
    }

    float ReachOf(int Index) const
    {
        return BlowTable[Men[static_cast<size_t>(Index)].Row].Reach + (Index == 0 && bBurning ? SaudFire::ReachCm : 0.f);
    }

    /** AFighterBase::TickAttack and ResolveAttackHits. */
    void TickAttack(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        if (M.Row < 0)
        {
            M.State = SIdle;
            return;
        }
        const FBlowDef& B = BlowTable[M.Row];
        const float Before = M.Elapsed;
        M.Elapsed += Dt;
        // a frame inside the window, or one that stepped over it
        const bool bLive = SaudArena::SwingLive(Before, M.Elapsed, B.Startup, B.Startup + B.Active);
        if (bLive) M.bLiveSwing = true;
        if (!M.bPastWindow && M.Elapsed >= B.Startup + B.Active)
        {
            M.bPastWindow = true;
            ++Count.Came[M.Row];
            if (!M.bLiveSwing) ++Count.Lost[M.Row];
        }
        if (bLive)
        {
            M.Input += M.Facing * FMath::Min(1.f, (B.bHeavy ? LungeHeavy : LungeLight) * Dt);
            if (M.HitThisSwing.empty() || B.bMultiHit)
            {
                const size_t First = Index == 0 ? 1 : 0, End = Index == 0 ? Men.size() : 1;
                const float Reach = ReachOf(Index);
                for (size_t I = First; I < End; ++I)
                {
                    const int T = static_cast<int>(I);
                    if (!CanBeStruck(Men[I]) || std::find(M.HitThisSwing.begin(), M.HitThisSwing.end(), T) != M.HitThisSwing.end()) continue;
                    if (!SaudArena::InHitbox(M.At, M.Facing, Men[I].At, Reach, B.Lateral)) continue;
                    M.HitThisSwing.push_back(T);
                    ReceiveHit(T, Index, B);
                    if (!B.bMultiHit || M.State != SAttack) break;
                }
                if (M.State != SAttack) return;         // parried: the swing was taken away
            }
        }
        if (M.Elapsed >= B.Total())
        {
            M.Row = -1;
            M.State = SIdle;
        }
    }

    /** AFighterBase::ReceiveHit, and what each side's OnHitLanded and
        HandleDamaged make of it. */
    void ReceiveHit(int Victim, int Attacker, const FBlowDef& B)
    {
        FMan& V = Men[static_cast<size_t>(Victim)];
        FMan& A = Men[static_cast<size_t>(Attacker)];
        const bool bGuarding = V.bBlocking && SaudArena::Covers(V.Facing, A.At - V.At) && V.State != SAttack;
        FBlowEvent E = { Victim, Attacker, A.Row, bGuarding, false, false, Attacker == 0 && bBurning, false, FVector() };
        const SaudIK::FStrike Kind = SaudIK::StrikeOf(B.Row, A.Set);
        E.At = SaudIK::MarkPoint(Socket(V, BoneAt(V, Kind.Bone)), V.At, A.At, Kind.Mark, V.Size, V.Facing);

        if (bGuarding && V.ParryWindow > 0.f)
        {
            V.ParryWindow = 0.f;
            V.Invulnerable = ParryInvulnerable;
            V.Stamina = FMath::Min(V.MaxStamina, V.Stamina + ParryStamina);
            V.ParryShow = SaudFeel::ParrySeconds;
            V.BlockGive = 0.f;
            ++V.MotionSerial;
            A.State = SHit;
            A.Stun = ParryStun;
            A.Row = -1;
            A.bLastHitHeavy = A.bParriedReel = true;
            A.LastHitRow = -1;
            ++A.MotionSerial;
            LaunchHim(A, V.Facing * ParryPush);
            E.bParried = true;
            Blows.push_back(E);
            if (Attacker != 0) SwingStopped(A);
            return;
        }

        const float FireUp = E.bBurning ? SaudFire::DamageMultiplier : 1.f;
        const float Damage = FMath::Max(1.f, std::round(B.Damage * A.Power * FireUp * Dice.Between(DamageLow, DamageHigh)
                                                        * (bGuarding ? BlockDamageMultiplier : 1.f)));
        const float Shove = SaudBrain::PushTaken(B.Push + (E.bBurning ? SaudFire::PushCm : 0.f), V.Style ? V.Style->PushScale : 1.f);
        if (bGuarding)
        {
            V.Stamina = FMath::Max(0.f, V.Stamina - BlockStaminaCost);
            LaunchHim(V, A.Facing * (Shove * BlockPushShare));
            V.BlockGive = SaudFeel::BlockGiveSeconds(B.bHeavy);
            V.bBlockGiveHeavy = B.bHeavy;
            ++V.MotionSerial;
        }
        else
        {
            V.Health = FMath::Max(0.f, V.Health - Damage);
            V.State = SHit;
            V.Stun = B.bHeavy ? StunHeavy : StunLight;
            V.Row = -1;
            LaunchHim(V, A.Facing * Shove);
            V.bLastHitHeavy = B.bHeavy;
            V.LastHitRow = A.Row;
            V.bParriedReel = false;
            V.GettingUp = 0.f;
            V.Flash = SaudFeel::FlashSeconds;
            ++V.MotionSerial;
            const float Chance = V.bPhaseTwo ? BossKnockdown : Knockdown;
            if (V.Health <= 0.f || B.bMultiHit || (B.bHeavy && Dice.Roll() < Chance))
            {
                V.State = SDown;
                V.Down = V.Health <= 0.f ? DownDead : DownAlive;
                E.bKnockdown = true;
            }
        }
        E.bDying = V.Health <= 0.f;
        Blows.push_back(E);

        if (Attacker == 0)              // ASaudCharacter::OnHitLanded
        {
            if (bBurning && !bHawkSpent)        // a burning swing pays once, on the first man, guard or not
            {
                bHawkSpent = true;
                Mana = FMath::Max(0.f, Mana - SaudFire::ManaCost);
            }
            else Mana = FMath::Min(SaudFire::MaxMana, Mana + SaudFire::ManaPerLandedHit);
            if (!bGuarding)
            {
                Rage = FMath::Clamp(Rage + Damage * RagePerDamage, 0.f, RageMax);
                ++Combo;
                ComboLeft = ComboResetTime;
            }
        }
        else if (bGuarding) SwingStopped(A);
        else
        {                               // UFightStyleComponent::NotifyHitLanded
            A.bSwingPending = false;
            A.BlockedInARow = 0;
            if (A.Style->Reset > 0.f && A.ComboLeft <= 0 && A.ComboPick < 0) A.ResetLeft = Dice.Between(.6f, 1.f);
        }
        if (Victim != 0)                // UFightStyleComponent::HandleDamaged
        {
            V.ComboLeft = 0;
            V.bSwingPending = false;
            EndCombination(V);
            if (Dice.Roll() < V.Style->Counter) V.Cooldown = 0.f;
            else
            {
                V.Cooldown = FMath::Max(V.Cooldown, V.Style->Interval * .6f / V.Haste);
                V.ResetLeft = V.Style->Reset > 0.f ? .8f : 0.f;
            }
        }
    }

    /** UFightStyleComponent::NotifyBlocked. */
    void SwingStopped(FMan& M)
    {
        M.bSwingPending = false;
        ++M.BlockedInARow;
        M.ComboLeft = 0;
        EndCombination(M);
    }

    /** UFightStyleComponent::EndCombination. */
    void EndCombination(FMan& M)
    {
        if (M.ComboPick < 0) return;
        M.ComboPick = -1;
        M.ComboIndex = 0;
        const float Last = M.Row >= 0 ? BlowTable[M.Row].Total() : 0.f;
        M.Cooldown = SaudBrain::RestAfterLast(M.Cooldown, Last);
        M.AfterLeft = SaudBrain::AfterSeconds(M.Style->After, M.Cooldown, Last);
        M.AfterDistance = SaudArena::Flat(Men[0].At - M.At);
        const float Side = SaudBrain::AfterSide(M.Style->After, M.CircleWay);
        if (Side != M.CircleWay)
        {
            M.CircleWay = Side;
            M.CircleLeft = M.Style->Switch;
        }
    }

    /** USaudFightStyleData::BandFor. */
    static int BandFor(const FStyle& S, float Distance)
    {
        const float R = FMath::Max(BandFloor, S.Range);
        return Distance <= R * BandClose ? Close : Distance <= R * BandMid ? Mid : Distance <= R * BandLong ? Long : Out;
    }

    /** AFighterBase::FaceTowards. */
    static void FaceTowards(FMan& M, const FVector& Spot)
    {
        const FVector Wanted = SaudArena::Direction(M.At, Spot, M.Facing);
        if (FVector::DotProduct(Wanted, M.Facing) <= .99995) M.Facing = Wanted;
    }

    /** AFighterBase::SteerFree. */
    static float SteerFree(FMan& M, const FVector& Wish, bool bPushed, float Dt)
    {
        SaudSteer::FFreeIn In;
        In.Dt = Dt;
        In.FacingYaw = SaudSteer::YawOf(M.Facing);
        In.Wish = FVector(Wish.X, Wish.Y, 0.0);
        In.bPushed = bPushed;
        In.Speed = static_cast<float>(M.Velocity.Size2D());
        In.RunSpeed = M.RunSpeed;
        const SaudSteer::FFreeOut Turned = SaudSteer::StepFree(M.Loco, In);
        if (FMath::Abs(SaudSteer::Wrap180(Turned.FacingYaw - In.FacingYaw)) >= 1e-3f) M.Facing = SaudSteer::DirOf(Turned.FacingYaw);
        return Turned.MoveShare;
    }

    /** UFightStyleComponent::TickComponent, down to its offence. */
    void Think(FMan& M, float Dt)
    {
        M.bThinks = M.bWalks = false;
        if (!IsAlive(M)) return;
        for (float* Left : { &M.Cooldown, &M.ResetLeft, &M.AfterLeft, &M.ComboHold, &M.AcquireLeft, &M.SlipLeft })
        {
            *Left = FMath::Max(0.f, *Left - Dt);
        }
        const bool bAttacking = M.State == SAttack;     // TickSwingResult: a swing at air costs him a beat
        if (M.bWasAttacking && !bAttacking && M.bSwingPending)
        {
            M.bSwingPending = false;
            M.ComboLeft = 0;
            EndCombination(M);
            M.Cooldown = FMath::Max(M.Cooldown, M.Style->Interval * .75f / M.Haste);
        }
        M.bWasAttacking = bAttacking;
        if (M.AcquireLeft <= 0.f) M.AcquireLeft = .5f;  // AcquireOpponent: Saud is the only one he has
        if (IsBusy(M) || (M.Style->bBoss && M.GettingUp > 0.f)) return;

        M.bThinks = true;
        const FVector To = Men[0].At - M.At;
        M.Distance = SaudArena::Flat(To);
        M.Band = BandFor(*M.Style, M.Distance);
        if (!M.bFree && M.Loco.Turn == ETurn::None) FaceTowards(M, Men[0].At);
        TickRead(M, To);
        // TickDefence
        M.GuardRollLeft -= Dt;
        if (M.GuardRollLeft <= 0.f)
        {
            M.GuardRollLeft = Dice.Between(.35f, .9f);
            M.GuardRoll = Dice.Roll();
            M.OffenceRoll = Dice.Roll();
        }
        const bool bAdvancing = M.Distance > M.Style->Range * 1.1f;
        M.bBlocking = M.Intent == EIntent::Guard && (!bAdvancing || M.Style->bGuardsWhileAdvancing);
    }

    /** UFightStyleComponent::TickRead. */
    void TickRead(FMan& M, const FVector& To)
    {
        const FMan& Him = Men[0];
        SaudBrain::FSeen S;
        S.State = Him.State;
        S.bBlocking = Him.bBlocking;
        S.bFacingMe = SaudArena::Covers(Him.Facing, -To);
        S.Distance = M.Distance;
        if (Him.State == SAttack && Him.Row >= 0)
        {
            const FBlowDef& A = BlowTable[Him.Row];
            S.bAttacking = true;
            S.Elapsed = Him.Elapsed;
            S.Startup = A.Startup;
            S.Active = A.Active;
            S.Recovery = A.Recovery;
            S.bInHisLine = SaudArena::InHitbox(Him.At, Him.Facing, M.At, A.Reach, A.Lateral);
            S.HisReach = A.Reach;
            S.HisLateral = A.Lateral;
            SaudArena::AlongAcross(Him.At, Him.Facing, M.At, S.MyForward, S.MyAcross);
        }
        if (!S.bAttacking) M.bSlippedThisSwing = false;
        if (Him.State != SHit) M.bPressedThisStun = false;

        M.Fastest = -1;             // the quickest strike he has from here
        for (int B = 0; B < NumBlows; ++B)
        {
            if (WeightFrom(M, B) > 0.f && (M.Fastest < 0 || BlowTable[B].Startup < BlowTable[M.Fastest].Startup)) M.Fastest = B;
        }
        SaudBrain::FReadDials D;
        D.ReactionSeconds = M.Style->Reaction;
        D.GuardChance = M.Style->Guard;
        D.SlipShare = M.Style->Slip;
        D.PunishChance = M.Style->Punish;
        D.GuardRespect = M.Style->Respect;
        D.MySpeed = M.RunSpeed;
        const bool bCanReach = M.Fastest >= 0;
        M.Intent = SaudBrain::Read(S, D, M.GuardRoll, M.OffenceRoll, bCanReach ? BlowTable[M.Fastest].Startup : 0.f,
                                   bCanReach ? BlowTable[M.Fastest].Reach : 0.f, bCanReach, M.BlockedInARow);
        if (M.Intent == EIntent::Slip && M.bSlippedThisSwing) M.Intent = EIntent::Guard;
        else if (M.Intent == EIntent::Slip)
        {
            M.bSlippedThisSwing = true;
            M.SlipLeft = SaudBrain::SlipSeconds;
            M.SlipWay = SaudBrain::SlipDirection(Him.Facing, -To, SaudBrain::SlipWay(S, D.MySpeed));
        }
        if (M.Intent == EIntent::Press && M.bPressedThisStun) M.Intent = EIntent::Free;
        if (M.Intent == EIntent::Flank) M.bFlankHold = true;
        else if (M.bFlankHold)
        {
            const float Now = FMath::Abs(SaudBrain::BearingOf(Him.At, Him.Facing, M.At));
            if (M.Intent == EIntent::Free && Him.bBlocking && Now < SaudBrain::FlankReleaseDegrees) M.Intent = EIntent::Flank;
            else M.bFlankHold = false;
        }
    }

    /** A strike's weight for him from the band he is in; the finisher is an
        enraged boss's (AEnemyFighter::EnterPhaseTwo). */
    static float WeightFrom(const FMan& M, int Blow)
    {
        float W = M.Style->Bands[Blow] & M.Band ? M.Style->Weight[Blow] : 0.f;
        if (Blow == Special && M.bEnraged && (FinisherBands & M.Band)) W += FinisherWeight;
        return W;
    }

    /** UFightStyleComponent::TickOffence, as far as asking the director. */
    bool WantsToThrow(FMan& M)
    {
        if (!M.bThinks) return false;
        if (M.ComboPick >= 0 && M.ComboHold <= 0.f)
        {
            M.ComboPick = -1;
            M.ComboIndex = 0;
            M.Cooldown = FMath::Max(M.Cooldown, SaudBrain::MinRestSeconds);
        }
        if (M.Intent == EIntent::Guard || M.Intent == EIntent::Slip || M.Intent == EIntent::Wait || M.Intent == EIntent::Flank) return false;
        const bool bWindow = M.Intent == EIntent::Punish || M.Intent == EIntent::Press;
        if (!bWindow && M.ComboPick < 0 && (M.Cooldown > 0.f || M.Band == Out)) return false;
        return IsAlive(Men[0]) && Men[0].State != SDown;
    }

    float Beat(const FStyle& S) { return Dice.Between(1.f - S.Jitter, 1.f + S.Jitter); }

    bool TryThrow(FMan& M, int Row)
    {
        if (!StartAttack(static_cast<int>(&M - Men.data()), Row)) return false;
        M.bSwingPending = true;
        return true;
    }

    int ChooseStrike(const FMan& M)
    {
        float Weights[NumBlows];
        for (int B = 0; B < NumBlows; ++B) Weights[B] = WeightFrom(M, B);
        return SaudBrain::PickWeighted(Weights, NumBlows, Dice.Roll());
    }

    /** UFightStyleComponent::TickOffence, once the token is his. */
    void Throw(FMan& M)
    {
        const FStyle& S = *M.Style;
        const bool bWindow = M.Intent == EIntent::Punish || M.Intent == EIntent::Press;
        if (M.ComboPick >= 0)           // the next blow of his combination
        {
            const FComboDef& C = S.Combos[M.ComboPick];
            if (M.ComboIndex < C.Num && TryThrow(M, C.Blows[M.ComboIndex]))
            {
                ++M.ComboIndex;
                M.ComboHold = SaudBrain::ComboHoldSeconds;
                if (M.ComboIndex >= C.Num) EndCombination(M);
            }
            else EndCombination(M);
            return;
        }
        if (!bWindow && S.NumCombos > 0)        // a boss opens with one of his own
        {
            float Weights[4] = {}, Own = 0.f;
            for (int I = 0; I < S.NumCombos; ++I)
            {
                Weights[I] = S.Bands[S.Combos[I].Blows[0]] & M.Band ? S.Combos[I].Weight : 0.f;
                Own += Weights[I];
            }
            const float Gained = WeightFrom(M, Special);
            if (Gained > 0.f && Dice.Roll() * (Own + Gained) < Gained && TryThrow(M, Special))
            {
                M.Cooldown = SaudBrain::CombinationCooldown(S.Interval, Beat(S), M.Haste);
                return;
            }
            const int Pick = SaudBrain::PickWeighted(Weights, S.NumCombos, Dice.Roll());
            if (Pick < 0 || !TryThrow(M, S.Combos[Pick].Blows[0]))
            {
                M.Cooldown = Pick < 0 ? .25f : .2f;
                return;
            }
            M.Cooldown = SaudBrain::CombinationCooldown(S.Interval, Beat(S), M.Haste);
            M.ComboPick = Pick;
            M.ComboIndex = 1;
            M.ComboHold = SaudBrain::ComboHoldSeconds;
            if (M.ComboIndex >= S.Combos[Pick].Num) EndCombination(M);
            return;
        }
        if (M.ComboLeft > 0)
        {
            const int Next = ChooseStrike(M);
            if (Next >= 0 && TryThrow(M, Next))
            {
                --M.ComboLeft;
                M.Cooldown = .06f;
                return;
            }
            M.ComboLeft = 0;
        }
        const int Strike = M.Intent == EIntent::Punish && M.Fastest >= 0 ? M.Fastest : ChooseStrike(M);
        if (Strike < 0 || !TryThrow(M, Strike))
        {
            M.Cooldown = Strike < 0 ? .25f : .2f;
            return;
        }
        if (M.Intent == EIntent::Press) M.bPressedThisStun = true;
        M.ComboLeft = Dice.Roll() < S.Opens[Strike] ? Dice.Whole(1, std::max(1, S.MaxCombo - 1)) : 0;
        M.Cooldown = S.Interval * Beat(S) / M.Haste;
        if (S.Reset > 0.f) M.ResetLeft = Dice.Between(.6f, 1.1f);
    }

    /** UFightStyleComponent::TickFootwork, but for its walk through the other
        men (LineChecks), whose answer is M.Blocker. */
    void TickFootwork(FMan& M, float Dt)
    {
        const FStyle& S = *M.Style;
        if (M.SlipLeft > 0.f && !M.SlipWay.IsNearlyZero())
        {
            M.Input += M.SlipWay;
            M.State = SWalk;
            return;
        }
        const FMan& Him = Men[0];
        const FVector To = Him.At - M.At;
        const FVector Towards = SaudArena::Direction(FVector::ZeroVector, To, M.Facing), Across(-Towards.Y, Towards.X, 0.0);
        const bool bAfter = M.AfterLeft > 0.f && S.NumCombos > 0;
        float Wanted = M.ResetLeft > 0.f && S.Reset > 0.f ? S.Reset : S.Range;
        if (bAfter)
        {
            if (!SaudBrain::AfterMoves(S.After))
            {
                M.State = SIdle;
                return;
            }
            Wanted = SaudBrain::AfterWanted(S.After, S.Range, S.Reset, M.AfterDistance);
        }
        if (S.BounceRate > 0.f && !bAfter)
        {
            M.BouncePhase += Dt * S.BounceRate * 2.f * Pi;
            Wanted += FMath::Sin(M.BouncePhase) * S.BounceCm;
        }
        if (M.Intent == EIntent::Wait) Wanted *= 1.35f;
        if (M.bHasRole) Wanted += M.RoleOut;

        const float Error = M.Distance - Wanted;
        const float Forward = FMath::Abs(Error) > 18.f ? FMath::Clamp(Error / 120.f, -1.f, 1.f) * FMath::Lerp(.35f, 1.f, S.Discipline) : 0.f;
        M.CircleLeft -= Dt;
        if (M.CircleLeft <= 0.f)
        {
            M.CircleLeft = S.Switch * Dice.Between(.6f, 1.5f);
            M.CircleWay = Dice.Roll() < .5f ? 1.f : -1.f;
        }
        float Sideways = S.Circle * M.CircleWay, RoundStep = 0.f;
        const FVector Round = SaudBrain::RoundHim(Him.At, M.At);
        if (M.Intent == EIntent::Flank || M.bHasRole)
        {
            const float Now = SaudBrain::BearingOf(Him.At, Him.Facing, M.At);
            if (M.Intent == EIntent::Flank)
            {
                RoundStep = SaudBrain::RoleSteer(Now, Now >= 0.f ? SaudBrain::FlankBearingDegrees : -SaudBrain::FlankBearingDegrees);
                Sideways = 0.f;
                M.bRoleSteering = false;
            }
            else if (const float Steer = SaudBrain::RoleSteerHeld(Now, M.RoleAt, M.bRoleSteering); Steer != 0.f)
            {
                RoundStep = Steer * FMath::Max(.45f, S.Circle);
                Sideways = 0.f;
            }
        }
        else M.bRoleSteering = false;

        const FVector Clear = M.Blocker < 0 ? FVector::ZeroVector
                                            : SaudBrain::ClearLineStep(M.At, Him.At, Men[static_cast<size_t>(M.Blocker)].At);
        const FVector Step = Towards * Forward + Across * Sideways + Round * RoundStep + Clear * .8;
        const FVector Way = FVector(Step.X, Step.Y, 0.0).GetSafeNormal();
        const double Size = Step.Size2D();
        float Share = 1.f;
        if (M.bFree || M.Loco.Turn != ETurn::None) Share = SteerFree(M, Way, Size * Size > SaudSteer::PushedSq, Dt);
        if (!Step.IsNearlyZero() && Share > 0.f) M.Input += Way * (std::fmin(1.0, Size) * (M.bBlocking ? .45 : 1.0) * Share);
        M.State = Step.IsNearlyZero() ? SIdle : SWalk;
    }

    /** ASaudCharacter::Tick after the camera: the stick, against the view. */
    void SteerSaud(float Dt)
    {
        FMan& S = Men[0];
        if (S.Dash > 0.f)
        {
            S.Dash -= Dt;
            if (S.Dash <= 0.f && S.State == SDash) S.State = SIdle;
        }
        if (!IsBusy(S) && S.State != SDash)
        {
            // the pad's push, as the stick has it, back into the world as the game does it
            const float R = FMath::DegreesToRadians(View.Yaw), C = FMath::Cos(R), D = FMath::Sin(R);
            const float StickX = static_cast<float>(Push.Y * C - Push.X * D), StickY = static_cast<float>(Push.X * C + Push.Y * D);
            const FVector Wish = SaudArena::CameraRelative(StickX, StickY, View.Yaw);
            const bool bPushed = Wish.Size2D() * Wish.Size2D() > SaudSteer::PushedSq;
            float Share = 1.f;
            if (S.bFree || S.Loco.Turn != ETurn::None) Share = SteerFree(S, Wish, bPushed, Dt);
            else if (const int Near = NearestEnemy(); Near >= 0) FaceTowards(S, Men[static_cast<size_t>(Near)].At);
            if (!Wish.IsNearlyZero())
            {
                S.Input += Wish * (Share * (S.bBlocking ? .38f : 1.f));
                S.State = SWalk;
            }
            else if (S.State == SWalk) S.State = SIdle;
        }
        S.At = SaudArena::ClampToCircle(S.At, S.Arena, ArenaRadius);
    }

    // ============================================================ the crowd

    /** AWaveDirector::AssignCrowdRoles: every living man against every role,
        so N*N, once a frame. */
    void AssignCrowdRoles()
    {
        Live.clear();
        Spots.clear();
        for (size_t I = 1; I < Men.size(); ++I)
        {
            Men[I].bHasRole = false;
            if (!IsAlive(Men[I])) continue;
            Live.push_back(static_cast<int>(I));
            Spots.push_back(Men[I].At);
        }
        const int N = static_cast<int>(Live.size());
        if (N < 2) return;              // one man alone has none
        Roles.assign(static_cast<size_t>(N), 0);
        SaudBrain::AssignRoles(Men[0].At, Men[0].Facing, Spots.data(), N, Roles.data());
        for (size_t K = 0; K < Live.size(); ++K)
        {
            FMan& M = Men[static_cast<size_t>(Live[K])];
            M.bHasRole = true;
            M.RoleAt = SaudBrain::RoleBearing(Roles[K]);
            M.RoleOut = SaudBrain::RoleLane(Roles[K]);
        }
    }

    /** The first other man on the line from one to Saud, or -1: the loop of
        AWaveDirector::LineToPlayerBlocked and of TickFootwork alike. */
    int LineCheck(int Index)
    {
        const FVector Self = Men[static_cast<size_t>(Index)].At;
        for (size_t I = 1; I < Men.size(); ++I)
        {
            if (static_cast<int>(I) == Index || !IsAlive(Men[I])) continue;
            if (SaudBrain::LineBlocked(Self, Men[0].At, Men[I].At, CrowdLineWidth)) return static_cast<int>(I);
        }
        return -1;
    }

    /** AWaveDirector::TryClaimAttackToken. */
    bool TryClaimAttackToken(int Index)
    {
        // AWaveDirector::Get finds the district he is in first, each time it is asked
        for (const FVector& D : Districts)
        {
            if (SaudArena::InCircle(Men[0].At, D, SaudArena::DistrictExtent(7200.f))) break;
        }
        Holders.erase(std::remove_if(Holders.begin(), Holders.end(), [this](int H) { return Men[static_cast<size_t>(H)].State != SAttack; }), Holders.end());
        if (std::find(Holders.begin(), Holders.end(), Index) != Holders.end()) return true;
        const FMan& M = Men[static_cast<size_t>(Index)];
        const FMan& Him = Men[0];
        const float Bearing = SaudBrain::BearingOf(Him.At, Him.Facing, M.At);
        const float Score = SaudBrain::AttackScore(SaudArena::Flat(Him.At - M.At), M.Style->Range, Bearing, LineCheck(Index) < 0);
        int Behind = 0;
        for (int H : Holders)
        {
            if (SaudBrain::IsBehind(SaudBrain::BearingOf(Him.At, Him.Facing, Men[static_cast<size_t>(H)].At))) ++Behind;
        }
        if (!SaudBrain::MayAttack(Score, SaudBrain::IsBehind(Bearing), static_cast<int>(Holders.size()), Behind, MaxAttackers)) return false;
        Holders.push_back(Index);
        // what the limits hold, seen at the moment one is given
        Count.MostSwinging = std::max(Count.MostSwinging, static_cast<int>(Holders.size()));
        Count.MostBehind = std::max(Count.MostBehind, Behind + (SaudBrain::IsBehind(Bearing) ? 1 : 0));
        return true;
    }

    /** Every man who means to swing asks for a token, every frame he means to:
        a refusal costs him nothing and he asks again. */
    void AskForTokens()
    {
        for (size_t I = 1; I < Men.size(); ++I)
        {
            FMan& M = Men[I];
            if (!WantsToThrow(M)) continue;
            if (!TryClaimAttackToken(static_cast<int>(I)))
            {
                M.ComboLeft = 0;
                EndCombination(M);
                continue;
            }
            Watch.Lap();
            Throw(M);
            Watch.Lap();
        }
    }

    /** TickFootwork's walk through the other men: every man against every
        other until one is on his line. */
    void LineChecks()
    {
        for (size_t I = 1; I < Men.size(); ++I)
        {
            FMan& M = Men[I];
            M.bWalks = M.bThinks && M.State != SAttack;
            M.Blocker = -1;
            const bool bSlips = M.SlipLeft > 0.f && !M.SlipWay.IsNearlyZero();
            const bool bPlanted = M.bWalks && M.AfterLeft > 0.f && M.Style->NumCombos > 0 && !SaudBrain::AfterMoves(M.Style->After);
            if (M.bWalks && !bSlips && !bPlanted) M.Blocker = LineCheck(static_cast<int>(I));
        }
    }

    // ============================================================ steps/IK: the game thread

    int NewestClip(const FBody& B) const { return B.Fade.Num > 0 ? B.Fade.Layers[0].Clip : -1; }
    bool NewestTurns(const FBody& B) const { const int C = NewestClip(B); return C >= 0 && Book.bTurns[C]; }
    float WeightOf(const FBody& B, const bool (&Of)[FClipBook::NumClips]) const
    {
        float W = 0.f;
        for (int I = 0; I < B.Fade.Num; ++I)
        {
            if (B.Fade.Layers[I].Clip >= 0 && Of[B.Fade.Layers[I].Clip]) W += B.Fade.Layers[I].Weight;
        }
        return FMath::Clamp(W, 0.f, 1.f);
    }

    /** USaudMotionComponent::PlayPicked: the clip his state calls for. */
    void PlayPicked(FMan& M, float Dt)
    {
        FBody& B = M.Body;
        SaudFeel::FMotionInput In;
        In.State = M.State;
        In.bBlocking = M.bBlocking;
        In.bLastHitHeavy = M.bLastHitHeavy;
        In.LastBlow = SaudFeel::BlowOf(M.LastHitRow >= 0 ? BlowTable[M.LastHitRow].Row : "None");
        In.bDying = M.Health <= 0.f;
        In.GettingUp = M.GettingUp;
        In.BlockGive = M.BlockGive;
        In.bBlockGiveHeavy = M.bBlockGiveHeavy;
        In.Parry = M.ParryShow;
        In.bParried = M.bParriedReel;
        const FVector Flat(M.Velocity.X, M.Velocity.Y, 0.0);
        In.Speed = static_cast<float>(Flat.Size());
        In.Facing = B.bTurnKnown ? SaudSteer::DirOf(B.LastYaw + B.Turn.Hips) : M.Facing;
        In.Heading = Flat.IsNearlyZero() ? In.Facing : Flat.GetSafeNormal();
        In.bFree = M.bFree;
        In.bGaits = M.SetId == 0;
        In.RunSpeed = M.RunSpeed;
        In.Current = B.bShown ? B.Shown : EClip::Guard;
        const bool bTurnStarted = B.TurnHold.Step(M.Loco.Turn, M.Loco.Serial, Dt);
        In.Turn = B.TurnHold.Turn;

        EClip Clip = SaudFeel::Pick(In);
        const SaudFeel::EKind Kind = SaudFeel::KindOf(Clip);
        if (Kind == SaudFeel::EKind::Strike || Kind == SaudFeel::EKind::Reel || Kind == SaudFeel::EKind::Fall || Kind == SaudFeel::EKind::Dash)
        {
            B.TurnHold.Stop();
        }
        if (Clip == EClip::Attack && M.Row < 0) return;
        const int Name = Clip == EClip::Attack ? 1000 + M.Row : static_cast<int>(Clip);
        const bool bSerialMoved = M.MotionSerial != B.PlayingSerial || (bTurnStarted && SaudFeel::IsTurnClip(Clip));
        if (Name == B.PlayingName && !bSerialMoved) return;
        if (B.bShown && SaudFeel::KeepsClip(B.Shown, Clip, bSerialMoved)) return;

        int Id = Clip == EClip::Attack ? Book.OfBlow[M.SetId][M.Row] : Book.Of[M.SetId][static_cast<int>(Clip)];
        if (Id < 0 && Clip != EClip::Attack)
        {
            const SaudFeel::FClipChain Chain = SaudFeel::FallbackChain(Clip, SaudSteer::ErrorDeg(In.Facing, In.Heading));
            for (int I = 1; I < Chain.Num && Id < 0; ++I)
            {
                Id = Book.Of[M.SetId][static_cast<int>(Chain.Clip[I])];
                if (Id >= 0 && SaudFeel::StandsInQuietly(Clip)) Clip = Chain.Clip[I];
            }
        }
        const bool bRestart = SaudFeel::Restarts(Clip, bSerialMoved);
        B.PlayingName = Name;
        B.PlayingSerial = M.MotionSerial;
        if (Id < 0) return;
        const SaudFeel::FCut Cut = B.bShown ? SaudFeel::CutBetween(B.Shown, Clip, bRestart, M.Set) : SaudFeel::FCut();
        B.Fade.Play(Id, Book.Plants[Id]->Seconds, SaudFeel::Loops(Clip), bRestart, Cut.Seconds, Cut.bMatchPhase, Cut.ShareShift, Cut.StartShare);
        B.Shown = Clip;
        B.bShown = true;
    }

    /** USaudMotionAnimInstance::NativeUpdateAnimation, for every man in the
        world, the dead ones too. */
    void Animate(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        const double LastUpdate = B.Clock;
        PlayPicked(M, Dt);
        float Rate = 1.f;
        if (B.Fade.Num > 0 && B.Fade.Layers[0].bLoop && !NewestTurns(B))
        {
            Rate = SaudIK::StrideRateMeasured(static_cast<float>(M.Velocity.Size2D()), Book.Plants[NewestClip(B)]->Stride, M.Size);
        }
        B.Fade.Advance(Dt, Rate);
        B.Clock += Dt;
        F.Clock = B.Clock;
        SaudIK::MixDown(B.Fade, Book.Plants, FClipBook::NumClips, F.ClipDown);
        F.bTeleported = B.bTurnKnown && SaudIK::Teleported(B.LastAt, M.At);
        UpdateFeet(M, SaudIK::TraceUnderHim(B.bDrawn, F.bTeleported, B.DrawnClock, LastUpdate), Dt);
        UpdateStrike(Index, Dt);
        UpdateBlock(Index, Dt);
        UpdateTurn(Index, Dt);
        UpdateGuardAndPosture(M, Dt);
    }

    /** UpdateFeet, up to its traces. */
    void UpdateFeet(FMan& M, bool bUnderHim, float Dt)
    {
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        const bool bFalling = M.AirLeft > 0.f, bAttacking = M.State == SAttack;
        B.AirTime = bFalling ? B.AirTime + Dt : 0.f;
        F.Velocity = FVector(M.Velocity.X, M.Velocity.Y, 0.0);
        const float Speed = static_cast<float>(F.Velocity.Size());
        const bool bGuardUp = SaudIK::GuardUp(M.bBlocking, M.State == SIdle || M.State == SWalk, M.State == SBlock, M.GettingUp) && !NewestTurns(B);
        const bool bShoved = B.Shove.Step(bGuardUp, bFalling && B.AirTime <= SaudIK::AirGrace, Dt, Speed, M.Size);
        const bool bGround = !bFalling || SaudIK::AirIsGround(B.AirTime, -static_cast<float>(M.Velocity.Z), Gravity, bShoved);
        F.bFeetWanted = bGround && M.State != SDown && M.State != SDead && M.State != SDash;
        const bool bStanding = Speed < SaudFeel::WalkThreshold;
        F.bSettleFeet = bStanding && !bAttacking;
        const SaudPlants::FClip* Newest = NewestClip(B) >= 0 ? Book.Plants[NewestClip(B)] : nullptr;
        F.bHoldFeet = Newest && SaudIK::HoldsFeetMeasured(bAttacking, bStanding, Newest->Stride, bGuardUp, Speed, M.Size, bShoved);
        F.bStopping = SaudIK::Stopping(B.Fade, Book.Plants, FClipBook::NumClips);
        F.ReleaseSeconds = SaudIK::ReleaseFor(Newest);
        F.StepSeconds = B.ShuffleSeconds;

        SaudIK::StepLean(B.Lean, F.Velocity, SaudSteer::WalkShare * M.RunSpeed, M.RunSpeed, F.bFeetWanted, Dt, F.bTeleported);
        FVector Axis;
        float Degrees = 0.f;
        SaudIK::LeanAxisAngle(B.Lean, Axis, Degrees);
        F.LeanAxis = SaudIK::DirToMesh(MeshOf(M), Axis).GetSafeNormal();
        F.LeanDegrees = F.LeanAxis.IsNearlyZero() ? 0.f : Degrees;

        F.StrikeLeg = -1;
        char Side = 0;
        if (bAttacking && M.Row >= 0 && SaudIK::StrikingLimb(BlowTable[M.Row].Row, M.Set, Side) == SaudIK::ELimb::Leg) F.StrikeLeg = Side == 'r' ? 1 : 0;
        for (int S = 0; S < 2 && F.bFeetWanted; ++S)
        {
            F.TraceAt[S][0] = bUnderHim ? Socket(M, M.Pose.J.Ankle[S]) : B.Heel[S].Ahead(Dt);
            F.TraceAt[S][1] = bUnderHim ? Socket(M, M.Pose.J.Ball[S]) : B.Ball[S].Ahead(Dt);
        }
    }

    /** UpdateStrike: the man his limb is drawn to, and where on him. */
    void UpdateStrike(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        const FBlowDef* A = M.State == SAttack && M.Row >= 0 ? &BlowTable[M.Row] : nullptr;
        const SaudIK::FStrike Kind = A ? SaudIK::StrikeOf(A->Row, M.Set) : SaudIK::FStrike();
        const bool bLive = Kind.Limb != SaudIK::ELimb::None;
        const int RowId = A ? M.Row : -1;
        if (B.Track.NewSwing(bLive, RowId, M.Elapsed))
        {
            B.Track = SaudIK::FStrikeTrack();
            B.Strike = Kind;
            B.Victim = -1;
            B.StrikeGuarded = SaudIK::FRamp();
            B.StrikeMark = B.StrikeLow = FVector::ZeroVector;
        }
        int Victim = -1;
        bool bLost = false;
        if (bLive)
        {
            const float Reach = ReachOf(Index);
            const size_t First = Index == 0 ? 1 : 0, End = Index == 0 ? Men.size() : 1;
            if (B.Track.bHeld)
            {
                const FMan* Held = B.Victim >= 0 ? &Men[static_cast<size_t>(B.Victim)] : nullptr;
                if (Held && CanBeStruck(*Held) && SaudIK::InBlowBox(M.At, M.Facing, Held->At, Reach, A->Lateral)) Victim = B.Victim;
                else bLost = true;
            }
            else if (!B.Track.bSpent && SaudIK::ContactAlpha(M.Elapsed, A->Startup, A->Active, SaudIK::ContactLeadIn, A->bMultiHit) > 0.f)
            {
                for (size_t I = First; I < End && Victim < 0; ++I)
                {
                    if (CanBeStruck(Men[I]) && SaudArena::InHitbox(M.At, M.Facing, Men[I].At, Reach, A->Lateral)) Victim = static_cast<int>(I);
                }
                int Nearest = -1;
                double Best = std::numeric_limits<double>::max();
                for (size_t I = First; I < End && Victim < 0; ++I)
                {
                    if (!CanBeStruck(Men[I]) || !SaudIK::InBlowBox(M.At, M.Facing, Men[I].At, Reach, A->Lateral)) continue;
                    const FVector Gap(Men[I].At.X - M.At.X, Men[I].At.Y - M.At.Y, 0.0);
                    if (Gap.SizeSquared() < Best)
                    {
                        Best = Gap.SizeSquared();
                        Nearest = static_cast<int>(I);
                    }
                }
                if (Victim < 0) Victim = Nearest;
                if (Victim >= 0) B.Victim = Victim;
            }
        }
        const bool bWasHeld = B.Track.bHeld;
        B.Track.Step(bLive, RowId, M.Elapsed, A ? A->Startup : 0.f, A ? A->Active : 0.f, A && A->bMultiHit, Victim >= 0, bLost, Dt);

        if (Victim >= 0 && (B.Track.FreshMark() || !bWasHeld))
        {
            const FMan& V = Men[static_cast<size_t>(Victim)];
            const FVector MarkW = SaudIK::MarkPoint(Socket(V, BoneAt(V, B.Strike.Bone)), V.At, M.At, B.Strike.Mark, V.Size, V.Facing);
            const FVector LowW = SaudIK::MarkPoint(Socket(V, V.Pose.J.Pelvis), V.At, M.At, FVector(SaudIK::BeltForward, 0.0, 0.0), V.Size, V.Facing);
            const FVector Root = LimbRoot(M, B.Strike.Limb, B.Strike.Side);
            const FVector StopW = SaudIK::MeetPoint(MarkW, Root, (SaudIK::BlockStandOff + SaudIK::BlockFaceGap) * V.Size);
            const bool bGuarded = V.bBlocking && V.State != SAttack && SaudArena::Covers(V.Facing, M.At - V.At);
            B.StrikeGuarded.Step(bGuarded, Dt, SaudIK::ContactLeadIn, SaudIK::ContactLeadIn);
            const double G = B.StrikeGuarded.Value();
            const SaudIK::FBasis Mesh = MeshOf(M);
            B.StrikeMark = SaudIK::ToMesh(Mesh, MarkW + (StopW - MarkW) * G);
            B.StrikeLow = SaudIK::ToMesh(Mesh, LowW + (StopW - LowW) * G);
        }
        F.StrikeAlpha = B.Track.Alpha();
        F.StrikeTip = F.StrikeAlpha > 0.f ? B.Strike.Tip : SaudIK::ETip::None;
        F.StrikeSide = B.Strike.Side == 'r' ? 1 : 0;
        F.StrikeMark = B.StrikeMark;
        F.StrikeLow = B.StrikeLow;
        F.StrikeSkin = SaudIK::SkinOf(B.Strike, 1.f);
    }

    /** UpdateBlock: the blow his guard goes to meet. */
    void UpdateBlock(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        int From = -1;
        if (SaudIK::GuardUp(M.bBlocking, M.State == SIdle || M.State == SWalk, M.State == SBlock, M.GettingUp))
        {
            Seen.clear();
            Whose.clear();
            int HeldAt = -1;
            const size_t First = Index == 0 ? 1 : 0, End = Index == 0 ? Men.size() : 1;
            for (size_t I = First; I < End; ++I)
            {
                const FMan& A = Men[I];
                char Side = 0;
                if (A.State != SAttack || A.Row < 0) continue;
                const FBlowDef& D = BlowTable[A.Row];
                if (SaudIK::StrikingLimb(D.Row, A.Set, Side) == SaudIK::ELimb::None) continue;
                if (!SaudIK::InBlowBox(A.At, A.Facing, M.At, ReachOf(static_cast<int>(I)), D.Lateral) || !SaudArena::Covers(M.Facing, A.At - M.At)) continue;
                if (static_cast<int>(I) == B.BlockMan && A.Row == B.BlockRow && A.Elapsed >= B.BlockClock) HeldAt = static_cast<int>(Seen.size());
                SaudIK::FBlowSeen Blow;
                Blow.Elapsed = A.Elapsed;
                Blow.Startup = D.Startup;
                Blow.Active = D.Active;
                Seen.push_back(Blow);
                Whose.push_back(static_cast<int>(I));
            }
            const int Pick = SaudIK::ChooseBlow(Seen.data(), static_cast<int>(Seen.size()), HeldAt, B.Block.Free());
            if (Pick >= 0)
            {
                From = Whose[static_cast<size_t>(Pick)];
                if (Pick != HeldAt)
                {
                    B.BlockMan = From;
                    B.BlockRow = Men[static_cast<size_t>(From)].Row;
                    B.Block.Take(SaudIK::BlowSchedule(Seen[static_cast<size_t>(Pick)]));
                }
            }
        }
        if (From >= 0)
        {
            const FMan& A = Men[static_cast<size_t>(From)];
            B.BlockClock = A.Elapsed;
            const SaudIK::FStrike K = SaudIK::StrikeOf(BlowTable[B.BlockRow].Row, A.Set);
            SaudIK::FBlowSeen Blow;
            Blow.Elapsed = A.Elapsed;
            Blow.Startup = BlowTable[B.BlockRow].Startup;
            Blow.Active = BlowTable[B.BlockRow].Active;
            const FVector Mark = SaudIK::MarkPoint(Socket(M, BoneAt(M, K.Bone)), M.At, A.At, K.Mark, M.Size, M.Facing);
            B.BlockMeet = SaudIK::MeetPoint(Mark, LimbRoot(A, K.Limb, K.Side), SaudIK::BlockStandOff * M.Size);
            B.BlockSide = SaudIK::CoverSide(K.Side) == 'r' ? 1 : 0;
            B.bBlockHigh = K.Bone == SaudIK::EMarkBone::Head;
            B.Block.Step(true, SaudIK::BlowSchedule(Blow), Dt);
        }
        else
        {
            B.BlockMan = -1;
            B.Block.Step(false, 0.f, Dt);
        }
        F.BlockAlpha = B.Block.Alpha();
        F.BlockSide = B.BlockSide;
        F.bBlockHigh = B.bBlockHigh;
        F.BlockMeet = SaudIK::ToMesh(MeshOf(M), B.BlockMeet);
    }

    /** UpdateTurn: the hips after a facing that snaps, and who he looks at:
        Saud chooses among every living man, an enemy has only Saud. */
    void UpdateTurn(int Index, float Dt)
    {
        FMan& M = Men[static_cast<size_t>(Index)];
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        const float Yaw = SaudSteer::YawOf(M.Facing);
        const float Turned = B.bTurnKnown ? SaudIK::WrapDegrees(Yaw - B.LastYaw) : 0.f;
        B.LastYaw = Yaw;
        B.LastAt = M.At;
        B.bTurnKnown = true;
        const bool bLying = M.State == SDown || M.State == SDead;
        const int Victim = B.Track.bHeld && B.Track.Row >= 0 ? B.Victim : -1;
        Looks.clear();
        Whose.clear();
        const size_t First = Index == 0 ? 1 : 0, End = Index == 0 ? Men.size() : 1;
        for (size_t I = First; I < End; ++I)
        {
            const FMan& T = Men[I];
            if (!IsAlive(T)) continue;
            const int Who = static_cast<int>(I);
            const FBlowDef* A = T.State == SAttack && T.Row >= 0 ? &BlowTable[T.Row] : nullptr;
            const bool bSwinging = A && SaudIK::Threatens(T.Elapsed, A->Startup, A->Active);
            SaudIK::FLookCandidate C;
            C.Centre = T.At;
            C.bThreat = bSwinging && SaudIK::InBlowBox(T.At, T.Facing, M.At, ReachOf(Who), A->Lateral);
            C.bVictim = Victim == Who;
            C.bCurrent = B.LookAt == Who;
            C.bWasThreat = C.bCurrent && B.bLookAtThreat && bSwinging;
            Looks.push_back(C);
            Whose.push_back(Who);
        }
        const int Pick = SaudIK::ChooseLook(Looks.data(), static_cast<int>(Looks.size()), M.At, M.Facing);
        const int Target = Pick >= 0 ? Whose[static_cast<size_t>(Pick)] : -1;
        const bool bNewLook = Target != B.LookAt;
        B.LookAt = Target;
        B.bLookAtThreat = Pick >= 0 && (Looks[static_cast<size_t>(Pick)].bThreat || Looks[static_cast<size_t>(Pick)].bWasThreat);
        float RawYaw = 0.f, Pitch = 0.f;
        if (Target >= 0)
        {
            const FMan& T = Men[static_cast<size_t>(Target)];
            SaudIK::LookAngles(M.At, Socket(M, M.Pose.J.Head), M.Facing, T.At, Socket(T, T.Pose.J.Head), RawYaw, Pitch);
        }
        const bool bTurnClip = NewestTurns(B);
        const float TurnClip = bTurnClip ? B.Fade.Layers[0].Weight : -1.f;
        float ClipStartYaw = 0.f, ClipLeft = -1.f;
        if (bTurnClip && Book.TurnDone[NewestClip(B)] > 0)
        {
            const int C = NewestClip(B);
            ClipStartYaw = Book.TurnYaw[C];
            ClipLeft = SaudIK::TurnClipLeft(B.Fade.Layers[0].Time, Book.Plants[C]->Frames, Book.TurnDone[C]);
        }
        SaudIK::TurnStep(B.Turn, Turned, RawYaw, Pitch, M.State != SHit && !bLying && Target >= 0, bLying, M.State == SAttack, F.bTeleported, Dt,
                         TurnClip, ClipStartYaw, ClipLeft, bNewLook, B.Fade.Serial);
        const SaudIK::FChainTurn Chain = SaudIK::ShareTurn(B.Turn);
        F.HipsYaw = Chain.Hips;
        SaudIK::PitchAxes(Chain, SaudIK::DirToMesh(MeshOf(M), M.Facing).GetSafeNormal(), Up, F.ChainAxis);
        for (int I = 0; I < SaudIK::ChainBones; ++I)
        {
            F.ChainYaw[I] = Chain.Yaw[I];
            F.ChainPitch[I] = Chain.Pitch[I];
        }
        F.bChain = B.Turn.Weight.Value() > 0.f;
    }

    /** UpdateGuard and UpdatePosture. */
    void UpdateGuardAndPosture(FMan& M, float Dt)
    {
        FBody& B = M.Body;
        FHandover& F = M.Hand;
        const bool bStance = (M.State == SIdle || M.State == SWalk) && M.GettingUp <= 0.f;
        const bool bSwinging = M.State == SAttack && M.Row >= 0;
        char Side = 0;
        const SaudIK::ELimb Limb = bSwinging ? SaudIK::StrikingLimb(BlowTable[M.Row].Row, M.Set, Side) : SaudIK::ELimb::None;
        F.Stand = WeightOf(B, Book.bStand);
        for (int S = 0; S < 2; ++S)
        {
            const bool bThrowing = Limb == SaudIK::ELimb::Arm && Side == (S ? 'r' : 'l');
            B.Guard[S].Step(bStance || M.State == SBlock || (bSwinging && !bThrowing), Dt, SaudIK::ContactLeadOut, SaudIK::ContactLeadOut);
            F.GuardAlpha[S] = B.Guard[S].Value() * (1.f - F.Stand);
        }
        F.bPosture = B.Stance && bStance && !M.bBlocking;
        F.bPostureTwist = F.bPosture && F.bSettleFeet && !NewestTurns(B);
        F.Gait = WeightOf(B, Book.bGait);
    }

    // ============================================================ steps/IK: the worker threads

    /** A bone turned with what it carries: SaudIK::TurnJoints, and the arms
        with anything under the neck. Stands in for the engine's own bone
        turns, so it is not timed. */
    static void TurnBone(FPose& P, SaudIK::EPostureBone Bone, const FVector& Axis, float Degrees)
    {
        const int B = static_cast<int>(Bone);
        if (B <= static_cast<int>(SaudIK::EPostureBone::Spine03))
        {
            const FVector Pivot = B == 0 ? P.J.Pelvis : P.J.Spine[B - 1];
            const float R = FMath::DegreesToRadians(Degrees);
            for (int S = 0; S < 2; ++S)
            {
                for (FVector* Q : { &P.Elbow[S], &P.Hand[S], &P.Knuckles[S] }) *Q = Pivot + SaudIK::RotateAbout(*Q - Pivot, Axis, R);
            }
        }
        SaudIK::TurnJoints(P.J, Bone, Axis, Degrees);
    }

    /** FSaudMotionProxy::Evaluate, once the clips are blended: only for a man
        who is drawn. Twice the clock stops while his bones are turned. */
    void Solve(FMan& M)
    {
        using namespace SaudIK;
        FBody& B = M.Body;
        const FHandover& F = M.Hand;
        FPose& P = M.Pose;
        const SaudStances::FJoints Raw = P.J;           // as the clip has him
        const double Gap = B.LastClock < 0.0 ? 0.0 : F.Clock - B.LastClock;
        const float Dt = FMath::Clamp(static_cast<float>(Gap), 0.f, .25f);
        B.LastClock = F.Clock;

        // the feet's plan
        FFeetIn In;
        In.Mesh = MeshOf(M);
        In.bWanted = F.bFeetWanted;
        In.bHold = F.bHoldFeet;
        In.bSettle = F.bSettleFeet;
        In.bTeleported = F.bTeleported || Gap > .5;     // MissedSeconds
        In.bBlending = B.Fade.Num > 1;
        In.bStopping = F.bStopping;
        In.ReleaseSeconds = F.ReleaseSeconds;
        In.StepSeconds = F.StepSeconds;
        In.Velocity = F.Velocity;
        In.ClipSerial = B.Fade.Serial;
        In.ClipTime = B.Fade.Num > 0 ? B.Fade.Layers[0].Time : 0.f;
        const SaudStances::FJoints& Rest = RestOf(B);
        for (int S = 0; S < 2; ++S)
        {
            FFootIn& Foot = In.Foot[S];
            In.Down[S] = F.ClipDown[S];
            Foot.Hip = Raw.Hip[S];
            Foot.Ankle = Raw.Ankle[S];
            Foot.Ball = Raw.Ball[S];
            Foot.LegLength = static_cast<float>(FVector::Dist(Raw.Hip[S], Raw.Knee[S]) + FVector::Dist(Raw.Knee[S], Raw.Ankle[S]));
            Foot.ToeDir = Foot.FootFwd = FVector(Raw.Ball[S].X - Raw.Ankle[S].X, Raw.Ball[S].Y - Raw.Ankle[S].Y, 0.0).GetSafeNormal();
            Foot.AnkleRest = static_cast<float>(std::fmin(Rest.Ankle[0].Z, Rest.Ankle[1].Z));
            Foot.BallRest = static_cast<float>(std::fmin(Rest.Ball[0].Z, Rest.Ball[1].Z));
            Foot.bStrike = F.StrikeLeg == S;
            for (int K = 0; K < 2; ++K)
            {
                FGroundPoint& G = K ? Foot.BallGround : Foot.HeelGround;
                G.bHit = F.Ground[S][K].bHit;
                G.Point = ToMesh(In.Mesh, F.Ground[S][K].Point);
                G.Normal = DirToMesh(In.Mesh, F.Ground[S][K].Normal);
            }
        }
        const FFeetPlan Plan = StepFeet(B.Feet, In, Dt);
        const bool bFeet = Plan.Alpha > 0.f;
        Watch.Lap();

        // the pelvis, and the lean
        FVector BodyUp = Up;
        if (bFeet)
        {
            P.Each([&Plan](FVector& Q) { Q += Plan.Pelvis; });
            if (F.LeanDegrees > .01f)
            {
                TurnBone(P, EPostureBone::Pelvis, F.LeanAxis, F.LeanDegrees * Plan.Alpha);
                BodyUp = RotateAbout(Up, F.LeanAxis, FMath::DegreesToRadians(F.LeanDegrees * Plan.Alpha));
            }
        }
        // the trunk, the neck and the head after his look
        if (F.bChain)
        {
            for (int I = 0; I < ChainBones; ++I)
            {
                const EPostureBone Bone = static_cast<EPostureBone>(I + 1);
                TurnBone(P, Bone, Up, F.ChainYaw[I]);
                TurnBone(P, Bone, F.ChainAxis[I], F.ChainPitch[I]);
            }
        }
        Watch.Skip();
        // the posture
        SaudStances::FJoints Posed = P.J;
        FPostureIn PIn;
        for (int S = 0; S < 2; ++S) Posed.Ball[S] = bFeet ? Plan.Foot[S].Ball : Raw.Ball[S];
        PIn.Up = Up;
        PIn.BodyUp = BodyUp;
        PIn.bOn = F.bPosture;
        PIn.bTwist = F.bPostureTwist;
        PIn.FeetShare = bFeet ? Plan.Alpha : 0.f;
        PIn.Gait = F.Gait;
        PIn.Stand = F.Stand;
        if (B.Stance)
        {
            const FPostureFix Fix = StepPosture(B.Posture, PIn, Posed, *B.Stance, Dt);
            Watch.Lap();
            for (int I = 0; I < Fix.Num; ++I) TurnBone(P, Fix.Turn[I].Bone, Fix.Turn[I].Axis, Fix.Turn[I].Degrees);
            Watch.Skip();
        }

        // the legs, from where the hips ended up (they hang from them as the clip has them)
        for (int S = 0; S < 2 && bFeet; ++S)
        {
            const FVector Hip = P.J.Hip[S], KneeAt = Hip + (Raw.Knee[S] - Raw.Hip[S]), AnkleAt = Hip + (Raw.Ankle[S] - Raw.Hip[S]);
            const FFootPose Q = FinishFoot(B.Feet.Hold[S], Plan.Foot[S], In.Foot[S], Hip, Dt);
            const FVector Pole = LegPole(Hip, KneeAt, AnkleAt, Q.Ankle, In.Foot[S].FootFwd, In.Foot[S].LegLength);
            const FTwoBone Leg = TwoBone(Hip, KneeAt, AnkleAt, Q.Ankle, Pole);
            P.J.Knee[S] = Leg.Mid;
            P.J.Ankle[S] = Leg.End;
            P.J.Ball[S] = Leg.End + RotateAbout(Swing(Raw.Ball[S] - Raw.Ankle[S], Up, Q.Tilt), Q.RollAxis, Q.Roll);
        }

        // the guard carried with his face
        const float FaceYaw = F.ChainYaw[3] + F.ChainYaw[4];
        for (int S = 0; S < 2 && F.bChain; ++S)
        {
            if (F.GuardAlpha[S] <= 0.f || FMath::Abs(FaceYaw) < .01f) continue;
            const FCarry C = Carry(P.Hand[S], P.J.Neck, Up, FaceYaw);
            PlaceArm(P, S, TwoBone(P.J.Shoulder[S], P.Elbow[S], P.Hand[S], C.Fist, P.Elbow[S], F.GuardAlpha[S]));
        }
        // the guard gone to meet a blow
        if (F.BlockAlpha > 0.f)
        {
            const int S = F.BlockSide;
            PlaceArm(P, S, Cover(P.J.Shoulder[S], P.Elbow[S], P.Hand[S], F.BlockMeet, F.bBlockHigh, F.BlockAlpha, Up, P.Hand[1 - S], 1.f));
        }
        // the strike drawn to its mark
        if (F.StrikeAlpha > 0.f && F.StrikeTip == ETip::Knee)
        {
            const int S = F.StrikeSide;
            const FVector Hip = P.J.Hip[S], KneeAt = P.J.Knee[S];
            const FVector Aim = KneeAim(Hip, KneeAt, F.StrikeMark, F.StrikeLow, F.StrikeSkin);
            const float Open = B.Gate.Step(SwingGate(Hip, KneeAt, Aim, false), Dt);
            const FVector To = KneeSwing(Hip, KneeAt, Aim, F.StrikeAlpha * Open);
            for (FVector* Q : { &P.J.Knee[S], &P.J.Ankle[S], &P.J.Ball[S] }) *Q = Hip + Swing(*Q - Hip, KneeAt - Hip, To - Hip);
        }
        else if (F.StrikeAlpha > 0.f && F.StrikeTip != ETip::None)
        {
            const int S = F.StrikeSide;
            const bool bArm = F.StrikeTip == ETip::Knuckles;
            const FVector Root = bArm ? P.J.Shoulder[S] : P.J.Hip[S], Middle = bArm ? P.Elbow[S] : P.J.Knee[S];
            const FVector End = bArm ? P.Hand[S] : P.J.Ankle[S], Tip = bArm ? P.Knuckles[S] : P.J.Ball[S];
            const float Reach = static_cast<float>(FVector::Dist(Root, Middle) + FVector::Dist(Middle, Tip)) * MaxStretch;
            const FVector Mark = ReachableMark(Root, Reach, F.StrikeMark, F.StrikeLow, static_cast<float>(Tip.Z));
            const FVector Aim = MeetPoint(Mark, Root, F.StrikeSkin);
            const float Open = B.Gate.Step(SwingGate(Root, Tip, Aim, bArm, Up), Dt);
            const FVector Apart = Root - P.J.Shoulder[1 - S];
            const FTwoBone To = SolveStrike(Root, Middle, Tip, Aim, F.StrikeAlpha * Open, bArm ? -Up : FVector::ZeroVector,
                                            bArm ? FVector(Apart.X, Apart.Y, 0.0).GetSafeNormal() : FVector::ZeroVector);
            const FVector EndTo = RigidEnd(Middle, End, Tip, To);
            (bArm ? P.Elbow[S] : P.J.Knee[S]) = To.Mid;
            (bArm ? P.Hand[S] : P.J.Ankle[S]) = EndTo;
            (bArm ? P.Knuckles[S] : P.J.Ball[S]) = To.End;
        }
        else B.Gate.Reset();

        // where the feet were drawn, for the next frame's traces
        for (int S = 0; S < 2; ++S)
        {
            if (In.bTeleported) B.Heel[S] = B.Ball[S] = FFootTrack();
            B.Heel[S].Push(ToWorld(In.Mesh, P.J.Ankle[S]), Dt);
            B.Ball[S].Push(ToWorld(In.Mesh, P.J.Ball[S]), Dt);
        }
        B.bDrawn = true;
        B.DrawnClock = F.Clock;
    }

    static void PlaceArm(FPose& P, int S, const SaudIK::FTwoBone& To)
    {
        P.Elbow[S] = To.Mid;
        P.Hand[S] = To.End;
        P.Knuckles[S] = To.End + (To.End - To.Mid).GetSafeNormal() * 9.0;
    }

    // ============================================================ the HUD

    /** APlayerController::ProjectWorldLocationToScreen, through the game's camera. */
    bool Project(const FVector& Spot, float& X, float& Y) const
    {
        const FVector D = Spot - Eye;
        const double Deep = FVector::DotProduct(D, EyeFwd);
        if (Deep < 10.0) return false;
        const double PerCm = .5 * Page.ScreenW / (Deep * std::tan(.5 * FMath::DegreesToRadians(SaudCamera::HFovDeg)));
        X = static_cast<float>(.5 * Page.ScreenW + FVector::DotProduct(D, EyeRight) * PerCm);
        Y = static_cast<float>(.5 * Page.ScreenH - FVector::DotProduct(D, EyeUp) * PerCm);
        return true;
    }

    /** ASaudHUD::DrawHUD: GatherStreet and GatherBoss go through every enemy
        there is, the dead ones too. */
    void DrawHud(float Real, float Dt)
    {
        SaudHud::FHudState State;
        State.Clock = RealClock;
        for (size_t I = 1; I < Men.size(); ++I)
        {
            FMan& M = Men[I];
            // AddWarnRing: a heavy strike on its wind-up, bosses too
            if (M.State == SAttack && M.Row >= 0 && BlowTable[M.Row].bHeavy && M.Elapsed < BlowTable[M.Row].Startup
                && State.NumWarn < SaudHud::MaxWarnRings)
            {
                const FVector Centre = M.At + FVector(0.0, 0.0, SaudHud::WarnCentreCm * M.Size - HalfHeight);
                float X, Y, TopX, TopY;
                if (Project(Centre, X, Y) && Project(Centre + FVector(0.0, 0.0, SaudHud::WarnRadiusCm * M.Size), TopX, TopY))
                {
                    State.Warn[State.NumWarn++] = { X, Y, std::hypot(TopX - X, TopY - Y) };
                }
            }
            if (M.Style->bBoss) continue;
            M.SinceHurt = M.HudHealth >= 0.f && M.Health < M.HudHealth ? 0.f : M.SinceHurt + Real;
            M.HudHealth = M.Health;
            M.Ghost.Tick(M.Health / M.MaxHealth, Real);
            if (!IsAlive(M) || M.SinceHurt > SaudHud::EnemyBarSeconds || State.NumStreet >= SaudHud::MaxStreetBars) continue;
            SaudHud::FStreetBar Bar;
            if (!Project(M.At + FVector(0.0, 0.0, 115.0), Bar.X, Bar.Y)) continue;
            Bar.Fill = M.Health / M.MaxHealth;
            Bar.Ghost = M.Ghost.Value;
            State.Street[State.NumStreet++] = Bar;
        }
        const FMan& Saud = Men[0];
        SinceCombo = Combo > LastCombo ? 0.f : SinceCombo + Real;
        LastCombo = Combo;
        PlayerGhost.Tick(Saud.Health / Saud.MaxHealth, Real);
        State.Combo = Combo;
        State.SinceCombo = SinceCombo;
        State.Health = Saud.Health / Saud.MaxHealth;
        State.Ghost = PlayerGhost.Value;
        State.Stamina = Saud.Stamina / Saud.MaxStamina;
        SinceDenied = Denials > LastDenials ? 0.f : SinceDenied + Real;
        LastDenials = Denials;
        State.SinceDenied = SinceDenied;
        State.Rage = Rage / RageMax;
        State.bRageReady = Rage >= RageMax;
        State.Kits = 2;
        if (BossMan < 0 || !IsAlive(Men[static_cast<size_t>(BossMan)]))
        {
            BossMan = -1;
            float Best = std::numeric_limits<float>::max();
            for (size_t I = 1; I < Men.size(); ++I)
            {
                if (!Men[I].Style->bBoss || !IsAlive(Men[I])) continue;
                const float D = SaudArena::Flat(Men[I].At - Saud.At);
                if (D < Best)
                {
                    Best = D;
                    BossMan = static_cast<int>(I);
                }
            }
            BossGhost = SaudHud::FGhost();
            if (BossMan >= 0)
            {
                BossGhost.Value = BossGhost.Last = Men[static_cast<size_t>(BossMan)].Health / Men[static_cast<size_t>(BossMan)].MaxHealth;
                BossFoundAt = RealClock;
            }
        }
        if (BossMan >= 0)
        {
            const FMan& Boss = Men[static_cast<size_t>(BossMan)];
            State.bBoss = true;
            State.BossHealth = Boss.Health / Boss.MaxHealth;
            BossGhost.Tick(State.BossHealth, Real);
            State.BossGhost = BossGhost.Value;
            State.bBossEnraged = Boss.bEnraged;
            State.BossSince = RealClock - BossFoundAt;
        }
        SaudHud::Build(Page, State, HudList);

        SaudSystem::FClock Clock;           // USaudSystemSubsystem::Advance
        Clock.Real = Real;
        Clock.World = Dt;
        System.Tick(Clock);
        for (int I = 0; I < System.NumOpened; ++I)
        {
            const SaudSystem::EKind Kind = System.Opened[I];
            SysFx.Add(Kind == SaudSystem::EKind::LevelUp ? SaudAnime::ESystemFx::LevelUp
                    : Kind == SaudSystem::EKind::QuestComplete ? SaudAnime::ESystemFx::QuestComplete : SaudAnime::ESystemFx::None);
        }
        SaudSystem::Build(Page, System, SysList);
        Count.MostBars = std::max(Count.MostBars, State.NumStreet);
        Count.Overflows += HudList.bOverflow || SysList.bOverflow || SysList.Shapes.bOverflow ? 1 : 0;
    }

    // ============================================================ the rest: once a frame

    /** ASaudCharacter::Tick's own clocks, and UpdateCamera. */
    void TickSaudAndCamera(float Real, float Dt)
    {
        ComboLeft -= Dt;
        if (ComboLeft <= 0.f) Combo = 0;
        Mana = FMath::Min(SaudFire::MaxMana, Mana + SaudFire::ManaRegenPerSecond * Dt);
        Fire.Tick(Dt, SaudFire::Lit(true, Mana));

        Spots.clear();
        for (size_t I = 1; I < Men.size(); ++I)
        {
            if (IsAlive(Men[I])) Spots.push_back(Men[I].At);
        }
        SaudCamera::FInputs In;
        In.Dt = Real;
        In.Saud = Men[0].At;
        In.Velocity = Men[0].Velocity;
        In.LookX = LookX;
        In.Opponents = Spots.data();
        In.NumOpponents = static_cast<int>(Spots.size());
        View = Cam.Tick(In);
        Watch.Lap();

        // the sphere sweep: the first thing behind him is a wall round the place, 15 m out
        const float Yaw = FMath::DegreesToRadians(View.Yaw), Pitch = FMath::DegreesToRadians(View.Pitch);
        EyeFwd = FVector(FMath::Cos(Pitch) * FMath::Cos(Yaw), FMath::Cos(Pitch) * FMath::Sin(Yaw), FMath::Sin(Pitch));
        EyeRight = FVector(-FMath::Sin(Yaw), FMath::Cos(Yaw), 0.0);
        EyeUp = FVector::CrossProduct(EyeFwd, EyeRight);
        float Soft = View.Arm + SaudCamera::SoftMarginCm, Hard = 1e9f;
        const FVector From = SaudArena::FlatVector(View.Focus - Centre), Back = SaudArena::FlatVector(-EyeFwd);
        const double BB = FVector::DotProduct(Back, Back), FB = FVector::DotProduct(From, Back), FF = FVector::DotProduct(From, From);
        const double Root = FB * FB - BB * (FF - 1500.0 * 1500.0);
        const double Wall = BB > 1e-6 && Root > 0.0 ? (-FB + std::sqrt(Root)) / BB : 1e9;
        if (Wall < Soft) Soft = Hard = static_cast<float>(std::fmax(0.0, Wall));
        Watch.Skip();

        Arm = Cam.WallStep(View.Arm, Soft, Hard, Real);
        Eye = SaudCamera::EyeOf(View.Focus, View.Yaw, View.Pitch, Arm);
        Fades[0] = SaudCamera::FadeStep(Fades[0], Hard < 1e8f, Real);     // UpdateCameraFades: what stands between them
        Fades[1] = SaudCamera::FadeStep(Fades[1], false, Real);
        Watch.Lap();
    }

    /** USaudFeelSubsystem::OnBlow, ASaudCharacter::OnCameraBlow and
        USaudLookSubsystem::OnBlow, for each blow of the frame. */
    void HearBlows()
    {
        for (const FBlowEvent& E : Blows)
        {
            const bool bHeavy = BlowTable[E.Row].bHeavy, bHurt = E.Victim == 0, bHis = E.Attacker == 0;
            Feel.Add(SaudFeel::ForBlow(bHeavy, E.bBlocked, E.bParried, E.bKnockdown, bHurt, bHis));
            if (E.bParried || (bHeavy && !E.bBlocked))
            {
                Cam.Kick(E.bParried ? .8f : 1.f, FVector::DotProduct(E.At - Men[0].At, EyeRight) >= 0.0 ? -1.f : 1.f);
            }
            if (bHis && E.bDying)       // the swing round a boss who falls, or the last man near him
            {
                bool bOthersNear = false;
                for (size_t I = 1; I < Men.size(); ++I)
                {
                    if (static_cast<int>(I) == E.Victim || !IsAlive(Men[I])) continue;
                    if (SaudArena::Flat(Men[I].At - Men[0].At) <= SaudCamera::EngageCm) bOthersNear = true;
                }
                if (Men[static_cast<size_t>(E.Victim)].Style->bBoss || !bOthersNear) Cam.StartOrbit(SaudCamera::EOrbit::Knockout);
            }
            if (SaudAnime::SystemFx::TrailFor(bHis, bHeavy, E.bParried, E.bBurning))
            {
                Trail.Push(E.At, RealClock);
                Trail.Capture(E.bBurning);
            }
            const bool bSuper = bHis && E.Row == Special;
            Look.Add(SaudAnime::ForBlow(bHeavy, E.bBlocked, E.bParried, E.bKnockdown, bHurt, bSuper));
            if (bSuper) Fire.Blast();
            else if (E.bBurning)
            {
                Fire.Burn();
                Look.MarkBurning();
            }
            if (E.bKnockdown || bSuper) Dip.Hit(bSuper ? 8.f : 4.f, .02f);
        }
    }

    /** USaudFeelSubsystem::Tick, USaudLookSubsystem::Tick, the music's dip. */
    void TickPicture(float Real)
    {
        const FMan& S = Men[0];
        RealClock += Real;
        Feel.Tick(Real);
        float Sum = 0.f;            // what goes to the materials and the camera
        if (Feel.ShakePx > 0.f || Feel.Punch > 0.f)
        {
            float P = 0.f, Y = 0.f;
            SaudFeel::ShakeWave(RealClock, P, Y);
            Sum += (P + Y) * .5f * SaudFeel::ShakeDegrees(Feel.ShakePx, 59.f) + SaudFeel::PunchFov(SaudCamera::HFovDeg, Feel.Punch);
        }
        Look.Tick(Real);
        SysFx.Tick(Real);
        Trail.Tick(Real);
        Sum += Look.ImpactValue() + Look.InvertValue() + Look.ToneValue() + Look.WoundValue() + Look.SpeedValue() + Look.Seed();
        Sum += Look.ShockAge() + Look.ShockTierValue() + Look.ShockEmberValue() + Look.ShockSeed() + Look.MarkAge() + Look.MarkSeed();
        Sum += SysFx.AnyOnSaud() ? SysFx.HawkValue() + SysFx.AgeOf(SaudAnime::ESystemFx::LevelUp) : SysFx.AgeOf(SaudAnime::ESystemFx::QuestComplete);
        const bool bSwing = S.State == SAttack && S.Row >= 0;
        Power.Tick(SaudAnime::Power::Target(Rage >= RageMax, bSwing && S.Row == Special), Real);
        Sum += Power.Level * SaudAnime::Power::EyesSeen(static_cast<float>(FVector::DotProduct(S.Facing, (Eye - S.At).GetSafeNormal())));
        Sum += SaudFire::Heat(Fire.Lit01, bSwing && bBurning) + (Fire.Bursting() ? Fire.BurstAge : 0.f);
        // RecordTrail: the path of a heavy or a burning strike of his
        if (bSwing && (BlowTable[S.Row].bHeavy || bBurning))
        {
            if (S.MotionSerial != TrailSerial) Trail.Forget();
            TrailSerial = S.MotionSerial;
            char Side = 0;
            const SaudIK::ELimb Limb = SaudIK::StrikingLimb(BlowTable[S.Row].Row, S.Set, Side);
            const int Which = Side == 'r' ? 1 : 0;
            Trail.Push(Socket(S, Limb == SaudIK::ELimb::Arm ? S.Pose.Knuckles[Which] : S.Pose.J.Ball[Which]), RealClock);
        }
        Dip.Tick(Real);
        Sink = Sum + SaudMix::Gain(Dip.Db);
    }

    /** USaudLightSubsystem::Tick: which fires cast a shadow, four times a second. */
    void TickLights(float Dt)
    {
        LightClock += Dt;
        if (LightClock < SaudLight::RecheckSeconds) return;
        LightClock = 0.f;
        for (int I = 0; I < FiresNear; ++I)
        {
            FireDist[I] = static_cast<float>(FVector::Dist(Eye, Fires[I]));
            bFireWas[I] = bFireCasts[I];
        }
        SaudLight::PickShadows(FireDist, bFireWas, FiresNear, bFireCasts);
    }

    /** AWaveDirector::Tick of every district: whether he is in it, asked by
        its own tick and by the System's. */
    void TickDirectors()
    {
        int Inside = 0;
        for (const FVector& D : Districts)
        {
            for (int Twice = 0; Twice < 2; ++Twice) Inside += SaudArena::InCircle(Men[0].At, D, SaudArena::DistrictExtent(7200.f)) ? 1 : 0;
        }
        for (size_t I = 1; I < Men.size(); ++I) Inside += IsAlive(Men[I]) ? 1 : 0;      // CountLivingEnemies
        Sink = Sink + static_cast<float>(Inside);
    }

    // ============================================================ a frame

    void Frame(float Real)
    {
        // a blow's freeze holds the fight, not the picture; so does the last man's slow motion
        const float Dt = Feel.Frozen() ? Real * FrozenTime : Feel.Slowed() ? Real * SaudFeel::LastManSpeed : Real;
        const int NumMen = static_cast<int>(Men.size());
        Blows.clear();
        Beaten.clear();
        PlayPad(Dt);

        Watch.Start();
        AssignCrowdRoles();
        for (int I = 0; I < NumMen; ++I) TickFighter(I, Dt);
        for (int I = 1; I < NumMen; ++I) Think(Men[static_cast<size_t>(I)], Dt);
        AskForTokens();
        LineChecks();
        for (FMan& M : Men)
        {
            if (M.bWalks) TickFootwork(M, Dt);
        }
        TickSaudAndCamera(Real, Dt);
        SteerSaud(Dt);
        Watch.Lap();

        CheckClamp();
        MoveMen(Dt);
        Watch.Skip();
        for (int I = 0; I < NumMen; ++I) Animate(I, Dt);
        Watch.Lap();
        for (FMan& M : Men)
        {
            if (!M.bInSight) continue;
            TraceGround(M);
            MakePose(M);
        }
        Watch.Skip();
        for (FMan& M : Men)
        {
            if (M.bInSight) Solve(M);
        }
        DrawHud(Real, Dt);
        HearBlows();
        TickPicture(Real);
        TickLights(Dt);
        TickDirectors();
        Watch.Lap();

        CheckFrame(Dt);
        int Swinging = 0;
        for (int I = 1; I < NumMen; ++I) Swinging += Men[static_cast<size_t>(I)].State == SAttack ? 1 : 0;
        Count.MostSwinging = std::max(Count.MostSwinging, Swinging);
        for (int I : Beaten) HandleBeaten(I);
        if (!bCrowd && !bLastManSlowed)     // AWaveDirector::Tick, on the blow that puts the last one down
        {
            int InWave = 0, Standing = 0;
            for (int I = 1; I < NumMen; ++I)
            {
                if (Men[static_cast<size_t>(I)].State == SDead) continue;
                ++InWave;
                Standing += Men[static_cast<size_t>(I)].Health > 0.f ? 1 : 0;
            }
            if (SaudFeel::LastManDown(InWave, Standing))
            {
                bLastManSlowed = true;
                Feel.LastMan();
            }
        }
    }

    /** AWaveDirector::HandleEnemyDefeated and the System's window for it. A
        crowd gets another man in the beaten one's place; a wave's dead stay. */
    void HandleBeaten(int Index)
    {
        ++Count.Beaten;
        SaudSystem::FLines Lines;
        SaudSystem::FArgs Args;
        const bool bLevel = Count.Beaten % 6 == 0;
        SaudSystem::Put(Lines.Title, 40, bLevel ? "LEVEL UP" : "QUEST UPDATED");
        SaudSystem::Put(Lines.Body, 96, bLevel ? "HP {hp}  MP {mp}" : "One man fewer in the way.");
        Args.Level = Count.Beaten / 6;
        System.Push(SaudSystem::MakeEvent(bLevel ? SaudSystem::EKind::LevelUp : SaudSystem::EKind::QuestUpdated, "load", Lines, Args));
        if (bCrowd) Enter(Index, Dice.Between(0.f, 360.f), NextMan++ % NumStyles, 0);
    }

    int Living() const
    {
        int Num = 0;
        for (size_t I = 1; I < Men.size(); ++I) Num += IsAlive(Men[I]) ? 1 : 0;
        return Num;
    }

    // ============================================================ what must hold

    static bool Good(const FVector& V) { return std::isfinite(V.X) && std::isfinite(V.Y) && std::isfinite(V.Z); }

    /** The fastest a launch moves a man: a dash, or the hardest shove. */
    static double FastestLaunch()
    {
        float Push = 0.f, Scale = 1.f;
        for (const FBlowDef& B : BlowTable) Push = std::max(Push, B.Push);
        for (const FStyle& S : Styles) Scale = std::max(Scale, S.PushScale);
        return std::fmax(DashSpeed, (Push + SaudFire::PushCm) * Scale);
    }

    /** Right after the game's own clamp every man is inside his circle. */
    void CheckClamp()
    {
        for (const FMan& M : Men)
        {
            if (SaudArena::Flat(M.At - M.Arena) > ArenaRadius + .5f) ++Count.OutOfArena;
        }
    }

    /** Every number the frame made. The engine moves a man after the game's
        clamp, so by the frame's end he may be over the rim by what that one
        frame of the fastest launch carries him (60 cm at least). */
    void CheckFrame(float Dt)
    {
        const double Allowed = std::fmax(60.0, FastestLaunch() * Dt);
        for (FMan& M : Men)
        {
            bool bGood = Good(M.At) && Good(M.Velocity) && Good(M.Facing) && std::isfinite(M.Health) && std::isfinite(M.Stamina);
            M.Pose.Each([&bGood](const FVector& P) { bGood = bGood && Good(P) && P.Size() < 1000.0; });
            for (int I = 0; I < M.Body.Fade.Num; ++I) bGood = bGood && std::isfinite(M.Body.Fade.Layers[I].Time) && std::isfinite(M.Body.Fade.Layers[I].Weight);
            Count.BadNumbers += bGood ? 0 : 1;
            const double Over = SaudArena::Flat(M.At - M.Arena) - ArenaRadius;
            Count.FurthestOut = std::fmax(Count.FurthestOut, Over);
            if (Over > Allowed) ++Count.OutOfArena;
        }
        bool bGood = Good(Eye) && Good(View.Focus) && std::isfinite(View.Yaw) && std::isfinite(View.Pitch) && std::isfinite(View.Roll) && std::isfinite(Arm);
        bGood = bGood && std::isfinite(Sink) && std::isfinite(Feel.ShakePx) && std::isfinite(Mana) && std::isfinite(Rage);
        for (const SaudHud::FDrawList* L : { &HudList, &SysList.Shapes })
        {
            for (int T = 0; T < L->NumTris; ++T)
            {
                for (const SaudHud::FHudVert& V : L->Tris[T].V) bGood = bGood && std::isfinite(V.P.X) && std::isfinite(V.P.Y) && std::isfinite(V.C.A);
            }
        }
        Count.BadNumbers += bGood ? 0 : 1;
    }
};

// ================================================================ the runs

static constexpr double CapSeconds = 600.0;     // a wave not down by then has stuck
static std::FILE* Verdicts = nullptr;
static bool bTimed = false;

static void Verdict(bool bPass, const char* Part, const std::string& Why)
{
    std::fprintf(Verdicts, "%s  %-12s %s\n", bPass ? "PASS" : "FAIL", Part, Why.c_str());
}

/** What broke, of the pass rules but the lost blows; empty if nothing. */
static std::string Wrong(const FCounts& C)
{
    std::string W;
    const auto Say = [&W](bool bBroke, const char* What)
    {
        if (bBroke) W += (W.empty() ? std::string() : std::string(", ")) + What;
    };
    Say(C.BadNumbers > 0, "NaN or infinite");
    Say(C.OutOfArena > 0, "a man out of the arena");
    Say(C.MostSwinging > MaxAttackers, "too many swinging at once");
    Say(C.MostBehind > 1, "two attacking from behind");
    Say(C.Overflows > 0, "the HUD's lists overflowed");
    return W;
}

static long long LostIn(const FCounts& C)
{
    long long Lost = 0;
    for (long long L : C.Lost) Lost += L;
    return Lost;
}

struct FRun
{
    FCounts Count;
    double Seconds = 0.0;
    int Left = 0;                   // men still up at the time limit
    std::vector<double> Ms;         // each frame's, with --timed
};

/** One wave until all are down, at Rate frames a second, each up to 5% longer
    or shorter (the same every run); with bHitch, one frame of each second is
    0.2 s long. */
static FRun RunWave(int Index, int Rate, bool bHitch)
{
    const FWaveSpec& W = Waves[Index];
    const std::vector<int> Kinds(W.Kinds, W.Kinds + W.Num);
    std::vector<int> Near, Far;     // the men beaten before it, in the same level
    for (int I = 0; I < Index; ++I)
    {
        const FWaveSpec& E = Waves[I];
        if (E.Place != W.Place) continue;
        std::vector<int>& To = std::strcmp(E.Stage, W.Stage) == 0 ? Near : Far;
        To.insert(To.end(), E.Kinds, E.Kinds + E.Num);
    }
    if (static_cast<int>(Near.size()) != W.DeadNear || static_cast<int>(Far.size()) != W.DeadFar)
    {
        std::fprintf(stderr, "fight: the beaten men of %s wave %d do not add up\n", W.Stage, W.Wave);
        std::exit(2);
    }
    FFight Fight(Kinds, W.Tier, Near, Far, W.bInside, false, 1000u + static_cast<unsigned>(Index));
    FRun Run;
    const int Short = Rate * 4 / 5;         // the ordinary frames left of a second with a 0.2 s one
    FDice Uneven;
    Uneven.State = 2246822519u * (static_cast<unsigned>(Index) + 1u);
    for (long long Frames = 0; Fight.Living() > 0 && Run.Seconds < CapSeconds; ++Frames)
    {
        const float Real = bHitch && Frames % (Short + 1) == Short ? .2f : Uneven.Between(.95f, 1.05f) / static_cast<float>(Rate);
        Fight.Frame(Real);
        Run.Seconds += Real;
        if (bTimed) Run.Ms.push_back(Fight.Watch.Ms);
    }
    Run.Count = Fight.Count;
    Run.Left = Fight.Living();
    return Run;
}

/** Mean, 99th percentile and worst of the frames' milliseconds. */
static std::string Times(std::vector<double> Ms)
{
    if (Ms.empty()) return "";
    std::sort(Ms.begin(), Ms.end());
    double Sum = 0.0;
    for (double M : Ms) Sum += M;
    char Line[96];
    std::snprintf(Line, sizeof Line, "mean %.3f, 99th %.3f, worst %.3f", Sum / static_cast<double>(Ms.size()),
                  Ms[(Ms.size() * 99 + 99) / 100 - 1], Ms.back());
    return Line;
}

/** "2xThug Brawler +5": the wave by name, and the beaten men already there. */
static std::string Name(const FWaveSpec& W)
{
    int Num[NumStyles] = {};
    std::vector<int> Order;
    for (int K = 0; K < W.Num; ++K)
    {
        if (!Num[W.Kinds[K]]++) Order.push_back(W.Kinds[K]);
    }
    std::string Out;
    for (int K : Order) Out += (Num[K] > 1 ? std::to_string(Num[K]) + "x" : std::string()) + Styles[K].Row + " ";
    return Out + "+" + std::to_string(W.DeadNear + W.DeadFar);
}

/** Every wave at 60, one line a stage. Returns what they saw, for the rates. */
static FCounts WavesPart()
{
    std::printf("WAVES, 60 frames a second (+/-5%%), each until all are down. +N = beaten men already there (one sitting).\n");
    FCounts All;
    std::vector<double> Ms;
    int Failed = 0, Stages = 0;
    for (int First = 0, Last = 0; First < NumWaves; First = Last)
    {
        FCounts Stage;
        std::vector<double> StageMs;
        std::string Line;
        int Left = 0;
        for (Last = First; Last < NumWaves && std::strcmp(Waves[Last].Stage, Waves[First].Stage) == 0; ++Last)
        {
            const FRun Run = RunWave(Last, 60, false);
            Stage.Add(Run.Count);
            Left += Run.Left;
            StageMs.insert(StageMs.end(), Run.Ms.begin(), Run.Ms.end());
            Line += (Line.empty() ? "" : " | ") + Name(Waves[Last]);
        }
        std::string Why = Wrong(Stage);
        if (LostIn(Stage)) Why += std::string(Why.empty() ? "" : ", ") + std::to_string(LostIn(Stage)) + " blows lost";
        if (Left) Why += std::string(Why.empty() ? "" : ", ") + std::to_string(Left) + " still up after 600 s";
        ++Stages;
        Failed += Why.empty() ? 0 : 1;
        std::printf("  %-4s  %-18s %s%s%s\n", Why.empty() ? "ok" : "FAIL", Waves[First].Stage, Line.c_str(),
                    Why.empty() ? "" : "  <- ", Why.c_str());
        if (bTimed) std::printf("          ms a frame: %s\n", Times(StageMs).c_str());
        Ms.insert(Ms.end(), StageMs.begin(), StageMs.end());
        All.Add(Stage);
    }
    std::printf("  Saud (a script, HAWK FIST, no upgrades) was put down %d times and stood up again.\n", All.SaudDown);
    if (bTimed) std::printf("  all waves, ms a frame: %s\n", Times(Ms).c_str());
    Verdict(Failed == 0, "waves", Failed == 0 ? std::to_string(NumWaves) + " of " + std::to_string(NumWaves) + " hold at 60 frames a second"
                                              : "a rule broke in " + std::to_string(Failed) + " of " + std::to_string(Stages) + " stages (see above)");
    return All;
}

static void CrowdsPart()
{
    std::printf("CROWDS, a stress row the game never has: all %d kinds in turn, replaced as they fall, 20 s at 60.\n", NumStyles);
    std::string Broke;
    for (int Num : { 13, 28, 48, 100 })
    {
        std::vector<int> Kinds;
        for (int I = 0; I < Num; ++I) Kinds.push_back(I % NumStyles);
        FFight Fight(Kinds, 0, {}, {}, false, true, 7u + static_cast<unsigned>(Num));
        std::vector<double> Ms;
        for (int I = 0; I < 23 * 60; ++I)       // the first 3 s are their walk in: checked, not timed
        {
            Fight.Frame(1.f / 60.f);
            if (bTimed && I >= 180) Ms.push_back(Fight.Watch.Ms);
        }
        const FCounts& C = Fight.Count;
        std::string Why = Wrong(C);
        if (LostIn(C)) Why += std::string(Why.empty() ? "" : ", ") + std::to_string(LostIn(C)) + " blows lost";
        long long Blows = 0;
        for (long long B : C.Came) Blows += B;
        std::printf("  %-4s  %3d men: %2lld blows, %d beaten; at most %d swinging, %d from behind, %d bars; %2.0f cm past the rim%s%s\n",
                    Why.empty() ? "ok" : "FAIL", Num, Blows, C.Beaten, C.MostSwinging, C.MostBehind, C.MostBars,
                    std::fmax(0.0, C.FurthestOut), Why.empty() ? "" : "  <- ", Why.c_str());
        if (bTimed) std::printf("          ms a frame: %s\n", Times(Ms).c_str());
        if (!Why.empty()) Broke += std::string(Broke.empty() ? "" : "; ") + std::to_string(Num) + " men: " + Why;
    }
    Verdict(Broke.empty(), "crowds", Broke.empty() ? "13, 28, 48 and 100 men hold" : Broke);
}

static void RatesPart(const FCounts& At60)
{
    struct FRate { const char* Name; int Rate; bool bHitch; };
    const FRate Rates[] = { { "60", 60, false }, { "30", 30, false }, { "20", 20, false }, { "15", 15, false },
                            { "10", 10, false }, { "60, one 0.2 s", 60, true } };
    std::printf("FRAME RATES, the %d waves at each, frames +/-5%%. lost/swung: blows no frame fell inside / blows past their window.\n", NumWaves);
    std::printf("        frames a second ");
    for (const FBlowDef& B : BlowTable) std::printf("%10s", B.Row);
    std::printf("    lost  past rim\n");
    std::string LostAt, Broke;
    for (const FRate& R : Rates)
    {
        FCounts C;
        int Left = 0;
        if (R.Rate == 60 && !R.bHitch) C = At60;
        else
        {
            for (int I = 0; I < NumWaves; ++I)
            {
                const FRun Run = RunWave(I, R.Rate, R.bHitch);
                C.Add(Run.Count);
                Left += Run.Left;
            }
        }
        std::string Why = Wrong(C);
        if (Left) Why += std::string(Why.empty() ? "" : ", ") + std::to_string(Left) + " still up after 600 s";
        const bool bLost = LostIn(C) > 0;
        long long Swung = 0;
        for (long long N : C.Came) Swung += N;
        char Share[16];
        std::snprintf(Share, sizeof Share, "%.1f%%", 100.0 * static_cast<double>(LostIn(C)) / static_cast<double>(std::max(1LL, Swung)));
        std::printf("  %-4s  %-16s", Why.empty() && !bLost ? "ok" : "FAIL", R.Name);
        for (int B = 0; B < NumBlows; ++B)
        {
            char Cell[32];
            std::snprintf(Cell, sizeof Cell, "%lld/%lld", C.Lost[B], C.Came[B]);
            std::printf("%10s", Cell);
        }
        std::printf("%8s  %5.0f cm%s%s\n", Share, std::fmax(0.0, C.FurthestOut), Why.empty() ? "" : "  <- ", Why.c_str());
        if (bLost)
        {
            LostAt += std::string(LostAt.empty() ? "" : ", ") + Share + " at " + (R.bHitch ? "60 fps with a 0.2 s frame each second" : std::string(R.Name) + " fps");
        }
        if (!Why.empty()) Broke += std::string(Broke.empty() ? "" : "; ") + R.Name + ": " + Why;
    }
    if (!LostAt.empty())
    {
        std::printf("  Why: a blow's window got no look from TickAttack (FighterBase.cpp) and SaudArena::SwingLive.\n");
    }
    if (!LostAt.empty()) Broke = "the game loses blows: " + LostAt + (Broke.empty() ? "" : "; " + Broke);
    Verdict(Broke.empty(), "frame rates", Broke.empty() ? "no blow lost at any" : Broke);
}

int main(int argc, char** argv)
{
    if (argc < 2 || !(Verdicts = std::fopen(argv[1], "a")))
    {
        std::fprintf(stderr, "usage: fight VERDICTS [--timed]\n");
        return 2;
    }
    bTimed = argc > 2 && std::strcmp(argv[2], "--timed") == 0;
    const FCounts At60 = WavesPart();
    CrowdsPart();
    RatesPart(At60);
    return std::fclose(Verdicts) == 0 ? 0 : 2;
}
