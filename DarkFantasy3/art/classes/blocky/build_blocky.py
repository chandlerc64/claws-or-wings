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


def leg_strap(name, part, coll, mats, z, h, off, t=0.025, tilt=0.0, tilt_dir=0.0):
    """a strap round a leg whose between-the-legs side runs inside the box (the other leg's strap is right there)"""
    cx, A = span(part, t + 0.03, off)
    return BL.strap_loop(name, part, coll, mats, z, h, off, A=A - off, cx=cx, t=t, nu=48, tilt=tilt, tilt_dir=tilt_dir)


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


# hood sections (souls pass 2): (z, A, B, corner r, centre y shift, opening half-width or None) bottom -> crown.
# Every section below the head's top encloses the head box (checked in build: hood_fit); the two lowest rows put the
# rolled edge on the jaw (Wizard: on the face; Rogue: on the face wrap), which is where the hood is seated.
WZ_HOOD_ROWS = [(4.47, 0.86, 0.78, 0.30, 0.185, 0.44), (4.60, 0.84, 0.78, 0.30, 0.18, 0.45),  # roll seated on the jaw
                (4.75, 0.84, 0.80, 0.33, 0.14, 0.46), (4.92, 0.82, 0.81, 0.37, 0.10, 0.44),
                (5.08, 0.79, 0.81, 0.40, 0.06, 0.38), (5.22, 0.75, 0.81, 0.44, 0.03, 0.27),
                (5.32, 0.71, 0.80, 0.44, 0.0, 0.12), (5.41, 0.66, 0.76, 0.44, 0.02, None),
                (5.50, 0.58, 0.70, 0.42, 0.05, None), (5.58, 0.49, 0.62, 0.38, 0.09, None),
                (5.65, 0.40, 0.53, 0.33, 0.13, None)]
# second pass: tapered (narrower at the crown than at the brow), a rounded crown, and the liripipe tail (RG_TAIL)
RG_HOOD_ROWS = [(4.46, 0.86, 0.82, 0.30, 0.145, 0.42), (4.60, 0.85, 0.81, 0.30, 0.14, 0.43),
                (4.75, 0.83, 0.80, 0.33, 0.12, 0.43), (4.92, 0.80, 0.80, 0.37, 0.09, 0.41),
                (5.08, 0.77, 0.80, 0.40, 0.06, 0.35), (5.22, 0.74, 0.79, 0.44, 0.03, 0.24),
                (5.32, 0.70, 0.78, 0.44, 0.0, 0.10), (5.41, 0.64, 0.73, 0.43, 0.01, None),
                (5.50, 0.56, 0.65, 0.40, 0.04, None), (5.57, 0.46, 0.55, 0.36, 0.07, None)]
RG_TAIL = ([(0, 0.15, 5.10), (0, 0.55, 5.40), (0, 0.86, 5.46), (0, 1.06, 5.33), (0, 1.15, 5.08), (0, 1.10, 4.82)],
           [0.17, 0.19, 0.16, 0.115, 0.075, 0.03])
STAFF_Y = 1.17  # the staff rides behind the hood drape
# slung from the right hip up past the LEFT side of the hood: the crook stands well clear above the head
STAFF_A, STAFF_B = (-0.55, STAFF_Y, 1.80), (1.05, STAFF_Y, 6.35)
WZ_DB, WZ_DBH, WZ_DZ = 0.80, 1.02, (3.62, 4.28)  # Wizard drape: depth at the roll / at the hem; front hem z, wall top z


def wz_drape_wall(z, back=False):
    """inner y of the Wizard drape's front (or back) wall at height z, at the centre line (no folds there)"""
    zh = 3.50 if back else WZ_DZ[0]
    v = min(1.0, max(0.0, (z - zh) / (WZ_DZ[1] - zh)))
    return WZ_DB + (WZ_DBH - WZ_DB) * (1 - v) ** 1.3


def hood_fit(rows, H, margin=0.012):
    """every hood section below the head's top must hold the head box's corner columns inside its inner wall"""
    bad = []
    for (z, A, B, r, cy, xe) in rows:
        if z > H.hi.z:
            continue
        for sy in (-1, 1):
            px, py = H.h.x, abs(sy * H.h.y - cy)
            dx, dy = max(0.0, px - (A - r)), max(0.0, py - (B - r))
            if py > B - margin or px > A - margin or math.hypot(dx, dy) > r - margin:
                bad.append((z, sy))
    return bad


