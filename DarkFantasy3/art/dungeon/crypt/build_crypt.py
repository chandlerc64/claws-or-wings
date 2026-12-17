"""The Sunken Crypt. Run from this directory in Blender 5.3."""
import bpy,bmesh,sys,os,random,json
from mathutils import Matrix,Vector
from math import sin,cos,pi,tau,sqrt,atan2
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
from random import uniform as U,choice as pick
random.seed(709)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
for path in ['fbx','renders','proof']: Path(path).mkdir(exist_ok=True)
def material(name):
    m=bpy.data.materials.new(name);m.use_nodes=True
    return m,m.node_tree.nodes.get('Principled BSDF')
stone,bs=material('Ravencrest')
for ch in ['Color','Normal','Roughness','Metalness']:
    t=stone.node_tree
    im=t.nodes.new('ShaderNodeTexImage')
    im.image=bpy.data.images.load(str(Path('maps',ch+'.png').absolute()))
    if ch!='Color': im.image.colorspace_settings.name='Non-Color'
    out=im.outputs[0]
    if ch=='Normal':
        n=t.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.72
        t.links.new(out,n.inputs['Color']);out=n.outputs[0]
    t.links.new(out,bs.inputs[{'Color':'Base Color','Metalness':'Metallic'}.get(ch,ch)])
fire,b=material('Wick')
b.inputs['Emission Color'].default_value=(1,.32,.044,1);b.inputs['Emission Strength'].default_value=16
scale,b=material('Surveyor');b.inputs[0].default_value=(.84,.43,.12,1)
parts={};assemblies={};lights={};I=Matrix.Identity(4)
def T(x=0,y=0,z=0,a=0):
    return Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')
def begin(name):
    global V,F,K,M,origin
    V=[];F=[];K=[];M=I;origin=name;parts[name]=[];lights[name]=[]
