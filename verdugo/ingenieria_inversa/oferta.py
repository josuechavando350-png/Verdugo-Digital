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
                         r'asuntos|juicios|familias|empresas|alumnos|obras|metros)\b|desde\s+(?:19|20)\d{2}|'
                         r'fundad[oa]\s+en\s+(?:19|20)\d{2})', re.I)
TESTIMONIOS = re.compile(r'\b(testimonio|opiniones de|rese[nñ]as|lo que dicen|nuestros clientes dicen|'
                         r'casos de [eé]xito|calificaci[oó]n de)', re.I)
CERTIFICACION = re.compile(r'\b(c[eé]dula(?: profesional)?(?: n[uú]m\.?| no\.?)?\s*:?\s*\d{6,8}|c[eé]dula profesional|'
                           r'certificad[oa]s? (?:por|en|ante|como)|certificaci[oó]n (?:en|como|de|ante)|'
                           r'colegio de (?:abogados|arquitectos|m[eé]dicos|contadores|ingenieros|notarios)|'
                           r'barra mexicana|miembro (?:activo |titular )?de|acreditad[oa] (?:por|ante)|'
                           r'consejo mexicano|iso\s?9001|egresad[oa] de|maestr[ií]a en|doctorado en|'
                           r'especialidad en|leed\s+(?:ap|green)|perito (?:en|valuador))', re.I)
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
                         r'art[ií]culos|noticias|s[ií]guenos|aviso|qui[eé]nes somos|nosotros|cl[ií]entes|'
                         r'(nuestros )?servicios$|(nuestros )?proyectos( destacados)?$|portafolio|portfolio|more$|'
                         r'm[aá]s$|con[oó]cenos|nuestro proceso|b[uú]scanos|en los medios|descripci[oó]n$|'
                         r'detalles|hagamos|solicita|cotiza|lo que debe|n[uú]meros de contacto|correo|oficinas|'
                         r'en horario|para emergencias|emergencias|empieza|elige|encuentra|galer[ií]a|'
                         r'inicio|home|men[uú]|\d+\.\s)', re.I)
SERVICIO_RUTA = re.compile(r'/(servicios?|areas?(-de-practica)?|practica|especialidad(es)?|tratamientos?|'
                           r'soluciones|que-hacemos|interiorismo|arquitectura|diseno|derecho|defensa|amparo)[^/]*/'
                           r'(?!$)|/(servicio|area|especialidad|tratamiento)[-/]', re.I)
# Opciones de un formulario («¿cuánto tienes para el proyecto?»), no precios que el negocio cobra.
PRESUPUESTO = re.compile(r'selecciona|elige una|opci[oó]n|tu presupuesto|cu[aá]nto (tienes|planeas|deseas) '
                         r'(para|invertir)|inversi[oó]n (estimada|aproximada)', re.I)
EXTREMO = re.compile(r'(?:menos|m[aá]s) de\s*$', re.I)
# Un monto es precio solo si el texto de alrededor habla de cobrar; si habla de multas, UMA o cuotas
# del gobierno, es un monto mencionado (por ejemplo en un artículo), no lo que cobra el negocio.
CONTEXTO_PRECIO = re.compile(r'desde|cuesta|costo|precio|honorario|tarifa|paquete|planes?\b|consulta|asesor[ií]a|'
                             r'sesi[oó]n|pago|incluye|\biva\b|por (m²|m2|metro|hora|espacio|habitaci[oó]n|mes)|'
                             r'/m²|/m2|/mes|al mes|cotiza|anticipo|inversi[oó]n|servicio|proyecto|visita|planos|'
                             r'mensualidad|meses sin intereses|cobr|rango|zona \d|adicional|m²|\bm2\b|b[aá]sic|'
                             r'est[aá]ndar|ampliad|complet|premium|\+\s*\$|reporte|dise[nñ]o', re.I)
