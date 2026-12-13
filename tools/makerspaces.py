"""Hand-picked list of makerspaces, hackerspaces and fab labs for the Wall. Writes data/makerspaces.json.

Each row: id, name, kind, city, country, region, lat, lon, founded, url, about, events.
Coordinates are city or building level. Event months are the usual month; `when` is only set where a dated
announcement was checked. Ongoing ways to take part have no month.
"""
import json, sys

SA, EA, EU, NA, LA, AF, OC = 'South Asia', 'East and Southeast Asia', 'Europe', 'North America', 'Latin America', 'Africa and the Middle East', 'Oceania'

def E(t, k, m=None, when=None, u=None):
    return {k2: v for k2, v in dict(t=t, k=k, m=m, when=when, u=u).items() if v is not None}

OPEN = E('Open night: walk in and meet the members', 'open')
JOIN = E('Become a member: your own key and bench', 'volunteer')
CLASS = E('Workshops and classes through the year', 'exhibition')
LAB = E('Book machine time and get trained', 'open')
FABACADEMY = E('Fab Academy: learn to make (almost) anything, January to June', 'online', 1, u='https://fabacademy.org')

A = [
 # South Asia
 ('vigyan', 'Vigyan Ashram Fab Lab', 'fablab', 'Pabal', 'India', SA, 18.8300, 74.0500, 2002, None,
  'A rural school of “learning by doing” near Pune whose fab lab, set up with MIT in 2002, was among the first anywhere.', [LAB, CLASS]),
 ('asylum', 'Maker’s Asylum', 'makerspace', 'Mumbai', 'India', SA, 19.0760, 72.8777, 2013, 'https://www.makersasylum.com',
  'A community makerspace with open workbenches, tools and a culture of building things for social good.', [OPEN, JOIN, CLASS]),
 ('workbench', 'Workbench Projects', 'makerspace', 'Bengaluru', 'India', SA, 12.9765, 77.6264, 2014, 'https://www.workbenchprojects.com',
  'A makerspace inside a Namma Metro station, with wood, metal, electronics and digital fabrication under one roof.', [LAB, CLASS]),
 ('agastya', 'Agastya International Foundation campus', 'school', 'Kuppam', 'India', SA, 12.7900, 78.4000, 1999, 'https://www.agastya.org',
  'A hilltop campus of hands-on science and tinkering labs for rural schoolchildren, with mobile labs that drive to villages.', [CLASS]),
 ('atl', 'Atal Tinkering Labs', 'school', 'New Delhi', 'India', SA, 28.6190, 77.2110, 2016, 'https://aim.gov.in',
  'Atal Innovation Mission’s tinkering labs in more than 10,000 schools across India, with 3D printers, electronics and robotics kits.', [CLASS, E('ATL Marathon: a national tinkering challenge for students', 'festival')]),
 ('tworks', 'T-Works', 'makerspace', 'Hyderabad', 'India', SA, 17.4330, 78.3770, 2022, 'https://tworks.telangana.gov.in',
  'Telangana’s public prototyping centre, open to students, startups and hobbyists, beside the T-Hub incubator.', [LAB, CLASS]),
 ('ksum', 'Kerala Startup Mission Super Fab Lab', 'fablab', 'Kochi', 'India', SA, 10.0450, 76.3240, 2020, 'https://startupmission.kerala.gov.in',
  'A super fab lab at the Technology Innovation Zone in Kalamassery, with mini fab labs in colleges across Kerala.', [LAB, CLASS]),
 ('cept', 'Fab Lab CEPT', 'fablab', 'Ahmedabad', 'India', SA, 23.0381, 72.5490, None, 'https://cept.ac.in',
  'The digital fabrication lab of CEPT University’s architecture and design schools.', [LAB, CLASS]),
 ('iitb-tl', 'Tinkerers’ Lab, IIT Bombay', 'school', 'Mumbai', 'India', SA, 19.1334, 72.9133, 2014, None,
  'A student-run makerspace open round the clock to any IIT Bombay student with an idea.', [LAB]),
 ('cfi', 'Centre for Innovation, IIT Madras', 'school', 'Chennai', 'India', SA, 12.9916, 80.2336, 2008, 'https://cfi.iitm.ac.in',
  'A student makerspace where clubs build rovers, drones, robots and race cars.', [LAB, E('Open house: projects on show', 'exhibition')]),
 ('makerbhavan', 'Maker Bhavan, IIT Gandhinagar', 'school', 'Gandhinagar', 'India', SA, 23.2114, 72.6845, 2018, None,
  'A making and design workshop at IIT Gandhinagar for hands-on engineering courses.', [LAB, CLASS]),
 ('karkhana', 'Karkhana', 'makerspace', 'Kathmandu', 'Nepal', SA, 27.7000, 85.3200, 2012, None,
  'A Kathmandu makerspace that grew into a school programme teaching children to learn by building.', [CLASS]),
 ('bhutan', 'Super Fab Lab Bhutan', 'fablab', 'Thimphu', 'Bhutan', SA, 27.4700, 89.6400, 2022, None,
  'Bhutan’s national fab lab, opened with MIT’s Center for Bits and Atoms; it hosted the world fab lab conference in 2023.', [LAB, CLASS]),
 # East and Southeast Asia
 ('xinchejian', 'XinCheJian', 'hackerspace', 'Shanghai', 'China', EA, 31.2200, 121.4600, 2010, 'https://xinchejian.com',
  'China’s first hackerspace; the name means “new workshop”.', [OPEN, JOIN]),
 ('dimsum', 'Dim Sum Labs', 'hackerspace', 'Hong Kong', 'Hong Kong', EA, 22.2850, 114.1500, 2011, None,
  'Hong Kong’s community hackerspace, with open nights for electronics, code and crafts.', [OPEN, JOIN]),
 ('tokyohs', 'Tokyo Hackerspace', 'hackerspace', 'Tokyo', 'Japan', EA, 35.6500, 139.7300, 2009, 'https://tokyohackerspace.org',
  'A bilingual hackerspace whose members built radiation counters after the 2011 Fukushima disaster.', [OPEN, JOIN]),
 ('fabcafe', 'FabCafe Tokyo', 'makerspace', 'Tokyo', 'Japan', EA, 35.6566, 139.6957, 2012, 'https://fabcafe.com',
  'A café in Shibuya with laser cutters and 3D printers, now a network of FabCafes around the world.', [LAB, CLASS]),
 # Europe
 ('ccc', 'Chaos Computer Club', 'hackerspace', 'Hamburg', 'Germany', EU, 53.5511, 9.9937, 1981, 'https://www.ccc.de',
  'Europe’s largest hacker association, with local “Erfa” spaces in dozens of cities and a voice for privacy and open technology.',
  [E('Chaos Communication Congress (27–30 December)', 'festival', 12, u='https://events.ccc.de'), E('Chaos Communication Camp, every four years', 'festival', 8), OPEN]),
 ('cbase', 'c-base', 'hackerspace', 'Berlin', 'Germany', EU, 52.5130, 13.4201, 1995, 'https://c-base.org',
  'One of the first hackerspaces, on the Spree in Berlin, with open evenings, talks and parties.', [OPEN, JOIN]),
 ('metalab', 'Metalab', 'hackerspace', 'Vienna', 'Austria', EU, 48.2101, 16.3576, 2006, 'https://metalab.at',
  'A hackerspace by Vienna’s City Hall, open to anyone who wants to learn, share and build.', [OPEN, JOIN]),
 ('hsbxl', 'HSBXL', 'hackerspace', 'Brussels', 'Belgium', EU, 50.8500, 4.3500, 2009, 'https://hsbxl.be',
  'Hackerspace Brussels, home of the yearly Bitcoin and Linux “Byteweek” before FOSDEM.', [OPEN, E('Byteweek, the week before FOSDEM', 'festival', 1)]),
 ('lhs', 'London Hackspace', 'hackerspace', 'London', 'United Kingdom', EU, 51.5560, -0.2820, 2009, 'https://london.hackspace.org.uk',
  'One of Britain’s largest hackspaces, run by its members, with wood, metal, electronics and textiles.', [OPEN, JOIN]),
 ('fabbcn', 'Fab Lab Barcelona', 'fablab', 'Barcelona', 'Spain', EU, 41.3972, 2.1946, 2007, 'https://fablabbcn.org',
  'The fab lab of the Institute for Advanced Architecture of Catalonia in Poblenou, and the home of Fab City.', [LAB, FABACADEMY]),
 ('waag', 'Waag Fablab', 'fablab', 'Amsterdam', 'Netherlands', EU, 52.3727, 4.9003, 2007, 'https://waag.org',
  'One of Europe’s first fab labs, in the 15th-century weigh house on the Nieuwmarkt.', [LAB, CLASS]),
 ('paillasse', 'La Paillasse', 'bio', 'Paris', 'France', EU, 48.8673, 2.3528, 2011, None,
  'A community laboratory for open biology, science and technology in the centre of Paris.', [OPEN, CLASS]),
 # North America
 ('cba', 'MIT Center for Bits and Atoms', 'fablab', 'Cambridge', 'United States', NA, 42.3604, -71.0872, 2001, 'https://cba.mit.edu',
  'Where Neil Gershenfeld’s class grew into the fab lab network, now more than 2,500 labs in over 100 countries.', [FABACADEMY]),
 ('noisebridge', 'Noisebridge', 'hackerspace', 'San Francisco', 'United States', NA, 37.7625, -122.4184, 2007, 'https://www.noisebridge.net',
  'An anarchist hackerspace in the Mission, free and open to anyone, with classes almost every night.', [OPEN, CLASS]),
 ('resistor', 'NYC Resistor', 'hackerspace', 'Brooklyn', 'United States', NA, 40.6826, -73.9855, 2007, 'https://www.nycresistor.com',
  'A Brooklyn hacker collective known for its classes in electronics, sewing and laser cutting.', [CLASS, JOIN]),
 ('artisans', 'Artisan’s Asylum', 'makerspace', 'Boston', 'United States', NA, 42.3550, -71.1300, 2010, 'https://artisansasylum.com',
  'One of the largest makerspaces in North America, with studios for welding, wood, jewellery, robotics and more.', [CLASS, JOIN]),
 ('genspace', 'Genspace', 'bio', 'Brooklyn', 'United States', NA, 40.6600, -74.0000, 2009, 'https://www.genspace.org',
  'The world’s first community biology lab, teaching anyone to do molecular biology.', [CLASS, JOIN]),
 ('biocurious', 'BioCurious', 'bio', 'Santa Clara', 'United States', NA, 37.3700, -121.9500, 2010, 'https://biocurious.org',
  'A Silicon Valley community lab for biology, with open meetups and citizen-science projects.', [OPEN, CLASS]),
 ('tinkering', 'The Tinkering Studio', 'makerspace', 'San Francisco', 'United States', NA, 37.8017, -122.3973, 2008, 'https://www.exploratorium.edu/tinkering',
  'The Exploratorium’s workshop for playful making, whose activities are shared free with teachers worldwide.', [OPEN, E('Free activity guides for teachers', 'online')]),
 ('ffl', 'Fayetteville Free Library Fab Lab', 'school', 'Fayetteville', 'United States', NA, 43.0298, -76.0044, 2011, 'https://www.fflib.org',
  'A small-town public library that opened a fab lab for anyone with a library card.', [LAB, CLASS]),
 ('cpl', 'Maker Lab, Chicago Public Library', 'school', 'Chicago', 'United States', NA, 41.8763, -87.6282, 2013, 'https://www.chipublib.org',
  'A free makerspace in the Harold Washington Library Center, with 3D printers, laser cutters and vinyl cutters.', [LAB, CLASS]),
 # Latin America
 ('fablivre', 'Fab Lab Livre SP', 'fablab', 'São Paulo', 'Brazil', LA, -23.5500, -46.6300, 2015, 'https://www.fablablivresp.prefeitura.sp.gov.br',
  'A network of free public fab labs run by the city of São Paulo, open to every resident.', [LAB, CLASS]),
 # Africa and the Middle East
 ('gearbox', 'Gearbox', 'makerspace', 'Nairobi', 'Kenya', AF, -1.2921, 36.8219, 2015, 'https://gearbox.co.ke',
  'A Nairobi makerspace for hardware entrepreneurs, with prototyping, training and small-batch manufacturing.', [LAB, CLASS]),
 ('kumasihive', 'Kumasi Hive', 'makerspace', 'Kumasi', 'Ghana', AF, 6.6885, -1.6244, 2015, 'https://kumasihive.com',
  'A makerspace and innovation hub in Ghana’s second city, helping makers turn prototypes into products.', [LAB, CLASS]),
 ('fabegypt', 'Fab Lab Egypt', 'fablab', 'Cairo', 'Egypt', AF, 30.0400, 31.2400, None, None,
  'A Cairo fab lab and maker community running workshops, makers’ meetups and the Fab Academy.', [LAB, FABACADEMY]),
 # Oceania
 ('cchs', 'Connected Community HackerSpace', 'hackerspace', 'Melbourne', 'Australia', OC, -37.8000, 144.9000, 2009, 'https://www.hackmelbourne.org',
  'Melbourne’s community hackerspace, with open nights for electronics, code and craft.', [OPEN, JOIN]),
]

