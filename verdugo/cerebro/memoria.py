"""Memoria del cerebro por cliente dentro del estado local de Verdugo.

El tenant es el cliente: perfil de marca, pruebas con sus variantes y conteos, y
rastro de decisiones. Leer exige rol operador o lector e interruptor activo;
escribir exige rol operador y execute=True (por omisión solo se previsualiza).
No llama servicios externos ni guarda textos de terceros en los eventos.
El formato de exportación es el mismo que usa el panel."""
import json
import time
from ..common import VerdugoError, digest, encode
from .. import subscriptions
from .aprendizaje import aprender, validar_pruebas
from .escritor import validar_perfil
from .pronostico import comparar

SCHEMA = '''
CREATE TABLE IF NOT EXISTS cerebro_perfil (
 tenant TEXT PRIMARY KEY, documento TEXT NOT NULL, actualizado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS cerebro_pruebas (
 tenant TEXT NOT NULL, prueba_id TEXT NOT NULL, documento TEXT NOT NULL,
 estado TEXT NOT NULL, dataset TEXT NOT NULL, creado REAL NOT NULL, actualizado REAL NOT NULL,
 PRIMARY KEY(tenant, prueba_id));
'''
FORMATO = 'verdugo-cerebro-cliente'
TIPOS = ('perfil', 'prueba', 'resultado', 'cerrar', 'decision')


def _acceso(engine, escribir=False):
    if engine.role not in (('operator',) if escribir else ('operator', 'viewer')):
        raise VerdugoError('Se requiere rol operator' if escribir else 'Se requiere rol operator o viewer')
    subscriptions.check(engine)


def _perfil(engine):
    fila = engine.db.execute('SELECT documento FROM cerebro_perfil WHERE tenant=?', (engine.tenant,)).fetchone()
    return json.loads(fila['documento']) if fila else {}


def _pruebas(engine):
    return [json.loads(f['documento']) | {'estado': f['estado']} for f in engine.db.execute(
        'SELECT documento, estado FROM cerebro_pruebas WHERE tenant=? ORDER BY creado, prueba_id', (engine.tenant,))]


def _prueba_nueva(p):
    if not isinstance(p, dict):
        raise VerdugoError('prueba debe ser un objeto')
    permitidos = {'id', 'canal', 'metrica', 'dataset', 'nota', 'variantes'}
    if set(p) - permitidos:
        raise VerdugoError('Campos de prueba desconocidos')
    for clave, largo in (('canal', 40), ('metrica', 60), ('nota', 300)):
        if clave in p and (not isinstance(p[clave], str) or len(p[clave]) > largo):
            raise VerdugoError('%s debe ser texto de hasta %d caracteres' % (clave, largo))
    if p.get('dataset') not in ('real', 'demo'):
        raise VerdugoError('Declara dataset real o demo')
    limpio = {k: p[k] for k in permitidos if k in p}
    variantes = p.get('variantes')
    if not isinstance(variantes, list) or any(not isinstance(v, dict) or set(v) - {'nombre', 'atributos', 'exitos', 'total', 'texto'} for v in variantes):
        raise VerdugoError('variantes debe ser una lista de objetos con nombre, atributos, exitos, total y texto opcional')
    if any('texto' in v and (not isinstance(v['texto'], str) or len(v['texto']) > 2000) for v in variantes):
        raise VerdugoError('El texto de cada variante admite hasta 2000 caracteres')
    limpio['variantes'] = [{'nombre': v.get('nombre'), 'atributos': v.get('atributos', {}), 'exitos': v.get('exitos', 0),
                            'total': v.get('total', 0)} | ({'texto': v['texto']} if 'texto' in v else {}) for v in variantes]
    validar_pruebas([limpio])
    return limpio


