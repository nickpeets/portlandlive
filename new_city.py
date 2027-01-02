#!/usr/bin/env python3
"""A new city in one command, copied from the cities already running (Dec 31 2026, Nick: opening a city should be
"just carbon copy what we've done"). NEW_CITY.md is the whole recipe.

    python3 new_city.py start denver "Denver" CO Colorado DEN America/Denver 39.7392,-104.9903 800,801,802
                                       # key, name, state, state name, app code, clock, downtown, resale ZIP starts
    python3 new_city.py readers denver # after a build: which calendar system each saved page uses, as SOURCES lines
    python3 new_city.py lettering denver path/to/font.ttf "#ffd1a1"     # the masthead name, from a tall thin font
    python3 new_city.py cards denver   # the link picture and the "now in" picture, once the feed is in
    python3 new_city.py check denver   # what is ready and what is missing
    python3 new_city.py open denver    # the day it opens to the public: listed on Google, footer, links from the app

`start` leaves the city private: search engines are told to stay out and nothing links to it. Work on a branch;
main is the live site. Running a command twice changes nothing the second time.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, *a)


def rd(*a):
    with open(P(*a), encoding="utf-8") as fh:
        return fh.read()


def wr(text, *a):
    os.makedirs(os.path.dirname(P(*a)) or HERE, exist_ok=True)
    with open(P(*a), "w", encoding="utf-8") as fh:
        fh.write(text)


def insert(name, have, old, new):
    """Put a city's line into a shared file: `have` says it is already there; `old` must be found exactly once."""
    s = rd(name)
    if have in s:
        return
    if s.count(old) != 1:
        raise SystemExit(f"{name}: expected one '{old[:60]}', found {s.count(old)}. The file changed; add the city by hand there, "
                         "then fix new_city.py")
    wr(s.replace(old, new), name)


CITY = '''"""{label}: the city file for build_city.py (private build, started {today} by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "{key}"
LABEL = "{label}"
TZ = "{tz}"
BASE = "/{key}"
REGION = "{st}"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = {zips}   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {{}}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "{center}"
RADIUS = 25
MIN_SHOWS = 100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {{
}}
TM_ALIASES = {{}}             # Ticketmaster's spelling -> the name above
ZIP_HOODS = {{}}              # ZIP -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = None        # a regex of rooms to leave out (casinos out of town, say)
AEG_IDS = {{}}


def clean_tm_venue(name):
    n = _re.sub(r"\\s+", " ", (name or "").replace("\\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\\s*[-,]\\s*({label}|{st}|{label},\\s*{st})$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# {key}/captures/, and `python3 new_city.py readers {key}` says which reader fits.
CAPTURE = [
]
'''


