"""Reimport each FBX and validate partition budgets and assembled bounds."""
import bpy,json,os
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).resolve().parent)
kit=json.loads(Path('kit.json').read_text())
def tris(key):
    if key in kit['parts']:return sum(kit['parts'][key]['triangles'])
    return sum(tris(child) for child,m in kit['recipes'][key])
results={}
files={f for partition in kit['files'].values() for f in partition}
assert files=={p.name for p in Path('fbx').glob('*.fbx')}
bpy.ops.wm.read_factory_settings(use_empty=True)
for k,partition in kit['files'].items():
    totals={};pts=[];counts=[]
    for filename,budget in partition.items():
        assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(Path('fbx',filename).absolute()),use_anim=False)
        bpy.context.view_layer.update()
        obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        assert obs and all(o.data.uv_layers.active and o.data.materials for o in obs)
        total=0
        for o in obs:
            o.data.calc_loop_triangles();counts.append(len(o.data.loop_triangles))
            total+=counts[-1]
            assert max(o.dimensions)<2048 and counts[-1]<10000
            if k in kit['parts']:assert o.location.length<.001
            pts.extend(o.matrix_world@Vector(v) for v in o.bound_box)
        assert total==budget and total<10000,(filename,total,budget)
        totals[filename]=total
        for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
    assert sum(counts)==tris(k),(k,counts,tris(k))
    bounds=[[round(f(p[i] for p in pts),3) for i in range(3)] for f in (min,max)]
    if k in ['Flagstone','Drain','Broken']:assert bounds[1][:2]==[16,16],bounds
    results[k]={'triangles':sum(counts),'largestMesh':max(counts),'objects':len(counts),'bounds':bounds,'files':totals}
assert len(kit['sample']) in range(8,13)
Path('verified.json').write_text(json.dumps(results,indent=2))
print('FBX ROUND TRIP PASS',len(results),'modules',len(files),'files',max(max(r['files'].values()) for r in results.values()),'max triangles')

