"""Verify a local run and summarize it without copying site data into source control."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from .setup import digest
from .geometry import read
from .registry import IN_RUN,check
from .pipeline import verify

SAMPLES={'geometry':'editable.glb','zones':'zones.osm','layout':'layout.json','light':'light.json',
         'semantic':'masks/masks.json','terrain':'ground.mesh','exchange':'exchange.json','bim':'spaces.frag',
         'catalog':'review.pdf','routes':'units.json','web':'studio.html','offline':'mobile.json',
         'contract':'quality.xml','delivery':'delivery/studio.html'}

def receipt(project):
    base,out=project/'estate',project/'chain'
    original=verify(base)
    manifest=read(out,'manifest.json')
    if manifest['stage']!='chain' or manifest['inputs']!={'estate':original}:
        raise ValueError('Procedencia incorrecta')
    history=manifest['stages']
    if set(history)!=set(SAMPLES):
        raise ValueError('Faltan etapas')
    samples={'estate':original}
    verified={'estate':{'manifest.json':original}}
    hashes={}
    for stage,entry in history.items():
        if not entry['inputs'] or any(verified.get(i)!=h for i,h in entry['inputs'].items()):
            raise ValueError('Relación entre etapas inválida')
        for k,sha in entry['sha256'].items():
            target=out/k
            if (k in hashes or target.is_symlink() or not target.resolve().is_relative_to(out.resolve())
                or digest(target)!=sha):
                raise ValueError('Salida modificada o externa')
            hashes[k]=sha
        samples[stage]=entry['sha256'][SAMPLES[stage]]
        verified[stage]=entry['sha256']
    if hashes!=manifest['sha256']:
        raise ValueError('Salidas sin registrar')
    source=read(base,'manifest.json')
    tests=ET.parse(out/'quality.xml')
    q=read(out,'mobile.json')
    metrics=read(out,'exchange.json')
    seg=read(out,'masks/masks.json')
    if (manifest['result']['network']!='AF_UNIX only' or q['difference']>=330 or
        not all(q[k] for k in ('three','interactiveMap','mask','priceReload','statusReload','soundControl'))
        or len(q['files'])!=6 or metrics['optics']['labels']!=q['units']):
        raise ValueError('No se acreditó la salida local')
    result=dict(ids=sorted(IN_RUN),artifacts=samples,transfer=samples['delivery'],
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
