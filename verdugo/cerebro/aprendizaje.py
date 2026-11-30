"""Aprendizaje con pruebas cerradas. Cada prueba compara variantes de una misma
pieza; dentro de cada prueba se centra la tasa de cada variante (log de momios)
para quitar el efecto del canal y del día, y se estima el efecto de cada atributo
(arranque, ángulo, formato) con un modelo normal jerárquico: el efecto global se
encoge hacia cero y el de cada cliente hacia el global. Gemelo en web/cerebro.js.

Es una aproximación: ignora la correlación entre variantes de una misma prueba y
supone que las pruebas son comparables. No convierte conducta en ventas."""
import math
from ..common import VerdugoError
from .conocimiento import cargar
from .texto import redondear

MAX_PRUEBAS = 500


def phi(x):
    """Normal acumulada con la aproximación 7.1.26 de Abramowitz y Stegun (error < 1.5e-7)."""
    z = abs(x) / math.sqrt(2)
    t = 1 / (1 + 0.3275911 * z)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * math.exp(-z * z)
    return 0.5 * (1 + (y if x >= 0 else -y))


def _pct(prob):
    entero = int(math.floor(prob * 100 + 0.5))
    return 'más de 99' if entero >= 100 else str(entero)


def validar_pruebas(pruebas):
    vocab = cargar('juez')['atributos']
    if not isinstance(pruebas, list) or len(pruebas) > MAX_PRUEBAS:
        raise VerdugoError('pruebas debe ser una lista de hasta %d' % MAX_PRUEBAS)
    vistos = set()
    for p in pruebas:
        if not isinstance(p, dict) or not isinstance(p.get('id'), str) or not 0 < len(p['id']) <= 60 or p['id'] in vistos:
            raise VerdugoError('Cada prueba necesita un id único de hasta 60 caracteres')
        vistos.add(p['id'])
        if p.get('dataset', 'real') not in ('real', 'demo'):
            raise VerdugoError('dataset debe ser real o demo')
        if 'cliente' in p and (not isinstance(p['cliente'], str) or len(p['cliente']) > 80):
            raise VerdugoError('cliente debe ser texto de hasta 80 caracteres')
        variantes = p.get('variantes')
        if not isinstance(variantes, list) or not 2 <= len(variantes) <= 6:
            raise VerdugoError('Cada prueba compara de 2 a 6 variantes')
        nombres = set()
        for v in variantes:
            if not isinstance(v, dict) or not isinstance(v.get('nombre'), str) or not v['nombre'].strip() or len(v['nombre']) > 40 or v['nombre'] in nombres:
                raise VerdugoError('Cada variante necesita un nombre único de hasta 40 caracteres')
            nombres.add(v['nombre'])
            total, exitos = v.get('total'), v.get('exitos')
            if type(total) is not int or type(exitos) is not int or not 0 <= exitos <= total <= 10**9:
                raise VerdugoError('exitos y total deben ser enteros con 0 <= exitos <= total')
            atributos = v.get('atributos', {})
            if not isinstance(atributos, dict):
                raise VerdugoError('atributos debe ser un objeto')
            for d, valor in atributos.items():
                if d not in vocab or valor not in vocab[d]['valores']:
                    raise VerdugoError('Atributo desconocido: %s' % str(d)[:40])
    return pruebas


def _datos(pruebas, dimension, incluir_demo):
    """Por variante informativa: (prueba, cliente, valor, centrado, varianza)."""
    salida = []
    for p in pruebas:
        if p.get('dataset', 'real') == 'demo' and not incluir_demo:
            continue
        vs = [v for v in p['variantes'] if v['total'] > 0]
        if len(vs) < 2:
            continue
        ys = [math.log((v['exitos'] + 0.5) / (v['total'] - v['exitos'] + 0.5)) for v in vs]
        vv = [1 / (v['exitos'] + 0.5) + 1 / (v['total'] - v['exitos'] + 0.5) for v in vs]
        k, media, suma = len(vs), sum(ys) / len(ys), sum(vv)
        valores = {v.get('atributos', {}).get(dimension) for v in vs} - {None}
        if len(valores) < 2:
            continue
        for v, y, var in zip(vs, ys, vv):
            valor = v.get('atributos', {}).get(dimension)
            if valor is not None:
                salida.append((p['id'], p.get('cliente'), valor, y - media, var - 2 * var / k + suma / (k * k)))
    return salida


