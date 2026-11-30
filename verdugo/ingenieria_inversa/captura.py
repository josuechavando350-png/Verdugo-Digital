"""Captura de páginas públicas: GET, DNS fijado, robots.txt y presupuesto acotado.

Reglas fijas (no se cambian desde parámetros):
- Solo http/https, puertos 80/443, sin credenciales en la URL.
- DNS fijado por conexión e IP pública obligatoria (reutiliza `transport.resolve`).
- robots.txt se respeta; si no se puede leer por error del servidor, no se captura.
- Redirecciones solo dentro del mismo dominio registrable, hasta 4 saltos.
- Respuesta de hasta 1 MiB (2 MiB descomprimida), solo HTML, sin ejecutar JavaScript.
- Pausa entre peticiones al mismo host y máximo de páginas por sitio.
"""
import codecs
import http.client
import re
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import zlib

from ..common import VerdugoError
from ..transport import PinnedHTTP, TransportError, resolve
from . import lectura
from .dominios import host_de, mismo_sitio, normalizar_url

AGENTE = 'VerdugoDigital-IngenieriaInversa/0.1 (+analisis de sitios publicos; respeta robots.txt)'
MAX_CUERPO = 1024 * 1024
MAX_DESCOMPRIMIDO = 2 * 1024 * 1024
MAX_REDIRECCIONES = 4
MAX_PAGINAS = 15
REDIRECCIONES = {301, 302, 303, 307, 308}
CABECERAS = ('server', 'x-powered-by', 'content-type', 'cf-ray', 'x-vercel-id', 'x-nf-request-id',
             'x-wix-request-id', 'x-shopify-stage', 'x-litespeed-cache', 'x-cache', 'via',
             'strict-transport-security', 'content-security-policy', 'x-frame-options', 'x-generator')
EXTENSIONES = re.compile(r'\.(pdf|jpe?g|png|gif|svg|webp|avif|ico|zip|rar|docx?|xlsx?|pptx?|mp[34]|'
                         r'mov|avi|wav|css|js|json|xml|txt|ics)$', re.I)
RUTAS_FUERA = re.compile(r'/(wp-admin|wp-login|login|signin|registr|cart|carrito|checkout|account|'
                         r'cuenta|feed|tag|etiqueta|author|autor|wp-json|cdn-cgi)(/|$|\?)', re.I)
PRIORIDAD = [
    (3, re.compile(r'servicio|areas?-de|practica|especialidad|tratamiento|soluciones|productos?', re.I)),
    (3, re.compile(r'precio|tarifa|costo|plan(es)?\b|paquete|cotiza', re.I)),
    (2, re.compile(r'nosotros|acerca|quienes|qui[eé]nes|equipo|about|firma|despacho|historia', re.I)),
    (2, re.compile(r'contact', re.I)),
    (2, re.compile(r'testimonio|opinion|rese[nñ]a|casos|clientes|exito|éxito', re.I)),
    (1, re.compile(r'blog|articulo|art[ií]culos|noticias|recursos', re.I)),
    (1, re.compile(r'faq|preguntas', re.I)),
]


class CapturaError(VerdugoError):
    pass


def _descomprimir(cuerpo, codificacion):
    if codificacion in ('', 'identity'):
        return cuerpo
    if codificacion not in ('gzip', 'x-gzip', 'deflate'):
        raise CapturaError('Codificación de respuesta no soportada: %s' % codificacion[:20])
    descompresor = zlib.decompressobj(32 + zlib.MAX_WBITS)  # gzip o zlib, detección automática
    try:
        salida = descompresor.decompress(cuerpo, MAX_DESCOMPRIMIDO + 1)
    except zlib.error:
        raise CapturaError('Respuesta comprimida inválida') from None
    if len(salida) > MAX_DESCOMPRIMIDO or descompresor.unconsumed_tail:
        raise CapturaError('La página descomprimida excede 2 MiB')
    return salida


