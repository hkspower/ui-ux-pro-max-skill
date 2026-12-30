"""
What every level of the game places, counted from the project's own files.

    python3 -B sizes.py PROJECT VERDICTS

Run by run.sh. Needs numpy and PIL; no Unreal, no Blender. It reads the
project and changes nothing in it: the level builders run with every way of
writing a file refused (editor(), below).

  the levels   each builder's own build(), run against a stand-in for the
               `unreal` module that writes down every actor it is asked for
  triangles    the FBX files themselves
  textures     each PNG's pixel size, and the compression Tools/look/surfaces.py
               sets for its role
  the men      DT_Stages, DT_Prologue and DT_MonkeyIsland say who fights

FROM MEMORY, not from a file (no engine has opened this project): what each
compression keeps a texel, the triangles of the engine's own shapes, and how a
landscape is kept. A GUESS: a fighter's row with no body of its own wears the
Brawler's, as nothing in the project says.

There is no pass limit on a size: none has been set. The part fails only if the
counter disagrees with a number of the project's own files and tools, or with
itself.
"""

import builtins
import collections
import contextlib
import csv
import glob
import importlib.util
import io
import json
import math
import os
import struct
import sys
import types
import zlib

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
MIB = 1024.0 * 1024.0

# bytes a texel on the graphics card, by the compression setting
# surfaces.ROLES gives the map's role: (without alpha, with alpha)
FORMAT = {"TC_DEFAULT": (0.5, 1.0),      # BC1, BC3
          "TC_MASKS": (0.5, 1.0),        # BC1, BC3
          "TC_NORMALMAP": (1.0, 1.0)}    # BC5
MIPS = 4.0 / 3.0                         # the mip chain is a third more
ENGINE_TRIS = {"Cube": 12, "Plane": 2, "Cylinder": 128, "Sphere": 960, "Cone": 64}
STAND_IN = "Brawler"
LIGHTS = ("DirectionalLight", "PointLight", "SpotLight", "RectLight")
SMOKE = "LocalFogVolume"


# ----------------------------------------------------------------------- FBX
# The binary FBX is a tree of named nodes; only what is counted is unpacked.
_SCALAR = {b"Y": "<h", b"C": "<B", b"I": "<i", b"F": "<f", b"D": "<d", b"L": "<q"}
_ARRAY = {b"f": "<f4", b"d": "<f8", b"l": "<i8", b"i": "<i4", b"b": "u1"}


def _props(b, p, n):
    out = []
    for _ in range(n):
        t = b[p:p + 1]
        p += 1
        if t in _SCALAR:
            out.append(struct.unpack_from(_SCALAR[t], b, p)[0])
            p += struct.calcsize(_SCALAR[t])
        elif t in _ARRAY:
            count, packed, size = struct.unpack_from("<III", b, p)
            out.append((t, count, packed, p + 12, size))
            p += 12 + size
        else:                                       # S and R: a length and its bytes
            size = struct.unpack_from("<I", b, p)[0]
            out.append(b[p + 4:p + 4 + size])
            p += 4 + size
    return out


def _nodes(b, p, end, wide):
    head = "<QQQB" if wide else "<IIIB"
    size = struct.calcsize(head)
    while p < end:
        stop, n, plen, nlen = struct.unpack_from(head, b, p)
        if stop == 0:
            return
        q = p + size + nlen
        yield b[p + size:q], n, q, q + plen, stop
        p = stop


def _array(b, a):
    t, count, packed, p, size = a
    raw = b[p:p + size]
    return np.frombuffer(zlib.decompress(raw) if packed else raw, _ARRAY[t], count)


