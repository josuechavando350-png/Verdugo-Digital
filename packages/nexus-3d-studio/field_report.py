"""Portable QA notebook and acceptance evidence for a *synthetic* terrain."""
from pathlib import Path
import sys
import inspect
import json
import subprocess
from importlib.metadata import version
import numpy as np
import nbformat
from survey_fixture import elevation
from capture import fingerprint
from survey import write


def surface_check(grid):
    if grid.ndim!=3 or grid.shape[2]!=3 or not np.isfinite(grid).all():
        raise ValueError("Malla incompleta")
    x,y,z=grid.transpose(2,0,1)
    delta=np.abs(z-elevation(x,y))
    return dict(nodes=int(delta.size),median_mm=float(1000*np.median(delta)),
                p95_mm=float(1000*np.quantile(delta,.95)),max_mm=float(1000*delta.max()),
                rmse_mm=float(1000*np.sqrt(np.mean(delta**2))))


def notebook(base):
    survey=base/"survey"
    if not json.loads((survey/"quality.json").read_text())["synthetic"]:
        raise ValueError("Solo la prueba sintética dispone de superficie de referencia")
    contents=nbformat.v4
    doc=contents.new_notebook(metadata={"kernelspec":{"name":"python3","language":"python","display_name":"Python 3"}})
    script="""from pathlib import Path
import json
import numpy as np
from hashlib import sha256

def validate(stage):
    folder=Path(stage)
    manifest=json.loads((folder/'manifest.json').read_text())
    for name, expected in manifest['sha256'].items():
        p=(folder/name).resolve()
        if not p.is_relative_to(folder.resolve()) or sha256(p.read_bytes()).hexdigest()!=expected:
            raise ValueError('Archivo alterado')
    return len(manifest['sha256'])

print('Archivos comprobados', validate('survey')+validate('fit'))
"""
    heights=inspect.getsource(elevation)+"\n"+inspect.getsource(surface_check)+"""
grid=np.load('survey/surface.npy',allow_pickle=False)
print(json.dumps(surface_check(grid),indent=2))
"""
    rgb="""metrics=json.loads(Path('fit/metrics.json').read_text())
print('Vistas de validación de color',metrics['validation_views'])
print('Mejora de PSNR en dB',round(metrics['fit_psnr_db']-metrics['initial_psnr_db'],4))
"""
    doc.cells=[
      contents.new_markdown_cell("# Casa Marea · Control de la reconstrucción\n\nPrueba sintética. Ejecutar desde la carpeta que contiene survey y fit, con Python 3.12 y NumPy 2.3.5. El cuaderno trabaja sin red, sin GPU y sin credenciales."),
      contents.new_code_cell(script),
      contents.new_markdown_cell("## Altura en cada vértice\n\nSe compara la malla recuperada del video con la función utilizada al generar la toma. Los errores están en milímetros. Este cálculo no se puede trasladar a un predio sin referencias topográficas."),
      contents.new_code_cell(heights),
      contents.new_markdown_cell("## Ajuste de color\n\nLa geometría utiliza todas las vistas. El conjunto reservado solo se excluye de la optimización RGB. Se evalúan muestras antes de comprimir el SOG."),
      contents.new_code_cell(rgb)]
    # Only execute the three fixed blocks above. Never load code from an input notebook.
    for i,cell in enumerate(doc.cells):
        cell.id=f"field-{i}"
    for n,(i,source) in enumerate(((1,script),(3,heights),(5,rgb)),1):
        result=subprocess.check_output([sys.executable,"-I","-c",script+"\n"+source if i!=1 else script],
                                      cwd=base,text=True,timeout=40)
        doc.cells[i].execution_count=n
        doc.cells[i].outputs=[contents.new_output(output_type="stream",name="stdout",text=result)]
    nbformat.validate(doc)
    target=base/"Control-terreno.ipynb"
    nbformat.write(doc,target)
    nbformat.validate(nbformat.read(target,as_version=4))
    return target


def inspect_case(base,check,viewer):
    import trimesh
    root=base/"survey"
    fit=base/"fit"
    meta=json.loads((root/"manifest.json").read_text())
    train=json.loads((fit/"manifest.json").read_text())
    if train["inputs"]["survey"]!=fingerprint(root/"manifest.json"):
        raise ValueError("No coincide el padre del ajuste")
    for folder,manifest in [(root,meta),(fit,train)]:
        for key,sha in manifest["sha256"].items():
            if not (folder/key).resolve().is_relative_to(folder.resolve()) or fingerprint(folder/key)!=sha:
                raise ValueError(key)
    quality=json.loads((root/"quality.json").read_text())
    rgb=json.loads((fit/"metrics.json").read_text())
    mobile=json.loads((check/"mobile.json").read_text())
    if not quality["synthetic"] or mobile["errors"] or not mobile["colorFit"] or not mobile["offline"]:
        raise ValueError("No se pudo validar el visor")
    grid=np.load(root/"surface.npy",allow_pickle=False)
    stats=surface_check(grid)
    raw=trimesh.load(root/"terreno.glb",force="mesh",process=False)
    expect=grid.reshape(-1,3)[:,[0,2,1]]*[1,1,-1]
    glb_error=float(np.max(abs(raw.vertices-expect)))
    xyz=subprocess.check_output(["gdal_translate","-q","-of","XYZ",str(root/"relieve.tif"),"/vsistdout/"],
                                text=True,timeout=20)
    recovered=np.fromstring(xyz,dtype=float,sep=" ").reshape(grid.shape)[::-1]
    recovered[:,:,:2]-=quality["grid"]["anchor_utm"]
    tif_error=float(np.max(abs(recovered-grid)))
    if (stats["nodes"]!=mobile["splats"] or stats["p95_mm"]>80 or max(tif_error,glb_error)>.001
            or not rgb["accepted"] or rgb["fit_psnr_db"]<=rgb["initial_psnr_db"]):
        raise ValueError("Falló el control sintético de malla, color o georreferencia")
    book=notebook(base)
    files=[root/"manifest.json",fit/"manifest.json",book,viewer,check/"mobile.json"]
    files+=list(sorted(check.glob("*.png")))
    return dict(quality=quality,height=stats,max_glb_delta_mm=glb_error*1000,max_tiff_delta_mm=tif_error*1000,
        fit=rgb,mobile=mobile,inputs=meta["inputs"],timing_s={"survey":meta["seconds"],"fit":train["seconds"]},
        versions=meta["versions"]|train["versions"]|{"nbformat":version("nbformat")},
        sha256={str(p.relative_to("out")):fingerprint(p) for p in files},
        survey_files=meta["sha256"],fit_files=train["sha256"])


if __name__=="__main__":
    runs=[inspect_case(Path("out")/project,Path("out")/qa,Path("out")/portable) for project,qa,portable in [
       ("costa-prueba","field-check","Terreno-3D.html"),("segunda-prueba","repeat-check","Repeticion.html")]]
    if runs[0]["inputs"]!=runs[1]["inputs"]:
        raise ValueError("Las ejecuciones no usan la misma entrada")
    write(Path("evidence/survey.json"),dict(synthetic=True,passed=True,runs=runs))
    for run in runs:
        print(run["height"],run["max_glb_delta_mm"],run["max_tiff_delta_mm"])
