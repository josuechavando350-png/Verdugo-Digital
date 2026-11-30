"""Modo Nicho: de «giro + zona» a la lista de competidores con sitio propio.

La búsqueda usa la biblioteca opcional `ddgs` (MIT). Sin ella no se inventan
resultados: se devuelve error y el operador puede pasar su propia lista con
`--dominios`. Directorios, redes sociales y portales se descartan porque no son
el sitio del competidor.
"""
from urllib.parse import urlsplit

from ..common import VerdugoError, text
from .dominios import dominio_base, normalizar_url

MAX_TOP = 10
DIRECTORIOS = frozenset({
    'google.com', 'google.com.mx', 'goo.gl', 'facebook.com', 'instagram.com', 'tiktok.com', 'x.com',
    'twitter.com', 'linkedin.com', 'youtube.com', 'pinterest.com', 'wikipedia.org', 'whatsapp.com',
    'doctoralia.com.mx', 'doctoralia.com', 'topdoctors.mx', 'seccionamarilla.com.mx', 'yelp.com',
    'yelp.com.mx', 'tripadvisor.com', 'tripadvisor.com.mx', 'foursquare.com', 'cylex.com.mx',
    'infobel.com', 'hotfrog.com.mx', 'paginasamarillas.com.mx', 'mercadolibre.com.mx', 'amazon.com.mx',
    'amazon.com', 'glassdoor.com', 'glassdoor.com.mx', 'indeed.com', 'occ.com.mx', 'computrabajo.com.mx',
    'abogado.com.mx', 'abogados.com.mx', 'vivanuncios.com.mx', 'inmuebles24.com', 'lamudi.com.mx',
    'segundamano.mx', 'reddit.com', 'quora.com', 'medium.com', 'blogspot.com', 'wordpress.com',
    'wixsite.com', 'gob.mx', 'scjn.gob.mx', 'apple.com', 'waze.com', 'bing.com', 'duckduckgo.com',
    'yahoo.com', 'msn.com', 'eluniversal.com.mx', 'milenio.com', 'elfinanciero.com.mx', 'infobae.com',
    'expansion.mx', 'forbes.com.mx', 'excelsior.com.mx', 'sinembargo.mx', 'ubereats.com', 'rappi.com.mx',
    'didi-food.com', 'opentable.com', 'opentable.com.mx', 'booking.com', 'airbnb.mx', 'airbnb.com',
    'canva.site', 'linktr.ee', 'beacons.ai', 'ebay.com', 'trustpilot.com', 'clutch.co', 'goodfirms.co',
})


def consultas(giro, zona):
    giro, zona = text(giro, 120).strip(), text(zona, 120).strip()
    return ['%s %s' % (giro, zona), '%s en %s' % (giro, zona), 'mejor %s %s' % (giro, zona),
            '%s %s precio' % (giro, zona), '%s cerca de %s' % (giro, zona)]


def _buscador_ddgs():
    try:
        from ddgs import DDGS
    except ImportError:
        raise VerdugoError('El Modo Nicho necesita la biblioteca opcional ddgs (pip install ddgs) '
                           'o una lista propia con --dominios') from None

    def buscar(consulta, maximo):
        return DDGS().text(consulta, region='mx-es', safesearch='moderate', max_results=maximo)
    return buscar


def es_directorio(dominio):
    return dominio in DIRECTORIOS or dominio.endswith(('.gob.mx', '.gov', '.edu.mx', '.edu'))


def candidatos(resultados, excluir=()):
    """Agrupa resultados por dominio registrable y descarta directorios y el propio cliente."""
    excluir = {dominio_base(urlsplit(normalizar_url(e)).hostname) for e in excluir if e}
    tabla = {}
    for posicion, fila in resultados:
        href = (fila.get('href') or fila.get('url') or '').strip()
        try:
            url = normalizar_url(href)
        except VerdugoError:
            continue
        dominio = dominio_base(urlsplit(url).hostname)
        if es_directorio(dominio) or dominio in excluir:
            continue
        dato = tabla.setdefault(dominio, {'dominio': dominio, 'url': 'https://%s/' % urlsplit(url).hostname,
                                          'titulo': (fila.get('title') or '')[:150], 'apariciones': 0,
                                          'mejor_posicion': posicion})
        dato['apariciones'] += 1
        dato['mejor_posicion'] = min(dato['mejor_posicion'], posicion)
    return sorted(tabla.values(), key=lambda d: (-d['apariciones'], d['mejor_posicion'], d['dominio']))


def buscar(giro, zona, excluir=(), buscador=None, por_consulta=15):
    buscador = buscador or _buscador_ddgs()
    resultados, errores = [], []
    for consulta in consultas(giro, zona):
        try:
            filas = buscador(consulta, por_consulta) or []
        except VerdugoError:
            raise
        except Exception as exc:  # la biblioteca de búsqueda puede fallar por límites del buscador
            errores.append({'consulta': consulta, 'error': type(exc).__name__})
            continue
        resultados.extend((posicion, fila) for posicion, fila in enumerate(filas[:por_consulta], 1)
                          if isinstance(fila, dict))
    if not resultados and errores:
        raise VerdugoError('La búsqueda no devolvió resultados (%d consultas fallaron). '
                           'Usa --dominios con tu propia lista.' % len(errores))
    return {'consultas': consultas(giro, zona), 'candidatos': candidatos(resultados, excluir), 'errores': errores}


def leer_lista(ruta):
    """Lista propia del operador: un dominio o URL por línea; # para comentarios."""
    from pathlib import Path
    archivo = Path(ruta).expanduser()
    if not archivo.is_file() or archivo.stat().st_size > 65536:
        raise VerdugoError('La lista de dominios debe ser un archivo de texto de hasta 64 KiB')
    filas = []
    for linea in archivo.read_text(encoding='utf-8').splitlines():
        linea = linea.split('#', 1)[0].strip()
        if linea:
            filas.append({'href': linea, 'title': ''})
    if not filas:
        raise VerdugoError('La lista de dominios está vacía')
    return [(1, fila) for fila in filas]
