# fit_lib.py - Roblox avatar fit for Dark Fantasy 3 clothing and armour (Blender 5.3).
#
# One method for every outfit: model on any body, then move the result onto ROBLOX's OWN template body (the official
# Combined Template: R15 armature, _Att attachments, the 1358-vertex clothing cage) and ship each wearable group as a
# LAYERED ACCESSORY: one skinned mesh + <Name>_InnerCage (the template cage, untouched) + <Name>_OuterCage (the same
# cage pushed out along its normals just past the garment). Roblox then re-fits every item to whatever body wears it.
#
# Frames: Blender Z up, avatar faces -Y, avatar LEFT = +X (our armour body and the Roblox template agree).
import os, math, zipfile, urllib.request
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
DOCS = "https://prod.docsiteassets.roblox.com/assets/"
FILES = {  # Roblox Creator Hub, "Layered accessories > Project files"
    "Combined_Templates.zip": "modeling/meshes/reference-files/Combined_Templates.zip",
    "RthroMannequin_With-Cages.fbx": "art/reference-files/RthroMannequin_With-Cages.fbx",
    "RthroSlenderMannequin_With-Cages.fbx": "art/reference-files/RthroSlenderMannequin_With-Cages.fbx",
    "ClassicMannequin_With-Cages.fbx": "art/reference-files/ClassicMannequin_With-Cages.fbx",
}
TEMPLATE_BLEND = os.path.join(TEMPLATES, "Combined_Templates", "Combined-Template.blend")
CAGE = "YourClothingName_InnerCage"  # the template's clothing inner cage (= the template body's outer cage)

DEFORM_BONES = ["LowerTorso", "UpperTorso", "Head"] + [s + p for s in ("Left", "Right") for p in
                                                       ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]
TERMINAL = {"Head", "LeftHand", "RightHand", "LeftFoot", "RightFoot"}


# ------------------------------------------------------------------------------------------------ templates
def ensure_templates():
    os.makedirs(TEMPLATES, exist_ok=True)
    for name, rel in FILES.items():
        path = os.path.join(TEMPLATES, name)
        if not os.path.exists(path):
            urllib.request.urlretrieve(DOCS + rel, path)
    if not os.path.exists(TEMPLATE_BLEND):
        with zipfile.ZipFile(os.path.join(TEMPLATES, "Combined_Templates.zip")) as z:
            z.extractall(TEMPLATES)


def append_template(coll):
    """append the template armature, its _Att markers and the clothing cage; returns (armature, cage)"""
    with bpy.data.libraries.load(TEMPLATE_BLEND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == "Armature" or n.endswith("_Att") or n == CAGE]
    for ob in dst.objects:
        coll.objects.link(ob)
    bpy.context.view_layer.update()  # appended objects keep a stale matrix_world until the depsgraph runs
    arm =next(o for o in dst.objects if o.name.startswith("Armature"))
    arm.name = "Roblox_R15"
    cage = next(o for o in dst.objects if o.name.startswith(CAGE))
    cage.name = "Template_Cage"
    mw = cage.matrix_world.copy()  # the template stores it at scale 0.996: that scale IS the cage, bake it in
    cage.parent = None
    cage.data.transform(mw)
    cage.matrix_world = Matrix.Identity(4)
    print("@@ template cage world scale", [round(x, 4) for x in mw.to_scale()])
    return arm, cage


def world_cage_coords(ob):
    mw = ob.matrix_world
    return np.array([tuple(mw @ v.co) for v in ob.data.vertices])


# ------------------------------------------------------------------------------------------------ bone frames
def bone_table(rig):
    """{name: (head, tail)} in world space for the deform bones"""
    mw = rig.matrix_world
    return {b.name: (mw @ b.head_local, mw @ b.tail_local) for b in rig.data.bones if b.name in DEFORM_BONES}


