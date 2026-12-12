"""SALVEMINI / LAB — generazione deterministica e recupero MS-01."""
import os
import posixpath
import re
import tempfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from urllib.parse import urlsplit, unquote
from xml.sax.saxutils import escape as xml_escape
from catalog_model import ROOT, catalog, load_json, counts, require

PAGES = {'':'Home','laboratori':'Laboratori','didattica':'Didattica','il-progetto':'Il progetto','informazioni-e-licenze':'Informazioni e licenze'}
DESCRIPTIONS = {
    '': 'Esplora i laboratori interattivi e le risorse didattiche di Informatica del Prof. Michele Salvemini.',
    'laboratori': 'Esercitati con strumenti interattivi, escape room e flashcard di Informatica, organizzati per ambito, tipologia e annualità.',
    'didattica': 'Indicazioni per lo studio, Google Classroom e le risorse pubbliche di Informatica.',
    'il-progetto': 'Scopri il progetto didattico personale SALVEMINI / LAB, il suo autore e il metodo di apprendimento.',
    'informazioni-e-licenze': 'Identità del portale, condizioni di utilizzo, licenze, attribuzioni e privacy.',
    '404': 'La pagina richiesta non è disponibile. Torna alla Home o esplora i laboratori.',
}
DOCS = ROOT/'docs'
RECOVERY = ROOT/'.sync-recovery'
MARKER = re.compile(r'<!-- (BEGIN|END) GENERATED: ([A-Z-]+) -->')


def configuration():
    config = load_json(ROOT/'tools/site-config.json')
    origin, base = config['SITE_ORIGIN'], config['BASE_PATH']
    require(origin == 'https://micsalv.github.io', 'Origine non autorizzata')
    require(isinstance(base,str) and (not base or re.fullmatch(r'(?:/[a-z0-9-]+)+',base)), 'BASE_PATH non valido')
    policy = config.get('ROBOTS_POLICY')
    require(policy in ('preview', 'public'), 'ROBOTS_POLICY non valida')
    return origin, base, policy


def template(name, **values):
    return Template((ROOT/'tools/templates'/f'{name}.html').read_text(encoding='utf-8')).substitute(values).rstrip('\n')


def replace_blocks(source, blocks):
    matches = list(MARKER.finditer(source))
    require(source.count('BEGIN GENERATED:') == len(blocks) and source.count('END GENERATED:') == len(blocks), 'Marcatori mancanti o duplicati')
    require(len(matches) == 2*len(blocks), 'Marcatori non validi')
    found = set()
    replacements = []
    for begin,end in zip(matches[::2],matches[1::2]):
        key = begin[2]
        require(begin[1]=='BEGIN' and end[1]=='END' and end[2]==key and key in blocks and key not in found, 'Marcatori non accoppiati o duplicati')
        found.add(key)
        replacements.append((begin.end(),end.start(),'\n'+blocks[key]+'\n'))
    for start,end,value in reversed(replacements):
        source = source[:start]+value+source[end:]
    return source


