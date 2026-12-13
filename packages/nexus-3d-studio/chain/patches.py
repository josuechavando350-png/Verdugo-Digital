"""Per-module local slope and ortho crops, using a small window around each center."""
import numpy as np
import subprocess
from .geometry import read,write
from .setup import NATIVE

def build(out):
    import cv2
    from ground import facets
    cv2.setNumThreads(1)
    xyz=np.load(out/'survey/surface.npy',allow_pickle=False)
    h,w=xyz.shape[:2]
    image=cv2.imread(str(out/'survey/ortofoto.jpg'))
    if image.shape[:2]!=((h-1)*4+1,(w-1)*4+1):
        raise ValueError('La ortofoto no coincide con la superficie')
    windows=[]
    rows=read(out,'focus.json')
    data=[str(len(rows))]
    for row in rows:
        x,y=row['xy']
        cell=read(out,'survey/quality.json')['grid']['cell_m']
        j,i=np.rint(([x,y]-xyz[0,0,:2])/cell).astype(int)
        a,b=max(0,i-15),min(h-1,i+15)
        c,d=max(0,j-12),min(w-1,j+12)
        if a>=b or c>=d:
            raise ValueError('Punto fuera del levantamiento')
        window=xyz[a:b+1,c:d+1]
        pts=window.reshape(-1,3)[facets(*window.shape[:2])]
        patch=image[(h-1-b)*4:(h-1-a)*4+1,4*c:4*d+1]
        windows.append((row['n'],patch,(b-a)*(d-c)*cell*cell))
        data.append(f'{patch.shape[1]} {patch.shape[0]} {len(pts)}')
        data.append(' '.join(map(str,pts.ravel().tolist())))
    raw=subprocess.check_output([NATIVE/'patches'],input='\n'.join(data)+'\n',text=True,timeout=45)
    packed=np.zeros((1024,1024,3),np.uint8)
    used=np.zeros((1024,1024),bool)
    fields={}
    for line,(n,patch,plan) in zip(raw.splitlines(),windows,strict=True):
        x,y,angle,max_angle,area=line.split()
        x,y=int(x),int(y)
        dy,dx=patch.shape[:2]
        target=np.s_[y:y+dy,x:x+dx]
        if (used[target].any() or used[target].shape!=(dy,dx) or not 0<=float(angle)<=float(max_angle)<90
            or not float(area)+1.e-6>=plan):
            raise ValueError('Inconsistencia en la medición o el atlas')
        used[target]=True
        packed[target]=patch
        fields[n]=dict(rect=[x,y,dx,dy],degrees=round(float(angle),2),surface_m2=round(float(area),3),plan_m2=round(plan,3))
    occupied=np.argwhere(used).max(axis=0)+1
    dest=out/'parches.png'
    atlas=packed[:occupied[0],:occupied[1]]
    if not cv2.imwrite(str(dest),atlas) or not np.array_equal(cv2.imread(str(dest)),atlas):
        raise ValueError('Cambió la textura')
    write(out,'patches.json',dict(units=fields,size=occupied[::-1].tolist()))
