"""Boise: the city file for build_city.py (private build, started 2027-01-02 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "boise"
LABEL = "Boise"
TZ = "America/Boise"
BASE = "/boise"
REGION = "ID"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('836', '837')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "Knitting Factory Concert House Boise": "Knitting Factory", "9th St Parallel at Knitting Factory Concert House Boise": "9th St. Parallel", "Boise State University Special Events Center": "Special Events Center",
    "The Comedy Lounge - Boise": "The Comedy Lounge", "Outlaw Field at the Idaho Botanical Garden": "Outlaw Field", "Swayne Auditorium at Northwest Nazarene University": "The Brandt Center",
}
PICK_ROOMS = {"ExtraMile Arena", "Albertsons Stadium", "Idaho Central Arena", "Ford Idaho Center Arena", "Ford Idaho Center Amphitheater", "Morrison Center", "Outlaw Field", "Knitting Factory", "Revolution Concert House",
              "Treefort Music Hall", "The Egyptian Theatre", "Shrine Social Club", "Neurolux", "9th St. Parallel", "Visual Arts Collective", "The Comedy Lounge"}          # the big rooms, for Nick's Picks
# The daily TONIGHT post, biggest first.
TONIGHT_ROOMS = [
    ["Albertsons Stadium", "ExtraMile Arena", "Ford Idaho Center Amphitheater", "Ford Idaho Center Arena", "Idaho Central Arena", "Morrison Center", "Outlaw Field"],
    ["Revolution Concert House", "Knitting Factory", "Treefort Music Hall", "The Egyptian Theatre", "Special Events Center"],
    ["Shrine Social Club", "Neurolux", "9th St. Parallel", "Visual Arts Collective", "Sapphire Room", "The Comedy Lounge"],
    ["Liquid Laughs Underground", "Hap Hap Lounge", "Boise Brewing", "Telaya Wine Co."],
]
TONIGHT_COLORS = ((207, 63, 8), (7, 25, 90))   # an orange ticket, royal blue
TONIGHT_ACCENT = (255, 226, 184)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "43.6166,-116.2009"
RADIUS = 25
MIN_SHOWS = 170             # the feed alarm's floor: about half a normal night (327 to 350 shows, Jan 2 2027)

# name -> (neighborhood, address, home page)
VENUES = {
    "9th St. Parallel": ("Downtown", "416 S 9th St, Boise, ID 83702", "https://bo.knittingfactory.com/"),
    "Albertsons Stadium": ("Boise State", "1400 Bronco Ln, Boise, ID 83706", "https://broncosports.com/"),
    "Boise Brewing": ("Downtown", "521 W Broad St, Boise, ID 83702", "https://boisebrewing.com/"),
    "The Brandt Center": ("Nampa", "707 Fern St, Nampa, ID 83686", "https://nnu.edu/brandt-center/"),
    "CSz Boise": ("Morris Hill", "5420 W Franklin Rd, Boise, ID 83705", "https://www.boisecomedy.com/"),
    "The Comedy Lounge": ("Vista", "2417 Bank Dr, Boise, ID 83705", "https://comedyloungeboise.com/shows/"),
    "The Egyptian Theatre": ("Downtown", "700 W Main St, Boise, ID 83702", "https://egyptiantheatre.net/"),
    "ExtraMile Arena": ("Boise State", "1401 Bronco Ln, Boise, ID 83706", "https://www.extramilearena.com/"),
    "Ford Idaho Center Amphitheater": ("Nampa", "16200 Idaho Center Blvd, Nampa, ID 83687", "https://www.fordidahocenter.com/"),
    "Ford Idaho Center Arena": ("Nampa", "16200 Idaho Center Blvd, Nampa, ID 83687", "https://www.fordidahocenter.com/"),
    "Hap Hap Lounge": ("Downtown", "722 W Broad St, Boise, ID 83702", "https://treefortmusichall.com/hap-hap/"),
    "Hemingway Center": ("Boise State", "1819 University Dr, Boise, ID 83706", "https://www.boisestate.edu/"),
    "Idaho Central Arena": ("Downtown", "233 S Capitol Blvd, Boise, ID 83702", "https://www.idahocentralarena.com/"),
    "Knitting Factory": ("Downtown", "416 S 9th St, Boise, ID 83702", "https://bo.knittingfactory.com/"),
    "Liquid Laughs Underground": ("Downtown", "405 S 8th St, Boise, ID 83702", "https://www.liquidboise.com/"),
    "Morrison Center": ("Boise State", "2201 W Cesar Chavez Ln, Boise, ID 83706", "https://www.morrisoncenter.com/"),
    "Nampa Civic Center": ("Nampa", "311 3rd St S, Nampa, ID 83651", "https://nampaciviccenter.com/"),
    "Neurolux": ("Downtown", "111 N 11th St, Boise, ID 83702", "https://www.neurolux.com/"),
    "Outlaw Field": ("East End", "2355 N Old Penitentiary Rd, Boise, ID 83712", "https://www.idahobotanicalgarden.org/"),
    "Revolution Concert House": ("Garden City", "4983 N Glenwood St, Garden City, ID 83714", "https://www.cttouringid.com/"),
    "Sapphire Room": ("Garden City", "2900 W Chinden Blvd, Garden City, ID 83714", "https://www.sapphireboise.com/"),
    "Shrine Social Club": ("Downtown", "1118 W Idaho St, Boise, ID 83702", "https://shrinesocialclub.com/"),
    "Special Events Center": ("Boise State", "1800 University Dr, Boise, ID 83706", "https://www.boisestate.edu/"),
    "Telaya Wine Co.": ("Garden City", "240 E 32nd St, Garden City, ID 83714", "https://telayawine.com/"),
    "Treefort Music Hall": ("Downtown", "722 W Broad St, Boise, ID 83702", "https://treefortmusichall.com/"),
    "Visual Arts Collective": ("Garden City", "3638 N Osage St, Garden City, ID 83714", "https://www.visualartscollective.com/"),
}
TM_ALIASES = {             # Ticketmaster's and the promoters' spelling -> the name above
    "Neurolux Lounge": "Neurolux", "9th St. Parallel at Knitting Factory": "9th St. Parallel", "Morrison Center for the Performing Arts": "Morrison Center",
    "The Brandt Center at Northwest Nazarene University": "The Brandt Center", "Outlaw Field at the Idaho Botanical Garden": "Outlaw Field", "Egyptian Theatre": "The Egyptian Theatre",
    "Shrine Social Club Ballroom": "Shrine Social Club", "Shrine Social Club Basement": "Shrine Social Club", "Shrine Social Club [Ballroom]": "Shrine Social Club", "Shrine Social Club [Basement]": "Shrine Social Club",
    "Extra Mile Arena": "ExtraMile Arena", "The Revolution": "Revolution Concert House", "Revolution Concert House and Event Center": "Revolution Concert House", "The Morrison Center": "Morrison Center",
}
ZIP_HOODS = {"83702": "Downtown", "83703": "Northwest Boise", "83704": "West Boise", "83705": "Vista", "83706": "Southeast Boise", "83712": "East End", "83714": "Garden City", "83725": "Boise State"}   # ZIP -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = None        # a regex of rooms to leave out (casinos out of town, say)
AEG_IDS = {}


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\s*[-,]\s*(Boise|ID|Boise,\s*ID)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


# ---- shared helpers (Austin's: dates, clocks, rows) ----
def _a():
    import city_austin
    return city_austin


_SKIP = _re.compile(r"(?i)karaok[ei](?! ?:? sing onstage)|\btrivia\b|\bbingo\b|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b(?<!math class)|watch party|open decks|make & mingle|paint n|"
                    r"punk flea|elm awards|\bdrag\b|burlesque|gift card|laugh pass|tabletop|flea market|craft fair|music fest 2027$|happy hour|\bmembership\b|\brental\b|snowfort|femme von follies|love letter from the afterlife")


def _out(items, today, comedy=False):
    import city_bayarea
    return city_bayarea._out([i for i in items if i[3] and not _SKIP.search(i[3])], today, comedy)


_SMALL = {"a", "an", "and", "at", "by", "for", "in", "of", "on", "or", "the", "to", "with", "w/"}


def _name(t):
    """'CROSS COUNTRY J. KILLEN' -> 'Cross Country J. Killen'; a name that isn't shouting is left alone."""
    t = _re.sub(r"\s+", " ", t or "").strip(" -\u2013:")
    if t != t.upper() or " " not in t or not _re.search(r"[A-Z]{4}", t):
        return t
    words = [w if _re.fullmatch(r"(?:DJ|MC|AJ|TRL|USA|II|III|UK|TV|CHVRCHES|KREAM|NGHTMRE|INFEKT|DIIV|YDG|HOL!|GZA)", w) else w.lower() if i and w.lower() in _SMALL else _re.sub(r"[A-Z]+(?:[\u2019'][A-Z]+)?", lambda m: m.group(0).capitalize(), w) for i, w in enumerate(t.split())]
    return " ".join(words)