class Frame:
    """a bone's frame: axis a (head->tail), front f (toward -Y, or +Z for feet), side s"""

    def __init__(self, name, head, tail):
        self.name, self.h = name, V(head)
        ax = V(tail) - V(head)
        self.L = ax.length
        self.a = ax / self.L
        ref = V((0, 0, 1)) if "Foot" in name else V((0, -1, 0))
        self.f = (ref - self.a * ref.dot(self.a)).normalized()
        self.s = self.a.cross(self.f)

    def local(self, P):
        d = P - np.array(self.h)
        return d @ np.array(self.a), d @ np.array(self.f), d @ np.array(self.s)

    def world(self, t, f, s):
        return np.array(self.h) + np.outer(t, self.a) + np.outer(f, self.f) + np.outer(s, self.s)


def seg_dist(P, h, t):
    h, t = np.array(h), np.array(t)
    ab = t - h
    k = np.clip(((P - h) @ ab) / ab.dot(ab), 0, 1)
    return np.linalg.norm(P - (h + np.outer(k, ab)), axis=1)


def assign(P, bones):
    """nearest deform bone per point, side-aware (x > 0 is the avatar's left)"""
    names = list(bones)
    D = np.full((len(P), len(names)), 1e9)
    for j, n in enumerate(names):
        d = seg_dist(P, *bones[n])
        if n.startswith("Left"):
            d = np.where(P[:, 0] < -0.02, 1e9, d)
        if n.startswith("Right"):
            d = np.where(P[:, 0] > 0.02, 1e9, d)
        D[:, j] = d
    return np.array(names)[np.argmin(D, 1)]


class Profile:
    """per bone: the body's cross-section (centre + half-width on f and s) in NB slices along the bone, and the
    axial range the body covers. Built the same way on both bodies, then compared slice by slice."""
    NB = 7

    def __init__(self, P, bones):
        self.fr = {n: Frame(n, *bones[n]) for n in bones}
        lab = assign(P, bones)
        self.sl = {}
        for n, fr in self.fr.items():
            Q = P[lab == n]
            t, f, s = fr.local(Q)
            tn = t / fr.L
            lo, hi = (np.percentile(tn, 1), np.percentile(tn, 99)) if n in TERMINAL else (0.0, 1.0)
            edges = np.linspace(lo, hi, self.NB + 1)
            rows = []
            for i in range(self.NB):
                m = (tn >= edges[i] - 0.04) & (tn <= edges[i + 1] + 0.04)
                if m.sum() < 6:
                    m = np.argsort(np.abs(tn - (edges[i] + edges[i + 1]) / 2))[:12]
                ff, ss = f[m], s[m]
                cf, cs = (ff.max() + ff.min()) / 2, (ss.max() + ss.min()) / 2
                rf = max(np.percentile(np.abs(ff - cf), 92), 0.02)
                rs = max(np.percentile(np.abs(ss - cs), 92), 0.02)
                rows.append(((edges[i] + edges[i + 1]) / 2, cf, cs, rf, rs))
            self.sl[n] = (lo, hi, np.array(rows))

    def at(self, n, tn):
        lo, hi, R = self.sl[n]
        x = np.clip(tn, R[0, 0], R[-1, 0])
        return [np.interp(x, R[:, 0], R[:, k]) for k in (1, 2, 3, 4)]


