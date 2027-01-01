"""Seattle: the city file for build_city.py (phase 1, data only -- Dec 14 2026).

Nick: "expansion minded -- start working on getting Seattle." Nothing here
touches Portland: build_shows.py / scrape_venues.py are imported for their
shared readers and passes, and everything Seattle writes goes to seattle/.

What a city file holds:
  KEY, LABEL, TZ          -- folder name, display name
  CENTER, RADIUS          -- the Ticketmaster pull (miles; see RADIUS below)
  VENUES                  -- canonical room name -> (neighborhood, address, home page)
  TM_ALIASES              -- Ticketmaster's spelling -> canonical name
  neighborhood(...)       -- a room we have no row for: ZIP / city -> neighborhood
  SOURCES                 -- the venue's own feeds (same shape as scrape_venues.SOURCES)
  CAPTURE                 -- pages the Actions runner saves to seattle/captures/ so
                             readers can be written against real copies (the dev
                             sandbox can't reach venue sites)

The research behind VENUES and the source plan is plan/seattle-venues.md.
"""

KEY = "seattle"
LABEL = "Seattle"
# Every city gets Portland's features (Dec 17 2026, Nick: "same every new city"): its path on the site, its
# state for page text, whether search engines may list it yet, and its big rooms for Nick's Picks.
BASE = "/seattle"
REGION = "WA"
LISTED = True           # open to search engines from the day Nick opens Seattle (was unlisted since Dec 17 2026)
# Resale (Vivid via Impact): only catalog rows with a Seattle-area ZIP, plus the catalog's spellings of our rooms
# where the loose match can't tell (Dec 17 2026, Nick: "make sure second market tickets ... are wired in").
VIVID_ZIPS = ("980", "981", "982", "983", "984", "985", "988")
VIVID_ALIASES = {
    "Showbox at the Market": "The Showbox",
    "The Showbox at the Market": "The Showbox",
    "Showbox SODO": "Showbox SoDo",
    "Jazz Alley": "Dimitriou's Jazz Alley",
    "Benaroya Hall - Taper Auditorium": "Taper Auditorium",
    "Benaroya Hall - S. Mark Taper Foundation Auditorium": "Taper Auditorium",
    "WaMu Theater at Lumen Field Event Center": "WaMu Theater",
    "5th Avenue Theatre": "The 5th Avenue Theatre",
    "Rialto Theater Tacoma": "Rialto Theater",
    "Cannonball Arts Center": "Cannonball Arts",
}
PICK_ROOMS = {
    "Climate Pledge Arena", "WaMu Theater", "Paramount Theatre", "The Moore Theatre", "The Neptune Theatre",
    "The Showbox", "Showbox SoDo", "Benaroya Hall", "The Crocodile", "Neumos", "Tractor Tavern",
    "El Corazon", "Nectar Lounge", "Hidden Hall", "Dimitriou's Jazz Alley", "The Triple Door",
    "Marymoor Park", "Chateau Ste. Michelle", "White River Amphitheatre", "Lumen Field", "T-Mobile Park",
}
# TONIGHT posts: rooms by size, biggest first (the picks weigh room and fans together; comedy only in the first row).
TONIGHT_ROOMS = [
    ["Climate Pledge Arena", "Lumen Field", "T-Mobile Park", "WaMu Theater", "Paramount Theatre", "White River Amphitheatre",
     "Marymoor Park", "Chateau Ste. Michelle", "Benaroya Hall"],
    ["The Moore Theatre", "The Neptune Theatre", "Showbox SoDo", "The Showbox", "The Crocodile"],
    ["Neumos", "Tractor Tavern", "El Corazon", "Nectar Lounge", "Hidden Hall", "The Triple Door", "Dimitriou's Jazz Alley"],
    ["Barboza", "The Funhouse", "Chop Suey", "High Dive", "Sunset Tavern", "Central Saloon", "The Royal Room", "Substation"],
]
TONIGHT_COLORS = ((106, 75, 184), (51, 32, 107))   # Seattle's purple
TONIGHT_ACCENT = (230, 207, 154)
CENTER = "47.6062,-122.3321"     # downtown Seattle
# 25 miles reaches Bellevue/Redmond/Kirkland/Woodinville, Renton and Lynnwood,
# and stops short of Tacoma (32 mi) and Everett (25-27 mi: the edge). The
# probe (build_city.py seattle --probe) prints the counts at 15/25/35 so the
# radius is chosen on numbers; see seattle/probe.json.
RADIUS = 25
MIN_SHOWS = 450         # the feed canary's floor: about half a normal night's 980

# Feed health (Dec 31 2026): rooms checked on their own site and found fine, each with a dated reason of what was
# seen there. Same meaning as Portland's lists in scrape_venues.py; the daily repair task adds to them.
SHORT_HORIZON_OK = {}
STALE_OK = {}
SEASONAL_VENUES = {"Remlinger Farms", "Chateau Ste. Michelle", "Marymoor Park", "White River Amphitheatre", "Dune Peninsula"}

# name -> (neighborhood, address, home page). Addresses: venue sites / listings,
# Dec 2026. "?" in plan/seattle-venues.md marks the ones still to confirm.
VENUES = {
    # --- AEG / Showbox Presents
    "The Showbox": ("Downtown", "1426 1st Ave, Seattle, WA 98101", "https://www.showboxpresents.com/"),
    "Showbox SoDo": ("SoDo", "1700 1st Ave S, Seattle, WA 98134", "https://www.showboxpresents.com/"),
    # --- Seattle Theatre Group
    "Paramount Theatre": ("Downtown", "911 Pine St, Seattle, WA 98101", "https://www.stgpresents.org/"),
    "The Moore Theatre": ("Belltown", "1932 2nd Ave, Seattle, WA 98101", "https://www.stgpresents.org/"),
    "The Neptune Theatre": ("U District", "1303 NE 45th St, Seattle, WA 98105", "https://www.stgpresents.org/"),
    # --- big rooms
    "Climate Pledge Arena": ("Queen Anne", "334 1st Ave N, Seattle, WA 98109", "https://climatepledgearena.com/"),
    "WaMu Theater": ("SoDo", "800 Occidental Ave S, Seattle, WA 98134", "https://www.lumenfield.com/"),
    "Lumen Field": ("SoDo", "800 Occidental Ave S, Seattle, WA 98134", "https://www.lumenfield.com/"),
    "T-Mobile Park": ("SoDo", "1250 1st Ave S, Seattle, WA 98134", "https://www.mlb.com/mariners/ballpark"),
    "Benaroya Hall": ("Downtown", "200 University St, Seattle, WA 98101", "https://www.seattlesymphony.org/"),
    "Town Hall Seattle": ("First Hill", "1119 8th Ave, Seattle, WA 98101", "https://townhallseattle.org/"),
    "McCaw Hall": ("Queen Anne", "321 Mercer St, Seattle, WA 98109", "https://www.mccawhall.com/"),
    # --- clubs
    "Neumos": ("Capitol Hill", "925 E Pike St, Seattle, WA 98122", "https://www.neumos.com/"),
    "Barboza": ("Capitol Hill", "925 E Pike St, Seattle, WA 98122", "https://www.thebarboza.com/"),
    "The Crocodile": ("Belltown", "2505 1st Ave, Seattle, WA 98121", "https://www.thecrocodile.com/"),
    "Chop Suey": ("Capitol Hill", "1325 E Madison St, Seattle, WA 98122", "https://chopsuey.com/"),
    "Tractor Tavern": ("Ballard", "5213 Ballard Ave NW, Seattle, WA 98107", "https://www.tractortavern.com/"),
    "Sunset Tavern": ("Ballard", "5433 Ballard Ave NW, Seattle, WA 98107", "https://sunsettavern.com/"),
    # Nick tapped "Add all four rooms" on Dec 31 2026: Conor Byrne, Slim's, Black Lodge, Blue Moon.
    "Conor Byrne Pub": ("Ballard", "5140 Ballard Ave NW, Seattle, WA 98107", "https://conorbyrnepub.com/"),
    "Slim's Last Chance": ("Georgetown", "5606 1st Ave S, Seattle, WA 98108", "https://www.slimslastchance.com/"),
    "Black Lodge": ("Eastlake", "429 Eastlake Ave E, Seattle, WA 98109", "https://theveraproject.org/blacklodge/"),
    "Blue Moon Tavern": ("U District", "712 NE 45th St, Seattle, WA 98105", "https://www.thebluemoonseattle.com/"),
    "Clock-Out Lounge": ("Beacon Hill", "4864 Beacon Ave S, Seattle, WA 98108", "https://clockoutlounge.com/"),
    "El Corazon": ("Eastlake", "109 Eastlake Ave E, Seattle, WA 98109", "https://www.elcorazonseattle.com/"),
    "The Funhouse": ("Eastlake", "109 Eastlake Ave E, Seattle, WA 98109", "https://www.elcorazonseattle.com/"),
    "Nectar Lounge": ("Fremont", "412 N 36th St, Seattle, WA 98103", "https://www.nectarlounge.com/"),
    "High Dive": ("Fremont", "513 N 36th St, Seattle, WA 98103", "https://highdiveseattle.com/"),
    "Hidden Hall": ("Fremont", "400 N 35th St, Seattle, WA 98103", "https://www.hiddenhall.com/"),
    "Add-a-Ball": ("Fremont", "315 N 36th St, Seattle, WA 98103", "https://www.addaball.com/"),
    "Fremont Abbey": ("Fremont", "4272 Fremont Ave N, Seattle, WA 98103", "https://fremontabbey.org/"),
    "Sea Monster Lounge": ("Wallingford", "2202 N 45th St, Seattle, WA 98103", "https://www.seamonsterlounge.com/"),
    "Little Red Hen": ("Green Lake", "7115 Woodlawn Ave NE, Seattle, WA 98115", "https://www.littleredhen.com/"),
    "Darrell's Tavern": ("Shoreline", "18041 Aurora Ave N, Shoreline, WA 98133", "https://darrellstavern.com/"),
    "The Rabbit Box": ("Downtown", "94 Pike St, Seattle, WA 98101", "https://www.therabbitboxseattle.com/"),
    "Egan's Ballard Jam House": ("Ballard", "1707 NW Market St, Seattle, WA 98107", "https://www.ballardjamhouse.com/"),
    "Substation": ("Ballard", "645 NW 45th St, Seattle, WA 98107", "https://www.substationseattle.com/"),
    "The Royal Room": ("Columbia City", "5000 Rainier Ave S, Seattle, WA 98118", "https://theroyalroomseattle.com/"),
    "Columbia City Theater": ("Columbia City", "4916 Rainier Ave S, Seattle, WA 98118", "https://columbiacitytheater.com/"),
    "Easy Street Records": ("West Seattle", "4559 California Ave SW, Seattle, WA 98116", "https://easystreetonline.com/"),
    "Skylark Cafe": ("West Seattle", "3803 Delridge Way SW, Seattle, WA 98106", "https://www.skylarkcafe.com/"),
    "Central Saloon": ("Pioneer Square", "207 1st Ave S, Seattle, WA 98104", "https://www.centralsaloon.com/"),
    "Comedy Underground": ("Pioneer Square", "109 S Washington St, Seattle, WA 98104", "https://www.comedyunderground.com/"),
    "Emerald City Comedy Club": ("Capitol Hill", "210 Broadway E, Seattle, WA 98102", "https://www.emeraldcitycomedy.com/"),
    "Unexpected Productions": ("Downtown", "1428 Post Alley, Seattle, WA 98101", "https://www.unexpectedproductions.org/"),
    "Laughs Comedy Club": ("U District", "5220 Roosevelt Way NE, Seattle, WA 98105", "https://www.laughscomedyclub.com/"),
    "Dimitriou's Jazz Alley": ("Belltown", "2033 6th Ave, Seattle, WA 98121", "https://www.jazzalley.com/"),
    "The Triple Door": ("Downtown", "216 Union St, Seattle, WA 98101", "https://thetripledoor.net/"),
    "The Vera Project": ("Queen Anne", "305 Harrison St, Seattle, WA 98109", "https://theveraproject.org/"),
    "Q Nightclub": ("Capitol Hill", "1426 Broadway, Seattle, WA 98122", "https://www.qnightclub.com/"),
    "Kremwerk": ("Downtown", "1809 Minor Ave, Seattle, WA 98101", "https://www.kremwerk.com/"),
    "Washington Hall": ("Central District", "153 14th Ave, Seattle, WA 98122", "https://washingtonhall.org/"),
    # The Crocodile building (2505 1st Ave): the hotel and the basement room that replaced Madame Lou's / Here-After.
    "Bottlerocket Social Hall": ("Belltown", "2505 1st Ave, Seattle, WA 98121", "https://calendar.thecrocodile.com/"),
    "Hotel Crocodile": ("Belltown", "2505 1st Ave, Seattle, WA 98121", "https://www.thehotelcrocodile.com/"),
    "Belltown Yacht Club": ("Belltown", "2320 1st Ave, Seattle, WA 98121", "https://calendar.thecrocodile.com/"),
    # --- outside the city, inside the radius
    "Marymoor Park": ("Redmond", "6046 W Lake Sammamish Pkwy NE, Redmond, WA 98052", "https://www.marymoorlive.com/"),
    "Chateau Ste. Michelle": ("Woodinville", "14111 NE 145th St, Woodinville, WA 98072", "https://www.ste-michelle.com/"),
    "White River Amphitheatre": ("Auburn", "40601 Auburn Enumclaw Rd, Auburn, WA 98092", "https://www.whiteriveramphitheatre.com/"),
}

