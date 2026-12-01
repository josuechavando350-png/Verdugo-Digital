"""Subcomando `python -m verdugo ingenieria-inversa …`.

Sin `--execute` solo se muestra el plan (destinos, presupuesto y reglas) y no se
hace ninguna petición de red. Con `--execute` se exige rol operator y el
interruptor de pago del tenant activo.
"""
import importlib.util
from pathlib import Path
import re

from ..common import VerdugoError
from .. import subscriptions
from . import (VERSION, captura, catalogo, historial, lighthouse as faro, nicho, palabras, radar,
               renderizar, reporte)

SALIDA = 'reportes-ingenieria'
REGLAS = [
    'Solo GET a páginas públicas http/https (puertos 80 y 443) con DNS fijado e IP pública.',
    'Respeta robots.txt; si no se puede leer por error del servidor, ese sitio no se captura.',
    'No ejecuta JavaScript, no envía formularios y no sigue redirecciones a otros dominios.',
    'Hasta 1 MiB por respuesta, 1 segundo de pausa entre peticiones al mismo host.',
    'El reporte se escribe en un directorio nuevo con permisos 0700, fuera de Git.',
]


def registrar(sub):
    p = sub.add_parser('ingenieria-inversa', help='Radar de competencia: competidor o nicho → plan de mejora')
    modos = p.add_subparsers(dest='ii_cmd', required=True)
    c = modos.add_parser('catalogo', help='Las 100 piezas registradas del módulo')
    c.add_argument('pieza', nargs='?')
    c = modos.add_parser('competidor', help='Compara a tu cliente contra competidores conocidos')
    c.add_argument('--cliente', help='Dominio o URL del sitio de tu cliente')
    c.add_argument('--competidor', action='append', required=True, help='Dominio o URL (repetible, hasta 10)')
    _comunes(c)
    c = modos.add_parser('nicho', help='Encuentra a los más fuertes de un giro y zona y compáralos')
    c.add_argument('--giro', required=True)
    c.add_argument('--zona', required=True)
    c.add_argument('--cliente')
    c.add_argument('--top', type=int, default=5)
    c.add_argument('--dominios', help='Archivo con tu propia lista (uno por línea) en lugar de buscar')
    c.add_argument('--excluir', action='append', default=[],
                   help='Dominio que nunca se debe capturar (p. ej. tus propios clientes); repetible')
    _comunes(c)
    c = modos.add_parser('html', help='Analiza páginas guardadas, sin red')
    c.add_argument('--cliente', help='archivo.html o archivo.html=https://sitio/')
    c.add_argument('--competidor', action='append', required=True)
    c.add_argument('--salida', default=SALIDA)
    c.add_argument('--pdf', action='store_true')
    _extras(c)


def _extras(c):
    c.add_argument('--palabras', help='CSV exportado del Planificador de palabras clave de Google Ads')
    c.add_argument('--anterior', help='datos.json (o su carpeta) del reporte anterior para ver qué cambió')


def _comunes(c):
    c.add_argument('--paginas', type=int, default=6, help='Páginas por sitio (1 a 15)')
    c.add_argument('--salida', default=SALIDA)
    c.add_argument('--pdf', action='store_true', help='También PDF (requiere WeasyPrint)')
    c.add_argument('--render', action='store_true', help='Leer también con navegador (requiere Playwright)')
    c.add_argument('--lighthouse', action='store_true', help='Auditar la portada con Lighthouse móvil')
    c.add_argument('--guardar-html', action='store_true',
                   help='Guardar el HTML real en la carpeta del reporte (solo para calibrar; nunca en Git)')
    c.add_argument('--execute', action='store_true')
    _extras(c)


def requerir_pdf():
    catalogo.requerir('weasyprint')
    if importlib.util.find_spec('weasyprint') is None:
        raise VerdugoError('Para --pdf instala WeasyPrint (pip install weasyprint); el reporte HTML no la necesita')


def _carpeta(salida, nombre):
    limpio = re.sub(r'[^a-z0-9]+', '-', (nombre or 'radar').lower()).strip('-')[:40] or 'radar'
    return Path(salida).expanduser() / ('%s_%s' % (radar.ahora().strftime('%Y-%m-%d_%H%M%S'), limpio))


