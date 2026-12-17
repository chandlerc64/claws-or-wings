# coverage.py - does a set really replace the body parts the game hides? (AvatarConfig.HideUnderArmour)
#   blender -b <Set>.blend --python-exit-code 1 -P ../kit/coverage.py -- <Set> <out_prefix>
# For each view it renders two flat masks: the HIDDEN body parts alone, and the set's pieces alone. A gap inside the set's
# outline (its mask closed by a small disc) over the hidden body is a see-through hole in game. It also renders the
# body parts in flat red over the set, so any box corner that still pokes out of a piece shows. Writes
# <out_prefix>_coverage.png (holes in magenta over the set) and prints the hole share per view; exit code 1 when any
# view has holes over GATE of the body silhouette. Measured run 887: Ironbound 0.54 %, Wizard 0.15 % - all of it margins in
# concave junctions (the hidden hand box was bulkier than the gauntlet beside the hip), checked by eye.
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from armour_set import hidden_parts
from qkit import R15, body_mesh

ARGS = sys.argv[sys.argv.index("--") + 1:]
SET, OUT = ARGS[0], os.path.abspath(ARGS[1])  # absolute: Blender resolves a relative render path differently from os
VIEWS = (("front", (0, -40, 3.4)), ("back", (0, 40, 3.4)), ("side", (40, 0, 3.4)), ("side2", (-40, 0, 3.4)), ("q34", (24, -30, 8)), ("q34b", (-24, 30, 8)))
RES = (360, 440)
GATE = 0.01      # share of the hidden body silhouette
sc = bpy.context.scene
hidden = hidden_parts(SET)

# the hidden body parts as their own objects (the set's .blend only holds the visible ones)
for name in hidden:
    if "body_" + name in bpy.data.objects: continue
    v, fs = body_mesh(name); me = bpy.data.meshes.new("hid_" + name)
    me.from_pydata([tuple(p) for p in v], [], [list(reversed(f)) for f in fs]); me.update()
    o = bpy.data.objects.new("hid_" + name, me); sc.collection.objects.link(o)
pieces = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("body_", "hid_")) and not o.hide_render]
hid = [o for o in bpy.data.objects if o.name.startswith("hid_")]
vis = [o for o in bpy.data.objects if o.name.startswith("body_")]

sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "FLAT"; sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_object_outline = False; sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
cam_data = bpy.data.cameras.new("cov"); cam_data.type = "ORTHO"; cam_data.ortho_scale = 7.6
cam = bpy.data.objects.new("cov", cam_data); sc.collection.objects.link(cam); sc.camera = cam


def render(show, color, path):
    for o in pieces + hid + vis:
        o.hide_render = o not in show
        o.color = color.get(o.name, (1, 1, 1, 1)) if isinstance(color, dict) else color
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path); a = np.array(img.pixels[:], np.float32).reshape(RES[1], RES[0], 4); bpy.data.images.remove(img); return a


def _disc(m, r, grow):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                s = np.roll(np.roll(m, dy, 0), dx, 1); out = (out | s) if grow else (out & s)
    return out


def close(m, r):
    """morphological closing: grow then shrink by a disc of r px"""
    return _disc(_disc(m, r, True), r, False)


def look(loc):
    from mathutils import Vector
    cam.location = loc; d = Vector((0, 0, 3.4)) - Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


tmp = OUT + "_tmp.png"; rows = []; worst = 0.0
for view, loc in VIEWS:
    look(loc)
    body = render(hid, (1, 1, 1, 1), tmp)[..., 3] > 0.5
    cover = render(pieces, (1, 1, 1, 1), tmp)[..., 3] > 0.5
    shown = render(pieces + vis, {**{o.name: (0.32, 0.30, 0.34, 1) for o in pieces}, **{o.name: (1, 0, 0, 1) for o in vis}}, tmp)
    # a hole = a gap INSIDE the set's outline where the hidden body used to show: the set's mask closed by a 0.13 stud disc
    # (fills gaps between pieces, adds nothing past the outline), minus the mask, within the hidden body. The hidden box
    # standing past a slimmer piece's outline (helm, hood, boot corners) shows nothing in game and is not counted.
    holes = body & close(cover, 7) & ~cover
    share = holes.sum() / max(body.sum(), 1); worst = max(worst, share)
    print("COVERAGE %-6s holes %.3f %% of the hidden body (%d px)" % (view, 100 * share, holes.sum()))
    rgb = shown[..., :3] * shown[..., 3:4] + np.array((0.10, 0.08, 0.12)) * (1 - shown[..., 3:4])
    rgb[holes] = (1, 0, 1); rows.append(rgb)
os.remove(tmp)
sheet = np.concatenate(rows, 1)
img = bpy.data.images.new("cov_sheet", sheet.shape[1], sheet.shape[0]); img.pixels.foreach_set(np.concatenate([sheet, np.ones(sheet.shape[:2] + (1,))], 2).astype(np.float32).ravel())
img.filepath_raw = OUT + "_coverage.png"; img.file_format = "PNG"; img.save()
print("COVERAGE worst %.3f %% -> %s" % (100 * worst, OUT + "_coverage.png"))
sys.exit(1 if worst > GATE else 0)
