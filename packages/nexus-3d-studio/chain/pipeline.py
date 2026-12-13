"""Compose isolated CPU stages and commit their output only after offline QA."""
import os
import sys
import subprocess
import tempfile
import time
import json
from pathlib import Path
from .geometry import read,write
from .setup import ROOT,NATIVE,binaries,weights,digest,pin,PBR,PBR_SHA
from .delivery import local_copy,copy

def preflight():
    from .addons import check
    check()
    binaries()
    weights()
    local_copy()
    pin(NATIVE/'open_pbr_surface.mtlx',PBR,PBR_SHA)
    import importlib.metadata as meta
    for name in ['mujoco','openstudio','mfem','onnxruntime','accelerate','build123d','mitsuba','fastapi','pytest']:
        meta.version(name)
    if not (ROOT/'node_modules/.bin/wrangler').is_file():
        raise ValueError('Faltan módulos locales de Node')

def verify(base):
    from estate import Estate,report,solids
    required={'site.json','audit.json','master.step','master.glb','coast.png','fichas.pdf','parts.json','pins.json',
              'visual.json','beauty.exr','cover.jpg','panel.html','depth/manifest.json','depth/profundidad.png',
              'depth/relieve.glb','rays.npy','conjunto.dxf','planta.pdf'}
    if base.is_symlink() or (base/'manifest.json').is_symlink():
        raise ValueError('Entrada externa')
    info=read(base,'manifest.json')
    if info['stage']!='estate' or not required.issubset(info['sha256']):
        raise ValueError('Manifiesto incompleto')
    for key,value in info['sha256'].items():
        file=base/key
        if file.is_symlink() or not file.resolve().is_relative_to(base.resolve()) or digest(file)!=value:
            raise ValueError('Entrada alterada o externa')
    source=Estate.model_validate_json((base/'site.json').read_bytes())
    if (info['source_sha256']!=info['sha256']['site.json'] or report(source)!=read(base,'audit.json')
        or solids(source)!=read(base,'parts.json')
        or read(base,'depth/manifest.json')['inputs']['image']!=info['sha256']['coast.png']):
        raise ValueError('Geometría o render ajeno al proyecto')
    return digest(base/'manifest.json')

def files(root):
    return {str(p.relative_to(root)):digest(p) for p in sorted(root.rglob('*')) if p.is_file()}

def link(project,demo_terrain=False,capture=None):
    from .graph import graph
    if demo_terrain and capture:
        raise ValueError('Selecciona una sola fuente de terreno')
    mode='demo' if demo_terrain else 'capture' if capture else 'plan'
    steps=graph(mode!='plan')
    from .offline import isolate
    isolate()
    project=project.absolute()
    base=project/'estate'
    target=project/'chain'
    if target.exists() or target.is_symlink():
        raise FileExistsError('Usa una versión nueva para conservar el historial')
    preflight()
    source=verify(base)
    started=time.monotonic()
    env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1','HF_HUB_OFFLINE':'1',
         'N3D_PYTHON':sys.executable,'TRANSFORMERS_OFFLINE':'1'}
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        out=Path(tmp)/'work'
        out.mkdir()
        history={}
        hashes={}
        def step(label,fn):
            inputs=steps[label]
            nonlocal hashes
            print('3D · '+label,flush=True)
            start=time.monotonic()
            refs={i:history[i]['sha256'] if i!='estate' else {'manifest.json':source} for i in inputs}
            if files(out)!=hashes or ('estate' in inputs and verify(base)!=source):
                raise ValueError('Las entradas cambiaron antes de '+label)
            fn()
            current=files(out)
            if any(current.get(k)!=v for k,v in hashes.items()):
                raise ValueError('Una etapa modificó un resultado anterior')
            produced={k:v for k,v in current.items() if k not in hashes}
            if not produced:
                raise ValueError('Etapa sin salidas')
            history[label]=dict(inputs=refs,sha256=produced,seconds=round(time.monotonic()-start,3))
            hashes=current
        def run(label,*cmd):
            step(label,lambda:subprocess.run(cmd,cwd=ROOT,env=env,timeout=900,check=True))
        for name in ('plot','geometry','zones','layout','light','semantic','terrain'):
            run(name,sys.executable,'-m','chain.pipeline',name,base,out)
        run('exchange','node','chain/exchange.mjs',base,out)
        run('bim','node','chain/bim.cjs',out)
        run('catalog',sys.executable,'-m','chain.pipeline','catalog',base,out)
        run('routes','node','chain/connect.mjs',out)
        if mode!='plan':
            folder=Path(tmp)/'fixture' if demo_terrain else capture.resolve(strict=True)
            for stage in ['survey','fit']:
                run(stage,sys.executable,'-m','chain.flight',stage,base,out,mode,folder)
        for stage in ('miniature','inspect'):
            run(stage,sys.executable,'-m','chain.integrate',stage,base,out)
        run('walk',sys.executable,'-m','chain.pipeline','walk',base,out)
        run('web','node','bundle.mjs','estate',out/'studio.html',base/'site.json',base,out)
        run('offline','node','chain/verify.mjs',out)
        run('performance','node','chain/performance.mjs',out)
        env['N3D_CONTRACT_DIR']=str(out)
        run('contract',sys.executable,'-m','pytest','-q','chain/contracts.py',
            '--junitxml='+str(out/'quality.xml'),'-p','no:cacheprovider')
        step('delivery',lambda:copy(out/'studio.html',out/'delivery'/'studio.html'))
        if list(history)!=list(steps):
            raise ValueError('Faltan etapas')
        if verify(base)!=source:
            raise ValueError('La maqueta cambió durante la ejecución')
        import importlib.metadata as meta
        result=read(out,'exchange.json')
        result.update(mobile=read(out,'mobile.json'),mean_iou=read(out,'masks/masks.json')['mean_iou'],
                      published=False,field_validated=False,network="AF_UNIX only")
        write(out,'manifest.json',dict(stage='chain',mode=mode,seconds=round(time.monotonic()-started,2),
            inputs={'estate':source},licenses='THIRD_PARTY.md',toolchain={k:digest(ROOT/k) for k in
                ('uv.lock','package-lock.json','chain/assets.json','chain/addons.json','THIRD_PARTY.md')},
            versions=dict(python=sys.version.split()[0],node=subprocess.check_output(['node','-v'],text=True).strip(),
                          packages={d.name:d.version for d in meta.distributions()},
                          javascript=read(ROOT,'package.json')['dependencies']),
            stages=history,sha256=hashes,result=result))
        out.rename(target)
    return result

if __name__=='__main__':
    from importlib import import_module
    name,src,dst=sys.argv[1:]
    from .offline import verify as verify_isolation
    verify_isolation()
    if name not in {'walk','plot','geometry','semantic','light','zones','catalog','layout','terrain'}:
        raise ValueError('Etapa no disponible')
    if name=='semantic':
        from .semantic import evaluate
        folder=Path(dst)/'masks'
        folder.mkdir()
        evaluate(Path(src),folder)
    else:
        import_module('chain.'+name).build(Path(src),Path(dst))
