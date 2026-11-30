"""Demanda real del nicho: CSV exportado del Planificador de palabras clave de Google Ads.

Sin credenciales ni API: el operador exporta las ideas (por ejemplo, «Empezar con un
sitio web» con el dominio del competidor) y el radar cruza cada palabra con lo que
dice cada sitio. Acepta la exportación en inglés o español, UTF-16 con tabuladores
o UTF-8 con comas. Los volúmenes por rango («1 K – 10 K») se conservan como rango.
"""
import csv
import io
from pathlib import Path
import re
import unicodedata

from ..common import VerdugoError

MAX_BYTES = 5 * 1024 * 1024
COL_PALABRA = ('keyword', 'palabra clave', 'palabras clave')
COL_VOLUMEN = ('avg. monthly searches', 'promedio de busquedas mensuales', 'busquedas mensuales promedio',
               'promedio de busquedas mensuales (intervalo)')
COL_COMPETENCIA = ('competition', 'competencia')
COL_PUJA_BAJA = ('top of page bid (low range)', 'puja en la parte superior de la pagina (intervalo bajo)',
                 'oferta por la parte superior de la pagina (intervalo bajo)')
COL_PUJA_ALTA = ('top of page bid (high range)', 'puja en la parte superior de la pagina (intervalo alto)',
                 'oferta por la parte superior de la pagina (intervalo alto)')
VACIAS = {'de', 'la', 'el', 'en', 'y', 'a', 'los', 'las', 'del', 'para', 'por', 'con', 'un', 'una', 'que', 'mas'}


def _normal(texto):
    texto = unicodedata.normalize('NFKD', (texto or '').strip().lower())
    return ''.join(c for c in texto if not unicodedata.combining(c))


def _numero(texto):
    texto = _normal(texto).replace(' ', '').replace(' ', '')
    m = re.fullmatch(r'([\d.,]+)(k|m|mil)?', texto)
    if not m:
        return None
    base = m.group(1)
    if m.group(2):
        base = base.replace(',', '.')
        valor = float(base) if base.count('.') <= 1 else float(base.replace('.', ''))
        return int(valor * (1_000_000 if m.group(2) == 'm' else 1000))
    return int(re.sub(r'[.,]', '', base)) if re.fullmatch(r'\d{1,3}([.,]\d{3})*|\d+', base) else None


def volumen(texto):
    """'1,300' → (1300, 1300); '1K – 10K' → (1000, 10000); vacío → (None, None)."""
    texto = (texto or '').strip()
    partes = re.split(r'\s*[–—-]\s*', texto) if re.search(r'\d\s*[a-zA-Z]*\s*[–—-]\s*\d', texto) else [texto]
    numeros = [_numero(p) for p in partes]
    if not numeros or any(n is None for n in numeros):
        return None, None
    return min(numeros), max(numeros)


def _decodificar(crudo):
    if crudo.startswith((b'\xff\xfe', b'\xfe\xff')):
        return crudo.decode('utf-16')
    if crudo[:200].count(b'\x00') > 20:
        return crudo.decode('utf-16-le', 'replace')
    return crudo.decode('utf-8-sig', 'replace')


def _columna(cabecera, nombres):
    for i, celda in enumerate(cabecera):
        if _normal(celda) in nombres:
            return i
    return None


def leer_planificador(ruta):
    archivo = Path(ruta).expanduser()
    if not archivo.is_file() or archivo.stat().st_size > MAX_BYTES:
        raise VerdugoError('El CSV del Planificador debe ser un archivo de hasta 5 MiB')
    texto = _decodificar(archivo.read_bytes())
    lineas = texto.splitlines()
    separador = '\t' if sum(l.count('\t') for l in lineas[:10]) > sum(l.count(',') for l in lineas[:10]) / 3 else ','
    filas = list(csv.reader(io.StringIO('\n'.join(lineas)), delimiter=separador))
    for indice, fila in enumerate(filas[:15]):
        i_palabra, i_volumen = _columna(fila, COL_PALABRA), _columna(fila, COL_VOLUMEN)
        if i_palabra is not None and i_volumen is not None:
            break
    else:
        raise VerdugoError('No encontré las columnas «Palabra clave» y «Promedio de búsquedas mensuales»')
    cabecera = filas[indice]
    i_comp, i_baja, i_alta = (_columna(cabecera, COL_COMPETENCIA), _columna(cabecera, COL_PUJA_BAJA),
                              _columna(cabecera, COL_PUJA_ALTA))
    salida, vistas = [], set()
    for fila in filas[indice + 1:]:
        if len(fila) <= max(i_palabra, i_volumen) or not fila[i_palabra].strip():
            continue
        palabra = fila[i_palabra].strip()[:120]
        if _normal(palabra) in vistas:
            continue
        vistas.add(_normal(palabra))
        bajo, alto = volumen(fila[i_volumen])

        def celda(i):
            return fila[i].strip()[:40] if i is not None and i < len(fila) else ''
        salida.append({'palabra': palabra, 'volumen_min': bajo, 'volumen_max': alto,
                       'volumen_texto': fila[i_volumen].strip()[:30], 'competencia': celda(i_comp),
                       'puja_baja': celda(i_baja), 'puja_alta': celda(i_alta)})
        if len(salida) >= 5000:
            break
    if not salida:
        raise VerdugoError('El CSV del Planificador no trae palabras clave')
    salida.sort(key=lambda p: (-(p['volumen_max'] or -1), p['palabra']))
    return salida


def _menciona(vocabulario, palabra):
    claves = [w for w in re.findall(r'[a-z]+', _normal(palabra)) if w not in VACIAS and len(w) > 2]
    return bool(claves) and all(w in vocabulario for w in claves)


def cruzar(palabras, cliente, competidores, maximo=40):
    """Cada palabra con volumen: ¿la menciona el cliente? ¿qué competidores sí?"""
    leidos = [p for p in competidores if p['capturado'] and p.get('_vocabulario')]
    vocab_cliente = cliente.get('_vocabulario') if cliente and cliente['capturado'] else None
    filas = []
    for p in palabras[:maximo]:
        quienes = [c['etiqueta'] for c in leidos if _menciona(c['_vocabulario'], p['palabra'])]
        filas.append(dict(p, cliente=_menciona(vocab_cliente, p['palabra']) if vocab_cliente else None,
                          competidores=quienes))
    huecos = [f for f in filas if f['cliente'] is False and f['competidores']]
    return {'palabras': filas, 'huecos': huecos[:15], 'total_importadas': len(palabras)}
