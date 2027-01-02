"""Los Angeles: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import html as _html
import re as _re
import readers

KEY = "losangeles"
LABEL = "Los Angeles"
TZ = "America/Los_Angeles"
BASE = "/losangeles"
REGION = "CA"
LISTED = True           # open to search engines
VIVID_ZIPS = ('900', '902', '903', '904', '905', '906', '907', '908', '910', '911', '912', '913', '914', '915', '916', '917', '918')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {"Belasco Theater Los Angeles": "The Belasco", "Long Beach Convention Center - Long Beach Arena": "Long Beach Arena"}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = {"Hollywood Bowl", "Greek Theatre Los Angeles", "Kia Forum", "Crypto.com Arena", "Intuit Dome", "SoFi Stadium", "Rose Bowl", "YouTube Theater", "The Wiltern",
              "Hollywood Palladium", "The Fonda Theatre", "Troubadour", "The Belasco", "El Rey Theatre", "The Bellwether", "Shrine Auditorium", "Orpheum Theatre Los Angeles",
              "The Novo", "Roxy Theatre", "Walt Disney Concert Hall", "The Comedy Store", "Hollywood Improv", "Blue Note Los Angeles", "Dolby Theatre"}          # the big rooms, for Nick's Picks
# The daily TONIGHT post, biggest first.
TONIGHT_ROOMS = [
    ["Hollywood Bowl", "Kia Forum", "Crypto.com Arena", "Intuit Dome", "SoFi Stadium", "Rose Bowl", "Greek Theatre Los Angeles", "BMO Stadium", "YouTube Theater"],
    ["The Wiltern", "Hollywood Palladium", "Shrine Auditorium", "Shrine Expo Hall", "The Novo", "Orpheum Theatre Los Angeles", "The Belasco", "The Fonda Theatre", "Dolby Theatre", "The United Theater on Broadway"],
    ["Troubadour", "El Rey Theatre", "The Bellwether", "The Regent Theater", "Roxy Theatre", "Teragram Ballroom", "Echoplex", "Lodge Room", "The Comedy Store", "Hollywood Improv", "Blue Note Los Angeles", "Sid The Cat Auditorium"],
    ["The Echo", "The Moroccan Lounge", "Zebulon", "Whisky A Go Go", "Catch One", "1720", "Gold-Diggers", "The Mint", "McCabe's Guitar Shop", "Permanent Records Roadhouse", "Dynasty Typewriter", "Laugh Factory", "The Ice House"],
]
FAR_AREAS = [("Long Beach", "33.7701,-118.1937", 7)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"Gaslamp Long Beach", "Terrace Theater", "Long Beach Arena", "The Queen Mary", "F&M Bank Amphitheater"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "34.0522,-118.2437"
RADIUS = 17                 # Santa Monica, Inglewood, Pasadena, Burbank, North Hollywood; never Orange County
MIN_SHOWS = 1100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "1720": ("Downtown", "1720 E 16th St, Los Angeles, CA 90021", "https://1720.la/"),
    "Academy LA": ("Hollywood", "6021 Hollywood Blvd, Los Angeles, CA 90028", "https://academy.la/"),
    "Ace Mission Studios": ("Boyle Heights", "516 S Mission Rd, Los Angeles, CA 90033", ""),
    "Alex Theatre": ("Glendale", "216 N Brand Blvd, Glendale, CA 91203", ""),
    "Avalon Hollywood": ("Hollywood", "1735 Vine St, Los Angeles, CA 90028", "https://avalonhollywood.com/"),
    "B-Side at Blue Note Los Angeles": ("Hollywood", "6374-B Sunset Blvd, Los Angeles, CA 90028", "https://www.bluenotejazz.com/la/"),
    "The Belasco": ("Downtown", "1050 S Hill St, Los Angeles, CA 90015", "https://www.thebelasco.com/"),
    "The Bellwether": ("Westlake", "333 S Boylston St, Los Angeles, CA 90017", "https://thebellwetherla.com/"),
    "Blue Note Los Angeles": ("Hollywood", "6372 Sunset Blvd, Los Angeles, CA 90028", "https://www.bluenotejazz.com/la/"),
    "BMO Stadium": ("Exposition Park", "3939 S Figueroa St, Los Angeles, CA 90037", "https://www.bmostadium.com/"),
    "The Broad Stage": ("Santa Monica", "1310 11th St, Santa Monica, CA 90401", "https://broadstage.org/"),
    "Camille's at The Bellwether": ("Westlake", "333 S Boylston St, Los Angeles, CA 90017", "https://thebellwetherla.com/"),
    "Catalina Jazz Club": ("Hollywood", "6725 Sunset Blvd, Los Angeles, CA 90028", "https://www.catalinajazzclub.com/"),
    "Catch One": ("Arlington Heights", "4067 W Pico Blvd, Los Angeles, CA 90019", "https://catch.one/"),
    "The Comedy Chateau": ("North Hollywood", "4615 Lankershim Blvd, North Hollywood, CA 91602", "https://www.thecomedychateau.com/"),
    "The Comedy Store": ("West Hollywood", "8433 Sunset Blvd, West Hollywood, CA 90069", "https://thecomedystore.com/"),
    "The Crow": ("Santa Monica", "2525 Michigan Ave, Unit F4, Santa Monica, CA 90404", "https://www.crowcomedy.com/"),
    "Crypto.com Arena": ("Downtown", "1111 S Figueroa St, Los Angeles, CA 90015", "https://www.cryptoarena.com/"),
    "Dolby Theatre": ("Hollywood", "6801 Hollywood Blvd, Los Angeles, CA 90028", "https://dolbytheatre.com/"),
    "Dynasty Typewriter": ("Westlake", "2511 Wilshire Blvd, Los Angeles, CA 90057", "https://www.dynastytypewriter.com/"),
    "The Echo": ("Echo Park", "1822 W Sunset Blvd, Los Angeles, CA 90026", "https://www.theecho.com/"),
    "Echoplex": ("Echo Park", "1154 Glendale Blvd, Los Angeles, CA 90026", "https://www.theecho.com/"),
    "El Rey Theatre": ("Miracle Mile", "5515 Wilshire Blvd, Los Angeles, CA 90036", "https://www.theelrey.com/"),
    "The Elysian": ("Frogtown", "1944 Riverside Dr, Los Angeles, CA 90039", "https://www.elysiantheater.com/"),
    "Exchange LA": ("Downtown", "618 S Spring St, Los Angeles, CA 90014", "https://exchangela.com/"),
    "Flappers Comedy Club": ("Burbank", "102 E Magnolia Blvd, Burbank, CA 91502", "https://www.flapperscomedy.com/"),
    "The Fonda Theatre": ("Hollywood", "6126 Hollywood Blvd, Los Angeles, CA 90028", "https://www.fondatheatre.com/"),
    "Gold-Diggers": ("East Hollywood", "5632 Santa Monica Blvd, Los Angeles, CA 90038", "https://gold-diggers.com/"),
    "The Goldfish": ("Highland Park", "5043 York Blvd, Los Angeles, CA 90042", "https://www.thegoldfishla.com/"),
    "Greek Theatre Los Angeles": ("Griffith Park", "2700 N Vermont Ave, Los Angeles, CA 90027", "https://www.lagreektheatre.com/"),
    "The Groundlings": ("Melrose", "7307 Melrose Ave, Los Angeles, CA 90046", "https://groundlings.com/"),
    "HaHa Comedy Club": ("North Hollywood", "4712 Lankershim Blvd, North Hollywood, CA 91602", "https://hahacomedyclub.com/"),
    "Harvelle's": ("Santa Monica", "1432 4th St, Santa Monica, CA 90401", "https://santamonica.harvelles.com/"),
    "Hollywood Bowl": ("Hollywood Hills", "2301 N Highland Ave, Los Angeles, CA 90068", "https://www.hollywoodbowl.com/"),
    "Hollywood Forever": ("Hollywood", "6000 Santa Monica Blvd, Los Angeles, CA 90038", "https://hollywoodforever.com/"),
    "Hollywood Improv": ("Melrose", "8162 Melrose Ave, Los Angeles, CA 90046", "https://improv.com/hollywood/"),
    "Hollywood Improv (The Lab)": ("Melrose", "8162 Melrose Ave, Los Angeles, CA 90046", "https://improv.com/hollywood/"),
    "Hollywood Palladium": ("Hollywood", "6215 Sunset Blvd, Los Angeles, CA 90028", "https://www.hollywoodpalladium.com/"),
    "The Ice House": ("Pasadena", "24 N Mentor Ave, Pasadena, CA 91106", "https://icehousecomedy.com/"),
    "Intuit Dome": ("Inglewood", "3930 W Century Blvd, Inglewood, CA 90303", "https://www.intuitdome.com/"),
    "Kia Forum": ("Inglewood", "3900 W Manchester Blvd, Inglewood, CA 90305", "https://www.thekiaforum.com/"),
    "LA State Historic Park": ("Chinatown", "1245 N Spring St, Los Angeles, CA 90012", ""),
    "Largo at the Coronet": ("Beverly Grove", "366 N La Cienega Blvd, Los Angeles, CA 90048", "https://largo-la.com/"),
    "Laugh Factory": ("West Hollywood", "8001 Sunset Blvd, Los Angeles, CA 90046", "https://www.laughfactory.com/hollywood"),
    "Lodge Room": ("Highland Park", "104 N Ave 56, Los Angeles, CA 90042", "https://www.lodgeroomhlp.com/"),
    "Masonic Lodge at Hollywood Forever": ("Hollywood", "5970 Santa Monica Blvd, Los Angeles, CA 90038", "https://hollywoodforever.com/"),
    "McCabe's Guitar Shop": ("Santa Monica", "3101 Pico Blvd, Santa Monica, CA 90405", "https://www.mccabes.com/"),
    "The Mint": ("Mid-City", "6010 W Pico Blvd, Los Angeles, CA 90035", "https://themintla.com/"),
    "The Miracle Theater": ("Inglewood", "226 S Market St, Inglewood, CA 90301", ""),
    "The Moroccan Lounge": ("Arts District", "901 E 1st St, Los Angeles, CA 90012", "https://www.themoroccan.com/"),
    "The Novo": ("Downtown", "800 W Olympic Blvd, Los Angeles, CA 90015", "https://www.thenovodtla.com/"),
    "Orpheum Theatre Los Angeles": ("Downtown", "842 S Broadway, Los Angeles, CA 90014", "https://www.laorpheum.com/"),
    "Pacific Electric": ("Chinatown", "1729 Naud St, Los Angeles, CA 90012", ""),
    "The Paramount Boyle Heights": ("Boyle Heights", "2708 E Cesar E Chavez Ave, Los Angeles, CA 90033", "https://www.paramountla.com/"),
    "The Peppermint Club": ("West Hollywood", "8713 Beverly Blvd, West Hollywood, CA 90048", "https://peppermintclub.com/"),
    "Permanent Records Roadhouse": ("Cypress Park", "1906 Cypress Ave, Los Angeles, CA 90065", "http://roadhouse.permanentrecordsla.com/"),
    "Rainbow Bar & Grill": ("West Hollywood", "9015 Sunset Blvd, West Hollywood, CA 90069", "https://www.rainbowbarandgrill.com/"),
    "Redwood Bar": ("Downtown", "316 W 2nd St, Los Angeles, CA 90012", "https://www.theredwoodbar.com/"),
    "The Regent Theater": ("Downtown", "448 S Main St, Los Angeles, CA 90013", "https://www.regenttheaterla.com/"),
    "Rose Bowl": ("Pasadena", "1001 Rose Bowl Dr, Pasadena, CA 91103", "https://www.rosebowlstadium.com/"),
    "Roxy Theatre": ("West Hollywood", "9009 Sunset Blvd, West Hollywood, CA 90069", "https://www.theroxy.com/"),
    "Saban Theatre": ("Beverly Hills", "8440 Wilshire Blvd, Beverly Hills, CA 90211", "https://www.sabantheatre.org/"),
    "Sam First": ("Westchester", "6171 W Century Blvd, Los Angeles, CA 90045", "https://www.samfirstbar.com/"),
    "Shrine Auditorium": ("University Park", "665 W Jefferson Blvd, Los Angeles, CA 90007", "https://www.shrineauditorium.com/"),
    "Shrine Expo Hall": ("University Park", "665 W Jefferson Blvd, Los Angeles, CA 90007", "https://www.shrineauditorium.com/"),
    "Sid The Cat Auditorium": ("South Pasadena", "1022 El Centro St, South Pasadena, CA 91030", "https://sidthecat.com/"),
    "SoFi Stadium": ("Inglewood", "1001 S Stadium Dr, Inglewood, CA 90301", "https://www.sofistadium.com/"),
    "Teragram Ballroom": ("Westlake", "1234 W 7th St, Los Angeles, CA 90017", "https://www.teragramballroom.com/"),
    "Troubadour": ("West Hollywood", "9081 Santa Monica Blvd, West Hollywood, CA 90069", "https://www.troubadour.com/"),
    "UCB Theatre": ("Franklin Village", "5919 Franklin Ave, Los Angeles, CA 90028", "https://ucbcomedy.com/"),
    "UNIQLO Field at Dodger Stadium": ("Elysian Park", "1000 Vin Scully Ave, Los Angeles, CA 90012", "https://www.mlb.com/dodgers/ballpark"),
    "The United Theater on Broadway": ("Downtown", "929 S Broadway, Los Angeles, CA 90015", ""),
    "Vermont Hollywood": ("East Hollywood", "1020 N Vermont Ave, Los Angeles, CA 90029", "https://www.vermonthollywood.com/"),
    "Vibrato Grill Jazz": ("Bel Air", "2930 N Beverly Glen Cir, Los Angeles, CA 90077", "https://www.vibratogrilljazz.com/"),
    "The Viper Room": ("West Hollywood", "8852 Sunset Blvd, West Hollywood, CA 90069", "https://www.viperroom.com/"),
    "Walt Disney Concert Hall": ("Downtown", "111 S Grand Ave, Los Angeles, CA 90012", "https://www.laphil.com/"),
    "Westside Comedy Theater": ("Santa Monica", "1323-A 3rd St, Santa Monica, CA 90401", "https://westsidecomedy.com/"),
    "Whisky A Go Go": ("West Hollywood", "8901 Sunset Blvd, West Hollywood, CA 90069", "https://whiskyagogo.com/"),
    "Wilshire Ebell Theatre": ("Mid-Wilshire", "4401 W 8th St, Los Angeles, CA 90005", "https://www.ebellofla.org/"),
    "The Wiltern": ("Koreatown", "3790 Wilshire Blvd, Los Angeles, CA 90010", "https://www.thewiltern.com/"),
    "The World Stage": ("Leimert Park", "4321 Degnan Blvd, Los Angeles, CA 90008", "https://www.theworldstage.org/"),
    "YouTube Theater": ("Inglewood", "1011 S Stadium Dr, Inglewood, CA 90301", "https://www.youtubetheater.com/"),
    "Zebulon": ("Frogtown", "2478 Fletcher Dr, Los Angeles, CA 90039", "https://zebulon.la/"),
    # Further Out
    "Gaslamp Long Beach": ("Long Beach", "6251 E Pacific Coast Hwy, Long Beach, CA 90803", ""),
    "F&M Bank Amphitheater": ("Long Beach", "1051 Queens Hwy, Long Beach, CA 90802", ""),
    "Long Beach Arena": ("Long Beach", "300 E Ocean Blvd, Long Beach, CA 90802", "https://www.longbeachcc.com/"),
    "The Queen Mary": ("Long Beach", "1126 Queens Hwy, Long Beach, CA 90802", "https://queenmary.com/"),
    "Terrace Theater": ("Long Beach", "300 E Ocean Blvd, Long Beach, CA 90802", "https://www.longbeachcc.com/"),
}
TM_ALIASES = {              # Ticketmaster's spelling -> the name above
    "Academy Nightclub": "Academy LA", "Whisky A Go GO": "Whisky A Go Go", "Whisky a Go Go": "Whisky A Go Go", "Comedy Store": "The Comedy Store",
    "Hollywood Forever Cemetary": "Hollywood Forever", "Hollywood Forever Cemetery": "Hollywood Forever", "The Masonic Lodge at Hollywood Forever": "Masonic Lodge at Hollywood Forever",
    "Ace * Mission Studios": "Ace Mission Studios", "Queen Mary": "The Queen Mary", "Hollywood Improv (The Main Room)": "Hollywood Improv", "Greek Theatre": "Greek Theatre Los Angeles",
    "Orpheum Theatre": "Orpheum Theatre Los Angeles", "The Novo by Microsoft": "The Novo",
    "F&M Bank Amphitheater of Long Beach": "F&M Bank Amphitheater", "Long Beach Arena-Long Beach Convention and Entertainment Center": "Long Beach Arena",
    "Terrace Theater - Long Beach Convention and Entertainment Center": "Terrace Theater", "The Paramount": "The Paramount Boyle Heights",
}
ZIP_HOODS = {"90012": "Chinatown", "90013": "Downtown", "90014": "Downtown", "90015": "Downtown", "90021": "Downtown", "90017": "Westlake", "90026": "Echo Park", "90027": "Los Feliz",
             "90028": "Hollywood", "90038": "Hollywood", "90039": "Silver Lake", "90042": "Highland Park", "90033": "Boyle Heights", "90036": "Miracle Mile", "90046": "Hollywood",
             "90068": "Hollywood Hills", "90069": "West Hollywood", "90024": "Westwood", "90291": "Venice", "90007": "University Park", "90037": "Exposition Park"}   # for rooms not in VENUES
EXCLUDE_VENUE = _re.compile(r"(?i)^brea improv|hamburger mary|anaheim|^gil cates theater|^dirt dog compound")   # Orange County is its own place; the Geffen Playhouse is plays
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
        items.append(("The Comedy Store", _dt.date.fromisoformat(m.group(1)), a._clock(t.strftime("%I:%M %p")), _re.sub(r"(?i)\bpotluck\b", "Comedy Potluck", title), "https://thecomedystore.com" + link["href"],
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
        items.append(("UCB Theatre" if "FRANKLIN" in a._txt(c.select_one(".ucb-event-post-location")).upper() else "UCB Annex",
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
            items.append(("Redwood Bar", a._day(m.group(1), today), a._clock(m.group(2)), im["alt"], "https://theredwoodbar.com" + link["href"],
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


def parse_dynasty(text, today):
    a, items = _a(), []
    for h in a._soup(text).select("a[href^='/shows/']"):
        bits = [a._txt(x) for x in h.select(".cal-start-date")]
        tm = next((bits[i + 1] for i, x in enumerate(bits[:-1]) if x.startswith("Show")), "")
        t, im = h.select_one("h3"), h.select_one("img[src]")
        if t and bits:
            items.append(("Dynasty Typewriter", a._day(bits[0], today), a._clock(tm), a._txt(t), "https://calendar.dynastytypewriter.com" + h["href"], im["src"] if im else "", "", "", ""))
    return [r for r in _out(items, today, True) if not _re.search(r"(?i)\bscreening\b", r["title"])]


def parse_flappers(text, today):
    """Flappers, Burbank: a month table; the month is in its heading. The bar, patio and livestream nights stay out."""
    import datetime as _dt
    a, items = _a(), []
    page = a._soup(text)
    m = _re.search(r"(" + "|".join(_MONTHS) + r") (\d{4})", page.get_text(" ", strip=True))
    for td in page.select("td") if m else []:
        d = td.find("strong", recursive=False)
        for b in td.select("form") if d else []:
            btn, eid = b.select_one("button[data-type]"), b.select_one("input[name=event_id]")
            tm = _re.search(r"(\d{1,2}(?::\d\d)?\s*[AP]M)\s*$", a._txt(btn)) if btn else None
            if tm and btn["data-type"] in ("mainroom", "yoohoo"):
                items.append(("Flappers Comedy Club", _dt.date(int(m.group(2)), _MONTHS.index(m.group(1)) + 1, int(a._txt(d))), a._clock(tm.group(1)), a._txt(btn.find("b")),
                              "https://www.flapperscomedy.com/site/shows.php?event_id=" + (eid["value"] if eid else ""), "", "", "", ""))
    return _out(items, today, True)


_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def _month_pairs(n, today=None):
    import datetime as _dt
    d = today or _dt.date.today()
    return [((d.month - 1 + i) % 12 + 1, (d.year * 12 + d.month - 1 + i) // 12) for i in range(n)]


def parse_haha(text, today):
    """HaHa, North Hollywood: the page's own data has the name and day; the card beside it has the hour."""
    import json as _json
    a, items = _a(), []
    hours = {}
    page = a._soup(text)
    for link in page.select("a[href*='tixr.com/e/']"):
        box = link
        for _ in range(8):
            box = box.parent or box
            tm = _re.search(r"\b(\d{1,2}:\d\d\s*[ap]m)\b", a._txt(box))
            if tm:
                hours.setdefault(link["href"], tm.group(1))
                break
    for x in page.select('script[type="application/ld+json"]'):
        try:
            e = _json.loads(x.string or "", strict=False)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("@type") == "Event":
            url = (e.get("offers") or {}).get("url") or ""
            items.append(("HaHa Comedy Club", a._day(e.get("startDate") or "", today), a._clock(hours.get(url, "")), " ".join(_html.unescape(e.get("name") or "").split()),
                          url or "https://hahacomedyclub.com/calendar", e.get("image") or "", "", "", url))
    return _out(items, today, True)


