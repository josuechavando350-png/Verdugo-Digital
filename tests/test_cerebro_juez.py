import io
import json
import os
import statistics
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from verdugo import cerebro
from verdugo.__main__ import main
from verdugo.cerebro import aprendizaje, banco, escritor, juez, memoria
from verdugo.common import VerdugoError
from verdugo.engine import Engine
from verdugo.mcp import invoke

PIEZA = {'canal': 'video-corto', 'marca': 'Despacho Norte',
         'texto': 'Si te citaron a declarar, lo peor que puedes hacer es ir solo. Hace un mes una señora llegó con el citatorio '
                  'en la mano y temblando. Revisamos su caso en una tarde y fue acompañada. En Despacho Norte la primera '
                  'revisión es sin costo. Escríbenos por WhatsApp.'}
SEMILLA = json.loads((Path(cerebro.__file__).parent / 'datos' / 'banco-semilla.json').read_text(encoding='utf-8'))


def regla(resultado, ident):
    return next(r for r in resultado['revisiones'] if r['id'] == ident)


class Juez(unittest.TestCase):
    def test_rubrica_pide_solo_reglas_de_juicio(self):
        r = juez.rubrica(PIEZA)
        ids = [x['id'] for x in r['reglas']]
        self.assertIn('arranque-directo', ids)
        self.assertNotIn('marca-presente', ids)
        self.assertNotIn('frases-cortas', ids)
        self.assertIn('<<<PIEZA', r['prompt'])
        self.assertIn(PIEZA['texto'], r['prompt'])
        self.assertEqual({'arranque', 'angulo'}, set(r['atributos']))
        busqueda = juez.rubrica({'canal': 'busqueda', 'titulos': 'Abogados en CDMX\nConsulta hoy', 'descripciones': 'Te decimos el costo.'})
        self.assertEqual({}, busqueda['atributos'])
        self.assertIn('- Abogados en CDMX', busqueda['prompt'])

    def test_cita_verificada_se_acepta_y_la_inventada_no(self):
        v = {'reglas': [
            {'id': 'arranque-directo', 'estado': 'cumple', 'citas': ['LO PEOR que puedes hacer es ir solo'], 'razon': 'Tensión'},
            {'id': 'utilidad-practica', 'estado': 'cumple', 'citas': ['te damos una guía de diez pasos'], 'razon': 'x'},
            {'id': 'concreto', 'estado': 'falta', 'citas': [], 'razon': 'Sin cifras'},
            {'id': 'marca-presente', 'estado': 'falta'},
            {'id': 'arranque-directo', 'estado': 'falta'}]}
        r = juez.verificar(PIEZA, v)
        a, u, c = regla(r, 'arranque-directo'), regla(r, 'utilidad-practica'), regla(r, 'concreto')
        self.assertEqual(('cumple', 'modelo', ['LO PEOR que puedes hacer es ir solo']), (a['estado'], a['fuente'], a['citas']))
        self.assertEqual(('falta', 'lexico'), (u['estado'], u['fuente']))
        self.assertIn('no copió', u['rechazo'])
        self.assertEqual(('falta', 'modelo'), (c['estado'], c['fuente']))
        self.assertEqual('codigo', regla(r, 'marca-presente')['fuente'])
        self.assertEqual({'aceptadas': 2, 'rechazadas': 1, 'ignoradas': 2}, {k: r['verificacion'][k] for k in ('aceptadas', 'rechazadas', 'ignoradas')})
        self.assertEqual('juez', r['modo'])

    def test_citas_demasiado_cortas_no_cuentan(self):
        v = {'reglas': [{'id': 'emocion-activa', 'estado': 'cumple', 'citas': ['en'], 'razon': 'x'},
                        {'id': 'historia-personas', 'estado': 'cumple', 'citas': ['temblando'], 'razon': 'x'}]}
        r = juez.verificar(PIEZA, v)
        self.assertEqual('lexico', regla(r, 'emocion-activa')['fuente'])
        self.assertEqual('modelo', regla(r, 'historia-personas')['fuente'])

    def test_promesas_del_modelo_requieren_cita(self):
        r = juez.verificar(PIEZA, {'promesas': [{'cita': 'fue acompañada'}, {'cita': 'te sacamos libre seguro'}]})
        p = regla(r, 'sin-promesas')
        self.assertEqual(('alerta', ['fue acompañada'], 'modelo'), (p['estado'], p['citas'], p['fuente']))
        self.assertEqual((1, 1), (r['verificacion']['promesas'], r['verificacion']['promesas_rechazadas']))
        self.assertEqual('sin-promesas', r['prioridades'][0])
        self.assertEqual('cumple', regla(juez.verificar(PIEZA, {}), 'sin-promesas')['estado'])

    def test_atributos_fuera_de_vocabulario_se_descartan(self):
        r = juez.verificar(PIEZA, {'atributos': {'arranque': 'polemica', 'angulo': 'magia', 'formato': 'carrusel'}})
        self.assertEqual({'arranque': 'polemica'}, r['atributos'])

    def test_sin_veredicto_queda_la_revision_por_palabras(self):
        base, r = cerebro.revisar(PIEZA), juez.verificar(PIEZA, {})
        self.assertEqual(base['resumen'], r['resumen'])
        self.assertEqual([], r['verificacion']['desacuerdos'])
        with self.assertRaises(VerdugoError): juez.verificar(PIEZA, [])

    def test_el_juez_corrige_lo_que_el_lexico_no_ve(self):
        item = next(i for i in SEMILLA['items'] if i['id'] == 'semilla-emocion-sin-palabras')
        pieza = {k: item[k] for k in ('canal', 'texto')}
        self.assertEqual('falta', regla(cerebro.revisar(pieza), 'emocion-activa')['estado'])
        r = juez.verificar(pieza, {'reglas': [{'id': 'emocion-activa', 'estado': 'cumple', 'citas': ['ella lo abrazó en la puerta'], 'razon': 'Alivio'}]})
        self.assertEqual('cumple', regla(r, 'emocion-activa')['estado'])
        self.assertEqual(['emocion-activa'], r['verificacion']['desacuerdos'])


