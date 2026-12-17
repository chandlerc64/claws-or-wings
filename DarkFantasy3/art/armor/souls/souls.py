# souls.py - Dark Fantasy 3 armour, souls-like pass (Chandler's "dark souls level" direction, ART_DIRECTION sec. 6).
# Takes the base sets in ../ArmorSets.blend and rebuilds them as heavy, layered, worn gothic kit:
#   gambeson -> mail skirt -> fluted plate with pointed couters/poleyns -> torn tabard (+ heavy cape on the knight)
#   -> belts, straps, buckles, pouches, scabbard. Voidcrystal: crystal erupting from cracks in the plate, dim carved
#   runes, halo/shards/back fan moved to an optional raid-boss variant. Ironbound: patched gambeson, dented helm,
#   rope belt, mismatched pieces.
# Run (Blender 5.3), from this folder:
#   blender -b ../ArmorSets.blend --factory-startup --python-exit-code 1 -P souls.py -- build          -> ArmorSouls.blend
#   blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- render [quick] [Set] [view]
#   blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- close [quick] [Set]
#   blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- export
#   py make_sheets.py
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import importlib
import bpy, bmesh
from mathutils import Vector as V
import armor_lib as AL
import souls_lib as SL
import souls_stage as ST
for mod in (SL, ST):
    importlib.reload(mod)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = ARGS[0] if ARGS else "build"
RENDERS = os.path.join(HERE, "renders")
os.makedirs(RENDERS, exist_ok=True)
VIOLET = (0.30, 0.15, 0.52)  # 7b: a desaturated, smouldering violet, never neon


def bone(rig, name):
    b = rig.data.bones[name]
    return rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local


def side_w(p, lo=0.04, hi=0.22):
    return SL.smooth(lo, hi, abs(p.x))


def skirt_weights(top_lock, bottom):
    """LowerTorso at the top, blending onto the upper leg on each side lower down (cloth/mail skirts)"""
    def fn(p):
        leg = SL.smooth(top_lock, bottom, p.z) * side_w(p)
        legname = "LeftUpperLeg" if p.x > 0 else "RightUpperLeg"
        return {"LowerTorso": 1 - leg, legname: leg}
    return fn


def cape_weights(p):
    up = SL.smooth(3.35, 3.6, p.z)
    return {"UpperTorso": up, "LowerTorso": 1 - up}


def remap_materials(obs, table):
    for ob in obs:
        for i, m in enumerate(ob.data.materials):
            if m and m.name in table:
                ob.data.materials[i] = table[m.name]


def set_objs(coll_name):
    return [o for o in bpy.data.collections[coll_name].objects if o.type == "MESH"]


def raid_variant(names):
    """the floating halo, shards and back fan live on only as an optional raid-boss variant (hidden here)"""
    raid = AL.collection("Voidcrystal_RaidBoss")
    for n in names:
        ob = bpy.data.objects.get(n)
        if not ob:
            continue
        for c in ob.users_collection:
            c.objects.unlink(ob)
        raid.objects.link(ob)
        ob.hide_render = True
    raid.hide_render = True
    lc = bpy.context.view_layer.layer_collection.children.get(raid.name)
    if lc:
        lc.exclude = True


def mat_mail(name, tone=0.22, rust=0.5):
    m = SL.fresh(name)
    p = AL.principled(m)
    vec, rest = SL.scaled_rest(m, 1.6, -1500, 0)
    ru = SL.scan(m, "rust_coarse_01", vec, -1200, -400, maps=("diffuse",))
    vor = AL.N(m, "ShaderNodeTexVoronoi", -1000, 200)
    AL.L(m, rest, vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 55
    vor.inputs["Randomness"].default_value = 0.15
    vor.feature = "F1"
    # a ring per cell: a donut band around each cell point, dark gaps between and through the middle
    dist = AL.mathn(m, "ABSOLUTE", AL.mathn(m, "SUBTRACT", vor.outputs["Distance"], 0.36, -900, 250), None, -850, 250)
    ring = AL.maprange(m, dist, 0.06, 0.16, 1, 0, -800, 200)
    col = AL.mixc(m, ring, (0.01, 0.01, 0.012), (tone, tone * 0.97, tone * 0.94), -600, 200)
    rm = AL.mathn(m, "MULTIPLY", AL.maprange(m, AL.noise(m, rest, 3.0, -1000, 500, detail=5), 0.45, 0.7, 0, 1, -800, 500), rust, -600, 500, clamp=True)
    col = AL.mixc(m, rm, col, SL.lum_tint(m, ru["diffuse"], (0.5, 0.4, 0.34), 0.7, -900, -400), -400, 200)
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, AL.mathn(m, "SUBTRACT", 1.0, AL.mathn(m, "MULTIPLY", rm, 0.8, -500, -100), -350, -100), p.inputs["Metallic"])
    AL.L(m, AL.mixc(m, rm, (0.45, 0.45, 0.45), (0.9, 0.9, 0.9), -350, 0), p.inputs["Roughness"])
    b = AL.N(m, "ShaderNodeBump", -400, -300)
    b.inputs["Strength"].default_value = 0.9
    AL.L(m, ring, b.inputs["Height"])
    AL.L(m, b.outputs[0], p.inputs["Normal"])
    return m


