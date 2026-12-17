# Sunken Crypt hand-off JSON -> Luau data chunk for crypt_import.luau.
#   python crypt_data.py SunkenCrypt_studio.json data.luau
import json,sys
d=json.load(open(sys.argv[1]))
def v(a): return "{%s}"%",".join(repr(float(x)) for x in a)
L=[]
L.append("local GLBS={")
for i,g in enumerate(d['glbs']): L.append("{name='sc_%02d',mn=%s,mx=%s},"%(i,v(g['min']),v(g['max'])))
L.append("}")
L.append("local COLS={")
for c in d['colliders']: L.append("{p=%s,s=%s,y=%r,k=%r},"%(v(c['pos']),v(c['size']),float(c.get('yaw_deg',0)),c['kind']))
s=d['entrance_seal']; L.append("{p=%s,s=%s,y=0.0,k='entrance_seal'},"%(v(s['pos']),v(s['size'])))
L.append("}")
L.append("local LIGHTS={")
for l in d['lights']:
    L.append("{n=%r,t=%r,p=%s,c=%s,r=%r,b=%r,sh=%s,d=%s,a=%r},"%(l['name'],l['type'],v(l['pos']),v(l['color']),float(l['range']),float(l['brightness']),'true' if l['shadows'] else 'false',v(l.get('direction',[0,-1,0])),float(l.get('angle_deg',45))))
L.append("}")
L.append("local PROBES={")
for p in d['doorways']: L.append("{n=%r,mn=%s,mx=%s},"%(p['name'],v(p['probe_min']),v(p['probe_max'])))
L.append("}")
L.append("return {GLBS=GLBS,COLS=COLS,LIGHTS=LIGHTS,PROBES=PROBES}")
open(sys.argv[2],'w').write("\n".join(L))
