import pickle, numpy as np, sys
from PIL import Image, ImageDraw
img=Image.open(sys.argv[1]).convert("RGB"); d=ImageDraw.Draw(img)
segs=pickle.load(open(sys.argv[2],"rb")); q=np.load(sys.argv[3]); s,x0,y0,th=q
def tf(p):
    x=s*p[1]; y=s*p[0]; c,sn=np.cos(th),np.sin(th)
    return (x*c-y*sn+x0, x*sn+y*c+y0)
col={"IfcWall":(255,0,0),"IfcWindow":(0,120,255),"IfcDoor":(0,200,0),"IfcColumn":(255,0,255),"IfcCurtainWall":(0,200,200)}
for k,l in segs.items():
    for a,b in l:
        if k in col: d.line([tf(a),tf(b)],fill=col[k],width=1)
img.save(sys.argv[4])
