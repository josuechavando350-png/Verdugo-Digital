"""Fichas de conocimiento con fuente. Solo lectura: nada aquí llama a la red."""
import json
from functools import lru_cache
from pathlib import Path
from ..common import VerdugoError
from .texto import tokens

DATOS = Path(__file__).with_name('datos')
VACIAS = {'de', 'la', 'el', 'los', 'las', 'en', 'que', 'por', 'para', 'con', 'una', 'un', 'del', 'como', 'mas', 'se', 'lo', 'al', 'es', 'su', 'mi', 'tu', 'no'}
ESTADOS_POR_TIPO = {
    'inicio': {'cumple', 'parcial', 'falta'}, 'lexico': {'cumple', 'parcial', 'falta'},
    'final': {'cumple', 'parcial', 'falta'}, 'marca': {'cumple', 'parcial', 'falta', 'sin-dato'},
    'concreto': {'cumple', 'parcial', 'falta'}, 'prohibido': {'cumple', 'alerta'},
    'oraciones': {'cumple', 'parcial', 'falta'}, 'duracion': {'cumple', 'parcial', 'falta'},
    'longitud': {'cumple', 'parcial', 'falta'}, 'recordatorio': {'info'},
    'rsa_cantidad': {'cumple', 'parcial', 'falta', 'alerta'}, 'rsa_largo': {'cumple', 'falta', 'sin-dato'},
    'rsa_variedad': {'cumple', 'parcial', 'falta', 'sin-dato'}, 'rsa_especifico': {'cumple', 'parcial', 'falta'},
    'rsa_marca': {'cumple', 'parcial', 'falta', 'sin-dato'}}


@lru_cache(maxsize=None)
def cargar(nombre):
    return json.loads((DATOS / (nombre + '.json')).read_text(encoding='utf-8'))


def fichas():
    return cargar('conocimiento')['fichas']


def ficha(identificador):
    for item in fichas():
        if item['id'] == identificador:
            return item
    raise VerdugoError('Ficha desconocida')


def _resumen(item, puntos=None):
    salida = {k: item[k] for k in ('id', 'tema', 'titulo', 'principio', 'nivel', 'limites')}
    salida['fuentes'] = [f['url'] for f in item['fuentes']]
    if puntos is not None:
        salida['puntos'] = puntos
    return salida


def buscar(consulta=None, tema=None, limite=10):
    datos = cargar('conocimiento')
    if tema is not None and tema not in datos['temas']:
        raise VerdugoError('Tema desconocido; usa uno de: ' + ', '.join(datos['temas']))
    if type(limite) is not int or not 1 <= limite <= 50:
        raise VerdugoError('limite debe ser un entero de 1 a 50')
    if consulta is not None and (not isinstance(consulta, str) or len(consulta) > 200):
        raise VerdugoError('consulta debe ser texto de hasta 200 caracteres')
    candidatas = [f for f in datos['fichas'] if tema is None or f['tema'] == tema]
    claves = [t for t in tokens(consulta or '') if len(t) >= 3 and t not in VACIAS]
    if not claves:
        return [_resumen(f) for f in candidatas[:limite]]
    puntuadas = []
    for orden, item in enumerate(candidatas):
        campos = ((3, item['titulo']), (2, item['principio']), (1, ' '.join(item['aplicar'])),
                  (1, item['medir']), (1, datos['temas'][item['tema']]))
        puntos = 0
        for clave in claves:
            raiz = clave[:max(4, len(clave) - 2)]
            for peso, campo in campos:
                if any(t.startswith(raiz) for t in tokens(campo)):
                    puntos += peso
        if puntos:
            puntuadas.append((-puntos, orden, item, puntos))
    puntuadas.sort(key=lambda fila: fila[:2])
    return [_resumen(item, puntos) for _, _, item, puntos in puntuadas[:limite]]


