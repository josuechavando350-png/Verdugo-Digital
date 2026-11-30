"""Reporte del radar: HTML autocontenido, Markdown y JSON. Todo el contenido externo se escapa."""
from html import escape
import json
import os
from pathlib import Path
import re

from ..common import VerdugoError
from . import VERSION

LIMITES = [
    'Lo que se reporta es lo observado en el HTML público de cada sitio en la fecha del reporte.',
    'No mide tráfico, gasto en anuncios, backlinks ni ventas: eso requiere datos privados.',
    'No ejecuta JavaScript: lo que un sitio pinta solo con JavaScript puede no aparecer.',
    'Las etiquetas que viven dentro de Google Tag Manager no se ven en el HTML; se marcan como «no se sabe».',
    'La velocidad es una sola medición desde donde corrió Verdugo, no la experiencia de los usuarios.',
    'Los anuncios comerciales de Meta en México no están en su API; se revisan a mano en la Biblioteca de Anuncios.',
]
ICONO = {True: '✓', False: '✗', None: '?'}


def publico(valor):
    """Quita claves internas (las que empiezan con _) antes de escribir."""
    if isinstance(valor, dict):
        return {k: publico(v) for k, v in valor.items() if not str(k).startswith('_')}
    if isinstance(valor, (list, tuple)):
        return [publico(v) for v in valor]
    if isinstance(valor, set):
        return sorted(valor)
    return valor


def _e(valor):
    return escape('' if valor is None else str(valor), quote=True)


def _barra(valor, clase=''):
    if valor is None:
        return '<span class="na">sin dato</span>'
    return ('<span class="barra %s"><span style="width:%d%%"></span></span><b>%d</b>'
            % (clase, max(0, min(100, int(valor))), int(valor)))


CSS = '''
:root{--ink:#111827;--mute:#6b7280;--line:#e5e7eb;--bg:#f6f7f9;--accent:#e8590c;--good:#15803d;--bad:#b91c1c}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--ink);color:#fff;padding:36px 20px 28px;border-bottom:4px solid var(--accent)}
header .in,main{max-width:980px;margin:0 auto}main{padding:8px 20px 48px}
header h1{margin:0 0 6px;font-size:28px;letter-spacing:-.02em}header p{margin:0;color:#d1d5db}
.tag{display:inline-block;font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--accent);margin-bottom:10px}
section{background:#fff;border:1px solid var(--line);border-radius:12px;padding:22px;margin:18px 0}
h2{font-size:20px;margin:0 0 4px;letter-spacing:-.01em}.lead{color:var(--mute);margin:0 0 16px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.card{border:1px solid var(--line);border-radius:10px;padding:14px}.card .n{font-size:34px;font-weight:700;line-height:1.1}
.card .l{color:var(--mute);font-size:13px}.card.me{border-color:var(--accent)}
.barra{display:inline-block;width:120px;height:8px;background:var(--line);border-radius:4px;margin-right:8px;vertical-align:middle;overflow:hidden}
.barra span{display:block;height:100%;background:var(--ink)}.barra.me span{background:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
.ok{color:var(--good);font-weight:700}.no{color:var(--bad);font-weight:700}.na{color:var(--mute)}
.mejora{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:10px;padding:14px 16px;margin:10px 0}
.mejora.op{border-left-color:var(--ink)}.mejora h3{margin:0 0 6px;font-size:16px}
.chips span{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 9px;margin:0 6px 6px 0;color:var(--mute)}
.chips .alto{border-color:var(--accent);color:var(--accent)}
.ev{font-size:13px;color:var(--mute);margin:6px 0 0}.ev b{color:var(--ink);font-weight:600}
ul.lista{margin:6px 0 0;padding-left:18px}.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}
.sitio{border:1px solid var(--line);border-radius:10px;padding:14px}.sitio h3{margin:0 0 4px;font-size:16px}
.term{display:inline-block;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:2px 8px;margin:0 6px 6px 0;font-size:13px}
.aviso{background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;padding:10px 12px;font-size:14px;margin:8px 0}
footer{max-width:980px;margin:0 auto;padding:0 20px 40px;color:var(--mute);font-size:12px}
.scroll{overflow-x:auto}.ev,.mejora h3,.sitio td,.term,.aviso{overflow-wrap:anywhere}
@media print{body{background:#fff}section{break-inside:avoid;border-color:#ddd}header{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
'''


