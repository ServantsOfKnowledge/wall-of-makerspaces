"""Scout OpenStreetMap for places Wikidata and the wall do not have yet. Writes data/osm-<wall>.json.

    python3 tools/osm.py bookshops|radio|communities|sacred|makerspaces [out]

Same file in wall-of-bookshops, wall-of-radio and wall-of-communities; WALLS below holds what differs. A named OSM place joins the
world layer unless a Wikidata or wall place already sits within 150 m, or one with the same name within 2 km,
or the OSM object links to a Wikidata item already on the map. Chains (anything with a brand tag) are left out
of the bookshops. Country is filled later by tools/places.py. Runs weekly in GitHub Actions after the Wikidata
refresh. OpenStreetMap data is ODbL: the page credits it.
"""
import json, math, re, sys, time, urllib.parse, urllib.request
from datetime import date

WORLD_SACRED = [('monastery', r'monaster|abbey|abbaye|abtei|stift|kloster|priory|convent|lavra|gompa|gonpa|vihara|dzong|friary|mosteiro|klášter|klasztor'),
    ('gurdwara', r'gurdwara|gurudwara|sikh'), ('mosque', r'mosque|masjid|madras|jami|\bcami|mezquita|islam|muslim|darul|dar al'),
    ('synagogue', r'synagog|jewish|yeshiv|rabbin|hebrew|talmud'), ('seminary', r'seminar|theolog|divinity|bible college'),
    ('temple', r'temple|\bmath\b|matha|mutt|mandir|bhandar|jain|hindu|buddhis|\bwat\b|pagoda|devasthan|peetham|pitha'),
    ('church', r'church|cathedral|kirche|\bdom\b|chapter|capitol|parish|minster|basilica|diocese|église|iglesia|chiesa|kerk|christian')]  # same as in world.py
WALLS = {
    'bookshops': {'filter': 'nwr["shop"="books"]["name"]', 'min': 5000, 'other': 'bookshop',
                  'kinds': [('comics', r'comic|manga|bande dessin|fumett'), ('children', r'child|kinder|enfant|infantil|ragazzi|kids'),
                            ('cafe', r'caf[eé]|coffee|\btea\b'), ('specialist', r'poetry|travel|map|feminist|radical|christian|islamic|catholic|bible|gospel|law book|medical|art book'),
                            ('secondhand', r'second|used|antiquar|antikvar|bouquin|old book|rare book|book exchange')]},
    'radio': {'filter': 'nwr["amenity"="studio"]["studio"="radio"]["name"]', 'min': 20, 'other': 'radio',
              'keep': r'community|comunit|communaut|gemeinschaft|campus|college|universit|student|free radio|freies radio|radio libre|radio popular|r[aá]dio comunit|kisan|vani|dhwani|awaaz|aboriginal|indigen|first nations',
              'kinds': [('campus', r'campus|college|universit|student'), ('indigenous', r'aboriginal|indigen|first nations|native|tribal'),
                        ('rural', r'kisan|krishi|rural|village|farm'), ('listener', r'free radio|freies|libre'), ('community', r'.')]},
    # offices and clubs named for an open-knowledge project; hackerspaces belong to the makerspaces wall
    'communities': {'filter': 'nwr["name"~"wikimedia|wikipedia|openstreetmap|linux|free software|open source|foss|mozilla|creative commons|open knowledge",i][~"^(office|club)$"~"."]', 'min': 3, 'other': 'community',
                    'kinds': [('usergroup', r'wikimedia.*user group|wikimedians'), ('chapter', r'wikimedia|wikipedia'), ('osm', r'openstreetmap'),
                              ('foss', r'linux|free software|open source|foss|mozilla'), ('open', r'creative commons|open knowledge')]},
    'sacred': {'filter': 'nwr["amenity"="library"]["religion"]["name"]', 'min': 10, 'other': 'sacred', 'kinds': WORLD_SACRED},
    # leisure=hackerspace covers hackerspaces, makerspaces and fab labs; the hackerspace=* subtag (makerspace, fablab, ...) helps sort them
    'makerspaces': {'filter': 'nwr["leisure"="hackerspace"]["name"]', 'min': 200, 'other': 'makerspace', 'kinds': [('fablab', r'fab ?lab|fablab|fabrication lab'), ('bio', r'\bbio|biohack|diybio|genspace|wetlab'), ('school', r'school|library|bibliot|universit|college|campus|tinker|student|vidyalaya'), ('hackerspace', r'hack|chaos|\bccc\b|c-base')]},
}
UA = {'User-Agent': 'servantsofknowledge-walls-data/1.0 (open data project)'}
SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
CELL = 0.02  # about 2 km: grid for the near-by checks
BUDGET = 75 * 60  # seconds: past this, boxes not yet asked are listed as skipped, so the step always writes a file


def kind_of(text, kinds, other):
    return next((k for k, pattern in kinds if re.search(pattern, text, re.I)), other)


def norm(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def km(a, b, c, d):
    return math.hypot((c - a) * 111, (d - b) * 111 * math.cos(math.radians(a)))


def ask(q, timeout):
    for attempt in range(len(SERVERS)):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(SERVERS[attempt], urllib.parse.urlencode({'data': q}).encode(), UA), timeout=timeout).read())['elements']
        except Exception as error:  # 429, 504 and timeouts are common: try the next server
            print('retry', SERVERS[attempt], error, file=sys.stderr)
            time.sleep(20)
    return None


