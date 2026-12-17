"""Bundle several per-piece FBX exports into ONE FBX for a single Open Cloud Model upload.

Each source mesh keeps its own object (so every MeshPart stays under the triangle limit) and is
renamed to its file stem, so the Studio side can match MeshParts back to kit.json pieces.
Materials are stripped: textures are applied in Studio from the shared, separately uploaded atlas.

  blender -b --factory-startup --python-exit-code 1 -P bundle_fbx.py -- <out.fbx> <in1.fbx> [in2.fbx ...]
"""
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
out, sources = Path(args[0]), [Path(p) for p in args[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True)

report = []
for src in sources:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(src), axis_forward="-Z", axis_up="Y")
    meshes = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    for o in set(bpy.data.objects) - before:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    for i, o in enumerate(sorted(meshes, key=lambda m: m.name)):
        mat = o.data.materials[0].name.split(".")[0] if o.data.materials and o.data.materials[0] else "None"
        # <piece>__<material>: Studio picks the SurfaceAppearance (atlas, flame, smoke...) from the suffix
        o.name = f"{src.stem}__{mat}" if len(meshes) == 1 else f"{src.stem}_{i + 1}__{mat}"
        o.data.name = o.name
        o.data.materials.clear()
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        report.append((o.name, tris))
        if tris > 10000:
            raise SystemExit(f"{o.name}: {tris} tris is over the 10k budget")

bpy.ops.object.select_all(action="SELECT")
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=str(out), object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                         apply_unit_scale=False, bake_anim=False, use_triangles=True, use_selection=True,
                         path_mode="STRIP")
# Manifest for apply_import.luau: the true size (studs) of the largest mesh, because the Roblox FBX importer
# rescales a bundle by an arbitrary factor (a 24-stud crypt wall arrived 2048 studs tall).
import json
bpy.context.view_layer.update()
def extent(o):
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
ref = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: max(extent(o)))
ex = extent(ref)  # Blender X, Y, Z(up) -> Roblox X, Y(up), Z
manifest = {"ref": ref.name, "refSizeStuds": [ex[0], ex[2], ex[1]], "meshes": dict(report)}
out.with_suffix(".json").write_text(json.dumps(manifest, indent=1))
for name, tris in report:
    print(f"BUNDLE {name} {tris}")
print(f"BUNDLE_OUT {out} meshes={len(report)} bytes={out.stat().st_size}")
