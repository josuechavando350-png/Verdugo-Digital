"""La oferta visible del sitio: contacto, precios, servicios, llamadas a la acción y señales de confianza.

Todo sale del HTML con expresiones acotadas. Son pistas con su fragmento de
evidencia, no una lectura semántica completa del negocio.
"""
import re
from urllib.parse import parse_qs, unquote, urlsplit

from .lectura import limpiar

TELEFONO = re.compile(r'(?<![\d/])(?:\+?52[\s.-]?)?(?:1[\s.-]?)?\(?\d{2,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?![\d/])')
CORREO = re.compile(r'\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}\b')
PRECIO = re.compile(r'(?:\$\s?\d{1,3}(?:[,.]\d{3})+(?:\.\d{2})?|\$\s?\d{2,7}(?:\.\d{2})?|'
                    r'\b\d{1,3}(?:,\d{3})+(?:\.\d{2})?\s?(?:MXN|mxn|pesos)|\b\d{3,7}\s?(?:MXN|mxn|pesos))'
                    r'(?:\s?(?:MXN|mxn|pesos|\+\s?IVA|IVA incluido))?')
CTA = re.compile(r'\b(agend|reserv|cotiz|llam|cont[aá]ct|escr[ií]be|whatsapp|consulta|solicit|compr|'
                 r'pid[ea]|inscr[ií]b|descarg|pregunt|habla|cita|presupuesto|empieza|comienza|'
                 r'quiero|obt[eé]n|recibe|prueba gratis)', re.I)
OFERTA_ENTRADA = re.compile(
    r'((?:primera\s+)?(?:consulta|cita|asesor[ií]a|valoraci[oó]n|diagn[oó]stico|cotizaci[oó]n|'
    r'evaluaci[oó]n|revisi[oó]n|clase|sesi[oó]n|auditor[ií]a)\s+(?:inicial\s+)?'
    r'(?:gratis|gratuita|gratuito|sin\s+costo|de\s+cortes[ií]a)|\d{1,2}\s?%\s+de\s+descuento|'
    r'meses\s+sin\s+intereses)', re.I)
EXPERIENCIA = re.compile(r'((?:m[aá]s\s+de\s+)?\+?\s?\d{1,3}\s+a[nñ]os\s+de\s+(?:experiencia|trayectoria)|'
                         r'(?:m[aá]s\s+de\s+|\+\s?)\d[\d,.]*\s+(?:clientes|casos|pacientes|proyectos|'
                         r'asuntos|juicios|familias|empresas|alumnos)\b|desde\s+(?:19|20)\d{2})', re.I)
TESTIMONIOS = re.compile(r'\b(testimonio|opiniones de|rese[nñ]as|lo que dicen|nuestros clientes dicen|'
                         r'casos de [eé]xito|calificaci[oó]n de)', re.I)
CERTIFICACION = re.compile(r'\b(c[eé]dula profesional|certificad[oa]s?|certificaci[oó]n|colegio de|'
                           r'barra mexicana|miembro de|acreditad[oa]|consejo mexicano|iso\s?9001|'
                           r'egresad[oa] de|maestr[ií]a en|doctorado en|especialidad en)', re.I)
GARANTIA = re.compile(r'\bgarant[ií]a|garantizad[oa]', re.I)
PRIVACIDAD = re.compile(r'aviso\s+de\s+privacidad|pol[ií]tica\s+de\s+privacidad', re.I)
EQUIPO = re.compile(r'\b(nuestro equipo|el equipo|qui[eé]nes somos|nosotros|socios|staff|'
                    r'nuestros (?:abogados|doctores|especialistas|arquitectos|asesores))\b', re.I)
DIRECCION = re.compile(r'(?:C\.?\s?P\.?\s?\d{5}|\bCol(?:onia|\.)\s+[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+|'
                       r'\b(?:Av(?:enida|\.)?|Calle|Blvd\.?|Boulevard|Calzada|Paseo)\s+[A-ZÁÉÍÓÚÑ0-9][^,.;]{2,40}'
                       r'(?:\s(?:No\.?|#)\s?\d+|\s\d{1,5}))')
HORARIO = re.compile(r'\b(lunes\s+a\s+(?:viernes|s[aá]bado|domingo)|horario(?:s)?\s+de\s+atenci[oó]n|'
                     r'abierto\s+(?:las\s+)?24|24\s?/\s?7|\d{1,2}(?::\d{2})?\s?(?:a\.?\s?m\.?|hrs?)\s?a\s?'
                     r'\d{1,2}(?::\d{2})?\s?(?:p\.?\s?m\.?|hrs?))', re.I)
GENERICOS = re.compile(r'^(inicio|home|contacto|cont[aá]ctanos|nosotros|blog|aviso de privacidad|'
                       r'pol[ií]tica|t[eé]rminos|men[uú]|buscar|ver m[aá]s|leer m[aá]s|siguiente|anterior|'
                       r'facebook|instagram|twitter|linkedin|youtube|tiktok|whatsapp|llamar|enviar|'
                       r'mapa del sitio|preguntas frecuentes|faq|ubicaci[oó]n|s[ií]guenos|redes sociales)$', re.I)
NO_SERVICIO = re.compile(r'^(testimonio|opiniones|lo que dicen|nuestro equipo|nuestros clientes|qu[eé] hacer|'
                         r'c[oó]mo|por qu[eé]|preguntas|cont[aá]ct|ubicaci[oó]n|horario|bienvenid|blog|'
                         r'art[ií]culos|noticias|s[ií]guenos|aviso|qui[eé]nes somos|nosotros|cl[ií]entes)', re.I)
