"""Fit the terrain's Gaussian colors in calibrated views using only CPU.

gsplat supplies the perspective projections and conics. The local compositor
is deliberately limited to a single height field without overhangs.
"""
import json
from pathlib import Path
from time import monotonic
from importlib.metadata import version
import subprocess
import tempfile

import cv2
import numpy as np
import torch
from gsplat.cuda._torch_impl import _fully_fused_projection, _quat_scale_to_covar_preci
from capture import fingerprint
from survey import ROOT, write, frames, Calibration

SH0=.28209479177387814


def project(grid,quality,rec,images):
    h,w=grid.shape[:2]
    means=torch.tensor(grid.reshape(-1,3),dtype=torch.float32)
    quats=torch.tensor([1.,0.,0.,0.]).expand(len(means),4)
    scales=torch.tensor([.139,.139,.062]).expand(len(means),3)
    covars,_=_quat_scale_to_covar_preci(quats,scales,compute_preci=False)
    rot=np.array(quality["rotation"])
    scale=quality["metres_per_unit"]
    translation=np.array(quality["translation"])
    indices=torch.arange(h*w).reshape(h,w)[2:-2,2:-2].flatten()
    dy,dx=torch.meshgrid(torch.arange(-2,3),torch.arange(-2,3),indexing="ij")
    near=indices[:,None]+(dy*w+dx).flatten()[None,:]
    samples={}
    for im in sorted(rec.images.values(),key=lambda v:v.name):
        key=int(Path(im.name).stem)
        cam=im.cam_from_world().matrix()
        view=np.eye(4)
        view[:3,:3]=cam[:,:3]@rot
        view[:3,3]=scale*cam[:,3]-view[:3,:3]@translation
        pic=cv2.imread(str(images/im.name))
        H,W=pic.shape[:2]
        K=torch.tensor(im.camera.calibration_matrix(),dtype=torch.float32)
        radii,uv,depth,conic,_=_fully_fused_projection(means,covars,
                torch.tensor(view[None],dtype=torch.float32),K[None],W,H)
        centers=uv[0,indices].floor()+.5
        good=(centers[:,0]>=0)&(centers[:,0]<W)&(centers[:,1]>=0)&(centers[:,1]<H)&(radii[0,indices,0]>0)
        xy=centers[good]
        nodes=near[good]
        delta=xy[:,None,:]-uv[0,nodes]
        x,y=delta.unbind(-1)
        a,b,c=conic[0,nodes].unbind(-1)
        opacity=.947846*torch.exp(-.5*(a*x*x+2*b*x*y+c*y*y))
        # Sort by camera depth and accumulate front to back. Interior observations only.
        order=depth[0,nodes].argsort(dim=1)
        alpha=opacity.gather(1,order).clamp(0.,.999)
        visibility=(1-alpha).cumprod(1)
        weights=alpha*torch.cat([torch.ones_like(visibility[:,:1]),visibility[:,:-1]],1)
        weights=weights/weights.sum(dim=1,keepdim=True).clamp_min(1e-9)
        col,row=xy.long().unbind(1)
        target=torch.from_numpy(pic[row.numpy(),col.numpy(),::-1].copy()).float()/255.
        samples[key]=(nodes.gather(1,order).int(),weights,target)
    return samples


def evaluate(colors,samples,keys):
    errors=[]
    with torch.no_grad():
        for i in keys:
            index,weights,target=samples[i]
            pred=(colors[index]*weights.unsqueeze(2)).sum(1)
            errors.append((pred-target).square().mean())
    return round(float(-10*torch.log10(torch.stack(errors).mean())),5)