def ver(engine):
    _acceso(engine)
    pruebas = _pruebas(engine)
    abiertas = []
    for p in pruebas:
        if p['estado'] == 'abierta' and all(v['total'] > 0 for v in p['variantes']):
            abiertas.append({'id': p['id'], 'pronostico': comparar({'variantes': [
                {'nombre': v['nombre'], 'exitos': v['exitos'], 'total': v['total']} for v in p['variantes']]})})
    cerradas = [p for p in pruebas if p['estado'] == 'cerrada']
    return {'tenant': engine.tenant, 'perfil': _perfil(engine), 'pruebas': pruebas, 'abiertas': abiertas,
            'aprendizaje': aprender({'pruebas': [{k: v for k, v in p.items() if k != 'estado'} for p in cerradas]})}


def _plan(engine, registro):
    if not isinstance(registro, dict) or registro.get('tipo') not in TIPOS:
        raise VerdugoError('registro.tipo debe ser uno de: ' + ', '.join(TIPOS))
    tipo = registro['tipo']
    if tipo == 'perfil':
        if set(registro) - {'tipo', 'perfil'}:
            raise VerdugoError('Campos desconocidos')
        return tipo, validar_perfil(registro.get('perfil'))
    if tipo == 'prueba':
        if set(registro) - {'tipo', 'prueba'}:
            raise VerdugoError('Campos desconocidos')
        prueba = _prueba_nueva(registro.get('prueba'))
        actual = engine.db.execute('SELECT documento FROM cerebro_pruebas WHERE tenant=? AND prueba_id=?',
                                   (engine.tenant, prueba['id'])).fetchone()
        if actual and json.loads(actual['documento']) != prueba:
            raise VerdugoError('Ya existe una prueba con ese id y datos distintos')
        return tipo, prueba
    if tipo == 'decision':
        if set(registro) - {'tipo', 'decision'}:
            raise VerdugoError('Campos desconocidos')
        d = registro.get('decision')
        if (not isinstance(d, dict) or set(d) - {'id', 'resumen', 'fichas', 'prueba'}
                or not isinstance(d.get('id'), str) or not 0 < len(d['id']) <= 60
                or not isinstance(d.get('resumen'), str) or len(d['resumen']) > 300
                or not isinstance(d.get('fichas', []), list) or len(d.get('fichas', [])) > 12
                or any(not isinstance(f, str) or len(f) > 80 for f in d.get('fichas', []))):
            raise VerdugoError('decision requiere id, resumen de hasta 300 caracteres y fichas')
        return tipo, d
    prueba_id = registro.get('prueba')
    fila = engine.db.execute('SELECT documento, estado FROM cerebro_pruebas WHERE tenant=? AND prueba_id=?',
                             (engine.tenant, prueba_id)).fetchone() if isinstance(prueba_id, str) else None
    if not fila:
        raise VerdugoError('Prueba no encontrada en este cliente')
    if fila['estado'] == 'cerrada':
        raise VerdugoError('La prueba ya está cerrada')
    documento = json.loads(fila['documento'])
    if tipo == 'cerrar':
        if set(registro) - {'tipo', 'prueba'}:
            raise VerdugoError('Campos desconocidos')
        return tipo, documento
    if set(registro) - {'tipo', 'prueba', 'conteos'}:
        raise VerdugoError('Campos desconocidos')
    conteos = registro.get('conteos')
    if not isinstance(conteos, dict) or not conteos:
        raise VerdugoError('conteos debe asignar {exitos, total} a cada variante')
    nombres = {v['nombre']: v for v in documento['variantes']}
    for nombre, c in conteos.items():
        if nombre not in nombres or not isinstance(c, dict) or set(c) != {'exitos', 'total'}:
            raise VerdugoError('Variante desconocida o conteo incompleto')
        v = nombres[nombre]
        if type(c['exitos']) is not int or type(c['total']) is not int or not 0 <= c['exitos'] <= c['total'] <= 10**9:
            raise VerdugoError('Conteos inválidos')
        if c['total'] < v['total'] or c['exitos'] < v['exitos']:
            raise VerdugoError('Los conteos acumulados no pueden bajar; corrige con una prueba nueva')
        v['exitos'], v['total'] = c['exitos'], c['total']
    return tipo, documento


