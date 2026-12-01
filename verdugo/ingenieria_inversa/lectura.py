"""Lectura de HTML con la biblioteca estándar: estructura, enlaces, scripts y texto visible.

No ejecuta JavaScript. Lo que un sitio pinta solo con JavaScript no aparece aquí,
y el reporte lo dice.
"""
from html.parser import HTMLParser
import json
import re
from urllib.parse import urljoin, urlsplit

MAX_TEXTO = 200_000
MAX_INLINE = 400_000
MAX_JSONLD = 30
OMITIR_TEXTO = {'script', 'style', 'noscript', 'template', 'svg', 'head', 'iframe', 'object'}
VACIAS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param',
          'source', 'track', 'wbr'}
ESPACIOS = re.compile(r'\s+')


def limpiar(valor, maximo=300):
    return ESPACIOS.sub(' ', valor or '').strip()[:maximo]


class _Lector(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.pila = []
        self.omitir = 0
        self.d = {'titulo': '', 'lang': None, 'meta': {}, 'canonical': None, 'icono': False,
                  'hreflang': [], 'encabezados': {'h1': [], 'h2': [], 'h3': []}, 'enlaces': [],
                  'imagenes': [], 'scripts': [], 'iframes': [], 'formularios': [], 'botones': [],
                  'jsonld_crudo': [], 'items_lista': []}
        self.texto = []
        self.inline = []
        self.tam_texto = 0
        self.tam_inline = 0
        self.capturas = []  # (etiqueta, buffer) para título, encabezados, enlaces, botones, li
        self.script_tipo = None
        self.form = None

    # -- utilidades
    def _abs(self, href):
        href = (href or '').strip()
        if not href or href.startswith(('javascript:', 'data:')):
            return None
        try:
            return urljoin(self.base, href)
        except ValueError:
            return None

    def _abrir_captura(self, etiqueta, extra=None):
        if etiqueta in ('a', 'li', 'button') and any(c[0] == etiqueta for c in self.capturas):
            self.handle_endtag(etiqueta)  # HTML válido sin cierre explícito: </li> implícito
        if len(self.capturas) > 60:
            self.capturas.pop(0)
        self.capturas.append([etiqueta, [], extra])

    def _cerrar_captura(self, etiqueta):
        for i in range(len(self.capturas) - 1, -1, -1):
            if self.capturas[i][0] == etiqueta:
                _, partes, extra = self.capturas.pop(i)
                return limpiar(' '.join(partes)), extra
        return None, None

    # -- eventos
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or '') for k, v in attrs}
        if tag == 'body' and 'head' in self.pila:
            self.handle_endtag('head')  # </head> implícito
        if tag not in VACIAS:
            self.pila.append(tag)
        if tag in OMITIR_TEXTO:
            self.omitir += 1
        if tag == 'html' and a.get('lang'):
            self.d['lang'] = a['lang'][:20]
        elif tag == 'meta':
            clave = (a.get('name') or a.get('property') or a.get('http-equiv') or '').lower()
            if clave and 'content' in a and clave not in self.d['meta']:
                self.d['meta'][clave] = limpiar(a['content'], 500)
            if 'charset' in a:
                self.d['meta'].setdefault('charset', a['charset'][:40])
        elif tag == 'link':
            rel = a.get('rel', '').lower().split()
            if 'canonical' in rel:
                self.d['canonical'] = self._abs(a.get('href'))
            if 'icon' in rel or 'apple-touch-icon' in rel:
                self.d['icono'] = True
            if 'alternate' in rel and a.get('hreflang'):
                self.d['hreflang'].append(a['hreflang'][:20])
        elif tag == 'title':
            self._abrir_captura('title')
        elif tag in ('h1', 'h2', 'h3'):
            self._abrir_captura(tag)
        elif tag == 'a':
            self._abrir_captura('a', {'href': self._abs(a.get('href')), 'crudo': a.get('href', '')[:300],
                                      'rel': a.get('rel', '')[:50], 'aria': limpiar(a.get('aria-label', ''), 120),
                                      'titulo': limpiar(a.get('title', ''), 120)})
        elif tag == 'button':
            self._abrir_captura('button')
        elif tag == 'li':
            self._abrir_captura('li')
        elif tag == 'img':
            self.d['imagenes'].append({'src': (self._abs(a.get('src') or a.get('data-src')) or '')[:300],
                                       'alt': 'alt' in a, 'alt_texto': limpiar(a.get('alt', ''), 150)})
        elif tag == 'script':
            src = self._abs(a.get('src'))
            self.script_tipo = a.get('type', '').lower()
            if src:
                self.d['scripts'].append(src[:500])
        elif tag == 'iframe':
            src = self._abs(a.get('src') or a.get('data-src'))
            if src:
                self.d['iframes'].append(src[:500])
        elif tag == 'form':
            self.form = {'accion': (self._abs(a.get('action')) or '')[:300], 'metodo': a.get('method', 'get').lower()[:10],
                         'campos': 0, 'tipos': []}
            self.d['formularios'].append(self.form)
        elif tag in ('input', 'textarea', 'select') and self.form is not None:
            tipo = a.get('type', tag).lower()[:20]
            if tipo not in ('hidden', 'submit', 'button'):
                self.form['campos'] += 1
                self.form['tipos'].append(tipo)
        if tag == 'input' and a.get('type', '').lower() in ('submit', 'button') and a.get('value'):
            self.d['botones'].append(limpiar(a['value'], 120))

    def handle_endtag(self, tag):
        if tag in self.pila:
            while self.pila:
                cerrada = self.pila.pop()
                if cerrada in OMITIR_TEXTO:
                    self.omitir = max(0, self.omitir - 1)
                if cerrada == tag:
                    break
        if tag == 'title':
            texto, _ = self._cerrar_captura('title')
            if texto and not self.d['titulo']:
                self.d['titulo'] = texto
        elif tag in ('h1', 'h2', 'h3'):
            texto, _ = self._cerrar_captura(tag)
            if texto:
                self.d['encabezados'][tag].append(texto)
        elif tag == 'a':
            texto, extra = self._cerrar_captura('a')
            if extra is not None:
                self.d['enlaces'].append(dict(extra, texto=texto or extra['aria'] or extra['titulo']))
        elif tag == 'button':
            texto, _ = self._cerrar_captura('button')
            if texto:
                self.d['botones'].append(texto)
        elif tag == 'li':
            texto, _ = self._cerrar_captura('li')
            if texto and len(self.d['items_lista']) < 400:
                self.d['items_lista'].append(texto)
        elif tag in ('ul', 'ol', 'menu'):
            while any(c[0] == 'li' for c in self.capturas):
                self.handle_endtag('li')  # </li> implícito al cerrar la lista
        elif tag == 'script':
            self.script_tipo = None
        elif tag == 'form':
            self.form = None

    def cerrar_pendientes(self):
        for etiqueta in ('li', 'a', 'button'):
            while any(c[0] == etiqueta for c in self.capturas):
                self.handle_endtag(etiqueta)

    def handle_data(self, data):
        if self.pila and self.pila[-1] == 'script':
            if self.script_tipo == 'application/ld+json':
                if len(self.d['jsonld_crudo']) < MAX_JSONLD:
                    self.d['jsonld_crudo'].append(data[:200_000])
            elif self.tam_inline < MAX_INLINE:
                self.inline.append(data[:MAX_INLINE - self.tam_inline])
                self.tam_inline += len(data)
            return
        for captura in self.capturas:
            if captura[0] == 'title' or self.omitir == 0:
                captura[1].append(data)
        if self.omitir == 0 and self.tam_texto < MAX_TEXTO:
            limpio = data.strip()
            if limpio:
                self.texto.append(limpio)
                self.tam_texto += len(limpio)


