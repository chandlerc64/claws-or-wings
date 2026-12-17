"""Independently reimport every exported piece in a fresh scene."""
import bpy,json,os,math
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).resolve().parent)
kit=json.loads(Path('kit.json').read_text())
def tris(key):
    if key in kit['parts']:return sum(kit['parts'][key]['triangles'])
    return sum(tris(child) for child,m in kit['recipes'][key])
results={}
for k in list(kit['parts'])+list(kit['recipes']):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(Path('fbx',k+'.fbx').absolute()),use_anim=False)
    bpy.context.view_layer.update()
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert obs and all(o.data.uv_layers.active and o.data.materials for o in obs)
    counts=[]
    for o in obs:
        o.data.calc_loop_triangles();counts.append(len(o.data.loop_triangles))
        assert max(o.dimensions)<2048 and counts[-1]<10000
        if k in kit['parts']:assert o.location.length<.001
    assert sum(counts)==tris(k),(k,counts,tris(k))
    pts=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box]
    bounds=[[round(f(p[i] for p in pts),3) for i in range(3)] for f in (min,max)]
    if k in ['Flagstone','Drain','Broken']:assert bounds[1][:2]==[16,16],bounds
    results[k]={'triangles':sum(counts),'largestMesh':max(counts),'objects':len(obs),'bounds':bounds}
assert len(kit['sample']) in range(8,13)
Path('verified.json').write_text(json.dumps(results,indent=2))
print('FBX ROUND TRIP PASS',len(results),max(r['largestMesh'] for r in results.values()))

