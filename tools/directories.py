"""Add the active spaces listed on hackerspaces.org and fablabs.io that Wikidata and the wall lack, and India's Atal Tinkering Labs. Writes data/directories-<wall>.json.

    python3 tools/directories.py makerspaces [out]

Rows have the world-layer columns; their id is hackerspaces/<wiki page> or fablabs/<slug>, so the page links back to
the listing. A space already on the map (within 150 m, or the same name within 2 km) is left out, using the same
check as tools/osm.py, which runs next and in turn skips these. Country is filled later by tools/places.py.
Atal Tinkering Labs: the school list Atal Innovation Mission (NITI Aayog) publishes as a PDF (needs pdftotext, from
poppler-utils). It gives no coordinates, so each lab sits near the middle of its district (Wikidata), spread a few km
so that labs in one district do not stack; ids are atl/<ATL UID>. They are not checked against the other layers.
Runs weekly in GitHub Actions; none of these sites is reachable from every machine.
"""
import hashlib, json, re, subprocess, sys, time, urllib.parse, urllib.request
from datetime import date

import osm  # tools/osm.py: kinds, the near-by check and the row layout
from world import sparql  # tools/world.py

UA = {'User-Agent': 'servantsofknowledge-walls-data/1.0 (open data project)'}
HS_APIS = ['https://wiki.hackerspaces.org/w/api.php', 'https://wiki.hackerspaces.org/api.php']
FABLABS = 'https://api.fablabs.io/0/labs.json'
GONE = r'closed|defunct|suspend|inactive|dead|planned'
ATL_PDF = 'https://www.aim.gov.in/pdf/OperationalATLsInIndia.pdf'
# shortcut: rows whose UDISE code or ATL UID wraps onto another line are skipped (about 350 of 10,000 in the 2022 list); parse those too if the list grows
ATL_ROW = re.compile(r'^\s*(\d{1,5})\s+(.*?)\s+([0-9a-fA-F]{5,9})\s+(\d{11})\s+([A-Z][a-z]{2}-\d{2})\s*(.*?)\s*$')
SMALL = {'AND', 'OF', 'THE', 'FOR', 'IN', 'AT', 'BY'}


def get(url, tries=3):
    for attempt in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read())
        except Exception as error:
            print('retry', url[:90], error, file=sys.stderr)
            time.sleep(15 * (attempt + 1))
    return None


def first(v):
    """First value of a Semantic MediaWiki printout: a page ({'fulltext': ...}), a point ({'lat', 'lon'}) or plain text."""
    v = v[0] if isinstance(v, list) and v else v
    return v.get('fulltext', v) if isinstance(v, dict) and 'lat' not in v else v


def point(v):
    v = first(v)
    if isinstance(v, dict):
        return v.get('lat'), v.get('lon')
    m = re.match(r'\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)', str(v or ''))
    return (float(m[1]), float(m[2])) if m else (None, None)


def ask(api, cond):
    out, offset = {}, 0
    while offset is not None:
        q = f'{cond}|?Location|?Coordinates|?City|?Website|?Hackerspace status|limit=500|offset={offset}'
        got = get(f'{api}?' + urllib.parse.urlencode({'action': 'ask', 'format': 'json', 'query': q}))
        if not got or 'query' not in got:
            break
        res = got['query'].get('results') or {}
        out.update(res if isinstance(res, dict) else {})
        offset = got.get('query-continue-offset')
        time.sleep(1)
    return out


def hackerspaces():
    """Active hackerspaces from the wiki's Semantic MediaWiki data, as OSM-like elements."""
    for api in HS_APIS:
        res = ask(api, '[[Category:Hackerspace]][[Hackerspace status::active]]')
        if len(res) < 100:  # the status filter found little: take all and drop the ones marked gone
            res = ask(api, '[[Category:Hackerspace]]')
        if res:
            break
    els = []
    for page, r in res.items():
        p = r.get('printouts', {})
        lat, lon = point(p.get('Location') or p.get('Coordinates'))
        if lat is None or re.search(GONE, str(first(p.get('Hackerspace status')) or ''), re.I):
            continue
        name = re.sub(r'^Hackerspace:', '', r.get('fulltext') or page)
        els.append({'type': 'hackerspaces', 'id': page.replace(' ', '_'), 'lat': lat, 'lon': lon,
                    'tags': {'name': name, 'website': str(first(p.get('Website')) or ''), 'addr:city': str(first(p.get('City')) or ''),
                             'hackerspace': '' if re.search(r'maker', name, re.I) else 'hackerspace'}})
    return els