def mail_skirt(name, bvh, coll, mat, z_top, z_bot, gap=0.03, seg=96, rows=22, seed=1):
    """a hauberk skirt hanging from the waist: hugs the hips, falls straight below the widest point, ragged hem"""
    import random
    rnd = random.Random(seed)
    c0 = V((0, 0.03, 0))
    bm = bmesh.new()
    hems = [1.0 - rnd.uniform(0, 0.05) for _ in range(seg)]
    rprev = [None] * seg
    grid = []
    for j in range(rows):
        t = j / (rows - 1)
        row = []
        for k in range(seg):
            al = 2 * math.pi * k / seg
            d = V((math.sin(al), -math.cos(al), 0))
            z = z_top - (z_top - z_bot) * t * hems[k]
            cc = V((c0.x, c0.y, z))
            hp, _ = SL.hit_from(bvh, cc, d, far=0.68)
            r = ((hp - cc).dot(d) + gap) if hp is not None else (rprev[k] if rprev[k] is not None else 0.5)
            if rprev[k] is not None:
                r = max(r, rprev[k])
            rprev[k] = r
            row.append(bm.verts.new(cc + d * r))
        grid.append(row)
    for j in range(rows - 1):
        for k in range(seg):
            bm.faces.new((grid[j][k], grid[j][(k + 1) % seg], grid[j + 1][(k + 1) % seg], grid[j + 1][k]))
    ob = SL.new_mesh_object(name, bm, coll, [mat])
    SL.solidify(ob, 0.018, offset=1.0)
    return ob


def ring_points(bvh, c, gap, tilt=0.0, tilt_dir=math.pi / 2, seg=64):
    pts, dirs = [], []
    for k in range(seg):
        al = 2 * math.pi * k / seg
        d = V((math.sin(al), -math.cos(al), 0))
        cc = V(c) + V((0, 0, tilt * math.cos(al - tilt_dir)))
        hp, _ = SL.hit_from(bvh, cc, d, far=0.75)
        pts.append((hp + d * gap) if hp is not None else cc + d * 0.5)
        dirs.append(d)
    sm = [(pts[k - 1] + pts[k] * 2 + pts[(k + 1) % seg]) / 4 for k in range(seg)]
    return sm, dirs


def at_angle(pts, dirs, deg):
    k = int(round((deg % 360) / 360 * len(pts))) % len(pts)
    return pts[k], dirs[k]


def couter_poleyn(name, bvh, coll, mat, joint, back, lateral, r, point_len, point_dir, wing, gothic=True):
    """pointed cop over the joint (`back` = which way the joint points) + a fan wing on the outside"""
    hp, _ = SL.hit_from(bvh, joint, back, far=2.0)
    bm = bmesh.new()
    obs = []
    if wing:
        wp, _ = SL.hit_from(bvh, joint + V(back) * 0.03, lateral, far=2.0)
        if wp is not None:
            SL.leaf_plate(bm, wp + V(lateral) * 0.012, V(lateral) + V(back) * 0.35, V((0, 0, 1)),
                          wing[0], wing[1], dome=0.035, cusps=4 if gothic else 0, cusp_depth=0.11 if gothic else 0,
                          ribs=7 if gothic else 0, rib_h=0.012 if gothic else 0.0, bend=0.045)
    ob = SL.new_mesh_object(name, bm, coll, [mat])
    if wing:
        SL.solidify(ob, 0.018, offset=-1.0)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    if hp is not None:
        SL.pointed_cop(bm, hp - V(back) * 0.02, back, r, point_len, point_dir)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def straps(prefix, bvh, coll, leather, metal, rig, specs):
    """leather straps with small buckles around limbs: specs = [(bone, t, buckle side sign)]"""
    out = []
    for i, (bn, t, sgn) in enumerate(specs):
        a, b = bone(rig, bn)
        ob, samples, (c, ax, f, s) = SL.ring_band(f"{prefix}Strap_{bn}_{i}", bvh, coll, [leather, metal], a, b, t,
                                                  0.05, 0.008, 0.012, seg=48, front=(0, -1, 0))
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        k = 12 if sgn > 0 else 36  # 90 deg = +X side (avatar left), 270 deg = -X
        p = samples[k]
        n = (p - c - ax * ax.dot(p - c)).normalized()
        SL.buckle(bm, p + n * 0.012, n, ax, 0.05, 0.055, bar=0.009, depth=0.01, mat=1)
        bm.to_mesh(ob.data)
        bm.free()
        out.append(SL.finish_piece(ob, rig, bn))
    return out


