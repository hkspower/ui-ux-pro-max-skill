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
	std::printf(Fails ? "repair: %d failed\n" : "repair: all checks passed\n", Fails);
	return Fails ? 1 : 0;
}
