"""Extend a validated project atomically, with per-stage inputs and artifact hashes."""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from chain.geometry import read, write
from chain.offline import isolate, verify as offline
from chain.pipeline import files
from chain.setup import digest, ROOT
from plus.run import verify_project as previous
from plus.setup import verify as plus_tools
from .registry import GRAPH, OPS, check
from .setup import HERE, TOOLS, verify


def inputs(project):
    return {name:digest(project/name/'manifest.json') for name in ('estate','plus')}


def sources():
    inputs=[p for p in HERE.iterdir() if p.is_file()]
    inputs.extend(ROOT/file for file in ['sources.csv','reference-lock.csv','estate/app.tsx',
        'chain/performance.mjs','chain/browser.tsx','chain/journey.tsx','design/geometry.ts','package-lock.json','product.py'])
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(inputs)}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def schedule():
    tasks = [dict(Name=k,Priority=100-i,After=[d for d in deps if d in GRAPH])
             for i,(k,(deps,_)) in enumerate(GRAPH.items())]
    return json.loads(subprocess.check_output([TOOLS/'scheduler'],input=json.dumps(tasks),text=True,timeout=10))


def lineage(order, initial, hashes):
    if sorted(order)!=sorted(GRAPH):
        raise ValueError('Orden de operaciones incompleto')
    seen = initial.copy()
    result = {}
    for key in order:
        deps, names = GRAPH[key]
        if any(d not in seen for d in deps):
            raise ValueError('Etapas fuera de orden')
        record = dict(inputs={k:seen[k] for k in deps},outputs={k:hashes[k] for k in names})
        seen[key] = fingerprint(record)
        result[key] = record
    if set(hashes)!={f for _,group in GRAPH.values() for f in group}:
        raise ValueError('Salidas inesperadas')
    return result


def summarize(project,out,base):
    if out.is_symlink() or any(p.is_symlink() for p in out.rglob('*')):
        raise ValueError('Salida externa')
    manifest = read(out,'manifest.json')
    actual = files(out)
    del actual['manifest.json']
    order = read(out,'orden.json')
    stages = lineage(order,inputs(project),actual)
    if (manifest['stage']!='finish' or manifest['mode']!=base['mode'] or manifest['sha256']!=actual
            or manifest['inputs']!=inputs(project) or manifest['sources']!=sources()
            or manifest['stages']!=stages or list(manifest['stages'])!=order
            or manifest['lock']!=digest(HERE/'lock.json') or manifest['license']!='THIRD_PARTY.md'):
        raise ValueError('Cambió la cadena, el código o una salida')
    cameras = read(out,'camaras.json')
    perf = read(out,'performance.json')
    if (not perf['browserPipe'] or perf['blocked'] or perf['sha256']!=actual['Verdugo-3D.html']
            or perf['bytes']!=(out/'Verdugo-3D.html').stat().st_size):
        raise ValueError('La auditoría no corresponde al estudio')
    with zipfile.ZipFile(out/'proyecto.zip') as delivery:
        names={'conjunto.glb','inventario.csv','proyecto.json','planta.pdf','conjunto.dxf','piezas.json',
               'perfil.json','pieza.glb','pieza.stl','perfil.dxf','LEEME.txt'}
        if (set(delivery.namelist())!=names or len(delivery.infolist())!=len(names)
                or any(file.file_size>100_000_000 for file in delivery.infolist()) or delivery.testzip()
                or json.loads(delivery.read('proyecto.json'))!=read(project/'estate','site.json')
                or any(delivery.read(key)!=(project/'estate'/key).read_bytes() for key in ['planta.pdf','conjunto.dxf'])):
            raise ValueError('El paquete no corresponde al estudio')
    row = dict(mode=base['mode'],original=base['ids'],components=sorted(OPS),ids=sorted(set(base['ids'])|set(OPS)),
           artifacts={k:fingerprint(v) for k,v in stages.items()},previous_viewer=base['viewer'],
           viewer=actual['Verdugo-3D.html'],archive=actual['proyecto.zip'],bytes=perf['bytes'],
           performance=perf['performance'],accessibility=perf['accessibility'],lcp_ms=perf['lcpMs'],lock=manifest['lock'],sources=manifest['sources'],
           seconds=manifest['seconds'],outputs=len(actual),network=manifest['network'],published=manifest['published'],
           field_validated=manifest['field_validated'],new_weights=manifest['new_weights'],
           control=read(out,'control.json'),mesh=read(out,'malla.json'),video=read(out,'video.json'),
           regions=len(read(out,'zonas.json')['boxes']),matches=cameras['matches'],projection_px=cameras['error_px'],
           tiles=read(out,'muestras.json')['tiles'],voxels=read(out,'perfil.json')['voxels'],
           tensors=read(out,'matte.json')['tensors'],plants=base['plants'],units=base['units'])
    check(row)
    return row


def build(project):
    isolate()
    project = project.absolute()
    target = project/'finish'
    if target.exists() or target.is_symlink():
        raise FileExistsError('Conserva la versión existente. Usa un identificador nuevo.')
    base = previous(project)
    original = inputs(project)
    code = sources()
    proof = dict(forge=verify(),plus=plus_tools())
    from . import object as obj, media
    obj.configure()
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        out = Path(tmp)/'finish'
        out.mkdir()
        order = schedule()
        def node(script,*args):
            subprocess.run(['node',HERE/script,out,*args],stdout=sys.stderr,check=True,timeout=210,cwd=ROOT)
        actions = dict(order=lambda:write(out,'orden.json',order),render=lambda:obj.render(project,out),
           segment=lambda:obj.segment(out),extract=lambda:obj.extract(out),palette=lambda:obj.palette(out),
           volume=lambda:obj.volume(out),mesh=lambda:obj.make(out),mobile=lambda:obj.compile_material(out),
           animate=lambda:media.animate(out),layout=lambda:media.layout(project,out),stereo=lambda:media.stereo(project,out),
           viewer=lambda:node('bundle.mjs',project/'plus'),test=lambda:node('verify.mjs',project/'estate'),
           audit=lambda:node(ROOT/'chain/performance.mjs','product'))
        times,hashes = {},{}
        for key in order:
            t = time.monotonic()
            print(key,file=sys.stderr,flush=True)
            actions[key]()
            for f in GRAPH[key][1]:
                if not (out/f).stat().st_size:
                    raise ValueError('Salida vacía')
                hashes[f]=digest(out/f)
            times[key]=round(time.monotonic()-t,3)
        offline()
        if base!=previous(project) or code!=sources() or original!=inputs(project):
            raise ValueError('El estudio cambió durante el proceso')
        write(out,'manifest.json',dict(stage='finish',mode=base['mode'],network='AF_UNIX only',published=False,
          field_validated=False,new_weights=[],license='THIRD_PARTY.md',inputs=original,sources=code,
          tools=proof,lock=digest(HERE/'lock.json'),stages=lineage(order,original,hashes),sha256=hashes,
          seconds=round(time.monotonic()-start,3),timings=times,python=sys.version.split()[0],
          node=subprocess.check_output(['node','--version'],text=True).strip()))
        result=summarize(project,out,base)
        out.rename(target)
    return result


def verify_project(project):
    isolate()
    return summarize(project,project/'finish',previous(project))
