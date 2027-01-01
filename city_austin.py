"""Austin: the city file for build_city.py (private build -- Dec 29 2026).

Nick picked "Build Austin privately" on Dec 29 2026. Lives on the
austin-private branch only: nothing on rainorshows.com or in the app reads
it, and the pages it writes are noindex (LISTED False). See city_seattle.py
for what each name means; TZ is new here because Austin is on Central time
(build_city.set_clock).

Room addresses: austin.showlists.net's venue list, Dec 29 2026. A room with
no address here takes Ticketmaster's.
"""
import re as _re

KEY = "austin"
LABEL = "Austin"
TZ = "America/Chicago"
BASE = "/austin"
REGION = "TX"
LISTED = True           # open to search engines
VIVID_ZIPS = ("786", "787")
VIVID_ALIASES = {           # the catalog's spellings, from the build log's "Vivid venues we don't carry" (Dec 31 2026)
    "Austin City Limits Live at The Moody Theater": "ACL Live at the Moody Theater",
    "3TEN Austin City Limits Live": "3TEN ACL Live",
    "Moody Center ATX": "Moody Center",
    "Antone's - Austin": "Antone's Nightclub",
    "Creek and Cave": "The Creek and the Cave",
    "Stubbs BarBQ": "Stubb's",
    "Mohawk - Outdoor": "Mohawk",
    "Moonline ATX": "Moonline",
    "HEB Center at Cedar Park": "H-E-B Center at Cedar Park",
    "Long Center for the Performing Arts - Dell Hall": "Michael & Susan Dell Hall",
    "State Theatre Austin": "State Theatre",
    "Stateside at the Paramount Theatre Austin": "State Theatre",
    "Mohawk - Indoor": "Mohawk",
}
PICK_ROOMS = {
    "Moody Center", "ACL Live at the Moody Theater", "Moody Amphitheater", "Stubb's", "Emo's", "Mohawk",
    "Antone's Nightclub", "Radio/East", "Scoot Inn", "Paramount Theatre", "The Far Out Lounge", "Continental Club",
    "3TEN ACL Live", "Germania Insurance Amphitheater", "United Heritage Hall",
}
# TONIGHT posts: rooms by size, biggest first (the picks weigh room and fans together; comedy only in the first row).
TONIGHT_ROOMS = [
    ["Moody Center", "Germania Insurance Amphitheater", "Moody Amphitheater", "ACL Live at the Moody Theater", "Paramount Theatre"],
    ["Stubb's", "Emo's", "Radio/East", "Scoot Inn", "The Far Out Lounge", "United Heritage Hall"],
    ["Mohawk", "Antone's Nightclub", "3TEN ACL Live", "Continental Club", "The Parish", "Come and Take It Live"],
    ["C-Boy's Heart & Soul", "Saxon Pub", "Hotel Vegas", "Sagebrush", "Elephant Room", "Broken Spoke", "Cactus Cafe", "Hole in the Wall"],
]
TONIGHT_COLORS = ((168, 74, 8), (74, 44, 26))   # Austin: a burnt orange ticket on deep brown (Nick, Dec 31 2026)
TONIGHT_ACCENT = (255, 207, 143)
CENTER = "30.2672,-97.7431"      # downtown Austin
MIN_SHOWS = 1200                 # the feed canary's floor: about half a normal night's 2,429
RADIUS = 25                      # Round Rock, Cedar Park, Buda; stops short of San Marcos and New Braunfels

# name -> (neighborhood, address, home page)
VENUES = {
    "Moody Center": ("UT Campus", "2001 Robert Dedman Dr, Austin, TX 78712", "https://www.moodycenteratx.com/"),
    "ACL Live at the Moody Theater": ("Downtown", "310 Willie Nelson Blvd, Austin, TX 78701", "https://www.acllive.com/"),
    "3TEN ACL Live": ("Downtown", "310 Willie Nelson Blvd, Austin, TX 78701", "https://www.acllive.com/"),
    "Moody Amphitheater": ("Downtown", "1111 Red River St, Austin, TX 78701", "https://www.moodyamphitheater.com/"),
    "State Theatre": ("Downtown", "719 Congress Ave, Austin, TX 78701", "https://www.austintheatre.org/"),
    "Paramount Theatre": ("Downtown", "713 Congress Ave, Austin, TX 78701", "https://www.austintheatre.org/"),
    "Stubb's": ("Red River", "801 Red River St, Austin, TX 78701", "https://www.stubbsaustin.com/"),
    "Mohawk": ("Red River", "912 Red River St, Austin, TX 78701", "https://mohawkaustin.com/"),
    "Elysium": ("Red River", "705 Red River St, Austin, TX 78701", ""),
    "Cheer Up Charlies": ("Red River", "900 Red River St, Austin, TX 78701", ""),
    "Barbarella": ("Red River", "615 Red River St, Austin, TX 78701", ""),
    "Swan Dive": ("Red River", "615 Red River St, Austin, TX 78701", ""),
    "Radio Rosewood": ("East Austin", "1115 E 11th St, Austin, TX 78702", "https://radiocoffeeandbeer.com/"),
    "The 13th Floor": ("Red River", "711 Red River St, Austin, TX 78701", "https://www.the13thflooraustin.com/"),
    "Chess Club": ("Red River", "617 Red River St, Austin, TX 78701", "https://www.chessclubaustin.com/"),
    "Antone's Nightclub": ("Downtown", "305 E 5th St, Austin, TX 78701", "https://antonesnightclub.com/"),
    "Elephant Room": ("Downtown", "315 Congress Ave, Austin, TX 78701", "https://www.elephantroom.com/"),
    "Parker Jazz Club": ("Downtown", "117 W 4th St, Austin, TX 78701", "https://www.parkerjazzclub.com/"),
    "Flamingo Cantina": ("Downtown", "515 E 6th St, Austin, TX 78701", "https://www.flamingocantina.com/"),
    "Kingdom": ("Downtown", "505 E 7th St, Austin, TX 78701", "https://www.kingdomnightclub.com/"),
    "Waterloo Records": ("Clarksville", "1105 N Lamar Blvd, Austin, TX 78703", "https://waterloorecords.com/"),
    "Continental Club": ("South Congress", "1315 S Congress Ave, Austin, TX 78704", "https://continentalclub.com/austin"),
    "Continental Club Gallery": ("South Congress", "1315 S Congress Ave, Austin, TX 78704", "https://continentalclub.com/austin"),
    "C-Boy's Heart & Soul": ("South Congress", "2008 S Congress Ave, Austin, TX 78704", "https://www.cboys.com/"),
    "Guero's Oak Garden": ("South Congress", "1412 S Congress Ave, Austin, TX 78704", "https://www.gueros.com/"),
    "Saxon Pub": ("South Lamar", "1320 S Lamar Blvd, Austin, TX 78704", "https://thesaxonpub.com/"),
    "Carousel Lounge": ("Windsor Park", "1110 E 52nd St, Austin, TX 78752", "https://carousellounge.com/"),
    "Evangeline Cafe": ("South Austin", "8106 Brodie Ln, Austin, TX 78745", "https://www.evangelinecafe.com/"),
    "Pershing Hall": ("East Austin", "2415 E 5th St, Austin, TX 78702", "https://thepershing.com/"),
    "Cactus Cafe": ("UT Campus", "2247 Guadalupe St, Austin, TX 78712", "https://cactuscafe.org/"),
    "Vulcan Gas Company": ("Downtown", "418 E 6th St, Austin, TX 78701", "https://www.vulcanatx.com/"),
    "Donn's Depot": ("Clarksville", "1600 W 5th St, Austin, TX 78703", "https://donnsdepot.com/"),
    "Still Austin Whiskey": ("South Austin", "4211 Willow Springs Rd, Austin, TX 78745", "https://www.stillaustin.com/"),
    "Jester King Brewery": ("Hill Country", "13187 Fitzhugh Rd, Austin, TX 78736", "https://jesterkingbrewery.com/"),
    "Meanwhile Brewing": ("Southeast Austin", "3901 Promontory Point Dr, Austin, TX 78744", "https://www.meanwhilebeer.com/"),
    "Kick Butt Coffee": ("Airport Blvd", "5775 Airport Blvd, Austin, TX 78752", "https://kickbuttcoffee.com/"),
    "The Hideout Theatre": ("North Austin", "5555 N Lamar Blvd B103, Austin, TX 78751", "https://www.hideouttheatre.com/"),
    "Banger's": ("Rainey Street", "79 Rainey St, Austin, TX 78701", "https://www.bangersaustin.com/pages/event-calendar"),
    "The ABGB": ("South Austin", "1305 W Oltorf St, Austin, TX 78704", "https://theabgb.com/"),
    "Copper Shot Distillery": ("Bastrop", "809 Main St, Bastrop, TX 78602", "https://coppershotdistillery.com/"),
    "Infamous Brewing": ("Hudson Bend", "4602 Weletka Dr, Austin, TX 78734", "https://infamousbrewing.com/"),
    "Hudson's on Mercer": ("Dripping Springs", "381 Mercer St, Dripping Springs, TX 78620", "https://hudsonsonmercer.com/"),
    "Batch": ("East Austin", "3220 Manor Rd, Austin, TX 78723", "https://www.batchatx.com/"),
    "Mayfair": ("Downtown", "501 W 6th St, Austin, TX 78701", "https://www.mayfairaustin.com/"),
    "San Jac Saloon": ("Downtown", "300 E 6th St, Austin, TX 78701", "https://www.sanjacsaloon.com/"),
    "The Velveeta Room": ("Downtown", "521 E 6th St, Austin, TX 78701", "https://www.thevelveetaroom.com/"),
    "Monks Jazz Club": ("South Austin", "310 E St Elmo Rd, Austin, TX 78745", "https://www.monksjazz.com/"),
    "Broken Spoke": ("South Lamar", "3201 S Lamar Blvd, Austin, TX 78704", "https://www.brokenspokeaustintx.net/"),
    "Hole in the Wall": ("UT Campus", "2538 Guadalupe St, Austin, TX 78705", "https://www.holeinthewallaustin.com/"),
    "Hotel Vegas": ("East Austin", "1502 E 6th St, Austin, TX 78702", "https://www.texashotelvegas.com/"),
    "The White Horse": ("East Austin", "500 Comal St, Austin, TX 78702", "https://www.thewhitehorseaustin.com/"),
    "Scoot Inn": ("East Austin", "1308 E 4th St, Austin, TX 78702", "https://www.scootinnaustin.com/"),
    "Sahara Lounge": ("East Austin", "1413 Webberville Rd, Austin, TX 78721", "https://www.saharalounge.com/"),
    "Radio/East": ("Montopolis", "3504 Montopolis Dr, Austin, TX 78744", "https://www.radioeastaustin.com/"),
    "Radio Coffee & Beer": ("South Austin", "4204 Menchaca Rd, Austin, TX 78704", "https://www.radiocoffeeandbeer.com/"),
    "Sam's Town Point": ("South Austin", "2115 Allred Dr, Austin, TX 78748", "https://www.samstownpointatx.com/"),
    "Sagebrush": ("South Austin", "5500 S Congress Ave, Austin, TX 78745", "https://sagebrushaustin.com/"),
    "The Far Out Lounge": ("South Austin", "8504 S Congress Ave, Austin, TX 78745", "https://www.thefaroutaustin.com/"),
    "29th Street Ballroom": ("UT Campus", "2906 Fruth St, Austin, TX 78705", "https://www.resoundpresents.com/"),
    "Emo's": ("Riverside", "2015 E Riverside Dr, Austin, TX 78741", "https://www.emosaustin.com/"),
    "United Heritage Hall": ("Riverside", "1900 Crossing Pl, Austin, TX 78741", "https://www.unitedheritagehall.com/"),
    "Come and Take It Live": ("Riverside", "2015 E Riverside Dr, Austin, TX 78741", "https://comeandtakeitproductions.com/"),
    "Germania Insurance Amphitheater": ("Del Valle", "9201 Circuit of the Americas Blvd, Del Valle, TX 78617", "https://www.germaniaamp.com/"),
    "Little Longhorn Saloon": ("North Austin", "5434 Burnet Rd, Austin, TX 78756", "https://www.thelittlelonghornsaloon.com/"),
    "Cap City Comedy Club": ("North Austin", "8120 Research Blvd #100, Austin, TX 78758", "https://www.capcitycomedy.com/"),
    "The Creek and the Cave": ("Downtown", "611 E 7th St, Austin, TX 78701", "https://creekandcave.com/"),
    "Comedy Mothership": ("Downtown", "320 E 6th St, Austin, TX 78701", "https://comedymothership.com/"),
    "East Austin Comedy Club": ("East Austin", "2505 E 6th St Suite D, Austin, TX 78702", "https://eastaustincomedy.com/"),
    "Sunset Strip Comedy Club": ("Downtown", "214 E 6th St Unit C, Austin, TX 78701", "https://www.sunsetstripatx.com/events"),
    "ColdTowne Theater": ("East Austin", "1700 E 2nd St, Austin, TX 78702", "https://coldtownetheater.com/live-shows/"),
    "Fallout Theater": ("Downtown", "616 Lavaca St, Austin, TX 78701", "https://falloutcomedy.com/comedy-shows/"),
    "Esther's Follies": ("Downtown", "525 E 6th St, Austin, TX 78701", "https://www.esthersfollies.com/"),
    "ComedySportz Austin": ("Round Rock", "1400 E Old Settlers Blvd #116, Round Rock, TX 78664", "https://www.comedysportzaustin.com/upcoming-shows"),
    "The Green Room": ("North Austin", "13201 Pond Springs Rd #105A, Austin, TX 78729", "https://www.thegreenroom-austin.com/tickets"),
    "Gnar Bar": ("Downtown", "219 E 6th St, Austin, TX 78701", "https://www.gnarbaratx.com/pages/events"),
    "Don't Tell Comedy": ("Pop-up rooms", "", "https://www.donttellcomedy.com/cities/austin/"),
}

