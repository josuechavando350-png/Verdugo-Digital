"""Additional pinned operations. The GIS plugin is loaded only by external Blender."""
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path
from .setup import NATIVE,HERE,digest,pin

LOCK=json.loads((HERE/'addons.json').read_text())
EIGEN='66a3107d5ad6a058aab753eaac2047ccb2ed0e39465dd0fe5844da3e300d5172'

def check():
    texture()
    proof=json.loads((NATIVE/'addons.lock').read_text())
    if (digest(HERE/'native/shell.cpp')!=proof['source'] or digest(NATIVE/'shell')!=proof['binary']
        or digest(HERE/'native/patches.cpp')!=proof['patches'] or digest(NATIVE/'patches')!=proof['packer']
        or digest(HERE/'addons.json')!=proof['inputs']):
        raise ValueError('Vuelve a preparar la revisión de superficies')
    for k,item in LOCK.items():
        pin(NATIVE/(k+'.tgz'),item['url'],item['sha256'])
    return proof

def unpack(name,folder,fetch=False):
    item=LOCK[name]
    source=NATIVE/(name+'.tgz')
    pin(source,item['url'],item['sha256'],fetch)
    with tarfile.open(source) as archive:
        archive.extractall(folder/name,filter='data')
    root,=(folder/name).iterdir()
    if digest(root/item['license'])!=item['license_sha256']:
        raise ValueError('La licencia del componente cambió')
    return root

def prepare(fetch=True):
    texture(fetch)
    with tempfile.TemporaryDirectory(dir=NATIVE) as tmp:
        folder=Path(tmp)
        roots={k:unpack(k,folder,fetch) for k in LOCK}
        library=roots['70']
        eigen=library/'external/eigen-5.0.1'
        if digest(eigen/'COPYING.MPL2')!=EIGEN:
            raise ValueError('Licencia inesperada de los encabezados de Eigen')
        src=HERE/'native/shell.cpp'
        subprocess.run(['g++','-std=c++20','-DEIGEN_MPL2_ONLY','-O1','-I',library/'src','-I',eigen,
            src,library/'src/pmp/surface_mesh.cpp','-o',folder/'shell'],timeout=300,check=True)
        source=HERE/'native/patches.cpp'
        tex=roots['160']/'libs/tex'
        subprocess.run(['g++','-std=c++17','-O2','-DNDEBUG','-I',roots['69']/'src/lib',
            '-I',tex,source,tex/'rectangular_bin.cpp','-o',folder/'patches'],timeout=180,check=True)
        (folder/'patches').replace(NATIVE/'patches')
        (folder/'shell').replace(NATIVE/'shell')
        (NATIVE/'addons.lock').write_text(json.dumps(dict(patches=digest(source),packer=digest(NATIVE/'patches'),source=digest(src),binary=digest(NATIVE/'shell'),
                                          inputs=digest(HERE/'addons.json'))))
    return check()

TEXTURE_SHA='c2f23fae086afd843082fb99a23312fbfbcc45985d058d10744ab0cc8eb25007'
TEXTURE_URL=('https://github.com/EmbarkStudios/texture-synthesis/releases/download/0.8.2/'
             'texture-synthesis-0.8.2-x86_64-unknown-linux-musl.tar.gz')

def texture(fetch=False):
    source=NATIVE/'ts.tgz'
    binary=NATIVE/'texture-synthesis'
    if fetch and not source.exists():
        import urllib.request
        with urllib.request.urlopen(TEXTURE_URL,timeout=90) as stream:
            data=stream.read(2000000)
        if len(data)!=1094935:
            raise ValueError('Tamaño de versión inesperado')
        import hashlib
        if hashlib.sha256(data).hexdigest()!='f97aba8e4f82d2971149159ccf73b441d0c4442855143aa43a77c54a3fcd9c6d':
            raise ValueError('Versión del sintetizador no verificada')
        source.write_bytes(data)
    pin(source,TEXTURE_URL,'f97aba8e4f82d2971149159ccf73b441d0c4442855143aa43a77c54a3fcd9c6d')
    if not binary.exists() and fetch:
        with tempfile.TemporaryDirectory(dir=NATIVE) as tmp:
            with tarfile.open(source) as archive:
                archive.extractall(tmp,filter='data')
            root,=Path(tmp).iterdir()
            pin(root/'LICENSE-APACHE',TEXTURE_URL,'8173d5c29b4f956d532781d2b86e4e30f83e6b7878dce18c919451d6ba707c90')
            engine=root/binary.name
            pin(engine,TEXTURE_URL,TEXTURE_SHA)
            engine.chmod(0o755)
            engine.replace(binary)
    pin(binary,TEXTURE_URL,TEXTURE_SHA)
