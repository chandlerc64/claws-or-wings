# helm_detail.py - Ironbound helm face pass, run on the FITTED helm (fit_blocky.fit() calls apply() last).
#
# Why post-fit: the souls bascinet's eye gap is a lifted-visor recess 0.05 deep. remap() squares the skull to the
# blocky head, and the recess ends up a hairline with a black back that disappears at icon size (Atlas, run 865:
# "the Ironbound helm reads as a blank rounded block"). Cutting it here works on the final shape, so what we
# measure is what ships.
#
# What it adds (Blender coords, the face looks -Y, head box y -0.581..0.581, z 4.187..5.369):
#   - a T visor cut THROUGH the shell: an eye slit across the old gap band + a breath slot down the centre
#   (the visor's own 2 x 2 breath holes stay as they are)
#   - a near-black matte backer (IB_Slit) 0.05 in front of the head box, so the cuts read as deep dark voids and
#     never show the Roblox head or face (dark fantasy: no glow, no eye glints)
#   - a riveted brow band (S_IB_IronOdd, 9 rivets) above the slit and a medial keel up the skull front, for a
#     sharper silhouette
# Everything stays inside the helm's old bounding box, so parts.json c/s (the swap_outfits fit) is unchanged.
#
#   standalone (on an already fitted file):
#   blender -b ArmorBlocky.blend --factory-startup --python-exit-code 1 -P helm_detail.py -- apply [save]
import os, sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import armor_lib as AL

HELM = "IB_Helm"
HEAD_FRONT = -0.581
# slit band = the old visor gap (outer surface recessed there between z 4.62 and 4.76)
SLIT = dict(x=(-0.60, 0.60), z=(4.58, 4.765))      # 0.185 tall: ~3 px on a 150 px waist-up icon
# the breath slot stops above the visor ridge tip (0, -1.016, 4.368): the helm's most forward point sets the bbox
TSLOT = dict(x=(-0.075, 0.075), z=(4.42, 4.60))
BACKER = dict(x=(-0.60, 0.60), z=(4.22, 4.80), y=HEAD_FRONT - 0.052, t=0.012)
# the band sits on the brow lip, the helm's most forward point (y -0.986 vs the bbox front -1.016): band + rivet
# heads must stay within those 0.03 so the bbox (and the swap fit) does not move
BAND = dict(z=(4.775, 4.86), x=(-0.70, 0.70), lift=0.0, thick=0.015)
# reinforced sill under the eye slit, split around the breath slot: the slit sits between two lit bands, which is
# what makes it read at icon size when the visor plate itself is in shadow (visor surface here y ~ -1.0, +0.012
# stays inside the bbox front -1.016)
SILL = dict(z=(4.528, 4.574), halves=((-0.62, -0.095), (0.095, 0.62)), lift=0.0, thick=0.012)
RIVETS = dict(z=4.818, n=9, r=0.026, h=0.012)
RIM_W = 0.035
MESH_TRIS = 19500          # bake_export packs Head pieces into ONE game mesh only while they fit this
MARGIN = 200
KEEL = dict(z=(4.90, 5.50), crest=0.026, half=0.08)    # low and broad: a ridge, not a crack


def bvh(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    bm.normal_update()
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def hit_front(T, x, z):
    h = T.ray_cast(V((x, -3.0, z)), V((0, 1, 0)))
    assert h[0] is not None, f"no helm surface at x {x} z {z}"
    return h[0], h[1]


def new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(bm, x, y, z):
    vs = [bm.verts.new((x[i & 1], y[(i >> 1) & 1], z[(i >> 2) & 1])) for i in range(8)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])