def fetch(flt):
    """The whole world in one query; if no server answers, 20x30 degree boxes until the time budget runs out."""
    start, skipped = time.time(), []
    got = ask(f'[out:json][timeout:1500][maxsize:2000000000];{flt};out center tags;', 1600)
    if got is not None:
        return got, skipped
    got = []
    for s in range(-60, 80, 20):
        for w in range(-180, 180, 30):
            part = ask(f'[out:json][timeout:600];{flt}({s},{w},{s + 20},{w + 30});out center tags;', 700) if time.time() - start < BUDGET else None
            if part is None:
                skipped.append([s, w, s + 20, w + 30])
            got += part or []
    return got, skipped


def grid(points):
    g = {}
    for p in points:
        g.setdefault((int(p[1] // CELL), int(p[2] // CELL)), []).append(p)
    return g


def near(g, lat, lon):
    i, j = int(lat // CELL), int(lon // CELL)
    return [p for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) for p in g.get((a, b), [])]


def scout(elements, known, onmap, cfg):
    """known: [name, lat, lon, ...] rows already on the map; returns new rows in the world-layer column order."""
    g, rows, seen = grid(known), [], set()
    for el in elements:
        t = el.get('tags', {})
        lat, lon = (el['lat'], el['lon']) if 'lat' in el else (el.get('center', {}).get('lat'), el.get('center', {}).get('lon'))
        name = (t.get('name:en') or t.get('name', '')).strip()
        oid = f"osm/{el['type']}/{el['id']}"
        text = ' '.join([name, t.get('operator', ''), t.get('description', ''), t.get('religion', ''), t.get('denomination', ''), t.get('hackerspace', ''), 'second hand' if t.get('second_hand') in ('yes', 'only') else ''])
        if lat is None or not name or oid in seen or t.get('wikidata') in onmap or t.get('brand') or t.get('brand:wikidata'):
            continue
        if cfg.get('keep') and not re.search(cfg['keep'], text, re.I):
            continue
        if any(km(lat, lon, p[1], p[2]) < 0.15 or (norm(p[0]) == norm(name) and km(lat, lon, p[1], p[2]) < 2) for p in near(g, lat, lon)):
            continue
        row = [name, round(lat, 4), round(lon, 4), '', oid, kind_of(text, cfg['kinds'], cfg['other']), t.get('addr:city', ''), '', '', t.get('website') or t.get('contact:website', '')]
        rows.append(row); seen.add(oid)
        g.setdefault((int(lat // CELL), int(lon // CELL)), []).append(row)  # so an OSM node and way for the same place count once
    return rows


def main(wall, out):
    cfg = WALLS[wall]
    try:
        world = json.load(open(f'data/world-{wall}.json'))[wall]
    except (OSError, KeyError):
        world = []
    hand = json.load(open(f'data/{wall}.json'))[wall]
    try:  # a wall's extra directory layer (makerspaces: hackerspaces.org and fablabs.io) counts as already on the map
        world += json.load(open(f'data/directories-{wall}.json'))[wall]
    except (OSError, KeyError):
        pass
    known = [r[:3] for r in world] + [[a['name'], a['lat'], a['lon']] for a in hand if a.get('lat') is not None]
    onmap = {r[4] for r in world} | {a['wikidata'] for a in hand if a.get('wikidata')}
    elements, skipped = fetch(cfg['filter'])
    rows = scout(elements, known, onmap, cfg)
    print(len(elements), 'OSM elements,', len(rows), 'new,', len(skipped), 'boxes skipped', skipped, file=sys.stderr)
    assert len(rows) >= cfg['min'], f'only {len(rows)} new OSM places: refusing to overwrite'
    json.dump({'source': 'OpenStreetMap contributors (ODbL)', 'link': 'https://www.openstreetmap.org/copyright', 'retrieved': date.today().isoformat(), 'count': len(rows), 'skipped': skipped,
               'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind', 'city', 'state', 'image', 'url'], wall: sorted(rows)},
              open(out, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    if len(sys.argv) < 2:  # self-check: a duplicate is dropped, a chain is dropped, a new one is kept with its kind
        known = [['Blossom Book House', 12.975, 77.604]]
        els = [{'type': 'way', 'id': 1, 'center': {'lat': 12.9751, 'lon': 77.6041}, 'tags': {'name': 'Blossoms'}},
               {'type': 'node', 'id': 2, 'lat': 12.96, 'lon': 77.52, 'tags': {'name': 'Old Book Corner', 'second_hand': 'only'}},
               {'type': 'node', 'id': 3, 'lat': 12.96, 'lon': 77.52, 'tags': {'name': 'Old Book Corner'}},
               {'type': 'node', 'id': 4, 'lat': 1, 'lon': 1, 'tags': {'name': 'Crossword', 'brand': 'Crossword'}}]
        got = scout(els, known, set(), WALLS['bookshops'])
        assert [(r[4], r[5]) for r in got] == [('osm/node/2', 'secondhand')], got
        r = scout([{'type': 'node', 'id': 5, 'lat': 1, 'lon': 1, 'tags': {'name': 'Radio Mirchi'}}, {'type': 'node', 'id': 6, 'lat': 2, 'lon': 2, 'tags': {'name': 'Campus Radio 90.4'}}], [], set(), WALLS['radio'])
        assert [(x[4], x[5]) for x in r] == [('osm/node/6', 'campus')], r
        r = scout([{'type': 'node', 'id': 7, 'lat': 3, 'lon': 3, 'tags': {'name': 'Bangalore Makerspace', 'hackerspace': 'fablab'}}], [], set(), WALLS['makerspaces'])
        assert [x[5] for x in r] == ['fablab'], r
        print('ok')
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'data/osm-{sys.argv[1]}.json')
