import io
import json
import math
import statistics
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from verdugo import cerebro
from verdugo.__main__ import main
from verdugo.cerebro import conocimiento, pronostico, texto
from verdugo.common import VerdugoError
from verdugo.engine import Engine
from verdugo.mcp import invoke, tool_definitions


def logbeta(a, b):
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def exacta(aa, ba, ab, bb):
    """P(B > A) con fórmula cerrada para parámetros enteros; oráculo de la integración."""
    return sum(math.exp(logbeta(aa + i, ba + bb) - math.log(bb + i) - logbeta(1 + i, bb) - logbeta(aa, ba))
               for i in range(ab))


class Conocimiento(unittest.TestCase):
    def test_datos_coherentes(self):
        self.assertEqual([], cerebro.validar())

    def test_cada_ficha_declara_fuente_y_limite(self):
        fichas = conocimiento.fichas()
        self.assertGreaterEqual(len(fichas), 40)
        for f in fichas:
            self.assertTrue(f['limites'].strip(), f['id'])
            self.assertTrue(f['fuentes'] or f['nivel'] == 'metodo-propio', f['id'])

    def test_las_fichas_no_usan_lenguaje_de_promesa(self):
        promesas = conocimiento.cargar('reglas')['lexicos']['promesa']
        for f in conocimiento.fichas():
            cuerpo = ' '.join([f['titulo'], f['principio'], f['medir']] + f['aplicar'])
            self.assertEqual([], texto.coincidencias(promesas, texto.tokens(cuerpo), cuerpo), f['id'])

    def test_estado_es_solo_lectura(self):
        estado = cerebro.estado()
        self.assertEqual((False, []), (estado['red'], estado['problemas']))
        self.assertIn('execute', estado['escritura'])
        self.assertEqual(estado['fichas'], sum(estado['por_tema'].values()))

    def test_buscar_ordena_por_relevancia(self):
        self.assertEqual('plataforma-instagram-senales', cerebro.buscar('envíos instagram')[0]['id'])
        self.assertEqual('ventas-responder-en-una-hora', cerebro.buscar('responder prospectos primera hora')[0]['id'])
        self.assertTrue(all(f['tema'] == 'neuro' for f in cerebro.buscar(tema='neuro')))
        self.assertEqual([], cerebro.buscar('zzzzqqq'))
        with self.assertRaises(VerdugoError): cerebro.buscar(tema='inexistente')
        with self.assertRaises(VerdugoError): cerebro.buscar(limite=0)

    def test_ficha_desconocida_falla(self):
        with self.assertRaises(VerdugoError): cerebro.ficha('no-existe')


class Texto(unittest.TestCase):
    def test_normaliza_y_separa(self):
        self.assertEqual(['manana', 'envialo', 'a', 'tu', 'nino'], texto.tokens('¡Mañana envíalo a TU niño!'))
        self.assertEqual(2, len(texto.oraciones('Uno. ¿Dos?\n\n...')))

    def test_coincidencias(self):
        toks = texto.tokens('Resultados garantizados al 100% y por fin sin riesgo')
        self.assertEqual(['garantizados', '100%', 'sin riesgo'],
                         texto.coincidencias(['garantizad*', '=100%', 'sin riesgo', 'milagro*'], toks, 'al 100% hoy'))

    def test_porcentaje(self):
        self.assertEqual(['3', '4.5', '0.25', '12.3'], [texto.porcentaje(v) for v in (0.03, 0.045, 0.0025, 0.123)])