def bake_surface_points(ob, cuts=2):
    """world points spread over a mesh surface (the cage is coarse: subdivide flat to sample it evenly)"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    P = np.array([tuple(v.co) for v in bm.verts])
    bm.free()
    return P


class Retarget:
    """maps points on/around the source body to the same place on the target body, bone by bone:
    along the bone by joint (or by the body's extent for head, hands and feet), across it by slice width"""

    def __init__(self, src_pts, src_bones, dst_pts, dst_bones):
        self.S, self.T = Profile(src_pts, src_bones), Profile(dst_pts, dst_bones)

    def map_bone(self, n, P):
        fs, ft = self.S.fr[n], self.T.fr[n]
        t, f, s = fs.local(P)
        tn = t / fs.L
        slo, shi, _ = self.S.sl[n]
        tlo, thi, _ = self.T.sl[n]
        tt = tlo + (tn - slo) * (thi - tlo) / (shi - slo)
        cf, cs, rf, rs = self.S.at(n, tn)
        cf2, cs2, rf2, rs2 = self.T.at(n, tt)
        f2 = cf2 + (f - cf) * rf2 / rf
        s2 = cs2 + (s - cs) * rs2 / rs
        return ft.world(tt * ft.L, f2, s2)

    def map(self, P, W):
        """W: {bone: weight array} (weights sum to 1 per point)"""
        out = np.zeros_like(P)
        for n, w in W.items():
            m = w > 1e-4
            if m.any():
                out[m] += self.map_bone(n, P[m]) * w[m, None]
        return out


    def map_coarse(self, P, W):
        """bone frame + joint-to-joint length + one girth ratio per bone: a rough pose/proportion match only"""
        out = np.zeros_like(P)
        for n, w in W.items():
            m = w > 1e-4
            if not m.any():
                continue
            fs, ft = self.S.fr[n], self.T.fr[n]
            t, f, s = fs.local(P[m])
            slo, shi, Rs = self.S.sl[n]
            tlo, thi, Rt = self.T.sl[n]
            tn = t / fs.L
            tt = tlo + (tn - slo) * (thi - tlo) / (shi - slo)
            kf = np.median(Rt[:, 3]) / np.median(Rs[:, 3])
            ks = np.median(Rt[:, 4]) / np.median(Rs[:, 4])
            out[m] += ft.world(tt * ft.L, f * kf, s * ks) * w[m, None]
        return out


def smooth_weights(P, bones, spread=0.08):
    """inverse-distance weights to the nearby bones (side-aware): a soft skin for cage points"""
    names = list(bones)
    D = np.full((len(P), len(names)), 1e9)
    for j, n in enumerate(names):
        d = seg_dist(P, *bones[n])
        if n.startswith("Left"):
            d = np.where(P[:, 0] < -0.02, 1e9, d)
        if n.startswith("Right"):
            d = np.where(P[:, 0] > 0.02, 1e9, d)
        D[:, j] = d
    dmin = D.min(1, keepdims=True)
    w = np.where(D < dmin + spread, 1.0 / (D + 0.02) ** 4, 0.0)
    w /= w.sum(1, keepdims=True)
    return {n: w[:, j] for j, n in enumerate(names) if w[:, j].max() > 0}


def fit_cage_to_body(cage, tmpl_bones, body, body_bones, R, offset=0.01, relax=4):
    """the template cage re-fitted onto another body (same topology): coarse bone retarget, then every cage vertex
    projected onto the part of the body that belongs to its own bone, then relaxed and re-projected"""
    C = world_cage_coords(cage)
    lab_c = assign(C, tmpl_bones)
    C2 = R.map_coarse(C, smooth_weights(C, tmpl_bones))
    # one BVH per bone region of the body
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.transform(body.matrix_world)
    BP = np.array([tuple(v.co) for v in bm.verts])
    lab_b = assign(BP, body_bones)
    trees = {}
    for n in set(lab_b):
        b2 = bm.copy()
        keep = set(np.where(lab_b == n)[0])
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if sum(v.index in keep for v in f.verts) < 2], context="FACES")
        trees[n] = BVHTree.FromBMesh(b2)
        b2.free()
    full = BVHTree.FromBMesh(bm)
    bm.free()
    ed = np.array([tuple(e.vertices) for e in cage.data.edges])

    def project(X):
        out = X.copy()
        for i, p in enumerate(X):
            loc, nrm, _, _ = trees.get(lab_c[i], full).find_nearest(V(p))
            if loc is None:
                loc, nrm, _, _ = full.find_nearest(V(p))
            out[i] = np.array(loc) + np.array(nrm) * offset
        return out

    X = project(C2)
    for _ in range(relax):
        acc = np.zeros_like(X)
        cnt = np.zeros(len(X))
        np.add.at(acc, ed[:, 0], X[ed[:, 1]])
        np.add.at(acc, ed[:, 1], X[ed[:, 0]])
        np.add.at(cnt, ed[:, 0], 1)
        np.add.at(cnt, ed[:, 1], 1)
        X = project(0.5 * X + 0.5 * acc / np.maximum(cnt, 1)[:, None])
    return X