def _evidencias(quienes, maximo=3):
    if not quienes:
        return '<p class="ev">Ningún competidor revisado lo hace: oportunidad para diferenciarte.</p>'
    filas = ''.join('<li><b>%s</b>: %s</li>' % (_e(q['sitio']), _e(q['evidencia'] or 'lo hace'))
                    for q in quienes[:maximo])
    extra = '' if len(quienes) <= maximo else '<li>y %d más</li>' % (len(quienes) - maximo)
    return '<ul class="lista ev">%s%s</ul>' % (filas, extra)


def _seccion_sitio(p):
    if not p['capturado']:
        errores = '; '.join([e['error'] for e in p['errores'][:2]] + [o['omitida'] for o in p['omitidas'][:1]]) \
            or 'sin páginas legibles'
        return '<div class="sitio"><h3>%s</h3><p class="ev">No se pudo leer: %s</p></div>' % (
            _e(p['etiqueta']), _e(errores))
    o = p['oferta']
    tec = ', '.join(sorted({h['nombre'] for h in p['tecnologia']})) or 'Nada detectado en el HTML'
    contacto = []
    if o['whatsapp']:
        contacto.append('WhatsApp ' + o['whatsapp'][0]['numero'])
    if o['telefonos']:
        contacto.append('Tel. ' + o['telefonos'][0]['numero'])
    if o['correos']:
        contacto.append(o['correos'][0]['correo'])
    filas = [('Puntuación', '%d/100' % p['puntuacion']['total']),
             ('Páginas leídas', len(p['paginas'])),
             ('Tecnología y etiquetas', tec),
             ('Servicios que muestra', '; '.join(o['servicios'][:8]) or '—'),
             ('Precios visibles', '; '.join('%s (%s)' % (x['precio'], x['contexto'][:60]) for x in _unicos_por(
                 o['precios'], lambda x: x['precio'].replace(' MXN', '').replace(' pesos', ''))[:3]) or '—'),
             ('Oferta de entrada', '; '.join(o['oferta_entrada']) or '—'),
             ('Llamadas a la acción', '; '.join(o['ctas'][:6]) or '—'),
             ('Experiencia que presume', '; '.join(o['experiencia'][:3]) or '—'),
             ('Contacto visible', '; '.join(contacto) or '—')]
    if o.get('rangos_presupuesto'):
        filas.append(('Pide presupuesto en su formulario', '; '.join(
            x['precio'] for x in _unicos_por(o['rangos_presupuesto'], lambda x: x['precio'])[:4])))
    lh = p.get('lighthouse') or {}
    if lh.get('rendimiento') is not None:
        filas.append(('Lighthouse móvil', 'Rendimiento %s · Accesibilidad %s · Buenas prácticas %s · SEO %s%s' % (
            lh.get('rendimiento'), lh.get('accesibilidad'), lh.get('buenas_practicas'), lh.get('seo'),
            (' · LCP %.1f s' % (lh['lcp_ms'] / 1000)) if lh.get('lcp_ms') is not None else '')))
    elif lh.get('error'):
        filas.append(('Lighthouse móvil', 'No se pudo medir: %s' % lh['error']))
    lectura = p.get('lectura') or {}
    if lectura.get('con_navegador'):
        filas.append(('Lectura', '%d de %d páginas leídas con navegador (JavaScript ejecutado)' % (
            lectura['con_navegador'], lectura['paginas'])))
    avisos = ''.join('<div class="aviso">%s</div>' % _e(a) for a in p.get('avisos', []))
    return '<div class="sitio"><h3>%s</h3><p class="ev">%s</p>%s<table>%s</table></div>' % (
        _e(p['etiqueta']), _e(p['url']), avisos,
        ''.join('<tr><th>%s</th><td>%s</td></tr>' % (_e(k), _e(v)) for k, v in filas))


