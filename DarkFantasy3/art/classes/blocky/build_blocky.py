# build_blocky.py - Wizard and Rogue outfits for the blocky R15 body, at the souls-pass bar (Dark Fantasy 3).
#
#   blender -b --factory-startup --python-exit-code 1 -P build_blocky.py -- build            -> ClassesBlocky.blend
#   blender -b ClassesBlocky.blend --factory-startup --python-exit-code 1 -P build_blocky.py -- render [quick] [Wizard|Rogue] [view]
#   blender -b ClassesBlocky.blend --factory-startup --python-exit-code 1 -P build_blocky.py -- flat [quick]
#   blender -b ClassesBlocky.blend --factory-startup --python-exit-code 1 -P build_blocky.py -- close [quick]
#   blender -b ClassesBlocky.blend --factory-startup --python-exit-code 1 -P build_blocky.py -- check   (contract + kit art check)
#
# GAME CONTRACT (Rook's baker in art/armor/blocky/ reads exactly this):
#   collections `Wizard`, `Rogue`; meshes `WZ_<Piece>` / `RG_<Piece>`; custom property `part` = the ONE blocky body part
#   the mesh is rigid to; <= 10,000 tris per mesh, no decimation; rest pose, transforms applied (identity); materials are
#   plain Principled node trees (souls_lib scanned PBR). The `Body` collection is the reference body (not exported).
import math, os, random, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blocky_lib as BL  # noqa: E402
from blocky_lib import AL, SL  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["build"]
STAGE = ARGS[0]
BLEND = os.path.join(HERE, "ClassesBlocky.blend")
RENDERS = os.path.join(HERE, "renders")
CLASSES = ("Wizard", "Rogue")


def span(part, inner_in, outer_out):
    """(cx, A) for a shell round an arm/leg box: the inner face of its body-side (arms) / between-the-legs wall sits
    `inner_in` INSIDE that box face, the inner face of its outer-side wall `outer_out` OUTSIDE the other box face"""
    side = 1 if part.c.x > 0 else -1
    xi = part.c.x - side * (part.h.x - inner_in)
    xo = part.c.x + side * (part.h.x + outer_out)
    return (xi + xo) / 2, abs(xo - xi) / 2


def inset(part, t):
    """the body-side / between-the-legs wall of a limb shell of thickness t sits wholly inside the box (outer face
    0.045 under the box face), so the torso's garments, the other leg's garments and the box never share a plane
    with it. That face is hidden against the body / the other leg anyway."""
    return span(part, t + 0.045, -BL.SINK)


def leg_strap(name, part, coll, mats, z, h, off, t=0.025):
    """a strap round a leg whose between-the-legs side runs inside the box (the other leg's strap is right there)"""
    cx, A = span(part, t + 0.03, off)
    return BL.strap_loop(name, part, coll, mats, z, h, off, A=A - off, cx=cx, t=t, nu=48)


def leather_scuff(m, rgb):
    """souls leather scuffs worn edges toward a fixed light tan: on near-black leather every bevel turns into a pale
    frame (crates, not leather). Pull the scuff colour toward the leather's own tone."""
    for nd in m.node_tree.nodes:
        if nd.bl_idname == "ShaderNodeMix" and nd.data_type == "RGBA":
            v = nd.inputs[7].default_value
            if abs(v[0] - 0.20) < 1e-3 and abs(v[1] - 0.16) < 1e-3 and abs(v[2] - 0.12) < 1e-3:
                nd.inputs[7].default_value = (*rgb, 1.0)
    return m


def mirror_pts(pts):
    return [V((-p[0], p[1], p[2])) for p in pts]


