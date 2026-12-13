"""Invoked inside n3d chain against freshly produced results, never canned fixtures."""
from pathlib import Path
import os
import pytest
from .geometry import read

@pytest.fixture(scope='module')
def case():
    folder=Path(os.environ['N3D_CONTRACT_DIR'])
    return lambda key: read(folder,key+'.json')

def test_units(case):
    rows=case('units')
    assert rows==case('catalog')
    assert len({r['n'] for r in rows})==case('exchange')['cards']==len(rows)
    assert len(case('zones'))==sum(len(r['zones']) for r in rows)==case('bim')['rooms']
    assert all(r['n'] not in r['similar'] and len(r['zones'])==len(r['view']) for r in rows)
    assert all(0<=x<=100 for r in rows for x in r['view'])

def test_interchange(case):
    x=case('exchange')
    assert x['tiles']['errors']==x['glbErrors']==0
    assert x['triangles']==case('geometry')['triangles']>0
    assert x['relief']['triangles']>0 and x['relief']['after']>0
    assert case('geometry')['ground']['free_m2']==pytest.approx(case('surface')['mesh']['area_m2'],abs=.002)
    assert case('surface')['labels']['tiles']>0
    assert len(case('light')['palette'])==len(case('geometry')['materials'])
    assert all(s['discrepancy']<=.01 for s in case('light')['visibility'])

def test_masks(case):
    masks=case('masks/masks')
    assert 0<masks['features']['cache']<masks['features']['original']
    assert masks['conditioning']['selected']>0 and not masks['conditioning']['generated']
    assert 0<=masks['mean_iou']<=1
    assert [d['iou'] for d in masks['units']]==[u['iou'] for u in case('units')]
    assert all(d['largest_component']>0 for d in masks['units'])

def test_layout(case):
    x=case('layout')
    assert case('exchange')['objects']['hits']==x['objects']>0
    assert x['settling_error_m']<.004
    assert x['test_strip_relative_error']<1e-5
    assert case('alternative')['state']=='preview' and not case('alternative')['executed']

def test_offline(case):
    q=case('mobile')
    assert all(q[k] for k in ['offline','three','priceReload','statusReload','interactiveMap','mask','soundControl'])
    assert not q['errors'] and not q['network'] and len(q['files'])==6 and q['difference']<330
    assert case('notebook-request')['isPrivate']
