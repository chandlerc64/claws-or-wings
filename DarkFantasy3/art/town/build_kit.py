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
import kitrun
from kit import M

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(HERE, "kit"); REN = os.path.join(HERE, "renders", "kit")
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)

PIECES = []


def piece(fn):
    PIECES.append(fn); return fn


# gothic pass (ART_DIRECTION v2): walls 3.5 thick, 16 high, battered plinth, a string course at 7, corbelled cornice
T = 3.5
WL, WH = 16.0, 16.0
GOTH = dict(plinth=True, strings=(7.0,), cornice=True)


@piece
def Wall_Plain(A):
    kit.stone_wall(A, WL, WH, T, [], inner="stone", seed=101, **GOTH)
    return dict(about="gothic ashlar wall module 16 x 16 x 3.5: battered plinth, string course, corbelled cornice, grime and wet base")


@piece
def Wall_Window(A):
    o = dict(x=5.8, w=4.4, z=3.6, h=9.6, arch=True, sill=True)
    kit.stone_wall(A, WL, WH, T, [o], inner="stone", seed=102, **GOTH)
    kit.window(A, o, T, seed=3, depth_in=T * 0.55, glow=0.7)
    return dict(about="wall module with a lancet window in a deep reveal: stone tracery (two sub-lancets + oculus), leaded amber glass, hood mould")


@piece
def Wall_Door(A):
    o = dict(x=4.5, w=7.0, z=0.0, h=13.0, arch=True, threshold=True)
    kit.stone_wall(A, WL, WH, T, [o], inner="stone", seed=103, **GOTH)
    kit.door_leaf(A, 4.5, 7.0, 0.0, 13.0, arch=True, y=T * 0.5, seed=12, open_deg=18.0)
    return dict(about="wall module with an oversized lancet doorway 7 x 13 and its iron-strapped plank door (ajar)")


@piece
def Wall_Corner(A):
    kit.stone_wall(A, 10.0, WH, T, [], inner="stone", seed=104, ends=(True, False), **GOTH)
    A.push(M((0, 10.0, 0), rz=-math.pi / 2))
    kit.stone_wall(A, 10.0 - T, WH, T, [], inner="stone", seed=105, **GOTH)
    A.pop()
    return dict(about="outside corner: two gothic walls at 90 deg, quoins wrap the corner, mouldings return")


@piece
def Buttress(A):
    kit.buttress(A, 0.0, WH, d=3.4, w=2.8, seed=130)
    return dict(about="stepped gothic buttress 2.8 wide x 3.4 deep x 16: two set-back stages, sloped weatherings; sink its back 0.3 into a wall face")


@piece
def Timber_Storey(A):
    kit.timber_storey(A, WL, 12.0, 1.2, [], seed=106)
    return dict(about="timber-frame upper storey module 16 x 12 (hub: half-timber over heavy stone ground floors)")


@piece
def Timber_Storey_Window(A):
    o = dict(x=5.5, w=5.0, z=3.0, h=5.5, arch=False)
    kit.timber_storey(A, WL, 12.0, 1.2, [o], seed=107)
    kit.window(A, o, 1.2, seed=4, depth_in=0.5, shutters=True, glow=0.6)
    return dict(about="timber storey with a square mullioned window and plank shutters")


def gable_ends(A, L, W, rz, window_o):
    A.push(M((0, W, 0), rz=-math.pi / 2))
    kit.gable_end(A, W, 0.0, rz, T=1.0, window_o=window_o)
    A.pop()
    A.push(M((L, 0, 0), rz=math.pi / 2))
    kit.gable_end(A, W, 0.0, rz, T=1.0, window_o=None)
    A.pop()


@piece
def Roof_Slate(A):
    rz = kit.gable_roof(A, 16.0, 16.0, 0.0, pitch_deg=58, mat="SlateAtlas", seed=109, sag=0.6)
    gable_ends(A, 16.0, 16.0, rz, dict(x=6.4, w=3.2, z=2.5, h=6.0, arch=True))
    return dict(about="steep (58 deg) slate gable roof module 16 x 16 with a lancet gable window")


@piece
def Dormer(A):
    kit.dormer(A, 3.0, w=6.0, h=6.0, mat="SlateAtlas", seed=110)
    return dict(about="slate gabled dormer with window; sink its back into a roof slope")


@piece
def Chimney(A):
    kit.chimney(A, 0.0, 0.0, 0.0, 9.0, seed=111)
    return dict(about="stone chimney stack 3.4 x 3 x 9 with cap course and pots; base sinks into the roof")


@piece
def Door_Arched(A):
    kit.door_leaf(A, 0.0, 7.0, 0.0, 13.0, arch=True, y=0.0, seed=112)
    return dict(about="lancet plank door leaf 7 x 13, three scrolled iron strap hinges, studs, ring pull (fits Wall_Door)")


@piece
def Window_Arched(A):
    kit.window(A, dict(x=0.0, w=4.4, z=0.0, h=9.6, arch=True), 1.0, seed=113, depth_in=0.0)
    return dict(about="lancet window fitting 4.4 x 9.6: stone tracery, iron diamond came, amber glass")


@piece
def Window_Square(A):
    kit.window(A, dict(x=0.0, w=5.0, z=0.0, h=5.5, arch=False), 1.0, seed=114, depth_in=0.0)
    return dict(about="square mullioned window fitting 5 x 5.5 (timber storeys)")


@piece
def Tower_Round(A):
    kit.round_tower(A, r=6.0, h=22.0, seed=115, windows=[dict(a=-math.pi / 2, z=8.0, w=2.2, h=5.6, glow=0.4)], lean=(0.3, 0.15),
                    strings=(6.0, 15.0), slits=[dict(a=-math.pi / 2 + 0.9, z=2.8, h=2.6), dict(a=-math.pi / 2 - 0.8, z=16.6, h=2.6)],
                    parapet=True)
    return dict(about="round ashlar tower shell r6 x 22: irregular coursing, two string courses, arrow slits, a lancet window, "
                      "corbelled crenellated parapet; Cap_Spire sits inside the parapet")


@piece
def Cap_Spire(A):
    kit.cap_spire(A, r=5.1, h=20.4, seed=116)
    return dict(about="steep gothic slate spire r5.1 x 20.4 on a stone eaves course, 4 pinnacles, iron finial (sits inside Tower_Round's parapet at z 21.3; replaces the mushroom cap)")


@piece
def Cobble_Tile(A):
    kit.cobble_tile(A, 16.0, seed=118)
    return dict(about="cobblestone road tile 16 x 16, top at z=0 (tiles edge to edge)")


@piece
def Lantern_Post(A):
    kit.lantern_post(A, h=11.0, seed=119)
    return dict(about="iron lantern post 11 high with scrolled bracket and caged amber lantern + light")


@piece
def Prop_Crates(A):
    props.crate_stack(A, seed=120)
    return dict(about="street clutter: stacked plank crates with battens and braces, barrels")


@piece
def Prop_Cart(A):
    props.cart(A, seed=121)
    return dict(about="two-wheeled hand cart resting on its shafts, crate load")


if __name__ == "__main__" or True:
    hm.reset()
    only = [x for x in os.environ.get("KIT_ONLY", "").split(",") if x]
    kitrun.run(PIECES, OUT, REN, "Kit.blend", only=only, render="norender" not in ARGS,
               samples=int(os.environ.get("KIT_SAMPLES", "160")), stack={"Cap_Spire": ("Tower_Round", 21.3)})
