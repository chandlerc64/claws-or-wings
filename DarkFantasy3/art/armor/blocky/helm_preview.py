# helm_preview.py - before/after of the Ironbound helm from the GAME GLBs on the blocky R15 body: a close 3/4 under a
# dim violet key + warm rim (Atlas's brief), and a square waist-up frame that is also shown at 150 px (icon size).
#   blender -b --factory-startup --python-exit-code 1 -P helm_preview.py -- <export_dir> <tag>
#       -> renders/_tmp/helm_<tag>_{close,waist}.png
#   py helm_preview.py sheet     (plain python, PIL) -> renders/IronboundHelm_before_after.png
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "..", "avatar_fit", "reference", "r15_blocky_official.json")
TMP = os.path.join(HERE, "renders", "_tmp")
NIGHT = (14 / 255, 11 / 255, 22 / 255)
# shot: (yaw deg from the face, pitch deg, distance, lens, look-at offset from the Head centre (Roblox y), res)
SHOTS = {"close": (35, 4, 4.2, 60, 0.0, (900, 900)),
         "waist": (28, 6, 6.6, 50, -0.85, (900, 900))}
SKY = False        # True: violet sky over a near-black ground (what Roblox's PBR plates mirror), not a flat world
PREFIX = "helm"     # output name prefix; gorget_preview.py reuses render() with its own SHOTS / PREFIX


def render(export_dir, tag):
    import bpy
    from mathutils import Vector as V, Matrix
    body = {p["name"]: p for p in json.load(open(REF))["parts"]}

    def bl(p):  # Roblox (x, y, z) -> Blender (x, -z, y), the glTF importer's mapping
        return V((p[0], -p[2], p[1]))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE"
    w = bpy.data.worlds.new("Night")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*[c ** 2.2 for c in NIGHT], 1)
    bg.inputs["Strength"].default_value = 1.0
    if SKY:     # the camera sees the flat night colour; reflections see sky above the horizon, ground below
        nt = w.node_tree
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], ramp.inputs[0])
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.47, 0.53
        ramp.color_ramp.elements[0].color = (0.004, 0.003, 0.006, 1)          # ground
        ramp.color_ramp.elements[1].color = (0.10, 0.06, 0.22, 1)             # violet night sky
        lp, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (*[c ** 2.2 for c in NIGHT], 1)
        nt.links.new(ramp.outputs["Color"], mix.inputs[1])
        mix.inputs[2].default_value = (*[c ** 2.2 for c in NIGHT], 1)
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(mix.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 2.0
    sc.view_settings.view_transform = "AgX"
    skin = bpy.data.materials.new("Skin")
    skin.use_nodes = True
    p = next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0.75, 0.60, 0.48, 1)     # bright on purpose: any skin leak would show
    for name, b in body.items():
        if name == "HumanoidRootPart":
            continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        sx, sy, sz = b["size"]
        o.scale = (sx, sz, sy)
        o.location = bl(b["pos"])
        o.data.materials.append(skin)
    parts = json.load(open(os.path.join(export_dir, "parts.json")))["meshes"]
    for name, e in parts.items():
        f = os.path.join(export_dir, name + ".glb")
        if not os.path.isfile(f):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o.matrix_world = Matrix.Translation(bl(body[e["part"]]["pos"])) @ o.matrix_world
    head = bl(body["Head"]["pos"])
    # dim violet key from the front-left above, warm rim from behind-right (a torch behind the knight)
    for name, typ, off, col, e, size in (("Key", "AREA", (-4.5, 6.5, 4.5), (0.55, 0.42, 1.0), 900, 5.0),
                                         ("Fill", "AREA", (5.0, 6.0, -1.0), (0.30, 0.26, 0.55), 120, 6.0),
                                         ("Rim", "AREA", (4.0, -5.0, 2.0), (1.0, 0.55, 0.24), 1400, 2.5)):
        ld = bpy.data.lights.new(name, typ)
        ld.color, ld.energy = col, e
        ld.size = size
        o = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(o)
        o.location = head + V(off)
        o.rotation_euler = (head - o.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(TMP, exist_ok=True)
    for shot, (yaw, pitch, dist, lens, dz, res) in SHOTS.items():
        cd.lens = lens
        sc.render.resolution_x, sc.render.resolution_y = res
        look = head + V((0, 0, dz))
        y, pp = math.radians(yaw), math.radians(pitch)
        # the avatar faces Roblox -Z = Blender +Y after the import mapping, so the camera sits on +Y
        cam.location = look + V((math.sin(y) * math.cos(pp), math.cos(y) * math.cos(pp), math.sin(pp))) * dist
        cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(TMP, f"{PREFIX}_{tag}_{shot}.png")
        bpy.ops.render.render(write_still=True)
    print("@@", PREFIX, "preview", tag)


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("arialbd.ttf", 26)
        small = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = small = ImageFont.load_default()
    T, S, I = 600, 150, 150             # tile, icon-size crop, gap
    out = Image.new("RGB", (2 * T + S + 4 * 12, 2 * (T + 44) + 70), (10, 8, 14))
    d = ImageDraw.Draw(out)
    d.text((14, 14), "Ironbound helm: BEFORE (top, shipped pass 3) | AFTER (bottom). Game GLBs, dim violet key + warm rim. "
                     "Right: the waist-up frame at 150 px.", fill=(235, 225, 210), font=small)
    y = 56
    for tag in ("before", "after"):
        d.text((14, y), tag.upper(), fill=(235, 225, 210) if tag == "after" else (160, 150, 140), font=font)
        y += 36
        close = Image.open(os.path.join(TMP, f"helm_{tag}_close.png")).convert("RGB").resize((T, T), Image.LANCZOS)
        waist = Image.open(os.path.join(TMP, f"helm_{tag}_waist.png")).convert("RGB")
        out.paste(close, (12, y))
        out.paste(waist.resize((T, T), Image.LANCZOS), (T + 24, y))
        out.paste(waist.resize((S, S), Image.LANCZOS), (2 * T + 36, y))
        d.text((2 * T + 36, y + S + 6), "150 px", fill=(190, 180, 170), font=small)
        y += T + 8
    out.save(os.path.join(HERE, "renders", "IronboundHelm_before_after.png"), optimize=True)
    for tag in ("before", "after"):
        Image.open(os.path.join(TMP, f"helm_{tag}_waist.png")).convert("RGB").resize((S, S), Image.LANCZOS).save(
            os.path.join(TMP, f"helm_{tag}_150.png"))
    print("sheet ok", out.size)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if args and args[0] == "sheet":
        sheet()
    else:
        render(args[0], args[1])
