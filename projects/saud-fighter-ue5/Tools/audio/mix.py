"""SAUD — Kuwait Fighter :: the final mix, heard over a whole fight
==============================================================================
master.py sets each sound by itself. This plays a fight with them, the way the
game would, and measures what comes out of the speakers. Asked 2026-12-22 as
"improve game master sound".

What is the game's, and read from the game's own files every time:

  DT_Attacks.csv      when each strike lands
  DT_Sounds.csv       the clips, and each one's Volume, pitch drift, Cooldown,
                      Lead and MusicDip
  Combat/SaudMix.h    the music's dip and the limiter: every number
  DefaultGame.ini     the three buses (master.py has a copy; they must agree)

What is written down here because it is only in the C++ (FighterBase.cpp): a
swing sounds its Lead before the first active frame; a killing blow sounds the
knockdown, and the knockout when he has gone down, 1.05 s later; the finisher
sounds when its button is pressed.

What is a model: the limiter. Unreal's follows the louder of the two sides with
an envelope (one pole up, one pole down, each 99 % there in its own time) and
turns the sound, 2 ms late, down by what the envelope is over the threshold.
That is from its source as remembered, not from running it.

What is made up: the fight. He walks in, a wave wakes, and in 23 seconds there
are 25 strikes, a knockdown and three knockouts, the last by the finisher. Two
men are on him at once in the middle, because that is where sounds pile up. It
is played over each of the four fight loops.

RUN IT from the Unreal project root:

    python3 Tools/audio/mix.py                 # measure; fails if a rule breaks
    python3 Tools/audio/mix.py --wav out.wav   # and write what it would sound like
    python3 Tools/audio/mix.py --bite          # break each rule and see it caught

Nobody has heard it: there is no audio output where this was made. It is what
can be measured.
==============================================================================
"""

import csv
import math
import multiprocessing as mp
import os
import random
import re
import sys

import numpy as np

import master as M

SR = M.SR
HEADER = os.path.join(M.PROJECT, "Source", "SaudFighter", "Combat", "SaudMix.h")
ATTACKS = os.path.join(M.PROJECT, "Content", "Data", "DT_Attacks.csv")
GAME_INI = os.path.join(M.PROJECT, "Config", "DefaultGame.ini")

FRAME = 1.0 / 60.0
KO_AFTER = 1.05                 # AFighterBase::ReceiveHit, DownRemaining
MUSIC_FROM = 8.0                # seconds into the loop
# Each loop, and which run of the pitch drift it is played with.
FIGHTS = (("Music_Stage", 3), ("Music_Boss", 11), ("Music_Under", 3), ("Music_Up", 11))

# ----------------------------------------------------------------- the rules
OVER_DB = -0.5                  # the highest peak that may come out, dBTP
SQUASH_DB, SQUASH_SHARE = 6.0, 0.02     # the most the limiter takes; how long over 1 dB
FIGHT_LUFS, FIGHT_TOLERANCE = -16.5, 1.0
# Loudest first. On a television as well as on good speakers.
LADDER = ("KO", "Hit_Knockdown", "Hit_Heavy", "Hit_Light", "Block",
          "Whoosh_Heavy", "Whoosh_Light", "Footstep")
LADDER_STEP = 0.5
BIG = ("KO", "Hit_Knockdown", "Hit_Heavy", "Rage")
SMALL = ("Hit_Light", "Block", "Parry")
BIG_OVER, SMALL_OVER = 4.0, 0.0         # dB over the music under them
GIVES_WAY = 2.0                 # dB the music may be down on average


def constants(path=HEADER):
    with open(path, encoding="utf-8") as f:
        found = re.findall(r"constexpr float (\w+) = (-?[\d.]+)f;", f.read())
    return {name: float(value) for name, value in found}


def buses(path=GAME_INI):
    with open(path, encoding="utf-8") as f:
        found = dict(re.findall(r"^(Effects|Interface|Music)Volume=([\d.]+)", f.read(), re.M))
    return {name: float(value) for name, value in found.items()}


