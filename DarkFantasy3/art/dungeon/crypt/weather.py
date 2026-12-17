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
distance=np.hypot((x-.48)*.92,(y-.54)*1.32)+.19*(noise(6,8,512)-.5)+.07*(noise(35,27,512)-.5)+.035*(noise(146,132,512)-.5)
water=clip((.327-distance)*31)
edge=clip((.5-distance)*5.8)
for kind in ('Color','Normal','Roughness','Metalness'):
    a=np.array(Image.open('maps/'+kind+'.png'))/255.
    floor=a[:512,512:1024].copy()
    w=water[:,:,None]
    if kind=='Color':
        wet=floor*(1-.29*edge[:,:,None])*(1-w*.29)+w*[.04,.067,.08]
    if kind=='Normal':wet=floor*(1-w*.96)+[.5,.5,1]*np.ones_like(floor)*w*.96
    if kind=='Roughness':wet=(floor*(1-edge*.49))*(1-water)+water*(.058+.055*noise(12,8,512))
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