def _lines(el):
    """An element's text, one entry per line: bills are written one act to a line, or with commas."""
    out = []
    for x in _re.split(r"\s*\n\s*", el.get_text("\n") if el else ""):
        out += [y.strip() for y in x.split(" , ")]
    return [x for x in out if x.strip(" ,&+")]


def _bill(acts):
    acts = [_name(x) for x in acts if x and x.strip()]
    return acts[0] + (f" (w/ {', '.join(acts[1:])})" if len(acts) > 1 else "") if acts else ""


def _iso(s):
    """'2027-01-02T18:30:00-07:00' -> (date, '6:30 PM')."""
    import datetime as _dt
    m = _re.match(r"(\d{4}-\d\d-\d\d)(?:[T ](\d\d):(\d\d))?", s or "")
    if not m:
        return None, ""
    h = int(m.group(2) or 0)
    return _dt.date.fromisoformat(m.group(1)), f"{h % 12 or 12}:{m.group(3)} {'PM' if h >= 12 else 'AM'}" if m.group(2) else ""


def _mdy(t):
    import datetime as _dt
    m = _re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", t or "")
    return _dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None


_DUCK_PICS = {}            # (date, first act) -> (picture, page), from Duck Club's own list; the Shrine's page has no pictures
_key = lambda n: _re.sub(r"^the|[^a-z0-9]", "", (n or "").lower())


