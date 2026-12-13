"""Resume a complete verified base, then atomically deliver one offline viewer."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from chain.setup import digest, ROOT
from chain.offline import isolate, verify as network_check
from chain.geometry import read, write
from chain.pipeline import files
from chain.receipt import receipt
from .registry import FILES, OPS, check, extra
from .setup import verify, HERE


def graph(field):
    graph = {'ids':['chain','estate'], 'shutters':['estate'], 'motion':['chain','estate'], 'matte':['estate'], 'sun':['estate'], 'garden':['estate']}
    if field:
        graph.update(las=['chain'], quads=['chain'])
    graph['viewer'] = ['chain','estate',*graph]
    graph['interaction'] = ['viewer','chain']
    graph['audit'] = ['viewer']
    return graph


def inputs(project):
    return {s:digest(project / s / 'manifest.json') for s in ['estate', 'chain']}


def build(project):
    isolate()
    project = project.absolute()
    target = project / 'plus'
    if target.exists() or target.is_symlink():
        raise FileExistsError('Conserva el historial en una versión nueva')
    tools = verify()
    start = time.monotonic()
    base = receipt(project)
    hashes = inputs(project)
    estate, chain = project / 'estate', project / 'chain'
    field = base['mode'] != 'plan'
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='3')
    sys.dont_write_bytecode = True
    from . import garden, light, terrain, engineering
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        out = Path(tmp) / 'plus'
        out.mkdir()
        def run(*args):
            subprocess.run(args, env=env, cwd=ROOT, check=True, timeout=420, stdout=sys.stderr)
        def timed(label, fn, *args):
            before = time.monotonic()
            print(label, file=sys.stderr, flush=True)
            fn(*args)
            seconds[label] = round(time.monotonic()-before, 4)
        seconds = {}
        timed('ids', engineering.ids, project, out)
        timed('shutters', engineering.mechanism, estate, out)
        timed('vision', run, sys.executable, '-B', '-m', 'plus.vision', project, out)
        timed('sun', light.solar, estate, out)
        timed('garden', garden.build, estate, out)
        if field:
            timed('las', terrain.cloud, chain, out)
            timed('quads', terrain.remesh, chain, out)
        timed('viewer', run, 'node', 'bundle.mjs', 'estate', out / 'studio.html',
              estate / 'site.json', estate, chain, 'plus')
        timed('interaction', run, 'node', 'chain/verify.mjs', out, chain)
        timed('audit', run, 'node', 'chain/performance.mjs', out)
        network_check()
        if inputs(project) != hashes or base != receipt(project):
            raise ValueError('El proyecto cambió durante la ejecución')
        data = files(out)
        stages = {}
        sources = hashes.copy()
        for key, deps in graph(field).items():
            stages[key] = dict(inputs={i:sources[i] for i in deps}, output=data[FILES[key]])
            sources[key] = data[FILES[key]]
        write(out, 'manifest.json', dict(stage='plus', mode=base['mode'], inputs=hashes, stages=stages,
            network='AF_UNIX only', published=False, field_validated=False, sha256=data,
            tools=tools, lock=digest(HERE / 'lock.json'), licenses='THIRD_PARTY.md',
            versions=dict(python=sys.version.split()[0], node=subprocess.check_output(['node','--version'],text=True).strip(),
                          sources=read(HERE,'lock.json')['files']),
            timings=seconds, seconds=round(time.monotonic()-start, 3)))
        proof = summarize(project, out, base)
        out.rename(target)
    return proof


def summarize(project, out, base):
    if out.is_symlink() or any(p.is_symlink() for p in out.rglob('*')):
        raise ValueError('Salida externa')
    manifest = read(out, 'manifest.json')
    mode = base['mode']
    data = files(out)
    data.pop('manifest.json')
    if (manifest['stage'] != 'plus' or manifest['mode'] != mode or manifest['inputs'] != inputs(project)
            or manifest['lock'] != digest(HERE / 'lock.json') or manifest['sha256'] != data
            or manifest['versions']['sources'] != read(HERE,'lock.json')['files']):
        raise ValueError('Proyecto, herramientas o archivos modificados')
    hashes = manifest['inputs'].copy()
    stages = graph(mode != 'plan')
    if list(manifest['stages']) != list(stages):
        raise ValueError('Etapas incompletas')
    for key, deps in stages.items():
        if manifest['stages'][key] != dict(inputs={i:hashes[i] for i in deps}, output=data[FILES[key]]):
            raise ValueError('Vínculo de etapa roto')
        hashes[key] = data[FILES[key]]
    q, perf, gltf, track, sun, garden, matte = (read(out, k+'.json') for k in
        ['mobile','performance','gltf','track','sun','garden','matte'])
    motion, ids = read(out,'motion.json'), read(out,'ids.json')
    if (ids['status'] != 'Ok' or ids['matched'] != base['zones'] or motion['physical_validation']
            or any(b['stop_deg'] != motion['angles'][b['limit']] for b in motion['banks'])):
        raise ValueError('Revisar la especificación de espacios o la cinemática')
    terrain = None if mode == 'plan' else {**read(out,'cloud.json'), **read(out,'retopo.json')}
    old = read(project/'chain','mobile.json')
    expected = set(old['files']) | {FILES[OPS[n][0]] for n in extra(mode) if n in (55,74,75,134,137,149)}
    if (set(q['files']) != expected or q['difference'] >= 330 or q['samples'] != old['samples']
            or q['stops'] != q['units'] or q['units'] != base['units'] or sun['grid'] != 9
            or track['order'] != [u['n'] for u in read(project/'chain','walk.json')['stops']]
            or set(sun['units']) != set(map(str,track['order'])) or not perf['browserPipe']
            or perf['sha256'] != data['studio.html'] or not all(q[k] for k in
               ['three','plan','mask','soundControl','interactiveMap','sun','garden','track','cutout','slats'])):
        raise ValueError('El visor no reproduce el estudio')
    row = dict(ids=sorted(set(base['ids']) | extra(mode)), added=sorted(extra(mode)), mode=mode,
        network=manifest['network'], published=manifest['published'], field_validated=manifest['field_validated'],
        base_manifest=hashes['chain'], base_viewer=base['transfer'], base_outputs=base['outputs'],
        lock=manifest['lock'], artifacts={k:hashes[k] for k in stages}, viewer=data['studio.html'],
        seconds=manifest['seconds'], outputs=len(data), units=q['units'], offline=q['offline'],
        errors=gltf['errors']+len(q['errors']), requests=len(q['network'])+len(perf['blocked']),
        shared=all(q[k] for k in ['shared','priceReload','statusReload','sourceSaved','portableReload']),
        downloads=len(q['files']), performance=perf['performance'], accessibility=perf['accessibility'],
        lcp_ms=perf['lcpMs'], frames=len(track['frames']), max_ndc=track['max_ndc'],
        initial_loss=track['initial'], loss=track['final'], matte_fraction=matte['area'], tensors=matte['tensors'],
        plants=garden['instances'], north_verified=sun['verified'], rays=sun['rays'],
        names_matched=ids['matched'], angles=len(motion['angles']), banks=len(motion['banks']),
        limited=sum(b['limit'] < len(motion['angles'])-1 for b in motion['banks']),
        terraces=sum(map(len, sun['units'].values())), terrain=terrain)
    check(row)
    return row


def verify_project(project):
    isolate()
    return summarize(project, project/'plus', receipt(project))
