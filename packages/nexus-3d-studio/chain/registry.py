"""One operation per new canonical ID. The evidence must cover these stage boundaries."""
GROUPS={
 'geometry':{
 21:('native/atlas.cpp','xatlas::Generate','Desplegar UV de los sólidos'),
 22:('native/atlas.cpp','genTangSpaceDefault','Calcular tangentes y signo por esquina'),
 62:('geometry.py','build123d.import_step','Comparar volúmenes STEP con prismas'),
 66:('native/plot.cpp','Difference(','Recortar suelo libre con enteros en milímetros'),
 99:('geometry.py','compute_cell_sizes','Medir caras triangulares y escribir VTP'),
 127:('geometry.py','triangulate_float64','Triangular suelo libre con huecos')},
 'zones':{97:('zones.py','ThermalZone','Exportar y releer envolvente OSM sin simulación energética')},
 'layout':{
 13:('layout.py','ce.solve','Ajustar módulo representativo por mínimos cuadrados con PyCeres'),
 32:('layout.py','mj_step','Simular caída y contacto de asientos en plano ideal'),
 48:('layout.py','IndexFlatL2','Buscar plantas por tres dimensiones'),
 64:('layout.py','cp_model.CpSolver','Maximizar asientos sobre cuadrícula'),
 94:('layout.py','point_edge_distance','Medir separación a bordes de terraza'),
 95:('layout.py','analyze_linear','Comprobar probeta teórica de la maqueta a escala')},
 'light':{
 23:('light.py','addMaterialNode','Escribir biblioteca de materiales'),
 24:('light.py','computePixelStats','Verificar máximos de la imagen lineal'),
 25:('light.py','getProcessor','Convertir muestras lineales a sRGB'),
 26:('light.py','scene.ray_test','Estimar visibilidad angular desde las terrazas'),
 27:('light.py','dr.count','Reducir lotes de rayos CPU'),
 28:('light.py','RayMeshIntersector','Repetir prueba de rayos mediante Embreex'),
 30:('light.py','OpenEXR.File','Leer canales originales de Blender'),
 83:('light.py','ND_open_pbr_surface_surfaceshader','Instanciar la definición OpenPBR de referencia'),
 143:('light.py','XYZ_to_Lab','Medir claridad perceptual de muestras')},
 'semantic':{
 42:('cache.py','VaeImageProcessor','Preparar y releer tensores de imagen y selección para edición por difusión, sin pesos generativos'),
 115:('cache.py','bnb.quantize_blockwise','Comprimir mapas de SAM a ocho bits y decodificar otra predicción en CPU'),
 3:('semantic.py','Sam2Model','Pesos SAM 2.1 Tiny con la implementación de Transformers para imagen'),
 19:('semantic.py','regionprops','Medir componentes de cada máscara'),
 73:('semantic.py','kornia.enhance.normalize','Normalizar entrada de segmentación'),
 114:('semantic.py','prepare_model','Preparar modelo en CPU'),
 116:('semantic.py','ort.InferenceSession','Decodificar logits de SAM con grafo sin pesos'),
 121:('semantic.py','vtracer.convert_file','Vectorizar siluetas'),
 122:('semantic.py','SVG.parse','Reabrir trazados y medir su envolvente')},
 'terrain':{
 96:('terrain.py','UniformRefinement','Refinar malla de suelo y verificar el área integrada'),
 177:('terrain.py','write_tile','Pirámide local de etiquetas por píxel sin georreferencia')},
 'exchange':{
 33:('exchange.mjs','castRay','Comprobar selección sobre cada asiento'),
 38:('exchange.mjs','draco3d.createEncoderModule','Comprimir y reabrir relieve'),
 50:('optics.mjs','PhysicalCamera','Preparar foco y apertura para trazado. Sin render GPU'),
 52:('exchange.mjs','GetLineIDsWithType','Contrastar nombres y representaciones de espacios IFC'),
 58:('exchange.mjs','getTextContent','Leer texto de cada PDF separado'),
 60:('exchange.mjs','copyPages','Separar fichas individuales del libro'),
 88:('exchange.mjs','BoundingSphere','Verificar envolvente de vértices cartesianos'),
 89:('exchange.mjs','createTilesetFromContents','Enlazar dos modelos en 3D Tiles local'),
 91:('exchange.mjs','validateTilesetFile','Validar mosaico de la maqueta'),
 92:('exchange.mjs','GetVolume','Medir cajas de mobiliario con el puerto WASM de Jolt'),
 100:('exchange.mjs','parseAsArrayBuffer','Controlar triángulos del STL'),
 184:('exchange.mjs','optimize(','Reducir contornos SVG para la aplicación')},
 'bim':{
 53:('bim.cjs','obc.IfcLoader','Verificar cotas de niveles de IFC sin servicio externo'),
 54:('bim.cjs','fragments.IfcImporter','Convertir a fragmentos y cotejar identificadores'),
 63:('bim.cjs','rd.drawRectangle','Crear y releer plantilla 1 a 100 en STEP con WASM')},
 'catalog':{
 46:('catalog.py','@app.get','Consultar el catálogo por ASGI dentro del proceso'),
 118:('catalog.py','pdfplumber.open','Contrastar superficies y folios del libro'),
 185:('catalog.py','FontBuilder','Crear fuente numérica local y verificar el repertorio de las fichas'),
 192:('catalog.py','ApiKernelMetadata','Serializar metadatos de revisión desde Kaggle SDK sin autenticación ni envío')},
 'routes':{
 189:('connect.mjs','StdioClientTransport','Pedir al MCP local una alternativa conceptual acotada'),
 190:('router.mjs','app.get','Enrutar consultas por identificador sin red'),
 191:('connect.mjs','--dry-run','Compilar Worker en seco y probarlo en memoria')},
 'offline':{
 167:('browser.tsx','EffectComposer','Ajustar imagen WebGL'),
 171:('browser.tsx','configureTextBuilder','Rotular volúmenes 3D sin fuentes remotas'),
 172:('browser.tsx','new GUI','Ajustar contraste y brillo'),
 174:('browser.tsx','audio.stereo','Posicionar aviso de sonido opcional por unidad'),
 175:('browser.tsx','OpenSeadragon(','Acercar el render con superposición vectorial'),
 176:('browser.tsx','new maplibregl.Map','Navegar el plano métrico con origen local')},
 'web':{145:('pack.mjs','texture-synthesis','Sintetizar textura continua de arena para el recorrido')},
 'miniature':{
 18:('miniature.py','voxel_remesh','Consolidar la maqueta a escala mediante OpenVDB en Blender'),
 70:('native/shell.cpp','is_manifold','Detectar bordes abiertos y vértices sin continuidad'),
 138:('miniature.py','GeoScene','Trasladar el perímetro a coordenadas proyectadas dentro de Blender')},
 'inspect':{
 69:('native/patches.cpp','Geom::triangle_normal','Medir pendientes ponderadas por área en la superficie local'),
 76:('inspect.mjs','histogramStats','Obtener la distribución de alturas del PLY con el módulo de SuperSplat'),
 160:('native/patches.cpp','RectangularBin','Empaquetar las texturas de la ortofoto por módulo'),
 198:('inspect.mjs','findEntryByFocus','Contrastar materiales y rutas de nodos del GLB con la lógica de Khronos')},
 'contract':{108:('contracts.py','pytest.approx','Verificar contratos sobre el proyecto recién procesado')},
 'delivery':{194:('delivery.py','copyto','Copiar entrega local y confirmar el hash')}}
