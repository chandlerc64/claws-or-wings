"""build_gothic.py - builds the gothic dressing set, validates it, exports Roblox-ready FBX + metadata and renders every
piece at night beside a 5.8-stud scale figure.  Run headless:
  blender -b --factory-startup --python-exit-code 1 -P build_gothic.py              (all pieces + renders)
  blender ... -P build_gothic.py -- norender                                          (export only)
Env: GOTH_SAMPLES (default 160), GOTH_ONLY=Piece,Piece.
Outputs: kit/<Piece>.fbx + .json, kit/GothicKit.blend, renders/<Piece>.png.  Sheet: compose_sheet.py (system Python).
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
TOWN = os.path.join(HERE, "..", "town")
sys.path.insert(0, os.path.join(TOWN, "lib")); sys.path.insert(0, os.path.join(HERE, "lib"))
import hm, kitrun
import gothic as G

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
G.register(hm, os.path.join(HERE, "textures"))


def P(name, fn, about, **kw):
    def build(A):
        fn(A, **kw)
        return dict(about=about)
    build.__name__ = name
    return build


PIECES = [
    P("Pillar_Broken", G.pillar_broken, "clustered gothic column snapped at ~10 studs, ragged break, fallen drum and chips"),
    P("Ruin_WallEnd", G.ruin_wall_end, "ruined 4-stud ashlar wall end, 12 long: big rounded weathered blocks in tall courses stepping down from 14 to one course, fallen blocks and rubble spilling out"),
    P("Rubble_Pile", G.rubble_pile, "heap of broken masonry on a dirt mound (r 4.5) with a moulding fragment and a voussoir"),
    P("Fence_Iron", G.fence_iron, "12-stud wrought-iron spear railing on a stone curb, a bent and a missing bar, rust bleed"),
    P("Gate_Iron", G.gate_iron, "double wrought-iron gate between ashlar piers (10 high, 9-stud opening), one leaf ajar"),
    P("Brazier", G.brazier, "iron tripod brazier with a heaped coal bed, flame cards and a warm light"),
    P("Lantern_Bracket", G.lantern_bracket, "wall-mounted scrolled iron bracket with a caged amber lantern; origin on the wall face at ground level"),
    P("Banner_Tattered", G.banner_tattered, "torn, faded oxblood wool banner on a wall rod and crossbar (alpha hem); origin on the wall face at ground level"),
    P("Clutter_Stores", G.clutter_stores, "lived-in stores: barrels, crates, burlap sacks, a twine-bound hay bale and loose straw"),
    P("Display_Wall", G.display_wall, "render-only backdrop for the wall-mounted pieces (not part of the set)"),
    P("Candle_Group", G.candle_group, "four tallow candles on a stone ledge, long wax drips, a merged wax pool running over the edge"),
]

if __name__ == "__main__" or True:
    hm.reset()
    only = [x for x in os.environ.get("GOTH_ONLY", "").split(",") if x]
    kitrun.run(PIECES, os.path.join(HERE, "kit"), os.path.join(HERE, "renders"), "GothicKit.blend", only=only,
               render="norender" not in ARGS, samples=int(os.environ.get("GOTH_SAMPLES", "160")), start_seed=200,
               stack={"Banner_Tattered": ("Display_Wall", 0.0), "Lantern_Bracket": ("Display_Wall", 0.0)},
               skip=("Display_Wall",))
