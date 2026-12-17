"""build_kit.py - builds every Hollowmere kit piece, validates it, exports Roblox-ready FBX + metadata, renders it
at night.  Run headless:
  blender -b --factory-startup --python-exit-code 1 -P build_kit.py            (all pieces + renders)
  blender ... -P build_kit.py -- norender                                        (export only)
Outputs: kit/<Piece>.fbx, kit/<Piece>.json (tris per MeshPart, colliders + lights in Roblox space), kit/Kit.blend,
renders/kit/<Piece>.png and renders/kit/KitSheet.png.
"""
import sys, os, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit, props
import nightrender as NR
from kit import M

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(HERE, "kit"); REN = os.path.join(HERE, "renders", "kit")
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)

PIECES = []


def piece(fn):
    PIECES.append(fn); return fn


T = 2.0
WL, WH = 16.0, 14.0           # wall module: 16 long, 14 high (ground storey)


@piece
def Wall_Plain(A):
    kit.stone_wall(A, WL, WH, T, [], inner="stone", seed=101)
    return dict(about="fieldstone wall module 16 x 14 x 2, stone both faces, moss joints")


@piece
def Wall_Window(A):
    o = dict(x=5.5, w=5.0, z=3.2, h=7.0, arch=True, sill=True)
    kit.stone_wall(A, WL, WH, T, [o], inner="stone", seed=102)
    kit.window(A, o, T, seed=3)
    return dict(about="wall module with an arched mullioned window (WindowGlow glass is its own MeshPart)")


@piece
def Wall_Door(A):
    o = dict(x=5.25, w=5.5, z=0.0, h=9.5, arch=True, threshold=True)
    kit.stone_wall(A, WL, WH, T, [o], inner="stone", seed=103)
    return dict(about="wall module with an arched doorway 5.5 wide x 9.5 high (door leaf is Door_Arched)")


@piece
def Wall_Corner(A):
    # outside corner at the origin: wall 1 runs +X (outer face y=0), wall 2 runs +Y (outer face x=0).
    # Only wall 1 carries the quoins; they are through-stones, so their ends show on wall 2's face (the wrap).
    kit.stone_wall(A, 10.0, WH, T, [], inner="stone", seed=104, ends=(True, False))
    A.push(M((0, 10.0, 0), rz=-math.pi / 2))
    kit.stone_wall(A, 10.0 - T, WH, T, [], inner="stone", seed=105)
    A.pop()
    return dict(about="outside corner: two walls at 90 deg, quoin stones wrap the corner")


@piece
def Timber_Storey(A):
    kit.timber_storey(A, WL, 12.0, 1.2, [], seed=106)
    return dict(about="timber-frame upper storey module 16 x 12: oak frame proud of plaster infill, braces")


@piece
def Timber_Storey_Window(A):
    o = dict(x=5.5, w=5.0, z=3.0, h=5.5, arch=False)
    kit.timber_storey(A, WL, 12.0, 1.2, [o], seed=107)
    kit.window(A, o, 1.2, seed=4, depth_in=0.5, shutters=True)
    return dict(about="timber storey with a square mullioned window and plank shutters")


def gable_ends(A, L, W, rz, window_o):
    """timbered gable triangles at both ends (x=0 facing -X, x=L facing +X) of a roof over x 0..L, y 0..W."""
    A.push(M((0, W, 0), rz=-math.pi / 2))
    kit.gable_end(A, W, 0.0, rz, T=1.0, window_o=window_o)
    A.pop()
    A.push(M((L, 0, 0), rz=math.pi / 2))
    kit.gable_end(A, W, 0.0, rz, T=1.0, window_o=None)
    A.pop()


@piece
def Roof_Terracotta(A):
    rz = kit.gable_roof(A, 16.0, 16.0, 0.0, pitch_deg=52, mat="TerracottaAtlas", seed=108, sag=0.5)
    gable_ends(A, 16.0, 16.0, rz, dict(x=6.0, w=4.0, z=2.5, h=5.0, arch=True))
    return dict(about="steep crooked gable roof module 16 x 16 span, terracotta shingles, gable end with window")


@piece
def Roof_Slate(A):
    rz = kit.gable_roof(A, 16.0, 16.0, 0.0, pitch_deg=56, mat="SlateAtlas", seed=109, sag=0.7)
    gable_ends(A, 16.0, 16.0, rz, None)
    return dict(about="steep slate gable roof module 16 x 16")


