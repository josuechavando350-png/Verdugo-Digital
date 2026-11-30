"""Huellas de tecnología y marketing escritas para Verdugo (no copia datos GPL de Wappalyzer).

Cada hallazgo lleva su evidencia: el fragmento exacto que lo delató. Los IDs de
etiquetas (AW-, G-, GTM-, píxel) son públicos: los publica el propio sitio.
"""
import re

# (id, nombre, categoría, patrón sobre el HTML completo)
REGLAS = [
    # Medición y anuncios
    ('google-ads', 'Etiqueta de Google Ads', 'anuncios', r"\bAW-\d{6,12}\b"),
    ('ga4', 'Google Analytics 4', 'medicion',
     r"(?:gtag/js\?id=|gtag\(\s*['\"]config['\"]\s*,\s*['\"])G-[A-Z0-9]{6,12}"),
    ('universal-analytics', 'Universal Analytics (descontinuado)', 'medicion',
     r"(?:gtag/js\?id=|['\"])UA-\d{4,10}-\d{1,4}\b"),
    ('gtm', 'Google Tag Manager', 'medicion', r"\bGTM-[A-Z0-9]{4,10}\b"),
    ('meta-pixel', 'Píxel de Meta', 'anuncios',
     r"connect\.facebook\.net/[a-zA-Z_]+/fbevents\.js|fbq\(\s*['\"]init['\"]"),
    ('tiktok-pixel', 'Píxel de TikTok', 'anuncios', r"analytics\.tiktok\.com"),
    ('linkedin-insight', 'LinkedIn Insight', 'anuncios', r"snap\.licdn\.com/li\.lms-analytics|_linkedin_partner_id"),
    ('clarity', 'Microsoft Clarity', 'medicion', r"clarity\.ms/tag"),
    ('hotjar', 'Hotjar', 'medicion', r"static\.hotjar\.com|hotjar\.com/c/hotjar"),
    ('callrail', 'CallRail', 'medicion', r"cdn\.callrail\.com"),
    # Conversión
    ('whatsapp', 'WhatsApp', 'conversion',
     r"(?:wa\.me/|wa\.link/|\bw\.app/|api\.whatsapp\.com/send|web\.whatsapp\.com/send|whatsapp://send|"
     r"\"appDefinitionName\":\"WhatsApp\")"),
    ('tawk', 'Chat Tawk.to', 'chat', r"embed\.tawk\.to"),
    ('crisp', 'Chat Crisp', 'chat', r"client\.crisp\.chat"),
    ('intercom', 'Chat Intercom', 'chat', r"widget\.intercom\.io|js\.intercomcdn\.com"),
    ('zendesk', 'Chat Zendesk', 'chat', r"static\.zdassets\.com"),
    ('hubspot', 'HubSpot', 'conversion', r"js\.hs-scripts\.com|js\.hsforms\.net|js\.hs-analytics\.net"),
    ('tidio', 'Chat Tidio', 'chat', r"code\.tidio\.co"),
    ('manychat', 'ManyChat', 'chat', r"widget\.manychat\.com"),
    ('calendly', 'Agenda Calendly', 'agenda', r"calendly\.com/"),
    ('cal-com', 'Agenda Cal.com', 'agenda', r"cal\.com/[a-z0-9_-]+"),
    ('doctoralia', 'Perfil o widget de Doctoralia', 'agenda', r"doctoralia\.com"),
    ('google-reviews-widget', 'Widget de reseñas', 'confianza',
     r"elfsight\.com|trustindex\.io|widget\.trustpilot\.com|static\.elfsight\.com"),
    ('recaptcha', 'reCAPTCHA', 'seguridad', r"google\.com/recaptcha|recaptcha/api\.js|gstatic\.com/recaptcha"),
    ('google-maps', 'Mapa de Google embebido', 'local', r"google\.com/maps/embed|maps\.google\.[a-z.]+/maps|google\.com/maps\?.*output=embed"),
    ('youtube', 'Video de YouTube embebido', 'contenido', r"youtube(?:-nocookie)?\.com/embed/"),
    # Privacidad / consentimiento
    ('cookiebot', 'Cookiebot', 'privacidad', r"consent\.cookiebot\.com"),
    ('onetrust', 'OneTrust', 'privacidad', r"cdn\.cookielaw\.org"),
    ('cookieyes', 'CookieYes', 'privacidad', r"cdn-cookieyes\.com"),
    # CMS y constructores
    ('wordpress', 'WordPress', 'cms', r"/wp-content/|/wp-includes/|<meta[^>]+generator[^>]+WordPress"),
    ('elementor', 'Elementor', 'cms', r"elementor-[a-z-]+|/elementor/"),
    ('divi', 'Divi', 'cms', r"et_pb_[a-z_]+|/Divi/"),
    ('woocommerce', 'WooCommerce', 'cms', r"woocommerce"),
    ('wix', 'Wix', 'cms', r"static\.wixstatic\.com|wix-bolt|_wixCIDX"),
    ('squarespace', 'Squarespace', 'cms', r"static1\.squarespace\.com|squarespace-cdn\.com"),
    ('shopify', 'Shopify', 'cms', r"cdn\.shopify\.com|Shopify\.theme"),
    ('webflow', 'Webflow', 'cms', r"data-wf-page|webflow\.js|assets\.website-files\.com"),
    ('framer', 'Framer', 'cms', r"framerusercontent\.com|data-framer-"),
    ('godaddy-builder', 'Constructor de GoDaddy', 'cms', r"img1\.wsimg\.com"),
    ('jimdo', 'Jimdo', 'cms', r"jimdo(?:cdn|static)?\.com"),
    ('hostinger-builder', 'Constructor de Hostinger', 'cms', r"zyrosite\.com|assets\.zyrosite\.com|userapp\.zyrosite"),
    ('nextjs', 'Next.js', 'cms', r"/_next/static/|__NEXT_DATA__"),
    ('astro', 'Astro', 'cms', r"<astro-island|/_astro/"),
    ('gatsby', 'Gatsby', 'cms', r"___gatsby"),
    ('react', 'React', 'cms', r"data-reactroot|react-dom(?:\.production)?(?:\.min)?\.js"),
    ('jquery', 'jQuery', 'cms', r"jquery(?:\.min)?\.js|jquery-\d"),
    ('bootstrap', 'Bootstrap', 'cms', r"bootstrap(?:\.bundle)?(?:\.min)?\.(?:css|js)"),
    ('tailwind', 'Tailwind CSS', 'cms', r"tailwindcss|cdn\.tailwindcss\.com"),
]
IDS = {
    'google-ads': re.compile(r"\bAW-\d{6,12}\b"),
    'ga4': re.compile(r"\bG-[A-Z0-9]{6,12}\b"),
    'universal-analytics': re.compile(r"\bUA-\d{4,10}-\d{1,4}\b"),
    'gtm': re.compile(r"\bGTM-[A-Z0-9]{4,10}\b"),
    'meta-pixel': re.compile(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"](\d{8,20})['\"]"),
}
# Cabeceras HTTP → infraestructura
CABECERAS = [
    ('cloudflare', 'Cloudflare', lambda h: 'cf-ray' in h or 'cloudflare' in h.get('server', '').lower()),
    ('vercel', 'Vercel', lambda h: 'x-vercel-id' in h or 'vercel' in h.get('server', '').lower()),
    ('netlify', 'Netlify', lambda h: 'x-nf-request-id' in h or 'netlify' in h.get('server', '').lower()),
    ('litespeed', 'LiteSpeed (hosting compartido común)', lambda h: 'litespeed' in h.get('server', '').lower()
     or 'x-litespeed-cache' in h),
    ('nginx', 'nginx', lambda h: h.get('server', '').lower().startswith('nginx')),
    ('apache', 'Apache', lambda h: h.get('server', '').lower().startswith('apache')),
    ('wix-host', 'Servidores de Wix', lambda h: 'x-wix-request-id' in h),
    ('shopify-host', 'Servidores de Shopify', lambda h: 'x-shopify-stage' in h),
    ('php', 'PHP', lambda h: 'php' in h.get('x-powered-by', '').lower()),
]
_COMPILADAS = [(i, n, c, re.compile(p, re.I if c not in ('anuncios', 'medicion') else 0)) for i, n, c, p in REGLAS]