# ------------------------------------------------------------------------------------------------ Voidcrystal
def voidcrystal(rig, body):
    coll = bpy.data.collections["Voidcrystal"]
    raid_variant(["VC_HaloA", "VC_HaloB", "VC_Shards", "VC_BackCrystals"])
    plate = SL.mat_plate("S_VC_Plate", (0.19, 0.19, 0.21), edge_col=(0.40, 0.40, 0.43), rough=(0.40, 0.66), rust=0.45,
                         mud=0.55, crack_glow=VIOLET, seed=0.2)
    trim = SL.mat_plate("S_VC_Trim", (0.14, 0.13, 0.13), edge_col=(0.42, 0.38, 0.33), rough=(0.38, 0.60), rust=0.6,
                        mud=0.5, crack_glow=VIOLET, seed=0.9)
    crystal = SL.mat_crystal_cursed("S_VC_Crystal")
    leather = SL.mat_leather("S_VC_Leather", (0.30, 0.25, 0.23), mud=0.5)
    grip = SL.mat_leather("S_VC_Grip", (0.18, 0.15, 0.15), mud=0.0, seed=1.3)
    cloth = SL.mat_cloth("S_VC_Tabard", (0.095, 0.06, 0.08), grime=0.85, scorch=0.55, sat=0.45, seed=0.4)
    cape = SL.mat_cloth("S_VC_Cape", (0.065, 0.058, 0.06), scale=1.8, grime=0.9, scorch=0.7, sat=0.3, seed=1.1)
    gamb = SL.mat_cloth("S_VC_Gambeson", (0.07, 0.06, 0.06), grime=0.5, scorch=0.2, sat=0.4, seed=2.4, quilt=0.6)
    mail = mat_mail("S_VC_Mail", tone=0.10, rust=0.45)
    rune_img = next(n.image for n in bpy.data.materials["VC_Rune"].node_tree.nodes if n.type == "TEX_IMAGE")
    rune = SL.mat_rune_carved("S_VC_RuneCarved", rune_img, 16, glow=VIOLET, strength=0.03)
    ember = SL.mat_ember("S_VC_Ember", VIOLET, 0.025)
    remap_materials(set_objs("Voidcrystal"), {"VC_Metal": plate, "VC_Trim": trim, "VC_Crystal": crystal,
                                              "VC_Leather": leather, "VC_Rune": rune, "VC_Glow": ember,
                                              "VC_Cloth": gamb})
    O = bpy.data.objects
    # the shoulder crystal fans become shards growing out of the pauldrons (less than half the size), the fauld's
    # crystal claws become stubs under the tabard
    for s in ("L", "R"):
        a, _ = bone(rig, ("Left" if s == "L" else "Right") + "UpperArm")
        SL.shrink_islands(O["VC_Pauldron" + s], "Crystal", 0.22 if s == "R" else 0.12, a)
    SL.shrink_islands(O["VC_Belt"], "Crystal", 0.3, V((0, 0, 3.5)))
    # --- gothic fluting + dents
    ut, _ = bone(rig, "UpperTorso")
    a, b = bone(rig, "UpperTorso")
    SL.flute(O["VC_Chest"], a, b, 26, 0.02, front=(0, -1, 0), fan_pivot=(0, -0.3, 3.25), fade=0.12)
    for side, sg in (("Left", 1), ("Right", -1)):
        s = side[0]
        a, b = bone(rig, side + "UpperArm")
        SL.flute(O["VC_Pauldron" + s], a, b, 22, 0.016, front=(sg, 0, 0.3), fan_pivot=tuple(a + V((sg * 0.1, 0, 0.35))), fade=0.1)
        a, b = bone(rig, side + "LowerArm")
        SL.flute(O["VC_Vambrace" + s], a, b, 11, 0.011, front=(sg * 0.6, -0.8, 0), arc=115)
        a, b = bone(rig, side + "UpperLeg")
        SL.flute(O["VC_Cuisse" + s], a, b, 12, 0.014, front=(0, -1, 0), arc=80)
        a, b = bone(rig, side + "LowerLeg")
        SL.flute(O["VC_Greave" + s], a, b, 12, 0.012, front=(0, -1, 0), arc=70)
    a, b = bone(rig, "Head")
    SL.flute(O["VC_Helm"], b, a, 18, 0.010, front=(0, -1, 0), fade=0.25)
    for k, n in enumerate(("VC_Chest", "VC_Helm", "VC_PauldronL", "VC_PauldronR", "VC_GreaveL", "VC_GreaveR", "VC_CuisseR")):
        SL.dents(O[n], 3, (0.05, 0.10), (0.008, 0.016), seed=40 + k)
    # --- cursed: crystal erupting out of split plate. ART_DIRECTION 7b: magic is rare and restrained ("a faint rune,
    # one crystal"), so one hero wound on the chest and two small ones on the sword side, not seven
    sites = [("VC_Chest", (0.30, -0.5, 4.35), (0.35, -1, 0.15), 1.15, 8),
             ("VC_PauldronR", (-0.85, 0.35, 4.85), (-0.4, 0.8, 0.6), 0.7, 5),
             ("VC_GauntletR", (-0.92, -0.12, 2.72), (-0.6, -0.8, 0), 0.4, 4)]
    for i, (n, hint, out, size, count) in enumerate(sites):
        cob = SL.crack_eruption(O[n], V(hint), V(out), coll, crystal, seed=7 + i * 13, size=size, count=count)
        SL.join_into(O[n], [cob])
    base_pieces = [o for o in set_objs("Voidcrystal") if o.name != "VC_ArmingSuit"]
    for o in base_pieces:
        SL.finish_piece(o, rig, o.get("rides") or o.vertex_groups[0].name, shade=False)
    # --- layers
    new = []
    bvh_soft = SL.bvh_from([body, O["VC_ArmingSuit"]])
    ms = mail_skirt("VC_MailSkirt", bvh_soft, coll, mail, 3.22, 2.12, seed=3)
    new.append(SL.finish_piece(ms, rig, weight_fn=skirt_weights(3.0, 2.5)))
    for side, sg in (("Left", 1), ("Right", -1)):
        bvh = SL.bvh_from(set_objs("Voidcrystal"))
        a, b = bone(rig, side + "LowerArm")
        cp = couter_poleyn(f"VC_Couter{side[0]}", bvh, coll, plate, a, V((0, 1, 0)), V((sg, 0, 0)), 0.115, 0.17,
                           V((0, 1, -0.4)), wing=(0.115, 0.17))
        new.append(SL.finish_piece(cp, rig, side + "LowerArm"))
        a, b = bone(rig, side + "LowerLeg")
        pl = couter_poleyn(f"VC_Poleyn{side[0]}", bvh, coll, plate, a + V((0, 0, 0.03)), V((0, -1, 0.1)), V((sg, 0, 0)),
                           0.125, 0.15, V((0, -0.5, -1)), wing=(0.12, 0.18))
        new.append(SL.finish_piece(pl, rig, side + "LowerLeg"))
    bvh = SL.bvh_from(set_objs("Voidcrystal"))
    for nm, out, rgt, ln in (("VC_TabardFront", (0, -1, 0), (1, 0, 0), 2.0), ("VC_TabardBack", (0, 1, 0), (-1, 0, 0), 2.1)):
        tb = SL.drape(nm, bvh, coll, [cloth], V((0, 0, 3.30)), rgt, (0, 0, -1), out, 0.26, ln, flare=0.55, gap=0.022,
                      folds=3.5, fold_amp=0.045, tears=5, tear_depth=0.24, seed=len(nm), thick=0.016)
        new.append(SL.finish_piece(tb, rig, weight_fn=skirt_weights(3.05, 2.4)))
    # sword belt, buckle, pouches, scabbard + sword
    bvh = SL.bvh_from(set_objs("Voidcrystal"))
    pts, dirs = ring_points(bvh, (0, 0.02, 3.12), 0.006, tilt=-0.08)
    bm = bmesh.new()
    vs_top = [bm.verts.new(p + V((0, 0, 0.04))) for p in pts]
    vs_bot = [bm.verts.new(p - V((0, 0, 0.04))) for p in pts]
    n = len(pts)
    for k in range(n):
        bm.faces.new((vs_bot[k], vs_bot[(k + 1) % n], vs_top[(k + 1) % n], vs_top[k]))
    belt = SL.new_mesh_object("VC_SwordBelt", bm, coll, [leather, trim, grip])
    SL.solidify(belt, 0.018, offset=1.0)
    bm = bmesh.new()
    bm.from_mesh(belt.data)
    p, d = at_angle(pts, dirs, 0)
    SL.buckle(bm, p + d * 0.02, d, V((0, 0, 1)), 0.10, 0.10, bar=0.014, depth=0.014, mat=1)
    for ang, sz in ((-55, 1.0), (-125, 0.85)):
        p, d = at_angle(pts, dirs, ang)
        SL.pouch(bm, p + d * 0.02 + V((0, 0, 0.02)), d, V((0, 0, 1)), 0.16 * sz, 0.21 * sz, 0.085 * sz, mat=0, flap_mat=0)
    p, d = at_angle(pts, dirs, 100)
    top = p + d * 0.06 + V((0, 0, -0.06))
    tip = top + V((0.16, 0.55, -1.95))
    SL.scabbard_and_sword(bm, top, tip, V((1, 0, 0)), {"leather": 0, "metal": 1, "grip": 2})
    SL.tube(bm, [p + d * 0.02, top + V((0, 0, 0.02))], 0.012, seg=6, mat=0)
    bm.to_mesh(belt.data)
    bm.free()
    new.append(SL.finish_piece(belt, rig, "LowerTorso"))
    new += straps("VC_", plates_bvh("Voidcrystal"), coll, leather, trim, rig,
                  [("LeftLowerLeg", 0.30, 1), ("LeftLowerLeg", 0.72, 1), ("RightLowerLeg", 0.30, -1),
                   ("RightLowerLeg", 0.72, -1), ("LeftLowerArm", 0.55, 1), ("RightLowerArm", 0.55, -1),
                   ("LeftUpperLeg", 0.62, 1), ("RightUpperLeg", 0.62, -1)])
    # the heavy cape goes on last, over everything behind
    bvh = SL.bvh_from(set_objs("Voidcrystal"))
    cp = SL.drape("VC_Cape", bvh, coll, [cape], V((0, 0, 4.92)), (-1, 0, 0), (0, 0, -1), (0, 1, 0), 0.60, 4.40,
                  flare=0.55, gap=0.035, folds=6.0, fold_amp=0.075, tears=7, tear_depth=0.17, seed=11, thick=0.026,
                  top_curve=0.12)
    new.append(SL.finish_piece(cp, rig, weight_fn=cape_weights))
    # cape clasps: two worn discs on the collar where the cape is pinned
    bm = bmesh.new()
    for sg in (1, -1):
        hp, hn = SL.hit_from(bvh, V((sg * 0.30, -0.2, 4.85)), V((0, -1, 0.35)), far=0.6)
        if hp is not None:
            AL.lathe(bm, hp, hn, [(0.075, 0), (0.07, 0.02), (0.045, 0.032), (0.0, 0.036)], seg=20, mat=0)
    clasp = SL.new_mesh_object("VC_CapeClasps", bm, coll, [trim])
    new.append(SL.finish_piece(clasp, rig, "UpperTorso"))
    return new


