# rogue.py - "Gravewarden" (Rogue / hunter class): linen shirt and wool trousers under a dark leather lamellar
# jerkin with split tassets, a hood with a ragged short cape, a face scarf, one blackened-iron pauldron on the left
# shoulder (asymmetry = thumbnail trait), bracers and gloves, tall folded boots, a waist belt, a baldric of throwing
# knives across the chest, a dagger across the lower back and a thigh pouch.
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
        "linen": CL.mat_scan("RG_Linen", "rough_linen", 2.2, tint=(0.36, 0.31, 0.25), hsv=(0.5, 0.5, 0.55),
                             normal=0.9, grime=0.6, sheen=0.2),
        "wool": CL.mat_scan("RG_Wool", "poly_wool_herringbone", 1.8, tint=(0.24, 0.20, 0.16), hsv=(0.5, 0.45, 0.5),
                            normal=1.2, grime=0.5, sheen=0.3, mud=0.9, mud_h=1.4),
        "leather": CL.mat_scan("RG_Leather", "brown_leather", 1.1, tint=(0.34, 0.27, 0.22), hsv=(0.5, 0.7, 0.5),
                               normal=1.0, wear=0.08, wear_col=(0.26, 0.19, 0.13), grime=0.15, mud=0.6, mud_h=0.9),
        "leather2": CL.mat_scan("RG_Leather2", "fabric_leather_02", 1.4, tint=(0.24, 0.21, 0.19), hsv=(0.5, 0.6, 0.5),
                                normal=1.0, wear=0.2, wear_col=(0.22, 0.17, 0.12), grime=0.3, mud=0.8, mud_h=1.0),
        "cloak": CL.mat_scan("RG_Cloak", "hessian_230", 1.3, tint=(0.17, 0.18, 0.17), hsv=(0.5, 0.35, 0.45),
                             normal=1.0, grime=0.6, sheen=0.08, mud=0.7, mud_h=3.2),
        "scarf": CL.mat_scan("RG_Scarf", "rough_linen", 2.0, tint=(0.20, 0.19, 0.18), hsv=(0.5, 0.4, 0.5),
                             normal=1.0, grime=0.5, sheen=0.2),
        "iron": AL.mat_metal("RG_Iron", (0.04, 0.04, 0.042), (0.30, 0.29, 0.28), 0.5, 0.3,
                             rust=(0.22, 0.09, 0.035), scratch=0.35),
        "steel": AL.mat_metal("RG_Steel", (0.20, 0.20, 0.21), (0.55, 0.55, 0.56), 0.28, 0.2, scratch=0.4),
        "brass": AL.mat_metal("RG_Brass", (0.15, 0.10, 0.05), (0.5, 0.4, 0.22), 0.45, 0.3, rust=(0.07, 0.12, 0.08)),
    }


