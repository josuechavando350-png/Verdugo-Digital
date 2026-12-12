"""Generated fixtures only. No client drawing enters the test suite."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import ezdxf
import pypdfium2 as pdf
from intake import confirm, digest, extract, prepare, write
from spec import read


def make_dxf(path, units=6):
    d = ezdxf.new("R2000", units=units)
    d.modelspace().add_lwpolyline([(0,0), (21.6,0), (21.6,10.8), (0,10.8)], close=True)
    d.saveas(path)


def make_ifc(path):
    from ifcopenshell.api import project, root, unit, context, geometry
    f = project.create_file()
    root.create_entity(f, ifc_class="IfcProject", name="Fixture")
    unit.assign_unit(f)
    settings = context.add_context(f, context_type="Model")
    body = context.add_context(f, context_type="Model", context_identifier="Body",
                               target_view="MODEL_VIEW", parent=settings)
    slab = root.create_entity(f, ifc_class="IfcSlab")
    rep = geometry.add_slab_representation(f, context=body, depth=.2,
          polyline=[(0.,0.), (21.6,0.), (21.6,10.8), (0.,10.8), (0.,0.)])
    geometry.assign_representation(f, product=slab, representation=rep)
    geometry.edit_object_placement(f, product=slab)
    f.write(str(path))


def make_vector(path):
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle
    fig = Figure(figsize=(12, 7))
    axes = fig.add_axes([0, 0, 1, 1])
    axes.set(xlim=(0, 30.48), ylim=(0, 17.78))
    axes.set_axis_off()
    axes.add_patch(Rectangle((4, 3), 21.6, 10.8, fill=False, lw=.7))
    axes.text(4, 15, "1:100     21.600 m     10.800 m")
    fig.savefig(path, format="pdf")


def make_scan(source, target):
    with pdf.PdfDocument(source) as doc, pdf.PdfDocument.new() as scan:
        page = doc[0]
        w, h = page.get_size()
        bmp = page.render(scale=3)
        output = scan.new_page(w, h)
        image = pdf.PdfImage.new(scan)
        image.set_bitmap(bmp)
        image.set_matrix(pdf.PdfMatrix(w, 0, 0, h, 0, 0))
        output.insert_obj(image)
        output.gen_content()
        scan.save(target)
        bmp.close()


def samples(root):
    make_dxf(root/"base.dxf")
    subprocess.run(["dxf2dwg","--as","r2010","-o","base.dwg","base.dxf"], cwd=root,
                   capture_output=True, check=True, timeout=30)
    make_ifc(root/"base.ifc")
    make_vector(root/"base.pdf")
    make_scan(root/"base.pdf", root/"scan.pdf")
    result = []
    for filename in ("base.dxf", "base.dwg", "base.ifc", "base.pdf", "scan.pdf"):
        source = root/filename
        folder = prepare(source, root/filename.replace(".", "-"), scale=100 if filename=="scan.pdf" else None)
        data = json.loads((folder/"propuesta.json").read_text())
        item = data["polygons"][0]
        result.append(dict(name=filename, format=data["format"], source_sha256=digest(source),
                           proposal_sha256=digest(folder/"propuesta.json"), size_m=item["size_m"],
                           status=item["status"], calibration=data["calibration"]))
    return result


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)/"test-case"
        self.source = Path(tmp.name)/"base.dxf"
        self.decision = Path(tmp.name)/"decision.json"
        make_dxf(self.source)

    def test_formats(self):
        records = samples(self.source.parent)
        self.assertEqual({d["format"] for d in records}, {"pdf-vectorial","pdf-raster","dxf","dwg","ifc"})
        for item in records:
            self.assertEqual(item["status"], "inferida")
            for value, expected in zip(item["size_m"], (21.6, 10.8)):
                self.assertAlmostEqual(value, expected, delta=.06 if item["format"]=="pdf-raster" else .001)
        self.assertIsNone(extract(self.source.parent/"scan.pdf")["polygons"][0]["size_m"])
        vector = extract(self.source.parent/"base.pdf")
        self.assertEqual([d["value_m"] for d in vector["dimensions"]], [21.6,10.8])
        self.assertTrue(all(d["status"]=="inferida" for d in vector["dimensions"]))

    def test_separate_lines_in_mm(self):
        doc = ezdxf.new("R2010", units=4)
        points = [(0,0),(21600,0),(21600,10800),(0,10800),(0,0)]
        for a,b in zip(points, points[1:]):
            doc.modelspace().add_line(a,b)
        doc.saveas(self.source)
        self.assertEqual(extract(self.source)["polygons"][0]["size_m"], [21.6,10.8])

    def test_rejection(self):
        with self.assertRaises(ValueError):
            extract(self.source, page=3)
        make_dxf(self.source, 0)
        self.assertIsNone(extract(self.source)["polygons"][0]["size_m"])
        empty = self.source.parent/"empty.dxf"
        ezdxf.new().saveas(empty)
        with self.assertRaises(ValueError):
            extract(empty)

    def test_no_silent_promotion(self):
        proposal = prepare(self.source,self.base)/"propuesta.json"
        with self.assertRaises(ValueError):
            read(proposal)
        self.assertFalse(list(self.base.rglob("*.yaml")))
        approved = dict(proposal_sha256=digest(proposal),source_sha256=digest(self.source),
                        width=22.2,depth=10.6,confirmed=True,polygon=1)
        def apply(fields):
            write(self.decision, fields)
            return confirm(self.source, self.decision, self.base, Path("scene.yaml"))
        for invalid in (dict(confirmed=False), dict(confirmed="true"), dict(width=31.),
                        dict(source_sha256="0"*64), dict(proposal_sha256="0"*64), dict(polygon=2)):
            with self.assertRaises(ValueError):
                apply(approved | invalid)
        self.assertFalse(list(self.base.rglob("*.yaml")))
        scene = apply(approved)
        self.assertEqual(read(scene).building.dimensions()[:2], [22.2, 10.6])
        meta = json.loads(scene.with_suffix(".manifest.json").read_text())
        self.assertEqual(meta["sha256"][scene.name], digest(scene))
        with self.assertRaises(FileExistsError):
            apply(approved)
        altered = json.loads(scene.read_text())
        altered["building"]["width"]=21.6
        write(scene, altered)
        with self.assertRaises(ValueError):
            read(scene)
        self.source.write_bytes(self.source.read_bytes()+b"\n")
        with self.assertRaises(ValueError):
            apply(approved)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(samples(Path(tmp)), ensure_ascii=False, indent=2))