def http_get(url, timeout=10):
    """Una sola petición GET con DNS fijado e IP pública. No sigue redirecciones."""
    partes = urlsplit(url)
    https = partes.scheme == 'https'
    puerto = partes.port or (443 if https else 80)
    conexion = None
    inicio = time.monotonic()
    try:
        direccion = resolve(partes.hostname, puerto)
        conexion = PinnedHTTP(partes.hostname, puerto, direccion, https, timeout)
        ruta = (partes.path or '/') + ('?' + partes.query if partes.query else '')
        conexion.request('GET', ruta, headers={
            'User-Agent': AGENTE, 'Accept-Language': 'es-MX,es;q=0.9',
            'Accept': 'text/html,application/xhtml+xml;q=0.9,text/plain;q=0.8,*/*;q=0.5',
            'Accept-Encoding': 'gzip, deflate'})
        respuesta = conexion.getresponse()
        cuerpo = respuesta.read(MAX_CUERPO + 1)
        if len(cuerpo) > MAX_CUERPO:
            raise CapturaError('La página excede 1 MiB')
        cabeceras = {k.lower(): v for k, v in respuesta.getheaders()}
        cuerpo = _descomprimir(cuerpo, cabeceras.get('content-encoding', '').strip().lower())
        return {'status': respuesta.status, 'headers': cabeceras, 'body': cuerpo,
                'ms': int((time.monotonic() - inicio) * 1000)}
    except (CapturaError, TransportError):
        raise
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise CapturaError('No se pudo leer la página (%s)' % type(exc).__name__) from None
    finally:
        if conexion is not None:
            conexion.close()


def decodificar(cuerpo, tipo):
    charset = None
    m = re.search(r'charset=["\']?([\w.:-]+)', tipo or '', re.I)
    if m:
        charset = m.group(1)
    else:
        m = re.search(rb'<meta[^>]{0,200}charset=["\']?([\w.:-]+)', cuerpo[:4096], re.I)
        if m:
            charset = m.group(1).decode('ascii', 'ignore')
    try:
        codecs.lookup(charset or 'utf-8')
    except LookupError:
        charset = None
    return cuerpo.decode(charset or 'utf-8', 'replace')


class Navegador:
    """Lector cortés de un conjunto acotado de sitios. Las pruebas inyectan `http`."""

    def __init__(self, http=http_get, pausa=1.0, timeout=10, reloj=time.monotonic, dormir=time.sleep,
                 renderizador=None):
        self.http, self.pausa, self.timeout = http, pausa, timeout
        self.renderizador = renderizador
        self.reloj, self.dormir = reloj, dormir
        self._ultimo = {}
        self._robots = {}
        self.peticiones = 0

    def _esperar(self, host):
        previo = self._ultimo.get(host)
        if previo is not None:
            falta = self.pausa - (self.reloj() - previo)
            if falta > 0:
                self.dormir(falta)
        self._ultimo[host] = self.reloj()

    def _get(self, url):
        """GET siguiendo redirecciones solo dentro del mismo sitio."""
        origen, cadena = url, []
        for _ in range(MAX_REDIRECCIONES + 1):
            self._esperar(host_de(url))
            self.peticiones += 1
            respuesta = self.http(url, self.timeout)
            if respuesta['status'] in REDIRECCIONES:
                destino = (respuesta['headers'].get('location') or '').strip()
                if not destino:
                    raise CapturaError('Redirección sin destino')
                destino = normalizar_url(urljoin(url, destino))
                if not mismo_sitio(origen, destino):
                    error = CapturaError('Redirección a otro dominio bloqueada (%s): usa ese dominio '
                                         'directamente si es el mismo negocio' % host_de(destino))
                    error.destino = destino
                    raise error
                cadena.append(destino)
                url = destino
                continue
            return dict(respuesta, url=url, redirecciones=cadena)
        raise CapturaError('Demasiadas redirecciones')

    def robots(self, url):
        partes = urlsplit(url)
        origen = '%s://%s' % (partes.scheme, partes.netloc)
        if origen in self._robots:
            return self._robots[origen]
        parser = RobotFileParser()
        try:
            respuesta = self._get(origen + '/robots.txt')
            if respuesta['status'] == 200:
                parser.parse(respuesta['body'][:512 * 1024].decode('utf-8', 'replace').splitlines())
                estado = {'estado': 'leido', 'sitemaps': (parser.site_maps() or [])[:10]}
            elif 400 <= respuesta['status'] < 500:
                parser.parse([])
                parser.allow_all = True
                estado = {'estado': 'sin_robots', 'sitemaps': []}
            else:
                parser.disallow_all = True
                estado = {'estado': 'error_servidor', 'sitemaps': []}
        except (CapturaError, TransportError, VerdugoError) as exc:
            parser.disallow_all = True
            estado = {'estado': 'inaccesible', 'detalle': str(exc)[:200], 'sitemaps': []}
        self._robots[origen] = (parser, estado)
        return parser, estado

    def permitido(self, url):
        parser, _ = self.robots(url)
        return parser.can_fetch(AGENTE, url)

    def pagina(self, url):
        url = normalizar_url(url)
        if not self.permitido(url):
            return {'url': url, 'omitida': 'robots.txt no permite esta ruta'}
        respuesta = self._get(url)
        if respuesta['status'] != 200:
            raise CapturaError('HTTP %s' % respuesta['status'])
        if respuesta['url'] != url and not self.permitido(respuesta['url']):
            return {'url': respuesta['url'], 'omitida': 'robots.txt no permite esta ruta'}
        tipo = respuesta['headers'].get('content-type', '').lower()
        if tipo and 'html' not in tipo:
            raise CapturaError('No es una página HTML (%s)' % tipo.split(';')[0][:60])
        resultado = {'url': respuesta['url'], 'status': 200, 'ms': respuesta['ms'], 'bytes': len(respuesta['body']),
                     'redirecciones': respuesta['redirecciones'],
                     'cabeceras': {k: str(respuesta['headers'][k])[:200] for k in CABECERAS if k in respuesta['headers']},
                     'html': decodificar(respuesta['body'], tipo), 'renderizada': False}
        if self.renderizador is not None:
            # Misma URL ya permitida por robots.txt; el navegador solo lee el DOM final.
            self._esperar(host_de(respuesta['url']))
            try:
                _, resultado['html'] = self.renderizador.html(respuesta['url'])
                resultado['renderizada'] = True
            except VerdugoError as exc:
                resultado['render_error'] = str(exc)[:200]
        return resultado

    def existe(self, url):
        """Comprueba si un recurso del mismo sitio responde 200 (p. ej. sitemap.xml)."""
        try:
            url = normalizar_url(url)
            if not self.permitido(url):
                return False
            return self._get(url)['status'] == 200
        except (CapturaError, TransportError, VerdugoError):
            return False


