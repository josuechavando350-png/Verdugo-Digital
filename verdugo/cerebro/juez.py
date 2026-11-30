"""Juez con citas verificadas. Un modelo de lenguaje (Claude o ChatGPT, por MCP o
desde el panel) califica la pieza; este módulo arma la rúbrica y luego verifica
el veredicto: un 'cumple' o 'parcial' solo se acepta si trae una cita que existe
en la pieza. Las reglas de límites, marca y duración las sigue decidiendo el código.
Gemelo en web/cerebro.js."""
from ..common import VerdugoError
from .conocimiento import cargar
from .revisor import revisar
from .texto import buscar_secuencia, tokens

SEMANTICOS = ('cumple', 'parcial', 'falta')
ORDEN = ('alerta', 'falta', 'parcial')
CONTABLES = ('cumple', 'parcial', 'falta', 'alerta')


def _reglas():
    return {r['id']: r for r in cargar('reglas')['reglas']}


def texto_pieza(pieza):
    if pieza['canal'] == 'busqueda':
        return '\n'.join(pieza['_titulos'] + pieza['_descripciones'])
    return pieza['texto']


def _normal(pieza):
    """Valida con el revisor y deja títulos y descripciones como listas limpias."""
    base = revisar(pieza)
    salida = dict(pieza)
    if pieza['canal'] == 'busqueda':
        def lineas(v):
            if v is None:
                return []
            v = v.split('\n') if isinstance(v, str) else v
            return [x.strip() for x in v if x.strip()]
        salida['_titulos'], salida['_descripciones'] = lineas(pieza.get('titulos')), lineas(pieza.get('descripciones'))
    return base, salida


def bloque_pieza(pieza):
    canales = cargar('reglas')['canales']
    lineas = ['Tipo de pieza: ' + canales[pieza['canal']]]
    if pieza.get('marca'):
        lineas.append('Marca: ' + pieza['marca'])
    lineas.append('<<<PIEZA')
    if pieza['canal'] == 'busqueda':
        lineas.append('TÍTULOS:')
        lineas += ['- ' + t for t in pieza['_titulos']]
        lineas.append('DESCRIPCIONES:')
        lineas += ['- ' + d for d in pieza['_descripciones']]
    else:
        lineas.append(pieza['texto'].strip())
    lineas.append('PIEZA>>>')
    return '\n'.join(lineas)


def rubrica(pieza):
    base, pieza = _normal(pieza)
    j = cargar('juez')
    reglas = [{'id': r['id'], 'titulo': r['titulo'], 'pregunta': j['preguntas'][r['id']]}
              for r in base['revisiones'] if r['id'] in j['preguntas'] and r['estado'] != 'sin-dato']
    atributos = {} if pieza['canal'] == 'busqueda' else {
        d: list(v['valores']) for d, v in j['atributos'].items() if v['auto']}
    ejemplo_regla = '{"id": "<id de la regla>", "estado": "cumple|parcial|falta", "citas": ["frase exacta de la pieza"], "razon": "una frase"}'
    formato = '{"reglas": [' + ejemplo_regla + '], "promesas": [{"cita": "frase exacta", "razon": "una frase"}]'
    if atributos:
        formato += ', "atributos": {' + ', '.join('"%s": "%s"' % (d, '|'.join(v)) for d, v in atributos.items()) + '}'
    formato += '}'
    partes = list(j['instrucciones_juez']) + ['', 'REGLAS:']
    partes += ['- %s: %s' % (r['id'], r['pregunta']) for r in reglas]
    partes += ['', 'PROMESAS: ' + j['promesas']]
    if atributos:
        partes += ['', 'ATRIBUTOS: clasifica la pieza con un valor de cada lista.']
        partes += ['- %s: %s' % (d, ', '.join(v)) for d, v in atributos.items()]
    partes += ['', bloque_pieza(pieza), '', 'Responde solo con JSON válido, sin texto antes ni después, con esta forma:', formato]
    return {'canal': pieza['canal'], 'reglas': reglas, 'atributos': atributos, 'formato': formato,
            'prompt': '\n'.join(partes), 'nota': j['nota']}


def cita_valida(cita, toks):
    c = cargar('juez')['cita']
    if not isinstance(cita, str):
        return False
    t = tokens(cita)
    if not t or len(t) > c['max_palabras']:
        return False
    if len(t) < c['min_palabras'] and not (len(t) == 1 and len(t[0]) >= c['min_letras_una']):
        return False
    return buscar_secuencia(toks, t) >= 0