class Escritor(unittest.TestCase):
    PERFIL = {'marca': 'Despacho Norte', 'datos': ['15 años de experiencia'], 'prohibidas': ['barato']}

    def test_encargo(self):
        e = escritor.encargo(PIEZA, self.PERFIL, ['Trae cifras inventadas'])
        self.assertIn('Datos comprobables: 15 años de experiencia', e['prompt'])
        self.assertLess(e['prompt'].index('FALLÓ'), e['prompt'].index('QUÉ MEJORAR'))
        self.assertIn('emocion-activa', e['pendientes'])
        self.assertTrue(e['fichas'])
        b = escritor.encargo({'canal': 'busqueda', 'titulos': ['Abogados'], 'descripciones': ['Consulta']})
        self.assertIn('máximo 30 caracteres', b['prompt'])
        self.assertIn('"titulos"', b['formato'])

    def test_borrador_bueno(self):
        b = {'texto': '¿Te citaron a declarar? No vayas solo. Una señora llegó temblando con su citatorio y salió tranquila. '
                      'Con 15 años de experiencia, en Despacho Norte revisamos tu caso sin costo. Mándaselo a quien lo necesite '
                      'y escríbenos por WhatsApp. [nombre del abogado]'}
        r = escritor.validar(PIEZA, b, self.PERFIL)
        self.assertTrue(r['aprobado'], r['fallas'])
        self.assertEqual(['nombre del abogado'], r['pendientes_dato'])
        self.assertGreaterEqual(r['despues']['cumple'], r['antes']['cumple'])

    def test_fallas_duras(self):
        b = {'texto': 'En Despacho Norte, con 300 casos ganados, te garantizamos salir libre. Somos baratos y el servicio es barato. Escríbenos por WhatsApp.'}
        ids = [f['id'] for f in escritor.validar(PIEZA, b, self.PERFIL)['fallas']]
        self.assertEqual(['promesa', 'prohibida', 'numero'], ids[:3])
        sin_marca = escritor.validar(PIEZA, {'texto': 'Escríbenos por WhatsApp. Te esperamos.'}, self.PERFIL)
        self.assertIn('marca', [f['id'] for f in sin_marca['fallas']])
        self.assertIn('empeora', [f['id'] for f in sin_marca['fallas']])
        for malo in ([], {'texto': 5}, {'texto': '...'}, {'titulos': ['x']}):
            r = escritor.validar(PIEZA, malo)
            self.assertEqual((False, 'forma'), (r['aprobado'], r['fallas'][0]['id']))

    def test_cifras_entre_corchetes_no_cuentan_como_inventadas(self):
        b = {'texto': PIEZA['texto'] + ' Llevamos [número de casos] casos y [20] años.'}
        self.assertNotIn('numero', [f['id'] for f in escritor.validar(PIEZA, b)['fallas']])

    def test_busqueda_respeta_limites(self):
        pieza = {'canal': 'busqueda', 'marca': 'Norte', 'titulos': ['Abogados Norte'], 'descripciones': ['Consulta en CDMX.', 'Atención en línea.']}
        largo = {'titulos': ['Abogados Norte en la Ciudad de México'] + ['Título %s' % c for c in 'abcdefg'], 'descripciones': ['Consulta.', 'Atención.']}
        self.assertIn('limite', [f['id'] for f in escritor.validar(pieza, largo)['fallas']])
        bien = {'titulos': ['Abogados Norte'] + ['Asesoría %s' % c for c in 'abcdefg'], 'descripciones': ['Consulta en CDMX.', 'Atención en línea.']}
        self.assertNotIn('limite', [f['id'] for f in escritor.validar(pieza, bien)['fallas']])

    def test_perfil_invalido(self):
        for malo in ([], {'color': 'x'}, {'marca': 'x' * 81}, {'prohibidas': 'barato'}, {'datos': ['x'] * 21}):
            with self.assertRaises(VerdugoError): escritor.validar_perfil(malo)