class Revisor(unittest.TestCase):
    BUENA = ('¿Te llegó un citatorio y no sabes qué hacer? En Despacho Norte te explico 3 pasos para no perder tu caso. '
             'Ayer un cliente llegó con miedo y hoy está tranquilo. Mándaselo a quien lo necesite y escríbenos por WhatsApp.')

    def estados(self, pieza):
        return {r['id']: r['estado'] for r in cerebro.revisar(pieza)['revisiones']}

    def test_pieza_completa(self):
        r = cerebro.revisar({'canal': 'video-corto', 'marca': 'Despacho Norte', 'texto': self.BUENA})
        self.assertEqual(r['resumen']['aplicables'], r['resumen']['cumple'])
        self.assertEqual([], r['prioridades'])
        self.assertIn('no predice', r['nota'])

    def test_pieza_generica_con_promesa(self):
        e = self.estados({'canal': 'video-corto', 'texto': 'Hola, somos una empresa líder con calidad y resultados garantizados.'})
        self.assertEqual('alerta', e['sin-promesas'])
        self.assertEqual('falta', e['arranque-directo'])
        self.assertEqual(('falta', 'falta'), (e['concreto'], e['motivo-para-enviar']))
        self.assertEqual('sin-dato', e['marca-presente'])

    def test_promesa_va_primero(self):
        r = cerebro.revisar({'canal': 'mensaje', 'texto': 'Te garantizamos resultados inmediatos sin riesgo. Escríbeme.'})
        self.assertEqual('sin-promesas', r['prioridades'][0])

    def test_marca_tarde_y_ausente(self):
        largo = ' '.join(['palabra'] * 40)
        self.assertEqual('parcial', self.estados({'canal': 'publicacion', 'marca': 'Norte', 'texto': largo + ' Norte.'})['marca-presente'])
        self.assertEqual('falta', self.estados({'canal': 'publicacion', 'marca': 'Norte', 'texto': largo})['marca-presente'])

    def test_duracion_de_anuncio(self):
        self.assertEqual('cumple', self.estados({'canal': 'anuncio-video', 'texto': ' '.join(['dato'] * 70)})['duracion-anuncio'])
        self.assertEqual('falta', self.estados({'canal': 'anuncio-video', 'texto': ' '.join(['dato'] * 200)})['duracion-anuncio'])

    def test_anuncio_de_busqueda(self):
        pieza = {'canal': 'busqueda', 'marca': 'Norte',
                 'titulos': 'Abogados Norte en CDMX\nPrimera consulta en 24 h\nAgenda hoy por WhatsApp\nUn título que se pasa del límite permitido',
                 'descripciones': ['Te decimos el costo antes de empezar.', 'Atención en Polanco y en línea.']}
        e = self.estados(pieza)
        self.assertEqual(('parcial', 'parcial', 'falta', 'cumple', 'cumple', 'cumple'),
                         tuple(e[k] for k in ('rsa-titulos', 'rsa-descripciones', 'rsa-largo', 'rsa-variedad', 'rsa-especifico', 'rsa-marca')))
        pieza['titulos'] = ['Abogados', 'Abogados', 'abogados']
        self.assertEqual('falta', self.estados(pieza)['rsa-variedad'])

    def test_entradas_invalidas(self):
        for pieza in ({'canal': 'radio', 'texto': 'x'}, {'canal': 'video-corto'}, {'canal': 'video-corto', 'texto': '...'},
                      {'canal': 'busqueda'}, {'canal': 'video-corto', 'texto': 'x', 'extra': 1}, {'canal': 'video-corto', 'texto': 'x' * 20001}):
            with self.assertRaises(VerdugoError): cerebro.revisar(pieza)


