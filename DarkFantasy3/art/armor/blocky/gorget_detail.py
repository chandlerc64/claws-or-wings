# gorget_detail.py - Ironbound upper-chest plate pass, run on the FITTED set (fit_blocky.fit() calls apply() after
# helm_detail).
#
# Why: pass 3's plackart was a domed, bent lens plate (souls.py leaf_plate). On the blocky body it sits right under
# the helm, and in Roblox it read as a second face (Atlas, run 872: "a frowning mouth"):
#   - its lower half bends down, so in Roblox's PBR it mirrors the dark ground while the top mirrors the violet sky;
#     the horizon line across the faceted dome made a dark crescent with a jagged top edge (the mouth)
#   - its albedo carried a dark bake slash under two rivets (eyes + mouth)
# What replaces it (same object IB_Plackart, so parts.json / outfit_data keep the piece and GLB names):
#   a gorget-style bib of 3 overlapping lames, shingled top-over-bottom like real articulated plate. Each lame flares
#   OUT at its lower edge, so its normal tilts up and it mirrors the sky (reads lit), and the gaps between lames are
#   straight dark lines (articulation, not a mouth). The top lame has a rolled collar edge; rivets sit only at the
#   lame ends (two side columns: no eye pair). Plain plate, no dome, no hole, nothing behind it to show through.
# The piece is shifted in y so the front-most point is the old plate's to 1e-6: Ironbound_UpperTorso_2's bbox (the
# swap_outfits fit) does not move. Asserted, plus the tri budget.
#
#   standalone (on an already fitted file):
#   blender -b ArmorBlocky.blend --factory-startup --python-exit-code 1 -P gorget_detail.py -- apply [save]
import os, sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import armor_lib as AL

PLATE = "IB_Plackart"
CHEST = "IB_Chest"
# lames, top to bottom (Blender coords, the chest faces -Y): z top/bottom, half-width top/bottom, standoff off the
# chest at the top / bottom edge (the flare), plate thickness. A lame's top tucks 0.006 behind the lame above it.
LAMES = [dict(z=(3.42, 3.20), hw=(0.56, 0.61), off=(0.008, 0.056), t=0.026),
         dict(z=(3.25, 3.03), hw=(0.62, 0.67), off=(0.006, 0.054), t=0.026),
         dict(z=(3.08, 2.86), hw=(0.68, 0.72), off=(0.006, 0.052), t=0.026)]
# the helm's mail aventail (Head GLB) hangs to z 3.383 and its hem comes forward to y -0.831, IN FRONT of the
# UpperTorso_2 bbox front (-0.8277). Any plate above the hem gets a thin dark mail line across it (the old plackart's
# "mouth"). So the top lame starts behind the hem (z 3.42) and the mail laps over it, as mail over a gorget should.
AVENTAIL_HEM = 3.383
CORNER = 0.05             # rounded lame ends
NX, NZ = 28, 6            # grid per lame face
ROLL = dict(r=0.016)      # rolled (turned) lower edge on the bottom lame
RIVET = dict(r=0.024, h=0.012, inset=0.075)
MESH_TRIS = 19500
WEAR_SCALE = 0.5
MAX_SHIFT = 0.03          # the y shift that pins the bbox front must stay small (else the design is off)