def flush():
    global V,F,K
    if not V:return
    mesh=bpy.data.meshes.new(origin+str(len(parts[origin])))
    mesh.from_pydata(V,[],F);mesh.update()
    mesh.materials.append(stone)
    if 11 in K:mesh.materials.append(fire)
    uv=mesh.uv_layers.new()
    for p,k in zip(mesh.polygons,K):
        if k==11:p.material_index=1
        ax=max(range(3),key=lambda i:abs(p.normal[i]))
        u,v=[i for i in range(3) if i!=ax]
        coords=[(V[i][u],V[i][v]) for i in p.vertices]
        x,y=map(min,zip(*coords));w,h=map(max,zip(*coords))
        a=min(.96/max(w-x,.01),.32);b=min(.96/max(h-y,.01),.46)
        ox=U(.02,.98-a*(w-x));oy=U(.02,.98-b*(h-y))
        for j,(s,t) in zip(p.loop_indices,coords):
            uv.data[j].uv=((k%4+ox+(s-x)*a)/4,(3-k//4+oy+(t-y)*b)/4)
    if origin=='Ossuary':
        # Undersides embedded in the shelves
        bm=bmesh.new();bm.from_mesh(mesh);bm.normal_update()
        hidden=[f for f in bm.faces if len(f.verts)==7 and f.normal.z<-.99 and
                any(abs(f.calc_center_median().z-(1.99+i*1.65))<.001 for i in range(4))]
        bmesh.ops.delete(bm,geom=hidden,context='FACES')
        bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles)<10000
    parts[origin].append(mesh)
    V=[];F=[];K=[]
def add(v,f,k):
    if len(F)+len(f)>3050: flush()
    n=len(V);V.extend([tuple(M@Vector(q)) for q in v])
    F.extend([tuple(n+j for j in face) for face in f]);K.extend([k]*len(f))
def rings(rows,k,closed=False):
    n=len(rows[0]);z=len(rows)
    f=[(i*n+j,i*n+(j+1)%n,(i+1)%z*n+(j+1)%n,(i+1)%z*n+j) for i in range(z if closed else z-1) for j in range(n)]
    if not closed:f+=[tuple(reversed(range(n))),tuple(range(n*(z-1),n*z))]
    add(sum(rows,[]),f,k)
def box(x,y,z,w,d,h,k=0,b=0):
    rows=[]
    for dz,r in ([(-h/2,b),(-h/2+b,0),(h/2-b,0),(h/2,b)] if b else [(-h/2,0),(h/2,0)]):
        X=w/2-r;Y=d/2-r;c=min(b,X*.6,Y*.6)
        pts=[(-X+c,-Y),(X-c,-Y),(X,-Y+c),(X,Y-c),(X-c,Y),(-X+c,Y),(-X,Y-c),(-X,-Y+c)] if b else [(-X,-Y),(X,-Y),(X,Y),(-X,Y)]
        rows.append([(x+a,y+l,z+dz) for a,l in pts])
    rings(rows,k)
def lathe(x,y,z,profile,k,n=10,sy=1,flute=0):
    rings([[(x+(r+(-1)**i*flute)*cos(i*tau/n),y+sy*(r+(-1)**i*flute)*sin(i*tau/n),z+h) for i in range(n)] for h,r in profile],k)
def rod(a,b,r,k=5,n=6,end=None):
    a,b=Vector(a),Vector(b);rot=(b-a).to_track_quat('Z','Y')
    rings([[tuple(q+rot@Vector((s*cos(i*tau/n),s*sin(i*tau/n),0))) for i in range(n)] for q,s in [(a,r),(b,r if end is None else end)]],k)
def glow(x,y,z,power):
    lights[origin].append((list(M@Vector((x,y,z))),power))
def candles(x,y,z,n=5):
    for i in range(n):
        a=i*2.4;r=.26*sqrt(i);X=x+r*cos(a);Y=y+r*sin(a);h=U(.28,1.03)
        lathe(X,Y,z,[(0,.22),(.045,.24),(.07,.13),(h,.118),(h+.03,.08)],8,7)
        rod((X+.09,Y-.07,z+h),(X+.09,Y-.07,z+h*.46),.028,8,4)
        rod((X,Y,z+h),(X+.035,Y,z+h+.25),.064,11,5,.006)
    glow(x,y,z+1.24,92*n)
def chain(x,y,z,count=13):
    for i in range(count):
        rows=[]
        for j in range(8):
            a=tau*j/8;row=[]
            for l in range(3):
                b=tau*l/3;u=(.145+.036*cos(b))*cos(a);v=.036*sin(b)
                row.append((x+(u if i%2 else v),y+(v if i%2 else u),z-i*.43+(.27+.036*cos(b))*sin(a)))
            rows.append(row)
        rings(rows,5,True)
def roots(x,y,z):
    for j in range(6):
        p=(x,y,z);r=U(.05,.16)
        for i in range(7):
            q=(p[0]+U(-.55,.55),p[1]+U(-.4,.4),p[2]-U(.27,1.15))
            rod(p,q,r,12,5,r*.8);r*=.8;p=q
def scatter(x,y,n=14):
    for i in range(n):
        X=x+U(-1.45,1.45);Y=y+U(-.38,.38);r=U(.055,.32)
        lathe(X,Y,-.025,[(0,r),(r*.62,r*.82),(r,r*.33)],pick([15,0,4,3]),5,U(.6,1.2))
    for i in range(2):
        X=x+U(-1,1);Y=y+U(-.27,.27)
        rod((X,Y,.1),(X+.64,Y+.25,.1),.057,7)
        for t in [0,1]:lathe(X+t*.64,Y+t*.25,.015,[(0,.08),(.1,.12),(.18,.06)],7,5)
def skull(x,y,z):
    lathe(x,y,z,[(0,.17),(.24,.27),(.36,.405),(.65,.415),(.87,.32),(.96,.15)],7,7,1.05)
    for s in [-1,1]:
        lathe(x+s*.177,y-.372,z+.45,[(0,.08),(.12,.153),(.24,.073)],14,5,.56)
    rod((x,y-.36,z+.245),(x,y-.44,z+.43),.082,14,4,.018)
    for i in range(3):box(x+(i-1)*.115,y-.264,z+.12,.098,.11,.135,7)
def arch(w,base,top,y,k=13,thick=.5,depth=.56):
    for side in (-1,1):
        pts=[(8+side*w*(1-t*t),y,base+(top-base)*t) for t in [j/12 for j in range(13)]]
        for a,b in zip(pts,pts[1:]):rod(a,b,thick,k,8)
def web(x,y,z):
    for i in range(6):
        a=i*pi/10
        rod((x,y,z),(x+3*cos(a),y,z-3*sin(a)),.009,13,3)
        if i:
            for r in [.4,.75,1.24,1.95,2.65]:
                rod((x+r*cos(a),y,z-r*sin(a)),(x+r*cos(a-pi/10),y,z-r*sin(a-pi/10)),.008,13,3)

def pier(x,y,h,r):
    lathe(x,y,0,[(0,r*1.3),(.48,r*1.3),(.65,r),(.88,r*1.1),(1.1,r*.79),(h-1.4,r*.79),(h-1.25,r),(h-1,r*.93),(h-.36,r*1.29),(h,r*1.29)],15,12)
    for i in range(6):
        a=tau*i/6
        lathe(x+.76*r*cos(a),y+.76*r*sin(a),.75,[(0,r*.27),(.55,r*.225),(h-2.2,r*.225),(h-1.72,r*.34)],13,6)
def floor(name):
    begin(name)
    box(8,8,-.63,16,16,.76,4)
    for j in range(5):
        for i in range(5):
            x=1.6+3.2*i;y=1.6+3.2*j
            if i==j==2 and name=='Drain':
                box(x,y,-.22,3.19,3.19,.14,14)
                for l in range(-4,5):box(x+l*.34,y,-.10,.16,3.16,.18,5,.027)
                for l in [-1,1]:box(x,y+l*1.26,-.115,3.15,.18,.21,5)
            elif name=='Broken' and (i+j)%3==0:
                for s in [-1,1]:box(x+s*.8,y,-.22+U(-.07,0),1.54,3.13,.42,15,.085)
            else:box(x,y,-.22+U(-.026,0),3.16,3.16,.44,pick([1,1,1,15]),U(.04,.095))
    for i in range(6):
        x=pick([2.3,13.7]);y=U(2,14)
        r=U(.58,1.35)
        outline=[(x+r*cos(a)*(1+.22*sin(a*5)),y+r*sin(a)*1.16*(1+.21*cos(a*3))) for a in (tau*j/23 for j in range(23))]
        rings([[(u,v,z) for u,v in outline] for z in [-.035,.005]],9)
    flush()
def wall(name):
    global M
    begin(name)
    door=name=='Lancet';ruin=name=='Ruin';niche=name in ['Ossuary','Loculus']
    def course(x,w,z,h):
        if w<.1:return
        box(x+w/2,.43,z,w,.84,h,2)
        count=max(1,round(w/3.4));a=x
        for j in range(count):
            b=x+w if j==count-1 else x+w*(j+1)/count+U(-.58,.58)
            front=U(1.028,1.134)
            rings([[(a+.02+r,y,z-h/2+.02+r),(a+.02+r,y,z+h/2-.02-r),
                    (b-.02-r,y,z+h/2-.02-r),(b-.02-r,y,z-h/2+.02+r)]
                   for y,r in [(.74,0),(front-.055,0),(front,.055)]],
                  pick([15,0,0,15,3] if z<3 else [0,0,15]))
            a=b
    for j in range(16):
        z=j*1.5+.75
        w=6 if door and j<6 else 6*max(0,1-((j-6)/6)**2) if door else 4.5 if niche and 1<=j<6 else 0
        if ruin:
            if j<13:course(0,min(16,(13-j)*1.18+U(-.7,.7)),z,1.5)
        elif w:
            course(0,8-w,z,1.5);course(8+w,8-w,z,1.5)
        else:course(0,16,z,1.5)
    if ruin:
        for i in range(4):scatter(2+4*i,1.45)
        roots(2,.85,16);flush();return
    if not door:
        for x in [1,15]:pier(x,.89,16,.72)
    for z,h in [(.38,.73),(1,.2),(14.8,.4),(15.4,.64),(23.5,1)]:
        if door and z<16:
            for x in [.75,15.25]:box(x,.86,z,1.5,1,h,13,.05)
        else:box(8,.87,z,16,1,h,15,.065)
    if door:
        for x in [1.12,14.88]:pier(x,.9,9,.65)
        arch(6.6,9,18,.88,13,.57);arch(6.96,9,18.92,1.16,15,.23)
    else:
        arch(6.91,8.9,15,1.19,15,.34);arch(6.35,8.9,14.37,1.16,13,.115)
        for x in [1.1,14.9]:chain(x,1.72,14,8)
        web(1.4,1.55,14.55);roots(14,1.19,22)
        if niche:
            box(8,.09,5.22,9,.14,7.54,14)
            for z in [1.56,8.97]:box(8,.77,z,9.7,1.52,.31,13,.06)
            if name=='Ossuary':
                for j in range(4):
                    M=I
                    z=1.84+1.65*j
                    box(8,.81,z,9,1.51,.31,13,.042)
                    for i in range(7):
                        if (j*7+i)%5 in (0,3):continue
                        M=T(4.4+i*1.19,.85,z+.15,pi+U(-.6,.6));skull(0,0,0)
                M=I
            else:
                for z in [3.47,5.84,8.1]:
                    box(8,.55,z-.32,8.5,.81,1.42,15,.1)
                    box(8,.75,z+.45,8.74,1.29,.26,13,.065)
                    box(8,1,z-.32,2,.15,.77,6,.046)
                    for i in range(5):box(7.46+i*.27,1.1,z-.31,.061,.1,U(.19,.52),5)
        else:
            for x in [4,8,12]:
                box(x,1.24,6,.39,.38,9,15,.05)
                box(x,1.3,8,2.5,.42,.45,13,.06)
    for x in ([1,15] if door else [3,12.7]):
        scatter(x,1.52,8)
        if x<5 and name=='Loculus':
            box(x,1.31,1.05,1.48,1.28,.15,0,.036)
            candles(x,1.26,1.12,3)
    flush()
def vault(name,size,rise,base,broken=False):
    begin(name)
    c=size/2
    # A quadripartite vault with curved webs and diagonal ribs
    def point(i,j):
        x=i/6-1;y=j/6-1
        return (c*(1+x),c*(1+y),base+rise*sqrt(max(0,1-min(x*x,y*y))))
    for i in range(12):
        for j in range(12):
            if broken and (i-5.5)**2+(j-5.5)**2<7.6:continue
            p=[point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)]
            rings([p,[(x,y,z+.47) for x,y,z in p]],2)
    for i in range(12):
        if broken and 4<=i<8:continue
        for j,k in [(i,i+1),(12-i,11-i)]:
            rod(point(i,j),point(i+1,k),size*.023,13,9)
        for j in [0,12]:
            rod(point(i,j),point(i+1,j),size*.018,15)
            rod(point(j,i),point(j,i+1),size*.018,15)
    if not broken:
        lathe(c,c,base+rise-1.42,[(0,.13),(.42,.53),(.6,.39),(.85,.94),(1.5,1.11)],6,12)
    else:
        roots(4.1,8,base+rise);roots(11.95,8,base+rise)
        for x in [1.6,14.4]:scatter(x,8,20)
    flush()