def build(body, rig):
    coll = AL.collection("Rogue")
    ctx = G.Ctx(body, rig, coll)
    M = materials()
    sk = ctx.sk
    parts = []
    nth = 64
    ths = [2 * math.pi * j / nth for j in range(nth)]
    torso = ctx.bvh(G.TORSO | {"Head"})

    # ---- linen shirt (only shows at the collar and sleeves) + fitted sleeves
    shirt = G.drape(ctx, "RG_Shirt", torso, 4.92, lambda th: 2.95, ths, gap=0.035, cxy=(0, 0.04),
                    folds=CL.fold_field(1, 6, 9), fold_amp=lambda u: 0.008, nu=26, thick=0.015)
    shirt.data.materials.append(M["linen"])
    sk.apply(shirt, rig, bones=G.TORSO)
    parts.append(shirt)
    for side, sg in (("Left", 1), ("Right", -1)):
        mx = (lambda p: p) if sg > 0 else B.mirror_x
        path = [mx(J["shoulder"]) + V((0, 0, 0.05)), mx(J["elbow"]), mx(J["wrist"])]
        sl = G.limb_tube(ctx, f"RG_Sleeve{side}", path, -0.18, 0.80, ctx.bvh({side + "UpperArm", side + "LowerArm", "UpperTorso"}),
                         gap=0.035, nu=22, nv=18, folds=CL.fold_field(5 + sg, 5, 6), fold_amp=0.02, thick=0.015)
        sl.data.materials.append(M["linen"])
        sk.apply(sl, rig, bones={side + "UpperArm", side + "LowerArm", "UpperTorso"})
        parts.append(sl)
        # trousers: hip to mid-shin (tucked into the boots)
        lg = G.limb_tube(ctx, f"RG_Trouser{side}", [mx(J["hip"]) + V((0, 0, 0.18)), mx(J["knee"]), mx(J["ankle"])],
                         0.0, 0.80, ctx.bvh({side + "UpperLeg", side + "LowerLeg", "LowerTorso"}), gap=0.03, nu=26, nv=20,
                         folds=CL.fold_field(9 + sg, 5, 6), fold_amp=0.045, thick=0.02)
        lg.data.materials.append(M["wool"])
        sk.apply(lg, rig, bones={side + "UpperLeg", side + "LowerLeg", "LowerTorso"})
        parts.append(lg)

    # ---- leather lamellar jerkin: horizontal overlapping rows, split into 4 tassets below the belt
    def lames(u, th):
        z = 4.80 - u * (4.80 - 2.42)
        return 0.012 * (((4.80 - z) / 0.17) % 1.0) ** 1.6 if z < 4.45 else 0.0

    def jhem(th):
        # four tassets: deep notches at the front, back and both sides
        lift = 0.0
        for c in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
            dd = abs((th - c + math.pi) % (2 * math.pi) - math.pi)
            if dd < 0.16:
                lift += 0.42 * (1 - dd / 0.16)
        return 2.42 + lift + 0.015 * math.sin(th * 13)
    jerkin = G.drape(ctx, "RG_Jerkin", ctx.bvh(G.TORSO | G.LEGS), 4.86, jhem, ths, gap=0.07, cxy=(0, 0.04),
                     min_ell=lambda z: (0.30, 0.22) if z > 3.0 else (0.50, 0.37), extra=lames, nu=40, thick=0.04)
    jerkin.data.materials.append(M["leather"])

    def jw(p):
        if p.z > 3.0:
            return sk.weights(p, G.TORSO)
        f = min(1.0, (3.0 - p.z) / 0.5) * 0.75
        side = max(-1, min(1, p.x / 0.14))
        wl = (side + 1) / 2
        return {"LowerTorso": 1 - f, "LeftUpperLeg": f * wl, "RightUpperLeg": f * (1 - wl)}
    sk.apply(jerkin, rig, fn=jw)
    parts.append(jerkin)
    jb = G.obj_bvh(jerkin)

    # ---- hood + short ragged cape over the back and shoulders
    hd = G.hood(ctx, "RG_Hood", gap=0.07, peak=0.10, open_w=0.85, brim=0.16, flare=0.30, thick=0.03, seed=8, open_phi=40)
    hd.data.materials.append(M["cloak"])
    parts.append(hd)
    full = ctx.bvh(None)
    cths = list(np.linspace(math.radians(62), math.radians(298), 52))
    ct = CL.tear_field(91, 8, width=(0.05, 0.12), depth=(0.12, 0.40))
    cape = G.drape(ctx, "RG_Cape", full, lambda th: 5.0,
                   lambda th: 2.50 + 1.4 * math.sin(th) ** 4 + ct(th),
                   cths, gap=0.10, cxy=(0, 0.04), closed=False, hull=False,
                   folds=CL.fold_field(92, 7, 9), fold_amp=lambda u: 0.07 * u ** 1.1, flare=lambda u: 0.12 * u ** 1.3,
                   nu=36, thick=0.03)
    cape.data.materials.append(M["cloak"])

    def capew(p):
        if p.z > 4.4:
            w = sk.weights(p)
            out = {}
            for b, x in w.items():
                key = b if ("Arm" in b) else "UpperTorso"
                out[key] = out.get(key, 0) + (x * 0.4 if "Arm" in b else x)
            return out
        return {"UpperTorso": 1.0}
    sk.apply(cape, rig, fn=capew)
    parts.append(cape)

    # ---- face scarf: lower face and neck, wrapped
    c = V((0, 0.04, 5.36))
    bvhh = ctx.bvh(None, zmin=4.7)
    nu, nv = 14, 30
    P = np.zeros((nu, nv, 3))
    for i, pd in enumerate(np.linspace(97, 150, nu)):
        p = math.radians(pd)
        for j, th in enumerate(np.linspace(-1.9, 1.9, nv)):
            d = V((math.sin(p) * math.sin(th), -math.sin(p) * math.cos(th), math.cos(p)))
            r = G.outside_in(bvhh, c, d, 2.0)
            r = (r if not np.isnan(r) else 0.3) + 0.035 + 0.008 * math.sin(pd * 0.5 + th * 4)
            P[i, j] = c + d * r
    for _ in range(2):
        Q = P.copy()
        Q[1:-1, 1:-1] = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:] + 4 * P[1:-1, 1:-1]) / 8
        P = Q
    mask = CL.grid_mesh("RG_Mask", P, False, coll, 1.0, 0.018)
    mask.data.materials.append(M["scarf"])
    sk.apply(mask, rig, fn=lambda q: {"Head": 1.0} if q.z > 5.02 else {"Head": 0.5, "UpperTorso": 0.5})
    parts.append(mask)

    # ---- left pauldron: blackened iron dome + two lames, strapped
    sh = J["shoulder"]
    arm_t = ctx.bvh({"LeftUpperArm", "UpperTorso"})
    pa = G.dome(ctx, "RG_Pauldron", sh + V((0.02, 0.0, -0.06)), (0.45, 0, 1), 72, 0.12, arm_t, nu=14, nv=30,
                thick=0.035, lift=lambda u: 0.02 * math.sin(u * math.pi))
    pa.data.materials.append(M["iron"])
    AL.finish(pa, subd=0)
    parts.append(pa)
    lam = []
    c0 = sh + V((0.02, 0.0, -0.06))
    up = V((0.45, 0, 1)).normalized()
    for k in range(2):
        phs = np.radians(np.linspace(74 + k * 15, 92 + k * 15, 4))
        ths2 = np.radians(np.linspace(-70, 160, 22))
        f = (V((0, -1, 0)) - up * V((0, -1, 0)).dot(up)).normalized()
        s = up.cross(f).normalized()
        P = np.zeros((len(phs), len(ths2), 3))
        for i, p in enumerate(phs):
            for j, th in enumerate(ths2):
                d = (up * math.cos(p) + (f * math.cos(th) + s * math.sin(th)) * math.sin(p)).normalized()
                r = G.outside_in(arm_t, c0, d, 1.5)
                P[i, j] = c0 + d * ((r if not np.isnan(r) else 0.2) + 0.15 + 0.025 * k)
        lo = CL.grid_mesh(f"RG_PauldronLame{k}", P, False, coll, 1.0, 0.03)
        lo.data.materials.append(M["iron"])
        AL.finish(lo, subd=0)
        lam.append(lo)
    bm = bmesh.new()
    # rivets along the pauldron rim
    for j in range(9):
        th = math.radians(-60 + j * 25)
        f = (V((0, -1, 0)) - up * V((0, -1, 0)).dot(up)).normalized()
        s = up.cross(f).normalized()
        d = (up * math.cos(math.radians(62)) + (f * math.cos(th) + s * math.sin(th)) * math.sin(math.radians(62))).normalized()
        hit = G.obj_bvh(pa).ray_cast(c0 + d * 2, -d, 2.5)
        if hit[0] is not None:
            AL.rivet(bm, hit[0], d, r=0.02, h=0.014)
    rv = CL.bm_finish("RG_PauldronRivets", bm, coll, [M["brass"]])
    AL.finish(rv, subd=0)
    for ob in [pa, rv] + lam:
        sk.apply(ob, rig, fn=lambda q: {"LeftUpperArm": 0.6, "UpperTorso": 0.4} if q.z > 4.55 else {"LeftUpperArm": 1.0})
    parts += [pa, rv] + lam

    # ---- bracers + gloves, tall folded boots
    for side, sg in (("Left", 1), ("Right", -1)):
        mx = (lambda p: p) if sg > 0 else B.mirror_x
        hb = ctx.bvh({side + "LowerArm"})
        br = G.limb_tube(ctx, f"RG_Bracer{side}", [mx(J["elbow"]), mx(J["wrist"])], 0.30, 0.92, hb, gap=0.05,
                         nu=16, nv=18, flare=lambda t: 0.04 * max(0, (t - 0.85) / 0.12),
                         bands=lambda t, th: 0.012 if (abs(t - 0.45) < 0.035 or abs(t - 0.78) < 0.035) else 0.0,
                         thick=0.03)
        br.data.materials.append(M["leather2"])
        AL.finish(br, subd=0)
        sk.apply(br, rig, bones={side + "LowerArm"})
        parts.append(br)
        parts += G.glove(ctx, f"RG_Glove{side}", side, M["leather"], knuckles=M["iron"])
        lb = ctx.bvh({side + "LowerLeg", side + "Foot"})
        boot = G.limb_tube(ctx, f"RG_BootShaft{side}", [mx(J["knee"]) + V((0, 0, 0.25)), mx(J["ankle"])], -0.02, 1.10,
                           ctx.bvh({side + "LowerLeg", side + "Foot", side + "UpperLeg"}), gap=0.05, nu=22, nv=20,
                           flare=lambda t: 0.07 * max(0, (0.10 - t) / 0.12),
                           bands=lambda t, th: 0.010 * max(0, math.sin(t * 26 + th * 1.5)) * (1 if 0.55 < t < 0.85 else 0.2),
                           thick=0.035)
        boot.data.materials.append(M["leather2"])
        AL.finish(boot, subd=0)
        sk.apply(boot, rig, bones={side + "LowerLeg", side + "Foot"})
        parts.append(boot)
        heel = V((mx(J["ankle"]).x, 0.20, 0.11))
        toe = V((mx(J["ankle"]).x + sg * 0.03, -0.62, 0.07))
        foot = G.limb_tube(ctx, f"RG_BootFoot{side}", [heel, toe], -0.16, 1.0, lb, gap=0.026, nu=16, nv=20,
                           thick=0.035, zfloor=0.0, rmin=0.04, cap0=True)
        foot.data.materials.append(M["leather2"])
        AL.finish(foot, subd=0)
        CL.rigid(foot, rig, side + "Foot")
        parts.append(foot)

    # ---- belt, baldric of throwing knives, back dagger, thigh pouch
    band = G.ring_band(jb, 3.10, 3.26, (0, 0.04), 0.01, nv=64, nu=3)
    belt = CL.grid_mesh("RG_Belt", band, True, coll, 1.0, 0.022)
    belt.data.materials.append(M["leather2"])
    AL.finish(belt, subd=0)
    CL.rigid(belt, rig, "LowerTorso")
    parts.append(belt)
    # baldric: left shoulder over the chest to the right hip, and back over the shoulder blades
    bm = bmesh.new()
    front = []
    for k in range(26):
        t = k / 25
        x = 0.30 - 0.62 * t
        z = 4.84 - 1.55 * t
        front.append(V((x, -1.5, z)))
    pn = []
    for p in front:
        hit = jb.ray_cast(V((p.x, -2.0, p.z)), V((0, 1, 0)), 3.0)
        if hit[0] is not None:
            n = hit[1] if hit[1].y < 0 else -hit[1]
            pn.append((hit[0] + n * 0.012, n))
    G.ribbon(bm, pn, 0.13, 0.016, 0)
    back = []
    for k in range(26):
        t = k / 25
        x = 0.30 - 0.62 * t
        z = 4.84 - 1.55 * t
        hit = jb.ray_cast(V((x, 2.0, z)), V((0, -1, 0)), 3.0)
        if hit[0] is not None:
            n = hit[1] if hit[1].y > 0 else -hit[1]
            back.append((hit[0] + n * 0.012, n))
    G.ribbon(bm, back, 0.13, 0.016, 0)
    bal = CL.bm_finish("RG_Baldric", bm, coll, [M["leather"]])
    CL.cube_uv(bal)
    AL.finish(bal, subd=0)
    sk.apply(bal, rig, bones=G.TORSO)
    parts.append(bal)
    # knives on the baldric: sheath + grip + pommel, angled with the strap
    bm = bmesh.new()
    for k, t in enumerate((0.30, 0.42, 0.54, 0.66)):
        i = int(t * (len(pn) - 1))
        p, n = pn[i]
        a = (pn[min(i + 1, len(pn) - 1)][0] - pn[max(i - 1, 0)][0]).normalized()
        side = n.cross(a).normalized()
        c = p + n * 0.03
        CL.box(bm, c - side * 0.03, (0.05, 0.03, 0.20), (a, n, side), mat=0)       # sheath
        CL.tube(bm, [c + side * 0.08, c + side * 0.17], 0.016, 8, 1)              # grip (wrapped)
        CL.tube(bm, [c + side * 0.17, c + side * 0.19], 0.022, 8, 2)              # pommel
        CL.box(bm, c + side * 0.075, (0.08, 0.02, 0.016), (a, n, side), mat=2)    # guard
    kn = CL.bm_finish("RG_Knives", bm, coll, [M["leather2"], M["leather"], M["iron"]], bevel=0.004)
    CL.cube_uv(kn)
    AL.finish(kn, subd=0)
    CL.rigid(kn, rig, "UpperTorso")
    parts.append(kn)
    # back dagger, horizontal across the lower back
    p, n = G.place_on(jb, math.pi, 3.02, lift=0.04)
    bm = bmesh.new()
    ax = V((1, 0, -0.12)).normalized()
    CL.box(bm, p + ax * -0.10, (0.50, 0.035, 0.075), (ax, V((0, 1, 0)), ax.cross(V((0, 1, 0))).normalized() * -1), mat=0)
    CL.tube(bm, [p + ax * 0.17, p + ax * 0.36], 0.022, 10, 1)
    CL.box(bm, p + ax * 0.165, (0.025, 0.04, 0.18), (ax, V((0, 1, 0)), V((0, 0, 1))), mat=2)
    AL.lathe(bm, p + ax * 0.36, ax, [(0.03, 0), (0.035, 0.02), (0.0, 0.05)], seg=10, mat=2)
    dg = CL.bm_finish("RG_BackDagger", bm, coll, [M["leather2"], M["leather"], M["iron"]], bevel=0.005)
    CL.cube_uv(dg)
    AL.finish(dg, subd=0)
    CL.rigid(dg, rig, "LowerTorso")
    parts.append(dg)
    # thigh pouch on the right leg, two straps
    tb = ctx.bvh({"RightUpperLeg"})
    hip, kn_ = B.mirror_x(J["hip"]), B.mirror_x(J["knee"])
    trous = bpy.data.objects["RG_TrouserRight"]
    tbv = G.obj_bvh(trous)
    bm = bmesh.new()
    for z in (2.55, 2.25):
        c = hip.lerp(kn_, (2.90 - z) / (2.90 - 1.62))
        rows = []
        for j in range(24):
            th = 2 * math.pi * j / 24
            d = G.dir_h(th)
            hit = tbv.ray_cast(V((c.x, c.y, z)) + d * 1.5, -d, 2.0)
            r = (1.5 - hit[3]) if hit[0] is not None else 0.3
            rows.append((V((c.x, c.y, z)) + d * (r + 0.012), d))
        rows.append(rows[0])
        G.ribbon(bm, [(p, n) for p, n in [(q, V((0, 0, 1))) for q, _ in rows]], 0.05, 0.012, 0)
    c = hip.lerp(kn_, 0.45)
    out = V((-1, -0.3, 0)).normalized()
    hit = tbv.ray_cast(c + out * 1.5, -out, 2.0)
    pp = hit[0] if hit[0] is not None else c + out * 0.3
    CL.box(bm, pp + out * 0.06, (0.20, 0.10, 0.26), (V((0, 0, 1)).cross(out).normalized(), out, V((0, 0, 1))), mat=0)
    CL.box(bm, pp + out * 0.115 + V((0, 0, 0.06)), (0.21, 0.015, 0.14), (V((0, 0, 1)).cross(out).normalized(), out, V((0, 0, 1))), mat=0)
    tp = CL.bm_finish("RG_ThighPouch", bm, coll, [M["leather2"]], bevel=0.01)
    CL.cube_uv(tp)
    AL.finish(tp, subd=0)
    CL.rigid(tp, rig, "RightUpperLeg")
    parts.append(tp)

    for ob in parts:
        if ob.type == "MESH" and "rest" not in ob.data.attributes:
            AL.finish(ob, subd=0)
    return coll, parts
