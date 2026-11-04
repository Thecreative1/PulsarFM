import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class LocalStationsDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(read('data/local-stations.json'))

    def test_every_stream_is_https(self):
        for station in self.data['stations']:
            with self.subTest(station=station['name']):
                self.assertNotEqual('url' in station, 'externalUrl' in station)
                if 'url' in station:
                    self.assertTrue(station['url'].startswith('https://'))

    def test_opening_outside_the_player_stays_an_exception(self):
        # Approved by the owner for this one station. Any other needs a stream that plays in the player.
        external = {station['name'] for station in self.data['stations'] if 'externalUrl' in station}
        self.assertLessEqual(external, {'Rádio Santiago'})

    def test_stations_are_complete_and_inside_portugal(self):
        districts = {district['name'] for district in self.data['districts']}
        for station in self.data['stations']:
            with self.subTest(station=station['name']):
                self.assertTrue(station['name'] and station['town'])
                self.assertIn(station['district'], districts)
                if station['district'] == 'Açores':
                    self.assertTrue(36.5 < station['lat'] < 40 and -32 < station['lon'] < -24.5)
                elif station['district'] == 'Madeira':
                    self.assertTrue(32.3 < station['lat'] < 33.2 and -17.5 < station['lon'] < -16)
                else:
                    self.assertTrue(36.8 < station['lat'] < 42.3 and -9.6 < station['lon'] < -6.1)

    def test_no_stream_or_name_appears_twice(self):
        urls = [station.get('url') or station['externalUrl'] for station in self.data['stations']]
        names = [station['name'] for station in self.data['stations']]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(len(names), len(set(names)))

    def test_every_zone_has_at_least_one_station(self):
        used = {station['district'] for station in self.data['stations']}
        self.assertEqual(used, {district['name'] for district in self.data['districts']})
        self.assertEqual(len(used), 20)

    def test_local_stations_do_not_touch_the_64_grid(self):
        html = read('index.html')
        radios = re.search(r'const radios = (.*?);\s*const translations', html, re.S)[1]
        self.assertEqual(html.count('class="radio-card"'), 64)
        for station in self.data['stations']:
            self.assertNotIn(station.get('url') or station['externalUrl'], radios)


class LocalViewTests(unittest.TestCase):
    def test_view_is_offered_in_portuguese_and_english_only(self):
        self.assertIn('genre: "local"', read('index.html'))
        english = json.loads(read('data/radio.en.json'))['translation']
        self.assertTrue(any(item['genre'] == 'local' for item in english['filters']))
        self.assertIn('local', english)
        spanish = json.loads(read('data/radio.es.json'))['translation']
        self.assertFalse(any(item['genre'] == 'local' for item in spanish['filters']))

    def test_every_edition_ships_the_panel_and_scripts(self):
        for page in ('index.html', 'en/index.html', 'es/index.html'):
            with self.subTest(page=page):
                html = read(page)
                self.assertIn('id="local-panel"', html)
                self.assertIn('/assets/radio-local.js', html)
                self.assertIn('/assets/radio-local.css', html)

    def test_location_is_only_asked_on_a_click_and_never_stored_or_sent(self):
        script = read('assets/radio-local.js')
        self.assertEqual(script.count('getCurrentPosition'), 1)
        self.assertIn("if (action.dataset.action === 'locate') locate();", script)
        self.assertEqual(script.count('setItem('), 1)
        self.assertIn('preferenceStorage.setItem(ZONE_KEY, zone.name)', script)
        self.assertEqual(script.count('fetch('), 1)
        self.assertIn('fetch(DATA_URL)', script)

    def test_dock_radar_never_asks_for_the_location(self):
        script = read('assets/radio-local.js')
        press = script[script.index("dockButton.addEventListener('click'"):script.index('function setZone')]
        self.assertNotIn('locate(', press)
        self.assertNotIn('geolocation', press)
        for page in ('index.html', 'en/index.html', 'es/index.html'):
            self.assertIn('id="dock-radar"', read(page))

    def test_dock_radar_follows_the_big_radar_and_the_last_station(self):
        script = read('assets/radio-local.js')
        paint = script[script.index('function paintDock'):script.index('function refreshDock')]
        self.assertIn('placeBlips(', paint)
        self.assertIn('sweep.replaceWith', paint)
        mark = script[script.index('function markPlaying'):script.index("panel.addEventListener('click'")]
        self.assertIn('if (!playingUrl) refreshDock();', mark)

    def test_external_stations_never_reach_the_player(self):
        script = read('assets/radio-local.js')
        self.assertIn("link.rel = 'noopener noreferrer';", script)
        self.assertIn("link.target = '_blank';", script)
        self.assertNotIn('sorted(origin)[0]', script)
        self.assertIn('usual || list.find(station => station.url)', script)
        self.assertIn('externalListen', read('index.html'))
        self.assertIn('externalListen', read('data/radio.en.json'))

    def test_privacy_policies_explain_the_location(self):
        self.assertIn('Perto de ti', read('privacidade.html'))
        self.assertIn('pulsarfm-zone', read('privacidade.html'))
        self.assertIn('Perto de ti', read('es/privacidad/index.html'))


if __name__ == '__main__':
    unittest.main()
