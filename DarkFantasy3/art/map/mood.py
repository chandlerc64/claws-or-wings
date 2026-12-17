# mood.py - the dark-fantasy layer on top of the photoreal valley (Chandler 2026-12-17: "I like the photo realism
# but still want to retain that dark fantasy vibe from our original references").
# Everything here stays physically plausible (real scans, real moon map, real light falloff) - the fantasy comes from
# palette, light and silhouette, the way the references do it:
#   - violet->indigo night sky with nebula wisps, dense stars and a horizon glow (refs 2, 3, 6)
#   - a big moon (NASA LRO colour map) that frames each shot, with a cool halo (refs 3, 4)
#   - teal moonlight on mossy stone, warm 2700K lantern pools on the lanes (refs 3, 5)
#   - blue-glowing water and falls mist, low valley mist (ref 4)
#   - violet-canopied twisted trees (ref 6), floating wisps (magic accent #B04CFF)
#   - Ravencrest: a gothic castle with spires and lit windows on the crag (brief + ref 3)
#   - post: bloom, violet shadow lift, vignette (done in numpy on the linear EXR, then AgX)
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix

import valley_core as V

MOON_TEX = os.environ.get("DF3_MOONTEX", "C:/Users/Chandler/df3_dl/moon/moon_color.jpg")
FAR_D = 14000.0


def B(x, y, z):
    return Vector((x, -z, y))


def ground(x, z):
    return float(V.height(np.array([float(x)]), np.array([float(z)]))[0])