@piece
def Dormer(A):
    kit.dormer(A, 3.0, w=6.0, h=6.0, mat="TerracottaAtlas", seed=110)
    return dict(about="gabled dormer with window; sink its back into a roof slope")


@piece
def Chimney(A):
    kit.chimney(A, 0.0, 0.0, 0.0, 9.0, seed=111)
    return dict(about="fieldstone chimney stack 3.4 x 3 x 9 with cap course and pots; base sinks into the roof")


@piece
def Door_Arched(A):
    kit.door_leaf(A, 0.0, 5.5, 0.0, 9.5, arch=True, y=0.0, seed=112)
    return dict(about="arched plank door leaf 5.5 x 9.5, three scrolled iron strap hinges, studs, ring pull")


@piece
def Window_Arched(A):
    kit.window(A, dict(x=0.0, w=5.0, z=0.0, h=7.0, arch=True), 1.0, seed=113, depth_in=0.0)
    return dict(about="arched mullioned window fitting 5 x 7: oak frame, iron diamond came, amber glass")


@piece
def Window_Square(A):
    kit.window(A, dict(x=0.0, w=5.0, z=0.0, h=5.5, arch=False), 1.0, seed=114, depth_in=0.0)
    return dict(about="square mullioned window fitting 5 x 5.5")


@piece
def Tower_Round(A):
    kit.round_tower(A, r=6.0, h=18.0, seed=115, windows=[dict(a=-math.pi / 2, z=7.0, w=2.6, h=4.6)], lean=(0.6, 0.3))
    return dict(about="round fieldstone tower shell r6 x 18 with an arched window; caps sit on top")


@piece
def Cap_WitchHat(A):
    kit.witch_hat(A, r=6.4, h=17.0, mat="SlateAtlas", seed=116)
    return dict(about="witch-hat tower cap: flared, concave, bent tip, slate shingle rings, iron finial (fits Tower_Round)")


@piece
def Cap_Mushroom(A):
    kit.mushroom_cap(A, r=8.2, h=6.0, seed=117, stem_r=5.6)
    return dict(about="mushroom-dome cap: lumpy asymmetric fungal cap with a curled margin, subsurface skin, wavy gills, veil scales (fits Tower_Round)")


@piece
def Cobble_Tile(A):
    kit.cobble_tile(A, 16.0, seed=118)
    return dict(about="cobblestone road tile 16 x 16, top at z=0, domed setts on a mossy dirt bed (tiles edge to edge)")


@piece
def Lantern_Post(A):
    kit.lantern_post(A, h=11.0, seed=119)
    return dict(about="iron lantern post 11 high with scrolled bracket and caged amber lantern + light")


@piece
def Prop_Crates(A):
    props.crate_stack(A, seed=120)
    return dict(about="street clutter: stacked plank crates with battens and braces, a standing and a lying barrel")


@piece
def Prop_Cart(A):
    props.cart(A, seed=121)
    return dict(about="two-wheeled hand cart resting on its shafts: plank bed, spoked iron-tyred wheels, a crate load")


def bbox(objs):
    mn = Vector((1e9, 1e9, 1e9)); mx = -mn
    for o in objs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
    return mn, mx


def validate(name, objs):
    errs = []
    for o in objs:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if t > hm.TRI_LIMIT:
            errs.append(f"{o.name}: {t} tris > {hm.TRI_LIMIT}")
        uv = o.data.uv_layers.active
        if uv is None:
            errs.append(f"{o.name}: no UVs")
        else:
            import numpy as np
            a = np.zeros(len(o.data.loops) * 2); uv.data.foreach_get("uv", a)
            if np.isnan(a).any():
                errs.append(f"{o.name}: NaN UV")
        if any(math.isnan(c) for v in o.data.vertices for c in v.co):
            errs.append(f"{o.name}: NaN vertex")
    if errs:
        raise SystemExit("VALIDATION FAILED " + name + ": " + "; ".join(errs))


