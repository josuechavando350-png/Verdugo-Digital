"""Offline calibrated survey. Runs only on explicit local inputs and CPU."""
from pathlib import Path
import json
import subprocess
import tempfile
from time import monotonic
from typing import Literal
from importlib.metadata import version

from pydantic import Field, model_validator
import numpy as np
from spec import Strict, read
from capture import fingerprint, inspect_capture

ROOT=Path(__file__).resolve().parent
VIEWS=40


class Control(Strict):
    xyz: tuple[float,float,float]
    views: list[tuple[int,float,float]] = Field(min_length=2,max_length=VIEWS)
    check: bool


class Calibration(Strict):
    synthetic: bool
    video_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    width: int = Field(ge=320,le=4096)
    height: int = Field(ge=240,le=4096)
    focal_px: float = Field(ge=100,le=18000)
    unit: Literal["m","cm","mm"]
    controls: list[Control] = Field(min_length=4,max_length=100)

    @model_validator(mode="after")
    def validate_views(self):
        if sum(not p.check for p in self.controls)<3 or not any(p.check for p in self.controls):
            raise ValueError("Faltan tres controles de ajuste y un control independiente")
        for p in self.controls:
            if len({v[0] for v in p.views}) != len(p.views):
                raise ValueError("Vista repetida")
            for k,u,v in p.views:
                if not (0<=k<VIEWS and 0<=u<self.width and 0<=v<self.height):
                    raise ValueError("Observación fuera de la imagen")
        return self

    def metres(self):
        from pint import UnitRegistry
        u=UnitRegistry()
        xyz=np.array([p.xyz for p in self.controls])
        return u.Quantity(xyz,self.unit).to("m").magnitude


def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+"\n")


def frames(video,cal,out):
    import cv2
    out.mkdir()
    cv2.setNumThreads(2)
    cap=cv2.VideoCapture(str(video))
    try:
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not np.isfinite(fps) or not 1<=fps<=240:
            raise ValueError("Cadencia desconocida")
        frames=[]
        for i in range(VIEWS):
            if not cap.set(cv2.CAP_PROP_POS_MSEC,3000.*i):
                raise ValueError("No se pudo seleccionar el instante")
            ok,pic=cap.read()
            if not ok or pic.shape[:2]!=(cal.height,cal.width):
                raise ValueError("El video no corresponde a la calibración")
            if not cv2.imwrite(str(out/f"{i:03}.png"),pic):
                raise ValueError("No se pudo guardar la muestra")
            frames.append(cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY))
        changes=[float(np.mean(cv2.absdiff(a,b))) for a,b in zip(frames,frames[1:])]
        if np.median(changes)<1:
            raise ValueError("No hay suficiente movimiento")
    finally:
        cap.release()


def solve(images,cal,workspace,out):
    import pycolmap as col
    database=workspace/"tracks.db"
    read_opt=col.ImageReaderOptions()
    read_opt.camera_model="PINHOLE"
    read_opt.camera_params=f"{cal.focal_px},{cal.focal_px},{cal.width/2},{cal.height/2}"
    extract=col.FeatureExtractionOptions()
    extract.num_threads=4
    extract.max_image_size=1200
    extract.sift.max_num_features=2700
    col.extract_features(database,images,camera_mode=col.CameraMode.SINGLE,reader_options=read_opt,
                         extraction_options=extract,device=col.Device.cpu)
    match=col.FeatureMatchingOptions()
    match.num_threads=4
    pairing=col.SequentialPairingOptions()
    pairing.overlap=7
    pairing.quadratic_overlap=False
    pairing.loop_detection=False
    col.match_sequential(database,matching_options=match,pairing_options=pairing,device=col.Device.cpu)
    opts=col.IncrementalPipelineOptions()
    opts.multiple_models=False
    opts.num_threads=4
    opts.random_seed=45
    opts.ba_refine_focal_length=False
    opts.ba_refine_extra_params=False
    opts.mapper.init_min_tri_angle=7
    opts.mapper.abs_pose_refine_focal_length=False
    opts.mapper.abs_pose_refine_extra_params=False
    out.mkdir()
    models=col.incremental_mapping(database,images,out,options=opts)
    if not models:
        raise ValueError("COLMAP no pudo reconstruir la secuencia")
    rec=max(models.values(),key=lambda model:model.num_reg_images())
    if rec.num_reg_images()<int(.75*VIEWS) or rec.num_points3D()<400:
        raise ValueError("La reconstrucción es demasiado dispersa")
    return rec


def triangulate(point,cameras):
    rows=[]
    for i,x,y in point.views:
        if i in cameras:
            P=cameras[i]
            rows.extend([x*P[2]-P[0],y*P[2]-P[1]])
    if len(rows)<4:
        raise ValueError("Control sin dos cámaras registradas")
    _,s,v=np.linalg.svd(rows)
    if s[-2]<1e-7 or abs(v[-1,-1])<1e-10:
        raise ValueError("Triangulación degenerada")
    p=v[-1]/v[-1,-1]
    errors=[]
    for i,x,y in point.views:
        if i in cameras:
            a,b,c=cameras[i]@p
            if c<=0:
                raise ValueError("Punto detrás de la cámara")
            errors.append(np.hypot(a/c-x,b/c-y))
    if max(errors)>3:
        raise ValueError("Control con error de reproyección superior a 3 px")
    return p[:3]


