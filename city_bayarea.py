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
LISTED = True           # open to search engines
VIVID_ZIPS = ('940', '941', '943', '944', '945', '946', '947', '948', '949')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {          # the ticket catalog's spelling -> ours, from the build log
    "Bankhead Theater - Livermore Valley PAC": "Bankhead Theater", "Fillmore San Francisco": "The Fillmore", "Yoshis Jazz Club - Oakland": "Yoshi's",
    "The Midway - San Francisco": "The Midway", "Cafe Du Nord at Swedish American Hall": "Cafe du Nord", "SF Masonic Auditorium": "The Masonic",
    "Hopmonk Tavern - Novato": "HopMonk Tavern Novato", "SF Jazz Center - Miner Auditorium": "SFJAZZ Center",
}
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
MIN_SHOWS = 700             # the feed alarm's floor: raise to about half a normal night once the rooms are in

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
    "Piedmont Piano Company": ("Uptown Oakland", "1728 San Pablo Ave, Oakland, CA 94612", "https://piedmontpiano.com/"),
    "Madrone Art Bar": ("NoPa", "500 Divisadero St, San Francisco, CA 94117", "https://www.madroneartbar.com/"),
    "The Lab": ("Mission", "2948 16th St, San Francisco, CA 94103", "https://www.thelab.org/"),
    "HopMonk Tavern Novato": ("Novato", "224 Vintage Way, Novato, CA 94945", "https://www.hopmonk.com/novato"),
    "Presidio Theatre": ("Presidio", "99 Moraga Ave, San Francisco, CA 94129", "https://www.presidiotheatre.org/"),
    "Rancho Nicasio": ("Nicasio", "1 Old Rancheria Rd, Nicasio, CA 94946", "https://ranchonicasio.com/"),
    "Tommy T's": ("Pleasanton", "5104 Hopyard Rd, Pleasanton, CA 94588", "https://tommyts.com/"),
    "Firehouse Arts Center": ("Pleasanton", "4444 Railroad Ave, Pleasanton, CA 94566", "https://www.firehousearts.org/"),
    "Bankhead Theater": ("Livermore", "2400 First St, Livermore, CA 94550", "https://livermorearts.org/"),
    "Uptown Theatre Napa": ("Napa", "1350 3rd St, Napa, CA 94559", "https://www.uptowntheatrenapa.com/"),
    "Shoreline Amphitheatre": ("Mountain View", "1 Amphitheatre Pkwy, Mountain View, CA 94043", "https://www.mountainviewamphitheater.com/"),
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
EXCLUDE_VENUE = _re.compile(r"(?i)war memorial opera house|^red devil lounge")   # ballet and opera; a room closed for years that Ticketmaster still names
VENUE_SPOTS = {"Presidio Theatre": (37.79847, -122.46038)}   # Moraga Ave is missing from the census map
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


_SKIP = _re.compile(r"(?i)\bkaraok[ei]|\btrivia\b|\bbingo\b|figure drawing|record fair|\bclosed\b|private (?:event|party)|\bworkshop\b|\bclass(?:es)?\b|open to close|gift card|^salsa crazy|\bmovie night\b|\bgame night\b|big brain")


def _out(items, today, comedy=False):
    a = _a()
    rows = a._rows([i for i in items if i[3] and not _SKIP.search(i[3])], today)
    far = str(today.replace(year=today.year + 1))[:10]          # last night's row read as next year's
    rows = [r for r in rows if r["date"] < str(int(far[:4])) + "-" + far[5:] and not (r["date"][5:] >= "12-30" and today.month == 1)]
    return a._comedy(rows) if comedy else rows


def seetickets(room):
    """A See Tickets list on the room's own page (Great American, The Chapel, Hotel Utah)."""
    def read(text, today):
        a, items, seen = _a(), [], set()
        for c in a._soup(text).select(".seetickets-list-event-container"):
            link, im = c.select_one(".event-title a[href], .title a[href]"), c.select_one("img.seetickets-list-view-event-image")
            if not link or link["href"] in seen:      # Load More adds to the page, so each look holds the last one too
                continue
            seen.add(link["href"])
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