def main():
    hm.reset()
    t0 = time.time()
    built = []
    for i, fn in enumerate(PIECES):
        A = hm.Asset(fn.__name__, seed=i + 1)
        info = fn(A)
        coll = bpy.data.collections.new(fn.__name__); bpy.context.scene.collection.children.link(coll)
        root, objs = A.finish(coll)
        validate(fn.__name__, objs)
        mats, tot = A.report()
        mn, mx = bbox(objs)
        meta = dict(piece=fn.__name__, about=info["about"], tris_total=tot,
                    meshparts={o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs},
                    size_studs=[round(mx.x - mn.x, 2), round(mx.y - mn.y, 2), round(mx.z - mn.z, 2)],
                    colliders=hm.roblox_colliders(root), lights=hm.roblox_lights(root),
                    roblox="Import FBX with units = studs; each MeshPart gets the SurfaceAppearance named by its material "
                           "suffix (see ../materials.json); WindowGlow/Flame/MagicGlow = Neon parts; set CanCollide off on "
                           "visual meshes and add the collider boxes.")
        hm.export_fbx(root, os.path.join(OUT, fn.__name__ + ".fbx"))
        json.dump(meta, open(os.path.join(OUT, fn.__name__ + ".json"), "w"), indent=1)
        built.append((root, objs, coll, mn, mx))
        print(f"PIECE {fn.__name__}: {tot} tris, size {meta['size_studs']}, parts {len(objs)}")
    hm.save_blend(os.path.join(OUT, "Kit.blend"))
    print("built + exported in", round(time.time() - t0, 1), "s")
    if "norender" in ARGS:
        return
    NR.setup(samples=int(os.environ.get("KIT_SAMPLES", "160")), res=(900, 700), exposure=0.7, moon_strength=2.2, sky_strength=0.10)
    bpy.data.objects['Moon'].rotation_euler = (math.radians(58), 0, math.radians(-35))
    NR.street(kit.cobble_tile, -500, 500, -500, 500, cobble_rects=[(-24.0, -40.0, 4, 2)], seed=300)
    NR.wet()
    NR.hills()
    NR.haze((-500, -500, -1), (500, 500, 70), density=0.0012, colour=(0.55, 0.48, 0.78), anisotropy=0.3, name="Mist")
    NR.no_card_shadows()
    person = add_person()
    only = [x for x in os.environ.get("KIT_ONLY", "").split(",") if x]
    for root, objs, coll, mn, mx in built:
        if only and root.name not in only:
            continue
        cap = root.name.startswith("Cap_")
        tower = next(b for b in built if b[0].name == "Tower_Round")
        for r2, o2, c2, *_ in built:
            c2.hide_render = not (c2 is coll or (cap and c2 is tower[2]))
        root.location.z = 18.0 if cap else 0.0
        if cap:
            mn, mx = Vector((min(mn.x, tower[3].x), min(mn.y, tower[3].y), 0.0)), Vector((max(mx.x, tower[4].x), max(mx.y, tower[4].y), mx.z + 18.0))
        for o in [o for o in bpy.context.scene.objects if (o.name.startswith("L") and o.type == "LIGHT") or o.name.startswith("MoonDisc")]:
            bpy.data.objects.remove(o)
        NR.add_asset_lights(root, scale=3.0)
        c = (mn + mx) / 2; size = (mx - mn).length
        person.location = (mx.x + 1.8, (mn.y + mx.y) / 2, 0)
        cam = NR.camera(c + Vector((size * 0.75, -size * 1.35, size * 0.36)), c + Vector((0, 0, size * 0.06)), lens=40)
        NR.moon_in_view(cam, right=0.62, up=0.62, size_deg=6.0)
        NR.render(os.path.join(REN, root.name + ".png"))
        root.location.z = 0.0


def add_person():
    """a 5.8-stud scale figure (plain dark capsule) so every render shows true scale."""
    A = hm.Asset("ScaleFigure")
    # a hooded, cloaked traveller silhouette (5.8 studs) - scale reference, not a character model
    A.lathe("Soot", [(0.01, 0), (1.05, 0.05), (0.95, 1.5), (0.8, 3.2), (0.72, 4.3), (0.55, 4.7), (0.52, 5.2), (0.38, 5.65), (0.01, 5.8)],
            segs=24, lean=(0.06, 0.0))
    root, objs = A.finish()
    return root


# contact sheet: run compose_sheets.py with system Python (Blender ships without PIL)
main()