# Run by a government, public university or public library; everything else is community-run (members, non-profits, companies).
GOV = {'atl', 'tworks', 'ksum', 'iitb-tl', 'cfi', 'makerbhavan', 'ffl', 'cpl', 'fablivre'}

# Days and gatherings for makers everywhere.
DAYS = [
 E('Global Game Jam: make a game in 48 hours', 'day', 1, None, 'https://globalgamejam.org'),
 E('National Science Day in India (28 February)', 'day', 2),
 E('Arduino Day', 'day', 3, None, 'https://arduino.cc'),
 E('FAB, the yearly world fab lab conference', 'day', 8, None, 'https://fabfoundation.org'),
 E('Software Freedom Day (third Saturday of September)', 'day', 9),
 E('Hacktoberfest: a month of open-source contributions', 'day', 10, None, 'https://hacktoberfest.com'),
 E('International Repair Day (third Saturday of October)', 'day', 10, None, 'https://openrepair.org'),
 E('Maker Faire Bay Area', 'day', 10, None, 'https://makerfaire.com'),
 E('Chaos Communication Congress (27–30 December)', 'day', 12, None, 'https://events.ccc.de'),
]

# One thing each space made or gave the world: shown on the Made here deck, Makerspace of the day and the back of each card.
TREASURE = {
    'ccc': 'In 1984 its members showed that Germany’s Bildschirmtext service was insecure by moving 134,000 marks out of a bank, then giving it back.',
    'cbase': 'Its own legend: members say the building is a space station that crashed into Berlin 4.5 billion years ago.',
    'resistor': 'MakerBot, the desktop 3D printer company, started among its members in 2009.',
    'noisebridge': 'One rule, “be excellent to each other”, and doors open to anyone.',
    'cba': 'The course “How to Make (Almost) Anything”, from which every fab lab grew.',
    'vigyan': 'A fab lab in a village in 2002, when there were only a handful anywhere.',
    'asylum': 'More than a million open-source M19 face shields for frontline workers in 2020.',
    'fabbcn': 'Fab City: in 2014 Barcelona pledged to make most of what it uses locally by 2054.',
    'waag': 'A 17th-century anatomy theatre, where the surgeons’ guild met, upstairs in its weigh house.',
    'genspace': 'The first community biology lab, open to anyone, in 2009.',
    'xinchejian': 'China’s first hackerspace, in 2010.',
    'workbench': 'A makerspace in a metro station.',
    'ffl': 'One of the first makerspaces in a public library, in 2011.',
}

