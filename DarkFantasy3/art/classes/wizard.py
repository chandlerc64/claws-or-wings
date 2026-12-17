# wizard.py - "Ashen Magus" (Wizard class): a heavy, worn wool robe scorched at the hem, deep hood that hides the
# face in shadow, layered mantle, bell sleeves, hand wraps, oxblood stole, a belt of pouches, vials and a scroll case,
# a grimoire chained at the hip, and a gnarled staff with a small cursed crystal caged in roots.
# Thumbnail trait: the tall pointed hood + the staff. Violet only on the crystal and the grimoire clasp (art bible 5%).
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector as V
import armor_lib as AL
import classlib as CL
import garments as G
import body as B

J = B.J


def materials():
    return {
        "wool": CL.mat_scan("WZ_Wool", "poly_wool_herringbone", 1.6, tint=(0.36, 0.35, 0.33), hsv=(0.5, 0.4, 0.6),
                            rough_add=0.08, normal=1.3, mud=0.85, mud_h=1.1, scorch=0.85, grime=0.5, sheen=0.2),
        "mantle": CL.mat_scan("WZ_Mantle", "hessian_230", 1.4, tint=(0.24, 0.235, 0.22), hsv=(0.5, 0.35, 0.5),
                              rough_add=0.05, normal=0.9, grime=0.7, sheen=0.25),
        "hood": CL.mat_scan("WZ_Hood", "hessian_230", 1.5, tint=(0.22, 0.215, 0.21), hsv=(0.5, 0.3, 0.5),
                            rough_add=0.08, normal=1.0, grime=0.5, sheen=0.35),
        "stole": CL.mat_scan("WZ_Stole", "velour_velvet", 2.0, tint=(0.30, 0.075, 0.06), hsv=(0.5, 0.55, 0.42),
                             rough_add=0.15, normal=0.5, grime=0.45, sheen=0.5, scorch=0.5),
        "linen": CL.mat_scan("WZ_Linen", "rough_linen", 2.2, tint=(0.40, 0.36, 0.30), hsv=(0.5, 0.5, 0.65),
                             normal=0.9, grime=0.6, sheen=0.2),
        "leather": CL.mat_scan("WZ_Leather", "brown_leather", 1.2, tint=(0.55, 0.42, 0.33), hsv=(0.5, 0.8, 0.6),
                               normal=1.0, wear=0.12, wear_col=(0.32, 0.22, 0.15), grime=0.25, mud=0.9, mud_h=0.7),
        "iron": AL.mat_metal("WZ_Iron", (0.045, 0.043, 0.042), (0.26, 0.25, 0.24), 0.55, 0.32,
                             rust=(0.20, 0.08, 0.03), scratch=0.3),
        "brass": AL.mat_metal("WZ_Brass", (0.16, 0.11, 0.05), (0.55, 0.42, 0.22), 0.45, 0.28,
                              rust=(0.07, 0.12, 0.08), scratch=0.25),
        "wood": CL.mat_scan("WZ_Wood", "bark_brown_02", 1.8, tint=(0.45, 0.40, 0.36), hsv=(0.5, 0.5, 0.55),
                            normal=1.2, grime=0.5),
        "paper": CL.mat_scan("WZ_Paper", "rough_linen", 3.0, tint=(0.62, 0.55, 0.40), hsv=(0.5, 0.6, 0.85), grime=0.7),
        "glass": CL.mat_glass("WZ_VialGlass", (0.35, 0.40, 0.34), (0.08, 0.25, 0.18), 0.06),
        "glass2": CL.mat_glass("WZ_VialGlass2", (0.40, 0.30, 0.30), (0.30, 0.04, 0.03), 0.04),
        "crystal": AL.mat_crystal("WZ_Crystal", (0.12, 0.04, 0.22), (0.50, 0.16, 0.95), 0.9),
        "bone": CL.mat_scan("WZ_Bone", "rough_linen", 4.0, tint=(0.70, 0.64, 0.52), hsv=(0.5, 0.3, 0.9), grime=0.8),
    }