def assets():
    global M
    for name in ['Flagstone','Broken','Drain']:floor(name)
    for name in ['Wall','Ossuary','Loculus','Ruin','Lancet']:wall(name)
    for name in ['Doors','Grille']:
        begin(name)
        for i in range(16):
            x=2.375+i*.75;h=8.95+8.88*sqrt(1-abs(x-8)/6)
            if name=='Doors':
                box(x,.52,h/2,.73,.38,h,12,.052)
            else:
                rod((x,.51,.68),(x,.51,h),.143,5,6)
                rod((x,.51,.02),(x,.51,.88),.012,5,5,.26)
        if name=='Doors':
            for x in [5,11]:
                for z in [1.2,5,8.4,10.7]:
                    box(x,.53,z,5.94,.59,.36,5,.034)
                    for i in range(-2,3):box(x+i,.52,z,.14,.72,.14,6,.032)
                box(x,.56,5,.26,.67,9.9,5)
        else:
            for i in range(8):box(8,.5,1+i*1.36,11.96,.32,.22,5)
        flush()
    for name in ['Inner','Outer']:
        begin(name)
        for i in range(16):
            for s in [-1,1]:
                M=T(0,0,0,0 if s==1 else pi/2)
                box(1 if s==1 else 1.51,.51 if s==1 or name=='Outer' else -.51,.75+i*1.5,2 if s==1 else .98,.99,1.46,15,.06)
        M=I;pier(.72,.72,24,.93);flush()
    begin('Pillar');pier(8,8,24,1.4);flush()
    begin('HighPier');pier(8,8,27,1.82);flush()
    begin('Flight')
    for i in range(20):
        box(8,i*.8+.4,-.6*i-.48,16,.81,.96,0,.068)
        for x in [.83,15.17]:box(x,i*.8+.4,-.6*i+.65,1.64,.8,3,15,.08)
    for x in [1,15]:
        rod((x,0,2.4),(x,16,-9.6),.27,13)
        candles(x,3.6,-.25,3);candles(x,12.4,-6.85,3)
    flush()
    vault('Vault',16,8,16);vault('Breach',16,8,16,True);vault('HighVault',48,13,27)

    begin('Dais')
    for z,w in [(.24,10),(.68,9),(1.11,8.2)]:box(8,12,z,w,w*.59,.5,15,.085)
    box(8,12,2.2,7.2,3.55,1.72,0,.13)
    for z,w in [(1.57,7.6),(3.08,7.76),(3.5,7.22)]:box(8,12,z,w,w*.52,.38,13,.09)
    for i in range(7):
        box(5+i,10.17,2.31,.22,.36,1.14,6,.042)
    box(8,12,3.77,5.7,.42,.24,6,.065);box(6.8,12,3.78,.39,2.43,.24,6,.065)
    for x in [4,12]:candles(x,10.2,1.36,6)
    flush()
    begin('Saint')
    for j,r in enumerate([3,2.73,2.41,2.1]):lathe(8,12,j*.53,[(0,r),(.42,r),(.53,r-.12)],15,12)
    lathe(8,12,2.1,[(0,1.89),(.37,1.82),(3,1.36),(4.6,1.02),(6.4,1.48),(6.86,1.57),(7.33,.87)],0,32,.79,.145)
    for s in [-1,1]:
        rod((8+s*1.47,12,8.72),(8+s*1.84,11.36,6.51),.64,15,12,.87)
        rod((8+s*1.84,11.36,6.51),(8+s*.32,10.55,7.3),.78,15,18,.41)
        rod((8+s*.32,10.55,7.3),(8+s*.12,10.52,8.11),.26,13,8,.165)
        rod((8+s*1.21,11.4,8.87),(8+s*.27,10.95,6.53),.21,13)
    lathe(8,10.73,8.99,[(0,.35),(.57,.75),(1.37,.57),(1.83,.12)],14,20,.61)
    # Heavy carved cowl, recessed face, scalloped stone mantle and folded sleeves
    for side in [-1,1]:
        hood=[(8+side*x,y,z) for x,y,z in [(1.54,11.54,8.37),(1.21,11.11,8.89),(.95,10.62,9.4),(.82,10.38,10.07),(.58,10.22,10.65),(.24,10.12,10.97),(0,10.08,11.14)]]
        for a,c in zip(hood,hood[1:]):
            rod(a,c,.16,0,8)
            for j in range(6):
                def fold(p):
                    x,y,z=p
                    return (x+side*.057*sin(j),y+.18+j*.22,z-.035*j)
                rod(fold(a),fold(c),.211,15,7)
    lathe(8,11.72,8.54,[(0,1.48),(.62,1.08),(1.35,.93),(2,.79),(2.48,.29)],15,28,.77,.035)
    for s in [-1,1]:
        for j in range(3):
            a=(8+s*(.83+j*.115),10.82-j*.05,9.58-j*.12)
            b=(8+s*(1.21+j*.14),10.83-j*.066,8.53-j*.15)
            rod(a,b,.099,13,8,.141)
            rod(b,(8+s*.48,10.64,6.33-j*.23),.132,15,9,.052)
        for j in range(5):
            rod((8+s*(1.76-j*.28),10.72-j*.142,6.38+j*.22),
                (8+s*(1.35-j*.18),11.12,4.37+j*.19),.21,0,7,.033)
        for j in range(4):
            rod((8+s*(.08+.048*j),10.25,7.46),(8+s*(.05+.061*j),10.33,8.22-.052*j),.057,13,7)
    for i in range(24):
        a=i*tau/24;b=(i+1)*tau/24
        def halo(a,r):return (8+r*cos(a),12.8,9.73+r*sin(a))
        rod(halo(a,2.15),halo(b,2.15),.089,6)
        rod(halo(a,2.15),halo(a,2.97 if i%3==0 else 2.51),.092,6,5,.01)
    for x,y,z in [(4.6,11,0),(10,9.3,0),(8,10.35,2.11)]:
        candles(x,y,z,4)
    flush()
    begin('Cresset')
    lathe(8,8,0,[(0,.95),(.38,.98),(.62,.58),(2.7,.36),(3,.68),(3.32,.67),(3.84,1.17),(4,1.17)],5,12)
    for i in range(12):
        a=i*tau/12
        rod((8+.63*cos(a),8+.63*sin(a),3),(8+1.28*cos(a),8+1.28*sin(a),4.53),.077,6)
        lathe(8+.54*cos(a),8+.54*sin(a),4,[(0,.25),(.46,.19),(U(.64,1.51),.012)],11,5)
    glow(8,8,5.2,1450);flush()
    begin('Surveyor')
    for s in [-1,1]:
        rod((8+s*.29,8,.08),(8+s*.245,8,2.94),.17,6,8,.26)
        rod((8+s*.74,8,4.52),(8+s*.87,8,2.68),.22,6,8,.13)
    lathe(8,8,2.6,[(0,.62),(1,.48),(1.84,.76),(2.21,.22),(2.36,.36),(2.92,.39),(3.2,.17)],6,10,.74)
    flush()
    for mesh in parts['Surveyor']:mesh.materials[0]=scale