# ================================================================================================ WIZARD
def wizard(body):
    coll = AL.collection("Wizard")
    H, UT, LT = body["Head"], body["UpperTorso"], body["LowerTorso"]
    M = dict(
        robe=SL.mat_cloth("WZ_RobeWool", (0.15, 0.16, 0.185), tex="hessian_230", scale=2.0, grime=0.9, scorch=0.35,
                          sat=0.35, seed=1.0, mud=0.55),
        lining=SL.mat_cloth("WZ_Lining", (0.17, 0.06, 0.05), tex="rough_linen", scale=3.0, grime=0.5, scorch=0.0,
                            sat=0.5, seed=2.0, mud=0.0),
        under=SL.mat_cloth("WZ_UnderRobe", (0.24, 0.085, 0.065), tex="rough_linen", scale=2.6, grime=1.0, scorch=0.25,
                           sat=0.45, seed=3.0, mud=0.8),
        mantle=SL.mat_cloth("WZ_MantleWool", (0.26, 0.22, 0.17), tex="hessian_230", scale=1.6, grime=0.5, scorch=0.5,
                            sat=0.4, seed=4.0, mud=0.2),
        leather=SL.mat_leather("WZ_Leather", (0.30, 0.20, 0.12), mud=0.5, seed=5.0),
        dark=SL.mat_leather("WZ_LeatherDark", (0.13, 0.11, 0.09), mud=0.7, seed=6.0),
        iron=SL.mat_plate("WZ_Iron", (0.13, 0.13, 0.14), rust=0.8, mud=0.0, seed=7.0),
        gem=SL.mat_ember("WZ_Gem", (0.30, 0.15, 0.52), 0.45),
        glass=SL.mat_simple("WZ_VialGlass", (0.035, 0.05, 0.045), 0.12),
        page=SL.mat_cloth("WZ_Parchment", (0.40, 0.34, 0.25), tex="rough_linen", scale=4.0, grime=0.6, scorch=0.7,
                          sat=0.3, seed=8.0, mud=0.0, stains=1.4),
    )
    out = []

    # ---- hood: deep cowl, rolled rim, a stiff felted peak swept back (keeps its point; no witch hat - 7b)
    out.append(BL.hood("WZ_Hood", H, coll, [M["robe"], M["lining"]], z_rim=4.39, half_rim=0.84, half_mid=0.72,
                       front_open=0.115, brow=0.90, peak=(0.0, 0.52, 0.24), t=0.055, seed=11, folds_amp=0.045,
                       rim_roll=0.05, droop=0.08, fwd=0.07))

    # ---- robe body (UpperTorso): wool shell with a shoulder roll and neck hole, blouses over the belt
    ff = BL.fold_field(21, folds=7.0, amp=0.012)
    torso = BL.shell("WZ_RobeTorso", UT, coll, [M["robe"], M["lining"]], z0=2.42, z1=UT.hi.z - BL.SINK - 0.07,
                     A=UT.h.x - 0.035, B=UT.h.y - BL.SINK, r=0.03, t=0.06, nu=64, nv=16,
                     grow=lambda s, v: ff(s, v) + 0.022 * max(0.0, 1 - v * 4) ** 2,
                     cap=dict(rs=0.07, hole=(0.36, 0.30)), lining=True)
    # crossover facing (oxblood) from the right shoulder down to the left hip: the robe's wrap edge
    yf = -(UT.h.y - BL.SINK + 0.06) + 0.006
    lap = BL.bm_piece("WZ_RobeFacing", coll, [M["lining"]], lambda bm: BL.strap_path(
        bm, [(-0.30, -0.30, 4.31), (-0.36, yf - 0.002, 4.12), (-0.18, yf - 0.006, 3.70), (0.10, yf - 0.008, 3.20),
             (0.38, yf - 0.006, 2.75), (0.50, yf, 2.48)],
        [(0, -0.5, 0.86), (0, -1, 0.15), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0)], 0.22, 0.045, 0), "UpperTorso",
        bevel=0.012)
    out.append(BL.join([torso, lap], "WZ_RobeTorso"))

    # ---- mantle (UpperTorso): one heavy wool layer resting on the shoulders, pointed front and back, a dagged hem
    #      (rounded tabs, gothic) that stays short over the arms, and a high stand collar the hood sits outside of
    rnd = random.Random(44)
    tabs = [rnd.uniform(0.75, 1.0) for _ in range(40)]
    def mantle_hem(s):
        k = int(s * 22) % 22
        dag = 0.075 * tabs[k] * (1 - abs(math.sin(math.pi * s * 22)) ** 0.6)
        return 3.98 - 0.50 * abs(math.cos(2 * math.pi * s)) ** 2.2 - dag
    g1 = BL.fold_field(41, folds=8.0, amp=0.03)
    out.append(BL.yoke_cape("WZ_Mantle", "UpperTorso", coll, [M["mantle"], M["lining"]], A=2.075, B=0.71,
                            z_top=4.262, rs=0.09, hem_z=mantle_hem, neck=(0.645, 0.605), nu=66, nv=8,
                            s0=0.012, s1=0.988, closed=False, r=0.18, grow=g1, flare=lambda s: 0.04,
                            tear=BL.tear_profile(66, 42, tears=4, depth=0.12, threads=0.0), t=0.05,
                            collar=dict(h=0.22, flare=0.05)))

    # ---- clasp: forged iron brooch at the collar front with one dim stone (the only magic on him)
    def clasp(bm):
        c = V((0, -0.68, 4.43))
        AL.lathe(bm, c, V((0, -1, 0)), [(0.0, -0.02), (0.11, -0.02), (0.12, 0.0), (0.105, 0.03), (0.07, 0.04),
                                        (0.0, 0.04)], seg=16, mat=0)
        AL.gem(bm, c + V((0, -0.035, 0)), V((0, -1, 0)), 0.065, 0.085, 0.035, mat=1, sides=8)
        for sx in (-1, 1):  # hook plates riveted to each side of the collar
            BL.plate(bm, (sx * 0.20, -0.668, 4.43), (0.07, 0, 0), (0, 0.012, 0), (0, 0, 0.045), 0)
            BL.stud(bm, (sx * 0.24, -0.683, 4.43), (0, -1, 0), r=0.016, h=0.012, mat=0)
    out.append(BL.bm_piece("WZ_Clasp", coll, [M["iron"], M["gem"]], clasp, "UpperTorso", bevel=0.006))

    # ---- skirts: outer robe per upper leg (wrap front: the left half laps over the right), under-robe per lower leg
    for side, pn, ln_, sfx in ((1, "LeftUpperLeg", "LeftLowerLeg", "L"), (-1, "RightUpperLeg", "RightLowerLeg", "R")):
        UL, LL = body[pn], body[ln_]
        # under-robe: oxblood linen hugging each leg, the two halves meeting at the centre front and back
        xu = side * (abs(UL.c.x) + UL.h.x - BL.SINK)
        secu = BL.u_section(side, 0.016 * side, 0.016 * side, xu, 0.0, UL.h.y - BL.SINK, 0.03, 44)
        ffu1 = BL.fold_field(65 + side, folds=4.0, amp=0.01)
        out.append(BL.shell(f"WZ_UnderRobeUpper_{sfx}", UL, coll, [M["under"], M["lining"]], z0=1.02, z1=2.36, nv=10,
                            t=0.055, section=secu, closed=False, grow=lambda s, v, f=ffu1: f(s, v), lining=True))
        xo2 = side * (abs(LL.c.x) + LL.h.x - BL.SINK)
        sec2 = BL.u_section(side, 0.016 * side, 0.016 * side, xo2, 0.0, LL.h.y - BL.SINK, 0.03, 48)
        ffu = BL.fold_field(71 + side, folds=4.0, amp=0.025)
        out.append(BL.shell(f"WZ_UnderRobe_{sfx}", LL, coll, [M["under"], M["lining"]], z0=0.70, z1=1.45, nv=10,
                            t=0.04, section=sec2, closed=False, grow=lambda s, v, f=ffu: 0.06 * (1 - v) ** 1.4 + f(s, v),
                            lining=True, tear=BL.tear_profile(48, 81 + side, tears=4, depth=0.22)))
        # outer robe: heavy slate wool, open at the front (the under-robe shows), flaring to a torn hem at the ankle
        off = 0.055  # rides outside the under-robe; the belt grips its top
        xo = side * (abs(UL.c.x) + UL.h.x + off)
        sec = BL.u_section(side, 0.11 * side, 0.02 * side, xo, 0.0, UL.h.y + off, 0.06, 60)
        ffs = BL.fold_field(51 + side, folds=4.5, amp=0.05)
        def grow_outer(s, v, ffs=ffs, side=side):
            front_end = s if side > 0 else 1 - s  # 0 at the opening edge
            fade = min(1.0, front_end / 0.10)
            return 0.24 * (1 - v) ** 1.6 + ffs(s, v) * fade + 0.05 * (1 - v) ** 2 * (1 - fade)
        def spread(s, v, p, side=side):
            front_end = s if side > 0 else 1 - s
            k = max(0.0, 1 - front_end / 0.16) ** 1.5 * (1 - v) ** 1.3
            return V((p.x + side * 0.16 * k, p.y, p.z))
        out.append(BL.shell(f"WZ_RobeSkirt_{sfx}", UL, coll, [M["robe"], M["lining"]], z0=0.62, z1=2.36, nv=22,
                            t=0.055, section=sec, closed=False, grow=grow_outer, lining=True, warp=spread,
                            tear=BL.tear_profile(60, 61 + side, tears=4, depth=0.14)))

        # ---- boots: leather shaft with a turned-down cuff and a buckled strap (LowerLeg); boot + sole (Foot)
        F = body[("Left" if side > 0 else "Right") + "Foot"]
        cxl, Al = inset(LL, 0.04)
        shaft = BL.shell(f"WZ_BootShaft_{sfx}", LL, coll, [M["dark"]], z0=F.hi.z + SHAFT_Z0, z1=0.80, nv=6, nu=48, t=0.04, cx=cxl, A=Al,
                         grow=lambda s, v: 0.006 * math.sin(14 * s) ** 2)
        strap = leg_strap(f"WZ_BootStrap_{sfx}", LL, coll, [M["leather"]], 0.66, 0.07, 0.03, t=0.025)
        def bootbuckle(bm, LL=LL, side=side):
            x = LL.c.x + side * (LL.h.x + 0.06)
            BL.buckle_on(bm, (x, 0.05, 0.66), (side, 0, 0), (0, 0, 1), 0.10, 0.11, 0, bar=0.016, depth=0.02)
        bb = BL.bm_piece(f"WZ_BootBuckle_{sfx}", coll, [M["iron"]], bootbuckle, LL.name, bevel=0.004)
        out.append(BL.join([shaft, strap, bb], f"WZ_BootShaft_{sfx}"))
        out.append(boot(f"WZ_Boot_{sfx}", F, coll, M["dark"], M["leather"], seed=91 + side, toe=0.06))

    # ---- arms: upper sleeve (UpperArm), bell sleeve hanging low at the back (LowerArm), glove (Hand)
    for side, sfx in ((1, "L"), (-1, "R")):
        UA = body[("Left" if side > 0 else "Right") + "UpperArm"]
        LA = body[("Left" if side > 0 else "Right") + "LowerArm"]
        HA = body[("Left" if side > 0 else "Right") + "Hand"]
        fsl = BL.fold_field(101 + side, folds=5.0, amp=0.012)
        cxa, Aa = inset(UA, 0.05)
        out.append(BL.shell(f"WZ_Sleeve_{sfx}", UA, coll, [M["robe"], M["lining"]], z0=2.92, cx=cxa, A=Aa,
                            z1=UA.hi.z - BL.SINK - 0.045, t=0.05, nu=56, nv=12, lining=True,
                            grow=lambda s, v, f=fsl: f(s, v) + 0.085 * max(0.0, 1 - v * 2.5) ** 1.5,
                            cap=dict(rs=0.045, hole=None)))
        inner_s = 0.75 if side > 0 else 0.25  # the face of the arm that hangs against the body
        fb = BL.fold_field(111 + side, folds=4.0, amp=0.065)
        def grow_bell(s, v, side=side, inner_s=inner_s, fb=fb):
            toward_body = max(0.0, math.cos(2 * math.pi * (s - inner_s))) ** 2
            return (0.26 * (1 - v) ** 2 + fb(s, v)) * (1 - toward_body) ** 1.5
        def bell_hem(s, v, z):
            back = max(0.0, math.cos(2 * math.pi * (s - 0.5)))
            return z - 0.24 * back ** 1.5 * (1 - v)
        cxb, Ab = inset(LA, 0.05)
        out.append(BL.shell(f"WZ_BellSleeve_{sfx}", LA, coll, [M["robe"], M["lining"]], z0=2.42, z1=3.30, t=0.05,
                            cx=cxb, A=Ab,
                            nu=60, nv=14, lining=True, grow=grow_bell, z_of=bell_hem,
                            tear=BL.tear_profile(60, 121 + side, tears=4, depth=0.20)))
        out.append(glove(f"WZ_Glove_{sfx}", HA, coll, M["leather"], M["iron"], side, studs=False))
        st = BL.strap_loop(f"WZ_ArmStrap_{sfx}", LA, coll, [M["leather"]], 3.16, 0.075, 0.03, t=0.03, nu=48)
        def armbuckle(bm, LA=LA, side=side):
            BL.buckle_on(bm, (LA.c.x, LA.c.y - LA.h.y - 0.064, 3.16), (0, -1, 0), (0, 0, 1), 0.09, 0.10, 0,
                         bar=0.014, depth=0.018)
        ab = BL.bm_piece(f"WZ_ArmBuckle_{sfx}", coll, [M["iron"]], armbuckle, LA.name, bevel=0.004)
        bell = next(o for o in out if o.name == f"WZ_BellSleeve_{sfx}")
        out.remove(bell)
        out.append(BL.join([bell, st, ab], f"WZ_BellSleeve_{sfx}"))

    # ---- belt (LowerTorso): broad leather belt over the robe, iron buckle, a knotted cord slung below it
    BOFF, BT = 0.06, 0.08
    belt = BL.strap_loop("WZ_BeltBand", LT, coll, [M["leather"]], 2.44, 0.24, BOFF, t=BT, nu=64)
    def belt_hw(bm):
        yb = -(LT.h.y + BOFF + BT)
        BL.buckle_on(bm, (0.30, yb + 0.004, 2.44), (0, -1, 0), (0, 0, 1), 0.20, 0.25, 0, bar=0.026, depth=0.03)
        BL.strap_path(bm, [(0.40, yb + 0.012, 2.44), (0.52, yb - 0.02, 2.43), (0.58, yb - 0.03, 2.30),
                           (0.60, yb - 0.03, 2.22)], [(0, -1, 0)] * 4, 0.16, 0.035, 1)  # belt tail through a keeper
        BL.plate(bm, (0.585, yb - 0.02, 2.38), (0.11, 0, 0), (0, 0.014, 0), (0, 0, 0.028), 1)
        for x in (-0.55, -0.20, 0.62, 0.85):
            BL.stud(bm, (x, yb - 0.002, 2.44), (0, -1, 0), r=0.024, h=0.014, mat=0)
    hw = BL.bm_piece("WZ_BeltHardware", coll, [M["iron"], M["leather"]], belt_hw, "LowerTorso", bevel=0.005)
    def cord(bm):
        xy, nn, S = BL.rrect(LT.h.x + 0.16, LT.h.y + 0.17, 0.2, 72)
        path = [V((xy[j, 0], xy[j, 1], 2.27 - 0.07 * max(0.0, math.cos(2 * math.pi * S[j])) ** 2)) for j in range(72)]
        SL.rope(bm, path, r=0.022, twist=55.0, mat=0, closed=True)
        for k, (x, L) in enumerate(((-0.42, 0.36), (-0.32, 0.27))):  # knotted tails
            y = -(LT.h.y + 0.19)
            pts = [V((x, y, 2.20)), V((x - 0.02, y - 0.01, 2.20 - L * 0.5)), V((x - 0.03, y - 0.015, 2.20 - L))]
            SL.rope(bm, pts, r=0.02, twist=30.0, mat=0, closed=False)
            AL.lathe(bm, pts[-1] + V((0, 0, 0.035)), V((0, 0, -1)), [(0.035, 0), (0.05, 0.03), (0.03, 0.08),
                                                                      (0.0, 0.09)], seg=8, mat=0)
        AL.lathe(bm, V((-0.37, -(LT.h.y + 0.195), 2.21)), V((0, -1, 0)), [(0.06, -0.04), (0.07, 0.0), (0.05, 0.04),
                                                                          (0.0, 0.05)], seg=10, mat=0)  # the knot
    rope = BL.bm_piece("WZ_Cord", coll, [M["mantle"]], cord, "LowerTorso")
    out.append(BL.join([belt, hw, rope], "WZ_Belt"))

    # ---- belt kit (LowerTorso): grimoire on a chain (front left), two pouches, vials, a scroll case at the back
    yb = -(LT.h.y + BOFF + BT)
    def kit(bm):
        # grimoire: leather boards, page block, iron corners, a strap clasp, hanging from three chain links
        c = V((0.66, yb - 0.075, 1.98))
        w, h, d = 0.15, 0.20, 0.055
        BL.plate(bm, c, (w, 0, 0), (0, d, 0), (0, 0, h), 1)  # boards + spine
        BL.plate(bm, c + V((0.012, 0, 0)), (w - 0.004, 0, 0), (0, d - 0.016, 0), (0, 0, h - 0.012), 2)  # page block
        for sx in (-1, 1):
            for sz in (-1, 1):
                BL.plate(bm, c + V((sx * (w - 0.025), -d + 0.002, sz * (h - 0.025))), (0.032, 0, 0), (0, 0.008, 0),
                         (0, 0, 0.032), 0)
        BL.strap_path(bm, [c + V((w - 0.06, -d + 0.008, 0.03)), c + V((w + 0.008, -d + 0.02, 0.03)),
                           c + V((w + 0.008, d - 0.02, 0.03)), c + V((w - 0.06, d - 0.008, 0.03))],
                      [(0, -1, 0), (1, 0, 0), (1, 0, 0), (0, 1, 0)], 0.05, 0.012, 1)
        AL.gem(bm, c + V((0, -d + 0.004, 0.02)), V((0, -1, 0)), 0.03, 0.04, 0.012, mat=0, sides=6)  # iron boss
        top = c + V((0, 0, h - 0.02))
        for k in range(4):  # chain links climbing back to the belt (each link threads the next)
            q = k / 3
            ctr = V((c.x, c.y + (yb + 0.012 - c.y) * q, top.z + 0.05 + k * 0.07))
            q_ = [ctr + (V((0.024, 0, 0)) if k % 2 else V((0, 0.024, 0))) * math.cos(a) + V((0, 0, 0.046)) * math.sin(a)
                  for a in np.linspace(0, 2 * math.pi, 11)]
            SL.tube(bm, q_, 0.009, seg=6, mat=0, cap=False)
        # pouches: right front and right back
        SL.pouch(bm, V((-0.52, yb + 0.04, 2.50)), V((0, -1, 0)), V((0, 0, 1)), 0.26, 0.30, 0.13, mat=1, flap_mat=1)
        SL.pouch(bm, V((0.30, LT.h.y + BOFF + BT - 0.04, 2.47)), V((0, 1, 0)), V((0, 0, 1)), 0.30, 0.28, 0.12, mat=1,
                 flap_mat=1)
        # vials in leather loops beside the buckle
        for k, x in enumerate((-0.10, 0.06)):
            base = V((x, yb - 0.06, 2.24))
            BL.cyl(bm, base, base + V((0, 0, 0.20)), 0.038, seg=10, mat=3)
            BL.cyl(bm, base + V((0, 0, 0.185)), base + V((0, 0, 0.25)), 0.024, seg=8, mat=1)  # stopper
            BL.cyl(bm, base + V((0, 0, 0.11)), base + V((0, 0, 0.16)), 0.046, seg=10, mat=1)  # loop
            BL.plate(bm, base + V((0, 0.05, 0.135)), (0.02, 0, 0), (0, 0.03, 0), (0, 0, 0.08), 1)
        # scroll case across the back, iron end caps
        a, b = V((-0.62, LT.h.y + 0.21, 2.28)), V((0.10, LT.h.y + 0.21, 2.28))
        BL.cyl(bm, a, b, 0.065, seg=14, mat=1)
        for p in (a, b):
            BL.cyl(bm, p - (b - a).normalized() * 0.02, p + (b - a).normalized() * 0.03, 0.072, seg=14, mat=0)
        for x in (-0.45, -0.05):
            BL.plate(bm, (x, LT.h.y + 0.16, 2.35), (0.03, 0, 0), (0, 0.04, 0), (0, 0, 0.10), 1)
    out.append(BL.bm_piece("WZ_BeltKit", coll, [M["iron"], M["dark"], M["page"], M["glass"]], kit, "LowerTorso",
                           bevel=0.005))
    # ---- staff slung across the back (UpperTorso): blackthorn shaft, leather grip wrap, iron ferrule and an empty
    #      forged crook at the top, held by two straps buckled over the mantle
    def staff(bm):
        a, b = V((-0.78, 0.93, 2.02)), V((0.78, 0.93, 5.30))
        d = (b - a).normalized()
        rnd = random.Random(7)
        pts, rad = [], []
        for k in range(15):
            q = k / 14
            wob = V((rnd.uniform(-1, 1), 0, rnd.uniform(-1, 1))) * 0.012
            pts.append(a + (b - a) * q + wob)
            rad.append(0.048 - 0.010 * q + (0.008 if k in (4, 9, 12) else 0.0))  # knots
        SL.tube(bm, pts, rad, seg=10, mat=0, cap=True)
        BL.cyl(bm, a - d * 0.10, a + d * 0.06, 0.05, seg=10, mat=1, r2=0.056)  # ferrule
        g0 = a + d * 1.55
        BL.cyl(bm, g0, g0 + d * 0.46, 0.054, seg=12, mat=2)  # leather grip wrap
        # crook: a forged iron hook curling over, with a collar band
        BL.cyl(bm, b - d * 0.05, b + d * 0.08, 0.05, seg=10, mat=1)
        side = V((1, 0, -1)).normalized()
        hook = [b - d * 0.03, b + d * 0.01, b + d * 0.04]  # starts inside the collar band
        for k in range(1, 12):
            ang = math.pi * 1.25 * k / 11
            hook.append(b + d * 0.04 + d * (0.17 * math.sin(ang)) + side * (0.17 * (1 - math.cos(ang))))
        SL.tube(bm, hook, [0.034, 0.034] + [0.034 - 0.018 * (k / 11) for k in range(12)], seg=8, mat=1, cap=True)
    stf = BL.bm_piece("WZ_StaffShaft", coll, [M["dark"], M["iron"], M["leather"]], staff, "UpperTorso", bevel=0.0)
    back_y = 0.71 + 0.05 + 0.03  # mantle back wall outer, folds included
    def straps(bm):
        for z in (3.78, 4.12):
            x = -0.78 + 1.56 * (z - 2.02) / 3.28  # on the shaft's line
            BL.strap_path(bm, [(x - 0.11, back_y - 0.05, z + 0.16), (x - 0.05, 0.955, z + 0.07), (x + 0.05, 0.955, z - 0.07),
                               (x + 0.11, back_y - 0.05, z - 0.16)],
                          [(0, 1, 0), (0, 1, 0.3), (0, 1, -0.3), (0, 1, 0)], 0.07, 0.022, 0)
            BL.buckle_on(bm, (x + 0.09, back_y - 0.01, z - 0.13), (0, 1, 0), (0, 0, 1), 0.07, 0.07, 1, bar=0.012,
                         depth=0.016)
    sp = BL.bm_piece("WZ_StaffStraps", coll, [M["leather"], M["iron"]], straps, "UpperTorso", bevel=0.004)
    out.append(BL.join([stf, sp], "WZ_Staff"))
    return out


