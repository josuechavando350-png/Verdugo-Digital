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
    assert not q['errors'] and not q['network'] and len(q['files'])==(9 if case('walk')['field'] else 7) and q['difference']<330
    assert case('notebook-request')['isPrivate']

def test_plot_and_camera(case):
    plot,camera,review,walk=map(case,['plot','camera','inspection','walk'])
    assert plot['rings']>=2*len(walk['stops'])+1 and plot['units']=='m'
    assert walk['plot']==plot['plot']
    assert {int(n) for n in plot['modules']}=={r['n'] for r in case('units')}
    assert camera['tracks']==2 and not camera['errors']
    assert [s['pose'] for s in walk['stops']]==camera['stops']
    assert all(u['keys'] for u in review['materials'])
    assert case('mobile')['stops']==len(walk['stops'])

def test_miniature(case):
    shell=case('shell')
    assert shell['volume_mm3']>0 and shell['scale']==200
    assert not shell['boundaries'] and not shell['nonmanifold']
    assert shell['triangles']==case('inspection')['triangles']>0
    assert case('miniature')['openvdb'] and min(shell['mm'])>0

def test_field_or_plan(case):
    field=case('walk')['field']
    if not field:
        assert not case('mobile')['samples'] and not case('miniature')['gis']
        return
    survey=case('survey/quality')
    fit=case('fit/metrics')
    ref=case('reference')
    assert fit['accepted'] and fit['fit_psnr_db']>fit['initial_psnr_db']
    assert case('plot')['dwg']==ref['dwg']
    assert survey['registered']>=30 and max(survey['check_m'])<=.15 and survey['max_gap_m']<=2.5
    assert survey['synthetic']==case('miniature')['gis']['synthetic']==field['synthetic']==ref['synthetic']
    assert not ref['validated'] and not survey['uploaded'] and case('miniature')['gis']['error_m']<=.001
    assert field['samples']==survey['mesh']['vertices']==case('mobile')['samples']==sum(case('inspection')['splats']['bins'])
    assert all(0<=s['patch']['degrees']<90 and s['patch']['surface_m2']>=s['patch']['plan_m2']
               for s in case('walk')['stops'])

def test_local_transfer(case):
    from .setup import digest
    folder=Path(os.environ['N3D_CONTRACT_DIR'])
    assert case('shell')['sha256']==digest(folder/'maqueta-1-200.stl')
    assert case('plot')['dwg']==digest(folder/'huellas.dwg')
    timing=case('performance')
    assert timing['sha256']==digest(folder/'studio.html') and timing['browserPipe'] and not timing['blocked']
    assert 0<timing['performance']<=100 and timing['lcpMs']>0
    assert case('mobile')['shared'] and case('mobile')['sourceSaved'] and case('mobile')['portableReload']
    assert (folder/'sand.png').read_bytes()[:8]==bytes.fromhex('89504e470d0a1a0a')
