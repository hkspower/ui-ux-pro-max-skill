# SAUD - the souq fight, playable in Blender.
#
#   TO PLAY: press the play button (>) at the
#   top of this panel, or put the mouse over
#   this panel and press Alt+P (Mac: Option+P).
#
#   Move    W A S D  or the arrow keys
#   Punch   J
#   Kick    K
#   Block   L   (press as a blow lands: parry)
#   Again   R   (when the fight is over)
#   Leave   Esc
#
#   العب: اضغط زر التشغيل أعلى هذه اللوحة
#
# The fight's numbers were read from the game's
# own tables when this file was built.

import io
import json
import math
import random
import time
import traceback

import blf
import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

# --------------------------------------------------------- the game's rules
# Source/SaudFighter: SaudTypes.h, FighterBase.cpp, SaudCharacter.cpp,
# EnemyFighter.cpp, WaveDirector.cpp, SaudStrikes.h, SaudArena.h, SaudSteer.h,
# SaudFeel.h, SaudCamera.h.  Metres and seconds.
STAMINA_REGEN, BLOCK_DRAIN = 24.0, 13.0
BLOCK_DAMAGE, BLOCK_STAMINA, BLOCK_PUSH = 0.20, 14.0, 0.30
PARRY_WINDOW, PARRY_STAGGER, PARRY_PUSH, PARRY_SHOW = 0.20, 0.46, 2.6, 0.30
PARRY_INVULN, PARRY_STAMINA = 0.30, 18.0
COMBO_WINDOW, COMBO_RESET = 0.95, 1.7
HIT_STUN_LIGHT, HIT_STUN_HEAVY = 0.22, 0.34
DOWN_SECONDS, DYING_SECONDS, GETUP_SECONDS, GETUP_MERCY = 0.85, 1.05, 0.60, 0.60
KNOCKDOWN_CHANCE = 0.45
MAX_ATTACKERS = 2
CROWD_LINE = 0.70
BLOCK_SPEED_PLAYER, BLOCK_SPEED_ENEMY = 0.38, 0.40
FREE_BEYOND, FREE_BAND = 12.0, 1.0
CLINCH, KNEE_RANGE = 0.90, 1.20
AIM_COS, AIM_REACH, AIM_PER_DEG = 0.5, 4.0, 0.03
HITSTOP_LIGHT, HITSTOP_HEAVY, HITSTOP_PARRY = 0.065, 0.120, 0.140
SHAKE_LIGHT, SHAKE_HEAVY, SHAKE_KNOCKDOWN, SHAKE_BLOCK, SHAKE_PARRY = 9, 17, 22, 5, 15
SHAKE_DECAY, PUNCH_LIGHT, PUNCH_HEAVY, PUNCH_DECAY, PUNCH_ZOOM = 46.0, 0.45, 1.0, 3.4, 0.045
BLOCK_GIVE_LIGHT, BLOCK_GIVE_HEAVY = 0.20, 0.30
FLASH_SECONDS = 0.06               # the game holds half of 0.09 and fades; here it is on or off
LAST_MAN_SECONDS, LAST_MAN_SPEED = 0.55, 0.34
WARN_RADIUS, WARN_CENTRE, WARN_HZ = 0.52 * 180 / 148, 0.60 * 180 / 148, 30 / 6.2831853
DENIED_SECONDS = 0.40
ACCEL, BRAKE = 60.0, 40.0          # the character movement's
LUNGE = 0.20                       # how far a strike steps in

# which clip a blow gives the man it lands on
BLOWS = {"Jab": "HeadStraightLight", "Cross": "HeadStraight", "Hook": "HeadSide", "Kick": "BodySide",
         "Knee": "BodyFront", "Uppercut": "HeadStraight", "Elbow": "HeadSide", "LowKick": "Leg"}
HIT_CLIPS = {"HeadStraightLight": "Hit_Head_Straight_Light", "HeadStraight": "Hit_Head_Straight",
             "HeadSide": "Hit_Head_Side", "BodyFront": "Hit_Body_Front", "BodySide": "Hit_Body_Side",
             "Leg": "Hit_Leg"}
BLOW_HEIGHT = {"HeadStraightLight": 1.56, "HeadStraight": 1.56, "HeadSide": 1.55, "BodyFront": 1.10,
               "BodySide": 1.15, "Leg": 0.55}
DIRS = ("Fwd", "FwdLeft", "Left", "BackLeft", "Back", "BackRight", "Right", "FwdRight")
LOOPS = {"Guard", "Block"} | {p + d for p in ("Walk_", "Run_") for d in DIRS}

IDLE, WALK, ATTACK, HIT, DOWN, DEAD = "idle", "walk", "attack", "hit", "down", "dead"

# the comic's colours, as the screen shows them
INK = (0.04, 0.02, 0.05, 1.0)
PANEL = (0.106, 0.063, 0.125, 0.94)
CREAM = (0.965, 0.918, 0.859, 1.0)
LIME = (0.561, 0.839, 0.200, 1.0)
CYAN = (0.184, 0.765, 0.910, 1.0)
RED = (0.902, 0.239, 0.212, 1.0)
GOLD = (1.0, 0.80, 0.18, 1.0)
TROUGH = (0.20, 0.14, 0.22, 1.0)

ARABIC_NAMES = {"Saud": "سعود", "Thug": "بلطجي", "Brawler": "مشاكس"}


# ------------------------------------------------------------- Arabic text
# Blender draws text left to right with no joining, so each Arabic string is
# shaped into its joined forms here and reversed.
_AR = {
    "ء": "\uFE80", "آ": "\uFE81\uFE82", "أ": "\uFE83\uFE84", "ؤ": "\uFE85\uFE86",
    "إ": "\uFE87\uFE88", "ئ": "\uFE89\uFE8A\uFE8B\uFE8C", "ا": "\uFE8D\uFE8E",
    "ب": "\uFE8F\uFE90\uFE91\uFE92", "ة": "\uFE93\uFE94", "ت": "\uFE95\uFE96\uFE97\uFE98",
    "ث": "\uFE99\uFE9A\uFE9B\uFE9C", "ج": "\uFE9D\uFE9E\uFE9F\uFEA0", "ح": "\uFEA1\uFEA2\uFEA3\uFEA4",
    "خ": "\uFEA5\uFEA6\uFEA7\uFEA8", "د": "\uFEA9\uFEAA", "ذ": "\uFEAB\uFEAC", "ر": "\uFEAD\uFEAE",
    "ز": "\uFEAF\uFEB0", "س": "\uFEB1\uFEB2\uFEB3\uFEB4", "ش": "\uFEB5\uFEB6\uFEB7\uFEB8",
    "ص": "\uFEB9\uFEBA\uFEBB\uFEBC", "ض": "\uFEBD\uFEBE\uFEBF\uFEC0", "ط": "\uFEC1\uFEC2\uFEC3\uFEC4",
    "ظ": "\uFEC5\uFEC6\uFEC7\uFEC8", "ع": "\uFEC9\uFECA\uFECB\uFECC", "غ": "\uFECD\uFECE\uFECF\uFED0",
    "ف": "\uFED1\uFED2\uFED3\uFED4", "ق": "\uFED5\uFED6\uFED7\uFED8", "ك": "\uFED9\uFEDA\uFEDB\uFEDC",
    "ل": "\uFEDD\uFEDE\uFEDF\uFEE0", "م": "\uFEE1\uFEE2\uFEE3\uFEE4", "ن": "\uFEE5\uFEE6\uFEE7\uFEE8",
    "ه": "\uFEE9\uFEEA\uFEEB\uFEEC", "و": "\uFEED\uFEEE", "ى": "\uFEEF\uFEF0",
    "ي": "\uFEF1\uFEF2\uFEF3\uFEF4",
    # lam with alef, drawn as one shape
    "\uE000": "\uFEF5\uFEF6", "\uE001": "\uFEF7\uFEF8", "\uE002": "\uFEF9\uFEFA", "\uE003": "\uFEFB\uFEFC",
}


