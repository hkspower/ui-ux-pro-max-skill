"""SAUD — Kuwait Fighter :: master the 39 sound effects
==============================================================================
Asked 2026-12-22 as "improve game master sound", settled as the full master.

Until then (2026-09-17) every clip was set to the same *peak* and the Volume
column was a guess on top. A peak does not say how loud a sound is, and set
beside the fight music it showed: the talent sound stood 13 dB over it and the
crate 10, the light hit 1 dB *under* it, a block 5 under, the knockout level
with it. And some of it was mostly sound that nobody hears: eight clips
were 5 to 80 % rumble under 25 Hz, which moves a speaker and gives nothing
back, and the finisher was one low note under 75 Hz, silent on a television.

So the level is a plan now, in one place, and it is measured:

  PLAN      how loud each cue is at the speakers, in LUFS: ITU-R BS.1770
            weighting, the loudest 200 ms, both speakers, every volume at
            full. The fight music is -19.7 on the same scale. A 200 ms window,
            because a hit is over before the usual 400 ms has filled.
  the file  peaks at -1 dBFS, so no cue alone can clip a speaker.
  Volume    in DT_Sounds.csv is what is left between the two. This tool prints
            it and fails when the table disagrees; it never writes the table.
            (An earlier version did, and lost the music rows.)

A clip is only touched when a measurement says so, and only for what it says:

  rumble    more than 5 % of its energy under 25 Hz: cut under 35 Hz. The
            filter has no phase, so nothing moves in time, and each end is
            continued past the cut, so a clip that starts in the middle of a
            wave does not turn into a click. The usual filter raised the
            knockdown's peak 6 dB; this one, 1.3. No higher than 35: at 40 the
            heavy swing loses its swell and is heard 33 ms sooner.
  small     a television or a laptop plays nothing much under 150 Hz. A clip
            that loses more than 7 dB there is no use on one. The finisher gets
            overtones that follow its own note (VOICE): the ear hears the low
            note in them. The light swing loses its 65 Hz thump instead: it is
            meant to be air.
  reach     a mono clip can be raised to Volume 1.41 (each speaker then gets
            the file as it is), a stereo one to 1. A hit that is still under
            the plan there has its peaks rounded off (press), the way a drum
            is, until it is not: the knockout, by 5.4 dB.
  start     a clip whose first sample is already loud clicks: it fades in over
            2 ms. The finisher's overtones start at full strength.
  end       a clip cut off while it was still sounding fades over its last
            30 ms.
  late      since 2026-12-31 ("improve hits"): a blow's sound starts AT the
            contact. The light hit's punch came 45 ms into the file and the
            heavy one's 25, two and three frames after the fist landed, so
            the quiet lead-in is cut off (HITS).
  snap      and it starts with a crack: 2-9 kHz in its first 15 ms. The light
            and the heavy hit had almost none, so a short burst of noise is
            laid on their front.

UI_Back had nothing in it but rumble round 25 Hz. Its row asks for "UI_Tap, lower",
so that is what it is made from.

A clip that passes is left alone, byte for byte, so a second run changes
nothing. The clips before this pass are in git at 51fdbd1. The music is not
this tool's (master_music.py).

RUN IT from the Unreal project root:

    python3 Tools/audio/master.py            # master what needs it, in place
    python3 Tools/audio/master.py --check    # measure only; fails if anything is off
    python3 Tools/audio/master.py --bite     # break each rule and see it caught
    python3 Tools/audio/master.py --unity    # mirror into the frozen Unity port too

Nobody has heard any of it: there is no audio output where it was made. What
is better is what can be measured, and Tools/audio/mix.py measures it in a
whole fight.
==============================================================================
"""

import csv
import glob
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
UNITY = os.path.abspath(os.path.join(PROJECT, "..", "ahmed-fighter-unity",
                                     "Assets", "Resources", "Audio"))
AUDIO = os.path.join(PROJECT, "Content", "Audio")
TABLE = os.path.join(PROJECT, "Content", "Data", "DT_Sounds.csv")
SR = 48000

