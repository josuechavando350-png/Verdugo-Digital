import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from verdugo import __version__, cerebro
from verdugo.cerebro import aprendizaje, banco, escritor, juez, panel

WEB = Path(panel.__file__).with_name('web')
CASOS = {
    'revisar': [
        {'canal': 'video-corto', 'marca': 'Despacho Norte', 'texto': '¿Te llegó un citatorio y no sabes qué hacer? En Despacho Norte te explico 3 pasos para no perder tu caso. Ayer un cliente llegó con miedo y hoy está tranquilo. Mándaselo a quien lo necesite y escríbenos por WhatsApp.'},
        {'canal': 'video-corto', 'texto': 'Hola, somos una empresa líder con calidad y resultados garantizados al 100%.\nNos da tristeza y cansancio…'},
        {'canal': 'anuncio-video', 'marca': 'Ñandú', 'texto': 'Nunca pagues $500 de más. ' + 'Esta frase alarga el guion para medir la duración estimada del anuncio completo. ' * 6 + 'Agenda hoy en Ñandú.'},
        {'canal': 'publicacion', 'marca': 'Norte', 'texto': ' '.join(['palabra'] * 40) + ' Norte. Guarda este post, compártelo, comenta, sigue la cuenta y visita el link.'},
        {'canal': 'landing', 'texto': 'Recupera tu depósito en menos de 30 días. Cotiza por WhatsApp.'},
        {'canal': 'mensaje', 'texto': 'Hola Ana, vi que tu ficha de Google tiene 3 reseñas. ¿Te muestro cómo subirlas? ' + 'Y sigo escribiendo de más. ' * 30},
        {'canal': 'busqueda', 'marca': 'Norte', 'titulos': 'Abogados Norte en CDMX\nPrimera consulta en 24 h\nAgenda hoy por WhatsApp\nUn título que se pasa del límite permitido 😀', 'descripciones': ['Te decimos el costo antes de empezar.', 'Atención en Polanco y en línea.']},
        {'canal': 'busqueda', 'titulos': ['24 horas', '24 horas', '24 años', '24 casos', 'El mejor despacho líder'], 'descripciones': 'Calidad y excelencia garantizada'},
    ],
    'comparar': [
        {'variantes': [{'nombre': 'A', 'exitos': 12, 'total': 400}, {'nombre': 'B', 'exitos': 27, 'total': 410}]},
        {'variantes': [{'nombre': 'A', 'exitos': 0, 'total': 0}, {'nombre': 'B', 'exitos': 0, 'total': 0}]},
        {'variantes': [{'nombre': 'uno', 'exitos': 3, 'total': 40}, {'nombre': 'dos', 'exitos': 15, 'total': 40}, {'nombre': 'tres', 'exitos': 40000, 'total': 100000}], 'minimo': 40, 'umbral': 0.9},
        {'variantes': [{'nombre': str(i), 'exitos': 10 * (i + 1), 'total': 500} for i in range(6)]},
    ],
    'muestra': [
        {'tasa_base': 0.03, 'mejora_relativa': 0.5},
        {'tasa_base': 0.0025, 'mejora_relativa': 0.2, 'potencia': 0.9, 'confianza': 0.99},
        {'tasa_base': 0.123, 'mejora_relativa': 2},
    ],
    'planear': [
        {'objetivo': 'clientes-ya', 'canales': ['whatsapp', 'tiktok', 'instagram', 'google-maps'], 'pauta_mensual': 3000, 'tasa_base': 0.02, 'giro': 'despacho'},
        {'objetivo': 'ambos', 'canales': ['google-busqueda', 'whatsapp']},
        {'objetivo': 'marca', 'canales': ['youtube', 'facebook', 'sitio'], 'piezas_por_semana': 7, 'semanas': 9, 'pauta_mensual': 12345},
    ],
    'buscar': [['envíos instagram', None, 5], ['responder prospectos primera hora', None, 10], ['', 'neuro', 50], ['arranque', 'creatividad', 3]],
}
PIEZA_J = {'canal': 'video-corto', 'marca': 'Despacho Norte', 'texto': 'Si te citaron a declarar, lo peor que puedes hacer es ir solo. Hace un mes una señora llegó con el citatorio en la mano y temblando. En Despacho Norte la primera revisión es sin costo. Escríbenos por WhatsApp 😀.'}
BUSQ = {'canal': 'busqueda', 'marca': 'Norte', 'titulos': 'Abogados Norte\nConsulta hoy', 'descripciones': ['Te decimos el costo antes.', 'Atención en línea.']}
VEREDICTO = {'reglas': [
    {'id': 'arranque-directo', 'estado': 'cumple', 'citas': ['LO PEOR que puedes hacer es ir solo', 'inventada por completo'], 'razon': 'Tensión 😀 ' + 'x' * 320},
    {'id': 'emocion-activa', 'estado': 'cumple', 'citas': ['temblando'], 'razon': 'Miedo'},
    {'id': 'utilidad-practica', 'estado': 'parcial', 'citas': ['no existe en la pieza']},
    {'id': 'concreto', 'estado': 'falta'}, {'id': 'concreto', 'estado': 'cumple'}, {'id': 'marca-presente', 'estado': 'falta'}, 'basura'],
    'promesas': [{'cita': 'la primera revisión es sin costo'}, {'cita': 'te sacamos libre'}, 7],
    'atributos': {'arranque': 'polemica', 'angulo': 'magia'}}
