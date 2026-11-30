"""Escritor en bucle. Arma el encargo para que un modelo reescriba la pieza y
valida cada borrador con reglas duras: sin promesas, dentro de límites, con la
marca, sin palabras prohibidas, sin cifras inventadas y sin empeorar la revisión.
El modelo escribe; el código decide si pasa. Gemelo en web/cerebro.js."""
import re
from ..common import VerdugoError
from .conocimiento import cargar, ficha
from .juez import _normal, bloque_pieza
from .revisor import revisar
from .texto import coincidencias, es_numero, tokens

CORCHETES = re.compile(r'\[([^\]\n]{1,80})\]')
CAMPOS = {'marca': 80, 'giro': 80, 'voz': 300, 'publico': 300}
LISTAS = {'ofertas': (10, 200), 'datos': (20, 200), 'prohibidas': (30, 40)}


def validar_perfil(perfil):
    if perfil is None:
        return {}
    if not isinstance(perfil, dict):
        raise VerdugoError('perfil debe ser un objeto')
    salida = {}
    for clave, valor in perfil.items():
        if clave in CAMPOS:
            if not isinstance(valor, str) or len(valor) > CAMPOS[clave]:
                raise VerdugoError('%s debe ser texto de hasta %d caracteres' % (clave, CAMPOS[clave]))
            if valor.strip():
                salida[clave] = valor.strip()
        elif clave in LISTAS:
            maximo, largo = LISTAS[clave]
            if (not isinstance(valor, list) or len(valor) > maximo
                    or any(not isinstance(x, str) or len(x) > largo for x in valor)):
                raise VerdugoError('%s debe ser una lista de hasta %d textos de %d caracteres' % (clave, maximo, largo))
            limpio = [x.strip() for x in valor if x.strip()]
            if limpio:
                salida[clave] = limpio
        else:
            raise VerdugoError('Campo de perfil desconocido: ' + str(clave)[:40])
    return salida


def _fallas_previas(fallas):
    if fallas is None:
        return []
    if not isinstance(fallas, list) or len(fallas) > 12 or any(not isinstance(f, str) or len(f) > 400 for f in fallas):
        raise VerdugoError('fallas debe ser una lista de hasta 12 textos')
    return [f.strip() for f in fallas if f.strip()]


def encargo(pieza, perfil=None, fallas=None):
    base, pieza = _normal(pieza)
    perfil, previas = validar_perfil(perfil), _fallas_previas(fallas)
    j = cargar('juez')
    pendientes = [r for e in ('alerta', 'falta', 'parcial') for r in base['revisiones'] if r['estado'] == e]
    ids = []
    for r in pendientes:
        for f in r['fichas']:
            if f not in ids:
                ids.append(f)
    partes = list(j['instrucciones_escritor'])
    if perfil:
        partes += ['', 'PERFIL DEL NEGOCIO:']
        nombres = {'marca': 'Marca', 'giro': 'Giro', 'voz': 'Voz de marca', 'publico': 'Público',
                   'ofertas': 'Ofertas reales', 'datos': 'Datos comprobables', 'prohibidas': 'Palabras prohibidas'}
        for clave in ('marca', 'giro', 'voz', 'publico', 'ofertas', 'datos', 'prohibidas'):
            if clave in perfil:
                valor = perfil[clave]
                partes.append('%s: %s' % (nombres[clave], '; '.join(valor) if isinstance(valor, list) else valor))
    if previas:
        partes += ['', 'EL BORRADOR ANTERIOR FALLÓ POR ESTO, CORRÍGELO PRIMERO:'] + ['- ' + f for f in previas]
    if pendientes:
        partes += ['', 'QUÉ MEJORAR, EN ESTE ORDEN:'] + ['- %s: %s' % (r['titulo'], r['mensaje']) for r in pendientes]
    if ids:
        partes += ['', 'PRINCIPIOS QUE DEBE RESPETAR:']
        for i in ids[:6]:
            f = ficha(i)
            partes.append('- %s. %s' % (f['titulo'], f['principio']))
    if pieza['canal'] == 'busqueda':
        partes += ['', 'LÍMITES: de 8 a 15 títulos de máximo 30 caracteres cada uno; de 2 a 4 descripciones de máximo 90 caracteres. Cada título con una idea distinta. La marca en al menos un título.']
        formato = '{"titulos": ["..."], "descripciones": ["..."], "cambios": ["qué cambiaste y por qué, en una frase"]}'
    else:
        formato = '{"texto": "la pieza completa reescrita", "cambios": ["qué cambiaste y por qué, en una frase"]}'
    partes += ['', bloque_pieza(pieza), '', 'Responde solo con JSON válido, sin texto antes ni después, con esta forma:', formato]
    return {'canal': pieza['canal'], 'prompt': '\n'.join(partes), 'formato': formato,
            'pendientes': [r['id'] for r in pendientes], 'fichas': ids[:6]}


