"""Exercise the published-format ZIP offline without site-packages or installs."""
import json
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