class Aprendizaje(unittest.TestCase):
    def pruebas(self, n=5, a=30, b=18, cliente=None):
        return [{'id': 'p%d' % i, 'variantes': [
            {'nombre': 'A', 'atributos': {'arranque': 'pregunta', 'angulo': 'ahorro'}, 'exitos': a, 'total': 500},
            {'nombre': 'B', 'atributos': {'arranque': 'dato', 'angulo': 'ahorro'}, 'exitos': b, 'total': 500}]}
            | ({'cliente': cliente} if cliente else {}) for i in range(n)]

    def test_detecta_el_atributo_ganador(self):
        r = aprendizaje.aprender({'pruebas': self.pruebas()})
        valores = {v['valor']: v['global'] for v in r['dimensiones']['arranque']['valores']}
        self.assertGreater(valores['pregunta']['lift'], 0)
        self.assertAlmostEqual(valores['pregunta']['efecto'], -valores['dato']['efecto'], places=4)
        self.assertEqual(('recomienda', 'pregunta'), (r['recomendaciones'][0]['tipo'], r['recomendaciones'][0]['valor']))
        self.assertIn('más de 99', r['recomendaciones'][0]['mensaje'])
        self.assertEqual([], r['dimensiones']['angulo']['valores'])

    def test_pocos_datos_no_recomiendan(self):
        r = aprendizaje.aprender({'pruebas': self.pruebas(n=1)})
        self.assertEqual([], r['recomendaciones'])
        self.assertTrue(r['sin_datos'])
        igual = aprendizaje.aprender({'pruebas': self.pruebas(a=20, b=20)})
        self.assertEqual([], igual['recomendaciones'])

    def test_cliente_se_encoge_hacia_el_global(self):
        pruebas = self.pruebas(n=4, a=30, b=18, cliente='a') + [p | {'id': 'q' + p['id']} for p in self.pruebas(n=2, a=18, b=30, cliente='b')]
        r = aprendizaje.aprender({'pruebas': pruebas, 'cliente': 'b'})
        pregunta = next(v for v in r['dimensiones']['arranque']['valores'] if v['valor'] == 'pregunta')
        solo_b = aprendizaje.aprender({'pruebas': [p for p in pruebas if p['cliente'] == 'b']})
        crudo_b = next(v for v in solo_b['dimensiones']['arranque']['valores'] if v['valor'] == 'pregunta')['global']['efecto']
        self.assertLess(crudo_b, pregunta['cliente']['efecto'])
        self.assertLess(pregunta['cliente']['efecto'], pregunta['global']['efecto'])

    def test_demo_no_cuenta(self):
        demo = [p | {'dataset': 'demo'} for p in self.pruebas()]
        self.assertEqual(0, aprendizaje.aprender({'pruebas': demo})['pruebas_usadas'])
        self.assertTrue(aprendizaje.aprender({'pruebas': demo, 'incluir_demo': True})['recomendaciones'])

    def test_phi(self):
        for x in (-3, -1.5, -0.2, 0, 0.7, 1.96, 4):
            self.assertAlmostEqual(statistics.NormalDist().cdf(x), aprendizaje.phi(x), places=6)

    def test_entradas_invalidas(self):
        base = self.pruebas(n=1)[0]
        for mala in ([base, base], [base | {'variantes': base['variantes'][:1]}],
                     [base | {'variantes': [base['variantes'][0] | {'atributos': {'arranque': 'grito'}}, base['variantes'][1]]}],
                     [base | {'variantes': [base['variantes'][0] | {'exitos': 600}, base['variantes'][1]]}],
                     [base | {'dataset': 'prueba'}]):
            with self.assertRaises(VerdugoError): aprendizaje.aprender({'pruebas': mala})


