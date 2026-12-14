"""Build the world map layer from Wikidata: data/world-<wall>.json.

    python3 tools/world.py bookshops|radio|communities|crafts [out]

The same file is in wall-of-bookshops, wall-of-radio and wall-of-communities; WALLS below holds what differs. The root classes are
looked up by their English label (so no Q-id is hard-coded), then every item that is an instance of one of them
or any subclass is taken. Items with no coordinates of their own take the point of the place they are in or
headquartered at. Wikidata is CC0. Runs weekly in GitHub Actions (.github/workflows/world-<wall>.yml).
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date

WALLS = {
    'bookshops': {
        'roots': ['bookstore', 'bookshop', 'independent bookstore', 'antiquarian bookshop', 'second-hand bookshop'],
        'min': 1000,
        'kinds': [('secondhand', r'second|used|antiquar|antikvar|bouquin|libreria antiquaria|old book|rare'), ('comics', r'comic|manga|bande'),
                  ('children', r'child|kinder|enfant|infantil|ragazzi'), ('cafe', r'caf[eé]|coffee|tea'), ('street', r'market|bazaar|stall|bouquiniste'),
                  ('specialist', r'poetry|travel|map|art|music|feminist|radical|religious|christian|islamic|catholic|university|academic|law|medical'),
                  ('independent', r'independent')],
        # shortcut: chains are dropped by name and by having a parent organisation; extend CHAINS when one slips through.
        'drop': r'barnes|waterstones|borders|books-a-million|kinokuniya|thalia|hugendubel|fnac|indigo|chapters|crossword|w ?h ?smith|blackwell|dymocks|mayersche|osiander|weltbild|libraccio|feltrinelli|mondadori|el ateneo|saraiva|bertrand|tsutaya|maruzen|junkudo|eslite|kyobo|times bookstores|mr bookseller|exclusive books|cna\b',
        'chain': True, 'other': 'bookshop',
    },
    'radio': {
        'roots': ['community radio', 'community radio station', 'campus radio', 'college radio', 'student radio', 'free radio'],
        'min': 300,
        'kinds': [('campus', r'campus|college|student|universit'), ('indigenous', r'indigenous|aboriginal|first nations|native|tribal'),
                  ('rural', r'rural|farm|village'), ('listener', r'free radio|listener|freies'), ('community', r'community')],
        'drop': r'^$',
        'chain': False, 'other': 'radio',
    },
    'communities': {
        # Labels not on Wikidata are skipped, so extra guesses cost nothing.
        'roots': ['Wikimedia chapter', 'Wikimedia user group', 'Wikimedia thematic organization', 'Wikimedia movement affiliate', 'Linux user group',
                  'free software organization', 'open-source software organization', 'open source organization', 'OpenStreetMap local chapter', 'open knowledge organization'],
        'min': 50,
        'kinds': [('usergroup', r'wikimedia.*user group|wikimedians|wikipedians'), ('thematic', r'thematic'), ('chapter', r'wikimedia|wikipedia'),
                  ('osm', r'openstreetmap|\bosm\b|mapping'), ('foss', r'linux|\bgnu\b|free software|open.source|foss|debian|python|mozilla'),
                  ('open', r'open (knowledge|data|access|science)|creative commons')],
        'drop': r'^$',
        'chain': False, 'other': 'community',
        # Most user groups have only a country: shortcut: they sit on the country's point; use P159/P131 when Wikidata adds them.
        'via': 'wdt:P276|wdt:P159|wdt:P131|wdt:P17',
    },
    'sacred': {
        # Labels not on Wikidata are skipped, so extra guesses cost nothing.
        'roots': ['monastic library', 'monastery library', 'abbey library', 'temple library', 'church library', 'cathedral library', 'chapter library',
                  'mosque library', 'parish library', 'theological library', 'religious library', 'seminary library', 'chained library', 'Jain bhandar', 'scripture library'],
        'min': 200,
        'kinds': [('monastery', r'monaster|abbey|abbaye|abtei|stift|kloster|priory|convent|lavra|gompa|gonpa|vihara|dzong|friary|mosteiro|klášter|klasztor'),
                  ('gurdwara', r'gurdwara|gurudwara|sikh'), ('mosque', r'mosque|masjid|madras|jami|\bcami|mezquita|islam|muslim|darul|dar al'),
                  ('synagogue', r'synagog|jewish|yeshiv|rabbin|hebrew|talmud'), ('seminary', r'seminar|theolog|divinity|bible college'),
                  ('temple', r'temple|\bmath\b|matha|mutt|mandir|bhandar|jain|hindu|buddhis|\bwat\b|pagoda|devasthan|peetham|pitha'),
                  ('church', r'church|cathedral|kirche|\bdom\b|chapter|capitol|parish|minster|basilica|diocese|église|iglesia|chiesa|kerk|christian')],
        'drop': r'^$',
        'chain': False, 'other': 'sacred',
        # also: any library that is part of, located in, or run by a place of worship, monastery or religious body
        'inside': ['place of worship', 'monastery', 'religious building', 'religious order', 'religious organization', 'religious institute', 'seminary', 'madrasa', 'matha'],
    },
    'makerspaces': {  # few are on Wikidata; tools/directories.py (hackerspaces.org, fablabs.io) and tools/osm.py add the rest
        'roots': ['hackerspace', 'makerspace', 'fab lab', 'Fab Lab', 'fablab', 'hacklab', 'community workshop', 'community laboratory', 'biohacker space', 'tinkering lab'],
        'min': 10,
        'kinds': [('fablab', r'fab ?lab|fablab|fabrication lab'), ('bio', r'\bbio|biohack|diybio|genspace|community laboratory'),
                  ('school', r'school|library|bibliot|universit|college|campus|tinker|student'), ('hackerspace', r'hack|chaos|\bccc\b|c-base')],
        'drop': r'^$',
        'chain': False, 'other': 'makerspace',
    },
    'crafts': {  # craft villages and towns; India's Geographical Indications registry is added by tools/gi.py
        'roots': ['craft village', 'handicraft village', 'artisan village', 'pottery village', 'weaving village', 'traditional craft village', 'craft town', 'craft centre'],
        'min': 20,
        'kinds': [('weaving', r'weav|silk|loom|textile|carpet|rug|shawl|sari|saree'), ('embroidery', r'embroider|batik|block print|dye|indigo|appliqu|quilt'),
                  ('pottery', r'potter|ceramic|porcelain|terracotta|clay|glass'), ('metal', r'metal|brass|bronze|silver|gold|copper|smith|blade|filigree'),
                  ('wood', r'wood|toy|lacquer|carv|bamboo|mask'), ('painting', r'paint|pattachitra'), ('instrument', r'violin|guitar|instrument|drum')],
        'drop': r'^$',
        'chain': False, 'other': 'craft',
    },
}
# Closed, or no longer a place you can visit, though Wikidata does not say so yet. Add a Q-id here to drop it.
CLOSED = set()

UA = {'User-Agent': 'servantsofknowledge-walls-data/1.0 (open data project)', 'Accept': 'application/sparql-results+json'}
LANGS = 'en,mul,fr,es,de,it,pt,ru,ja,zh,hi'


def sparql(query, tries=6):
    for attempt in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': query}).encode(), UA), timeout=120).read()
            return json.loads(body)['results']['bindings']
        except Exception as error:  # 429s and timeouts: back off
            print('retry', error, file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise SystemExit('Wikidata did not answer')


def qid(uri):
    return uri.rsplit('/', 1)[1]


def kind_of(text, kinds, other):
    return next((k for k, pattern in kinds if re.search(pattern, text or '', re.I)), other)


def rows_for(c, borrowed, via='wdt:P276|wdt:P159|wdt:P131'):
    """Instances of class c: with their own point, or (borrowed) the point of where they are located or headquartered."""
    where = '?a wdt:P625 ?coord .' if not borrowed else f'FILTER NOT EXISTS {{ ?a wdt:P625 [] }} ?a {via} ?p . ?p wdt:P625 ?coord .'  # f-string: {via} must be filled in
    return sparql(f'''SELECT ?a ?aLabel ?coord ?countryLabel (COUNT(?parent) AS ?parents) WHERE {{ ?a wdt:P31 wd:{c} . {where}
      FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }} OPTIONAL {{ ?a wdt:P749|wdt:P127 ?parent }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "{LANGS}". }} }} GROUP BY ?a ?aLabel ?coord ?countryLabel LIMIT 40000''', tries=3 if borrowed else 6)


def inside(labels):
    """Libraries (Q7075 and subclasses) that are part of, located in, or run by an instance of one of these classes, at their own point or the parent's."""
    vals = ' '.join(f'"{l}"@en' for l in labels)
    rows = []
    for b in sparql(f'SELECT DISTINCT ?r WHERE {{ VALUES ?l {{ {vals} }} ?r rdfs:label ?l ; wdt:P279 [] . }}'):
        try:  # one root at a time, so one timeout loses only that root
            rows += sparql(f'''SELECT ?a ?aLabel ?coord ?countryLabel ?pLabel WHERE {{ ?p wdt:P31/wdt:P279* wd:{qid(b['r']['value'])} .
              ?a wdt:P361|wdt:P276|wdt:P137|wdt:P127|wdt:P749 ?p . ?a wdt:P31/wdt:P279* wd:Q7075 .
              OPTIONAL {{ ?a wdt:P625 ?own }} OPTIONAL {{ ?p wdt:P625 ?at }} BIND(COALESCE(?own, ?at) AS ?coord) FILTER(BOUND(?coord))
              FILTER NOT EXISTS {{ ?a wdt:P576|wdt:P3999 [] }} OPTIONAL {{ ?a wdt:P17 ?country }}
              SERVICE wikibase:label {{ bd:serviceParam wikibase:language "{LANGS}". }} }} LIMIT 40000''', tries=3)
        except SystemExit:
            pass
        time.sleep(0.3)
    return rows