def html(datos):
    cliente, competidores, comp = datos['cliente'], datos['competidores'], datos['comparacion']
    r = comp['resumen']
    titulo = 'Radar de competencia'
    sujeto = cliente['etiqueta'] if cliente else (datos.get('nicho') or {}).get('titulo', 'competencia')
    partes = ['<!DOCTYPE html><html lang="es-MX"><head><meta charset="utf-8">',
              '<meta name="viewport" content="width=device-width,initial-scale=1">',
              '<title>%s · %s</title><style>%s</style></head><body>' % (_e(titulo), _e(sujeto), CSS),
              '<header><div class="in"><div class="tag">Verdugo Digital · Ingeniería inversa</div>',
              '<h1>%s: %s</h1>' % (_e(titulo), _e(sujeto)),
              '<p>%s · %d competidores (%d leídos) · generado %s</p></div></header><main>' % (
                  _e({'competidor': 'Modo Competidor', 'nicho': 'Modo Nicho', 'html': 'Análisis de archivos'}[datos['modo']]),
                  len(competidores), r['competidores_leidos'], _e(datos['generado']))]
    # Resumen
    cards = []
    if r['cliente'] is not None:
        cards.append('<div class="card me"><div class="n">%d</div><div class="l">%s (tu cliente)</div></div>'
                     % (r['cliente'], _e(cliente['etiqueta'])))
    if r['promedio_competencia'] is not None:
        cards.append('<div class="card"><div class="n">%d</div><div class="l">Promedio de la competencia</div></div>'
                     % r['promedio_competencia'])
    if r['mejor_competidor']:
        cards.append('<div class="card"><div class="n">%d</div><div class="l">Mejor: %s</div></div>'
                     % (r['mejor_competidor']['puntuacion'], _e(r['mejor_competidor']['sitio'])))
    cards.append('<div class="card"><div class="n">%d</div><div class="l">Mejoras en el plan</div></div>'
                 % len(comp['plan']))
    filas_area = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        _e(area), _barra(v['cliente'], 'me'), _barra(v['promedio_competencia']), _barra(v['mejor_competidor']))
        for area, v in r['por_area'].items())
    plan_top = comp['plan'][0]['que_cambiar'] if comp['plan'] else 'No hay brechas frente a esta competencia.'
    partes.append('<section><h2>Resumen</h2><p class="lead">Lo primero que haría: %s</p><div class="cards">%s</div>'
                  '<div class="scroll" style="margin-top:16px"><table><tr><th>Área</th><th>Cliente</th>'
                  '<th>Promedio competencia</th><th>Mejor competidor</th></tr>%s</table></div></section>'
                  % (_e(plan_top), ''.join(cards), filas_area))
    if r['competidores_sin_leer']:
        partes.append('<div class="aviso">No se pudieron leer: %s.</div>' % _e(', '.join(r['competidores_sin_leer'])))
    # Plan
    bloques = []
    for m in comp['plan']:
        clase = 'mejora op' if m['nadie_lo_hace'] else 'mejora'
        chips = '<span>%s</span><span class="%s">impacto %s</span><span>esfuerzo %s</span><span>lo hacen %s</span>' % (
            _e(m['area']), 'alto' if m['impacto'] == 'alto' else '', _e(m['impacto']), _e(m['esfuerzo']), _e(m['cuantos']))
        propio = ('<p class="ev"><b>Tu sitio hoy:</b> %s</p>' % _e(m['evidencia_cliente'])) if m['evidencia_cliente'] else ''
        bloques.append('<div class="%s"><h3>%s</h3><div class="chips">%s</div>%s%s</div>' % (
            clase, _e(m['que_cambiar']), chips, propio, _evidencias(m['competidores_que_lo_hacen'])))
    partes.append('<section><h2>Plan de mejora</h2><p class="lead">Ordenado por impacto, por cuántos competidores ya '
                  'lo hacen y por el esfuerzo. Cada punto trae la evidencia que lo respalda.</p>%s</section>'
                  % (''.join(bloques) or '<p>Sin brechas detectadas.</p>'))
    # Ventajas
    if comp['ventajas']:
        partes.append('<section><h2>Lo que tu cliente ya hace mejor</h2><p class="lead">Defiéndelo y úsalo en la venta.</p>'
                      '<ul class="lista">%s</ul></section>' % ''.join(
                          '<li><b>%s</b>: la mayoría no lo tiene (%s)</li>' % (_e(v['revision']), _e(', '.join(v['competidores_sin_esto'])))
                          for v in comp['ventajas']))
    # Términos
    if comp['terminos_que_ellos_trabajan']:
        partes.append('<section><h2>Temas que ellos trabajan y tu cliente no menciona</h2><p class="lead">Palabras y '
                      'pares de palabras presentes en la mayoría de los competidores y ausentes en el sitio del cliente.</p>%s</section>'
                      % ''.join('<span class="term">%s · %d sitios</span>' % (_e(t['termino']), len(t['sitios']))
                                for t in comp['terminos_que_ellos_trabajan']))
    # Demanda (Planificador de palabras clave)
    demanda = datos.get('demanda')
    if demanda:
        filas_d = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td class="%s">%s</td><td>%s</td></tr>' % (
            _e(f['palabra']), _e(f['volumen_texto'] or '—'), _e(f['competencia'] or '—'),
            {True: 'ok', False: 'no', None: 'na'}[f['cliente']], ICONO[f['cliente']],
            _e(', '.join(f['competidores']) or '—')) for f in demanda['palabras'][:30])
        huecos = ''.join('<span class="term">%s · %s/mes</span>' % (_e(h['palabra']), _e(h['volumen_texto']))
                         for h in demanda['huecos'])
        partes.append('<section><h2>Demanda del nicho</h2><p class="lead">Palabras del Planificador de Google Ads '
                      'ordenadas por búsquedas mensuales, y quién las menciona en su sitio.</p>%s'
                      '<div class="scroll"><table><tr><th>Palabra clave</th><th>Búsquedas/mes</th><th>Competencia</th>'
                      '<th>Cliente</th><th>Competidores que la mencionan</th></tr>%s</table></div></section>' % (
                          ('<p><b>Con volumen y sin cubrir por el cliente:</b></p><p>%s</p>' % huecos) if huecos else '',
                          filas_d))
    # Historial
    hist = datos.get('historial')
    if hist:
        bloques_h = []
        for c in hist['cambios']:
            detalles = []
            if c['gano']:
                detalles.append('Ahora sí: ' + '; '.join(g['revision'] for g in c['gano']))
            if c['perdio']:
                detalles.append('Ya no: ' + '; '.join(g['revision'] for g in c['perdio']))
            if c['tecnologia_nueva']:
                detalles.append('Tecnología nueva: ' + ', '.join(c['tecnologia_nueva']))
            if c['tecnologia_retirada']:
                detalles.append('Retiró: ' + ', '.join(c['tecnologia_retirada']))
            if c['servicios_nuevos']:
                detalles.append('Servicios nuevos: ' + '; '.join(c['servicios_nuevos']))
            if c['precios_nuevos']:
                detalles.append('Precios nuevos: ' + '; '.join(c['precios_nuevos']))
            bloques_h.append('<li><b>%s</b> %s → %s%s</li>' % (
                _e(c['sitio'] + (' (tu cliente)' if c['rol'] == 'cliente' else '')), _e(c['puntuacion_antes']),
                _e(c['puntuacion_ahora']), ''.join('<br><span class="ev">%s</span>' % _e(d) for d in detalles)))
        extra = []
        if hist['competidores_nuevos']:
            extra.append('<li>Nuevos en el radar: %s</li>' % _e(', '.join(hist['competidores_nuevos'])))
        if hist['competidores_que_salieron']:
            extra.append('<li>Ya no aparecen: %s</li>' % _e(', '.join(hist['competidores_que_salieron'])))
        partes.append('<section><h2>Qué cambió desde el reporte anterior</h2><p class="lead">Comparado contra el '
                      'reporte del %s.</p><ul class="lista">%s</ul></section>' % (
                          _e(hist['anterior']), ''.join(bloques_h + extra) or '<li>Sin cambios detectados.</li>'))
    # Matriz
    m = comp['matriz']
    cab = ''.join('<th>%s</th>' % _e(s) for s in m['sitios'])
    filas = ''.join('<tr><td>%s<br><span class="na">%s</span></td>%s</tr>' % (
        _e(f['revision']), _e(f['area']), ''.join('<td class="%s">%s</td>' % (
            {True: 'ok', False: 'no', None: 'na'}[f['sitios'][s]], ICONO[f['sitios'][s]]) for s in m['sitios']))
        for f in m['filas'])
    vis = (datos.get('nicho') or {}).get('visibilidad')
    if vis and vis.get('sitios'):
        total = vis['busquedas']
        cli = next((f for f in vis['sitios'] if f['rol'] == 'cliente'), None)
        lead = 'En cuántas de las %d búsquedas del nicho aparece cada sitio y su mejor lugar.' % total
        if cli is not None:
            lead += (' Tu cliente no apareció en ninguna.' if not cli['apariciones'] else
                     ' Tu cliente apareció en %d.' % cli['apariciones'])
        filas_vis = ''.join('<tr><td>%s%s</td><td>%d de %d</td><td>%s</td><td class="ev">%s</td></tr>' % (
            _e(f['sitio']), ' <b>(cliente)</b>' if f['rol'] == 'cliente' else '', f['apariciones'], total,
            '#%d' % f['mejor_posicion'] if f['mejor_posicion'] else '—', _e(' · '.join(f['consultas'][:3]) or '—'))
            for f in sorted(vis['sitios'], key=lambda f: (f['rol'] != 'cliente', -f['apariciones'],
                                                          f['mejor_posicion'] or 99)))
        arriba = vis.get('directorios_arriba') or []
        partes.append('<section><h2>Visibilidad en buscadores</h2><p class="lead">%s</p><div class="scroll"><table>'
                      '<tr><th>Sitio</th><th>Aparece en</th><th>Mejor lugar</th><th>Búsquedas</th></tr>%s</table></div>'
                      '%s<p class="ev">Resultados de los buscadores que consulta ddgs con región México. Sirve para '
                      'comparar presencia; no es la posición exacta en Google ni mide tráfico.</p></section>' % (
                          _e(lead), filas_vis,
                          '<p class="ev">Directorios en los primeros 3 lugares de alguna búsqueda: %s. Estar dado de '
                          'alta en ellos también cuenta.</p>' % _e(', '.join(arriba[:8])) if arriba else ''))
    partes.append('<section><h2>Matriz completa</h2><p class="lead">✓ lo hace · ✗ no se encontró · ? no se puede saber '
                  'desde el HTML.</p><div class="scroll"><table><tr><th>Revisión</th>%s</tr>%s</table></div></section>'
                  % (cab, filas))
    # Sitios
    sitios = ([cliente] if cliente else []) + competidores
    partes.append('<section><h2>Radiografía por sitio</h2><div class="grid2">%s</div></section>'
                  % ''.join(_seccion_sitio(p) for p in sitios))
    if datos.get('nicho'):
        n = datos['nicho']
        descartes = n.get('descartados') or []
        partes.append('<section><h2>Cómo se eligió a la competencia</h2><p class="lead">%s</p><ul class="lista">%s</ul>%s</section>' % (
            _e(n['nota']), ''.join('<li>%s · %d apariciones · mejor posición %d</li>' % (
                _e(c['dominio']), c['apariciones'], c['mejor_posicion']) for c in n['candidatos'][:15]),
            ('<p class="ev" style="margin-top:12px"><b>Descartados</b></p><ul class="lista ev">%s</ul>'
             % ''.join('<li><b>%s</b>: %s</li>' % (_e(d['dominio']), _e(d['razon'])) for d in descartes[:20]))
            if descartes else ''))
    partes.append('<section><h2>Límites de este reporte</h2><ul class="lista">%s</ul></section>'
                  % ''.join('<li>%s</li>' % _e(x) for x in LIMITES))
    partes.append('</main><footer>Verdugo Digital · Ingeniería inversa %s · %d peticiones GET · robots.txt respetado</footer>'
                  '</body></html>' % (_e(VERSION), datos.get('peticiones', 0)))
    return ''.join(partes)


