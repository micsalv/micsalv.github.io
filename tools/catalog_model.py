"""Autore: progetto SALVEMINI / LAB; obiettivo: validazione catalogo MS-01."""
import json
import re
from urllib.parse import urlsplit
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'docs/assets/data/catalog.json'


def load_json(path):
    def unique_pairs(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f'Chiave JSON duplicata: {key}')
            data[key] = value
        return data
    def reject_constant(value):
        raise ValueError(f'Costante JSON non valida: {value}')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), 'Oggetto richiesto')
    require(set(required) <= obj.keys() <= set(required) | set(optional),
            f'Campi mancanti o non ammessi: {list(obj)}')


def string(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return string(value) and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value) is not None


def indexed(items):
    require(isinstance(items, list), 'Elenco richiesto')
    result = {}
    for item in items:
        require(isinstance(item, dict) and identifier(item.get('id')), 'ID non valido')
        require(item['id'] not in result, f'ID duplicato: {item["id"]}')
        result[item['id']] = item
    return result


def allowed_url(value, allowed):
    if not string(value) or value not in allowed:
        return False
    parsed = urlsplit(value)
    return (parsed.scheme == 'https' and parsed.netloc == 'micsalv.github.io'
            and not parsed.query and not parsed.fragment
            and re.fullmatch(r'/(?:[a-z0-9-]+/)+', parsed.path) is not None)


def validate(data, allowed):
    fields(data, ['metadati','ambiti','tipologie','risorse','relazioni'])
    fields(data['metadati'], ['versioneSchema'])
    require(data['metadati']['versioneSchema'] == '1.0', 'Versione schema non supportata')
    categories = [indexed(data[name]) for name in ('ambiti','tipologie')]
    for collection in categories:
        for item in collection.values():
            fields(item, ['id','titolo'])
            require(string(item['titolo']), 'Titolo categoria non valido')
    resources = indexed(data['risorse'])
    for item in resources.values():
        fields(item, ['id','ordine','stato','titolo','descrizione','ambito','tipologia',
                      'argomenti','annualita','prerequisiti','autore','licenza','url'],
                     ['durata','consistenza','versione','moduli'])
        for key in ('titolo','descrizione','autore','ambito','tipologia','stato','url'):
            require(string(item[key]), f'{item["id"]}: {key} non valido')
        require(type(item['ordine']) is int and item['ordine'] >= 0, 'Ordine non valido')
        require(item['stato'] in ('attiva','sospesa'), 'Stato non valido')
        require(item['ambito'] in categories[0] and item['tipologia'] in categories[1], 'Categoria sconosciuta')
        for key in ('argomenti','prerequisiti'):
            require(isinstance(item[key], list) and all(map(string,item[key])), f'{key} non valido')
        years = item['annualita']
        require(isinstance(years,list) and all(type(y) is int and 1 <= y <= 5 for y in years)
                and len(set(years)) == len(years), 'Annualità non valide')
        require(allowed_url(item['url'], allowed), 'URL non autorizzato')
        fields(item['licenza'], ['id'])
        require(item['licenza']['id'] in ('MIT','CC-BY-NC-ND-4.0'), 'Licenza non ammessa')
        if 'versione' in item:
            require(string(item['versione']), 'Versione non valida')
        for key, number, unit, units in [('durata','minuti','tipo',('massima','stimata')),
                                          ('consistenza','quantita','unita',('moduli','enigmi','carte'))]:
            value = item.get(key)
            if value is not None:
                fields(value, [number,unit])
                require(type(value[number]) is int and value[number] > 0 and value[unit] in units, f'{key} non valida')
        for module in indexed(item.get('moduli',[])).values():
            fields(module, ['id','titolo','descrizione'], ['url'])
            require(string(module['titolo']) and string(module['descrizione']), 'Modulo non valido')
            if 'url' in module:
                require(allowed_url(module['url'], allowed), 'URL modulo non autorizzato')
    seen = set()
    for relation in indexed(data['relazioni']).values():
        fields(relation,['id','origine','destinazione','tipo','reciproca','motivazione'])
        a,b = relation['origine'], relation['destinazione']
        require(identifier(a) and identifier(b) and a in resources and b in resources and a != b, 'Relazione non valida')
        require(type(relation['reciproca']) is bool and string(relation['motivazione']) and relation['tipo'] in ('complementarita','approfondimento','progressione'), 'Metadati relazione non validi')
        edges = {(a,b),(b,a)} if relation['reciproca'] else {(a,b)}
        require(not seen.intersection(edges), 'Relazione duplicata')
        seen.update(edges)
    return data


def catalog():
    return validate(load_json(CATALOG), load_json(ROOT/'tools/allowed-urls.json'))


def counts(data, field, value):
    return sum(r[field] == value for r in data['risorse'])
