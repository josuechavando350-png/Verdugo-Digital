"""Keep historical counts and distinguish component-level evidence in the final inventory."""
from collections import Counter
from chain.setup import ROOT
from chain.geometry import read
from .registry import OPS, check
from .run import sources


def augment(ledger, proof=None):
    proof = proof if proof is not None else read(ROOT,'evidence/finish.json')
    check(proof)
    base = read(ROOT,'evidence/plus.json')
    if (proof['previous_viewer']!=base['viewer'] or proof['original']!=base['ids']
            or proof['sources']!=sources() or ledger['chain']!=len(proof['original'])):
        raise ValueError('Evidencias incompatibles')
    rows = []
    for original in ledger['rows']:
        item=original.copy()
        key=item['canonical']
        if key in OPS:
            stage,file,token,scope = OPS[key]
            src='forge/'+file
            if token not in (ROOT/src).read_text():
                raise ValueError(f'Operación ausente {key}')
            item.update(coverage='componente',stage=stage,code=src,evidence='evidence/finish.json',
                        use=scope,state='componente probado' if item['entry']==key else 'repetido')
        rows.append(item)
    counts=Counter(item['state'] for item in rows)
    if counts['componente probado']!=len(OPS) or counts['prueba local']!=len(proof['original']):
        raise ValueError('Cobertura inconsistente')
    return dict(ledger,rows=rows,counts=dict(counts),components=len(OPS),with_components=len(proof['ids']),
                unverified=ledger['unverified']-len(OPS))
