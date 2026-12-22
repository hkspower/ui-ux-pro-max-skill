#pragma once
/**
 * The repair kit's rule, with no engine in it: how much health a kit gives
 * back, how many he can carry, when one may be picked up and when one may be
 * used. Checked by Tools/harness/tests/repair.cpp.
 *
 * Unreal-only: the browser build has no repair kit, so there is no browser
 * number to match. A third of full health is the author's; the most he can
 * carry (3) is chosen here.
 */
#include <algorithm>

namespace SaudRepair
{
	/** The most kits he can carry. */
	constexpr int MaxCarried = 3;

	/** The health a kit gives back: a third of full health. */
	inline float Amount(float MaxHealth)
	{
		return MaxHealth / 3.f;
	}

	/** Health after a kit: current plus the amount, never over full health, never under current. */
	inline float Heal(float Current, float MaxHealth)
	{
		return std::min(MaxHealth, Current + Amount(MaxHealth));
	}

	/** A count from outside (a travel option), held to what he can carry. */
	inline int HoldCount(int Count)
	{
		return std::max(0, std::min(MaxCarried, Count));
	}

	/** Whether a kit on the ground is taken: he is alive and has room. With no
	    room it stays where it is. */
	inline bool CanPickUp(int Carried, bool bAlive)
	{
		return bAlive && Carried < MaxCarried;
	}

	/** Whether the button uses one: he has one, is alive, is free to act (not
	    mid-blow, hurt or on the floor) and is hurt at all, so none is wasted. */
	inline bool CanUse(int Carried, bool bAlive, bool bBusy, float Current, float MaxHealth)
	{
		return Carried > 0 && bAlive && !bBusy && Current < MaxHealth;
	}
}
