"""Offline regressions for the mobile workshop and its component ledger."""
import copy
import csv
import unittest

from chain.geometry import read
from forge.registry import OPS, GRAPH, check
from forge.report import augment
from forge.run import lineage
from forge.setup import LOCK, ROOT
from inventory import inventory


class WorkshopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=read(ROOT,'evidence/finish.json')
        cls.ledger=inventory(finish=False)

    def test_inventory_preserves_history(self):
        report=augment(self.ledger)
        self.assertEqual((report['chain'], report['components'], report['with_components']), (137,24,161))
        self.assertEqual(len(report['rows']),161)
        self.assertNotIn('repetido',report['counts'])
        self.assertNotIn('excluido',report['counts'])
        self.assertEqual(len(set(self.proof['ids'])),161)
        self.assertEqual(self.ledger['unverified'],24)
        actual={r['entry'] for r in report['rows'] if r['state']=='componente probado'}
        self.assertEqual(actual,set(OPS))
        self.assertFalse(actual.intersection(self.proof['original']))

    def test_pinned_inputs(self):
        with (ROOT/'reference-lock.csv').open() as f:
            refs = {int(row['id']):row for row in csv.DictReader(f)}
        for key,(stage,*_) in OPS.items():
            self.assertEqual(LOCK[f'{key}.license']['sha256'],refs[key]['license_sha256'])
            self.assertIn(stage,GRAPH)
        for item in LOCK.values():
            self.assertRegex(item['sha256'],'^[a-f0-9]{64}$')
            self.assertTrue(item['url'].startswith('https://'))
            self.assertNotRegex(item['url'],r'\.(bin|pt|safetensors|ckpt)$')

    def test_wrong_study_or_changed_code(self):
        for field,value in [('previous_viewer','f'*64),('sources',{}),('components',[]),('ids',[])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                augment(self.ledger,self.proof | {field:value})

    def test_incomplete_or_out_of_order(self):
        initial={'plus':'a','estate':'b'}
        data={n:n for _,output in GRAPH.values() for n in output}
        stages=lineage(list(GRAPH),initial,data)
        with self.assertRaises(ValueError):
            lineage(list(GRAPH)[::-1],initial,data)
        with self.assertRaises(ValueError):
            lineage(list(GRAPH)[:-1],initial,data)
        with self.assertRaises(ValueError):
            lineage(list(GRAPH),initial,data|{'extra':'d'})
        modified=lineage(list(GRAPH),initial,data|{'silueta.png':'c'})
        self.assertNotEqual(stages['test'],modified['test'])
        self.assertEqual(stages['layout'],modified['layout'])

    def test_reject_failed_controls(self):
        check(self.proof)
        for group,name,value in [('control','network',['image']),('control','placed',0),('control','glb_m',670),
             ('control','dxf_mm',.67),('control','portable',False),('control','downloads',[]),
             ('mesh','error_m',.005),('video','frames',0),('video','min_psnr',26)]:
            modified=copy.deepcopy(self.proof)
            modified[group][name]=value
            with self.subTest(name=name),self.assertRaises(ValueError):
                check(modified)
        for key,value in [('new_weights',['fake']),('published',True),('field_validated',True),('voxels',0)]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                check(self.proof|{key:value})
