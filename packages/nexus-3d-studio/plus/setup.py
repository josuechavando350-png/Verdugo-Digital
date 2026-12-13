"""Prepare the extension before opening any project. Linux x86_64, CPython 3.12."""
import ast
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile

from chain.setup import ASSETS, ROOT, digest
from chain.offline import isolate

HERE = ROOT / 'plus'
CACHE = ASSETS / 'plus-cache'
TOOLS = ASSETS / 'plus-tools'
LOCK = json.loads((HERE / 'lock.json').read_text())
SUBSETS = {
    '10': ('pytorch3d/__init__.py', 'pytorch3d/common/', 'pytorch3d/transforms/'),
    '34': ('warp/native/',),
    '35': ('include/ozz/base/',),
    '74': ('pdal/util/',),
    '75': ('src/exporter/LASExporter.js',),
}


def acquire(name, entry):
    file = CACHE / name
    if file.is_symlink() or file.parent != CACHE:
        raise ValueError('Ruta externa')
    if not file.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            data = Path(tmp) / 'download'
            with urllib.request.urlopen(entry['url'], timeout=180) as response, data.open('wb') as dest:
                while chunk := response.read(1024 * 1024):
                    if dest.tell() + len(chunk) > 545_000_000:
                        raise ValueError('Recurso demasiado grande')
                    dest.write(chunk)
            if digest(data) != entry['sha256']:
                raise ValueError('Descarga incorrecta ' + name)
            data.rename(file)
    if digest(file) != entry['sha256']:
        raise ValueError('Recurso modificado ' + name)


def extract(name, dest):
    with tarfile.open(CACHE / (name + '.tgz'), 'r|gz') as src:
        for f in src:
            path = Path(*Path(f.name).parts[1:])
            if not f.isfile() or not str(path).startswith(SUBSETS[name]):
                continue
            if '..' in path.parts or path.is_absolute() or f.size > 16_000_000:
                raise ValueError('Archivo de origen inesperado')
            out = dest / path
            out.parent.mkdir(parents=True, exist_ok=True)
            with src.extractfile(f) as stream, out.open('xb') as output:
                shutil.copyfileobj(stream, output)


def engineering(dest):
    runtime = dest / 'runtime'
    with tarfile.open(CACHE / 'runtime.tgz') as t:
        t.extractall(runtime, filter='data')
    if digest(runtime / 'LICENSE.txt') != LOCK['files']['runtime.tgz']['license_sha256']:
        raise ValueError('Licencia de .NET no válida')
    with zipfile.ZipFile(CACHE / 'ids.zip') as z:
        spec = z.read(next(name for name in z.namelist() if name.endswith('.nuspec')))
        if b'commit="4aee20d5"' not in spec or b'>MIT</license>' not in spec:
            raise ValueError('Paquete de auditoría fuera de versión')
        z.extractall(dest, [v for v in z.namelist() if v.startswith('tools/net8.0/any/')])
    for name in ['core.conda', 'chrono.conda']:
        with zipfile.ZipFile(CACHE / name) as z, tempfile.TemporaryDirectory(dir=dest) as tmp:
            member = next(k for k in z.namelist() if k.startswith('pkg-') and k.endswith('.tar.zst'))
            stream = z.extract(member, tmp)
            with subprocess.Popen(['zstd','-dc',stream],stdout=subprocess.PIPE) as proc:
                with tarfile.open(fileobj=proc.stdout, mode='r|') as archive:
                    for f in archive:
                        if f.name == 'lib/libChrono_core.so' or (f.name.startswith('lib/python3.12/site-packages/pychrono/')
                                and Path(f.name).name in ['__init__.py','core.py','_core.so','fea.py','_fea.so']
                                and f.name.count('/') == 4):
                            archive.extract(f, dest, filter='data')
                while proc.stdout.read(65536):
                    pass
                if proc.wait() != 0:
                    raise ValueError('Error al descomprimir Chrono')


