"""Bay Area: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

# One site for San Francisco, Oakland, Berkeley, Marin and the Peninsula. San Jose is its own big city (Nick, Dec 31 2026: Further Out
# is "never another big city"), so its rooms stay out unless Nick says otherwise.
KEY = "bayarea"
LABEL = "Bay Area"
TZ = "America/Los_Angeles"
BASE = "/bayarea"
REGION = "CA"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('940', '941', '943', '944', '945', '946', '947', '948', '949')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = {"The Fillmore", "The Warfield", "The Masonic", "The Regency Ballroom", "Great American Music Hall", "The Independent", "August Hall",
              "Bill Graham Civic Auditorium", "Chase Center", "The Castro Theatre", "Fox Theater Oakland", "Paramount Theatre Oakland", "Greek Theatre Berkeley",
              "The UC Theatre", "SFJAZZ Center", "The Chapel", "Oakland Arena"}          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = [
    ["Chase Center", "Oakland Arena", "Bill Graham Civic Auditorium", "Greek Theatre Berkeley", "Fox Theater Oakland", "Paramount Theatre Oakland", "The Masonic"],
    ["The Fillmore", "The Warfield", "The Regency Ballroom", "The Castro Theatre", "The UC Theatre", "August Hall"],
    ["Great American Music Hall", "The Independent", "The Chapel", "SFJAZZ Center", "Bimbo's 365 Club", "Yoshi's", "Cornerstone", "The Guild Theatre"],
    ["Rickshaw Stop", "Cafe du Nord", "Brick & Mortar Music Hall", "Freight & Salvage", "Sweetwater Music Hall", "Ivy Room", "Thee Stork Club", "Kilowatt", "Make-Out Room"],
]
TONIGHT_COLORS = ((196, 71, 42), (10, 44, 79))   # a Golden Gate orange ticket on deep blue
TONIGHT_ACCENT = (255, 211, 107)
#          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = [("Napa", "38.2975,-122.2869", 8), ("Petaluma", "38.2324,-122.6367", 8), ("Livermore", "37.6819,-121.7680", 8)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"Uptown Theatre Napa", "Napa Music Hall", "Bankhead Theater", "Mystic Theatre", "Napa Valley Expo"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "37.7749,-122.4194"
RADIUS = 35                 # Menlo Park, Mountain View and Concord; stops short of San Jose
MIN_SHOWS = 100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "The Fillmore": ("Fillmore", "1805 Geary Blvd, San Francisco, CA 94115", "https://www.thefillmore.com/"),
    "The Warfield": ("Mid-Market", "982 Market St, San Francisco, CA 94102", "https://www.thewarfieldtheatre.com/"),
    "The Masonic": ("Nob Hill", "1111 California St, San Francisco, CA 94108", "https://www.sfmasonic.com/"),
    "The Regency Ballroom": ("Polk Gulch", "1300 Van Ness Ave, San Francisco, CA 94109", "https://www.theregencyballroom.com/"),
    "Great American Music Hall": ("Tenderloin", "859 O'Farrell St, San Francisco, CA 94109", "https://gamh.com/"),
    "The Independent": ("NoPa", "628 Divisadero St, San Francisco, CA 94117", "https://www.theindependentsf.com/"),
    "August Hall": ("Union Square", "420 Mason St, San Francisco, CA 94102", "https://www.augusthallsf.com/"),
    "Bimbo's 365 Club": ("North Beach", "1025 Columbus Ave, San Francisco, CA 94133", "https://bimbos365club.com/"),
    "Bill Graham Civic Auditorium": ("Civic Center", "99 Grove St, San Francisco, CA 94102", "https://billgrahamcivic.com/"),
    "Chase Center": ("Mission Bay", "1 Warriors Way, San Francisco, CA 94158", "https://chasecenter.com/"),
    "The Castro Theatre": ("Castro", "429 Castro St, San Francisco, CA 94114", "https://thecastro.com/"),
    "Palace of Fine Arts": ("Marina", "3301 Lyon St, San Francisco, CA 94123", "https://palaceoffinearts.com/"),
    "SFJAZZ Center": ("Hayes Valley", "201 Franklin St, San Francisco, CA 94102", "https://www.sfjazz.org/"),
    "Rickshaw Stop": ("Hayes Valley", "155 Fell St, San Francisco, CA 94102", "https://rickshawstop.com/"),
    "Cafe du Nord": ("Castro", "2174 Market St, San Francisco, CA 94114", "https://cafedunord.com/"),
    "Swedish American Hall": ("Castro", "2174 Market St, San Francisco, CA 94114", "https://cafedunord.com/"),
    "The Chapel": ("Mission", "777 Valencia St, San Francisco, CA 94110", "https://thechapelsf.com/"),
    "Brick & Mortar Music Hall": ("Mission", "1710 Mission St, San Francisco, CA 94103", "https://www.brickandmortarmusic.com/"),
    "Make-Out Room": ("Mission", "3225 22nd St, San Francisco, CA 94110", "https://www.makeoutroom.com/"),
    "The Knockout": ("Bernal Heights", "3223 Mission St, San Francisco, CA 94110", "https://theknockoutsf.com/"),
    "El Rio": ("Bernal Heights", "3158 Mission St, San Francisco, CA 94110", "https://www.elriosf.com/"),
    "Kilowatt": ("Mission", "3160 16th St, San Francisco, CA 94103", "https://kilowattbar.com/"),
    "DNA Lounge": ("SoMa", "375 11th St, San Francisco, CA 94103", "https://www.dnalounge.com/"),
    "Hotel Utah Saloon": ("SoMa", "500 4th St, San Francisco, CA 94107", "https://www.hotelutah.com/"),
    "Neck of the Woods": ("Inner Richmond", "406 Clement St, San Francisco, CA 94118", "https://www.neckofthewoodssf.com/"),
    "Boom Boom Room": ("Fillmore", "1601 Fillmore St, San Francisco, CA 94115", "https://boomboomroom.com/"),
    "Thee Parkside": ("Potrero Hill", "1600 17th St, San Francisco, CA 94107", "https://www.theeparkside.com/"),
    "Bottom of the Hill": ("Potrero Hill", "1233 17th St, San Francisco, CA 94107", "https://www.bottomofthehill.com/"),
    "The Lost Church": ("North Beach", "988 Columbus Ave, San Francisco, CA 94133", "https://thelostchurch.org/san-francisco/"),
    "Keys Jazz Bistro": ("North Beach", "498 Broadway, San Francisco, CA 94133", "https://keysjazzbistro.com/"),
    "Biscuits & Blues": ("Union Square", "401 Mason St, San Francisco, CA 94102", "https://www.biscuitsandblues.com/"),
    "Dawn Club": ("SoMa", "10 Annie St, San Francisco, CA 94105", "https://www.dawnclub.com/"),
    "Feinstein's at the Nikko": ("Union Square", "222 Mason St, San Francisco, CA 94102", "https://www.feinsteinssf.com/"),
    "Benders Bar": ("Mission", "806 S Van Ness Ave, San Francisco, CA 94110", "https://www.bendersbar.com/"),
    "The Midway": ("Dogpatch", "900 Marin St, San Francisco, CA 94124", "https://themidwaysf.com/"),
    "The Function": ("Mid-Market", "1414 Market St, San Francisco, CA 94102", "https://the-function.seatengine-sites.com/"),
    "Cheaper Than Therapy": ("Union Square", "533 Sutter St, San Francisco, CA 94102", "https://cttcomedy.com/"),
    "Cobb's Comedy Club": ("North Beach", "915 Columbus Ave, San Francisco, CA 94133", "https://www.cobbscomedy.com/"),
    "Punch Line San Francisco": ("Financial District", "444 Battery St, San Francisco, CA 94111", "https://www.punchlinecomedyclub.com/"),
    "Fox Theater Oakland": ("Uptown Oakland", "1807 Telegraph Ave, Oakland, CA 94612", "https://thefoxoakland.com/"),
    "Paramount Theatre Oakland": ("Uptown Oakland", "2025 Broadway, Oakland, CA 94612", "https://www.paramountoakland.org/"),
    "Yoshi's": ("Jack London Square", "510 Embarcadero West, Oakland, CA 94607", "https://yoshis.com/"),
    "The Sound Room": ("Uptown Oakland", "3022 Broadway, Oakland, CA 94611", "https://www.soundroom.org/"),
    "Oakland Arena": ("East Oakland", "7000 Coliseum Way, Oakland, CA 94621", "https://www.theoaklandarena.com/"),
    "Thee Stork Club": ("Uptown Oakland", "2330 Telegraph Ave, Oakland, CA 94612", "https://theestorkclub.com/"),
    "The New Parish": ("Uptown Oakland", "1743 San Pablo Ave, Oakland, CA 94612", "https://www.thenewparish.com/"),
    "Greek Theatre Berkeley": ("Berkeley", "2001 Gayley Rd, Berkeley, CA 94720", "https://thegreekberkeley.com/"),
    "The UC Theatre": ("Berkeley", "2036 University Ave, Berkeley, CA 94704", "https://theuctheatre.org/"),
    "Cornerstone": ("Berkeley", "2367 Shattuck Ave, Berkeley, CA 94704", "https://cornerstoneberkeley.com/"),
    "Freight & Salvage": ("Berkeley", "2020 Addison St, Berkeley, CA 94704", "https://thefreight.org/"),
    "The Starry Plough": ("Berkeley", "3101 Shattuck Ave, Berkeley, CA 94705", "https://www.thestarryplough.com/"),
    "Ashkenaz": ("Berkeley", "1317 San Pablo Ave, Berkeley, CA 94702", "https://www.ashkenaz.com/"),
    "924 Gilman": ("Berkeley", "924 Gilman St, Berkeley, CA 94710", "https://www.924gilman.org/"),
    "The Back Room": ("Berkeley", "1984 Bonita Ave, Berkeley, CA 94704", "https://backroommusic.com/"),
    "Alameda Comedy Club": ("Alameda", "2431 Central Ave, Alameda, CA 94501", "https://www.alamedacomedy.com/"),
    "Lesher Center for the Arts": ("Walnut Creek", "1601 Civic Dr, Walnut Creek, CA 94596", "https://www.lesherartscenter.org/"),
    "Club Fox": ("Redwood City", "2209 Broadway, Redwood City, CA 94063", "https://clubfoxrwc.com/"),
    "Ivy Room": ("Albany", "860 San Pablo Ave, Albany, CA 94706", "https://www.ivyroom.com/"),
    "Sweetwater Music Hall": ("Mill Valley", "19 Corte Madera Ave, Mill Valley, CA 94941", "https://sweetwatermusichall.com/"),
    "The Guild Theatre": ("Menlo Park", "949 El Camino Real, Menlo Park, CA 94025", "https://www.guildtheatre.com/"),
    "Toyota Pavilion at Concord": ("Concord", "2000 Kirker Pass Rd, Concord, CA 94521", "https://www.concordamp.com/"),
}
TM_ALIASES = {              # Ticketmaster's spelling -> the name above
    "Punch Line Comedy Club - San Francisco": "Punch Line San Francisco", "Cobb's Comedy Club - San Francisco": "Cobb's Comedy Club",
    "Brick and Mortar Music Hall": "Brick & Mortar Music Hall", "Cafe Du Nord": "Cafe du Nord", "Caf\u00e9 du Nord": "Cafe du Nord",
    "Fox Theater - Oakland": "Fox Theater Oakland", "Fox Theater": "Fox Theater Oakland", "Warfield": "The Warfield", "Fillmore": "The Fillmore",
    "Greek Theatre-U.C. Berkeley": "Greek Theatre Berkeley", "Greek Theatre": "Greek Theatre Berkeley", "Paramount Theatre": "Paramount Theatre Oakland",
    "The Theater at Bill Graham Civic Auditorium": "Bill Graham Civic Auditorium", "Golden Gate Theater": "Golden Gate Theatre",
    "Orpheum Theatre-San Francisco": "Orpheum Theatre San Francisco", "Orpheum Theatre": "Orpheum Theatre San Francisco",
    "Pier 80 - San Francisco": "Pier 80", "888 Garage": "The Midway", "Yoshi's Oakland": "Yoshi's", "Feinstein's at The Nikko": "Feinstein's at the Nikko",
    "Concord Pavilion": "Toyota Pavilion at Concord", "Historic BAL Theatre": "Historic Bal Theatre",
    "Bankhead Theater - Livermore Valley PAC": "Bankhead Theater", "Mystic Theatre (Petaluma)": "Mystic Theatre", "The Club at Napa Music Hall": "Napa Music Hall",
}
ZIP_HOODS = {"94102": "Civic Center", "94103": "SoMa", "94107": "SoMa", "94108": "Nob Hill", "94109": "Polk Gulch", "94110": "Mission", "94111": "Financial District",
             "94114": "Castro", "94115": "Fillmore", "94117": "Haight", "94118": "Richmond", "94121": "Richmond", "94122": "Sunset", "94123": "Marina",
             "94124": "Bayview", "94133": "North Beach", "94158": "Mission Bay"}   # ZIP -> neighborhood, for San Francisco rooms not in VENUES
EXCLUDE_VENUE = None        # a regex of rooms to leave out (casinos out of town, say)
AEG_IDS = {}


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    n = TM_ALIASES.get(n, n)
    n2 = _re.sub(r"\s*[-,]\s*(Bay Area|CA|Bay Area,\s*CA)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], c or LABEL) if c.lower() in ("san francisco", LABEL.lower(), "") else c


# ---- shared helpers (Austin's: dates, clocks, rows) ----
def _a():
    import city_austin
    return city_austin


_SKIP = _re.compile(r"(?i)\bkaraoke\b|\btrivia\b|\bbingo\b|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b|open to close|gift card")


def _out(items, today, comedy=False):
    a = _a()
    rows = a._rows([i for i in items if i[3] and not _SKIP.search(i[3])], today)
    far = str(today.replace(year=today.year + 1))[:10]          # last night's row read as next year's
    rows = [r for r in rows if r["date"] < str(int(far[:4])) + "-" + far[5:] and not (r["date"][5:] >= "12-30" and today.month == 1)]
    return a._comedy(rows) if comedy else rows


def seetickets(room):
    """A See Tickets list on the room's own page (Great American, The Chapel, Hotel Utah)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".seetickets-list-event-container"):
            link, im = c.select_one(".event-title a[href], .title a[href]"), c.select_one("img.seetickets-list-view-event-image")
            if not link:
                continue
            title, sup = a._txt(link), _re.sub(r"(?i)^(supporting talent:|with|w/)\s*", "", a._txt(c.select_one(".supporting-talent")))
            if sup and sup.lower() not in title.lower():
                title += f" (w/ {sup})"
            ages = a._txt(c.select_one(".ages-price, .ages"))
            price = _re.search(r"\$\d+(?:\.\d\d)?(?:\s*-\s*\$\d+(?:\.\d\d)?)?", ages)
            items.append((room, a._day(a._txt(c.select_one(".event-date, .date")), today),
                          a._clock(a._txt(c.select_one(".see-showtime"))) or a._clock(a._txt(c.select_one(".see-doortime"))),
                          title, link["href"], (im.get("src") or "") if im else "", a._sv()._norm_age(ages), price.group(0) if price else "", link["href"]))
        return _out(items, today)
    return read