# Ticketmaster's spellings -> the canonical names above. Anything not listed
# keeps Ticketmaster's name (cleaned by clean_tm_venue below).
TM_ALIASES = {
    "Angel Of The Winds Arena": "Angel of the Winds Arena", "McMenamins Elks Temple": "Spanish Ballroom",
    "Bottlerocket Social Hall Seattle": "Bottlerocket Social Hall",
    "Showbox at the Market": "The Showbox",
    "The Showbox at the Market": "The Showbox",
    "Showbox": "The Showbox",
    "Showbox SODO": "Showbox SoDo",
    "Paramount Theatre - WA": "Paramount Theatre",
    "Paramount Theatre-WA": "Paramount Theatre",
    "Moore Theatre": "The Moore Theatre",
    "Neptune Theatre": "The Neptune Theatre",
    "Neumo's": "Neumos",
    "Neumos Crystal Ball Reading Room": "Neumos",
    "The Crocodile - Seattle": "The Crocodile",
    "Crocodile": "The Crocodile",
    "Tractor": "Tractor Tavern",
    "The Tractor Tavern": "Tractor Tavern",
    "The Sunset Tavern": "Sunset Tavern",
    "Sunset Tavern - Seattle": "Sunset Tavern",
    "High Dive - Seattle": "High Dive",
    "El Corazon - Seattle": "El Corazon",
    "El Corazón": "El Corazon",
    "Funhouse": "The Funhouse",
    "Jazz Alley": "Dimitriou's Jazz Alley",
    "Triple Door": "The Triple Door",
    "Royal Room": "The Royal Room",
    "Laughs Comedy Spot": "Laughs Comedy Club",
    "Comedy Underground - Seattle": "Comedy Underground",
    "WAMU Theater": "WaMu Theater",
    "WaMu Theater at Lumen Field Event Center": "WaMu Theater",
    "Climate Pledge Arena - Seattle": "Climate Pledge Arena",
    "Marymoor Park Concerts": "Marymoor Park",
    "Marymoor Live": "Marymoor Park",
    "Chateau Ste Michelle Winery": "Chateau Ste. Michelle",
    "Chateau Ste. Michelle Winery": "Chateau Ste. Michelle",
    "Federal Way Performing Arts and Event Center": "Federal Way PAEC",
}

# Seattle ZIP -> neighborhood (the room's own ZIP when it has no VENUES row).
# Coarse on purpose: a ZIP spans several neighborhoods, so this names the one
# most of its music rooms sit in; VENUES rows always win.
ZIP_HOODS = {
    "98101": "Downtown", "98104": "Pioneer Square", "98154": "Downtown", "98164": "Downtown", "98174": "Downtown",
    "98121": "Belltown", "98102": "Capitol Hill", "98112": "Capitol Hill", "98122": "Capitol Hill",
    "98103": "Fremont", "98107": "Ballard", "98117": "Ballard", "98105": "U District",
    "98109": "Queen Anne", "98119": "Queen Anne", "98199": "Magnolia",
    "98115": "Green Lake", "98125": "Lake City", "98133": "Bitter Lake", "98177": "Broadview",
    "98134": "SoDo", "98108": "Georgetown", "98144": "Beacon Hill", "98118": "Columbia City",
    "98116": "West Seattle", "98126": "West Seattle", "98136": "West Seattle", "98106": "West Seattle",
    "98146": "White Center", "98168": "Tukwila", "98178": "Rainier Beach",
}


# Rooms left out for now (Dec 14 2026: the casino rooms across the water and south of the city).
EXCLUDE_VENUE = __import__("re").compile(r"(?i)\b(casino|suquamish|muckleshoot|tulalip|emerald queen)\b")


# Further Out (Dec 31 2026, Portland's rule): towns an hour or so away read from Ticketmaster, only at the rooms named
# here; their shows stay off the everyday feed. FAR_MAIN: big stages there that stay on the main page (Nick on
# Ridgefield's amphitheater). FAR_NEAR: smaller rooms past the suburbs, or a ferry away, already in the feed.
FAR_AREAS = [
    ("Tacoma", "47.2529,-122.4443", 8),
    ("Everett", "47.9790,-122.2021", 6),
    ("Bellingham", "48.7519,-122.4787", 8),
    ("Olympia", "47.0379,-122.9007", 8),
    ("George WA", "47.0959,-119.9827", 5),            # Gorge Amphitheatre
]
FAR_MAIN = {"Tacoma Dome", "Angel of the Winds Arena"}
FAR_ROOMS = {"Gorge Amphitheatre", "Mount Baker Theatre", "Wild Buffalo", "Historic Everett Theatre", "Washington Center for the Performing Arts", "Capitol Theater",
             "Pantages Theater", "Rialto Theater", "Temple Theatre", "Dune Peninsula", "Spanish Ballroom",
             "APEX Everett", "Emerald Queen Casino", "Airport Tavern"}
FAR_NEAR = {"Admiral Theatre", "Vashon Center for the Arts", "New Life Church", "Federal Way PAEC"}


