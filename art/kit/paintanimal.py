"""paintanimal.py - paint a rigged multi-part animal with Rook's lightkit painter (Fishlez / Captain Quad method).

The animal is N part objects (one per rig piece, origin = pivot). They share ONE colour map: the parts are joined in rest
pose into a temporary paint mesh (region + part face ids, sharp edges kept), seams are cut the lightkit way (sharp > 40 deg,
cap rings, one lengthwise cut per lathe band, rings where the profile bends > 18 deg), unwrapped + packed, painted by
lightkit.paint_map, and the UVs are copied back face-for-face onto the part objects. Every part then gets the one textured
material. Run after the build script, from the animal's paint_<animal>.py.
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Euler

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import importlib, lightkit; importlib.reload(lightkit)
L = lightkit


def add_regions(tones, edge_hl, edge_dk):
    """append animal regions (kind CUSTOM) to lightkit's palette; returns name -> region id"""
    ids = {}
    for name, t in tones.items():
        L.TONES = np.vstack([L.TONES, np.array([t], np.float64)])
        L.KIND = np.append(L.KIND, L.CUSTOM)
        L.EDGE_HL = np.append(L.EDGE_HL, edge_hl.get(name, 1.0))
        L.EDGE_DK = np.append(L.EDGE_DK, edge_dk.get(name, 1.0))
        ids[name] = len(L.TONES) - 1
    return ids


