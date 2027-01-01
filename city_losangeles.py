"""Los Angeles: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "losangeles"
LABEL = "Los Angeles"
TZ = "America/Los_Angeles"
BASE = "/losangeles"
REGION = "CA"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('900', '902', '903', '904', '905', '906', '907', '908', '910', '911', '912', '913', '914', '915', '916', '917', '918')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "34.0522,-118.2437"
RADIUS = 25
MIN_SHOWS = 100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
}
TM_ALIASES = {}             # Ticketmaster's spelling -> the name above
ZIP_HOODS = {}              # ZIP -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = None        # a regex of rooms to leave out (casinos out of town, say)
AEG_IDS = {}


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\s*[-,]\s*(Los Angeles|CA|Los Angeles,\s*CA)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


# ---- shared helpers (Austin's and the Bay Area's: dates, clocks, rows) ----
def _a():
    import city_austin
    return city_austin


_SKIP = _re.compile(r"(?i)\bkaraok[ei]|\btrivia\b|\bbingo\b|figure drawing|record fair|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b|gift card|\bmovie night\b|\bgame night\b|wrestling")


def _out(items, today, comedy=False):
    a = _a()
    rows = a._rows([i for i in items if i[3] and not _SKIP.search(i[3])], today)
    far = str(today.replace(year=today.year + 1))[:10]          # last night's row read as next year's
    rows = [r for r in rows if r["date"] < str(int(far[:4])) + "-" + far[5:] and not (r["date"][5:] >= "12-30" and today.month == 1)]
    return a._comedy(rows) if comedy else rows


def parse_comedystore(text, today):
    """The Comedy Store's month pages: three rooms under one roof, each show with its own line-up."""
    a, items, seen = _a(), [], set()
    for c in a._soup(text).select(".show_row"):
        link, im = c.select_one(".show-title a[href*='/calendar/show/']"), c.select_one(".show_image img[src]")
        m = _re.search(r"/(\d{4}-\d\d-\d\d)t(\d\d)(\d\d)\d\d", link["href"]) if link else None
        if not m or link["href"] in seen:
            continue
        seen.add(link["href"])
        import datetime as _dt
        names = list(dict.fromkeys(a._txt(x) for x in c.select(".lineup-item a")))[:6]
        title = a._txt(link) + (f" (w/ {', '.join(names)})" if names else "")
        pic = (im.get("src") or "") if im else ""
        t = _dt.datetime(2000, 1, 1, int(m.group(2)), int(m.group(3)))
        items.append(("The Comedy Store", _dt.date.fromisoformat(m.group(1)), a._clock(t.strftime("%I:%M %p")), title, "https://thecomedystore.com" + link["href"],
                      "https:" + pic if pic.startswith("//") else pic, "21+", "", ""))
    return _out(items, today, True)


def _store_urls(today=None):
    import datetime as _dt
    d = today or _dt.date.today()
    return [f"https://thecomedystore.com/calendar/{(d.year * 12 + d.month - 1 + n) // 12}-{(d.month - 1 + n) % 12 + 1:02d}" for n in range(3)]


def parse_laughfactory(text, today):
    """The Laugh Factory, Hollywood only: each card has its moment in UTC and its line-up under the name."""
    import datetime as _dt
    from urllib.parse import parse_qs, urlsplit
    from zoneinfo import ZoneInfo
    a, items = _a(), []
    for c in a._soup(text).select("article[class*=_card]"):
        t, h, link, im = c.select_one("time[datetime]"), c.select_one("h3"), c.select_one("a[href*='/clubs/hollywood/shows/']"), c.select_one("img[src]")
        if not t or not h or not link:
            continue
        when = _dt.datetime.fromisoformat(t["datetime"].replace("Z", "+00:00")).astimezone(ZoneInfo(TZ))
        who = a._txt(c.select_one("p[class*=_description]")).strip(" !.")
        names = [x for x in _re.split(r",\s*(?:and\s+)?|\s+and\s+", who) if x]      # a line-up, not a blurb: nothing but names
        who = ", ".join(names) if len(names) > 1 and all(_re.match(r"[A-Z]", x) and len(x.split()) <= 4 for x in names) else ""
        title = _re.sub(r"(?i)\s*\d{1,2}(?::\d\d)?\s*[ap]m\s*$", "", a._txt(h))
        pic = (parse_qs(urlsplit(im["src"]).query).get("url") or [im["src"]])[0] if im else ""
        tix = c.select_one("a[href*='eventbrite.com']")
        items.append(("Laugh Factory", when.date(), a._clock(when.strftime("%I:%M %p")), title + (f" (w/ {who})" if who else ""), "https://www.laughfactory.com" + link["href"],
                      pic if pic.startswith("http") else "", "", "", tix["href"] if tix else ""))
    return _out(items, today, True)


