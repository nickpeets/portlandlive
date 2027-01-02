"""Salt Lake City: the city file for build_city.py (private build, started 2027-01-02 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "saltlakecity"
LABEL = "Salt Lake City"
TZ = "America/Denver"
BASE = "/saltlakecity"
REGION = "UT"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('840', '841', '844')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "The Complex - Rockwell": "The Complex", "The Complex - The Grand": "The Complex", "The Complex - Salt Lake City": "The Complex", "The Complex - The Lot": "The Complex",
    "The Union Event Center - Salt Lake City": "The Union", "The Union Event Center": "The Union", "Jon M. Huntsman Center": "Huntsman Center", "Capitol Theatre - Salt Lake City": "Capitol Theatre Salt Lake City",
    "Egyptian Theatre - UT": "Egyptian Theatre Park City", "Peery's Egyptian Theatre": "Peery's Egyptian Theater", "Delta Hall at the Eccles": "Eccles Theater", "Kingsbury Hall Salt Lake City": "Kingsbury Hall",
    "Wiseguys Comedy Club - Salt Lake City": "Wiseguys Comedy Club", "The Depot - Salt Lake City": "The Depot", "The State Room - Salt Lake City": "The State Room",
}
PICK_ROOMS = {"Delta Center", "Maverik Center", "Utah First Credit Union Amphitheatre", "Rice-Eccles Stadium", "America First Field", "Eccles Theater", "Kingsbury Hall", "Abravanel Hall",
              "The Union", "The Complex", "The Depot", "Sandy Amphitheater", "Red Butte Garden", "The Commonwealth Room", "The State Room", "Soundwell", "The Urban Lounge", "Kilby Court",
              "Metro Music Hall", "Wiseguys Comedy Club"}          # the big rooms, for Nick's Picks
# The daily TONIGHT post, biggest first.
TONIGHT_ROOMS = [
    ["Delta Center", "Rice-Eccles Stadium", "Utah First Credit Union Amphitheatre", "America First Field", "Maverik Center", "Eccles Theater", "Huntsman Center"],
    ["The Union", "Kingsbury Hall", "Sandy Amphitheater", "Red Butte Garden", "The Depot", "The Complex", "Abravanel Hall"],
    ["The Commonwealth Room", "Metro Music Hall", "Soundwell", "The State Room", "The Urban Lounge", "Wiseguys Comedy Club", "Sky SLC"],
    ["Kilby Court", "The DLC", "International Artist Lounge", "Aces High Saloon", "The Pearl on Main", "Liquid Joe's", "A Bar Named Sue", "The Westerner"],
]
TONIGHT_COLORS = ((176, 32, 47), (18, 39, 48))   # a crimson ticket, dusk on the lake
TONIGHT_ACCENT = (244, 234, 214)
FAR_AREAS = [("Park City", "40.6461,-111.4980", 9), ("Ogden", "41.2230,-111.9738", 9), ("Provo", "40.2638,-111.6785", 10)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"Wiseguys Ogden", "Peery's Egyptian Theater", "Ogden Amphitheater", "Velour Live Music Gallery", "Covey Center for the Arts"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = {"Egyptian Theatre Park City", "The Marquis Park City", "The Comedy Bar Park City"}           # small rooms 20+ miles out that are already in the feed
CENTER = "40.7608,-111.8910"
RADIUS = 25
MIN_SHOWS = 400             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "801 Event Center": ("Fairpark", "1055 W North Temple St, Salt Lake City, UT 84116", "https://www.801eventcenter.com/"),
    "A Bar Named Sue": ("Millcreek", "3928 S Highland Dr, Salt Lake City, UT 84124", "https://www.abarnamedsue.com/"),
    "A Bar Named Sue on State": ("Midvale", "8136 S State St, Midvale, UT 84047", "https://www.abarnamedsue.com/"),
    "Abravanel Hall": ("Downtown", "123 W South Temple, Salt Lake City, UT 84101", "https://utahsymphony.org/"),
    "Aces High Saloon": ("Ballpark", "1588 S State St, Salt Lake City, UT 84115", "https://aceshighsaloon.com/"),
    "America First Field": ("Sandy", "9256 S State St, Sandy, UT 84070", "https://www.americafirstfield.com/"),
    "Capitol Theatre Salt Lake City": ("Downtown", "50 W 200 S, Salt Lake City, UT 84101", "https://www.saltlakecountyarts.org/"),
    "The Comedy Bar Park City": ("Park City", "625 Main St, Park City, UT 84060", "https://www.eventbrite.com/o/121782882296"),
    "The Commonwealth Room": ("South Salt Lake", "195 W 2100 S, South Salt Lake, UT 84115", "https://thestateroompresents.com/"),
    "The Complex": ("Downtown", "536 W 100 S, Salt Lake City, UT 84101", "https://www.thecomplexslc.com/"),
    "Delta Center": ("Downtown", "301 W South Temple, Salt Lake City, UT 84101", "https://www.deltacenter.com/"),
    "The Depot": ("The Gateway", "13 N 400 W, Salt Lake City, UT 84101", "https://www.depotslc.com/"),
    "The DLC": ("Downtown", "5 E 400 S, Salt Lake City, UT 84111", "https://www.quartersslc.com/"),
    "Eccles Theater": ("Downtown", "131 S Main St, Salt Lake City, UT 84111", "https://www.live-at-the-eccles.com/"),
    "Egyptian Theatre Park City": ("Park City", "328 Main St, Park City, UT 84060", "https://parkcityshows.com/"),
    "Hopkins Brewing Company": ("Sugar House", "1048 E 2100 S, Salt Lake City, UT 84106", "https://www.hopkinsbrewingcompany.com/"),
    "International Artist Lounge": ("Downtown", "342 S State St, Salt Lake City, UT 84111", "https://www.24tix.com/venue/2wyc2qkxdneinjqaxfl2agbnjm"),
    "Kilby Court": ("Granary District", "741 S Kilby Ct, Salt Lake City, UT 84101", "https://www.kilbycourt.com/"),
    "Kingsbury Hall": ("University", "1395 E Presidents Cir, Salt Lake City, UT 84112", "https://utahpresents.org/"),
    "Liquid Joe's": ("Millcreek", "1249 E 3300 S, Salt Lake City, UT 84106", "https://www.liquidjoes.net/"),
    "The Marquis Park City": ("Park City", "427 Main St, Park City, UT 84060", "https://www.themarquispc.com/"),
    "Maverik Center": ("West Valley City", "3200 S Decker Lake Dr, West Valley City, UT 84119", "https://www.maverikcenter.com/"),
    "Metro Music Hall": ("The Gateway", "615 W 100 S, Salt Lake City, UT 84101", "https://www.metromusichall.com/"),
    "Mid-Valley Performing Arts Center": ("Taylorsville", "2525 Taylorsville Blvd, Taylorsville, UT 84129", "https://www.saltlakecountyarts.org/"),
    "The Pearl on Main": ("Midvale", "7711 S Main St, Midvale, UT 84047", "https://thepearlonmain.com/"),
    "The Plaza at America First Field": ("Sandy", "9256 S State St, Sandy, UT 84070", "https://www.americafirstfield.com/"),
    "Regent Street Black Box": ("Downtown", "144 S Regent St, Salt Lake City, UT 84111", "https://www.saltlakecountyarts.org/"),
    "Rice-Eccles Stadium": ("University", "451 S 1400 E, Salt Lake City, UT 84112", "https://stadium.utah.edu/"),
    "Rose Wagner Performing Arts Center": ("Downtown", "138 W 300 S, Salt Lake City, UT 84101", "https://www.saltlakecountyarts.org/"),
    "Sandy Amphitheater": ("Sandy", "1245 E 9400 S, Sandy, UT 84094", "https://www.sandyamp.com/"),
    "Sky SLC": ("Downtown", "149 W Pierpont Ave, Salt Lake City, UT 84101", "https://skyslc.com/"),
    "Soundwell": ("Downtown", "149 W 200 S, Salt Lake City, UT 84101", "https://www.soundwellslc.com/"),
    "Clubhouse on South Temple": ("East Downtown", "850 E South Temple, Salt Lake City, UT 84102", "https://www.clubhouseslc.com/upcoming-events"),
    "Leatherheads Sports Bar": ("Draper", "12147 S State St, Draper, UT 84020", "https://www.24tix.com/venue/yzsb4i42mjajbjtsvzd6d55ioy"),
    "The State Room": ("Downtown", "638 S State St, Salt Lake City, UT 84111", "https://thestateroompresents.com/"),
    "The Tavernacle": ("Downtown", "50 W Broadway, Salt Lake City, UT 84101", "https://www.tavernacle.com/"),
    "The Union": ("Fairpark", "235 N 500 W, Salt Lake City, UT 84116", "https://www.theunioneventcenter.com/"),
    "The Urban Lounge": ("Central City", "241 S 500 E, Salt Lake City, UT 84102", "https://www.theurbanloungeslc.com/"),
    "Utah First Credit Union Amphitheatre": ("West Valley City", "5150 S 6055 W, West Valley City, UT 84118", "https://www.livenation.com/"),
    "Velour Live Music Gallery": ("Provo", "135 N University Ave, Provo, UT 84601", "https://velourlive.com/"),
    "The Westerner": ("West Valley City", "3360 S Redwood Rd, West Valley City, UT 84119", "https://westernerslc.com/"),
    "Wiseguys Comedy Club": ("The Gateway", "190 S 400 W, Salt Lake City, UT 84101", "https://www.wiseguyscomedy.com/utah"),
    "Wiseguys Ogden": ("Ogden", "269 Historic 25th St, Ogden, UT 84401", "https://www.wiseguyscomedy.com/utah/ogden/historic-ogden"),
}
TM_ALIASES = {              # Ticketmaster's spelling -> the name above
    "Kingsbury Hall Salt Lake City": "Kingsbury Hall", "The Union Event Center": "The Union", "Pearl on Main": "The Pearl on Main", "The Pearl On Main": "The Pearl on Main",
    "Canyon View Credit Union Stage at Maverik Center": "Maverik Center", "Rockwell at The Complex": "The Complex", "The Grand at The Complex": "The Complex", "The Lot at The Complex": "The Complex",
    "Wiseguys Comedy Cafe": "Wiseguys Comedy Club", "Wiseguys": "Wiseguys Comedy Club", "Jon M. Huntsman Center": "Huntsman Center", "Urban Lounge": "The Urban Lounge",
    "Janet Quinney Lawson Capitol Theatre": "Capitol Theatre Salt Lake City", "Capitol Theatre": "Capitol Theatre Salt Lake City", "Egyptian Theatre": "Egyptian Theatre Park City",
    "Maurice Abravanel Hall": "Abravanel Hall", "George S. and Dolores Dore Eccles Theater": "Eccles Theater", "Delta Hall at Eccles Theater": "Eccles Theater",
}
ZIP_HOODS = {"84101": "Downtown", "84111": "Downtown", "84102": "Central City", "84103": "The Avenues", "84104": "Poplar Grove", "84105": "9th & 9th", "84106": "Sugar House", "84112": "University",
             "84115": "South Salt Lake", "84116": "Fairpark"}                 # ZIP -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = _re.compile(r"(?i)theater at mount jordan|hale centre|lindquist field|the ballpark")   # plays and ball games
ADD_ON = _re.compile(r"(?i)club (?:level )?(?:seating|access)|\bsuites?\b.*(?:deposit|rental)|fast lane")
AEG_IDS = {"376": "The Complex"}   # its four rooms share one door and one address; named here so a night with no probe still has them


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'").replace("\u00e9", "e")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\s*[-,]\s*(Salt Lake City|UT|Salt Lake City,\s*UT)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


# ---- shared helpers (Austin's: dates, clocks, rows; Denver's: one show's own page for its set time) ----
def _a():
    import city_austin
    return city_austin


def _d():
    import city_denver
    return city_denver


_SKIP = _re.compile(r"(?i)karaok[ei]|\btrivia\b|\bbingo\b|\bpoker\b|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b|gift card|sewing circle|girls night out|male (?:fashion|revue)|"
                    r"\bauditions?\b|\bufc\b|\brecital\b|thirsty thursday|nintendo|live stream|watch party|down under|^lounge night$|finishing touches|\blucha\b|wrestling|movie (?:club )?night|movie club")


def _out(items, today, comedy=False):
    import city_bayarea
    return city_bayarea._out([i for i in items if i[3] and not _SKIP.search(i[3])], today, comedy)


def _with(title, sup):
    sup = _re.sub(r"(?i)^\s*(?:with|w/|&)\s+|^an evening with\W*$", "", sup or "").strip()
    return f"{title} (w/ {sup})" if sup and sup.lower() not in title.lower() else title


def tix_widget(room, page):
    """24tix's list, drawn by its own script on the room's home page (Kilby Court, The Urban Lounge, Metro Music Hall)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".tix__widget"):
            t, link, im = a._txt(c.select_one(".tix__title--headliner")), c.select_one("a.tix__button[href]"), c.select_one(".tix__widget--img img[src]")
            when = a._txt(c.select_one(".tix__eventtime"))
            m = _re.search(r"(?i)event:\s*(\d{1,2}:\d\d\s*[ap]m)", when)
            where = clean_tm_venue(a._txt(c.select_one(".tix__venue")))
            items.append((where if where in VENUES else room, a._day(a._txt(c.select_one(".tix__date")), today), a._clock(m.group(1) if m else when), _with(t, a._txt(c.select_one(".tix__title--support"))),
                          link["href"] if link else page, im["src"] if im else "", a._sv()._norm_age(a._txt(c.select_one(".tix__agerestriction"))), "", link["href"] if link else ""))
        return _out(items, today)
    return read