def _unicos_por(filas, clave):
    vistos, salida = set(), []
    for fila in filas:
        if clave(fila) not in vistos:
            vistos.add(clave(fila))
            salida.append(fila)
    return salida


def markdown(datos):
    comp, r = datos['comparacion'], datos['comparacion']['resumen']
    lineas = ['# Radar de competencia: %s' % (datos['cliente']['etiqueta'] if datos['cliente'] else 'competencia'), '',
              'Generado %s · %d competidores revisados.' % (datos['generado'], len(datos['competidores'])), '']
    if r['cliente'] is not None:
        lineas.append('- Puntuación del cliente: **%d/100**' % r['cliente'])
    if r['promedio_competencia'] is not None:
        lineas.append('- Promedio de la competencia: **%d/100**' % r['promedio_competencia'])
    if r['mejor_competidor']:
        lineas.append('- Mejor competidor: **%s** (%d/100)' % (r['mejor_competidor']['sitio'], r['mejor_competidor']['puntuacion']))
    lineas += ['', '## Plan de mejora', '']
    for m in comp['plan']:
        quien = ', '.join(q['sitio'] for q in m['competidores_que_lo_hacen']) or 'nadie (oportunidad)'
        lineas.append('- **%s** · %s · impacto %s, esfuerzo %s · lo hacen: %s' % (
            m['que_cambiar'], m['area'], m['impacto'], m['esfuerzo'], quien))
    if comp['terminos_que_ellos_trabajan']:
        lineas += ['', '## Temas que ellos trabajan y tu cliente no', '',
                   ', '.join(t['termino'] for t in comp['terminos_que_ellos_trabajan'])]
    if datos.get('demanda') and datos['demanda']['huecos']:
        lineas += ['', '## Palabras con volumen que tu cliente no cubre', '']
        lineas += ['- %s (%s/mes)' % (h['palabra'], h['volumen_texto']) for h in datos['demanda']['huecos']]
    if datos.get('historial'):
        lineas += ['', '## Qué cambió desde el %s' % datos['historial']['anterior'], '']
        for c in datos['historial']['cambios']:
            lineas.append('- %s: %s → %s' % (c['sitio'], c['puntuacion_antes'], c['puntuacion_ahora']))
    vis = (datos.get('nicho') or {}).get('visibilidad')
    if vis and vis.get('sitios'):
        lineas += ['', '## Visibilidad en buscadores (%d búsquedas)' % vis['busquedas'], '']
        lineas += ['- %s%s: %d búsquedas, mejor lugar %s' % (
            f['sitio'], ' (cliente)' if f['rol'] == 'cliente' else '', f['apariciones'],
            '#%d' % f['mejor_posicion'] if f['mejor_posicion'] else '—') for f in vis['sitios']]
    lineas += ['', '## Límites', ''] + ['- ' + x for x in LIMITES]
    return '\n'.join(lineas) + '\n'