CONTEXTO_MONTO = re.compile(r'\buma\b|multa|sanci[oó]n|\bpenas?\b|prisi[oó]n|\ba[nñ]os?\b|\bdof\b|inegi|'
                            r'salario m[ií]nimo|cuotas?\s+(20\d\d|del|de derechos)|gravamen|saldo|ingresos|'
                            r'fraude|reparaci[oó]n del da[nñ]o|fianza|caución|robo|defraud', re.I)
PROYECTO_DETALLE = re.compile(r'/(proyectos?|projects?|portafolio|portfolio|obras?|galer[ií]a|gallery|blog|'
                              r'art[ií]culos|noticias|press|prensa|casos?(?:-de-exito)?)/[^/?#]+/[^/?#]+', re.I)
VER_PROYECTO = re.compile(r'\b(ver|view|see)\s+(el\s+)?(proyecto|project|caso|art[ií]culo|nota)\b', re.I)
CTA_INICIO = re.compile(r'^(ver|ir a|leer|lee|conoce|descubre|saber|m[aá]s informaci[oó]n|agenda|agendar|'
                        r'solicita|cotiza|llama|escr[ií]be|cont[aá]cta|env[ií]a|haz clic|clic|click|explora|'
                        r'todos los|todas las|see|view|read|learn|more|get|book|shop|compra|descarga)\b', re.I)
NO_SERVICIO_EXTRA = re.compile(r'^(especialidades|especializaciones|especialistas|por \w+|honorarios|precios|'
                               r'tarifas|para (clientes|especialistas|empresas|negocios)|entiende|reconocimientos|'
                               r'english|espa[nñ]ol|sobre nosotros|about|categor[ií]as|lo m[aá]s|compara|'
                               r'qu[eé]\s|equipo|links|enlaces|recursos|proyecto destacado|close|open|'
                               r'navegaci[oó]n|volver|saltar|ir al|skip|sitio$|social$|spanish|pr[oó]ximamente|'
                               r'nuestros n[uú]meros|palabras de|todo lo que|nuestro trabajo|insp[ií]rate|'
                               r'[aá]reas$|el despacho$|el estudio$|la firma$|socios|publicaciones|'
                               r'lic\.|licenciad[oa]|arq\.|mtr[oa]\.?\s|dr[a]?\.\s|direcci[oó]n$|address|'
                               r'office|contact|llamada$|messenger|formulario|experiencia|empresa$|servicios y|'
                               r'a[nñ]os de|[ií]ndice$|de d[oó]nde|para (entender|saber|elegir)|urgente$|'
                               r'\w+(ar|er|ir)$)', re.I)
NOMBRES = frozenset('''
alejandra alejandro alexa alexis alfonso alicia alma ana andrea andres angel angela antonio arturo beatriz
carla carlos carmen carolina cecilia cesar claudia cristina daniel daniela david diana diego eduardo elena
elizabeth enrique ernesto esteban eva fabiola federico felipe fernanda fernando francisco gabriel gabriela
gerardo guadalupe guillermo gustavo hector hugo ignacio irma isabel ivan javier jesus jimena joaquin jorge
jose josefina juan julia julio karen karla laura leonardo leticia lorena lucia luis luisa manuel marco
marcos margarita maria mariana mario marisol marta martha mauricio miguel monica natalia norma oscar
pablo patricia paola paulina pedro rafael ramon ramses raul ricardo roberto rocio rodrigo rosa ruben
salvador samuel santiago sara sergio silvia sofia sonia susana teresa tomas valeria veronica victor
ximena yolanda
'''.split())
APELLIDOS = frozenset('''
aguilar alvarez castillo castro chavez cruz diaz dominguez estrada fernandez flores garcia gomez gonzalez
gutierrez hernandez herrera jimenez lopez martinez mendoza morales moreno navarro ortiz perez ramirez
ramos reyes rios rivera rodriguez rojas romero ruiz salazar sanchez santos solano torres vargas vazquez
villarreal
'''.split())
TITULO_PERSONA = re.compile(r'^(lic|licenciad[oa]|arq|arquitect[oa]|ing|ingenier[oa]|mtr[oa]|maestr[oa]|dr|dra|'
                            r'doctor[a]?|c\.?p)\.?\s+', re.I)
