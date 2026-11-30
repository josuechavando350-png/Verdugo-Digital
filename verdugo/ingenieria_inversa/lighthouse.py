"""Auditoría Lighthouse (opcional) de la portada de cada sitio, en perfil móvil.

Usa el binario `lighthouse` del operador (npm i -g lighthouse). Argumentos fijos:
solo cambia la URL, que ya pasó por la normalización y por robots.txt. Sin shell.
"""
import json
import shutil
import subprocess

from ..common import VerdugoError
from .dominios import normalizar_url

CATEGORIAS = {'performance': 'rendimiento', 'accessibility': 'accesibilidad',
              'best-practices': 'buenas_practicas', 'seo': 'seo'}
METRICAS = {'largest-contentful-paint': 'lcp_ms', 'first-contentful-paint': 'fcp_ms',
            'total-blocking-time': 'tbt_ms', 'cumulative-layout-shift': 'cls', 'speed-index': 'speed_index_ms'}
MAX_SALIDA = 30 * 1024 * 1024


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


def auditar(url, timeout=180):
    requerir()
    url = normalizar_url(url)
    comando = [binario(), url, '--quiet', '--output=json', '--output-path=stdout',
               '--only-categories=performance,accessibility,best-practices,seo', '--form-factor=mobile',
               '--max-wait-for-load=45000', '--chrome-flags=--headless=new --no-sandbox --disable-dev-shm-usage']
    try:
        proceso = subprocess.run(comando, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise VerdugoError('Lighthouse excedió %d s' % timeout) from None
    except OSError as exc:
        raise VerdugoError('No se pudo ejecutar Lighthouse (%s)' % type(exc).__name__) from None
    if proceso.returncode != 0 or not proceso.stdout or len(proceso.stdout) > MAX_SALIDA:
        raise VerdugoError('Lighthouse falló (código %s)' % proceso.returncode)
    try:
        return interpretar(json.loads(proceso.stdout.decode('utf-8', 'replace')))
    except ValueError:
        raise VerdugoError('Lighthouse devolvió un JSON inválido') from None