def read_fbx(path):
    """A model's triangles and material slots."""
    with open(path, "rb") as f:
        b = f.read()
    if not b.startswith(b"Kaydara FBX Binary"):
        raise ValueError("%s is not a binary FBX" % path)
    wide = struct.unpack_from("<I", b, 23)[0] >= 7500
    r = dict(tris=0, slots=[])
    for name, _n, _p, kids, end in _nodes(b, 27, len(b), wide):
        if name != b"Objects":
            continue
        for kind, k, q, inside, stop in _nodes(b, kids, end, wide):
            pr = _props(b, q, k)
            if kind == b"Geometry" and pr[2] == b"Mesh":
                for what, k2, q2, _i, _s in _nodes(b, inside, stop, wide):
                    if what == b"PolygonVertexIndex":
                        a = _array(b, _props(b, q2, k2)[0])
                        r["tris"] += int(len(a) - 2 * (a < 0).sum())     # a negative index ends a polygon
            elif kind == b"Material":
                r["slots"].append(pr[1].split(b"\0")[0].decode("utf-8", "replace"))
    return r


# --------------------------------------------- the stand-in for the editor
class V:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)


class Thing:
    """Whatever a builder touches. It remembers what is set on it, and any
    other name or call answers with another Thing, so a build() runs to its
    end. Only the calls that put something in a level are written down."""

    def __init__(self, name="", owner=None, args=()):
        self.__dict__.update(_name=name, _owner=owner, _args=args, props={}, parts={}, materials={})

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        t = self.__dict__[n] = Thing(n, self)
        return t

    def __iter__(self):
        return iter(())

    def __lt__(self, other):
        return False

    def __call__(self, *a, **k):
        o, n, book = self._owner, self._name, Book.open
        if n == "spawn_actor_from_class":
            t = Thing(a[0]._name)
            t.at = a[1]
            book.actors.append(t)
            return t
        if n == "new_level":
            book.levels.append(dict(path=a[0], partitioned=bool(k.get("is_partitioned_world", a[1] if len(a) > 1 else False))))
            return True
        if n == "import_heightmap":
            book.landscapes.append(a[0])
            return True
        if n == "import_asset_tasks":
            for t in a[0]:
                sm = t.__dict__.get("options", Thing()).__dict__.get("static_mesh_import_data")
                book.imports[t.filename] = dict(nanite=bool(sm and sm.props.get("build_nanite")))
            return None
        if n == "load_asset":
            return book.assets.setdefault(a[0], Thing(a[0]))
        if n in ("log_error", "log_warning"):
            book.said.append(a[0])
            return None
        if n == "InstancedStaticMeshComponent":
            t = a[0].parts[n] = Thing(n)
            t.props["at"] = []
            return t
        if n == "add_instance":
            o.props["at"].append(a[0]._args[0])
            return 0
        if n == "set_material":
            o.materials[a[0] if isinstance(a[0], int) else 0] = a[1]
            return True
        if n == "set_editor_property":
            o.props[a[0]] = a[1]
            return None
        if n == "get_editor_property":
            return o.props.setdefault(a[0], Thing(a[0], o))
        if n == "get_component_by_class":
            return o.parts.setdefault(a[0]._name, Thing(a[0]._name, o))
        if n.startswith("set_"):
            o.props[n[4:]] = a[0] if a else None
            return True
        return Thing(n, o, a)


class Book:
    """What one build() asked the editor for."""
    open = None

    def __init__(self):
        self.actors, self.levels, self.landscapes, self.said = [], [], [], []
        self.imports, self.assets = {}, {}

    def __enter__(self):
        Book.open = self
        return self

    def __exit__(self, *_):
        Book.open = None


class Unreal(types.ModuleType):
    def __init__(self):
        super().__init__("unreal")
        self.top = Thing("unreal")
        self.Vector, self.Name = V, str

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return getattr(self.top, n)


@contextlib.contextmanager
def editor(project):
    """The stand-in in `unreal`'s place, the project's tools on the path,
    their printing held back and every way of writing a file refused."""
    real = builtins.open, os.makedirs, os.mkdir, sys.argv, list(sys.path)

    def read_only(f, mode="r", *a, **k):
        if set(mode) & set("wax+"):
            raise PermissionError("a builder tried to write %s, and this counter changes nothing" % f)
        return real[0](f, mode, *a, **k)

    def refuse(p, *_a, **_k):
        raise PermissionError("a builder tried to make the folder %s, and this counter changes nothing" % p)

    sys.modules["unreal"] = Unreal()
    sys.path[:0] = [os.path.join(project, "Tools", d) for d in ("levels", "blender", "look")]
    sys.argv = ["sizes"]
    builtins.open, os.makedirs, os.mkdir = read_only, refuse, refuse
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        builtins.open, os.makedirs, os.mkdir, sys.argv, sys.path[:] = real
        sys.modules.pop("unreal", None)