PALABRAS_SERVICIO = re.compile(r'servicio|especialidad|[aá]reas? de|tratamiento|practica|pr[aá]ctica|'
                               r'soluciones|qu[eé] hacemos|productos', re.I)


def _fragmento(texto, m, margen=50):
    """Fragmento alrededor del hallazgo, cortado en límites de palabra."""
    inicio, fin = max(0, m.start() - margen), min(len(texto), m.end() + margen)
    if inicio > 0:
        espacio = texto.find(' ', inicio, m.start())
        inicio = espacio + 1 if espacio != -1 else inicio
    if fin < len(texto):
        espacio = texto.rfind(' ', m.end(), fin)
        fin = espacio if espacio != -1 else fin
    return limpiar(('…' if inicio > 0 else '') + texto[inicio:fin] + ('…' if fin < len(texto) else ''), 170)


def _primero(patron, texto, margen=50):
    m = patron.search(texto)
    return _fragmento(texto, m, margen) if m else None


def _digitos(valor):
    return re.sub(r'\D', '', valor)


def _telefono_valido(digitos):
    if digitos.startswith('521') and len(digitos) == 13:
        digitos = digitos[3:]
    elif digitos.startswith('52') and len(digitos) == 12:
        digitos = digitos[2:]
    if len(digitos) != 10 or len(set(digitos)) < 3:
        return None
    return digitos


def extraer(documentos):
    """`documentos` es la lista de páginas leídas (la portada primero)."""
    telefonos, whatsapp, correos, precios, ctas, servicios = {}, {}, {}, [], [], []
    for doc in documentos:
        for enlace in doc['enlaces']:
            href = enlace.get('crudo') or ''
            if href.lower().startswith('tel:'):
                numero = _telefono_valido(_digitos(unquote(href[4:])))
                if numero:
                    telefonos.setdefault(numero, 'enlace tel: «%s»' % (enlace.get('texto') or href)[:60])
            elif href.lower().startswith('mailto:'):
                correo = unquote(href[7:].split('?')[0]).strip().lower()
                if CORREO.fullmatch(correo):
                    correos.setdefault(correo, 'enlace mailto')
            destino = enlace.get('href') or ''
            if re.search(r'wa\.me/|whatsapp\.com/send', destino, re.I):
                partes = urlsplit(destino)
                numero = _digitos(partes.path.rsplit('/', 1)[-1]) or _digitos(
                    (parse_qs(partes.query).get('phone') or [''])[0])
                numero = _telefono_valido(numero) or (numero[:15] if numero else 'sin número')
                whatsapp.setdefault(numero, 'enlace «%s»' % (enlace.get('texto') or 'WhatsApp')[:60])
            texto_enlace = enlace.get('texto') or ''
            if texto_enlace and len(texto_enlace) <= 60 and CTA.search(texto_enlace):
                ctas.append(texto_enlace)
        for boton in doc['botones']:
            if len(boton) <= 60 and CTA.search(boton):
                ctas.append(boton)
        texto = doc['texto']
        for m in TELEFONO.finditer(texto):
            numero = _telefono_valido(_digitos(m.group()))
            if numero:
                telefonos.setdefault(numero, 'texto «%s»' % _fragmento(texto, m, 20))
        for m in CORREO.finditer(texto):
            correos.setdefault(m.group().lower(), 'texto')
        for m in PRECIO.finditer(texto):
            if len(precios) < 25:
                precios.append({'precio': limpiar(m.group(), 40), 'contexto': _fragmento(texto, m, 60),
                                'pagina': doc['url']})
        es_servicios = bool(PALABRAS_SERVICIO.search(doc['url'] + ' ' + doc['titulo']))
        candidatos = doc['encabezados']['h2'] + doc['encabezados']['h3']
        if es_servicios:
            candidatos += doc['items_lista'][:60]
        for candidato in candidatos:
            palabras = len(candidato.split())
            if 1 <= palabras <= 9 and 3 <= len(candidato) <= 80 and not GENERICOS.match(candidato) \
                    and not NO_SERVICIO.match(candidato) and not candidato.endswith('?'):
                servicios.append(candidato)
    todo = ' '.join(doc['texto'] for doc in documentos)

    def unicos(valores, maximo):
        vistos, salida = set(), []
        for v in valores:
            if v.lower() not in vistos:
                vistos.add(v.lower()); salida.append(v)
        return salida[:maximo]

    pie = ' '.join(e.get('texto') or '' for doc in documentos for e in doc['enlaces'])
    return {
        'telefonos': [{'numero': n, 'evidencia': e} for n, e in list(telefonos.items())[:8]],
        'whatsapp': [{'numero': n, 'evidencia': e} for n, e in list(whatsapp.items())[:5]],
        'correos': [{'correo': c, 'evidencia': e} for c, e in list(correos.items())[:5]],
        'precios': precios,
        'servicios': unicos(servicios, 20),
        'ctas': unicos(ctas, 12),
        'oferta_entrada': unicos((m.group().strip() for m in OFERTA_ENTRADA.finditer(todo)), 6),
        'experiencia': unicos((limpiar(m.group(), 80) for m in EXPERIENCIA.finditer(todo)), 6),
        'testimonios': _primero(TESTIMONIOS, todo),
        'certificaciones': _primero(CERTIFICACION, todo),
        'garantia': _primero(GARANTIA, todo),
        'privacidad': _primero(PRIVACIDAD, todo + ' ' + pie),
        'equipo': _primero(EQUIPO, todo + ' ' + pie),
        'direccion': _primero(DIRECCION, todo, 40),
        'horario': _primero(HORARIO, todo, 40),
    }
