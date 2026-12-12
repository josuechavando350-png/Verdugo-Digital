from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import tempfile
import subprocess

import ezdxf
from pydantic import ValidationError
from estate import Estate, report, solids
from checks import footprint_error
from spec import read, Scene
import depth


def fixture():
    return dict(proyecto="Estudio",terreno=dict(frente=25,poligono=[[0,0],[25,0],[25,20],[0,20]]),
        niveles=3,altura_nivel=3.0,mar="y=0",condos=[
        dict(n=1,x=[1,5],y=[3,14],terraza_desde=1,estatus="disponible"),
        dict(n=2,x=[6,10],y=[4,15],terraza_desde=2,estatus="vendido")],
        alberca=[dict(x=[15,18],y=[1,5.04])],
        amenidades=dict(x=[15,20],y=[5,12],altura=3.3),
        lobby=dict(x=[19,24],y=[15,19],altura=3.5))


class SiteTests(TestCase):
    def test_inventory_without_multiplication(self):
        s=Estate.model_validate_json(json.dumps(fixture()))
        r=report(s)
        self.assertEqual(len(r["por_modulo_y_planta"]),2)
        self.assertEqual(r["terreno_m2"],500)
        self.assertEqual(r["altura_m"],9)
        self.assertEqual(r["por_modulo_y_planta"][0]["terraza_m2"],8)
        self.assertFalse(r["aprobado"])
        self.assertEqual(r["advertencias"][0]["traslape_m2"],.12)
        self.assertEqual(max(p["z1"] for p in solids(s)),9)
        self.assertTrue(all(u.precio is None for u in s.condos))

    def test_bad_imports(self):
        for key,value in [('n',2),('precio',0),('precio',True),('estatus','pronto'),
                          ('x',[3,1]),('terraza_desde',4),('script','x')]:
            raw=fixture()
            raw["condos"][0][key]=value
            with self.assertRaises(ValidationError):
                Estate.model_validate_json(json.dumps(raw))
        raw=fixture()
        raw['whatsapp_ventas']='https://example.org'
        with self.assertRaises(ValidationError):
            Estate.model_validate_json(json.dumps(raw))

    def test_crossed_or_diagonal(self):
        source=json.loads(Path("patio.yaml").read_bytes())
        for ring in [[[0,0],[1,1],[0,1],[1,0]],[[0,0],[1,0],[1,1],[.1,1]]]:
            source["building"]["outline"]=ring
            with self.assertRaises(ValidationError):
                Scene.model_validate_json(json.dumps(source))

    def test_same_dimensions_wrong_shape(self):
        b=read(Path("patio.yaml")).building
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.dxf"
            doc=ezdxf.new()
            doc.modelspace().add_lwpolyline([(-11.5,0),(11.5,0),(11.5,12),(-11.5,12)],
                close=True,dxfattribs={"layer":"LOSA"})
            doc.saveas(path)
            with self.assertRaisesRegex(ValueError,"Contorno"):
                footprint_error(b,path)

    def test_disallowed_weights(self):
        with patch.dict(depth.LOCK,{"repo":"other/revision"}):
            with self.assertRaises(ValueError):
                depth.verify()
        with tempfile.TemporaryDirectory() as folder,patch.object(depth,"WEIGHTS",Path(folder)):
            (Path(folder)/'README.md').write_text('changed')
            with self.assertRaises(ValueError):
                depth.verify()

    def test_layout_presets(self):
        subprocess.run(["node","--input-type=module","-e","""
            import {design,footprints} from './design/layout.mjs'
            import assert from 'node:assert/strict'
            for(const outline of Object.values(footprints))
             for(const width of [16,30])for(const depth of [8,16])for(const levels of [1,6]){
                const g=design({width,depth,levels,outline,storey:3.25,terrace:2.2})
                assert.ok(g.area>0 && g.area<=width*depth)
                assert.equal(g.solids.filter(s=>s.z0===0).length,1)
                assert.ok(g.solids.every(s=>s.z0<s.z1))
             }
        """],check=True,timeout=10)
