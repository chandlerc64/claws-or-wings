# measure.py - print the locked body's cross-sections in the Blender frame (plain Python + numpy, no Blender)
import json, os, sys, types, numpy as np
for m in ("bpy", "bmesh", "mathutils", "mathutils.bvhtree"): sys.modules[m] = types.ModuleType(m)
sys.modules["mathutils"].Vector = lambda t: np.array(t, float); sys.modules["mathutils.bvhtree"].BVHTree = None
sys.modules["lightkit"] = types.SimpleNamespace(vnoise=0, fbm=0, smooth=0, stroke=0, raster=0, uv_islands=0, stretched=0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qkit
class P(np.ndarray): pass
for n in sys.argv[1:] or ["UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot"]:
    v = qkit.body_verts(n); lo, hi = v.min(0), v.max(0)
    print("%-13s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (n, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    for z in np.linspace(lo[2] + 0.02, hi[2] - 0.02, 9):
        try: print("   z %.2f  c (%.2f %.2f)  r (%.2f %.2f)" % (z, *qkit.slice_of(n, z)))
        except ValueError as e: print("  ", e)
