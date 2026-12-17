# sets.py - the two armour sets on the realistic R15 body (Dark Fantasy 3).
#   Voidcrystal Knight (endgame raid): dark slate plate, rune inlays, violet crystal spikes, a rune halo, floating shards.
#   Ironbound (starter): plain worn iron over a quilted gambeson, leather and mail.
# Every plate is a Shell wrapped onto the body by raycasts from its R15 bone axis (or a joint centre), so it fits this
# body; lames flare at their lower edge so the plate above sits over the one below. Pieces are rigid-skinned to ONE
# R15 bone each (the arming suit copies the body's smooth weights). Left pieces are built at +X and mirrored.
import os, math, json, random
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
import armor_lib as AL
from armor_lib import Shell, axial, spherical, dense
import body as B

J = B.J
HERE = os.path.dirname(os.path.abspath(__file__))
TORSO_A, TORSO_B = V((0, 0.05, 3.0)), V((0, 0.06, 5.0))


def zt(z):
    return (z - TORSO_A.z) / (TORSO_B.z - TORSO_A.z)


def gauss(x, w):
    return math.exp(-(x / w) ** 2)


def flare(amount, width=0.35):
    """grow(u, v): the lower edge (u = 0) flares outward so it overlaps the plate below"""
    return lambda u, v: amount * (1 - AL.smoothstep(0.0, width, u))


class Piece:
    def __init__(self, name, bone, mats):
        self.name, self.bone, self.mats = name, bone, list(mats)
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def m(self, key):
        return self.mats.index(key)


def shell(bvh, piece, mat, origin_dir, us, vs, gap, thick, closed=False, shape=None, rim=0.018, smooth=4,
          grow=None, rfun=None, matfn=None, outlier=1.8):
    o, d = origin_dir
    s = Shell(bvh, o, d, us, vs, gap, thick, closed_v=closed, shape=shape, rim=rim, smooth=smooth, grow=grow, rfun=rfun,
              outlier=outlier)
    s.mesh(piece.bm, piece.m(mat), matfn=(lambda u, v: piece.m(matfn(u, v)) if matfn(u, v) else None) if matfn else None)
    return s


PREFIX = {"Ironbound": "IB_", "Voidcrystal": "VC_"}
BUDGET = 19500  # Roblox caps one MeshPart at 20k tris


def fit_budget(ob):
    n = AL.tris(ob)
    if n > BUDGET:
        m = ob.modifiers.new("Budget", "DECIMATE")
        m.ratio = (BUDGET - 300) / n
        m.use_collapse_triangulate = True
        AL.apply_mods(ob)


def make(piece, mats, coll, rig, subd=0, sharp=None):
    ob = AL.bm_object(PREFIX[coll.name] + piece.name, piece.bm, coll, smooth=True)
    for k in piece.mats:
        ob.data.materials.append(mats[k])
    if sharp is not None:
        ob.data.set_sharp_from_angle(angle=math.radians(sharp))
    if "crystal" in piece.mats:  # crystals are cut stone: flat facets, never smooth-shaded
        ci = piece.m("crystal")
        for poly in ob.data.polygons:
            if poly.material_index == ci:
                poly.use_smooth = False
    AL.finish(ob, subd=subd)
    fit_budget(ob)
    AL.rigid_to(ob, piece.bone)
    AL.bind(ob, rig)
    ob["rides"] = piece.bone
    return ob


def mirror_obj(ob, coll, rig):
    assert ob.name.endswith("L"), ob.name
    name = ob.name[:-1] + "R"
    me = ob.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1, 1, 1, 1)), verts=bm.verts)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob2 = AL.new_object(name, me, coll)
    AL.store_rest(ob2)
    bone = ob["rides"].replace("Left", "Right")
    AL.rigid_to(ob2, bone)
    AL.bind(ob2, rig)
    ob2["rides"] = bone
    return ob2


