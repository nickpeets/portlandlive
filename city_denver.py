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
LISTED = True           # open to search engines
VIVID_ZIPS = ('800', '801', '802', '803', '804')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "Marquis Theater - CO": "Marquis Theater", "Fillmore Auditorium Denver": "Fillmore Auditorium Denver", "Oriental Theater Denver": "Oriental Theater", "HQ Denver": "HQ",
    "Cervantes Masterpiece": "Cervantes' Masterpiece Ballroom", "Boettcher Hall": "Boettcher Concert Hall", "Summit Music Hall": "Summit", "Stampede Aurora": "Stampede", "Gates Concert Hall": "Newman Center",
    "Cervantes Other Side": "Cervantes' Other Side", "Lost Lake Lounge": "Lost Lake",
    "Bellco Theatre at Colorado Convention Center": "Bellco Theatre", "Grizzly Rose - CO": "Grizzly Rose", "Improv Comedy Club - Denver": "Denver Improv",
}
PICK_ROOMS = {"Red Rocks Amphitheatre", "Mission Ballroom", "Fillmore Auditorium Denver", "Ogden Theatre", "Bluebird Theater", "Gothic Theatre", "Paramount Theatre Denver",
              "Ball Arena", "Boulder Theater", "Fiddler's Green Amphitheatre", "Bellco Theatre", "Cervantes' Masterpiece Ballroom", "Summit", "Oriental Theater",
              "Empower Field at Mile High", "Chautauqua Auditorium", "Comedy Works Downtown"}          # the big rooms, for Nick's Picks
