"""Prepare only the reviewed components. No model loader from a candidate repository."""
import ast
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

from chain.offline import isolate
from chain.setup import ROOT, ASSETS, digest

HERE = ROOT / 'forge'
CACHE = ASSETS / 'forge'
TOOLS = ASSETS / 'forge-tools'
LOCK = json.loads((HERE / 'lock.json').read_text())
BLENDER = 'blender-4.3.2-linux-x64'
# Explicit allowlist of functions from pinned files. Packages with optional
# training, model-loading or CUDA dependencies are never imported wholesale.
PARTS = {
    '1-sampling.py': 'center_crop_to_multiple_of_x cap_pixels cap_min_pixels to_rgb default_images_prep default_prep',
    '4-knn.py': 'KnnModule',
    '6-utils.py': 'get_ray_directions get_rays get_spherical_cameras',
    '7-inference_utils.py': 'find_mesh_grid_coordinates_fast_gpu',
    '8-smoothing.py': 'smooth_gaussian_gpu',
    '9-sampler.py': 'sample_surface',
    '72-sift.py': 'filter_dog_point sift_to_rootsift run_opencv_sift',
    '152-utils.py': 'best_output_size',
    '153-extract_subimages.py': 'worker',
    '157-refinement.py': '_pyrdown _pyrdown_mask _erode_mask',
    '200-__init__.py': 'psnr l2',
}
PREAMBLE = """from __future__ import annotations
from typing import *
import os.path as osp
import math
import torch
from torch.nn import functional as F
from torch.nn.functional import softmax,one_hot
import torchvision
from kornia.filters import gaussian_blur2d
from kornia.morphology import erosion
from PIL import Image
import cv2
import numpy as np
"""


def fetch():
    CACHE.mkdir(exist_ok=True, parents=True)
    with (ROOT/'reference-lock.csv').open() as f:
        refs = {r['id']+'.license':r['license_sha256'] for r in csv.DictReader(f)}
    for key, item in LOCK.items():
        dst = CACHE/key
        if dst.is_symlink() or CACHE.is_symlink() or dst.parent != CACHE:
            raise ValueError('Ruta externa')
        if key in refs and refs[key] != item['sha256']:
            raise ValueError('Licencia distinta de la revisión fijada')
        if not dst.exists():
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                file = Path(tmp)/'download'
                with urllib.request.urlopen(item['url'],timeout=180) as src, file.open('wb') as out:
                    while buf := src.read(1048576):
                        if out.tell()+len(buf) > 390_000_000:
                            raise ValueError('Archivo excesivo')
                        out.write(buf)
                if digest(file) != item['sha256']:
                    raise ValueError('Descarga alterada '+key)
                file.rename(dst)
        if digest(dst) != item['sha256']:
            raise ValueError('Recurso modificado '+key)


def prepare_code(dest):
    sources = [PREAMBLE]
    for name, members in PARTS.items():
        raw = (CACHE/name).read_text()
        for key in members.split():
            fn, = [v for v in ast.parse(raw).body if isinstance(v,(ast.FunctionDef,ast.ClassDef)) and v.name==key]
            sources.append(ast.get_source_segment(raw,fn))
    (dest/'algorithms.py').write_text('\n\n'.join(sources))
    (dest/'geocalib').mkdir()
    for name in ('camera','gravity','misc','utils'):
        shutil.copyfile(CACHE/f'155-{name}.py', dest/f'geocalib/{name}.py')
    for src, target in [('146-npz.py','ovoxel.py'),('5-geometry.py','geometry3.py'),
                        ('154-warplayer.py','flow.py'),('90-xr_linear.h','xr_linear.h'),
                        ('sal.h','sal.h'),('84-metal.osl','metal.osl')]:
        shutil.copyfile(CACHE/src,dest/target)
    (dest/'openxr').mkdir()
    for src,target in [('xrh','openxr.h'),('xrp','openxr_platform_defines.h')]:
        shutil.copyfile(CACHE/src,dest/'openxr'/target)
    # Keep PBRT's spectral function, using standard CPU math instead of its fast approximations.
    raw = (CACHE/'85-spectrum.h').read_text()
    body = raw[raw.index('inline Float Blackbody('):].split('\n}',1)[0]+'\n}'
    body = body.replace('Float','double').replace('Pow<5>(l)','std::pow(l,5)').replace('FastExp','std::exp')
    (dest/'radiance.inc').write_text(body.replace('CHECK(!IsNaN(Le));','assert(std::isfinite(Le));'))
    # Use the numeric part of Triton's classification response with an in-memory
    # score vector. The response label callback belongs to the network server.
    text = (CACHE/'45-classification.cc').read_text()
    rank = text[text.index('  std::vector<size_t> idx'):text.index('    const char* label;')]
    (dest/'rank.inc').write_text(text[:text.index('#include')]+"""
using namespace std;
vector<string> classify(const vector<float>& scores) {
    vector<string> output;
    auto* class_strs=&output;
    auto* probs=scores.data();
    size_t element_cnt=scores.size(), req_class_cnt=3;
""" + rank + '\n  }\n  return output;\n}\n')
    (dest/'collection').mkdir()
    (dest/'go.mod').write_text('module local/forge\n\ngo 1.23\n')
    shutil.copyfile(HERE/'queue.go',dest/'queue.go')
    for name in ('priority_queue.go','interface.go'):
        shutil.copyfile(CACHE/('47-'+name),dest/'collection'/name)