# ------------------------------------------------------------------------------------------------ shared parts
def arming_suit(body, coll, rig, mats, split_legs=None):
    """the under-layer: the body skin pushed out 0.014 (keeps the smooth weights), minus head and hands"""
    me = body.data.copy()
    ob = AL.new_object(PREFIX[coll.name] + "ArmingSuit", me, coll)
    for vg in body.vertex_groups:
        ob.vertex_groups.new(name=vg.name)
    # vertex groups live on the object; copy weights
    for v in body.data.vertices:
        for g in v.groups:
            ob.vertex_groups[body.vertex_groups[g.group].name].add([v.index], g.weight, "REPLACE")
    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        v.co += v.normal * 0.016
    kill = [v for v in bm.verts if v.co.z > 5.06 or (abs(v.co.x) > 0.80 and v.co.z < 3.0)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    ob.data.materials.clear()
    keys = list(mats)
    for k in keys:
        ob.data.materials.append(mats[k])
    if split_legs and len(keys) > 1:
        for p in ob.data.polygons:
            p.material_index = 1 if p.center.z < 3.02 else 0
    AL.store_wear(ob, k=4.0)
    AL.store_rest(ob)
    AL.bind(ob, rig)
    ob["rides"] = "skinned"
    return ob


def helm_shell(bvh, piece, mat, slit_mat=None, crest=0.045, keel=0.03, vslot=True, slit_dark=None, rx=0.335,
               front=0.43, back=0.42, top=0.50, bottom=0.48):
    C = V((0, 0.02, 5.37))
    US = 0.8
    PHI_S = 118.0

    def phimax(th):
        return 129 + 11 * math.cos(math.radians(th))

    def phi(u, th):
        if u <= US:
            return 3 + (PHI_S - 3) * (u / US)
        return PHI_S + (phimax(th) - PHI_S) * ((u - US) / (1 - US))

    def theta(v):
        return v * 360.0

    def direction(u, v):
        ph, th = math.radians(phi(u, theta(v))), math.radians(theta(v))
        return V((math.sin(ph) * math.sin(th), -math.sin(ph) * math.cos(th), math.cos(ph)))

    def ell(d):
        ay = front if d.y < 0 else back
        az = top if d.z > 0 else bottom
        return 1.0 / math.sqrt((d.x / rx) ** 2 + (d.y / ay) ** 2 + (d.z / az) ** 2)

    def rfun(u, v, hit, d):
        r = ell(d)
        if hit == hit:
            r = max(r, hit + 0.045)
        return r - 0.0  # gap already included

    def tw(v):  # signed theta in -180..180
        t = theta(v)
        return t - 360 if t > 180 else t

    def in_slit(u, v):
        ph, t = phi(u, theta(v)), tw(v)
        eye = 84 <= ph <= 91 and abs(t) <= 56
        slot = vslot and 88 <= ph <= 113 and abs(t) <= 4.6
        return eye or slot

    def shape(u, v):
        ph, t = phi(u, theta(v)), tw(v)
        if in_slit(u, v):
            return -0.042
        s = 0.0
        s += crest * gauss(t, 5.0) * (1 - AL.smoothstep(100, 125, ph))       # crest over the top, front half
        s += crest * gauss(abs(t) - 180, 5.0) * (1 - AL.smoothstep(80, 105, ph))  # crest down the back
        s += keel * gauss(t, 7.0) * AL.smoothstep(92, 112, ph)                 # face keel below the slot
        s += 0.012 * gauss(ph - 80, 3.0) * (abs(t) < 70)                       # brow lip over the slit
        return s

    thetas = sorted(set([round(x % 360, 3) for x in np.arange(-24, 24.01, 2.0)] +
                        [round(x, 3) for x in np.arange(26, 334.1, 6.0)]))
    vs = [t / 360.0 for t in thetas]
    us = list(np.linspace(0, 0.5, 14)) + list(np.linspace(0.52, 0.8, 26)) + list(np.linspace(0.84, 0.95, 4)) + [0.975, 0.99, 1.0]
    origin = lambda u, v: C
    s = Shell(bvh, origin, direction, us, vs, gap=0.0, thick=0.05, closed_v=True, shape=shape, rim=0.02, smooth=0, rfun=rfun)
    s.mesh(piece.bm, piece.m(mat), matfn=(lambda u, v: piece.m(slit_mat) if in_slit(u, v) else None) if slit_mat else None)
    s.phi, s.theta = phi, theta
    return s


def hand_lines():
    W, T = J["wrist"], J["tip"]
    fingers = []
    for dy, ln in ((-0.085, 0.30), (-0.03, 0.33), (0.025, 0.31), (0.075, 0.26)):
        base = AL.lerp(W, T, 0.52) + V((0, dy, 0))
        tip = base + (T - W).normalized() * ln + V((-0.05, 0, 0.04))
        fingers.append((base, tip))
    tb, tt = W + V((-0.03, -0.09, -0.07)), W + V((-0.07, -0.15, -0.27))
    return fingers, (tb, tt)


def linv(a, b, n):
    return list(np.linspace(a, b, n))


def plate_gauntlet(bvh, p, glove, cuff_flare, runes=False, claws=False, crystal=False, strap=None):
    """First-person hero piece (seen every frame): a leather glove with articulated plate over it.
    Cuff -> hand plate -> ridged knuckle plate -> three overlapping lames per finger (two on the thumb), riveted."""
    Wr, T = J["wrist"], J["tip"]
    shell(bvh, p, glove, axial(Wr, T, lambda u, v: -0.10 + 0.62 * u, theta=lambda u, v: v * 360), linv(0, 1, 10), linv(0, 1, 25)[:-1],
          gap=0.006, thick=0.012, closed=True, rim=0.0, smooth=3)
    cf = shell(bvh, p, "metal", axial(Wr, T, lambda u, v: -0.42 + 0.47 * u, theta=lambda u, v: v * 360), dense(7), linv(0, 1, 29)[:-1],
               gap=0.03, thick=0.04, closed=True, rim=0.02, smooth=4, grow=lambda u, v: cuff_flare * (1 - u) ** 1.6)
    if runes:
        cf.strip(p.bm, 0.40, 0.55, 35 / 360, 145 / 360, 0.003, 0.006, nu=4, nv=20, mat=p.m("rune"), uv_layer=p.uv)
    for th in range(15, 360, 45):
        q, n, _, _ = cf.at(0.12, th / 360)
        AL.rivet(p.bm, q, n, r=0.016, h=0.010, mat=p.m("trim"))
    hb = shell(bvh, p, "metal", axial(Wr, T, lambda u, v: 0.02 + 0.48 * u, theta=lambda u, v: 22 + 146 * v), dense(6), linv(0, 1, 17),
               gap=0.024, thick=0.032, rim=0.016, smooth=3, shape=lambda u, v: 0.012 * gauss(v - 0.5, 0.15))
    for v in (0.12, 0.88):
        for uu in (0.25, 0.75):
            q, n, _, _ = hb.at(uu, v)
            AL.rivet(p.bm, q, n, r=0.014, h=0.009, mat=p.m("trim"))
    kn = shell(bvh, p, "metal", axial(Wr, T, lambda u, v: 0.45 + 0.15 * u, theta=lambda u, v: 18 + 154 * v), dense(3), linv(0, 1, 21),
               gap=0.038, thick=0.03, rim=0.014, smooth=3, shape=lambda u, v: 0.016 * max(0.0, math.cos(v * 4 * 2 * math.pi)))
    for v in (0.06, 0.94):
        q, n, _, _ = kn.at(0.5, v)
        AL.rivet(p.bm, q, n, r=0.015, h=0.010, mat=p.m("trim"))
    fingers, thumb = hand_lines()
    for k, (a, b) in enumerate(fingers + [thumb]):
        segs = ((0.0, 0.36), (0.34, 0.68), (0.66, 0.97)) if k < 4 else ((0.05, 0.5), (0.47, 0.95))
        for (t0, t1) in segs:
            shell(bvh, p, "metal", axial(a, b, (lambda t0, t1: lambda u, v: t0 + (t1 - t0) * u)(t0, t1), front=V((1, 0, 0)), theta=lambda u, v: v * 360),
                  linv(0, 1, 5), linv(0, 1, 11)[:-1], gap=0.008, thick=0.016, closed=True, rim=0.006, smooth=2,
                  grow=lambda u, v: 0.008 * (1 - u))
        tipp = a + (b - a) * 0.97
        dd = (b - a).normalized()
        if claws:
            AL.horn(p.bm, tipp - dd * 0.03, tipp + dd * 0.04, tipp + dd * 0.09 + V((-0.03, 0, 0)), 0.026, seg=8, rings=8, mat=p.m("trim"))
        else:  # rounded fingertip cap
            AL.lathe(p.bm, tipp - dd * 0.025, dd, [(0.034, 0.0), (0.033, 0.02), (0.026, 0.04), (0.012, 0.052), (0.0, 0.055)], seg=10,
                     mat=p.m("metal"), ref=V((1, 0, 0)))
    if strap:  # wrist strap with a square iron buckle, over the glove under the cuff flare
        st = shell(bvh, p, strap, axial(Wr, T, lambda u, v: -0.02 + 0.07 * u, theta=lambda u, v: v * 360), linv(0, 1, 4), linv(0, 1, 25)[:-1],
                   gap=0.02, thick=0.012, closed=True, rim=0.003, smooth=3)
        q, n, _, _ = st.at(0.5, 0.25)
        AL.lathe(p.bm, q, n, [(0.034, 0.0), (0.034, 0.012), (0.022, 0.012), (0.022, 0.0)], seg=4, mat=p.m("trim"), ref=V((0, 0, 1)), smooth=False)
    if crystal:
        q, n, _, _ = hb.at(0.45, 0.5)
        AL.lathe(p.bm, q - n * 0.005, n, [(0.05, -0.01), (0.055, 0.015), (0.045, 0.025)], seg=12, mat=p.m("trim"))
        AL.crystal(p.bm, q, n * 0.6 + (T - Wr).normalized() * -0.2, 0.16, 0.035, sides=5, seed=300, mat=p.m("crystal"), sink=0.03)



# ------------------------------------------------------------------------------------------------ VOIDCRYSTAL KNIGHT
def voidcrystal(body, rig, bvh):
    coll = AL.collection("Voidcrystal")
    rune = AL.rune_image("VC_Runes", seed=11)
    mats = {
        "metal": AL.mat_metal("VC_Metal", (0.30, 0.29, 0.345), (0.66, 0.65, 0.71), 0.32, 0.20, tint_cavity=(0.025, 0.02, 0.035), aniso=0.55, pit=0.5),
        "trim": AL.mat_metal("VC_Trim", (0.40, 0.38, 0.45), (0.76, 0.75, 0.80), 0.26, 0.16, tint_cavity=(0.03, 0.02, 0.04), pit=0.4),
        "crystal": AL.mat_crystal("VC_Crystal", (0.42, 0.12, 0.95), (0.50, 0.14, 1.0), 1.0),
        "glow": AL.mat_glow("VC_Glow", (1.0, 0.10, 0.62), 7.0),
        "rune": AL.mat_rune("VC_Rune", rune, (0.025, 0.022, 0.035), (0.62, 0.22, 1.0), 4.0),
        "leather": AL.mat_leather("VC_Leather", (0.030, 0.024, 0.028), (0.10, 0.085, 0.09)),
        "cloth": AL.mat_cloth("VC_Cloth", (0.035, 0.028, 0.045)),
    }
    out = []
    out.append(arming_suit(body, coll, rig, {"cloth": mats["cloth"]}))
    MK = ["metal", "trim", "crystal", "glow", "rune", "leather"]

    # ---- helm (Head)
    p = Piece("Helm", "Head", MK)
    hs = helm_shell(bvh, p, "metal", slit_mat="glow")
    for side in (1, -1):
        th = 82 if side > 0 else 278
        base, n, _, _ = hs.at(0.47, th / 360.0)
        out_dir = V((side, 0, 0))
        AL.horn(p.bm, base - n * 0.03, base + out_dir * 0.34 + V((0, 0.02, 0.05)),
                base + out_dir * 0.42 + V((0, -0.12, 0.62)), 0.088, seg=12, rings=22, mat=p.m("metal"), ridges=0.07)
        AL.lathe(p.bm, base + n * 0.005, n, [(0.125, -0.02), (0.13, 0.02), (0.11, 0.045), (0.095, 0.05)], seg=14, mat=p.m("trim"))
    top, n, _, _ = hs.at(0.0, 0.0)
    AL.horn(p.bm, top - n * 0.03, top + n * 0.10 + V((0, -0.02, 0)), top + n * 0.24 + V((0, 0.05, 0)), 0.05, mat=p.m("trim"))
    hs.strip(p.bm, 0.86, 0.91, 70 / 360, 290 / 360, 0.003, 0.006, nu=4, nv=60, mat=p.m("rune"), uv_layer=p.uv)
    for th in range(64, 300, 18):
        q, n, _, _ = hs.at(0.95, th / 360.0)
        AL.rivet(p.bm, q, n, r=0.022, h=0.014, mat=p.m("trim"))
    out.append(make(p, mats, coll, rig, subd=0, sharp=50))

    # ---- chest (UpperTorso): breastplate + 3 chevron lames + backplate + gorget, gem, rune inlay
    def breast_t(u, v):
        th = (v - 0.5) * 2 * (98 - 34 * AL.smoothstep(0.55, 1.0, u))
        ztop = 4.84 - 0.10 * gauss(th, 35)
        return zt(3.92 + (ztop - 3.92) * u)

    def breast_th(u, v):
        return (v - 0.5) * 2 * (98 - 34 * AL.smoothstep(0.55, 1.0, u))

    p = Piece("Chest", "UpperTorso", MK)
    br = shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, breast_t, theta=breast_th), dense(12), linv(0, 1, 33),
               gap=0.05, thick=0.045, rim=0.024, smooth=5, grow=flare(0.05),
               shape=lambda u, v: 0.035 * gauss(breast_th(u, v), 8) + 0.02 * gauss(breast_th(u, v), 30) * AL.smoothstep(0.3, 0.7, u))
    for k in range(3):
        zb = 3.50 + k * 0.15
        lt = (lambda zb: (lambda u, v: zt(zb - 0.07 * (1 - min(1.0, abs((v - 0.5) * 200) / 70.0)) + 0.24 * u)))(zb)
        shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, lt, theta=lambda u, v: (v - 0.5) * 200), dense(5), linv(0, 1, 29),
              gap=0.045, thick=0.035, rim=0.02, smooth=5, grow=flare(0.045),
              shape=lambda u, v: 0.02 * gauss((v - 0.5) * 200, 8))

    def back_t(u, v):
        return zt(3.52 + (4.88 - 3.52) * u)

    def back_th(u, v):
        return 180 + (v - 0.5) * 2 * (82 - 24 * AL.smoothstep(0.6, 1.0, u))

    bk = shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, back_t, theta=back_th), dense(14), linv(0, 1, 29),
               gap=0.05, thick=0.045, rim=0.024, smooth=5, grow=flare(0.03),
               shape=lambda u, v: 0.025 * gauss(back_th(u, v) - 180, 6))
    NA, NB = V((0, 0.07, 4.70)), V((0, 0.05, 5.10))
    shell(bvh, p, "metal", axial(NA, NB, lambda u, v: 0.72 * u, theta=lambda u, v: v * 360), dense(5), linv(0, 1, 33)[:-1],
          gap=0.05, thick=0.04, closed=True, rim=0.02, smooth=4, grow=lambda u, v: 0.11 * (1 - u) ** 2)
    q, n, _, _ = br.at(0.55, 0.5)
    # diamond bezel + tall magenta gem, the reference's chest focal point
    AL.lathe(p.bm, q - n * 0.01, n, [(0.21, -0.01), (0.235, 0.025), (0.22, 0.045), (0.18, 0.05), (0.155, 0.035)], seg=4, mat=p.m("trim"),
             ref=V((0, 0, 1)), smooth=False)
    AL.gem(p.bm, q + n * 0.02, n, 0.11, 0.19, 0.09, mat=p.m("glow"), ref=V((0, 0, 1)), sides=4)
    br.strip(p.bm, 0.80, 0.88, 0.16, 0.84, 0.003, 0.007, nu=4, nv=44, mat=p.m("rune"), uv_layer=p.uv)
    for v in linv(0.08, 0.92, 9):
        q, n, _, _ = br.at(0.965, v)
        AL.rivet(p.bm, q, n, r=0.022, h=0.014, mat=p.m("trim"))
    # side straps hiding the breast/back seam
    for side in (1, -1):
        for zz in (3.75, 4.15):
            q = V((side * 0.50, 0.06, zz))
            AL.lathe(p.bm, q, V((side, 0, 0)), [(0.05, 0.0), (0.05, 0.03)], seg=4, mat=p.m("leather"), ref=V((0, 0, 1)))
    out.append(make(p, mats, coll, rig, subd=1))

    # ---- back crystal fan (UpperTorso)
    p = Piece("BackCrystals", "UpperTorso", MK)
    fan = [(-68, 1.35, 0.11), (-48, 1.85, 0.13), (-28, 2.25, 0.15), (-10, 2.5, 0.16), (10, 2.45, 0.16), (28, 2.2, 0.15),
           (48, 1.8, 0.13), (68, 1.3, 0.11), (-84, 0.95, 0.09), (84, 0.95, 0.09)]
    for k, (ang, ln, r) in enumerate(fan):
        a = math.radians(ang)
        d = V((math.sin(a), 0.42, math.cos(a))).normalized()
        q, n, _, _ = bk.at(0.82 - 0.12 * abs(ang) / 84, 0.5 + ang / 200)
        AL.crystal(p.bm, q - n * 0.02, d, ln, r, sides=6, seed=100 + k, mat=p.m("crystal"), sink=0.10)
    q, n, _, _ = bk.at(0.74, 0.5)
    AL.lathe(p.bm, q, n, [(0.20, -0.02), (0.21, 0.03), (0.17, 0.07), (0.12, 0.08)], seg=8, mat=p.m("trim"), smooth=False)
    out.append(make(p, mats, coll, rig, subd=0))

    # ---- pauldron + rerebrace (LeftUpperArm), with crystals
    S, E, Wr = J["shoulder"], J["elbow"], J["wrist"]
    p = Piece("PauldronL", "LeftUpperArm", MK)
    P0 = S + V((0.03, 0.0, 0.06))

    def pphimax(th):
        return 58 + 47 * (0.5 + 0.5 * math.sin(math.radians(th)))

    up = V((0.35, 0, 1)).normalized()
    f = (V((0, -1, 0)) - up * V((0, -1, 0)).dot(up)).normalized()
    sx = up.cross(f).normalized()
    sx = sx if sx.x > 0 else -sx

    def pdir(u, v):
        th = v * 360
        ph = math.radians(5 + (pphimax(th) - 5) * u)
        t = math.radians(th)
        return (up * math.cos(ph) + (f * math.cos(t) + sx * math.sin(t)) * math.sin(ph)).normalized()

    dome = Shell(bvh, lambda u, v: P0, pdir, dense(12), linv(0, 1, 37)[:-1], gap=0.15, thick=0.06, closed_v=True, rim=0.034, smooth=5,
                 shape=lambda u, v: 0.02 * gauss(u - 0.55, 0.05))
    dome.mesh(p.bm, p.m("metal"))
    for k, (t0, t1, gp) in enumerate(((0.06, 0.30, 0.13), (0.24, 0.48, 0.10))):
        shell(bvh, p, "metal", axial(S, E, (lambda a, b: lambda u, v: a + (b - a) * (1 - u))(t0, t1), theta=lambda u, v: -60 + 300 * v),
              dense(4), linv(0, 1, 25), gap=gp, thick=0.04, rim=0.02, smooth=4, grow=flare(0.035))
    shell(bvh, p, "metal", axial(S, E, lambda u, v: 0.46 + 0.42 * u, theta=lambda u, v: v * 360), dense(6), linv(0, 1, 25)[:-1],
          gap=0.03, thick=0.035, closed=True, rim=0.016, smooth=4, shape=lambda u, v: 0.015 * gauss((v * 360) - 90, 12))
    dome.strip(p.bm, 0.62, 0.72, 25 / 360, 155 / 360, 0.003, 0.006, nu=4, nv=30, mat=p.m("rune"), uv_layer=p.uv)
    for th in range(0, 360, 24):
        q, n, _, _ = dome.at(0.94, th / 360)
        AL.rivet(p.bm, q, n, r=0.024, h=0.016, mat=p.m("trim"))
    q, n, _, _ = dome.at(0.0, 0.0)
    AL.lathe(p.bm, q - n * 0.01, n, [(0.07, 0), (0.075, 0.03), (0.05, 0.05), (0.0, 0.06)], seg=12, mat=p.m("trim"))
    # spikes fan up and OUT from the shoulder like the reference (outward ones read from the front, upright ones from the back)
    for k, (th, uu, dirv, ln, r) in enumerate(((95, 0.30, (0.9, 0.15, 0.75), 1.25, 0.10), (140, 0.28, (0.55, 0.55, 1.0), 1.55, 0.115),
                                               (178, 0.33, (0.15, 0.65, 1.0), 1.15, 0.09), (60, 0.40, (1.0, -0.25, 0.30), 0.95, 0.08),
                                               (110, 0.55, (1.0, 0.25, 0.05), 0.85, 0.075), (80, 0.62, (1.0, -0.05, -0.25), 0.55, 0.06))):
        q, n, _, _ = dome.at(uu, th / 360)
        AL.crystal(p.bm, q - n * 0.02, V(dirv), ln, r, sides=6, seed=200 + k, mat=p.m("crystal"), sink=0.09)
    pl = make(p, mats, coll, rig, subd=0, sharp=55)
    out += [pl, mirror_obj(pl, coll, rig)]

    # ---- vambrace + couter (LeftLowerArm)
    p = Piece("VambraceL", "LeftLowerArm", MK)
    c0 = E + V((0.0, 0.05, 0.0))
    shell(bvh, p, "metal", spherical(c0, up=V((0.3, 1, -0.05)), front=V((0, 0, 1)), phi_of_u=lambda u: 4 + 70 * u, theta_of_v=lambda v: v * 360),
          dense(7), linv(0, 1, 25)[:-1], gap=0.055, thick=0.045, closed=True, rim=0.022, smooth=4)
    vb = shell(bvh, p, "metal", axial(E, Wr, lambda u, v: 0.13 + 0.75 * u, theta=lambda u, v: v * 360), dense(9), linv(0, 1, 29)[:-1],
               gap=0.032, thick=0.038, closed=True, rim=0.018, smooth=4, grow=lambda u, v: 0.025 * AL.smoothstep(0.7, 1.0, u),
               shape=lambda u, v: 0.02 * gauss((v * 360) - 90, 10))
    vb.strip(p.bm, 0.30, 0.42, 30 / 360, 150 / 360, 0.003, 0.006, nu=4, nv=24, mat=p.m("rune"), uv_layer=p.uv)
    for th in (20, 160):
        for uu in (0.2, 0.8):
            q, n, _, _ = vb.at(uu, th / 360)
            AL.rivet(p.bm, q, n, r=0.02, h=0.012, mat=p.m("trim"))
    vl = make(p, mats, coll, rig, subd=1)
    out += [vl, mirror_obj(vl, coll, rig)]

    # ---- gauntlet (LeftHand): leather glove, flared rune cuff, hand + knuckle plates, articulated finger lames, claws, gem
    p = Piece("GauntletL", "LeftHand", MK)
    plate_gauntlet(bvh, p, glove="leather", cuff_flare=0.10, runes=True, claws=True, crystal=True)
    gl = make(p, mats, coll, rig, subd=0, sharp=55)
    out += [gl, mirror_obj(gl, coll, rig)]

    # ---- belt, fauld with crystal claws, culet (LowerTorso)
    p = Piece("Belt", "LowerTorso", MK)
    bt = shell(bvh, p, "leather", axial(TORSO_A, TORSO_B, lambda u, v: zt(3.30 + 0.15 * u), theta=lambda u, v: v * 360),
               linv(0, 1, 6), linv(0, 1, 49)[:-1], gap=0.075, thick=0.03, closed=True, rim=0.008, smooth=5)
    for k, (zb, gp) in enumerate(((3.08, 0.085), (2.92, 0.07))):
        lm = shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, (lambda zb: lambda u, v: zt(zb + 0.25 * u))(zb), theta=lambda u, v: (v - 0.5) * 124),
                   dense(5), linv(0, 1, 23), gap=gp, thick=0.038, rim=0.02, smooth=5, grow=flare(0.05))
        if k == 1:
            fauld = lm
    shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, lambda u, v: zt(2.98 + 0.32 * u), theta=lambda u, v: 180 + (v - 0.5) * 110),
          dense(6), linv(0, 1, 21), gap=0.08, thick=0.038, rim=0.02, smooth=5, grow=flare(0.05))
    q, n, _, _ = bt.at(0.5, 0.0)
    AL.lathe(p.bm, q - n * 0.01, n, [(0.09, -0.01), (0.10, 0.02), (0.085, 0.035), (0.07, 0.03)], seg=6, mat=p.m("trim"), smooth=False)
    AL.gem(p.bm, q + n * 0.02, n, 0.05, 0.07, 0.06, mat=p.m("glow"), ref=V((0, 0, 1)))
    for v in linv(0.06, 0.94, 16):
        if abs(v - 0.5) > 0.03:
            q, n, _, _ = bt.at(0.5, v)
            AL.rivet(p.bm, q, n, r=0.018, h=0.012, mat=p.m("trim"))
    for k, (th, ln, r) in enumerate(((-34, 0.52, 0.06), (-17, 0.66, 0.068), (0, 0.80, 0.078), (17, 0.66, 0.068), (34, 0.52, 0.06))):
        q, n, _, _ = fauld.at(0.25, 0.5 + th / 124)
        AL.crystal(p.bm, q - n * 0.01, V((n.x * 0.35, -0.25, -1.0)), ln, r, sides=6, seed=400 + k, mat=p.m("crystal"), sink=0.08)
    out.append(make(p, mats, coll, rig, subd=1))

    # ---- tasset (LeftUpperLeg), cuisse (LeftUpperLeg)
    H, K, A = J["hip"], J["knee"], J["ankle"]
    p = Piece("TassetL", "LeftUpperLeg", MK)
    ts = []
    for k, (t0, t1, gp) in enumerate(((-0.06, 0.20, 0.085), (0.15, 0.42, 0.065))):
        ts.append(shell(bvh, p, "metal", axial(H, K, (lambda t0, t1: lambda u, v: t1 - (t1 - t0) * u)(t0, t1), theta=lambda u, v: -45 + 165 * v),
                        dense(5), linv(0, 1, 19), gap=gp, thick=0.038, rim=0.02, smooth=5,
                        grow=lambda u, v: 0.04 * AL.smoothstep(0.6, 1.0, u)))
    ts[1].strip(p.bm, 0.40, 0.60, 0.25, 0.75, 0.003, 0.006, nu=4, nv=14, mat=p.m("rune"), uv_layer=p.uv)
    q, n, _, _ = ts[0].at(0.45, 0.5)
    AL.gem(p.bm, q, n, 0.035, 0.05, 0.05, mat=p.m("glow"), ref=V((0, 0, 1)))
    tl = make(p, mats, coll, rig, subd=1)
    out += [tl, mirror_obj(tl, coll, rig)]
    p = Piece("CuisseL", "LeftUpperLeg", MK)
    cu = shell(bvh, p, "metal", axial(H, K, lambda u, v: 0.38 + 0.52 * u, theta=lambda u, v: -115 + 230 * v), dense(9), linv(0, 1, 25),
               gap=0.035, thick=0.04, rim=0.02, smooth=5, shape=lambda u, v: 0.02 * gauss((v - 0.5) * 230, 9))
    for v in (0.1, 0.9):
        for uu in (0.25, 0.75):
            q, n, _, _ = cu.at(uu, v)
            AL.rivet(p.bm, q, n, r=0.02, h=0.012, mat=p.m("trim"))
    cl = make(p, mats, coll, rig, subd=1)
    out += [cl, mirror_obj(cl, coll, rig)]

    # ---- greave + poleyn (LeftLowerLeg)
    p = Piece("GreaveL", "LeftLowerLeg", MK)
    kc = shell(bvh, p, "metal", spherical(K + V((0, -0.03, 0.02)), up=V((0.15, -1, 0.1)), front=V((0, 0, 1)), phi_of_u=lambda u: 4 + 72 * u,
                                          theta_of_v=lambda v: v * 360), dense(7), linv(0, 1, 25)[:-1], gap=0.05, thick=0.045, closed=True, rim=0.024, smooth=4, outlier=1.3)
    q, n, _, _ = kc.at(0.0, 0.0)
    AL.horn(p.bm, q - n * 0.03, q + n * 0.08, q + n * 0.17 + V((0, 0, 0.03)), 0.045, mat=p.m("trim"))
    gr = shell(bvh, p, "metal", axial(K, A, lambda u, v: 0.13 + 0.77 * u, theta=lambda u, v: v * 360), dense(11), linv(0, 1, 29)[:-1],
               gap=0.035, thick=0.04, closed=True, rim=0.02, smooth=5, shape=lambda u, v: 0.03 * gauss(((v * 360 + 180) % 360) - 180, 8))
    gr.strip(p.bm, 0.30, 0.40, -0.12, 0.12, 0.003, 0.006, nu=4, nv=16, mat=p.m("rune"), uv_layer=p.uv)
    gv = make(p, mats, coll, rig, subd=1)
    out += [gv, mirror_obj(gv, coll, rig)]

    # ---- sabaton (LeftFoot)
    out += sabaton(bvh, coll, rig, mats, MK, "metal", "trim", lames=3, pointed=True)

    # ---- halo rings (Head, float) + floating shards (UpperTorso, float)
    p = Piece("HaloA", "Head", MK)
    c = V((0, 0.05, 6.22))
    AL.band_ring(p.bm, c, (Matrix.Rotation(math.radians(-24), 3, "X") @ Matrix.Rotation(math.radians(14), 3, "Y")) @ V((0, 0, 1)),
                 0.66, 0.13, 0.045, mat=p.m("rune"), uv_layer=p.uv, glyph_h=0.13)
    ha = make(p, mats, coll, rig, subd=0)
    p = Piece("HaloB", "Head", MK)
    AL.band_ring(p.bm, c + V((0, 0, 0.05)), (Matrix.Rotation(math.radians(22), 3, "X") @ Matrix.Rotation(math.radians(-18), 3, "Y")) @ V((0, 0, 1)),
                 0.74, 0.12, 0.04, mat=p.m("rune"), uv_layer=p.uv, glyph_h=0.12)
    hb2 = make(p, mats, coll, rig, subd=0)
    out += [ha, hb2]
    p = Piece("Shards", "UpperTorso", MK)
    rnd = random.Random(5)
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(1.35, 2.1)
        z = rnd.uniform(2.6, 6.4)
        pos = V((math.cos(a) * rr, math.sin(a) * rr * 0.8 + 0.2, z))
        d = V((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 1))
        AL.crystal(p.bm, pos, d, rnd.uniform(0.2, 0.34), rnd.uniform(0.035, 0.05), sides=5, seed=500 + k, mat=p.m("crystal"), sink=0.0)
    out.append(make(p, mats, coll, rig, subd=0))
    return coll, out


