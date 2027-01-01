"""Denver: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "denver"
LABEL = "Denver"
TZ = "America/Denver"
BASE = "/denver"
REGION = "CO"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('800', '801', '802', '803', '804')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "Marquis Theater - CO": "Marquis Theater", "Fillmore Auditorium Denver": "Fillmore Auditorium Denver", "Oriental Theater Denver": "Oriental Theater", "HQ Denver": "HQ",
    "Cervantes Masterpiece": "Cervantes' Masterpiece Ballroom", "Cervantes Other Side": "Cervantes' Other Side", "Lost Lake Lounge": "Lost Lake",
    "Bellco Theatre at Colorado Convention Center": "Bellco Theatre", "Grizzly Rose - CO": "Grizzly Rose", "Improv Comedy Club - Denver": "Denver Improv",
}
PICK_ROOMS = {"Red Rocks Amphitheatre", "Mission Ballroom", "Fillmore Auditorium Denver", "Ogden Theatre", "Bluebird Theater", "Gothic Theatre", "Paramount Theatre Denver",
              "Ball Arena", "Boulder Theater", "Fiddler's Green Amphitheatre", "Bellco Theatre", "Cervantes' Masterpiece Ballroom", "Summit", "Oriental Theater",
              "Empower Field at Mile High", "Chautauqua Auditorium", "Comedy Works Downtown"}          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = [           # the daily TONIGHT post, biggest first
    ["Ball Arena", "Red Rocks Amphitheatre", "Empower Field at Mile High", "Fiddler's Green Amphitheatre", "Mission Ballroom", "Bellco Theatre", "Paramount Theatre Denver"],
    ["Fillmore Auditorium Denver", "Ogden Theatre", "Boulder Theater", "Gothic Theatre", "Summit", "Chautauqua Auditorium", "Levitt Pavilion Denver"],
    ["Bluebird Theater", "Cervantes' Masterpiece Ballroom", "Marquis Theater", "Oriental Theater", "Meow Wolf Denver", "Fox Theatre Boulder", "Comedy Works Downtown", "Dazzle", "Grizzly Rose"],
    ["HQ", "Larimer Lounge", "Lost Lake", "Globe Hall", "Cervantes' Other Side", "Skylark Lounge", "Ophelia's Electric Soapbox", "Swallow Hill Music", "Buffalo Rose", "Nissi's"],
]
TONIGHT_COLORS = ((163, 40, 62), (43, 38, 41))   # a crimson ticket on dark stone
TONIGHT_ACCENT = (240, 207, 134)
FAR_AREAS = [("Longmont", "40.1672,-105.1019", 6), ("Lyons", "40.2247,-105.2714", 5), ("Nederland", "39.9614,-105.5108", 6)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "39.7392,-104.9903"
RADIUS = 30
MIN_SHOWS = 500             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page). Addresses are from each place's own site or Ticketmaster.
VENUES = {
    "Ball Arena": ("Auraria", "1000 Chopper Cir, Denver, CO 80204", "https://www.ballarena.com/"),
    "Bellco Theatre": ("Downtown", "700 14th St, Denver, CO 80202", "https://denverconvention.com/"),
    "Bluebird Theater": ("City Park", "3317 E Colfax Ave, Denver, CO 80206", "https://www.bluebirdtheater.net/"),
    "Boettcher Concert Hall": ("Downtown", "1000 14th St, Denver, CO 80202", "https://coloradosymphony.org/"),
    "Boulder Theater": ("Boulder", "2032 14th St, Boulder, CO 80302", "https://www.bouldertheater.com/"),
    "Buell Theatre": ("Downtown", "1350 Curtis St, Denver, CO 80204", "https://www.artscomplex.com/"),
    "Buffalo Rose": ("Golden", "1119 Washington Ave, Golden, CO 80401", "https://buffalorosegolden.com/"),
    "Cervantes' Masterpiece Ballroom": ("Five Points", "2637 Welton St, Denver, CO 80205", "https://www.cervantesmasterpiece.com/"),
    "Cervantes' Other Side": ("Five Points", "2637 Welton St, Denver, CO 80205", "https://www.cervantesmasterpiece.com/"),
    "Chautauqua Auditorium": ("Boulder", "900 Baseline Rd, Boulder, CO 80302", "https://www.chautauqua.com/"),
    "The Church Nightclub": ("Golden Triangle", "1160 Lincoln St, Denver, CO 80203", "https://coclubs.com/the-church"),
    "Club Vinyl": ("Golden Triangle", "1082 Broadway, Denver, CO 80203", "https://coclubs.com/club-vinyl"),
    "Comedy Works Downtown": ("LoDo", "1226 15th St, Denver, CO 80202", "https://www.comedyworks.com/"),
    "Comedy Works South": ("Greenwood Village", "5345 Landmark Pl, Greenwood Village, CO 80111", "https://www.comedyworks.com/"),
    "Dazzle": ("Downtown", "1080 14th St, Denver, CO 80202", "https://www.dazzledenver.com/"),
    "Denver Comedy Underground": ("Five Points", "675 22nd St, Denver, CO 80205", "https://denvercomedyunderground.com/"),
    "Denver Improv": ("Central Park", "8246 E 49th Ave #1400, Denver, CO 80238", "https://improv.com/denver/"),
    "Dick's Sporting Goods Park": ("Commerce City", "6000 Victory Way, Commerce City, CO 80022", "https://www.dickssportinggoodspark.com/"),
    "Ellie Caulkins Opera House": ("Downtown", "1385 Curtis St, Denver, CO 80204", "https://www.artscomplex.com/"),
    "Empower Field at Mile High": ("Sun Valley", "1701 Bryant St, Denver, CO 80204", "https://www.empowerfieldatmilehigh.com/"),
    "The Federal Theatre": ("Berkeley", "3830 Federal Blvd, Denver, CO 80211", "https://www.thefederaltheatre.com/"),
    "Fiddler's Green Amphitheatre": ("Greenwood Village", "6350 Greenwood Plaza Blvd, Greenwood Village, CO 80111", "https://www.fiddlersgreenamp.com/"),
    "Fillmore Auditorium Denver": ("Capitol Hill", "1510 Clarkson St, Denver, CO 80218", "https://www.fillmoreauditorium.org/"),
    "Fox Theatre Boulder": ("Boulder", "1135 13th St, Boulder, CO 80302", "https://www.foxtheatre.com/"),
    "Globe Hall": ("Globeville", "4483 Logan St, Denver, CO 80216", "https://globehall.com/"),
    "Gothic Theatre": ("Englewood", "3263 S Broadway, Englewood, CO 80113", "https://www.gothictheatre.com/"),
    "Grizzly Rose": ("Globeville", "5450 N Lincoln St, Denver, CO 80216", "https://grizzlyrose.com/"),
    "Herb's": ("LoDo", "2057 Larimer St, Denver, CO 80205", "https://www.herbsbar.com/"),
    "HQ": ("Baker", "60 S Broadway, Denver, CO 80209", "https://www.hqdenver.com/"),
    "Larimer Lounge": ("RiNo", "2721 Larimer St, Denver, CO 80205", "https://larimerlounge.com/"),
    "Levitt Pavilion Denver": ("Ruby Hill", "1380 W Florida Ave, Denver, CO 80223", "https://www.levittdenver.org/"),
    "Lion's Lair": ("City Park", "2022 E Colfax Ave, Denver, CO 80206", "https://www.lionslairco.com/"),
    "Lone Tree Arts Center": ("Lone Tree", "10075 Commons St, Lone Tree, CO 80124", "https://www.lonetreeartscenter.org/"),
    "Lost Lake": ("City Park", "3602 E Colfax Ave, Denver, CO 80206", "https://lost-lake.com/"),
    "Marquis Theater": ("Ballpark", "2009 Larimer St, Denver, CO 80205", "https://www.marquistheaterdenver.com/"),
    "Meow Wolf Denver": ("Sun Valley", "1338 1st St, Denver, CO 80204", "https://meowwolf.com/visit/denver"),
    "Mission Ballroom": ("RiNo", "4242 Wynkoop St, Denver, CO 80216", "https://www.missionballroom.com/"),
    "Moon Room at Summit": ("Ballpark", "1902 Blake St, Denver, CO 80202", "https://www.summitdenver.com/"),
    "Newman Center": ("University", "2344 E Iliff Ave, Denver, CO 80210", "https://newmancenterpresents.com/"),
    "Nissi's": ("Lafayette", "1455 Coal Creek Dr, Unit T, Lafayette, CO 80026", "https://nissis.com/"),
    "Ogden Theatre": ("Capitol Hill", "935 E Colfax Ave, Denver, CO 80218", "https://www.ogdentheatre.com/"),
    "Ophelia's Electric Soapbox": ("LoDo", "1215 20th St, Denver, CO 80202", "https://opheliasdenver.com/"),
    "Oriental Theater": ("Berkeley", "4335 W 44th Ave, Denver, CO 80212", "https://www.theorientaltheater.com/"),
    "Paramount Theatre Denver": ("Downtown", "1621 Glenarm Pl, Denver, CO 80202", "https://www.paramountdenver.com/"),
    "Red Rocks Amphitheatre": ("Morrison", "18300 W Alameda Pkwy, Morrison, CO 80465", "https://www.redrocksonline.com/"),
    "ReelWorks Denver": ("RiNo", "1399 35th St, Denver, CO 80205", "https://www.reelworksdenver.com/"),
    "RISE Comedy": ("Ballpark", "1260 22nd St, Denver, CO 80205", "https://risecomedy.com/"),
    "Skylark Lounge": ("Baker", "140 S Broadway, Denver, CO 80209", "https://www.skylarklounge.com/"),
    "Stampede": ("Aurora", "2430 S Havana St, Aurora, CO 80014", "https://www.stampedeclub.net/"),
    "Summit": ("Ballpark", "1902 Blake St, Denver, CO 80202", "https://www.summitdenver.com/"),
    "Swallow Hill Music": ("Platt Park", "71 E Yale Ave, Denver, CO 80210", "https://swallowhillmusic.org/"),
}
TM_ALIASES = {              # Ticketmaster's spelling -> the name above
    "Meow Wolf Denver Convergence Station": "Meow Wolf Denver", "Stampede - Aurora": "Stampede", "Oriental Theatre": "Oriental Theater",
    "The Oriental Theater": "Oriental Theater", "Moon Room at Summit Music Hall": "Moon Room at Summit", "Summit Music Hall": "Summit", "Marquis": "Marquis Theater",
    "Gates Concert Hall": "Newman Center", "Newman Center - Gates Concert Hall": "Newman Center", "The Buell Theatre": "Buell Theatre",
    "The Basement at Club Vinyl": "Club Vinyl", "Fillmore Auditorium (Denver)": "Fillmore Auditorium Denver", "Fillmore Auditorium": "Fillmore Auditorium Denver",
    "Fox Theatre & Cafe": "Fox Theatre Boulder", "Fox Theatre": "Fox Theatre Boulder", "Bluebird Theatre": "Bluebird Theater", "Boettcher Hall": "Boettcher Concert Hall",
    "Paramount Theatre": "Paramount Theatre Denver", "Cervantes Masterpiece Ballroom": "Cervantes' Masterpiece Ballroom", "Cervantes Other Side": "Cervantes' Other Side",
    "Fiddlers Green Amphitheatre": "Fiddler's Green Amphitheatre", "Empower Field At Mile High": "Empower Field at Mile High", "DICK'S Sporting Goods Park": "Dick's Sporting Goods Park",
    "Lost Lake Lounge": "Lost Lake", "HQ Denver": "HQ", "The Grizzly Rose": "Grizzly Rose", "Dazzle Denver": "Dazzle",
    "Chambers Grant Salon at Ellie Caulkins Opera House": "Ellie Caulkins Opera House",
}
ZIP_HOODS = {"80202": "Downtown", "80203": "Capitol Hill", "80204": "Lincoln Park", "80205": "Five Points", "80206": "City Park", "80209": "Baker", "80210": "University",
             "80211": "Highland", "80212": "Berkeley", "80216": "RiNo", "80218": "Capitol Hill", "80223": "Ruby Hill", "80238": "Central Park"}   # for rooms not in VENUES
EXCLUDE_VENUE = _re.compile(r"(?i)^la rumba$")   # a dance club: Ticketmaster lists its weekly dance nights, 211 of them, not shows
ADD_ON = _re.compile(r"(?i)club seating")   # "Paramount Theatre Club Seating: David Spade" is the same night, sold twice
AEG_IDS = {}


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\s*[-,]\s*(Denver|CO|Denver,\s*CO)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


# ---- shared helpers (Austin's: dates, clocks, rows; the Bay Area's: TicketWeb, VenuePilot) ----
def _a():
    import city_austin
    return city_austin


def _b():
    import city_bayarea
    return city_bayarea


_SKIP = _re.compile(r"(?i)\bkaraok[ei]|\btrivia\b|\bbingo\b|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b|gift card|dance lessons?|\bopen mic sign|\bauditions?\b|^rental\b|members? (?:only|party)")


def _out(items, today, comedy=False):
    return _b()._out([i for i in items if i[3] and not _SKIP.search(i[3])], today, comedy)


def _with(title, sup):
    sup = _re.sub(r"(?i)^\s*(?:with|w/)\s*", "", sup or "").strip()
    return f"{title} (w/ {sup})" if sup and sup.lower() not in title.lower() else title


def parse_comedyworks(text, today):
    """Comedy Works, both clubs: a heading for each date, then who is at which club. The list shows no set times."""
    a, items = _a(), []
    for g in a._soup(text).select(".events-date-group"):
        d = a._day(a._txt(g.select_one(".events-date-header")), today)
        for c in g.select("li.comedian-box"):
            where, link, im = a._txt(c.select_one(".comedian-box-location")), c.select_one("a[href^='/']"), c.select_one("img")
            room = "Comedy Works South" if "south" in where.lower() else "Comedy Works Downtown"
            base = "https://www.comedyworks.com"
            items.append((room, d, "", a._txt(c.select_one(".comedian-box-title")), base + link["href"] if link else base + "/events",
                          "", "", "", ""))
    return _out(items, today, comedy=True)


def parse_oriental(text, today):
    """The Oriental's own list. The page holds every show twice (wide and narrow screens)."""
    a, items = _a(), []
    for c in a._soup(text).select(".event_wrap"):
        link, info, im, buy = c.select_one(".event_name a[href]"), a._txt(c.select_one(".event_info")), c.select_one("img[data-src]"), c.select_one("a.get_tickets[href]")
        if not link:
            continue
        show = _re.search(r"(?i)show\s+(\d{1,2}:\d\d\s*[ap]m)", info)
        items.append(("Oriental Theater", a._day(a._txt(c.select_one(".event_date")), today), a._clock(show.group(1) if show else info),
                      _with(a._txt(link), a._txt(c.select_one(".event_name_sec"))), "https://www.theorientaltheater.com" + link["href"], im["data-src"] if im else "",
                      a._sv()._norm_age(info), a._txt(c.select_one(".price")), buy["href"] if buy else ""))
    return _out(items, today)