def weights_of(ob):
    """{bone: per-vertex weight}, normalised; rigid pieces come back as one bone at 1.0"""
    n = len(ob.data.vertices)
    W = {}
    for v in ob.data.vertices:
        for g in v.groups:
            name = ob.vertex_groups[g.group].name
            if name in DEFORM_BONES and g.weight > 0:
                W.setdefault(name, np.zeros(n))[v.index] = g.weight
    tot = sum(W.values())
    return {k: w / np.maximum(tot, 1e-9) for k, w in W.items()}


def mesh_co(ob):
    n = len(ob.data.vertices)
    co = np.zeros(n * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def set_mesh_co(ob, P):
    M = np.array(ob.matrix_world.inverted())
    co = P @ M[:3, :3].T + M[:3, 3]
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


# ------------------------------------------------------------------------------------------------ clearance
def bvh_world(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def signed_dist(bvh, P):
    """distance to the surface, negative inside (by the nearest face normal)"""
    out = np.zeros(len(P))
    nrm = np.zeros((len(P), 3))
    for i, p in enumerate(P):
        loc, n, _, d = bvh.find_nearest(V(p))
        sgn = 1.0 if (V(p) - loc).dot(n) >= 0 else -1.0
        out[i], nrm[i] = sgn * d, n
    return out, nrm


def cage_heights(C, X, polys, P, t_in=None):
    """for each point: its height over the inner cage (C) along the nearest face's normal, and the outer cage's
    (X) height at the same spot (barycentric mix of the face's vertex offsets). The point is between the cages
    when 0 <= h <= top: how a wrap deformer sees it, and immune to the folds a raised cage makes in the armpits."""
    t_in = t_in or BVHTree.FromPolygons([tuple(c) for c in C], polys)
    off = np.linalg.norm(X - C, axis=1)
    h, top, fi = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P), int)
    for k, p in enumerate(P):
        loc, n, f, _ = t_in.find_nearest(V(p))
        vs = polys[f]
        w = np.array([1.0 / ((V(C[i]) - loc).length + 1e-5) for i in vs])  # inverse-distance mix over the face
        h[k] = (V(p) - loc).dot(n)
        top[k] = float((off[list(vs)] * w).sum() / w.sum())
        fi[k] = f
    return h, top, fi


def lift_off_cage(ob, cage, gap=0.008):
    """last word on clearance, in the cage's own frame (the one Roblox wraps with): any vertex lower than gap over
    the inner cage moves straight out along that cage face's normal"""
    C = world_cage_coords(cage)
    polys = [tuple(p.vertices) for p in cage.data.polygons]
    t = BVHTree.FromPolygons([tuple(c) for c in C], polys)
    P = mesh_co(ob)
    for _ in range(6):  # a lifted vertex can land over a neighbouring face (toe and heel creases): repeat
        moved = 0
        for k, p in enumerate(P):
            loc, n, _, _ = t.find_nearest(V(p))
            h = (V(p) - loc).dot(n)
            if h < gap:
                P[k] = np.array(V(p) + n * (gap - h))
                moved += 1
        if not moved:
            break
    set_mesh_co(ob, P)


def closed_bvh(coords, polys):
    """BVH of a cage with its open loops capped (Roblox's clothing cage has a 28-edge hole at the face):
    ray-parity inside tests are only valid on a closed surface"""
    bm = bmesh.new()
    vs = [bm.verts.new(tuple(c)) for c in coords]
    for p in polys:
        try:
            bm.faces.new([vs[i] for i in p])
        except ValueError:
            pass
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def closed_bvh_of(ob):
    return closed_bvh(world_cage_coords(ob), [tuple(p.vertices) for p in ob.data.polygons])


def inside(bvh, P):
    """ray parity in two directions (both must agree it is inside): robust in concave spots"""
    out = np.zeros(len(P), bool)
    for i, p in enumerate(P):
        votes = 0
        for d in (V((0.0123, 0.0071, 1)).normalized(), V((0.71, -0.0137, -0.7)).normalized()):
            o, hits = V(p), 0
            while True:
                loc, _, _, _ = bvh.ray_cast(o, d)
                if loc is None:
                    break
                hits += 1
                o = loc + d * 1e-5
            votes += hits % 2
        out[i] = votes == 2
    return out


