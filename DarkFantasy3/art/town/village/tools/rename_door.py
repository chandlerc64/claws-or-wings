# import one door FBX, strip the "<Building>_" prefix so fbx_to_glb reads <Door>_<Material>, re-export FBX
#   blender -b --factory-startup -P rename_door.py -- <in.fbx> <out.fbx> <Building>
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0])
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.name = o.name.replace(a[2] + "_", "", 1)
        print("[door]", o.name)
bpy.ops.export_scene.fbx(filepath=a[1], object_types={"MESH", "EMPTY"}, path_mode="STRIP")
