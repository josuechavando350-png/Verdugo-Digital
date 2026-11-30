"""Lectura con navegador (opcional, Playwright) para sitios que se pintan con JavaScript.

Solo se renderiza una URL que ya pasó por robots.txt y respondió 200 a la captura
normal. Reglas fijas del navegador:
- Solo peticiones GET/HEAD a hosts que resuelven a IP pública (revisión previa).
- Se bloquean imágenes, video y fuentes (no hacen falta para leer el DOM).
- Se bloquean los envíos de medición y anuncios (collect, píxeles, conversiones)
  para no contaminar los datos del competidor; los scripts de etiquetas sí cargan,
  así las etiquetas que viven dentro de Google Tag Manager aparecen en el DOM.
- Sin descargas, sin service workers y sin salir del dominio del sitio.

Límite conocido: Chromium resuelve DNS por su cuenta después de la revisión, así
que la protección contra IPs privadas es una defensa adicional, no un candado.
"""
import importlib.util
import re
from urllib.parse import urlsplit

from ..common import VerdugoError
from ..transport import TransportError, resolve
from .captura import AGENTE, MAX_DESCOMPRIMIDO
from .dominios import mismo_sitio

TIPOS_BLOQUEADOS = frozenset({'image', 'media', 'font'})
RECOLECCION = re.compile(
    r'(/g/collect|/j/collect|/collect\?|google-analytics\.com/(?:g/)?collect|facebook\.com/tr\b|'
    r'pagead/(?:viewthrough)?conversion|googleads\.g\.doubleclick\.net|ad\.doubleclick\.net|'
    r'px\.ads\.linkedin\.com|analytics\.tiktok\.com/api|clarity\.ms/collect|bat\.bing\.com/action|'
    r'hotjar\.(?:com|io)/api|stats\.g\.doubleclick\.net)', re.I)


def disponible():
    return importlib.util.find_spec('playwright') is not None


def requerir():
    if not disponible():
        raise VerdugoError('Para --render instala Playwright: pip install playwright && '
                           'python -m playwright install chromium')


class Renderizador:
    def __init__(self, timeout_ms=25000):
        requerir()
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        try:
            self._navegador = self._pw.chromium.launch(args=['--disable-dev-shm-usage'])
        except Exception as exc:
            self._pw.stop()
            raise VerdugoError('No se pudo abrir Chromium para --render (%s)' % type(exc).__name__) from None
        self.timeout = timeout_ms
        self._hosts = {}
        self.bloqueadas = 0

    def _publico(self, host):
        if host not in self._hosts:
            try:
                resolve(host, 443)
                self._hosts[host] = True
            except (TransportError, VerdugoError, OSError, ValueError):
                self._hosts[host] = False
        return self._hosts[host]

    def permitida(self, metodo, tipo, url):
        partes = urlsplit(url)
        if partes.scheme in ('data', 'blob'):
            return True
        if partes.scheme not in ('http', 'https') or metodo not in ('GET', 'HEAD'):
            return False
        if tipo in TIPOS_BLOQUEADOS or RECOLECCION.search(url):
            return False
        return self._publico(partes.hostname or '')

    def _ruta(self, ruta):
        peticion = ruta.request
        if self.permitida(peticion.method, peticion.resource_type, peticion.url):
            ruta.continue_()
        else:
            self.bloqueadas += 1
            ruta.abort()

    def html(self, url):
        contexto = self._navegador.new_context(
            user_agent=AGENTE + ' (render)', accept_downloads=False, locale='es-MX',
            viewport={'width': 390, 'height': 844}, service_workers='block')
        try:
            contexto.route('**/*', self._ruta)
            pagina = contexto.new_page()
            pagina.goto(url, wait_until='load', timeout=self.timeout)
            try:
                pagina.wait_for_load_state('networkidle', timeout=6000)
            except Exception:
                pass  # sitios con conexiones abiertas: basta con el evento load
            final = pagina.url
            if not mismo_sitio(url, final):
                raise VerdugoError('El sitio intentó salir de su dominio al renderizar')
            contenido = pagina.content()
        except VerdugoError:
            raise
        except Exception as exc:
            raise VerdugoError('No se pudo renderizar (%s)' % type(exc).__name__) from None
        finally:
            contexto.close()
        if len(contenido.encode('utf-8')) > MAX_DESCOMPRIMIDO:
            raise VerdugoError('La página renderizada excede 2 MiB')
        return final, contenido

    def cerrar(self):
        try:
            self._navegador.close()
        finally:
            self._pw.stop()
