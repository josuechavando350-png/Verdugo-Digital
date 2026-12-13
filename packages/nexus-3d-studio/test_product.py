"""Business-level checks of the unified local build, including interrupted delivery."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chain.geometry import read
from forge.registry import check
from forge.report import augment
from inventory import inventory, ROOT
from product import deliver


class UnifiedTests(unittest.TestCase):
    def test_active_only(self):
        report=inventory()
        proof=read(ROOT,'evidence/finish.json')
        self.assertEqual(report['with_components'],161)
        self.assertEqual([v['entry'] for v in report['rows']],proof['ids'])
        self.assertTrue(all(v['entry']==v['canonical'] and v['code'] and v['evidence'] for v in report['rows']))
        self.assertFalse({2,71,81,82,98,183}.intersection(proof['ids']))
        self.assertEqual(report['counts'],{'prueba local':137,'componente probado':24})

    def test_identity_cannot_be_repeated_or_removed(self):
        base=inventory(finish=False)
        for rows in [base['rows'][:-1],base['rows'][:-1]+base['rows'][0:1]]:
            with self.assertRaises(ValueError):
                augment(base|{'rows':rows})

    def test_scope_and_outputs_are_mandatory(self):
        proof=read(ROOT,'evidence/finish.json')
        for key,value in [('onePage',False),('single',0),('zipEntries',10),('downloads',['archivo']*17)]:
            with self.subTest(field=key),self.assertRaises(ValueError):
                check(proof|{'control':proof['control']|{key:value}})
        with self.assertRaises(ValueError):
            check(proof|{'performance':0})

    @patch('product.isolate')
    def test_source_combinations_rejected(self,isolated):
        with TemporaryDirectory() as name:
            root=Path(name)
            for args in [dict(),dict(source=root,reuse=root),dict(demo=True,reuse=root),
                         dict(source=root,demo=True,capture=root),dict(capture=root)]:
                with self.assertRaises(ValueError):
                    deliver(root/'new',**args)
            with self.assertRaises(FileExistsError):
                deliver(root,source=root/'x')
            self.assertTrue(isolated.called)
            self.assertFalse((root/'new').exists())

    @patch('product.isolate')
    def test_atomic_retry_and_readback(self,isolated):
        with TemporaryDirectory() as name:
            root=Path(name)
            base=root/'base'
            for stage in ['estate','chain','plus']:
                (base/stage).mkdir(parents=True)
                (base/stage/'manifest.json').write_text('{}')
            dest=root/'dest'
            receipt={'ids':[1,3]}
            def build(project):
                (project/'finish').mkdir()
                return receipt
            with patch('product.verify_base',return_value={'ok':True}),patch('product.build',side_effect=build):
                with patch('product.verify_project',return_value={'ids':[]}):
                    with self.assertRaises(ValueError):
                        deliver(dest,reuse=base)
                    self.assertFalse(dest.exists())
                with patch('product.verify_project',return_value=receipt):
                    self.assertEqual(deliver(dest,reuse=base),receipt)
                    self.assertEqual(deliver(dest),receipt)
            self.assertFalse((base/'finish').exists())
            self.assertTrue((dest/'finish').is_dir())
            self.assertTrue(isolated.called)

    @patch('product.isolate')
    def test_block_external_reuse(self,isolated):
        with TemporaryDirectory() as name:
            root=Path(name)
            (root/'base').mkdir()
            (root/'base/estate').symlink_to(root)
            with self.assertRaises(ValueError):
                deliver(root/'dest',reuse=root/'base')
            self.assertFalse((root/'dest').exists())