PROYECTO_NOMBRE = re.compile(r'^(casa|obra|depto|departamento|residencia|edificio|torre|loft|penthouse|ph)\b'
                             r'(?!\s+(de|en|para|habitaci))', re.I)
CONCEPTO = re.compile(r'^(el|la|los|las)\s+\w+$', re.I)


LOGO_SOCIO = re.compile(r'\b(partner|socio certificado|certificad[oa]|acreditad[oa]|premier)\b', re.I)


def _logos_de_socio(documentos):
    """Logos de socio (Google Partner, Shopify Partner…) que solo están como imagen con su texto alternativo."""
    vistos = []
    for doc in documentos:
        for imagen in doc.get('imagenes') or []:
            alt = re.sub(r'[-_]+', ' ', imagen.get('alt_texto') or '').strip()
            if LOGO_SOCIO.search(alt) and alt.lower() not in [v.lower() for v in vistos]:
                vistos.append(alt[:50])
    return ('logos: ' + ', '.join(vistos[:6])) if vistos else None


def _monto(precio):
    return re.sub(r'[^\d]', '', precio.split('.')[0] if re.search(r'\.\d{2}\b', precio) else precio)


def _es_persona(texto):
    sin_titulo = TITULO_PERSONA.sub('', texto)
    palabras = [_clave(p) for p in sin_titulo.split()]
    if not 2 <= len(palabras) <= 5 or any(not p[:1].isupper() for p in sin_titulo.split()):
        return bool(TITULO_PERSONA.match(texto))
    return palabras[0] in NOMBRES or palabras[-1] in APELLIDOS or (len(palabras) >= 3 and palabras[-2] in APELLIDOS)


# Frases de venta dirigidas al lector: no son el nombre de un servicio.
FRASE_AL_LECTOR = re.compile(r'\b(tu|tus|su|sus|te|nos|nuestr[oa]s?|usted|ustedes|somos|hacemos|esperamos|'
                             r'creamos|dise[nñ]amos|inicie|inicia|transformad[oa])\b', re.I)
NO_SERVICIO_CONTIENE = re.compile(r'\ben los medios\b|\bprensa\b|\bmxn\b|%|\$|,.*\s.*\s.*\s|'
                                  r'\bseleccion[ea]\b|\bconfirmar\b|\bpagar\b|\bpinterest\b|\bcontacto\b|'
                                  r'\bmessenger\b|^logros$', re.I)
PAGINA_EDITORIAL = re.compile(r'/(blog|art[ií]culos?|noticias|press|prensa|news)(/|$)|'
                              r'privacidad|aviso|t[eé]rminos|terms|cookies|legal-notice', re.I)


def _limpiar_servicio(texto):
    texto = re.sub(r'^[^\w¿¡]+', '', texto or '', flags=re.U)
    texto = re.sub(r'[\s›»→➔>|·•\-–—]+$', '', texto)
    texto = re.sub(r'\s+\d+$', '', texto)  # contadores tipo «Abogado fiscal 282»
    return re.sub(r'\s+', ' ', texto).strip()


def _clave(texto):
    import unicodedata
    base = unicodedata.normalize('NFKD', texto.lower())
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in base if not unicodedata.combining(c))).strip()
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
    if len(digitos) != 10 or len(set(digitos)) < 3 or re.search(r'12345678|87654321|(\d)\1{5}', digitos):
        return None  # números de plantilla («55 1234 5678») no son contacto real
    return digitos


