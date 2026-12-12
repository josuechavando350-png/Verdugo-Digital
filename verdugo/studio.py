"""Pure, bounded scene authoring. No filesystem access, subprocesses or state."""
import re
from .common import VerdugoError, text

_PATTERN = re.compile(
    r'(?:casa|edificio|maqueta) (?:en )?(l|u|barra|rectangular|escalón|escalon) de '
    r'([0-9]{1,2}(?:[.,][0-9]{1,3})?) *(?:x|×|por) *([0-9]{1,2}(?:[.,][0-9]{1,3})?)'
    r' *(?:m|metros)? (?:de |con )?([1-6]) (?:niveles|nivel|pisos?)\.?'
)
_PLANTS = {
    'l': ((0,0),(.52,0),(.52,.45),(1,.45),(1,1),(0,1)),
    'u': ((0,0),(.29,0),(.29,.4),(.71,.4),(.71,0),(1,0),(1,1),(0,1)),
    'barra': ((0,0),(1,0),(1,1),(0,1)),
    'escalón': ((0,0),(.4,0),(.4,.18),(.72,.18),(.72,.36),(1,.36),(1,1),(0,1)),
}


def brief(request):
    """Return only allowlisted numeric design inputs, never the prompt."""
    command = ' '.join(text(request, 140).lower().split())
    match = _PATTERN.fullmatch(command)
    if not match:
        raise VerdugoError('Usa un pedido como «Edificio en U de 23 x 12 m con 4 niveles».')
    kind, width, depth, count = match.groups()
    width, depth = float(width.replace(',', '.')), float(depth.replace(',', '.'))
    if not 16 <= width <= 30 or not 8 <= depth <= 16:
        raise VerdugoError('El taller admite un frente de 16 a 30 m y un fondo de 8 a 16 m.')
    kind = {'rectangular':'barra', 'escalon':'escalón'}.get(kind,kind)
    building = dict(width=width, depth=depth, levels=int(count), storey=3.25, terrace=2.2,
                    outline=[list(pair) for pair in _PLANTS[kind]])
    return dict(state='preview', executed=False, units='m', building=building,
                defaults=['storey','terrace'], scope='Estudio conceptual de volumen')