def start(key, label, st, state, code, tz, center, zips):
    import datetime
    from zoneinfo import ZoneInfo
    ZoneInfo(tz)
    if not re.fullmatch(r"[a-z]{3,20}", key) or not re.fullmatch(r"[A-Z]{2}", st) or not re.fullmatch(r"[A-Z]{3}", code):
        raise SystemExit("key: lowercase letters only; state: two capitals; code: three capitals")
    if not re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", center) or not re.fullmatch(r"(\d{3}|[A-Z]\d[A-Z]?)(,(\d{3}|[A-Z]\d[A-Z]?))*", zips):
        raise SystemExit("center: lat,long; ZIP starts: three digits each (a Canadian city: V5,V6), separated by commas")
    c = code.lower()
    if re.search(rf"(?m)^  {c}: \{{ code:", rd("index.html")) and f"base: '/{key}'" not in rd("index.html"):
        raise SystemExit(f"{code} is taken by another city; pick another code")
    if not os.path.exists(P(f"city_{key}.py")):
        z = tuple(zips.split(","))
        wr(CITY.format(key=key, label=label, tz=tz, st=st, center=center, zips=repr(z), today=datetime.date.today()), f"city_{key}.py")
    name_js = label.replace("'", "\\'")
    # the site page, from Austin's (the private one)
    if not os.path.exists(P(key, "index.html")):
        s = private_page().replace("austin", key).replace("Austin", label).replace("live music &amp; more in " + label + ", TX.", f"live music &amp; more in {label}, {st}.")
        s = re.sub(r'(<meta name="description" content=")[^"]*', rf"\g<1>Every live music show in {label}, every night.", s)
        s = re.sub(r'(<meta property="og:description" content=")[^"]*', rf"\g<1>Every live music show in {label}, every night. GO SEE LIVE MUSIC!", s)
        wr(s, key, "index.html")
    if not os.path.exists(P("history", key + ".json")):
        wr(json.dumps({"city": key, "label": label, "entries": []}, indent=2, ensure_ascii=False) + "\n", "history", key + ".json")
    if not os.path.exists(P(".github", "workflows", key + ".yml")):
        s = rd(".github", "workflows", "austin.yml").replace("austin", key).replace("Austin", label)
        s = re.sub(r"(?m)^# .*\n", "", s)
        s = s.replace(f"name: {label} listings\n", f"name: {label} listings\n# From new_city.py. On {key}-private it runs when the build files change and commits only there. The nightly\n"
                      f"# schedule runs only from main, so it starts by itself the day {label} is merged. It only ever commits {key}/.\n", 1)
        n = len([f for f in os.listdir(P(".github", "workflows"))])          # spread the nightly runs out
        s = re.sub(r"cron: '\d+ 11 \* \* \*'", f"cron: '{(20 + 7 * n) % 60} 11 * * *'", s)
        s = s.replace(f"      - name: Build {key}/shows.json", f"""      - name: Look at the pages in CAPTURE (saved to {key}/captures)
        if: github.event_name != 'schedule'
        continue-on-error: true
        env:
          TM_API_KEY: ${{{{ secrets.TM_API_KEY }}}}
        run: python3 build_city.py {key} --probe
      - name: Build {key}/shows.json""")
        wr(s, ".github", "workflows", key + ".yml")
    if not os.path.exists(P("supabase", f"schema-band-alerts-{key}.sql")):
        q = label.replace("'", "''")
        wr(f"-- Band alerts for {label}. Run once in the Supabase SQL Editor the day {label} goes live, after\n-- schema-band-alerts-cities.sql. Safe to run again. "
           f"The first day only records a baseline, so nobody gets a flood.\ninsert into public.band_alert_cities (base, name, file) values\n  ('/{key}', '{q}', '/{key}/new-acts.json')\n"
           "on conflict (base) do update set name = excluded.name, file = excluded.file;\n", "supabase", f"schema-band-alerts-{key}.sql")
    s = rd("index.html")
    m = re.search(r"var CITY_PATHS = \[(.*?)\];", s)
    insert("index.html", f"'{key}'" if f"'{key}'" in m.group(1) else "\0", m.group(0), f"var CITY_PATHS = [{m.group(1)},'{key}'];")
    m = re.search(r"(?s)const CITIES = \{\n.*?\n\};", rd("index.html"))
    insert("index.html", f"base: '/{key}'", m.group(0), m.group(0)[:-3] + f",\n  {c}: {{ code: '{code}', name: '{name_js}', base: '/{key}', state: '{st}', region: '{state}', tz: '{tz}' }}\n}};")
    menu = re.findall(r'(?m)^ *<button type="button" class="city-opt".*\n', rd("index.html"))[-1]
    old = re.search(r'data-city="(\w+)"', menu).group(1)
    new = re.sub(r"<b>[^<]*</b><em>[^<]*</em>", f"<b>{label}</b><em>{state}</em>", menu.replace(f'data-city="{old}"', f'data-city="{c}"').replace("city-dot-" + old, "city-dot-" + c))
    insert("index.html", f'data-city="{c}"', menu, menu + new)
    dot = re.findall(r"(?m)^\.city-dot-\w+\{.*\n", rd("index.html"))[-1]
    insert("index.html", f".city-dot-{c}{{", dot, dot + f".city-dot-{c}{{background-color:#7a5c2e}}\n")
    m = re.search(r"var CITIES = \[(.*?)\],", rd("404.html"))
    insert("404.html", f"'{key}'" if f"'{key}'" in m.group(1) else "\0", m.group(0), f"var CITIES = [{m.group(1)},'{key}'],")
    print(f"{label} is set up, private. Push it as the branch {key}-private and the first listings build runs by itself.\n")
    return check(key)


def private_page():
    """Austin's page as it was before opening: the model for a new private city."""
    s = rd("austin", "index.html")
    if 'content="noindex' not in s:
        s = s.replace('<link rel="canonical" href="https://rainorshows.com/austin/">', '<meta name="robots" content="noindex, nofollow">', 1)
        s = re.sub(r"""\.replace\('<link rel="canonical" href="https://rainorshows\.com/">', '<link rel="canonical" href="https://rainorshows\.com/austin/">'\)""",
                   """.replace('<head>', '<head><meta name="robots" content="noindex, nofollow">')""", s)
    return s


