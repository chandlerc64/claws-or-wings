# trees.py - procedural pines for the Hollowmere slopes (custom, no downloaded models).
# A pine = scanned-bark trunk + whorls of crossed needle cards. The needles are drawn in the shader (diagonal
# needle rows off a central twig, alpha-cut inside a tapering frond outline), so the cards carry no texture file and
# the same material exports to Roblox as a baked alpha ColorMap later.
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix

import valley_core as V


def needle_material(nt_cls, fog_out):
    mat = bpy.data.materials.new("PineNeedles")
    nt = nt_cls(mat)
    uv = nt.node("ShaderNodeUVMap")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    vc = nt.math("ABSOLUTE", nt.math("SUBTRACT", v, 0.5))  # 0 at the twig, 0.5 at the card edge
    # frond outline: wide near the base of the branch, pointed at the tip, ragged
    env = nt.math("MULTIPLY", nt.math("SUBTRACT", 1.0, nt.math("POWER", u, 1.6)), 0.5)
    rag = nt.maprange(nt.noise(9.0, 3.0, uv.outputs[0]), 0.3, 0.7, -0.08, 0.06)
    inside = nt.math("LESS_THAN", vc, nt.math("ADD", env, rag))
    # needle rows: diagonal strokes running out from the twig toward the tip
    s = nt.math("ADD", nt.math("MULTIPLY", u, 46.0), nt.math("MULTIPLY", vc, 22.0))
    stripe = nt.math("ABSOLUTE", nt.math("SUBTRACT", nt.math("FRACT", s), 0.5))
    needles = nt.math("LESS_THAN", stripe, 0.23)
    twig = nt.math("LESS_THAN", vc, 0.035)
    alpha = nt.math("MULTIPLY", inside, nt.math("MAXIMUM", needles, twig), clamp=True)
    # colour: deep blue-green with per-card and per-needle variation, older needles browner near the twig
    var = nt.noise(0.05, 2.0)
    dark = (0.020, 0.042, 0.022)
    light = (0.060, 0.100, 0.045)
    col = nt.mix_rgb(var, dark, light)
    col = nt.mix_rgb(nt.maprange(vc, 0.12, 0.0, 0.0, 0.45), col, (0.06, 0.045, 0.025))
    col = nt.mix_rgb(twig, col, (0.07, 0.045, 0.03))
    bsdf = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    nt.link(col, bsdf.inputs["Subsurface Color"]) if "Subsurface Color" in bsdf.inputs else None
    tl = nt.node("ShaderNodeBsdfTranslucent")
    nt.link(col, tl.inputs["Color"])
    mx = nt.node("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.25
    nt.link(bsdf.outputs[0], mx.inputs[1])
    nt.link(tl.outputs[0], mx.inputs[2])
    tr = nt.node("ShaderNodeBsdfTransparent")
    cut = nt.node("ShaderNodeMixShader")
    nt.link(alpha, cut.inputs[0])
    nt.link(tr.outputs[0], cut.inputs[1])
    nt.link(mx.outputs[0], cut.inputs[2])
    fog_out(nt, cut.outputs[0])
    return mat


def bark_material(nt_cls, texset, fog_out):
    mat = bpy.data.materials.new("PineBark")
    nt = nt_cls(mat)
    col, rough, disp = texset(nt, "pine_bark", 3.0, box=True, tint=(0.7, 0.66, 0.66))
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.2
    nt.link(disp, bump.inputs["Height"])
    bsdf = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, bsdf.inputs["Base Color"])
    nt.link(rough, bsdf.inputs["Roughness"])
    nt.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    fog_out(nt, bsdf.outputs[0])
    return mat


