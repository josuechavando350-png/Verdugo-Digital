"""Perfil de un sitio: chequeos con evidencia, puntuación por área y términos que trabaja.

Cada chequeo devuelve True (lo hace), False (no se encontró) o None (no se puede
saber desde el HTML, por ejemplo una etiqueta que podría vivir dentro de GTM).
Solo False cuenta como brecha.
"""
from collections import Counter
import re
import unicodedata
from urllib.parse import urlsplit

from . import huellas, lectura, oferta

PESO = {'alto': 3, 'medio': 2, 'bajo': 1}
AREAS = ('Conversión', 'Medición', 'Confianza', 'SEO', 'Local', 'Técnica')
TIPOS_LOCALES = {
    'LocalBusiness', 'ProfessionalService', 'LegalService', 'Attorney', 'Notary', 'Dentist',
    'MedicalClinic', 'Physician', 'MedicalBusiness', 'MedicalOrganization', 'Hospital',
    'HealthAndBeautyBusiness', 'BeautySalon', 'DaySpa', 'HairSalon', 'HomeAndConstructionBusiness',
    'GeneralContractor', 'Electrician', 'Plumber', 'HousePainter', 'RoofingContractor',
    'RealEstateAgent', 'Restaurant', 'FoodEstablishment', 'CafeOrCoffeeShop', 'Bakery', 'Store',
    'AutoRepair', 'AutomotiveBusiness', 'AccountingService', 'FinancialService', 'InsuranceAgency',
    'TravelAgency', 'Optician', 'VeterinaryCare', 'ChildCare', 'EducationalOrganization',
    'SportsActivityLocation', 'ExerciseGym', 'LodgingBusiness', 'Hotel', 'EmploymentAgency'}
RUTA_BLOG = re.compile(r'/(blog|articulos?|art%C3%ADculos|noticias|recursos|guias?|novedades)(/|$)', re.I)


def _ctas_portada(ctx):
    home = ctx['home']
    textos = [e.get('texto') or '' for e in home['enlaces']] + home['botones']
    return [t for t in textos if t and len(t) <= 60 and oferta.CTA.search(t)]


def _en_gtm(ctx, propio):
    if propio in ctx['ids']:
        return True, next(h['evidencia'] for h in ctx['huellas'] if h['id'] == propio)
    if 'gtm' in ctx['ids']:
        return None, 'Tiene Google Tag Manager: la etiqueta puede vivir dentro y no verse en el HTML'
    return False, None


def _ev_hallazgo(ctx, *propios):
    for h in ctx['huellas']:
        if h['id'] in propios:
            return True, '%s: %s' % (h['nombre'], h['evidencia'])
    return False, None


def _formulario(ctx):
    for doc in ctx['docs']:
        for form in doc['formularios']:
            if form['campos'] >= 2 and set(form['tipos']) != {'search'}:
                return True, 'Formulario con %d campos en %s' % (form['campos'], doc['url'])
    return False, None


def _tel_clic(ctx):
    for t in ctx['oferta']['telefonos']:
        if t['evidencia'].startswith('enlace tel:'):
            return True, '%s (%s)' % (t['numero'], t['evidencia'])
    return False, None


def _whatsapp(ctx):
    if ctx['oferta']['whatsapp']:
        w = ctx['oferta']['whatsapp'][0]
        return True, 'WhatsApp %s, %s' % (w['numero'], w['evidencia'])
    return _ev_hallazgo(ctx, 'whatsapp')


def _texto_presente(clave):
    def prueba(ctx):
        valor = ctx['oferta'][clave]
        if isinstance(valor, list):
            return (True, '; '.join(valor[:3])) if valor else (False, None)
        return (True, valor) if valor else (False, None)
    return prueba


def _testimonios(ctx):
    if ctx['oferta']['testimonios']:
        return True, ctx['oferta']['testimonios']
    if any(d['schema']['resenas'] for d in ctx['docs']):
        return True, 'Reseñas declaradas en schema.org'
    return _ev_hallazgo(ctx, 'google-reviews-widget')


def _calificacion(ctx):
    for d in ctx['docs']:
        if d['schema']['calificacion']:
            return True, 'AggregateRating en schema.org (%s)' % d['url']
    return False, None