def build(body, rig):
    coll = AL.collection("Wizard")
    ctx = G.Ctx(body, rig, coll)
    M = materials()
    sk = ctx.sk
    parts = []

    # ---- robe: neck to the floor, torso hulled (no arms), skirt wide enough for a stride, folds deepen downward
    no_arms = ctx.bvh(G.TORSO | G.LEGS | {"Head"})
    tears = CL.tear_field(11, 9, width=(0.05, 0.12), depth=(0.10, 0.34))
    folds = CL.fold_field(5, 8, 8)

    def ell(z):
        if z > 3.15:
            return (0.30, 0.22)
        k = 3.15 - z
        return (0.58 + k * 0.16, 0.44 + k * 0.12)
    nth = 76
    ths = [2 * math.pi * j / nth for j in range(nth)]
    robe = G.drape(ctx, "WZ_Robe", no_arms, 4.90, G.hem_fn(0.20, tears), ths, gap=0.055, cxy=(0, 0.05),
                   min_ell=ell, folds=folds, fold_amp=lambda u: 0.02 + 0.095 * max(0, u - 0.3) / 0.7,
                   flare=lambda u: 0.05 * max(0, u - 0.6), nu=46, thick=0.03, uv_scale=1.0)
    robe.data.materials.append(M["wool"])

    def robe_w(p):
        if p.z > 3.05:
            return sk.weights(p, G.TORSO)
        f = min(1.0, (3.05 - p.z) / 0.7) * 0.8
        side = max(-1, min(1, p.x / 0.16))
        wl = (side + 1) / 2
        return {"LowerTorso": 1 - f, "LeftUpperLeg": f * wl, "RightUpperLeg": f * (1 - wl)}
    sk.apply(robe, rig, fn=robe_w)
    parts.append(robe)

    # ---- bell sleeves: snug at the shoulder, flaring to the wrist, the back of the cuff hangs longer and torn
    for side, sg in (("Left", 1), ("Right", -1)):
        mx = (lambda p: p) if sg > 0 else B.mirror_x
        path = [mx(J["shoulder"]) + V((0, 0, 0.06)), mx(J["elbow"]), mx(J["wrist"])]
        arm_bvh = ctx.bvh({side + "UpperArm", side + "LowerArm"})
        st = CL.tear_field(20 + sg, 4, width=(0.10, 0.22), depth=(0.04, 0.12))
        sl = G.limb_tube(ctx, f"WZ_Sleeve{side}", path, -0.02, 0.97, arm_bvh, gap=0.05, nu=26, nv=24,
                         flare=lambda t: 0.30 * max(0, (t - 0.55) / 0.42) ** 1.6,
                         ext=lambda th, st=st: 0.30 * max(0, -math.cos(th)) ** 2 - st(th),
                         folds=CL.fold_field(30 + sg, 5, 5), fold_amp=0.05, thick=0.026)
        sl.data.materials.append(M["wool"])
        L1 = (path[1] - path[0]).length
        L2 = (path[2] - path[1]).length

        def sw(p, path=path, side=side, L1=L1, L2=L2):
            t = (p - path[0]).dot((path[1] - path[0]).normalized()) / L1
            if t < 0.88:
                return {side + "UpperArm": 1.0} if t > 0.12 else {side + "UpperArm": 0.75, "UpperTorso": 0.25}
            f = min(1, (t - 0.88) / 0.24)
            return {side + "UpperArm": 1 - f, side + "LowerArm": f}
        sk.apply(sl, rig, fn=sw)
        parts.append(sl)

    # ---- mantle: shoulder cape over robe + sleeve tops, ragged hem, longer at the back
    full = ctx.bvh(None)
    mt = CL.tear_field(41, 7, width=(0.06, 0.16), depth=(0.08, 0.22))
    mantle = G.drape(ctx, "WZ_Mantle", full, 5.00,
                     lambda th: 3.92 - 0.34 * (0.5 - 0.5 * math.cos(th)) + mt(th), ths, gap=0.07, cxy=(0, 0.05),
                     folds=CL.fold_field(42, 7, 11), fold_amp=lambda u: 0.06 * u ** 1.2, flare=lambda u: 0.03 * u ** 1.5,
                     nu=22, thick=0.035, uv_scale=1.0)
    mantle.data.materials.append(M["mantle"])

    def mant_w(p):
        w = sk.weights(p)
        out = {}
        for b, x in w.items():
            if "Arm" in b or "Hand" in b:
                out[b] = x * 0.45
                out["UpperTorso"] = out.get("UpperTorso", 0) + x * 0.55
            elif b in ("UpperTorso", "LowerTorso", "Head"):
                out["UpperTorso"] = out.get("UpperTorso", 0) + x
        return out
    sk.apply(mantle, rig, fn=mant_w)
    parts.append(mantle)

    # ---- hood: deep, peaked, the brim pushed forward so the face sits in shadow
    hd = G.hood(ctx, "WZ_Hood", gap=0.10, peak=0.26, open_w=0.82, brim=0.22, thick=0.03, open_phi=44)
    hd.data.materials.append(M["hood"])
    parts.append(hd)

    # ---- stole: two oxblood strips down the front over the robe, frayed at the ends
    robe_bvh = G.obj_bvh(robe)
    bm = bmesh.new()
    for sg in (1, -1):
        pts = []
        for z in np.linspace(4.05, 1.55, 26):
            x = sg * (0.13 + 0.03 * max(0, (4.5 - z)) / 3)
            pts.append(V((x, -0.9, z)))
        pn = []
        for p in pts:
            hit = robe_bvh.ray_cast(V((p.x, -2.0, p.z)), V((0, 1, 0)), 3.0)
            if hit[0] is not None:
                n = hit[1] if hit[1].y < 0 else -hit[1]
                pn.append((hit[0] + n * 0.012, n))
        G.ribbon(bm, pn, 0.17, 0.012, 0)
        # frayed end: a few hanging threads
        end, n = pn[-1]
        for k in range(7):
            q = end + V((sg * 0.0 + (k - 3) * 0.022, -0.004, 0))
            CL.tube(bm, [q, q + V((0, -0.003, -0.05 - 0.04 * random.Random(k).random()))], 0.006, 4, 0)
    stole = CL.bm_finish("WZ_Stole", bm, coll, [M["stole"]])
    CL.cube_uv(stole, 1.0)
    AL.finish(stole, subd=0)
    sk.apply(stole, rig, fn=robe_w)
    parts.append(stole)

    # ---- belt with buckle, then the hanging kit (all LowerTorso)
    band = G.ring_band(robe_bvh, 3.22, 3.38, (0, 0.05), 0.012, nv=72, nu=3)
    belt = CL.grid_mesh("WZ_Belt", band, True, coll, 1.0, 0.02)
    belt.data.materials.append(M["leather"])
    parts.append(belt)
    belt_bvh = G.obj_bvh(belt)
    p, n = G.place_on(belt_bvh, 0.0, 3.30, lift=0.01)
    bm = bmesh.new()
    # buckle frame (4 bars) + tongue
    for (off, size) in ((V((-0.075, 0, 0)), (0.024, 0.02, 0.21)), (V((0.075, 0, 0)), (0.024, 0.02, 0.21)),
                        (V((0, 0, 0.095)), (0.17, 0.02, 0.024)), (V((0, 0, -0.095)), (0.17, 0.02, 0.024)),
                        (V((0.0, -0.006, 0)), (0.12, 0.012, 0.016))):
        c = p + V((off.x, 0, off.z)) + n * 0.012
        CL.box(bm, c, size, (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))))
    buckle = CL.bm_finish("WZ_Buckle", bm, coll, [M["iron"]], bevel=0.004)
    AL.finish(buckle, subd=0)
    parts.append(buckle)

    kit = []
    # pouches: left hip front, right hip
    for th, w, h, d in ((0.95, 0.24, 0.26, 0.11), (-1.05, 0.20, 0.22, 0.10), (2.4, 0.18, 0.20, 0.09)):
        p, n = G.place_on(robe_bvh, th, 3.10, lift=0.0)
        t = V((0, 0, 1)).cross(n).normalized()
        bm = bmesh.new()
        CL.box(bm, p + n * d / 2 + V((0, 0, -0.03)), (w, d, h), (t, n, V((0, 0, 1))))
        # flap
        CL.box(bm, p + n * (d + 0.008) + V((0, 0, 0.05)), (w * 1.04, 0.014, h * 0.55), (t, n, V((0, 0, 1))))
        po = CL.bm_finish(f"WZ_Pouch{len(kit)}", bm, coll, [M["leather"]], bevel=0.02, subd=1)
        CL.cube_uv(po, 1.0)
        AL.finish(po, subd=0)
        kit.append(po)
        bm = bmesh.new()
        AL.rivet(bm, p + n * (d + 0.02) + V((0, 0, 0.0)), n, r=0.018, h=0.012)
        rv = CL.bm_finish(f"WZ_PouchStud{len(kit)}", bm, coll, [M["brass"]])
        AL.finish(rv, subd=0)
        kit.append(rv)
    # vials on the right hip (glass + glowing liquid + cork)
    for k, th in enumerate((-0.55, -0.72, -0.88)):
        p, n = G.place_on(robe_bvh, th, 3.02, lift=0.045)
        bm = bmesh.new()
        AL.lathe(bm, p + V((0, 0, -0.13)), V((0, 0, 1)),
                 [(0.0, 0), (0.035, 0.005), (0.042, 0.04), (0.042, 0.13), (0.018, 0.16), (0.016, 0.20)], seg=12)
        vg = CL.bm_finish(f"WZ_Vial{k}", bm, coll, [M["glass"] if k != 1 else M["glass2"]])
        kit.append(vg)
        bm = bmesh.new()
        AL.lathe(bm, p + V((0, 0, 0.065)), V((0, 0, 1)), [(0.017, 0), (0.019, 0.03), (0.015, 0.045)], seg=10)
        ck = CL.bm_finish(f"WZ_Cork{k}", bm, coll, [M["wood"]])
        CL.cube_uv(ck)
        AL.finish(ck, subd=0)
        kit.append(ck)
    # scroll case across the lower back
    p, n = G.place_on(robe_bvh, math.pi, 3.12, lift=0.07)
    bm = bmesh.new()
    a = p + V((0.34, 0, 0.12))
    b2 = p + V((-0.34, 0, -0.10))
    CL.tube(bm, [a, b2], 0.06, 14, 0)
    for q in (a, b2, a.lerp(b2, 0.5)):
        CL.tube(bm, [q + (b2 - a).normalized() * -0.02, q + (b2 - a).normalized() * 0.02], 0.067, 14, 1)
    sc = CL.bm_finish("WZ_ScrollCase", bm, coll, [M["leather"], M["brass"]])
    CL.cube_uv(sc)
    AL.finish(sc, subd=0)
    kit.append(sc)
    # grimoire hanging on a chain at the left thigh
    hp, hn = G.place_on(robe_bvh, 1.45, 3.20, lift=0.03)
    book_c = hp + hn * 0.10 + V((0, 0, -0.62))
    bm = bmesh.new()
    t = V((0, 1, 0))
    fr = (V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1)))
    CL.box(bm, book_c, (0.40, 0.11, 0.52), fr, mat=1)          # pages
    CL.box(bm, book_c + V((0.058, 0, 0)), (0.43, 0.018, 0.55), fr, mat=0)   # covers
    CL.box(bm, book_c + V((-0.058, 0, 0)), (0.43, 0.018, 0.55), fr, mat=0)
    CL.box(bm, book_c + V((0, 0.21, 0)), (0.13, 0.03, 0.55), fr, mat=0)    # spine
    bk = CL.bm_finish("WZ_Grimoire", bm, coll, [M["leather"], M["paper"]], bevel=0.008)
    CL.cube_uv(bk, 1.0)
    AL.finish(bk, subd=0)
    kit.append(bk)
    bm = bmesh.new()
    for sy in (-1, 1):
        for sz in (-1, 1):
            c = book_c + V((0, sy * 0.19, sz * 0.25))
            CL.box(bm, c + V((0.07, 0, 0)), (0.08, 0.06, 0.06), fr)
            CL.box(bm, c + V((-0.07, 0, 0)), (0.08, 0.06, 0.06), fr)
    CL.box(bm, book_c + V((0, -0.215, 0)), (0.15, 0.03, 0.09), fr)  # clasp
    AL.gem(bm, book_c + V((0.075, -0.05, 0.06)), V((1, 0, 0)), 0.035, 0.05, 0.03, mat=1)
    ir = CL.bm_finish("WZ_GrimoireIron", bm, coll, [M["iron"], M["crystal"]], bevel=0.006)
    AL.finish(ir, subd=0)
    kit.append(ir)
    bm = bmesh.new()
    CL.chain(bm, [hp + hn * 0.02, hp + hn * 0.09 + V((0, 0.02, -0.30)), book_c + V((0, 0.0, 0.29))], link=0.045, wire=0.009)
    ch = CL.bm_finish("WZ_Chain", bm, coll, [M["iron"]])
    AL.finish(ch, subd=0, wear=True)
    kit.append(ch)
    for k in kit + [belt]:
        if not k.data.uv_layers:
            CL.cube_uv(k)
        if "rest" not in k.data.attributes:
            AL.finish(k, subd=0)
        CL.rigid(k, rig, "LowerTorso")
    CL.rigid(buckle, rig, "LowerTorso")
    parts += kit

    # ---- hand wraps (linen over the palm and wrist; fingers bare) and wrapped boots
    for side, sg in (("Left", 1), ("Right", -1)):
        mx = (lambda p: p) if sg > 0 else B.mirror_x
        parts += G.glove(ctx, f"WZ_Glove{side}", side, M["linen"], wrap=True)
        lb = ctx.bvh({side + "LowerLeg", side + "Foot"})
        boot = G.limb_tube(ctx, f"WZ_BootShaft{side}", [mx(J["knee"]), mx(J["ankle"])], 0.55, 1.04, lb,
                           gap=0.03, nu=16, nv=20, bands=lambda t, th: 0.008 * (((t * 20) % 1.0) ** 0.6), thick=0.03)
        boot.data.materials.append(M["leather"])
        AL.finish(boot, subd=0)
        sk.apply(boot, rig, bones={side + "LowerLeg", side + "Foot"})
        parts.append(boot)
        heel = V((mx(J["ankle"]).x, 0.20, 0.11))
        toe = V((mx(J["ankle"]).x + sg * 0.03, -0.62, 0.07))
        foot = G.limb_tube(ctx, f"WZ_BootFoot{side}", [heel, toe], -0.04, 1.0, lb, gap=0.035, nu=16, nv=20,
                           thick=0.03, zfloor=0.0, rmin=0.04, cap0=True)
        foot.data.materials.append(M["leather"])
        AL.finish(foot, subd=0)
        CL.rigid(foot, rig, side + "Foot")
        parts.append(foot)

    for ob in (robe, mantle, hd, belt) + tuple(p for p in parts if p.name.startswith("WZ_Sleeve")):
        if "rest" not in ob.data.attributes:
            AL.finish(ob, subd=0)

    # ---- staff (a separate Tool in game; rigid to the right hand here)
    parts.append(staff(coll, rig, M))
    return coll, parts