# ================================================================================================ shared pieces
BOOT_TOP = 0.07  # the boot upper rises this far above the foot box and flares into a lip...
SHAFT_Z0 = 0.035  # ...that the shaft (LowerLeg) starts inside, clear of the lip wall: no shared plane, no gap


def boot(name, F, coll, leather, sole_mat, seed=0, toe=0.05, sole_th=0.08, heel=0.04, lip=0.085):
    """a leather boot around the foot box: rounded toe that rises a little, a flared top lip (not on the inner side,
    where the other boot is), a thick bevelled sole and heel"""
    side = 1 if F.c.x > 0 else -1
    inner_s = 0.75 if side > 0 else 0.25
    ff = BL.fold_field(seed, folds=6.0, amp=0.008)
    z0, z1 = F.lo.z + 0.03, F.hi.z + BOOT_TOP
    v0, v1 = (F.hi.z - z0) / (z1 - z0), (F.hi.z + SHAFT_Z0 - z0) / (z1 - z0)
    def grow(s, v):
        front = max(0.0, math.cos(2 * math.pi * s)) ** 3
        toward = max(0.0, math.cos(2 * math.pi * (s - inner_s)))
        w = min(1.0, max(0.0, (0.8 - toward) / 0.5))
        q = min(1.0, max(0.0, (v - v0) / (v1 - v0)))
        return ff(s, v) + toe * front * (1 - v) ** 0.5 + lip * w * q * q * (3 - 2 * q)
    upper = BL.shell(name + "Upper", F, coll, [leather], z0=z0, z1=z1, nu=52, nv=6, t=0.045,
                     grow=grow, bottom_cap=False)
    def sole(bm):
        c = V((F.c.x, F.c.y - 0.03, F.lo.z + 0.035 - sole_th / 2))  # the upper starts inside it
        SL.box(bm, c, V((F.h.x + 0.05, 0, 0)), V((0, F.h.y + 0.08, 0)), V((0, 0, sole_th / 2)), 0)
        SL.box(bm, V((F.c.x, F.c.y + F.h.y - 0.17, c.z - sole_th / 2 - heel / 2 + 0.018)), V((F.h.x + 0.03, 0, 0)),
               V((0, 0.17, 0)), V((0, 0, heel / 2)), 0)
        # welt stitching ridge and a toe cap
        SL.box(bm, V((F.c.x, F.c.y - F.h.y - 0.02, F.lo.z + 0.06)), V((F.h.x - 0.06, 0, 0)), V((0, 0.035, 0)),
               V((0, 0, 0.05)), 0)
    so = BL.bm_piece(name + "Sole", coll, [sole_mat], sole, F.name, bevel=0.018)
    return BL.join([upper, so], name)


