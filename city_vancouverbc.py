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
FAR_ROOMS = {"Rogers Forum", "Brackendale Art Gallery", "Chilliwack Cultural Centre", "Clarke Theatre", "Tradex"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "49.2812,-123.1187"
RADIUS = 25
MIN_SHOWS = 300             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "ANZA Club": ("Mount Pleasant", "3 W 8th Ave, Vancouver, BC V5Y 1M8", "https://www.anzaclub.org/new-events"),
    "Anvil Theatre": ("New Westminster", "777 Columbia St, New Westminster, BC V3M 1B6", "https://anviltheatre.ca/"),
    "Blue Light Studio": ("East Village", "1839 Franklin St, Vancouver, BC V5L 1P9", "https://www.eventbrite.ca/o/blue-light-sessions-and-jumpattack-records-11058569886"),
    "Chilliwack Cultural Centre": ("Chilliwack", "9201 Corbould St, Chilliwack, BC V2P 4A6", "https://www.chilliwackculturalcentre.ca/events"),
    "Clarke Theatre": ("Mission", "33700 Prentis Ave, Mission, BC V2V 2J7", ""),
    "LanaLou's": ("Railtown", "362 Powell St, Vancouver, BC V6A 1G4", ""),
    "Rogers Forum": ("Abbotsford", "33800 King Rd, Abbotsford, BC V2S 8H8", ""),
    "Tradex": ("Abbotsford", "1190 Cornell St, Abbotsford, BC V2T 6H5", "https://tradex.ca/"),
    "China Cloud": ("Chinatown", "524 Main St, Vancouver, BC V6A 2T9", ""),
    "Comedy After Dark": ("Gastown", "117 W Pender St, Vancouver, BC V6B 1S4", "https://comedyafterdark.ca/upcoming-shows"),
    "Donegal's Irish House": ("Surrey", "12054 96 Ave, Surrey, BC V3V 1W3", "https://donegals.pub/live-music"),
    "Hero's Welcome": ("Main Street", "3917 Main St, Vancouver, BC V5V 3P2", "https://heros-welcome.com/"),
    "The Improv Centre": ("Granville Island", "1502 Duranleau St, Vancouver, BC V6H 3S4", "https://theimprovcentre.ca/"),
    "Moberly Arts Centre": ("Sunset", "7646 Prince Albert St, Vancouver, BC V5X 3Z4", ""),
    "Red Gate Arts Society": ("Main Street Station", "1965 Main St, Vancouver, BC V5T 3C1", "https://redgate.tv/tickets/"),
    "Revue Stage": ("Granville Island", "1601 Johnston St, Vancouver, BC V6H 3R9", ""),
    "Shadbolt Centre": ("Burnaby", "6450 Deer Lake Ave, Burnaby, BC V5G 2J3", ""),
    "The Show Cellar": ("West End", "1755 Davie St, Vancouver, BC V6G 1W5", "https://www.thecomedydepartment.com/vancouver-shows/"),
    "The Stores": ("Granville Strip", "1006 Granville St, Vancouver, BC V6Z 1L5", ""),
    "Tightrope Theatre": ("Mount Pleasant", "2343 Main St, Vancouver, BC V5T 3C9", "https://www.tightropetheatre.com/"),
    "York Theatre": ("Commercial Drive", "639 Commercial Dr, Vancouver, BC V5L 3W3", "https://thecultch.com/"),
    "Zameen Art House": ("Granville Island", "1515 Anderson St, Vancouver, BC V6H 3R5", ""),
    "BlueShore at CapU": ("North Vancouver", "2055 Purcell Way, North Vancouver, BC V7J 3H5", "https://www.capilanou.ca/centre/whats-on/"),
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
    "Capilano University Centre for the Performing Arts": "BlueShore at CapU", "Shadbolt Centre for the Arts": "Shadbolt Centre", "Tightrope Impro Theatre": "Tightrope Theatre", "The Chan Centre": "Chan Centre", "The Improv Centre": "The Improv Centre",
    "Mel Lehan Hall at St James Hall": "Mel Lehan Hall", "Mel Lehan Hall at St James Square": "Mel Lehan Hall", "The China Cloud": "China Cloud", "Blue Light Sessions": "Blue Light Studio", "The York Theatre": "York Theatre",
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
MINOR = {"Concord Pacific Place", "The Key", "Holland Park"}   # summer and one-off spots: named here, no page of their own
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
                    r"wrestling|screening|double feature|\(\d{4}\)|\bmovie\b|paint night|craft circle|speed dating|date my mate|drop-in|\brental\b|open house|tattoo|flea market|members only|\bbfl \d|wrestlecore|^vimff|^tons of money|^the drowning girls")


def _out(items, today, comedy=False):
    return _b()._out([i for i in items if i[3] and i[1] and not _SKIP.search(i[3])], today, comedy)