def _tipos_jsonld(valor, salida):
    if isinstance(valor, list):
        for v in valor[:200]:
            _tipos_jsonld(v, salida)
    elif isinstance(valor, dict):
        tipo = valor.get('@type')
        for t in (tipo if isinstance(tipo, list) else [tipo]):
            if isinstance(t, str):
                salida['tipos'].add(t[:80])
        if isinstance(valor.get('aggregateRating'), dict) or valor.get('@type') == 'AggregateRating':
            salida['calificacion'] = True
        if valor.get('review'):
            salida['resenas'] = True
        for clave in ('@graph', 'mainEntity', 'itemListElement', 'hasOfferCatalog', 'publisher', 'provider'):
            if clave in valor:
                _tipos_jsonld(valor[clave], salida)


def leer(html, url):
    """Devuelve un dict con la estructura de una página. Nunca lanza por HTML roto."""
    lector = _Lector(url)
    try:
        lector.feed(html or '')
        lector.close()
        lector.cerrar_pendientes()
    except (AssertionError, ValueError):
        pass  # HTML muy roto: se conserva lo leído hasta ahí
    d = lector.d
    d['url'] = url
    d['texto'] = ' '.join(lector.texto)[:MAX_TEXTO]
    d['palabras'] = len(d['texto'].split())
    d['scripts_inline'] = '\n'.join(lector.inline)
    esquema = {'tipos': set(), 'calificacion': False, 'resenas': False, 'invalidos': 0}
    for bloque in d['jsonld_crudo']:
        try:
            _tipos_jsonld(json.loads(bloque), esquema)
        except (ValueError, RecursionError):
            esquema['invalidos'] += 1
    d['schema'] = {'tipos': sorted(esquema['tipos']), 'calificacion': esquema['calificacion'],
                   'resenas': esquema['resenas'], 'bloques': len(d['jsonld_crudo']),
                   'invalidos': esquema['invalidos']}
    del d['jsonld_crudo']
    return d


def es_interno(enlace, base):
    from .dominios import mismo_sitio
    href = enlace.get('href')
    if not href:
        return False
    partes = urlsplit(href)
    return partes.scheme in ('http', 'https') and mismo_sitio(href, base)
