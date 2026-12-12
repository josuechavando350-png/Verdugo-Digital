"""A single verified Small checkpoint. No dynamic code, tokens or hosted inference."""
from pathlib import Path
import json
import hashlib
from importlib.metadata import version
from time import monotonic
import shutil
import tempfile

ROOT=Path(__file__).resolve().parent
LOCK=json.loads((ROOT/"depth-lock.json").read_text())
WEIGHTS=ROOT/"assets/depth-small"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def verify(fetch=False):
    if (LOCK["repo"]!="depth-anything/Depth-Anything-V2-Small-hf" or
        LOCK["revision"]!="5426e4f0f36572d16453bbda7a8389317b1bef99" or
        set(LOCK["sha256"])!={"config.json","preprocessor_config.json","model.safetensors","README.md"}):
        raise ValueError("Modelo no habilitado")
    WEIGHTS.mkdir(parents=True,exist_ok=True)
    for name,sha in LOCK["sha256"].items():
        path=WEIGHTS/name
        if fetch and not path.exists():
            from huggingface_hub import hf_hub_download
            file=Path(hf_hub_download(LOCK["repo"],name,revision=LOCK["revision"],token=False))
            if digest(file)!=sha:
                raise ValueError("Descarga sin verificar")
            shutil.copyfile(file,path)
        if not path.is_file() or path.is_symlink() or digest(path)!=sha:
            raise ValueError("Falta o se modificó "+name)
    from huggingface_hub import ModelCard
    if ModelCard.load(WEIGHTS/'README.md').data.license!="apache-2.0":
        raise ValueError("Falta la declaración de licencia")


def predict(image):
    import torch
    from transformers import DepthAnythingConfig,DepthAnythingForDepthEstimation,DPTImageProcessor
    from safetensors.torch import load_file
    torch.set_num_threads(4)
    config=DepthAnythingConfig.from_json_file(str(WEIGHTS/'config.json'))
    if config.backbone_config.hidden_size!=384 or config.use_pretrained_backbone:
        raise ValueError("Se requiere la variante Small completa")
    network=DepthAnythingForDepthEstimation(config)
    tensors=load_file(WEIGHTS/'model.safetensors',device='cpu')
    network.load_state_dict(tensors,strict=True)
    network.eval()
    processor=DPTImageProcessor.from_json_file(str(WEIGHTS/'preprocessor_config.json'))
    data=processor(images=image,return_tensors='pt')
    with torch.inference_mode():
        return network(**data).predicted_depth[0].numpy(),len(tensors)


def relief(image,depth,target):
    import cv2
    import numpy as np
    import trimesh
    h,w=image.shape[:2]
    nx,ny=round(w*240/max(w,h)),round(h*240/max(w,h))
    z=cv2.resize(depth,(nx,ny),interpolation=cv2.INTER_AREA)
    x,y=np.meshgrid(np.linspace(-.5,.5,nx),np.linspace(.5*h/w,-.5*h/w,ny))
    pts=np.stack([x,y,z*.23],axis=-1).reshape((-1,3))
    indices=np.arange(nx*ny).reshape((ny,nx))[:-1,:-1].ravel()
    faces=np.vstack([indices[:,None]+offset for offset in ([0,nx,1],[1,nx,nx+1])])
    faces=faces[np.ptp(pts[faces,2],axis=1)<.034]
    colors=cv2.resize(image,(nx,ny),interpolation=cv2.INTER_AREA).reshape(-1,3)
    obj=trimesh.Trimesh(pts,faces,vertex_colors=colors,process=False)
    obj.remove_unreferenced_vertices()
    obj.export(target)
    if len(trimesh.load(target,force='mesh').faces)!=len(faces):
        raise ValueError("Relieve inconsistente")
    return len(faces)


def run(image,base,reference=None):
    import numpy as np
    import cv2
    from PIL import Image
    from scipy.stats import spearmanr
    start=monotonic()
    verify()
    if image.stat().st_size>20_000_000:
        raise ValueError("Imagen demasiado grande")
    with Image.open(image,formats=['PNG','JPEG']) as handle:
        w,h=handle.size
        if w*h>16000000 or min(w,h)<80 or max(w,h)>min(w,h)*2.5:
            raise ValueError("Resolución o proporción fuera del perfil")
        rgb=np.asarray(handle.convert("RGB"))
    raw,n=predict(rgb)
    low,high=np.quantile(raw,[.005,.995])
    if not np.isfinite(raw).all() or high-low<1e-5:
        raise ValueError("Sin contraste de profundidad")
    depth=np.clip((raw-low)/(high-low),0,1)
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        folder=Path(tmp)
        result=dict(model=LOCK["repo"],revision=LOCK["revision"],tensors=n,device="cpu",
            scope="Relieve 2.5D de las superficies visibles. Profundidad relativa sin escala métrica.",
            faces=relief(rgb,depth,folder/"relieve.glb"),image_size=[w,h])
        scalar=cv2.resize(depth,(w,h))
        if not cv2.imwrite(str(folder/"profundidad.png"),np.rint(scalar*65535).astype('uint16')):
            raise ValueError("Error al escribir el mapa")
        if reference:
            truth=np.load(reference,allow_pickle=False)
            observed=cv2.resize(raw,(truth.shape[1],truth.shape[0]),interpolation=cv2.INTER_LINEAR)
            mask=truth>0
            if mask.sum()<200:
                raise ValueError("Faltan rayos de control")
            rho=float(spearmanr(observed[mask],-truth[mask]).statistic)
            result.update(spearman=rho,rays=int(mask.sum()),reference_sha256=digest(reference))
        manifest=dict(stage="gen-depth",seconds=round(monotonic()-start,3),
          inputs=dict(image=digest(image),weights=LOCK["sha256"]["model.safetensors"]),
          sha256={p.name:digest(p) for p in folder.iterdir()},licenses="THIRD_PARTY.md",
          versions={name:version(name) for name in ("torch","safetensors","transformers","huggingface-hub")},
          result=result)
        (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False))
        final=base/"depth"
        if final.exists():
            shutil.rmtree(final)
        folder.rename(final)
    return result
