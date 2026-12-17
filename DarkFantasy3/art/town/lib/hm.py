"""hm.py - Hollowmere town kit library (Dark Fantasy 3).  Blender 5.x, run headless.

Units: 1 Blender unit = 1 Roblox stud.  Z up, -Y = the building's front by default only where a builder says so.
Every asset is a set of meshes, one per material (Roblox: one MeshPart + one SurfaceAppearance per material).

Geometry is accumulated as plain python lists per (asset, material) and turned into one mesh at finish():
  verts, faces (index tuples), uvs per face corner.  Primitives write their own UVs:
  * atlas materials (StoneAtlas, CobbleAtlas, TerracottaAtlas, SlateAtlas): each stone / shingle goes into one
    4x4 atlas cell, its front face filling the cell so the painted worn rim lands on the real edges.
  * tiling materials: grain-aware box projection (U runs along the member's long axis), STUDS[mat] per tile.
Colliders: builders call A.collider(center, size, yaw) to record simple boxes (written to <asset>_colliders.json in
Roblox space) - the meshes themselves are visual only.
"""
import bpy, bmesh, math, json, os, random
from mathutils import Vector, Matrix, Euler
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "textures")
TEX_DIRS = [TEX, os.path.join(ROOT, "..", "gothic", "textures")]   # searched in order (Moss, Limestone live in art/gothic)

ATLAS = {"StoneAtlas", "CobbleAtlas", "TerracottaAtlas", "SlateAtlas"}
STUDS = {"Mortar": 6.0, "Timber": 5.0, "Wood": 4.0, "Planks": 9.6, "Plaster": 8.0, "Iron": 3.0, "Dirt": 10.0,
         "Felt": 4.0, "DoorPlanks": 4.0, "MushroomSkin": 6.0, "MushroomGill": 3.0, "Cloth": 5.0, "Soot": 6.0, "Wax": 2.0, "Sign": 1.0}
# emissive / plain materials (no texture set): name -> (rgb, emission strength, roblox setup)
PLAIN = {
    "Flame": ((1.0, 0.42, 0.08), 2.4, "Neon, Color #FF8C26 + PointLight"),
    "Ember": ((1.0, 0.30, 0.05), 3.5, "Neon, Color #FF4D0D"),
    "MagicGlow": ((0.75, 0.30, 1.0), 8.0, "Neon, Color #B04CFF"),
    "Gold": ((0.83, 0.62, 0.25), 0.0, "Metal, Color #D49E40"),
    "BottleGlass": ((0.20, 0.45, 0.25), 0.0, "Glass, Transparency 0.35"),
    "Ale": ((0.55, 0.32, 0.08), 0.0, "SmoothPlastic, Color #8C5214"),
}
STUDS.update({"Moss": 2.0, "Limestone": 6.0, "WindowGlow": 3.0, "WindowDark": 3.0, "WindowDarkMatte": 3.0, "LampGlass": 1.5, "Bark": 4.0, "MoundDirt": 10.0})
# textured materials whose maps live under another name
TEX_ALIAS = {"WindowGlow": "AmberGlass", "LampGlass": "AmberGlass", "MoundDirt": "Dirt"}   # MoundDirt: open terrain sheets (authored winding)
# textured emissive materials: emission colour = colour map, strength for Cycles (Roblox setup in materials.json)
EMIT = {"WindowGlow": 0.85, "LampGlass": 1.6, "FlameCard": 1.9}
NORMAL_STRENGTH = {"MushroomSkin": 0.3, "Plaster": 0.6}
ALPHA_MATS = {"FlameCard", "GrimeStreak", "GrimeBase"}
ROBLOX_NOTE = {
    "WindowGlow": "leaded amber glass: SurfaceAppearance with AmberGlass maps (ColorMap also as emissive), PointLight inside",
    "WindowDark": "unlit leaded glass (a dark room): SurfaceAppearance with WindowDark maps, no emission, no light",
    "WindowDarkMatte": "unlit dusty leaded glass (dormers): SurfaceAppearance with WindowDarkMatte maps (rough, no moon highlight), no emission",
    "LampGlass": "lantern glass: AmberGlass maps, Material Neon or emissive SurfaceAppearance, PointLight at the lamp",
    "FlameCard": "fire cards: SurfaceAppearance AlphaMode Transparency + a Fire/ParticleEmitter using FlameCard_Color.png",
    "GrimeStreak": "decal card: SurfaceAppearance AlphaMode Overlay (or Transparency), CastShadow off, CanCollide off",
    "GrimeBase": "decal card: SurfaceAppearance AlphaMode Overlay (or Transparency), CastShadow off, CanCollide off",
}
TRI_LIMIT = 20000          # Roblox MeshPart triangle limit
OPEN_MATS = {"Sign", "FlameCard", "GrimeStreak", "GrimeBase", "MoundDirt"}   # single-sided / authored-winding sheets