def _titulo(ctx):
    t = ctx['home']['titulo']
    return (30 <= len(t) <= 65), ('«%s» (%d caracteres)' % (t, len(t)) if t else 'Sin etiqueta <title>')


def _descripcion(ctx):
    d = ctx['home']['meta'].get('description', '')
    return (70 <= len(d) <= 165), ('«%s» (%d caracteres)' % (d[:160], len(d)) if d else 'Sin meta description')


def _h1(ctx):
    h1 = ctx['home']['encabezados']['h1']
    return len(h1) == 1, ('H1: «%s»' % h1[0] if len(h1) == 1 else '%d encabezados H1 en la portada' % len(h1))


def _schema_local(ctx):
    tipos = {t for d in ctx['docs'] for t in d['schema']['tipos']}
    locales = sorted(t for t in tipos if t in TIPOS_LOCALES or t.endswith(('Business', 'Clinic', 'Store')))
    if locales:
        return True, 'schema.org: ' + ', '.join(locales[:4])
    return False, ('Solo declara: ' + ', '.join(sorted(tipos)[:4])) if tipos else None


def _open_graph(ctx):
    meta = ctx['home']['meta']
    ok = bool(meta.get('og:title') and meta.get('og:image'))
    return ok, ('og:title «%s»' % meta['og:title'][:80]) if ok else None


def _canonical(ctx):
    c = ctx['home']['canonical']
    return bool(c), c


def _sitemap(ctx):
    return (ctx['sitemap'], 'sitemap.xml responde') if ctx['sitemap'] is not None else (None, 'Sin red: no comprobado')


def _alt(ctx):
    imgs = ctx['home']['imagenes']
    if not imgs:
        return None, 'La portada no tiene imágenes <img> en el HTML'
    con_alt = sum(1 for i in imgs if i['alt'] and i['alt_texto'])
    return con_alt / len(imgs) >= 0.8, '%d de %d imágenes con texto alternativo' % (con_alt, len(imgs))


def _contenido(ctx):
    n = ctx['home']['palabras']
    return n >= 300, '%d palabras visibles en la portada' % n


def _blog(ctx):
    for d in ctx['docs']:
        for e in d['enlaces']:
            href = e.get('href') or ''
            if lectura.es_interno(e, ctx['home']['url']) and RUTA_BLOG.search(urlsplit(href).path):
                return True, 'Sección de contenido: %s' % href
    return False, None


def _servicios(ctx):
    s = ctx['oferta']['servicios']
    return len(s) >= 4, ('%d servicios identificables: %s' % (len(s), '; '.join(s[:4]))) if s else None


def _https(ctx):
    url = ctx['home']['url']
    if not url.startswith(('http://', 'https://')):
        return None, 'Archivo local sin URL: no comprobado'
    return url.startswith('https://'), url


def _movil(ctx):
    v = ctx['home']['meta'].get('viewport', '')
    return 'width=device-width' in v.replace(' ', '').lower(), ('viewport: %s' % v) if v else 'Sin meta viewport'


def _idioma(ctx):
    lang = ctx['home']['lang']
    return bool(lang), ('lang="%s"' % lang) if lang else None


def _favicon(ctx):
    return ctx['home']['icono'], None


def _velocidad(ctx):
    ms = ctx['pagina'].get('ms')
    if ms is None:
        return None, 'Sin red: no medido'
    return ms <= 1500, 'La portada respondió en %d ms (una sola medición desde Verdugo)' % ms


