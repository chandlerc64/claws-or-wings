# studio.py - night studio for armour turnarounds: violet moonlight key, violet/magenta rims, a low warm lantern fill,
# dark wet flagstone floor, indigo backdrop, bloom on the emissives. Eevee with ray tracing.
import math, os
import bpy
from mathutils import Vector as V
from armor_lib import new_mat, principled, N, L, noise, maprange, mixc, attr, mathn, new_object, collection


def _light(name, kind, loc, aim, colour, energy, size=1.0, coll=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = colour
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
        ld.shape = "DISK"
    if kind == "SUN":
        ld.angle = math.radians(1.2)
    ob = new_object(name, ld, coll)
    ob.location = loc
    d = (V(aim) - V(loc)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def floor_material():
    m = new_mat("Studio_Floor")
    p = principled(m)
    tc = N(m, "ShaderNodeTexCoord", -1200, 0)
    vor = N(m, "ShaderNodeTexVoronoi", -900, 200)
    L(m, tc.outputs["Object"], vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 0.9
    vor.feature = "DISTANCE_TO_EDGE"
    n1 = noise(m, tc.outputs["Object"], 2.5, -900, -100, detail=6)
    joint = maprange(m, vor.outputs["Distance"], 0.0, 0.04, 0, 1, -650, 200)
    stone = mixc(m, maprange(m, n1, 0.3, 0.7, 0, 1, -650, 0), (0.018, 0.017, 0.02), (0.045, 0.043, 0.05), -400, 0)
    col = mixc(m, joint, (0.01, 0.01, 0.012), stone, -200, 100)
    L(m, col, p.inputs["Base Color"])
    wet = maprange(m, noise(m, tc.outputs["Object"], 0.6, -900, -350, detail=2), 0.45, 0.65, 0.85, 0.5, -650, -300)
    L(m, wet, p.inputs["Roughness"])
    b = N(m, "ShaderNodeBump", -200, -300)
    b.inputs["Strength"].default_value = 0.4
    L(m, mathn(m, "ADD", joint, mathn(m, "MULTIPLY", n1, 0.3, -400, -450), -300, -450), b.inputs["Height"])
    L(m, b.outputs[0], p.inputs["Normal"])
    return m


def backdrop_material():
    m = new_mat("Studio_Backdrop")
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = N(m, "ShaderNodeOutputMaterial", 400, 0)
    em = N(m, "ShaderNodeEmission", 200, 0)
    tc = N(m, "ShaderNodeTexCoord", -800, 0)
    sep = N(m, "ShaderNodeSeparateXYZ", -600, 0)
    L(m, tc.outputs["Object"], sep.inputs[0])
    grad = maprange(m, sep.outputs["Z"], -20.0, 0.0, 0, 1, -400, 0)
    n1 = noise(m, tc.outputs["Object"], 0.35, -600, -250, detail=3)
    col = mixc(m, grad, (0.030, 0.018, 0.060), (0.006, 0.004, 0.018), -200, 0)
    col = mixc(m, maprange(m, n1, 0.45, 0.7, 0, 0.35, -400, -250), col, (0.10, 0.05, 0.16), 0, 0)
    L(m, col, em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    L(m, em.outputs[0], out.inputs["Surface"])
    return m


def build_studio(coll_name="Studio"):
    coll = collection(coll_name)
    sc = bpy.context.scene
    # floor disc + cyclorama wall
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=40, fill_type="NGON", location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = "Floor"
    fl.data.materials.append(floor_material())
    for c in fl.users_collection:
        c.objects.unlink(fl)
    coll.objects.link(fl)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=32, depth=40, location=(0, 0, 20), end_fill_type="NOTHING")
    wall = bpy.context.active_object
    wall.name = "Backdrop"
    wall.data.materials.append(backdrop_material())
    for p in wall.data.polygons:
        p.use_smooth = True
    wall.visible_shadow = False
    for c in wall.users_collection:
        c.objects.unlink(wall)
    coll.objects.link(wall)
    # world: deep indigo night
    w = bpy.data.worlds.get("Night") or bpy.data.worlds.new("Night")
    sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.010, 0.008, 0.026, 1)
    bg.inputs["Strength"].default_value = 1.0
    # moon key (cool violet-blue), violet rims, cool lantern + fill. Calibrated on the skin: albedo 0.5 reads mid, not white
    _light("Moon", "SUN", (-6, -8, 10), (0, 0, 2.5), (0.66, 0.72, 1.0), 1.3, coll=coll)
    _light("RimL", "AREA", (4.5, 5.5, 6.5), (0, 0, 3.4), (0.62, 0.56, 1.0), 1300, 3.0, coll)
    _light("RimR", "AREA", (-5.0, 5.0, 5.0), (0, 0, 3.0), (0.70, 0.55, 1.0), 750, 3.0, coll)
    _light("Lantern", "AREA", (5.5, -6.0, 2.2), (0, 0, 2.8), (0.80, 0.78, 1.0), 260, 2.0, coll)
    _light("Fill", "AREA", (-2.0, -9.0, 4.0), (0, 0, 3.2), (0.45, 0.50, 0.85), 260, 6.0, coll)
    # render settings
    sc.render.engine = "BLENDER_EEVEE"
    ee = sc.eevee
    ee.taa_render_samples = 64
    try:
        ee.use_raytracing = True
        ee.ray_tracing_options.resolution_scale = "2"
        ee.use_shadows = True
        ee.fast_gi_method = "GLOBAL_ILLUMINATION"
    except Exception as e:
        print("raytrace settings:", e)
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = -0.2
    setup_bloom(sc)
    return coll


def setup_bloom(sc):
    try:
        tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
        sc.compositing_node_group = tree
        tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = tree.nodes.new("CompositorNodeRLayers")
        gl = tree.nodes.new("CompositorNodeGlare")
        out = tree.nodes.new("NodeGroupOutput")
        print("glare inputs", [s.name for s in gl.inputs], "out inputs", [s.name for s in out.inputs])
        for val in ("Bloom", "BLOOM", "Fog Glow", "FOG_GLOW"):
            try:
                gl.inputs["Type"].default_value = val
                break
            except Exception:
                continue
        for key, val in (("Threshold", 1.2), ("Strength", 0.55), ("Size", 0.6)):
            if key in gl.inputs:
                gl.inputs[key].default_value = val
        tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
        tree.links.new(gl.outputs["Image"], out.inputs[0])
        sc.render.use_compositing = True
        print("bloom links", len(tree.links))
    except Exception as e:
        print("bloom setup failed:", e)


def camera(name, loc, aim, lens=50, coll=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 200
    ob = new_object(name, cd, coll)
    ob.location = loc
    d = (V(aim) - V(loc)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def render(cam, path, w, h, samples=64):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = samples
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return path
