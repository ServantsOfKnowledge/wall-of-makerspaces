"""Add the active spaces listed on hackerspaces.org and fablabs.io that Wikidata and the wall lack. Writes data/directories-<wall>.json.

    python3 tools/directories.py makerspaces [out]

Rows have the world-layer columns; their id is hackerspaces/<wiki page> or fablabs/<slug>, so the page links back to
the listing. A space already on the map (within 150 m, or the same name within 2 km) is left out, using the same
check as tools/osm.py, which runs next and in turn skips these. Country is filled later by tools/places.py.
Runs weekly in GitHub Actions; neither site is reachable from every machine.
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date

import osm  # tools/osm.py: kinds, the near-by check and the row layout

UA = {'User-Agent': 'servantsofknowledge-walls-data/1.0 (open data project)'}
HS_APIS = ['https://wiki.hackerspaces.org/w/api.php', 'https://wiki.hackerspaces.org/api.php']
FABLABS = 'https://api.fablabs.io/0/labs.json'
GONE = r'closed|defunct|suspend|inactive|dead|planned'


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
    assert len(got) >= 300, f'only {len(got)} new places: refusing to overwrite'
    json.dump({'source': 'hackerspaces.org and fablabs.io', 'links': ['https://wiki.hackerspaces.org/', 'https://www.fablabs.io/'], 'retrieved': date.today().isoformat(),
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
        print('ok')
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'data/directories-{sys.argv[1]}.json')
