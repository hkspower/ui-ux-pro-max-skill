# The load test

What holds up under load, checked without Unreal.

    bash Tools/load/run.sh            a quick run, under a minute; claims no times
    bash Tools/load/run.sh --timed    adds milliseconds; only on a quiet machine

Needs g++ (or CXX=clang++), python3 with numpy and Pillow, and Node 22. Run it
from anywhere. It builds in a temporary folder, starts Tools/api on 127.0.0.1
with its own copy of the balance, and leaves nothing behind. Exit 0: every part
passed. 1: a part failed. 2: a wrong argument, or it was stopped.

## What it measures

- **The fight** (`fight.cpp`): every wave of the prologue, the story and the
  monkey island, by name from Content/Data, with the men beaten before it still
  in the world (nothing takes them away until the map is opened again, so this is
  the story in one sitting); crowds of 13, 28, 48 and 100; and every
  wave at 60, 30, 20, 15 and 10 frames a second, and at 60 with one 0.2 s frame
  each second, counting the blows that got no look for a hit. A wave's frames vary by
  up to 5%, the same way every run. It fails on a NaN, a man out of the arena, a
  broken limit (two swinging, one from behind, the HUD's lists) or a lost blow.
- **The sizes** (`sizes.py`): what each level places, triangles and texture
  memory, from the model and texture files. No size limit is set, so none is
  judged; it fails only when the counter disagrees with a number of the project's
  files and tools, or with itself.
- **The API** (`server.mjs`): 100 and 1000 clients connect, fetch the config,
  are told of a changed number and write and read back saves; then one restart.
  It fails on anything lost or any error.

Attacks, fighters and waves are read from Content/Data, and the constants that
`fight_numbers.py` names from the C++, so retuning one of those is picked up. The
rest, the AI's own timings and the classes' logic, is copied by hand into
`fight.cpp`. When a copied function that decides who hits whom, where men stand
or how many swing is no longer the text it was copied from, the fight does not
run and fails, naming it: bring `fight.cpp` up to it, then its print in `COPIED`.

## What it does not see

- No engine and no graphics card, so it is **not a frame rate**: no drawing,
  sound or physics, none of the engine's own animation, movement or collision.
- The order of a frame is copied by hand. So are the HUD's, the motion's and the
  effects' classes, and a change in those is not seen until it is copied; nor is
  a new function or override, or a header's default value the tool does not read.
  A changed header call stops the build.
- Saud is played by a script (HAWK FIST, no upgrades) that presses punch and
  kick, sometimes before the last blow is over. Movement, the pose and the ground
  are stand-ins, and every man is one height; AL-SAQR's capsule alone is wider.
- What a texture format keeps, the engine's own shapes and the landscape are
  from memory.
- The endless survival stage is not run.