def compile_native(dest, work):
    includes = ['atlas/UVAtlas','atlas/UVAtlas/inc','atlas/UVAtlas/isochart','atlas/UVAtlas/geodesics',
                'direct/Inc','headers/include','headers/include/wsl/stubs']
    flags = ['g++','-std=c++17','-O1','-w','-DNDEBUG','-I'+str(dest)]
    flags += ['-I'+str(work/f) for f in includes]
    sources = sorted((work/'atlas/UVAtlas').rglob('*.cpp'))
    subprocess.run([*flags,HERE/'tools.cpp',*sources,'-o',dest/'native'],check=True,timeout=250)
    subprocess.run(['go','build','-buildvcs=false','-o','scheduler','.'],check=True,cwd=dest,timeout=150,
                   env=dict(os.environ,GOTOOLCHAIN='local',GOPROXY='off',GOMAXPROCS='2'))


def fingerprints(dest):
    files = sorted(dest.rglob('*'))
    if dest.is_symlink() or any(p.is_symlink() and not p.resolve().is_relative_to(dest.resolve()) for p in files):
        raise ValueError('Ruta externa en el motor')
    return {str(p.relative_to(dest)):digest(p) for p in files
            if p.is_file() and p!=dest/'proof.json' and '__pycache__' not in p.parts}


def certify(dest):
    data = dict(files=fingerprints(dest),sources={k:digest(HERE/k) for k in ['lock.json','setup.py','queue.go','tools.cpp']})
    (dest/'proof.json').write_text(json.dumps(data,sort_keys=True))


def verify():
    proof = json.loads((TOOLS/'proof.json').read_text())
    if (fingerprints(TOOLS)!=proof['files'] or any(digest(HERE/k)!=v for k,v in proof['sources'].items())
            or any(digest(CACHE/k)!=LOCK[k]['sha256'] for k in ['85-spectrum.cpp','144-chain.json'])):
        raise ValueError('Revisar forge-assets')
    return digest(TOOLS/'proof.json')


def install():
    fetch()
    isolate()
    with tempfile.TemporaryDirectory(dir=ASSETS) as tmp:
        work=Path(tmp)
        dest=work/'compiled'
        dest.mkdir()
        prepare_code(dest)
        for file,name in [('atlas.tgz','atlas'),('direct.tar.gz','direct'),('headers.tar.gz','headers')]:
            with tarfile.open(CACHE/file) as src:
                src.extractall(work/'src',filter='data')
            next((work/'src').iterdir()).rename(work/name)
        with tarfile.open(CACHE/'fil.bin') as src:
            stream=src.extractfile('filament/bin/matc')
            with (dest/'matc').open('wb') as out:
                shutil.copyfileobj(stream,out)
            (dest/'matc').chmod(0o755)
        with tarfile.open(CACHE/'blend.tar.xz') as src:
            src.extractall(dest,filter='data')
        compile_native(dest,work)
        certify(dest)
        if TOOLS.exists():
            TOOLS.rename(work/'previous')
        dest.rename(TOOLS)
    return verify()