def ticketweb(room, site=""):
    """TicketWeb's list on a room's own page (Brick & Mortar, Neck of the Woods, August Hall, Bimbo's, Uptown Napa)."""
    def read(text, today):
        a, items = _a(), []
        for c in a._soup(text).select(".tw-section"):
            link, im, bg = c.select_one(".tw-name a[href]"), c.select_one(".tw-image img[src]"), c.select_one(".tw-image [style*=url]")
            when = (a._txt(c.select_one(".tw-event-month")) + " " + a._txt(c.select_one(".tw-event-date"))).strip()
            m = _re.match(r"(\d{1,2})[./](\d{1,2})$", when)
            if m:
                when = f"{_MON[int(m.group(1)) - 1]} {m.group(2)}"
            if not link:
                continue
            pic = im["src"] if im else (_re.search(r"url\(['\"]?([^'\")]+)", bg["style"]).group(1) if bg else "")
            sup, price = a._txt(c.select_one(".tw-attractions")), a._txt(c.select_one(".tw-price"))
            items.append((room, a._day(when, today), a._clock(a._txt(c.select_one(".tw-event-time"))) or a._clock(a._txt(c.select_one(".tw-event-door-time"))),
                          a._txt(link) + (f" ({sup})" if sup.lower().startswith("with ") else ""), link["href"], pic, a._sv()._norm_age(a._txt(c.select_one(".tw-age-restriction"))), price, ""))
        return _out(items, today)
    return read


