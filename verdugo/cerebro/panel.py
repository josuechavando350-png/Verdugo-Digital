"""Arma el panel del cerebro en un solo archivo HTML, sin servidor.
El HTML incrusta los mismos datos JSON y un motor JS gemelo del de Python."""
import json
from pathlib import Path
from .. import __version__
from .conocimiento import cargar

WEB = Path(__file__).with_name('web')


def datos():
    return {'version': __version__, 'conocimiento': cargar('conocimiento'),
            'reglas': cargar('reglas'), 'plan': cargar('plan'), 'juez': cargar('juez')}


def construir():
    incrustado = json.dumps(datos(), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    pagina = (WEB / 'panel.html').read_text(encoding='utf-8')
    partes = {'/*__CEREBRO_MOTOR__*/': (WEB / 'cerebro.js').read_text(encoding='utf-8'),
              '/*__CEREBRO_INTERFAZ__*/': (WEB / 'interfaz.js').read_text(encoding='utf-8'),
              '__CEREBRO_DATOS__': incrustado}
    for marca, contenido in partes.items():
        if pagina.count(marca) != 1 or '</script' in contenido.lower():
            raise ValueError('Plantilla del panel inválida: ' + marca)
        pagina = pagina.replace(marca, contenido)
    return pagina
