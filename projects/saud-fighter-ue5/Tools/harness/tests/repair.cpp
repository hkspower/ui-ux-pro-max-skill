/**
 * The repair kit's rule, executed: a kit adds a third of full health, stops at
 * full, and never takes health away. Checked against SaudRepair.h.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudRepair.h"

#include <cstdio>
#include <cmath>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
	if (!Ok) { std::printf("FAIL: %s\n", What); ++Fails; }
}

int main()
{
	const float Max = 46.f;
	Check(std::fabs(SaudRepair::Amount(Max) - 15.333f) < 0.01f, "a kit gives a third of full health");
	Check(std::fabs(SaudRepair::Heal(20.f, Max) - 35.333f) < 0.01f, "a kit adds to what is left");
	Check(SaudRepair::Heal(40.f, Max) == Max, "a kit stops at full health");
	Check(SaudRepair::Heal(Max, Max) == Max, "a kit at full health stays at full");
	Check(SaudRepair::Heal(0.f, Max) > 0.f, "a kit revives nothing but adds from zero");
	Check(SaudRepair::Heal(10.f, Max) >= 10.f, "a kit never takes health away");

	// carrying and using
	using namespace SaudRepair;
	Check(MaxCarried == 3, "he carries three at most");
	Check(CanPickUp(0, true) && CanPickUp(2, true) && !CanPickUp(3, true), "he takes a kit until he has three; a fourth stays on the ground");
	Check(!CanPickUp(0, false), "a dead man takes nothing");
	Check(CanUse(1, true, false, 20.f, Max), "one carried, hurt and free: it is used");
	Check(!CanUse(0, true, false, 20.f, Max), "none carried: nothing");
	Check(!CanUse(1, true, false, Max, Max), "at full health none is wasted");
	Check(!CanUse(1, true, true, 20.f, Max), "not mid-blow, hurt or on the floor");
	Check(!CanUse(1, false, false, 0.f, Max), "a dead man is not brought back");
	Check(HoldCount(-2) == 0 && HoldCount(2) == 2 && HoldCount(99) == 3, "a count from outside is held to 0..3");
	std::printf(Fails ? "repair: %d failed\n" : "repair: all checks passed\n", Fails);
	return Fails ? 1 : 0;
}