def parse_ucb(text, today):
    """Upright Citizens Brigade: its Franklin and Annex stages, not its classes or livestreams from New York."""
    a, items = _a(), []
    for c in a._soup(text).select(".wpgb-card-inner"):
        link, im, when = c.select_one(".ucb-event-post-title a[href]"), c.select_one("img[src]"), a._txt(c.select_one(".event-post-date"))
        if not link or "LA" not in a._txt(c.select_one(".ucb-event-post-location")):
            continue
        day, _, clock = when.partition("@")
        items.append(("UCB Franklin" if "FRANKLIN" in a._txt(c.select_one(".ucb-event-post-location")).upper() else "UCB Annex",
                      a._day(_re.sub(r"^\w+day, ", "", day.strip()), today), a._clock(clock), a._txt(link), link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today, True)


def parse_lodgeroom(text, today):
    """Lodge Room's page carries its own list: eventObjects.push({...})."""
    import json as _json
    a, items = _a(), []
    for m in _re.finditer(r"eventObjects\.push\((\{.*?\})\);", text or "", _re.S):
        try:
            e = _json.loads(m.group(1), strict=False)
        except ValueError:
            continue
        if "lodge room" not in (e.get("venue") or "").lower():     # it also sells nights at other rooms
            continue
        mon, d, y = (e.get("eventDate") or "0/0/0").split(" ")[0].split("/")
        sup = ", ".join(e.get("additionalArtists") or [])
        import datetime as _dt
        import html as _html
        title = _html.unescape(", ".join(e.get("mainArtist") or []) + (f" (w/ {sup})" if sup else ""))
        items.append(("Lodge Room", _dt.date(int(y), int(mon), int(d)) if int(y) else None, a._clock(" ".join(e["eventDate"].split(" ")[1:])), title, e.get("link") or "", e.get("image") or "", "", "", ""))
    return _out(items, today)


def parse_redwood(text, today):
    a, items = _a(), []
    for link in a._soup(text).select("a[href^='/shows/']"):
        line, im = a._txt(link), link.select_one("img[alt]")
        m = _re.search(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2} \d{1,2})\s*Doors\s+(\d{1,2}(?::\d\d)?\s*[ap]m)", line)
        if m and im:
            pic = im.get("src") or ""
            price = _re.search(r"\$\d+", line)
            items.append(("The Redwood Bar", a._day(m.group(1), today), a._clock(m.group(2)), im["alt"], "https://theredwoodbar.com" + link["href"],
                          "https://theredwoodbar.com" + pic.split("?")[0] if pic.startswith("/") else pic, a._sv()._norm_age(line), price.group(0) if price else "", ""))
    return _out(items, today)


