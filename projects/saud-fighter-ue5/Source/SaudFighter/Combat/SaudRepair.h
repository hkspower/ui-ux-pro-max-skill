#pragma once
/**
 * The repair kit's rule, with no engine in it: how much health a kit gives back
 * and where it stops. Checked by Tools/harness/tests/repair.cpp.
 *
 * The amount is one third of the player's full health (46 -> 15). This is a
 * value chosen for the Unreal build only; the browser build has no repair kit,
 * so there is no browser number to match.
 */
#include <algorithm>

namespace SaudRepair
{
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
}