def sabaton(bvh, coll, rig, mats, MK, metal, trim, lames=3, pointed=True, leather_boot=False):
    K, A = J["knee"], J["ankle"]
    p = Piece("SabatonL", "LeftFoot", MK)
    FA, FB = V((A.x, 0.22, 0.12)), V((A.x + 0.03, -0.64, 0.07))
    up = V((0, 0, 1))
    if leather_boot:
        shell(bvh, p, "leather", axial(K, A, lambda u, v: 0.62 + 0.44 * u, theta=lambda u, v: v * 360), linv(0, 1, 9), linv(0, 1, 25)[:-1],
              gap=0.03, thick=0.03, closed=True, rim=0.012, smooth=4)
        shell(bvh, p, "leather", axial(FA, FB, lambda u, v: 0.02 + 0.93 * u, front=up, theta=lambda u, v: v * 360), linv(0, 1, 12), linv(0, 1, 21)[:-1],
              gap=0.028, thick=0.03, closed=True, rim=0.01, smooth=4)
        shell(bvh, p, "leather", spherical(FB + V((0, 0.17, 0.0)), up=V((0.04, -1, 0.1)), front=up, phi_of_u=lambda u: 4 + 86 * u,
                                           theta_of_v=lambda v: v * 360), linv(0, 1, 7), linv(0, 1, 17)[:-1], gap=0.03, thick=0.03, closed=True, rim=0.01, smooth=3)
        cap = shell(bvh, p, metal, axial(FA, FB, lambda u, v: 0.70 + 0.24 * u, front=up, theta=lambda u, v: -80 + 160 * v), dense(4), linv(0, 1, 15),
                    gap=0.065, thick=0.035, rim=0.016, smooth=3)
    else:
        shell(bvh, p, metal, axial(K, A, lambda u, v: 0.86 + 0.16 * u, theta=lambda u, v: v * 360), dense(3), linv(0, 1, 25)[:-1],
              gap=0.085, thick=0.035, closed=True, rim=0.018, smooth=4, grow=flare(0.03))
        for k in range(lames):
            t0 = 0.24 + k * 0.155
            shell(bvh, p, metal, axial(FA, FB, (lambda t0: lambda u, v: t0 + 0.20 * u)(t0), front=up, theta=lambda u, v: -102 + 204 * v),
                  dense(3), linv(0, 1, 19), gap=0.03 + 0.006 * (lames - k), thick=0.032, rim=0.016, smooth=4)
        shell(bvh, p, metal, spherical(FB + V((-0.005, 0.20, 0.0)), up=V((0.04, -1, 0.12)), front=up, phi_of_u=lambda u: 4 + 96 * u,
                                       theta_of_v=lambda v: -100 + 200 * v), dense(5), linv(0, 1, 17), gap=0.03, thick=0.035, rim=0.016, smooth=3)
        shell(bvh, p, metal, spherical(V((A.x, 0.17, 0.11)), up=V((0, 1, 0.25)), front=up, phi_of_u=lambda u: 4 + 80 * u,
                                       theta_of_v=lambda v: v * 360), dense(4), linv(0, 1, 17)[:-1], gap=0.03, thick=0.035, closed=True, rim=0.016, smooth=3)
        if pointed:
            tp = FB + V((0.0, 0.02, 0.02))
            AL.horn(p.bm, tp + V((0, 0.10, 0.0)), tp + V((0, -0.02, 0.0)), tp + V((0, -0.10, 0.03)), 0.05, mat=p.m(trim))
    # sole
    s = p.bm
    vs = []
    for (x, y) in ((-0.13, 0.27), (0.13, 0.27), (0.15, -0.30), (0.10, -0.66), (-0.08, -0.66), (-0.14, -0.30)):
        vs.append((A.x + x + 0.02, y))
    bot = [s.verts.new((x, y, 0.0)) for x, y in vs]
    topv = [s.verts.new((x, y, 0.05)) for x, y in vs]
    f = s.faces.new(list(reversed(bot)))
    f.material_index = p.m("leather")
    f = s.faces.new(topv)
    f.material_index = p.m("leather")
    for i in range(len(vs)):
        f = s.faces.new((bot[i], bot[(i + 1) % len(vs)], topv[(i + 1) % len(vs)], topv[i]))
        f.material_index = p.m("leather")
    sb = make(p, mats, coll, rig, subd=1)
    return [sb, mirror_obj(sb, coll, rig)]