# Ticketmaster's spellings (and Showlist's / the promoter's) -> the names above.
TM_ALIASES = {
    "Majestic Theatre San Antonio": "Majestic Theatre", "Aztec Theater": "Aztec Theatre", "The Aztec Theatre": "Aztec Theatre",
    "Austin City Limits Live at The Moody Theater": "ACL Live at the Moody Theater",
    "ACL Live at The Moody Theater": "ACL Live at the Moody Theater",
    "Moody Center ATX": "Moody Center",
    "3TEN Austin City Limits Live": "3TEN ACL Live",
    "3TEN at ACL Live": "3TEN ACL Live",
    "3TEN ACL LIVE": "3TEN ACL Live",
    "Moody Amphitheater at Waterloo Park": "Moody Amphitheater",
    "Stubb's Waller Creek Amphitheater": "Stubb's",
    "Stubbs Waller Creek Amphitheater": "Stubb's",
    "Stubb's Bar-B-Q": "Stubb's",
    "Stubb's Indoors": "Stubb's",
    "Stubbs BBQ": "Stubb's",
    "Emos": "Emo's",
    "Emo's Austin": "Emo's",
    "Antone's": "Antone's Nightclub",
    "The Mohawk": "Mohawk", "Mohawk - Outdoor": "Mohawk", "Mohawk Outdoor": "Mohawk", "Mohawk (Outdoor)": "Mohawk",
    "Mohawk - Indoor": "Mohawk", "Mohawk Indoor": "Mohawk", "Mohawk (Indoor)": "Mohawk", "Mohawk Austin": "Mohawk",
    "RADIO/EAST": "Radio/East", "Radio East": "Radio/East",
    "Historic Scoot Inn": "Scoot Inn", "The Scoot Inn": "Scoot Inn",
    "The Far Out Lounge & Stage": "The Far Out Lounge", "The Far Out Lounge and Stage": "The Far Out Lounge",
    "Far Out Lounge": "The Far Out Lounge",
    "Darrell K Royal Texas Memorial Stadium": "Darrell K Royal Stadium",
    "Darrell K Royal - Memorial Stadium": "Darrell K Royal Stadium",
    "13th Floor": "The 13th Floor",
    "Kingdom Nightclub": "Kingdom",
    "White Horse": "The White Horse",
    "Hole In The Wall": "Hole in the Wall",
    "The Saxon Pub": "Saxon Pub",
    "The Continental Club": "Continental Club",
    "Stateside Theatre": "State Theatre", "Stateside at the Paramount": "State Theatre", "State Theatre Austin": "State Theatre",
    "Stateside at the Paramount Theatre Austin": "State Theatre", "Stateside at the Paramount Theatre": "State Theatre",
    "Paramount Theatre Austin": "Paramount Theatre", "Paramount Theater": "Paramount Theatre",
    "Paramount Theatre-Austin": "Paramount Theatre",
    "Creek and the Cave": "The Creek and the Cave", "The Creek & The Cave": "The Creek and the Cave",
}

# ZIP -> area, coarse on purpose; VENUES rows win.
ZIP_HOODS = {
    "78701": "Downtown", "78702": "East Austin", "78703": "West Austin", "78704": "South Austin",
    "78705": "UT Campus", "78712": "UT Campus", "78721": "East Austin", "78722": "East Austin", "78723": "Mueller",
    "78741": "Riverside", "78742": "Montopolis", "78744": "Southeast Austin", "78745": "South Austin",
    "78748": "South Austin", "78747": "South Austin", "78749": "South Austin",
    "78751": "Hyde Park", "78752": "North Austin", "78753": "North Austin", "78754": "Northeast Austin",
    "78756": "North Austin", "78757": "North Austin", "78758": "North Austin", "78759": "North Austin",
    "78735": "Southwest Austin", "78736": "Oak Hill", "78746": "West Lake Hills", "78617": "Del Valle",
}
# No San Antonio here (Nick, Dec 31 2026: "eliminate those kind of outer skirts venues around Austin"; San Antonio and
# Houston are their own big cities). Austin has no Further Out: these rooms in San Antonio, New Braunfels (San Antonio's
# side) and San Marcos stay out whatever a feed brings. Austin's own towns (Round Rock, Cedar Park, Buda, Bastrop,
# Dripping Springs) are on the main page. Don't add these back.
TOO_FAR = {"Majestic Theatre", "Charline McCombs Empire Theatre", "Aztec Theatre", "Tobin Center for the Performing Arts", "Paper Tiger",
           "Frost Bank Center", "Alamodome", "Vibes Underground", "Vibes Event Center", "Gruene Hall", "Whitewater Amphitheater", "The Marc",
           "Sam's Burger Joint", "Boeing Center at Tech Port", "Stable Hall", "Little Carver Theatre", "Jo Long Theatre", "H-E-B Performance Hall",
           "Freeman Coliseum", "Thirsty Horse Saloon", "The Rock Box", "The Espee", "Brauntex Performing Arts Theatre", "UFCU Stadium"}
