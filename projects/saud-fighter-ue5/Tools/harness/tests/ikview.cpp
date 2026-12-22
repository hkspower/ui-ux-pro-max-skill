/**
 * The IK view's contract, executed: which state a foot reports (none when it
 * is not drawn, held while held, free otherwise), that the states are the
 * numbers the shader reads (0, 1, 2), that every parameter name is its own
 * (a clash would make two feet share a mark), and the ring's numbers. The
 * names and the ring's numbers are held to anime_look.py from that side.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudIKView.h"

#include <cstdio>
#include <cstring>
#include <set>
#include <string>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}

int main()
{
    using namespace SaudIKView;

    Check(Marks == 2, "a mark for each foot");
    Check(StateValue(EState::Off) == 0.f && StateValue(EState::Free) == 1.f && StateValue(EState::Held) == 2.f,
          "the states are the numbers the shader reads: 0 none, 1 free, 2 held");
    Check(StateOf(false, false) == EState::Off && StateOf(false, true) == EState::Off,
          "a foot not drawn has no mark, held or not");
    Check(StateOf(true, true) == EState::Held, "a drawn foot held where it was planted is held");
    Check(StateOf(true, false) == EState::Free, "a drawn foot not held is free");

    std::set<std::string> Names;
    Names.insert(Param::View);
    Names.insert(Param::Scale);
    for (int S = 0; S < Marks; ++S)
    {
        Names.insert(Param::X[S]);
        Names.insert(Param::Y[S]);
        Names.insert(Param::State[S]);
    }
    Check(Names.size() == static_cast<size_t>(2 + 3 * Marks), "every parameter has a name of its own");
    Check(std::strcmp(Param::View, "IKView") == 0 && std::strcmp(Param::State[1], "IKState1") == 0,
          "parameter names (anime_look.py checks the other side)");

    Check(RingWidthPx > 0.f && RingWidthPx < RingPx, "the ring has a width and a hollow");
    Check(DotPx < RingPx - RingWidthPx - InkPx, "a held foot's dot clears the ring's inner ink");
    Check(InkPx == 0.f, "the ring has no ink line");

    if (Fails) { std::printf("%d ikview check(s) failed\n", Fails); return 1; }
    std::printf("all ikview checks passed\n");
    return 0;
}
