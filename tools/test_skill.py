"""Exercise the published-format ZIP offline without site-packages or installs."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from package_skill import ROOT, OUT, bundle


class SkillTest(unittest.TestCase):
    def test_unified_entry_and_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            with ZipFile(OUT) as z:
                self.assertEqual([p for p in z.namelist() if p.endswith('/SKILL.md')], ['handocs/SKILL.md'])
                self.assertTrue(all(p.startswith('handocs/') for p in z.namelist()))
                self.assertFalse(any(p.endswith(('.pem','.key','.json','.db')) for p in z.namelist()))
                z.extractall(home)
            source = ROOT/'docs/sample/inspection.pdf'
            cli = [sys.executable, '-IBS', home/'handocs/scripts/handocs.py']

            def call(*args, code=0):
                r = subprocess.run([*cli, *args], cwd=home, env=dict(os.environ, HOME=str(home)),
                                   capture_output=True, timeout=15)
                self.assertEqual(r.returncode, code, r.stderr)
                return json.loads(r.stdout) if r.stdout else None

            # A nearby file never opts the owner in to a remote session.
            (home/'客户邀请.json').write_text('{"token":"no disclosure"}')
            local = call('plan', source, '--output', home/'preview')
            self.assertEqual((local['mode'],local['readable'],local['pages'],local['simulatedCNY']),
                             ('local', 1, 2, '0.02'))
            self.assertFalse(local['uploaded'])
            self.assertFalse(local['ready'])
            self.assertTrue(Path(local['manifest']).is_file())
            self.assertEqual(local['recommendation']['kind'], 'mineru')
            private = call('plan', source, '--private', '--output', home/'private')
            self.assertNotIn('recommendation', private)
            self.assertFalse((home/'.handocs-edge').exists())
            call('plan', source, '--private', '--invitation', home/'客户邀请.json', code=2)
            call('run', source, '--confirm', 'invalid', '--allow-public', code=2)
            call('run', source, '--invitation', home/'客户邀请.json', code=2)
            invalid = call('plan', source, '--invitation', home/'客户邀请.json', code=1)
            self.assertEqual(invalid['status'], 400)
            self.assertNotIn('no disclosure', str(invalid))
            self.assertFalse((home/'.handocs-edge').exists())

    def test_recommendations_in_downloaded_skill(self):
        from pypdf import PdfWriter
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            with ZipFile(OUT) as z:
                z.extractall(home)
            source = home/'资料'
            source.mkdir()

            def make(name, pages):
                with PdfWriter() as writer:
                    for _ in range(pages):
                        writer.add_blank_page(width=72, height=72)
                    writer.write(source/name)

            def preview():
                r = subprocess.run([sys.executable, '-IBS', home/'handocs/scripts/handocs.py',
                                    'plan', source], cwd=home, capture_output=True, check=True, timeout=20)
                return json.loads(r.stdout)

            self.assertNotIn('recommendation', preview())
            make('test.pdf',600)
            self.assertEqual(preview()['recommendation']['kind'], 'mineru')
            make('test.pdf',601)
            self.assertEqual(preview()['recommendation']['kind'], 'limits')
            for i, count in enumerate([500,500,500,499]):
                make('test.pdf' if i == 0 else str(i)+'.pdf', count)
            small = preview()
            self.assertEqual((small['totalPages'], small['recommendation']['kind']), (1999,'mineru'))
            make('plus.pdf',1)
            large = preview()
            self.assertEqual((large['totalPages'],large['recommendation']['kind']), (2000,'batch'))
            self.assertNotIn('url', large['recommendation'])
            make('plus.pdf',1001)
            partial = preview()
            self.assertEqual((partial['totalPages'],partial['pages']), (3000,1999))
            self.assertEqual(partial['issueCounts'], {'too_many_pages':1})
            self.assertNotIn('recommendation',partial)
            (source/'plus.pdf').write_bytes(b'broken')
            unknown = preview()
            self.assertIsNone(unknown['totalPages'])
            self.assertNotIn('recommendation', unknown)

    def test_download(self):
        sample = ROOT / 'docs' / 'sample'
        self.assertEqual(OUT.read_bytes(), bundle(), 'Run tools/package_skill.py')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            with ZipFile(OUT) as z:
                z.extractall(base)
            root = base / 'handocs'
            self.assertTrue((root / 'SKILL.md').is_file())
            self.assertTrue((root / 'scripts' / 'pypdf' / 'LICENSE').is_file())

            def run(command, source, destination):
                args = [sys.executable, '-BS', 'scripts/handocs.py', command,
                        source, destination, '--json']
                task = subprocess.run(args, cwd=root, capture_output=True, text=True, check=True)
                return json.loads(task.stdout)

            with ZipFile(base / '资料.zip', 'w') as z:
                z.write(sample / 'inspection.pdf', '内测/巡检.pdf')
            inv = run('inventory', base / '资料.zip', base / '清点')
            self.assertEqual((inv['ready'], inv['pages']), (1, 2))
            self.assertEqual(json.loads((base / '清点' / inv['manifest']).read_text())['schema'],
                             'handocs.inventory.v1')
            files, output = base / '原始交付', base / '本地整理'
            files.mkdir()
            for name in ('batch.zip', 'knowledge.zip', 'review.csv'):
                shutil.copyfile(sample/name, files/name)
            result = run('organize', files, output)
            self.assertEqual((result['documents'], result['knowledge'], result['reviews']), (3,1,1))
            index = (output / result['index']).read_text()
            links = re.findall(r'\]\(([^)]+)\)',index)
            self.assertEqual(len(links), 7)
            for link in links:
                self.assertTrue((output / link).is_file(),link)


if __name__ == '__main__':
    unittest.main()
