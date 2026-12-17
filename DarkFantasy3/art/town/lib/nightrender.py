"""nightrender.py - Cycles night look for Hollowmere pieces (photoreal pass, 2026-12-17).

  * sky: a photographed CC0 night sky (Poly Haven qwantani_night_puresky) graded toward the violet of Chandler's
    references, plus a big visible moon disc placed in frame (moon_in_view);
  * moonlight: a cool sun lamp from the side (#9EC2FF-ish), warm 2700 K lights from every asset light marker;
  * ground: a street set (street) - dirt from the scan, cobble tiles, render-time rain wetness with puddles on the
    up-facing ground (wet), so nothing sits on a grey plane;
  * interiors: a smoky haze volume (haze) so the hearth and chandeliers throw warm, contrasty, smoky light;
  * AgX Medium High Contrast, bloom-free (Cycles), exposure per shot.
Render-only: nothing here changes the exported meshes or texture maps."""
import bpy, math, json, os
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
HDRI = os.path.join(os.path.dirname(HERE), "textures", "src", "qwantani_night_puresky.hdr")


def setup(samples=96, res=(1600, 1000), exposure=0.6, moon_strength=2.6, moon_elev=32, moon_az=-55, ground=True,
          sky_strength=1.1, hdri_rot=0.0, grade_rgb=(0.55, 0.68, 1.0)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = True
                break
            except Exception:
                continue
        sc.cycles.device = "GPU"
    except Exception:
        pass
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass
    sc.cycles.max_bounces = 10
    sc.cycles.volume_bounces = 1
    sc.cycles.volume_step_rate = 2.0
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 6.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = exposure
    # sky: photographed night sky, graded cold night-blue
    w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if os.path.exists(HDRI):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(hdri_rot))
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(HDRI, check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.25
        nt.links.new(env.outputs["Color"], hs.inputs["Color"])
        grade = nt.nodes.new("ShaderNodeMix"); grade.data_type = "RGBA"; grade.blend_type = "MULTIPLY"
        grade.inputs["Factor"].default_value = 1.0
        grade.inputs[7].default_value = (*grade_rgb, 1)          # cold night-blue grade (ART_DIRECTION v2 7b: not purple)
        nt.links.new(hs.outputs["Color"], grade.inputs[6])
        sky = grade.outputs[2]
    else:                                                             # fallback: gradient (scans not fetched)
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.035, 0.02, 0.09, 1); ramp.color_ramp.elements[1].color = (0.007, 0.004, 0.025, 1)
        nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        sky = ramp.outputs["Color"]
    nt.links.new(sky, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    # moon (key light)
    ld = bpy.data.lights.new("Moon", "SUN"); ld.energy = moon_strength; ld.color = (0.66, 0.74, 1.0); ld.angle = math.radians(1.2)
    mo = bpy.data.objects.new("Moon", ld); sc.collection.objects.link(mo)
    mo.rotation_euler = Euler((math.radians(90 - moon_elev), 0, math.radians(moon_az)))
    return sc


def _mat_emit_moon():
    m = bpy.data.materials.new("MoonDisc"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 2.2; noise.inputs["Detail"].default_value = 6
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 9.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.40; ramp.color_ramp.elements[0].color = (0.38, 0.42, 0.58, 1)   # maria
    ramp.color_ramp.elements[1].position = 0.62; ramp.color_ramp.elements[1].color = (0.92, 0.94, 1.0, 1)   # highlands
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"]); nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.25
    nt.links.new(vor.outputs["Distance"], mx.inputs[0]); nt.links.new(noise.outputs["Fac"], mx.inputs[2])
    nt.links.new(mx.outputs[0], ramp.inputs["Fac"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35          # limb darkening
    limb = nt.nodes.new("ShaderNodeMix"); limb.data_type = "RGBA"; limb.blend_type = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], limb.inputs["Factor"]); nt.links.new(ramp.outputs["Color"], limb.inputs[6])
    limb.inputs[7].default_value = (0.45, 0.47, 0.6, 1)
    nt.links.new(limb.outputs[2], em.inputs["Color"]); em.inputs["Strength"].default_value = 0.6     # pale, not a Halloween spotlight
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def moon_in_view(cam, right=0.28, up=0.30, size_deg=7.0, dist=2500.0):
    """a big moon disc placed in the camera's view (right/up = fraction of the half-frame) - the references'
    oversized moon.  Camera-visible only: it lights nothing (the Moon sun lamp does the lighting)."""
    sc = bpy.context.scene
    cd = cam.data
    fov = cd.angle_x if sc.render.resolution_x >= sc.render.resolution_y else cd.angle_y
    aspect = sc.render.resolution_y / sc.render.resolution_x
    q = cam.matrix_world.to_quaternion()
    fwd = q @ Vector((0, 0, -1)); rgt = q @ Vector((1, 0, 0)); upv = q @ Vector((0, 1, 0))
    tx = math.tan(fov / 2)
    d = (fwd + rgt * (right * tx) + upv * (up * tx * aspect)).normalized()
    c = cam.location + d * dist
    r = dist * math.tan(math.radians(size_deg) / 2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=c)
    o = bpy.context.active_object; o.name = "MoonDisc"
    o.data.materials.append(_mat_emit_moon())
    o.visible_diffuse = False; o.visible_glossy = False; o.visible_shadow = False; o.visible_transmission = False
    o.visible_volume_scatter = False
    return o


def add_asset_lights(root, scale=1.0, colour=None, kinds=("int", "spill"), per_kind=None):
    """point lights from the asset's light markers.  'win' markers (the light just inside each window, for Roblox)
    are skipped in renders: the glass glows by itself and they only flatten the interior."""
    per_kind = per_kind or {}
    for L in json.loads(root.get("lights", "[]")):
        k = L.get("kind", "int")
        if L["w"] <= 0 or k not in kinds:
            continue
        ld = bpy.data.lights.new("L", "POINT")
        ld.energy = L["w"] * scale * per_kind.get(k, 1.0)
        ld.color = colour or L["c"]
        ld.shadow_soft_size = L["r"]
        o = bpy.data.objects.new("L", ld); bpy.context.scene.collection.objects.link(o)
        o.location = L["p"]


def no_card_shadows():
    """flame cards and decals must not shadow the light inside them."""
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and any(o.name.endswith(s) or ("_" + s + "_") in o.name for s in ("FlameCard", "GrimeStreak", "GrimeBase", "SootStain")):
            o.visible_shadow = False


# ------------------------------------------------------------------ ground + weather
def wet(mat_names=("Dirt", "CobbleAtlas"), scale=0.045, cover=0.42, seed=3.0):
    """rain: up-facing surfaces of these materials get puddles (noise mask): darker albedo, mirror roughness,
    flattened normal.  Render-time overlay; the exported maps are unchanged."""
    for name in mat_names:
        m = bpy.data.materials.get(name)
        if not m:
            continue
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        upm = nt.nodes.new("ShaderNodeMapRange"); upm.inputs["From Min"].default_value = 0.85; upm.inputs["From Max"].default_value = 0.97
        nt.links.new(sep.outputs["Z"], upm.inputs["Value"])
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 4
        nz.inputs["Roughness"].default_value = 0.55
        try:
            nz.inputs["W"].default_value = seed; nz.noise_dimensions = "4D"
        except Exception:
            pass
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        th = nt.nodes.new("ShaderNodeMapRange"); th.inputs["From Min"].default_value = 1 - cover; th.inputs["From Max"].default_value = 1 - cover + 0.06
        nt.links.new(nz.outputs["Fac"], th.inputs["Value"])
        damp = nt.nodes.new("ShaderNodeMapRange"); damp.inputs["From Min"].default_value = 1 - cover - 0.12; damp.inputs["From Max"].default_value = 1 - cover
        nt.links.new(nz.outputs["Fac"], damp.inputs["Value"])
        mask = nt.nodes.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
        nt.links.new(th.outputs["Result"], mask.inputs[0]); nt.links.new(upm.outputs["Result"], mask.inputs[1])
        dmask = nt.nodes.new("ShaderNodeMath"); dmask.operation = "MULTIPLY"
        nt.links.new(damp.outputs["Result"], dmask.inputs[0]); nt.links.new(upm.outputs["Result"], dmask.inputs[1])
        # roughness: everything damp (x0.7), puddles mirror
        rin = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].links else None
        rm = nt.nodes.new("ShaderNodeMath"); rm.operation = "MULTIPLY"; rm.inputs[1].default_value = 0.72
        if rin:
            nt.links.new(rin, rm.inputs[0])
        else:
            rm.inputs[0].default_value = bsdf.inputs["Roughness"].default_value
        rmix = nt.nodes.new("ShaderNodeMix"); rmix.data_type = "FLOAT"
        nt.links.new(mask.outputs[0], rmix.inputs["Factor"]); nt.links.new(rm.outputs[0], rmix.inputs[2]); rmix.inputs[3].default_value = 0.03
        nt.links.new(rmix.outputs[0], bsdf.inputs["Roughness"])
        # albedo darker where damp / in puddles
        cin = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].links else None
        if cin:
            dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
            nt.links.new(dmask.outputs[0], dk.inputs["Factor"]); nt.links.new(cin, dk.inputs[6]); dk.inputs[7].default_value = (0.5, 0.5, 0.52, 1)
            nt.links.new(dk.outputs[2], bsdf.inputs["Base Color"])
        # flatten the normal in puddles
        if bsdf.inputs["Normal"].links:
            nmap = bsdf.inputs["Normal"].links[0].from_node
            if nmap.type == "NORMAL_MAP":
                inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 0.8
                nt.links.new(mask.outputs[0], inv.inputs[1])
                nt.links.new(inv.outputs[0], nmap.inputs["Strength"])