def open_cuts(helm, boxes, depth=-0.70):
    """bisect + delete every face (all layers) inside each box in front of y=depth; returns the worn rim count"""
    me = helm.data
    mw = helm.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(mw)
    for b in boxes:
        (x0, x1), (z0, z1) = b["x"], b["z"]
        planes = [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))]
        for co, no in planes:
            near = [f for f in bm.faces if all(v.co.y < depth + 0.1 and x0 - 0.12 < v.co.x < x1 + 0.12
                                                 and z0 - 0.12 < v.co.z < z1 + 0.12 for v in f.verts)]
            geom = list({e for f in near for e in f.edges}) + near + list({v for f in near for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
        eps = 1e-4
        dead = [f for f in bm.faces if (lambda c: x0 + eps < c.x < x1 - eps and z0 + eps < c.z < z1 - eps and c.y < depth)(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
    wear = bm.verts.layers.float.get("wear")
    cav = bm.verts.layers.float.get("cavity")
    rim = {v for e in bm.edges if e.is_boundary for v in e.verts if v.co.y < depth}
    # a pale worn lip frames the dark cut, so the slit has an outline even at icon size (the pipeline's edge-wear
    # look): full wear on the rim, fading out over RIM_W on the plate around it
    kd = KDTree(len(rim))
    for i, v in enumerate(rim):
        kd.insert(v.co, i)
    kd.balance()
    for v in bm.verts:
        if v.co.y > depth or not rim:
            continue
        _, _, d = kd.find(v.co)
        if d < RIM_W:
            k = 1.0 - d / RIM_W
            v[wear] = max(v[wear], 0.95 * k)
            v[cav] = min(v[cav], 1.0 - k)
    bm.transform(mw.inverted())
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(rim)


def slit_walls(T, mat):
    """black reveal walls for the slit and the breath slot, from just inside the outer plate back to the backer"""
    yb = BACKER["y"] - BACKER["t"] + 0.004
    bm = bmesh.new()

    def wall(pts_front, pts_back, flip):
        a = [bm.verts.new(p) for p in pts_front]
        b = [bm.verts.new(p) for p in pts_back]
        for i in range(len(a) - 1):
            q = (a[i], a[i + 1], b[i + 1], b[i])
            bm.faces.new(q[::-1] if flip else q)

    def front(x, z):
        return hit_front(T, x, z)[0] + V((0, 0.003, 0))
    (sx0, sx1), (sz0, sz1) = SLIT["x"], SLIT["z"]
    xs = list(np.linspace(sx0, sx1, 25))
    for z, flip in ((sz1, False), (sz0, True)):             # roof faces down, sill faces up
        wall([front(x, z) for x in xs], [V((x, yb, z)) for x in xs], flip)
    zs = list(np.linspace(sz0, sz1, 4))
    for x, flip in ((sx0, True), (sx1, False)):             # end walls face inward
        wall([front(x, z) for z in zs], [V((x, yb, z)) for z in zs], flip)
    (tx0, tx1), (tz0, tz1) = TSLOT["x"], TSLOT["z"]
    zs = list(np.linspace(tz0, sz0, 8))
    for x, flip in ((tx0, True), (tx1, False)):
        wall([front(x, z) for z in zs], [V((x, yb, z)) for z in zs], flip)
    xs = list(np.linspace(tx0, tx1, 3))
    wall([front(x, tz0) for x in xs], [V((x, yb, tz0)) for x in xs], True)
    # make every wall face the opening: normals point toward the cut's centre line
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        inside = V((max(sx0, min(sx1, c.x)) if c.z > sz0 - 1e-3 else 0.0, c.y,
                    (sz0 + sz1) / 2 if c.z > sz0 - 1e-3 else max(tz0, min(sz0, c.z))))
        if (inside - c).dot(f.normal) < 0:
            f.normal_flip()
    return new_obj("HD_SlitWalls", bm, [mat])


def strip_on_surface(T, xs, z0, z1, lift, thick):
    """a plate strip following the helm front between z0..z1, lifted off the surface (closed, quads)"""
    bm = bmesh.new()
    rows = []
    for x in xs:
        col = []
        for z in (z0, z1):
            p, n = hit_front(T, x, z)
            col.append((p + n * lift, p + n * (lift + thick)))
        rows.append(col)
    vin = [[bm.verts.new(c[k][0]) for k in range(2)] for c in rows]
    vout = [[bm.verts.new(c[k][1]) for k in range(2)] for c in rows]
    for i in range(len(xs) - 1):
        bm.faces.new((vout[i][0], vout[i + 1][0], vout[i + 1][1], vout[i][1]))     # outer
        bm.faces.new((vin[i][1], vin[i + 1][1], vin[i + 1][0], vin[i][0]))         # inner
        bm.faces.new((vin[i][1], vout[i][1], vout[i + 1][1], vin[i + 1][1]))       # top edge
        bm.faces.new((vin[i + 1][0], vout[i + 1][0], vout[i][0], vin[i][0]))       # bottom edge
    for i in (0, len(xs) - 1):
        q = (vin[i][0], vin[i][1], vout[i][1], vout[i][0])
        bm.faces.new(q if i else q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rivets(T, mat):
    bm = bmesh.new()
    for x in np.linspace(BAND["x"][0] + 0.08, BAND["x"][1] - 0.08, RIVETS["n"]):
        p, n = hit_front(T, float(x), RIVETS["z"])
        base = p + n * (BAND["lift"] + BAND["thick"] - 0.004)
        q = n.to_track_quat("Z", "Y").to_matrix().to_4x4()
        m = Matrix.Translation(base) @ q @ Matrix.Diagonal(
            (RIVETS["r"], RIVETS["r"], RIVETS["h"], 1))
        r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=1.0, matrix=m)
        # keep the upper half (dome), flatten the lower half onto the base plane
        for v in r["verts"]:
            loc = m.inverted() @ v.co
            if loc.z < 0:
                v.co = m @ V((loc.x, loc.y, 0.0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return new_obj("HD_Rivets", bm, [mat])


def keel(T, mat):
    zs = np.linspace(KEEL["z"][0], KEEL["z"][1], 14)
    bm = bmesh.new()
    rings = []
    for i, z in enumerate(zs):
        t = i / (len(zs) - 1)
        fade = math.sin(math.pi * min(1.0, t * 1.15 + 0.08))     # rises from the band, fades out on the crown
        p, n = hit_front(T, 0.0, float(z))
        side = V((1, 0, 0))
        crest = p + n * (0.004 + KEEL["crest"] * max(0.15, fade))
        rings.append([bm.verts.new(p - side * KEEL["half"] - n * 0.01), bm.verts.new(crest),
                      bm.verts.new(p + side * KEEL["half"] - n * 0.01)])
    for a, b in zip(rings, rings[1:]):
        bm.faces.new((a[0], b[0], b[1], a[1]))
        bm.faces.new((a[1], b[1], b[2], a[2]))
        bm.faces.new((a[2], b[2], b[0], a[0]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj("HD_Keel", bm, [mat])


def backer(mat, T):
    bm = bmesh.new()
    y = BACKER["y"]
    box(bm, BACKER["x"], (y - BACKER["t"], y), BACKER["z"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_obj("HD_Backer", bm, [mat])
    # every corner must sit inside the helm cavity: in front of the head box, behind the inner wall
    for x in BACKER["x"]:
        for z in BACKER["z"]:
            h = T.ray_cast(V((x, 0.0, z)), V((0, -1, 0)))
            assert h[0] is not None and h[0].y < y - BACKER["t"] - 0.01, f"backer corner ({x},{z}) pokes through: {h[0]}"
    return ob


def apply(helm=None):
    helm = helm or bpy.data.objects[HELM]
    mats = {m.name: m for m in helm.data.materials if m}
    iron, odd = mats["S_IB_Iron"], bpy.data.materials["S_IB_IronOdd"]
    slit = mats.get("IB_Slit") or bpy.data.materials["IB_Slit"]
    bb0 = [helm.matrix_world @ V(c) for c in helm.bound_box]
    lo0 = V([min(v[i] for v in bb0) for i in range(3)]); hi0 = V([max(v[i] for v in bb0) for i in range(3)])
    tris0 = sum(len(p.vertices) - 2 for p in helm.data.polygons)
    T = bvh(helm)        # the pieces and checks use the original surface

    # 0. budget: Ironbound_Head_1 = helm + the other Head pieces, and must stay one mesh (same GLB name)
    others = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in helm.users_collection[0].objects
                 if o.type == "MESH" and o != helm and o.get("part") == "Head")
    budget = MESH_TRIS - MARGIN - others
    ADDED = 600       # bisect edges + reveal walls + band/rivets/keel/backer (measured ~430): no decimation needed
    ratio = min(1.0, (budget - ADDED) / tris0)
    if ratio < 1.0:
        dm = helm.modifiers.new("HD_Decimate", "DECIMATE")
        dm.decimate_type, dm.ratio, dm.use_symmetry, dm.symmetry_axis = "COLLAPSE", ratio, True, "X"
        bpy.context.view_layer.objects.active = helm
        for o in bpy.context.view_layer.objects:
            o.select_set(o == helm)
        bpy.ops.object.modifier_apply(modifier=dm.name)
    tris_dec = sum(len(p.vertices) - 2 for p in helm.data.polygons)

    # 1. open the T visor: bisect the front plates along the cut lines (crisp straight edges, attributes
    #    interpolated), then delete every layer inside the slit and the breath slot. (An EXACT boolean cuts nothing
    #    here: the helm is 30+ intersecting shells and the solver can't tell inside from outside.)
    nrim = open_cuts(helm, [SLIT, TSLOT])
    # 2. line the openings with near-black walls back to the backer, so they read as deep voids from any angle
    # 3. the added pieces (from the PRE-cut surface, so they sit on the real plate)
    parts = [backer(slit, T), slit_walls(T, slit),
             new_obj("HD_Band", strip_on_surface(T, list(np.linspace(*BAND["x"], 29)), *BAND["z"], BAND["lift"], BAND["thick"]), [odd]),
             rivets(T, odd), keel(T, iron)]
    parts += [new_obj(f"HD_Sill{i}", strip_on_surface(T, list(np.linspace(*h, 13)), *SILL["z"], SILL["lift"], SILL["thick"]), [odd])
              for i, h in enumerate(SILL["halves"])]
    for p in parts:
        for f in p.data.polygons:
            f.use_smooth = p.name in ("HD_Rivets",)
        AL.store_wear(p)
        if p.name == "HD_Keel":       # a thin ridge is all 'convex': full wear read as pale tape, keep it a dull ridge
            a = p.data.attributes["wear"]
            a.data.foreach_set("value", [d.value * 0.3 for d in a.data])
        AL.store_rest(p)
    # 4. join into the helm (same piece list in parts.json; one game mesh Ironbound_Head_1)
    for o in bpy.context.view_layer.objects:
        o.select_set(o == helm or o in parts)
    bpy.context.view_layer.objects.active = helm
    bpy.ops.object.join()

    bb1 = [helm.matrix_world @ V(c) for c in helm.bound_box]
    lo1 = V([min(v[i] for v in bb1) for i in range(3)]); hi1 = V([max(v[i] for v in bb1) for i in range(3)])
    tris1 = sum(len(p.vertices) - 2 for p in helm.data.polygons)
    drift = max(max(abs(a - b) for a, b in zip(lo0, lo1)), max(abs(a - b) for a, b in zip(hi0, hi1)))
    print(f"@@ helm_detail: tris {tris0} -> decimated {tris_dec} (ratio {ratio:.3f}) -> {tris1} "
          f"(+{others} other Head tris = {tris1 + others} / {MESH_TRIS}), {nrim} worn rim verts, bbox drift {drift:.6f}")
    assert tris1 + others <= MESH_TRIS, f"Head pieces {tris1 + others} > {MESH_TRIS}: would split into a 2nd game mesh"
    assert drift < 1e-4, f"helm bbox moved {drift}: {tuple(lo0)}..{tuple(hi0)} -> {tuple(lo1)}..{tuple(hi1)}"
    return dict(tris0=tris0, tris_dec=tris_dec, tris1=tris1, others=others, drift=drift)


if __name__ == "__main__" and "--" in sys.argv:
    args = sys.argv[sys.argv.index("--") + 1:]
    if args and args[0] == "apply":
        apply()
        if "save" in args:
            bpy.ops.wm.save_mainfile()
