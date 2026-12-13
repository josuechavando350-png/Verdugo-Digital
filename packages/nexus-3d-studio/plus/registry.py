"""Additional operations, never assigned to historical base receipts."""
from chain.registry import used

# stage, file, symbol, exercised scope
OPS = {
    10: ('motion', 'vision.py', 'axis_angle_to_matrix', 'Ajustar orientación y distancia de cámara con gradientes de PyTorch3D'),
    34: ('sun', 'solar.cpp', 'wp::intersect_ray_tri_moller', 'Simular sombras de la arquitectura con la intersección de Warp en CPU'),
    35: ('motion', 'track.cpp', 'SLerp(', 'Interpolar una pista de cámara con las funciones de rotación de ozz-animation'),
    55: ('ids', 'engineering.py', 'ids-tool.dll', 'Auditar la especificación IDS y contrastar los nombres de espacios con IFC4'),
    93: ('shutters', 'engineering.py', 'ChLinkMotorRotationAngle', 'Simular una celosía motorizada y calcular límites por grupo de lamas'),
    74: ('las', 'lidar.cpp', 'pdal::LeExtractor', 'Releer registros RGB de LAS 1.2 con el lector binario de PDAL'),
    75: ('las', 'export.mjs', 'LASExporter.toLAS', 'Exportar la nube reconstruida con el módulo LAS de Potree'),
    134: ('quads', 'terrain.py', 'autoremesher', 'Crear una superficie OBJ editable con AutoRemesher y medir su desviación'),
    137: ('garden', 'garden.py', 'random_pinnae_level2_curvature', 'Generar hojas y separarlas con dos funciones de Infinigen para helechos'),
    149: ('matte', 'vision.py', 'BiRefNet(', 'Separar el conjunto del fondo con los pesos completos de BiRefNet en CPU'),
}
FIELD = {74, 75, 134}
FILES = {'ids':'espacios.ids','shutters':'motion.json','motion':'track.json', 'sun':'sun.json', 'garden':'jardin.glb', 'matte':'recorte.png',
         'las':'nube.las', 'quads':'terreno.obj', 'viewer':'studio.html', 'interaction':'mobile.json',
         'audit':'performance.json'}


def extra(mode):
    return set(OPS) - (FIELD if mode == 'plan' else set())


def check(row):
    mode = row['mode']
    additions = extra(mode)
    expected = {OPS[n][0] for n in additions} | {'viewer', 'interaction', 'audit'}
    if (row['added'] != sorted(additions) or row['ids'] != sorted(used(mode) | additions)
            or set(row['artifacts']) != expected or row['viewer'] != row['artifacts']['viewer']
            or row['field_validated'] or row['published'] or row['network'] != 'AF_UNIX only'
            or not row['offline'] or row['errors'] or row['requests'] or not row['shared']
            or not 0 < row['performance'] <= 100 or not row['lcp_ms']
            or row['downloads'] != (11 if mode == 'plan' else 14)
            or not row['units'] or row['frames'] != 1 + 24*(row['units']-1)
            or not 0 <= row['max_ndc'] < .87 or row['loss'] > row['initial_loss']+1e-6
            or row['tensors'] != 754 or not .002 < row['matte_fraction'] < .998
            or not row['plants'] or row['north_verified'] or row['rays'] != row['terraces']*9*52*3
            or row['names_matched'] != row['terraces'] or row['banks'] != row['terraces']
            or not 0 <= row['limited'] <= row['banks'] or row['angles'] != 121
            or row['terraces'] < row['units'] or not row['base_outputs'] or not row['outputs']):
        raise ValueError('Faltan controles de la ampliación')
    for s in [row['base_manifest'], row['base_viewer'], row['lock'], *row['artifacts'].values()]:
        if len(s) != 64 or set(s)-set('abcdef0123456789'):
            raise ValueError('Huella no válida')
    field = row['terrain']
    if mode == 'plan':
        if field is not None:
            raise ValueError('Un plano no acredita reconstrucción')
    elif (not field or field['points'] < 1 or not field['rgb'] or not 0 <= field['max_axis_error_m'] <= .001001
          or not .9 <= field['coverage'] <= 1 or not 0 <= field['p95_m'] <= .15
          or not 0 < field['quads'] <= field['faces'] < field['original_triangles']
          or field['quads'] < .8*field['faces'] or not field['sampled']
          or abs(field['coverage']-(1-field['missed']/field['sampled'])) > .00001):
        raise ValueError('Nube o retopología fuera de tolerancia')