EXCLUDE_VENUE = _re.compile("^(?:" + "|".join(_re.escape(v) for v in sorted(TOO_FAR)) + ")$")


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    if n in TM_ALIASES:
        return TM_ALIASES[n]
    n2 = _re.sub(r"\s*[-,]\s*(Austin|TX|Austin,\s*TX)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    z, c = (postal or "")[:5], (city or "").strip()
    if c.lower() in ("austin", ""):
        return ZIP_HOODS.get(z, "Austin")
    return c


AEG_IDS = {"413": "United Heritage Hall"}   # named here: a later probe that saves no pages forgets it, and the room lost 30 of its 32 shows (Dec 31 2026)


def _sv():
    import scrape_venues
    return scrape_venues


def _soup(text):
    from bs4 import BeautifulSoup
    return BeautifulSoup(text or "", "html.parser")


def _txt(el):
    return _re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def _clock(t):
    """'8:00PM' / '9 pm' -> '8:00 PM' (or '')."""
    m = _re.search(r"(?i)\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b", t or "")
    return f"{int(m.group(1)) % 12 or 12}:{m.group(2) or '00'} {m.group(3).upper()}M" if m else ""


def _day(txt, today, ahead=False):
    """'Thu Dec 31' / 'Saturday, January 2, 2027' -> date; a date with no year is the next one due, or last month's
    when that is ten months off (New Year's Eve, still on the page on Jan 1 2027, came back as Dec 31 2027).
    ahead: the page lists only what is still to come, so it is always the next one due."""
    import datetime as _dt
    m = _re.search(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s+(\d{4}))?\b", txt or "")
    if not m:
        return None
    mon = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(m.group(1).lower()) + 1
    try:
        if m.group(3):
            return _dt.date(int(m.group(3)), mon, int(m.group(2)))
        d = _dt.date(today.year, mon, int(m.group(2)))
        if (d - today).days > 303 and not ahead:
            return d.replace(year=today.year - 1)
        return d if d >= today - _dt.timedelta(days=30) else d.replace(year=today.year + 1)
    except ValueError:
        return None


def _rows(items, today):
    """(venue, date, time, title, url, img, age, price, tickets) -> rows inside the window, one per night + title."""
    import datetime as _dt
    sv = _sv()
    out, seen, horizon = [], set(), today + _dt.timedelta(days=sv.HORIZON_DAYS)
    for venue, d, tm, title, url, img, age, price, tix in items:
        if not d or not title or not (today <= d <= horizon) or (venue, d, tm, title.lower()) in seen:
            continue
        seen.add((venue, d, tm, title.lower()))
        r = sv._batch_row(venue, d.isoformat(), tm, title, url, img, age)
        if price:
            r["price"] = price
        if tix and tix.startswith("http"):
            r["ticketUrl"] = tix
        out.append(r)
    return out


# ---- Resound Presents (the promoter behind Mohawk, Radio/East and 29th Street Ballroom): one See Tickets list
# for every room. It books San Antonio, Dallas and Houston too, so only the Austin rooms below are kept.
RESOUND_ROOMS = {
    "Mohawk": "Mohawk", "RADIO/EAST": "Radio/East", "29th Street Ballroom": "29th Street Ballroom",
    "Moonline": "Moonline", "Antone's Nightclub": "Antone's Nightclub", "Central Machine Works": "Central Machine Works",
    "United Heritage Hall": "United Heritage Hall", "Kingdom": "Kingdom", "Kingdom Nightclub": "Kingdom",
    "The 13th Floor": "The 13th Floor", "Hotel Vegas": "Hotel Vegas",
    "ACL Live at the Moody Theater": "ACL Live at the Moody Theater",
}


def parse_resound(text, today):
    items = []
    for c in _soup(text).select(".seetickets-list-event-container"):
        room = RESOUND_ROOMS.get(_re.sub(r"^at\s+", "", _txt(c.select_one(".venue"))).replace("\u2019", "'"))
        a = c.select_one(".event-title a[href]")
        if not room or not a:
            continue
        title, sup = _txt(a), _txt(c.select_one(".supporting-talent"))
        if sup and sup.lower() not in title.lower():
            title += f" (w/ {_re.sub(r'(?i)^(with|w/)\s*', '', sup)})"
        im = c.select_one("img.seetickets-list-view-event-image")
        items.append((room, _day(_txt(c.select_one(".event-date")), today),
                      _clock(_txt(c.select_one(".see-showtime"))) or _clock(_txt(c.select_one(".see-doortime"))),
                      title, a["href"], (im.get("src") or "") if im else "", "", "", a["href"]))
    return _rows(items, today)


# ---- Bandzoogle calendars: Elephant Room (cards) and Sam's Town Point (a table). Page 1 is in the page; the
# later pages come from the pager's own links (calendar_page=N), read until they run out or pass 12.
def _bz_pages(text, origin):
    from urllib.parse import urljoin
    yield text
    links = [a["href"] for a in _soup(text).select(".pagination a[href*='calendar_page=']")]
    nums = [int(m.group(1)) for m in (_re.search(r"calendar_page=(\d+)", h) for h in links) if m]
    if not nums:
        return
    base = _re.sub(r"calendar_page=\d+", "calendar_page=%d", links[0].replace("%", "%%"))
    for n in range(2, min(max(nums), 12) + 1):
        try:
            yield _sv().fetch(urljoin(origin, base % n))
        except Exception as e:
            print(f"  WARN: {origin}: calendar page {n}: {type(e).__name__}: {str(e)[:120]}")
            return


_BZ_SKIP = _re.compile(r"(?i)dance lessons?\b|\bclosed\b|in observance of|private (event|party)|\btrivia\b|\bkaraoke\b|\bbingo\b")


def _bandzoogle(text, today, venue, origin, age=""):
    items = []
    for page in _bz_pages(text, origin):
        s = _soup(_re.sub(r"</?template[^>]*>", "", page))   # a turbo-stream answer wraps its rows in <template>
        for c in s.select(".event-detail, tr"):
            when = c.select_one(".date-long") or c.select_one(".event-when")
            a = c.select_one(".event-title a[href]") or c.select_one("td.event-name a[href]")
            if not when or not a:
                continue
            title = _txt(a)
            if _BZ_SKIP.search(title):
                continue
            im = c.select_one(".event-image img")
            img = (im.get("src") or "") if im else ""
            url = a["href"].split("?")[0]
            items.append((venue, _day(_txt(when), today, ahead=True), _clock(_txt(when.select_one(".time"))), title,   # a year of nights, none past
                          url if url.startswith("http") else origin.rstrip("/") + "/calendar",
                          "https:" + img if img.startswith("//") else img, age, "", ""))
    return _rows(items, today)


# ---- RockHouse Partners cards (Kingdom, Come and Take It Live): Portland's Wonder Ballroom reader, relabelled.
_RHP_SKIP = _re.compile(r"(?i)ticket raffle|golden ticket")


def _rhp(text, today, venue, slug):
    """slug: the room in each event's address. Come and Take It books other Texas cities on the same page."""
    out, s = [], _soup(text)
    for c in s.select(".rhpSingleEvent"):
        a = c.select_one("a#eventTitle") or c.select_one("a.url")
        if not a or f"/{slug}/" not in (a.get("href") or ""):
            c.decompose()
    for r in _sv()._wonder_rhp_rows(s, today):
        if _RHP_SKIP.search(r["title"]):
            continue
        hood, addr = (VENUES.get(venue) or ("", ""))[:2]   # another city's room: the build fills these from its own file
        r.update({"venue": venue, "neighborhood": hood, "address": addr})
        out.append(r)
    return out


# ---- Parker Jazz Club (Turntable Tickets): one card per show per night, each set time on the card.
def parse_parker(text, today, room="Parker Jazz Club", home="https://parker-jazz.turntabletickets.com", age="21+"):
    import datetime as _dt
    items = []
    for c in _soup(text).select(".show-card"):
        a, h = c.select_one("a.show-link[href]"), c.select_one("h2")
        m = _re.search(r"/(\d{4})-(\d{2})-(\d{2})$", a["href"]) if a else None
        if not m or not h or _BZ_SKIP.search(_txt(h)):
            continue
        times = _re.findall(r"(?i)\d{1,2}:\d{2}\s*[AP]M(?=\s*SHOW)", _txt(c)) or [""]
        im = c.select_one("img")
        items.append((room, _dt.date(*map(int, m.groups())), _clock(times[0]), _txt(h),
                      home + a["href"], (im.get("src") or "") if im else "", age, "", ""))
    return _rows(items, today)


# ---- Chess Club: its own list; the time is the doors time unless the write-up has set times.
def parse_chessclub(text, today):
    items = []
    for c in _soup(text).select(".recspec-events--event"):
        when, body, im, a = _txt(c.select_one("time")), _txt(c.select_one(".recspec-events--event-content")), c.select_one("img"), c.select_one("a[href]")
        st = _re.search(r"(?i)set times:\s*(\d{1,2}(?::\d{2})?\s*[ap]m)", body)
        items.append(("Chess Club", _day(when, today), _clock(st.group(1) if st else when), _txt(c.select_one("h2")),
                      "https://www.chessclubaustin.com/", (im.get("src") or "") if im else "", _sv()._norm_age(body[:600]), "",
                      a["href"] if a else ""))
    return _rows(items, today)


def _tribe(venue, url):
    """One page of a Tribe feed. The later pages are their own source URLs, since Saxon Pub drops the shared
    page walk's plain requests."""
    def read(t, d):
        import json as _json
        try:
            data = _json.loads(t)
        except Exception:
            return []
        data.pop("next_rest_url", None)
        return _sv()._tribe_rows(_json.dumps(data), d, venue, url, skip=_BZ_SKIP)
    return read


# ---- Sahara Lounge (Brownbear month grid): a night is one link, "7p Africa Night Buffet <br> 9p System Positif".
# Each timed line is an act on the night's one bill; the first line's time is the start.
def parse_sahara(text, today):
    import datetime as _dt
    items = []
    for a in _soup(text).select(".EventLink a[href]"):
        m = _re.search(r"'(\d{4})/(\d{1,2})/(\d{1,2})'", a["href"])
        if not m:
            continue
        for br in a.select("br"):
            br.replace_with("\n")
        tm, acts = "", []
        lines = [_re.sub(r"\s+", " ", x).strip() for x in a.get_text().split("\n")]
        m2 = _re.search(r"(?i)doors at (\d{1,2})\s*p", " ".join(lines))
        if m2:
            tm = _clock(m2.group(1) + "pm")
        for line in lines:
            if _re.search(r"(?i)\brehearsal\b|\b(doors|party) at \d|^all ages|^free\b|\bhold\b|\bfilm shoot\b|\balso asked\b|\bsent (?:text|e-?mail)\b", line):   # staff notes, not acts
                continue
            t = _re.match(r"(?i)^(\d{1,2})(?::(\d{2}))?\s*(p|pm|a|am)?\s+(.+)$", line)
            if t:
                tm = tm or _clock(f"{t.group(1)}:{t.group(2) or '00'}{(t.group(3) or 'p')[0]}m")
                line = t.group(4)
            if line and not _BZ_SKIP.search(line) and not _re.search(r"(?i)\bbuffet\b|very special guest", line):
                acts.append(line)
        if acts and not _re.search(r"(?i)private event", a.get_text(" ")):
            items.append(("Sahara Lounge", _dt.date(*map(int, m.groups())), tm, ", ".join(acts),
                          "https://www.saharalounge.com/shows/", "", "", "", ""))
    return _rows(items, today)


# ---- Radio Coffee & Beer / Radio/East / Radio Rosewood: the public feed behind their Prekindle calendar.
# Music and comedy only: trivia, markets and writers' nights are a big part of the calendar.
_RADIO = {"Radio Coffee & Beer (South)": "Radio Coffee & Beer", "Radio/East": "Radio/East", "Radio Rosewood": "Radio Rosewood"}
_RADIO_SKIP = _re.compile(r"(?i)trivia|\bmarket\b|writers|\bsalon\b|storytime|shakespeare|\bbook\b|\byoga\b|\bswap\b|workshop|talent show|\bbingo\b|karaoke")


def parse_radio(text, today, rooms=None, home=""):
    import json as _json, datetime as _dt
    m = _re.search(r"^\s*callback\((.*)\)\s*;?\s*$", text or "", _re.S)
    try:
        data = _json.loads(m.group(1) if m else text)
    except Exception:
        return []
    items = []
    for e in data.get("events") or []:
        room, title = (rooms or _RADIO).get(e.get("venue") or ""), (e.get("title") or "").strip()
        if not room or _RADIO_SKIP.search(title):
            continue
        try:
            d = _dt.datetime.strptime(e.get("date") or "", "%m/%d/%Y").date()
        except ValueError:
            continue
        title = _re.sub(r"(?i)^radio/east presents:\s*", "", title)
        link = (e.get("dtfLinks") or [""])[0].replace("http://", "https://")
        price = "Free" if "Free" in (e.get("dtfNames") or []) else ""
        items.append((room, d, _clock(e.get("time")), title, link or home or VENUES["Radio/East"][2], e.get("imageUrl") or "",
                      _sv()._norm_age(e.get("ages") or ""), price, link))
    return _rows(items, today)


def _months(n):
    """First days of this month and the n-1 after it (Austin's date)."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    d, out = _dt.datetime.now(ZoneInfo(TZ)).date().replace(day=1), []
    for _ in range(n):
        out.append(d.isoformat())
        d = (d + _dt.timedelta(days=32)).replace(day=1)
    return out


# Classes stay out. Comedy open mics are in, as at Portland's comedy rooms (Nick, Dec 31 2026: "Everything").
_CLASS = _re.compile(r"(?i)\bclass(es)?\b|\bworkshop\b|\bstudent showcase\b")


def _comedy(rows):
    for r in rows:
        r["contentType"] = "comedy"
    return rows


def _local(iso, tz=""):
    import datetime as _dt
    from zoneinfo import ZoneInfo
    try:
        return _dt.datetime.fromisoformat((iso or "").replace("Z", "+00:00")).astimezone(ZoneInfo(tz or TZ))
    except ValueError:
        return None


# ---- Cap City Comedy Club (SeatEngine, like Helium): the page's JSON-LD Place lists every showtime, in UTC.
def parse_capcity(text, today, room="Cap City Comedy Club", home="https://www.capcitycomedy.com/events", tz=""):
    import json as _json
    items = []
    for b in _soup(text).select('script[type="application/ld+json"]'):
        try:
            data = _json.loads(b.string or "", strict=False)
        except Exception:
            continue
        for e in (data.get("Events") or []) if isinstance(data, dict) else []:
            dt = _local(e.get("startDate"), tz)
            title = _re.sub(r"(?i)^special event:\s*", "", e.get("name") or "").strip()
            if dt and not _CLASS.search(title):
                items.append((room, dt.date(), dt.strftime("%-I:%M %p"), title,
                              e.get("url") or home, e.get("image") or "", "18+", "", ""))
    return _comedy(_rows(items, today))


# ---- Comedy Mothership. Its site turns away every automatic reader ("Vercel Security Checkpoint", Dec 31 2026), and
# so does its ticket seller, so nothing here knocks on either. austin/mothership.json is its public list as a person
# sees it, read in Chrome with mothership_read.js: the file says when, and the health report nags once it is 4 days
# old. A row is "yymmdd,630P,room,title number,show id", then "s" if sold out.
# Kill Tony tapes here on Mondays in the Fat Man room. The club lists each taping as "Kill Tony in the FAT MAN Room"
# once it is on; a Monday the club has not listed is not guessed (Jan 4 2027: another show has the room).
def parse_mothership(text, today):
    import datetime as _dt
    import json as _json
    d = _json.loads(text)
    items, sold = [], set()
    art = {str(i): "https://cdn.filepicker.io/api/file/" + x for i, x in enumerate(d.get("art") or []) if x}   # one per title
    for row in d["rows"]:
        day, tm, _room, n, sid = row.split(",")
        title = _re.sub(r"(?i)^(kill tony)\b.*\broom$", "Kill Tony", d["titles"][int(n)])
        url = "https://comedymothership.com/shows/" + sid.rstrip("s")
        if sid.endswith("s"):
            sold.add(url)
        when = _dt.datetime.strptime(day, "%y%m%d").date()
        items.append(("Comedy Mothership", when, f"{int(tm[:-3])}:{tm[-3:-1]} {tm[-1]}M", title, url, art.get(n, ""), "21+", "", ""))
    rows = _comedy(_rows(items, today))
    for r in rows:
        if r["venueUrl"] in sold:
            r["soldOut"] = True
    return rows


# ---- Paramount and State theatres (one company). Their ticket page turns automatic readers away as well, so
# austin/paramount.json is its public list, read in Chrome with paramount_read.js. A row is "yymmdd~time~where~
# show/night~title~picture"; where is explained in that script. Films, talks and children's podcasts stay out.
_PARA_ROOMS = {"S": "State Theatre", "P": "Paramount Theatre", "A": "ACL Live at the Moody Theater", "B": "Bass Concert Hall",
               "L": "Long Center for the Performing Arts"}
_PARA_NOT = _re.compile(r"(?i)film festival|temple grandin|^cary elwes|joshua fields millburn|^brains on|david sedaris|\bscreening\b|classic film|"
                        r"in conversation|book tour|\bcamp\b|\bgala\b|\bmajestic ball\b")
_PARA_LAUGHS = _re.compile(r"(?i)dina martina|diamond dior")   # their write-ups never say comedy


def parse_paramount(text, today):
    import datetime as _dt
    import json as _json
    out = []
    for row in _json.loads(text)["rows"]:
        day, tm, where, ref, title, pic = row.split("~")
        if where[0] not in _PARA_ROOMS or _PARA_NOT.search(title):
            continue
        url = "https://tickets.austintheatre.org/" + ref
        got = _rows([(_PARA_ROOMS[where[0]], _dt.datetime.strptime(day, "%y%m%d").date(), _clock(tm), title, url,
                      "https://paramount-theatre.s3.us-east-2.amazonaws.com/wp-content/uploads/" + pic if pic else "", "", "", url)], today)
        for r in got:
            if "c" in where or _PARA_LAUGHS.search(title):
                r["contentType"] = "comedy"
            if "!" in where:
                r["soldOut"] = True
        out += got
    return out


# ---- Sunset Strip: its events page draws SquadUP's list by script, one box a show.
def parse_sunset(text, today):
    items = []
    for c in _soup(text).select(".squadup-checkout-event-box"):
        name = _re.sub(r"\s*-?\s*Sunset Strip Comedy Club\s*$", "", _txt(c.select_one(".event-name")))
        when = _txt(c)
        im = c.select_one("img[src^=http]")
        items.append(("Sunset Strip Comedy Club", _day(when, today), _clock(when), name, VENUES["Sunset Strip Comedy Club"][2], im["src"] if im else "", "", "", ""))
    return _comedy(_rows(items, today))


# ---- East Austin Comedy Club: its own seat counts, a weekday at a time, four weeks a page. The lineup is never
# announced, so every night is the same show.
def _eac_urls(today=None):
    return ["https://eastaustincomedy.com/.netlify/functions/availability?showDay=%s&offset=%d" % (d, n)
            for n in (0, 1) for d in "monday tuesday wednesday thursday friday saturday sunday".split()]


def parse_eastaustin(text, today):
    import datetime as _dt
    import json as _json
    items = []
    for day, times in (_json.loads(text).get("availability") or {}).items():
        for tm in times:
            items.append(("East Austin Comedy Club", _dt.date.fromisoformat(day), _clock(tm), "Live Stand-Up Comedy at East Austin Comedy Club",
                          VENUES["East Austin Comedy Club"][2], "", "18+", "", ""))
    return _comedy(_rows(items, today))


def parse_coldtowne(text, today):
    items = []
    for c in _soup(text).select(".wpgb-card"):
        a, when, im = c.select_one(".ucb-event-post-title a[href]"), _txt(c.select_one(".event-post-date")), c.select_one("img[src^=http]")
        kinds = " ".join(_txt(x) for x in c.select(".ucb-event-post-comedy-types .wpgb-block-term"))
        if a and not _CLASS.search(_txt(a) + " " + kinds):
            items.append(("ColdTowne Theater", _day(when, today), _clock(when), _caps(_txt(a)), a["href"], im["src"] if im else "", "", "", ""))
    return _comedy(_rows(items, today))


def _caps(s):
    """'STOOL PIGEON: STORYTELLING & IMPROV' -> 'Stool Pigeon: Storytelling & Improv'; a mixed-case title is left alone."""
    if s.upper() != s:
        return s
    small = {"a", "an", "and", "at", "for", "in", "of", "on", "or", "the", "to", "with"}
    w = s.lower().split(" ")
    return " ".join(x if i and x in small and not w[i - 1].endswith(":") else _re.sub(r"[a-z\u00e0-\u00ff]", lambda m: m.group(0).upper(), x, count=1) for i, x in enumerate(w))


def _day_iso(s):
    import datetime as _dt
    return _dt.date.fromisoformat(s)


_FALLOUT_EB = "https://www.eventbrite.com/o/fallout-theater-16738257328"


def parse_fallout(text, today):
    """Its own page stops at the next 24 shows; its Eventbrite page has the rest."""
    items = []
    if '"upcomingEvents"' in text:
        sv = _sv()
        for e in filter(None, map(sv._eb_norm, sv._eventbrite_upcoming(text) + sv._eb_more_events(text, label="Fallout Theater", org_url=_FALLOUT_EB))):
            if not e["cancelled"] and not _CLASS.search(e["name"]):
                items.append(("Fallout Theater", _day_iso(e["date"]), e["time"], e["name"], e["url"], e["img"], "", e["price"], e["url"]))
        return _comedy(_rows(items, today))
    for c in _soup(text).select("article.wfea-card-list-item"):
        a, when, im = c.select_one(".eaw-title a[href]"), _txt(c.select_one("time")), c.select_one("img[data-src]")
        if a and not _CLASS.search(_txt(a)):
            items.append(("Fallout Theater", _day(when, today), _clock(when), _txt(a), a["href"].split("?")[0], im["data-src"] if im else "",
                          "", _txt(c.select_one(".price")), a["href"].split("?")[0]))
    return _comedy(_rows(items, today))


# ---- Esther's Follies: the same revue every week. The home page gives the nights and times ("Friday ... Show Time:
# 7:00PM"), and its box office sells five weeks of exactly those, so five weeks are listed.
def parse_esthers(text, today):
    import datetime as _dt
    days, txt = "monday tuesday wednesday thursday friday saturday sunday".split(), _txt(_soup(text))
    slots = set()
    for m in _re.finditer(r"Show Time:\s*(\d{1,2}:\d{2}\s*[AP]M)", txt):
        near = _re.findall(r"(?i)\b(mon|tues|wednes|thurs|fri|satur|sun)day", txt[max(0, m.start() - 600):m.start()])
        if near:
            slots.add((days.index(near[-1].lower() + "day"), _clock(m.group(1))))
    items = []
    for n in range(35):
        d = today + _dt.timedelta(days=n)
        items += [("Esther's Follies", d, tm, "Esther's Follies", VENUES["Esther's Follies"][2] + "tickets", "", "", "", "") for wd, tm in sorted(slots) if wd == d.weekday()]
    return _comedy(_rows(items, today))


def parse_comedysportz(text, today):
    """Its ticket seller's list; times are UTC."""
    import json as _json
    items = []
    for e in _json.loads(text).get("data") or []:
        dt = _local(e.get("start"), "")
        if dt and "comedysportz" in (e.get("name") or "").lower():
            items.append(("ComedySportz Austin", dt.date(), dt.strftime("%-I:%M %p"), "ComedySportz", VENUES["ComedySportz Austin"][2], "", "", "", ""))
    return _comedy(_rows(items, today))


def parse_greenroom(text, today):
    """The Green Room (Wix): dates only on its list; the start time is on each show's own page."""
    items, base = [], "https://www.thegreenroom-austin.com/event-details/"
    s = _soup(text)
    for a in s.select('a[href^="%s"]' % base):
        box = a
        for _ in range(8):
            box = box.parent
            if box is None or _re.search(r"\b[A-Z][a-z]{2}, [A-Z][a-z]{2} \d{1,2}\b", _txt(box)):
                break
        if box is None:
            continue
        m = _re.match(r"(.+?)\s+[A-Z][a-z]{2}, ([A-Z][a-z]{2} \d{1,2})\b", _txt(box))
        if m:
            name = _re.sub(r"(?i)^story time with ", "", m.group(1))   # a comic's own night, not children's story time
            items.append(("The Green Room", _day(m.group(2), today), "", name, a["href"], "", "", "", ""))
    return _comedy(_rows(items, today))


def parse_gnarbar(text, today):
    """Gnar Bar: "Tuesday at 9pm Crashout Comedy presents The Grind , A comedy showcase". Weekly, so four weeks are listed."""
    import datetime as _dt
    days, items = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(), []
    for day, tm, name in _re.findall(r"\b(%s) at (\d{1,2}(?::\d{2})?\s*[ap]m) Crashout Comedy presents (.+?)\s*," % "|".join(days), _txt(_soup(text))):
        d = today + _dt.timedelta(days=(days.index(day) - today.weekday()) % 7)
        items += [("Gnar Bar", d + _dt.timedelta(days=7 * n), _clock(tm), f"Crashout Comedy: {name if name != 'SHRED' else 'Shred'}",
                   VENUES["Gnar Bar"][2], "", "", "", "") for n in range(4)]
    return _comedy(_rows(items, today))


def parse_donttell(text, today):
    """Don't Tell Comedy: pop-up shows, the address sent to ticket holders; the part of town is public."""
    items = []
    for a in _soup(text).select('a.show-card-link[href^="/shows/austin-"]'):
        t = _txt(a.parent)
        m, tm = _re.match(r"[A-Z][a-z]+day, ([A-Z][a-z]+ \d{1,2}) Austin - (.+?) (?:\d\d\+|Indoor|Outdoor)", t), _re.search(r"(\d{1,2}:\d{2} [AP]M) Tickets", t)
        if m:
            items.append(("Don't Tell Comedy", _day(m.group(1), today), tm.group(1) if tm else "", f"Don't Tell Comedy: {m.group(2)}",
                          "https://www.donttellcomedy.com" + a["href"], "", "21+" if "21+" in t else "", "", ""))
    return _comedy(_rows(items, today))


# ---- The Creek and the Cave: /calendar has each showtime's end in UTC and its start as local text.
def parse_creek(text, today):
    import datetime as _dt
    items = []
    for li in _soup(text).select("li.show-calendar-day__show[data-show-ends]"):
        end, a = _local(li["data-show-ends"]), li.select_one("a[href]")
        title, tm = _txt(li.select_one(".show-calendar-day__title")), _clock(_txt(li.select_one(".show-calendar-day__meta")))
        if not end or not a or not tm or _CLASS.search(title):
            continue
        start = _dt.datetime.strptime(tm, "%I:%M %p").time()
        d = end.date() if start <= end.time() else end.date() - _dt.timedelta(days=1)
        items.append(("The Creek and the Cave", d, tm, title, "https://creekandcave.com" + a["href"].split("?")[0], "", "", "", ""))
    return _comedy(_rows(items, today))


# ---- Broken Spoke: a typed list, one line a night: "Fri. Jan. 8th - DARRELL GOLDMAN 9p dancehall & Matt Mouton 6-8p
# restaurant". The dancehall act is the night's show; the restaurant act is its own free early row.
_SPOKE_MONTH = _re.compile(r"(?i)^(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{4})$")
_SPOKE_LINE = _re.compile(r"(?i)^(?:sun|mon|tue|wed|thu|fri|sat)[a-z]*[.,]?\s+[a-z]{3,9}\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s*[-\u2013]\s*(.+)$")


def _spoke_name(s):
    s = _re.sub(r"\s+", " ", s).strip(" -,&")
    if _re.fullmatch(r"(?i)(live )?(band|music|tba|tbd)?", s):   # "BAND 9p": not named yet
        return ""
    # Headliners are typed in capitals.
    return " ".join(w.capitalize() if w.isupper() and len(w) > 1 else w for w in s.split(" "))


def parse_brokenspoke(text, today):
    import datetime as _dt
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(text or "", "html.parser")
    for x in soup(["script", "style"]):
        x.extract()
    items, ym, url = [], None, VENUES["Broken Spoke"][2]
    for line in soup.get_text("\n", strip=True).split("\n"):
        line = _re.sub(r"[\u200b\xa0\s]+", " ", line).strip()
        m = _SPOKE_MONTH.match(line)
        if m:
            ym = _dt.datetime.strptime(m.group(1) + " " + m.group(2), "%B %Y")
            continue
        m = _SPOKE_LINE.match(line)
        if not m or not ym or _re.search(r"(?i)\bclosed\b|private (party|event)", line):
            continue
        try:
            d = ym.date().replace(day=int(m.group(1)))
        except ValueError:
            continue
        for a in _re.finditer(r"(?i)(.+?)\s+(\d{1,2})(?:\s*-\s*\d{1,2})?\s*pm?\b\s*(dancehall|restaurant)?(?:\s*&\s*|\s*$)", m.group(2)):
            name = _spoke_name(a.group(1))
            early = "-" in a.group(0)[len(a.group(1)):]
            if name:
                items.append(("Broken Spoke", d, f"{int(a.group(2))}:00 PM", name, url, "", "", "Free" if early else "", ""))
    return _rows(items, today)


# ---- Hotel Vegas: its own site refuses the runner, so its nights come from the public page of the company that sells
# its tickets (dice.fm). The page carries schema.org events; DICE's widget key is not used.
def parse_hotelvegas(text, today):
    import json as _json, datetime as _dt
    from bs4 import BeautifulSoup
    items = []
    for x in BeautifulSoup(text or "", "html.parser").find_all("script", type="application/ld+json"):
        try:
            place = _json.loads(x.string or "")
        except Exception:
            continue
        for e in (place.get("event") or [] if isinstance(place, dict) else []):
            if ((e.get("location") or {}).get("name") or "") != "Hotel Vegas" or "Cancel" in (e.get("eventStatus") or ""):
                continue
            try:
                t = _dt.datetime.fromisoformat(e.get("startDate") or "")   # already Austin's own clock, with offset
            except ValueError:
                continue
            title = _re.sub(r"(?i)^matinee:\s*|\s+at hotel vegas$", "", _re.sub(r"\s+", " ", e.get("name") or "")).strip()
            low, img, url = (e.get("offers") or {}).get("lowPrice"), (e.get("image") or [""])[0], e.get("url") or ""
            items.append(("Hotel Vegas", t.date(), _clock(t.strftime("%I:%M %p")), title, url or VENUES["Hotel Vegas"][2],
                          img, "", f"${float(low):.2f}" if low else "", url))
    return _rows(items, today)


# ---- Sagebrush (SpotHopper). A band night is named by its date ("Saturday 1/16/2027") and the acts are in the text,
# one a line ("8:15pm - Hayden Redwine"), so each act is its own row. Lessons, house holidays and "Doors" are skipped.
_SAGE_API = "https://www.spothopperapp.com/api/spots/377618/events"
_SAGE_SKIP = _re.compile(r"(?i)\blessons?\b|\bdoors\b|\btba\b|\bopen floor\b|^(beginner|intermediate|advanced)$|trivia|bingo|karaoke|"
                         r"happy hour|special|market|private|closed|\bday\b|mardi gras|new year|"
                         r"^(sun|mon|tues|wednes|thurs|fri|satur)day\b.*\d")
_SAGE_ACT = _re.compile(r"(?i)^(\d{1,2}(?::\d{2})?\s*[ap]m)\s*[-\u2013]\s*(?:\d{1,2}(?::\d{2})?\s*[ap]m\s*[-\u2013]\s*)?(.+)$")


def parse_sagebrush(text, today):
    import json as _json, datetime as _dt
    try:
        data = _json.loads(text)
    except Exception:
        return []
    sv, items, url = _sv(), [], "https://sagebrushaustin.com/events"
    pics = {im.get("id"): (im.get("urls") or {}).get("full") or "" for im in (data.get("linked") or {}).get("images") or []}
    for e in data.get("events") or []:
        try:
            d = _dt.date.fromisoformat((e.get("event_date") or "")[:10])
        except ValueError:
            continue
        name = sv._unhtml(e.get("name"))
        m = _re.search(r"\b(\d{1,2})/(\d{1,2})\b", name)
        if e.get("show_on_website") is False or (m and (int(m.group(1)), int(m.group(2))) != (d.month, d.day)):
            continue   # a copied night still carrying another date's name: its acts are last week's
        img = next((pics[i] for i in (e.get("links") or {}).get("images") or [] if pics.get(i)), "")
        img = "https:" + img if img.startswith("//") else img
        acts = []
        for line in _re.split(r"(?i)<br\s*/?>|</p>|</div>|</li>|\n", e.get("rich_text") or e.get("text") or ""):
            a = _SAGE_ACT.match(sv._unhtml(line))
            if a:
                act = _re.sub(r"\s*\([^)]*\)\s*$", "", a.group(2)).strip()
                if act and not _SAGE_SKIP.search(act):
                    acts.append((a.group(1), act))
        if not acts and name and not _SAGE_SKIP.search(name):
            t = _re.match(r"(\d{1,2}):(\d{2})", e.get("start_time") or "")
            acts = [(_dt.time(int(t.group(1)), int(t.group(2))).strftime("%I:%M%p") if t else "", name)]
        for tm, act in acts:   # "12:30am" on New Year's Eve is after midnight, so the next date
            late = _re.match(r"(?i)(12|1|2)(:\d{2})?\s*am", tm)
            items.append(("Sagebrush", d + _dt.timedelta(days=1) if late else d, _clock(tm), act, url, img, "", "", ""))
    return _rows(items, today)


# ---- Timely month calendars (Continental Club + its Gallery, C-Boy's), drawn by script, so read in the runner's
# browser. Each night's aria-label is "Sunday, 9:30pm - 11:59pm, Willie Pipkin & Friends, no location, 6 December 2026".
_TIMELY = _re.compile(r"(?s)^\w+, (?:today, )?(\d{1,2}:\d{2}[ap]m)(?: - [^,]+)?, (.+), [^,]*, (\d{1,2} \w+ \d{4})$")
_TIMELY_SKIP = _re.compile(r"(?i)\bclosed\b|private (party|event)")
_CONTINENTAL = set()   # nights on the main room's calendar; the shared calendar minus these is the Gallery


_TIMELY_ART = {}   # (night, title) -> the picture the calendar holds for it; it shows only when a night is opened


def _timely_name(t):
    t = _re.sub(r"\s*@\s*\d{1,2}(:\d{2})?\s*[ap]m\b", "", t, flags=_re.I)
    return _re.sub(r"(?i)^in the jade room:\s*", "", _re.sub(r"\s+", " ", t)).strip(" ,-")


def _timely_art(soup):
    import datetime as _dt
    import html as _html
    import json as _json
    for b in soup.select("script.grabbed"):
        try:
            days = _json.loads(b.string or "")["data"]["items"]
        except (ValueError, KeyError, TypeError):
            continue
        for evs in days.values() if isinstance(days, dict) else [days]:
            for e in evs if isinstance(evs, list) else []:
                im = (e.get("images") or [{}])[0] or {}
                big = (im.get("medium") or {}).get("url") or ((im.get("sizes") or {}).get("medium") or {}).get("url") or (im.get("small") or {}).get("url") or ""
                try:
                    d = _dt.date.fromisoformat((e.get("start_datetime") or "")[:10])
                except ValueError:
                    continue
                if big.startswith("http"):
                    _TIMELY_ART[(d, _timely_name(_html.unescape(e.get("title") or "")))] = big


def _timely(text):
    import datetime as _dt
    from bs4 import BeautifulSoup
    out, soup = [], BeautifulSoup(text or "", "html.parser")
    _timely_art(soup)
    for e in soup.select(".timely-event[aria-label]"):
        m = _TIMELY.match(e["aria-label"].strip())
        if not m or _TIMELY_SKIP.search(m.group(2)):
            continue
        try:
            d = _dt.datetime.strptime(m.group(3), "%d %B %Y").date()
        except ValueError:
            continue
        out.append((d, _clock(m.group(1)), _timely_name(m.group(2))))
    return out


def _timely_rows(room, nights, today):
    return _rows([(room, d, t, title, VENUES[room][2], _TIMELY_ART.get((d, title), ""), "", "", "") for d, t, title in nights], today)


def parse_continental(text, today):
    nights = _timely(text)
    _CONTINENTAL.clear()
    _CONTINENTAL.update(nights)
    return _timely_rows("Continental Club", nights, today)


def parse_gallery(text, today):
    if not _CONTINENTAL:   # main room unread: can't tell the two apart, so claim nothing
        return []
    return _timely_rows("Continental Club Gallery", [n for n in _timely(text) if n not in _CONTINENTAL], today)


def parse_cboys(text, today):
    return _timely_rows("C-Boy's Heart & Soul", _timely(text), today)


# ---- Second list (Nick, Dec 29 2026: "Is 52 venues really all there is?").
_NOT_SHOW = _re.compile(r"(?i)adjusted hours|\bhours\b|\bclos(ed|ing)\b|trivia|karaoke|bingo|open mic|watch party|\bclass\b|workshop|"
                        r"market|bazaar|goat|(?<!- the )\btour\b$|yoga|fundraiser for the|cocoa with|\brave\b.*baby|baby rave|\bchoir\b|"
                        r"queen of hearts|valentine's day$|st\. patrick's day$|happy hour|\(empty\)|not open|^private|brunch|"
                        r"\bjams?\b.*humanity|caf\u00e9 con letras|community event|sip and|paint")
_LAUGHS = _re.compile(r"(?i)\bcomed(y|ian|ians)\b|kill tony|stand-?up|has no friends|really big headliner|about last night|kev adams")


def _laugh_rows(items, today):
    rows = _rows([i for i in items if not _NOT_SHOW.search(i[3])], today)
    for r in rows:
        if _LAUGHS.search(r["title"]):
            r["contentType"] = "comedy"
    return rows


def parse_cactus(text, today):
    """Cactus Cafe (UT): the union's event list for this room, ten a page (Jan 1 2027: the cafe's own page shows only
    the next ten, so 14 shows from Jan 30 on were missing). It writes "Jan. 14, 7:30 to 9:30 p.m."; the cafe's own
    page "Thursday January 14, 2027, 7:30 pm - 9:30 pm"."""
    items, base = [], "https://universityunions.utexas.edu"
    for c in _soup(text).select(".views-row"):
        a, im, when = c.select_one(".views-field-title a[href]"), c.select_one("img"), _txt(c.select_one(".views-field-field-utevent-datetime"))
        if not a or "cactus" not in _txt(c.select_one(".views-field-field-utevent-location")).lower() or _re.search(r"(?i)cancel", _txt(c.select_one(".views-field-field-utevent-status"))):
            continue
        title = _re.sub(r"(?i)\s*[-,]?\s*(live\s+)?(at|@) (the )?cactus cafe!?$", "", _txt(a)).strip()
        start = _re.search(r"(?i)\b(\d{1,2}(?::\d{2})?)\s+to\s+\d{1,2}(?::\d{2})?\s*([ap])\.?m", when)   # one a.m./p.m. for both ends
        items.append(("Cactus Cafe", _day(when, today), _clock(f"{start.group(1)} {start.group(2)}m" if start else when), title, base + a["href"], base + im["src"] if im and im.get("src", "").startswith("/") else "", "", "", ""))
    return _laugh_rows(items, today)


def parse_vulcan(text, today):
    items = []
    for c in _soup(text).select(".w-dyn-item"):
        name, a = _txt(c.select_one(".event-name")), c.select_one("a.button.primary[href^=http]")
        when = _txt(c.select_one(".event-month")) + " " + _txt(c.select_one(".event-date"))
        if name:
            items.append(("Vulcan Gas Company", _day(when, today), _clock(_txt(c.select_one(".event-time"))), name, a["href"] if a else VENUES["Vulcan Gas Company"][2],
                          "", "", "", a["href"] if a else ""))
    return _laugh_rows(items, today)


def parse_donns(text, today):
    """Donn's Depot (EventON): each act is a weekly series whose card lists its later nights ("5 January 2027 9:00 pm").
    The calendar draws one month at a time, so the browser presses its next-month arrow (Jan 1 2027: only the home
    page's current month was read). A standing weekly night is listed six weeks out, as at Little Longhorn; an act
    that comes round less often (Nash Hernandez, HOTCAKES!) as far as the pages read go."""
    import datetime as _dt
    items, by_month = [], {}
    for c in _soup(text).select(".eventon_list_event"):
        name, start = c.select_one("[itemprop=name]"), c.select_one("meta[itemprop=startDate]")
        m = _re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})T(\d{1,2}):(\d{2})", (start.get("content") or "") if start else "")
        if not name or not m:
            continue
        y, mo, d, hh, mm = map(int, m.groups())
        title, link, im = _txt(name), c.select_one("a[itemprop=url]"), c.select_one("meta[itemprop=image]")
        nights = {(_dt.date(y, mo, d), _clock(_dt.time(hh, mm).strftime("%I:%M %p")))}
        for dd, mon, yy, tm in _re.findall(r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\s+(\d{1,2}:\d{2} [ap]m)", c.get_text(" ")):
            nights.add((_dt.datetime.strptime(f"{dd} {mon} {yy}", "%d %B %Y").date(), _clock(tm)))
        for day, tm in sorted(nights):
            by_month.setdefault((title.lower(), day.year, day.month), set()).add(day)
            items.append(("Donn's Depot", day, tm, title, (link.get("href") if link else "") or VENUES["Donn's Depot"][2], (im.get("content") or "") if im else "", "", "", ""))
    weekly = {k[0] for k, days in by_month.items() if len(days) >= 3}
    return _laugh_rows([i for i in items if i[3].lower() not in weekly or i[1] <= today + _dt.timedelta(days=45)], today)


def parse_stillaustin(text, today):
    """Still Austin Whiskey: each music night's drawer holds its band and a hidden full start time."""
    import datetime as _dt
    items = []
    for c in _soup(text).select(".contact-modal3_component"):
        name, im = _txt(c.select_one(".event-title")), c.select_one("img")
        try:
            t = _dt.datetime.strptime(_txt(c.select_one(".event-start")), "%B %d, %Y %I:%M %p")
        except ValueError:
            continue
        free = "Free" if _re.search(r"(?i)\bfree\b", _txt(c.select_one(".qtr-drawer_time"))) else ""
        if name:
            items.append(("Still Austin Whiskey", t.date(), _clock(t.strftime("%I:%M %p")), name, "https://www.stillaustin.com/live-music", (im.get("src") or "") if im else "", "", free, ""))
    return _laugh_rows(items, today)


def parse_jesterking(text, today):
    """Jester King: the time is in the title ("Clara Bodhaine 5pm-8pm"); a listing with no time is a class or a hold."""
    items = []
    for c in _soup(text).select(".eventColl-itemInner"):
        a, im = c.select_one(".eventColl-eventInfo a[href]"), c.select_one("img.contentImg")
        m = _re.match(r"(?i)^(.*?)[\s,-]+(\d{1,2}(?::\d{2})?\s*(?:[ap]m)?)\s*-\s*\d{1,2}(?::\d{2})?\s*([ap]m)$", _txt(a) if a else "")
        if not m:
            continue
        tm = m.group(2) if _re.search(r"(?i)[ap]m", m.group(2)) else m.group(2) + m.group(3)
        when = _txt(c.select_one(".eventColl-month")) + " " + _txt(c.select_one(".eventColl-date"))
        items.append(("Jester King Brewery", _day(when, today), _clock(tm), m.group(1).strip(), "https://jesterkingbrewery.com" + a["href"], (im.get("src") or "") if im else "", "", "", ""))
    return _laugh_rows(items, today)


def parse_farout(text, today):
    """The Far Out Lounge: the list is drawn by script, so read in the runner's browser. It gives no start time."""
    items = []
    for c in _soup(text).select("[data-list-details]"):
        name, tix = _txt(c.select_one("[data-list-title]")), c.select_one("a.primary[href^=http]")
        name = _re.sub(r"(?i)^kutx presents:\s*", "", name).strip()
        im = c.parent.select_one("[data-list-poster] img[src^=http]") if c.parent else None
        if name:
            items.append(("The Far Out Lounge", _day(_re.sub(r"(\d{1,2}) (\d{4})", r"\1, \2", _txt(c.select_one("[data-list-date]"))), today), "", name,
                          "https://www.thefaroutaustin.com/events.html", im["src"] if im else "", "", "", tix["href"] if tix else ""))
    return _laugh_rows(items, today)


def parse_meanwhile(text, today):
    items = []
    for c in _soup(text).select(".w-dyn-item"):
        a, name, subs = c.select_one('a[href^="/events/"]'), _txt(c.select_one(".beer-name.events")), [_txt(x) for x in c.select(".beer-style.events")]
        if a and name:
            title = _re.sub(r"(?i)^free concert:\s*", "", name)
            items.append(("Meanwhile Brewing", _day(" ".join(subs[:1]), today), _clock(" ".join(subs[1:])), title, "https://www.meanwhilebeer.com" + a["href"], "", "",
                          "Free" if "Free Event" in subs else "", ""))
    return _laugh_rows(items, today)


def parse_kickbutt(text, today):
    items, base = [], "https://kickbuttcoffee.com"
    for a in _soup(text).select("a.poster[href]"):
        when, im = _txt(a.select_one(".date")), a.select_one("img")
        t = _re.search(r"(?i)show (\d{1,2}(?::\d{2})?\s*[ap]m)", when)
        items.append(("Kick Butt Coffee", _day(when, today), _clock(t.group(1) if t else when), _txt(a.select_one(".name")), base + a["href"],
                      base + im["src"] if im and im.get("src", "").startswith("/") else "", "", "", ""))
    return _laugh_rows(items, today)


def parse_hideout(text, today):
    """The Hideout Theatre: improv shows; its classes are listed elsewhere."""
    items, base = [], "https://www.hideouttheatre.com"
    for a in _soup(text).select('a[href^="/shows/"][href*="event_id"]'):
        name, when = _txt(a.select_one(".event_name")), _txt(a.select_one(".event_date"))
        p = _re.search(r"\$\d+(?:\s*\u2013\s*\$\d+)?", when)
        im = a.select_one("img")
        pic = _re.search(r"https?://\S+?\.(?:jpe?g|png|webp)", f'{im.get("srcset") or ""} {im.get("src") or ""}') if im else None
        if name and not _re.search(r"(?i)student showcase|class", name):
            items.append(("The Hideout Theatre", _day(when, today), _clock(when), name, base + a["href"], pic.group(0) if pic else "", "", p.group(0) if p else "", ""))
    return _comedy(_rows(items, today))


def parse_evangeline(text, today):
    """Evangeline Cafe: cards drawn by script (the page's own JSON-LD is a stale month), so read in the browser."""
    items = []
    for c in _soup(text).select("article.event-card[id^=event-]"):
        when, name = _txt(c.select_one(".date-month")) + " " + _txt(c.select_one(".date-day")), _txt(c.select_one(".event-name"))
        if name and "closed" not in (c.get("data-type") or "").lower():
            items.append(("Evangeline Cafe", _day(when, today), _clock(_txt(c.select_one(".event-time"))), name,
                          "https://www.evangelinecafe.com/events", "", "", "Free" if "No Cover" in _txt(c) else "", ""))
    return _laugh_rows(items, today)


_BANG = _re.compile(r"\|([A-Z][a-z]{2})\|(\d{1,2})\|LIVE MUSIC\|([^|]+)\|(?:\w+day\|)?(\d{1,2}:\d{2} [AP]M)")


def parse_bangers(text, today):
    """Banger's (drawn by an Elfsight widget): the visible cards. The hidden JSON-LD is in UTC, so its evening shows
    are a day late; the cards are right."""
    s, art = _soup(text), {}
    for x in s(["script", "style"]):
        x.extract()
    for im in s.select("img[src*=elfsightcdn]"):   # the band's picture: climb from it to the one card it sits in
        for box in list(im.parents)[:8]:
            names = {m.group(3).strip() for m in _BANG.finditer("|" + box.get_text("|", strip=True))}
            if names:
                if len(names) == 1:
                    art.setdefault(names.pop(), im["src"])
                break
    return _laugh_rows([("Banger's", _day(f"{m.group(1)} {m.group(2)}", today), _clock(m.group(4)), m.group(3).strip(),
                         VENUES["Banger's"][2], art.get(m.group(3).strip(), ""), "", "", "") for m in _BANG.finditer("|" + s.get_text("|", strip=True))], today)


# Rooms whose own site runs on SpotHopper: a public JSON list, one event per night, mixed in with bar holidays.
_SPOT_SKIP = _re.compile(r"(?i)\bday$|\beve$|^mardi gras$|^easter$|everyone's birthday|meetup|cal+igraphy|shakespeare|steak (?:&|and) movie|"
                         r"catering|gift card|open mic|trivia|music bingo|happy hour|\blessons?\b")


def _iso(x):
    import datetime as _dt
    try:
        return _dt.date.fromisoformat((x or "")[:10])
    except ValueError:
        return None


def _spothopper(venue, home=""):
    def parse(text, today):
        import json as _json
        try:
            data = _json.loads(text)
        except Exception:
            return []
        pics = {im.get("id"): (im.get("urls") or {}).get("full") or "" for im in (data.get("linked") or {}).get("images") or []}
        items = []
        for e in data.get("events") or []:
            name = _re.sub(r"(?i)^sunday best with\s+|^steak night with\s+|\s+live$|\s*\(ticketed event\)$", "", _sv()._unhtml(e.get("name")) or "").strip()
            if not name or e.get("show_on_website") is False or _SPOT_SKIP.search(name) or _NOT_SHOW.search(name):
                continue
            img = next((pics[i] for i in (e.get("links") or {}).get("images") or [] if pics.get(i)), "")
            h, _, m = (e.get("start_time") or "").partition(":")
            tm = f"{int(h) % 12 or 12}:{m[:2]} {'PM' if int(h) >= 12 else 'AM'}" if h.isdigit() and m else ""
            items.append((venue, _iso(e.get("event_date")), tm, name, home or VENUES[venue][2],
                          "https:" + img if img.startswith("//") else img, "", "", ""))
        return _laugh_rows(items, today)
    return parse


# ---- Titles, tidied for the whole city before anything is published. Austin has no saved slugs yet, so a title can
# still be cleaned here; once it is live this list must not change what an existing title becomes (slugs are permanent).
_PRESENTER = _re.compile(r"(?i)^(?:(?:resound|aeg|special delivery|radio/east|kutx(?: 98\.9)?|krox|billboard|starfire|ajs|ripplefest texas|briscoe|"
                         r"c3|sagebrush|cap city|live nation)(?:\s*(?:&|and|\+)\s*)?)+\s+presents?\s*:?\s+(?=\S)")
_AGE_TAIL = _re.compile(r"(?i)\s*(?:[-\u2013]\s*)?\(?\b(?:ages\s+)?(?:(\d{2})\s*(?:\+|and over)(?:\s+event)?|17 (?:and|&) under (?:with|admitted with a) (?:guardian|parent or guardian only))\)?\s*$")
_TAILS = _re.compile(r"(?i)\s*[-\u2013]\s*(?:buy tickets below!?|austin(?:,\s*(?:tx|texas))?|every \w+day!?)\s*$|\s+at the far out lounge$|\s+all night long!*$|,?\s*(?:&|\+|and)\s+another band$")
_STAFF = _re.compile(r"(?i)\bsent e?mail\b|\bto close$|^(?:to|til)\s+\d|^\W*(?:band\s+)?(?:pending|tba|tbd|hold|doors|reggae)\W*$|available also|^mardis? gras is|"
                     r"^grand reopening|^\W*\d{1,2}\s*p?\W*$|\bmusic mixer\b|^rodeo ride|^\W*ladies night\W*$")
_ACT_FIX = [(_re.compile(p), r) for p, r in (
    (r"(?i)\s*@\s*(?:\d{1,2}(?::\d{2})?\s*[ap]?m?)?\s*$", ""),            # "Nether Hour @10", "Karla Rose @"
    (r"(?i)\s+\d{1,2}(?::\d{2})?(?:\s*[ap]m)?\s*-\s*(?:\d{1,2}(?::\d{2})?\s*(?:[ap]m)?|midnite|midnight)\b", ""),   # "Drinkin Lincolns 11pm-1am"
    (r"(?i)^\s*\d{1,2}\s*-\s*\d{1,2}\s+|^\s*\d{1,2}\s*p\s*$", ""),      # "7-9 Absolution Train"
    (r"(?i)\s+booking (?:the )?night$|^i am\s+(?=\w+ booking)|\s+pending$|\s*\(mardis? gras\?\)$|\s*\(two sets\)$|\s*\?$", ""),
    (r"^\s*[-\u2013]\s*", ""),
    (r"(?i)^(reggae)\?\s+", ""),
)]
_CREW = _re.compile(r"\s*\((?:Christopher|Joel|Mack|Dave|Peace|A\. Gomez|\d)\)$")   # Carousel's bartender or a repeat count, not the act
_ONE_ACT = {"Little Longhorn Saloon", "Carousel Lounge", "Sahara Lounge", "Continental Club", "Continental Club Gallery", "C-Boy's Heart & Soul"}
_NAME_FIX = {"Carhole": "Carehole", "Pierre & s Nightcats": "Pierre & the Night Cats", "Emory & The Stiches": "Emory & The Stitches",
             "Jesse Jay Harrris": "Jesse Jay Harris", "Old School Old School": "Old School", "Jimmy Reed Dance Pary with Johnny Nicholas & the Hidden Charms":
             "Jimmy Reed Dance Party with Johnny Nicholas & the Hidden Charms"}


def tidy_title(title, venue=""):
    """(title, age) as it should be published; ('', '') when the line names no act (a staff note, 'PENDING')."""
    t = _re.sub(r"\s+", " ", title or "").strip()
    age, m = "", _AGE_TAIL.search(t)
    while m and m.start() > 0:
        age, t = age or (m.group(1) + "+" if m.group(1) in ("18", "21") else ""), t[:m.start()].strip()
        m = _AGE_TAIL.search(t)
    t = _TAILS.sub("", _TAILS.sub("", _re.sub(r"(?i)^the stage at sxsw\s*-\s*", "", _PRESENTER.sub("", t))))
    if venue in _ONE_ACT:
        acts = []
        for a in _re.split(r",\s+(?![^(]*\))", t):
            if _STAFF.search(a):
                continue
            for rx, new in _ACT_FIX:
                a = rx.sub(new, a).strip()
            a = _CREW.sub("", a).strip()
            if a and not _STAFF.search(a) and not _re.fullmatch(r"(?i)[\W\d]*|early|late", a) and a.lower() not in [x.lower() for x in acts]:
                acts.append(_NAME_FIX.get(a, a))
        t = ", ".join(acts)
    return (_NAME_FIX.get(t, t) if t and not _STAFF.search(t) else ""), age


def _norm(t):
    return _re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def tidy(rows):
    """Clean every title, drop lines that name no act, and join one show listed twice by two sources: same room, same
    night, one title beginning with (or naming) the other's headliner, start times within two hours."""
    out, nights = [], {}
    for r in rows:
        t, age = tidy_title(r.get("title"), r.get("venue"))
        if not t:
            continue
        r["title"] = t
        if age and not (r.get("age") or "").strip():
            r["age"] = age
        nights.setdefault((r.get("venue"), r.get("date")), []).append(r)
    head = lambda r: _norm(_re.split(r"(?i)\s*(?:\(|:|\bw/|\bwith\b|\bfeat|\s[-\u2013]\s|,)", r["title"])[0])
    for (venue, _d), rs in nights.items():
        kept = []
        for r in sorted(rs, key=lambda x: -len(x["title"])):
            h = head(r)
            twin = next((k for k in kept if len(h) >= 5 and _near(k.get("time"), r.get("time")) and (h == head(k) or _norm(k["title"]).startswith(h + " ") or (venue == "Radio/East" and h == _norm(r["title"]) and f" {h} " in f" {_norm(k['title'])} "))), None)
            if twin is None:
                kept.append(r)
                continue
            for f in ("time", "imageUrl", "ticketUrl", "age", "price", "contentType", "actsV", "about"):
                if r.get(f) and not twin.get(f):
                    twin[f] = r[f]
        out += kept
    return out


def _near(a, b):
    def mins(t):
        m = _re.match(r"(\d{1,2}):(\d{2})\s*([AP])M", t or "")
        return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3) == "P" else 0)) * 60 + int(m.group(2))
    x, y = mins(a), mins(b)
    return x is None or y is None or abs(x - y) <= 120