def registrar(engine, registro, execute=False):
    if type(execute) is not bool:
        raise VerdugoError('execute debe ser booleano')
    _acceso(engine, escribir=bool(execute))
    tipo, documento = _plan(engine, registro)
    vista = {'state': 'planned' if not execute else 'recorded', 'tipo': tipo, 'external_call_made': False,
             'requires_operator': True}
    if not execute:
        return vista | {'documento': documento}
    ahora = time.time()
    with engine.transaction():
        if tipo == 'perfil':
            engine.db.execute('INSERT INTO cerebro_perfil VALUES(?,?,?) ON CONFLICT(tenant) DO UPDATE SET documento=excluded.documento, actualizado=excluded.actualizado',
                              (engine.tenant, encode(documento), ahora))
            engine.event('cerebro-perfil', 'cerebro.perfil', {'campos': sorted(documento), 'huella': digest(documento)})
        elif tipo == 'prueba':
            if engine.db.execute('SELECT 1 FROM cerebro_pruebas WHERE tenant=? AND prueba_id=?', (engine.tenant, documento['id'])).fetchone():
                return vista | {'documento': documento, 'replayed': True}
            engine.db.execute('INSERT INTO cerebro_pruebas VALUES(?,?,?,?,?,?,?)',
                              (engine.tenant, documento['id'], encode(documento), 'abierta', documento['dataset'], ahora, ahora))
            engine.event('cerebro-prueba-' + documento['id'], 'cerebro.prueba', {'variantes': len(documento['variantes']), 'dataset': documento['dataset']})
        elif tipo == 'resultado':
            engine.db.execute('UPDATE cerebro_pruebas SET documento=?, actualizado=? WHERE tenant=? AND prueba_id=?',
                              (encode(documento), ahora, engine.tenant, documento['id']))
            engine.event('cerebro-prueba-' + documento['id'], 'cerebro.resultado', {'totales': [v['total'] for v in documento['variantes']]})
        elif tipo == 'cerrar':
            engine.db.execute("UPDATE cerebro_pruebas SET estado='cerrada', actualizado=? WHERE tenant=? AND prueba_id=?",
                              (ahora, engine.tenant, documento['id']))
            engine.event('cerebro-prueba-' + documento['id'], 'cerebro.cerrada', {'variantes': len(documento['variantes'])})
        else:
            engine.event('cerebro-decision-' + documento['id'], 'cerebro.decision',
                         {'resumen': documento['resumen'], 'fichas': documento.get('fichas', []), 'prueba': documento.get('prueba')})
    return vista | {'documento': documento}


def exportar(engine):
    _acceso(engine)
    return {'formato': FORMATO, 'version': 1, 'perfil': _perfil(engine), 'pruebas': _pruebas(engine)}


def importar(engine, documento, execute=False):
    if not isinstance(documento, dict) or documento.get('formato') != FORMATO or documento.get('version') != 1:
        raise VerdugoError('Archivo de cliente desconocido; se espera formato %s versión 1' % FORMATO)
    if set(documento) - {'formato', 'version', 'perfil', 'pruebas', 'nombre'}:
        raise VerdugoError('Campos desconocidos en el archivo de cliente')
    pruebas = documento.get('pruebas', [])
    if not isinstance(pruebas, list) or len(pruebas) > 500:
        raise VerdugoError('pruebas debe ser una lista de hasta 500')
    pasos = [{'tipo': 'perfil', 'perfil': documento.get('perfil') or {}}]
    for p in pruebas:
        if not isinstance(p, dict) or p.get('estado', 'abierta') not in ('abierta', 'cerrada'):
            raise VerdugoError('Cada prueba debe estar abierta o cerrada')
        pasos.append({'tipo': 'prueba', 'prueba': {k: v for k, v in p.items() if k != 'estado'}, '_estado': p.get('estado', 'abierta')})
    _acceso(engine, escribir=bool(execute))
    for paso in pasos:
        _plan(engine, {k: v for k, v in paso.items() if k != '_estado'})
    if not execute:
        return {'state': 'planned', 'pruebas': len(pruebas), 'external_call_made': False, 'requires_operator': True}
    for paso in pasos:
        registrar(engine, {k: v for k, v in paso.items() if k != '_estado'}, True)
        if paso.get('_estado') == 'cerrada':
            fila = engine.db.execute('SELECT estado FROM cerebro_pruebas WHERE tenant=? AND prueba_id=?',
                                     (engine.tenant, paso['prueba']['id'])).fetchone()
            if fila['estado'] == 'abierta':
                registrar(engine, {'tipo': 'cerrar', 'prueba': paso['prueba']['id']}, True)
    return {'state': 'recorded', 'pruebas': len(pruebas), 'external_call_made': False}