# ---------------------------------------------------------------- the plan
# LUFS at the speakers. In a fight the order is the point: knockout, knockdown,
# heavy, light, block, miss, step. And it has to be the order on a television
# too, which plays none of a heavy hit's bass: that costs it 4 dB there and the
# light one nothing, so the light one sits 5 under it and not 2.
PLAN = {
    "Rage": -9.5, "KO": -11.5, "Hawk_Hit": -11.8, "Hit_Knockdown": -12.0,
    "Hit_Heavy": -12.7, "Weapon_Hit": -13.5,
    "Parry": -15.5, "Hit_Light": -17.5, "Block": -18.5,
    "Weapon_Swing": -20.0, "Whoosh_Heavy": -20.5, "Whoosh_Light": -22.5,
    "Footstep": -28.5,
    "Boss_Enrage": -12.0, "Hawk_Ignite": -16.5, "Weapon_Break": -16.0,
    "Weapon_Pickup": -18.0, "Dash_Leap": -18.5, "Dash": -20.0, "Land": -21.0,
    "Wave_Start": -13.5, "Wave_Clear": -15.0,
    "Gate_Break": -13.5, "Gate_Strike": -15.5, "Gate_Open": -20.0,
    "Crate_Break": -15.5, "Pickup_Rage": -16.5, "Pickup_Health": -18.0,
    "Exit_Sealed": -16.0, "Exit_Travel": -18.0,
    "Talent_Found": -12.5, "Stage_Clear": -12.5, "Stage_Fail": -14.0,
    "Level_Up": -15.0, "Exp_Cache": -17.0, "Upgrade_Bought": -17.0,
    "UI_Denied": -19.5, "UI_Tap": -21.5, "UI_Back": -22.5,
}
PLAN_TOLERANCE = 0.5            # dB the table may sit off it
REACH_SHORT = 0.1               # dB a clip may fall short of it at its loudest

# Config/DefaultGame.ini's bus volumes, and what one side gets of a mono sound:
# DefaultEngine.ini pins MonoChannelUpmixMethod to EqualPower for this.
BUS = {"Effects": 1.0, "Interface": 0.9, "Music": 0.8}
MONO = math.sqrt(0.5)

PEAK = 0.891                    # -1 dBFS: room for what a resampler adds
RUMBLE_HZ, RUMBLE_SHARE, RUMBLE_CUT = 25.0, 0.05, 35.0
SMALL_HZ, SMALL_LOSS = 150.0, 7.0
START_DB, START_FADE = -35.0, 0.002
END_DB, END_FADE = -40.0, 0.030
SWING_CUT = 100.0               # Whoosh_Light
BACK_SPEED = 18.0 / 25.0        # UI_Back: UI_Tap at 0.72 of its speed
# The finisher's overtones: how loud each multiple of its note is, and whether
# it starts upright (0) or upside down (1). All upright they would make the
# peak 2.4 times what it was; like this, 1.15 times.
VOICE = {2: (0.45, 0.0), 3: (0.32, 1.0), 4: (0.23, 1.0), 5: (0.16, 0.0),
         6: (0.115, 1.0), 7: (0.08, 0.0), 8: (0.06, 1.0)}
VOICE_TOP = 120.0
# The swings the fighters start early by their Lead, so the swish meets the
# first active frame (AFighterBase::StartAttack).
SWINGS = ("Whoosh_Light", "Whoosh_Heavy")
# A blow landing on a man: heard the instant it lands, and with a crack.
HITS = ("Hit_Light", "Hit_Heavy", "Hit_Knockdown", "Hawk_Hit", "Weapon_Hit")
ATTACK_SHARE, ATTACK_BY = 0.25, 0.008   # this much of its peak, by this long
ATTACK_AT = 0.003                       # where a late one is moved to
SNAP_HZ, SNAP_SECONDS = (2000.0, 9000.0), 0.015
SNAP_DB, SNAP_TARGET = -24.0, -19.0     # dB under full scale in that window
LEAD_TOLERANCE = 0.010


def db(v):
    return 20.0 * np.log10(np.maximum(v, 1e-9))


def lin(d):
    return 10.0 ** (d / 20.0)


# ------------------------------------------------------------------- files

def read(path):
    """(frames, channels), +-1."""
    with wave.open(path, "rb") as w:
        if w.getsampwidth() != 2 or w.getframerate() != SR:
            raise ValueError("%s is not 48 kHz, 16-bit" % path)
        raw = np.frombuffer(w.readframes(w.getnframes()), "<i2")
        return raw.astype(np.float64).reshape(-1, w.getnchannels()) / 32768.0


def whole(x):
    """What a 16-bit file keeps of it."""
    return np.clip(np.round(x * 32768.0), -32768, 32767)