def attacks():
    with open(ATTACKS, newline="", encoding="utf-8") as f:
        return {r["Name"]: r for r in csv.DictReader(f)}


# ----------------------------------------------------------------- the fight

def fight(table):
    """[(seconds, cue)], and how long it runs."""
    rows, events, r = attacks(), [], random.Random(7)

    def walk(start, end, step):
        while start < end:
            events.append((start, "Footstep"))
            start += step * r.uniform(0.94, 1.06)

    def strike(at, name, result):
        """One strike from the button to the end of its recovery."""
        row = rows[name]
        heavy, startup = row["bHeavy"] == "true", float(row["Startup"])
        if name == "Special":
            events.append((at, "Rage"))
        swing = "Whoosh_Heavy" if heavy else "Whoosh_Light"
        events.append((at + max(0.0, startup - float(table[swing]["Lead"])), swing))
        lands = at + startup + FRAME
        if result == "hit":
            events.append((lands, "Hit_Heavy" if heavy else "Hit_Light"))
        elif result == "ko":
            events.append((lands, "Hit_Knockdown"))
            events.append((lands + KO_AFTER, "KO"))
        else:
            events.append((lands, {"down": "Hit_Knockdown", "block": "Block",
                                   "parry": "Parry"}[result]))
        return at + startup + float(row["Active"]) + float(row["Recovery"])

    def strikes(at, *plan):
        for wait, name, result in plan:
            at = strike(at + wait, name, result)
        return at

    # he walks in, the wave wakes, two men come
    walk(0.4, 3.2, 0.42)
    events.append((1.6, "Wave_Start"))
    walk(1.9, 4.4, 0.33)
    walk(2.1, 4.6, 0.37)
    t = strikes(4.0, (0, "Jab", "hit"), (0, "Jab", "hit"), (0, "Cross", "hit"),
                (0.05, "Hook", "hit"), (0.25, "Jab", "block"), (0.02, "Cross", "block"),
                (0.35, "Kick", "hit"))
    events.append((t + 0.05, "Dash"))
    walk(t + 0.3, t + 1.2, 0.3)
    t = strikes(t, (0.9, "Hook", "block"), (0.3, "Cross", "parry"),
                (0.1, "Knee", "hit"), (0.08, "Hook", "down"))
    walk(t, t + 1.6, 0.36)
    t = strikes(t, (0.7, "Jab", "hit"), (0, "Cross", "hit"), (0, "Kick", "ko"))
    # two at once, on top of the knockout
    one = strikes(t, (0.47, "Jab", "block"), (0.12, "Cross", "hit"),
                  (0.12, "Hook", "hit"), (0.12, "Kick", "block"))
    two = strikes(t, (0.55, "Hook", "block"), (0.1, "Jab", "hit"),
                  (0.1, "Jab", "hit"), (0.1, "Knee", "hit"))
    t = max(one, two) + 0.2
    walk(t, t + 1.0, 0.34)
    events.append((t + 0.1, "Dash"))
    t = strikes(t, (0.6, "Cross", "hit"), (0, "Hook", "ko"), (1.3, "Special", "ko"))
    events.append((t + 1.4, "Wave_Clear"))
    walk(t + 1.6, t + 3.6, 0.42)
    return sorted(events), t + 4.6


def heard(events, table):
    """The events the game would let through: a cue's Cooldown drops the rest."""
    last, out = {}, []
    for t, cue in events:
        if t - last.get(cue, -99.0) >= float(table[cue]["Cooldown"]):
            last[cue] = t
            out.append((t, cue))
    return out


def pitched(x, p):
    at = np.arange(int(len(x) / p)) * p
    i = np.minimum(at.astype(int), len(x) - 2)
    part = (at - i)[:, None]
    return x[i] * (1.0 - part) + x[i + 1] * part