class Pronostico(unittest.TestCase):
    def test_integracion_coincide_con_formula_cerrada(self):
        for (ea, ta, eb, tb) in ((12, 400, 27, 410), (0, 50, 3, 60), (5, 5000, 9, 5200), (300, 1000, 310, 1000), (2, 9, 40000, 100000)):
            probas, _ = pronostico.probabilidades([(1 + ea, 1 + ta - ea), (1 + eb, 1 + tb - eb)])
            self.assertAlmostEqual(exacta(1 + ea, 1 + ta - ea, 1 + eb, 1 + tb - eb), probas[1], places=3)
            self.assertAlmostEqual(1, sum(probas), places=9)

    def test_sin_datos_no_hay_favorita(self):
        r = cerebro.comparar({'variantes': [{'nombre': 'A', 'exitos': 0, 'total': 0}, {'nombre': 'B', 'exitos': 0, 'total': 0}]})
        self.assertAlmostEqual(0.5, r['variantes'][0]['probabilidad_mejor'], places=3)
        self.assertEqual(('faltan-datos', None), (r['decision'], r['variantes'][0]['tasa']))

    def test_decisiones(self):
        def decision(a, b, **extra):
            return cerebro.comparar(dict({'variantes': [dict(nombre='A', exitos=a[0], total=a[1]), dict(nombre='B', exitos=b[0], total=b[1])]}, **extra))
        r = decision((12, 400), (27, 410))
        self.assertEqual(('ganadora', 'B'), (r['decision'], r['mejor']))
        self.assertIn('B tiene 99 por ciento', r['mensaje'])
        self.assertEqual('ventaja', decision((20, 400), (30, 400))['decision'])
        self.assertEqual('sin-diferencia', decision((20, 400), (21, 400))['decision'])
        self.assertEqual('faltan-datos', decision((3, 40), (9, 40))['decision'])
        self.assertEqual('ganadora', decision((3, 40), (15, 40), minimo=40)['decision'])
        self.assertNotIn('ventas aseguradas', r['nota'])

    def test_intervalo_contiene_la_tasa(self):
        r = cerebro.comparar({'variantes': [{'nombre': str(i), 'exitos': 10 * (i + 1), 'total': 500} for i in range(4)]})
        for v in r['variantes']:
            self.assertTrue(v['intervalo'][0] < v['tasa'] < v['intervalo'][1])
        self.assertAlmostEqual(1, sum(v['probabilidad_mejor'] for v in r['variantes']), places=3)
        self.assertEqual('3', r['mejor'])

    def test_normal_inversa(self):
        for p in (0.001, 0.02, 0.2, 0.5, 0.8, 0.975, 0.999):
            self.assertAlmostEqual(statistics.NormalDist().inv_cdf(p), pronostico.normal_inversa(p), places=7)

    def test_muestra(self):
        r = cerebro.muestra({'tasa_base': 0.03, 'mejora_relativa': 0.5})
        self.assertEqual((2518, 5036), (r['por_variante'], r['total']))
        self.assertIn('3 por ciento', r['mensaje'])
        self.assertGreater(cerebro.muestra({'tasa_base': 0.03, 'mejora_relativa': 0.1})['por_variante'], r['por_variante'])

    def test_entradas_invalidas(self):
        malas = ({'variantes': [{'nombre': 'A', 'exitos': 1, 'total': 2}]},
                 {'variantes': [{'nombre': 'A', 'exitos': 3, 'total': 2}, {'nombre': 'B', 'exitos': 1, 'total': 2}]},
                 {'variantes': [{'nombre': 'A', 'exitos': 1, 'total': 2}, {'nombre': 'A', 'exitos': 1, 'total': 2}]},
                 {'variantes': [{'nombre': 'A', 'exitos': True, 'total': 2}, {'nombre': 'B', 'exitos': 1, 'total': 2}]},
                 {'variantes': [{'nombre': 'A', 'exitos': 1.5, 'total': 2}, {'nombre': 'B', 'exitos': 1, 'total': 2}]})
        for mala in malas:
            with self.assertRaises(VerdugoError): cerebro.comparar(mala)
        for mala in ({'tasa_base': 0, 'mejora_relativa': 0.5}, {'tasa_base': 0.6, 'mejora_relativa': 1}):
            with self.assertRaises(VerdugoError): cerebro.muestra(mala)


class Plan(unittest.TestCase):
    def test_plan_completo(self):
        r = cerebro.planear({'objetivo': 'clientes-ya', 'canales': ['whatsapp', 'tiktok', 'instagram', 'google-maps'],
                             'pauta_mensual': 3000, 'tasa_base': 0.02, 'giro': 'despacho'})
        self.assertEqual({'total': 12, 'marca': 5, 'activacion': 7, 'por_semana': 3, 'semanas': 4}, r['piezas'])
        self.assertEqual(12, sum(p['piezas'] for p in r['pilares']))
        self.assertEqual(4, len(r['calendario']))
        piezas = [p for s in r['calendario'] for p in s['piezas']]
        self.assertEqual(7, sum(1 for p in piezas if p['proposito'] == 'activacion'))
        self.assertEqual({'instagram', 'tiktok'}, {p['canal'] for p in piezas})
        self.assertEqual(3000, r['pauta']['prueba'] + r['pauta']['marca'] + r['pauta']['activacion'])
        self.assertEqual('criterio', r['reparto']['origen'])
        self.assertIn('envíos entre alcance', r['calendario'][0]['experimento']['descripcion'])
        self.assertIn('muestra', r)
        self.assertTrue(any('no garantiza' in a['texto'] for a in r['advertencias']))

    def test_sin_canales_de_contenido(self):
        r = cerebro.planear({'objetivo': 'ambos', 'canales': ['google-busqueda', 'whatsapp']})
        self.assertEqual(([], 'evidencia', 0), (r['calendario'], r['reparto']['origen'], r['pauta']['mensual']))
        self.assertIn('sin_contenido', r)
        self.assertIn('base-anuncios', [b['id'] for b in r['bases']])
        self.assertNotIn('base-emision', [b['id'] for b in r['bases']])

    def test_entradas_invalidas(self):
        for mala in ({'objetivo': 'fama', 'canales': ['tiktok']}, {'objetivo': 'ambos', 'canales': []},
                     {'objetivo': 'ambos', 'canales': ['tiktok', 'tiktok']}, {'objetivo': 'ambos', 'canales': ['radio']},
                     {'objetivo': 'ambos', 'canales': ['tiktok'], 'semanas': 99}, {'objetivo': 'ambos', 'canales': ['tiktok'], 'pauta_mensual': 10.5}):
            with self.assertRaises(VerdugoError): cerebro.planear(mala)