def plates_bvh(coll_name):
    """only the plate and body layers: straps must not wrap around hanging cloth"""
    return SL.bvh_from([o for o in set_objs(coll_name) if not any(k in o.name for k in ("Tabard", "Cape", "Mail", "Patch"))])


# ------------------------------------------------------------------------------------------------ Ironbound
def ironbound(rig, body):
    coll = bpy.data.collections["Ironbound"]
    # armour pass 3 (ARMOR_CRITIQUE X3): dark munition iron. The old light tone (0.34) with bright edges reflected the
    # violet night sky in Roblox and read as pink plaster with white zigzags; a dark albedo reflects a dark, tinted world
    iron = SL.mat_plate("S_IB_Iron", (0.13, 0.13, 0.14), edge_col=(0.42, 0.42, 0.43), rough=(0.55, 0.85), rust=0.6,
                        mud=0.9, mud_top=2.1, seed=0.5, steel="rusty_metal_02", scratch=0.25, cav_grime=0.95)
    iron_b = SL.mat_plate("S_IB_IronOdd", (0.15, 0.13, 0.11), edge_col=(0.40, 0.38, 0.35), rough=(0.58, 0.86), rust=1.2,
                          mud=0.9, mud_top=2.1, seed=1.7, scratch=0.25, cav_grime=0.95)  # mismatched, older, browner
    leather = SL.mat_leather("S_IB_Leather", (0.50, 0.40, 0.32), mud=0.8)
    dleather = SL.mat_leather("S_IB_DarkLeather", (0.28, 0.23, 0.20), mud=0.8, seed=0.7)
    tabard = SL.mat_cloth("S_IB_Tabard", (0.32, 0.20, 0.10), scale=7.0, grime=1.0, scorch=0.25, sat=1.0, seed=0.3,
                          mud=0.9, breakup=1.0, hem_lo=0.35)
    patch = SL.mat_cloth("S_IB_Patch", (0.34, 0.24, 0.14), scale=7.0, grime=0.6, scorch=0.0, sat=0.9, seed=2.1)
    gamb = SL.mat_cloth("S_IB_Gambeson", (0.24, 0.145, 0.065), grime=0.7, scorch=0.15, sat=1.0, seed=3.3, mud=0.8,
                        quilt=0.9, breakup=1.0, hem_lo=0.35)
    trousers = SL.mat_cloth("S_IB_Trousers", (0.12, 0.10, 0.08), scale=7.0, grime=0.7, scorch=0.0, sat=0.5, seed=4.1,
                            mud=1.0, breakup=1.0, hem_lo=0.35)
    ropem = SL.mat_cloth("S_IB_Rope", (0.62, 0.52, 0.38), tex="hessian_230", scale=9.0, grime=0.3, scorch=0.0,
                         sat=0.6, seed=0.9, mud=0.2)
    mail = mat_mail("S_IB_Mail", tone=0.15, rust=0.8)
    remap_materials(set_objs("Ironbound"), {"IB_Iron": iron, "IB_Rivet": iron, "IB_Leather": leather,
                                            "IB_DarkLeather": dleather, "IB_Mail": mail, "IB_Gambeson": gamb,
                                            "IB_Trousers": trousers})
    O = bpy.data.objects
    for n in ("IB_PauldronR", "IB_GreaveL"):  # mismatched: an older, browner, rustier pair from another harness
        remap_materials([O[n]], {"S_IB_Iron": iron_b})
    a, b = bone(rig, "UpperTorso")
    # pass 3: fewer, deeper flutes (8 x 0.03, was 14 x 0.014) that survive the refit onto the blocky torso, fading out
    # before the plate edge (fade 0.25) so the ridge wear no longer draws bright zigzag "stitches" across the chest
    SL.flute(O["IB_Chest"], a, b, 8, 0.03, front=(0, -1, 0), fan_pivot=(0, -0.3, 3.3), fade=0.25)
    # hard use: the helm and breastplate took real blows
    SL.dents(O["IB_Helm"], 7, (0.07, 0.14), (0.018, 0.034), seed=3)
    SL.dents(O["IB_Chest"], 6, (0.06, 0.13), (0.014, 0.028), seed=5)
    for k, n in enumerate(("IB_PauldronL", "IB_PauldronR", "IB_GreaveL", "IB_GreaveR", "IB_VambraceL", "IB_SabatonR")):
        SL.dents(O[n], 3, (0.04, 0.09), (0.01, 0.02), seed=20 + k)
    for o in [o for o in set_objs("Ironbound") if o.name != "IB_ArmingSuit"]:
        SL.finish_piece(o, rig, o.get("rides") or o.vertex_groups[0].name, shade=False)
    new = []
    # pass 3: a plackart riveted over the lower breastplate (cusped, pointed top): the torso reads as two layers of
    # plate instead of one slab
    hp, hn = SL.hit_from(SL.bvh_from([O["IB_Chest"]]), V((0, 0, 3.76)), V((0, -1, 0)), far=1.5)
    assert hp is not None, "plackart: no chest under the ray"
    bm = bmesh.new()
    SL.leaf_plate(bm, hp + V((0, -0.016, 0)), V((0, -1, 0.12)), V((0, 0, 1)), 0.46, 0.30, dome=0.05, cusps=3,
                  cusp_depth=0.10, ribs=0, rib_h=0.0, bend=0.07, mat=0, n_phi=64, n_rho=6)
    pk = SL.new_mesh_object("IB_Plackart", bm, coll, [iron])
    SL.solidify(pk, 0.022)
    SL.bevel_mod(pk, 0.006)
    pbvh = SL.bvh_from([pk])
    bm = bmesh.new()
    for x, z in ((-0.30, 3.70), (0.30, 3.70), (-0.15, 3.92), (0.15, 3.92)):  # rivet heads seated on the plate
        rp, rn = SL.hit_from(pbvh, V((x, hp.y, z)), V((0, -1, 0)), far=1.0)
        if rp is not None:
            AL.lathe(bm, rp - rn * 0.004, rn, [(0.024, 0.0), (0.022, 0.010), (0.012, 0.018), (0.0, 0.020)], seg=10,
                     mat=0)
    SL.join_into(pk, [SL.new_mesh_object("IB_PlackartRivets", bm, coll, [iron])])
    new.append(SL.finish_piece(pk, rig, "UpperTorso"))
    suit = SL.bvh_from([body, O["IB_ArmingSuit"]])
    ms = mail_skirt("IB_MailSkirt", suit, coll, mail, 3.20, 2.32, seed=9)
    new.append(SL.finish_piece(ms, rig, weight_fn=skirt_weights(3.0, 2.6)))
    # patched gambeson: hessian patches where the gambeson shows (upper arms, thigh)
    for i, (c, out, rgt, bn, w, l) in enumerate([((0.80, 0.08, 4.05), (1, 0, 0), (0, -1, 0), "LeftUpperArm", 0.07, 0.15),
                                                 ((-0.74, -0.08, 3.98), (0, -1, 0), (1, 0, 0), "RightUpperArm", 0.06, 0.13),
                                                 ((-0.34, -0.1, 2.40), (0, -1, 0), (1, 0, 0), "RightUpperLeg", 0.08, 0.16)]):
        pt = SL.drape(f"IB_Patch{i}", suit, coll, [patch], V(c) + V((0, 0, l / 2)), rgt, (0, 0, -1), out, w, l,
                      flare=0.0, gap=0.004, nu=10, nv=10, folds=0, fold_amp=0.0, tears=0, tear_depth=0, seed=i,
                      thick=0.006)
        new.append(SL.finish_piece(pt, rig, bn))
    for side, sg in (("Left", 1), ("Right", -1)):
        bvh = SL.bvh_from(set_objs("Ironbound"))
        a, b = bone(rig, side + "LowerArm")
        cp = couter_poleyn(f"IB_Couter{side[0]}", bvh, coll, iron, a, V((0, 1, 0)), V((sg, 0, 0)), 0.10, 0.06,
                           V((0, 1, -0.3)), wing=(0.09, 0.12) if side == "Left" else None, gothic=False)
        new.append(SL.finish_piece(cp, rig, side + "LowerArm"))
    bvh = SL.bvh_from(set_objs("Ironbound"))
    for nm, out, rgt, ln in (("IB_TabardFront", (0, -1, 0), (1, 0, 0), 1.30), ("IB_TabardBack", (0, 1, 0), (-1, 0, 0), 1.38)):
        tb = SL.drape(nm, bvh, coll, [tabard], V((0, 0, 3.32)), rgt, (0, 0, -1), out, 0.30, ln, flare=0.30, gap=0.02,
                      folds=3.0, fold_amp=0.03, tears=3, tear_depth=0.2, seed=len(nm) + 50, thick=0.014)
        new.append(SL.finish_piece(tb, rig, weight_fn=skirt_weights(3.05, 2.5)))
    bvh = SL.bvh_from(set_objs("Ironbound"))
    tp = SL.drape("IB_TabardPatch", bvh, coll, [patch], V((0.10, 0, 2.86)), (1, 0, 0), (0, 0, -1), (0, -1, 0), 0.08,
                  0.17, flare=0.0, gap=0.004, nu=10, nv=10, folds=0, fold_amp=0.0, tears=0, tear_depth=0, seed=4,
                  thick=0.006)
    new.append(SL.finish_piece(tp, rig, weight_fn=skirt_weights(3.05, 2.5)))
    # rope belt with a knot and hanging tails, a sack pouch tied to it
    bvh = SL.bvh_from(set_objs("Ironbound"))
    pts, dirs = ring_points(bvh, (0, 0.02, 3.16), 0.010, tilt=-0.05, tilt_dir=-math.pi / 2)
    bm = bmesh.new()
    SL.rope(bm, pts, r=0.016, twist=90.0, mat=0)
    p, d = at_angle(pts, dirs, -25)
    AL.lathe(bm, p + d * 0.015, d, [(0.04, 0), (0.042, 0.02), (0.025, 0.04), (0.0, 0.045)], seg=10, mat=0)
    for k, off in enumerate((-0.02, 0.025)):
        q = p + d * 0.03 + V((off, 0, 0))
        SL.rope(bm, [q, q + V((off * 0.5, -0.02, -0.12)), q + V((off, -0.015, -0.24)), q + V((off * 1.2, -0.01, -0.30 - k * 0.04))],
                r=0.013, twist=8.0, mat=0, closed=False)
    p, d = at_angle(pts, dirs, -100)
    SL.pouch(bm, p + d * 0.02, d, V((0, 0, 1)), 0.15, 0.19, 0.08, mat=1, flap_mat=1)
    rb = SL.new_mesh_object("IB_RopeBelt", bm, coll, [ropem, patch])
    new.append(SL.finish_piece(rb, rig, "LowerTorso"))
    new += straps("IB_", plates_bvh("Ironbound"), coll, dleather, iron, rig,
                  [("LeftLowerLeg", 0.35, 1), ("RightLowerLeg", 0.35, -1), ("RightLowerLeg", 0.75, -1),
                   ("LeftLowerArm", 0.5, 1)])
    return new


