/**
 * The runtime IK's arithmetic, executed.
 *
 * SaudIK.h decides where a limb goes over the clips: the two-bone solve, a
 * foot held where it landed and stood on the ground, the hips' drop and
 * carry, the striking point put on the victim's mark, a guard meeting the
 * blow, the body turned after a snapped facing and toward the man that
 * matters, and one clip giving way to the next. This checks each against
 * what it claims -- lengths kept, bends toward the pole, limits held, no
 * jump when anything switches -- at every angle and at 30, 60 and 120 Hz,
 * and checks the strike table against the ones build_motion.py and
 * motion_hits.py wrote.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudIK.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <functional>
#include <initializer_list>
#include <limits>
#include <map>
#include <string>
#include <vector>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}
static bool Near(float A, float B, float Eps = 1e-3f) { return std::fabs(A - B) <= Eps; }

using namespace SaudIK;

static const float Pi = 3.14159265f;

static FVector Rotate(const FVector& V, float Radians)
{
    const float C = std::cos(Radians), S = std::sin(Radians);
    return FVector(V.X * C - V.Y * S, V.X * S + V.Y * C, V.Z);
}
static float Flat(const FVector& V) { return std::sqrt(V.X * V.X + V.Y * V.Y); }
static float TiltDeg(const FVector& N) { return std::acos(std::fmax(-1.f, std::fmin(1.f, N.Z / N.Size()))) * 180.f / Pi; }

// ---------------------------------------------------------------- two bone

static void Solve()
{
    std::printf("TWO BONE  (a leg: thigh 44 cm, shank 42 cm)\n");
    const FVector Hip(0.f, 0.f, 90.f), Knee(4.f, 0.f, 46.f), Ankle(0.f, 0.f, 4.f);
    const float A = FVector::Dist(Hip, Knee), B = FVector::Dist(Knee, Ankle);
    const FVector Pole(60.f, 0.f, 50.f);       // the knee bends forward (+X)

    // Reachable: lengths kept, end on target, knee toward the pole.
    FTwoBone R = TwoBone(Hip, Knee, Ankle, FVector(20.f, 0.f, 20.f), Pole);
    Check(R.bReached, "a target inside reach is reached");
    Check(Near(FVector::Dist(Hip, R.Mid), A) && Near(FVector::Dist(R.Mid, R.End), B), "segment lengths kept");
    Check(FVector::Dist(R.End, FVector(20.f, 0.f, 20.f)) < 1e-2f, "end on the target");
    Check(R.Mid.X > 20.f * (R.Mid.Z - 20.f) / 70.f, "knee bent toward the pole");

    // Out of reach: full stretch along the line, never quite straight.
    R = TwoBone(Hip, Knee, Ankle, FVector(0.f, 0.f, -40.f), Pole);
    Check(!R.bReached, "a target past the limb is reported");
    Check(Near(FVector::Dist(Hip, R.End), (A + B) * 0.995f, 1e-2f), "...and the limb stops at 99.5 %");
    Check(Near(FVector::Dist(Hip, R.Mid), A) && Near(FVector::Dist(R.Mid, R.End), B), "...with its lengths");
    Check(R.Mid.X > 0.5f, "...and still bent toward the pole");

    // Rotation invariance: turn everything about Z, the answer turns with it.
    int Bad = 0;
    for (int I = 0; I < 72; ++I)
    {
        const float Ang = I * 5.f * Pi / 180.f;
        const FVector T(23.f, 9.f, 17.f);
        FTwoBone Base = TwoBone(Hip, Knee, Ankle, T, Pole);
        FTwoBone Turned = TwoBone(Rotate(Hip, Ang), Rotate(Knee, Ang), Rotate(Ankle, Ang), Rotate(T, Ang), Rotate(Pole, Ang));
        if (FVector::Dist(Rotate(Base.Mid, Ang), Turned.Mid) > 1e-2f) ++Bad;
        if (FVector::Dist(Rotate(Base.End, Ang), Turned.End) > 1e-2f) ++Bad;
    }
    Check(Bad == 0, "the solve turns with the limb, 72 angles");

    // A pole on the limb's line says nothing: the clip's bend is kept.
    R = TwoBone(Hip, Knee, Ankle, FVector(0.f, 0.f, 10.f), FVector(0.f, 0.f, 40.f));
    Check(R.Mid.X > 0.f && Near(R.Mid.Y, 0.f), "a pole on the line leaves the clip's bend");

    // Target at the root: nothing moves.
    R = TwoBone(Hip, Knee, Ankle, Hip, Pole);
    Check(R.Mid.X == Knee.X && R.End.Z == Ankle.Z, "a target on the root leaves the limb alone");

    // A clip leg at 178 degrees, straighter than MaxStretch: at no share
    // the solve is the clip, so switching it on or off moves nothing.
    {
        const float Bend = 2.f * Pi / 180.f;               // 178 degrees at the knee
        const FVector K2(44.f * std::sin(Bend * 0.5f), 0.f, 90.f - 44.f * std::cos(Bend * 0.5f));
        const FVector A2(0.f, 0.f, K2.Z - 42.f * std::cos(Bend * 0.5f));
        const FVector A3(A2.X - 42.f * std::sin(Bend * 0.5f) * 0.f, 0.f, A2.Z);
        const FTwoBone Z = TwoBone(Hip, K2, A3, A3, K2, 0.f);
        Check(FVector::Dist(Z.End, A3) < 1e-3f && FVector::Dist(Z.Mid, K2) < 1e-3f, "alpha 0 is the clip, however straight its limb");
    }

    // A rigid end carries its tip onto the target.
    {
        const FVector R0(0.f, 0.f, 140.f), M0(30.f, 0.f, 128.f), E0(58.f, 2.f, 139.f), T0(65.f, 0.f, 140.f);
        const FTwoBone To = SolveStrike(R0, M0, T0, FVector(55.f, 25.f, 150.f), 1.f);
        const FVector E1 = RigidEnd(M0, E0, T0, To);
        const FVector T1 = E1 + Swing(T0 - E0, T0 - M0, To.End - To.Mid);
        Check(FVector::Dist(T1, To.End) < 1e-2f && Near(FVector::Dist(E1, To.Mid), FVector::Dist(E0, M0), 1e-2f),
              "a rigid end carries its tip onto the target");
    }
}

// -------------------------------------------------------------------- feet

static void Feet()
{
    std::printf("FEET  (planted under %.0f cm, swinging over %.0f)\n", PlantHeight, PlantFade);
    Check(PlantAlpha(0.f) == 1.f && PlantAlpha(PlantHeight) == 1.f, "on the floor: planted");
    Check(PlantAlpha(PlantFade) == 0.f && PlantAlpha(60.f) == 0.f, "in the air: swinging");
    Check(Near(PlantAlpha((PlantHeight + PlantFade) * 0.5f), 0.5f), "halfway between: half");

    // Settle: frame-rate independent.
    float A = 0.f, B = 0.f;
    for (int I = 0; I < 60; ++I) A = Settle(A, -10.f, FootSettleRate, 1.f / 60.f);
    for (int I = 0; I < 30; ++I) B = Settle(B, -10.f, FootSettleRate, 1.f / 30.f);
    Check(Near(A, B, 0.05f) && A < -9.9f, "settling reaches the same place at 30 and 60 Hz");

    // The engine's way round: FQuat about +Z by +90 takes +X to +Y.
    const FVector V = RotateAbout(FVector(1.f, 0.f, 0.f), FVector::UpVector, Pi * 0.5f);
    Check(Near(V.X, 0.f) && Near(V.Y, 1.f) && Near(V.Z, 0.f), "a turn about up by +90 takes +X to +Y, as FQuat does");

    // The mesh's space, turned 90 degrees, 100 cm along X, at twice the size.
    FBasis M; M.Origin = FVector(100.f, 0.f, 0.f); M.X = FVector(0.f, 1.f, 0.f); M.Y = FVector(-1.f, 0.f, 0.f); M.Scale = 2.f;
    const FVector W = ToWorld(M, FVector(1.f, 0.f, 0.f)), P = ToMesh(M, FVector(100.f, 2.f, 0.f));
    const FVector D = DirToMesh(M, FVector(0.f, 1.f, 0.f)), E = DirToWorld(M, FVector(1.f, 1.f, 0.f));
    Check(FVector::Dist(W, FVector(100.f, 2.f, 0.f)) < 1e-4f && FVector::Dist(P, FVector(1.f, 0.f, 0.f)) < 1e-4f
          && FVector::Dist(D, FVector(1.f, 0.f, 0.f)) < 1e-4f && FVector::Dist(E, FVector(-1.f, 1.f, 0.f)) < 1e-4f,
          "the mesh's space is turned and scaled the engine's way");
}

// ------------------------------------------------------------- feet, held

static FBasis At(const FVector& Origin, float YawDeg)
{
    FBasis B; const float R = YawDeg * Pi / 180.f;
    B.Origin = Origin; B.X = FVector(std::cos(R), std::sin(R), 0.f); B.Y = FVector(-std::sin(R), std::cos(R), 0.f);
    return B;
}

// A man in a guard: lead (left) foot ahead, rear behind. Rest heights 8 / 2.4.
// Each frame traces where each heel and ball will be -- last frame's drawn
// point plus its own velocity times this frame's Dt (SaudIK::FFootTrack) --
// as the engine does since 2026-10-04.
struct Man
{
    FFeetState St; FFeetIn In;
    std::function<float(float, float)> Height = [](float, float) { return 0.f; };
    std::function<FVector(float, float)> Normal = [](float, float) { return FVector::UpVector; };
    std::function<bool(float, float)> Hit = [](float, float) { return true; };
    FVector LastHeel[2], LastBall[2]; bool bHasLast = false;
    FFootTrack HeelTrack[2], BallTrack[2];
    FVector TracedBall[2];       // where this frame's ball trace was taken, world
    FFeetPlan Plan; FFootPose Pose[2];
    // the update's clock, and the one the feet were last drawn at: a frame updated and
    // not evaluated (Unseen: a man not rendered) leaves the drawn feet behind
    double Clock = 0.0, DrawnClock = -1.0;
    bool bOldTraces = false;     // as the engine traced until 2026-11-10: at the last drawn feet whenever there are any
    Man()
    {
        In.bWanted = true; In.bHold = true;
        FFootIn& L = In.Foot[0]; FFootIn& R = In.Foot[1];
        L.Hip = FVector(2.f, 10.f, 92.f); L.Ankle = FVector(18.f, 14.f, 8.f); L.Ball = FVector(33.f, 15.f, 2.4f);
        R.Hip = FVector(-2.f, -10.f, 92.f); R.Ankle = FVector(-24.f, -14.f, 8.f); R.Ball = FVector(-9.f, -15.f, 2.4f);
        for (int S = 0; S < 2; ++S)
        {
            In.Foot[S].AnkleRest = 8.f; In.Foot[S].BallRest = 2.4f; In.Foot[S].LegLength = 88.f;
            In.Foot[S].ToeDir = FVector(1.f, 0.f, 0.f); In.Foot[S].FootFwd = FVector(1.f, 0.f, 0.f); In.Foot[S].FootUp = FVector::UpVector;
        }
    }
    void Trace(float Dt, bool bUnderHim)
    {
        for (int S = 0; S < 2; ++S)
        {
            const FVector H = bUnderHim ? ToWorld(In.Mesh, In.Foot[S].Ankle) : HeelTrack[S].Ahead(Dt);
            const FVector B = bUnderHim ? ToWorld(In.Mesh, In.Foot[S].Ball) : BallTrack[S].Ahead(Dt);
            TracedBall[S] = B;
            auto Pt = [&](const FVector& Wd, FGroundPoint& G)
            {
                G.bHit = Hit(Wd.X, Wd.Y);
                G.Point = ToMesh(In.Mesh, FVector(Wd.X, Wd.Y, Height(Wd.X, Wd.Y)));
                G.Normal = DirToMesh(In.Mesh, Normal(Wd.X, Wd.Y));
            };
            Pt(H, In.Foot[S].HeelGround); Pt(B, In.Foot[S].BallGround);
        }
    }
    bool UnderHim(double LastUpdateClock) const
    {
        return bOldTraces ? !bHasLast : TraceUnderHim(bHasLast, In.bTeleported, DrawnClock, LastUpdateClock);
    }
    void Step(float FrameDt)
    {
        // the game thread: the clock, then the traces
        const double Last = Clock; Clock += FrameDt;
        Trace(FrameDt, UnderHim(Last));
        // the proxy: frames it was not run for are a gap -- its step is the gap, to 0.25 s, and past
        // MissedSeconds (0.5) the feet start afresh (SaudMotionAnimInstance.cpp)
        float Dt = FrameDt;
        if (bHasLast && DrawnClock != Last)
        {
            const double Gap = Clock - DrawnClock;
            if (Gap > 0.5) In.bTeleported = true;
            Dt = (float)std::fmin(Gap, 0.25);
        }
        if (In.bTeleported) for (int S = 0; S < 2; ++S) { HeelTrack[S] = FFootTrack(); BallTrack[S] = FFootTrack(); }
        Plan = StepFeet(St, In, Dt);
        for (int S = 0; S < 2; ++S)
        {
            const FVector Hip = In.Foot[S].Hip + Plan.Pelvis;
            // as the proxy does: no leg pass at all while the feet are off
            if (Plan.Alpha > 0.f) Pose[S] = FinishFoot(St.Hold[S], Plan.Foot[S], In.Foot[S], Hip, Dt);
            else { Pose[S] = FFootPose(); Pose[S].Ankle = In.Foot[S].Ankle; }
            LastHeel[S] = ToWorld(In.Mesh, Pose[S].Ankle);
            LastBall[S] = ToWorld(In.Mesh, Plan.Foot[S].Ball);
            HeelTrack[S].Push(LastHeel[S], Dt);
            BallTrack[S].Push(LastBall[S], Dt);
        }
        bHasLast = true;
        DrawnClock = Clock;
        In.bTeleported = false;
    }
    /** A frame updated and not evaluated: he is not rendered. The traces run; nothing is drawn. */
    void Unseen(float FrameDt)
    {
        const double Last = Clock; Clock += FrameDt;
        Trace(FrameDt, UnderHim(Last));
    }
    void Run(float Seconds, float Hz = 60.f) { const int N = (int)std::lround(Seconds * Hz); for (int I = 0; I < N; ++I) Step(1.f / Hz); }
    FVector BallW(int S) const { return ToWorld(In.Mesh, Plan.Foot[S].Ball); }
    FVector AnkleW(int S) const { return ToWorld(In.Mesh, Pose[S].Ankle); }
    FVector RawW(int S) const { return ToWorld(In.Mesh, In.Foot[S].Ball); }
    FVector RawAnkleW(int S) const { return ToWorld(In.Mesh, In.Foot[S].Ankle); }
};

static void Held()
{
    std::printf("FEET, HELD  (where a planted ball is kept, and when it lets go)\n");

    // ---- the feet's share comes all the way on, frame on frame (bug a)
    {
        bool Ok = true;
        for (float Hz : {30.f, 60.f, 120.f})
        {
            Man M; M.Run(0.2f, Hz);
            if (M.Plan.Alpha < 0.97f) Ok = false;
        }
        Check(Ok, "the feet come all the way on: 97 % within 0.2 s, at 30, 60 and 120 Hz");
    }

    // ---- standing, then the man slides 5 cm and turns 8 degrees under his planted feet
    {
        Man M; M.Run(0.5f);
        const FVector B0 = M.BallW(0), B1 = M.BallW(1);
        float Worst = 0.f;
        for (int I = 1; I <= 30; ++I)
        {
            const float T = I / 30.f;
            M.In.Mesh = At(FVector(4.f * T, 3.f * T, 0.f), 8.f * T);
            M.Step(1.f / 60.f);
            Worst = std::fmax(Worst, std::fmax(Flat(M.BallW(0) - B0), Flat(M.BallW(1) - B1)));
        }
        Check(Worst < 0.05f, "a held ball stays where it was planted while the man moves and turns over it");
        Check(M.St.Hold[0].bHeld && M.St.Hold[1].bHeld, "...and neither foot let go under 12 cm");
    }

    // ---- the man slides forward at 100 cm/s with his guard's feet still
    {
        bool StepAt = true, Lift = true, NoJump = true, Heel = true;
        for (float Hz : {30.f, 60.f, 120.f})
        {
            Man M; M.Run(0.5f, Hz);
            float FirstDrift = -1.f, MaxLift = 0.f, Pop = 0.f, HeelPop = 0.f;
            FVector Prev[2] = { M.BallW(0), M.BallW(1) }, PrevRaw[2] = { M.RawW(0), M.RawW(1) };
            FVector PrevAnkle[2] = { M.AnkleW(0), M.AnkleW(1) };
            const int N = (int)(0.6f * Hz);
            for (int I = 1; I <= N; ++I)
            {
                M.In.Mesh = At(FVector(100.f * I / Hz, 0.f, 0.f), 0.f);
                const float D0 = Flat(M.St.Hold[0].Anchor - M.RawW(0)), D1 = Flat(M.St.Hold[1].Anchor - M.RawW(1));
                const bool H0 = M.St.Hold[0].bHeld, H1 = M.St.Hold[1].bHeld;
                M.Step(1.f / Hz);
                if (FirstDrift < 0.f && ((H0 && !M.St.Hold[0].bHeld) || (H1 && !M.St.Hold[1].bHeld))) FirstDrift = std::fmax(D0, D1);
                MaxLift = std::fmax(MaxLift, M.Plan.Foot[0].Ball.Z - M.In.Foot[0].Ball.Z);
                for (int S = 0; S < 2; ++S)
                {
                    const float Move = Flat(M.BallW(S) - Prev[S]);
                    Pop = std::fmax(Pop, Move - Flat(M.RawW(S) - PrevRaw[S]));
                    HeelPop = std::fmax(HeelPop, FVector::Dist(M.AnkleW(S), PrevAnkle[S]) - FVector::Dist(M.BallW(S), Prev[S]));
                    Prev[S] = M.BallW(S); PrevRaw[S] = M.RawW(S); PrevAnkle[S] = M.AnkleW(S);
                }
            }
            std::printf("  %.0f Hz: first step at %.2f cm of drift, lift %.2f, worst extra ball move %.2f, heel over ball %.2f\n",
                        Hz, FirstDrift, MaxLift, Pop, HeelPop);
            if (!(FirstDrift >= 12.f - 100.f / Hz && FirstDrift <= 12.f + 100.f / Hz + 0.01f)) StepAt = false;
            if (!(MaxLift > 3.5f && MaxLift < 4.5f)) Lift = false;
            if (Hz == 60.f && !(Pop < 1.6f * 30.f / 0.14f / Hz + 1.67f)) NoJump = false;
            if (Hz == 60.f && !(HeelPop < 1.5f)) Heel = false;
        }
        Check(StepAt, "a held foot steps once the clip has carried it 12 cm off");
        Check(Lift, "a step lifts the foot 4 cm at its middle");
        Check(NoJump, "a hand-back has no jump");
        Check(Heel, "a foot that steps does not drop its heel");
    }
    {
        Man M; M.Run(0.5f);
        int Both = 0;
        for (int I = 1; I <= 30; ++I)
        {
            M.In.Mesh = At(FVector(80.f * I / 60.f, 0.f, 0.f), 0.f);
            M.Step(1.f / 60.f);
            const bool S0 = !M.St.Hold[0].bHeld && M.St.Hold[0].Progress < 1.f, S1 = !M.St.Hold[1].bHeld && M.St.Hold[1].Progress < 1.f;
            if (S0 && S1) ++Both;
        }
        Check(Both == 0, "only one foot steps at a time");
    }
    {
        // the rear 20 cm off its hold, the lead 14: the rear steps first
        Man M; M.Run(0.5f);
        M.In.Foot[0].Ball.X += 14.f; M.In.Foot[0].Ankle.X += 14.f;
        M.In.Foot[1].Ball.X += 20.f; M.In.Foot[1].Ankle.X += 20.f;
        M.Step(1.f / 60.f);
        Check(!M.St.Hold[1].bHeld && M.St.Hold[0].bHeld, "the foot further off its hold steps first");
    }
    {
        // a man twice the size steps at 24 cm of drift, not 12
        Man M; for (int S = 0; S < 2; ++S) M.In.Foot[S].LegLength = 176.4f;
        M.Run(0.5f);
        float FirstDrift = -1.f;
        for (int I = 1; I <= 30 && FirstDrift < 0.f; ++I)
        {
            M.In.Mesh = At(FVector(100.f * I / 60.f, 0.f, 0.f), 0.f);
            const float D0 = Flat(M.St.Hold[0].Anchor - M.RawW(0));
            const bool H0 = M.St.Hold[0].bHeld, H1 = M.St.Hold[1].bHeld;
            M.Step(1.f / 60.f);
            if ((H0 && !M.St.Hold[0].bHeld) || (H1 && !M.St.Hold[1].bHeld)) FirstDrift = D0;
        }
        Check(FirstDrift > 22.3f && FirstDrift < 25.7f, "a man twice Saud's size steps at twice the drift");
    }

    // ---- planted again mid-hand-back: held where it is drawn
    {
        Man M; M.Run(0.5f);
        for (int I = 1; I <= 9; ++I) { M.In.Mesh = At(FVector((float)I, 0.f, 0.f), 0.f); M.Step(1.f / 60.f); }
        FVector Prev = M.BallW(0); float Worst = 0.f;
        for (int I = 1; I <= 12; ++I)
        {
            M.In.Foot[0].Ball.Z = (I == 2 || I == 3) ? 2.4f + 2.f : 2.4f;
            M.Step(1.f / 60.f);
            Worst = std::fmax(Worst, Flat(M.BallW(0) - Prev));
            Prev = M.BallW(0);
        }
        Check(Worst < 2.5f && M.St.Hold[0].bHeld, "a foot planted again mid-hand-back is held where it is drawn");
    }

    // ---- which balls are on the floor
    {
        Man M; M.Run(0.5f);
        int HeldAbove = 0;
        for (int I = 0; I <= 22; ++I)
        {
            const float U = I / 22.f; const float Lift = 10.f * std::sin(Pi * U);
            M.In.Foot[0].Ball.Z = 2.4f + Lift; M.In.Foot[0].Ankle.Z = 8.f + Lift;
            M.In.Foot[0].Ball.X = 33.f + 60.f * U; M.In.Foot[0].Ankle.X = 18.f + 60.f * U;
            M.Step(1.f / 60.f);
            if (M.St.Hold[0].bHeld && Lift > 1.5f) ++HeldAbove;
        }
        Check(HeldAbove == 0, "a street man's 10 cm swing is never held");
        Man H; H.Run(0.5f);
        H.In.Foot[0].Ball.Z = 2.4f + 1.2f; H.Step(1.f / 60.f);
        Check(H.St.Hold[0].bHeld, "a held ball 1.2 cm up stays held");
        H.In.Foot[0].Ball.Z = 2.4f + 6.f; H.Step(1.f / 60.f); H.In.Foot[0].Ball.Z = 2.4f + 1.2f; H.Run(0.2f);
        Check(!H.St.Hold[0].bHeld, "...and a free one 1.2 cm up is not taken");
        Man R; for (int S = 0; S < 2; ++S) R.In.Foot[S].BallRest = 2.4f - 3.f;   // his clip plants the balls 3 cm over his rest
        R.Run(0.5f);
        Check(R.St.Hold[0].bHeld && R.St.Hold[1].bHeld, "a clip retargeted 3 cm off a man's rest still plants his feet");
    }

    // ---- a jump, a dash, a block walked
    {
        Man M; M.Run(0.5f);
        M.In.Mesh = At(FVector(500.f, 0.f, 0.f), 0.f); M.Step(1.f / 60.f);
        Check(Flat(M.BallW(0) - M.RawW(0)) < 0.01f, "a jump of the man drops the hold at once, no glide");
    }
    {
        Man M; M.Run(0.5f);
        M.In.bWanted = false;
        float Prev = 1e9f; bool Ok = true;
        for (int I = 1; I <= 8; ++I)
        {
            M.In.Mesh = At(FVector(25.f * I, 0.f, 0.f), 0.f);
            M.Step(1.f / 60.f);
            const FVector Off = M.Plan.Foot[1].Ball - M.In.Foot[1].Ball;
            const float Behind = Flat(Off);
            if (Behind > Prev + 1e-3f) Ok = false;
            Prev = Behind;
        }
        Check(Ok, "a foot let go never falls further behind the clip, however fast the man goes");
        M.Run(0.2f);
        Check(!M.St.Hold[0].bHeld && M.St.Hold[0].Weight == 0.f && !M.St.Hold[1].bHeld && M.St.Hold[1].Weight == 0.f,
              "the feet let go when they are not wanted");
    }
    {
        // the Block clip walked at 130 cm/s: its feet do not step, so they are not held
        Man M; M.In.bHold = HoldsFeet(false, false, FStrideMeter(), 0);
        int Steps = 0;
        for (int I = 1; I <= 60; ++I)
        {
            M.In.Mesh = At(FVector(130.f * I / 60.f, 0.f, 0.f), 0.f);
            M.Step(1.f / 60.f);
            for (int S = 0; S < 2; ++S) if (M.St.Hold[S].bStep && M.St.Hold[S].Progress < 1.f) ++Steps;
        }
        Check(Steps == 0 && !M.St.Hold[0].bHeld, "a block walked across the floor does not tap-dance");
        FStrideMeter Walk; Walk.Clip = 4; Walk.bValid = true; Walk.Speed = 341.f;
        Check(HoldsFeet(true, false, FStrideMeter(), 4) && HoldsFeet(false, true, FStrideMeter(), 4)
              && HoldsFeet(false, false, Walk, 4) && !HoldsFeet(false, false, Walk, 5),
              "an attack, a man standing, or a clip whose feet step holds its feet; nothing else");
    }

    // ---- the strike's leg: never held, never jumps on the way in or out
    {
        bool Ok = true;
        for (float Dip : {0.f, -12.f})
        {
            Man M; M.Height = [Dip](float, float) { return Dip; };
            M.Run(1.f);
            for (int I = 1; I <= 20; ++I) { M.In.Mesh = At(FVector(9.f * I / 20.f, 0.f, 0.f), 10.f * I / 20.f); M.Step(1.f / 60.f); }
            float Worst = 0.f;
            FVector Prev = M.AnkleW(1), PrevRaw = M.RawAnkleW(1);
            for (int I = 0; I < 60; ++I)
            {
                M.In.Foot[1].bStrike = I < 24;
                M.Step(1.f / 60.f);
                Worst = std::fmax(Worst, FVector::Dist(M.AnkleW(1), Prev) - FVector::Dist(M.RawAnkleW(1), PrevRaw));
                Prev = M.AnkleW(1); PrevRaw = M.RawAnkleW(1);
                if (I == 18 && (M.St.Hold[1].bHeld || M.St.Hold[1].Weight != 0.f)) Ok = false;
            }
            std::printf("  strike leg on %.0f cm: worst move past the clip's %.2f cm\n", Dip, Worst);
            if (Worst >= 3.5f) Worst = -1.f;
            if (Worst < 0.f) Ok = Ok && false;
            if (Dip == 0.f) Check(Worst >= 0.f, "a kick's leg leaves the ground and comes back with no jump");
            else Check(Worst >= 0.f, "a kick's leg leaves the ground and comes back with no jump, over a dip");
        }
        Check(Ok, "the strike's leg is never held");
    }

    // ---- the heel rolls onto the ball when the leg is short
    {
        FFootHold H; H.bHeld = true; H.Weight = 1.f;
        FFootPlan P; P.Ball = FVector(-9.f, -15.f, 2.4f); P.Tilt = FVector::UpVector; P.ToeShare = 1.f;
        FFootIn F; F.Ankle = FVector(-24.f, -14.f, 8.f); F.Ball = FVector(-9.f, -15.f, 2.4f); F.LegLength = 88.f;
        const FVector Hip(10.f, -10.f, 92.f);   // ankle to hip: about 90.7 on an 88 cm leg
        FFootPose R;
        for (int K = 0; K < 60; ++K) R = FinishFoot(H, P, F, Hip, 1.f / 60.f);
        std::printf("  heel roll %.2f degrees, ankle to hip %.2f\n", R.Roll * 180.f / Pi, FVector::Dist(R.Ankle, Hip));
        Check(R.Roll > 0.f && R.Roll <= 30.f * Pi / 180.f + 1e-4f && FVector::Dist(R.Ankle, Hip) <= 88.f * 0.985f + 0.05f,
              "the roll brings the ankle back inside 98.5 % of the leg, under 30 degrees");
        Check(std::fabs(R.Toe.Z) < 0.01f && R.Toe.X > 0.99f, "toes bend up to lie flat when the heel rolls");
        FFootHold Fresh; Fresh.bHeld = true; Fresh.Weight = 1.f;
        const FFootPose One = FinishFoot(Fresh, P, F, Hip, 1.f / 60.f);
        Check(One.Roll * 180.f / Pi < 10.f, "a foot rolls onto its ball over frames, never in one");
        FFootHold Back; Back.bHeld = false; Back.Weight = 0.5f; Back.Progress = 0.5f;
        FFootPose Handing;
        for (int K = 0; K < 30; ++K) Handing = FinishFoot(Back, P, F, Hip, 1.f / 60.f);
        Check(Handing.Roll * 180.f / Pi > 10.f, "a foot handed back keeps its heel up until it is the clip's");
    }

    // ---- a guard that stands on a straight leg keeps it (2026-11-10, review F21): the
    // real guards, each at its man's size, standing still on flat ground for 2 s
    {
        const float Sizes[SaudStances::NumStances] = { 1.f, 0.95f, 1.2f, 1.1f, 1.48f };
        bool bKept = true, bDown = true, bReach = true, bAny = false; float MostRoll = 0.f, Straightest = 0.f;
        for (int N = 0; N < SaudStances::NumStances; ++N)
            for (float K : { Sizes[N], 1.f })
                for (float Hz : { 30.f, 60.f, 120.f })
                {
                    const SaudStances::FJoints& J = SaudStances::Stances[N].Joints;
                    Man M;
                    for (int S = 0; S < 2; ++S)
                    {
                        FFootIn& F = M.In.Foot[S];
                        F.Hip = J.Hip[S] * K; F.Ankle = J.Ankle[S] * K; F.Ball = J.Ball[S] * K;
                        F.LegLength = (float)(FVector::Dist(J.Hip[S], J.Knee[S]) + FVector::Dist(J.Knee[S], J.Ankle[S])) * K;
                        F.AnkleRest = (float)J.Ankle[S].Z * K; F.BallRest = (float)J.Ball[S].Z * K;
                        FVector Fwd = F.Ball - F.Ankle; F.FootFwd = Fwd.GetSafeNormal(); Fwd.Z = 0.f; F.ToeDir = Fwd.GetSafeNormal();
                    }
                    M.In.Down[0] = M.In.Down[1] = 1.f; M.In.bSettle = true;
                    M.Run(2.f, Hz);
                    for (int S = 0; S < 2; ++S)
                    {
                        const FFootIn& F = M.In.Foot[S];
                        const float Clip = (float)FVector::Dist(F.Hip, F.Ankle) / F.LegLength;
                        const float Drawn = (float)FVector::Dist(F.Hip + M.Plan.Pelvis, M.Pose[S].Ankle) / F.LegLength;
                        Straightest = std::fmax(Straightest, Clip);
                        if (Clip > HoldReach) bAny = true;
                        MostRoll = std::fmax(MostRoll, M.Pose[S].Roll * 180.f / Pi);
                        // drawn as straight as the clip has it, up to the limit; a leg the clip bends is not touched at all
                        if (Drawn < std::fmin(Clip, HoldReachClip) - 5e-4f) bKept = false;
                        if (Clip <= HoldReachClip && M.Pose[S].Roll > 1e-4f) bDown = false;
                        if (Drawn > MaxStretch + 1e-4f) bReach = false;      // past this TwoBone drags the foot off its hold
                    }
                }
        std::printf("  the five guards standing still: the straightest leg is %.2f %% of its length; the most a heel rolls is %.2f degrees\n",
                    100.f * Straightest, MostRoll);
        Check(bAny && bKept, "a guard that stands on a straight leg keeps it: drawn as straight as its clip, up to the limit");
        Check(bDown && bReach && MostRoll < 2.5f,
              "...its heel stays down where the clip is inside the limit, rolls under 2.5 degrees where it is past it, and no leg is asked for more than the solve gives");
    }

    // ---- a man standing still brings a foot left off its spot back under
    // the clip, one foot at a time; in a swing nothing settles
    {
        auto Turned = [](bool bSettle, int& Both)
        {
            Man M; M.In.bSettle = bSettle; M.Run(0.5f);
            const float R = 25.f * Pi / 180.f;                    // a 25 degree snap
            M.In.Mesh.X = FVector(std::cos(R), std::sin(R), 0.f);
            M.In.Mesh.Y = FVector(-std::sin(R), std::cos(R), 0.f);
            Both = 0;
            for (int K = 0; K < 90; ++K)
            {
                M.Step(1.f / 60.f);
                const bool A = M.St.Hold[0].bStep && M.St.Hold[0].Progress < 1.f;
                const bool B = M.St.Hold[1].bStep && M.St.Hold[1].Progress < 1.f;
                Both += A && B;
            }
            float Worst = 0.f;
            for (int S = 0; S < 2; ++S) Worst = std::fmax(Worst, Flat(M.BallW(S) - M.RawW(S)));
            return Worst;
        };
        int BothSettle = 0, BothSwing = 0;
        const float Settled = Turned(true, BothSettle), Kept = Turned(false, BothSwing);
        std::printf("  a 25 degree snap, standing: a foot %.1f cm off its spot after 1.5 s settled, %.1f in a swing\n", Settled, Kept);
        Check(Settled < 3.f && BothSettle == 0, "a man standing still steps a foot left off its spot back under him, one foot at a time");
        Check(Kept > 5.f, "...but not in a swing: the strike keeps its feet where they are");
    }

    // ---- a mesh drawn at twice its size steps after twice the world's drift
    {
        Man M; M.In.Mesh.Scale = 2.f; M.Run(0.5f);
        bool bStepped = false;
        for (int K = 0; K < 9; ++K)
        {
            M.In.Mesh.Origin.X += 2.f;                     // 18 cm in all: 1.5 times Saud's 12, under twice it
            M.Step(1.f / 60.f);
            for (int S = 0; S < 2; ++S) bStepped = bStepped || !M.St.Hold[S].bHeld;
        }
        Check(!bStepped, "a man drawn at twice the scale keeps his feet through 18 cm of the world's drift");
    }

    // ---- the roll goes with the feet: none left when they switch off, none
    // brought back when they come on (the proxy skips the leg pass at 0)
    {
        Man M; M.Run(0.5f);
        for (int K = 0; K < 12; ++K) { M.In.Mesh.Origin.X += 8.f / 12.f; M.Step(1.f / 60.f); }   // slid 8 cm over his feet
        float Rolled = 0.f;
        for (int S = 0; S < 2; ++S) Rolled = std::fmax(Rolled, M.Pose[S].Roll);
        M.In.bWanted = false;
        float LastOn = 0.f;
        for (int K = 0; K < 30; ++K)
        {
            M.Step(1.f / 60.f);
            if (M.Plan.Alpha > 0.f) LastOn = std::fmax(M.Pose[0].Roll, M.Pose[1].Roll);
        }
        M.In.bWanted = true;
        M.Step(1.f / 60.f);
        const float FirstBack = std::fmax(M.Pose[0].Roll, M.Pose[1].Roll);
        std::printf("  rolled %.1f degrees; drawn on the feet's last frame %.3f, on their first back %.3f\n",
                    Rolled * 180.f / Pi, LastOn * 180.f / Pi, FirstBack * 180.f / Pi);
        Check(Rolled * 180.f / Pi > 3.f && LastOn * 180.f / Pi < 0.25f && FirstBack * 180.f / Pi < 0.25f,
              "the heel's roll fades with the feet: nothing left as they go, nothing brought back");
    }
}