def pine_mesh(seed, bark, needles):
    """One pine, base at the origin, +Z up, ~1 stud tall (scaled per instance)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    H = 1.0
    # trunk: tapered 10-sided tube with a slight lean
    sides, rings = 10, 8
    rb = 0.016
    lean = Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0))
    ring_verts = []
    for r in range(rings + 1):
        t = r / rings
        rad = rb * (1 - t) ** 0.9 + 0.0015
        c = lean * t * t + Vector((0, 0, t * H * 0.97))
        ring_verts.append([bm.verts.new(c + Vector((math.cos(a) * rad, math.sin(a) * rad, 0)))
                           for a in (2 * math.pi * i / sides for i in range(sides))])
    for r in range(rings):
        for i in range(sides):
            f = bm.faces.new((ring_verts[r][i], ring_verts[r][(i + 1) % sides], ring_verts[r + 1][(i + 1) % sides], ring_verts[r + 1][i]))
            f.material_index = 0
    # whorls of crossed needle cards
    whorls = rng.randint(22, 27)
    for k in range(whorls):
        t = 0.2 + 0.78 * (k / (whorls - 1)) + rng.uniform(-0.01, 0.01)
        z = t * H
        L = 0.03 + 0.25 * (1 - t) ** 0.85 * rng.uniform(0.85, 1.1)
        n_br = rng.randint(7, 9) if t < 0.92 else 5
        phase = rng.uniform(0, 6.28)
        for b in range(n_br):
            ang = phase + 2 * math.pi * b / n_br + rng.uniform(-0.25, 0.25)
            droop = math.radians(rng.uniform(-34, -4) * (1 - t) - 4 + t * 25 + rng.uniform(-8, 8))
            d = Vector((math.cos(ang) * math.cos(droop), math.sin(ang) * math.cos(droop), math.sin(droop)))
            side = Vector((-math.sin(ang), math.cos(ang), 0))
            up = d.cross(side).normalized()
            base = lean * t * t + Vector((0, 0, z + rng.uniform(-0.012, 0.012)))
            W = L * 0.85
            for card in range(3):  # three cards rolled 0 / 60 / 120 deg round the branch read as a full frond
                a = card * 1.047
                axis = side * math.cos(a) + up * math.sin(a)
                tip_drop = Vector((0, 0, -L * 0.18))
                p0 = base - axis * W * 0.5
                p1 = base + axis * W * 0.5
                p2 = base + d * L + tip_drop + axis * W * 0.5
                p3 = base + d * L + tip_drop - axis * W * 0.5
                vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
                f = bm.faces.new(vs)
                f.material_index = 1
                for lp, uvv in zip(f.loops, ((0, 0), (0, 1), (1, 1), (1, 0))):
                    lp[uvl].uv = uvv
    me = bpy.data.meshes.new(f"Pine_{seed}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bark)
    me.materials.append(needles)
    for p in me.polygons:
        p.use_smooth = p.material_index == 0
    return me


def scatter_pines(meshes, hero, far, max_count=3200, seed=11):
    rng = random.Random(seed)
    col = bpy.data.collections.new("Pines")
    bpy.context.scene.collection.children.link(col)
    fx0, fx1, fz0, fz1 = far
    hx0, hx1, hz0, hz1 = hero
    pts = []
    n = 0
    tries = 0
    # candidate batches in numpy for speed
    while n < max_count and tries < 40:
        tries += 1
        k = 6000
        x = np.where(np.arange(k) % 3 == 0, np.random.default_rng(seed + tries).uniform(fx0, fx1, k),
                     np.random.default_rng(seed + 99 + tries).uniform(hx0, hx1, k))
        z = np.where(np.arange(k) % 3 == 0, np.random.default_rng(seed + 7 + tries).uniform(fz0, fz1, k),
                     np.random.default_rng(seed + 55 + tries).uniform(hz0, hz1, k))
        h = V.height(x, z, detail=False)
        e = 3.0
        slope = np.hypot(V.height(x + e, z, False) - V.height(x - e, z, False),
                         V.height(x, z + e, False) - V.height(x, z - e, False)) / (2 * e)
        zr = V.river_z(x)
        w = V.river_w(x)
        ad = np.abs(z - zr)
        ld = V.lane_distance(x, z)
        dens = V._smooth(-0.15, 0.35, V.fbm(x, z, 120, 3, 10))  # clumps and clearings
        north = (z < zr) & (ad > w + 30)
        south_hill = (z > zr) & ((z - zr) > 330)
        town = (x > -260) & (x < 300) & (z > -60) & (z < 300)
        edge_town = (x > -330) & (x < 380) & (z > -110) & (z < 360)
        p = dens * (north * 1.0 + south_hill * 0.7) * (slope < 1.05) * (h < 420)
        p = p * (ld > 16) * (~town) * np.where(edge_town, 0.25, 1.0) * (ad > w + 12)
        keep = np.random.default_rng(seed + 333 + tries).random(k) < p * 0.9
        for xi, zi, hi in zip(x[keep], z[keep], h[keep]):
            if n >= max_count:
                break
            pts.append((float(xi), float(zi), float(hi)))
            n += 1
    for i, (x, z, h) in enumerate(pts):
        me = meshes[rng.randrange(len(meshes))]
        ob = bpy.data.objects.new(f"Pine_{i}", me)
        s = rng.uniform(38, 78)
        ob.location = (x, -z, h - 0.6)
        ob.rotation_euler = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0, 6.283))
        ob.scale = (s * rng.uniform(0.85, 1.15), s * rng.uniform(0.85, 1.15), s)
        col.objects.link(ob)
    return len(pts)