def parse_duckclub(text, today):
    """Duck Club Presents books Treefort Music Hall, the Shrine, and nights at the Egyptian and elsewhere: one list, with pictures."""
    import datetime as _dt
    a, items = _a(), []
    for c in a._soup(text).select(".sidebar__show-card"):
        link, im, when = c.select_one("a[href*='/show/']"), c.select_one("img[src]"), c.select_one("time[datetime]")
        acts, tix = _lines(c.select_one(".sidebar__show-card__headliner")), c.select_one("a.sidebar__show-card__tickets-button[href]")
        if not (link and when and acts):
            continue
        head, d, bits = acts[0], _dt.date.fromisoformat(when["datetime"][:10]), [a._txt(x) for x in c.select(".sidebar__show-card__detail")]
        room = clean_tm_venue(next((b for b in bits if clean_tm_venue(b) in VENUES), ""))
        sup = [x for x in (a._txt(e) for e in c.select("[class*=supporting], h4, .sidebar__show-card__support")) if x]
        _DUCK_PICS[(d, _key(head))] = (im["src"] if im else "", link["href"])
        if room in VENUES:
            items.append((room, d, a._clock(bits[-1] if bits else ""), _bill(acts + list(dict.fromkeys(sup))), link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_tmh(text, today):
    a, items, site = _a(), [], "https://treefortmusichall.com"
    for c in a._soup(text).select(".mh-show-wrapper"):
        link, im, tix = c.select_one(".mh-show-artist a[href]"), c.select_one("img[src]"), c.select_one(".mh-sp-tickets a[href]")
        acts = [y for x in c.select(".mh-h1, .mh-h2, .mh-h3, .mh-s1") for y in _lines(x)]
        if link:
            items.append(("Treefort Music Hall", _mdy(a._txt(c.select_one("#dat"))), a._clock(a._txt(c.select_one("#doo"))), _bill(acts), site + link["href"] if link["href"].startswith("/") else link["href"],
                          im["src"] if im else "", a._sv()._norm_age(a._txt(c.select_one("#age"))), "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_shrine(text, today):
    """The Shrine Social Club, ballroom and basement: every night is listed, closed ones and karaoke too."""
    a, items, page = _a(), [], "https://shrinesocialclub.com/shows/"
    for c in a._soup(text).select(".shr-show-item"):
        acts = [y for x in c.select(".shr-show-artists > div") for y in _lines(x)]
        d, tix = _mdy(a._txt(c.select_one(".shr-show-date"))), c.select_one(".shr-show-ticket a[href]")
        if not acts or not d:
            continue
        pic, own = _DUCK_PICS.get((d, _key(acts[0])), ("", ""))
        tix = tix["href"] if tix and "free-show" not in tix["href"] else ""
        items.append(("Shrine Social Club", d, a._clock(_re.sub(r"\s+(?=[ap]m)", "", a._txt(c.select_one(".shr-show-time")))), _bill(acts), own or tix or page, pic, "", "", tix))
    return _out(items, today)


def parse_haphap(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".hap-hap-event"):
        m, t = _re.search(r"(\d{1,2})/(\d{1,2})", a._txt(c.select_one(".hhe-date"))), a._txt(c.select_one(".hhe-headliner"))
        if m:
            mon = "jan feb mar apr may jun jul aug sep oct nov dec".split()[int(m.group(1)) - 1]
            t = _re.sub(r"(?i)^(?:casual dialect|intoxicait) presents:\s*", "", t)
            items.append(("Hap Hap Lounge", a._day(f"{mon} {m.group(2)}", today), a._clock(a._txt(c.select_one(".hhe-time"))), _name(t), "https://treefortmusichall.com/hap-hap/", "", "21+", "", ""))
    return _out(items, today)


def parse_neurolux(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".fp_show"):
        link, head, lis = c.select_one("a[href]"), a._txt(c.select_one("h2")), [a._txt(x) for x in c.select("li")]
        im, tix = c.select_one("img[src]"), c.select_one("a.btn[href]")
        m = _re.match(r"(.*?)\s+with\s+(.*)$", head)
        sup = [x for x in _re.split(r",\s*|\s+and\s+", m.group(2)) if not _re.fullmatch(r"(?i)(?:special )?guests?", x)] if m else []
        say = " ".join(lis)
        price, door = _re.search(r"\$\d+", say), _re.search(r"(?i)doors\s*([\d:]+\s*[ap]m)", say)
        items.append(("Neurolux", a._day(say, today), a._clock(door.group(1)) if door else "", _bill([m.group(1) if m else head] + sup), link["href"] if link else "https://www.neurolux.com/live-music/",
                      im["src"] if im else "", "21+", price.group(0) if price else "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_dice(room):
    """A room's page on DICE, which carries its events for search engines."""
    def read(text, today):
        import json as _json
        a, items = _a(), []
        for s in a._soup(text).select("script[type='application/ld+json']"):
            try:
                place = _json.loads(s.string or "")
            except Exception:
                continue
            for e in (place.get("event") or [] if isinstance(place, dict) else []):
                if "Cancel" in (e.get("eventStatus") or ""):
                    continue
                d, t = _iso(e.get("startDate"))
                off, im = e.get("offers") or {}, e.get("image") or ""
                low = (off[0] if isinstance(off, list) and off else off or {}).get("lowPrice") if off else None
                items.append((room, d, t, _name(a._sv()._unhtml(e.get("name") or "")), e.get("url") or "", im[0] if isinstance(im, list) and im else im or "", "21+", f"${float(low):.2f}" if low else "", e.get("url") or ""))
        return _out(items, today)
    return read


def squarespace(room, site, only=None, strip=None, skip=None, comedy=False):
    """A Squarespace events page (?format=json) on Boise's clock."""
    def read(text, today):
        import json as _json
        import datetime as _dt
        import zoneinfo
        items = []
        for e in _json.loads(text).get("upcoming") or []:
            t = _a()._sv()._unhtml(e.get("title") or "").strip()
            if not e.get("startDate") or only and not only.search(t) or skip and skip.search(t):
                continue
            d = _dt.datetime.fromtimestamp(e["startDate"] / 1000, zoneinfo.ZoneInfo(TZ))
            items.append((room, d.date(), d.strftime("%I:%M %p").lstrip("0"), _name(strip.sub("", t) if strip else t), site + (e.get("fullUrl") or ""), e.get("assetUrl") or "", "", "", ""))
        return _out(items, today, comedy)
    return read


def parse_liquid(text, today):
    """Liquid Laughs Underground: the page gives the night and the times; the poster has the name, so it comes from the ticket
    link ("jesse-carter-live-at-liquid-laughs-underground-tickets-200...")."""
    a, items, site = _a(), [], "https://www.liquidboise.com"
    for c in a._soup(text).select(".el-item"):
        head, body, im = a._txt(c.select_one(".el-title")), a._txt(c.select_one(".el-content")), c.select_one("img[src]")
        d = a._day(_re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", head), today)
        shows = _re.findall(r"(?i)show(?: starts)?(?: at)?\s+(\d{1,2}(?::\d\d)?\s*[ap]m)", body)
        if not d or not shows:
            continue
        href = c.get("href") or ""
        slug = _re.search(r"(?:/(?:e|events|shop)|humanitix\.com)/([a-z0-9-]+)", href)
        slug = _re.sub(r"-tickets-\d+$|-live-at-liquid-laughs-underground|-comes-to-boise|-monthly-comedy-show.*$|(?:-\d+)+$", "", slug.group(1)) if slug else ""
        slug = _re.sub(r"-tickets-\d+$|-live-at-liquid-laughs-underground|-comes-to-boise", "", slug)
        name = {"not-to-b-tch": "Not to B!tch", "comedy-night-jan": "Comedy Night", "": ""}.get(slug, " ".join(w if i and w in _SMALL else w.capitalize() for i, w in enumerate(slug.split("-"))))
        if "laugh-your-tits-off" in slug:
            name = "Laugh Your Tits Off Comedy Open Mic"
        if _re.search(r"femmevonfollies|reddempress", href):          # burlesque, not stand-up
            continue
        if not name:
            name = "Comedy Open Mic" if _re.search(r"(?i)open mic|sign ups", body) else "Free Stand-Up Comedy Show"
        items.append(("Liquid Laughs Underground", d, a._clock(shows[0]), name, href if href.startswith("http") else site + "/", site + im["src"] if im else "", "21+", "Free" if _re.search(r"(?i)\bfree\b", body) else "", href))
    return _out(items, today, comedy=True)


_CL_IMG = "https://images.squarespace-cdn.com/content/v1/5e823e192500a005168eb519/"
# The Comedy Lounge moved to a new website on Jan 2 2027, and only the first of these was on it yet. The rest are the headliners its
# old page was selling that day: (name, month, days, times, picture). Drop the list once the new site has them.
_CL = [
    ("Daniel Eachus", 1, (7, 8, 9), ("7:00 PM",), "6f56386f-2978-4c6c-b2ea-8b6c69b4f62b/6+%283%29.png"),
    ("Wyatt Cote", 1, (14, 15, 16), ("7:00 PM",), "dbc05184-272e-48a5-8e2d-c54509dafcce/7+%282%29.png"),
    ("Jeffrey Keller", 1, (22, 23), ("7:00 PM", "9:15 PM"), "78fa10c9-9d16-45b2-a437-8955a7e61799/8+%282%29.png"),
    ("Rudy Pavich", 1, (29, 30), ("7:00 PM",), "a1268179-aeb1-42b1-ba6a-ce19d018a693/9+%282%29.png"),
    ("Robert Baril", 2, (4, 6, 7), ("7:00 PM",), "144bcb32-6fd1-4f55-b44a-466e5bd4961e/10+%282%29.png"),
    ("Jim Perry", 2, (11, 12, 13), ("7:00 PM",), "8b4d83bb-d125-4b75-bb30-7d4e16b47bb9/11+%282%29.png"),
    ("Michael Longfellow", 2, (19, 20, 21), ("7:00 PM",), "9f6959e8-18cf-4467-9f6c-6e4d5b57e9dc/Michael+Longfellow+Square.png"),
]


def parse_comedylounge(text, today):
    """The Comedy Lounge's list: each show with its nights. Its new site still holds the builder's sample shows; those are skipped."""
    import datetime as _dt
    a, items, page = _a(), [], "https://comedyloungeboise.com/shows/"
    pics = {n: _CL_IMG + p for n, _, _, _, p in _CL}
    for c in a._soup(text).select("li.show-single"):
        link, im, price = c.select_one("h2 a[href]"), c.select_one("img[src]"), _re.search(r"\$[\d.]+", a._txt(c.select_one(".show-price")))
        t = a._txt(link)
        if not link or _re.search(r"(?i)sample|^(?:postponed|cancel)", t + " " + link["href"]):
            continue
        for w in c.select(".show-dates span > time[datetime]"):
            if _re.search(r"(?i)postponed|cancel", " ".join(w.parent.get("class") or [])):
                continue
            d, when = _iso(w["datetime"])
            pic = im["src"] if im and "show-missing" not in im["src"] else pics.get(t, "")
            items.append(("The Comedy Lounge", d, when, t, link["href"], pic, "", price.group(0) if price else "", link["href"]))
    have = {(i[3].lower(), i[1]) for i in items}
    for n, mon, days, times, pic in _CL:
        for d in (_dt.date(2027, mon, x) for x in days):
            if (n.lower(), d) not in have:
                items += [("The Comedy Lounge", d, t, n, page, _CL_IMG + pic, "", "", page) for t in times]
    return _out(items, today, comedy=True)


def parse_csz(text, today):
    """CSz Boise (ComedySportz and friends), from its ticket seller's list."""
    return [r for r in _a()._sv()._crowdwork_rows(text, today, "CSz Boise") if not _re.search(r"(?i)\bclass|workshop|tryout|camp\b|audition|private|donat", r["title"])]


_PHIL = {"the morrison center for the performing arts": "Morrison Center", "boise state special events center (spec)": "Special Events Center", "the egyptian theatre": "The Egyptian Theatre", "the hemingway center": "Hemingway Center"}


def parse_phil(text, today):
    """The Boise Phil's concerts; its library visits, youth groups and dinners are left out."""
    a, items = _a(), []
    for c in a._soup(text).select(".bp-calendar-card"):
        kind, room, link = a._txt(c.select_one(".bp-calendar-series")), _PHIL.get(a._txt(c.select_one(".bp-calendar-venue")).lower()), c.select_one("h3 a[href]")
        if not room or not link or not _re.search(r"Symphonic|Pops|Chamber", kind):
            continue
        t = c.select_one("time[datetime]")
        d, when = _iso(t["datetime"] if t else "")
        im, tix = c.select_one("img[src]"), c.select_one("a[href*='tickets.boisephil']")
        items.append((room, d, when, "Boise Phil: " + a._txt(link), link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_cttouring(text, today):
    """CT Touring runs the Revolution and books other rooms, Spokane's too; only ours are kept."""
    a, items = _a(), []
    for c in a._soup(text).select(".list-view-item"):
        link, im, tix = c.select_one(".tw-name a[href]"), c.select_one("img[src]"), c.select_one("a.tw-buy-tix-btn[href]")
        room = clean_tm_venue(a._txt(c.select_one(".tw-venue-name")))
        if link and room in VENUES:
            items.append((room, a._day(a._txt(c.select_one(".tw-event-date")), today), a._clock(a._txt(c.select_one(".tw-event-time-complete"))), a._txt(link), link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


_EG = _re.compile(r"(?i)empty nets|\bfilm\b|\bmovie\b|screening|rocky horror|ballet|opera idaho")


def parse_egyptian(text, today):
    """The Egyptian's own list (drawn by script): the next nine, with door and set times. Films are left out."""
    a, items = _a(), []
    for c in a._soup(text).select(".wrap-outer"):
        t, when, im, tix = a._txt(c.select_one(".hsc-title")), a._txt(c.select_one(".sc-start")), c.select_one("img[src]"), c.select_one(".buy-btn a[href]")
        if t and not _EG.search(t):
            items.append(("The Egyptian Theatre", a._day(a._txt(c.select_one(".sc-date")), today), a._clock(_re.sub(r"\b0(?=\d:)", "", when)), t, tix["href"] if tix else "https://egyptiantheatre.net/events/", im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_telaya(text, today):
    """Telaya Wine's live music; its classes and dinners are left out."""
    import json as _json
    items = []
    for e in _json.loads(text).get("events") or []:
        if "Live Music" in [c.get("name") for c in e.get("categories") or []]:
            d, t = _iso((e.get("start_date") or "").replace(" ", "T"))
            title = _a()._sv()._unhtml(e.get("title") or "")
            im = e.get("image") or {}
            items.append(("Telaya Wine Co.", d, t, title, e.get("url") or "", im.get("url") or "" if isinstance(im, dict) else "", "", "", ""))
    return _out(items, today)


SOURCES = [
    {"name": "Duck Club Presents (calendar)", "parser": parse_duckclub, "urls": ["https://theduckclub.com/shows/"]},   # before the Shrine, which borrows its pictures
    {"name": "Treefort Music Hall (calendar)", "parser": parse_tmh, "urls": ["https://treefortmusichall.com/shows/"]},
    {"name": "Hap Hap Lounge (calendar)", "parser": parse_haphap, "urls": ["https://treefortmusichall.com/hap-hap/"]},
    {"name": "Shrine Social Club (calendar)", "parser": parse_shrine, "urls": ["https://shrinesocialclub.com/shows/"]},
    {"name": "Neurolux (calendar)", "parser": parse_neurolux, "urls": ["https://www.neurolux.com/live-music/"]},
    {"name": "Visual Arts Collective (DICE)", "parser": parse_dice("Visual Arts Collective"), "urls": ["https://dice.fm/venue/visual-arts-collective-3rdp?lng=en-US"]},
    {"name": "CT Touring (calendar)", "parser": parse_cttouring, "urls": ["https://www.cttouringid.com/"]},
    {"name": "The Egyptian Theatre (browser)", "parser": parse_egyptian, "browser": True, "urls": ["https://egyptiantheatre.net/events/"]},
    {"name": "Boise Phil (calendar)", "parser": parse_phil, "urls": ["https://boisephil.org/calendar/"]},
    {"name": "Sapphire Room (calendar)", "parser": squarespace("Sapphire Room", "https://www.sapphireboise.com", skip=_re.compile(r"(?i)halloween")), "urls": ["https://www.sapphireboise.com/events?format=json"]},
    {"name": "Boise Brewing (calendar)", "parser": squarespace("Boise Brewing", "https://boisebrewing.com", _re.compile(r"(?i)^live music:"), _re.compile(r"(?i)^live music:\s*")), "may_be_empty": True, "urls": ["https://boisebrewing.com/events?format=json"]},
    {"name": "Liquid Laughs Underground (calendar)", "parser": parse_liquid, "urls": ["https://www.liquidboise.com/"]},
    {"name": "The Comedy Lounge (calendar)", "parser": parse_comedylounge, "urls": ["https://comedyloungeboise.com/shows/"]},
    {"name": "CSz Boise (Crowdwork)", "parser": parse_csz, "urls": ["https://crowdwork.com/api/v2/cszboise/shows"]},
    {"name": "Telaya Wine Co. (calendar)", "parser": parse_telaya, "may_be_empty": True, "urls": ["https://telayawine.com/wp-json/tribe/events/v1/events?per_page=50"]},
]


# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# boise/captures/, and `python3 new_city.py readers boise` says which reader fits.
CAPTURE = [
    ('cl-robots', 'https://comedyloungeboise.com/robots.txt'),
]


def _first(t):
    """The first act on a bill, for telling that two sources mean the same show."""
    return _key(_re.split(r"\s*(?:\(w/|&|,|:|\+| - | and | w/ | with )", t or "")[0])


def tidy(rows):
    """Titles cleaned, and one show listed by two sources joined (Austin's rule)."""
    keep = []
    for r in rows:
        r["venue"] = clean_tm_venue(r.get("venue"))
        t = r.get("title") or ""
        if _SKIP.search(t):
            continue
        t = _re.sub(r"(?i)\s+live in boise$|\s+in boise$|\s*\|\s*official ticket.*$", "", t)
        if _re.search(r"(?i)\s*-\s*garden suite$", t):      # Ticketmaster sells only the suites for these; the garden sells the show
            t = _re.sub(r"(?i)\s*-\s*garden suite$", "", t)
            r["ticketUrl"], r["venueUrl"], r["price"] = "", "https://www.idahobotanicalgarden.org/series/outlaw-field-concert-series/", None
            r["time"] = "7:00 PM"
        if "/10336969/" in (r.get("imageUrl") or ""):      # Jamie Lissow's poster says February 16; the show is January 16 (ticket page, Jan 2 2027)
            r["imageUrl"] = ""
        t = _re.sub(r"(\b[\w' ]{3,}), \1(?=[,)])", r"\1", t)      # an act named twice in a row on the bill
        r["title"] = _re.sub(r"\s+", " ", _name(t)).strip()
        keep.append(r)
    # The Egyptian's list has set times; the promoter's copy of the same night has the doors.
    eg = {(r["date"], _first(r["title"])): r for r in keep if r["venue"] == "The Egyptian Theatre" and "leapevents" in (r.get("ticketUrl") or "")}
    drop = []
    for r in keep:
        o = eg.get((r["date"], _first(r["title"])))
        if r["venue"] == "The Egyptian Theatre" and o is not None and o is not r and "leapevents" not in (r.get("ticketUrl") or ""):
            r["time"] = o["time"]
            drop.append(id(o))
    return _a().tidy([r for r in keep if id(r) not in drop])
