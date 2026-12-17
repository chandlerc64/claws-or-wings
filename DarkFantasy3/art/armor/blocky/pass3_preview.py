# pass3_preview.py - before/after look of the class armour on the plain blocky R15 body, from the GAME GLBs (exactly
# what Roblox gets: baked maps, no procedural shaders), over the DF3 night palette (violet key, teal moon rim, one
# faint warm accent; ART_DIRECTION 7b).
#   blender -b --factory-startup --python-exit-code 1 -P pass3_preview.py -- <Set> <export_dir> <tag>
#       -> renders/_tmp/p3_<Set>_<tag>_{front,3q,far}.png
#   py pass3_preview.py sheet      (plain python, PIL) -> renders/ArmorPass3_<Set>.png + ArmorPass3_all.png
# 'far' is the read at a glance: the whole avatar from ~10 studs at a game-camera height.
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "..", "avatar_fit", "reference", "r15_blocky_official.json")
TMP = os.path.join(HERE, "renders", "_tmp")
SETS = ("Ironbound", "Wizard", "Rogue")
SHOTS = (("front", 0, 6, 11.0, 50), ("3q", 38, 10, 11.0, 50), ("far", 25, 14, 10.0, 30))
NIGHT = (20 / 255, 16 / 255, 30 / 255)


def render(set_name, export_dir, tag):
    import bpy
    import numpy as np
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
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 720, 900
    skin = bpy.data.materials.new("Skin")
    skin.use_nodes = True
    p = next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0.75, 0.60, 0.48, 1)
    p.inputs["Roughness"].default_value = 0.6
    for name, b in body.items():
        if name == "HumanoidRootPart":
            continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        sx, sy, sz = b["size"]
        o.scale = (sx, sz, sy)
        o.location = bl(b["pos"])
        o.data.materials.append(skin)
    # ground: dark wet stone value, so the feet sit on something
    bpy.ops.mesh.primitive_plane_add(size=40, location=bl(body["LeftFoot"]["pos"]) - V((0, 0, body["LeftFoot"]["size"][1] / 2)))
    g = bpy.data.materials.new("Ground")
    g.use_nodes = True
    gp = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gp.inputs["Base Color"].default_value = (0.018, 0.016, 0.022, 1)
    gp.inputs["Roughness"].default_value = 0.45
    bpy.context.object.data.materials.append(g)
    parts = json.load(open(os.path.join(export_dir, "parts.json")))["meshes"]
    n_tris = 0
    for name, e in parts.items():
        f = os.path.join(export_dir, name + ".glb")
        if not os.path.isfile(f):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o.matrix_world = Matrix.Translation(bl(body[e["part"]]["pos"])) @ o.matrix_world
                n_tris += sum(len(pp.vertices) - 2 for pp in o.data.polygons)
    look = V((0, 0, 3.0))
    # DF3 night: violet key from above-front-left, teal moon rim from behind-right, a faint warm fill low
    for name, typ, loc, col, e, size in (("Key", "AREA", (-6.0, -9.0, 9.0), (0.62, 0.48, 1.0), 3200, 6.0),
                                         ("Rim", "AREA", (7.0, 8.0, 6.5), (0.45, 0.85, 1.0), 2600, 5.0),
                                         ("Warm", "POINT", (3.5, -5.0, 1.2), (1.0, 0.55, 0.25), 260, 0.3)):
        ld = bpy.data.lights.new(name, typ)
        ld.color, ld.energy = col, e
        if typ == "AREA":
            ld.size = size
        o = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (look - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(TMP, exist_ok=True)
    for shot, yaw, pitch, dist, lens in SHOTS:
        cd.lens = lens
        y, pp = math.radians(yaw), math.radians(pitch)
        # the avatar faces Roblox -Z = Blender +Y after the glTF import mapping, so the camera sits on +Y
        cam.location = look + V((math.sin(y) * math.cos(pp), math.cos(y) * math.cos(pp), math.sin(pp))) * dist
        cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(TMP, f"p3_{set_name}_{tag}_{shot}.png")
        bpy.ops.render.render(write_still=True)
    print("@@", set_name, tag, "tris", n_tris)


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("arial.ttf", 30)
        small = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = small = ImageFont.load_default()
    rows = []
    for s in SETS:
        tiles = []
        for shot in ("front", "3q", "far"):
            for tag in ("before", "after"):
                im = Image.open(os.path.join(TMP, f"p3_{s}_{tag}_{shot}.png")).convert("RGB").resize((432, 540))
                d = ImageDraw.Draw(im)
                d.rectangle((0, 0, 432, 40), fill=(10, 8, 14))
                d.text((12, 6), f"{s}  {tag.upper()}  {shot}", fill=(235, 225, 210) if tag == "after" else (150, 140, 130), font=small)
                tiles.append(im)
        row = Image.new("RGB", (432 * 6, 540), (0, 0, 0))
        for i, t in enumerate(tiles):
            row.paste(t, (i * 432, 0))
        row.save(os.path.join(HERE, "renders", f"ArmorPass3_{s}.png"), optimize=True)
        rows.append(row)
    out = Image.new("RGB", (432 * 6, 540 * len(rows) + 60), (10, 8, 14))
    d = ImageDraw.Draw(out)
    d.text((16, 14), "DF3 class armour pass 3: before | after (game GLBs, night palette)", fill=(235, 225, 210), font=font)
    for i, r in enumerate(rows):
        out.paste(r, (0, 60 + i * 540))
    out.save(os.path.join(HERE, "renders", "ArmorPass3_all.jpg"), quality=90)
    print("sheet ok")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if args and args[0] == "sheet":
        sheet()
    else:
        render(args[0], args[1], args[2])