def ads(engine, solicitud=None):
    """Compara campañas importadas con ads-import. metrica: conversion (conversiones entre clics,
    redondeadas hacia abajo) o ctr (clics entre impresiones). Los nombres de campaña no se guardan:
    si se pasan, se convierten a la misma huella que usa ads-import solo para etiquetar."""
    import hashlib
    from .. import ads as anuncios
    p = {} if solicitud is None else solicitud
    if not isinstance(p, dict) or set(p) - {'desde', 'hasta', 'metrica', 'dataset', 'plataforma', 'nombres'}:
        raise VerdugoError('Campos válidos: desde, hasta, metrica, dataset, plataforma, nombres')
    _acceso(engine)
    metrica = p.get('metrica', 'conversion')
    if metrica not in ('conversion', 'ctr'):
        raise VerdugoError('metrica debe ser conversion o ctr')
    plataforma, dataset = p.get('plataforma', 'google'), p.get('dataset', 'real')
    hasta = anuncios.day(p.get('hasta', subscriptions.today().isoformat()))
    desde = anuncios.day(p.get('desde', (hasta.fromordinal(hasta.toordinal() - 29)).isoformat()))
    if not 0 <= (hasta - desde).days < 366:
        raise VerdugoError('Periodo máximo: 366 días')
    if dataset not in ('real', 'demo') or plataforma not in ('google', 'meta'):
        raise VerdugoError('dataset o plataforma inválidos')
    nombres = p.get('nombres', [])
    if not isinstance(nombres, list) or len(nombres) > 50 or any(not isinstance(n, str) or not 0 < len(n) <= 200 for n in nombres):
        raise VerdugoError('nombres debe ser una lista de hasta 50 nombres de campaña')
    etiquetas = {'campaign-' + hashlib.sha256((engine.tenant + '\0' + plataforma + '\0' + n).encode()).hexdigest()[:24]: n for n in nombres}
    filas = engine.db.execute('SELECT campaign, SUM(clicks) c, SUM(impressions) i, SUM(conversions) v FROM ads_daily '
                              'WHERE tenant=? AND platform=? AND dataset=? AND day BETWEEN ? AND ? GROUP BY campaign ORDER BY campaign',
                              (engine.tenant, plataforma, dataset, desde.isoformat(), hasta.isoformat())).fetchall()
    variantes = []
    for f in filas:
        exitos, total = (int(f['v']), int(f['c'])) if metrica == 'conversion' else (int(f['c']), int(f['i']))
        if total > 0:
            variantes.append({'nombre': etiquetas.get(f['campaign'], f['campaign'])[:40], 'exitos': min(exitos, total), 'total': total})
    base = {'periodo': [desde.isoformat(), hasta.isoformat()], 'metrica': metrica, 'dataset': dataset, 'campanas': len(variantes),
            'nota': 'Conversiones de plataforma redondeadas hacia abajo; no son ventas confirmadas.'}
    if len(variantes) < 2:
        return base | {'estado': 'sin-datos', 'mensaje': 'Se necesitan al menos dos campañas con datos en el periodo.'}
    variantes.sort(key=lambda v: -v['total'])
    return base | {'estado': 'observado', 'pronostico': comparar({'variantes': variantes[:6]})}
