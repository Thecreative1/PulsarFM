import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def guide_files():
    pt = json.loads(read('data/recommendations.json'))['articles']
    es = json.loads(read('data/recommendations.es.json'))['articles']
    return [ROOT / 'recomendacoes' / a['slug'] / 'index.html' for a in pt] + [ROOT / 'es/recomendaciones' / a['slug'] / 'index.html' for a in es]


class GuideStageTests(unittest.TestCase):
    def test_the_object_and_quick_picks_come_before_the_text(self):
        for file in guide_files():
            with self.subTest(file=str(file)):
                html = file.read_text(encoding='utf-8')
                order = [html.index(mark) for mark in ('class="guide-stage"', '<h1', 'class="stage-object"', 'class="quick-picks"', 'class="guide-body"')]
                self.assertEqual(order, sorted(order))
                self.assertIn('fetchpriority="high"', html)
                # The affiliate note stays visible before the first store link.
                self.assertLess(html.index('#divulga'), html.index('class="quick-picks"'))

    def test_every_gear_image_used_on_a_guide_exists(self):
        for file in guide_files():
            with self.subTest(file=str(file)):
                for src in set(re.findall(r'src="(/img/gear/[^"]+)"', file.read_text(encoding='utf-8'))):
                    self.assertTrue((ROOT / src.lstrip('/')).is_file(), src)

    def test_cards_turn_the_object(self):
        html = read('recomendacoes/melhores-auriculares-bluetooth/index.html')
        cards = re.findall(r'class="product-image art-stage"><div class="art-floor"[^>]*></div><img src="(/img/gear/[^"]+)"', html)
        self.assertGreaterEqual(len(cards), 3)
        self.assertEqual(cards[:3], ['/img/gear/stage/auriculares.svg', '/img/gear/stage/auriculares-2.svg', '/img/gear/stage/auriculares-3.svg'])

    def test_contents_point_at_real_anchors(self):
        for file in guide_files():
            with self.subTest(file=str(file)):
                html = file.read_text(encoding='utf-8')
                rail = re.search(r'<aside class="reading-rail".*?</aside>', html, re.S)[0]
                links = re.findall(r'href="#([^"]+)"', rail)
                self.assertGreaterEqual(len(links), 3)
                ids = set(re.findall(r'\bid="([^"]+)"', html))
                for anchor in links:
                    self.assertIn(anchor, ids)

    def test_stage_art_has_no_background_and_keeps_reduced_motion(self):
        files = list((ROOT / 'img/gear/stage').glob('*.svg'))
        self.assertEqual(len(files), 39)  # 13 objects, 3 angles each
        for file in files:
            with self.subTest(file=file.name):
                svg = file.read_text(encoding='utf-8')
                self.assertNotIn('<rect', svg)
                self.assertIn('prefers-reduced-motion', svg)
                self.assertIn('<title>', svg)

    def test_moving_art_stops_for_reduced_motion_and_off_screen(self):
        css = read('assets/recommendations.css')
        reduced = css[css.rindex('@media (prefers-reduced-motion: reduce)'):]
        for selector in ('.stage-floor::before', '.art-floor::before', '.art-stage img'):
            self.assertIn(selector, reduced)
        self.assertIn('animation-play-state: paused', css)
        self.assertIn("classList.toggle('is-paused'", read('assets/guide-page.js'))

    def test_stylesheet_url_is_versioned_because_it_is_cached_hard(self):
        self.assertRegex(read('templates/recommendations/page.html'), r'recommendations\.css\?v=\d{8}')


if __name__ == '__main__':
    unittest.main()
