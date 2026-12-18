"""Exercise the attachment workflow with generated pictures, never a personal library."""
import base64
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / 'skills/moments-book'
PLUGIN = ROOT / 'plugin/skills/mobile-photobook'


class ReaderTest(unittest.TestCase):
    def test_same_source(self):
        for name in ('assets/mobile.html', 'assets/flipbook.html',
                     'scripts/selected.py', 'references/selected.md'):
            self.assertEqual((FULL / name).read_bytes(), (PLUGIN / name).read_bytes(), name)

    def test_book(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            work = tmp / 'private-editions'
            files = []
            for n in range(6):
                path = tmp / f'{n}.png'
                Image.new('RGB', (400, 300), (70, 60 + n * 25, 110)).save(path)
                files.append(path)
            def run(action, *args, fail=False):
                result = subprocess.run([sys.executable, PLUGIN / 'scripts/selected.py',
                                         action, work, *args], capture_output=True, text=True)
                if fail:
                    self.assertNotEqual(result.returncode, 0)
                    return
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            stats = run('scan', '--', *files, files[1])
            self.assertEqual((stats['received'], stats['unique']), (7, 6))
            self.assertEqual(stats['duplicates'], [['p007', 'p002']])
            self.assertEqual(stats['order'], 'attachment')
            title = 'Sea <script>test</script>'
            report = run('make', '--title', title, '--version', 'v1')
            out = work / 'v1'
            pdf = PdfReader(out / 'album.pdf', strict=True)
            self.assertEqual(len(pdf.pages), report['pages'])
            edition = json.loads((out / 'edition.json').read_text())
            self.assertEqual(edition['pageNumbering'], 'cover-1')
            self.assertEqual(len(edition['pages']), len(pdf.pages))
            mobile, mac = [(out / f'album-{device}.html').read_text() for device in ('mobile', 'mac')]
            self.assertNotIn('<script', mobile)
            self.assertNotIn(title, mac)
            pages = lambda s: re.findall('data:image/jpeg;base64,([A-Za-z0-9+/=]+)', s)
            self.assertEqual(pages(mobile), pages(mac))
            self.assertEqual(len(pages(mobile)), len(pdf.pages))
            for i, data in enumerate(pages(mobile), 1):
                self.assertIn(f'alt="第 {i} 页', mobile)
                with Image.open(BytesIO(base64.b64decode(data, validate=True))) as im:
                    self.assertEqual(im.size, (1200, 1620))
                    im.verify()
            run('make', '--version', 'v1', fail=True)
            run('make', '--version', 'v2', '--title', 'Lake')
            self.assertEqual(json.loads((out / 'edition.json').read_text()), edition)


if __name__ == '__main__':
    unittest.main()