def bvh(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    bm.normal_update()
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


class ChestFront:
    """chest front y(x, z) from dense rays, misses filled from the nearest sample above (the chest curls under at
    the bottom). Then the most-forward ENVELOPE (min filter) before smoothing: the breastplate has a thin raised rib
    across the upper chest that a plain smoothed surface lets poke through the plate as a curved dark slit (it is
    also what baked the old plackart's "mouth" slash)"""

    def __init__(self, T):
        self.xs = np.linspace(-0.85, 0.85, 137)       # 0.0125 apart
        self.zs = np.linspace(3.75, 2.80, 191)        # 0.005 apart: thin ribs are caught
        Y = np.full((len(self.zs), len(self.xs)), np.nan)
        for i, z in enumerate(self.zs):
            for j, x in enumerate(self.xs):
                h = T.ray_cast(V((float(x), -3.0, float(z))), V((0, 1, 0)))
                if h[0] is not None:
                    Y[i, j] = h[0].y
        for j in range(len(self.xs)):          # fill a column's misses from above
            for i in range(len(self.zs)):
                if np.isnan(Y[i, j]):
                    Y[i, j] = Y[i - 1, j] if i else np.nanmin(Y[:, j])
        assert not np.isnan(Y).any(), "chest front: unfilled samples"
        win = 4                                # envelope +-4 samples: +-0.05 in x, +-0.02 in z
        E = Y.copy()
        for di in range(-win, win + 1):
            for dj in range(-win, win + 1):
                E = np.minimum(E, np.roll(np.roll(np.pad(Y, win, mode="edge"), -di, 0), -dj, 1)[win:-win, win:-win])
        Y = E
        k = np.array([1, 2, 3, 2, 1], float); k /= k.sum()
        for _ in range(2):
            Y = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 2, mode="edge"), k, "valid"), 1, Y)
            Y = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 2, mode="edge"), k, "valid"), 0, Y)
        self.Y = Y

    def y(self, x, z):
        fx = np.interp(x, self.xs, np.arange(len(self.xs)))
        fz = np.interp(-z, -self.zs, np.arange(len(self.zs)))
        i0, j0 = int(min(fz, len(self.zs) - 2)), int(min(fx, len(self.xs) - 2))
        a, b = fz - i0, fx - j0
        Y = self.Y
        return float((1 - a) * ((1 - b) * Y[i0, j0] + b * Y[i0, j0 + 1]) + a * ((1 - b) * Y[i0 + 1, j0] + b * Y[i0 + 1, j0 + 1]))


def lame(bm, C, L, mat):
    """closed slab: front + back grids, joined round the rim (quads)"""
    z0, z1 = L["z"]
    grid = {}
    for k, side in enumerate((0, 1)):         # 0 back (chest side), 1 front
        for i in range(NZ + 1):
            v = i / NZ                       # 0 top .. 1 bottom
            z = z0 + (z1 - z0) * v
            hw = L["hw"][0] + (L["hw"][1] - L["hw"][0]) * v
            # round the 4 corners: pull the end in near the top and bottom edge
            d = min(v * (z0 - z1), (1 - v) * (z0 - z1))
            if d < CORNER:
                hw -= CORNER - math.sqrt(max(0.0, CORNER ** 2 - (CORNER - d) ** 2))
            off = L["off"][0] + (L["off"][1] - L["off"][0]) * v ** 1.4   # flare grows toward the lower edge
            for j in range(NX + 1):
                x = -hw + 2 * hw * j / NX
                y = C.y(x, z) - off - (L["t"] if side else 0.0)
                grid[(side, i, j)] = bm.verts.new((x, y, z))
    for i in range(NZ):
        for j in range(NX):
            bm.faces.new([grid[(1, i, j)], grid[(1, i + 1, j)], grid[(1, i + 1, j + 1)], grid[(1, i, j + 1)]])
            bm.faces.new([grid[(0, i, j)], grid[(0, i, j + 1)], grid[(0, i + 1, j + 1)], grid[(0, i + 1, j)]])
    ring = [(i, 0) for i in range(NZ + 1)] + [(NZ, j) for j in range(1, NX + 1)] + \
           [(i, NX) for i in range(NZ - 1, -1, -1)] + [(0, j) for j in range(NX - 1, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        bm.faces.new([grid[(0,) + a], grid[(0,) + b], grid[(1,) + b], grid[(1,) + a]])
    for f in bm.faces:
        f.material_index = mat
    return grid


def roll_edge(bm, C, L, mat):
    """turned edge along the bottom lame's lower edge"""
    z = L["z"][1]
    hw = L["hw"][1] - CORNER * 0.6
    rings = []
    seg = 8
    for j in range(NX + 1):
        x = -hw + 2 * hw * j / NX
        c = V((x, C.y(x, z) - L["off"][1] - L["t"] * 0.5 - ROLL["r"] * 0.35, z - ROLL["r"] * 0.2))
        rings.append([bm.verts.new(c + V((0, math.cos(a) * ROLL["r"], math.sin(a) * ROLL["r"])))
                      for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    out = []
    for A, B in zip(rings, rings[1:]):
        for k in range(seg):
            out.append(bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k])))
    out.append(bm.faces.new(rings[0][::-1]))
    out.append(bm.faces.new(rings[-1]))
    for f in out:
        f.material_index = mat
        f.smooth = True


def rivets(bm, C, mat):
    for L in LAMES:
        zc = (L["z"][0] + L["z"][1]) / 2 - 0.02
        v = (L["z"][0] - zc) / (L["z"][0] - L["z"][1])
        hw = L["hw"][0] + (L["hw"][1] - L["hw"][0]) * v
        off = L["off"][0] + (L["off"][1] - L["off"][0]) * v ** 1.4
        for sx in (-1, 1):
            x = sx * (hw - RIVET["inset"])
            # outward normal of the lame face here from two neighbours on the front surface
            def fp(xx, zz):
                vv = (L["z"][0] - zz) / (L["z"][0] - L["z"][1])
                o = L["off"][0] + (L["off"][1] - L["off"][0]) * max(0.0, vv) ** 1.4
                return V((xx, C.y(xx, zz) - o - L["t"], zz))
            p = fp(x, zc)
            n = (fp(x + 0.02, zc) - fp(x - 0.02, zc)).cross(fp(x, zc + 0.02) - fp(x, zc - 0.02)).normalized()
            if n.y > 0:
                n = -n
            m = Matrix.Translation(p - n * 0.003) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ \
                Matrix.Diagonal((RIVET["r"], RIVET["r"], RIVET["h"], 1))
            r = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=4, radius=1.0, matrix=m)
            for vv in r["verts"]:
                loc = m.inverted() @ vv.co
                if loc.z < 0:
                    vv.co = m @ V((loc.x, loc.y, 0.0))
            for f in {f for vv in r["verts"] for f in vv.link_faces}:
                f.material_index = mat
                f.smooth = True