def keep(name, parents, cfg):
    return not (re.search(cfg['drop'], name, re.I) or (cfg['chain'] and parents))


def main(wall, out):
    cfg = WALLS[wall]
    labels = ' '.join(f'"{l}"@en' for l in cfg['roots'])
    roots = {qid(b['r']['value']) for b in sparql(f'SELECT DISTINCT ?r WHERE {{ VALUES ?l {{ {labels} }} ?r rdfs:label ?l ; wdt:P279 [] . }}')}
    assert roots, 'no root class found by label'
    values = ' '.join('wd:' + r for r in roots)
    classes = {qid(b['c']['value']): b.get('cLabel', {}).get('value', '') for b in sparql(
        f'SELECT DISTINCT ?c ?cLabel WHERE {{ VALUES ?r {{ {values} }} ?c wdt:P279* ?r . SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}')}
    print(len(roots), 'root classes', sorted(roots), len(classes), 'classes', file=sys.stderr)
    seen = {}
    for c, label in classes.items():
        try:
            got = rows_for(c, False) + rows_for(c, True, cfg.get('via', 'wdt:P276|wdt:P159|wdt:P131'))
        except SystemExit:  # one class timing out must not lose the rest
            continue
        for b in got:
            point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
            key = qid(b['a']['value'])
            name = b.get('aLabel', {}).get('value', key)
            if not point or key in seen or key in CLOSED or re.fullmatch(r'Q\d+', name) or not keep(name, int(b.get('parents', {}).get('value', 0)), cfg):
                continue
            seen[key] = [name, round(float(point[2]), 4), round(float(point[1]), 4), b.get('countryLabel', {}).get('value', ''), key,
                         kind_of(name + ' ' + label, cfg['kinds'], cfg['other'])]
        time.sleep(0.3)
    for b in inside(cfg.get('inside', [])):
        point = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
        key, name = qid(b['a']['value']), b.get('aLabel', {}).get('value', '')
        if point and key not in seen and key not in CLOSED and name and not re.fullmatch(r'Q\d+', name):
            seen[key] = [name, round(float(point[2]), 4), round(float(point[1]), 4), b.get('countryLabel', {}).get('value', ''), key,
                         kind_of(name + ' ' + b.get('pLabel', {}).get('value', ''), cfg['kinds'], cfg['other'])]
    assert len(seen) > cfg['min'], f'only {len(seen)} places: refusing to overwrite'
    json.dump({'source': 'Wikidata (CC0)', 'retrieved': date.today().isoformat(), 'count': len(seen), 'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind'],
               wall: sorted(seen.values())}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(seen), wall, 'from', len(classes), 'classes')