# ------------------------------------------------------------------------------------------------ IRONBOUND (starter)
def ironbound(body, rig, bvh):
    coll = AL.collection("Ironbound")
    mats = {
        "metal": AL.mat_metal("IB_Iron", (0.36, 0.35, 0.34), (0.62, 0.61, 0.59), 0.50, 0.30, rust=(0.21, 0.10, 0.045), scratch=0.35,
                              tint_cavity=(0.03, 0.02, 0.015)),
        "trim": AL.mat_metal("IB_Rivet", (0.40, 0.38, 0.35), (0.64, 0.62, 0.58), 0.42, 0.26, rust=(0.21, 0.10, 0.045)),
        "leather": AL.mat_leather("IB_Leather", (0.072, 0.050, 0.030), (0.15, 0.105, 0.065)),
        "dark": AL.mat_leather("IB_DarkLeather", (0.045, 0.030, 0.020), (0.12, 0.08, 0.055)),
        "mail": mat_mail("IB_Mail"),
        "gambeson": AL.mat_cloth("IB_Gambeson", (0.105, 0.095, 0.078), quilt=0.6, quilt_scale=9.0),
        "trousers": AL.mat_cloth("IB_Trousers", (0.075, 0.06, 0.045)),
        "slit": AL.mat_glow("IB_Slit", (0.0, 0.0, 0.0), 0.0),
    }
    out = []
    out.append(arming_suit(body, coll, rig, {"gambeson": mats["gambeson"], "trousers": mats["trousers"]}, split_legs=True))
    MK = ["metal", "trim", "leather", "dark", "mail", "slit"]

    # helm: plain closed bascinet, eye slit only, breaths, mail aventail
    p = Piece("Helm", "Head", MK)
    hs = helm_shell(bvh, p, "metal", slit_mat="slit", crest=0.015, keel=0.012, vslot=False, top=0.49)
    for side in (1, -1):
        for k in range(3):
            for j in range(2):
                th = (28 + j * 7) * side % 360
                q, n, _, _ = hs.at(0.66 + k * 0.035, th / 360)
                AL.lathe(p.bm, q + n * 0.004, -n, [(0.012, 0.0), (0.012, 0.03)], seg=6, mat=p.m("slit"))
    for th in range(0, 360, 20):
        q, n, _, _ = hs.at(0.96, th / 360)
        AL.rivet(p.bm, q, n, r=0.02, h=0.013, mat=p.m("trim"))
    NA, NB = V((0, 0.07, 4.74)), V((0, 0.04, 5.10))
    shell(bvh, p, "mail", axial(NA, NB, lambda u, v: u * 0.95, theta=lambda u, v: v * 360), linv(0, 1, 10), linv(0, 1, 41)[:-1],
          gap=0.04, thick=0.022, closed=True, rim=0.0, smooth=6, grow=lambda u, v: 0.07 * (1 - u) ** 1.7)
    out.append(make(p, mats, coll, rig, subd=0, sharp=50))

    # chest: plain breast + backplate, side straps
    p = Piece("Chest", "UpperTorso", MK)

    def breast_th(u, v):
        return (v - 0.5) * 2 * (98 - 34 * AL.smoothstep(0.55, 1.0, u))

    br = shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, lambda u, v: zt(3.58 + (4.80 - 0.08 * gauss(breast_th(u, v), 35) - 3.58) * u),
                                      theta=breast_th), dense(13), linv(0, 1, 31), gap=0.05, thick=0.04, rim=0.02, smooth=6,
               shape=lambda u, v: 0.014 * gauss(breast_th(u, v), 7), grow=flare(0.035))
    bk = shell(bvh, p, "metal", axial(TORSO_A, TORSO_B, lambda u, v: zt(3.60 + 1.24 * u),
                                      theta=lambda u, v: 180 + (v - 0.5) * 2 * (80 - 24 * AL.smoothstep(0.6, 1.0, u))),
               dense(12), linv(0, 1, 27), gap=0.05, thick=0.04, rim=0.02, smooth=6)
    for side in (1, -1):
        for zz in (3.82, 4.22):
            q = V((side * 0.52, 0.06, zz))
            AL.lathe(p.bm, q, V((side, 0, 0)), [(0.055, 0.0), (0.055, 0.025)], seg=4, mat=p.m("leather"), ref=V((0, 0, 1)), smooth=False)
    for v in linv(0.1, 0.9, 7):
        q, n, _, _ = br.at(0.97, v)
        AL.rivet(p.bm, q, n, r=0.02, h=0.013, mat=p.m("trim"))
    out.append(make(p, mats, coll, rig, subd=1))

    # spaulder (LeftUpperArm): dome + one lame, leather strap
    S, E, Wr, T = J["shoulder"], J["elbow"], J["wrist"], J["tip"]
    p = Piece("PauldronL", "LeftUpperArm", MK)
    P0 = S + V((0.03, 0.0, 0.05))
    up = V((0.4, 0, 1)).normalized()
    f = (V((0, -1, 0)) - up * V((0, -1, 0)).dot(up)).normalized()
    sx = up.cross(f).normalized()
    sx = sx if sx.x > 0 else -sx

    def pdir(u, v):
        th = v * 360
        ph = math.radians(5 + (52 + 38 * (0.5 + 0.5 * math.sin(math.radians(th))) - 5) * u)
        t = math.radians(th)
        return (up * math.cos(ph) + (f * math.cos(t) + sx * math.sin(t)) * math.sin(ph)).normalized()

    dome = Shell(bvh, lambda u, v: P0, pdir, dense(10), linv(0, 1, 33)[:-1], gap=0.06, thick=0.04, closed_v=True, rim=0.02, smooth=5)
    dome.mesh(p.bm, p.m("metal"))
    shell(bvh, p, "metal", axial(S, E, lambda u, v: 0.30 - 0.22 * u, theta=lambda u, v: -55 + 290 * v), dense(4), linv(0, 1, 23),
          gap=0.06, thick=0.035, rim=0.016, smooth=4, grow=flare(0.03))
    for th in range(10, 360, 40):
        q, n, _, _ = dome.at(0.92, th / 360)
        AL.rivet(p.bm, q, n, r=0.02, h=0.013, mat=p.m("trim"))
    q, n, _, _ = dome.at(0.0, 0.0)
    AL.rivet(p.bm, q, n, r=0.045, h=0.025, mat=p.m("trim"))
    dome.strip(p.bm, 0.20, 0.30, -0.06, 0.56, 0.002, 0.012, nu=3, nv=24, mat=p.m("leather"), uv_layer=p.uv)
    pl = make(p, mats, coll, rig, subd=0, sharp=55)
    out += [pl, mirror_obj(pl, coll, rig)]

    # leather bracer (LeftLowerArm)
    p = Piece("VambraceL", "LeftLowerArm", MK)
    vb = shell(bvh, p, "leather", axial(E, Wr, lambda u, v: 0.22 + 0.66 * u, theta=lambda u, v: v * 360), linv(0, 1, 10), linv(0, 1, 25)[:-1],
               gap=0.024, thick=0.028, closed=True, rim=0.008, smooth=4)
    for uu in (0.2, 0.5, 0.8):
        q, n, _, _ = vb.at(uu, 90 / 360)
        AL.rivet(p.bm, q, n, r=0.022, h=0.013, mat=p.m("trim"))
    for uu in (0.15, 0.85):
        vb.strip(p.bm, uu - 0.04, uu + 0.04, 0.0, 0.999, 0.001, 0.008, nu=3, nv=24, mat=p.m("dark"), uv_layer=p.uv)
    vl = make(p, mats, coll, rig, subd=1)
    out += [vl, mirror_obj(vl, coll, rig)]

    # articulated iron gauntlet over a leather glove: cuff, hand plate, ridged knuckle plate, finger lames, wrist strap
    p = Piece("GauntletL", "LeftHand", MK)
    plate_gauntlet(bvh, p, glove="dark", cuff_flare=0.065, strap="leather")
    gl = make(p, mats, coll, rig, subd=0, sharp=55)
    out += [gl, mirror_obj(gl, coll, rig)]

    # leather belt with iron buckle, a pouch (LowerTorso)
    p = Piece("Belt", "LowerTorso", MK)
    bt = shell(bvh, p, "leather", axial(TORSO_A, TORSO_B, lambda u, v: zt(3.36 + 0.14 * u), theta=lambda u, v: v * 360),
               linv(0, 1, 6), linv(0, 1, 49)[:-1], gap=0.06, thick=0.028, closed=True, rim=0.008, smooth=6)
    q, n, _, _ = bt.at(0.5, 0.0)
    AL.lathe(p.bm, q - n * 0.005, n, [(0.085, 0.0), (0.085, 0.022), (0.06, 0.022), (0.06, 0.0)], seg=4, mat=p.m("trim"),
             ref=V((0, 0, 1)), smooth=False)
    pq, pn, _, _ = bt.at(0.2, 0.36)
    pouch = bmesh.ops.create_cube(p.bm, size=1.0)["verts"]
    bmesh.ops.transform(p.bm, matrix=Matrix.Translation(pq + pn * 0.07 + V((0, 0, -0.13))) @ Matrix.Rotation(math.atan2(pn.y, pn.x), 4, "Z") @
                        Matrix.Diagonal((0.10, 0.22, 0.24, 1)), verts=pouch)
    for fc in {f for v in pouch for f in v.link_faces}:
        fc.material_index = p.m("leather")
    out.append(make(p, mats, coll, rig, subd=1))

    # one iron tasset per thigh (LeftUpperLeg)
    H, K, A = J["hip"], J["knee"], J["ankle"]
    p = Piece("TassetL", "LeftUpperLeg", MK)
    ta = shell(bvh, p, "metal", axial(H, K, lambda u, v: 0.30 - 0.36 * u, theta=lambda u, v: -35 + 140 * v), dense(6), linv(0, 1, 17),
               gap=0.07, thick=0.035, rim=0.018, smooth=5, grow=lambda u, v: 0.035 * AL.smoothstep(0.6, 1.0, u))
    for v in (0.25, 0.75):
        q, n, _, _ = ta.at(0.88, v)
        AL.rivet(p.bm, q, n, r=0.02, h=0.013, mat=p.m("trim"))
    tl = make(p, mats, coll, rig, subd=1)
    out += [tl, mirror_obj(tl, coll, rig)]

    # greave: front shin plate + knee cop (LeftLowerLeg)
    p = Piece("GreaveL", "LeftLowerLeg", MK)
    shell(bvh, p, "metal", spherical(K + V((0, -0.03, 0.02)), up=V((0.12, -1, 0.1)), front=V((0, 0, 1)), phi_of_u=lambda u: 4 + 62 * u,
                                     theta_of_v=lambda v: v * 360), dense(6), linv(0, 1, 23)[:-1], gap=0.045, thick=0.04, closed=True, rim=0.02, smooth=4)
    gr = shell(bvh, p, "metal", axial(K, A, lambda u, v: 0.14 + 0.52 * u, theta=lambda u, v: -88 + 176 * v), dense(9), linv(0, 1, 21),
               gap=0.06, thick=0.035, rim=0.018, smooth=5, shape=lambda u, v: 0.016 * gauss((v - 0.5) * 176, 8))
    for uu in (0.25, 0.75):
        gr.strip(p.bm, uu - 0.045, uu + 0.045, -0.06, 1.06, 0.0, 0.01, nu=3, nv=20, mat=p.m("dark"), uv_layer=p.uv)
    gv = make(p, mats, coll, rig, subd=1)
    out += [gv, mirror_obj(gv, coll, rig)]

    out += sabaton(bvh, coll, rig, mats, MK, "metal", "trim", leather_boot=True)
    return coll, out


