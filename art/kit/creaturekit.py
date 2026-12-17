"""creaturekit: shared all-quad builders, rig assembly, checks, pose test, renders and export for every animal.

An animal script does:
    import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "kit"))
    from creaturekit import *
    K = Creature("Rabbit", here=os.path.dirname(os.path.abspath(__file__)), tri_budget=2000, colours={...})
    p = K.part("Body1", pivot, parent=None); K.lathe(p, rings, n, "Fur", su=..); p.sink = ...
    K.mirror("LegFL", "LegFR", parent="Body1")
    K.finish(order=[...], poses={...}, views={...})
Conventions (same as the Mouse): 1 unit = 1 stud, +Y forward, +X = the animal's left, +Z up, origin on the ground.
Each named part is one closed all-quad mesh object whose origin is its pivot, parented in rig order under <Name>Rig.
The build exits 1 and does not export if any check fails.
"""
import bpy, bmesh, math, json, os, sys
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

Y = Vector((0, 1, 0))
X = Vector((1, 0, 0))
Z = Vector((0, 0, 1))
DOWN = Vector((0, 0, -1))


def frame(d):
    d = d.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    u = d.cross(up).normalized()
    v = u.cross(d).normalized()
    return u, v


class Part:
    def __init__(self, name, pivot, parent):
        self.name, self.pivot, self.parent = name, Vector(pivot), parent
        self.bm = bmesh.new()
        self.sink = []        # verts that must stay inside the parent's closed shell in every pose