static void GroundTwo()
{
    std::printf("FEET, GROUND  (a heel and a ball on steps, kerbs and ramps)\n");
    auto Settled = [](Man& M) { M.Run(1.5f); };
    {
        Man M; M.Height = [](float X, float) { return X > 25.f ? 15.f : 0.f; }; Settled(M);
        const FFootPlan& P = M.Plan.Foot[0];
        Check(TiltDeg(P.Tilt) < 0.5f && Near(P.Ball.Z - 2.4f, 15.f, 0.1f) && M.Pose[0].Ankle.Z - 8.f >= 14.9f,
              "across a kerb the foot stands level on the higher");
    }
    {
        Man M; M.Height = [](float X, float) { return X < 25.f ? 15.f : 0.f; }; Settled(M);
        const float Heel = M.Pose[0].Ankle.Z - 8.f;
        Check(TiltDeg(M.Plan.Foot[0].Tilt) < 0.5f && Heel >= 14.9f && Heel < 15.1f, "...heel on the kerb, toes over the road: level on the kerb");
    }
    {
        Man M; M.Height = [](float X, float) { return X > 25.f ? -15.f : 0.f; }; Settled(M);
        Check(M.Plan.Pelvis.Z > -0.5f, "across an edge the hips do not drop for the lower");
    }
    {
        Man M; M.Height = [](float X, float) { return X > 25.f ? 15.f : 0.f; };
        M.Normal = [](float X, float) { return X > 25.f ? FVector(-0.7071f, 0.f, 0.7071f) : FVector::UpVector; }; Settled(M);
        Check(TiltDeg(M.Plan.Foot[0].Tilt) < 0.5f && Near(M.Plan.Foot[0].Ball.Z - 2.4f, 15.f, 0.1f), "across a bevelled kerb the foot stands level on the higher");
        Check(std::fabs(M.Pose[0].Toe.Z) < 0.02f, "on a bevelled kerb the toes lie flat");
    }
    {
        // a heel and ball 6.5 degrees apart from their normals' slope
        FFootIn F; F.Ankle = FVector(0.f, 0.f, 8.f); F.Ball = FVector(20.f, 0.f, 2.4f); F.AnkleRest = 8.f; F.BallRest = 2.4f;
        F.HeelGround.bHit = F.BallGround.bHit = true;
        F.HeelGround.Point = FVector(0.f, 0.f, 0.f); F.BallGround.Point = FVector(20.f, 0.f, 20.f * std::tan(6.5f * Pi / 180.f));
        bool Across = true; PlaceFoot(F, true, 0.f, Across);
        bool Not = false; PlaceFoot(F, true, 0.f, Not);
        Check(Across && !Not, "an edge, once across, stays across until the heel and ball agree within 5 degrees");
    }
    {
        const float A = 20.f * Pi / 180.f;
        Man M; M.Height = [A](float X, float) { return X * std::tan(A); };
        M.Normal = [A](float, float) { return FVector(-std::sin(A), 0.f, std::cos(A)); }; Settled(M);
        const FFootPlan& P = M.Plan.Foot[0];
        const FVector BallW = M.BallW(0), AnkleW = M.AnkleW(0);
        const FVector BallSole = BallW - P.Tilt * 2.4f, HeelSole = AnkleW - P.Tilt * 8.f;
        Check(Near(TiltDeg(P.Tilt), 20.f, 0.5f), "on a 20 degree ramp the foot tilts 20");
        Check(std::fabs(BallSole.Z - M.Height(BallSole.X, 0)) < 0.5f && std::fabs(HeelSole.Z - M.Height(HeelSole.X, 0)) < 0.7f,
              "on a ramp the ball stays on its ground and the heel comes onto it");
        // the man turns 90 degrees on the spot: his soles stay on the ramp
        M.In.Mesh = At(FVector(0.f, 0.f, 0.f), 90.f); M.Step(1.f / 60.f);
        const FVector SoleW = DirToWorld(M.In.Mesh, M.Plan.Foot[0].Tilt);
        const FVector Ramp(-std::sin(A), 0.f, std::cos(A));
        Check(std::acos(std::fmin(1.f, FVector::DotProduct(SoleW, Ramp))) * 180.f / Pi < 2.f, "a sole on a ramp stays on it while the man turns on the spot");
        Man E; E.Run(0.5f);
        E.Height = [A](float X, float) { return X * std::tan(A); };
        E.Normal = [A](float, float) { return FVector(-std::sin(A), 0.f, std::cos(A)); };
        E.Step(1.f / 60.f);
        const float T1 = TiltDeg(E.Plan.Foot[0].Tilt);
        Check(T1 > 3.f && T1 < 10.f, "the sole eases onto a ramp");
        Man O; O.Height = E.Height; O.Normal = E.Normal; Settled(O);
        O.In.bWanted = false;
        for (int I = 0; I < 4; ++I) O.Step(1.f / 60.f);
        std::printf("  four frames after the feet are let go on a ramp: tilt %.2f\n", TiltDeg(O.Plan.Foot[0].Tilt));
        Check(TiltDeg(O.Plan.Foot[0].Tilt) < 4.f, "the soles fade with the feet");
    }
    {
        Man M; M.Normal = [](float X, float) { return X > 25.f ? FVector(1.f, 0.f, 0.f) : FVector::UpVector; };
        M.Hit = [](float X, float) { return X > 25.f; }; Settled(M);
        Check(TiltDeg(M.Plan.Foot[0].Tilt) < 0.5f, "the face of a step gives its height, not its slope");
    }
    {
        const float A = 40.f * Pi / 180.f;
        Man M; M.Height = [A](float X, float) { return X * std::tan(A); };
        M.Normal = [A](float, float) { return FVector(-std::sin(A), 0.f, std::cos(A)); }; Settled(M);
        const FVector N(-std::sin(A), 0.f, std::cos(A));
        Check(Near(TiltDeg(M.Plan.Foot[0].Tilt), 30.f, 0.5f), "a 40 degree ramp tilts the foot 30");
        Check(std::fabs(FVector::DotProduct(M.Pose[0].Toe, N)) < 0.02f, "the toes lie flat on a 40 degree slope the foot can only tilt 30 on");
        Man S; S.Height = M.Height; S.Normal = M.Normal;
        S.In.Foot[0].Ball.Z = 12.4f; S.In.Foot[0].Ankle.Z = 18.f; Settled(S);
        Check(FVector::Dist(S.Pose[0].Toe, FVector(1.f, 0.f, 0.f)) < 0.01f, "a foot in the air keeps its toes");
    }
    {
        Man M; M.Height = [](float X, float) { return X > 25.f ? 35.f : 0.f; };
        M.In.Foot[0].Ankle.Z = 38.f; M.In.Foot[0].Ball.Z = 32.4f; Settled(M);
        Check(M.Plan.Foot[0].Ball.Z - 2.4f >= 34.9f, "a swinging foot never goes through a step, ball first");
        Man K; K.Height = [](float X, float) { return X < 25.f ? 35.f : 0.f; };
        K.In.Foot[0].Ankle.Z = 38.f; K.In.Foot[0].Ball.Z = 32.4f; Settled(K);
        Check(K.Pose[0].Ankle.Z - 8.f >= 34.9f, "a swinging foot never goes through a step, heel first");
        Man D; D.Height = [](float X, float) { return X > 10.f ? -10.f : 0.f; };
        D.In.Foot[0].Ankle.Z = 38.f; D.In.Foot[0].Ball.Z = 32.4f; Settled(D);
        Check(Near(D.Plan.Foot[0].Ball.Z, 32.4f, 0.01f), "...and is not pulled down into a dip");
    }
    {
        Man M; M.Run(0.5f);
        M.Height = [](float X, float) { return X > 25.f ? 15.f : 0.f; };
        for (int I = 0; I < 5; ++I) M.Step(1.f / 60.f);   // one frame of trace lag and four
        Check(M.Plan.Foot[0].Ball.Z - 2.4f >= 0.9f * 15.f, "a foot meets a step up within four frames");
    }

    // ---- the hips
    {
        Man M; M.Height = [](float X, float) { return X > 10.f ? -12.f : -3.f; }; Settled(M);
        Check(Near(M.Plan.Pelvis.Z, -12.f, 0.1f), "the pelvis goes down to the lower foot");
        Man U; U.Height = [](float X, float) { return X > 10.f ? 9.f : 5.f; }; Settled(U);
        Check(Near(U.Plan.Pelvis.Z, 0.f, 0.01f), "a step up under the feet never lifts the hips");
        Man D; D.Height = [](float, float) { return -60.f; }; Settled(D);
        Check(D.Plan.Pelvis.Z >= -40.05f, "a drop is not reached for, by the feet");
    }
    {
        // the lead lifted through the top of the ground's share, over a 20 cm dip
        float Z[2];
        for (int K = 0; K < 2; ++K)
        {
            Man M; M.Height = [](float X, float) { return X > 10.f ? -20.f : 0.f; };
            const float Lift = K ? 6.05f : 5.95f;
            M.In.Foot[0].Ball.Z = 2.4f + Lift; M.In.Foot[0].Ankle.Z = 8.f + Lift;
            Settled(M);
            Z[K] = M.Plan.Pelvis.Z;
        }
        Check(std::fabs(Z[0] - Z[1]) < 0.5f, "the hips do not lurch as a foot lifts out of the ground's share");
    }
    {
        Man M; M.Height = [](float, float) { return -12.f; }; Settled(M);
        M.In.bWanted = false; M.Run(0.15f);
        Check(std::fabs(M.Plan.Pelvis.Z) < 0.5f, "the hips fade with the feet");
        Man T; T.Height = [](float, float) { return -12.f; }; Settled(T);
        T.In.bTeleported = true; T.Step(1.f / 60.f);
        Check(T.Plan.Pelvis.Z > -5.f, "a man put somewhere new starts his feet afresh");
    }
    {
        // a street man's 10 cm swing carries the lead over a 20 cm ditch; the rear stands on the road
        Man M; M.Height = [](float X, float) { return X > 45.f && X < 75.f ? -20.f : 0.f; };
        M.Run(0.5f);
        float Low = 0.f;
        for (int I = 0; I <= 22; ++I)
        {
            const float U = I / 22.f; const float Lift = 10.f * std::sin(Pi * U);
            M.In.Foot[0].Ball.Z = 2.4f + Lift; M.In.Foot[0].Ankle.Z = 8.f + Lift;
            M.In.Foot[0].Ball.X = 33.f + 60.f * U; M.In.Foot[0].Ankle.X = 18.f + 60.f * U;
            M.Step(1.f / 60.f);
            Low = std::fmin(Low, M.Plan.Pelvis.Z);
        }
        std::printf("  a street swing over a ditch: the hips at most %.2f\n", Low);
        Check(Low > -1.f, "a street man's swing over a ditch leaves the hips");
    }
    {
        // the capsule steps up a 15 cm kerb in one frame
        Man M; M.Height = [](float X, float) { return X > 0.f ? 15.f : 0.f; };
        M.Height = [](float, float) { return 0.f; };
        M.Run(0.5f);
        const float Before = M.In.Mesh.Origin.Z + M.Plan.Pelvis.Z;
        M.Height = [](float X, float) { return X > 25.f ? 15.f : 0.f; };
        M.In.Mesh.Origin.Z += 15.f; M.Step(1.f / 60.f);
        const float After = M.In.Mesh.Origin.Z + M.Plan.Pelvis.Z;
        Check(std::fabs(After - Before) < 1.f, "a kerb the capsule steps up in one frame does not lift the body that frame");
        Check(!SteppedCapsule(FVector(5.7f, 0.f, 2.07f)) && SteppedCapsule(FVector(0.f, 0.f, 15.f))
              && SteppedCapsule(FVector(11.4f, 0.f, 15.f)) && !SteppedCapsule(FVector(0.f, 0.f, 0.5f)),
              "a walk up a walkable ramp is not a step; a kerb climbed in a frame is");
    }
    {
        // the weight: a start from standing to 341 cm/s over four frames
        Man M; M.Run(0.5f);
        float Most = 0.f;
        for (int I = 1; I <= 60; ++I)
        {
            M.In.Velocity = FVector(341.f * std::fmin(1.f, I / 4.f), 0.f, 0.f);
            M.Step(1.f / 60.f);
            Most = std::fmin(Most, M.Plan.Pelvis.X);
            if (I == 24) Check(std::fabs(M.Plan.Pelvis.X) < 0.5f, "...and home within 0.4 s");
        }
        std::printf("  a start throws the hips back %.2f cm\n", -Most);
        Check(Most <= -3.f && Most >= -8.f, "the hips carry a start: back 3-8 cm");
        Man C; C.In.Velocity = FVector(341.f, 0.f, 0.f); C.Run(1.f);
        Check(std::fabs(C.Plan.Pelvis.X) < 0.01f, "a steady speed carries no lag");
        Man L; L.Run(0.5f);
        float Big = 0.f;
        L.In.Velocity = FVector(-1032.f, 0.f, 0.f);
        for (int I = 0; I < 30; ++I) { L.Step(1.f / 60.f); Big = std::fmax(Big, std::fabs(L.Plan.Pelvis.X)); }
        Check(Big <= 8.001f, "a launch is held to 8 cm");
        Man F; F.Run(0.5f);
        F.In.Velocity = FVector(-648.f, 0.f, 0.f);
        for (int I = 0; I < 5; ++I) F.Step(0.015f * 0.001f);
        Check(std::fabs(F.Plan.Pelvis.X) < 0.05f, "the freeze holds the hips");
    }
}

static void Stride()
{
    std::printf("STRIDE  (a walk kept to the ground)\n");
    FStrideMeter M; const float Down[2] = { 0.f, 20.f };
    for (int I = 0; I < 20; ++I)
    {
        const float T = I * 1.5f / 60.f;
        const FVector B[2] = { FVector(30.f - 341.f * T, 15.f, 2.4f), FVector(0.f, 0.f, 20.f) };
        MeasureStride(M, 7, T, B, Down);
    }
    Check(Near(M.Speed, 341.f, 0.5f), "the stride meter reads the clip's own 341 cm/s whatever rate it plays at");
    Check(Near(StrideRate(511.f, M, 1.f), 511.f / 341.f, 0.01f) && Near(StrideRate(341.f, M, 1.f), 1.f, 0.01f), "a walk is played at the speed the man moves");
    Check(Near(StrideRate(800.f, M, 1.f), 1.6f, 1e-4f) && Near(StrideRate(60.f, M, 1.f), 0.5f, 1e-4f), "...within half and 1.6 times its own");
    Check(Near(StrideRate(682.f, M, 2.f), 1.f, 0.01f), "a man drawn twice the size walks his own clip at twice the speed");
    FStrideMeter G;
    for (int I = 0; I < 20; ++I) { const FVector B[2] = { FVector(30.f + 0.02f * I, 15.f, 2.4f), FVector(0.f, 0.f, 2.4f) }; const float L[2] = { 0.f, 0.f }; MeasureStride(G, 3, I / 60.f, B, L); }
    Check(StrideRate(300.f, G, 1.f) == 1.f, "a guard keeps its clock");
    Man W; W.In.bBlending = true;
    for (int I = 0; I < 20; ++I) { W.In.ClipTime = I / 60.f; W.In.Foot[0].Ball.X = 33.f - 5.7f * I; W.Step(1.f / 60.f); }
    Check(!W.St.Stride.bValid, "the stride meter waits out a crossfade");
}

// ------------------------------------------------------------------- hands

static std::string Slurp(const char* Path)
{
    std::string S;
    FILE* F = std::fopen(Path, "rb");
    if (!F) return S;
    char B[4096];
    size_t N;
    while ((N = std::fread(B, 1, sizeof B, F)) > 0) S.append(B, N);
    std::fclose(F);
    return S;
}

static std::vector<std::map<std::string, std::string>> ReadCsv(const char* Path);

static void Hands()
{
    std::printf("HANDS  (the striking limb, and when it is drawn)\n");

    // The limb table against the motion table build_motion.py wrote.
    {
        FILE* F = std::fopen("Content/Animation/Saud/DT_SaudMotion.csv", "rb");
        Check(F != nullptr, "DT_SaudMotion.csv found");
        int Rows = 0, Wrong = 0;
        if (F)
        {
            char Line[512];
            if (!std::fgets(Line, sizeof Line, F)) Line[0] = 0;     // header
            while (std::fgets(Line, sizeof Line, F))
            {
                std::vector<std::string> Col;
                std::string Cur;
                for (const char* P = Line; *P; ++P)
                {
                    if (*P == ',') { Col.push_back(Cur); Cur.clear(); }
                    else if (*P != '\n' && *P != '\r') Cur += *P;
                }
                Col.push_back(Cur);
                if (Col.size() < 8 || Col[2].empty()) continue;     // not an attack
                ++Rows;
                char Side = 0;
                const ELimb Limb = StrikingLimb(Col[2].c_str(), Side);
                const std::string& Want = Col[7];
                const bool Ok = (Want == "lead_arm" && Limb == ELimb::Arm && Side == 'l')
                             || (Want == "rear_arm" && Limb == ELimb::Arm && Side == 'r')
                             || (Want == "rear_leg" && Limb == ELimb::Leg && Side == 'r');
                if (!Ok) { ++Wrong; std::printf("  %s: table says %s\n", Col[2].c_str(), Want.c_str()); }
            }
            std::fclose(F);
        }
        std::printf("  %d attack rows in the motion table\n", Rows);
        Check(Rows == 9 && Wrong == 0, "StrikingLimb agrees with DT_SaudMotion's Limb for every attack");
    }
    {
        // every set's attack clips, men and Island: the table StrikeOf(Row, Set) reads is their Limb
        int Rows = 0, Wrong = 0;
        for (const char* M : { "Content/Animation/Saud/DT_SaudMotion.csv", "Content/Animation/Street/DT_StreetMotion.csv",
                               "Content/Animation/Bosses/DT_BossMotion.csv", "Content/Animation/Island/DT_IslandMotion.csv" })
            for (const auto& R : ReadCsv(M))
            {
                if (!R.count("Attack") || R.at("Attack").empty() || !R.count("Limb")) continue;
                ++Rows;
                char Side = 0;
                const ELimb L = StrikingLimb(R.at("Attack").c_str(), R.at("Fighter").c_str(), Side);
                const std::string& W = R.at("Limb");
                const bool Ok = ((W == "lead_arm" || W == "hand_l") && L == ELimb::Arm && Side == 'l')
                             || ((W == "rear_arm" || W == "hand_r") && L == ELimb::Arm && Side == 'r')
                             || ((W == "rear_leg" || W == "foot_r") && L == ELimb::Leg && Side == 'r')
                             || (W == "foot_l" && L == ELimb::Leg && Side == 'l')
                             || (W == "body" && L == ELimb::Body);              // AL-SAQR's slam
                if (!Ok) { ++Wrong; std::printf("  %s's %s: the manifest says %s\n", R.at("Fighter").c_str(), R.at("Attack").c_str(), W.c_str()); }
            }
        std::printf("  %d attack clips in every set's manifest\n", Rows);
        Check(Rows >= 30 && Wrong == 0 && StrikeOf("Special", "Gorilla").Tip == ETip::Knuckles && StrikeOf("Special", "Saud").Limb == ELimb::Leg,
              "StrikeOf a set's row is the limb its own clip throws with, every set, the Island's too");
    }
    char S = 'x';
    Check(StrikingLimb("Rage", S) == ELimb::None && S == 0, "an unknown row strikes with nothing");

    // Alpha over the Jab: startup 0.07, active 0.06.
    Check(ContactAlpha(0.f, 0.07f, 0.06f) == 0.f, "nothing at the start of the wind-up");
    Check(ContactAlpha(0.07f, 0.07f, 0.06f) == 1.f, "full on the first active frame");
    Check(Near(ContactAlpha(0.04f, 0.07f, 0.06f), 0.5f), "half at 30 ms before the first active frame");
    Check(Near(ContactAlpha(0.11f, 0.07f, 0.06f), 0.5f) && Near(ContactAlpha(0.40f, 0.18f, 0.26f, ContactLeadIn, true), 1.f),
          "a strike lets go from its first active frame; a multi-hit holds through its live frames");
    Check(ContactAlpha(0.30f, 0.07f, 0.06f) == 0.f, "gone by 100 ms into it");
    float Prev = -1.f; bool Ok = true; bool Falling = false;
    for (int I = 0; I <= 30; ++I)
    {
        const float A = ContactAlpha(I * 0.01f, 0.07f, 0.06f);
        if (Falling && A > Prev + 1e-6f) Ok = false;
        if (A < Prev - 1e-6f) Falling = true;
        Prev = A;
    }
    Check(Ok, "rises once and falls once");
    const float e = 0.001f;
    Check(ContactAlpha(0.01f + e, 0.07f, 0.06f) < 0.005f && ContactAlpha(0.07f - e, 0.07f, 0.06f) > 0.995f,
          "contact eases in: no kink at either end of its ramp");
    Check(ContactAlpha(0.07f + e, 0.07f, 0.06f) > 0.995f && ContactAlpha(0.15f - e, 0.07f, 0.06f) < 0.005f,
          "contact eases out: no kink at either end of its ramp");
    Check(ContactAlpha(0.f, 0.16f, 0.09f, 0.16f, true) == 0.f && Near(ContactAlpha(0.08f, 0.16f, 0.09f, 0.16f, true), 0.5f)
          && ContactAlpha(0.06f, 0.16f, 0.09f, 0.16f, true) > 0.1f && ContactAlpha(0.16f, 0.16f, 0.09f, 0.16f, true) == 1.f
          && ContactAlpha(0.25f, 0.16f, 0.09f, 0.16f, true) == 1.f,
          "a block rises over the striker's whole wind-up, there through every live frame");
    {
        const std::string Csv = Slurp("Content/Data/DT_Attacks.csv");
        int Rows = 0, Bad = 0;
        size_t I = Csv.find('\n');
        while (I != std::string::npos && I + 1 < Csv.size())
        {
            const size_t J = Csv.find('\n', I + 1);
            const std::string Line = Csv.substr(I + 1, (J == std::string::npos ? Csv.size() : J) - I - 1);
            I = J;
            char Name[64] = {0}, Fam[64] = {0};
            float Dmg = 0.f, Su = 0.f, Ac = 0.f, Rc = 0.f;
            if (std::sscanf(Line.c_str(), "%63[^,],%63[^,],%f,%f,%f,%f", Name, Fam, &Dmg, &Su, &Ac, &Rc) != 6) continue;
            ++Rows;
            const bool bMulti = Line.find("true", Line.size() - 6) != std::string::npos;
            if (ContactAlpha(Su + Ac + Rc - 1e-4f, Su, Ac, ContactLeadIn, bMulti) > 0.f) { ++Bad; std::printf("  %s still pulls as it ends\n", Name); }
        }
        Check(Rows == 9 && Bad == 0, "every strike's pull is gone before its recovery ends");
    }
}

/** motion_hits.py's TARGET (bone, offset in Blender metres) and TIP, by attack. */
struct FHitRow { std::string Bone, Tip; float X = 0.f, Y = 0.f, Z = 0.f; };

static std::string DictBody(const std::string& Src, const char* Head)
{
    const size_t A = Src.find(Head);
    if (A == std::string::npos) return "";
    const size_t B = Src.find('}', A);
    return B == std::string::npos ? "" : Src.substr(A + std::strlen(Head), B - A - std::strlen(Head));
}

static bool ReadHitTable(std::map<std::string, FHitRow>& Out)
{
    const std::string Src = Slurp("Tools/blender/motion_hits.py");
    const std::string T = DictBody(Src, "TARGET = {"), P = DictBody(Src, "TIP = {");
    if (T.empty() || P.empty()) return false;
    size_t I = 0;
    while ((I = T.find('"', I)) != std::string::npos)          // "Name": ("bone", (x, y, z), size)
    {
        const size_t J = T.find('"', I + 1);
        const size_t K = T.find("(\"", J), L = T.find('"', K + 2), M = T.find('(', L);
        if (J == std::string::npos || K == std::string::npos || L == std::string::npos || M == std::string::npos) return false;
        FHitRow H;
        H.Bone = T.substr(K + 2, L - K - 2);
        if (std::sscanf(T.c_str() + M + 1, "%f , %f , %f", &H.X, &H.Y, &H.Z) != 3) return false;
        Out[T.substr(I + 1, J - I - 1)] = H;
        I = T.find(')', T.find(')', M) + 1) + 1;
    }
    I = 0;
    while ((I = P.find('"', I)) != std::string::npos)          // "Name": "bone"
    {
        const size_t J = P.find('"', I + 1), K = P.find('"', J + 1), L = P.find('"', K + 1);
        if (L == std::string::npos) return false;
        const std::string Name = P.substr(I + 1, J - I - 1);
        if (!Out.count(Name)) return false;
        Out[Name].Tip = P.substr(K + 1, L - K - 1);
        I = L + 1;
    }
    return true;
}

