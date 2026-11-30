"""Banco de evaluación: piezas calificadas a mano contra lo que dice el sistema.
Mide acuerdo por regla y kappa de Cohen. El acuerdo solo vale como medida de
calidad cuando las etiquetas son humanas. Gemelo en web/cerebro.js."""
from ..common import VerdugoError
from .revisor import revisar
from .texto import redondear

ESTADOS = ('cumple', 'parcial', 'falta', 'alerta')
MAX_ITEMS = 1000


def validar_items(items):
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
        raise VerdugoError('El banco debe tener de 1 a %d piezas' % MAX_ITEMS)
    vistos = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not 0 < len(item['id']) <= 60 or item['id'] in vistos:
            raise VerdugoError('Cada pieza del banco necesita un id único de hasta 60 caracteres')
        vistos.add(item['id'])
        etiquetas = item.get('etiquetas')
        if not isinstance(etiquetas, dict) or not etiquetas or any(v not in ESTADOS for v in etiquetas.values()):
            raise VerdugoError('etiquetas debe asignar cumple, parcial, falta o alerta a cada regla')
        if item.get('etiquetador') not in ('humano', 'claude-semilla', 'modelo'):
            raise VerdugoError('etiquetador debe ser humano, claude-semilla o modelo')
    return items


def _pieza(item):
    return {k: item[k] for k in ('canal', 'texto', 'marca', 'titulos', 'descripciones') if k in item}


def _kappa(pares):
    n = len(pares)
    if not n:
        return None
    acuerdo = sum(1 for a, b in pares if a == b) / n
    esperado = sum((sum(1 for a, _ in pares if a == c) / n) * (sum(1 for _, b in pares if b == c) / n) for c in ESTADOS)
    return None if esperado >= 1 else redondear((acuerdo - esperado) / (1 - esperado), 4)


def _metricas(pares):
    n = len(pares)
    return {'n': n, 'acuerdo': redondear(sum(1 for a, b in pares if a == b) / n, 4) if n else None,
            'acuerdo_cumple': redondear(sum(1 for a, b in pares if (a == 'cumple') == (b == 'cumple')) / n, 4) if n else None,
            'kappa': _kappa(pares)}


def medir(solicitud):
    if not isinstance(solicitud, dict):
        raise VerdugoError('La solicitud debe ser un objeto')
    items = validar_items(solicitud.get('items'))
    resultados = solicitud.get('resultados', {})
    if not isinstance(resultados, dict):
        raise VerdugoError('resultados debe ser un objeto por id de pieza')
    por_regla, todos, diferencias, etiquetadores, fuentes = {}, [], [], {}, {'lexico': 0, 'externo': 0}
    for item in items:
        etiquetadores[item['etiquetador']] = etiquetadores.get(item['etiquetador'], 0) + 1
        externo = resultados.get(item['id'])
        if externo is not None:
            if not isinstance(externo, dict) or not isinstance(externo.get('revisiones'), list):
                raise VerdugoError('Cada resultado debe traer revisiones')
            revisiones = externo['revisiones']
            fuentes['externo'] += 1
        else:
            revisiones = revisar(_pieza(item))['revisiones']
            fuentes['lexico'] += 1
        sistema = {r.get('id'): r.get('estado') for r in revisiones if isinstance(r, dict)}
        for regla in sorted(item['etiquetas']):
            humano = item['etiquetas'][regla]
            if sistema.get(regla) not in ESTADOS:
                continue
            par = (humano, sistema[regla])
            por_regla.setdefault(regla, []).append(par)
            todos.append(par)
            if par[0] != par[1] and len(diferencias) < 50:
                diferencias.append({'id': item['id'], 'regla': regla, 'etiqueta': humano, 'sistema': sistema[regla]})
    no_humanas = sum(v for k, v in etiquetadores.items() if k != 'humano')
    return {'global': _metricas(todos), 'reglas': {r: _metricas(p) for r, p in sorted(por_regla.items())},
            'diferencias': diferencias, 'etiquetadores': etiquetadores, 'fuentes': fuentes,
            'aviso': ('Hay %d piezas sin etiqueta humana: este acuerdo no mide calidad real.' % no_humanas) if no_humanas else None}