if __name__ == '__main__':
    if len(sys.argv) < 2:  # self-check of the offline parts
        b = WALLS['bookshops']
        assert kind_of('Librairie Bouquinerie', b['kinds'], 'bookshop') == 'secondhand' and kind_of('City Lights', b['kinds'], 'bookshop') == 'bookshop'
        assert not keep('Waterstones Piccadilly', 0, b) and not keep('Some Shop', 1, b) and keep('Shakespeare and Company', 0, b)
        assert kind_of('KILI aboriginal radio', WALLS['radio']['kinds'], 'radio') == 'indigenous' and keep('Anything', 3, WALLS['radio'])
        c = WALLS['communities']
        assert [kind_of(n, c['kinds'], 'community') for n in ('Odia Wikimedians User Group', 'Wikimedia Deutschland', 'OpenStreetMap France', 'Ilug Delhi linux user group', 'Hasgeek')] == ['usergroup', 'chapter', 'osm', 'foss', 'community']
        s = WALLS['sacred']
        assert [kind_of(n, s['kinds'], 'sacred') for n in ('Stiftsbibliothek Melk', 'Sikh Reference Library', 'Al-Azhar Library Al-Azhar Mosque', 'Ets Haim', 'Siddhanta Basadi Jain Math', 'Hereford Cathedral Library', 'Marsh')] == ['monastery', 'gurdwara', 'mosque', 'sacred', 'temple', 'church', 'sacred']
        assert kind_of('Bat Trang pottery village', WALLS['crafts']['kinds'], 'craft') == 'pottery'
        assert [kind_of(n, WALLS['makerspaces']['kinds'], 'makerspace') for n in ('Fab Lab Barcelona hackerspace', 'Chaos Computer Club', 'Genspace', 'Workbench')] == ['fablab', 'hackerspace', 'bio', 'makerspace']
        print('ok')
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'data/world-{sys.argv[1]}.json')
