# bake_maps.py - high -> low Cycles bake for package.py (stand-in for the blender-texture-baking skill helper,
# which isn't on every PC). Same call and return shape:
#   run(low=name, high=[names], maps=[...], res, samples, margin_px, extrusion, out, name) -> {"maps": {kind: path}}
# Files: <out>/T_<name>_{BC,R,M,N,AO}.png. Normal = tangent space, OpenGL (Blender's default, +Y up).
# Metalness has no Cycles bake type: each high material's Metallic input is routed to an Emission shader and baked
# as EMIT, then the material is put back.
import os
import bpy

KEY = {"basecolor": "BC", "roughness": "R", "metallic": "M", "normal": "N", "ao": "AO"}


def _target(low, img):
    mat = low.data.materials[0]
    mat.use_nodes = True
    nt = mat.node_tree
    n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
    n.name = "BakeTarget"
    n.image = img
    nt.nodes.active = n
    return n


def _metal_to_emit(mats):
    saved = []
    for m in mats:
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out or not bsdf:
            continue
        surf = out.inputs["Surface"]
        prev = surf.links[0].from_socket if surf.links else None
        em = nt.nodes.new("ShaderNodeEmission")
        mi = bsdf.inputs["Metallic"]
        if mi.links:
            nt.links.new(mi.links[0].from_socket, em.inputs["Color"])
        else:
            v = mi.default_value
            em.inputs["Color"].default_value = (v, v, v, 1)
        nt.links.new(em.outputs["Emission"], surf)
        saved.append((nt, surf, prev, em))
    return saved


def _restore(saved):
    for nt, surf, prev, em in saved:
        nt.nodes.remove(em)
        if prev:
            nt.links.new(prev, surf)


def run(low, high, maps, res=1024, samples=16, margin_px=8, extrusion=0.03, out=".", name="Item"):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    lo = bpy.data.objects[low]
    hi = [bpy.data.objects[h] for h in high]
    for o in sc.objects:
        o.select_set(False)
    for o in hi + [lo]:
        o.hide_set(False)
        o.hide_render = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = lo
    os.makedirs(out, exist_ok=True)
    paths = {}
    for kind in maps:
        data = kind != "basecolor"
        img = bpy.data.images.new(f"T_{name}_{KEY[kind]}", res, res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        _target(lo, img)
        kw = dict(use_selected_to_active=True, cage_extrusion=extrusion, margin=margin_px, use_clear=True)
        saved = []
        if kind == "basecolor":
            kw.update(type="DIFFUSE", pass_filter={"COLOR"})
        elif kind == "roughness":
            kw.update(type="ROUGHNESS")
        elif kind == "normal":
            kw.update(type="NORMAL", normal_space="TANGENT")
        elif kind == "ao":
            kw.update(type="AO")
        elif kind == "metallic":
            saved = _metal_to_emit({s.material for o in hi for s in o.material_slots})
            kw.update(type="EMIT")
        try:
            bpy.ops.object.bake(**kw)
        finally:
            _restore(saved)
        p = os.path.join(out, f"T_{name}_{KEY[kind]}.png")
        img.filepath_raw = p
        img.file_format = "PNG"
        img.save()
        paths[kind] = p
        print("[bake]", name, kind, p)
    lo.data.materials[0].node_tree.nodes.remove(lo.data.materials[0].node_tree.nodes["BakeTarget"])
    return {"maps": paths}
