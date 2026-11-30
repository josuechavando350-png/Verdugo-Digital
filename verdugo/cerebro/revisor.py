"""Revisión de una pieza contra las reglas de datos/reglas.json.
Es una lista de verificación: dice qué falta en el texto y qué ficha lo respalda.
No predice alcance, viralidad ni ventas."""
import math
from ..common import VerdugoError, fields
from .conocimiento import cargar
from .texto import buscar_secuencia, coincidencias, crudas, es_numero, oraciones, redondear, tokens

MAX_TEXTO = 20000
MAX_LINEAS = 40
CONTABLES = ('cumple', 'parcial', 'falta', 'alerta')


def _lineas(valor):
    if valor is None:
        return []
    if isinstance(valor, str):
        valor = valor.split('\n')
    if not isinstance(valor, list) or any(not isinstance(v, str) for v in valor):
        raise VerdugoError('titulos y descripciones deben ser texto o lista de textos')
    lineas = [v.strip() for v in valor if v.strip()]
    if len(lineas) > MAX_LINEAS or any(len(v) > 500 for v in lineas):
        raise VerdugoError('Demasiadas líneas o líneas demasiado largas')
    return lineas


def _hay_numero(toks, crudo):
    return any(es_numero(t) for t in toks) or '$' in crudo or '%' in crudo


def _inicio(r, c):
    primeras = c['crudas'][:r['ventana']]
    inicio = ' '.join(primeras)
    toks = tokens(inicio)
    presentes = []
    for senal in r['senales']:
        if senal == 'pregunta':
            ok = '?' in inicio or '¿' in inicio
        elif senal == 'numero':
            ok = _hay_numero(toks, inicio)
        else:
            ok = bool(coincidencias(c['lex'][senal], toks, inicio))
        if ok:
            presentes.append(c['senales'][senal])
    relleno = coincidencias(c['lex'][r['relleno']], tokens(' '.join(primeras[:6])), '') if r.get('relleno') else []
    n = len(presentes)
    if relleno:
        estado = 'parcial' if n >= 2 else 'falta'
    else:
        estado = 'cumple' if n >= 2 else 'parcial' if n == 1 else 'falta'
    return estado, presentes + ['relleno: ' + x for x in relleno], n


def _lexico(r, c):
    hallado = coincidencias(c['lex'][r['lexico']], c['toks'], c['crudo'])
    n = len(hallado)
    estado = 'cumple' if n >= r['cumple'] else 'parcial' if n >= r['parcial'] else 'falta'
    evidencia = hallado[:8]
    if r.get('contra'):
        contra = coincidencias(c['lex'][r['contra']], c['toks'], c['crudo'])
        if contra and len(contra) >= n and estado == 'cumple':
            estado = 'parcial'
        evidencia = evidencia + ['apaga: ' + x for x in contra[:4]]
    return estado, evidencia, n


def _final(r, c):
    toks = c['toks']
    al_final = coincidencias(c['lex'][r['lexico']], toks[-r['ventana']:], '')
    en_todo = coincidencias(c['lex'][r['lexico']], toks, '')
    if al_final:
        estado = 'cumple' if len(al_final) <= r['max'] else 'parcial'
    else:
        estado = 'parcial' if en_todo else 'falta'
    return estado, (al_final or en_todo)[:8], len(al_final)


def _marca(r, c):
    if not c['marca']:
        return 'sin-dato', [], None
    posicion = buscar_secuencia(c['toks'], c['marca'])
    if posicion < 0:
        return 'falta', [], None
    fraccion = redondear(posicion / max(1, len(c['toks'])), 2)
    return ('cumple' if fraccion <= r['fraccion'] else 'parcial'), [], fraccion


def _concreto(r, c):
    numeros = [t for t in c['toks'] if es_numero(t)]
    genericos = coincidencias(c['lex'][r['genericos']], c['toks'], c['crudo'])
    puntos = (1 if _hay_numero(c['toks'], c['crudo']) else 0) + (0 if genericos else 1)
    return ('falta', 'parcial', 'cumple')[puntos], ['frase de cajón: ' + g for g in genericos[:6]], len(numeros)


def _prohibido(r, c):
    hallado = coincidencias(c['lex'][r['lexico']], c['toks'], c['crudo'])
    return ('alerta' if hallado else 'cumple'), hallado[:8], len(hallado)


def _oraciones(r, c):
    cuentas = [len(tokens(o)) for o in c['oraciones']]
    media = redondear(sum(cuentas) / len(cuentas), 1) if cuentas else 0
    estado = 'cumple' if media <= r['cumple'] else 'parcial' if media <= r['parcial'] else 'falta'
    return estado, [], media


def _duracion(r, c):
    s = c['segundos']
    if r['min'] <= s <= r['max']:
        estado = 'cumple'
    elif r['min'] - r['margen'] <= s <= r['max'] + r['margen']:
        estado = 'parcial'
    else:
        estado = 'falta'
    return estado, [], s


def _longitud(r, c):
    n = len(c['toks'])
    return ('cumple' if n <= r['cumple'] else 'parcial' if n <= r['parcial'] else 'falta'), [], n


def _recordatorio(r, c):
    return 'info', [], None


def _rsa_cantidad(r, c):
    n = len(c[r['campo']])
    if n < r['minimo']:
        estado = 'falta'
    elif n > r['maximo']:
        estado = 'alerta'
    else:
        estado = 'cumple' if n >= r['recomendado'] else 'parcial'
    return estado, [], n