def _with(title, sup):
    sup = _re.sub(r"(?i)^\s*(?:with|w/|&)\s+|^(?:with )?(?:special )?guests?\W*(?:tba)?$|^(?:special )?guests?\s+(?=[A-Z])", "", sup or "").strip()
    return f"{title} (w/ {sup})" if sup and sup.lower() not in title.lower() else title


def _iso(s):
    """'2027-01-02T19:30:00-07:00' -> (date, '7:30 PM'). The clock on the page is the clock on the wall."""
    import city_saltlakecity
    return city_saltlakecity._iso(s)


# The Rickshaw also lists the nights it puts on in other rooms. Its picture says so ("AT THE COBALT"), and its ticket
# link usually does; these two only say it in the picture.
_RICKSHAW_ELSEWHERE = {"boogie-belgique": "The Cobalt Cabaret", "strangelove-the-depeche-mode-experience-4": "Commodore Ballroom"}


def _rickshaw_room(link, buy):
    slug = link.rstrip("/").rsplit("/", 1)[-1]
    return _RICKSHAW_ELSEWHERE.get(slug) or ("LanaLou's" if "lanalou" in buy else "The Cobalt Cabaret" if _re.search(r"cobalt", buy) else "Rickshaw Theatre")


def parse_rickshaw(text, today):
    """The Rickshaw's own list. It gives no times."""
    a, items = _a(), []
    for c in a._soup(text).select("article.listing_block"):
        link, im, buy = c.select_one(".listing_title a[href]"), c.select_one("img[src]"), c.select_one("a.listing_link[href]")
        if link:
            items.append((_rickshaw_room(link["href"], buy["href"] if buy else ""), a._day(_re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", a._txt(c.select_one(".listing_date"))), today), "", _with(a._txt(link), a._txt(c.select_one(".listing_presented"))), link["href"],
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


# ---- the second batch of calendars (Jan 2 2027) ----
def parse_admitone(text, today):
    """AdmitOne sells the Vogue, the Biltmore and nights in many other rooms: one list for the whole city.
    sort_date is the show's own start, in world time; its price column says "Free" for everything."""
    import json as _json
    import datetime as _dt
    from zoneinfo import ZoneInfo
    a, items = _a(), []
    for e in _json.loads(text).get("events") or []:
        room, title = clean_tm_venue(e.get("venue")), _re.sub(r"(?i)\s+(?:live )?in vancouver$", "", (e.get("title") or "").strip())
        if e.get("cancelled") or room not in VENUES or not e.get("sort_date"):
            continue
        t = _dt.datetime.fromisoformat(e["sort_date"].replace("Z", "+00:00")).astimezone(ZoneInfo(TZ))
        items.append((room, t.date(), a._clock(t.strftime("%I:%M %p")), title, e.get("url") or "", e.get("event_image") or "", a._sv()._norm_age(e.get("age_limit") or ""), "Sold out" if e.get("sold_out") else "", e.get("url") or ""))
    return _out(items, today)


_AT_ROOM = _re.compile(r"(?i)^(?:playhouse|blueprint) pres(?:ents|\.)?:?\s*|\s*\(sold out\)$|^from [a-z ]+: (?=[A-Z])|\s*\bLIVE at 2nd Floor Gastown\b|^early show:\s*|^infidels jazz:\s*")


def _clean_titles(read, drop=""):
    """A ready-made reader with the room's own habits taken off the titles."""
    def go(text, today):
        rows = []
        for r in read(text, today):
            if (drop and _re.search(drop, r["title"])) or _SKIP.search(r["title"]) or r["date"] < today.isoformat() or _re.search(r"(?i)^([1-9]|1[01]):\d\d AM$", r.get("time") or ""):
                continue
            r["title"] = _AT_ROOM.sub("", r["title"]).strip()
            rows.append(r)
        return rows
    return go


def parse_sqs_month(room, site):
    """One month of a Squarespace calendar block (heatley.ca, thecobalt.ca)."""
    def read(text, today):
        import json as _json
        import datetime as _dt
        from zoneinfo import ZoneInfo
        a, items = _a(), []
        for e in _json.loads(text) or []:
            ms = e.get("startDate") or (e.get("structuredContent") or {}).get("startDate")
            if not ms:
                continue
            t, pic = _dt.datetime.fromtimestamp(ms / 1000, tz=ZoneInfo(TZ)), e.get("assetUrl") or ""
            items.append((room, t.date(), a._clock(t.strftime("%I:%M %p")), (e.get("title") or "").strip(), site + (e.get("fullUrl") or ""), pic if _re.search(r"(?i)\.(?:jpe?g|png|webp|gif)$", pic.split("?")[0]) else "", "", "", ""))
        return _out(items, today)
    return read


def _months(site, cid, n=3):
    def urls(today):
        out = []
        for i in range(n):
            y, m = divmod(today.year * 12 + today.month - 1 + i, 12)
            out.append(f"{site}/api/open/GetItemsByMonth?month={m + 1:02d}-{y}&collectionId={cid}")
        return out
    return urls


def parse_infidels(text, today):
    """Infidels Jazz puts on shows all over town; each says its room."""
    import json as _json
    a, items = _a(), []
    un = a._sv()._unhtml
    for e in _json.loads(text).get("events") or []:
        v = e.get("venue")
        room = clean_tm_venue(un((v or {}).get("venue") or "")) if isinstance(v, dict) else ""
        if room not in VENUES:
            continue
        d, t = _iso(e["start_date"].replace(" ", "T"))
        title = _re.sub(r"(?i)\s*(?:@|\bat)\s+(?:the\s+)?(?:hero's welcome|heatley|american|pearl|stores|china cloud|frankie's after dark|zameen art house|moberly arts centre|capu centre[\w ]*|jazz at the bolt)\b", "", un(e.get("title") or "").replace("\u2019", "'")).strip()
        items.append((room, d, t, _AT_ROOM.sub("", _re.sub(r"\s+", " ", title)), e.get("url") or "", (e.get("image") or {}).get("url") or "" if isinstance(e.get("image"), dict) else "", "", un(e.get("cost") or ""), "" if "facebook.com" in (e.get("website") or "") else e.get("website") or ""))
    return _out(items, today)


def parse_redgate(text, today):
    """Red Gate's ticket page: one box a show."""
    a, items = _a(), []
    pics = {}   # its flyers are named for their night: "jan_3_nuclear_disco_phrog.png"
    for m in _re.finditer(r"media/posters/([A-Za-z]{3})[a-z]*_(\d{1,2})_[^\"'\s>]+", text):
        pics.setdefault(a._day(f"{m.group(1).title()} {m.group(2)}", today), "https://redgate.tv/" + m.group(0))
    for c in a._soup(text).select("td"):
        h = c.select("h2")
        m = _re.match(r"(?i)\w+day,? (\w+ \d{1,2})(?:st|nd|rd|th)?:\s*(.+)", a._txt(h[0])) if len(h) == 1 else None
        if not m:
            continue
        lines = [a._txt(x) for x in c.select("h3")]
        doors, sup = next((x for x in lines if "oors" in x), ""), next((x for x in lines if _re.match("(?i)with ", x)), "")
        price, buy, name = _re.search(r"\$\d+", " ".join(lines)), c.select_one("a[href*='paypal.com']"), c.select_one("a[name]")
        title = m.group(2).strip()
        items.append(("Red Gate Arts Society", a._day(m.group(1), today), a._clock(doors), _with(title if title.isupper() is False or len(title) < 6 else title.title(), sup.title() if sup.isupper() else sup),
                      "https://redgate.tv/tickets/" + (f"#{name['name']}" if name else ""), pics.get(a._day(m.group(1), today), ""), "", price.group(0) if price else "", buy["href"] if buy else ""))
    return _out(items, today)


SHOP = "https://purchase.theimprovcentre.ca/EventAvailability?EventId="
IMPROV = [618, 671, 655, 7001, 651, 657, 11001, 4801, 5001, 4201]   # The Improv Centre's shows, by their number in its ticket shop. A new show needs its number here.


def parse_improv(text, today, number=""):
    """One show's page in The Improv Centre's ticket shop: every night it runs."""
    a, items = _a(), []
    soup = a._soup(text)
    h1 = soup.select_one("h1")
    name = _re.sub(r"[\u2122\u00ae]|\s+20\d\d$", "", a._txt(h1)).strip() if h1 else ""
    pic = next((i["src"] for i in soup.select("img[src*='system.spektrix.com']")), "")
    hs = soup.select("h2.event-item-title")
    for h in hs:
        near = []   # the words from this day to the next one
        for t in h.find_all_next(string=True):
            if t.find_parent("h2") in hs and t.find_parent("h2") is not h:
                break
            near.append(" ".join(t.split()))
        m = _re.search(r"(\w+ \d{1,2}, 20\d\d)\s*\|\s*(\d{1,2}:\d\d [AP]M)", " ".join(near))
        if not m or not name:
            continue
        which = next((x for x in near if _re.search(r"(?i)all teams|showcase| & ", x)), "") if name == "The Heat" else ""
        items.append(("The Improv Centre", a._day(m.group(1), today), a._clock(m.group(2)), name + (": " + _re.split(r" \| |: Players", _re.sub(r" \([^)]*\)", "", which))[0] if which else ""), SHOP + str(number), pic, "", "", ""))
    return _out(items, today, True)


def parse_roxy(text, today):
    """The Roxy's events page is one long poster: a date, who presents, the bands, the doors."""
    import json as _json
    a, items = _a(), []
    soup = a._soup(_re.sub(r"(?i)<br\s*/?>", "</p><p>", _json.loads(text).get("mainContent") or ""))
    pic, block = "", None
    blocks = []
    for el in soup.find_all(["img", "h1", "h2", "h3", "h4", "p", "a"]):
        if el.name == "img":
            pic = el.get("data-src") or el.get("src") or pic
            continue
        t = a._txt(el)
        m = _re.match(r"(?i)^(?:mon|tues|wednes|thurs|fri|satur|sun)day,? (\w+ \d{1,2})(?:st|nd|rd|th)?$", t)
        if m and (block is None or block["day"] != m.group(1)):
            block = {"day": m.group(1), "pic": pic, "lines": [], "buy": ""}
            blocks.append(block)
        elif block is not None and el.name == "a":
            block["buy"] = block["buy"] or (el["href"] if "showpass.com" in (el.get("href") or "").lower() else "")
        elif block is not None and t:
            block["lines"].append(t)
    for b in blocks:
        text_ = " | ".join(b["lines"])
        bands = next((x for x in b["lines"] if not _re.search(r"(?i)presents?\b|our new year|sold out|doors", x)), "")
        bands = _re.sub(r"(?i)\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day\b.*$", "", bands).strip()
        doors, price = _re.search(r"(?i)doors\s*@?\s*(\d{1,2}(?::\d\d)?\s*[ap]m)", text_), _re.search(r"\$\d+", text_)
        if bands and not _SKIP.search(bands):
            items.append(("The Roxy", a._day(b["day"], today), a._clock(doors.group(1)) if doors else "", _re.sub(r"\s*/\s*", " / ", bands.title() if bands.isupper() else bands), "https://www.roxyvan.com/events", b["pic"], "19+" if _re.search(r"\+\s*19|19\s*\+", text_) else "", price.group(0) if price else "", b["buy"]))
    return _out(items, today)


def parse_bluefrog(text, today):
    """Blue Frog Studios, White Rock: its ticket shop has one line for every night and set."""
    import json as _json
    a, items = _a(), []
    for p in _json.loads(text).get("products") or []:
        name, seen = _re.split(r"\s*\u30fb\s*(?=\w+\.? \d{1,2}(?:-\d+)?,? 20\d\d)", p.get("title") or "")[0].replace("\u30fb", ": "), set()
        for v in p.get("variants") or []:
            m = _re.search(r"(\w{3})\w*\.? (\d{1,2}),? (20\d\d)\W+(\d{1,2}(?::\d\d)?\s*[AP]M)", v.get("title") or "")
            if m and m.groups() not in seen:
                seen.add(m.groups())
                items.append(("Blue Frog Studios", a._day(f"{m.group(1)} {m.group(2)}, {m.group(3)}", today), a._clock(m.group(4)), _re.sub(r"\s+:", ":", name).strip(" :"), "https://bluefrogstudios.ca/products/" + p["handle"],
                              ((p.get("images") or [{}])[0]).get("src") or "", "", "$" + v["price"].replace(".00", "") if v.get("price") else "", ""))
    return _out(items, today)


def parse_bluelight(text, today):
    """Blue Light Sessions, 1839 Franklin St, sells through Eventbrite."""
    a, rows = _a(), []
    sv = a._sv()
    for e in filter(None, map(sv._eb_norm, sv._eventbrite_upcoming(text))):
        if not e["cancelled"]:
            rows.append(("Blue Light Studio", a._day_iso(e["date"]), e["time"], _re.sub(r"(?i)^blue light sessions:\s*|^toddcast podcast presents:\s*|!\s*$", "", e["name"]), e["url"], e["img"], "", "Sold out" if e["sold"] else e["price"], e["url"]))
    return _out(rows, today)


def parse_jfl(text, today):
    """Just For Laughs Vancouver, February 18 to 28, 2027: every show, with its room."""
    a, items = _a(), []
    for c in a._soup(text).select(".qode-event-content"):
        link, im, buy = c.select_one(".qode-event-title a[href]"), c.select_one("img[src]"), c.select_one(".qode-event-buy-tickets-holder a[href]")
        room = clean_tm_venue(_re.sub(r"(?i)^the projection room @ ", "", a._txt(c.select_one(".qode-event-location-holder .qode-tax-name"))))
        start = _re.search(r"(?i)show start\s*(\d{1,2}:\d\d\s*[AP]M)", a._txt(c.select_one(".qode-event-door-show-holder")))
        if link and room in VENUES:
            items.append((room, a._day(a._txt(c.select_one(".qode-event-date-holder")), today), a._clock(start.group(1)) if start else "", a._txt(link), link["href"], im["src"] if im else "", "", "", buy["href"] if buy else ""))
    return _out(items, today, comedy=True)


_NOT_STAGE = _re.compile(r"(?i)media literacy|boardgame|art of|old time radio|murder|better left unsaid|last rites|left unsaid|revenge|preview show|reveal|juggler|silver screen|controlled burn|little women|harvesting|stuart little|good medicine|superstar|athabasca|seussical|butts|nutcracker|ballet|dance|play\b|stage reading")


def parse_chilliwack(text, today):
    """The Chilliwack Cultural Centre: concerts and comedy only, its plays and talks stay out."""
    a, items = _a(), []
    for c in a._soup(text).select("ul.grid > li"):
        link, im, ps = c.select_one("h2 a[href]"), c.select_one("img[src]"), [a._txt(p) for p in c.select("p")]
        day = next((_re.split(r"\s*\u2013\s*", p)[0] for p in ps if _re.match(r"\w+ \d{1,2}, 20\d\d", p)), "")
        price = next((p[5:] for p in ps if p.startswith("From $")), "")
        t = a._txt(link)
        if link and day and not _NOT_STAGE.search(t):
            items.append(("Chilliwack Cultural Centre", a._day(day, today), "", t.title() if t.isupper() else t, "https://www.chilliwackculturalcentre.ca" + link["href"], im["src"] if im else "", "", price, ""))
    return _out(items, today)


def parse_comedydept(text, today):
    """The Comedy Department at The Show Cellar: the same three shows every week, listed for the next five weeks.
    The page says which weeks a holiday break covers ("Saturdays are back January 9")."""
    import datetime as _dt
    a, items = _a(), []
    page = _re.sub(r"\s+", " ", a._soup(text).get_text(" ", strip=True))
    for wd, day, clock, title, age, slug in ((5, "Saturday", "7:30pm", "Saturday Night Laughs", "", "14"), (5, "Saturday", "9:30pm", "Saturday Night Laughs Late Show", "19+", "19"), (3, "Thursday", "8:00pm", "Thursday Night Comedy", "18+", "18")):
        if not _re.search(rf"(?i){day}s at {clock}", page):
            continue
        back = _re.search(rf"{day}s are back (\w+ \d{{1,2}})", page)
        start = max(today, a._day(back.group(1), today) or today) if back else today
        d = start + _dt.timedelta((wd - start.weekday()) % 7)
        while d <= today + _dt.timedelta(35):
            items.append(("The Show Cellar", d, a._clock(clock), title, "https://www.thecomedydepartment.com/vancouver-shows/", "", age, "$24" if wd == 5 else "$20", ""))
            d += _dt.timedelta(7)
    return _out(items, today, comedy=True)


def _squarespace(room, page, drop="", winter=False):
    """readers.squarespace on the clock the site itself keeps. winter=True: a site whose saved nights still
    follow British Columbia's old clock change, so January reads an hour late unless the old rule is used."""
    def read(text, today):
        from zoneinfo import ZoneInfo
        m = _re.search(r'"timeZone":"([A-Za-z_/]+)"', text or "")
        zone = "America/Los_Angeles" if winter else (m.group(1) if m else TZ)
        svs = {id(_a()._sv()): _a()._sv()}
        old = {k: s._ASP_PDT for k, s in svs.items()}
        for s in svs.values():
            s._ASP_PDT = ZoneInfo(zone)
        try:
            return _clean_titles(readers.squarespace(room, page), drop)(text, today)
        finally:
            for k, s in svs.items():
                s._ASP_PDT = old[k]
    return read


def parse_massey(text, today):
    """The Massey Theatre company's list (New Westminster): its shows at the Anvil while its own hall is rebuilt."""
    a, items = _a(), []
    for c in a._soup(text).select(".single-event"):
        link, im, when = c.select_one(".event-title a[href]"), c.select_one("img[src]"), a._txt(c.select_one(".tribe-event-date-start"))
        m = _re.match(r"(?i)anvil theatre:\s*(.+)", a._txt(link))
        if m and "@" in when and not _re.search(r"(?i)beanstalk|newsies|ballet|dance", m.group(1)):
            d, _, t = when.partition("@")
            items.append(("Anvil Theatre", a._day(d.strip(), today), a._clock(t), m.group(1), link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def _comedy(read):
    return lambda t, d: [dict(r, contentType="comedy") for r in read(t, d)]


def _tockify_url(cal, today):
    import datetime as _dt
    return f"https://tockify.com/api/ngevent?max=200&calname={cal}&startms={int(_dt.datetime(today.year, today.month, today.day, 7, tzinfo=_dt.timezone.utc).timestamp() * 1000)}"


def parse_civic(text, today):
    """Vancouver Civic Theatres (Orpheum, Queen Elizabeth, Playhouse): music, comedy and the symphony; no films, talks or musicals.
    "JAN 15-16" is both nights; a longer run gives only its first, because the page doesn't say which nights it plays."""
    import datetime as _dt
    a, items, site = _a(), [], "https://vancouvercivictheatres.com"
    for c in a._soup(text).select(".featured__item"):
        link, im, kind = c.select_one("a.featured__poster[href]"), c.select_one("img[src]"), a._txt(c.select_one(".featured__cat"))
        m = _re.match(r"(?i)([a-z]{3}) (\d{1,2})(?:-(\d{1,2}))?$", a._txt(c.select_one(".featured__date")))
        room = clean_tm_venue(_re.sub(r"^at\s+", "", a._txt(c.select_one(".featured__venue"))))
        t, buy = a._txt(c.select_one(".featured__title")), c.select_one("a.featured__button--tickets[href]")
        if not (link and m and room in VENUES) or not _re.search(r"(?i)popular music|comedy|classical|jazz|folk|world", kind) or _re.search(r"(?i)children|film|speaker", kind) or _re.search(r"(?i)\bkids\b", t):
            continue
        d = a._day(f"{m.group(1)} {m.group(2)}", today)
        for x in [0, 1] if m.group(3) and int(m.group(3)) - int(m.group(2)) == 1 else [0]:
            items.append((room, d and d + _dt.timedelta(x), "", t, site + link["href"], (site + im["src"].split("?")[0]) if im and im["src"].startswith("/media") else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


_PRES = _re.compile(r"(?i)^(?:playhouse|blueprint|propagate|stacked|mrg live|live nation|timbre concerts)\s+pres(?:ents?|\.)?\s*:?\s*(?=\S)|\s*\*+\s*sold out\s*\*+|\s*\(sold out\)$|\s*[-\u2013,]?\s*(?:live )?in vancouver$|\s+with (?:special )?guests?$")
_PROMOTER = _re.compile(r"timbreconcerts\.com|rickshawtheatre\.com/show_listings/strangelove|thisisblueprint\.com|theinfidelsjazz\.ca|vancouvercivictheatres\.com")
_COMMON = set("the a an and of at in on for with w feat ft live tour presents pres night party show dj set band trio quartet music special guest guests vancouver 2027 concert dance".split())


def _tidy_title(t, venue):
    t = _re.sub(r"\s+", " ", t or "").strip()
    t = _re.sub(r"(?i)apr\u00e3\u00a8s", "Apr\u00e8s", t)   # the promoter's own garbled accent
    t = _re.sub(r"(?i)^chill towards enlightenment: a stoke seminar with (chad goes deep).*$", r"\1: Chill Towards Enlightenment", t)   # a comedy show, not a seminar
    t = _re.sub(r"(?i)\s+with support from .*\bworkshop\b.*$", "", t)   # a DJ named Workshop isn't a workshop
    t = _re.sub(r"\s+\(w/ (?:special )?guests?\)$", "", _PRES.sub("", _PRES.sub("", t)))
    if venue in ("Comedy After Dark", "Frankie's Jazz Club") and sum(c.isupper() for c in t) > .7 * sum(c.isalpha() for c in t):
        import string
        t = string.capwords(_re.sub(r"(?i)wings night & ", "", t))
    return t.strip(" -\u2013")


_BLANK_PIC = _re.compile(r"static1\.squarespace\.com/static/58fe878cbf629aa913a482bf/\w+/\w+/\d+/?$|chilliwackculturalcentre\.ca/.*/og-image/|b7c617882f49e0ba7f82730e43e07a|00/13/73/24/63_Listings")
_CLUB_NIGHT = _re.compile(r"(?i)^(?:for real fridays|wya\?|heart beatz|club for a cause|happy ending fridays)")   # its ticket page shows only the promoter's logo


# Comedy After Dark's own flyers for its weekly nights, looked at by hand: none names a date. (title, picture)
_CAD_FLYERS = [
    (r"(?i)^late night comedy", "https://img1.wsimg.com/isteam/ip/e2cd0a8c-0171-4302-b45d-7e665dac469c/SATURDAY%20RYAN%20MAR%2026-1%20(22).jpeg/:/cr=t:0%25,l:0%25,w:100%25,h:100%25/rs=w:370,cg:true"),
    (r"(?i)^wednesday|^thursday", "https://img1.wsimg.com/isteam/ip/e2cd0a8c-0171-4302-b45d-7e665dac469c/WEDNESDAY%20SQUARE-1%20(96).jpeg/:/cr=t:0%25,l:0%25,w:100%25,h:100%25/rs=w:370,cg:true"),
    (r"(?i)^friday night", "https://img1.wsimg.com/isteam/ip/e2cd0a8c-0171-4302-b45d-7e665dac469c/FRIDAY-1%20(4).jpeg/:/cr=t:0%25,l:0%25,w:100%25,h:100%25/rs=w:370,cg:true"),
    (r"(?i)^saturday night", "https://img1.wsimg.com/isteam/ip/e2cd0a8c-0171-4302-b45d-7e665dac469c/FRIDAY-1%20(2)-1dd6528.jpeg/:/cr=t:0%25,l:0%25,w:100%25,h:100%25/rs=w:370,cg:true"),
    (r"(?i)^sunday night", "https://img1.wsimg.com/isteam/ip/e2cd0a8c-0171-4302-b45d-7e665dac469c/SUNDAY-1%20(1)-c9e0187.jpeg/:/cr=t:0%25,l:0%25,w:100%25,h:100%25/rs=w:370,cg:true"),
]


def _wrong(r):
    """A listing that is a mistake: on the room's own page, or sold at two rooms after a move."""
    t, v, u = r.get("title") or "", r.get("venue"), r.get("venueUrl") or ""
    return bool(_re.search(r"(?i)^postponed\b|^cancell?ed\b", t)
                or "events/just-for-laughs-vancouver-" in u                      # the festival's own list has these, at the right theatre
                or (v == "Fox Cabaret" and "/jfl/campcomedy" in u)               # the Fox's page has it a day late; its poster and the festival say Feb 18
                or (v == "The Pearl" and "FERMENTING DREGS" in t.upper()))       # April 23: Ticketmaster now sells it at the Commodore


def tidy(rows):
    """The city's own title rules, and a promoter's listing joined to the room's own when both have the night."""
    words = lambda t: {w for w in _re.findall(r"[a-z0-9\u00c0-\u024f@]+", (t or "").lower()) if w not in _COMMON}
    act = lambda t: words(_re.split(r" \(w/| - ", t or "")[0])
    keep, nights = [], {}
    for r in rows:
        if _wrong(r):
            continue
        if r.get("venue") == "Harbour Event Centre" and (r.get("title") or "").upper() == "LOST IN DREAMS":   # the promoter's festival, out at Tradex
            r["venue"], r["neighborhood"], r["address"] = ("Tradex",) + VENUES["Tradex"][:2]
        pic = r.get("imageUrl") or ""
        if _BLANK_PIC.search(pic) or ("i.ticketweb.com" in pic and _CLUB_NIGHT.search(r.get("title") or "")):
            r["imageUrl"] = ""
        r["title"] = _tidy_title(r.get("title"), r.get("venue"))
        if r.get("venue") == "Comedy After Dark" and not r.get("imageUrl"):
            r["imageUrl"] = next((u for rx, u in _CAD_FLYERS if _re.search(rx, r["title"])), "")
        if r["title"] and not _re.search(r"(?i)^dinner show$|heatley-oke|no shows?\b", r["title"]):
            nights.setdefault((r.get("venue"), r.get("date")), []).append(r)
    for (venue, _d), rs in nights.items():
        own = [r for r in rs if not _PROMOTER.search(r.get("venueUrl") or "")]
        for r in [x for x in rs if x not in own]:
            w = words(r["title"])
            twin = next((o for o in own if w & words(o["title"]) and (act(r["title"]) and act(r["title"]) <= words(o["title"]) or len(w & words(o["title"])) >= min(2, len(w), len(words(o["title"]))))), None)
            if twin is None and venue == "The Heatley":
                twin = next((o for o in own if "INFIDELS" in o["title"].upper()), None)
                if twin:
                    twin["title"] = r["title"]
            if twin is None:
                own.append(r)
                continue
            for f in ("time", "imageUrl", "ticketUrl", "age", "price", "contentType"):
                if r.get(f) and not twin.get(f):
                    twin[f] = r[f]
        keep += own
    return keep


SOURCES = [
    {"name": "Rickshaw Theatre (own list)", "parser": parse_rickshaw, "urls": ["https://rickshawtheatre.com/"]},
    {"name": "The Pearl (TicketWeb)", "parser": lambda t, d: _b().ticketweb("The Pearl")(t, d), "urls": ["https://thepearlvancouver.com/"]},
    {"name": "Hollywood Theatre Vancouver (own list)", "parser": parse_hollywood, "urls": ["https://www.hollywoodtheatre.ca/events"]},
    {"name": "Harbour Event Centre (own list)", "parser": parse_harbour, "urls": ["https://www.harbourconventioncentre.com/"]},
    {"name": "Little Mountain Gallery (own list)", "parser": parse_lmg, "urls": ["https://littlemountaingallery.ca/schedule/"]},
    {"name": "Mel Lehan Hall (Rogue Folk Club)", "parser": parse_rogue, "urls": ["https://www.roguefolk.bc.ca/concerts/"]},
    {"name": "Fox Cabaret (Squarespace)", "parser": _squarespace("Fox Cabaret", "https://www.foxcabaret.com/monthly-calendar-list"), "urls": ["https://www.foxcabaret.com/monthly-calendar-list?format=json"]},
    {"name": "Fortune Sound Club (Squarespace)", "parser": _squarespace("Fortune Sound Club", "https://www.fortunesoundclub.com/events"), "urls": ["https://www.fortunesoundclub.com/events?format=json"]},
    {"name": "Celebrities Nightclub (Squarespace)", "parser": _squarespace("Celebrities Nightclub", "https://www.celebritiesnightclub.com/events"), "urls": ["https://www.celebritiesnightclub.com/events?format=json"]},
    {"name": "The Painted Ship (Squarespace)", "parser": _squarespace("The Painted Ship", "https://www.thepaintedship.ca/events", r"(?i)wine & whisk"), "urls": ["https://www.thepaintedship.ca/events?format=json"], "may_be_empty": True},
    {"name": "ANZA Club (Squarespace)", "parser": _squarespace("ANZA Club", "https://www.anzaclub.org/new-events", r"(?i)^booked|bcmc|private|rental", winter=True), "urls": ["https://www.anzaclub.org/new-events?format=json"]},
    {"name": "The Heatley (own calendar)", "parser": parse_sqs_month("The Heatley", "https://heatley.ca"), "urls": _months("https://heatley.ca", "61b26b73f88b8c55e846f7b2")},
    {"name": "The Cobalt Cabaret (own calendar)", "parser": parse_sqs_month("The Cobalt Cabaret", "https://www.thecobalt.ca"), "urls": _months("https://www.thecobalt.ca", "69db31d7c5c83b60b217c85c"), "may_be_empty": True},
    {"name": "Guilt & Company (Tockify)", "parser": lambda t, d: _clean_titles(_b().tockify("Guilt & Company", "guiltandcompany", "https://www.guiltandcompany.com/", TZ))(t, d), "urls": lambda d: [_tockify_url("guiltandcompany", d)]},
    {"name": "2nd Floor Gastown (Tockify)", "parser": lambda t, d: _clean_titles(_b().tockify("2nd Floor Gastown", "2ndfloorgastown", "https://www.waterstreetcafe.ca/2nd-floor-gastown", TZ), r"(?i)giving january|dine out")(t, d), "urls": lambda d: [_tockify_url("2ndfloorgastown", d)]},
    {"name": "Frankie's Jazz Club (Turntable)", "parser": _clean_titles(readers.turntable("Frankie's Jazz Club", "https://frankiesjazzclub.turntabletickets.com")), "urls": ["https://frankiesjazzclub.turntabletickets.com/"]},
    {"name": "Donegal's Irish House (SpotHopper)", "parser": _clean_titles(readers.spothopper("Donegal's Irish House", "https://donegals.pub/live-music"), r"(?i)^sunday night blues$"), "urls": ["https://www.spothopperapp.com/api/spots/891323/events"]},
    {"name": "Red Gate Arts Society (own list)", "parser": parse_redgate, "urls": ["https://redgate.tv/tickets/"]},
    {"name": "The Roxy (own list)", "parser": parse_roxy, "urls": ["https://www.roxyvan.com/events?format=json"]},
    {"name": "Blue Frog Studios (own shop)", "parser": parse_bluefrog, "urls": ["https://bluefrogstudios.ca/collections/concerts/products.json?limit=250"]},
    {"name": "Blue Light Studio (Eventbrite)", "parser": parse_bluelight, "urls": ["https://www.eventbrite.ca/o/blue-light-sessions-and-jumpattack-records-11058569886"], "may_be_empty": True},
    {"name": "Comedy After Dark (own calendar)", "parser": lambda t, d: _comedy(_clean_titles(readers.google_calendar("Comedy After Dark", "https://comedyafterdark.ca/upcoming-shows"), r"(?i)no shows|cancelled|closed"))(t, d), "urls": ["https://calendar.google.com/calendar/ical/comedy2go.ca%40gmail.com/public/basic.ics"], "may_be_empty": True},
    {"name": "The Show Cellar (own page)", "parser": parse_comedydept, "urls": ["https://www.thecomedydepartment.com/vancouver-shows/"]},
    *[{"name": f"The Improv Centre (ticket shop, show {n})", "parser": lambda t, d, n=n: parse_improv(t, d, n), "urls": [SHOP + str(n)], "browser": True, "may_be_empty": True} for n in IMPROV],
    {"name": "Anvil Theatre (Massey's list)", "parser": parse_massey, "urls": ["https://www.masseytheatre.com/events/category/theatre-events/"], "may_be_empty": True},
    {"name": "Chilliwack Cultural Centre (own list)", "parser": parse_chilliwack, "urls": ["https://www.chilliwackculturalcentre.ca/events"], "browser": True},
    {"name": "AdmitOne (the city's list)", "parser": parse_admitone, "urls": ["https://gateway.admitone.com/embed/live-events?city=Vancouver"]},
    {"name": "Just For Laughs Vancouver (own list)", "parser": parse_jfl, "urls": ["https://jflvancouver.com/tickets/"], "may_be_empty": True},
    {"name": "Vancouver Civic Theatres (own list)", "parser": parse_civic, "urls": ["https://vancouvercivictheatres.com/events/"], "browser": {"click_next": "button:has-text('Load More')", "times": 6}, "may_be_empty": True},
    {"name": "Infidels Jazz (own list)", "parser": parse_infidels, "urls": ["https://theinfidelsjazz.ca/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Blueprint (own list)", "parser": parse_blueprint, "urls": ["https://thisisblueprint.com/events"]},
    {"name": "Timbre Concerts (own list)", "parser": parse_timbre, "urls": ["https://www.timbreconcerts.com/shows"]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# vancouverbc/captures/, and `python3 new_city.py readers vancouverbc` says which reader fits.
CAPTURE = []
