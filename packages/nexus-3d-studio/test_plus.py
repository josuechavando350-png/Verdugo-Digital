"""Offline contract checks. No model downloads, project files or paid services."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from shapely.geometry import box

from chain.registry import IN_RUN, PLANNED
from inventory import inventory
from plus.engineering import clearance, compare_names
from plus.registry import OPS, FIELD, extra, check
from plus.report import augment
from plus.run import graph
from plus.setup import LOCK, TOOLS


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = json.loads(Path('evidence/chain.json').read_text())
        cls.proof = json.loads(Path('evidence/plus.json').read_text())

    def test_coverage_and_lineage(self):
        check(self.proof)
        self.assertTrue(set(OPS) <= set(PLANNED))
        self.assertFalse(set(OPS) & set(IN_RUN))
        self.assertEqual((len(OPS),len(IN_RUN)),(10,127))
        self.assertEqual(extra('plan'), set(OPS)-FIELD)
        self.assertEqual(set(graph(True)),set(self.proof['artifacts']))
        self.assertNotIn('las',graph(False))
        self.assertEqual(self.proof['base_viewer'],self.base['transfer'])
        self.assertEqual(self.proof['lock'],hashlib.sha256(Path('plus/lock.json').read_bytes()).hexdigest())
        expected = {str(i)+'.license' for i in OPS}
        self.assertEqual(expected, {f for f in LOCK['files'] if f.endswith('.license')})
        ledger = inventory(finish=False)
        self.assertEqual((ledger['entries'],ledger['chain'],ledger['unverified']),(161,137,24))
        self.assertEqual((ledger['counts']['reserva'],ledger['counts']['revisión de pesos']),(7,17))
        self.assertEqual(inventory(extended=False)['chain'],127)
        self.assertEqual(self.proof['ids'],[r['entry'] for r in ledger['rows'] if r['state']=='prueba local'])
        with self.assertRaises(ValueError):
            augment(inventory(extended=False), self.base, self.proof | dict(base_viewer='0'*64))

    def test_reject_bad_evidence(self):
        for patch in [dict(shared=False),dict(errors=1),dict(requests=1),dict(tensors=0),
                      dict(north_verified=True), dict(angles=120),dict(downloads=13),dict(names_matched=0),
                      dict(frames=0),dict(viewer='0'*64),dict(added=[]),dict(ids=self.proof['ids']+[10])]:
            with self.subTest(field=next(iter(patch))), self.assertRaises(ValueError):
                check(self.proof | patch)
        for patch in [dict(coverage=.62),dict(rgb=False),dict(missed=0),dict(quads=0),dict(max_axis_error_m=.03)]:
            damaged=copy.deepcopy(self.proof)
            damaged['terrain'].update(patch)
            with self.assertRaises(ValueError):
                check(damaged)

    def test_space_counts(self):
        compare_names(['b','a'],['a','b'])
        for names in [[],['a'],['b','b'],['a','b','b']]:
            with self.assertRaises(ValueError):
                compare_names(names,['a','b'])

    def test_first_obstruction(self):
        blade=box(-.031,-.0925,.031,.0925)
        wall=box(-.3,-.4,-.041,.4)
        angles=list(range(61))
        self.assertEqual(clearance([blade],[],angles),60)
        self.assertEqual(clearance([blade],[wall],angles),6)
        with self.assertRaises(ValueError):
            clearance([blade],[blade],angles)

    @unittest.skipUnless((TOOLS/'solar').is_file(), 'Requiere plus-assets')
    def test_cpu_shadow_and_night(self):
        from plus.light import trace
        hit=trace([[[-1,-1,1],[1,-1,1],[0,1,1]]],[[0,0,0],[2,2,0]],[[0,0,1],[0,0,-1]])
        self.assertEqual(hit.tolist(),[[0,0],[1,0]])