PERFIL = {'marca': 'Despacho Norte', 'datos': ['15 años de experiencia'], 'prohibidas': ['barato', 'sin costo alguno'], 'voz': '  cercana  ', 'ofertas': []}
PRUEBAS = [{'id': 'p%d' % i, 'cliente': 'a' if i < 3 else 'b', 'dataset': 'demo' if i == 5 else 'real', 'variantes': [
    {'nombre': 'A', 'atributos': {'arranque': 'pregunta', 'angulo': 'ahorro' if i % 2 else 'riesgo', 'formato': 'carrusel'}, 'exitos': 20 + 3 * i, 'total': 400 + i},
    {'nombre': 'B', 'atributos': {'arranque': 'dato', 'angulo': 'ahorro'}, 'exitos': 15 + i, 'total': 390},
    {'nombre': 'C', 'atributos': {}, 'exitos': 0, 'total': 0}]} for i in range(6)]
SEMILLA = json.loads((Path(panel.__file__).with_name('datos') / 'banco-semilla.json').read_text(encoding='utf-8'))['items']
EXTRA = [
    ['rubrica', PIEZA_J], ['rubrica', BUSQ], ['rubrica', {'canal': 'mensaje', 'texto': 'Hola Ana, ¿tienes 5 minutos?'}],
    ['verificar', PIEZA_J, VEREDICTO], ['verificar', PIEZA_J, {}], ['verificar', BUSQ, {'reglas': [{'id': 'rsa-variedad', 'estado': 'cumple', 'citas': ['Consulta hoy']}]}],
    ['encargo', PIEZA_J, PERFIL, ['Trae cifras inventadas: 300']], ['encargo', BUSQ, None, None],
    ['validarBorrador', PIEZA_J, {'texto': 'Con 15 años y 300 casos, en Despacho Norte te garantizamos salir. Es barato. [nombre] [nombre] Escríbenos.'}, PERFIL],
    ['validarBorrador', PIEZA_J, {'texto': '¿Te citaron? No vayas solo. Una señora llegó temblando. Con 15 años de experiencia en Despacho Norte revisamos tu caso. Mándaselo a quien lo necesite y escríbenos por WhatsApp.'}, PERFIL],
    ['validarBorrador', PIEZA_J, {'texto': '...'}, None], ['validarBorrador', PIEZA_J, [], None],
    ['validarBorrador', BUSQ, {'titulos': ['Abogados Norte'] + ['Asesoría %s' % c for c in 'abcdefg'], 'descripciones': ['Consulta en CDMX.', 'Atención en línea.']}, None],
    ['aprender', {'pruebas': PRUEBAS}], ['aprender', {'pruebas': PRUEBAS, 'cliente': 'b'}], ['aprender', {'pruebas': PRUEBAS, 'cliente': 'a', 'incluir_demo': True}],
    ['medir', {'items': SEMILLA}],
    ['medir', {'items': SEMILLA[:3], 'resultados': {SEMILLA[0]['id']: {'revisiones': [{'id': 'arranque-directo', 'estado': 'falta'}]}}}],
]
PYTHON = {'rubrica': lambda a: juez.rubrica(a[0]), 'verificar': lambda a: juez.verificar(a[0], a[1]),
          'encargo': lambda a: escritor.encargo(a[0], a[1], a[2]), 'validarBorrador': lambda a: escritor.validar(a[0], a[1], a[2]),
          'aprender': lambda a: aprendizaje.aprender(a[0]), 'medir': lambda a: banco.medir(a[0])}
