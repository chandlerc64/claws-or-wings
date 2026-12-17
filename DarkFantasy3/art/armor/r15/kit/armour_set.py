# armour_set.py - the one pipeline every DF3 class set runs (Ironbound, Wizard, Rogue) on the locked R15 Man body:
#   Suits (one 1024 atlas each) -> topology check -> unwrap + paint -> split into pieces -> one MeshPart per body part ->
#   GLB in that part's space (Roblox axes) + parts.json -> previews under a DF3-like night.
# A set script builds its pieces into the four suits (HEAD, TORSO, ARMS, LEGS), sets its palette, then calls run().
#   blender -b --factory-startup --python-exit-code 1 -P build_<set>.py -- [fast] [export] [shots]
# Frame: Blender x = -Roblox X (the character's LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud, floor z = 0.
# Joint pivots (r15_model.json): neck 5.24, shoulder 4.81, elbow 4.07, wrist 3.12, waist 3.25, hip 2.75, knee 1.38, ankle 0.57.
import bpy, os, sys, json, math, time, re
import numpy as np
from mathutils import Matrix, Vector as V
import qkit
from qkit import (Suit, slice_of, box_of, body_mesh, R15, vhem, topology, world_bvh, unwrap, density, paint, split,
                  material_for, shot, PLATE, TRIM, HORN, CLOTH, UNDER, LEATHER)

PI = math.pi
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FAST, EXPORT, SHOTS = "fast" in ARGS, "export" in ARGS, "shots" in ARGS


def fr(part, z, pad, gx=0.0, gy=None, hold=None, dz=0.0):
    """a band ring fitted to the body: (z + dz, rx + pad + gx, ry + pad + gy, cx, cy) from the part's real cross-section at z"""
    cx, cy, rx, ry = slice_of(part, z)
    if hold is not None: cx, cy = hold
    return (z + dz, rx + pad + gx, ry + pad + (gx if gy is None else gy), cx, cy)


def cover(part, z, pad, sq=2.15, gx=0.0, gy=None, hold=None, dz=0.0):
    """a band ring that really CONTAINS the part's cross-section at z with clearance pad: the slice's extents are grown until
    every section point sits inside the sq superellipse (the Man body is boxier than a 2.15 ring, so fr() lets its corners
    poke through cloth). Returns (z + dz, rx, ry, cx, cy)"""
    b = qkit.section(part, z); cx, cy, rx, ry = slice_of(part, z)
    if hold is not None: cx, cy = hold
    rx0 = max(float(np.abs(b[:, 0] - cx).max()), 0.02); ry0 = max(float(np.abs(b[:, 1] - cy).max()), 0.02)
    s = float(((np.abs(b[:, 0] - cx) / rx0) ** sq + (np.abs(b[:, 1] - cy) / ry0) ** sq).max() ** (1.0 / sq))
    return (z + dz, rx0 * s + pad + gx, ry0 * s + pad + (gx if gy is None else gy), cx, cy)


def reach(part, z, a, cx=None, cy=None):
    """how far the part's cross-section at z reaches from its centre in the direction of angle a (0 front, pi/2 the +x side)"""
    b = qkit.section(part, z); x, y, _, _ = slice_of(part, z)
    cx = x if cx is None else cx; cy = y if cy is None else cy
    return float(((b[:, 0] - cx) * math.sin(a) - (b[:, 1] - cy) * math.cos(a)).max())


# The under-layer: the Man body's limbs and torso are chamfered boxes, and a rounded plate fitted to them leaves the box
# corners standing out along every edge. So a set ships one slim, rounded dark tube (padding / mail / trousers) per body
# part it covers, and AvatarService hides that body part while the set is worn (AvatarConfig.HideUnderArmour - keep its
# lists in step with the parts each set passes here). The tubes follow the real slices' extents with a rounded section
# (the plates, fitted off the same slices plus their pad, sit outside them), and run past each joint pivot with a rounded
# end so neighbouring tubes overlap and stay closed when the joint bends.
UNDER_SPAN = {   # body part: ring heights, top -> bottom (inside the part's mesh; the rounded ends are added past them)
    "UpperTorso": (5.14, 4.95, 4.60, 4.20, 3.80, 3.45, 3.30),
    "LowerTorso": (3.44, 3.25, 3.00, 2.84),
    "LeftUpperArm": (4.98, 4.80, 4.50, 4.20, 3.98),
    "LeftLowerArm": (4.20, 4.04, 3.70, 3.40, 3.16),
    "LeftUpperLeg": (3.12, 2.80, 2.20, 1.60, 1.30),
    "LeftLowerLeg": (1.50, 1.30, 0.90, 0.62),
}
UNDER_END = 0.10  # how far each tube runs past its last ring, closing to a rounded end