def prepare(dest):
    engineering(dest)
    for name in SUBSETS:
        extract(name, dest / name)
    # Potree's sole import is redirected to the very same Three package as our viewer.
    js = (dest / '75/src/exporter/LASExporter.js').read_text()
    (dest / 'potree.mjs').write_text(js.replace('../../libs/three.js/build/three.module.js', 'three'))
    # Only two standalone functions from the reviewed, pinned BSD file. No bpy import.
    fern = (CACHE / 'fern.py').read_text()
    wanted = {'random_pinnae_level2_curvature', 'check_vicinity'}
    source = [ast.get_source_segment(fern, f) for f in ast.parse(fern).body
              if isinstance(f, ast.FunctionDef) and f.name in wanted]
    if len(source) != 2:
        raise ValueError('Faltan las funciones botánicas')
    (dest / 'fern.py').write_text('"""' + (CACHE / '137.license').read_text() +
        '"""\nimport numpy as np\nfrom numpy.random import normal, uniform\n' + '\n'.join(source))
    for file in CACHE.glob('*.license'):
        if file.name in LOCK['files']:
            shutil.copyfile(file, dest / file.name)
    (dest / 'biref').mkdir()
    for name in ['birefnet.py', 'BiRefNet_config.py', 'model.safetensors', 'README.md']:
        shutil.copyfile(CACHE / name, dest / 'biref' / name)
    for name, info in LOCK['files'].items():
        if name.endswith('.whl'):
            with zipfile.ZipFile(CACHE / name) as wheel:
                if hashlib.sha256(wheel.read(info['license'])).hexdigest() != info['license_sha256']:
                    raise ValueError('Licencia de dependencia incorrecta')
                wheel.extractall(dest / 'libs')
    # Keep CLI, bundled Qt and ICU unmodified. The system provides the offscreen plugin.
    exe = CACHE / '134.AppImage'
    exe.chmod(0o755)
    with tempfile.TemporaryDirectory(dir=ASSETS) as tmp:
        subprocess.run([exe, '--appimage-extract'], cwd=tmp, check=True,
                       stdout=subprocess.DEVNULL, timeout=60)
        binary = Path(tmp) / 'squashfs-root/usr/bin/autoremesher'
        if binary.is_symlink() or digest(binary) != LOCK['executable']:
            raise ValueError('CLI inesperado')
        shutil.copy(binary, dest / 'autoremesher')
        (dest / 'qt').mkdir()
        for lib in ['libQt5Core.so.5', 'libQt5Gui.so.5', 'libQt5Widgets.so.5',
                    'libicui18n.so.56', 'libicuuc.so.56', 'libicudata.so.56']:
            shutil.copy(binary.parent.parent / 'lib' / lib, dest / 'qt' / lib)
    for target, folder in [('solar', '34/warp/native'), ('track', '35/include'), ('lidar', '74')]:
        subprocess.run(['g++', '-std=c++17', '-O3', '-fno-strict-aliasing', '-I', dest / folder,
                        HERE / (target + '.cpp'), '-o', dest / target], check=True, timeout=90)


def fingerprint(dest):
    files = sorted(dest.rglob('*'))
    if dest.is_symlink() or any(p.is_symlink() for p in files):
        raise ValueError('Enlace externo en dependencias')
    return {str(p.relative_to(dest)): digest(p) for p in files if p.is_file() and p.name != 'integrity.json'}


def verify():
    proof = json.loads((TOOLS / 'integrity.json').read_text())
    if (fingerprint(TOOLS) != proof['files'] or proof['sources'] != sources()
            or digest(TOOLS / 'autoremesher') != LOCK['executable']
            or digest(TOOLS / 'biref/model.safetensors') != LOCK['files']['model.safetensors']['sha256']):
        raise ValueError('Vuelve a preparar plus-assets')
    return digest(TOOLS / 'integrity.json')


def sources():
    return {k: digest(HERE / k) for k in ('lock.json', 'setup.py', 'solar.cpp', 'track.cpp', 'lidar.cpp')}


def install():
    CACHE.mkdir(parents=True, exist_ok=True)
    if CACHE.is_symlink() or TOOLS.is_symlink():
        raise ValueError('Ruta de preparación no válida')
    with (ROOT / 'reference-lock.csv').open() as source:
        refs = {r['id']: r['license_sha256'] for r in csv.DictReader(source)}
    for key, entry in LOCK['files'].items():
        if key.endswith('.license') and refs[key.split('.')[0]] != entry['sha256']:
            raise ValueError('La licencia fijada cambió')
        acquire(key, entry)
    if 'license: mit' not in (CACHE / 'README.md').read_text().split('---')[1].splitlines():
        raise ValueError('Falta la declaración de licencia de los pesos')
    isolate()
    with tempfile.TemporaryDirectory(dir=ASSETS) as tmp:
        dest = Path(tmp) / 'ready'
        dest.mkdir()
        prepare(dest)
        (dest / 'integrity.json').write_text(json.dumps(dict(files=fingerprint(dest), sources=sources()), sort_keys=True))
        if TOOLS.exists():
            TOOLS.rename(Path(tmp) / 'old')
        dest.rename(TOOLS)
    return verify()
