"""The Sunken Crypt. Run from this directory in Blender 5.3."""
import bpy,bmesh,sys,os,random,json
from mathutils import Matrix,Vector
from math import sin,cos,pi,tau,sqrt,atan2,hypot
from pathlib import Path
os.chdir(Path(__file__).resolve().parent);sys.path.insert(0,os.getcwd())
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
def sprite(label,energy):
    mat,b=material(label)
    nt=mat.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(Path('maps',label+'.png').absolute()))
    nt.links.new(tex.outputs['Alpha'],b.inputs['Alpha'])
    if label=='Smoke':nt.links.new(tex.outputs[0],b.inputs['Base Color'])
    else:b.inputs['Base Color'].default_value=(.008,.005,.001,1)
    nt.links.new(tex.outputs[0],b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=energy
    return mat
effects={16:sprite('Flame',1.88),17:sprite('Taper',3.35),18:sprite('Smoke',.16)}
ember,b=material('Coal')
b.inputs['Emission Color'].default_value=(1,.11,.012,1)
b.inputs['Emission Strength'].default_value=3.7
effects[19]=ember
def decal(label):
    mat,b=material(label);nt=mat.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(Path('maps',label+'.png').absolute()))
    nt.links.new(tex.outputs['Alpha'],b.inputs['Alpha']);nt.links.new(tex.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.86
    return mat
effects[20]=decal('Grime')
scale,b=material('Surveyor');b.inputs[0].default_value=(.84,.43,.12,1)
parts={};assemblies={};lights={};I=Matrix.Identity(4)
def T(x=0,y=0,z=0,a=0):
    return Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')
def begin(name):
    global V,F,K,M,origin,VC,wetCenters
    V=[];F=[];K=[];VC=[];M=I;origin=name;parts[name]=[];lights[name]=[];wetCenters=[]
def flush():
    global V,F,K,VC
    if not V:return
    mesh=bpy.data.meshes.new(origin+str(len(parts[origin])))
    mesh.from_pydata(V,[],F);mesh.update()
    mesh.materials.append(stone)
    slots={}
    for k in sorted(set(K)&effects.keys()):
        slots[k]=len(mesh.materials);mesh.materials.append(effects[k])
    uv=mesh.uv_layers.new()
    for p,k in zip(mesh.polygons,K):
        p.material_index=slots.get(k,0)
        if k>=16:
            for j,point in zip(p.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[j].uv=point
            continue
        if (k==7 or (origin in ['Saint','Pillar','Inner','Outer','HighPier','Cresset','Censer'] and k!=5) or k==8) and len(p.vertices)==4:
            p.use_smooth=True
        ax=max(range(3),key=lambda i:abs(p.normal[i]))
        u,v=[i for i in range(3) if i!=ax]
        coords=[(V[i][u],V[i][v]) for i in p.vertices]
        x,y=map(min,zip(*coords));w,h=map(max,zip(*coords))
        a=min(.96/max(w-x,.01),.32);b=min(.96/max(h-y,.01),.46)
        ox=U(.02,.98-a*(w-x));oy=U(.02,.98-b*(h-y))
        if k==9 and p.normal.z>.86 and wetCenters:
            # Pass 3: one continuous radial map per puddle. Cell 9 holds the water film at its centre and a damp margin that fades out.
            cx,cy,L=min(wetCenters,key=lambda c:hypot(p.center.x-c[0],p.center.y-c[1])/c[2])
            for j,(s,t) in zip(p.loop_indices,coords):
                uv.data[j].uv=((1+min(.98,max(.02,.5+(s-cx)/L)))/4,(1+min(.98,max(.02,.5+(t-cy)/L)))/4)
            continue
        if k==11:
            # Saint limestone: U is a skewed planar projection, V is the per-vertex cavity (clean stone -> grime-filled recess).
            for j,vi in zip(p.loop_indices,p.vertices):
                x,y,z=V[vi];c=VC[vi] if VC[vi] is not None else .4
                uv.data[j].uv=((3+.03+.94*min(1,max(0,.5+((x-8)+.55*(y-12)+.02*z)/6.2)))/4,(1+.03+.94*c)/4)
            continue
        if origin in ('Wall','Loculus','Ossuary') and p.normal.y>.95 and k in (0,15):
            oy=.02;b=.96/max(.01,h-y)
        for j,(s,t) in zip(p.loop_indices,coords):
            uv.data[j].uv=((k%4+ox+(s-x)*a)/4,(3-k//4+oy+(t-y)*b)/4)
    if origin=='Ossuary':
        # Preserve the sculpted brow and bone contours. Recesses stay dark.
        for p,k in zip(mesh.polygons,K):
            if k==14 and p.area<.09:p.use_smooth=True
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles)<10000
    parts[origin].append(mesh)
    V=[];F=[];K=[];VC=[]
def add(v,f,k,cav=None):
    if len(F)+len(f)>2380: flush()
    n=len(V);V.extend([tuple(M@Vector(q)) for q in v]);VC.extend(cav if cav is not None else [None]*len(v))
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
def card(x,y,z,w,h,k,a):
    u=.5*w*cos(a);v=.5*w*sin(a)
    add([(x-u,y-v,z),(x+u,y+v,z),(x+u,y+v,z+h),(x-u,y-v,z+h)],[(0,1,2,3)],k)
def candles(x,y,z,n=5):
    for i in range(n):
        a=i*2.4;r=.26*sqrt(i);X=x+r*cos(a);Y=y+r*sin(a);h=U(.31,.98)
        lathe(X,Y,z,[(0,.212),(.046,.237),(.072,.128),(h-.03,.117),(h+.02,.095),(h-.018,.074)],8,9)
        for t in (-.87,-1.86):
            rod((X+.11*cos(t),Y+.11*sin(t),z+h),(X+.11*cos(t),Y+.11*sin(t),z+h*U(.31,.82)),.026,8,5,.034)
        rod((X,Y,z+h-.02),(X,Y,z+h+.073),.014,14,4)
        for t in [0,pi/2]:card(X,Y,z+h+.029,.194,.324,17,t)
    glow(x,y,z+1.14,64*n)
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
    # Main woody strands with forked tendrils, descending from a cracked joint.
    for j in range(5):
        p=(x,y,z);r=U(.092,.22)
        for i in range(8):
            q=(p[0]+U(-.42,.47),p[1]+U(-.22,.22),p[2]-U(.39,1.16))
            rod(p,q,r,12,6,r*.77)
            if i in [2,4,6]:
                a=(p[0]+U(-.97,.97),p[1]+U(-.43,.43),p[2]-.54)
                rod(p,a,r*.6,12,4,.044)
                rod(a,(a[0]+U(-.46,.46),a[1],a[2]-.81),.044,12,4,.008)
            r*=.79;p=q
def scatter(x,y,n=14):
    for i in range(n):
        X=x+U(-1.48,1.48);Y=y+U(-.38,.4);r=U(.049,.41)
        lathe(X,Y,-.04,[(0,r),(r*.57,r*.88),(r,r*.36)],pick([15,0,4,3]),5,U(.46,1.13))
    for i in range(3):
        X=x+U(-1.12,.75);Y=y+U(-.21,.19)
        rod((X,Y,.105),(X+.81,Y+.26,.105),.062,7)
        for t in [0,1]:lathe(X+t*.81,Y+t*.26,.015,[(0,.08),(.1,.13),(.2,.066)],7,6)
def skull(x,y,z):
    # The brow and maxilla project past the dark recesses.
    lathe(x,y+.047,z,[(.21,.227),(.34,.316),(.51,.36),(.695,.416),(.825,.368),(.934,.249),(.996,.085)],7,12,1.07)
    lathe(x,y-.112,z,[(0,.154),(.045,.216),(.11,.246),(.155,.188)],7,10,1.1)
    lathe(x,y-.176,z,[(.202,.205),(.325,.245),(.388,.19)],7,9,1.04)
    for side in [-1,1]:
        X=x+.179*side
        lathe(X,y-.315,z+.396,[(0,.059),(.084,.14),(.193,.149),(.243,.082)],14,8,.38)
        rod((x+side*.024,y-.354,z+.656),(x+side*.313,y-.318,z+.613),.066,7,7,.054)
        rod((x+side*.303,y-.24,z+.395),(x+side*.158,y-.317,z+.31),.081,7,6,.062)
        rod((x+side*.259,y-.092,z+.374),(x+side*.184,y-.163,z+.074),.05,7,6)
    rod((x,y-.431,z+.281),(x,y-.392,z+.454),.063,14,5,.019)
    for j in range(6):
        X=x+(j-2.5)*.059
        rod((X,y-.39+.011*(j-2.5)**2,z+.134),(X,y-.39+.011*(j-2.5)**2,z+.244),.03,7,5,.033)
def arch(w,base,top,y,k=13,thick=.5,depth=.56):
    for side in (-1,1):
        pts=[(8+side*w*(1-t*t),y,base+(top-base)*t) for t in [j/12 for j in range(13)]]
        for a,b in zip(pts,pts[1:]):rod(a,b,thick,k,8)
def web(x,y,z):
    for i in range(6):
        a=i*pi/10
        rod((x,y,z),(x+3*cos(a),y,z-3*sin(a)),.022,13,3)
        if i:
            for r in [.4,.75,1.24,1.95,2.65]:
                rod((x+r*cos(a),y,z-r*sin(a)),(x+r*cos(a-pi/10),y,z-r*sin(a-pi/10)),.018,13,3)

def pier(x,y,h,r):
    # Six lobes around a core, each with its own torus mouldings and bell.
    lathe(x,y,0,[(0,1.28*r),(.35,1.28*r),(.46,1.2*r),(.55,.99*r),(.72,1.05*r),(.9,.65*r),(h-1.8,.65*r),(h-.7,1.18*r),(h-.44,1.24*r),(h-.31,1.14*r),(h-.18,1.29*r),(h,1.29*r)],15,16)
    for i in range(6):
        a=tau*i/6
        X=x+.82*r*cos(a);Y=y+.82*r*sin(a)
        profile=[(.48,.342),(.7,.35),(.82,.39),(.97,.335),(1.1,.255),(1.22,.31),(1.31,.26),(h-2.4,.26),(h-2.28,.306),(h-2.16,.27),(h-1.88,.278),(h-1.35,.36),(h-.97,.45),(h-.79,.46),(h-.73,.41)]
        lathe(X,Y,0,[(z,c*r) for z,c in profile],13,10)
        for z in [h*.42,h*.72]:
            lathe(X,Y,z,[(0,r*.267),(.08,r*.31),(.21,r*.31),(.29,r*.267)],15,10)
    for z in [.22,.68,h-1,h-.51]:
        lathe(x,y,z,[(0,r*1.19),(.12,r*1.315),(.21,r*1.28)],0,20)
wetCenters=[]
# Pass 3 puddles (tile coordinates, radius). Stones inside ~0.62 R sink below the water line, the ring of stones
# around them tips its near edge under, so the water outline runs along the joints. The Broken tiles place one
# pool in front of the south-west cresset and one under the moon shaft in the Sanctum proof.
PUDDLES={'Flagstone':[(4.8,11.0,2.9),(11.6,4.6,2.0)],'Broken':[(2.6,8.0,2.7),(7.6,2.8,2.3)],'Drain':[(11.4,11.6,2.6),(4.4,4.4,1.8)]}
def floor(name):
    global M
    begin(name)
    box(8,8,-.63,16,16,.76,4)
    pools=PUDDLES[name]
    for cx,cy,R in pools:wetCenters.append((cx,cy,4.04*R))
    def stone(x,y,w,d,k,bev,top):
        q,cx,cy,R=min((hypot(x-cx,y-cy)/R,cx,cy,R) for cx,cy,R in pools)
        damp=any(all(hypot(x+sx*w/2-px,y+sy*d/2-py)<1.84*pr for sx in (-1,1) for sy in (-1,1)) for px,py,pr in pools)
        kk=9 if damp else k
        if q<.62:
            box(x,y,-.22+top-.07-U(0,.025),w,d,.44,kk,bev)
        elif q<1.05:
            ang=atan2(cy-y,cx-x);axis=Vector((-sin(ang),cos(ang),0))
            M=Matrix.Translation((x,y,0))@Matrix.Rotation(U(.02,.032),4,axis)@Matrix.Translation((-x,-y,-.012))
            box(x,y,-.22+top,w,d,.44,kk,bev);M=I
        else:box(x,y,-.22+top,w,d,.44,kk,bev)
    for j in range(5):
        for i in range(5):
            x=1.6+3.2*i;y=1.6+3.2*j
            if i==j==2 and name=='Drain':
                box(x,y,-.22,3.19,3.19,.14,14)
                for l in range(-4,5):box(x+l*.34,y,-.10,.16,3.16,.18,5,.027)
                for l in [-1,1]:box(x,y+l*1.26,-.115,3.15,.18,.21,5)
            elif name=='Broken' and (i+j)%3==0:
                for sd in [-1,1]:stone(x+sd*.8,y,1.54,3.13,15,.085,U(-.07,0))
            else:stone(x,y,3.16,3.16,pick([1,1,1,15]),U(.04,.095),U(-.026,0))
    # Water surface: one irregular sheet per pool. Where stones stand proud it is hidden; it shows over the sunk stones and in the joints.
    for cx,cy,R in pools:
        pts=[]
        for i in range(32):
            a=i*tau/32;r=R*(1.02+.14*sin(3*a+cx)+.07*sin(7*a+cy))
            pts.append((min(15.97,max(.03,cx+r*cos(a))),min(15.97,max(.03,cy+r*sin(a))),-.02))
        add(pts,[tuple(range(32))],9)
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
                    box(8,1,z-.32,2.53,.15,.83,4,.05)
                    box(8,1.096,z-.32,2.31,.068,.652,15,.029)
                    for dx in [-1,1]:rod((8+dx,1.13,z-.32),(8+dx,1.18,z-.32),.064,6,7)
                    for i in range(5):box(7.46+i*.27,1.133,z-.31,.061,.1,U(.19,.52),5)
        else:
            for x in [4,8,12]:
                box(x,1.24,6,.39,.38,9,15,.05)
                box(x,1.3,8,2.5,.42,.45,13,.06)
    if not door:
        for j in range(8):
            X=U(2.4,13.5);Z=pick([.75,1.5,1.5,3.0])
            for l in range(4):
                r=U(.057,.19)
                lathe(X+l*.216,1.097,Z-r*.51,[(0,r*.77),(r,r*1.4),(r*1.74,r*.56)],3,6,.72)
                if l%2==1:rod((X+l*.216,1.113,Z),(X+l*.216-.06,1.115,Z-U(.29,1.07)),r*.48,3,5,.009)
        for x in [5.7,9.35]:scatter(x,1.62,19)
        scatter(U(7.2,8.6),1.6,12)
        # Pass 3 grime: streaks hang from the string course and from a few course joints (alpha cards, facing the room).
        for x in [U(2.6,4.2),U(5.2,7),U(8.8,10.6),U(11.6,13.4)]:
            h=U(2.6,5.4);card(x,1.16,14.6-h,U(1.3,2.4),h,20,pi)
        for i in range(5):
            h=U(1.2,2.8);zt=pick([4.5,6,7.5,10.5,12,13.5]);card(U(2.8,13.2),1.16,zt-h,U(.9,1.8),h,20,pi)
        # One skull and loose bones tucked against the base, outside the lane.
        X=pick([U(2.3,3.4),U(12.6,13.7)])
        M=T(X,1.72,0,pi+U(-.8,.8))@Matrix.Scale(.78,4);skull(0,0,0);M=I
        for i in range(2):
            X2=X+U(-1,1);rod((X2,1.6+U(0,.4),.08),(X2+U(-.9,.9),1.5+U(0,.6),.08),.06,7,6)
        if niche:
            for x in [U(3.8,5),U(8.4,9.6),U(11,12.2)]:card(x,1.16,.12,U(1.2,1.8),1.28,20,pi)
            if name=='Loculus':
                M=T(4.9,.78,1.715,pi+.5)@Matrix.Scale(.72,4);skull(0,0,0);M=I
                for i in range(3):rod((5.5+i*.3,.5,1.78),(6.4+i*.35,.95,1.78),.05,7,6)
    for x in ([1,15] if door else [3,12.7]):
        scatter(x,1.54,17)
        if x<5 and name=='Loculus':
            box(x,1.31,1.05,1.48,1.28,.15,0,.036)
            candles(x,1.26,1.12,3)
    flush()
def vault(name,size,rise,base,broken=False):
    global M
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
    if size==16:
        roots(1.3,7,23.99);roots(14.54,9.6,23.82)
        for X,Y in [(4.6,11.8),(11.2,3.6),(9.4,13.6)]:
            if broken and hypot(X-8,Y-8)<4.2:continue
            xn=X/c-1;yn=Y/c-1;roots(X,Y,base+rise*sqrt(max(0,1-min(xn*xn,yn*yn)))+.25)
    if size==48:
        for X,Y in [(13,24),(34,27),(24,37),(10,36)]:
            xn=X/c-1;yn=Y/c-1;roots(X,Y,base+rise*sqrt(max(0,1-min(xn*xn,yn*yn)))+.3)
        for m in [Matrix.Translation((0,48,0))@Matrix.Rotation(-pi/2,4,'Z'),Matrix.Translation((48,48,0))@Matrix.Rotation(pi,4,'Z')]:
            M=m;web(1.5,1.7,26.6)
        M=I
        for X,Y in [(1.78,1.43),(1.78,14.56)]:
            web(X,Y,16.3)
            for j in range(5):
                rod((X,Y,16.2),(X+.24+j*.53,Y,13.6+j*.4),.021,13,3)
    if not broken:
        lathe(c,c,base+rise-1.42,[(0,.13),(.42,.53),(.6,.39),(.85,.94),(1.5,1.11)],6,12)
    else:
        # Broken stones bridge the square ends of the fractured ribs.
        for i in range(34):
            a=i*tau/34
            X=8+3.61*cos(a);Y=8+3.61*sin(a);r=U(.54,1.01)
            lathe(X,Y,22.62+U(-.55,.35),[(0,.37*r),(.43,r),(.99,.93*r),(1.63,.66*r)],pick([15,4,0]),6)
        roots(4.1,8,base+rise);roots(11.95,8,base+rise)
        for a in (.7,2.3,3.9,5.3):roots(8+4.3*cos(a),8+4.3*sin(a),base+rise-.4)
        for x in [1.2,14.8]:
            for y in [5.7,8.2,10.6]:scatter(x,y,23)
            for j in range(20):
                r=U(.23,.78);Y=U(5.4,10.7)
                lathe(x+U(-.22,.22),Y,U(-.1,.35),[(0,r),(.68*r,r*.91),(1.43*r,r*.54)],pick([0,15,4]),6)
        for j in range(25):
            X=U(1.92,3.68);Y=U(6.3,9.9);r=U(.17,.61)
            lathe(X,Y,-.045,[(0,r),(.48*r,r*.98),(.91*r,r*.45)],pick([13,15,0]),6)
        # Loose spalls directly below the hole are below foot height.
        for j in range(65):
            r=U(.04,.24)
            lathe(U(4,11),U(5.5,10.5),-.04,[(0,r),(.45*r,r),(.84*r,.56*r)],15,5)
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
        M=I
        X=1.12 if name=='Inner' else -.58
        for j in range(12):
            box(X,.86,1+2*j,2.38 if j%2 else 1.94,1.85,1.94,15,.096)
        pier(X,1.57,24,1.08);flush()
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
    import importlib,saint;importlib.reload(saint)
    saint.build(add,rod)
    for x,y,z in [(4.6,11,0),(10.4,9.0,0),(7.0,8.55,0)]:
        candles(x,y,z,4)
    flush()
    begin('Cresset')
    lathe(8,8,0,[(0,.95),(.38,.98),(.62,.58),(2.7,.36),(3,.68),(3.32,.67),(3.84,1.17),(4,1.17)],5,12)
    for i in range(12):
        a=i*tau/12
        rod((8+.63*cos(a),8+.63*sin(a),3),(8+1.28*cos(a),8+1.28*sin(a),4.53),.077,6)
        lathe(8+.58*cos(a),8+.58*sin(a),3.96,[(0,.33),(.24,.22),(.28,.12)],pick([4,19]),6)
    for j in range(4):
        a=j*2.4
        card(8+.31*cos(a),8+.31*sin(a),4.07,1.43,U(1.19,2.15),16,a)
    for j in range(18):
        x=8+U(-.85,.85);y=8+U(-.7,.7);z=U(4.45,6.56)
        rod((x,y,z),(x+.019,y,z+U(.03,.11)),.018,19,4,.006)
    card(8,8,5.12,2.54,4.21,18,.3)
    card(8,8,5.35,2.08,3.61,18,1.67)
    glow(8,8,5.44,985);flush()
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
        for xyz,w in lights[name]:light(m@Vector(xyz),w,(1,.52,.25),.56)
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
def save_clean(path):
    # Public repo: packed-file records and prefs keep absolute local paths. Blank them, then zstd-compress.
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=False)
    data=bytearray(open(path,'rb').read());home=os.path.expanduser('~')
    for pre in {home,home.replace('\\','/')}:
        b=pre.encode();i=data.find(b)
        while i>=0:
            j=i
            while j<len(data) and data[j]!=0:j+=1
            data[i:j]=b'\0'*(j-i);i=data.find(b,i+1)
    try:
        import zstandard;data=zstandard.ZstdCompressor(level=12).compress(bytes(data))
    except ImportError:pass
    open(path,'wb').write(data)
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
        candles(x,y,17.75,1)
        if i%4==0:glow(x,y,19.3,430)
        if i%4==0:rod((x,y,17.5),(8,8,25),.072,5)
    glow(8,8,21,1300)
    chain(8,8,39,34)
    lathe(8,8,23.7,[(0,.2),(.62,.86),(1.6,.57),(2,.15)],6,12)
    flush()
assets();finery()
begin('Crown')
for j in range(8):
    x=1+2*j
    box(x,.66,25.5,1.96,1.24,2.94,0,.072)
    box(x,1.41,25.31,.96,.37,1.31,4,.059)
    for side in [-1,1]:
        rod((x+side*.58,1.59,24.61),(x+side*.58,1.59,25.83),.109,13,8)
        rod((x+side*.58,1.59,25.83),(x,1.59,26.43),.109,13,8)
    rod((x,1.58,25.39),(x,1.77,25.39),.23,6,8,.13)
for z,d in [(24.13,1.72),(24.42,1.49),(26.54,1.63),(26.83,1.87)]:
    box(8,d/2,z,16,d,.27,13,.042)
flush()
compose();setup()

def layout():
    import runpy
    grid=runpy.run_path('layout.py')
    return [(name,T(x,y,z,q*pi/2)) for name,(x,y,z,q) in grid['check'](grid['proof']())]
def shot():
    for name,q in layout():instance(name,q,True)
    for y in [24,72]:
        light((10.8,y,36),159000,(.56,.74,1),.54,(3.6,y-.58,0),.263)
        light((8,y,25.7),1350,(.39,.61,1),1.8)
        light((8,y,17),2000,(.25,.45,1))
    for y in range(6,96,16):
        light((7,y,10),700,(.29,.42,.72),4)
    light((25,40,12),620,(.36,.62,1),1,(28,40,6),1.45)
    light((29,39,8),550,(.32,.45,.67))
    light((8,119,30),16000,(.3,.47,1),5)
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
    views=[('corridor',(6,4,5.25),(9,26,7.8),19),('shrine',(11,37,5.25),(28,40,6.25),19),('chamber',(4.8,99,5.25),(10,130,14.9),17),('breach',(7.1,10,5.25),(8.1,24,9.74),11.5),('saint',(20.4,37.0,9.3),(28,40.2,8.3),25)]
    preview='preview' in sys.argv
    for key,p,q,f in views:
        if 'breachOnly' in sys.argv and key!='breach':continue
        only=[a[5:] for a in sys.argv if a.startswith('only=')]
        if only and key not in only[0].split(','):continue
        camera(p,q,f)
        if key=='corridor' and not preview:
            bpy.ops.file.pack_all();save_clean(str(Path('SunkenCrypt.blend').absolute()))
        render(('proof/' if preview else 'renders/')+key,720 if preview else 1280,405 if preview else 720,5 if preview else 18)
def matrix(m):
    return [round(m[0][3],4),round(m[1][3],4),round(m[2][3],4),round(atan2(m[1][0],m[0][0])*2/pi)%4]
def export():
    manifest={'parts':{},'recipes':{},'sample':[(k,matrix(q)) for k,q in layout()]}
    # Public repo: the FBX writer stores each image's absolute path. Point images at plain relative paths first.
    # Public repo: the FBX writer stores each texture's absolute path. Write maps/<name> for both fields instead.
    from io_scene_fbx import export_fbx_bin as fbxbin
    fbxbin._gen_vid_path=lambda img,sd:('maps/'+Path(bpy.path.abspath(img.filepath)).name,)*2
    # Keep each file below the importer budget, even for multi-object assemblies.
    manifest['files']={}
    for k in list(parts)+list(assemblies):
        if k=='Surveyor':continue
        instance(k)
        if k in parts:
            manifest['parts'][k]={'triangles':[len(me.loop_triangles) for me in parts[k]],'lights':lights[k]}
        else:manifest['recipes'][k]=[(child,matrix(q)) for child,q in assemblies[k]]
        groups=[]
        for ob in S.objects:
            ob.select_set(False)
            count=len(ob.data.loop_triangles)
            assert 0<count<10000
            for bucket in groups:
                if bucket[0]+count<10000:break
            else:
                bucket=[0,[]];groups.append(bucket)
            bucket[0]+=count;bucket[1].append(ob)
        manifest['files'][k]={}
        for index,(total,objects) in enumerate(groups):
            filename=k+('' if index==0 else f'_{index+1:02}')+'.fbx'
            manifest['files'][k][filename]=total
            for ob in objects:ob.select_set(True)
            bpy.ops.export_scene.fbx(filepath=str(Path('fbx',filename).absolute()),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=False,bake_anim=False,path_mode='RELATIVE',use_triangles=True,use_selection=True)
            for ob in objects:ob.select_set(False)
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
        if 'details' in sys.argv and k not in ['Flight','Cresset','Censer','Descent','Saint','Inner','Outer']:continue
        if k=='Descent':
            # Section from below, exposing the treads and far wall.
            for child,q in assemblies[k]:
                if child!='Wall' or q.translation.x<8:instance(child,q)
        else:instance(k,cut=True)
        bpy.context.view_layer.update()
        pts=[o.matrix_world@Vector(v) for o in S.objects for v in o.bound_box]
        low,hi=[Vector([f(p[i] for p in pts) for i in range(3)]) for f in [min,max]]
        mid=(low+hi)/2
        ref=(low.x-1.5 if back else hi.x+1.5,mid.y,low.z if ceiling or k in ['Censer','Crown','Clerestory'] else 0)
        if k in ['Flight','Descent']:ref=(18,15.6,-11.4)
        instance('Surveyor',T(ref[0]-8,ref[1]-8,ref[2]))
        pts.extend([Vector(ref),Vector(ref)+Vector((0,0,5.8))])
        direction=Vector((.53,1 if back else -1,-.68 if ceiling else .36 if back else .66))
        if k=='Flight':direction=Vector((1.08,1,.52))
        if k=='Descent':direction=Vector((.88,1,.21))
        if k in ['Pillar','HighPier','Inner','Outer']:direction=Vector((.36,1,.06))
        if k=='Breach':direction=Vector((.48,-1,-.97))
        rot=(-direction).to_track_quat('-Z','Y')
        coords=[rot.inverted()@p for p in pts]
        lo,hi=[Vector([f(p[i] for p in coords) for i in range(3)]) for f in [min,max]]
        ctr=rot@((hi+lo)/2)
        camera(ctr+direction*110,ctr,ortho=1.19*max(hi.x-lo.x,(hi.y-lo.y)*1.31))
        light(ctr+Vector((-17,19 if back else -19,13 if not ceiling else -14)),42000,(1,.77,.54),9)
        light(ctr+Vector((22,-11 if back else 11,25)),57000,(.46,.66,1),7)
        render('proof/'+k,456,352,24 if k in ['Cresset','Censer'] else 6)
    clear();S.render.film_transparent=False
    S.world.node_tree.nodes['Background'].inputs[0].default_value=(.034,.047,.09,1)
def saintdbg():
    # Turnaround of the Saint alone under a warm key and a cool rim, for review.
    instance('Saint')
    for nm,(px,py,pz) in [('front',(8,-1.5,7.8)),('three',(-1.5,2.5,7.8)),('side',(-3,12,7.8)),('back',(8,25,7.8))]:
        for o in [o for o in S.objects if o.type in ('CAMERA','LIGHT')]:bpy.data.objects.remove(o,do_unlink=True)
        camera((px,py,pz),(8,12,6.6),35)
        light((3,4,11),4000,(1,.72,.5),3);light((14,18,12),3000,(.5,.65,1),3);light((8,6,3),900,(1,.55,.3),1)
        render('proof/saint_'+nm,640,720,12)
if 'saintdbg' in sys.argv:saintdbg()
elif 'preview' in sys.argv:shot()
elif 'sheet' in sys.argv:sheet()
elif 'publish' in sys.argv:export();shot();clear();sheet()
elif 'export' in sys.argv:export()
elif 'final' in sys.argv:shot()
else:
    export();shot();clear();sheet()
    import subprocess
    subprocess.run(['py','proofs.py','panel'],check=True)
    subprocess.run(['py','proofs.py'],check=True)
