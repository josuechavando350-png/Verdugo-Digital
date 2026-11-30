"""URLs y dominios: normalización estricta y dominio registrable sin red."""
from urllib.parse import urlsplit, urlunsplit

from ..common import VerdugoError, text

# Sufijos de dos niveles más comunes para negocios en México y LatAm. Sin red:
# tldextract descargaría la Public Suffix List, y aquí no se hace red oculta.
SUFIJOS_DOBLES = frozenset({
    'com.mx', 'org.mx', 'net.mx', 'edu.mx', 'gob.mx', 'nom.mx',
    'com.ar', 'com.br', 'com.co', 'com.pe', 'com.ve', 'com.ec', 'com.gt', 'com.uy', 'com.py',
    'com.bo', 'com.do', 'com.pa', 'com.sv', 'com.hn', 'com.ni', 'co.cr',
    'co.uk', 'org.uk', 'com.au', 'com.es', 'co.jp', 'com.cn',
})


def normalizar_url(valor):
    """Acepta un dominio o URL pública http(s); rechaza credenciales, puertos raros y fragmentos."""
    valor = text(valor, 2000).strip()
    if '://' not in valor:
        valor = 'https://' + valor
    partes = urlsplit(valor)
    if partes.scheme not in ('http', 'https'):
        raise VerdugoError('Solo se aceptan URLs http o https')
    if partes.username or partes.password or '@' in partes.netloc:
        raise VerdugoError('La URL no puede llevar credenciales')
    try:
        puerto = partes.port
    except ValueError:
        raise VerdugoError('Puerto inválido') from None
    if puerto not in (None, 80, 443):
        raise VerdugoError('Solo se aceptan los puertos 80 y 443')
    host = (partes.hostname or '').rstrip('.')
    if not host or '.' not in host:
        raise VerdugoError('La URL necesita un dominio público')
    try:
        host = host.encode('idna').decode('ascii').lower()
    except UnicodeError:
        raise VerdugoError('Dominio inválido') from None
    if any(not etiqueta or len(etiqueta) > 63 for etiqueta in host.split('.')):
        raise VerdugoError('Dominio inválido')
    netloc = host if puerto in (None, 443 if partes.scheme == 'https' else 80) else '%s:%d' % (host, puerto)
    return urlunsplit((partes.scheme, netloc, partes.path or '/', partes.query, ''))


def dominio_base(host):
    """Dominio registrable aproximado: `www.ejemplo.com.mx` → `ejemplo.com.mx`."""
    host = (host or '').lower().rstrip('.')
    if host.startswith('www.'):
        host = host[4:]
    etiquetas = host.split('.')
    if len(etiquetas) >= 3 and '.'.join(etiquetas[-2:]) in SUFIJOS_DOBLES:
        return '.'.join(etiquetas[-3:])
    return '.'.join(etiquetas[-2:])


def host_de(url):
    return (urlsplit(url).hostname or '').lower()


def mismo_sitio(url_a, url_b):
    return dominio_base(host_de(url_a)) == dominio_base(host_de(url_b))


def etiqueta(url):
    """Nombre corto y legible para el reporte."""
    return dominio_base(host_de(url))
