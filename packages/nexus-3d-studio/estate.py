"""Read one private site and produce a local, conceptual real-estate study."""
from itertools import combinations
from pathlib import Path
from typing import Literal
from collections import defaultdict
from time import monotonic
import json
import hashlib
import subprocess
import tempfile
import shutil
import math

from pydantic import Field, model_validator
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from spec import Strict

ROOT=Path(__file__).parent.resolve()


class Rectangle(Strict):
    x: tuple[float,float]
    y: tuple[float,float]

    @model_validator(mode='after')
    def order(self):
        for a,b in [self.x,self.y]:
            if not 0<=a<b<=500 or b-a<.4:
                raise ValueError("Intervalo fuera de rango")
        return self

    @property
    def shape(self):
        return box(self.x[0],self.y[0],self.x[1],self.y[1])


class Structure(Rectangle):
    altura: float=Field(ge=2.4,le=10)


class Unit(Rectangle):
    n: int=Field(ge=1,le=99)
    terraza_desde: float=Field(ge=0)
    estatus: Literal["disponible","apartado","vendido"]
    precio: int | None=Field(default=None,ge=1,le=99999999999)

    @model_validator(mode='after')
    def terrace(self):
        if self.terraza_desde+.45>self.y[0] or self.x[1]-self.x[0]<2 or self.y[1]-self.y[0]<3:
            raise ValueError("Comprobar la terraza o el módulo")
        return self


class Plot(Strict):
    frente: float=Field(ge=5,le=150)
    poligono: list[tuple[float,float]]=Field(min_length=3,max_length=128)


class Estate(Strict):
    proyecto: str=Field(min_length=1,max_length=80)
    zona: str=Field(default="Costa",max_length=18)
    ubicacion: str=Field(default="Sitio de prueba",max_length=80)
    responsable: str=Field(default="el equipo",max_length=24)
    terreno: Plot
    niveles: int=Field(ge=1,le=6)
    altura_nivel: float=Field(ge=2.4,le=5)
    condos: list[Unit]=Field(min_length=1,max_length=24)
    alberca: list[Rectangle]=Field(max_length=8)
    amenidades: Structure
    lobby: Structure
    mar: str=Field(max_length=150)
    whatsapp_ventas: str | None=Field(default=None,pattern=r"^\+[1-9][0-9]{7,14}$")

    @model_validator(mode='after')
    def coherent(self):
        p=Polygon(self.terreno.poligono)
        if (not p.is_valid or p.area<1 or p.bounds[:2]!=(0,0) or max(p.bounds)>500 or
            self.terreno.poligono[:2]!=[(0,0),(self.terreno.frente,0)] or not p.exterior.is_ccw):
            raise ValueError("Revisar perímetro, origen y frente")
        if len({v.n for v in self.condos})!=len(self.condos):
            raise ValueError("Identificadores duplicados")
        return self


def report(s):
    plot=Polygon(s.terreno.poligono)
    regions={}
    records=[]
    for u in s.condos:
        shape=box(u.x[0],u.terraza_desde,u.x[1],u.y[1])
        regions[f"Módulo {u.n}"]=shape
        records.append(dict(n=u.n,interior_m2=round(u.shape.area,5),
            terraza_m2=round(shape.area-u.shape.area,5),huella_m2=round(shape.area,5)))
    regions.update({f"Alberca {i}":p.shape for i,p in enumerate(s.alberca,1)})
    regions.update(Amenidades=s.amenidades.shape,Lobby=s.lobby.shape)
    warnings=[]
    for k,g in regions.items():
        if g.difference(plot).area>.000001:
            warnings.append(dict(elemento=k,fuera_m2=round(g.difference(plot).area,6)))
    for (a,p),(b,q) in combinations(regions.items(),2):
        cross=p.intersection(q)
        if cross.area>.000001:
            warnings.append(dict(elementos=[a,b],traslape_m2=round(cross.area,6),
                                 limites_m=list(cross.bounds)))
    return dict(terreno_m2=round(plot.area,6),huella_union_m2=round(unary_union(list(regions.values())).area,5),
        altura_m=round(s.niveles*s.altura_nivel,4),por_modulo_y_planta=records,advertencias=warnings,
        uso="Estudio preliminar con datos aproximados. No publicar.",aprobado=False)