def tool(project, folder, name):
    """One of the project's own tools, under its own name (build_world.py
    runs itself under any other)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, os.path.join(project, "Tools", folder, name + ".py"))
        m = sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return sys.modules[name]


# ----------------------------------------------------------------- the files
class Files:
    """The project's meshes, textures and tables."""

    def __init__(self, project):
        self.root, self.content = project, os.path.join(project, "Content")
        self._fbx = {}
        self.surfaces = tool(project, "look", "surfaces")
        self.sets, _stray = self.surfaces.scan(os.path.join(self.content, "Textures"))
        self.maps = {}                                      # (set, role): MiB on the card
        for s, roles in self.sets.items():
            for role, path in roles.items():
                if not self.surfaces.ROLES[role]["param"] or s in self.surfaces.LAYERS:
                    continue                                # read by no material that is built
                with Image.open(path) as im:
                    w, h, alpha = im.width, im.height, "A" in im.getbands() or "transparency" in im.info
                self.maps[(s, role)] = w * h * FORMAT[self.surfaces.ROLES[role]["compression"]][alpha] * MIPS / MIB

    def path(self, asset):
        """/Game/Models/City/SM_X -> .../Content/Models/City/SM_X.fbx"""
        return os.path.join(self.content, *asset.split("/")[2:]) + ".fbx"

    def fbx(self, path):
        if path not in self._fbx:
            self._fbx[path] = read_fbx(path)
        return self._fbx[path]

    def mesh(self, asset):
        """(triangles, material slots, from a file or the engine's own)."""
        if asset.startswith("/Engine/"):
            return ENGINE_TRIS[asset.split("/")[-1].split(".")[0]], [None], False
        r = self.fbx(self.path(asset))
        return r["tris"], r["slots"] or [None], True

    def sets_of(self, asset):
        return {self.surfaces.slots_of(s) for s in self.mesh(asset)[1] if s} & set(self.sets)

    def cost(self, sets):
        """The graphics memory of these sets' maps, MiB."""
        return sum(mib for (s, _r), mib in self.maps.items() if s in sets)

    def table(self, name):
        with open(os.path.join(self.content, "Data", name), encoding="utf-8-sig", newline="") as f:
            return json.load(f) if name.endswith(".json") else {r["Name"]: r for r in csv.DictReader(f)}


# ------------------------------------------------------------------- the men
def body_of(F, row, tables):
    """The model a fighter's row wears: the one its table names, or the one
    of its own name on disk; else None (nothing in the project says)."""
    for t in tables:
        named = (t.get(row) or {}).get("Mesh")
        if named:
            return named.split("/")[-1].split(".")[0]
    return row if os.path.exists(os.path.join(F.content, "Models", row + ".fbx")) else None


def men_of(F, stages, tables):
    """Who the waves of these stages bring: the rows, their bodies, the most
    alive at once, and all of them (a beaten man is never taken away: nothing
    in Source destroys a fighter)."""
    waves = [w["Fighters"] for s in stages for w in s.get("Waves", [])]
    rows = sorted({r for w in waves for r in w})
    body = {r: body_of(F, r, tables) or STAND_IN for r in rows}
    tris = {b: F.fbx(os.path.join(F.content, "Models", b + ".fbx"))["tris"] for b in set(body.values()) | {"Saud"}}
    return dict(rows=rows, body=body, none=[r for r in rows if not body_of(F, r, tables)],
                at_once=max(len(w) for w in waves), all=sum(len(w) for w in waves),
                tris=tris["Saud"] + max(sum(tris[body[r]] for r in w) for w in waves),
                sets={F.surfaces.slots_of(s) for b in set(body.values())
                      for s in F.fbx(os.path.join(F.content, "Models", b + ".fbx"))["slots"]} & set(F.sets))