# The daily TONIGHT post, biggest first.
TONIGHT_ROOMS = [
    ["Ball Arena", "Red Rocks Amphitheatre", "Empower Field at Mile High", "Fiddler's Green Amphitheatre", "Mission Ballroom", "Bellco Theatre", "Paramount Theatre Denver"],
    ["Fillmore Auditorium Denver", "Ogden Theatre", "Boulder Theater", "Gothic Theatre", "Summit", "Chautauqua Auditorium", "Levitt Pavilion Denver"],
    ["Bluebird Theater", "Cervantes' Masterpiece Ballroom", "Marquis Theater", "Oriental Theater", "Meow Wolf Denver", "Fox Theatre Boulder", "Comedy Works Downtown", "Dazzle", "Grizzly Rose"],
    ["HQ", "Larimer Lounge", "Lost Lake", "Globe Hall", "Cervantes' Other Side", "Skylark Lounge", "Ophelia's Electric Soapbox", "Swallow Hill Music", "Buffalo Rose", "Nissi's"],
]
TONIGHT_COLORS = ((166, 63, 38), (74, 36, 27))   # a red rock ticket, clear sky over red rock
TONIGHT_ACCENT = (255, 214, 110)
FAR_AREAS = [("Longmont", "40.1672,-105.1019", 6), ("Lyons", "40.2247,-105.2714", 5), ("Nederland", "39.9614,-105.5108", 6)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"The Caribou Room"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "39.7392,-104.9903"
RADIUS = 30
MIN_SHOWS = 500             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page). Addresses are from each place's own site or Ticketmaster.
VENUES = {
    "Arvada Center": ("Arvada", "6901 Wadsworth Blvd, Arvada, CO 80003", "https://arvadacenter.org/"),
    "Ball Arena": ("Auraria", "1000 Chopper Cir, Denver, CO 80204", "https://www.ballarena.com/"),
    "Bellco Theatre": ("Downtown", "700 14th St, Denver, CO 80202", "https://denverconvention.com/"),
    "The Black Box": ("Capitol Hill", "314 E 13th Ave, Denver, CO 80203", "https://blackboxdenver.co/"),
    "Bluebird Theater": ("City Park", "3317 E Colfax Ave, Denver, CO 80206", "https://www.bluebirdtheater.net/"),
    "Boettcher Concert Hall": ("Downtown", "1000 14th St, Denver, CO 80202", "https://coloradosymphony.org/"),
    "Boulder Theater": ("Boulder", "2032 14th St, Boulder, CO 80302", "https://www.bouldertheater.com/"),
    "Buell Theatre": ("Downtown", "1350 Curtis St, Denver, CO 80204", "https://www.artscomplex.com/"),
    "Buffalo Rose": ("Golden", "1119 Washington Ave, Golden, CO 80401", "https://buffalorosegolden.com/"),
    "The Caribou Room": ("Nederland", "55 Indian Peaks Dr, Nederland, CO 80466", "https://www.thecaribouroom.com/"),
    "Cervantes' Masterpiece Ballroom": ("Five Points", "2637 Welton St, Denver, CO 80205", "https://www.cervantesmasterpiece.com/"),
    "Cervantes' Other Side": ("Five Points", "2637 Welton St, Denver, CO 80205", "https://www.cervantesmasterpiece.com/"),
    "Chautauqua Auditorium": ("Boulder", "900 Baseline Rd, Boulder, CO 80302", "https://www.chautauqua.com/"),
    "Chaos Bloom Theater": ("Baker", "70 S Broadway, Denver, CO 80209", "https://www.chaosbloomtheater.com/"),
    "The Church Nightclub": ("Golden Triangle", "1160 Lincoln St, Denver, CO 80203", "https://coclubs.com/the-church"),
    "Club Vinyl": ("Golden Triangle", "1082 Broadway, Denver, CO 80203", "https://coclubs.com/club-vinyl"),
    "Comedy Works Downtown": ("LoDo", "1226 15th St, Denver, CO 80202", "https://www.comedyworks.com/"),
    "Comedy Works South": ("Greenwood Village", "5345 Landmark Pl, Greenwood Village, CO 80111", "https://www.comedyworks.com/"),
    "Dazzle": ("Downtown", "1080 14th St, Denver, CO 80202", "https://www.dazzledenver.com/"),
    "Denver Comedy Lounge": ("RiNo", "3559 Larimer St, Denver, CO 80205", "https://www.denvercomedylounge.com/"),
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
    "Seventh Circle Music Collective": ("Sun Valley", "2935 W 7th Ave, Denver, CO 80204", "https://7thcirclemusiccollective.org/"),
    "Skylark Lounge": ("Baker", "140 S Broadway, Denver, CO 80209", "https://www.skylarklounge.com/"),
    "Stampede": ("Aurora", "2430 S Havana St, Aurora, CO 80014", "https://www.stampedeclub.net/"),
    "Summit": ("Ballpark", "1902 Blake St, Denver, CO 80202", "https://www.summitdenver.com/"),
    "Swallow Hill Music": ("Platt Park", "71 E Yale Ave, Denver, CO 80210", "https://swallowhillmusic.org/"),
    "Velvet Elk Lounge": ("Boulder", "2037 13th St, Boulder, CO 80302", "https://www.velvetelklounge.com/"),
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
ADD_ON = _re.compile(r"(?i)club (?:level )?seating")   # "Paramount Theatre Club Seating: David Spade" is the same night, sold twice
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
    sup = _re.sub(r"(?i)^\s*(?:with|w/)\s*|\b(?:early|late) show:.*", "", sup or "").strip()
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


_LT_SKIP = _re.compile(r"(?i)ballet|spark\b|dance (?:studio|academy|theatre)|recital|nutcracker|\bplay\b|storytime|sensory|theatre for young|musical\b")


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


def comedyworks_month(text, today):
    """Comedy Works' month grid: every night of the month, which the front list cuts short. No set times here either."""
    import datetime as _dt
    a, items = _a(), []
    for td in a._soup(text).select("td[data-date]"):
        for c in td.select("li.calendar-event"):
            link = c.select_one(".calendar-event-title a[href]")
            if link:
                where = a._txt(c.select_one(".calendar-event-location"))                # it also lists shows it puts on at the Paramount and elsewhere
                if where not in VENUES:
                    continue
                items.append((where, _dt.date.fromisoformat(td["data-date"]), "", a._txt(link), "https://www.comedyworks.com" + link["href"], "", "", "", ""))
    return _out(items, today, comedy=True)


def parse_federal(text, today):
    """The Federal's page carries each show as a data block (Hold My Ticket writes them)."""
    import datetime as _dt
    import json as _json
    a, items = _a(), []
    for s in a._soup(text).select("script[type='application/ld+json']"):
        try:
            e = _json.loads(s.string or "", strict=False)
            when = _dt.datetime.fromisoformat(e["startDate"])
        except Exception:
            continue
        o = ((e.get("offers") or {}).get("offers") or [{}])[0]
        tix = o.get("url") or ""
        items.append(("The Federal Theatre", when.date(), f"{when.hour % 12 or 12}:{when.minute:02d} {'PM' if when.hour >= 12 else 'AM'}", a._sv()._unhtml(e.get("name")),
                      tix or "https://www.thefederaltheatre.com/", (e.get("image") or "").replace("http://", "https://"), a._sv()._norm_age(e.get("typicalAgeRange") or ""),
                      "$" + o["price"] if o.get("price") else "", tix))
    return _out(items, today)


def _pick_tribe(room, page, cats, comedy=False):
    """A Tribe feed, kept to the shows: some of these calendars also list classes, hikes and yoga."""
    def read(text, today):
        import json as _json
        try:
            data = _json.loads(text)
        except Exception:
            return []
        keep = []
        for e in data.get("events") or []:
            names = {c.get("name") for c in e.get("categories") or []}
            if names & cats and not any(_re.search(r"(?i)\bclass(?:es)?\b|workshop", n or "") for n in names):
                keep.append(e)
        rows = _a()._sv()._tribe_rows(_json.dumps({"events": keep}), today, room, page, skip=_SKIP, comedy=_re.compile(".") if comedy else None)
        return rows
    return read


def _site_clock(text):
    """A Squarespace page prints its times in the time zone set on that site, which isn't always the room's (Herb's is set to
    New York). Shift those, so a show typed in as 9:30 PM is listed at 9:30 PM."""
    import datetime as _dt
    import json as _json
    from zoneinfo import ZoneInfo
    try:
        data = _json.loads(text)
        site, city = ZoneInfo(data["website"]["timeZone"]), ZoneInfo(TZ)
    except Exception:
        return text
    for e in data.get("upcoming") or []:
        if e.get("startDate"):
            wall = _dt.datetime.fromtimestamp(e["startDate"] / 1000, _dt.timezone.utc).astimezone(site).replace(tzinfo=None)
            e["startDate"] = int(wall.replace(tzinfo=city).timestamp() * 1000)
    return _json.dumps(data)


def _sq(room, page, comedy=False):
    def read(text, today):
        text = _site_clock(text)
        rows = [r for r in readers.squarespace(room, page)(text, today) if not _SKIP.search(r["title"])]
        return [dict(r, contentType="comedy") for r in rows] if comedy else rows
    return read


def _sq_page(room, site):
    """A Squarespace calendar read from its page (its data version is cut off or refused)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select("article.eventlist-event--upcoming"):
            link, im, d = c.select_one(".eventlist-title-link[href]"), c.select_one("img[data-src]"), _re.search(r"/(\d{4})/(\d{1,2})/(\d{1,2})/", str(c))
            if not link:
                continue
            day = c.select_one("time.event-date[datetime]")
            when = day["datetime"] if day else "-".join(d.groups()) if d else ""
            y, mo, dd = map(int, when.split("-")) if when else (0, 0, 0)
            if not y:
                continue
            import datetime as _dt
            items.append((room, _dt.date(y, mo, dd), a._clock(a._txt(c.select_one(".event-time-12hr, .event-time-12hr-start"))), a._txt(link), site + link["href"],
                          im["data-src"] if im else "", a._sv()._norm_age(a._txt(c)[:1200]), "", ""))
        return _out(items, today)
    return read


def parse_blackbox(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("a[href^='/events/']"):
        t, im = a._txt(c.select_one("h3")), c.select_one("img[src]")
        m = _re.search(r"([A-Z][a-z]{2,8} \d{1,2}, \d{4}) at (\d{1,2}:\d\d [AP]M)", a._txt(c))
        if m and t:
            t = _re.sub(r"(?i)^sub\.mission (?:electronic tuesdays )?presents:?\s*|\s*\*sold out\*\s*$", "", t)
            items.append(("The Black Box", a._day(m.group(1), today), a._clock(m.group(2)).replace(":01 ", ":00 "), t, "https://blackboxdenver.co" + c["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_seventhcircle(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".post-container"):
        link, im = c.select_one("a.post-link[href]"), c.select_one("img.post-image[src]")
        if link:
            items.append(("Seventh Circle Music Collective", a._day(a._txt(c.select_one(".month")) + " " + a._txt(c.select_one(".date")), today), a._clock(a._txt(c.select_one(".time"))),
                          a._txt(c.select_one(".event-title")), "https://7thcirclemusiccollective.org" + link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_dcl(text, today):
    """Denver Comedy Lounge: each show's address ends in its date ("/shows/saturday-6pm-2027-01-02")."""
    import datetime as _dt
    a, items, seen = _a(), [], set()
    for c in a._soup(text).select("a[href^='/shows/']"):
        m = _re.search(r"-(\d{1,2})(?:-?(\d\d))?(am|pm)-(\d{4}-\d\d-\d\d)$", c["href"])
        if not m or c["href"] in seen:
            continue
        seen.add(c["href"])
        box = c.find_parent("div", class_=_re.compile("rounded-xl"))
        im = box.select_one("img[alt]") if box else None
        name = _re.split(r"\s+[\u2014\u2013]\s+", im["alt"])[0] if im else ""
        pic = _re.search(r"url=([^&]+)", im.get("src") or "") if im else None
        from urllib.parse import unquote
        items.append(("Denver Comedy Lounge", _dt.date.fromisoformat(m.group(4)), f"{int(m.group(1))}:{m.group(2) or '00'} {m.group(3).upper()}", name,
                      "https://www.denvercomedylounge.com" + c["href"], unquote(pic.group(1)) if pic else "", "", "", ""))
    return _out(items, today, comedy=True)


def parse_velvetelk(text, today):
    """Velvet Elk names each show after its day: "January 2, The Good Kind"."""
    a, items = _a(), []
    for c in a._soup(text).select("a.card__btn[href]"):
        m = _re.match(r"([A-Z][a-z]+ \d{1,2})(?:st|nd|rd|th)?\s*[,:\u2013-]\s*(.+)", a._txt(c.select_one(".card__heading")))
        pic = _re.search(r"url\(['\"]?([^'\")]+)", (c.select_one(".card__image") or {}).get("style") or "")
        if m:
            items.append(("Velvet Elk Lounge", a._day(m.group(1), today), "", m.group(2), "https://www.velvetelklounge.com" + c["href"], pic.group(1) if pic else "", "", "", ""))
    return _out(items, today)


_AR_SKIP = _re.compile(r"(?i)gala\b|tour\b|exhibition|reception|\bFRYS\b|sensory|pete the cat|parable|dear evan|dreamcoat|home:|welcome:|matinee")


def parse_arvada(text, today):
    """Arvada Center: its concerts only (it also puts on plays, tours and gallery nights)."""
    a, items, seen = _a(), [], set()
    for c in a._soup(text).select("a[href^='/events/'], a[href*='arvadacenter.org/events/']"):
        href = c["href"].split("#")[0]
        box = c
        for _ in range(6):
            box = box.parent
            if box is None or _re.search(r"[A-Z][a-z]+ \d{1,2}, \d{4}", a._txt(box)):
                break
        if box is None or href in seen or len(a._txt(box)) > 400:
            continue
        seen.add(href)
        m = _re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4}) at (\d{1,2}:\d\d [AP]M)", a._txt(box))
        title = a._txt(box.select_one("h1,h2,h3,h4"))
        im = box.select_one("img[src]") or (box.parent.select_one("img[src]") if box.parent else None)
        if m and title and not _AR_SKIP.search(title):
            src = im["src"] if im else ""
            items.append(("Arvada Center", a._day(m.group(1), today), a._clock(m.group(2)), title, "https://arvadacenter.org" + href if href[0] == "/" else href,
                          "https://arvadacenter.org" + src if src.startswith("/") else src, "", "", ""))
    return _out(items, today)


