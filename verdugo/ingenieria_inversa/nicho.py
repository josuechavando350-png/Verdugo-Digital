"""Modo Nicho: de «giro + zona» a la lista de competidores con sitio propio.

La búsqueda usa la biblioteca opcional `ddgs` (MIT). Sin ella no se inventan
resultados: se devuelve error y el operador puede pasar su propia lista con
`--dominios`. Directorios, redes sociales y portales se descartan porque no son
el sitio del competidor.
"""
import re
import time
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
    # Vistos en corridas reales: listas «top 10», guías de ciudad y plataformas que conectan con profesionales.
    'legalrank.mx', 'topabogadoscdmx.com', 'cdmx10.com.mx', 'profi.mx', 'cdmxelige.com.mx',
    'cuantomecuesta.com', 'cronoshare.com.mx', 'legaltica.com', 'houzz.com', 'houzz.com.mx', 'habitissimo.com.mx',
    'homify.com.mx', 'archdaily.mx', 'archdaily.com', 'arquine.com', 'designboom.com', 'dezeen.com',
    'admagazine.com', 'architecturaldigest.com', 'admexico.mx', 'chilango.com', 'timeoutmexico.mx',
    'lexlatin.com', 'chambers.com', 'legal500.com', 'leadersleague.com', 'bestlawyers.com',
    'mejoresabogadosmexico.com', 'lawzana.com', 'mejoresmexico.net', 'mejoresmexico.com', 'archeyes.com',
    'architizer.com', 'behance.net', 'dribbble.com', 'findglocal.com', 'arquimex.org', 'cylex.mx', 'cybo.com',
})
# La búsqueda es de México (región mx-es): los dominios de otros países no son la competencia local.
PAISES_FUERA = ('ar', 'es', 'cl', 'pe', 'uy', 'py', 'bo', 'ec', 've', 'gt', 'hn', 'sv', 'ni', 'cr', 'pa',
                'do', 'cu', 'br', 'pt', 'uk', 'fr', 'it', 'de', 'ca', 'au')


def es_extranjero(dominio):
    partes = dominio.lower().rsplit('.', 2)
    return partes[-1] in PAISES_FUERA or (len(partes) > 2 and partes[-2] == 'com' and partes[-1] == 'co')
DOMINIO_LISTA = re.compile(r'^(top\d*|los-?mejores|las-?mejores|mejores|ranking|directorio|guia)', re.I)
TITULAR_TOP = re.compile(r'\b(los|las)\s+\d+\s+mejores\b|\btop\s*\d+\b', re.I)
TITULO_DIRECTORIO = re.compile(r'\btop\s*\d+\b|\blos\s+\d+\s+mejores\b|\blas\s+\d+\s+mejores\b|'
                               r'\b(los|las)\s+mejores\s+\w+\s+(en|de)\b|\bdirectorio\b|\branking\b|'
                               r'cu[aá]nto (me )?cuesta|\bencuentra\s+(a\s+)?(los|las|tu|un|una)\b|\blo mejor de\b|'
                               r'plataforma (para|que)|\bcompara(dor|tiva)?\b', re.I)
TEXTO_PLATAFORMA = re.compile(
    r'¿\s*eres\s+(un\s+)?(abogad|arquitect|m[eé]dic|doctor|dentista|profesional|especialista|due[nñ]o|'
    r'proveedor|negocio)|haz crecer tu (despacho|negocio|consultorio|estudio)|publica (tu|una) solicitud|'
    r'registra tu (negocio|despacho|empresa|consultorio)|agrega tu negocio|tu negocio en\s+\w+|'
    r'para especialistas|para profesionales|compara (precios|opiniones|perfiles|presupuestos)|'
    r'recibe (varias|hasta \d+) cotizaciones|perfil(es)? verificad|plataforma (para|que) (encontrar|conecta)|'
    r'encuentra (a )?(los|las|tu|un|una) (mejor|especialista|profesional|abogad|arquitect|experto)|'
    r'los mejores (negocios|lugares|restaurantes|despachos|abogados|arquitectos|estudios)|'
    r'gu[ií]as? (de la ciudad|locales|por categor)|recorre la ciudad', re.I)
