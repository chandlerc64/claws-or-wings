import sys, os, colorsys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
base = Image.open(src).convert('RGBA')
def recolor(shift_to):
    im = base.copy(); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r,g,b,a = px[x,y]
            if a == 0: continue
            h,s,v = colorsys.rgb_to_hsv(r/255,g/255,b/255)
            if 0.66 <= h <= 0.88 and s > 0.35:
                nh = (shift_to + (h - 0.78)) % 1.0
                r2,g2,b2 = colorsys.hsv_to_rgb(nh, s, v)
                px[x,y] = (int(r2*255), int(g2*255), int(b2*255), a)
    return im
def fit(im):
    bb = im.getbbox(); im = im.crop(bb); w,h = im.size; side = int(max(w,h)*1.06)
    c = Image.new('RGBA',(side,side),(0,0,0,0)); c.paste(im,((side-w)//2,(side-h)//2)); return c.resize((256,256), Image.LANCZOS)
fit(recolor(0.985)).save(os.path.join(out,'PotionHealth.png'))
fit(recolor(0.62)).save(os.path.join(out,'PotionMana.png'))
# Bed, pack style: thick ink outline, flat fills, shade + white highlight
S=1024; INK=(17,17,17,255)
def mask(fn):
    m=Image.new('L',(S,S),0); fn(ImageDraw.Draw(m)); return m
frame = mask(lambda d:(d.rounded_rectangle([150,250,270,820],40,fill=255), d.rounded_rectangle([760,470,870,820],40,fill=255), d.rectangle([150,560,870,700],fill=255)))
mattress = mask(lambda d:d.rounded_rectangle([230,470,820,600],50,fill=255))
pillow = mask(lambda d:d.rounded_rectangle([250,380,460,520],60,fill=255))
blanket = mask(lambda d:d.rounded_rectangle([400,420,840,640],70,fill=255))
body = ImageChops.lighter(ImageChops.lighter(frame, mattress), ImageChops.lighter(pillow, blanket))
img = Image.new('RGBA',(S,S),(0,0,0,0))
img.paste(INK,(0,0),body.filter(ImageFilter.MaxFilter(89)))
WOOD=(146,96,62,255); WOODS=(108,68,44,255)
img.paste(WOOD,(0,0),frame); img.paste(WOODS,(0,0),ImageChops.multiply(frame,mask(lambda d:d.rectangle([0,640,S,S],fill=255))))
img.paste((235,235,240,255),(0,0),mattress)
img.paste(INK,(0,0),pillow.filter(ImageFilter.MaxFilter(25)))
img.paste((250,250,252,255),(0,0),pillow); img.paste((200,208,220,255),(0,0),ImageChops.multiply(pillow,mask(lambda d:d.rectangle([0,470,S,S],fill=255))))
img.paste(INK,(0,0),blanket.filter(ImageFilter.MaxFilter(25)))
img.paste((220,48,52,255),(0,0),blanket); img.paste((160,28,36,255),(0,0),ImageChops.multiply(blanket,mask(lambda d:d.rectangle([0,560,S,S],fill=255))))
d=ImageDraw.Draw(img); d.line([(420,520),(830,520)],fill=(160,28,36,255),width=16)
d.ellipse([300,405,350,455],fill=(255,255,255,255)); d.ellipse([470,450,530,505],fill=(255,190,190,255))
fit(img).save(os.path.join(out,'InnRest.png'))
ims=[Image.open(os.path.join(out,n+'.png')) for n in ['PotionHealth','PotionMana','InnRest']]
c=Image.new('RGBA',(800,280),(40,30,60,255))
for i,im in enumerate(ims): c.paste(im,(10+i*265,12),im)
c.save(os.path.join(out,'sheet.png'))