_MON = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def castro(comedy):
    """The Castro's own calendar, its music and comedy pages only (the rest is films)."""
    def read(text, today):
        a, items, seen = _a(), [], set()
        for d in a._soup(text).select(".date-show[content]"):
            box = d.find_parent(class_="columns")
            name, link, im = box.select_one(".show-title") if box else None, box.select_one("a[href*='/events/']") if box else None, box.select_one("img[src]") if box else None
            if not name or link["href"] in seen:
                continue
            seen.add(link["href"])
            sup = a._txt(box.select_one(".support"))
            tix = box.select_one("a.buy-ticket[href]")
            if comedy and tix and "ticketweb.com" in tix["href"]:
                continue        # its films (2001, the Chicago sing-along) sell on TicketWeb; live comedy is on Ticketmaster
            items.append(("The Castro Theatre", a._day(d["content"], today), a._clock(a._txt(box.select_one(".event__start-time")) or d["content"]), a._txt(name) + (f" (w/ {_re.sub(r'(?i)^(?:with|w/) *', '', sup)})" if _re.match(r"(?i)(with|w/) ", sup) else ""),
                          link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
        return _out(items, today, comedy)
    return read


def parse_warfield(text, today):
    """Its Load More button's own address gives the whole list at once, a JSON string of the page's markup."""
    import json as _json
    a, items = _a(), []
    text = _json.loads(text) if (text or "").lstrip().startswith('"') else text
    for c in a._soup(text).select(".entry.warfield"):
        link, im, tix = c.select_one("h3 a[href]"), c.select_one(".thumb img[src]"), c.select_one("a.btn-tickets[href]")
        sup = _re.sub(r"(?i)^with ", "", a._txt(c.select_one(".title h4")))
        if link:
            items.append(("The Warfield", a._day(a._txt(c.select_one(".date")), today), a._clock(a._txt(c.select_one(".time"))), a._txt(link) + (f" (w/ {sup})" if sup else ""),
                          link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_paramount_oakland(text, today):
    """Oakland's Paramount (not Portland's, Seattle's or Austin's): its own page, its own pictures."""
    a, items = _a(), []
    for c in a._soup(text).select(".eventItem"):
        link, im, tix = c.select_one("h3 a[href]"), c.select_one(".thumb img[src]"), c.select_one("a.tickets[href]")
        when = " ".join(a._txt(c.select_one(x)).strip(" .|") for x in (".m-date__month", ".m-date__day")) + ", " + a._txt(c.select_one(".m-date__year")).strip(" |")
        if link:
            items.append(("Paramount Theatre Oakland", a._day(when, today), a._clock(a._txt(c.select_one(".start"))), a._txt(link), link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_rancho(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("article.tribe_events"):
        link, t, im = c.select_one("h3 a[href]"), c.select_one("time[datetime]"), c.select_one("img[class*=featured]")
        # "Music @7:30", no am or pm typed: an evening or afternoon, except that 10 and 11 could be a brunch, so those stay blank.
        tm = _re.search(r"(?i)music\s*@\s*(\d{1,2}(?::\d{2})?)\s*([ap]m)?", a._txt(c))
        tm = tm and (tm.group(2) or _re.match(r"(?:[1-9]|12)(?::|$)", tm.group(1))) and tm.group(1) + (tm.group(2) or "pm")
        if link and t:
            items.append(("Rancho Nicasio", a._day(_re.sub(r"^\w+day ", "", a._txt(t)), today), a._clock(tm) if tm else "", a._txt(link), "https://ranchonicasio.com/", im.get("data-lazy-src", "") if im else "", "", "", link["href"]))
    return _out(items, today)


_BANK = _re.compile(r"genre-(?:jazz|rock|pop|folk|country|blues|r-?b|soul|vocalist|acapella|latin|world|bluegrass|americana|stand-?up|music|comedy)\b")


def parse_bankhead(text, today):
    """Livermore's Bankhead Theater: music and stand-up, not its classes, plays, dance or talks."""
    a, items = _a(), []
    for c in a._soup(text).select("section.event"):
        kind, link, im = " ".join(c.get("class", [])), c.select_one("h3 a[href]"), c.select_one("img[src]")
        if not link or not _BANK.search(kind) or _re.search(r"genre-(?:theater|musical|dance|ballet|opera|film|speaker|classes|visual)", kind):
            continue
        when = a._txt(c.select_one(".date-month")) + " " + a._txt(c.select_one(".date-day"))
        title = _re.sub(r"\s*[-\u2013]\s*(SELLING FAST|ALMOST SOLD OUT|SOLD OUT|LIMITED TICKETS.*|ADDED SHOW)\s*$", "", a._txt(link))
        items.append(("Bankhead Theater", a._day(when, today), a._clock(a._txt(c.select_one(".event__showtime"))), title, link["href"], im["src"] if im else "", "", "", ""))
    return _out(items, today)


def parse_keys(text, today):
    """Keys Jazz Bistro: every ticket button says who, when and what time."""
    a, items, seen = _a(), [], set()
    for b in a._soup(text).select("a[aria-label^=Tickets]"):
        m = _re.search(r'"(.+?)\s*(?:\(\d\d/\d\d/\d\d(?:\d\d)?\))?\s*-\s*(\d{1,2}(?::\d\d)?\s*[ap]m),\s*([A-Z][a-z]+ \d{1,2}),\s*(\d{4})"', b["aria-label"])
        if m and (m.group(1), m.group(2), m.group(3)) not in seen:
            seen.add((m.group(1), m.group(2), m.group(3)))
            items.append(("Keys Jazz Bistro", a._day(f"{m.group(3)}, {m.group(4)}", today), a._clock(m.group(2)), m.group(1), "https://keysjazzbistro.com/upcoming-shows/", "", "", "", ""))
    return _out(items, today)


def parse_cheaper(text, today):
    a, items = _a(), []
    for b in a._soup(text).select("a[aria-label][href*='/events/']"):
        m = _re.match(r"[A-Z][a-z]+day, ([A-Z][a-z]+ \d{1,2}), (\d{1,2}:\d\d [AP]M)", b["aria-label"])
        h = b.find_parent(class_="flex-1")
        if m:
            what = a._txt(h.select_one("h3")) if h else ""
            items.append(("Cheaper Than Therapy", a._day(m.group(1), today), m.group(2), "Cheaper Than Therapy: " + (what or "Stand-Up Comedy"), "https://tickets.cttcomedy.com" + b["href"], "", "18+",
                          (_re.search(r"\$\d+", a._txt(h)) or [""])[0] if h else "", ""))
    return _out(items, today, True)


def _d():
    import city_denver
    return city_denver


def parse_hopmonk(text, today):
    """HopMonk Novato's ticket page (Eventim): bands only, not its open mic, line dancing or science talks."""
    a, items, seen = _a(), [], set()
    for c in a._soup(text).select("div.search-event"):
        link, im, title = c.select_one("a[href*='/event/']"), c.select_one("img[src]"), a._txt(c.select_one(".hover-name"))
        if link and link["href"] not in seen and not _re.search(r"(?i)open mic|line danc|^wonderfest", title):   # pages read one after another
            seen.add(link["href"])
            url = "https://wl.eventim.us" + link["href"]
            items.append(("HopMonk Tavern Novato", a._day(a._txt(c.select_one(".hover-date")).split(", ", 1)[-1], today), "", _re.sub(r"\s*\|\s*Sunday Matinee Series$", "", title), url, im["src"] if im else "", "", "", url))
    return _out(items, today)


def parse_presidio(text, today):
    """Presidio Theatre: what it files under Music or Comedy. The page's own data has every date and time."""
    import datetime as _dt
    import json as _json
    a, items = _a(), []
    page = a._soup(text)
    kinds = {}
    for c in page.select(".home-listing-item"):
        link, im = c.select_one("a[href*='/show-details/']"), c.select_one("img[alt]")
        if link and im:
            kinds[" ".join(im["alt"].split())] = (a._txt(c.select_one(".show-cat")).upper(), link["href"])
    for s in page.select('script[type="application/ld+json"]'):
        try:
            shows = _json.loads(s.string or "", strict=False).get("itemListElement") or []
        except (ValueError, AttributeError):
            continue
        for e in shows:
            title = " ".join((e.get("name") or "").split())
            kind, link = kinds.get(title, ("", ""))
            if not _re.search("MUSIC|COMEDY", kind):
                continue
            for o in e.get("offers") or []:
                try:
                    t = _dt.datetime.strptime(o.get("validFrom") or "", "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                items.append(("Presidio Theatre", a._day(f"{t:%B} {t.day}, {t.year}", today), f"{t.hour % 12 or 12}:{t:%M %p}", title, link, e.get("image") or "", "", "", o.get("url") or link))
    return _out(items, today)


def venuepilot(rooms, page):
    """VenuePilot's public list, as the room's own page asks for it (Ivy Room, Ashkenaz). Classes stay out."""
    def read(text, today):
        import city_seattle
        rows = [r for r in city_seattle._venuepilot(rooms, page)(text, today) if not _SKIP.search(r["title"])]
        for r in rows:
            r["title"] = no_genre(r["title"])
        return rows
    return read


def no_genre(title):
    """The Ivy Room types "genre - punk, ska" where VenuePilot asks for the openers: that isn't an act."""
    t = _re.sub(r"(?i)\s*\(?\s*\bgenre\s*-.*$", "", title)
    if t == title:
        return title
    t = _re.sub(r"\s*\(w/\s*$", "", t).rstrip(" ,-")
    return t + ")" * max(0, t.count("(") - t.count(")"))


def door_price(title):
    """El Rio ends its titles with the door price: "($10 Cover)", "($15 - $20)", "(FREE)". Returns (title, price)."""
    m = _re.search(r"(?i)\s*\((\$\d[^()]*|free)\)\s*$", title)
    if not m:
        return title, ""
    d = _re.findall(r"\$\d+(?:\.\d\d)?", m.group(1))
    return title[:m.start()], " - ".join(dict.fromkeys(d[:2])) if d else "Free"


def tockify(room, cal, page):
    def read(text, today):
        import json as _json
        from zoneinfo import ZoneInfo
        a, items = _a(), []
        import datetime as _dt
        for e in _json.loads(text).get("events") or []:
            c, when = e.get("content") or {}, e.get("when") or {}
            ms, title = (when.get("start") or {}).get("millis"), ((c.get("summary") or {}).get("text") or "").strip()
            if not ms or when.get("allDay") or not title:
                continue
            t, uid, pic = _dt.datetime.fromtimestamp(ms / 1000, tz=ZoneInfo(TZ)), e.get("eid") or {}, (c.get("imageSets") or [{}])[0]
            img = f"https://d3flpus5evl89n.cloudfront.net/{pic['ownerId']}/{pic['id']}/scaled_640.jpg" if pic.get("id") and pic.get("ownerId") else ""
            link = c.get("customButtonLink") or ""
            title, price = door_price(title)
            items.append((room, t.date(), a._clock(t.strftime("%I:%M %p")), title, f"https://tockify.com/{cal}/detail/{uid.get('uid')}/{uid.get('tid')}" if uid.get("uid") else page,
                          img, a._sv()._norm_age(((c.get("description") or {}).get("text") or "")[:1500]), price, link if link.startswith("http") else ""))
        return _out(items, today)
    return read


_DNA_SKIP = _re.compile(r"(?i)wrestling|bondage|\bmovie\b|screening|street fest|hubba")


def parse_dna(text, today):
    """DNA Lounge's own calendar file; each night's page is its address. Burlesque, wrestling and films stay out."""
    rows = []
    for r in readers.google_calendar("DNA Lounge", "https://www.dnalounge.com/calendar/")(text, today):
        if not _DNA_SKIP.search(r["title"]) and not _SKIP.search(r["title"]) and "AM" not in r["time"]:
            r["venueUrl"] = f"https://www.dnalounge.com/calendar/{r['date'][:4]}/{r['date'][5:]}.html"
            rows.append(r)
    return rows


def parse_makeout(text, today):
    """Make-Out Room types its calendar by hand: a day, its date, then each show's acts down to its hours. Bands only; its
    many DJ nights are left out."""
    a, items, day, lines = _a(), [], None, []
    for line in a._soup(text).get_text("\n", strip=True).split("\n"):
        line = _re.sub(r"[\u200b\s]+", " ", line).strip()
        m = _re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", line)
        if m:
            day, lines = a._day(f"{_MON[int(m.group(1)) - 1]} {m.group(2)}, {m.group(3)}", today), []
            continue
        tm = _re.search(r"(\d{1,2}(?::\d{2})?\s*pm)\s*-\s*\d{1,2}(?::\d{2})?\s*[ap]m", line, _re.I)
        if not day or not line:
            continue
        if not tm:
            lines.append(line)
            continue
        act = []
        for x in lines:
            if x.strip("~ ") == "" and act:
                break
            if x.strip("~ "):
                act.append(x.strip("~ "))
            if x.endswith("~"):
                break
        t = _re.sub(r"\s+", " ", " ".join(act)).strip(" -~")
        if t and len(t) < 90 and not _re.search(r"(?i)\bDJs?\b|karaoke|#|^free$", " ".join(lines)):
            items.append(("Make-Out Room", day, a._clock(tm.group(1)), t.title() if t.isupper() else t, "https://www.makeoutroom.com/events", "", "21+", "", ""))
        lines = []
    return _out(items, today)


SOURCES = [
    {"name": "Great American Music Hall (See Tickets)", "browser": {"settle_s": 6, "click_next": ".seetickets-load-more-btn", "times": 5}, "parser": seetickets("Great American Music Hall"), "urls": ["https://gamh.com/calendar/"]},
    {"name": "The Chapel (See Tickets)", "parser": seetickets("The Chapel"), "urls": ["https://thechapelsf.com/music/"]},
    {"name": "Hotel Utah Saloon (See Tickets)", "parser": seetickets("Hotel Utah Saloon"), "urls": ["https://www.hotelutah.com/calendar/"]},
    {"name": "Yoshi's (calendar)", "parser": parse_yoshis, "urls": ["https://yoshis.com/events/calendar"]},
    {"name": "The Guild Theatre (calendar)", "parser": parse_guild, "urls": ["https://www.guildtheatre.com/"]},
    {"name": "The UC Theatre (calendar)", "parser": parse_uctheatre, "urls": ["https://theuctheatre.org/events"]},
    {"name": "The Midway (calendar)", "parser": parse_midway, "urls": ["https://themidwaysf.com/events/"]},
    {"name": "The Lost Church (calendar)", "parser": parse_lostchurch, "urls": ["https://thelostchurch.org/san-francisco/"]},
    {"name": "Club Fox (calendar)", "parser": parse_clubfox, "urls": ["https://clubfoxrwc.com/"]},
    {"name": "Sweetwater Music Hall (RHP)", "parser": readers.rhp("Sweetwater Music Hall", "sweetwater-music-hall"), "urls": ["https://sweetwatermusichall.org/events/?view=list"]},
    {"name": "The Starry Plough (RHP)", "parser": readers.rhp("The Starry Plough", "the-starry-plough-pub"), "urls": ["https://www.thestarryplough.com/"]},
    {"name": "Boom Boom Room (RHP)", "parser": readers.rhp("Boom Boom Room", "client-club-demo"), "urls": ["https://boomboomroom.com/events/"]},
    {"name": "The Function (SeatEngine)", "parser": readers.seatengine("The Function", "https://the-function.seatengine-sites.com/events", TZ), "urls": ["https://the-function.seatengine-sites.com/events"]},
    {"name": "Alameda Comedy Club (SeatEngine)", "parser": readers.seatengine("Alameda Comedy Club", "https://www.alamedacomedy.com/events", TZ), "urls": ["https://www.alamedacomedy.com/events"]},
    {"name": "Biscuits & Blues (Squarespace)", "parser": readers.squarespace("Biscuits & Blues", "https://www.biscuitsandblues.com/find-a-show"), "urls": ["https://www.biscuitsandblues.com/find-a-show?format=json"]},
    {"name": "Dawn Club (Squarespace)", "parser": readers.squarespace("Dawn Club", "https://www.dawnclub.com/music"), "urls": ["https://www.dawnclub.com/music?format=json"]},
    {"name": "The Sound Room (Squarespace)", "parser": readers.squarespace("The Sound Room", "https://www.soundroom.org/events"), "urls": ["https://www.soundroom.org/events?format=json"]},
    {"name": "The Lab (Squarespace)", "parser": readers.squarespace("The Lab", "https://www.thelab.org/projects"), "urls": ["https://www.thelab.org/projects?format=json"]},
    {"name": "Piedmont Piano Company (Squarespace)", "parser": readers.squarespace("Piedmont Piano Company", "https://piedmontpiano.com/calendar"), "urls": ["https://piedmontpiano.com/calendar?format=json"]},
    {"name": "Ivy Room (VenuePilot)", "parser": venuepilot({"Ivy Room": "Ivy Room", "The Ivy Room": "Ivy Room"}, "https://www.ivyroom.com/shows"), "venuepilot": 992, "urls": ["https://www.venuepilot.co/graphql"]},
    {"name": "Ashkenaz (VenuePilot)", "parser": venuepilot({"Ashkenaz": "Ashkenaz", "Ashkenaz Music & Dance Community Center": "Ashkenaz"}, "https://www.ashkenaz.com/shows"), "venuepilot": 1228, "urls": ["https://www.venuepilot.co/graphql"]},
    {"name": "El Rio (Tockify)", "parser": tockify("El Rio", "elriosf2", "https://www.elriosf.com/home"), "urls": ["https://tockify.com/api/ngevent?max=200&calname=elriosf2&startms=1798761600000"]},
    {"name": "DNA Lounge (calendar)", "parser": parse_dna, "urls": ["https://cdn.dnalounge.com/calendar/dnalounge.ics"]},
    {"name": "Make-Out Room (calendar)", "parser": parse_makeout, "urls": ["https://www.makeoutroom.com/events"]},
    {"name": "Brick & Mortar Music Hall (TicketWeb)", "parser": ticketweb("Brick & Mortar Music Hall"), "urls": ["https://www.brickandmortarmusic.com/calendar/", "https://www.brickandmortarmusic.com/page/2/"]},
    {"name": "Neck of the Woods (TicketWeb)", "parser": ticketweb("Neck of the Woods"), "urls": ["https://www.neckofthewoodssf.com/calendar/", "https://www.neckofthewoodssf.com/calendar/page/2/", "https://www.neckofthewoodssf.com/calendar/page/3/"]},
    {"name": "August Hall (TicketWeb)", "parser": ticketweb("August Hall"), "urls": ["https://www.augusthallsf.com/", "https://www.augusthallsf.com/page/2/", "https://www.augusthallsf.com/page/3/"]},
    {"name": "Bimbo's 365 Club (TicketWeb)", "parser": ticketweb("Bimbo's 365 Club"), "urls": ["https://bimbos365club.com/"]},
    {"name": "Uptown Theatre Napa (TicketWeb)", "parser": ticketweb("Uptown Theatre Napa"), "urls": ["https://uptowntheatrenapa.com/events/", "https://uptowntheatrenapa.com/events/page/2/", "https://uptowntheatrenapa.com/events/page/3/", "https://uptowntheatrenapa.com/events/page/4/"]},
    {"name": "The Castro Theatre (comedy)", "parser": castro(True), "urls": ["https://thecastro.com/event_category/comedy"]},
    {"name": "The Castro Theatre (music)", "parser": castro(False), "urls": ["https://thecastro.com/event_category/music"]},
    {"name": "The Warfield (calendar)", "parser": parse_warfield, "urls": ["https://www.thewarfieldtheatre.com/events/events_ajax/0?category=0&venue=0&team=0&exclude=&per_page=200&came_from=event-list-page"]},
    {"name": "Paramount Theatre Oakland (calendar)", "parser": parse_paramount_oakland, "urls": ["https://www.paramountoakland.org/events"]},
    {"name": "Rancho Nicasio (Tribe)", "parser": parse_rancho, "urls": ["https://ranchonicasio.com/", "https://ranchonicasio.com/events/list/page/2/?shortcode=f0b1cb7d"]},
    {"name": "Bankhead Theater (calendar)", "parser": parse_bankhead, "urls": ["https://livermorearts.org/event-list/"]},
    {"name": "HopMonk Tavern Novato (Eventim)", "browser": {"settle_s": 5, "click_next": ".pagination li.active + li a", "times": 5}, "parser": lambda t, d: _d().timed(parse_hopmonk, r"(?i)\bshow:\s*(\d{1,2}:\d\d\s*[ap]m)")(t, d), "urls": ["https://wl.eventim.us/HopMonkNovato"]},
    {"name": "Presidio Theatre (calendar)", "parser": parse_presidio, "urls": ["https://www.presidiotheatre.org/shows/"]},
    {"name": "Keys Jazz Bistro (tickets)", "parser": parse_keys, "urls": ["https://keysjazzbistro.com/upcoming-shows/"]},
    {"name": "Cheaper Than Therapy (calendar)", "parser": parse_cheaper, "urls": ["https://tickets.cttcomedy.com/events/"]},
    {"name": "Tommy T's (SeatEngine)", "parser": readers.seatengine("Tommy T's", "https://tommyts-com.seatengine.com/events", TZ), "urls": ["https://tommyts-com.seatengine.com/events"]},
    {"name": "Madrone Art Bar (Tribe)", "parser": readers.tribe("Madrone Art Bar", "https://www.madroneartbar.com/calendar/"), "urls": ["https://www.madroneartbar.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Firehouse Arts Center (Tribe)", "parser": readers.tribe("Firehouse Arts Center", "https://www.firehousearts.org/"), "urls": ["https://www.firehousearts.org/wp-json/tribe/events/v1/events?per_page=50"]},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# bayarea/captures/, and `python3 new_city.py readers bayarea` says which reader fits.
CAPTURE = [             # pages to look at while writing a room's reader (saved to bayarea/captures)
    ("sketchfest-sched", "https://sfsketchfest2027.sched.com/"),
]


_AGE = _re.compile(r"(?i)\s*[-\u2013]?\s*\(?\s*(?:ages?\s*)?(18|21)\s*(?:\+|and over|& over)(?: (?:recommended|event|only))?\s*\)?\s*$")
_EXTRA = _re.compile(r"(?i)\b\d[- ](?:day|night|show) (?:pass|ticket)\b|\brocky horror\b|\btour experience\b|\bparking\b|\bvip (?:upgrade|package)|\bupgrade\b|\bpremier parking\b|club access|season tickets?\b|^suite\b")


def tidy(rows):
    """Ages off the end of a title, add-on tickets out, and one show listed twice by two sources joined (Austin's rule)."""
    keep = []
    for r in rows:
        t, m = r.get("title") or "", None
        if _EXTRA.search(t) or _re.search(r"(?i)\bkaraoke\b|\btrivia night\b|\bprivate event\b|\bballet\b|\bPYTC\b|\bthe musical\b|\bgame night\b|nutcracker", t):
            continue
        t = _re.sub(r"\*([^*]+)\*", r"\1", t)
        t = _re.sub(r"(?i)\s*-?\s*\((?:no children|nye only|no cover)[^)]*\)|\s+-\s+\d{1,2}:\d\d [ap]m \|.*$", "", t).strip()
        t = _re.sub(r"^(.{8,}?)(?: \1)+$", r"\1", t)
        m = _AGE.search(t)
        if m and m.start() > 0:
            t, r["age"] = t[:m.start()], r.get("age") or m.group(1) + "+"
        t = _re.sub(r"^Sketchfest 2027$", "SF Sketchfest 2027", t)
        r["title"] = _re.sub(r"\s+-\s+\d{1,2}/\d{1,2}$", "", t).strip()
        keep.append(r)
    return _a().tidy(keep)
