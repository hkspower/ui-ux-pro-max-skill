#!/usr/bin/env python3
"""The repair kit: the prop the player picks up (2026-12-22, Unreal only).

    python3 build_repair_kit.py --build      build, check, export, read back (bpy)
    python3 build_repair_kit.py --render     also Docs/renders/repair-kit.png, in the game's look

A small case lying on the street, 60 x 42 x 20 cm: a dark plum shell with cut
corners, the System's cerise band round it where the lid meets the box, a
handle on its near side, and on the lid a raised cream cross that glows, so
it is found at night -- the same cross the HUD shows beside the count
(SaudHud::Build). Its origin is the middle of its foot. The gameplay is
ARepairKit's (World/RepairKit.h); build_world.py places one in each district.

NOT VERIFIED: no engine has imported it.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MODELS = os.path.join(ROOT, "Content", "Models", "Props")
RENDER = os.path.join(ROOT, "Docs", "renders", "repair-kit.png")
sys.path.insert(0, os.path.join(ROOT, "Tools", "look"))
NAME = "SM_RepairKit"
MESH_DIR = "/Game/Models/Props"
MAT_DIR = "/Game/Materials/World"
W, D, H = 0.60, 0.42, 0.20          # metres, without the handle and the cross
CUT = 0.05                          # the corners' cut
BUDGET = 400                        # triangles


def materials():
    """slot -> (linear colour, roughness, glow): the System's cerise and cream
    from the look, the shell a plum darker than the street, to stand off it."""
    from anime_look import LOOK
    return {"M_Kit_Shell": ((0.022, 0.011, 0.028), 0.55, 0.0),
            "M_Kit_Band": (tuple(LOOK["HUD_SYSTEM"][:3]), 0.45, 0.0),
            "M_Kit_Cross": (tuple(LOOK["HUD_ICE"][:3]), 0.50, 0.5)}


def build():
    import bpy
    import bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "METERS"
    me = bpy.data.meshes.new(NAME)
    for name, (col, rough, glow) in materials().items():
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = col + (1.0,); b.inputs["Roughness"].default_value = rough
        if glow:
            b.inputs["Emission Color"].default_value = col + (1.0,); b.inputs["Emission Strength"].default_value = glow
        me.materials.append(m)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")

    def prism(ring, z0, z1, mat, inset=0.0):
        """A closed prism over `ring` (counter-clockwise from above); its top drawn in by `inset`."""
        k = [(1.0 - inset / (0.5 * W), 1.0 - inset / (0.5 * D))] * len(ring)
        lo = [bm.verts.new((x, y, z0)) for x, y in ring]
        hi = [bm.verts.new((x * a, y * b, z1)) for (x, y), (a, b) in zip(ring, k)]
        faces = [bm.faces.new(hi), bm.faces.new(lo[::-1])]
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        for f in faces:
            f.material_index = mat

    def case(w, d):
        x, y, c = w / 2, d / 2, CUT
        return [(x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y)]

    def rect(x0, y0, x1, y1):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

    prism(case(W - 0.02, D - 0.02), 0.0, 0.105, 0)                    # the box
    prism(case(W, D), 0.105, 0.130, 1)                                # the band
    prism(case(W - 0.02, D - 0.02), 0.130, H, 0, inset=0.02)          # the lid
    a, b, t = 0.125, 0.042, 0.018                                     # the cross: one outline, not overlapping bars
    prism([(b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a)],
          H - 0.004, H + t, 2)
    y = -D / 2 + 0.012                                                # the handle, on the near side
    for x in (-0.10, 0.075):
        prism(rect(x, y - 0.052, x + 0.025, y), 0.060, 0.085, 0)
    prism(rect(-0.10, y - 0.077, 0.10, y - 0.052), 0.060, 0.085, 0)
    for v in bm.verts:
        assert math.isfinite(v.co.x + v.co.y + v.co.z)
    bm.normal_update()
    for f in bm.faces:                                                # flat box UVs, 1 m a tile
        ax = max(range(3), key=lambda i: abs(f.normal[i])); u, v = [i for i in range(3) if i != ax]
        for l in f.loops:
            l[uv].uv = (l.vert.co[u], l.vert.co[v])
    bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(NAME, me); sc.collection.objects.link(o)
    return o


def check(o):
    import bmesh
    me = o.data; miss = []
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris > BUDGET:
        miss.append("%d triangles, over %d" % (tris, BUDGET))
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]; hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    if abs(lo[2]) > 1e-6:
        miss.append("its foot is at %.3f m, not on the ground" % lo[2])
    if abs(hi[0] - lo[0] - W) > 1e-4 or not 0.20 <= hi[2] <= 0.24:
        miss.append("it is %.2f m wide and %.2f high" % (hi[0] - lo[0], hi[2]))
    if {p.material_index for p in me.polygons} != {0, 1, 2}:
        miss.append("a material slot is not used")
    bm = bmesh.new(); bm.from_mesh(me)
    if not all(e.is_manifold for e in bm.edges):
        miss.append("a part is open")
    if bm.calc_volume(signed=True) <= 0.0:
        miss.append("its faces point inward")
    bm.free()
    return tris, miss


def export(o):
    import bpy
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, NAME + ".fbx")
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             apply_scale_options="FBX_SCALE_NONE", bake_space_transform=True, mesh_smooth_type="FACE",
                             use_mesh_modifiers=True, path_mode="RELATIVE", embed_textures=False, bake_anim=False)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    back = [b for b in bpy.data.objects if b not in before and b.type == "MESH"]
    ok = len(back) == 1 and len(back[0].data.vertices) == len(o.data.vertices) and abs(max(back[0].dimensions) - W) < 1e-3
    for b in back:
        bpy.data.objects.remove(b, do_unlink=True)
    return path, ok


def render(o, samples=48):
    """The kit on the souq's flagstone as the game draws it: by day while it is
    realistic, under the souq's moon with one fire near in the anime look."""
    import bpy
    from mathutils import Vector
    from PIL import Image
    sys.path.insert(0, HERE)
    import build_souq as BS
    import anime_preview as AP
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=60.0)
    g = bpy.data.materials.new("Ground"); g.use_nodes = True; b = g.node_tree.nodes["Principled BSDF"]
    tex = g.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(ROOT, "Content", "Textures", "Souq", "T_Souq_Flagstone_BaseColor.png"))
    uv = g.node_tree.nodes.new("ShaderNodeTexCoord"); sca = g.node_tree.nodes.new("ShaderNodeMapping")
    sca.inputs["Scale"].default_value = (0.5, 0.5, 0.5)
    g.node_tree.links.new(uv.outputs["Object"], sca.inputs["Vector"]); g.node_tree.links.new(sca.outputs[0], tex.inputs["Vector"])
    g.node_tree.links.new(tex.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    bpy.context.object.data.materials.append(g)
    o.rotation_euler = (0.0, 0.0, math.radians(24))
    L = bpy.data.lights.new("Moon", "SUN"); L.energy = BS.MOON["energy"]; L.color = BS.MOON["colour"]; L.angle = math.radians(BS.MOON["angle"])
    moon = bpy.data.objects.new("Moon", L); sc.collection.objects.link(moon)
    el, az = math.radians(BS.NIGHT["moon_pitch"]), math.radians(215.0)
    moon.rotation_euler = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).to_track_quat("Z", "Y").to_euler()
    w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = BS._lin(BS._hex(BS.MOON["sky"])); bg.inputs[1].default_value = BS.MOON["sky_strength"]
    at = BS.NIGHT["pyre"]["at_m"]
    F = bpy.data.lights.new("Fire", "POINT"); F.energy = BS.watts(BS.intensity("pyre")); F.use_temperature = True
    F.temperature = BS.NIGHT["temp_k"]; F.shadow_soft_size = 0.15
    f = bpy.data.objects.new("Fire", F); f.location = (at * 0.75, -at * 0.75, BS.NIGHT["pyre"]["h"]); f["night_fire"] = 1; sc.collection.objects.link(f)
    c = bpy.data.cameras.new("Cam"); c.lens = 50.0; cam = bpy.data.objects.new("Cam", c); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0.35, -1.75, 1.15); cam.rotation_euler = (Vector((0.0, 0.0, 0.08)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    if AP.AL._realistic():
        AP.day()                                    # the game's day in place of the moon and the fire
    got, exposure = AP.render_scene(size=(1280, 800), samples=samples)
    pic, _m = AP.game_from(got, exposure)
    Image.fromarray(pic).save(RENDER)
    print("wrote %s" % os.path.relpath(RENDER, ROOT))


# ----------------------------------------------------------------- editor
def import_mesh():
    """Inside the editor: the kit's FBX into MESH_DIR with its three plain
    materials on it. Read-reviewed, not run."""
    import unreal  # noqa: E402  (only importable inside the editor)
    EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
    AT = unreal.AssetToolsHelpers.get_asset_tools()
    t = unreal.AssetImportTask()
    t.filename = os.path.join(MODELS, NAME + ".fbx"); t.destination_path = MESH_DIR
    t.automated = True; t.save = True; t.replace_existing = True
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False
    ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    t.options = ui
    AT.import_asset_tasks([t])
    mesh = unreal.load_asset("%s/%s" % (MESH_DIR, NAME))
    for slot, (col, rough, glow) in materials().items():
        path = "%s/%s" % (MAT_DIR, slot)
        if EAL.does_asset_exist(path):
            mat = unreal.load_asset(path)
        else:
            mat = AT.create_asset(slot, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
            c = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
            c.set_editor_property("constant", unreal.LinearColor(col[0], col[1], col[2], 1.0))
            r = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
            r.set_editor_property("r", rough)
            MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
            MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
            if glow:
                e = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 400)
                e.set_editor_property("constant", unreal.LinearColor(col[0] * glow, col[1] * glow, col[2] * glow, 1.0))
                MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            MEL.recompile_material(mat); EAL.save_loaded_asset(mat)
        # by the slot's name: the importer's slot order is its own
        i = mesh.get_material_index(unreal.Name(slot))
        if i < 0:
            unreal.log_warning("%s has no slot %s" % (NAME, slot))
        else:
            mesh.set_material(i, mat)
    EAL.save_loaded_asset(mesh)
    return mesh


def main():
    if "--build" not in sys.argv and "--render" not in sys.argv:
        print(__doc__); return
    o = build()
    tris, miss = check(o)
    path, ok = export(o)
    if not ok:
        miss.append("the FBX does not read back as it was written")
    print("%s: %d triangles, %.0f x %.0f x %.0f cm" % (NAME, tris, o.dimensions.x * 100, o.dimensions.y * 100, o.dimensions.z * 100))
    if miss:
        print("FAILED:\n  " + "\n  ".join(miss)); sys.exit(1)
    print("checks pass; wrote %s" % os.path.relpath(path, ROOT))
    if "--render" in sys.argv:
        render(o)


if __name__ == "__main__":
    main()
