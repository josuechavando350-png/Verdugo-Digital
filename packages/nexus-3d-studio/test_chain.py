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
        self.assertEqual((len(IN_RUN),len(EXTERNAL),len(PLANNED)),(110,9,42))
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
        for route,count in [('chain',110),('single',9),('waiting',42)]:
            self.assertEqual(page.count('<article data-state="'+route+'">'),count)
        self.assertEqual(page.count('rel="noopener noreferrer"'),161)
        self.assertNotIn('wa.me/',page)