def glove(name, HA, coll, leather, iron, side, studs=True):
    """a leather glove over the hand box: closed fingertips, a short cuff, a buckled wrist strap, knuckle ridge"""
    ff = BL.fold_field(131 + side, folds=7.0, amp=0.006)
    gl = BL.shell(name + "Shell", HA, coll, [leather], z0=HA.lo.z + BL.SINK, z1=HA.hi.z + 0.04, nu=48, nv=5, t=0.045,
                  grow=lambda s, v: ff(s, v) + 0.012 * v, bottom_cap=True)
    def hw(bm):
        y = HA.c.y - HA.h.y - 0.035 - 0.012
        BL.plate(bm, (HA.c.x, y, HA.lo.z + 0.085), (HA.h.x - 0.10, 0, 0), (0, 0.018, 0), (0, 0, 0.035), 1)  # knuckles
        if studs:
            for k in range(4):
                x = HA.c.x + (k - 1.5) * 0.19
                BL.stud(bm, (x, y - 0.018, HA.lo.z + 0.085), (0, -1, 0), r=0.026, h=0.018, mat=0)
    k = BL.bm_piece(name + "Knuckle", coll, [iron, leather], hw, HA.name, bevel=0.008)
    return BL.join([gl, k], name)


# ================================================================================================ ROGUE
def rogue(body):
    coll = AL.collection("Rogue")
    H, UT, LT = body["Head"], body["UpperTorso"], body["LowerTorso"]
    M = dict(
        jerkin=leather_scuff(SL.mat_leather("RG_Leather", (0.15, 0.13, 0.11), mud=0.1, seed=21.0), (0.11, 0.095, 0.08)),
        strap=leather_scuff(SL.mat_leather("RG_LeatherStrap", (0.30, 0.21, 0.14), mud=0.15, seed=22.0),
                            (0.21, 0.15, 0.10)),
        ox=leather_scuff(SL.mat_leather("RG_LeatherOx", (0.20, 0.11, 0.085), mud=0.15, seed=23.0), (0.15, 0.09, 0.07)),
        cloak=SL.mat_cloth("RG_Cloak", (0.10, 0.115, 0.10), tex="rough_linen", scale=2.2, grime=0.7, scorch=0.45,
                           sat=0.35, seed=24.0, mud=0.6, stains=0.45),
        lining=SL.mat_cloth("RG_Lining", (0.08, 0.075, 0.07), tex="rough_linen", scale=3.0, grime=0.4, scorch=0.0,
                            sat=0.3, seed=25.0, mud=0.0),
        trouser=SL.mat_cloth("RG_Trouser", (0.13, 0.12, 0.11), tex="hessian_230", scale=2.6, grime=0.8, scorch=0.2,
                             sat=0.3, seed=26.0, mud=0.9),
        scarf=SL.mat_cloth("RG_Scarf", (0.26, 0.22, 0.17), tex="rough_linen", scale=3.2, grime=0.4, scorch=0.3,
                           sat=0.3, seed=27.0, mud=0.0),
        iron=SL.mat_plate("RG_Iron", (0.14, 0.14, 0.15), rust=0.7, mud=0.0, seed=28.0),
        steel=SL.mat_plate("RG_Steel", (0.40, 0.40, 0.42), rust=0.25, mud=0.0, rough=(0.22, 0.45), seed=29.0),
        glass=SL.mat_simple("RG_VialGlass", (0.04, 0.05, 0.04), 0.12),
    )
    out = []

    # ---- head: close hood with a soft short peak (Head), face wrap over the mouth and nose (Head)
    out.append(BL.hood("RG_Hood", H, coll, [M["cloak"], M["lining"]], z_rim=4.385, half_rim=0.80, half_mid=0.70,
                       front_open=0.11, brow=0.92, peak=(0.0, 0.36, 0.10), t=0.045, seed=201, folds_amp=0.04,
                       rim_roll=0.045, droop=0.05, fwd=0.05))
    fm = BL.fold_field(211, folds=6.0, amp=0.014)
    out.append(BL.shell("RG_Mask", H, coll, [M["scarf"], M["lining"]], z0=H.lo.z + 0.02, z1=4.67, nu=56, nv=8, t=0.04,
                        grow=lambda s, v: fm(s, 1 - v) + 0.01 * math.sin(math.pi * v), lining=True, hem_len=2.0))

    # ---- jerkin (UpperTorso): stiff dark leather, a buttoned placket, a chest welt, rows of iron studs
    fj = BL.fold_field(221, folds=6.0, amp=0.006)
    jerk = BL.shell("RG_JerkinBody", UT, coll, [M["jerkin"]], z0=2.44, z1=UT.hi.z - BL.SINK - 0.07,  # hem cinched under the belt
                    A=UT.h.x - 0.025, B=UT.h.y - BL.SINK, r=0.03, t=0.05, nu=48, nv=9,
                    grow=lambda s, v: fj(s, v) * 0.5 - 0.15 * max(0.0, 1 - v * 9), cap=dict(rs=0.07, hole=(0.36, 0.30)))
    yj = -(UT.h.y - BL.SINK + 0.05) + 0.005
    def jerkin_detail(bm):
        BL.strap_path(bm, [(-0.14, yj, 4.24), (-0.14, yj, 3.78), (-0.14, yj, 3.32)], [(0, -1, 0)] * 3, 0.17, 0.03, 0)
        for z in (4.08, 3.84, 3.60, 3.40):  # the placket stops where the bandolier crosses it
            BL.stud(bm, (-0.14, yj - 0.026, z), (0, -1, 0), r=0.026, h=0.018, mat=1)
        for sx in (-1, 1):  # chest welts (front panels sewn on); on the left they stop short of the bandolier
            x_in = 0.24 if sx < 0 else 0.64
            BL.strap_path(bm, [(sx * 0.80, yj + 0.01, 3.72), (sx * (0.80 + x_in) / 2, yj + 0.01, 3.74),
                               (sx * x_in, yj + 0.01, 3.72)], [(0, -1, 0)] * 3, 0.05, 0.018, 0)
            for k in range(4):
                if sx < 0 or k >= 2:
                    BL.stud(bm, (sx * (0.36 + k * 0.13), yj + 0.004, 3.60), (0, -1, 0), r=0.02, h=0.014, mat=1)
    jd = BL.bm_piece("RG_JerkinDetail", coll, [M["jerkin"], M["iron"]], jerkin_detail, "UpperTorso", bevel=0.008)
    out.append(BL.join([jerk, jd], "RG_Jerkin"))

    # ---- bandolier (UpperTorso): over the left shoulder, down to the right hip, four throwing knives in sheaths
    def harness(bm):
        yh = -(UT.h.y - BL.SINK + 0.05) + 0.025  # back face mid-wall in the jerkin, front 0.031 proud: on no face
        pts = [(0.86, 0.36, 4.252), (0.86, 0.0, 4.258), (0.86, -0.36, 4.245), (0.80, yh, 4.05), (0.45, yh, 3.68),
               (0.0, yh, 3.20), (-0.45, yh, 2.80), (-0.64, yh, 2.68)]
        nrm = [(0, 0.2, 1), (0, 0, 1), (0, -0.3, 1), (0, -1, 0.3), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0)]
        BL.strap_path(bm, pts, nrm, 0.15, 0.056, 0)
        BL.buckle_on(bm, (0.62, yh - 0.044, 3.87), (0, -1, 0), (0.56, 0, 0.83), 0.17, 0.20, 1, bar=0.022, depth=0.026)
        for k in range(4):  # sheaths along the strap, knives point down, handles up
            x = 0.30 - k * 0.15
            z = 3.68 + (x - 0.45) * (3.68 - 3.20) / 0.45
            c = V((x, yh - 0.06, z - 0.03))
            BL.plate(bm, c, (0.032, 0, 0), (0, 0.026, 0), (0, 0, 0.12), 2)  # sheath, its back sunk in the strap
            BL.cyl(bm, c + V((0, 0, 0.11)), c + V((0, 0, 0.15)), 0.036, seg=8, mat=1)  # guard
            BL.cyl(bm, c + V((0, 0, 0.14)), c + V((0, 0, 0.27)), 0.020, seg=8, mat=3)  # grip
            BL.cyl(bm, c + V((0, 0, 0.26)), c + V((0, 0, 0.29)), 0.028, seg=8, mat=1)  # pommel
    out.append(BL.bm_piece("RG_Harness", coll, [M["strap"], M["iron"], M["ox"], M["jerkin"]], harness, "UpperTorso",
                           bevel=0.006))

    # ---- cape (UpperTorso): hangs from the back of the shoulders to mid-thigh, torn; scarf wound round the neck
    fc = BL.fold_field(231, folds=5.0, amp=0.08)
    out.append(BL.yoke_cape("RG_Cape", "UpperTorso", coll, [M["cloak"], M["lining"]], A=1.04, B=0.64, z_top=4.255,
                            rs=0.08, hem_z=lambda s: 1.55 + 0.38 * abs(math.sin(math.pi * (s - 0.5))) ** 1.5,
                            neck=(0.52, 0.40), nu=60, nv=18, s0=0.33, s1=0.67, closed=False, r=0.10, grow=fc,
                            flare=lambda s: 0.12, tear=BL.tear_profile(60, 232, tears=5, depth=0.20), t=0.04))
    roll = BL.neck_roll("RG_ScarfRoll", "UpperTorso", coll, [M["scarf"]], 4.30, 0.665, 0.635, 0.22, 0.068, 0.058, nu=56,
                        nk=10, seed=241, amp=0.018)
    tail = BL.strip("RG_ScarfTail", "UpperTorso", coll, [M["scarf"], M["lining"]],
                    [(-0.36, -0.70, 4.30), (-0.40, -0.61, 4.16), (-0.44, -0.545, 3.98), (-0.46, -0.540, 3.80)],
                    [(0, -1, 0.3), (0, -1, 0.1), (0, -1, 0), (0, -1, 0)], 0.22, nw=8, t=0.03,
                    tear=BL.tear_profile(8, 242, tears=2, depth=0.4, threads=0.0) * 0.0 + np.array(
                        [0.0, 0.03, 0.0, 0.05, 0.02, 0.0, 0.04, 0.0]), seed=243, lining=True)
    out.append(BL.join([roll, tail], "RG_Scarf"))
    def capeclasp(bm):
        for sx in (-1, 1):
            c = V((sx * 0.66, 0.60, 4.27))
            AL.lathe(bm, c, V((0, 0.6, 0.8)), [(0.0, -0.01), (0.075, -0.01), (0.08, 0.01), (0.05, 0.03), (0.0, 0.035)],
                     seg=12, mat=0)
    out.append(BL.bm_piece("RG_CapeClasps", coll, [M["iron"]], capeclasp, "UpperTorso", bevel=0.004))

    # ---- belt (LowerTorso): leather belt over the jerkin and tassets, buckle; gear: pouches, a dagger, a vial
    BOFF, BT = -0.025, 0.06  # seated 0.025 into the LowerTorso box; the jerkin hem is cinched in clear of it
    belt = BL.strap_loop("RG_BeltBand", LT, coll, [M["strap"]], 2.42, 0.16, BOFF, t=BT, nu=64)
    yb = -(LT.h.y + BOFF + BT)
    def belt_hw(bm):
        BL.buckle_on(bm, (0.10, yb + 0.004, 2.42), (0, -1, 0), (0, 0, 1), 0.15, 0.18, 0, bar=0.022, depth=0.026)
        BL.strap_path(bm, [(0.20, yb + 0.012, 2.42), (0.30, yb - 0.016, 2.41), (0.34, yb - 0.025, 2.28)],
                      [(0, -1, 0)] * 3, 0.12, 0.028, 1)
        for x in (-0.6, -0.3, 0.55, 0.8):
            BL.stud(bm, (x, yb - 0.002, 2.42), (0, -1, 0), r=0.02, h=0.012, mat=0)
    hw = BL.bm_piece("RG_BeltHW", coll, [M["iron"], M["strap"]], belt_hw, "LowerTorso", bevel=0.004)
    out.append(BL.join([belt, hw], "RG_Belt"))
    def gear(bm):
        SL.pouch(bm, V((-0.50, yb + 0.03, 2.46)), V((0, -1, 0)), V((0, 0, 1)), 0.24, 0.24, 0.11, mat=0, flap_mat=0)
        SL.pouch(bm, V((-0.62, LT.h.y + BOFF + BT - 0.03, 2.46)), V((0, 1, 0)), V((0, 0, 1)), 0.22, 0.22, 0.10,
                 mat=0, flap_mat=0)
        # dagger at the left hip, hilt up: scabbard with a chape, crossguard, wrapped grip, pommel, frog on the belt
        top = V((0.72, yb - 0.045, 2.43))
        BL.plate(bm, top + V((0, 0, -0.29)), (0.045, 0, 0), (0, 0.022, 0), (0, 0, 0.29), 2)  # scabbard
        BL.plate(bm, top + V((0, 0, -0.56)), (0.05, 0, 0), (0, 0.026, 0), (0, 0, 0.035), 1)  # chape
        BL.plate(bm, top + V((0, 0, -0.02)), (0.052, 0, 0), (0, 0.027, 0), (0, 0, 0.03), 1)  # locket
        BL.plate(bm, top + V((0, 0, 0.02)), (0.11, 0, 0), (0, 0.018, 0), (0, 0, 0.016), 1)  # crossguard
        BL.cyl(bm, top + V((0, 0, 0.025)), top + V((0, 0, 0.19)), 0.022, seg=8, mat=0)  # grip
        BL.cyl(bm, top + V((0, 0, 0.18)), top + V((0, 0, 0.22)), 0.032, seg=8, mat=1)  # pommel
        BL.plate(bm, top + V((0, 0.035, -0.01)), (0.05, 0, 0), (0, 0.035, 0), (0, 0, 0.12), 0)  # frog round the belt
        # vial in a loop
        base = V((-0.18, yb - 0.05, 2.22))
        BL.cyl(bm, base, base + V((0, 0, 0.16)), 0.032, seg=10, mat=3)
        BL.cyl(bm, base + V((0, 0, 0.145)), base + V((0, 0, 0.20)), 0.02, seg=8, mat=0)
        BL.cyl(bm, base + V((0, 0, 0.09)), base + V((0, 0, 0.13)), 0.04, seg=10, mat=0)
        BL.plate(bm, base + V((0, 0.045, 0.14)), (0.018, 0, 0), (0, 0.025, 0), (0, 0, 0.09), 0)
    out.append(BL.bm_piece("RG_BeltGear", coll, [M["strap"], M["steel"], M["ox"], M["glass"]], gear, "LowerTorso",
                           bevel=0.004))

    # ---- legs: trousers (UpperLeg) with leather tassets; tall boots with a turned cuff and buckled straps
    for side, sfx in ((1, "L"), (-1, "R")):
        UL = body[("Left" if side > 0 else "Right") + "UpperLeg"]
        LL = body[("Left" if side > 0 else "Right") + "LowerLeg"]
        F = body[("Left" if side > 0 else "Right") + "Foot"]
        ft = BL.fold_field(251 + side, folds=5.0, amp=0.012)
        # open U sections (front, outer side, back) that meet near the centre line like the wizard's under-robe: the
        # leg split reads as a dark crease, never a strip of bare box, and the two legs never share a wall
        def legsec(P, out_off, n, r):
            return BL.u_section(side, 0.016 * side, 0.016 * side, side * (abs(P.c.x) + P.h.x + out_off), 0.0,
                                P.h.y + out_off, r, n)
        tr = BL.shell(f"RG_Trouser_{sfx}", UL, coll, [M["trouser"]], z0=1.50, z1=2.36, nv=10, t=0.05, closed=False,
                      section=legsec(UL, -BL.SINK, 48, 0.012),  # tucked into the cuff; plain under the tassets
                      grow=lambda s, v, f=ft: f(s, v) * 0.6 * max(0.0, 1 - v / 0.3))
        pieces = [tr]
        if side < 0:  # thigh strap with a sheathed knife on the outer right thigh
            pieces.append(leg_strap("RG_ThighStrap", UL, coll, [M["strap"]], 1.72, 0.06, 0.045, t=0.03))
            def tknife(bm, UL=UL):
                x = UL.c.x - UL.h.x - 0.06
                c = V((x, 0.0, 1.65))
                BL.plate(bm, c, (0.025, 0, 0), (0, 0.035, 0), (0, 0, 0.14), 0)
                BL.cyl(bm, c + V((0, 0, 0.13)), c + V((0, 0, 0.17)), 0.04, seg=8, mat=1)
                BL.cyl(bm, c + V((0, 0, 0.16)), c + V((0, 0, 0.28)), 0.022, seg=8, mat=2)
                BL.cyl(bm, c + V((0, 0, 0.27)), c + V((0, 0, 0.31)), 0.03, seg=8, mat=1)
            pieces.append(BL.bm_piece("RG_ThighKnife", coll, [M["ox"], M["iron"], M["jerkin"]], tknife, UL.name,
                                      bevel=0.004))
        out.append(BL.join(pieces, f"RG_Trouser_{sfx}"))
        flaps = []
        for k, (c, w) in enumerate(((0.0, 0.085), (0.25 if side > 0 else 0.75, 0.075), (0.5, 0.085))):
            flaps.append(BL.shell(f"RG_Tasset{k}_{sfx}", UL, coll, [M["jerkin"]], z0=1.80 + 0.04 * (k == 1), z1=2.36,
                                  nu=14, nv=6, t=0.05, sink=-0.015, r=0.05, s0=c - w, s1=c + w, closed=False,
                                  grow=lambda s, v: 0.05 * (1 - v) ** 1.3, bevel=0.012))
        def flap_rivets(bm, UL=UL, side=side):
            for x in (UL.c.x - 0.25, UL.c.x, UL.c.x + 0.25):
                BL.stud(bm, (x, UL.c.y - UL.h.y - 0.072, 2.20), (0, -1, 0), r=0.02, h=0.014, mat=0)
                BL.stud(bm, (x, UL.c.y + UL.h.y + 0.072, 2.20), (0, 1, 0), r=0.02, h=0.014, mat=0)
        flaps.append(BL.bm_piece(f"RG_TassetRivets_{sfx}", coll, [M["iron"]], flap_rivets, UL.name))
        out.append(BL.join(flaps, f"RG_Tasset_{sfx}"))
        fb = BL.fold_field(261 + side, folds=7.0, amp=0.01)
        shaft = BL.shell(f"RG_BootShaft_{sfx}", LL, coll, [M["jerkin"]], z0=F.hi.z + SHAFT_Z0, z1=1.40, nv=10, t=0.045,
                         section=legsec(LL, -BL.SINK, 48, 0.03), closed=False,
                         grow=lambda s, v, f=fb: f(s, 1 - abs(v - 0.15) * 2) + 0.01 * v)
        cuff = BL.shell(f"RG_BootCuff_{sfx}", LL, coll, [M["jerkin"]], z0=1.30, z1=1.56, nv=3, t=0.04, closed=False,
                        section=legsec(LL, 0.08, 48, 0.05), grow=lambda s, v: -0.05 * v)  # grips the trousers at the top
        s1_ = leg_strap(f"RG_BootStrapA_{sfx}", LL, coll, [M["strap"]], 0.66, 0.06, 0.03, t=0.025)
        s2_ = leg_strap(f"RG_BootStrapB_{sfx}", LL, coll, [M["strap"]], 1.06, 0.06, 0.035, t=0.025)
        def bb(bm, LL=LL, side=side):
            x = LL.c.x + side * (LL.h.x + 0.058)
            for z in (0.66, 1.06):
                BL.buckle_on(bm, (x, 0.0, z), (side, 0, 0), (0, 0, 1), 0.09, 0.09, 0, bar=0.014, depth=0.018)
        bk = BL.bm_piece(f"RG_BootBuckles_{sfx}", coll, [M["iron"]], bb, LL.name, bevel=0.004)
        out.append(BL.join([shaft, cuff, s1_, s2_, bk], f"RG_BootShaft_{sfx}"))
        out.append(boot(f"RG_Boot_{sfx}", F, coll, M["jerkin"], M["strap"], seed=271 + side, toe=0.04))

    # ---- arms: cloth sleeves (UpperArm), a layered leather spaulder on the left, laced bracers, gloves
    for side, sfx in ((1, "L"), (-1, "R")):
        UA = body[("Left" if side > 0 else "Right") + "UpperArm"]
        LA = body[("Left" if side > 0 else "Right") + "LowerArm"]
        HA = body[("Left" if side > 0 else "Right") + "Hand"]
        fs = BL.fold_field(281 + side, folds=5.0, amp=0.012)
        cxa, Aa = inset(UA, 0.045)
        out.append(BL.shell(f"RG_Sleeve_{sfx}", UA, coll, [M["trouser"], M["lining"]], z0=2.92, cx=cxa, A=Aa,
                            z1=UA.hi.z - BL.SINK - 0.045, t=0.045, nu=52, nv=10, lining=True,
                            grow=lambda s, v, f=fs: f(s, v) + 0.10 * max(0.0, 1 - v * 3.0) ** 1.4,
                            cap=dict(rs=0.045, hole=None)))
        if side > 0:
            lames = []
            for k, (z0, z1, sk) in enumerate(((3.86, 4.11, -0.045), (3.64, 3.93, -0.05), (3.44, 3.71, -0.05))):
                cap = dict(rs=0.05, hole=None) if k == 0 else None
                lames.append(BL.shell(f"RG_Lame{k}", UA, coll, [M["ox"]], z0=z0, z1=z1 if k else UA.hi.z - 0.03,
                                      nu=48, nv=5, t=0.045, sink=sk, r=0.06, cap=cap, bevel=0.014,
                                      grow=lambda s, v, k=k: (0.075 - 0.01 * k) * (1 - v) ** 1.2 * (
                                          0.35 + 0.65 * max(0.0, math.cos(2 * math.pi * (s - 0.25))))))
            def lame_rivets(bm, UA=UA):
                for z in (3.90, 3.68, 3.48):
                    for dy in (-0.30, 0.0, 0.30):
                        BL.stud(bm, (UA.c.x + UA.h.x + 0.112, dy, z), (1, 0, 0), r=0.02, h=0.014, mat=0)
            lames.append(BL.bm_piece("RG_LameRivets", coll, [M["iron"]], lame_rivets, UA.name))
            lames.append(BL.strap_loop("RG_SpaulderStrap", UA, coll, [M["strap"]], 3.30, 0.06, 0.03, t=0.025))
            out.append(BL.join(lames, "RG_Spaulder_L"))
        cxb, Ab = inset(LA, 0.05)
        br = BL.shell(f"RG_Bracer_{sfx}", LA, coll, [M["ox"]], z0=2.46, z1=2.95, nu=48, nv=6, t=0.05, cx=cxb, A=Ab,
                      grow=lambda s, v: 0.03 * v, bevel=0.012)
        def lace(bm, LA=LA, side=side):
            x = LA.c.x + side * (LA.h.x + 0.04 - BL.SINK)
            ys = (-0.10, 0.10)
            for k in range(4):  # criss-cross lacing on the outer face
                z0, z1 = 2.52 + k * 0.10, 2.62 + k * 0.10
                BL.cyl(bm, (x, ys[0], z0), (x, ys[1], z1), 0.011, seg=6, mat=1)
                BL.cyl(bm, (x, ys[1], z0), (x, ys[0], z1), 0.011, seg=6, mat=1)
            for z in (2.52, 2.90):
                for y in ys:
                    BL.stud(bm, (x + side * 0.004, y, z), (side, 0, 0), r=0.016, h=0.01, mat=0)
        lc = BL.bm_piece(f"RG_Lace_{sfx}", coll, [M["iron"], M["strap"]], lace, LA.name)
        out.append(BL.join([br, lc], f"RG_Bracer_{sfx}"))
        out.append(glove(f"RG_Glove_{sfx}", HA, coll, M["jerkin"], M["iron"], side, studs=True))
    return out