def cards(data, base):
    lookup = {r['id']: r for r in data['risorse']}
    types = {t['id']: t['titolo'] for t in data['tipologie']}
    icons = {'escape-room': 'puzzle', 'flashcard': 'cards', 'strumento-interattivo': 'calculator'}
    result = []
    for area in data['ambiti']:
        members = sorted((r for r in lookup.values() if r['ambito'] == area['id']), key=lambda r: (r['ordine'], r['id']))
        if not members:
            continue
        result.append(f'<section class="catalog-group" id="ambito-{area["id"]}" data-group="{area["id"]}"><h2>{escape(area["titolo"])}</h2>')
        for r in members:
            years = ', '.join(map(str, r['annualita'])) or 'Non specificata'
            meta = []
            if r.get('consistenza'):
                c = r['consistenza']; meta.append(f'{c["quantita"]} {c["unita"]}')
            if r.get('durata'):
                d = r['durata']; meta.append(('Max ' if d['tipo'] == 'massima' else 'Circa ') + str(d['minuti']) + ' min')
            if r['annualita']:
                meta.append('Classi ' + years if len(r['annualita']) > 1 else 'Classe ' + years)
            if r['stato'] != 'attiva':
                meta.append('Sospesa')
            details = '<p><strong>Argomenti:</strong> ' + escape('; '.join(r['argomenti'])) + '</p><p><strong>Prerequisiti:</strong> ' + escape('; '.join(r['prerequisiti'])) + '</p><p><strong>Annualità:</strong> ' + escape(years) + '</p>'
            details += '<p><strong>Autore:</strong> ' + escape(r['autore']) + ' · <strong>Licenza:</strong> ' + escape(r['licenza']['id']) + '</p>'
            if r.get('moduli'):
                details += '<h4>Moduli</h4><ul>'
                for m in r['moduli']:
                    title = escape(m['titolo'])
                    if m.get('url') and r['stato'] == 'attiva':
                        title = f'<a href="{escape(m["url"], quote=True)}">{title}</a>'
                    details += '<li><strong>' + title + '</strong> — ' + escape(m['descrizione']) + '</li>'
                details += '</ul>'
            related = []
            for rel in data['relazioni']:
                target = rel['destinazione'] if rel['origine'] == r['id'] else rel['origine'] if rel['reciproca'] and rel['destinazione'] == r['id'] else None
                if target:
                    related.append(f'<li><a class="related-resource" href="{base}/laboratori/#{target}">{escape(lookup[target]["titolo"])}</a> — {escape(rel["motivazione"])}</li>')
            if related:
                details += '<h4>Risorse correlate</h4><ul>' + ''.join(related) + '</ul>'
            launch = f'<a class="button primary launch-resource" href="{escape(r["url"], quote=True)}" aria-label="Avvia attività: {escape(r["titolo"], quote=True)}">Avvia attività <span aria-hidden="true">↗</span></a>' if r['stato'] == 'attiva' else '<p class="launch-resource">Attività temporaneamente non disponibile.</p>'
            result.append(template('resource-card', **{k: escape(str(r[k]), quote=True) for k in ('id', 'ambito', 'tipologia', 'stato', 'titolo', 'descrizione', 'ordine')}, annualita=escape(','.join(map(str,r['annualita']))), details=details, launch=launch, type_label=escape(types[r['tipologia']]), icon=icons.get(r['tipologia'], 'browser'), meta=escape(' · '.join(meta))))
        result.append('</section>')
    return '\n'.join(result)


def catalog_controls(data):
    result = ['<div id="catalog-controls" hidden><p id="explore-label"><strong>Esplora per</strong></p><div class="catalog-modes" role="group" aria-labelledby="explore-label">']
    for key, label in [('ambito', 'Ambiti'), ('tipo', 'Tipologie'), ('anno', 'Annualità')]:
        result.append(f'<button class="secondary" type="button" data-mode="{key}" aria-pressed="{str(key == "ambito").lower()}">{label}</button>')
    result.append('</div><label for="catalog-filter" class="catalog-label">Seleziona categoria</label><select id="catalog-filter"></select></div>')
    result.append(f'<div class="catalog-status"><p id="catalog-count" role="status" aria-live="polite">{len(data["risorse"])} risorse nel catalogo</p><button id="catalog-reset" type="button" class="secondary" hidden>Ripristina</button></div><p id="catalog-message" role="status" hidden></p>')
    # Metadata from the same validated catalog, no fetch or duplicated resource cards.
    result.append('<div id="catalog-options" hidden>')
    for mode, field in [('ambito', 'ambiti'), ('tipo', 'tipologie')]:
        for item in data[field]:
            result.append(f'<span data-mode="{mode}" data-value="{escape(item["id"], quote=True)}">{escape(item["titolo"])}</span>')
    result.append('</div>')
    return '\n'.join(result)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.idrefs = []
        self.social_images = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href', 'src') and value:
                self.links.append(value)
            if key == 'srcset':
                # Il portale usa percorsi locali e descrittori w/x, non data URI.
                for candidate in (value or '').split(','):
                    parts = candidate.split()
                    require(len(parts) in (1, 2), 'Candidato srcset non valido')
                    require(len(parts) == 1 or re.fullmatch(r'(?:[1-9][0-9]*w|(?:[0-9]+(?:\.[0-9]+)?)x)', parts[1]), 'Descrittore srcset non valido')
                    require(not urlsplit(parts[0]).scheme and not urlsplit(parts[0]).netloc, 'srcset esterno non consentito')
                    self.links.append(parts[0])
            if key in ('aria-labelledby', 'aria-controls', 'aria-describedby', 'for'):
                self.idrefs.extend((value or '').split())
            if key == 'id':
                require(value not in self.ids, f'ID HTML duplicato: {value}')
                self.ids.add(value)
        fields = dict(attrs)
        if tag == 'meta' and fields.get('property') == 'og:image':
            self.social_images.append(fields.get('content', ''))


