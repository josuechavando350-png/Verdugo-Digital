"""Catálogo de las 100 piezas de ingeniería inversa (falla cerrado).

`sources/ingenieria-inversa.json` registra 20 + 80 repositorios con licencia
permisiva, nota 9 o 10, capa del radar y commit fijado. Registrar no es
integrar: este módulo solo usa de forma opcional las piezas marcadas
`opcional_en_modulo`; las demás devuelven error si se piden.
"""
from collections import Counter
import json
from pathlib import Path
import re

from ..catalog import catalog
from ..common import VerdugoError, identifier

PATH = Path(__file__).resolve().parents[2] / 'sources' / 'ingenieria-inversa.json'
# Igual que la política v0.14 más 0BSD (BSD Zero Clause, aún más permisiva que BSD-2).
LICENCIAS = frozenset({'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', '0BSD', 'ISC',
                       'CC0-1.0', 'Unlicense', 'PostgreSQL'})
CAPAS = ('Descubrir el nicho', 'Radiografía técnica', 'Captura y evidencia', 'Navegación robusta',
         'Extracción de la oferta', 'Diseño y experiencia', 'SEO profundo', 'Demanda y anuncios',
         'Creativos y video', 'Lenguaje y mensajes', 'Cerebro con IA local',
         'Datos y orquestación', 'Entrega e interfaz')
ESTADOS = ('en_catalogo_verdugo', 'opcional_en_modulo', 'referencia_sin_adaptador')
LISTAS = {'primeros_20': 20, 'ampliacion_80': 80}
# Mismo proyecto registrado en Verdugo con el nombre anterior del dueño.
ALIAS = {'commoncrawl/cdx_toolkit': 'cocrawler/cdx_toolkit',
         'huggingface/sentence-transformers': 'ukplab/sentence-transformers'}
SHA = re.compile(r'^[0-9a-f]{40}$')
CAMPOS = {'number', 'id', 'repository', 'source', 'lista', 'capa', 'nota', 'licencia',
          'license_review', 'artifact_pin', 'en_verdugo', 'estado', 'aporta'}
_CACHE = {}


def load(path=None):
    """Lee y valida el catálogo completo; cualquier desviación es un error."""
    path = Path(path) if path is not None else PATH
    key = str(path)
    if key in _CACHE:
        return _CACHE[key]
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 262144:
            raise VerdugoError('El catálogo de ingeniería inversa no es un archivo regular acotado')
        document = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ValueError) as exc:
        raise VerdugoError('El catálogo de ingeniería inversa es ilegible o no es JSON') from exc
    records = document.get('records') if isinstance(document, dict) else None
    if not isinstance(records, list) or len(records) != 100:
        raise VerdugoError('El catálogo de ingeniería inversa debe tener exactamente 100 piezas')
    verdugo = {item['id']: item for item in catalog()}
    seen_ids, seen_repos, listas = set(), set(), Counter()
    for number, row in enumerate(records, 1):
        if not isinstance(row, dict) or not CAMPOS <= row.keys() or \
                not row.keys() <= CAMPOS | {'uso_en_modulo'}:
            raise VerdugoError('Pieza %d con campos inválidos' % number)
        rid, repo = row['id'], row['repository']
        identifier(rid)
        if row['number'] != number or rid in seen_ids or not isinstance(repo, str) or \
                repo.lower() in seen_repos or row['source'] != 'https://github.com/' + repo:
            raise VerdugoError('Pieza %d duplicada o fuera de orden' % number)
        seen_ids.add(rid); seen_repos.add(repo.lower())
        if row['lista'] not in LISTAS or row['capa'] not in CAPAS:
            raise VerdugoError('Pieza %s con lista o capa desconocida' % rid)
        listas[row['lista']] += 1
        if row['nota'] not in (9, 10) or (row['lista'] == 'primeros_20' and row['nota'] != 10):
            raise VerdugoError('Pieza %s: solo entran notas 9 y 10' % rid)
        if row['licencia'] not in LICENCIAS:
            raise VerdugoError('Pieza %s: licencia %s no permitida' % (rid, row['licencia']))
        if row['license_review'] != 'pending':
            raise VerdugoError('Pieza %s: la revisión legal solo la marca el operador' % rid)
        if not isinstance(row['artifact_pin'], str) or not SHA.fullmatch(row['artifact_pin']):
            raise VerdugoError('Pieza %s sin commit fijado' % rid)
        if not isinstance(row['aporta'], str) or not row['aporta'].strip():
            raise VerdugoError('Pieza %s sin descripción' % rid)
        linked = row['en_verdugo']
        if linked is not None:
            entry = verdugo.get(linked)
            expected = ALIAS.get(repo.lower(), repo.lower())
            if entry is None or entry['repository'].lower() != expected:
                raise VerdugoError('Pieza %s enlazada a una entrada inexistente de Verdugo' % rid)
            if row['estado'] != 'en_catalogo_verdugo':
                raise VerdugoError('Pieza %s: estado incoherente con su entrada en Verdugo' % rid)
        elif row['estado'] not in ESTADOS[1:]:
            raise VerdugoError('Pieza %s: estado incoherente' % rid)
        if row['estado'] == 'opcional_en_modulo' and 'uso_en_modulo' not in row or \
                row['estado'] == 'referencia_sin_adaptador' and 'uso_en_modulo' in row:
            raise VerdugoError('Pieza %s: el uso en el módulo debe declararse' % rid)
    if dict(listas) != LISTAS:
        raise VerdugoError('El catálogo debe tener 20 piezas iniciales y 80 de ampliación')
    _CACHE[key] = records
    return records


def summary(pieza=None):
    records = load()
    if pieza is not None:
        for row in records:
            if row['id'] == pieza:
                return dict(row)
        raise VerdugoError('Pieza desconocida en ingeniería inversa: %s' % pieza)
    return {
        'nombre': 'Ingeniería inversa', 'total': len(records),
        'por_lista': dict(Counter(r['lista'] for r in records)),
        'por_capa': {capa: sum(r['capa'] == capa for r in records) for capa in CAPAS},
        'por_estado': dict(Counter(r['estado'] for r in records)),
        'por_licencia': dict(Counter(r['licencia'] for r in records)),
        'notas': dict(Counter(str(r['nota']) for r in records)),
        'opcionales_en_modulo': [r['id'] for r in records if r['estado'] == 'opcional_en_modulo'],
        'usadas_por_el_modulo': {r['id']: r['uso_en_modulo'] for r in records if 'uso_en_modulo' in r},
        'nota': 'Registrar una pieza no es integrarla. El módulo funciona con la biblioteca '
                'estándar de Python; ddgs, WeasyPrint, Playwright y Lighthouse son opcionales. '
                'La revisión legal de cada licencia sigue pendiente.',
    }


def requerir(pieza):
    """Una pieza solo se puede usar si el módulo tiene código para ella."""
    row = summary(pieza)
    if row['estado'] == 'referencia_sin_adaptador':
        raise VerdugoError('La pieza %s está registrada pero no tiene adaptador en ingeniería inversa'
                           % pieza)
    return row