def validar():
    """Problemas de integridad de los datos. Lista vacía significa datos coherentes."""
    con, reg, plan = cargar('conocimiento'), cargar('reglas'), cargar('plan')
    problemas, ids = [], set()
    for item in con['fichas']:
        marca = item.get('id', '?')
        for campo in ('id', 'tema', 'titulo', 'principio', 'nivel', 'aplicar', 'medir', 'limites', 'fuentes'):
            if campo not in item or item[campo] in ('', None):
                problemas.append('%s: falta %s' % (marca, campo))
        if marca in ids:
            problemas.append('%s: id repetido' % marca)
        ids.add(marca)
        if item.get('tema') not in con['temas']:
            problemas.append('%s: tema desconocido' % marca)
        if item.get('nivel') not in con['niveles']:
            problemas.append('%s: nivel desconocido' % marca)
        if not item.get('aplicar'):
            problemas.append('%s: sin forma de aplicarlo' % marca)
        fuentes = item.get('fuentes', [])
        if item.get('nivel') == 'metodo-propio':
            if not item.get('apoyo'):
                problemas.append('%s: método propio sin fichas de apoyo' % marca)
        elif not fuentes:
            problemas.append('%s: sin fuente' % marca)
        for fuente in fuentes:
            if not str(fuente.get('url', '')).startswith('https://'):
                problemas.append('%s: fuente sin URL https' % marca)
            if type(fuente.get('anio')) is not int or not fuente.get('titulo') or not fuente.get('autores'):
                problemas.append('%s: fuente incompleta' % marca)
    for item in con['fichas']:
        for apoyo in item.get('apoyo', []):
            if apoyo not in ids:
                problemas.append('%s: apoyo inexistente %s' % (item['id'], apoyo))
    vistos = set()
    for regla in reg['reglas']:
        marca = regla.get('id', '?')
        if marca in vistos:
            problemas.append('%s: regla repetida' % marca)
        vistos.add(marca)
        esperados = ESTADOS_POR_TIPO.get(regla.get('tipo'))
        if esperados is None:
            problemas.append('%s: tipo desconocido' % marca)
        elif set(regla.get('mensajes', {})) != esperados:
            problemas.append('%s: mensajes no coinciden con los estados del tipo' % marca)
        for canal in regla.get('canales', []):
            if canal not in reg['canales']:
                problemas.append('%s: canal desconocido %s' % (marca, canal))
        for clave in ('lexico', 'contra', 'relleno', 'genericos', 'accion'):
            if regla.get(clave) and regla[clave] not in reg['lexicos']:
                problemas.append('%s: léxico desconocido %s' % (marca, regla[clave]))
        for senal in regla.get('senales', []):
            if senal not in reg['senales']:
                problemas.append('%s: señal desconocida %s' % (marca, senal))
        if regla.get('origen') not in ('evidencia', 'casa'):
            problemas.append('%s: origen desconocido' % marca)
        if regla.get('origen') == 'evidencia' and not regla.get('fichas'):
            problemas.append('%s: dice evidencia y no cita fichas' % marca)
        for ref in regla.get('fichas', []):
            if ref not in ids:
                problemas.append('%s: ficha inexistente %s' % (marca, ref))
    for nombre, lista in reg['lexicos'].items():
        for patron in lista:
            if not patron.startswith('=') and ' '.join(tokens(patron.rstrip('*'))) != patron.rstrip('*'):
                problemas.append('léxico %s: patrón sin normalizar %s' % (nombre, patron))
    referencias = list(plan['reparto_fichas']) + list(plan['experimento']['fichas'])
    for canal in plan['canales'].values():
        referencias += canal['fichas']
    for pilar in plan['pilares']:
        referencias += pilar['fichas']
    referencias += [b['ficha'] for b in plan['bases']] + [a['ficha'] for a in plan['advertencias'] if a['ficha']]
    for ref in referencias:
        if ref not in ids:
            problemas.append('plan: ficha inexistente %s' % ref)
    for base in plan['bases']:
        if base['canales'] != 'todos' and any(c not in plan['canales'] for c in base['canales']):
            problemas.append('plan: base con canal desconocido %s' % base['id'])
    for objetivo in plan['objetivos'].values():
        if objetivo['marca'] + objetivo['activacion'] != 100:
            problemas.append('plan: reparto que no suma 100')
    juez = cargar('juez')
    por_id = {r['id']: r for r in reg['reglas']}
    for ident in juez['preguntas']:
        if ident not in por_id:
            problemas.append('juez: pregunta para regla inexistente %s' % ident)
        elif not {'cumple', 'parcial', 'falta'} <= set(por_id[ident]['mensajes']):
            problemas.append('juez: la regla %s no tiene mensajes para cumple, parcial y falta' % ident)
    for d, info in juez['atributos'].items():
        if not info.get('valores') or not isinstance(info.get('auto'), bool):
            problemas.append('juez: atributo incompleto %s' % d)
    return problemas


def estado():
    con, reg = cargar('conocimiento'), cargar('reglas')
    por_tema, por_nivel, fuentes = {}, {}, set()
    for item in con['fichas']:
        por_tema[item['tema']] = por_tema.get(item['tema'], 0) + 1
        por_nivel[item['nivel']] = por_nivel.get(item['nivel'], 0) + 1
        fuentes.update(f['url'] for f in item['fuentes'])
    return {'fichas': len(con['fichas']), 'fuentes': len(fuentes), 'por_tema': por_tema, 'por_nivel': por_nivel,
            'reglas': len(reg['reglas']), 'canales': list(reg['canales']), 'revisado': con['revisado'],
            'problemas': validar(), 'red': False,
            'escritura': 'Solo «registrar» e «importar» con execute y rol operador, en el estado local del tenant.',
            'juez': {'reglas': len(cargar('juez')['preguntas']), 'atributos': list(cargar('juez')['atributos'])},
            'limites': ['No mide actividad cerebral; aplica hallazgos publicados y pronostica con conducta temprana.',
                        'No predice viralidad ni ventas; la revisión dice qué falta en el texto.',
                        'El juez y el escritor necesitan un modelo que conteste; el código solo verifica.',
                        'No envía mensajes ni inicia campañas.']}