def play(events, seconds, table, clips, bus, seed):
    """The effects as they reach two speakers."""
    r, n = random.Random(seed), int((seconds + 1.0) * SR)
    out = np.zeros((n, 2))
    for t, cue in events:
        row = table[cue]
        p = r.uniform(float(row["PitchMin"]), float(row["PitchMax"]))
        x = pitched(M.speakers(clips[cue]), p) * float(row["Volume"]) * bus[row["Bus"]]
        i = int(t * SR)
        out[i:i + len(x)] += x[:n - i]
    return out


# ----------------------------------------------------------- SaudMix.h's half

def dip(events, frames, table, c):
    """dB the music is down at every frame of sound: SaudMix::FDip, ticked at
    60 a second and read between the ticks, as a sound card would."""
    hits = [(t, float(table[cue]["MusicDip"]), float(table[cue]["Lead"]))
            for t, cue in events if float(table[cue]["MusicDip"]) > 0.0]
    db = depth = hold = 0.0
    down, k = [0.0], 0
    for i in range(int(frames / SR / FRAME) + 2):
        while k < len(hits) and hits[k][0] <= i * FRAME:
            want, lead = min(hits[k][1], c["DipMaxDb"]), hits[k][2]
            depth = max(depth, want) if hold > 0.0 else want
            hold = max(hold, max(lead, 0.0) + c["DipHoldSeconds"])
            k += 1
        left = FRAME
        if hold > 0.0:
            part = min(left, hold)
            db = (min(depth, db + depth / c["DipAttackSeconds"] * part) if db < depth
                  else max(depth, db - c["DipReleaseDbPerSecond"] * part))
            hold -= part
            left -= part
        if hold <= 0.0:
            db = max(0.0, db - c["DipReleaseDbPerSecond"] * left)
        down.append(db)
    return np.interp(np.arange(frames) / SR, np.arange(len(down)) * FRAME, down)


def limit(x, c):
    """x through the limiter, and what the limiter took, in dB. The envelope is
    only followed where it matters: from 0.3 s before anything over the
    threshold until it has let go."""
    top = M.lin(c["LimitThresholdDb"])
    up = math.exp(-math.log(100.0) / (c["LimitAttackMs"] / 1000.0 * SR))
    fall = math.exp(-math.log(100.0) / (c["LimitReleaseMs"] / 1000.0 * SR))
    key, gain = np.abs(x).max(1), np.ones(len(x))
    hot, at = np.flatnonzero(key > top), 0
    while len(hot):
        at = max(at, hot[0] - int(0.3 * SR))
        first, env = hot[0], 0.0
        for v in key[at:].tolist():
            env = v + (up if v > env else fall) * (env - v)
            if env > top:
                gain[at] = top / env
            elif at > first and v <= top:
                break
            at += 1
        hot = hot[hot > at]
    late = int(c["LimitLookAheadMs"] / 1000.0 * SR)
    return np.vstack([np.zeros((late, 2)), x])[:len(x)] * gain[:, None], -M.db(gain)


# ----------------------------------------------------------------- measuring