def edge(i):
    return [T(),T(16,0,0,pi/2),T(16,16,0,pi),T(0,16,0,-pi/2)][i]
def compose():
    for name,sides in [('Straight',[1,3]),('Turn',[0,3]),('Tee',[2]),('Cross',[]),('Shrine',[1,2,3]),('Tomb',[1,2,3])]:
        a=[('Drain' if name=='Cross' else 'Flagstone',I),('Vault',I)]
        a += [('Wall' if i==2 else 'Loculus' if i==3 else 'Ossuary',edge(i)) for i in sides]
        if name=='Shrine':a.append(('Saint',I))
        if name=='Tomb':a.append(('Dais',I))
        assemblies[name]=a
    a=[('HighVault',I),('Censer',T(16,16))]
    for j in range(3):
        for i in range(3):a.append(('Drain' if i==j==1 else 'Broken' if i!=j else 'Flagstone',T(i*16,j*16)))
    for i in range(4):
        a.append(('Clerestory',[T(),T(48,0,0,pi/2),T(48,48,0,pi),T(0,48,0,-pi/2)][i]))
        for j in range(3):
            mat=[T(),T(48,0,0,pi/2),T(48,48,0,pi),T(0,48,0,-pi/2)][i]@T(j*16)
            a.append(('Lancet' if j==1 and i==0 else 'Ossuary' if j==1 else 'Wall',mat))
            a.append(('Crown',mat))
    for x in (8,40):
        for y in (8,40):a.append(('HighPier',T(x-8,y-8)))
    for x in (14,34):
        for y in (12,36):a.append(('Cresset',T(x-8,y-8)))
    a.append(('Dais',T(16,26)))
    assemblies['Sanctum']=a
    assemblies['Gate']=[('Lancet',I),('Doors',I)]
    assemblies['Portcullis']=[('Lancet',I),('Grille',I)]
    assemblies['Moonwell']=[('Breach',I),('Broken',I),('Loculus',edge(1)),('Ossuary',edge(3))]
    assemblies['Descent']=[('Flight',I)]
    for i in [1,3]:
        for z in [-12,12]:assemblies['Descent'].append(('Wall',T(0,0,z)@edge(i)))
    assemblies['Descent'].append(('Vault',T(0,0,12)))
