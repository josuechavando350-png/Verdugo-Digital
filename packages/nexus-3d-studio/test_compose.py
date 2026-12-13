from pathlib import Path
from unittest import TestCase
import csv
import io
import json
import struct
import tempfile

from compose import BriefError, audit, boxes, compose, glb, interpret, produce
from estate import Estate, report, solids

TARGET = ("Genera un desarrollo inmobiliario de lujo frente al mar, con 40 departamentos, albercas, "
          "vegetación tropical, interiores amueblados, iluminación ultrarrealista, recorrido cinematográfico, "
          "planos arquitectónicos, maqueta interactiva, página web y panel de ventas.")


class ComposeTests(TestCase):
    def test_target_request(self):
        r = compose(TARGET, "Marea")
        p = r["program"]
        self.assertEqual(r["unknown"], [])
        self.assertEqual(p["reparto"], dict(modulos=10, niveles=4, departamentos=40))
        self.assertEqual(len(r["site"]["alberca"]), 2)
        self.assertEqual({e["pedido"] for e in p["entregas"]},
                         {"amueblado", "maqueta", "panel", "planos", "recorrido", "render", "vegetacion", "web"})
        site = Estate.model_validate_json(json.dumps(r["site"]))
        self.assertEqual(report(site)["advertencias"], [])
        self.assertEqual(max(q["z1"] for q in solids(site)), 13.6)
        rows = list(csv.DictReader(io.StringIO(r["inventory"])))
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({q["departamento"] for q in rows}), 40)
        self.assertTrue(all(q["precio_mxn"] == "" and q["estatus"] == "disponible" for q in rows))
        self.assertFalse(p["ejecutado"])

    def test_every_type_passes_the_plan_checks(self):
        for rec in (1, 2, 3):
            for grade in ("de lujo ", ""):
                r = compose(f"Conjunto {grade}con 12 departamentos de {rec} recámaras y una alberca")
                plan = r["plan"]
                self.assertEqual(audit(plan), [], plan["tipo"])
                kinds = [q["tipo"] for q in plan["habitaciones"]]
                self.assertEqual(kinds.count("recamara"), rec)
                self.assertGreaterEqual(kinds.count("bano"), 1)
                self.assertTrue(all(v >= .4 for v in plan["holguras_m"].values()))
                self.assertEqual(report(Estate.model_validate_json(json.dumps(r["site"])))["advertencias"], [])

    def test_one_changed_measure_moves_everything(self):
        a = compose("20 departamentos de lujo con 2 recámaras")
        b = compose("20 departamentos de lujo con 2 recámaras, módulos de 9.6 x 13 m")
        self.assertEqual(a["plan"]["ancho"], 8.4)
        self.assertEqual((b["plan"]["ancho"], b["plan"]["fondo"]), (9.6, 13.0))
        self.assertEqual(audit(b["plan"]), [])
        unit = b["site"]["condos"][0]
        self.assertAlmostEqual(unit["x"][1] - unit["x"][0], 9.6)
        self.assertAlmostEqual(unit["y"][1] - unit["y"][0], 13.0)
        self.assertGreater(b["site"]["terreno"]["frente"], a["site"]["terreno"]["frente"])
        self.assertIn(",124.80,", b["inventory"].splitlines()[1])
        big = compose("6 departamentos con 3 recámaras, módulos de 14 x 16 m")
        self.assertEqual(audit(big["plan"]), [])

    def test_uneven_split_is_reported(self):
        r = compose("37 departamentos frente al mar")
        self.assertEqual(r["program"]["reparto"]["departamentos"], 40)
        self.assertIn("37 departamentos no se reparten", r["program"]["faltan"][0])

    def test_rejections(self):
        for text in ["Un desarrollo de lujo", "500 departamentos", "1 departamentos", "", 7, "x" * 601,
                     "30 departamentos de 9 niveles", "10 departamentos con 2 recámaras, módulos de 5 x 12 m",
                     "40 departamentos, terreno de 30 x 30 m", "144 departamentos de 1 nivel"]:
            with self.assertRaises(BriefError, msg=text):
                compose(text)
        with self.assertRaisesRegex(BriefError, "al menos"):
            compose("40 departamentos, terreno de 30 x 30 m")

    def test_given_plot_is_respected(self):
        r = compose("16 departamentos de 4 niveles con alberca, terreno de 60 x 70 m")
        self.assertEqual(r["site"]["terreno"]["poligono"][2], [60.0, 70.0])
        self.assertEqual(report(Estate.model_validate_json(json.dumps(r["site"])))["advertencias"], [])

    def test_words_and_unknown_fragments(self):
        got, unknown = interpret("Cuarenta departamentos en cinco niveles, con helipuerto zafiro y dos piscinas")
        self.assertEqual((got["departamentos"], got["niveles"], got["albercas"]), (40, 5, 2))
        self.assertEqual(unknown, ["helipuerto zafiro"])

    def test_glb_is_metric_and_complete(self):
        plan = compose(TARGET)["plan"]
        data = glb(plan)
        magic, ver, total, size, kind = struct.unpack("<4sIII4s", data[:20])
        self.assertEqual((magic, ver, total, kind), (b"glTF", 2, len(data), b"JSON"))
        doc = json.loads(data[20:20 + size])
        self.assertEqual(len(doc["nodes"]), len(boxes(plan)) + 1)
        solid = doc["nodes"][:-1]
        self.assertTrue(all(min(n["scale"]) > 0 for n in solid))
        self.assertAlmostEqual(max(n["translation"][0] + n["scale"][0] for n in solid), 8.4, places=3)
        self.assertAlmostEqual(-min(n["translation"][2] for n in solid), 12.4, places=3)
        self.assertAlmostEqual(max(n["translation"][2] + n["scale"][2] for n in solid), 3.2, places=3)
        beds = [n for n in solid if n["name"] == "Cama king"]
        self.assertEqual(beds[0]["extras"]["largo_m"], 2.0)
        self.assertEqual(data, glb(compose(TARGET)["plan"]))

    def test_files_never_keep_the_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "prueba"
            out = produce(TARGET + " Incluye helipuerto zafiro.", folder, "Prueba")
            self.assertEqual(out["sin_interpretar"], ["helipuerto zafiro"])
            names = {q.name for q in folder.iterdir()}
            self.assertEqual(names, {"site.json", "programa.json", "inventario.csv", "interior-2RL.json", "interior-2RL.glb",
                                     "interior-2RL.dxf", "interior-2RL.png", "conjunto.png", "manifest.json"})
            for q in folder.iterdir():
                self.assertNotIn(b"zafiro", q.read_bytes(), q.name)
            self.assertEqual(json.loads((folder / "programa.json").read_bytes())["fragmentos_sin_interpretar"], 1)
            import ezdxf
            doc = ezdxf.readfile(folder / "interior-2RL.dxf")
            self.assertEqual(doc.units, 6)
            sizes = sorted(round(d.dxf.actual_measurement if d.dxf.hasattr("actual_measurement") else d.get_measurement(), 3)
                           for d in doc.modelspace().query("DIMENSION"))
            self.assertEqual(sizes, [3.2, 8.4, 12.4])
            with self.assertRaises(FileExistsError):
                produce(TARGET, folder, "Prueba")
