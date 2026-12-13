"""Keep historical counts and distinguish component-level evidence in the final inventory."""
from collections import Counter
from chain.setup import ROOT
from chain.geometry import read
from .registry import OPS, check
from .run import sources


def augment(ledger, proof=None, *, root=ROOT):
    proof = proof if proof is not None else read(root,'evidence/finish.json')
    check(proof)
    base = read(root,'evidence/plus.json')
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
            if token not in (root/src).read_text():
                raise ValueError(f'Operación ausente {key}')
            item.update(coverage='componente',stage=stage,code=src,evidence='evidence/finish.json',
                        use=scope,state='componente probado')
        rows.append(item)
    counts=Counter(item['state'] for item in rows)
    if (sorted(r['entry'] for r in rows)!=proof['ids'] or len({r['repository'].lower() for r in rows})!=len(rows)):
        raise ValueError('Identidad de catálogo distinta de la ejecución')
    if counts['componente probado']!=len(OPS) or counts['prueba local']!=len(proof['original']):
        raise ValueError('Cobertura inconsistente')
    return dict(ledger,rows=rows,counts=dict(counts),components=len(OPS),with_components=len(proof['ids']),
                unverified=ledger['unverified']-len(OPS))