# ================================================================================================ stages
def build():
    AL.clear_scene()
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    body = BL.load_body()
    BL.build_body(body, AL.collection("Body"))
    face(body)
    pieces = {"Wizard": wizard(body), "Rogue": rogue(body)}
    print("@@ contract")
    bad = contract(pieces)
    os.makedirs(RENDERS, exist_ok=True)
    save_clean()
    print("@@ saved", BLEND, "problems:", bad)


def save_clean():
    """write the scene data only (no screens / window manager: the factory UI carries the user's home folder path),
    image paths relative: the repo is public, so no local paths go into the .blend"""
    bpy.data.libraries.write(BLEND, set(bpy.data.scenes), path_remap="RELATIVE_ALL", compress=True)


def face(body):
    """the default blocky face, only so renders read as a character (Body collection, not exported)"""
    H = body["Head"]
    m = SL.mat_simple("Body_Face", (0.02, 0.02, 0.02), 0.5)
    def f(bm):
        y = H.lo.y - 0.004
        for sx in (-1, 1):
            SL.box(bm, V((sx * 0.17, y, 4.86)), V((0.045, 0, 0)), V((0, 0.006, 0)), V((0, 0, 0.075)))
        SL.box(bm, V((0, y, 4.58)), V((0.14, 0, 0)), V((0, 0.006, 0)), V((0, 0, 0.018)))
    ob = SL.new_mesh_object("Body_Face", bmesh.new(), bpy.data.collections["Body"], [m])
    bm = bmesh.new()
    f(bm)
    bm.to_mesh(ob.data)
    bm.free()
    ob["part"] = "Head"