def align(cal,cameras):
    raw=np.array([triangulate(p,cameras) for p in cal.controls])
    truth=cal.metres()
    fit=np.array([not p.check for p in cal.controls])
    center=raw[fit].mean(axis=0)
    target=truth[fit].mean(axis=0)
    x,y=raw[fit]-center,truth[fit]-target
    if np.linalg.matrix_rank(x)<2 or np.linalg.matrix_rank(y)<2:
        raise ValueError("Controles colineales")
    u,d,vt=np.linalg.svd(x.T@y)
    parity=np.sign(np.linalg.det(u@vt))
    rotation=u@np.diag([1.,1.,parity])@vt
    factor=float((d[0]+d[1]+parity*d[2])/(x*x).sum())
    offset=target-center@rotation*factor
    if not np.isfinite(factor) or factor<=0:
        raise ValueError("Escala no válida")
    residuals=np.linalg.norm(raw@rotation*factor+offset-truth,axis=1)
    if not np.isfinite(residuals).all() or residuals.max()>.15:
        raise ValueError("Control con desviación superior a 15 cm")
    return rotation,factor,offset,dict(fit_m=residuals[fit].tolist(),check_m=residuals[~fit].tolist(),
        metres_per_unit=factor,rotation=rotation.tolist(),translation=offset.tolist())


def recover(rec,cal):
    cameras={int(Path(im.name).stem):im.camera.calibration_matrix()@im.cam_from_world().matrix()
             for im in rec.images.values()}
    rot,factor,offset,report=align(cal,cameras)
    points=[p for p in rec.points3D.values() if p.track.length()>=3 and p.error<=1.5]
    if len(points)<350:
        raise ValueError("Faltan correspondencias fiables")
    xyz=np.array([p.xyz for p in points])@rot*factor+offset
    colors=np.array([p.color for p in points])
    report.update(registered=len(cameras),views=VIEWS,sparse_points=rec.num_points3D(),
                  reliable_tracks=len(points),reprojection_px=float(rec.compute_mean_reprojection_error()))
    return xyz,colors,report


def run_survey(video,control_path,scene_path,base):
    import ground
    if control_path.stat().st_size>500_000:
        raise ValueError("Archivo de referencia demasiado grande")
    scene=read(scene_path)
    model_root=ROOT/"out"/scene.project
    building=model_root/"web/site/building.glb"
    site=json.loads((model_root/"web/manifest.json").read_bytes())
    if site["scene_sha256"]!=fingerprint(scene_path) or site["sha256"]["site/building.glb"]!=fingerprint(building):
        raise ValueError("Regenera primero el edificio")
    w,h=ground.footprint(building,scene.building)
    return reconstruct(video,control_path,scene_path,building,base,scene.site,scene.project,w,h)


def reconstruct(video,control_path,scene_path,building,base,site,project,w,h,plot=None):
    import ground
    import shutil
    start=monotonic()
    if control_path.stat().st_size>500_000:
        raise ValueError("Archivo de referencia demasiado grande")
    inputs=dict(video=fingerprint(video),controls=fingerprint(control_path),
                scene=fingerprint(scene_path),building=fingerprint(building))
    cal=Calibration.model_validate_json(control_path.read_bytes())
    if inputs["video"]!=cal.video_sha256:
        raise ValueError("Los controles son de otra grabación")
    fit=cal.metres()[[not p.check for p in cal.controls]]
    reference=float(np.linalg.norm(fit[0]-fit[1]))
    probe=inspect_capture(video,base,reference)
    if probe["reasons"]:
        raise ValueError(", ".join(probe["reasons"]))
    with tempfile.TemporaryDirectory(dir=base) as path:
        temp=Path(path)
        out=temp/"survey"
        out.mkdir()
        images=temp/"photos"
        frames(video,cal,images)
        rec=solve(images,cal,temp,out/"sparse")
        xyz,rgb,report=recover(rec,cal)
        pts=ground.filter_cloud(xyz,rgb,out)
        grid,gap=ground.terrain_grid(pts,w,h,plot)
        grid,flow=ground.refine(grid,images,rec,report)
        img=ground.ortho(grid,images,rec,report,out)
        report.update(synthetic=cal.synthetic,filtered=len(pts),max_gap_m=gap,flow=flow,
            grid=ground.raster(grid,site,out,temp),earthwork=ground.earthwork(grid,w,h,plot),
            mesh=ground.export_mesh(grid,img,out),lower=grid[0,0,:2].tolist(),upper=grid[-1,-1,:2].tolist(),
            elevation_range_m=[float(grid[:,:,2].min()),float(grid[:,:,2].max())],
            trained=False,uploaded=False,scene=project)
        np.save(out/"surface.npy",grid,allow_pickle=False)
        write(out/"quality.json",report)
        for k,src in zip(inputs,(video,control_path,scene_path,building)):
            if fingerprint(src)!=inputs[k]:
                raise ValueError("Cambió un archivo durante el trabajo")
        versions={p:version(p) for p in ("opencv-python-headless","pycolmap","open3d-cpu","numpy",
                                         "scipy","trimesh","manifold3d","pint")}
        versions["splat-transform"]=json.loads((ROOT/"node_modules/@playcanvas/splat-transform/package.json").read_text())["version"]
        versions["GDAL"]=subprocess.check_output(["gdalinfo","--version"],text=True).strip()
        write(out/"manifest.json",dict(stage="survey",versions=versions,inputs=inputs,seconds=round(monotonic()-start,2),
               licenses="THIRD_PARTY.md",lock={k:fingerprint(ROOT/k) for k in ["uv.lock","package-lock.json"]},
               sha256={str(p.relative_to(out)):fingerprint(p) for p in sorted(out.rglob("*")) if p.is_file()}))
        dest=base/"survey"
        if dest.exists():
            if dest.is_symlink() or not (dest/"manifest.json").is_file():
                raise ValueError("Carpeta no administrada")
            shutil.move(dest,temp/"previous")
        out.rename(dest)
    return dest