static void Contact()
{
    std::printf("CONTACT  (the mark on the man, the point that lands, the guard that meets it)\n");

    // ---- the table against motion_hits.py, read from the file
    std::map<std::string, FHitRow> Hits;
    Check(ReadHitTable(Hits) && Hits.size() == 9, "motion_hits.py's TARGET and TIP read, nine strikes");
    int BadMark = 0, BadTip = 0, BadCover = 0;
    for (const auto& It : Hits)
    {
        const FStrike K = StrikeOf(It.first.c_str());
        const FHitRow& H = It.second;
        const FVector Want(-H.Y * 100.f, -H.X * 100.f, H.Z * 100.f);   // Blender: facing -Y, +X his left, metres
        const bool BoneOk = (H.Bone == "head" && K.Bone == EMarkBone::Head)
                         || (H.Bone == "spine_02" && K.Bone == EMarkBone::Spine02)
                         || (H.Bone == "spine_03" && K.Bone == EMarkBone::Spine03)
                         || (H.Bone == "thigh_l" && K.Bone == EMarkBone::ThighL);
        if (!BoneOk || FVector::Dist(K.Mark, Want) > 0.01f) { ++BadMark; std::printf("  %s: mark off motion_hits\n", It.first.c_str()); }
        const char Sd = H.Tip.empty() ? 0 : H.Tip.back();
        const bool TipOk = K.Side == Sd && (
            (H.Tip.rfind("hand_end_", 0) == 0 && K.Tip == ETip::Knuckles && K.Limb == ELimb::Arm)
         || (H.Tip.rfind("ball_", 0) == 0 && K.Tip == ETip::Ball && K.Limb == ELimb::Leg)
         || (H.Tip.rfind("calf_", 0) == 0 && K.Tip == ETip::Knee && K.Limb == ELimb::Leg)     // the calf's joint is the knee
         || (H.Tip.rfind("lowerarm_", 0) == 0 && K.Tip == ETip::Elbow && K.Limb == ELimb::Arm));  // the lowerarm's the elbow
        if (!TipOk) { ++BadTip; std::printf("  %s: tip off motion_hits (%s)\n", It.first.c_str(), H.Tip.c_str()); }
        if (H.X > 0.01f && CoverSide(K.Side) != 'l') ++BadCover;
        if (H.X < -0.01f && CoverSide(K.Side) != 'r') ++BadCover;
    }
    Check(BadMark == 0, "every strike's mark is motion_hits.py's TARGET, in the engine's frame");
    Check(BadTip == 0, "every strike lands the point motion_hits.py's TIP names, on its side");
    Check(BadCover == 0 && CoverSide('l') == 'r' && CoverSide('r') == 'l' && CoverSide(0) == 0,
          "a blow is met by the arm on the side it lands");

    // ---- which way each strike is going as it lands (StrikeWay): the sparks and the fire are thrown that way
    {
        const char* Rows[] = {"Jab", "Cross", "Hook", "Kick", "Knee", "Special", "Uppercut", "Elbow", "LowKick"};
        const char* Sets[] = {"Saud", "Street", "Boss", "Saqr", "Zayos", "Monkey", "Gorilla"};
        int NotUnit = 0;
        for (const char* S : Sets)
            for (const char* R : Rows)
                if (!Near(static_cast<float>(StrikeWay(R, S).Size()), 1.f, 1e-4f)) ++NotUnit;
        Check(NotUnit == 0, "every strike's way is a unit vector, in every set");
        Check(StrikeWay("Jab", "Saud").X > 0.999 && StrikeWay("Cross", "Street").X > 0.999, "a jab and a cross go straight in");
        Check(StrikeWay("Hook", "Saud").Y < -0.3 && StrikeWay("Hook", "Monkey").Y > 0.3,
              "a hook comes round from its own side: the right hand's to his left, the Monkey's left hand's to his right");
        // Saud's round kick and finisher: their clips' own last step into contact, forward, right, up
        // (A_Saud_Kick and A_Saud_Special, measured off the baked clips 2027-01-01; measure again if they change)
        const FVector ClipKick = FVector(0.65f, -0.69f, 0.31f).GetSafeNormal(), ClipSpecial = FVector(0.57f, -0.79f, 0.23f).GetSafeNormal();
        const FVector SK = StrikeWay("Kick", "Saud"), SS = StrikeWay("Special", "Saud");
        Check(FVector::DotProduct(SK, ClipKick) > 0.985 && FVector::DotProduct(SS, ClipSpecial) > 0.985,
              "Saud's round kick and his finisher throw their sparks the way their clips land (within 10 degrees)");
        Check(-SK.Y > 2.0 * SK.Z && -SS.Y > 2.0 * SS.Z && SK.X > 0.3 && SS.X > 0.3,
              "... across to his left more than twice as far as up, and into the man");
        // his uppercut, elbow and low kick the same way (2027-01-01, measured off the baked clips)
        const FVector ClipUpper = FVector(0.16f, 0.32f, 0.93f).GetSafeNormal(), ClipElbow = FVector(0.13f, -0.98f, -0.13f).GetSafeNormal(),
                      ClipLow = FVector(0.64f, -0.76f, 0.10f).GetSafeNormal();
        Check(FVector::DotProduct(StrikeWay("Uppercut", "Saud"), ClipUpper) > 0.985
              && FVector::DotProduct(StrikeWay("Elbow", "Saud"), ClipElbow) > 0.985
              && FVector::DotProduct(StrikeWay("LowKick", "Saud"), ClipLow) > 0.985,
              "the uppercut throws its sparks up, the elbow and the low kick across, as their clips land");
        // the other men's round kicks since 2027-01-01: their clips' own last step (A_<Set>_Kick and _Special)
        const char* Kickers[] = {"Street", "Boss", "Saqr"};
        const FVector Kicks[] = {FVector(0.65f, -0.69f, 0.31f), FVector(0.54f, -0.79f, 0.29f), FVector(0.65f, -0.74f, 0.17f)};
        const FVector Spins[] = {FVector(0.56f, -0.80f, 0.23f), FVector(0.56f, -0.80f, 0.23f), FVector(0.52f, -0.85f, 0.12f)};
        int Astray = 0;
        for (int I = 0; I < 3; ++I)
            Astray += (FVector::DotProduct(StrikeWay("Kick", Kickers[I]), Kicks[I].GetSafeNormal()) > 0.985
                       && FVector::DotProduct(StrikeWay("Special", Kickers[I]), Spins[I].GetSafeNormal()) > 0.985) ? 0 : 1;
        Check(Astray == 0, "every man's round kick throws its sparks the way his clip lands (within 10 degrees)");
        // AL-SAQR's two rows are within 10 degrees of the men's, so they are held closer than that
        Check(FVector::DotProduct(StrikeWay("Kick", "Saqr"), Kicks[2].GetSafeNormal()) > 0.998
              && FVector::DotProduct(StrikeWay("Special", "Saqr"), Spins[2].GetSafeNormal()) > 0.998,
              "AL-SAQR's kicks come across flatter, on rows of their own");
        Check(FVector::Dist(StrikeWay("Kick"), SK) < 1e-6 && FVector::Dist(StrikeWay("Kick", "Kicker"), SK) < 1e-6,
              "no set named, or a street man's own: the men's rows");
        const FVector MK = StrikeWay("Kick", "Monkey");
        Check(Near(static_cast<float>(MK.Z / MK.X), 0.70f / 0.55f) && Near(static_cast<float>(MK.Y / MK.X), -0.45f / 0.55f),
              "the Monkey's kick is as it was");
        const FVector GS = StrikeWay("Special", "Gorilla");
        Check(GS.Z < -0.8 && GS.Y == 0.0 && StrikeWay("Nothing", "Saud").X == 1.0, "the Gorilla's Special is his fist brought down; a row with no limb goes straight in");
    }
    {   // AL-SAQR, a glove on two legs (2026-12-30): no arms, so one slam of the whole glove for jab, cross and knee
        const FStrike J = StrikeOf("Jab", "Saqr"), Cr = StrikeOf("Cross", "Saqr"), Kn = StrikeOf("Knee", "Saqr");
        Check(J.Limb == ELimb::Body && Cr.Limb == ELimb::Body && Kn.Limb == ELimb::Body && J.Tip == ETip::None && Cr.Side == 'r'
              && J.Bone == EMarkBone::Head && FVector::Dist(Kn.Mark, StrikeOf("Jab").Mark) < 0.01f
              && StrikeOf("Kick", "Saqr").Limb == ELimb::Leg && StrikeOf("Special", "Saqr").Limb == ELimb::Leg
              && StrikeOf("Jab", "Saud").Limb == ELimb::Arm,
              "AL-SAQR's jab, cross and knee are one slam of his whole body at the chin; his kicks stay kicks");
        // the marks on his glove against motion_glove.py's ON_GLOVE, read from the file
        const std::string Body = DictBody(Slurp("Tools/blender/motion_glove.py"), "ON_GLOVE = {");
        const float His = BodyScale(189.1f);          // his head joint over Saud's (build_saqr's LEG, 1.131)
        int Read = 0, Off = 0;
        for (size_t I = 0; (I = Body.find('"', I)) != std::string::npos;)    // "Name": ("bone", (x, y, z), size)
        {
            const size_t A = Body.find('"', I + 1), B = Body.find("(\"", A), C = Body.find('"', B + 2), D = Body.find('(', C);
            if (A == std::string::npos || B == std::string::npos || C == std::string::npos || D == std::string::npos) break;
            const std::string Row = Body.substr(I + 1, A - I - 1), Bone = Body.substr(B + 2, C - B - 2);
            float X = 0.f, Y = 0.f, Z = 0.f;
            if (std::sscanf(Body.c_str() + D + 1, "%f , %f , %f", &X, &Y, &Z) != 3) break;
            I = Body.find(')', Body.find(')', D) + 1) + 1;
            ++Read;
            const FStrike K = OnVictim(StrikeOf(Row.c_str()), Row.c_str(), "Saqr");
            const bool BoneOk = (Bone == "neck_01" && K.Bone == EMarkBone::Neck01) || (Bone == "spine_02" && K.Bone == EMarkBone::Spine02)
                             || (Bone == "thigh_l" && K.Bone == EMarkBone::ThighL);
            if (!BoneOk || FVector::Dist(K.Mark * His, FVector(-Y * 100.f, -X * 100.f, Z * 100.f)) > 0.5f) { ++Off; std::printf("  %s: not on his glove where ON_GLOVE puts it\n", Row.c_str()); }
        }
        const FStrike Man = OnVictim(StrikeOf("Jab"), "Jab", "Saud"), None = OnVictim(StrikeOf("Guard"), "Guard", "Saqr");
        Check(Read == 9 && Off == 0 && Man.Bone == EMarkBone::Head && FVector::Dist(Man.Mark, StrikeOf("Jab").Mark) < 0.01f && None.Limb == ELimb::None,
              "a blow on AL-SAQR lands on his glove, at motion_glove.py's marks; on a man it lands where it did");
        FTurn S; S.Chest = 30.f; S.Head = 70.f; S.Pitch = 20.f; S.Weight.Lin = 1.f;
        const FChainTurn Full = ShareTurn(S), His2 = ShareTurn(S, HeadGive("Saqr"));
        Check(Near(His2.Yaw[3], 0.2f * Full.Yaw[3], 1e-4f) && Near(His2.Yaw[4], 0.2f * Full.Yaw[4], 1e-4f) && Near(His2.Yaw[2], Full.Yaw[2])
              && Near(His2.Pitch[4], 0.2f * Full.Pitch[4], 1e-4f) && Near(His2.Pitch[2], Full.Pitch[2]) && Full.Yaw[4] > 10.f
              && Near(HeadGive("Saud"), 1.f) && Near(HeadGive("Boss"), 1.f),
              "AL-SAQR's glove takes a fifth of the neck's and head's turn, his spine as a man's; every other man all of it");
        Check(Near(BeltOf("Saqr"), 27.f) && Near(BeltOf("Saud"), BeltForward) && Near(BeltOf("Street"), BeltForward),
              "a knee at AL-SAQR meets the front of his glove, further out than a man's belt");
    }
    Check(Near(StrikeOf("Jab").Skin, 2.f) && Near(StrikeOf("Hook").Skin, 2.f) && Near(StrikeOf("Kick").Skin, 2.5f)
          && Near(StrikeOf("Special").Skin, 2.5f) && Near(StrikeOf("Knee").Skin, 5.f)
          && Near(StrikeOf("Uppercut").Skin, 2.f) && Near(StrikeOf("Elbow").Skin, 3.f) && Near(StrikeOf("LowKick").Skin, 2.5f),
          "a blow lands its skin on the mark: the joint stops 2 cm short for the knuckles, 2.5 the ball, 3 the elbow, 5 the knee");
    {
        Check(Near(SkinOf(StrikeOf("Jab"), 1.5f), 3.f, 1e-4f) && Near(SkinOf(StrikeOf("Knee"), 1.48f), 7.4f, 1e-3f),
              "...grown with the man who throws it");
        // the knee: its joint stops its skin short of the mark where the
        // line down his front comes within a thigh and a skin of the hip
        const FVector Hip(0.f, 0.f, 95.f), Knee(20.f, 0.f, 56.f);          // a 43.8 cm thigh
        const FVector Plexus(61.f, 0.f, 125.f), Belt(40.f, 0.f, 95.f);     // 68 cm off, the belt 40
        const FVector K = KneeSwing(Hip, Knee, KneeAim(Hip, Knee, Plexus, Belt, 5.f), 1.f);
        const FVector Landed = ReachableMark(Hip, (float)FVector::Dist(Hip, Knee) + 5.f, Plexus, Belt, (float)Knee.Z);
        Check(Near((float)FVector::Dist(K, Landed), 5.f, 0.05f) && Near((float)FVector::Dist(K, Hip), (float)FVector::Dist(Knee, Hip), 1e-3f),
              "a knee lands its skin on the mark: the joint 5 cm short of it, the thigh its own length");
    }

    // ---- the mark on the man. In Unreal (X forward, Z up) a man facing +X has his left at -Y.
    {
        const FVector Him(0.f, 0.f, 0.f), Head(0.f, 0.f, 160.f), Striker(100.f, 0.f, 0.f), Fwd(1.f, 0.f, 0.f);
        FVector Mk = MarkPoint(Head, Him, Striker, StrikeOf("Hook").Mark, 1.f, Fwd);
        Check(Mk.Y < -1.f && Mk.X > 1.f && Mk.Z < 160.f, "the hook's mark is on his left jaw, in front and under the eye line");
        Mk = MarkPoint(Head, Him, FVector(-100.f, 0.f, 0.f), StrikeOf("Jab").Mark, 1.f, Fwd);
        Check(Mk.X < -5.f, "struck from behind, the mark is on the back of him, not round the far side");
        Mk = MarkPoint(Head, Him, Striker, StrikeOf("Jab").Mark, 1.5f, Fwd);
        Check(Near(FVector::Dist(Mk, Head), 1.5f * std::sqrt(200.f), 0.01f), "the mark grows with the man");
        Check(Near(BodyScale(167.2f * 1.48f), 1.48f, 1e-3f) && Near(BodyScale(167.2f), 1.f, 1e-4f),
              "a man's size is his reference head over Saud's 167.2 cm");
        int Bad = 0;
        const FVector H2(42.f, -20.f, 160.f), Him2(40.f, -20.f, 0.f), St2(140.f, 10.f, 0.f);
        for (int I = 0; I < 72; ++I)
        {
            const float Ang = I * 5.f * Pi / 180.f;
            const FVector A = MarkPoint(H2, Him2, St2, StrikeOf("Hook").Mark, 1.2f, Fwd);
            const FVector B = MarkPoint(Rotate(H2, Ang), Rotate(Him2, Ang), Rotate(St2, Ang), StrikeOf("Hook").Mark, 1.2f, Rotate(Fwd, Ang));
            if (FVector::Dist(Rotate(A, Ang), B) > 1e-2f) ++Bad;
        }
        Check(Bad == 0, "the mark turns with the fight, 72 angles");
    }

    // ---- out of reach: Saud's shoulder at 140 with 67 cm to his knuckles
    {
        const FVector Sh(0.f, 0.f, 140.f);
        FVector T = ReachableMark(Sh, 67.f, FVector(60.f, 0.f, 230.f), FVector(60.f, 0.f, 100.f), 140.f);
        Check(Near(FVector::Dist(T, Sh), 67.f, 0.05f) && Near(T.X, 60.f, 0.01f)
              && Near(T.Z, 140.f + std::sqrt(67.f * 67.f - 60.f * 60.f), 0.05f),
              "a mark out of reach slides down his front to where the limb first reaches");
        T = ReachableMark(Sh, 67.f, FVector(50.f, 10.f, 150.f), FVector(50.f, 10.f, 100.f), 140.f);
        Check(FVector::Dist(T, FVector(50.f, 10.f, 150.f)) < 1e-3f, "a mark in reach is the mark");
        // a kick from the hip at a man 170 cm away: the leg aims at his ribs' height, not his belt
        T = ReachableMark(FVector(8.f, 9.f, 95.f), 105.f, FVector(168.f, 13.f, 138.f), FVector(158.f, 0.f, 95.f), 138.f);
        Check(Near(T.Z, 138.f, 0.5f), "nothing of him in reach: the blow keeps the height the clip throws it at");
    }

    // ---- the swing gate, by degrees off the clip's line
    {
        auto GateAt = [](float Deg, bool bArm)
        {
            const float R = Deg * Pi / 180.f;
            return SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f), FVector(100.f * std::cos(R), 100.f * std::sin(R), 0.f), bArm);
        };
        Check(GateAt(0.f, true) > 0.9999f && GateAt(29.9f, true) > 0.9999f && GateAt(55.5f, true) == 0.f
              && GateAt(42.5f, true) > 0.45f && GateAt(42.5f, true) < 0.55f,
              "an arm takes its whole pull within 30 degrees of its line and none past 55");
        Check(GateAt(45.f, false) > 0.9999f && GateAt(59.9f, false) > 0.9999f && GateAt(90.5f, false) == 0.f
              && GateAt(179.f, false) == 0.f && GateAt(75.f, false) > 0.45f && GateAt(75.f, false) < 0.55f,
              "a leg takes its whole pull within 60 degrees and none past 90: never through the body");
        // an arm's gate split against his up (2026-11-10): sideways on the 30/55 band, up and
        // down on a wider one -- a blow brought down onto a shorter man is not a swipe
        {
            // the real jabs at their contact frames, read off the clips (the review's reader, the
            // clips sampled 120 a second), at the clip's own scale: the shoulder and the knuckles
            struct FJab { const char* Who; FVector Shoulder; FVector Knuckles; float Size; };
            const FJab Jabs[] = {
                { "ZAYOS", FVector(16.6f, -16.4f, 136.3f), FVector(78.0f, 0.f, 148.7f), 1.476f },    // his mesh's arm bones over Saud's
                { "AL-WAHSH", FVector(22.8f, -12.9f, 131.6f), FVector(85.1f, 0.f, 148.8f), 1.20f },
            };
            const float Chin = 148.71f;                       // Saud's chin in his guard
            float Least = 1.f, WholeAt90 = 1.f;
            for (const FJab& J : Jabs)
            {
                for (float D : { 68.f, 90.f, 110.f })         // Saud straight ahead, capsules touching at 68
                {
                    const FVector Root = J.Shoulder * J.Size, Tip = J.Knuckles * J.Size, Aim(D - 9.f, 0.f, Chin);
                    Least = std::fmin(Least, SwingGate(Root, Tip, Aim, true));
                    // the whole angle on the arm's own band, as the gate was
                    if (D == 90.f && J.Size > 1.4f)
                    {
                        const float Deg = (float)(std::acos(FVector::DotProduct((Tip - Root).GetSafeNormal(), (Aim - Root).GetSafeNormal())) * 180.f / Pi);
                        WholeAt90 = 1.f - SmoothStep((Deg - SwingFullDegreesArm) / (SwingNoneDegreesArm - SwingFullDegreesArm));
                    }
                }
            }
            std::printf("  ZAYOS's and AL-WAHSH's jabs at Saud straight ahead at 68, 90 and 110 cm: the gate %.2f at the least (the whole angle gave ZAYOS's %.2f at 90)\n", Least, WholeAt90);
            Check(Least > 0.9f && WholeAt90 < 0.05f, "a big man's punch at a smaller man straight ahead keeps its pull: coming down is not a swipe");
            // level with the clip's line it is the gate it always was
            auto Rise = [](float Deg) { const float R = Deg * Pi / 180.f; return SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f), FVector(100.f * std::cos(R), 0.f, -100.f * std::sin(R)), true); };
            Check(Rise(59.f) > 0.9999f && Rise(86.f) == 0.f && Rise(72.5f) > 0.45f && Rise(72.5f) < 0.55f && Rise(-72.5f) > 0.45f && Rise(-72.5f) < 0.55f,
                  "up or down an arm takes its whole pull within 60 degrees of its line and none past 85");
            // a man to the side is still shut out, whatever his height: 60 degrees round, 40 under
            const float R60 = 60.f * Pi / 180.f, D40 = 40.f * Pi / 180.f;
            const float SideLow = SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f),
                                            FVector(100.f * std::cos(R60) * std::cos(D40), 100.f * std::sin(R60) * std::cos(D40), -100.f * std::sin(D40)), true);
            Check(SideLow < 0.6f && GateAt(60.f, true) == 0.f, "a man well to the side is not pulled to, level or lower");
            // a leg takes the whole angle, as it did; so does an arm whose clip line is all but straight up
            const FVector Down40(100.f * std::cos(D40), 0.f, -100.f * std::sin(D40));
            const float U10 = 10.f * Pi / 180.f;
            const FVector Ahead10(100.f * std::cos(U10), 0.f, 100.f * std::sin(U10));      // a little over level, straight ahead
            Check(SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f), FVector(0.f, 0.f, -100.f), false) == 0.f
                  && SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f, 0.f, 0.f), Down40, false) > 0.9999f,
                  "a leg takes the whole angle as it did");
            Check(SwingGate(FVector(0.f, 0.f, 0.f), FVector(0.1f, 0.f, 100.f), Ahead10, true) == 0.f
                  && SwingGate(FVector(0.f, 0.f, 0.f), FVector(0.f, 0.f, 100.f), Ahead10, true) == 0.f,
                  "an arm thrown all but straight up has no side: it takes the whole angle");
            float Jump = 0.f, Last = -1.f;
            for (float E = 40.f; E <= 90.f; E += 0.25f)           // the clip's line raised from 40 degrees to straight up, the aim the same
            {
                const float R = E * Pi / 180.f;
                const float Gt = SwingGate(FVector(0.f, 0.f, 0.f), FVector(100.f * std::cos(R), 0.f, 100.f * std::sin(R)), Ahead10, true);
                if (Last >= 0.f) Jump = std::fmax(Jump, std::fabs(Gt - Last));
                Last = Gt;
            }
            Check(Jump < 0.05f, "raising an arm toward straight up, the gate never jumps");
        }
        float G = 1.f; G = StepGate(G, 0.f, 1.f / 60.f);
        const float One = G;
        for (int I = 0; I < 3; ++I) G = StepGate(G, 0.f, 1.f / 60.f);
        Check(One > 0.7f && G == 0.f, "the gate moves at most its whole way in 0.06 s");
    {
        FGate G;
        const float First = G.Step(0.f, 1.f / 60.f);       // a man the gate shuts out, on the swing's first frame
        const float Next = G.Step(1.f, 1.f / 60.f);        // then one it lets in
        G.Reset();
        Check(First == 0.f && Next > 0.f && Next < 0.5f && G.Step(0.4f, 1.f / 60.f) == 0.4f,
              "a swing's first frame takes the gate as it stands: no flick toward a man it shuts out");
    }
    }

    // ---- the strike's solve: a lead arm, the elbow under the line, the knuckles at shoulder height
    {
        const FVector R0(0.f, 0.f, 140.f), M0(30.f, 0.f, 128.f), T0(65.f, 0.f, 140.f);
        const float A0 = FVector::Dist(R0, M0), B0 = FVector::Dist(M0, T0);
        const FVector Tg(55.f, 25.f, 150.f);
        FTwoBone St = SolveStrike(R0, M0, T0, Tg, 1.f);
        Check(FVector::Dist(St.End, Tg) < 0.01f && Near(FVector::Dist(R0, St.Mid), A0, 1e-2f) && Near(FVector::Dist(St.Mid, St.End), B0, 1e-2f),
              "a strike in reach puts its tip on the target, each segment its own length");
        St = SolveStrike(R0, M0, T0, Tg, 0.f);
        Check(FVector::Dist(St.Mid, M0) < 1e-3f && FVector::Dist(St.End, T0) < 1e-3f, "at no share, the clip's own limb");
        const float Yaw = 60.f * Pi / 180.f;
        St = SolveStrike(R0, M0, T0, R0 + Rotate(T0 - R0, Yaw), 1.f);
        Check(FVector::Dist(St.Mid, R0 + Rotate(M0 - R0, Yaw)) < 0.05f && FVector::Dist(St.End, R0 + Rotate(T0 - R0, Yaw)) < 0.05f,
              "a strike swung to a target at its own reach turns as one piece");
        St = SolveStrike(R0, M0, T0, R0 + Rotate(T0 - R0, Pi * 0.5f), 0.5f);
        Check(Near(FVector::Dist(St.End, R0), FVector::Dist(T0, R0), 0.05f), "the tip swings on the arc about the root, never in toward it");
        int Bad = 0;
        for (int I = 0; I < 72; ++I)
        {
            const float Ang = I * 5.f * Pi / 180.f;
            const FTwoBone A = SolveStrike(R0, M0, T0, Tg, 0.7f);
            const FTwoBone B = SolveStrike(Rotate(R0, Ang), Rotate(M0, Ang), Rotate(T0, Ang), Rotate(Tg, Ang), 0.7f);
            if (FVector::Dist(Rotate(A.Mid, Ang), B.Mid) > 1e-2f || FVector::Dist(Rotate(A.End, Ang), B.End) > 1e-2f) ++Bad;
        }
        Check(Bad == 0, "the strike turns with the fight, 72 angles");
        // a clip arm at 171 degrees: switched on at a hair of a share it does not move
        const FVector S1(0.f, 0.f, 140.f), E1(33.f, 0.f, 137.4f), T1(66.f, 0.f, 140.f);
        const FTwoBone Z = SolveStrike(S1, E1, T1, FVector(66.f, 20.f, 150.f), 1e-4f);
        Check(FVector::Dist(Z.Mid, E1) < 0.01f && FVector::Dist(Z.End, T1) < 0.05f, "a straight clip arm is left alone at no share");
    }

    // ---- an arm folded onto a close man: a natural fold where the clip's arm is too straight
    // to say which way it bends (2026-11-10)
    {
        // Saud's cross, read off A_Saud_Cross by the review (keys 30 a second): half way from
        // key 2 to its contact key, and the contact key, where the arm is all but straight --
        // the elbow 1.6 cm off the shoulder-to-knuckle line, pointing up and out
        const FVector S25(22.3f, 14.8f, 141.0f), E25(55.8f, 13.2f, 140.6f), K25(84.4f, -2.1f, 147.2f);
        const FVector S3(24.3f, 13.2f, 139.9f), E3(56.5f, 7.8f, 147.9f), K3(88.4f, 0.0f, 153.7f);
        const FVector Aim(63.6f, 0.6f, 153.9f);                  // the chin of a man 80 cm away: 43.6 cm from the shoulder
        const FVector Down(0.f, 0.f, -1.f), Out(0.f, 1.f, 0.f);  // his right arm: its side is +Y
        const FTwoBone A = SolveStrike(S25, E25, K25, Aim, 0.75f, Down, Out), B = SolveStrike(S3, E3, K3, Aim, 1.f, Down, Out);
        const FTwoBone A0 = SolveStrike(S25, E25, K25, Aim, 0.75f), B0 = SolveStrike(S3, E3, K3, Aim, 1.f);       // the clip's bend alone, as it was
        const float ClipTravel = (float)FVector::Dist(E25, E3), Travel = (float)FVector::Dist(A.Mid, B.Mid), Travel0 = (float)FVector::Dist(A0.Mid, B0.Mid);
        std::printf("  Saud's cross folded onto a chin 80 cm away: the elbow %.1f cm under the fist, moving %.1f cm into the contact frame (the clip's own %.1f); with the clip's bend alone %.1f cm OVER the fist and %.1f cm\n",
                    (float)(B.End.Z - B.Mid.Z), Travel, ClipTravel, (float)(B0.Mid.Z - B0.End.Z), Travel0);
        Check(FVector::Dist(B.End, Aim) < 0.01f && Near((float)FVector::Dist(S3, B.Mid), (float)FVector::Dist(S3, E3), 1e-2f)
                  && Near((float)FVector::Dist(B.Mid, B.End), (float)FVector::Dist(E3, K3), 1e-2f),
              "a folded punch still puts its knuckles on the aim, each segment its own length");
        Check(B.Mid.Z < B.End.Z && B0.Mid.Z > B0.End.Z, "a straight punch folded onto a close man keeps its elbow under the fist");
        Check(Travel < 1.5f * ClipTravel && Travel0 > 2.f * ClipTravel, "...and the elbow moves no more than half again what the clip's own does into the contact frame");
        {
            // down, and to his own side: the elbow's offset from the shoulder-to-knuckle line
            const FVector Ln = (B.End - S3).GetSafeNormal();
            const FVector Off = (B.Mid - S3) - Ln * FVector::DotProduct(B.Mid - S3, Ln);
            Check(FVector::DotProduct(Off, Out) > 5.0 && FVector::DotProduct(Off, Down) > 2.0 * FVector::DotProduct(Off, Out) * 0.5,
                  "...folded down and to the arm's own side");
        }
        // his left arm, the jab's: the same fold on the other side
        auto Mirror = [](const FVector& V) { return FVector(V.X, -V.Y, V.Z); };
        const FTwoBone L = SolveStrike(Mirror(S3), Mirror(E3), Mirror(K3), Mirror(Aim), 1.f, Down, Mirror(Out));
        Check(FVector::Dist(Mirror(L.Mid), B.Mid) < 1e-2f, "the left arm folds as the right does, to its own side");
        // nothing changes where nothing folds, or where the clip's own bend is plain to see
        const FTwoBone AtReach = SolveStrike(S3, E3, K3, S3 + RotateAbout(K3 - S3, FVector(0.f, 0.f, 1.f), 0.4f), 1.f, Down, Out);
        const FTwoBone AtReach0 = SolveStrike(S3, E3, K3, S3 + RotateAbout(K3 - S3, FVector(0.f, 0.f, 1.f), 0.4f), 1.f);
        const FTwoBone NoShare = SolveStrike(S3, E3, K3, Aim, 0.f, Down, Out);
        const FVector R0(0.f, 0.f, 140.f), M0(30.f, 0.f, 128.f), T0(65.f, 0.f, 140.f), Tg(40.f, 10.f, 150.f);     // an elbow 12 cm off its line
        const FTwoBone Bent = SolveStrike(R0, M0, T0, Tg, 1.f, Down, Out), Bent0 = SolveStrike(R0, M0, T0, Tg, 1.f);
        Check(FVector::Dist(AtReach.Mid, AtReach0.Mid) == 0.f && FVector::Dist(NoShare.Mid, E3) < 1e-3f && FVector::Dist(Bent.Mid, Bent0.Mid) == 0.f,
              "a punch at its own reach, a strike at no share and an arm with a bend of its own are solved as they always were");
        // a leg is given no natural fold: the clip's bend alone
        const FTwoBone Leg = SolveStrike(S3, E3, K3, Aim, 1.f, FVector::ZeroVector, Out);
        Check(FVector::Dist(Leg.Mid, B0.Mid) == 0.f, "a limb given no down -- a leg -- keeps the clip's bend alone");
    }

    // ---- the knee strike lands the knee
    {
        const FVector Hip(0.f, 0.f, 90.f), Knee(30.f, 0.f, 115.f), Plexus(60.f, 10.f, 128.f);
        const FVector K1 = KneeSwing(Hip, Knee, Plexus, 1.f);
        Check(Near(FVector::Dist(K1, Hip), FVector::Dist(Knee, Hip), 1e-2f), "the knee swings on the thigh: a thigh's length from the hip");
        Check(FVector::CrossProduct((K1 - Hip).GetSafeNormal(), (Plexus - Hip).GetSafeNormal()).Size() < 1e-3f
              && FVector::DotProduct(K1 - Hip, Plexus - Hip) > 0.f, "...pointed at the mark");
        Check(FVector::Dist(KneeSwing(Hip, Knee, Plexus, 0.f), Knee) < 1e-3f, "at no share, the clip's knee");
    }

    // ---- the guard meets a blow: his left arm in the Block, the glove at the forehead
    {
        const FVector Up = FVector::UpVector;
        const FVector Sh(0.f, -20.f, 140.f), El(20.f, -22.f, 118.f), Ha(22.f, -12.f, 160.f), Other(22.f, 30.f, 160.f);
        const float A = FVector::Dist(Sh, El), B = FVector::Dist(El, Ha);
        const FVector MeetHigh(25.f, -42.f, 152.f);          // a hook's, out by his left jaw, 30 cm across
        FTwoBone Cv = Cover(Sh, El, Ha, MeetHigh, true, 1.f, Up, Other, 1.f);
        const FVector Moved = Cv.End - Ha;
        Check(Moved.Size() <= 15.01f && Moved.Size() > 14.f && FVector::DotProduct(Moved, MeetHigh - Ha) > 0.f,
              "a guard moves at most a hand's breadth (15 cm) to meet a blow, toward it");
        Check(Near(Cv.End.Z, Ha.Z, 0.01f), "a head blow is met by the glove at the height the clip holds it");
        Check(Near(FVector::Dist(Sh, Cv.Mid), A, 1e-2f) && Near(FVector::Dist(Cv.Mid, Cv.End), B, 1e-2f), "...the arm its own length");
        // a jab down the middle, the other glove 15 cm across: the glove stops a fist's width from it
        const FVector Lg(22.f, -7.5f, 160.f), Rg(22.f, 7.5f, 160.f);
        Cv = Cover(Sh, El, Lg, FVector(25.f, 7.f, 152.f), true, 1.f, Up, Rg, 1.f);
        Check(Flat(Cv.End - Rg) >= 8.99f && Flat(Cv.End - Lg) > 5.f, "a blow down the middle never drives one glove into the other");
        const FVector MeetLow(6.f, -40.f, 118.f);           // a kick's, low in front of his left ribs
        // (2026-11-10: the whole arm swings about the shoulder -- with the fist held up the
        // elbow could only go round the shoulder-to-fist line, sideways and away from the blow)
        Cv = Cover(Sh, El, Ha, MeetLow, false, 1.f, Up, Other, 1.f);
        Check(FVector::Dist(Cv.Mid, MeetLow) < FVector::Dist(El, MeetLow) - 1.f
              && FVector::Dist(Cv.Mid, El) <= 15.01f && Near(FVector::Dist(Sh, Cv.Mid), A, 1e-2f) && Near(FVector::Dist(Cv.Mid, Cv.End), B, 1e-2f),
              "a body blow is met by the arm swung about the shoulder, at most a hand's breadth at the elbow, each segment its own length");
        Cv = Cover(Sh, El, Ha, MeetLow, false, 0.f, Up, Other, 1.f);
        const FTwoBone Cv2 = Cover(Sh, El, Ha, MeetHigh, true, 0.f, Up, Other, 1.f);
        Check(FVector::Dist(Cv.Mid, El) < 1e-3f && FVector::Dist(Cv.End, Ha) < 1e-3f && FVector::Dist(Cv2.End, Ha) < 1e-3f, "at no share, the clip's guard");
        {
            // Saud's own Block (A_Saud_Block's first key, read off the clip by the review) against
            // a kick at his ribs: the elbow comes DOWN onto it
            const FVector S(17.2f, -18.0f, 129.5f), E(49.7f, -9.5f, 130.7f), H(33.3f, -7.6f, 151.3f), O(33.3f, 7.4f, 151.3f), Kick(18.0f, -12.2f, 119.4f);
            const FTwoBone K = Cover(S, E, H, Kick, false, 1.f, Up, O, 1.f);
            std::printf("  Saud's Block against a kick at the ribs: the elbow %.1f cm lower and %.1f cm nearer the blow, the glove %.1f cm lower, %.1f cm from the other\n",
                        (float)(E.Z - K.Mid.Z), (float)(FVector::Dist(E, Kick) - FVector::Dist(K.Mid, Kick)), (float)(H.Z - K.End.Z), Flat(K.End - O));
            Check(E.Z - K.Mid.Z >= 8.0 && FVector::Dist(K.Mid, Kick) < FVector::Dist(E, Kick) - 5.0,
                  "a kick at the ribs brings the Block's elbow down onto it");
            Check(FVector::Dist(K.Mid, E) <= 15.01 && Near((float)FVector::Dist(S, K.Mid), (float)FVector::Dist(S, E), 1e-2f)
                      && Near((float)FVector::Dist(K.Mid, K.End), (float)FVector::Dist(E, H), 1e-2f) && Flat(K.End - O) >= 8.99f,
                  "...the arm swung as one piece, a hand's breadth at most, the gloves a fist apart");
            // a man 1.48 of his size in the same guard
            const float Z = 1.48f;
            const FTwoBone Kz = Cover(S * Z, E * Z, H * Z, Kick * Z, false, 1.f, Up, O * Z, Z);
            Check(E.Z * Z - Kz.Mid.Z >= 8.0 && FVector::Dist(Kz.Mid, E * Z) <= 15.01 && Flat(Kz.End - O * Z) >= 8.99f * Z,
                  "...and a giant's too, by the same hand's breadth");
            // a blow that would swing the glove into the other one stops a fist's width short
            const FTwoBone In = Cover(S, E, H, FVector(30.f, 20.f, 120.f), false, 1.f, Up, O, 1.f);
            Check(Flat(In.End - O) >= 8.99f, "a body blow across him never drives one glove into the other");
            // nothing to turn to: the clip's own arm, and never a NaN (no sabotage for this one:
            // the swing toward nothing is no swing, so neither guard's removal breaks it)
            const FTwoBone None = Cover(S, E, H, S, false, 1.f, Up, O, 1.f), Along = Cover(S, E, H, S + (E - S) * 2.f, false, 1.f, Up, O, 1.f);
            Check(FVector::Dist(None.Mid, E) < 1e-3f && FVector::Dist(None.End, H) < 1e-3f && FVector::Dist(Along.Mid, E) < 1e-2f && FVector::Dist(Along.End, H) < 1e-2f,
                  "a blow at the shoulder itself, or along the upper arm, leaves the clip's guard");
        }
        const FVector Chin(10.f, 0.f, 150.f), Root(95.f, 15.f, 145.f);
        const FVector G = MeetPoint(Chin, Root, BlockStandOff), Stop = MeetPoint(Chin, Root, BlockStandOff + BlockFaceGap);
        Check(Near(FVector::Dist(G, Chin), 9.f, 0.01f), "the guard meets a blow 9 cm in front of its mark, on its line");
        Check(FVector::Dist(Stop, Chin) >= FVector::Dist(G, Chin) + 5.f
              && FVector::CrossProduct((Stop - Chin).GetSafeNormal(), (Root - Chin).GetSafeNormal()).Size() < 1e-3f,
              "a blocked blow stops in front of the guard, never through it");
        Check(FVector::Dist(MeetPoint(Chin, Root, 500.f), Root) < 1e-3f, "...and never past the striker");
    }

    // ---- the ramps everything rides
    {
        FRamp Rp;
        Rp.Lin = 0.01f; const float Lo = Rp.Value();
        Rp.Lin = 0.99f; const float Hi = Rp.Value();
        Rp.Lin = 0.5f;
        Check(Lo < 0.001f && Hi > 0.999f && Near(Rp.Value(), 0.5f), "a ramp starts and stops at rest");
        FRamp R30, R60, R120;
        for (int I = 0; I < 3; ++I) R30.Step(true, 1.f / 30.f, 0.2f, 0.1f);
        for (int I = 0; I < 6; ++I) R60.Step(true, 1.f / 60.f, 0.2f, 0.1f);
        for (int I = 0; I < 12; ++I) R120.Step(true, 1.f / 120.f, 0.2f, 0.1f);
        Check(Near(R30.Lin, 0.5f, 1e-4f) && Near(R60.Lin, 0.5f, 1e-4f) && Near(R120.Lin, 0.5f, 1e-4f), "a ramp is the same at 30, 60 and 120 Hz");
        for (int I = 0; I < 3; ++I) R30.Step(false, 1.f / 30.f, 0.2f, 0.1f);
        Check(R30.Value() == 0.f, "...and lets go over its own time");
    }

    // ---- the guard fist, carried with the head's yaw about the neck
    {
        const FVector Neck(0.f, 0.f, 152.f), Fist(25.f, -8.f, 150.f), Up = FVector::UpVector;
        FCarry C = Carry(Fist, Neck, Up, 20.f);
        Check(FVector::Dist(C.Fist, Neck + Rotate(Fist - Neck, 20.f * Pi / 180.f)) < 0.01f && Near(C.Share, 1.f),
              "a guard fist is carried with the head's own turn, about the neck");
        C = Carry(Fist, Neck, Up, 70.f);
        const float Whole = FVector::Dist(Neck + Rotate(Fist - Neck, 70.f * Pi / 180.f), Fist);
        Check(Near(FVector::Dist(C.Fist, Fist), 12.f, 0.01f), "a guard fist follows the head at most 12 cm");
        Check(Near(C.Share * Whole, 12.f, 0.01f), "...and its knuckles turn only as far as it was carried");
        Check(FVector::Dist(Carry(Fist, Neck, Up, 0.f).Fist, Fist) < 1e-4f, "no turn, no carry");
    }

    // ---- the box a blow is looked for in
    Check(InBlowBox(FVector(0.f, 0.f, 0.f), FVector(1.f, 0.f, 0.f), FVector(220.f, 0.f, 0.f), 130.f, 80.f)
          && !InBlowBox(FVector(0.f, 0.f, 0.f), FVector(1.f, 0.f, 0.f), FVector(240.f, 0.f, 0.f), 130.f, 80.f),
          "a man 30 cm past a blow's own box is in the box it is looked for in; 50 past is not");

    // ---- one swing's hold on one man
    {
        bool Ok = true;
        for (float Hz : {30.f, 60.f, 144.f})
        {
            FStrikeTrack T; float Best = 0.f, BestT = 1e9f;
            for (int I = 0; I * (1.f / Hz) < 0.26f; ++I)
            {
                const float Clock = I / Hz;
                T.Step(true, 0, Clock, 0.07f, 0.06f, false, true, false, 1.f / Hz);
                if (std::fabs(Clock - 0.07f) < BestT) { BestT = std::fabs(Clock - 0.07f); Best = T.Alpha(); }
            }
            if (Best < 0.98f) Ok = false;
        }
        Check(Ok, "a strike is whole at the frame nearest its first active frame, at 30, 60 and 144 Hz");
        FStrikeTrack T;
        T.Step(true, 0, 1.f / 60.f, 0.07f, 0.06f, false, true, false, 1.f / 60.f);
        for (int I = 0; I < 14; ++I) T.Step(false, 0, 0.f, 0.07f, 0.06f, false, false, false, 1.f / 60.f);
        Check(T.NewSwing(true, 0, 1.f / 60.f), "a swing interrupted on its first frame and thrown again is a new swing");
        FStrikeTrack L; float Clock = 0.f;
        for (; Clock < 0.04f; Clock += 1.f / 60.f) L.Step(true, 0, Clock, 0.10f, 0.07f, false, true, false, 1.f / 60.f);
        bool Gone = false, Back = false;
        for (int I = 0; I < 12; ++I, Clock += 1.f / 60.f)
        {
            L.Step(true, 0, Clock, 0.10f, 0.07f, false, I > 6, I == 0, 1.f / 60.f);
            if (I == 5 && L.Alpha() == 0.f) Gone = true;
            if (I > 6 && L.Alpha() > 0.f) Back = true;
        }
        Check(Gone && !Back, "a man lost before the blow lands is let go, and nobody takes his place");
        FStrikeTrack D; Clock = 0.f;
        for (; Clock < 0.075f; Clock += 1.f / 60.f) D.Step(true, 0, Clock, 0.07f, 0.06f, false, true, false, 1.f / 60.f);
        const float Before = D.Schedule;
        D.Step(true, 0, Clock, 0.07f, 0.06f, false, false, true, 1.f / 60.f);
        Check(D.Hold.Value() == 1.f && D.Alpha() > 0.f && Before > 0.f, "a landed blow keeps its pull when the man is thrown clear");
        Check(!D.FreshMark(), "the mark is held from the first active frame");
        FStrikeTrack K; Clock = 0.f;
        for (; Clock < 0.09f; Clock += 1.f / 60.f) K.Step(true, 1, Clock, 0.10f, 0.07f, false, true, false, 1.f / 60.f);
        K.Step(false, 1, 0.f, 0.10f, 0.07f, false, false, false, 1.f / 60.f);
        const float After1 = K.Alpha();
        K.Step(false, 1, 0.f, 0.10f, 0.07f, false, false, false, 1.f / 60.f);
        K.Step(false, 1, 0.f, 0.10f, 0.07f, false, false, false, 1.f / 60.f);
        Check(After1 > 0.f && K.Alpha() == 0.f, "a swing taken away lets go in 0.05 s");
    }

    // ---- the blow a guard holds
    {
        // a jab 0 to 0.26, a cross (0.10 / 0.07) from 0.28: the guard meets the cross as it lands
        // as the engine does: the blow held while its swing lasts; another taken only when the guard is free
        FBlockTrack B; float AtCross = 0.f; int Held = -1;
        for (int I = 0; I <= 30; ++I)
        {
            const float T = I / 60.f;
            float S = -1.f; int Cur = -1;
            if (T < 0.26f) { S = ContactAlpha(T, 0.07f, 0.06f, 0.07f, true); Cur = 0; }
            else if (T >= 0.28f) { S = ContactAlpha(T - 0.28f, 0.10f, 0.07f, 0.10f, true); Cur = 1; }
            if (Cur >= 0 && Cur == Held) B.Step(true, S, 1.f / 60.f);
            else if (Cur >= 0 && B.Free()) { Held = Cur; B.Take(S); B.Step(true, S, 1.f / 60.f); }
            else B.Step(false, 0.f, 1.f / 60.f);
            if (I == 23) AtCross = B.Alpha();
        }
        std::printf("  the guard at the cross's first active frame: %.3f\n", AtCross);
        Check(AtCross >= 0.99f, "a combo's second blow is met as it lands");
        FBlockTrack C; C.Take(0.f); for (int I = 0; I < 12; ++I) C.Step(true, 1.f, 1.f / 60.f);
        C.Step(false, 0.f, 1.f / 60.f);
        Check(C.Alpha() > 0.5f, "a blow that vanishes is let go of, not dropped");
        for (int I = 0; I < 5; ++I) C.Step(false, 0.f, 1.f / 60.f);
        Check(C.Alpha() == 0.f && C.Free(), "...over 0.08 s, and then the guard is free");
        FBlockTrack M; M.Take(0.f); for (int I = 0; I < 12; ++I) M.Step(true, 0.f, 1.f / 60.f);
        M.Take(0.6f);
        Check(M.Alpha() == 0.f, "a guard caught mid-swing eases in from nothing");
    }

    // ---- which blow a guard holds when more than one comes (ChooseBlow, 2026-11-10, review F22):
    // run as UpdateBlock runs it -- every swing in its Attack state is seen, the held one by identity
    {
        struct FSwing { float Start, Startup, Active, Recovery; float Gone; };   // Gone: when the swing is taken away (1e9 never)
        struct FOut { float Most = 0.f, AtLive = -1.f, LeastWhileShown = 1.f; int HeldAtLive = -2; bool bCut = false; };
        auto Guard = [](const std::vector<FSwing>& Sw, int Watch, float Hz, std::vector<float>* Trace = nullptr) -> FOut
        {
            FOut O; FBlockTrack B; int Held = -1;
            const float Dt = 1.f / Hz;
            for (int N = 0; N <= (int)std::lround(1.2f * Hz); ++N)
            {
                const float T = N * Dt;
                std::vector<FBlowSeen> Seen; std::vector<int> Which; int HeldAt = -1;
                for (int I = 0; I < (int)Sw.size(); ++I)
                {
                    const float E = T - Sw[I].Start;
                    if (E < 0.f || E >= Sw[I].Startup + Sw[I].Active + Sw[I].Recovery || T >= Sw[I].Gone) continue;
                    if (I == Held) HeldAt = (int)Seen.size();
                    FBlowSeen S; S.Elapsed = E; S.Startup = Sw[I].Startup; S.Active = Sw[I].Active;
                    Seen.push_back(S); Which.push_back(I);
                }
                const int Pick = ChooseBlow(Seen.data(), (int)Seen.size(), HeldAt, B.Free());
                if (HeldAt >= 0 && Pick != HeldAt && BlowSchedule(Seen[HeldAt]) > 0.f) O.bCut = true;   // left while it still showed
                if (Pick >= 0)
                {
                    if (Pick != HeldAt) { Held = Which[Pick]; B.Take(BlowSchedule(Seen[Pick])); }
                    B.Step(true, BlowSchedule(Seen[Pick]), Dt);
                }
                else { Held = -1; B.Step(false, 0.f, Dt); }
                if (Trace) Trace->push_back(B.Alpha());
                const float E = T - Sw[Watch].Start;
                if (E >= Sw[Watch].Startup - 1e-5f && E <= Sw[Watch].Startup + Sw[Watch].Active + 1e-5f)
                {
                    const float A = Held == Watch ? B.Alpha() : 0.f;
                    if (O.AtLive < 0.f) { O.AtLive = A; O.HeldAtLive = Held; }
                    O.Most = std::fmax(O.Most, A);
                    O.LeastWhileShown = std::fmin(O.LeastWhileShown, A);
                }
            }
            return O;
        };
        const float Never = 1e9f;
        // DT_Attacks' rows: Jab .07/.06/.13, Cross .10/.07/.19, Hook .14/.08/.26, Kick .16/.09/.28
        const FSwing Firsts[4] = { {0.f, 0.07f, 0.06f, 0.13f, Never}, {0.f, 0.10f, 0.07f, 0.19f, Never}, {0.f, 0.14f, 0.08f, 0.26f, Never}, {0.f, 0.16f, 0.09f, 0.28f, Never} };
        bool bMet = true; float Least = 1.f, LeastAtLive = 1.f;
        for (const FSwing& First : Firsts)
            for (float Hz : { 30.f, 60.f, 120.f })
            {
                // a second man's jab going live 0.10 s after the first blow's live frames end: into the first man's recovery
                const FSwing Jab = { First.Startup + First.Active + 0.10f - 0.07f, 0.07f, 0.06f, 0.13f, Never };
                const FOut O = Guard({ First, Jab }, 1, Hz);
                Least = std::fmin(Least, O.Most); LeastAtLive = std::fmin(LeastAtLive, O.AtLive);
                if (O.Most < 0.9f) bMet = false;
            }
        std::printf("  a second man's jab into the first man's recovery: the guard reaches %.2f at least inside its live frames (%.2f at its first)\n", Least, LeastAtLive);
        Check(bMet, "a second man's blow thrown into the first man's recovery is met inside its live frames");
        {
            // two blows coming at once: the first is kept while anything of it shows, though the second is further in
            const FOut O = Guard({ {0.f, 0.16f, 0.09f, 0.28f, Never}, {0.10f, 0.07f, 0.06f, 0.13f, Never} }, 0, 60.f);
            // ...and a jab thrown so that it is further in while the kick lets go: the kick is still kept to its end
            const FOut Q = Guard({ {0.f, 0.16f, 0.09f, 0.28f, Never}, {0.20f, 0.07f, 0.06f, 0.13f, Never} }, 0, 60.f);
            Check(O.LeastWhileShown >= 0.99f && O.HeldAtLive == 0 && !O.bCut && !Q.bCut,
                  "a blow still showing is never cut for another: the kick is held through its live frames and while it lets go");
            // a jab held, two kicks winding up behind it: when nothing of the jab shows, the kick furthest into
            // its swing is the one taken, whichever order they are seen in
            const FOut P = Guard({ {0.f, 0.07f, 0.06f, 0.13f, Never}, {0.12f, 0.16f, 0.09f, 0.28f, Never}, {0.06f, 0.16f, 0.09f, 0.28f, Never} }, 2, 60.f);
            const FOut R = Guard({ {0.f, 0.07f, 0.06f, 0.13f, Never}, {0.06f, 0.16f, 0.09f, 0.28f, Never}, {0.12f, 0.16f, 0.09f, 0.28f, Never} }, 1, 60.f);
            Check(P.Most >= 0.9f && R.Most >= 0.9f, "of two blows coming the one furthest into its swing is taken");
        }
        {
            // the held swing is taken away mid-blow (its man was hit) while another winds up: let go of, then the next
            std::vector<float> Tr;
            Guard({ {0.f, 0.16f, 0.09f, 0.28f, 0.20f}, {0.14f, 0.16f, 0.09f, 0.28f, Never} }, 1, 60.f, &Tr);
            float Jump = 0.f; for (size_t I = 1; I < Tr.size(); ++I) Jump = std::fmax(Jump, std::fabs(Tr[I] - Tr[I - 1]));
            std::printf("  the held swing taken away mid-blow: the guard's largest step in a frame %.2f\n", Jump);
            Check(Tr[12] > 0.5f && Jump < 0.45f, "a held blow that vanishes is let go of before the next is taken: the guard never jumps");
        }
        {
            // one man's combo through the same chooser: a jab 0 to 0.26, a cross from 0.28
            const FOut O = Guard({ {0.f, 0.07f, 0.06f, 0.13f, Never}, {0.28f, 0.10f, 0.07f, 0.19f, Never} }, 1, 60.f);
            Check(O.AtLive >= 0.99f, "...and a combo's second blow is still met as it lands");
        }
        {
            // 2026-11-11, the second reading: a held blow that ends by itself. A second man's jab
            // begun at any moment from the frame nothing of the first blow shows (its live frames
            // and ContactLeadOut over) to past the end of the first man's recovery, at every phase
            // of the frame: taken as it begins to show, and whole when it lands.
            float LeastLanding = 1.f, LeastMost = 1.f, MostSpent = 0.f;
            for (const FSwing& First : Firsts)
                for (float Hz : { 30.f, 60.f, 120.f })
                    for (int Phase = 0; Phase < 4; ++Phase)
                    {
                        const float P = Phase * 0.25f / Hz;
                        for (int L = 0; L <= 30; ++L)
                        {
                            const FSwing A = { P, First.Startup, First.Active, First.Recovery, Never };
                            const FSwing Jab = { P + First.Startup + First.Active + ContactLeadOut + 0.01f * L, 0.07f, 0.06f, 0.13f, Never };
                            const FOut O = Guard({ A, Jab }, 1, Hz);
                            LeastLanding = std::fmin(LeastLanding, O.AtLive); LeastMost = std::fmin(LeastMost, O.Most);
                        }
                        // ...and nothing of the first blow is left showing once its own schedule is at nothing
                        std::vector<float> Tr;
                        Guard({ { P, First.Startup, First.Active, First.Recovery, Never } }, 0, Hz, &Tr);
                        for (int N = 0; N < (int)Tr.size(); ++N)
                            if (N / Hz >= P + First.Startup + First.Active + ContactLeadOut + 1e-4f) MostSpent = std::fmax(MostSpent, Tr[N]);
                    }
            std::printf("  a second man's jab begun after nothing of the first blow shows: the guard %.2f at least as it lands (%.2f inside its live frames); of a blow that has ended by itself %.2f still shows\n",
                        LeastLanding, LeastMost, MostSpent);
            Check(LeastLanding >= 0.99f, "a blow that begins once nothing of the held one shows is met whole as it lands, whenever it begins: the guard is not deaf while it lets go");
            Check(MostSpent == 0.f, "...and nothing is left showing of a blow that has ended by itself");
            // one man's jab and his next: the swing over at 0.26, the next thrown that frame
            float LeastNext = 1.f;
            for (float Hz : { 30.f, 60.f, 120.f, 144.f, 240.f })
                LeastNext = std::fmin(LeastNext, Guard({ {0.f, 0.07f, 0.06f, 0.13f, Never}, {0.26f, 0.07f, 0.06f, 0.13f, Never} }, 1, Hz).AtLive);
            std::printf("  one man's jab after his jab: the guard %.2f at least as the second lands\n", LeastNext);
            Check(LeastNext >= 0.99f, "a man's second jab is met whole as it lands, at 30 to 240 Hz");
        }
    }
}