def walk(key):
    """city_walk.js: every section, menu, popup and page, website and app, for anything that belongs to another city."""
    print("Walking through every page of the site and the app (about a minute)...")
    return subprocess.run(["node", P("city_walk.js"), key]).returncode


def open_city(key):
    """Private -> public. Prints what still has to be done by a person."""
    label = const(key, "LABEL")
    s = rd(f"city_{key}.py")
    wr(re.sub(r"(?m)^LISTED = False.*$", "LISTED = True           # open to search engines", s), f"city_{key}.py")
    s = rd(key, "index.html")
    s = s.replace('<meta name="robots" content="noindex, nofollow">\n<title>', f'<link rel="canonical" href="https://rainorshows.com/{key}/">\n<title>', 1)
    s = s.replace(""".replace('<head>', '<head><meta name="robots" content="noindex, nofollow">')""",
                  f""".replace('<link rel="canonical" href="https://rainorshows.com/">', '<link rel="canonical" href="https://rainorshows.com/{key}/">')""")
    s = re.sub(r"Unlisted until it is announced:[^>]*?-->", "-->", s)
    if "noindex" in s:
        raise SystemExit(f"{key}/index.html still tells search engines to stay out; fix it by hand")
    wr(s, key, "index.html")
    code = re.search(rf"(?m)^  (\w+): \{{ code: .*base: '/{key}'", rd("index.html")).group(1)
    m = re.search(r"const WEB_CITIES = \[(.*?)\];", rd("index.html"))
    if f"'{code}'" not in m.group(1):
        insert("index.html", "\0", m.group(0), f"const WEB_CITIES = [{m.group(1)}, '{code}'];")
    m = re.search(r'<div class="foot-links foot-cities">.*?</div>', rd("index.html"))
    if f'href="/{key}/"' not in m.group(0):
        insert("index.html", "\0", m.group(0), m.group(0)[:-6] + f' &middot; <a href="/{key}/">{label}</a></div>')
    line = f"Sitemap: https://rainorshows.com/{key}/sitemap.xml"
    if line not in rd("robots.txt"):
        wr(rd("robots.txt").rstrip("\n") + "\n" + line + "\n", "robots.txt")
    # the pages already built say noindex until the next nightly build rewrites them
    n = 0
    for top in ("show", "venue", "festival"):
        for d, _, fs in os.walk(P(key, top)):
            for f in fs:
                if f == "index.html":
                    t = open(os.path.join(d, f), encoding="utf-8").read()
                    u = t.replace('<head><meta name="robots" content="noindex, nofollow">', "<head>", 1)
                    if u != t:
                        open(os.path.join(d, f), "w", encoding="utf-8").write(u); n += 1
    print(f"{label} is open in these files ({n} pages unhidden). Still to do: squash-merge to main, run supabase/schema-band-alerts-{key}.sql, "
          f"run the {label} listings job once (it writes {key}/sitemap.xml), then test the website and the app.\n")
    return check(key)


def lettering(key, font, color, gap=.06, wide=1):
    """mast/<key>.svg and its short version, plus the MAST line. gap: room between letters; wide: stretch, for a very thin font."""
    gap, wide = float(gap), float(wide)
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    label = const(key, "LABEL")
    code = re.search(rf"code: '(\w+)'.*base: '/{key}'", rd("index.html")).group(1)

    def draw(text, H, out):
        f = TTFont(font); gs, cm, u = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
        x, run, bp = 0, [], BoundsPen(gs)
        for ch in text:
            g = cm[ord(ch)]; run.append((g, x)); gs[g].draw(TransformPen(bp, (1, 0, 0, 1, x, 0))); x += f["hmtx"][g][0] + gap * u
        x0, y0, x1, y1 = bp.bounds; k = H / (y1 - y0); kx = k * wide
        pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        for g, px in run:
            gs[g].draw(TransformPen(pen, (kx, 0, 0, -k, (px - x0) * kx + 1, y1 * k + 1)))
        w, h = (x1 - x0) * kx + 2, H + 2
        wr(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" width="{w:.1f}" height="{h:.1f}">'
           f'<path fill="{color}" stroke="{color}" stroke-width=".5" d="{pen.getCommands()}"/></svg>\n', "mast", out)
        return round(w), h
    a, b = draw(label.upper(), 24, key + ".svg"), draw(code, 19, key + "-short.svg")
    m = re.search(r"var MAST = \{(.*?) \};", rd("index.html"))
    body = re.sub(rf", {key}: \[[^\]]*\]", "", m.group(1))
    lab = label.replace("'", "\\'")
    wr(rd("index.html").replace(m.group(0), f"var MAST = {{{body}, {key}: ['{lab}', {a[0]}, {a[1]}, {b[0]}, {b[1]}] }};"), "index.html")
    print(f"mast/{key}.svg {a[0]}x{a[1]}, short {b[0]}x{b[1]}. Look at it on the page before anyone else does.")
    return 0


