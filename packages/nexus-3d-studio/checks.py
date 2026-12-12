"""Independent readback of exported geometry and printed dimensions."""
import ctypes
import struct
import re
import json
import numpy as np
import ezdxf
import pypdfium2 as pdf
from plans import bounds


def glb_dims(path):
    raw=path.read_bytes()
    magic,v,length,n,tag=struct.unpack_from("<4sIII4s",raw)
    if (magic,v,length,tag)!=(b"glTF",2,len(raw),b"JSON"):
        raise ValueError("Cabecera GLB incorrecta")
    doc=json.loads(raw[20:20+n])
    if any(set(node)&{"translation","rotation","matrix","scale","children"} for node in doc["nodes"] if not ("camera" in node and "mesh" not in node and "children" not in node)):
        raise ValueError("El perfil métrico exige nodos en coordenadas globales")
    pts=[]
    for m in doc["meshes"]:
        for p in m["primitives"]:
            a=doc["accessors"][p["attributes"]["POSITION"]]
            view=doc["bufferViews"][a["bufferView"]]
            off=28+n+view.get("byteOffset",0)+a.get("byteOffset",0)
            if a["componentType"]!=5126 or a["type"]!="VEC3":
                raise ValueError("Accessor de posición fuera de perfil")
            pts.append(np.ndarray((a["count"],3),dtype="<f4",buffer=raw,offset=off,
                                  strides=(view.get("byteStride",12),4)))
    return np.ptp(np.concatenate(pts).astype(float),axis=0)[[0,2,1]].tolist()


def footprint_error(b,path):
    from shapely.geometry import Polygon
    slab=ezdxf.readfile(path).modelspace().query('LWPOLYLINE[layer=="LOSA"]')
    if len(slab)!=1 or not slab.first.closed:
        raise ValueError("Falta una losa cerrada única")
    target=Polygon([((x-.5)*b.width,y*b.depth) for x,y in b.outline])
    actual=Polygon(slab.first.get_points("xy"))
    error=target.boundary.hausdorff_distance(actual.boundary)*1000
    if not actual.is_valid or not np.isfinite(error) or error>1 or abs(actual.area-target.area)>.001:
        raise ValueError("Contorno DXF distinto del proyecto")
    return dict(footprint_m2=actual.area,boundary_error_mm=error)


def dxf_dims(path):
    doc=ezdxf.readfile(path)
    if doc.units!=6 or doc.audit().errors:
        raise ValueError("Unidades o estructura DXF")
    ms=doc.modelspace()
    slab=ms.query('LWPOLYLINE[layer=="LOSA"]').first
    xy=np.ptp(np.array(slab.get_points("xy")),axis=0)
    dims=[d.get_measurement() for d in ms.query("DIMENSION")]
    compare(xy,dims)
    height=float(ms.query('TEXT[layer=="ALTURA"]').first.dxf.text.split()[1])
    return [*xy,height]


def pdf_dims(path):
    doc=pdf.PdfDocument(path)
    if len(doc)!=1:
        raise ValueError("Se esperaba una hoja de planta")
    page=doc[0]
    textpage=page.get_textpage()
    vals=[float(x) for x in re.findall(r"\b(\d+\.\d{3})\s*m\b",textpage.get_text_bounded())]
    textpage.close()
    vectors=[]
    # Read the path itself, without stroke width. Convert PDF points at 1:100 into metres.
    for obj in page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_PATH],max_depth=1):
        count=pdf.raw.FPDFPath_CountSegments(obj)
        if count<4:
            continue
        line=[]
        for j in range(count):
            seg=pdf.raw.FPDFPath_GetPathSegment(obj,j)
            x,y=ctypes.c_float(),ctypes.c_float()
            if not pdf.raw.FPDFPathSegment_GetPoint(seg,x,y):
                raise ValueError("Vector PDF ilegible")
            line.append(obj.get_matrix().on_point(x.value,y.value))
        span=np.ptp(np.array(line),axis=0)*.0254*100/72
        if (count>=8 or (min(span)>1 and not np.allclose(span,[42,29.7],atol=.01)
                        and max(span)<31 and span[1]<17)):
            vectors.append(span)
    page.close()
    doc.close()
    largest=max(vectors,key=lambda v:v[0]*v[1])
    compare(vals[:2],largest)
    return [*largest,vals[2]]


def compare(reference,actual):
    a,b=np.asarray(reference),np.asarray(actual)
    if a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Mediciones incompletas")
    error=float(np.max(np.abs(a-b)))*1000
    if error>1:
        raise ValueError(f"Desviación de {error:.5f} mm en {actual}")
    return error


def check(s,base):
    expected=s.building.dimensions()
    report=json.loads((base/"web/validator.json").read_bytes())
    web=base/"web/site/building.glb"
    if report["issues"]["numErrors"] or web.stat().st_size>15_000_000:
        raise ValueError("GLB inválido o demasiado grande")
    dims={"step":bounds(base/"model/master.step")[1],
          "master_glb":glb_dims(base/"model/master.glb"),
          "web_glb":glb_dims(web),"dxf":dxf_dims(base/"plan-out/planta.dxf"),
          "pdf":pdf_dims(base/"plan-out/planta.pdf")}
    sheet=pdf.PdfDocument(base/"sheet/lamina.pdf")
    length=len(sheet)
    sheet.close()
    if length!=1:
        raise ValueError("Lámina incompleta")
    with (base/"render/coast.png").open("rb") as image:
        resolution=struct.unpack_from(">II",image.read(24),16)
    if resolution!=(1920,1080):
        raise ValueError("Resolución inesperada")
    return dict(**(footprint_error(s.building,base/"plan-out/planta.dxf") if s.building.outline else {}),
        expected_m=expected,readback_m=dims,errors_mm={k:compare(expected,v) for k,v in dims.items()},
        web_bytes=web.stat().st_size,glb_errors=report["issues"]["numErrors"],warnings=report["issues"]["numWarnings"],
        resolution=resolution,scope="XY geométricas. Altura rotulada en DXF/PDF. No certifica elementos individuales.")
