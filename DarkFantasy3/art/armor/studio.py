# studio.py - photoreal night stage for the armour (Cycles):
#   - ground: scanned mossy cobblestones (Poly Haven cobblestone_floor_04, CC0), real displacement near the figure,
#     wet roughness patches
#   - world: Poly Haven "moonlit_golf" night HDRI (CC0) for reflections, tinted violet, dimmed for the camera
#   - lights: violet moon key (sun), warm torch rim (point) behind the figure, a faint cool fill
#   - bloom in the compositor for the emissives
import math, os
import bpy, bmesh
from mathutils import Vector as V
from armor_lib import new_mat, principled, N, L, noise, maprange, mixc, mathn, new_object, collection, SCAN, scan_img

TILE = 6.0  # studs per cobblestone texture tile (one tile = about 2 m of street)


def _light(name, kind, loc, aim, colour, energy, size=1.0, coll=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = colour
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
        ld.shape = "DISK"
    if kind == "SUN":
        ld.angle = math.radians(0.6)
    if kind == "POINT":
        ld.shadow_soft_size = size
    ob = new_object(name, ld, coll)
    ob.location = loc
    d = (V(aim) - V(loc)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def floor_material():
    m = new_mat("Studio_Cobbles")
    p = principled(m)
    uv = N(m, "ShaderNodeUVMap", -1300, 0)
    uv.uv_map = "UVMap"

    def img(file, noncolor, y):
        t = N(m, "ShaderNodeTexImage", -1000, y)
        t.image = scan_img(file, noncolor)
        L(m, uv.outputs[0], t.inputs["Vector"])
        return t

    diff = img("cobblestone_floor_04_diff.jpg", False, 300)
    rough = img("cobblestone_floor_04_rough.jpg", True, 0)
    disp = img("cobblestone_floor_04_disp.jpg", True, -300)
    tc = N(m, "ShaderNodeTexCoord", -1300, -600)
    # puddles: a soft noise mask, wet = darker albedo and mirror roughness in the low spots
    wet = maprange(m, mathn(m, "SUBTRACT", noise(m, tc.outputs["Object"], 0.18, -1000, -600, detail=3),
                            mathn(m, "MULTIPLY", disp.outputs["Color"], 0.35, -800, -450), -650, -550), 0.22, 0.30, 0, 1, -450, -550)
    # break the tiling: a large-scale tone drift (0.55-1.05) and a second, rotated sample of the scan blended in patches
    macro = maprange(m, noise(m, tc.outputs["Object"], 0.07, -1000, 600, detail=4), 0.3, 0.7, 0.55, 1.05, -800, 600)
    mp2 = N(m, "ShaderNodeMapping", -1250, 800)
    L(m, uv.outputs[0], mp2.inputs["Vector"])
    mp2.inputs["Rotation"].default_value = (0, 0, 1.1)
    mp2.inputs["Scale"].default_value = (0.77, 0.77, 1)
    d2 = N(m, "ShaderNodeTexImage", -1000, 800)
    d2.image = diff.image
    L(m, mp2.outputs[0], d2.inputs["Vector"])
    patch = maprange(m, noise(m, tc.outputs["Object"], 0.12, -1000, 1000, detail=2), 0.45, 0.55, 0, 1, -800, 1000)
    base = mixc(m, patch, diff.outputs["Color"], d2.outputs["Color"], -650, 800)
    dark = N(m, "ShaderNodeMix", -400, 700)
    dark.data_type = "RGBA"
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 1.0
    L(m, base, dark.inputs[6])
    cm = N(m, "ShaderNodeCombineColor", -550, 550)
    for k in range(3):
        L(m, macro, cm.inputs[k])
    L(m, cm.outputs[0], dark.inputs[7])
    hsv = N(m, "ShaderNodeHueSaturation", -250, 650)  # the scan is warm daylight stone: cool it toward grey
    hsv.inputs["Saturation"].default_value = 0.45
    L(m, dark.outputs[2], hsv.inputs["Color"])
    col = mixc(m, mathn(m, "MULTIPLY", wet, 0.45, -300, -400), hsv.outputs[0], (0.0, 0.0, 0.0), -300, 300)
    L(m, col, p.inputs["Base Color"])
    rg = maprange(m, rough.outputs["Color"], 0, 1, 0.55, 0.98, -650, 0)
    L(m, mixc(m, wet, rg, (0.04, 0.04, 0.04), -150, 0), p.inputs["Roughness"])
    b = N(m, "ShaderNodeBump", -150, -300)
    b.inputs["Strength"].default_value = 0.5
    b.inputs["Distance"].default_value = 0.04
    L(m, disp.outputs["Color"], b.inputs["Height"])
    L(m, b.outputs[0], p.inputs["Normal"])
    return m


def _uv_plane(name, size, cuts, coll, z):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=cuts, y_segments=cuts, size=size / 2)
    lay = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[lay].uv = (lp.vert.co.x / TILE, lp.vert.co.y / TILE)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = new_object(name, me, coll)
    ob.location.z = z
    return ob


def build_studio(coll_name="Studio"):
    coll = collection(coll_name)
    sc = bpy.context.scene
    fm = floor_material()
    # near ground: displaced cobbles (relief ~0.1 stud) so the stones have a real profile at a low camera
    near = _uv_plane("Ground", 26.0, 104, coll, -0.05)
    near.data.materials.append(fm)
    sub = near.modifiers.new("Sub", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 2
    tx = bpy.data.textures.new("CobbleDisp", "IMAGE")
    tx.image = scan_img("cobblestone_floor_04_disp.jpg", True)
    tx.extension = "REPEAT"
    dp = near.modifiers.new("Disp", "DISPLACE")
    dp.texture = tx
    dp.texture_coords = "UV"
    dp.strength = 0.11
    dp.mid_level = 0.55
    for poly in near.data.polygons:
        poly.use_smooth = True
    # far ground: same material, bump only, slightly lower so the near patch never z-fights it
    far = _uv_plane("GroundFar", 160.0, 8, coll, -0.09)
    far.data.materials.append(fm)

    # world: night HDRI, violet-tinted; lights the metal at full strength, seen dimmer by the camera
    w = bpy.data.worlds.get("Night") or bpy.data.worlds.new("Night")
    sc.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tco = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(150))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(SCAN, "moonlit_golf_2k.hdr"), check_existing=True)
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (0.78, 0.66, 1.0, 1)
    bg_light = nt.nodes.new("ShaderNodeBackground")
    bg_light.inputs["Strength"].default_value = 0.7
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 0.45
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tco.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg_light.inputs["Color"])
    nt.links.new(tint.outputs[2], bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_light.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])

    # violet moon key (front-left, high), warm torch rim (behind right, low), faint cool fill from the camera side
    _light("Moon", "SUN", (-6, -8, 10), (0, 0, 2.5), (0.70, 0.66, 1.0), 1.1, coll=coll)
    _light("Torch", "POINT", (3.2, 3.6, 4.4), (0, 0, 3.0), (1.0, 0.50, 0.20), 900, 0.25, coll)
    _light("RimViolet", "AREA", (-4.5, 5.0, 6.0), (0, 0, 3.4), (0.62, 0.48, 1.0), 450, 3.0, coll)
    _light("Fill", "AREA", (-2.0, -9.0, 4.0), (0, 0, 3.2), (0.55, 0.58, 0.85), 120, 6.0, coll)

    setup_cycles(sc)
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = -0.6
    setup_bloom(sc)
    return coll