def fablabs():
    els = []
    for lab in get(FABLABS) or []:
        if lab.get('latitude') is None or re.search(GONE, lab.get('activity_status') or '', re.I):
            continue
        url = next((l.get('url') for l in lab.get('links') or [] if l.get('url')), '')
        els.append({'type': 'fablabs', 'id': lab.get('slug') or lab.get('id'), 'lat': float(lab['latitude']), 'lon': float(lab['longitude']),
                    'tags': {'name': lab.get('name', ''), 'website': url, 'addr:city': lab.get('city') or '', 'hackerspace': 'fablab'}})
    return els


def letters(s):
    return re.sub(r'[^a-z]', '', s.lower().replace('district', ''))


def tidy(name):
    """School names come in capitals: title-case them, keeping short acronyms (DAV, JNV, KV) as they are."""
    words = re.sub(r'\s+', ' ', name).strip().split(' ')
    return ' '.join(w.lower() if w in SMALL and i else w if len(w) <= 3 and w.isalpha() and w not in SMALL else w.capitalize() for i, w in enumerate(words))


def parse_atl(text):
    """(uid, udise, before-uid text, school) for each row of the AIM list, as pdftotext -layout prints it."""
    out, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        m = ATL_ROW.match(line)
        if not (m and m[6]):
            continue
        school = m[6]
        for nxt in lines[i + 1:i + 3]:  # a long school name wraps onto the next line, in the same column
            if not nxt.strip() or ATL_ROW.match(nxt) or len(nxt) - len(nxt.lstrip()) < m.start(6) - 4:
                break
            school += ' ' + nxt.strip()
        out.append((m[3].lower(), m[4], m[2], school))
    return out


def districts():
    """Districts of India on Wikidata: [(letters of a name, lat, lon, state)], every label and alias."""
    # the state is found up the located-in chain: many districts are located in a division, not directly in their state
    rows = sparql('''SELECT ?d ?coord ?stateLabel ?n WHERE { ?d wdt:P31/wdt:P279* wd:Q1149652 ; wdt:P625 ?coord .
      OPTIONAL { ?d wdt:P131+ ?state . VALUES ?st { wd:Q131541 wd:Q467745 } ?state wdt:P31 ?st . }
      { ?d rdfs:label ?n } UNION { ?d skos:altLabel ?n } FILTER(LANG(?n) = "en")
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }''')
    out = []
    for b in rows:
        p = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b['coord']['value'])
        if p and len(letters(b['n']['value'])) >= 3:
            out.append((letters(b['n']['value']), float(p[2]), float(p[1]), b.get('stateLabel', {}).get('value', '')))
    return out


def place(where, dists):
    """The district named in the text before the UID: the longest district name in it, preferring one in the state also named there."""
    t = letters(where)
    hits = [d for d in dists if d[0] in t]
    if not hits:
        return None
    named = lambda d: letters(d[3])[:6] and letters(d[3])[:6] in t[:len(letters(d[3])) + 2]
    cands = [d for d in hits if named(d)] or [d for d in hits if not d[3]]
    if not cands and any(named(d) for d in dists):  # the state is named but none of its districts is: better unplaced than in another state's district of the same name
        return None
    return max(cands or hits, key=lambda d: len(d[0]))


def spread(uid, lat, lon):
    h = hashlib.md5(uid.encode()).digest()
    return round(lat + (h[0] - 127.5) / 127.5 * 0.03, 4), round(lon + (h[1] - 127.5) / 127.5 * 0.03, 4)  # up to about 3 km


def atl_rows(text, dists):
    labs, rows, missed = parse_atl(text), [], 0
    for uid, udise, where, school in labs:
        d = place(where, dists)
        if not d:
            missed += 1
            continue
        lat, lon = spread(uid, d[1], d[2])
        rows.append([f'{tidy(school)} (Atal Tinkering Lab)', lat, lon, 'India', f'atl/{uid}', 'school', '', '', '', ''])
    print(len(labs), 'Atal Tinkering Labs listed,', len(rows), 'placed,', missed, 'with no district found', file=sys.stderr)
    return rows