def _resultado(datos, archivos):
    comp = datos['comparacion']
    leidos = comp['resumen']['competidores_leidos']
    return {'state': 'succeeded' if leidos else 'failed', 'version': VERSION, 'modo': datos['modo'],
            'archivos': archivos, 'peticiones': datos['peticiones'], 'resumen': comp['resumen'],
            'primeras_mejoras': [m['que_cambiar'] for m in comp['plan'][:5]],
            'palabras_sin_cubrir': [h['palabra'] for h in (datos.get('demanda') or {}).get('huecos', [])[:5]],
            'cambios_desde_anterior': len((datos.get('historial') or {}).get('cambios', [])),
            'nota': None if leidos else 'No se pudo leer ningún competidor; revisa errores en datos.json.'}


def plan(args):
    base = {'state': 'planned', 'version': VERSION, 'modo': args.ii_cmd, 'reglas': REGLAS,
            'opciones': {'render': args.render, 'lighthouse': args.lighthouse, 'guardar_html': args.guardar_html},
            'nota': 'Sin --execute no se hace ninguna petición de red.'}
    if args.ii_cmd == 'competidor':
        cliente, destinos = radar.validar_competidor(args.cliente, args.competidor, args.paginas)
        sitios = len(destinos) + bool(cliente)
        return dict(base, cliente=cliente, competidores=destinos,
                    presupuesto={'paginas_por_sitio': args.paginas,
                                 'peticiones_maximas_aprox': sitios * (args.paginas + 2 + captura.MAX_REDIRECCIONES)})
    consultas = nicho.consultas(args.giro, args.zona)
    if not 1 <= args.top <= nicho.MAX_TOP:
        raise VerdugoError('El top del nicho va de 1 a %d' % nicho.MAX_TOP)
    fuente = 'lista del operador' if args.dominios else (
        'ddgs' if importlib.util.find_spec('ddgs') else 'ddgs NO instalado: instala ddgs o usa --dominios')
    return dict(base, giro=args.giro, zona=args.zona, top=args.top, consultas=[] if args.dominios else consultas,
                excluir=args.excluir,
                fuente=fuente, cliente=args.cliente,
                presupuesto={'paginas_por_sitio': args.paginas, 'candidatos_maximos': min(20, args.top * 3)})


def _complementos(args):
    """Lee el CSV de palabras y el reporte anterior antes de tocar la red: si fallan, no se captura."""
    lista = palabras.leer_planificador(args.palabras) if args.palabras else None
    anterior = historial.leer(args.anterior) if args.anterior else None
    return lista, anterior


def _enriquecer(datos, lista, anterior):
    if lista is not None:
        datos['demanda'] = palabras.cruzar(lista, datos['cliente'], datos['competidores'])
    if anterior is not None:
        datos['historial'] = historial.comparar(anterior, datos)
    return datos


def ejecutar(engine, args):
    if args.ii_cmd == 'catalogo':
        return catalogo.summary(args.pieza)
    if args.pdf:
        requerir_pdf()
    lista_palabras, anterior = _complementos(args)
    if args.ii_cmd == 'html':
        datos = _enriquecer(radar.modo_html(args.cliente, args.competidor), lista_palabras, anterior)
        nombre = datos['cliente']['etiqueta'] if datos['cliente'] else 'archivos'
        return dict(_resultado(datos, reporte.escribir(_carpeta(args.salida, nombre), datos, args.pdf)), red=False)
    if not args.execute:
        return plan(args)
    if engine is None or engine.role != 'operator':
        raise VerdugoError('La captura con red requiere rol operator')
    subscriptions.check(engine)
    if args.render:
        renderizar.requerir()
    if args.lighthouse:
        faro.requerir()
    lista = nicho.leer_lista(args.dominios) if args.ii_cmd == 'nicho' and args.dominios else None
    if args.ii_cmd == 'nicho' and lista is None:
        catalogo.requerir('ddgs')
    renderizador = renderizar.Renderizador() if args.render else None
    crudo = [] if args.guardar_html else None
    try:
        navegador = captura.Navegador(renderizador=renderizador)
        if args.ii_cmd == 'competidor':
            datos = radar.modo_competidor(navegador, args.cliente, args.competidor, args.paginas,
                                          args.lighthouse, crudo)
            nombre = datos['cliente']['etiqueta'] if datos['cliente'] else 'competencia'
        else:
            datos = radar.modo_nicho(navegador, args.giro, args.zona, args.cliente, args.top, args.paginas,
                                     lista=lista, lighthouse=args.lighthouse, crudo=crudo,
                                     excluir=args.excluir)
            nombre = '%s-%s' % (args.giro, args.zona)
    finally:
        if renderizador is not None:
            renderizador.cerrar()
    _enriquecer(datos, lista_palabras, anterior)
    return _resultado(datos, reporte.escribir(_carpeta(args.salida, nombre), datos, args.pdf, crudo))