class Superficies(unittest.TestCase):
    def cli(self, *args):
        salida, errores = io.StringIO(), io.StringIO()
        with redirect_stdout(salida), redirect_stderr(errores):
            codigo = main(list(args))
        return codigo, json.loads(salida.getvalue() or errores.getvalue())

    def test_cli_no_necesita_configuracion_ni_estado(self):
        codigo, estado = self.cli('--state', '/ruta/que/no/existe.sqlite3', 'cerebro', 'estado')
        self.assertEqual((0, []), (codigo, estado['problemas']))
        self.assertEqual(0, self.cli('cerebro', 'buscar', 'reseñas', '--tema', 'busqueda')[0])
        self.assertEqual('neuro-arranque-video', self.cli('cerebro', 'ficha', 'neuro-arranque-video')[1]['id'])
        codigo, r = self.cli('cerebro', 'revisar', json.dumps({'canal': 'mensaje', 'texto': 'Hola, ¿tienes 5 minutos?'}))
        self.assertEqual((0, 'mensaje'), (codigo, r['canal']))
        self.assertEqual(2518, self.cli('cerebro', 'muestra', '{"tasa_base":0.03,"mejora_relativa":0.5}')[1]['por_variante'])
        self.assertEqual('ambos', self.cli('cerebro', 'plan', '{"objetivo":"ambos","canales":["tiktok"]}')[1]['objetivo'])

    def test_cli_rechaza_entradas_malas(self):
        for args in (('cerebro', 'ficha', 'nada'), ('cerebro', 'revisar'), ('cerebro', 'panel'), ('cerebro', 'pronostico', '{"variantes":[]}')):
            codigo, r = self.cli(*args)
            self.assertNotEqual(0, codigo)
            self.assertIn('error', r)

    def test_mcp_expone_las_herramientas_del_cerebro(self):
        definiciones = {d['name']: d for d in tool_definitions()}
        self.assertEqual(set(cerebro.HERRAMIENTAS), {n for n in definiciones if n.startswith('verdugo_cerebro_')})
        for nombre in cerebro.HERRAMIENTAS:
            esperado = False if nombre == 'verdugo_cerebro_registrar' else True
            self.assertEqual(esperado, definiciones[nombre]['annotations']['readOnlyHint'], nombre)
            self.assertFalse(definiciones[nombre]['annotations']['destructiveHint'], nombre)
        engine = Engine(':memory:')
        self.addCleanup(engine.close)
        antes = engine.events(0)
        self.assertTrue(invoke(engine, 'verdugo_cerebro_buscar', {'consulta': 'arranque', 'limite': 2}))
        self.assertEqual('video-corto', invoke(engine, 'verdugo_cerebro_revisar', {'pieza': {'canal': 'video-corto', 'texto': 'Mira esto.'}})['canal'])
        self.assertIn('decision', invoke(engine, 'verdugo_cerebro_pronostico', {'solicitud': {'variantes': [
            {'nombre': 'A', 'exitos': 1, 'total': 10}, {'nombre': 'B', 'exitos': 2, 'total': 10}]}}))
        self.assertIn('bases', invoke(engine, 'verdugo_cerebro_plan', {'solicitud': {'objetivo': 'ambos', 'canales': ['tiktok']}}))
        self.assertEqual(antes, engine.events(0))
        with self.assertRaises(VerdugoError): invoke(engine, 'verdugo_cerebro_revisar', {'pieza': {'canal': 'video-corto', 'texto': 'x'}, 'execute': True})

    def test_codigo_sin_red_ni_procesos(self):
        for ruta in Path(cerebro.__file__).parent.glob('*.py'):
            fuente = ruta.read_text(encoding='utf-8')
            for prohibido in ('urllib', 'socket', 'http.client', 'subprocess', 'requests', 'sqlite3'):
                self.assertNotIn(prohibido, fuente, ruta.name)

    def test_no_integra_el_catalogo_archivado(self):
        for ruta in Path(cerebro.__file__).parent.rglob('*'):
            if ruta.is_file() and ruta.suffix in ('.py', '.json', '.js', '.html'):
                self.assertNotIn('cerebro-150.json', ruta.read_text(encoding='utf-8').replace('`sources/cerebro-150.json`', ''), ruta.name)


if __name__ == '__main__':
    unittest.main()