def parse_mint(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".listings-block-list__listing"):
        link, im, when = c.select_one("a.listing__titleLink[href]"), c.select_one(".listing__image img[src]"), a._txt(c.select_one(".listingDateTime"))
        m, price, tix = _re.search(r"([A-Z][a-z]{2} \d{1,2})\s*\|\s*(.*)$", when), _re.search(r"\$\d+(?:\.\d\d)?", a._txt(c.select_one(".ticketsFromPrice"))), c.select_one("a[href*='dice.fm']")
        if link and m:
            items.append(("The Mint", a._day(m.group(1), today), a._clock(m.group(2)), a._txt(link), link["href"], im["src"] if im else "", "", price.group(0) if price else "", tix["href"] if tix else ""))
    return _out(items, today)


def parse_mccabes(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".event_content"):
        link, bg = c.select_one(".fooevents-shortcode-title a[href]"), c.select_one("[style*=background-image]")
        m = _re.search(r"([A-Z][a-z]{2} \d{1,2}) (\d{4})\s*\|\s*(\S+)", a._txt(c.select_one(".fooevents-shortcode-date")))
        pic = _re.search(r"url\(([^)]+)\)", bg["style"]) if bg else None
        if link and m:
            title = _re.sub(r"\s*\((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day Show\)$", "", a._txt(link))
            items.append(("McCabe's Guitar Shop", a._day(f"{m.group(1)}, {m.group(2)}", today), a._clock(m.group(3)), title, link["href"], pic.group(1).strip("'\"") if pic else "", "", "", ""))
    return _out(items, today)


