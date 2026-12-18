import pickle, numpy as np, sys
from PIL import Image
from scipy import ndimage, optimize
A=np.array(Image.open(sys.argv[1]).convert("L"))
ink=A<110
dt=ndimage.distance_transform_edt(~ink)
segs=pickle.load(open(sys.argv[2],"rb"))
pts=np.array([(np.array(a)+np.array(b))/2 for a,b in segs["IfcWall"]])
def tf(p,s,x0,y0,th):
    x=s*p[:,1]; y=s*p[:,0]
    c,sn=np.cos(th),np.sin(th)
    return x*c-y*sn+x0, x*sn+y*c+y0
def cost(q):
    x,y=tf(pts,*q)
    ok=(x>0)&(x<A.shape[1]-1)&(y>0)&(y<A.shape[0]-1)
    d=ndimage.map_coordinates(dt,[y[ok],x[ok]],order=1)
    return np.mean(np.minimum(d,15))+(1-ok.mean())*15
best=None
for s in (6.5,7,7.5,8):
  for x0 in range(650,800,25):
    for y0 in range(380,520,20):
      c=cost((s,x0,y0,0))
      if best is None or c<best[0]: best=(c,(s,x0,y0,0))
print(best)
r=optimize.minimize(cost,best[1],method="Nelder-Mead",options=dict(xatol=1e-3,fatol=1e-4,maxiter=3000))
print(r.x,r.fun)
np.save(sys.argv[3],r.x)
