"""Procedural 3D terrain and known camera controls, exclusive to local acceptance tests."""
import json
from pathlib import Path
import subprocess
import numpy as np
import cv2

W,H,F = 768,512,630.
RATE,VIEWS = 5,40
SAMPLES = RATE*120
EXTENT = 48.
RES = 2400


def elevation(x,y):
    hill = np.exp(-((x-16)**2+(y-16)**2)/100)
    dune = np.exp(-((x+15)**2+(y-8)**2)/68)
    return -.70 + .035*y + .22*np.sin(.3*x)*np.cos(.33*y) + 2.1*hill + 1.4*dune


def terrain():
    rng = np.random.default_rng(750)
    def noise(n):
        return cv2.resize(rng.standard_normal((n,n),dtype='f'), (RES,RES), interpolation=cv2.INTER_CUBIC)
    x = np.linspace(-EXTENT,EXTENT,RES,dtype='f')[None,:]
    y = x.T+5
    z = elevation(x,y)
    soil = .58*noise(17)+.34*noise(60)+.15*noise(220)+.07*noise(1130)
    grass = np.clip((y-3)/7 + soil*1.8,0,1)
    track = np.abs(x+14+.085*y+2*np.sin(.28*y))
    grass *= np.clip((track-1.35)*4,0,1)
    sand = np.array([149,188,207],dtype='f')
    scrub = np.array([62,107,95],dtype='f')
    color = sand + (scrub-sand)*grass[:,:,None]
    brightness = 1+.12*soil+.14*noise(280)+.09*noise(580)+.04*noise(1800)
    color = np.clip(color*brightness[:,:,None],0,255).astype('uint8')
    for _ in range(15500):
        u,v = rng.integers(0,RES,2).tolist()
        radius = int(rng.integers(2,13))
        stone = rng.uniform()>.44 or grass[v,u]<.3
        bgr = np.array([116,145,158]) if stone else np.array([46,95,73])
        shade = rng.uniform(.6,1.24)
        cv2.circle(color,(u-radius//2,v-radius//2),radius,(49,69,71),-1)
        cv2.circle(color,(u,v),radius,tuple((bgr*shade).tolist()),-1)
        cv2.circle(color,(u+radius//3,v+radius//3),radius//2,tuple((bgr*shade*1.35).tolist()),-1)
    return z,color


def pose(t):
    a = 2*np.pi*t
    center = np.array([13*np.cos(a),5+10*np.sin(a),45+3*np.sin(2*a)])
    look = np.array([0,5,-.4])-center
    look /= np.linalg.norm(look)
    right = np.cross(look,[0,1,0])
    right /= np.linalg.norm(right)
    return center, np.stack([right,np.cross(look,right),look])


def render(folder,center=(0.,5.)):
    folder.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(3)
    heights,colors=terrain()
    keypoints=[(-11,-6),(11,-6),(11,16),(-11,16),(-5,11),(7,1)]
    controls=[]
    for i,(x,y) in enumerate(keypoints):
        xyz=[x,y,float(elevation(x,y))]
        uv=tuple(round((a+EXTENT)*(RES-1)/(2*EXTENT)) for a in (x,y-5))
        cv2.circle(colors,uv,10,(250,250,250),-1)
        cv2.drawMarker(colors,uv,(12,12,12),cv2.MARKER_CROSS,19,3)
        views=[]
        for k in [0,8,16,24,32]:
            C,R=pose(k/VIEWS)
            a,b,c=R@(xyz-C)
            u,v=F*a/c+W/2,F*b/c+H/2
            if not (0<=u<W and 0<=v<H):
                raise ValueError("Marcador fuera de campo")
            views.append([k,round(float(u),4),round(float(v),4)])
        # Translation of the entire synthetic world, cameras included.
        # Rays and pixel coordinates are invariant to a shared translation.
        controls.append(dict(xyz=[x+center[0],y+center[1]-5,xyz[2]],views=views,check=i>=4))
    video=folder/"laboratorio.mp4"
    x = (np.arange(W,dtype='f')[None,:]+.5-W/2)/F
    y = (np.arange(H,dtype='f')[:,None]+.5-H/2)/F
    with subprocess.Popen(["ffmpeg","-y","-v","error","-nostdin","-f","rawvideo","-s",f"{W}x{H}",
            "-pix_fmt","bgr24","-r",str(RATE),"-i","pipe:0","-an","-c:v","libx264","-threads","3",
            "-preset","veryfast","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(video)],
            stdin=subprocess.PIPE) as encoder:
        for frame in range(SAMPLES):
            C,R=pose(frame/SAMPLES)
            C,R=C.astype('f'),R.astype('f')
            rays=[r[0]*x+r[1]*y+r[2] for r in R.T]
            # Ray intersection with the same world-space height field in every camera.
            udir,vdir = [(r/rays[2])*((RES-1)/(2*EXTENT)) for r in rays[:2]]
            u0,v0=(C[:2]+np.array([EXTENT,EXTENT-5],dtype='f'))*((RES-1)/(2*EXTENT))
            z=0.
            for _ in range(5):
                u,v=u0+udir*(z-C[2]),v0+vdir*(z-C[2])
                z=cv2.remap(heights,u,v,cv2.INTER_LINEAR)
            encoder.stdin.write(cv2.remap(colors,u,v,cv2.INTER_LINEAR).tobytes())
        encoder.stdin.close()
        if encoder.wait(timeout=45)!=0:
            raise RuntimeError("Codificación fallida")
    from capture import fingerprint
    (folder/"control.json").write_text(json.dumps(dict(synthetic=True, video_sha256=fingerprint(video),
        width=W,height=H,focal_px=F,unit="m",controls=controls),indent=2)+"\n")


if __name__=="__main__":
    render(Path("out/survey-fixture"))