GUION = '''
const C = require(process.argv[2]), fs = require('fs');
const entrada = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
C.usar(entrada.datos);
const salida = {};
Object.keys(entrada.casos).forEach(function (nombre) {
  salida[nombre] = entrada.casos[nombre].map(function (caso) { return nombre === 'buscar' ? C.buscar(caso[0], caso[1], caso[2]) : C[nombre](caso); });
});
salida.extra = entrada.extra.map(function (caso) { return C[caso[0]].apply(null, caso.slice(1)); });
process.stdout.write(JSON.stringify(salida));
'''


def iguales(a, b):
    """Igualdad estructural con tolerancia numérica mínima entre Python y JS."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b and type(a) is type(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(iguales(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(iguales(a[k], b[k]) for k in a)
    return False


class Panel(unittest.TestCase):
    def test_se_arma_en_un_solo_archivo_sin_dependencias_ejecutables(self):
        pagina = cerebro.construir()
        self.assertTrue(pagina.startswith('<!DOCTYPE html>'))
        self.assertNotIn('__CEREBRO', pagina)
        self.assertEqual(3, pagina.count('<script'))
        self.assertNotIn('<script src', pagina)
        self.assertNotIn('fetch(', pagina)
        self.assertNotIn('XMLHttpRequest', pagina)
        incrustado = pagina.split('<script type="application/json" id="datos">')[1].split('</script>')[0]
        self.assertEqual(panel.datos(), json.loads(incrustado))
        self.assertEqual(__version__, json.loads(incrustado)['version'])

    def test_no_usa_numeracion_decorativa_ni_promesas(self):
        pagina = cerebro.construir()
        for mala in ('>01<', '>02<', '>03<', 'viral garantizad', 'ventas garantizadas'):
            self.assertNotIn(mala, pagina.replace('"viral garantizado"', ''))

    def test_cli_escribe_el_panel(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / 'cerebro.html'
            r = cerebro.cli('panel', salida=str(ruta))
            self.assertEqual(ruta.stat().st_size, r['bytes'])
            self.assertEqual(cerebro.construir(), ruta.read_text(encoding='utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node.js no está instalado; la paridad con el panel no se comprobó')
    def test_el_motor_del_panel_da_lo_mismo_que_python(self):
        funciones = {'revisar': cerebro.revisar, 'comparar': cerebro.comparar, 'muestra': cerebro.muestra, 'planear': cerebro.planear}
        esperado = {n: [f(json.loads(json.dumps(c))) for c in CASOS[n]] for n, f in funciones.items()}
        esperado['buscar'] = [cerebro.buscar(c[0] or None, c[1], c[2]) for c in CASOS['buscar']]
        with tempfile.TemporaryDirectory() as carpeta:
            entrada, guion = Path(carpeta) / 'entrada.json', Path(carpeta) / 'guion.js'
            entrada.write_text(json.dumps({'datos': panel.datos(), 'casos': CASOS, 'extra': EXTRA}), encoding='utf-8')
            guion.write_text(GUION, encoding='utf-8')
            crudo = subprocess.run(['node', str(guion), str(WEB / 'cerebro.js'), str(entrada)], capture_output=True, text=True, timeout=120, check=True).stdout
        obtenido = json.loads(crudo)
        for i, caso in enumerate(EXTRA):
            self.assertTrue(iguales(PYTHON[caso[0]](json.loads(json.dumps(caso[1:]))), obtenido['extra'][i]), '%s caso %d difiere entre Python y el panel' % (caso[0], i))
        for nombre, casos in esperado.items():
            for i, caso in enumerate(casos):
                self.assertTrue(iguales(caso, obtenido[nombre][i]), '%s caso %d difiere entre Python y el panel' % (nombre, i))


if __name__ == '__main__':
    unittest.main()
