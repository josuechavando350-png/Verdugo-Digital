"""Comparación cliente contra competidores: plan de mejora priorizado con evidencia.

Prioridad = impacto (alto 3, medio 2, bajo 1) × 2 + parte de competidores que ya
lo hacen × 3 − esfuerzo (bajo 1, medio 2, alto 3). Es una regla fija y explicable,
no un modelo que prometa resultados.
"""
from .analisis import AREAS, PESO, POR_ID, _sin_acentos

ESFUERZO = {'bajo': 1, 'medio': 2, 'alto': 3}


def _estado(perfil, cid):
    for c in perfil['chequeos']:
        if c['id'] == cid:
            return c
    return None


def plan_de_mejora(cliente, competidores):
    leidos = [p for p in competidores if p['capturado']]
    mejoras = []
    for cid, area, titulo, impacto, esfuerzo, recomendacion, _ in POR_ID.values():
        propio = _estado(cliente, cid) if cliente and cliente['capturado'] else None
        if cliente and cliente['capturado'] and (propio is None or propio['pasa'] is not False):
            continue
        quienes = []
        for p in leidos:
            c = _estado(p, cid)
            if c and c['pasa']:
                quienes.append({'sitio': p['etiqueta'], 'evidencia': c['evidencia']})
        if not cliente or not cliente['capturado']:
            # Sin cliente: el plan son las prácticas que ya usa la competencia.
            if not quienes:
                continue
        parte = len(quienes) / len(leidos) if leidos else 0
        prioridad = round(PESO[impacto] * 2 + parte * 3 - ESFUERZO[esfuerzo], 2)
        mejoras.append({'id': cid, 'area': area, 'que_cambiar': recomendacion, 'revision': titulo,
                        'impacto': impacto, 'esfuerzo': esfuerzo, 'prioridad': prioridad,
                        'competidores_que_lo_hacen': quienes,
                        'cuantos': '%d de %d' % (len(quienes), len(leidos)),
                        'nadie_lo_hace': not quienes,
                        'evidencia_cliente': propio['evidencia'] if propio else None})
    mejoras.sort(key=lambda m: (-m['prioridad'], -len(m['competidores_que_lo_hacen']), m['id']))
    return mejoras


def ventajas(cliente, competidores):
    if not cliente or not cliente['capturado']:
        return []
    leidos = [p for p in competidores if p['capturado']]
    salida = []
    for c in cliente['chequeos']:
        if not c['pasa'] or not leidos:
            continue
        sin = [p['etiqueta'] for p in leidos if (_estado(p, c['id']) or {}).get('pasa') is False]
        if len(sin) * 2 >= len(leidos):
            salida.append({'id': c['id'], 'area': c['area'], 'revision': c['titulo'],
                           'competidores_sin_esto': sin, 'evidencia': c['evidencia']})
    return salida


def brechas_de_terminos(cliente, competidores, maximo=25):
    """Términos que la mayoría de la competencia trabaja y el cliente no menciona."""
    leidos = [p for p in competidores if p['capturado']]
    if not leidos:
        return []
    vocabulario = cliente.get('_vocabulario', set()) if cliente and cliente['capturado'] else set()

    def lo_menciona(termino):
        return bool(vocabulario) and all(_sin_acentos(w) in vocabulario for w in termino.lower().split())
    presencia = {}
    for p in leidos:
        for termino, veces in p['terminos'].items():
            dato = presencia.setdefault(termino.lower(), {'termino': termino, 'sitios': [], 'menciones': 0})
            dato['sitios'].append(p['etiqueta'])
            dato['menciones'] += veces
    minimo = max(1, (len(leidos) + 1) // 2)
    salida = [d for t, d in presencia.items() if len(d['sitios']) >= minimo and not lo_menciona(t)]
    salida.sort(key=lambda d: (-len(d['sitios']), -d['menciones'], d['termino']))
    return salida[:maximo]


def matriz(cliente, competidores):
    sitios = ([cliente] if cliente else []) + list(competidores)
    filas = []
    for cid, area, titulo, impacto, *_ in POR_ID.values():
        fila = {'id': cid, 'area': area, 'revision': titulo, 'impacto': impacto, 'sitios': {}}
        for p in sitios:
            c = _estado(p, cid) if p['capturado'] else None
            fila['sitios'][p['etiqueta']] = None if c is None else c['pasa']
        filas.append(fila)
    return {'sitios': [p['etiqueta'] for p in sitios], 'filas': filas}


def resumen(cliente, competidores):
    leidos = [p for p in competidores if p['capturado']]
    totales = [p['puntuacion']['total'] for p in leidos]
    mejor = max(leidos, key=lambda p: p['puntuacion']['total']) if leidos else None
    por_area = {}
    for area in AREAS:
        valores = [p['puntuacion']['por_area'][area] for p in leidos if p['puntuacion']['por_area'][area] is not None]
        por_area[area] = {'cliente': cliente['puntuacion']['por_area'][area] if cliente and cliente['capturado'] else None,
                          'promedio_competencia': round(sum(valores) / len(valores)) if valores else None,
                          'mejor_competidor': max(valores) if valores else None}
    return {'cliente': cliente['puntuacion']['total'] if cliente and cliente['capturado'] else None,
            'promedio_competencia': round(sum(totales) / len(totales)) if totales else None,
            'mejor_competidor': {'sitio': mejor['etiqueta'], 'puntuacion': mejor['puntuacion']['total']} if mejor else None,
            'por_area': por_area, 'competidores_leidos': len(leidos),
            'competidores_sin_leer': [p['etiqueta'] for p in competidores if not p['capturado']]}


def comparar(cliente, competidores):
    return {'resumen': resumen(cliente, competidores), 'plan': plan_de_mejora(cliente, competidores),
            'ventajas': ventajas(cliente, competidores),
            'terminos_que_ellos_trabajan': brechas_de_terminos(cliente, competidores),
            'matriz': matriz(cliente, competidores)}
