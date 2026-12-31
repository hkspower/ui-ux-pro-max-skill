#pragma once

/**
 * The final mix -- how far the music steps back under a big hit, and what
 * keeps the whole of it under full scale -- with no engine in it.
 *
 * Asked 2026-12-22 (Riyadh) as "improve game master sound", settled as the
 * full master. How loud each sound is belongs to Tools/audio/master.py and
 * DT_Sounds.csv; this is the half that can only happen while the game runs,
 * and USaudAudioSubsystem runs it:
 *
 *  - THE DIP. A row's MusicDip is how many dB the music gives way when that
 *    cue plays. The six big hits have one and nothing else does. The music is
 *    down in 40 ms, stays down until a tenth of a second past the hit's own
 *    loudest moment (its Lead) and comes back at an even rate, so the ear
 *    gets the hit and not a hole in the music. Two at once are the deeper of
 *    the two, never the sum: a flurry of heavy hits holds the music 3 dB
 *    down and no further.
 *  - THE LIMITER. One, on everything, last of all. Hits land on top of each
 *    other and on the music, and in the test fight (Tools/audio/mix.py) that
 *    goes up to 2 dB over full scale, in moments too short to hear as loud.
 *    A sound card cuts them off flat, which is a crackle; the limiter turns
 *    those moments down instead, and leaves the rest of the fight alone.
 *
 * Header of free functions and plain structs, like SaudFeel.h, so
 * Tools/harness builds it with g++ and checks it (tests/mix.cpp).
 * Tools/audio/mix.py reads its numbers out of this file.
 */

#if defined(SAUD_HARNESS)
	#include "HarnessTypes.h"
#else
	#include "CoreMinimal.h"
#endif

namespace SaudMix
{
	// -------------------------------------------------------------- the dip
	/** As fast as a hit is heard: since 2026-12-31 the hit sounds start at
	    the contact, and the music has to be out of the way by then (it was
	    40 ms, when they came 25-45 ms late). */
	constexpr float DipAttackSeconds = 0.015f;
	/** Past the hit's Lead: the body of a hit, after its crack. */
	constexpr float DipHoldSeconds = 0.100f;
	/** The way back, in dB a second: 3 dB in 0.21 s, 8 in 0.57. */
	constexpr float DipReleaseDbPerSecond = 14.f;
	/** The most any row can ask for, so a slip in the table (80 for 8.0)
	    cannot switch the music off. */
	constexpr float DipMaxDb = 9.f;

	/** What a volume is multiplied by to sit Db lower. */
	inline float Gain(float Db)
	{
		return FMath::Exp(-Db * 0.115129255f);		// 10 ^ (-Db / 20)
	}

	/** The music's dip. Real seconds throughout: a big hit freezes the game's
	    own clock, which is just when this has to run. */
	struct FDip
	{
		float Db = 0.f;			// how far down the music is now
		float Depth = 0.f;		// how far down it is held
		float Hold = 0.f;		// seconds it is still held there

		/** A cue with a dip has started; Lead is how far into it its loudest
		    moment is. */
		void Hit(float DipDb, float Lead)
		{
			DipDb = FMath::Clamp(DipDb, 0.f, DipMaxDb);
			if (DipDb <= 0.f)
			{
				return;
			}
			Depth = Hold > 0.f ? FMath::Max(Depth, DipDb) : DipDb;
			Hold = FMath::Max(Hold, FMath::Max(Lead, 0.f) + DipHoldSeconds);
		}

		/** Cut where the hold ends, so the music is in the same place at any
		    frame rate. */
		void Tick(float Seconds)
		{
			Seconds = FMath::Max(Seconds, 0.f);
			if (Hold > 0.f)
			{
				const float Held = FMath::Min(Seconds, Hold);
				Db = Db < Depth ? FMath::Min(Depth, Db + Depth / DipAttackSeconds * Held)
				                : FMath::Max(Depth, Db - DipReleaseDbPerSecond * Held);
				Hold -= Held;
				Seconds -= Held;
			}
			if (Hold <= 0.f)
			{
				Db = FMath::Max(0.f, Db - DipReleaseDbPerSecond * Seconds);
			}
		}
	};

	// ---------------------------------------------------------- the limiter
	/** Unreal's dynamics processor on the master submix, as a limiter: what
	    is over the threshold comes out at it. Under full scale by 2 dB and
	    not 1, because a peak gets a little way through while the limiter
	    closes, and a speaker's peaks lie between the samples: measured in the
	    test fight, the highest one comes out at -0.9 dB. */
	constexpr float LimitThresholdDb = -2.f;
	constexpr float LimitKneeDb = 0.f;
	/** A crack is over full scale for a tenth of a millisecond. An attack of
	    1 ms lets it through at up to +1.4 dB; this one, starting 2 ms early,
	    does not. */
	constexpr float LimitAttackMs = 0.1f;
	constexpr float LimitLookAheadMs = 2.f;
	/** Slow enough that the limiter does not flutter inside a low note. */
	constexpr float LimitReleaseMs = 200.f;
}