def holdmyticket(room, page):
    """Hold My Ticket's card list, on HQ's own page (the same people run the Oriental and the Federal)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".event-card"):
            when = a._txt(c.select_one(".month")) + " " + a._txt(c.select_one(".num-day"))
            pic = _re.search(r"url\(['\"]?([^'\")]+)", (c.select_one(".event-flyer") or {}).get("style") or "")
            tix = _re.search(r"https?://[^'\"]*holdmyticket\.com/tickets/\d+", str(c))
            ages = a._txt(c.select_one(".ages"))
            price = _re.search(r"\$\d+(?:\.\d\d)?", ages)
            items.append((room, a._day(when, today), a._clock(a._txt(c.select_one(".time"))), _with(a._txt(c.select_one(".title")), a._txt(c.select_one(".event-name-sec"))),
                          tix.group(0) if tix else page, pic.group(1) if pic else "", a._sv()._norm_age(ages), price.group(0) if price else "", tix.group(0) if tix else ""))
        return _out(items, today)
    return read


def parse_z2(text, today):
    """Z2 Entertainment's list. It also books the Aggie in Fort Collins, which is another city."""
    a, items = _a(), []
    rooms = {"boulder theater": "Boulder Theater", "fox theatre": "Fox Theatre Boulder"}
    for c in a._soup(text).select(".event_info-block"):
        room, title = rooms.get(a._txt(c.select_one("[fs-list-field=venue]")).lower()), a._txt(c.select_one("h3"))
        if not room or "gift card" in title.lower():
            continue
        when, box = a._txt(c.select_one(".date")), c.parent
        link, buy = box.select_one("a[href^='/events/detail/']"), box.select_one("a[href*='tixr.com']")
        pic = (box.parent or box).select_one("img[src^=http]")
        items.append((room, a._day(when, today), a._clock(when), title, "https://z2ent.com" + link["href"] if link else "https://z2ent.com/events",
                      pic["src"] if pic else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


def parse_nissis(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("article.mec-event-article"):
        link, im = c.select_one(".mec-event-title a[href]"), c.select_one("img[src]")
        if not link:
            continue
        name, more = link.select_one(".nissis-card-title-line"), a._txt(link.select_one("em"))
        title = a._txt(name) if name else a._txt(link)
        items.append(("Nissi's", a._day(a._txt(c.select_one(".mec-start-date-label")), today), a._clock(a._txt(c.select_one(".mec-event-time, .mec-start-time"))),
                      title + (f": {more}" if more and len(title) + len(more) < 90 else ""), "https://nissis.com" + link["href"] if link["href"].startswith("/") else link["href"],
                      im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_buffalorose(text, today):
    """EventON: each show carries its own date block for search engines ("2027-1-2T19:00-7:00")."""
    import datetime as _dt
    a, items = _a(), []
    for c in a._soup(text).select(".eventon_list_event"):
        when = _re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})T(\d{1,2}):(\d\d)", (c.select_one("meta[itemprop=startDate]") or {}).get("content") or "")
        link, im, t = c.select_one("a[itemprop=url][href]"), c.select_one("meta[itemprop=image]"), c.select_one(".evcal_event_title, .evcal_desc2")
        if not when or not t:
            continue
        y, mo, d, h, mi = map(int, when.groups())
        items.append(("Buffalo Rose", _dt.date(y, mo, d), f"{h % 12 or 12}:{mi:02d} {'PM' if h >= 12 else 'AM'}", a._txt(t), link["href"] if link else "https://buffalorosegolden.com/shows/",
                      im["content"] if im else "", a._sv()._norm_age(a._txt(c)[:1500]), "", ""))
    return _out(items, today)


_LT_SKIP = _re.compile(r"(?i)ballet|nutcracker|\bplay\b|storytime|sensory|theatre for young|musical\b")


def parse_lonetree(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".c-event-card"):
        link, im = c.select_one("a.c-event-card__permalink[href]"), c.select_one("img[data-srcset]")
        if not link or _LT_SKIP.search(a._txt(c)):
            continue
        pic = _re.search(r"(https://\S+?)(?:\?\S*)?\s+\d+w", im["data-srcset"]) if im else None
        items.append(("Lone Tree Arts Center", a._day(a._txt(c.select_one(".date")), today), a._clock(a._txt(c.select_one(".time"))), a._txt(link), link["href"],
                      pic.group(1) + "?w=900" if pic else "", "", "", ""))
    return _out(items, today)


def rhp(room, slug):
    """The stock reader, less the day some of these rooms type after a title ("**FRIDAY 1/8**")."""
    def read(text, today):
        rows = readers.rhp(room, slug)(text, today)
        for r in rows:
            r["title"] = _re.sub(r"\s*\*+[^*]*\*+\s*$", "", r["title"]).strip()
        return [r for r in rows if r["title"] and not _SKIP.search(r["title"])]
    return read


def parse_dcu(text, today):
    rows = readers.seatengine("Denver Comedy Underground", "https://denvercomedyunderground.com/", TZ)(text, today)
    for r in rows:
        r["title"] = _re.sub(r"(?i)\s*[-\u2013|]*\s*(?:live in denver\b.*|plus free pizza.*)$", "", r["title"]).strip(" -\u2013!")
    return [r for r in rows if r["title"] and not _SKIP.search(r["title"])]


SOURCES = [
    {"name": "Cervantes' Masterpiece Ballroom (RHP)", "parser": rhp("Cervantes' Masterpiece Ballroom", "cervantes-masterpiece-ballroom"), "urls": ["https://www.cervantesmasterpiece.com/events/"]},
    {"name": "Cervantes' Other Side (RHP)", "parser": rhp("Cervantes' Other Side", "cervantes-other-side"), "urls": ["https://www.cervantesmasterpiece.com/events/"]},
    {"name": "Larimer Lounge (RHP)", "parser": rhp("Larimer Lounge", "larimer-lounge"), "urls": ["https://larimerlounge.com/events/"]},
    {"name": "Lost Lake (RHP)", "parser": rhp("Lost Lake", "lost-lake"), "urls": ["https://lost-lake.com/events/"]},
    {"name": "Globe Hall (RHP)", "parser": rhp("Globe Hall", "globe-hall"), "urls": ["https://globehall.com/events/"]},
    {"name": "Denver Comedy Underground (SeatEngine)", "parser": parse_dcu, "urls": ["https://denvercomedyunderground.com/"]},
    {"name": "Comedy Works (calendar)", "parser": parse_comedyworks, "urls": ["https://www.comedyworks.com/events"]},
    {"name": "Oriental Theater (calendar)", "parser": parse_oriental, "urls": ["https://www.theorientaltheater.com/"]},
    {"name": "HQ (Hold My Ticket)", "parser": holdmyticket("HQ", "https://www.hqdenver.com/"), "urls": ["https://www.hqdenver.com/"]},
    {"name": "Boulder Theater and Fox Theatre (calendar)", "parser": parse_z2, "urls": ["https://z2ent.com/events"] + [f"https://z2ent.com/events?{k}_page={n}" for k in ("69d1c58c", "72231d6c") for n in (2, 3, 4)]},
    {"name": "Nissi's (calendar)", "parser": parse_nissis, "urls": ["https://nissis.com/shows/"]},
    {"name": "Buffalo Rose (calendar)", "parser": parse_buffalorose, "urls": ["https://buffalorosegolden.com/shows/"]},
    {"name": "Lone Tree Arts Center (calendar)", "parser": parse_lonetree, "urls": ["https://www.lonetreeartscenter.org/"]},
    {"name": "Dazzle (VenuePilot)", "parser": lambda t, d: _b().venuepilot({"Dazzle": "Dazzle", "Dazzle Denver": "Dazzle", "Dazzle @ The Arts Complex": "Dazzle", "Dazzle at The Arts Complex": "Dazzle"}, "https://www.dazzledenver.com/live-music/")(t, d), "venuepilot": 15, "urls": ["https://www.venuepilot.co/graphql"]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# denver/captures/, and `python3 new_city.py readers denver` says which reader fits.
CAPTURE = [
    ("federal", "https://www.thefederaltheatre.com/"),
    ("hq-cal", "https://www.hqdenver.com/page/calendar"),
    ("comedyworks-cal", "https://www.comedyworks.com/shows/calendar"),
    ("comedyworks-down", "https://www.comedyworks.com/events?location=Downtown"),
    ("comedyworks-south", "https://www.comedyworks.com/events?location=Landmark"),
    ("comedyworks-one", "https://www.comedyworks.com/comedians/mike-finoia"),
    ("grizzly-list", "https://grizzlyrose.com/event-list/"),
    ("grizzly-cal", "https://grizzlyrose.com/calendar/"),
    ("lonetree-events", "https://www.lonetreeartscenter.org/events"),
    ("nissis-shows", "https://nissis.com/shows/"),
    ("swallowhill-api", "https://swallowhillmusic.org/wp-json/tribe/events/v1/events?per_page=50"),
    ("swallowhill-concerts", "https://swallowhillmusic.org/concerts/", "browser"),
    ("rise-cal", "https://risecomedy.com/denver-comedy-show-event-calendar/", "browser"),
    ("rise-api", "https://risecomedy.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("chautauqua-api", "https://www.chautauqua.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("herbs-cal", "https://www.herbsbar.com/live-music-calendar-1?format=json"),
    ("skylark-cal", "https://www.skylarklounge.com/schedule?format=json"),
    ("lionslair-cal", "https://www.lionslairco.com/events?format=json"),
    ("caribou-cal", "https://www.thecaribouroom.com/calendar"),
    ("caribou-live", "https://www.thecaribouroom.com/live-music"),
    ("rayback-cal", "https://therayback.com/events?format=json"),
    ("levitt-cal", "https://www.levittdenver.org/full-calendar?format=json"),
    ("levitt-tix", "https://www.levittdenver.org/ticketed-events?format=json"),
    ("velvetelk-cal", "https://www.velvetelklounge.com/events/", "browser"),
    ("roots-cal", "https://www.rootsmusicproject.org/calendar", "browser"),
    ("junkyard-cal", "https://junkyardsocialclub.org/events/"),
    ("goldhill-cal", "https://www.goldhillinn.com/music/"),
    ("roxy-cal", "https://www.theroxydenver.com/calendar", "browser"),
    ("blackbox-app", "https://blackboxdenver.co/", "browser"),
    ("ophelias-cal", "https://opheliasdenver.com/calendar/"),
    ("paramount-cal", "https://www.paramountdenver.com/event-calendar/"),
    ("arvada-events", "https://arvadacenter.org/events"),
    ("bar404", "https://www.eventbrite.com/o/bar-404-58749647813"),
    ("dickens", "https://www.dickensoperahouse.com/"),
    ("chaosbloom", "https://www.chaosbloomtheater.com/"),
    ("dcl", "https://www.denvercomedylounge.com/"),
    ("clocktower", "https://www.clocktowercabaret.com/calendar"),
    ("seventhcircle", "https://7thcirclemusiccollective.org/"),
    ("violets", "https://www.violetsvenue.com/"),
    ("reelworks", "https://www.reelworksdenver.com/"),
    ("lincolns", "https://www.lincolnsroadhouse.com/"),
    ("appaloosa", "https://www.appaloosagrill.com/"),
    ("meadowlark", "https://www.meadowlarkbar.com/"),
    ("mercury", "https://www.mercurycafe.com/calendar"),
    ("bovine-cal", "https://www.bovinemetropolis.com/shows"),
    ("underground-dove", "https://undergrounddove.com/"),
]


_AGE = _re.compile(r"(?i)\s*[-\u2013]?\s*\(?\s*(?:ages?\s*)?(16|18|21)\s*(?:\+|and over|& over|and up)(?: (?:recommended|event|only))?\s*\)?\s*$")
_EXTRA = _re.compile(r"(?i)\b\d[- ](?:day|night|show) (?:pass|ticket)\b|\bparking\b|\bvip (?:upgrade|package)|\bupgrade\b|club (?:seating|access)|season tickets?\b|^suite\b|\bshuttle\b|gift card|add-?on\b")


def tidy(rows):
    """Ages off the end of a title, add-on tickets out, and one show listed twice by two sources joined (Austin's rule)."""
    keep = []
    for r in rows:
        t = r.get("title") or ""
        if _EXTRA.search(t) or _re.search(r"(?i)\bkaraoke\b|\btrivia\b|\bprivate event\b|\bballet\b|\bthe musical\b|nutcracker", t):
            continue
        m = _AGE.search(t)
        if m and m.start() > 0:
            t, r["age"] = t[:m.start()], r.get("age") or m.group(1) + "+"
        r["title"] = _re.sub(r"\s+", " ", t).strip()
        keep.append(r)
    return _a().tidy(keep)