def clean_tm_venue(name):
    """Ticketmaster's venue name -> canonical (alias table, then light cleanup)."""
    import re
    n = (name or "").strip()
    if n in TM_ALIASES:
        return TM_ALIASES[n]
    n2 = re.sub(r"\s*[-,]\s*(Seattle|WA|Seattle,\s*WA)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    """Neighborhood for a room: VENUES first, then its Seattle ZIP, then the
    town (Bellevue, Redmond, Tacoma...) for rooms outside the city."""
    if name in VENUES:
        return VENUES[name][0]
    z = (postal or "")[:5]
    if (city or "").strip().lower() in ("seattle", "") and z in ZIP_HOODS:
        return ZIP_HOODS[z]
    c = (city or "").strip()
    return c if c and c.lower() != "seattle" else (ZIP_HOODS.get(z, "") or "Seattle")


# The venue's own feeds. AEG's public JSON (the Stumptown Music Hall reader)
# is wired by build_city.py from the venue IDs the capture run finds on
# showboxpresents.com (seattle/probe.json "aeg_ids"); AEG_IDS here is the
# hand-confirmed list once known.
AEG_IDS = {}          # {"<venueId>": "The Showbox", ...} -- filled from the first capture
# ---- Town Hall Seattle (Tribe REST). Mostly talks, readings and civics nights; only the music is kept:
# a music word in the title or the event's own description, and never the Civics / Science series.
import re as _re
_TH_MUSIC = _re.compile(r"(?i)\b(concert|music|musician|jazz|orchestra|symphon|opera|quartet|trio|quintet|ensemble|choir|chorus|"
                        r"guitar|guitarist|pianist|piano|violin|cellist|singer|songwriter|band|sings?|vocalist|oud|global rhythms|son jarocho|bluegrass|folk)\b")
_TH_NOT = {"civics", "science"}
# The description has to say it's a performance; a book talk with a musician on stage is still a talk.
_TH_DESC = _re.compile(r"(?i)\b(concert|virtuoso|guitar|jazz|orchestra|orquesta|quartet|symphony|choir|evening of music|night of music|live music)\b")
_TH_TALK = _re.compile(r"(?i)\b(joins us to discuss|in conversation|discuss(es|ing)?|memoir|debut novel|new book|author of|reading from|lecture|panel)\b")


def parse_townhall(text, today):
    import json as _json, html as _h
    try:
        data = _json.loads(text)
    except Exception:
        return []
    def music(e):
        cats = {_h.unescape(c.get("name") or "").lower() for c in (e.get("categories") or [])}
        if cats & _TH_NOT:
            return False
        title = _h.unescape(e.get("title") or "")
        desc = _h.unescape(_re.sub(r"<[^>]+>", " ", e.get("description") or ""))[:600]
        if _TH_TALK.search(desc) or _TH_TALK.search(title):
            return False
        return bool(_TH_MUSIC.search(title) or _TH_DESC.search(desc))
    data["events"] = [e for e in data.get("events") or [] if music(e)]
    data.pop("next_rest_url", None)
    import scrape_venues as _sv
    return _sv._tribe_rows(_json.dumps(data), today, "Town Hall Seattle", "https://townhallseattle.org/events/")


def _sv():
    import scrape_venues
    return scrape_venues


def _clock(t):
    """'7:30pm' / '8 PM' / '20:00' -> '7:30 PM' (or '')."""
    m = _re.search(r"(?i)\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b", t or "")
    if m:
        return f"{int(m.group(1)) % 12 or 12}:{m.group(2) or '00'} {m.group(3).upper()}M"
    m = _re.search(r"\b(\d{1,2}):(\d{2})\b", t or "")
    if m:
        h = int(m.group(1)); return f"{h % 12 or 12}:{m.group(2)} {'AM' if h < 12 else 'PM'}"
    return ""


def _row(venue, date, tm, title, url, img="", age="", price="", tix=""):
    r = _sv()._batch_row(venue, date, tm, title, url, img, age)
    if price: r["price"] = price
    if tix and tix.startswith("http"): r["ticketUrl"] = tix
    return r


# ---- Nectar Lounge + Hidden Hall (one owner; Tixr). nectarlounge.com/events/calendar/ carries every event of
# both rooms as JSON-LD Events (103 on Dec 14 2026). startDate is UTC and is the DOORS time; the show time is
# in the description ("6pm show"), so that wins when it's there (the Oct 21 2026 educated-guess rule).
def parse_nectar(text, today):
    import json as _json, html as _h, datetime as _dt
    from zoneinfo import ZoneInfo
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    for blk in _re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', text or "", _re.S):
        try:
            data = _json.loads(blk)
        except Exception:
            continue
        for e in (data if isinstance(data, list) else [data]):
            if not isinstance(e, dict) or e.get("@type") not in ("Event", "MusicEvent"):
                continue
            room = ((e.get("location") or {}).get("name") or "").strip()
            if room not in ("Nectar Lounge", "Hidden Hall", "High Dive"):
                continue
            try:
                dt = _dt.datetime.fromisoformat(e.get("startDate")).astimezone(ZoneInfo("America/Los_Angeles"))
            except Exception:
                continue
            if not (today <= dt.date() <= horizon):
                continue
            title = _h.unescape(_h.unescape(e.get("name") or "")).replace("\\'", "'").strip()
            desc = _h.unescape(_re.sub(r"<[^>]+>", " ", _h.unescape(e.get("description") or ""))).replace("\\'", "'")
            m = _re.search(r"(?i)(\d{1,2}(?::\d{2})?\s*[ap]\.?m)\.?\s*(?:show|music|jam|start)", desc)
            tm = _clock(m.group(1)) if m else _clock(dt.strftime("%H:%M"))
            key = (dt.date().isoformat(), room, title.lower())
            if key in seen:
                continue
            seen.add(key)
            price = (e.get("offers") or {}).get("price")
            pr = ("$%d" % round(float(price))) if price not in (None, "", 0, "0") else ("Free" if _re.search(r"(?i)\bno cover\b", desc) else "")
            out.append(_row(room, dt.date().isoformat(), tm, title, VENUES.get(room, ("", "", "https://www.nectarlounge.com/"))[2],
                            e.get("image") or "", _sv()._norm_age(desc[:600]), pr, (e.get("offers") or {}).get("url") or e.get("url") or ""))
    return out


# ---- El Corazon + The Funhouse (one Webflow site): /calendar lists every show with headliners, supports,
# date, doors and show time, room and poster.
def parse_elcorazon(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out = []
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    soup = BeautifulSoup(text or "", "html.parser")
    def f(card, cls):
        x = card.select_one("." + cls)
        return x.get_text(" ", strip=True) if x and not x.select_one(".w-dyn-bind-empty") else ""
    for card in soup.select(".event-div-cal"):
        title = f(card, "title")
        try:
            d = _dt.datetime.strptime(f(card, "start-date"), "%B %d, %Y").date()
        except Exception:
            continue
        if not title or not (today <= d <= horizon):
            continue
        room = "The Funhouse" if "funhouse" in f(card, "venue").lower() else "El Corazon"
        sup = f(card, "calendar-supports")
        if sup and sup.lower() not in title.lower():
            title = f"{title} (w/ {sup})"
        a = card.select_one("a[href^='/shows/']")
        img = card.select_one(".event-image img")
        out.append(_row(room, d.isoformat(), _clock(f(card, "show-time-cal") or f(card, "doors-cal")), title,
                        "https://www.elcorazonseattle.com" + (a["href"] if a else "/calendar"), img["src"] if img else ""))
    return out


# ---- Neumos and Barboza (one owner, one AXS-skinned site each). /events shows 12 nights and a Load More button;
# the button's own address gives the whole list in one answer, a JSON string of the same markup (Dec 31 2026:
# Neumos 71 nights to September where we read 12, Barboza 52 of its own where we had 2 from Ticketmaster).
def _axs_list(host):
    return f"https://{host}/events/events_ajax/0?category=0&venue=0&team=0&exclude=&per_page=200&came_from=event-list-page"


def parse_barboza(text, today):
    return parse_neumos(text, today, "Barboza")


def parse_neumos(text, today, room="Neumos"):
    from bs4 import BeautifulSoup
    import datetime as _dt, json as _json
    out = []
    if (text or "").lstrip().startswith('"'):
        try:
            text = _json.loads(text)
        except Exception:
            pass
    soup = BeautifulSoup(text or "", "html.parser")
    for it in soup.select(".eventItem"):
        a = it.select_one("h3.title a")
        dd = it.select_one(".date[aria-label]")
        if not a or not dd:
            continue
        try:
            d = _dt.datetime.strptime(dd["aria-label"].strip(), "%B %d %Y").date()
        except Exception:
            continue
        if d < today:
            continue
        loc = it.select_one(".meta .location")   # Barboza's list also carries a night next door at Neumos
        if loc and loc.get_text(strip=True) and room.lower() not in loc.get_text(" ", strip=True).lower():
            continue
        if any((b.get("data-canceled") or "").lower() == "true" or _re.match(r"(?i)\s*(cancell?ed|postponed)\b", b.get_text())
               for b in it.select("a.tickets, .buttons a, .buttons span")):
            continue
        title = a.get_text(" ", strip=True)
        tag = it.select_one("h4.tagline")
        if tag and not _re.fullmatch(r"(?i)\s*(w/|with)?\s*(very )?(special guests?( tba)?)?[!.\s]*", tag.get_text(" ", strip=True)):
            title = f"{title} (w/ {_re.sub(r'(?i)^(w/|with)\s+', '', tag.get_text(' ', strip=True))})"
        t = it.select_one(".meta .time")
        tm = _clock(t.get_text(" ", strip=True) if t else "")
        img = it.select_one(".thumb img")
        tix = it.select_one("a.tickets")
        age = it.select_one(".meta .age")
        out.append(_row(room, d.isoformat(), tm, title, a["href"], img["src"] if img else "",
                        _sv()._norm_age(age.get_text(" ", strip=True)) if age else "", "", tix["href"] if tix else ""))
    return out


# ---- Little Red Hen (Green Lake): a hand-made monthly calendar table, one cell per day ("Information updated
# every Tuesday"); pages/cal.html is this month, pages/cal_next.html next month. Kept: the night's band (the
# line(s) before "$10 cover"), the Tuesday bluegrass jam, the Sunday Artist Showcase and Open Mic Jam.
# Not shows: karaoke, DJ nights, line-dance practice, dance lessons, game parties, CLOSED.
_LRH_NOISE = _re.compile(r"(?i)^(open early.*|seahawks.*|.*\bvs?c?\b.*(eagles|49ers|cowboys|rams).*|new years? eve|party with|\d{1,2}(:\d\d)?\s*(am|pm)\b.*|-+|closed|merry christmas)$")


def parse_littleredhen(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    soup = BeautifulSoup(text or "", "html.parser")
    m = _re.search(r"Entertainment Calendar\s*\|\s*([A-Za-z]+)\s+(\d{4})", soup.get_text(" "))
    if not m:
        return []
    try:
        month = _dt.datetime.strptime(m.group(1)[:3], "%b").month; year = int(m.group(2))
    except Exception:
        return []
    url = "http://www.littleredhen.com/pages/cal.html"
    out = []
    for td in soup.find_all("td"):
        seg = [x.strip() for x in td.get_text("|", strip=True).split("|") if x.strip()]
        if not seg or not _re.fullmatch(r"\d{1,2}", seg[0]):
            continue
        try:
            d = _dt.date(year, month, int(seg[0]))
        except Exception:
            continue
        if d < today:
            continue
        seg = [_re.sub(r"\s+", " ", x) for x in seg[1:]]
        body = " | ".join(seg)
        # The night's band: the line(s) before the cover charge.
        for i, x in enumerate(seg):
            c = _re.match(r"(?i)^\$(\d+)\s*(cover|cash)", x)
            if not c:
                continue
            names = [y for y in seg[:i] if not _LRH_NOISE.match(y)]
            if not names:
                break
            title = names[-1]
            if title.startswith("(") and len(names) > 1:
                title = names[-2] + " " + title
            elif i >= 1 and seg[i - 1].startswith("(") and seg[i - 1] != title:
                title = title + " " + seg[i - 1]
            out.append(_row("Little Red Hen", d.isoformat(), "", title, url, price="$" + c.group(1)))
            break
        if _re.search(r"(?i)bluegrass open jam", body):
            t = _re.search(r"(?i)bluegrass open jam session\s*(\d{3,4}|\d{1,2}(:\d\d)?)\s*([ap]m)", body)
            tm = ""
            if t:
                raw = t.group(1)
                tm = _clock((raw[:-2] + ":" + raw[-2:] if raw.isdigit() and len(raw) >= 3 else raw) + t.group(3))
            out.append(_row("Little Red Hen", d.isoformat(), tm, "Bluegrass Open Jam", url, price="Free"))
        sc = _re.search(r"(?i)artist showcase\s+featuring\s*\|?\s*([^|]+)", body)
        if sc and not _re.match(r"(?i)\s*tba\b", sc.group(1)):
            out.append(_row("Little Red Hen", d.isoformat(), "5:00 PM", "Artist Showcase: " + sc.group(1).strip(), url))
        if _re.search(r"(?i)bodacious\s*\|?\s*open mic jam", body):
            out.append(_row("Little Red Hen", d.isoformat(), "7:30 PM", "Bodacious Open Mic Jam", url, price="Free"))
    return out


# ---- The Crocodile: calendar.thecrocodile.com, a Webflow list (title, date, room, poster, show-page link).
# The list carries no start time; the show page has it, so time stays blank and Ticketmaster fills it where
# it lists the show.
def parse_crocodile(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    soup = BeautifulSoup(text or "", "html.parser")
    for it in soup.select("[role=listitem]"):
        links = it.select("a")
        vis = next((x for x in links if "w-condition-invisible" not in (x.get("class") or [])), None)
        if vis is None:
            continue
        # Webflow renders the card twice and hides one; the long-date copy has no time, the short one
        # ("Dec 15, 2026 8:00 PM") does. Read the date/time from whichever has it, the link from the visible one.
        d = None; tm = ""; room = ""
        for x in links:
            vals = [y.get_text(" ", strip=True) for y in x.select(".cal-start-date")]
            if not vals:
                continue
            for fmt in ("%b %d, %Y %I:%M %p", "%B %d, %Y"):
                try:
                    dt = _dt.datetime.strptime(vals[0], fmt)
                except Exception:
                    continue
                if d is None or "%I" in fmt:
                    d = dt.date(); tm = dt.strftime("%-I:%M %p") if "%I" in fmt else tm
                break
            room = room or (vals[1] if len(vals) > 1 else "")
        h = vis.select_one("h3")
        if not h or d is None:
            continue
        a = vis
        if not room or room.lower() in ("the crocodile", "crocodile"):
            room = "The Crocodile"
        title = h.get_text(" ", strip=True)
        if not (today <= d <= horizon) or (d, title.lower()) in seen:
            continue
        seen.add((d, title.lower()))
        img = a.select_one("img")
        href = a.get("href") or ""
        url = ("https://calendar.thecrocodile.com" + href) if href.startswith("/") else "https://calendar.thecrocodile.com/"
        tix = href if href.startswith("http") else ""
        if tix:
            url = "https://calendar.thecrocodile.com/"
        out.append(_row(room, d.isoformat(), tm, title, url, img["src"] if img else "", tix=tix))
    return out



# ---- Round 3 readers (Dec 17 2026, Nick: "getting more granular on seattle venues"), written against the
# runner's captures in seattle/captures/.

# Central Saloon (Pioneer Square): /music-events/ carries each upcoming night as a JSON-LD Event (date only); the
# home page has the same blocks but only the next 12 (Dec 31 2026: 32 nights to Mar 31 against 12 to Jan 16).
# the description gives "6:30pm Doors 7:30pm Show", "$7 Adv", "21+". The Seahawks / X-mas parties fall to the
# shared not-a-show gate downstream.
def parse_centralsaloon(text, today):
    import json as _json, html as _h, datetime as _dt
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    for blk in _re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', text or "", _re.S):
        try:
            e = _json.loads(blk)
        except Exception:
            continue
        if not isinstance(e, dict) or e.get("@type") != "Event":
            continue
        try:
            d = _dt.date.fromisoformat((e.get("startDate") or "")[:10])
        except Exception:
            continue
        title = _re.sub(r"\s+", " ", _h.unescape(_h.unescape(e.get("name") or ""))).strip()
        if not title or not (today <= d <= horizon) or (d, title.lower()) in seen:
            continue
        if _re.match(r"(?i)[\W_]*(postponed|cancell?ed)\b", title) or _re.search(r"(?i)cancel|postpon", e.get("eventStatus") or ""):
            continue
        seen.add((d, title.lower()))
        desc = _h.unescape(e.get("description") or "")
        m = _re.search(r"(?i)(\d{1,2}(?::\d{2})?\s*[ap]\.?m)\.?\s*show", desc)
        tm = _clock(m.group(1)) if m else ""
        pm = _re.search(r"\$\s?(\d+)", desc)
        price = ("$" + pm.group(1)) if pm else ""
        url = ((e.get("offers") or {}).get("url")) or "https://www.centralsaloon.com/"
        out.append(_row("Central Saloon", d.isoformat(), tm, title, url, e.get("image") or "",
                        _sv()._norm_age(desc[-400:]), price))
    return out


# Substation (Ballard): an Astro page whose EventFeed island carries every event (Eventbrite ids, local
# startsAt, ticket link, poster, genre) in its props attribute.
def parse_substation(text, today):
    import json as _json, html as _h, datetime as _dt
    out = []
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    m = _re.search(r'component-url="[^"]*EventFeed[^"]*"[^>]*props="([^"]*)"', text or "")
    if not m:
        return out
    def un(v):  # Astro's serialised props: [0, value] / [1, [items]]
        if isinstance(v, list) and len(v) == 2 and v[0] in (0, 1):
            return un(v[1])
        if isinstance(v, list):
            return [un(x) for x in v]
        if isinstance(v, dict):
            return {k: un(x) for k, x in v.items()}
        return v
    try:
        evs = un(_json.loads(_h.unescape(m.group(1)))).get("events") or []
    except Exception:
        return out
    for e in evs:
        try:
            dt = _dt.datetime.fromisoformat(e.get("startsAt"))
        except Exception:
            continue
        title = (e.get("title") or "").strip()
        if not title or not (today <= dt.date() <= horizon):
            continue
        out.append(_row("Substation", dt.date().isoformat(), dt.strftime("%-I:%M %p"), title,
                        e.get("ticketUrl") or "https://www.substationseattle.com/", e.get("imageUrl") or "",
                        tix=e.get("ticketUrl") or ""))
    return out


# Dimitriou's Jazz Alley (Belltown): calendar.jsp lists each engagement as a run ("Tue, Jan 12 - Wed, Jan 13,
# 2027"). One row per night of the run. Jazz Alley is dark on Mondays and its first set is 7:30 PM -- an
# educated guess (Oct 21 2026 rule); the artist page has the exact sets.
_JA_MON = {m: i for i, m in enumerate(["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"], 1)}
def parse_jazzalley(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out = []
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    soup = BeautifulSoup(text or "", "html.parser")
    for box in soup.select(".news-box"):
        h = box.select_one("h2"); em = box.select_one("em.date")
        if not h or not em:
            continue
        title = h.get_text(" ", strip=True)
        ds = _re.findall(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2})(?:, (\d{4}))?", em.get_text(" ", strip=True))
        if not ds:
            continue
        yr_end = int(next((y for _, _, y in reversed(ds) if y), today.year))
        def mk(mon, day, yr):
            return _dt.date(yr, _JA_MON[mon.lower()], int(day))
        try:
            end = mk(ds[-1][0], ds[-1][1], yr_end)
            start = mk(ds[0][0], ds[0][1], int(ds[0][2]) if ds[0][2] else yr_end)
            if start > end:
                start = start.replace(year=start.year - 1)
        except Exception:
            continue
        a = box.select_one("a[href*='shownum']"); img = box.select_one("img")
        url = "https://www.jazzalley.com" + a["href"] if a else "https://www.jazzalley.com/www-home/calendar.jsp"
        src = ("https://www.jazzalley.com" + img["src"]) if img and img.get("src", "").startswith("/") else ""
        d = start
        while d <= end and (d - start).days < 14:
            if today <= d <= horizon and (d.weekday() != 0 or start == end):
                out.append(_row("Dimitriou's Jazz Alley", d.isoformat(), "7:30 PM", title, url, src))
            d += _dt.timedelta(days=1)
    return out


# The Triple Door (Downtown): /mainstage-calendar is a month grid (BandzoogleR); each day cell lists its shows
# with the event name, the room ("Mainstage Theatre") and the time.
def _months(today, n):
    """[(year, month)] from today's month on."""
    return [(today.year + (today.month - 1 + i) // 12, (today.month - 1 + i) % 12 + 1) for i in range(n)]


def tripledoor_urls(today):
    """One page a month (Dec 31 2026: the reader never opened the next month, so January's 25 nights, Los Lobos
    among them, were missing as December ran out)."""
    base = "https://thetripledoor.net/mainstage-calendar"
    # This month by its address too: on the morning of Jan 1 2027 the bare page was still December.
    return [f"{base}?month={m}&year={y}" for y, m in _months(today, 7)]


def littleredhen_urls(today):
    """This month is cal.html; the page's own "Next month" link is cal_jan27.html (Dec 31 2026; it was read as
    cal_next.html, which is not where they post it)."""
    return ["http://www.littleredhen.com/pages/cal.html", _lrh_page(*_months(today, 2)[1])]


def _lrh_page(y, m):
    return f"http://www.littleredhen.com/pages/cal_{'jan feb mar apr may jun jul aug sep oct nov dec'.split()[m - 1]}{y % 100:02d}.html"


def littleredhen_backup(today):
    """Jan 1 2027: cal.html was still December on the 1st (they update it on Tuesdays), so the new month was only at
    the "Next month" address. Opened when the two pages above gave nothing."""
    return [_lrh_page(*_months(today, 1)[0])]


def parse_tripledoor(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    mm = _re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b", text or "")
    if not mm:
        return out
    base = _dt.datetime.strptime(mm.group(1) + " " + mm.group(2), "%B %Y").date()
    soup = BeautifulSoup(text or "", "html.parser")
    started = False
    for td in soup.select("td"):
        dn = td.select_one(".day")
        if not dn or not dn.get_text(strip=True).isdigit():
            continue
        n = int(dn.get_text(strip=True))
        if n == 1:
            if started:
                break   # the grid ends with the first days of the next month: that month's own page has them
            started = True
        if not started:
            continue   # trailing days of the previous month
        try:
            d = base.replace(day=n)
        except ValueError:
            continue
        for tip in td.select(".tooltip"):
            a = tip.select_one("h2 a"); t = tip.select_one(".time")
            if not a:
                continue
            title = a.get_text(" ", strip=True)
            if _re.match(r"(?i)closed\b", title):
                continue
            tm = _clock(t.get_text(" ", strip=True) if t else "")
            if not (today <= d <= horizon) or (d, tm, title.lower()) in seen:
                continue
            seen.add((d, tm, title.lower()))
            img = tip.select_one("img")
            src = ("https:" + img["src"]) if img and img.get("src", "").startswith("//") else (img["src"] if img else "")
            room = "The Rabbit Box" if _re.search(r"(?i)\bat the rabbit box\s*$", title) else "The Triple Door"
            out.append(_row(room, d.isoformat(), tm, title, "https://thetripledoor.net" + a["href"].split("?")[0], src))
        if n >= 28 and started and td.find_next("td") is None:
            break
    return out


# Skylark Cafe (West Seattle): /calendar is a Webflow list -- title, "December 18, 2026 7:00 PM", poster.
def parse_skylark(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    soup = BeautifulSoup(text or "", "html.parser")
    for it in soup.select(".event-cal"):
        t = it.select_one(".sig-header .text-block-12"); dd = it.select_one(".sig-header .date")
        if not t or not dd:
            continue
        try:
            dt = _dt.datetime.strptime(dd.get_text(" ", strip=True), "%B %d, %Y %I:%M %p")
        except Exception:
            continue
        title = t.get_text(" ", strip=True)
        if not (today <= dt.date() <= horizon) or (dt.date(), title.lower()) in seen:
            continue
        seen.add((dt.date(), title.lower()))
        im = it.select_one(".artist-image")
        src = ""
        if im and "url(" in (im.get("style") or ""):
            src = _re.search(r'url\(["\']?([^"\')]+)', im["style"]).group(1).replace("&quot;", "")
        a = it.find_parent("a") or it.select_one("a[href]")
        if dt.hour < 11:   # the list shows "7:00 AM" for evening sets: a dawn time is a typo (educated-guess rule)
            dt = dt.replace(hour=dt.hour + 12)
        out.append(_row("Skylark Cafe", dt.date().isoformat(), dt.strftime("%-I:%M %p"), title,
                        "https://www.skylarkcafe.com" + a["href"] if a and a.get("href", "").startswith("/") else "https://www.skylarkcafe.com/calendar",
                        src))
    return out


# The Royal Room (Columbia City): /calendar/ is WP Event Manager's list -- title, "Thursday, December 17, 2026
# @ 07:30 PM", poster as the banner's background, the event page as the link (55 events, Dec 17 2026).
def parse_royalroom(text, today):
    from bs4 import BeautifulSoup
    import datetime as _dt
    out, seen = [], set()
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    soup = BeautifulSoup(text or "", "html.parser")
    for card in soup.select(".event_listing"):
        h = card.select_one(".wpem-event-title h3"); w = card.select_one(".wpem-event-date-time-text")
        if not h or not w:
            continue
        try:
            dt = _dt.datetime.strptime(_re.sub(r"\s+", " ", w.get_text(" ", strip=True)), "%A, %B %d, %Y @ %I:%M %p")
        except Exception:
            continue
        title = h.get_text(" ", strip=True)
        if not (today <= dt.date() <= horizon) or (dt, title.lower()) in seen:
            continue
        seen.add((dt, title.lower()))
        a = card.select_one("a.wpem-event-action-url"); b = card.select_one(".wpem-event-banner-img")
        out.append(_row("The Royal Room", dt.date().isoformat(), dt.strftime("%-I:%M %p"), title,
                        a["href"] if a else "https://theroyalroomseattle.com/calendar/", (b.get("data-back") if b else "") or ""))
    return out



def _lines(text, sel=None):
    """A hand-typed page as its lines: <br> and block ends break, inline tags don't."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(text or "", "html.parser")
    for x in soup(["script", "style"]):
        x.extract()
    soup = (soup.select_one(sel) if sel else None) or soup
    for x in soup.find_all(string=True):
        x.replace_with(_re.sub(r"\s+", " ", str(x)))
    for x in soup.find_all(["br", "p", "div", "tr", "td", "li", "h1", "h2", "h3", "h4", "h5", "h6"]):
        x.insert_after("\n")
        if x.name != "br":
            x.insert_before("\n")
    return [y for y in (_re.sub(r"\s+", " ", x).strip() for x in soup.get_text("").split("\n")) if y]


def _near_year(month, day, today):
    """A date typed without its year: the one from two months back to ten ahead."""
    import datetime as _dt
    for y in (today.year, today.year + 1, today.year - 1):
        try:
            d = _dt.date(y, month, day)
        except ValueError:
            continue
        if -62 <= (d - today).days <= 303:
            return d
    return None


# Darrell's Tavern (Shoreline): a typed list. "SAT 01.02 / 8PM SHOW / $10", then one act a line, headliner first.
_DARRELL = _re.compile(r"(?i)^(?:sun|mon|tue|wed|thu|fri|sat)\w*\s+(\d{1,2})\.(\d{1,2})\b(.*)$")
_DARRELL_STOP = _re.compile(r"(?i)^(?:for booking|closed\b|share this|open \d|every )")


def parse_darrells(text, today):
    url, nights, cur = "https://darrellstavern.com/live-music-calendar/", [], None
    for x in _lines(text):
        m = _DARRELL.match(x)
        if m:
            d = _near_year(int(m.group(1)), int(m.group(2)), today)
            cur = {"d": d, "head": m.group(3), "acts": []} if d and d >= today else None
            if cur:
                nights.append(cur)
        elif _DARRELL_STOP.match(x):
            cur = None
        elif cur is not None and not x.startswith("-"):
            cur["acts"].append(x)
    out = []
    for n in nights:
        acts = [a for a in n["acts"] if not _re.match(r"(?i)burlesque performances|singing!", a)]
        if not acts:
            continue
        t = _re.search(r"(?i)\b(\d{1,2}(?::\d\d)?)\s*([ap]m)\b", n["head"])
        p = _re.search(r"\$\d+", n["head"])
        price = p.group(0) if p else "Free" if _re.search(r"(?i)\bfree\b", n["head"]) else ""
        out.append(_row("Darrell's Tavern", n["d"].isoformat(), _clock(t.group(1) + t.group(2)) if t else "",
                        acts[0] + (" w/ " + ", ".join(acts[1:]) if len(acts) > 1 else ""), url, price=price))
    return out


# Egan's Ballard Jam House: a typed schedule, "Fri Jan 8" then "7pm - Jeff Busch Trio, with Tony Foster (piano) ...".
# The page says its 9 PM and 9:30 PM sets are 21 and over.
def parse_egans(text, today):
    import datetime as _dt
    url, sets = "https://www.ballardjamhouse.com/schedule.html", []
    flat = " ".join(_lines(text))
    days = _re.split(r"\b(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat)\w*\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2})\b(?=\s+\d{1,2}(?::\d\d)?\s*pm\s*-)", flat)
    for mon, day, body in zip(days[1::3], days[2::3], days[3::3]):
        d = _near_year(_dt.datetime.strptime(mon, "%b").month, int(day), today)
        if not d or d < today:
            continue
        bits = _re.split(r"(?:^|\s)(\d{1,2}(?::\d\d)?\s*pm)\s*-\s+", body)
        sets += [(d, _clock(h), b) for h, b in zip(bits[1::2], bits[2::2])]
    out = []
    for d, tm, body in sets:
        cover = _re.search(r"\((\$\d+|No) cover\)", body)
        title = _re.split(r"\s*(?:\[|\(| - |,? (?:featuring|with|hosted by|backed by) )", body)[0].strip(" ,.-").replace('"', "")
        if not title:
            continue
        price = "" if not cover else "Free" if cover.group(1) == "No" else cover.group(1)
        out.append(_row("Egan's Ballard Jam House", d.isoformat(), tm, title, url,
                        age="21+" if tm.startswith("9:") else "", price=price))
    return out


# ---- Comedy clubs (Dec 31 2026: Seattle had 4 nights at Emerald City and none at Laughs; no club was read directly).
_NOT_COMEDY = _re.compile(r"(?i)\bmic\b|\bclass(es)?\b|\bworkshop\b|watch party|^closed|private (party|event)")


def _club_row(*a, **k):
    r = _row(*a, **k)
    r["contentType"] = "comedy"
    return r


def parse_emerald(text, today):
    """SeatEngine, like Helium: the page's JSON-LD Place lists every showtime for months, in UTC."""
    import datetime as _dt, html as _html, json as _json
    from zoneinfo import ZoneInfo
    out, seen = [], set()
    for b in _re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', text or ""):
        try:
            data = _json.loads(b, strict=False)
        except ValueError:
            continue
        for e in (data.get("Events") or []) if isinstance(data, dict) else []:
            name = _html.unescape(e.get("name") or "").strip()
            title = _re.sub(r"(?i)^special event:\s*|\s*-\s*\$\d+ tickets!?$", "", name).strip()
            try:
                dt = _dt.datetime.fromisoformat((e.get("startDate") or "").replace("Z", "+00:00")).astimezone(ZoneInfo("America/Los_Angeles"))
            except ValueError:
                continue
            key = (dt, title.lower())   # "Shane Torres" and "Shane Torres - $5 Tickets!" are one set, listed twice
            if not title or dt.date() < today or _NOT_COMEDY.search(title) or key in seen:
                continue
            seen.add(key)
            out.append(_club_row("Emerald City Comedy Club", dt.date().isoformat(), dt.strftime("%-I:%M %p"), title,
                                 e.get("url") or "https://www.emeraldcitycomedy.com/events", e.get("image") or "", "21+"))
    return out


_LAUGHS_DAY = _re.compile(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b")
# What follows the comic's name in a Laughs title: the date, "at Laughs Comedy- Seattle", an age.
_LAUGHS_TAIL = _re.compile(r"(?i)\s*(?:[-\u2013|:,]|\bon\b|\bat\b|@|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\bsun\.|\b\d{1,2}(?::\d\d)?\s*[ap]m\b)*\s*"
                           r"(?:\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d.*|(?:at|@|[-\u2013])?\s*laughs comedy.*|\|.*)$")


def parse_laughs(text, today):
    """WordPress events synced from Eventbrite. The nights are in _eventbrite_series_dates, or for a single night in
    the title or the write-up. Weekend nights with both usual times named are two sets; doors times are never used."""
    import datetime as _dt, html as _html, json as _json
    plain = lambda h: _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", " ", h or ""))).strip()
    out = []
    for e in _json.loads(text):
        full = plain((e.get("title") or {}).get("rendered"))
        blurb = plain((e.get("excerpt") or {}).get("rendered")) + " " + plain((e.get("content") or {}).get("rendered"))
        if _NOT_COMEDY.search(full) or _re.search(r"(?i)^movie\b", full):
            continue
        days = [_dt.date.fromisoformat(d) for d in (e.get("meta") or {}).get("_eventbrite_series_dates") or []]
        if not days:
            m = _LAUGHS_DAY.search(full)
            if m:
                days = [_near_year(_dt.datetime.strptime(m.group(1)[:3], "%b").month, int(m.group(2)), today)]
        title = _LAUGHS_TAIL.sub("", _re.sub(r"(?i)^comedy show:?\s*(?:comedian\s+)?|^comedian\s+", "", full)).strip(" -\u2013:,")
        title = _re.sub(r"(?i)\s+(?:on|at)$", "", title)
        if not title:
            continue
        times = [_clock(x) for x in _re.findall(r"(?i)\b\d{1,2}(?::\d\d)?\s*[ap]m\b", full + " " + blurb)]
        if "7:15 PM" in times and "9:30 PM" in times:
            sets = ["7:15 PM", "9:30 PM"]
        else:
            sets = [_clock(full) or _clock("".join(_re.findall(r"(?i)\bshow (?:at |starts at )?(\d{1,2}(?::\d\d)?\s*[ap]m)\b", blurb)[:1]))]
        for d in days:
            if d and d >= today:
                out += [_club_row("Laughs Comedy Club", d.isoformat(), tm, title, e.get("link") or "",
                                  age="21+" if tm == "9:30 PM" else "18+") for tm in sets]
    return out


_UP = "https://www.unexpectedproductions.org/wp-json/tribe/events/v1/events?per_page=50&page="
_UP_NOT = _re.compile(r"(?i)workshop|\btech \d+|storytelling for business|greenhouse|with rick and laura hall|jules maes|^new year.s day$")


_UP_DAYS = 180   # the theater's calendar repeats its weekly shows two years out (536 rows); half a year is plenty


def unexpected_urls(today):
    return [_UP + str(n) for n in range(1, 9)]


def parse_unexpected(text, today):
    """Unexpected Productions, the improv theater at Pike Place (Tribe REST). Classes and shows elsewhere stay out."""
    import datetime as _dt, html as _html, json as _json
    last = (today + _dt.timedelta(days=_UP_DAYS)).isoformat()
    out = []
    for e in _json.loads(text).get("events") or []:
        title = _re.sub(r"\s+20\d\d$", "", _html.unescape(e.get("title") or "")).strip()
        date, _, clock = (e.get("start_date") or "").partition(" ")
        if not title or e.get("all_day") or not today.isoformat() <= date <= last or clock < "12" or _UP_NOT.search(title) or _NOT_COMEDY.search(title):
            continue
        img = e.get("image")
        out.append(_club_row("Unexpected Productions", date, _clock(clock[:5]), title, e.get("url") or "",
                             (img or {}).get("url", "") if isinstance(img, dict) else "", price=(e.get("cost") or "").strip()))
    return out


# ---- Round 4 (Dec 31 2026, Nick: "redouble your efforts on Portland and Seattle to make sure you're catching
# everything. We want total coverage"). Rooms we listed but read only through Ticketmaster, or not at all.
# Every reader here keeps the poster, the time, the price and the age when the room's own page has them.
_NIGHT_OFF = _re.compile(r"(?i)\btrivia\b|\bbingo\b|karaoke|\bmovie night\b|\bprivate event\b|\b(we are|we will be|we're) clos|^closed\b|"
                         r"\bmario kart\b|\bdance lessons?\b|\bvinyl (listening|night)\b|\bmeet-?up\b|\bwatch party\b|\bmarket\b")


def _known(room):
    """The readers below also meet rooms we don't carry; only a room in VENUES becomes a show."""
    return room if room in VENUES else ""


def parse_opendate(text, today, room_of=None):
    """Opendate's own list page (app.opendate.io/c/<room>): one .confirm-card a show, with the room it is in."""
    from bs4 import BeautifulSoup
    import datetime as _dt
    out = []
    for c in BeautifulSoup(text or "", "html.parser").select(".confirm-card"):
        a = c.select_one("a[href*='/e/']")
        lines = [x.get_text(" ", strip=True) for x in c.select(".public-listing-date")]
        where = next((x["title"] for x in c.select("[title]") if "\u2022" in x["title"]), "").split("\u2022")[0].strip()
        room = (room_of or {}).get(where, "")
        if not a or not lines or not room:
            continue
        try:
            d = _dt.datetime.strptime(lines[0], "%B %d, %Y").date()
        except ValueError:
            continue
        title = _re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if d < today or not title or _NIGHT_OFF.search(title):
            continue
        clock = lines[1] if len(lines) > 1 else ""
        m = _re.search(r"(?i)show:\s*([\d:]+\s*[ap]m)", clock)
        img, url = c.select_one("img"), a["href"].split("?")[0]
        if url.startswith("/"):
            url = "https://app.opendate.io" + url
        r = _row(room, d.isoformat(), _clock(m.group(1) if m else clock), title, url, img["src"] if img else "",
                 _sv()._norm_age(c.get_text(" ", strip=True)), "", url)
        if any(x.get_text(strip=True).upper() == "SOLD OUT" for x in c.select("strong")):
            r["soldOut"] = True
        out.append(r)
    return out


# The Tractor's list also carries nights it puts on at the Sunset, Conor Byrne and Neumos (Neumos lists its own).
_TRACTOR_ROOMS = {"Tractor Tavern": "Tractor Tavern", "Sunset Tavern": "Sunset Tavern", "The Sunset Tavern": "Sunset Tavern"}


def parse_tractor(text, today):
    rows = parse_opendate(text, today, _TRACTOR_ROOMS)
    for r in rows:   # "Tractor Presents: X AT The Sunset"
        r["title"] = _re.sub(r"(?i)^tractor (?:tavern )?presents:?\s*(?=\w)|\s+at (?:the )?(?:sunset|tractor)(?: tavern)?$", "", r["title"]).strip()
    return rows


def parse_sunset(text, today):
    """The Sunset's own Shows page draws DICE's list: one <article> a show with schema.org facts inside. The pages
    our browser keeps after each "Load more" repeat the earlier shows, so each is kept once."""
    from bs4 import BeautifulSoup
    import datetime as _dt, json as _json
    from zoneinfo import ZoneInfo
    out, seen = [], set()
    for c in BeautifulSoup(text or "", "html.parser").select("article"):
        s = c.select_one("script[type='application/ld+json']")
        try:
            e = _json.loads(s.string)
            e = e[0] if isinstance(e, list) else e
            when = _dt.datetime.fromisoformat(e["startDate"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Los_Angeles"))
        except Exception:
            continue
        title, url = _re.sub(r"\s+", " ", e.get("name") or "").strip(), e.get("url") or ""
        if url in seen or not title or when.date() < today or "cancel" in (e.get("eventStatus") or "").lower() or _NIGHT_OFF.search(title):
            continue
        seen.add(url)
        price, img, act = c.select_one(".dice_price"), e.get("image"), c.select_one(".dice_book-now")
        r = _row("Sunset Tavern", when.date().isoformat(), _clock(when.strftime("%H:%M")), title, url,
                 (img[0] if isinstance(img, list) and img else img) or "", _sv()._norm_age((e.get("description") or "")[:900]),
                 price.get_text(strip=True) if price else "", url)
        if act and _re.search(r"(?i)waiting list|sold out", act.get_text(" ", strip=True)):
            r["soldOut"] = True
        out.append(r)
    return out


def parse_seamonster(text, today):
    """Sea Monster Lounge: Wix Events on its home page, two acts most nights."""
    home = "https://www.seamonsterlounge.com"
    sv = _sv()
    rows = [r for r in sv._wix_rows(sv._wix_all_events(home + "/", text), "Sea Monster Lounge", home, today) if not _NIGHT_OFF.search(r["title"])]
    # Its weekly residencies are posted through 2030: a night that recurs more than eight times keeps its next 45 days
    # (the same rule as every other room's weeklies), and nothing past the site's own window.
    import collections
    import datetime as _dt
    n = collections.Counter(r["title"].lower() for r in rows)
    near, far = (today + _dt.timedelta(days=45)).isoformat(), (today + _dt.timedelta(days=sv.HORIZON_DAYS)).isoformat()
    rows = [r for r in rows if r["date"] <= (near if n[r["title"].lower()] > 8 else far)]
    for r in rows:   # this site's event pages are under /event-info/
        r["venueUrl"] = r["venueUrl"].replace("/event-details/", "/event-info/")
    return rows


_VERA_ROOMS = {"main stage": "The Vera Project", "gallery": "The Vera Project", "black lodge": _known("Black Lodge"),
               "washington hall": "Washington Hall", "": "The Vera Project"}   # it books the odd night elsewhere: only rooms we carry


def parse_vera(text, today):
    """The Vera Project's list (its site shows vera-project-calendar.pages.dev in a frame). Vera is all ages, always.
    Black Lodge's nights are on the same list; they join when that room does. Classes are marked as such."""
    from bs4 import BeautifulSoup
    import datetime as _dt
    out = []
    for c in BeautifulSoup(text or "", "html.parser").select("article[data-kind='shows']"):
        a, meta = c.select_one("h2 a"), c.select_one(".meta")
        m = _re.search(r"-([a-z]+)-(\d{1,2})-(\d{4})-\d+/?$", a["href"] if a else "")
        if not m or not meta:
            continue
        when, _, room = meta.get_text(" ", strip=True).partition("\u00b7")
        room = _VERA_ROOMS.get(room.strip().lower(), "")
        try:
            d = _dt.datetime.strptime(" ".join(m.groups()), "%B %d %Y").date()
        except ValueError:
            continue
        title = a.get_text(" ", strip=True)
        if not room or d < today or _NIGHT_OFF.search(title):
            continue
        img, cta = c.select_one("img"), c.select_one(".cta")
        r = _row(room, d.isoformat(), _clock(when), title, a["href"], img["src"] if img else "", "all-ages" if room == "The Vera Project" or "all ages" in c.get_text(" ").lower() else "", "", a["href"])
        if cta and "sold out" in cta.get_text(" ", strip=True).lower():
            r["soldOut"] = True
        out.append(r)
    return out


def _venuepilot(rooms, page):
    """VenuePilot's public list, the one the room's own page draws. rooms: {their name for a room: ours}."""
    def read(text, today):
        import json as _json
        out = []
        for e in _json.loads(text)["data"]["paginatedEvents"]["collection"]:
            room, title = rooms.get(((e.get("venue") or {}).get("name") or "").strip(), ""), _re.sub(r"\s+", " ", e.get("name") or "").strip()
            if not room or not title or (e.get("date") or "") < today.isoformat() or _NIGHT_OFF.search(title) \
                    or _re.search(r"(?i)cancel|postpone", e.get("status") or ""):
                continue
            pics = sorted(e.get("announceImages") or [], key=lambda i: not i.get("highlighted"))
            img = (((pics[0].get("versions") or {}).get("cover") or {}).get("src") if pics else "") or ""
            age = e.get("minimumAge")
            sup = _re.sub(r"\s+", " ", e.get("support") or "").strip()
            if sup and sup.lower() not in title.lower():
                title = f"{title} (w/ {sup})"
            free = (e.get("status") or "").lower() == "free"
            r = _row(room, e["date"], _clock((e.get("startTime") or e.get("doorTime") or "")[:5]), title, page, img,
                     "21+" if age == 21 else "18+" if age == 18 else "all-ages" if age == 0 else "", "Free" if free else "", e.get("ticketsUrl") or "")
            if "sold out" in (e.get("status") or "").lower():
                r["soldOut"] = True
            out.append(r)
        return out
    return read


_MOON_SKIP = _re.compile(r"(?i)\bcrafts?\b|karaoke|\bbingo\b|trivia|open mic|\bDJ ?s?\b|DJs?ina|open decks?|vinyl night|private|\bclos(ed|ing)\b|\bhours\b")


def parse_bluemoon(text, today):
    """Blue Moon Tavern's public Google Calendar, the one its own site shows. Bands only: the craft, karaoke, bingo and
    DJ nights are dropped; a weekly band is held to its next 45 days."""
    page = "https://www.thebluemoonseattle.com/calendar"
    return [_row("Blue Moon Tavern", r["date"], r.get("time") or "", _re.sub(r"\s+", " ", r["title"]).strip(), page, "", r.get("age") or "", r.get("price") or "", "")
            for r in _sv()._gcal_venue(text, today, "Blue Moon Tavern", page, skip=_MOON_SKIP, repeat_days=45)]


def parse_conorbyrne(text, today):
    """Conor Byrne Pub (a co-op): its calendar page holds every coming night as JSON. The Monday and Tuesday dance
    lessons and the plain open mic sign-ups are left out where they are only that; a named band's dance night stays."""
    from bs4 import BeautifulSoup
    import json as _json
    s = BeautifulSoup(text or "", "html.parser").select_one("#calendar-data")
    out, home = [], "https://calendar.conorbyrnepub.com"
    for e in _json.loads(s.string):
        title = _re.sub(r"\s+", " ", e.get("name") or "").strip()
        if not title or (e.get("date") or "") < today.isoformat() or _NIGHT_OFF.search(title) or _re.search(r"(?i)cancel|postpone", e.get("status") or ""):
            continue
        url = home + (e.get("path") or "/calendar/")
        r = _row("Conor Byrne Pub", e["date"], _clock(e.get("time") or ""), title, url, e.get("image") or "", "", "Free" if e.get("free") else "", url)
        if "sold out" in (e.get("status") or "").lower():
            r["soldOut"] = True
        out.append(r)
    return out


def parse_clockout(text, today):
    """Clock-Out Lounge's home page: its TicketWeb list, 20 a page. Trivia, movies, video games and closures stay out."""
    from bs4 import BeautifulSoup
    import datetime as _dt
    out = []
    for nm in BeautifulSoup(text or "", "html.parser").select(".tw-name"):
        c = nm.find_parent("div", class_="row")
        a, day = nm.select_one("a"), c.select_one(".tw-event-date") if c else None
        if not a or not day:
            continue
        try:
            d = _dt.datetime.strptime(day.get_text(" ", strip=True), "%B %d, %Y").date()
        except ValueError:
            continue
        raw = _re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if d < today or _NIGHT_OFF.search(raw) or _re.search(r"(?i)^raised by tv|sunday funday|closing early", raw):
            continue
        title = _re.sub(r"(?i)^\*?sold out!?\*?\s*", "", raw)
        title = _re.sub(r"(?i)^clock-?out lounge presents:?\s*", "", title)
        img, tix, tm = c.select_one("img.event-img"), c.select_one("a[href*='ticketweb.com/event']"), c.select_one(".tw-event-time, .tw-event-time-complete")
        price = c.select_one(".tw-price")
        r = _row("Clock-Out Lounge", d.isoformat(), _clock(tm.get_text(" ", strip=True)) if tm else "", title, a["href"],
                 img["src"] if img else "", _sv()._norm_age(raw), price.get_text(" ", strip=True) if price else "", tix["href"].split("?")[0] if tix else "")
        if raw != title and _re.search(r"(?i)sold out", raw) or _re.search(r"(?i)sold out", (c.select_one(".tw-info-price-buy-tix") or nm).get_text(" ")):
            r["soldOut"] = True
        out.append(r)
    return out


def parse_rabbitbox(text, today):
    """The Rabbit Box: Squarespace events. The Triple Door's nights there come from the Triple Door's own calendar."""
    rows = _sv()._sqs_json_rows(text, today, "The Rabbit Box", "https://www.therabbitboxseattle.com",
                                skip=_re.compile(_NIGHT_OFF.pattern + r"|^\s*the triple door presents\b"),
                                comedy=_re.compile(r"(?i)\bcomed(y|ian|ians)\b|stand-?up"))
    for r in rows:
        r["title"] = _re.sub(r"\s+", " ", r["title"]).strip()
    return rows


# Ticketmaster files some nights under the room that books them: "Tractor Presents: X AT The Sunset" sat on the
# Tractor's page (Dec 31 2026). The title says where it is, so the row goes there, or goes away if that room has it.
_AT_ROOM = _re.compile(r"\s+at (?:the )?(sunset|neumos|barboza|conor byrne|crocodile|tractor|rabbit box)(?: tavern| pub)?\s*$", _re.I)
_AT_NAMES = {"sunset": "Sunset Tavern", "neumos": "Neumos", "barboza": "Barboza", "conor byrne": "Conor Byrne Pub", "crocodile": "The Crocodile",
             "tractor": "Tractor Tavern", "rabbit box": "The Rabbit Box"}
_BOOKER = _re.compile(r"(?i)^(?:tractor(?: tavern)?|the crocodile|clock-?out lounge) presents:?\s*(?=\w)")


def tidy(rows):
    words = lambda t: {w for w in _re.findall(r"[a-z]{4,}", _BOOKER.sub("", _AT_ROOM.sub("", t or "")).lower())} - {"guests", "special", "presents", "show", "with"}
    by = {}
    for r in rows:
        by.setdefault((r.get("venue"), r.get("date")), []).append(r)
    out = []
    for r in rows:
        t = r.get("title") or ""
        if _re.search(r"(?i)\(\d-show pass\)", t):   # both nights on one ticket, not a show
            continue
        m = _AT_ROOM.search(t)
        room = _AT_NAMES[m.group(1).lower()] if m else ""
        if room and room != r.get("venue"):
            if room not in VENUES or any(words(t) & words(x.get("title")) for x in by.get((room, r.get("date")), [])):
                continue
            r.update({"venue": room, "neighborhood": VENUES[room][0], "address": VENUES[room][1]})
        r["title"] = _BOOKER.sub("", _AT_ROOM.sub("", t) if room else t).strip() or t
        out.append(r)
    return out


# Easy Street Records (West Seattle): free in-stores on a hand-typed page, "Name Live In-Store" and under it
# "1/9/27 @ 7pm". The music quiz and the yearly archive links sit on the same page and have no such pair.
_EASYST = _re.compile(r"(?i)^(\d{1,2})/(\d{1,2})/(\d{2}|20\d\d)\b(.*)")


def parse_easystreet(text, today):
    import datetime as _dt
    url, out, name, prev = "https://easystreetonline.com/InStores", [], "", ""
    horizon = today + _dt.timedelta(days=_sv().HORIZON_DAYS)
    lines = _lines(text)
    for i, x in enumerate(lines):
        m = _EASYST.match(x)
        if m:
            try:
                d = _dt.date(2000 + int(m.group(3)) % 100, int(m.group(1)), int(m.group(2)))
            except ValueError:
                d = None
            if d and name and today <= d <= horizon:
                near = []            # the lines under this date, up to the next event
                for y in lines[i + 1:i + 4]:
                    if _re.search(r"(?i)\blive in-?store\b", y) or _EASYST.match(y):
                        break
                    near.append(y)
                near = " ".join(near)
                out.append(_row("Easy Street Records", d.isoformat(), _clock(m.group(4) or (lines[i + 1] if i + 1 < len(lines) else "")),
                                name, url, age="All Ages" if _re.search(r"(?i)\ball ages\b", near) else "",
                                price="Free" if _re.search(r"(?i)\bfree\b", near) else ""))
            name = ""
        elif _re.search(r"(?i)\blive in-?store\b", x):
            name = f"{prev} {x}" if _re.match(r"(?i)live in-?store\b", x) else x
        elif _re.search(r"(?i)\b(quiz|trivia)\b", x):
            name = ""
        prev = x
    return out


SOURCES = [
    {"name": "The Crocodile (calendar)", "parser": parse_crocodile, "urls": ["https://calendar.thecrocodile.com/"]},
    {"name": "Kremwerk (Squarespace events)", "parser": lambda t, d: _sv()._sqs_json_rows(t, d, "Kremwerk", "https://www.kremwerk.com"),
     "urls": ["https://www.kremwerk.com/upcoming?format=json"]},
    {"name": "Little Red Hen (calendar)", "parser": parse_littleredhen,
     "urls": littleredhen_urls, "optional_urls": lambda today: littleredhen_urls(today)[1:], "fallback_urls": littleredhen_backup},
    {"name": "Town Hall Seattle (Tribe REST)", "parser": parse_townhall,
     "urls": ["https://townhallseattle.org/wp-json/tribe/events/v1/events?per_page=100"]},
    {"name": "Nectar Lounge + Hidden Hall (calendar JSON-LD)", "parser": parse_nectar,
     "urls": ["https://www.nectarlounge.com/events/calendar/"]},
    {"name": "El Corazon + The Funhouse (calendar)", "parser": parse_elcorazon,
     "urls": ["https://www.elcorazonseattle.com/calendar"]},
    {"name": "Neumos (events)", "parser": parse_neumos, "tls": True,   # 406 to plain requests
     "urls": [_axs_list("www.neumos.com")], "fallback_urls": ["https://www.neumos.com/events/events_ajax/0?per_page=200", "https://www.neumos.com/events"]},
    {"name": "Barboza (events)", "parser": parse_barboza, "tls": True,
     "urls": [_axs_list("www.thebarboza.com")], "fallback_urls": ["https://www.thebarboza.com/events/events_ajax/0?per_page=200", "https://www.thebarboza.com/events"]},
    # Round 3 (Dec 17 2026)
    {"name": "Central Saloon (JSON-LD)", "parser": parse_centralsaloon, "tls": True, "urls": ["https://centralsaloon.com/music-events/"],
     "fallback_urls": ["https://www.centralsaloon.com/"]},   # plain requests get dropped from the runner
    {"name": "The Royal Room (calendar)", "parser": parse_royalroom, "urls": ["https://theroyalroomseattle.com/calendar/"]},
    {"name": "Substation (event feed)", "parser": parse_substation, "urls": ["https://www.substationseattle.com/"]},
    {"name": "Dimitriou's Jazz Alley (calendar)", "parser": parse_jazzalley, "urls": ["https://www.jazzalley.com/www-home/calendar.jsp"]},
    {"name": "The Triple Door (mainstage calendar)", "parser": parse_tripledoor, "urls": tripledoor_urls},
    {"name": "Darrell's Tavern (typed list)", "parser": parse_darrells, "urls": ["https://darrellstavern.com/live-music-calendar/"]},
    {"name": "Egan's Ballard Jam House (typed schedule)", "parser": parse_egans, "urls": ["https://www.ballardjamhouse.com/schedule.html"]},
    {"name": "Skylark Cafe (calendar)", "parser": parse_skylark, "urls": ["https://www.skylarkcafe.com/calendar"]},
    # Comedy (Dec 31 2026)
    {"name": "Emerald City Comedy Club (SeatEngine)", "parser": parse_emerald, "tls": True, "urls": ["https://www.emeraldcitycomedy.com/events"]},
    {"name": "Laughs Comedy Club (Eventbrite list)", "parser": parse_laughs,
     "urls": ["https://laughscomedyclub.com/wp-json/wp/v2/eventbrite_event?per_page=100"]},
    {"name": "Unexpected Productions (Tribe REST)", "parser": parse_unexpected,
     "urls": unexpected_urls, "optional_urls": lambda today: unexpected_urls(today)[1:]},
    # Round 4 (Dec 31 2026): rooms we read only through Ticketmaster, or not at all
    {"name": "Tractor Tavern (Opendate list)", "parser": parse_tractor,
     "urls": ["https://app.opendate.io/c/tractor-tavern-13?page=%d" % n for n in (1, 2, 3)]},
    {"name": "Sunset Tavern (its Shows page)", "parser": parse_sunset, "browser": {"settle_s": 6, "click_next": ".dice_load-more", "times": 4},
     "urls": ["https://sunsettavern.com/shows/"]},
    {"name": "Sea Monster Lounge (Wix Events)", "parser": parse_seamonster, "urls": ["https://www.seamonsterlounge.com/"]},
    {"name": "The Vera Project (its calendar)", "parser": parse_vera, "urls": ["https://vera-project-calendar.pages.dev/list-rows/"]},
    {"name": "Add-a-Ball (VenuePilot)", "parser": _venuepilot({"Add-a-Ball Amusements": "Add-a-Ball"}, "https://add-a-ball.com/"),
     "venuepilot": 3390, "urls": ["https://www.venuepilot.co/graphql"]},
    {"name": "Clock-Out Lounge (TicketWeb list)", "parser": parse_clockout,
     "urls": ["https://clockoutlounge.com/", "https://clockoutlounge.com/page/2/", "https://clockoutlounge.com/page/3/", "https://clockoutlounge.com/page/4/"],
     "optional_urls": ["https://clockoutlounge.com/page/2/", "https://clockoutlounge.com/page/3/", "https://clockoutlounge.com/page/4/"]},
    {"name": "Conor Byrne Pub (its calendar)", "parser": parse_conorbyrne, "urls": ["https://calendar.conorbyrnepub.com/calendar/"]},
    {"name": "Slim's Last Chance (VenuePilot)", "parser": _venuepilot({"Slim's Last Chance": "Slim's Last Chance"}, "https://www.slimslastchance.com/"),
     "venuepilot": 3482, "urls": ["https://www.venuepilot.co/graphql"]},
    {"name": "Blue Moon Tavern (Google Calendar)", "parser": parse_bluemoon,
     "urls": ["https://calendar.google.com/calendar/ical/k3bcrptn7frodqrcbe093i3s4o%40group.calendar.google.com/public/basic.ics"]},
    {"name": "Easy Street Records (its in-stores page)", "parser": parse_easystreet, "may_be_empty": True, "urls": ["https://easystreetonline.com/InStores"]},
    {"name": "The Rabbit Box (Squarespace)", "parser": parse_rabbitbox, "urls": ["https://www.therabbitboxseattle.com/events?format=json"]},
]

# Pages the Actions runner saves to seattle/captures/ (the sandbox can't reach
# venue sites). Each is fetched once per probe run, capped at 1.5 MB.
CAPTURE = [
    ("showbox", "https://www.showboxpresents.com/events"),
    ("showbox-home", "https://www.showboxpresents.com/"),
    ("neumos", "https://www.neumos.com/"),
    ("barboza", "https://www.thebarboza.com/"),
    ("crocodile", "https://www.thecrocodile.com/"),
    ("chopsuey", "https://chopsuey.com/"),
    ("tractor", "https://www.tractortavern.com/"),
    ("sunset", "https://sunsettavern.com/"),
    ("clockout", "https://clockoutlounge.com/"),
    ("elcorazon", "https://www.elcorazonseattle.com/"),
    ("nectar", "https://www.nectarlounge.com/"),
    ("highdive", "https://highdiveseattle.com/"),
    ("hiddenhall", "https://www.hiddenhall.com/"),
    ("addaball", "https://www.addaball.com/"),
    ("fremontabbey", "https://fremontabbey.org/events/"),
    ("seamonster", "https://www.seamonsterlounge.com/"),
    ("littleredhen", "https://www.littleredhen.com/"),
    ("egans", "https://www.ballardjamhouse.com/"),
    ("substation", "https://www.substationseattle.com/"),
    ("royalroom", "https://theroyalroomseattle.com/"),
    ("columbiacity", "https://columbiacitytheater.com/"),
    ("skylark", "https://www.skylarkcafe.com/"),
    ("centralsaloon", "https://www.centralsaloon.com/"),
    ("comedyunderground", "https://www.comedyunderground.com/"),
    ("laughs", "https://www.laughscomedyclub.com/"),
    ("jazzalley", "https://www.jazzalley.com/www-home/calendar.jsp"),
    ("tripledoor", "https://thetripledoor.net/"),
    ("vera", "https://theveraproject.org/events/"),
    ("qnightclub", "https://www.qnightclub.com/"),
    ("kremwerk", "https://www.kremwerk.com/"),
    ("washingtonhall", "https://washingtonhall.org/events/"),
    ("townhall", "https://townhallseattle.org/events/"),
    ("stg", "https://www.stgpresents.org/events"),
    # Round 2 (Dec 14 2026): the structured feeds behind the pages the first captures identified.
    # WordPress rooms: the REST index names the events plugin (tribe / rhp / etc.), then Tribe's own feed.
    ("tractor-wpjson", "https://www.tractortavern.com/wp-json/"),
    ("chopsuey-wpjson", "https://chopsuey.com/wp-json/"),
    ("clockout-wpjson", "https://clockoutlounge.com/wp-json/"),
    ("royalroom-wpjson", "https://theroyalroomseattle.com/wp-json/"),
    ("vera-wpjson", "https://theveraproject.org/wp-json/"),
    ("centralsaloon-wpjson", "https://www.centralsaloon.com/wp-json/"),
    ("laughs-wpjson", "https://www.laughscomedyclub.com/wp-json/"),
    ("townhall-tribe", "https://townhallseattle.org/wp-json/tribe/events/v1/events?per_page=50"),
    ("clockout-tribe", "https://clockoutlounge.com/wp-json/tribe/events/v1/events?per_page=50"),
    # Squarespace rooms: the events collection as JSON.
    ("crocodile-sqs", "https://www.thecrocodile.com/events?format=json"),
    ("crocodile-sqs2", "https://www.thecrocodile.com/calendar?format=json"),
    ("kremwerk-sqs", "https://www.kremwerk.com/upcoming-events?format=json"),
    # Tixr (Nectar / High Dive / Hidden Hall share one owner) and the calendar pages.
    ("nectar-cal", "https://www.nectarlounge.com/events/calendar/"),
    ("tixr-nectar", "https://www.tixr.com/groups/nectarlounge"),
    ("tixr-hiddenhall", "https://www.tixr.com/groups/hiddenhall"),
    ("tixr-highdive", "https://www.tixr.com/groups/highdive"),
    ("elcorazon-cal", "https://www.elcorazonseattle.com/calendar"),
    ("fremontabbey-cal", "https://fremontabbey.org/calendar"),
    ("skylark-cal", "https://www.skylarkcafe.com/calendar"),
    ("tripledoor-cal", "https://thetripledoor.net/mainstage-calendar"),
    ("neumos-events", "https://www.neumos.com/events"),
    ("chopsuey-cal", "https://chopsuey.com/calendar"),
    # The four that failed the first pass (timeout / certificate / 404), by another door.
    ("sunset-2", "https://www.sunsettavern.com/"),
    ("sunset-shows", "https://sunsettavern.com/shows/"),   # the room's own Shows page (the home page has no event data)
    ("crocodile-page", "https://www.thecrocodile.com/the-crocodile"),
    ("crocodile-calendar", "https://calendar.thecrocodile.com/"),   # the site's EVENT CALENDAR button
    ("kremwerk-upcoming", "https://www.kremwerk.com/upcoming?format=json"),
    ("kremwerk-upcoming-html", "https://www.kremwerk.com/upcoming"),
    ("littleredhen-cal", "http://www.littleredhen.com/pages/cal.htm"),
    ("littleredhen-cal2", "http://www.littleredhen.com/pages/cal.html"),
    ("littleredhen-2", "http://www.littleredhen.com/"),
    ("comedyunderground-2", "http://www.comedyunderground.com/"),
    ("washingtonhall-2", "https://washingtonhall.org/"),
    # Round 3 (Dec 17 2026): the remaining open rooms' structured feeds, plus rooms new to the list.
    ("royalroom-events", "https://theroyalroomseattle.com/wp-json/wp/v2/event_listing?per_page=100"),
    ("royalroom-cal", "https://theroyalroomseattle.com/calendar/"),
    ("vera-mc", "https://theveraproject.org/wp-json/my-calendar/v1/events"),
    ("laughs-eb", "https://www.laughscomedyclub.com/wp-json/wp/v2/eventbrite_event?per_page=100"),
    ("tractor-shows", "https://www.tractortavern.com/shows/"),
    ("tractor-od", "https://app.opendate.io/v/tractor-tavern-1213"),
    ("clockout-events", "https://clockoutlounge.com/events/"),
    ("chopsuey-events", "https://chopsuey.com/events/"),
    ("sunset-dice", "https://dice.fm/venue/sunset-tavern-ooko"),
    ("seamonster-events", "https://www.seamonsterlounge.com/events"),
    ("seamonster-cal", "https://www.seamonsterlounge.com/calendar"),
    ("fremontabbey-events", "https://fremontabbey.org/events/?format=json"),
    ("tripledoor-next", "https://thetripledoor.net/mainstage-calendar?month=1&year=2027"),
    ("conorbyrne", "https://www.conorbyrnepub.com/"),
    ("conorbyrne-cal", "https://www.conorbyrnepub.com/calendar?format=json"),
    ("conorbyrne-events", "https://www.conorbyrnepub.com/events?format=json"),
    ("bluemoon", "https://www.thebluemoonseattle.com/"),
    ("darrells", "https://www.darrellstavern.com/"),
    ("timstavern", "https://www.timslivemusic.com/"),
    ("slims", "https://www.slimslastchance.com/"),
    ("babayaga", "https://www.babayagaseattle.com/"),
    ("chapel", "https://www.thechapellounge.com/"),
    ("eganscal", "https://www.ballardjamhouse.com/schedule.html"),
    ("jazzalley-2", "https://www.jazzalley.com/www-home/calendar.jsp?page=2"),
    # Round 4: Conor Byrne's Squarespace calendar by month; Darrell's calendar page.
    ("conorbyrne-dec", "https://www.conorbyrnepub.com/api/open/GetItemsByMonth?month=12-2026&collectionId=676e3ce0982ca631ce4061ca"),
    ("conorbyrne-jan", "https://www.conorbyrnepub.com/api/open/GetItemsByMonth?month=01-2027&collectionId=676e3ce0982ca631ce4061ca"),
    ("darrells-cal", "https://darrellstavern.com/live-music-calendar/"),
]