def hood_drape(name, body, coll, mats, A, B, rs, r, neck, t, z_neck, rise, z_shoulder, hem_fn, seed, nu=80,
               tear=None, fold=None, folds_amp=0.03, B_hem=None):
    """the hood's shoulder capelet (UpperTorso), second pass: NO shelf. It rises at the neck under the hood
    (z_neck at the front centre, + rise at the neck sides), falls over the shoulder to z_shoulder, rolls tight over
    the arm's outer top corner (radius rs) and hangs down the arm's OUTER face to hem_fn(x, y) (above the elbow).
    A = the inner half width, set just outside the sleeves: the overhang past the arm box stays ~0.14 stud.
    B = the front/back half depth at the top (roll); B_hem: the front and back walls flare out to it at the hem, so
    the side view is an A-line falling from the neck, not a block. Its neck turns down into the torso box (where it
    is seated). fold(x, y, v) -> extra outward offset."""
    UT = body["UpperTorso"]
    xy, nn, S = BL.rrect(A, B, r, nu)
    SS = np.append(S, 1.0)
    XX, YY = np.append(xy[:, 0], xy[0, 0]), np.append(xy[:, 1], xy[0, 1])
    NY = np.append(np.abs(nn[:, 1]), abs(nn[0, 1]))
    def at(s):
        s = s % 1.0
        return float(np.interp(s, SS, XX)), float(np.interp(s, SS, YY))
    fall = z_neck + rise - z_shoulder
    def slope(ax):  # rises at the neck (under the hood), then falls ever steeper toward the shoulder roll
        q = min(1.0, max(0.0, (ax - neck[0]) / (A - rs - neck[0])))
        return rise * BL.smooth(0.25, neck[0], ax) - fall * q ** 1.6
    def hem(s):  # hem_fn gives the FINAL hem height; yoke_cape adds the slope afterwards
        x, y = at(s)
        return hem_fn(x, y) - slope(abs(x))
    ff = BL.fold_field(seed, folds=11.0, amp=folds_amp)
    def grow(s, v):
        x, y = at(s)
        ax = abs(x)
        side = BL.smooth(A - 0.45, A - 0.05, ax)  # the wall on the arm: tight (the overhang budget)
        g = ff(s, v) * BL.smooth(0.05, 0.35, ax) * (1 - 0.65 * side)
        g += 0.075 * math.exp(-((ax - 1.0) / 0.15) ** 2) * (1 - v) ** 0.7  # the break where it rolls off the shoulder
        if fold:
            g += fold(x, y, v)
        if B_hem:  # front / back walls: A-line out to B_hem at the hem
            g += (B_hem - B) * (1 - v) ** 1.3 * float(np.interp(s % 1.0, SS, NY)) ** 2
        return max(g, -0.01)
    def flare(s):
        x, _ = at(s)
        return 0.035 * (1 - BL.smooth(A - 0.5, A - 0.1, abs(x)))
    return BL.yoke_cape(name, "UpperTorso", coll, mats, A=A, B=B, z_top=z_neck, rs=rs, hem_z=hem, neck=neck, nu=nu,
                        nv=6, closed=True, r=r, grow=grow, tear=tear, t=t, flare=flare, neck_r=0.06,
                        tuck=UT.hi.z - 0.06, roll_steps=5, flat_steps=3, slope=slope, even=False)


def dags(x, x0, x1, n, depth):
    """n pointed dags across x0..x1 (tips down, notches between): the drop below the base hem at x"""
    if not (x0 < x < x1):
        return 0.0
    ph = (x - x0) / (x1 - x0) * n
    return depth * (1 - abs(math.cos(math.pi * ph)) ** 0.6) * BL.smooth(0.0, 0.25, min(ph, n - ph))


