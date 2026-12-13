from pathlib import Path
import csv
import json
import tempfile
import unittest

from pydantic import ValidationError
from checks import compare, glb_dims
from spec import Scene, read
from model import parts, build


class StudioTests(unittest.TestCase):
    def test_inventory(self):
        with open("sources.csv") as file:
            rows=list(csv.DictReader(file))
        self.assertEqual(len(rows),161)
        with open("reference-lock.csv") as stream:
            pinned={int(r["id"]):r["repository"] for r in csv.DictReader(stream)}
        self.assertEqual(len(pinned),161)
        self.assertEqual(len({r["repository"].lower() for r in rows}),161)
        self.assertEqual({int(r["entry"]):r["repository"] for r in rows},pinned)
        for row in rows:
            self.assertEqual(int(row["position"]),(int(row["entry"])-1)%100+1)
            self.assertEqual(row["entry"],row["canonical_id"])
            self.assertIn(row["scope"],["chain","component"])

    def test_invalid_inputs(self):
        for field,bad in [("project","../outside"),("units","mm"),("palms",99),
                          ("outputs",["shell"]),("extra",True)]:
            payload=json.loads(Path("scene.yaml").read_bytes())
            payload[field]=bad
            with self.assertRaises(ValidationError, msg=field):
                Scene.model_validate_json(json.dumps(payload))

    def test_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"scene.yaml"
            p.write_text('{"project":"first","project":"second"}')
            with self.assertRaisesRegex(ValueError,"repetido"):
                read(p)

    def test_sections(self):
        for scene in ["scene.yaml","variante.yaml"]:
            b=read(Path(scene)).building
            coords=list(parts(b))
            self.assertGreater(len(coords),100)
            for material,(x,y,z,X,Y,Z),r in coords:
                self.assertTrue(-b.width/2<=x<X<=b.width/2)
                self.assertTrue(0<=y<Y<=b.depth)
                self.assertTrue(0<=z<Z<=b.height+.00001)
            self.assertEqual(sum(t[2]==.76 for t in coords),b.levels+1)

    def test_tolerance_is_in_millimetres(self):
        self.assertLess(compare([10],[10.0009]),1)
        for value in (10.0011,10.008,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                compare([10],[value])

    def test_glb_from_changed_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            b=read(Path("variante.yaml")).building
            build(b,path)
            self.assertLess(compare(b.dimensions(),glb_dims(path/"master.glb")),1)
            with self.assertRaises(ValueError):
                compare(read().building.dimensions(),glb_dims(path/"master.glb"))

    def test_no_disallowed_downloads(self):
        for filename in ["uv.lock","package-lock.json","assets.json","encoder.json"]:
            txt=Path(filename).read_text().lower()
            for blocked in ("nvdiffrast","nvdiffrec","rmbg","pymupdf","gsap","comfyui"):
                self.assertNotIn(blocked,txt)


if __name__=="__main__":
    unittest.main()
