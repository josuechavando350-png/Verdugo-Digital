"""Read one untrusted drawing locally. Geometry stays advisory until manual review."""
import ctypes
import json
import re
import shutil
import subprocess
import tempfile
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from time import monotonic

import numpy as np
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union, polygonize
from spec import Scene, Review, read


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def outlines_dxf(path):
    import ezdxf
    from ezdxf import units
    from ezdxf.path import make_path
    doc = ezdxf.readfile(path)
    ms = doc.modelspace()
    try:
        factor = units.conversion_factor(doc.units, units.M) if doc.units else None
    except (ValueError, TypeError, IndexError):
        factor = None
    lines = []
    for obj in ms.query("LWPOLYLINE POLYLINE"):
        if obj.is_closed:
            curve = make_path(obj)
            if len(curve) > 12000:
                raise ValueError("Demasiados segmentos")
            lines.append((obj.dxf.layer, Polygon([(p.x, p.y) for p in curve.flattening(.001/(factor or 1))])))
    # Drafting exports often use one LINE per edge, with no closed polyline.
    by_layer = {}
    for edge in ms.query("LINE"):
        points = [tuple(edge.dxf.start)[:2], tuple(edge.dxf.end)[:2]]
        if points[0] != points[1]:
            by_layer.setdefault(edge.dxf.layer, []).append(LineString(points))
    for layer, edges in by_layer.items():
        if len(edges) > 100000:
            raise ValueError("Demasiadas líneas en una capa")
        lines.extend((layer, p) for p in polygonize(edges))
    dims = []
    for d in ms.query("DIMENSION"):
        if d.dimtype in (0, 1):
            dims.append(float(d.get_measurement()))
    return lines, factor, dims, f"INSUNITS {doc.units}", "dxf"


def outlines_dwg(path):
    with tempfile.TemporaryDirectory() as temp:
        src = Path(temp)/"source.dwg"
        shutil.copyfile(path, src)
        subprocess.run(["dwg2dxf", "--as", "r2010", "-o", "drawing.dxf", "source.dwg"],
                       cwd=temp, check=True, timeout=90, stdout=subprocess.DEVNULL)
        result = outlines_dxf(Path(temp)/"drawing.dxf")
        return *result[:-1], "dwg"


def outlines_ifc(path):
    import ifcopenshell
    import ifcopenshell.geom as geom
    doc = ifcopenshell.open(str(path))
    config = geom.settings()
    config.set("use-world-coords", True)
    lines = []
    for kind in ("IfcSlab", "IfcSpace", "IfcFooting"):
        for item in doc.by_type(kind):
            if not item.Representation:
                continue
            shape = geom.create_shape(config, item)
            xy = np.array(shape.geometry.verts).reshape(-1, 3)[:, :2]
            triangles = np.array(shape.geometry.faces).reshape(-1, 3)
            if len(triangles) > 100000:
                raise ValueError("Demasiadas caras en el elemento IFC")
            pieces = (Polygon(xy[indices]) for indices in triangles)
            union = unary_union([p for p in pieces if p.area > 1e-10])
            for p in getattr(union, "geoms", [union]):
                if p.geom_type == "Polygon":
                    lines.append((kind+" #"+str(item.id()), p))
    return lines, 1., [], "IfcOpenShell · proyección en metros", "ifc"


def paths_pdf(page, api):
    w, h = page.get_size()
    lines = []
    for obj in page.get_objects(filter=[api.FPDF_PAGEOBJ_PATH], max_depth=1):
        n = api.FPDFPath_CountSegments(obj)
        if not 3 <= n <= 12000:
            continue
        matrix = obj.get_matrix()
        points = []
        for j in range(n):
            seg = api.FPDFPath_GetPathSegment(obj, j)
            kind = api.FPDFPathSegment_GetType(seg)
            if kind == api.FPDF_SEGMENT_MOVETO:
                points = []
            if kind == api.FPDF_SEGMENT_BEZIERTO:
                points = []
                break
            x, y = ctypes.c_float(), ctypes.c_float()
            if not api.FPDFPathSegment_GetPoint(seg, x, y):
                break
            points.append(matrix.on_point(x.value, y.value))
            if len(points) >= 3 and (api.FPDFPathSegment_GetClose(seg) or points[0] == points[-1]):
                p = Polygon(points)
                if w*h*.00005 < p.area < w*h*.88:
                    lines.append(("Trazado "+str(len(lines)+1), p))
                points = []
    return lines


def ink_pdf(page):
    """Approximate bounds of connected ink. Never guess a scale from the page size."""
    from scipy import ndimage
    w, h = page.get_size()
    scale = min(4., 3250/max(w, h))
    bmp = page.render(scale=scale)
    try:
        ink = bmp.to_numpy()[:, :, :3].mean(axis=2) < 145
    finally:
        bmp.close()
    labels, count = ndimage.label(ink, structure=np.ones((3, 3)))
    if count > 120000:
        raise ValueError("Demasiado ruido en el escaneo")
    lines = []
    for area in ndimage.find_objects(labels):
        if not area:
            continue
        y, x = area
        p = box(x.start/scale, h-y.stop/scale, x.stop/scale, h-y.start/scale)
        if w*h*.003 < p.area < w*h*.88:
            lines.append(("Envolvente de tinta "+str(len(lines)+1), p))
    return lines


