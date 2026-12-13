"""Consolidate a study-scale physical model and validate the web model and cloud."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import numpy as np
from .addons import check,unpack
from .offline import verify
from .setup import HERE,NATIVE,digest
from .geometry import read,write

def miniature(base,out,tmp):
    import trimesh
    pins=check()
    if (out/'reference.json').exists():
        unpack('138',tmp).rename(tmp/'BlenderGIS')
    subprocess.run(['blender','--background','--factory-startup','--disable-autoexec','-t','2',
        '--python-exit-code','1','-P',HERE/'miniature.py','--',base,out,tmp],
        env={**os.environ,'IMAGEIO_NO_INTERNET':'1','PYTHONDONTWRITEBYTECODE':'1'},check=True,timeout=220)
    raw=tmp/'surface.bin'
    topology=json.loads(subprocess.check_output([NATIVE/'shell',raw],timeout=60))
    with raw.open('rb') as f:
        v,t=struct.unpack('<II',f.read(8))
        vertices=np.fromfile(f,'<f4',count=v*3).reshape(-1,3)
        triangles=np.fromfile(f,'<u4',count=t*3).reshape(-1,3)
    scale=read(out,'miniature.json')['scale']
    vertices[:,2]-=vertices[:,2].min()
    mesh=trimesh.Trimesh(vertices=vertices*(1000/scale),faces=triangles,process=False)
    if (not mesh.is_volume or topology['triangles']!=t or topology['boundaries'] or topology['nonmanifold']
        or not np.isfinite(vertices).all()):
        raise ValueError('La superficie no es un volumen cerrado')
    filename=out/'maqueta-1-200.stl'
    mesh.export(filename)
    again=trimesh.load_mesh(filename)
    if not again.is_volume or not np.allclose(again.bounds,mesh.bounds,rtol=0,atol=.001):
        raise ValueError('La exportación de maqueta no conserva las medidas')
    write(out,'shell.json',dict(**topology,mm=mesh.extents.tolist(),volume_mm3=mesh.volume,
        bodies=again.body_count,scale=scale,sha256=digest(filename),pins=pins))

def inspect(out,tmp):
    check()
    if (out/'reference.json').exists():
        from .patches import build
        build(out)
    paths=[unpack(n,tmp) for n in ['198','76']]
    subprocess.run(['node',HERE/'inspect.mjs',out,*paths],check=True,timeout=60)

if __name__=='__main__':
    verify()
    stage,base,out=sys.argv[1:]
    base,out=Path(base).resolve(),Path(out).resolve()
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        if stage=='miniature':
            miniature(base,out,Path(scratch))
        elif stage=='inspect':
            inspect(out,Path(scratch))
        else:
            raise ValueError('Etapa desconocida')
