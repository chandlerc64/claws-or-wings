"""Run after bake.py once. Bake seepage into atlas cell 9 and alpha sprites."""
from PIL import Image
import numpy as np
from pathlib import Path
rng=np.random.default_rng(709)
def noise(w,h,n):
    return np.asarray(Image.fromarray(rng.random((h,w)).astype('f')).resize((n,n),Image.Resampling.BICUBIC))
def save(a,p):
    Image.fromarray(np.uint8(np.clip(a*255,0,255))).save('maps/'+p+'.png')
y,x=np.mgrid[0:512,0:512]/511
def clip(a):return np.clip(a,0,1)
# Pass 3: cell 9 is mapped radially around each puddle (build_crypt.floor). The core (d<.31) is the water film
# that the water plane and submerged stones sample; the damp margin darkens and glosses the stone and fades out by .47.
distance=np.hypot(x-.5,y-.5)+.05*(noise(6,8,512)-.5)+.03*(noise(35,27,512)-.5)+.012*(noise(140,130,512)-.5)
core=clip((.31-distance)*26)
damp=clip((.47-distance)*6.2)**1.3
for kind in ('Color','Normal','Roughness','Metalness'):
    a=np.array(Image.open('maps/'+kind+'.png'))/255.
    floor=a[:512,512:1024].copy()
    c=core[:,:,None];d=damp[:,:,None]
    if kind=='Color':
        stone=floor*(1-.42*d)
        wet=stone*(1-.3*c)+c*[.004,.008,.012]
    if kind=='Normal':
        wet=floor*(1-(.5*d+.5*c))+np.array([.5,.5,1])*(.5*d+.5*c)
        ripple=np.stack([noise(46,40,512)-.5,noise(38,52,512)-.5,np.zeros((512,512))],2)*.07
        wet=wet+ripple*c
    if kind=='Roughness':wet=(floor*(1-.6*damp)+.14*damp)*(1-core)+core*(.05+.05*noise(12,8,512))
    if kind=='Metalness':wet=floor
    a[1024:1536,512:1024]=wet
    save(a,kind)
y,x=np.mgrid[0:1024,0:1024]/1023
h=1-y
for candle in [False,True]:
    n=noise(15,7,1024)-.5
    if candle:
        r=.34*np.sin(np.pi*h)**.72*(1.3-h)
        d=np.abs(x-.49-.09*h**2)
    else:
        r=.4*np.sin(np.pi*h)**.44*(1.05-h)
        d=np.abs(x-.5-.09*np.sin(h*10)*h)+.18*n+.044*(noise(48,22,1024)-.5)
    t=clip((r-d)/np.maximum(.038,r))
    alpha=clip(t*4.1)*clip(h*27)*clip(y*14)*clip(x*30)*clip((1-x)*30)
    heat=clip((t+.18)*(1.3-h*.87))
    save(np.stack([.97+.03*heat,.29+.64*heat**1.5,.003+.186*heat**4,alpha],2),'Taper' if candle else 'Flame')
f=noise(8,14,1024)*.6+noise(25,49,1024)*.3+noise(72,140,1024)*.1
alpha=clip(.49-np.abs(x-.5-.12*np.sin(h*10))-.12)*np.sin(h*np.pi)*f*.58
save(np.stack([f*.54,f*.55,f*.59,alpha],2),'Smoke')
# Grime: dark mineral streaks that run down from joints, sills and string courses (alpha card, no emission).
cols=np.zeros((1024,1024));rr=np.random.default_rng(31)
for i in range(9):
    c=rr.uniform(.08,.92);w=rr.uniform(.012,.05);L=rr.uniform(.35,1.0);s0=rr.uniform(.35,.9)
    wob=c+.012*np.sin(y*rr.uniform(8,20)+i)
    cols=np.maximum(cols,s0*np.exp(-((x-wob)/w)**2)*clip((L-y)/L*1.3)**1.4)
band=clip((.06-y)*30)*.55
f=noise(30,60,1024)*.6+noise(90,200,1024)*.4
alpha=clip((cols+band)*(.55+.7*f))*clip(x*25)*clip((1-x)*25)
save(np.stack([.05+.03*f,.056+.03*f,.05+.025*f,alpha*.85],2),'Grime')
