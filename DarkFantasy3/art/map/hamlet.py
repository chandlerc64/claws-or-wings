# hamlet.py - the cliffside hamlet on the north promontory (Chandler's ref 1, session 4): round fieldstone towers
# capped with broad mushroom roofs (dark slate shingles speckled with glowing lichen), lit lancet windows, a stair
# path and a low parapet along the sheer south edge. Real scans for the stone; the caps are modelled shingle rings.
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix

import valley_core as V


def B(x, y, z):
    return Vector((x, -z, y))


def ground(x, z):
    return float(V.height(np.array([float(x)]), np.array([float(z)]))[0])


def cap_material(NT, fog_out):
    """Mushroom cap: overlapping slate shingles (brick rows bent round the cap), dusty violet-grey with glowing
    pink/amber lichen dots (ref 1's speckled caps), rougher and mossier near the rim."""
    mat = bpy.data.materials.new("HamletCap")
    nt = NT(mat)
    uv = nt.node("ShaderNodeUVMap")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]  # u round the cap (0..1), v rim->tip (0..1)
    # shingles: rows along v, staggered tiles along u
    rows = 26.0
    rv = nt.math("MULTIPLY", v, rows)
    row = nt.math("FLOOR", rv)
    fv = nt.math("FRACT", rv)
    tiles = nt.math("MULTIPLY", nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", v, 0.7)), 90.0)
    ru = nt.math("ADD", nt.math("MULTIPLY", u, tiles), nt.math("MULTIPLY", nt.math("MODULO", row, 2.0), 0.5))
    fu = nt.math("FRACT", ru)
    edge_u = nt.maprange(nt.math("ABSOLUTE", nt.math("SUBTRACT", fu, 0.5)), 0.42, 0.5)
    height = nt.math("SUBTRACT", nt.math("SUBTRACT", 1.0, fv), nt.math("MULTIPLY", edge_u, 0.6))
    # per-tile tone
    tid = nt.math("ADD", nt.math("FLOOR", ru), nt.math("MULTIPLY", row, 57.0))
    wn = nt.node("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "1D"
    nt.link(tid, wn.inputs["W"])
    tone = wn.outputs["Value"]
    base = nt.mix_rgb(tone, (0.018, 0.019, 0.024), (0.050, 0.052, 0.060))  # session 5: weathered grey slate
    base = nt.mix_rgb(nt.maprange(fv, 0.75, 1.0, 0.0, 0.9), base, (0.004, 0.003, 0.006))  # dark gap under each course
    # moss / lichen towards the rim
    moss = nt.math("MULTIPLY", nt.maprange(v, 0.35, 0.0), nt.maprange(nt.noise(6.0, 5.0, uv.outputs[0]), 0.45, 0.7))
    base = nt.mix_rgb(moss, base, (0.03, 0.08, 0.06))
    # glowing lichen dots
    vo = nt.node("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 34.0
    vsc = nt.node("ShaderNodeMapping")  # the cap is ~3.3x longer round than rim-to-tip: keep the dots round
    vsc.inputs["Scale"].default_value = (3.3, 1.0, 1.0)
    nt.link(uv.outputs[0], vsc.inputs["Vector"])
    nt.link(vsc.outputs[0], vo.inputs["Vector"])
    vsep = nt.node("ShaderNodeSeparateColor")
    nt.link(vo.outputs["Color"], vsep.inputs[0])
    dot = nt.math("MULTIPLY", nt.maprange(vo.outputs["Distance"], 0.16, 0.07), nt.math("GREATER_THAN", vsep.outputs[0], 0.62))
    dot = nt.math("MULTIPLY", dot, nt.maprange(v, 0.04, 0.12))  # none on the rolled-under rim
    dcol = nt.mix_rgb(vsep.outputs[1], (1.0, 0.30, 0.75), (1.0, 0.55, 0.25))
    em = nt.node("ShaderNodeEmission")
    nt.link(dcol, em.inputs["Color"])
    # session 5: no glowing dots by default (they read as candy / Halloween)
    nt.link(nt.math("MULTIPLY", dot, float(os.environ.get("DF3_CAPGLOW", "0"))), em.inputs["Strength"])
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.35
    nt.link(height, bump.inputs["Height"])
    b = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(base, b.inputs["Base Color"])
    nt.link(nt.maprange(tone, 0, 1, 0.45, 0.8), b.inputs["Roughness"])
    nt.link(bump.outputs["Normal"], b.inputs["Normal"])
    add = nt.node("ShaderNodeAddShader")
    nt.link(b.outputs[0], add.inputs[0])
    nt.link(em.outputs[0], add.inputs[1])
    fog_out(nt, add.outputs[0])
    return mat


def lathe(bm, profile, seg, c, uvl, mat_index):
    """Revolve (radius, z, v) profile round Z at c; u runs round, v from the profile."""
    rings = []
    for (r, z, _) in profile:
        rings.append([bm.verts.new((c[0] + math.cos(2 * math.pi * i / seg) * r, c[1] + math.sin(2 * math.pi * i / seg) * r, c[2] + z))
                      for i in range(seg)])
    for k in range(len(profile) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
            f.material_index = mat_index
            f.smooth = True
            for lp, (uu, vv) in zip(f.loops, ((i / seg, profile[k][2]), ((i + 1) / seg, profile[k][2]),
                                               ((i + 1) / seg, profile[k + 1][2]), (i / seg, profile[k + 1][2]))):
                lp[uvl].uv = (uu, vv)
    return rings


WIN_W = 1.4    # window width along the tower wall (studs)
WIN_GAP = 2.0  # minimum clear wall between two windows in a row (studs)


def spaced_angles(rng, n, radius, width, gap):
    """n window angles around a drum of this radius, never closer than (width + gap) of arc.
    Evenly spaced from a random start, each jittered only inside its own slot, so no two can overlap
    (the old independent uniform draws put 4 pairs on top of each other with seed 404)."""
    slot = 2 * math.pi / n
    min_a = (width + gap) / radius
    if min_a > slot:  # drum too small for n windows at this spacing: fall back to exact even spacing
        min_a = slot
    jit = (slot - min_a) / 2
    base = rng.uniform(0, 2 * math.pi)
    return [base + k * slot + rng.uniform(-jit, jit) for k in range(n)]


def build_hamlet(NT, texset, fog_out):
    stone = bpy.data.materials.get("CastleStone")
    if stone is None:
        stone = bpy.data.materials.new("HamletStone")
        nt = NT(stone)
        col, rough, disp = texset(nt, "rock_face_03", 6.0, box=True, tint=(0.5, 0.5, 0.58))
        bump = nt.node("ShaderNodeBump")
        nt.link(disp, bump.inputs["Height"])
        b = nt.node("ShaderNodeBsdfPrincipled")
        nt.link(col, b.inputs["Base Color"])
        nt.link(rough, b.inputs["Roughness"])
        nt.link(bump.outputs["Normal"], b.inputs["Normal"])
        fog_out(nt, b.outputs[0])
    cap = cap_material(NT, fog_out)
    win = bpy.data.materials.new("HamletWindow")
    nt = NT(win)
    em = nt.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.60, 0.28, 1)
    em.inputs["Strength"].default_value = float(os.environ.get("DF3_HAMLETWIN", "5"))
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    wood = bpy.data.materials.new("HamletWood")
    nt = NT(wood)
    b = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(nt.mix_rgb(nt.noise(3.0, 6.0), (0.025, 0.016, 0.012), (0.06, 0.04, 0.03)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    fog_out(nt, b.outputs[0])

    rng = random.Random(404)
    hx, hz, top, rad = V.HAMLET
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    lights = []
    # towers along the south (cliff) edge and one back, tallest at the point (ref 1: a cluster of 4-6)
    spots = [(-48, 30, 7.5, 34), (-20, 36, 9.5, 46), (10, 34, 6.5, 30), (36, 24, 11.0, 58), (58, 4, 6.0, 26), (12, 2, 8.0, 38)]
    for (dx, dz, r, h) in spots:
        x, z = hx + dx, hz + dz * (1 / 1.35) + 6
        g = min(ground(x + a, z + b2) for a in (-r, 0, r) for b2 in (-r, 0, r))
        c = B(x, g - 6, z)
        lean = rng.uniform(-0.02, 0.02)
        # stone drum: slight batter, a plinth course, a corbel ring under the cap
        prof = [(r * 1.18, 0.0, 0.0), (r * 1.15, 7.0, 0.05), (r * 1.02, 8.0, 0.08), (r * 0.98, h * 0.55, 0.55),
                (r * 0.95, h, 0.95), (r * 1.08, h + 1.2, 0.97), (r * 1.08, h + 2.6, 1.0)]
        lathe(bm, prof, 28, c, uvl, 0)
        # mushroom cap: broad overhang, a soft dome then a pointed bell (ref 1)
        # session 5: a bell-cast conical slate roof (flared eaves, steep tip) - the broad mushroom caps read as toys
        cr = r * rng.uniform(1.22, 1.32)
        ch = r * rng.uniform(1.9, 2.3)
        base_z = h + 2.6
        cp = []
        n = 14
        for k in range(n + 1):
            t = k / n
            # rim rolls under, dome swells, tip draws to a point
            rr = cr * (1 - t)
            zz = ch * t ** 1.25
            cp.append((max(rr, 0.05), base_z + zz, t))
        cp.insert(0, (r * 1.02, base_z - 0.6, 0.0))
        cp.insert(1, (cr * 0.99, base_z - 0.8, 0.0))
        lathe(bm, cp, 40, c, uvl, 1)
        # windows: lancets, warm, a few dark
        rows = max(2, int(h / 13))
        for rr_ in range(rows):
            zz = 12 + (h - 18) * rr_ / max(1, rows - 1)
            for k, a in enumerate(spaced_angles(rng, 3, r * 0.99, WIN_W, WIN_GAP)):
                p = c + Vector((math.cos(a) * r * 0.99, math.sin(a) * r * 0.99, zz))
                res = bmesh.ops.create_cube(bm, size=1.0)
                M = Matrix.Translation(p) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Diagonal((WIN_W, 0.9, 3.4, 1))
                bmesh.ops.transform(bm, matrix=M, verts=res["verts"])
                lit = rng.random() < 0.35
                for f in {f for v in res["verts"] for f in v.link_faces}:
                    f.material_index = 2 if lit else 3
                if lit and k == 0:
                    lights.append(p + Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, -0.8)))
        # door + a little wooden balcony on the big ones
        if r > 8:
            a = rng.uniform(0, 2 * math.pi)
            res = bmesh.ops.create_cube(bm, size=1.0)
            M = Matrix.Translation(c + Vector((math.cos(a) * r * 1.4, math.sin(a) * r * 1.4, h * 0.6))) @ \
                Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((r * 0.9, 6.0, 0.5, 1))
            bmesh.ops.transform(bm, matrix=M, verts=res["verts"])
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = 3
    # parapet along the cliff edge: a low rubble wall on the south rim
    for k in range(40):
        a = math.pi * 0.05 + math.pi * 0.9 * k / 39
        x = hx + math.cos(a) * (rad - 7)
        z = hz + math.sin(a) * (rad - 7) / 1.35
        g = ground(x, z)
        res = bmesh.ops.create_cube(bm, size=1.0)
        M = Matrix.Translation(B(x, g + 1.2, z)) @ Matrix.Rotation(-a + rng.uniform(-0.1, 0.1), 4, "Z") @ \
            Matrix.Diagonal((2.0, 4.2 + rng.uniform(0, 1.2), 3.0 + rng.uniform(-0.6, 0.8), 1))
        bmesh.ops.transform(bm, matrix=M, verts=res["verts"])
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
    me = bpy.data.meshes.new("Hamlet")
    bm.to_mesh(me)
    bm.free()
    for m in (stone, cap, win, wood):
        me.materials.append(m)
    ob = bpy.data.objects.new("Hamlet", me)
    bpy.context.scene.collection.objects.link(ob)
    for i, p in enumerate(lights):
        lt = bpy.data.lights.new(f"HamletWin_{i}", "POINT")
        lt.energy = float(os.environ.get("DF3_HAMLETLIGHT", "150"))
        lt.color = (1.0, 0.52, 0.2)
        lt.shadow_soft_size = 0.6
        lo = bpy.data.objects.new(f"HamletWin_{i}", lt)
        lo.location = p
        bpy.context.scene.collection.objects.link(lo)
    return ob
