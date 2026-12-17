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
        d.text((x+w-22,y+h-43),n,font=font(16),anchor='ra',fill='#9aaebe')
    board.save('renders/Kit.jpg',quality=94)
    board.thumbnail((840,1200));board.save('proof/check.jpg')
def verify():
    for k,v in kit['parts'].items():
        assert max(v['triangles'])<10000
        assert Path('fbx',k+'.fbx').read_bytes().startswith(b'Kaydara FBX Binary')
    for k,v in kit['recipes'].items():
        for p,q in v:assert p in kit['parts']
    for p in Path('maps').glob('*.png'):
        im=Image.open(p);im.load();assert im.size==(2048,2048)
    for k in ['corridor','shrine','chamber']:
        im=Image.open('renders/'+k+'.png').convert('RGB')
        values=np.asarray(im.convert('L'))
        print(k,im.size,'below 96',round((values<96).mean(),3),'black',int((values==0).sum()))
        im.thumbnail((800,450));im.save('proof/'+k+'-check.jpg',quality=93)
    print(len(keys),'modules and recipes validated')
if 'panel' in sys.argv:panel()
else:verify()

