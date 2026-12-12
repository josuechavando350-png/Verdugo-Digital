"""One decision per upstream. A source pin is never proof of execution."""
from collections import Counter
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
 123:("intake.py","dwg2dxf","Convertir DWG como proceso externo"),
 135:("n3d",'"blender"',"Generar escena y render con CLI externo"),
 136:("coast.py","gltf","Importar glTF en Blender"),
 141:("n3d","pvlib","Calcular posición solar"),
 164:("travel.py","ffmpeg","Codificar MP4 como proceso externo"),
 170:("viewer/main.ts","lenis","Controlar el recorrido con desplazamiento"),
 173:("viewer/building.ts","getGPUTier","Adaptar resolución"),
 179:("web.mjs","vite","Compilar el visor"),
 186:("plans.py","matplotlib","Dibujar la planta en PDF"),
 187:("plans.py","typst","Componer la lámina"),
 195:("mobile.mjs","playwright","Probar interacción móvil"),
 196:("mobile.mjs","lighthouse","Medir la carga inicial")}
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
 78:("field/terrain.ts","SparkRenderer","Mostrar SOG junto a la maqueta"),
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
REJECT={
 2:"Qwen-Image excluido por el encargo",
 71:"Licencia VGGT fuera de la lista permitida",
 81:"Licencia Tomorrow 1.0 fuera de la lista permitida",
 82:"Licencia Tomorrow 1.0 fuera de la lista permitida",
 98:"Condiciones específicas de EnergyPlus pendientes de autorización",
 183:"Se excluyó el binario con etcdec. Se usa Basis Universal"}
WEIGHTS={
 1:"Solo FLUX.2 klein 4B, sin FLUX dev",
 3:"Solo SAM 2.1",4:"Sin pesos autorizados de DINOv2",5:"Depth Anything 3 fuera de la lista",
 6:"Sin pesos autorizados para TripoSR",7:"Excluir RMBG y verificar pesos de TripoSG",
 8:"PartCrafter requiere sustituir RMBG y revisar pesos",9:"Verificar UniRig y sus dependencias",
 59:"OCR requiere datos de idioma no habilitados",72:"Pesos de LightGlue pendientes",
 144:"CC0 en el archivo revisado. Pesos no habilitados",146:"TRELLIS.2 requiere una exportación sin nvdiffrast, nvdiffrec ni RMBG",
 149:"BiRefNet pendiente de verificación separada",152:"Wan 2.2 pendiente de verificación separada",
 153:"Real-ESRGAN sin pesos habilitados",154:"RIFE sin pesos habilitados",
 155:"GeoCalib sin pesos habilitados",
 157:"LaMa sin pesos habilitados",200:"LPIPS requiere pesos cuya autorización falta"}
PENDING={
 10:"Geometría diferenciable",13:"Ajuste numérico, sin contar su uso transitivo",
 18:"Volúmenes dispersos",19:"Procesamiento científico de imagen",21:"UV para objetos generados",
 22:"Tangentes de malla",23:"Intercambio de materiales",24:"Imágenes de alto rango dinámico",
 25:"Gestión del color",26:"Render físico alternativo",27:"Cálculo para Mitsuba",28:"Intersecciones de rayos",
 30:"Intercambio EXR, sin adaptador directo",32:"Dinámica articulada",33:"Física en tiempo real",
 34:"Cómputo físico acelerado",35:"Animación esquelética",38:"Compresión alternativa a meshoptimizer",
 42:"Canalización de difusión",
 45:"Servidor de inferencia",46:"API local alternativa",47:"Orquestación de tareas",48:"Búsqueda de vectores",
 50:"Trazado de rayos web",52:"Lector IFC alternativo en navegador",53:"Componentes BIM",
 54:"Fragmentación BIM",55:"Auditoría de especificaciones IDS",
 58:"Lector PDF alternativo en navegador",60:"Manipulación PDF alternativa",62:"CAD alternativo a CadQuery",
 63:"CAD en navegador",64:"Optimización de distribuciones",66:"Recorte de polígonos",
 69:"Geometría computacional",
 70:"Procesamiento de mallas",73:"Visión diferenciable",74:"Importación LiDAR",
 75:"Visor alternativo de nubes",76:"Editor de gaussianas",83:"Especificación de materiales PBR",
 84:"Lenguaje de sombreado",85:"Render de referencia",86:"Render en tiempo real alternativo",
 87:"Atlas UV alternativo",88:"Visor territorial",89:"Mosaicos 3D",90:"Interfaz de realidad extendida",
 91:"Validación de mosaicos 3D",92:"Simulación de cuerpos rígidos",93:"Sistemas mecánicos",
 94:"Contacto físico",95:"Análisis de estructuras",96:"Elementos finitos",97:"Modelado energético",
 99:"Visualización científica",100:"Visualización científica web",108:"Pruebas alternativas a unittest",
 114:"Distribución de cargas de IA",115:"Cuantización",
 116:"Inferencia ONNX",118:"Lectura de tablas PDF",121:"Vectorización de mapas de bits",
 122:"Interpretación de perfiles SVG",127:"Enlace Python de Earcut",134:"Retopología",
 137:"Vegetación procedural",138:"SIG como complemento dentro de Blender",
 143:"Análisis de color",145:"Síntesis de texturas",160:"Texturizado multivista externo",
 167:"Posprocesado de imagen web",171:"Tipografía 3D",172:"Panel de parámetros",
 174:"Audio espacial",175:"Inspección de planos de gran formato",176:"Cartografía web",
 177:"Archivo de mapas",
 184:"Optimización SVG",185:"Procesamiento de tipografías",
 189:"Herramientas MCP pendientes de la fase de operación",190:"Enrutamiento de herramientas remotas",
 191:"Entorno de Workers sin publicar",192:"Ejecución de GPU en Kaggle sin activar",
 194:"Transporte de entregas sin activar",
 198:"Visor Khronos de contraste",}

