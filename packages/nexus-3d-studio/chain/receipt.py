"""Verify a local run and summarize it without copying site data into source control."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from .setup import digest
from .geometry import read
from .registry import used,check
from .graph import graph
from .pipeline import verify

SAMPLES={'plot':'huellas.dwg','survey':'survey/terreno.glb','fit':'fit/color.sog',
         'miniature':'maqueta-1-200.stl','inspect':'recorrido.glb','walk':'walk.json',
         'performance':'performance.json','geometry':'editable.glb','zones':'zones.osm','layout':'layout.json','light':'light.json',
         'semantic':'masks/masks.json','terrain':'ground.mesh','exchange':'exchange.json','bim':'spaces.frag',
         'catalog':'review.pdf','routes':'units.json','web':'studio.html','offline':'mobile.json',
         'contract':'quality.xml','delivery':'delivery/studio.html'}

def receipt(project):
    base,out=project/'estate',project/'chain'
    original=verify(base)
    if out.is_symlink() or (out/'manifest.json').is_symlink():
        raise ValueError('Destino externo')
    manifest=read(out,'manifest.json')
    if manifest['stage']!='chain' or manifest['inputs']!={'estate':original}:
        raise ValueError('Procedencia incorrecta')
    history=manifest['stages']
    mode=manifest['mode']
    field=mode!='plan'
    order=graph(field)
    if list(history)!=list(order):
        raise ValueError('Faltan etapas')
    samples={'estate':original}
    verified={'estate':{'manifest.json':original}}
    hashes={}
    for stage,entry in history.items():
        if list(entry['inputs'])!=order[stage] or any(verified.get(i)!=h for i,h in entry['inputs'].items()):
            raise ValueError('Relación entre etapas inválida')
        for k,sha in entry['sha256'].items():
            target=out/k
            if (k in hashes or target.is_symlink() or not target.resolve().is_relative_to(out.resolve())
                or digest(target)!=sha):
                raise ValueError('Salida modificada o externa')
            hashes[k]=sha
        samples[stage]=entry['sha256'][SAMPLES[stage]]
        verified[stage]=entry['sha256']
    contents={str(f.relative_to(out)) for f in out.rglob('*') if f.is_file()}
    if (hashes!=manifest['sha256'] or contents!=set(hashes)|{'manifest.json'}
        or any(f.is_symlink() for f in out.rglob('*'))):
        raise ValueError('Salidas sin registrar')
    source=read(base,'manifest.json')
    tests=ET.parse(out/'quality.xml')
    q=read(out,'mobile.json')
    metrics=read(out,'exchange.json')
    seg=read(out,'masks/masks.json')
    perf=read(out,'performance.json')
    cad=read(out,'plot.json')
    shell=read(out,'shell.json')
    camera=read(out,'camera.json')
    if (manifest['result']['mobile']!=q or not perf['browserPipe'] or perf['blocked'] or perf['sha256']!=samples['web']
        or shell['sha256']!=samples['miniature'] or cad['dwg']!=samples['plot']
        or cad['source']!=source['sha256']['conjunto.dxf'] or camera['errors'] or camera['tracks']!=2
        or camera['stops']!=[r['pose'] for r in read(out,'walk.json')['stops']]):
        raise ValueError('Enlace roto entre el plano y la entrega')
    surface=None
    if field:
        quality=read(out,'survey/quality.json')
        fit=read(out,'fit/metrics.json')
        survey=read(out,'survey/manifest.json')
        ref=read(out,'reference.json')
        if (not fit['accepted'] or survey['inputs']['scene']!=hashes['plot.json']
            or survey['inputs']['building']!=source['sha256']['master.glb']
            or read(out,'fit/manifest.json')['inputs']['survey']!=hashes['survey/manifest.json']
            or ref['dwg']!=samples['plot'] or ref['survey']!=hashes['survey/manifest.json']
            or ref['validated'] or ref['synthetic']!=quality['synthetic'] or quality['uploaded']
            or read(out,'inspection.json')['splats']['count']!=q['samples']):
            raise ValueError('Terreno o nube de otro proyecto')
        surface=dict(synthetic=quality['synthetic'],registered=quality['registered'],
                     max_error_m=max(quality['check_m']),gap_m=quality['max_gap_m'],
                     gain_db=round(fit['fit_psnr_db']-fit['initial_psnr_db'],5),
                     samples=quality['mesh']['splats'],displayed=q['samples'])
    if (manifest['result']['network']!='AF_UNIX only' or q['difference']>=330 or
        not all(q[k] for k in ('three','interactiveMap','mask','priceReload','statusReload','soundControl'))
        or metrics['optics']['labels']!=q['units']):
        raise ValueError('No se acreditó la salida local')
    result=dict(ids=sorted(used(mode)),mode=mode,field=surface,shared=q['shared'] and q['sourceSaved'] and q['portableReload'],
        shell_errors=shell['boundaries']+shell['nonmanifold'],shell_triangles=shell['triangles'],
        cad_contours=cad['rings'],cad_warnings=len(cad['warnings']),camera_stops=len(camera['stops']),
        performance=perf['performance'],accessibility=perf['accessibility'],lcp_ms=perf['lcpMs'],
        artifacts=samples,transfer=samples['delivery'],
        versions={'node':manifest['versions']['node'],'python':manifest['versions']['python'],
                  'onnxruntime':manifest['versions']['packages']['onnxruntime']},
        seconds={'estate':source['seconds'],'chain':manifest['seconds']},outputs=len(hashes),
        errors=(metrics['glbErrors']+metrics['tiles']['errors']+len(q['errors'])+len(q['network'])+
                len(tests.findall('.//failure'))+len(tests.findall('.//error'))+len(tests.findall('.//skipped'))),
        network=manifest['result']['network'],offline=q['offline'],units=q['units'],pdfs=metrics['cards'],
        zones=metrics['rooms'],bim_rooms=read(out,'bim.json')['rooms'],mean_iou=seg['mean_iou'],
        features=seg['features'],conditioning=seg['conditioning'],
        triangles=metrics['triangles'],compressed=metrics['relief'],objects=metrics['objects']['hits'],
        reload_pixel_difference=q['difference'],verified_downloads=len(q['files']),
        contracts_passed=len(tests.findall('.//testcase')),published=manifest['result']['published'],
        field_validated=manifest['result']['field_validated'])
    check(result)
    return result