def elegir_internas(documento, base, cantidad):
    """Páginas internas más útiles para la radiografía: servicios, precios, nosotros, contacto…"""
    vistas, candidatas = {urlsplit(base).path.rstrip('/') or '/'}, []
    for orden, enlace in enumerate(documento['enlaces']):
        if not lectura.es_interno(enlace, base):
            continue
        try:
            url = normalizar_url(enlace['href'])
        except VerdugoError:
            continue
        partes = urlsplit(url)
        ruta = partes.path.rstrip('/') or '/'
        if ruta in vistas or EXTENSIONES.search(partes.path) or RUTAS_FUERA.search(partes.path):
            continue
        vistas.add(ruta)
        clave = '%s %s' % (ruta, enlace.get('texto') or '')
        puntos = max([peso for peso, patron in PRIORIDAD if patron.search(clave)] or [0])
        candidatas.append((-puntos, orden, url.split('?')[0] if partes.query else url))
    return [url for _, _, url in sorted(candidatas)[:max(0, cantidad)]]


def capturar_sitio(navegador, url, max_paginas=6):
    if type(max_paginas) is not int or not 1 <= max_paginas <= MAX_PAGINAS:
        raise VerdugoError('El presupuesto de páginas por sitio va de 1 a %d' % MAX_PAGINAS)
    inicio = normalizar_url(url)
    resultado = {'solicitada': inicio, 'paginas': [], 'omitidas': [], 'errores': [],
                 'robots': None, 'sitemap': False}
    try:
        portada = navegador.pagina(inicio)
    except (CapturaError, TransportError, VerdugoError) as exc:
        resultado['errores'].append({'url': inicio, 'error': str(exc)[:200]})
        if getattr(exc, 'destino', None):
            resultado['redirige_a'] = exc.destino
        return resultado
    if 'omitida' in portada:
        resultado['omitidas'].append(portada)
        resultado['robots'] = navegador.robots(inicio)[1]
        return resultado
    resultado['paginas'].append(portada)
    documento = lectura.leer(portada['html'], portada['url'])
    restantes = max_paginas - 1
    for url_interna in elegir_internas(documento, portada['url'], 40):
        if restantes <= 0:
            break
        if not navegador.permitido(url_interna):
            resultado['omitidas'].append({'url': url_interna, 'omitida': 'robots.txt no permite esta ruta'})
            continue
        restantes -= 1
        try:
            pagina = navegador.pagina(url_interna)
        except (CapturaError, TransportError, VerdugoError) as exc:
            resultado['errores'].append({'url': url_interna, 'error': str(exc)[:200]})
            continue
        (resultado['omitidas'] if 'omitida' in pagina else resultado['paginas']).append(pagina)
    _, robots = navegador.robots(portada['url'])
    resultado['robots'] = robots
    sitemaps = [s for s in robots.get('sitemaps', []) if mismo_sitio(s, portada['url'])]
    raiz = '%s://%s' % (urlsplit(portada['url']).scheme, urlsplit(portada['url']).netloc)
    resultado['sitemap'] = navegador.existe(sitemaps[0] if sitemaps else raiz + '/sitemap.xml')
    return resultado
