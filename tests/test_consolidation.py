"""MS-06: controlli di regressione per le risoluzioni del Gate E."""
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import site_builder as site


@contextmanager
def work_copy():
    """Le prove distruttive operano esclusivamente su una copia temporanea."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        shutil.copytree(site.ROOT / 'tools', root / 'tools')
        shutil.copytree(site.DOCS, root / 'docs')
        with patch.object(site, 'ROOT', root), patch.object(site, 'DOCS', root / 'docs'), patch.object(site, 'RECOVERY', root / '.sync-recovery'):
            yield root


def set_configuration(root, **values):
    path = root / 'tools/site-config.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data.update(values)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8', newline='\n')


class Metadata(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.meta = {}
        self.canonical = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'meta':
            name = fields.get('name') or fields.get('property')
            if name:
                self.meta.setdefault(name, []).append(fields.get('content'))
        if tag == 'link' and fields.get('rel') == 'canonical':
            self.canonical.append(fields.get('href'))


class ConsolidationTests(unittest.TestCase):
    def test_robots_policy_modes(self):
        with work_copy() as root:
            for policy, expected in (
                ('preview', 'User-agent: *\nDisallow: /\n'),
                ('public', 'User-agent: *\nAllow: /\n\nSitemap: https://micsalv.github.io/sitemap.xml\n'),
            ):
                set_configuration(root, ROBOTS_POLICY=policy)
                self.assertEqual(site.generate()[site.DOCS / 'robots.txt'], expected)
            set_configuration(root, ROBOTS_POLICY='unknown')
            with self.assertRaisesRegex(ValueError, 'ROBOTS_POLICY'):
                site.generate()

    def test_base_path_and_metadata(self):
        with work_copy() as root:
            set_configuration(root, BASE_PATH='/portale', ROBOTS_POLICY='public')
            outputs = site.generate()
            self.assertIn('Sitemap: https://micsalv.github.io/portale/sitemap.xml', outputs[site.DOCS / 'robots.txt'])
            self.assertIn('https://micsalv.github.io/portale/laboratori/', outputs[site.DOCS / 'sitemap.xml'])
            for path, body in outputs.items():
                if path.suffix != '.html':
                    continue
                parser = site.Links()
                parser.feed(body)
                self.assertTrue(all(not link.startswith('/') or link.startswith('/portale/') for link in parser.links))
                metadata = Metadata(body)
                if path.name != '404.html':
                    self.assertTrue(metadata.canonical[0].startswith('https://micsalv.github.io/portale/'))
                    self.assertEqual(metadata.meta['og:url'], metadata.canonical)
                    self.assertEqual(metadata.meta['og:image'], ['https://micsalv.github.io/portale/assets/images/social-preview.png'])
            set_configuration(root, ROBOTS_POLICY='preview')
            self.assertEqual(site.generate()[site.DOCS / 'robots.txt'], 'User-agent: *\nDisallow: /portale/\n')

    def test_metadata(self):
        descriptions = set()
        for path, body in site.generate().items():
            if path.suffix != '.html':
                continue
            metadata = Metadata(body)
            description = metadata.meta['description']
            self.assertEqual(len(description), 1)
            self.assertTrue(description[0])
            descriptions.add(description[0])
            if path.name == '404.html':
                self.assertEqual(metadata.meta['robots'], ['noindex'])
                self.assertFalse(metadata.canonical)
                continue
            self.assertEqual(len(metadata.canonical), 1)
            self.assertEqual(metadata.meta['og:url'], metadata.canonical)
            self.assertEqual(metadata.meta['og:description'], description)
            self.assertEqual(metadata.meta['og:type'], ['website'])
            self.assertEqual(metadata.meta['og:image'], ['https://micsalv.github.io/assets/images/social-preview.png'])
            self.assertEqual(len(metadata.meta['og:title']), 1)
        self.assertEqual(len(descriptions), 6)

    def test_encoding_rejection(self):
        with work_copy() as root:
            path = root / 'docs/index.html'
            original = path.read_bytes()
            for invalid in (original.replace(b'\n', b'\r\n'), b'\xef\xbb\xbf' + original):
                path.write_bytes(invalid)
                before = {p: p.read_bytes() for p in (root / 'docs').rglob('*') if p.is_file()}
                with self.assertRaisesRegex(ValueError, 'Codifica o terminatori'):
                    site.synchronize()
                self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_missing_srcset(self):
        with work_copy() as root:
            path = root / 'tools/templates/page-il-progetto.html'
            source = path.read_text(encoding='utf-8')
            path.write_text(source.replace('ritratto-michele-salvemini-960.webp 960w', 'inesistente.webp 960w'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Percorso mancante'):
                site.generate()

    def test_missing_idref(self):
        with work_copy() as root:
            path = root / 'tools/templates/header.html'
            source = path.read_text(encoding='utf-8')
            path.write_text(source.replace('aria-controls="menu-principale"', 'aria-controls="inesistente"'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Riferimento ID mancante'):
                site.generate()

    def test_missing_css_url(self):
        with work_copy() as root:
            path = root / 'docs/assets/css/components.css'
            source = path.read_text(encoding='utf-8')
            path.write_text(source.replace('../icons/chip.svg', '../icons/inesistente.svg'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Percorso mancante'):
                site.generate()

    def test_missing_social_image(self):
        with work_copy() as root:
            (root / 'docs/assets/images/social-preview.png').unlink()
            with self.assertRaisesRegex(ValueError, 'Percorso mancante'):
                site.generate()

    def test_language_and_menu_markup(self):
        for path, body in site.generate().items():
            if path.suffix != '.html':
                continue
            self.assertIn('class="menu-glyph" aria-hidden="true"', body)
            self.assertIn('class="payoff" lang="en"', body)
            self.assertIn('class="footer-descriptor" lang="en"', body)
        script = (site.DOCS / 'assets/js/navigation.js').read_text(encoding='utf-8')
        self.assertNotIn('pulsante.textContent', script)
        self.assertIn('glifo.textContent', script)

    def test_editorial_purpose(self):
        data = site.catalog()
        for resource in data['risorse']:
            self.assertNotEqual(resource['descrizione'], '; '.join(resource['argomenti']))
        body = site.generate()[site.DOCS / 'laboratori/index.html']
        self.assertIn('non sono destinate a essere utilizzate come prove di verifica sommativa', body)


if __name__ == '__main__':
    unittest.main()