def instance(name,m=I,lit=False,cut=False):
    if name in assemblies:
        for child,q in assemblies[name]:
            if cut and (child in ['Vault','HighVault','Breach','Crown','Clerestory'] or child in ['Wall','Loculus','Ossuary','Lancet'] and q[1][1]>.8):continue
            instance(child,m@q,lit,cut)
        return
    for me in parts[name]:
        ob=bpy.data.objects.new(name,me);S.collection.objects.link(ob);ob.matrix_world=m
    if lit:
        for xyz,w in lights[name]:light(m@Vector(xyz),w,(1,.42,.17),.56)
def clear():
    for o in list(S.objects):bpy.data.objects.remove(o,do_unlink=True)
def light(pos,power,col,radius=2,target=None,angle=.62):
    l=bpy.data.lights.new('Practical','SPOT' if target else 'POINT')
    l.energy=power;l.color=col;l.shadow_soft_size=radius
    ob=bpy.data.objects.new(l.name,l);S.collection.objects.link(ob);ob.location=pos
    if target:
        l.spot_size=angle;l.spot_blend=.72
        ob.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
def camera(pos,aim,lens=22,ortho=0):
    cam=bpy.data.cameras.new('Lens');cam.lens=lens;cam.clip_end=600
    if ortho:cam.type='ORTHO';cam.ortho_scale=ortho
    ob=bpy.data.objects.new('Camera',cam);S.collection.objects.link(ob);S.camera=ob
    ob.location=pos;ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def setup():
    S.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    S.cycles.device='GPU';S.cycles.use_denoising=True;S.cycles.max_bounces=3;S.cycles.volume_bounces=0
    S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG'
    S.world=bpy.data.worlds.new('Twilight');S.world.use_nodes=True
    S.world.node_tree.nodes['Background'].inputs[0].default_value=(.034,.047,.09,1)
    S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