def arabic(text):
    for pair, one in (("لآ", "\uE000"), ("لأ", "\uE001"), ("لإ", "\uE002"), ("لا", "\uE003")):
        text = text.replace(pair, one)
    out = []
    for i, ch in enumerate(text):
        forms = _AR.get(ch)
        if forms is None:
            out.append(ch)
            continue
        prev = _AR.get(text[i - 1]) if i > 0 else None
        nxt = _AR.get(text[i + 1]) if i + 1 < len(text) else None
        joined_before = prev is not None and len(prev) == 4 and len(forms) >= 2
        joined_after = len(forms) == 4 and nxt is not None and len(nxt) >= 2
        if joined_before and joined_after:
            out.append(forms[3])
        elif joined_before:
            out.append(forms[1])
        elif joined_after:
            out.append(forms[2])
        else:
            out.append(forms[0])
    return "".join(reversed(out))


def arabic_number(n):
    return "".join("٠١٢٣٤٥٦٧٨٩"[int(c)] for c in str(n))


# ------------------------------------------------------------------ maths
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def dir_of(a):
    return Vector((math.cos(a), math.sin(a)))


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease(dt, tau):
    return 1.0 if tau <= 0 else 1.0 - math.exp(-dt / tau)


def in_hitbox(origin, facing, target, reach, lateral, behind=0.6, over=0.6):
    d = target - origin
    forward = d.dot(facing)
    across = abs(d.x * facing.y - d.y * facing.x)
    return -behind <= forward <= reach + over and across <= lateral


def blend_pose(a, b, t):
    """Two poses (bones x [location 3, rotation 4]) t of the way from a to b."""
    out = a + (b - a) * t
    qa, qb = a[:, 3:], b[:, 3:]
    qb = np.where((qa * qb).sum(axis=1, keepdims=True) < 0, -qb, qb)
    q = qa + (qb - qa) * t
    out[:, 3:] = q / np.linalg.norm(q, axis=1, keepdims=True)
    return out


# ------------------------------------------------------------------ clips
class Clips:
    def __init__(self, blob, bones, gait, upper):
        data = np.load(io.BytesIO(blob), allow_pickle=False)
        self.clips = {k: data[k].astype(np.float32) for k in data.files}
        self.bones = bones
        self.gait = gait                    # a clip's own ground speed, m/s
        self.upper = np.array(upper, bool)  # spine and up, for walking while blocking

    def find(self, clipset, name):
        for key in (clipset + "/" + name, "Saud/" + name, clipset + "/Guard"):
            if key in self.clips:
                return key
        return "Saud/Guard"

    def sample(self, key, t):
        frames = self.clips[key]
        n = len(frames)
        if key.split("/", 1)[1] in LOOPS:
            f = (t * 30.0) % n
            i = int(f) % n
            j = (i + 1) % n
        else:
            f = clamp(t * 30.0, 0.0, n - 1)
            i = int(f)
            j = min(i + 1, n - 1)
        u = f - int(f)
        return blend_pose(frames[i], frames[j], u) if u > 1e-4 else frames[i].copy()

    def length(self, key):
        return max(1, len(self.clips[key]) - 1) / 30.0