def _numeros(texto):
    return [t for t in tokens(CORCHETES.sub(' ', texto)) if es_numero(t)]


def validar(pieza, borrador, perfil=None):
    antes, pieza = _normal(pieza)
    perfil = validar_perfil(perfil)
    j = cargar('juez')['mensajes']
    marca = pieza.get('marca') or perfil.get('marca') or ''
    nueva = {'canal': pieza['canal']}
    if marca:
        nueva['marca'] = marca
    forma = isinstance(borrador, dict)
    if forma and pieza['canal'] == 'busqueda':
        t, d = borrador.get('titulos'), borrador.get('descripciones')
        forma = (isinstance(t, list) and isinstance(d, list) and all(isinstance(x, str) for x in t + d)
                 and len(t) <= 40 and len(d) <= 40)
        if forma:
            nueva['titulos'], nueva['descripciones'] = t, d
    elif forma:
        forma = isinstance(borrador.get('texto'), str)
        if forma:
            nueva['texto'] = borrador['texto']
    try:
        despues = revisar(nueva) if forma else None
    except VerdugoError:
        despues = None
    if despues is None:
        return {'aprobado': False, 'fallas': [{'id': 'forma', 'mensaje': j['fallo-forma']}], 'pendientes_dato': [],
                'antes': {'cumple': antes['resumen']['cumple'], 'aplicables': antes['resumen']['aplicables']},
                'despues': None, 'revision': None}
    nueva_pieza = _normal(nueva)[1]
    texto = '\n'.join(nueva_pieza['_titulos'] + nueva_pieza['_descripciones']) if pieza['canal'] == 'busqueda' else nueva['texto']
    estados = {r['id']: r['estado'] for r in despues['revisiones']}
    fallas = []
    if estados.get('sin-promesas') == 'alerta':
        fallas.append({'id': 'promesa', 'mensaje': j['fallo-promesa']})
    if pieza['canal'] == 'busqueda' and (estados.get('rsa-largo') == 'falta'
                                         or estados.get('rsa-titulos') in ('falta', 'alerta')
                                         or estados.get('rsa-descripciones') in ('falta', 'alerta')):
        fallas.append({'id': 'limite', 'mensaje': j['fallo-limite']})
    if marca and 'falta' in (estados.get('marca-presente'), estados.get('rsa-marca')):
        fallas.append({'id': 'marca', 'mensaje': j['fallo-marca']})
    toks = tokens(texto)
    if perfil.get('prohibidas'):
        patrones = [' '.join(tokens(p)) for p in perfil['prohibidas'] if tokens(p)]
        halladas = coincidencias(patrones, toks, '')
        if halladas:
            fallas.append({'id': 'prohibida', 'mensaje': j['fallo-prohibida'].replace('{lista}', ', '.join(halladas[:6]))})
    fuente = [texto_original(pieza)] + [perfil.get(k, '') for k in ('marca', 'giro', 'voz', 'publico')]
    fuente += perfil.get('ofertas', []) + perfil.get('datos', [])
    conocidos = set(_numeros('\n'.join(fuente)))
    nuevos = []
    for n in _numeros(texto):
        if n not in conocidos and n not in nuevos:
            nuevos.append(n)
    if nuevos:
        fallas.append({'id': 'numero', 'mensaje': j['fallo-numero'].replace('{lista}', ', '.join(nuevos[:6]))})
    if despues['resumen']['cumple'] < antes['resumen']['cumple']:
        fallas.append({'id': 'empeora', 'mensaje': j['fallo-empeora']})
    pendientes = []
    for m in CORCHETES.findall(texto):
        if m.strip() and m.strip() not in pendientes:
            pendientes.append(m.strip())
    return {'aprobado': not fallas, 'fallas': fallas, 'pendientes_dato': pendientes[:10],
            'antes': {'cumple': antes['resumen']['cumple'], 'aplicables': antes['resumen']['aplicables']},
            'despues': {'cumple': despues['resumen']['cumple'], 'aplicables': despues['resumen']['aplicables']},
            'revision': despues, 'mensaje': j['aprobado'] if not fallas else None}


def texto_original(pieza):
    if pieza['canal'] == 'busqueda':
        return '\n'.join(pieza['_titulos'] + pieza['_descripciones'])
    return pieza['texto']