def _servicio_valido(texto, maximo_palabras):
    palabras = len(texto.split())
    return (1 <= palabras <= maximo_palabras and 3 <= len(texto) <= 70 and not GENERICOS.match(texto)
            and not NO_SERVICIO.match(texto) and not NO_SERVICIO_EXTRA.match(texto)
            and not NO_SERVICIO_CONTIENE.search(texto) and not FRASE_AL_LECTOR.search(texto)
            and not PROYECTO_NOMBRE.match(texto) and not CONCEPTO.match(texto) and not _es_persona(texto)
            and not CTA_INICIO.match(texto) and not texto.endswith(('?', '.', ':', '!'))
            and not re.search(r'@|https?://|\d{4,}|[{}]|^\d', texto)
            and bool(re.search(r'[^\W\d_]{3}', texto)))


def _precios_de(texto):
    """Separa precios anunciados de las opciones de presupuesto de un formulario.

    Tres o más montos pegados con «menos de/más de» o «selecciona» cerca son un selector de
    presupuesto; un rango como «entre $15,000 y $50,000» sigue siendo un precio anunciado.
    """
    montos = list(PRECIO.finditer(texto))
    grupos, actual = [], []
    for m in montos:
        if actual and m.start() - actual[-1].end() > 30:
            grupos.append(actual)
            actual = []
        actual.append(m)
    if actual:
        grupos.append(actual)
    for grupo in grupos:
        antes = texto[max(0, grupo[0].start() - 90):grupo[0].start()]
        tramo = texto[grupo[0].start():grupo[-1].end()]
        selector = len(grupo) >= 3 and (PRESUPUESTO.search(antes) or re.search(r'(menos|m[aá]s) de', antes + tramo, re.I))
        for m in grupo:
            cerca = texto[max(0, m.start() - 40):m.start()]
            if selector or PRESUPUESTO.search(cerca) or EXTREMO.search(cerca):
                yield m, 'presupuesto'
                continue
            # Solo la misma oración: una multa en la frase anterior no vuelve monto a un precio.
            antes = re.split(r'[.!?·|]\s', texto[max(0, m.start() - 70):m.start()])[-1]
            despues = re.split(r'[.!?·|]\s', texto[m.end():m.end() + 35])[0]
            alrededor = antes + m.group() + despues
            if CONTEXTO_MONTO.search(alrededor) or not CONTEXTO_PRECIO.search(alrededor):
                yield m, 'monto'
            else:
                yield m, 'precio'


def _servicios_finales(servicios, proyectos, por_enlace=(), marca=''):
    """Ordena por peso, une variantes (mayúsculas, acentos, emoji) y quita proyectos y la marca.

    Si el sitio enlaza al menos tres páginas de servicio, esos enlaces mandan y de los encabezados
    solo quedan los que salen en páginas de servicios (peso 2 o más).
    """
    vistos, salida = set(), []
    estricto = len(por_enlace) >= 3
    for texto, peso in sorted(servicios.items(), key=lambda kv: -kv[1]):
        clave = _clave(texto)
        if not clave or clave in vistos or clave in proyectos:
            continue
        if marca and len(marca) >= 4 and (clave.replace(' ', '') in marca or marca in clave.replace(' ', '')):
            continue  # el nombre del propio negocio
        if estricto and clave not in por_enlace and peso < 2:
            continue
        vistos.add(clave)
        salida.append(texto)
        if len(salida) == 20:
            break
    return salida


def _experiencia_valida(texto):
    m = re.search(r'desde\s+((?:19|20)\d{2})', texto, re.I)
    if m and int(m.group(1)) >= _anio_actual() - 1:
        return False  # suele ser el año del copyright, no la fundación
    return not re.search(r'(?<![\d,.])\+?\s?0\s+(a[nñ]os|clientes|casos|proyectos)', texto, re.I)  # contador animado en 0


def _anio_actual():
    from datetime import date
    return date.today().year