CHAIN={k:('chain/'+f,t,u) for group in GROUPS.values() for k,(f,t,u) in group.items()}

# Existing operations also exercised by the full estate --chain invocation.
# A plan-only invocation must exclude all capture-specific operations.
REUSED={
 'estate':{11,29,31,41,43,44,56,61,65,101,102,103,104,105,106,107,113,117,135,136,141,156,180,186,188},
 'plot':{123},'survey':{12,77,79,80},'fit':{15},'performance':{196},
 'zones':{51},'terrain':{14,16,17,128},'exchange':{20,36,37,39,49,57,68,164},
 'catalog':{187,193},'web':{40,67,178,179},'offline':{78,170,173,195,199}}
IN_RUN={k:stage for mapping in (GROUPS,REUSED) for stage,ids in mapping.items() for k in ids}
OTHER={}
FIELD_ONLY={12,15,69,76,77,78,79,80,138,160}

def used(mode):
    if mode not in ('demo','capture','plan'):
        raise ValueError('Modalidad desconocida')
    return set(IN_RUN)-(FIELD_ONLY if mode=='plan' else set())
# These are data boundaries for future work, never an executable fallback.
FUTURE={
 'object':('texto o vistas propias','malla con atributos',{1,4,6,7,8,10,144,146,149}),
 'scene':('malla y materiales','escena o sombreado de referencia',{84,85,86,87,134,137}),
 'animation':('escena o personaje propio','rig o secuencia',{9,35,90,152,154}),
 'capture':('grabación calibrada o nube','poses, profundidad o terreno',{5,72,74,75,155}),
 'simulation':('zona o geometría de estudio','simulación de referencia',{34,93}),
 'inference':('modelo autorizado y solicitud','resultado de inferencia',{45,47}),
 'inspection':('plano, especificación o imagen','lectura o métrica',{55,59,200}),
 'retouch':('render con máscara','imagen revisable',{153,157})}
