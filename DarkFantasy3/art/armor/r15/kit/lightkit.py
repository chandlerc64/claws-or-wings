# lightkit.py - my own rebuild of the Fishlez/Captain Quad helpers (mapkit / lodgekit / propkit) from the
# LightPost_Walkthrough.md. Prop = one bmesh with region + part face layers; helpers: ladder, lathe, sq, box, bar/br,
# tube, torus, roughen, finish (= done) and paint_map (= paint_prop). 1 Blender unit = 1 stud.
import bpy, bmesh, math, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------- palette (region -> 3 tones + kind)
LG, WD, PL, SA, SB, SC, SN, IR, GLW, HID = range(10)
REGION_NAMES = ("LG", "WD", "PL", "SA", "SB", "SC", "SN", "IR", "GLW", "HID")
WOOD, STONE, PLASTER, METAL, NONE = 0, 1, 2, 3, 4
KIND = np.array([WOOD, WOOD, WOOD, STONE, STONE, STONE, PLASTER, METAL, PLASTER, NONE])
TONES = np.array([
    [(0.23, 0.115, 0.075), (0.58, 0.33, 0.175), (0.90, 0.62, 0.37)],     # LG log
    [(0.12, 0.075, 0.07), (0.33, 0.205, 0.155), (0.62, 0.43, 0.31)],     # WD dark wood
    [(0.21, 0.115, 0.08), (0.50, 0.30, 0.18), (0.80, 0.56, 0.36)],       # PL plank
    [(0.22, 0.23, 0.28), (0.38, 0.39, 0.44), (0.58, 0.59, 0.64)],        # SA cool grey (round 4: ~37% darker)
    [(0.20, 0.16, 0.13), (0.38, 0.31, 0.25), (0.60, 0.51, 0.42)],        # SB warm grey-brown
    [(0.11, 0.12, 0.18), (0.22, 0.24, 0.32), (0.42, 0.45, 0.55)],        # SC dark blue-grey
    [(0.62, 0.72, 0.88), (0.86, 0.92, 0.98), (1.0, 1.0, 1.0)],           # SN snow
    [(0.05, 0.05, 0.07), (0.16, 0.16, 0.20), (0.46, 0.47, 0.54)],        # IR iron
    [(1.0, 0.55, 0.14), (1.0, 0.74, 0.30), (1.0, 0.93, 0.62)],           # GLW glass
    [(0.35, 0.30, 0.28), (0.35, 0.30, 0.28), (0.35, 0.30, 0.28)],        # HID placeholder
], np.float64)

Z = Vector((0, 0, 1))
def T(x, y, z): return Matrix.Translation((x, y, z))
def R(deg, axis="Z"): return Matrix.Rotation(math.radians(deg), 4, axis)

# ---------------------------------------------------------------- numpy noise (integer hash value noise)
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64).view(np.uint64) * np.uint64(73856093)) ^ (iy.astype(np.int64).view(np.uint64) * np.uint64(19349663)) \
        ^ (iz.astype(np.int64).view(np.uint64) * np.uint64(83492791)) ^ np.uint64((seed * 2654435761) & 0xFFFFFFFF)
    m = np.uint64(0xFFFFFFFF)
    h &= m; h = ((h ^ (h >> np.uint64(15))) * np.uint64(2246822519)) & m
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(3266489917)) & m
    h ^= h >> np.uint64(16)
    return (h & np.uint64(0xFFFFFF)).astype(np.float64) / float(0x1000000)