class Creature:
    def __init__(self, name, here, tri_budget, colours):
        self.name, self.here, self.budget = name, here, tri_budget
        self.colours = colours
        self.mat_idx = {k: i for i, k in enumerate(colours)}
        self.parts = {}
        self.report = []
        self.ok = True
        self.mirrors = []
        os.makedirs(os.path.join(here, "renders"), exist_ok=True)

    # ------------------------------------------------------------ logging
    def log(self, *a):
        s = " ".join(str(x) for x in a)
        print(s)
        self.report.append(s)

    # ------------------------------------------------------------ builders (all quads by construction)
    def part(self, name, pivot, parent):
        p = Part(name, pivot, parent)
        self.parts[name] = p
        return p

    def ladder(self, bm, ring, mat):
        n = len(ring)
        assert n % 2 == 0, "ladder needs an even vertex count"
        for i in range(n // 2 - 1):
            bm.faces.new((ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i])).material_index = mat

    def lathe(self, p, rings, n, mat, su=1.0, sv=1.0, twist=0.0):
        """rings: [(centre, axis, radius)]; radius never 0 (stop small and cap). Returns the vertex rings."""
        m = self.mat_idx[mat]
        out = []
        for c, d, r in rings:
            assert r > 0.004, "lathe radius must never reach 0"
            u, v = frame(d)
            out.append([p.bm.verts.new(c + u * math.cos(twist + 2 * math.pi * i / n) * r * su
                                       + v * math.sin(twist + 2 * math.pi * i / n) * r * sv) for i in range(n)])
        for a, b in zip(out, out[1:]):
            for i in range(n):
                j = (i + 1) % n
                p.bm.faces.new((a[i], a[j], b[j], b[i])).material_index = m
        self.ladder(p.bm, out[0], m)
        self.ladder(p.bm, out[-1], m)
        return out

    def cbox(self, p, centre, size, chamfer, mat, axis="Y"):
        """Box with only its 4 long edges chamfered (octagon prism), long axis X/Y/Z, ladder caps."""
        m = self.mat_idx[mat]
        L = {"X": 0, "Y": 1, "Z": 2}[axis]
        a_, b_ = [i for i in range(3) if i != L]
        sa, sb, sl = size[a_] / 2, size[b_] / 2, size[L] / 2
        c = chamfer
        octo = [(sa, sb - c), (sa - c, sb), (-sa + c, sb), (-sa, sb - c),
                (-sa, -sb + c), (-sa + c, -sb), (sa - c, -sb), (sa, -sb + c)]
        rings = []
        for l in (-sl, sl):
            ring = []
            for pa, pb in octo:
                co = [0, 0, 0]
                co[a_], co[b_], co[L] = pa, pb, l
                ring.append(p.bm.verts.new(centre + Vector(co)))
            rings.append(ring)
        A, B = rings
        for i in range(8):
            j = (i + 1) % 8
            p.bm.faces.new((A[i], A[j], B[j], B[i])).material_index = m
        self.ladder(p.bm, A, m)
        self.ladder(p.bm, B, m)

    def mirror(self, src, dst, parent):
        """dst = exact x -> -x mirror of src (left/right matched by construction, re-measured in checks)."""
        s = self.parts[src]
        s.bm.verts.index_update()
        bm = s.bm.copy()
        for v in bm.verts:
            v.co.x = -v.co.x
        for f in bm.faces:
            f.normal_flip()
        bm.verts.ensure_lookup_table()
        p = Part(dst, (-s.pivot.x, s.pivot.y, s.pivot.z), parent)
        p.bm = bm
        p.sink = [bm.verts[v.index] for v in s.sink]
        self.parts[dst] = p
        self.mirrors.append((src, dst))
        return p

    # ------------------------------------------------------------ finish: checks, scene, pose test, renders, export
    def finish(self, order, poses, views, closeups=(), ref_block_at=None, checks=()):
        """checks: [(label, fn(kit) -> (ok, detail))] run after the pose test (fn may call kit._apply / kit.world_verts)"""
        self._validate(order)
        self._build_scene(order)
        self._pose_test(order, poses)
        for label, fn in checks:
            good, detail = fn(self)
            self.ok &= good
            self.log("check %s: %s %s" % (label, "OK" if good else "FAIL", detail))
        self._apply(order, {})
        self._render(order, poses, views, closeups, ref_block_at)
        self._write(order, poses)
        sys.exit(0 if self.ok else 1)

    def _validate(self, order):
        total = 0
        for name in order:
            bm = self.parts[name].bm
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            tris = sum(1 for f in bm.faces if len(f.verts) == 3)
            ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
            boundary = sum(1 for e in bm.edges if e.is_boundary)
            nonman = sum(1 for e in bm.edges if not e.is_manifold)
            q = len(bm.faces)
            total += q
            good = tris == 0 and ngons == 0 and boundary == 0 and nonman == 0
            self.ok &= good
            self.log("%-7s quads %4d  tris %d  ngons %d  boundary %d  non-manifold %d  %s"
                     % (name, q, tris, ngons, boundary, nonman, "OK" if good else "FAIL"))
        good = total * 2 <= self.budget
        self.ok &= good
        self.log("TOTAL quads %d = %d tris (budget %d) %s" % (total, total * 2, self.budget, "OK" if good else "FAIL"))
        for l, r in self.mirrors:
            lb, rb = self.parts[l].bm, self.parts[r].bm
            lb.verts.ensure_lookup_table(); rb.verts.ensure_lookup_table()
            err = max((Vector((-a.co.x, a.co.y, a.co.z)) - b.co).length for a, b in zip(lb.verts, rb.verts))
            lp, rp = self.parts[l].pivot, self.parts[r].pivot
            pe = (Vector((-lp.x, lp.y, lp.z)) - rp).length
            good = err < 1e-6 and pe < 1e-6 and len(lb.verts) == len(rb.verts)
            self.ok &= good
            self.log("mirror %s/%s: max vertex error %.1e, pivot error %.1e %s" % (l, r, err, pe, "OK" if good else "FAIL"))

    def _build_scene(self, order):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = []
        for k, col in self.colours.items():
            m = bpy.data.materials.new("%s_%s" % (self.name, k))
            m.diffuse_color = col
            mats.append(m)
        self.obj = {}
        for name in order:
            P = self.parts[name]
            bm = P.bm
            for v in bm.verts:
                v.co -= P.pivot
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(30):
                    e.smooth = False
            bm.verts.index_update()
            P.sink_idx = [v.index for v in P.sink]
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            for m in mats:
                me.materials.append(m)
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            self.obj[name] = ob
        self.root = bpy.data.objects.new(self.name + "Rig", None)
        self.root.empty_display_size = 0.3
        bpy.context.scene.collection.objects.link(self.root)
        for name in order:
            P, ob = self.parts[name], self.obj[name]
            ppiv = self.parts[P.parent].pivot if P.parent else Vector((0, 0, 0))
            ob.parent = self.obj[P.parent] if P.parent else self.root
            ob.location = P.pivot - ppiv
        bpy.context.view_layer.update()

    def fold_check(self, order, pose, wings, body="Body1", tail="Tail1", limit=0.10):
        """Rook's fold spec: every wing point within `limit` studs of the body surface, nothing past the tail tip"""
        self._apply(order, {})
        tip = min(v.y for v in self.world_verts(tail))
        self._apply(order, pose)
        bvh = self._bvh(self.obj[body])
        worst, ymin, vis, n = 0.0, 9.0, 0, 0
        for w in wings:
            for p in self.world_verts(w):
                n += 1; ymin = min(ymin, p.y)
                if not self._inside(bvh, p):
                    vis += 1; worst = max(worst, (bvh.find_nearest(p)[0] - p).length)
        self._apply(order, {})
        good = worst <= limit and ymin >= tip
        return good, "max %.3f studs outside the body (limit %.2f), wing min y %.2f vs tail tip %.2f, %d%% of wing points outside the body" % (
            worst, limit, ymin, tip, round(100 * vis / n))

    def world_verts(self, name):
        mw = self.obj[name].matrix_world
        return [mw @ v.co for v in self.obj[name].data.vertices]

    def _apply(self, order, pose):
        for name in order:
            self.obj[name].rotation_euler = Euler([math.radians(a) for a in pose.get(name, (0, 0, 0))], "XYZ")
        bpy.context.view_layer.update()

    @staticmethod
    def _bvh(ob):
        mw = ob.matrix_world
        return BVHTree.FromPolygons([mw @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])

    @staticmethod
    def _inside(bvh, pt):
        d = Vector((0.0123, 0.0071, 1.0)).normalized()
        hits, o = 0, pt.copy()
        for _ in range(64):
            loc, _n, _i, _d = bvh.ray_cast(o, d)
            if loc is None:
                break
            hits += 1
            o = loc + d * 1e-5
        return hits % 2 == 1

    def _pose_test(self, order, poses):
        for pname, pose in poses.items():
            self._apply(order, pose)
            bad = []
            for name in order:
                P = self.parts[name]
                if not P.parent or not P.sink_idx or name in pose.get("_open", ()):
                    continue
                bvh = self._bvh(self.obj[P.parent])
                mw = self.obj[name].matrix_world
                out = [i for i in P.sink_idx if not self._inside(bvh, mw @ self.obj[name].data.vertices[i].co)]
                if out:
                    bad.append("%s(%d/%d out)" % (name, len(out), len(P.sink_idx)))
            good = not bad
            self.ok &= good
            self.log("pose %-6s joints sealed: %s" % (pname, "OK, every child root ring inside its parent" if good else "FAIL " + ", ".join(bad)))
            if pose.get("_open"):
                self.log("    (pose %s: hinges %s not checked; allowed to open by spec)" % (pname, ", ".join(pose["_open"])))
        self._apply(order, {})

    def _render(self, order, poses, views, closeups, ref_block_at):
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "MATERIAL"
        sc.display.shading.show_cavity = True
        sc.render.resolution_x, sc.render.resolution_y = 1000, 700
        w = bpy.data.worlds.new("W"); sc.world = w; w.color = (0.82, 0.84, 0.87)
        extras = []
        if ref_block_at:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=ref_block_at); ref = bpy.context.object
            m = bpy.data.materials.new("Ref"); m.diffuse_color = (0.55, 0.62, 0.75, 1); ref.data.materials.append(m)
            extras.append(ref)
        bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0)); g = bpy.context.object
        m = bpy.data.materials.new("Ground"); m.diffuse_color = (0.72, 0.74, 0.70, 1); g.data.materials.append(m)
        extras.append(g)
        cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd)
        sc.collection.objects.link(cam); sc.camera = cam
        rdir = os.path.join(self.here, "renders")
        for f in os.listdir(rdir):
            if f.endswith(".png"):
                os.remove(os.path.join(rdir, f))

        def shoot(fname, loc, tgt, ortho):
            cam.location = Vector(loc)
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            cd.type = "ORTHO" if ortho else "PERSP"
            if ortho:
                cd.ortho_scale = ortho
            cd.lens = 50
            sc.render.filepath = os.path.join(rdir, fname)
            bpy.ops.render.render(write_still=True)

        for pname, pose in poses.items():
            self._apply(order, pose)
            for vname, (loc, tgt, ortho) in views.items():
                shoot("%s_%s.png" % (pname, vname), loc, tgt, ortho)
        for fname, pname, loc, tgt in closeups:
            self._apply(order, poses[pname])
            shoot(fname, loc, tgt, None)
        self._apply(order, {})
        bpy.data.objects.remove(cam, do_unlink=True)
        for o in extras:
            bpy.data.objects.remove(o, do_unlink=True)

    def _write(self, order, poses):
        bpy.context.view_layer.update()
        ws = [self.obj[n].matrix_world @ v.co for n in order for v in self.obj[n].data.vertices]
        lo = Vector((min(w.x for w in ws), min(w.y for w in ws), min(w.z for w in ws)))
        hi = Vector((max(w.x for w in ws), max(w.y for w in ws), max(w.z for w in ws)))
        self.log("measured rest bounds: width %.2f, length %.2f (y %.3f..%.3f), height %.2f (z %.3f..%.3f)"
                 % (hi.x - lo.x, hi.y - lo.y, lo.y, hi.y, hi.z - lo.z, lo.z, hi.z))
        rig = {"model": self.name, "units": "studs",
               "axes": "+Y forward, +X = the animal's left, +Z up, origin on the ground under the body",
               "restBoundsMeasured": {"min": [round(c, 3) for c in lo], "max": [round(c, 3) for c in hi]},
               "posesTested": poses,
               "parts": [{"name": n, "parent": self.parts[n].parent or self.name + "Rig",
                          "pivot": [round(c, 4) for c in self.parts[n].pivot],
                          "quads": len(self.obj[n].data.polygons)} for n in order]}
        lname = self.name.lower()
        with open(os.path.join(self.here, "%s_rig.json" % lname), "w") as fh:
            json.dump(rig, fh, indent=2)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.here, "%s.blend" % self.name))
        fbx = os.path.join(self.here, "%s.fbx" % self.name)
        if os.path.exists(fbx):
            os.remove(fbx)
        if self.ok:
            bpy.ops.object.select_all(action="DESELECT")
            for o in list(self.obj.values()) + [self.root]:
                o.select_set(True)
            bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH", "EMPTY"},
                                     mesh_smooth_type="FACE", add_leaf_bones=False, apply_scale_options="FBX_SCALE_ALL")
            self.log("EXPORTED %s.fbx" % self.name)
        else:
            self.log("NOT EXPORTED: a check failed")
        with open(os.path.join(self.here, "report.txt"), "w") as fh:
            fh.write("\n".join(self.report) + "\n")