def whole_loudness(x):
    """BS.1770 integrated loudness: 400 ms windows, both gates."""
    power = np.r_[0.0, np.cumsum((M.weighted(x) ** 2).sum(1))]
    n = int(0.4 * SR)
    m = (power[n:] - power[:-n])[::SR // 10] / n
    m = m[m > 10 ** ((-70.0 + 0.691) / 10.0)]
    m = m[m > 0.1 * m.mean()]
    return -0.691 + 10.0 * math.log10(m.mean())


def true_peak(x):
    """dBTP: the highest point between the samples too, at four times the rate."""
    n = len(x) + len(x) % 2
    up = np.zeros((2 * n + 1, 2), complex)
    up[:n // 2 + 1] = np.fft.rfft(x, n, axis=0)
    return float(M.db(np.abs(np.fft.irfft(up * 4.0, 4 * n, axis=0)).max()))


def under(events, cue, clips, music):
    """The music's loudness round the moment each `cue` is heard: the middle one."""
    power, at = music, M.heard_at(clips[cue])
    n, out = int(0.2 * SR), []
    for t, name in events:
        if name == cue:
            i = max(0, int((t + at) * SR) - n // 2)
            out.append((power[i + n] - power[i]) / n)
    return -0.691 + 10.0 * math.log10(max(np.median(out), 1e-12))


def running(x):
    return np.r_[0.0, np.cumsum((M.weighted(x) ** 2).sum(1))]


class Game:
    """Everything the mix is made of; a sabotage changes one thing in it."""

    def __init__(self, music):
        self.table, self.c, self.bus = M.rows(), constants(), dict(M.BUS)
        self.ini, self.music = buses(), music
        self.limiter = True
        self.clips = {n: M.read(M.path_of(r)) for n, r in self.table.items()
                      if n in LADDER + BIG + SMALL + (music, "Dash", "Wave_Start", "Wave_Clear")}

    def volume(self, cue, times):
        self.table[cue] = dict(self.table[cue],
                               Volume=str(float(self.table[cue]["Volume"]) * times))


def render(g, seed):
    events, seconds = fight(g.table)
    events = heard(events, g.table)
    effects = play(events, seconds, g.table, g.clips, g.bus, seed)
    loop = g.clips[g.music]
    at = (np.arange(len(effects)) + int(MUSIC_FROM * SR)) % len(loop)
    down = dip(events, len(effects), g.table, g.c)
    music = (loop[at] * float(g.table[g.music]["Volume"]) * g.bus["Music"]
             * M.lin(-down)[:, None])
    mix = effects + music
    out, took = limit(mix, g.c) if g.limiter else (mix, np.zeros(len(mix)))
    return events, down, music, mix, out, took


def measure(g, seed):
    """({rule: what is wrong}, [what was measured])."""
    events, down, music, mix, out, took = render(g, seed)
    wrong, said = {}, []

    if g.ini != g.bus:
        wrong["buses"] = "DefaultGame.ini says %s, master.py %s" % (g.ini, g.bus)

    peak, raw = true_peak(out), np.abs(mix).max(1)
    said.append("before the limiter: peak %+.1f dBFS, %d samples over full scale"
                % (M.db(raw.max()), (raw > 1.0).sum()))
    share = float((took > 1.0).mean())
    said.append("after it: highest peak %+.2f dBTP; it takes %.1f dB at most, and over 1 dB "
                "for %.2f %% of the fight" % (peak, took.max(), 100.0 * share))
    if peak > OVER_DB:
        wrong["over"] = "comes out at %+.2f dBTP" % peak
    if took.max() > SQUASH_DB or share > SQUASH_SHARE:
        wrong["squash"] = ("the limiter takes %.1f dB, and over 1 dB for %.1f %% of the fight"
                           % (took.max(), 100.0 * share))

    loud = whole_loudness(out)
    said.append("the whole fight: %.1f LUFS" % loud)
    if abs(loud - FIGHT_LUFS) > FIGHT_TOLERANCE:
        wrong["level"] = "the fight is %.1f LUFS, wanted %.1f" % (loud, FIGHT_LUFS)

    # Each cue as it reaches good speakers and a television.
    at_volume = {n: M.speakers(g.clips[n]) * float(g.table[n]["Volume"])
                 * g.bus[g.table[n]["Bus"]] for n in set(LADDER + BIG + SMALL)}
    for where, through in (("good speakers", lambda x: x), ("a television", M.small_speaker)):
        level = {n: M.loudness(through(x)) for n, x in at_volume.items()}
        for a, b in zip(LADDER, LADDER[1:]):
            if level[a] < level[b] + LADDER_STEP:
                wrong["order"] = "on %s %s (%.1f) is not over %s (%.1f)" % (
                    where, a, level[a], b, level[b])
        power = running(through(music))
        over = {n: level[n] - under(events, n, g.clips, power) for n in BIG + SMALL}
        said.append("over the music on %s: %s" % (
            where, ", ".join("%s %+.1f" % (n, over[n]) for n in BIG + SMALL)))
        for n in BIG + SMALL:
            least = BIG_OVER if n in BIG else SMALL_OVER
            if over[n] < least:
                wrong["buried"] = "on %s %s is only %+.1f dB over the music" % (
                    where, n, over[n])

    for t, cue in events:
        want = float(g.table[cue]["MusicDip"])
        if want > 0.0:
            i = int((t + max(float(g.table[cue]["Lead"]), 0.040) + 2.0 * FRAME) * SR)
            if down[i] < want - 0.05:
                wrong["dip"] = "%s at %.2f s: the music is %.1f dB down, not %.1f" % (
                    cue, t, down[i], want)
    said.append("the music: %.1f dB down at most, %.1f on average" % (down.max(), down.mean()))
    if down.mean() > GIVES_WAY:
        wrong["gone"] = "the music is %.1f dB down on average" % down.mean()
    if down.max() == 0.0:
        wrong["dip"] = "nothing moves the music"
    return wrong, said, out


# --------------------------------------------------------------- sabotage

def _constant(name, value):
    def change(g):
        g.c[name] = value
    return change


def _volumes(times, *cues):
    def change(g):
        for cue in cues or [n for n, r in g.table.items()]:
            g.volume(cue, times)
    return change


def _no_limiter(g):
    g.limiter = False


def _old_light_hit(g):
    g.volume("Hit_Light", M.lin(2.0))


def _ini_moved(g):
    g.ini = dict(g.ini, Music=0.6)


def _no_dips(g):
    g.table = {n: dict(r, MusicDip="0.0") for n, r in g.table.items()}


SABOTAGES = (
    ("over", "no limiter", _no_limiter),
    ("over", "a limiter ten times slower to close", _constant("LimitAttackMs", 1.0)),
    ("over", "a limiter set at full scale", _constant("LimitThresholdDb", 0.0)),
    ("squash", "every sound 4 dB louder", _volumes(M.lin(4.0))),
    ("level", "every sound 2 dB quieter", _volumes(M.lin(-2.0))),
    ("order", "the light hit 2 dB up", _old_light_hit),
    ("buried", "the music 6 dB up", _volumes(M.lin(6.0), FIGHTS[0][0])),
    ("dip", "a dip that takes 0.3 s to come", _constant("DipAttackSeconds", 0.3)),
    ("dip", "no dips in the table", _no_dips),
    ("gone", "a dip that takes seconds to go", _constant("DipReleaseDbPerSecond", 1.0)),
    ("buses", "a bus moved in the ini alone", _ini_moved),
)


def _broken(i):
    g = Game(FIGHTS[0][0])
    SABOTAGES[i][2](g)
    return measure(g, FIGHTS[0][1])[0]


def _whole(music, seed):
    return measure(Game(music), seed)


def main():
    if "--bite" in sys.argv:
        with mp.Pool(min(4, os.cpu_count() or 1)) as pool:
            clean = pool.apply_async(_whole, FIGHTS[0])
            results = pool.map(_broken, range(len(SABOTAGES)), chunksize=1)
            clean = clean.get()[0]
        caught = 0
        for (rule, what, _), wrong in zip(SABOTAGES, results):
            ok = rule in wrong and rule not in clean
            caught += ok
            print("  %-7s %s: %s" % ("caught" if ok else "MISSED", what,
                                     wrong.get(rule, "nothing said")))
        print("%d of %d sabotages caught" % (caught, len(SABOTAGES)))
        return 0 if caught == len(SABOTAGES) else 1

    with mp.Pool(min(len(FIGHTS), os.cpu_count() or 1)) as pool:
        results = pool.starmap(_whole, FIGHTS, chunksize=1)
    bad = 0
    for (music, _), (wrong, said, _) in zip(FIGHTS, results):
        print("the fight over %s" % music)
        for line in said:
            print("  " + line)
        for rule, line in wrong.items():
            print("  FAIL  %s: %s" % (rule, line))
        bad += len(wrong)
    if "--wav" in sys.argv:
        path = sys.argv[sys.argv.index("--wav") + 1]
        M.write(path, results[0][2])
        print("wrote " + path)
    print("the mix holds" if not bad else "%d rules broken" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
