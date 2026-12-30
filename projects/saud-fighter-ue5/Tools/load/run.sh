#!/usr/bin/env bash
# The load test of SAUD, without the engine: the fight's own maths, what each
# level places, and the live API. What it does not see is in README.md.
#
#   bash Tools/load/run.sh            a quick run; it claims no times
#   bash Tools/load/run.sh --timed    adds milliseconds; only on a quiet machine
#
# Needs g++, python3 with numpy and Pillow, and Node 22. It builds in a temporary
# folder, starts the API on 127.0.0.1 only, and leaves nothing behind.
# Exit 0: every part passed. 1: a part failed. 2: a wrong argument, or stopped.
set -u
TIMED=
case "${1-}" in
    "") ;;
    --timed) TIMED=--timed ;;
    *) echo "usage: bash Tools/load/run.sh [--timed]" >&2; exit 2 ;;
esac
LOAD=$(cd "$(dirname "$0")" && pwd) || exit 2
P=$(cd -P "$LOAD/../harness/../.." && pwd) || exit 2
CXX=${CXX:-g++}
OUT=$(mktemp -d) || exit 2
export TMPDIR="$OUT"       # the compiler's own files too
trap 'rm -rf "$OUT"' EXIT
trap 'exit 2' INT TERM HUP
V="$OUT/verdicts"
: > "$V"

echo "SAUD load test, without the engine: no drawing, no graphics card, not a frame rate."
if [ -n "$TIMED" ]; then
    echo "TIMED: the times below mean something only on a quiet machine. Cores free to this run: $(nproc); load average now: $(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null || echo unknown)."
fi

# 1. the fight: its numbers from the project, then the program
# (-Wno-missing-braces: clang would stop at the braces in SaudStances.h)
if python3 -B "$LOAD/fight_numbers.py" "$P" > "$OUT/numbers.h" &&
   "$CXX" -std=c++17 -O2 -Wall -Wextra -Werror -Wno-missing-braces -DSAUD_HARNESS -I"$P/Tools/harness" -I"$OUT" "$LOAD/fight.cpp" -o "$OUT/fight"; then
    "$OUT/fight" "$V" $TIMED || echo "  the fight program stopped with status $?"
else
    echo "  the fight program was not built (above)"
fi

# 2. the sizes
python3 -B "$LOAD/sizes.py" "$P" "$V" || echo "  the size counter stopped with status $?"

# 3. the live API
node "$LOAD/server.mjs" "$P" "$OUT/server" "$V" $TIMED || echo "  the server test stopped with status $?"

# a part that left no verdict did not finish
for part in waves crowds "frame rates" sizes server; do
    grep -q "^....  $part " "$V" || printf 'FAIL  %-12s %s\n' "$part" "did not finish (above)" >> "$V"
done
echo "RESULT"
cat "$V"
if grep -q '^FAIL' "$V"; then exit 1; fi
