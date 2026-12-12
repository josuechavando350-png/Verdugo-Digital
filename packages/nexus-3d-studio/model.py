"""Generate the building once, in millimetres. Both exports come from those solids."""
from collections import defaultdict
import json
import struct


def parts(b):
    w, d, h, t = b.width, b.depth, b.storey, b.terrace
    x = w/2
    for level in range(b.levels + 1):
        base = level*h
        yield "stucco", (-x, 0, base, x, d, base+.42), .76
        if level == b.levels:
            break
        z, top = base+.42, base+h
        yield "timber", (-x+.64, .32, top-.085, x-.64, d-.38, top), 0
        yield "rock", (-x+.76, d-1., z, x-.76, d-.55, top-.085), 0
        for s in (-1, 1):
            a = s*(x-.98)
            yield "stucco", (a-.23, t-.25, z, a+.23, d-.75, top-.085), .14
            yield "glass", (a-.05, t+.25, z+.08, a+.05, d-1, top-.13), 0
        for j in range(3):
            left = -x+1.21+j*(w-2.42)/3
            right = left+(w-2.42)/3
            reveal = .12 if j==1 else .04
            yield "glass", (left,t+reveal,z+.04,right,t+reveal+.04,top-.10), 0
            yield "rock", (left,t+.4,z,left+.18,d-1,top-.085), 0
            yield "timber", (left+.2,d-1.15,z,right-.2,d-1.02,top-.12), 0
            for i in range(5):
                a = left+(right-left-.06)*i/4
                yield "bronze", (a,t-.045,z,a+.06,t+.035,top-.085), 0
            # Sliding screens, staggered between floors.
            for i in range(12):
                a = (left+.14 if (j+level)%2 else right-1.94)+i*.155
                yield "timber", (a,t-.32,z,a+.078,t-.095,top-.085), .014
            if j:
                yield "stucco", (left-.11,.68,z,left+.11,t-.34,top-.085), .10
            if level:
                yield "rail", (left,.265,z,right,.29,z+1.02), 0
                yield "bronze", (left,.25,z+1.02,right,.30,z+1.055), 0
                for a in (left,(left+right)*.5):
                    yield "bronze",(a,.23,z,a+.032,.27,z+1.02),0


COLORS = {"stucco": (.87,.78,.63), "timber": (.36,.146,.055),
          "rock": (.36,.32,.27), "glass": (.065,.16,.18),
          "rail": (.18,.34,.36), "bronze": (.08,.062,.042)}


def outlined(b, out):
    from pathlib import Path
    import subprocess
    import cadquery as cq
    from shapely.geometry import Polygon
    result=subprocess.run(["node",str(Path(__file__).with_name("design")/"solids.mjs")],
                          input=b.model_dump_json(),capture_output=True,text=True,timeout=10)
    if result.returncode:
        raise ValueError("El contorno no admite las terrazas o hay tramos demasiado cortos")
    geometry=json.loads(result.stdout)
    slab=Polygon([((x-.5)*b.width,y*b.depth) for x,y in b.outline])
    footprint=slab.buffer(1e-7)
    pieces,triangles=[],defaultdict(list)
    for part in geometry["solids"]:
        z,top=part["z0"],part["z1"]
        ring=part["ring"]
        wall=Polygon(ring)
        if not wall.is_valid or not footprint.covers(wall) or not 0<=z<top<=b.height+1e-7:
            raise ValueError("Sólido fuera de la huella o de la altura de proyecto")
        shape=(cq.Workplane("XY",origin=(0,0,z*1000))
               .polyline([(x*1000,y*1000) for x,y in ring]).close().extrude((top-z)*1000).val())
        if not shape.isValid():
            raise ValueError("Sólido no válido")
        pieces.append(shape)
        vertices,faces=shape.tessellate(.12,.18)
        points=[(v.x/1000,v.z/1000,-v.y/1000) for v in vertices]
        for face in faces:
            triangles[part["material"]].extend(points[i] for i in face)
    cq.exporters.export(cq.Compound.makeCompound(pieces),str(out/"master.step"))
    write_glb(triangles,out/"master.glb")
    return dict(solids=len(pieces),triangles=sum(map(len,triangles.values()))//3,footprint_m2=slab.area)


def build(b, out):
    if b.outline:
        return outlined(b,out)
    import cadquery as cq
    solids, triangles = [], defaultdict(list)
    cache = {}
    for material, (x,y,z,X,Y,Z), radius in parts(b):
        dims = tuple(round(1000*s,6) for s in (X-x,Y-y,Z-z))
        key = (dims,radius)
        if key not in cache:
            box = cq.Workplane("XY").box(*dims, centered=False)
            if radius:
                box = box.edges("|Z").fillet(radius*1000)
            shape = box.val()
            cache[key] = (shape, shape.tessellate(.12, .18))
        shape,(vertices, faces) = cache[key]
        solids.append(shape.translate((x*1000,y*1000,z*1000)))
        # Z-up in CAD, Y-up in glTF. Tessellate in local space, then translate.
        pts = [(v.x/1000+x,v.z/1000+z,-v.y/1000-y) for v in vertices]
        for face in faces:
            triangles[material].extend(pts[i] for i in face)
    cq.exporters.export(cq.Compound.makeCompound(solids), str(out/"master.step"))
    write_glb(triangles, out/"master.glb")
    return {"solids":len(solids), "triangles":sum(map(len,triangles.values()))//3}


def write_glb(groups, path):
    import numpy as np
    doc = {"asset":{"version":"2.0","generator":"Nexus 3D Studio"},
           "scene":0,"scenes":[{"nodes":[]}],"bufferViews":[],"accessors":[],
           "materials":[],"meshes":[],"nodes":[]}
    buf = bytearray()
    def attribute(a):
        data = a.astype("<f4").tobytes()
        idx = len(doc["accessors"])
        doc["bufferViews"].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(data),target=34962))
        buf.extend(data)
        doc["accessors"].append(dict(bufferView=idx, count=len(a),componentType=5126,
                                     type="VEC3",min=a.min(0).tolist(),max=a.max(0).tolist()))
        return idx
    for n,(key,verts) in enumerate(groups.items()):
        p = np.array(verts,dtype="<f4")
        normal = np.cross(p[1::3]-p[::3],p[2::3]-p[::3])
        normal /= np.linalg.norm(normal, axis=1)[:,None]
        attrs = {"POSITION":attribute(p),"NORMAL":attribute(normal.repeat(3,axis=0))}
        mat = dict(name=key,pbrMetallicRoughness=dict(
            baseColorFactor=[*COLORS[key],.42 if key=="rail" else 1.],
            roughnessFactor=.22 if key in ("glass","rail") else .74,metallicFactor=.1))
        if key=="rail":
            mat.update(alphaMode="BLEND",doubleSided=True)
        doc["materials"].append(mat)
        doc["meshes"].append(dict(name=key,primitives=[dict(attributes=attrs,material=n)]))
        doc["nodes"].append(dict(mesh=n,name=key))
        doc["scenes"][0]["nodes"].append(n)
    doc["buffers"]=[dict(byteLength=len(buf))]
    header=json.dumps(doc,separators=(",",":"),allow_nan=False).encode()
    header+=b" "*(-len(header)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,len(header)+len(buf)+28,len(header),b"JSON")
                     +header+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