def atl():
    try:
        pdf = urllib.request.urlopen(urllib.request.Request(ATL_PDF, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300).read()
        text = subprocess.run(['pdftotext', '-layout', '-', '-'], input=pdf, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
        return atl_rows(text, districts())
    except Exception as error:  # the other directories still count
        print('Atal Tinkering Labs skipped:', error, file=sys.stderr)
        return []


def rows(elements, known, onmap, cfg):
    got = osm.scout(elements, known, onmap, cfg)
    for r in got:
        r[4] = r[4][len('osm/'):]  # scout writes osm/<type>/<id>; here the type is the directory
    return got


def main(wall, out):
    cfg = osm.WALLS[wall]
    try:
        world = json.load(open(f'data/world-{wall}.json'))[wall]
    except (OSError, KeyError):
        world = []
    hand = json.load(open(f'data/{wall}.json'))[wall]
    known = [r[:3] for r in world] + [[a['name'], a['lat'], a['lon']] for a in hand if a.get('lat') is not None]
    onmap = {r[4] for r in world} | {a['wikidata'] for a in hand if a.get('wikidata')}
    hs, fl = hackerspaces(), fablabs()
    got = rows(hs + fl, known, onmap, cfg)
    print(len(hs), 'hackerspaces.org,', len(fl), 'fablabs.io,', len(got), 'new', file=sys.stderr)
    got += atl() if wall == 'makerspaces' else []
    assert len(got) >= 300, f'only {len(got)} new places: refusing to overwrite'
    json.dump({'source': 'hackerspaces.org, fablabs.io and Atal Innovation Mission', 'links': ['https://wiki.hackerspaces.org/', 'https://www.fablabs.io/', ATL_PDF], 'retrieved': date.today().isoformat(),
               'count': len(got), 'fields': ['name', 'lat', 'lon', 'country', 'wikidata', 'kind', 'city', 'state', 'image', 'url'], wall: sorted(got)},
              open(out, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    if len(sys.argv) < 2:  # self-check of the offline parts
        assert point([{'lat': 52.5, 'lon': 13.4}]) == (52.5, 13.4) and point(['12.97, 77.59']) == (12.97, 77.59) and point([]) == (None, None)
        assert first([{'fulltext': 'Germany'}]) == 'Germany'
        els = [{'type': 'fablabs', 'id': 'fablabbcn', 'lat': 41.39, 'lon': 2.19, 'tags': {'name': 'Fab Lab Barcelona', 'hackerspace': 'fablab'}},
               {'type': 'hackerspaces', 'id': 'Fab_Lab_BCN', 'lat': 41.3901, 'lon': 2.1901, 'tags': {'name': 'Fab Lab BCN', 'hackerspace': 'hackerspace'}},
               {'type': 'hackerspaces', 'id': 'c-base', 'lat': 52.513, 'lon': 13.42, 'tags': {'name': 'c-base', 'hackerspace': 'hackerspace'}}]
        got = rows(els, [['c-base', 52.5129, 13.4199]], set(), osm.WALLS['makerspaces'])
        assert [(r[4], r[5]) for r in got] == [('fablabs/fablabbcn', 'fablab')], got
        text = '1       DELHI           SOUTH WEST DELHI         d1c18674       07080317203       Dec-16       DAV PUBLIC SCHOOL\n' \
               '15      TAMIL NADU      THOOTHUKUDI (TUTICORIN) 050e6391        33280103703       Dec-16       SUBBIAH VIDYALAYAM GIRLS HIGHER\n' \
               '                                                                                               SECONDARY SCHOOL\n' \
               '40      BIHAR           AURANGABAD               69fc2368         10203103005       Dec-16       GOVT HIGH SCHOOL\n      PRADESH\n'
        dists = [('southwestdelhi', 28.58, 77.03, 'Delhi'), ('thoothukudi', 8.8, 78.1, 'Tamil Nadu'), ('aurangabad', 19.9, 75.3, 'Maharashtra'), ('aurangabad', 24.75, 84.37, 'Bihar'), ('delhi', 28.6, 77.2, 'Delhi')]
        got = atl_rows(text, dists)
        assert place('MAHARASHTRA     AURANGABAD', [dists[3], ('pune', 18.5, 73.8, 'Maharashtra')]) is None
        assert place('MAHARASHTRA     AURANGABAD', [dists[3], ('aurangabad', 19.9, 75.3, ''), ('pune', 18.5, 73.8, 'Maharashtra')])[1] == 19.9  # state unknown on Wikidata beats another state  # Maharashtra named, only Bihar's Aurangabad known
        assert [r[0] for r in got] == ['DAV Public School (Atal Tinkering Lab)', 'Subbiah Vidyalayam Girls Higher Secondary School (Atal Tinkering Lab)', 'Govt High School (Atal Tinkering Lab)'], got
        assert abs(got[0][1] - 28.58) <= 0.03 and abs(got[2][1] - 24.75) <= 0.03 and got[1][4] == 'atl/050e6391', got
        print('ok')
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'data/directories-{sys.argv[1]}.json')