def neighbours(ob):
    ed = np.zeros(len(ob.data.edges) * 2, int)
    ob.data.edges.foreach_get("vertices", ed)
    return ed.reshape(-1, 2)


def push_clear(ob, bvh, margin, passes=12, smooth=6):
    """push the whole mesh out of the body: per-vertex push along the body normal, spread smoothly over the mesh so
    rigid plates move as a piece instead of denting; returns the worst depth left (should be >= margin - 1e-3)"""
    ed = neighbours(ob)
    n = len(ob.data.vertices)
    for _ in range(passes):
        P = mesh_co(ob)
        d, nrm = signed_dist(bvh, P)
        need = np.clip(margin - d, 0, None)
        if need.max() < 1e-4:
            break
        disp = nrm * need[:, None]
        for _ in range(smooth):  # grow the push into the neighbours, never shrink it
            acc = np.zeros((n, 3))
            cnt = np.zeros(n)
            np.add.at(acc, ed[:, 0], disp[ed[:, 1]])
            np.add.at(acc, ed[:, 1], disp[ed[:, 0]])
            np.add.at(cnt, ed[:, 0], 1)
            np.add.at(cnt, ed[:, 1], 1)
            avg = acc / np.maximum(cnt, 1)[:, None]
            take = np.linalg.norm(avg, axis=1) > np.linalg.norm(disp, axis=1)
            disp[take] = avg[take]
        set_mesh_co(ob, P + disp * 1.05)
    d, _ = signed_dist(bvh, mesh_co(ob))
    return float(d.min())


def snap_to_surface(ob, bvh, offset, relax=3):
    """skin-tight cloth (the under-suit): every vertex onto the nearest body point + offset, relaxed and re-snapped.
    Removes the web a body-hugging suit forms under the arms when it moves from arms-down to Roblox's A-pose."""
    ed = neighbours(ob)
    n = len(ob.data.vertices)

    def snap(X):
        out = X.copy()
        for i, p in enumerate(X):
            loc, nrm, _, _ = bvh.find_nearest(V(p))
            out[i] = np.array(loc) + np.array(nrm) * offset
        return out

    X = snap(mesh_co(ob))
    for _ in range(relax):
        acc = np.zeros((n, 3))
        cnt = np.zeros(n)
        np.add.at(acc, ed[:, 0], X[ed[:, 1]])
        np.add.at(acc, ed[:, 1], X[ed[:, 0]])
        np.add.at(cnt, ed[:, 0], 1)
        np.add.at(cnt, ed[:, 1], 1)
        X = snap(0.5 * X + 0.5 * acc / np.maximum(cnt, 1)[:, None])
    set_mesh_co(ob, X)


# ------------------------------------------------------------------------------------------------ cages
MAX_OUTER = 0.6  # studs: further than this the cage stops being "an offset of the body" (Roblox best practice)


def outer_cage(inner, garment_obs, pad=0.015, smooth=2, tilt=1.3):
    """the template cage pushed out along its vertex normals just past the garment (+pad), never further.
    Each garment vertex raises the cage vertices of the cage face it sits over; the share left outside
    is checked by package.validate (ray parity, not normals: normals lie in the armpits). Same vertex count, order and UVs as the
    template (Roblox matches cages by them)."""
    me = inner.data.copy()
    me.name = "OuterCage"
    C = world_cage_coords(inner)
    nrm = np.array([tuple((inner.matrix_world.to_3x3() @ v.normal).normalized()) for v in inner.data.vertices])
    polys = [tuple(p.vertices) for p in inner.data.polygons]
    G = np.concatenate([mesh_co(o) for o in garment_obs])
    off = np.zeros(len(C))
    t_in = BVHTree.FromPolygons([tuple(c) for c in C], polys)
    for p in G:
        loc, n, fi, d = t_in.find_nearest(V(p))
        if (V(p) - loc).dot(n) > 0:
            for vi in polys[fi]:
                off[vi] = max(off[vi], d * tilt + pad)  # tilt: the face's vertex normals lean away
    ed = np.array([tuple(e.vertices) for e in inner.data.edges])
    for _ in range(smooth):  # grow-only smoothing keeps the shell even
        acc = np.zeros(len(C))
        cnt = np.zeros(len(C))
        np.add.at(acc, ed[:, 0], off[ed[:, 1]])
        np.add.at(acc, ed[:, 1], off[ed[:, 0]])
        np.add.at(cnt, ed[:, 0], 1)
        np.add.at(cnt, ed[:, 1], 1)
        off = np.maximum(off, 0.5 * off + 0.5 * acc / np.maximum(cnt, 1))
    for _ in range(6):  # whatever is still above the outer cage (cage-frame test) raises its face a step
        X = C + nrm * np.maximum(off, 0.004)[:, None]
        h, top, fi = cage_heights(C, X, polys, G, t_in)
        bad = h > top
        if not bad.any():
            break
        for k in np.where(bad)[0]:
            for vi in polys[fi[k]]:
                off[vi] = min(off[vi] + min(h[k] - top[k] + pad, 0.05), MAX_OUTER)
    off = np.maximum(off, 0.004)  # identical inner/outer cages confuse the deformer
    return me, C + nrm * off[:, None], off


