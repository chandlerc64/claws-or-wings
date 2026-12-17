"""Dump a creature .blend to Atlas's text JSON mesh format (read-only on the .blend).

Run: blender.exe -b <Animal>.blend --python-exit-code 1 -P export_mesh_json.py -- <out.json>
Format: {"name","parts":[{"name","parent","pivot":[x,y,z],"color":[r,g,b],"verts":[x,y,z,...],"tris":[i,j,k,...]}]}
  rest pose, rig space (+Y forward, +X animal's left, +Z up, studs), verts in world space, quads triangulated,
  colour sRGB 0-255. Extra (optional) per-part "triUVs":[u,v,...] = UV of each triangle corner (same order as tris, v up,
  Blender convention: Roblox wants 1-v) for the <Name>_Color.png colour map. Extra (optional) per-part "triColors":[r,g,b,...] = painted texture sampled at each tri's
  UV centroid, so an importer can split a part by colour if it wants; "color" is the area-weighted part average.
"""
import bpy, sys, json, math
import numpy as np

out = sys.argv[sys.argv.index("--") + 1]
for o in bpy.data.objects:
    if o.type == "MESH":
        o.rotation_euler = (0, 0, 0)  # rest pose
bpy.context.view_layer.update()

rig = next(o for o in bpy.data.objects if o.type == "EMPTY" and o.name.endswith("Rig"))
name = rig.name[:-3]


def tex_of(ob):
    for m in ob.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    return n.image
    return None


cache = {}
parts, total = [], 0
for ob in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
    pass
# keep rig order: parents before children (breadth-first from the rig)
order, queue = [], [c for c in rig.children]
while queue:
    c = queue.pop(0)
    if c.type == "MESH":
        order.append(c)
    queue += sorted(c.children, key=lambda x: x.name)

for ob in order:
    me = ob.data
    me.calc_loop_triangles()
    mw = ob.matrix_world
    verts = []
    for v in me.vertices:
        w = mw @ v.co
        verts += [round(w.x, 4), round(w.y, 4), round(w.z, 4)]
    tris = []
    for t in me.loop_triangles:
        tris += list(t.vertices)
    img = tex_of(ob)
    tri_cols, areas = [], []
    if img:
        if img.name not in cache:
            W, H = img.size
            cache[img.name] = (np.array(img.pixels[:], np.float32).reshape(H, W, 4), W, H)
        px, W, H = cache[img.name]
        uv = me.uv_layers.active.data
        for t in me.loop_triangles:
            u = sum(uv[l].uv.x for l in t.loops) / 3
            v = sum(uv[l].uv.y for l in t.loops) / 3
            c = px[min(H - 1, max(0, int(v * H))), min(W - 1, max(0, int(u * W))), :3]
            tri_cols.append(c)
            areas.append(t.area)
    else:
        m = me.materials[0]
        c = np.array(m.diffuse_color[:3]) ** (1 / 2.2)
        tri_cols = [c] * len(me.loop_triangles)
        areas = [t.area for t in me.loop_triangles]
    tc = np.array(tri_cols)
    a = np.array(areas)[:, None]
    avg = (tc * a).sum(0) / a.sum()
    to255 = lambda c: [int(round(min(1, max(0, x)) * 255)) for x in c]
    parent = ob.parent.name if ob.parent and ob.parent.type == "MESH" else None
    piv = mw.translation
    parts.append({"name": ob.name, "parent": parent, "pivot": [round(piv.x, 4), round(piv.y, 4), round(piv.z, 4)],
                  "color": to255(avg), "verts": verts, "tris": tris,
                  "triColors": [x for c in tc for x in to255(c)],
                  "triUVs": [round(c, 5) for t in me.loop_triangles for l in t.loops for c in me.uv_layers.active.data[l].uv]})
    total += len(me.loop_triangles)
    print("PART %-7s parent %-7s verts %4d tris %4d" % (ob.name, parent, len(me.vertices), len(me.loop_triangles)))

with open(out, "w") as fh:
    json.dump({"name": name, "units": "studs", "axes": "+Y forward, +X = animal's left, +Z up; rest pose; verts world space",
               "parts": parts}, fh, separators=(",", ":"))
print("TOTAL %s parts %d tris %d" % (name, len(parts), total))
