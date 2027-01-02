"""Vancouver BC: the city file for build_city.py (private build, started 2027-01-02 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "vancouverbc"
LABEL = "Vancouver BC"
TZ = "America/Vancouver"
BASE = "/vancouverbc"
REGION = "BC"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('V3', 'V4', 'V5', 'V6', 'V7')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "Queen Elizabeth Theatre - Vancouver": "Queen Elizabeth Theatre", "Orpheum Theatre - Vancouver": "The Orpheum", "BC Place Stadium": "BC Place", "Under the Big Top at Concord Pacific Place": "Concord Pacific Place",
    "Doug Mitchell Thunderbird Sports Centre": "Thunderbird Arena", "The Centre in Vancouver for Performing Arts": "The Centre in Vancouver", "Harbour Event Centre": "Harbour Event Centre",
    "Great Canadian Casino Vancouver": "Great Canadian Casino Vancouver", "River Rock Casino": "River Rock Casino", "The Show Theatre at River Rock Casino Resort": "River Rock Casino",
    "Hollywood Theatre - Vancouver": "Hollywood Theatre Vancouver", "Malkin Bowl - Stanley Park": "Malkin Bowl", "Holland Park - Surrey": "Holland Park", "The Key - Vancouver": "The Key",
}
PICK_ROOMS = {"Rogers Arena", "BC Place", "Freedom Mobile Arch", "Pacific Coliseum", "PNE Forum", "Thunderbird Arena", "The Orpheum", "Queen Elizabeth Theatre", "Malkin Bowl", "Commodore Ballroom",
              "Vogue Theatre", "The Pearl", "Hollywood Theatre Vancouver", "Rickshaw Theatre", "Biltmore Cabaret", "Fox Cabaret", "Fortune Sound Club", "Harbour Event Centre", "Chan Centre"}          # the big rooms, for Nick's Picks
# The daily TONIGHT post, biggest first.
TONIGHT_ROOMS = [
    ["BC Place", "Rogers Arena", "Freedom Mobile Arch", "Pacific Coliseum", "Thunderbird Arena", "PNE Forum", "Queen Elizabeth Theatre", "The Orpheum"],
    ["Commodore Ballroom", "Malkin Bowl", "Vogue Theatre", "The Centre in Vancouver", "Chan Centre", "Harbour Event Centre", "Hollywood Theatre Vancouver"],
    ["Rickshaw Theatre", "The Pearl", "Biltmore Cabaret", "Fox Cabaret", "Fortune Sound Club", "The Cobalt Cabaret", "WISE Hall"],
    ["Frankie's Jazz Club", "Guilt & Company", "Mel Lehan Hall", "Village Studios", "2nd Floor Gastown", "The Painted Ship", "The Heatley", "Little Mountain Gallery", "Celebrities Nightclub"],
]
TONIGHT_COLORS = ((191, 58, 34), (12, 44, 82))   # a freighter-red ticket, the inlet after dark
TONIGHT_ACCENT = (191, 238, 228)
FAR_AREAS = [("Abbotsford", "49.0504,-122.3045", 9), ("Squamish", "49.7016,-123.1558", 9)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"Abbotsford Centre", "Brackendale Art Gallery", "Chilliwack Cultural Centre"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "49.2812,-123.1187"
RADIUS = 25
MIN_SHOWS = 300             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "2nd Floor Gastown": ("Gastown", "300 Water St, Vancouver, BC V6B 1B6", "https://www.waterstreetcafe.ca/2nd-floor-gastown"),
    "The American": ("Main Street Station", "926 Main St, Vancouver, BC V6A 2W1", ""),
    "BC Place": ("Downtown", "777 Pacific Blvd, Vancouver, BC V6B 4Y8", "https://www.bcplace.com/"),
    "Bell Performing Arts Centre": ("Surrey", "6250 144 St, Surrey, BC V3X 1A1", "https://www.bellperformingartscentre.com/"),
    "Biltmore Cabaret": ("Mount Pleasant", "2755 Prince Edward St, Vancouver, BC", "https://www.biltmorecabaret.com/"),
    "Blue Frog Studios": ("White Rock", "1328 Johnston Rd, White Rock, BC", "https://bluefrogstudios.ca/"),
    "Celebrities Nightclub": ("Davie Village", "1022 Davie St, Vancouver, BC V6E 1M3", "https://www.celebritiesnightclub.com/"),
    "The Centre in Vancouver": ("Downtown", "777 Homer St, Vancouver, BC V6B 2W1", ""),
    "Chan Centre": ("UBC", "6265 Crescent Rd, Vancouver, BC V6T 1Z1", "https://chancentre.com/"),
    "The Cobalt Cabaret": ("Strathcona", "917 Main St, Vancouver, BC V6A 2V8", "https://www.thecobalt.ca/"),
    "Commodore Ballroom": ("Granville Strip", "868 Granville St, Vancouver, BC V6Z 1K3", "https://www.commodoreballroom.com/"),
    "Fortune Sound Club": ("Chinatown", "147 E Pender St, Vancouver, BC V6A 1T6", "https://www.fortunesoundclub.com/"),
    "Fox Cabaret": ("Mount Pleasant", "2321 Main St, Vancouver, BC V5T 3C9", "https://www.foxcabaret.com/"),
    "Frankie's Jazz Club": ("Downtown", "755 Beatty St, Vancouver, BC V6B 2M4", "https://www.frankiesjazzclub.ca/"),
    "Freedom Mobile Arch": ("Hastings Park", "2901 E Hastings St, Vancouver, BC V5K 5J1", "https://www.pne.ca/"),
    "Great Canadian Casino Vancouver": ("Coquitlam", "2080 United Blvd, Coquitlam, BC V3K 6W3", "https://www.greatcanadiancasinovancouver.com/"),
    "Guilt & Company": ("Gastown", "1 Alexander St, Vancouver, BC V6A 1B2", "https://www.guiltandcompany.com/"),
    "Harbour Event Centre": ("Downtown", "750 Pacific Blvd, Vancouver, BC V6B 5E7", "https://www.harbourconventioncentre.com/"),
    "The Heatley": ("Strathcona", "696 E Hastings St, Vancouver, BC V6A 1R1", "https://heatley.ca/"),
    "Hollywood Theatre Vancouver": ("Kitsilano", "3123 W Broadway, Vancouver, BC V6K 2H2", "https://www.hollywoodtheatre.ca/"),
    "Little Mountain Gallery": ("Gastown", "110 Water St, Vancouver, BC V6B 1B2", "https://littlemountaingallery.ca/"),
    "Malkin Bowl": ("Stanley Park", "610 Pipeline Rd, Vancouver, BC V6G 1Z4", "https://malkinbowl.com/"),
    "Mel Lehan Hall": ("Kitsilano", "3214 W 10th Ave, Vancouver, BC V6K 2L2", "https://www.roguefolk.bc.ca/concerts/"),
    "North Country Club": ("Strathcona", "711 E Hastings St, Vancouver, BC V6A 1R3", ""),
    "The Orpheum": ("Downtown", "601 Smithe St, Vancouver, BC V6B 3L4", "https://vancouvercivictheatres.com/"),
    "PNE Forum": ("Hastings Park", "2901 E Hastings St, Vancouver, BC V5K 5J1", "https://www.pne.ca/"),
    "Pacific Coliseum": ("Hastings Park", "100 N Renfrew St, Vancouver, BC V5K 3N7", "https://www.pne.ca/"),
    "The Painted Ship": ("Kitsilano", "2884 W Broadway, Vancouver, BC V6K 2G7", "https://www.thepaintedship.ca/events"),
    "The Pearl": ("Granville Strip", "881 Granville St, Vancouver, BC V6Z 1L1", "https://thepearlvancouver.com/"),
    "Queen Elizabeth Theatre": ("Downtown", "630 Hamilton St, Vancouver, BC V6B 5N6", "https://vancouvercivictheatres.com/"),
    "Rickshaw Theatre": ("Downtown Eastside", "254 E Hastings St, Vancouver, BC V6A 1P1", "https://rickshawtheatre.com/"),
    "Rio Theatre": ("Commercial Drive", "1660 E Broadway, Vancouver, BC V5N 1W1", "https://riotheatre.ca/"),
    "River Rock Casino": ("Richmond", "8811 River Rd, Richmond, BC V6X 3P8", "https://www.riverrock.com/"),
    "Rogers Arena": ("Downtown", "800 Griffiths Way, Vancouver, BC V6B 6G1", "https://rogersarena.com/"),
    "The Roxy": ("Granville Strip", "932 Granville St, Vancouver, BC V6Z 1L2", "https://www.roxyvan.com/"),
    "Thunderbird Arena": ("UBC", "6066 Thunderbird Blvd, Vancouver, BC V6T 1Z3", "https://thunderbirdarena.ubc.ca/"),
    "Vancouver Playhouse": ("Downtown", "600 Hamilton St, Vancouver, BC V6B 2P1", "https://vancouvercivictheatres.com/"),
    "Village Studios": ("Davie Village", "1024 Davie St, Vancouver, BC V6E 1M3", "https://thisisblueprint.com/events"),
    "Vogue Theatre": ("Granville Strip", "918 Granville St, Vancouver, BC V6Z 1L2", "https://www.voguetheatre.com/"),
    "WISE Hall": ("Commercial Drive", "1882 Adanac St, Vancouver, BC V5L 2E2", "https://www.wisehall.ca/"),
}
TM_ALIASES = {              # Ticketmaster's (and the promoters') spelling -> the name above
    "BILTMORE CABARET": "Biltmore Cabaret", "The Biltmore Cabaret": "Biltmore Cabaret", "Biltmore": "Biltmore Cabaret", "Celebrities": "Celebrities Nightclub", "Chan Centre for the Performing Arts": "Chan Centre",
    "Casino Vancouver": "Great Canadian Casino Vancouver", "Cobalt": "The Cobalt Cabaret", "The Cobalt": "The Cobalt Cabaret", "The Fox Cabaret": "Fox Cabaret", "Fortune Sound": "Fortune Sound Club", "Fortune": "Fortune Sound Club",
    "Hollywood Theatre": "Hollywood Theatre Vancouver", "The Hollywood Theatre": "Hollywood Theatre Vancouver", "Orpheum Theatre": "The Orpheum", "The Orpheum": "The Orpheum", "Orpheum": "The Orpheum",
    "RIO Theatre on Broadway": "Rio Theatre", "Rio Theatre": "Rio Theatre", "River Rock Casino Resort": "River Rock Casino", "River Rock Show Theatre": "River Rock Casino",
    "ST. JAMES COMMUNITY SQUARE": "Mel Lehan Hall", "St James Community Square": "Mel Lehan Hall", "St. James Community Square": "Mel Lehan Hall", "Mel Lehan Hall at St. James": "Mel Lehan Hall", "St. James Hall": "Mel Lehan Hall",
    "The WISE Hall": "WISE Hall", "The Wise Hall": "WISE Hall", "Wise Hall": "WISE Hall", "The Pearl": "The Pearl", "Pearl": "The Pearl", "The Vogue Theatre": "Vogue Theatre", "Vogue": "Vogue Theatre",
    "The Rickshaw Theatre": "Rickshaw Theatre", "UBC - Doug Mitchell Thunderbird Sports Centre": "Thunderbird Arena", "Doug Mitchell Thunderbird Sports Centre": "Thunderbird Arena",
    "Harbour Event and Convention Centre": "Harbour Event Centre", "Harbour Event & Convention Centre": "Harbour Event Centre", "Harbour Convention Centre": "Harbour Event Centre", "Vancouver Playhouse Theatre": "Vancouver Playhouse",
    "Holland Park, Surrey": "Holland Park", "The Roxy": "The Roxy", "The Roxy Cabaret": "The Roxy", "Malkin Bowl - Stanley Park": "Malkin Bowl", "The Commodore Ballroom": "Commodore Ballroom",
}
ZIP_HOODS = {"V6A": "Strathcona", "V6B": "Downtown", "V6Z": "Downtown", "V6E": "West End", "V6G": "West End", "V6C": "Downtown", "V5T": "Mount Pleasant", "V5Y": "Mount Pleasant", "V5L": "Commercial Drive", "V5N": "Commercial Drive",
             "V5K": "Hastings Park", "V6K": "Kitsilano", "V6J": "Kitsilano", "V6H": "Granville Island", "V6T": "UBC", "V5V": "Main Street"}                 # start of the postal code -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = _re.compile(r"(?i)\bbellingham\b|mount baker|silver reef|northern quest")   # across the border is another country, and another site's territory
AEG_IDS = {}


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"(?i)\s*[-,]\s*(Vancouver BC|BC|Vancouver|Vancouver,\s*BC)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:3].upper(), "Vancouver") if c.lower() in ("vancouver", LABEL.lower(), "") else c


# ---- shared helpers (Austin's: dates, clocks, rows; Salt Lake City's: a room's 24-hour stamps) ----
def _a():
    import city_austin
    return city_austin


def _b():
    import city_bayarea
    return city_bayarea


_SKIP = _re.compile(r"(?i)karaok[ei]|\btrivia\b|\bbingo\b|\bpoker\b|\bclosed\b|private (?:event|party|function)|\bworkshop\b|\bclass(?:es)?\b|gift card|male revue|\bauditions?\b|\bufc\b|\brecital\b|watch party|"
                    r"wrestling|screening|double feature|\(\d{4}\)|\bmovie\b|paint night|craft circle|speed dating|date my mate|drop-in|\brental\b|open house|tattoo|flea market|members only")


def _out(items, today, comedy=False):
    return _b()._out([i for i in items if i[3] and i[1] and not _SKIP.search(i[3])], today, comedy)


def _with(title, sup):
    sup = _re.sub(r"(?i)^\s*(?:with|w/|&)\s+|^(?:with )?(?:special )?guests?\W*(?:tba)?$", "", sup or "").strip()
    return f"{title} (w/ {sup})" if sup and sup.lower() not in title.lower() else title


def _iso(s):
    """'2027-01-02T19:30:00-07:00' -> (date, '7:30 PM'). The clock on the page is the clock on the wall."""
    import city_saltlakecity
    return city_saltlakecity._iso(s)


def parse_rickshaw(text, today):
    """The Rickshaw's own list. It gives no times."""
    a, items = _a(), []
    for c in a._soup(text).select("article.listing_block"):
        link, im, buy = c.select_one(".listing_title a[href]"), c.select_one("img[src]"), c.select_one("a.listing_link[href]")
        if link:
            items.append(("Rickshaw Theatre", a._day(_re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", a._txt(c.select_one(".listing_date"))), today), "", _with(a._txt(link), a._txt(c.select_one(".listing_presented"))), link["href"],
                          _re.sub(r"-\d+x\d+(?=\.\w+$)", "", im["src"]) if im else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


_FILM = _re.compile(r"(?i)anniversary (?:celebration|screening)|\bfilms?\b|sing-?along|in 35mm|\bvs\.? (?:the )?(?:canucks|whitecaps)|super bowl|world cup")


def parse_hollywood(text, today):
    """The Hollywood on Broadway: shows and old films share one list; the films stay out."""
    a, items = _a(), []
    for c in a._soup(text).select(".event_item-2"):
        link, im, buy, t = c.select_one("a[href^='/events/']"), c.select_one("img[src]"), c.select_one("a.button[href^=http]"), a._txt(c.select_one("[fs-cmsfilter-field=name]"))
        kinds = a._txt(c.select_one(".event7_meta-wrapper"))
        if not link or _FILM.search(t) or _re.search(r"(?i)\bfilm\b|sports|theatre", kinds):
            continue
        d = a._txt(c.select_one(".event7_date-wrapper"))
        items.append(("Hollywood Theatre Vancouver", a._day(d, today), "", t, "https://www.hollywoodtheatre.ca" + link["href"], im["src"] if im else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


def parse_harbour(text, today):
    """Harbour Event Centre (two dance floors, one address)."""
    a, items = _a(), []
    for c in a._soup(text).select(".swiper-slide.pf-container"):
        when = a._txt(c.select_one(".ticket-venue.date"))
        bg, buy = c.select_one(".card__img-container[style*=url]"), c.select_one("a.tickets[href^=http]")
        t = a._txt(c.select_one(".ticket-name"))
        pic = _re.search(r"url\(['\"]?([^'\")]+)", bg["style"]) if bg else None
        items.append(("Harbour Event Centre", a._day(when, today), a._clock(when), t, buy["href"] if buy else "https://www.harbourconventioncentre.com/", pic.group(1) if pic else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


def _ld_events(text):
    """Every Event in a page's search-engine data, loose or inside a list."""
    import json as _json
    for s in _a()._soup(text).select("script[type='application/ld+json']"):
        try:
            data = _json.loads(s.string or "", strict=False)
        except Exception:
            continue
        todo = [data]
        while todo:
            x = todo.pop(0)
            if isinstance(x, list):
                todo += x
            elif isinstance(x, dict):
                if str(x.get("@type") or "").endswith("Event"):
                    yield x
                todo += [v for k, v in x.items() if k in ("@graph", "itemListElement", "item", "subEvent")]


def parse_lmg(text, today):
    """Little Mountain Gallery, comedy every night in Gastown."""
    a, items = _a(), []
    for e in _ld_events(text):
        d, t = _iso(e.get("startDate"))
        pic = e.get("image") or ""
        offers = e.get("offers") or {}
        offers = offers[0] if isinstance(offers, list) and offers else offers
        name = a._sv()._unhtml(e.get("name") or "").strip()
        if not _re.search(r"(?i)cancel", str(e.get("eventStatus") or "")) and not _re.search(r"(?i)\bjam\b|class|course", name):
            items.append(("Little Mountain Gallery", d, t, name, e.get("url") or "https://littlemountaingallery.ca/schedule/", pic[0] if isinstance(pic, list) and pic else pic, "", "", offers.get("url") or ""))
    return _out(items, today, comedy=True)


def parse_timbre(text, today):
    """Timbre Concerts, who book many of the city's rooms: their list fills in support acts and pictures."""
    a, items = _a(), []
    for c in a._soup(text).select(".event_item"):
        link, im, t = c.select_one("a.blog34_title-link[href]"), c.select_one("img[src]"), a._txt(c.select_one(".headliner")).strip("\u200d\u200b ")
        lines = [a._txt(x) for x in c.select("div") if not x.select("div") and a._txt(x)]
        day = next((x for x in lines if _re.match(r"(?i)(?:mon|tues|wednes|thurs|fri|satur|sun)day, ", x)), "")
        where = next((x for x in lines if _re.search(r"(?i), (?:vancouver|surrey|burnaby)\b", x)), "")
        room = clean_tm_venue(where.split(",")[0])
        sup = next((x for x in lines if _re.match(r"(?i)with ", x)), "")
        if link and room in VENUES:
            items.append((room, a._day(day, today), "", _with(t.title() if t.isupper() and len(t) > 5 else t, sup), "https://www.timbreconcerts.com" + link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_blueprint(text, today):
    """Blueprint (Village Studios, Fortune, Celebrities and the big dance nights): its Vancouver shows."""
    import json as _json
    import datetime as _dt
    a, items = _a(), []
    m = _re.search(r'(?s)__NEXT_DATA__"[^>]*>(.*?)</script>', text or "")
    for e in (_json.loads(m.group(1))["props"]["pageProps"].get("allEvents") or []) if m else []:
        room = clean_tm_venue(_re.sub(r", (?:Surrey|Vancouver).*$", "", (e.get("location_name") or "").strip()))
        if not _re.match(r"(?i)van|sry|surrey", e.get("city") or "") or room not in VENUES or not e.get("date"):
            continue
        name = _re.sub(r"(?i)\s*\((?:vancouver|yvr)\)\s*$|^(?:blueprint|propagate)(?: events)? pres(?:ents|\.)?:?\s*", "", e.get("name") or "").strip()
        pics = [e.get("thumbnail") or ""] + [x for x in e.get("thumbnailFallbacks") or [] if "airtable" not in x]
        page = "https://thisisblueprint.com/events/" + e["handle"] if e.get("handle") else "https://thisisblueprint.com/events"
        items.append((room, _dt.date.fromisoformat(e["date"][:10]), "", name.title() if name.isupper() and len(name) > 5 else name, page, next((p for p in pics if p.startswith("http")), ""), "", "", ""))
    return _out(items, today)


def parse_rogue(text, today):
    """The Rogue Folk Club's concerts, at Mel Lehan Hall and now and then elsewhere."""
    a, items, site = _a(), [], "https://www.roguefolk.bc.ca"
    for c in a._soup(text).select(".show-details"):
        link, when = c.select_one("h2 a[href]"), a._txt(c.select_one(".show-datetime"))
        room = clean_tm_venue(_re.sub(r"\s+i$", "", a._txt(c.select_one(".show-venue"))).strip())
        if not link or room not in VENUES:
            continue
        box = c
        for _ in range(4):
            box = box.parent or box
            if box.select_one(".show-pic img[src]"):
                break
        im = box.select_one(".show-pic img[src]") if len(box.select(".show-details")) == 1 else None
        price = _re.search(r"\$\d+", a._txt(c.select_one(".show-tickets")))
        items.append((room, a._day(when, today), a._clock(when), a._txt(link), site + link["href"], (site + im["src"].replace(" ", "%20")) if im else "", "", price.group(0) if price else "", ""))
    return _out(items, today)


SOURCES = [
    {"name": "Rickshaw Theatre (own list)", "parser": parse_rickshaw, "urls": ["https://rickshawtheatre.com/"]},
    {"name": "The Pearl (TicketWeb)", "parser": lambda t, d: _b().ticketweb("The Pearl")(t, d), "urls": ["https://thepearlvancouver.com/"]},
    {"name": "Hollywood Theatre Vancouver (own list)", "parser": parse_hollywood, "urls": ["https://www.hollywoodtheatre.ca/events"]},
    {"name": "Harbour Event Centre (own list)", "parser": parse_harbour, "urls": ["https://www.harbourconventioncentre.com/"]},
    {"name": "Little Mountain Gallery (own list)", "parser": parse_lmg, "urls": ["https://littlemountaingallery.ca/schedule/"]},
    {"name": "Mel Lehan Hall (Rogue Folk Club)", "parser": parse_rogue, "urls": ["https://www.roguefolk.bc.ca/concerts/"]},
    {"name": "Fox Cabaret (Squarespace)", "parser": readers.squarespace("Fox Cabaret", "https://www.foxcabaret.com/monthly-calendar-list"), "urls": ["https://www.foxcabaret.com/monthly-calendar-list?format=json"]},
    {"name": "Fortune Sound Club (Squarespace)", "parser": readers.squarespace("Fortune Sound Club", "https://www.fortunesoundclub.com/events"), "urls": ["https://www.fortunesoundclub.com/events?format=json"]},
    {"name": "Celebrities Nightclub (Squarespace)", "parser": readers.squarespace("Celebrities Nightclub", "https://www.celebritiesnightclub.com/events"), "urls": ["https://www.celebritiesnightclub.com/events?format=json"]},
    {"name": "Blueprint (own list)", "parser": parse_blueprint, "urls": ["https://thisisblueprint.com/events"]},
    {"name": "Timbre Concerts (own list)", "parser": parse_timbre, "urls": ["https://www.timbreconcerts.com/"]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# vancouverbc/captures/, and `python3 new_city.py readers vancouverbc` says which reader fits.
CAPTURE = [
    ("a1-city", "https://gateway.admitone.com/embed/live-events?city=Vancouver"),
    ("a1-vogue", "https://gateway.admitone.com/embed/live-events?venueId=5f2c38d8b49c2246483017d7"),
    ("guilt-t", "https://tockify.com/api/ngevent?max=200&calname=guiltandcompany&startms=1798848000000"),
    ("second-t", "https://tockify.com/api/ngevent?max=200&calname=2ndfloorgastown&startms=1798848000000"),
    ("roxy-j", "https://www.roxyvan.com/events?format=json"),
    ("heatley-j", "https://heatley.ca/events-calendar?format=json"),
    ("heatley-b", "https://heatley.ca/events-calendar", "browser"),
    ("ship-j", "https://www.thepaintedship.ca/events?format=json"),
    ("ship-b", "https://www.thepaintedship.ca/events", "browser"),
    ("redgate-t", "https://redgate.tv/tickets/"),
    ("harbour-c", "https://www.harbourconventioncentre.com/calendar"),
    ("infidels-j", "https://theinfidelsjazz.ca/wp-json/tribe/events/v1/events?per_page=50"),
    ("beaumont-j", "https://thebeaumontstudios.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("portside-c", "https://theportsidepub.com/calendar/"),
    ("anza-j", "https://www.anzaclub.org/new-events?format=json"),
    ("anza-e", "https://www.anzaclub.org/events-1?format=json"),
    ("tyrant-t", "https://www.tyrantstudios.com/tickets-schedule", "frames"),
    ("afterdark-g", "https://calendar.google.com/calendar/ical/comedy2go.ca%40gmail.com/public/basic.ics"),
    ("afterdark-u", "https://comedyafterdark.ca/upcoming-shows"),
    ("jfl-t", "https://jflvancouver.com/tickets/"),
    ("donegals-s", "https://www.spothopperapp.com/api/spots/891323/events"),
    ("donegals-l", "https://donegals.pub/live-music"),
    ("rio-b", "https://riotheatre.ca/calendar/", "browser"),
    ("bluefrog-p", "https://bluefrogstudios.ca/collections/concerts/products.json?limit=250"),
    ("civic-b", "https://vancouvercivictheatres.com/events/", "browser"),
    ("improv-m", "https://theimprovcentre.ca/monthly-calendar/"),
    ("improv-mb", "https://theimprovcentre.ca/monthly-calendar/", "browser"),
    ("bag", "https://brackendaleartgallery.com/whats-happening/", "browser"),
    ("massey-j", "https://www.masseytheatre.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("bluelight-e", "https://www.eventbrite.ca/o/blue-light-sessions-and-jumpattack-records-11058569886"),
    ("cobalt-j", "https://www.thecobalt.ca/calendar?format=json"),
    ("cobalt-b", "https://www.thecobalt.ca/calendar", "browser"),
    ("wise-b", "https://www.wisehall.ca/", "frames"),
    ("motn-b", "https://themotn.com/", "browser"),
    ("waldorf-b", "https://www.atthewaldorf.com/", "browser"),
    ("showcellar-b", "https://www.theshowcellar.com/", "browser"),
    ("tightrope-b", "https://www.tightropetheatre.com/", "browser"),
    ("bullys-b", "https://www.bullysstudios.ca/", "browser"),
    ("chwk-b", "https://www.chilliwackculturalcentre.ca/events", "browser"),
    ("pne-j", "https://www.pne.ca/wp-json/tribe/events/v1/events?per_page=50"),
    ("rogers-j", "https://rogersarena.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("frankies-t", "https://frankiesjazzclub.turntabletickets.com/"),
    ("fox-j", "https://www.foxcabaret.com/monthly-calendar-list?format=json"),
    ("fortune-j", "https://www.fortunesoundclub.com/events?format=json"),
    ("celebs-j", "https://www.celebritiesnightclub.com/events?format=json"),
    ("malkin-j", "https://malkinbowl.com/?format=json"),
    ("vso-b", "https://www.vancouversymphony.ca/concerts/", "browser"),
    ("bez-j", "https://bezartshub.com/events?format=json"),
    ("lmg-full", "https://littlemountaingallery.ca/full-calendar/"),
    ("kaymeek-c", "https://kaymeek.com/events/calendar/"),
    ("capu", "https://www.capilanou.ca/centre/whats-on/"),
    ("showcellar-e", "https://www.theshowcellar.com/events", "browser"),
    ("jokers-s", "https://www.showpass.com/o/jokers-canada/"),
    ("key-s", "https://www.showpass.com/o/the-key-vancouver/"),
    ("lanalous-h", "https://lanalous.com/"),
    ("lanalous-p", "http://www.lanalous.com/"),
    ("bell-e", "https://www.bellperformingartscentre.com/"),
    ("massey-l", "https://www.masseytheatre.com/events/category/theatre-events/"),
    ("songkick1", "https://www.songkick.com/metro-areas/27398-canada-vancouver"),
    ("mimi", "https://www.thecomedydepartment.com/shows/"),
    ("timbre-a", "https://www.timbreconcerts.com/shows"),
    ("modo-v", "https://www.modo-live.com/shows"),
    ("mrg", "https://themrggroup.com/"),
    ("casino-r", "https://www.riverrock.com/"),
    ("coastal-e", "https://www.coastaljazz.ca/events/"),
    ("evo", "https://evergreenculturalcentre.ca/events/"),
    ("act", "https://theactmapleridge.org/"),
    ("gateway-h", "https://www.gatewaytheatre.com/"),
    ("inlet-h", "https://www.portmoody.ca/inlettheatre"),
    ("surrey-c", "https://tickets.surrey.ca/"),
    ("westernfront-h", "https://westernfront.ca/"),
    ("sidewinder", "https://www.clovedalerodeo.com/"),
    ("nightowl", "https://www.comedydept.com/"),
    ("calabash", "https://www.calabashbistro.com/"),
    ("revel", "https://revelroom.ca/"),
    ("blarney", "https://theblarneystone.ca/"),
    ("doolins", "https://www.doolins.ca/"),
    ("lionsden", "https://www.lionsdencafe.ca/"),
]
