"""Qué cambió desde el reporte anterior: base de la corrida mensual por cliente."""
import json
from pathlib import Path

from ..common import VerdugoError

MAX_BYTES = 30 * 1024 * 1024


def leer(ruta):
    archivo = Path(ruta).expanduser()
    if archivo.is_dir():
        archivo = archivo / 'datos.json'
    if not archivo.is_file() or archivo.stat().st_size > MAX_BYTES:
        raise VerdugoError('El reporte anterior debe ser un datos.json de hasta 30 MiB')
    try:
        datos = json.loads(archivo.read_text(encoding='utf-8'))
    except (UnicodeError, ValueError):
        raise VerdugoError('El reporte anterior no es un datos.json válido') from None
    if not isinstance(datos, dict) or 'competidores' not in datos or 'generado' not in datos:
        raise VerdugoError('El archivo no es un datos.json del radar')
    return datos


def _sitios(datos):
    sitios = {}
    for p in ([datos.get('cliente')] if datos.get('cliente') else []) + list(datos.get('competidores') or []):
        if isinstance(p, dict) and p.get('capturado'):
            sitios[p['etiqueta']] = p
    return sitios


def comparar(anterior, actual):
    antes, ahora = _sitios(anterior), _sitios(actual)
    cambios = []
    for nombre, p in ahora.items():
        previo = antes.get(nombre)
        if previo is None:
            continue
        estado_previo = {c['id']: c for c in previo.get('chequeos', [])}
        gano, perdio = [], []
        for c in p['chequeos']:
            viejo = estado_previo.get(c['id'], {}).get('pasa')
            if viejo is False and c['pasa'] is True:
                gano.append({'revision': c['titulo'], 'evidencia': c['evidencia']})
            elif viejo is True and c['pasa'] is False:
                perdio.append({'revision': c['titulo']})
        tec_antes = {h['id']: h['nombre'] for h in previo.get('tecnologia', [])}
        tec_ahora = {h['id']: h['nombre'] for h in p.get('tecnologia', [])}
        serv_antes = set((previo.get('oferta') or {}).get('servicios', []))
        serv_ahora = (p.get('oferta') or {}).get('servicios', [])
        precios_antes = {x['precio'] for x in (previo.get('oferta') or {}).get('precios', [])}
        precios_ahora = [x['precio'] for x in (p.get('oferta') or {}).get('precios', [])]
        entrada = {
            'sitio': nombre, 'rol': p.get('rol'),
            'puntuacion_antes': (previo.get('puntuacion') or {}).get('total'),
            'puntuacion_ahora': p['puntuacion']['total'],
            'gano': gano, 'perdio': perdio,
            'tecnologia_nueva': [tec_ahora[k] for k in tec_ahora.keys() - tec_antes.keys()],
            'tecnologia_retirada': [tec_antes[k] for k in tec_antes.keys() - tec_ahora.keys()],
            'servicios_nuevos': [s for s in serv_ahora if s not in serv_antes][:8],
            'precios_nuevos': [x for x in precios_ahora if x not in precios_antes][:8],
        }
        if any(entrada[k] for k in ('gano', 'perdio', 'tecnologia_nueva', 'tecnologia_retirada',
                                    'servicios_nuevos', 'precios_nuevos')) or \
                entrada['puntuacion_antes'] != entrada['puntuacion_ahora']:
            cambios.append(entrada)
    cambios.sort(key=lambda c: (c['rol'] != 'cliente', -abs((c['puntuacion_ahora'] or 0) - (c['puntuacion_antes'] or 0))))
    return {'anterior': anterior.get('generado'), 'cambios': cambios,
            'competidores_nuevos': sorted(set(ahora) - set(antes)),
            'competidores_que_salieron': sorted(set(antes) - set(ahora))}