# ------------------------------------------------------------------------------------------------ stages
def build():
    rig = bpy.data.objects["R15"]
    body = bpy.data.objects["Body"]
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    ST.build_stage()
    report = {}
    for nm, fn in (("Voidcrystal", voidcrystal), ("Ironbound", ironbound)):
        new = fn(rig, body)
        bpy.context.view_layer.update()
        for o in set_objs(nm):  # Roblox MeshPart cap is 20k tris: keep every piece under 19.5k
            t = AL.tris(o)
            if t > 19500:
                arm = o.modifiers.get("Armature")
                if arm:
                    o.modifiers.remove(arm)
                d = o.modifiers.new("Fit", "DECIMATE")
                d.ratio = 19300 / t
                AL.apply_mods(o)
                AL.store_wear(o)
                AL.store_rest(o)
                AL.bind(o, rig)
                print("@@ decimated", o.name, t, "->", AL.tris(o))
        report[nm] = {o.name: {"tris": AL.tris(o), "rides": o.get("rides")} for o in set_objs(nm)}
        print("@@", nm, "pieces", len(report[nm]), "new", [o.name for o in new], "tris",
              sum(v["tris"] for v in report[nm].values()))
    over = {s: {k: v["tris"] for k, v in d.items() if v["tris"] > 19500} for s, d in report.items()}
    print("@@ over budget", over)
    with open(os.path.join(HERE, "parts_tris.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    # data blocks only: save_as_mainfile also writes the UI state inherited from ArmorSets.blend
    # (it carried a foreign file-browser path); maps stay relative.
    D = bpy.data
    ids = set(D.scenes) | set(D.objects) | set(D.collections) | set(D.materials) | set(D.images) \
        | set(D.node_groups) | set(D.worlds)
    D.libraries.write(os.path.join(HERE, "ArmorSouls.blend"), ids, path_remap="RELATIVE", compress=True)


def show_only(set_name):
    for c in bpy.data.collections:
        if c.name in ("Ironbound", "Voidcrystal"):
            c.hide_render = c.name != set_name
            c.hide_viewport = c.name != set_name


VIEWS = {"front": ((0, -17.0, 3.4), (0, 0, 3.0), 55), "side": ((17.0, 0, 3.4), (0, 0, 3.0), 55),
         "back": ((0, 17.0, 3.4), (0, 0, 3.0), 55), "3q": ((10.5, -13.5, 4.2), (0, 0, 3.0), 55)}
CLOSE = {
    "Voidcrystal": {"chest_crack": ((1.3, -3.1, 4.75), (0.22, -0.45, 4.3)),
                    "back_eruption": ((-1.9, 3.0, 5.3), (-0.75, 0.3, 4.75)),
                    "cape": ((0.9, 4.2, 2.4), (0.0, 0.5, 2.0)),
                    "gauntlet": ((-2.3, -2.3, 3.2), (-0.9, -0.1, 2.85)),
                    "knee_mud": ((1.5, -2.7, 1.7), (0.35, -0.3, 1.3)),
                    "belt_hem": ((1.6, -2.8, 2.9), (0.35, -0.3, 2.55)),
                    "helm": ((1.0, -2.5, 5.65), (0.0, -0.3, 5.45))},
    "Ironbound": {"helm_dents": ((1.0, -2.5, 5.6), (0.0, -0.3, 5.35)),
                  "arm_patch": ((2.7, -1.4, 4.2), (0.82, 0.05, 3.95)),
                  "rope_belt": ((0.9, -2.8, 3.25), (-0.05, -0.4, 3.0)),
                  "greave_mud": ((1.6, -2.6, 1.3), (0.33, -0.3, 1.0)),
                  "odd_pauldron": ((-2.7, -1.7, 4.9), (-0.72, 0.0, 4.55)),
                  "hem": ((0.8, -2.9, 2.3), (0.0, -0.35, 2.15))},
}


def render_stage(quick):
    ST.use_gpu()
    sets = [a for a in ARGS[1:] if a in ("Ironbound", "Voidcrystal")] or ["Voidcrystal", "Ironbound"]
    views = [a for a in ARGS[1:] if a in VIEWS] or list(VIEWS)
    w, h, spp = (480, 720, 24) if quick else (720, 1080, 96)
    for s in sets:
        show_only(s)
        for v in views:
            loc, aim, lens = VIEWS[v]
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            ST.render(cam, os.path.join(RENDERS, f"{s}_{v}{'_q' if quick else ''}.png"), w, h, spp)
            bpy.data.objects.remove(cam)


def close_stage(quick):
    ST.use_gpu()
    sets = [a for a in ARGS[1:] if a in ("Ironbound", "Voidcrystal")] or ["Voidcrystal", "Ironbound"]
    only = [a for a in ARGS[1:] if any(a in CLOSE[s] for s in CLOSE)]
    w, h, spp = (480, 480, 24) if quick else (720, 720, 96)
    for s in sets:
        show_only(s)
        for k, (loc, aim) in CLOSE[s].items():
            if only and k not in only:
                continue
            cam = ST.camera("Cam_" + k, loc, aim, 85, dof=4.0)
            # a dim cool fill from the camera side: close-ups sit inside the pauldron/cape shadow and crush to pure
            # black otherwise (section 8 point 4: "never pure black")
            fill = ST.light(bpy.data.collections["Stage"], "CloseFill", "AREA", V(loc) + V((0, 0, 0.6)), aim,
                            ST.MOON, 40.0 if s == "Voidcrystal" else 0.0, size=3.0)  # only the blackened plate needs it
            ST.render(cam, os.path.join(RENDERS, f"{s}_close_{k}{'_q' if quick else ''}.png"), w, h, spp)
            bpy.data.objects.remove(cam)
            bpy.data.objects.remove(fill)


def export_stage():
    out = os.path.join(HERE, "export")
    os.makedirs(out, exist_ok=True)
    rig = bpy.data.objects["R15"]
    body = bpy.data.objects["Body"]
    raid = bpy.data.collections["Voidcrystal_RaidBoss"]
    lc = bpy.context.view_layer.layer_collection.children.get(raid.name)
    lc.exclude = False
    parts = {"units": "1 unit = 1 stud, Blender Z up, avatar faces -Y, avatar LEFT = +X. Height 5.8 studs. Pieces ride "
                      "the R15 bone in 'rides' (rigid, weight 1.0); 'blend:' pieces (mail skirt, tabards, cape) carry "
                      "smooth weights over the listed bones.", "sets": {}}
    for file_name, colls in (("Voidcrystal_Knight", ["Voidcrystal"]), ("Ironbound", ["Ironbound"]),
                             ("Voidcrystal_RaidBossExtras", ["Voidcrystal_RaidBoss"])):
        obs = [o for c in colls for o in bpy.data.collections[c].objects if o.type == "MESH"]
        if file_name != "Voidcrystal_RaidBossExtras":
            obs = [body] + obs
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for o in obs + [rig]:
            o.hide_set(False)
            o.hide_viewport = False
            o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, file_name + ".glb"), use_selection=True,
                                  export_format="GLB", export_skins=True, export_animations=False, export_apply=False,
                                  export_image_format="NONE")  # slots only: textures come from the bake
        info = {o.name: {"rides": o.get("rides", "skinned"), "tris": AL.tris(o),
                         "materials": [m.name for m in o.data.materials]} for o in obs}
        parts["sets"][file_name] = {"pieces": info, "tris_total": sum(v["tris"] for v in info.values()),
                                    "max_piece_tris": max(v["tris"] for v in info.values())}
        print("@@ exported", file_name, parts["sets"][file_name]["tris_total"], parts["sets"][file_name]["max_piece_tris"])
    with open(os.path.join(out, "parts.json"), "w") as fh:
        json.dump(parts, fh, indent=1)


if STAGE == "build":
    build()
elif STAGE == "render":
    render_stage("quick" in ARGS)
elif STAGE == "close":
    close_stage("quick" in ARGS)
elif STAGE == "export":
    export_stage()