def inventory(root=ROOT):
    def rows(name):
        with (root/name).open(encoding="utf-8") as file:
            return list(csv.DictReader(file))
    catalog=rows("sources.csv")
    refs=rows("reference-lock.csv")
    pins={int(d["id"]):d for d in refs}
    categories=(ROUTES,FIELD,STUDIO,REJECT,WEIGHTS,PENDING)
    if (len(refs)!=len(pins) or sum(map(len,categories))!=len(pins)
            or set().union(*categories)!=set(pins)):
        raise ValueError("Decisiones incompletas o superpuestas")
    first={}
    ledger=[]
    results={}
    for n,item in enumerate(catalog,1):
        ident=first.setdefault(item["repository"].lower(),n)
        if int(item["entry"])!=n or int(item["canonical_id"])!=ident:
            raise ValueError("Cambio de identidad")
        ref=pins[ident]
        if (ref["repository"].lower()!=item["repository"].lower()
                or not re.fullmatch("[0-9a-f]{40}",ref["revision"])
                or not re.fullmatch("[0-9a-f]{64}",ref["license_sha256"])
                or item["old_reference_sha"] not in ("",ref["revision"])
                or ".." in ref["license_path"] or not ref["license_path"]):
            raise ValueError("Referencia ajena o incompleta")
        src,proof="",""
        if ident in ROUTES or ident in FIELD or ident in STUDIO:
            src,token,use=(ROUTES|FIELD|STUDIO)[ident]
            proof=("evidence/studio.json" if ident in STUDIO else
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
        elif ident in REJECT:
            state,use="excluido",REJECT[ident]
        elif ident in WEIGHTS:
            state,use="revisión de pesos",WEIGHTS[ident]
        else:
            state="reserva" if item["scope"]=="reserve" else "pendiente"
            use=PENDING[ident]
        url=item["github"]+"/blob/"+ref["revision"]+"/"+ref["license_path"]
        ledger.append(dict(entry=n,repository=item["repository"],canonical=ident,
            state=state if ident==n else "repetido",use=use,reference_license=url,
            header_family=ref["header_family"],sha256=ref["license_sha256"],code=src,evidence=proof))
    count=Counter(d["state"] for d in ledger)
    if len(catalog)!=200 or len(first)!=167 or count["repetido"]!=33:
        raise ValueError("Los lotes han cambiado")
    return dict(entries=len(catalog),unique=len(first),counts=dict(count),rows=ledger)


def verify_snapshot(folder,root=ROOT):
    """Verify source licenses from a separately retrieved, flat local snapshot."""
    for row in inventory(root)["rows"]:
        if row["entry"]==row["canonical"]:
            file=folder/(row["repository"].replace("/","_")+".LICENSE")
            if hashlib.sha256(file.read_bytes()).hexdigest()!=row["sha256"]:
                raise ValueError("Cambió la licencia de "+row["repository"])
