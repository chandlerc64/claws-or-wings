"""enemykit.py - geometry, rig, bake and export helpers for the Sunken Crypt enemies (build_enemies.py).

Frame: 1 Blender unit = 1 stud, Z up, the creature faces Blender +Y, its right side is +X, the ground point under it is
the origin.  Roblox-local (x, y, z) = Blender (x, z, -y), so it faces Roblox -Z like every Roblox character.

A creature is a set of RIGID parts (R15 names + extras), each one mesh object whose origin is its joint pivot and whose
parent is the part it hangs from: Motor6D-ready.  Rest pose = identity rotations.
"""
import math, random, json, os
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler, noise

TAU = math.pi * 2


# ------------------------------------------------------------------ mesh builders (all return bmesh-free mesh objects)
def _obj(name, me):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _evaluated_copy(o, name):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    me.name = name
    return _obj(name, me)


def skin_tube(name, pts, radii, subdiv=2, smooth_iters=0):
    """an organic tube through pts (Vector-ables) with a radius per point (float or (rx, ry)): Skin + Subsurf, applied."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [(i, i + 1) for i in range(len(pts) - 1)], [])
    o = _obj(name, me)
    sk = o.modifiers.new("skin", "SKIN")
    sk.use_smooth_shade = True
    sk.branch_smoothing = 0.0
    for i, r in enumerate(radii):
        rr = (r, r) if isinstance(r, (int, float)) else r
        o.data.skin_vertices[0].data[i].radius = rr
    o.data.skin_vertices[0].data[0].use_root = True
    if subdiv:
        ss = o.modifiers.new("ss", "SUBSURF"); ss.levels = subdiv; ss.render_levels = subdiv
    o = _evaluated_copy(o, name)
    if smooth_iters:
        smooth(o, smooth_iters)
    return o


def grid_surface(name, fn, nu, nv, closed_u=False, thick=0.0, cap=True):
    """parametric surface fn(u, v) -> Vector for u, v in [0, 1]; optional thickness (shell, closed rim)."""
    bm = bmesh.new()
    cols = nu if closed_u else nu + 1
    rows = []
    for j in range(nv + 1):
        row = []
        for i in range(cols):
            row.append(bm.verts.new(fn(i / nu, j / nv)))
        rows.append(row)
    for j in range(nv):
        for i in range(nu):
            a = rows[j][i]; b = rows[j][(i + 1) % cols]; c = rows[j + 1][(i + 1) % cols]; d = rows[j + 1][i]
            if len({a, b, c, d}) == 4:
                bm.faces.new((a, b, c, d))
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me)
    if thick:
        so = o.modifiers.new("so", "SOLIDIFY"); so.thickness = thick; so.offset = 0.0; so.use_rim = cap
        o = _evaluated_copy(o, name)
    shade_smooth(o)
    return o


def ellipsoid(name, c, r, segs=16, rings=10):
    rx, ry, rz = (r, r, r) if isinstance(r, (int, float)) else r
    def f(u, v):
        th = u * TAU; ph = -math.pi / 2 + v * math.pi
        return Vector((c[0] + rx * math.cos(ph) * math.cos(th), c[1] + ry * math.cos(ph) * math.sin(th), c[2] + rz * math.sin(ph)))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in bm.verts:
        p = v.co
        v.co = Vector((c[0] + rx * p.x, c[1] + ry * p.y, c[2] + rz * p.z))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me); shade_smooth(o)
    return o


def cone(name, base, tip, r0, r1=0.0, segs=8, rings=3, bend=None):
    """a tapered spike (claws, teeth, arrowheads) from base to tip; bend = sideways offset vector at the tip (curve)."""
    base = Vector(base); tip = Vector(tip)
    pts = []; rad = []
    for k in range(rings + 1):
        t = k / rings
        p = base.lerp(tip, t)
        if bend is not None:
            p = p + Vector(bend) * (t * t)
        pts.append(p); rad.append(max(r0 + (r1 - r0) * t, 0.004))
    return tube(name, pts, rad, segs=segs, cap_end=True)


def tube(name, pts, rad, segs=8, cap_start=True, cap_end=True):
    """a ring-swept tube (exact control, cheap): parallel-transported frames, closed with fans."""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        tans.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(up).normalized()
    rings = []
    for i in range(n):
        if i:
            axis = tans[i - 1].cross(tans[i])
            if axis.length > 1e-6:
                ang = tans[i - 1].angle(tans[i])
                nrm = Matrix.Rotation(ang, 3, axis.normalized()) @ nrm
        bnm = tans[i].cross(nrm).normalized()
        r = rad[i]
        rx, ry = (r, r) if isinstance(r, (int, float)) else r
        ring = [bm.verts.new(pts[i] + nrm * (math.cos(TAU * k / segs) * rx) + bnm * (math.sin(TAU * k / segs) * ry)) for k in range(segs)]
        rings.append(ring)
    for i in range(n - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    if cap_start:
        c = bm.verts.new(pts[0] - tans[0] * 0.0)
        for k in range(segs):
            bm.faces.new((rings[0][(k + 1) % segs], rings[0][k], c))
    if cap_end:
        c = bm.verts.new(pts[-1] + tans[-1] * 0.0)
        for k in range(segs):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % segs], c))
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(name, me); shade_smooth(o)
    return o


def shade_smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


def deform(o, fn):
    """fn(Vector co, Vector normal) -> new co, applied to every vertex."""
    me = o.data
    me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
    nrm = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, nrm):
        v.co = fn(v.co.copy(), n)
    me.update()


def displace_noise(o, amp, scale, seed=0, along_normal=True):
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    def f(co, n):
        d = noise.noise(co * scale + off) * amp
        return co + n * d if along_normal else co + Vector((d, d, d))
    deform(o, f)


def smooth(o, iters=1, factor=0.5):
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(iters):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=factor, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data); bm.free()


def join(objs, name):
    """merge objects into one (world transforms applied), keeping their materials as slots."""
    objs = [o for o in objs if o is not None]
    mats = []
    for o in objs:
        for m in o.data.materials:
            if m is not None and m not in mats:
                mats.append(m)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for o in objs:
        tmp = o.data.copy()
        tmp.transform(o.matrix_world)
        remap = [mats.index(m) if m in mats else 0 for m in tmp.materials] or [0]
        for p in tmp.polygons:
            p.material_index = remap[min(p.material_index, len(remap) - 1)]
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        bpy.data.objects.remove(o)
    o = _obj(name, me)
    return o


def copy_obj(o, name=None):
    me = o.data.copy()
    c = _obj(name or (o.name + "_hi"), me)
    c.matrix_world = o.matrix_world.copy()
    return c


def mirror_x(o, name):
    me = o.data.copy(); me.name = name
    me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    me.flip_normals()
    return _obj(name, me)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ------------------------------------------------------------------ materials (procedural, baked later)
def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m, nt, bsdf


def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)


# ------------------------------------------------------------------ rig
class Rig:
    """parts: name -> dict(obj, parent, joint, pivot).  build() turns loose model-space meshes into a parented
    hierarchy with origins at the pivots (identity rotations = rest)."""

    def __init__(self, name, hip_height, root_size):
        self.name = name
        self.hip = hip_height
        self.root_size = root_size          # Roblox (x, y, z) size of the HumanoidRootPart
        self.parts = {}
        self.order = []
        self.pieces = {}                    # part -> list of loose objects (model space)
        self.highs = {}                     # part -> bake-source objects (model space, never shipped)

    def add(self, part, obj, high=None):
        """obj = the shipped (low) piece; high = its bake source (default: a copy of obj)."""
        if isinstance(obj, tuple):
            obj, high = obj
        self.pieces.setdefault(part, []).append(obj)
        self.highs.setdefault(part, []).append(high if high is not None else copy_obj(obj))
        return obj

    def define(self, part, parent, joint, pivot):
        self.parts[part] = dict(parent=parent, joint=joint, pivot=Vector(pivot))
        self.order.append(part)

    def build(self, mat_for=None):
        coll = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(coll)
        objs = {}
        # the HumanoidRootPart: an invisible box (Roblox makes it; here only as the hierarchy root + a ghost for renders)
        sx, sy, sz = self.root_size
        rootc = Vector((0, 0, self.hip + sy / 2))
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sz, v.co.z * sy))
        me = bpy.data.meshes.new("HumanoidRootPart"); bm.to_mesh(me); bm.free()
        root = bpy.data.objects.new("HumanoidRootPart", me); coll.objects.link(root)
        root.location = rootc
        root.hide_render = True
        objs["HumanoidRootPart"] = root
        for part in self.order:
            P = self.parts[part]
            o = join(self.pieces[part], part)
            for c in o.users_collection:
                c.objects.unlink(o)
            coll.objects.link(o)
            o.data.transform(Matrix.Translation(-P["pivot"]))
            parent = objs[P["parent"]]
            ppiv = rootc if P["parent"] == "HumanoidRootPart" else self.parts[P["parent"]]["pivot"]
            o.parent = parent
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.location = P["pivot"] - ppiv
            o.rotation_mode = "XYZ"
            if mat_for:
                assign(o, mat_for(part))
            objs[part] = o
        hc = bpy.data.collections.new(self.name + "_hi")
        bpy.context.scene.collection.children.link(hc)
        self.hi = {}
        for part in self.order:
            h = join(self.highs[part], part + "_hi")
            for c in h.users_collection:
                c.objects.unlink(h)
            hc.objects.link(h)
            h.hide_render = True
            self.hi[part] = h
        self.hi_coll = hc
        self.objs = objs
        self.coll = coll
        bpy.context.view_layer.update()
        return objs

    def attach(self, part, parent, joint, pivot, low, high=None):
        """add a part AFTER build (rest pose): low/high in model rest space."""
        pivot = Vector(pivot)
        self.parts[part] = dict(parent=parent, joint=joint, pivot=pivot)
        self.order.append(part)
        high = high if high is not None else copy_obj(low)
        low.name = part
        for c in low.users_collection:
            c.objects.unlink(low)
        self.coll.objects.link(low)
        low.data.transform(Matrix.Translation(-pivot))
        low.parent = self.objs[parent]
        low.matrix_parent_inverse = Matrix.Identity(4)
        ppiv = Vector((0, 0, self.hip + self.root_size[1] / 2)) if parent == "HumanoidRootPart" else self.parts[parent]["pivot"]
        low.location = pivot - ppiv
        low.rotation_mode = "XYZ"
        self.objs[part] = low
        high.name = part + "_hi"
        for c in high.users_collection:
            c.objects.unlink(high)
        self.hi_coll.objects.link(high)
        high.hide_render = True
        self.hi[part] = high
        bpy.context.view_layer.update()
        return low

    def apply_pose(self, pose, root=(0, 0, 0)):
        """set (not key) a pose and update, for reading world matrices."""
        for part in self.order:
            o = self.objs[part]
            o.rotation_euler = Euler([math.radians(a) for a in pose.get(part, (0, 0, 0))], "XYZ")
            if self.parts[part]["parent"] == "HumanoidRootPart":
                o.location = self.parts[part]["pivot"] - Vector((0, 0, self.hip + self.root_size[1] / 2)) + Vector(root)
        bpy.context.view_layer.update()

    def world_rot_eul(self, part, pose, world_q):
        """local Euler (deg) for part so its WORLD rotation is world_q, given the pose of its ancestors."""
        self.apply_pose(pose)
        P = self.objs[part].parent.matrix_world.to_quaternion()
        q = P.inverted() @ world_q
        return tuple(math.degrees(a) for a in q.to_euler("XYZ"))

    def ik2(self, pose, upper, lower, end, target, pole, root=(0, 0, 0)):
        """two-bone IK: writes Euler (deg) for upper and lower into pose so the end part's pivot reaches target,
        the middle joint bending toward pole (world points)."""
        pose[upper] = (0, 0, 0); pose[lower] = (0, 0, 0)
        self.apply_pose(pose, root)
        u = self.objs[upper]; l = self.objs[lower]; e = self.objs[end]
        sh = u.matrix_world.translation.copy()
        L1 = l.location.length; L2 = e.location.length
        target = Vector(target); d = target - sh
        dl = min(d.length, (L1 + L2) * 0.999)
        dn = d.normalized()
        a = (L1 * L1 + dl * dl - L2 * L2) / (2 * dl)
        h = math.sqrt(max(L1 * L1 - a * a, 0.0))
        pv = Vector(pole) - sh
        pv = (pv - dn * pv.dot(dn)).normalized()
        elbow = sh + dn * a + pv * h
        wrist = sh + dn * dl
        P = u.parent.matrix_world.to_quaternion()
        q1 = l.location.normalized().rotation_difference(P.inverted() @ (elbow - sh).normalized())
        pose[upper] = tuple(math.degrees(x) for x in q1.to_euler("XYZ"))
        q2 = e.location.normalized().rotation_difference((P @ q1).inverted() @ (wrist - elbow).normalized())
        pose[lower] = tuple(math.degrees(x) for x in q2.to_euler("XYZ"))
        return pose

    def mesh_parts(self):
        return [self.objs[p] for p in self.order]

    # ---------------- animation
    def pose(self, frame, pose, root=(0, 0, 0)):
        """pose: part -> (rx, ry, rz) degrees about Blender local axes; root: LowerTorso offset (Root joint)."""
        for part in self.order:
            o = self.objs[part]
            r = pose.get(part, (0, 0, 0))
            o.rotation_euler = Euler([math.radians(a) for a in r], "XYZ")
            o.keyframe_insert("rotation_euler", frame=frame)
            if self.parts[part]["parent"] == "HumanoidRootPart":
                base = self.parts[part]["pivot"] - Vector((0, 0, self.hip + self.root_size[1] / 2))
                o.location = base + Vector(root)
                o.keyframe_insert("location", frame=frame)

    def action(self, name, keys, fps=30, loop=False, markers=(), priority="Action"):
        """keys: list of (time_s, pose, root).  One Blender action per part (slotted actions in 5.x: per object)."""
        self.anims = getattr(self, "anims", {})
        keys = [(round(t * fps) / fps, pose, root) for (t, pose, root) in keys]     # frame-exact times
        markers = [(n, round(t * fps) / fps) for (n, t) in markers]
        for o in self.mesh_parts():
            o.animation_data_clear()
        for (t, pose, root) in keys:
            self.pose(round(t * fps), pose, root)
        for o in self.mesh_parts():
            ad = o.animation_data
            if ad and ad.action:
                ad.action.name = f"{self.name}_{name}_{o.name}"
                for fc in _fcurves(ad.action):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CUBIC"; kp.easing = "EASE_IN_OUT"
                ad.action.use_fake_user = True
        length = keys[-1][0]
        self.anims[name] = dict(length=length, loop=loop, priority=priority, markers=list(markers), fps=fps, keys=keys,
                                times=sorted({round(k[0] * fps) for k in keys}))
        self.anims[name]["actions"] = {o.name: o.animation_data.action.name for o in self.mesh_parts() if o.animation_data and o.animation_data.action}
        return self.anims[name]

    def use_action(self, name):
        for o in self.mesh_parts():
            an = self.anims[name]["actions"].get(o.name)
            if o.animation_data is None:
                o.animation_data_create()
            o.animation_data.action = bpy.data.actions.get(an) if an else None
            if o.animation_data.action is not None:
                slots = getattr(o.animation_data.action, "slots", None)
                if slots and len(slots):
                    o.animation_data.action_slot = slots[0]

    def rest(self):
        for o in self.mesh_parts():
            if o.animation_data:
                o.animation_data.action = None
            o.rotation_euler = (0, 0, 0)
            P = self.parts[o.name]
            if P["parent"] == "HumanoidRootPart":
                o.location = P["pivot"] - Vector((0, 0, self.hip + self.root_size[1] / 2))
        bpy.context.view_layer.update()


def _fcurves(action):
    """fcurves of an action (Blender 5 slotted actions keep them in layers/strips/channelbags)."""
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ Roblox conversions
def rb(v):
    """Blender vector -> Roblox-local (x, y, z) list."""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def rb_inv(r):
    """Roblox-local list -> Blender vector."""
    return Vector((r[0], -r[2], r[1]))


def rb_quat(q):
    """Blender quaternion -> Roblox quaternion (x, y, z, w): the axis maps like a position, the angle is unchanged."""
    return [round(q.x, 5), round(q.z, 5), round(-q.y, 5), round(q.w, 5)]


# ------------------------------------------------------------------ metaballs: blended anatomy
MB_K = 1.0 / 0.575          # field radius per visible radius at stiffness 2, threshold 0.6 (measured)


class Meta:
    """one metaball family (its own base name, so it never blends with another part), converted to a mesh and
    decimated to a triangle budget.  Radii are VISIBLE radii."""
    _n = 0

    def __init__(self, name, res=0.03, xf=None):
        Meta._n += 1
        self.name = name
        self.mb = bpy.data.metaballs.new(f"mb{Meta._n}{name}")
        self.mb.resolution = self.mb.render_resolution = res
        self.mb.threshold = 0.6
        self.o = bpy.data.objects.new(f"mbx{Meta._n}{name}", self.mb)   # unique base name = own family
        bpy.context.scene.collection.objects.link(self.o)
        self.xf = xf or Matrix.Identity(4)

    def _el(self, kind, co, r, neg=False, stiff=2.0):
        e = self.mb.elements.new()
        e.type = kind
        e.co = self.xf @ Vector(co)
        e.radius = r * MB_K
        e.stiffness = stiff
        e.use_negative = neg
        return e

    def ball(self, c, r, neg=False, stiff=2.0):
        return self._el("BALL", c, r, neg, stiff)

    def capsule(self, p0, p1, r, neg=False, stiff=2.0):
        p0 = self.xf @ Vector(p0); p1 = self.xf @ Vector(p1)
        d = p1 - p0
        e = self.mb.elements.new()
        e.type = "CAPSULE"
        e.co = (p0 + p1) / 2
        e.size_x = max(d.length / 2, 1e-3)
        e.radius = r * MB_K
        e.stiffness = stiff
        e.use_negative = neg
        e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized()) if d.length > 1e-6 else Quaternion()
        return e

    def chain(self, pts, radii, stiff=2.0):
        for a, b, ra, rb_ in zip(pts, pts[1:], radii, radii[1:]):
            self.capsule(a, b, (ra + rb_) / 2, stiff=stiff)

    def ellip(self, c, r, rot=None, neg=False, stiff=2.0):
        e = self.mb.elements.new()
        e.type = "ELLIPSOID"
        e.co = self.xf @ Vector(c)
        rx, ry, rz = r
        big = max(r)
        e.radius = big * MB_K
        e.size_x, e.size_y, e.size_z = rx / big, ry / big, rz / big
        q = self.xf.to_quaternion()
        if rot is not None:
            q = q @ (rot if isinstance(rot, Quaternion) else Euler(rot).to_quaternion())
        e.rotation = q
        e.stiffness = stiff
        e.use_negative = neg
        return e

    def mesh(self, target=None, hi_cap=60000, detail=((0.006, 22.0), (0.012, 7.0)), seed=0, mat=None):
        """-> (low, high).  high = the metaball surface (capped) + fine noise detail, the normal-bake source;
        low = the same surface decimated to `target` tris, the shipped mesh."""
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(self.o.evaluated_get(dg))
        bpy.data.objects.remove(self.o)
        hi = _obj(self.name + "_hi", me)
        if tris(hi) > hi_cap:
            dm = hi.modifiers.new("dec", "DECIMATE"); dm.ratio = hi_cap / tris(hi)
            hi = _evaluated_copy(hi, self.name + "_hi")
        lo = copy_obj(hi, self.name)
        if target and tris(lo) > target:
            dm = lo.modifiers.new("dec", "DECIMATE"); dm.ratio = target / tris(lo)
            lo = _evaluated_copy(lo, self.name)
        for k, (amp, sc) in enumerate(detail):
            displace_noise(hi, amp, sc, seed * 7 + k)
        shade_smooth(hi); shade_smooth(lo)
        if mat is not None:
            assign(hi, mat); assign(lo, mat)
        return lo, hi


def look_quat(fwd, up=(0, 0, 1)):
    """rotation taking +Y to fwd with +Z toward up."""
    f = Vector(fwd).normalized()
    r = f.cross(Vector(up)).normalized()
    u = r.cross(f)
    return Matrix((r, f, u)).transposed().to_quaternion()