def _peso(ctx):
    b = ctx['pagina'].get('bytes')
    if b is None:
        return None, None
    return b <= 500 * 1024, 'HTML de la portada: %d KB' % (b // 1024)


def _hsts(ctx):
    cab = ctx['pagina'].get('cabeceras')
    if cab is None:
        return None, 'Sin red: no comprobado'
    return 'strict-transport-security' in cab, cab.get('strict-transport-security')


def _lh(categoria, minimo):
    def prueba(ctx):
        lh = ctx.get('lighthouse') or {}
        valor = lh.get(categoria)
        if valor is None:
            return None, ('Lighthouse: %s' % lh['error']) if lh.get('error') else 'Sin Lighthouse en esta corrida'
        extra = ''
        if categoria == 'rendimiento' and lh.get('lcp_ms') is not None:
            extra = ' · LCP %.1f s' % (lh['lcp_ms'] / 1000)
        return valor >= minimo, 'Lighthouse móvil %s: %d%s' % (categoria.replace('_', ' '), valor, extra)
    return prueba


def _cta(ctx):
    c = _ctas_portada(ctx)
    return bool(c), ('Botones: ' + '; '.join(dict.fromkeys(c[:4]))) if c else None


# (id, área, qué se revisa, impacto, esfuerzo, recomendación para el cliente, prueba)
CHEQUEOS = [
    ('whatsapp', 'Conversión', 'Botón o enlace de WhatsApp', 'alto', 'bajo',
     'Agrega un botón de WhatsApp visible en todas las páginas, con mensaje prellenado.', _whatsapp),
    ('tel_clic', 'Conversión', 'Teléfono que se marca con un toque', 'alto', 'bajo',
     'Convierte el teléfono en enlace tel: para que en el celular se marque con un toque.', _tel_clic),
    ('cta_portada', 'Conversión', 'Llamada a la acción clara en la portada', 'alto', 'bajo',
     'Pon en la portada un botón de acción concreto (Agenda, Cotiza, Llama ahora).', _cta),
    ('formulario', 'Conversión', 'Formulario de contacto', 'alto', 'medio',
     'Agrega un formulario corto (nombre, teléfono, motivo) que llegue a tu correo o CRM.', _formulario),
    ('oferta_entrada', 'Conversión', 'Oferta de entrada (consulta o diagnóstico sin costo)', 'alto', 'bajo',
     'Prueba una oferta de entrada visible: primera consulta, diagnóstico o cotización sin costo.',
     _texto_presente('oferta_entrada')),
    ('chat', 'Conversión', 'Chat en vivo', 'medio', 'bajo',
     'Agrega un chat (o un asistente) para atender dudas antes del contacto.',
     lambda ctx: _ev_hallazgo(ctx, 'tawk', 'crisp', 'intercom', 'zendesk', 'tidio', 'manychat')),
    ('agenda', 'Conversión', 'Agenda en línea', 'medio', 'medio',
     'Permite agendar en línea (Cal.com o Calendly) sin esperar respuesta.',
     lambda ctx: _ev_hallazgo(ctx, 'calendly', 'cal-com', 'doctoralia')),
    ('ga4', 'Medición', 'Google Analytics 4', 'alto', 'bajo',
     'Instala GA4 para medir visitas, fuentes y conversiones.', lambda ctx: _en_gtm(ctx, 'ga4')),
    ('google_ads', 'Medición', 'Etiqueta de Google Ads (anuncia y mide conversiones)', 'alto', 'bajo',
     'Instala la etiqueta de Google Ads y define conversiones (llamada, WhatsApp, formulario).',
     lambda ctx: _en_gtm(ctx, 'google-ads')),
    ('meta_pixel', 'Medición', 'Píxel de Meta', 'medio', 'bajo',
     'Instala el píxel de Meta para medir y hacer remarketing en Facebook e Instagram.',
     lambda ctx: _en_gtm(ctx, 'meta-pixel')),
    ('gtm', 'Medición', 'Google Tag Manager', 'medio', 'bajo',
     'Centraliza las etiquetas en Google Tag Manager.', lambda ctx: _ev_hallazgo(ctx, 'gtm')),
    ('comportamiento', 'Medición', 'Mapas de calor y grabaciones (Clarity o Hotjar)', 'bajo', 'bajo',
     'Instala Microsoft Clarity (gratis) para ver dónde se atoran los visitantes.',
     lambda ctx: _ev_hallazgo(ctx, 'clarity', 'hotjar')),
    ('llamadas', 'Medición', 'Rastreo de llamadas', 'medio', 'medio',
     'Mide qué campaña genera cada llamada con un número de rastreo.',
     lambda ctx: _ev_hallazgo(ctx, 'callrail')),
    ('testimonios', 'Confianza', 'Testimonios o reseñas visibles', 'alto', 'medio',
     'Publica testimonios reales con nombre o iniciales y una reseña de Google destacada.', _testimonios),
    ('privacidad', 'Confianza', 'Aviso de privacidad', 'alto', 'bajo',
     'Publica tu aviso de privacidad (lo exige la LFPDPPP si recabas datos).', _texto_presente('privacidad')),
    ('experiencia', 'Confianza', 'Años de experiencia o casos atendidos', 'medio', 'bajo',
     'Muestra cifras concretas: años de experiencia, casos o clientes atendidos.',
     _texto_presente('experiencia')),
    ('credenciales', 'Confianza', 'Credenciales (cédula, certificaciones, membresías)', 'medio', 'bajo',
     'Muestra cédula profesional, certificaciones y asociaciones a las que perteneces.',
     _texto_presente('certificaciones')),
    ('calificacion', 'Confianza', 'Calificación declarada en schema.org', 'medio', 'bajo',
     'Declara tus reseñas con schema.org (AggregateRating) para que Google pueda mostrarlas.', _calificacion),
    ('equipo', 'Confianza', 'Sección de equipo o quiénes somos', 'bajo', 'medio',
     'Presenta al equipo con foto y especialidad: la gente contrata a personas.',
     _texto_presente('equipo')),
    ('garantia', 'Confianza', 'Garantía declarada', 'bajo', 'bajo',
     'Si puedes respaldarla, declara una garantía concreta.', _texto_presente('garantia')),
    ('schema_local', 'SEO', 'Datos estructurados de negocio local', 'alto', 'bajo',
     'Declara tu negocio con schema.org (LocalBusiness o el subtipo de tu giro) con dirección y teléfono.',
     _schema_local),
    ('titulo', 'SEO', 'Título de la portada de 30 a 65 caracteres', 'medio', 'bajo',
     'Reescribe el título: servicio principal + ciudad + marca, de 30 a 65 caracteres.', _titulo),
    ('descripcion', 'SEO', 'Meta description de 70 a 165 caracteres', 'medio', 'bajo',
     'Escribe una meta description con beneficio y llamada a la acción (70 a 165 caracteres).', _descripcion),
    ('h1', 'SEO', 'Un solo H1 en la portada', 'medio', 'bajo',
     'Deja un solo H1 que diga qué haces y dónde.', _h1),
    ('contenido', 'SEO', 'Portada con al menos 300 palabras', 'medio', 'medio',
     'Amplía la portada con texto útil (300+ palabras): servicios, zona, preguntas frecuentes.', _contenido),
    ('servicios', 'SEO', 'Servicios descritos uno por uno', 'medio', 'medio',
     'Crea una sección o página por servicio, cada una con su propio título.', _servicios),
    ('blog', 'SEO', 'Sección de artículos o blog', 'medio', 'alto',
     'Abre una sección de artículos que responda las preguntas que tus clientes buscan en Google.', _blog),
    ('sitemap', 'SEO', 'sitemap.xml', 'medio', 'bajo',
     'Publica un sitemap.xml y envíalo a Google Search Console.', _sitemap),
    ('open_graph', 'SEO', 'Vista previa al compartir (Open Graph)', 'bajo', 'bajo',
     'Agrega Open Graph (título e imagen) para que el enlace se vea bien en WhatsApp y redes.', _open_graph),
    ('canonical', 'SEO', 'URL canónica', 'bajo', 'bajo',
     'Declara la URL canónica de cada página.', _canonical),
    ('alt', 'SEO', 'Imágenes con texto alternativo', 'bajo', 'bajo',
     'Describe cada imagen con texto alternativo.', _alt),
    ('direccion', 'Local', 'Dirección visible', 'medio', 'bajo',
     'Muestra la dirección completa (calle, colonia, C.P.) en el sitio.', _texto_presente('direccion')),
    ('mapa', 'Local', 'Mapa embebido', 'medio', 'bajo',
     'Inserta el mapa de Google de tu ubicación en la página de contacto.',
     lambda ctx: _ev_hallazgo(ctx, 'google-maps')),
    ('horario', 'Local', 'Horario de atención', 'bajo', 'bajo',
     'Publica tu horario de atención.', _texto_presente('horario')),
    ('lh_seo', 'SEO', 'SEO técnico de Lighthouse de 90 o más', 'medio', 'bajo',
     'Corrige los puntos de SEO técnico que marca Lighthouse hasta pasar 90.', _lh('seo', 90)),
    ('https', 'Técnica', 'Sitio con HTTPS', 'alto', 'bajo',
     'Activa HTTPS con certificado válido y redirige todo el sitio a https.', _https),
    ('movil', 'Técnica', 'Preparado para celular (viewport)', 'alto', 'bajo',
     'Haz el sitio adaptable a celular (meta viewport y diseño responsivo).', _movil),
    ('lh_rendimiento', 'Técnica', 'Rendimiento móvil de Lighthouse de 70 o más', 'alto', 'medio',
     'Optimiza la carga en celular (imágenes, scripts y caché) hasta pasar 70 en Lighthouse.',
     _lh('rendimiento', 70)),
    ('lh_accesibilidad', 'Técnica', 'Accesibilidad de Lighthouse de 85 o más', 'bajo', 'medio',
     'Corrige contraste, etiquetas y textos alternativos hasta pasar 85 en accesibilidad.',
     _lh('accesibilidad', 85)),
    ('velocidad', 'Técnica', 'Respuesta del servidor en 1.5 s o menos', 'medio', 'medio',
     'Mejora la respuesta del servidor (caché, hosting o CDN).', _velocidad),
    ('peso', 'Técnica', 'HTML de la portada de 500 KB o menos', 'bajo', 'medio',
     'Aligera la portada: menos código incrustado y recursos innecesarios.', _peso),
    ('hsts', 'Técnica', 'HTTPS forzado (HSTS)', 'bajo', 'bajo',
     'Activa la cabecera HSTS para forzar HTTPS.', _hsts),
    ('idioma', 'Técnica', 'Idioma declarado', 'bajo', 'bajo',
     'Declara el idioma del sitio (lang="es-MX").', _idioma),
    ('favicon', 'Técnica', 'Ícono del sitio (favicon)', 'bajo', 'bajo',
     'Agrega un favicon con tu logo.', _favicon),
]
POR_ID = {c[0]: c for c in CHEQUEOS}

PARADAS = set('''a al algo algunas algunos ante antes aquí aqui así asi aun aún cada como con contra cual cuales
cuando de del desde donde dos el él ella ellas ellos en entre era es esa esas ese eso esos esta está estas
este esto estos fue han hay la las le les lo los más mas me mi mis muy ni no nos nosotros o os otra otro
para pero poco por porque que qué quien quienes se sea según ser si sí sin sobre su sus también tambien
tan tanto te tenemos tener tiene tienen todo todos tu tus un una uno unos usted ustedes va vez y ya yo
the and for with you your our are this that from have has can will more about all not
inicio contacto contáctanos contactanos nosotros menú menu ver leer clic click aquí aqui derechos
reservados copyright política politica privacidad aviso cookies sitio web página pagina todos
whatsapp facebook instagram twitter linkedin youtube tiktok correo teléfono telefono email llámanos
llamanos enviar más información informacion siguiente anterior buscar hola gracias somos hacemos
mejor mejores nuestro nuestra nuestros nuestras cualquier puede pueden hacer cómo como'''.split())
PALABRA = re.compile(r"[a-záéíóúñü]{3,}", re.I)


def _sin_acentos(palabra):
    return ''.join(c for c in unicodedata.normalize('NFKD', palabra) if not unicodedata.combining(c))


def terminos(documentos, maximo=60):
    """Términos y pares de términos más usados (sin palabras vacías)."""
    conteo, forma = Counter(), {}
    for doc in documentos:
        texto = ' '.join([doc['titulo']] + doc['encabezados']['h1'] * 3 + doc['encabezados']['h2'] * 2 +
                         doc['encabezados']['h3'] + [doc['texto']])
        palabras = [p.lower() for p in PALABRA.findall(texto)]
        limpias = [p if p not in PARADAS and _sin_acentos(p) not in PARADAS else None for p in palabras]
        for i, p in enumerate(limpias):
            if p is None:
                continue
            clave = _sin_acentos(p)
            conteo[clave] += 1
            forma.setdefault(clave, p)
            if i + 1 < len(limpias) and limpias[i + 1] is not None:
                par = clave + ' ' + _sin_acentos(limpias[i + 1])
                conteo[par] += 1
                forma.setdefault(par, p + ' ' + limpias[i + 1])
    return {forma[k]: n for k, n in conteo.most_common(maximo) if n >= 2}


def vocabulario(documentos):
    """Todas las palabras del sitio sin acentos (uso interno; no se escribe en el reporte)."""
    return {_sin_acentos(p.lower()) for d in documentos
            for p in PALABRA.findall(' '.join([d['titulo'], d['texto']] + d['encabezados']['h1']))}


def perfil(etiqueta, captura, rol='competidor'):
    """Convierte la captura de un sitio en su perfil comparable. No guarda el HTML crudo."""
    paginas = captura.get('paginas') or []
    base = {'etiqueta': etiqueta, 'rol': rol, 'url': captura['solicitada'],
            'errores': captura.get('errores', []), 'omitidas': captura.get('omitidas', []),
            'robots': captura.get('robots')}
    if not paginas:
        return dict(base, capturado=False, chequeos=[], puntuacion=None, paginas=[], tecnologia=[],
                    oferta=None, terminos={}, avisos=['No se pudo leer ninguna página de este sitio.'])
    docs = [lectura.leer(p['html'], p['url']) for p in paginas]
    hallados = huellas.detectar('\n'.join(p['html'] for p in paginas), paginas[0].get('cabeceras'))
    datos_oferta = oferta.extraer(docs)
    ctx = {'docs': docs, 'home': docs[0], 'huellas': hallados, 'ids': huellas.ids(hallados),
           'oferta': datos_oferta, 'pagina': paginas[0], 'sitemap': captura.get('sitemap'),
           'lighthouse': captura.get('lighthouse')}
    chequeos = []
    for cid, area, titulo, impacto, esfuerzo, recomendacion, prueba in CHEQUEOS:
        pasa, evidencia = prueba(ctx)
        chequeos.append({'id': cid, 'area': area, 'titulo': titulo, 'impacto': impacto, 'esfuerzo': esfuerzo,
                         'pasa': pasa, 'evidencia': (evidencia or '')[:240] or None})
    avisos = []
    if docs[0]['palabras'] < 80 and (len(docs[0]['scripts']) >= 5 or huellas.ids(hallados) & {
            'nextjs', 'framer', 'wix', 'react', 'gatsby'}):
        avisos.append('La portada casi no tiene texto en el HTML: el sitio probablemente se pinta con '
                      'JavaScript y esta lectura puede quedarse corta.')
    if captura.get('omitidas'):
        avisos.append('%d páginas omitidas por robots.txt.' % len(captura['omitidas']))
    return dict(base, capturado=True, chequeos=chequeos, puntuacion=puntuar(chequeos),
                paginas=[{'url': p['url'], 'ms': p.get('ms'), 'bytes': p.get('bytes'), 'titulo': d['titulo'],
                          'palabras': d['palabras']} for p, d in zip(paginas, docs)],
                tecnologia=hallados, oferta=datos_oferta, terminos=terminos(docs), avisos=avisos,
                _vocabulario=vocabulario(docs), lighthouse=captura.get('lighthouse'),
                lectura={'paginas': len(paginas), 'con_navegador': sum(1 for p in paginas if p.get('renderizada')),
                         'errores_navegador': [p['render_error'] for p in paginas if p.get('render_error')][:3]},
                seo={'titulo': docs[0]['titulo'], 'descripcion': docs[0]['meta'].get('description'),
                     'h1': docs[0]['encabezados']['h1'][:3], 'schema': sorted({t for d in docs for t in d['schema']['tipos']}),
                     'idioma': docs[0]['lang']})


def puntuar(chequeos):
    por_area = {}
    for area in AREAS:
        aplican = [c for c in chequeos if c['area'] == area and c['pasa'] is not None]
        total = sum(PESO[c['impacto']] for c in aplican)
        logrado = sum(PESO[c['impacto']] for c in aplican if c['pasa'])
        por_area[area] = round(100 * logrado / total) if total else None
    aplican = [c for c in chequeos if c['pasa'] is not None]
    total = sum(PESO[c['impacto']] for c in aplican)
    logrado = sum(PESO[c['impacto']] for c in aplican if c['pasa'])
    return {'total': round(100 * logrado / total) if total else 0, 'por_area': por_area,
            'cumplidos': sum(1 for c in aplican if c['pasa']), 'evaluados': len(aplican)}