def setup_cycles(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev
                break
        except TypeError:
            continue
    cy = sc.cycles
    cy.device = "GPU"
    cy.samples = 256
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.volume_step_rate = 3.0
    cy.volume_max_steps = 256
    cy.use_denoising = True
    cy.denoiser = "OPTIX"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.max_bounces = 12
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 6
    cy.transmission_bounces = 8
    cy.volume_bounces = 2
    cy.transparent_max_bounces = 16
    cy.sample_clamp_indirect = 10
    cy.blur_glossy = 0.5
    cy.caustics_reflective = False
    cy.caustics_refractive = False


def setup_bloom(sc):
    tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
    sc.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")  # before the output node
    rl = tree.nodes.new("CompositorNodeRLayers")
    gl = tree.nodes.new("CompositorNodeGlare")
    out = tree.nodes.new("NodeGroupOutput")
    gl.inputs["Type"].default_value = "Bloom"
    for key, val in (("Threshold", 1.4), ("Strength", 0.45), ("Size", 0.55)):
        if key in gl.inputs:
            gl.inputs[key].default_value = val
    tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
    tree.links.new(gl.outputs["Image"], out.inputs[0])
    sc.render.use_compositing = True


def camera(name, loc, aim, lens=50, coll=None, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 300
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else (V(aim) - V(loc)).length
    ob = new_object(name, cd, coll)
    ob.location = loc
    d = (V(aim) - V(loc)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def render(cam, path, w, h, samples=256):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return path