def contract(pieces):
    bad = []
    for cname, obs in pieces.items():
        coll = bpy.data.collections.get(cname)
        pre = "WZ_" if cname == "Wizard" else "RG_"
        for ob in (coll.objects if coll else []):
            n = BL.tris(ob)
            ok = ob.name.startswith(pre) and ob.get("part") in BL.load_body() and n <= BL.TRI_CAP and \
                all(abs(x - (1.0 if i % 5 == 0 else 0.0)) < 1e-6 for i, x in enumerate(sum((list(r) for r in ob.matrix_world), [])))
            print(f"  {'ok ' if ok else 'BAD'} {ob.name:<22} part={ob.get('part'):<14} tris={n:>6}")
            if not ok:
                bad.append(ob.name)
    return bad


VIEWS = {"front": ((0, -17.0, 3.4), (0, 0, 3.0), 55), "side": ((17.0, 0, 3.4), (0, 0, 3.0), 55),
         "back": ((0, 17.0, 3.4), (0, 0, 3.0), 55), "3q": ((10.5, -13.5, 4.2), (0, 0, 3.0), 55)}
CLOSE = {
    "Wizard": {"hood": ((1.3, -2.9, 5.2), (0.0, -0.2, 4.75)), "mantle_clasp": ((-1.1, -3.0, 4.6), (0.0, -0.4, 4.2)),
               "belt_kit": ((1.4, -3.0, 2.6), (0.25, -0.5, 2.2)), "bell_sleeve": ((3.3, -2.0, 3.0), (1.5, 0.0, 2.6)),
               "hem_boots": ((1.2, -3.2, 1.0), (0.3, -0.3, 0.7)), "back": ((-1.2, 3.4, 4.0), (0.0, 0.4, 3.6))},
    "Rogue": {"hood_mask": ((1.3, -2.9, 5.0), (0.0, -0.2, 4.7)), "harness": ((-1.2, -3.0, 3.7), (-0.1, -0.5, 3.4)),
              "belt_gear": ((1.4, -3.0, 2.6), (0.2, -0.5, 2.2)), "bracer": ((3.2, -2.0, 3.0), (1.5, 0.0, 2.8)),
              "boots": ((1.3, -3.2, 1.0), (0.4, -0.3, 0.8)), "cape": ((-1.2, 3.6, 3.2), (0.0, 0.5, 2.8))},
}