// -------------------------------------------------------------------- head

static void Head()
{
    std::printf("HEAD  (yaw to 100, pitch to 30, within 900 cm)\n");
    const FVector Me(0.f, 0.f, 0.f), Eyes(0.f, 0.f, 165.f), F(1.f, 0.f, 0.f);
    float Y = 0.f, P = 0.f;
    LookAngles(Me, Eyes, F, FVector(200.f, 0.f, 0.f), FVector(200.f, 0.f, 165.f), Y, P);
    Check(Near(Y, 0.f) && Near(P, 0.f), "straight ahead: ahead");
    LookAngles(Me, Eyes, F, FVector(100.f, 100.f, 0.f), FVector(100.f, 100.f, 165.f), Y, P);
    Check(Near(Y, 45.f, 0.05f), "a man at +Y of +X: the yaw is + (the way FQuat turns +X to +Y)");
    float Side = 1.f;
    LookAngles(Me, Eyes, F, FVector(-100.f, 10.f, 0.f), FVector(-100.f, 10.f, 165.f), Y, P);
    Check(Near(HoldSide(Y, Side), 100.f, 0.05f), "behind on his +Y side: held at the limit, that side");
    Side = -1.f;
    LookAngles(Me, Eyes, F, FVector(-100.f, -10.f, 0.f), FVector(-100.f, -10.f, 165.f), Y, P);
    Check(Near(HoldSide(Y, Side), -100.f, 0.05f), "behind on his -Y side: held at the limit, that side");
    LookAngles(Me, Eyes, F, FVector(100.f, 0.f, 0.f), FVector(100.f, 0.f, 265.f), Y, P);
    Check(Near(P, 30.f, 0.05f), "45 up is held at 30");
    LookAngles(Me, Eyes, F, FVector(100.f, 0.f, 0.f), FVector(100.f, 0.f, 145.f), Y, P);
    Check(Near(P, -std::atan2(20.f, 100.f) * 180.f / Pi, 0.05f), "a little down is a little down");
    LookAngles(Me, Eyes, F, FVector(100.f, 0.f, 0.f), FVector(5.f, 5.f, 165.f), Y, P);
    Check(Near(Y, 0.f, 1.f), "the yaw is the line between the men's middles, not to his head a hand off my eyes");
    int Bad = 0;
    for (int I = 0; I < 72; ++I)
    {
        const float Ang = I * 5.f * Pi / 180.f;
        const FVector T(60.f, 140.f, 0.f), TE(60.f, 140.f, 190.f);
        float Y0, P0, Y1, P1;
        LookAngles(Me, Eyes, F, T, TE, Y0, P0);
        LookAngles(Me, Eyes, Rotate(F, Ang), Rotate(T, Ang), Rotate(TE, Ang), Y1, P1);
        if (!Near(Y0, Y1, 1e-2f) || !Near(P0, P1, 1e-2f)) ++Bad;
    }
    Check(Bad == 0, "the look turns with the facing, 72 angles");
}

// ------------------------------------------------------------ body and look

static float YawOf(const FVector& V) { return std::atan2(V.Y, V.X) * 180.f / Pi; }
static float PitchOf(const FVector& V) { return std::asin(std::fmax(-1.f, std::fmin(1.f, V.Z / V.Size()))) * 180.f / Pi; }

// The proxy's application, done with RotateAbout (which turns as FQuat
// does): the root about up by the hips' yaw, then each of the five, root
// first, yaw about up and pitch about its axis, every bone above it
// carried along. Where the chest (spine_03) and the face (head) end up.
static void Apply(const FChainTurn& T, const FVector& Forward, const FVector& Up, FVector& Chest, FVector& Face)
{
    FVector Axis[ChainBones];
    PitchAxes(T, Forward, Up, Axis);
    FVector Dir[ChainBones];
    for (int I = 0; I < ChainBones; ++I) Dir[I] = RotateAbout(Forward, Up, T.Hips * Pi / 180.f);
    for (int I = 0; I < ChainBones; ++I)
        for (int J = I; J < ChainBones; ++J)
        {
            Dir[J] = RotateAbout(Dir[J], Up, T.Yaw[I] * Pi / 180.f);
            Dir[J] = RotateAbout(Dir[J], Axis[I], T.Pitch[I] * Pi / 180.f);
        }
    Chest = Dir[2];
    Face = Dir[4];
}

static FTurn Whole() { FTurn S; S.Weight.Lin = 1.f; return S; }