def render(path,w,h,samples):
    S.render.resolution_x=w;S.render.resolution_y=h;S.cycles.samples=samples
    S.render.filepath=str(Path(path+'.png').absolute())
    bpy.ops.render.render(write_still=True)
def finery():
    global M
    begin('Clerestory')
    for i in range(32):
        h=13*sqrt(1-((i-15.5)/16)**2)
        box(i*1.5+.75,.28,27+h/2,1.5,.55,h+.8,2)
    for j in range(3):
        M=T(j*16)
        for x in [2,5,8,11,14]:
            box(x,1.14,20.6,2.57,.48,6.1,4,.08)
            for s in [-1,1]:
                rod((x+1.26*s,1.42,17.4),(x+1.26*s,1.42,22),.16,13)
                rod((x+1.26*s,1.42,22),(x,1.42,24.22),.16,13)
            box(x,1.49,20.45,.16,.22,5.27,15)
            for z in [19,21]:box(x,1.46,z,2.26,.18,.16,15)
        for z in [16,16.7,24.5,26.7]:
            box(8,1.18,z,16,1.43,.38,13,.06)
        if j!=1:
            rod((4.7,2.18,22.8),(11.3,2.18,22.8),.116,6)
            for i in range(22):
                x=5.35+i*.25;y=2.31+.16*sin(i*1.12)
                h=11-abs(i-11)*.33-U(.08,1.51)
                box(x,y,22.8-h/2,.27,.1,h,10)
                if 2<=i<=19:box(x,y+.18,19-abs(i-11)*.23,.26,.08,.28,6)
            chain(4.94,2.24,22.84,18)
    M=I;flush()
    begin('Censer')
    for i in range(16):
        a=i*tau/16;b=a+tau/16
        for z in [17,17.54]:
            rod((8+5*cos(a),8+5*sin(a),z),(8+5*cos(b),8+5*sin(b),z),.14,6,6)
        x=8+5*cos(a);y=8+5*sin(a)
        rod((x,y,16.63),(x,y,18.29),.17,5,6,.05)
        if i%4==0:rod((x,y,17.5),(8,8,25),.072,5)
    chain(8,8,39,34)
    lathe(8,8,23.7,[(0,.2),(.62,.86),(1.6,.57),(2,.15)],6,12)
    flush()