# ---------------------------------------------------------------- the levels
def where(a):
    v = a.props.get("actor_location") or a.at
    return v.x, v.y


def worn(a):
    """The components of an actor that show a mesh: each once."""
    seen = {}
    for c in list(a.parts.values()) + [v for v in a.props.values() if isinstance(v, Thing)]:
        if isinstance(c.props.get("static_mesh"), Thing):
            seen[id(c)] = c
    return list(seen.values())


def tally(F, name, actors, night=None, stages=(), tables=(), saud=True, landscapes=()):
    """One place's row."""
    copies, hidden, inst, sets = collections.Counter(), 0, 0, set()
    for a in actors:
        off = a.props.get("actor_hidden_in_game") is True
        hidden += off
        for c in worn(a):
            asset = c.props["static_mesh"]._name
            n = len(c.props["at"]) if "at" in c.props else 1
            inst += n if "at" in c.props else 0
            if off or c.props.get("visibility") is False:
                continue
            copies[asset] += n
            sets |= F.sets_of(asset)
    files = [m for m in copies if F.mesh(m)[2]]
    dark = [a for a in (actors if night is None else night) if a._name in LIGHTS]
    animals = [a for a in actors if "/Animals/" in str(a.props.get("folder_path"))]
    if landscapes:
        sets |= {s for s in F.sets if s.startswith(F.surfaces.GROUND_PREFIX)}
    M = men_of(F, stages, tables) if stages else None
    fighters = (M["sets"] if M else set()) | ({s for s in F.sets if s.startswith("Saud_")} if saud else set())
    r = dict(
        place=name, actors=len(actors), instances=inst,
        tris_all_copies=sum(F.mesh(m)[0] * copies[m] for m in files),
        engine_shapes=sum(n for m, n in copies.items() if m not in files),
        engine_shape_tris=sum(F.mesh(m)[0] * n for m, n in copies.items() if m not in files),
        level_MiB=F.cost(sets), fighters_MiB=F.cost(fighters), total_MiB=F.cost(sets | fighters),
        men_in_all_waves=M["all"] if M else 0,
        landscape_tris=sum(landscape(p)[1] for p in landscapes),
        landscape_MiB=sum(landscape(p)[0] for p in landscapes),
        # read by check()
        hidden_actors=hidden, animals=sum(a._name == "Actor" for a in animals),
        animal_parts=sum(a._name == "StaticMeshActor" for a in animals),
        night_lights=len(dark), night_lights_with_shadow=sum(shadowed(a) for a in dark),
        night_smoke=sum(a._name == SMOKE for a in (actors if night is None else night)))
    return r, copies


def shadowed(a):
    c = a.parts.get(a._name + "Component")
    return not (c and c.props.get("cast_shadows") is False)


def landscape(height):
    """A landscape's own textures in MiB, as remembered: the height 4 bytes a
    texel, its painted layers four to a 4-byte texture, neither compressed.
    And its triangles before the engine thins the far ones, two a cell."""
    with Image.open(height) as im:
        w, h = im.size
    layers = len(glob.glob(os.path.join(os.path.dirname(height), "W_*.png")))
    return w * h * 4 * (1 + math.ceil(layers / 4.0)) * MIPS / MIB, 2 * (w - 1) * (h - 1)


