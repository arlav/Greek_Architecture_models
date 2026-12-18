import sys
from PIL import Image, ImageDraw, ImageFont
fn,x0,y0,x1,y1,sc,out=sys.argv[1],*map(int,sys.argv[2:5+1]),float(sys.argv[6]),sys.argv[7]
im=Image.open(fn).convert("RGB").crop((x0,y0,x1,y1)); im=im.resize((int((x1-x0)*sc),int((y1-y0)*sc)),Image.LANCZOS)
d=ImageDraw.Draw(im)
for x in range((x0//25+1)*25,x1,25):
    X=(x-x0)*sc; d.line([(X,0),(X,im.height)],fill=(255,140,0) if x%100==0 else (255,200,150),width=1); d.text((X+2,2),str(x),fill=(200,0,0))
for y in range((y0//25+1)*25,y1,25):
    Y=(y-y0)*sc; d.line([(0,Y),(im.width,Y)],fill=(255,140,0) if y%100==0 else (255,200,150),width=1); d.text((2,Y+2),str(y),fill=(200,0,0))
im.save(out)