def _escribir(ruta, contenido, binario=False):
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(fd, 'wb' if binario else 'w', **({} if binario else {'encoding': 'utf-8'})) as f:
        f.write(contenido)


def _guardar_crudo(directorio, crudo):
    """HTML real de cada página, solo para calibrar. Vive en la carpeta del reporte, nunca en Git."""
    base = directorio / 'paginas'
    base.mkdir(mode=0o700)
    indice = []
    for sitio in crudo:
        nombre = re.sub(r'[^a-z0-9.-]+', '-', sitio['sitio'].lower())[:60] or 'sitio'
        carpeta = base / nombre
        carpeta.mkdir(mode=0o700, exist_ok=True)
        for numero, (url, html_crudo) in enumerate(sitio['paginas'], 1):
            ruta = carpeta / ('pagina-%d.html' % numero)
            _escribir(str(ruta), html_crudo)
            indice.append({'sitio': sitio['sitio'], 'url': url, 'archivo': str(ruta.relative_to(directorio))})
    _escribir(str(base / 'indice.json'), json.dumps(indice, ensure_ascii=False, indent=1))
    return str(base)


def escribir(directorio, datos, pdf=False, crudo=None):
    """Escribe reporte.html, reporte.md y datos.json en un directorio nuevo."""
    directorio = Path(directorio).expanduser()
    padre = directorio.parent
    if padre.is_symlink() or directorio.exists():
        raise VerdugoError('El directorio del reporte ya existe o es un enlace simbólico')
    padre.mkdir(parents=True, exist_ok=True, mode=0o700)
    directorio.mkdir(mode=0o700)
    limpio = publico(datos)
    contenido_html = html(limpio)
    archivos = {'html': str(directorio / 'reporte.html'), 'markdown': str(directorio / 'reporte.md'),
                'json': str(directorio / 'datos.json')}
    _escribir(archivos['html'], contenido_html)
    _escribir(archivos['markdown'], markdown(limpio))
    _escribir(archivos['json'], json.dumps(limpio, ensure_ascii=False, indent=1, sort_keys=True))
    if crudo:
        archivos['paginas_crudas'] = _guardar_crudo(directorio, crudo)
    if pdf:
        from weasyprint import HTML  # comprobado antes de capturar (cli.requerir_pdf)
        _escribir(str(directorio / 'reporte.pdf'), HTML(string=contenido_html).write_pdf(), binario=True)
        archivos['pdf'] = str(directorio / 'reporte.pdf')
    return archivos
