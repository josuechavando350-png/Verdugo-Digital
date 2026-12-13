"""Extend a verified base report without retroactively changing its ID list."""
from collections import Counter
from chain.setup import ROOT, digest
from .registry import OPS, check


def augment(ledger, base, proof, root=ROOT):
    check(proof)
    if (base['transfer'] != proof['base_viewer'] or base['units'] != proof['units']
            or set(base['ids']) | set(proof['added']) != set(proof['ids'])
            or set(base['ids']) & set(proof['added']) or base['mode'] != proof['mode']
            or proof['lock'] != digest(root / 'plus/lock.json')):
        raise ValueError('Evidencias de estudios diferentes')
    rows = []
    for item in ledger['rows']:
        n = item['canonical']
        if n in proof['added']:
            stage, file, token, scope = OPS[n]
            file = 'plus/' + file
            if token not in (root/file).read_text():
                raise ValueError(f'Falta la operación de {n}')
            item = {**item, 'coverage':'cadena','stage':stage, 'use':scope, 'code':file,
                    'evidence':'evidence/plus.json',
                    'state':'prueba local' if n == item['entry'] else 'repetido'}
        rows.append(item)
    counts = Counter(r['state'] for r in rows)
    if counts['prueba local'] != ledger['chain']+ledger['separate']+len(proof['added']):
        raise ValueError('Recuento inconsistente')
    return {**ledger, 'rows':rows, 'counts':dict(counts), 'chain':ledger['chain']+len(proof['added']),
            'unverified':ledger['unverified']-len(proof['added'])}


def report(project):
    from chain.receipt import receipt
    from chain.status import render
    from inventory import inventory
    from .run import verify_project
    proof = verify_project(project)
    base = receipt(project)
    ledger = augment(inventory(extended=False), base, proof)
    view = dict(base, ids=proof['ids'], extension=proof, artifacts=base['artifacts'] | proof['artifacts'],
                outputs=base['outputs']+proof['outputs'], verified_downloads=proof['downloads'])
    return render(ledger, view)