def join_parts(objs, region_of, name):
    """rest-pose world-space copy of every part in one bmesh; returns (bm, poly_counts, rings_per_part)"""
    bm = bmesh.new()
    REG = bm.faces.layers.int.new("region"); PART = bm.faces.layers.int.new("part")
    counts, shells = [], []
    for k, ob in enumerate(objs):
        me = ob.data; mw = ob.matrix_world
        base = len(bm.verts)
        vs = [bm.verts.new(mw @ v.co) for v in me.vertices]
        sharp_attr = me.attributes.get("sharp_edge")
        sharp = {tuple(sorted(me.edges[i].vertices)) for i, v in enumerate(sharp_attr.data) if v.value} if sharp_attr else set()
        nbrs = {}
        for e in me.edges:
            a, b = e.vertices
            nbrs.setdefault(base + a, []).append(base + b); nbrs.setdefault(base + b, []).append(base + a)
        for p in me.polygons:
            f = bm.faces.new([vs[i] for i in p.vertices]); f.smooth = p.use_smooth
            mat = me.materials[p.material_index].name if me.materials else ""
            f[REG] = region_of(ob.name, mat, mw @ p.center); f[PART] = k
        bm.edges.ensure_lookup_table()
        for a, b in sharp:
            e = bm.edges.get((vs[a], vs[b]))
            if e: e.smooth = False
        counts.append(len(me.polygons))
        # connected shells of this part
        seen, part_shells = set(), []
        for v0 in range(base, base + len(vs)):
            if v0 in seen: continue
            st, comp = [v0], []
            seen.add(v0)
            while st:
                v = st.pop(); comp.append(v)
                for w in nbrs.get(v, []):
                    if w not in seen: seen.add(w); st.append(w)
            part_shells.append(comp)
        shells.append(part_shells)
    bm.verts.index_update(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    return bm, counts, shells


def cut_seams(bm, shells, seam_dir):
    """lightkit seam rules on lathe rings; seam_dir(centre, axis) -> direction the lengthwise cut faces (hidden side)"""
    V = bm.verts
    def mark(a, b):
        e = bm.edges.get((V[a], V[b]))
        if e: e.seam = True
    n_cut = 0
    for part_shells in shells:
        for comp in part_shells:
            base = min(comp)
            nb = [w.index for w in (V[base].link_edges[i].other_vert(V[base]) for i in range(len(V[base].link_edges)))]
            n = max(nb) - base
            if n < 3 or len(comp) % n or set(comp) != set(range(base, base + len(comp))):
                continue
            rings = [list(range(base + k * n, base + (k + 1) * n)) for k in range(len(comp) // n)]
            cen = [sum((V[i].co for i in r), Vector()) / n for r in rings]
            rad = [sum((V[i].co - c).length for i in r) / n for r, c in zip(rings, cen)]
            axis = (cen[-1] - cen[0]).normalized() if (cen[-1] - cen[0]).length > 1e-6 else Vector((0, 1, 0))
            for r in (rings[0], rings[-1]):
                for i in range(n): mark(r[i], r[(i + 1) % n])
            for k in range(1, len(rings) - 1):                    # profile bend > 18 deg -> ring cut
                d0 = Vector(((cen[k] - cen[k - 1]).length, rad[k] - rad[k - 1]))
                d1 = Vector(((cen[k + 1] - cen[k]).length, rad[k + 1] - rad[k]))
                if d0.length > 1e-6 and d1.length > 1e-6 and math.degrees(d0.angle(d1)) > 18:
                    for i in range(n): mark(rings[k][i], rings[k][(i + 1) % n])
            ref = seam_dir(sum(cen, Vector()) / len(cen), axis)
            mid = len(rings) // 2
            istar = max(range(n), key=lambda i: (V[rings[mid][i]].co - cen[mid]).dot(ref))
            for k in range(len(rings) - 1): mark(rings[k][istar], rings[k + 1][istar])
            n_cut += 1
    for e in bm.edges:                                           # sharp > 40 deg is a seam too
        if len(e.link_faces) == 2 and not e.smooth and e.calc_face_angle(0) > math.radians(40): e.seam = True
    return n_cut


def paint_animal(blend, name, order, size, tones, edge_hl, edge_dk, region_of, grain_of, seam_dir, custom_factory,
                 paint_kw, renders, out_png=None):
    bpy.ops.wm.open_mainfile(filepath=blend)
    here = os.path.dirname(blend)
    objs = [bpy.data.objects[n] for n in order]
    for ob in objs: ob.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    R = add_regions(tones, edge_hl, edge_dk)
    bm, counts, shells = join_parts(objs, lambda o, m, c: R[region_of(o, m, c)], name)
    n_cut = cut_seams(bm, shells, seam_dir)
    me = bpy.data.meshes.new(name + "_Paint"); bm.to_mesh(me); bm.free()
    pob = bpy.data.objects.new(name + "_Paint", me); bpy.context.scene.collection.objects.link(pob)
    pob["grain"] = [[float(x) for x in grain_of(n, ob)] for n, ob in zip(order, objs)]
    L.unwrap(pob, margin=0.008, hid_scale=0.06)
    png = out_png or os.path.join(here, name + "_Color.png")
    img, st, ras, cov = L.paint_map(pob, size, png, custom=custom_factory(R, np.array(pob["grain"], np.float64)), **paint_kw)
    print("VALIDATE PAINT", st, "lathe shells cut", n_cut)
    assert not st["nan"], "NaN in the paint"
    assert st["lum_min_visible"] > 0.02, "a painted texel is near-black"
    assert st["clash"] == 0, "UV islands overlap"
    # density check (uniform texel density)
    uvl = me.uv_layers.active.data; dens = []
    for p in me.polygons:
        pts = [uvl[l].uv for l in range(p.loop_start, p.loop_start + p.loop_total)]
        a2 = abs(sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))) / 2
        dens.append(size * math.sqrt(a2 / max(p.area, 1e-12)))
    dens = np.array(dens)
    oob = sum(not (-1e-6 <= d.uv.x <= 1 + 1e-6 and -1e-6 <= d.uv.y <= 1 + 1e-6) for d in uvl)
    print("VALIDATE DENSITY px/stud median %.1f p10 %.1f p90 %.1f, oob %d" % (np.median(dens), np.percentile(dens, 10),
                                                                           np.percentile(dens, 90), oob))
    assert oob == 0, "UVs out of 0-1"
    # copy UVs back onto the parts, face for face (same polygon + loop order as the join)
    loop0 = 0
    for ob, c in zip(objs, counts):
        pm = ob.data
        while pm.uv_layers: pm.uv_layers.remove(pm.uv_layers[0])
        uv = pm.uv_layers.new(name="UVMap")
        n_loops = len(pm.loops)
        allv = np.zeros(len(uvl) * 2, np.float32); uvl.foreach_get("uv", allv)
        uv.data.foreach_set("uv", allv[loop0 * 2:(loop0 + n_loops) * 2])
        mw = ob.matrix_world
        for li in (0, n_loops // 2, n_loops - 1):                 # loop order really matches
            a = mw @ pm.vertices[pm.loops[li].vertex_index].co; b = me.vertices[me.loops[loop0 + li].vertex_index].co
            assert (a - b).length < 1e-4, ("loop order mismatch", ob.name)
        loop0 += n_loops
    assert loop0 == len(me.loops)
    # one textured material on every part
    mat = bpy.data.materials.new(name + "_Mat")
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.85
    nt.nodes.active = tex
    for ob in objs:
        old = list(ob.data.materials)
        ob.data.materials.clear(); ob.data.materials.append(mat)
        for p in ob.data.polygons: p.material_index = 0
        for m in old:
            if m and m.users == 0: bpy.data.materials.remove(m)
    bpy.data.objects.remove(pob, do_unlink=True); bpy.data.meshes.remove(me)
    renders(objs)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    root = objs[0].parent
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs + [root]: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(here, name + ".fbx"), use_selection=True, object_types={"MESH", "EMPTY"},
                             mesh_smooth_type="FACE", add_leaf_bones=False, apply_scale_options="FBX_SCALE_ALL",
                             path_mode="COPY", embed_textures=True)
    print("EXPORTED", name + ".fbx", "density median %.1f" % np.median(dens))
    return st, dens


def workbench_renders(objs, outdir, poses, shots, res=(1000, 700)):
    """shots: [(file, pose_name, cam_loc, target, lens)] in Workbench TEXTURE + FLAT, plain grey ground"""
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "TEXTURE"
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = res
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.color = (0.55, 0.60, 0.66)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); g = bpy.context.object
    gm = bpy.data.materials.new("PaintGround"); gm.diffuse_color = (0.42, 0.44, 0.40, 1); g.data.materials.append(gm)
    cd = bpy.data.cameras.new("PaintCam"); cam = bpy.data.objects.new("PaintCam", cd); sc.collection.objects.link(cam); sc.camera = cam
    by = {o.name: o for o in objs}
    for fname, pose, loc, tgt, lens in shots:
        for o in objs: o.rotation_euler = Euler([math.radians(a) for a in poses.get(pose, {}).get(o.name, (0, 0, 0))], "XYZ")
        bpy.context.view_layer.update()
        cd.lens = lens; cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(outdir, fname); bpy.ops.render.render(write_still=True)
    for o in objs: o.rotation_euler = (0, 0, 0)
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.objects.remove(g, do_unlink=True)
    bpy.context.view_layer.update()
