"""Plan de contenido y medición armado con datos/plan.json. Es una guía para
quien opera: no publica, no envía mensajes y no inicia campañas."""
import math
from ..common import VerdugoError, fields
from .conocimiento import cargar
from .pronostico import muestra


def _entero(valor, nombre, minimo, maximo):
    if type(valor) is not int or not minimo <= valor <= maximo:
        raise VerdugoError('%s debe ser un entero entre %d y %d' % (nombre, minimo, maximo))
    return valor


def _secuencia(pilares, cantidad):
    """Reparto parejo por peso: cada pilar aparece en proporción y sin amontonarse."""
    actual, suma, salida = [0] * len(pilares), sum(p['peso'] for p in pilares), []
    for _ in range(cantidad):
        mejor = 0
        for j, pilar in enumerate(pilares):
            actual[j] += pilar['peso']
            if actual[j] > actual[mejor]:
                mejor = j
        actual[mejor] -= suma
        salida.append(pilares[mejor]['id'])
    return salida


def planear(solicitud):
    fields(solicitud, ('objetivo', 'canales'),
           ('piezas_por_semana', 'semanas', 'pauta_mensual', 'tasa_base', 'mejora_relativa', 'giro'))
    datos = cargar('plan')
    objetivo = datos['objetivos'].get(solicitud['objetivo']) if isinstance(solicitud['objetivo'], str) else None
    if objetivo is None:
        raise VerdugoError('Objetivo desconocido; usa uno de: ' + ', '.join(datos['objetivos']))
    pedidos = solicitud['canales']
    if (not isinstance(pedidos, list) or not pedidos or any(not isinstance(c, str) for c in pedidos)
            or any(c not in datos['canales'] for c in pedidos) or len(set(pedidos)) != len(pedidos)):
        raise VerdugoError('canales debe ser una lista sin repetir de: ' + ', '.join(datos['canales']))
    canales = [c for c in datos['canales'] if c in pedidos]
    por_semana = _entero(solicitud.get('piezas_por_semana', 3), 'piezas_por_semana', 1, 14)
    semanas = _entero(solicitud.get('semanas', 4), 'semanas', 1, 12)
    pauta = _entero(solicitud.get('pauta_mensual', 0), 'pauta_mensual', 0, 10**9)
    giro = solicitud.get('giro')
    if giro is not None and (not isinstance(giro, str) or len(giro) > 80):
        raise VerdugoError('giro debe ser texto de hasta 80 caracteres')
    total = por_semana * semanas
    activacion = math.floor(total * objetivo['activacion'] / 100 + 0.5)
    contenido = [c for c in canales if datos['canales'][c]['tipo'] == 'contenido']
    secuencia = _secuencia(datos['pilares'], total)
    calendario, i = [], 0
    if contenido:
        for s in range(semanas):
            piezas = []
            for _ in range(por_semana):
                pide = (i + 1) * activacion // total > i * activacion // total
                piezas.append({'pilar': secuencia[i], 'proposito': 'activacion' if pide else 'marca',
                               'canal': contenido[i % len(contenido)]})
                i += 1
            canal = datos['canales'][piezas[0]['canal']]
            calendario.append({'semana': s + 1, 'piezas': piezas, 'experimento': {
                'titulo': datos['experimento']['titulo'], 'canal': piezas[0]['canal'],
                'descripcion': datos['experimento']['descripcion'].replace('{evento}', canal['evento']).replace('{base}', canal['base']),
                'fichas': datos['experimento']['fichas']}})
    salida = {
        'objetivo': solicitud['objetivo'], 'objetivo_nombre': objetivo['nombre'],
        'reparto': {'marca': objetivo['marca'], 'activacion': objetivo['activacion'], 'origen': objetivo['origen'],
                    'nota': objetivo['nota'], 'fichas': datos['reparto_fichas']},
        'piezas': {'total': total, 'marca': total - activacion, 'activacion': activacion,
                   'por_semana': por_semana, 'semanas': semanas},
        'pilares': [{'id': p['id'], 'titulo': p['titulo'], 'descripcion': p['descripcion'],
                     'piezas': secuencia.count(p['id']), 'fichas': p['fichas']} for p in datos['pilares']],
        'calendario': calendario,
        'metricas': [{'canal': c, 'nombre': datos['canales'][c]['nombre'],
                      'principal': datos['canales'][c]['evento'] + ' entre ' + datos['canales'][c]['base'],
                      'otras': datos['canales'][c]['otras'], 'fichas': datos['canales'][c]['fichas']} for c in canales],
        'bases': [{'id': b['id'], 'accion': b['accion'], 'ficha': b['ficha']} for b in datos['bases']
                  if b['canales'] == 'todos' or any(c in canales for c in b['canales'])],
        'advertencias': datos['advertencias']}
    if not contenido:
        salida['sin_contenido'] = datos['sin_contenido']
    if giro:
        salida['giro'] = giro
    if pauta:
        prueba = math.floor(pauta * datos['pauta']['prueba'] / 100 + 0.5)
        marca = math.floor((pauta - prueba) * objetivo['marca'] / 100 + 0.5)
        salida['pauta'] = {'mensual': pauta, 'prueba': prueba, 'marca': marca,
                           'activacion': pauta - prueba - marca, 'nota': datos['pauta']['nota']}
    else:
        salida['pauta'] = {'mensual': 0, 'nota': datos['pauta']['organico']}
    if 'tasa_base' in solicitud:
        salida['muestra'] = muestra({'tasa_base': solicitud['tasa_base'],
                                     'mejora_relativa': solicitud.get('mejora_relativa', 0.5)})
    return salida
