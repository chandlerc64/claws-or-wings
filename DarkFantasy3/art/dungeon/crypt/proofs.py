"""Assemble transparent Cycles plates and verify the deliverables. Run using system Python."""
from pathlib import Path
import json,sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
kit=json.loads(Path('kit.json').read_text())
keys=list(kit['parts'])+list(kit['recipes'])
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('georgiab.ttf' if bold else 'georgia.ttf'),size)
def panel():
    cols=5;w=402;h=353
    board=Image.new('RGB',(w*cols+64,202+h*((len(keys)+cols-1)//cols)), '#10151d')
    d=ImageDraw.Draw(board)
    d.text((44,24),'THE SUNKEN CRYPT',font=font(57,True),fill='#ebe5d4')
    d.text((48,104),'RAVENCREST    /    16 stud grid     -     24 stud walls     -     40 stud great vault     /     Brass figure   5.8 studs',font=font(24),fill='#b6c2cd')
    for i,k in enumerate(keys):
        x=34+i%cols*w;y=165+i//cols*h
        d.rectangle((x,y,x+w-9,y+h-10),fill='#1c2530')
        im=Image.open('proof/'+k+'.png').convert('RGBA')
        im.thumbnail((w-16,h-56),Image.Resampling.LANCZOS)
        board.paste(im,(x+(w-im.width)//2,y+2),im)
        d.text((x+14,y+h-47),f'{i+1:02}',font=font(21),fill='#d0a363')
        d.text((x+63,y+h-49),k,font=font(23),fill='#f0eadb')
        n=str(len(kit['recipes'][k]))+' parts' if k in kit['recipes'] else str(sum(kit['parts'][k]['triangles']))+' tris'
        batches=kit['files'][k]
        if len(batches)>1:n=f"{len(batches)} FBX / {max(batches.values())} max"
        d.text((x+w-22,y+h-43),n,font=font(16),anchor='ra',fill='#9aaebe')
    board.save('renders/Kit.jpg',quality=94)
    board.thumbnail((840,1200));board.save('proof/check.jpg')
def compare():
    # Pass 3 review plates: the pass-2 renders (pass2/) beside the current ones, same cameras.
    shots=['shrine','saint','chamber','corridor','breach']
    for group,rows,w,h in [('Comparison',shots,960,540),('KitComparison',['Kit'],1300,round(1300*2673/2074))]:
        out=Image.new('RGB',(w*2+36,(h+54)*len(rows)+16),'#10151d')
        d=ImageDraw.Draw(out)
        for row,k in enumerate(rows):
            path=k+('.jpg' if k=='Kit' else '.png')
            for i,folder in enumerate(['pass2','renders']):
                im=Image.open(folder+'/'+path).convert('RGB')
                im.thumbnail((w,h),Image.Resampling.LANCZOS)
                x=12+i*(12+w);y=54+row*(h+54)
                d.text((x+5,y-39),k.upper()+'    /    '+('PASS 2' if not i else 'PASS 3'),font=font(21,True),fill=('#b6c2cd' if not i else '#d7ae77'))
                out.paste(im,(x,y))
        out.save('renders/'+group+'.jpg',quality=92)
        out.thumbnail((760,1170));out.save('proof/'+group+'.jpg',quality=92)

def verify():
    for k,v in kit['parts'].items():
        assert max(v['triangles'])<10000
        assert Path('fbx',k+'.fbx').read_bytes().startswith(b'Kaydara FBX Binary')
    for k,v in kit['recipes'].items():
        for p,q in v:assert p in kit['parts']
    for p in Path('maps').glob('*.png'):
        im=Image.open(p);im.load();assert im.size==((1024,1024) if p.stem in ['Flame','Taper','Smoke','Grime'] else (2048,2048))
    for k in ['corridor','shrine','chamber','breach','saint']:
        im=Image.open('renders/'+k+'.png').convert('RGB')
        values=np.asarray(im.convert('L'))
        print(k,im.size,'below 96',round((values<96).mean(),3),'black',int((values==0).sum()))
        assert (values<96).mean()>=.6 and values.min()>0
        im.thumbnail((800,450));im.save('proof/'+k+'-check.jpg',quality=93)
    print(len(keys),'modules and recipes validated')
def strip():
    # Public repo: Blender writes the render path into PNG text chunks. Re-save the plates without metadata.
    for folder in ['renders','pass2','before']:
        for f in Path(folder).glob('*.png'):
            im=Image.open(f);im.load()
            if im.info.keys()-{'dpi','gamma'}:
                im.save(f,optimize=True)
if 'panel' in sys.argv:strip();panel();compare()
else:verify()
