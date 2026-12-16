"""Controlli automatizzati preliminari MS-01, senza servizi esterni."""
import copy
import sys
import tempfile
import unittest
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import catalog_model as model
import site_builder as site
from serve import Handler

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.data=model.catalog()
        self.allowed=model.load_json(model.ROOT/'tools/allowed-urls.json')
    def invalid(self,change):
        data=copy.deepcopy(self.data); change(data)
        with self.assertRaises((ValueError,TypeError,KeyError)):
            model.validate(data,self.allowed)
    def test_dat01(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.json'
            for bad in ('{','{"x":1,"x":2}','{"x":NaN}'):
                p.write_text(bad)
                with self.assertRaises(ValueError): model.load_json(p)
        self.assertEqual(len(model.validate(self.data,self.allowed)['risorse']),10)
    def test_dat02(self):
        self.invalid(lambda d:d['risorse'].append(d['risorse'][0]))
        self.invalid(lambda d:d['risorse'][0].update(id=''))
    def test_dat03(self):
        self.invalid(lambda d:d['risorse'][0].pop('titolo'))
        self.invalid(lambda d:d['risorse'][0].update(ordine=True))
        self.invalid(lambda d:d['risorse'][0].update(stato='altro'))
    def test_dat04(self): self.invalid(lambda d:d['risorse'][0].update(ambito='sconosciuto'))
    def test_dat05(self):
        for years in ([0],[6],['3'],[3,3],[True]):
            self.invalid(lambda d:d['risorse'][0].update(annualita=years))
        self.data['risorse'][0]['annualita']=[1,5]; model.validate(self.data,self.allowed)
    def test_dat06(self):
        for v in (-1,'45',True): self.invalid(lambda d:d['risorse'][0].update(durata={'minuti':v,'tipo':'massima'}))
        self.invalid(lambda d:d['risorse'][0].update(consistenza={'quantita':0,'unita':'carte'}))
    def test_dat07(self):
        for u in ('javascript:alert(1)','http://micsalv.github.io/convertitori-binari/','https://example.com/','https://micsalv.github.io/Convertitori-binari/'):
            self.invalid(lambda d:d['risorse'][0].update(url=u))
    def test_dat08(self): self.invalid(lambda d:d['relazioni'][0].update(destinazione='inesistente'))
    def test_dat09(self):
        self.invalid(lambda d:d['relazioni'][0].update(destinazione=d['relazioni'][0]['origine']))
        self.invalid(lambda d:d['relazioni'].append(dict(d['relazioni'][0],id='rel-999')))
    def test_dat10(self): self.invalid(lambda d:d['risorse'][0]['moduli'].append(d['risorse'][0]['moduli'][0]))
    def test_dat11(self):
        self.assertEqual([model.counts(self.data,'ambito',a['id']) for a in self.data['ambiti']],[2,1,3,2,2])
        self.assertEqual([model.counts(self.data,'tipologia',a['id']) for a in self.data['tipologie']],[1,8,1])
        self.assertEqual(sum(not r['annualita'] for r in self.data['risorse']),0)
        self.assertEqual([sum(year in r['annualita'] for r in self.data['risorse']) for year in range(1,6)], [3,4,5,2,1])
    def test_dat13_structural(self): self.invalid(lambda d:d['risorse'][0].update(licenza={'id':'ignota'}))
    def test_dat14_structural(self): self.invalid(lambda d:d['risorse'][0].update(ultimaVerificaUrl='2026-12-09'))

class SiteTests(unittest.TestCase):
    def test_dat12(self):
        self.assertEqual(site.synchronize(check=True),0)
        parser=site.Links(); parser.feed((site.DOCS/'laboratori/index.html').read_text())
        self.assertTrue({r['id'] for r in model.catalog()['risorse']} <= parser.ids)
    def test_mnt03(self): self.assertEqual(site.generate(),site.generate()); self.assertEqual(site.synchronize(check=True),0)
    def test_mnt04(self):
        before={p:p.read_bytes() for p in site.generate()}
        with patch.object(site,'catalog',side_effect=ValueError('fixture non valida')):
            with self.assertRaises(ValueError): site.synchronize()
        self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_mnt05(self):
        source='prima\n<!-- BEGIN GENERATED: HEADER -->\nvecchio\n<!-- END GENERATED: HEADER -->\ndopo'
        self.assertEqual(site.replace_blocks(source,{'HEADER':'nuovo'}),source.replace('vecchio','nuovo'))
        for bad in (source.replace('END GENERATED','END INVALID'),source+source,source.replace('END GENERATED: HEADER','END GENERATED: FOOTER')):
            with self.assertRaises(ValueError): site.replace_blocks(bad,{'HEADER':'nuovo'})
    def test_escape(self):
        data=model.catalog()
        data['risorse'][0]['titolo']='<script>alert(1)</script>'
        html=site.cards(data,'')
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',html)
        self.assertNotIn('<script>',html)
    def test_io_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            a,b=folder/'a.html',folder/'b.html'
            a.write_bytes(b'old-a'); b.write_bytes(b'old-b')
            original_replace=site.os.replace
            def fail_second(src,dest):
                if dest==b:
                    raise OSError('errore I/O simulato')
                return original_replace(src,dest)
            with patch.object(site,'ROOT',folder), patch.object(site,'RECOVERY',folder/'.sync-recovery'), patch.object(site,'generate',return_value={a:'new-a',b:'new-b'}), patch.object(site.os,'replace',side_effect=fail_second):
                with self.assertRaises(OSError): site.synchronize()
            self.assertEqual(a.read_bytes(),b'old-a')
            self.assertEqual(b.read_bytes(),b'old-b')
    def test_check_drift(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d); a=folder/'a.html'; a.write_bytes(b'old')
            with patch.object(site,'ROOT',folder), patch.object(site,'RECOVERY',folder/'.sync-recovery'), patch.object(site,'generate',return_value={a:'new'}):
                with self.assertRaises(ValueError): site.synchronize(check=True)
            self.assertEqual(a.read_bytes(),b'old')
    def test_exact_case(self):
        with self.assertRaises(ValueError): site.exact_path(Path('Assets/css/base.css'))
    def test_nav12_preliminary(self):
        tree=ET.parse(site.DOCS/'sitemap.xml'); self.assertEqual(len(tree.getroot()),5)
        origin, base, policy = site.configuration()
        expected = f'User-agent: *\nAllow: /\n\nSitemap: {origin}{base}/sitemap.xml\n' if policy == 'public' else f'User-agent: *\nDisallow: {base}/\n'
        self.assertEqual((site.DOCS/'robots.txt').read_text(), expected)
    def test_nav13(self):
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(site.DOCS))) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                url=f'http://127.0.0.1:{server.server_port}'
                for path in ('/','/laboratori/','/assets/css/base.css'):
                    with urlopen(url+path,timeout=3) as response: self.assertEqual(response.status,200)
                with self.assertRaises(HTTPError) as err: urlopen(url+'/didattica-informatica/inesistente/',timeout=3)
                with err.exception as response:
                    self.assertEqual(response.code, 404)
                    self.assertIn(b'href="/assets/css/base.css"', response.read())
            finally: server.shutdown();thread.join()

if __name__=='__main__': unittest.main()