def make_cage_pair(name, inner_src, garment_obs, coll):
    inner = bpy.data.objects.new(name + "_InnerCage", inner_src.data.copy())
    coll.objects.link(inner)
    inner.matrix_world = inner_src.matrix_world.copy()
    me, out, off = outer_cage(inner_src, garment_obs)
    outer = bpy.data.objects.new(name + "_OuterCage", me)
    coll.objects.link(outer)
    outer.matrix_world = Matrix.Identity(4)
    set_mesh_co(outer, out)
    for o in (inner, outer):
        o.display_type = "WIRE"
        o.hide_render = True
    return inner, outer, off


# ------------------------------------------------------------------------------------------------ body swap test
def uv_key(ob):
    """per vertex: its first UV, rounded (Roblox matches cages across bodies by UV)"""
    uv = ob.data.uv_layers.active.data
    key = {}
    for poly in ob.data.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            key.setdefault(vi, (round(uv[li].uv[0], 4), round(uv[li].uv[1], 4)))
    return key


def match_cages(a, b):
    """index map a->b by UV; falls back to nearest UV for the few that do not match exactly"""
    ka, kb = uv_key(a), uv_key(b)
    inv = {}
    for i, k in kb.items():
        inv.setdefault(k, i)
    kd = KDTree(len(kb))
    for i, k in kb.items():
        kd.insert((k[0], k[1], 0), i)
    kd.balance()
    m = np.zeros(len(a.data.vertices), int)
    miss = 0
    for i, k in ka.items():
        if k in inv:
            m[i] = inv[k]
        else:
            m[i] = kd.find((k[0], k[1], 0))[1]
            miss += 1
    return m, miss