def _citas(valor, toks, maximo):
    if not isinstance(valor, list):
        return [], 0
    buenas, malas = [], 0
    for cita in valor[:maximo]:
        if cita_valida(cita, toks):
            if cita.strip() not in buenas:
                buenas.append(cita.strip())
        else:
            malas += 1
    return buenas, malas


def verificar(pieza, veredicto):
    if not isinstance(veredicto, dict):
        raise VerdugoError('veredicto debe ser un objeto JSON')
    base, pieza = _normal(pieza)
    j, reglas = cargar('juez'), _reglas()
    toks = tokens(texto_pieza(pieza))
    maximo, max_razon = j['cita']['max_citas'], j['cita']['max_razon']
    entradas, ignoradas = {}, 0
    lista = veredicto.get('reglas')
    for item in (lista if isinstance(lista, list) else [])[:60]:
        if (not isinstance(item, dict) or not isinstance(item.get('id'), str) or item['id'] in entradas
                or item['id'] not in j['preguntas'] or item.get('estado') not in SEMANTICOS):
            ignoradas += 1
            continue
        entradas[item['id']] = item
    promesas, promesas_malas = [], 0
    crudas = veredicto.get('promesas')
    for p in (crudas if isinstance(crudas, list) else [])[:10]:
        cita = p.get('cita') if isinstance(p, dict) else None
        if cita_valida(cita, toks):
            if cita.strip() not in promesas:
                promesas.append(cita.strip())
        else:
            promesas_malas += 1
    aceptadas = rechazadas = 0
    revisiones, desacuerdos = [], []
    for r in base['revisiones']:
        item = dict(r)
        item['lexico'] = r['estado']
        item['fuente'] = 'codigo'
        item['citas'] = []
        if r['id'] == 'sin-promesas':
            if promesas:
                item['estado'] = 'alerta'
                item['citas'] = promesas[:maximo]
                if r['estado'] != 'alerta':
                    item['mensaje'] = j['mensajes']['promesa-modelo']
                    item['fuente'] = 'modelo'
        elif r['id'] in j['preguntas'] and r['estado'] != 'sin-dato':
            v = entradas.get(r['id'])
            item['fuente'] = 'lexico'
            if v is None:
                item['rechazo'] = j['mensajes']['sin-juicio']
            else:
                citas, _ = _citas(v.get('citas'), toks, maximo)
                razon = v.get('razon')
                if isinstance(razon, str) and razon.strip():
                    item['razon'] = razon.strip()[:max_razon]
                if v['estado'] == 'falta' or citas:
                    item['estado'] = v['estado']
                    item['citas'] = citas if v['estado'] != 'falta' else []
                    item['mensaje'] = reglas[r['id']]['mensajes'][v['estado']]
                    item['fuente'] = 'modelo'
                    aceptadas += 1
                else:
                    item['rechazo'] = j['mensajes']['sin-cita']
                    rechazadas += 1
        if item['estado'] != item['lexico']:
            desacuerdos.append(r['id'])
        revisiones.append(item)
    resumen = {e: 0 for e in cargar('reglas')['estados']}
    for item in revisiones:
        resumen[item['estado']] += 1
    resumen['aplicables'] = sum(resumen[e] for e in CONTABLES)
    prioridades = [x['id'] for e in ORDEN for x in revisiones if x['estado'] == e][:3]
    atributos = {}
    crudos = veredicto.get('atributos')
    if isinstance(crudos, dict) and pieza['canal'] != 'busqueda':
        for d, info in j['atributos'].items():
            if info['auto'] and isinstance(crudos.get(d), str) and crudos[d] in info['valores']:
                atributos[d] = crudos[d]
    salida = dict(base)
    salida.update({'modo': 'juez', 'revisiones': revisiones, 'resumen': resumen, 'prioridades': prioridades,
                   'atributos': atributos, 'nota': j['nota'],
                   'verificacion': {'aceptadas': aceptadas, 'rechazadas': rechazadas, 'ignoradas': ignoradas,
                                    'promesas': len(promesas), 'promesas_rechazadas': promesas_malas,
                                    'desacuerdos': desacuerdos}})
    return salida