def mat_mail(name):
    m = AL.new_mat(name)
    p = AL.principled(m)
    rest = AL.attr(m, "rest", -1000, 0).outputs["Vector"]
    vor = AL.N(m, "ShaderNodeTexVoronoi", -800, 0)
    AL.L(m, rest, vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 260
    vor.feature = "DISTANCE_TO_EDGE"
    ring = AL.maprange(m, vor.outputs["Distance"], 0.02, 0.12, 0, 1, -600, 0)
    col = AL.mixc(m, ring, (0.02, 0.02, 0.022), (0.30, 0.29, 0.28), -400, 0)
    AL.L(m, col, p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.42
    b = AL.N(m, "ShaderNodeBump", -400, -300)
    b.inputs["Strength"].default_value = 0.9
    AL.L(m, ring, b.inputs["Height"])
    AL.L(m, b.outputs[0], p.inputs["Normal"])
    return m


# ------------------------------------------------------------------------------------------------ entry points
def build_all(body, rig):
    bvh = AL.bvh_of(body)
    report = {}
    for fn in (ironbound, voidcrystal):
        coll, obs = fn(body, rig, bvh)
        report[coll.name] = {o.name: {"tris": AL.tris(o), "rides": o.get("rides")} for o in obs}
        print("@@", coll.name, "pieces", len(obs), "tris", sum(AL.tris(o) for o in obs))
        for o in obs:
            print("   ", o.name, AL.tris(o), o.get("rides"))
    with open(os.path.join(HERE, "parts_tris.json"), "w") as fh:
        json.dump(report, fh, indent=1)


def export_all():
    out = os.path.join(HERE, "export")
    os.makedirs(out, exist_ok=True)
    rig = bpy.data.objects["R15"]
    body = bpy.data.objects["Body"]
    parts = {"units": "1 unit = 1 stud. Blender Z up, avatar faces -Y, avatar LEFT = +X (Roblox avatar frame (X right, Y up, "
                      "faces -Z) = blender (-x, z, y)). Height 5.8 studs. Every armour piece is rigid-skinned to the one R15 "
                      "bone in 'rides' (weight 1.0); ArmingSuit and Body carry smooth weights.",
             "bones": {b.name: {"head": [round(x, 4) for x in b.head_local], "tail": [round(x, 4) for x in b.tail_local],
                                "parent": b.parent.name if b.parent else None} for b in rig.data.bones}, "sets": {}}
    for set_name, file_name in (("Voidcrystal", "Voidcrystal_Knight"), ("Ironbound", "Ironbound")):
        coll = bpy.data.collections[set_name]
        obs = [body] + [o for o in coll.objects if o.type == "MESH"]
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for o in obs + [rig]:
            o.hide_set(False)
            o.hide_viewport = False
            o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.fbx(filepath=os.path.join(out, file_name + ".fbx"), use_selection=True,
                                 object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, mesh_smooth_type="FACE",
                                 apply_scale_options="FBX_SCALE_ALL", use_armature_deform_only=True, bake_anim=False,
                                 use_mesh_modifiers=False, primary_bone_axis="Y", secondary_bone_axis="X")
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, file_name + ".glb"), use_selection=True, export_format="GLB",
                                  export_skins=True, export_animations=False, export_apply=False)
        info = {}
        for o in obs:
            bb = [o.matrix_world @ V(c) for c in o.bound_box]
            mn = [min(c[i] for c in bb) for i in range(3)]
            mx = [max(c[i] for c in bb) for i in range(3)]
            info[o.name] = {"rides": o.get("rides", "skinned"), "tris": AL.tris(o),
                            "materials": [m.name for m in o.data.materials],
                            "bbox_min": [round(x, 3) for x in mn], "bbox_max": [round(x, 3) for x in mx]}
        parts["sets"][file_name] = {"pieces": info, "tris_total": sum(v["tris"] for v in info.values())}
        print("@@ exported", file_name, parts["sets"][file_name]["tris_total"])
    with open(os.path.join(out, "parts.json"), "w") as fh:
        json.dump(parts, fh, indent=1)