def show_only(name):
    for c in bpy.data.collections:
        if c.name in CLASSES:
            c.hide_render = c.name != name


def stage_scene():
    sys.path.insert(0, BL.SOULS)
    import souls_stage as ST
    ST.build_stage()
    lo = min((ob.matrix_world @ V(c)).z for n in CLASSES if n in bpy.data.collections for ob in bpy.data.collections[n].objects for c in ob.bound_box)
    bpy.data.objects["Floor"].location.z = lo  # boots stand on the cobbles (the blocky rig's floor sits under the soles)
    for n in ("Lantern", "LanternLight", "Mist"):
        bpy.data.objects[n].location.z += lo
    return ST


def render_stage(quick):
    ST = stage_scene()
    ST.use_gpu()
    sets = [a for a in ARGS[1:] if a in CLASSES] or list(CLASSES)
    views = [a for a in ARGS[1:] if a in VIEWS] or list(VIEWS)
    w, h, spp = (480, 720, 24) if quick else (720, 1080, 128)
    for s in sets:
        show_only(s)
        for v in views:
            loc, aim, lens = VIEWS[v]
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            ST.render(cam, os.path.join(RENDERS, f"{s}_{v}{'_q' if quick else ''}.png"), w, h, spp)
            bpy.data.objects.remove(cam)


