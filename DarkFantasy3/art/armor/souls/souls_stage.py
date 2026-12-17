# souls_stage.py - the night stage for the souls pass (Cycles): wet scanned cobbles, cool moonlight from high behind,
# one warm amber lantern as the practical, low ground mist, a night HDRI for reflections only, bloom off (real
# glow comes from the emitters). Matches Hollowmere's df_lane look: teal-blue moon vs amber pools.
import math, os
import bpy
from mathutils import Vector as V
import armor_lib as AL
import souls_lib as SL

MOON = (0.62, 0.74, 1.0)
AMBER = (1.0, 0.52, 0.18)


def _aim(ob, target):
    ob.rotation_euler = (V(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def light(coll, name, kind, loc, aim, col, energy, size=0.5):
    ld = bpy.data.lights.new(name, kind)
    ld.color, ld.energy = col, energy
    if kind == "AREA":
        ld.size = size
    elif kind == "SUN":
        ld.angle = math.radians(0.6)
    else:
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    _aim(ob, aim)
    return ob


def floor_mat():
    m = SL.fresh("Stage_Cobbles")
    p = AL.principled(m)
    tc = AL.N(m, "ShaderNodeTexCoord", -1600, 0)
    mp = AL.N(m, "ShaderNodeMapping", -1400, 0)
    AL.L(m, tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.32, 0.32, 0.32)
    o = SL.scan(m, "cobblestone_floor_04", mp.outputs[0], -1150, 300)
    col = SL.lum_tint(m, o["diffuse"], (0.55, 0.58, 0.66), 0.35, -850, 300)
    wet = AL.maprange(m, AL.noise(m, tc.outputs["Object"], 0.35, -1150, -700, detail=3), 0.48, 0.56, 0, 1, -900, -700)
    col = AL.mixc(m, AL.mathn(m, "MULTIPLY", wet, 0.5, -700, -600), col, (0, 0, 0), -500, 300)
    rg = AL.maprange(m, o["rough"], 0, 1, 0.55, 0.95, -700, 0)
    rg = AL.mixc(m, wet, rg, (0.06, 0.06, 0.06), -500, 0)
    nm = AL.N(m, "ShaderNodeNormalMap", -600, -300)
    nm.inputs["Strength"].default_value = 1.0
    AL.L(m, o["nor_gl"], nm.inputs["Color"])
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, rg, p.inputs["Roughness"])
    AL.L(m, nm.outputs[0], p.inputs["Normal"])
    return m


def world():
    w = bpy.data.worlds.get("SoulsNight") or bpy.data.worlds.new("SoulsNight")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = SL.img("moonlit_golf_1k.hdr", False)
    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 0.22  # lifts the blackest iron off pure black
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.3
    nt.links.new(env.outputs[0], hsv.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(hsv.outputs[0], mul.inputs[6])
    mul.inputs[7].default_value = (0.55, 0.68, 1.0, 1)
    nt.links.new(mul.outputs[2], bg_refl.inputs["Color"])
    # the camera sees a near-black blue night, not the golf course
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.006, 0.008, 0.014, 1)
    bg_cam.inputs["Strength"].default_value = 1.0
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_refl.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def lantern(coll, pos):
    """an iron lantern on a post: the one warm practical"""
    import bmesh
    iron = SL.mat_plate("Stage_LanternIron", (0.10, 0.10, 0.11), rust=0.9, mud=0.0)
    glass = SL.fresh("Stage_LanternGlow")
    p = AL.principled(glass)
    p.inputs["Base Color"].default_value = (1.0, 0.42, 0.12, 1)
    p.inputs["Emission Color"].default_value = AMBER + (1.0,)
    p.inputs["Emission Strength"].default_value = 1.1  # above ~1.5 AgX burns it to white: keep it reading amber
    bm = bmesh.new()
    x, y, z = pos
    SL.box(bm, V((x, y, (z - 0.35) / 2)), V((0.05, 0, 0)), V((0, 0.05, 0)), V((0, 0, (z - 0.35) / 2)), 0)
    SL.box(bm, V((x, y, z + 0.02)), V((0.13, 0, 0)), V((0, 0.13, 0)), V((0, 0, 0.02)), 0)
    SL.box(bm, V((x, y, z - 0.34)), V((0.12, 0, 0)), V((0, 0.12, 0)), V((0, 0, 0.02)), 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            SL.box(bm, V((x + sx * 0.11, y + sy * 0.11, z - 0.16)), V((0.012, 0, 0)), V((0, 0.012, 0)), V((0, 0, 0.17)), 0)
    SL.box(bm, V((x, y, z - 0.16)), V((0.085, 0, 0)), V((0, 0.085, 0)), V((0, 0, 0.15)), 1)
    AL.lathe(bm, V((x, y, z + 0.04)), V((0, 0, 1)), [(0.15, 0), (0.1, 0.08), (0.0, 0.2)], seg=4, mat=0)
    ob = SL.new_mesh_object("Lantern", bm, coll, [iron, glass])
    for k in ("wear", "cavity"):
        ob.data.attributes.new(k, "FLOAT", "POINT")
    AL.store_rest(ob)
    AL.store_wear(ob)
    ob.visible_shadow = True
    lt = light(coll, "LanternLight", "POINT", (x, y, z - 0.16), (0, 0, 0), AMBER, 90.0, size=0.07)
    lt.data.use_shadow = True
    return ob


def mist(coll):
    import bmesh
    bm = bmesh.new()
    SL.box(bm, V((0, 0, 1.6)), V((16, 0, 0)), V((0, 16, 0)), V((0, 0, 1.6)))
    ob = SL.new_mesh_object("Mist", bm, coll, [])
    m = SL.fresh("Stage_Mist")
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.7, 0.78, 0.95, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value = -1.6, 0.6   # ground to ~2.2 studs
    mr.inputs[3].default_value, mr.inputs[4].default_value = 0.045, 0.004
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(mr.outputs[0], mul.inputs[0])
    mr2 = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(nz.outputs["Fac"], mr2.inputs[0])
    mr2.inputs[1].default_value, mr2.inputs[2].default_value = 0.35, 0.7
    mr2.inputs[3].default_value, mr2.inputs[4].default_value = 0.4, 1.4
    nt.links.new(mr2.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    ob.data.materials.append(m)
    return ob


def build_stage(lantern_pos=(-2.5, -0.7, 3.1)):
    for name in ("Studio",):
        c = bpy.data.collections.get(name)
        if c:
            for o in list(c.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(c)
    coll = AL.collection("Stage")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    fl = SL.new_mesh_object("Floor", bm, coll, [floor_mat()])
    world()
    # moon: high, from behind-left, cool; plus a soft cool sky fill from the front so the plate reads
    light(coll, "Moon", "SUN", (6, 9, 14), (0, 0, 0), MOON, 0.9)
    light(coll, "SkyFill", "AREA", (3.5, -9, 6.5), (0, 0, 3.0), (0.74, 0.80, 1.0), 240.0, size=6.0)
    light(coll, "MoonRim", "AREA", (-5, 7, 6), (0, 0, 3.4), MOON, 220.0, size=2.5)
    lantern(coll, lantern_pos)
    mist(coll)
    sc = bpy.context.scene
    try:
        sc.render.engine = "CYCLES"
    except TypeError as e:
        print("engine", e)
    cy = sc.cycles
    use_gpu()
    cy.use_denoising = True
    cy.max_bounces = 6
    cy.volume_bounces = 0
    cy.volume_step_rate = 4.0
    cy.light_sampling_threshold = 0.01
    cy.adaptive_threshold = 0.02
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["look"].enum_items]
    want = next((l for l in looks if "Medium High Contrast" in l), "None")
    sc.view_settings.look = want
    sc.view_settings.exposure = 0.6
    sc.render.use_compositing = False  # no bloom: glow has to come from the emitters, not a post smear
    return coll


def use_gpu():
    """the GPU choice lives in preferences, which --factory-startup resets: call this in every render stage"""
    bpy.context.scene.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            for d in prefs.devices:
                d.use = d.type != "CPU"
            if gpus:
                print("@@ gpu", kind, [d.name for d in gpus])
                return
        except TypeError:
            continue
    print("@@ gpu none, rendering on CPU")


def camera(name, loc, aim, lens=60, dof=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    _aim(ob, aim)
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = (V(aim) - V(loc)).length
        cd.dof.aperture_fstop = dof
    return ob


def render(cam, path, w, h, samples):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_stamp_filename = False  # the PNG text chunk would carry this PC's .blend path into the public repo
    sc.render.use_stamp_date = sc.render.use_stamp_time = sc.render.use_stamp_render_time = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("@@ rendered", path)