def tix_page(room):
    """A venue's own page on 24tix ("Wed, Jan 6 / 07:00PM")."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".card-event"):
            link, im = c.select_one(".event-title a[href]"), c.select_one("img[src]")
            if link:
                when = a._txt(c.select_one(".event-start"))
                items.append((room, a._day(when, today), a._clock(when), a._txt(link), link["href"], im["src"] if im else "", a._sv()._norm_age(a._txt(c.select_one(".restriction"))), "", link["href"]))
        return _out(items, today)
    return read


def parse_eventlive(room, page):
    """Soundwell and Sky SLC (the same people, the same page)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".event-wrapper"):
            link, im = c.select_one("a.event-link[href], a.event-image[href]"), c.select_one("img[src]")
            feats = [a._txt(x) for x in c.select("h4.event-feature") if a._txt(x)]
            when = a._txt(c.select_one(".date.month")) + " " + a._txt(c.select_one(".date.number"))
            items.append((room, a._day(when, today), a._clock(a._txt(c.select_one(".event-time"))), _with(a._txt(c.select_one(".event-name")), feats[0] if feats and not _re.search(r"(?i)new date|sold out|low tickets", feats[0]) else ""),
                          link["href"] if link else page, im["src"] if im else "", a._sv()._norm_age(a._txt(c.select_one(".event-age"))), "", link["href"] if link else ""))
        return _out(items, today)
    return read