def close_stage(quick):
    ST = stage_scene()
    ST.use_gpu()
    w, spp = (480, 24) if quick else (800, 128)
    for s in [a for a in ARGS[1:] if a in CLASSES] or list(CLASSES):
        show_only(s)
        for k, (loc, aim) in CLOSE[s].items():
            cam = ST.camera("Cam_" + k, loc, aim, 85, dof=4.0)
            fill = ST.light(bpy.data.collections["Stage"], "CloseFill", "AREA", V(loc) + V((0, 0, 0.6)), aim,
                            (0.74, 0.80, 1.0), 25.0, size=2.0)
            ST.render(cam, os.path.join(RENDERS, f"{s}_close_{k}{'_q' if quick else ''}.png"), w, w, spp)
            bpy.data.objects.remove(cam)
            bpy.data.objects.remove(fill)


def flat_stage(quick):
    """game-like check: every material reduced to its base colour on a plain diffuse, one sun + flat ambient, no
    normal maps, no shadows worth the name. Blobs, soft edges and missing silhouettes show up here."""
    sc = bpy.context.scene
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        nt = m.node_tree
        p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if p is None or out is None:
            continue
        d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        bc = p.inputs["Base Color"]
        if bc.is_linked:
            nt.links.new(bc.links[0].from_socket, d.inputs["Color"])
        else:
            d.inputs["Color"].default_value = bc.default_value
        nt.links.new(d.outputs[0], out.inputs["Surface"])
    w = bpy.data.worlds.new("Flat")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.55, 0.56, 0.60, 1)
    bg.inputs[1].default_value = 1.0
    sun = bpy.data.objects.new("FlatSun", bpy.data.lights.new("FlatSun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 2.2
    sun.data.angle = math.radians(20)
    sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-35))
    sc.render.engine = "CYCLES"
    sys.path.insert(0, BL.SOULS)
    import souls_stage as ST
    ST.use_gpu()
    sc.cycles.samples = 16 if quick else 48
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.use_stamp_filename = False
    sc.render.film_transparent = False
    for s in [a for a in ARGS[1:] if a in CLASSES] or list(CLASSES):
        show_only(s)
        for v in ("front", "side", "back", "3q"):
            loc, aim, lens = VIEWS[v]
            loc = V(loc) * 0.62
            cam = ST.camera("Cam_" + v, loc, (0, 0, 2.9), 55)
            sc.camera = cam
            sc.render.resolution_x, sc.render.resolution_y = (420, 620) if quick else (640, 960)
            sc.render.image_settings.file_format = "PNG"
            sc.render.filepath = os.path.join(RENDERS, f"{s}_flat_{v}{'_q' if quick else ''}.png")
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(cam)


REGION = {"Head": "Head", "UpperTorso": "Torso", "LowerTorso": "Torso",
          "LeftUpperArm": "LeftArm", "LeftLowerArm": "LeftArm", "LeftHand": "LeftArm",
          "RightUpperArm": "RightArm", "RightLowerArm": "RightArm", "RightHand": "RightArm",
          "LeftUpperLeg": "LeftLeg", "LeftLowerLeg": "LeftLeg", "LeftFoot": "LeftLeg",
          "RightUpperLeg": "RightLeg", "RightLowerLeg": "RightLeg", "RightFoot": "RightLeg"}


def check_stage():
    """contract + the RobloxKit art check (kit/art_check.py), run on EVERY mesh where it is worn: one asset per body
    region (head / torso / an arm / a leg) = its reference boxes joined as one host + every piece rigid to them (budget, inside-out, attach = seated on the box / on
    each other with nothing floating or kissing, z-fight, materials, loose, render scan). Then a strict garment-vs-
    garment z-fight pass across the whole outfit (pieces on different parts must not share a plane either)."""
    kit = os.environ.get("ROBLOXKIT_BLENDER_KIT")
    sys.path.insert(0, kit)
    import art_check, creature_check as cc, scene_audit as sa, zfight, render_scan  # noqa: E401
    cc.BUDGETS["Outfit"] = (40, 100000)  # everything worn on one region; the per-mesh cap is the contract's 10k
    cc.PART_TRIS = BL.TRI_CAP
    sa.EYE_SKIP_TIERS = sa.EYE_SKIP_TIERS + ("Outfit",)  # clothing has no eyes to grade
    only = [a for a in ARGS[1:] if a in CLASSES] or list(CLASSES)
    pieces = {n: list(bpy.data.collections[n].objects) for n in only}
    bad = contract(pieces)
    boxes = {o["part"]: o for o in bpy.data.collections["Body"].objects if o.name != "Body_Face"}
    out_dir = os.path.join(HERE, "check")
    ok, lines = not bad, []
    for n in only:
        coll = AL.collection(f"ClassCheck_{n}")
        by_reg = {}
        for o in pieces[n]:
            by_reg.setdefault(REGION[o["part"]], []).append(o)
            o["Part"] = o.name.split("_", 1)[1].replace("_", "") + "@Body"  # kit naming: <Part>@<Group>
        for reg, obs in sorted(by_reg.items()):
            root = bpy.data.objects.new(f"{n}_{reg}", None)
            coll.objects.link(root)
            for o in obs:
                o.parent = root
            cps = []
            for p_, r_ in REGION.items():
                if r_ == reg:
                    cp = boxes[p_].copy()
                    cp.data = boxes[p_].data.copy()
                    coll.objects.link(cp)
                    cps.append(cp)
            host = BL.join(cps, f"Host_{n}_{reg}")  # the region's boxes as ONE host (Roblox's own boxes overlap)
            host["Part"] = "Main@Body"
            host.parent = root
        if "where" in ARGS:  # every z-fight spot, for tracking them down
            for r in [o for o in coll.objects if o.type == "EMPTY"]:
                for ln in zfight.check(r, 0.02, where=True)[:40]:
                    print("@@ where", r.name, ln)
        res = art_check.run([n], "ClassCheck", "Outfit", out_dir, views=("front", "three", "side"))
        print(f"@@ art check {n} (per region): {'PASS' if res else 'FAIL'}")
        ok = ok and res
        # garment vs garment across parts
        allr = bpy.data.objects.new(f"{n}_AllPieces", None)
        AL.collection(f"ClassX_{n}").objects.link(allr)
        homes = {o: o.parent for o in pieces[n]}
        for o in pieces[n]:
            o.parent = allr
        hits = {k: v for k, v in zfight.check(allr, 0.02).items()}
        if "where" in ARGS:
            for ln in zfight.check(allr, 0.02, where=True)[:40]:
                print("@@ where", allr.name, ln)
        for o, h in homes.items():
            o.parent = h
        rows = [(f"{n}_AllPieces", "z-fight", not hits, "no garment shares a plane with another" if not hits else
                 "; ".join(f"{a} / {b} x{c}" for (a, b), c in hits.items()))]
        print(render_scan.table(rows))
        ok = ok and not hits
    print("@@ ART CHECK", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if STAGE == "build":
    build()
elif STAGE == "render":
    render_stage("quick" in ARGS)
elif STAGE == "close":
    close_stage("quick" in ARGS)
elif STAGE == "flat":
    flat_stage("quick" in ARGS)
elif STAGE == "check":
    check_stage()