assets();finery()
begin('Crown')
for z in [24.5,25.5,26.5]:box(8,.66,z,16,1.25,.99,2,.056)
flush()
compose();setup()

def layout():
    import runpy
    grid=runpy.run_path('layout.py')
    return [(name,T(x,y,z,q*pi/2)) for name,(x,y,z,q) in grid['check'](grid['proof']())]
def shot():
    for name,q in layout():instance(name,q,True)
    for y in [24,72]:
        light((8,y,26),52000,(.38,.68,1),1,(4,y-2,0),.54)
        light((8,y,17),2000,(.25,.45,1))
    for y in range(6,96,16):
        light((7,y,10),700,(.29,.42,.72),4)
    light((25,40,12),2200,(.36,.62,1),1,(28,40,6),1.45)
    light((29,39,8),550,(.32,.45,.67))
    light((8,119,30),15000,(.32,.52,1),5)
    light((10,135,19),38000,(.36,.65,1),1,(7,132,0),1.1)
    light((8,140,8),2700,(.32,.39,.63))
    mist=bpy.data.materials.new('Dust');mist.use_nodes=True
    nt=mist.node_tree;nt.nodes.remove(nt.nodes['Principled BSDF'])
    bpy.ops.mesh.primitive_cube_add(size=2,location=(8,68,15))
    ob=bpy.context.object;ob.scale=(39,90,33);ob.data.materials.append(mist)
    S.view_settings.exposure=.32
    # Veiling light from dust in the air keeps the toe above black.
    nv=nt.nodes.new('ShaderNodeVolumePrincipled')
    nv.inputs['Density'].default_value=.005
    nv.inputs['Anisotropy'].default_value=.22
    nv.inputs['Emission Strength'].default_value=.00028
    nv.inputs['Emission Color'].default_value=(.24,.32,.52,1)
    nt.links.new(nv.outputs[0],nt.nodes['Material Output'].inputs['Volume'])
    views=[('corridor',(6,4,5.25),(9,26,7.8),19),('shrine',(11,37,5.25),(28,40,6.25),19),('chamber',(4.8,99,5.25),(10,130,14.9),17)]
    preview='preview' in sys.argv
    for key,p,q,f in views:
        camera(p,q,f)
        if key=='corridor' and not preview:
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(Path('SunkenCrypt.blend').absolute()),compress=True)
        render(('proof/' if preview else 'renders/')+key,720 if preview else 1280,405 if preview else 720,5 if preview else 18)
