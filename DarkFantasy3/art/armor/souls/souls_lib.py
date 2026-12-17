# souls_lib.py - the souls-like pass on top of the base armour (../ArmorSets.blend):
#   geometry: gothic fluting, dents, cracked plate with crystal erupting out of it, pointed couters/poleyns with cusped
#             fan wings, draped cloth with torn hems (tabards, cape, patches), mail skirt, belts/straps/buckles,
#             pouches, scabbard + sword, rope belt
#   materials: scanned PBR (Poly Haven CC0, souls/textures/) layered with edge wear, rust bleed, grime, mud and scorch
# Every new piece is rigid- or blend-skinned to R15 bones and carries 'rest' (shader coords that don't swim when posed)
# and 'wear'/'cavity' (convexity masks) like the base pieces.
import math, os, random, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import armor_lib as AL  # noqa: E402

TEX = os.path.join(HERE, "textures")


# ------------------------------------------------------------------------------------------------ small helpers
def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def world_np(ob):
    me = ob.data
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    return (M[:3, :3] @ co.T).T + M[:3, 3], M


def set_world_np(ob, P, M):
    inv = np.linalg.inv(M)
    co = (inv[:3, :3] @ P.T).T + inv[:3, 3]
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


def normals_np(ob, M):
    me = ob.data
    nr = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", nr)
    nr = (M[:3, :3] @ nr.reshape(-1, 3).T).T
    return nr / np.maximum(np.linalg.norm(nr, axis=1)[:, None], 1e-9)


def bvh_from(obs, skip_mats=("Crystal", "Glow", "Rune")):
    """BVH of the evaluated (rest pose) meshes in world space, without glowing/crystal faces"""
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys, off = [], [], 0
    for ob in obs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        M = ev.matrix_world
        names = [m.name if m else "" for m in me.materials]
        verts += [M @ v.co for v in me.vertices]
        for t in me.loop_triangles:
            mn = names[t.material_index] if t.material_index < len(names) else ""
            if any(s in mn for s in skip_mats):
                continue
            polys.append([i + off for i in t.vertices])
        off += len(me.vertices)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def hit_from(bvh, target, out, far=3.0):
    """surface point found by a ray from outside (target + out*far) back toward target"""
    out = V(out).normalized()
    h = bvh.ray_cast(V(target) + out * far, -out, far * 2)
    return (h[0], h[1]) if h[0] is not None else (None, None)