def outlines_pdf(path, number, scale):
    import pypdfium2 as pdf
    with pdf.PdfDocument(path) as doc:
        if not 1 <= number <= len(doc):
            raise ValueError("Página inexistente")
        page = doc[number-1]
        if not 0 < min(page.get_size()) or max(page.get_size()) > 24000:
            raise ValueError("Tamaño de página fuera de rango")
        tp = page.get_textpage()
        text = tp.get_text_bounded()
        tp.close()
        found = {int(n) for n in re.findall(r"\b1\s*:\s*([1-9]\d{0,4})\b", text)}
        reason = "escala declarada" if scale else "escala leída"
        if not scale and len(found) == 1:
            scale = found.pop()
        factor = .0254*scale/72 if scale else None
        lines = paths_pdf(page, pdf.raw)
        mode = "pdf-vectorial"
        if not lines:
            lines = ink_pdf(page)
            mode = "pdf-raster"
        dims = [float(m.replace(",", ".")) for m in re.findall(r"\b(\d+(?:[.,]\d+)?)\s*m\b", text)]
        return lines, factor, dims, f"{reason} 1:{scale}" if scale else "sin escala", mode


def extract(source, page=1, scale=None):
    if source.stat().st_size > 50000000 or not source.is_file():
        raise ValueError("Archivo fuera de límite")
    suffix = source.suffix.lower()
    if scale is not None and not 1 <= scale <= 99999:
        raise ValueError("Escala inválida")
    if suffix != ".pdf" and (page != 1 or scale is not None):
        raise ValueError("Página y escala solo se aplican a PDF")
    parsers = {".dxf": outlines_dxf, ".dwg": outlines_dwg, ".ifc": outlines_ifc,
               ".pdf": lambda p: outlines_pdf(p, page, scale)}
    if suffix not in parsers:
        raise ValueError("Se requiere PDF, DXF, DWG o IFC")
    sha = digest(source)
    shapes, factor, dims, reason, mode = parsers[suffix](source.resolve())
    if digest(source) != sha:
        raise ValueError("Cambió el plano durante la lectura")
    if factor is None and suffix != ".pdf":
        dims = []
    if suffix != ".pdf":
        dims = [x*factor for x in dims]
    shapes = sorted(((name, p) for name, p in shapes if p.is_valid and p.area > 0),
                    key=lambda pair: pair[1].area, reverse=True)
    polygons = []
    for name, p in shapes[:100]:
        x, y, X, Y = p.bounds
        size = [round(v*factor, 6) for v in (X-x, Y-y)] if factor else None
        contour = p.simplify(max(X-x, Y-y)*.00001)
        if len(contour.exterior.coords) > 10000:
            raise ValueError("Contorno demasiado detallado")
        polygons.append(dict(id=len(polygons)+1, label=name[:100], status="inferida",
                             size_m=size, outline=list(contour.exterior.coords)))
    if not polygons:
        raise ValueError("Sin contornos utilizables en esta página")
    return dict(format=mode, source_sha256=sha, page=page, calibration=reason,
                metres_per_unit=factor, polygons=polygons,
                dimensions=[dict(value_m=round(x, 6), status="inferida") for x in dims[:120] if np.isfinite(x)])


def prepare(source, base, page=1, scale=None):
    start = monotonic()
    data = extract(source, page, scale)
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        work = Path(tmp)
        proposal = work/"propuesta.json"
        write(proposal, data)
        review = Path(__file__).with_name("review.html").read_text()
        embed = json.dumps(dict(data, proposal_sha256=digest(proposal)), ensure_ascii=True)
        (work/"revisar.html").write_text(review.replace("__PROPOSAL__", embed.replace("<", "\\u003c")))
        tools = {k: version(k) for k in ("scipy", "shapely", "pypdfium2", "ezdxf", "ifcopenshell")}
        if data["format"] == "dwg":
            tools["LibreDWG"] = subprocess.check_output(["dwg2dxf", "--version"], text=True, timeout=5).strip()
        write(work/"manifest.json", dict(stage="plan-in", source_sha256=data["source_sha256"],
              format=data["format"], versions=tools, licenses="THIRD_PARTY.md", seconds=round(monotonic()-start, 4),
              sha256={f.name: digest(f) for f in work.iterdir()}))
        dest = base/"plan-in"
        if dest.exists():
            shutil.rmtree(dest)
        work.rename(dest)
    return dest


def confirm(source, decision, base, template):
    start = monotonic()
    dest = base/"plan-in"
    proposal = dest/"propuesta.json"
    data = json.loads(proposal.read_bytes())
    if decision.stat().st_size > 4096:
        raise ValueError("Revisión demasiado grande")
    decision_hash = digest(decision)
    review = Review.model_validate_json(decision.read_bytes())
    if digest(decision) != decision_hash:
        raise ValueError("Cambió la confirmación")
    if review.proposal_sha256 != digest(proposal) or review.source_sha256 != digest(source):
        raise ValueError("La revisión corresponde a otro archivo")
    if data["source_sha256"] != review.source_sha256 or not any(p["id"] == review.polygon for p in data["polygons"]):
        raise ValueError("Contorno inexistente o fuente diferente")
    scene = read(template).model_dump()
    scene["building"].update(width=review.width, depth=review.depth)
    scene.update(project=base.name, review=review.model_dump())
    Scene.model_validate_json(json.dumps(scene))
    result = base/"confirmado"
    result.mkdir(exist_ok=True)
    if result.is_symlink():
        raise ValueError("Destino externo")
    # Never overwrite an existing decision, even if an older source has the same project name.
    path = result/(decision_hash+".yaml")
    with path.open("x") as f:
        json.dump(scene, f, ensure_ascii=False, indent=2)
    with path.with_suffix(".manifest.json").open("x") as fp:
        json.dump(dict(stage="confirm-plan", inputs=dict(source=review.source_sha256,
            proposal=review.proposal_sha256, decision=decision_hash, template=digest(template)),
            status="confirmada", scope=["building.width", "building.depth"], sha256={path.name:digest(path)},
            licenses="THIRD_PARTY.md", versions={"pydantic":version("pydantic")},
            seconds=round(monotonic()-start, 4)), fp, indent=2)
    return path