def extraer(documentos):
    """`documentos` es la lista de páginas leídas (la portada primero)."""
    telefonos, whatsapp, correos, precios, presupuestos, ctas, servicios = {}, {}, {}, [], [], [], {}
    montos = []
    proyectos, por_enlace = set(), set()
    marca = _clave(re.sub(r'^www\.', '', urlsplit(documentos[0]['url']).hostname or '').split('.')[0]).replace(' ', '') \
        if documentos else ''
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
            if re.search(r'wa\.me/|wa\.link/|//w\.app/|whatsapp\.com/send|^whatsapp://', destino, re.I):
                partes = urlsplit(destino)
                ultimo = partes.path.strip('/').rsplit('/', 1)[-1]
                numero = _digitos(ultimo) if partes.hostname in ('wa.me', 'www.wa.me') else ''
                numero = numero or _digitos((parse_qs(partes.query).get('phone') or [''])[0])
                if numero:
                    numero = _telefono_valido(numero) or numero[:15]
                elif re.search(r'wa\.link|w\.app|/message/', destino, re.I):
                    numero = 'enlace corto (número no visible)'
                else:
                    numero = None  # enlace para compartir una página, no para contactar
                if numero:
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
        for m, tipo in _precios_de(texto):
            destino_precio = {'presupuesto': presupuestos, 'monto': montos}.get(tipo, precios)
            if len(destino_precio) < 25:
                destino_precio.append({'precio': limpiar(m.group(), 40), 'contexto': _fragmento(texto, m, 60),
                                       'pagina': doc['url']})
        # Servicios: enlaces internos a páginas de servicio (señal fuerte) y encabezados cortos.
        for enlace in doc['enlaces']:
            ruta = urlsplit(enlace.get('href') or '').path
            texto_enlace = _limpiar_servicio(enlace.get('texto'))
            if PROYECTO_DETALLE.search(ruta) or VER_PROYECTO.search(enlace.get('texto') or ''):
                proyectos.add(_clave(VER_PROYECTO.split(texto_enlace)[0]))
            elif SERVICIO_RUTA.search(ruta + '/') and _servicio_valido(texto_enlace, 6):
                servicios[texto_enlace] = servicios.get(texto_enlace, 0) + 3
                por_enlace.add(_clave(texto_enlace))
        es_servicios = bool(PALABRAS_SERVICIO.search(doc['url'] + ' ' + doc['titulo']))
        candidatos = doc['encabezados']['h2'] + doc['encabezados']['h3']
        if es_servicios:
            candidatos += doc['items_lista'][:60]
        en_pagina = {}
        if PAGINA_EDITORIAL.search(urlsplit(doc['url']).path) or PROYECTO_DETALLE.search(urlsplit(doc['url']).path):
            candidatos = []  # los títulos de artículos o proyectos no son servicios
        for candidato in candidatos:
            if (candidato or '').lstrip().startswith('#'):
                continue  # hashtags de marca, no servicios
            candidato = _limpiar_servicio(candidato)
            if _servicio_valido(candidato, 6):
                en_pagina[candidato] = 2 if es_servicios else 1
        for candidato, peso in en_pagina.items():  # una vez por página: el pie repetido no infla el peso
            servicios[candidato] = servicios.get(candidato, 0) + peso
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
        'rangos_presupuesto': presupuestos[:6],
        'montos_mencionados': [x for x in montos if _monto(x['precio']) not in {_monto(y['precio']) for y in precios}][:6],
        'servicios': _servicios_finales(servicios, proyectos, por_enlace, marca),
        'ctas': unicos(ctas, 12),
        'oferta_entrada': unicos((m.group().strip() for m in OFERTA_ENTRADA.finditer(todo)), 6),
        'experiencia': unicos((limpiar(m.group(), 80) for m in EXPERIENCIA.finditer(todo)
                               if _experiencia_valida(m.group())), 6),
        'testimonios': _primero(TESTIMONIOS, todo),
        'certificaciones': _primero(CERTIFICACION, todo) or _logos_de_socio(documentos),
        'garantia': _primero(GARANTIA, todo),
        'privacidad': _primero(PRIVACIDAD, todo + ' ' + pie),
        'equipo': _primero(EQUIPO, todo + ' ' + pie),
        'direccion': _primero(DIRECCION, todo, 40),
        'horario': _primero(HORARIO, todo, 40),
    }
