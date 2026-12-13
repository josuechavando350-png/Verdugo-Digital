"""One decision per upstream. A source pin is never proof of execution."""
from collections import Counter
from chain.registry import CHAIN,EXTERNAL,IN_RUN,PLANNED,route,check
from pathlib import Path
import csv
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parent

# Reference numbers are the original positions. Every exercised entry has a
# code path and a separate readback or acceptance report, including tooling.
ROUTES={
 20:("web.mjs","MeshoptEncoder","Ordenar índices y vértices"),
 29:("film.py","oidnDenoise","Filtrar ruido en luz lineal"),
 31:("model.py","cadquery","Crear sólidos y ensamblajes"),
 36:("web.mjs","@gltf-transform","Optimizar la escena web"),
 37:("basis.mjs","BasisEncoder","Codificar texturas KTX2"),
 39:("web.mjs","validateBytes","Validar GLB"),
 40:("viewer/orbit.ts","THREE","Dibujar la maqueta"),
 51:("intake.py","ifcopenshell","Leer IFC con la biblioteca Python sin modificar"),
 56:("plans.py","ezdxf","Producir DXF acotado"),
 61:("model.py","cadquery","Motor geométrico OCCT mediante CadQuery"),
 65:("intake.py","shapely","Construir contornos"),
 101:("n3d","python3","Ejecutar el motor Python"),
 102:("n3d",'"node"',"Ejecutar las herramientas web"),
 103:("checks.py","numpy","Medir vértices"),
 104:("intake.py","scipy","Separar componentes del escaneo"),
 105:("spec.py","pydantic","Validar datos de escena"),
 106:("n3d","typer","Exponer comandos locales"),
 107:("README.md","uv sync --locked","Instalar el entorno fijado"),
 117:("checks.py","pypdfium2","Medir vectores de PDF"),
 123:("chain/plot.py","dwg2dxf","Convertir DWG como proceso externo"),
 135:("n3d",'"blender"',"Generar escena y render con CLI externo"),
 136:("coast.py","gltf","Importar glTF en Blender"),
 141:("n3d","pvlib","Calcular posición solar"),
 164:("travel.py","ffmpeg","Codificar MP4 como proceso externo"),
 170:("chain/journey.tsx","lenis","Controlar el recorrido con desplazamiento"),
 173:("viewer/building.ts","getGPUTier","Adaptar resolución"),
 179:("web.mjs","vite","Compilar el visor"),
 186:("plans.py","matplotlib","Dibujar la planta en PDF"),
 187:("plans.py","typst","Componer la lámina"),
 195:("mobile.mjs","playwright","Probar interacción móvil"),
 196:("chain/performance.mjs","lighthouse","Medir la carga inicial")}
FIELD={
 11:("ground.py","calcOpticalFlowPyrLK","Contrastar alturas entre fotogramas"),
 12:("survey.py","incremental_mapping","Estimar poses y correspondencias con PyCOLMAP"),
 14:("ground.py","open3d","Filtrar y exportar nube de puntos"),
 15:("fitting.py","_fully_fused_projection","Proyectar gaussianas con gsplat en CPU"),
 16:("ground.py","trimesh","Verificar malla y envolvente"),
 17:("ground.py","Manifold","Intersectar terreno y plataforma conceptual"),
 41:("fitting.py","torch.optim.Adam","Ajustar colores con PyTorch CPU"),
 49:("field/terrain.ts","MeshBVH","Seleccionar puntos sobre la malla"),
 77:("ground.py","splat-transform","Empaquetar gaussianas en SOG"),
 78:("chain/journey.tsx","SparkRenderer","Mostrar SOG junto a la maqueta"),
 79:("ground.py","gdal_translate","Generar modelo de elevación GeoTIFF"),
 80:("ground.py","gdaltransform","Proyectar el origen en UTM mediante GDAL y PROJ"),
 128:("survey.py","UnitRegistry","Convertir referencias métricas"),
 193:("field_report.py","nbformat.validate","Crear y validar el cuaderno de control local")}
STUDIO={
 43:('depth.py', 'DepthAnythingForDepthEstimation', 'Estimación en CPU con Transformers'),
 44:('depth.py', 'safetensors.torch', 'Carga local de los tensores verificados'),
 57:('design/drawing.ts', 'DxfParser', 'Propuesta desde DXF en el teléfono'),
 67:('design/geometry.ts', 'earcut(', 'Triangular tapas cóncavas en WebGL'),
 68:('design/drawing.ts', 'polylabel(', 'Situar la etiqueta dentro del contorno'),
 113:('depth.py', 'ModelCard.load', 'Leer la declaración de licencia de la ficha fijada'),
 156:('depth-lock.json', 'Depth-Anything-V2-Small-hf', 'Pesos Small, sin ejecutar el código del repositorio original'),
 178:('estate/app.tsx', 'preact/hooks', 'Panel local de inventario'),
 180:('design/worker.ts', 'precacheAndRoute', 'Recarga de la aplicación sin red'),
 188:('site_book.py', 'qrcode.make', 'Crear y releer QR de la ficha sin establecer conexión'),
 199:('estate/verify.mjs', 'pixelmatch(', 'Comparar capturas antes y después de recargar')}