def _fragmento(texto, inicio, fin):
    a, b = max(0, inicio - 30), min(len(texto), fin + 30)
    return re.sub(r'\s+', ' ', texto[a:b]).strip()[:120]


def detectar(html, cabeceras=None):
    """Lista de hallazgos con evidencia. `html` puede ser la unión de varias páginas."""
    html = html or ''
    hallazgos = []
    for regla_id, nombre, categoria, patron in _COMPILADAS:
        m = patron.search(html)
        if not m:
            continue
        hallazgo = {'id': regla_id, 'nombre': nombre, 'categoria': categoria,
                    'evidencia': _fragmento(html, m.start(), m.end())}
        if regla_id in IDS:
            encontrados = IDS[regla_id].findall(html)
            hallazgo['ids'] = sorted(set(encontrados))[:10]
        hallazgos.append(hallazgo)
    cabeceras = {k.lower(): str(v) for k, v in (cabeceras or {}).items()}
    for regla_id, nombre, prueba in CABECERAS:
        if prueba(cabeceras):
            clave = next((k for k in ('server', 'x-powered-by', 'cf-ray', 'x-vercel-id', 'x-nf-request-id',
                                      'x-litespeed-cache', 'x-wix-request-id', 'x-shopify-stage') if k in cabeceras), '')
            hallazgos.append({'id': regla_id, 'nombre': nombre, 'categoria': 'infraestructura',
                              'evidencia': ('%s: %s' % (clave, cabeceras.get(clave, '')))[:120]})
    return hallazgos


def ids(hallazgos):
    return {h['id'] for h in hallazgos}