def write(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(whole(x).astype("<i2").tobytes())


def rows():
    with open(TABLE, newline="", encoding="utf-8") as f:
        return {r["Name"]: r for r in csv.DictReader(f)}


def path_of(row):
    return os.path.join(PROJECT, "Content",
                        row["Sound"].split(".")[0].replace("/Game/", "") + ".wav")


# ----------------------------------------------------------------- hearing

def spectrum_size(n):
    return 1 << int(math.ceil(math.log2(n)))


def filtered(x, response, room=SR // 2):
    """x through a filter given as its response at each frequency."""
    n = spectrum_size(len(x) + room)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * response(f)[:, None],
                        n, axis=0)[:len(x)]


def _biquad(b, a):
    def response(f):
        z = np.exp(-2j * np.pi * f / SR)
        return ((b[0] + b[1] * z + b[2] * z * z)
                / (1.0 + a[0] * z + a[1] * z * z))
    return response


_SHELF = _biquad((1.53512485958697, -2.69169618940638, 1.19839281085285),
                 (-1.69065929318241, 0.73248077421585))
_HIGH = _biquad((1.0, -2.0, 1.0), (-1.99004745483398, 0.99007225036621))


def weighted(x):
    """BS.1770 K-weighting at 48 kHz: roughly how the ear weighs it."""
    return filtered(x, lambda f: _SHELF(f) * _HIGH(f))


def loudness(x, window=0.2):
    """LUFS of the loudest `window` of what reaches the two speakers."""
    quiet = np.zeros((int(0.45 * SR), x.shape[1]))
    power = np.r_[0.0, np.cumsum((weighted(np.vstack([quiet, x, quiet])) ** 2).sum(1))]
    n = int(window * SR)
    return -0.691 + 10.0 * math.log10(max((power[n:] - power[:-n]).max() / n, 1e-12))


def heard_at(x):
    """Seconds to the middle of the 5 ms the ear hears loudest."""
    n = int(0.005 * SR)
    lead = np.zeros((SR // 5, x.shape[1]))
    power = (weighted(np.vstack([lead, x, lead])) ** 2).sum(1)
    return (np.convolve(power, np.ones(n), "valid").argmax() + n / 2.0) / SR - 0.2


def speakers(x):
    return x if x.shape[1] == 2 else np.repeat(x, 2, axis=1) * MONO


def small_speaker(x):
    """A television or a laptop: 24 dB an octave off under 150 Hz."""
    def response(f):
        s, out = 1j * f / SMALL_HZ, 1.0
        for q in (0.5412, 1.3066):
            out = out * s * s / (s * s + s / q + 1.0)
        return out
    return filtered(x, response)


def rumble(x):
    """The share of a clip's energy that is under 25 Hz."""
    n = max(1 << 17, spectrum_size(len(x)))
    power = (np.abs(np.fft.rfft(x - x.mean(0), n, axis=0)) ** 2).sum(1)
    return power[np.fft.rfftfreq(n, 1.0 / SR) < RUMBLE_HZ].sum() / max(power.sum(), 1e-12)


def start_level(x):
    """The first sample against the clip's peak, dB."""
    return float(db(np.abs(x[0]).max() / max(np.abs(x).max(), 1e-9)))


def end_level(x):
    """The last 5 ms against the clip's peak, dB."""
    tail = x[-int(0.005 * SR):]
    return float(db(math.sqrt((tail ** 2).mean()) / max(np.abs(x).max(), 1e-9)))


# -------------------------------------------------------------------- work

def still(x, response):
    """A filter that moves nothing in time, over a clip cut out of a longer
    sound: each end is turned about its own last sample and carried on for a
    quarter of a second, so the filter never meets an edge."""
    p = min(len(x) - 1, SR // 4)
    y = np.concatenate([2 * x[:1] - x[p:0:-1], x, 2 * x[-1:] - x[-2:-p - 2:-1]])
    r = min(p, SR // 20)
    ramp = (0.5 - 0.5 * np.cos(np.pi * np.arange(r) / r))[:, None]
    y[:r] *= ramp
    y[-r:] *= ramp[::-1]
    return filtered(y, response, SR)[p:p + len(x)]


def low_cut(x, hz):
    return still(x, lambda f: 1.0 / np.sqrt(1.0 + (hz / np.maximum(f, 1e-3)) ** 8))


def attack_at(x):
    """Seconds until a clip first reaches ATTACK_SHARE of its own peak."""
    a = np.abs(x).max(1)
    return float(np.argmax(a >= ATTACK_SHARE * max(a.max(), 1e-9))) / SR


def snap(x):
    """The crack at the front: SNAP_HZ in the first SNAP_SECONDS, dB."""
    lo, hi = SNAP_HZ
    y = filtered(x, lambda f: ((f >= lo) & (f < hi)).astype(float))
    return float(db(math.sqrt((y[:int(SNAP_SECONDS * SR)] ** 2).mean())))


def crack(x):
    """x with a short burst of noise on its front, enough to reach
    SNAP_TARGET: the same burst every run."""
    n = int(0.020 * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(1231).standard_normal((n, 1))
    lo, hi = SNAP_HZ
    burst = filtered(noise, lambda f: ((f >= lo) & (f < hi)).astype(float))
    burst *= (np.minimum(t / 0.0004, 1.0) * np.exp(-t / 0.0045))[:, None]
    w = int(SNAP_SECONDS * SR)
    own = 10.0 ** (snap(x) / 10.0)
    add = max(10.0 ** (SNAP_TARGET / 10.0) - own, 0.0)
    gain = math.sqrt(add / max((burst[:w] ** 2).mean(), 1e-12))
    y = x.copy()
    m = min(n, len(y))
    y[:m] += gain * burst[:m]
    return y


def voice(x):
    """Overtones on a single low note, each following the note's own pitch and
    swell. They fade before the note does, as a real one's would."""
    low = still(x, lambda f: 1.0 / np.sqrt(1.0 + (f / VOICE_TOP) ** 8))
    n = spectrum_size(len(x) + SR)
    out = x.copy()
    for c in range(x.shape[1]):
        full = np.fft.fft(low[:, c], n)
        full[1:n // 2] *= 2.0
        full[n // 2 + 1:] = 0.0
        note = np.fft.ifft(full)[:len(x)]
        swell, turn = np.abs(note), np.unwrap(np.angle(note))
        for k, (level, start) in VOICE.items():
            fade = (swell / swell.max()) ** (0.5 * (k - 1))
            out[:, c] += level * swell * fade * np.cos(k * turn + start * np.pi)
    return out


def press(x, d):
    """x raised by d dB and its peaks rounded off into the same ceiling: what
    is under half of it stays straight. Done at four times the rate, so what
    the bend adds does not fold back down."""
    n = len(x) + 4800
    n += n % 2
    up = np.zeros((2 * n + 1, x.shape[1]), complex)
    up[:n // 2 + 1] = np.fft.rfft(x * lin(d) / PEAK, n, axis=0)
    y = np.fft.irfft(up * 4.0, 4 * n, axis=0)
    a = np.abs(y)
    y = np.sign(y) * np.where(a < 0.5, a, 0.5 + 0.5 * np.tanh((a - 0.5) / 0.5))
    return np.fft.irfft(np.fft.rfft(y, axis=0)[:n // 2 + 1] / 4.0, n, axis=0)[:len(x)] * PEAK


def fade_start(x):
    n = int(START_FADE * SR)
    y = x.copy()
    y[:n] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n))[:, None]
    return y


def fade_end(x):
    n = min(int(END_FADE * SR), len(x) // 5)
    y = x.copy()
    y[-n:] *= (0.5 + 0.5 * np.cos(np.pi * (np.arange(n) + 1) / n))[:, None]
    return y


def slower(x, speed):
    """x played at `speed`: lower and longer by the same amount."""
    n = len(x) + 4800
    n -= n % 18
    m = int(round(n / speed))
    spec = np.fft.rfft(np.vstack([x, np.zeros((4800, x.shape[1]))])[:n], axis=0)
    up = np.zeros((m // 2 + 1, x.shape[1]), complex)
    up[:len(spec)] = spec
    return np.fft.irfft(up * (m / n), m, axis=0)[:int(len(x) / speed)]


def level(x):
    return x / max(np.abs(x).max(), 1e-9) * PEAK


# ------------------------------------------------------------------- rules

def loudest_volume(row, x):
    """The most Volume a clip can take and still peak at -1 dBFS a speaker."""
    return 1.0 / (BUS[row["Bus"]] * (1.0 if x.shape[1] == 2 else MONO))


def wanted_volume(name, row, x):
    return lin(PLAN[name] - loudness(speakers(x))) / BUS[row["Bus"]]


def small_loss(x):
    s = speakers(x)
    return loudness(s) - loudness(small_speaker(s))


def faults(name, row, x):
    """What is wrong with a clip, as {rule: words}. Nothing: leave it be."""
    out = {}
    peak = float(db(np.abs(x).max()) - db(PEAK))
    if abs(peak) > 0.1:
        out["peak"] = "peaks %+.1f dB off -1 dBFS" % peak
    if np.abs(x.mean(0)).max() > 0.001:
        out["centre"] = "sits %.4f off centre" % np.abs(x.mean(0)).max()
    share = rumble(x)
    if share > RUMBLE_SHARE:
        out["rumble"] = "%.0f %% of it is under %.0f Hz" % (100 * share, RUMBLE_HZ)
    lost = small_loss(x)
    if lost > SMALL_LOSS:
        out["small"] = "a small speaker loses %.1f dB of it" % lost
    short = PLAN[name] - loudness(speakers(x)) - db(loudest_volume(row, x) * BUS[row["Bus"]])
    if short > REACH_SHORT:
        out["reach"] = "%.1f dB under the plan at the most Volume it can take" % short
    start = start_level(x)
    if start > START_DB:
        out["start"] = "starts on a step, %.0f dB under its peak" % -start
    end = end_level(x)
    if end > END_DB:
        out["end"] = "cut off at %.0f dB, not faded" % end
    if name in HITS:
        late = attack_at(x)
        if late > ATTACK_BY:
            out["late"] = "the blow is heard %.0f ms after the contact" % (1000 * late)
        if snap(x) < SNAP_DB:
            out["snap"] = "no crack at the contact: %.1f dB" % snap(x)
    return out


def off_table(name, row, x):
    """What the table has wrong about a clip."""
    out = {}
    volume = float(row["Volume"])
    off = float(db(volume / wanted_volume(name, row, x)))
    if abs(off) > PLAN_TOLERANCE:
        out["volume"] = "Volume %.2f is %+.1f dB off the plan: it wants %.2f" % (
            volume, off, wanted_volume(name, row, x))
    if volume > loudest_volume(row, x) * 1.005:
        out["loud"] = "Volume %.2f clips a speaker by itself" % volume
    if name in SWINGS and abs(heard_at(x) - float(row["Lead"])) > LEAD_TOLERANCE:
        out["lead"] = "heard at %.3f s, Lead says %.3f" % (heard_at(x), float(row["Lead"]))
    return out


def master(name, row, x, tap):
    """x put right, and what was done to it. tap: UI_Tap, for UI_Back."""
    wrong, did = faults(name, row, x), []
    if not wrong:
        return x, did
    if name == "UI_Back" and ("rumble" in wrong or "small" in wrong):
        x = slower(tap, BACK_SPEED)
        did.append("made from UI_Tap, lower")
        wrong = faults(name, row, level(x))
    x = x - x.mean(0)
    if "late" in wrong:
        cut = int((attack_at(x) - ATTACK_AT) * SR)
        x = fade_start(x[cut:])
        did.append("%.0f ms cut off the front" % (1000.0 * cut / SR))
    if "snap" in faults(name, row, level(x)):
        x = crack(level(x))
        did.append("crack laid on")
    if name == "Whoosh_Light" and "small" in wrong:
        x = low_cut(x, SWING_CUT)
        did.append("cut under %.0f Hz" % SWING_CUT)
    elif "rumble" in wrong or (name == "Rage" and "small" in wrong):
        x = low_cut(x, RUMBLE_CUT)
        did.append("cut under %.0f Hz" % RUMBLE_CUT)
    if name == "Rage" and "small" in wrong:
        x = voice(x)
        did.append("overtones")
    if start_level(x) > START_DB:
        x = fade_start(x)
        did.append("start faded")
    if end_level(x) > END_DB:
        x = fade_end(x)
        did.append("end faded")
    x = level(x - x.mean(0))
    most = db(loudest_volume(row, x) * BUS[row["Bus"]])
    if loudness(speakers(x)) + most < PLAN[name] - REACH_SHORT:
        lo, hi = 0.0, 12.0
        for _ in range(14):
            d = 0.5 * (lo + hi)
            y = level(press(x, d))
            lo, hi = (d, hi) if loudness(speakers(y)) + most < PLAN[name] else (lo, d)
        x = y
        did.append("peaks rounded %.1f dB" % d)
    if not did:
        did.append("level")
    return whole(x) / 32768.0, did


# -------------------------------------------------------------------- main

def bite():
    """Each rule broken once, on a clip that passes it. Nothing is written."""
    table = rows()
    clips = {n: read(path_of(table[n])) for n in
             ("Hit_Heavy", "Rage", "Whoosh_Heavy", "KO", "Boss_Enrage")}
    t = np.arange(SR * 3)[:, None] / SR
    heavy, rage, swing = clips["Hit_Heavy"], clips["Rage"], clips["Whoosh_Heavy"]
    thin = level(clips["KO"] * np.where(np.abs(clips["KO"]) > 0.4, 1.0, 0.4))
    late = np.vstack([np.zeros((int(0.02 * SR), 1)), swing])
    louder = dict(table["Hit_Heavy"], Volume="1.00")
    clipping = dict(table["Boss_Enrage"], Volume="1.40")
    cases = [
        ("peak", "Hit_Heavy", table["Hit_Heavy"], heavy * 0.5),
        ("centre", "Hit_Heavy", table["Hit_Heavy"], heavy * 0.9 + 0.02),
        ("rumble", "Hit_Heavy", table["Hit_Heavy"],
         level(heavy + 0.4 * np.sin(2 * np.pi * 18.0 * t[:len(heavy)]))),
        ("small", "Rage", table["Rage"],
         level(still(rage, lambda f: 1.0 / np.sqrt(1.0 + (f / 70.0) ** 8)))),
        ("reach", "KO", table["KO"], thin),
        ("start", "Hit_Heavy", table["Hit_Heavy"], heavy[np.abs(heavy).max(1).argmax():]),
        ("end", "Boss_Enrage", table["Boss_Enrage"], clips["Boss_Enrage"][:int(0.3 * SR)]),
        ("volume", "Hit_Heavy", louder, heavy),
        ("loud", "Boss_Enrage", clipping, clips["Boss_Enrage"]),
        ("lead", "Whoosh_Heavy", table["Whoosh_Heavy"], late),
        ("late", "Hit_Heavy", table["Hit_Heavy"],
         np.vstack([np.zeros((int(0.02 * SR), 1)), heavy])),
        ("snap", "Hit_Heavy", table["Hit_Heavy"],
         level(still(heavy, lambda f: 1.0 / np.sqrt(1.0 + (f / 900.0) ** 8)))),
    ]
    caught = 0
    for rule, name, row, x in cases:
        whole_row = {**faults(name, table[name], clips[name]),
                     **off_table(name, table[name], clips[name])}
        found = {**faults(name, row, x), **off_table(name, row, x)}
        ok = rule in found and rule not in whole_row
        caught += ok
        print("  %-7s %s: %s" % ("caught" if ok else "MISSED", rule,
                                 found.get(rule, "nothing said")))
    print("%d of %d sabotages caught" % (caught, len(cases)))
    return 0 if caught == len(cases) else 1


def main():
    if "--bite" in sys.argv:
        return bite()
    check, quiet = "--check" in sys.argv, "--quiet" in sys.argv
    table, bad, changed = rows(), [], 0
    cues = [n for n, r in table.items() if r["Bus"] != "Music"]
    missing = set(cues) ^ set(PLAN)
    if missing:
        bad.append("in the plan or in the table, not both: %s" % ", ".join(sorted(missing)))
    files = {os.path.realpath(path_of(table[n])) for n in cues}
    for p in glob.glob(os.path.join(AUDIO, "**", "S_*.wav"), recursive=True):
        if os.path.realpath(p) not in files:
            bad.append("%s has no row" % os.path.relpath(p, AUDIO))
    if not quiet:
        print("%-15s %6s  %6s %6s  %s" % ("cue", "plan", "Volume", "wants", ""))
    # UI_Tap before UI_Back, which is made from it.
    tap = None
    for name in sorted((n for n in cues if n in PLAN), key=lambda n: n != "UI_Tap"):
        row, did = table[name], []
        x = read(path_of(row))
        if not check:
            y, did = master(name, row, x, tap)
            if did:
                write(path_of(row), y)
                changed += 1
                x = y
            if "--unity" in sys.argv:
                twin = os.path.join(UNITY, os.path.relpath(path_of(row), AUDIO))
                os.makedirs(os.path.dirname(twin), exist_ok=True)
                write(twin, x)
        if name == "UI_Tap":
            tap = x
        wrong = {**faults(name, row, x), **off_table(name, row, x)}
        bad += ["%s: %s" % (name, w) for w in wrong.values()]
        if not quiet:
            print("%-15s %6.1f  %6s %6.2f  %s" % (name, PLAN[name], row["Volume"],
                                                 wanted_volume(name, row, x), ", ".join(did)))
    print()
    for b in bad:
        print("  " + b)
    if not check:
        print("%d of %d clips changed" % (changed, len(cues)))
    print("%d effects, %s" % (len(cues), "all on the plan" if not bad else "%d faults" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
