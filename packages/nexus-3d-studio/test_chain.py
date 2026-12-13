"""No external requests or downloads in the default test suite."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from chain.registry import CHAIN,EXTERNAL,GROUPS,IN_RUN,PLANNED,check
from chain.pipeline import verify


class LinkedStudyTests(unittest.TestCase):
    def test_routes_are_exclusive(self):
        self.assertEqual((len(IN_RUN),len(EXTERNAL),len(PLANNED)),(127,0,34))
        self.assertEqual(len(CHAIN),sum(len(v) for v in GROUPS.values()))
        self.assertEqual(len(set(IN_RUN)|set(EXTERNAL)|set(PLANNED)),161)
        self.assertFalse(set(CHAIN)&set(EXTERNAL))

    def test_receipt_rejects_drift(self):
        original=json.loads(Path('evidence/chain.json').read_bytes())
        check(original)
        for patch in [dict(ids=original['ids'][:-1]),dict(errors=1),dict(offline=False),dict(contracts_passed=4),
                      dict(transfer='bad'),dict(field_validated=True),dict(network='unknown')]:
            with self.assertRaises(ValueError):
                check(copy.deepcopy(original)|patch)

    def test_missing_site_and_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            file=folder/'manifest.json'
            file.write_text('{"stage":"estate","sha256":{}}')
            with self.assertRaisesRegex(ValueError,'incompleto'):
                verify(folder)
            file.unlink()
            file.symlink_to(Path('n3d').resolve())
            with self.assertRaisesRegex(ValueError,'externa'):
                verify(folder)

    @unittest.skipUnless(sys.platform=='linux','Linux worker')
    def test_socket_isolation_inherited(self):
        code="""import sys,subprocess
from chain.offline import isolate
isolate()
subprocess.run([sys.executable,'-c','from chain.offline import verify;verify()'],check=True)
"""
        subprocess.run([sys.executable,'-c',code],check=True,timeout=10)

    def test_summary_counts_and_links(self):
        from chain.status import render
        from inventory import inventory
        page=render(inventory(),json.loads(Path('evidence/chain.json').read_bytes()))
        for route,count in [('chain',127),('single',0),('waiting',34)]:
            self.assertEqual(page.count('<article data-state="'+route+'">'),count)
        self.assertEqual(page.count('rel="noopener noreferrer"'),161)
        self.assertNotIn('wa.me/',page)

class IntegrationBoundaries(unittest.TestCase):
    def test_every_stage_feeds_delivery(self):
        from chain.graph import graph
        from chain.registry import used
        for use_field in (True,False):
            stages=graph(use_field)
            seen={'estate'}
            for key,parents in stages.items():
                self.assertTrue(parents and set(parents)<=seen)
                seen.add(key)
            self.assertEqual(seen-{'delivery'},{p for parents in stages.values() for p in parents})
            self.assertTrue({IN_RUN[n] for n in used('demo' if use_field else 'plan')}<=seen)
            self.assertEqual('fit' in stages['web'],use_field)
        self.assertEqual(len(used('plan')),117)
        self.assertEqual(used('capture'),used('demo'))
        with self.assertRaises(ValueError):
            used('unknown')

    def test_mismatched_modes_and_quality(self):
        receipt=json.loads(Path('evidence/chain.json').read_text())
        for update in [dict(shared=False),dict(mode='plan'),dict(camera_stops=0),dict(cad_contours=0),
                       dict(shell_errors=1),dict(performance=0),dict(verified_downloads=6)]:
            with self.assertRaises(ValueError):
                check(receipt|update)
        for update in [dict(synthetic=False),dict(gain_db=0),dict(displayed=0),dict(gap_m=2.51),
                       dict(registered=12),dict(max_error_m=.151)]:
            with self.assertRaises(ValueError):
                check(receipt|{'field':receipt['field']|update})

    def test_sources_are_explicit(self):
        from chain.pipeline import link
        from chain.flight import Anchor
        with self.assertRaises(ValueError):
            Anchor.model_validate(dict(lat=1.,lon=1.,axes='unknown'))
        with self.assertRaisesRegex(ValueError,'sola fuente'):
            link(Path('.'),True,Path('capture'))

    def test_earthwork_follows_irregular_plot(self):
        import numpy as np
        from ground import earthwork
        x,y=np.meshgrid(np.arange(-1,6,dtype=float),np.arange(-1,6,dtype=float))
        z=np.ones_like(x)*.5
        grid=np.stack([x,y,z],axis=-1)
        plot=[[0,0],[4,0],[4,2],[2,2],[2,4],[0,4]]
        result=earthwork(grid,4,4,plot)
        self.assertAlmostEqual(result['cut_m3'],6.,places=3)
        self.assertAlmostEqual(result['fill_m3'],0.,places=3)