def new_mesh_object(name, bm, coll, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    return ob


def solidify(ob, th, offset=1.0, even=False):
    m = ob.modifiers.new("Sol", "SOLIDIFY")
    m.thickness, m.offset, m.use_even_offset = th, offset, even  # even offset explodes on collapsed hem rows
    AL.apply_mods(ob)


def bevel_mod(ob, w, seg=2):
    m = ob.modifiers.new("Bev", "BEVEL")
    m.width, m.segments, m.limit_method = w, seg, "ANGLE"
    AL.apply_mods(ob)


def finish_piece(ob, rig, bone=None, weight_fn=None, shade=True):
    """wear + rest attributes, skin to the rig (one bone rigid, or weight_fn(p) -> {bone: w})"""
    if shade:
        for p in ob.data.polygons:
            p.use_smooth = True
    AL.store_wear(ob)
    AL.store_rest(ob)
    ob.vertex_groups.clear()
    if bone:
        AL.rigid_to(ob, bone)
        ob["rides"] = bone
    else:
        P, _ = world_np(ob)
        groups = {}
        for i, p in enumerate(P):
            ws = weight_fn(V(p))
            tot = sum(ws.values()) or 1.0
            for b, w in ws.items():
                if w <= 1e-4:
                    continue
                g = groups.get(b) or ob.vertex_groups.new(name=b)
                groups[b] = g
                g.add([i], w / tot, "REPLACE")
        ob["rides"] = "blend:" + ",".join(sorted(groups))
    AL.bind(ob, rig)
    return ob


# ------------------------------------------------------------------------------------------------ geometry on plates
def flute(ob, a, b, count, amp, front=None, fan_pivot=None, fade=0.14, arc=None):
    """gothic fluting: sharp ridges with rounded channels, pushed out along the vertex normal on the OUTER face.
    limb mode: ridges run along the a->b axis, `count` around the full circle (front: only within +-arc deg of front).
    fan mode (fan_pivot): ridges radiate from a point (breastplates), front = the face direction."""
    P, M = world_np(ob)
    Nn = normals_np(ob, M)
    a, b = np.array(a), np.array(b)
    ax = (b - a) / np.linalg.norm(b - a)
    t = (P - a) @ ax / np.linalg.norm(b - a)
    radial = (P - a) - np.outer((P - a) @ ax, ax)
    rn = radial / np.maximum(np.linalg.norm(radial, axis=1)[:, None], 1e-9)
    outer = np.einsum("ij,ij->i", Nn, rn) > 0.35
    if fan_pivot is not None:
        fp = np.array(fan_pivot)
        f = np.array(front)
        side = np.cross(ax, f)  # perpendicular in the face plane
        d = P - fp
        theta = np.arctan2(d @ side, d @ ax)
        outer = np.einsum("ij,ij->i", Nn, f[None, :]) > 0.35
        r = np.linalg.norm(d - np.outer(d @ f, f), axis=1)
        tt = np.clip((t - 0.0), 0, 1)
        envelope = np.clip(r / 0.55, 0, 1) ** 0.8 * np.clip((1 - tt) / fade, 0, 1)
    else:
        f = np.array(front if front is not None else (0, -1, 0))
        f = f - ax * (f @ ax)
        f /= np.linalg.norm(f)
        s = np.cross(ax, f)
        theta = np.arctan2(rn @ s, rn @ f)
        envelope = np.clip(t / fade, 0, 1) * np.clip((1 - t) / fade, 0, 1)
        if arc is not None:
            envelope *= np.clip((math.radians(arc) - np.abs(theta)) / 0.35, 0, 1)
    ridge = (1 - np.abs(np.sin(theta * count / 2))) ** 2.2  # sharp crest at theta = 2*pi*k/count
    h = amp * ridge * envelope * outer
    P = P + Nn * h[:, None]
    set_world_np(ob, P, M)


def dents(ob, count, r_range, depth_range, seed, region=None):
    """hammered dents: smooth spherical dips pushed along the inward surface normal (both faces move, thickness kept)"""
    rnd = random.Random(seed)
    P, M = world_np(ob)
    Nn = normals_np(ob, M)
    Ni = np.where(region(P) if region else np.ones(len(P), bool))[0]
    if len(Ni) == 0:
        return
    for _ in range(count):
        i = rnd.choice(list(Ni))
        c, n = P[i].copy(), Nn[i].copy()
        if n @ (c - P.mean(0)) < 0:  # pick from the outer face only
            continue
        r = rnd.uniform(*r_range)
        dep = rnd.uniform(*depth_range)
        d = np.linalg.norm(P - c, axis=1)
        w = np.clip(1 - (d / r) ** 2, 0, 1) ** 2
        P = P - np.outer(w * dep, n)
    set_world_np(ob, P, M)


def crack_eruption(ob, center_hint, out, coll_bvh, crystal_mat, seed, size=1.0, count=7, spread=0.55):
    """the plate splits and crystal erupts through it: bulge + peeled lips, a 'crack' mask for the shader, and a
    cluster of crystal shards rooted in the split, leaning out of it. Returns the surface point."""
    p, n = hit_from(bvh_from([ob]), center_hint, out)
    if p is None:
        print("!! crack missed", ob.name, center_hint)
        return None
    rnd = random.Random(seed)
    P, M = world_np(ob)
    c = np.array(p)
    nn = np.array(n)
    R = 0.20 * size
    d = np.linalg.norm(P - c, axis=1)
    # jagged peel: plate lifts toward the split, with noisy lips
    ang = np.arctan2((P - c) @ np.array(V(n).orthogonal().normalized()), (P - c) @ np.array(V(n).cross(V(n).orthogonal()).normalized()))
    jag = 0.65 + 0.35 * np.abs(np.sin(ang * 5 + seed)) * np.abs(np.cos(ang * 3.0 + seed * 0.7))
    w = np.clip(1 - d / (R * 1.3 * jag), 0, 1)
    P = P + np.outer(w ** 1.5 * 0.05 * size, nn)
    set_world_np(ob, P, M)
    me = ob.data
    a = me.attributes.get("crack") or me.attributes.new("crack", "FLOAT", "POINT")
    old = np.zeros(len(me.vertices))
    a.data.foreach_get("value", old)
    a.data.foreach_set("value", np.maximum(old, np.clip(1 - d / (R * 1.8 * jag), 0, 1)))
    # the cluster: one main shard and smaller ones, all leaning out of the split
    bm = bmesh.new()
    vn = V(n)
    t1 = vn.orthogonal().normalized()
    t2 = vn.cross(t1)
    for k in range(count):
        main = k == 0
        aa = rnd.uniform(0, 2 * math.pi)
        rr = 0 if main else rnd.uniform(0.02, 0.11) * size
        base = V(p) + (t1 * math.cos(aa) + t2 * math.sin(aa)) * rr - vn * 0.03
        lean = (t1 * math.cos(aa) + t2 * math.sin(aa)) * (spread * rnd.uniform(0.4, 1.0) if not main else 0.15)
        dvec = (vn + lean).normalized()
        L = (0.50 if main else rnd.uniform(0.14, 0.32)) * size
        AL.crystal(bm, base, dvec, L, L * rnd.uniform(0.15, 0.22), sides=rnd.choice((5, 6)), seed=seed * 31 + k,
                   mat=0, sink=0.25)
    cob = new_mesh_object(ob.name + "_cx", bm, coll_bvh, [crystal_mat])
    return cob


def shrink_islands(ob, mat_key, factor, anchor):
    """scale every connected island of faces using a material named *mat_key* toward the island's vertex nearest
    `anchor` (tones the old crystal fans down to shards growing out of the plate)"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    idx = {i for i, m in enumerate(ob.data.materials) if m and mat_key in m.name}
    faces = [f for f in bm.faces if f.material_index in idx]
    seen = set()
    M = ob.matrix_world
    Mi = M.inverted()
    A = Mi @ V(anchor)
    for f0 in faces:
        if f0.index in seen:
            continue
        stack, isl = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen and g.material_index in idx:
                        seen.add(g.index)
                        stack.append(g)
        verts = {v for f in isl for v in f.verts}
        root = min(verts, key=lambda v: (v.co - A).length).co.copy()
        for v in verts:
            v.co = root + (v.co - root) * factor
    bm.to_mesh(ob.data)
    bm.free()


def join_into(target, extra):
    """join `extra` meshes into target (materials remapped by name)"""
    extra = [e for e in extra if e is not None]
    if not extra:
        return
    for e in extra:
        if e is None:
            continue
        for m in e.data.materials:
            if m.name not in [x.name for x in target.data.materials]:
                target.data.materials.append(m)
    with bpy.context.temp_override(active_object=target, selected_editable_objects=[target] + [e for e in extra if e]):
        bpy.ops.object.join()


# ------------------------------------------------------------------------------------------------ gothic plate parts
def leaf_plate(bm, center, nrm, up, width, height, dome=0.04, cusps=4, cusp_depth=0.10, ribs=7, rib_h=0.012,
               bend=0.05, mat=0, n_phi=72, n_rho=7):
    """a pointed gothic fan plate (couter/poleyn wing): vesica outline with cusped (scalloped) edge, domed, with
    radial ribs. Single surface; solidify afterwards."""
    nrm, up = V(nrm).normalized(), V(up)
    up = (up - nrm * up.dot(nrm)).normalized()
    rt = up.cross(nrm)
    center = V(center)
    rings = []
    cv = bm.verts.new(center + nrm * dome)
    for k in range(1, n_rho + 1):
        rho = k / n_rho
        ring = []
        for j in range(n_phi):
            ph = 2 * math.pi * j / n_phi
            m = 1 - cusp_depth * abs(math.sin(cusps * ph))
            x = width * math.cos(ph) * abs(math.cos(ph)) ** 0.55 * m * rho
            y = height * math.sin(ph) * m * rho
            rib = rib_h * (1 - abs(math.sin(ribs * ph / 2))) ** 4 * min(1, rho * 2.5) * (1 - rho * 0.6)
            h = dome * (1 - rho ** 2) + rib - bend * (x / width) ** 2
            ring.append(bm.verts.new(center + rt * x + up * y + nrm * h))
        rings.append(ring)
    out = []
    for j in range(n_phi):
        out.append(bm.faces.new((cv, rings[0][j], rings[0][(j + 1) % n_phi])))
    for k in range(n_rho - 1):
        A, B = rings[k], rings[k + 1]
        for j in range(n_phi):
            out.append(bm.faces.new((A[j], B[j], B[(j + 1) % n_phi], A[(j + 1) % n_phi])))
    for f in out:
        f.material_index = mat
    return out


def pointed_cop(bm, base, axis, r, point_len, point_dir=None, mat=0, seg=24):
    """a domed cop (couter/poleyn cup) with a forged point: dome along `axis`, spike toward point_dir"""
    axis = V(axis).normalized()
    prof = [(r, 0.0), (r * 0.98, r * 0.18), (r * 0.88, r * 0.38), (r * 0.66, r * 0.58), (r * 0.36, r * 0.70)]
    AL.lathe(bm, V(base), axis, prof, seg=seg, mat=mat, cap=False)
    pd = V(point_dir).normalized() if point_dir is not None else axis
    tip0 = V(base) + axis * r * 0.62
    AL.lathe(bm, tip0, pd, [(r * 0.40, -0.02), (r * 0.30, point_len * 0.35), (r * 0.12, point_len * 0.8),
                            (0.0, point_len)], seg=10, mat=mat, cap=True)


# ------------------------------------------------------------------------------------------------ cloth
def drape(name, bvh, coll, mats, top_c, right, down, out, w_top, length, flare=0.3, gap=0.03, nu=44, nv=40,
          folds=5.0, fold_amp=0.035, tears=4, tear_depth=0.22, seed=0, thick=0.016, cling=0.0, top_curve=0.0):
    """a hanging cloth panel draped over whatever is behind it (rays from `out` side), falling straight below the
    widest point, with folds that grow toward the hem and a torn, frayed hem. Stores 'hem' (0 top -> 1 hem)."""
    rnd = random.Random(seed)
    right, down, out = V(right).normalized(), V(down).normalized(), V(out).normalized()
    top_c = V(top_c)
    # hem profile: V-shaped rips, ragged columns and fraying threads
    S = np.linspace(0, 1, nu)
    tmax = np.ones(nu)
    for _ in range(tears):
        sc, ww, dd = rnd.uniform(0.05, 0.95), rnd.uniform(0.04, 0.13), rnd.uniform(0.3, 1.0) * tear_depth
        tmax -= dd * np.clip(1 - np.abs(S - sc) / ww, 0, 1) ** 1.3
    tmax -= np.array([rnd.uniform(0, 0.035) for _ in S])
    tmax -= np.array([0.022 if (i % 2) else 0.0 for i in range(nu)])  # threads
    tmax = np.clip(tmax, 0.35, 1.0)
    phase = [rnd.uniform(0, 6.28) for _ in range(4)]
    bm = bmesh.new()
    grid = []
    hprev = [None] * nu
    for j in range(nv):
        t = j / (nv - 1)
        row = []
        for i, s in enumerate(S):
            te = t * tmax[i]
            w = w_top * (1 + flare * te)
            x = (s - 0.5) * 2 * w
            p0 = top_c + right * x + down * (te * length + top_curve * (2 * (s - 0.5)) ** 2)
            hp, _ = hit_from(bvh, p0, out)
            h = (hp - p0).dot(out) + gap if hp is not None else (hprev[i] if hprev[i] is not None else gap)
            if hprev[i] is not None:
                h = max(h, hprev[i] - cling * (1.0 / nv))  # hangs: never tucks back in below the widest point
            hprev[i] = h
            fold = fold_amp * smooth(0.0, 0.45, te) * (0.35 + 0.65 * te) * (
                0.5 + 0.5 * math.sin(2 * math.pi * folds * s + phase[0] + 0.8 * math.sin(3 * te + phase[1]))
                + 0.35 * (0.5 + 0.5 * math.sin(2 * math.pi * folds * 2.7 * s + phase[2] + 2.2 * te))
                + 0.15 * (0.5 + 0.5 * math.sin(2 * math.pi * folds * 6.1 * s + phase[3] - 3.0 * te)))
            row.append(bm.verts.new(p0 + out * (h + fold)))
        grid.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    ob = new_mesh_object(name, bm, coll, mats)
    solidify(ob, thick, offset=-1.0)
    # hem attribute from position along `down`
    P, M = world_np(ob)
    hem = np.clip(((P - np.array(top_c)) @ np.array(down)) / length, 0, 1)
    a = ob.data.attributes.new("hem", "FLOAT", "POINT")
    a.data.foreach_set("value", hem)
    return ob


def ring_band(name, bvh, coll, mats, a, b, t, height, gap, thick, tilt=0.0, tilt_dir=0.0, seg=64, front=(0, -1, 0),
              rows=3):
    """a strap/belt around an axis: hugs whatever is under it (rays toward the axis). Returns (object, ring samples)"""
    a, b = V(a), V(b)
    ax = (b - a).normalized()
    c = a.lerp(b, t)
    f = V(front)
    f = (f - ax * f.dot(ax)).normalized()
    s = ax.cross(f)
    bm = bmesh.new()
    rings, samples = [], []
    for k in range(rows):
        dz = (k / (rows - 1) - 0.5) * height
        ring = []
        for j in range(seg):
            al = 2 * math.pi * j / seg
            d = f * math.cos(al) + s * math.sin(al)
            cc = c + ax * (dz + tilt * math.cos(al - tilt_dir))
            hp, _ = hit_from(bvh, cc, d, far=0.33)  # short rays: hug this limb, never the next one
            p = (hp + d * gap) if hp is not None else (cc + d * 0.3)
            ring.append(p)
        rings.append(ring)
    # smooth radially (straps pull taut over hollows)
    for ring in rings:
        sm = [(ring[j - 1] + ring[j] * 2 + ring[(j + 1) % seg]) / 4 for j in range(seg)]
        for j in range(seg):
            ring[j] = sm[j]
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    for k in range(rows - 1):
        for j in range(seg):
            bm.faces.new((vs[k][j], vs[k][(j + 1) % seg], vs[k + 1][(j + 1) % seg], vs[k + 1][j]))
    samples = rings[rows // 2]
    ob = new_mesh_object(name, bm, coll, mats)
    solidify(ob, thick, offset=1.0)
    return ob, samples, (c, ax, f, s)


def buckle(bm, p, n, up, w, h, bar=0.012, depth=0.012, mat=0):
    """a forged rectangular buckle frame with a prong, lying on the surface"""
    n, up = V(n).normalized(), V(up)
    up = (up - n * up.dot(n)).normalized()
    rt = up.cross(n)
    p = V(p)
    for (cx, cy, sx, sy) in ((0, h / 2, w / 2, bar / 2), (0, -h / 2, w / 2, bar / 2),
                             (w / 2, 0, bar / 2, h / 2), (-w / 2, 0, bar / 2, h / 2), (0, 0, bar * 0.35, h / 2 * 0.95)):
        box(bm, p + rt * cx + up * cy + n * depth / 2, rt * sx, up * sy, n * depth / 2, mat)


def box(bm, c, ex, ey, ez, mat=0):
    """oriented box: center and half-extent vectors"""
    c = V(c)
    vs = [bm.verts.new(c + ex * i + ey * j + ez * k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    out = []
    for q in idx:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mat
        out.append(f)
    return out


def tube(bm, pts, radii, seg=8, mat=0, cap=True):
    """a swept round tube along points"""
    pts = [V(p) for p in pts]
    rings = []
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        x = d.orthogonal().normalized() if k == 0 else (x - d * x.dot(d)).normalized()
        y = d.cross(x)
        r = radii[k] if isinstance(radii, (list, tuple)) else radii
        rings.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in
                      np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    out = []
    for k in range(len(rings) - 1):
        for j in range(seg):
            out.append(bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j])))
    if cap:
        out.append(bm.faces.new(list(reversed(rings[0]))))
        out.append(bm.faces.new(rings[-1]))
    for f in out:
        f.material_index = mat
        f.smooth = True
    return out


def rope(bm, path, r=0.011, twist=40.0, mat=0, closed=True):
    """two-strand twisted rope along a path of points"""
    n = len(path)
    P = [V(p) for p in path] + ([V(path[0])] if closed else [])
    for strand in (0, 1):
        pts = []
        x = None
        for k, p in enumerate(P):
            d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
            x = d.orthogonal().normalized() if x is None else (x - d * x.dot(d)).normalized()
            y = d.cross(x)
            be = k / max(n, 1) * twist + strand * math.pi
            pts.append(p + (x * math.cos(be) + y * math.sin(be)) * r * 0.75)
        tube(bm, pts, r * 0.85, seg=6, mat=mat, cap=not closed)


def pouch(bm, p, n, up, w, h, d, mat=0, flap_mat=0, seed=0):
    """a leather pouch hanging on a belt: soft rounded body + flap + toggle"""
    n, up = V(n).normalized(), V(up)
    up = (up - n * up.dot(n)).normalized()
    rt = up.cross(n)
    p = V(p)
    # body: a squashed lathe-ish block built from a subdivided box (rounded later by the piece's subsurf)
    box(bm, p + n * d / 2 - up * h / 2, rt * w / 2, up * h / 2, n * d / 2, mat)
    box(bm, p + n * (d + 0.008) - up * h * 0.28, rt * w / 2 * 1.04, up * h * 0.30, n * 0.008, flap_mat)
    box(bm, p + n * (d + 0.02) - up * h * 0.55, rt * 0.012, up * 0.025, n * 0.012, flap_mat)


def scabbard_and_sword(bm, top, tip, flat_n, mats, blade_w=0.085, grip_len=0.36):
    """a leather scabbard (lens section, metal locket and chape) from top to tip, a sword hilt above it.
    mats: dict leather, metal, grip"""
    top, tip = V(top), V(tip)
    d = (tip - top).normalized()
    fn = V(flat_n)
    fn = (fn - d * fn.dot(d)).normalized()
    w = d.cross(fn)
    L = (tip - top).length
    rings = []
    K = 18
    for k in range(K + 1):
        t = k / K
        c = top + d * L * t
        ww = blade_w * (1 - 0.45 * t ** 1.5)
        th = 0.028 * (1 - 0.3 * t)
        ring = []
        for j in range(12):
            a = 2 * math.pi * j / 12
            ring.append(bm.verts.new(c + w * math.cos(a) * ww + fn * math.sin(a) * th * (abs(math.cos(a)) ** 0.0 * 0.6 + 0.4)))
        rings.append(ring)
    for k in range(K):
        for j in range(12):
            f = bm.faces.new((rings[k][j], rings[k][(j + 1) % 12], rings[k + 1][(j + 1) % 12], rings[k + 1][j]))
            f.material_index = mats["leather"]
            f.smooth = True
    f = bm.faces.new(rings[-1])
    f.material_index = mats["metal"]
    # locket (top band) and chape (tip cap): slightly larger metal sleeves
    for (t0, t1, s) in ((0.0, 0.07, 1.12), (0.90, 1.0, 1.10)):
        c0, c1 = top + d * L * t0, top + d * L * t1
        ww = blade_w * (1 - 0.45 * ((t0 + t1) / 2) ** 1.5) * s
        box(bm, (c0 + c1) / 2, w * ww, fn * 0.034 * s, d * (L * (t1 - t0) / 2), mats["metal"])
    # hilt: crossguard, grip, pommel
    g0 = top - d * 0.02
    box(bm, g0 - d * 0.02, w * 0.20, fn * 0.03, d * 0.022, mats["metal"])
    for side in (-1, 1):  # down-turned quillon tips
        box(bm, g0 + w * side * 0.20 + d * 0.02, w * 0.03, fn * 0.03, d * 0.04, mats["metal"])
    tube(bm, [g0 - d * 0.04, g0 - d * (0.04 + grip_len)], [0.034, 0.03], seg=10, mat=mats["grip"])
    AL.lathe(bm, g0 - d * (0.04 + grip_len), -d, [(0.03, 0.0), (0.055, 0.035), (0.05, 0.07), (0.0, 0.09)], seg=12,
             mat=mats["metal"])


# ------------------------------------------------------------------------------------------------ materials
def img(name, noncolor):
    path = os.path.join(TEX, name)
    im = bpy.data.images.get(name) or bpy.data.images.load(path)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def scan(m, tid, vec, x, y, maps=("diffuse", "rough", "nor_gl")):
    """box-projected scan maps at `vec` (rest-space coords), returns dict of outputs"""
    o = {}
    for k, mp in enumerate(maps):
        ext = "png" if mp == "nor_gl" else "jpg"
        t = AL.N(m, "ShaderNodeTexImage", x, y - k * 280)
        t.image = img(f"{tid}_{mp}.{ext}", mp != "diffuse")
        t.projection = "BOX"
        t.projection_blend = 0.3
        AL.L(m, vec, t.inputs["Vector"])
        o[mp] = t.outputs["Color"]
    return o


def scaled_rest(m, scale, x, y, rot=0.0):
    r = AL.attr(m, "rest", x - 200, y).outputs["Vector"]
    mp = AL.N(m, "ShaderNodeMapping", x, y)
    AL.L(m, r, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (rot, rot * 0.7, rot * 1.3)
    return mp.outputs[0], r


def lum_tint(m, col, tint, sat, x, y):
    hsv = AL.N(m, "ShaderNodeHueSaturation", x, y)
    hsv.inputs["Saturation"].default_value = sat
    AL.L(m, col, hsv.inputs["Color"])
    mul = AL.N(m, "ShaderNodeMix", x + 180, y)
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    AL.L(m, hsv.outputs[0], mul.inputs[6])
    mul.inputs[7].default_value = tuple(tint) + (1.0,)
    return mul.outputs[2]


def sep_z(m, vec, x, y):
    s = AL.N(m, "ShaderNodeSeparateXYZ", x, y)
    AL.L(m, vec, s.inputs[0])
    return s.outputs["Z"]


def fresh(name):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def mat_plate(name, tone, edge_col=(0.50, 0.50, 0.52), rough=(0.42, 0.66), rust=0.6, mud=0.6, mud_top=1.75,
              crack_glow=None, seed=0.0, steel="rusty_metal_04", scratch=0.55, cav_grime=0.85):
    """worn plate: scanned pitted steel blackened to `tone`, bright scratched edges, rust in cavities bleeding down in
    streaks, grime, mud splashed up the legs, optional glowing crack network ('crack' attribute)."""
    m = fresh(name)
    p = AL.principled(m)
    vec, rest = scaled_rest(m, 1.1, -2400, 0, rot=seed)
    st = scan(m, steel, vec, -2100, 600)
    ru = scan(m, "rust_coarse_01", vec, -2100, -300)
    mu = scan(m, "brown_mud", vec, -2100, -1200)
    wear = AL.attr(m, "wear", -2100, 1100).outputs["Fac"]
    cav = AL.attr(m, "cavity", -2100, 1250).outputs["Fac"]
    z = sep_z(m, rest, -2100, 1400)
    base = lum_tint(m, st["diffuse"], tone, 0.15, -1800, 600)
    # scratches: fine stretched lines in two directions
    sc1 = AL.maprange(m, AL.stretched_noise(m, rest, 55.0, (1.0, 1.0, 22.0), -1800, 900), 0.66, 0.72, 0, 1, -1600, 900)
    sc2 = AL.maprange(m, AL.stretched_noise(m, rest, 48.0, (20.0, 1.0, 1.0), -1800, 1050), 0.67, 0.73, 0, 1, -1600, 1050)
    scr = AL.mathn(m, "MAXIMUM", sc1, sc2, -1450, 950)
    edge = AL.maprange(m, wear, 0.10, 0.55, 0, 1, -1600, 1150)
    edge_n = AL.mathn(m, "MULTIPLY", edge, AL.maprange(m, AL.noise(m, rest, 9.0, -1800, 1300, detail=4), 0.35, 0.6, 0.2, 1.0, -1600, 1300), -1450, 1200, clamp=True)
    bright = AL.mathn(m, "MAXIMUM", edge_n, AL.mathn(m, "MULTIPLY", scr, scratch, -1300, 950), -1250, 1050, clamp=True)
    col = AL.mixc(m, bright, base, edge_col, -1100, 700)
    # grime in cavities
    grime = AL.maprange(m, cav, 0.05, 0.6, 0, cav_grime, -1600, 1450)
    col = AL.mixc(m, grime, col, (0.01, 0.009, 0.008), -950, 700)
    # rust: cavities + downward bleed streaks below them, broken up by a large mask
    streak = AL.maprange(m, AL.stretched_noise(m, rest, 6.0, (2.5, 2.5, 0.18), -1800, -700), 0.55, 0.75, 0, 1, -1600, -700)
    patch = AL.maprange(m, AL.noise(m, rest, 1.6, -1800, -850, detail=3), 0.45, 0.65, 0, 1, -1600, -850)
    rmask = AL.mathn(m, "ADD", AL.mathn(m, "MULTIPLY", cav, 1.6, -1450, -600), AL.mathn(m, "MULTIPLY", streak, patch, -1450, -750), -1300, -650)
    rmask = AL.mathn(m, "MULTIPLY", rmask, rust, -1150, -650, clamp=True)
    rcol = lum_tint(m, ru["diffuse"], (0.55, 0.42, 0.36), 0.75, -1800, -300)
    col = AL.mixc(m, rmask, col, rcol, -800, 500)
    # mud: splashed up from the ground, thinning out with height
    mz = AL.maprange(m, z, 0.15, mud_top, 1.0, 0.0, -1600, 1550)
    splat = AL.maprange(m, AL.noise(m, rest, 7.0, -1800, 1700, detail=6, rough=0.7), 0.42, 0.62, 0, 1, -1600, 1700)
    mmask = AL.mathn(m, "MULTIPLY", AL.mathn(m, "MULTIPLY", mz, splat, -1450, 1600), mud * 1.6, -1300, 1600, clamp=True)
    mcol = lum_tint(m, mu["diffuse"], (0.45, 0.40, 0.34), 0.6, -1800, -1200)
    col = AL.mixc(m, mmask, col, mcol, -650, 500)
    # roughness: never flat - scan roughness remapped, polished edges, rough rust/mud/grime
    rg = AL.maprange(m, st["rough"], 0.0, 1.0, rough[0], rough[1], -1100, 200)
    rg = AL.mixc(m, AL.mathn(m, "MULTIPLY", edge_n, 0.7, -1000, 100), rg, (0.26, 0.26, 0.26), -900, 200)
    rg = AL.mixc(m, rmask, rg, (0.88, 0.88, 0.88), -750, 200)
    rg = AL.mixc(m, mmask, rg, (0.93, 0.93, 0.93), -600, 200)
    met = AL.mathn(m, "SUBTRACT", 1.0, AL.mathn(m, "MAXIMUM", AL.mathn(m, "MULTIPLY", rmask, 0.8, -900, -100), mmask, -750, -100), -600, -100, clamp=True)
    # normal: scanned steel + rust relief
    nm = AL.N(m, "ShaderNodeNormalMap", -900, -400)
    nm.inputs["Strength"].default_value = 0.55
    AL.L(m, st["nor_gl"], nm.inputs["Color"])
    bp = AL.N(m, "ShaderNodeBump", -600, -400)
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.004
    AL.L(m, AL.mathn(m, "ADD", AL.mathn(m, "MULTIPLY", rmask, 0.6, -800, -550), AL.mathn(m, "MULTIPLY", mmask, 0.8, -800, -650), -700, -600), bp.inputs["Height"])
    AL.L(m, nm.outputs[0], bp.inputs["Normal"])
    if crack_glow is not None:
        crack = AL.attr(m, "crack", -2100, 1850).outputs["Fac"]
        # a few jagged fissures: noise-warped voronoi edges, thinning out away from the split
        warp = AL.N(m, "ShaderNodeTexNoise", -2000, 2000)
        AL.L(m, rest, warp.inputs["Vector"])
        warp.inputs["Scale"].default_value = 4.0
        warp.inputs["Detail"].default_value = 6.0
        mixv = AL.N(m, "ShaderNodeMix", -1850, 2000)
        mixv.data_type = "VECTOR"
        mixv.inputs[0].default_value = 0.35
        AL.L(m, rest, mixv.inputs[4])
        AL.L(m, warp.outputs["Color"], mixv.inputs[5])
        vor = AL.N(m, "ShaderNodeTexVoronoi", -1700, 1900)
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 7.0
        AL.L(m, mixv.outputs[1], vor.inputs["Vector"])
        cr = AL.mathn(m, "POWER", crack, 1.6, -1700, 2100)
        width = AL.maprange(m, cr, 0.0, 1.0, 0.0, 0.03, -1550, 2100)
        lines = AL.mathn(m, "LESS_THAN", vor.outputs["Distance"], width, -1500, 1950)
        cm = AL.mathn(m, "MULTIPLY", lines, AL.maprange(m, crack, 0.2, 0.8, 0, 1, -1600, 2050), -1400, 1950, clamp=True)
        scorch = AL.maprange(m, cr, 0.0, 0.8, 0, 0.85, -1400, 2100)
        col = AL.mixc(m, scorch, col, (0.016, 0.014, 0.018), -500, 500)
        col = AL.mixc(m, cm, col, (0.02, 0.01, 0.03), -400, 500)
        AL.L(m, AL.mathn(m, "MULTIPLY", cm, 0.16, -1300, 1950), p.inputs["Emission Strength"])
        p.inputs["Emission Color"].default_value = tuple(crack_glow) + (1.0,)
        bp2 = AL.N(m, "ShaderNodeBump", -400, -400)
        bp2.inputs["Strength"].default_value = 0.8
        bp2.inputs["Distance"].default_value = 0.01
        bp2.invert = True
        AL.L(m, cm, bp2.inputs["Height"])
        AL.L(m, bp.outputs[0], bp2.inputs["Normal"])
        bp = bp2
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, rg, p.inputs["Roughness"])
    AL.L(m, met, p.inputs["Metallic"])
    AL.L(m, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_leather(name, tint, mud=0.4, seed=0.0):
    m = fresh(name)
    p = AL.principled(m)
    vec, rest = scaled_rest(m, 2.2, -1800, 0, rot=seed)
    le = scan(m, "brown_leather", vec, -1500, 300)
    mu = scan(m, "brown_mud", vec, -1500, -600, maps=("diffuse",))
    wear = AL.attr(m, "wear", -1500, 700).outputs["Fac"]
    z = sep_z(m, rest, -1500, 850)
    col = lum_tint(m, le["diffuse"], tint, 0.55, -1200, 300)
    scuff = AL.mathn(m, "MULTIPLY", AL.maprange(m, wear, 0.15, 0.6, 0, 0.6, -1200, 700),
                     AL.maprange(m, AL.noise(m, rest, 11.0, -1400, 1000, detail=4), 0.4, 0.6, 0.3, 1, -1200, 1000), -1050, 800)
    col = AL.mixc(m, scuff, col, (0.20, 0.16, 0.12), -900, 300)
    mz = AL.mathn(m, "MULTIPLY", AL.maprange(m, z, 0.2, 2.0, 1, 0, -1200, 1150),
                  AL.maprange(m, AL.noise(m, rest, 6.0, -1400, 1300, detail=5), 0.45, 0.6, 0, 1, -1200, 1300), -1050, 1200)
    mz = AL.mathn(m, "MULTIPLY", mz, mud * 1.5, -900, 1200, clamp=True)
    col = AL.mixc(m, mz, col, lum_tint(m, mu["diffuse"], (0.45, 0.4, 0.34), 0.6, -1200, -600), -750, 300)
    rg = AL.maprange(m, le["rough"], 0, 1, 0.50, 0.85, -900, 0)
    rg = AL.mixc(m, mz, rg, (0.95, 0.95, 0.95), -700, 0)
    nm = AL.N(m, "ShaderNodeNormalMap", -700, -300)
    nm.inputs["Strength"].default_value = 0.8
    AL.L(m, le["nor_gl"], nm.inputs["Color"])
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, rg, p.inputs["Roughness"])
    AL.L(m, nm.outputs[0], p.inputs["Normal"])
    p.inputs["Metallic"].default_value = 0.0
    return m


def mat_cloth(name, tint, tex="rough_linen", scale=2.4, grime=0.8, scorch=0.5, sat=0.5, seed=0.0, mud=0.5,
              quilt=0.0, stains=1.0, breakup=0.0, hem_lo=0.65):
    """weathered cloth: scanned weave, mottled stains, dark wet grime soaking up from the hem, charred scorch
    patches, mud; quilt > 0 adds gambeson quilting channels"""
    m = fresh(name)
    p = AL.principled(m)
    vec, rest = scaled_rest(m, scale, -1900, 0, rot=seed)
    cl = scan(m, tex, vec, -1600, 300)
    mu = scan(m, "brown_mud", vec, -1600, -600, maps=("diffuse",))
    hem = AL.attr(m, "hem", -1600, 700).outputs["Fac"]
    z = sep_z(m, rest, -1600, 850)
    col = lum_tint(m, cl["diffuse"], tint, sat, -1300, 300)
    # faded/sun-bleached variation and blotchy old stains (cloth is never one flat value)
    fade = AL.maprange(m, AL.noise(m, rest, 1.2, -1500, 1000, detail=3), 0.35, 0.7, 1.0 - 0.45 * stains, 1.0 + 0.35 * stains, -1300, 1000)
    blot = AL.maprange(m, AL.noise(m, rest, 4.5, -1500, 900, detail=8, rough=0.7), 0.5, 0.62, 1.0, 1.0 - 0.45 * stains, -1300, 900)
    fade = AL.mathn(m, "MULTIPLY", fade, blot, -1200, 950)
    if breakup:
        # large-scale value break (armour pass 3): broad darker/lighter fields across a whole garment, so cloth on the
        # blocky body never reads as one flat value at 8-10 studs (p50 -> p90 >= 40 levels after the bake)
        # darker broad fields (never lighter than the base: light blotches read as camouflage), and the worn crests of
        # folds, dags, hems and seams rubbed lighter (the souls 'wear' curvature): value that follows the form
        big = AL.maprange(m, AL.noise(m, rest, 0.6, -1500, 1250, detail=2), 0.35, 0.65,
                          1.0 - 0.5 * breakup, 1.0, -1300, 1250)
        fade = AL.mathn(m, "MULTIPLY", fade, big, -1200, 1250)
        wr = AL.maprange(m, AL.attr(m, "wear", -1500, 1400).outputs["Fac"], 0.12, 0.55, 1.0, 1.0 + 1.6 * breakup,
                         -1300, 1400)
        fade = AL.mathn(m, "MULTIPLY", fade, wr, -1200, 1400)
        cv = AL.maprange(m, AL.attr(m, "cavity", -1500, 1550).outputs["Fac"], 0.10, 0.50, 1.0, 1.0 - 0.6 * breakup,
                         -1300, 1550)  # fold valleys and under-laps darker
        fade = AL.mathn(m, "MULTIPLY", fade, cv, -1200, 1550)
    mul = AL.N(m, "ShaderNodeMix", -1100, 500)
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    AL.L(m, col, mul.inputs[6])
    cmb = AL.N(m, "ShaderNodeCombineColor", -1250, 600)
    for k in range(3):
        AL.L(m, fade, cmb.inputs[k])
    AL.L(m, cmb.outputs[0], mul.inputs[7])
    col = mul.outputs[2]
    # grime soaking up from the hem (ragged edge)
    gn = AL.noise(m, rest, 5.0, -1500, 1150, detail=5)
    gmask = AL.mathn(m, "MULTIPLY", AL.maprange(m, AL.mathn(m, "ADD", hem, AL.mathn(m, "MULTIPLY", gn, 0.35, -1300, 1150), -1150, 1100), hem_lo, 1.15, 0, 1, -1000, 1100), grime, -850, 1100, clamp=True)
    col = AL.mixc(m, gmask, col, (0.018, 0.015, 0.012), -900, 300)
    # mud splashes low down
    mz = AL.mathn(m, "MULTIPLY", AL.maprange(m, z, 0.2, 1.6, 1, 0, -1300, 1300),
                  AL.maprange(m, AL.noise(m, rest, 8.0, -1500, 1450, detail=6), 0.48, 0.62, 0, 1, -1300, 1450), -1150, 1350)
    mz = AL.mathn(m, "MULTIPLY", mz, mud * 1.5, -1000, 1350, clamp=True)
    col = AL.mixc(m, mz, col, lum_tint(m, mu["diffuse"], (0.42, 0.37, 0.31), 0.6, -1300, -600), -750, 300)
    # scorch: charred patches with a brown singed halo
    sn = AL.noise(m, rest, 2.4, -1500, 1650, detail=6, rough=0.65)
    halo = AL.mathn(m, "MULTIPLY", AL.maprange(m, sn, 0.60, 0.68, 0, 1, -1300, 1650), scorch, -1150, 1650, clamp=True)
    char = AL.mathn(m, "MULTIPLY", AL.maprange(m, sn, 0.66, 0.70, 0, 1, -1300, 1800), scorch, -1150, 1800, clamp=True)
    col = AL.mixc(m, halo, col, (0.06, 0.035, 0.018), -600, 300)
    col = AL.mixc(m, char, col, (0.006, 0.005, 0.005), -450, 300)
    rg = AL.maprange(m, cl["rough"], 0, 1, 0.78, 0.98, -700, 0)
    rg = AL.mixc(m, gmask, rg, (0.70, 0.70, 0.70), -550, 0)  # damp hem is a touch less rough
    nm = AL.N(m, "ShaderNodeNormalMap", -600, -300)
    nm.inputs["Strength"].default_value = 1.4
    AL.L(m, cl["nor_gl"], nm.inputs["Color"])
    nrm_out = nm.outputs[0]
    if quilt:
        # diamond quilting: two crossed wave bands in rest space, stitched channels sink and darken
        def band(rot):
            mp = AL.N(m, "ShaderNodeMapping", -900, -700)
            AL.L(m, rest, mp.inputs["Vector"])
            mp.inputs["Rotation"].default_value = (0, rot, 0)
            w = AL.N(m, "ShaderNodeTexWave", -750, -700)
            AL.L(m, mp.outputs[0], w.inputs["Vector"])
            w.wave_type = "BANDS"
            w.bands_direction = "X"
            w.inputs["Scale"].default_value = 3.6
            w.inputs["Distortion"].default_value = 0.6
            return w.outputs["Fac"]
        q = AL.mathn(m, "MINIMUM", band(0.7), band(-0.7), -600, -700)
        groove = AL.maprange(m, q, 0.0, 0.18, 1, 0, -450, -700)
        col = AL.mixc(m, AL.mathn(m, "MULTIPLY", groove, 0.35, -350, -650), col, (0.01, 0.009, 0.008), -300, 300)
        qb = AL.N(m, "ShaderNodeBump", -400, -500)
        qb.inputs["Strength"].default_value = quilt
        qb.inputs["Distance"].default_value = 0.02
        AL.L(m, q, qb.inputs["Height"])
        AL.L(m, nrm_out, qb.inputs["Normal"])
        nrm_out = qb.outputs[0]
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, rg, p.inputs["Roughness"])
    AL.L(m, nrm_out, p.inputs["Normal"])
    p.inputs["Sheen Weight"].default_value = 0.12
    AL.L(m, col, p.inputs["Sheen Tint"])  # a white sheen washes dark cloth to grey under moonlight
    p.inputs["Sheen Roughness"].default_value = 0.6
    return m


def mat_crystal_cursed(name):
    """dark violet crystal with a dim inner glow: lit from inside the cracks, not a neon tube"""
    m = fresh(name)
    p = AL.principled(m)
    tc = AL.N(m, "ShaderNodeTexCoord", -900, 0)
    lw = AL.N(m, "ShaderNodeLayerWeight", -900, 300)
    lw.inputs["Blend"].default_value = 0.35
    n1 = AL.noise(m, tc.outputs["Object"], 6.0, -900, -250, detail=4)
    core = AL.maprange(m, lw.outputs["Facing"], 0.0, 1.0, 1.0, 0.15, -650, 300)
    glow = AL.mathn(m, "MULTIPLY", core, AL.maprange(m, n1, 0.3, 0.7, 0.4, 1.0, -650, -250), -450, 100)
    p.inputs["Base Color"].default_value = (0.022, 0.018, 0.03, 1)  # smoky, near-black violet: old, not gem-bright
    p.inputs["Roughness"].default_value = 0.32
    p.inputs["Transmission Weight"].default_value = 0.2
    p.inputs["IOR"].default_value = 1.55
    p.inputs["Emission Color"].default_value = (0.30, 0.15, 0.52, 1)
    AL.L(m, AL.mathn(m, "MULTIPLY", AL.mathn(m, "POWER", glow, 2.0, -400, 100), 0.14, -300, 100), p.inputs["Emission Strength"])
    rb = AL.N(m, "ShaderNodeBump", -400, -400)
    rb.inputs["Strength"].default_value = 0.25
    AL.L(m, AL.noise(m, tc.outputs["Object"], 25.0, -650, -450, detail=2), rb.inputs["Height"])
    AL.L(m, rb.outputs[0], p.inputs["Normal"])
    return m


def mat_rune_carved(name, rune_img, glyphs, glow=(0.42, 0.12, 0.95), strength=0.12):
    """runes cut into a groove in blackened iron: the glyph is a dark recess that smoulders dimly from inside"""
    m = fresh(name)
    p = AL.principled(m)
    uvn = AL.N(m, "ShaderNodeUVMap", -1000, 0)
    uvn.uv_map = "UVMap"
    mp = AL.N(m, "ShaderNodeMapping", -850, 0)
    mp.inputs["Scale"].default_value = (1.0 / glyphs, 1.0, 1.0)
    AL.L(m, uvn.outputs[0], mp.inputs["Vector"])
    tex = AL.N(m, "ShaderNodeTexImage", -700, 0)
    tex.image = rune_img
    AL.L(m, mp.outputs[0], tex.inputs["Vector"])
    bw = AL.N(m, "ShaderNodeRGBToBW", -500, 0)
    AL.L(m, tex.outputs["Color"], bw.inputs[0])
    vec, rest = scaled_rest(m, 1.1, -1000, -400)
    st = scan(m, "rusty_metal_04", vec, -700, -400, maps=("diffuse",))
    band = lum_tint(m, st["diffuse"], (0.12, 0.12, 0.13), 0.1, -450, -400)
    col = AL.mixc(m, bw.outputs[0], band, (0.016, 0.014, 0.02), -250, 0)
    AL.L(m, col, p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = 0.8
    AL.L(m, AL.mixc(m, bw.outputs[0], (0.45, 0.45, 0.45), (0.8, 0.8, 0.8), -250, -200), p.inputs["Roughness"])
    p.inputs["Emission Color"].default_value = tuple(glow) + (1.0,)
    AL.L(m, AL.mathn(m, "MULTIPLY", bw.outputs[0], strength, -250, -350), p.inputs["Emission Strength"])
    bp = AL.N(m, "ShaderNodeBump", -250, -500)
    bp.invert = True
    bp.inputs["Strength"].default_value = 1.0
    bp.inputs["Distance"].default_value = 0.01
    AL.L(m, bw.outputs[0], bp.inputs["Height"])
    AL.L(m, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_ember(name, colour, strength):
    """a dark slot (visor, gem setting) lit faintly from inside: dark albedo, low emission"""
    m = fresh(name)
    p = AL.principled(m)
    p.inputs["Base Color"].default_value = (0.018, 0.016, 0.02, 1)
    p.inputs["Roughness"].default_value = 0.3
    p.inputs["Emission Color"].default_value = tuple(colour) + (1.0,)
    p.inputs["Emission Strength"].default_value = strength
    return m


def dim_emission(mat, factor, darken=None):
    """scale every emission in a material down (runes, visor, gem): smouldering, not neon"""
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            s = n.inputs["Emission Strength"]
            if s.is_linked:
                lk = s.links[0]
                mm = mat.node_tree.nodes.new("ShaderNodeMath")
                mm.operation = "MULTIPLY"
                mm.inputs[1].default_value = factor
                mat.node_tree.links.new(lk.from_socket, mm.inputs[0])
                mat.node_tree.links.new(mm.outputs[0], s)
            else:
                s.default_value *= factor
            if darken is not None and not n.inputs["Base Color"].is_linked:
                n.inputs["Base Color"].default_value = tuple(darken) + (1.0,)
        elif n.type == "EMISSION":
            n.inputs["Strength"].default_value *= factor


def mat_simple(name, col, rough, metal=0.0):
    m = fresh(name)
    p = AL.principled(m)
    p.inputs["Base Color"].default_value = tuple(col) + (1.0,)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m
