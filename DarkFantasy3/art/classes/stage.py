# stage.py - photoreal night stage for the class turnarounds (Cycles): scanned wet flagstones with moss in the joints,
# a weathered stone wall behind with an iron torch sconce (the warm 2700K practical), cool moon key from high left,
# a violet night world, thin ground mist. Palette from ART_DIRECTION.md section 5.
import math, os
import bpy
from mathutils import Vector as V
import armor_lib as AL
import classlib as CL


def _light(name, kind, loc, aim, colour, energy, size=1.0, coll=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = colour
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
        ld.shape = "DISK"
    if kind == "SUN":
        ld.angle = math.radians(0.8)
    if kind == "POINT":
        ld.shadow_soft_size = size
    ob = AL.new_object(name, ld, coll)
    ob.location = loc
    ob.rotation_euler = (V(aim) - V(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    return ob


def plane(name, size, loc, rot, mat, coll, sub=0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    me = ob.data
    for p in me.polygons:
        for li in p.loop_indices:
            pass
    # world-scale UVs
    CL.cube_uv(ob, 1.0)
    ob.data.materials.append(mat)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)
    AL.store_rest(ob)
    return ob


def build_stage(coll_name="Stage"):
    coll = AL.collection(coll_name)
    sc = bpy.context.scene
    floor = CL.mat_scan("ST_Floor", "cobblestone_floor_13", 0.22, tint=(0.70, 0.74, 0.80), hsv=(0.5, 0.45, 0.55),
                        rough_add=-0.12, normal=1.0, grime=0.0)
    wall = CL.mat_scan("ST_Wall", "castle_wall_slates", 0.12, tint=(0.62, 0.66, 0.74), hsv=(0.5, 0.5, 0.5),
                       normal=1.0, grime=0.0)
    plane("Floor", (60, 60), (0, 0, 0), (0, 0, 0), floor, coll)
    plane("Wall", (40, 22), (0, 13.0, 11), (math.radians(90), 0, 0), wall, coll)
    # torch sconce on the wall, camera-left behind the figure
    bm = __import__("bmesh").new()
    tp = V((-4.2, 12.8, 5.2))
    CL.tube(bm, [tp + V((0, 0.2, -0.6)), tp + V((0, -0.1, 0.0))], 0.06, 8, 0)
    AL.lathe(bm, tp + V((0, -0.1, -0.05)), V((0, 0, 1)), [(0.05, 0), (0.16, 0.18), (0.18, 0.24)], seg=12)
    iron = AL.mat_metal("ST_Iron", (0.04, 0.04, 0.04), (0.2, 0.2, 0.2), 0.6, 0.35, rust=(0.2, 0.08, 0.03))
    s = CL.bm_finish("Sconce", bm, coll, [iron])
    AL.finish(s, subd=0)
    flame = AL.mat_glow("ST_Flame", (1.0, 0.45, 0.12), 25.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=tp + V((0, -0.1, 0.32)))
    fo = bpy.context.active_object
    fo.scale = (1, 1, 1.9)
    fo.data.materials.append(flame)
    fo.visible_shadow = False
    for c in fo.users_collection:
        c.objects.unlink(fo)
    coll.objects.link(fo)
    _light("Torch", "POINT", tp + V((0, -0.35, 0.35)), (0, 0, 3), (1.0, 0.56, 0.24), 1400, 0.25, coll)
    # warm rim from the torch side, cool moon key, faint violet fill
    _light("Moon", "SUN", (9, -2.5, 14), (0, 0, 2.5), (0.62, 0.76, 1.0), 2.6, coll=coll)
    _light("MoonRim", "AREA", (5.0, 7.0, 10.0), (0, 0, 3.6), (0.62, 0.74, 1.0), 300, 2.5, coll)
    _light("Fill", "AREA", (-3.0, -10.0, 4.0), (0, 0, 3.2), (0.40, 0.34, 0.75), 70, 8.0, coll)
    w = bpy.data.worlds.get("Night") or bpy.data.worlds.new("Night")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.012, 0.008, 0.030, 1)
    bg.inputs["Strength"].default_value = 1.0
    # ground mist: a thin volume slab
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.6))
    mist = bpy.context.active_object
    mist.name = "Mist"
    mist.scale = (40, 40, 1.2)
    mm = AL.new_mat("ST_Mist")
    nt = mm.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.55, 0.55, 0.75, 1)
    vol.inputs["Density"].default_value = 0.018
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    mist.data.materials.append(mm)
    for c in mist.users_collection:
        c.objects.unlink(mist)
    coll.objects.link(mist)
    # Cycles
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "GPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
    except Exception as e:
        print("gpu:", e)
    cy.use_denoising = True
    cy.max_bounces = 8
    cy.volume_bounces = 0
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.35
    return coll


def render(cam, path, w, h, samples=128):
    sc = bpy.context.scene
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception as e:
        print("gpu:", e)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return path