def levels(F):
    """places: every place's key, row and meshes with their copies. lost: the
    pieces of the open world's plan no actor was found for. lit: its night's
    lights and those with a shadow, as Tools/look/lighting.py counts them.
    """
    project, out = F.root, []
    fighters, isle_fighters = F.table("DT_Fighters.csv"), F.table("DT_IslandFighters.csv")
    books = {}
    with editor(project):
        look = tool(project, "look", "surfaces")
        real_build, look.build = look.build, lambda: None        # it imports every texture; nothing to spawn
        try:
            with Book() as b:                                    # this file builds itself as it is loaded
                pro = tool(project, "levels", "build_prologue")
                if not b.actors:
                    pro.build(pro.plan())
            books["prologue"] = b
            W = tool(project, "levels", "build_world")
            P = W.plan(*W.load())
            now = W.SOUQ.REALISTIC
            for real in (True, False):
                W.SOUQ.REALISTIC = real
                with Book() as b:
                    W.build(P)
                books["day" if real else "night"] = b
            W.SOUQ.REALISTIC = now
            lit = tool(project, "look", "lighting").lights_of(W)[0]
            isle = tool(project, "levels", "build_monkey_island_level")
            with Book() as b:
                isle.build(isle.plan())
            books["island"] = b
        finally:
            look.build = real_build

    b = books["prologue"]
    out.append(("prologue",) + tally(F, "prologue", b.actors,
                                     stages=F.table("DT_Prologue.json"), tables=[fighters]))

    # a piece's district is the one its plan's row gives it, found by the
    # name build() gives the actor (by distance alone, the road's boards over
    # the island's water would be the island's); anything with no row of its
    # own is the district's it stands in
    row = {"%s_%d%s" % (p.get("mesh") or p["kind"], i, end): p["district"]
           for i, p in enumerate(P["scenery"]) for end in ("", "_embers")}

    def district(a):
        label = a.props.get("actor_label")
        if label in row:
            return row[label]
        x, y = where(a)
        for i, d in P["districts"].items():
            if math.hypot(x - d["ox"], y - d["oy"]) <= W.reach_of(d["stage"]):
                return i
        return None

    def split(book):
        """Its actors by district; None the roads between; "all" the sun, the
        sky, the air and the exposure, which are the whole map's."""
        by = collections.defaultdict(list)
        for a in book.actors:
            by["all" if str(a.props.get("folder_path")).endswith("/Lighting") else district(a)].append(a)
        return by

    b, dark = books["day" if now else "night"], books["night"]
    day_by, night_by = split(b), split(dark)
    for i in sorted(P["districts"], key=lambda i: P["districts"][i]["stage"]["Index"]):
        d = P["districts"][i]
        out.append((i,) + tally(F, d["stage"]["Name"], day_by[i], night_by[i], [d["stage"]], [fighters]))
        out[-1][1]["cars_planned_not_built"] = sum(c["district"] == i for c in P["cars"])
    out.append(("roads",) + tally(F, "roads between districts", day_by[None], night_by[None], saud=False))
    out.append(("world",) + tally(F, "the whole open world", b.actors, dark.actors,
                                  [d["stage"] for d in P["districts"].values()], [fighters]))
    out[-1][1]["cars_planned_not_built"] = len(P["cars"])
    b = books["island"]
    out.append(("island",) + tally(F, "monkey island", b.actors,
                                   stages=F.table("DT_MonkeyIsland.json"), tables=[isle_fighters], landscapes=b.landscapes))
    for _k, r, _c in out:
        r.setdefault("cars_planned_not_built", 0)
    named = {a.props.get("actor_label") for a in books["day"].actors}
    lost = [p for i, p in enumerate(P["scenery"]) if p.get("slot") != "Gates" and "%s_%d" % (p.get("mesh") or p["kind"], i) not in named]
    return types.SimpleNamespace(places=out, lost=len(lost), lit=(len(lit), sum(l[3] for l in lit)))


