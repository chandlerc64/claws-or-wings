"""nightrender.py - Cycles night look for Hollowmere pieces: violet starry sky gradient, cool moonlight from the side
(blue-violet #9EC2FF), warm 2700K lights from every asset light marker (windows, lanterns, hearth, chandeliers),
emissive glass, a ground plane, filmic grading.  Matches WORLD.md section 4."""
import bpy, math, json
from mathutils import Vector, Euler


def setup(samples=96, res=(1600, 1000), exposure=0.6, moon_strength=2.6, moon_elev=32, moon_az=-55, ground=True,
          sky_strength=1.1):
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
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 8.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = exposure
    # sky: violet -> indigo gradient + a sprinkle of stars (noise thresholded), visible to camera
    w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.035, 0.02, 0.09, 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (0.007, 0.004, 0.025, 1)
    e = ramp.color_ramp.elements.new(0.08); e.color = (0.09, 0.03, 0.18, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    noise = nt.nodes.new("ShaderNodeTexVoronoi"); noise.inputs["Scale"].default_value = 260
    stars = nt.nodes.new("ShaderNodeValToRGB")
    stars.color_ramp.elements[0].position = 0.0; stars.color_ramp.elements[0].color = (1, 1, 1, 1)
    stars.color_ramp.elements[1].position = 0.035; stars.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Distance"], stars.inputs["Fac"])
    add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 0.6
    nt.links.new(ramp.outputs["Color"], add.inputs[6]); nt.links.new(stars.outputs["Color"], add.inputs[7])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mixs = nt.nodes.new("ShaderNodeMix"); mixs.data_type = "RGBA"
    nt.links.new(lp.outputs["Is Camera Ray"], mixs.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mixs.inputs[6]); nt.links.new(add.outputs[2], mixs.inputs[7])
    nt.links.new(mixs.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    # moon
    ld = bpy.data.lights.new("Moon", "SUN"); ld.energy = moon_strength; ld.color = (0.62, 0.72, 1.0); ld.angle = math.radians(1.5)
    mo = bpy.data.objects.new("Moon", ld); sc.collection.objects.link(mo)
    mo.rotation_euler = Euler((math.radians(90 - moon_elev), 0, math.radians(moon_az)))
    if ground:
        me = bpy.data.meshes.new("Ground")
        S = 400
        me.from_pydata([(-S, -S, -0.02), (S, -S, -0.02), (S, S, -0.02), (-S, S, -0.02)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new("Ground", me); sc.collection.objects.link(g)
        m = bpy.data.materials.new("GroundMat"); m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.03, 0.035, 0.03, 1); b.inputs["Roughness"].default_value = 0.95
        me.materials.append(m)
    return sc


def add_asset_lights(root, scale=1.0, colour=None):
    for L in json.loads(root.get("lights", "[]")):
        if L["w"] <= 0:
            continue
        ld = bpy.data.lights.new("L", "POINT")
        ld.energy = L["w"] * scale
        ld.color = colour or L["c"]
        ld.shadow_soft_size = L["r"]
        o = bpy.data.objects.new("L", ld); bpy.context.scene.collection.objects.link(o)
        o.location = L["p"]


def camera(loc, target, lens=35, name="Cam"):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 3000; cd.clip_start = 0.1
    co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
