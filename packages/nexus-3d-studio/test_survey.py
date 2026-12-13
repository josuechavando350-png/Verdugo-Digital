"""Independent contract tests. Run with uv run --locked --group fit."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import ground
import inventory
from survey import Calibration,align,triangulate,Control
from field_report import surface_check
from survey_fixture import elevation


def setup():
    cameras={
        i:np.array([[500.,0,320,-500.*i],[0,500.,240,0],[0,0,1.,0]])
        for i in range(3)}
    pts=np.array([[-1.,-1,8],[2.,-1,8],[1.,1.,8],[-.2,.5,8.3]])
    controls=[]
    for n,point in enumerate(pts):
        views=[]
        for k,P in cameras.items():
            a,b,c=P@np.r_[point,1.]
            views.append((k,a/c,b/c))
        target=point*2+[3.,6.,-16.]
        controls.append(Control(xyz=tuple(target*1000.),views=views,check=n==3))
    cal=Calibration(synthetic=True,video_sha256="1"*64,width=640,height=480,focal_px=500.,
        unit="mm",controls=controls)
    return cameras,cal


class Controls(unittest.TestCase):
    def test_unseen_checkpoint_and_unit_conversion(self):
        cameras,cal=setup()
        R,s,t,stats=align(cal,cameras)
        self.assertAlmostEqual(s,2.,places=9)
        np.testing.assert_allclose(t,[3.,6.,-16.],atol=1e-8)
        self.assertAlmostEqual(np.linalg.det(R),1.)
        self.assertLess(max(stats["check_m"]),1e-7)

    def test_changed_checkpoint_fails(self):
        cameras,cal=setup()
        cal.controls[-1].xyz=(200.,2.,4.)
        with self.assertRaisesRegex(ValueError,"15 cm"):
            align(cal,cameras)

    def test_degenerate_pair(self):
        cameras,cal=setup()
        with self.assertRaises(ValueError):
            triangulate(cal.controls[0],{0:cameras[0]})
        with self.assertRaises(ValueError):
            triangulate(cal.controls[0],{0:cameras[0],1:cameras[0]})

    def test_bad_calibration(self):
        cameras,cal=setup()
        for kind in ("no_test","repeated","outside","nonfinite"):
            data=cal.model_dump(mode="json")
            if kind=="no_test":
                data["controls"][-1]["check"]=False
            elif kind=="repeated":
                data["controls"][0]["views"][0][0]=1
            elif kind=="outside":
                data["controls"][0]["views"][0][1]=640
            else:
                data["focal_px"]=float("nan")
            with self.assertRaises(ValueError):
                Calibration.model_validate_json(json.dumps(data))

    def test_outlier_view(self):
        cameras,cal=setup()
        cal.controls[0].views[1]=(1,10.,60.)
        with self.assertRaises(ValueError):
            triangulate(cal.controls[0],cameras)


class Geometry(unittest.TestCase):
    def test_flat_volume(self):
        x,y=np.meshgrid(np.arange(-2.,3.),np.arange(-1.,4.))
        for height,expected in [(-.5,(0.,2.)),(.25,(1.,0.))]:
            r=ground.earthwork(np.stack((x,y,x*0+height),axis=-1),2.,2.)
            self.assertEqual((r["cut_m3"],r["fill_m3"]),expected)

    def test_gap_rejected(self):
        holes=np.array([[-20,-15,0],[20,-15,0],[20,18,0],[-20,18,0]])
        with self.assertRaisesRegex(ValueError,"2.5 m"):
            ground.terrain_grid(holes,20.,10.)

    def test_independent_surface_readback(self):
        x,y=np.meshgrid(np.arange(5.),np.arange(5.))
        g=np.stack([x,y,elevation(x,y)],axis=-1)
        self.assertEqual(surface_check(g)["max_mm"],0.)
        g[2,2,2]+=.42
        self.assertAlmostEqual(surface_check(g)["max_mm"],420.)
        g[0,0,2]=np.nan
        with self.assertRaises(ValueError):
            surface_check(g)


class Counts(unittest.TestCase):
    def test_no_duplicate_execution(self):
        r=inventory.inventory()
        self.assertEqual((r["entries"],r["unique"]),(161,161))
        self.assertEqual(r["counts"],{"prueba local":137,"componente probado":24})
        self.assertTrue({2,71,81,82,98,183}.isdisjoint({row["entry"] for row in r["rows"]}))
        self.assertEqual(r["counts"]["prueba local"],137)
        self.assertEqual(len({row["repository"].lower() for row in r["rows"] if row["state"]=="prueba local"}),137)
        for row in r["rows"]:
            if row["state"]=="prueba local":
                self.assertTrue(Path(row["code"]).is_file())
                self.assertTrue(Path(row["evidence"]).is_file())

    def test_cannot_count_blocked_or_unimplemented(self):
        for ident in (2,183,71):
            with patch.dict(inventory.FIELD,{ident:("n3d","python","duplicado")}):
                with self.assertRaises(ValueError):
                    inventory.inventory()
        with patch.dict(inventory.FIELD,{11:("n3d","operation_that_does_not_exist","falsa")}):
            with self.assertRaisesRegex(ValueError,"operación"):
                inventory.inventory()

    def test_missing_snapshot_fails(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                inventory.verify_snapshot(Path(d))


if __name__=="__main__":
    unittest.main()