def cards(key):
    """og/<key>/make_cards.py, from Austin's, with this city's busiest rooms; then the pictures."""
    import runpy
    from collections import Counter
    label = const(key, "LABEL")
    if not os.path.exists(P("og", key, "make_cards.py")):
        by = Counter(x.get("venue") for x in json.load(open(P(key, "shows.json"), encoding="utf-8"))["shows"])
        top = [r for r, _ in by.most_common() if r and len(r) <= 18][:10]
        if len(top) < 10:
            raise SystemExit(f"only {len(top)} rooms with short names in the feed; build the listings first")
        more, size = max(10, (len(by) - 5) // 10 * 10), min(1, 7 / len(label))
        s = rd("og", "austin", "make_cards.py").replace("AUSTIN", label.upper()).replace("RAINORSHOWS.COM/" + label.upper(), "RAINORSHOWS.COM/" + key.upper())
        s = s.replace("og-austin.jpg", f"og-{key}.jpg").replace("og/austin/", f"og/{key}/").replace("Austin", label)
        s = re.sub(r"(?s)ROOMS = \[.*?\]", "ROOMS = " + repr(top).replace("\\", "\\\\"), s, count=1)
        s = re.sub(r"(?s)\[\[\"Mohawk\".*?\]\]", "[ROOMS[0:4]]", s).replace("70+", f"{more}+")
        s = s.replace("190,", f"{int(190 * size)},").replace("120, \"Every", f"{int(120 * size)}, \"Every")
        wr(s, "og", key, "make_cards.py")
    runpy.run_path(P("og", key, "make_cards.py"))
    print(f"og/{key}/: look at both pictures; swap rooms in make_cards.py for the best known ones")
    return 0


def const(key, name):
    m = re.search(rf'(?m)^{name}\s*=\s*"([^"]*)"', rd(f"city_{key}.py"))
    return m.group(1) if m else ""


# What gives a calendar system away in a page -> the reader line. {n} short name, {u} the page, {o} its site.
SYSTEMS = [
    (r"calendar\.google\.com/calendar/(?:u/\d/)?embed\?[^\"'<> ]*?src=([^&\"'<> ]+)", "Google Calendar",
     'readers.google_calendar("{n}", "{u}")', "https://calendar.google.com/calendar/ical/{1}/public/basic.ics"),
    (r"spothopperapp\.com/[^\"' ]*?spots?/(\d+)", "SpotHopper", 'readers.spothopper("{n}", "{u}")', "https://www.spothopperapp.com/api/spots/{1}/events"),
    (r"([\w-]+)\.turntabletickets\.com", "Turntable", 'readers.turntable("{n}", "https://{1}.turntabletickets.com")', "https://{1}.turntabletickets.com/"),
    (r"prekindle\.com/[^\"' ]*organizer/(?:id/)?(-?\d+)", "Prekindle", 'readers.prekindle({{"{n}": "{n}"}}, "{u}")', "https://www.prekindle.com/api/events/organizer/{1}"),
    (r"rhpSingleEvent|rhp-event", "RHP", 'readers.rhp("{n}", "ROOM-IN-EVENT-ADDRESS")', "{u}"),
    (r"wp-json/tribe|tribe-events", "Tribe", 'readers.tribe("{n}", "{u}")', "{o}/wp-json/tribe/events/v1/events?per_page=50"),
    (r"bandzoogle", "Bandzoogle", 'readers.bandzoogle("{n}", "{o}")', "{u}"),
    (r"seatengine", "SeatEngine", 'readers.seatengine("{n}", "{u}", TZ)', "{u}"),
    (r"squarespace", "Squarespace", 'readers.squarespace("{n}", "{u}")', "{u}?format=json"),
]


def suggest(name, url, page):
    """The SOURCES line for a saved page, or None when no ready reader fits."""
    from urllib.parse import unquote, urlsplit
    o = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    for rx, system, parser, addr in SYSTEMS:
        m = re.search(rx, page, re.I)
        if m:
            one = unquote(m.group(1)).replace("@", "%40") if m.groups() else ""
            if system == "RHP":      # .../event/<show>/<room>/<town>/: one page often covers several rooms
                from collections import Counter
                slugs = Counter(re.findall(r"/event/[^/\"']+/([a-z0-9-]+)/[a-z0-9-]+/?[\"']", page))
                if slugs:
                    return "\n".join(f'    {{"name": "{x} (RHP)", "parser": readers.rhp("{x}", "{x}"), "urls": ["{url}"]}},' for x, _ in slugs.most_common(4))
            f = lambda t: t.replace("{{", "{").replace("}}", "}").replace("{n}", name).replace("{u}", url.rstrip("/")).replace("{o}", o).replace("{1}", one)
            return f'    {{"name": "{name} ({system})", "parser": {f(parser)}, "urls": ["{f(addr)}"]}},'
    return None


def readers_for(key):
    sys.path.insert(0, HERE)
    city = __import__(f"city_{key}")
    todo = []
    print("Paste what fits into SOURCES, with each room's real name (the one in VENUES):\n")
    for name, url, *_ in city.CAPTURE:
        p = P(key, "captures", name + ".html")
        if not os.path.exists(p):
            todo.append(f"{name}: no saved page yet (or the site refused our reader; leave those alone)")
            continue
        line = suggest(name, url, open(p, encoding="utf-8", errors="replace").read())
        print(line) if line else todo.append(f"{name}: no ready reader fits; needs its own in city_{key}.py ({url})")
    print("\n" + "\n".join("  " + t for t in todo))
    return 0


def pictures(key):
    """(ready, what) for show pictures. Every room is checked against its own site before a city opens (Nick, Jan 1 2027,
    after Los Angeles opened with no pictures at Flappers): python3 poster_audit.py <key>, in the Poster audit workflow."""
    if not os.path.exists(P(key, "shows.json")):
        return False, "show pictures: no listings yet"
    by = {}
    for x in json.load(open(P(key, "shows.json"), encoding="utf-8")).get("shows") or []:
        by.setdefault(x.get("venue"), []).append(bool(x.get("imageUrl")))
    n, have = sum(map(len, by.values())), sum(map(sum, by.values()))
    say = f"show pictures: {have:,} of {n:,} shows"
    if not os.path.exists(P("og", "poster-audit", key + ".json")):
        return False, say + "; rooms not checked against their own sites (run the Poster audit workflow for this city)"
    audit = json.load(open(P("og", "poster-audit", key + ".json"), encoding="utf-8"))
    new = sorted(v for v, h in by.items() if not all(h) and v not in audit)
    missed = sorted(v for v, h in by.items() if len(h) >= 5 and not any(h) and audit.get(v, {}).get("result") == "pictures we miss")
    shut = sorted(f"{v} ({len(h)})" for v, h in by.items() if len(h) >= 5 and not any(h) and audit.get(v, {}).get("result") == "site says no")
    say += "; the site keeps us out, no pictures at all, tell Nick: " + ", ".join(shut) if shut else ""
    return not new and not missed, say + ("; not checked yet: " + ", ".join(new[:8]) if new else "") + (
        "; pictures on their site, none here: " + ", ".join(missed) if missed else "")


def state_of(key):
    """[(ok, needed before opening, what)] from the files alone."""
    s, page, out = rd("index.html"), rd(key, "index.html") if os.path.exists(P(key, "index.html")) else "", []
    has = lambda *a: os.path.exists(P(*a))
    m = re.search(rf"(?m)^  (\w+): \{{ code: .*base: '/{key}'", s); code = m.group(1) if m else "?"
    listed = bool(re.search(r"(?m)^LISTED = True", rd(f"city_{key}.py")))
    add = lambda ok, need, what: out.append((bool(ok), need, what))
    add(m and re.search(rf"CITY_PATHS = \[[^\]]*'{key}'", s) and f'data-city="{code}"' in s and f".city-dot-{code}{{" in s, True, "address, app switch and city menu")
    add(page, True, "its page")
    add(re.search(rf"CITIES = \[[^\]]*'{key}'", rd("404.html")), True, "old and moved links find the city (404 page)")
    add(has(".github", "workflows", key + ".yml"), True, "nightly listings job")
    sql = "".join(rd("supabase", f) for f in os.listdir(P("supabase")) if f.startswith("schema-band-alerts"))
    add(f"'/{key}/new-acts.json'" in sql, True, "band alerts file")
    n, rooms, resale, tm = 0, 0, 0, 0
    if has(key, "shows.json"):
        shows = json.load(open(P(key, "shows.json"), encoding="utf-8")).get("shows") or []
        n, rooms = len(shows), len({x.get("venue") for x in shows})
        resale, tm = sum(bool(x.get("resaleUrl")) for x in shows), sum(bool(x.get("affiliateUrl")) for x in shows)
    import cities
    add(n >= cities.min_shows(key, HERE), True, f"listings: {n:,} shows at {rooms} rooms")
    ca = bool(re.search(rf"(?m)^  {code}: .*country: 'CA'", s))   # ticketmaster.ca links stay plain until our account is known to be paid for them
    add(resale and (tm or ca), True, f"paid ticket links: {tm} Ticketmaster, {resale} resale" + (" (ticketmaster.ca: plain links, not confirmed as paid)" if ca and not tm else ""))
    import same_names
    bad = [f"{n} {what}" for _c, n, what in same_names.wrong_city(same_names.rooms(HERE), only=key)]
    add(not bad and same_names.one_room_matches(HERE), True, "rooms that share a name with another city's have their own address" + "".join("; " + b for b in bad))
    ok, what = pictures(key)
    add(ok, True, what)
    add(has(key, "archive.json"), True, "past shows kept")
    add(re.search(r"(?m)^MIN_SHOWS\s*=", rd(f"city_{key}.py")), True, "feed alarm floor (MIN_SHOWS)")
    add(re.search(r'SOURCES = \[\n\s+[^\s\]]', rd(f"city_{key}.py")), True, "rooms' own calendars (SOURCES)")
    add(has("mast", key + ".svg") and has("mast", key + "-short.svg") and re.search(rf"var MAST = \{{.*\b{key}: \[", s), True, "city name lettering in the masthead (show Nick first)")
    add(has("og", key, f"og-{key}.jpg"), True, f"link picture (og/{key}/og-{key}.jpg)")
    d = rd("history", "day_page.py"); L = f'"{const(key, "LABEL").upper()}": ('
    add(d.count(L) >= 2 and has("og", key, "raindrop-bg.jpg"), True, "On This Day colors and raindrop scene")
    e = json.load(open(P("history", key + ".json"), encoding="utf-8"))["entries"] if has("history", key + ".json") else []
    add(e, False, f"On This Day stories: {len(e)}")
    add(re.search(r"TONIGHT_ROOMS\s*=\s*\[\s*\[", rd(f"city_{key}.py")), True, "rooms for the daily TONIGHT post (TONIGHT_ROOMS)")
    add(re.search(r"FAR_ROOMS\s*=\s*\{", rd(f"city_{key}.py")), False, "Further Out rooms (FAR_AREAS, FAR_ROOMS)")
    add(has(key, "festivals.json"), False, "festivals (<key>/festivals.json)")
    add(re.search(rf"GHOSTS_{code.upper()}\b", s), False, "closed rooms to find (ghost venues)")
    if listed:
        add("noindex" not in page and f"'{code}'" in re.search(r"WEB_CITIES = \[(.*?)\]", s).group(1) and f'href="/{key}/"' in s
            and f"/{key}/sitemap.xml" in rd("robots.txt"), True, "public: Google, footer, app links")
    return listed, out


def check(key):   # what each open city runs every day: NEW_CITY.md, section 7
    listed, rows = state_of(key)
    print(f"{const(key, 'LABEL')} ({'public' if listed else 'private'})")
    for ok, need, what in rows:
        print(("  ready    " if ok else "  MISSING  " if need else "  later    ") + what)
    return 1 if any(need and not ok for ok, need, _ in rows) else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    todo = {"start": (start, 8), "readers": (readers_for, 1), "check": (check, 1), "cards": (cards, 1), "open": (open_city, 1), "lettering": (lettering, 3)}
    if not a or a[0] not in todo or len(a) - 1 != todo[a[0]][1]:
        print(__doc__)
        sys.exit(2)
    if a[0] != "start" and not os.path.exists(P(f"city_{a[1]}.py")):
        sys.exit(f"no city_{a[1]}.py")
    if a[0] == "open" and walk(a[1]):
        sys.exit("Not opened: fix what the walk-through found first (Nick, Dec 31 2026).")
    rc = todo[a[0]][0](*a[1:])
    sys.exit(walk(a[1]) or rc if a[0] == "check" else rc)
