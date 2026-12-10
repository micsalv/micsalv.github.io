"""MS-05: controlli strutturali e HTTP locali, non test di rendering."""
import sys
import unittest
from pathlib import Path
from html.parser import HTMLParser
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import site_builder as site
from serve import Handler


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class ComplementaryTests(unittest.TestCase):
    def setUp(self):
        self.pages = site.generate()

    def page(self, slug):
        return self.pages[site.DOCS / slug / 'index.html']

    def test_didattica(self):
        text = self.page('didattica')
        self.assertIn('href="https://classroom.google.com/"', text)
        self.assertIn('href="/laboratori/"', text)
        self.assertIn('Biblioteca didattica', text)
        self.assertNotIn('Anteprima tecnica locale', text)

    def test_project(self):
        text = self.page('il-progetto')
        for label in ('La visione', 'La missione', 'Think.', 'Solve.', 'Create.', 'I principi didattici', 'Apprendere', 'Sperimentare', 'Creare', 'Conoscere'):
            self.assertIn(label, text)
        self.assertNotIn('sfondo rielaborato', text)
        self.assertIn('Ritratto fotografico del docente con sfondo rielaborato mediante strumenti di intelligenza artificiale.', self.page('informazioni-e-licenze'))
        portrait = next(a for t,a in Markup(text).tags if t == 'img' and 'ritratto-' in a.get('src',''))
        self.assertTrue(portrait['alt'])
        for candidate in portrait['srcset'].split(','):
            self.assertTrue((site.DOCS / candidate.strip().split()[0].lstrip('/')).is_file())

    def test_information_index(self):
        text = self.page('informazioni-e-licenze')
        parser = Markup(text)
        ids = {a['id'] for _,a in parser.tags if 'id' in a}
        anchors = {a['href'][1:] for t,a in parser.tags if t == 'a' and a.get('href','').startswith('#')}
        self.assertTrue(anchors <= ids)
        self.assertTrue({'identita','condizioni','licenze','diritti','privacy','riferimenti'} <= anchors)
        for label in ('MIT','CC BY-NC-ND 4.0','diritti riservati','salvemini-lab.portal.theme','indirizzi IP','GitHub General Privacy Statement'):
            self.assertIn(label, text)

    def test_local_assets(self):
        for slug in ('didattica','il-progetto','informazioni-e-licenze'):
            text = self.page(slug)
            tags = Markup(text).tags
            self.assertIn('/assets/css/complementary.css', [a.get('href') for t,a in tags if t == 'link'])
            self.assertFalse(any('style' in a or any(k.startswith('on') for k in a) for _,a in tags))
            self.assertTrue(all(a.get('src','').startswith('/assets/') for t,a in tags if t in ('img','script')))

    def test_http_and_404(self):
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(site.DOCS))) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                origin=f'http://127.0.0.1:{server.server_port}'
                for path in ('/didattica/','/il-progetto/','/informazioni-e-licenze/','/assets/css/complementary.css','/assets/images/ritratto-michele-salvemini-480.webp','/assets/images/ritratto-michele-salvemini-960.webp'):
                    with urlopen(origin+path,timeout=3) as response:
                        self.assertEqual(response.status,200)
                        response.read()
                with self.assertRaises(HTTPError) as err:
                    urlopen(origin+'/non/esiste/',timeout=3)
                with err.exception as response:
                    self.assertEqual(response.code, 404)
                    body = response.read().decode('utf-8')
                self.assertIn('Torna alla Home',body)
                self.assertIn('href="/laboratori/"',body)
                self.assertIn('href="/assets/css/complementary.css"',body)
            finally:
                server.shutdown()
                thread.join()
