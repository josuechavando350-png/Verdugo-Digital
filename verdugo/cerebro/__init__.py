"""Cerebro de Verdugo Digital: fichas de conocimiento con fuente, revisión de
piezas, pronóstico con conducta temprana y plan de contenido.

Código original con biblioteca estándar. No usa red, no escribe estado y no
integra el catálogo archivado `sources/cerebro-150.json`."""
import os
from pathlib import Path
from ..common import VerdugoError
from .conocimiento import buscar, estado, ficha, validar
from .panel import construir
from .plan import planear
from .pronostico import comparar, muestra
from .revisor import revisar

ACCIONES = ('estado', 'buscar', 'ficha', 'revisar', 'pronostico', 'muestra', 'plan', 'panel')
HERRAMIENTAS = ('verdugo_cerebro_buscar', 'verdugo_cerebro_revisar', 'verdugo_cerebro_pronostico', 'verdugo_cerebro_plan')


def cli(accion, entrada=None, tema=None, salida=None, leer=None):
    if accion == 'estado':
        return estado()
    if accion == 'buscar':
        return buscar(entrada, tema)
    if accion == 'panel':
        if not salida:
            raise VerdugoError('panel requiere --out con la ruta del archivo HTML')
        contenido = construir().encode('utf-8')
        fd = os.open(Path(salida).expanduser(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, 'wb') as archivo:
            archivo.write(contenido)
        return {'created': salida, 'bytes': len(contenido)}
    if not entrada:
        raise VerdugoError('Esta acción requiere una entrada')
    if accion == 'ficha':
        return ficha(entrada)
    solicitud = leer(entrada)
    return {'revisar': revisar, 'pronostico': comparar, 'muestra': muestra, 'plan': planear}[accion](solicitud)


def herramienta(nombre, args):
    if nombre == 'verdugo_cerebro_buscar':
        return buscar(args.get('consulta'), args.get('tema'), args.get('limite', 10))
    if nombre == 'verdugo_cerebro_revisar':
        return revisar(args['pieza'])
    if nombre == 'verdugo_cerebro_pronostico':
        return comparar(args['solicitud'])
    if nombre == 'verdugo_cerebro_plan':
        return planear(args['solicitud'])
    raise VerdugoError('Unknown tool')