def _sqs(venue, url):
    """A Squarespace events collection (?format=json)."""
    def read(t, d):
        rows = _sv()._sqs_json_rows(t, d, venue, url, skip=_NOT_SHOW)
        for r in rows:
            r["title"] = _re.sub(r"\s+", " ", r["title"]).strip()
            if _LAUGHS.search(r["title"]):
                r["contentType"] = "comedy"
        return rows
    return read


def _gcal(venue, url):
    return lambda t, d: _sv()._gcal_venue(t, d, venue, url, skip=_NOT_SHOW, repeat_days=45)


# Waterloo Records: its store-events blog, read from the blog's own feed. A title says it all: "THE WELL In-Store
# Performance & Record Signing at Waterloo: Thursday, October 1st at 5:00pm". The date has no year; the post's own
# date settles it. Signings with no playing, broadcasts and trivia are left out.
_WATERLOO = _re.compile(r"(?i)^(.+?)\s+(?:live\s+)?at waterloo(?: records)?\s*[:,-]?\s*((?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+[a-z]+\s+\d{1,2})(?:st|nd|rd|th)?\b(.*)$")


def parse_waterloo(text, today):
    import datetime as _dt
    items = []
    for e in _soup(_re.sub(r"^\s*<\?xml[^>]*>", "", text or "")).find_all("entry"):
        m = _WATERLOO.match(_txt(e.find("title")))
        if not m:
            continue
        name = m.group(1).strip(" -:")
        if _re.search(r"(?i)\b(broadcast|trivia|bingo|cancell?ed|postponed)\b", name) or (
                _re.search(r"(?i)\bsigning\b", name) and not _re.search(r"(?i)\bperform|\blive\b|\bplay", name)):
            continue
        try:
            posted = _dt.date.fromisoformat(_txt(e.find("published"))[:10])
        except ValueError:
            posted = today
        ln = e.find("link")
        pic = _re.search(r"https://cdn\.shopify\.com/[^\s\"'<>&]+?\.(?:jpe?g|png|webp)", str(e.find("content") or ""))
        items.append(("Waterloo Records", _day(m.group(2), posted), _clock(m.group(3)), name,
                      (ln.get("href") if ln else "") or "https://waterloorecords.com/blogs/store-events", pic.group(0) if pic else "", "", "", ""))
    return _rows(items, today)