def matrix(m):
    return [round(m[0][3],4),round(m[1][3],4),round(m[2][3],4),round(atan2(m[1][0],m[0][0])*2/pi)%4]
def export():
    manifest={'parts':{},'recipes':{},'sample':[(k,matrix(q)) for k,q in layout()]}
    for k,meshes in parts.items():
        if k=='Surveyor':continue
        instance(k)
        stats=[len(me.loop_triangles) for me in meshes]
        manifest['parts'][k]={'triangles':stats,'lights':lights[k]}
        bpy.ops.export_scene.fbx(filepath=str(Path('fbx',k+'.fbx').absolute()),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=False,add_leaf_bones=False,bake_anim=False,path_mode='RELATIVE',use_triangles=True)
        clear()
    for k,recipe in assemblies.items():manifest['recipes'][k]=[(child,matrix(q)) for child,q in recipe]
    for k in assemblies:
        instance(k)
        bpy.ops.export_scene.fbx(filepath=str(Path('fbx',k+'.fbx').absolute()),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=False,bake_anim=False,path_mode='RELATIVE',use_triangles=True)
        clear()
    Path('kit.json').write_text(json.dumps(manifest,indent=2))
def sheet():
    S.view_settings.exposure=0
    S.render.use_persistent_data=True
    S.render.film_transparent=True
    S.world.node_tree.nodes['Background'].inputs[0].default_value=(.48,.55,.68,1)
    for k in list(parts)+list(assemblies):
        if k=='Surveyor':continue
        clear()
        back=k in ['Wall','Ossuary','Loculus','Lancet','Ruin','Gate','Portcullis','Doors','Grille','Crown','Clerestory','Inner','Outer']
        ceiling=k in ['Vault','HighVault','Breach']
        instance(k,cut=True)
        bpy.context.view_layer.update()
        pts=[o.matrix_world@Vector(v) for o in S.objects for v in o.bound_box]
        low,hi=[Vector([f(p[i] for p in pts) for i in range(3)]) for f in [min,max]]
        mid=(low+hi)/2
        ref=(low.x-1.5 if back else hi.x+1.5,mid.y,low.z if ceiling or k in ['Censer','Crown','Clerestory'] else 0)
        instance('Surveyor',T(ref[0]-8,ref[1]-8,ref[2]))
        pts.extend([Vector(ref),Vector(ref)+Vector((0,0,5.8))])
        direction=Vector((.53,1 if back else -1,-.68 if ceiling else .36 if back else .66))
        rot=(-direction).to_track_quat('-Z','Y')
        coords=[rot.inverted()@p for p in pts]
        lo,hi=[Vector([f(p[i] for p in coords) for i in range(3)]) for f in [min,max]]
        ctr=rot@((hi+lo)/2)
        camera(ctr+direction*110,ctr,ortho=1.19*max(hi.x-lo.x,(hi.y-lo.y)*1.31))
        light(ctr+Vector((-17,19 if back else -19,13 if not ceiling else -14)),42000,(1,.77,.54),9)
        light(ctr+Vector((22,-11 if back else 11,25)),57000,(.46,.66,1),7)
        render('proof/'+k,456,352,4)
    clear();S.render.film_transparent=False
    S.world.node_tree.nodes['Background'].inputs[0].default_value=(.034,.047,.09,1)
if 'preview' in sys.argv:shot()
elif 'sheet' in sys.argv:sheet()
elif 'export' in sys.argv:export()
elif 'final' in sys.argv:shot()
else:
    export();shot();clear();sheet()
    import subprocess
    subprocess.run(['py','proofs.py','panel'],check=True)
    subprocess.run(['py','proofs.py'],check=True)

