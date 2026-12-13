"""Fetch only hash-pinned artifacts and compile three vetted upstream libraries."""
from pathlib import Path
import hashlib
import json
import shutil
import tarfile
import tempfile
import subprocess
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT/"assets"
NATIVE = ASSETS/"native"
PBR="https://raw.githubusercontent.com/AcademySoftwareFoundation/OpenPBR/51b14a8afa42441881254d22a5fe807a95f35591/reference/open_pbr_surface.mtlx"
PBR_SHA="c2ec253b9002fd64bd732aab12f31edc75d9f2fe1c2584f1be9031e844c7d477"
LOCK = json.loads((HERE/"assets.json").read_text())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def pin(file, url, expected, fetch=False):
    if file.is_symlink():
        raise ValueError("Archivo externo")
    if fetch and not file.exists():
        if not url.startswith((PBR,"https://codeload.github.com/","https://downloads.rclone.org/v1.70.2/","https://huggingface.co/facebook/sam2.1-hiera-tiny/resolve/")):
            raise ValueError("Origen fuera del catálogo")
        with tempfile.TemporaryDirectory(dir=file.parent) as tmp:
            copy=Path(tmp)/"artifact"
            with urllib.request.urlopen(url,timeout=180) as response,copy.open("wb") as dest:
                while buf:=response.read(1024*1024):
                    if dest.tell()+len(buf)>180_000_000:
                        raise ValueError("Descarga fuera del límite")
                    dest.write(buf)
            if digest(copy)!=expected:
                raise ValueError("SHA-256 inesperado")
            copy.rename(file)
    if not file.is_file() or digest(file)!=expected:
        raise ValueError("Falta o cambió "+file.name)


def weights(fetch=False):
    folder=ASSETS/"sam-tiny"
    folder.mkdir(exist_ok=True)
    for name,sha in LOCK["sam"]["files"].items():
        pin(folder/name,LOCK["sam"]["url"]+name,sha,fetch)
    if "license: apache-2.0" not in (folder/"README.md").read_text():
        raise ValueError("Se requiere la licencia de los pesos")
    return folder


def binaries():
    data=json.loads((NATIVE/"manifest.json").read_bytes())
    for name in ("atlas","plot"):
        if digest(NATIVE/name)!=data["binaries"][name]:
            raise ValueError("Binario modificado")
    if data["inputs"]!=inputs():
        raise ValueError("Vuelve a compilar los módulos nativos")
    return data


def inputs():
    return {k:digest(HERE/k) for k in ("native/atlas.cpp","native/plot.cpp","assets.json","setup.py")}


def install(fetch=True):
    NATIVE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=NATIVE) as tmp:
        d=Path(tmp)
        paths={}
        for k in ("21","22","66"):
            spec=LOCK[k]
            src=NATIVE/(k+".tgz")
            pin(src,spec["url"],spec["sha256"],fetch)
            with tarfile.open(src) as pack:
                pack.extractall(d/k,filter="data")
            path,=(d/k).iterdir()
            if digest(path/spec["license"])!=spec["license_sha256"]:
                raise ValueError("Licencia inesperada")
            paths[k]=path
        atlas=paths["21"]/"source/xatlas"
        tangents=paths["22"]
        clipper=paths["66"]/"CPP/Clipper2Lib"
        run=lambda *args: subprocess.run(args,cwd=d,check=True,timeout=180)
        run("gcc","-O2","-c",tangents/"mikktspace.c","-o","mikk.o")
        run("g++","-O2","-std=c++17","-pthread","-DXA_MULTITHREADED=0","-I",atlas,"-I",tangents,
            HERE/"native/atlas.cpp",atlas/"xatlas.cpp","mikk.o","-o","atlas")
        run("g++","-O2","-std=c++17","-I",clipper/"include",HERE/"native/plot.cpp",
            *sorted((clipper/"src").glob("*.cpp")),"-o","plot")
        for name in ("atlas","plot"):
            (d/name).replace(NATIVE/name)
        data=dict(inputs=inputs(),binaries={q:digest(NATIVE/q) for q in ["atlas","plot"]})
        (NATIVE/"manifest.json").write_text(json.dumps(data))
    weights(fetch)
    pin(NATIVE/"open_pbr_surface.mtlx",PBR,PBR_SHA,fetch)
    return binaries()