class Banco(unittest.TestCase):
    def test_semilla_valida_y_marcada(self):
        self.assertTrue(all(i['etiquetador'] == 'claude-semilla' for i in SEMILLA['items']))
        r = banco.medir({'items': SEMILLA['items']})
        self.assertIn('sin etiqueta humana', r['aviso'])
        self.assertLess(r['global']['acuerdo'], 1)
        self.assertIn({'id': 'semilla-promesa-implicita', 'regla': 'sin-promesas', 'etiqueta': 'alerta', 'sistema': 'cumple'}, r['diferencias'])

    def test_kappa(self):
        items = [{'id': str(i), 'canal': 'mensaje', 'texto': 'Hola, ¿tienes 5 minutos?', 'etiquetador': 'humano',
                  'etiquetas': {'sin-promesas': 'cumple' if i < 3 else 'alerta'}} for i in range(4)]
        r = banco.medir({'items': items})
        self.assertEqual({'n': 4, 'acuerdo': 0.75, 'acuerdo_cumple': 0.75, 'kappa': 0.0}, r['global'])
        self.assertIsNone(r['aviso'])
        perfecto = banco.medir({'items': items, 'resultados': {str(i): {'revisiones': [{'id': 'sin-promesas', 'estado': items[i]['etiquetas']['sin-promesas']}]} for i in range(4)}})
        self.assertEqual((1.0, 1.0), (perfecto['global']['acuerdo'], perfecto['global']['kappa']))
        self.assertEqual({'lexico': 0, 'externo': 4}, perfecto['fuentes'])

    def test_entradas_invalidas(self):
        ok = {'id': 'a', 'canal': 'mensaje', 'texto': 'Hola', 'etiquetador': 'humano', 'etiquetas': {'sin-promesas': 'cumple'}}
        for mala in ([], [ok, ok], [ok | {'etiquetas': {}}], [ok | {'etiquetas': {'x': 'bien'}}], [ok | {'etiquetador': 'yo'}]):
            with self.assertRaises(VerdugoError): banco.medir({'items': mala})