def vnoise(p, seed=0):
    """3D value noise, p (n,3) -> (n,) in 0..1"""
    p = np.asarray(p, np.float64); i = np.floor(p); f = p - i; u = f * f * (3 - 2 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    def c(dx, dy, dz): return _hash(ix + dx, iy + dy, iz + dz, seed)
    x00 = c(0, 0, 0) + (c(1, 0, 0) - c(0, 0, 0)) * u[:, 0]
    x10 = c(0, 1, 0) + (c(1, 1, 0) - c(0, 1, 0)) * u[:, 0]
    x01 = c(0, 0, 1) + (c(1, 0, 1) - c(0, 0, 1)) * u[:, 0]
    x11 = c(0, 1, 1) + (c(1, 1, 1) - c(0, 1, 1)) * u[:, 0]
    y0 = x00 + (x10 - x00) * u[:, 1]; y1 = x01 + (x11 - x01) * u[:, 1]
    return y0 + (y1 - y0) * u[:, 2]

def fbm(p, octaves=3, seed=0):
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        tot = tot + amp * vnoise(p * (2 ** o), seed + o * 17); norm += amp; amp *= 0.5
    return tot / norm

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- the prop
class Prop:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.REG = self.bm.faces.layers.int.new("region")
        self.PART = self.bm.faces.layers.int.new("part")
        self.THR = self.bm.edges.layers.float.new("thr")          # sharp if dihedral angle > thr degrees
        self.seams = []                                           # BMVert pairs that must be UV cuts
        self.grain = []                                           # part -> grain direction (unit vector)
        self.part_names = []

    # ---- low level
    def new_part(self, grain, label):
        self.grain.append(Vector(grain).normalized()); self.part_names.append(label); return len(self.grain) - 1

    def face(self, vs, reg, part):
        f = self.bm.faces.new(vs); f[self.REG] = reg; f[self.PART] = part; f.smooth = True
        for e in f.edges:
            if e[self.THR] == 0: e[self.THR] = 32.0
        return f

    def ladder(self, ring, reg, part):
        """quad-fill a flat convex ring with an even vert count (no tris, no ngons)"""
        n = len(ring)
        assert n % 2 == 0, "ladder needs an even ring"
        for i in range(n // 2 - 1):
            self.face([ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i]], reg, part)

    def set_thr(self, ring, thr, closed=True):
        for i in range(len(ring) if closed else len(ring) - 1):
            e = self.bm.edges.get((ring[i], ring[(i + 1) % len(ring)]))
            if e: e[self.THR] = thr

    def cut_ring(self, ring):
        self.seams.extend((ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring)))

    def cut_line(self, rings, k):
        self.seams.extend((rings[i][k], rings[i + 1][k]) for i in range(len(rings) - 1))

    @staticmethod
    def back_index(ring):
        return max(range(len(ring)), key=lambda i: ring[i].co.y - 1e-3 * ring[i].co.x)

    # ---- builders
    def lathe(self, profile, reg, m=None, N=12, cap0=None, cap1=None, ring_smooth=32.0, phase=0.0, label="lathe", corner=1.0, smooth_all=False):
        """profile [(height, radius)] along local +Z (never radius 0); rings joined by quads; ladder caps.
        Ring edges are sharp only where the profile bends more than ring_smooth degrees; the ring is also a UV cut
        where it bends more than 18 degrees; one lengthwise cut runs down the back line."""
        m = m or Matrix.Identity(4); cap0 = reg if cap0 is None else cap0; cap1 = reg if cap1 is None else cap1
        part = self.new_part(m.to_3x3() @ Z, label)
        rings = []
        for h, r in profile:
            rings.append([self.bm.verts.new(m @ Vector((r * (corner if i % 2 else 1.0) * math.cos(2 * math.pi * i / N + phase),
                                                         r * (corner if i % 2 else 1.0) * math.sin(2 * math.pi * i / N + phase), h))) for i in range(N)])
        for k in range(len(rings) - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(N):
                self.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], reg, part)
        self.ladder(rings[0], cap0, part); self.ladder(list(reversed(rings[-1])), cap1, part)
        for ring in rings: self.set_thr(ring, ring_smooth)
        if smooth_all:
            for k in range(len(rings) - 1):
                for i in range(N): self.set_thr([rings[k][i], rings[k + 1][i]], 100.0, closed=False)
        self.cut_ring(rings[0]); self.cut_ring(rings[-1])
        for k in range(1, len(profile) - 1):                      # profile bend > 18 deg -> cut
            d0 = (profile[k][1] - profile[k - 1][1], profile[k][0] - profile[k - 1][0])
            d1 = (profile[k + 1][1] - profile[k][1], profile[k + 1][0] - profile[k][0])
            bend = abs(math.degrees(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1])))
            if bend > 18: self.cut_ring(rings[k])
        self.cut_line(rings, self.back_index(rings[0]))
        return part

    def sq(self, profile, reg, m=None, cap0=None, cap1=None, ring_smooth=32.0, label="sq"):
        """square lathe: (height, half-width) profile, 4 sides, axis-aligned corners"""
        return self.lathe([(h, w * math.sqrt(2)) for h, w in profile], reg, m, 4, cap0, cap1, ring_smooth,
                          phase=math.pi / 4, label=label)

    def box(self, x0, x1, y0, y1, z0, z1, reg, m=None, taper=0.0, cap0=None, cap1=None, label="box"):
        """box with the top face shrunk by taper on every side; 6 quads"""
        m = m or Matrix.Identity(4); cap0 = reg if cap0 is None else cap0; cap1 = reg if cap1 is None else cap1
        part = self.new_part(m.to_3x3() @ Z, label)
        t = taper
        lo = [self.bm.verts.new(m @ Vector(p)) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
        hi = [self.bm.verts.new(m @ Vector(p)) for p in ((x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1),
                                                          (x1 - t, y1 - t, z1), (x0 + t, y1 - t, z1))]
        for i in range(4):
            j = (i + 1) % 4; self.face([lo[i], lo[j], hi[j], hi[i]], reg, part)
        self.ladder(list(reversed(lo)), cap0, part); self.ladder(hi, cap1, part)
        return part

    def _frames(self, path):
        pts = [Vector(p) for p in path]; out = []
        for i, p in enumerate(pts):
            a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
            tg = (b - a).normalized()
            side = Z.cross(tg)
            side = Vector((0, 1, 0)) if side.length < 1e-6 else side.normalized()
            up = tg.cross(side).normalized()
            out.append((p, tg, side, up))
        return out

    def bar(self, path, w, h, reg, label="bar"):
        """rectangular beam along a path, per-point width (side) and height (up); end caps are quads"""
        n = len(path); w = [w] * n if not isinstance(w, (list, tuple)) else w; h = [h] * n if not isinstance(h, (list, tuple)) else h
        fr = self._frames(path)
        part = self.new_part((Vector(path[-1]) - Vector(path[0])), label)
        rings = []
        for (p, tg, side, up), ww, hh in zip(fr, w, h):
            rings.append([self.bm.verts.new(p + side * sx * ww / 2 + up * uy * hh / 2)
                          for sx, uy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for k in range(n - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(4): self.face([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], reg, part)
        self.ladder(list(reversed(rings[0])), reg, part); self.ladder(rings[-1], reg, part)
        return part
    br = bar

    def tube(self, path, r, reg, N=6, label="tube"):
        fr = self._frames(path)
        part = self.new_part(Vector(path[-1]) - Vector(path[0]), label)
        rings = []
        for p, tg, side, up in fr:
            rings.append([self.bm.verts.new(p + side * r * math.cos(2 * math.pi * i / N) + up * r * math.sin(2 * math.pi * i / N))
                          for i in range(N)])
        for k in range(len(rings) - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(N): self.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], reg, part)
        self.ladder(list(reversed(rings[0])), reg, part); self.ladder(rings[-1], reg, part)
        for ring in rings: self.set_thr(ring, 90.0)
        self.cut_ring(rings[0]); self.cut_ring(rings[-1]); self.cut_line(rings, 0)
        return part

    def blob(self, path, w, h, reg, N=6, label="blob"):
        """soft lens: elliptical sections (full width w, full height h) along a path, all edges smooth"""
        n = len(path); w = [w] * n if not isinstance(w, (list, tuple)) else w; h = [h] * n if not isinstance(h, (list, tuple)) else h
        fr = self._frames(path)
        part = self.new_part(Vector(path[-1]) - Vector(path[0]), label)
        rings = []
        for (p, tg, side, up), ww, hh in zip(fr, w, h):
            rings.append([self.bm.verts.new(p + side * (ww / 2) * math.cos(2 * math.pi * i / N) + up * (hh / 2) * math.sin(2 * math.pi * i / N))
                          for i in range(N)])
        for k in range(n - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(N): self.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], reg, part)
        self.ladder(list(reversed(rings[0])), reg, part); self.ladder(rings[-1], reg, part)
        for ring in rings: self.set_thr(ring, 100.0)
        self.cut_ring(rings[0]); self.cut_ring(rings[-1]); self.cut_line(rings, N // 2)
        return part

    def torus(self, R_, r, reg, m, nu=8, nv=4, label="torus"):
        part = self.new_part(m.to_3x3() @ Vector((0, 1, 0)), label)
        g = [[self.bm.verts.new(m @ Vector(((R_ + r * math.cos(2 * math.pi * j / nv)) * math.cos(2 * math.pi * i / nu),
                                              (R_ + r * math.cos(2 * math.pi * j / nv)) * math.sin(2 * math.pi * i / nu),
                                              r * math.sin(2 * math.pi * j / nv)))) for j in range(nv)] for i in range(nu)]
        for i in range(nu):
            for j in range(nv):
                i2, j2 = (i + 1) % nu, (j + 1) % nv
                self.face([g[i][j], g[i2][j], g[i2][j2], g[i][j2]], reg, part)
        for i in range(nu): self.set_thr(g[i], 100.0)
        for j in range(nv): self.set_thr([g[i][j] for i in range(nu)], 100.0)
        self.cut_ring(g[0]); self.cut_ring([g[i][0] for i in range(nu)])
        return part

    def roughen(self, amount, scale, from_vert, seed):
        """hand-chiselled wobble: noise displacement of the verts built since from_vert"""
        self.bm.verts.ensure_lookup_table()
        vs = self.bm.verts[from_vert:]
        p = np.array([v.co[:] for v in vs], np.float64) * scale
        for axis in range(3):
            off = (vnoise(p + 31.7 * axis, seed * 7 + axis) - 0.5) * 2 * amount * 1.6
            for v, o in zip(vs, off): v.co[axis] += float(o)

    def nverts(self): return len(self.bm.verts)

    # ---- finish: normals, sharp edges, seams -> mesh object
    def finish(self, margin_unused=None):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for e in bm.edges:
            ang = e.calc_face_angle(0.0) if len(e.link_faces) == 2 else 0.0
            sharp = ang > math.radians(e[self.THR])
            e.smooth = not sharp
            e.seam = sharp and ang > math.radians(40)
        for a, b in self.seams:
            bm.edges.get((a, b)).seam = True
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob)
        ob["grain"] = [list(g) for g in self.grain]
        return ob

# ---------------------------------------------------------------- UV: unwrap, equal density, hidden faces tiny, pack
def uv_islands(me):
    seam = {e.index for e in me.edges if e.use_seam}
    e2p = {}
    for p in me.polygons:
        for li in range(p.loop_start, p.loop_start + p.loop_total): e2p.setdefault(me.loops[li].edge_index, []).append(p.index)
    isl = [-1] * len(me.polygons); n = 0
    for p in me.polygons:
        if isl[p.index] >= 0: continue
        st = [p.index]; isl[p.index] = n
        while st:
            q = me.polygons[st.pop()]
            for li in range(q.loop_start, q.loop_start + q.loop_total):
                ei = me.loops[li].edge_index
                if ei in seam: continue
                for o in e2p[ei]:
                    if isl[o] < 0: isl[o] = n; st.append(o)
        n += 1
    return isl, n

def unwrap(ob, margin=0.005, hid_scale=0.06):
    me = ob.data
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=margin)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    isl, n = uv_islands(me)
    reg = me.attributes["region"].data
    uvl = me.uv_layers.active.data
    hid_isl = {i for i in range(n)}
    for p in me.polygons:
        if reg[p.index].value != HID: hid_isl.discard(isl[p.index])
    for i in hid_isl:                                              # shrink each all-HID island around its centre
        loops = [li for p in me.polygons if isl[p.index] == i for li in range(p.loop_start, p.loop_start + p.loop_total)]
        c = sum((uvl[l].uv for l in loops), Vector((0, 0))) / len(loops)
        for l in loops: uvl[l].uv = c + (uvl[l].uv - c) * hid_scale
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')
    return len(hid_isl)

# ---------------------------------------------------------------- rasterise UV triangles
def raster(me, S, ao_loop):
    uvl = me.uv_layers.active.data
    isl, nis = uv_islands(me)
    me.calc_loop_triangles()
    fidx = np.full((S, S), -1, np.int32); owner = np.full((S, S), -1, np.int32)
    pos = np.zeros((S, S, 3), np.float32); aop = np.ones((S, S), np.float32); clash = 0
    cn = np.array([c.vector[:] for c in me.corner_normals], np.float64); nbuf = np.zeros((S, S, 3), np.float32)
    for tri in me.loop_triangles:
        L = tri.loops
        uv = np.array([uvl[l].uv[:] for l in L], np.float64) * S - 0.5
        x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, S - 1), min(y1, S - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx, cy) = uv
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not ins.any(): continue
        ys, xs = Y[ins], X[ins]
        deep = (w0 > 0.08) & (w1 > 0.08) & (w2 > 0.08)
        i = isl[tri.polygon_index]
        clash += int(((owner[Y[deep], X[deep]] >= 0) & (owner[Y[deep], X[deep]] != i)).sum())
        owner[Y[deep], X[deep]] = i
        fidx[ys, xs] = tri.polygon_index
        pv = np.array([me.vertices[me.loops[l].vertex_index].co[:] for l in L], np.float64)
        a0, a1, a2 = w0[ins], w1[ins], w2[ins]
        pos[ys, xs] = (a0[:, None] * pv[0] + a1[:, None] * pv[1] + a2[:, None] * pv[2]).astype(np.float32)
        nbuf[ys, xs] = (a0[:, None] * cn[L[0]] + a1[:, None] * cn[L[1]] + a2[:, None] * cn[L[2]]).astype(np.float32)
        aop[ys, xs] = (a0 * ao_loop[L[0]] + a1 * ao_loop[L[1]] + a2 * ao_loop[L[2]]).astype(np.float32)
    return dict(fidx=fidx, pos=pos, ao=aop, nrm=nbuf, clash=clash, islands=nis, isl=isl)