def under_layer(prefix, suit_of, parts, pad=0.0, N=20):
    """one rounded tube per body part in `parts` (left limbs are mirrored to the right), into suit_of[part]"""
    for part in parts:
        side_ = "L_" if part.startswith("Left") else ""
        S = suit_of[part]
        S.piece("%s_%sUnder%s" % (prefix, side_, part.replace("Left", "")), part, mirror=part.startswith("Left"))
        rings = []
        for z in UNDER_SPAN[part]:
            cx, cy, rx, ry = slice_of(part, z); rings.append((z, rx + pad, ry + pad, cx, cy))
        z0, rx0, ry0, cx0, cy0 = rings[0]; z1, rx1, ry1, cx1, cy1 = rings[-1]
        top = [(z0 + UNDER_END * 0.6, rx0 * 0.86, ry0 * 0.86, cx0, cy0), (z0 + UNDER_END, rx0 * 0.55, ry0 * 0.55, cx0, cy0)]
        bot = [(z1 - UNDER_END * 0.6, rx1 * 0.86, ry1 * 0.86, cx1, cy1), (z1 - UNDER_END, rx1 * 0.55, ry1 * 0.55, cx1, cy1)]
        S.pod(list(reversed(bot)) + list(reversed(rings)) + top, reg=UNDER, cap0=UNDER, cap1=UNDER, label="under " + part, N=N, sq=2.15, soft=60)


def side(d, w=0.55):
    return (vhem(-d, PI / 2, w), vhem(-d, -PI / 2, w))


def smooth1(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)


def palette(tones, pale, ember=(0.18, 0.04, 0.025), leather_region=HORN):
    """tones = {region: [(shadow), (mid), (light)]} as sRGB file values; leather_region is painted as leather"""
    for reg, t in tones.items(): qkit.TONES[reg] = t
    qkit.KIND[leather_region] = LEATHER
    qkit.PALE[:] = pale; qkit.EMBER[:] = ember


def suits(prefix):
    return Suit(prefix + "_Head"), Suit(prefix + "_Torso"), Suit(prefix + "_Arms"), Suit(prefix + "_Legs")


AVATAR_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "src", "ReplicatedStorage", "Shared", "Config", "AvatarConfig.luau")


def hidden_parts(set_name):
    """the body parts the game hides while this set is worn: AvatarConfig.HideUnderArmour.Parts[set_name], read from the Luau"""
    src = open(AVATAR_CONFIG, encoding="utf-8").read()
    block = src[src.index("HideUnderArmour"):]
    m = re.search(r"\b%s\s*=\s*\{(.*?)\}" % set_name, block, re.S)
    return re.findall(r'"(\w+)"', m.group(1))


def _body(hidden):
    mat = bpy.data.materials.new("Body"); mat.use_nodes = True; b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.045, 0.040, 0.040, 1); b.inputs["Roughness"].default_value = 0.9
    for name in R15:
        if name == "HumanoidRootPart" or name in hidden: continue  # hidden in game while the set is worn (AvatarConfig.HideUnderArmour)
        v, fs = body_mesh(name); me = bpy.data.meshes.new("body_" + name)
        me.from_pydata([tuple(p) for p in v], [], [list(reversed(f)) for f in fs]); me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new("body_" + name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)