# ================================================================================================ WIZARD
def wizard(body):
    coll = AL.collection("Wizard")
    H, UT, LT = body["Head"], body["UpperTorso"], body["LowerTorso"]
    M = dict(
        # armour pass 3: wool at 7 repeats/stud (hessian at ~2 read as big corduroy stripes), a large value break and a
        # 2x taller hem-grime band (X1/X2: cloth p50 -> p90 >= 40 levels after the bake)
        robe=SL.mat_cloth("WZ_RobeWool", (0.105, 0.11, 0.13), tex="rough_linen", scale=7.0, grime=1.3, scorch=0.35,
                          sat=0.35, seed=1.0, mud=0.55, breakup=1.0, hem_lo=0.35),
        lining=SL.mat_cloth("WZ_Lining", (0.17, 0.06, 0.05), tex="rough_linen", scale=3.0, grime=0.5, scorch=0.0,
                            sat=0.5, seed=2.0, mud=0.0),
        under=SL.mat_cloth("WZ_UnderRobe", (0.24, 0.085, 0.065), tex="rough_linen", scale=7.0, grime=1.0, scorch=0.25,
                           sat=0.45, seed=3.0, mud=0.8, breakup=1.0, hem_lo=0.35),
        mantle=SL.mat_cloth("WZ_MantleWool", (0.34, 0.28, 0.20), tex="rough_linen", scale=7.0, grime=0.5, scorch=0.5,
                            sat=0.4, seed=4.0, mud=0.2, breakup=1.0, hem_lo=0.35),
        # pass 3: the glove/strap leather was lifted to tan (1.45): it drew the forearm as a pale box
        leather=leather_scuff(SL.mat_leather("WZ_Leather", (1.0, 0.92, 0.82), mud=0.5, seed=5.0), (0.20, 0.14, 0.10)),
        dark=leather_scuff(SL.mat_leather("WZ_LeatherDark", (0.80, 0.85, 0.90), mud=0.7, seed=6.0), (0.14, 0.11, 0.09)),
        iron=SL.mat_plate("WZ_Iron", (0.15, 0.15, 0.16), edge_col=(0.68, 0.66, 0.62), rough=(0.30, 0.58), rust=0.4,
                          mud=0.0, seed=7.0),
        gem=SL.mat_ember("WZ_Gem", (0.30, 0.15, 0.52), 0.45),
        glass=SL.mat_simple("WZ_VialGlass", (0.035, 0.05, 0.045), 0.12),
        page=SL.mat_cloth("WZ_Parchment", (0.40, 0.34, 0.25), tex="rough_linen", scale=4.0, grime=0.6, scorch=0.7,
                          sat=0.3, seed=8.0, mud=0.0, stains=1.4),
        hood=BL.add_creases(SL.mat_cloth("WZ_HoodWool", (0.105, 0.11, 0.13), tex="rough_linen", scale=7.0, grime=0.6,
                                         scorch=0.3, sat=0.35, seed=9.0, mud=0.3, breakup=1.0, hem_lo=0.35),
                            strength=0.30, scale=2.0, seed=1.3),
        # pass 3: the drape's own wool, no painted creases: on its broad flat top they read as corduroy stripes (the
        # geometry folds carry the drape)
        drape=SL.mat_cloth("WZ_DrapeWool", (0.105, 0.11, 0.13), tex="rough_linen", scale=7.0, grime=0.6, scorch=0.3,
                           sat=0.35, seed=9.5, mud=0.3, breakup=1.0, hem_lo=0.35),
        # tarnished bronze braid: the one trim on him that catches the light (dull metal, no shine-gold)
        # pass 3: the thin trims are all edge, so a bright edge colour lit the whole strip as a gold pinstripe
        trim=SL.mat_plate("WZ_Trim", (0.27, 0.20, 0.11), edge_col=(0.36, 0.28, 0.17), rough=(0.45, 0.70), rust=0.15,
                          mud=0.0, seed=10.0),
    )
    out = []

    # ---- hood (Head): a soft cowl ballooning round the head, its crown running back into a swept felted peak, the
    #      opening drawn forward under the brow (deep shadow), a thick rolled edge resting on the jaw (souls pass 2)
    assert not hood_fit(WZ_HOOD_ROWS, H), hood_fit(WZ_HOOD_ROWS, H)
    out.append(BL.hood2("WZ_Hood", H, coll, [M["hood"], M["lining"]], WZ_HOOD_ROWS, tip=(0.0, 0.85, 6.22), nu=56,
                        t=0.055, roll_r=0.055, seed=11, folds_amp=0.04, droop=0.10, peak_rows=10))
    # ---- hood drape (UpperTorso): the hood's shoulder cape, over the mantle - a dagged hem, pointed front and back,
    #      the cloth breaking in deep folds where it rolls off the shoulders; its neck turns down into the robe
    def wz_hem(x, y):
        ax = abs(x)
        if y < 0:  # pointed front, 4 deep dags across it (pass 3: 0.26, was 0.16)
            z = 3.62 + (3.30 - 3.62) * BL.smooth(0.9, 1.9, ax) - dags(x, -1.5, 1.5, 4, 0.26)
        else:
            z = 3.50 + (3.30 - 3.50) * BL.smooth(0.9, 1.9, ax) - dags(x, -1.6, 1.6, 6, 0.12)
        return z - dags(y, -0.72, 0.72, 3, 0.20) * BL.smooth(1.85, 2.0, ax)  # the wall on the arm: long dags
    out.append(hood_drape("WZ_HoodDrape", body, coll, [M["drape"], M["lining"]], A=2.08, B=WZ_DB, rs=0.16, r=0.22,
                          neck=(0.62, 0.62), t=0.05, z_neck=4.44, rise=0.55, z_shoulder=4.38, hem_fn=wz_hem, seed=12,
                          B_hem=WZ_DBH, nu=72, folds_amp=0.055))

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

    # ---- clasp: forged iron brooch at the collar front with one dim stone (the only magic on him)
    def clasp(bm):
        w = wz_drape_wall(4.02)
        c = V((0, -(w + 0.025), 4.02))  # on the drape's front wall: its back plate sits mid-wall in the wool
        AL.lathe(bm, c, V((0, -1, 0)), [(0.0, -0.02), (0.11, -0.02), (0.12, 0.0), (0.105, 0.03), (0.07, 0.04),
                                        (0.0, 0.04)], seg=16, mat=0)
        AL.gem(bm, c + V((0, -0.035, 0)), V((0, -1, 0)), 0.065, 0.085, 0.035, mat=1, sides=8)
        for sx in (-1, 1):  # hook plates riveted to each side of the collar
            BL.plate(bm, (sx * 0.20, -(w + 0.035), 4.02), (0.07, 0, 0), (0, 0.025, 0), (0, 0, 0.045), 0)
            BL.stud(bm, (sx * 0.24, -(w + 0.062), 4.02), (0, -1, 0), r=0.016, h=0.012, mat=0)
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
        sec = BL.u_section(side, 0.11 * side, 0.02 * side, xo, 0.0, UL.h.y + off, 0.06, 84)
        ffs = BL.fold_field(51 + side, folds=4.5, amp=0.05)
        def grow_outer(s, v, ffs=ffs, side=side):
            front_end = s if side > 0 else 1 - s  # 0 at the opening edge
            fade = min(1.0, front_end / 0.10)
            return 0.24 * (1 - v) ** 1.6 + ffs(s, v) * fade + 0.05 * (1 - v) ** 2 * (1 - fade)
        def spread(s, v, p, side=side):
            front_end = s if side > 0 else 1 - s
            k = max(0.0, 1 - front_end / 0.16) ** 1.5 * (1 - v) ** 1.3
            return V((p.x + side * 0.16 * k, p.y, p.z))
        out.extend(BL.shell(f"WZ_RobeSkirt_{sfx}", UL, coll, [M["robe"], M["lining"], M["trim"]], z0=0.62, z1=2.36,
                            nv=18, trim_apart=True, t=0.055, section=sec, closed=False, grow=grow_outer, lining=True, warp=spread,
                            tear=BL.dag_profile(84, 7, 0.11, seed=61 + side, rag=0.025),
                            trims=[dict(d=(0.27, 0.345) if side > 0 else (0.30, 0.375), mat=2, lift=0.03)],
                            edge_trims=[dict(j=0 if side > 0 else -1, d=0.345 if side > 0 else 0.375, w=0.10, mat=2,
                                             lift=0.028, stop=0.04 if side > 0 else 0.075)]))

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
            # the top tucks up inside the box under the upper sleeve's flared hem (never on the sleeve's or box's plane)
            return (0.36 * (1 - v) ** 1.7 + fb(s, v)) * (1 - toward_body) ** 1.5 - 0.065 * BL.smooth(0.62, 0.80, v)
        def bell_hem(s, v, z):
            back = max(0.0, math.cos(2 * math.pi * (s - 0.5)))
            return z - 0.34 * back ** 1.5 * (1 - v)
        cxb, Ab = inset(LA, 0.05)
        out.extend(BL.shell(f"WZ_BellSleeve_{sfx}", LA, coll, [M["robe"], M["lining"], M["trim"]], z0=2.30, z1=3.30,
                            trim_apart=True,
                            t=0.05, cx=cxb, A=Ab, nu=70, nv=12, lining=True, grow=grow_bell, z_of=bell_hem, even=False,
                            tear=BL.dag_profile(70, 7, 0.18, seed=121 + side, rag=0.04),  # under the trim band (d 0.19)
                            trims=[dict(d=(0.19, 0.255), mat=2, lift=0.036)]))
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
        a, b = V(STAFF_A), V(STAFF_B)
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
    def straps(bm):
        for z in (3.84, 4.0):
            mid = wz_drape_wall(z, back=True) + 0.025  # drape back wall, mid-wall (its folds fade at the centre)
            x = STAFF_A[0] + (STAFF_B[0] - STAFF_A[0]) * (z - STAFF_A[2]) / (STAFF_B[2] - STAFF_A[2])  # shaft line
            BL.strap_path(bm, [(x - 0.11, mid, z + 0.14), (x - 0.05, STAFF_Y + 0.025, z + 0.06),
                               (x + 0.05, STAFF_Y + 0.025, z - 0.06), (x + 0.11, mid, z - 0.14)],
                          [(0, 1, 0), (0, 1, 0.3), (0, 1, -0.3), (0, 1, 0)], 0.07, 0.022 + 0.05, 0)
            BL.buckle_on(bm, (x + 0.09, mid + 0.072, z - 0.115), (0, 1, 0), (0, 0, 1), 0.07, 0.07, 1, bar=0.012,
                         depth=0.016)
    sp = BL.bm_piece("WZ_StaffStraps", coll, [M["leather"], M["iron"]], straps, "UpperTorso", bevel=0.004)
    out.append(BL.join([stf, sp], "WZ_Staff"))
    return out