def parse_samfirst(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("li[data-hook=side-by-side-item], li[data-hook=event-list-item]"):
        link, when, im = c.select_one("a[data-hook=title][href], [data-hook=ev-list-item-title] a[href]"), c.select_one("[data-hook=ev-short-date], [data-hook=short-date]"), c.select_one("img[src]")
        m = _re.search(r"([A-Z][a-z]{2} \d{1,2})", a._txt(when)) if when else None
        if link and m:
            pic = _re.sub(r"/v1/fill/.*$", "", im["src"]) if im else ""
            items.append(("Sam First", a._day(m.group(1), today), "", a._txt(link), link["href"], pic, "", "", ""))
    return _out(items, today)


def parse_troubadour(text, today):
    a, items = _a(), []
    for c in a._soup(text).select(".eventItem"):
        link, im, tix, sup = c.select_one("h3.title a[href]"), c.select_one(".thumb img[src]"), c.select_one("a.tickets[href]"), a._txt(c.select_one(".tagline"))
        m = _re.search(r"([A-Z][a-z]{2} \d{1,2})", a._txt(c.select_one(".date")))
        if link and m:
            items.append(("Troubadour", a._day(m.group(1), today), "", a._txt(link) + (f" (w/ {sup})" if sup and len(sup) < 90 else ""), link["href"], im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _out(items, today)


_ROAD = _re.compile(r"(?:Sun|Mon|Tues|Wednes|Thurs|Fri|Satur)day, ([A-Z][a-z]+ \d{1,2})(?:st|nd|rd|th)(?: - (\d{1,2}(?::\d\d)?\s*[AP]M))?$")


_ROAD_BLANK = _re.compile(r"(?i)/(hold|closed|[^/]*temp)\.\w+$")   # stand-ins for a night with no poster yet


def parse_roadhouse(text, today):
    """Permanent Records Roadhouse types its list: a day and hour, the acts one a line, a price, "Buy tickets!". A line whose
    weekday and date disagree is left out: nobody can tell which one is right."""
    a, items, day, tm, acts, price, pic = _a(), [], None, "", [], "", ""

    def done():
        if day and acts and not _re.search(r"(?i)details coming soon|closed for|trivia|karaoke|store open", " ".join(acts)):
            items.append(("Permanent Records Roadhouse", day, a._clock(tm), ", ".join(acts[:6]), "http://roadhouse.permanentrecordsla.com/", pic, "", price, ""))
    page = a._soup(text)
    for x in page(["script", "style"]):
        x.decompose()
    for im in page.select("tr img[src]"):   # each night's row opens with its poster
        im.insert_before(f"\n[pic] {im['src']}\n")
    for line in page.get_text("\n", strip=True).split("\n"):
        line = _re.sub(r"[\u200b\s]+", " ", line).strip()
        if line.startswith("[pic] "):
            done()
            day, acts, price = None, [], ""
            pic = "" if _ROAD_BLANK.search(line) else "http://roadhouse.permanentrecordsla.com/" + line[6:].replace(" ", "%20")
            continue
        m = _ROAD.match(line)
        if m:
            done()
            day, tm, acts, price = a._day(m.group(1), today), m.group(2) or "", [], ""
            if day and not line.startswith(day.strftime("%A")):
                day = None
        elif day:
            if _re.match(r"(?i)buy tickets|rsvp|free$|\$", line):
                price = price or (_re.search(r"\$\d+", line) or [""])[0]
                if _re.match(r"(?i)buy tickets|rsvp", line):
                    done()
                    day = None
            elif not price and len(line) < 80:
                acts.append(line.rstrip(":"))
    done()
    return _out(items, today)


def parse_chateau(text, today):
    """The Comedy Chateau, North Hollywood: the month comes as data inside the page's scripts. The line-up is in its notes."""
    import datetime as _dt
    a, items = _a(), []
    t = text.replace('\\"', '"').replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&").replace("\\\\", "\\")
    for m in _re.finditer(r'"venue":"Comedy Chateau","ticket_link":"([^"]*)".{0,200}?"datetime":"([\dT:-]{19})".{0,60}?"metadata_text":(?:null|"(.*?)"),"vip_ticket_link".{0,120}?"title":"([^"]+)","tixologi_event_id":"[^"]*","poster_img":(?:null|"([^"]*)")', t):
        when = _dt.datetime.fromisoformat(m.group(2))
        who = _re.search(r"HEADLINER:\s*([^<]{3,60})<", m.group(3) or "")
        items.append(("The Comedy Chateau", when.date(), a._clock(when.strftime("%I:%M %p")), m.group(4) + (f" (w/ {who.group(1).strip()})" if who else ""),
                      m.group(1) or "https://www.thecomedychateau.com/calendar", m.group(5) or "", "", "", m.group(1)))
    return _out(items, today, True)


def parse_harvelles(text, today):
    """Harvelle's, Santa Monica (SeatEngine): every night in the page's own data, its time in UTC."""
    import datetime as _dt
    import json as _json
    from zoneinfo import ZoneInfo
    a, items = _a(), []
    for x in a._soup(text).select('script[type="application/ld+json"]'):
        try:
            got = _json.loads(x.string or "", strict=False)
        except ValueError:
            continue
        for e in (got.get("Events") or []) if isinstance(got, dict) else []:
            t = _dt.datetime.fromisoformat(e["startDate"].replace("Z", "+00:00")).astimezone(ZoneInfo(TZ))
            items.append(("Harvelle's", t.date(), a._clock(t.strftime("%I:%M %p")), _html.unescape(e.get("name") or "").strip(), e.get("url") or "https://santamonica.harvelles.com/events",
                          e.get("image") or "", "21+", "", ""))
    return [r for r in _out(items, today) if not _re.search(r"(?i)burlesque|\btease\b|toledo show", r["title"])]


def parse_elysian(text, today):
    import datetime as _dt
    a, items = _a(), []
    for sec in a._soup(text).select("section.month[data-month]"):
        y, mon = map(int, sec["data-month"].split("-"))
        for cell in sec.select(".cell--has"):
            for e in cell.select("a.ev[href]"):
                title = _re.sub(r"(?i)^\W*sold out\W*", "", a._txt(e.select_one(".ev__title")))
                items.append(("The Elysian", _dt.date(y, mon, int(a._txt(cell.select_one(".cell__num")))), a._clock(a._txt(e.select_one(".ev__time"))), title, e["href"], "", "", "", ""))
    return _out(items, today, True)


def parse_golddiggers(text, today):
    a, items = _a(), []
    for c in a._soup(text).select("article.ev"):
        link, im, meta = c.select_one(".ev-title a[href]"), c.select_one(".ev-img img[src]"), " ".join(a._txt(x) for x in c.select(".ev-meta"))
        d, tm, price = _re.search(r"[A-Z][a-z]{2} \d{1,2}$", a._txt(c.select_one(".ev-date"))), _re.search(r"Show (\S+m)", meta), _re.search(r"\$\d+(?:\.\d\d)?|FREE", meta)
        if link and d:
            items.append(("Gold-Diggers", a._day(d.group(0), today), a._clock(tm.group(1)) if tm else "", a._txt(link), link["href"].split("?")[0], im["src"] if im else "",
                          "21+" if "21+" in meta else "", (price.group(0).replace("FREE", "Free")) if price else "", link["href"].split("?")[0]))
    return _out(items, today)


def parse_redwood_month(text, today):
    """Redwood Bar's month page: every bill by its full name (the picture's), no hours. tidy() joins it to the home page's, which has them."""
    import datetime as _dt
    a, items = _a(), []
    page = a._soup(text)
    m = _re.search(r"(" + "|".join(_MONTHS) + r") (\d{4})", page.get_text(" ", strip=True))
    for c in page.select(".cal-cell") if m else []:
        n = a._txt(c.select_one(".cal-daynum"))
        for link in c.select("a[href^='/shows/']") if n else []:
            im = link.select_one("img[alt]")
            if im:
                items.append(("Redwood Bar", _dt.date(int(m.group(2)), _MONTHS.index(m.group(1)) + 1, int(n)), "", im["alt"], "https://theredwoodbar.com" + link["href"], "https://theredwoodbar.com" + im["src"].split("?")[0], "", "", ""))
    return _out(items, today)


_STAGE = _re.compile(r"(?i)workshop|art of |drum circle|rhythms and beats")   # lessons, not shows


def dice(room, names):
    """DICE's widget on a room's own page writes each show as data: one script a show, its time in UTC."""
    def read(text, today):
        import datetime as _dt
        import json as _json
        from zoneinfo import ZoneInfo
        a, items = _a(), []
        for x in a._soup(text).select('script[type="application/ld+json"]'):
            try:
                got = _json.loads(x.string or "", strict=False)
            except ValueError:
                continue
            for e in got if isinstance(got, list) else [got]:
                if not isinstance(e, dict) or "dice.fm" not in (e.get("url") or "") or not e.get("startDate"):
                    continue
                if not _re.search(names, (e.get("location") or {}).get("name") or "", _re.I) or "ancel" in (e.get("eventStatus") or ""):
                    continue
                name = " ".join(_html.unescape(e.get("name") or "").split())
                if _re.search(r"(?i)meet (?:&|and|n) greet", name):
                    continue
                t = _dt.datetime.fromisoformat(e["startDate"].replace("Z", "+00:00")).astimezone(ZoneInfo(TZ))
                offers = e.get("offers") or []
                low = min((o.get("price") or 0 for o in offers if isinstance(o, dict)), default=0) if isinstance(offers, list) else 0
                img = e.get("image") or ""
                items.append((room, t.date(), a._clock(t.strftime("%I:%M %p")) if t.hour or t.minute else "", name, e["url"], img if isinstance(img, str) else (img or [""])[0],
                              a._sv()._norm_age((e.get("description") or "")[-300:]), f"${low:.2f}" if low else "", e["url"]))
        return _out(items, today)
    return read


def _sid(text, today):
    """The Auditorium's own shows. Most early evenings are its bar with a DJ, which isn't a show."""
    return [r for r in dice("Sid The Cat Auditorium", "sid the cat")(text, today) if not (_re.search(r"\bDJ\b", r["title"]) and r["time"] == "5:00 PM")]


def parse_crow(text, today):
    """The Crow, Santa Monica: its Eventbrite page lists the shows as data, at the local hour."""
    import datetime as _dt
    import json as _json
    a, items = _a(), []

    def walk(x):
        if isinstance(x, dict):
            if x.get("startDate") and "eventbrite.com/e/" in (x.get("url") or "") and "Event" in str(x.get("@type")):
                when = _dt.datetime.fromisoformat(x["startDate"][:19])
                img = x.get("image") or ""
                items.append(("The Crow", when.date(), a._clock(when.strftime("%I:%M %p")) if "T" in x["startDate"] else "", _html.unescape(x.get("name") or "").strip(), x["url"],
                              img if isinstance(img, str) else "", "", "", x["url"]))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for x in a._soup(text).select('script[type="application/ld+json"]'):
        try:
            walk(_json.loads(x.string or "", strict=False))
        except ValueError:
            continue
    return _out(items, today, True)


def _next_months(url, n, fmt="{y}-{m:02d}"):
    return [url + fmt.format(y=y, m=m) for m, y in _month_pairs(n)]


def _d():
    import city_denver
    return city_denver


def _b():
    import city_bayarea
    return city_bayarea


def _stage(text, today):
    return [r for r in _b().tockify("The World Stage", "the.world.stage", "https://www.theworldstage.org/")(text, today) if not _STAGE.search(r["title"])]


def _ice(text, today):
    rows = _b().tockify("The Ice House", "theicehouse", "https://icehousecomedy.com/")(text, today)
    for r in rows:
        r["contentType"] = "comedy"
    return [r for r in rows if not _SKIP.search(r["title"])]


def _tock_url(cal):
    import time as _time
    return [f"https://tockify.com/api/ngevent?max=200&calname={cal}&startms={int(_time.time()) // 86400 * 86400 * 1000}"]


_MORE = {"settle_s": 4, "click_next": "button.dice_load-more", "times": 5}   # DICE lists 24 shows, then a "Load more" button


SOURCES = [
    {"name": "The Comedy Store (calendar)", "parser": parse_comedystore, "urls": _next_months("https://thecomedystore.com/calendar/by-month/", 2)},
    {"name": "Laugh Factory (calendar)", "parser": parse_laughfactory, "urls": ["https://www.laughfactory.com/hollywood"]},
    {"name": "UCB Theatre (calendar)", "parser": parse_ucb, "urls": ["https://ucbcomedy.com/shows/los-angeles/"]},
    {"name": "Dynasty Typewriter (calendar)", "parser": parse_dynasty, "urls": ["https://calendar.dynastytypewriter.com/"]},
    {"name": "Flappers (calendar)", "parser": parse_flappers, "urls": _next_months("https://www.flapperscomedy.com/site/calendar_test_2025.php?", 2, "month={m}&year={y}")},
    {"name": "HaHa Comedy Club (calendar)", "parser": parse_haha, "urls": ["https://hahacomedyclub.com/calendar"]},
    {"name": "The Ice House (Tockify)", "parser": _ice, "urls": _tock_url("theicehouse")},
    {"name": "The Elysian (calendar)", "parser": parse_elysian, "urls": ["https://calendar.elysiantheater.com/calendar/"]},
    {"name": "The Comedy Chateau (calendar)", "parser": parse_chateau, "urls": ["https://www.thecomedychateau.com/calendar"]},
    {"name": "The Crow (Eventbrite)", "parser": parse_crow, "urls": ["https://www.eventbrite.com/cc/live-at-the-crow-4859420"], "may_be_empty": True},
    {"name": "Westside Comedy Theater (calendar)", "parser": parse_westside, "urls": ["https://westsidecomedy.com/tickets/"]},
    {"name": "Lodge Room (calendar)", "parser": parse_lodgeroom, "urls": ["https://www.lodgeroomhlp.com/"]},
    {"name": "Zebulon (DICE)", "parser": dice("Zebulon", "zebulon"), "browser": _MORE, "urls": ["https://zebulon.la/"]},
    {"name": "Sid The Cat Auditorium (DICE)", "parser": _sid, "browser": _MORE, "urls": ["https://www.sidthecat.com/"]},
    {"name": "Gold-Diggers (calendar)", "parser": parse_golddiggers, "urls": ["https://events.gold-diggers.com/"]},
    {"name": "Permanent Records Roadhouse (calendar)", "parser": parse_roadhouse, "urls": ["http://roadhouse.permanentrecordsla.com/"]},
    {"name": "The Mint (calendar)", "parser": parse_mint, "browser": {"settle_s": 6}, "urls": ["https://themintla.com/events/"]},
    {"name": "McCabe's Guitar Shop (calendar)", "parser": parse_mccabes, "urls": ["https://www.mccabes.com/concerts-landing/"]},
    {"name": "Sam First (calendar)", "parser": lambda t, d: _d().timed(parse_samfirst, r"\b[A-Z][a-z]{2} \d\d, \d{4}, (\d{1,2}:\d\d [AP]M)")(t, d), "urls": ["https://www.samfirstbar.com/upcoming-shows"]},
    {"name": "Vibrato Grill Jazz (calendar)", "parser": readers.squarespace("Vibrato Grill Jazz", "https://www.vibratogrilljazz.com/music"), "urls": ["https://www.vibratogrilljazz.com/music?format=json"]},
    {"name": "The World Stage (Tockify)", "parser": _stage, "urls": _tock_url("the.world.stage")},
    {"name": "Harvelle's (calendar)", "parser": parse_harvelles, "urls": ["https://santamonica.harvelles.com/events"]},
    {"name": "Redwood Bar (calendar)", "parser": parse_redwood, "urls": ["https://www.theredwoodbar.com/"]},
    {"name": "Redwood Bar (month)", "parser": parse_redwood_month, "urls": ["https://theredwoodbar.com/calendar"]},
    {"name": "1720 (RHP)", "parser": lambda t, d: [r for r in readers.rhp("1720", "1720")(t, d) if r["date"] >= d.isoformat()], "urls": ["https://1720.la/events/"]},
    {"name": "The Bellwether (calendar)", "parser": parse_bellwether, "urls": ["https://thebellwetherla.com/"]},
    {"name": "Whisky A Go Go (TicketWeb)", "parser": _tw("Whisky A Go Go"), "urls": ["https://whiskyagogo.com/", "https://whiskyagogo.com/page/2/", "https://whiskyagogo.com/page/3/"]},
    {"name": "Catch One (DICE)", "parser": dice("Catch One", "."), "browser": _MORE, "urls": ["https://www.catch.one/events"]},
    {"name": "The Paramount Boyle Heights (DICE)", "parser": dice("The Paramount Boyle Heights", "paramount"), "browser": _MORE, "urls": ["https://www.paramountla.com/events/"], "may_be_empty": True},
    {"name": "The Goldfish (DICE)", "parser": dice("The Goldfish", "goldfish"), "browser": _MORE, "urls": ["https://www.thegoldfishla.com/events"], "may_be_empty": True},
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# losangeles/captures/, and `python3 new_city.py readers losangeles` says which reader fits.
CAPTURE = [
]


_EXTRA = _re.compile(r"(?i)\bballet\b|\bthe musical\b|nutcracker|meet (?:&|and) greet|\bparking\b|suites?$|club (?:level )?seating|vip (?:upgrade|package)|monster jam|wwe\b|wrestling|dancing with the stars|livestream bundle|\blakers\b|\bclippers\b|\bkings vs")


def tidy(rows):
    """What isn't a music or comedy show out, then Austin's rule: one show listed by two sources joined."""
    for r in rows:   # Ticketmaster sometimes sends an apostrophe as ???
        r["title"] = _re.sub(r"\?{3,}(?=\s|$)", "", r.get("title") or "").strip() or r.get("title")
    return _a().tidy([r for r in rows if not _EXTRA.search(r.get("title") or "")])