# ------------------------------------------------------------------ scene / materials
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)


_mats = {}


def material(name):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if name in PLAIN:
        rgb, em, _ = PLAIN[name]
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        if em > 0:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
            bsdf.inputs["Emission Strength"].default_value = em
        if name == "Gold":
            bsdf.inputs["Metallic"].default_value = 1.0; bsdf.inputs["Roughness"].default_value = 0.35
        if name == "BottleGlass":
            bsdf.inputs["Roughness"].default_value = 0.08
            bsdf.inputs["Transmission Weight"].default_value = 0.6
    else:
        src = TEX_ALIAS.get(name, name)

        def img(suffix, noncolor):
            p = next((os.path.join(d, f"{src}_{suffix}.png") for d in TEX_DIRS
                      if os.path.exists(os.path.join(d, f"{src}_{suffix}.png"))), None)
            if p is None:
                return None
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(p, check_existing=True)
            if noncolor:
                t.image.colorspace_settings.name = "Non-Color"
            return t
        c = img("Color", False)
        if c:
            if name == "FlameCard":                                 # pure light: black base, emission only
                bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
                bsdf.inputs["Roughness"].default_value = 1.0
            else:
                nt.links.new(c.outputs["Color"], bsdf.inputs["Base Color"])
            if name in ALPHA_MATS:                                  # decals and flame cards
                nt.links.new(c.outputs["Alpha"], bsdf.inputs["Alpha"])
            if name in EMIT:                                        # textured emissive: leaded glass, flame cards
                nt.links.new(c.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = EMIT[name]
        if name == "MushroomSkin":                                  # fungal flesh: soft subsurface glow at the rim
            bsdf.inputs["Subsurface Weight"].default_value = 0.35
            bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.5)
            bsdf.inputs["Subsurface Scale"].default_value = 0.25
        r = img("Roughness", True)
        if r:
            nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
        mt = img("Metalness", True)
        if mt:
            nt.links.new(mt.outputs["Color"], bsdf.inputs["Metallic"])
        nmi = img("Normal", True)
        if nmi:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = NORMAL_STRENGTH.get(name, 0.8)
            nt.links.new(nmi.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    _mats[name] = m
    return m


def cell_uv(cell, s, t, inset=0.035):
    """atlas cell (0..15) + stone-space (s across, t up, both 0..1) -> uv. t=1 is the top of the stone."""
    cy, cx = divmod(cell % 16, 4)
    s = inset + (1 - 2 * inset) * s
    t = inset + (1 - 2 * inset) * t
    return ((cx + s) / 4.0, (3 - cy + t) / 4.0)


def _basis_from_normal(n, grain):
    n = n.normalized()
    if grain is not None:
        g = Vector(grain).normalized()
        u = g - n * g.dot(n)
        if u.length > 0.35:
            u.normalize()
            return u, n.cross(u).normalized()
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 2:
        u = Vector((1, 0, 0)); v = Vector((0, 1 if n.z > 0 else -1, 0))
    elif ax == 0:
        u = Vector((0, 1 if n.x > 0 else -1, 0)); v = Vector((0, 0, 1))
    else:
        u = Vector((-1 if n.y > 0 else 1, 0, 0)); v = Vector((0, 0, 1))
    return u, v


class Part:
    """geometry for one material of one asset"""
    def __init__(self, mat):
        self.mat = mat; self.v = []; self.f = []; self.uv = []

    def add_face(self, pts, uvs):
        base = len(self.v)
        self.v.extend([tuple(p) for p in pts])
        self.f.append(tuple(range(base, base + len(pts))))
        self.uv.extend(uvs)

    def face_tiled(self, pts, grain=None, scale=None, off=(0.0, 0.0)):
        pts = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(pts)):                      # Newell normal
            a, b = pts[i], pts[(i + 1) % len(pts)]
            n.x += (a.y - b.y) * (a.z + b.z); n.y += (a.z - b.z) * (a.x + b.x); n.z += (a.x - b.x) * (a.y + b.y)
        if n.length < 1e-9:
            return
        u, v = _basis_from_normal(n, grain)
        sc = scale or STUDS.get(self.mat, 4.0)
        self.add_face(pts, [(p.dot(u) / sc + off[0], p.dot(v) / sc + off[1]) for p in pts])

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


