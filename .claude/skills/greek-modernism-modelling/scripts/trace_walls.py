"""Extract axis-aligned cut-wall rectangles (pixel frame of SX3) from a plan drawing."""
import numpy as np, sys, json
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
fn, dx, dy, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
A=np.array(Image.open(fn).convert("L")); ink=A<120
thick=ndi.binary_dilation(ndi.binary_erosion(ink,np.ones((3,3))),np.ones((3,3)))
L=14
Hm=ndi.binary_opening(thick,np.ones((1,L)))
Vm=ndi.binary_opening(thick,np.ones((L,1)))
rects=[]
for m,o in ((Hm,"h"),(Vm,"v")):
    lab,n=ndi.label(m,np.ones((3,3)))
    for i,sl in enumerate(ndi.find_objects(lab),1):
        y0,y1=sl[0].start,sl[0].stop; x0,x1=sl[1].start,sl[1].stop
        t=(y1-y0) if o=="h" else (x1-x0); l=(x1-x0) if o=="h" else (y1-y0)
        if l<L+2 or t>12: continue
        rects.append(dict(o=o,x0=x0+dx,x1=x1+dx,y0=y0+dy,y1=y1+dy,t=t,l=l))
json.dump(rects,open(out,"w"))
print(len(rects))
img=Image.open(fn).convert("RGB"); d=ImageDraw.Draw(img)
for r in rects: d.rectangle([r["x0"]-dx,r["y0"]-dy,r["x1"]-dx,r["y1"]-dy],outline=(255,0,0) if r["o"]=="h" else (0,0,255))
img.save(out+".png")