ENCABEZADO_NUMERADO = re.compile(r'^\s*#?\d{1,2}\s*[.)\-–]\s+\S')


# Para ciudades grandes, unas zonas con mucha oferta de servicios profesionales dan más candidatos.
SUBZONAS = {'cdmx': ('Polanco', 'Benito Juárez', 'Coyoacán', 'Del Valle'),
            'ciudad de méxico': ('Polanco', 'Benito Juárez', 'Coyoacán', 'Del Valle'),
            'guadalajara': ('Zapopan', 'Providencia'), 'monterrey': ('San Pedro Garza García', 'Valle Oriente')}
ZONAS_EQUIVALENTES = {'cdmx': 'Ciudad de México', 'ciudad de méxico': 'CDMX', 'ciudad de mexico': 'CDMX',
                      'gdl': 'Guadalajara', 'guadalajara': 'GDL', 'mty': 'Monterrey', 'monterrey': 'MTY',
                      'edomex': 'Estado de México', 'estado de méxico': 'Edomex'}
# Motores que ddgs (MIT) sabe consultar. Si uno falla o limita, se intenta el siguiente.
MOTORES = ('auto', 'duckduckgo', 'bing', 'brave', 'yahoo', 'mojeek')
INTENTOS = len(MOTORES)


def consultas(giro, zona):
    giro, zona = text(giro, 120).strip(), text(zona, 120).strip()
    otra = ZONAS_EQUIVALENTES.get(zona.lower())
    lista = ['%s %s' % (giro, zona), '%s en %s' % (giro, zona), 'despacho de %s %s' % (giro, zona),
             'mejor %s %s' % (giro, zona), '%s %s precio' % (giro, zona), '%s %s contacto' % (giro, zona),
             '%s cerca de %s' % (giro, zona)]
    if otra:
        lista.insert(1, '%s %s' % (giro, otra))
    # La subzona va con la zona: «Santa Fe» o «Del Valle» solos también son lugares de otros países.
    lista += ['%s %s %s' % (giro, sub, zona) for sub in SUBZONAS.get(zona.lower(), ())]
    return lista


def _buscador_ddgs(dormir=time.sleep):
    try:
        from ddgs import DDGS
    except ImportError:
        raise VerdugoError('El Modo Nicho necesita la biblioteca opcional ddgs (pip install ddgs) '
                           'o una lista propia con --dominios') from None

    def buscar(consulta, maximo):
        """Hasta INTENTOS motores distintos, con pausa creciente; el error final se reporta."""
        ultimo = None
        for intento, motor in enumerate(MOTORES[:INTENTOS]):
            if intento:
                dormir(min(2 * intento, 6))
            try:
                filas = DDGS().text(consulta, region='mx-es', safesearch='moderate', max_results=maximo,
                                    backend=motor)
            except Exception as exc:  # límites o fallas del motor: probar con otro
                ultimo = exc
                continue
            if filas:
                return filas
        if ultimo is not None:
            raise ultimo
        return []
    return buscar


def es_directorio(dominio):
    return dominio in DIRECTORIOS or dominio.endswith(('.gob.mx', '.gov', '.edu.mx', '.edu'))


