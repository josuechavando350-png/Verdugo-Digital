"""Orquestación de los tres modos: competidor, nicho y archivos HTML guardados (sin red)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from urllib.parse import urlsplit

from ..common import VerdugoError
from . import VERSION, analisis, captura, comparar, lectura, lighthouse as faro, nicho
from .dominios import dominio_base, etiqueta, normalizar_url

MAX_COMPETIDORES = 10
MAX_REVISADOS = 40  # portadas revisadas como máximo para elegir el top del nicho


def ahora():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo('America/Mexico_City'))
    except Exception:
        return datetime.now(timezone(timedelta(hours=-6)))


def _datos(modo, cliente, competidores, peticiones=0, extra=None):
    return dict({'version': VERSION, 'modo': modo, 'generado': ahora().strftime('%Y-%m-%d %H:%M'),
                 'cliente': cliente, 'competidores': competidores,
                 'comparacion': comparar.comparar(cliente, competidores), 'peticiones': peticiones},
                **(extra or {}))


def _unicos(urls, cliente=None):
    vistos, salida = set(), []
    base_cliente = etiqueta(normalizar_url(cliente)) if cliente else None
    for url in urls:
        url = normalizar_url(url)
        clave = etiqueta(url)
        if clave in vistos or clave == base_cliente:
            continue
        vistos.add(clave)
        salida.append(url)
    return salida


def _sitio(navegador, etiqueta_sitio, url, paginas, rol='competidor', lighthouse=False, crudo=None):
    """Captura + Lighthouse opcional + perfil. El HTML crudo solo sale si el operador lo pidió."""
    cap = captura.capturar_sitio(navegador, url, paginas)
    if lighthouse and cap['paginas']:
        try:
            cap['lighthouse'] = faro.auditar(cap['paginas'][0]['url'])
        except VerdugoError as exc:
            cap['lighthouse'] = {'error': str(exc)[:240]}
    if crudo is not None and cap['paginas']:
        crudo.append({'sitio': etiqueta_sitio, 'paginas': [(p['url'], p['html']) for p in cap['paginas']]})
    return analisis.perfil(etiqueta_sitio, cap, rol)


def validar_competidor(cliente, competidores, paginas):
    if not competidores or len(competidores) > MAX_COMPETIDORES:
        raise VerdugoError('Indica de 1 a %d competidores' % MAX_COMPETIDORES)
    if type(paginas) is not int or not 1 <= paginas <= captura.MAX_PAGINAS:
        raise VerdugoError('Las páginas por sitio van de 1 a %d' % captura.MAX_PAGINAS)
    destinos = _unicos(competidores, cliente)
    if not destinos:
        raise VerdugoError('No quedaron competidores distintos del cliente')
    return (normalizar_url(cliente) if cliente else None), destinos


def modo_competidor(navegador, cliente, competidores, paginas=6, lighthouse=False, crudo=None):
    cliente, destinos = validar_competidor(cliente, competidores, paginas)
    perfil_cliente = None
    if cliente:
        perfil_cliente = _sitio(navegador, etiqueta(cliente), cliente, paginas, 'cliente', lighthouse, crudo)
    perfiles = [_sitio(navegador, etiqueta(url), url, paginas, 'competidor', lighthouse, crudo) for url in destinos]
    return _datos('competidor', perfil_cliente, perfiles, navegador.peticiones)


def modo_nicho(navegador, giro, zona, cliente=None, top=5, paginas=6, buscador=None, lista=None,
               lighthouse=False, crudo=None, excluir=()):
    if type(top) is not int or not 1 <= top <= nicho.MAX_TOP:
        raise VerdugoError('El top del nicho va de 1 a %d' % nicho.MAX_TOP)
    if type(paginas) is not int or not 1 <= paginas <= captura.MAX_PAGINAS:
        raise VerdugoError('Las páginas por sitio van de 1 a %d' % captura.MAX_PAGINAS)
    cliente = normalizar_url(cliente) if cliente else None
    excluir = ([cliente] if cliente else []) + [normalizar_url(e) for e in excluir if e]
    if lista is not None:
        busqueda = {'consultas': [], 'candidatos': nicho.candidatos(lista, excluir), 'errores': [],
                    'fuente': 'lista del operador'}
    else:
        busqueda = dict(nicho.buscar(giro, zona, excluir, buscador), fuente='ddgs')
    candidatos = busqueda['candidatos'][:MAX_REVISADOS]
    if not candidatos:
        raise VerdugoError('No se encontraron competidores con sitio propio para ese nicho')
    # Vista rápida de la portada: descarta directorios y listas «top», y elige a los más fuertes en lo digital.
    rapidos, descartados, revisados = [], [], 0
    vistos = {c['dominio'] for c in candidatos} | {dominio_base(urlsplit(e).hostname) for e in excluir}
    pendientes = list(candidatos)
    while pendientes and revisados < MAX_REVISADOS and len(rapidos) < top * 2:
        c = pendientes.pop(0)
        revisados += 1
        cap = captura.capturar_sitio(navegador, c['url'], 1)
        if not cap['paginas']:
            nuevo = cap.get('redirige_a')
            dominio_nuevo = dominio_base(urlsplit(nuevo).hostname) if nuevo else None
            if dominio_nuevo and dominio_nuevo not in vistos and not nicho.es_directorio(dominio_nuevo):
                vistos.add(dominio_nuevo)
                pendientes.insert(0, dict(c, dominio=dominio_nuevo, url='https://%s/' % urlsplit(nuevo).hostname))
                descartados.append({'dominio': c['dominio'], 'razon': 'redirige a %s; se revisó ese dominio' % dominio_nuevo})
                continue
            razon = (cap['errores'][0]['error'] if cap['errores'] else
                     'robots.txt no permite leer la portada' if cap['omitidas'] else 'sin páginas legibles')
            descartados.append({'dominio': c['dominio'], 'razon': 'no se pudo leer la portada: %s' % razon})
            continue
        razones = nicho.senales_directorio(lectura.leer(cap['paginas'][0]['html'], cap['paginas'][0]['url']))
        if razones:
            descartados.append({'dominio': c['dominio'], 'razon': 'parece directorio o lista: ' + '; '.join(razones)})
            continue
        p = analisis.perfil(c['dominio'], cap)
        if p['capturado']:
            rapidos.append((p['puntuacion']['total'], c['apariciones'], -c['mejor_posicion'], c))
    rapidos.sort(key=lambda t: (-t[0], -t[1], -t[2]))
    elegidos = [t[3] for t in rapidos[:top]]
    if not elegidos:
        raise VerdugoError('Ningún candidato resultó ser el sitio propio de un negocio del nicho')
    perfil_cliente = None
    if cliente:
        perfil_cliente = _sitio(navegador, etiqueta(cliente), cliente, paginas, 'cliente', lighthouse, crudo)
    perfiles = [_sitio(navegador, c['dominio'], c['url'], paginas, 'competidor', lighthouse, crudo) for c in elegidos]
    vis = busqueda.get('visibilidad') or {}
    visibles = None
    if busqueda['fuente'] == 'ddgs':
        sitios = ([(dominio_base(urlsplit(cliente).hostname), 'cliente')] if cliente else []) + \
            [(c['dominio'], 'competidor') for c in elegidos]
        visibles = {'busquedas': len(busqueda['consultas']) - len(busqueda['errores']),
                    'sitios': [dict(vis.get(d, {'apariciones': 0, 'mejor_posicion': None, 'consultas': []}),
                                    sitio=d, rol=rol) for d, rol in sitios],
                    'directorios_arriba': sorted({d for d, v in vis.items() if v['directorio'] and v['mejor_posicion'] <= 3})}
        for fila in visibles['sitios']:
            fila.pop('directorio', None)
            fila['consultas'] = fila['consultas'][:6]
    info = {'giro': giro, 'zona': zona, 'titulo': '%s en %s' % (giro, zona), 'fuente': busqueda['fuente'],
            'visibilidad': visibles,
            'consultas': busqueda['consultas'], 'candidatos': busqueda['candidatos'][:30],
            'errores_busqueda': busqueda['errores'], 'descartados': descartados,
            'nota': 'Se revisó la portada de %d candidatos, se descartaron %d (directorios, listas o sin '
                    'respuesta) y se eligieron los %d con mejor puntuación digital.%s'
                    % (revisados, len(descartados), len(elegidos),
                       '' if len(elegidos) >= top else ' No se hallaron %d negocios con sitio propio.' % top)}
    return _datos('nicho', perfil_cliente, perfiles, navegador.peticiones, {'nicho': info})


def _archivo(especificacion):
    """`ruta.html` o `ruta.html=https://sitio.com/` (la URL solo da contexto, no se descarga)."""
    ruta, url = especificacion, None
    if '=' in especificacion:
        izquierda, derecha = especificacion.rsplit('=', 1)
        if re.match(r'https?://', derecha):
            ruta, url = izquierda, normalizar_url(derecha)
    archivo = Path(ruta).expanduser()
    if not archivo.is_file() or archivo.stat().st_size > captura.MAX_DESCOMPRIMIDO:
        raise VerdugoError('Archivo HTML inexistente o mayor a 2 MiB: %s' % archivo.name)
    html = captura.decodificar(archivo.read_bytes(), '')
    nombre = etiqueta(url) if url else archivo.stem[:60]
    return nombre, {'solicitada': url or 'archivo:' + archivo.name, 'paginas': [
        {'url': url or 'archivo:' + archivo.name, 'html': html, 'ms': None, 'bytes': len(html.encode()),
         'cabeceras': None}], 'errores': [], 'omitidas': [], 'robots': None, 'sitemap': None}


def modo_html(cliente, competidores):
    """Análisis sin red de páginas guardadas (útil en Termux o cuando un sitio bloquea)."""
    if not competidores or len(competidores) > MAX_COMPETIDORES:
        raise VerdugoError('Indica de 1 a %d archivos de competidores' % MAX_COMPETIDORES)
    perfil_cliente = None
    if cliente:
        nombre, cap = _archivo(cliente)
        perfil_cliente = analisis.perfil(nombre, cap, 'cliente')
    perfiles = []
    for especificacion in competidores:
        nombre, cap = _archivo(especificacion)
        perfiles.append(analisis.perfil(nombre, cap))
    return _datos('html', perfil_cliente, perfiles)