class Asset:
    def __init__(self, name, seed=1):
        self.name = name; self.parts = {}; self.cols = []; self.rnd = random.Random(seed)
        self.xf = Matrix.Identity(4)          # current placement transform (push/pop for sub-builds)
        self._stack = []
        self.lights = []                       # (pos, colour, power, radius) for renders + Roblox PointLights

    # -- placement stack so kit builders can be reused inside bigger assets
    def push(self, mat4):
        self._stack.append(self.xf); self.xf = self.xf @ mat4

    def pop(self):
        self.xf = self._stack.pop()

    def P(self, mat):
        if mat not in self.parts:
            self.parts[mat] = Part(mat)
        return self.parts[mat]

    def T(self, p):
        return self.xf @ Vector(p)

    def collider(self, center, size, yaw=0.0):
        c = self.T(center)
        # yaw of current transform
        fwd = (self.xf.to_3x3() @ Vector((1, 0, 0)))
        y = yaw + math.atan2(fwd.y, fwd.x)
        sc = self.xf.to_scale()
        self.cols.append(dict(c=[c.x, c.y, c.z], s=[size[0] * sc.x, size[1] * sc.y, size[2] * sc.z], yaw=y))

    def light(self, pos, colour=(1.0, 0.62, 0.3), power=60.0, radius=0.3, roblox_range=16, brightness=1.2, kind="int"):
        p = self.T(pos)
        self.lights.append(dict(p=[p.x, p.y, p.z], c=list(colour), w=power, r=radius,
                                range=roblox_range, brightness=brightness, kind=kind))

    # ---------------------------------------------------------------- primitives (local coords -> self.xf)
    def quad_tiled(self, mat, pts, grain=None, scale=None):
        self.P(mat).face_tiled([self.T(p) for p in pts], grain=self._g(grain), scale=scale)

    def _g(self, grain):
        return None if grain is None else (self.xf.to_3x3() @ Vector(grain))

    def slab(self, mat, A, B, bevA=0.0, bevB=0.0, cell=None, grain=None, capB=True, capA=True, scale=None):
        """Generic 6-sided block.  A = front cap corners [bl, br, tr, tl] seen from the front (CCW outward),
        B = matching back corners.  bevA/bevB chamfer the caps.  cell -> atlas UVs, else tiled."""
        A = [self.T(p) for p in A]; B = [self.T(p) for p in B]
        part = self.P(mat)
        g = self._g(grain)

        def inner(Q, bev, outward):
            if bev <= 0:
                return Q
            c = sum(Q, Vector()) / 4
            return [q + (c - q).normalized() * bev * 1.0 + outward * bev * 0.6 for q in Q]

        nA = (A[1] - A[0]).cross(A[3] - A[0]).normalized()
        nB = -nA
        Ai = inner(A, bevA, nA); Bi = inner(B, bevB, nB)
        atlas = cell is not None

        def suv(Q, i, full):
            # corner i of a cap: (s,t) in stone space; full=False -> rim band (bevel)
            st = [(0, 0), (1, 0), (1, 1), (0, 1)][i]
            return st

        if atlas:
            def capuv(rim):
                k = 0.0 if rim else 0.07
                return [cell_uv(cell, k + (1 - 2 * k) * s, k + (1 - 2 * k) * t) for s, t in [(0, 0), (1, 0), (1, 1), (0, 1)]]
            if capA:
                part.add_face(Ai, capuv(False))
            if bevA > 0:
                cu_o, cu_i = capuv(True), capuv(False)
                for i in range(4):
                    j = (i + 1) % 4
                    part.add_face([A[i], A[j], Ai[j], Ai[i]], [cu_o[i], cu_o[j], cu_i[j], cu_i[i]])
            # sides: planar into the same cell (along the edge x into the depth), no stretched streaks
            for i in range(4):
                j = (i + 1) % 4
                edge = (A[j] - A[i]).length + 1e-6
                depth = (B[i] - A[i]).length
                k = min(1.0, depth / edge)
                part.add_face([A[j], A[i], B[i], B[j]],
                              [cell_uv(cell, 1, 1), cell_uv(cell, 0, 1), cell_uv(cell, 0, 1 - k), cell_uv(cell, 1, 1 - k)])
            if capB:
                if bevB > 0:
                    cu_o, cu_i = capuv(True), capuv(False)
                    for i in range(4):
                        j = (i + 1) % 4
                        part.add_face([B[j], B[i], Bi[i], Bi[j]], [cu_o[j], cu_o[i], cu_i[i], cu_i[j]])
                part.add_face(Bi[::-1], capuv(False)[::-1])
        else:
            if capA:
                part.face_tiled(Ai, g, scale)
            if bevA > 0:
                for i in range(4):
                    j = (i + 1) % 4
                    part.face_tiled([A[i], A[j], Ai[j], Ai[i]], g, scale)
            for i in range(4):
                j = (i + 1) % 4
                part.face_tiled([A[j], A[i], B[i], B[j]], g, scale)
            if capB:
                if bevB > 0:
                    for i in range(4):
                        j = (i + 1) % 4
                        part.face_tiled([B[j], B[i], Bi[i], Bi[j]], g, scale)
                part.face_tiled(Bi[::-1], g, scale)

    def box(self, mat, center, size, rot=(0, 0, 0), bev=0.0, cell=None, grain="auto", scale=None, front_axis="y"):
        """axis-aligned (then rotated) box.  The 'front' cap is -Y (front_axis y) unless front_axis='z' (top)."""
        cx, cy, cz = center; sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        R = Euler(rot).to_matrix()
        c = Vector(center)

        def p(x, y, z):
            return tuple(c + R @ Vector((x, y, z)))
        if grain == "auto":
            dims = [size[0], size[1], size[2]]
            ax = max(range(3), key=lambda i: dims[i])
            grain = tuple(R @ Vector([1 if i == ax else 0 for i in range(3)]))
        if front_axis == "y":
            A = [p(-sx, -sy, -sz), p(sx, -sy, -sz), p(sx, -sy, sz), p(-sx, -sy, sz)]
            B = [p(-sx, sy, -sz), p(sx, sy, -sz), p(sx, sy, sz), p(-sx, sy, sz)]
        else:   # top cap is the front
            A = [p(-sx, -sy, sz), p(sx, -sy, sz), p(sx, sy, sz), p(-sx, sy, sz)]
            B = [p(-sx, -sy, -sz), p(sx, -sy, -sz), p(sx, sy, -sz), p(-sx, sy, -sz)]
        self.slab(mat, A, B, bevA=bev, bevB=bev, cell=cell, grain=grain, scale=scale)

    def panel(self, mat, outer, holes, y0, y1, grain=None, scale=None, reveal_mat=None, faces=(True, True), edges=True):
        """flat wall panel in the local XZ plane (x along, z up) from y=y0 (front) to y=y1 (back) with holes.
        outer/holes are lists of (x, z)."""
        loops = [outer] + holes
        tris = tessellate_polygon([[(x, z, 0) for x, z in L] for L in loops])
        flat = [pt for L in loops for pt in L]
        part = self.P(mat)
        g = self._g(grain)
        for t in tris:
            a, b, c = [flat[i] for i in t]
            fa = [self.T((p[0], y0, p[1])) for p in (a, b, c)]
            # orient front face toward -y
            n = (fa[1] - fa[0]).cross(fa[2] - fa[0])
            fy = self.xf.to_3x3() @ Vector((0, -1, 0))
            if n.dot(fy) < 0:
                fa = fa[::-1]; a, b, c = c, b, a
            if faces[0]:
                part.face_tiled(fa, g, scale)
            if faces[1]:
                part.face_tiled([self.T((p[0], y1, p[1])) for p in (c, b, a)], g, scale)
        if not edges:          # thin sheets (window glass) buried in a frame: no edge strips to z-fight
            return
        rp = self.P(reveal_mat or mat)
        for L in loops:
            for i in range(len(L)):
                p, q = L[i], L[(i + 1) % len(L)]
                rp.face_tiled([self.T((p[0], y0, p[1])), self.T((q[0], y0, q[1])),
                               self.T((q[0], y1, q[1])), self.T((p[0], y1, p[1]))], g, scale)

    def tri_prism(self, mat, pts2d, y0, y1, grain=None, scale=None):
        """filled polygon (no holes) extruded between y0 and y1 (gable infill)."""
        self.panel(mat, pts2d, [], y0, y1, grain=grain, scale=scale)

    def lathe(self, mat, prof, segs=24, center=(0, 0, 0), cap_top=True, cap_bot=True, scale=None,
              lean=(0.0, 0.0), twist=0.0, rot=None):
        """prof = [(r, z)] bottom -> top.  lean: (dx, dy) offset at the top, applied with z^2 (a crooked hat)."""
        part = self.P(mat)
        sc = scale or STUDS.get(mat, 4.0)
        c = Vector(center)
        zmax = max(z for r, z in prof) or 1.0
        R = Euler(rot).to_matrix() if rot else None
        rings = []
        for r, z in prof:
            f = (z / zmax) ** 2
            ring = []
            for k in range(segs):
                a = 2 * math.pi * k / segs + twist * (z / zmax)
                v = Vector((r * math.cos(a) + lean[0] * f, r * math.sin(a) + lean[1] * f, z))
                if R:
                    v = R @ v
                ring.append(self.T(c + v))
            rings.append(ring)
        # arc length for v
        L = [0.0]
        for i in range(1, len(prof)):
            L.append(L[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        rmax = max(r for r, z in prof) or 1
        circ = 2 * math.pi * rmax
        for i in range(len(rings) - 1):
            for k in range(segs):
                k2 = (k + 1) % segs
                u0, u1 = k / segs * circ / sc, (k + 1) / segs * circ / sc
                v0, v1 = L[i] / sc, L[i + 1] / sc
                pts = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
                if prof[i][0] < 1e-6:
                    part.add_face([pts[0], pts[2], pts[3]], [(u0, v0), (u1, v1), (u0, v1)])
                elif prof[i + 1][0] < 1e-6:
                    part.add_face([pts[0], pts[1], pts[2]], [(u0, v0), (u1, v0), (u1, v1)])
                else:
                    part.add_face(pts, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        if cap_bot and prof[0][0] > 1e-6:
            ring = rings[0][::-1]
            part.face_tiled(ring, None, scale)
        if cap_top and prof[-1][0] > 1e-6:
            part.face_tiled(rings[-1], None, scale)

    def tube(self, mat, path, r, segs=8, closed=False, scale=None):
        """round tube along a polyline (iron scrolls, chandelier rings, rope)."""
        part = self.P(mat)
        sc = scale or STUDS.get(mat, 3.0)
        path = [Vector(p) for p in path]
        n = len(path)
        rings = []
        prev_side = None
        for i, p in enumerate(path):
            if closed:
                t = (path[(i + 1) % n] - path[i - 1]).normalized()
            else:
                t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
            if prev_side is None:
                up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                side = t.cross(up).normalized()
            else:
                side = (prev_side - t * prev_side.dot(t)).normalized()
            prev_side = side
            up2 = side.cross(t).normalized()
            rings.append([self.T(p + (side * math.cos(2 * math.pi * k / segs) + up2 * math.sin(2 * math.pi * k / segs)) * r)
                          for k in range(segs)])
        L = [0.0]
        for i in range(1, n):
            L.append(L[-1] + (path[i] - path[i - 1]).length)
        cnt = n if closed else n - 1
        for i in range(cnt):
            i2 = (i + 1) % n
            for k in range(segs):
                k2 = (k + 1) % segs
                part.add_face([rings[i][k], rings[i][k2], rings[i2][k2], rings[i2][k]],
                              [(k / segs * 2 * math.pi * r / sc, L[i] / sc), ((k + 1) / segs * 2 * math.pi * r / sc, L[i] / sc),
                               ((k + 1) / segs * 2 * math.pi * r / sc, L[i2] / sc if i2 else L[-1] / sc), (k / segs * 2 * math.pi * r / sc, L[i2] / sc if i2 else L[-1] / sc)])
        if not closed:
            part.face_tiled(rings[0][::-1], None, scale); part.face_tiled(rings[-1], None, scale)

    def disc(self, mat, center, r, normal=(0, 0, 1), segs=12):
        c = Vector(center); n = Vector(normal).normalized()
        u = n.orthogonal().normalized(); v = n.cross(u)
        pts = [self.T(c + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)]
        self.P(mat).face_tiled(pts)

    # ---------------------------------------------------------------- finish / export
    def finish(self, coll=None, smooth_angle=40.0):
        coll = coll or bpy.context.scene.collection
        root = bpy.data.objects.new(self.name, None)
        coll.objects.link(root)
        objs = []
        for mat, part in sorted(self.parts.items()):
            if not part.f:
                continue
            chunks = _split(part)
            for ci, (V, F, UV) in enumerate(chunks):
                nm = f"{self.name}_{mat}" + (f"_{ci + 1}" if len(chunks) > 1 else "")
                me = bpy.data.meshes.new(nm)
                me.from_pydata(V, [], F)
                uvl = me.uv_layers.new(name="UVMap")
                flat = [c for uv in UV for c in uv]
                if len(flat) == len(me.loops) * 2:
                    uvl.data.foreach_set("uv", flat)
                # weld coincident verts of each primitive, then point every closed shell outward
                # (Roblox culls back faces, so winding must be right)
                bm = bmesh.new(); bm.from_mesh(me)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
                if mat not in OPEN_MATS:
                    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(me); bm.free()
                me.validate(clean_customdata=False)
                me.materials.append(material(mat))
                me.shade_smooth()
                try:
                    me.set_sharp_from_angle(angle=math.radians(smooth_angle))
                except Exception:
                    pass
                ob = bpy.data.objects.new(nm, me)
                coll.objects.link(ob)
                ob.parent = root
                objs.append(ob)
        root["colliders"] = json.dumps(self.cols)
        root["lights"] = json.dumps(self.lights)
        return root, objs

    def report(self):
        out = {m: p.tris() for m, p in sorted(self.parts.items())}
        return out, sum(out.values())


def _split(part):
    """split a part into chunks under TRI_LIMIT (by face order, which follows build order = spatially coherent)."""
    tot = part.tris()
    if tot <= TRI_LIMIT:
        return [(part.v, part.f, part.uv)]
    chunks = []; V = []; F = []; UV = []; cnt = 0; remap = {}
    uv_i = 0
    corner_uv = part.uv
    # face corners are stored in order: build per-face uv slices
    starts = []
    acc = 0
    for f in part.f:
        starts.append(acc); acc += len(f)
    for fi, f in enumerate(part.f):
        if cnt + len(f) - 2 > TRI_LIMIT - 50:
            chunks.append((V, F, UV)); V, F, UV, cnt, remap = [], [], [], 0, {}
        idx = []
        for vi in f:
            if vi not in remap:
                remap[vi] = len(V); V.append(part.v[vi])
            idx.append(remap[vi])
        F.append(tuple(idx)); UV.extend(corner_uv[starts[fi]:starts[fi] + len(f)]); cnt += len(f) - 2
    if F:
        chunks.append((V, F, UV))
    return chunks


def export_fbx(root, path):
    """export one asset (root empty + its meshes) as FBX, 1 BU = 1 stud (set the Roblox importer to studs)."""
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for c in root.children_recursive:
        c.select_set(True)
    bpy.context.view_layer.objects.active = root
    # every FBX path mode writes an absolute texture FileName (the repo is public: no local paths).
    # Roblox ignores FBX textures (SurfaceAppearance comes from materials.json), so detach the images
    # while writing: material names still export, texture paths don't. Restored afterwards.
    saved = {}
    for m in bpy.data.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    saved[n] = n.image
                    n.image = None
    try:
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
                                 axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_mesh_modifiers=True,
                                 path_mode="STRIP", embed_textures=False, bake_anim=False, add_leaf_bones=False)
    finally:
        for n, im in saved.items():
            n.image = im


def save_blend(path):
    """save uncompressed with relative image paths, then blank any absolute local path left in the file
    (Blender writes the save path into FileGlobal; all such fields are fixed-size, NUL-padded char arrays)."""
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=False)
    data = bytearray(open(path, "rb").read())
    home = os.path.expanduser("~")
    for pre in {home, home.replace("\\", "/")}:
        pre = pre.encode()
        i = data.find(pre)
        while i >= 0:
            start = i
            while start > 0 and 32 <= data[start - 1] < 127:   # back up to the string start (drive letter)
                start -= 1
            end = data.index(0, i)
            new = os.path.basename(data[start:end].decode("latin-1").replace("\\", "/")).encode()
            data[start:end] = new + b"\0" * (end - start - len(new))
            i = data.find(pre, start + 1)
    try:                                   # zstd-compress the cleaned file (Blender opens zstd .blend files directly)
        import zstandard
        data = zstandard.ZstdCompressor(level=12).compress(bytes(data))
    except ImportError:
        pass
    open(path, "wb").write(data)


def roblox_colliders(root):
    """colliders in Roblox space: Blender (x, y, z) -> Roblox (x, z, -y)."""
    cols = json.loads(root.get("colliders", "[]"))
    out = []
    for c in cols:
        x, y, z = c["c"]; sx, sy, sz = c["s"]
        out.append(dict(pos=[round(x, 3), round(z, 3), round(-y, 3)], size=[round(abs(sx), 3), round(abs(sz), 3), round(abs(sy), 3)],
                        yaw_deg=round(math.degrees(c["yaw"]), 2)))
    return out


def roblox_lights(root):
    out = []
    for L in json.loads(root.get("lights", "[]")):
        x, y, z = L["p"]
        out.append(dict(pos=[round(x, 3), round(z, 3), round(-y, 3)],
                        color=[int(255 * min(1, c)) for c in L["c"]], range=L["range"], brightness=L["brightness"],
                        kind=L.get("kind", "int")))
    return out
