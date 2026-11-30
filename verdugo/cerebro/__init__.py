"""Cerebro de Verdugo Digital: fichas con fuente, revisión de piezas, juez con
citas verificadas, escritor en bucle, pronóstico con conducta temprana, plan,
aprendizaje por cliente y banco de evaluación.

Código original con biblioteca estándar. No usa red: el juez y el escritor
necesitan un modelo (Claude o ChatGPT) que lea el prompt y responda; este paquete
arma el prompt y verifica la respuesta. No integra el catálogo archivado
`sources/cerebro-150.json`."""
import os
from pathlib import Path
from ..common import VerdugoError
from .aprendizaje import aprender
from .banco import medir
from .conocimiento import buscar, estado, ficha, validar
from .panel import construir
from .plan import planear
from .pronostico import comparar, muestra
from .revisor import revisar
from . import escritor, juez, memoria

ACCIONES = ('estado', 'buscar', 'ficha', 'revisar', 'pronostico', 'muestra', 'plan', 'panel',
            'juez', 'escritor', 'aprender', 'banco', 'cliente', 'registrar', 'exportar', 'importar', 'ads')
CON_ESTADO = ('cliente', 'registrar', 'exportar', 'importar', 'ads')
HERRAMIENTAS = ('verdugo_cerebro_buscar', 'verdugo_cerebro_revisar', 'verdugo_cerebro_pronostico', 'verdugo_cerebro_plan',
                'verdugo_cerebro_juez', 'verdugo_cerebro_escritor', 'verdugo_cerebro_cliente', 'verdugo_cerebro_ads',
                'verdugo_cerebro_registrar')


def _objeto(valor, nombre):
    if not isinstance(valor, dict):
        raise VerdugoError('%s debe ser un objeto JSON' % nombre)
    return valor


def _juez(s):
    s = _objeto(s, 'solicitud')
    if set(s) - {'pieza', 'veredicto'}:
        raise VerdugoError('Campos válidos: pieza, veredicto')
    pieza = _objeto(s.get('pieza'), 'pieza')
    return juez.verificar(pieza, s['veredicto']) if 'veredicto' in s else juez.rubrica(pieza)


def _escritor(s, engine=None):
    s = _objeto(s, 'solicitud')
    if set(s) - {'pieza', 'perfil', 'fallas', 'borrador', 'usar_perfil_guardado'}:
        raise VerdugoError('Campos válidos: pieza, perfil, fallas, borrador, usar_perfil_guardado')
    pieza, perfil = _objeto(s.get('pieza'), 'pieza'), s.get('perfil')
    if s.get('usar_perfil_guardado'):
        if engine is None or perfil is not None:
            raise VerdugoError('usar_perfil_guardado requiere estado y no admite perfil a la vez')
        perfil = memoria.ver(engine)['perfil'] or None
    if 'borrador' in s:
        return escritor.validar(pieza, s['borrador'], perfil)
    return escritor.encargo(pieza, perfil, s.get('fallas'))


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
    if accion == 'juez':
        return _juez(solicitud)
    if accion == 'escritor':
        return _escritor(solicitud)
    return {'revisar': revisar, 'pronostico': comparar, 'muestra': muestra, 'plan': planear,
            'aprender': aprender, 'banco': medir}[accion](solicitud)


def con_estado(engine, accion, entrada=None, execute=False, salida=None, leer=None):
    if accion == 'cliente':
        return memoria.ver(engine)
    if accion == 'exportar':
        documento = memoria.exportar(engine)
        if not salida:
            return documento
        import json
        contenido = json.dumps(documento, ensure_ascii=False, indent=1).encode('utf-8')
        fd = os.open(Path(salida).expanduser(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as archivo:
            archivo.write(contenido)
        return {'created': salida, 'bytes': len(contenido), 'aviso': 'Contiene datos del cliente; no lo subas a Git.'}
    if accion == 'ads':
        return memoria.ads(engine, leer(entrada) if entrada else None)
    if not entrada:
        raise VerdugoError('Esta acción requiere una entrada')
    if accion == 'registrar':
        return memoria.registrar(engine, leer(entrada), execute)
    return memoria.importar(engine, leer(entrada), execute)


def herramienta(nombre, args, engine=None):
    if nombre == 'verdugo_cerebro_buscar':
        return buscar(args.get('consulta'), args.get('tema'), args.get('limite', 10))
    if nombre == 'verdugo_cerebro_revisar':
        return revisar(args['pieza'])
    if nombre == 'verdugo_cerebro_pronostico':
        return comparar(args['solicitud'])
    if nombre == 'verdugo_cerebro_plan':
        return planear(args['solicitud'])
    if nombre == 'verdugo_cerebro_juez':
        return _juez(args['solicitud'])
    if nombre == 'verdugo_cerebro_escritor':
        return _escritor(args['solicitud'], engine)
    if nombre == 'verdugo_cerebro_cliente':
        return memoria.ver(engine)
    if nombre == 'verdugo_cerebro_ads':
        return memoria.ads(engine, args.get('solicitud'))
    if nombre == 'verdugo_cerebro_registrar':
        return memoria.registrar(engine, args['registro'], args.get('execute', False))
    raise VerdugoError('Unknown tool')