def parse_swallowhill(text, today):
    """Swallow Hill's concerts page. Some are at other venues around town, which their own feeds cover."""
    a, items = _a(), []
    for c in a._soup(text).select(".fwpl-result"):
        link, im = c.select_one(".event-title a[href]"), c.select_one("img[src]")
        if link and "swallow hill" in a._txt(c.select_one("[class*=event-grid-venue]")).lower():
            items.append(("Swallow Hill Music", a._day(a._txt(c.select_one(".event-dates")), today), "", a._txt(link), link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def _months(pattern, ahead=4):
    """A calendar's address for each of the next months (the plain address is this month)."""
    import datetime as _dt
    t, out = _dt.date.today(), []
    for k in range(1, ahead + 1):
        y, m = divmod(t.month - 1 + k, 12)
        out.append(pattern.format(y=t.year + y, m=m + 1))
    return out


def timed(read, first=""):
    """A list that leaves out set times: open each show's own page for it. Comedy Works runs two shows some nights,
    so a page can give more than one. A page that doesn't answer leaves the show as it was.
    first: a pattern to try before the usual ones, for a page that prints a doors time too."""
    def go(text, today):
        rows, out, pages, failed = read(text, today), [], {}, 0
        for r in rows:
            url = r.get("venueUrl") or ""
            if r.get("time") or not url or failed > 3:
                out.append(r)
                continue
            if url not in pages:
                try:
                    pages[url] = _a()._sv().fetch(url)
                except Exception:
                    pages[url], failed = "", failed + 1
            times = _page_times(pages[url], r["date"], first)
            out += [dict(r, time=t) for t in times] or [r]
        return out
    return go


def _page_times(page, date, first=""):
    """Set times for one date on a show's page, as "7:30 PM"."""
    import datetime as _dt
    a, d = _a(), _dt.date.fromisoformat(date)
    found = _re.findall(first, a._txt(a._soup(page)))[:1] if first and page else []
    found = found or _re.findall(d.strftime(r"%b 0?") + str(d.day) + r",? " + str(d.year) + r"\s+(\d{1,2}:\d\d\s*[AP]M)", page, _re.I)           # Comedy Works
    if not found:
        found = [f"{int(h) % 12 or 12}:{m} {'PM' if int(h) >= 12 else 'AM'}" for h, m in _re.findall(r'"startDate"\s*:\s*"' + date + r"[T ](\d\d):(\d\d)", page)]
    if not found:
        t = a._txt(a._soup(page)) if page else ""
        found = _re.findall(d.strftime(r"%B 0?") + str(d.day) + r", " + str(d.year) + r"\s+(\d{1,2}:\d\d\s*[ap]m)", t, _re.I)[:1]                                    # Grizzly Rose, Velvet Elk
    if not found and page:
        found = _re.findall(r"(?i)\bshow(?:time)?s?(?: starts?)?(?: at)?\s*[:@]?\s*(\d{1,2}(?::\d\d)?\s*[ap]\.?m)", t)[:1]
    return list(dict.fromkeys(t for t in (a._clock(x) for x in found) if t and t != "12:00 AM"))


_CHAU, _RISE = {"Concerts", "Special Event"}, {"Shows", "Improv Comedy Shows"}
SOURCES = [
    {"name": "Cervantes' Masterpiece Ballroom (RHP)", "parser": rhp("Cervantes' Masterpiece Ballroom", "cervantes-masterpiece-ballroom"), "urls": ["https://www.cervantesmasterpiece.com/events/"]},
    {"name": "Cervantes' Other Side (RHP)", "parser": rhp("Cervantes' Other Side", "cervantes-other-side"), "urls": ["https://www.cervantesmasterpiece.com/events/"]},
    {"name": "Larimer Lounge (RHP)", "parser": rhp("Larimer Lounge", "larimer-lounge"), "urls": ["https://larimerlounge.com/events/"]},
    {"name": "Lost Lake (RHP)", "parser": rhp("Lost Lake", "lost-lake"), "urls": ["https://lost-lake.com/events/"]},
    {"name": "Globe Hall (RHP)", "parser": rhp("Globe Hall", "globe-hall"), "urls": ["https://globehall.com/events/"]},
    {"name": "Denver Comedy Underground (SeatEngine)", "parser": parse_dcu, "urls": ["https://denvercomedyunderground.com/"]},
    {"name": "Comedy Works (calendar)", "parser": timed(comedyworks_month), "urls": ["https://www.comedyworks.com/shows/calendar"] + _months("https://www.comedyworks.com/shows/calendar?month={m}&year={y}")},
    {"name": "Oriental Theater (calendar)", "parser": parse_oriental, "urls": ["https://www.theorientaltheater.com/"]},
    {"name": "HQ (Hold My Ticket)", "parser": holdmyticket("HQ", "https://www.hqdenver.com/"), "urls": ["https://www.hqdenver.com/"]},
    {"name": "Boulder Theater and Fox Theatre (calendar)", "parser": parse_z2, "urls": ["https://z2ent.com/events"] + [f"https://z2ent.com/events?{k}_page={n}" for k in ("69d1c58c", "72231d6c") for n in (2, 3, 4)]},
    {"name": "Nissi's (calendar)", "parser": timed(parse_nissis), "urls": ["https://nissis.com/shows/"]},
    {"name": "Buffalo Rose (calendar)", "parser": parse_buffalorose, "urls": ["https://buffalorosegolden.com/shows/"]},
    {"name": "Lone Tree Arts Center (calendar)", "parser": parse_lonetree, "urls": ["https://www.lonetreeartscenter.org/"]},
    {"name": "Dazzle (VenuePilot)", "parser": lambda t, d: _b().venuepilot({"Dazzle": "Dazzle", "Dazzle Denver": "Dazzle", "Dazzle @ The Arts Complex": "Dazzle", "Dazzle at The Arts Complex": "Dazzle"}, "https://www.dazzledenver.com/live-music/")(t, d), "venuepilot": 15, "urls": ["https://www.venuepilot.co/graphql"]},
    {"name": "The Federal Theatre (Hold My Ticket)", "parser": parse_federal, "urls": ["https://www.thefederaltheatre.com/"]},
    {"name": "Grizzly Rose (TicketWeb)", "parser": timed(_b().ticketweb("Grizzly Rose")), "urls": ["https://grizzlyrose.com/event-list/"]},
    {"name": "RISE Comedy (calendar)", "parser": _pick_tribe("RISE Comedy", "https://risecomedy.com/", _RISE, comedy=True),
     "urls": [f"https://risecomedy.com/wp-json/tribe/events/v1/events?per_page=50&page={n}" for n in (1, 2, 3)]},
    {"name": "Chautauqua Auditorium (calendar)", "parser": _pick_tribe("Chautauqua Auditorium", "https://www.chautauqua.com/", _CHAU), "urls": ["https://www.chautauqua.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Herb's (calendar)", "parser": _sq("Herb's", "https://www.herbsbar.com/live-music-calendar-1"), "urls": ["https://www.herbsbar.com/live-music-calendar-1?format=json"]},
    {"name": "Lion's Lair (calendar)", "parser": _sq("Lion's Lair", "https://www.lionslairco.com/events"), "urls": ["https://www.lionslairco.com/events?format=json"]},
    {"name": "Skylark Lounge (calendar)", "parser": _sq("Skylark Lounge", "https://www.skylarklounge.com/schedule"), "urls": ["https://www.skylarklounge.com/schedule?format=json"], "may_be_empty": True},
    {"name": "The Caribou Room (calendar)", "parser": _sq_page("The Caribou Room", "https://www.thecaribouroom.com"), "urls": ["https://www.thecaribouroom.com/calendar"], "may_be_empty": True},
    {"name": "Chaos Bloom Theater (calendar)", "parser": _sq("Chaos Bloom Theater", "https://www.chaosbloomtheater.com/shows-calendar", comedy=True), "urls": ["https://www.chaosbloomtheater.com/shows-calendar?format=json"], "may_be_empty": True},
    {"name": "The Black Box (browser)", "parser": parse_blackbox, "browser": True, "urls": ["https://blackboxdenver.co/"]},
    {"name": "Seventh Circle (calendar)", "parser": parse_seventhcircle, "urls": ["https://7thcirclemusiccollective.org/"], "may_be_empty": True},
    {"name": "Denver Comedy Lounge (calendar)", "parser": parse_dcl, "urls": ["https://www.denvercomedylounge.com/", "https://www.denvercomedylounge.com/shows"], "may_be_empty": True},
    {"name": "Velvet Elk Lounge (calendar)", "parser": timed(parse_velvetelk), "urls": ["https://www.velvetelklounge.com/events/"]},
    {"name": "Arvada Center (calendar)", "parser": parse_arvada, "urls": ["https://arvadacenter.org/events"], "may_be_empty": True},
    {"name": "Swallow Hill Music (calendar)", "parser": timed(parse_swallowhill), "urls": ["https://swallowhillmusic.org/concerts/"] + [f"https://swallowhillmusic.org/concerts/?_paged={n}" for n in range(2, 9)]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# denver/captures/, and `python3 new_city.py readers denver` says which reader fits.
CAPTURE = [
]


_AGE = _re.compile(r"(?i)\s*[-\u2013]?\s*\(?\s*(?:ages?:?\s*)?(16|18|21)\s*(?:\+|and over|& over|and up)(?: (?:recommended|event|only))?\s*\)?\s*$")
_EXTRA = _re.compile(r"(?i)\b\d[- ](?:day|night|show) (?:pass|ticket)\b|\bparking\b|\bvip (?:upgrade|package)|\bupgrade\b|club (?:level )?(?:seating|access)|season tickets?\b|^suite\b|\bshuttle\b|gift card|add-?on\b|\brecital\b|\bkids'? matinee|\bdrop[- ]?in\b|^ladies night\b|\btodos gratis\b")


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
        t = _re.sub(r"(?i)\(w/ (?:with|w/|ft\.?|feat\.?) ", "(w/ ", t)
        r["title"] = _re.sub(r"\s+", " ", t).strip()
        keep.append(r)
    return _a().tidy(keep)