def staff(coll, rig, M):
    rnd = random.Random(8)
    base = V((-0.95, -0.06, 0.02))
    pts, rad = [], []
    for k in range(40):
        t = k / 39
        z = 0.02 + 6.05 * t
        pts.append(V((base.x + 0.05 * math.sin(t * 5.3) - 0.04 * t, base.y + 0.04 * math.sin(t * 3.1 + 1), z)))
        knot = 0.018 * math.exp(-((t - 0.38) / 0.02) ** 2) + 0.022 * math.exp(-((t - 0.71) / 0.025) ** 2)
        rad.append(0.062 - 0.012 * t + knot)
    bm = bmesh.new()
    CL.tube(bm, pts, rad, 12, 0, noise_amp=0.12, seed=3)
    top = pts[-1]
    # root cage: 5 tendrils spiralling up and closing over the crystal
    for r in range(5):
        a0 = 2 * math.pi * r / 5
        tp, tr = [], []
        for k in range(18):
            t = k / 17
            a = a0 + t * 2.2
            rr = 0.06 + 0.13 * math.sin(t * math.pi) ** 0.8
            tp.append(top + V((math.cos(a) * rr, math.sin(a) * rr, -0.08 + 0.78 * t)))
            tr.append(0.030 * (1 - t) + 0.007)
        CL.tube(bm, tp, tr, 7, 0, noise_amp=0.15, seed=r)
    wood = CL.bm_finish("WZ_StaffWood", bm, coll, [M["wood"]])
    CL.cube_uv(wood, 1.0)
    AL.finish(wood, subd=0)
    bm = bmesh.new()
    for z in (5.78, 5.92, 3.55):
        k = min(range(40), key=lambda i: abs(pts[i].z - z))
        CL.tube(bm, [pts[k] - V((0, 0, 0.03)), pts[k] + V((0, 0, 0.03))], rad[k] + 0.012, 14, 0)
    iron = CL.bm_finish("WZ_StaffIron", bm, coll, [M["iron"]])
    AL.finish(iron, subd=0)
    bm = bmesh.new()
    AL.crystal(bm, top + V((0, 0, 0.12)), V((0.05, 0.0, 1)), 0.38, 0.065, sides=6, seed=4, sink=0.0)
    AL.crystal(bm, top + V((0.03, 0.01, 0.16)), V((0.5, 0.2, 1)), 0.16, 0.03, sides=5, seed=9, sink=0.0)
    cr = CL.bm_finish("WZ_StaffCrystal", bm, coll, [M["crystal"]], smooth=False)
    AL.finish(cr, subd=0, wear=False)
    # a bone charm on a cord
    bm = bmesh.new()
    cp = pts[-4] + V((0.07, 0, 0))
    CL.tube(bm, [cp, cp + V((0.02, -0.01, -0.22))], 0.006, 5, 0)
    AL.lathe(bm, cp + V((0.02, -0.01, -0.33)), V((0, 0, 1)), [(0.0, 0), (0.025, 0.02), (0.03, 0.06), (0.018, 0.10), (0.022, 0.12), (0.0, 0.13)], seg=8, mat=1)
    charm = CL.bm_finish("WZ_StaffCharm", bm, coll, [M["linen"], M["bone"]])
    CL.cube_uv(charm)
    AL.finish(charm, subd=0)
    for ob in (wood, iron, cr, charm):
        CL.rigid(ob, rig, "RightHand")
    staff_ob = AL.join([wood, iron, cr, charm], "WZ_Staff")
    return staff_ob