def loop_ao(me, ao_dist, rays=20, seed=5):
    """vertex (face corner) AO: 20 cosine rays, weight falls with distance; backface hits (origin buried) ignored"""
    verts = [v.co.copy() for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    rng = np.random.default_rng(seed)
    out = np.ones(len(me.loops), np.float32)
    for p in me.polygons:
        n = p.normal.copy(); t = n.cross(Vector((0.3, 0.9, 0.1))).normalized(); b = n.cross(t)
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            o = verts[me.loops[li].vertex_index] + n * 0.02
            u1, u2 = rng.random(rays), rng.random(rays)
            occ = 0.0
            for a, c in zip(u1, u2):
                r = math.sqrt(a); ph = 2 * math.pi * c
                d = (t * (r * math.cos(ph)) + b * (r * math.sin(ph)) + n * math.sqrt(1 - a)).normalized()
                hit = bvh.ray_cast(o, d, ao_dist)
                if hit[0] is not None and hit[1].dot(d) < 0:
                    occ += 1.0 - hit[3] / ao_dist
            out[li] = 1.0 - occ / rays
    return out

# ---------------------------------------------------------------- the painter
def stroke(buf, p0, p1, W):
    lo = np.floor(np.minimum(p0, p1) - W).astype(int).clip(0, buf.shape[0] - 1)
    hi = np.ceil(np.maximum(p0, p1) + W).astype(int).clip(0, buf.shape[0] - 1)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    dd = p1 - p0; L2 = max(dd @ dd, 1e-9)
    k = (((X - p0[0]) * dd[0] + (Y - p0[1]) * dd[1]) / L2).clip(0, 1)
    ds = np.hypot(X - (p0[0] + k * dd[0]), Y - (p0[1] + k * dd[1]))
    sub = buf[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    np.maximum(sub, smooth(W, 0.45 * W, ds), out=sub)

def stretched(P, D, scale, stretch, seed, warp=0.0):
    par = (P * D).sum(1, keepdims=True); perp = P - par * D
    q = perp * scale + D * (par * scale * stretch)
    if warp: q = q + warp * (vnoise(P * 0.9, seed + 99)[:, None] - 0.5) * 2
    return vnoise(q, seed)

def paint_map(ob, size, png_path, ao_dist=1.2, freq=1.0, edge_w=0.05, edge_s=0.75, ao_s=0.5, glow=False, t_bias=0.0,
              seed=3, ss=2, bleed=14, grain_stretch=0.035, wood_bias=0.15, stone_bias=0.03, ao_stone=None):
    me = ob.data; S = size * ss
    aol = np.ones(len(me.loops), np.float32) if glow else loop_ao(me, ao_dist)
    ras = raster(me, S, aol)
    fidx = ras["fidx"]; cov = fidx >= 0
    ys, xs = np.nonzero(cov); f = fidx[ys, xs]
    P = ras["pos"][ys, xs].astype(np.float64); ao = ras["ao"][ys, xs].astype(np.float64)
    fn = np.array([p.normal[:] for p in me.polygons], np.float64)
    freg = np.array([v.value for v in me.attributes["region"].data]); fpart = np.array([v.value for v in me.attributes["part"].data])
    N = ras["nrm"][ys, xs].astype(np.float64); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); reg = freg[f]; pid = fpart[f]; kind = KIND[reg]
    grain = np.array(ob["grain"], np.float64); D = grain[pid]
    # per part: z span (height 0..1) and a random value
    npart = len(grain); zlo = np.full(npart, 1e9); zhi = np.full(npart, -1e9)
    for v_p in me.polygons:
        zs = [me.vertices[i].co.z for i in v_p.vertices]; k = fpart[v_p.index]
        zlo[k] = min(zlo[k], min(zs)); zhi[k] = max(zhi[k], max(zs))
    hgt = np.clip((P[:, 2] - zlo[pid]) / np.maximum(zhi[pid] - zlo[pid], 1e-6), 0, 1)
    prand = np.random.default_rng(seed).random(npart)[pid]
    big = fbm(P * 0.55 / freq, 3, seed + 1); med = fbm(P * 1.6 / freq, 3, seed + 2); fine = vnoise(P * 6.0 / freq, seed + 3)

    t = 0.5 + 0.30 * N[:, 2] + 0.20 * (hgt - 0.5) + 0.35 * (big - 0.5) + t_bias
    wood, stone, plaster, metal = kind == WOOD, kind == STONE, kind == PLASTER, kind == METAL
    t = t + np.where(wood, wood_bias, 0.0) + np.where(stone, stone_bias, 0.0)
    g1 = stretched(P, D, 3.2 / freq, grain_stretch, seed + 4, warp=0.1)
    t = np.where(wood, t + 0.75 * (g1 - 0.5) + (prand - 0.5) * 0.22, t)
    t = np.where(stone, t + 0.55 * (med - 0.5) + 0.12 * (fine - 0.5) + 0.10 * (prand - 0.5), t)
    t = np.where(metal, t + 0.4 * (med - 0.5), t)
    t = np.where(plaster, t + 0.30 * (med - 0.5), t)
    sh, md, li = TONES[reg, 0], TONES[reg, 1], TONES[reg, 2]
    col = sh + (md - sh) * smooth(0.08, 0.52, t)[:, None]
    col = col + (li - col) * smooth(0.58, 1.05, t)[:, None]
    # wood: dark grain lines
    g2 = stretched(P, D, 3.2 / freq, grain_stretch, seed + 5, warp=0.1)
    g3 = stretched(P, D, 6.4 / freq, grain_stretch, seed + 15, warp=0.2)
    line = (1 - (1 - smooth(0.0, 0.06, np.abs(g2 - 0.5))) * 0.30) * (1 - (1 - smooth(0.0, 0.05, np.abs(g3 - 0.5))) * 0.10)
    col = np.where(wood[:, None], col * line[:, None], col)
    # stone: warm stains + pale cracks
    st = vnoise(P * 2.3 / freq, seed + 6); stain = smooth(0.62, 0.80, st) * 0.22
    col = np.where(stone[:, None], col * (1 - stain[:, None]) + np.array((0.60, 0.46, 0.32)) * stain[:, None] * 0.8, col)
    cr = vnoise(P * 7.0 / freq, seed + 7); crack = 1 - smooth(0.0, 0.012, np.abs(cr - 0.5))
    col = np.where(stone[:, None], col + (li - col) * (0.65 * crack)[:, None], col)
    # metal sheen
    col = np.where(metal[:, None], col + (1 - col) * (0.25 * smooth(0.62, 0.95, t))[:, None], col)
    # AO tinted cool
    ao_arr = np.where(stone, ao_stone, ao_s) if ao_stone is not None else ao_s
    shade = 1 - ao_arr * (1 - ao)
    col = col * (shade[:, None] ** np.array((1.15, 1.05, 0.85)))
    col = np.where((kind == NONE)[:, None], TONES[HID, 1], col)

    # edges: pale chipped convex lines, dark concave lines (drawn in UV space)
    uvl = me.uv_layers.active.data
    ep = {}
    for p in me.polygons:
        for l in range(p.loop_start, p.loop_start + p.loop_total):
            ep.setdefault(me.loops[l].edge_index, []).append((p.normal.copy(), p.center.copy()))
    sharp_attr = me.attributes.get("sharp_edge")
    sharp = {i for i, v in enumerate(sharp_attr.data) if v.value} if sharp_attr else set()
    convex, concave = set(), set()
    for i in sharp:
        if len(ep.get(i, [])) != 2: continue
        (n0, c0), (n1, c1) = ep[i]
        if n0.angle(n1) <= math.radians(22): continue
        (convex if (c1 - c0).dot(n0) < 0 else concave).add(i)
    hl = np.zeros((S, S), np.float32); dk = np.zeros((S, S), np.float32)
    if edge_s > 0:
        for p in me.polygons:
            if freg[p.index] == HID: continue
            n = p.loop_total
            for k in range(n):
                l0 = p.loop_start + k; l1 = p.loop_start + (k + 1) % n; ei = me.loops[l0].edge_index
                if ei not in convex and ei not in concave: continue
                a, b = np.array(uvl[l0].uv[:]) * S - 0.5, np.array(uvl[l1].uv[:]) * S - 0.5
                va, vb = me.vertices[me.loops[l0].vertex_index].co, me.vertices[me.loops[l1].vertex_index].co
                pxs = np.hypot(*(b - a)) / max((va - vb).length, 1e-6)          # supersampled px per stud on this edge
                W = float(np.clip(edge_w * pxs, 1.3 * ss, 4.0 * ss))
                if ei in convex: stroke(hl, a, b, W)
                else: stroke(dk, a, b, 0.8 * W)
        chip = 0.35 + 0.65 * smooth(0.25, 0.75, vnoise(P * 7.0, seed + 8))
        lit = 0.45 + 0.55 * np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        h_ = hl[ys, xs] * chip * lit * edge_s * (reg != GLW)
        col = col + (li - col) * h_[:, None]
        col = col * (1 - 0.5 * dk[ys, xs] * (reg != GLW))[:, None]

    buf = np.zeros((S, S, 3), np.float64); buf[ys, xs] = col
    cnt = cov.reshape(size, ss, size, ss).sum((1, 3)); cs = buf.reshape(size, ss, size, ss, 3).sum((1, 3))
    c = cs / np.maximum(cnt, 1)[..., None]; m_ = cnt > 0
    lum = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    stats = dict(nan=bool(np.isnan(col).any()), lum_min=float(lum[m_].min()),
                 lum_min_visible=float(((col[:, 0] * 0.2126 + col[:, 1] * 0.7152 + col[:, 2] * 0.0722)[reg != HID]).min()),
                 coverage=float(m_.mean()), clash=ras["clash"], islands=ras["islands"])
    c = np.clip(c, 0, 1)
    c0 = c.copy(); mm = m_.copy()
    for _ in range(bleed):                                          # grow island borders outward
        acc = np.zeros_like(c0); n_ = np.zeros((size, size))
        for ax, sgn in ((0, 1), (0, -1), (1, 1), (1, -1)):
            sm = np.zeros_like(mm); sc = np.zeros_like(c0)
            if ax == 0:
                if sgn == 1: sm[1:] = mm[:-1]; sc[1:] = c0[:-1]
                else: sm[:-1] = mm[1:]; sc[:-1] = c0[1:]
            else:
                if sgn == 1: sm[:, 1:] = mm[:, :-1]; sc[:, 1:] = c0[:, :-1]
                else: sm[:, :-1] = mm[:, 1:]; sc[:, :-1] = c0[:, 1:]
            acc += sc * sm[..., None]; n_ += sm
        grow = (~mm) & (n_ > 0)
        c0[grow] = acc[grow] / n_[grow, None]; mm |= grow
    c0[~mm] = c0[mm].mean(0)
    img = bpy.data.images.new(os.path.basename(png_path)[:-4], size, size, alpha=False)
    rgba = np.ones((size, size, 4), np.float32); rgba[..., :3] = c0
    img.pixels.foreach_set(rgba.ravel()); img.filepath_raw = png_path; img.file_format = 'PNG'; img.save()
    return img, stats, ras, m_