_SR_SUP = {}               # show page -> its support acts, which only the front page names


def parse_stateroom(text, today):
    """The State Room Presents: its two rooms, and what it puts on at the Eccles. The full list has every show with its
    picture; the front page stops after a month but names the support. Neither gives set times."""
    a, items, site = _a(), [], "https://thestateroompresents.com"
    soup = a._soup(text)
    for c in soup.select(".up-title a[href]"):
        _SR_SUP[c["href"]] = a._txt(c.find_parent("div", class_="row").select_one(".up-subtitle"))
    for c in soup.select(".allevents-event"):
        link, im, buy, room = c.select_one(".allevents-title a[href]"), c.select_one("img[src]"), c.select_one(".allevents-link a[href]"), clean_tm_venue(a._txt(c.select_one(".allevents-venue2")))
        if link and room in VENUES:
            items.append((room, a._day(a._txt(c.select_one(".allevents-date")), today), "", _with(_re.sub(r"^\[[^\]]*\]\s*", "", a._txt(link)), _SR_SUP.get(link["href"])),
                          site + link["href"], im["src"] if im else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


def parse_clubhouse(text, today):
    """The Clubhouse on South Temple's own list, its concerts only. A 3 PM start is when it opens for set-up, not the show."""
    import json as _json
    import datetime as _dt
    import zoneinfo
    items, page = [], "https://www.clubhouseslc.com"
    for e in _json.loads(text).get("items") or []:
        t = _a()._sv()._unhtml(e.get("title") or "").strip()
        if _re.search(r"(?i)candlelight|jazz|concert|comedy|live music", t) and e.get("startDate"):
            d = _dt.datetime.fromtimestamp(e["startDate"] / 1000, zoneinfo.ZoneInfo(TZ))
            items.append(("Clubhouse on South Temple", d.date(), "" if d.hour < 17 else d.strftime("%I:%M %p").lstrip("0"), t, page + (e.get("fullUrl") or ""), e.get("assetUrl") or "", "", "", ""))
    return _out(items, today)


def _wg_room(name):
    return "Wiseguys Ogden" if "ogden" in name.lower() else "Wiseguys Comedy Club"


_WG_TIMED = set()          # (date, page) of the shows whose time we have; the month list below asks only about the others


def parse_wiseguys(text, today):
    """Wiseguys' next thirty shows at a room, with set times (each page carries the list for search engines)."""
    import json as _json
    a, items = _a(), []
    for s in a._soup(text).select("script[type='application/ld+json']"):
        try:
            data = _json.loads(s.string or "", strict=False)
        except Exception:
            continue
        for x in (data.get("itemListElement") or []) if isinstance(data, dict) else []:
            e = x.get("item")
            if not isinstance(e, dict) or not e.get("startDate"):
                continue
            pic = e.get("image") or ""
            _WG_TIMED.add((_iso(e["startDate"])[0], e.get("url") or ""))
            items.append((_wg_room((e.get("location") or {}).get("name") or ""), _iso(e["startDate"])[0], _iso(e["startDate"])[1], a._sv()._unhtml(e.get("name") or "").strip("\u200b "), e.get("url") or "",
                          pic[0] if isinstance(pic, list) and pic else pic, "", "", ""))
    return _out(items, today, comedy=True)


def parse_wiseguys_cal(text, today):
    """Wiseguys' whole calendar: every night, every room, no set times."""
    import datetime as _dt
    from urllib.parse import unquote
    a, items = _a(), []
    for day in a._soup(text).select("div[id^=schedule-]"):
        for c in day.select("a[href*='/e/']"):
            d, page = _dt.date.fromisoformat(day["id"][9:]), "https://www.wiseguyscomedy.com" + c["href"]
            if (d, page) in _WG_TIMED or "/the-showroom/" in page:      # the big room's own ticket list has every night with its time
                continue
            im = c.select_one("img[src]")
            pic = _re.search(r"url=([^&]+)", im["src"]) if im else None
            items.append((_wg_room(c["href"]), d, "", a._txt(c.select_one("h3")).strip("\u200b "), page,
                          unquote(pic.group(1)) if pic else "", "", "", ""))
    return _out(items, today, comedy=True)


def _iso(s):
    """'2027-01-02T18:30:00-07:00' -> (date, '6:30 PM')."""
    import datetime as _dt
    m = _re.match(r"(\d{4}-\d\d-\d\d)(?:[T ](\d\d):(\d\d))?", s or "")
    if not m:
        return None, ""
    h = int(m.group(2) or 0)
    return _dt.date.fromisoformat(m.group(1)), f"{h % 12 or 12}:{m.group(3)} {'PM' if h >= 12 else 'AM'}" if m.group(2) else ""


_ART_ROOMS = {"abravanel": "Abravanel Hall", "capitol theatre": "Capitol Theatre Salt Lake City", "regent street": "Regent Street Black Box", "eccles theater": "Eccles Theater",
              "rose wagner": "Rose Wagner Performing Arts Center", "mid-valley": "Mid-Valley Performing Arts Center"}


def _nights(text, today):
    """'January 29 - 30, 2027', 'Feb 27 - Mar 1, 2027' or one date -> every date of it (ten at most)."""
    import datetime as _dt
    a = _a()
    m = _re.search(r"([A-Z][a-z]+)\.? (\d{1,2})\s*[\u2013-]\s*(?:([A-Z][a-z]+)\.? )?(\d{1,2}), (\d{4})", text or "")
    if not m:
        d = a._day(text, today)
        return [d] if d else []
    first, last = a._day(f"{m.group(1)} {m.group(2)}, {m.group(5)}", today), a._day(f"{m.group(3) or m.group(1)} {m.group(4)}, {m.group(5)}", today)
    return [first + _dt.timedelta(days=n) for n in range(min((last - first).days, 9) + 1)] if first and last and last >= first else []


def parse_arttix(text, today):
    """Salt Lake County's theaters (Abravanel, Eccles, Rose Wagner, Capitol): their concerts and comedy, not the plays and ballet."""
    a, items = _a(), []
    for c in a._soup(text).select("article.card"):
        kinds = {a._txt(x) for x in c.select(".card__recurring-item")}
        g = _re.search(r"Genre: ([A-Za-z]+)", a._txt(c.select_one(".card__category-trigger")) or a._txt(c))
        kinds |= {g.group(1)} if g else set()
        who, link = a._txt(c.select_one(".card__category-text")), c.select_one(".card__title a[href]")
        if link and _re.search(r"(?i)\bin concert\b", a._txt(link)):      # a film with the orchestra is filed under Film
            kinds = {"Concert"}
        laughs = any(_re.search(r"(?i)comedy", k) for k in kinds)
        if not link or not (laughs or any(_re.search(r"(?i)concert|music|symphony|jazz", k) for k in kinds)) or _re.search(r"(?i)musical|theatre|theater|ballet|opera|dance", " ".join(kinds)) and not laughs:
            continue
        place = a._txt(c.select_one(".meta-list__text--venue")).lower()
        room = next((v for k, v in _ART_ROOMS.items() if k in place), None)
        if not room or _re.search(r"(?i)youth|academy|studio|school|^utah symphony", who):      # the Symphony's own calendar has its nights, with times
            continue
        im, buy = c.select_one("img.card__image[src]"), c.select_one("a[href*='arttix.org']")
        for d in _nights(a._txt(c.select_one(".card__date-full")), today):
            row = (room, d, a._clock(a._txt(c.select_one(".meta-list__text--time"))), a._txt(link), link["href"], im["src"] if im else "", "", "", buy["href"] if buy else "")
            items.append((row, laughs))
    return _out([r for r, l in items if not l], today) + _out([r for r, l in items if l], today, comedy=True)


_UP_SKIP = _re.compile(r"(?i)lecture|youth theatre|twelve|banff|ballet|dance|compagnie|st-pierre|stories|add-on|\bopera\b|guts")


def parse_kingsbury(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".isotope_item[data-date]"):
        link, im, sub = c.select_one(".card-title a[href]"), c.select_one("img[src]"), a._txt(c.select_one(".upcominggridsubtitle"))
        if not link or _UP_SKIP.search(link["href"] + " " + a._txt(link)) or "kingsbury" not in a._txt(c.select_one(".upcominggridvenue")).lower():
            continue
        d, t = _iso(c["data-date"])
        items.append(("Kingsbury Hall", d, t, a._txt(link) + (f": {sub}" if sub and len(sub) < 60 else ""), "https://utahpresents.org" + link["href"], "https://utahpresents.org" + im["src"] if im else "", "", "", ""))
    return _out(items, today)


_PC_PLAYS = _re.compile(r"(?i)footloose|la mancha|newsies|full monty|music man|9 to 5|rocky horror|musical|nutcracker|\bplay\b")


def parse_egyptian(text, today):
    """Egyptian Theatre Park City: each act stays a few nights, and the blurb says which and when ("Thursday - Saturday 8pm")."""
    a, items = _a(), []
    days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    for c in a._soup(text).select("div.event"):
        link, im, t = c.select_one("a[href*='/event/']"), c.select_one(".flyer img[src]"), a._txt(c.select_one("h3"))
        if not link or not t or _PC_PLAYS.search(t):
            continue
        m = _re.search(r"(?i)show ?times?:?([^.]*?\d{1,2}(?::\d\d)? ?[ap]m)", a._txt(c))
        said = m.group(1) if m else ""
        names = [days.index(x[:3].lower()) for x in _re.findall(r"(?i)\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*", said)]
        on = set(range(names[0], names[-1] + 1)) if len(names) > 1 and "-" in said and names[0] < names[-1] else set(names)
        for d in _nights(a._txt(c.select_one(".thedate")), today):
            if on and d.weekday() not in on:      # "Sunday 6pm" at another hour: listed without a time rather than a wrong one
                clock = ""
            else:
                clock = a._clock(said)
            items.append(("Egyptian Theatre Park City", d, clock, _re.sub(r"(?i)\s*-\s*sold out.*$", "", t), "https://parkcityshows.com" + link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_marquis(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("[data-artisttitle][data-onsitedate]"):
        im, tix = c.select_one("img[src]"), c.get("data-ticketurl") or ""
        items.append(("The Marquis Park City", a._day(c["data-onsitedate"], today), a._clock(c.get("data-doortime")), _re.sub(r"(?i)^.{2,30} presents:\s*", "", c["data-artisttitle"]).strip(), tix or "https://www.themarquispc.com/events/",
                      im["src"] if im else "", "", "", tix))
    return _out(items, today)


def parse_sue(text, today):
    """A Bar Named Sue, two bars. A note for each bar lists the whole month ("1/8 - WESTGATE RISING", 10 PM unless it says
    otherwise); some nights have an entry of their own too, with the poster."""
    import datetime as _dt
    import json as _json
    a, items, pics = _a(), [], {}
    for e in _json.loads(text).get("upcoming") or []:
        m = _re.match(r"(.+?)\s*@\s*(STATE|HIGHLAND)\s*$", a._sv()._unhtml(e.get("title") or ""), _re.I)
        if not m:
            continue
        room, name = "A Bar Named Sue on State" if m.group(2).upper() == "STATE" else "A Bar Named Sue", m.group(1).strip()
        if not _re.search(r"(?i)\bevents\b", name):
            pics[(room, _key(name))] = (e.get("assetUrl") or "", "https://www.abarnamedsue.com" + (e.get("fullUrl") or "/events"))
            continue
        note = a._txt(a._soup(e.get("body") or "")).split("#block-")[0]
        start = a._clock((_re.search(r"(?i)start at (\d{1,2} ?[ap]m)", note) or ["", ""])[1])
        for mo, d, who in _re.findall(r"(\d{1,2})/(\d{1,2})\s*-\s*(.+?)(?=\s*\d{1,2}/\d{1,2}\s*-|$)", note):
            try:
                day = _dt.date(today.year, int(mo), int(d))
            except ValueError:
                continue
            if (today - day).days > 300:
                day = day.replace(year=today.year + 1)
            if _re.match(r"(?i)\W*(?:tba|tbd|closed)\b", who) or len(who) > 60:
                continue
            items.append([room, day, start, who.strip(" -").title().replace("W/", "w/ "), "", "", "", "", ""])
    for x in items:
        x[5], x[4] = pics.get((x[0], _key(x[3])), ("", "https://www.abarnamedsue.com/events"))
    return _out([tuple(x) for x in items], today)


def _key(name):
    return _re.sub(r"^the|[^a-z0-9]", "", name.lower())


def parse_velour(text, today):
    """Velour (Provo): its calendar service answers oldest first, 33 pages of it, so the last pages are the ones to read."""
    import json as _json
    a, items = _a(), []
    data = _json.loads(text)
    total, seen = int((data.get("pages") or {}).get("total") or 1), list(data.get("events") or [])
    for n in range(max(2, total - 2), total + 1):
        seen += _json.loads(a._sv().fetch(_VELOUR.format(n))).get("events") or []
    for e in seen:
        d, t = _iso(e.get("timezoneStart"))
        name = a._sv()._unhtml(e.get("summary") or "").strip(" *")
        if d and not _re.search(r"(?i)closed|holiday break|private", name):
            items.append(("Velour Live Music Gallery", d, t, name, e.get("url") or "https://velourlive.com/shows", e.get("image") or "", "", "", ""))
    return _out(items, today)


_VELOUR = "https://api.eventcalendarapp.com/events?id=10761&page={}&widgetUuid=02e112b7-44aa-41fc-9d2d-1d0fe0e960d0"


def parse_liquidjoes(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".event-paging"):
        link, im, when = c.select_one("a[href*=ticketsauce]"), c.select_one("img[src]"), a._txt(c.select_one(".dateTimeSummary"))
        name = _re.sub(r"(?i)\s*-\s*friday, saturday and sunday$", "", a._txt(c.select_one(".eventName")))
        if link:
            items.append(("Liquid Joe's", a._day(when, today), a._clock(when), name.title() if name.isupper() else name, link["href"], im["src"] if im else "", "", "", link["href"]))
    return _out(items, today)


def parse_comedybar(text, today):
    """The Comedy Bar, inside Downstairs on Main Street, Park City: "FRIDAY JANUARY 8: SAM TRIPOLI"."""
    import json as _json
    a, items, seen = _a(), [], set()
    for m in _re.finditer(r'"name":("(?:[^"\\]|\\.)+"),"url":"(https://www\.eventbrite\.com/e/[^"]+)","start_date":"([^"]+)","start_time":"([^"]+)"', text):
        name, url = _re.sub(r"^[A-Z]+DAY [A-Z]+ \d{1,2}:\s*", "", _json.loads(m.group(1))), m.group(2)
        pic = _re.search(r'"image":\{"url":("(?:[^"\\]|\\.)+")', text[m.end():m.end() + 1500])
        d, t = _iso(m.group(3) + "T" + m.group(4))
        if url not in seen:
            seen.add(url)
            items.append(("The Comedy Bar Park City", d, t, _re.sub(r"'S\b", "'s", name.title()) if name.isupper() else name, url, _json.loads(pic.group(1)) if pic else "", "", "", url))
    return _out(items, today, comedy=True)


def parse_symphony(text, today):
    """The Utah Symphony's season at Abravanel Hall, with set times (the county's list shows a run without them)."""
    a, items = _a(), []
    for c in a._soup(text).select(".right-side"):
        link, t = c.select_one(".content a[href]"), a._txt(c.select_one("h2.title"))
        box = c.parent
        im = box.select_one("img[data-src], img[data-lazy-src], img[src^=http]") if box else None
        buy = c.select_one("a.buy_tickets[href]")
        for li in c.select(".show-time li"):
            when = a._txt(li)
            if "abravanel" in when.lower() and link:
                items.append(("Abravanel Hall", a._day(when, today), a._clock(when), t, link["href"], (im.get("data-src") or im.get("data-lazy-src") or im.get("src") or "") if im else "", "", "", buy["href"] if buy else ""))
    return _out(items, today)


def wg_times(read):
    """Wiseguys' month list has no set times; each act's own page does, for every night of the run."""
    def go(text, today):
        out, pages, failed = [], {}, 0
        for r in read(text, today):
            url = r["venueUrl"]
            if url not in pages and failed < 4:
                try:
                    pages[url] = _a()._sv().fetch(url)
                except Exception:
                    pages[url], failed = "", failed + 1
            times = list(dict.fromkeys(_re.findall(r'(?i)datetime="' + r["date"] + r'T(\d\d:\d\d)', pages.get(url, ""))))
            out += [dict(r, time=_iso(r["date"] + "T" + t)[1]) for t in times] or [r]
        return out
    return go


def tribe(room, page, strip=None, only=None):
    def read(text, today):
        rows = []
        for r in readers.tribe(room, page)(text, today):
            t = r["title"]
            if only and not only.search(t):
                continue
            t = (strip.sub("", t) if strip else t).strip(" -\u2013:")
            if t and not _SKIP.search(t):
                rows.append(dict(r, title=t, time="" if r.get("time") == "12:00 AM" else r.get("time") or ""))
        return rows
    return read


def parse_tavernacle(text, today):
    """Dueling pianos only; most nights here are karaoke."""
    a, items = _a(), []
    page = a._txt(a._soup(text))
    page = page[page.find("Today & Upcoming"):]
    for m in _re.finditer(r"[A-Z][a-z]+day, ([A-Z][a-z]+ \d{1,2}, \d{4})(.*?)(?=[A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4}|Previous|$)", page):
        t = _re.search(r"(\d{1,2}(?::\d\d)? [AP]M) DUELING PIANOS", m.group(2))
        if t:
            items.append(("The Tavernacle", a._day(m.group(1), today), a._clock(t.group(1)), "Dueling Pianos", "https://www.tavernacle.com/schedule", "", "21+", "", ""))
    return _out(items, today)


def parse_hopkins(text, today):
    """Hopkins' two standing nights, for as long as its own page says so."""
    import datetime as _dt
    a, items = _a(), []
    page = a._txt(a._soup(text))
    for day, n in (("Wednesday", 2), ("Thursday", 3)):
        m = _re.search(day + r": Live Music - (Jazz [A-Z][a-z]+) (\d{1,2})-\d{1,2}", page)
        for k in range(5 if m else 0):
            d = today + _dt.timedelta(days=(n - today.weekday()) % 7 + 7 * k)
            items.append(("Hopkins Brewing Company", d, f"{m.group(2)}:00 PM", m.group(1), "https://www.hopkinsbrewingcompany.com/music-events/", "", "", "", ""))
    return _out(items, today)


_PEARL = _re.compile(r"(?i)^(?:the pearl|j?rc events|noir rose productions)\s+presents\s*:?\s*[-\u2013]?\s*")
_WG = "https://www.wiseguyscomedy.com/utah"
SOURCES = [
    {"name": "Kilby Court (24tix, browser)", "parser": tix_widget("Kilby Court", "https://www.kilbycourt.com/"), "browser": True, "urls": ["https://www.kilbycourt.com/"]},
    {"name": "The Urban Lounge (24tix, browser)", "parser": tix_widget("The Urban Lounge", "https://www.theurbanloungeslc.com/"), "browser": True, "urls": ["https://www.theurbanloungeslc.com/"]},
    {"name": "Metro Music Hall (24tix, browser)", "parser": tix_widget("Metro Music Hall", "https://www.metromusichall.com/"), "browser": True, "urls": ["https://www.metromusichall.com/"]},
    {"name": "International Artist Lounge (24tix)", "parser": tix_page("International Artist Lounge"), "urls": ["https://www.24tix.com/venue/2wyc2qkxdneinjqaxfl2agbnjm"]},
    {"name": "Leatherheads Sports Bar (24tix)", "parser": tix_page("Leatherheads Sports Bar"), "may_be_empty": True, "urls": ["https://www.24tix.com/venue/yzsb4i42mjajbjtsvzd6d55ioy"]},
    {"name": "The DLC (24tix)", "parser": tix_page("The DLC"), "urls": ["https://www.24tix.com/venue/daemnhnduracjklhmlzcfoqtgq"]},
    {"name": "Soundwell (calendar)", "parser": parse_eventlive("Soundwell", "https://www.soundwellslc.com/events/"), "urls": ["https://www.soundwellslc.com/events/"]},
    {"name": "Sky SLC (calendar)", "parser": parse_eventlive("Sky SLC", "https://skyslc.com/events/"), "urls": ["https://skyslc.com/events/"]},
    {"name": "The State Room + The Commonwealth Room (calendar)", "parser": lambda t, d: _d().timed(parse_stateroom)(t, d), "urls": ["https://thestateroompresents.com/", "https://thestateroompresents.com/state-room-presents"]},   # front page first: it names the support
    {"name": "Wiseguys Comedy Club + Wiseguys Ogden (calendar)", "parser": parse_wiseguys,
     "urls": [_WG, _WG + "/salt-lake-city/the-showroom", _WG + "/salt-lake-city/the-cabaret", _WG + "/salt-lake-city/the-rickles-room", _WG + "/ogden/historic-ogden"]},
    {"name": "Wiseguys Comedy Club (SeatEngine)", "parser": readers.seatengine("Wiseguys Comedy Club", _WG, TZ), "urls": ["https://downtown-slc-wiseguyscomedy-com.seatengine.com/events"]},
    {"name": "Wiseguys Comedy Club (month list)", "parser": wg_times(parse_wiseguys_cal), "may_be_empty": True, "urls": [_WG + "/calendar"]},
    {"name": "Abravanel Hall (Utah Symphony)", "parser": parse_symphony, "urls": ["https://utahsymphony.org/calendar/"]},
    {"name": "Abravanel Hall + Eccles Theater (ArtTix)", "parser": parse_arttix, "urls": [f"https://saltlakecountyarts.org/events/?paged={n}" for n in range(1, 12)]},
    {"name": "Kingsbury Hall (calendar)", "parser": parse_kingsbury, "urls": ["https://utahpresents.org/events/all-upcoming-events"]},
    {"name": "Egyptian Theatre Park City (calendar)", "parser": parse_egyptian, "urls": ["https://parkcityshows.com/shows-ticketing/upcoming-shows/events"]},
    {"name": "The Marquis Park City (calendar)", "parser": parse_marquis, "urls": ["https://www.themarquispc.com/events/"], "may_be_empty": True},
    {"name": "Aces High Saloon (calendar)", "parser": tribe("Aces High Saloon", "https://aceshighsaloon.com/"), "urls": ["https://aceshighsaloon.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "The Pearl on Main (calendar)", "parser": tribe("The Pearl on Main", "https://thepearlonmain.com/", _PEARL), "urls": ["https://thepearlonmain.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "The Westerner (calendar)", "parser": tribe("The Westerner", "https://westernerslc.com/", _re.compile(r"(?i)^live music:\s*"), _re.compile(r"(?i)^live music:")),
     "urls": ["https://westernerslc.com/wp-json/tribe/events/v1/events?per_page=50"], "may_be_empty": True},
    {"name": "A Bar Named Sue + A Bar Named Sue on State (calendar)", "parser": parse_sue, "urls": ["https://www.abarnamedsue.com/events?format=json"]},
    {"name": "Liquid Joe's (browser)", "parser": parse_liquidjoes, "browser": True, "urls": ["https://www.liquidjoes.net/upcoming-events"]},
    {"name": "The Comedy Bar Park City (Eventbrite)", "parser": parse_comedybar, "urls": ["https://www.eventbrite.com/o/121782882296"]},
    {"name": "Velour Live Music Gallery (calendar)", "parser": parse_velour, "urls": [_VELOUR.format(1)], "may_be_empty": True},
    {"name": "The Tavernacle (calendar)", "parser": parse_tavernacle, "urls": ["https://www.tavernacle.com/schedule"]},
    {"name": "Clubhouse on South Temple (calendar)", "parser": parse_clubhouse, "may_be_empty": True, "urls": ["https://www.clubhouseslc.com/upcoming-events?format=json"]},
    {"name": "Hopkins Brewing Company (calendar)", "parser": parse_hopkins, "urls": ["https://www.hopkinsbrewingcompany.com/music-events/"]},
]


# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# saltlakecity/captures/, and `python3 new_city.py readers saltlakecity` says which reader fits.
CAPTURE = [
]


_AGE = _re.compile(r"(?i)\s*[-\u2013]?\s*[(\[]?\s*(?:ages?:?\s*)?(16|18|21)\s*(?:\+|and over|& over|and up)(?:\s*(?:event|only|recommended))?\s*[)\]]?\s*$")
_TIMED = {"Wiseguys Comedy Club", "Wiseguys Ogden"}


def tidy(rows):
    """Ages off the end of a title, The Complex's four rooms as one place, and one show listed by two sources joined (Austin's rule)."""
    keep, known = [], set()
    for r in rows:
        r["venue"] = clean_tm_venue(r.get("venue"))
        t = r.get("title") or ""
        t = _re.sub(r"(?i)\s*(?:tour\s*)?\*+\s*moved to [^*]*\*+", "", t).replace(": SLC NYE 1/2", "").replace("The HU & Apocalyptica", "The Hu (w/ Apocalyptica)")
        t = _re.sub(r"(?i)^(?:rise up select|heroes off duty|bungalow collect) presents:?\s+", "", t)
        if t.strip().lower() == "utah symphony":      # Ticketmaster's nameless copy of a night the Symphony's own calendar names
            continue
        if _SKIP.search(t) or _re.search(r"(?i)nutcracker|\bballet\b", t):
            continue
        m = _AGE.search(t)
        if m and m.start() > 0:
            t, r["age"] = t[:m.start()], r.get("age") or m.group(1) + "+"
        t = _re.sub(r"(?i)\(w/ (?:with|w/?)?\s*(?:support|special guests?|musical guest)?:?\s+", "(w/ ", t)
        if _re.search(r"(?i)kenny vs\.? spenny", t):
            r["contentType"] = "comedy"
        r["title"] = _re.sub(r"\s+", " ", _re.sub(r"(?i)\s+in salt lake city$", "", t)).strip()
        if r.get("time"):
            known.add((r["venue"], r.get("date"), r["title"].lower()))
        keep.append(r)
    keep = [r for r in keep if r.get("time") or (r["venue"], r.get("date"), r["title"].lower()) not in known]   # the month list's copy of a show we have the time for
    return _a().tidy(keep)
