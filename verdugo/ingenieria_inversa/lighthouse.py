"""Auditoría Lighthouse (opcional) de la portada de cada sitio, en perfil móvil.

Usa el binario `lighthouse` del operador (npm i -g lighthouse). Argumentos fijos:
solo cambia la URL, que ya pasó por la normalización y por robots.txt. Sin shell.
"""
import json
import re
import shutil
import subprocess

from ..common import VerdugoError
from .dominios import normalizar_url

CATEGORIAS = {'performance': 'rendimiento', 'accessibility': 'accesibilidad',
              'best-practices': 'buenas_practicas', 'seo': 'seo'}
METRICAS = {'largest-contentful-paint': 'lcp_ms', 'first-contentful-paint': 'fcp_ms',
            'total-blocking-time': 'tbt_ms', 'cumulative-layout-shift': 'cls', 'speed-index': 'speed_index_ms'}
MAX_SALIDA = 30 * 1024 * 1024
# Errores de ejecución de Lighthouse, explicados para el reporte.
CAUSAS = {
    'NO_FCP': 'la página no pintó contenido a tiempo (a veces bloquea navegadores automatizados)',
    'ERRORED_DOCUMENT_REQUEST': 'el servidor rechazó la carga de Lighthouse (posible protección contra bots)',
    'FAILED_DOCUMENT_REQUEST': 'Chrome no pudo cargar la portada completa (el servidor no respondió bien a todo)',
    'PAGE_HUNG': 'la página se quedó colgada',
    'CHROME_INTERSTITIAL_ERROR': 'Chrome mostró una pantalla de error (certificado o red)',
    'INSECURE_DOCUMENT_REQUEST': 'el certificado HTTPS no es válido',
    'PROTOCOL_TIMEOUT': 'Chrome no respondió a tiempo',
    'DNS_FAILURE': 'el dominio no resolvió',
    'NOT_HTML': 'la portada no es HTML',
    'NO_NAVSTART': 'Chrome no registró la navegación',
    'TARGET_CRASHED': 'la pestaña de Chrome se cerró sola',
}
CODIGO = re.compile(r'\b(%s)\b' % '|'.join(CAUSAS))
# Lighthouse a veces imprime solo el mensaje, sin el código.
MENSAJES = ((re.compile(r'unable to reliably load the (?:page|URL).*stopped responding', re.I | re.S), 'PAGE_HUNG'),
            (re.compile(r'unable to reliably load the page.*[Ss]tatus code', re.I | re.S), 'ERRORED_DOCUMENT_REQUEST'),
            (re.compile(r'unable to reliably load the page', re.I), 'FAILED_DOCUMENT_REQUEST'),
            (re.compile(r'did not paint any content', re.I), 'NO_FCP'),
            (re.compile(r'DevTools protocol response has exceeded', re.I), 'PROTOCOL_TIMEOUT'),
            (re.compile(r'interstitial', re.I), 'CHROME_INTERSTITIAL_ERROR'))
INTENTOS = 2


def _causa(codigo, texto=''):
    estado = re.search(r'[Ss]tatus code:?\s*(\d{3})', texto or '')
    return '%s: %s%s' % (codigo, CAUSAS.get(codigo, 'error de ejecución'),
                         ' (HTTP %s)' % estado.group(1) if estado else '')


def binario():
    return shutil.which('lighthouse')


def requerir():
    if not binario():
        raise VerdugoError('Para --lighthouse instala Lighthouse: npm install -g lighthouse')


def interpretar(reporte):
    """Extrae puntuaciones (0-100) y métricas del JSON de Lighthouse."""
    if not isinstance(reporte, dict) or not isinstance(reporte.get('categories'), dict):
        raise VerdugoError('Lighthouse no devolvió categorías')
    salida = {}
    for clave, nombre in CATEGORIAS.items():
        puntuacion = (reporte['categories'].get(clave) or {}).get('score')
        salida[nombre] = round(puntuacion * 100) if isinstance(puntuacion, (int, float)) else None
    auditorias = reporte.get('audits') or {}
    for clave, nombre in METRICAS.items():
        valor = (auditorias.get(clave) or {}).get('numericValue')
        if isinstance(valor, (int, float)):
            salida[nombre] = round(valor, 3) if nombre == 'cls' else int(valor)
    salida['version'] = str(reporte.get('lighthouseVersion', ''))[:20]
    errores = reporte.get('runtimeError')
    if isinstance(errores, dict) and errores.get('code'):
        salida['aviso'] = str(errores['code'])[:80]
    return salida


def _una_vez(url, timeout, ejecutar):
    comando = [binario(), url, '--quiet', '--output=json', '--output-path=stdout',
               '--only-categories=performance,accessibility,best-practices,seo', '--form-factor=mobile',
               '--max-wait-for-load=45000', '--skip-audits=full-page-screenshot,screenshot-thumbnails,final-screenshot',
               '--chrome-flags=--headless=new --no-sandbox --disable-dev-shm-usage']
    try:
        proceso = ejecutar(comando, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise VerdugoError('Lighthouse excedió %d s' % timeout) from None
    except OSError as exc:
        raise VerdugoError('No se pudo ejecutar Lighthouse (%s)' % type(exc).__name__) from None
    salida = proceso.stdout or b''
    errores = (proceso.stderr or b'')[-4000:].decode('utf-8', 'replace')
    reporte = None
    if salida and len(salida) <= MAX_SALIDA:
        try:
            reporte = json.loads(salida.decode('utf-8', 'replace'))
        except ValueError:
            reporte = None
    falla = reporte.get('runtimeError') if isinstance(reporte, dict) else None
    if isinstance(falla, dict) and falla.get('code') and falla.get('code') != 'NO_ERROR':
        raise VerdugoError('Lighthouse no pudo medir: %s' % _causa(str(falla['code'])[:40], falla.get('message', '')))
    if proceso.returncode == 0 and isinstance(reporte, dict):
        return interpretar(reporte)
    codigo = CODIGO.search(errores)
    if codigo:
        raise VerdugoError('Lighthouse no pudo medir: %s' % _causa(codigo.group(1), errores))
    for patron, nombre in MENSAJES:
        if patron.search(errores):
            raise VerdugoError('Lighthouse no pudo medir: %s' % _causa(nombre, errores))
    ultima = [linea for linea in errores.splitlines() if linea.strip()][-1:] or ['sin detalle']
    limpia = re.sub(r'[^\w .,:;()/%-]', ' ', ultima[0])[:160].strip()
    raise VerdugoError('Lighthouse falló (código %s): %s' % (proceso.returncode, limpia))


def auditar(url, timeout=240, ejecutar=subprocess.run):
    """Audita la portada; reintenta una vez porque Chrome sin pantalla a veces falla al arrancar."""
    requerir()
    url = normalizar_url(url)
    error = None
    for _ in range(INTENTOS):
        try:
            return _una_vez(url, timeout, ejecutar)
        except VerdugoError as exc:
            error = exc
            if 'excedió' in str(exc) or 'DNS_FAILURE' in str(exc) or 'INSECURE' in str(exc):
                break
    raise error
