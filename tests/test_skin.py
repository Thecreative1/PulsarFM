import io
import re
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIN = ROOT / 'skins/pulsarfm.wsz'
NEEDED = ['main.bmp', 'titlebar.bmp', 'cbuttons.bmp', 'numbers.bmp', 'playpaus.bmp', 'monoster.bmp', 'posbar.bmp',
          'volume.bmp', 'balance.bmp', 'shufrep.bmp', 'text.bmp', 'eqmain.bmp', 'eq_ex.bmp', 'pledit.bmp', 'gen.bmp',
          'viscolor.txt', 'pledit.txt']


class SkinTests(unittest.TestCase):
    def test_our_skin_is_the_default(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertIn('const DEFAULT_SKIN = "skins/pulsarfm.wsz";', html)
        self.assertIn('initialSkin: { url: activeSkin }', html)
        self.assertRegex(html, r'getItem\("pulsarfm-skin"\) \|\| DEFAULT_SKIN')

    def test_skin_has_every_bitmap_at_the_classic_size(self):
        from PIL import Image
        sizes = {'main.bmp': (275, 116), 'titlebar.bmp': (344, 87), 'cbuttons.bmp': (136, 36), 'numbers.bmp': (99, 13),
                 'text.bmp': (155, 18), 'eqmain.bmp': (275, 315), 'pledit.bmp': (280, 186), 'posbar.bmp': (307, 10)}
        with zipfile.ZipFile(SKIN) as z:
            self.assertEqual(sorted(set(NEEDED) - set(z.namelist())), [])
            for name, size in sizes.items():
                self.assertEqual(Image.open(io.BytesIO(z.read(name))).size, size, name)
            self.assertEqual(len([l for l in z.read('viscolor.txt').decode().splitlines() if l.strip()]), 24)

    def test_skin_matches_its_generator(self):
        before = SKIN.read_bytes()
        subprocess.run([sys.executable, str(ROOT / 'tools/gen_skin.py')], check=True, capture_output=True)
        self.assertEqual(SKIN.read_bytes(), before, 'skins/pulsarfm.wsz was edited by hand or not regenerated')


if __name__ == '__main__':
    unittest.main()