def solids(s):
    pieces=[]
    unit=0
    def add(material,x,y,X,Y,z,Z):
        if not x<X or not y<Y or not z<Z:
            raise ValueError("Pieza degenerada")
        pieces.append(dict(n=unit,material=material,ring=[[x,y],[X,y],[X,Y],[x,Y]],z0=z,z1=Z))
    h=s.altura_nivel
    for u in s.condos:
        unit=u.n
        x,X=u.x
        y,Y=u.y
        t=u.terraza_desde
        for i in range(s.niveles):
            base=h*i
            z=base+.16 if i==0 else base
            top=h*(i+1)
            if not i:
                add('stucco',x,t,X,Y,0,z)
            add('stucco',x,t,X,Y,top-.25,top)
            add('timber',x+.08,t+.06,X-.08,y-.01,top-.3,top-.25)
            for a in [x,X-.13]:
                add('stucco',a,y,a+.13,Y,z,top-.25)
            add('rock',x+.13,Y-.17,X-.13,Y,z,top-.25)
            add('glass',x+.13,y,X-.13,y+.06,z,top-.25)
            add('timber',x+.14,y+1.85,X-.14,y+1.92,z,top-.25)
            for j in range(4):
                a=x+.135+(X-x-.33)*j/3
                add('bronze',a,y-.06,a+.055,y,z,top-.25)
            a=x+.15 if (i+u.n)%2 else X-1.20
            for j in range(7):
                q=a+j*.15
                add('timber',q,y-.28,q+.062,y-.095,z,top-.30)
            if i:
                add('rail',x+.06,t+.055,X-.06,t+.08,z,z+.96)
                add('bronze',x+.06,t+.04,X-.06,t+.095,z+.96,z+1)
                for a in (x+.035,X-.06):
                    add('rail',a,t+.08,a+.023,y,z,z+.96)
            # Vertical sunscreen between terraces, inside each boundary.
            add('stucco',x+.03,t+.16,x+.14,y-.015,z,top-.30)
    unit=0
    for volume in (s.amenidades,s.lobby):
        x,X=volume.x
        y,Y=volume.y
        z=volume.altura
        add('stucco',x,y,X,Y,0,.12)
        add('glass',x+.13,y+.13,X-.13,Y-.13,.12,z-.21)
        add('stucco',x,y,X,Y,z-.21,z)
        for a in (x,X-.12):
            for b in (y,Y-.12):
                add('timber',a,b,a+.12,b+.12,.12,z-.21)
    return pieces


def build(pieces,folder):
    import cadquery as cq
    from model import write_glb
    tris=defaultdict(list)
    shapes=[]
    cached={}
    for p in pieces:
        (x,y),_,(X,Y),_=p["ring"]
        z,Z=p["z0"],p["z1"]
        key=tuple(round(1000*a,6) for a in (X-x,Y-y,Z-z))
        if key not in cached:
            shape=cq.Workplane("XY").box(*key,centered=False).val()
            cached[key]=shape,shape.tessellate(.1,.18)
        shape,(verts,faces)=cached[key]
        shapes.append(shape.translate((x*1000,y*1000,z*1000)))
        v=[(a.x/1000+x,a.z/1000+z,-a.y/1000-y) for a in verts]
        for face in faces:
            tris[p["material"]].extend(v[j] for j in face)
    cq.exporters.export(cq.Compound.makeCompound(shapes),str(folder/"master.step"))
    write_glb(tris,folder/"master.glb")


def snapshot(s,base):
    import pvlib
    import pandas as pd
    cfg=json.loads((ROOT/"scene.yaml").read_text())
    cfg["estate"]=s.model_dump(exclude={"whatsapp_ventas","proyecto","mar"})
    cfg["building"]["width"]=w=s.terreno.frente
    cfg["building"]["levels"]=s.niveles
    cfg["building"]["storey"]=s.altura_nivel
    cfg["camera"]=dict(position=[w*.95,-w*.92,w*.55],aim=[w*.49,9,3.3],lens_mm=33)
    source=base/"visual.json"
    source.write_text(json.dumps(cfg))
    site=cfg["site"]
    sun=pvlib.solarposition.get_solarposition(pd.DatetimeIndex([site["sun"]]),site["lat"],site["lon"]).iloc[0]
    def blender(args):
        subprocess.run(["blender","--background","--disable-autoexec",*args],cwd=ROOT,timeout=1200,check=True)
    blender(["--factory-startup","-t","8","--python-exit-code","1","-P","coast.py","--",source,base/"master.glb",
             base/"studio.blend",str(sun.apparent_elevation),str(sun.azimuth)])
    blender([base/"studio.blend","-t","8","--python-exit-code","1","-P","film.py","--",base])