# --------------------------------------------------------------- fighters
class Fighter:
    def __init__(self, game, rig_name, row, clipset):
        self.game, self.row, self.clipset = game, row, clipset
        self.spec = game.rules["fighters"][row]
        self.rig = bpy.data.objects[rig_name]
        self.mesh = next(c for c in self.rig.children if c.type == "MESH")
        # his own colours, kept on him: a file saved in mid-flash stays white otherwise
        if "saud_own" not in self.mesh:
            self.mesh["saud_own"] = "\n".join(s.material.name for s in self.mesh.material_slots)
        self.materials = [bpy.data.materials[n] for n in self.mesh["saud_own"].split("\n")]
        self.reset(Vector((0, 0)), Vector((0, -1)))

    def reset(self, pos, facing):
        self.pos, self.facing = Vector(pos), Vector(facing).normalized()
        self.vel, self.push = Vector((0, 0)), Vector((0, 0))
        self.health = self.max_health = float(self.spec["health"])
        self.stamina = self.max_stamina = float(self.game.rules["stamina"])
        self.state = IDLE
        self.attack, self.attack_t, self.attack_hit = None, 0.0, False
        self.hit_left = self.down_left = self.getup_left = self.invuln = 0.0
        self.parry_left = self.parry_show = self.block_give = self.flash = 0.0
        self.give_heavy = False
        self.blocking = False
        self.reel, self.down_clip = "Hit_Head_Straight", "Down"
        self.dead_t = 0.0
        self.serial = 0
        self.clip_key, self.clip_t, self.blend = None, 0.0, 1.0
        self.pose = self.pose_from = None
        self.gait_dir = 0
        self.show(True)
        self.set_flash(False)

    # -- what he can do
    @property
    def alive(self):
        return self.health > 0

    @property
    def busy(self):
        return self.state in (ATTACK, HIT, DOWN, DEAD)

    def speed(self):
        return self.spec["speed"]

    def show(self, on):
        self.visible = on
        self.mesh.hide_viewport = not on
        self.mesh.hide_render = not on

    def set_flash(self, on):
        want = self.game.white if on else None
        for slot, own in zip(self.mesh.material_slots, self.materials):
            material = want or own
            if slot.material != material:
                slot.material = material

    def start_attack(self, name):
        cost = self.game.rules["attacks"][name]["stamina"]
        if self.busy or self.stamina < cost:
            return False
        self.stamina -= cost
        self.state = ATTACK
        self.attack, self.attack_t, self.attack_hit = name, 0.0, False
        self.blocking = False
        self.serial += 1
        return True

    # -- a frame
    def tick(self, dt):
        regen = -BLOCK_DRAIN if self.blocking else STAMINA_REGEN
        self.stamina = clamp(self.stamina + regen * dt, 0.0, self.max_stamina)
        for name in ("parry_left", "parry_show", "block_give", "invuln", "getup_left"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.state == ATTACK:
            a = self.game.rules["attacks"][self.attack]
            self.attack_t += dt
            if a["startup"] <= self.attack_t < a["startup"] + a["active"]:
                self.pos += self.facing * (LUNGE / a["active"] * dt)
                if not self.attack_hit:
                    self.resolve_hit(self.attack, a)
            if self.state == ATTACK and self.attack_t >= a["startup"] + a["active"] + a["recovery"]:
                self.attack, self.state = None, IDLE
        elif self.state == HIT:
            self.hit_left -= dt
            if self.hit_left <= 0:
                self.state = IDLE
        elif self.state == DOWN:
            self.down_left -= dt
            if self.down_left <= 0:
                if self.health <= 0:
                    self.state, self.dead_t = DEAD, 0.0
                else:
                    self.state, self.invuln, self.getup_left = IDLE, GETUP_MERCY, GETUP_SECONDS
        elif self.state == DEAD:
            self.dead_t += dt
        s = self.push.length
        if s > 1e-4:
            s2 = max(0.0, s - (24.0 * s + 40.0) * dt)
            self.push *= s2 / s
            self.pos += self.push * dt

    def move(self, want, dt):
        """Walk toward the velocity wanted, as the character movement does."""
        change = want - self.vel
        most = (ACCEL if want.length > self.vel.length else BRAKE) * dt
        if change.length > most:
            change *= most / change.length
        self.vel += change
        self.pos += self.vel * dt

    def resolve_hit(self, name, a):
        for t in self.game.targets_of(self):
            if not t.alive or t.invuln > 0 or t.state in (DOWN, DEAD):
                continue
            if in_hitbox(self.pos, self.facing, t.pos, a["reach"], a["lateral"]):
                self.attack_hit = True
                t.receive_hit(self, name, a)
                return

    def receive_hit(self, attacker, name, a):
        if not self.alive or self.invuln > 0:
            return
        game = self.game
        to_him = attacker.pos - self.pos
        blow = BLOWS[name]
        point = self.pos + to_him.normalized() * 0.25
        impact = Vector((point.x, point.y, game.ground + BLOW_HEIGHT[blow]))
        guarding = self.blocking and self.facing.dot(to_him) > 0 and self.state != ATTACK
        if guarding and self.parry_left > 0 and attacker.state == ATTACK:
            self.parry_left, self.invuln = 0.0, PARRY_INVULN
            self.stamina = min(self.max_stamina, self.stamina + PARRY_STAMINA)
            self.parry_show, self.block_give = PARRY_SHOW, 0.0
            self.serial += 1
            attacker.state, attacker.hit_left, attacker.attack = HIT, PARRY_STAGGER, None
            attacker.push = self.facing * PARRY_PUSH
            attacker.reel = "Parried"
            attacker.serial += 1
            game.on_blow("parry", self, attacker, a["heavy"], False, impact)
            return
        damage = a["damage"] * attacker.spec["power"] * random.uniform(0.92, 1.10)
        if guarding:
            damage *= BLOCK_DAMAGE
        damage = max(1, round(damage))
        push = a["knockback"]
        if guarding:
            self.stamina = max(0.0, self.stamina - BLOCK_STAMINA)
            self.push = attacker.facing * (push * BLOCK_PUSH)
            if self.state in (IDLE, WALK):
                self.block_give = BLOCK_GIVE_HEAVY if a["heavy"] else BLOCK_GIVE_LIGHT
                self.give_heavy = a["heavy"]
                self.serial += 1
            game.on_blow("block", self, attacker, a["heavy"], False, impact)
            return
        self.health = max(0.0, self.health - damage)
        self.state = HIT
        self.hit_left = HIT_STUN_HEAVY if a["heavy"] else HIT_STUN_LIGHT
        self.attack = None
        self.attack_hit = True
        self.push = attacker.facing * push
        self.reel = HIT_CLIPS[blow]
        self.getup_left = 0.0
        self.serial += 1
        down = self.health <= 0 or (a["heavy"] and random.random() < KNOCKDOWN_CHANCE)
        if down:
            self.state = DOWN
            self.down_left = DYING_SECONDS if self.health <= 0 else DOWN_SECONDS
            self.down_clip = ("Death" if self.health <= 0 else "Down_Side" if blow == "HeadSide"
                              else "Down_Fold" if blow == "BodyFront" else "Down")
        game.on_blow("hit", self, attacker, a["heavy"], down, impact)

    # -- what he shows
    def pick(self):
        """The clip for this moment: (name, time or None to run on, upper clip)."""
        game = self.game
        speed = self.vel.length
        if self.state == ATTACK:
            a = game.rules["attacks"][self.attack]
            total = a["startup"] + a["active"] + a["recovery"]
            key = game.clips.find(self.clipset, self.attack)
            return self.attack, self.attack_t * game.clips.length(key) / total, None
        if self.state == HIT:
            return self.reel, None, None
        if self.state in (DOWN, DEAD):
            return self.down_clip, None, None
        if self.parry_show > 0:
            return "Parry", None, None
        walking = speed >= 0.40
        if self.blocking:
            upper = "Block"
            if self.block_give > 0:
                upper = "Block_Hit_Heavy" if self.give_heavy else "Block_Hit_Light"
            return (self.gait(), None, upper) if walking else (upper, None, None)
        if walking:
            return self.gait(), None, None
        if self.getup_left > 0:
            return "GetUp", None, None
        if self is game.player and game.phase == "won":
            return "Victory", None, None
        return "Guard", None, None

    def gait(self):
        run = self.vel.length ** 2 > 0.45 * self.speed() ** 2
        off = wrap(math.atan2(self.vel.y, self.vel.x) - math.atan2(self.facing.y, self.facing.x))
        held = wrap(off - self.gait_dir * math.pi / 4)
        if abs(held) > math.radians(27.5):
            self.gait_dir = int(round(off / (math.pi / 4))) % 8
        return ("Run_" if run else "Walk_") + DIRS[self.gait_dir]

    def animate(self, dt):
        clips = self.game.clips
        name, t, upper = self.pick()
        key = clips.find(self.clipset, name)
        mark = (key, upper, self.serial)
        if mark != self.clip_key:
            # a walk cycle carries on through a change of direction
            same_gait = (self.clip_key is not None and self.clip_key[2] == self.serial
                         and name.startswith(("Walk_", "Run_"))
                         and self.clip_key[0].split("/", 1)[1].startswith(("Walk_", "Run_")))
            self.pose_from = self.pose
            self.blend = 0.0 if self.pose is not None else 1.0
            if not same_gait:
                self.clip_t = 0.0
            self.clip_key = mark
        short = key.split("/", 1)[1]
        rate = 1.0
        if short.startswith(("Walk_", "Run_")):
            own = clips.gait.get(key, 0.0)
            if own > 0.3:
                rate = clamp(self.vel.length / own, 0.6, 1.6)
        self.clip_t += dt * rate
        target = clips.sample(key, self.clip_t if t is None else t)
        if upper:
            held = clips.sample(clips.find(self.clipset, upper), self.clip_t)
            target[clips.upper] = held[clips.upper]
        if self.blend < 1.0:
            self.blend = min(1.0, self.blend + dt / 0.09)
            self.pose = blend_pose(self.pose_from, target, smooth(self.blend))
        else:
            self.pose = target

    def apply(self):
        bones = self.rig.pose.bones
        bones.foreach_set("location", np.ascontiguousarray(self.pose[:, :3]).ravel())
        bones.foreach_set("rotation_quaternion", np.ascontiguousarray(self.pose[:, 3:]).ravel())
        self.rig.update_tag()
        self.rig.location = (self.pos.x, self.pos.y, self.game.ground)
        self.rig.rotation_euler = (0, 0, math.atan2(self.facing.x, -self.facing.y))


class Player(Fighter):
    def __init__(self, game, rig_name):
        super().__init__(game, rig_name, "Saud", "Saud")

    def reset(self, pos, facing):
        super().reset(pos, facing)
        self.chain_step, self.chain_window, self.low_next = 0, 0.0, False
        self.kept = None
        self.free = False

    def nearest(self):
        men = [e for e in self.game.enemies if e.alive]
        return min(men, key=lambda e: (e.pos - self.pos).length, default=None)

    def aim_at(self, stick):
        if stick.length_squared <= 0.04:
            return None
        way = stick.normalized()
        best = None
        for man in self.game.enemies:
            if not man.alive or man.invuln > 0:
                continue
            to = man.pos - self.pos
            d = to.length
            cos = to.dot(way) / d if d > 0.01 else 1.0
            if d > AIM_REACH or cos < AIM_COS:
                continue
            score = d + AIM_PER_DEG * math.degrees(math.acos(clamp(cos, -1, 1)))
            if best is None or score < best[0]:
                best = (score, man)
        return best[1] if best else None

    def throw(self, press, stick):
        man = self.aim_at(stick) or self.nearest()
        distance = 1e9
        if man:
            to = man.pos - self.pos
            distance = to.length
            if distance > 0.01:
                self.facing = to / distance
        elif stick.length_squared > 0.04:
            self.facing = stick.normalized()
        if press == "punch":
            self.chain_step = (self.chain_step + 1) % 4 if self.chain_window > 0 else 0
            self.chain_window, self.low_next = COMBO_WINDOW, True
            name = "Elbow" if distance < CLINCH else ("Jab", "Cross", "Hook", "Uppercut")[self.chain_step]
        else:
            after = self.low_next and self.chain_window > 0
            self.low_next = False
            if distance < (CLINCH if after else KNEE_RANGE):
                name = "Knee"
            else:
                name = "LowKick" if after else "Kick"
        if not self.start_attack(name) and not self.busy:
            self.game.denied = DENIED_SECONDS

    def press(self, what):
        stick = self.game.wish()
        if self.state == ATTACK:
            self.kept = (what, stick)
        elif not self.busy:
            self.kept = None
            self.throw(what, stick)

    def guard(self, down):
        if not down:
            self.blocking = False
            return
        self.kept = None
        if not self.busy:
            self.blocking = True
            self.parry_left = PARRY_WINDOW
            self.serial += 1

    def update(self, dt):
        self.chain_window = max(0.0, self.chain_window - dt)
        if self.kept:
            if self.state in (IDLE, WALK):
                press, stick = self.kept
                self.kept = None
                self.throw(press, stick)
            elif self.state != ATTACK:
                self.kept = None
        self.tick(dt)
        if self.state == DEAD or self.state == DOWN or not self.alive:
            self.blocking = False
        want = Vector((0, 0))
        if not self.busy:
            wish = self.game.wish() if self.game.phase in ("fight", "clear") else Vector((0, 0))
            man = self.nearest()
            near = (man.pos - self.pos).length if man else 1e9
            self.free = near >= FREE_BEYOND - FREE_BAND if self.free else near > FREE_BEYOND
            if self.free:
                if wish.length_squared > 0.04:
                    have = math.atan2(self.facing.y, self.facing.x)
                    goal = math.atan2(wish.y, wish.x)
                    walk = 0.5 * self.speed()
                    share = clamp((self.vel.length - walk) / (self.speed() - walk), 0.0, 1.0)
                    step = math.radians(540 - 180 * share) * dt
                    self.facing = dir_of(have + clamp(wrap(goal - have), -step, step))
            elif man and near > 0.01:
                self.facing = (man.pos - self.pos) / near
            if wish.length_squared > 0:
                want = wish * self.speed() * (BLOCK_SPEED_PLAYER if self.blocking else 1.0)
                self.state = WALK
            elif self.state == WALK:
                self.state = IDLE
        self.move(want, dt)


class Enemy(Fighter):
    def __init__(self, game, rig_name, row):
        super().__init__(game, rig_name, row, "Street")

    def reset(self, pos, facing, index=0):
        super().reset(pos, facing)
        ring, side = index // 2, 1 if index % 2 == 0 else -1
        self.bearing = math.radians(side * (22 + ring * 34))
        self.lane = ring * 0.90
        self.cooldown = random.uniform(0.3, 1.0)
        self.guard_timer, self.guard_roll = 0.0, 1.0

    def update(self, dt):
        self.tick(dt)
        want = Vector((0, 0))
        if self.alive and not self.busy:
            want = self.think(dt)
        self.move(want, dt)

    def think(self, dt):
        game, player = self.game, self.game.player
        self.cooldown = max(0.0, self.cooldown - dt)
        self.guard_timer -= dt
        if self.guard_timer <= 0:
            self.guard_timer, self.guard_roll = random.uniform(0.4, 1.1), random.random()
        to = player.pos - self.pos
        distance = to.length
        if distance > 0.01:
            self.facing = to / distance
        self.blocking = (player.state == ATTACK and distance < 2.4 and self.facing.dot(to) > 0
                         and self.guard_roll < self.spec["guard"])
        if not player.alive or game.phase != "fight":
            if self.state == WALK:
                self.state = IDLE
            return Vector((0, 0))
        reach = self.spec["range"]
        if (in_hitbox(self.pos, self.facing, player.pos, reach * 0.95, 0.70, 0.0, 0.0)
                and self.cooldown <= 0 and player.state != DOWN):
            # only two may swing at once; one refused stands where it is
            if game.claim_token(self) and self.start_attack(random.choice(self.spec["moves"])):
                self.cooldown = self.spec["interval"] * random.uniform(0.75, 1.45)
            return Vector((0, 0))
        # his place round the player
        out = -to / distance if distance > 0.01 else Vector((1, 0))
        turned = Vector((out.x * math.cos(self.bearing) - out.y * math.sin(self.bearing),
                         out.x * math.sin(self.bearing) + out.y * math.cos(self.bearing)))
        want_at = player.pos + turned * (reach * 0.70 + self.lane)
        if distance > 9.5:
            want_at = player.pos.copy()
        for other in game.enemies:
            if other is not self and other.alive:
                gap = want_at - other.pos
                if gap.length < 1.4:
                    want_at = other.pos + (gap.normalized() if gap.length > 0.01 else Vector((1, 0))) * 1.4
        want_at = game.clamp_to_arena(want_at)
        going = want_at - self.pos
        if going.length > 0.20:
            self.state = WALK
            return going.normalized() * self.speed() * (BLOCK_SPEED_ENEMY if self.blocking else 1.0)
        if self.state == WALK:
            self.state = IDLE
        return Vector((0, 0))


# ----------------------------------------------------------------- camera
class Camera:
    HALF = math.tan(math.radians(45)) * 0.80

    def __init__(self, game, yaw):
        self.game = game
        self.yaw, self.pitch, self.arm, self.wall = yaw, math.radians(-15), 5.6, None
        self.off = Vector((0, 0))
        self.side = 0
        self.shake = self.punch = 0.0
        self.kick_age, self.kick_sign = 9.0, 1.0
        self.focus = Vector((0, 0, 0))

    def update(self, dt):
        game, player = self.game, self.game.player
        root = player.pos
        near = [e.pos for e in game.enemies if e.alive and (e.pos - root).length <= 15.0]
        want_yaw, want_pitch, want_arm, tau = self.yaw, math.radians(-18), 5.6, 0.60
        want_focus = root
        if near:
            weights = [1.0 / (1.0 + (p - root).length / 3.0) for p in near]
            centre = sum((p * w for p, w in zip(near, weights)), Vector((0, 0))) / sum(weights)
            want_focus = root + (centre - root) * 0.40
            axis = math.atan2((centre - root).y, (centre - root).x)
            a, b = wrap(axis + math.radians(32)), wrap(axis - math.radians(32))
            da, db = abs(wrap(a - self.yaw)), abs(wrap(b - self.yaw))
            switch = math.radians(25)
            if self.side == 0:
                self.side = 1 if da <= db else -1
            elif self.side > 0 and db + switch < da:
                self.side = -1
            elif self.side < 0 and da + switch < db:
                self.side = 1
            want_yaw = a if self.side > 0 else b
            want_pitch, tau = math.radians(-15), 0.35
            need = 5.2
            for p in [root] + near:
                d = p - want_focus
                along = d.x * math.cos(want_yaw) + d.y * math.sin(want_yaw)
                across = -d.x * math.sin(want_yaw) + d.y * math.cos(want_yaw)
                need = max(need, abs(across) / self.HALF - along)
            want_arm = min(need, 11.5)
        else:
            run = min(1.0, player.vel.length / player.speed())
            want_arm = 5.6 + (7.4 - 5.6) * run
            if player.vel.length > 0.6:
                behind = math.atan2(player.vel.y, player.vel.x)
                step = math.radians(110) * run * dt
                want_yaw = self.yaw + clamp(wrap(behind - self.yaw), -step, step)
                tau = 0.0
                ahead = player.vel * 0.30
                want_focus = root + (ahead if ahead.length <= 1.4 else ahead.normalized() * 1.4)
        self.yaw = wrap(self.yaw + wrap(want_yaw - self.yaw) * ease(dt, tau))
        self.pitch += (want_pitch - self.pitch) * ease(dt, 0.40)
        self.arm += (want_arm - self.arm) * ease(dt, 0.40)
        self.off += (want_focus - root - self.off) * ease(dt, 0.15)
        self.focus = Vector((root.x + self.off.x, root.y + self.off.y, game.ground + 1.70))

    def apply(self, rv3d, space, dt):
        """Put the view where the camera is; dt is real time."""
        f = Vector((math.cos(self.pitch) * math.cos(self.yaw), math.cos(self.pitch) * math.sin(self.yaw),
                    math.sin(self.pitch)))
        arm = self.arm
        hit = self.game.walls.ray_cast(self.focus, -f, arm + 0.4) if self.game.walls else None
        free = arm if not hit or hit[0] is None else max(0.8, hit[3] - 0.4)
        if self.wall is None:
            self.wall = min(arm, free)
        target = min(arm, free)
        self.wall += (target - self.wall) * ease(dt, 0.08 if target < self.wall else 0.50)
        arm = min(self.wall, free)
        self.shake = max(0.0, self.shake - SHAKE_DECAY * dt)
        self.punch = max(0.0, self.punch - PUNCH_DECAY * dt)
        self.kick_age += dt
        t = self.game.real
        deg = self.shake / 720.0 * 58.7
        pitch = math.radians(deg) * 0.5 * (math.sin(t * 71) + math.sin(t * 113 + 1.7))
        yaw = math.radians(deg) * 0.5 * (math.sin(t * 83 + 0.6) + math.sin(t * 127 + 2.9))
        roll = 0.0
        if self.kick_age < 1.0:
            fall = math.exp(-self.kick_age / 0.12)
            roll = self.kick_sign * math.radians(3.5) * fall * math.cos(2 * math.pi * 7 * self.kick_age)
            arm *= 1.0 - 0.10 * fall
        quat = f.to_track_quat("-Z", "Y")
        rv3d.view_perspective = "PERSP"
        rv3d.view_rotation = quat @ Euler((pitch, yaw, roll)).to_quaternion()
        rv3d.view_location = self.focus
        rv3d.view_distance = arm
        space.lens = 36.0 * (1.0 + smooth(self.punch) * PUNCH_ZOOM)

    def right(self):
        return Vector((math.sin(self.yaw), -math.cos(self.yaw)))

    def forward(self):
        return dir_of(self.yaw)


# ------------------------------------------------------------------- game
KEYS_MOVE = {"W": (0, 1), "S": (0, -1), "A": (-1, 0), "D": (1, 0),
             "UP_ARROW": (0, 1), "DOWN_ARROW": (0, -1), "LEFT_ARROW": (-1, 0), "RIGHT_ARROW": (1, 0)}


class Game:
    def __init__(self, scene):
        self.rules = json.loads(scene["saud_rules"])
        meta = self.rules["anim"]
        self.clips = Clips(bytes(scene["saud_clips"]), meta["bones"], meta["gait"], meta["upper"])
        arena = self.rules["arena"]
        self.centre = Vector(arena["centre"])
        self.radius, self.spawn, self.ground = arena["radius"], arena["spawn"], arena["ground"]
        self.white = bpy.data.materials.get("SaudFlash")
        rigs = self.rules["rigs"]
        self.player = Player(self, rigs["Saud"])
        self.pool = {row: [Enemy(self, n, row) for n in rigs[row]] for row in ("Thug", "Brawler")}
        self.walls = self.build_walls()
        self.hud = Hud()
        self.keys = set()
        self.reset()

    def build_walls(self):
        """The still things round the fight, for the camera to stay out of."""
        verts, polys = [], []
        fighters = {f.mesh for f in [self.player] + [e for p in self.pool.values() for e in p]}
        for obj in bpy.context.scene.objects:
            if obj.type != "MESH" or obj in fighters or obj.hide_viewport:
                continue
            corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            if max(c.z for c in corners) < self.ground + 0.6:
                continue
            xs, ys = [c.x for c in corners], [c.y for c in corners]
            near = Vector((clamp(self.centre.x, min(xs), max(xs)), clamp(self.centre.y, min(ys), max(ys))))
            if (near - self.centre).length > self.radius + 14:
                continue
            base = len(verts)
            mw = obj.matrix_world
            verts.extend(mw @ v.co for v in obj.data.vertices)
            polys.extend([base + i for i in p.vertices] for p in obj.data.polygons)
        return BVHTree.FromPolygons(verts, polys) if polys else None

    def everyone(self):
        return [self.player] + [e for group in self.pool.values() for e in group]

    def reset(self):
        start = self.centre.copy()
        self.player.reset(start, Vector((0, 1)))
        self.enemies = []
        for group in self.pool.values():
            for e in group:
                e.reset(self.centre, Vector((0, -1)))
                e.show(False)
        self.camera = Camera(self, math.radians(self.rules["arena"]["yaw"]))
        self.real = self.hitstop = self.slow = self.denied = 0.0
        self.trail = self.player.health
        self.combo, self.combo_left = 0, 0.0
        self.sparks, self.flashes = [], []
        self.wave, self.phase, self.phase_t = -1, "fight", 0.0
        self.slowed = False
        self.next_wave()

    def next_wave(self):
        self.wave += 1
        rows = self.rules["waves"][self.wave]
        self.enemies = []
        used = {}
        for i, row in enumerate(rows):
            man = self.pool[row][used.get(row, 0)]
            used[row] = used.get(row, 0) + 1
            angle = self.camera.yaw + i / len(rows) * 2 * math.pi + math.radians(random.uniform(-18, 18))
            pos = self.centre + dir_of(angle) * self.spawn
            man.reset(pos, (self.player.pos - pos).normalized(), i)
            self.enemies.append(man)
        self.phase, self.phase_t, self.slowed = "fight", 0.0, False

    def targets_of(self, who):
        return self.enemies if who is self.player else [self.player]

    def clamp_to_arena(self, p):
        d = p - self.centre
        return self.centre + d * (self.radius / d.length) if d.length > self.radius else p

    def claim_token(self, who):
        holders = [e for e in self.enemies if e.alive and e.state == ATTACK and e is not who]
        if who.state == ATTACK:
            return True
        player = self.player
        to = who.pos - player.pos
        d = to.length
        fx, fy = player.facing
        bearing = abs(math.degrees(math.atan2(-to.x * fy + to.y * fx, to.x * fx + to.y * fy)))
        line = player.pos - who.pos
        for other in self.enemies:
            if other is who or not other.alive or line.length < 0.01:
                continue
            way = line / line.length
            rel = other.pos - who.pos
            along = rel.dot(way)
            if 0 < along < line.length and abs(rel.x * -way.y + rel.y * way.x) < CROWD_LINE:
                return False
        reach = max(0.40, who.spec["range"])
        score = max(0.0, 1.0 - abs(d - reach) / reach) + (0.25 if bearing <= 90 else 0.0)
        behind = bearing > 120
        behind_held = 0
        for h in holders:
            t = h.pos - player.pos
            if abs(math.degrees(math.atan2(-t.x * fy + t.y * fx, t.x * fx + t.y * fy))) > 120:
                behind_held += 1
        return score > 0 and len(holders) < MAX_ATTACKERS and not (behind and behind_held >= 1)

    # -- what a blow does to the picture
    def on_blow(self, kind, victim, attacker, heavy, down, impact):
        cam = self.camera
        if kind == "parry":
            self.hitstop = max(self.hitstop, HITSTOP_PARRY)
            cam.shake = max(cam.shake, SHAKE_PARRY)
            cam.kick_age, cam.kick_sign = 0.0, random.choice((-1.0, 1.0))
        elif kind == "block":
            cam.shake = max(cam.shake, SHAKE_BLOCK)
        else:
            self.hitstop = max(self.hitstop, HITSTOP_HEAVY if heavy else HITSTOP_LIGHT)
            cam.shake = max(cam.shake, SHAKE_HEAVY if heavy else SHAKE_LIGHT, SHAKE_KNOCKDOWN if down else 0)
            cam.punch = max(cam.punch, PUNCH_HEAVY if heavy else PUNCH_LIGHT)
            if heavy:
                cam.kick_age, cam.kick_sign = 0.0, random.choice((-1.0, 1.0))
            victim.flash = FLASH_SECONDS
            if attacker is self.player:
                self.combo, self.combo_left = self.combo + 1, COMBO_RESET
        self.sparks.append([impact, 0.0, kind, heavy, random.uniform(0, math.tau)])
        if not self.slowed and self.enemies and not any(e.alive for e in self.enemies):
            self.slowed, self.slow = True, LAST_MAN_SECONDS

    # -- input
    def wish(self):
        x = y = 0
        for k in self.keys:
            if k in KEYS_MOVE:
                x += KEYS_MOVE[k][0]
                y += KEYS_MOVE[k][1]
        v = self.camera.forward() * clamp(y, -1, 1) + self.camera.right() * clamp(x, -1, 1)
        return v.normalized() if v.length > 0.01 else Vector((0, 0))

    def key(self, name, down, repeat=False):
        if down:
            if repeat:
                return
            self.keys.add(name)
        else:
            self.keys.discard(name)
        if name == "J" and down and self.phase in ("fight", "clear"):
            self.player.press("punch")
        elif name == "K" and down and self.phase in ("fight", "clear"):
            self.player.press("kick")
        elif name == "L" and self.phase in ("fight", "clear"):
            self.player.guard(down)
        elif name == "R" and down and self.phase in ("won", "lost"):
            self.reset()

    # -- one frame
    def step(self, dt):
        """dt is real seconds."""
        self.real += dt
        self.denied = max(0.0, self.denied - dt)
        for s in self.sparks:
            s[1] += dt
        self.sparks = [s for s in self.sparks if s[1] < 0.20]
        for f in [self.player] + self.enemies:
            f.flash = max(0.0, f.flash - dt)
        if self.hitstop > 0:
            self.hitstop -= dt
            return
        if self.slow > 0:
            self.slow -= dt
            dt *= LAST_MAN_SPEED
        self.phase_t += dt
        if self.phase == "fight":
            if not self.player.alive:
                self.phase, self.phase_t = "lost", 0.0
                self.keys -= {"L"}
            elif not any(e.alive for e in self.enemies) and all(e.state == DEAD for e in self.enemies):
                if self.wave + 1 < len(self.rules["waves"]):
                    self.phase, self.phase_t = "clear", 0.0
                else:
                    self.phase, self.phase_t = "won", 0.0
                    self.player.blocking = False
        elif self.phase == "clear" and self.phase_t > 1.6:
            self.next_wave()
        self.player.update(dt)
        for e in self.enemies:
            e.update(dt)
            if e.state == DEAD and e.dead_t > 1.4 and e.visible:
                e.show(False)
        self.separate()
        self.combo_left -= dt
        if self.combo_left <= 0:
            self.combo = 0
        self.trail = max(self.player.health, self.trail - 40 * dt)
        self.camera.update(dt)
        for f in [self.player] + self.enemies:
            if f.visible:
                f.animate(dt)

    def separate(self):
        """Nobody stands inside anybody."""
        standing = [f for f in [self.player] + self.enemies if f.alive and f.state != DOWN]
        for i, a in enumerate(standing):
            for b in standing[i + 1:]:
                d = b.pos - a.pos
                if d.length < 0.62:
                    way = d.normalized() if d.length > 0.01 else Vector((1, 0))
                    extra = 0.62 - d.length
                    share = 0.35 if a is self.player else 0.5
                    a.pos -= way * extra * share
                    b.pos += way * extra * (1 - share)
        for f in standing:
            f.pos = self.clamp_to_arena(f.pos)

    def apply(self, rv3d, space, dt):
        """Put everything on the screen's scene; dt is real seconds."""
        for f in [self.player] + self.enemies:
            if f.visible:
                f.set_flash(f.flash > 0)
                f.apply()
        self.camera.apply(rv3d, space, dt)


# -------------------------------------------------------------------- HUD
class Hud:
    def __init__(self):
        self.shader = None

    def tris(self, verts, colour):
        if self.shader is None:
            self.shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        batch = batch_for_shader(self.shader, "TRIS", {"pos": verts})
        self.shader.bind()
        self.shader.uniform_float("color", colour)
        batch.draw(self.shader)

    def poly(self, pts, colour, centre=None):
        if centre is None:
            centre = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        verts = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            verts += [centre, a, b]
        self.tris(verts, colour)

    def slant(self, x, y, w, h, skew, colour, grow=0.0, fill=1.0, start=0.0):
        """A leaning bar, x,y its bottom left."""
        x0, x1 = x + w * start, x + w * fill
        if x1 <= x0:
            return
        k = skew * grow / h if h else 0.0
        self.poly([(x0 - grow - k, y - grow), (x1 + grow - k, y - grow),
                   (x1 + grow + skew + k, y + h + grow), (x0 - grow + skew + k, y + h + grow)], colour)

    def ring(self, cx, cy, r0, r1, colour, steps=32):
        verts = []
        for i in range(steps):
            a, b = i / steps * math.tau, (i + 1) / steps * math.tau
            p = [(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                 (cx + math.cos(b) * r1, cy + math.sin(b) * r1), (cx + math.cos(b) * r0, cy + math.sin(b) * r0)]
            verts += [p[0], p[1], p[2], p[0], p[2], p[3]]
        self.tris(verts, colour)

    def star(self, cx, cy, r_out, r_in, spikes, turn, colour):
        pts = []
        for i in range(spikes * 2):
            a = turn + i * math.pi / spikes
            r = (r_out if i % 2 == 0 else r_in) * (1.0 if i % 4 else 1.18)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        self.poly(pts, colour, (cx, cy))

    def text(self, s, x, y, size, colour, align="left", outline=True):
        font = 0
        blf.size(font, size)
        width = blf.dimensions(font, s)[0]
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        if outline:
            blf.color(font, INK[0], INK[1], INK[2], colour[3])
            o = max(1.2, size * 0.07)
            for dx, dy in ((-o, -o), (o, -o), (-o, o), (o, o), (0, -o * 1.5), (0, o * 1.5),
                           (-o * 1.5, 0), (o * 1.5, 0), (o, -o * 2)):
                blf.position(font, x + dx, y + dy, 0)
                blf.draw(font, s)
        blf.color(font, *colour)
        for dx in (0.0, max(0.6, size * 0.035)):     # Blender has no bold here: drawn twice
            blf.position(font, x + dx, y, 0)
            blf.draw(font, s)
        return width

    def draw(self, game, width, height, matrix):
        gpu.state.blend_set("ALPHA")
        u = max(0.45, min(height / 900.0, width / 1500.0))

        def project(p):
            v = matrix @ p.to_4d()
            if v.w <= 0.05:
                return None
            return ((v.x / v.w * 0.5 + 0.5) * width, (v.y / v.w * 0.5 + 0.5) * height)

        self.warnings(game, project, u)
        self.sparks(game, project, u)
        self.enemy_bars(game, project, u)
        self.player_panel(game, height, u)
        self.titles(game, width, height, u)
        gpu.state.blend_set("NONE")

    def warnings(self, game, project, u):
        for e in game.enemies:
            if not (e.visible and e.state == ATTACK):
                continue
            a = game.rules["attacks"][e.attack]
            if not a["heavy"] or e.attack_t >= a["startup"]:
                continue
            centre = Vector((e.pos.x, e.pos.y, game.ground + WARN_CENTRE))
            mid, top = project(centre), project(centre + Vector((0, 0, WARN_RADIUS)))
            if mid and top:
                r = math.dist(mid, top)
                alpha = 0.85 * (0.5 + 0.5 * math.sin(game.real * math.tau * WARN_HZ))
                self.ring(mid[0], mid[1], r - 7 * u, r + 7 * u, (INK[0], INK[1], INK[2], alpha))
                self.ring(mid[0], mid[1], r - 4 * u, r + 4 * u, (GOLD[0], GOLD[1], GOLD[2], alpha))

    def sparks(self, game, project, u):
        for point, age, kind, heavy, turn in game.sparks:
            at, up = project(point), project(point + Vector((0, 0, 0.34)))
            if not at or not up:
                continue
            r = math.dist(at, up)
            if kind == "block":
                if age < 0.12:
                    k = age / 0.12
                    self.ring(at[0], at[1], r * (0.35 + 0.6 * k), r * (0.35 + 0.6 * k) + 6 * u, INK)
                    self.ring(at[0], at[1], r * (0.35 + 0.6 * k) + 1.5 * u, r * (0.35 + 0.6 * k) + 4.5 * u, CYAN)
                continue
            life = 0.20 if kind == "parry" else 0.14
            if age >= life:
                continue
            k = age / life
            size = r * (1.6 if kind == "parry" else 1.25 if heavy else 0.85) * (0.6 + 0.6 * k)
            fade = 1.0 - max(0.0, k - 0.6) / 0.4
            self.star(at[0], at[1], size + 5 * u, size * 0.45 + 5 * u, 8, turn, (INK[0], INK[1], INK[2], fade))
            hot = CYAN if kind == "parry" else GOLD
            self.star(at[0], at[1], size, size * 0.45, 8, turn, (hot[0], hot[1], hot[2], fade))
            self.star(at[0], at[1], size * 0.55, size * 0.26, 8, turn + 0.4, (1.0, 1.0, 0.96, fade))

    def enemy_bars(self, game, project, u):
        if game.phase == "lost" and game.phase_t > 1.2:     # the words need the room
            return
        for e in game.enemies:
            if not (e.visible and e.alive):
                continue
            at = project(Vector((e.pos.x, e.pos.y, game.ground + 2.02)))
            if not at:
                continue
            w, h = 96 * u, 11 * u
            x, y = at[0] - w / 2, at[1]
            self.slant(x, y, w, h, 4 * u, INK, grow=3 * u)
            self.slant(x, y, w, h, 4 * u, TROUGH)
            self.slant(x, y, w, h, 4 * u, RED, fill=e.health / e.max_health)
            name = e.spec["name"] + "   " + arabic(ARABIC_NAMES[e.row])
            self.text(name, at[0], y + h + 8 * u, 17 * u, CREAM, "center")

    def player_panel(self, game, height, u):
        p = game.player
        x, top = 30 * u, height - 30 * u
        self.slant(x - 8 * u, top - 120 * u, 470 * u, 118 * u, 22 * u, INK, grow=5 * u)
        self.slant(x - 8 * u, top - 120 * u, 470 * u, 118 * u, 22 * u, PANEL)
        self.slant(x + 14 * u, top - 38 * u, 128 * u, 34 * u, 7 * u, CREAM)
        self.text("SAUD", x + 32 * u, top - 31 * u, 27 * u, INK, outline=False)
        self.text(arabic(ARABIC_NAMES["Saud"]), x + 168 * u, top - 31 * u, 27 * u, CREAM)
        bx, bw = x + 10 * u, 420 * u
        y = top - 78 * u
        self.slant(bx, y, bw, 26 * u, 9 * u, INK, grow=4 * u)
        self.slant(bx, y, bw, 26 * u, 9 * u, TROUGH)
        low = p.health <= 0.30 * p.max_health
        self.slant(bx, y, bw, 26 * u, 9 * u, CREAM if low else RED, fill=game.trail / p.max_health)
        self.slant(bx, y, bw, 26 * u, 9 * u, RED if low else LIME, fill=p.health / p.max_health)
        for i in range(1, 8):
            self.slant(bx, y, bw, 26 * u, 9 * u, INK, start=i / 8 - 0.004, fill=i / 8 + 0.004)
        self.text("%d" % math.ceil(p.health), bx + bw + 20 * u, y + 2 * u, 24 * u, CREAM)
        y = top - 104 * u
        denied = game.denied > 0
        self.slant(bx, y, bw * 0.72, 13 * u, 5 * u, INK, grow=3 * u)
        self.slant(bx, y, bw * 0.72, 13 * u, 5 * u, RED if denied else TROUGH)
        self.slant(bx, y, bw * 0.72, 13 * u, 5 * u, CYAN, fill=p.stamina / p.max_stamina)

    def titles(self, game, width, height, u):
        waves = len(game.rules["waves"])
        n = game.wave + 1
        self.text("WAVE %d / %d" % (n, waves), width / 2, height - 52 * u, 30 * u, CREAM, "center")
        self.text(arabic("الموجة %s من %s" % (arabic_number(n), arabic_number(waves))),
                  width / 2, height - 86 * u, 24 * u, CREAM, "center")
        if game.combo > 1:
            self.text("x%d" % game.combo, width - 90 * u, height * 0.62, 64 * u, GOLD, "center")
            self.text("HITS", width - 90 * u, height * 0.62 - 30 * u, 22 * u, CREAM, "center")
        big = None
        if game.phase == "fight" and game.phase_t < 1.2:
            big = ("WAVE %d" % n, "الموجة " + arabic_number(n), GOLD)
        elif game.phase == "clear":
            big = ("WAVE CLEAR", "انتهت الموجة", LIME)
        elif game.phase == "won" and game.phase_t > 0.4:
            big = ("YOU WIN!", "فزت!", LIME)
        elif game.phase == "lost" and game.phase_t > 1.2:
            big = ("KNOCKED OUT", "سقطت!", RED)
        if big:
            self.text(big[0], width / 2, height * 0.66, 72 * u, big[2], "center")
            self.text(arabic(big[1]), width / 2, height * 0.66 - 66 * u, 46 * u, CREAM, "center")
        if game.phase in ("won", "lost") and game.phase_t > 1.2:
            self.text("R: fight again     Esc: leave", width / 2, height * 0.66 - 124 * u, 24 * u, CREAM, "center")
            self.text(arabic("للعب من جديد اضغط R"), width / 2, height * 0.66 - 156 * u, 22 * u, CREAM, "center")
        # the keys
        items = [("MOVE  W A S D", "تحريك"), ("PUNCH  J", "لكمة"), ("KICK  K", "ركلة"),
                 ("BLOCK  L", "صد"), ("LEAVE  Esc", "خروج")]
        cell = min(220 * u, (width - 20 * u) / len(items))
        x = width / 2 - cell * len(items) / 2
        self.slant(x, 12 * u, cell * len(items), 60 * u, 0.0, (PANEL[0], PANEL[1], PANEL[2], 0.80))
        for i, (en, ar) in enumerate(items):
            cx = x + cell * (i + 0.5)
            self.text(en, cx, 46 * u, 18 * u, CREAM, "center", outline=False)
            self.text(arabic(ar), cx, 21 * u, 18 * u, GOLD, "center", outline=False)


# --------------------------------------------------------- in the 3D view
def setup_view(space):
    """The comic look: flat colour, black outlines, a day sky, nothing else."""
    shading = space.shading
    shading.type = "SOLID"
    shading.light = "FLAT"
    shading.color_type = "TEXTURE"
    shading.show_object_outline = True
    shading.object_outline_color = (0, 0, 0)
    shading.show_specular_highlight = False
    shading.show_backface_culling = False
    shading.show_cavity = True
    shading.cavity_type = "SCREEN"
    shading.curvature_ridge_factor = 0.0
    shading.curvature_valley_factor = 1.0
    shading.show_shadows = False
    shading.show_xray = False
    shading.background_type = "VIEWPORT"
    shading.background_color = (0.16, 0.50, 0.86)
    space.overlay.show_overlays = False
    space.show_gizmo = False
    space.show_region_header = False
    space.show_region_toolbar = False
    space.show_region_ui = False
    space.show_object_viewport_armature = False
    space.show_object_viewport_empty = False
    space.show_object_viewport_light = False
    space.show_object_viewport_camera = False
    space.lens = 36.0
    space.clip_start = 0.1
    space.clip_end = 600.0


def _draw(game, area_pointer):
    context = bpy.context
    if context.area is None or context.area.as_pointer() != area_pointer:
        return
    region, rv3d = context.region, context.region_data
    try:
        game.hud.draw(game, region.width, region.height, rv3d.perspective_matrix)
    except Exception:
        traceback.print_exc()


def _view_area(window):
    areas = [a for a in window.screen.areas if a.type == "VIEW_3D"]
    return max(areas, key=lambda a: a.width * a.height) if areas else None


class SAUD_OT_fight(bpy.types.Operator):
    bl_idname = "saud.fight"
    bl_label = "Play SAUD"

    def invoke(self, context, event):
        area = context.area if context.area and context.area.type == "VIEW_3D" else _view_area(context.window)
        if area is None:
            self.report({"ERROR"}, "No 3D view to play in")
            return {"CANCELLED"}
        self.area = area
        self.space = area.spaces.active
        setup_view(self.space)
        self.game = Game(context.scene)
        self.last = time.perf_counter()
        self.handle = bpy.types.SpaceView3D.draw_handler_add(_draw, (self.game, area.as_pointer()),
                                                             "WINDOW", "POST_PIXEL")
        self.timer = context.window_manager.event_timer_add(1.0 / 60.0, window=context.window)
        context.window_manager.modal_handler_add(self)
        bpy.app.driver_namespace["saud_fight"] = self.game
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        """Blender ends the fight itself: another file opened, the window shut."""
        self.let_go(context)

    def let_go(self, context):
        context.window_manager.event_timer_remove(self.timer)
        bpy.types.SpaceView3D.draw_handler_remove(self.handle, "WINDOW")
        bpy.app.driver_namespace.pop("saud_fight", None)
        bpy.app.driver_namespace.pop("saud_stop", None)

    def finish(self, context):
        for man in self.game.everyone():
            man.set_flash(False)
        self.let_go(context)
        if context.window.screen.show_fullscreen:
            try:
                with context.temp_override(window=context.window, area=self.area):
                    bpy.ops.screen.back_to_previous()
            except Exception:
                traceback.print_exc()
        if context.window.screen:
            for a in context.window.screen.areas:
                a.tag_redraw()

    def modal(self, context, event):
        try:
            if bpy.app.driver_namespace.get("saud_stop") or (event.type == "ESC" and event.value == "PRESS"):
                self.finish(context)
                return {"FINISHED"}
            if event.type == "TIMER":
                now = time.perf_counter()
                dt = now - self.last
                if dt >= 1.0 / 90.0:
                    self.last = now
                    dt = min(dt, 0.05)
                    self.game.step(dt)
                    self.game.apply(self.space.region_3d, self.space, dt)
                    self.area.tag_redraw()
                return {"PASS_THROUGH"}
            if event.type == "WINDOW_DEACTIVATE":
                self.game.keys.clear()
                self.game.player.blocking = False
                return {"PASS_THROUGH"}
            if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "WINDOW_ACTIVATE"} or event.type.startswith("TIMER"):
                return {"PASS_THROUGH"}
            if (event.ctrl or event.oskey) and event.value == "PRESS":
                return {"PASS_THROUGH"}
            if event.value in {"PRESS", "RELEASE"}:
                self.game.key(event.type, event.value == "PRESS", event.is_repeat)
            return {"RUNNING_MODAL"}
        except Exception:
            traceback.print_exc()
            self.finish(context)
            self.report({"ERROR"}, "The fight stopped: see the system console")
            return {"CANCELLED"}


def launch():
    window = bpy.context.window_manager.windows[0]
    area = _view_area(window)
    if area is None:
        print("SAUD: open a 3D view and run the script again")
        return None
    region = next(r for r in area.regions if r.type == "WINDOW")
    try:
        with bpy.context.temp_override(window=window, area=area, region=region):
            if not window.screen.show_fullscreen:
                bpy.ops.screen.screen_full_area(use_hide_panels=True)
    except Exception:
        traceback.print_exc()
    area = _view_area(window)
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=window, area=area, region=region):
        bpy.ops.saud.fight("INVOKE_DEFAULT")
    return None


def register():
    old = getattr(bpy.types, "SAUD_OT_fight", None)
    if old is not None:
        bpy.utils.unregister_class(old)
    bpy.utils.register_class(SAUD_OT_fight)


if __name__ == "__main__":
    if "saud_fight" in bpy.app.driver_namespace:
        print("SAUD is already running: press Esc first")
    else:
        register()
        bpy.app.timers.register(launch, first_interval=0.05)