PLANNED={n:(stage,source,target) for stage,(source,target,ids) in FUTURE.items() for n in ids}
EXTERNAL={k:stage for stage,ids in OTHER.items() for k in ids}

def route(key):
    if key in IN_RUN:
        return 'cadena',IN_RUN[key]
    if key in EXTERNAL:
        return 'prueba separada',EXTERNAL[key]
    if key in PLANNED:
        stage,src,dst=PLANNED[key]
        return 'sin ejecutar',f'{stage} · {src} → {dst}'
    return 'excluido',''

def check(result):
    expected=used(result.get('mode'))
    field=result.get('field')
    if result['mode']=='plan':
        if field is not None or result['verified_downloads']!=7:
            raise ValueError('Datos de captura ajenos a la planta')
    elif (not field or field['synthetic']!=(result['mode']=='demo') or field['registered']<30
          or field['max_error_m']>.15 or field['gap_m']>2.5 or field['gain_db']<=0
          or not field['samples'] or field['samples']!=field['displayed'] or result['verified_downloads']!=9):
        raise ValueError('Falta la validación de superficie')
    if (set(result['ids'])!=expected or len(result['ids'])!=len(expected)
            or not result['shared'] or result['camera_stops']!=result['units']
            or result['shell_errors'] or not result['shell_triangles'] or not result['cad_contours']
            or not 0<result['performance']<=100 or result['lcp_ms']<=0
            or result['network']!='AF_UNIX only' or result['published'] or result['field_validated'] or result['errors']
            or {IN_RUN[k] for k in expected}-set(result['artifacts'])
            or any(len(x)!=64 or set(x)-set('0123456789abcdef') for x in result['artifacts'].values())
            or not result['offline'] or result['units']!=result['pdfs'] or not result['units']
            or result['zones']!=result['bim_rooms'] or result['contracts_passed']!=9
            or not 0<result['features']['cache']<result['features']['original']
            or result['conditioning']['generated'] or not 0<result['mean_iou']<=1 or result['transfer']!=result['artifacts']['web']):
        raise ValueError('Evidencia insuficiente de la cadena')
