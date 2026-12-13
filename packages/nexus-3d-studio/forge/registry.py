"""Canonical sources exercised as specific operations, not whole products."""
from chain.registry import used, PLANNED
from plus.registry import extra, OPS as BASE

OPS = {
    1: ('extract','object.py','default_prep','Preparar el RGB para análisis. Sin síntesis de imágenes con FLUX.'),
    4: ('palette','object.py','KnnModule','Votar por vecinos entre colores LAB. Sin el codificador DINOv2.'),
    5: ('stereo','media.py','geometry3.unproject','Llevar píxeles a coordenadas 3D con profundidad relativa. Sin inferencia DA3.'),
    6: ('animate','media.py','get_spherical_cameras','Generar rayos de cámaras orbitales. Sin red TripoSR.'),
    7: ('volume','object.py','find_mesh_grid_coordinates_fast_gpu','Extraer la frontera de ocupación. Sin inferencia TripoSG.'),
    8: ('volume','object.py','smooth_gaussian_gpu','Filtrar el volumen en CPU. Sin segmentación semántica por partes.'),
    9: ('mesh','object.py','sample_surface','Muestrear 4096 puntos de la malla exportada. Sin esqueleto automático.'),
    45: ('palette','tools.cpp','classify(scores)','Ordenar tres puntuaciones con la rutina numérica de Triton. Sin servidor.'),
    47: ('order','queue.go','NewPriorityQueue','Ordenar tareas locales con la cola de Temporal. Sin servicio distribuido.'),
    59: ('layout','media.py','TessBaseAPIAnalyseLayout','Marcar regiones de la planta PDF para revisión visual. Sin transcribir cotas.'),
    72: ('stereo','media.py','sift_to_rootsift','Extraer RootSIFT para registrar dos versiones del render. Sin red LightGlue.'),
    84: ('render','still.py','metal.script','Compilar y renderizar el cierre de reflexión OSL en los anillos de la muestra.'),
    85: ('render','object.py','spectrum =','Usar radiancia espectral de cuerpo negro y curvas CIE para la luz principal.'),
    86: ('mobile','object.py',"'matc'",'Compilar un material Filament móvil OpenGL. Falta probarlo en hardware.'),
    87: ('mesh','tools.cpp','UVAtlasCreate','Desplegar el sólido y comprobar las coordenadas UV antes de exportar.'),
    90: ('stereo','tools.cpp','XrMatrix4x4f_CreateProjectionFov','Calcular dos proyecciones para un par de vistas. Sin prueba en visor XR.'),
    144: ('mesh','object.py','144-chain.json','Interpretar parámetros de desenfoque, formato normal y sufijos del grafo. Texturas procedurales.'),
    146: ('volume','object.py','ovoxel.write_npz','Guardar y releer la piel de vóxeles con sus colores. Sin inferencia TRELLIS.2.'),
    152: ('animate','media.py','best_output_size','Dimensionar el video en múltiplos de 16. Sin generación neuronal Wan.'),
    153: ('extract','object.py','lib.worker','Dividir la imagen para tomar muestras por parche. Sin superresolución.'),
    154: ('animate','media.py','from flow import warp','Deformar vistas intermedias con flujo óptico de OpenCV. Sin pesos RIFE.'),
    155: ('stereo','media.py','Pinhole.from_dict','Comprobar la reproyección con la cámara ideal. Sin calibración neuronal.'),
    157: ('extract','object.py','_pyrdown_mask','Reducir y erosionar la máscara antes de obtener el color. Sin relleno generativo.'),
    200: ('animate','media.py','lib.psnr','Medir PSNR y L2 tras decodificar el video. Sin distancia LPIPS.'),
}

# The output of each operation is part of the next stage's hashed input set.
GRAPH = {
    'order': (['plus'],['orden.json']),
    'render': (['order','plus'],['foto.png','light.json','cover.jpg']),
    'segment': (['render'],['matte.json','recorte.png']),
    'extract': (['segment','render'],['silueta.png','muestras.json','muestra.png']),
    'palette': (['extract'],['acabados.json']),
    'volume': (['extract','palette','render'],['perfil.json','piel.npz']),
    'mesh': (['volume'],['pieza.glb','malla.json','barro_diffuse.png','barro_height.png','barro_roughness.png','barro_normal_dx.png']),
    'mobile': (['mesh','volume'],['ceramica.mat','ceramica.filamat']),
    'animate': (['mesh','volume'],['giro.mp4','video.json']),
    'layout': (['order','estate'],['zonas.json','revision.png']),
    'stereo': (['order','estate'],['camaras.json','estereo.jpg']),
    'viewer': (['plus','estate','mobile','render','volume','palette','mesh','animate','layout','stereo'],['Verdugo-3D.html']),
    'test': (['viewer','mesh','render','estate'],['control.json','movil.png','escritorio.png','inicio.png','entrega.png','proyecto.zip']),
    'audit': (['viewer','test'],['performance.json']),
}


def check(row):
    base = used(row['mode']) | extra(row['mode'])
    if (set(OPS) != set(PLANNED)-set(BASE) or row['original']!=sorted(base)
            or row['components']!=sorted(OPS) or row['ids']!=sorted(base | set(OPS))
            or set(row['artifacts'])!=set(GRAPH) or row['network']!='AF_UNIX only'
            or row['field_validated'] or row['published'] or row['new_weights']):
        raise ValueError('Inventario o alcance incorrecto')
    ctrl,mesh,video = (row[k] for k in ('control','mesh','video'))
    if (row['bytes']<=0 or not all(ctrl[k] for k in ['offline','restored','photo','portable'])
            or ctrl['errors'] or ctrl['network'] or ctrl['placed']!=row['plants'] or ctrl['units']!=row['units']
            or len(ctrl['downloads'])!=17 or len(set(ctrl['downloads']))!=16
            or ctrl['downloads'].count('Proyecto-3D.zip')!=2 or not ctrl['onePage']
            or not 0<ctrl['single']<=ctrl['placed'] or ctrl['zipEntries']!=11
            or not 0<row['performance']<=100 or not row['lcp_ms'] or not 0<row['accessibility']<=100 or ctrl['glb_m']!=.67 or ctrl['stl_mm']!=670 or ctrl['dxf_mm']!=670
            or mesh['probes']!=4096 or mesh['charts']<1 or mesh['faces']<100 or not 0<=mesh['error_m']<1e-5
            or abs(mesh['height_m']-.51)>1e-5 or mesh['volume_m3']<=0 or not row['regions']
            or row['voxels']<100 or row['tiles']!=16 or row['matches']<12 or not 0<=row['projection_px']<=.002
            or row['tensors']!=754 or video['frames']!=2*video['views'] or video['views']!=18
            or not video['min_psnr']>=30 or not 0<=video['max_l2']<.001):
        raise ValueError('Prueba de extremo a extremo incompleta')
    for s in [*row['artifacts'].values(),row['previous_viewer'],row['lock'],row['viewer'],row['archive']]:
        if len(s)!=64 or any(k not in '0123456789abcdef' for k in s):
            raise ValueError('Huella incorrecta')