SOURCES = [
    {"name": "Banger's (browser)", "parser": parse_bangers, "browser": True, "urls": ["https://www.bangersaustin.com/pages/event-calendar"]},
    {"name": "The ABGB (SpotHopper)", "parser": _spothopper("The ABGB"), "urls": ["https://www.spothopperapp.com/api/spots/60189/events"]},
    {"name": "Copper Shot Distillery (SpotHopper)", "parser": _spothopper("Copper Shot Distillery"),
     "urls": ["https://www.spothopperapp.com/api/spots/67187/events"]},
    {"name": "Infamous Brewing (SpotHopper)", "parser": _spothopper("Infamous Brewing"), "urls": ["https://www.spothopperapp.com/api/spots/205887/events"]},
    {"name": "Hudson's on Mercer (SpotHopper)", "parser": _spothopper("Hudson's on Mercer"), "urls": ["https://www.spothopperapp.com/api/spots/553187/events"]},
    {"name": "Carousel Lounge (Tribe REST)", "parser": _tribe("Carousel Lounge", "https://carousellounge.com/"),
     "urls": ["https://carousellounge.com/wp-json/tribe/events/v1/events?per_page=50&page=%d" % n for n in (1, 2, 3)]},
    {"name": "Guero's Oak Garden (Tribe REST)", "parser": _tribe("Guero's Oak Garden", "https://gueros.com/"),
     "urls": ["https://gueros.com/wp-json/tribe/events/v1/events?per_page=50"]},
    # Jan 1 2027: its page (read in Chrome) says "No upcoming events at this time"; the last one listed was Dec 31.
    {"name": "Evangeline Cafe (browser)", "parser": parse_evangeline, "browser": True, "may_be_empty": True,
     "urls": ["https://www.evangelinecafe.com/events"]},
    {"name": "Pershing Hall (Prekindle)", "parser": lambda t, d: parse_radio(t, d, {"Pershing Hall": "Pershing Hall"}, "https://thepershing.com/calendar/"),
     "urls": ["https://www.prekindle.com/api/events/organizer/-2852852648763447191"]},
    {"name": "Cactus Cafe (UT events)", "parser": parse_cactus,
     "urls": ["https://universityunions.utexas.edu/events?location=40&page=%d" % n for n in range(5)], "fallback_urls": ["https://cactuscafe.org/events"]},
    {"name": "Vulcan Gas Company", "parser": parse_vulcan, "urls": ["https://www.vulcanatx.com/"]},
    {"name": "Donn's Depot (EventON)", "parser": parse_donns, "browser": {"settle_s": 6, "click_next": "#evcal_next", "times": 5, "busy": ".evo_loading_bar_holder"},
     "urls": ["https://donnsdepot.com/event-schedule/"], "fallback_urls": ["https://donnsdepot.com/"]},
    {"name": "Still Austin Whiskey", "parser": parse_stillaustin, "urls": ["https://www.stillaustin.com/live-music"]},
    {"name": "Jester King Brewery", "parser": parse_jesterking, "urls": ["https://jesterkingbrewery.com/events-calendar"]},
    {"name": "The Far Out Lounge (browser)", "parser": parse_farout, "browser": True, "urls": ["https://www.thefaroutaustin.com/events.html"]},
    {"name": "Meanwhile Brewing", "parser": parse_meanwhile, "may_be_empty": True, "urls": ["https://www.meanwhilebeer.com/events"]},
    {"name": "Waterloo Records (store-events feed)", "parser": parse_waterloo, "may_be_empty": True, "urls": ["https://waterloorecords.com/blogs/store-events.atom"]},
    {"name": "Kick Butt Coffee", "parser": parse_kickbutt, "urls": ["https://kickbuttcoffee.com/"]},
    {"name": "The Hideout Theatre", "parser": parse_hideout,
     "urls": ["https://www.hideouttheatre.com/calendar"] + ["https://www.hideouttheatre.com/calendar/?mo=%d&yr=%s" % (int(m[5:7]), m[:4]) for m in _months(2)[1:]]},
    {"name": "Batch (Squarespace)", "parser": _sqs("Batch", "https://www.batchatx.com/new-events"), "urls": ["https://www.batchatx.com/new-events?format=json"]},
    {"name": "Mayfair (Squarespace)", "parser": _sqs("Mayfair", "https://www.mayfairaustin.com/upcomingevents"), "urls": ["https://www.mayfairaustin.com/upcomingevents?format=json"]},
    {"name": "San Jac Saloon (Google Calendars)", "parser": _gcal("San Jac Saloon", "https://www.sanjacsaloon.com/events"),
     "urls": ["https://calendar.google.com/calendar/ical/sanjacsaloon%40gmail.com/public/basic.ics",
              "https://calendar.google.com/calendar/ical/mfgm3bii42jvfbluljkje8p2b0%40group.calendar.google.com/public/basic.ics"]},
    {"name": "The Velveeta Room (SeatEngine)", "parser": lambda t, d: parse_capcity(t, d, "The Velveeta Room", "https://www.thevelveetaroom.com/"),
     "urls": ["https://the-velveeta-room-the-velveeta-room.seatengine.com/events"]},
    {"name": "Monks Jazz (Turntable)", "parser": lambda t, d: parse_parker(t, d, "Monks Jazz Club", "https://tickets.monksjazz.com", ""), "urls": ["https://tickets.monksjazz.com/"]},
    {"name": "Hotel Vegas (DICE venue page)", "parser": parse_hotelvegas, "urls": ["https://dice.fm/venue/hotel-vegas-d89q"]},
    {"name": "Sagebrush (SpotHopper)", "parser": parse_sagebrush, "urls": [_SAGE_API, _SAGE_API + "?page=2"]},
    {"name": "Broken Spoke (typed list)", "parser": parse_brokenspoke, "urls": ["https://www.brokenspokeaustintx.net/events-calendar"]},
    {"name": "Continental Club (Timely)", "parser": parse_continental, "browser": True,
     "urls": ["https://events.timely.fun/74avt53i/?venues=678194628&nofilters=1"]},
    {"name": "Continental Club Gallery (Timely)", "parser": parse_gallery, "browser": True,
     "urls": ["https://events.timely.fun/74avt53i/?nofilters=1"]},
    {"name": "C-Boy's Heart & Soul (Timely)", "parser": parse_cboys, "browser": True,
     "urls": ["https://events.timely.fun/r5bk3h1a/"]},
    {"name": "Radio Coffee / Radio/East / Rosewood (Prekindle)", "parser": parse_radio,
     "urls": ["https://www.prekindle.com/api/events/organizer/-2852852648538121270"]},
    {"name": "Sahara Lounge (month grid)", "parser": parse_sahara, "tls": True,
     "urls": ["https://www.brownbearsw.com/cal/sahara?Date=" + m for m in _months(3)]},
    {"name": "Cap City Comedy Club (SeatEngine)", "parser": parse_capcity, "urls": ["https://www.capcitycomedy.com/events"]},
    {"name": "Comedy Mothership (list read in Chrome)", "parser": parse_mothership, "file": True, "urls": ["mothership.json"]},
    {"name": "State Theatre + Paramount Theatre (list read in Chrome)", "parser": parse_paramount, "file": True, "urls": ["paramount.json"]},
    {"name": "Sunset Strip Comedy Club (browser)", "parser": parse_sunset, "browser": {"settle_s": 15}, "urls": ["https://www.sunsetstripatx.com/events"]},
    {"name": "East Austin Comedy Club (seat counts)", "parser": parse_eastaustin, "urls": _eac_urls()},
    {"name": "ColdTowne Theater (browser)", "parser": parse_coldtowne, "browser": {"settle_s": 6, "click_next": ".wpgb-load-more", "times": 2},
     "urls": ["https://coldtownetheater.com/live-shows/"]},
    {"name": "Fallout Theater", "parser": parse_fallout, "tls": True, "patchy": True, "urls": ["https://falloutcomedy.com/comedy-shows/", _FALLOUT_EB]},
    {"name": "Esther's Follies", "parser": parse_esthers, "urls": ["https://www.esthersfollies.com/"]},
    {"name": "ComedySportz Austin", "parser": parse_comedysportz,
     "urls": ["https://3common.com/partner/events?referral_code=comedysportzaustin&filter=upcoming&sort=start&direction=asc&page=0&limit=50"]},
    {"name": "The Green Room", "parser": parse_greenroom, "patchy": True, "urls": ["https://www.thegreenroom-austin.com/tickets"]},
    {"name": "Gnar Bar", "parser": parse_gnarbar, "tls": True, "urls": ["https://www.gnarbaratx.com/pages/events"]},
    {"name": "Don't Tell Comedy", "parser": parse_donttell, "tls": True, "may_be_empty": True, "urls": ["https://www.donttellcomedy.com/cities/austin/"]},
    {"name": "The Creek and the Cave (calendar)", "parser": parse_creek, "urls": ["https://creekandcave.com/calendar"]},
    {"name": "Resound Presents (all rooms)", "parser": parse_resound, "urls": ["https://www.resoundpresents.com/"]},
    {"name": "Saxon Pub (Tribe REST)", "parser": _tribe("Saxon Pub", "https://thesaxonpub.com/"), "tls": True,
     "urls": ["https://thesaxonpub.com/wp-json/tribe/events/v1/events?per_page=50&page=%d" % n for n in range(1, 3)]},
    {"name": "Flamingo Cantina (Tribe REST)", "parser": _tribe("Flamingo Cantina", "https://flamingocantina.com/calendar/list/"),
     "urls": ["https://flamingocantina.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Elephant Room (Bandzoogle)", "parser": lambda t, d: _bandzoogle(t, d, "Elephant Room", "https://www.elephantroom.com"),
     "urls": ["https://www.elephantroom.com/calendar"]},
    {"name": "Sam's Town Point (Bandzoogle)", "parser": lambda t, d: _bandzoogle(t, d, "Sam's Town Point", "https://www.samstownpointatx.com"),
     "urls": ["https://www.samstownpointatx.com/calendar"]},
    {"name": "Kingdom (RHP)", "parser": lambda t, d: _rhp(t, d, "Kingdom", "kingdom-nightclub"), "urls": ["https://kingdomnightclub.com/events/"]},
    {"name": "Come and Take It Live (RHP)", "parser": lambda t, d: _rhp(t, d, "Come and Take It Live", "come-and-take-it-live"),
     "urls": ["https://comeandtakeitproductions.com/"]},
    {"name": "Parker Jazz Club (Turntable)", "parser": parse_parker, "urls": ["https://parker-jazz.turntabletickets.com/"]},
    {"name": "Chess Club (events)", "parser": parse_chessclub, "urls": ["https://www.chessclubaustin.com/"]},
    {"name": "Little Longhorn Saloon (Google Calendar)",
     "parser": lambda t, d: _sv()._gcal_venue(t, d, "Little Longhorn Saloon", "https://www.thelittlelonghornsaloon.com/music-calendar",
                                              skip=_BZ_SKIP, repeat_days=45),
     "urls": ["https://calendar.google.com/calendar/ical/littlelonghorncalendar%40gmail.com/public/basic.ics"]},
]

# Pages the Actions runner saves to austin/captures/ (the sandbox can't reach venue sites).
_HOME = [
    ("mohawk", "https://mohawkaustin.com/"), ("resound", "https://www.resoundpresents.com/"),
    ("antones", "https://antonesnightclub.com/"), ("stubbs", "https://www.stubbsaustin.com/"),
    ("acllive", "https://www.acllive.com/"), ("scootinn", "https://www.scootinnaustin.com/"),
    ("emos", "https://www.emosaustin.com/"), ("elephant", "https://www.elephantroom.com/calendar"),
    ("parker", "https://parker-jazz.turntabletickets.com/"), ("flamingo", "https://www.flamingocantina.com/"),
    ("kingdom", "https://www.kingdomnightclub.com/"), ("continental", "https://continentalclub.com/austin"),
    ("continental-tickets", "https://continentalclub.com/austintickets"), ("cboys", "https://www.cboys.com/"),
    ("cboys-cal", "https://www.cboys.com/calendar"), ("saxon", "https://thesaxonpub.com/"),
    ("brokenspoke", "https://www.brokenspokeaustintx.net/"), ("holeinthewall", "https://www.holeinthewallaustin.com/"),
    ("hotelvegas", "https://www.texashotelvegas.com/"), ("whitehorse", "https://www.thewhitehorseaustin.com/"),
    ("sahara", "https://www.saharalounge.com/"), ("radioeast", "https://www.radioeastaustin.com/"),
    ("radiocoffee", "https://www.radiocoffeeandbeer.com/"), ("samstown", "https://www.samstownpointatx.com/"),
    ("sagebrush", "https://www.sagebrushtexas.com/"), ("farout", "https://www.thefaroutaustin.com/"),
    ("comeandtakeit", "https://comeandtakeitproductions.com/"), ("longhorn", "https://www.thelittlelonghornsaloon.com/"),
    ("uhh", "https://www.unitedheritagehall.com/"), ("capcity", "https://www.capcitycomedy.com/"),
    ("creekcave", "https://creekandcave.com/"), ("mothership", "https://comedymothership.com/shows"),
    ("chessclub", "https://www.chessclubaustin.com/"), ("thirteenth", "https://www.the13thflooraustin.com/"),
]
# Round 1 (_HOME, Dec 29 2026) is done: its copies are what the readers above were written on. Round 2 is the
# rooms whose first page held no calendar.
SHORT_HORIZON_OK = {
    "Batch": "2027-01-01: own Squarespace list (runner coverage capture) has 34 upcoming, last Jan 30; every music night is in the feed",
    "Broken Spoke": "2027-01-01: its typed list (runner coverage capture) holds January 2027 only, no later month",
    "Gnar Bar": "2026-12-31: a weekly schedule with no dates on its own page, so four weeks are listed",
}

# Every reader is written, so nothing to capture; add ("name", "url"[, "browser"]) here to look at a new site.
# Round 6 (Nick, Dec 29 2026: "Is 52 venues really all there is?"): the rooms the first list left out.
CAPTURE = [
]
