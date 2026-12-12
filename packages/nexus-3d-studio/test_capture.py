"""Cheap procedural clips exercise only intake, never COLMAP or gsplat."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from capture import inspect_capture


def test_data(folder):
    samples = []
    for name, seconds, source, distance in (
        ("breve",8,"testsrc2",None), ("fijo",120,"color",2.),
        ("sin-escala",120,"testsrc2",None), ("movimiento",120,"testsrc2",2.)):
        path = folder/(name+".mp4")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i",f"{source}=s=128x72:r=4",
            "-t",str(seconds),"-an","-c:v","libx264","-threads","2","-preset","ultrafast",str(path)],
            check=True,timeout=45)
        samples.append(dict(synthetic=name,**inspect_capture(path,folder/name,distance)))
    return samples


class PreflightTests(unittest.TestCase):
    def test_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            brief, static, no_scale, moving = test_data(root)
            self.assertEqual(brief["frames_sampled"],16)
            self.assertGreaterEqual(len(brief["reasons"]),2)
            self.assertEqual(static["near_static_fraction"],1)
            self.assertEqual(no_scale["status"],"incompleto")
            self.assertEqual(moving["status"],"requiere revisión visual")
            self.assertEqual(moving["frames_sampled"],240)
            self.assertFalse(any(r["reconstructed"] or r["uploaded"] for r in (brief,static,no_scale,moving)))
            for invalid in [-1.,0.,float("nan")]:
                with self.assertRaises(ValueError):
                    inspect_capture(root/"movimiento.mp4",root,invalid)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(test_data(Path(temp)),ensure_ascii=False,indent=2))