# ================================================================================================ shared pieces
BOOT_TOP = 0.07  # the boot upper rises this far above the foot box and flares into a lip...
SHAFT_Z0 = 0.035  # ...that the shaft (LowerLeg) starts inside, clear of the lip wall: no shared plane, no gap


def boot(name, F, coll, leather, sole_mat, seed=0, toe=0.05, sole_th=0.08, heel=0.04, lip=0.085, caps=None):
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
    parts = [upper, so]
    if caps:
        def cap(bm):
            # toe cap and heel counter of boiled leather (backs mid-wall in the upper), two rivets each
            yt = F.c.y - F.h.y - 0.065  # centre: back -0.53 inside the toe wall, face 0.03+ proud of it
            BL.plate(bm, (F.c.x, yt, 0.33), (0.30, 0, 0), (0, 0.035, 0), (0, 0, 0.085), 0)
            yh = F.c.y + F.h.y + 0.012 + 0.03
            BL.plate(bm, (F.c.x, yh, 0.36), (0.32, 0, 0), (0, 0.03, 0), (0, 0, 0.11), 0)
            for dx in (-0.2, 0.2):
                BL.stud(bm, (F.c.x + dx, yt - 0.035, 0.33), (0, -1, 0), r=0.018, h=0.012, mat=1)
                BL.stud(bm, (F.c.x + dx, yh + 0.03, 0.36), (0, 1, 0), r=0.018, h=0.012, mat=1)
        parts.append(BL.bm_piece(name + "Caps", coll, list(caps), cap, F.name, bevel=0.01))
    return BL.join(parts, name)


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


def lame(name, part, coll, mats, prof, W, t=0.045, flare=0.06, curl=0.035, ny=10):
    """one curved leather lame: the 2D profile prof [(x, z)] (outer-bottom edge -> top) swept along y in -W..W;
    its front and back edges flare out, the bottom edge curls out (a rolled lip). Faces point away from the arm."""
    P = BL.catmull([V((x, 0, z)) for x, z in prof], k=2)
    n = len(P)
    rings = []
    for k in range(n):
        a = P[min(k + 1, n - 1)] - P[max(k - 1, 0)]
        nrm = V((a.z, 0, -a.x)).normalized()  # ey x tangent: points away from the arm
        lip = curl * (1 - BL.smooth(0.0, 0.18, k / (n - 1)))
        ring = []
        for j in range(ny + 1):
            y = -W + 2 * W * j / ny
            e = abs(y) / W
            ring.append(P[k] + nrm * (flare * e ** 3 + lip) + V((0, y, 0)))
        rings.append(ring)
    ob = BL.loft(name, rings, coll, mats, closed=False)
    return BL.finish(ob, part.name, t=t, bevel=0.012)