def street(asset_fn_cobble, x0, x1, y0, y1, cobble_rects=(), seed=5, name="Street"):
    """render ground: one dirt slab (Dirt scan) over the whole area, and kit cobble tiles laid over the rects
    (x0, y0, nx, ny tiles of 16).  asset_fn_cobble(A, seed) builds one 16x16 tile."""
    import hm
    A = hm.Asset(name, seed=seed)
    A.box("Dirt", ((x0 + x1) / 2, (y0 + y1) / 2, -0.55), (x1 - x0, y1 - y0, 1.0), bev=0.0, front_axis="z")
    k = 0
    for (cx, cy, nx, ny) in cobble_rects:
        for i in range(nx):
            for j in range(ny):
                A.push(hm.Matrix.Translation((cx + i * 16.0, cy + j * 16.0, 0.0)))
                asset_fn_cobble(A, 16.0, seed + k); k += 1
                A.pop()
    coll = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(coll)
    root, objs = A.finish(coll)
    return coll


def hills(center=(0, 0), r0=380.0, r1=620.0, seed=7, name="Hills"):
    """a ring of dark wooded hills / mountain shoulders far out, so the horizon reads as a valley through the mist
    (the hamlet sits in a mountainside valley)."""
    import random as _random
    rnd = _random.Random(seed)
    me = bpy.data.meshes.new(name)
    S = 480
    ph = [rnd.uniform(0, 6.3) for _ in range(5)]
    verts, faces = [], []
    for i in range(S):
        a = 2 * math.pi * i / S
        hgt = 55 + 40 * math.sin(3 * a + ph[0]) + 25 * math.sin(7 * a + ph[1]) + 12 * math.sin(17 * a + ph[2]) + 6 * math.sin(41 * a + ph[3])
        hgt = max(18.0, hgt) * (1.6 if math.sin(a + ph[4]) > 0.55 else 1.0)
        for rr, z in ((r0, -2.0), ((r0 + r1) / 2, hgt), (r1, hgt * 0.7)):
            verts.append((center[0] + math.cos(a) * rr, center[1] + math.sin(a) * rr, z))
    for i in range(S):
        j = (i + 1) % S
        for k in range(2):
            faces.append((i * 3 + k, j * 3 + k, j * 3 + k + 1, i * 3 + k + 1))
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(name + "Mat"); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.012, 0.014, 0.012, 1); b.inputs["Roughness"].default_value = 1.0
    me.materials.append(m)
    return o


def haze(bmin, bmax, density=0.006, colour=(0.95, 0.82, 0.68), anisotropy=0.45, name="Haze"):
    """smoky interior / ground-mist volume box."""
    me = bpy.data.meshes.new(name)
    x0, y0, z0 = bmin; x1, y1, z1 = bmax
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(name + "Mat"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Color"].default_value = (*colour, 1)
    vol.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    me.materials.append(m)
    o.visible_shadow = False
    return o


def camera(loc, target, lens=35, name="Cam"):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 6000; cd.clip_start = 0.1
    co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    bpy.context.view_layer.update()
    return co


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