WEIGHTS={
 1:"Solo FLUX.2 klein 4B, sin FLUX dev. El ensayo local no ejecutó generación con los pesos permitidos.",
 4:"Sin pesos autorizados de DINOv2",
 5:"Depth Anything 3 fuera de la lista",
 6:"Sin pesos autorizados para TripoSR",
 7:"Excluir RMBG y verificar pesos de TripoSG",
 8:"PartCrafter requiere sustituir RMBG y revisar pesos",
 9:"Verificar UniRig y sus dependencias",
 59:"OCR requiere datos de idioma no habilitados",
 72:"Pesos de LightGlue pendientes",
 144:"CC0 en el archivo revisado. Pesos no habilitados",
 146:"TRELLIS.2 requiere una exportación sin nvdiffrast, nvdiffrec ni RMBG",
 149:"BiRefNet pendiente de verificación separada",
 152:"Wan 2.2 pendiente de verificación separada",
 153:"Real-ESRGAN sin pesos habilitados",
 154:"RIFE sin pesos habilitados",
 155:"GeoCalib sin pesos habilitados",
 157:"LaMa sin pesos habilitados",
 200:"LPIPS requiere pesos cuya autorización falta",
}

PENDING={
 10:"Geometría diferenciable. Sin tarea de ajuste diferenciable asignada en esta escena.",
 34:"Cómputo físico acelerado. Sin un caso de cálculo acelerado validado junto al motor físico actual.",
 35:"Animación esquelética. La maqueta utiliza cámara y arquitectura estática. Falta un esqueleto de prueba.",
 45:"Servidor de inferencia. La inferencia se ejecuta dentro del proceso. No se levantó un servicio.",
 47:"Orquestación de tareas. La cadena usa procesos locales y carece de un servicio Temporal.",
 55:"Auditoría de especificaciones IDS. Se comprobaron las zonas IFC. Falta una especificación IDS de aceptación.",
 74:"Importación LiDAR. Falta una captura LiDAR propia para comprobar la conversión.",
 75:"Visor alternativo de nubes. Esta entrega visualiza la nube con Spark. Falta validar la ruta de Potree.",
 84:"Lenguaje de sombreado. Los acabados de la escena utilizan MaterialX y materiales de Blender.",
 85:"Render de referencia. Falta una escena común con un criterio de comparación para este motor.",
 86:"Render en tiempo real alternativo. El visor distribuido emplea Three.js. No se integró este motor alterno.",
 87:"Atlas UV alternativo. El modelo editable ya usa xatlas. Falta una comparación de UV y distorsión.",
 90:"Interfaz de realidad extendida. Falta una sesión de prueba con un dispositivo compatible.",
 93:"Sistemas mecánicos. Las pruebas de esta escena se limitan a mobiliario y una probeta. Falta un mecanismo definido.",
 134:"Retopología. La compilación de la revisión fijada requiere el entorno de desarrollo de Qt y TBB. Falta validar el ejecutable.",
 137:"Vegetación procedural. La revisión fijada pide Python 3.11 y bpy 4.2.0. El agente usa Python 3.12 y Blender 4.3.2. Requiere un entorno independiente y revisión de dependencias.",
}

