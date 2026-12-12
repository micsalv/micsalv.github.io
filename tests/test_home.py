"""Controlli statici automatizzati MS-02–03; non simulano un browser."""
import sys
import unittest
from pathlib import Path
from html.parser import HTMLParser

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import site_builder as site


class HomeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class HomeTests(unittest.TestCase):
    def setUp(self):
        self.outputs = site.generate()
        self.home = self.outputs[site.DOCS / 'index.html']
        self.parser = HomeParser()
        self.parser.feed(self.home)

    def test_home_tiles(self):
        anchors = [attrs for tag, attrs in self.parser.tags if tag == 'a']
        areas = [a['href'] for a in anchors if 'area-tile' in a.get('class', '')]
        types = [a['href'] for a in anchors if 'type-tile' in a.get('class', '')]
        self.assertEqual(len(areas), 5)
        self.assertEqual(len(types), 3)
        self.assertEqual(len(set(areas + types)), 8)
        self.assertEqual(self.home.count('2 risorse · Esplora'), 3)
        self.assertEqual(self.home.count('3 risorse · Esplora'), 1)
        self.assertEqual(self.home.count('1 risorsa · Esplora'), 1)

    def test_shared_structure(self):
        for path, body in self.outputs.items():
            if path.suffix != '.html':
                continue
            parser = HomeParser()
            parser.feed(body)
            ids = {a.get('id') for _, a in parser.tags}
            self.assertTrue({'contenuto', 'menu-principale', 'tema'} <= ids)
            self.assertEqual(sum(t == 'h1' for t, _ in parser.tags), 1)
            self.assertIn('href="#contenuto"', body)
            self.assertIn('aria-controls="menu-principale"', body)
            self.assertIn('aria-expanded="false"', body)

    def test_scripts_and_styles(self):
        tags = self.parser.tags
        scripts = [a['src'] for t, a in tags if t == 'script']
        self.assertEqual(scripts, ['/assets/js/theme-init.js', '/assets/js/theme.js', '/assets/js/navigation.js'])
        styles = [a['href'].split('/')[-1] for t, a in tags if t == 'link' and a.get('rel') == 'stylesheet']
        self.assertEqual(styles, ['tokens.css', 'base.css', 'layout.css', 'components.css', 'style.css'])
        self.assertLess(self.home.index('Content-Security-Policy'), self.home.index('theme-init.js'))
        self.assertLess(self.home.index('theme-init.js'), self.home.index('tokens.css'))
        self.assertFalse(any('style' in a or any(k.startswith('on') for k in a) for _, a in tags))

    def test_no_external_runtime_assets(self):
        for tag, attrs in self.parser.tags:
            if tag in ('img', 'script'):
                self.assertTrue(attrs['src'].startswith('/assets/'))
            if tag == 'link' and attrs.get('rel') != 'canonical':
                self.assertTrue(attrs['href'].startswith('/assets/'))
        self.assertIn('href="https://classroom.google.com/"', self.home)
        self.assertIn('href="https://github.com/micsalv"', self.home)


if __name__ == '__main__':
    unittest.main()