def parse_westside(text, today):
    """Westside Comedy Theater, Santa Monica: its Eventbrite list. The stamp says UTC but holds the local hour."""
    import datetime as _dt
    a, items = _a(), []
    for c in a._soup(text).select("article.wfea-card-list-item"):
        link, t, im = c.select_one(".eaw-title a[href]"), c.select_one("time[datetime]"), c.select_one("img[src]")
        if link and t:
            when = _dt.datetime.fromisoformat(t["datetime"])
            items.append(("Westside Comedy Theater", when.date(), a._clock(when.strftime("%I:%M %p")), a._txt(link), "https://westsidecomedy.com" + link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today, True)


def parse_bellwether(text, today):
    a, items, seen = _a(), [], set()
    for h in a._soup(text).select("h2.show-title"):
        box, link = h.find_parent(class_="large-8"), h.find_parent("a")
        when = a._txt(box.select_one(".time-show")) if box else ""
        m = _re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", when)
        if not m or not link or link["href"] in seen:
            continue
        seen.add(link["href"])
        tm, sup = _re.search(r"(?i)show:\s*(\d{1,2}:\d\d\s*[ap]m)", when), a._txt(box.select_one(".support"))
        items.append(("The Bellwether", a._day(m.group(1), today), a._clock(tm.group(1)) if tm else "", a._txt(h) + (f" (w/ {sup})" if sup else ""), link["href"], "", "", "", ""))
    return _out(items, today)


def _tw(room):
    import city_bayarea
    return city_bayarea.ticketweb(room)


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# losangeles/captures/, and `python3 new_city.py readers losangeles` says which reader fits.
CAPTURE = [
    ("comedy-store", "https://thecomedystore.com/calendar/2027-01"), ("comedy-store-day", "https://thecomedystore.com/calendar/day/2027-01-09"),
    ("laugh-factory", "https://www.laughfactory.com/clubs/hollywood/shows"), ("ucb-month", "https://ucbcomedy.com/shows/los-angeles/la-month-view/"),
    ("groundlings-cal", "https://purchase.groundlings.com/events"), ("groundlings", "https://www.groundlings.com/shows"),
    ("dynasty", "https://www.dynastytypewriter.com/calendar-opendate", "browser"), ("dynasty-cal", "https://calendar.dynastytypewriter.com/"),
    ("elysian-cal", "https://www.elysiantheater.com/calendar", "browser"), ("elysian-json", "https://www.elysiantheater.com/calendar?format=json"),
    ("lyric-hyperion", "https://www.lyrichyperion.com/tickets", "browser"), ("flappers", "https://www.flapperscomedy.com/site/calendar_test_2025.php"),
    ("haha", "https://hahacomedyclub.com/calendar"), ("ice-house", "https://icehousecomedy.com/", "browser"),
    ("comedy-chateau", "https://www.thecomedychateau.com/calendar"), ("westside", "https://westsidecomedy.com/tickets/"),
    ("crow", "https://www.crowcomedy.com/showsandtickets", "browser"), ("pack", "https://packtheater.com/shows", "browser"),
    ("largo", "https://www.largo-la.com/"), ("baby-battista", "https://www.babybattista.la/"),
    # music
    ("zebulon", "https://zebulon.la/", "browser"), ("gold-diggers", "https://gold-diggers.com/pages/events", "browser"),
    ("permanent-records", "http://roadhouse.permanentrecordsla.com/"), ("troubadour", "https://troubadour.com/"),
    ("sid-the-cat", "https://www.sidthecat.com/", "browser"), ("alexs-bar", "https://www.alexsbar.com/pages/shows", "browser"),
    ("world-stage", "https://www.theworldstage.org/events.html"), ("vibrato", "https://www.vibratogrilljazz.com/music?format=json"),
    ("mint", "https://themintla.com/events/", "browser"), ("genghis-cohen", "https://www.genghiscohen.com/events", "browser"),
    ("goldfish", "https://www.thegoldfishla.com/events", "browser"), ("goldfish-json", "https://www.thegoldfishla.com/events?format=json"),
    ("el-cid", "https://www.elcidsunset.com/events?format=json"), ("catch-one", "https://www.catch.one/events", "browser"),
    ("redwood", "https://theredwoodbar.com/calendar"), ("harvard-stone", "https://harvardandstone.com/calendar/", "browser"),
    ("viper", "https://www.viperroom.com/calendar.php"), ("2220", "https://2220arts.org/events", "browser"),
    ("paramount", "https://www.paramountla.com/events/", "browser"), ("1720", "https://1720.la/events/"),
    ("sam-first", "https://www.samfirstbar.com/upcoming-shows"), ("mccabes", "https://www.mccabes.com/concerts-landing/"),
    ("bellwether", "https://thebellwetherla.com/calendar/"), ("bourbon-room", "https://bourbonroomhollywood.com/", "browser"),
    ("greek", "https://www.lagreektheatre.com/events-tickets/"), ("hollywood-bowl", "https://www.hollywoodbowl.com/tickets-and-events/calendar", "browser"),
    ("ford", "https://www.theford.com/tickets-and-events/calendar", "browser"), ("catalina", "https://catalinajazzclub.com/calendar/"),
    ("avalon", "https://avalonhollywood.com/events"), ("vermont", "https://www.vermonthollywood.com/upcoming-events/"),
    ("moroccan", "https://themoroccan.com/calendar/"), ("baked-potato", "https://www.thebakedpotato.com/events-calendar/"),
    ("silverlake-lounge", "https://thesilverlakelounge.com/"), ("levitt", "https://levittlosangeles.org/"), ("airliner", "https://theairlinerla.com/"),
    ("hollywood-forever", "https://hollywoodforever.com/culture/"), ("alex-theatre", "https://www.alextheatre.org/", "browser"),
    ("broad-stage", "https://broadstage.org/tickets-shows/calendar/"),
]