def prepare(s,folder):
    pieces=solids(s)
    def write(name,obj):
        (folder/name).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False))
    write("parts.json",pieces)
    write("audit.json",report(s))
    build(pieces,folder)
    snapshot(s,folder)
    for script,target in [("pins.py",folder),("depth_reference.py",folder/"rays.npy")]:
        subprocess.run(["blender","--background","--disable-autoexec",folder/"studio.blend","-t","5",
                        "--python-exit-code","1","-P",script,"--",target],cwd=ROOT,timeout=180,check=True)
    from depth import run
    run(folder/"coast.png",folder,folder/"rays.npy")


def deliver(s,base,started):
    from depth import digest
    from site_book import book
    from checks import glb_dims,compare
    from plans import bounds
    from importlib.metadata import version
    audit=report(s)
    if (json.loads((base/"audit.json").read_bytes())!=audit or
        json.loads((base/"parts.json").read_bytes())!=solids(s)):
        raise ValueError("Los sólidos o controles pertenecen a otro proyecto")
    inputs=json.loads((base/"visual.json").read_bytes())["estate"]
    for field in ("terreno","condos","lobby","amenidades","alberca","altura_nivel","niveles"):
        if inputs[field]!=s.model_dump(mode="json")[field]:
            raise ValueError("La escena de render no coincide")
    ai=json.loads((base/"depth/manifest.json").read_bytes())
    if (ai["inputs"]["image"]!=digest(base/"coast.png") or
        ai["result"]["reference_sha256"]!=digest(base/"rays.npy") or
        any(digest(base/"depth"/name)!=value for name,value in ai["sha256"].items())):
        raise ValueError("Evidencia de profundidad distinta del render")
    metrics=book(s,audit,base)
    metrics.update(step_glb_max_mm=compare(bounds(base/"master.step")[1],glb_dims(base/"master.glb")),
                   depth=ai["result"],solids=len(solids(s)),published=False)
    source=base/"site.json"
    source.write_text(s.model_dump_json(indent=2))
    subprocess.run(["node","bundle.mjs","estate",base/"panel.html",source,base],cwd=ROOT,check=True,timeout=180)
    portable_site(base)
    manifest=dict(stage="estate",seconds=round(monotonic()-started,3),source_sha256=digest(source),
      licenses="THIRD_PARTY.md",versions={n:version(n) for n in ("cadquery","pydantic","ezdxf","qrcode","torch")},
      toolchain={name:digest(ROOT/name) for name in ("uv.lock","package-lock.json","assets.json","depth-lock.json")},
      sha256={str(p.relative_to(base)):digest(p) for p in sorted(base.rglob("*")) if p.is_file() and p!=base/"manifest.json"},
      result=metrics)
    (base/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False))
    return metrics


def produce(source,base):
    start=monotonic()
    if source.stat().st_size>65536:
        raise ValueError("Sitio demasiado grande")
    s=Estate.model_validate_json(source.read_bytes())
    base.mkdir(parents=True,exist_ok=True)
    final=base/"estate"
    if final.exists():
        raise FileExistsError("Usa un identificador nuevo para conservar la versión anterior")
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        path=Path(tmp).resolve()
        prepare(s,path)
        metrics=deliver(s,path,start)
        path.rename(final)
    return metrics


def portable_site(folder):
    from PIL import Image,ImageDraw
    web=folder/"instalable"
    web.mkdir(exist_ok=True)
    for k in (192,512):
        icon=Image.new("RGB",(k,k),"#183c3b")
        draw=ImageDraw.Draw(icon)
        draw.line([(k*.23,k*.76),(k*.23,k*.24),(k*.77,k*.76),(k*.77,k*.24)],
                  fill="#f4a85f",width=k//11,joint="curve")
        icon.save(web/f"icon-{k}.png")
    subprocess.run(["node","pwa.mjs",folder/"panel.html",web],cwd=ROOT,timeout=90,check=True)