// One fighter's turn over a stretch of frames, the actor's yaw snapped once
// at the start: the visible hips, chest and face, off the NEW facing.
struct FTrace { std::vector<float> Hips, Chest, Face; };
static FTrace Run(float Snap, float LookYaw, bool bStriking, float Hz, float Seconds, FTurn S = Whole())
{
    FTrace Out;
    const int N = (int)(Seconds * Hz + 0.5f);
    for (int I = 0; I < N; ++I)
    {
        TurnStep(S, I == 0 ? Snap : 0.f, LookYaw, 0.f, true, false, bStriking, false, 1.f / Hz);
        const FChainTurn T = ShareTurn(S);
        FVector C, F;
        Apply(T, FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
        Out.Hips.push_back(T.Hips);
        Out.Chest.push_back(YawOf(C));
        Out.Face.push_back(YawOf(F));
    }
    return Out;
}

static float MostStep(const std::vector<float>& V, float From)
{
    float Worst = std::fabs(WrapDegrees(V[0] - From));
    for (size_t I = 1; I < V.size(); ++I) Worst = std::fmax(Worst, std::fabs(WrapDegrees(V[I] - V[I - 1])));
    return Worst;
}

static void Body()
{
    std::printf("BODY AND LOOK  (the hips' lag, the chain, the look)\n");

    Check(Near(WrapDegrees(190.f), -170.f) && Near(WrapDegrees(-190.f), 170.f) && Near(WrapDegrees(540.f), 180.f)
          && Near(WrapDegrees(-180.f), 180.f), "a yaw is wrapped to (-180, 180]");
    Check(WrapDegrees(std::numeric_limits<float>::quiet_NaN()) == 0.f && WrapDegrees(std::numeric_limits<float>::infinity()) == 0.f
          && WrapDegrees(-std::numeric_limits<float>::infinity()) == 0.f,
          "a yaw that is no number of turns is none, and does not hang");

    // ---- the hips: they keep their place when the facing snaps, then follow
    {
        FTurn S = Whole();
        TurnStep(S, 90.f, 0.f, 0.f, true, false, false, false, 0.f);
        Check(Near(S.Hips, -90.f), "a facing snapped 90: the hips stay where they were in the world");
        FTurn A = S, B = S;
        TurnStep(A, 0.f, 0.f, 0.f, true, false, false, false, 1.f / 60.f);
        const float First = A.Hips;
        for (int I = 1; I < 30; ++I) TurnStep(A, 0.f, 0.f, 0.f, true, false, false, false, 1.f / 60.f);
        for (int I = 0; I < 15; ++I) TurnStep(B, 0.f, 0.f, 0.f, true, false, false, false, 1.f / 30.f);
        Check(First <= -70.f && std::fabs(A.Hips) < 1.f, "...and come round within half a second, not at once");
        Check(Near(A.Hips, B.Hips, 1.f), "...the same at 30 and 60 Hz");
    }
    {
        const FTrace T = Run(180.f, 0.f, false, 60.f, 0.8f);
        Check(MostStep(T.Hips, 180.f) <= 18.01f && MostStep(T.Chest, 180.f) <= 24.01f && MostStep(T.Face, 180.f) <= 30.01f,
              "no part turns faster than its cap: 18, 24 and 30 degrees a frame at 60 Hz");
        bool Leads = true, Ahead = false;
        for (size_t I = 0; I < T.Hips.size(); ++I)
        {
            const float H = std::fabs(T.Hips[I]), C = std::fabs(WrapDegrees(T.Chest[I])), F = std::fabs(WrapDegrees(T.Face[I]));
            if (C > H + 0.01f || F > C + 0.01f) Leads = false;
            if (H - C > 10.f) Ahead = true;
        }
        Check(Leads && Ahead, "coming round, the face leads the chest and the chest leads the hips");
        float Twist = 0.f;
        for (size_t I = 0; I < T.Hips.size(); ++I) Twist = std::fmax(Twist, std::fabs(WrapDegrees(T.Chest[I] - T.Hips[I])));
        Check(Twist <= 35.01f && Twist > 30.f, "...and the trunk twists over the hips up to 35 degrees, never past");
    }
    {
        // a strike: the jab is live 70 ms after it starts
        const FTrace T = Run(180.f, 0.f, true, 60.f, 0.067f);
        std::printf("  a half turn into a jab, at its first live frame: hips %.1f, face %.1f\n", T.Hips.back(), T.Face.back());
        Check(std::fabs(T.Hips.back()) < 20.f && std::fabs(WrapDegrees(T.Face.back())) < 3.f,
              "a half turn into a jab: by its first live frame the face is on the line and the hips nearly");
        const FTrace U = Run(180.f, 0.f, true, 60.f, 0.3f);
        bool With = true;
        for (size_t I = 0; I < U.Hips.size(); ++I) if (std::fabs(WrapDegrees(U.Chest[I] - U.Hips[I])) > 5.f) With = false;
        Check(With, "in a strike the chest goes with the hips");
        Check(MostStep(U.Hips, 180.f) <= 54.01f && MostStep(U.Face, 180.f) <= 90.01f, "...three times as fast, and no faster");
    }
    {
        bool Ok = true;
        for (float Hz : {60.f, 30.f})
        {
            FTurn S = Whole();
            for (int I = 0; I < (int)(2.f * Hz); ++I) TurnStep(S, 180.f / Hz, 0.f, 0.f, true, false, false, false, 1.f / Hz);
            const FChainTurn T = ShareTurn(S);
            FVector C, F; Apply(T, FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
            std::printf("  circling at %.0f Hz: hips %.1f, face %.1f\n", Hz, S.Hips, YawOf(F));
            if (!(S.Hips < -5.f && S.Hips > -15.f && std::fabs(YawOf(F)) < 12.f)) Ok = false;
        }
        Check(Ok, "circling at 180 degrees a second the hips trail 5-15 behind and the face stays within 12, at 30 and 60 Hz");
    }
    {
        FTurn S = Whole(); S.Hips = 120.f; S.Chest = -30.f; S.Head = -90.f;
        TurnStep(S, 0.f, 0.f, 0.f, true, false, false, true, 1.f / 60.f);
        Check(S.Hips == 0.f && S.Chest == 0.f && S.Head == 0.f, "a man put through a door does not spin round after");
        Check(!Teleported(FVector(500.f, -300.f, 0.f), FVector(615.f, -300.f, 0.f)) && !Teleported(FVector(0.f, 0.f, 0.f), FVector(150.f, 0.f, 0.f)),
              "a dash at 10 frames a second is not a teleport");
        Check(Teleported(FVector(500.f, -300.f, 0.f), FVector(500.f, 100.f, 0.f)), "a man moved 4 m in a frame was put there");
    }
    {
        // a stick flick of 175 that settles 30 more on the next frame
        FTurn S = Whole();
        float Actor = 0.f, Prev = 0.f; bool Fwd = true;
        for (int I = 0; I < 40; ++I)
        {
            const float Turned = I == 0 ? 175.f : I == 1 ? 30.f : 0.f;
            Actor += Turned;
            TurnStep(S, Turned, 0.f, 0.f, true, false, false, false, 1.f / 60.f);
            const float World = Actor + S.Hips;
            if (World < Prev - 0.01f) Fwd = false;
            Prev = World;
        }
        Check(Fwd, "a second snap the same way does not reverse the turn");
    }

    // ---- the weight
    {
        bool Ok = true;
        for (float Hz : {60.f, 120.f})
        {
            FTurn A;
            for (int I = 0; I < (int)std::lround(0.15f * Hz); ++I) TurnStep(A, 0.f, 0.f, 0.f, true, false, false, false, 1.f / Hz);
            const float Half = A.Weight.Value();
            for (int I = 0; I < (int)std::lround(0.15f * Hz); ++I) TurnStep(A, 0.f, 0.f, 0.f, true, false, false, false, 1.f / Hz);
            if (!Near(Half, 0.5f, 0.01f) || !Near(A.Weight.Value(), 1.f, 1e-3f)) Ok = false;
        }
        Check(Ok, "the look's weight builds frame on frame: half at 0.15 s, whole at 0.3, at 60 Hz as at 120");
        FTurn D = Whole();
        for (int I = 0; I < 4; ++I) TurnStep(D, 0.f, 0.f, 0.f, false, true, false, false, 1.f / 60.f);
        Check(D.Weight.Value() == 0.f, "a man knocked down lets go of the look in 0.06 s");
    }
    {
        FTurn S; S.Hips = 40.f; S.Chest = -30.f; S.Head = -60.f; S.Pitch = 10.f;
        const FChainTurn T = ShareTurn(S);
        float Sum = 0.f;
        for (int I = 0; I < ChainBones; ++I) Sum += std::fabs(T.Yaw[I]) + std::fabs(T.Pitch[I]);
        Check(Sum == 0.f, "the look off: the clip's own chest and head");
        Check(Near(T.Hips, 40.f), "...and the hips' lag still shown, so nothing snaps");
    }
    {
        FTurn S = Whole(); S.Hips = 60.f;
        for (int I = 0; I < 60; ++I) TurnStep(S, 0.f, 0.f, 0.f, false, true, false, false, 1.f / 60.f);
        Check(Near(S.Hips, 60.f), "on the floor the lag holds");
        // a man 90 degrees to the side; a blow lands 6 frames into the turn
        FTurn R = Whole(); float Prev = 0.f; bool Ok = true;
        for (int I = 0; I < 30; ++I)
        {
            TurnStep(R, I == 0 ? 0.f : 0.f, 90.f, 0.f, I < 6, false, false, false, 1.f / 60.f);
            FVector C, F; Apply(ShareTurn(R), FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
            const float Off = std::fabs(YawOf(F));
            if (I > 6 && Off > Prev + 1e-3f) Ok = false;
            Prev = Off;
        }
        Check(Ok, "a blow mid-turn never turns the face further from the facing");
    }

    // ---- the chain: the face on the look, the chest a share, the limits
    {
        FTurn S = Whole();
        for (int I = 0; I < 120; ++I) TurnStep(S, 0.f, 70.f, 0.f, true, false, false, false, 1.f / 60.f);
        const FChainTurn T = ShareTurn(S);
        FVector C, F; Apply(T, FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
        Check(Near(YawOf(F), 70.f, 0.2f), "a man 70 degrees to the side: the face ends on him");
        Check(YawOf(C) > 15.f && YawOf(C) < 35.f, "...the chest turns toward him too, a share, not the whole");
        Check(Near(T.Hips, 0.f, 0.01f), "...and the hips stay on the facing");
    }
    {
        int Bad = 0;
        for (int Look = -100; Look <= 100; Look += 5)
            for (int Hips = -180; Hips <= 180; Hips += 15)
                for (int Twist = -150; Twist <= 150; Twist += 50)
                {
                    FTurn S = Whole(); S.Hips = (float)Hips; S.Chest = (float)Twist; S.Head = (float)(Look - Hips);
                    const FChainTurn T = ShareTurn(S);
                    for (int I = 0; I < 3; ++I) if (std::fabs(T.Yaw[I]) > 16.f) ++Bad;
                    for (int I = 3; I < 5; ++I) if (std::fabs(T.Yaw[I]) > 50.f) ++Bad;
                    if (std::fabs(T.Yaw[0] + T.Yaw[1] + T.Yaw[2]) > 35.01f) ++Bad;
                    if (std::fabs(T.Yaw[3] + T.Yaw[4]) > 75.01f) ++Bad;
                }
        Check(Bad == 0, "no trunk bone turns over 16 degrees nor neck bone over 50; the trunk 35 at most, the neck 75");
    }
    {
        float Yaw = 0.f, Pitch = 0.f;
        LookAngles(FVector(0.f, 0.f, 0.f), FVector(0.f, 0.f, 160.f), FVector(1.f, 0.f, 0.f), FVector(150.f, 0.f, 0.f), FVector(150.f, 0.f, 260.f), Yaw, Pitch);
        Check(Near(Pitch, 30.f, 0.05f) && Near(Yaw, 0.f, 0.05f), "a man a metre taller at 150 cm: the face up 30, no more");
        FTurn S = Whole();
        for (int I = 0; I < 120; ++I) TurnStep(S, 0.f, Yaw, Pitch, true, false, false, false, 1.f / 60.f);
        const FChainTurn T = ShareTurn(S);
        FVector C, F; Apply(T, FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
        Check(Near(PitchOf(F), 30.f, 0.3f), "...the face ends up 30");
        Check(PitchOf(C) > 0.5f && PitchOf(C) < 6.f, "...the chest a little, the neck and head the rest");
    }
    {
        FTurn S = Whole();
        for (int I = 0; I < 120; ++I) TurnStep(S, 0.f, 100.f, 0.f, true, false, false, false, 1.f / 60.f);
        bool Front = true;
        for (int I = 0; I < 120; ++I)
        {
            TurnStep(S, 0.f, -100.f, 0.f, true, false, false, false, 1.f / 60.f);
            if (std::fabs(S.Hips + S.Head) > 100.5f) Front = false;
        }
        Check(Front, "a look swung from one side to the other goes round the front, never behind");
    }
    {
        // a man straight behind, swaying a centimetre either side
        FTurn S = Whole(); float Prev = 0.f; bool Ok = true; float Sign = 0.f;
        for (int I = 0; I < 40; ++I)
        {
            TurnStep(S, 0.f, (I % 2) ? 179.f : -179.f, 0.f, true, false, false, false, 1.f / 60.f);
            FVector C, F; Apply(ShareTurn(S), FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
            const float Face = YawOf(F);
            if (I > 20 && std::fabs(Face - Prev) > 1.f) Ok = false;
            if (I > 3) { if (Sign == 0.f) Sign = Face > 0.f ? 1.f : -1.f; else if (Face * Sign < 0.f) Ok = false; }
            Prev = Face;
        }
        Check(Ok, "a man straight behind: the face keeps one shoulder");
        float Side = 1.f;
        const float Held = HoldSide(-120.f, Side);
        const float Then = HoldSide(-99.f, Side);
        Check(Near(Held, 100.f) && Near(Then, -99.f) && Side < 0.f, "...and changes it when he comes within the limit on the other side");
    }
    {
        // a look taken up afresh takes its shoulder from the man himself (2026-11-10). He is
        // settled on a man dead ahead -- a fraction of a degree to either side, as FaceTowards'
        // dead band leaves him, or exactly ahead -- and then a man on the flank, past what the
        // face can turn to, is looked at: over his own shoulder, not the one kept from before
        float Worst = 0.f, WorstAfterReel = 0.f;
        for (float Hz : { 30.f, 60.f, 120.f })
        {
            for (float Ahead : { 0.7f, -0.7f, 0.f })
            {
                for (float Flank : { -110.f, 110.f })
                {
                    for (int Way = 0; Way < 2; ++Way)
                    {
                        FTurn S = Whole();
                        const float Dt = 1.f / Hz;
                        for (int I = 0; I < (int)Hz; ++I) TurnStep(S, 0.f, Ahead, 0.f, true, false, false, false, Dt, -1.f, 0.f, -1.f, I == 0);
                        // Way 0: a new man; Way 1: the same look let go for a reel, then taken up again
                        if (Way == 1) for (int I = 0; I < 5; ++I) TurnStep(S, 0.f, 0.f, 0.f, false, false, false, false, Dt);
                        for (int I = 0; I < (int)Hz; ++I) TurnStep(S, 0.f, Flank, 0.f, true, false, false, false, Dt, -1.f, 0.f, -1.f, Way == 0 && I == 0);
                        FVector C, F; Apply(ShareTurn(S), FVector(1.f, 0.f, 0.f), FVector::UpVector, C, F);
                        const float Off = std::fabs(WrapDegrees(YawOf(F) - Flank));
                        (Way == 0 ? Worst : WorstAfterReel) = std::fmax(Way == 0 ? Worst : WorstAfterReel, Off);
                    }
                }
            }
        }
        std::printf("  a man on the flank at 110, after one dead ahead: the face ends %.1f degrees off him (%.1f taken up again after a reel)\n", Worst, WorstAfterReel);
        Check(Worst < 15.f, "a new man on the flank is looked at over his own shoulder, whoever was looked at before");
        Check(WorstAfterReel < 15.f, "...and so is a look taken up again after a reel");
    }
    {
        int Bad = 0;
        for (int I = 0; I < 72; ++I)
        {
            const float A = I * 5.f * Pi / 180.f;
            const FVector Fwd(std::cos(A), std::sin(A), 0.f);
            FTurn S = Whole(); S.Hips = 20.f; S.Chest = -10.f; S.Head = 30.f; S.Pitch = 12.f;
            const FChainTurn T = ShareTurn(S);
            FVector C, F; Apply(T, Fwd, FVector::UpVector, C, F);
            if (!Near(WrapDegrees(YawOf(F) - I * 5.f), 50.f, 0.2f) || !Near(PitchOf(F), 12.f, 0.2f)) ++Bad;
            if (!Near(WrapDegrees(YawOf(C) - I * 5.f), 10.f, 0.2f)) ++Bad;
        }
        Check(Bad == 0, "the chain turns with the facing, 72 angles: chest at hips + twist, face at hips + turn, pitch kept");
    }

    // ---- who he looks at
    {
        Check(Threatens(0.02f, 0.07f, 0.06f) && Threatens(0.10f, 0.07f, 0.06f), "a strike in its wind-up or live threatens");
        Check(!Threatens(0.14f, 0.07f, 0.06f), "a man in his recovery is no threat");
        const FVector Me(0.f, 0.f, 0.f), F(1.f, 0.f, 0.f);
        FLookCandidate C[3];
        C[0].Centre = FVector(150.f, 0.f, 0.f);
        C[1].Centre = FVector(0.f, 300.f, 0.f); C[1].bThreat = true;
        Check(ChooseLook(C, 2, Me, F) == 1, "a man swinging at me takes the look from a nearer man");
        C[0].bVictim = true;
        Check(ChooseLook(C, 2, Me, F) == 0, "my own victim keeps the look from a man swinging at me");
        C[0].bVictim = false; C[1].bThreat = false; C[1].bVictim = true;
        Check(ChooseLook(C, 2, Me, F) == 1, "the man my strike is drawn to takes it from a nearer bystander");
        C[1].bVictim = false;
        C[0].Centre = FVector(200.f, 0.f, 0.f);
        C[1].Centre = FVector(-150.f, 0.f, 0.f);
        Check(ChooseLook(C, 2, Me, F) == 0, "nobody swinging: a man behind counts double the one in front");
        C[0].Centre = FVector(1000.f, 0.f, 0.f);
        Check(ChooseLook(C, 1, Me, F) == -1, "nobody in reach: nobody");
        int Cur = -1, Flicks = 0;
        for (int I = 0; I < 40; ++I)
        {
            const float E = (I % 2) ? 1.f : -1.f;
            C[0].Centre = FVector(200.f + E, 60.f, 0.f);
            C[1].Centre = FVector(200.f - E, -60.f, 0.f);
            C[0].bCurrent = Cur == 0; C[1].bCurrent = Cur == 1;
            const int P = ChooseLook(C, 2, Me, F);
            if (Cur >= 0 && P != Cur) ++Flicks;
            Cur = P;
        }
        Check(Cur >= 0 && Flicks == 0, "two men a hair apart trading places: the look never flicks");
        C[0].Centre = FVector(200.f, 60.f, 0.f); C[0].bCurrent = true;
        C[1].Centre = FVector(130.f, -40.f, 0.f); C[1].bCurrent = false;
        Check(ChooseLook(C, 2, Me, F) == 1, "...but a man a third nearer takes it");
        // a threat whose box's edge flickers across me keeps the look while his swing lasts
        FLookCandidate D[2];
        D[0].Centre = FVector(120.f, 0.f, 0.f);
        D[1].Centre = FVector(0.f, 250.f, 0.f);
        int Was = -1; Flicks = 0;
        for (int I = 0; I < 40; ++I)
        {
            D[1].bThreat = (I % 2) == 0;
            D[0].bCurrent = Was == 0; D[1].bCurrent = Was == 1;
            D[1].bWasThreat = Was == 1;
            const int P = ChooseLook(D, 2, Me, F);
            if (I > 0 && P != Was) ++Flicks;
            Was = P;
        }
        Check(Was == 1 && Flicks == 0, "a man swinging at me keeps the look though his box's edge flickers");
        int BadT = 0;
        const FVector Off(500.f, -300.f, 0.f);
        for (int I = 0; I < 72; ++I)
        {
            const float A = I * 5.f * Pi / 180.f;
            FLookCandidate R[2];
            R[0].Centre = Rotate(FVector(150.f, 0.f, 0.f), A) + Off;
            R[1].Centre = Rotate(FVector(0.f, 300.f, 0.f), A) + Off; R[1].bThreat = true;
            if (ChooseLook(R, 2, Me + Off, Rotate(F, A)) != 1) ++BadT;
            R[1].bThreat = false; R[1].Centre = Rotate(FVector(-150.f, 0.f, 0.f), A) + Off;
            R[0].Centre = Rotate(FVector(200.f, 0.f, 0.f), A) + Off;
            if (ChooseLook(R, 2, Me + Off, Rotate(F, A)) != 0) ++BadT;
            R[0].Centre = Rotate(FVector(200.f, 60.f, 0.f), A) + Off; R[0].bCurrent = true;
            R[1].Centre = Rotate(FVector(130.f, -40.f, 0.f), A) + Off;
            if (ChooseLook(R, 2, Me + Off, Rotate(F, A)) != 1) ++BadT;
        }
        Check(BadT == 0, "the choice turns and moves with the fight, 72 angles, 5 m off the origin");
    }
}

// ------------------------------------------------------------- crossfade

static float Sum(const FCrossfade& C) { float S = 0.f; for (int I = 0; I < C.Num; ++I) S += C.Layers[I].Weight; return S; }
static float WeightOf(const FCrossfade& C, int Clip) { float S = 0.f; for (int I = 0; I < C.Num; ++I) if (C.Layers[I].Clip == Clip) S += C.Layers[I].Weight; return S; }
static const FLayer* Find(const FCrossfade& C, int Clip) { for (int I = 0; I < C.Num; ++I) if (C.Layers[I].Clip == Clip) return &C.Layers[I]; return nullptr; }

static void Crossfade()
{
    std::printf("CROSSFADE  (clips give way to each other)\n");
    const float Dt = 1.f / 60.f;
    enum { Guard = 0, Walk = 1, WalkL = 2, Jab = 3, Hit = 4, Down = 5 };

    FCrossfade C;
    C.Play(Guard, 2.618f, true, false, 0.2f, false);
    C.Advance(Dt);
    Check(C.Num == 1 && Near(C.Layers[0].Weight, 1.f), "the first clip is on at once, alone");
    for (int I = 0; I < 30; ++I) C.Advance(Dt);
    C.Play(Walk, 0.571f, true, false, 0.2f, false);
    Check(Near(WeightOf(C, Guard), 1.f, 1e-6f) && Near(WeightOf(C, Walk), 0.f, 1e-6f), "a cut moves no weight at the instant it starts");
    C.Advance(0.002f);
    Check(WeightOf(C, Walk) < 0.001f, "the incoming clip eases in, with no speed at the start");
    for (int I = 0; I < 98; ++I) C.Advance(0.196f / 98.f);
    Check(WeightOf(C, Walk) > 0.999f && WeightOf(C, Walk) < 1.f, "...and eases out, with no speed at the end");
    C.Advance(0.01f);
    Check(C.Num == 1 && Near(WeightOf(C, Walk), 1.f, 1e-6f), "the cut over, the old clip is gone and the new one whole");
    {
        FCrossfade X;
        X.Play(Jab, 0.26f, false, false, 0.f, false);
        for (int I = 0; I < 12; ++I) X.Advance(Dt);
        const float T0 = X.Layers[0].Time;
        X.Play(Guard, 2.618f, true, false, 0.2f, false);
        X.Advance(Dt);
        const FLayer* J = Find(X, Jab);
        Check(J && Near(J->Time, T0 + Dt, 1e-5f), "the outgoing strike plays on under the guard at its own time");
        for (int I = 0; I < 6; ++I) X.Advance(Dt);
        J = Find(X, Jab);
        Check(J && Near(J->Time, 0.26f, 1e-5f), "...and holds its last frame when it runs out");
        FCrossfade Y;
        Y.Play(Guard, 2.618f, true, false, 0.f, false);
        for (int I = 0; I < 200; ++I) Y.Advance(Dt);
        const float G0 = Y.Layers[0].Time;
        Y.Play(Jab, 0.26f, false, false, 0.05f, false);
        Y.Advance(Dt);
        const FLayer* G = Find(Y, Guard);
        Check(G && Near(G->Time, std::fmod(G0 + Dt, 2.618f), 1e-4f), "an outgoing loop runs on");
        FCrossfade Z;
        Z.Play(Walk, 0.571f, true, false, 0.f, false);
        Z.Play(Guard, 2.618f, true, false, 0.2f, false);
        Z.Advance(Dt, 1.5f);
        Check(Near(Z.Layers[0].Time, 1.5f * Dt, 1e-6f) && Near(Find(Z, Walk)->Time, Dt, 1e-6f), "only the newest clip's clock runs at the stride's rate");
    }
    {
        FCrossfade X;
        const int S0 = X.Serial;
        X.Play(Guard, 2.618f, true, false, 0.f, false);
        const int S1 = X.Serial;
        X.Play(Guard, 2.618f, true, false, 0.f, false);
        const int S2 = X.Serial;
        X.Play(Guard, 2.618f, true, true, 0.f, false);
        Check(S1 != S0 && S2 == S1 && X.Serial != S2, "a new or restarted clip moves the serial; one left alone does not");
    }
    {
        FCrossfade X;
        unsigned Seed = 12345u;
        auto Rand = [&Seed]() { Seed = Seed * 1664525u + 1013904223u; return (Seed >> 8) & 0xFFFF; };
        float Worst = 0.f;
        for (int I = 0; I < 20000; ++I)
        {
            if (Rand() % 4 == 0)
            {
                const int Clip = Rand() % 6;
                X.Play(Clip, 0.3f + 0.1f * Clip, Clip < 3, Rand() % 5 == 0, 0.02f * (Rand() % 10), Rand() % 2 == 0);
            }
            X.Advance(Dt * (Rand() % 3));
            Worst = std::fmax(Worst, std::fabs(Sum(X) - 1.f));
            for (int K = 0; K < X.Num; ++K) if (X.Layers[K].Weight < -1e-6f || X.Layers[K].Weight > 1.f + 1e-6f) Worst = 1.f;
        }
        Check(Worst < 1e-4f, "the weights always sum to one, each between 0 and 1");
    }
    {
        FCrossfade X;
        X.Play(Guard, 2.618f, true, false, 0.f, false);
        X.Advance(Dt);
        X.Play(Walk, 0.571f, true, false, 0.2f, false);
        for (int I = 0; I < 6; ++I) X.Advance(Dt);
        const float G = WeightOf(X, Guard), W = WeightOf(X, Walk);
        X.Play(Jab, 0.26f, false, false, 0.05f, false);
        X.Advance(1e-4f);
        Check(std::fabs(WeightOf(X, Guard) - G) < 1e-3f && std::fabs(WeightOf(X, Walk) - W) < 1e-3f && WeightOf(X, Jab) < 1e-3f,
              "a cut started mid-cut takes every clip on from the weight it had");
    }
    {
        FCrossfade X;
        X.Play(Walk, 0.571f, true, false, 0.f, false);
        for (int I = 0; I < 10; ++I) X.Advance(Dt);
        X.Play(WalkL, 0.571f, true, false, 0.15f, true);
        for (int I = 0; I < 3; ++I) X.Advance(Dt);
        const float W = WeightOf(X, Walk), T = Find(X, Walk)->Time;
        X.Play(Walk, 0.571f, true, false, 0.15f, true);
        Check(X.Num == 2 && Near(WeightOf(X, Walk), W, 1e-6f) && Near(Find(X, Walk)->Time, T, 1e-6f),
              "a clip asked for again mid-cut comes back from its own weight and time, not from nothing");
    }
    {
        FCrossfade X;
        X.Play(Walk, 0.571f, true, false, 0.f, false);
        for (int I = 0; I < 13; ++I) X.Advance(Dt);
        const float Phase = X.Layers[0].Time / 0.571f;
        X.Play(WalkL, 0.571f, true, false, 0.15f, true);
        Check(Near(X.Layers[0].Time / 0.571f, Phase, 1e-5f), "a walk into a walk starts at the same share of the stride");
        X.Play(Jab, 0.26f, false, false, 0.05f, true);
        Check(Near(X.Layers[0].Time, 0.f), "a one-shot always starts on its first frame");
    }
    {
        FCrossfade X;
        X.Play(Hit, 0.22f, false, false, 0.f, false);
        for (int I = 0; I < 6; ++I) X.Advance(Dt);
        X.Play(Guard, 2.618f, true, false, 0.2f, false);
        X.Advance(Dt);
        X.Play(Hit, 0.22f, false, true, 0.03f, false);
        Check(X.Num == 3 && X.Layers[0].Clip == Hit && Near(X.Layers[0].Time, 0.f) && Near(X.Layers[0].Weight, 0.f),
              "a second hit while the first still fades starts a fresh one from its first frame");
    }
    {
        FCrossfade X; int MaxNum = 0;
        unsigned Seed = 99u;
        auto Rand = [&Seed]() { Seed = Seed * 1664525u + 1013904223u; return (Seed >> 8) & 0xFFFF; };
        for (int I = 0; I < 600; ++I)
        {
            const int Clip = Rand() % 3;
            X.Play(Clip, Clip == Guard ? 2.618f : 0.571f, true, false, Clip == Guard ? 0.2f : 0.15f, Clip != Guard);
            X.Advance(Dt);
            if (X.Num > MaxNum) MaxNum = X.Num;
        }
        Check(MaxNum <= 3, "three clips flicking every frame never need a fourth layer");
    }
    {
        FCrossfade X;
        X.Play(0, 1.f, false, false, 0.f, false);
        for (int Clip = 1; Clip <= 4; ++Clip) { X.Play(Clip, 1.f, false, false, 0.5f, false); X.Advance(0.05f); }
        float Min = 2.f; int MinClip = -1;
        for (int I = 0; I < X.Num; ++I) if (X.Layers[I].Weight < Min) { Min = X.Layers[I].Weight; MinClip = X.Layers[I].Clip; }
        X.Play(5, 1.f, false, false, 0.5f, false);
        Check(X.Num == MaxLayers && !Find(X, MinClip) && Near(Sum(X), 1.f, 1e-5f), "a fifth clip inside one cut drops the lightest");
    }
    {
        FCrossfade X;
        X.Play(0, 2.f, true, false, 0.f, false); X.Advance(Dt);
        X.Play(1, 2.f, true, false, 0.3f, false); X.Advance(0.1f);
        X.Play(2, 2.f, true, false, 0.3f, false); X.Advance(0.05f);
        X.Play(3, 2.f, true, false, 0.3f, false); X.Advance(0.02f);
        const float Value[4] = { 10.f, -4.f, 7.f, 1.f };
        float Want = 0.f; for (int I = 0; I < X.Num; ++I) Want += X.Layers[I].Weight * Value[X.Layers[I].Clip];
        float Mix = Value[X.Layers[X.Num - 1].Clip], Under = X.Layers[X.Num - 1].Weight;
        for (int I = X.Num - 2; I >= 0; --I)
        {
            const float Share = FoldShare(Under, X.Layers[I].Weight);
            Mix = Value[X.Layers[I].Clip] * Share + Mix * (1.f - Share);
            Under += X.Layers[I].Weight;
        }
        Check(X.Num == 4 && Near(Mix, Want, 1e-4f), "the proxy's fold gives every clip exactly its weight");
    }
    {
        FCrossfade X;
        X.Play(Guard, 2.618f, true, false, 0.f, false);
        X.Advance(Dt);
        X.Play(Hit, 0.34f, false, false, 0.03f, false);
        for (int I = 0; I < 5; ++I) X.Advance(0.015f * 0.001f);
        Check(WeightOf(X, Hit) < 0.001f && X.Layers[0].Time < 1e-4f, "a 75 ms freeze holds a cut and its clips");
        (void)Down;
    }
    {
        FEase E; E.X = 1.f;
        E.To(0.f, 40.f, 0.f);
        Check(E.X == 1.f && E.V == 0.f, "the freeze holds a spring where it is");
        FEase A, B; A.X = B.X = 1.f;
        for (int I = 0; I < 18; ++I) A.To(0.f, 14.f, 1.f / 60.f);
        for (int I = 0; I < 9; ++I) B.To(0.f, 14.f, 1.f / 30.f);
        Check(Near(A.X, B.X, 1e-4f) && A.X > 0.f, "a spring lands in the same place at 30 and 60 Hz, never past");
    }
}

// ------------------------------------------------------------------ plants

/** One CSV line into fields, quotes honoured (DT_Fighters' Moves column). */
static std::vector<std::string> CsvFields(const std::string& Line)
{
    std::vector<std::string> Out(1);
    bool bQuoted = false;
    for (size_t I = 0; I < Line.size(); ++I)
    {
        const char C = Line[I];
        if (C == '"') { if (bQuoted && I + 1 < Line.size() && Line[I + 1] == '"') { Out.back() += '"'; ++I; } else bQuoted = !bQuoted; }
        else if (C == ',' && !bQuoted) Out.emplace_back();
        else if (C != '\r' && C != '\n') Out.back() += C;
    }
    return Out;
}

/** A CSV as rows of name -> field. */
static std::vector<std::map<std::string, std::string>> ReadCsv(const char* Path)
{
    std::vector<std::map<std::string, std::string>> Rows;
    const std::string All = Slurp(Path);
    std::vector<std::string> Head;
    size_t At = 0;
    while (At < All.size())
    {
        size_t End = All.find('\n', At);
        if (End == std::string::npos) End = All.size();
        const std::string Line = All.substr(At, End - At);
        At = End + 1;
        if (Line.empty() || Line == "\r") continue;
        const std::vector<std::string> F = CsvFields(Line);
        if (Head.empty()) { Head = F; continue; }
        std::map<std::string, std::string> R;
        for (size_t I = 0; I < Head.size() && I < F.size(); ++I) R[Head[I]] = F[I];
        Rows.push_back(R);
    }
    return Rows;
}

/** How many runs of down (or of air) a foot's frames make, round the loop. */
static int Runs(const char* Foot, int N, bool bDown)
{
    int R = 0;
    for (int I = 0; I < N; ++I)
    {
        const bool Here = (Foot[I] != '.') == bDown, Before = (Foot[(I + N - 1) % N] != '.') == bDown;
        if (Here && !Before) ++R;
    }
    return R;
}

/** The longest run of down (or of air) round the loop, in frames. */
static int Longest(const char* Foot, int N, bool bDown)
{
    int Best = 0;
    for (int I = 0; I < N; ++I)
    {
        int L = 0;
        while (L < N && ((Foot[(I + L) % N] != '.') == bDown)) ++L;
        Best = L > Best ? L : Best;
    }
    return Best;
}

/** The middle of the one run of down round the loop, as a share of it. */
static float MiddleOfDown(const char* Foot, int N)
{
    int Start = -1;
    for (int I = 0; I < N; ++I) if (Foot[I] != '.' && Foot[(I + N - 1) % N] == '.') { Start = I; break; }
    if (Start < 0) return 0.f;
    int L = 0;
    while (L < N && Foot[(Start + L) % N] != '.') ++L;
    return std::fmod((Start + 0.5f * (L - 1)) / N, 1.f);
}

static bool EndsWith(const std::string& S, const char* Tail)
{
    const size_t T = std::strlen(Tail);
    return S.size() >= T && S.compare(S.size() - T, T, Tail) == 0;
}

static void Grow(Man& M, float K);   // a man of another size, below

static void Plants()
{
    std::printf("PLANTS  (every clip's feet on the floor, measured from the clips: SaudPlants.h)\n");

    // ---- the table is every clip, frame for frame, and sorted for Find
    const char* Manifests[] = { "Content/Animation/Saud/DT_SaudMotion.csv", "Content/Animation/Street/DT_StreetMotion.csv",
                                "Content/Animation/Bosses/DT_BossMotion.csv" };
    std::vector<std::map<std::string, std::string>> Clips;
    for (const char* M : Manifests) { const auto R = ReadCsv(M); Clips.insert(Clips.end(), R.begin(), R.end()); }
    // ...and Saud's motion capture (its own manifest, fewer columns; since
    // 2026-10-03, his walk and run picked by speed), measured the same way
    const auto Mocap = ReadCsv("Content/Animation/Saud/DT_SaudMocap.csv");
    int Missing = 0, WrongFrames = 0;
    std::vector<std::map<std::string, std::string>> All = Clips;
    All.insert(All.end(), Mocap.begin(), Mocap.end());
    // ...and his relaxed stand (build_stand_clip.py, 2026-12-22): a loop with both soles flat throughout
    const auto Easy = ReadCsv("Content/Animation/Saud/DT_SaudStand.csv");
    All.insert(All.end(), Easy.begin(), Easy.end());
    const SaudPlants::FClip* EasyFeet = SaudPlants::Find("A_Saud_Stand");
    Check(Easy.size() == 1 && Easy[0].at("bLoop") == "true" && EasyFeet && !std::strpbrk(EasyFeet->Foot[0], ".b") && !std::strpbrk(EasyFeet->Foot[1], ".b")
          && EasyFeet->Stride == 0.f, "Saud's relaxed stand keeps both soles flat on the floor");
    for (const auto& R : All)
    {
        const SaudPlants::FClip* P = SaudPlants::Find(R.at("Name").c_str());
        if (!P) { ++Missing; std::printf("  %s: not measured\n", R.at("Name").c_str()); continue; }
        const int N = std::atoi(R.at("Frames").c_str());
        if (P->Frames != N || (int)std::strlen(P->Foot[0]) != N || (int)std::strlen(P->Foot[1]) != N) ++WrongFrames;
    }
    // ...and the Island creatures' (Monkey, Gorilla), which measure_plants.py
    // reads once its FOLDERS has "Island" (the 360 spec): until then they run
    // on the stride meter and foot heights, and that check waits
    const auto Island = ReadCsv("Content/Animation/Island/DT_IslandMotion.csv");
    int IslandMissing = 0, IslandMeasured = 0;
    for (const auto& R : Island)
    {
        const SaudPlants::FClip* P = SaudPlants::Find(R.at("Name").c_str());
        if (!P) { ++IslandMissing; continue; }
        ++IslandMeasured;
        const int N = std::atoi(R.at("Frames").c_str());
        if (P->Frames != N || (int)std::strlen(P->Foot[0]) != N || (int)std::strlen(P->Foot[1]) != N) ++WrongFrames;
    }
    // nothing measured that no manifest names (a clip deleted, the table stale)
    int Stray = 0;
    for (int I = 0; I < SaudPlants::NumClips; ++I)
    {
        bool bNamed = false;
        for (const auto& R : All) bNamed = bNamed || R.at("Name") == SaudPlants::Clips[I].Name;
        for (const auto& R : Island) bNamed = bNamed || R.at("Name") == SaudPlants::Clips[I].Name;
        if (!bNamed) { ++Stray; std::printf("  %s: measured, in no manifest\n", SaudPlants::Clips[I].Name); }
    }
    std::printf("  %d clips in the men's manifests, %d of them motion capture, %d Island (%d measured); %d measured in all\n",
                (int)All.size(), (int)Mocap.size(), (int)Island.size(), IslandMeasured, SaudPlants::NumClips);
    int MeasuredMen = (int)All.size() - Missing;
    Check(!Clips.empty() && !Mocap.empty() && MeasuredMen + IslandMeasured == SaudPlants::NumClips && Stray == 0,
          "every clip measured is in a manifest, and nothing else is in the table");
    Check(Missing == 0 && WrongFrames == 0,
            "every clip in Content/Animation is measured, frame for frame: the men's manifests, motion capture too");
    Check(!Island.empty() && IslandMissing == 0,
            "every clip in Content/Animation is measured: the Island's (DT_IslandMotion.csv) too");
    bool bSorted = true;
    for (int I = 1; I < SaudPlants::NumClips; ++I) bSorted = bSorted && std::strcmp(SaudPlants::Clips[I - 1].Name, SaudPlants::Clips[I].Name) < 0;
    int Found = 0;
    for (int I = 0; I < SaudPlants::NumClips; ++I) Found += SaudPlants::Find(SaudPlants::Clips[I].Name) == &SaudPlants::Clips[I];
    Check(bSorted && Found == SaudPlants::NumClips && !SaudPlants::Find("A_Saud_Moonwalk"), "...and every one is found by its name");

    // ---- every motion-capture gait puts each foot down in its loop: a foot
    // never seen down is never held, and skates (the run's right foot did,
    // measured against the guard's floor rather than its own)
    int GaitsBothDown = 0;
    for (const auto& R : Mocap)
    {
        const SaudPlants::FClip* P = SaudPlants::Find(R.at("Name").c_str());
        if (!P) continue;
        bool bDown[2] = { false, false };
        for (int F = 0; F < 2; ++F) for (const char* C = P->Foot[F]; *C; ++C) bDown[F] = bDown[F] || *C != '.';
        if (bDown[0] && bDown[1]) ++GaitsBothDown;
        else std::printf("  %s: a foot never down\n", P->Name);
    }
    Check(GaitsBothDown == (int)Mocap.size() && !Mocap.empty(), "every motion-capture gait puts each foot down in its loop");

    // ---- what the measurements say, held to what the clips are
    int Guards = 0, BadGuards = 0, Walks = 0, BadWalks = 0, Legs = 0, BadLegs = 0, Punches = 0, BadPunches = 0, SideWalks = 0;
    int GuardRows = 0, StraightRows = 0, TierRows = 0, Straight = 0, TierWalks = 0, BadTierWalks = 0, BadStraightRuns = 0;
    float SideApart = 0.f;
    float ShortestSwing = 1e9f, SlowestWalk = 1e9f, FastestStill = 0.f;
    // the 360 spec: all the loops of one tier share one cycle length per set
    std::map<std::string, int> CycleOf;      // "<set>_Walk" / "<set>_Run" -> frames
    int OffCycle = 0;
    // the men's manifests, and the Island's once measure_plants.py has measured it
    std::vector<std::map<std::string, std::string>> Measured = Clips;
    if (IslandMeasured > 0) Measured.insert(Measured.end(), Island.begin(), Island.end());
    // the cycles, from the manifests themselves (measured or not yet)
    const std::vector<std::map<std::string, std::string>>* Lists[2] = { &Clips, &Island };
    for (const auto* List : Lists)
        for (const auto& R : *List)
        {
            const std::string& Nm = R.at("Name");
            const bool bW = Nm.find("_Walk_") != std::string::npos, bR = Nm.find("_Run_") != std::string::npos;
            if (!bW && !bR) continue;
            const std::string Key = Nm.substr(2, Nm.find('_', 2) - 2) + (bW ? "_Walk" : "_Run");
            const int Fr = std::atoi(R.at("Frames").c_str());
            if (CycleOf.count(Key) && CycleOf[Key] != Fr) { ++OffCycle; std::printf("  %s: %d frames, its tier's others %d\n", Nm.c_str(), Fr, CycleOf[Key]); }
            CycleOf[Key] = Fr;
        }
    for (const auto& R : Measured)
    {
        const std::string& Nm = R.at("Name");
        if (EndsWith(Nm, "_Guard") || EndsWith(Nm, "_Block")) ++GuardRows;
        if (EndsWith(Nm, "_Walk_Fwd") || EndsWith(Nm, "_Walk_Back")) ++StraightRows;
        if (Nm.find("_Walk_") != std::string::npos || Nm.find("_Run_") != std::string::npos) ++TierRows;
    }
    for (const auto& R : Measured)
    {
        const std::string& Name = R.at("Name");
        const SaudPlants::FClip* P = SaudPlants::Find(Name.c_str());
        if (!P) continue;
        const int N = P->Frames;
        const bool bLoop = R.at("bLoop") == "true";
        if (EndsWith(Name, "_Guard") || EndsWith(Name, "_Block"))
        {
            ++Guards;
            if (std::strchr(P->Foot[0], '.') || std::strchr(P->Foot[1], '.')) { ++BadGuards; std::printf("  %s: a foot leaves the floor\n", Name.c_str()); }
        }
        const bool bWalkTier = Name.find("_Walk_") != std::string::npos, bRunTier = Name.find("_Run_") != std::string::npos;
        if (bWalkTier || bRunTier)
        {
            ++TierWalks;
            const bool bAlternates = Runs(P->Foot[0], N, true) == 1 && Runs(P->Foot[1], N, true) == 1
                && [&] { const float Ap = std::fabs(MiddleOfDown(P->Foot[0], N) - MiddleOfDown(P->Foot[1], N)); return std::fmin(Ap, 1.f - Ap) >= 0.30f; }();
            // the walk tier alternates its feet in every way; a run's sideways may bound
            if (bWalkTier && !bAlternates) { ++BadTierWalks; std::printf("  %s: the walk tier's feet do not take turns\n", Name.c_str()); }
            if (bRunTier && (EndsWith(Name, "_Run_Fwd") || EndsWith(Name, "_Run_Back")) && !bAlternates) { ++BadStraightRuns; std::printf("  %s: the run's feet do not take turns\n", Name.c_str()); }
            for (int S = 0; S < 2; ++S) ShortestSwing = std::fmin(ShortestSwing, Longest(P->Foot[S], N, false) / SaudPlants::Fps);
            SlowestWalk = std::fmin(SlowestWalk, P->Stride);
        }
        if (bWalkTier && (EndsWith(Name, "_Walk_Fwd") || EndsWith(Name, "_Walk_Back") || EndsWith(Name, "_Walk_Left") || EndsWith(Name, "_Walk_Right")))
        {
            ++Walks;
            const bool bOnce = Runs(P->Foot[0], N, true) == 1 && Runs(P->Foot[1], N, true) == 1;
            const float Apart = std::fabs(MiddleOfDown(P->Foot[0], N) - MiddleOfDown(P->Foot[1], N));
            const float Half = std::fmin(Apart, 1.f - Apart);
            // the side walks hop: both feet down together, then up together
            // (the clips' own gait, measured and left as it is -- CLAUDE.md)
            const bool bSide = Name.find("_Walk_Left") != std::string::npos || Name.find("_Walk_Right") != std::string::npos;
            if (bSide) { ++SideWalks; SideApart = std::fmax(SideApart, Half); }
            else
            {
                ++Straight;
                if (!bOnce || Half < 0.30f) { ++BadWalks; std::printf("  %s: the feet do not take turns (%.2f of a cycle apart)\n", Name.c_str(), Half); }
            }
        }
        else if (bLoop && !bWalkTier && !bRunTier) FastestStill = std::fmax(FastestStill, P->Stride);
        // a leg strike or a punch by the clip's own Limb column, not the move's
        // name: the Gorilla's Special is a slam of his right fist (2026-10-04)
        const std::string& Limb = R.count("Limb") ? R.at("Limb") : std::string();
        const bool bLeg = Limb.find("leg") != std::string::npos || Limb.find("foot") != std::string::npos;
        const bool bArm = Limb.find("arm") != std::string::npos || Limb.find("hand") != std::string::npos
                          || Limb == "body";             // the glove's slam: thrown off both feet, as a punch is
        const int LegSide = Limb == "foot_l" ? 0 : 1;                     // rear_leg and foot_r: the right
        const int Contact = std::atoi(R.at("ContactFrame").c_str());
        if (bLeg && Contact >= 0 && Contact < N)
        {
            ++Legs;
            if (P->Foot[LegSide][Contact] != '.' || std::strchr(P->Foot[1 - LegSide], '.')) { ++BadLegs; std::printf("  %s: the strike's leg is not up at contact, or the other leaves the floor\n", Name.c_str()); }
        }
        if (bArm && Contact >= 0 && Contact < N)
        {
            ++Punches;
            if (P->Foot[0][Contact] == '.' || P->Foot[1][Contact] == '.') { ++BadPunches; std::printf("  %s: a foot is off the floor as the punch lands\n", Name.c_str()); }
        }
    }
    std::printf("  %d guards and blocks, %d walks, %d leg strikes, %d punches; shortest walk swing %.2f s, slowest walk %.0f cm/s\n",
                Guards, Walks, Legs, Punches, ShortestSwing, SlowestWalk);
    Check(Guards == GuardRows && Guards > 0 && BadGuards == 0, "every guard and block stands on both feet, every frame");
    std::printf("  %d walks (%d sideways, their feet at most %.2f of a cycle apart), %d walk and run loops in all\n", Walks, SideWalks, SideApart, TierWalks);
    Check(Straight == StraightRows && Straight > 0 && BadWalks == 0, "every walk forward and back puts each foot down once a cycle, the two in turn");
    (void)TierRows;
    Check(!CycleOf.empty() && OffCycle == 0, "every walk-tier loop of a set shares one cycle length, and every run-tier loop one (the 360 spec)");
    Check(BadStraightRuns == 0, "every run forward and back puts each foot down once a cycle, the two in turn");
    Check(BadTierWalks == 0, "every walk-tier clip, sideways and diagonal too, alternates its feet: the old side walks' hop is gone");
    {
        // a tier's loops are all baked at the man's one speed, so one read well under the rest has a foot
        // marked down while it was still coming in, and the game holds that foot short of where the clip
        // puts it: AL-SAQR's run forward and back, read 6 % under his run sideways (2026-12-23)
        std::map<std::string, std::pair<float, float>> Pace;     // a set's tier: its slowest and its fastest loop
        int Loops = 0; float Apart = 0.f; std::string Worst;
        for (const auto& R : Measured)
        {
            const std::string& Name = R.at("Name");
            const SaudPlants::FClip* P = SaudPlants::Find(Name.c_str());
            size_t At = Name.find("_Walk_");
            if (At == std::string::npos) At = Name.find("_Run_");
            if (!P || At == std::string::npos || Name.find("_Mocap_") != std::string::npos) continue;
            ++Loops;
            const std::string Tier = Name.substr(0, Name.find('_', At + 1));
            if (!Pace.count(Tier)) Pace[Tier] = { P->Stride, P->Stride };
            Pace[Tier].first = std::fmin(Pace[Tier].first, P->Stride); Pace[Tier].second = std::fmax(Pace[Tier].second, P->Stride);
        }
        for (const auto& T : Pace)
            if (T.second.second / std::fmax(1.f, T.second.first) - 1.f > Apart) { Apart = T.second.second / std::fmax(1.f, T.second.first) - 1.f; Worst = T.first; }
        std::printf("  %d walks and runs in %d tiers: a tier's own loops are %.2f %% apart in speed at the most (%s)\n", Loops, static_cast<int>(Pace.size()), 100.f * Apart, Worst.c_str());
        Check(Loops > 0 && Loops == TierWalks && Apart < 0.05f, "whichever way a man walks or runs, his planted feet go one speed");
    }
    Check(Legs >= 12 && BadLegs == 0, "every kick and knee has its leg up as it lands, on the other foot");
    Check(Punches >= 12 && BadPunches == 0, "every punch lands with both feet on the floor");

    // ---- the numbers the hold runs on, against the measured clips
    // the hand-back and the shuffle, per clip and per set, as each fighter plays them
    {
        int Late = 0, Clips_ = 0, MenChanged = 0;
        for (const auto& R : Measured)
        {
            const std::string& Name = R.at("Name");
            if (Name.find("_Walk_") == std::string::npos && Name.find("_Run_") == std::string::npos) continue;
            const SaudPlants::FClip* P = SaudPlants::Find(Name.c_str());
            if (!P) continue;
            ++Clips_;
            if (ReleaseFor(P) > ClipSwingSeconds(*P) / 3.f + 1e-6f) { ++Late; std::printf("  %s: handed back over %.3f s, its swing %.3f\n", Name.c_str(), ReleaseFor(P), ClipSwingSeconds(*P)); }
            if (ClipSwingSeconds(*P) >= 3.f * ReleaseSeconds && ReleaseFor(P) != ReleaseSeconds) ++MenChanged;
        }
        std::printf("  shortest walk or run swing %.2f s; the hand-back %.3f s on it, %.2f s on a clip that swings in 0.24 s or more\n",
                    ShortestSwing, ShortestSwing / 3.f, ReleaseSeconds);
        Check(Clips_ > 0 && Late == 0 && MenChanged == 0 && ReleaseFor(nullptr) == ReleaseSeconds && Near(ReleaseSeconds, 0.08f, 1e-6f),
              "a foot is handed back inside the first third of the shortest walk swing: of each clip's own, 0.08 s where that allows");
        int Slow = 0, Sets = 0;
        for (const char* Set : { "Saud", "Street", "Thug", "Brawler", "Boss", "Saqr", "Zayos", "Monkey", "Gorilla" })
        {
            const float Sw = SetSwingSeconds(Set), St = ShuffleFor(Set);
            std::printf("  %s: quickest swing %.3f s, shuffle step %.3f s\n", Set, Sw, St);
            ++Sets;
            if (!(Sw < 1e8f) || St >= Sw) ++Slow;
        }
        // AL-WAHSH's walk is short steps (2026-12-22): his swing is too quick for a standard
        // step, so his shuffle is his own share of it, as the rule above says, not 0.14 s.
        const bool MenKept = Near(ShuffleFor("Saud"), 0.14f, 1e-6f) && Near(ShuffleFor("Street"), 0.14f, 1e-6f) && Near(ShuffleFor("Boss"), ShuffleShareOfSwing * SetSwingSeconds("Boss"), 1e-6f)
                          && Near(ShuffleFor("Zayos"), 0.14f, 1e-6f) && Near(SetSwingSeconds("Thug"), SetSwingSeconds("Street"), 1e-6f);
        Check(Sets == 9 && Slow == 0 && MenKept && Near(StepSeconds, 0.14f, 1e-6f),
              "a shuffle step is quicker than any walk's own swing: his own set's, 0.14 s where that allows (a street row's are Street's)");
    }
    Check(FastestStill < StrideMinSpeed && StrideMinSpeed <= SlowestWalk, "every walk strides faster than StrideMinSpeed, and nothing else that loops does");
    {
        // each man's own move speed runs his run tier's forward clip -- or what
        // stands in for it (Run_Fwd, else Walk_Fwd: SaudFeel::FallbackChain) --
        // inside the rate band; his own set if it has it, else the street
        // men's; and (once the clips are rebuilt) WalkShare of it walks his
        // walk tier's Walk_Fwd inside the band too. The Island creatures by
        // DT_IslandFighters, never borrowing, once they are measured.
        auto Stand = [](const std::string& Set, bool bBorrow, const char* Name) -> const SaudPlants::FClip*
        {
            const SaudPlants::FClip* P = SaudPlants::Find(("A_" + Set + "_" + Name).c_str());
            return P || !bBorrow ? P : SaudPlants::Find((std::string("A_Street_") + Name).c_str());
        };
        int Rows = 0, Men = 0, Outside = 0, WalkOutside = 0;
        for (const char* Table : { "Content/Data/DT_Fighters.csv", "Content/Data/DT_IslandFighters.csv" })
        {
            const bool bIsland = std::strstr(Table, "Island") != nullptr;
            for (const auto& R : ReadCsv(Table))
            {
                const std::string& Name = R.at("Name");
                const SaudPlants::FClip* Run = Stand(Name, !bIsland, "Run_Fwd");
                const SaudPlants::FClip* Walk = Stand(Name, !bIsland, "Walk_Fwd");
                if (!Run) Run = Walk;
                if (!bIsland) ++Rows;
                if (!Run) { if (!bIsland) ++Outside; continue; }
                ++Men;
                const float Speed = (float)std::atof(R.at("MoveSpeed").c_str());
                const float Rate = Speed / Run->Stride;
                if (Rate < StrideRateMin || Rate > StrideRateMax) { ++Outside; std::printf("  %s: %.0f cm/s is %.2f of his run\n", Name.c_str(), Speed, Rate); }
                const float WalkRate = 0.45f * Speed / (Walk ? Walk->Stride : 1.f);
                if (!Walk || WalkRate < StrideRateMin || WalkRate > StrideRateMax) ++WalkOutside;
            }
        }
        std::printf("  %d fighters' rows, %d with measured clips\n", Rows, Men);
        Check(Rows > 0 && Men >= Rows && Outside == 0, "every fighter's move speed walks his own clip inside the rate band: his run tier's Run_Fwd, or what stands in for it");
        Check(WalkOutside == 0, "every fighter's walk tier (0.45 of his speed) walks his Walk_Fwd inside the rate band");
    }

    // ---- the frame for a time: a loop wraps, a one-shot holds its ends
    const SaudPlants::FClip* Walk = SaudPlants::Find("A_Saud_Walk_Fwd");
    const SaudPlants::FClip* Kick = SaudPlants::Find("A_Saud_Kick");
    if (!Walk || !Kick) { Check(false, "A_Saud_Walk_Fwd and A_Saud_Kick are measured"); return; }
    // read off the measured frames themselves (the clips are rebuilt: no frame numbers here)
    auto FirstOf = [](const SaudPlants::FClip& C, int Foot, bool bDown) { for (int F = 0; F < C.Frames; ++F) if ((C.Foot[Foot][F] != '.') == bDown) return F; return -1; };
    const int WD = FirstOf(*Walk, 0, true), WU = FirstOf(*Walk, 0, false), WR = FirstOf(*Walk, 1, true);
    const float Fps = SaudPlants::Fps;
    Check(WD >= 0 && WU >= 0 && WR >= 0 && ClipFootDown(*Walk, 0, WD / Fps, true) && !ClipFootDown(*Walk, 0, WU / Fps, true) && ClipFootDown(*Walk, 1, WR / Fps, true),
          "a clip's foot is down or up as its measured frame says");
    Check(ClipFootDown(*Walk, 0, (Walk->Frames + WD) / Fps, true) && !ClipFootDown(*Walk, 0, (Walk->Frames + WU) / Fps, true),
          "a loop's frames wrap round");
    const int KU = FirstOf(*Kick, 1, false);
    Check(KU >= 0 && ClipFootDown(*Kick, 1, 99.f, false) == (Kick->Foot[1][Kick->Frames - 1] != '.') && !ClipFootDown(*Kick, 1, KU / Fps, false)
          && ClipFootDown(*Kick, 1, -1.f, false) == (Kick->Foot[1][0] != '.') && Kick->Foot[1][0] != '.',
          "a one-shot holds its first and last frames");

    // ---- the mix: the playing clips' plants by their weights
    {
        const SaudPlants::FClip* Plants[3] = { Walk, SaudPlants::Find("A_Saud_Guard"), nullptr };   // clip 2 is not measured
        FCrossfade X;
        X.Num = 2;
        int Up = -1;                           // a frame of the walk's with its left foot up and its right down
        for (int F = 0; F < Walk->Frames && Up < 0; ++F) if (Walk->Foot[0][F] == '.' && Walk->Foot[1][F] != '.') Up = F;
        Check(Up >= 0, "the walk has a frame with its left foot up and its right down");
        X.Layers[0].Clip = 0; X.Layers[0].Time = (Up < 0 ? 0 : Up) / SaudPlants::Fps; X.Layers[0].bLoop = true; X.Layers[0].Weight = 0.7f;   // the walk: left up
        X.Layers[1].Clip = 1; X.Layers[1].Time = 0.f; X.Layers[1].bLoop = true; X.Layers[1].Weight = 0.3f;           // the guard: both down
        float D[2];
        MixDown(X, Plants, 3, D);
        Check(Near(D[0], 0.3f) && Near(D[1], 1.f), "a crossfade has each foot down by its clips' weights");
        X.Layers[1].Clip = 2;                                     // an unmeasured clip under the walk
        MixDown(X, Plants, 3, D);
        Check(Near(D[0], 0.f) && Near(D[1], 1.f), "...the measured part of the mix decides when most of it is measured");
        X.Layers[0].Weight = 0.3f; X.Layers[1].Weight = 0.7f;
        MixDown(X, Plants, 3, D);
        Check(D[0] == -1.f && D[1] == -1.f, "...and the heights decide when most of it is not");
    }

    // ---- the hold, from the measured plants rather than the heights
    {
        Man M;
        M.In.Down[0] = M.In.Down[1] = 1.f;
        M.Run(0.3f);
        M.In.Foot[0].Ball.Z += 3.f;          // the clip has the ball 3 cm up -- but measured down (a slope, a retarget)
        M.Run(0.1f);
        Check(M.St.Hold[0].bHeld, "a ball the clip says is down stays held, though it sits 3 cm over the other");
        M.In.Foot[0].Ball.Z -= 3.f;          // flat again -- but the clip has lifted it
        M.In.Down[0] = 0.f;
        M.Run(1.f / 60.f);
        Check(!M.St.Hold[0].bHeld, "a ball the clip says is up is let go, though it still touches the floor");
        M.In.Down[0] = 0.5f;                 // half a crossfade: stays up
        M.Run(0.1f);
        const bool bStaysUp = !M.St.Hold[0].bHeld;
        M.In.Down[0] = 1.f; M.Run(0.1f);
        M.In.Down[0] = 0.5f; M.Run(0.1f);    // half a crossfade the other way: stays down
        Check(bStaysUp && M.St.Hold[0].bHeld, "half way through a crossfade a foot keeps what it was: it changes its mind once");
    }

    // ---- the walk's pace and whether it holds, from the measured stride
    Check(Near(StrideRateMeasured(504.f, 336.4f, 1.f), 504.f / 336.4f, 1e-3f) && Near(StrideRateMeasured(336.4f, 336.4f, 1.f), 1.f, 1e-4f),
          "a walk is played at the man's pace from its first frame, by its measured stride");
    Check(Near(StrideRateMeasured(672.8f, 336.4f, 2.f), 1.f, 1e-4f), "...the stride grown with the man drawn twice the size");
    Check(StrideRateMeasured(300.f, 0.f, 1.f) == 1.f, "...and a clip that does not walk keeps its clock");
    // a guard edging along: held (and so shuffled) at 60 cm/s or under, glides faster
    Check(HoldsFeetMeasured(false, false, 0.f, true, 55.f) && !HoldsFeetMeasured(false, false, 0.f, true, 130.f)
              && !HoldsFeetMeasured(false, false, 0.f, false, 55.f),
          "a block edged along at a guard's pace holds its feet; walked faster it glides; nothing else does");
    // whose guard is up (GuardUp, 2026-11-10): the blocking flag on a man standing or
    // walking -- the only way the game raises a guard; until today the feet asked for
    // a Block state nothing sets, and no guard in the game ever shuffled
    Check(GuardUp(true, true, false, 0.f) && GuardUp(false, false, true, 0.f),
          "a guard is up on the blocking flag while he stands or walks, or in a Block state");
    Check(!GuardUp(false, true, false, 0.f) && !GuardUp(true, false, false, 0.f) && !GuardUp(true, true, false, 0.3f),
          "no guard without the flag, none on a man reeling, down or dashing with the flag still set, none while he gets up");
    {
        // the Block clip walked at 50 cm/s: held, the feet shuffle after it, and a
        // held ball never slides while it is held -- asked as the engine asks it,
        // a walking man with the flag set and no Block state
        Man M; M.In.bHold = HoldsFeetMeasured(false, false, 0.f, GuardUp(true, true, false, 0.f), 50.f);
        int Steps = 0; float Slide = 0.f;
        FVector Was[2] = {M.St.Hold[0].Anchor, M.St.Hold[1].Anchor};
        bool WasHeld[2] = {false, false};
        for (int I = 1; I <= 120; ++I)
        {
            M.In.Mesh = At(FVector(50.f * I / 60.f, 0.f, 0.f), 0.f);
            M.Step(1.f / 60.f);
            for (int S = 0; S < 2; ++S)
            {
                if (M.St.Hold[S].bStep && M.St.Hold[S].Progress < 1.f) ++Steps;
                const bool Still = M.St.Hold[S].bHeld && !M.St.Hold[S].bStep;
                if (Still && WasHeld[S]) Slide = std::fmax(Slide, Flat(M.St.Hold[S].Anchor - Was[S]));
                Was[S] = M.St.Hold[S].Anchor; WasHeld[S] = Still;
            }
        }
        std::printf("  a block edged along at 50 cm/s: %d frames of stepping in 2 s, a held ball slid %.4f cm\n", Steps, Slide);
        Check(Steps > 0 && (M.St.Hold[0].bHeld || M.St.Hold[1].bHeld) && Slide < 1e-3f,
              "a block edged along at 50 cm/s shuffles its feet after it, and a held foot does not slide");
    }
    Check(HoldsFeetMeasured(false, false, Walk->Stride) && !HoldsFeetMeasured(false, false, 0.f)
          && HoldsFeetMeasured(true, false, 0.f) && HoldsFeetMeasured(false, true, 0.f),
          "a walk holds its feet as the man moves; a block walked glides; a swing or a stand holds");

    // ---- a guard shoved by a blow keeps its feet and steps after him (2026-11-10; until
    // this day "a block does not step": the feet slid the whole way with the body)
    {
        FShove Sh;
        Check(!Sh.Step(true, false, 1.f / 60.f) && Sh.Step(true, true, 1.f / 60.f) && Sh.Step(true, false, 1.f / 60.f),
              "a guard is shoved from the frame a blow launches him, and for a moment after");
        float Held60 = 0.f, Held30 = 0.f, Held120 = 0.f;
        { FShove A; A.Step(true, true, 1.f / 60.f); while (A.Step(true, false, 1.f / 60.f)) Held60 += 1.f / 60.f; }
        { FShove A; A.Step(true, true, 1.f / 30.f); while (A.Step(true, false, 1.f / 30.f)) Held30 += 1.f / 30.f; }
        { FShove A; A.Step(true, true, 1.f / 120.f); while (A.Step(true, false, 1.f / 120.f)) Held120 += 1.f / 120.f; }
        Check(Near(Held60, ShoveSeconds, 1.f / 60.f) && Near(Held30, ShoveSeconds, 1.f / 30.f) && Near(Held120, ShoveSeconds, 1.f / 120.f),
              "the shove lasts ShoveSeconds after the push, whatever the frame rate");
        FShove Dropped; Dropped.Step(true, true, 1.f / 60.f);
        FShove Frozen; Frozen.Step(true, true, 1.f / 60.f);
        Check(!Dropped.Step(false, false, 1.f / 60.f) && !Dropped.Step(true, false, 1.f / 60.f) && !FShove().Step(false, true, 1.f / 60.f)
                  && Frozen.Step(true, false, 0.f) && Frozen.Left == ShoveSeconds,
              "no shove without a guard, none left once the guard drops, and a frame of no time takes nothing off it");
        Check(HoldsFeetMeasured(false, false, 0.f, true, 194.f, 1.f, true) && !HoldsFeetMeasured(false, false, 0.f, true, 194.f, 1.f, false)
                  && !HoldsFeetMeasured(false, false, 0.f, false, 194.f, 1.f, true),
              "a shoved guard holds its feet at any pace; a guard walked that fast glides; only a guard is shoved");
        // a guard already WALKED faster than its shuffle when the blow comes is not shoved (2026-11-11,
        // the second reading: the shove planted a walking guard's feet and dropped them 15 to 30 cm behind)
        {
            const float Dt = 1.f / 60.f;
            FShove W; W.Step(true, false, Dt, 130.f, 1.f);
            const bool bGlides = !W.Step(true, true, Dt, 194.f, 1.f) && !W.Step(true, true, Dt, 194.f, 1.f) && !W.Step(true, false, Dt, 180.f, 1.f);
            FShove E; E.Step(true, false, Dt, 55.f, 1.f);
            Check(bGlides && E.Step(true, true, Dt, 194.f, 1.f), "a guard walked faster than its shuffle when the blow lands is not shoved; one edging along inside it is");
            FShove Two; Two.Step(true, false, Dt, 0.f, 1.f); Two.Step(true, true, Dt, 194.f, 1.f); Two.Step(true, false, Dt, 150.f, 1.f);
            Check(Two.Step(true, true, Dt, 310.f, 1.f) && Two.Left == ShoveSeconds, "a second blow inside the shove arms it again: the push's own speed is not a walk");
            FShove J; J.Step(true, false, Dt, 130.f, 1.f);
            Check(!J.Step(true, true, Dt, 50.f, 1.f) && !J.Step(true, true, Dt, 50.f, 1.f), "a walked guard is not shoved on a later frame of a push slower than its pace either");
            FShove Small, Big; Small.Step(true, false, Dt, 80.f, 1.f); Big.Step(true, false, Dt, 80.f, 1.48f);
            Check(!Small.Step(true, true, Dt, 194.f, 1.f) && Big.Step(true, true, Dt, 194.f, 1.48f), "the pace a guard is walked at grows with the man");
            FShove Stop; Stop.Step(true, false, Dt, 130.f, 1.f); Stop.Step(true, false, Dt, 0.f, 1.f);
            Check(Stop.Step(true, true, Dt, 194.f, 1.f), "a guard that has stopped walking is shoved by the next blow");
            // ...but a walked guard's walk coming back from the blow is not a stop (2026-11-11, those fixes
            // attacked): the launch replaces his walk, and for a few frames after he lands he is under his
            // pace -- stopped and turned round, walking into it. A second man's blow landing there shoved a
            // man who walks on. Here a kick's three frames in the air, then the ground at 60, 2 and 40 cm/s.
            FShove Turn; Turn.Step(true, false, Dt, 130.f, 1.f);
            for (int I = 0; I < 3; ++I) Turn.Step(true, true, Dt, 194.f, 1.f);
            Turn.Step(true, false, Dt, 60.f, 1.f); Turn.Step(true, false, Dt, 2.f, 1.f); Turn.Step(true, false, Dt, 40.f, 1.f);
            Check(!Turn.Step(true, true, Dt, 50.f, 1.f) && !Turn.Step(true, true, Dt, 50.f, 1.f),
                  "a walked guard whose walk is coming back from a blow is not read as stopped: a second man's blow as he turns round does not shove him");
            // ...for WalkBackSeconds of ground and no longer: one who did stop there is shoved by the next blow
            FShove Stood; Stood.Step(true, false, Dt, 130.f, 1.f);
            for (int I = 0; I < 3; ++I) Stood.Step(true, true, Dt, 194.f, 1.f);
            bool bStillWalked = true;
            for (float T = Dt; T < WalkBackSeconds - 1e-4f; T += Dt) { Stood.Step(true, false, Dt, 0.f, 1.f); if (!Stood.bWalked) bStillWalked = false; }
            Stood.Step(true, false, Dt, 0.f, 1.f); Stood.Step(true, false, Dt, 0.f, 1.f);
            Check(bStillWalked && !Stood.bWalked && Stood.Step(true, true, Dt, 194.f, 1.f),
                  "...for WalkBackSeconds on the ground and no longer: a guard who has stood since is shoved by the next blow");
            // (only a second man can land a blow that soon: one man's next is behind his last by its live
            // frames, its recovery and the next one's startup -- 0.26 s, a jab after a jab -- so a guard who
            // stopped at one man's blow is shoved by his next: the longest launch, this, and a slow frame)
            float LeastTail = 1e9f, LeastStartup = 1e9f;
            for (const auto& R : ReadCsv("Content/Data/DT_Attacks.csv"))
            {
                if (!R.count("Startup") || !R.count("Active") || !R.count("Recovery")) continue;
                LeastTail = std::fmin(LeastTail, (float)std::atof(R.at("Active").c_str()) + (float)std::atof(R.at("Recovery").c_str()));
                LeastStartup = std::fmin(LeastStartup, (float)std::atof(R.at("Startup").c_str()));
            }
            Check(Near(LeastTail + LeastStartup, 0.26f) && AirGrace + WalkBackSeconds + 1.f / 30.f < LeastTail + LeastStartup,
                  "...and it is over before one man's next blow can land, the quickest the attack table has");
        }

        // the numbers the push below is made of are the game's own, read where the game keeps them
        {
            float Heaviest = 0.f, Share = 0.f, Brake = 0.f, Friction = 0.f, JabKb = 0.f, KickKb = 0.f;
            const std::string Rows = Slurp("Content/Data/DT_Attacks.csv");
            size_t At0 = Rows.find('\n');
            while (At0 != std::string::npos && At0 + 1 < Rows.size())
            {
                const size_t End = Rows.find('\n', At0 + 1);
                const std::string Row = Rows.substr(At0 + 1, End == std::string::npos ? std::string::npos : End - At0 - 1);
                size_t C = 0; for (int F = 0; F < 8 && C != std::string::npos; ++F) C = Row.find(',', C + (F ? 1 : 0));
                float Kb = 0.f;
                if (C != std::string::npos && std::sscanf(Row.c_str() + C + 1, "%f", &Kb) == 1)
                {
                    Heaviest = std::fmax(Heaviest, Kb);
                    if (Row.rfind("Jab,", 0) == 0) JabKb = Kb;
                    if (Row.rfind("Kick,", 0) == 0) KickKb = Kb;
                }
                At0 = End;
            }
            const std::string Types = Slurp("Source/SaudFighter/Combat/SaudTypes.h"), Base = Slurp("Source/SaudFighter/Combat/FighterBase.cpp");
            auto After = [](const std::string& Src, const char* Key, float& Out)
            {
                const size_t A = Src.find(Key);
                return A != std::string::npos && std::sscanf(Src.c_str() + A + std::strlen(Key), " = %f", &Out) == 1;
            };
            const bool bRead = After(Types, "constexpr float BlockPushShare", Share) && After(Base, "BrakingDecelerationWalking", Brake)
                               && After(Base, "GroundFriction", Friction);
            Check(bRead && Near(Share, 0.30f) && Near(Brake, 4000.f) && Near(Friction, 12.f) && Near(JabKb, 168.f) && Near(KickKb, 648.f) && Near(Heaviest, 1032.f),
                  "the push tested here is the game's: the attack table's knockbacks, the block's share of them, the character's braking");
            // how long the heaviest blocked blow takes to brake back under a guard's shuffling pace (the smallest man's)
            float V = Heaviest * Share, T = 0.f;
            while (V > BlockShuffleMax * 0.95f && T < 5.f) { V -= (2.f * Friction * V + Brake) * 0.001f; T += 0.001f; }
            std::printf("  (the heaviest blocked blow, %.0f cm/s, is back under a guard's pace %.3f s after it lands; the shove lasts %.2f)\n",
                        Heaviest * Share, T, ShoveSeconds);
            Check(ShoveSeconds >= T + 2.f / 30.f && ShoveSeconds <= 0.25f,
                  "the shove outlasts the heaviest blocked blow's braking by two slow frames, and is over inside a quarter second");
        }

        // the world's gravity is the project's own, read where the game keeps it: the launch's fall is made of it
        float Gravity = 0.f;
        {
            const std::string Ini = Slurp("Config/DefaultEngine.ini");
            const size_t A = Ini.find("DefaultGravityZ=");
            const bool bRead = A != std::string::npos && std::sscanf(Ini.c_str() + A + 16, "%f", &Gravity) == 1;
            Check(bRead && Near(Gravity, -1400.f), "the fall tested here is the game's: the project's own gravity, 1400 (the engine's default is 980)");
            if (!bRead) Gravity = -1400.f;
        }

        // a blocked blow's push as the game makes it: a third of the row's knockback (DT_Attacks:
        // Jab 168, Kick 648, Special 1032), launched with no lift. Nothing brakes it until the
        // capsule has dropped the gap it keeps over its floor (CharacterMovement holds it 1.9 to
        // 2.4 cm up) under the world's gravity -- PhysFalling moves by the midpoint and lands part
        // of the way through a tick; pushed back down a slope the ground falls away, and the fall
        // is longer -- then the character's braking (ground friction 12 x 2 a second and 4000
        // cm/s2). The capsule is a model of the engine, read, not run. (Until 2026-11-11 the air
        // was a typed 0.064 s, the fall at the engine's 980, with the feet wanted throughout; the
        // feet's ground is asked now as UpdateFeet asks it: the guard, the shove, AirIsGround.)
        struct FBlown
        {
            float G = 1400.f, Gap = 2.15f, Grade = 0.f;     // Grade: the ground's fall for each cm he is pushed back
            bool bFalling = false;
            float Sink = 0.f, Clear = 0.f, AirTime = 0.f;
            float Push = 0.f;                                 // what is left of the blow's speed, straight back
            float Landed = 0.f;                               // the seconds of the last tick spent on the ground
            // (a launch that finds him in the air already replaces his speed and leaves his fall as it is)
            void Launch(float Speed) { Push = Speed; if (!bFalling) { bFalling = true; Sink = 0.f; Clear = Gap; } }
            /** One tick: how far it carries him back. */
            float Tick(float Dt)
            {
                Landed = Dt;
                if (bFalling)
                {
                    const float Closed = (Sink + 0.5f * G * Dt) * Dt - Grade * Push * Dt;     // of the gap, this tick
                    if (Closed >= Clear) { Landed = Dt * (1.f - Clear / Closed); bFalling = false; Sink = 0.f; }
                    else { Landed = 0.f; Clear -= Closed; Sink += G * Dt; }
                }
                float Back = Push * (Dt - Landed);
                Push = std::fmax(0.f, Push - (24.f * Push + 4000.f) * Landed);
                Back += Push * Landed;
                AirTime = bFalling ? AirTime + Dt : 0.f;
                return Back;
            }
        };
        struct FPush { int Steps = 0; float Slide = 0.f; float Pushed = 0.f; float LastLanded = 0.f; float Short = 0.f; int Off = 0; float Share = 1.f; };
        auto Push = [&](float Knockback, float Hz, float K, bool bShoveRule, float Gap = 2.15f, float SlopeDeg = 0.f) -> FPush
        {
            FPush O;
            Man M; if (K != 1.f) Grow(M, K);
            const float Grade = std::tan(SlopeDeg * Pi / 180.f);
            M.Height = [=](float Xw, float) { return Grade * Xw; };
            M.Normal = [=](float, float) { return FVector(-Grade, 0.f, 1.f).GetSafeNormal(); };
            M.In.bSettle = true; M.Run(0.5f, Hz);
            FShove S;
            FBlown C; C.G = -Gravity; C.Gap = Gap; C.Grade = Grade;
            const float Dt = 1.f / Hz;
            float X = 0.f, T = 0.f;
            FVector Was[2] = { M.St.Hold[0].Anchor, M.St.Hold[1].Anchor };
            bool WasStill[2] = { false, false }, WasStep[2] = { false, false };
            C.Launch(Knockback * 0.30f);
            while (T < 1.2f)
            {
                T += Dt;
                X -= C.Tick(Dt);                                                 // pushed straight back
                const float V = C.Push;
                const bool bStanding = V < 40.f;                                  // SaudFeel::WalkThreshold
                const bool bShoved = bShoveRule && S.Step(true, C.bFalling && C.AirTime <= AirGrace, Dt, V, K);
                M.In.bWanted = !C.bFalling || AirIsGround(C.AirTime, C.Sink, C.G, bShoved);
                if (!M.In.bWanted) ++O.Off;
                M.In.bHold = HoldsFeetMeasured(false, bStanding, 0.f, true, V, K, bShoved);
                M.In.bSettle = bStanding;
                M.In.Velocity = FVector(-V, 0.f, 0.f);
                M.In.Mesh = At(FVector(X, 0.f, Grade * X), 0.f);
                M.Step(Dt);
                O.Share = std::fmin(O.Share, M.Plan.Alpha);
                for (int F = 0; F < 2; ++F)
                {
                    const bool bStep = M.St.Hold[F].bStep && M.St.Hold[F].Progress < 1.f;
                    const bool bStill = M.St.Hold[F].bHeld && !bStep;
                    if (bStep && !WasStep[F]) ++O.Steps;
                    if (!bStep && WasStep[F]) O.LastLanded = T;
                    // how far a ball on the floor is carried along it: held, its anchor; let go, the body's own move
                    if (bStill && WasStill[F]) O.Slide = std::fmax(O.Slide, Flat(M.St.Hold[F].Anchor - Was[F]));
                    if (!M.St.Hold[F].bHeld && !bStep) O.Slide += V * Dt * 0.5f;      // a foot gliding with the body (each of two feet half)
                    Was[F] = M.St.Hold[F].Anchor; WasStill[F] = bStill; WasStep[F] = bStep;
                    // the leg never short of its foot
                    const float Reach = (float)FVector::Dist(M.In.Foot[F].Hip + M.Plan.Pelvis, M.Pose[F].Ankle);
                    O.Short = std::fmax(O.Short, Reach - M.In.Foot[F].LegLength);
                }
            }
            O.Pushed = -X;
            return O;
        };
        const FPush Kick = Push(648.f, 60.f, 1.f, true), KickOld = Push(648.f, 60.f, 1.f, false), Jab = Push(168.f, 60.f, 1.f, true);
        std::printf("  a guard shoved by a blocked kick: pushed %.1f cm, his feet slide %.2f cm and take %d steps, the last landed %.2f s after the blow (as it was: %.1f cm slid, %d steps)\n",
                    Kick.Pushed, Kick.Slide, Kick.Steps, Kick.LastLanded, KickOld.Slide, KickOld.Steps);
        Check(Kick.Slide < 0.5f && Kick.Steps >= 2 && Kick.LastLanded < 0.8f && KickOld.Slide > 0.8f * KickOld.Pushed && KickOld.Steps == 0,
              "a guard shoved by a blocked kick keeps his feet on the floor and steps after him, both feet inside 0.8 s");
        Check(Kick.Short < 0.5f, "...and the leg is never short of its foot");
        bool bAll = true; int Least = 99;
        for (float Hz : { 30.f, 60.f, 120.f })
            for (float K : { 0.95f, 1.f, 1.48f })
                for (float Kb : { 648.f, 1032.f })
                {
                    const FPush P = Push(Kb, Hz, K, true);
                    Least = std::min(Least, P.Steps);
                    if (P.Slide > 0.5f || P.Steps < 2 || P.LastLanded > 0.9f) bAll = false;
                }
        Check(bAll, "...at 30, 60 and 120 Hz, for a man 0.95 to 1.48 of Saud's size, a kick's push and the finisher's");
        std::printf("  (a jab's push, %.1f cm: %.2f cm of slide, %d steps)\n", Jab.Pushed, Jab.Slide, Jab.Steps);
        Check(Jab.Slide < 0.5f, "a jab's push, under a step's worth, is held too");

        // ---- the push's own fall never takes the ground from the feet (2026-11-11, the second reading:
        // the engine side's gate was a sink under a typed 50 cm/s, which a launch passes before it lands --
        // both holds were dropped for one to three frames of every push from 45 Hz up, and for most of
        // one down a slope)
        {
            const float G = -Gravity;
            // the fall alone: every frame of it is still the ground, shoved or not, whatever gap the capsule kept
            bool bGround = true; int Typed = 0; float Hardest = 0.f;
            for (float Gv : { G, 980.f })
                for (float Hz : { 30.f, 45.f, 60.f, 72.f, 90.f, 120.f, 144.f, 240.f, 1000.f })
                    for (float Gap : { 1.9f, 2.15f, 2.4f })
                    {
                        FBlown C; C.G = Gv; C.Gap = Gap; C.Launch(194.4f);
                        for (int I = 0; I < 2000; ++I)
                        {
                            C.Tick(1.f / Hz);
                            if (!C.bFalling) break;
                            if (!AirIsGround(C.AirTime, C.Sink, -Gv, false)) bGround = false;
                            if (Gv == G) Hardest = std::fmax(Hardest, C.Sink);
                            if (Gv == G && Hz == 60.f && Gap == 2.15f && C.Sink >= 50.f) ++Typed;
                        }
                    }
            std::printf("  a launch with no lift falls its floor gap sinking %.0f cm/s at the most; the feet's limit is %.0f (it was a typed 50: %d frame of a push at 60 Hz with no ground)\n",
                        Hardest, AirSinkMax(Gravity), Typed);
            Check(bGround && Typed > 0, "a launch with no lift is the ground on every frame of its fall, shoved or not, at 30 to 1000 Hz, the project's gravity and the engine's");
            Check(AirSinkMax(-G) == AirSinkMax(G) && AirSinkMax(G) >= 1.1f * std::sqrt(2.f * G * 2.4f) && AirSinkMax(2000.f) > std::sqrt(2.f * 2000.f * 2.4f)
                      && AirSinkMax(980.f) < AirSinkMax(G),
                  "the sink a launch may have is the fall of the widest floor gap under the world's own gravity, and a tenth again");
            // a ledge: nothing under him. With no guard he has lost the ground before he has dropped 3.5 cm
            float Kept = 0.f, Drop = 0.f;
            for (float Hz : { 30.f, 45.f, 60.f, 90.f, 120.f, 144.f })
                for (int I = 1; I < 200; ++I)
                {
                    const float T = I / Hz;
                    if (!AirIsGround(T, G * T, Gravity, false)) break;
                    Kept = std::fmax(Kept, T); Drop = std::fmax(Drop, 0.5f * G * T * T);
                }
            std::printf("  a man with no guard who walks off a ledge keeps the ground for %.3f s and %.1f cm of drop at the most\n", Kept, Drop);
            Check(Kept < 0.07f && Drop < 3.5f, "a man who walks off a ledge has lost the ground inside 0.07 s, before he has dropped 3.5 cm");
            Check(AirIsGround(AirGrace, 500.f, Gravity, true) && !AirIsGround(AirGrace + 0.01f, 10.f, Gravity, true)
                      && AirIsGround(0.05f, -400.f, Gravity, false) && !AirIsGround(AirGrace + 0.01f, -400.f, Gravity, false),
                  "a shoved guard keeps the ground through the grace however fast the slope lets him sink, and no longer; a jump has it for the grace, as it had");

            // the feet through the push: wanted on every frame, on the flat and pushed back down 5 degrees
            bool bFlat = true, bSlope = true; int FlatOff = 0, SlopeOff = 0; float FlatSlide = 0.f, SlopeSlide = 0.f;
            for (float Hz : { 30.f, 45.f, 60.f, 90.f, 120.f, 144.f })
                for (float Kb : { 168.f, 648.f, 1032.f })
                {
                    for (float Gap : { 1.9f, 2.15f, 2.4f })
                        for (float K : { 0.95f, 1.f, 1.48f })
                        {
                            const FPush P = Push(Kb, Hz, K, true, Gap);
                            FlatOff = std::max(FlatOff, P.Off); FlatSlide = std::fmax(FlatSlide, P.Slide);
                            if (P.Off > 0 || P.Slide > 0.5f || (Kb > 168.f && P.Steps < 2)) bFlat = false;
                        }
                    const FPush D = Push(Kb, Hz, 1.f, true, 2.15f, 5.f);
                    SlopeOff = std::max(SlopeOff, D.Off); SlopeSlide = std::fmax(SlopeSlide, D.Slide);
                    if (D.Off > 0 || D.Slide > 0.5f || (Kb > 168.f && D.Steps < 2)) bSlope = false;
                }
            std::printf("  through a push the feet are without the ground for %d frames and slide %.2f cm on the flat (30 to 144 Hz, gaps 1.9 to 2.4 cm, 0.95 to 1.48 of Saud's size); %d frames and %.2f cm pushed back down 5 degrees\n",
                        FlatOff, FlatSlide, SlopeOff, SlopeSlide);
            Check(bFlat, "a shoved guard's feet have the ground on every frame of the push, at 30 to 144 Hz, whatever gap the capsule kept over its floor");
            Check(bSlope, "...and pushed back down a slope of 5 degrees, where the ground falls away under him");
            Check(Kick.Share > 0.999f && KickOld.Share > 0.999f, "the feet's share stays whole through a blocked kick's launch, shoved or not");
        }

        // ---- a guard WALKED faster than its shuffle into the blow glides through it, as it did (2026-11-11,
        // the second reading: the shove planted both feet for ShoveSeconds while he walked on, and the hold's
        // end handed them back along the floor). Saud's guard walk, the stick held with the block: across the
        // blow, away from it and into it. The launch replaces his walk (LaunchCharacter's XY override); it
        // comes back at the stick's share of the character's acceleration once he lands. A model, read not run.
        {
            float GuardShare = 0.f, RunSpeed = 0.f, Accel = 0.f;
            const std::string Saud = Slurp("Source/SaudFighter/Combat/SaudCharacter.cpp"), Cam = Slurp("Source/SaudFighter/Combat/SaudCamera.h"),
                              Base = Slurp("Source/SaudFighter/Combat/FighterBase.cpp");
            auto Num = [](const std::string& Src, const char* Key, float& Out)
            {
                const size_t A = Src.find(Key);
                return A != std::string::npos && std::sscanf(Src.c_str() + A + std::strlen(Key), "%f", &Out) == 1;
            };
            const bool bRead = Num(Saud, "bBlocking ? ", GuardShare) && Num(Cam, "constexpr float RunSpeedCm = ", RunSpeed) && Num(Base, "MaxAcceleration = ", Accel);
            Check(bRead && Near(GuardShare, 0.38f) && Near(RunSpeed, 341.f) && Near(Accel, 6000.f),
                  "the walk tested here is the game's: the player's share of his speed with the block held, his speed, the character's acceleration");
            if (!bRead) { GuardShare = 0.38f; RunSpeed = 341.f; Accel = 6000.f; }
            struct FWalked { float Off = 0.f, Floor = 0.f; int Steps = 0, Shoved = 0; };
            // (Second: a second man's blow that many seconds behind the first, SecondKb its knockback; none under 0)
            auto Walked = [&](float Knockback, float Hz, float K, float Pace, float Dx, float Dy, float Second = -1.f, float SecondKb = 0.f) -> FWalked
            {
                FWalked O;
                Man M; if (K != 1.f) Grow(M, K);
                FShove S;
                FBlown C; C.G = -Gravity;
                const float Dt = 1.f / Hz;
                float X = 0.f, Y = 0.f, W = Pace, T = -1.f;
                bool bBlown = false, bTwice = false, WasStep[2] = { false, false };
                FVector WasBall[2] = { M.BallW(0), M.BallW(1) };
                while (T < 1.2f)
                {
                    T += Dt;
                    if (!bBlown && T > 0.f) { C.Launch(Knockback * 0.30f); W = 0.f; bBlown = true; }
                    else if (bBlown && !bTwice && Second >= 0.f && T > Second) { C.Launch(SecondKb * 0.30f); W = 0.f; bTwice = true; }
                    const float Back = C.Tick(Dt);
                    W = std::fmin(Pace, W + GuardShare * Accel * C.Landed);
                    X += W * Dx * C.Landed - Back; Y += W * Dy * C.Landed;
                    const FVector Vel(W * Dx - C.Push, W * Dy, 0.f);
                    const float V = Flat(Vel);
                    const bool bStanding = V < 40.f;
                    const bool bShoved = S.Step(true, C.bFalling && C.AirTime <= AirGrace, Dt, V, K);
                    if (bShoved) ++O.Shoved;
                    M.In.bWanted = !C.bFalling || AirIsGround(C.AirTime, C.Sink, C.G, bShoved);
                    M.In.bHold = HoldsFeetMeasured(false, bStanding, 0.f, true, V, K, bShoved);
                    M.In.bSettle = bStanding;
                    M.In.Velocity = Vel;
                    M.In.Mesh = At(FVector(X, Y, 0.f), 0.f);
                    M.Step(Dt);
                    for (int F = 0; F < 2; ++F)
                    {
                        const bool bStep = M.St.Hold[F].bStep && M.St.Hold[F].Progress < 1.f;
                        if (bBlown)
                        {
                            // the ball as it is drawn: how far it stands off the clip's, how fast it goes over the floor outside a step
                            O.Off = std::fmax(O.Off, Flat(M.BallW(F) - M.RawW(F)));
                            if (!bStep && !WasStep[F]) O.Floor = std::fmax(O.Floor, Flat(M.BallW(F) - WasBall[F]) / Dt);
                            if (bStep && !WasStep[F]) ++O.Steps;
                        }
                        WasBall[F] = M.BallW(F); WasStep[F] = bStep;
                    }
                }
                return O;
            };
            const float Pace = GuardShare * RunSpeed;
            float Off = 0.f, Floor = 0.f;
            for (float Hz : { 30.f, 60.f, 120.f })
                for (float K : { 0.95f, 1.f, 1.48f })
                    for (float Kb : { 168.f, 648.f })
                        for (int Way = 0; Way < 3; ++Way)
                        {
                            const FWalked R = Walked(Kb, Hz, K, Pace, Way == 1 ? -1.f : Way == 2 ? 1.f : 0.f, Way == 0 ? 1.f : 0.f);
                            Off = std::fmax(Off, R.Off); Floor = std::fmax(Floor, R.Floor);
                        }
            std::printf("  a guard walked at %.0f cm/s into a blocked jab or kick: a ball %.1f cm off the clip's at the most, %.0f cm/s over the floor outside a step (the kick's own push is 194)\n",
                        Pace, Off, Floor);
            Check(Off < 8.f && Floor < 300.f,
                  "a guard walked faster than its shuffle into a blocked blow glides through it: its feet are not planted and dropped behind him, at 30, 60 and 120 Hz");
            // ...nor by a SECOND man's blow as his walk comes back from the first (2026-11-11, those fixes
            // attacked): for a few frames after he lands he is under his pace, and read there as stopped he
            // was shoved by a blow landing in them -- planted, and dropped behind him as he walked on. The
            // second blow 0.03 to 0.20 s behind the first, a jab or a kick after a jab or a kick. (Not shoved,
            // he glides as with no shove rule at all: what is left, 8 cm and 282 cm/s, is the pace rule's own
            // hold of a guard under his pace for a frame or two, twice over -- older than the shove.)
            float Off2 = 0.f, Floor2 = 0.f; int Shoved2 = 0, Runs2 = 0;
            for (float Hz : { 30.f, 60.f, 120.f, 144.f })
                for (float Kb : { 168.f, 648.f })
                    for (float Kb2 : { 168.f, 648.f })
                        for (int Way = 0; Way < 3; ++Way)
                            for (int I = 0; I <= 40; ++I)
                            {
                                const FWalked R = Walked(Kb, Hz, 1.f, Pace, Way == 1 ? -1.f : Way == 2 ? 1.f : 0.f, Way == 0 ? 1.f : 0.f, 0.03f + I / 240.f, Kb2);
                                Off2 = std::fmax(Off2, R.Off); Floor2 = std::fmax(Floor2, R.Floor); ++Runs2;
                                if (R.Shoved > 0) ++Shoved2;
                            }
            std::printf("  ...and a second man's blow 0.03 to 0.20 s behind the first: shoved in %d of %d runs; a ball %.1f cm off the clip's at the most, %.0f cm/s over the floor outside a step\n",
                        Shoved2, Runs2, Off2, Floor2);
            Check(Shoved2 == 0 && Off2 < 12.f && Floor2 < 350.f,
                  "a second man's blow as a walked guard's walk comes back does not plant him either: he is not read as stopped while he turns round, at 30 to 144 Hz");
            // ...and one edging along inside its pace is still shoved, and stepped after: no foot moves over the floor outside a step
            bool bEdged = true;
            for (float Hz : { 30.f, 60.f, 120.f })
            {
                const FWalked R = Walked(648.f, Hz, 1.f, 55.f, 0.f, 1.f);
                if (R.Floor > 10.f || R.Steps < 2) bEdged = false;
            }
            Check(bEdged, "a guard edging along inside its pace when the kick lands is still shoved: its feet stay on the floor and step after him");
        }
    }
}

// ------------------------------------------------------------------- edges

/** Every share eased both ways, not only fast enough; every limit reached. */
static void Edges()
{
    std::printf("EDGES  (every share eased both ways; every limit reached)\n");
    const float Dt = 1.f / 60.f;

    // ---- on and off over frames, never in one
    {
        Man M; M.Step(Dt);
        const float On1 = M.Plan.Alpha;
        Man O; O.Run(0.5f); O.In.bWanted = false; O.Step(Dt);
        Check(On1 > 0.f && On1 < 0.1f && O.Plan.Alpha > 0.9f, "the feet ease on and off, never in a frame");
        FTurn D1 = Whole();
        TurnStep(D1, 0.f, 0.f, 0.f, false, true, false, false, Dt);
        Check(D1.Weight.Value() > 0.5f, "knocked down, the look is not dropped in a frame");
        FTurn P = Whole();
        TurnStep(P, 0.f, 0.f, 30.f, true, false, false, false, Dt);
        Check(P.Pitch > 0.f && P.Pitch < 30.f * (1.f - std::exp(-30.f * Dt)) + 0.1f, "the face's pitch eases, never snaps");
    }

    // ---- the heel's roll stops at 30 degrees, however short the leg
    {
        FFootHold H; H.bHeld = true; H.Weight = 1.f;
        FFootPlan P; P.Ball = FVector(-9.f, -15.f, 2.4f); P.Tilt = FVector::UpVector; P.ToeShare = 1.f;
        FFootIn F; F.Ankle = FVector(-24.f, -14.f, 8.f); F.Ball = FVector(-9.f, -15.f, 2.4f); F.LegLength = 88.f;
        const FVector Hip(30.f, -10.f, 92.f);   // past what any roll brings in reach
        FFootPose R;
        for (int K = 0; K < 60; ++K) R = FinishFoot(H, P, F, Hip, Dt);
        Check(Near(R.Roll, 30.f * Pi / 180.f, 1e-3f), "a heel rolls no further than 30 degrees, however short the leg");
    }

    // ---- two balls up together are in the air, by the heights
    {
        FFootHold H[2]; FBasis B;
        const FVector Raw[2] = { FVector(33.f, 15.f, 8.4f), FVector(-9.f, -15.f, 8.4f) };
        const float Lift[2] = { 6.f, 6.f }, Meas[2] = { -1.f, -1.f };
        const bool Al[2] = { true, true };
        StepHolds(H, B, Raw, Lift, Meas, Al, true, false, 1.f, Dt);
        Check(!H[0].bDown && !H[1].bDown, "both balls 6 cm up, level with each other, are in the air: a hop is not a stand");
    }

    // ---- a shove: a held foot far off steps though the other is in the air
    {
        FFootHold H[2]; FBasis B;
        const FVector Raw[2] = { FVector(33.f, 15.f, 2.4f), FVector(-9.f, -15.f, 2.4f) };
        const float Lift[2] = { 0.f, 0.f }, Meas[2] = { 1.f, 1.f };
        const bool Al[2] = { true, true };
        H[0].bHeld = true; H[0].bDown = true; H[0].Weight = 1.f; H[0].Anchor = ToWorld(B, Raw[0]);
        H[1].bStep = true; H[1].Progress = 0.5f; H[1].Weight = 0.5f;          // stepping
        B.Origin = FVector(31.f, 0.f, 0.f);                                   // 31 cm on
        StepHolds(H, B, Raw, Lift, Meas, Al, true, false, 1.f, Dt);
        Check(!H[0].bHeld && H[0].bStep, "a held foot 31 cm off steps though the other is in the air: a shove, not a shuffle");
    }

    // ---- toes bend down no further than 10 degrees
    {
        const float A = 30.f * Pi / 180.f;
        const FVector T = ToeOnGround(FVector(1.f, 0.f, 0.f), FVector(1.f, 0.f, 0.f), FVector::UpVector,
                                      FVector(std::sin(A), 0.f, std::cos(A)), 1.f);   // the ground falls away 30 under the toes
        Check(Near(std::atan2((float)T.Z, (float)T.X) * 180.f / Pi, -10.f, 0.1f), "toes bend down no further than 10 degrees");
    }

    // ---- a kerb stepped down: a step, absorbed, and the foot comes down over frames
    {
        Check(SteppedCapsule(FVector(0.f, 0.f, -15.f)) && SteppedCapsule(FVector(0.f, 0.f, 15.f)) && !SteppedCapsule(FVector(20.f, 0.f, -15.f)),
              "a kerb stepped down in a frame is a step, as one stepped up is; a ramp is not");
        Man M; M.Height = [](float X, float) { return X > 25.f ? 0.f : 15.f; };   // standing on a kerb, his toes over its edge
        M.In.Mesh.Origin.Z = 15.f; M.Run(1.f);
        const float Before = (float)(M.In.Mesh.Origin.Z + M.Plan.Pelvis.Z);
        M.Height = [](float X, float) { return X > 25.f ? 0.f : 0.f; };
        M.In.Mesh.Origin.Z = 0.f; M.Step(Dt);                                    // the capsule drops 15 cm in one frame
        const float After = (float)(M.In.Mesh.Origin.Z + M.Plan.Pelvis.Z);
        Check(std::fabs(After - Before) < 15.f * 0.25f, "a kerb the capsule steps down in one frame does not drop the body that frame");
    }
    {
        Man M; M.Height = [](float X, float) { return X > 25.f ? 15.f : 0.f; }; M.Run(1.f);
        const float Z0 = M.St.FootZ[0];
        M.Height = [](float, float) { return 0.f; };                             // the kerb under his lead foot is gone
        M.Step(Dt);
        const float Z1 = M.St.FootZ[0];
        Check(Z0 > 10.f && (Z0 - Z1) / Z0 <= 1.f - std::exp(-18.f * Dt) + 0.01f, "a foot steps down off a kerb over frames, never in one");
    }

    // ---- the hips carry no change of speed with the feet off the ground
    {
        Man M; M.Run(0.5f); M.In.bWanted = false; M.Run(0.3f);
        M.In.Velocity = FVector(300.f, 0.f, 0.f); M.Step(Dt);
        Check(std::fabs(M.St.Weight[0].X) < 1e-6f && std::fabs(M.St.Weight[0].V) < 1e-6f, "the hips carry no change of speed in the air");
    }

    // ---- the stride meter follows its samples at its rate
    {
        FStrideMeter Mt; Mt.Clip = 1; Mt.Time = 0.f; Mt.Speed = 300.f; Mt.bValid = true;
        Mt.Ball[0] = FVector(10.f, 0.f, 0.f); Mt.Ball[1] = FVector(-10.f, 0.f, 0.f); Mt.bDown[0] = true;
        const FVector Ball[2] = { FVector(10.f + 400.f * Dt, 0.f, 0.f), FVector(-10.f, 0.f, 0.f) };
        const float Lift[2] = { 0.f, 5.f };
        MeasureStride(Mt, 1, Dt, Ball, Lift);
        Check(Near(Mt.Speed, 300.f + 100.f * (1.f - std::exp(-8.f * Dt)), 0.05f), "the stride meter follows its samples at 8 a clip second");
    }

    // ---- a big man's covering glove keeps a big fist's width from the other
    {
        const FVector Sh(0.f, 20.f, 140.f), El(15.f, 25.f, 120.f), Ha(25.f, 10.f, 150.f), Other(25.f, -10.f, 150.f);
        const FTwoBone To = Cover(Sh, El, Ha, FVector(30.f, -6.f, 150.f), true, 1.f, FVector::UpVector, Other, 2.f);
        FVector Gap = To.End - Other; Gap.Z = 0.f;
        Check((float)Gap.Size() >= 17.9f && (float)Gap.Size() < 18.6f, "a big man's covering glove keeps a big fist's width from the other");
    }

    // ---- a man put somewhere, or back in view, is traced under himself (2026-11-10, review F23)
    {
        Check(!TraceUnderHim(true, false, 2.5, 2.5) && TraceUnderHim(false, false, -1.0, 0.0)
                  && TraceUnderHim(true, true, 2.5, 2.5) && TraceUnderHim(true, false, 2.0, 2.5),
              "the traces go under the mesh's own feet on the first frame, on a teleport and when what was drawn is older than the last update; else where the feet will be");
        struct FBack { float Hips = 0.f, Ball = 0.f; int Out = 0; };
        // he stands on the road, walks 3 m over a kerb while not rendered, and comes back into view standing
        auto Seen = [](float K, float Hz, float Kerb, bool bOld) -> FBack
        {
            Man M; if (K != 1.f) Grow(M, K);
            M.bOldTraces = bOld;
            M.Height = [=](float X, float) { return X > 0.f ? Kerb : 0.f; };
            M.In.bSettle = true;
            M.In.Mesh = At(FVector(-150.f, 0.f, 0.f), 0.f);
            M.Run(1.f, Hz);
            const int N = (int)std::lround(2.f * Hz);
            for (int I = 1; I <= N; ++I)
            {
                const float X = -150.f + 300.f * I / N;
                M.In.Mesh = At(FVector(X, 0.f, X > 0.f ? Kerb : 0.f), 0.f);
                M.Unseen(1.f / Hz);
            }
            FBack O;
            for (int I = 0; I < (int)std::lround(Hz); ++I)
            {
                M.Step(1.f / Hz);
                float Ball = 0.f;
                for (int S = 0; S < 2; ++S) Ball = std::fmax(Ball, (float)std::fabs(M.Plan.Foot[S].Ball.Z - M.In.Foot[S].Ball.Z));
                if (I == 0) { O.Hips = (float)M.Plan.Pelvis.Z; O.Ball = Ball; }
                if (std::fabs(M.Plan.Pelvis.Z) > 1.f || Ball > 1.f) ++O.Out;
            }
            return O;
        };
        bool bRight = true, bWasWrong = true; float WorstHips = 0.f, WorstBall = 0.f, OldHips = 0.f, OldBall = 0.f; int OldOut = 0;
        for (float K : { 0.95f, 1.f, 1.48f })
            for (float Hz : { 30.f, 60.f, 120.f })
                for (float Kerb : { 15.f, -15.f })
                {
                    const FBack Now = Seen(K, Hz, Kerb, false), Old = Seen(K, Hz, Kerb, true);
                    WorstHips = std::fmax(WorstHips, std::fabs(Now.Hips)); WorstBall = std::fmax(WorstBall, Now.Ball);
                    if (std::fabs(Now.Hips) > 1.f || Now.Ball > 1.f || Now.Out > 0) bRight = false;
                    if (Old.Out == 0) bWasWrong = false;
                    if (K == 1.f && Hz == 60.f && Kerb > 0.f) { OldHips = Old.Hips; OldBall = Old.Ball; OldOut = Old.Out; }
                }
        std::printf("  back in view over a 15 cm kerb: hips %.2f cm and a ball %.2f cm out at most on the first frame (as it was, up a kerb at 60 Hz: hips %.1f, a ball %.1f, %d frames more than 1 cm out)\n",
                    WorstHips, WorstBall, OldHips, OldBall, OldOut);
        Check(bRight && bWasWrong, "a man back in view across a kerb stands right on his first frame: hips and feet within 1 cm, at 30, 60 and 120 Hz, 0.95 to 1.48 of Saud's size");
        // a door: put 50 m away onto ground 15 cm higher
        Man D; D.Height = [](float X, float) { return X > 1000.f ? 15.f : 0.f; };
        D.In.bSettle = true; D.Run(1.f);
        D.In.Mesh = At(FVector(5000.f, 0.f, 15.f), 0.f); D.In.bTeleported = true;
        D.Step(1.f / 60.f);
        float DoorBall = 0.f; for (int S = 0; S < 2; ++S) DoorBall = std::fmax(DoorBall, (float)std::fabs(D.Plan.Foot[S].Ball.Z - D.In.Foot[S].Ball.Z));
        Check(std::fabs(D.Plan.Pelvis.Z) < 1.f && DoorBall < 1.f, "...and so does a man put through a door, on the frame he arrives");
    }
}

// ---- a man of another size (2026-10-03, the bosses: ZAYOS is 1.48 times
// Saud): the bands that were Saud's centimetres grow with his leg
static void Grow(Man& M, float K)
{
    for (int S = 0; S < 2; ++S)
    {
        FFootIn& F = M.In.Foot[S];
        F.Hip = F.Hip * K; F.Ankle = F.Ankle * K; F.Ball = F.Ball * K;
        F.AnkleRest *= K; F.BallRest *= K; F.LegLength *= K;
    }
}

static void BigMan()
{
    std::printf("SIZE  (the bands grow with the man: ZAYOS at 1.48)\n");
    auto Settled = [](Man& M) { M.Run(1.5f); };
    const float K = 1.48f;
    Check(PlantAlpha(PlantHeight * K, K) == 1.f && PlantAlpha(PlantHeight * K, 1.f) < 1.f
          && PlantAlpha(PlantFade * K, K) == 0.f && Near(PlantAlpha((PlantHeight + PlantFade) * 0.5f * K, K), 0.5f),
          "his foot is planted under his own 14.8 cm, not Saud's 10, and swings over his 41.4");
    Check(GroundShare(BallUpHeight * K, K) == 1.f && GroundShare(BallUpHeight * K, 1.f) < 1.f && GroundShare(SwingHeight * K, K) == 0.f,
          "his ball's share of the ground fades over his own heights");
    Check(HoldsFeetMeasured(false, false, 0.f, true, 80.f, K) && !HoldsFeetMeasured(false, false, 0.f, true, 80.f, 1.f)
          && !HoldsFeetMeasured(false, false, 0.f, true, 95.f, K),
          "his guard shuffles at his own pace: 80 cm/s held for him, glided for Saud, 95 glided for both");
    {
        Man D; Grow(D, K); D.Height = [](float, float) { return -90.f; }; Settled(D);
        Man S; S.Height = [](float, float) { return -90.f; }; Settled(S);
        Check(D.Plan.Pelvis.Z >= -MaxPelvisDrop * K - 0.05f && D.Plan.Pelvis.Z < -MaxPelvisDrop - 1.f && S.Plan.Pelvis.Z >= -MaxPelvisDrop - 0.05f,
              "his hips reach his own drop (59 cm), no further; Saud's stop at 40");
    }
    {
        Man B; Grow(B, K); B.Run(0.5f);
        float Most = 0.f;
        for (int I = 0; I < 30; ++I) { B.In.Velocity = FVector(-2000.f, 0.f, 0.f); B.Step(1.f / 60.f); Most = std::fmax(Most, std::fabs(B.Plan.Pelvis.X)); }
        Check(Most > WeightMaxCm + 0.5f && Most <= WeightMaxCm * K + 0.05f, "his hips carry a start as far as his own size, no further");
    }
    {
        // his walk: a foot lifted 2 cm by HIS clip is down (Saud's band reads it as lifting)
        Man W; Grow(W, K); W.Run(0.5f);
        W.In.Foot[0].Ball.Z = W.In.Foot[0].BallRest + 2.0f; W.In.Down[0] = -1.f; W.In.Down[1] = -1.f;
        W.Run(0.3f);
        Check(W.St.Hold[0].bDown, "his ball 2 cm up in his own clip is still down (under his 2.2 cm band; over Saud's 1.5)");
    }
}


// ------------------------------------------------------- 360: the new moves

/** A man going round a circle of radius R at V cm/s for Seconds (counter-
    clockwise, + yaw, unless bCw), his lean stepped each frame; the lean's
    size, and how much of it points at the circle's centre (1 = all). */
static float LeanOnCircle(float V, float R, float Hz, float Seconds, bool bCw, float& Toward, float& UpToward)
{
    FLean L;
    const float W = (bCw ? -1.f : 1.f) * V / R, Dt = 1.f / Hz;
    FVector P;
    const int N = (int)std::lround(Seconds * Hz);
    for (int I = 0; I <= N; ++I)
    {
        const float Th = W * I * Dt;
        P = FVector(R * std::cos(Th), R * std::sin(Th), 0.f);
        const FVector Vel = FVector(-std::sin(Th), std::cos(Th), 0.f) * (R * W);
        StepLean(L, Vel, 0.45f * 341.f, 341.f, true, Dt);
    }
    FVector Axis; float Deg = 0.f;
    LeanAxisAngle(L, Axis, Deg);
    const FVector In = (P * -1.f).GetSafeNormal();
    const FVector T(L.Tilt[0].X, L.Tilt[1].X, 0.f);
    Toward = Deg > 1e-4f ? (float)FVector::DotProduct(T / Deg, In) : 0.f;
    // the FQuat the proxy turns the pelvis by tips his up toward the centre
    const FVector Up = RotateAbout(FVector::UpVector, Axis, Deg * Pi / 180.f);
    UpToward = (float)FVector::DotProduct(FVector(Up.X, Up.Y, 0.f).GetSafeNormal(), In);
    return Deg;
}

/** The capsule as the game drives it (FighterBase: 6000 cm/s^2 unless
    Accel says otherwise) from From to To cm/s along +X, after a quarter
    second at From, and held; the lean stepped each frame at Hz for 2.5 s
    more. The lean's furthest pitch along +X (signed, degrees), and in Done
    the seconds after the change began when it was last over half a degree. */
static float LeanOnChange(float From, float To, float RunSpeed, float Hz, float& Done, float Accel = 6000.f)
{
    FLean L; float Peak = 0.f; Done = 0.f;
    const float Dt = 1.f / Hz, T0 = 0.25f;
    const int N = (int)std::lround(2.75f * Hz);
    for (int I = 0; I <= N; ++I)
    {
        const float T = I * Dt - T0;
        const float Gone = Accel * std::fmax(0.f, T);
        const float V = To >= From ? std::fmin(To, From + Gone) : std::fmax(To, From - Gone);
        StepLean(L, FVector(V, 0.f, 0.f), 0.45f * RunSpeed, RunSpeed, true, Dt);
        const float X = (float)L.Tilt[0].X;
        if (std::fabs(X) > std::fabs(Peak)) Peak = X;
        if (std::fabs(X) > 0.5f) Done = T;
    }
    return Peak;
}

/** A blow's push as the game makes it (AFighterBase::ReceiveKnockback and
    ReceiveHit: LaunchCharacter with the attack's Knockback, DT_Attacks): the
    capsule at Push cm/s along +X for the 0.055 s the launch has it off the
    floor (SaudMotionAnimInstance.cpp: 0.052 to 0.059 s; still the ground's,
    SaudIK::AirIsGround), then braked by the ground -- dv/dt = -(24 v + 4000):
    FighterBase's GroundFriction 12 under the engine's own braking factor of
    2, and its BrakingDecelerationWalking, stepped eight times a frame as the
    engine sub-steps it. (The engine's part of that is read from its
    documentation: no engine has run this.) The lean's furthest tilt WITH the
    push, and in Back its furthest tilt against it afterwards; in Done the
    seconds after the push when it was last over half a degree. */
static float LeanOnPush(float Push, float RunSpeed, float Hz, float& Back, float& Done)
{
    FLean L; float With = 0.f, V = 0.f; Back = 0.f; Done = 0.f;
    const float Dt = 1.f / Hz;
    const int N0 = (int)std::lround(0.25f * Hz), N = (int)std::lround(2.75f * Hz);
    for (int I = 0; I <= N; ++I)
    {
        const float T = (I - N0) * Dt;
        if (I < N0) V = 0.f;
        else if (I == N0) V = Push;
        else if (T >= 0.055f) for (int K = 0; K < 8; ++K) V = std::fmax(0.f, V + (-24.f * V - 4000.f) * Dt / 8.f);
        StepLean(L, FVector(V, 0.f, 0.f), 0.45f * RunSpeed, RunSpeed, true, Dt);
        const float X = (float)L.Tilt[0].X;
        With = std::fmax(With, X); Back = std::fmax(Back, -X);
        if (std::fabs(X) > 0.5f) Done = T;
    }
    return With;
}

/** He sets off along +X from standing and Hold seconds later is sent back
    the other way at Back cm/s: by himself (the capsule, 6000 cm/s^2), or by a
    blow (bBlow: all of it in one frame, and that frame the first of the
    freeze -- time at a thousandth, SaudFeel's -- before it runs on). The most
    his lean moves between two frames, degrees; its time in OutAt. */
static float LeanSentBack(float Hold, float Back, bool bBlow, float RunSpeed, float Hz, float& OutAt)
{
    FLean L; float Worst = 0.f, V = 0.f; OutAt = 0.f;
    FVector Was;
    bool bHit = false;
    for (int I = 0; I <= (int)std::lround(2.f * Hz); ++I)
    {
        const float T = I / Hz;
        float Dt = 1.f / Hz;
        if (T < Hold) V = std::fmin(RunSpeed, 6000.f * T);
        else if (!bBlow) V = std::fmax(-Back, V - 6000.f * Dt);
        else if (!bHit) { V = -Back; bHit = true; Dt *= 0.001f; }
        StepLean(L, FVector(V, 0.f, 0.f), 0.45f * RunSpeed, RunSpeed, true, Dt);
        const FVector Now(L.Tilt[0].X, L.Tilt[1].X, 0.f);
        const float D = (float)(Now - Was).Size();
        if (D > Worst) { Worst = D; OutAt = T; }
        Was = Now;
    }
    return Worst;
}

/** Round a circle of radius R at V cm/s for two seconds: how far his lean
    points along his way (degrees, + forward) at the end of them. */
static float LeanAlongOnCircle(float V, float R, float Hz)
{
    FLean L; FVector Way;
    for (int I = 0; I <= (int)std::lround(2.f * Hz); ++I)
    {
        const float Th = V / R * I / Hz;
        Way = FVector(-std::sin(Th), std::cos(Th), 0.f);
        StepLean(L, Way * V, 0.45f * 341.f, 341.f, true, 1.f / Hz);
    }
    return (float)(L.Tilt[0].X * Way.X + L.Tilt[1].X * Way.Y);
}

static void Loco()
{
    std::printf("360  (the lean, a turn clip, stops, kerbs at a run, traces ahead)\n");
    const float G = 980.f;

    // ---- the lean into a curve: atan(v * yawrate / g) toward the centre, clamped, eased
    {
        float T1, U1, T2, U2, T3, U3, T4, U4, T5, U5, T6, U6;
        const float Walk = LeanOnCircle(150.f, 300.f, 60.f, 1.5f, false, T1, U1);
        const float WalkCw = LeanOnCircle(150.f, 300.f, 60.f, 1.5f, true, T2, U2);
        const float Run = LeanOnCircle(341.f, 600.f, 60.f, 1.5f, false, T3, U3);
        const float Walk30 = LeanOnCircle(150.f, 300.f, 30.f, 1.5f, false, T4, U4);
        const float WalkMax = LeanOnCircle(150.f, 100.f, 60.f, 1.5f, false, T5, U5);
        const float RunMax = LeanOnCircle(341.f, 200.f, 60.f, 1.5f, true, T6, U6);
        const float WantWalk = std::atan(150.f * 150.f / (300.f * G)) * 180.f / Pi, WantRun = std::atan(341.f * 341.f / (600.f * G)) * 180.f / Pi;
        std::printf("  round a circle: walking 150 cm/s at 3 m leans %.2f (wants %.2f), running 341 at 6 m %.2f (wants %.2f); tight, %.2f and %.2f\n",
                    Walk, WantWalk, Run, WantRun, WalkMax, RunMax);
        Check(Near(Walk, WantWalk, 0.15f) && Near(WalkCw, WantWalk, 0.15f) && Near(Run, WantRun, 0.25f),
              "on a circle he leans atan(v x yawrate / g): 4.4 degrees walking 150 cm/s round 3 m, 11.2 running 341 round 6 m");
        Check(T1 > 0.99f && T2 > 0.99f && T3 > 0.99f && T6 > 0.99f && U1 > 0.99f && U2 > 0.99f && U3 > 0.99f,
              "...toward the circle's centre, either way round: the pelvis's turn tips his up into the curve");
        Check(Near(Walk30, Walk, 0.1f), "...the same at 30 and 60 Hz");
        Check(Near(WalkMax, 12.f, 0.1f) && Near(RunMax, 20.f, 0.1f),
              "a curve tighter than he can lean into holds him at 12 degrees walking, 20 running");
        // (every frame of it: a man first seen already at his run has a body at his run too)
        FLean S; FVector A; float D = 0.f, Steady = 0.f;
        for (int I = 0; I < 90; ++I) { StepLean(S, FVector(341.f, 0.f, 0.f), 153.45f, 341.f, true, 1.f / 60.f); LeanAxisAngle(S, A, D); Steady = std::fmax(Steady, D); }
        Check(Steady < 1e-3f, "going straight at a steady speed he does not lean");
        // a start tips him forward, a stop back, never past 6 -- and with weight
        // (2026-12-23): read off how far his body is behind his feet, for as long
        // as it is, where it was read off the capsule's own three or four frames
        // and the ease let 1.44 degrees of the 6 through
        float D1 = 0.f, D2 = 0.f, D3 = 0.f, D4 = 0.f, D5 = 0.f, D6 = 0.f, D7 = 0.f;
        const float Go = LeanOnChange(0.f, 341.f, 341.f, 60.f, D1);              // a start to his run
        const float Halt = LeanOnChange(341.f, 0.f, 341.f, 60.f, D2);            // the stop
        const float Stroll = LeanOnChange(0.f, 153.45f, 341.f, 60.f, D3);        // a start to his walk
        const float Cut = LeanOnChange(341.f, -341.f, 341.f, 60.f, D4);          // a cut back the other way
        const float Go30 = LeanOnChange(0.f, 341.f, 341.f, 30.f, D5);
        const float Big = LeanOnChange(0.f, 259.f, 259.f, 60.f, D6);             // ZAYOS, to his own run
        const float Slow = LeanOnChange(0.f, 341.f, 341.f, 60.f, D7, 682.f);     // half a second to his run
        std::printf("  a start to his run (341 cm/s in 0.06 s) pitches him %.2f forward for %.2f s, the stop %.2f back for %.2f; to his walk %.2f; "
                    "a cut back %.2f into the new way; at 30 Hz %.2f; ZAYOS to his own run %.2f; over half a second %.2f\n",
                    Go, D1, -Halt, D2, Stroll, -Cut, Go30, Big, Slow);
        Check(Go > 3.5f && Go <= 6.001f && Halt < -3.5f && Halt >= -6.001f && Cut >= -6.001f && Slow <= 6.001f,
              "a start pitches him forward and a stop back, with weight -- over 3.5 degrees of it -- and to 6 degrees at the most");
        Check(D1 > 0.5f && D1 < 1.1f && D2 > 0.5f && D2 < 1.1f,
              "...for as long as a body takes to come up to its feet: over half a second, under 1.1");
        Check(Stroll > 0.35f * Go && Stroll < 0.60f * Go, "a start to his walk tips him less than a start to his run: about its share");
        Check(Cut < -4.8f && Cut < Halt, "a cut back the other way leans him into the new way, harder than a stop");
        Check(Near(Go30, Go, 0.15f), "a start leans him the same at 30 and 60 Hz");
        {
            // a cut back soon after a start, with the start's lean still on him, and
            // a blow that catches him coming in: his way turns right round in one
            // frame, and until 2026-12-23 his lean was turned over with it
            float Cutting = 0.f, Hit = 0.f, At = 0.f, CutAt = 0.f, HitAt = 0.f;
            for (float Hz : { 30.f, 60.f, 120.f })
            {
                for (float Hold : { 0.15f, 0.20f, 0.25f, 0.30f, 0.40f, 0.60f })
                {
                    const float C = LeanSentBack(Hold, 341.f, false, 341.f, Hz, At) * Hz;
                    if (C > Cutting) { Cutting = C; CutAt = Hold; }
                    for (float Push : { 168.f, 648.f, 720.f })
                    {
                        const float H = LeanSentBack(Hold, Push, true, 341.f, Hz, At) * Hz;
                        if (H > Hit) { Hit = H; HitAt = Hold; }
                    }
                }
            }
            std::printf("  cut back 0.15 to 0.6 s after a start, his lean moves %.0f degrees a second at the most (at %.2f s); sent back by a blow, %.0f (at %.2f)\n",
                        Cutting, CutAt, Hit, HitAt);
            Check(Cutting < 60.f, "a cut back soon after a start eases his lean over: it never turns over in a frame");
            Check(Hit < 60.f, "a blow that catches him coming in does not turn his lean over");
            const float A1 = LeanAlongOnCircle(341.f, 200.f, 60.f), A2 = LeanAlongOnCircle(341.f, 100.f, 60.f), A3 = LeanAlongOnCircle(150.f, 100.f, 30.f);
            std::printf("  round a circle he is pitched along his way %.2f (341 cm/s, 2 m), %.2f (1 m), %.2f (150 cm/s, 1 m)\n", A1, A2, A3);
            Check(std::fabs(A1) < 0.1f && std::fabs(A2) < 0.1f && std::fabs(A3) < 0.1f, "on a steady curve he is not pitched along his way: his body goes round it with him");
        }
        Check(Near(Big, Go, 0.05f), "a slower man's start to HIS run leans him as far: the share is of his own run");
        Check(Slow > 2.5f && Slow < Go, "a start taken over half a second leans him less than one taken at once");
        {
            // a blow's push is the same law: he gives with it and catches himself against it,
            // by the blow's size -- a jab's 168 cm/s, a kick's 648, a lit hook's 720 (DT_Attacks'
            // Knockback; HAWK FIST's 216 more), the heaviest a man is left standing by
            float B1 = 0.f, B2 = 0.f, B3 = 0.f, B4 = 0.f, E1 = 0.f, E2 = 0.f, E3 = 0.f, E4 = 0.f;
            const float Jab = LeanOnPush(168.f, 341.f, 60.f, B1, E1);
            const float Kick = LeanOnPush(648.f, 341.f, 60.f, B2, E2);
            const float Lit = LeanOnPush(720.f, 341.f, 60.f, B3, E3);
            const float Lit30 = LeanOnPush(720.f, 341.f, 30.f, B4, E4);
            std::printf("  a blow's push: a jab's 168 cm/s tips him %.2f with it and %.2f back; a kick's 648, %.2f and %.2f; "
                        "a lit hook's 720, %.2f and %.2f, settled in %.2f s (at 30 Hz %.2f and %.2f)\n",
                        Jab, B1, Kick, B2, Lit, B3, E3, Lit30, B4);
            Check(Jab > 0.5f && Jab < 1.3f && B1 < 0.6f, "a jab's push tips him about a degree with it, and hardly back");
            Check(Lit < 2.2f && B3 > 1.5f && B3 < 2.8f && E3 < 1.0f,
                  "the heaviest push a man is left standing by gives under 2.2 degrees with it, 1.5 to 2.8 back as he catches himself, settled inside a second");
            Check(Kick > Jab && B2 > B1 && Lit >= Kick && B3 > B2, "a heavier push tips him more than a lighter");
            // Saud's own blows land on slower men than he is, and the pitch is a share of a
            // man's own run: the slowest of them on his feet (the Grappler, 235 cm/s)
            float B5 = 0.f, E5 = 0.f;
            const float Lit235 = LeanOnPush(720.f, 235.f, 60.f, B5, E5);
            std::printf("  the same lit hook on the slowest man, %.2f and %.2f back, settled in %.2f s\n", Lit235, B5, E5);
            Check(Lit235 < 2.2f && B5 < 3.8f && E5 < 1.0f, "...on the slowest man it lands on, no more than 3.8 back, and settled as soon");
            Check(std::fabs(Lit30 - Lit) < 0.4f && std::fabs(B4 - B3) < 0.4f, "a push tips him about the same at 30 and 60 Hz");
            // off the ground, down or dashing his body's speed is the capsule's: a run, a second
            // down while the capsule stops, and the lean back on -- nothing is owed
            FLean Dn; float Owed = 0.f;
            for (int I = 0; I < 60; ++I) StepLean(Dn, FVector(341.f, 0.f, 0.f), 153.45f, 341.f, true, 1.f / 60.f);
            for (int I = 0; I < 60; ++I) StepLean(Dn, FVector(std::fmax(0.f, 341.f - 100.f * I), 0.f, 0.f), 153.45f, 341.f, false, 1.f / 60.f);
            for (int I = 0; I < 60; ++I) { StepLean(Dn, FVector::ZeroVector, 153.45f, 341.f, true, 1.f / 60.f); Owed = std::fmax(Owed, std::fabs((float)Dn.Tilt[0].X)); }
            std::printf("  back on his feet after a second down, he leans %.2f\n", Owed);
            Check(Owed < 0.05f, "while the lean is off his body's speed is the capsule's: nothing is owed when it comes back on");
        }
        FLean St;
        for (int I = 0; I < 20; ++I) StepLean(St, FVector(341.f * std::fmin(1.f, I / 4.f), 0.f, 0.f), 153.45f, 341.f, true, 1.f / 60.f);
        Check(std::fabs((float)St.Tilt[0].X) > 1.f, "(the freeze's test has a lean to hold)");
        const FLean Was = St;
        StepLean(St, FVector(0.f, 300.f, 0.f), 153.45f, 341.f, true, 0.f);
        Check(St.Tilt[0].X == Was.Tilt[0].X && St.Tilt[1].X == Was.Tilt[1].X, "the freeze holds the lean");
        FLean Off; for (int I = 0; I < 60; ++I) StepLean(Off, FVector(150.f * std::cos(I * 0.05f), 150.f * std::sin(I * 0.05f), 0.f), 153.45f, 341.f, true, 1.f / 60.f);
        for (int I = 0; I < 60; ++I) StepLean(Off, FVector(150.f * std::cos(I * 0.05f), 150.f * std::sin(I * 0.05f), 0.f), 153.45f, 341.f, false, 1.f / 60.f);
        LeanAxisAngle(Off, A, D);
        Check(D < 0.05f, "off the ground the lean eases out");
    }
    {
        // the hips' weight no longer throws them outward on a curve: running 341 round 3 m
        Man M; M.Run(0.3f);
        float Out = 0.f;
        for (int I = 0; I < 120; ++I)
        {
            const float Th = 341.f / 300.f * I / 60.f;
            M.In.Velocity = FVector(-std::sin(Th), std::cos(Th), 0.f) * 341.0;
            M.Step(1.f / 60.f);
            if (I > 30) Out = std::fmax(Out, (float)(M.Plan.Pelvis.X * std::cos(Th) + M.Plan.Pelvis.Y * std::sin(Th)));
        }
        std::printf("  running round 3 m the hips are thrown %.3f cm outward\n", Out);
        Check(Out < 0.1f, "on a curve the hips are not thrown outward: the lean takes the curve, the weight only starts and stops");
    }

    // ---- a turn clip carries the turn: the hips' lag out as it comes in, held at none
    {
        bool Still = true, Held = true, Ahead = true;
        float Worst = 0.f, Last = 0.f, End = 0.f;
        for (float Hz : { 30.f, 60.f })
        {
            FTurn S = Whole();
            const float Dt = 1.f / Hz;
            float Actor = 0.f; Last = 0.f;
            for (int I = 0; I < (int)std::lround(0.5f * Hz); ++I)
            {
                const float Turned = I == 0 ? 90.f : 0.f;
                Actor += Turned;
                const float U = (I + 1) * Dt;                                    // the clip's own time, advanced this frame
                const float W = SmoothStep(U / 0.06f);                           // its crossfade (SaudFeel::CutIntoTurn)
                TurnStep(S, Turned, 0.f, 0.f, true, false, false, false, Dt, W);
                const float Clip = -90.f * (1.f - SmoothStep(U / 0.5f));          // Turn_L90: the body starts 90 right of the root, comes round
                const float Drawn = Actor + S.Hips + W * Clip;                    // the pelvis's yaw, as the fold blends it
                if (U <= 0.06f + 1e-4f) Worst = std::fmax(Worst, std::fabs(Drawn));
                if (W >= 1.f && S.Hips != 0.f) Held = false;
                if (Drawn < Last - 0.01f) Ahead = false;
                Last = Drawn;
            }
            End = Actor + S.Hips;
            if (Worst > 4.f) Still = false;
        }
        std::printf("  a Turn_L90 coming in: the drawn body moves %.2f degrees through the cut\n", Worst);
        Check(Still, "a turn clip coming in: the body is drawn where it stood through the cut, at 30 and 60 Hz");
        Check(Held && Near(End, 90.f, 1e-3f), "...the hips' lag is held at none under the clip: the body is not turned twice");
        Check(Ahead, "...and the body comes round once, never back");
        FTurn S = Whole();
        TurnStep(S, 90.f, 0.f, 0.f, true, false, false, false, 1.f / 60.f, 1.f);
        TurnStep(S, 0.f, 0.f, 0.f, true, false, false, false, 1.f / 60.f, -1.f);
        Check(S.Hips == 0.f && !S.bClip, "the clip over, nothing is left to settle");
    }
    // ---- a turn clip whose own turn is known (2026-11-10): the lag met on the clip's side
    // of the circle, what the clip's turn does not carry let out with it, and the chest and
    // face kept over the hips the clip draws
    {
        // the clip's own body as build_motion.py authors it, written out here apart from the
        // header: its first frame's yaw off the root, round on the browser's ease by its done frame
        struct FClipModel { const char* Name; float Start; int Frames; int DoneBefore; };
        auto EaseQ = [](float T) { T = std::fmin(std::fmax(T, 0.f), 1.f); return T < 0.5f ? 2.f * T * T : 1.f - 0.5f * (2.f - 2.f * T) * (2.f - 2.f * T); };
        auto Come = [&](const FClipModel& M, float T) { return EaseQ(T * 30.f / (float)(M.Frames - M.DoneBefore)); };
        const FClipModel L90{"Turn_L90", -90.f, 15, 4}, R90{"Turn_R90", 90.f, 15, 4}, T180{"Turn_180", 180.f, 21, 4}, P180{"Pivot_180", 180.f, 14, 2};
        Check(Near(TurnClipLeft(0.f, 15, 4), 1.f) && TurnClipLeft(11.f / 30.f, 15, 4) == 0.f && TurnClipLeft(0.5f, 15, 4) == 0.f
                  && Near(TurnClipLeft(5.5f / 30.f, 15, 4), 0.5f, 1e-4f) && Near(TurnClipLeft(3.f / 30.f, 14, 2), 1.f - 2.f * 0.25f * 0.25f, 1e-4f)
                  && TurnClipLeft(0.2f, 3, 4) == 0.f,
              "a turn clip's turn is all to come at its first frame, half at half way to its done frame, none from there on");

        struct FRun { float Off = 0.f; float Cut = 0.f; float Against = 0.f; float End = 0.f; float HipsEnd = 0.f; float Trunk = 0.f; float Face = 0.f; };
        // Late: the clip is taken a frame after the facing snapped (the component ticks after the fighter)
        auto Run = [&](const FClipModel& M, float Snap, float Hz, bool bKnown, int Late) -> FRun
        {
            FRun R;
            FTurn S = Whole();
            const float Dt = 1.f / Hz;
            float Actor = 0.f, Last = 0.f, Sum = 0.f, Base = 0.f, Whole_ = 0.f;
            const int Frames = (int)std::lround((float)M.Frames / 30.f * Hz) + Late;
            for (int I = 0; I < Frames; ++I)
            {
                const float Turned = I == 0 ? Snap : 0.f;
                Actor += Turned;
                const bool bOn = I >= Late;
                const float U = bOn ? (I - Late + 1) * Dt : 0.f;                  // the clip's own time
                const float W = bOn ? SmoothStep(U / 0.06f) : -1.f;                // its crossfade, or no clip yet
                if (bOn && bKnown) TurnStep(S, Turned, 0.f, 0.f, true, false, false, false, Dt, W, M.Start, TurnClipLeft(U, M.Frames, M.DoneBefore));
                else TurnStep(S, Turned, 0.f, 0.f, true, false, false, false, Dt, W);
                // the pelvis as the fold draws it: the root behind by the lag, the guard's pose
                // mixed with the clip's the short way round
                const float Clip = bOn ? W * WrapDegrees(M.Start * (1.f - Come(M, U))) : 0.f;
                const float Move = WrapDegrees(Actor + S.Hips + Clip - Last);
                Last = Actor + S.Hips + Clip;
                // where the body was drawn before the clip's first frame, and what is left of the snap from there
                if (I == Late) { Base = Sum; Whole_ = WrapDegrees(Snap - Base); if (M.Start > 90.f && Whole_ > 0.f) Whole_ -= 360.f; }
                Sum += Move;                                                       // how far the drawn body has turned, the way it went
                if (bOn)
                {
                    // from where it stood when the clip was taken, it turns what is left of the
                    // snap once, on the clip's own curve (a half turn: round to his right)
                    R.Off = std::fmax(R.Off, std::fabs((Sum - Base) - Whole_ * W * Come(M, U)));
                    if (U <= 0.06f + 1e-4f) R.Cut = std::fmax(R.Cut, std::fabs(Sum - Base));
                    if (Whole_ != 0.f) R.Against = std::fmax(R.Against, -(Sum - Base) * (Whole_ > 0.f ? 1.f : -1.f));
                    // the chest's and the face's turn over the hips, against the way he turns (a
                    // lead the way he turns is the lag's own, from the frame before the clip)
                    const FChainTurn T = ShareTurn(S);
                    const float Way = Whole_ >= 0.f ? 1.f : -1.f;
                    R.Trunk = std::fmax(R.Trunk, -Way * (T.Yaw[0] + T.Yaw[1] + T.Yaw[2]));
                    R.Face = std::fmax(R.Face, -Way * (T.Yaw[0] + T.Yaw[1] + T.Yaw[2] + T.Yaw[3] + T.Yaw[4]));
                }
            }
            R.End = WrapDegrees(Actor + S.Hips - Snap);
            R.HipsEnd = S.Hips;
            return R;
        };
        FRun Q;       // the quarter turns, at every snap the steer hands them
        for (float Hz : { 30.f, 60.f, 120.f })
            for (float Snap : { 46.f, 50.f, 60.f, 75.f, 90.f, 105.f, 120.f, 135.f })
                for (int Mirror = 0; Mirror < 2; ++Mirror)
                    for (int Late = 0; Late < 2; ++Late)
                    {
                        const FRun R = Run(Mirror ? R90 : L90, Mirror ? -Snap : Snap, Hz, true, Late);
                        Q.Off = std::fmax(Q.Off, R.Off); Q.Cut = std::fmax(Q.Cut, R.Cut); Q.Against = std::fmax(Q.Against, R.Against);
                        Q.End = std::fmax(Q.End, std::fabs(R.End)); Q.HipsEnd = std::fmax(Q.HipsEnd, std::fabs(R.HipsEnd));
                        // (the chain, where the clip is taken on the snap's own frame: a frame late, the
                        // lag has already led the chest the short way, which a half turn does not go)
                        if (Late == 0) { Q.Trunk = std::fmax(Q.Trunk, R.Trunk); Q.Face = std::fmax(Q.Face, R.Face); }
                    }
        std::printf("  quarter turns snapped 46-135 either way: the body %.3f off the clip's curve at worst, %.2f through the cut, %.3f against the turn; chest %.2f and face %.2f against it\n",
                    Q.Off, Q.Cut, Q.Against, Q.Trunk, Q.Face);
        Check(Q.Off < 0.05f && Q.Against < 0.05f,
              "a quarter turn snapped anywhere from 46 to 135: the body turns once, by the snap's own angle, never the wrong way first");
        Check(Q.Cut < 9.f, "...and stands where it stood through the cut");
        Check(Q.End < 1e-3f && Q.HipsEnd < 1e-3f, "...ending on the facing with nothing left to settle");
        FRun H;       // the half turns: the about-turn and the pivot, the stick either side of straight back
        for (float Hz : { 30.f, 60.f, 120.f })
            for (float Snap : { 136.f, 150.f, 179.f, 180.f, -179.f, -150.f, -136.f })
                for (int Pivot = 0; Pivot < 2; ++Pivot)
                    for (int Late = 0; Late < 2; ++Late)
                    {
                        const FRun R = Run(Pivot ? P180 : T180, Snap, Hz, true, Late);
                        H.Off = std::fmax(H.Off, R.Off); H.Cut = std::fmax(H.Cut, R.Cut); H.Against = std::fmax(H.Against, R.Against);
                        H.End = std::fmax(H.End, std::fabs(R.End)); H.HipsEnd = std::fmax(H.HipsEnd, std::fabs(R.HipsEnd));
                        if (Late == 0) { H.Trunk = std::fmax(H.Trunk, R.Trunk); H.Face = std::fmax(H.Face, R.Face); }
                    }
        std::printf("  half turns snapped 136-180 either way: the body %.3f off the clip's curve at worst, %.2f through the cut, %.3f against the clip's way; chest %.2f and face %.2f against it\n",
                    H.Off, H.Cut, H.Against, H.Trunk, H.Face);
        Check(H.Off < 0.05f && H.Against < 0.05f,
              "a half turn, the stick either side of straight back: the body goes round once, the clip's own way, never the long way through the cut");
        Check(H.Cut < 30.f && H.End < 1e-3f && H.HipsEnd < 1e-3f, "...standing where it stood through the cut, and ending on the facing");
        Check(Q.Trunk < 2.f && Q.Face < 2.f && H.Trunk < 2.f && H.Face < 2.f,
              "under a turn clip the chest and the face are never swung back against the turn");
        // ---- a turn that follows a turn (2026-11-11, the second reading). The steer starts the
        // next turn on the frame the first one's hold ends and its clip is played over the
        // first's, so a turn clip is the newest on every frame: only the crossfade's serial
        // says another came in. The clips go through the real FCrossfade as the engine plays
        // them (Play, Advance, then TurnStep with the newest layer's weight and time and the
        // crossfade's Serial); the body is drawn from every layer at its own weight and time.
        struct FTwo { float Off = 0.f; float Cut = 0.f; float Against = 0.f; float End = 0.f; float HipsEnd = 0.f; float Travel = 0.f; float Need = 0.f; };
        const FClipModel* const Models[4] = { &L90, &R90, &T180, &P180 };
        auto Two = [&](int A, float SnapA, int B, float SnapB, float Hz, bool bTold) -> FTwo
        {
            FTwo R;
            FTurn S = Whole();
            FCrossfade Fade;
            Fade.Play(9, 2.618f, true, false, 0.f, false);                        // his guard: no turn clip
            const float Dt = 1.f / Hz;
            float Actor = 0.f, Last = 0.f, Sum = 0.f, Base = 0.f, Whole_ = 0.f;
            auto YawOf = [&](const FLayer& L) { return L.Clip >= 0 && L.Clip < 4 ? WrapDegrees(Models[L.Clip]->Start * (1.f - Come(*Models[L.Clip], L.Time))) : 0.f; };
            const int First = (int)std::lround((float)Models[A]->Frames / 30.f * Hz);     // the first turn's hold: its clip's length
            const int Frames = First + (int)std::lround((float)Models[B]->Frames / 30.f * Hz);
            for (int I = 0; I < Frames; ++I)
            {
                const bool bSecond = I >= First;
                const FClipModel& M = *Models[bSecond ? B : A];
                const float Turned = I == 0 ? SnapA : I == First ? SnapB : 0.f;
                Actor += Turned;
                if (I == 0 || I == First) Fade.Play(bSecond ? B : A, (float)M.Frames / 30.f, false, true, 0.06f, false);   // a new turn restarts its clip (SaudFeel::Restarts)
                Fade.Advance(Dt);
                const float U = Fade.Layers[0].Time, W = Fade.Layers[0].Weight;
                TurnStep(S, Turned, 0.f, 0.f, true, false, false, false, Dt, W, M.Start, TurnClipLeft(U, M.Frames, M.DoneBefore), false, bTold ? Fade.Serial : 0);
                float Drawn = Actor + S.Hips;
                for (int K = 0; K < Fade.Num; ++K) Drawn += Fade.Layers[K].Weight * YawOf(Fade.Layers[K]);
                const float Move = WrapDegrees(Drawn - Last);
                // where the body was drawn before the second clip's first frame, and what is left
                // of its snap from there (a half turn: round the clip's own way)
                if (I == First) { Base = Sum; Whole_ = WrapDegrees(Actor - Last); if (M.Start > 90.f && Whole_ > 0.f) Whole_ -= 360.f; R.Need = std::fabs(Whole_); }
                Last = Drawn;
                Sum += Move;
                if (bSecond)
                {
                    R.Travel += std::fabs(Move);
                    R.Off = std::fmax(R.Off, std::fabs((Sum - Base) - Whole_ * W * Come(M, U)));
                    if (U <= 0.06f + 1e-4f) R.Cut = std::fmax(R.Cut, std::fabs(Sum - Base));
                    R.Against = std::fmax(R.Against, -(Sum - Base) * (Whole_ > 0.f ? 1.f : -1.f));
                }
            }
            R.End = WrapDegrees(Last - Actor);
            R.HipsEnd = S.Hips;
            return R;
        };
        struct FPair { int A; float SnapA; int B; float SnapB; };
        const FPair Pairs[] = {
            { 0, 90.f, 0, 90.f }, { 0, 90.f, 1, -90.f }, { 1, -90.f, 0, 90.f }, { 1, -90.f, 1, -90.f }, { 0, 60.f, 0, 60.f }, { 0, 90.f, 0, 50.f },
            { 1, -60.f, 0, 120.f }, { 0, 90.f, 2, 180.f }, { 0, 90.f, 2, -150.f }, { 2, 180.f, 0, 90.f }, { 2, 180.f, 1, -90.f },
            { 2, -150.f, 2, 180.f }, { 2, 170.f, 2, 150.f }, { 3, 180.f, 1, -90.f } };
        FTwo T2, Untold;
        float Over2 = 0.f;
        for (float Hz : { 30.f, 60.f, 120.f })
            for (const FPair& P : Pairs)
            {
                const FTwo R = Two(P.A, P.SnapA, P.B, P.SnapB, Hz, true);
                T2.Off = std::fmax(T2.Off, R.Off); T2.Against = std::fmax(T2.Against, R.Against); T2.Cut = std::fmax(T2.Cut, R.Cut);
                T2.End = std::fmax(T2.End, std::fabs(R.End)); T2.HipsEnd = std::fmax(T2.HipsEnd, std::fabs(R.HipsEnd));
                Over2 = std::fmax(Over2, R.Travel - R.Need);
                const FTwo N = Two(P.A, P.SnapA, P.B, P.SnapB, Hz, false);
                Untold.Off = std::fmax(Untold.Off, N.Off); Untold.Against = std::fmax(Untold.Against, N.Against);
            }
        std::printf("  a turn begun as another ends: the body %.3f off the second clip's curve at worst, %.2f through the cut, %.3f against the turn, %.2f degrees more travelled than the turn needs (not told which play of the clip it is: %.0f off, %.0f against)\n",
                    T2.Off, T2.Cut, T2.Against, Over2, Untold.Off, Untold.Against);
        Check(T2.Off < 0.05f && T2.Against < 0.05f && Over2 < 0.05f,
              "a turn that follows a turn: the body turns once more, by the second snap's own angle, never the wrong way first");
        Check(T2.Cut < 30.f && T2.End < 1e-3f && T2.HipsEnd < 1e-3f, "...standing where it stood through the second cut, and ending on the facing");
        Check(Untold.Off > 40.f && Untold.Against > 40.f, "...which takes the crossfade's serial: the same turns with no serial handed over are what the fault was");
        // the engine's own line, by its text (nobody can compile it): UpdateTurn hands that serial over
        Check(Slurp("Source/SaudFighter/Combat/SaudMotionAnimInstance.cpp").find("TurnClip, ClipStartYaw, ClipLeft, bNewLook, Fade.Serial);") != std::string::npos,
              "the anim instance hands TurnStep the crossfade's serial (read from its text, not run)");
        // a clip whose turn is not known is handled as it always was: the whole lag out through the cut
        const FRun Old = Run(L90, 90.f, 60.f, false, 0);
        Check(Old.End < 1e-3f && Old.HipsEnd == 0.f, "a turn clip whose own turn is not known still clears the whole lag");
    }
    {
        // the feet keep their world anchors as the facing snaps under a turn clip
        Man M; M.Run(0.5f);
        const FVector A0 = M.St.Hold[0].Anchor, A1 = M.St.Hold[1].Anchor, B0 = M.BallW(0), B1 = M.BallW(1);
        M.In.Mesh = At(FVector::ZeroVector, 90.f);
        for (int S = 0; S < 2; ++S)
        {
            FFootIn& F = M.In.Foot[S];
            F.Ball = Rotate(F.Ball, -Pi / 2.f); F.Ankle = Rotate(F.Ankle, -Pi / 2.f); F.Hip = Rotate(F.Hip, -Pi / 2.f);
            F.ToeDir = Rotate(F.ToeDir, -Pi / 2.f); F.FootFwd = Rotate(F.FootFwd, -Pi / 2.f);
        }
        M.Run(0.1f);
        Check(M.St.Hold[0].bHeld && M.St.Hold[1].bHeld && Flat(M.St.Hold[0].Anchor - A0) < 1e-3f && Flat(M.St.Hold[1].Anchor - A1) < 1e-3f
              && Flat(M.BallW(0) - B0) < 0.05f && Flat(M.BallW(1) - B1) < 0.05f,
              "the facing snapped under a turn clip, the feet keep their world anchors");
    }

    // ---- feet through a stop: the standing foot holds until the last swing has landed
    {
        bool Held = true, Landed = false; float Slide = 0.f;
        for (int K = 0; K < 2; ++K)
        {
            Man M; M.In.Down[0] = 1.f; M.In.Down[1] = 0.f;
            M.In.Foot[1].Ball.Z += 8.f; M.In.Foot[1].Ankle.Z += 8.f;     // the right foot in its swing
            M.Run(0.3f);
            const FVector B0 = M.BallW(0);
            M.In.bStopping = K == 0;
            bool H = true;
            float X = 0.f;
            for (int I = 1; I <= 18; ++I)
            {
                const float W = SmoothStep(I / 12.f);                 // the guard's weight over the 0.20 s settle
                X += 100.f * (1.f - W) / 60.f;                        // and he slows to a stand
                M.In.Mesh = At(FVector(X, 0.f, 0.f), 0.f);
                M.In.Down[0] = W;                                     // the walk fading out lifts the standing foot
                M.In.Down[1] = W;                                     // the guard has the swing foot down
                M.In.Foot[1].Ball.Z = 2.4f + 8.f * (1.f - W); M.In.Foot[1].Ankle.Z = 8.f + 8.f * (1.f - W);
                M.Step(1.f / 60.f);
                if (!M.St.Hold[0].bHeld) H = false;
                if (K == 0) Slide = std::fmax(Slide, Flat(M.BallW(0) - B0));
            }
            if (K == 0) { Held = H; Landed = M.St.Hold[1].bHeld; }
            else Check(!H, "(without the stop's rule the standing foot is let go as the walk lifts it)");
        }
        std::printf("  a stop: the standing foot slid %.3f cm while the last swing landed\n", Slide);
        Check(Held && Landed && Slide < 0.05f, "a walk stopping into his guard: the standing foot holds until the last swing lands, no slide");
        // which crossfades are stops: a measured walk fading under a measured stand
        const SaudPlants::FClip* Plants[3] = { SaudPlants::Find("A_Saud_Walk_Fwd"), SaudPlants::Find("A_Saud_Guard"), nullptr };
        FCrossfade X; X.Num = 2;
        X.Layers[0].Clip = 1; X.Layers[0].bLoop = true; X.Layers[0].Weight = 0.4f;
        X.Layers[1].Clip = 0; X.Layers[1].bLoop = true; X.Layers[1].Weight = 0.6f;
        const bool Stop = Plants[0] && Plants[1] && Stopping(X, Plants, 3);
        X.Layers[0].Clip = 0; X.Layers[1].Clip = 1;
        const bool Start = Stopping(X, Plants, 3);
        X.Layers[0].Clip = 2; X.Layers[1].Clip = 0;
        const bool Unknown = Stopping(X, Plants, 3);
        X.Layers[0].Clip = 0; X.Layers[1].Clip = 0;
        const bool WalkToWalk = Stopping(X, Plants, 3);
        X.Num = 1; X.Layers[0].Clip = 1;
        Check(Stop && !Start && !Unknown && !WalkToWalk && !Stopping(X, Plants, 3),
              "a stop is a measured walk fading under a measured stand; a start, a walk into a walk, an unmeasured clip or one clip is not");
    }

    // ---- kerbs at a run: 5, 10 and 15 cm absorbed at 341 cm/s, at 30 and 60 Hz
    {
        int Popped = 0, Jerks = 0;
        for (float Hz : { 30.f, 60.f })
            for (float H : { 5.f, 10.f, 15.f })
            {
                Man M; M.In.bHold = false; M.In.Velocity = FVector(341.f, 0.f, 0.f);
                const float Edge = 150.f;
                M.Height = [=](float X, float) { return X > Edge ? H : 0.f; };
                float Prev = 0.f, StepJump = 0.f, After = 0.f;
                bool Was = false;
                const int N = (int)std::lround(1.2f * Hz);
                for (int I = 0; I <= N; ++I)
                {
                    const float X = 341.f * I / Hz;
                    const bool Up = X > Edge - 20.f;                 // the capsule's edge meets the kerb: it steps up in one frame
                    M.In.Mesh = At(FVector(X, 0.f, Up ? H : 0.f), 0.f);
                    M.Step(1.f / Hz);
                    const float Body = (float)(M.In.Mesh.Origin.Z + M.Plan.Pelvis.Z);
                    if (I > 0 && Up && !Was) StepJump = M.St.Absorbed != 0.f ? std::fabs(Body - Prev) : 99.f;
                    else if (I > 0 && Was) After = std::fmax(After, std::fabs(Body - Prev));
                    Was = Up; Prev = Body;
                }
                std::printf("  %.0f Hz, a %.0f cm kerb at 341 cm/s: the body moves %.2f cm the frame it is climbed, %.2f at most a frame after\n", Hz, H, StepJump, After);
                if (StepJump > 0.25f * H) ++Popped;
                if (After > 0.5f * H) ++Jerks;
            }
        Check(Popped == 0, "a 5, 10 or 15 cm kerb climbed at a run (341 cm/s) is absorbed, at 30 and 60 Hz: the body does not pop up with the capsule");
        Check(Jerks == 0, "...and the body rises onto it over frames, never in one");
    }
    {
        Check(!SteppedCapsule(FVector(5.68f, 0.f, 5.f)) && !SteppedCapsule(FVector(11.37f, 0.f, 10.f)),
              "(with nothing known of the ground, a 5 cm kerb at 60 Hz or 10 at 30 Hz rises less than a walkable slope: the grade is needed)");
        const float T20 = std::tan(20.f * Pi / 180.f);
        Check(SteppedCapsule(FVector(5.68f, 0.f, 5.f), true, 0.f) && SteppedCapsule(FVector(11.37f, 0.f, 5.f), true, 0.f)
              && SteppedCapsule(FVector(11.37f, 0.f, -5.f), true, 0.f)
              && !SteppedCapsule(FVector(11.37f, 0.f, 11.37f * T20), true, T20) && !SteppedCapsule(FVector(5.68f, 0.f, -5.68f * T20), true, -T20)
              && SteppedCapsule(FVector(11.37f, 0.f, 11.37f * T20 + 5.f), true, T20) && SteppedCapsule(FVector(5.68f, 0.f, 11.36f), true, 2.f),
              "against the ground's own grade, a kerb is a step and a ramp is not, up or down, at a run; no grade is steeper than the slope limit");
        // the grade the feet's traces find
        Man M;
        const FVector N(-std::sin(20.f * Pi / 180.f), 0.f, std::cos(20.f * Pi / 180.f));
        M.Normal = [=](float, float) { return N; };
        M.Trace(1.f / 60.f, true);
        float Gr = 0.f, Gb = 0.f, Gn = 0.f;
        const bool A = GroundGrade(M.In, FVector(10.f, 0.f, 0.f), Gr), B = GroundGrade(M.In, FVector(-10.f, 0.f, 0.f), Gb);
        M.Hit = [](float, float) { return false; }; M.Trace(1.f / 60.f, true);
        const bool C = GroundGrade(M.In, FVector(10.f, 0.f, 0.f), Gn);
        Check(A && B && !C && Near(Gr, T20, 1e-3f) && Near(Gb, -T20, 1e-3f), "the ground's grade along the move, from the feet's traces: up a 20 degree ramp 0.36, down it -0.36, none with no ground");
    }
    {
        // a ramp climbed at a run is not taken for kerbs
        int Absorbed = 0;
        for (float Hz : { 30.f, 60.f })
        {
            Man M; M.In.bHold = false; M.In.Velocity = FVector(341.f, 0.f, 0.f);
            const float T = std::tan(20.f * Pi / 180.f), X0 = 100.f;
            const FVector Nr(-std::sin(20.f * Pi / 180.f), 0.f, std::cos(20.f * Pi / 180.f));
            M.Height = [=](float X, float) { return X > X0 ? (X - X0) * T : 0.f; };
            M.Normal = [=](float X, float) { return X > X0 ? Nr : FVector::UpVector; };
            const int N = (int)std::lround(1.2f * Hz);
            for (int I = 0; I <= N; ++I)
            {
                const float X = 341.f * I / Hz;
                M.In.Mesh = At(FVector(X, 0.f, X > X0 ? (X - X0) * T : 0.f), 0.f);
                M.Step(1.f / Hz);
                if (X > X0 + 60.f && M.St.Absorbed != 0.f) ++Absorbed;
            }
        }
        Check(Absorbed == 0, "a 20 degree ramp run up at 341 cm/s is a slope, not a stair of kerbs, at 30 and 60 Hz");
    }

    // ---- traces where the foot will be: last drawn + its velocity x dt
    {
        float Worst = 0.f, Planted = 0.f, Behind = 0.f;
        for (float Hz : { 30.f, 60.f })
        {
            Man M; M.In.bHold = false;
            M.In.Foot[0].Ball.Z += 20.f; M.In.Foot[0].Ankle.Z += 20.f;          // the lead in its swing
            M.Run(0.2f, Hz);
            for (int I = 0; I < (int)(0.3f * Hz); ++I)
            {
                M.In.Foot[0].Ball.X += 600.f / Hz; M.In.Foot[0].Ankle.X += 600.f / Hz;   // a run's swing: 600 cm/s
                M.Step(1.f / Hz);
                if (I > 1) Worst = std::fmax(Worst, Flat(M.TracedBall[0] - M.BallW(0)));
                Planted = std::fmax(Planted, Flat(M.TracedBall[1] - M.BallW(1)));
                Behind = std::fmax(Behind, 600.f / Hz);
            }
        }
        std::printf("  a swing at 600 cm/s is traced %.3f cm from where it is drawn (last frame's point would be %.1f behind)\n", Worst, Behind);
        Check(Worst < 0.5f && Planted < 0.01f, "a foot is traced where it will be this frame: a swing at a run not a frame behind, a planted foot where it stands");
        FFootTrack T; T.Push(FVector::ZeroVector, 1.f / 60.f); T.Push(FVector(1e5f, 0.f, 0.f), 1.f / 60.f);
        FFootTrack F; F.Push(FVector(5.f, 0.f, 0.f), 1.f / 60.f); F.Push(FVector(10.f, 0.f, 0.f), 1.f / 60.f); const FVector V = F.Velocity; F.Push(FVector(10.f, 0.f, 0.f), 0.f);
        Check(T.Velocity.Size() <= TraceLeadMaxSpeed + 1e-3f && Near((float)V.X, 300.f, 1e-2f) && Near((float)F.Velocity.X, 300.f, 1e-2f),
              "a trace never leads by more than TraceLeadMaxSpeed, and the freeze keeps the foot's velocity");
    }

    // ---- the hand-back and the shuffle at the man's own swing (the Monkey's: 0.033 and 0.085 s)
    {
        Man M; M.In.Down[0] = M.In.Down[1] = 1.f; M.Run(0.3f);
        const SaudPlants::FClip* Walk = SaudPlants::Find("A_Monkey_Walk_Fwd");
        M.In.ReleaseSeconds = Walk ? ReleaseFor(Walk) : ReleaseSeconds;
        M.In.StepSeconds = ShuffleFor("Monkey");
        M.In.Down[0] = 0.f;
        int Frames = 0;
        M.Step(1.f / 60.f);
        while (M.St.Hold[0].Progress < 1.f && Frames < 60) { M.Step(1.f / 60.f); ++Frames; }
        Man D; D.In.StepSeconds = ShuffleFor("Monkey"); D.Run(0.5f);
        D.In.Foot[1].Ball.X += 20.f; D.In.Foot[1].Ankle.X += 20.f;        // carried 20 cm off: a shuffle
        D.Step(1.f / 60.f);
        int Shuffle = 0;
        while (!D.St.Hold[1].bHeld && Shuffle < 60) { D.Step(1.f / 60.f); ++Shuffle; }
        std::printf("  the Monkey's walk hands a foot back in %d frames at 60 Hz; his shuffle takes %d\n", Frames + 1, Shuffle + 1);
        Check(Walk && Frames + 1 <= 3 && Shuffle + 1 <= 8 && Shuffle + 1 >= 5,
              "a foot is handed back and a shuffle stepped in the man's own time: the Monkey's 0.033 s and 0.085 s");
    }

    // ---- a pivot hands over into its run at the run's own frame
    {
        FCrossfade X;
        X.Play(7, 0.467f, false, false, 0.f, false);                         // Pivot_180, 14 frames
        X.Advance(0.45f);                                                    // the steer's hold ends
        X.Play(8, 0.567f, true, false, 0.15f, false, 0.f, 13.f / 17.f);       // Run_Fwd, 17 frames
        const float AtCut = X.Layers[0].Time;
        X.Advance(0.467f - 0.45f);
        std::printf("  the pivot's run comes in at %.3f s and is at %.3f s as the pivot's last frame plays (wants %.3f)\n", AtCut, X.Layers[0].Time, 0.567f * 13.f / 17.f);
        Check(Near(X.Layers[0].Time, 0.567f * 13.f / 17.f, 1e-3f), "a pivot's run comes in so it meets the run's frame as the pivot ends");
        FCrossfade M;
        M.Play(1, 0.6f, true, false, 0.f, false);
        M.Advance(0.12f);                                                     // a fifth of its cycle
        M.Play(2, 0.6f, true, false, 0.15f, true, 0.5f);                       // into Run_Right: its right foot first
        FCrossfade N;
        N.Play(1, 0.6f, true, false, 0.f, false); N.Advance(0.42f);
        N.Play(2, 0.6f, true, false, 0.15f, true, -0.5f);
        Check(Near(M.Layers[0].Time, 0.42f, 1e-4f) && Near(N.Layers[0].Time, 0.12f, 1e-4f), "a matched cut shifts by the feet's own phase, round the cycle either way");
    }

    // ---- the pelvis drops faster at speed: a run downhill keeps its legs bent
    {
        float Share[2][2], Rise[2];
        for (int H = 0; H < 2; ++H)
        {
            const float Hz = H ? 60.f : 30.f;
            for (int K = 0; K < 2; ++K)
            {
                Man M; M.In.Velocity = FVector(K ? 341.f : 0.f, 0.f, 0.f);
                M.Run(1.f, Hz);
                M.Height = [](float, float) { return -12.f; };
                M.Run(0.1f, Hz);
                Share[H][K] = (float)(M.Plan.Pelvis.Z / -12.f);
                if (K) { M.Run(1.f, Hz); M.Height = [](float, float) { return 0.f; }; M.Run(0.1f, Hz); Rise[H] = 1.f - (float)(M.Plan.Pelvis.Z / -12.f); }
            }
        }
        std::printf("  the hips' drop to a foot 12 cm down after 0.1 s: standing %.2f, running %.2f (30 Hz %.2f / %.2f)\n", Share[1][0], Share[1][1], Share[0][0], Share[0][1]);
        Check(Share[1][0] > 0.65f && Share[1][0] < 0.75f && Near(Share[0][0], Share[1][0], 0.02f), "standing the hips drop at their own rate (12/s)");
        Check(Share[1][1] >= 0.95f && Share[0][1] >= 0.95f, "at a run they drop to a lower foot three times as fast: 95 % in 0.1 s at 341 cm/s, at 30 and 60 Hz");
        Check(Rise[1] > 0.6f && Rise[1] < 0.75f && Rise[0] > 0.6f && Rise[0] < 0.75f, "...and come back up unhurried, at a run as standing");
    }
}

int main()
{
    Solve(); Feet(); Held(); GroundTwo(); Stride(); Hands(); Contact(); Head(); Body(); Crossfade(); Plants(); Edges(); BigMan(); Loco();
    std::printf(Fails ? "\n%d FAILED\n" : "\nall IK checks passed\n", Fails);
    return Fails ? 1 : 0;
}