def parse_yoshis(text, today):
    """Yoshi's: one row a run; "Sat 1.2 to Sun 1.3" is a show every night of it. Times of a run are on the show's own page."""
    import datetime as _dt
    a, items = _a(), []
    for c in a._soup(text).select("li.event-indv"):
        link, when, im = c.select_one("h3 a[href]"), a._txt(c.select_one(".edate")), c.select_one("img[src]")
        label = (link.get("aria-label") or "") if link else ""
        first = a._day(label, today)
        if not first:
            continue
        days, m = [first], _re.search(r"\bto\b.*?(\d{1,2})\.(\d{1,2})", when)
        if m:
            last = _dt.date(first.year + (int(m.group(1)) < first.month), int(m.group(1)), int(m.group(2)))
            days = [first + _dt.timedelta(days=n) for n in range(min((last - first).days, 10) + 1)]
        tix = c.select_one(".etix a[href]")
        for d in days:
            items.append(("Yoshi's", d, a._clock(label) if len(days) == 1 else "", a._txt(link), link["href"],
                          "https://yoshis.com" + im["src"].replace("/thumb_", "/") if im else "", "", a._txt(c.select_one(".price")), tix["href"] if tix else ""))
    return _out(items, today)


def parse_guild(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".w-dyn-item"):
        link, mon = c.select_one('a[href^="/shows/"]'), c.select_one("[class*=event-month]")
        heads = [a._txt(h) for h in c.select("h3") if a._txt(h)]
        if not link or not mon or not heads:
            continue
        tm = _re.findall(r"(?i)\d{1,2}:\d{2}\s*[ap]m", a._txt(c.select_one(".doors-start")))
        im = c.select_one("img[src]")
        items.append(("The Guild Theatre", a._day(a._txt(mon) + " " + a._txt(c.select_one("[class*=event-day]")), today), a._clock(tm[-1]) if tm else "",
                      heads[0] + (f" (w/ {heads[1]})" if len(heads) > 1 and heads[1].lower() not in heads[0].lower() else ""),
                      "https://www.guildtheatre.com" + link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_uctheatre(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".shows-collection-item"):
        link, name, when = c.select_one('a[href^="/shows/"]'), a._txt(c.select_one(".name-listing")), a._txt(c.select_one(".date-div"))
        bg = _re.search(r'url\("?([^")]+)', (link.get("style") or "") if link else "")
        tm = _re.search(r"(?i)show:\s*(\d{1,2}:\d{2}\s*[ap]m)", a._txt(c))
        if link and name:
            items.append(("The UC Theatre", a._day(when, today), a._clock(tm.group(1)) if tm else "", name, "https://theuctheatre.org" + link["href"], bg.group(1) if bg else "", "", "", ""))
    return _out(items, today)


def parse_midway(text, today):
    """The Midway also sells other rooms' nights (Pier 80, The Mint); those rows say where, so only its own stay."""
    a, items = _a(), []
    for c in a._soup(text).select(".event-row__body"):
        link, stamp = c.select_one(".event-row__name a[href]"), a._txt(c.select_one(".event-row__stamp"))
        where = stamp.split("/")[0].strip()
        if link and _re.search(r"(?i)midway|888 garage|888 marin", where):
            title = _re.sub(r"(?i)\s*@\s*(888 garage|the midway).*$", "", a._txt(link))
            items.append(("The Midway", a._day(a._txt(c.select_one("time")), today), a._clock(stamp), title, "https://themidwaysf.com" + link["href"], "", a._sv()._norm_age(stamp), "", ""))
    return _out(items, today)


def parse_lostchurch(text, today):
    """The Lost Church (San Francisco): name and date; its ticket page holds the time."""
    a, items = _a(), []
    for h in a._soup(text).select("h1.title"):
        box = h.find_parent(class_="grid-container")
        if not box:
            continue
        link, cal = box.select_one("a[href*='/instances/']"), box.select_one(".calendar")
        im = _re.search(r"url\(([^)\"]+)", (box.select_one("[style*=background]") or {}).get("style", ""))
        title = _re.sub(r"(?i)\s*[\u2013-]\s*(san francisco|sf)\s*$", "", a._txt(h))
        when = " ".join(a._txt(cal.select_one(x)) for x in (".month", ".day")) + ", " + a._txt(cal.select_one(".year")) if cal else ""
        if link:
            items.append(("The Lost Church", a._day(when, today), "", title, link["href"], im.group(1).replace("&amp;", "&") if im else "", "", "", link["href"]))
    return _out(items, today)


_FOX_DAY = _re.compile(r"(?i)^(?:mon|tues?|wed(?:nes)?|thurs?|fri|satur|sun)[a-z]*day\s+([a-z]+ \d{1,2})(?:st|nd|rd|th)$|^(?:mon|tues|wednes|thurs|fri|satur|sun)day ([a-z]+ \d{1,2})(?:st|nd|rd|th)$")


def parse_clubfox(text, today):
    """Club Fox (Redwood City): one typed list, "Friday January 8th / POP FICTION / Doors 7PM / Show 8PM"."""
    a, items, day, acts = _a(), [], None, []
    for line in a._soup(text).get_text("\n", strip=True).split("\n"):
        line = _re.sub(r"\s+", " ", line).strip()
        m = _FOX_DAY.match(line)
        if m:
            day, acts = a._day(m.group(1) or m.group(2), today), []
            continue
        if not day:
            continue
        if _re.search(r"(?i)\bdoors\b", line):
            tm = _re.search(r"(?i)show\s*(\d{1,2}(?::\d{2})?\s*[ap]m)|(\d{1,2}(?::\d{2})?\s*[ap]m)\s*show", line)
            lead = [x for x in acts if not _re.search(r"(?i)^(club fox )?first thursday|presents$|^bay area tributes$|^grateful thursdays$|^celebrating|^a beatles", x)]
            if lead:
                t = lead[0]
                items.append(("Club Fox", day, a._clock((tm.group(1) or tm.group(2)) if tm else ""), t.title() if t.isupper() else t, "https://clubfoxrwc.com/", "", "", "", ""))
            day = None
        else:
            acts.append(line)
    return _out(items, today)


def parse_donttell(text, today):
    """Don't Tell Comedy: pop-up shows, the address sent to ticket holders; the part of town is public. Sonoma's stay out."""
    a, items = _a(), []
    for l in a._soup(text).select('a.show-card-link[href^="/shows/"]'):
        t = a._txt(l.parent)
        m = _re.match(r"[A-Z][a-z]+day, ([A-Z][a-z]+ \d{1,2}) (?:San Francisco - |[A-Z][\w ]+ County - )(.+?) (?:\d\d\+|Indoor|Outdoor)", t)
        tm = _re.search(r"(\d{1,2}:\d{2} [AP]M) Tickets", t)
        if m and "sonoma" not in l["href"]:
            place = _re.sub(r", CA\b", "", m.group(2)).strip()
            items.append(("Don't Tell Comedy", a._day(m.group(1), today), tm.group(1) if tm else "", f"Don't Tell Comedy: {place}", "https://www.donttellcomedy.com" + l["href"], "", "21+" if "21+" in t else "", "", ""))
    return _out(items, today, True)


SOURCES = [
    {"name": "Great American Music Hall (See Tickets)", "parser": seetickets("Great American Music Hall"), "urls": ["https://gamh.com/calendar/"]},
    {"name": "The Chapel (See Tickets)", "parser": seetickets("The Chapel"), "urls": ["https://thechapelsf.com/music/"]},
    {"name": "Hotel Utah Saloon (See Tickets)", "parser": seetickets("Hotel Utah Saloon"), "urls": ["https://www.hotelutah.com/calendar/"]},
    {"name": "Yoshi's (calendar)", "parser": parse_yoshis, "urls": ["https://yoshis.com/events/calendar"]},
    {"name": "The Guild Theatre (calendar)", "parser": parse_guild, "urls": ["https://www.guildtheatre.com/"]},
    {"name": "The UC Theatre (calendar)", "parser": parse_uctheatre, "urls": ["https://theuctheatre.org/events"]},
    {"name": "The Midway (calendar)", "parser": parse_midway, "urls": ["https://themidwaysf.com/events/"]},
    {"name": "The Lost Church (calendar)", "parser": parse_lostchurch, "urls": ["https://thelostchurch.org/san-francisco/"]},
    {"name": "Club Fox (calendar)", "parser": parse_clubfox, "urls": ["https://clubfoxrwc.com/"]},
    {"name": "Don't Tell Comedy (calendar)", "parser": parse_donttell, "urls": ["https://www.donttellcomedy.com/cities/san-francisco/"]},
    {"name": "Sweetwater Music Hall (RHP)", "parser": readers.rhp("Sweetwater Music Hall", "sweetwater-music-hall"), "urls": ["https://sweetwatermusichall.com/events/"]},
    {"name": "The Starry Plough (RHP)", "parser": readers.rhp("The Starry Plough", "the-starry-plough-pub"), "urls": ["https://thestarryplough.com/calendar/"]},
    {"name": "Boom Boom Room (RHP)", "parser": readers.rhp("Boom Boom Room", "client-club-demo"), "urls": ["https://boomboomroom.com/events/"]},
    {"name": "The Function (SeatEngine)", "parser": readers.seatengine("The Function", "https://the-function.seatengine-sites.com/events", TZ), "urls": ["https://the-function.seatengine-sites.com/events"]},
    {"name": "Alameda Comedy Club (SeatEngine)", "parser": readers.seatengine("Alameda Comedy Club", "https://www.alamedacomedy.com/events", TZ), "urls": ["https://www.alamedacomedy.com/events"]},
    {"name": "Biscuits & Blues (Squarespace)", "parser": readers.squarespace("Biscuits & Blues", "https://www.biscuitsandblues.com/find-a-show"), "urls": ["https://www.biscuitsandblues.com/find-a-show?format=json"]},
    {"name": "Dawn Club (Squarespace)", "parser": readers.squarespace("Dawn Club", "https://www.dawnclub.com/music"), "urls": ["https://www.dawnclub.com/music?format=json"]},
    {"name": "The Knockout (Squarespace)", "parser": readers.squarespace("The Knockout", "https://theknockoutsf.com/calendar2"), "urls": ["https://theknockoutsf.com/calendar2?format=json"]},
    {"name": "Benders Bar (Squarespace)", "parser": readers.squarespace("Benders Bar", "https://www.bendersbar.com/liveshows"), "urls": ["https://www.bendersbar.com/liveshows?format=json"]},
    {"name": "Thee Parkside (Squarespace)", "parser": readers.squarespace("Thee Parkside", "https://www.theeparkside.com/shows"), "urls": ["https://www.theeparkside.com/shows?format=json"]},
    {"name": "The Sound Room (Squarespace)", "parser": readers.squarespace("The Sound Room", "https://www.soundroom.org/events"), "urls": ["https://www.soundroom.org/events?format=json"]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# bayarea/captures/, and `python3 new_city.py readers bayarea` says which reader fits.
CAPTURE = [
    ("biscuits", "https://www.biscuitsandblues.com/find-a-show"),
    ("dawnclub", "https://www.dawnclub.com/music"),
    ("knockout", "https://theknockoutsf.com/calendar2"),
    ("benders", "https://www.bendersbar.com/liveshows"),
    ("parkside", "https://www.theeparkside.com/shows"),
    ("backroom", "https://collections.humanitix.com/the-back-room-calendar"),
    ("soundroom", "https://www.soundroom.org/events"),
    ("boomboom", "https://boomboomroom.com/events/"),
    ("starryplough", "https://thestarryplough.com/calendar/"),
    ("dnalounge", "https://www.dnalounge.com/calendar/latest.html"),
    ("keysjazz", "https://keysjazzbistro.com/upcoming-shows/"),
    ("function", "https://the-function.seatengine-sites.com/events"),
    ("alamedacomedy", "https://www.alamedacomedy.com/events"),
    ("endgames", "https://endgamesimprov.com/shows/"),
    ("comedyoakland", "https://www.comedyoakland.com/shows.html", "browser"),
    ("roosterfeathers", "https://rooster-t-feathers.seatengine-sites.com/events"),
    ("bats", "https://www.improv.org/shows"),
    ("cheaper", "https://tickets.cttcomedy.com/events/"),
    ("gilman", "https://www.924gilman.org/tickets", "browser"),
    ("lesher", "https://www.lesherartscenter.org/events/all-events"),
    ("bankhead", "https://livermorearts.org/event-list/"),
    ("augusthall", "https://www.augusthallsf.com/"),
    ("castro", "https://thecastro.com/"),
    ("elrio", "https://www.elriosf.com/"),
    ("ivyroom", "https://www.ivyroom.com/"),
    ("cornerstone", "https://cornerstoneberkeley.com/"),
    ("ashkenaz", "https://www.ashkenaz.com/"),
    ("hopmonknovato", "https://www.hopmonk.com/novato"),
    ("ranchonicasio", "https://ranchonicasio.com/"),
    ("bach", "https://bachddsoc.org/calendar/"),
    ("tommyts", "https://tommyts.com/"),
    ("saloon", "https://www.sfblues.net/Saloon.html"),
    ("madronelounge", "https://www.madroneartbar.com/calendar"),
    ("milkbar", "https://www.milksf.com/calendar"),
    ("thelab", "https://www.thelab.org/projects"),
    ("littlehill", "https://www.littlehilllounge.com/"),
    ("eastbaybooking", "https://www.birdlandjazz.org/"),
    ("piedmontpiano", "https://piedmontpiano.com/concerts/"),
    ("firehousepleasanton", "https://www.firehousearts.org/"),
    ("mystic", "https://www.mystictheatre.com/"),
    ("uptownnapa", "https://www.uptowntheatrenapa.com/events"),
    ("bluenotenapa", "https://www.bluenotenapa.com/"),
    ("marincenter", "https://tickets.marincenter.org/events"),
]


_AGE = _re.compile(r"(?i)\s*[-\u2013]?\s*\(?\s*(?:ages?\s*)?(18|21)\s*(?:\+|and over|& over)(?: (?:recommended|event|only))?\s*\)?\s*$")
_EXTRA = _re.compile(r"(?i)\btour experience\b|\bparking\b|\bvip (?:upgrade|package)|\bupgrade\b|\bpremier parking\b|club access|season tickets?\b|^suite\b")


def tidy(rows):
    """Ages off the end of a title, add-on tickets out, and one show listed twice by two sources joined (Austin's rule)."""
    keep = []
    for r in rows:
        t, m = r.get("title") or "", None
        if _EXTRA.search(t) or _re.search(r"(?i)\bkaraoke\b|\btrivia night\b|\bprivate event\b", t):
            continue
        t = _re.sub(r"\*([^*]+)\*", r"\1", t)
        m = _AGE.search(t)
        if m and m.start() > 0:
            t, r["age"] = t[:m.start()], r.get("age") or m.group(1) + "+"
        r["title"] = _re.sub(r"\s+-\s+\d{1,2}/\d{1,2}$", "", t).strip()
        keep.append(r)
    return _a().tidy(keep)
