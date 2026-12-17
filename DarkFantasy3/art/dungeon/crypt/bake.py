# Run with Python 3 + Pillow + numpy after node fetch.mjs
import numpy as np
from PIL import Image
from pathlib import Path
Path('maps').mkdir(exist_ok=True)
rng=np.random.default_rng(709)
def noise(w,h):
    return np.asarray(Image.fromarray(rng.random((h,w)).astype('f')).resize((512,512),Image.Resampling.BICUBIC))
def read(id,k):
    return np.asarray(Image.open('cache/'+id+k+'.jpg').convert('RGB').resize((512,512)),dtype='f')/255
# source, sRGB stone tint, roughness centre, metal
swatches=[
(2,[105,111,121],.68,0),(1,[95,100,110],.42,0),(0,[71,76,86],.81,0),(2,[48,78,66],.85,0),
(2,[52,56,63],.78,0),(2,[61,60,62],.49,.89),(2,[142,101,58],.42,.76),(2,[174,160,127],.72,0),
(2,[225,189,125],.51,0),(1,[38,49,58],.12,0),(2,[67,52,62],.77,0),(2,[255,180,80],.5,0),
(2,[95,68,49],.8,0),(2,[135,140,144],.68,0),(2,[24,22,26],.9,0),(2,[77,82,89],.61,0)]
atl=[np.zeros((2048,2048,c),'uint8') for c in (3,3,1,1)]
y,x=np.mgrid[0:512,0:512]/512
for j,(src,tint,r,m) in enumerate(swatches):
    id=['castle_wall_slates','stone_floor','rock_boulder_dry'][src]
    lum=read(id,'Diffuse').mean(2)
    ao=read(id,'AO').mean(2)
    rough=read(id,'Rough').mean(2)
    n=read(id,'nor_gl')
    drip=noise(56,3)*.55+noise(94,7)*.45
    tone=np.clip(1+1.7*(lum-lum.mean()),.46,1.55)*ao**.85
    rgb=tone[:,:,None]*np.array(tint)/255
    if j in (0,2,15,13):
        rgb*=1-(drip*(1-y)**2*.64+y**7*.33)[:,:,None]
        moss=np.clip((noise(8,6)+noise(72,80)*.5+y**4-1.34)*1.5,0,.78)[:,:,None]
        rgb=rgb*(1-moss)+moss*rgb*[.46,.98,.75]
    if j==12: rgb*=.5+drip[:,:,None]
    if j==5: rgb+=np.maximum(0,noise(16,15)-.74)[:,:,None]*[.76,.27,.08]
    rough=np.clip(r+(rough-rough.mean())*.67+(noise(6,7)-.5)*.19,.05,.99)
    if j==9: n=(n-[.5,.5,1])*.045+[.5,.5,1]
    for arr,v in zip(atl,(rgb,n,rough[:,:,None],np.full((512,512,1),m))):
        arr[j//4*512:j//4*512+512,j%4*512:j%4*512+512]=np.clip(v*255,0,255)
for a,k in zip(atl,['Color','Normal','Roughness','Metalness']):
    Image.fromarray(a.squeeze()).save('maps/'+k+'.png')

