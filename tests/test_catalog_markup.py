"""MS-04: controlli strutturali del catalogo generato, non test del DOM dinamico."""
import sys
import unittest
from pathlib import Path
from html.parser import HTMLParser

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import site_builder as site


class CatalogParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.card = None
        self.in_details = False
        self.in_summary = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.card = {'attrs': attrs, 'launch': [], 'details': 0, 'summary_links': 0}
            self.cards.append(self.card)
        if not self.card:
            return
        if tag == 'details':
            self.in_details = True
            self.card['details'] += 1
            self.card['open'] = 'open' in attrs
        if tag == 'summary':
            self.in_summary = True
        if tag == 'a' and 'launch-resource' in attrs.get('class', ''):
            self.card['launch'].append((attrs['href'], self.in_details))
        if tag in ('a', 'button') and self.in_summary:
            self.card['summary_links'] += 1

    def handle_endtag(self, tag):
        if tag == 'article': self.card = None
        if tag == 'details': self.in_details = False
        if tag == 'summary': self.in_summary = False


class CatalogMarkupTests(unittest.TestCase):
    def setUp(self):
        self.data = site.catalog()
        self.body = site.generate()[site.DOCS / 'laboratori/index.html']
        self.parser = CatalogParser()
        self.parser.feed(self.body)

    def test_one_card_per_resource(self):
        ids = [card['attrs']['id'] for card in self.parser.cards]
        self.assertEqual(len(ids), 10)
        self.assertEqual(set(ids), {r['id'] for r in self.data['risorse']})

    def test_annualita_coerenti_con_catalogo(self):
        expected = {r['id']: ','.join(map(str, r['annualita'])) for r in self.data['risorse']}
        actual = {card['attrs']['id']: card['attrs']['data-annualita'] for card in self.parser.cards}
        self.assertEqual(actual, expected)
        self.assertTrue(all(actual.values()))

    def test_native_disclosure_and_launch(self):
        urls = {r['id']: r['url'] for r in self.data['risorse']}
        for card in self.parser.cards:
            self.assertEqual(card['details'], 1)
            self.assertFalse(card['open'])
            self.assertEqual(card['summary_links'], 0)
            self.assertEqual(card['launch'], [(urls[card['attrs']['id']], False)])

    def test_progressive_controls(self):
        self.assertIn('id="catalog-controls" hidden', self.body)
        self.assertIn('id="catalog-reset" type="button" class="secondary" hidden', self.body)
        self.assertIn('id="catalog-count" role="status" aria-live="polite"', self.body)
        self.assertNotIn('fetch(', (site.DOCS/'assets/js/filters.js').read_text())

    def test_suspended_resource(self):
        self.data['risorse'][0]['stato'] = 'sospesa'
        parser = CatalogParser()
        parser.feed(site.cards(self.data, ''))
        card = next(c for c in parser.cards if c['attrs']['id'] == 'swappybase')
        self.assertEqual(card['launch'], [])
        self.assertEqual(card['attrs']['data-stato'], 'sospesa')


if __name__ == '__main__':
    unittest.main()