# ------------------------------------------------------------------ the check
def check(F, L):
    """Two kinds of check, counted apart. Against the project: every triangle
    count its tools left in a file, the city's plots and sectors, and the
    night's lights as the lighting tool counts them. The counter against
    itself: an actor for every piece of the open world's plan, and the
    districts' rows adding up to the world's."""
    n, miss = [0, 0], [[], []]      # [against the project's, its own]
    M = os.path.join(F.content, "Models")

    def same(what, mine, theirs, own=False):
        n[own] += 1
        if mine != theirs:
            miss[own].append("%s: %s counted here, %s %s" % (what, mine, theirs, "expected" if own else "by the project"))

    with open(os.path.join(M, "City", "City_placement.json")) as f:
        city = json.load(f)
    for name, s in city["sectors"].items():
        same(name, F.fbx(os.path.join(M, "City", name + ".fbx"))["tris"], s["tris"])
    with open(os.path.join(M, "Island", "Island_props.json")) as f:
        for m in json.load(f)["meshes"].values():
            same(m["file"], F.fbx(os.path.join(F.root, m["file"]))["tris"], m["tris"])
    with open(os.path.join(M, "Prologue", "Prologue_meshes.json")) as f:
        j = json.load(f)
    for name, m in j.get("meshes", j).items():
        if isinstance(m, dict) and "tris" in m:
            same(name, F.fbx(os.path.join(M, "Prologue", name + ".fbx"))["tris"], m["tris"])
    same("pieces of the open world's plan with no actor", L.lost, 0, own=True)
    rows = {k: r for k, r, _c in L.places}
    same("the city's plots, hidden cubes", rows["world"]["hidden_actors"], len(city["plots"]))
    same("the night's lights (the moon apart)", rows["world"]["night_lights"] - 1, L.lit[0])
    same("those with a shadow", rows["world"]["night_lights_with_shadow"] - 1, L.lit[1])
    apart = [r for k, r in rows.items() if isinstance(k, int) or k == "roads"]
    for key in ("engine_shapes", "tris_all_copies", "hidden_actors", "animals", "animal_parts", "night_smoke", "cars_planned_not_built", "men_in_all_waves"):
        same("the districts' %s add up to the world's" % key, sum(r[key] for r in apart), rows["world"][key], own=True)
    by = collections.Counter(s["district"] for s in city["sectors"].values())
    for k, r, copies in L.places:
        if isinstance(k, int):
            same("%s's city sectors" % r["place"], sum(c for m, c in copies.items() if "/City/" in m), by[r["place"]])
    return n, miss


# ------------------------------------------------------------------ the pages
def main():
    project, verdicts = os.path.abspath(sys.argv[1]), sys.argv[2]
    F = Files(project)
    L = levels(F)
    n, miss = check(F, L)
    print("SIZES, what each level places, from its model and texture files. No size limit is set, so none is judged.")
    print("                                                     triangles   engine   textures on the card, MiB     men in")
    print("  place                       actors  instances       in files   shapes    level  men+Saud  ALL IN  all waves")
    for _k, r, _c in L.places:
        print("  %-26s %7s %10s %14s %8s %8.1f %9.1f %7.1f %10d" % (
            r["place"], format(r["actors"], ","), format(r["instances"], ","), format(r["tris_all_copies"], ","),
            format(r["engine_shapes"], ","), r["level_MiB"], r["fighters_MiB"], r["total_MiB"], r["men_in_all_waves"]))
    rows = {k: r for k, r, _c in L.places}
    w, i = rows["world"], rows["island"]
    print("  From memory of the engine, not from a file: the bytes a texel of each compression; beside the table, the engine's")
    print("  shapes (%s triangles more in the open world) and the monkey island's landscape (%.0f MiB and %s" % (
        format(w["engine_shape_tris"], ","), i["landscape_MiB"], format(i["landscape_tris"], ",")))
    print("  triangles more at full detail). No street car is built, so none of the %d planned is placed." % w["cars_planned_not_built"])
    print("  A man with no body of his own is counted in the Brawler's.")
    theirs, own = ("%d of %d" % (n[i] - len(miss[i]), n[i]) for i in (0, 1))
    print("  %s numbers agree with the project's own files and tools; %s checks of the counter against itself hold." % (theirs, own))
    for m in miss[0] + miss[1]:
        print("    " + m)
    with open(verdicts, "a") as f:
        f.write("%s  %-12s %s\n" % ("FAIL" if miss[0] or miss[1] else "PASS", "sizes",
                                     "a check of the counter failed (above)" if miss[0] or miss[1] else
                                     "3 levels counted; %s numbers agree with the project's, %s self-consistency checks hold" % (theirs, own)))


if __name__ == "__main__":
    main()