def exact_path(path):
    current=DOCS
    for part in path.parts:
        require(part not in ('..','.'), 'Percorso non ammesso')
        require(current.is_dir() and part in {p.name for p in current.iterdir()}, f'Percorso mancante o maiuscole errate: {path}')
        current=current/part
    return current


def validate_output(outputs, base, origin):
    parsed={}
    for path,body in outputs.items():
        if path.suffix=='.html':
            parser=Links(); parser.feed(body); parser.close(); parsed[path]=parser
    for path,parser in parsed.items():
        for ident in parser.idrefs:
            require(ident in parser.ids, f'Riferimento ID mancante: {path.name}: {ident}')
        for image in parser.social_images:
            require(image.startswith(origin + base + '/'), f'Immagine social non locale: {image}')
            parser.links.append(image[len(origin):])
        for link in parser.links:
            url=urlsplit(link)
            if url.scheme or url.netloc:
                require(url.scheme=='https' and bool(url.netloc),'Schema esterno non consentito'); continue
            if not url.path:
                target=path
            else:
                require(url.path.startswith(base+'/'),f'Percorso non conforme: {link}')
                relative=unquote(url.path[len(base):]).lstrip('/')
                target=DOCS/relative
                if url.path.endswith('/'): target=target/'index.html'
                exact_path(target.relative_to(DOCS))
                require(target.is_file(),f'File mancante: {target}')
            if url.fragment and target in parsed:
                require(unquote(url.fragment) in parsed[target].ids,f'Ancora mancante: {link}')
    validate_css_urls(base)


def validate_css_urls(base):
    # Controllo dei riferimenti url() nella sintassi CSS adottata dal portale.
    pattern = re.compile(r"url\(\s*(?:'([^']*)'|\"([^\"]*)\"|([^)'\"\s]+))\s*\)", re.IGNORECASE)
    for path in sorted((DOCS / 'assets/css').glob('*.css')):
        source = path.read_text(encoding='utf-8')
        source = re.sub(r'/\*.*?\*/', '', source, flags=re.DOTALL)
        matches = list(pattern.finditer(source))
        require(len(matches) == len(re.findall(r'url\(', source, re.IGNORECASE)), f'url() CSS non riconosciuto: {path.name}')
        for match in matches:
            link = next(value for value in match.groups() if value is not None)
            url = urlsplit(link)
            require(not url.scheme and not url.netloc and bool(url.path), f'Risorsa CSS non locale: {link}')
            if url.path.startswith('/'):
                require(url.path.startswith(base + '/'), f'Percorso CSS non conforme: {link}')
                relative = unquote(url.path[len(base):]).lstrip('/')
            else:
                relative = posixpath.normpath((path.parent.relative_to(DOCS).as_posix() + '/' + unquote(url.path)))
            require(not relative.startswith('../') and not relative.startswith('/'), f'Percorso CSS esterno a docs: {link}')
            require(exact_path(Path(relative)).is_file(), f'Risorsa CSS mancante: {link}')


