import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://pulsarfm.eu'
GENRE_SLUGS = ('rock', 'jazz', 'chill', 'pop', 'study', 'electronic', 'psytrance', 'synthwave')


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def alternates(html):
    return dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', html))


def canonical(html):
    return re.search(r'<link rel="canonical" href="([^"]+)"', html)[1]


def visible_text(html):
    html = re.sub(r'<(script|style)\b.*?</\1>', ' ', html, flags=re.S)
    return re.sub(r'<[^>]+>', ' ', html)


class EnglishHomeTests(unittest.TestCase):
    def test_home_is_a_static_english_page(self):
        html = read('en/index.html')
        self.assertIn('<html lang="en">', html)
        self.assertEqual(canonical(html), SITE + '/en/')
        self.assertIn('Tune in. Visualize. Vibe.', html)
        self.assertIn('For those who miss Winamp', html)
        text = visible_text(html)
        for portuguese in ('Sintoniza', 'Ouvir agora', 'Escolhe uma estação', 'A tocar', 'Para quem tem saudades'):
            self.assertNotIn(portuguese, text)

    def test_the_three_homes_point_at_each_other(self):
        expected = {'pt-PT': SITE + '/', 'es-ES': SITE + '/es/', 'en': SITE + '/en/', 'x-default': SITE + '/'}
        for path in ('index.html', 'es/index.html', 'en/index.html'):
            with self.subTest(path=path):
                self.assertEqual(alternates(read(path)), expected)

    def test_english_home_keeps_the_same_player_and_stations(self):
        original, english = read('index.html'), read('en/index.html')
        pattern = r'const radios = (.*?);\s*const translations'
        self.assertEqual(re.search(pattern, original, re.S)[1], re.search(pattern, english, re.S)[1])
        self.assertEqual(english.count('class="radio-card"'), original.count('class="radio-card"'))
        for library in ('webamp@2.3.1', 'butterchurn@2.6.7', 'butterchurn-presets@2.4.7'):
            self.assertIn(library, english)

    def test_english_url_is_a_path_not_a_query(self):
        html = read('index.html')
        self.assertNotIn("searchParams.set('lang', 'en')", html)
        self.assertIn("lang === 'en' ? '/en/'", html)

    def test_english_copy_lives_in_data_and_reaches_the_browser(self):
        data = json.loads(read('data/radio.en.json'))['translation']
        self.assertIn('en: window.PulsarRadioI18n.en', read('index.html'))
        self.assertIn(json.dumps(data['h1'], ensure_ascii=False), read('assets/radio-locales.js'))


class GenrePageTests(unittest.TestCase):
    def test_english_genre_pages_return_to_the_english_home(self):
        for slug in GENRE_SLUGS:
            with self.subTest(slug=slug):
                html = read(f'en/{slug}-radio/index.html')
                self.assertIn('class="home-cta" href="/en/?genre=', html)
                self.assertNotIn('lang=en', html)

    def test_genre_pages_ask_for_consent_with_the_shared_script(self):
        pages = [p for p in ROOT.glob('radios-*/index.html')] + [p for p in ROOT.glob('en/*-radio/index.html')]
        spanish = [ROOT / 'es' / g['slug'] / 'index.html' for g in json.loads(read('data/genres.es.json')).values()]
        self.assertEqual(len(pages + spanish), 24)
        for page in pages + spanish:
            with self.subTest(page=str(page)):
                html = page.read_text(encoding='utf-8')
                self.assertIn('data-consent-banner', html)
                self.assertIn('data-consent-choice="granted"', html)
                self.assertIn('data-consent-choice="denied"', html)
                self.assertIn('/assets/affiliate-analytics.js', html)
                # The tag still starts with everything denied, before the visitor answers.
                self.assertLess(html.index("gtag('consent', 'default'"), html.index('/assets/affiliate-analytics.js'))


class WinampPageTests(unittest.TestCase):
    PATHS = {'pt': 'winamp-online', 'en': 'en/winamp-online', 'es': 'es/winamp-online'}

    def test_pages_are_reciprocal_and_canonical(self):
        expected = {'pt-PT': SITE + '/winamp-online/', 'es-ES': SITE + '/es/winamp-online/', 'en': SITE + '/en/winamp-online/', 'x-default': SITE + '/winamp-online/'}
        for path in self.PATHS.values():
            with self.subTest(path=path):
                html = read(path + '/index.html')
                self.assertEqual(alternates(html), expected)
                self.assertEqual(canonical(html), SITE + '/' + path + '/')

    def test_metadata_fits_and_structured_data_parses(self):
        data = json.loads(read('data/winamp.json'))
        for lang, path in self.PATHS.items():
            with self.subTest(lang=lang):
                self.assertLessEqual(len(data[lang]['desc']), 160)
                self.assertLessEqual(len(data[lang]['title']), 76)
                html = read(path + '/index.html')
                blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
                self.assertEqual({b['@type'] for b in blocks}, {'WebApplication', 'BreadcrumbList', 'FAQPage'})
                faq = next(b for b in blocks if b['@type'] == 'FAQPage')
                self.assertEqual(len(faq['mainEntity']), len(data[lang]['faq']))

    def test_pages_say_this_is_not_the_official_winamp(self):
        for path, phrase in ((self.PATHS['pt'], 'não é o Winamp oficial'), (self.PATHS['en'], "isn't the official Winamp"), (self.PATHS['es'], 'no es el Winamp oficial')):
            with self.subTest(path=path):
                self.assertIn(phrase, read(path + '/index.html'))

    def test_pages_are_linked_from_each_home_and_listed_in_the_sitemap(self):
        for home, path in (('index.html', self.PATHS['pt']), ('es/index.html', self.PATHS['es']), ('en/index.html', self.PATHS['en'])):
            with self.subTest(home=home):
                self.assertIn(f'href="/{path}/"', read(home))
        urls = [e.text for e in ET.parse(ROOT / 'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertIn(SITE + '/en/', urls)
        for path in self.PATHS.values():
            self.assertIn(SITE + '/' + path + '/', urls)

    def test_player_image_exists(self):
        self.assertTrue((ROOT / 'img/pulsar-player.webp').is_file())
        self.assertTrue((ROOT / 'img/pulsar-player.jpg').is_file())


if __name__ == '__main__':
    unittest.main()
