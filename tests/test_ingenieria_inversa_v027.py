"""Ingeniería inversa (v0.27): todo sin red; el HTTP se inyecta con sitios sintéticos."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import socket
import stat
import tempfile
import unittest
from unittest.mock import patch

from verdugo import subscriptions
from verdugo.__main__ import main
from verdugo.catalog import catalog
from verdugo.common import VerdugoError
from verdugo.engine import Engine
from verdugo.ingenieria_inversa import (analisis, captura, catalogo, cli, comparar, dominios, historial, huellas,
                                        lectura, lighthouse, nicho, oferta, palabras, radar, renderizar, reporte)
from verdugo.transport import TransportError

F = Path(__file__).resolve().parent / 'fixtures' / 'ingenieria_inversa'
H = {'content-type': 'text/html; charset=utf-8'}


def sitios():
    return {
        'https://cliente.example/': (200, {'content-type': 'text/html', 'server': 'Apache'}, F / 'cliente.html'),
        'https://cliente.example/robots.txt': (404, {}, b''),
        'https://cliente.example/nosotros': (200, H, b'<html><title>Nosotros</title><body><h2>Nuestro equipo</h2></body></html>'),
        'https://cliente.example/contacto': (200, H, b'<html><title>Contacto</title><body>contacto@cliente.example</body></html>'),
        'http://alfa-defensa.example/': (301, {'location': 'https://alfa-defensa.example/'}, b''),
        'https://alfa-defensa.example/': (200, dict(H, **{'cf-ray': 'x', 'strict-transport-security': 'max-age=1'}),
                                          F / 'alfa.html'),
        'https://alfa-defensa.example/robots.txt': (200, {}, b'User-agent: *\nDisallow: /contacto/\n'
                                                    b'Sitemap: https://alfa-defensa.example/sitemap_index.xml\n'),
        'https://alfa-defensa.example/sitemap_index.xml': (200, {}, b'<xml/>'),
        'https://alfa-defensa.example/servicios/': (200, H, F / 'alfa_servicios.html'),
        'https://alfa-defensa.example/blog/': (200, H, b'<html><title>Blog</title><body><h2>Guia</h2></body></html>'),
        'https://alfa-defensa.example/aviso-de-privacidad/': (200, H, b'<html><body>Aviso de privacidad</body></html>'),
        'https://beta-abogados.example/': (200, H, F / 'beta.html'),
        'https://beta-abogados.example/robots.txt': (404, {}, b''),
        'https://beta-abogados.example/sitemap.xml': (200, {}, b'<xml/>'),
        'https://beta-abogados.example/aviso-privacidad': (200, H, b'<html><body>Aviso de privacidad</body></html>'),
        'https://gamma.example/': (200, dict(H, **{'x-vercel-id': 'iad1::abc'}), F / 'gamma.html'),
        'https://gamma.example/robots.txt': (404, {}, b''),
        'https://lejano.example/': (302, {'location': 'https://otro-negocio.example/'}, b''),
        'https://lejano.example/robots.txt': (404, {}, b''),
        'https://cerrado.example/robots.txt': (503, {}, b''),
        'https://cerrado.example/': (200, H, b'<html>no debe leerse</html>'),
    }


class FakeHTTP:
    def __init__(self, tabla=None):
        self.tabla = tabla if tabla is not None else sitios()
        self.llamadas = []

    def __call__(self, url, timeout):
        self.llamadas.append(url)
        status, headers, body = self.tabla.get(url, (404, {}, b''))
        if isinstance(body, Path):
            body = body.read_bytes()
        return {'status': status, 'headers': headers, 'body': body, 'ms': 300}


def navegador(tabla=None):
    http = FakeHTTP(tabla)
    pausas = []
    return captura.Navegador(http=http, pausa=1.0, dormir=pausas.append), http, pausas


def documento(nombre, url='https://alfa-defensa.example/'):
    return lectura.leer((F / nombre).read_text(encoding='utf-8'), url)


class CatalogoTests(unittest.TestCase):
    def test_cien_piezas_libres_fijadas_y_cruzadas_con_verdugo(self):
        registros = catalogo.load()
        self.assertEqual(100, len(registros))
        resumen = catalogo.summary()
        self.assertEqual({'primeros_20': 20, 'ampliacion_80': 80}, resumen['por_lista'])
        self.assertEqual({'en_catalogo_verdugo': 44, 'opcional_en_modulo': 2, 'referencia_sin_adaptador': 54},
                         resumen['por_estado'])
        self.assertTrue(set(resumen['por_licencia']) <= catalogo.LICENCIAS)
        self.assertEqual({'10', '9'}, set(resumen['notas']))
        ids = {i['id'] for i in catalog()}
        self.assertTrue(all(r['en_verdugo'] in ids for r in registros if r['en_verdugo']))
        self.assertEqual(322, len(catalog()), 'El catálogo de 322 entradas de Verdugo no cambia')

    def test_registrar_no_es_integrar(self):
        self.assertEqual('opcional_en_modulo', catalogo.requerir('ddgs')['estado'])
        with self.assertRaisesRegex(VerdugoError, 'sin adaptador|no tiene adaptador'):
            catalogo.requerir('dembrandt')
        with self.assertRaisesRegex(VerdugoError, 'desconocida'):
            catalogo.summary('no-existe')

    def test_falla_cerrado_con_licencia_copyleft_o_nota_baja(self):
        original = json.loads(catalogo.PATH.read_text(encoding='utf-8'))
        for campo, valor, error in (('licencia', 'AGPL-3.0', 'licencia'), ('nota', 8, 'notas 9 y 10'),
                                    ('artifact_pin', 'main', 'commit')):
            documento_roto = json.loads(json.dumps(original))
            documento_roto['records'][60][campo] = valor
            with tempfile.TemporaryDirectory() as d:
                ruta = Path(d) / 'roto.json'
                ruta.write_text(json.dumps(documento_roto), encoding='utf-8')
                with self.assertRaisesRegex(VerdugoError, error):
                    catalogo.load(ruta)


class DominiosTests(unittest.TestCase):
    def test_normalizacion_estricta(self):
        self.assertEqual('https://ejemplo.com.mx/', dominios.normalizar_url('ejemplo.com.mx'))
        self.assertEqual('http://ejemplo.mx/a?b=1', dominios.normalizar_url('http://Ejemplo.MX/a?b=1#x'))
        for malo in ('ftp://ejemplo.mx', 'https://user:pw@ejemplo.mx', 'https://ejemplo.mx:8080/', 'localhost',
                     'javascript:alert(1)'):
            with self.assertRaises(VerdugoError):
                dominios.normalizar_url(malo)

    def test_dominio_registrable(self):
        self.assertEqual('ejemplo.com.mx', dominios.dominio_base('www.ejemplo.com.mx'))
        self.assertEqual('ejemplo.mx', dominios.dominio_base('blog.ejemplo.mx'))
        self.assertTrue(dominios.mismo_sitio('http://ejemplo.mx/', 'https://www.ejemplo.mx/x'))
        self.assertFalse(dominios.mismo_sitio('https://a.com.mx/', 'https://b.com.mx/'))


class CapturaTests(unittest.TestCase):
    def test_ip_privada_bloqueada_antes_de_conectar(self):
        falso = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 443))]
        with patch('socket.getaddrinfo', return_value=falso), patch('socket.socket') as sock:
            with self.assertRaisesRegex(TransportError, 'not permitted'):
                captura.http_get('https://interno.example/')
            sock.assert_not_called()

    def test_redireccion_mismo_sitio_y_bloqueo_a_otro_dominio(self):
        nav, http, _ = navegador()
        pagina = nav.pagina('http://alfa-defensa.example/')
        self.assertEqual('https://alfa-defensa.example/', pagina['url'])
        self.assertEqual(['https://alfa-defensa.example/'], pagina['redirecciones'])
        with self.assertRaisesRegex(VerdugoError, 'otro dominio bloqueada'):
            nav.pagina('https://lejano.example/')
        self.assertNotIn('https://otro-negocio.example/', http.llamadas)

    def test_robots_se_respeta_y_error_de_servidor_bloquea(self):
        nav, http, _ = navegador()
        self.assertIn('omitida', nav.pagina('https://alfa-defensa.example/contacto/'))
        self.assertNotIn('https://alfa-defensa.example/contacto/', http.llamadas)
        self.assertIn('omitida', nav.pagina('https://cerrado.example/'))
        self.assertNotIn('https://cerrado.example/', http.llamadas)

    def test_pausa_entre_peticiones_al_mismo_host(self):
        nav, _, pausas = navegador()
        nav.pagina('https://beta-abogados.example/')
        self.assertTrue(pausas and all(0 < p <= 1.0 for p in pausas))

    def test_solo_html_y_descompresion_acotada(self):
        tabla = {'https://pdf.example/robots.txt': (404, {}, b''),
                 'https://pdf.example/': (200, {'content-type': 'application/pdf'}, b'%PDF')}
        nav, _, _ = navegador(tabla)
        with self.assertRaisesRegex(VerdugoError, 'No es una página HTML'):
            nav.pagina('https://pdf.example/')
        import zlib
        bomba = zlib.compress(b'a' * (captura.MAX_DESCOMPRIMIDO + 10))
        with self.assertRaisesRegex(VerdugoError, 'excede 2 MiB'):
            captura._descomprimir(bomba, 'deflate')
        with self.assertRaisesRegex(VerdugoError, 'no soportada'):
            captura._descomprimir(b'x', 'br')

    def test_capturar_sitio_elige_paginas_utiles_y_respeta_presupuesto(self):
        nav, http, _ = navegador()
        resultado = captura.capturar_sitio(nav, 'alfa-defensa.example', 3)
        urls = [p['url'] for p in resultado['paginas']]
        self.assertEqual(3, len(urls))
        self.assertEqual('https://alfa-defensa.example/servicios/', urls[1])
        self.assertTrue(resultado['sitemap'])
        with self.assertRaises(VerdugoError):
            captura.capturar_sitio(nav, 'alfa-defensa.example', 99)


class LecturaYHuellasTests(unittest.TestCase):
    def test_lectura_de_estructura(self):
        d = documento('alfa.html')
        self.assertIn('Abogados Penalistas en CDMX', d['titulo'])
        self.assertEqual(['Abogados penalistas en CDMX'], d['encabezados']['h1'])
        self.assertEqual(['LegalService'], d['schema']['tipos'])
        self.assertTrue(d['schema']['calificacion'])
        self.assertEqual('es-MX', d['lang'])
        self.assertGreater(d['palabras'], 300)
        self.assertNotIn('gtag', d['texto'])

    def test_html_roto_no_rompe_la_lectura(self):
        d = lectura.leer('<html><head><title>x</title><body><h1>Hola<li>uno<li>dos<div><p>sin cierre<script>no',
                         'https://e.example/')
        self.assertEqual(['uno', 'dos sin cierre'], d['items_lista'])
        self.assertEqual('x', d['titulo'])

    def test_huellas_con_evidencia_e_ids(self):
        html = (F / 'alfa.html').read_text(encoding='utf-8')
        h = {x['id']: x for x in huellas.detectar(html, {'cf-ray': 'abc', 'server': 'cloudflare'})}
        for esperado in ('google-ads', 'ga4', 'meta-pixel', 'clarity', 'whatsapp', 'google-maps', 'wordpress', 'cloudflare'):
            self.assertIn(esperado, h)
        self.assertEqual(['AW-123456789'], h['google-ads']['ids'])
        self.assertEqual(['G-ALFA12345'], h['ga4']['ids'])
        self.assertEqual(['111122223333444'], h['meta-pixel']['ids'])
        self.assertNotIn('gtm', h)
        limpio = huellas.ids(huellas.detectar((F / 'cliente.html').read_text(encoding='utf-8')))
        self.assertEqual(set(), limpio)

    def test_oferta_contacto_precios_y_senales(self):
        o = oferta.extraer([documento('alfa.html'),
                            documento('alfa_servicios.html', 'https://alfa-defensa.example/servicios/')])
        self.assertEqual('5598765432', o['whatsapp'][0]['numero'])
        self.assertTrue(o['telefonos'][0]['evidencia'].startswith('enlace tel:'))
        self.assertIn('$15,000 MXN', [p['precio'] for p in o['precios']])
        self.assertEqual(['Primera consulta gratis'], o['oferta_entrada'])
        self.assertIn('Defensa penal', o['servicios'])
        self.assertNotIn('Testimonios de nuestros clientes', o['servicios'])
        self.assertTrue(o['privacidad'] and o['certificaciones'] and o['direccion'] and o['horario'])


class RadarTests(unittest.TestCase):
    def datos(self):
        nav, http, _ = navegador()
        return radar.modo_competidor(nav, 'cliente.example', ['http://alfa-defensa.example', 'beta-abogados.example',
                                                               'gamma.example', 'lejano.example'], 6), http

    def test_plan_de_mejora_con_evidencia_y_prioridad(self):
        datos, http = self.datos()
        plan = datos['comparacion']['plan']
        self.assertEqual('movil', plan[0]['id'])
        self.assertEqual('3 de 3', plan[0]['cuantos'])
        whatsapp = next(m for m in plan if m['id'] == 'whatsapp')
        self.assertEqual({'alfa-defensa.example', 'beta-abogados.example'},
                         {q['sitio'] for q in whatsapp['competidores_que_lo_hacen']})
        self.assertTrue(all(q['evidencia'] for q in whatsapp['competidores_que_lo_hacen']))
        prioridades = [m['prioridad'] for m in plan]
        self.assertEqual(sorted(prioridades, reverse=True), prioridades)
        self.assertTrue(any(m['nadie_lo_hace'] for m in plan))
        self.assertEqual(['lejano.example'], datos['comparacion']['resumen']['competidores_sin_leer'])
        self.assertNotIn('https://otro-negocio.example/', http.llamadas)

    def test_gtm_no_cuenta_como_brecha(self):
        datos, _ = self.datos()
        beta = datos['competidores'][1]
        estado = {c['id']: c['pasa'] for c in beta['chequeos']}
        self.assertIsNone(estado['google_ads'])
        self.assertTrue(estado['gtm'])

    def test_terminos_ventajas_y_aviso_de_javascript(self):
        datos, _ = self.datos()
        terminos = [t['termino'] for t in datos['comparacion']['terminos_que_ellos_trabajan']]
        self.assertIn('amparo penal', terminos)
        self.assertNotIn('abogados', terminos)  # el cliente sí lo menciona
        gamma = datos['competidores'][2]
        self.assertTrue(any('JavaScript' in a for a in gamma['avisos']))
        self.assertIn('nextjs', huellas.ids(gamma['tecnologia']))

    def test_reporte_escapa_contenido_y_no_guarda_html_crudo(self):
        tabla = sitios()
        tabla['https://xss.example/'] = (200, H, b'<html><title>&lt;script&gt;alert(1)&lt;/script&gt;</title>'
                                                 b'<body><h2>Defensa &lt;b onmouseover=x&gt; penal</h2></body></html>')
        tabla['https://xss.example/robots.txt'] = (404, {}, b'')
        nav, _, _ = navegador(tabla)
        datos = radar.modo_competidor(nav, None, ['xss.example', 'beta-abogados.example'], 2)
        html = reporte.html(reporte.publico(datos))
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertNotIn('<b onmouseover', html)
        self.assertIn('Defensa &lt;b onmouseover=x&gt; penal', html)
        with tempfile.TemporaryDirectory() as d:
            archivos = reporte.escribir(Path(d) / 'nuevo', datos)
            texto = Path(archivos['json']).read_text(encoding='utf-8')
            self.assertNotIn('"html"', texto)
            self.assertNotIn('_vocabulario', texto)
            self.assertEqual(0o600, stat.S_IMODE(os.stat(archivos['html']).st_mode))
            with self.assertRaisesRegex(VerdugoError, 'ya existe'):
                reporte.escribir(Path(d) / 'nuevo', datos)

    def test_sin_cliente_el_plan_son_practicas_de_la_competencia(self):
        nav, _, _ = navegador()
        datos = radar.modo_competidor(nav, None, ['alfa-defensa.example', 'beta-abogados.example'], 2)
        self.assertTrue(datos['comparacion']['plan'])
        self.assertFalse(any(m['nadie_lo_hace'] for m in datos['comparacion']['plan']))

    def test_cliente_no_se_cuenta_como_competidor(self):
        with self.assertRaisesRegex(VerdugoError, 'distintos del cliente'):
            radar.validar_competidor('cliente.example', ['www.cliente.example'], 2)
        with self.assertRaises(VerdugoError):
            radar.validar_competidor(None, ['a%d.example' % i for i in range(11)], 2)


class NichoTests(unittest.TestCase):
    def test_sin_ddgs_devuelve_error_y_no_inventa(self):
        with patch.dict('sys.modules', {'ddgs': None}):
            with self.assertRaisesRegex(VerdugoError, 'ddgs'):
                nicho.buscar('abogados penalistas', 'CDMX')

    def test_filtra_directorios_y_deduplica(self):
        def buscador(consulta, maximo):
            return [{'href': 'https://www.doctoralia.com.mx/x', 'title': 'dir'},
                    {'href': 'https://www.alfa-defensa.example/', 'title': 'Alfa'},
                    {'href': 'https://alfa-defensa.example/blog/', 'title': 'Alfa blog'},
                    {'href': 'https://facebook.com/beta', 'title': 'fb'},
                    {'href': 'https://beta-abogados.example/', 'title': 'Beta'},
                    {'href': 'https://cliente.example/', 'title': 'Cliente'},
                    {'href': 'https://www.cdmx.gob.mx/', 'title': 'gob'}]
        r = nicho.buscar('abogados', 'CDMX', ['cliente.example'], buscador)
        self.assertEqual(['alfa-defensa.example', 'beta-abogados.example'], [c['dominio'] for c in r['candidatos']])
        self.assertEqual(2 * len(nicho.consultas('abogados', 'CDMX')), r['candidatos'][0]['apariciones'])

    def test_modo_nicho_elige_a_los_mas_fuertes(self):
        def buscador(consulta, maximo):
            return [{'href': 'https://gamma.example/'}, {'href': 'https://beta-abogados.example/'},
                    {'href': 'https://alfa-defensa.example/'}]
        nav, _, _ = navegador()
        datos = radar.modo_nicho(nav, 'abogados penalistas', 'CDMX', 'cliente.example', top=2, paginas=2,
                                 buscador=buscador)
        self.assertEqual(['alfa-defensa.example', 'beta-abogados.example'], [p['etiqueta'] for p in datos['competidores']])
        self.assertEqual('ddgs', datos['nicho']['fuente'])
        nav, http, _ = navegador()
        datos = radar.modo_nicho(nav, 'abogados penalistas', 'CDMX', None, top=2, paginas=1,
                                 buscador=buscador, excluir=['www.alfa-defensa.example'])
        self.assertNotIn('alfa-defensa.example', [p['etiqueta'] for p in datos['competidores']])
        self.assertFalse(any('alfa-defensa' in u for u in http.llamadas))

    def test_lista_propia(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'lista.txt'
            ruta.write_text('# mis competidores\nalfa-defensa.example\nhttps://beta-abogados.example/  # beta\n')
            self.assertEqual(2, len(nicho.leer_lista(ruta)))


LISTA_TOP = ('<html><head><title>Top 10 Abogados Penalistas en CDMX - 2026</title></head><body>'
             + ''.join('<h2>%d. Despacho %d &amp; Asociados</h2><p>Tel 55 1234 56%02d</p>' % (i, i, i) for i in range(1, 11))
             + '</body></html>').encode()
PLATAFORMA = (b'<html><head><title>Encuentra los mejores abogados</title></head><body><h1>Abogados</h1>'
              b'<p>Compara perfiles. \xc2\xbfEres abogado? Haz crecer tu despacho con nosotros.</p></body></html>')


class CalibracionTests(unittest.TestCase):
    """Casos sacados de las corridas reales (penalistas y arquitectura en CDMX, nov 2026)."""

    def test_directorios_y_listas_se_descartan_por_contenido(self):
        lista = lectura.leer(LISTA_TOP.decode(), 'https://top-penalistas.example/')
        self.assertTrue(any('lista numerada' in r for r in nicho.senales_directorio(lista)))
        plataforma = lectura.leer(PLATAFORMA.decode(), 'https://encuentra.example/')
        self.assertEqual(2, len(nicho.senales_directorio(plataforma)))
        # Un despacho que usa «los mejores» en su título no se tira por una sola señal.
        despacho = lectura.leer('<html><title>Los mejores abogados penalistas en CDMX | Alfa</title><body>'
                                '<h2>Defensa penal</h2></body></html>', 'https://alfa-defensa.example/')
        self.assertEqual([], nicho.senales_directorio(despacho))
        self.assertTrue(nicho.es_directorio('legalrank.mx'))

    def test_modo_nicho_descarta_directorios_y_lo_explica(self):
        tabla = sitios()
        tabla['https://top-penalistas.example/'] = (200, H, LISTA_TOP)
        tabla['https://top-penalistas.example/robots.txt'] = (404, {}, b'')

        def buscador(consulta, maximo):
            return [{'href': 'https://top-penalistas.example/'}, {'href': 'https://beta-abogados.example/'},
                    {'href': 'https://alfa-defensa.example/'}]
        nav, _, _ = navegador(tabla)
        datos = radar.modo_nicho(nav, 'abogados penalistas', 'CDMX', None, top=3, paginas=1, buscador=buscador)
        self.assertNotIn('top-penalistas.example', [p['etiqueta'] for p in datos['competidores']])
        descartes = datos['nicho']['descartados']
        self.assertEqual('top-penalistas.example', descartes[0]['dominio'])
        self.assertIn('No se hallaron 3', datos['nicho']['nota'])
        self.assertIn('Descartados', reporte.html(reporte.publico(datos)))

    def test_revistas_y_portales_de_rankings_se_descartan(self):
        revista = lectura.leer('<html lang="en"><title>Eyes</title><body>' + ''.join(
            '<h2>House number %d by a famous studio in a far away city</h2>' % i for i in range(22))
            + '</body></html>', 'https://revista.example/')
        self.assertEqual(2, len(nicho.senales_directorio(revista)))
        rankings = lectura.leer('<html><title>Guía</title><body>' + ''.join(
            '<h2>Los 10 mejores %s en CDMX</h2>' % g for g in ('dentistas', 'notarios', 'gimnasios'))
            + '</body></html>', 'https://guia.example/')
        self.assertTrue(nicho.senales_directorio(rankings))
        # Un estudio con sitio en inglés sigue contando: una sola señal.
        estudio = lectura.leer('<html lang="en"><title>Studio</title><body><h2>Interiors</h2></body></html>',
                               'https://studio.example/')
        self.assertEqual([], nicho.senales_directorio(estudio))
        self.assertIn('abogados Polanco CDMX', nicho.consultas('abogados', 'CDMX'))
        # Región mx-es: «Santa Fe» también es Argentina; esos dominios no son competencia local.
        self.assertTrue(nicho.es_extranjero('estudio.com.ar'))
        self.assertTrue(nicho.es_extranjero('despacho.es'))
        self.assertFalse(nicho.es_extranjero('despacho.com.mx'))
        self.assertFalse(nicho.es_extranjero('estudio.com'))
        r = nicho.candidatos([(1, {'href': 'https://estudio.com.ar/'}), (2, {'href': 'https://estudio.mx/'})])
        self.assertEqual(['estudio.mx'], [c['dominio'] for c in r])

    def test_modo_nicho_sigue_la_redireccion_a_otro_dominio(self):
        tabla = sitios()
        tabla['https://viejo-despacho.example/'] = (301, {'location': 'https://beta-abogados.example/'}, b'')
        tabla['https://viejo-despacho.example/robots.txt'] = (404, {}, b'')

        def buscador(consulta, maximo):
            return [{'href': 'https://viejo-despacho.example/'}, {'href': 'https://alfa-defensa.example/'}]
        nav, _, _ = navegador(tabla)
        datos = radar.modo_nicho(nav, 'abogados', 'Polanco', None, top=2, paginas=1, buscador=buscador)
        self.assertEqual({'alfa-defensa.example', 'beta-abogados.example'},
                         {p['etiqueta'] for p in datos['competidores']})
        self.assertIn('redirige a beta-abogados.example', datos['nicho']['descartados'][0]['razon'])

    def test_visibilidad_en_buscadores_incluye_al_cliente(self):
        def buscador(consulta, maximo):
            filas = [{'href': 'https://www.doctoralia.com.mx/x'}, {'href': 'https://alfa-defensa.example/'},
                     {'href': 'https://beta-abogados.example/'}]
            if 'Polanco' in consulta:
                filas.append({'href': 'https://cliente.example/servicios'})
            return filas
        nav, _, _ = navegador()
        datos = radar.modo_nicho(nav, 'abogados', 'CDMX', 'cliente.example', top=2, paginas=1, buscador=buscador)
        vis = datos['nicho']['visibilidad']
        self.assertEqual(len(nicho.consultas('abogados', 'CDMX')), vis['busquedas'])
        cli = next(f for f in vis['sitios'] if f['rol'] == 'cliente')
        self.assertEqual((1, 4, ['abogados Polanco CDMX']), (cli['apariciones'], cli['mejor_posicion'], cli['consultas']))
        alfa = next(f for f in vis['sitios'] if f['sitio'] == 'alfa-defensa.example')
        self.assertEqual((vis['busquedas'], 2), (alfa['apariciones'], alfa['mejor_posicion']))
        self.assertEqual(['doctoralia.com.mx'], vis['directorios_arriba'])
        pagina = reporte.html(reporte.publico(datos))
        self.assertIn('Visibilidad en buscadores', pagina)
        self.assertIn('Tu cliente apareció en 1.', pagina)
        self.assertIn('Visibilidad en buscadores', reporte.markdown(reporte.publico(datos)))

    def test_busqueda_cambia_de_motor_si_uno_falla(self):
        motores, pausas = [], []

        class DDGS:
            def text(self, consulta, **kw):
                motores.append(kw['backend'])
                if kw['backend'] == 'auto':
                    raise RuntimeError('ratelimit')
                return [{'href': 'https://alfa-defensa.example/'}]
        modulo = type('M', (), {'DDGS': DDGS})
        with patch.dict('sys.modules', {'ddgs': modulo}):
            filas = nicho._buscador_ddgs(dormir=pausas.append)('abogados CDMX', 10)
        self.assertEqual([{'href': 'https://alfa-defensa.example/'}], filas)
        self.assertEqual(['auto', 'duckduckgo'], motores)
        self.assertEqual([2], pausas)

        class Caido(DDGS):
            def text(self, consulta, **kw):
                motores.append(kw['backend'])
                raise RuntimeError('caido')
        motores.clear()
        with patch.dict('sys.modules', {'ddgs': type('M', (), {'DDGS': Caido})}):
            with self.assertRaises(RuntimeError):
                nicho._buscador_ddgs(dormir=pausas.append)('abogados CDMX', 10)
        self.assertEqual(nicho.INTENTOS, len(motores))

    def test_lighthouse_explica_la_falla_y_reintenta(self):
        class Proceso:
            def __init__(self, codigo, salida=b'', errores=b''):
                self.returncode, self.stdout, self.stderr = codigo, salida, errores
        llamadas = []

        def falla(comando, **kw):
            llamadas.append(comando)
            return Proceso(1, b'', b'Runtime error encountered: NO_FCP The page did not paint any content.')
        with patch.object(lighthouse, 'binario', return_value='/usr/bin/lighthouse'):
            with self.assertRaisesRegex(VerdugoError, 'NO_FCP: la página no pintó'):
                lighthouse.auditar('https://alfa-defensa.example/', ejecutar=falla)
            self.assertEqual(lighthouse.INTENTOS, len(llamadas))
            self.assertNotIn('shell', str(llamadas[0]))
            bueno = json.dumps({'lighthouseVersion': '13.6.0', 'categories': {'seo': {'score': 0.9}}}).encode()
            respuestas = [Proceso(1, b'', b'Chrome crashed'), Proceso(0, bueno)]
            r = lighthouse.auditar('https://alfa-defensa.example/', ejecutar=lambda c, **k: respuestas.pop(0))
            self.assertEqual(90, r['seo'])
            sin_codigo = Proceso(1, b'', b'Runtime error encountered: Lighthouse was unable to reliably load the '
                                         b'page you requested. Make sure you are testing the correct URL.')
            with self.assertRaisesRegex(VerdugoError, 'FAILED_DOCUMENT_REQUEST: Chrome no pudo cargar'):
                lighthouse.auditar('https://alfa-defensa.example/', ejecutar=lambda c, **k: sin_codigo)
            rechazo = json.dumps({'runtimeError': {'code': 'ERRORED_DOCUMENT_REQUEST',
                                                   'message': 'Status code: 403'}}).encode()
            with self.assertRaisesRegex(VerdugoError, 'protección contra bots.*HTTP 403'):
                lighthouse.auditar('https://alfa-defensa.example/', ejecutar=lambda c, **k: Proceso(1, rechazo))

    def test_oferta_calibrada_con_sitios_reales(self):
        html = ('<html><title>Estudio</title><body>'
                '<a href="https://wa.me/525522491936/?text=Hola">INICIAR WHATSAPP</a>'
                '<a href="https://wa.link/abc123">WhatsApp</a>'
                '<a href="https://api.whatsapp.com/send?text=mira%%20esto">Compartir</a>'
                '<p>+ 0 años de trayectoria · Más de 300 casos · Desde 2014 · © desde %d</p>'
                '<nav><a href="/servicios/interiorismo/">Interiorismo</a><a href="/servicios/">Ver servicios</a></nav>'
                '<h2>⚖️ Interiorismo</h2><h2>#weareall</h2><h2>Remodelación</h2>'
                '<a href="/proyectos/interiores/agata">Ágatha Ver proyecto</a><h3>Ágatha</h3>'
                '<p>¿Cuánto tienes para el proyecto? Selecciona una opción: Menos de $500,000 MXN</p>'
                '<p>Asesoría inicial desde $2,000 MXN</p>'
                '<p>Cédula profesional 13195234</p></body></html>') % __import__('datetime').date.today().year
        o = oferta.extraer([lectura.leer(html, 'https://estudio.example/')])
        self.assertEqual(['5522491936', 'enlace corto (número no visible)'], [w['numero'] for w in o['whatsapp']])
        self.assertEqual(['Más de 300 casos', 'Desde 2014'], o['experiencia'])
        self.assertEqual(['Interiorismo', 'Remodelación'], o['servicios'])
        self.assertEqual(['$2,000 MXN'], [p['precio'] for p in o['precios']])
        self.assertEqual(['$500,000 MXN'], [p['precio'] for p in o['rangos_presupuesto']])
        self.assertIn('13195234', o['certificaciones'])
        plantilla = oferta.extraer([lectura.leer('<a href="tel:5512345678">55 1234 5678</a>'
                                                 '<h2>Estudio Lumen</h2><h2>Tu espacio, transformado</h2>'
                                                 '<h2>Diseño de cocinas</h2>', 'https://www.estudiolumen.example/')])
        self.assertEqual([], plantilla['telefonos'])
        self.assertEqual(['Diseño de cocinas'], plantilla['servicios'])
        ruido = oferta.extraer([lectura.leer(
            '<h2>Juan Carlos Solano Fabela</h2><h2>Lic. Ana Torres</h2><h2>CASA – T</h2><h2>La materia</h2>'
            '<h2>Revelar</h2><h2>Defensa penal</h2><h2>Juicio de amparo</h2>'
            '<p>La UMA vigente es de $117.31 MXN diarios. Fraude: 3 meses a 2 años hasta $2,531,920.</p>'
            '<p>Asesoría inicial desde $2,000 MXN.</p>', 'https://despacho.example/')])
        self.assertEqual(['Defensa penal', 'Juicio de amparo'], ruido['servicios'])
        self.assertEqual(['$2,000 MXN'], [x['precio'] for x in ruido['precios']])
        self.assertEqual(['$117.31 MXN', '$2,531,920'], [x['precio'] for x in ruido['montos_mencionados']])
        agencia = oferta.extraer([lectura.leer(
            '<p>Somos una agencia fundada en 2011 en Ciudad de México.</p>'
            '<img src="/g.png" alt="strategic partners google partner"><img src="/s.png" alt="shopify-partner-white">'
            '<img src="/f.jpg" alt="foto de la oficina">', 'https://agencia.example/')])
        self.assertEqual(['fundada en 2011'], agencia['experiencia'])
        self.assertEqual('logos: strategic partners google partner, shopify partner white', agencia['certificaciones'])
        self.assertTrue(any(h['id'] == 'whatsapp' for h in huellas.detectar(
            '<a href="https://w.app/ENIye1">Whatsapp</a>', {})))


class ComplementosTests(unittest.TestCase):
    def datos(self):
        nav, _, _ = navegador()
        return radar.modo_competidor(nav, 'cliente.example', ['alfa-defensa.example', 'beta-abogados.example'], 3)

    def test_planificador_utf16_con_rangos_y_cruce(self):
        lista = palabras.leer_planificador(F / 'planificador.csv')
        self.assertEqual(4, len(lista))  # el duplicado con mayúsculas se descarta
        self.assertEqual((1000, 10000), (lista[0]['volumen_min'], lista[0]['volumen_max']))
        datos = self.datos()
        cruce = palabras.cruzar(lista, datos['cliente'], datos['competidores'])
        amparo = next(f for f in cruce['palabras'] if f['palabra'] == 'amparo penal')
        self.assertFalse(amparo['cliente'])
        self.assertEqual(['alfa-defensa.example', 'beta-abogados.example'], amparo['competidores'])
        self.assertIn('amparo penal', [h['palabra'] for h in cruce['huecos']])

    def test_csv_sin_columnas_falla(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / 'malo.csv'
            ruta.write_text('a,b\n1,2\n', encoding='utf-8')
            with self.assertRaisesRegex(VerdugoError, 'Palabra clave'):
                palabras.leer_planificador(ruta)

    def test_historial_detecta_lo_que_cambio(self):
        actual = self.datos()
        anterior = json.loads(json.dumps(reporte.publico(actual)))
        alfa = next(p for p in anterior['competidores'] if p['etiqueta'] == 'alfa-defensa.example')
        alfa['tecnologia'] = [h for h in alfa['tecnologia'] if h['id'] != 'meta-pixel']
        next(c for c in alfa['chequeos'] if c['id'] == 'whatsapp')['pasa'] = False
        alfa['puntuacion']['total'] -= 5
        anterior['generado'] = '2026-10-30 10:00'
        cambio = historial.comparar(anterior, actual)
        fila = next(c for c in cambio['cambios'] if c['sitio'] == 'alfa-defensa.example')
        self.assertIn('Píxel de Meta', fila['tecnologia_nueva'])
        self.assertIn('Botón o enlace de WhatsApp', [g['revision'] for g in fila['gano']])
        actual['historial'] = cambio
        actual['demanda'] = palabras.cruzar(palabras.leer_planificador(F / 'planificador.csv'),
                                            actual['cliente'], actual['competidores'])
        html = reporte.html(reporte.publico(actual))
        self.assertIn('Qué cambió desde el reporte anterior', html)
        self.assertIn('Demanda del nicho', html)

    def test_lighthouse_interpreta_y_cuenta_en_chequeos(self):
        crudo = {'lighthouseVersion': '13.6.0', 'categories': {'performance': {'score': 0.42}, 'seo': {'score': 0.92},
                                                               'accessibility': {'score': 0.88},
                                                               'best-practices': {'score': 0.75}},
                 'audits': {'largest-contentful-paint': {'numericValue': 5234.2}, 'cumulative-layout-shift': {'numericValue': 0.1234}}}
        lh = lighthouse.interpretar(crudo)
        self.assertEqual({'rendimiento': 42, 'seo': 92, 'accesibilidad': 88, 'buenas_practicas': 75}, {
            k: lh[k] for k in ('rendimiento', 'seo', 'accesibilidad', 'buenas_practicas')})
        self.assertEqual(5234, lh['lcp_ms'])
        nav, _, _ = navegador()
        cap = captura.capturar_sitio(nav, 'alfa-defensa.example', 1)
        cap['lighthouse'] = lh
        estado = {c['id']: c['pasa'] for c in analisis.perfil('alfa', cap)['chequeos']}
        self.assertFalse(estado['lh_rendimiento'])
        self.assertTrue(estado['lh_seo'])
        with patch('shutil.which', return_value=None):
            with self.assertRaisesRegex(VerdugoError, 'npm install -g lighthouse'):
                lighthouse.auditar('https://alfa-defensa.example/')

    def test_reglas_del_navegador(self):
        r = renderizar.Renderizador.__new__(renderizar.Renderizador)
        r._hosts = {'alfa-defensa.example': True, 'interno.example': False}
        self.assertTrue(r.permitida('GET', 'script', 'https://alfa-defensa.example/app.js'))
        self.assertFalse(r.permitida('POST', 'xhr', 'https://alfa-defensa.example/api'))
        self.assertFalse(r.permitida('GET', 'image', 'https://alfa-defensa.example/foto.jpg'))
        self.assertFalse(r.permitida('GET', 'xhr', 'https://alfa-defensa.example/g/collect?v=2'))
        self.assertFalse(r.permitida('GET', 'script', 'https://interno.example/x.js'))
        self.assertFalse(r.permitida('GET', 'document', 'file:///etc/passwd'))
        with patch.object(renderizar, 'disponible', return_value=False):
            with self.assertRaisesRegex(VerdugoError, 'Playwright'):
                renderizar.requerir()

    def test_render_reemplaza_el_html_y_registra_errores(self):
        class Falso:
            def html(self, url):
                return url, '<html><body><h1>Pintado con JS</h1><a href="https://wa.me/5215511112222">WA</a></body></html>'
        http = FakeHTTP()
        nav = captura.Navegador(http=http, pausa=0, dormir=lambda s: None, renderizador=Falso())
        pagina = nav.pagina('https://gamma.example/')
        self.assertTrue(pagina['renderizada'])
        self.assertIn('Pintado con JS', pagina['html'])

        class Roto:
            def html(self, url):
                raise VerdugoError('No se pudo renderizar (TimeoutError)')
        nav = captura.Navegador(http=FakeHTTP(), pausa=0, dormir=lambda s: None, renderizador=Roto())
        pagina = nav.pagina('https://gamma.example/')
        self.assertFalse(pagina['renderizada'])
        self.assertIn('TimeoutError', pagina['render_error'])

    def test_guardar_html_solo_en_la_carpeta_del_reporte(self):
        nav, _, _ = navegador()
        crudo = []
        datos = radar.modo_competidor(nav, None, ['beta-abogados.example'], 1, crudo=crudo)
        with tempfile.TemporaryDirectory() as d:
            archivos = reporte.escribir(Path(d) / 'rep', datos, crudo=crudo)
            indice = json.loads((Path(archivos['paginas_crudas']) / 'indice.json').read_text(encoding='utf-8'))
            self.assertEqual('https://beta-abogados.example/', indice[0]['url'])
            self.assertTrue((Path(d) / 'rep' / indice[0]['archivo']).is_file())
            self.assertNotIn('<html', Path(archivos['json']).read_text(encoding='utf-8'))


class CliTests(unittest.TestCase):
    def correr(self, *argumentos):
        salida, errores = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(errores):
            codigo = main(list(argumentos))
        texto = salida.getvalue() or errores.getvalue()
        return codigo, json.loads(texto)

    def test_sin_execute_solo_planea_y_no_hay_red(self):
        with patch.object(captura, 'http_get', side_effect=AssertionError('sin red')), \
                patch('socket.getaddrinfo', side_effect=AssertionError('sin DNS')):
            codigo, r = self.correr('--state', ':memory:', 'ingenieria-inversa', 'competidor', '--cliente', 'cliente.example',
                                    '--competidor', 'alfa-defensa.example', '--competidor', 'www.alfa-defensa.example')
        self.assertEqual(0, codigo)
        self.assertEqual('planned', r['state'])
        self.assertEqual(['https://alfa-defensa.example/'], r['competidores'])
        codigo, r = self.correr('ingenieria-inversa', 'nicho', '--giro', 'dentistas', '--zona', 'Polanco')
        self.assertEqual('planned', r['state'])
        self.assertEqual(7, len(r['consultas']))  # Polanco no tiene equivalente
        self.assertIn('abogados Ciudad de México', nicho.consultas('abogados', 'CDMX'))

    def test_catalogo_y_modo_html_sin_red(self):
        codigo, r = self.correr('ingenieria-inversa', 'catalogo')
        self.assertEqual(100, r['total'])
        with tempfile.TemporaryDirectory() as d:
            codigo, r = self.correr('ingenieria-inversa', 'html', '--cliente', str(F / 'cliente.html'),
                                    '--competidor', '%s=https://alfa-defensa.example/' % (F / 'alfa.html'),
                                    '--competidor', str(F / 'beta.html'), '--salida', d)
            self.assertEqual(0, codigo, r)
            self.assertEqual('succeeded', r['state'])
            self.assertFalse(r['red'])
            self.assertTrue(Path(r['archivos']['html']).is_file())
            self.assertTrue(r['primeras_mejoras'])

    def test_execute_respeta_rol_e_interruptor_de_pago(self):
        with tempfile.TemporaryDirectory() as d:
            config = {'tenants': {'nexus': {'services': {}}, 'otro': {'services': {}}}}
            args = argparse.Namespace(ii_cmd='competidor', cliente=None, competidor=['alfa-defensa.example'],
                                      paginas=2, salida=d, pdf=False, execute=True, palabras=None, anterior=None,
                                      render=False, lighthouse=False, guardar_html=False)
            visor = Engine(Path(d) / 's.sqlite3', config, 'nexus', role='viewer')
            try:
                with self.assertRaisesRegex(VerdugoError, 'rol operator'):
                    cli.ejecutar(visor, args)
            finally:
                visor.close()
            cliente = Engine(Path(d) / 's.sqlite3', config, 'otro')
            try:
                subscriptions.register(cliente, 'Cliente sintético', 0, execute=True)
                with patch.object(captura, 'http_get', side_effect=AssertionError('sin red')):
                    with self.assertRaisesRegex(VerdugoError, 'Servicio apagado'):
                        cli.ejecutar(cliente, args)
            finally:
                cliente.close()

    def test_execute_produce_reporte_completo(self):
        http = FakeHTTP()
        real = captura.Navegador.__init__

        def iniciar(self, *a, **k):
            real(self, http=http, pausa=0, dormir=lambda s: None)
        with tempfile.TemporaryDirectory() as d, patch.object(captura.Navegador, '__init__', iniciar):
            codigo, r = self.correr('--state', str(Path(d) / 's.sqlite3'), 'ingenieria-inversa', 'competidor',
                                    '--cliente', 'cliente.example', '--competidor', 'alfa-defensa.example',
                                    '--competidor', 'beta-abogados.example', '--salida', str(Path(d) / 'rep'),
                                    '--paginas', '3', '--execute')
            self.assertEqual(0, codigo, r)
            self.assertEqual(2, r['resumen']['competidores_leidos'])
            html = Path(r['archivos']['html']).read_text(encoding='utf-8')
            self.assertIn('Plan de mejora', html)
            self.assertIn('Límites de este reporte', html)

    def test_pdf_sin_weasyprint_falla_antes_de_capturar(self):
        with patch('importlib.util.find_spec', return_value=None):
            with self.assertRaisesRegex(VerdugoError, 'WeasyPrint'):
                cli.requerir_pdf()


if __name__ == '__main__':
    unittest.main()