def cage_tris(cage):
    me = cage.data
    me.calc_loop_triangles()
    T = np.zeros(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get("vertices", T)
    return T.reshape(-1, 3)


def _tri_frames(X, T):
    a, b, c = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    e1 = (b - a) / np.maximum(np.linalg.norm(b - a, axis=1), 1e-12)[:, None]
    e2 = np.cross(n, e1)
    return a, b, c, n, e1, e2, area


PARENT = {"UpperTorso": "LowerTorso", "Head": "UpperTorso"}
for _s in ("Left", "Right"):
    PARENT.update({_s + "UpperArm": "UpperTorso", _s + "LowerArm": _s + "UpperArm", _s + "Hand": _s + "LowerArm",
                   _s + "UpperLeg": "LowerTorso", _s + "LowerLeg": _s + "UpperLeg", _s + "Foot": _s + "LowerLeg"})


def near_bones(n):
    """a bone, its parent and its children: the cage area a garment on that bone may bind to"""
    return {n, PARENT.get(n)} | {c for c, p in PARENT.items() if p == n}


def tri_labels(X, T, bones):
    lab = assign(X, bones)
    out = []
    for t in T:
        names, counts = np.unique(lab[t], return_counts=True)
        out.append(names[np.argmax(counts)])
    return np.array(out)


def cage_deform_by_bone(P, dom, X0, X1, T, tlab, k=8):
    """cage_deform, but a point on bone b only binds to cage triangles of b's neighbourhood (an arm hanging next to
    the hip must not drag the tasset; a tasset must not bind to the hand)"""
    out = np.zeros_like(P)
    for b in set(dom):
        m = dom == b
        allow = np.isin(tlab, list(near_bones(b)))
        out[m] = cage_deform(P[m], X0, X1, T[allow], k)
    return out


def dominant_bone(ob):
    W = weights_of(ob)
    names = list(W)
    M = np.stack([W[n] for n in names], 1)
    return np.array(names)[np.argmax(M, 1)]


def cage_deform(P, X0, X1, T, k=8):
    """move points that were placed relative to cage X0 so they keep the same place relative to cage X1 (same
    topology T). Each point is tied to its k nearest cage triangles: barycentric foot + offset in the triangle's
    frame, rebuilt on X1 and blended by 1/d^2. This is the Roblox WrapLayer idea, done here so we can (a) carry
    garments from one body to another and (b) preview an item on any body before it goes to Studio."""
    a0, b0, c0, n0, e10, e20, A0 = _tri_frames(X0, T)
    a1, b1, c1, n1, e11, e21, A1 = _tri_frames(X1, T)
    cen = (a0 + b0 + c0) / 3
    kd = KDTree(len(cen))
    for i, p in enumerate(cen):
        kd.insert(p, i)
    kd.balance()
    J = np.array([[j for _, j, _ in kd.find_n(p, k)] for p in P])  # (N, k) triangle ids
    p = P[:, None, :]
    A, B, C, Nn = a0[J], b0[J], c0[J], n0[J]
    dot = lambda x, y: np.einsum("...i,...i->...", x, y)
    q = p - Nn * dot(p - A, Nn)[..., None]
    v0, v1, v2 = B - A, C - A, q - A
    d00, d01, d11, d20, d21 = dot(v0, v0), dot(v0, v1), dot(v1, v1), dot(v2, v0), dot(v2, v1)
    den = d00 * d11 - d01 * d01
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    bc = np.clip(np.stack([1 - v - w, v, w], -1), 0, None)
    bc /= np.maximum(bc.sum(-1, keepdims=True), 1e-12)
    foot0 = bc[..., :1] * A + bc[..., 1:2] * B + bc[..., 2:] * C
    off = p - foot0
    c1_, c2_, c3_ = dot(off, e10[J]), dot(off, e20[J]), dot(off, Nn)
    s = np.clip(np.sqrt(A1[J] / np.maximum(A0[J], 1e-12)), 0.8, 1.25)
    foot1 = bc[..., :1] * a1[J] + bc[..., 1:2] * b1[J] + bc[..., 2:] * c1[J]
    q1 = foot1 + s[..., None] * (c1_[..., None] * e11[J] + c2_[..., None] * e21[J] + c3_[..., None] * n1[J])
    wt = 1.0 / (dot(off, off) + 1e-4)
    return (q1 * wt[..., None]).sum(1) / wt.sum(1)[:, None]


def wrap_to(obs, src_coords, dst_coords, tris_idx, tlab=None):
    """deform objects placed on the cage at src_coords so the cage lands on dst_coords (same topology): what
    Roblox's WrapLayer does when an item made on the template body is worn by another body.
    tlab (tri_labels of the cage): bind each vertex only near its own bone (needs the garment's vertex groups)."""
    for o in obs:
        dom = dominant_bone(o) if tlab is not None else None
        for mod in list(o.modifiers):
            if mod.type == "ARMATURE":
                o.modifiers.remove(mod)
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        P = mesh_co(o)
        if tlab is not None:
            set_mesh_co(o, cage_deform_by_bone(P, dom, src_coords, dst_coords, tris_idx, tlab))
        else:
            set_mesh_co(o, cage_deform(P, src_coords, dst_coords, tris_idx))


# ------------------------------------------------------------------------------------------------ misc
def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in (parent or bpy.context.scene.collection).children]:
        (parent or bpy.context.scene.collection).children.link(c)
    return c