# ------------------------------------------------------------------ sky
def build_sky(NT, hdri_path):
    w = bpy.data.worlds.new("VioletNight")
    bpy.context.scene.world = w
    nt = NT(w)
    out = nt.node("ShaderNodeOutputWorld")
    tc = nt.node("ShaderNodeTexCoord")
    d = tc.outputs["Generated"]  # world: the normalised view direction
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(d, sep.inputs[0])
    e = sep.outputs[2]
    # base gradient: magenta-violet horizon glow -> violet -> indigo -> near-black zenith (#3B1A6B -> #120A2E)
    ramp = nt.node("ShaderNodeValToRGB")
    nt.link(nt.maprange(e, -0.04, 0.95), ramp.inputs[0])
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0
    # session 5 (de-Halloween): cold slate-indigo night, violet only as a faint undertone - no magenta horizon
    cr.elements[0].color = (0.070, 0.078, 0.150, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.0020, 0.0024, 0.010, 1)
    for pos, col in ((0.05, (0.046, 0.050, 0.118, 1)), (0.16, (0.020, 0.023, 0.068, 1)), (0.45, (0.007, 0.008, 0.030, 1))):
        el = cr.elements.new(pos)
        el.color = col
    base = ramp.outputs[0]
    # nebula: two noise fields - a wispy density and a hue field (violet / magenta / blue)
    n1 = nt.node("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.7
    n1.inputs["Detail"].default_value = 12.0
    n1.inputs["Roughness"].default_value = 0.62
    n1.inputs["Distortion"].default_value = 0.55
    nt.link(d, n1.inputs["Vector"])
    n2 = nt.node("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 0.9
    n2.inputs["Detail"].default_value = 3.0
    nt.link(d, n2.inputs["Vector"])
    dens = nt.math("POWER", nt.maprange(n1.outputs["Fac"], 0.48, 0.78), 2.2)
    band = nt.maprange(e, 0.02, 0.35)  # wisps sit above the ridgelines, fade at the horizon
    dens = nt.math("MULTIPLY", dens, band)
    hue = nt.maprange(n2.outputs["Fac"], 0.35, 0.65)
    nebc = nt.mix_rgb(hue, (0.12, 0.13, 0.34), (0.20, 0.14, 0.32))
    nebc = nt.mix_rgb(nt.maprange(n1.outputs["Fac"], 0.7, 0.9), nebc, (0.12, 0.16, 0.30))
    neb = nt.mix_rgb(nt.math("MULTIPLY", dens, float(os.environ.get("DF3_NEB", "0.8"))), (0, 0, 0), nebc)
    # dark dust lanes cut the nebula so it reads as gas, not fog
    n3 = nt.node("ShaderNodeTexNoise")
    n3.inputs["Scale"].default_value = 4.5
    n3.inputs["Detail"].default_value = 8.0
    nt.link(d, n3.inputs["Vector"])
    dust = nt.maprange(n3.outputs["Fac"], 0.42, 0.62, 0.25, 1.0)
    neb = nt.mix_rgb(1.0, neb, dust, "MULTIPLY")

    # stars: two voronoi layers on the direction, sparse bright + dense faint, colour-varied
    def stars(scale, keep, gain):
        vo = nt.node("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = scale
        vo.inputs["Randomness"].default_value = 1.0
        nt.link(d, vo.inputs["Vector"])
        sc = nt.node("ShaderNodeSeparateColor")
        nt.link(vo.outputs["Color"], sc.inputs[0])
        core = nt.math("POWER", nt.maprange(vo.outputs["Distance"], 0.11, 0.0), 3.0)
        on = nt.math("GREATER_THAN", sc.outputs[1], keep)
        mag = nt.math("POWER", sc.outputs[0], 5.0)
        s = nt.math("MULTIPLY", nt.math("MULTIPLY", core, on), nt.math("MULTIPLY", mag, gain))
        tint = nt.mix_rgb(sc.outputs[2], (0.75, 0.82, 1.0), (1.0, 0.86, 0.70))
        return nt.mix_rgb(s, (0, 0, 0), tint), s

    st1, _ = stars(150.0, 0.66, 55.0)
    st2, _ = stars(480.0, 0.40, 9.0)
    st3, _ = stars(1100.0, 0.45, 2.5)  # the dense dust of faint stars in refs 1 and 4
    starfade = nt.maprange(e, 0.0, 0.12)
    st = nt.mix_rgb(1.0, st1, st2, "ADD")
    st = nt.mix_rgb(1.0, st, st3, "ADD")
    st = nt.mix_rgb(starfade, (0, 0, 0), st)
    # the real milky way from the Poly Haven night HDRI, tinted violet, faint
    env = nt.node("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri_path, check_existing=True)
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, math.radians(18), math.radians(200))
    nt.link(d, mp.inputs["Vector"])
    nt.link(mp.outputs[0], env.inputs["Vector"])
    mw = nt.mix_rgb(1.0, env.outputs["Color"], (0.70, 0.74, 1.0), "MULTIPLY")
    mw = nt.mix_rgb(nt.math("MULTIPLY", starfade, float(os.environ.get("DF3_MW", "0.10"))), (0, 0, 0), mw)
    # moon halo in the sky itself (direction set per shot)
    md = nt.node("ShaderNodeCombineXYZ")
    md.name = "MoonDir"
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.link(d, dot.inputs[0])
    nt.link(md.outputs[0], dot.inputs[1])
    c = nt.math("MAXIMUM", dot.outputs["Value"], 0.0)
    halo = nt.math("ADD", nt.math("MULTIPLY", nt.math("POWER", c, 1500.0), 0.35),
                   nt.math("MULTIPLY", nt.math("POWER", c, 120.0), 0.05))
    halo_c = nt.mix_rgb(halo, (0, 0, 0), (0.55, 0.62, 0.85))
    sky = nt.mix_rgb(1.0, base, neb, "ADD")
    sky = nt.mix_rgb(1.0, sky, st, "ADD")
    sky = nt.mix_rgb(1.0, sky, mw, "ADD")
    sky = nt.mix_rgb(1.0, sky, halo_c, "ADD")
    # per-shot controls (set in aim_moon): Blood 0..1 = the ref-2 blood moon, CloudAmt 0..1 = torn cloud banks
    blood = nt.node("ShaderNodeValue")
    blood.name = "Blood"
    blood.outputs[0].default_value = 0.0
    camt = nt.node("ShaderNodeValue")
    camt.name = "CloudAmt"
    camt.outputs[0].default_value = 0.0
    sky = nt.mix_rgb(nt.math("MULTIPLY", blood.outputs[0], 0.55), sky,
                     nt.mix_rgb(1.0, sky, (1.25, 0.32, 0.30), "MULTIPLY"))  # blood: the whole sky slides crimson
    cn = nt.node("ShaderNodeTexNoise")
    cn.inputs["Scale"].default_value = 2.2
    cn.inputs["Detail"].default_value = 10.0
    cn.inputs["Roughness"].default_value = 0.6
    cn.inputs["Distortion"].default_value = 0.35
    cmp = nt.node("ShaderNodeMapping")
    cmp.inputs["Scale"].default_value = (1.0, 1.0, 3.2)  # flattened: long horizontal banks
    nt.link(d, cmp.inputs["Vector"])
    nt.link(cmp.outputs[0], cn.inputs["Vector"])
    cd_ = nt.math("MULTIPLY", nt.maprange(cn.outputs["Fac"], 0.5, 0.72), nt.math("MULTIPLY", nt.maprange(e, 0.0, 0.08), nt.maprange(e, 0.6, 0.25)))
    cd_ = nt.math("MULTIPLY", cd_, camt.outputs[0])
    lit = nt.math("ADD", nt.math("MULTIPLY", nt.math("POWER", c, 18.0), 2.2), nt.math("MULTIPLY", nt.math("POWER", c, 3.0), 0.35))
    edge = nt.maprange(cn.outputs["Fac"], 0.5, 0.62, 1.0, 0.25)  # thin cloud edges catch the most light
    cl = nt.math("MULTIPLY", lit, edge)
    ccol = nt.mix_rgb(blood.outputs[0], (0.26, 0.28, 0.36), (0.42, 0.07, 0.05))
    cloud = nt.mix_rgb(nt.math("MINIMUM", cl, 3.0), (0.006, 0.006, 0.011), ccol)
    cloud = nt.mix_rgb(nt.maprange(cl, 1.0, 4.0), cloud, nt.mix_rgb(1.0, ccol, (2.5, 2.5, 2.5), "MULTIPLY"))
    sky = nt.mix_rgb(cd_, sky, cloud)
    # what the camera / reflections see vs. what lights the scene (a smooth violet-teal dome, no star noise)
    lp = nt.node("ShaderNodeLightPath")
    seen = nt.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    amb = nt.mix_rgb(nt.maprange(e, -0.2, 0.8), (0.026, 0.027, 0.044), (0.020, 0.028, 0.060))
    ambs = float(os.environ.get("DF3_AMB", "1.0"))
    amb = nt.mix_rgb(1.0, amb, (ambs, ambs, ambs), "MULTIPLY")
    col = nt.mix_rgb(seen, amb, sky)
    bg = nt.node("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(os.environ.get("DF3_SKY", "1.0"))
    nt.link(col, bg.inputs["Color"])
    nt.link(bg.outputs[0], out.inputs["Surface"])
    return w


def moon_objects(NT):
    me = bpy.data.meshes.new("MoonDisc")
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.0, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mm = bpy.data.materials.new("MoonSurface")
    nt = NT(mm)
    uv = nt.node("ShaderNodeUVMap")
    tex = nt.node("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(MOON_TEX, check_existing=True)
    nt.link(uv.outputs[0], tex.inputs["Vector"])
    # moon #9EC2FF: the real albedo map, pushed cool, a touch of limb darkening
    gam = nt.node("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = 1.25  # the LRO map is flat-lit: deepen the maria
    nt.link(tex.outputs["Color"], gam.inputs["Color"])
    col = nt.mix_rgb(1.0, gam.outputs[0], (0.82, 0.88, 1.0), "MULTIPLY")
    mb = nt.node("ShaderNodeValue")
    mb.name = "MoonBlood"
    mb.outputs[0].default_value = 0.0
    col = nt.mix_rgb(mb.outputs[0], col, nt.mix_rgb(1.0, gam.outputs[0], (0.42, 0.05, 0.035), "MULTIPLY"))
    lw = nt.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    limb = nt.maprange(lw.outputs["Facing"], 0.0, 1.0, 1.0, 0.55)
    em = nt.node("ShaderNodeEmission")
    nt.link(col, em.inputs["Color"])
    nt.link(nt.math("MULTIPLY", limb, float(os.environ.get("DF3_MOONGLOW", "2.0"))), em.inputs["Strength"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    me.materials.append(mm)
    mo = bpy.data.objects.new("MoonDisc", me)
    mo.visible_shadow = False
    mo.visible_diffuse = False
    bpy.context.scene.collection.objects.link(mo)
    # key light (moonlight) + a weak cool fill from the opposite side so shadow sides are never black
    key = bpy.data.lights.new("MoonKey", "SUN")
    key.energy = float(os.environ.get("DF3_MOON", "1.1"))
    key.color = (0.56, 0.66, 1.0)
    key.angle = math.radians(0.6)
    ko = bpy.data.objects.new("MoonKey", key)
    bpy.context.scene.collection.objects.link(ko)
    fill = bpy.data.lights.new("MoonFill", "SUN")
    fill.energy = float(os.environ.get("DF3_FILL", "0.3"))
    fill.color = (0.42, 0.46, 0.75)
    fill.angle = math.radians(25)
    fill.use_shadow = False
    fo = bpy.data.objects.new("MoonFill", fill)
    bpy.context.scene.collection.objects.link(fo)
    return mo, ko, fo


def aim_moon(sc, cam, spec):
    """spec = (sx, sy, size_deg, key_yaw_deg): moon at screen (sx, sy) in -1..1, key light yawed off it."""
    sx, sy, size, kyaw = spec[:4]
    blood = spec[4] if len(spec) > 4 else 0.0
    sc.world.node_tree.nodes["Blood"].outputs[0].default_value = blood
    sc.world.node_tree.nodes["CloudAmt"].outputs[0].default_value = max(blood, float(os.environ.get("DF3_CLOUDS", "0.75")))
    bpy.data.materials["MoonSurface"].node_tree.nodes["MoonBlood"].outputs[0].default_value = blood
    bpy.data.objects["MoonKey"].data.color = (0.60, 0.68, 0.95) if blood < 0.5 else (0.70, 0.50, 0.52)
    cd = cam.data
    mw = cam.matrix_world
    fwd = (mw.to_quaternion() @ Vector((0, 0, -1))).normalized()
    right = (mw.to_quaternion() @ Vector((1, 0, 0))).normalized()
    up = (mw.to_quaternion() @ Vector((0, 1, 0))).normalized()
    aspect = sc.render.resolution_y / sc.render.resolution_x
    th = math.tan(cd.angle_x / 2) if cd.sensor_fit != "VERTICAL" else math.tan(cd.angle / 2)
    tv = th * aspect
    d = (fwd + right * sx * th + up * sy * tv).normalized()
    mo = bpy.data.objects["MoonDisc"]
    mo.location = cam.location + d * FAR_D
    r = FAR_D * math.tan(math.radians(size) / 2)
    mo.scale = (r, r, r)
    # face the near side (LRO map centre, u=0.5) toward the camera
    mo.rotation_euler = (0, 0, math.atan2(-d.y, -d.x) + math.pi)
    md = sc.world.node_tree.nodes["MoonDir"]
    md.inputs[0].default_value, md.inputs[1].default_value, md.inputs[2].default_value = d.x, d.y, d.z
    # key light: from the moon's azimuth yawed by kyaw, elevation at least 24 deg
    az = math.atan2(d.y, d.x) + math.radians(kyaw)
    el = max(math.asin(max(-1, min(1, d.z))), math.radians(24))
    ld = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    ko = bpy.data.objects["MoonKey"]
    ko.rotation_euler = ld.to_track_quat("Z", "Y").to_euler()
    fo = bpy.data.objects["MoonFill"]
    fo.rotation_euler = Vector((-ld.x, -ld.y, 0.6)).normalized().to_track_quat("Z", "Y").to_euler()


# ------------------------------------------------------------------ mist + wisps
def build_mist(NT, hero):
    x0, x1, z0, z1 = hero
    sc = bpy.context.scene
    sc.cycles.volume_step_rate = 3.0
    sc.cycles.volume_preview_step_rate = 3.0
    sc.cycles.volume_max_steps = 256
    sc.cycles.volume_bounces = 0

    def box(name, cx, cy, cz, sx, sy, sz, dens, falloff, noise_scale, col):
        bpy.ops.mesh.primitive_cube_add(size=2.0)
        ob = bpy.context.active_object
        ob.name = name
        ob.location = B(cx, cy, cz)
        ob.scale = (sx / 2, sz / 2, sy / 2)
        m = bpy.data.materials.new(name)
        nt = NT(m)
        tc = nt.node("ShaderNodeTexCoord")
        sep = nt.node("ShaderNodeSeparateXYZ")
        nt.link(tc.outputs["Generated"], sep.inputs[0])
        hz = nt.math("POWER", nt.math("SUBTRACT", 1.0, sep.outputs[2]), falloff)
        # soften the box walls
        edge = nt.math("MINIMUM", nt.math("MINIMUM", nt.maprange(sep.outputs[0], 0.0, 0.08), nt.maprange(sep.outputs[0], 1.0, 0.92)),
                       nt.math("MINIMUM", nt.maprange(sep.outputs[1], 0.0, 0.08), nt.maprange(sep.outputs[1], 1.0, 0.92)))
        nz = nt.node("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 4.0
        nt.link(tc.outputs["Object"], nz.inputs["Vector"])
        n = nt.maprange(nz.outputs["Fac"], 0.35, 0.7, 0.15, 1.4)
        dd = nt.math("MULTIPLY", nt.math("MULTIPLY", nt.math("MULTIPLY", hz, edge), n), dens)
        pv = nt.node("ShaderNodeVolumePrincipled")
        pv.inputs["Color"].default_value = (*col, 1)
        pv.inputs["Anisotropy"].default_value = 0.45
        nt.link(dd, pv.inputs["Density"])
        o = nt.node("ShaderNodeOutputMaterial")
        nt.link(pv.outputs[0], o.inputs["Volume"])
        ob.data.materials.append(m)
        ob.visible_shadow = False
        return ob

    md = float(os.environ.get("DF3_MIST", "1.0"))
    box("ValleyMist", (x0 + x1) / 2, 30, (z0 + z1) / 2, x1 - x0, 70, z1 - z0, 0.007 * md, 4.0, 3.0, (0.72, 0.76, 0.88))
    lip = V.falls_lip_x()
    zr = float(V.river_z(np.array(lip)))
    box("FallsMist", lip + 30, 25, zr, 110, 55, 120, 0.05 * md, 2.5, 6.0, (0.80, 0.86, 1.0))
    # session 4: violet mist pooled round Ravencrest's crag (ref 2) and banks lying in the far valleys (refs 3, 4)
    cg = float(V.height(np.array([950.0]), np.array([-1050.0]))[0])
    box("CragMist", 950, cg - 150, -1050, 760, 170, 620, 0.010 * md, 2.2, 1.2, (0.66, 0.68, 0.82))
    box("FarMistN", 0, 260, -900, 2600, 200, 500, 0.0045 * md, 2.5, 0.9, (0.64, 0.68, 0.82))


def build_wisps(NT, hero, cams=(), n=110, seed=5):
    rng = random.Random(seed)
    m = bpy.data.materials.new("Wisp")
    nt = NT(m)
    ob_info = nt.node("ShaderNodeObjectInfo")
    col = nt.mix_rgb(ob_info.outputs["Random"], (0.45, 0.80, 1.0), (0.60, 0.70, 1.0))
    em = nt.node("ShaderNodeEmission")
    nt.link(col, em.inputs["Color"])
    em.inputs["Strength"].default_value = float(os.environ.get("DF3_WISP", "22"))
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    me = bpy.data.meshes.new("Wisp")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    colx = bpy.data.collections.new("Wisps")
    bpy.context.scene.collection.children.link(colx)
    x0, x1, z0, z1 = hero
    placed = 0
    tries = 0
    while placed < n and tries < n * 40:
        tries += 1
        x = rng.uniform(x0, x1)
        zr = float(V.river_z(np.array(x)))
        w = float(V.river_w(np.array(x)))
        z = zr + rng.choice((-1, 1)) * rng.uniform(w * 0.3, w + 70)
        if not (z0 < z < z1):
            continue
        if any((x - c[0]) ** 2 + (z - c[2]) ** 2 < 45 ** 2 for c in cams):
            continue
        h = max(ground(x, z), float(V.water_top(np.array(x))))
        ob = bpy.data.objects.new("Wisp", me)
        ob.location = B(x, h + rng.uniform(0.8, 9.0), z)
        s = rng.uniform(0.035, 0.09)
        ob.scale = (s, s, s)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        colx.objects.link(ob)
        placed += 1
    return placed


# ------------------------------------------------------------------ lanterns
def build_lanterns(NT, hero, spacing=36.0):
    iron = bpy.data.materials.new("LanternIron")
    nt = NT(iron)
    b = nt.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.025, 0.022, 0.02, 1)
    b.inputs["Metallic"].default_value = 0.85
    nt.link(nt.maprange(nt.noise(1.5, 5.0), 0.3, 0.7, 0.35, 0.75), b.inputs["Roughness"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(b.outputs[0], o.inputs["Surface"])
    glass = bpy.data.materials.new("LanternFlame")
    nt = NT(glass)
    em = nt.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.62, 0.30, 1)  # candle 2400K
    em.inputs["Strength"].default_value = float(os.environ.get("DF3_FLAME", "6"))
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    # one lantern-post mesh: post, base, arm, hanging cage with a glowing core
    bm = bmesh.new()

    def cube(c, s, mi):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
        for f in {f for v in r["verts"] for f in v.link_faces}:
            f.material_index = mi

    def cyl(c, rad, h, mi, seg=10):
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=rad, radius2=rad, depth=h)
        for v in r["verts"]:
            v.co += Vector(c)
        for f in {f for v in r["verts"] for f in v.link_faces}:
            f.material_index = mi

    cyl((0, 0, 0.4), 0.55, 0.8, 0)
    cyl((0, 0, 5.0), 0.22, 9.6, 0)
    cube((0.9, 0, 9.4), (2.0, 0.18, 0.18), 0)
    cube((1.7, 0, 8.9), (0.06, 0.06, 0.8), 0)
    for dx in (-0.45, 0.45):
        for dy in (-0.45, 0.45):
            cube((1.7 + dx, dy, 7.8), (0.08, 0.08, 1.3), 0)
    cube((1.7, 0, 8.5), (1.05, 1.05, 0.12), 0)
    cube((1.7, 0, 7.1), (1.05, 1.05, 0.12), 0)
    cyl((1.7, 0, 7.75), 0.16, 0.5, 1, 8)  # a small flame, not a glowing box
    me = bpy.data.meshes.new("LanternPost")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(iron)
    me.materials.append(glass)
    colx = bpy.data.collections.new("Lanterns")
    bpy.context.scene.collection.children.link(colx)
    x0, x1, z0, z1 = hero
    n = 0
    pw = float(os.environ.get("DF3_LANTERN_W", "1100"))
    for lane in V.LANES:
        side = 1
        for (ax, az), (bx, bz) in zip(lane[:-1], lane[1:]):
            L = math.hypot(bx - ax, bz - az)
            k = max(1, int(L // spacing))
            for i in range(k):
                t = (i + 0.5) / k
                x, z = ax + (bx - ax) * t, az + (bz - az) * t
                nx, nz = -(bz - az) / L, (bx - ax) / L
                sd = side
                side = -side
                px, pz = x + nx * 7.5 * sd, z + nz * 7.5 * sd
                if not (x0 < px < x1 and z0 < pz < z1):
                    continue
                g = ground(px, pz)
                ob = bpy.data.objects.new(f"Lantern_{n}", me)
                ob.location = B(px, g - 0.2, pz)
                rz = math.atan2(nz * sd, -nx * sd)  # arm reaches out over the lane
                ob.rotation_euler = (0, 0, rz)
                colx.objects.link(ob)
                lt = bpy.data.lights.new(f"LanternLight_{n}", "POINT")
                lt.energy = pw
                lt.color = (1.0, 0.55, 0.22)
                lt.shadow_soft_size = 0.35
                lo = bpy.data.objects.new(f"LanternLight_{n}", lt)
                lo.location = ob.location + Matrix.Rotation(rz, 4, "Z") @ Vector((1.7, 0, 7.75))
                colx.objects.link(lo)
                n += 1
    # the market square: four posts on its corners
    sx0, sz0, sx1, sz1 = V.SQUARE
    for (px, pz) in ((sx0 + 4, sz0 + 4), (sx1 - 4, sz0 + 4), (sx0 + 4, sz1 - 4), (sx1 - 4, sz1 - 4)):
        g = ground(px, pz)
        ob = bpy.data.objects.new(f"Lantern_{n}", me)
        ob.location = B(px, g - 0.2, pz)
        colx.objects.link(ob)
        lt = bpy.data.lights.new(f"LanternLight_{n}", "POINT")
        lt.energy = pw
        lt.color = (1.0, 0.55, 0.22)
        lt.shadow_soft_size = 0.35
        lo = bpy.data.objects.new(f"LanternLight_{n}", lt)
        lo.location = B(px + 1.7, g + 7.6, pz)
        colx.objects.link(lo)
        n += 1
    return n


# ------------------------------------------------------------------ violet trees
def leaf_material(NT, fog_out):
    mat = bpy.data.materials.new("VioletLeaves")
    nt = NT(mat)
    uv = nt.node("ShaderNodeUVMap")
    vo = nt.node("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 5.0
    vo.inputs["Randomness"].default_value = 0.9
    nt.link(uv.outputs[0], vo.inputs["Vector"])
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(uv.outputs[0], sep.inputs[0])
    # round-ish cluster outline so a card never shows its square edge
    cu = nt.math("SUBTRACT", sep.outputs[0], 0.5)
    cv = nt.math("SUBTRACT", sep.outputs[1], 0.5)
    rr = nt.math("SQRT", nt.math("ADD", nt.math("MULTIPLY", cu, cu), nt.math("MULTIPLY", cv, cv)))
    rag = nt.maprange(nt.noise(7.0, 3.0, uv.outputs[0]), 0.3, 0.7, -0.1, 0.08)
    inside = nt.math("LESS_THAN", rr, nt.math("ADD", 0.42, rag))
    leaf = nt.math("LESS_THAN", vo.outputs["Distance"], 0.36)
    alpha = nt.math("MULTIPLY", inside, leaf)
    info = nt.node("ShaderNodeObjectInfo")
    sc = nt.node("ShaderNodeSeparateColor")
    nt.link(vo.outputs["Color"], sc.inputs[0])
    var = nt.math("ADD", nt.math("MULTIPLY", sc.outputs[0], 0.6), nt.math("MULTIPLY", info.outputs["Random"], 0.4))
    # purple-leaf beech / plum colours, a few magenta and a few dark
    col = nt.mix_rgb(var, (0.055, 0.012, 0.085), (0.26, 0.05, 0.30))
    col = nt.mix_rgb(nt.maprange(sc.outputs[1], 0.85, 0.95), col, (0.40, 0.06, 0.26))
    bsdf = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    tl = nt.node("ShaderNodeBsdfTranslucent")
    nt.link(nt.mix_rgb(1.0, col, (1.4, 1.2, 1.5), "MULTIPLY"), tl.inputs["Color"])
    mx = nt.node("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.35
    nt.link(bsdf.outputs[0], mx.inputs[1])
    nt.link(tl.outputs[0], mx.inputs[2])
    tr = nt.node("ShaderNodeBsdfTransparent")
    cut = nt.node("ShaderNodeMixShader")
    nt.link(alpha, cut.inputs[0])
    nt.link(tr.outputs[0], cut.inputs[1])
    nt.link(mx.outputs[0], cut.inputs[2])
    fog_out(nt, cut.outputs[0])
    return mat


def violet_tree_mesh(seed, bark, leaves):
    """A gnarled broadleaf tree, base at origin, ~1 unit tall: twisting trunk, forked limbs, leaf-cluster cards."""
    rng = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    tips = []

    def frame(d):
        a = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(a).normalized()
        return u, d.cross(u).normalized()

    def limb(p, d, L, r, depth):
        segs = 5
        sides = 8 if r > 0.01 else 6
        prev = None
        pos = p.copy()
        dd = d.normalized()
        for s in range(segs + 1):
            t = s / segs
            rad = r * (1 - 0.45 * t)
            u, v = frame(dd)
            ring = [bm.verts.new(pos + (u * math.cos(a) + v * math.sin(a)) * rad)
                    for a in (2 * math.pi * i / sides for i in range(sides))]
            if prev:
                for i in range(sides):
                    f = bm.faces.new((prev[i], prev[(i + 1) % sides], ring[(i + 1) % sides], ring[i]))
                    f.material_index = 0
                    f.smooth = True
            prev = ring
            if s < segs:
                # gnarl: wander + a bias upward and outward
                dd = (dd + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.1, 0.25)))).normalized()
                pos = pos + dd * (L / segs)
        if depth == 0 or r < 0.004:
            tips.append((pos.copy(), dd.copy()))
            return
        kids = rng.randint(2, 3)
        for k in range(kids):
            ang = rng.uniform(0.45, 0.95)
            spin = 2 * math.pi * k / kids + rng.uniform(-0.5, 0.5)
            u, v = frame(dd)
            nd = (dd * math.cos(ang) + (u * math.cos(spin) + v * math.sin(spin)) * math.sin(ang)).normalized()
            limb(pos, nd, L * rng.uniform(0.62, 0.78), r * 0.62, depth - 1)
        if depth <= 2:
            tips.append((pos.copy(), dd.copy()))

    lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1.0)).normalized()
    limb(Vector((0, 0, -0.02)), lean, 0.36, 0.045, 4)
    # leaf clusters round every tip
    for (p, d) in tips:
        for _ in range(9):
            c = p + Vector((rng.gauss(0, 0.045), rng.gauss(0, 0.045), rng.gauss(0.01, 0.03)))
            s = rng.uniform(0.055, 0.095)
            n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1))).normalized()
            u, v = frame(n)
            vs = [bm.verts.new(c + (u * a + v * b) * s) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = bm.faces.new(vs)
            f.material_index = 1
            for lp, uvv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uvl].uv = uvv
    me = bpy.data.meshes.new(f"VioletTree_{seed}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bark)
    me.materials.append(leaves)
    return me


def scatter_violet_trees(meshes, hero, cams, n=170, seed=21):
    rng = random.Random(seed)
    colx = bpy.data.collections.new("VioletTrees")
    bpy.context.scene.collection.children.link(colx)
    x0, x1, z0, z1 = hero
    sx0, sz0, sx1, sz1 = V.SQUARE
    placed = []
    tries = 0
    while len(placed) < n and tries < n * 200:
        tries += 1
        x = rng.uniform(x0 + 30, x1 - 30)
        z = rng.uniform(-80, z1 - 20)
        ax, az = np.array([x]), np.array([z])
        zr = float(V.river_z(ax)[0]); w = float(V.river_w(ax)[0])
        if z < zr + w + 9 or z - zr > 420:
            continue  # south bank, from the water's edge up the meadow
        if float(V.lane_distance(ax, az)[0]) < 13:
            continue
        if sx0 - 10 < x < sx1 + 10 and sz0 - 10 < z < sz1 + 10:
            continue
        # keep the future building plots open: the town core gets only a few
        if -260 < x < 300 and -60 < z < 300 and rng.random() < 0.8:
            continue
        g = ground(x, z)
        slope = abs(ground(x + 3, z) - ground(x - 3, z)) / 6 + abs(ground(x, z + 3) - ground(x, z - 3)) / 6
        if slope > 0.45:
            continue
        if any((x - px) ** 2 + (z - pz) ** 2 < 260 for px, pz in placed):
            continue
        if any((x - c[0]) ** 2 + (z - c[2]) ** 2 < 30 ** 2 for c in cams):
            continue
        ob = bpy.data.objects.new(f"VTree_{len(placed)}", meshes[rng.randrange(len(meshes))])
        s = rng.uniform(40, 62)
        ob.location = B(x, g - 0.4, z)
        ob.rotation_euler = (0, 0, rng.uniform(0, 6.283))
        ob.scale = (s * rng.uniform(0.9, 1.2), s * rng.uniform(0.9, 1.2), s)
        colx.objects.link(ob)
        placed.append((x, z))
    return len(placed)


def clear_pines_near(cams, r=40.0):
    gone = 0
    col = bpy.data.collections.get("Pines")
    if not col:
        return 0
    for ob in list(col.objects):
        x, z = ob.location.x, -ob.location.y
        if any((x - c[0]) ** 2 + (z - c[2]) ** 2 < r * r for c in cams):
            bpy.data.objects.remove(ob)
            gone += 1
    return gone


# ------------------------------------------------------------------ Ravencrest
def build_castle(NT, texset, fog_out, cx=950.0, cz=-1050.0, S=1.55):
    stone = bpy.data.materials.new("CastleStone")
    nt = NT(stone)
    col, rough, disp = texset(nt, "rock_face_03", 9.0, box=True, tint=(0.42, 0.42, 0.50))
    moss = texset(nt, "mossy_rock", 7.0, box=True, rot=30, tint=(0.40, 0.62, 0.52))
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Position"], sep.inputs[0])
    low = nt.math("MULTIPLY", nt.maprange(nt.noise(0.05, 3.0), 0.4, 0.7), 0.7)
    col = nt.mix_rgb(low, col, moss[0])
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.9
    bump.inputs["Distance"].default_value = 0.5
    nt.link(disp, bump.inputs["Height"])
    b = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, b.inputs["Base Color"])
    nt.link(nt.maprange(rough, 0, 1, 0.45, 1.0), b.inputs["Roughness"])
    nt.link(bump.outputs["Normal"], b.inputs["Normal"])
    fog_out(nt, b.outputs[0])
    slate = bpy.data.materials.new("CastleSlate")
    nt = NT(slate)
    b = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(nt.mix_rgb(nt.noise(0.4, 4.0), (0.018, 0.019, 0.028), (0.045, 0.045, 0.06)), b.inputs["Base Color"])
    nt.link(nt.maprange(nt.noise(2.0, 5.0), 0.3, 0.7, 0.3, 0.65), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.1
    fog_out(nt, b.outputs[0])
    win = bpy.data.materials.new("CastleWindow")
    nt = NT(win)
    em = nt.node("ShaderNodeEmission")
    info = nt.node("ShaderNodeObjectInfo")
    em.inputs["Color"].default_value = (1.0, 0.60, 0.28, 1)
    em.inputs["Strength"].default_value = float(os.environ.get("DF3_CASTLEWIN", "12"))
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])

    rng = random.Random(77)
    bms = {k: bmesh.new() for k in ("stone", "slate", "win")}

    def xform(r, m):
        bmesh.ops.transform(bms[m], matrix=r[0], verts=r[1])

    def box(m, c, s, rotz=0.0):
        c = (ox + (c[0] - ox) * S, oy + (c[1] - oy) * S, oz + (c[2] - oz) * S)
        s = tuple(v * S for v in s)
        bmn = bms[m]
        r = bmesh.ops.create_cube(bmn, size=1.0)
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rotz, 4, "Z") @ Matrix.Diagonal((*s, 1.0))
        bmesh.ops.transform(bmn, matrix=M, verts=r["verts"])

    def cone(m, c, r1, r2, h, seg=16, rotz=0.0):
        c = (ox + (c[0] - ox) * S, oy + (c[1] - oy) * S, oz + (c[2] - oz) * S)
        r1, r2, h = r1 * S, r2 * S, h * S
        bmn = bms[m]
        r = bmesh.ops.create_cone(bmn, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
        M = Matrix.Translation(Vector(c) + Vector((0, 0, h / 2))) @ Matrix.Rotation(rotz, 4, "Z")
        bmesh.ops.transform(bmn, matrix=M, verts=r["verts"])

    def windows(c, rad, z0, z1, rows, per_row, lit=0.22, w=1.6, h=4.2):
        for rr in range(rows):
            z = z0 + (z1 - z0) * (rr + 0.5) / rows
            for k in range(per_row):
                a = 2 * math.pi * (k + rng.uniform(-0.15, 0.15)) / per_row + rr * 0.6
                p = (c[0] + math.cos(a) * rad, c[1] + math.sin(a) * rad, z)
                box("win" if rng.random() < lit else "slate", p, (w, 0.8, h), a + math.pi / 2)

    def tower(c, r, h, spire, lit=0.22):
        cone("stone", (c[0], c[1], c[2] - 40), r * 1.08, r, h + 40, 20)
        # machicolation ring + merlons
        cone("stone", (c[0], c[1], c[2] + h), r * 1.18, r * 1.18, 3.0, 24)
        for k in range(12):
            a = 2 * math.pi * k / 12
            box("stone", (c[0] + math.cos(a) * r * 1.1, c[1] + math.sin(a) * r * 1.1, c[2] + h + 4.2), (2.6, 1.8, 2.6), a)
        windows(c, r * 1.05 + 0.25, c[2] + h * 0.3, c[2] + h * 0.9, 3, 4, lit, w=1.3, h=3.8)
        if not spire:
            # session 5: a crenellated fighting top (heavy, military) instead of yet another needle
            return
        spire = spire * 0.95  # session 5: heavy gothic proportions (session 4's x1.55 needles read as witch hats)
        cone("slate", (c[0], c[1], c[2] + h + 2.5), r * 1.0, 0.25, spire, 20)
        # a flared skirt at the spire foot and four corner pinnacles
        cone("slate", (c[0], c[1], c[2] + h + 1.0), r * 1.22, r * 0.95, 3.5, 20)
        for k in range(4):
            a = 2 * math.pi * k / 4 + 0.4
            px, py = c[0] + math.cos(a) * r * 1.12, c[1] + math.sin(a) * r * 1.12
            cone("stone", (px, py, c[2] + h + 2.0), 1.3, 1.1, 5.0, 8)
            cone("slate", (px, py, c[2] + h + 7.0), 1.4, 0.05, spire * 0.28, 8)

    def gable(c, sx, sy, h, roof_h, rotz=0.0, lit=0.5):
        box("stone", (c[0], c[1], c[2] + (h - 40) / 2), (sx, sy, h + 40), rotz)
        # steep pitched roof: a prism from a cube with the top edge pinched
        bmn = bms["slate"]
        r = bmesh.ops.create_cube(bmn, size=1.0)
        for v in r["verts"]:
            if v.co.z > 0:
                v.co.y = 0.0
        M = Matrix.Translation(Vector((ox + (c[0] - ox) * S, oy + (c[1] - oy) * S, oz + (h + roof_h / 2) * S))) @ Matrix.Rotation(rotz, 4, "Z") @ \
            Matrix.Diagonal((sx * 1.04 * S, sy * 1.12 * S, roof_h * S, 1.0))
        bmesh.ops.transform(bmn, matrix=M, verts=r["verts"])
        # tall lancet windows down both long sides
        n = max(2, int(sx / 7))
        for side in (-1, 1):
            for k in range(n):
                lx = -sx / 2 + sx * (k + 0.5) / n
                p = Vector((lx, side * (sy / 2 + 0.2), 0))
                p = Matrix.Rotation(rotz, 4, "Z") @ p
                for zz in (h * 0.35, h * 0.72):
                    box("win" if rng.random() < lit else "slate", (c[0] + p.x, c[1] + p.y, c[2] + zz), (1.8, 0.8, 6.5), rotz)

    # ground: the crag top
    top = max(ground(cx + dx, cz + dz) for dx in (-40, 0, 40) for dz in (-40, 0, 40))
    base = top - 4
    C = B(cx, base, cz)
    ox, oy, oz = C.x, C.y, C.z
    # curtain wall: an irregular octagon with towers on the corners
    ring = []
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3
        rr = 78 + rng.uniform(-12, 10)
        ring.append((ox + math.cos(a) * rr, oy + math.sin(a) * rr * 0.8))
    for i in range(len(ring)):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(bx - ax, by - ay)
        rz = math.atan2(by - ay, bx - ax)
        box("stone", ((ax + bx) / 2, (ay + by) / 2, oz + 14 - 20), (L, 7, 28 + 40), rz)
        nm = int(L / 4.5)
        for k in range(nm):
            if k % 2:
                continue
            t = (k + 0.5) / nm
            box("stone", (ax + (bx - ax) * t, ay + (by - ay) * t, oz + 29.5), (2.6, 7.2, 3.2), rz)
    for i, (ax, ay) in enumerate(ring):
        h = rng.uniform(48, 66)
        sp = rng.uniform(26, 38) if i % 3 == 0 else 0  # most curtain towers end in battlements
        tower((ax, ay, oz), rng.uniform(8.5, 11.5), h, sp)
        # stepped buttresses on the curtain wall, every other bay
        (bx, by) = ring[(i + 1) % len(ring)]
        L = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / L, (bx - ax) / L
        if nx * (ax - ox) + ny * (ay - oy) < 0:
            nx, ny = -nx, -ny
        for t in (0.33, 0.66):
            mx, my = ax + (bx - ax) * t, ay + (by - ay) * t
            for step, (dd, hh) in enumerate(((4.5, 26), (7.5, 16))):
                box("stone", (mx + nx * dd, my + ny * dd, oz + hh / 2 - 20), (3.2, 3.0, hh + 40), math.atan2(by - ay, bx - ax))
    # the keep: a tall gothic hall with flanking spired turrets, and the great spire
    kx, ky = ox - 10, oy + 8
    gable((kx, ky, oz), 54, 26, 70, 26, 0.25, 0.25)
    for dx, dy in ((-27, -13), (27, -13), (-27, 13), (27, 13)):
        p = Matrix.Rotation(0.25, 4, "Z") @ Vector((dx, dy, 0))
        tower((kx + p.x, ky + p.y, oz), 6.0, 82, 26, 0.25)
    # flying buttresses down both long sides of the hall: piers + sloped arms
    for side in (-1, 1):
        for k in range(4):
            lx = -20 + k * 13.3
            pier = Matrix.Rotation(0.25, 4, "Z") @ Vector((lx, side * 24, 0))
            arm = Matrix.Rotation(0.25, 4, "Z") @ Vector((lx, side * 18.5, 0))
            box("stone", (kx + pier.x, ky + pier.y, oz + 20), (3.4, 4.0, 80), 0.25)
            cone("stone", (kx + pier.x, ky + pier.y, oz + 60), 1.6, 0.1, 12, 6)
            box("stone", (kx + arm.x, ky + arm.y, oz + 52), (2.2, 11.0, 2.4), 0.25)
    tower((kx - 6, ky - 30, oz), 12, 108, 50, 0.3)
    # session 4/5: a second great tower and a few stair turrets (fewer, stouter than session 4)
    tower((kx + 22, ky - 22, oz), 9.5, 92, 0, 0.25)
    for dx, dy, hh in ((-40, 6, 72), (8, 34, 76), (-24, -46, 84)):
        tower((kx + dx, ky + dy, oz), rng.uniform(5.0, 6.5), hh, rng.uniform(20, 26), 0.2)
    # chapel hall across the courtyard
    gable((ox + 30, oy - 26, oz), 40, 16, 40, 18, -0.9, 0.25)
    # the crag plinth the castle stands on (stone footing blending into the rock)
    # rocky footing: displaced boulders in the valley's rock scan, so the walls grow out of the crag
    rock = bpy.data.materials.get("Boulder")
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        rr = rng.uniform(62, 88) * S
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        off = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
        from mathutils import noise as mn
        for v in bm.verts:
            v.co = v.co * (1.0 + mn.fractal(v.co * 1.4 + off, 0.55, 2.1, 5) * 0.35 - abs(mn.noise(v.co + off)) * 0.25)
        me = bpy.data.meshes.new("CragRock")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        if rock:
            me.materials.append(rock)
        ob = bpy.data.objects.new("CragRock", me)
        ob.location = (ox + math.cos(a) * rr, oy + math.sin(a) * rr * 0.85, oz - rng.uniform(26, 40) * S)
        ob.scale = (rng.uniform(26, 38) * S, rng.uniform(22, 32) * S, rng.uniform(18, 26) * S)
        ob.rotation_euler = (0, 0, a)
        bpy.context.scene.collection.objects.link(ob)
    objs = []
    for k, mat in (("stone", stone), ("slate", slate), ("win", win)):
        me = bpy.data.meshes.new("Ravencrest_" + k)
        bms[k].to_mesh(me)
        bms[k].free()
        me.materials.append(mat)
        ob = bpy.data.objects.new("Ravencrest_" + k, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    # warm courtyard glow so the walls pick up firelight
    for (dx, dy) in ((0, 0), (25, -20), (-20, 25)):
        lt = bpy.data.lights.new("CastleGlow", "POINT")
        lt.energy = float(os.environ.get("DF3_CASTLEGLOW", "14000"))
        lt.color = (1.0, 0.5, 0.2)
        lt.shadow_soft_size = 3
        lo = bpy.data.objects.new("CastleGlow", lt)
        lo.location = (ox + dx, oy + dy, oz + 12)
        bpy.context.scene.collection.objects.link(lo)
    return objs, (cx, base, cz)


# ------------------------------------------------------------------ post grade (linear EXR -> bloom/grade -> AgX PNG)
def _blur(a, r):
    if r < 1:
        return a
    for ax in (0, 1):
        c = np.cumsum(a, axis=ax, dtype=np.float64)
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.pad(c, pad, mode="edge")
        sl_hi = [slice(None)] * a.ndim
        sl_lo = [slice(None)] * a.ndim
        n = a.shape[ax]
        sl_hi[ax] = slice(2 * r + 1, 2 * r + 1 + n)
        sl_lo[ax] = slice(0, n)
        a = ((c[tuple(sl_hi)] - c[tuple(sl_lo)]) / (2 * r + 1)).astype(np.float32)
    return a


def post(sc, exr_path, png_path):
    im = bpy.data.images.load(exr_path)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)
    rgb = a[..., :3].copy()
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    thr = float(os.environ.get("DF3_BLOOM_T", "0.9"))
    k = np.clip((lum - thr) / np.maximum(lum, 1e-4), 0, 1)[..., None]
    bright = np.minimum(rgb * k, 60.0)
    bloom = np.zeros_like(rgb)
    for r, wgt in ((3, 0.35), (10, 0.3), (28, 0.22), (70, 0.13)):
        s = max(1, r // 6)
        small = bright[::s, ::s]
        bl = _blur(_blur(small, max(1, r // s)), max(1, r // s))
        up = np.repeat(np.repeat(bl, s, 0), s, 1)[:h, :w]
        if s > 1:
            up = _blur(_blur(up, s), s)  # smooth the nearest-neighbour upsample (no blocky halos)
        bloom += up * wgt
    rgb = rgb + bloom * float(os.environ.get("DF3_BLOOM", "0.22"))
    # violet lift in the shadows, cool-teal in the mids, warm stays warm
    lum2 = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    sh = np.clip(1.0 - lum2 / 0.05, 0, 1)
    rgb = rgb + sh * np.array([0.0014, 0.0018, 0.0040], np.float32)
    # saturation: the references are deep, saturated violet/blue - push chroma (not luminance)
    lum3 = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    rgb = np.maximum(lum3 + (rgb - lum3) * float(os.environ.get("DF3_SAT", "1.02")), 0.0)
    # vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2 * 0.8) * 2.2
    rgb = rgb * (1.0 - 0.42 * np.clip(rr, 0, 1) ** 1.5)[..., None]
    a[..., :3] = rgb
    out = bpy.data.images.new("Graded", w, h, alpha=False, float_buffer=True)
    out.pixels.foreach_set(a.ravel())
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    out.save_render(png_path, scene=sc)
    bpy.data.images.remove(im)
    bpy.data.images.remove(out)
