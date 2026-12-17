import sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops
S=1024; OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
FILL=(184,200,214,255); SHADE=(122,146,166,255); HI=(255,255,255,255); INK=(17,17,17,255)
def mask(draw_fn):
    m=Image.new('L',(S,S),0); draw_fn(ImageDraw.Draw(m)); return m
def compose(body, shade_clip, highlights, extra_ink=None, out_w=44):
    img=Image.new('RGBA',(S,S),(0,0,0,0))
    outline=body.filter(ImageFilter.MaxFilter(2*out_w+1))
    img.paste(INK,(0,0),outline)
    img.paste(FILL,(0,0),body)
    img.paste(SHADE,(0,0),ImageChops.multiply(body,shade_clip))
    if extra_ink: img.paste(INK,(0,0),ImageChops.multiply(body,extra_ink))
    for h in highlights: img.paste(HI,(0,0),ImageChops.multiply(body,h))
    return img
def save(img,name):
    bb=img.getbbox(); img=img.crop(bb)
    w,h=img.size; side=int(max(w,h)*1.06)
    c=Image.new('RGBA',(side,side),(0,0,0,0)); c.paste(img,((side-w)//2,(side-h)//2))
    c.resize((256,256),Image.LANCZOS).save(os.path.join(OUT,name+'.png'))
right=lambda x: mask(lambda d:d.rectangle([x,0,S,S],fill=255))
# Helmet: dome + cheek guards, visor slit, nasal
def helm(d):
    d.chord([212,170,812,770],180,360,fill=255)
    d.rectangle([212,468,812,560],fill=255)
    d.polygon([(212,540),(212,820),(330,860),(420,640),(604,640),(694,860),(812,820),(812,540)],fill=255)
body=mask(helm)
slit=mask(lambda d:(d.rounded_rectangle([280,520,744,584],30,fill=255)))
nasal=mask(lambda d:d.rectangle([482,500,542,720],fill=255))
slit=ImageChops.subtract(slit,nasal)
ridge=mask(lambda d:d.rectangle([486,170,538,470],fill=255))
hi1=mask(lambda d:d.ellipse([300,270,390,360],fill=255)); 
img=compose(body,right(600),[hi1],extra_ink=slit)
d=ImageDraw.Draw(img); d.rectangle([494,176,530,464],fill=SHADE)
save(img,'GearHead')
# Chestplate: shoulders + torso, neck cut
def chest(d):
    d.polygon([(250,230),(400,200),(440,250),(584,250),(624,200),(774,230),(860,380),(760,440),(740,420),(730,780),(512,860),(294,780),(284,420),(264,440),(164,380)],fill=255)
body=mask(chest)
neck=mask(lambda d:d.chord([420,170,604,330],0,180,fill=255))
body=ImageChops.subtract(body,neck)
line=mask(lambda d:d.line([(512,330),(512,840)],fill=255,width=34))
belt=mask(lambda d:d.line([(294,640),(512,700),(730,640)],fill=255,width=34))
hi=mask(lambda d:d.ellipse([340,380,420,460],fill=255))
img=compose(body,right(512),[hi],extra_ink=ImageChops.lighter(line,belt))
save(img,'GearChest')
# Leggings: belt + two legs
def legs(d):
    d.rectangle([300,170,724,280],fill=255)
    d.polygon([(300,270),(500,270),(512,360),(430,860),(300,860),(290,520)],fill=255)
    d.polygon([(724,270),(524,270),(512,360),(594,860),(724,860),(734,520)],fill=255)
body=mask(legs)
seam=mask(lambda d:(d.line([(300,286),(724,286)],fill=255,width=30)))
knee=mask(lambda d:(d.ellipse([330,500,460,610],fill=255),d.ellipse([564,500,694,610],fill=255)))
sh=ImageChops.lighter(right(620),mask(lambda d:d.rectangle([0,0,S,0],fill=0)))
hi=mask(lambda d:d.ellipse([350,320,410,380],fill=255))
img=compose(body,sh,[hi],extra_ink=seam)
dd=ImageDraw.Draw(img); dd.ellipse([352,520,438,590],fill=SHADE); dd.ellipse([586,520,672,590],fill=SHADE)
save(img,'GearLegs')
# Sword: diagonal
from math import radians
def sword(d):
    d.polygon([(470,120),(554,120),(554,640),(512,700),(470,640)],fill=255) # blade incl tip at top? 
body=mask(lambda d:(d.polygon([(512,90),(566,170),(566,640),(458,640),(458,170)],fill=255),
                    d.rounded_rectangle([320,630,704,700],30,fill=255),
                    d.rectangle([482,690,542,880],fill=255),
                    d.ellipse([462,860,562,960],fill=255)))
fuller=mask(lambda d:d.rectangle([502,190,522,600],fill=255))
img=compose(body,right(512),[mask(lambda d:d.ellipse([474,180,498,204],fill=255))],extra_ink=None)
dd=ImageDraw.Draw(img); dd.rectangle([503,190,521,600],fill=SHADE)
# grip wrap: brown
dd.rectangle([482,700,542,870],fill=(120,82,58,255)); dd.rectangle([512,700,542,870],fill=(90,60,42,255))
for y in range(720,860,36): dd.line([(482,y),(542,y+18)],fill=INK,width=10)
img=img.rotate(-45,resample=Image.BICUBIC,expand=False)
save(img,'GearWeapon')
