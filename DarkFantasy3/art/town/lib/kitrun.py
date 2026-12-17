"""kitrun.py - shared build / validate / export / night-render loop for a list of kit pieces (town kit, gothic kit).

  run(pieces, out_dir, ren_dir, blend_name, only=None, render=True, samples=160, stack=None)
pieces: functions fn(A) -> dict(about=...) that build into an hm.Asset.
stack: {cap_piece_name: (base_piece_name, z)} renders a cap on top of its base (e.g. Cap_Spire on Tower_Round).
Every render: cold night-blue sky (ART_DIRECTION v2 7b), moon key, wet cobbles + dirt, hills, light mist, the
piece's own warm practicals, and a 5.8-stud hooded scale figure beside it.
"""
import os, math, json, time
import bpy
from mathutils import Vector
import hm, kit
import nightrender as NR

ROBLOX_NOTE = ("Import FBX with units = studs; each MeshPart gets the SurfaceAppearance named by its material suffix "
               "(see materials.json); set CanCollide off on visual meshes and add the collider boxes; lights -> PointLights.")


def bbox(objs):
    mn = Vector((1e9, 1e9, 1e9)); mx = -mn
    for o in objs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
    return mn, mx


def validate(name, objs):
    import numpy as np
    errs = []
    for o in objs:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if t > hm.TRI_LIMIT:
            errs.append(f"{o.name}: {t} tris > {hm.TRI_LIMIT}")
        mn, mx = bbox([o])
        if max(mx - mn) > 2048:
            errs.append(f"{o.name}: {max(mx - mn):.0f} studs > 2048")
        uv = o.data.uv_layers.active
        if uv is None:
            errs.append(f"{o.name}: no UVs")
        else:
            a = np.zeros(len(o.data.loops) * 2); uv.data.foreach_get("uv", a)
            if np.isnan(a).any():
                errs.append(f"{o.name}: NaN UV")
        if any(math.isnan(c) for v in o.data.vertices for c in v.co):
            errs.append(f"{o.name}: NaN vertex")
    if errs:
        raise SystemExit("VALIDATION FAILED " + name + ": " + "; ".join(errs))


def scale_figure():
    """5.8-stud hooded, cloaked traveller silhouette - scale reference only."""
    A = hm.Asset("ScaleFigure")
    A.lathe("Soot", [(0.01, 0), (1.05, 0.05), (0.95, 1.5), (0.8, 3.2), (0.72, 4.3), (0.55, 4.7), (0.52, 5.2), (0.38, 5.65), (0.01, 5.8)],
            segs=24, lean=(0.06, 0.0))
    root, objs = A.finish()
    return root


def night_set(samples, res=(900, 700), exposure=0.7):
    NR.setup(samples=samples, res=res, exposure=exposure, moon_strength=2.4, sky_strength=0.10)
    bpy.data.objects['Moon'].rotation_euler = (math.radians(58), 0, math.radians(-35))
    NR.street(kit.cobble_tile, -500, 500, -500, 500, cobble_rects=[(-24.0, -40.0, 4, 2)], seed=300)
    NR.wet()
    NR.hills()
    NR.haze((-500, -500, -1), (500, 500, 70), density=0.0012, colour=(0.56, 0.64, 0.78), anisotropy=0.3, name="Mist")
    NR.no_card_shadows()


def run(pieces, out_dir, ren_dir, blend_name, only=None, render=True, samples=160, stack=None, start_seed=1, skip=()):
    os.makedirs(out_dir, exist_ok=True); os.makedirs(ren_dir, exist_ok=True)
    stack = stack or {}
    t0 = time.time()
    built = {}
    for i, fn in enumerate(pieces):
        A = hm.Asset(fn.__name__, seed=start_seed + i)
        info = fn(A)
        coll = bpy.data.collections.new(fn.__name__); bpy.context.scene.collection.children.link(coll)
        root, objs = A.finish(coll)
        validate(fn.__name__, objs)
        mats, tot = A.report()
        mn, mx = bbox(objs)
        meta = dict(piece=fn.__name__, about=info["about"], tris_total=tot,
                    meshparts={o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs},
                    size_studs=[round(mx.x - mn.x, 2), round(mx.y - mn.y, 2), round(mx.z - mn.z, 2)],
                    colliders=hm.roblox_colliders(root), lights=hm.roblox_lights(root), roblox=ROBLOX_NOTE)
        hm.export_fbx(root, os.path.join(out_dir, fn.__name__ + ".fbx"))
        json.dump(meta, open(os.path.join(out_dir, fn.__name__ + ".json"), "w"), indent=1)
        built[fn.__name__] = (root, objs, coll, mn, mx)
        print(f"PIECE {fn.__name__}: {tot} tris, size {meta['size_studs']}, parts {len(objs)}, "
              f"max part {max(meta['meshparts'].values())}")
    hm.save_blend(os.path.join(out_dir, blend_name))
    print("built + exported in", round(time.time() - t0, 1), "s")
    if not render:
        return built
    night_set(samples)
    person = scale_figure()
    for name, (root, objs, coll, mn, mx) in built.items():
        if (only and name not in only) or name in skip:
            continue
        base = built.get(stack[name][0]) if name in stack else None
        zoff = stack[name][1] if name in stack else 0.0
        for n2, (r2, o2, c2, *_) in built.items():
            c2.hide_render = not (c2 is coll or (base and c2 is base[2]))
        root.location.z = zoff
        if base:
            mn = Vector((min(mn.x, base[3].x), min(mn.y, base[3].y), 0.0))
            mx = Vector((max(mx.x, base[4].x), max(mx.y, base[4].y), mx.z + zoff))
        for o in [o for o in bpy.context.scene.objects if (o.name.startswith("L") and o.type == "LIGHT") or o.name.startswith("MoonDisc")]:
            bpy.data.objects.remove(o)
        NR.add_asset_lights(root, scale=3.0)
        if base:
            NR.add_asset_lights(base[0], scale=3.0)
        c = (mn + mx) / 2; size = max((mx - mn).length, 9.0)
        person.location = (mx.x + 1.8, (mn.y + mx.y) / 2, 0)
        cam = NR.camera(c + Vector((size * 0.75, -size * 1.35, size * 0.36)), c + Vector((0, 0, size * 0.06)), lens=40)
        NR.moon_in_view(cam, right=0.62, up=0.62, size_deg=3.6)
        NR.render(os.path.join(ren_dir, name + ".png"))
        root.location.z = 0.0
    return built