def senales_directorio(documento):
    """Lee la portada y dice si parece directorio, lista «top» o guía, en vez del sitio de un negocio.

    Devuelve la lista de razones. Se descarta con dos razones o con una lista numerada clara,
    para no tirar a un despacho que solo usa «los mejores» en su título.
    """
    razones = []
    titulo = documento.get('titulo') or ''
    if TITULO_DIRECTORIO.search(titulo):
        razones.append('título de lista o directorio: «%s»' % titulo[:80])
    m = TEXTO_PLATAFORMA.search(documento.get('texto') or '')
    if m:
        razones.append('texto de plataforma: «%s»' % m.group()[:60])
    encabezados = [e for e in documento['encabezados']['h2'] + documento['encabezados']['h3'] if e.strip()]
    numerados = [e for e in encabezados if ENCABEZADO_NUMERADO.match(e)]
    if len(numerados) >= 5:
        razones.append('lista numerada de %d negocios en los encabezados' % len(numerados))
    tops = [e for e in encabezados if TITULAR_TOP.search(e)]
    if len(tops) >= 3:
        razones.append('%d titulares tipo «Los 10 mejores…»' % len(tops))
    largos = [e for e in encabezados if len(e.split()) >= 7]
    if len(encabezados) >= 20 and len(largos) * 2 >= len(encabezados):
        razones.append('portada de revista o blog (%d titulares largos)' % len(largos))
    if (documento.get('lang') or '').lower().startswith('en'):
        razones.append('sitio en inglés')
    propio = dominio_base(urlsplit(documento.get('url') or '').hostname or '')
    if DOMINIO_LISTA.match(propio):
        razones.append('nombre de dominio de lista: %s' % propio)
    externos = set()
    for enlace in documento.get('enlaces') or []:
        host = urlsplit(enlace.get('href') or '').hostname
        if host and urlsplit(enlace['href']).scheme in ('http', 'https'):
            dominio = dominio_base(host)
            if dominio != propio and dominio not in DIRECTORIOS:
                externos.add(dominio)
    if len(externos) >= 12:
        razones.append('enlaza a %d sitios de otros negocios' % len(externos))
    fuerte = len(numerados) >= 5 or len(tops) >= 3
    return razones if (fuerte or len(razones) >= 2) else []


def candidatos(resultados, excluir=()):
    """Agrupa resultados por dominio registrable y descarta directorios y el propio cliente."""
    excluir = {dominio_base(urlsplit(normalizar_url(e)).hostname) for e in excluir if e}
    tabla = {}
    for posicion, fila, *_ in resultados:
        href = (fila.get('href') or fila.get('url') or '').strip()
        try:
            url = normalizar_url(href)
        except VerdugoError:
            continue
        dominio = dominio_base(urlsplit(url).hostname)
        if es_directorio(dominio) or es_extranjero(dominio) or dominio in excluir:
            continue
        dato = tabla.setdefault(dominio, {'dominio': dominio, 'url': 'https://%s/' % urlsplit(url).hostname,
                                          'titulo': (fila.get('title') or '')[:150], 'apariciones': 0,
                                          'mejor_posicion': posicion})
        dato['apariciones'] += 1
        dato['mejor_posicion'] = min(dato['mejor_posicion'], posicion)
    return sorted(tabla.values(), key=lambda d: (-d['apariciones'], d['mejor_posicion'], d['dominio']))


def buscar(giro, zona, excluir=(), buscador=None, por_consulta=20):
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
        resultados.extend((posicion, fila, consulta) for posicion, fila in enumerate(filas[:por_consulta], 1)
                          if isinstance(fila, dict))
    if not resultados and errores:
        raise VerdugoError('La búsqueda no devolvió resultados (%d consultas fallaron). '
                           'Usa --dominios con tu propia lista.' % len(errores))
    return {'consultas': consultas(giro, zona), 'candidatos': candidatos(resultados, excluir), 'errores': errores,
            'visibilidad': visibilidad(resultados)}


def visibilidad(resultados):
    """En cuántas búsquedas sale cada dominio y su mejor lugar, incluidos el cliente y los directorios.

    Es lo que devolvieron los buscadores que consulta ddgs con región México: sirve para comparar
    presencia entre sitios, no es la posición exacta en Google ni mide tráfico.
    """
    tabla = {}
    for posicion, fila, consulta in resultados:
        try:
            dominio = dominio_base(urlsplit(normalizar_url((fila.get('href') or fila.get('url') or '').strip())).hostname)
        except VerdugoError:
            continue
        dato = tabla.setdefault(dominio, {'consultas': {}, 'directorio': es_directorio(dominio)})
        dato['consultas'][consulta] = min(posicion, dato['consultas'].get(consulta, posicion))
    return {d: {'apariciones': len(v['consultas']), 'mejor_posicion': min(v['consultas'].values()),
                'consultas': sorted(v['consultas'], key=v['consultas'].get), 'directorio': v['directorio']}
            for d, v in tabla.items()}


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
