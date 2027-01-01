#pragma once

/**
 * What a press throws, and at whom -- with no engine in it.
 *
 * Asked 2027-01-01 (Riyadh) as "improve fighting 3d", settled as: smooth
 * combos, aim with the stick, enemy round kicks and new moves. This header is
 * the first, second and fourth; the round kicks are clips
 * (build_motion.ROUND_SETS).
 *
 *   KEPT PRESSES  A punch or kick pressed while he is still swinging was
 *                 thrown away. It is kept and thrown the moment he is free; a
 *                 later press replaces it; a blow, a fall or a dash drops it.
 *   AIM           With the stick pushed, the strike goes to the man it points
 *                 at (60 degrees either side, 4 m at the most); at rest, or
 *                 with nobody that way, the nearest man, as before. A kept
 *                 press keeps the stick as it was when pressed.
 *   PUNCH         jab, cross, hook, uppercut, while presses stay inside the
 *                 combo window. Under ClinchCm the press is an elbow.
 *   KICK          the round kick; under KneeCm a knee. The first kick right
 *                 after a punch is the low kick, and then the knee only under
 *                 ClinchCm.
 */

#if defined(SAUD_HARNESS)
	#include "HarnessTypes.h"
#else
	#include "CoreMinimal.h"
#endif

#include "SaudArena.h"
#include "SaudSteer.h"

namespace SaudStrikes
{
	enum class EPress : unsigned char { None, Punch, Kick };

	/** His moves, by their DT_Attacks rows (the finisher is not chosen here). */
	enum class EMove : unsigned char { Jab, Cross, Hook, Uppercut, Elbow, Kick, LowKick, Knee };

	inline const char* RowName(EMove Move)
	{
		switch (Move)
		{
			case EMove::Jab:      return "Jab";
			case EMove::Cross:    return "Cross";
			case EMove::Hook:     return "Hook";
			case EMove::Uppercut: return "Uppercut";
			case EMove::Elbow:    return "Elbow";
			case EMove::Kick:     return "Kick";
			case EMove::LowKick:  return "LowKick";
			case EMove::Knee:     return "Knee";
		}
		return "Jab";
	}

	// ------------------------------------------------------------- the chain
	constexpr float ClinchCm = 90.f;	// a punch this close is an elbow
	constexpr float KneeCm = 120.f;		// a kick this close is a knee

	struct FChain
	{
		int Step = 0;				// the punch thrown last: 0 jab .. 3 uppercut
		float Window = 0.f;			// seconds left for the next press to follow it
		bool bLowNext = false;		// a punch since the last kick: the next kick, in time, is low
	};

	inline void Tick(FChain& Chain, float Dt)
	{
		Chain.Window = FMath::Max(0.f, Chain.Window - Dt);
	}

	/** A punch at a man Distance away (cm, flat); WindowSeconds is the combo window. */
	inline EMove Punch(FChain& Chain, float Distance, float WindowSeconds)
	{
		static const EMove Punches[] = { EMove::Jab, EMove::Cross, EMove::Hook, EMove::Uppercut };
		Chain.Step = Chain.Window > 0.f ? (Chain.Step + 1) % 4 : 0;
		Chain.Window = WindowSeconds;
		Chain.bLowNext = true;
		return Distance < ClinchCm ? EMove::Elbow : Punches[Chain.Step];
	}

	/** A kick at a man Distance away. The punches' chain runs on through it. */
	inline EMove Kick(FChain& Chain, float Distance)
	{
		const bool bAfterPunch = Chain.bLowNext && Chain.Window > 0.f;
		Chain.bLowNext = false;
		if (Distance < (bAfterPunch ? ClinchCm : KneeCm))
		{
			return EMove::Knee;
		}
		return bAfterPunch ? EMove::LowKick : EMove::Kick;
	}

	// ------------------------------------------------------- the kept press
	/** What his body allows: free (idle, walking, guarding), swinging (an
	    attack running), or neither (hit, down, dashing, dead). */
	enum class EBody : unsigned char { Free, Swinging, Unable };
	enum class EDo : unsigned char { Throw, Keep, Wait, Ignore, Drop };

	struct FKept
	{
		EPress Press = EPress::None;
		FVector Stick = FVector::ZeroVector;	// the stick, in the world, when pressed
	};

	/** A new press: thrown, kept for after this swing, or nothing. */
	inline EDo OnPress(EBody Body)
	{
		return Body == EBody::Free ? EDo::Throw : Body == EBody::Swinging ? EDo::Keep : EDo::Ignore;
	}

	/** Each frame: what becomes of a press that is kept. */
	inline EDo OnTick(const FKept& Kept, EBody Body)
	{
		if (Kept.Press == EPress::None)
		{
			return EDo::Wait;
		}
		return Body == EBody::Free ? EDo::Throw : Body == EBody::Swinging ? EDo::Wait : EDo::Drop;
	}

	// ---------------------------------------------------------------- the aim
	constexpr float AimConeCos = 0.5f;		// 60 degrees either side of the stick
	constexpr float AimCm = 400.f;			// a man further off than this is not aimed at
	constexpr float AimCmPerDegree = 3.f;	// 10 degrees nearer the stick beats 30 cm nearer him

	/**
	 * The man the stick points at: an index into Men, or -1 where the stick is
	 * at rest or nobody is that way (the caller takes the nearest).
	 */
	inline int AimAt(const FVector& Me, const FVector& Stick, const FVector* Men, int Count)
	{
		const FVector Flat = SaudArena::FlatVector(Stick);
		if (Flat.X * Flat.X + Flat.Y * Flat.Y <= SaudSteer::PushedSq)
		{
			return -1;
		}
		const FVector Way = Flat.GetSafeNormal();
		int Best = -1;
		float BestScore = 0.f;
		for (int I = 0; I < Count; ++I)
		{
			const FVector To = SaudArena::FlatVector(Men[I] - Me);
			const float Distance = SaudArena::Flat(To);
			if (Distance > AimCm)
			{
				continue;
			}
			// A man he stands inside of is every way at once.
			const float Cos = Distance > 1.f ? static_cast<float>(FVector::DotProduct(To, Way)) / Distance : 1.f;
			if (Cos < AimConeCos)
			{
				continue;
			}
			const float Score = Distance + AimCmPerDegree * FMath::RadiansToDegrees(FMath::Acos(Cos));
			if (Best < 0 || Score < BestScore)
			{
				Best = I;
				BestScore = Score;
			}
		}
		return Best;
	}
}