def home_tiles(data, base):
    area_info = {'fondamenti':('chip','Architettura e sistemi operativi'), 'sistemi-di-numerazione':('numbers','Rappresentazione e conversioni'), 'c':('code','Sequenza, selezione e operatori'), 'cpp':('code','Selezione, procedure e funzioni'), 'html-css':('browser','Struttura, forma e stile')}
    type_info = {'strumento-interattivo':('calculator','Strumenti interattivi','Comprendi e verifica'), 'escape-room':('puzzle','Escape room','Risolvi gli enigmi'), 'flashcard':('cards','Flashcard','Ripassa e consolida')}
    result = ['<section class="container home-section" aria-labelledby="ambiti"><h2 id="ambiti">Che cosa vuoi approfondire?</h2><div class="tile-grid">']
    for area in data['ambiti']:
        ident = area['id']; n = counts(data,'ambito',ident)
        if not n: continue
        icon, description = area_info.get(ident,('browser',''))
        count_label = f'{n} risorsa' if n == 1 else f'{n} risorse'
        result.append(f'<a class="tile area-tile" href="{base}/laboratori/?ambito={ident}#ambito-{ident}"><span class="icon icon-{icon}" aria-hidden="true"></span><h3>{escape(area["titolo"])}</h3><p>{escape(description)}</p><span class="text-action">{count_label} · Esplora <span aria-hidden="true">→</span></span></a>')
    result.append('</div></section><section class="container home-section" aria-labelledby="tipologie"><h2 id="tipologie">Imparare attraverso la pratica</h2><div class="tile-grid">')
    for tipo in data['tipologie']:
        ident = tipo['id']
        if not counts(data,'tipologia',ident): continue
        icon,title,description = type_info.get(ident,('browser',tipo['titolo'],''))
        result.append(f'<a class="tile type-tile" href="{base}/laboratori/?tipo={ident}"><span class="icon icon-{icon}" aria-hidden="true"></span><div><h3>{escape(title)}</h3><p>{escape(description)}</p></div><span class="text-action" aria-hidden="true">→</span></a>')
    result.append('</div></section>')
    return '\n'.join(result)