class Memoria(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(':memory:')
        self.addCleanup(self.engine.close)

    def prueba(self, ident='p1', dataset='real'):
        return {'tipo': 'prueba', 'prueba': {'id': ident, 'dataset': dataset, 'canal': 'instagram', 'metrica': 'envíos', 'variantes': [
            {'nombre': 'A', 'atributos': {'arranque': 'pregunta'}, 'texto': 'Versión A'}, {'nombre': 'B', 'atributos': {'arranque': 'dato'}}]}}

    def test_previsualiza_y_luego_escribe(self):
        r = memoria.registrar(self.engine, {'tipo': 'perfil', 'perfil': {'marca': 'Norte'}})
        self.assertEqual('planned', r['state'])
        self.assertEqual({}, memoria.ver(self.engine)['perfil'])
        memoria.registrar(self.engine, {'tipo': 'perfil', 'perfil': {'marca': 'Norte'}}, True)
        self.assertEqual({'marca': 'Norte'}, memoria.ver(self.engine)['perfil'])

    def test_ciclo_de_prueba(self):
        e = self.engine
        memoria.registrar(e, self.prueba(), True)
        memoria.registrar(e, self.prueba(), True)
        with self.assertRaises(VerdugoError): memoria.registrar(e, self.prueba() | {'prueba': self.prueba()['prueba'] | {'nota': 'otra'}}, True)
        memoria.registrar(e, {'tipo': 'resultado', 'prueba': 'p1', 'conteos': {'A': {'exitos': 30, 'total': 400}, 'B': {'exitos': 12, 'total': 400}}}, True)
        with self.assertRaises(VerdugoError):
            memoria.registrar(e, {'tipo': 'resultado', 'prueba': 'p1', 'conteos': {'A': {'exitos': 10, 'total': 400}}}, True)
        with self.assertRaises(VerdugoError):
            memoria.registrar(e, {'tipo': 'resultado', 'prueba': 'p1', 'conteos': {'C': {'exitos': 1, 'total': 2}}}, True)
        v = memoria.ver(e)
        self.assertEqual('ganadora', v['abiertas'][0]['pronostico']['decision'])
        memoria.registrar(e, {'tipo': 'cerrar', 'prueba': 'p1'}, True)
        with self.assertRaises(VerdugoError): memoria.registrar(e, {'tipo': 'cerrar', 'prueba': 'p1'}, True)
        self.assertEqual([], memoria.ver(e)['abiertas'])
        memoria.registrar(e, {'tipo': 'decision', 'decision': {'id': 'd1', 'resumen': 'Subir alcance a la A', 'fichas': ['medir-conducta-temprana'], 'prueba': 'p1'}}, True)
        eventos = e.events()
        self.assertEqual(['cerebro.prueba', 'cerebro.resultado', 'cerebro.cerrada', 'cerebro.decision'], [x['kind'] for x in eventos])
        self.assertNotIn('Versión A', json.dumps(eventos, ensure_ascii=False))

    def test_roles(self):
        lector = Engine(':memory:', role='viewer')
        self.addCleanup(lector.close)
        self.assertEqual('planned', memoria.registrar(lector, {'tipo': 'perfil', 'perfil': {}})['state'])
        with self.assertRaises(VerdugoError): memoria.registrar(lector, {'tipo': 'perfil', 'perfil': {}}, True)
        self.assertEqual({}, memoria.ver(lector)['perfil'])
        with self.assertRaises(VerdugoError): memoria.registrar(self.engine, {'tipo': 'perfil', 'perfil': {}}, 'si')

    def test_exportar_e_importar(self):
        memoria.registrar(self.engine, {'tipo': 'perfil', 'perfil': {'marca': 'Norte', 'prohibidas': ['barato']}}, True)
        memoria.registrar(self.engine, self.prueba(), True)
        memoria.registrar(self.engine, {'tipo': 'cerrar', 'prueba': 'p1'}, True)
        documento = memoria.exportar(self.engine)
        otro = Engine(':memory:')
        self.addCleanup(otro.close)
        self.assertEqual('planned', memoria.importar(otro, documento)['state'])
        self.assertEqual([], memoria.exportar(otro)['pruebas'])
        memoria.importar(otro, documento, True)
        self.assertEqual(documento, memoria.exportar(otro))
        with self.assertRaises(VerdugoError): memoria.importar(otro, documento | {'formato': 'otro'})

    def test_ads_compara_campanas_importadas(self):
        e = self.engine
        nombre = 'Divorcios CDMX'
        import hashlib
        huella = 'campaign-' + hashlib.sha256((e.tenant + '\0google\0' + nombre).encode()).hexdigest()[:24]
        for campana, clics, conv in ((huella, 400, 30.6), ('campaign-otra', 410, 12.2)):
            e.db.execute('INSERT INTO ads_daily VALUES(?,?,?,?,?,?,?,?,?,?)', (e.tenant, 'google', 'real', 'MXN', '2026-11-20', campana, 1000000, clics, 5000, conv))
        r = memoria.ads(e, {'desde': '2026-11-01', 'hasta': '2026-11-30', 'nombres': [nombre]})
        self.assertEqual('observado', r['estado'])
        self.assertEqual(nombre, r['pronostico']['mejor'])
        self.assertEqual(30, next(v for v in r['pronostico']['variantes'] if v['nombre'] == nombre)['exitos'])
        self.assertEqual('sin-datos', memoria.ads(e, {'desde': '2026-10-01', 'hasta': '2026-10-30'})['estado'])
        with self.assertRaises(VerdugoError): memoria.ads(e, {'metrica': 'ventas'})


class Superficies(unittest.TestCase):
    def cli(self, *args):
        salida, errores = io.StringIO(), io.StringIO()
        with redirect_stdout(salida), redirect_stderr(errores):
            codigo = main(list(args))
        return codigo, json.loads(salida.getvalue() or errores.getvalue())

    def test_cli_sin_estado(self):
        pieza = {'canal': 'mensaje', 'texto': 'Hola Ana, ¿tienes 5 minutos?'}
        codigo, r = self.cli('cerebro', 'juez', json.dumps({'pieza': pieza}))
        self.assertEqual(0, codigo)
        self.assertIn('prompt', r)
        codigo, r = self.cli('cerebro', 'juez', json.dumps({'pieza': pieza, 'veredicto': {}}))
        self.assertEqual('juez', r['modo'])
        codigo, r = self.cli('cerebro', 'escritor', json.dumps({'pieza': pieza, 'borrador': {'texto': 'Hola Ana, ¿tienes 5 minutos?'}}))
        self.assertTrue(r['aprobado'])
        self.assertEqual(0, self.cli('cerebro', 'banco', json.dumps({'items': SEMILLA['items']}))[0])
        self.assertEqual(0, self.cli('cerebro', 'aprender', json.dumps({'pruebas': []}))[0])
        codigo, r = self.cli('cerebro', 'escritor', json.dumps({'pieza': pieza, 'usar_perfil_guardado': True}))
        self.assertNotEqual(0, codigo)

    def test_cli_con_estado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            os.chmod(carpeta, 0o700)
            estado = str(Path(carpeta) / 'v.sqlite3')
            registro = json.dumps({'tipo': 'perfil', 'perfil': {'marca': 'Norte'}})
            self.assertEqual('planned', self.cli('--state', estado, 'cerebro', 'registrar', registro)[1]['state'])
            self.assertEqual('recorded', self.cli('--state', estado, 'cerebro', 'registrar', registro, '--execute')[1]['state'])
            codigo, r = self.cli('--state', estado, '--role', 'viewer', 'cerebro', 'registrar', registro, '--execute')
            self.assertNotEqual(0, codigo)
            self.assertEqual({'marca': 'Norte'}, self.cli('--state', estado, 'cerebro', 'cliente')[1]['perfil'])
            salida = str(Path(carpeta) / 'cliente.json')
            self.assertEqual(salida, self.cli('--state', estado, 'cerebro', 'exportar', '--out', salida)[1]['created'])
            self.assertEqual(0o600, os.stat(salida).st_mode & 0o777)
            self.assertEqual('sin-datos', self.cli('--state', estado, 'cerebro', 'ads')[1]['estado'])

    def test_mcp(self):
        engine = Engine(':memory:')
        self.addCleanup(engine.close)
        r = invoke(engine, 'verdugo_cerebro_juez', {'solicitud': {'pieza': PIEZA}})
        self.assertIn('prompt', r)
        r = invoke(engine, 'verdugo_cerebro_registrar', {'registro': {'tipo': 'perfil', 'perfil': {'marca': 'Despacho Norte', 'prohibidas': ['barato']}}})
        self.assertEqual('planned', r['state'])
        self.assertEqual({}, invoke(engine, 'verdugo_cerebro_cliente', {})['perfil'])
        invoke(engine, 'verdugo_cerebro_registrar', {'registro': {'tipo': 'perfil', 'perfil': {'marca': 'Despacho Norte', 'prohibidas': ['barato']}}, 'execute': True})
        e = invoke(engine, 'verdugo_cerebro_escritor', {'solicitud': {'pieza': PIEZA, 'usar_perfil_guardado': True}})
        self.assertIn('Palabras prohibidas: barato', e['prompt'])
        v = invoke(engine, 'verdugo_cerebro_escritor', {'solicitud': {'pieza': PIEZA, 'usar_perfil_guardado': True, 'borrador': {'texto': PIEZA['texto'] + ' Es barato.'}}})
        self.assertIn('prohibida', [f['id'] for f in v['fallas']])
        self.assertEqual('sin-datos', invoke(engine, 'verdugo_cerebro_ads', {})['estado'])
        with self.assertRaises(VerdugoError): invoke(engine, 'verdugo_cerebro_juez', {'solicitud': {'pieza': PIEZA, 'otra': 1}})


if __name__ == '__main__':
    unittest.main()