def _rsa_largo(r, c):
    if not c['titulos'] and not c['descripciones']:
        return 'sin-dato', [], None
    pasados = []
    for nombre, campo in (('título', 'titulos'), ('descripción', 'descripciones')):
        for i, linea in enumerate(c[campo]):
            if len(linea) > r[campo]:
                pasados.append('%s %d: %d caracteres' % (nombre, i + 1, len(linea)))
    return ('falta' if pasados else 'cumple'), pasados[:8], len(pasados)


def _rsa_variedad(r, c):
    if not c['titulos']:
        return 'sin-dato', [], None
    vistos, repetidos, primeras = [], [], {}
    for titulo in c['titulos']:
        toks = tokens(titulo)
        clave = ' '.join(toks)
        if clave in vistos:
            if titulo not in repetidos:
                repetidos.append(titulo)
        else:
            vistos.append(clave)
        if toks:
            primeras[toks[0]] = primeras.get(toks[0], 0) + 1
    if repetidos:
        return 'falta', repetidos[:8], len(repetidos)
    comun, veces = '', 0
    for palabra, cuenta in primeras.items():
        if cuenta > veces:
            comun, veces = palabra, cuenta
    total = len(c['titulos'])
    if total >= 4 and veces * 2 > total:
        return 'parcial', [comun], veces
    return 'cumple', [], veces


def _rsa_especifico(r, c):
    con_numero = sum(1 for t in c['titulos'] if _hay_numero(tokens(t), t))
    accion = coincidencias(c['lex'][r['accion']], c['toks'], '')
    genericos = coincidencias(c['lex'][r['genericos']], c['toks'], c['crudo'])
    puntos = (1 if con_numero else 0) + (1 if accion else 0) + (0 if genericos else 1)
    estado = 'cumple' if puntos == 3 else 'parcial' if puntos == 2 else 'falta'
    return estado, ['frase de cajón: ' + g for g in genericos[:6]], puntos


def _rsa_marca(r, c):
    if not c['marca']:
        return 'sin-dato', [], None
    if any(buscar_secuencia(tokens(t), c['marca']) >= 0 for t in c['titulos']):
        return 'cumple', [], None
    if any(buscar_secuencia(tokens(t), c['marca']) >= 0 for t in c['descripciones']):
        return 'parcial', [], None
    return 'falta', [], None


TIPOS = {'inicio': _inicio, 'lexico': _lexico, 'final': _final, 'marca': _marca, 'concreto': _concreto,
         'prohibido': _prohibido, 'oraciones': _oraciones, 'duracion': _duracion, 'longitud': _longitud,
         'recordatorio': _recordatorio, 'rsa_cantidad': _rsa_cantidad, 'rsa_largo': _rsa_largo,
         'rsa_variedad': _rsa_variedad, 'rsa_especifico': _rsa_especifico, 'rsa_marca': _rsa_marca}


def revisar(pieza):
    fields(pieza, ('canal',), ('texto', 'marca', 'titulos', 'descripciones'), max_bytes=65536)
    datos = cargar('reglas')
    canal = pieza['canal']
    if not isinstance(canal, str) or canal not in datos['canales']:
        raise VerdugoError('Canal desconocido; usa uno de: ' + ', '.join(datos['canales']))
    marca = pieza.get('marca') or ''
    if not isinstance(marca, str) or len(marca) > 80:
        raise VerdugoError('marca debe ser texto de hasta 80 caracteres')
    if canal == 'busqueda':
        titulos, descripciones = _lineas(pieza.get('titulos')), _lineas(pieza.get('descripciones'))
        texto = '\n'.join(titulos + descripciones)
        if not texto:
            raise VerdugoError('Escribe al menos un título o una descripción')
    else:
        titulos, descripciones = [], []
        texto = pieza.get('texto')
        if not isinstance(texto, str) or not tokens(texto) or len(texto) > MAX_TEXTO:
            raise VerdugoError('texto es obligatorio y admite hasta %d caracteres' % MAX_TEXTO)
    toks = tokens(texto)
    segundos = math.floor(len(toks) / datos['palabras_por_segundo'] + 0.5)
    contexto = {'crudo': texto, 'toks': toks, 'crudas': crudas(texto), 'oraciones': oraciones(texto),
                'marca': tokens(marca), 'titulos': titulos, 'descripciones': descripciones,
                'lex': datos['lexicos'], 'senales': datos['senales'], 'segundos': segundos}
    revisiones, resumen = [], {estado: 0 for estado in datos['estados']}
    for regla in datos['reglas']:
        if canal not in regla['canales']:
            continue
        estado, evidencia, valor = TIPOS[regla['tipo']](regla, contexto)
        item = {'id': regla['id'], 'titulo': regla['titulo'], 'estado': estado,
                'mensaje': regla['mensajes'][estado], 'evidencia': evidencia,
                'fichas': regla['fichas'], 'origen': regla['origen']}
        if valor is not None:
            item['valor'] = valor
        revisiones.append(item)
        resumen[estado] += 1
    resumen['aplicables'] = sum(resumen[e] for e in CONTABLES)
    prioridades = [r['id'] for e in ('alerta', 'falta', 'parcial') for r in revisiones if r['estado'] == e][:3]
    salida = {'canal': canal, 'canal_nombre': datos['canales'][canal], 'palabras': len(toks),
              'resumen': resumen, 'prioridades': prioridades, 'revisiones': revisiones, 'nota': datos['nota']}
    if canal != 'busqueda':
        salida['segundos'] = segundos
    return salida
