#pragma once

/**
 * The IK view in the look's own picture -- the names, the states and the
 * ring's numbers, with no engine in it.
 *
 * Asked 2026-12-16 (Riyadh) as "make shader IK", settled as option 1: the
 * IK view (saud.ik.Show, SaudIKDebug.h) drew its marks with the engine's
 * debug lines and spheres, which a shipping build compiles out and which
 * belong to no look. This is the same information drawn by the look
 * instead: a ring on each of the player's feet, in M_Anime_Frame
 * (Tools/look/anime_look.py hlsl_ikview(), step 9), in the debug view's
 * own green and yellow (anime_look.py LOOK IK_HELD / IK_FREE), inked.
 *
 *   saud.ik.View 0   off (the default)
 *   saud.ik.View 1   a ring on each of the player's feet
 *
 * A foot HELD where it was planted is a green ring with a dot in its
 * middle; a foot FREE (swinging, or handed back to the clip) is a hollow
 * yellow ring; a foot not drawn has none. Every ring has an ink line either
 * side of it, so it reads on any ground.
 *
 * This file is the contract between USaudLookSubsystem (which projects the
 * feet and writes MPC_Anime) and M_Anime_Frame (which reads it);
 * anime_look.py's _check_names holds the names and the ring numbers to it.
 * The feet are the first marks: the hands (the strike's mark) would be
 * further marks in the same list.
 *
 * Header of free functions and plain structs, like SaudFire.h, so
 * Tools/harness builds it with g++ and checks it (tests/ikview.cpp).
 */

#if defined(SAUD_HARNESS)
	#include "HarnessTypes.h"
	#ifndef SAUD_TEXT
		#define SAUD_TEXT(s) s
	#endif
#else
	#include "CoreMinimal.h"
	#ifndef SAUD_TEXT
		#define SAUD_TEXT(s) TEXT(s)
	#endif
#endif

namespace SaudIKView
{
#if defined(SAUD_HARNESS)
	using SaudChar = char;
#else
	using SaudChar = TCHAR;
#endif

	/** The marks drawn: the feet, 0 the left and 1 the right. */
	constexpr int Marks = 2;

	/** What a mark says; written as its number (IKState). */
	enum class EState : unsigned char { Off = 0, Free = 1, Held = 2 };

	inline float StateValue(EState S) { return static_cast<float>(static_cast<int>(S)); }

	/** A foot's state: none when it is not drawn this frame, Held while it is
	    held where it was planted, else Free (swinging, or handed back to the
	    clip). Mirrors SaudIKDebug's green and yellow feet. */
	inline EState StateOf(bool bDrawn, bool bHeld)
	{
		return !bDrawn ? EState::Off : (bHeld ? EState::Held : EState::Free);
	}

	// ----------------------------------------------- the ring, in figure pixels
	// The look's own numbers (anime_look.py LOOK IK_*), in the browser's figure
	// pixels at the foot's distance: IKScale is how big one of them is there, as
	// a share of the viewport's height (Project(), as the fire's FireScale is).
	constexpr float RingPx = 18.f;        // the ring's outer radius
	constexpr float RingWidthPx = 4.f;    // its width, inward
	constexpr float InkPx = 1.6f;         // the ink line either side of it
	constexpr float DotPx = 4.f;          // a held foot's dot

	// ------------------------------------------------------------ the names
	/** MPC_Anime's IK-view parameters, written by USaudLookSubsystem and read
	    by M_Anime_Frame. Positions are fractions of the viewport (Y down). */
	namespace Param
	{
		constexpr const SaudChar* View = SAUD_TEXT("IKView");        // 0: off, 1: the rings
		constexpr const SaudChar* Scale = SAUD_TEXT("IKScale");      // one figure px there, a share of the height
		constexpr const SaudChar* X[Marks] = { SAUD_TEXT("IKX0"), SAUD_TEXT("IKX1") };
		constexpr const SaudChar* Y[Marks] = { SAUD_TEXT("IKY0"), SAUD_TEXT("IKY1") };
		constexpr const SaudChar* State[Marks] = { SAUD_TEXT("IKState0"), SAUD_TEXT("IKState1") };
	}
}
