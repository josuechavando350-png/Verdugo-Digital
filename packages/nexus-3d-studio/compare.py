"""Read-only regression report for the two delivered, synthetic test cases."""
from pathlib import Path
from hashlib import sha256
import json

from spec import read


def inspect(source):
    s = read(source)
    out = Path("out") / s.project
    result = {"input": source.name, "scene_sha256": sha256(source.read_bytes()).hexdigest(),
              "project": s.project, "files": {}, "time_seconds": {}}
    for stage in ("model", "scene", "render", "web", "plan-out", "sheet", "check"):
        manifest = json.loads((out / stage / "manifest.json").read_bytes())
        if manifest["scene_sha256"] != result["scene_sha256"]:
            raise ValueError("El manifiesto corresponde a otra escena")
        result["time_seconds"][stage] = manifest["seconds"]
        for name, digest in manifest["sha256"].items():
            path = out / stage / name
            if not path.resolve().is_relative_to(out.resolve()) or sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Huella incorrecta en {stage}")
            result["files"][stage + "/" + name] = digest
    result["metrics"] = json.loads((out / "check/measurements.json").read_bytes())
    result["mobile"] = json.loads((out / "check/mobile.json").read_bytes())
    return result


def compare_builds():
    a,b = (inspect(Path(name)) for name in ("scene.yaml", "variante.yaml"))
    delta = b["metrics"]["expected_m"][0] - a["metrics"]["expected_m"][0]
    if abs(delta-.6)>1e-8:
        raise ValueError("La prueba requiere una variación de 600 mm")
    change = {}
    for key, dims in a["metrics"]["readback_m"].items():
        actual = b["metrics"]["readback_m"][key][0] - dims[0]
        change[key] = round(actual*1000,6)
        if abs(actual-delta)>.001:
            raise ValueError(f"No se propagó el cambio a {key}")
    for name in ("model/master.step","model/master.glb","web/site/building.glb","web/site/index.html",
                 "render/coast.png","plan-out/planta.dxf","plan-out/planta.pdf","sheet/lamina.pdf"):
        if a["files"][name]==b["files"][name]:
            raise ValueError(f"Salida idéntica tras cambiar de escena en {name}")
    return {"change_mm": change, "tests": [a,b]}


if __name__=="__main__":
    print(json.dumps(compare_builds(), indent=2, ensure_ascii=False))