def _night_lights():
    """previews under a DF3-like night: violet ambient, warm lantern key, cool moon rim, teal bounce (the game's own light is judged in Studio)"""
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
    try: sc.eevee.taa_render_samples = 32
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; nt = w.node_tree
    bgn = next(n for n in nt.nodes if n.type == 'BACKGROUND'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    bgn.inputs[0].default_value = (0.020, 0.010, 0.032, 1)
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (0.30, 0.22, 0.42, 1); amb.inputs[1].default_value = 0.9
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); nt.links.new(amb.outputs['Background'], mx.inputs[1]); nt.links.new(bgn.outputs['Background'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    def L(name, rot, energy, col):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = col; ld.angle = math.radians(15)
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.rotation_euler = [math.radians(r) for r in rot]
    L("lantern", (55, 0, 40), 3.6, (1.0, 0.66, 0.38)); L("moon", (-50, 0, 200), 1.1, (0.55, 0.50, 0.95)); L("bounce", (120, 0, -30), 0.35, (0.30, 0.75, 0.75))


def run(set_name, set_dir, all_suits, tag, median=0.13, paint_kw=None):
    """finish, paint, split, export and shoot one set. tag = file prefix of the previews (renders/<tag>_<view>.png)"""
    t0 = time.time()
    out_dir = os.path.join(set_dir, "renders"); exp = os.path.join(set_dir, "export"); os.makedirs(out_dir, exist_ok=True); os.makedirs(exp, exist_ok=True)
    for s in all_suits:
        s.finish(); t = topology(s.ob); print("TOPO", s.name, t, "pieces", len(s.pieces))
        assert t["tris"] == 0 and t["ngons"] == 0 and t["boundary"] == 0 and t["non_manifold"] == 0, s.name
    bvh = world_bvh(all_suits); objs = []
    for s in all_suits:
        n, hid = unwrap(s.ob); d = density(s.ob, 1024)
        print("UV %s islands %d hidden %d px/stud median %.1f p10 %.1f" % (s.name, n, hid, np.median(d), np.percentile(d, 10)))
        png = os.path.join(exp, s.name + ".png")
        if FAST:
            s.img = bpy.data.images.new(s.name, 8, 8); s.img.pixels.foreach_set(np.tile(np.array((0.2, 0.19, 0.19, 1), np.float32), 64))
        else:
            kw = dict(seed=3 + all_suits.index(s), median=median, edge_s=0.75, wear_w=0.06); kw.update(paint_kw or {})
            st = paint(s, 1024, png, bvh, **kw)
            print("PAINT", s.name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items()}, "%.0f s" % (time.time() - t0))
            assert not st["nan"] and st["clash"] == 0
        objs += split(s, material_for(s.img, s.name), s.name)
        s.ob.hide_render = True
    names = [r["name"] for o, r in objs]; assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
    print("PIECES", len(objs), "tris", sum(r["triangles"] for o, r in objs))
    hidden = hidden_parts(set_name); print("HIDDEN", hidden); _body(hidden)

    if EXPORT:
        meta = {"set": set_name, "body": "locked R15 Man (art/armor/r15/reference)", "frame": "each GLB is in its body part's space, Roblox axes "
                "(+X avatar right, +Y up, -Z forward), origin = part centre; c / s = the mesh's bbox centre / size in that space", "meshes": {}}
        byp = {}
        for o, r in objs: byp.setdefault(r["rides"], []).append((o, r))
        for part, lst in sorted(byp.items()):
            for o in bpy.context.selected_objects: o.select_set(False)
            name = set_name + "_" + part
            tmp = [bpy.data.objects.new("tmp", o.data.copy()) for o, r in lst]
            for t in tmp: bpy.context.scene.collection.objects.link(t); t.select_set(True)
            bpy.context.view_layer.objects.active = tmp[0]
            if len(tmp) > 1: bpy.ops.object.join()
            j = bpy.context.view_layer.objects.active; j.name = name; j.data.name = name
            c, h = box_of(part)
            # Blender frame -> part space, Roblox axes: move to the part centre, turn 180 about Z, and the glTF Y-up conversion
            # (x, y, z) -> (x, z, -y) lands exactly on Roblox (-x_b, z_b, y_b)
            j.data.transform(Matrix.Rotation(PI, 4, "Z") @ Matrix.Translation(-c)); j.data.update()
            vs = np.array([v.co[:] for v in j.data.vertices]); lo, hi = vs.min(0), vs.max(0)
            rlo = np.array((lo[0], lo[2], -hi[1])); rhi = np.array((hi[0], hi[2], -lo[1]))
            tri = sum(len(p.vertices) - 2 for p in j.data.polygons); assert tri <= 19500, (name, tri)
            bpy.ops.export_scene.gltf(filepath=os.path.join(exp, name + ".glb"), use_selection=True, export_format="GLB", export_yup=True, export_apply=True,
                                      export_image_format="AUTO", export_materials="EXPORT")
            meta["meshes"][name] = {"part": part, "tris": tri, "c": [round(float(x), 4) for x in (rlo + rhi) / 2], "s": [round(float(x), 4) for x in rhi - rlo],
                                    "texture": lst[0][1]["tex"] + ".png", "pieces": [r["name"] for o, r in lst]}
            print("@@", name, part, tri, meta["meshes"][name]["c"], meta["meshes"][name]["s"])
            bpy.data.objects.remove(j)
        json.dump(meta, open(os.path.join(exp, "parts.json"), "w"), indent=1)
        print("EXPORT", len(meta["meshes"]), "meshes", sum(m["tris"] for m in meta["meshes"].values()), "tris")

    if SHOTS:
        _night_lights()
        for view, loc, tgt, ortho, res in (("front", (0, -40, 3.4), (0, 0, 3.4), 7.4, (900, 1100)), ("q34", (24, -30, 8), (0, 0.1, 3.4), 7.6, (900, 1100)),
                                           ("back", (0, 40, 3.4), (0, 0, 3.4), 7.4, (900, 1100)), ("side", (40, 0, 3.4), (0, 0, 3.4), 7.4, (900, 1100)),
                                           ("helm", (14, -24, 7.4), (0, 0, 5.85), 2.6, (900, 800)), ("arm", (30, -18, 5), (1.2, 0, 3.9), 3.4, (900, 1000))):
            shot(os.path.join(out_dir, "%s_%s.png" % (tag, view)), loc, tgt, ortho, res)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(set_dir, set_name + ".blend"))
    print("DONE %.0f s" % (time.time() - t0))
    return objs
