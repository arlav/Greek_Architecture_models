import sys, ifcopenshell, ifcopenshell.geom, numpy as np, multiprocessing
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
ifc, z, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
f=ifcopenshell.open(ifc)
st=ifcopenshell.geom.settings(); st.set("use-world-coords",True)
it=ifcopenshell.geom.iterator(st,f,multiprocessing.cpu_count())
segs={}
cols={"IfcWall":"k","IfcColumn":"k","IfcWindow":"tab:blue","IfcDoor":"tab:red","IfcCurtainWall":"tab:green","IfcSlab":"0.7","IfcStair":"tab:orange","IfcRamp":"tab:orange","IfcRailing":"m","IfcMember":"c","IfcBeam":"0.8"}
if it.initialize():
  while True:
    sh=it.get(); e=f.by_id(sh.id)
    if e.is_a() in cols and e.is_a()!="IfcSlab" and not e.is_a("IfcOpeningElement"):
        v=np.array(sh.geometry.verts).reshape(-1,3); t=np.array(sh.geometry.faces).reshape(-1,3)
        P=v[t]  # n,3,3
        d=P[:,:,2]-z
        for tri,dd in zip(P,d):
            pts=[]
            for a,b in ((0,1),(1,2),(2,0)):
                if dd[a]*dd[b]<0:
                    s=dd[a]/(dd[a]-dd[b]); pts.append(tri[a][:2]+s*(tri[b][:2]-tri[a][:2]))
            if len(pts)==2: segs.setdefault(e.is_a(),[]).append(pts)
    if not it.next(): break
import pickle; pickle.dump(segs,open(out+'.pkl','wb'))
fig,ax=plt.subplots(figsize=(16,13))
for k,s in segs.items(): ax.add_collection(LineCollection(s,colors=cols[k],linewidths=0.8,label=k))
ax.autoscale(); ax.set_aspect("equal"); ax.grid(True,lw=0.3); ax.legend(loc="lower left")

plt.savefig(out,dpi=90,bbox_inches="tight")