def group_bbox(objs):
    """from the vertices (Object.bound_box is cached and goes stale after mesh.transform); all have identity
    transforms here (asserted for the plate, fit_blocky applies them)"""
    bbs = [mesh_bbox(o) for o in objs]
    return V([min(b[0][i] for b in bbs) for i in range(3)]), V([max(b[1][i] for b in bbs) for i in range(3)])


def mesh_bbox(ob):
    co = np.zeros(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return V(co.min(0)), V(co.max(0))


def apply(plate=None):
    O = bpy.data.objects
    plate = plate or O[PLATE]
    assert plate.matrix_world == Matrix.Identity(4), "gorget_detail works in world coords: plate has a transform"
    mates = [o for o in plate.users_collection[0].objects if o.type == "MESH" and o.get("part") == "UpperTorso"
             and o.name != PLATE]
    # Ironbound_UpperTorso_2 = this plate + the arming suit torso (parts.json); its bbox is what swap_outfits fits
    group = [plate] + [o for o in mates if o.name.startswith("IB_ArmingSuit")]
    lo0, hi0 = group_bbox(group)
    p_lo0, p_hi0 = mesh_bbox(plate)
    tris0 = sum(len(p.vertices) - 2 for p in plate.data.polygons)
    others = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in group[1:])
    C = ChestFront(bvh(O[CHEST]))

    iron = plate.data.materials[0]
    odd = bpy.data.materials["S_IB_IronOdd"]
    bm = bmesh.new()
    for L in LAMES:
        lame(bm, C, L, 0)
    roll_edge(bm, C, LAMES[-1], 1)
    rivets(bm, C, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(PLATE + "_Gorget")
    bm.to_mesh(me)
    bm.free()
    for m in (iron, odd):
        me.materials.append(m)
    old = plate.data
    plate.data = me
    bpy.data.meshes.remove(old)
    # small bevel on the lame rims: catches the worn-edge light like the rest of the set
    bv = plate.modifiers.new("GD_Bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.005, 2, "ANGLE", math.radians(40)
    bpy.context.view_layer.objects.active = plate
    for o in bpy.context.view_layer.objects:
        o.select_set(o == plate)
    bpy.ops.object.modifier_apply(modifier=bv.name)
    for f in plate.data.polygons:
        if f.material_index == 0:
            f.use_smooth = False

    # pin the front-most point to the old plate's (bbox front of Ironbound_UpperTorso_2), x/z must stay inside
    lo, hi = mesh_bbox(plate)
    shift = p_lo0.y - lo.y
    assert abs(shift) < MAX_SHIFT, f"gorget front {lo.y:.4f} vs old plate {p_lo0.y:.4f}: shift {shift:.4f} too big"
    plate.data.transform(Matrix.Translation((0, shift, 0)))
    plate.data.update()
    AL.store_wear(plate)
    # the lame rims are all convex: full wear outlined every plate in pale white (pass-3 critique: no bright
    # "stitch" lines); keep the worn edge, dulled to match the rest of the set
    a = plate.data.attributes["wear"]
    a.data.foreach_set("value", [d.value * WEAR_SCALE for d in a.data])
    AL.store_rest(plate)

    lo1, hi1 = group_bbox(group)
    tris1 = sum(len(p.vertices) - 2 for p in plate.data.polygons)
    drift = max(max(abs(a - b) for a, b in zip(lo0, lo1)), max(abs(a - b) for a, b in zip(hi0, hi1)))
    # nothing of the chest may show through: on a dense front grid, wherever a ray hits the plate, the chest must
    # be at least ~a plate thickness behind that front hit (catches thin ribs between plate vertices)
    C2, P2 = bvh(O[CHEST]), bvh(plate)
    worst = 9.0
    for x in np.linspace(-0.75, 0.75, 151):
        for z in np.linspace(2.88, 3.66, 157):
            o = V((float(x), -3.0, float(z)))
            hp = P2.ray_cast(o, V((0, 1, 0)))
            hc = C2.ray_cast(o, V((0, 1, 0)))
            if hp[0] is not None and hc[0] is not None:
                worst = min(worst, hc[0].y - hp[0].y)
    # below the aventail hem nothing of the helm may cross the plates (that was the mouth line)
    H = bvh(O["IB_Helm"]) if "IB_Helm" in O else None
    crossings = 0
    if H:
        for x in np.linspace(-0.75, 0.75, 151):
            for z in np.linspace(2.88, AVENTAIL_HEM - 0.005, 100):
                o = V((float(x), -3.0, float(z)))
                hp, hh = P2.ray_cast(o, V((0, 1, 0))), H.ray_cast(o, V((0, 1, 0)))
                if hp[0] is not None and hh[0] is not None and hh[0].y < hp[0].y:
                    crossings += 1
    print(f"@@ gorget_detail: helm crossings below the hem {crossings}")
    print(f"@@ gorget_detail: plate tris {tris0} -> {tris1} (+{others} arming suit = {tris1 + others} / {MESH_TRIS}), "
          f"y shift {shift:+.4f}, min plate-front-to-chest {worst:.4f}, UpperTorso_2 bbox drift {drift:.6f}")
    assert tris1 + others <= MESH_TRIS, f"UpperTorso_2 {tris1 + others} > {MESH_TRIS}: would split"
    assert drift < 1e-4, f"UpperTorso_2 bbox moved {drift}: {tuple(lo0)}..{tuple(hi0)} -> {tuple(lo1)}..{tuple(hi1)}"
    assert crossings == 0, f"helm geometry crosses the gorget below the aventail hem at {crossings} rays"
    assert worst > 0.02, f"chest shows through / cuts into the gorget (front-to-chest {worst:.4f})"
    return dict(tris0=tris0, tris1=tris1, others=others, drift=drift, shift=shift, clearance=worst)


if __name__ == "__main__" and "--" in sys.argv:
    args = sys.argv[sys.argv.index("--") + 1:]
    if args and args[0] == "apply":
        apply()
        if "save" in args:
            bpy.ops.wm.save_mainfile()