def inventory(root=ROOT, extended=True, *, finish=True):
    def rows(name):
        with (root/name).open(encoding="utf-8") as file:
            return list(csv.DictReader(file))
    catalog=rows("sources.csv")
    refs=rows("reference-lock.csv")
    pins={int(d["id"]):d for d in refs}
    categories=(ROUTES,FIELD,STUDIO,WEIGHTS,PENDING,CHAIN)
    if (set(PLANNED)!=set(PENDING|WEIGHTS) or set(EXTERNAL)|set(IN_RUN)!=set(ROUTES|FIELD|STUDIO|CHAIN)
            or set(EXTERNAL)&set(IN_RUN)):
        raise ValueError("Ruta incoherente")
    if (len(refs)!=len(pins) or sum(map(len,categories))!=len(pins)
            or set().union(*categories)!=set(pins)):
        raise ValueError("Decisiones incompletas o superpuestas")
    chain_result=json.loads((root/'evidence/chain.json').read_bytes())
    check(chain_result)
    if set(chain_result['ids'])!=set(IN_RUN):
        raise ValueError("La evidencia del catálogo requiere una ejecución completa")
    expected=set(IN_RUN)|set(PLANNED)
    names=set()
    seen=set()
    ledger=[]
    results={}
    from forge.registry import OPS as COMPONENTS
    for item in catalog:
        n=ident=int(item['entry'])
        name=item['repository'].lower()
        scope='component' if ident in COMPONENTS else 'chain'
        if (name in names or ident in seen or ident not in expected or int(item['canonical_id'])!=ident
                or int(item['position'])!=(ident-1)%100+1 or item['scope']!=scope
                or item['github']!='https://github.com/'+item['repository']):
            raise ValueError("Cambio de identidad o alcance")
        names.add(name)
        seen.add(ident)
        ref=pins[ident]
        if (ref["repository"].lower()!=item["repository"].lower()
                or not re.fullmatch("[0-9a-f]{40}",ref["revision"])
                or not re.fullmatch("[0-9a-f]{64}",ref["license_sha256"])
                or item["old_reference_sha"] not in ("",ref["revision"])
                or ".." in ref["license_path"] or not ref["license_path"]):
            raise ValueError("Referencia ajena o incompleta")
        src,proof="",""
        if ident in ROUTES or ident in FIELD or ident in STUDIO or ident in CHAIN:
            src,token,use=(ROUTES|FIELD|STUDIO|CHAIN)[ident]
            proof=("evidence/chain.json" if ident in CHAIN else
                   "evidence/studio.json" if ident in STUDIO else
                   "evidence/survey.json" if ident in FIELD else
                   "evidence/plan-in.json" if ident in (51,65,104,123) else
                   "evidence/local.json" if ident in (164,170) else "evidence.json")
            if token not in (root/src).read_text():
                raise ValueError(f"Falta la operación de {ident}")
            if proof not in results:
                results[proof]=json.loads((root/proof).read_text())
            result=results[proof]
            if not result or (ident in FIELD and not result.get("passed")):
                raise ValueError("Sin evidencia de prueba local")
            if ident in CHAIN:
                check(result)
            if ident in STUDIO:
                tests=result["panel"]
                editor=result["editor"]
                if (not editor["manual_review"] or editor["glbErrors"] or editor["errors"]
                    or not all(tests[k] for k in ("offline","priceEdit","statusEdit","backupRestored","reloadRetained"))
                    or tests["requests"] or tests["errors"] or tests["changedPixels"]>327
                    or result["book"]["codes"]!=tests["units"] or not result["cache"]["offlineReload"]
                    or result["book"]["depth"]["rays"]<200 or result["book"]["depth"]["tensors"]!=287):
                    raise ValueError("Control local insuficiente")
            if ident in FIELD:
                if len(result.get("runs",[]))!=2 or not all(
                    r["quality"]["registered"]>=30 and r["mobile"]["offline"] and not r["mobile"]["errors"]
                    and r["height"]["nodes"]==r["mobile"]["splats"] and r["fit"]["accepted"]
                    for r in result["runs"]):
                    raise ValueError("Faltan controles de campo")
            state="prueba local"
        elif ident in WEIGHTS:
            state,use="revisión de pesos",WEIGHTS[ident]
        else:
            state="reserva" if ident in COMPONENTS else "pendiente"
            use=PENDING[ident]
        url=item["github"]+"/blob/"+ref["revision"]+"/"+ref["license_path"]
        coverage,stage=route(ident)
        ledger.append(dict(coverage=coverage,stage=stage,entry=n,repository=item["repository"],canonical=ident,
            state=state,use=use,reference_license=url,
            header_family=ref["header_family"],sha256=ref["license_sha256"],code=src,evidence=proof))
    count=Counter(d["state"] for d in ledger)
    if seen!=expected or len(names)!=161 or seen!=set(pins):
        raise ValueError("Los lotes han cambiado")
    result=dict(entries=len(catalog),unique=len(names),chain=len(IN_RUN),separate=len(EXTERNAL),unverified=len(PLANNED),counts=dict(count),rows=ledger)
    if extended:
        from plus.report import augment
        result=augment(result, chain_result, json.loads((root/'evidence/plus.json').read_bytes()), root)
        if finish:
            from forge.report import augment as workshop
            return workshop(result, json.loads((root/'evidence/finish.json').read_bytes()), root=root)
    return result


def verify_snapshot(folder,root=ROOT):
    """Verify source licenses from a separately retrieved, flat local snapshot."""
    for row in inventory(root)["rows"]:
        if row["entry"]==row["canonical"]:
            file=folder/(row["repository"].replace("/","_")+".LICENSE")
            if hashlib.sha256(file.read_bytes()).hexdigest()!=row["sha256"]:
                raise ValueError("Cambió la licencia de "+row["repository"])