def generate():
    data = catalog(); origin, base, policy = configuration(); outputs = {}
    for slug,title in [*PAGES.items(),('404','Pagina non trovata')]:
        path=DOCS/('404.html' if slug=='404' else f'{slug}/index.html' if slug else 'index.html')
        nav=' '.join(f'<a href="{base}/{s+"/" if s else ""}"'+(' aria-current="page"' if slug==s else '')+f'>{escape(t)}</a>' for s,t in PAGES.items() if s!='informazioni-e-licenze')
        head = ["""<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">""",
                f'<script src="{base}/assets/js/theme-init.js"></script>']
        head += [f'<link rel="stylesheet" href="{base}/assets/css/{name}.css">' for name in ('tokens','base','layout','components','style')]
        head += [f'<link rel="icon" href="{base}/assets/favicon/favicon.svg" type="image/svg+xml">',
                 f'<script defer src="{base}/assets/js/theme.js"></script>', f'<script defer src="{base}/assets/js/navigation.js"></script>']
        if slug == 'laboratori':
            head += [f'<link rel="stylesheet" href="{base}/assets/css/catalog.css">', f'<script defer src="{base}/assets/js/catalog.js"></script>', f'<script defer src="{base}/assets/js/filters.js"></script>']
        if slug in ('didattica', 'il-progetto', 'informazioni-e-licenze', '404'):
            head.append(f'<link rel="stylesheet" href="{base}/assets/css/complementary.css">')
        description = escape(DESCRIPTIONS[slug], quote=True)
        head.append(f'<meta name="description" content="{description}">')
        if slug != '404':
            canonical = f'{origin}{base}/{slug+"/" if slug else ""}'
            head.extend([
                f'<link rel="canonical" href="{canonical}">',
                f'<meta property="og:title" content="{escape(title, quote=True)} — SALVEMINI / LAB">',
                f'<meta property="og:description" content="{description}">',
                '<meta property="og:type" content="website">',
                f'<meta property="og:url" content="{canonical}">',
                f'<meta property="og:image" content="{origin}{base}/assets/images/social-preview.png">',
                '<meta property="og:image:alt" content="SALVEMINI / LAB — Computer Science Education">',
                '<meta property="og:image:width" content="1280">',
                '<meta property="og:image:height" content="640">',
            ])
        else:
            head.append('<meta name="robots" content="noindex">')
        blocks = {'HEAD':'\n'.join(head), 'HEADER':template('header',home=base+'/',base=base,navigation=nav), 'FOOTER':template('footer',home=base+'/',base=base,info=base+'/informazioni-e-licenze/',navigation=nav)}
        if not slug:
            blocks['HOME-INTRO'] = template('home-intro', base=base)
            blocks['CATALOG-COUNTS'] = home_tiles(data,base)
            blocks['HOME-METHOD'] = template('home-method', base=base)
        if slug == 'laboratori':
            blocks['CATALOG-CONTROLS'] = catalog_controls(data)
            blocks['CATALOG'] = cards(data, base)
        if slug in ('didattica', 'il-progetto', 'informazioni-e-licenze', '404'):
            blocks['PAGE-CONTENT'] = template('page-' + slug, base=base)
        # Lettura rigorosa: non normalizzare silenziosamente i contenuti editoriali.
        original=path.read_bytes().decode('utf-8'); require(not original.startswith('\ufeff') and '\r' not in original, f'Codifica o terminatori non conformi: {path}')
        outputs[path]=replace_blocks(original,blocks)
    outputs[DOCS/'sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{xml_escape(origin+base+"/"+(s+"/" if s else ""))}</loc></url>\n' for s in PAGES)+'</urlset>\n'
    if policy == 'public':
        robots = f'User-agent: *\nAllow: /\n\nSitemap: {origin}{base}/sitemap.xml\n'
    else:
        robots = f'User-agent: *\nDisallow: {base}/\n'
    outputs[DOCS/'robots.txt'] = robots
    validate_output(outputs, base, origin)
    return outputs


def synchronize(check=False):
    require(not RECOVERY.exists(),'Recupero pendente: consultare .sync-recovery prima di proseguire')
    outputs=generate()
    changed={p:s.encode('utf-8') for p,s in outputs.items() if not p.exists() or p.read_bytes()!=s.encode('utf-8')}
    if check:
        require(not changed,'Divergenze: '+', '.join(str(p.relative_to(ROOT)) for p in changed)); return 0
    if not changed: return 0
    RECOVERY.mkdir()
    staged={}; backups={}; written=[]
    try:
        for index,(path,body) in enumerate(changed.items()):
            backup=RECOVERY/f'{index}.bak'
            if path.exists(): backup.write_bytes(path.read_bytes()); backups[path]=backup
            else: backups[path]=None
            with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.sync-',suffix='.tmp',delete=False) as handle:
                staged[path]=Path(handle.name); handle.write(body)
        (RECOVERY/'manifest.txt').write_text('\n'.join(f'{p.relative_to(ROOT)} | {b.name if b else "NUOVO"}' for p,b in backups.items()),encoding='utf-8')
        for path,temp in staged.items():
            os.replace(temp,path); written.append(path)
    except BaseException:
        # Recupero best effort; conservare i backup se il ripristino fallisce.
        restored=True
        for path in reversed(written):
            try:
                backup=backups[path]
                if backup is None: path.unlink()
                else: path.write_bytes(backup.read_bytes())
            except OSError: restored=False
        if restored:
            import shutil
            shutil.rmtree(RECOVERY)
        raise
    finally:
        for temp in staged.values(): temp.unlink(missing_ok=True)
    import shutil
    shutil.rmtree(RECOVERY)
    return len(changed)
