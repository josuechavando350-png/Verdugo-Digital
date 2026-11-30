"""Utilidades de texto compartidas por el cerebro. Cada función tiene un gemelo
en web/cerebro.js; cualquier cambio aquí debe repetirse allá (tests/test_cerebro_panel.py)."""
import math
import re
import unicodedata

_MARCAS = re.compile('[̀-ͯ]')
_TOKEN = re.compile('[a-z0-9]+')
_ESPACIOS = re.compile('[ \t\n\r ]+')
_CORTES = re.compile('[.!?…\n]+')


def normalizar(texto):
    return _MARCAS.sub('', unicodedata.normalize('NFD', texto.lower()))


def tokens(texto):
    return _TOKEN.findall(normalizar(texto))


def crudas(texto):
    return [p for p in _ESPACIOS.split(texto) if p]


def oraciones(texto):
    return [o for o in _CORTES.split(texto) if tokens(o)]


def es_numero(token):
    return bool(re.fullmatch('[0-9]+', token))


def redondear(valor, decimales):
    escala = 10 ** decimales
    return math.floor(valor * escala + 0.5) / escala


def coincidencias(patrones, toks, crudo):
    """Coincidencias distintas, en orden. '=x' busca x literal en el texto crudo,
    'dos palabras' busca la frase, 'raiz*' busca prefijo y lo demás la palabra exacta."""
    unido = ' ' + ' '.join(toks) + ' '
    bajo = crudo.lower()
    vistos = []
    for patron in patrones:
        if patron.startswith('='):
            hallado = [patron[1:]] if patron[1:] in bajo else []
        elif ' ' in patron:
            hallado = [patron] if ' ' + patron + ' ' in unido else []
        elif patron.endswith('*'):
            hallado = [t for t in toks if t.startswith(patron[:-1])]
        else:
            hallado = [patron] if patron in toks else []
        for h in hallado:
            if h not in vistos:
                vistos.append(h)
    return vistos


def buscar_secuencia(toks, parte):
    if not parte:
        return -1
    for i in range(len(toks) - len(parte) + 1):
        if toks[i:i + len(parte)] == parte:
            return i
    return -1


def porcentaje(valor):
    """Texto de un porcentaje con hasta dos decimales, igual en Python y JS."""
    centesimas = math.floor(valor * 10000 + 0.5)
    entero, resto = centesimas // 100, centesimas % 100
    if not resto:
        return str(entero)
    return (str(entero) + '.' + str(resto).zfill(2)).rstrip('0')