def optimize(rgb,samples,steps=128):
    torch.manual_seed(52)
    keys=sorted(samples)
    test=keys[1::8]
    train=[k for k in keys if k not in test]
    if len(test)<3 or len(train)<10:
        raise ValueError("Muy pocas vistas de validación")
    import math
    stride=13 if math.gcd(13,len(train))==1 else 1
    initial=evaluate(rgb,samples,test)
    colors=torch.nn.Parameter(rgb.clone())
    optim=torch.optim.Adam([colors],lr=.012)
    for step in range(steps):
        # Balance observations across viewpoints on larger footprints.
        loss=.002*(colors-rgb).square().mean()
        for j in range(4):
            index,weights,truth=samples[train[((4*step+j)*stride)%len(train)]]
            batch=torch.randint(len(index),(4096,))
            prediction=(colors[index[batch]]*weights[batch,:,None]).sum(1)
            loss=loss+.25*(prediction-truth[batch]).square().mean()
        if not torch.isfinite(loss):
            raise ValueError("Pérdida no finita")
        optim.zero_grad()
        loss.backward()
        optim.step()
        with torch.no_grad():
            colors.clamp_(0.,1.)
        if step==steps*3//4:
            optim.param_groups[0]["lr"]=.003
    score=evaluate(colors.detach(),samples,test)
    return colors.detach(),dict(initial_psnr_db=initial,fit_psnr_db=score,steps=steps,
               train_views=len(train),validation_views=test,validation_samples=sum(len(samples[k][0]) for k in test))


def fit(video,controls,base):
    import pycolmap
    start=monotonic()
    torch.set_num_threads(3)
    survey=base/"survey"
    meta=json.loads((survey/"manifest.json").read_text())
    if meta["inputs"]["video"]!=fingerprint(video) or meta["inputs"]["controls"]!=fingerprint(controls):
        raise ValueError("Entrada de entrenamiento ajena a la captura")
    for name,sha in meta["sha256"].items():
        path=survey/name
        if not path.resolve().is_relative_to(survey.resolve()) or sha!=fingerprint(path):
            raise ValueError("Levantamiento modificado")
    grid=np.load(survey/"surface.npy",allow_pickle=False)
    quality=json.loads((survey/"quality.json").read_text())
    rec=pycolmap.Reconstruction(survey/"sparse/0")
    material=(survey/"muestras.ply").read_bytes()
    header,body=material.split(b"end_header\n",1)
    samples=np.frombuffer(body,dtype="<f4").reshape(-1,17).copy()
    if len(samples)!=grid.shape[0]*grid.shape[1]:
        raise ValueError("Malla y gaussianas incompatibles")
    initial=torch.tensor(samples[:,6:9]*SH0+.5)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        work=Path(tmp)
        images=work/"images"
        cal=Calibration.model_validate_json(controls.read_bytes())
        frames(video,cal,images)
        observations=project(grid,quality,rec,images)
        colors,stats=optimize(initial,observations)
        out=work/"fit"
        out.mkdir()
        fitted=out/"color.ply"
        samples[:,6:9]=(colors.numpy()-.5)/SH0
        fitted.write_bytes(header+b"end_header\n"+samples.tobytes())
        cli=ROOT/"node_modules/.bin/splat-transform"
        dest=out/"color.sog"
        subprocess.run([str(cli),"--gpu","cpu",str(fitted),str(dest)],check=True,timeout=150)
        report=dict(**stats,changed_colors=int(((colors-initial).abs().amax(1)>.001).sum()),
             trained="RGB",fixed=["position","rotation","opacity","scale"],device="cpu",
             metric="PSNR de muestras RGB antes de comprimir. Separación solo en ajuste de color.",
             accepted=stats["fit_psnr_db"]>stats["initial_psnr_db"])
        write(out/"metrics.json",report)
        write(out/"manifest.json",dict(stage="fit",inputs={"survey":fingerprint(survey/"manifest.json")},
             seconds=round(monotonic()-start,3),licenses="THIRD_PARTY.md",lock=fingerprint(ROOT/"uv.lock"),
             versions={k:version(k) for k in ("torch","gsplat")},sha256={p.name:fingerprint(p) for p in out.iterdir()}))
        final=base/"fit"
        if final.exists():
            if final.is_symlink() or not (final/"manifest.json").is_file():
                raise ValueError("Destino no administrado")
            final.rename(work/"old")
        out.rename(final)
    if not report["accepted"]:
        raise ValueError("Sin mejora en validación. Conservar la vista sin entrenar")
    return report