def pauldron(UA, coll, M):
    """the Rogue's raised layered LEFT pauldron (LeftUpperArm): three overlapping boiled-leather lames worn OVER the
    hood drape - a domed top lame whose inner edge turns up into a ridge standing above the shoulder line, two lames
    shingled under it down the outer face - held by two riveted leathers and hung from the arm strap"""
    def arc(c, R, a0, a1, n=6):
        return [(c[0] + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 c[1] + R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    C0, R0 = (1.55, 3.95), 0.76
    C1, R1 = (1.58, 3.78), 0.78
    C2, R2 = (1.50, 3.58), 0.80
    top = arc(C0, R0, 30, 96) + [(1.445, 4.80), (1.425, 4.91)]  # the inner edge turns up: a ridge above the shoulder
    pcs = [lame("RG_PauldronLame0", UA, coll, [M["ox"]], top, 0.62, flare=0.035),
           lame("RG_PauldronLame1", UA, coll, [M["ox"]], arc(C1, R1, -5, 52), 0.60),
           lame("RG_PauldronLame2", UA, coll, [M["ox"]], arc(C2, R2, -22, 14), 0.58)]
    def hw(bm):
        for y in (-0.32, 0.32):  # the leathers that hold the lames together, riveted to each
            pts, nrm = [], []
            for (c, R, angs) in ((C0, R0, (84, 62, 40)), (C1, R1, (24, 6)), (C2, R2, (-2, -16))):
                for a in angs:
                    d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
                    pts.append(V((c[0], y, c[1])) + d * (R + 0.051))
                    nrm.append(d)
            BL.strap_path(bm, pts, nrm, 0.075, 0.02, 1)
            for i_ in (0, 2, 3, 5):  # one or two rivets per lame
                BL.stud(bm, pts[i_] + nrm[i_] * 0.02, nrm[i_], r=0.022, h=0.016, mat=0)
        for (c, R, a) in ((C0, R0, 36), (C1, R1, 1), (C2, R2, -16)):  # rivet rows along each lower edge
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            for y in (-0.48, 0.0, 0.48):
                BL.stud(bm, V((c[0], y, c[1])) + d * (R + 0.045), d, r=0.02, h=0.014, mat=0)
        # the hanger: from the arm strap out and up into the bottom lame
        BL.strap_path(bm, [(2.05, 0.0, 3.30), (2.15, 0.0, 3.315), (2.285, 0.0, 3.345)], [(0, 0, 1)] * 3, 0.09, 0.025, 1)
    pcs.append(BL.bm_piece("RG_PauldronHW", coll, [M["iron"], M["strap"]], hw, UA.name))
    pcs.append(BL.strap_loop("RG_SpaulderStrap", UA, coll, [M["strap"]], 3.30, 0.06, 0.03, t=0.025))
    return BL.join(pcs, "RG_Pauldron_L")


# ================================================================================================ ROGUE
def rogue(body):
    coll = AL.collection("Rogue")
    H, UT, LT = body["Head"], body["UpperTorso"], body["LowerTorso"]
    M = dict(
        # second pass: the scanned leather times these tints lands at base sRGB ~(80,56,43) / (100,68,48) / (88,48,38)
        # (scan mean measured: the old tints gave ~(24,13,7), black at distance); scuffs a worn lighter tan
        jerkin=leather_scuff(SL.mat_leather("RG_Leather", (1.30, 1.20, 1.18), mud=0.1, seed=21.0), (0.20, 0.14, 0.095)),
        strap=leather_scuff(SL.mat_leather("RG_LeatherStrap", (2.0, 1.80, 1.50), mud=0.15, seed=22.0),
                            (0.30, 0.21, 0.14)),
        ox=leather_scuff(SL.mat_leather("RG_LeatherOx", (1.55, 0.95, 0.98), mud=0.15, seed=23.0), (0.24, 0.13, 0.10)),
        cloak=SL.mat_cloth("RG_Cloak", (0.07, 0.08, 0.07), tex="rough_linen", scale=7.0, grime=0.9, scorch=0.45,
                           sat=0.35, seed=24.0, mud=0.6, stains=0.45, breakup=1.0, hem_lo=0.35),
        lining=SL.mat_cloth("RG_Lining", (0.08, 0.075, 0.07), tex="rough_linen", scale=3.0, grime=0.4, scorch=0.0,
                            sat=0.3, seed=25.0, mud=0.0),
        trouser=SL.mat_cloth("RG_Trouser", (0.13, 0.12, 0.11), tex="hessian_230", scale=8.0, grime=0.8, scorch=0.2,
                             sat=0.3, seed=26.0, mud=0.9, breakup=1.0, hem_lo=0.35),
        scarf=SL.mat_cloth("RG_Scarf", (0.26, 0.22, 0.17), tex="rough_linen", scale=7.0, grime=0.4, scorch=0.3,
                           sat=0.3, seed=27.0, mud=0.0, breakup=1.0),
        # worn iron: blackened, but every edge and rivet head rubbed bright (catches the moonlight at distance)
        # pass 3: edge 0.70 lit every smooth dome (all curvature) as a white disc; keep a dull rub on rivet heads
        iron=SL.mat_plate("RG_Iron", (0.16, 0.16, 0.17), edge_col=(0.44, 0.43, 0.41), rough=(0.32, 0.60), rust=0.3,
                          mud=0.0, seed=28.0),
        steel=SL.mat_plate("RG_Steel", (0.40, 0.40, 0.42), rust=0.25, mud=0.0, rough=(0.22, 0.45), seed=29.0),
        glass=SL.mat_simple("RG_VialGlass", (0.04, 0.05, 0.04), 0.12),
        hood=BL.add_creases(SL.mat_cloth("RG_HoodCloth", (0.07, 0.08, 0.07), tex="rough_linen", scale=7.0, grime=0.6,
                                         scorch=0.4, sat=0.35, seed=30.0, mud=0.3, stains=0.45, breakup=1.0,
                                         hem_lo=0.35), strength=0.30,
                            scale=2.3, seed=1.9),
        drape=SL.mat_cloth("RG_DrapeCloth", (0.07, 0.08, 0.07), tex="rough_linen", scale=7.0, grime=0.7, scorch=0.4,
                           sat=0.35, seed=30.5, mud=0.3, stains=0.45, breakup=1.0, hem_lo=0.35),
        quilt=SL.mat_cloth("RG_TrouserQuilt", (0.13, 0.12, 0.11), tex="hessian_230", scale=8.0, grime=0.8, scorch=0.2,
                           sat=0.3, seed=31.0, mud=0.9, quilt=0.6, breakup=1.0, hem_lo=0.35),
    )
    out = []

    # ---- head: close hood with a soft short peak (Head), face wrap over the mouth and nose (Head)
    assert not hood_fit(RG_HOOD_ROWS, H), hood_fit(RG_HOOD_ROWS, H)
    out.append(BL.hood2("RG_Hood", H, coll, [M["hood"], M["lining"]], RG_HOOD_ROWS, tip=(0.0, 0.28, 5.66), nu=56,
                        t=0.045, roll_r=0.05, seed=201, folds_amp=0.035, droop=0.07, peak_rows=4, tail=RG_TAIL))
    fm = BL.fold_field(211, folds=6.0, amp=0.014)
    out.append(BL.shell("RG_Mask", H, coll, [M["scarf"], M["lining"]], z0=4.43, z1=4.70, nu=56, nv=8, t=0.04,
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
    ym = -(UT.h.y - BL.SINK + 0.025)  # mid-wall in the jerkin: the panels' backs sit inside it, on no face
    def jerkin_panels(bm):
        # an oxblood band across the chest below the hood drape's hem, in two halves: either side of the placket
        # (x -0.225..-0.055) and clear of the bandolier, which crosses z 3.38 at x 0.08..0.35
        for x0, x1 in ((-0.90, -0.27), (0.42, 0.90)):
            BL.strap_path(bm, [(x0, ym, 3.38), ((x0 + x1) / 2, ym, 3.38), (x1, ym, 3.38)], [(0, -1, 0)] * 3, 0.20,
                          0.046, 0)
        for x in (-0.80, 0.62):  # seam welts down the front panels, under the band, clear of the bandolier
            BL.strap_path(bm, [(x, ym, 3.22), (x, ym, 2.95), (x, ym, 2.64)], [(0, -1, 0)] * 3, 0.035, 0.046, 1)
    jp = BL.bm_piece("RG_JerkinPanels", coll, [M["ox"], M["strap"]], jerkin_panels, "UpperTorso", bevel=0.008)
    out.append(BL.join([jerk, jd, jp], "RG_Jerkin"))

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
                            rs=0.08, hem_z=lambda s: 1.30 + 0.30 * abs(math.sin(math.pi * (s - 0.5))) ** 1.5,
                            neck=(0.52, 0.40), nu=60, nv=18, s0=0.33, s1=0.67, closed=False, r=0.10, grow=fc,
                            flare=lambda s: 0.14, tear=BL.tear_profile(60, 232, tears=7, depth=0.18), t=0.04))
    # the hood's shoulder cape over the cape and jerkin: short over the arms, a torn hem, pointed front and back
    def rg_hem(x, y):
        ax = abs(x)
        # pass 3: asymmetric - the right arm (no pauldron) gets a short wall cut just over the shoulder, the left keeps
        # a long torn wall under the pauldron; the arm walls end in ragged points, not a level shelf
        arm = 3.86 if x < 0 else 3.32
        arm_z = arm - (dags(y, -0.72, 0.72, 3, 0.16) if x > 0 else 0.0)
        if y < 0:  # asymmetric front: cut on a slant, longer on the right, one deep fold right of centre
            z = 3.60 + 0.20 * BL.smooth(-1.5, 1.5, x) - 0.07 * math.exp(-((x + 0.45) / 0.25) ** 2)
            return z + (arm_z - z) * BL.smooth(1.0, 1.9, ax)
        z = 3.55 + 0.10 * BL.smooth(0.0, 1.2, ax)
        return z + (arm_z - z) * BL.smooth(1.2, 1.9, ax)
    def rg_fold(x, y, v):
        return 0.07 * math.exp(-((x + 0.45) / 0.22) ** 2) * (1 - v) ** 0.8 if y < 0 else 0.0
    out.append(hood_drape("RG_HoodDrape", body, coll, [M["drape"], M["lining"]], A=2.07, B=0.83, rs=0.15, r=0.20, nu=80,
                          neck=(0.66, 0.66), t=0.045, z_neck=4.44, rise=0.55, z_shoulder=4.37, hem_fn=rg_hem, seed=233,
                          B_hem=1.0,
                          tear=BL.tear_profile(80, 234, tears=8, depth=0.16), fold=rg_fold, folds_amp=0.05))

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
        tr = BL.shell(f"RG_Trouser_{sfx}", UL, coll, [M["quilt"]], z0=1.50, z1=2.36, nv=10, t=0.05, closed=False,
                      section=legsec(UL, -BL.SINK, 48, 0.012),  # tucked into the cuff; plain under the tassets
                      grow=lambda s, v, f=ft: f(s, v) * 0.6 * max(0.0, 1 - v / 0.3))
        pieces = [tr]
        # leather leg wraps round the quilted thigh below the tassets, each wound on a slant
        for k, (z, tl) in enumerate(((1.585, 0.03), (1.70, -0.028))):
            if side < 0 and k == 1:
                continue  # the thigh strap and its knife sit there
            pieces.append(leg_strap(f"RG_LegWrap{k}_{sfx}", UL, coll, [M["strap"]], z, 0.065, 0.045, t=0.03, tilt=tl,
                                    tilt_dir=0.6 * side))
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
        cuff = BL.shell(f"RG_BootCuff_{sfx}", LL, coll, [M["jerkin"]], z0=1.26, z1=1.56, nv=5, t=0.04, closed=False,
                        section=legsec(LL, 0.08, 60, 0.05), grow=lambda s, v: -0.05 * v,  # grips the trousers at the top
                        tear=BL.dag_profile(60, 6, 0.30, seed=273 + side, rag=0.04))
        # the boot's top band under the turned cuff: a second leather layer, its back mid-wall in the shaft
        band = BL.shell(f"RG_BootBand_{sfx}", LL, coll, [M["ox"]], z0=1.13, z1=1.23, nv=2, t=0.06, closed=False,
                        section=legsec(LL, 0.02, 48, 0.035), bevel=0.01)
        s1_ = leg_strap(f"RG_BootStrapA_{sfx}", LL, coll, [M["strap"]], 0.66, 0.06, 0.03, t=0.025)
        s2_ = leg_strap(f"RG_BootStrapB_{sfx}", LL, coll, [M["strap"]], 1.06, 0.06, 0.035, t=0.025)
        def bb(bm, LL=LL, side=side):
            x = LL.c.x + side * (LL.h.x + 0.058)
            for z in (0.66, 1.06):
                BL.buckle_on(bm, (x, 0.0, z), (side, 0, 0), (0, 0, 1), 0.09, 0.09, 0, bar=0.014, depth=0.018)
        bk = BL.bm_piece(f"RG_BootBuckles_{sfx}", coll, [M["iron"]], bb, LL.name, bevel=0.004)
        def greave(bm, LL=LL, side=side):
            yf = LL.c.y - LL.h.y
            # shin plate of boiled leather over the two straps (its back in the straps), a raised centre ridge, rivets
            c = V((LL.c.x, yf - 0.0805, 0.83))  # back 0.058 out: in strap B, 0.02+ off both straps' inner faces
            BL.plate(bm, c, (0.27, 0, 0), (0, 0.0225, 0), (0, 0, 0.25), 0)
            BL.plate(bm, c + V((0, -0.022, 0)), (0.028, 0.0, 0), (0, 0.022, 0), (0, 0, 0.235), 0)  # ridge
            for dx in (-0.21, 0.21):
                for dz in (-0.19, 0.19):
                    BL.stud(bm, c + V((dx, -0.0225, dz)), (0, -1, 0), r=0.022, h=0.016, mat=1)
            # studs on the band and a rivet row on the cuff's outer face
            for dy in (-0.27, 0.0, 0.27):
                BL.stud(bm, (LL.c.x + side * (LL.h.x + 0.08), dy, 1.18), (side, 0, 0), r=0.02, h=0.014, mat=1)
            for dy in (0.0, 0.18, 0.36):
                BL.stud(bm, (LL.c.x + side * (LL.h.x + 0.083), dy, 1.50), (side, 0, 0), r=0.02, h=0.014, mat=1)
            # knee cop: a domed boiled-leather cup on the cuff, an iron boss, a rivet ring and a fan wing on the outside
            kc = V((LL.c.x, yf - 0.07, 1.50))  # back mid-wall in the cuff, 0.025 off the thigh wrap
            # pass 3: the iron dome was all curvature, so its wear mask lit it as a white "moon": leather cup now, r 0.17
            AL.lathe(bm, kc, V((0, -1, 0)), [(0.0, 0.0), (0.17, 0.0), (0.162, 0.030), (0.138, 0.058), (0.095, 0.078),
                                             (0.0, 0.088)], seg=20, mat=0)
            AL.lathe(bm, kc + V((0, -0.080, 0)), V((0, -1, 0)), [(0.0, -0.01), (0.045, -0.01), (0.04, 0.016),
                                                                (0.02, 0.028), (0.0, 0.032)], seg=10, mat=1)
            for a in range(6):
                ang = 2 * math.pi * (a + 0.5) / 6
                p = kc + V((0.13 * math.cos(ang), 0, 0.13 * math.sin(ang)))
                BL.stud(bm, p + V((0, -0.058, 0)), V((0.35 * math.cos(ang), -1, 0.35 * math.sin(ang))), r=0.014, h=0.010,
                        mat=1)
            SL.leaf_plate(bm, V((LL.c.x + side * (LL.h.x + 0.062), yf + 0.16, 1.40)), V((side, -0.25, 0)), V((0, 0, 1)),
                          0.13, 0.13, dome=0.03, cusps=3, cusp_depth=0.08, ribs=5, rib_h=0.01, bend=0.0, mat=0,
                          n_phi=36, n_rho=4)
        gv = BL.bm_piece(f"RG_Greave_{sfx}", coll, [M["ox"], M["iron"]], greave, LL.name, bevel=0.006)
        out.append(BL.join([shaft, s1_, s2_, bk], f"RG_BootShaft_{sfx}"))
        out.append(BL.join([cuff, band], f"RG_BootCuff_{sfx}"))
        out.append(gv)
        out.append(boot(f"RG_Boot_{sfx}", F, coll, M["jerkin"], M["strap"], seed=271 + side, toe=0.04,
                        caps=(M["ox"], M["iron"])))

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
            out.append(pauldron(UA, coll, M))
        # bracer: boiled leather split down the outer face, the split laced shut with crossed cords through iron
        # eyelets over a dark tongue, a lighter leather cuff band at each end
        cxb, Ab = inset(LA, 0.05)
        s_out, g = (0.25 if side > 0 else 0.75), 0.013
        br = BL.shell(f"RG_Bracer_{sfx}", LA, coll, [M["ox"]], z0=2.46, z1=2.95, nu=48, nv=6, t=0.05, cx=cxb, A=Ab,
                      grow=lambda s, v, ib=(0.75 if side > 0 else 0.25): 0.09 * v ** 1.5 *  # flares to the elbow,
                      (1 - max(0.0, math.cos(2 * math.pi * (s - ib))) ** 2),  # never toward the torso
                      bevel=0.012, s0=s_out + g, s1=s_out + 1 - g, closed=False)
        Bb = LA.h.y - BL.SINK
        def xo(z, d=0.0, cxb=cxb, Ab=Ab, side=side):  # the bracer's outer face at height z (+ d further out)
            return cxb + side * (Ab + 0.05 + 0.09 * max(0.0, (z - 2.46) / 0.49) ** 1.5 + d)
        def lace(bm, side=side):
            # tongue: both faces 0.022+ off the box face (inner wall = box face - 0.01), recessed under the split
            xm = cxb + side * (Ab + 0.01 + 0.028)
            BL.plate(bm, (xm, 0.0, 2.70), (0.006, 0, 0), (0, 0.10, 0), (0, 0, 0.21), 2)
            for k in range(4):
                z0, z1 = 2.60 + k * 0.065, 2.665 + k * 0.065
                for y0, y1 in ((-0.10, 0.10), (0.10, -0.10)):
                    BL.cyl(bm, (xo(z0, 0.012), y0, z0), (xo(z1, 0.012), y1, z1), 0.013, seg=6, mat=1)
            for k in range(5):
                z = 2.60 + k * 0.065
                for y in (-0.10, 0.10):
                    BL.stud(bm, (xo(z, -0.004), y, z), (side, 0, 0), r=0.02, h=0.014, mat=0)
        lc = BL.bm_piece(f"RG_Lace_{sfx}", coll, [M["iron"], M["strap"], M["lining"]], lace, LA.name)
        cuffs = []
        for k, z in enumerate((2.515, 2.87)):  # body side buried 0.075 in the box (its faces 0.025+ off the box face)
            gz = 0.09 * ((z - 2.46) / 0.49) ** 1.5
            cxc, Ac = span(LA, 0.10, 0.01 + gz)  # (the hand box face is at 1.008: keep 0.04 off it)
            cuffs.append(BL.strap_loop(f"RG_BracerCuff{k}_{sfx}", LA, coll, [M["strap"]], z, 0.075, 0.0, t=0.05,
                                       nu=48, A=Ac, B=Bb + 0.03 + gz, cx=cxc))
        out.append(BL.join([br, lc] + cuffs, f"RG_Bracer_{sfx}"))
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
               "hem_boots": ((1.2, -3.2, 1.0), (0.3, -0.3, 0.7)), "back": ((-1.2, 3.4, 4.0), (0.0, 0.4, 3.6)),
               "hood_side": ((3.0, -0.6, 5.2), (0.0, 0.2, 5.0)), "peak_staff": ((3.2, 2.6, 6.2), (0.3, 0.6, 5.5))},
    "Rogue": {"hood_mask": ((1.3, -2.9, 5.0), (0.0, -0.2, 4.7)), "harness": ((-1.2, -3.0, 3.7), (-0.1, -0.5, 3.4)),
              "belt_gear": ((1.4, -3.0, 2.6), (0.2, -0.5, 2.2)), "bracer": ((3.2, -2.0, 3.0), (1.5, 0.0, 2.8)),
              "boots": ((1.3, -3.2, 1.0), (0.4, -0.3, 0.8)), "cape": ((-1.2, 3.6, 3.2), (0.0, 0.5, 2.8)),
              "knee_greave": ((1.7, -3.1, 1.7), (0.5, -0.45, 1.15)), "drape": ((-1.6, -3.0, 4.9), (-0.4, -0.2, 4.4)),
              "pauldron": ((3.6, -2.4, 4.9), (1.6, 0.0, 4.15)), "hood_tail": ((2.8, 2.4, 5.4), (0.0, 0.6, 5.0))},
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