APPROX = {'atl': 'country', 'ccc': 'city', 'resistor': 'city', 'artisans': 'city', 'genspace': 'city', 'biocurious': 'city', 'fablivre': 'city',
          'gearbox': 'city', 'kumasihive': 'city', 'fabegypt': 'city', 'cchs': 'city', 'karkhana': 'city', 'bhutan': 'city', 'asylum': 'city',
          'xinchejian': 'city', 'dimsum': 'city', 'tokyohs': 'city', 'hsbxl': 'city', 'vigyan': 'city', 'agastya': 'city'}

def build(out):
    keys = 'id name kind city country region lat lon founded url about events'.split()
    rows = [dict(zip(keys, r)) for r in A]
    ids = [r['id'] for r in rows]
    kinds = {'hackerspace', 'fablab', 'bio', 'school', 'makerspace'}
    assert not (set(GOV) - set(ids)), set(GOV) - set(ids)
    assert len(ids) == len(set(ids)), 'duplicate id'
    assert not (set(TREASURE) - set(ids)), set(TREASURE) - set(ids)
    assert not (set(APPROX) - set(ids)), set(APPROX) - set(ids)
    for r in rows:
        assert r['kind'] in kinds, r['id']
        if r['id'] in APPROX: r['approx'] = APPROX[r['id']]
        if r['id'] in TREASURE: r['treasure'] = TREASURE[r['id']]
        r['own'] = 'government' if r['id'] in GOV else 'private'
        assert (r['lat'] is None) == (r['lon'] is None) and (r['lat'] is None or (-90 <= r['lat'] <= 90 and -180 <= r['lon'] <= 180)), r['id']
        for e in r['events']:
            assert e.get('m') is None or 1 <= e['m'] <= 12, r['id']
    json.dump({'makerspaces': [{k: v for k, v in r.items() if v is not None} for r in rows], 'days': DAYS}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(rows), 'makerspaces', len({r['country'] for r in rows}), 'countries')

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'data/makerspaces.json')