def _posterior(filas, media_previa, varianza_previa):
    precision = 1 / varianza_previa + sum(1 / f[4] for f in filas)
    media = (media_previa / varianza_previa + sum(f[3] / f[4] for f in filas)) / precision
    return media, math.sqrt(1 / precision)


def _resumen(media, sd, filas):
    return {'efecto': redondear(media, 4), 'sd': redondear(sd, 4), 'lift': redondear((math.exp(media) - 1) * 100, 1),
            'prob_arriba': redondear(phi(media / sd), 4), 'pruebas': len({f[0] for f in filas}), 'variantes': len(filas)}


def aprender(solicitud):
    if not isinstance(solicitud, dict):
        raise VerdugoError('La solicitud debe ser un objeto')
    pruebas = validar_pruebas(solicitud.get('pruebas'))
    cliente = solicitud.get('cliente')
    if cliente is not None and (not isinstance(cliente, str) or len(cliente) > 80):
        raise VerdugoError('cliente debe ser texto de hasta 80 caracteres')
    incluir_demo = solicitud.get('incluir_demo', False)
    if type(incluir_demo) is not bool:
        raise VerdugoError('incluir_demo debe ser booleano')
    j = cargar('juez')
    cfg, vocab, textos = j['aprendizaje'], j['atributos'], j['mensajes']
    dimensiones, recomendaciones = {}, []
    for d, info in vocab.items():
        filas = _datos(pruebas, d, incluir_demo)
        valores = []
        for valor, nombre in info['valores'].items():
            propias = [f for f in filas if f[2] == valor]
            if not propias:
                continue
            gm, gsd = _posterior(propias, 0.0, cfg['tau'] ** 2)
            item = {'valor': valor, 'nombre': nombre, 'global': _resumen(gm, gsd, propias), 'cliente': None}
            nivel = item['global']
            if cliente is not None:
                del_cliente = [f for f in propias if f[1] == cliente]
                if del_cliente:
                    cm, csd = _posterior(del_cliente, gm, cfg['tau_cliente'] ** 2 + gsd ** 2)
                    item['cliente'] = _resumen(cm, csd, del_cliente)
                    nivel = item['cliente']
            valores.append(item)
            total = item['global']['pruebas']
            if total >= cfg['min_pruebas']:
                for tipo, prob in (('recomienda', nivel['prob_arriba']), ('evita', 1 - nivel['prob_arriba'])):
                    if prob >= cfg['probabilidad']:
                        mensaje = (textos[tipo].replace('{valor}', nombre).replace('{dimension}', info['nombre'].lower())
                                   .replace('{lift}', str(abs(int(math.floor(nivel['lift'] + 0.5)))))
                                   .replace('{p}', _pct(prob)).replace('{n}', str(total)))
                        recomendaciones.append({'tipo': tipo, 'dimension': d, 'valor': valor, 'probabilidad': redondear(prob, 4),
                                                'nivel': 'cliente' if nivel is item['cliente'] else 'global', 'mensaje': mensaje})
        dimensiones[d] = {'nombre': info['nombre'], 'valores': valores,
                          'pruebas': len({f[0] for f in filas})}
    recomendaciones.sort(key=lambda r: -r['probabilidad'])
    usadas = sum(1 for p in pruebas if incluir_demo or p.get('dataset', 'real') != 'demo')
    return {'dimensiones': dimensiones, 'recomendaciones': recomendaciones, 'pruebas_usadas': usadas,
            'cliente': cliente, 'sin_datos': textos['falta-datos'] if not recomendaciones else None,
            'nota': 'Efecto estimado dentro de cada prueba, encogido hacia cero cuando hay pocos datos. Los datos demo no cuentan salvo que se pida.'}
