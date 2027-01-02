#!/usr/bin/env python3
"""
PortlandLive venue scraper.

Scrapes venues' OWN published calendars and writes manual_shows.json, which
build_shows.py merges into shows.json. Uses BeautifulSoup for robust HTML parsing
(handles real-world attribute order, nesting, entities) — no API key, no browser.

Sources:
  - Mammoth NW / Double Tee (roselandpdx.com): one page lists Roseland, Hawthorne,
    Aladdin, Crystal Ballroom, Wonder, Revolution Hall, Mississippi, Holocene,
    Star Theater, Alberta Rose, the big halls.
  - Dante's (danteslive.com): venue's own TicketWeb calendar, paginated.

Run:  pip install requests beautifulsoup4 && python3 scripts/scrape_venues.py
"""
import re, json, os, sys, time, datetime, collections
from urllib.parse import urljoin as _urljoin

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("pip install requests beautifulsoup4")

MONTHS = {m: i for i, m in enumerate(
    ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}
HORIZON_DAYS = 730  # Dec 15 2026, Nick: "show everything" a venue has announced, however
                    # far out (Stumptown had JRAD Aug 13 2027 hidden by the old 180-day
                    # window). 730 = the same ~2-year sanity cap build_shows uses for typos.
                    # History: Dec 3 2026 90 -> 180 (Doug Fir had 21 shows past 90 days).
CRAWL_DAYS = 400    # Dec 15 2026: parsers that spend one request per week/month walking a
                    # calendar stop here, so the wider window doesn't double their requests.

# Shared Pacific tzinfo for the Squarespace-derived parsers (Alberta
# Street Pub, Havalina, etc.) -- these all call .astimezone(_ASP_PDT) on
# a UTC epoch-ms startDate. This constant was referenced in 8 places but
# never actually assigned anywhere in the file, so every one of those
# parsers raised NameError on every real run (caught -- and hidden -- by
# scrape()'s per-source try/except, silently zeroing their output).
try:
    from zoneinfo import ZoneInfo
    _ASP_PDT = ZoneInfo("America/Los_Angeles")
except Exception:
    _ASP_PDT = datetime.timezone(datetime.timedelta(hours=-7))

MONTHS_FULL = {m: i for i, m in enumerate(
    ["January","February","March","April","May","June","July",
     "August","September","October","November","December"], 1)}

# Venues identifiable by their etix URL slug (Mississippi Studios site lists both
# Mississippi Studios and Polaris Hall; Revolution Hall shares the same network).
VENUE_BY_SLUG = {
    "mississippi-studios": "Mississippi Studios",
    "polaris-hall": "Polaris Hall",
    "revolution-hall": "Revolution Hall",
}

VENUE_INFO = {
    "Dublin Pub": ("Raleigh Hills", "6821 SW Beaverton-Hillsdale Hwy, Portland, OR 97225"),
    "Kelly's Olympian": ("Downtown", "426 SW Washington St, Portland, OR 97204"),
    "Barrel Room": ("Old Town/Chinatown", "120 NW Couch St, Portland, OR 97209"),
    "Arbor Beer Lodge": ("Arbor Lodge", "6550 N Interstate Ave, Portland, OR 97217"),
    "Artichoke Music": ("Brooklyn", "2007 SE Powell Blvd, Portland, OR 97202"),
    "NOVA PDX": ("Buckman", "722 E Burnside St, Portland, OR 97214"),
    "Roseland Theater": ("Old Town/Chinatown", "8 NW 6th Ave"),
    "Peter's Room (Roseland)": ("Old Town/Chinatown", "8 NW 6th Ave"),
    "Roseland Ballroom": ("Old Town/Chinatown", "8 NW 6th Ave"),
    "Hawthorne Theatre": ("Mt Tabor/Hawthorne", "1507 SE 39th Ave"),
    # The lounge is the small room inside the Theatre; same address. Without
    # this entry its five shows fell through to the parser's "Roseland
    # Theater" default.
    "Hawthorne Lounge": ("Mt Tabor/Hawthorne", "1507 SE 39th Ave"),
    "Kenton Club": ("Kenton", "2025 N Kilpatrick St"),
    "Spare Room": ("Cully", "4830 NE 42nd Ave"),
    "Switchback Saloon": ("Richmond", "4847 SE Division St"),
    "Aladdin Theater": ("Brooklyn", "3017 SE Milwaukie Ave"),
    "Crystal Ballroom": ("Downtown", "1332 W Burnside St"),
    "McMenamins Edgefield": ("Troutdale", "2126 SW Halsey St, Troutdale"),
    "McMenamins Grand Lodge": ("Forest Grove", "3505 Pacific Ave, Forest Grove"),
    "White Eagle Saloon": ("Boise/Eliot", "836 N Russell St, Portland, OR 97227"),
    "Al's Den": ("West End/Downtown", "303 SW 12th Ave, Portland, OR 97205"),
    "Mission Theater": ("Nob Hill/NW", "1624 NW Glisan St, Portland, OR 97209"),
    "Kennedy School": ("Concordia", "5736 NE 33rd Ave, Portland, OR 97211"),
    "The Goodfoot": ("Buckman", "2845 SE Stark St, Portland, OR 97214"),
    "Music Millennium": ("Kerns", "3158 E Burnside St, Portland, OR 97214"),
    "Arlene Schnitzer Concert Hall": ("Downtown", "1037 SW Broadway"),
    "Paramount Theatre": ("Downtown", "911 SW Salmon St"),
    "The Old Church": ("Downtown", "1422 SW 11th Ave"),
    "Ponderosa Lounge & Grill": ("North Portland", "10350 N Vancouver Way"),
    "Wonder Ballroom": ("Eliot/Boise", "128 NE Russell St"),
    "Revolution Hall": ("Buckman", "1300 SE Stark St"),
    "Process": ("Sellwood-Moreland", "5040 SE Milwaukie Ave, Portland, OR 97202"),
    "Old Market Pub": ("Multnomah Village", "6959 SW Multnomah Blvd, Portland, OR 97223"),
    "The Headliners Club": ("Lake Oswego", "17880 SW McEwan Rd, Lake Oswego, OR 97035"),
    "Bernese Mountain Series": ("Lake Oswego", "Lake Oswego, OR"),
    "B-Side Records & Vintage": ("Milwaukie", "10801 SE Main St, Milwaukie, OR 97222"),
    "Portland Art Museum": ("Downtown", "1219 SW Park Ave, Portland, OR 97205"),
    "The Haven": ("Kerns", "2505 NE Pacific St, Portland, OR 97232"),
    "The Reser": ("Beaverton", "12625 SW Crescent St, Beaverton, OR 97005"),
    "ilani": ("Ridgefield, WA", "1 Cowlitz Way, Ridgefield, WA 98642"),
    "Helium Comedy Club": ("Central Eastside", "1510 SE 9th Ave, Portland, OR 97214"),
    "LaVerne's": ("Woodlawn", "700 NE Dekum St, Portland, OR 97211"),
    "The Blue Diamond": ("Kerns", "2016 NE Sandy Blvd, Portland, OR 97232"),
    "Singacoustic": ("Kerns", "2600 NE Sandy Blvd, Portland, OR 97232"),
    # The Hallowed Halls (thehallowedhalls.com): recording studio + ~100-cap
    # event room in a 1920s hall. No calendar on its site and its Ticket
    # Tailor box office (tickettailor.com/events/thehallowedhalls) was empty
    # Dec 3 2026; shows go in by hand until it posts there. Nick, Dec 3 2026.
    "The Hallowed Halls": ("Foster-Powell", "4420 SE 64th Ave, Portland, OR 97206"),
    # Dec 3 2026 batch from Nick's Facebook sweep ("Yes to all"):
    "Aurora Vineyards": ("Aurora", "21338 Oak Ln NE, Aurora, OR 97002"),
    "Covert Café": ("Montavilla", "803 SE 82nd Ave, Portland, OR 97216"),
    "Dublin Pub": ("Raleigh Hills", "6821 SW Beaverton-Hillsdale Hwy, Portland, OR 97225"),   # Dec 15 2026
    "The Common Loon": ("Lents", "5836 SE 92nd Ave, Portland, OR 97266"),
    "Norse Hall": ("Kerns", "111 NE 11th Ave, Portland, OR 97232"),
    "The Coffin Club": ("Central Eastside", "421 SE Grand Ave, Portland, OR 97214"),
    "Midtown Beer Garden": ("Downtown", "431 SW Harvey Milk St, Portland, OR 97204"),
    "Bar Botellón": ("Kerns", "606 NE Davis St, Portland, OR 97232"),
    "McMenamins Hotel Oregon": ("McMinnville", "310 NE Evans St, McMinnville, OR 97128"),
    "McMenamins Rock Creek Tavern": ("Hillsboro", "10000 NW Old Cornelius Pass Rd, Hillsboro, OR 97124"),
    "High Water Mark": ("Woodlawn", "6800 NE Martin Luther King Jr Blvd, Portland, OR 97211"),
    "High Limit Room": ("Central Eastside", "720 SE Hawthorne Blvd, Portland, OR 97214"),
    "Rose City Book Pub": ("Sabin", "1329 NE Fremont St, Portland, OR 97212"),
    "McMenamins Wilsonville Old Church & Pub": ("Wilsonville", "30340 SW Boones Ferry Rd, Wilsonville, OR 97070"),
    "Funhouse Lounge": ("Hosford-Abernethy", "2432 SE 11th Ave, Portland, OR 97214"),
    "Wolves & People Bar": ("Newberg", "107 N Meridian St, Newberg, OR 97132"),
    "HiFi Wine Bar": ("McMinnville", "422 NE 3rd St, McMinnville, OR 97128"),
    "Swan Dive": ("Central Eastside", "727 SE Grand Ave, Portland, OR 97214"),
    "The Waypost": ("Boise/Eliot", "3120 N Williams Ave, Portland, OR 97227"),
    "Vino Veritas": ("Montavilla", "7835 SE Stark St, Portland, OR 97215"),
    "The Firkin Tavern": ("Hosford-Abernethy", "1937 SE 11th Ave, Portland, OR 97214"),
    "Topaz Farm": ("Sauvie Island", "17100 NW Sauvie Island Rd, Portland, OR 97231"),
    "The Lyons Den": ("Seaside", "600 Broadway St, Ste 9, Seaside, OR 97138"),
    "Birch Street Uptown Lounge": ("Camas", "311 NE Birch St, Camas, WA 98607"),
    "Montavilla Station": ("Montavilla", "417 SE 80th Ave, Portland, OR 97215"),
    "Winona Grange": ("Tualatin", "8340 SW Seneca St, Tualatin, OR 97062"),
    "Matthew Knight Arena": ("Eugene", "1776 E 13th Ave, Eugene, OR 97403"),
    "McDonald Theatre": ("Eugene", "1010 Willamette St, Eugene, OR 97401"),
    "Hayden Homes Amphitheater": ("Bend", "344 SW Shevlin-Hixon Dr, Bend, OR 97702"),
    "Gorge Amphitheatre": ("George, WA", "754 Silica Rd NW, George, WA 98848"),
    "Cuthbert Amphitheater": ("Eugene", "2300 Leo Harris Pkwy, Eugene, OR 97401"),
    "Volcanic Theatre Pub": ("Bend", "70 SW Century Dr, Bend, OR 97702"),
    "Tower Theatre": ("Bend", "835 NW Wall St, Bend, OR 97703"),
    "Midtown Music Hall": ("Bend", "51 NW Greenwood Ave, Bend, OR 97701"),
    "Domino Room": ("Bend", "51 NW Greenwood Ave, Bend, OR 97701"),
    "45 East": ("Central Eastside", "315 SE 3rd Ave, Portland, OR 97214"),
    "WOW Hall": ("Eugene", "291 W 8th Ave, Eugene, OR 97401"),
    "Olsen Run Comedy Club": ("Eugene", "44 E 7th Ave, Eugene, OR 97401"),
    "PRAx": ("Corvallis", "470 SW 15th St, Corvallis, OR 97331"),   # Oregon State arts center (Dec 15 2026)
    "Lola's Room": ("Downtown", "1332 W Burnside St (upstairs at the Crystal)"),
    "Haymaker": ("Overlook", "1223 N Killingsworth St, Portland, OR 97217"),
    "Strum PDX": ("Buckman", "1415 SE Stark St #C, Portland, OR 97214"),
    "Tomorrow Theater": ("Richmond", "3530 SE Division St, Portland, OR 97202"),
    "Realm": ("Central Eastside", "615 SE Alder St, Portland, OR 97214"),
    "The Den": ("Central Eastside", "116 SE Yamhill St, Portland, OR 97214"),
    "WonderLove": ("Central Eastside", "262 SE Main St, Portland, OR 97214"),
    "Wilfs": ("Old Town", "800 NW 6th Ave, Portland, OR 97209"),
    "Stoller Wine Bar Newberg": ("Newberg", "106 S Center St, Newberg, OR 97132"),
    "Alberta Abbey": ("King", "126 NE Alberta St, Portland, OR 97211"),
    "The Scout Wine Bar": ("Gresham", "25 NE 3rd St, Gresham, OR 97030"),
    "Ridgefield Craft Brewing": ("Ridgefield, WA", "120 N 3rd Ave, Ridgefield, WA 98642"),
    "Old Liberty Theater": ("Ridgefield, WA", "115 N Main Ave, Ridgefield, WA 98642"),
    "The Wild Hare Saloon": ("Oregon City", "1656 S Beavercreek Rd, Oregon City, OR 97045"),
    "The 1905": ("Boise", "830 N Shaver St, Portland, OR 97227"),
    "Tigardville Station": ("Tigard", "12370 SW Main St, Tigard, OR 97223"),
    # Batch four (Sep 23 2026), from a Facebook music group Nick pointed at.
    "Vancouver Elks Lodge": ("Vancouver, WA", "11605 SE McGillivray Blvd, Vancouver, WA 98683"),
    "Hoku Events": ("Central Eastside", "1125 SE Madison St, Portland, OR 97214"),
    "The Cazadero": ("Estacada", "352 SE Highway 211, Estacada, OR 97023"),
    "Hopworks Brewery": ("Creston-Kenilworth", "2944 SE Powell Blvd, Portland, OR 97202"),
    "Threshold Brewing": ("Montavilla", "403 SE 79th Ave, Portland, OR 97215"),
    "Beach Hut Deli Tigard": ("Tigard", "12436 SW Main St, Tigard, OR 97223"),
    "Chehalem Valley Brewing": ("Newberg", "2515 E Portland Rd Ste B, Newberg, OR 97132"),
    "Curious Comedy Theater": ("King", "5225 NE Martin Luther King Jr Blvd, Portland, OR 97211"),
    "Kickstand Comedy": ("Hosford-Abernethy", "1006 SE Hawthorne Blvd, Portland, OR 97214"),
    "Turn! Turn! Turn!": ("Humboldt", "8 NE Killingsworth St, Portland, OR 97211"),
    "The Off Beat": ("Kenton", "8440 N Interstate Ave, Portland, OR 97217"),
    "The Siren Theater": ("Boise/Mississippi", "3913 N Mississippi Ave, Portland, OR 97227"),
    "Walters Cultural Arts Center": ("Hillsboro", "527 E Main St, Hillsboro, OR 97123"),
    "Chehalem Cultural Center": ("Newberg", "415 E Sheridan St, Newberg, OR 97132"),
    "Trinity Episcopal Cathedral": ("Nob Hill/NW", "147 NW 19th Ave, Portland, OR 97209"),
    "CORNER14": ("Oregon City", "508 14th St, Oregon City, OR 97045"),
    "Polaris Hall": ("Overlook/N Portland", "635 N Killingsworth Ct"),
    "Mississippi Studios": ("Boise/Mississippi", "3939 N Mississippi Ave"),
    "Havalina": ("St. Johns", "8927 N Lombard St, Portland, OR 97203"),
    "Starday Tavern": ("Foster-Powell", "6517 SE Foster Rd, Portland, OR 97206"),
    "Holocene": ("Central Eastside", "1001 SE Morrison St"),
    "Dante's": ("Old Town/Chinatown", "350 W Burnside St"),
    "Star Theater": ("Old Town/Chinatown", "13 NW 6th Ave"),
    "The Get Down": ("Central Eastside", "615 SE Alder St"),
    "Showdown Saloon": ("Central Eastside", ""),
    "Alberta Rose Theatre": ("Alberta Arts", "3000 NE Alberta St"),
    "Arlene Schnitzer Concert Hall": ("Downtown", "1037 SW Broadway"),
    "Keller Auditorium": ("Downtown", "222 SW Clay St"),
    "Newmark Theatre": ("Downtown", "1111 SW Broadway"),
    "Brunish Theatre": ("Downtown", "1111 SW Broadway"),
    "Winningstad Theatre": ("Downtown", "1111 SW Broadway"),
    "Main Street": ("Downtown", "SW Main St"),
    "Moda Center": ("Lloyd/Rose Quarter", "1 N Center Ct St"),
    "Veterans Memorial Coliseum": ("Lloyd/Rose Quarter", "300 N Winning Way"),
    "Theater of the Clouds": ("Lloyd/Rose Quarter", "1 N Center Ct St"),
    "Jack London Revue": ("Downtown", "529 SW 4th Ave"),
    "Pioneer Courthouse Square": ("Downtown", "701 SW 6th Ave"),
    "Twilight Cafe & Bar": ("Hosford-Abernethy", "1420 SE Powell Blvd"),
    "No Fun": ("Buckman", "1709 SE Hawthorne Blvd"),
    "Bunk Bar": ("Central Eastside", "1028 SE Water Ave"),
    "Mississippi Pizza": ("Boise", "3552 N Mississippi Ave"),
    "Laurelthirst Public House": ("Kerns", "2958 NE Glisan St"),
    "Alberta Street Pub": ("Alberta Arts", "1036 NE Alberta St"),
    "Tomorrow's Verse": ("Beaumont-Wilshire", "4605 NE Fremont St, Portland, OR 97213"),
    "Cascades Amphitheater": ("Ridgefield, WA", "17200 NE Delfel Rd, Ridgefield, WA 98642"),
    # Columbia Gorge (Sep 2026). Outside Portland, so neighborhood is the
    # town, the way Cascades Amphitheater does it.
    "Trout Lake Hall": ("Trout Lake, WA", "15 Guler Rd, Trout Lake, WA 98650"),
    "The Ruins": ("Hood River, OR", "13 Railroad St, Hood River, OR 97031"),
    # Southern Oregon (Sep 29 2026, Nick) -- Out of Town.
    "Ashland Armory": ("Ashland, OR", "208 Oak St, Ashland, OR 97520"),
    "Talent Club": ("Talent, OR", "114 Talent Ave, Talent, OR 97540"),
    "Britt Pavilion": ("Jacksonville, OR", "350 S 1st St, Jacksonville, OR 97530"),
    # Dec 7 2026 (Nick: "add to site"): Monqui + AEG + Stumptown Coffee, the
    # old Lloyd Center Nordstrom. Opens Apr 27 2027. Address from AEG's feed.
    "Stumptown Music Hall": ("Lloyd/Rose Quarter", "1310 NE 9th Ave, Portland, OR 97232"),
}

def clean(s):
    s = (s or "").replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " ")
    return re.sub(r"\s+", " ", s).strip()

def about_cut(s, n=900):
    """An act blurb for the show page (Dec 3 2026): no stray leading "@",
    and when it is long, cut at the last full sentence before n characters
    rather than mid-word (Bodhi Mojo at The Goodfoot read "...The latest")."""
    s = re.sub(r"^[\s@#*\u2022|:;,.\-\u2013\u2014]+", "", clean(s))
    if len(s) <= n:
        return s
    cut = s[:n]
    m = re.search(r"^.*[.!?](?=\s)", cut)
    return m.group(0) if m and len(m.group(0)) >= n * 0.5 else cut.rsplit(" ", 1)[0] + "\u2026"

_ABOUT_JUNK = re.compile(r"(?i)\b(add to calendar|google calendar|icalendar|outlook 365|buy tickets|get tickets|tickets? (?:available|on sale)|click here)\b[^.!?]*[.!?]?")


def about_text(desc, title=""):
    """A venue's own words about the act, from a calendar description
    (Dec 3 2026, Nick: "why aren't all shows that have a band description
    displaying it?" -- only four readers kept one). Tags stripped, ticket and
    add-to-calendar boilerplate dropped; nothing back unless it reads like a
    sentence about the act (>= 40 chars, more than a price/age/time line,
    not just the title again)."""
    import html as _h
    t = _h.unescape(re.sub(r"<[^>]+>", " ", str(desc or "")))
    t = re.sub(r"https?://\S+", " ", t)
    t = _ABOUT_JUNK.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) < 40 or len(re.findall(r"[A-Za-z]{3,}", t)) < 6:
        return ""
    if title and t.lower().strip(" .!") == title.lower().strip(" .!"):
        return ""
    return about_cut(t)


def to_time(s):
    m = re.search(r'(\d{1,2})(?::(\d{2}))?\s*([ap])m', s, re.I)
    if not m:
        return ""
    h = int(m.group(1)); mm = m.group(2) or "00"; ap = m.group(3).upper()
    return f"{h}:{mm} {ap}M"

# ---- Show time, not doors (Sep 17 2026). Nick spotted the Robert Hunter night
# at Kennedy School listed at 6 PM when the venue says "doors at 6, show at 7":
# McMenamins cards read "6pm doors, 7pm show" and to_time() takes the first
# time it meets. The feed's time is the SHOW time wherever the venue states
# one. to_time() itself is unchanged; parsers whose text carries both call
# show_time() first.
_SHOW_AFTER = re.compile(r"\bshow\s*(?:time|starts?|at)?\s*[:@-]?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)", re.I)
# Jan 1 2027: "6pm doors, 7-9pm show" is a 7 PM show; the end of a range is never the show time (start_time reads the range).
_SHOW_BEFORE = re.compile(r"(?<![\d:])(?<!\d[-\u2013])(?<!\d\s[-\u2013]\s)(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)\s*show\b", re.I)
_RANGE_START = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(?:([ap])\.?m\.?)?\s*[-\u2013]\s*\d{1,2}(?::\d{2})?\s*([ap])\.?m", re.I)


def show_time(s):
    """The show time when the text states one ("Doors: 7pm Show: 8pm",
    "6pm doors, 7pm show"); "" when it doesn't."""
    s = s or ""
    m = _SHOW_AFTER.search(s) or _SHOW_BEFORE.search(s)
    return to_time(m.group(1).replace(".", "")) if m else ""


def start_time(s):
    """Show time if stated; else the START of a range ("6-9pm" is 6:00 PM,
    where to_time would read the 9pm); else the first time."""
    st = show_time(s)
    if st:
        return st
    m = _RANGE_START.search(s or "")
    if m:
        ap = (m.group(3) or m.group(4)).upper()
        return "%d:%s %sM" % (int(m.group(1)), m.group(2) or "00", ap)
    return to_time(s or "")


def infer_year(month, today):
    """The year of a date typed without one. Jan 1 2027: last night's New Year's
    Eve parties and December's leftovers were still on the venues' pages and
    came back as December 2027. Ten or more months ahead is last year's."""
    if month - today.month >= 10:
        return today.year - 1
    return today.year + 1 if month < today.month else today.year

class ChallengeError(Exception):
    """Raised when a response looks like a bot-wall / WAF challenge rather than
    real content, so per-venue isolation flags + skips it instead of parsing
    the challenge page as 0 events."""


_CHALLENGE_STATUS = {202, 403, 415, 429}
# Strong challenge signatures only. Deliberately NOT triggering on the bare
# word "captcha" (Laurelthirst's page has it as a harmless form label).
_CHALLENGE_SIGS = ("One moment", "Just a moment", "awsWafCookieDomainList", "gokuProps")


_BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


def _challenged(r):
    if r.status_code in _CHALLENGE_STATUS:
        return f"status {r.status_code}"
    for sig in _CHALLENGE_SIGS:
        if sig in r.text:
            return f"signature {sig!r}"
    return None


def fetch(url):
    r = requests.get(url, headers={"User-Agent":
        "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"}, timeout=30)
    why = _challenged(r)
    if why:
        # Some venues (e.g. WordPress hardened with a WAF) reject the aggregator UA.
        # Retry once with a plain browser UA before giving up.
        r = requests.get(url, headers={"User-Agent": _BROWSER_UA}, timeout=30)
        why = _challenged(r)
        if why:
            raise ChallengeError(f"challenge {why} from {url}")
    r.raise_for_status()
    return r.text


# ---- Per-show age restriction ------------------------------------------------
# Most venues in this feed publish an age restriction PER SHOW, in the same
# listing HTML we already fetch -- we were simply throwing it away. Reading it
# is strictly better than inferring a house policy: Aladdin's own FAQ says most
# of its shows are all-ages but to check the event page, and Wonder's listing
# carries both "all ages" and "ages 21 +" on different nights. A venue-level
# default would assert one answer for every show and be wrong on the exceptions.
#
# Three template families emit it, found by probing the live pages:
#   .event-age-restriction  (WLCR theme)   Revolution Hall, Mississippi/Polaris
#   .eventAgeRestriction    (RHP/Elementor) Holocene, Wonder, Miss. Pizza, Monqui
#   .age-restriction        (Suki child)    Dante's
# Monqui's carries d-none (visually hidden, still in the DOM) -- fine, we read
# the markup, not the rendering.
_AGE_SEL = ".event-age-restriction, .eventAgeRestriction, .age-restriction, .rhp-event-notes-box"

# Deliberately conservative. Anything unrecognized returns "" (UNKNOWN) rather
# than a guess: a wrong age sends someone to a door they can't get through, and
# "" is already a first-class state everywhere downstream.
_AGE_ALL_RE = re.compile(r"\ball\s*ages\b", re.I)
_AGE_21_RE = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?21\s*(?:\+|&|and)?\s*(?:over|up|plus)?\b", re.I)
_AGE_19_RE = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?19\s*(?:\+|&|and)\s*(?:over|up|plus)?(?!\w)", re.I)   # British Columbia's bars
_AGE_18_RE = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?18\s*(?:\+|&|and)?\s*(?:over|up|plus)?\b", re.I)


# "21 & Over to Drink" (Dec 7 2026) is a BAR rule, not a door rule: "All Ages
# to Enter, 21 & Over to Drink" means a kid gets in. Stumptown Music Hall's
# feed said it on every show and _norm_age read it as 21+. The drink clause
# is cut before any age is read, so what's left decides ("All Ages to
# Enter," -> all-ages; a bare "21+ to drink" -> unknown).
_AGE_DRINK_ONLY = re.compile(
    r"\b(?:ages?\s*)?(?:21|19)\s*(?:\+|&(?:amp;)?\s*(?:over|up)|and\s*(?:over|up)|or\s*over|over|plus)?\s*"
    r"(?:(?:w/?|with)\s*(?:valid\s*)?id\s*)?"
    r"(?:to\s+(?:drink|purchase\s+alcohol|consume\s+alcohol|buy\s+alcohol)|for\s+alcohol)\b", re.I)


def _cut_drink_rule(t):
    return _AGE_DRINK_ONLY.sub(" ", t)


# A restriction qualified by a time or a companion is NOT the same claim as the
# bare one. "All ages until 9pm" tells a parent their kid gets in; it does not
# tell them the kid gets thrown out mid-set. The three-value field cannot hold
# the qualifier, so these resolve to UNKNOWN rather than to the half-truth.
_AGE_CONDITIONAL = re.compile(
    r"\b(?:until|till|til|before|after|w/?\s*(?:a\s+)?(?:parent|guardian|adult)|"
    r"with\s+(?:a\s+)?(?:parent|guardian|adult)|accompanied)\b", re.I)


def _norm_age(text):
    """Normalize a venue's printed age restriction to the feed's vocabulary.

    Returns '21+', '19+' (British Columbia), '18+', 'all-ages', or '' (unknown). Checked most-restrictive
    first so a string carrying both ("All Ages / 21+ to drink") resolves to the
    restriction on ENTRY, which is what the field means."""
    t = clean(_cut_drink_rule(text or ""))
    if not t:
        return ""
    if _AGE_CONDITIONAL.search(t):
        return ""
    if _AGE_21_RE.search(t):
        return "21+"
    if _AGE_19_RE.search(t):
        return "19+"
    if _AGE_18_RE.search(t):
        return "18+"
    if _AGE_ALL_RE.search(t):
        return "all-ages"
    # Seen in the wild and deliberately NOT mapped: "Minors w/ parent or
    # guardian", "All ages until 9pm". Both are real door policies that the
    # three-value field cannot express, and flattening them to either answer
    # would be a lie. They stay unknown until the field can hold them.
    return ""


# Scanning a whole event BLURB is different from reading a dedicated age
# element, and needs a stricter pattern. _AGE_21_RE makes its trailing marker
# optional -- fine when the element contains nothing but the age, but in prose a
# bare "21" appears in dates ("Sat, Sep 21"), prices and street numbers. These
# require an explicit marker, so only a real age statement matches.
_AGE_TXT_ALL = re.compile(r"\ball\s*ages\b", re.I)
_AGE_TXT_21 = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?21\s*(?:\+|&\s*(?:over|up)|and\s+(?:over|up)|\s*over)", re.I)
_AGE_TXT_19 = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?19\s*(?:\+|&\s*(?:over|up)|and\s+(?:over|up)|\s*over)", re.I)
_AGE_TXT_18 = re.compile(r"(?<![$\d.])\b(?:ages?\s*)?18\s*(?:\+|&\s*(?:over|up)|and\s+(?:over|up)|\s*over)", re.I)


# ---- Price, when the source states one (Sep 20 2026, Nick's standing rule:
# photos, times, prices where available). Returns a short display string:
# "Free", "$12", "$10–15", "$20 adv / $25 door". Nothing when unsure.
_PRICE_FREE = re.compile(r"\b(free(?:\s+(?:show|admission|entry|event))?|no cover)\b", re.I)
_PRICE_RANGE = re.compile(r"\$\s?(\d{1,3}(?:\.\d{2})?)\s*(?:-|–|—|to)\s*\$?\s?(\d{1,3}(?:\.\d{2})?)")
_PRICE_ADV_DOOR = re.compile(r"\$\s?(\d{1,3}(?:\.\d{2})?)\s*(?:adv(?:ance)?|presale)\b.{0,12}?\$\s?(\d{1,3}(?:\.\d{2})?)\s*(?:cash\s+)?(?:door|dos)\b", re.I)
_PRICE_ONE = re.compile(r"\$\s?(\d{1,3}(?:\.\d{2})?)(?!\d)")


def _fmt_money(x):
    x = str(x)
    return x[:-3] if x.endswith(".00") else x


def _price_in_text(text):
    t = _unhtml(text or "")
    if not t:
        return ""
    m = _PRICE_ADV_DOOR.search(t)
    if m:
        return f"${_fmt_money(m.group(1))} adv / ${_fmt_money(m.group(2))} door"
    m = _PRICE_RANGE.search(t)
    if m:
        return f"${_fmt_money(m.group(1))}\u2013{_fmt_money(m.group(2))}"
    m = _PRICE_ONE.search(t)
    if m:
        return f"${_fmt_money(m.group(1))}"
    if _PRICE_FREE.search(t):
        return "Free"
    return ""


def _age_in_text(text):
    """Read an age restriction out of a longer event blurb, or ''.

    For parsers that have no per-event element to read -- Jack London Revue
    prints "Doors: 7:00pm Show: 8:00pm Ages 21+." inside a description that
    then runs on into the artist bio. Same conservative contract as _norm_age:
    unrecognized or conditional means UNKNOWN, never a guess.

    The conditional check is scoped to a window around the age phrase, not the
    whole blurb. Checking the whole text was how every Jack London show came
    back unknown: "George Benson's reaction after hearing the Mel Brown B-3
    Organ Group" contains "after", and the guard read that as an "all ages
    until/after 9pm" qualifier. A qualifier that actually modifies the age
    sits next to it; one three sentences into a bio does not."""
    t = clean(_cut_drink_rule(text or ""))
    if not t:
        return ""
    for rx, val in ((_AGE_TXT_21, "21+"), (_AGE_TXT_19, "19+"), (_AGE_TXT_18, "18+"), (_AGE_TXT_ALL, "all-ages")):
        m = rx.search(t)
        if not m:
            continue
        window = t[max(0, m.start() - 40):m.end() + 40]
        if _AGE_CONDITIONAL.search(window):
            return ""
        return val
    return ""


def _age_map_by_event_url(soup, max_up=6):
    """Map each event URL on a listing page to its age, or {}.

    For RHP-family listings (Wonder, Roseland, Monqui) where the age element is
    NOT inside the event container the parser iterates -- probing the live pages
    showed 0 of 50 Wonder thumbs and 0 of 47 Roseland thumbs contain one; the
    thumb holds only the date. So instead of searching down from the event,
    search UP from each age node to the card that owns it.

    An age is only claimed while the ancestor holds exactly ONE distinct event
    URL. Past that the card boundary is gone and the age could belong to a
    neighbouring show, so it is dropped rather than guessed.

    Junk nodes fall out for free: Wonder emits 78 age elements for 50 events
    because .cust_age placeholders contain just a comma, and _norm_age turns
    those into '' which is skipped."""
    out = {}
    for node in soup.select(_AGE_SEL):
        age = _norm_age(node.get_text(" ", strip=True))
        if not age:
            continue
        anc = node
        for _ in range(max_up):
            anc = anc.parent
            if anc is None or getattr(anc, "name", None) is None:
                break
            hrefs = {a["href"].split("?")[0]
                     for a in anc.select('a[href*="/event/"]') if a.get("href")}
            if len(hrefs) == 1:
                out.setdefault(hrefs.pop(), age)
                break
            if len(hrefs) > 1:
                break
    return out


_RHP_IMG_SEL = "img.rhp-event__image--list, .rhp-events-event-image img, img.eventListImage"


def _img_map_by_event_url(soup, max_up=6):
    """Map each event URL on an RHP listing to its poster, or {}.

    Same shape as _age_map_by_event_url: the poster <img> is not inside the
    thumb the parser iterates, so search UP from each image to the card that
    owns exactly one event URL. Roseland and Hawthorne carry a poster on
    every card (47/47, 61/61 on captured pages) and the parsers never read
    them -- 42% of the feed had an image, and the misses were exactly the
    template venues that always have one."""
    out = {}
    for im in soup.select(_RHP_IMG_SEL):
        src = (im.get("src") or im.get("data-src") or "").strip()
        if not src or src.startswith("data:"):
            continue
        anc = im
        for _ in range(max_up):
            anc = anc.parent
            if anc is None or getattr(anc, "name", None) is None:
                break
            hrefs = {a["href"].split("?")[0]
                     for a in anc.select('a[href*="/event/"]') if a.get("href")}
            if len(hrefs) == 1:
                out.setdefault(hrefs.pop(), src)
                break
            if len(hrefs) > 1:
                break
    return out


def _age_positional(soup, n_events):
    """Ages for a listing whose parser has no per-event container at all.

    Wonder Ballroom keys events by slug off loose anchors, so there is nothing
    to scope a lookup to. Its parser already pairs show times to events by
    document order, and the age divs sit in the same order.

    Positional pairing is only safe while the counts line up exactly -- one
    missing age would shift every later show onto the wrong door policy, which
    is precisely the mislabelling worth avoiding. So this returns a usable list
    ONLY on an exact match, and otherwise gives back nothing and leaves every
    show unknown."""
    nodes = soup.select(".eventAgeRestriction, .event-age-restriction, .age-restriction")
    if len(nodes) != n_events:
        return None
    return [_norm_age(n.get_text(" ", strip=True)) for n in nodes]


def _age_from(el):
    """Read the age restriction out of one event's container element, or ''."""
    if el is None:
        return ""
    for node in el.select(_AGE_SEL):
        age = _norm_age(node.get_text(" ", strip=True))
        if age:
            return age
    return ""


def _age_near(el, max_up=6):
    """Age for an event whose age element sits OUTSIDE its own container.

    Monqui is the case: the parser iterates .rhp-event-thumb, but the
    .eventAgeRestriction div lives five levels up in a sibling branch, so
    _age_from(thumb) finds nothing. Hardcoding the intervening class names
    (.bottomSection, .rhp-event-info) would break the next time Elementor
    reshuffles the card.

    Instead, climb until an ancestor contains an age element -- but only accept
    it while that ancestor still holds exactly ONE event link. The moment an
    ancestor covers two events we have left the card and any age we read could
    belong to the wrong show, so we stop and return unknown. That makes the
    card boundary self-validating rather than a guess about markup."""
    if el is None:
        return ""
    node = el
    for _ in range(max_up):
        node = node.parent
        if node is None or getattr(node, "name", None) is None:
            break
        # Left the card once a SECOND, DIFFERENT event is in scope -- an age
        # read here could be the neighbouring show's. Unknown beats wrong.
        #
        # Count distinct hrefs, not <a> elements: one card links to its own
        # event several times (artwork, title, ticket button), so counting
        # elements made this trip on the very first step and the walk never
        # got anywhere. That is exactly why the first Monqui attempt changed
        # nothing -- Crystal and Edgefield stayed unknown.
        hrefs = {a["href"].split("?")[0].rstrip("/")
                 for a in node.select('a[href*="/event/"]') if a.get("href")}
        if len(hrefs) > 1:
            break
        age = _age_from(node)
        if age:
            return age
    return ""


def _img_from(el, needle):
    """First <img> src under el whose src/data-src contains needle, else ''."""
    if el is None:
        return ""
    for im in el.find_all("img"):
        s = im.get("src") or im.get("data-src") or ""
        if needle in s:
            return s.strip()
    return ""

def _bump(url):
    """Bump HoldMyTicket Cloudinary thumbnail width to a larger size."""
    return url.replace("/w_225/", "/w_600/") if url else url

# ---- Mammoth NW (roselandpdx.com) --------------------------------------------
# On the live page each event has SEPARATE links: one whose text is just the date
# ("Fri, Jun 05") and another whose text is the title. We trigger on the date-link,
# then find the title-link within the same event block.
DATE_ONLY = re.compile(r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s+([A-Z][a-z]{2})\s+(\d{1,2})')

def _normalize_ws(s):
    # turn every kind of unicode space (incl. \xa0 nbsp) into a plain space
    return re.sub(r'\s+', ' ', re.sub(r'[\u00a0\u2009\u202f\u200b]', ' ', s or '')).strip()

def date_link_match(text):
    """True only when link text is essentially just a date (short), tolerant of
    any unicode whitespace. Returns the regex match or None."""
    t = _normalize_ws(text)
    if len(t) > 18:
        return None
    return DATE_ONLY.search(t)

def parse_mammoth(html, today):
    soup = BeautifulSoup(html, "html.parser")
    # All anchors in document order. Events appear as: [date-link][title-link]...
    # [venue-link][etix-link][More Info-link], then the next event's date-link.
    anchors = soup.find_all("a", href=True)
    # Roseland prints the age in a .rhp-event-notes-box that sits OUTSIDE the
    # event thumb (0 of 47 thumbs contain one), and outside the `seg` text
    # window this parser builds -- which is why scanning seg found nothing.
    # Resolve it by event URL instead.
    age_by_url = _age_map_by_event_url(soup)
    img_by_url = _img_map_by_event_url(soup)
    shows = []
    seen = set()

    for i, a in enumerate(anchors):
        if "/event/" not in a["href"]:
            continue
        m = date_link_match(a.get_text())
        if not m:
            continue
        url = a["href"].split("?")[0]
        if url in seen:
            continue
        seen.add(url)
        mon = MONTHS[m.group(2)]; day = int(m.group(3))
        date = f"{infer_year(mon, today)}-{mon:02d}-{day:02d}"

        # Look ahead in document order for this event's details, stopping when we
        # reach the NEXT event's date-link.
        title, venue, tix, support, showtime = "", "Roseland Theater", url, "", ""
        for b in anchors[i+1:i+12]:
            bt = clean(b.get_text())
            href = b.get("href", "")
            if "/event/" in href and date_link_match(b.get_text()):
                break  # next event started
            if not title and "/event/" in href and bt and bt.lower() != "more info":
                title = bt
            if "/venue/" in href and bt in VENUE_INFO:
                venue = bt
            if "etix.com" in href:
                tix = b["href"]
        if not title:
            continue

        # support act + show time: collect the elements BETWEEN this date anchor and
        # the next event's date anchor (document order), and read them from there.
        between = []
        for el in a.next_elements:
            # stop at the next event date-link
            if getattr(el, "name", None) == "a" and "/event/" in (el.get("href") or "") \
               and date_link_match(el.get_text()):
                break
            between.append(el)
            # Was 60. The show time sits 75-89 elements past the date link
            # on both roselandpdx.com and hawthornetheatre.com (measured on
            # captured pages, Sep 2026), so the window closed before
            # reaching it and every Roseland show shipped without a time --
            # 0 of 41 in the live feed while every other RHP venue was
            # 100%. Nothing flagged it: a missing time is not an error, the
            # row is still valid, it just says less. 160 leaves headroom.
            if len(between) > 160:
                break
        seg = clean(" ".join(getattr(el, "string", "") or "" for el in between
                             if getattr(el, "string", None)))
        sm = re.search(r'Show:\s*([\d:]+\s*[ap]m)', seg, re.I)
        if sm:
            showtime = to_time(sm.group(1))
        # Terminators widened when the window grew from 60 to 160 elements:
        # the page lists the support act twice (thumb + info) and the window
        # now also crosses HTML comments ("end event image container"), all of
        # which arrive in seg as bare strings. Without stopping at a second
        # "with", a "Show:", or a comment fragment, the capture ran on and
        # appended junk to titles -- and titles feed slugs, so that would have
        # orphaned every attendance row and comment on those shows.
        # Search for a support act only OUTSIDE the title. Some venues write
        # the support into the headline itself ("... ft. AmpLive with Special
        # Guest Brother Ali") and leave the sub-header empty; the "with" in
        # that headline then read as a support line and the title came out
        # doubled: "X with Y (w/ Y X)" -- 197 characters. Removing every copy
        # of the title from the window first means a "with" that belongs to
        # the title cannot start a capture. If the support lives only in the
        # title, the title already says it, and nothing is appended.
        seg_support = seg.replace(title, " ") if title else seg
        wm = re.search(r'\bwith\s+(.+?)(?:\s+All Ages|\s+\d+\+|\s+Doors:|\s+Show:'
                       r'|\s+with\s|\s+end\s|\s+Ages\s|\s+\d+\s*&\s*Over|$)', seg_support)
        if wm:
            support = clean(wm.group(1))

        nb, addr = VENUE_INFO.get(venue, ("Portland", ""))
        full = f"{title} (w/ {support})" if support else title
        shows.append({"title": full, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime, "venueUrl": tix,
                      "imageUrl": img_by_url.get(url.split("?")[0], ""),
                      # Keyed on the /event/ page URL (`url`), not `tix`: tix is
                      # overwritten with the etix.com ticket link, which is not
                      # what the age map is keyed by. Verified against the real
                      # page: the map resolves 46 of 47 events; the tix lookup
                      # resolved 1.
                      "age": age_by_url.get(url.split("?")[0], "") or _age_in_text(seg)})

    if not shows:
        ev_links = [a for a in soup.find_all("a", href=True) if "/event/" in a["href"]]
        print(f"    [debug] event-links found={len(ev_links)}")
        for a in ev_links[:6]:
            raw = a.get_text()
            print(f"    [debug] raw={raw!r} norm={_normalize_ws(raw)!r} match={bool(date_link_match(raw))}")
    return shows

# ---- Dante's (danteslive.com) ------------------------------------------------
# Each event has an <a href=".../tm-event/..." title="TITLE - DD/MM/YY"> plus a
# nearby "Show: N pm" and a ticketweb link.
DANTES_DATE = re.compile(r'-\s*(\d{2})/(\d{2})/(\d{2})\s*$')

def parse_dantes(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    for a in soup.find_all("a", href=True, title=True):
        if "/tm-event/" not in a["href"]:
            continue
        title_attr = a.get("title", "")
        m = DANTES_DATE.search(title_attr)
        if not m:
            continue
        # event header anchor (the text one; skip if it wraps only an <img>)
        link_text = clean(a.get_text())
        if not link_text:  # image-only anchor, skip; the text anchor has the same title
            continue
        url = a["href"].split("?")[0]
        dd, mm, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        date = f"20{yy:02d}-{mm:02d}-{dd:02d}"
        key = (url, date)
        if key in seen:
            continue
        seen.add(key)
        title = clean(re.sub(r'-\s*\d{2}/\d{2}/\d{2}\s*$', '', title_attr))
        # show time + ticketweb from the enclosing block
        block = a.find_parent(["article", "div", "li"]) or a.parent
        # find_parent takes the TIGHTEST match, and on danteslive.com that is
        # the .tw-name wrapper -- 17 characters of text, no time in it. The
        # .tw-event-time-complete element sits one level up. So climb until
        # the block holds a time element, but only while it still holds
        # exactly one event name; past that we'd be reading the neighbour's
        # card. Measured on the captured page: 0 of 48 shows had a time
        # before, 48 of 48 after.
        for _ in range(4):
            if block.select_one(".tw-event-time-complete, .tw-event-time"):
                break
            up = block.parent
            if up is None or getattr(up, "name", None) is None:
                break
            if len(up.select(".tw-name")) != 1:
                break
            block = up
        btext = clean(block.get_text(" "))
        sm = re.search(r'Show:\s*([\d:]+\s*[ap]m)', btext, re.I)
        showtime = to_time(sm.group(1)) if sm else ""
        # venueUrl stays the venue's own event page: it carries the
        # description, poster and door info, and it is the venue's own
        # property. ticketUrl is the ticketing platform link, stored
        # separately so an affiliate wrapper can be applied to it later
        # without touching the venue link or the render.
        # The TicketWeb link is in .tw-info-price-buy-tix, which sits under
        # the event's .tw-section -- outside `block`, which stops as soon as
        # it holds a time element. Climb to the section, but only while it
        # still holds exactly one event name, so a neighbour's ticket link
        # can never be attached to this show.
        scope = block
        for _ in range(4):
            if scope.find("a", href=re.compile(r'ticketweb\.com')):
                break
            up = scope.parent
            if up is None or getattr(up, "name", None) is None:
                break
            if len(up.select(".tw-name")) != 1:
                break
            scope = up
        tlink = scope.find("a", href=re.compile(r'ticketweb\.com'))
        tixurl = tlink["href"] if tlink else ""
        # The poster (img.event-img on i.ticketweb.com) sits in the same
        # scope as the ticket link. Same helper Star Theater and JLR use.
        img = _img_from(scope, "i.ticketweb.com")
        tix = url
        nb, addr = VENUE_INFO["Dante's"]
        shows.append({"title": title, "venue": "Dante's", "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime, "venueUrl": tix,
                      "ticketUrl": tixurl,
                      "imageUrl": img, "age": _age_from(block) or _age_in_text(btext)})
    return shows


# ---- Mississippi Studios + Polaris Hall (mississippistudios.com) --------------
# One page lists both venues (and sometimes Revolution Hall). The etix ticket URL
# slug (...-portland-<venue>) is the reliable venue signal. Date comes from the
# "Weekday, Month D, YYYY" headings above each event.
MS_DATE_HDR = re.compile(r'(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})')

def _venue_from_etix(url):
    for slug, name in VENUE_BY_SLUG.items():
        if slug in url:
            return name
    return None

# ---- Wonder Ballroom (wonderballroom.com/events/) ----------------------------
# In document order each event is: a dated /event/ link ("Sat, Jun 06, 2026")
# (sometimes duplicated), then the title /event/ link, then optional <h4> support,
# "Doors : 7 pm, Show : 8 pm", and an etix link. Trigger on the dated link, pair
# with the next non-date /event/ link for the title, then walk forward from the
# title for support/time/tickets. Dedupe on the /event/ slug.
WB_DATE = re.compile(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2}),\s+(\d{4})')

def parse_wonder(html, today):
    soup = BeautifulSoup(html, "html.parser")
    anchors = soup.find_all("a", href=True)
    shows = []
    seen = set()
    for i, a in enumerate(anchors):
        if "/event/" not in a["href"]:
            continue
        m = WB_DATE.search(clean(a.get_text()))
        if not m:
            continue
        slug = a["href"].split("?")[0]
        if slug in seen:
            continue
        seen.add(slug)
        date = f"{int(m.group(3))}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
        title, title_anchor = "", None
        for b in anchors[i+1:i+8]:
            if "/event/" not in b["href"]:
                continue
            bt = clean(b.get_text())
            if not bt or WB_DATE.search(bt) or bt.lower() == "more info":
                continue
            title, title_anchor = bt, b
            break
        if not title_anchor:
            continue
        support, showtime, tix = "", "", slug
        for el in title_anchor.find_all_next(["a", "h4", "div", "h2"], limit=14):
            if el.name == "a" and "/event/" in (el.get("href") or "") \
               and WB_DATE.search(clean(el.get_text())):
                break
            etx = clean(el.get_text())
            if el.name == "h4" and not support:
                support = re.sub(r'^(With special guests?|with)\s+', '', etx, flags=re.I).strip()
            sm = re.search(r'Show\s*:\s*([\d:]+\s*[ap]m)', etx, re.I)
            if sm and not showtime:
                showtime = to_time(sm.group(1))
            if el.name == "a" and "etix.com" in (el.get("href") or ""):
                tix = el["href"]
        full = f"{title} (w/ {support})" if support else title
        shows.append({"title": full, "venue": "Wonder Ballroom",
                      "neighborhood": "Eliot/Boise", "address": "128 NE Russell St",
                      "date": date, "time": showtime, "venueUrl": tix, "imageUrl": ""})
    if not shows:
        ev = [a for a in anchors if "/event/" in a["href"]]
        print(f"    [debug-wb-v2] event-links={len(ev)}")
        for a in ev[:5]:
            print(f"    [debug-wb-v2] text={clean(a.get_text())!r}")
    return shows

# ---- Mississippi Studios + Polaris Hall (mississippistudios.com) --------------
# One page lists both venues (and sometimes Revolution Hall). The etix ticket URL
# slug (...-portland-<venue>) is the reliable venue signal. Date comes from the
# "Weekday, Month D, YYYY" headings above each event.
MS_DATE_HDR = re.compile(r'(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})')

def _venue_from_etix(url):
    for slug, name in VENUE_BY_SLUG.items():
        if slug in url:
            return name
    return None

_ETIX_HREF = re.compile("etix[.]com")
_ETIX_CDN = re.compile("cdn[.]etix[.]com")


def parse_msstudios(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    cur_date = None
    # Walk headings and content in document order.
    for el in soup.find_all(["h5", "h2", "h4", "p", "div"]):
        t = clean(el.get_text())
        if el.name == "h5":
            m = MS_DATE_HDR.search(t)
            if m and m.group(1) in MONTHS_FULL:
                cur_date = f"{int(m.group(3))}-{MONTHS_FULL[m.group(1)]:02d}-{int(m.group(2)):02d}"
            continue
        if el.name == "h2":
            a = el.find("a", href=True)
            if not a or "etix.com" not in (a.get("href") or ""):
                continue
            url = a["href"]
            venue = _venue_from_etix(url)
            if not venue or not cur_date:
                continue
            key = (url, cur_date)
            if key in seen:
                continue
            seen.add(key)
            title = re.sub(r'^SOLD OUT:\s*', '', clean(a.get_text()))
            # show time + support from following siblings until next h2/h5
            support, showtime = "", ""
            for sib in el.find_all_next(["h2", "h5", "h4", "div", "p"], limit=8):
                if sib.name in ("h2", "h5"):
                    break
                st = clean(sib.get_text())
                if sib.name == "h4" and not support:
                    support = st
                sm = re.search(r'Show:\s*([\d:]+\s*[AP]M)', st, re.I)
                if sm and not showtime:
                    showtime = to_time(sm.group(1))
            nb, addr = VENUE_INFO.get(venue, ("Portland", ""))
            full = f"{title} (w/ {support})" if support else title
            # The poster is a cdn.etix.com image in .event__inner, two levels
            # above the h2. Climb only while the ancestor holds exactly one
            # event heading, so a neighbour's poster is never attached. 30 of
            # 60 events carried one on the captured page; the rest are blank.
            img = ""
            box = el
            for _ in range(4):
                box = box.parent
                if box is None or getattr(box, "name", None) is None:
                    break
                if len([h for h in box.find_all("h2") if h.find("a", href=_ETIX_HREF)]) != 1:
                    break
                cand = box.find("img", src=_ETIX_CDN)
                if cand:
                    img = cand["src"]
                    break
            shows.append({"title": full, "venue": venue, "neighborhood": nb,
                          "address": addr, "date": cur_date, "time": showtime, "venueUrl": url,
                          "imageUrl": img})
    return shows


# ---- Wonder Ballroom (wonderballroom.com/events/) ----------------------------
# Each event: a dated /event/ link ("Fri, May 29, 2026"), a title <h2>, optional
# <h4> support, "Doors : 7 pm, Show : 8 pm", and an etix ticket link.
WB_DATE = re.compile(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2}),\s+(\d{4})')

def _wonder_rhp_rows(soup, today):
    """Dec 17 2026: wonderballroom.com moved to the RHP events theme (same as
    Doug Fir / Alberta Rose): one .rhpSingleEvent card per show, a month
    separator ("January 2027") before each month's cards, the date as
    "Sat, Jan 09" with no year, "Show: 6 pm", age in .eventAgeRestriction,
    price in .eventCost, an etix BUY TICKETS button, poster in the card.
    Event links are now /event/<slug>/wonder-ballroom/portland-oregon/.
    The old dated-anchor reader needed "Jan 9, 2027" and found nothing."""
    nb, addr = VENUE_INFO.get("Wonder Ballroom", ("Eliot/Boise", "128 NE Russell St"))
    shows, seen = [], set()
    year_hint = None
    for el in soup.select(".rhp-events-list-separator-month, .rhpSingleEvent"):
        if "rhpSingleEvent" not in (el.get("class") or []):
            m = re.search(r"([A-Za-z]+)\s+(\d{4})", clean(el.get_text(" ")))
            if m and MONTHS.get(m.group(1)[:3].title()):
                year_hint = (MONTHS[m.group(1)[:3].title()], int(m.group(2)))
            continue
        de = el.select_one(".singleEventDate") or el.select_one("#eventDate")
        a = el.select_one("a#eventTitle") or el.select_one("a.url")
        if not de or not a:
            continue
        dm = re.search(r"([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2})(?:,\s*(\d{4}))?", clean(de.get_text(" ")))
        mo = MONTHS.get(dm.group(1).title()) if dm else None
        if not mo:
            continue
        if dm.group(3):
            yr = int(dm.group(3))
        elif year_hint and year_hint[0] == mo:
            yr = year_hint[1]
        else:
            yr = infer_year(mo, today)
        date = f"{yr:04d}-{mo:02d}-{int(dm.group(2)):02d}"
        h2 = a.select_one("h2")
        title = clean(h2.get_text(" ")) if h2 else clean(a.get("title") or a.get_text(" "))
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        if not title or (date, title.lower()) in seen:
            continue
        seen.add((date, title.lower()))
        url = a.get("href", "").split("?")[0]
        tix = ""
        for b in el.select("a[href]"):
            if "etix.com" in b["href"]:
                tix = b["href"]
                break
        te = el.select_one(".eventDateDetails") or el.select_one(".eventDoorStartDate")
        sm = re.search(r"Show:?\s*([\d:]+\s*[ap]\.?m)", clean(te.get_text(" ")) if te else "", re.I)
        im = el.select_one("img")
        img = ((im.get("src") or im.get("data-src") or "").strip()) if im else ""
        if img.startswith("data:"):
            img = ""
        row = {"title": title, "venue": "Wonder Ballroom", "neighborhood": nb, "address": addr,
               "date": date, "time": to_time(sm.group(1)) if sm else "",
               "venueUrl": tix or url, "imageUrl": img, "age": _age_from(el)}
        ce = el.select_one(".eventCost")
        pr = _price_in_text(clean(ce.get_text(" "))) if ce else ""
        if pr:
            row["price"] = pr
        shows.append(row)
    return shows


def parse_wonder(html, today):
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one(".rhpSingleEvent"):
        rows = _wonder_rhp_rows(soup, today)
        if rows:
            return rows
    events = {}
    for a in soup.find_all("a", href=True):
        if "/event/" not in a["href"]:
            continue
        slug = a["href"].split("?")[0]
        txt = clean(a.get_text())
        e = events.setdefault(slug, {"date": None, "title": None})
        m = WB_DATE.search(txt)
        if m and not e["date"]:
            e["date"] = f"{int(m.group(3))}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
        elif txt and txt.lower() != "more info" and not m and not e["title"]:
            e["title"] = txt

    # show times appear in document order as "Show : 8 pm" per event
    show_times = re.findall(r'Show\s*:?\s*([\d:]+\s*[apAP][mM])', soup.get_text(" "))
    # Ages come from the card that owns each event link, not from the thumb --
    # a live probe found 0 of 50 thumbs contain an age element.
    age_by_url = _age_map_by_event_url(soup)
    img_by_url = _img_map_by_event_url(soup)
    shows = []
    ti = 0
    for slug, e in events.items():
        if not e["date"] or not e["title"]:
            continue
        tix = slug
        for a in soup.find_all("a", href=True):
            if "etix.com" in a["href"] and e["title"][:12].lower() in clean(a.get("title", "")).lower():
                tix = a["href"]
                break
        showtime = to_time(show_times[ti]) if ti < len(show_times) else ""
        ti += 1
        shows.append({"title": e["title"], "venue": "Wonder Ballroom",
                      "neighborhood": "Eliot/Boise", "address": "128 NE Russell St",
                      "date": e["date"], "time": showtime, "venueUrl": tix,
                      "imageUrl": img_by_url.get(slug.split("?")[0], ""),
                      "age": age_by_url.get(slug.split("?")[0], "")})
    return shows
# ---- Holocene (holocene.org/events/) -----------------------------------------
# Each event: a title <h2> linking to /event/... with an etix ticket link whose
# slug ends -portland-holocene, a "Day, Mon DD" date line, "Doors: X pm", and an
# optional presenter line. Same etix-slug approach as Mississippi/Polaris.
HOLO_DATE = re.compile(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\b')

# Oct 28 2026: Holocene rebuilt the site. /events/ now redirects to /calendar,
# one <article class="crow"> per show: the date is in the event link
# (/events/2026-10-29-slug), "9PM \u00b7 21+" in .crow-when, an Etix "Tickets"
# link (or "At the door"), and a poster served as /img/150/<base64 of the Etix
# 1200w image URL> -- decoded so the feed gets the full-size poster.
def _holo_poster(src):
    import base64
    b = (src or "").split("/img/150/")[-1].split("?")[0] if "/img/150/" in (src or "") else ""
    if not b:
        return ""
    try:
        u = base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8", "ignore")
    except Exception:
        u = ""
    return u if u.startswith("http") else "https://www.holocene.org" + src.split("?")[0]


def parse_holocene_crow(soup, today):
    out, seen = [], set()
    for art in soup.select("article.crow"):
        a = art.select_one(".crow-title a[href]")
        if not a:
            continue
        href = a["href"].split("?")[0]
        m = re.search(r"/events/(\d{4})-(\d{2})-(\d{2})-", href)
        title = clean(a.get_text(" "))
        if not m or not title:
            continue
        try:
            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        page = href if href.startswith("http") else "https://www.holocene.org" + href
        if (d, page) in seen:
            continue
        seen.add((d, page))
        when = clean((art.select_one(".crow-when") or a).get_text(" "))
        am = re.search(r"\b(all ages|\d{2}\+)", when, re.I)
        tix = next((x["href"] for x in art.select("a[href]") if "etix.com" in x["href"]), "")
        im = art.select_one("img[src]")
        buy = clean(" ".join(x.get_text(" ") for x in art.select(".spec-buy")))
        row = {"title": title, "venue": "Holocene",
               "neighborhood": "Central Eastside", "address": "1001 SE Morrison St",
               "date": d.isoformat(), "time": to_time(when),
               "venueUrl": page, "ticketUrl": tix,
               "imageUrl": _holo_poster(im["src"]) if im else "",
               "age": ("All Ages" if am and am.group(1).lower() == "all ages" else (am.group(1) if am else ""))}
        if re.search(r"sold\s*out", buy, re.I) or any("sold-out" in (x.get("class") or []) for x in art.select(".spec-buy")):
            row["soldOut"] = True
        out.append(row)
    return out


def parse_holocene(html, today):
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one("article.crow"):
        return parse_holocene_crow(soup, today)
    img_by_url = _img_map_by_event_url(soup)  # 60/60 on the captured page
    text = clean(soup.get_text(" "))
    events = {}
    order = []
    for a in soup.find_all("a", href=True):
        if "/event/" not in a["href"]:
            continue
        slug = a["href"].split("?")[0]
        txt = clean(a.get_text())
        if slug not in events:
            events[slug] = {"title": None, "tix": None}
            order.append(slug)
        if txt and txt.lower() != "more info" and not events[slug]["title"]:
            events[slug]["title"] = txt
        if "etix.com" in a["href"] and "-holocene" in a["href"] and not events[slug]["tix"]:
            events[slug]["tix"] = a["href"]
    # dates appear in document order as "Day, Mon DD" lines; map them to events by order
    dates = HOLO_DATE.findall(text)
    times = re.findall(r'Doors?:?\s*([\d:]+\s*[apAP][mM])', text)
    shows = []
    di = 0
    for slug in order:
        e = events[slug]
        if not e["title"]:
            continue
        date_iso = None
        showtime = ""
        if di < len(dates):
            _, mon, day = dates[di]
            mo = MONTHS[mon]; d = int(day)
            yr = infer_year(mo, today)
            date_iso = f"{yr}-{mo:02d}-{d:02d}"
            if di < len(times):
                showtime = to_time(times[di])
            di += 1
        if not date_iso:
            continue
        shows.append({"title": e["title"], "venue": "Holocene",
                      "neighborhood": "Central Eastside", "address": "1001 SE Morrison St",
                      "date": date_iso, "time": showtime, "venueUrl": e["tix"] or slug,
                      "imageUrl": img_by_url.get((e["tix"] or slug or "").split("?")[0], "")
                                  or img_by_url.get((slug or "").split("?")[0], "")})
    return shows
# ---- Revolution Hall (revolutionhall.com) ------------------------------------
# The events are NOT in the static page and the site does NOT use the
# "Weekday, Month D, YYYY" headings parse_msstudios relies on. Instead the calendar
# loads via a WordPress AJAX endpoint: a POST to admin-ajax.php with action
# crb_get_searched_events_markup and a "feed" param, returning a JSON-encoded HTML
# string of ~30 .event-wrapper blocks per page. We paginate until a short page.
# The building has two rooms; the etix slug (-show-bar-at-revolution-hall vs plain
# -revolution-hall) tells them apart.
REVHALL_AJAX = ("https://www.revolutionhall.com/wp-admin/admin-ajax.php"
                "?action=crb_get_searched_events_markup")
REVHALL_DATE = re.compile(r'([A-Z][a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,\s+(\d{4})')

def _revhall_post_page(page):
    body = (f"feed=all&style=default&page={page}"
            f"&feed_id=feed-primary&query=&page_id=6")
    r = requests.post(REVHALL_AJAX, data=body, timeout=30, headers={
        "User-Agent": "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)",
        "Content-type": "application/x-www-form-urlencoded"})
    r.raise_for_status()
    return json.loads(r.text)  # endpoint returns the markup as a JSON string

def _revhall_date(dtxt, today):
    low = dtxt.lower()
    if low.startswith("tonight"):
        return today.isoformat()
    if low.startswith("tomorrow"):
        return (today + datetime.timedelta(days=1)).isoformat()
    m = REVHALL_DATE.search(dtxt)
    if not m:
        return None
    mon3 = m.group(1)[:3]
    if mon3 not in MONTHS:
        return None
    mon, day = MONTHS[mon3], int(m.group(2))
    year = int(m.group(3)) if m.group(3) else infer_year(mon, today)
    return f"{year}-{mon:02d}-{day:02d}"

def _revhall_events(markup, today, seen, shows):
    """Parse one chunk of .event-wrapper markup into `shows`; return wrapper count."""
    soup = BeautifulSoup(markup, "html.parser")
    wrappers = soup.select(".event-wrapper")
    for ev in wrappers:
        a = ev.select_one(".event__content h3 a[href]")
        if not a:
            continue
        url = a["href"].split("?")[0]
        slug = url.rsplit("/", 1)[-1]
        venue = ("Revolution Hall (Show Bar)"
                 if "show-bar-at-revolution-hall" in slug else "Revolution Hall")
        df = ev.select_one(".event-date--full")
        date = _revhall_date(clean(df.get_text()) if df else "", today)
        if not date:
            continue
        key = (url, date)
        if key in seen:
            continue
        seen.add(key)
        title = re.sub(r'^SOLD OUT:\s*', '', clean(a.get_text()))
        h4 = ev.select_one(".event__content h4")
        support = re.sub(r'^with\s+', '', clean(h4.get_text()), flags=re.I) if h4 else ""
        st = ev.select_one(".event-doors-showtime")
        showtime = ""
        if st:
            sm = re.search(r'Show:?\s*([\d:]+\s*[ap]m)', clean(st.get_text()), re.I)
            if sm:
                showtime = to_time(sm.group(1))
        # Both rooms share the building address; VENUE_INFO keys the main name.
        nb, addr = VENUE_INFO["Revolution Hall"]
        full = f"{title} (w/ {support})" if support else title
        img = _img_from(ev, "performance-image")
        shows.append({"title": full, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime, "venueUrl": url,
                      "imageUrl": img, "age": _age_from(ev)})
    return len(wrappers)

def parse_revolutionhall(html, today):
    shows, seen = [], set()
    # The GET'd page embeds page 1; if so, AJAX-paginate from page 2, else from 1.
    page = 2 if _revhall_events(html, today, seen, shows) else 1
    while page <= 15:
        try:
            markup = _revhall_post_page(page)
        except Exception as e:
            print(f"    [revhall] page {page} error {e}")
            break
        if _revhall_events(markup, today, seen, shows) < 30:
            break  # short page = last page
        page += 1
    return shows


def parse_aladdin(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    for ev in soup.select(".event--list-style"):
        a = next((x for x in ev.find_all("a", href=True)
                  if "etix.com/ticket/p/" in x["href"]), None)
        if not a:
            continue
        url = a["href"].split("?")[0]
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        # filter out non-Aladdin cross-listings (True West shows at other rooms)
        if "aladdin" not in slug:
            continue
        df = ev.select_one(".event-date--full")
        date = _revhall_date(clean(df.get_text()) if df else "", today)
        if not date:
            continue
        key = (slug, date)
        if key in seen:
            continue
        seen.add(key)
        te = ev.select_one(".event-title")
        title = clean(te.get_text()) if te else clean(a.get_text())
        title = re.sub(r"^SOLD OUT:\s*", "", title)
        st = ev.select_one(".event-doors-showtime")
        showtime = ""
        if st:
            sm = re.search(r"Show:?\s*([\d:]+\s*[ap]m)", clean(st.get_text()), re.I)
            if sm:
                showtime = to_time(sm.group(1))
        nb, addr = VENUE_INFO["Aladdin Theater"]
        img = _img_from(ev, "performance-image")
        shows.append({"title": title, "venue": "Aladdin Theater",
                      "neighborhood": nb, "address": addr, "date": date,
                      "time": showtime, "venueUrl": url, "imageUrl": img,
                      "age": _age_from(ev)})
    return shows



# Monqui promoter feed -- the only clean route to Crystal Ballroom + McMenamins
# rooms (their own sites/etix pages are bot-walled). Venue comes from the URL
# slug, not the title (titles can say "MOVED TO..."). Listing page has no times.
MONQUI_SKIP = {"wonder-ballroom", "holocene", "revolution-hall", "roseland-theater"}
MONQUI_SLUG_NAME = {
    "crystal-ballroom": "Crystal Ballroom",
    "mcmenamins-edgefield": "McMenamins Edgefield",
    "mcmenamins-grand-lodge-concerts": "McMenamins Grand Lodge",
    "arlene-schnitzer-concert-hall": "Arlene Schnitzer Concert Hall",
    "paramount-theatre": "Paramount Theatre",
    "the-old-church": "The Old Church",
}


# Attribute-tolerant JSON-LD matcher, shared by every parser that reads
# schema.org blocks out of raw HTML. The three JSON-LD parsers below used to
# hardcode r'<script type="application/ld\+json">' -- a pattern that demands the
# tag CLOSE immediately after the type attribute. When Eventbrite moved its
# collection pages to Next.js (Sep 2026) the tag became
#   <script type="application/ld+json" data-next-head="">
# and that pattern matched nothing, so parse_artichoke silently returned 0
# events while the page still served all 42. Any framework adding any attribute
# to the tag takes a venue down the same way, so match the type anywhere in the
# tag instead. _MQ_LD (Monqui) already did this correctly; this is the same
# pattern, named for shared use.
_LD_JSON = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.S)
_MQ_LD = _LD_JSON


def _monqui_event_time(url):
    # Fetch a Monqui event detail page and return a to_time()-normalized
    # show time from schema.org JSON-LD startDate (already Pacific-local,
    # offset -0700). Returns (url, "") if no time is available.
    try:
        h = fetch(url)
    except Exception:
        return (url, "", "")
    for m in _MQ_LD.finditer(h):
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        if isinstance(d, dict) and d.get("@type") == "Event":
            mqimg = d.get("image") or ""
            if isinstance(mqimg, list):
                mqimg = mqimg[0] if mqimg else ""
            if isinstance(mqimg, dict):
                mqimg = mqimg.get("url") or mqimg.get("@id") or ""
            tm = re.search(r"T(\d{2}):(\d{2})", d.get("startDate", ""))
            if tm:
                hh, mm = int(tm.group(1)), tm.group(2)
                ap = "am" if hh < 12 else "pm"
                return (url, to_time(f"{hh % 12 or 12}:{mm} {ap}"), mqimg)
            return (url, "", mqimg)
    return (url, "", "")


# ---- Start times that live only on each event's own page (Dec 30 2026) -------
# Mississippi Pizza's calendar prints no times or ages any more (0 of 42 rows
# had either), and Twilight's month grid never did. Both print them on the
# event page: JSON-LD startDate, local time (all 47 and a sample of 5 checked).
EVENT_PAGE_FILL = True      # test_parsers.py turns this off: fixtures never touch the network
EVENT_PAGE_BUDGET_S = 90    # a slow site leaves the rest blank; it never holds the build


def _event_page_facts(html, date):
    """(time, age) from one event page, or ('', ''). A page about another
    date (a series page, a moved show) says nothing about this row."""
    for m in _LD_JSON.finditer(html or ""):
        tm = re.search(r'"startDate"\s*:\s*"(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})', m.group(1))
        if not tm:
            continue
        if tm.group(1) != date:
            return "", ""
        hh, mi = int(tm.group(2)), tm.group(3)
        t = "" if (hh, mi) == (0, "00") else to_time(f"{hh % 12 or 12}:{mi} {'am' if hh < 12 else 'pm'}")
        return t, _age_from(BeautifulSoup(html, "html.parser"))
    return "", ""


def _fill_from_event_pages(rows, link_part, today):
    """Fill a blank time (and age) from each row's own event page. Four at a
    time; any failure leaves the row as the listing had it. Never raises."""
    if not EVENT_PAGE_FILL:
        return
    import concurrent.futures
    want = [r for r in rows if not r.get("time") and link_part in (r.get("venueUrl") or "")
            and r.get("date", "") >= today.isoformat()]
    stop = time.monotonic() + EVENT_PAGE_BUDGET_S

    def one(r):
        if time.monotonic() > stop:
            return "", ""
        try:
            return _event_page_facts(fetch(r["venueUrl"]), r["date"])
        except Exception:
            return "", ""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for r, (t, age) in zip(want, ex.map(one, want)):
            r["time"] = t
            if age and not r.get("age"):
                r["age"] = age
    if want:
        print(f"  {want[0]['venue']}: {sum(1 for r in want if r['time'])} of {len(want)} start times read from event pages")


def parse_monqui(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    for ev in soup.select(".rhp-event-thumb"):
        a = ev.find("a", class_="url", href=True) or ev.find("a", href=True)
        if not a or "/event/" not in a["href"]:
            continue
        href = a["href"]
        parts = href.split("/event/")[1].split("/")
        if len(parts) < 3:
            continue
        slug, city = parts[1], parts[2]
        if "oregon" not in city.lower():
            continue  # drop Seattle/Tacoma/Bend/Eugene etc.
        if slug in MONQUI_SKIP:
            continue  # already covered by another source
        venue = MONQUI_SLUG_NAME.get(slug, slug.replace("-", " ").title())
        title = a.get("title") or a.get_text()
        title = re.sub(r"^(MOVED TO[^:]*:\\s*|SOLD OUT:\\s*|CANCELLED:\\s*)", "",
                       clean(title), flags=re.I)
        de = ev.find(id="eventDate") or ev.select_one(".singleEventDate")
        if not de:
            continue
        bits = [b.strip() for b in de.get_text("|").split("|") if b.strip()]
        mon = day = None
        for b in bits:
            if b[:3] in MONTHS:
                mon = MONTHS[b[:3]]
            elif b.isdigit():
                day = int(b)
        if not mon or not day:
            continue
        date = f"{infer_year(mon, today)}-{mon:02d}-{day:02d}"
        key = (venue, date, title)
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Portland", ""))
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": "", "venueUrl": href,
                      "imageUrl": "", "age": _age_from(ev) or _age_near(ev)})
    # show times only live on each event detail page; fetch concurrently
    import concurrent.futures
    urls = list({s["venueUrl"] for s in shows})
    times = {}
    mqimages = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for u, t, im in ex.map(_monqui_event_time, urls):
            times[u] = t
            mqimages[u] = im
    for s in shows:
        s["time"] = times.get(s["venueUrl"], "")
        if not s.get("imageUrl"):
            s["imageUrl"] = mqimages.get(s["venueUrl"], "")

    return shows



# ---- Rose Quarter (rosequarter.com) -- Moda Center + Veterans Memorial Coliseum
# + Theater of the Clouds, one Webflow CMS calendar. Venue + event-type live on
# each card as fs-cmsfilter-field attributes. Keep event-type == Music only.
_RQ_VENUES = {"Moda Center", "Veterans Memorial Coliseum", "Theater of the Clouds"}
_RQ_MONABBR = {m: i for i, m in enumerate(
    ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_RQ_DATE = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2}),?\s*(\d{4})?")


def _rq_field(card, name):
    d = card.find(attrs={"fs-cmsfilter-field": name})
    return clean(d.get_text(" ")) if d else ""


def _rq_date(txt, today):
    m = _RQ_DATE.search(txt or "")
    if not m:
        return ""
    mon = _RQ_MONABBR.get(m.group(1), 0)
    if not mon:
        return ""
    day = int(m.group(2))
    year = int(m.group(3)) if m.group(3) else infer_year(mon, today)
    return f"{year}-{mon:02d}-{day:02d}"


_RQ_TIME = re.compile(r"^\s*\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?\s*$", re.I)


def parse_rosequarter(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    for a in soup.find_all("a", href=True):
        if "calendar-events" not in a["href"]:
            continue
        card = a.find_parent(["article", "li", "div"])
        if not card:
            continue
        venue = _rq_field(card, "venue")
        if venue not in _RQ_VENUES:
            continue
        if _rq_field(card, "event-type") != "Music":
            continue
        url = a["href"]
        if not url.startswith("http"):
            url = "https://www.rosequarter.com" + url
        dtxt = " ".join(d.get_text(" ") for d in card.select(".date-day, .date-comma"))
        date = _rq_date(dtxt, today)
        if not date:
            slug = url.rstrip("/").rsplit("/", 1)[-1]
            sm = re.search(r"-([a-z]{3})-(\d{1,2})-(\d{4})$", slug)
            if sm:
                mon = _RQ_MONABBR.get(sm.group(1).capitalize(), 0)
                if mon:
                    date = f"{int(sm.group(3))}-{mon:02d}-{int(sm.group(2)):02d}"
        if not date:
            continue
        who = card.select_one(".card-who.artist") or card.select_one(".card-who")
        tour = card.select_one(".card-tour-title")
        artist = clean(who.get_text(" ")) if who else ""
        tourt = clean(tour.get_text(" ")) if tour else ""
        title = artist or tourt
        if tourt and artist and tourt.lower() not in title.lower():
            title = f"{artist}: {tourt}"
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        if not title:
            continue
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Lloyd/Rose Quarter", ""))
        # time was hardcoded "" -- every Rose Quarter show shipped without one.
        # The card carries it: .card-date-time appears twice, once holding the
        # sortable date (.date-sort) and once the door time, plus Webflow
        # placeholders marked w-condition-invisible that hold stale values
        # ("11:30 am") and must be skipped. Take the first that is neither and
        # actually looks like a time; a genuinely unannounced show renders
        # "Time: TBD" and correctly stays blank.
        showtime = ""
        for e in card.select(".card-date-time"):
            ecls = " ".join(e.get("class", []))
            if "w-condition-invisible" in ecls or "date-sort" in ecls:
                continue
            etxt = clean(e.get_text(" "))
            if _RQ_TIME.match(etxt):
                showtime = to_time(etxt)
                break
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime,
                      "venueUrl": url,
                      # Every Webflow card carries its poster as <img class="image">;
                      # 32/32 on the captured page.
                      "imageUrl": (card.find("img", src=re.compile(r"^https?://")) or {}).get("src", "")})
    return shows



# ---- Portland'5 (portland5.com) -- Keller Auditorium, Arlene Schnitzer Concert
# Hall, Newmark/Brunish/Winningstad Theatres + Hatfield Hall Rotunda + Main Street
# (Music on Main outdoor series). Static HTML, venue on each .teaser__content card,
# but PAGINATED via ?page=N. Harness passes page 0; we walk the rest ourselves.
P5_BASE = "https://www.portland5.com/events"
_P5_MON = {m: i for i, m in enumerate(
    ["", "January", "February", "March", "April", "May", "June",
     "July", "August", "September", "October", "November", "December"])}
_P5_DATE = re.compile(r"([A-Z][a-z]+)\s+(\d{1,2})")


def _p5_date(txt, today):
    m = _P5_DATE.search(txt or "")
    if not m:
        return ""
    mon = _P5_MON.get(m.group(1), 0)
    if not mon:
        return ""
    day = int(m.group(2))
    ym = re.search(r"(\d{4})", txt)
    year = int(ym.group(1)) if ym else infer_year(mon, today)
    return f"{year}-{mon:02d}-{day:02d}"


def _p5_cards(html, today, out, seen):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".teaser__content")
    for c in cards:
        vn = c.select_one(".teaser__venue-name") or c.select_one(".teaser__venue")
        venue = clean(vn.get_text(" ")) if vn else ""
        # Hatfield Hall Rotunda removed as a tracked venue (closed "0-shows"
        # open item): drop any Portland'5 card that still lists it.
        if venue == "Hatfield Hall Rotunda":
            continue
        t = c.select_one(".teaser__title")
        title = clean(t.get_text(" ")) if t else ""
        a = c.select_one(".teaser__link") or c.find("a", href=True)
        href = a["href"] if a and a.has_attr("href") else ""
        if href and not href.startswith("http"):
            href = "https://www.portland5.com" + href
        b = c.select_one(".teaser__body")
        btxt = clean(b.get_text(" ")) if b else ""
        date = _p5_date(btxt, today)
        # The time was hardcoded "" while sitting in the SAME element the date
        # is read from: "Tuesday, September 15, 2026 7:30 PM". Only some events
        # publish one on the listing -- 7 of 10 on the captured page -- so the
        # rest stay honestly blank rather than being guessed at.
        tm = _P5_TIME.search(btxt)
        showtime = to_time(tm.group(1)) if tm else ""
        if not (venue and title and date):
            continue
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Downtown", ""))
        out.append({"title": title, "venue": venue, "neighborhood": nb,
                    "address": addr, "date": date, "time": showtime,
                    "venueUrl": href, "imageUrl": ""})
    return len(cards)


_P5_TIME = re.compile(r"\b(\d{1,2}:\d{2}\s*[AP]\.?M\.?)", re.I)


# Portland'5 labels nothing by type, so an "An Evening with Josh Thomas"
# reads as music until the page's own description is read (Sep 18 2026,
# Nick). Only the unambiguous words: "funny"/"laugh"/"jokes" turn up in
# music blurbs too and are left to the app's title sniff.
_P5_COMEDY = re.compile(r"\bcomedian\b|\bstand[\s-]?up\b|\bcomedy\b|\bimprov\b|\bcomic\b", re.I)
# Talks (Sep 22 2026, Nick: "Jon Meacham is not music"). The Schnitzer and
# the Newmark host authors and historians -- Literary Arts' lecture series,
# book tours -- that Portland'5 lists like any concert. Checked after comedy.
_P5_TALK = re.compile(r"\bliterary arts\b|\barts (?:&|and) lectures\b|\blecture\b|\bhistorian\b|"
                      r"\bbook tour\b|\bin conversation with\b|\bpodcast\b|\bbestselling author\b|\bpulitzer\b|"
                      # Sep 22 2026 (Alberta Rose, "Consider This with Stephanie
                      # Land": "Join Oregon Humanities for a conversation about
                      # trust ... author of the books Maid and Class").
                      r"\bauthor of\b|\ba conversation (?:about|with|on)\b|\bmemoirs?\b|\boregon humanities\b|"
                      r"\bbook signing\b|\breading and signing\b|\bkeynote\b", re.I)


# A page that says "Pulitzer" or "lecture" about an orchestra is still a concert (Dec 29 2026: Jazz at Lincoln Center
# Orchestra with Wynton Marsalis, a Pulitzer winner, was filed as a talk).
_P5_MUSIC_TITLE = re.compile(r"(?i)\b(?:orchestra|symphony|philharmonic|quartet|quintet|trio|ensemble|choir|chorus|band|in\s+concert|concerto)\b")


def _p5_detail(html):
    """age, time, image, date, kind (comedy/other) from one portland5.com event page.

    The page is a <dl>: <dt class="event-details__detail-key">Age Restriction
    or Recommendation</dt><dd class="event-details__detail-value">All ages
    welcome</dd>, same shape for Doors Open. The poster is the og:image
    (their facebook_share rendition; the venue's own upload). Anything
    unrecognised stays blank."""
    soup = BeautifulSoup(html, "html.parser")
    age, doors, img, date = "", "", "", ""
    desc = " ".join((m.get("content") or "") for m in soup.find_all("meta", attrs={"name": "description"}) + soup.find_all("meta", property="og:description"))
    main = soup.find("main") or soup.body
    text = desc + " " + (main.get_text(" ", strip=True) if main else "")
    # kind: "comedy", "other" (a talk) or "" -- the event page decides.
    kind = "comedy" if _P5_COMEDY.search(text) else ("other" if _P5_TALK.search(text) else "")
    # The event page's own date: <div class="event-hero__date">Saturday,
    # September 19, 2026 8:00 PM</div>. The LISTING card for Beck said
    # Tuesday, November 10 while this page, Live Nation, Ticketmaster and
    # the tour's own site all said September 19 (2026-09-15). The event
    # page is the canonical record; when the two disagree it wins.
    hero = soup.select_one(".event-hero__date")
    if hero:
        m = re.search(r"([A-Z][a-z]+) (\d{1,2}), (\d{4})", hero.get_text(" ", strip=True))
        if m:
            mon = MONTHS.get(m.group(1)[:3].title())
            if mon:
                date = f"{int(m.group(3)):04d}-{mon:02d}-{int(m.group(2)):02d}"
    for dt in soup.select("dt.event-details__detail-key"):
        key = clean(dt.get_text(" ")).lower()
        dd = dt.find_next_sibling("dd")
        val = clean(dd.get_text(" ")) if dd else ""
        if "age" in key and val:
            age = _norm_age(val) or _age_in_text(val)
        elif "doors" in key and val:
            doors = to_time(val)
    og = soup.find("meta", property="og:image")
    if og and og.get("content", "").startswith("http"):
        img = og["content"]
    return age, doors, img, date, kind


def _p5_enrich(rows, today=None):
    """Fetch each event's own page for age, doors and poster.

    The listing carries only title/date and sometimes a time; the detail
    page carries the rest, and it is portland5.com's own page -- not a
    ticketing company's -- so one fetch per event a night is ordinary.
    Any failure leaves that row as the listing had it. Never raises."""
    n_ok = 0
    floor = today.isoformat() if today else ""
    ceil = (today + datetime.timedelta(days=HORIZON_DAYS)).isoformat() if today else ""
    for r in rows:
        u = r.get("venueUrl") or ""
        if "portland5.com/event/" not in u:
            continue
        # The paginated listing runs months ahead; scrape() clips to
        # HORIZON_DAYS afterwards. 144 fetched on the first live run for 82
        # that survived -- fetch only what the feed will keep.
        d = r.get("date") or ""
        if (floor and d < floor) or (ceil and d > ceil):
            continue
        try:
            h = fetch(u)
        except Exception:
            continue
        try:
            age, doors, img, ddate, kind = _p5_detail(h)
        except Exception:
            continue
        if kind == "other" and _P5_MUSIC_TITLE.search(r.get("title") or ""):
            kind = ""
        if kind and not r.get("contentType"):
            r["contentType"] = kind
        if ddate and ddate != r.get("date"):
            print(f"  note: Portland5: listing said {r.get('date')} but the event page says {ddate} -- {r.get('title','')[:40]!r}; using the event page")
            r["date"] = ddate
        if age and not r.get("age"):
            r["age"] = age
        if img and not r.get("imageUrl"):
            r["imageUrl"] = img
        # The listing's time is the SHOW time when present; doors is the
        # fallback only, so a row is never left blank when the page knows.
        if doors and not r.get("time"):
            r["time"] = doors
        n_ok += 1
        time.sleep(0.3)
    if n_ok:
        print(f"  Portland5: enriched {n_ok} row(s) from event pages")


def parse_portland5(html, today):
    out = []
    seen = set()
    _p5_cards(html, today, out, seen)
    page = 1
    while page <= 20:
        try:
            h = fetch(f"{P5_BASE}?page={page}")
        except Exception:
            break
        cnt = _p5_cards(h, today, out, seen)
        if cnt == 0:
            break
        page += 1
        time.sleep(0.5)
    _p5_enrich(out, today)
    return out



# ---- Alberta Rose Theatre (albertarosetheatre.com) -- single venue, rhp-event
# CMS. Each .row.g-0 holds one .rhp-event__info--list (title + /event/ link) and
# one .singleEventDate ("Sun, Jun 07") + .eventDateDetails ("Show: 8 pm").
_AR_MON = {m: i for i, m in enumerate(
    ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_AR_DATE = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2})")


def _ar_date(txt, today):
    m = _AR_DATE.search(txt or "")
    if not m:
        return ""
    mon = _AR_MON.get(m.group(1), 0)
    if not mon:
        return ""
    yr = re.search(r"(\d{4})", txt)
    year = int(yr.group(1)) if yr else infer_year(mon, today)
    return f"{year}-{mon:02d}-{int(m.group(2)):02d}"


def _page_kind(html, title=""):
    """comedy / other (a talk) / "" from one venue event page's own words.

    Only the stretch right after the event's title is read (1,200 chars, cut
    at "More events" and the like), so menus and sidebars can't tip it."""
    soup = BeautifulSoup(html, "html.parser")
    text = (soup.body or soup).get_text(" ", strip=True)
    i = text.lower().find((title or "").lower()[:40]) if title else -1
    if i >= 0:
        text = text[i:i + 1200]
    # Stop where the page moves on to other shows.
    m = re.search(r"(?i)\b(?:more events|upcoming events|you may also like|related events|also at|share this event)\b", text)
    if m:
        text = text[:m.start()]
    if _P5_COMEDY.search(text):
        return "comedy"
    return "other" if _P5_TALK.search(text) else ""


def _ar_enrich(rows, today=None):
    """Alberta Rose (Sep 22 2026): the calendar gives only titles, and the
    room books talks, film and burlesque beside concerts. Each event's own
    page says which in plain words, so read it -- same idea as Portland'5.
    Any failure leaves the row as the listing had it. Never raises."""
    floor = today.isoformat() if today else ""
    ceil = (today + datetime.timedelta(days=HORIZON_DAYS)).isoformat() if today else ""
    n = 0
    for r in rows:
        u, d = r.get("venueUrl") or "", r.get("date") or ""
        if "albertarosetheatre.com/event/" not in u or (floor and d < floor) or (ceil and d > ceil):
            continue
        try:
            kind = _page_kind(fetch(u), r.get("title", ""))
        except Exception:
            continue
        if kind == "other" and _P5_MUSIC_TITLE.search(r.get("title") or ""):
            kind = ""
        if kind and not r.get("contentType"):
            r["contentType"] = kind
            n += 1
        time.sleep(0.3)
    if n:
        print(f"  Alberta Rose: {n} row(s) filed as comedy/talk from their event pages")


def parse_albertarose(html, today):
    soup = BeautifulSoup(html, "html.parser")
    img_by_url = _img_map_by_event_url(soup)  # 51/51 on the captured page
    shows = []
    seen = set()
    for info in soup.select(".rhp-event__info--list"):
        row = info.find_parent(class_="row") or info.parent
        a = info.find("a", href=True)
        if not a:
            continue
        te = info.select_one(".rhp-event__title--list")
        title = clean(te.get_text(" ")) if te else clean(a.get_text(" "))
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        url = a["href"]
        if not url.startswith("http"):
            url = "https://albertarosetheatre.com" + url
        # Nov 19 2026 (The Next Waltz): a multi-night run has no
        # .singleEventDate -- the card shows a range ("Fri, Nov 20 - sun,
        # Nov 29") and one .rhp-event-series-dates line per night ("Nov 20
        # Doors: 6:30 pm Show: 7:30 pm"). Those runs were skipped whole.
        # Now each night is its own row; two shows on one night keep the first.
        slots = []
        for sd in (row.select(".rhp-event-series-dates") if row else []):
            st = clean(sd.get_text(" "))
            dl = sd.select_one(".rhp-event-series-date")
            slots.append((_ar_date(clean(dl.get_text(" ")) if dl else st, today), st))
        if not slots:
            de = row.select_one(".singleEventDate") if row else None
            det = (row.select_one(".eventDateDetails") if row else None) or info.select_one(".eventDateDetails")
            slots = [(_ar_date(clean(de.get_text(" ")) if de else "", today),
                      clean(det.get_text(" ")) if det else "")]
        venue = "Alberta Rose Theatre"
        nb, addr = VENUE_INFO.get(venue, ("NE/Alberta", ""))
        img = img_by_url.get((url or "").split("?")[0], "")
        if not img and row is not None:
            # Run cards link a /calendar/category/series/ page, which the
            # /event/ URL map never keys; the poster is in the same card.
            im = row.select_one(_RHP_IMG_SEL)
            src = ((im.get("src") or im.get("data-src") or "").strip()) if im else ""
            img = "" if src.startswith("data:") else src
        for date, ttxt in slots:
            if not (title and date):
                continue
            showtime = ""
            sm = re.search(r"Show:?\s*([\d:]+\s*[ap]m)", ttxt or "", re.I)
            if sm:
                showtime = to_time(sm.group(1))
            key = (venue, date, title.lower())
            if key in seen:
                continue
            seen.add(key)
            shows.append({"title": title, "venue": venue, "neighborhood": nb,
                          "address": addr, "date": date, "time": showtime, "venueUrl": url,
                          "imageUrl": img})
    _ar_enrich(shows, today)
    return shows



# ---- World Famous Kenton Club (kentonclub.com) -- single venue, plain text.
# The homepage is a Squarespace text block: one <p> per line, a date line
# ("Friday September 25 ($20 cover)") followed by one or two lines of band
# names, then an empty <p> as the separator. No links, no times, no year --
# the kind of calendar a bartender types in. Year is inferred from the month;
# time is honestly blank (see _NO_LISTING_TIME in build_shows.py).
_KC_DATE = re.compile(
    r"^(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\s+"
    r"(January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+(\d{1,2})\b(.*)$", re.I | re.M)
# Lines that are a date slot with nothing on it, not a show.
_KC_NOSHOW = re.compile(r"^\s*(no music|no show|closed|private event)\b", re.I)


def parse_kentonclub(html, today):
    soup = BeautifulSoup(html, "html.parser")
    block = None
    for div in soup.select(".sqs-html-content"):
        if len(_KC_DATE.findall(div.get_text("\n"))) >= 5:
            block = div
            break
    if block is None:
        return []
    venue = "Kenton Club"
    nb, addr = VENUE_INFO.get(venue, ("Kenton", "2025 N Kilpatrick St"))
    shows, seen = [], set()
    date, note, lines = "", "", []

    def flush():
        if not date or not lines:
            return
        title = clean(" / ".join(lines))
        if _KC_NOSHOW.match(title):
            return
        key = (date, title.lower())
        if key in seen:
            return
        seen.add(key)
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": "",
                      "venueUrl": "https://www.kentonclub.com/", "imageUrl": ""})

    for ptag in block.find_all("p"):
        txt = clean(ptag.get_text(" "))
        if not txt:
            flush()
            date, note, lines = "", "", []
            continue
        m = _KC_DATE.match(txt)
        if m:
            flush()
            mon = _ST_MON.get(m.group(1).capitalize(), 0)
            day = int(m.group(2))
            # Not infer_year(): that treats any earlier month as NEXT year,
            # which is right for venues that only post ahead. Kenton leaves
            # last month's shows on the page, so August seen in September is
            # a stale August listing, not August of next year. Only wrap to
            # next year when the month is far enough back that it cannot be
            # a recent leftover (Jan seen in Nov, say).
            year = today.year
            if mon and mon < today.month - 3:
                year += 1
            elif mon - today.month >= 10:   # December's nights, still up in January
                year -= 1
            date = f"{year}-{mon:02d}-{day:02d}" if mon else ""
            note = clean(m.group(3))
            lines = []
            continue
        if date:
            lines.append(txt)
    flush()
    return shows


# ---- Spare Room (spareroomrestaurantandlounge.com) -- single venue, one
# hand-written page per month: /sept2026.htm, /oct2026.htm. Each is a <ul>
# of <li>"Sept. 4th &nbsp; Federale + Black Shelton ... $10 cover."</li>.
# Month comes from the page heading ("September at the Spare Room"); ranges
# like "Sept. 1 - 2" are the recurring karaoke and are skipped. The site
# posts one month at a time, so the source lists this month and next and a
# 404 on next month is normal, not a failure.
_SR_MONTH = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+at the Spare Room", re.I)
_SR_LI = re.compile(r"^\s*[A-Z][a-z]{2,4}\.?\s+(\d{1,2})(?:st|nd|rd|th)?(\s*-\s*\d{1,2})?\s+(.*)$", re.S)
# Karaoke and bingo are not shows -- except Karaoke From Hell, which is a
# live band on stage every Thursday with the crowd singing over it. Nick's
# call (2026-09-15): that one stays in. Its line reads "Karaoke w/ a live
# band featuring Karaoke from Hell"; _SR_KFH lets it through and every
# other karaoke line is still dropped.
_SR_SKIP = re.compile(r"\b(karaoke|bingo)\b", re.I)
_SR_KFH = re.compile(r"karaoke from hell", re.I)
_SR_COVER = re.compile(r"\s*(?:\$\d+|no)\s*cover\.?", re.I)
# Nov 7 2026: the November page ran several dated entries into ONE <li>
# (unclosed tags or <br>s), so the whole month became one 1,000-character
# show whose slug was too long to be a filename and crashed the build.
# Each <li>'s text is split at every "Nov. 9th" / "Nov 16-18" style start.
_SR_SPLIT = re.compile(r"(?=\b(?:Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:\s*-\s*\d{1,2}(?:st|nd|rd|th)?)?\b)")


def _spare_room_urls(today=None):
    """This month's and next month's page. The site's own filename style is
    the lowercase month abbreviation it uses in links -- 'sept' for
    September. A 404 on next month is the normal state until they post it.
    Dec 1 2026: takes the caller's today (the link filter passes its own),
    so the suite's pinned November date doesn't read December's names."""
    import datetime as _dt
    ab = {1: "jan", 2: "feb", 3: "mar", 4: "apr", 5: "may", 6: "june",
          7: "july", 8: "aug", 9: "sept", 10: "oct", 11: "nov", 12: "dec"}
    t = today or _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=-8))).date()
    out = []
    for k in (0, 1):
        m = (t.month - 1 + k) % 12 + 1
        y = t.year + ((t.month - 1 + k) // 12)
        out.append(f"https://www.spareroomrestaurantandlounge.com/{ab[m]}{y}.htm")
    return out


_SR_BASE = "https://www.spareroomrestaurantandlounge.com/"
_SR_EVENTS = _SR_BASE + "events.htm"
# A month-page link anywhere on the site: "nov2026.htm", "november2026.html",
# "nov26.htm". Nov 2 2026: nov2026.htm 404ed two days into November (October's
# page was up by Sep 29), so the guessed filename may have changed. events.htm
# is now fetched last and any month page it links to is followed.
_SR_MONTH_LINK = re.compile(
    r"""href=["']?([^"'\s>]*?\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[-_ ]?(\d{2}|\d{4})\.html?)""", re.I)


def _spare_room_linked_months(html, today):
    """Month pages linked from events.htm (or any Spare Room page) for this
    month or later, minus the ones the source already fetches by name."""
    from urllib.parse import urljoin
    known = {u.lower() for u in _spare_room_urls(today)}
    out, past = [], []
    for m in _SR_MONTH_LINK.finditer(html or ""):
        url = urljoin(_SR_BASE, m.group(1))
        if "spareroomrestaurantandlounge.com" not in url.lower():
            continue
        y = int(m.group(3))
        y = y + 2000 if y < 100 else y
        mon = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
               "oct", "nov", "dec"].index(m.group(2).lower()[:3]) + 1
        if (y, mon) < (today.year, today.month):
            past.append(((y, mon), url))
            continue
        if url.lower() in known or url in out:
            continue
        out.append(url)
    if not out and past:
        # Nothing for this month linked yet (Nov 2 2026 runner capture:
        # events.htm still links only oct2026/sept2026). Follow the newest
        # past month so the scrape loop sees all-past rows and reports
        # "nothing upcoming posted yet" (quiet), not a shape change.
        return [max(past)[1]]
    return out[:3]


def parse_spareroom(html, today):
    soup = BeautifulSoup(html, "html.parser")
    mm = _SR_MONTH.search(soup.get_text(" "))
    if not mm:
        # events.htm (or a page with no month heading): follow its links to
        # month pages the guessed filenames missed.
        rows = []
        for url in _spare_room_linked_months(html, today):
            try:
                try:
                    page = fetch(url)
                except ChallengeError:
                    # Dec 20 2026: SiteGround's "One moment" check (see the
                    # source's tls note) -- try Chrome's handshake.
                    page = fetch_tls(url)
                rows.extend(parse_spareroom(page, today))
            except Exception as e:
                print(f"  note: Spare Room linked page failed: {type(e).__name__}: {str(e)[:80]} ({url})")
        return rows
    mon = _ST_MON.get(mm.group(1).capitalize(), 0)
    if not mon:
        return []
    year = today.year
    if mon < today.month - 3:
        year += 1
    elif mon - today.month >= 10:   # December's page, still up in January
        year -= 1
    venue = "Spare Room"
    nb, addr = VENUE_INFO.get(venue, ("Cully", "4830 NE 42nd Ave"))
    shows, seen = [], set()
    for li in soup.select("li"):
        for sp in li.select("span"):
            sp.decompose()  # the red "$10 cover" span
        for txt in _SR_SPLIT.split(clean(li.get_text(" "))):
            row = _spare_room_row(txt, year, mon, seen)
            if row:
                row.update({"venue": venue, "neighborhood": nb, "address": addr})
                shows.append(row)
    return shows


def _spare_room_row(txt, year, mon, seen):
    m = _SR_LI.match(clean(txt))
    if not m:
        return None
    day, rng, rest = int(m.group(1)), m.group(2), clean(m.group(3))
    if rng:
        return None  # "Sept. 1 - 2": the karaoke block, not a show
    rest = re.sub(r"^(?:st|nd|rd|th)\b\s*", "", rest)
    title = _SR_COVER.sub("", rest).strip(" .")
    # Link text joins leave "Party Witch , Tai" and "Luchini : a dance".
    title = re.sub(r"\s+([,.:;!?])", r"\1", title)
    # The page is UTF-8 read as Latin-1: an en dash arrives as "\u00e2" plus
    # C1 controls ("Lumbertwink PDX \u00e2 Dance Party"). Put the dash back.
    title = re.sub(r"\s*\u00e2[\u0080-\u009f]*\s*", " \u2013 ", title)
    title = title.strip(" .-\u2013")
    if not title or (_SR_SKIP.search(title) and not _SR_KFH.search(title)):
        return None
    if not 1 <= day <= 31:
        return None
    date = f"{year}-{mon:02d}-{day:02d}"
    key = (date, title.lower())
    if key in seen:
        return None
    seen.add(key)
    tm = re.search(r"\b(\d{1,2}(?::\d{2})?\s*[ap]m)\b", title, re.I)
    showtime = to_time(tm.group(1)) if tm else ""
    if tm:
        title = clean(title[:tm.start()] + title[tm.end():]).strip(" .-")
    return {"title": title, "date": date, "time": showtime,
            "venueUrl": "https://www.spareroomrestaurantandlounge.com/events.htm",
            "imageUrl": ""}


# ---- Switchback Saloon (switchbacksaloon.com) -- the former Landmark
# Saloon, reopened July 2026. The site embeds two public Google Calendars,
# which Google also serves as iCal feeds: real timestamps, no HTML. The
# "Music Calendar" only holds the July grand-opening shows; the live
# schedule is in "Special Events", where music is prefixed "Live Music:".
# Everything else there (Trivia, Birthday Party, Halloween Party) is not a
# listing. Both feeds are fetched; the title filter does the sorting.
#
# Nov 8 2026 (feed-health auto-repair): Switchback scraped 0 for two days.
# The runner's capture showed the "Music Calendar" is now the live schedule
# again, with plain act names ("Wavicle & Electric Prophet", "Salt Slug") and
# no "Live Music:" / note prefix, so the filter dropped every show. In the
# Music Calendar every one-off event is a listing (skipping World Cup /
# trivia-type lines and the weekly Country Co Op / La Playa open mic, which
# are RRULEs or RECURRENCE-ID overrides of them); the prefix filter stays for
# the Special Events calendar. Rows now carry the description as `about`,
# age/price from it, and the Drive poster attachment as a thumbnail URL.
_SB_SKIP = re.compile(r"world cup|trivia|bingo|karaoke|watch party|birthday|"
                      r"halloween party|happy hour|closed|private event", re.I)
_SB_KEEP = re.compile(r"^\s*(?:live\s*music|dj|\U0001F3B5)\s*:?|concert|record release", re.I)
_SB_STRIP = re.compile(r"^\s*(?:live\s*music|\U0001F3B5)\s*:?\s*", re.I)


def _ics_events(text):
    """Minimal iCal reader: unfold continuation lines, yield (dtstart, summary,
    has_rrule) per VEVENT. Only the fields this parser needs."""
    text = re.sub(r"\r?\n[ \t]", "", text)
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        ds = re.search(r"^DTSTART(?:;[^:\n]*)?:(\S+)", blk, re.M)
        sm = re.search(r"^SUMMARY:(.*)$", blk, re.M)
        if not (ds and sm):
            continue
        yield ds.group(1).strip(), clean(_ics_unescape(sm.group(1))), ("RRULE:" in blk)


def _ics_unescape(v):
    return (v or "").replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")


def _sb_extras(text):
    """(dtstart, summary) -> {about, imageUrl, recurrence} for each VEVENT."""
    # iCal is CRLF on the wire; a bare "$" never matches before "\r".
    text = re.sub(r"\r?\n[ \t]", "", (text or "").replace("\r\n", "\n"))
    out = {}
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        ds = re.search(r"^DTSTART(?:;[^:\n]*)?:(\S+)", blk, re.M)
        sm = re.search(r"^SUMMARY:(.*)$", blk, re.M)
        if not (ds and sm):
            continue
        de = re.search(r"^DESCRIPTION:(.*)$", blk, re.M)
        desc = _ics_unescape(de.group(1)) if de else ""
        desc = re.sub(r"<br\s*/?>", "\n", desc, flags=re.I)
        import html as _h
        desc = _h.unescape(re.sub(r"<[^>]+>", "", desc))
        if desc.strip().lower() == "event reminder":
            desc = ""
        img = ""
        for at in re.findall(r"^ATTACH[^:\n]*FMTTYPE=image/[^:\n]*:(\S+)$", blk, re.M):
            m = re.search(r"[?&]id=([\w-]+)", at) or re.search(r"/d/([\w-]+)", at)
            if m:
                img = f"https://drive.google.com/thumbnail?id={m.group(1)}&sz=w1000"
                break
        out[(ds.group(1).strip(), clean(_ics_unescape(sm.group(1))))] = {
            "desc": desc, "imageUrl": img, "recurrence": "RECURRENCE-ID" in blk}
    return out


def parse_switchback(html, today):
    from zoneinfo import ZoneInfo
    import datetime as _dt
    venue = "Switchback Saloon"
    nb, addr = VENUE_INFO.get(venue, ("Richmond", "4847 SE Division St"))
    pt = ZoneInfo("America/Los_Angeles")
    shows, seen = [], set()
    music_cal = bool(re.search(r"X-WR-CALNAME:[^\n]*music", html or "", re.I))
    extras = _sb_extras(html)
    for dstart, summary, recurs in _ics_events(html or ""):
        ex = extras.get((dstart, summary), {})
        if recurs or ex.get("recurrence"):
            continue  # Trivia / Country Co Op / open mic: weekly recurrences
        if music_cal and _SB_SKIP.search(summary):
            continue
        if not (music_cal or _SB_KEEP.search(summary)):
            continue
        title = _SB_STRIP.sub("", summary).strip(" -:")
        title = re.sub(r"\s*\((?:time\s*)?tbd\)\s*$", "", title, flags=re.I).strip()
        if not title:
            continue
        # 20260919T010000Z (UTC) or 20260922 (all-day)
        m = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?$", dstart)
        if not m:
            continue
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4):
            dt = _dt.datetime(y, mo, d, int(m.group(4)), int(m.group(5)), int(m.group(6)),
                              tzinfo=_dt.timezone.utc if m.group(7) else pt).astimezone(pt)
            date, showtime = dt.strftime("%Y-%m-%d"), f"{dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'}"
        else:
            date, showtime = f"{y}-{mo:02d}-{d:02d}", ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        desc = ex.get("desc", "")
        row = {"title": title, "venue": venue, "neighborhood": nb,
               "address": addr, "date": date, "time": showtime,
               "venueUrl": "https://switchbacksaloon.com/schedule.html",
               "imageUrl": ex.get("imageUrl", "")}
        if desc:
            row["age"] = _age_in_text(desc) or ("21+" if re.search(r"\b21\s*\+", desc) else "")
            row["price"] = _price_in_text(desc.replace("\n", " "))
            about = " ".join(l.strip() for l in desc.splitlines()
                             if l.strip() and not re.match(r"(?i)(ig:|https?://|free admission)", l.strip())
                             and not re.fullmatch(r"(?i)[\d:\s]+(?:am|pm)?(?:\s*-\s*[\d:]+\s*(?:am|pm)?)?", l.strip()))
            if about and about.lower() != title.lower():
                row["about"] = about_cut(about)
        shows.append(row)
    return shows


_SB_ICS = [
    "https://calendar.google.com/calendar/ical/c_2bc82bc83b4a485f7823307cce3239807076c71caf773e8aeceff57c24b2fcb0%40group.calendar.google.com/public/basic.ics",
    "https://calendar.google.com/calendar/ical/c_d49aa8944037b6a8484718e3aa01e21e83f9761c2a8696ba940d82244ac37bde%40group.calendar.google.com/public/basic.ics",
]


# ---- Star Theater (startheaterportland.com) -- single venue, TicketWeb tw-*
# widget on the homepage. Each .tw-section has .tw-name (title),
# .tw-event-date-complete ("June 07, 2026"), .tw-event-time-complete ("9:00 pm").
_ST_MON = {m: i for i, m in enumerate(
    ["", "January", "February", "March", "April", "May", "June",
     "July", "August", "September", "October", "November", "December"])}
_ST_DATE = re.compile(r"([A-Z][a-z]+)\s+(\d{1,2}),?\s*(\d{4})")


def _st_date(txt):
    m = _ST_DATE.search(txt or "")
    if not m:
        return ""
    mon = _ST_MON.get(m.group(1), 0)
    if not mon:
        return ""
    return f"{int(m.group(3))}-{mon:02d}-{int(m.group(2)):02d}"


def parse_startheater(html, today):
    soup = BeautifulSoup(html, "html.parser")
    shows = []
    seen = set()
    for sec in soup.select(".tw-section"):
        nm = sec.select_one(".tw-name")
        title = clean(nm.get_text(" ")) if nm else ""
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        de = sec.select_one(".tw-event-date-complete")
        date = _st_date(clean(de.get_text(" ")) if de else "")
        if not (title and date):
            continue
        te = sec.select_one(".tw-event-time-complete")
        showtime = to_time(clean(te.get_text(" "))) if te else ""
        a = sec.find("a", href=True)
        url = a["href"] if a else "https://startheaterportland.com/"
        venue = "Star Theater"
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Old Town/Chinatown", ""))
        img = _img_from(sec, "i.ticketweb.com")
        # Every .tw-section carries its own TicketWeb link; venueUrl keeps the
        # venue's page and ticketUrl holds the platform link, same split as
        # Dante's and Jack London.
        tl = sec.find("a", href=re.compile(r'ticketweb\.com'))
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime,
                      "venueUrl": url, "ticketUrl": tl["href"] if tl else "",
                      "imageUrl": img})
    return shows



# ---- Jack London Revue (jacklondonrevue.com/calendar) -- single venue, same
# TicketWeb tw-* widget as Star Theater but a different container layout, so we
# anchor on .tw-event-date-complete and climb to the nearest .tw-name.
def parse_jacklondonrevue(html, today):
    soup = BeautifulSoup(html, "html.parser")
    bykey = {}
    venue = "Jack London Revue"
    for de in soup.select(".tw-event-date-complete"):
        cont = de
        nm = None
        for _ in range(6):
            cont = cont.parent
            if cont is None:
                break
            nm = cont.select_one(".tw-name")
            if nm:
                break
        if not (cont and nm):
            continue
        date = _st_date(clean(de.get_text(" ")))
        title = clean(nm.get_text(" "))
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        if not (date and title):
            continue
        te = cont.select_one(".tw-event-time-complete")
        showtime = to_time(clean(te.get_text(" "))) if te else ""
        a = cont.find("a", href=True)
        url = a["href"] if a else "https://www.jacklondonrevue.com/calendar/"
        slug = url.rsplit("/tm-event/", 1)[-1].strip("/") if "/tm-event/" in url else ""
        norm_title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip().lower()
        key = (venue, date, slug or norm_title)
        nb, addr = VENUE_INFO.get(venue, ("Downtown", ""))
        img = _img_from(cont, "i.ticketweb.com")
        # JLR prints the age in the event blurb rather than a dedicated element
        # ("Doors: 7:00pm / Show: 8:00pm / Ages 21+."), so this scans cont's
        # text -- but only while cont holds exactly ONE event name. The walk
        # above stops at the first ancestor containing a .tw-name, and if that
        # ancestor ever wraps several events the text would not belong to this
        # show. Unknown beats attaching a neighbour's door policy.
        # The calendar renders each event TWICE in separate lists: a compact
        # calendar list with no blurb, and a full list where .tw-description
        # carries "Doors: 7:00pm Show: 8:00pm Ages 21+." -- 30 of 56 events on
        # the real page. `cont` stops at the first ancestor holding a .tw-name,
        # which sits BELOW the description in the full list, so climb a little
        # further -- only while the ancestor still holds exactly one event
        # name, so a neighbour's blurb can never be read as this show's.
        age = _age_from(cont)
        if not age:
            box = cont
            for _ in range(4):
                if box is None or getattr(box, "name", None) is None:
                    break
                if len(box.select(".tw-name")) != 1:
                    box = None
                    break
                if box.select_one(".tw-description"):
                    break
                box = box.parent
            if box is not None and len(box.select(".tw-name")) == 1:
                age = _age_in_text(box.get_text(" "))
        # The TicketWeb link sits in .tw-info-price-buy-tix, which lives in
        # the full-list fragment alongside the description -- the same place
        # `box` climbs to for the age. venueUrl stays the venue's own page.
        tixurl = ""
        for scope in (cont, box if 'box' in dir() else None):
            if scope is None:
                continue
            tl = scope.find("a", href=re.compile(r'ticketweb\.com'))
            if tl and tl.get("href"):
                tixurl = tl["href"]
                break
        rec = {"title": title, "venue": venue, "neighborhood": nb,
               "address": addr, "date": date, "time": showtime,
               "venueUrl": url, "ticketUrl": tixurl, "imageUrl": img, "age": age}
        prev = bykey.get(key)
        # JLR renders two date elements per event (one timed, one not);
        # keep one record per (venue,date,title), preferring the one WITH a time.
        # Age rides along the same way imageUrl does: only one of the two
        # fragments carries the blurb, and it is not always the timed one.
        if prev is not None and not rec.get("imageUrl") and prev.get("imageUrl"):
            rec["imageUrl"] = prev["imageUrl"]
        if prev is not None and not rec.get("age") and prev.get("age"):
            rec["age"] = prev["age"]
        if prev is not None and not rec.get("ticketUrl") and prev.get("ticketUrl"):
            rec["ticketUrl"] = prev["ticketUrl"]
        if prev is None or (not prev.get("time") and showtime):
            bykey[key] = rec
        else:
            if not bykey[key].get("imageUrl") and rec.get("imageUrl"):
                bykey[key]["imageUrl"] = rec["imageUrl"]
            if not bykey[key].get("age") and rec.get("age"):
                bykey[key]["age"] = rec["age"]
            if not bykey[key].get("ticketUrl") and rec.get("ticketUrl"):
                bykey[key]["ticketUrl"] = rec["ticketUrl"]

    return list(bykey.values())


# Oct 15 2026: the calendar page stopped carrying the events. It now ships an
# empty FullCalendar ("Loading...") that POSTs admin-ajax.php
# action=get_events_for_calendar per month and pastes response.popupdata --
# the same tw-* markup parse_jacklondonrevue reads -- into the page. A
# rendered browser copy only shows the current month (31 of 42 rows), so we
# ask the same endpoint ourselves for each month to the horizon, with the
# nonce and params the page prints. A page that still carries the markup
# (the old fixture) is read directly.
# Oct 29 2026: the bare jacklondonrevue.com stopped serving TLS (browsers get
# ERR_SSL_VERSION_OR_CIPHER_MISMATCH too); www. is fine.
JLR_CAL = "https://www.jacklondonrevue.com/calendar/"
JLR_AJAX = "https://www.jacklondonrevue.com/wp-admin/admin-ajax.php"


def _jlr_args(html):
    """(nonce, params, monthview) printed in the calendar page's script."""
    n = re.search(r"action:\s*'get_events_for_calendar',\s*nonce:\s*'([^']+)'", html or "")
    p = re.search(r"params:\s*'(\{.*?\})',\s*monthview:\s*'([^']*)'", html or "", re.S)
    if not (n and p):
        return None
    return n.group(1), p.group(1), p.group(2)


def _jlr_post(start, end, nonce, params, monthview):
    """One month's popup + mobile-list HTML, or '' on any failure."""
    body = {"action": "get_events_for_calendar", "nonce": nonce, "start": start, "end": end,
            "params": params, "monthview": monthview, "calcount": "1", "statefilter": "",
            "cityfilter": "", "locationfilter": "", "showmobilelist": "true"}
    try:
        r = requests.post(JLR_AJAX, data=body, timeout=30,
                          headers={"User-Agent": _BROWSER_UA, "X-Requested-With": "XMLHttpRequest",
                                   "Referer": JLR_CAL, "Origin": "https://www.jacklondonrevue.com"})
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"  WARN: Jack London month {start[:7]} failed: {type(e).__name__}: {str(e)[:120]}")
        return ""
    if not isinstance(data, dict) or data.get("error"):
        print(f"  WARN: Jack London month {start[:7]} said: {str(data)[:160] if not isinstance(data, dict) else data.get('err_message')}")
        return ""
    return "\n".join(str(data.get(k) or "").replace("\\", "") for k in ("popupdata", "mobilelistdata"))


def parse_jlr(html, today):
    if "tw-event-date-complete" in (html or ""):
        return parse_jacklondonrevue(html, today)
    args = _jlr_args(html)
    if not args:
        print("  WARN: Jack London calendar page has no nonce/params -- page shape changed again")
        return []
    nonce, params, monthview = args
    parts = []
    first = today.replace(day=1)
    horizon = today + datetime.timedelta(days=CRAWL_DAYS)
    while first <= horizon:
        nxt = (first + datetime.timedelta(days=32)).replace(day=1)
        start = max(first, today)
        parts.append(_jlr_post(f"{start.year}-{start.month}-{start.day} 00:00:00",
                               f"{nxt.year}-{nxt.month}-{nxt.day} 23:59:59", nonce, params, monthview))
        first = nxt
    return parse_jacklondonrevue("<div>" + "".join(parts) + "</div>", today)



# ---- The Get Down (thegetdownpdx.com) -- single venue, Webflow CMS (same family
# as Rose Quarter). Each .day-card-2 has .b-show-2 (show name) / .title and a
# .dayofevent ("Wednesday , Jun 10"); tickets via tixr. No listing time.
_GD_MON = {m: i for i, m in enumerate(
    ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_GD_DATE = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2})")


def _gd_date(txt, today):
    m = _GD_DATE.search(txt or "")
    if not m:
        return ""
    mon = _GD_MON.get(m.group(1), 0)
    if not mon:
        return ""
    return f"{infer_year(mon, today)}-{mon:02d}-{int(m.group(2)):02d}"


# Nov 4 2026: thegetdownpdx.com relaunched on a Next.js build (gd-* classes).
# The homepage ships an EMPTY .gd-cards grid that the browser fills from
# /api/collections?slug=events (TIXR collection: eventTitle, startDate ISO,
# flyerImage, ticketLink, ticketStatus, price, isFree, headline). The server
# HTML also carries one schema.org Event JSON-LD block per show (name,
# startDate UTC, image, offers.url/price/availability) -- the fallback when the
# API won't answer. The Webflow .day-card-2 path below stays as the last resort.
GD_API = "https://thegetdownpdx.com/api/collections?slug=events"


def _gd_when(iso):
    """ISO start (UTC 'Z' or offset) -> (Portland date, time). A start between
    2 and 11 AM local is not a real show time here -- keep the date, blank the
    time rather than print a 6 AM show."""
    iso = str(iso or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso)
    if not m:
        return "", ""
    if "T" not in iso:
        return m.group(0), ""
    try:
        from zoneinfo import ZoneInfo
        dt = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(ZoneInfo("America/Los_Angeles"))
    except Exception:
        return m.group(0), ""
    if 2 <= dt.hour < 11:
        return dt.date().isoformat(), ""
    h12 = dt.hour % 12 or 12
    return dt.date().isoformat(), f"{h12}:{dt.minute:02d} {'PM' if dt.hour >= 12 else 'AM'}"


def _gd_row(title, iso, img, url, price, sold, today):
    venue = "The Get Down"
    title = clean(title or "")
    title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
    date, tm = _gd_when(iso)
    if not (title and date):
        return None
    nb, addr = VENUE_INFO.get(venue, ("Central Eastside", ""))
    row = {"title": title, "venue": venue, "neighborhood": nb, "address": addr,
           "date": date, "time": tm, "venueUrl": url or "https://thegetdownpdx.com/",
           "imageUrl": img or ""}
    pr = str(price if price is not None else "").strip().lstrip("$")
    if re.fullmatch(r"\d+(\.\d{1,2})?", pr) and float(pr) > 0:
        row["price"] = "$" + _fmt_money(pr)
    if sold or re.search(r"\bsold\s*out\b", title, re.I):
        row["soldOut"] = True
    if re.search(r"\b21\s*\+|\b21 and (?:up|over)\b", title, re.I):
        row["age"] = "21+"
    elif re.search(r"\ball ages\b", title, re.I):
        row["age"] = "all-ages"
    return row


def _gd_api_rows(text, today):
    d = json.loads(text)
    items = d.get("items", d) if isinstance(d, dict) else d
    out = []
    for e in items or []:
        if not isinstance(e, dict):
            continue
        st = str(e.get("eventStatus") or e.get("ticketStatus") or "").lower()
        if "cancel" in st or "postpon" in st:
            continue
        free = e.get("isFree") in (True, "true")
        row = _gd_row(e.get("eventTitle") or e.get("eventName"),
                      e.get("startDate") or e.get("sortDate"),
                      e.get("flyerImage") or e.get("mobileImage"),
                      e.get("ticketLink") or e.get("ticketUrl"),
                      None if free else e.get("price"), "sold" in st, today)
        if row:
            if free:
                row["price"] = "Free"
            out.append(row)
    return out


def _gd_jsonld_rows(html, today):
    out = []
    for blob in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(blob)
        except Exception:
            continue
        for e in (d if isinstance(d, list) else [d]):
            if not isinstance(e, dict) or e.get("@type") != "Event":
                continue
            st = str(e.get("eventStatus") or "")
            if "Cancelled" in st or "Postponed" in st:
                continue
            off = e.get("offers") or {}
            if isinstance(off, list):
                off = off[0] if off else {}
            im = e.get("image") or ""
            if isinstance(im, list):
                im = im[0] if im else ""
            if isinstance(im, dict):
                im = im.get("url", "")
            row = _gd_row(e.get("name"), e.get("startDate"), im, off.get("url"),
                          off.get("price"), "SoldOut" in str(off.get("availability") or ""), today)
            if row:
                out.append(row)
    return out


def parse_getdown(html, today):
    if isinstance(html, str) and html.lstrip()[:1] in "{[":
        return _gd_api_rows(html, today)
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one(".gd-cards") is not None or not soup.select(".day-card-2"):
        rows = []
        try:
            rows = _gd_api_rows(fetch(GD_API), today)
        except Exception as e:
            print(f"  note: The Get Down API: {type(e).__name__}: {str(e)[:100]} -- reading JSON-LD")
        ld = _gd_jsonld_rows(html, today)
        # Union: the API is the full list; JSON-LD fills anything it lacks.
        have = {(r["date"], r["title"].lower()) for r in rows}
        rows += [r for r in ld if (r["date"], r["title"].lower()) not in have]
        if rows:
            return _dedupe_gd(rows)
    return _getdown_cards(soup, today)


def _dedupe_gd(rows):
    seen, out = set(), []
    for r in rows:
        k = (r["date"], r["title"].lower())
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def _getdown_cards(soup, today):
    shows = []
    seen = set()
    venue = "The Get Down"
    for c in soup.select(".day-card-2"):
        sh = c.select_one(".b-show-2") or c.select_one(".title")
        title = clean(sh.get_text(" ")) if sh else ""
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        doe = c.select_one(".dayofevent")
        date = _gd_date(clean(doe.get_text(" ")) if doe else "", today)
        if not (title and date):
            continue
        # The card carries no link; the Tixr button is a sibling, and which
        # side it sits on has changed (Sep 21 2026: every show had its
        # neighbour's link). Take the nearest Tixr link, before or after,
        # whose address contains a word of this show's name; otherwise the
        # venue page, never a guess.
        # Sep 23 2026: each card now sits inside its own <a class="cal-container-2">
        # (the Tixr link) next to a <div class="poster"> whose background is the
        # show's poster. Use both when they're there.
        box = c.find_parent("a", class_="cal-container-2")
        a = box if (box is not None and box.get("href")) else c.find("a", href=True)
        img = ""
        pdiv = (box or c.parent).select_one(".poster") if (box or c.parent) else None
        if pdiv is not None:
            m_img = re.search(r"url\((['\"]?)(https?://[^'\")]+)\1\)", pdiv.get("style", ""))
            if m_img:
                img = m_img.group(2)
        if not a:
            words = {w for w in re.findall(r"[a-z0-9]{4,}", title.lower()) if w not in ("with", "feat", "presents", "night", "show", "live", "tour")}
            cands = [x for x in (c.find_previous("a", href=True), c.find_next("a", href=True)) if x and "tixr" in x.get("href", "")]
            a = next((x for x in cands if any(w in x["href"].lower() for w in words)), None)
        url = a["href"] if a else "https://thegetdownpdx.com/"
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Central Eastside", ""))
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": "", "venueUrl": url, "imageUrl": img})
    return shows



# ---- Showdown Saloon (showdownpdx.com) -- single venue, TicketWeb tw-* widget
# variant: each .tw-section has .tw-name, .tw-event-date ("Jun 7") and
# .tw-event-time-complete ("Show: 8:00 pm"). (showdownsaloon.com is bot-walled;
# showdownpdx.com is the clean public site.)
_SD_MON = {m: i for i, m in enumerate(
    ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_SD_DATE = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2})")


def _sd_date(txt, today):
    m = _SD_DATE.search(txt or "")
    if not m:
        return ""
    mon = _SD_MON.get(m.group(1), 0)
    if not mon:
        return ""
    return f"{infer_year(mon, today)}-{mon:02d}-{int(m.group(2)):02d}"


def _showdown_page(soup, today, shows, seen):
    """One listing page of showdownpdx.com into `shows`. Returns rows added."""
    venue = "Showdown Saloon"
    added = 0
    for sec in soup.select(".tw-section"):
        nm = sec.select_one(".tw-name")
        title = clean(nm.get_text(" ")) if nm else ""
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        de = sec.select_one(".tw-event-date")
        date = _sd_date(clean(de.get_text(" ")) if de else "", today)
        if not (title and date):
            continue
        te = sec.select_one(".tw-event-time-complete")
        showtime = ""
        if te:
            sm = re.search(r"Show:?\s*([\d:]+\s*[ap]m)", clean(te.get_text(" ")), re.I)
            if sm:
                showtime = to_time(sm.group(1))
        a = sec.find("a", href=True)
        url = a["href"] if a else "https://showdownpdx.com/"
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Central Eastside", ""))
        # Same TicketWeb widget as Dante's and Star: poster on i.ticketweb.com,
        # ticket link on ticketweb.com/event, and the age as plain text
        # ("21 and up") with no class of its own -- read from the section's
        # text through the same conservative _age_in_text as everywhere else.
        tl = sec.find("a", href=re.compile(r"ticketweb\.com/event"))
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": showtime, "venueUrl": url,
                      "ticketUrl": tl["href"] if tl else "",
                      "imageUrl": _img_from(sec, "i.ticketweb.com"),
                      "age": _age_from(sec) or _age_in_text(sec.get_text(" "))})
        added += 1
    return added


SD_RETRY_PAUSE_S = 5
# Source name -> page one's HTML, for paginating readers whose walk stopped
# early; scrape() saves it to og/health/ next to the zero-source captures.
EARLY_STOP_PAGES = {}


def parse_showdown(html, today):
    """showdownpdx.com paginates ten to a page and runs seven pages deep;
    the parser read page one only, so the feed showed 10 shows ending eight
    days out. Follow rel=next until it runs out, capped at 10 pages, with
    the same tolerance as Portland'5: a failed page ends the walk."""
    # Oct 30 2026 (daily auto-repair): page one came back with 10 rows and the
    # walk stopped there -- usual ~52 -- with nothing in the log to say why,
    # because a failed page fetch was swallowed. Now a failed page gets one
    # retry after a short pause, and when the walk stops early the reason
    # goes into FETCH_NOTES (feed health 'why') and page one is saved to
    # og/health/ so the next repair run can see the runner's view.
    # Second pass the same day: the dispatched build reached page 2 and then
    # page 3 504'd twice (showdownpdx.com's server, not a block). Pages are
    # plain /page/N/ URLs and page one's pager names the last one, so walk
    # 2..last directly, three tries a page with a growing pause, and SKIP a
    # page that still fails instead of ending the walk -- one slow page no
    # longer costs every page after it. No pager numbers -> old rel=next walk.
    shows, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    _showdown_page(soup, today, shows, seen)
    nums, base = [], ""
    for a in soup.select("a.page-numbers[href], a[rel=next][href]"):
        m = re.match(r"(.*/page/)(\d+)/?$", a["href"])
        if m:
            base = base or m.group(1)
            nums.append(int(m.group(2)))
    failed, stop, pages = [], "", 1
    if base and nums:
        last = min(max(nums), 10)
        for n in range(2, last + 1):
            body, err = None, ""
            for attempt in range(3):
                try:
                    body = fetch(f"{base}{n}/")
                    break
                except Exception as e:
                    err = f"{type(e).__name__}: {str(e)[:90]}"
                    if attempt < 2:
                        time.sleep(SD_RETRY_PAUSE_S * (attempt + 1))
            if body is None:
                failed.append(f"{n} ({err})")
                if len(failed) >= 2 and failed[-2].startswith(f"{n - 1} ("):
                    # two dead pages in a row: the site is down, not one
                    # slow page -- stop rather than burn the build's time.
                    failed.append(f"stopped at {n}")
                    break
                continue
            _showdown_page(BeautifulSoup(body, "html.parser"), today, shows, seen)
            pages += 1
            time.sleep(0.5)
        if failed:
            stop = f"{pages} of {last} pages; failed 3x: " + "; ".join(failed)
    else:
        # Old path: follow rel=next; a failed page ends the walk.
        for _ in range(9):
            nxt = soup.select_one("a[rel=next], a.next")
            href = nxt.get("href") if nxt else None
            if not href or "/page/" not in href:
                stop = "no pager on page one" if pages == 1 else ""
                break
            try:
                soup = BeautifulSoup(fetch(href), "html.parser")
            except Exception as e:
                stop = f"page {pages + 1} failed ({type(e).__name__}: {str(e)[:90]})"
                break
            if _showdown_page(soup, today, shows, seen) == 0:
                break
            pages += 1
            time.sleep(0.5)
    if stop:
        note = f"{len(shows)} rows, {stop}"
        print(f"  note: Showdown Saloon {note}")
        FETCH_NOTES["Showdown Saloon"] = note
        EARLY_STOP_PAGES["Showdown Saloon"] = html
    return shows



# =============================================================================
# DROP-IN REPLACEMENT for parse_laurelthirst in scrape_venues.py
#
# STATUS: NOT RUN LIVE. Authored against ground truth pulled from the live site
# through a browser session; the Python itself has never executed against
# laurelthirst.com. See HANDOFF-laurelthirst.md for the verified/unverified
# split before you trust any of this.
#
# WHAT CHANGED AND WHY
# --------------------
# The old parser read the WordPress CPT route /wp-json/wp/v2/ajde_events, which
# lists event POSTS. Laurelthirst runs residencies, and EventON stores every
# occurrence of a residency inside ONE post. A post-shaped reader therefore
# cannot see repeats, no matter how many pages it walks:
#
#   1. RECURRENCE COLLAPSE - itemprop="startDate" on an event page exposes only
#      the FIRST occurrence. 34 of 98 upcoming occurrences are repeat instances.
#   2. WHOLE-SERIES DISCARD - the range filter tested that single first date, so
#      a series whose instance 0 is past was dropped entirely, taking its live
#      future instances with it (Freak Mountain Ramblers instance 0 = 2026-08-02,
#      which threw away real 8/23 and 8/30 shows).
#   3. WASTED BUDGET - orderby=date is PUBLISH date, so most of the 200-post cap
#      was spent on already-happened events.
#
# This version reads OCCURRENCES from EventON's own calendar endpoint. One
# request per month instead of one request per event post: ~6 requests replacing
# ~200, and every recurrence instance arrives as its own row.
# =============================================================================

# ---- Laurelthirst Public House (laurelthirst.com) ----------------------------
# WordPress + EventON 5.0.13. The calendar is driven by a POST endpoint,
# ?evo-ajax=eventon_get_events, which returns {"status","json","html",...}.
# We read the "html" payload: it contains one .eventon_list_event block per
# OCCURRENCE, each carrying data-time="<start_epoch>-<end_epoch>".
#
# Two field traps, both confirmed against the live site:
#
#   * Use data-time, NOT the "json" array's event_start_unix. event_start_unix
#     is correct only for non-repeating events; for recurrence instances it is
#     wrong (Lewi Longmire instance 2 reports 2026-08-21T01:00 where the real
#     show is 2026-08-20 18:00 - off by 7h and a calendar day). data-time is a
#     true epoch and matches the per-occurrence schema.org startDate every time,
#     including across the 2026-11-01 DST boundary.
#
#   * shortcode[fixed_month] is 1-BASED-PLUS-ONE: fixed_month=9 renders August,
#     13 renders December, 14 rolls over to January of the next year. So
#     fixed_month = calendar_month + 1 + 12*(year - fixed_year).
#     We do not rely on this for correctness - every occurrence is filtered by
#     its own epoch, so a month-index drift can only cost coverage, never
#     produce a wrong date. We also fetch one month past the horizon as margin.
LAUREL_BASE = "https://laurelthirst.com"
LAUREL_CAL = LAUREL_BASE + "/music-calendar/"
LAUREL_AJAX = LAUREL_BASE + "/?evo-ajax=eventon_get_events"
LAUREL_HORIZON_DAYS = CRAWL_DAYS        # one fetch per month (Dec 15 2026); scrape() then clips
                               # everything to the global HORIZON_DAYS (90)
LAUREL_PAUSE = 0.6             # seconds between month requests - be a good guest

# The calendar page ships both nonces inline in the evo_general_params object.
# They map to the POST fields CROSSED OVER: params "n" -> field "nonce", and
# params "nonce" -> field "nonceX". Sending them straight through fails with
# {"status":"bad","msg":"Nonce validation failed"}.
_LAUREL_N = re.compile(r'"n"\s*:\s*"([0-9a-zA-Z]+)"')
_LAUREL_NONCE = re.compile(r'"nonce"\s*:\s*"([0-9a-zA-Z]+)"')


def _laurel_pacific():
    """America/Los_Angeles, or a fixed -08:00 if the tz database is missing.

    The fallback is deliberately crude: it can be an hour off during PDT, but a
    missing tzdata must not take the whole venue to zero."""
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/Los_Angeles")
    except Exception:
        return datetime.timezone(datetime.timedelta(hours=-8))


def _laurel_nonces(html):
    """Pull (nonce, nonceX) out of the calendar page's evo_general_params blob.

    Scoped to the window right after the variable name so a stray "n": elsewhere
    in 330KB of page source cannot poison it."""
    i = html.find("evo_general_params")
    window = html[i:i + 3000] if i >= 0 else html
    n = _LAUREL_N.search(window)
    nonce = _LAUREL_NONCE.search(window)
    if not (n and nonce):
        return None
    return n.group(1), nonce.group(1)


def _laurel_month(fixed_month, fixed_year, nonce, nonce_x):
    """One month of calendar HTML, or '' on any failure."""
    body = {
        "shortcode[calendar_type]": "default",
        "shortcode[event_count]": "200",
        "shortcode[number_of_months]": "1",
        "shortcode[fixed_month]": str(fixed_month),
        "shortcode[fixed_year]": str(fixed_year),
        "shortcode[hide_past]": "no",
        "shortcode[event_past_future]": "all",
        "shortcode[sort_by]": "sort_date",
        "shortcode[_cver]": "5.0.13",
        "ajaxtype": "switchmonth",
        "nonce": nonce,
        "nonceX": nonce_x,
    }
    try:
        r = requests.post(LAUREL_AJAX, data=body,
                          headers={"User-Agent": _BROWSER_UA,
                                   "X-Requested-With": "XMLHttpRequest",
                                   "Referer": LAUREL_CAL},
                          timeout=30)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"  WARN: laurelthirst month {fixed_month}/{fixed_year} failed: "
              f"{type(e).__name__}: {e}")
        return ""
    if str(data.get("status", "")).upper() != "GOOD":
        print(f"  WARN: laurelthirst month {fixed_month}/{fixed_year} returned "
              f"status={data.get('status')!r} msg={data.get('msg')!r}")
        return ""
    return data.get("html") or ""


_LAUREL_SUB_TIME = re.compile(
    r"(?<![$\d])(\d{1,2})(?::(\d{2}))?\s*(?:[-\u2013]\s*(\d{1,2})(?::\d{2})?\s*)?(AM|PM)\b", re.I)


def _laurel_subtitle_time(sub):
    """Start time from Laurelthirst's hand-written subtitle, e.g.
    "WEDNESDAY HH | FREE | 6-9PM" -> "6:00 PM", "THURSDAY NIGHT | $15 | 9PM"
    -> "9:00 PM", "SATURDAY MATINEE | ALL AGES | 1-3PM" -> "1:00 PM".
    In a range the meridiem belongs to the end; the start shares it unless
    the range crosses noon/midnight ("11-2AM" starts 11 PM). "" if none."""
    m = _LAUREL_SUB_TIME.search(sub or "")
    if not m:
        return ""
    h, mn, end, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3), m.group(4).upper()
    if not (1 <= h <= 12 and mn < 60):
        return ""
    if end and h != 12 and int(end) < h:
        ap = "PM" if ap == "AM" else "AM"
    return "%d:%02d %s" % (h, mn, ap)


def parse_laurelthirst(html, today):
    """Return one row per OCCURRENCE across the horizon.

    `html` is the fetched LAUREL_CAL page - we need it only for the nonces.
    Fails soft: any breakage returns whatever was gathered so far (possibly
    empty) rather than raising, so a dead source cannot abort the run."""
    out = []
    try:
        tz = _laurel_pacific()
        horizon = today + datetime.timedelta(days=LAUREL_HORIZON_DAYS)

        pair = _laurel_nonces(html or "")
        if not pair:
            # Retry once with our own fetch, in case the caller handed us a
            # page without the calendar shortcode on it.
            try:
                pair = _laurel_nonces(fetch(LAUREL_CAL))
            except Exception:
                pair = None
        if not pair:
            print("  WARN: laurelthirst nonces not found on calendar page")
            return out
        nonce, nonce_x = pair

        # Months to walk: current month through one past the horizon.
        base_year = today.year
        months = []
        y, m = today.year, today.month
        while (y, m) <= (horizon.year, horizon.month):
            months.append((m + 1 + 12 * (y - base_year), base_year))
            m += 1
            if m > 12:
                m, y = 1, y + 1
        months.append((m + 1 + 12 * (y - base_year), base_year))   # margin month

        seen = set()
        for idx, (fixed_month, fixed_year) in enumerate(months):
            if idx:
                time.sleep(LAUREL_PAUSE)
            frag = _laurel_month(fixed_month, fixed_year, nonce, nonce_x)
            if not frag:
                continue
            soup = BeautifulSoup(frag, "html.parser")
            for el in soup.select(".eventon_list_event"):
                dt = (el.get("data-time") or "").split("-")
                if not dt or not dt[0].isdigit():
                    continue
                start = int(dt[0])
                ev_id = el.get("data-event_id") or ""
                ri = str(el.get("data-ri") or "").replace("r", "")
                key = (ev_id, ri, start)
                if key in seen:
                    continue
                seen.add(key)

                local = datetime.datetime.fromtimestamp(start, tz)
                d = local.date()
                if not (today <= d <= horizon):
                    continue

                node = el.select_one('[itemprop="name"]')
                raw = ""
                if node is not None:
                    raw = node.get("content") or node.get_text(" ", strip=True) or ""
                title = clean(raw.replace("&amp;", "&"))
                title = re.sub(r"\s+", " ", re.sub(r"[‐-―]", "-", title)).strip()
                if not title:
                    continue

                link = el.select_one('[itemprop="url"]')
                url = (link.get("href") or "").strip() if link is not None else ""
                img_el = el.select_one('[itemprop="image"]')
                img = ""
                if img_el is not None:
                    img = (img_el.get("content") or img_el.get("src") or "").strip()
                if not img:
                    # Laurelthirst does not set a featured image; the poster is
                    # pasted into the event description as an ordinary <img>
                    # from wp-content/uploads. 22 of 28 events carried one in
                    # the captured September month. Anything not their own
                    # upload (an emoji, a tracking pixel) is left alone.
                    desc = el.select_one(".eventon_full_description, .evo_metarow_details")
                    for cand in (desc.find_all("img") if desc else []):
                        src = (cand.get("src") or cand.get("data-src") or "").strip()
                        if "wp-content/uploads" in src:
                            img = src
                            break

                hh, mn = local.hour, local.minute
                tm = "%d:%02d %s" % (hh % 12 or 12, mn, "AM" if hh < 12 else "PM")
                # Educated guess (Oct 21 2026 rule; Dec 8 2026, The Get Down
                # Funk Collective at 6 AM again and Gill Landry at 9 AM):
                # Laurelthirst sometimes enters "am" in the calendar's time
                # field while the subtitle it writes by hand says "6-9PM" /
                # "9PM". The subtitle wins; without one, a morning start
                # before 11 is read as the evening.
                _sub_el = el.select_one(".evoet_subtitle")
                _sub_tm = _laurel_subtitle_time(_sub_el.get_text(" ", strip=True) if _sub_el is not None else "")
                if _sub_tm and _sub_tm != tm:
                    print(f"  laurelthirst: {title!r} {d} calendar says {tm}, subtitle says {_sub_tm} - using subtitle")
                    tm = _sub_tm
                elif not _sub_tm and tm.endswith("AM") and 1 <= hh <= 10:
                    tm = "%d:%02d PM" % (hh, mn)

                # Age and price (Sep 24 2026, Nick: "the 1pm shows at
                # Laurelthirst are probably all ages"). Every event carries a
                # one-line subtitle under the title -- "SATURDAY MATINEE | FREE
                # | ALL AGES | 1-3PM", "FRIDAY NIGHT | $10 | 9PM". The matinees
                # say ALL AGES; the evening lines say nothing about age, so
                # those stay unknown (no venue default). The description is a
                # fallback for age only -- it runs into band bios, too loose
                # for prices.
                sub_el = el.select_one(".evoet_subtitle")
                sub = sub_el.get_text(" ", strip=True) if sub_el is not None else ""
                desc_el = el.select_one(".eventon_full_description, .evo_metarow_details")
                age = _age_in_text(sub) or _age_in_text(desc_el.get_text(" ", strip=True) if desc_el is not None else "")
                price = _price_in_text(sub)

                nb, addr = VENUE_INFO.get("Laurelthirst Public House",
                                          ("Kerns", "2958 NE Glisan St"))
                out.append({"title": title, "venue": "Laurelthirst Public House",
                            "neighborhood": nb, "address": addr,
                            "date": d.isoformat(), "time": tm,
                            "venueUrl": url, "imageUrl": img})
                if age:
                    out[-1]["age"] = age
                if price:
                    out[-1]["price"] = price
    except Exception as e:
        print(f"  WARN: laurelthirst parser aborted: {type(e).__name__}: {e}")
    out.sort(key=lambda s: (s["date"], s["time"], s["title"]))
    return out


def parse_albertastreetpub(html, today):
    out, seen = [], {}
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    try:
        data = json.loads(html)
    except Exception:
        return out
    for e in data.get("upcoming", []):
        sd = e.get("startDate")
        if not sd:
            continue
        dt = datetime.datetime.fromtimestamp(sd / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT)
        d = dt.date()
        if not (lower <= d <= horizon):
            continue
        date = d.isoformat()
        tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        title = clean((e.get("title") or "").replace("&amp;", "&"))
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
        if not title:
            continue
        fu = e.get("fullUrl") or ""
        url = ("https://www.albertastreetpub.com" + fu) if fu.startswith("/") else (fu or "https://www.albertastreetpub.com/music")
        key = (date, title.lower())
        if key in seen:
            continue
        seen[key] = 1
        nb, addr = VENUE_INFO.get("Alberta Street Pub", ("Alberta Arts", "1036 NE Alberta St"))
        out.append({"title": title, "venue": "Alberta Street Pub",
                    "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": (e.get("assetUrl") or "")})
    return out



def parse_mississippipizza(html, today):
    # Mississippi Pizza & Atlantis Lounge (mississippipizza.com) - WordPress + RHP
    # events plugin. The /calendar/ page server-renders all events as
    # .rhpSingleEvent blocks (no AJAX pagination needed, unlike Revolution Hall).
    soup = BeautifulSoup(html, "html.parser")
    img_by_url = _img_map_by_event_url(soup)  # 34/34 on the captured page
    nb, addr = VENUE_INFO["Mississippi Pizza"]
    shows = []
    for e in soup.select(".rhpSingleEvent"):
        de = e.select_one("#eventDate") or e.select_one(".singleEventDate")
        a = e.select_one("a.url") or e.select_one("a#eventTitle")
        if not de or not a:
            continue
        mm = re.search(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", clean(de.get_text()))
        if not mm:
            continue
        mo = MONTHS.get(mm.group(1)[:3].title())
        if not mo:
            continue
        date = f"{int(mm.group(3)):04d}-{mo:02d}-{int(mm.group(2)):02d}"
        h2 = a.select_one("h2")
        title = clean(h2.get_text()) if h2 else clean(a.get("title") or a.get_text())
        if not title:
            continue
        te = e.select_one(".eventDoorStartDate")
        tm = to_time(clean(te.get_text())) if te else ""
        shows.append({"title": title, "venue": "Mississippi Pizza",
                      "neighborhood": nb, "address": addr,
                      "date": date, "time": tm,
                      "venueUrl": a.get("href", ""),
                      "imageUrl": img_by_url.get((a.get("href", "") or "").split("?")[0], ""),
                      "age": _age_from(e)})
    _fill_from_event_pages(shows, "mississippipizza.com/event/", today)
    return shows


def _bunkbar_payload_rows(html, today):
    """Nov 19 2026: the relaunched shows.bunksandwiches.com (hashed CSS-module
    names like _1UBMmW_eventCard) streams its SquadUp event list in the
    Next.js flight payload (self.__next_f.push). Each event carries the local
    start_at with its offset, the SquadUp ticket URL, the poster's default_url,
    a description (age, doors/show, price) and sold_out -- read that first."""
    import datetime as _dt
    import json as _json
    chunks = []
    for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html):
        try:
            chunks.append(_json.loads('"' + m.group(1) + '"'))
        except Exception:
            continue
    blob = "".join(chunks)
    i = blob.find('"events":[')
    if i < 0:
        return []
    try:
        events, _ = _json.JSONDecoder().raw_decode(blob[i + 9:])
    except Exception:
        return []
    # Long strings are streamed as separate text chunks ("18:T8bb,<html>")
    # and the event's field holds only the reference "$18" -- resolve it, by
    # the chunk's byte length, or a description would read as a "$18" price.
    raw = blob.encode("utf-8")

    def _deref(v):
        m = re.fullmatch(r"\$([0-9a-f]+)", v or "")
        if not m:
            return v or ""
        t = re.search(rb"(?:^|\n)" + m.group(1).encode() + rb":T([0-9a-f]+),", raw)
        if not t:
            return ""
        return raw[t.end():t.end() + int(t.group(1), 16)].decode("utf-8", "ignore")
    nb, addr = VENUE_INFO["Bunk Bar"]
    out = []
    for e in events:
        if not isinstance(e, dict):
            continue
        title = clean(e.get("name") or "")
        try:
            st = _dt.datetime.fromisoformat((e.get("start_at") or "").replace("Z", "+00:00"))
        except Exception:
            continue
        if not title:
            continue
        if st.tzinfo is not None:
            st = st.astimezone(_ASP_PDT)
        if st.date() < today:
            continue
        desc = clean(BeautifulSoup(_deref(e.get("description")), "html.parser").get_text(" "))
        tm = st.strftime("%I:%M %p").lstrip("0")
        # Educated guess: the description's "Show 8pm" beats a doors-ish
        # start; a pre-noon start is never a Bunk Bar show time.
        tm = show_time(desc) or tm
        sm = next((x for x in re.finditer(
            r"\b(\d{1,2})(?::(\d\d))?\s*([ap])\.?m\.?\s*show(?:time)?\b(?![\s:]*\d)", desc, re.I)
            if not re.search(r"doors?\W*$", desc[:x.start()], re.I)
            or re.search(r"\d\s*[ap]\.?m\.?\s*doors?\W*$", desc[:x.start()], re.I)), None)
        if sm:  # "7pm Doors 8pm Showtime" -- time-before-word form
            hh = int(sm.group(1)) % 12 + (12 if sm.group(3).lower() == "p" else 0)
            tm = _dt.time(hh, int(sm.group(2) or 0)).strftime("%I:%M %p").lstrip("0")
        if re.match(r"(?:[1-9]|1[01]):\d\d AM$", tm):
            tm = ""
        img = ((e.get("image") or {}).get("default_url") or "").strip()
        url = (e.get("url") or "").strip()
        row = {"title": title, "venue": "Bunk Bar",
               "neighborhood": nb, "address": addr,
               "date": st.date().isoformat(), "time": tm,
               "venueUrl": "https://shows.bunksandwiches.com/",
               "ticketUrl": url if url.startswith("http") else "",
               "imageUrl": img if img.startswith("http") else "",
               "age": _age_in_text(desc)}
        pr = _price_in_text(desc)
        if pr:
            row["price"] = pr
        sub = clean(e.get("name_line_2") or "")
        about = clean(" ".join(x for x in (sub, desc) if x))
        if about and not re.fullmatch(r"[\w\s+$/.:-]{0,60}", about):
            row["about"] = about_cut(about)
        if e.get("sold_out"):
            row["soldOut"] = True
        out.append(row)
    return out


def _bunk_cls(*names):
    # Matches both CSS-module styles: "EventCard_eventCard__x1y2" (Sep 2026)
    # and "_1UBMmW_eventCard" (Nov 2026 relaunch).
    def f(cls):
        return bool(cls) and any(
            re.search(r"(?:^|_)" + n + r"(?:__|$)", c) for c in cls.split() for n in names)
    return f


def parse_bunkbar(html, today):
    # Bunk Bar (shows.bunksandwiches.com) - Next.js App Router. Primary: the
    # flight payload's SquadUp events (_bunkbar_payload_rows). Fallback: the
    # server-rendered cards. Card date + start time are emitted in UTC;
    # convert to Pacific (America/Los_Angeles, DST-aware) for the local date
    # and time (a late-evening show rolls back one calendar day).
    import datetime as _dt
    rows = _bunkbar_payload_rows(html, today)
    if rows:
        return rows
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO["Bunk Bar"]
    shows = []
    for c in soup.find_all("div", class_=_bunk_cls("eventCard")):
        de = c.find("p", class_=_bunk_cls("eventDate"))
        h2 = c.find("h2")
        ul = c.find("ul")
        if not de or not h2:
            continue
        mm = re.search(r"([A-Za-z]+)\s+(\d{1,2})", clean(de.get_text()))
        if not mm:
            continue
        mo = MONTHS.get(mm.group(1)[:3].title())
        if not mo:
            continue
        day = int(mm.group(2))
        yr = infer_year(mo, today)
        title = clean(h2.get_text())
        if not title:
            continue
        tt = clean(ul.get_text()) if ul else ""
        tmatch = re.search(r"(\d{1,2}):(\d{2})\s*([AP]M)", tt)
        if tmatch:
            hh = int(tmatch.group(1)) % 12 + (12 if tmatch.group(3) == "PM" else 0)
            mn = int(tmatch.group(2))
            dt_p = (_dt.datetime(yr, mo, day, hh, mn, tzinfo=_dt.timezone.utc)
                    .astimezone(_ASP_PDT).replace(tzinfo=None))
            date = dt_p.strftime("%Y-%m-%d")
            tm = dt_p.strftime("%I:%M %p").lstrip("0")
            # The structured start is the doors time; the card's own text
            # ("Doors: 7pm Show: 8pm") says when the show starts.
            tm = show_time(clean(c.get_text(" "))) or tm
        else:
            date = f"{yr:04d}-{mo:02d}-{day:02d}"
            tm = ""
        a = h2.find_parent("a") or c.find("a", href=True)
        url = a.get("href") if a and a.get("href") else "https://shows.bunksandwiches.com/"
        if url.startswith("/"):
            url = "https://shows.bunksandwiches.com" + url
        # Poster: every card carries one, served through Next.js's
        # /_next/image?url=<cdn>&w=... wrapper. Unwrap to the CDN URL so the
        # feed does not depend on their image route or its width parameter.
        img = ""
        im = c.find("img")
        if im is not None:
            src = (im.get("src") or "").strip()
            if "/_next/image" in src and "url=" in src:
                from urllib.parse import urlparse, parse_qs
                src = (parse_qs(urlparse(src).query).get("url") or [""])[0]
            if src.startswith("http"):
                img = src
        shows.append({"title": title, "venue": "Bunk Bar",
                      "neighborhood": nb, "address": addr,
                      "date": date, "time": tm, "venueUrl": url, "imageUrl": img,
                      "age": _age_in_text(c.get_text(" "))})
    return shows


_NOFUN_SKIP = re.compile(r"^\s*(NO FUN KARAOKE|Bridgetown Trivia|CLOSED|Poser Tom'?s Roadshow Arcade)\b", re.I)


def _squarespace_events(html, today, venue, base, skip=None, default_age="",
                        horizon_days=HORIZON_DAYS):
    """A Squarespace event list -- the shape No Fun and Haymaker both use:
    .eventlist-event with <time class="event-date" datetime>, a localized
    start time, the title, a poster, and sometimes an excerpt. Written once
    because two venues now ship it and a third will."""
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get(venue, ("", ""))
    horizon = today + datetime.timedelta(days=horizon_days)
    for e in soup.select(".eventlist-event"):
        t = e.select_one(".eventlist-title")
        title = clean(t.get_text(" ")) if t else ""
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
        title = re.sub(r"(\s*[\u2022\u00b7]\s*TBA)+\s*$", "", title, flags=re.I).strip()
        if not title or (skip and skip.search(title)):
            continue
        d = e.select_one("time.event-date")
        date = (d.get("datetime") or "").strip()[:10] if d else ""
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            continue
        dd = datetime.date.fromisoformat(date)
        if not (today <= dd <= horizon):
            continue
        st = e.select_one("time.event-time-localized-start")
        tm = to_time(st.get_text(" ", strip=True)) if st else ""
        a = e.select_one(".eventlist-title a, a.eventlist-title-link")
        href = (a.get("href") or "") if a else ""
        url = (base + href) if href.startswith("/") else (href or base)
        im = e.select_one("img")
        img = ((im.get("data-src") or im.get("src") or "").strip()) if im else ""
        ex = e.select_one(".eventlist-excerpt, .eventlist-description")
        age = _age_in_text(ex.get_text(" ")) if ex else ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": venue, "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url,
                    "imageUrl": img if img.startswith("http") else "",
                    "age": age or default_age})
    return out


# Workshops are lessons, and a "Package" row is a bundle of a show already
# listed -- neither is a show. Everything else on the table is.
_STRUM_SKIP = re.compile(r"\b(workshop|package|class|lesson|clinic)\b", re.I)


def parse_strum(html, today):
    """Strum PDX (1415 SE Stark, a guitar shop with a small room, all ages).
    A plain HTML table: Date ("10/2", no year), Time ("7:00", no meridiem --
    every show here is afternoon or evening, so PM), Performer (with the
    price and sometimes SOLD OUT appended), Style. The performer cell links
    to the show page when there is one."""
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get("Strum PDX", ("Buckman", ""))
    horizon = today + datetime.timedelta(days=200)
    table = soup.find("table")
    if not table:
        return out
    for tr in table.find_all("tr"):
        cells = tr.find_all(["td", "th"])
        if len(cells) < 3:
            continue
        dtxt = clean(cells[0].get_text(" "))
        m = re.match(r"^(\d{1,2})/(\d{1,2})$", dtxt)
        if not m:
            continue                                   # header row, or a date we do not understand
        mon, day = int(m.group(1)), int(m.group(2))
        try:
            d = datetime.date(infer_year(mon, today), mon, day)
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        title = clean(cells[2].get_text(" "))
        title = re.sub(r",?\s*\$\d+(\.\d\d)?\s*$", "", title).strip()       # trailing price
        title = re.sub(r",?\s*SOLD OUT\s*$", "", title, flags=re.I).strip()
        if not title or _STRUM_SKIP.search(title):
            continue
        tm = ""
        ttxt = clean(cells[1].get_text(" ")).split("/")[0]
        mt = re.match(r"^(\d{1,2})(?::(\d{2}))?$", ttxt)
        if mt:
            hh = int(mt.group(1))
            # Always PM: the shop is open noon to five and the shows are
            # afternoon or evening. A 7:00 here is never 7am.
            tm = f"{hh % 12 or 12}:{mt.group(2) or '00'} PM"
        a = tr.find("a", href=True)
        url = a["href"] if a and a["href"].startswith("http") else "https://strumpdx.com/shows/"
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Strum PDX", "neighborhood": nb, "address": addr,
                    "date": d.isoformat(), "time": tm, "venueUrl": url,
                    "imageUrl": "", "age": "all-ages"})
    return out


def parse_haymaker(html, today):
    """Haymaker (1223 N Killingsworth) -- bluegrass Wednesdays, the EasyFolk
    open mic, weekend bands, and comedy on Mondays and the last Tuesday.
    The comedy nights stay in: the app's classifier puts them in the comedy
    bin by their titles, which is where Nick wants them."""
    return _squarespace_events(html, today, "Haymaker", "https://www.haymakerportland.com",
                               default_age="21+")


def _nofun_html(html, today):
    """No Fun's events page as rendered HTML. Squarespace's ?format=json for
    this site started returning its own "Please Stand By" error page
    (HTTP 200, 3.9 KB) on 2026-09-13 and stayed that way; the HTML page
    kept working. Standard Squarespace event list: .eventlist-event with a
    <time class="event-date" datetime="YYYY-MM-DD">, a start time in
    .event-time-localized-start, the title, a poster, and an excerpt that
    always says "21+". Karaoke, trivia, the arcade night and CLOSED days
    are on the calendar too and are skipped."""
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get("No Fun", ("Buckman", "1709 SE Hawthorne Blvd"))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for e in soup.select(".eventlist-event"):
        t = e.select_one(".eventlist-title")
        title = clean(t.get_text(" ")) if t else ""
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
        # Unannounced openers are listed as "• TBA • TBA"; drop the
        # placeholders so the card names the acts that are booked.
        title = re.sub(r"(\s*[•·]\s*TBA)+\s*$", "", title, flags=re.I).strip()
        if not title or _NOFUN_SKIP.search(title):
            continue
        d = e.select_one("time.event-date")
        date = (d.get("datetime") or "").strip()[:10] if d else ""
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            continue
        dd = datetime.date.fromisoformat(date)
        if not (today <= dd <= horizon):
            continue
        st = e.select_one("time.event-time-localized-start")
        tm = to_time(st.get_text(" ", strip=True)) if st else ""
        a = e.select_one(".eventlist-title a, a.eventlist-title-link")
        href = (a.get("href") or "") if a else ""
        url = ("https://www.nofunportland.com" + href) if href.startswith("/") else (href or "https://www.nofunportland.com/events")
        im = e.select_one("img")
        img = ((im.get("data-src") or im.get("src") or "").strip()) if im else ""
        ex = e.select_one(".eventlist-excerpt, .eventlist-description")
        age = _age_in_text(ex.get_text(" ")) if ex else ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "No Fun", "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": img, "age": age})
    return out


def parse_nofun(html, today):
    # No Fun (nofunportland.com) - Squarespace events collection. The
    # /events?format=json endpoint returns an "upcoming" list with startDate
    # epoch ms in UTC; convert to Pacific (PDT) like Alberta Street Pub. Same
    # business as Devil's Dill; address verified at 1709 SE Hawthorne Blvd.
    #
    # 2026-09-15: the JSON endpoint has been serving Squarespace's own error
    # page for three nights (YIELD-ZERO caught it). The rendered HTML page
    # is fine, so that is the source now; this JSON path is kept as the
    # fallback for the day Squarespace fixes theirs.
    out, seen = [], {}
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    if html.lstrip().startswith("<"):
        return _nofun_html(html, today)
    try:
        data = json.loads(html)
    except Exception:
        return out
    nb, addr = VENUE_INFO.get("No Fun", ("Buckman", "1709 SE Hawthorne Blvd"))
    for e in data.get("upcoming", []):
        sd = e.get("startDate")
        if not sd:
            continue
        dt = datetime.datetime.fromtimestamp(sd / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT)
        d = dt.date()
        if not (lower <= d <= horizon):
            continue
        date = d.isoformat()
        tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        title = clean((e.get("title") or "").replace("&amp;", "&"))
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
        if not title:
            continue
        fu = e.get("fullUrl") or ""
        url = ("https://www.nofunportland.com" + fu) if fu.startswith("/") else (fu or "https://www.nofunportland.com/events")
        key = (date, title.lower())
        if key in seen:
            continue
        seen[key] = 1
        out.append({"title": title, "venue": "No Fun",
                    "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": (e.get("assetUrl") or "")})
    return out


def parse_twilight(html, today):
    # Twilight Cafe & Bar (twilightcafeandbar.com, HoldMyTicket CMS). The
    # /calendar_list page server-renders month-grid <table>s: a th.heading
    # holds "Month YYYY", each td.daywrap has a .daylabel day number and any
    # events as .event-title (+ a .cal_flyer_wrap/.cal_buy link). No showtime
    # is exposed in the grid; it comes from the event page. Max one event per cell.
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO["Twilight Cafe & Bar"]
    shows, seen = [], set()
    for tbl in soup.find_all("table"):
        head = tbl.select_one("th.heading")
        if not head:
            continue
        mh = re.search(r"([A-Za-z]+)\s+(\d{4})", clean(head.get_text()))
        if not mh:
            continue
        mo = MONTHS.get(mh.group(1)[:3].title())
        yr = int(mh.group(2))
        if not mo:
            continue
        for cell in tbl.select("td.daywrap"):
            dl = cell.select_one(".daylabel")
            if not dl:
                continue
            dm = re.search(r"\d+", dl.get_text())
            if not dm:
                continue
            day = int(dm.group(0))
            for et in cell.select(".event-title"):
                title = clean(et.get_text())
                title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
                if not title:
                    continue
                a = cell.select_one(".cal_flyer_wrap a") or cell.select_one("a.cal_buy")
                href = a.get("href") if a and a.get("href") else ""
                if href and not href.startswith("http"):
                    href = "https://twilightcafeandbar.com/" + href.lstrip("/")
                if not href:
                    href = "https://twilightcafeandbar.com/calendar_list"
                date = f"{yr:04d}-{mo:02d}-{day:02d}"
                key = (date, title.lower())
                if key in seen:
                    continue
                seen.add(key)
                img = _bump(_img_from(a, "flyers2"))
                shows.append({"title": title, "venue": "Twilight Cafe & Bar",
                              "neighborhood": nb, "address": addr,
                              "date": date, "time": "", "venueUrl": href, "imageUrl": img})
    _fill_from_event_pages(shows, "twilightcafeandbar.com/event/", today)
    return shows


def parse_pdxlive(html, today):
    # Pioneer Courthouse Square / PDX Live summer concert series. pdx-live.com
    # runs the WLCR WordPress theme (same family as Mississippi Studios); its
    # /wp-json/wlcr/v1/events/raw endpoint returns a clean JSON list. Each
    # event's start.local already holds the correct local date+time, and
    # venue.name is authoritative (we only keep Pioneer Courthouse Square).
    out, seen = [], set()
    try:
        data = json.loads(html)
    except Exception:
        return out
    if not isinstance(data, list):
        return out
    for e in data:
        nm = e.get("name")
        title = clean(nm.get("text")) if isinstance(nm, dict) else clean(str(nm or ""))
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", title)).strip()
        st = e.get("start") or {}
        loc = st.get("local") if isinstance(st, dict) else None
        if not title or not loc:
            continue
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", loc)
        if not m:
            continue
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        hh, mn = int(m.group(4)), int(m.group(5))
        tm = "%d:%02d %s" % (hh % 12 or 12, mn, "AM" if hh < 12 else "PM")
        ven = e.get("venue")
        vname = clean(ven.get("name")) if isinstance(ven, dict) else ""
        if vname and "pioneer courthouse" not in vname.lower():
            continue
        nb, addr = VENUE_INFO["Pioneer Courthouse Square"]
        url = e.get("url") or "https://pdx-live.com/"
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Pioneer Courthouse Square",
                    "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": ((e.get("logo") or {}).get("url") or "")})
    return out

# ---- Wix Events sites (Tomorrow's Verse, The Ruins) -- browserless, two tiers.
#
# History: the first Tomorrow's Verse parser regex-hunted an "instance" token
# in the page and POSTed it to the Wix Events query API with a bare
# requests.post(). That returned 401/428 on every run, so the venue scraped
# zero for weeks. Two things were wrong, found by driving the site from a
# browser in Sep 2026: the token it wanted lives in the SSR'd warmup blob (its
# payload is not the base64 JSON the regex filter demanded, so it was never
# picked), and the API refuses requests that arrive without the cookies the
# page response sets (428 Precondition Required with no cookies; 200 with
# them, even with no Authorization header at all).
#
# So, two tiers, cheapest first:
#   1. WARMUP. Every Wix page ships <script id="wix-warmup-data"> with the
#      events widget's first page of events already in it -- full objects,
#      no request beyond the page GET. For a small calendar (The Ruins:
#      hasMore=false) this is everything.
#   2. API, only when the warmup says hasMore. The page is fetched in a
#      requests.Session so its cookies carry into the POST, plus the warmup
#      instance as Authorization and the XSRF cookie mirrored as a header.
#      Any failure here falls back to the warmup events with a WARN --
#      strictly better than the zero this venue produced before.
#
# Event URLs are /event-details/<slug> on both sites (the old parser built
# /events/<slug>, which 404s).
_WIX_EVENTS_APPDEF = "140603ad-af8d-84a5-2c80-a0f60cb47351"  # Wix Events appDefId
_WIX_WARMUP_RE = re.compile(r'<script[^>]*id="wix-warmup-data"[^>]*>(.*?)</script>', re.S)

def _tz(tzid):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(tzid or "America/Los_Angeles")
    except Exception:
        return _ASP_PDT

def _wix_warmup_events(html):
    """(events, instance, has_more) from the page's warmup blob; ([], None, False) if absent."""
    m = _WIX_WARMUP_RE.search(html or "")
    if not m:
        return [], None, False
    try:
        data = json.loads(m.group(1))
    except Exception:
        return [], None, False
    app = (data.get("appsWarmupData") or {}).get(_WIX_EVENTS_APPDEF) or {}
    for widget in app.values():
        if not isinstance(widget, dict):
            continue
        ev = widget.get("events")
        if isinstance(ev, dict) and isinstance(ev.get("events"), list):
            # The warmup's `instance` is a bare token string on some sites and
            # a dict ({instance, instanceId, appDefId, ...}) on others --
            # theruins.org ships the first shape, youenjoymybeer.com the
            # second. Handing the dict straight to the Authorization header
            # raises InvalidHeader and falls back to the warmup page, which is
            # what kept Tomorrow's Verse at 20 instead of its full calendar.
            inst = widget.get("instance")
            if isinstance(inst, dict):
                inst = inst.get("instance")
            if not isinstance(inst, str):
                inst = None
            return ev["events"], inst, bool(ev.get("hasMore"))
    return [], None, False

def _wix_fresh_instance(sess, origin, headers):
    """A live Wix Events instance token from the site's dynamic model, or None."""
    try:
        r = sess.get(origin + "/_api/v2/dynamicmodel", headers=headers, timeout=30)
        if r.status_code != 200:
            return None
        inst = ((r.json().get("apps") or {}).get(_WIX_EVENTS_APPDEF) or {}).get("instance")
        return inst if isinstance(inst, str) and inst else None
    except Exception as e:
        print(f"  WARN: Wix dynamicmodel fetch failed ({origin}): {type(e).__name__}: {e}; "
              f"falling back to the warmup token")
        return None


def _wix_all_events(page_url, prefetched_html):
    """Every scheduled event for one Wix Events site (see tiers above)."""
    origin = re.match(r"https?://[^/]+", page_url).group(0)
    sess = requests.Session()
    headers = {"User-Agent": _BROWSER_UA}
    html = prefetched_html
    try:
        r = sess.get(page_url, headers=headers, timeout=30)
        r.raise_for_status()
        html = r.text
    except Exception as e:
        print(f"  WARN: Wix page re-fetch failed ({page_url}): {type(e).__name__}: {e}; using the first fetch")
    initial, instance, has_more = _wix_warmup_events(html)
    # Dec 1 2026: Tomorrow's Verse fell 68 -> 12 between two builds with no
    # WARN -- say which tier served the rows so the log tells warmup from API.
    print(f"  note: Wix {origin}: warmup {len(initial)} event(s), hasMore={has_more}")
    if not initial and not has_more:
        raise RuntimeError(f"Wix: no wix-warmup-data events block in {page_url}")
    # Dec 1 2026: Tomorrow's Verse's warmup started saying hasMore=False with
    # 18 events while its full calendar (read through the API the night
    # before) was 68 -- the widget's first page, not the calendar. hasMore is
    # no longer trusted: the API is asked every time and the warmup is the
    # fallback. A small calendar (The Ruins) gets the same rows back.
    trust_short = not has_more
    api = origin + "/_api/wix-events-web/v1/events/query"
    h = dict(headers)
    h["Content-Type"] = "application/json"
    # The warmup instance is NOT safe to send. The page is served through a
    # CDN cache (the response sets an `ssr-caching` cookie), so the warmup
    # blob -- token included -- is frozen at whenever that cache was rendered.
    # Diagnosed 2026-09-14: the page's token carried signDate 2026-09-13T05:34,
    # 36 hours old, and the API answered 401. It had worked the night before
    # only because the cache happened to be fresh then.
    #
    # /_api/v2/dynamicmodel is what the Wix client itself calls to bootstrap
    # app instances, is never served from the page cache, and returned a token
    # signed to the second. One extra GET, in the same session so cookies
    # carry. The warmup token stays as the fallback if this fails.
    fresh = _wix_fresh_instance(sess, origin, headers)
    if fresh:
        instance = fresh
    if instance:
        h["Authorization"] = instance
    xsrf = sess.cookies.get("XSRF-TOKEN")
    if xsrf:
        h["x-xsrf-token"] = xsrf
    raw, offset = [], 0
    try:
        while True:
            # DETAILS is the fieldset that carries mainImage; FULL alone does
            # not. Probed live 2026-09-15: FULL -> 20 keys, no image; DETAILS
            # -> 22 keys, image present. The warmup blob always had it, which
            # is why the parser already read mainImage while the feed showed
            # 0/76 -- the API tier serves nearly every row.
            body = json.dumps({"limit": 100, "offset": offset, "fieldset": ["FULL", "DETAILS"],
                               "filter": {"status": ["SCHEDULED", "STARTED"]}})
            resp = sess.post(api, headers=h, data=body, timeout=30)
            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}")
            page = resp.json()
            evs = page.get("events") or []
            raw.extend(evs)
            total = page.get("total", len(raw))
            offset += len(evs)
            if not evs or offset >= total or len(raw) >= 2000:
                break
        from collections import Counter as _C
        print(f"  note: Wix {origin}: API {len(raw)} of total {total}; most: "
              f"{_C(clean(e.get('title') or '') for e in raw).most_common(5)}")
        # Dec 2 2026 (auto-repair): Tomorrow's Verse's API itself now says
        # total 18 (68 on Nov 29). An unfiltered probe on the first build
        # showed 57 CANCELED events on its first page: the weekly regulars
        # (Bluegrass & Brews, TV Unplugged, Music Bingo...) were cancelled at
        # the source. Read the CANCELED set too; _wix_rows turns it into
        # CANCELED_KEYS so the safety net stops re-adding those nights.
        canceled, coff = [], 0
        try:
            for _ in range(10):
                resp = sess.post(api, headers=h, timeout=30, data=json.dumps(
                    {"limit": 100, "offset": coff, "fieldset": ["FULL"],
                     "filter": {"status": ["CANCELED"]}}))
                if resp.status_code != 200:
                    break
                pj = resp.json()
                evs = pj.get("events") or []
                canceled.extend(evs)
                coff += len(evs)
                if not evs or coff >= pj.get("total", 0):
                    break
            from collections import Counter as _C
            top = _C(clean(e.get("title") or "") for e in canceled).most_common(6)
            print(f"  note: Wix {origin}: {len(canceled)} canceled event(s); most: {top}")
        except Exception as ce:
            print(f"  note: Wix {origin}: canceled query failed: {type(ce).__name__}")
        WIX_CANCELED[origin] = canceled
        return raw if raw else initial
    except Exception as e:
        if trust_short:
            print(f"  note: Wix events API failed ({origin}): {type(e).__name__}: {e}; "
                  f"warmup said complete, using its {len(initial)} events")
            return initial
        print(f"  WARN: Wix events API failed ({origin}): {type(e).__name__}: {e}; "
              f"using the {len(initial)} warmup events")
        _DEGRADED_ORIGINS.add(origin)
        return initial

WIX_CANCELED = {}      # origin -> Wix events the site marks CANCELED
CANCELED_KEYS = set()  # _show_key()s a source says are cancelled; the safety net skips them


def _wix_rows(raw, venue, origin, today, _canceled=False):
    if not _canceled and WIX_CANCELED.get(origin):
        ce = [dict(e, status="SCHEDULED") for e in WIX_CANCELED[origin]]
        for r in _wix_rows(ce, venue, origin, today, _canceled=True):
            CANCELED_KEYS.add(_show_key(r))
    if origin in _DEGRADED_ORIGINS:
        DEGRADED_VENUES.add(venue)
    """Wix event objects (warmup or API shape -- they differ only in status
    encoding and startDate millis) -> show dicts."""
    nb, addr = VENUE_INFO.get(venue, ("", ""))
    out, seen = [], set()
    for e in raw:
        st = e.get("status")
        if st not in (0, "SCHEDULED", "STARTED", None):
            continue
        cfg = (e.get("scheduling") or {}).get("config") or {}
        sd = cfg.get("startDate")
        if not sd or cfg.get("scheduleTbd"):
            continue
        try:
            iso = re.sub(r"\.\d+Z$", "Z", str(sd)).replace("Z", "+00:00")
            dt = datetime.datetime.fromisoformat(iso).astimezone(_tz(cfg.get("timeZoneId")))
        except Exception:
            continue
        date = dt.date().isoformat()
        tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        title = clean(e.get("title") or "")
        title = re.sub(r"\s+", " ", re.sub(r"[‐-―]", "-", title)).strip()
        if not title:
            continue
        slug = e.get("slug") or ""
        url = origin + "/event-details/" + slug if slug else origin
        mi = e.get("mainImage") or {}
        img = mi.get("url") or (("https://static.wixstatic.com/media/" + mi["id"]) if mi.get("id") else "")
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": venue, "neighborhood": nb, "address": addr,
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": img})
    return out

_TV_EVENTS_PAGE = "https://www.youenjoymybeer.com/events"

# Dec 2 2026 (auto-repair): the site's nav also has /live-music and
# /schedule pages. While the reader comes back far under the venue's usual
# count, the runner saves both to og/health/ so the repair run can see
# whether the weekly regulars moved there.
_TV_SIDE_PAGES = ("https://www.youenjoymybeer.com/schedule", "https://www.youenjoymybeer.com/live-music")
_TV_THIN = 30


def parse_tomorrowsverse(html, today):
    raw = _wix_all_events(_TV_EVENTS_PAGE, html)
    rows = _wix_rows(raw, "Tomorrow's Verse", "https://www.youenjoymybeer.com", today)
    if len(rows) < _TV_THIN:
        for u in _TV_SIDE_PAGES:
            try:
                _save_capture("Tomorrow's Verse " + u.rsplit("/", 1)[-1], fetch(u),
                              f"side page while the Wix reader has {len(rows)} rows")
            except Exception as e:
                _save_capture("Tomorrow's Verse " + u.rsplit("/", 1)[-1], None,
                              f"{u}: {type(e).__name__}: {str(e)[:100]}")
    return rows

_RUINS_PAGE = "https://www.theruins.org/music-calendar"

def parse_theruins(html, today):
    # The Ruins, Hood River (Columbia Gorge) -- Wix Events. Small calendar;
    # the warmup blob has carried every upcoming show (hasMore=false) each
    # time it was checked, so tier 2 is rarely reached.
    raw = _wix_all_events(_RUINS_PAGE, html)
    return _wix_rows(raw, "The Ruins", "https://www.theruins.org", today)


# ---- Trout Lake Hall (troutlakehall.com) -- Squarespace + Event Calendar App, browserless.
# The Squarespace site itself has no events collection (its /?format=json is a
# plain page titled "Shows"). The calendar is a third-party embed,
# eventcalendarapp.com, mounted by a website-component block. Two ids are in
# the homepage HTML -- data-widgetuuid on the container and window.eventCalId
# in the inline script beside it -- and the widget's own feed is a plain GET:
#   https://api.eventcalendarapp.com/events?id=<calId>&widgetUuid=<uuid>&inAdminPanel=false
# JSON: {events:[...], pages:{current,total,nextPage}}; utcStartTime is epoch
# SECONDS with a per-event IANA timezone. 15 per page, follow nextPage.
# Both ids are required: without id the API answers 403.
_TLH_HOME = "https://www.troutlakehall.com/"
_TLH_API = "https://api.eventcalendarapp.com/events"
# Not shows. The hall's calendar also carries its own closures and community
# nights; the site-wide classifier does not know these titles, so they are
# dropped here. Open mics are kept -- they are live music.
_TLH_SKIP = re.compile(r"closed|private event|bingo|boo-o|gift-o|game night|trivia|cook-off", re.I)

def _tlh_ids(html):
    m_uuid = re.search(r'data-widgetuuid="([0-9a-fA-F-]{36})"', html or "")
    m_id = re.search(r'window\.eventCalId\s*=\s*["\']?(\d+)', html or "")
    return (m_id.group(1) if m_id else None), (m_uuid.group(1) if m_uuid else None)

def _tlh_rows(pages, today):
    nb, addr = VENUE_INFO["Trout Lake Hall"]
    out, seen = [], set()
    for page in pages:
        for e in (page.get("events") or []):
            ts = e.get("utcStartTime")
            title = re.sub(r"\s+", " ", clean(e.get("summary") or "")).strip()
            if not ts or not title or _TLH_SKIP.search(title):
                continue
            try:
                dt = datetime.datetime.fromtimestamp(int(ts), tz=datetime.timezone.utc).astimezone(_tz(e.get("timezone")))
            except Exception:
                continue
            date = dt.date().isoformat()
            tm = "" if e.get("isAllDayEvent") else "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
            key = (date, title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": title, "venue": "Trout Lake Hall", "neighborhood": nb, "address": addr,
                        "date": date, "time": tm,
                        "venueUrl": e.get("ticketsLink") or _TLH_HOME,
                        "imageUrl": e.get("image") or e.get("thumbnail") or ""})
    return out

def parse_troutlakehall(html, today):
    cal_id, uuid = _tlh_ids(html)
    if not (cal_id and uuid):
        raise RuntimeError("Trout Lake Hall: eventcalendarapp ids (window.eventCalId / data-widgetuuid) not found in page HTML")
    url = f"{_TLH_API}?id={cal_id}&widgetUuid={uuid}&inAdminPanel=false"
    headers = {"User-Agent": _BROWSER_UA, "Referer": _TLH_HOME, "Origin": _TLH_HOME.rstrip("/")}
    pages, n = [], 0
    while url and n < 10:
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        j = r.json()
        pages.append(j)
        n += 1
        pg = j.get("pages") or {}
        nxt = pg.get("nextPage")
        url = nxt if (nxt and (pg.get("current") or 0) < (pg.get("total") or 0)) else None
    return _tlh_rows(pages, today)


# ---- Cascades Amphitheater (Ridgefield, WA) -- Live Nation / Ticketmaster, browserless.
# First non-Oregon venue (regional destination amphitheater). Event data is server-rendered
# into the Next.js __next_f RSC stream in the venue page HTML (no API key / token needed).
_CASCADES_URL = "https://www.livenation.com/venue/KovZpZAJld6A/cascades-amphitheater-events"


def _cascades_field(field, seg):
    m = re.search(r'\\"' + field + r'\\":\\"(.*?)\\"', seg)
    return m.group(1) if m else None


def _cascades_unesc(v):
    if not v:
        return ""
    v = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), v)
    return clean(v)


def _cascades_flight(html):
    """Reassemble the Next.js RSC stream: concat all self.__next_f.push([N,"..."])
    string chunks into one decoded 'flight' text. Robust (no regex field-plucking)."""
    chunks = []
    for m in re.finditer(r'self\.__next_f\.push\(\[\d+,', html):
        j = m.end()
        if j >= len(html) or html[j] != '"':
            continue
        k = j + 1
        buf = ['"']
        while k < len(html):
            c = html[k]
            buf.append(c)
            if c == '\\':
                if k + 1 < len(html):
                    buf.append(html[k + 1])
                k += 2
                continue
            if c == '"':
                break
            k += 1
        try:
            chunks.append(json.loads(''.join(buf)))
        except Exception:
            pass
    return ''.join(chunks)


def _cascades_enclosing_obj(text, pos):
    """Return the smallest balanced {...} substring enclosing position `pos`."""
    i = pos
    depth = 0
    while i >= 0:
        c = text[i]
        if c == '}':
            depth += 1
        elif c == '{':
            if depth == 0:
                break
            depth -= 1
        i -= 1
    if i < 0:
        return None
    start = i
    depth = 0
    instr = False
    esc = False
    j = start
    while j < len(text):
        c = text[j]
        if esc:
            esc = False
        elif c == '\\':
            esc = True
        elif c == '"':
            instr = not instr
        elif not instr:
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return text[start:j + 1]
        j += 1
    return None


def _cascades_image_map(flight):
    """Build {image_id: images[]} by json.loads-ing each wrapper object that holds
    an 'images' array and an 'id'. The id equals the concert's discovery_id."""
    img_map = {}
    for m in re.finditer(r'"images":\[', flight):
        sub = _cascades_enclosing_obj(flight, m.start())
        if not sub:
            continue
        try:
            obj = json.loads(sub)
        except Exception:
            continue
        if isinstance(obj, dict) and obj.get('id') and isinstance(obj.get('images'), list):
            img_map.setdefault(obj['id'], obj['images'])
    return img_map


def _cascades_pick_image(images):
    """Pick TABLET_LANDSCAPE_LARGE_16_9; fall back to any other *_16_9; then ''."""
    by_id = {}
    for v in images:
        if isinstance(v, dict) and v.get('identifier'):
            by_id.setdefault(v['identifier'], v.get('url') or '')
    if 'TABLET_LANDSCAPE_LARGE_16_9' in by_id:
        return by_id['TABLET_LANDSCAPE_LARGE_16_9']
    for ident, url in by_id.items():
        if ident.endswith('16_9') and url:
            return url
    return ''


def parse_cascades(html, today):
    """Parse Live Nation venue page (__next_f RSC payload) for Cascades Amphitheater.

    Images are joined deterministically: each concert object carries a `discovery_id`,
    and the RSC payload holds image-wrapper objects keyed by an `id` that equals that
    discovery_id. We reassemble the RSC chunks, json.loads the image wrappers, and look
    up each concert's poster by discovery_id (no fuzzy/slug/name matching).
    """
    idxs = [m.start() for m in re.finditer(r'\\"start_date_local\\"', html)]
    if not idxs:
        return []   # off-season page lists nothing (Sep 30 2026)
    bounds = idxs + [len(html)]
    # Robust, JSON-parsed image collection keyed by discovery_id (image wrapper 'id').
    flight = _cascades_flight(html)
    img_map = _cascades_image_map(flight)
    out, seen = [], set()
    for k in range(len(idxs)):
        seg = html[max(0, idxs[k] - 1500):bounds[k + 1]]
        name = _cascades_unesc(_cascades_field("name", seg))
        date = _cascades_field("start_date_local", seg)   # YYYY-MM-DD, local
        tl   = _cascades_field("start_time_local", seg)   # HH:MM:SS, 24h local
        slug = _cascades_field("slug", seg)
        if not name or not date or not tl:
            continue
        low = name.lower()
        # Non-concert / upsell entries: parking, VIP packages, season tickets.
        if ("season ticket" in low or "season pass" in low or "parking" in low
                or "premium season" in low or "not a concert" in low
                # Dec 28 2026 audit: "Premium Seating: Megadeth" (one per show)
                # and "2027 Live Nation Lawn Pass" were filed as shows.
                or low.startswith("premium seating") or "lawn pass" in low
                or "waitlist" in low):
            continue
        if date < today.isoformat():
            continue
        try:
            hh, mm = int(tl.split(":")[0]), int(tl.split(":")[1])
        except (ValueError, IndexError):
            continue
        tm = to_time("%d:%02d%s" % (hh % 12 or 12, mm, "am" if hh < 12 else "pm"))
        title = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", name)).strip()
        disc = _cascades_field("discovery_id", seg)
        # Deterministic image join: concert.discovery_id == image wrapper.id
        img = ""
        if disc and disc in img_map:
            img = _cascades_pick_image(img_map[disc])
        if disc and slug:
            url = "https://www.livenation.com/event/" + disc + "/" + slug
        else:
            url = _CASCADES_URL
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Cascades Amphitheater",
                    "neighborhood": "Ridgefield, WA",
                    "address": "17200 NE Delfel Rd, Ridgefield, WA 98642",
                    "date": date, "time": tm, "venueUrl": url, "imageUrl": img})
    return out


# ---- The Goodfoot (thegoodfoot.com) -- WALLED, headless tier -----------------
# Cloudflare challenges every path on this site, REST API and iCal included
# (verified Sep 2026). The site runs WordPress + The Events Calendar, whose JSON
# API is the cleanest possible source -- so the headless fetcher clears the
# challenge on the homepage, then reads /wp-json/tribe/events/v1/events in the
# same browser session with the clearance cookie. Structured data, no HTML
# scraping, no fragile selectors.
#
# The `html` argument is ignored: this parser does its own fetch. It's the
# `walled` flag on the SOURCES entry that routes it here instead of fetch().
GOODFOOT_HOME = "https://www.thegoodfoot.com/"
GOODFOOT_API = ("https://www.thegoodfoot.com/wp-json/tribe/events/v1/events"
                "?per_page=50&start_date=now")

# Goodfoot has a music room downstairs and a pub upstairs; the pub's trivia and
# hangout nights come through the same API. Drop the recognizable pub-only
# formats. Comedy is deliberately NOT filtered: "Laugh Basement" is a real
# recurring stand-up night and belongs in the Comedy section, not the trash.
_GOODFOOT_NONMUSIC = re.compile(
    r"triviology|trivia|pub\s*quiz|upstairs\s*pub|bingo|karaoke|^closed\b|closed for", re.I)

# Nov 10 2026: the runner was challenged on all 5 attempts every day from
# Nov 6 while the site answered normally elsewhere. Attempts now rotate the
# door: the browser's own user agent (the fixed Chrome/128 one disagrees with
# the newer Chromium's client hints) and both hosts (thegoodfoot.com is the
# canonical one; www. redirects to it), with a longer wait. The entry page is
# the events list, so if the API is walled but the list cleared, its
# schema.org Event JSON-LD is read instead. A challenge page the runner
# ends on is saved to og/health/ with its title.
GOODFOOT_HOSTS = ("https://thegoodfoot.com", "https://www.thegoodfoot.com")
GOODFOOT_API_PATH = "/wp-json/tribe/events/v1/events?per_page=50&start_date=now"
GOODFOOT_LIST_PATH = "/events/list/"
# (host index, user agent: None = the browser's own, "fixed" = fetch_headless._UA)
_GOODFOOT_PLAN = ((0, None), (1, None), (0, "fixed"), (1, "fixed"), (0, None))


def _goodfoot_jsonld_events(page):
    """schema.org Events from The Events Calendar's list view, in the REST
    API's shape (title / start_date / url / image / cost / description)."""
    out = []
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page or "", re.S | re.I):
        try:
            data = json.loads(m.group(1).strip())
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if not isinstance(it, dict) or "Event" not in str(it.get("@type", "")):
                continue
            start = str(it.get("startDate") or "")
            if len(start) < 10:
                continue
            img = it.get("image")
            if isinstance(img, list):
                img = img[0] if img else ""
            if isinstance(img, dict):
                img = img.get("url") or ""
            offers = it.get("offers")
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            price = offers.get("price") if isinstance(offers, dict) else ""
            out.append({"title": it.get("name") or "",
                        # local wall-clock time as listed; the offset is dropped
                        "start_date": start[:10] + " " + (start[11:19] if len(start) >= 19 else ""),
                        "url": it.get("url") or "",
                        "image": {"url": img} if isinstance(img, str) and img else False,
                        "cost": f"${price}" if price not in (None, "", 0, "0") and str(price)[0].isdigit() else "",
                        "description": it.get("description") or ""})
    return out


def _goodfoot_price(cost):
    cost = clean(str(cost or ""))
    if not cost:
        return ""
    if re.fullmatch(r"\d+(\.\d\d)?", cost):
        cost = "$" + cost
    if re.search(r"^free$|^\$?0(\.00)?$", cost, re.I):
        return "Free"
    return cost if len(cost) <= 40 else ""


def goodfoot_rows(events, today):
    import html as _html
    nb, addr = VENUE_INFO.get("The Goodfoot", ("Buckman", "2845 SE Stark St"))
    out, seen = [], set()
    for ev in events:
        # The API returns entity-encoded titles ("&#038;"); decode here so the
        # intermediate file is clean rather than relying on a later pass.
        title = clean(_html.unescape(re.sub(r"<[^>]+>", "", ev.get("title") or "")))
        start = ev.get("start_date") or ""          # "2026-09-05 21:00:00"
        if not title or len(start) < 10:
            continue
        # Dec 21 2026: "upstairs pub" skips trivia and pool nights, but it also
        # hid New Year's Eve with the Soul Stew DJs. A DJ or band up there is
        # a show.
        probe = re.sub(r"(?i)upstairs\s*pub", " ", title) if re.search(r"(?i)\b(?:djs?|dj'?s|dj\u2019s|live|band)\b", title) else title
        if _GOODFOOT_NONMUSIC.search(probe):
            continue
        date = start[:10]
        tm = ""
        try:
            hh, mm = int(start[11:13]), int(start[14:16])
            # Educated guess: a "(9pm Doors)" title beats a midnight/morning
            # start (an all-day or unset time in the calendar).
            dm = re.search(r"\((\d{1,2})(?::(\d\d))?\s*(am|pm)\s*doors\)", title, re.I)
            if dm and hh < 11:
                hh = int(dm.group(1)) % 12 + (12 if dm.group(3).lower() == "pm" else 0)
                mm = int(dm.group(2) or 0)
            if hh >= 11 or dm:
                ampm = "AM" if hh < 12 else "PM"
                tm = f"{hh % 12 or 12}:{mm:02d} {ampm}"
        except (ValueError, IndexError):
            pass
        url = (ev.get("url") or GOODFOOT_HOME).split("?")[0]
        img = ""
        image = ev.get("image")
        if isinstance(image, dict):
            img = image.get("url") or ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        row = {"title": title, "venue": "The Goodfoot", "neighborhood": nb,
               "address": addr, "date": date, "time": tm,
               "venueUrl": url, "imageUrl": img}
        price = _goodfoot_price(ev.get("cost"))
        if price:
            row["price"] = price
        about = clean(_html.unescape(re.sub(r"<[^>]+>", " ", ev.get("description") or "")))
        if len(about) >= 20:
            row["about"] = about_cut(about)
        out.append(row)
    return out


def parse_goodfoot(html, today):
    from fetch_headless import fetch_headless_json, _UA as _FIXED_UA
    events = []
    tried = []   # per attempt, for the feed-health line (Sep 25 2026)
    last_challenge = ""
    for attempt, (hi, ua) in enumerate(_GOODFOOT_PLAN):
        host = GOODFOOT_HOSTS[hi]
        label = f"attempt {attempt + 1} ({host.split('//')[1]}, {'fixed' if ua else 'native'} UA)"
        pages = []
        data = None
        try:
            data = fetch_headless_json(host + GOODFOOT_LIST_PATH, host + GOODFOOT_API_PATH,
                                       wait_s=40, headed=True,
                                       ua=_FIXED_UA if ua else None, html_out=pages)
        except Exception as e:
            print(f"  note: Goodfoot {label} failed ({type(e).__name__})")
            title = re.search(r"title='([^']*)'", str(e))
            tried.append(f"{label}: {type(e).__name__}" + (f" [{title.group(1)[:40]}]" if title else ""))
            if getattr(e, "page_html", ""):
                last_challenge = e.page_html
        events = data.get("events", []) if isinstance(data, dict) else []
        if not events and pages:
            # The list page cleared but the API didn't answer with events.
            events = _goodfoot_jsonld_events(pages[0])
            if events:
                tried.append(f"{label}: {len(events)} events from the list page")
                break
        if events:
            if attempt:
                print(f"  note: Goodfoot cleared on attempt {attempt + 1}")
            tried.append(f"{label}: {len(events)} events")
            break
        if data is not None:
            tried.append(f"{label}: " + ("empty" if isinstance(data, dict) else "not JSON"))
        if attempt < len(_GOODFOOT_PLAN) - 1:
            import time as _t
            _t.sleep(15)
    if not events:
        snap, fetched = goodfoot_snapshot_events(today)
        if snap:
            events = snap
            age = (today - datetime.date.fromisoformat(fetched)).days
            tried.append(f"walled; {len(snap)} events from the web-reader snapshot of {fetched}")
            SNAPSHOT_NOTES["The Goodfoot"] = (
                f"Cloudflare walls the runner; listings come from the daily web-reader snapshot "
                f"(goodfoot_snapshot.json, fetched {fetched}, {age} day(s) old, goes stale after "
                f"{SNAPSHOT_MAX_AGE_DAYS}).")
    FETCH_NOTES["The Goodfoot"] = " \u00b7 ".join(tried)
    if not events and last_challenge:
        EARLY_STOP_PAGES["The Goodfoot"] = last_challenge
    return goodfoot_rows(events, today)


# ---- Web-reader snapshot (Nov 10 2026, Nick: "this is an ok fix for now") --
# Cloudflare's managed check walls GitHub's runner from The Goodfoot while the
# same calendar answers a normal web reader. The daily feed-health task reads
# the site's own .ics export with its web reader and writes the events here
# (goodfoot_snapshot.py does the conversion). It is used only when every live
# attempt is walled, only if it is at most SNAPSHOT_MAX_AGE_DAYS old, and only
# rows that look like the site's own data (thegoodfoot.com event URLs and
# uploads, real dates) get through. Past that age the venue scrapes 0 and the
# ordinary 7-day safety net takes over.
GOODFOOT_SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "goodfoot_snapshot.json")
SNAPSHOT_MAX_AGE_DAYS = 3
SNAPSHOT_NOTES = {}
_GF_EVENT_URL = re.compile(r"^https://(www\.)?thegoodfoot\.com/events/[a-z0-9-]+/?$")
_GF_IMG_URL = re.compile(r"^https://(www\.)?thegoodfoot\.com/wp-content/uploads/\S+\.(jpe?g|png|webp|gif)$", re.I)


def goodfoot_snapshot_events(today, path=None):
    try:
        data = json.load(open(path or GOODFOOT_SNAPSHOT))
        fetched = datetime.date.fromisoformat(data.get("fetched", ""))
    except Exception:
        return [], ""
    if not (0 <= (today - fetched).days <= SNAPSHOT_MAX_AGE_DAYS):
        return [], ""
    out = []
    for ev in data.get("events") or []:
        start = str(ev.get("start_date") or "")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", start) or start[:10] < today.isoformat():
            continue
        try:
            datetime.datetime.strptime(start, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        if not _GF_EVENT_URL.match(ev.get("url") or "") or not (ev.get("title") or "").strip():
            continue
        img = (ev.get("image") or {}).get("url", "") if isinstance(ev.get("image"), dict) else ""
        ev = dict(ev, image={"url": img} if _GF_IMG_URL.match(img) else False)
        out.append(ev)
    return out, fetched.isoformat()


# ---- Music Millennium (musicmillennium.com/InStore) -- WALLED, headless -----
# AWS WAF challenges every path (verified Sep 2026); the headless tier clears
# it. No JSON here -- the in-store list is a plain server-rendered table, which
# is fine because it's regular: a <th> date header ("Wednesday, September  9",
# no year, sometimes doubled spaces), then a <td colspan=4> title row, then a
# detail row carrying the /Event/N link. Times are NOT on the listing page and
# fetching each event page through Chromium isn't worth it for a record store,
# so time is left blank. Listening parties are kept: they're real in-store
# events for the same crowd.
MM_URL = "https://musicmillennium.com/InStore"
_MM_DATE = re.compile(r"(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+([A-Z][a-z]+)\s+(\d{1,2})")

def _mm_rows(page, today):
    soup = BeautifulSoup(page or "", "html.parser")
    nb, addr = VENUE_INFO.get("Music Millennium", ("Kerns", "3158 E Burnside St"))
    out, seen = [], set()
    date, title = "", ""
    for tr in soup.find_all("tr"):
        th = tr.find("th")
        if th:
            m = _MM_DATE.search(_normalize_ws(th.get_text()))
            if m and m.group(2)[:3] in MONTHS:
                mon = MONTHS[m.group(2)[:3]]
                date = f"{infer_year(mon, today)}-{mon:02d}-{int(m.group(3)):02d}"
            title = ""
            continue
        td = tr.find("td", attrs={"colspan": "4"})
        if td:
            title = clean(td.get_text())
            continue
        link = tr.find("a", href=re.compile(r"/Event/\d+"))
        if link and date and title:
            url = "https://musicmillennium.com" + link["href"]
            key = (date, title.lower())
            if key not in seen:
                seen.add(key)
                out.append({"title": title, "venue": "Music Millennium",
                            "neighborhood": nb, "address": addr, "date": date,
                            "time": "", "venueUrl": url, "imageUrl": ""})
            title = ""
    return out


# Dec 15 2026 (daily auto-repair): the Dec 15 build read 0 rows ("fetched OK
# but the parser found no events") a run after reading 10, while the web
# reader saw the normal 10-event table the same morning -- a WAF hiccup, not
# a new layout. og/health/ held no page for it, because this parser fetches
# for itself and never handed its page over. Now: an empty first read gets
# one more try in a WINDOWED browser after a short pause (the move that
# cleared The Goodfoot), a challenge page counts as a failed try, and when
# both come back empty the last page seen is saved to og/health/.
MM_RETRY_PAUSE_S = 10


def parse_musicmillennium(html, today, fetcher=None, pause_s=None):
    if fetcher is None:
        from fetch_headless import fetch_headless as fetcher
    pause_s = MM_RETRY_PAUSE_S if pause_s is None else pause_s
    last, notes = "", []
    for i, headed in enumerate((False, True)):
        if i:
            time.sleep(pause_s)
        try:
            page = fetcher(MM_URL, wait_s=30, headed=headed)
        except Exception as e:
            last = getattr(e, "page_html", "") or last
            notes.append(f"{'window' if headed else 'headless'}: {type(e).__name__}")
            continue
        rows = _mm_rows(page, today)
        notes.append(f"{'window' if headed else 'headless'}: {len(rows)} rows")
        if rows:
            EARLY_STOP_PAGES.pop("Music Millennium", None)
            if i:
                FETCH_NOTES["Music Millennium"] = " \u00b7 ".join(notes)
            return rows
        last = page or last
    FETCH_NOTES["Music Millennium"] = " \u00b7 ".join(notes)
    if last:
        EARLY_STOP_PAGES["Music Millennium"] = last
    return []


def parse_novapdx(html, today):
    # NOVA PDX (Buckman, 722 E Burnside) -- venue's own Webflow site, Tixr buy-links.
    # .b-venue holds the FULL date with year (e.g. 'June 14, 2026') -- parse directly, no year inference.
    soup = BeautifulSoup(html, "html.parser")
    venue = "NOVA PDX"
    nb, addr = VENUE_INFO.get(venue, ("Central Eastside", ""))
    shows = []
    seen = set()
    for item in soup.select(".w-dyn-item"):
        a = item.find("a", href=True)
        tixr = None
        for link in item.find_all("a", href=True):
            if "tixr.com" in link["href"]:
                tixr = link["href"]
                break
        if not tixr:
            continue
        te = item.select_one(".b-show")
        de = item.select_one(".b-venue")
        if not te or not de:
            continue
        title = clean(te.get_text())
        for pre in ("SOLD OUT", "CANCELLED", "CANCELED", "POSTPONED"):
            if title.upper().startswith(pre):
                title = clean(title[len(pre):].lstrip(" :-"))
        if not title:
            continue
        raw = clean(de.get_text())
        try:
            d = datetime.datetime.strptime(raw, "%B %d, %Y")
        except ValueError:
            continue
        date = d.strftime("%Y-%m-%d")
        if d.date() < today:
            continue
        img = item.find("img")
        image = ""
        if img and img.get("src", "").startswith("http"):
            image = img["src"]
        key = (venue, date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": "",
                      "venueUrl": tixr, "imageUrl": image})
    return shows


MCMENAMINS_BASE = "https://www.mcmenamins.com/to-do/live-music-events/music-event-calendar"
# McMenamins rooms via the music-event calendar. Crystal Ballroom(2)/Edgefield(3)/
# Grand Lodge(4) are intentionally OMITTED -- they already arrive via parse_monqui;
# including them here would double-list. Kennedy School (6) was previously skipped
# as "mostly non-music"; added Sep 2026 on Nick's call to accept some noise for the
# coverage -- and since this hits the MUSIC calendar specifically, the non-music
# events (movies, trivia) may not surface here at all. The other pubs stay skipped.
MCMENAMINS_VENUES = {
    "55": "White Eagle Saloon",
    "154": "Al's Den",
    "63": "Mission Theater",
    "6": "Kennedy School",
    "5": "McMenamins Hotel Oregon",                   # McMinnville; locationID from its page (Sep 21 2026)
    "152": "McMenamins Wilsonville Old Church & Pub",  # Wilsonville
    "46": "McMenamins Rock Creek Tavern",              # Hillsboro; Jan 1 2027 venue hunt (ids from the page's location filter)
}
# Fill-only rooms (Dec 29 2026, daily auto-repair): Crystal Ballroom's own
# McMenamins-promoted nights never reach Monqui or Ticketmaster -- the feed held
# 33 Crystal rows while Songkick and mcmenamins.com list 41 (missing: NYE Bash
# Dec 31, Fruition Jan 28, Osmani Garcia Feb 6, Trampled by Turtles Feb 19, Mike
# Gordon Feb 21, The Mary Wallopers Mar 30, Enjambre May 16, The Hellp May 18).
# These rows carry "_fill_only": build_shows keeps one only on a date where no
# other source has a row at that room, so every Monqui/Ticketmaster row and its
# slug stays exactly as it was (the double-listing the comment above warns of).
MCMENAMINS_FILL_VENUES = {
    "2": "Crystal Ballroom",
    # Jan 1 2027 venue hunt: these two came only from their big summer concerts (Monqui, Ticketmaster), so the free
    # music inside -- Edgefield's winery and ballroom, Grand Lodge's weekend bands -- was missing.
    "3": "McMenamins Edgefield",
    "4": "McMenamins Grand Lodge",
}
# Location 2 is the whole Crystal block (Ringlers, Lola's Room, the bars): the
# first build read 115 cards, the ballroom's own nights all linking
# crystalballroompdx.com/events/<id>, the rest (Music Bingo, Drag Karaoke, the
# Shamrock Irish nights, Dance Flashbacks) mcmenamins.com/events. Only the
# ballroom's own links are kept; Lola's Room has its own source. Building
# tours and the record fair are not shows.
# Edgefield and Grand Lodge are the other way round: the big concerts link their own sites and are already listed,
# the house nights link mcmenamins.com.
_MCM_HOUSE = re.compile(r"^https?://(www\.)?mcmenamins\.com/", re.I)
_MCM_FILL_KEEP = {"Crystal Ballroom": re.compile(r"^https?://(www\.)?crystalballroompdx\.com/", re.I),
                  "McMenamins Edgefield": _MCM_HOUSE, "McMenamins Grand Lodge": _MCM_HOUSE}
_MCM_FILL_SKIP = re.compile(r"history\s*&\s*art\s*tour|\brecord\s+show\b|\bbingo\b|\bhistory pub\b|\b(?:winery|makers|brewery|distillery) tour\b|"
                            r"\bkaraoke\b|\btrivia\b|\bline danc|\bmassage\b|\bwine social\b|\b(?:cider|beer|brew|wine)\s*fest|\bdinner\b|\bbrunch\b", re.I)
# Kennedy School is a pub/hotel whose music-calendar entries are mostly NOT
# music (the first live run was 8-of-10 non-music: building tours, bingo,
# OMSI Science Pub, a film networking night). Rather than pollute a live-music
# feed with "History & Art Tour", drop the recognizable non-music formats by
# title. Applied ONLY to Kennedy School -- White Eagle / Al's Den / Mission are
# music rooms and their entries are trusted as-is. Fragile by nature (a new
# non-music format slips through until it's added here); tune as they appear.
_MCM_NONMUSIC = {
    "Kennedy School": re.compile(
        r"history\s*&\s*art\s*tour|art\s*tour|\btour\b|bingo|science\s*pub|"
        r"\bfilm\b|networking|trivia|showcase|pub\s*quiz|movie|screening",
        re.I),
}
# House comedy/spoken-word nights (Al's Den runs them most nights; cards carry
# no type). Nick: "any sniff of comedy needs to go in the appropriate bin".
_MCM_COMEDY = re.compile(r"comedy|comedian|stand[- ]?up|fresh faces showcase|off the cuff|"
                         r"\bbyo story\b|^chapters\b|storytell|true crime stories|improv", re.I)
_MCM_PROP_CTRL = "ctl00$MainContent$propertyfilters"


def _mcmenamins_session_get(session, url):
    """GET that seeds the ASP.NET session. The postback below ONLY returns 200 if the
    POST carries the ASP.NET_SessionId + __AntiXsrfToken cookies set by THIS GET and the
    VIEWSTATE tokens from the SAME response -- a bare POST (no shared session) returns
    HTTP 500. So we do GET+POST inside one requests.Session rather than reusing the
    harness's cookie-less fetch()."""
    r = session.get(url, headers={"User-Agent":
        "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"}, timeout=30)
    r.raise_for_status()
    return r.text


def _mcmenamins_filter_html(session, token_html, vid):
    """Replay the location-filter __doPostBack. We must POST the form's COMPLETE hidden
    input set -- __VIEWSTATE, __VIEWSTATEGENERATOR, __EVENTVALIDATION AND every other
    hidden field (__LASTFOCUS, filterdate, startDate, endDate, code, edl/sdl, ...);
    a partial set 500s. __EVENTTARGET is the location <select> control; its value is the
    venue id. token_html + session cookies must come from the same preceding GET."""
    soup = BeautifulSoup(token_html, "html.parser")
    form = {}
    for inp in soup.select("input"):
        name = inp.get("name")
        if name:
            form[name] = inp.get("value") or ""
    form["__EVENTTARGET"] = _MCM_PROP_CTRL
    form["__EVENTARGUMENT"] = ""
    form[_MCM_PROP_CTRL] = vid
    r = session.post(MCMENAMINS_BASE, data=form, headers={"User-Agent":
        "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"}, timeout=30)
    r.raise_for_status()
    return r.text


def _mcmenamins_scroll_html(session, vid, page_size=250):
    """The full list for one venue. The filter postback renders page one of
    ten and a pagination widget that reads `items:N`; each further page is a
    POST to getScrollEvents.aspx -- the same endpoint the widget's
    getPageData() calls. It honours pageSize: asked for 100 with start=1 it
    returned all 61 of White Eagle's events in one fragment (2026-09-15).
    Same card markup as the postback page. Session must be the one that
    just posted the location filter."""
    url = MCMENAMINS_BASE.rsplit("/", 1)[0] + "/getScrollEvents.aspx"
    r = session.post(url, data={"start": 1, "t": "0", "s": "2", "pageSize": page_size,
                                "location": vid, "startDate": ""},
                     headers={"User-Agent": "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)",
                              "X-Requested-With": "XMLHttpRequest", "Referer": MCMENAMINS_BASE},
                     timeout=30)
    r.raise_for_status()
    return r.text


_PROCESS_MON = {m: i for i, m in enumerate(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}


def parse_process(html, today):
    """Process (processpdx.club) -- electronic club, 5040 SE Milwaukie.
    Webflow schedule: div.pricing-card-two per event with .showday /
    .showdate ("Sep 19", no year) / .text-block-3 ("10pm - 4am", often
    empty) / .showname / .showartists, and a Resident Advisor ticket link.
    The title is the event name; the artists ride along after a dash so a
    card reads "Acid Cult -- Octo Octa, Phreaker Fighter, ...". Year is
    inferred from the month (they list a month or two out). Club nights:
    21+ per RA listings, no time when the card has none."""
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get("Process", ("Sellwood-Moreland", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for card in soup.select("div.pricing-card-two"):
        name = card.select_one(".showname"); dt = card.select_one(".showdate")
        if not (name and dt):
            continue
        m = re.match(r"([A-Z][a-z]{2})\s+(\d{1,2})", dt.get_text(" ", strip=True))
        if not m or m.group(1) not in _PROCESS_MON:
            continue
        mon, day = _PROCESS_MON[m.group(1)], int(m.group(2))
        try:
            d = datetime.date(infer_year(mon, today), mon, day)
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        title = clean(name.get_text(" "))
        artists = card.select_one(".showartists")
        arts = clean(artists.get_text(" ")) if artists else ""
        if arts and arts.lower() != title.lower():
            title = f"{title} \u2014 {arts}"
        tm = ""
        tb = card.select_one(".text-block-3")
        if tb:
            mt = re.match(r"\s*(\d{1,2}(?::\d{2})?\s*[ap]m)", tb.get_text(" ", strip=True), re.I)
            if mt:
                tm = to_time(mt.group(1))
        a = card.select_one("a[href]")
        url = a["href"] if a and a.get("href", "").startswith("http") else "https://www.processpdx.club/"
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Process", "neighborhood": nb, "address": addr,
                    "date": d.isoformat(), "time": tm, "venueUrl": url, "imageUrl": "", "age": "21+"})
    return out


_REALM_DAY = re.compile(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)?\s*([A-Z][a-z]{2})\s+(\d{1,2})\b")
_REALM_MULTI = re.compile(r"\b([A-Z]{3})\s+(\d{1,2})\s*\+\s*([A-Z]{3})\s+(\d{1,2})\b", re.I)


def _realm_poster(it):
    """First real poster URL on a Realm card. Nov 20 2026: every live Realm
    row had come through without a poster since at least Nov 8 while the
    Sep capture had one per card -- a lazy-load placeholder in src (data: URI
    or a 1x1 gif) beats data-src under the old src-first read. Check the
    lazy attributes first, then srcset, src, the <noscript> copy and any
    inline background-image; skip data: URIs and the site logo."""
    cands = []
    for im in it.select("img"):
        for k in ("data-src", "data-lazy-src", "data-original", "data-srcset", "srcset", "src"):
            v = (im.get(k) or "").strip()
            if v:
                cands.append(v.split(",")[0].split()[0] if "srcset" in k else v)
    for ns in it.select("noscript"):
        cands += re.findall(r'src=["\']([^"\']+)', ns.decode_contents())
    for el in [it] + it.select("[style]"):
        m = re.search(r"background-image\s*:\s*url\(['\"]?([^'\")]+)", el.get("style") or "")
        if m:
            cands.append(m.group(1))
    for c in cands:
        c = c.strip()
        if c.startswith("//"):
            c = "https:" + c
        if c.startswith("http") and "LOGO" not in c.upper().split("/")[-1]:
            return c
    return ""


def parse_realm(html, today):
    """Realm (realmpdx.com, 615 SE Alder) -- electronic club. Elementor
    "ue-event-list-item" per event: .ue-event-list-item-details-title, then
    an attributes line that is the genre plus the date ("HOUSE Sat  Sep 19").
    No time on the listing; doors are late and vary, so time stays blank.
    A run of nights reads "NOV 6 + NOV 7" or "DEC 31 + JAN 1" -- each night
    becomes its own row. Ticket links go to the venue's own page or its
    ticketer. 21+ per the venue. Behind the same TLS-handshake firewall as
    Kelly's, so this source is on the "tls" tier."""
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get("Realm", ("Central Eastside", ""))
    horizon = today + datetime.timedelta(days=200)
    for it in soup.select("div.ue-event-list-item"):
        t = it.select_one(".ue-event-list-item-details-title")
        at = it.select_one(".ue-event-list-item-details-attributes")
        if not (t and at):
            continue
        title = clean(t.get_text(" "))
        if not title:
            continue
        txt = at.get_text(" ", strip=True)
        dates = []
        mm = _REALM_MULTI.search(txt)
        if mm:
            for mon_s, day_s in ((mm.group(1), mm.group(2)), (mm.group(3), mm.group(4))):
                mon = MONTHS.get(mon_s[:3].title())
                if mon:
                    dates.append((mon, int(day_s)))
        else:
            md = _REALM_DAY.search(txt)
            if md and MONTHS.get(md.group(1)):
                dates.append((MONTHS[md.group(1)], int(md.group(2))))
        if not dates:
            continue
        a = it.select_one(".ue-event-list-item-details-cta a[href]")
        url = a["href"] if a and a.get("href", "").startswith("http") else "https://realmpdx.com/events/"
        img = _realm_poster(it)
        # A run can straddle New Year, so infer each night's year on its own.
        for mon, day in dates:
            try:
                d = datetime.date(infer_year(mon, today), mon, day)
            except ValueError:
                continue
            if not (today <= d <= horizon):
                continue
            key = (d.isoformat(), title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": title, "venue": "Realm", "neighborhood": nb, "address": addr,
                        "date": d.isoformat(), "time": "", "venueUrl": url,
                        "imageUrl": img if img.startswith("http") else "", "age": "21+"})
    return out


def parse_havalina(html, today):
    # Havalina (havalinapdx.com), St. Johns - Squarespace events collection.
    # /events?format=json gives an "upcoming" list with epoch-ms startDate
    # (UTC), paginated ~30 items per page via pagination.nextPageUrl. The
    # previous version only ever read page 1, which is why the calendar
    # topped out around 25 days out. This follows nextPageUrl until either
    # the feed says there's no more, or a page's first item (items are
    # date-ordered) is already past our horizon, so a normal run costs only
    # as many requests as the horizon actually needs.
    out, seen = [], {}
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    nb, addr = VENUE_INFO.get("Havalina", ("St. Johns", ""))
    MAX_PAGES = 12   # backstop; a normal 120-day horizon needs far fewer

    def _consume(data):
        for e in data.get("upcoming", []):
            sd = e.get("startDate")
            if not sd:
                continue
            dt = datetime.datetime.fromtimestamp(sd / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT)
            d = dt.date()
            if not (lower <= d <= horizon):
                continue
            date = d.isoformat()
            tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
            title = clean(e.get("title") or "").replace("&amp;", "&")
            title = re.sub(r"\s+", " ", title).strip()
            if not title:
                continue
            fu = e.get("fullUrl") or ""
            url = ("https://havalinapdx.com" + fu) if fu.startswith("/") else (fu or "https://havalinapdx.com/events")
            key = (date, title.lower())
            if key in seen:
                continue
            seen[key] = 1
            out.append({"title": title, "venue": "Havalina",
                        "neighborhood": nb, "address": addr,
                        "date": date, "time": tm, "venueUrl": url, "imageUrl": (e.get("assetUrl") or "")})

    try:
        data = json.loads(html)
        _consume(data)
        pag = data.get("pagination") or {}
        page_url = pag.get("nextPageUrl") if pag.get("nextPage") else None
        pages = 1
        while page_url and pages < MAX_PAGES:
            full_url = ("https://havalinapdx.com" + page_url) if page_url.startswith("/") else page_url
            if "format=json" not in full_url:
                full_url += ("&" if "?" in full_url else "?") + "format=json"
            page_data = json.loads(fetch(full_url))
            pages += 1
            up = page_data.get("upcoming", [])
            if not up:
                break
            first_sd = up[0].get("startDate")
            if first_sd:
                first_d = datetime.datetime.fromtimestamp(first_sd / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT).date()
                if first_d > horizon:
                    break
            _consume(page_data)
            pag = page_data.get("pagination") or {}
            page_url = pag.get("nextPageUrl") if pag.get("nextPage") else None
    except Exception as e:
        print(f"  WARN: havalina parser aborted: {type(e).__name__}: {e}")

    out.sort(key=lambda s: (s["date"], s["time"], s["title"]))
    return out
def parse_starday(ics, today):
    # Starday Tavern (stardaytavern.com), Foster-Powell / aka Genghis
    # Records. The WordPress homepage embeds a public Google Calendar iframe;
    # the events live in that calendar public .ics feed (basic.ics), which we
    # fetch directly. DTSTART is UTC (Z), TZID=, or VALUE=DATE (all-day).
    # Many events are recurring (RRULE) -- we expand each rule into its
    # individual dated occurrences inside the today->horizon window, honoring
    # UNTIL/COUNT and EXDATE, rather than emitting only the literal DTSTART.
    from dateutil import rrule as _rrule
    out, seen = [], {}
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    nb, addr = VENUE_INFO.get("Starday Tavern", ("Foster-Powell", ""))
    # unfold RFC5545 line folding (continuation lines begin with a space/tab)
    text = (ics or "").replace("\r\n", "\n").replace("\n ", "").replace("\n\t", "")

    def _unescape(t):
        # RFC5545 TEXT escapes use a SINGLE backslash: \, \; \n \\
        # Process the literal "\\" first via a placeholder so it does not
        # interfere with the comma/semicolon/newline replacements.
        t = t.replace("\\\\", "\x00")
        t = t.replace("\\,", ",").replace("\\;", ";")
        t = t.replace("\\n", " ").replace("\\N", " ")
        return t.replace("\x00", "\\")

    def _local(y, mo, da, hh, mi, isZ):
        # Return a naive Pacific-local datetime for the given wall fields.
        if isZ:
            return datetime.datetime(y, mo, da, hh, mi, tzinfo=datetime.timezone.utc).astimezone(_ASP_PDT).replace(tzinfo=None)
        # TZID=America/Los_Angeles or floating: already Pacific-local
        return datetime.datetime(y, mo, da, hh, mi)

    def _parse_dt(val):
        m = re.match(r"(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?", val)
        if not m:
            return None, None
        y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4) is None:
            # all-day (VALUE=DATE): date only, no reliable time
            return datetime.datetime(y, mo, da, 0, 0), True
        return _local(y, mo, da, int(m.group(4)), int(m.group(5)), m.group(7) == "Z"), False

    for block in text.split("BEGIN:VEVENT")[1:]:
        block = block.split("END:VEVENT")[0]
        ms = re.search(r"\nSUMMARY(?:;[^:]*)?:(.*)", block)
        md = re.search(r"\nDTSTART([^:\n]*):([0-9TZ]+)", block)
        if not (ms and md):
            continue
        base, all_day = _parse_dt(md.group(2))
        if base is None:
            continue

        raw_title = ms.group(1).strip()
        title = clean(_unescape(raw_title).replace("&amp;", "&"))
        title = re.sub(r"\s+", " ", title).strip()
        if not title:
            continue

        # Build the list of occurrence datetimes for this event.
        rr = re.search(r"\nRRULE:(.*)", block)
        if rr:
            rulestr = rr.group(1).strip()
            # rrulestr needs UNTIL in the same (naive-local) frame as dtstart;
            # the feed stores UNTIL in UTC (trailing Z), so convert it.
            def _fix_until(mm):
                um = re.match(r"(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?", mm.group(1))
                if not um:
                    return mm.group(0)
                uy, umo, uda = int(um.group(1)), int(um.group(2)), int(um.group(3))
                if um.group(4) is None:
                    return "UNTIL=%04d%02d%02d" % (uy, umo, uda)
                ul = _local(uy, umo, uda, int(um.group(4)), int(um.group(5)), um.group(7) == "Z")
                return "UNTIL=%04d%02d%02dT%02d%02d00" % (ul.year, ul.month, ul.day, ul.hour, ul.minute)
            rulestr = re.sub(r"UNTIL=([0-9TZ]+)", _fix_until, rulestr)
            try:
                rule = _rrule.rrulestr(rulestr, dtstart=base)
                win_s = datetime.datetime.combine(lower, datetime.time.min)
                win_e = datetime.datetime.combine(horizon, datetime.time.max)
                occ_dts = list(rule.between(win_s, win_e, inc=True))
            except Exception:
                occ_dts = [base]
        else:
            occ_dts = [base]

        # EXDATE: collect excluded dates/datetimes to skip.
        ex_dates = set()
        for exm in re.finditer(r"\nEXDATE([^:\n]*):([^\n]*)", block):
            for tok in exm.group(2).split(","):
                em = re.match(r"(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?", tok.strip())
                if not em:
                    continue
                ey, emo, eda = int(em.group(1)), int(em.group(2)), int(em.group(3))
                ex_dates.add((ey, emo, eda))
                if em.group(4) is not None:
                    el = _local(ey, emo, eda, int(em.group(4)), int(em.group(5)), em.group(7) == "Z")
                    ex_dates.add((el.year, el.month, el.day, el.hour, el.minute))

        for occ in occ_dts:
            if (occ.year, occ.month, occ.day) in ex_dates:
                continue
            if (occ.year, occ.month, occ.day, occ.hour, occ.minute) in ex_dates:
                continue
            d = occ.date()
            if not (lower <= d <= horizon):
                continue
            tm = "" if all_day else "%d:%02d %s" % (occ.hour % 12 or 12, occ.minute, "AM" if occ.hour < 12 else "PM")
            date = d.isoformat()
            key = (date, title.lower())
            if key in seen:
                continue
            seen[key] = 1
            row = {"title": title, "venue": "Starday Tavern",
                   "neighborhood": nb, "address": addr,
                   "date": date, "time": tm,
                   "venueUrl": "https://www.stardaytavern.com/", "imageUrl": ""}
            mdesc = re.search(r"\nDESCRIPTION(?:;[^:]*)?:(.*)", block)
            ab = about_text(_unescape(mdesc.group(1)), title) if mdesc else ""
            if ab:
                row["about"] = ab
            out.append(row)
    return out


def parse_mcmenamins(html, today):
    # McMenamins' calendar is custom ASP.NET WebForms (NEW pattern): no JSON API, and a
    # plain GET yields only ~9 "today" events. Per-venue lists live behind an ASP.NET
    # __doPostBack on the location <select>. We open our OWN requests.Session (the passed
    # `html` came from a cookie-less fetch and cannot drive the postback), GET once to
    # seed session cookies + VIEWSTATE, then postback per target venue id and parse the
    # server-rendered cards. Crystal Ballroom(2)/Edgefield(3)/Grand Lodge(4) are omitted
    # on purpose -- they already arrive via parse_monqui (including them double-lists).
    out, seen = [], set()
    try:
        session = requests.Session()
        token_html = _mcmenamins_session_get(session, MCMENAMINS_BASE)
    except Exception as e:
        print(f"  WARN: McMenamins seed GET failed: {e}")
        return out
    fill_ids = set(MCMENAMINS_FILL_VENUES)
    for vid, vname in list(MCMENAMINS_VENUES.items()) + list(MCMENAMINS_FILL_VENUES.items()):
        try:
            page = _mcmenamins_filter_html(session, token_html, vid)
        except Exception as e:
            print(f"  WARN: McMenamins postback failed for {vname} ({vid}): {e}")
            continue
        # The postback is page one of ten. Every McMenamins room in the feed
        # stopped ~10 shows / two weeks out for that reason (White Eagle 10
        # of 61, found 2026-09-15 via the Ticketmaster comparison). Ask the
        # scroll endpoint for the whole list; keep page one if that fails.
        try:
            try:
                full = _mcmenamins_scroll_html(session, vid)
            except Exception:
                # 250 (Nov 30 2026: Al's Den filled a 100-row page by Feb 17);
                # if the endpoint ever balks at that, the old 100 still works.
                full = _mcmenamins_scroll_html(session, vid, page_size=100)
            if full.count("tm-panel-card") >= page.count("tm-panel-card"):
                page = full
        except Exception as e:
            print(f"  WARN: McMenamins scroll failed for {vname} ({vid}); using page one: {e}")
        VENUE_PAGES[vname] = page   # for og/health coverage captures
        soup = BeautifulSoup(page, "html.parser")
        nb, addr = VENUE_INFO.get(vname, ("", ""))
        for card in soup.select("div.tm-panel-card.event"):
            # Ticketed shows link /events/<id>-<slug>; the room's own house
            # nights link a relative venueevent.aspx?id=N. Only the first were
            # read, so Al's Den showed 11 of ~100 listings (Nov 30 2026 coverage
            # capture: Dead in the Den, Josh Cole Band, NYE, the comedy nights).
            a = card.find("a", href=lambda x: x and ("/events/" in x or "venueevent.aspx" in x.lower()))
            if not a:
                continue
            # title = first uk-panel-title; date = uk-panel-title inside tm-card-content
            th = card.select_one("h3.uk-panel-title")
            title = clean(th.get_text(" ", strip=True)) if th else ""
            title = re.sub(r"\^?(SOLD OUT|CANCELL?ED|MOVED TO)[:\s\*].*$", "",
                           title, flags=re.I).strip()
            content = card.select_one("div.tm-card-content")
            dh = content.select_one("h3.uk-panel-title") if content else None
            date_txt = dh.get_text(" ", strip=True) if dh else ""
            tm = card.select_one("p.uk-panel-time")
            time_txt = tm.get_text(" ", strip=True) if tm else ""
            m = re.search(r"([A-Z][a-z]{2})[a-z]*\s+(\d{1,2})", date_txt)
            if not m or not title:
                continue
            mon = MONTHS.get(m.group(1))
            if not mon:
                continue
            # Not infer_year(): this list holds upcoming nights only, a year out. On Jan 1 2027 its "December 11"
            # at the Kennedy School was Dec 2027, as the event page (280098) prints.
            yr = today.year + 1 if mon < today.month else today.year
            try:
                date = datetime.date(yr, mon, int(m.group(2))).isoformat()
            except ValueError:
                continue
            tm_str = start_time(time_txt)       # show time, not doors; start of a range
            href = a.get("href") or ""
            url = ("https://www.mcmenamins.com" + href) if href.startswith("/") else \
                _urljoin(MCMENAMINS_BASE, href)   # relative venueevent.aspx, as a browser resolves it
            # Real art is the teaser div background-image; the <img> is a blank.gif
            # placeholder. cloudfront "genericimage" = no real art -> "".
            img = ""
            teaser = card.select_one("div.uk-panel-teaser")
            if teaser and teaser.get("style"):
                im = re.search(r"url\(([^)]+)\)", teaser["style"])
                if im:
                    cand = im.group(1).strip("'\"")
                    if "genericimage" not in cand:
                        img = cand
            key = (vname, date, title.lower())
            if key in seen:
                continue
            seen.add(key)
            nonmusic = _MCM_NONMUSIC.get(vname)
            if nonmusic and nonmusic.search(title):
                continue
            row = {"title": title, "venue": vname, "neighborhood": nb,
                        "address": addr, "date": date, "time": tm_str,
                        "venueUrl": url, "imageUrl": img,
                        # The card says it in words: "21 and over at White
                        # Eagle", "Minors welcome until 8pm; 21 and over after".
                        # The conservative reader, same as everywhere else.
                        "age": _age_in_text(card.get_text(" "))}
            if _MCM_COMEDY.search(title):
                row["contentType"] = "comedy"
            if vid in fill_ids:
                keep = _MCM_FILL_KEEP.get(vname)
                if (keep and not keep.match(url)) or _MCM_FILL_SKIP.search(title):
                    continue
                row["_fill_only"] = True
            out.append(row)
    return out



def fetch_tls(url, timeout=30, impersonate="chrome"):
    """Fetch with Chrome's TLS fingerprint, no browser.

    Some firewalls block on the TLS handshake, not the headers: Python's
    requests looks nothing like Chrome at the connection level, so every
    request gets the block page no matter what User-Agent it sends, while
    a real Chrome passes. curl_cffi speaks Chrome's handshake. Kelly's
    Olympian (2026-09-16): plain requests 403 on every URL, curl_cffi 200
    on all of them -- including the Tribe REST API, so the site moved from
    the headless tier to this one and got its structured source back.

    Sits between browser-headers and Playwright in the bot-wall order."""
    from curl_cffi import requests as cr
    r = cr.get(url, impersonate=impersonate, timeout=timeout,
               headers={"Accept-Language": "en-US,en;q=0.9"})
    # A challenge served with a 200 used to reach the parser as "a page with
    # no events" (Sep 25 2026: Kelly's and Realm, both "loaded but found
    # nothing" on the same build). Call it what it is.
    why = _challenged(r)
    if why:
        e = ChallengeError(f"challenge {why} from {url}")
        e.status, e.body = r.status_code, r.text or ""
        raise e
    if r.status_code >= 400:
        # Nov 26 2026: Talent Club went to 0 with every tier reading just
        # "HTTPError", so the repair run couldn't tell a 404 (page moved) from
        # a 5xx (server down). Name the status and keep the body for og/health/.
        raise TLSHTTPError(r.status_code, url, r.text or "")
    return r.text


class TLSHTTPError(Exception):
    """A TLS-tier fetch that came back 4xx/5xx (not a challenge)."""
    def __init__(self, status, url, body=""):
        super().__init__(f"HTTP {status} from {url}")
        self.status, self.body = status, body


def _tls_why(e):
    """Health-note label for a failed TLS fetch: the class name, plus the
    HTTP status when there is one ("HTTPError 404", "ChallengeError 403")."""
    name = "HTTPError" if isinstance(e, TLSHTTPError) else type(e).__name__
    st = getattr(e, "status", None)
    return f"{name} {st}" if st else name


# What each fetch tier got, per source, this run -- "chrome: ChallengeError ·
# safari: ChallengeError · browser: 0 rows". Lands on the feed-health line for
# a venue that scraped 0 (Sep 25 2026: Kelly's and Realm were 0 on the runner
# and fine from the Codespace, and the report couldn't say which tier failed).
FETCH_NOTES = {}


def tls_rows(src, url, today):
    """TLS tier with fallbacks (Sep 25 2026): Chrome handshake, Safari
    handshake, then a windowed browser (the tier that clears The Goodfoot).
    Sep 29 2026: the runner's challenge flaps within hours, so if all fail the
    handshakes get one more round after a pause; the browser tier is windowed
    for plain pages too (Realm's ran headless) and names its exception.
    Sources marked may_be_empty stop after the handshakes -- Dec 25 2026:
    only when a handshake read a real page that held nothing ("0 events").
    When both handshakes were walled, the browser still gets its turn, and
    a may_be_empty source whose browser page reads empty stops there (the
    Elks' "One moment" check is cleared only by the windowed browser, and
    its lodge calendar often has no band night on it)."""
    tried = []

    def handshakes(tag=""):
        for imp in ("chrome", "safari"):
            try:
                rows = src["parser"](fetch_tls(url, impersonate=imp), today) or []
                if rows:
                    if imp != "chrome" or tag:
                        print(f"  note: {src['name']}: cleared with the {imp} handshake{tag}")
                        FETCH_NOTES[src["name"]] = " \u00b7 ".join(tried + [f"{imp}{tag}: {len(rows)} rows"])
                    return rows
                why = "0 events"
            except Exception as e:
                # Dec 20 2026: a month page the source expects to 404 (Spare
                # Room's next month) goes back to the caller as an ordinary
                # 404 so it is noted quietly, not walked through the browser
                # tier and a 30-second retry round.
                if isinstance(e, TLSHTTPError) and e.status == 404 and url in src.get("optional_urls", ()):
                    raise
                why = _tls_why(e)
                if getattr(e, "body", ""):
                    # The page the runner was served, for og/health/.
                    EARLY_STOP_PAGES[src["name"]] = e.body
            tried.append(f"{imp}{tag}: {why}")
            print(f"  note: {src['name']}: {imp} handshake{tag} gave {why}")
        return []

    rows = handshakes()
    if rows:
        EARLY_STOP_PAGES.pop(src["name"], None)
        return rows
    if src.get("may_be_empty") and any(t.endswith(": 0 events") for t in tried):
        FETCH_NOTES[src["name"]] = " \u00b7 ".join(tried)
        EARLY_STOP_PAGES.pop(src["name"], None)
        return []
    from fetch_headless import fetch_headless, fetch_headless_json
    try:
        if "/wp-json/" in url:
            home = url.split("/wp-json/")[0] + "/"
            data = fetch_headless_json(home, url, headed=True)
            text = json.dumps(data) if data else ""
        else:
            text = fetch_headless(url, headed=True)
        rows = src["parser"](text, today) or []
        tried.append(f"browser: {len(rows)} rows" if text else "browser: no page")
        print(f"  note: {src['name']}: browser fallback got {len(rows)} rows")
        if text and not rows:
            # Nov 29 2026: Realm's browser tier read "0 rows" two nights running
            # and og/health/ only ever held the handshake's meta-refresh, so the
            # repair run couldn't see what the browser was actually served.
            # Keep the browser's page as the capture instead.
            EARLY_STOP_PAGES[src["name"]] = "<!-- browser tier page -->\n" + text
    except Exception as e:
        rows = []
        if getattr(e, "page_html", ""):
            EARLY_STOP_PAGES[src["name"]] = "<!-- browser tier page (challenge) -->\n" + e.page_html
        tried.append(f"browser: {type(e).__name__}")
        print(f"  note: {src['name']}: browser fallback gave {type(e).__name__}: {e}")
    if rows:
        FETCH_NOTES[src["name"]] = " \u00b7 ".join(tried)
        EARLY_STOP_PAGES.pop(src["name"], None)
        return rows
    if src.get("may_be_empty") and tried and tried[-1].startswith("browser: 0 rows"):
        # The browser got past the wall and the page holds nothing: quiet.
        FETCH_NOTES[src["name"]] = " \u00b7 ".join(tried)
        EARLY_STOP_PAGES.pop(src["name"], None)
        return []
    time.sleep(TLS_RETRY_PAUSE_S)
    rows = handshakes(" retry")
    if not rows and src.get("walled_alt"):
        # Dec 25 2026: a second door for a page the runner is walled from
        # (Hopworks' Popmenu page went behind Cloudflare; its Eventbrite
        # organizer page lists the same nights). Read only after every
        # tier above failed, through the source's own parser.
        for alt in src["walled_alt"]:
            try:
                rows = src["parser"](fetch(alt), today) or []
                why = f"{len(rows)} rows"
            except Exception as e:
                rows, why = [], type(e).__name__
            host = re.sub(r"^https?://(www\.)?", "", alt).split("/")[0]
            tried.append(f"walled; {why} from {host}")
            print(f"  note: {src['name']}: walled; second door {alt} gave {why}")
            if rows:
                break
    snap_used = False
    if not rows and src.get("snapshot"):
        rows, fetched = web_snapshot_rows(src, today)
        if rows:
            snap_used = True
            tried.append(f"walled; {len(rows)} rows from the web-reader snapshot of {fetched}")
            venue = src["name"].split(" (")[0]
            age = (today - datetime.date.fromisoformat(fetched)).days
            SNAPSHOT_NOTES[venue] = (
                f"Cloudflare walls the runner; listings come from the web-reader snapshot "
                f"({src['snapshot']}, fetched {fetched}, {age} day(s) old, goes stale after "
                f"{SNAPSHOT_MAX_AGE_DAYS}).")
    if not rows or snap_used or (rows and tried and tried[-1].startswith("walled; ")):
        FETCH_NOTES[src["name"]] = " \u00b7 ".join(tried)
    if rows:
        EARLY_STOP_PAGES.pop(src["name"], None)
    return rows


# ---- Web-reader snapshots for other walled pages (Dec 12 2026) -------------
# Same stopgap as The Goodfoot's (Nick, Nov 10: "an ok fix for now"), for
# plain-HTML sources: a source names "snapshot": "snapshots/<slug>.html", a
# copy of the venue's own listing as the daily feed-health task's web reader
# saw it, first line "<!-- fetched: YYYY-MM-DD; source: ... -->". Used only
# after every live tier is walled, only while at most SNAPSHOT_MAX_AGE_DAYS
# old, and through the source's own parser (rows must carry the venue name).
_SNAP_HEAD = re.compile(r"<!--\s*fetched:\s*(\d{4}-\d\d-\d\d)")


def web_snapshot_rows(src, today, path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), src["snapshot"])
    try:
        html = open(path, encoding="utf-8").read()
        m = _SNAP_HEAD.match(html)
        fetched = datetime.date.fromisoformat(m.group(1))
    except Exception:
        return [], ""
    if not (0 <= (today - fetched).days <= SNAPSHOT_MAX_AGE_DAYS):
        return [], ""
    venue = src["name"].split(" (")[0]
    try:
        rows = [r for r in (src["parser"](html, today) or []) if r.get("venue") == venue]
    except Exception:
        return [], ""
    return rows, fetched.isoformat()


# Pause before tls_rows' second round of handshakes (~1 min for two venues).
TLS_RETRY_PAUSE_S = 30


def parse_kellys_olympian(html_text, today):
    # Kelly's Olympian (kellysolympian.com), Downtown. Oct 27 2026: the bar
    # reopened on a rebuilt site; the WordPress events feed (and every
    # /show/<slug>/ page it linked) is gone. The new /shows page is
    # server-rendered: one <article> per show -- poster <img>, "OCT 27" (no
    # year), "Tuesday · 7:30 PM", <h3> title, a red badge for Postponed or
    # Cancelled, an italic lineup line, a blurb, the price and an Eventbrite
    # Tickets link (or a disabled RSVP button). There are no per-show pages,
    # so venueUrl is the calendar and the Eventbrite link is ticketUrl.
    from urllib.parse import urljoin
    base = "https://kellysolympian.com/shows"
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    nb, addr = VENUE_INFO.get("Kelly's Olympian", ("Downtown", ""))
    soup = BeautifulSoup(html_text or "", "html.parser")
    for art in soup.find_all("article"):
        h3 = art.find("h3")
        title = re.sub(r"\s+", " ", clean(h3.get_text(" ", strip=True))).strip() if h3 else ""
        if not title:
            continue
        badge = " ".join(s.get_text(" ", strip=True) for s in h3.parent.find_all("span"))
        if re.search(r"postpon|cancel|resched", badge, re.I):
            continue
        m = None
        for div in art.find_all("div"):
            m = re.match(r"([A-Za-z]{3})\s+(\d{1,2})$", div.get_text(" ", strip=True))
            if m and m.group(1).title() in MONTHS:
                break
            m = None
        if not m:
            continue
        mon, day = MONTHS[m.group(1).title()], int(m.group(2))
        try:
            d = datetime.date(infer_year(mon, today), mon, day)
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        # "Tuesday · 7:30 PM": the time is the part after the dot.
        tm = ""
        for div in art.find_all("div"):
            t = div.get_text(" ", strip=True)
            if "\u00b7" in t and len(t) < 40:
                tm = start_time(t.split("\u00b7", 1)[1]) or ""
                break
        # Educated guess (Oct 21 2026 rule): nothing here starts before
        # noon, so a stray "8:00 AM" is the evening.
        mt = re.match(r"(\d{1,2}):(\d{2}) AM$", tm)
        if mt and 1 <= int(mt.group(1)) <= 10:
            tm = "%d:%s PM" % (int(mt.group(1)), mt.group(2))
        paras = [p.get_text(" ", strip=True) for p in art.find_all("p")]
        lineup = paras[0] if paras else ""
        blurb = " ".join(paras[1:])
        # "with SIG HENRY, LUCAS GUNN..." / "Featuring Kemi Badu, ..." names
        # the bill, so it rides on the title for artist search; a guest
        # host line ("GUEST HOST MELANIE NO") does not.
        if re.match(r"(?:with|w/|featuring|feat\.?|ft\.?)\s", lineup, re.I):
            title = f"{title} {lineup}"
        img = art.find("img")
        img = urljoin(base, img.get("src") or "") if img and img.get("src") else ""
        tix = ""
        for a in art.find_all("a", href=True):
            if "eventbrite." in a["href"]:
                tix = a["href"]
                break
        price_txt = ""
        right = art.find_all("div", recursive=False)
        if right:
            sp = right[-1].find("span")
            price_txt = sp.get_text(" ", strip=True) if sp else ""
        pm = re.search(r"\$\s?(\d{1,3})\s*advance\b.{0,6}\$\s?(\d{1,3})\s*day of", price_txt, re.I)
        price = f"${pm.group(1)} adv / ${pm.group(2)} day of" if pm else _price_in_text(price_txt)
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        row = {"title": title, "venue": "Kelly's Olympian", "neighborhood": nb,
               "address": addr, "date": d.isoformat(), "time": tm,
               "venueUrl": base, "imageUrl": img,
               "age": _age_in_text(blurb)}
        if tix:
            row["ticketUrl"] = tix
        if price:
            row["price"] = price
        if re.search(r"\bcomedy\b|\bstand[- ]?up\b|\bcomic", title, re.I):
            row["contentType"] = "comedy"
        out.append(row)
    return out
_BARREL_SKIP = re.compile(r"\b(email list|mailing list|newsletter|gift card|merch|donate|donation|rental|private event)\b", re.I)


# Karaoke and cornhole nights carry the "weekly" category; the Matinee
# category is a real (all-ages, 4pm) show and stays.
_HEADLINERS_SKIP_CAT = {"weekly"}
_HEADLINERS_SKIP = re.compile(r"\b(karaoke|cornhole|trivia|bingo|poker|open mic night)\b", re.I)


# PAM's calendar is films, lectures, tours and dinners; music is occasional
# and carries no category of its own, so it is found by words. Deliberately
# narrow: a phrase that means live performance, not "tour" (gallery tours)
# or "sound" (sound design talks).
_PAM_MUSIC = re.compile(r"\b(in concert|live in concert|concert\b|live music|live score|live soundtrack|"
                        r"performs? live|band\b|quartet|quintet|sextet|trio\b|orchestra|symphony|ensemble|"
                        r"choir|chorale|recital|jazz\b|blues\b|dj set|album release|record release|"
                        r"singer.songwriter|songwriter)\b", re.I)
_PAM_NOT_MUSIC = re.compile(r"\b(film|screening|movie|documentary|book|reading|lecture|talk|panel|"
                            r"workshop|class|tour of|highlights tour|dinner|tasting|bingo|stand.?up)\b", re.I)


_PAM_LAUGHS = re.compile(r"(?i)\bstand[- ]?up$|\bstand[- ]?up comedy\b|\bimprov\b|\btinder live\b|\blive comedy\b|\bcomedy (show|night|hour)\b")


def parse_pam(html, today):
    """Portland Art Museum + PAM CUT's Tomorrow Theater -- a watcher.
    Their Events Calendar API carries 80-odd events, almost all films,
    lectures and dinners, with no music category to filter on (checked
    2026-09-16: zero music in 50 events). So this runs nightly, keeps only
    what reads as live music, and is marked may_be_empty -- nothing is the
    normal answer, and a booked band appears by itself. The venue is the
    room the event is in: the museum or Tomorrow Theater."""
    import html as _html
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    try:
        data = json.loads(html)
    except Exception:
        return out
    pages = [data]
    nxt = data.get("next_rest_url")
    for _ in range(3):
        if not nxt:
            break
        try:
            more = json.loads(fetch(nxt))
        except Exception:
            break
        pages.append(more)
        nxt = more.get("next_rest_url")
    for page in pages:
        for e in page.get("events") or []:
            title = clean(_html.unescape(e.get("title") or ""))
            title = re.sub(r"\s+", " ", title).strip()
            desc = re.sub(r"<[^>]+>", " ", _html.unescape(e.get("description") or ""))[:500]
            blob = title + " " + desc
            # Music words must be in the TITLE, or in the description of an
            # event whose title does not announce a film, lecture or tour.
            # "The Mummy (4K Restoration)" mentions a live score in its
            # description; the title is what settles it.
            laughs = bool(_PAM_LAUGHS.search(title))   # Tomorrow Theater books comics too (Jenny Yang, Dec 31 2026)
            if not title or (_PAM_NOT_MUSIC.search(title) and not laughs):
                continue
            if not laughs and not (_PAM_MUSIC.search(title) or (_PAM_MUSIC.search(desc) and not _PAM_NOT_MUSIC.search(desc[:200]))):
                continue
            sd = (e.get("start_date") or "")[:16]
            if len(sd) < 16:
                continue
            try:
                dt = datetime.datetime.strptime(sd, "%Y-%m-%d %H:%M")
            except Exception:
                continue
            d = dt.date()
            if not (today <= d <= horizon):
                continue
            vname = clean(_html.unescape(((e.get("venue") or {}).get("venue") or "")))
            venue = "Tomorrow Theater" if "tomorrow" in vname.lower() else "Portland Art Museum"
            nb, addr = VENUE_INFO.get(venue, ("Downtown", ""))
            tm = "" if e.get("all_day") else "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
            img = e.get("image") or ""
            if isinstance(img, dict):
                img = img.get("url", "") or ""
            key = (d.isoformat(), title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": title, "venue": venue, "neighborhood": nb, "address": addr,
                        "date": d.isoformat(), "time": tm,
                        "venueUrl": e.get("url") or "https://portlandartmuseum.org/calendar/",
                        "imageUrl": img if str(img).startswith("http") else "",
                        "age": _age_in_text(blob)})
            if laughs:
                out[-1]["contentType"] = "comedy"
    if out:
        print(f"  note: PAM watcher found {len(out)} music event(s)")
    return out


# The Reser categorises its own calendar, so no keyword guessing: Concert is
# music, Dance covers ballet and companies, and the rest is theater, film and
# classes. Dance is in -- a symphony playing Swan Lake is a show people go to
# for the music -- and everything uncategorised stays out.
_RESER_KEEP = {"concert", "dance", "music"}


# Dec 2 2026 (auto-repair): thereser.org's Tribe REST API answers 404 since
# Dec 1 (it was 0 rows, quietly, from Nov 17). The site still runs The Events
# Calendar (/events/page/N, /venue/..., a webcal ?ical=1 subscribe link in
# search results), so the REST route was switched off, not the calendar. The
# source now falls back to the calendar's iCal export, paged by
# tribe-bar-date, with the same Concert/Dance/Music category filter.
_RESER_ICS_PAGE = "https://thereser.org/events/?ical=1&tribe-bar-date=%s"


def _reser_ics_rows(text, today, horizon):
    import html as _html
    from zoneinfo import ZoneInfo
    pt = ZoneInfo("America/Los_Angeles")
    nb, addr = VENUE_INFO.get("The Reser", ("Beaverton", ""))
    text = re.sub(r"\r?\n[ \t]", "", (text or "").replace("\r\n", "\n"))
    out, last = [], None
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        ds = re.search(r"^DTSTART(;[^:\n]*)?:(\d{8})(?:T(\d{2})(\d{2})\d{2}(Z?))?", blk, re.M)
        sm = re.search(r"^SUMMARY:(.*)$", blk, re.M)
        if not (ds and sm):
            continue
        y, mo, d = int(ds.group(2)[:4]), int(ds.group(2)[4:6]), int(ds.group(2)[6:])
        if ds.group(3):
            dt = datetime.datetime(y, mo, d, int(ds.group(3)), int(ds.group(4)),
                                   tzinfo=datetime.timezone.utc if ds.group(5) else pt).astimezone(pt)
            day, tm = dt.date(), "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        else:
            day, tm = datetime.date(y, mo, d), ""
        last = max(last, day) if last else day
        cm = re.search(r"^CATEGORIES:(.*)$", blk, re.M)
        cats = {c.strip().lower() for c in _ics_unescape(cm.group(1) if cm else "").split(",")}
        if not (cats & _RESER_KEEP) or not (today <= day <= horizon):
            continue
        title = re.sub(r"\s+", " ", clean(_html.unescape(_ics_unescape(sm.group(1))))).strip()
        um = re.search(r"^URL(?:;[^:\n]*)?:(\S+)$", blk, re.M)
        im = re.search(r"^ATTACH;[^:\n]*FMTTYPE=image/[^:\n]*:(\S+)$", blk, re.M)
        de = re.search(r"^DESCRIPTION:(.*)$", blk, re.M)
        blob = title + " " + re.sub(r"<[^>]+>", " ", _html.unescape(_ics_unescape(de.group(1) if de else "")))[:400]
        if title:
            out.append({"title": title, "venue": "The Reser", "neighborhood": nb, "address": addr,
                        "date": day.isoformat(), "time": tm,
                        "venueUrl": um.group(1) if um else "https://thereser.org/shows-and-events/",
                        "imageUrl": im.group(1) if im else "", "age": _age_in_text(blob)})
    return out, last


# Dec 3 2026 (auto-repair): the "iCal" fallback serves the site's plain
# events archive (og/health capture "the-reser-fallback-page.html": title
# "Reser Events Archive", 8 cards a page, /events/page/2/). thereser.org moved
# off The Events Calendar to ordinary posts: each card is a link to
# /events/<slug>/ with a poster and a "Posted <date>" line -- the SHOW date
# only lives on the event's own page. So: walk the archive pages, open each
# event page, read its date(s) from JSON-LD if present, else from the page
# text (a "Month D" that carries a year, a weekday or a clock time; "Posted"
# dates ignored). No categories any more, so music/dance is judged from the
# title and blurb; markets, author talks, films and classes stay out.
# When nothing dates, the first event page is saved to og/health/ so the next
# repair run can read its real markup.
_RESER_EV_LINK = re.compile(r'href="(https://(?:www\.)?thereser\.org/events/(?!page/)([a-z0-9][a-z0-9-]*)/?)"', re.I)
_RESER_MUSIC = re.compile(r"\b(concerts?|music(?:al|ians?)?|bands?|symphon\w*|orchestra\w*|philharmonic|choirs?|chor(?:us|ale)|"
                          r"jazz|blues|requiem|singers?|songs?|songwriters?|quartet|quintet|trio|ensemble|opera|ballet|"
                          r"dance|dancers|nutcracker|rock|folk|bluegrass|hip[- ]hop|soul|funk|tribute|piano|guitar|"
                          r"violin|cello|vocal\w*|tour|live)\b", re.I)
_RESER_NOT = re.compile(r"\b(markets?|makeke|bazaars?|fair|author|book|reading|lecture|talk|class(?:es)?|workshop|camp|"
                        r"film|screening|movie|exhibit\w*|gallery|gala|fundraiser|auction|meeting|tour of)\b", re.I)
_RESER_MON = "(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)"
_RESER_DATE = re.compile(r"(?:(Mon|Tue|Tues|Wed|Wednes|Thu|Thur|Thurs|Fri|Sat|Satur|Sun)(?:day)?\.?,?\s+)?" + _RESER_MON +
                         r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4}))?", re.I)
_RESER_TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s?m\b", re.I)
# Dec 3 2026 (second pass): the first build opened 41 event pages and dated
# only 3, so numeric dates (12/12/2026, 1.16.27) and a wider time window are
# read too, and an undated page's secure.thereser.org ticket page (Tessitura
# TNEW, /<season>/<performance>) is asked for the date.
_RESER_NUMDATE = re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](20\d\d|\d\d)\b")
_RESER_TIX = re.compile(r"https?://secure\.thereser\.org/\d+/\d+")
_RESER_MNUM = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
                                                 "oct", "nov", "dec"])}


def _reser_event_dates(text, today, horizon):
    """[(date, 'H:MM PM' or '')] from an event page's text, in window."""
    out = []
    for m in _RESER_DATE.finditer(text or ""):
        if re.search(r"posted\s*$", text[max(0, m.start() - 12):m.start()], re.I):
            continue
        tail = text[m.end():m.end() + 80]
        tm = _RESER_TIME.search(tail)
        if not (m.group(1) or m.group(4) or tm):
            continue
        mon = _RESER_MNUM[m.group(2).lower()[:3]]
        d = int(m.group(3))
        y = int(m.group(4)) if m.group(4) else today.year
        try:
            day = datetime.date(y, mon, d)
        except ValueError:
            continue
        if not m.group(4) and day < today - datetime.timedelta(days=60):
            day = day.replace(year=y + 1)
        elif not m.group(4) and (day - today).days > 303:   # last month's, seen in January
            day = day.replace(year=y - 1)
        if not (today <= day <= horizon):
            continue
        t = ""
        if tm:
            h = int(tm.group(1)) % 12 + (12 if tm.group(3).lower() == "p" else 0)
            if 9 <= h <= 23 and 0 <= int(tm.group(2) or 0) < 60:   # a 3 AM curtain is a misread
                t = "%d:%02d %s" % (h % 12 or 12, int(tm.group(2) or 0), "AM" if h < 12 else "PM")
        if not any(o[0] == day for o in out):
            out.append((day, t))
        elif t and not dict(out)[day]:
            out = [(o[0], t) if o[0] == day else o for o in out]
    if not out:
        for m in _RESER_NUMDATE.finditer(text or ""):
            if re.search(r"posted\s*$", text[max(0, m.start() - 12):m.start()], re.I):
                continue
            y = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
            try:
                day = datetime.date(y, int(m.group(1)), int(m.group(2)))
            except ValueError:
                continue
            if not (today <= day <= horizon) or any(o[0] == day for o in out):
                continue
            tm = _RESER_TIME.search(text[m.end():m.end() + 80])
            t = ""
            if tm:
                h = int(tm.group(1)) % 12 + (12 if tm.group(3).lower() == "p" else 0)
                if 9 <= h <= 23:
                    t = "%d:%02d %s" % (h % 12 or 12, int(tm.group(2) or 0), "AM" if h < 12 else "PM")
            out.append((day, t))
    return out[:12]


def _reser_page_dates(page, today, horizon):
    """(dates, body text) from one page: JSON-LD Event startDate first,
    then the visible text with header/nav/footer/scripts removed."""
    soup = BeautifulSoup(page or "", "html.parser")
    dates = []
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or "")
        except Exception:
            continue
        for e in (data if isinstance(data, list) else data.get("@graph") or [data]):
            if isinstance(e, dict) and "Event" in str(e.get("@type", "")) and e.get("startDate"):
                try:
                    dt = datetime.datetime.fromisoformat(str(e["startDate"])[:19])
                except ValueError:
                    continue
                if today <= dt.date() <= horizon and not any(o[0] == dt.date() for o in dates):
                    hm = "" if len(str(e["startDate"])) <= 10 else \
                        "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
                    dates.append((dt.date(), hm))
    for junk in soup.find_all(["script", "style", "header", "nav", "footer", "noscript"]):
        junk.decompose()
    body = re.sub(r"\s+", " ", soup.get_text(" "))
    return (dates or _reser_event_dates(body, today, horizon)), body


_RESER_SEEN_PAGES = {}   # "event"/"tickets" -> first undated page, for og/health


def _reser_event_rows(url, page, today, horizon):
    import html as _html
    nb, addr = VENUE_INFO.get("The Reser", ("Beaverton", ""))
    soup = BeautifulSoup(page or "", "html.parser")
    meta = lambda prop: ((soup.find("meta", attrs={"property": prop}) or {}).get("content") or "").strip()
    title = meta("og:title") or (soup.title.get_text() if soup.title else "")
    title = re.sub(r"\s*[|\u2013-]\s*The Reser\s*$", "", _html.unescape(title)).strip()
    title = re.sub(r"\s+", " ", clean(title))
    img = meta("og:image")
    if title.lower() in ("reser events", "events", "events archive"):
        return [], False
    tix = ""
    for a in soup.find_all("a", href=True):
        if "secure.thereser.org" in a["href"] and "login" not in a["href"]:
            tix = a["href"]
            break
    dates, body = _reser_page_dates(page, today, horizon)
    if not dates:
        _RESER_SEEN_PAGES.setdefault("event", page)
        tm = _RESER_TIX.search(page or "")
        if tm:
            try:
                tpage = fetch(tm.group(0))
                dates, _ = _reser_page_dates(tpage, today, horizon)
                if not dates:
                    _RESER_SEEN_PAGES.setdefault("tickets", tpage)
            except Exception as e:
                print(f"  note: The Reser ticket page {tm.group(0)}: {type(e).__name__}: {str(e)[:60]}")
    blurb = body[:1500]
    if not title or not dates:
        return [], bool(dates)
    head = title + " " + meta("og:description")
    music = _RESER_MUSIC.search(head) or _RESER_MUSIC.search(blurb)
    desc = meta("og:description")
    if not desc:
        i = blurb.find(title[:20])
        desc = blurb[i + len(title):] if i >= 0 else blurb
    lead = title + " " + desc[:300]
    if not music or (_RESER_NOT.search(lead) and not _RESER_MUSIC.search(title)):
        print(f"  note: The Reser skips {title[:50]!r} (not music/dance by its title and blurb)")
        return [], True
    return [{"title": title, "venue": "The Reser", "neighborhood": nb, "address": addr,
             "date": d.isoformat(), "time": t, "venueUrl": url, "ticketUrl": tix,
             "imageUrl": img if img.startswith("http") else "",
             "age": _age_in_text(title + " " + blurb)} for d, t in sorted(dates)], True


def _reser_archive_rows(html, today, horizon):
    links, pages = [], [html]
    for n in range(2, 9):
        for m in _RESER_EV_LINK.finditer(pages[-1]):
            u = m.group(1).rstrip("/") + "/"
            if u not in links and m.group(2).lower() not in ("feed",):
                links.append(u)
        if f"/events/page/{n}/" not in pages[-1]:
            break
        try:
            pages.append(fetch(f"https://thereser.org/events/page/{n}/"))
        except Exception as e:
            print(f"  note: The Reser archive page {n}: {type(e).__name__}: {str(e)[:80]}")
            break
    else:
        for m in _RESER_EV_LINK.finditer(pages[-1]):
            u = m.group(1).rstrip("/") + "/"
            if u not in links:
                links.append(u)
    out, dated, first = [], 0, None
    _RESER_SEEN_PAGES.clear()
    for u in links[:60]:
        try:
            page = fetch(u)
        except Exception as e:
            print(f"  note: The Reser event page {u.rsplit('/', 2)[-2]}: {type(e).__name__}: {str(e)[:60]}")
            continue
        first = first or page
        rows, had = _reser_event_rows(u, page, today, horizon)
        dated += had
        out += rows
    print(f"  note: The Reser archive: {len(links)} event pages over {len(pages)} archive page(s), "
          f"{dated} dated in window, {len(out)} rows kept")
    if links and first and dated * 2 < len(links):
        _save_capture("The Reser (event page)", _RESER_SEEN_PAGES.get("event") or first,
                      f"{len(links)} event links, {dated} dated in window; an undated one")
        if _RESER_SEEN_PAGES.get("tickets"):
            _save_capture("The Reser (tickets page)", _RESER_SEEN_PAGES["tickets"],
                          "secure.thereser.org page of an undated event, also undated")
    if not links:
        _save_capture("The Reser (fallback page)", html, "archive page with no /events/<slug>/ links")
    return out


def parse_reser(html, today):
    """Patricia Reser Center for the Arts (Beaverton, 12625 SW Crescent).
    The Events Calendar REST API, like Kelly's. Their calendar mixes
    concerts with theater, film and classes, but categorises them, so the
    filter is the venue's own label rather than a guess at the title.

    Note (2026-09-16): the API exposed only 4 events while their site
    showed more -- most of their season sits in the ticketing system at
    secure.thereser.org, which this does not read. What the API gives is
    right; it is just not everything, so the source is may_be_empty and
    the baseline will not cry when it is thin."""
    import html as _html
    out, seen = [], set()
    nb, addr = VENUE_INFO.get("The Reser", ("Beaverton", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    if (html or "").lstrip().startswith("BEGIN:VCALENDAR"):
        rows, last = _reser_ics_rows(html, today, horizon)
        for _ in range(8):   # each export is one list page; walk forward by date
            if not last or last >= horizon:
                break
            try:
                more, nlast = _reser_ics_rows(fetch(_RESER_ICS_PAGE % (last + datetime.timedelta(days=1)).isoformat()),
                                              today, horizon)
            except Exception as e:
                print(f"  note: The Reser iCal page after {last}: {type(e).__name__}: {str(e)[:80]}")
                break
            if not nlast or nlast <= last:
                break
            rows += more
            last = nlast
        for r in rows:
            k = (r["date"], r["title"].lower())
            if k not in seen:
                seen.add(k)
                out.append(r)
        if not out:
            _save_capture("The Reser (iCal)", html, f"{html.count('BEGIN:VEVENT')} VEVENT(s), last {last}, "
                                                     f"none Concert/Dance/Music in window")
        return out
    try:
        data = json.loads(html)
    except Exception:
        # Dec 2 2026: the first iCal fallback build read 0 with no WARN --
        # the export URL served something that is neither iCal nor JSON.
        # Dec 3 2026: it is the plain events archive -- read it.
        if "<html" in (html or "")[:2000].lower() and _RESER_EV_LINK.search(html or ""):
            for r in _reser_archive_rows(html, today, horizon):
                k = (r["date"], r["title"].lower())
                if k not in seen:
                    seen.add(k)
                    out.append(r)
            return out
        _save_capture("The Reser (fallback page)", html, "neither iCal nor Tribe JSON")
        return out
    pages = [data]
    nxt = data.get("next_rest_url")
    for _ in range(4):
        if not nxt:
            break
        try:
            more = json.loads(fetch(nxt))
        except Exception:
            break
        pages.append(more)
        nxt = more.get("next_rest_url")
    for page in pages:
        for e in page.get("events") or []:
            cats = {(c.get("name") or "").lower() for c in (e.get("categories") or [])}
            if not (cats & _RESER_KEEP):
                continue
            title = clean(_html.unescape(e.get("title") or ""))
            title = re.sub(r"\s+", " ", title).strip()
            sd = (e.get("start_date") or "")[:16]
            if not title or len(sd) < 16:
                continue
            try:
                dt = datetime.datetime.strptime(sd, "%Y-%m-%d %H:%M")
            except Exception:
                continue
            d = dt.date()
            if not (today <= d <= horizon):
                continue
            tm = "" if e.get("all_day") else "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
            img = e.get("image") or ""
            if isinstance(img, dict):
                img = img.get("url", "") or ""
            blob = title + " " + re.sub(r"<[^>]+>", " ", _html.unescape(e.get("description") or ""))[:400]
            key = (d.isoformat(), title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": title, "venue": "The Reser", "neighborhood": nb, "address": addr,
                        "date": d.isoformat(), "time": tm,
                        "venueUrl": e.get("url") or "https://thereser.org/shows-and-events/",
                        "imageUrl": img if str(img).startswith("http") else "",
                        "age": _age_in_text(blob)})
    return out


def parse_headliners(html, today):
    """The Headliners Club (Lake Oswego, 17880 SW McEwan) -- The Events
    Calendar REST API, same plugin as Kelly's. 239 events on file; the
    parser walks pages until one starts past the horizon. Karaoke and
    cornhole are categorised "weekly" and skipped; the "Matinee" category
    is a real 4pm all-ages show. Age comes from the title where the venue
    says it."""
    import html as _html
    out, seen = [], set()
    nb, addr = VENUE_INFO.get("The Headliners Club", ("Lake Oswego", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    try:
        data = json.loads(html)
    except Exception:
        return out
    pages = [data]
    nxt = data.get("next_rest_url")
    for _ in range(5):
        if not nxt:
            break
        try:
            more = json.loads(fetch(nxt))
        except Exception as e:
            print(f"  note: Headliners: page fetch stopped ({type(e).__name__})")
            break
        pages.append(more)
        first = (more.get("events") or [{}])[0].get("start_date", "")[:10]
        if first and first > horizon.isoformat():
            break
        nxt = more.get("next_rest_url")
    for page in pages:
        for e in page.get("events") or []:
            cats = {(c.get("name") or "").lower() for c in (e.get("categories") or [])}
            if cats & _HEADLINERS_SKIP_CAT:
                continue
            title = clean(_html.unescape(e.get("title") or ""))
            title = re.sub(r"\s+", " ", title).strip()
            if not title or _HEADLINERS_SKIP.search(title):
                continue
            sd = (e.get("start_date") or "")[:16]
            if len(sd) < 16:
                continue
            try:
                dt = datetime.datetime.strptime(sd, "%Y-%m-%d %H:%M")
            except Exception:
                continue
            d = dt.date()
            if not (today <= d <= horizon):
                continue
            tm = "" if e.get("all_day") else "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
            img = e.get("image") or ""
            if isinstance(img, dict):
                img = img.get("url", "") or ""
            blob = title + " " + re.sub(r"<[^>]+>", " ", _html.unescape(e.get("description") or ""))[:400]
            key = (d.isoformat(), title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": title, "venue": "The Headliners Club", "neighborhood": nb, "address": addr,
                        "date": d.isoformat(), "time": tm,
                        "venueUrl": e.get("url") or "https://theheadlinersclub.com/",
                        "imageUrl": img if str(img).startswith("http") else "",
                        "age": _age_in_text(blob)})
    return out


_EB_ORD = {"1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3, "4th": 4, "fourth": 4}
_EB_NTH = re.compile(r"(?i)\bevery\s+(1st|first|2nd|second|3rd|third|4th|fourth)\s+(mon|tues|wednes|thurs|fri|satur|sun)day\s+of\s+(?:the|each|every)\s+month")


def eb_series_dates(bodies, series_id):
    """Pure: (date, "HH:MM") for every occurrence of one Eventbrite series in
    the JSON its page loaded. bodies = [(url, status, text)]. An object counts
    only if it is tied to the series -- its own series id, or the response's
    address names the series -- and has a full local start with a time."""
    found = set()

    def start_of(o):
        st = o.get("start") or o.get("startDate")
        if isinstance(st, dict):
            st = st.get("local")
        if isinstance(st, str) and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", st) and not st.endswith("Z"):
            return st[:10], st[11:16]
        d, t = o.get("start_date"), o.get("start_time")
        if isinstance(d, str) and isinstance(t, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", d) and re.match(r"\d\d:\d\d", t):
            return d, t[:5]
        return None

    def walk(o, tied):
        if isinstance(o, list):
            for v in o:
                walk(v, tied)
        elif isinstance(o, dict):
            sid = o.get("series_id") or o.get("seriesId")
            mine = str(sid) == series_id if sid else tied
            whole = (o.get("is_series_parent") or o.get("isSeriesParent") or o.get("isSeries")
                     or str(o.get("id") or "") == series_id)
            off = o.get("is_cancelled") or o.get("isCancelled") or str(o.get("status") or "").lower() in ("canceled", "cancelled", "draft")
            if mine and not whole and not off and start_of(o):
                found.add(start_of(o))
            for v in o.values():
                if isinstance(v, (dict, list)):
                    walk(v, mine)

    for u, status, text in bodies:
        if status != 200:
            continue
        try:
            walk(json.loads(text), series_id in u and "/series" in u)
        except Exception:
            continue
    return sorted(found)


def eb_nth_weekday_dates(summary, first, end, more):
    """Pure: "every 3rd Sunday of the month" spelled out from the next date to
    the series' end -- only when it gives exactly the number of further dates
    Eventbrite counts, else []."""
    m = _EB_NTH.search(summary or "")
    if not m or not isinstance(more, int):
        return []
    n = _EB_ORD[m.group(1).lower()]
    wd = ["mon", "tues", "wednes", "thurs", "fri", "satur", "sun"].index(m.group(2).lower())
    out, y, mo = [], first.year, first.month
    while (y, mo) <= (end.year, end.month):
        d1 = datetime.date(y, mo, 1)
        d = d1 + datetime.timedelta(days=(wd - d1.weekday()) % 7 + 7 * (n - 1))
        if first <= d <= end:
            out.append(d)
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return out[1:] if out and out[0] == first and len(out) == more + 1 else []


def _barrel_series_rows(e):
    """Dec 21 2026 (Monday audit): the organizer page gives a repeating event
    only its NEXT date ("Dueling Pianos, Saturday 6:00 PM and 9+ more";
    additionalSessionsCount). Its event page loads the others itself, so a
    browser opens it and the dates are read from that JSON. Returns copies of
    `e` on the later dates; what the page loaded is saved to og/health/ when
    nothing could be read."""
    more, sid, name = e.get("additionalSessionsCount"), str(e.get("id") or ""), e.get("name") or ""
    if not (more and sid and e.get("url")):
        return []
    first, dates, note = e.get("start_date") or "", [], ""
    try:
        from fetch_headless import fetch_headless_capture
        bodies = fetch_headless_capture(e["url"], ("/api/", "/series", "/checkout"), max_bodies=60,
                                        click="#conversion-bar-checkout-button")
        dates = [x for x in eb_series_dates(bodies, sid) if x[0] > first]
        note = f"{len(bodies)} response(s)"
        if not dates:
            _save_capture("Barrel Room series " + name[:30],
                          "\n".join(f"<!-- {u} {st} -->\n{t[:60000]}" for u, st, t in bodies),
                          f"{more} more date(s) than the organizer page lists; none read from {note}")
    except Exception as ex:
        note = type(ex).__name__
    if not dates:
        try:
            m = re.search(r'__NEXT_DATA__" type="application/json">(.*?)</script>', fetch(e["url"]), re.S)
            bi = json.loads(m.group(1))["props"]["pageProps"]["context"]["basicInfo"]
            dates = [(d.isoformat(), (e.get("start_time") or "")[:5]) for d in eb_nth_weekday_dates(
                bi.get("summary"), datetime.date.fromisoformat(first),
                datetime.date.fromisoformat(bi["endDate"]["local"][:10]), more)]
        except Exception as ex:
            note += f", page {type(ex).__name__}"
    print(f"  note: Barrel Room '{name}': {len(dates)} later date(s) read ({more} listed; {note})")
    return [dict(e, start_date=d, start_time=t) for d, t in dates]


def parse_barrelroom(html, today):
    """Barrel Room (120 NW Couch) -- their own site went away; the live
    calendar is their Eventbrite organizer page, which embeds the listing
    as an "upcomingEvents" JSON array (id, name, url, start_date,
    start_time, image). Mailing-list and merch "events" that organizers
    park on these pages are skipped by name. 21+ per the venue."""
    import html as _html
    out, seen = [], set()
    nb, addr = VENUE_INFO.get("Barrel Room", ("Old Town/Chinatown", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    m = re.search(r'"upcomingEvents":\s*\[', html)
    if not m:
        return out
    i, depth = m.end() - 1, 0
    for j in range(i, len(html)):
        if html[j] == "[":
            depth += 1
        elif html[j] == "]":
            depth -= 1
            if depth == 0:
                raw = html[i:j + 1]
                break
    else:
        return out
    try:
        events = json.loads(raw.encode().decode("unicode_escape"))
    except Exception:
        try:
            events = json.loads(raw)
        except Exception as e:
            print(f"  WARN: Barrel Room: upcomingEvents unparsable: {type(e).__name__}")
            return out
    for e in list(events):
        if isinstance(e, dict) and not e.get("is_cancelled") and not _BARREL_SKIP.search(e.get("name") or ""):
            events.extend(_barrel_series_rows(e))
    for e in events:
        if not isinstance(e, dict) or e.get("is_cancelled"):
            continue
        title = clean(_html.unescape(e.get("name") or ""))
        if not title or _BARREL_SKIP.search(title):
            continue
        date = (e.get("start_date") or "")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            continue
        d = datetime.date.fromisoformat(date)
        if not (today <= d <= horizon):
            continue
        tm = ""
        st = (e.get("start_time") or "")[:5]
        if re.match(r"^\d{2}:\d{2}$", st) and st != "00:00":
            hh, mm = int(st[:2]), st[3:]
            tm = f"{hh % 12 or 12}:{mm} {'AM' if hh < 12 else 'PM'}"
        img = ((e.get("image") or {}).get("url") or "").strip()
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Barrel Room", "neighborhood": nb, "address": addr,
                    "date": date, "time": tm,
                    "venueUrl": e.get("url") or "https://www.eventbrite.com/o/barrel-room-80388668013",
                    "imageUrl": img if img.startswith("http") else "", "age": "21+"})
    return out

def parse_arbor(html, today):
    # Arbor Beer Lodge (arborbeerlodge.com), Arbor Lodge / N Interstate - native
    # Squarespace events collection. /events?format=json gives an "upcoming"
    # list with epoch-ms startDate (UTC). Same shape as Havalina/No Fun.
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    if (html or "").lstrip()[:1] == "<":
        return _arbor_cards(html, today)
    try:
        data = json.loads(html)
    except Exception:
        return out
    nb, addr = VENUE_INFO.get("Arbor Beer Lodge", ("Arbor Lodge", ""))
    # Nov 1 2026 (auto-repair): 0 upcoming, 30 past (latest Oct 31) -- the
    # venue hadn't posted November yet. With nothing upcoming, return the
    # recent past rows so the scrape loop reports "nothing upcoming posted
    # yet" (quiet) rather than "page shape likely changed".
    items = [e for e in (data.get("upcoming") or []) if isinstance(e, dict) and e.get("startDate")]
    past_mode = not items
    if past_mode:
        items = [e for e in (data.get("past") or []) if isinstance(e, dict) and e.get("startDate")]
    for e in items:
        sd = e.get("startDate")
        dt = datetime.datetime.fromtimestamp(sd / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT)
        d = dt.date()
        if past_mode:
            if not (today - datetime.timedelta(days=60) <= d < today):
                continue
        elif not (lower <= d <= horizon):
            continue
        date = d.isoformat()
        tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        title = clean((e.get("title") or "").replace("&amp;", "&"))
        title = re.sub(r"\s+", " ", title).strip()
        if not title:
            continue
        fu = e.get("fullUrl") or ""
        url = ("https://www.arborbeerlodge.com" + fu) if fu.startswith("/") else (fu or "https://www.arborbeerlodge.com/events")
        img = e.get("assetUrl") or ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Arbor Beer Lodge", "neighborhood": nb,
                    "address": addr, "date": date, "time": tm,
                    "venueUrl": url, "imageUrl": img})
    return out


# Nov 7 2026 (auto-repair): arborbeerlodge.com moved off Squarespace to a
# WordPress theme; /events?format=json now serves the HTML events page
# (runner capture og/health). "Upcoming Events" is a row of Bootstrap cards:
# poster as a background-image, a category line ("Live Music", "Open Mic",
# "Trivia Night"), an <h3> title, "Saturday, November 7, 2026<br>8:00 PM
# [– 10:00 PM]", then the blurb (cover, "All ages welcome").
_ARBOR_SKIP = re.compile(r"\b(trivia|putting|disc golf|happy hour|bingo|market)\b", re.I)


def _arbor_cards(html, today):
    soup = BeautifulSoup(html, "html.parser")
    nb, addr = VENUE_INFO.get("Arbor Beer Lodge", ("Arbor Lodge", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    rows, past, seen = [], [], set()
    for card in soup.select("div.card"):
        h = card.find(["h3", "h2"])
        when = card.select_one("p.text-muted")
        if not h or not when:
            continue
        title = clean(h.get_text(" "))
        # "Live Music with The Grande at Arbor Beer Lodge!" -> "The Grande"
        title = re.sub(r"^live music\s*(?:with|:|-)\s*", "", title, flags=re.I)
        title = re.sub(r"\s+(?:at|@)\s+(?:the\s+)?arbor beer lodge\s*!*$", "", title, flags=re.I).strip()
        cat_el = card.select_one(".text-primary")
        cat = clean(cat_el.get_text(" ")) if cat_el else ""
        if not title or _ARBOR_SKIP.search(title + " " + cat):
            continue
        wt = clean(when.get_text(" "))
        dm = re.search(r"([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})", wt)
        if not dm:
            continue
        try:
            d = datetime.datetime.strptime(f"{dm.group(1)} {dm.group(2)} {dm.group(3)}", "%B %d %Y").date()
        except ValueError:
            continue
        tm = re.search(r"\b(\d{1,2}:\d{2}\s*[AP]M)\b", wt, re.I)
        showtime = to_time(tm.group(1)) if tm else ""
        bg = card.find(style=re.compile(r"background-image", re.I))
        im = re.search(r"url\(['\"]?([^'\")]+)", bg.get("style", "")) if bg else None
        img = im.group(1) if im else ""
        body = card.select_one(".card-body > div.mb-0")
        btext = clean(body.get_text(" ")) if body else ""
        row = {"title": title, "venue": "Arbor Beer Lodge", "neighborhood": nb,
               "address": addr, "date": d.isoformat(), "time": showtime,
               "venueUrl": "https://arborbeerlodge.com/events/", "imageUrl": img,
               "price": _price_in_text(btext), "age": _age_in_text(btext)}
        key = (row["date"], title.lower())
        if key in seen:
            continue
        seen.add(key)
        if d < today:
            if d >= today - datetime.timedelta(days=60):
                past.append(row)
        elif d <= horizon:
            rows.append(row)
    # Nothing upcoming: hand back recent past rows so the loop reads quiet.
    return rows or past


def parse_artichoke(html_text, today):
    # Artichoke Music (artichokemusic.org), Brooklyn/Powell (SE) - folk/acoustic
    # nonprofit. Events are on Eventbrite; the live-music collection page embeds
    # JSON-LD: an ItemList whose itemListElement[].item are Event @type objects
    # (startDate carries a Pacific offset, e.g. -07:00). today->horizon + dedupe.
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    lower = today
    nb, addr = VENUE_INFO.get("Artichoke Music", ("Brooklyn", ""))
    blocks = _LD_JSON.findall(html_text)
    evs = []
    for b in blocks:
        try:
            data = json.loads(b)
        except Exception:
            continue
        items = data.get("itemListElement") if isinstance(data, dict) else None
        if isinstance(items, list):
            for it in items:
                obj = it.get("item") if isinstance(it, dict) else None
                if isinstance(obj, dict) and obj.get("@type") == "Event":
                    evs.append(obj)
    for e in evs:
        sd = e.get("startDate")
        if not sd:
            continue
        try:
            dt = datetime.datetime.fromisoformat(sd.replace("Z", "+00:00")).astimezone(_ASP_PDT)
        except Exception:
            continue
        d = dt.date()
        if not (lower <= d <= horizon):
            continue
        date = d.isoformat()
        tm = "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")
        title = clean((e.get("name") or "").replace("&amp;", "&"))
        title = re.sub(r"\s+", " ", title).strip()
        if not title:
            continue
        url = e.get("url") or "https://www.artichokemusic.org/events"
        img = e.get("image") or ""
        if isinstance(img, dict):
            img = img.get("url", "")
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "venue": "Artichoke Music", "neighborhood": nb,
                    "address": addr, "date": date, "time": tm,
                    "venueUrl": url, "imageUrl": img})
    return out



# ---- CitySpark (Willamette Week portal) -------------------------------------
# One JSON API -> multiple venues. We pull Ponderosa + The Old Church out of a
# feed that covers the whole metro. The documented {date,pageSize} body is
# IGNORED by the server (it returns a stale fixed week); the live widget really
# sends ISO-UTC Start/End, and the server answers a ~7-day window per request,
# so we step the window forward across the horizon. Each query returns an
# event's NEXT occurrence (often past-anchored / repeated across days), so we
# dedupe by PId and keep only StartUTC >= today. Fetched JSON is untrusted:
# we parse defensively and never execute anything from it.
_CS_URL = "https://portal.cityspark.com/api/events/GetEventsByDay/WillametteWeek"
_CS_BODY = {"ppid": 9934, "lat": 45.5115232, "lng": -122.6783853,
            "distance": 60, "page": 0}
# Dec 28 2026 auto-repair: Ponderosa left this set. CitySpark carried 1 of its
# ~40 announced nights (and that one a day late: Koe Wetzel Jan 10 vs the
# venue's Jan 9); its own calendar is its Eventbrite organizer page, now
# read by parse_ponderosa.
_CS_VENUES = {"The Old Church"}

def _cs_pacific_dt(start_utc):
    """Parse a CitySpark StartUTC ('2026-08-08T04:00:00Z') into an aware UTC
    datetime, then convert to US/Pacific. Returns None on anything unexpected."""
    if not isinstance(start_utc, str):
        return None
    s = start_utc.strip().replace("Z", "+00:00")
    try:
        dt = datetime.datetime.fromisoformat(s)
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    # US Pacific: PDT (-7) Mar-Nov, PST (-8) otherwise. The feed is summer-
    # heavy; approximate DST by month to avoid a zoneinfo dependency.
    off = -7 if 3 <= dt.month <= 10 else -8
    return dt.astimezone(datetime.timezone(datetime.timedelta(hours=off)))

def _cs_fetch_window(start_date, end_date):
    body = dict(_CS_BODY)
    body["Start"] = start_date.isoformat() + "T00:00:00Z"
    body["End"] = end_date.isoformat() + "T23:59:00Z"
    r = requests.post(_CS_URL, json=body,
                      headers={"User-Agent": "PortlandLive/1.0 (listings aggregator)"},
                      timeout=30)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, dict):
        return []
    out = []
    for bucket in (data.get("Value") or []):
        if isinstance(bucket, dict):
            out.extend(bucket.get("Events") or [])
    return out

def parse_cityspark(_html, today):
    """Ignore the GET body passed by scrape(); drive the CitySpark JSON API
    directly with Start/End windows. Yields show dicts for our two venues."""
    by_pid = {}
    for i in range(0, CRAWL_DAYS + 1, 7):   # one request a week (Dec 15 2026)
        s = today + datetime.timedelta(days=i)
        e = today + datetime.timedelta(days=i + 7)
        for ev in _cs_fetch_window(s, e):
            if isinstance(ev, dict) and ev.get("PId") is not None:
                by_pid[ev.get("PId")] = ev   # dedupe by PId
    shows = []
    seen = set()
    for ev in by_pid.values():
        venue = (ev.get("Venue") or "").strip()
        if venue not in _CS_VENUES:
            continue
        pac = _cs_pacific_dt(ev.get("StartUTC"))
        if pac is None or pac.date() < today:          # StartUTC >= today
            continue
        date = pac.date().isoformat()
        title = clean(ev.get("Name") or "")
        if not title:
            continue
        has_time = ev.get("HasTime")
        time = ""
        if has_time:
            h = pac.hour % 12 or 12
            time = "%d:%02d %s" % (h, pac.minute, "AM" if pac.hour < 12 else "PM")
        key = (venue, date, title.lower())            # belt-and-suspenders dedup
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("Portland", ""))
        url = ev.get("PrimaryUrl") or ""
        img = ev.get("LargeImg") or ev.get("MediumImg") or ev.get("SmallImg") or ""
        shows.append({"title": title, "venue": venue, "neighborhood": nb,
                      "address": addr, "date": date, "time": time,
                      "venueUrl": url if isinstance(url, str) else "",
                      "imageUrl": img if isinstance(img, str) else ""})
    return shows

# ---- The Old Church / TOC (1422 SW 11th). Dec 31 2026: CitySpark had stopped carrying it, so only two festival nights
# were listed; its own All Events page embeds a Tockify calendar with 35 coming events. The festival's nights are read
# from the festival. The free organ and chamber concerts at noon are concerts and stay.
_TOC_API = "https://tockify.com/api/ngevent?max=200&calname=theoldchurch&startms=%d"
_TOC_SKIP = re.compile(r"(?i)storyslam|dance party|exhibition|biamp portland jazz festival|\btour\b.*\bbuilding\b|private|\bclosed\b|lecture|\btalk\b")


def parse_oldchurch(text, today):
    from zoneinfo import ZoneInfo
    nb, addr = VENUE_INFO.get("The Old Church", ("", ""))
    horizon, out = today + datetime.timedelta(days=HORIZON_DAYS), []
    for e in json.loads(text).get("events") or []:
        c, when = e.get("content") or {}, e.get("when") or {}
        ms = (when.get("start") or {}).get("millis")
        raw = clean(((c.get("summary") or {}).get("text")) or "")
        if not ms or when.get("allDay") or not raw or _TOC_SKIP.search(raw):
            continue
        dt = datetime.datetime.fromtimestamp(ms / 1000, tz=ZoneInfo("America/Los_Angeles"))
        if not (today <= dt.date() <= horizon):
            continue
        title = re.sub(r"(?i)^sold out!?\s*[-:|]?\s*|^toc presents:?\s+", "", raw).strip()
        uid = e.get("eid") or {}
        url = f"https://tockify.com/theoldchurch/detail/{uid.get('uid')}/{uid.get('tid')}" if uid.get("uid") else "https://www.tocportland.org/all-events"
        pic = (c.get("imageSets") or [{}])[0]
        img = f"https://d3flpus5evl89n.cloudfront.net/{pic['ownerId']}/{pic['id']}/scaled_640.jpg" if pic.get("id") and pic.get("ownerId") else ""
        r = _batch_row("The Old Church", dt.date().isoformat(), _pt_clock(dt), title, url, img,
                       _norm_age(((c.get("description") or {}).get("text") or "")[:1500]), price="Free" if raw.upper().startswith("FREE") else "")
        link = c.get("customButtonLink") or ""
        if link.startswith("http"):
            r["ticketUrl"] = link
        if raw != title and re.match(r"(?i)sold out", raw):
            r["soldOut"] = True
        out.append(r)
    return out


# ===========================================================================
# Batch of Sep 17 2026: twelve venues from the browser agent's sweep, all
# with a structured feed. Fixtures captured from the Codespace the same day.
# Four shared readers (Events Calendar REST, Squarespace JSON, SpotHopper,
# Crowdwork) plus Turntable Tickets for The 1905 and an iCal reader for Wild
# Hare. Addresses checked against each venue's own feed or site, not the
# agent's table.
# ===========================================================================

def _pt_clock(dt):
    return "%d:%02d %s" % (dt.hour % 12 or 12, dt.minute, "AM" if dt.hour < 12 else "PM")


def _unhtml(s):
    import html as _html
    s = _html.unescape(_html.unescape(s or ""))      # some feeds double-encode (&amp;#038;)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015]", "-", s)).strip()


def _batch_row(venue, date, tm, title, url, img="", age="", comedy=False, price=""):
    nb, addr = VENUE_INFO.get(venue, ("", ""))
    row = {"title": title, "venue": venue, "neighborhood": nb, "address": addr,
           "date": date, "time": tm, "venueUrl": url,
           "imageUrl": img if str(img).startswith("http") else "", "age": age}
    if comedy:
        row["contentType"] = "comedy"
    if price:
        row["price"] = price
    return row


# Dec 14 2026 (Monday spot audit): Aurora Vineyards' API said total 167,
# total_pages 4 -- the site caps per_page at 50 whatever we ask -- and the
# reader only ever read page 1, so the feed stopped at Mar 18 while the
# 180-day window runs to June (the Polaris pattern). Follow next_rest_url
# until a page starts past the horizon (cap 8 more pages). A page that
# fails to load ends the walk and keeps what we have; a bot challenge on a
# later page gets one try through the TLS handshake.
TRIBE_MAX_EXTRA_PAGES = 8


def _tribe_more_pages(data, horizon, venue=""):
    extra = []
    nxt = data.get("next_rest_url")
    for _ in range(TRIBE_MAX_EXTRA_PAGES):
        if not nxt:
            break
        try:
            try:
                body = fetch(nxt)
            except ChallengeError:
                body = fetch_tls(nxt)
            more = json.loads(body)
        except Exception as e:
            print(f"  note: {venue}: Tribe page walk stopped ({type(e).__name__})")
            break
        evs = [e for e in (more.get("events") or []) if isinstance(e, dict)]
        if not evs:
            break
        extra += evs
        if (evs[0].get("start_date") or "")[:10] > horizon.isoformat():
            break
        nxt = more.get("next_rest_url")
    return extra


def _tribe_rows(text, today, venue, fallback_url, keep=None, skip=None,
                strip=None, comedy=None, horizon_days=HORIZON_DAYS):
    """The Events Calendar REST API (/wp-json/tribe/events/v1/events), page 1
    plus the pages after it (see _tribe_more_pages). keep/skip/strip/comedy
    are regexes on the title. Times are the site's own local wall-clock, so
    no timezone math."""
    out, seen = [], set()
    try:
        data = json.loads(text)
    except Exception:
        return out
    horizon = today + datetime.timedelta(days=horizon_days)
    events = list(data.get("events") or [])
    events += _tribe_more_pages(data, horizon, venue)
    for e in events:
        title = _unhtml(e.get("title"))
        if not title or (skip and skip.search(title)) or (keep and not keep.search(title)):
            continue
        sd = (e.get("start_date") or "")[:16]
        try:
            dt = datetime.datetime.strptime(sd, "%Y-%m-%d %H:%M")
        except Exception:
            continue
        if not (today <= dt.date() <= horizon):
            continue
        is_comedy = bool(comedy and comedy.search(title))
        if strip:
            title = strip.sub("", title).strip(" -:/") or title
        date = dt.date().isoformat()
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        img = e.get("image") or ""
        if isinstance(img, dict):
            img = img.get("url") or ""
        desc = _unhtml(e.get("description"))
        price = _price_in_text(e.get("cost") or "") or _price_in_text(desc)
        row = _batch_row(venue, date, "" if e.get("all_day") else _pt_clock(dt), title,
                         e.get("url") or fallback_url, img,
                         _age_in_text(desc), is_comedy, price)
        ab = about_text(e.get("description"), title)
        if ab:
            row["about"] = ab
        out.append(row)
    return out


def _sqs_json_rows(text, today, venue, base, keep=None, skip=None, strip=None,
                   comedy=None, default_age="", horizon_days=HORIZON_DAYS):
    """A Squarespace events collection as ?format=json: an "upcoming" list,
    epoch-ms startDate in UTC, title, fullUrl, assetUrl. Same shape Arbor
    and Alberta Street Pub read, written once for this batch."""
    out, seen = [], set()
    try:
        data = json.loads(text)
    except Exception:
        return out
    horizon = today + datetime.timedelta(days=horizon_days)
    # Nov 1 2026 (auto-repair): Lyons Den's collection had 0 upcoming and 30
    # past (latest Oct 31) -- the venue hadn't posted November yet, but the
    # health check called it a shape change. With nothing upcoming, hand
    # back the recent past rows: the scrape loop drops them by date and
    # reports "nothing upcoming posted yet" (quiet) instead of "empty".
    upcoming = [e for e in (data.get("upcoming") or []) if isinstance(e, dict)]
    items, past_mode = upcoming, False

    def _pt_day(e):
        try:
            return datetime.datetime.fromtimestamp(e["startDate"] / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT).date()
        except Exception:
            return None
    # Dec 27 2026 (auto-repair): Lyons Den's "upcoming" list still held one
    # show from the night before (Squarespace hadn't rolled it into "past"
    # yet), so nothing was in date and health called it "empty". An
    # upcoming list with nothing dated today or later is all-past too.
    if not any(e.get("startDate") and (_pt_day(e) or today) >= today for e in upcoming):
        items, past_mode = upcoming + [e for e in (data.get("past") or []) if isinstance(e, dict)], True
    for e in items:
        if not isinstance(e, dict) or not e.get("startDate"):
            continue
        title = _unhtml(e.get("title"))
        if not title or (skip and skip.search(title)) or (keep and not keep.search(title)):
            continue
        dt = datetime.datetime.fromtimestamp(e["startDate"] / 1000, tz=datetime.timezone.utc).astimezone(_ASP_PDT)
        if past_mode:
            if not (today - datetime.timedelta(days=60) <= dt.date() < today):
                continue
        elif not (today <= dt.date() <= horizon):
            continue
        is_comedy = bool(comedy and comedy.search(title))
        if strip:
            title = strip.sub("", title).strip(" -:/") or title
        date = dt.date().isoformat()
        key = (date, dt.hour, dt.minute, title.lower())
        if key in seen:
            continue
        seen.add(key)
        fu = e.get("fullUrl") or ""
        # fullUrl is site-root-relative ("/events/slug"); join it to the
        # origin, not to base -- base may carry the events path, which
        # doubled it (/upcoming-events/upcoming-events/...) and 404ed.
        _o = re.match(r"https?://[^/]+", base)
        url = ((_o.group(0) if _o else base) + fu) if fu.startswith("/") else (fu or base)
        age = _age_in_text(_unhtml(e.get("excerpt"))) or default_age
        row = _batch_row(venue, date, _pt_clock(dt), title, url, e.get("assetUrl") or "",
                         age, is_comedy)
        ab = about_text(e.get("excerpt"), title) or about_text(e.get("body"), title)
        if ab:
            row["about"] = ab
        out.append(row)
    return out


# ---- The Den (thedenpdx.com, 116 SE Yamhill, Central Eastside). Oct 15 2026:
# Ticketmaster stopped listing the room, so its own Squarespace events
# collection is the source. Titles end in a genre tag -- "KYLE WATSON (HOUSE)",
# "ALIX PEREZ (BASS / DNB)" -- dropped from the title. Tickets are Eventim
# links in sourceUrl; the 21+ line sits in the body, not the excerpt.
_DEN_GENRE = re.compile(r"\s*\((?=[^)]*[A-Z])[A-Z /&+-]+\)\s*$")


def parse_den(text, today):
    rows = _sqs_json_rows(text, today, "The Den", "https://www.thedenpdx.com", strip=_DEN_GENRE)
    try:
        evs = json.loads(text).get("upcoming") or []
    except Exception:
        evs = []
    by_url = {}
    for e in evs:
        if isinstance(e, dict) and e.get("fullUrl"):
            by_url["https://www.thedenpdx.com" + e["fullUrl"]] = e
    for r in rows:
        e = by_url.get(r["venueUrl"]) or {}
        src = e.get("sourceUrl") or ""
        if "eventim" in src:
            r["ticketUrl"] = src
        if not r.get("age"):
            r["age"] = _age_in_text(_unhtml(e.get("body")))
    return rows


# ---- Wilfs Restaurant & Jazz Bar (Union Station, 800 NW 6th). Jazz nightly;
# every event on their calendar is a set; only the "Closed for ..." holiday rows are skipped.
def parse_wilfs(text, today):
    # Dec 3 2026: "Happy New Year!" (all day Jan 1) is a closure notice --
    # "Wilfs will be taking a few days off, January 1-7th" -- not a show.
    return _tribe_rows(text, today, "Wilfs", "https://wilfsrestaurant.com/events/",
                       skip=re.compile(r"^\s*closed\b|^\s*happy (new year|holidays?|thanksgiving)\W*$", re.I))


# ---- Stoller Wine Bar Newberg (106 S Center St). One site serves Newberg
# and Bend, so the source asks for categories=newberg. The calendar is also
# wine club, karaoke, trivia, cornhole, bingo and line dancing; music rows
# read "Live Music with <act>" and the prefix is dropped. Comedy Night stays,
# tagged for the comedy bin.
_STOLLER_SKIP = re.compile(r"wine club|karaoke|trivia|cornhole|bingo|line danc|craft|\bsip\b|class|workshop|tasting|paint", re.I)
_STOLLER_KEEP = re.compile(r"live music|comedy|concert|\bwith\b", re.I)
_STOLLER_STRIP = re.compile(r"^\s*live music with\s+", re.I)


def parse_stoller_newberg(text, today):
    return _tribe_rows(text, today, "Stoller Wine Bar Newberg", "https://www.stollerwinebar.com/newberg/",
                       keep=_STOLLER_KEEP, skip=_STOLLER_SKIP, strip=_STOLLER_STRIP,
                       comedy=re.compile(r"comedy", re.I))


# ---- Alberta Abbey (126 NE Alberta). Concerts, a variety showcase, an open
# mic, plus wine classes and an interactive jury-trial game (skipped).
# SAW The Musical is a comedy parody and goes to the comedy bin. Two same-day
# sittings of one show are two rows (different times).
_ABBEY_SKIP = re.compile(r"\bwine\b|jury experience|tasting|\bclass\b|workshop", re.I)
_ABBEY_COMEDY = re.compile(r"parody|comedy|stand.?up|improv", re.I)


_ABBEY_HOME = "https://albertaabbey.org/"


def _abbey_rhp_rows(html, today):
    """Dec 1 2026: albertaabbey.org moved off Squarespace to WordPress +
    RockHouse Partners events (the same plugin as Alberta Rose and
    Mississippi Pizza) -- the old /eventcalendar?format=json 404s. Cards are
    .rhpSingleEvent (grid on the homepage widget, list on /events/): date
    "Thu, Dec 03" (no year), "Show: 7 pm", a price line, an Etix CTA, the
    poster in .rhp-events-event-image. A run ("Black Nativity") may carry one
    .rhp-event-series-dates line per night instead of a single date."""
    soup = BeautifulSoup(html or "", "html.parser")
    venue = "Alberta Abbey"
    img_by_url = _img_map_by_event_url(soup)
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for card in soup.select(".rhpSingleEvent"):
        a = card.select_one("a#eventTitle") or card.select_one(".eventTitleDiv a") or card.select_one("a.url")
        if not a or not a.get("href"):
            continue
        h = a.select_one("h2, h3")
        title = clean(h.get_text(" ")) if h else clean(a.get("title") or a.get_text(" "))
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        if not title or _ABBEY_SKIP.search(title):
            continue
        url = a["href"]
        slots = []
        for sd in card.select(".rhp-event-series-dates"):
            st = clean(sd.get_text(" "))
            dl = sd.select_one(".rhp-event-series-date")
            slots.append((_ar_date(clean(dl.get_text(" ")) if dl else st, today), st))
        if not slots:
            de = card.select_one(".singleEventDate") or card.select_one("#eventDate")
            det = card.select_one(".eventDateDetails") or card.select_one(".eventDoorStartDate")
            slots = [(_ar_date(clean(de.get_text(" ")) if de else "", today),
                      clean(det.get_text(" ")) if det else clean(card.get_text(" ")))]
        img = img_by_url.get(url.split("?")[0], "")
        if not img:
            im = card.select_one(_RHP_IMG_SEL) or card.select_one(".rhp-event-thumb img")
            src = ((im.get("src") or im.get("data-src") or "").strip()) if im else ""
            img = "" if src.startswith("data:") else src
        cta = card.select_one(".rhp-event-cta a[href]")
        tix = cta["href"] if cta and re.search(r"etix|ticket", cta["href"], re.I) else ""
        price_el = card.select_one(".eventCost, .rhp-event__cost--grid, .rhp-event__cost--list")
        price = _price_in_text(clean(price_el.get_text(" ")) if price_el else clean(card.get_text(" ")))
        age = _age_from(card)
        is_comedy = bool(_ABBEY_COMEDY.search(title))
        for date, ttxt in slots:
            if not date:
                continue
            try:
                d = datetime.date.fromisoformat(date)
            except ValueError:
                continue
            if not (today <= d <= horizon):
                continue
            tm = ""
            sm = re.search(r"Show:?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m)", ttxt or "", re.I)
            if sm:
                tm = to_time(sm.group(1).replace(".", ""))
            key = (date, title.lower())
            if key in seen:
                continue
            seen.add(key)
            row = _batch_row(venue, date, tm, title, url, img, age, is_comedy, price)
            if tix:
                row["ticketUrl"] = tix
            out.append(row)
    return out


_ABBEY_MAX_PAGES = 8


def _abbey_more_pages(html, today, seen):
    """Dec 7 2026 (Monday spot audit): /events/ shows ~10 shows and stopped at
    Jan 10 while the page links rel=next /events/page/2/ -- the Polaris
    pattern, later months hidden behind the pager. Walk /events/page/N/ while
    the previous page links it, a page still adds rows, and N stays under the
    cap. A failed page keeps what was read. Never raises."""
    out, page, n = [], html or "", 2
    while n <= _ABBEY_MAX_PAGES and f"/events/page/{n}/" in page:
        url = f"https://albertaabbey.org/events/page/{n}/"
        try:
            page = fetch(url)
        except Exception as e:
            print(f"  note: Alberta Abbey page {n} failed: {type(e).__name__}: {str(e)[:80]}")
            break
        got = _abbey_rhp_rows(page, today)
        new = [r for r in got if (r["date"], r["title"].lower()) not in seen]
        if not new:
            # Dec 7 2026: the first live run read page 2 and added nothing --
            # keep that page and say what it held, so the next repair run can
            # tell "repeats page 1" from "past shows" from "markup we miss".
            print(f"  note: Alberta Abbey page {n}: {len(page)} bytes, {page.count('rhpSingleEvent')} card(s), "
                  f"{len(got)} in window, 0 new -- stopping")
            _save_capture(f"Alberta Abbey (page {n})", page,
                          f"{page.count('rhpSingleEvent')} card(s), {len(got)} in window, 0 new")
            break
        seen.update((r["date"], r["title"].lower()) for r in new)
        out.extend(new)
        n += 1
    if out:
        print(f"  Alberta Abbey: {len(out)} more row(s) from /events/page/2..{n - 1}/")
    return out


def parse_albertaabbey(text, today):
    """RHP HTML (/events/, Dec 2026 on) first; the old Squarespace JSON shape
    still reads if the source ever serves it. An /events/ page with no cards
    falls back to the homepage's Upcoming Events widget."""
    t = (text or "").lstrip()
    if t.startswith("{"):
        return _sqs_json_rows(text, today, "Alberta Abbey", "https://www.albertaabbey.org",
                              skip=_ABBEY_SKIP, comedy=_ABBEY_COMEDY)
    rows = _abbey_rhp_rows(text, today)
    rows += _abbey_more_pages(text, today, {(r["date"], r["title"].lower()) for r in rows})
    if not rows and "upcomingWidget" not in (text or ""):
        try:
            rows = _abbey_rhp_rows(fetch(_ABBEY_HOME), today)
            if rows:
                print(f"  note: Alberta Abbey: /events/ had no cards; read {len(rows)} from the homepage widget")
        except Exception as e:
            print(f"  note: Alberta Abbey homepage fallback failed: {type(e).__name__}: {str(e)[:80]}")
    return rows


# ---- The Scout Wine Bar (25 NE 3rd St, Gresham). Music rows are
# "Live Music: <act>"; Thursday Tastings are not shows.
def parse_scout(text, today):
    return _sqs_json_rows(text, today, "The Scout Wine Bar", "https://www.thescoutwinebar.com",
                          keep=re.compile(r"^\s*live music\b", re.I),
                          strip=re.compile(r"^\s*live music\s*[:/-]\s*", re.I))


# ---- Ridgefield Craft Brewing Taphouse (120 N 3rd Ave, Ridgefield WA).
# "Live Music / <act>" and the monthly Open Mic Comedy Night; trivia and
# cribbage are skipped by the keep rule.
def parse_ridgefieldcraft(text, today):
    return _sqs_json_rows(text, today, "Ridgefield Craft Brewing", "https://www.ridgefieldcraftbrewing.com",
                          keep=re.compile(r"live music|comedy", re.I),
                          strip=re.compile(r"^\s*live music\s*[:/-]\s*", re.I),
                          comedy=re.compile(r"comedy", re.I))


# ---- Old Liberty Theater (115 N Main Ave, Ridgefield WA -- the theater's own
# page says 115; business directories say 113). Mostly stand-up, tagged for
# the comedy bin; anything else is left for the app's classifier.
def parse_oldliberty(text, today):
    return _sqs_json_rows(text, today, "Old Liberty Theater", "https://www.oldlibertytheater.com",
                          comedy=re.compile(r"comedy|stand.?up|comedian", re.I))


# ---- The Wild Hare Saloon (1656 S Beavercreek Rd, Oregon City). A public
# Google Calendar. One-off events are the bands, each suffixed "(OC)";
# trivia and music bingo are weekly RRULEs (skipped, as Switchback does).
# Years of history sit in the same feed; the date window handles that.
_WH_SKIP = re.compile(r"trivia|bingo|closed|no live music|st\.? patrick|game night", re.I)
# Every band's calendar entry carries a "More Info/RSVP" link to its own
# Facebook event, which is where the poster lives. We link to it -- we do not
# fetch it (the site never reads Facebook). Sep 17 2026, Nick: "option 1 go".
_WH_FB = re.compile(r"https?://(?:www\.|m\.)?facebook\.com/events/\d+", re.I)
_WH_PAGE = "https://thewildharesaloon.com/special-events/"


def _wh_events(text):
    """(dtstart, summary, has_rrule, description) per VEVENT -- _ics_events
    plus the DESCRIPTION, which holds the Facebook event link."""
    text = re.sub(r"\r?\n[ \t]", "", text or "")
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        ds = re.search(r"^DTSTART(?:;[^:\n]*)?:(\S+)", blk, re.M)
        sm = re.search(r"^SUMMARY:(.*)$", blk, re.M)
        if not (ds and sm):
            continue
        de = re.search(r"^DESCRIPTION:(.*)$", blk, re.M)
        desc = (de.group(1) if de else "").replace("\\,", ",").replace("\\;", ";").replace("\\n", " ")
        yield ds.group(1).strip(), clean(_ics_unescape(sm.group(1))), ("RRULE:" in blk), desc


def parse_wildhare(text, today):
    from zoneinfo import ZoneInfo
    pt = ZoneInfo("America/Los_Angeles")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for dstart, summary, recurs, desc in _wh_events(text):
        if recurs or _WH_SKIP.search(summary):
            continue
        m = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?$", dstart)
        if not m:
            continue
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4):
            dt = datetime.datetime(y, mo, d, int(m.group(4)), int(m.group(5)), int(m.group(6)),
                                   tzinfo=datetime.timezone.utc if m.group(7) else pt).astimezone(pt)
            day, tm = dt.date(), _pt_clock(dt)
        else:
            day, tm = datetime.date(y, mo, d), ""
        if not (today <= day <= horizon):
            continue
        title = re.sub(r"\s*\(OC\)\s*$", "", _unhtml(summary)).strip()
        key = (day.isoformat(), title.lower())
        if not title or key in seen:
            continue
        seen.add(key)
        fb = _WH_FB.search(desc)
        out.append(_batch_row("The Wild Hare Saloon", day.isoformat(), tm, title,
                              fb.group(0) if fb else _WH_PAGE, "",
                              _age_in_text(_unhtml(desc)) or "21+"))
    return out


# ---- The 1905 (830 N Shaver). Turntable Tickets API: ten performances per
# page, not in date order, count on every page. Most nights are two sets of
# the same bill (6:30 and 8:30); the feed dedupes on title+venue+date anyway,
# so the parser emits one row per night at the first set. "ALL AGES" is in
# every description the venue writes.
def _turntable_page(page, today):
    return fetch("https://the1905.turntabletickets.com/api/performance/?start_date=%s&page=%d"
                 % (today.isoformat(), page))


def parse_the1905(text, today):
    try:
        first = json.loads(text)
    except Exception:
        return []
    results = list(first.get("results") or [])
    size = first.get("pageSize") or 10
    pages = -(-int(first.get("count") or 0) // size)
    for n in range(2, min(pages, 20) + 1):
        try:
            results += json.loads(_turntable_page(n, today)).get("results") or []
        except Exception as e:
            print(f"  note: The 1905: page {n} stopped ({type(e).__name__})")
            break
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    nights = {}
    for r in results:
        show = r.get("show") or {}
        title = _unhtml(show.get("name"))
        try:
            dt = datetime.datetime.fromisoformat((r.get("datetime") or "").replace("Z", "+00:00")).astimezone(_ASP_PDT)
        except Exception:
            continue
        if not title or not (today <= dt.date() <= horizon):
            continue
        key = (dt.date().isoformat(), title.lower())
        if key in nights and nights[key][0] <= dt:
            continue
        nights[key] = (dt, title, show)
    out = []
    for (date, _), (dt, title, show) in sorted(nights.items()):
        out.append(_batch_row("The 1905", date, _pt_clock(dt), title,
                              "https://the1905.turntabletickets.com/", show.get("image") or "",
                              _age_in_text(_unhtml(show.get("description")))))
    return out


# ---- SpotHopper (spothopperapp.com/api/spots/<id>/events): bars that run
# their whole promo calendar through it. event_date is the local day at UTC
# midnight; start_time is local "HH:MM".
def _spothopper_rows(text, today, venue, url, pick, api=None):
    """pick(event) returns the show title, or "" to skip. Each event links to
    a poster in linked.images by id (Sep 17 2026 -- Nick: "venue has photos");
    the urls are protocol-relative, so they get https.

    Paged (Nov 30 2026 coverage capture): Tigardville's API answered page 1
    with 13 events and meta.total_records 25. With `api`, further pages
    (?page=N) are read while the total says more exist; a failed page keeps
    what was read."""
    out, seen = [], set()
    try:
        data = json.loads(text)
    except Exception:
        return out
    meta = data.get("meta") or {}
    total = meta.get("total_records") or 0
    if api and meta.get("page", 1) == 1 and isinstance(total, int) and total > len(data.get("events") or []):
        evs, imgs = list(data.get("events") or []), list((data.get("linked") or {}).get("images") or [])
        for n in range(2, 8):
            if len(evs) >= total:
                break
            try:
                more = json.loads(fetch(f"{api}{'&' if '?' in api else '?'}page={n}"))
            except Exception as e:
                print(f"  note: {venue}: SpotHopper page {n} failed ({type(e).__name__}); keeping {len(evs)} of {total}")
                break
            got = more.get("events") or []
            if not got:
                break
            evs += got
            imgs += (more.get("linked") or {}).get("images") or []
        data = dict(data, events=evs, linked=dict(data.get("linked") or {}, images=imgs))
    pics = {}
    for im in ((data.get("linked") or {}).get("images") or []):
        u = (im.get("urls") or {}).get("full") or im.get("url") or ""
        if u.startswith("//"):
            u = "https:" + u
        if im.get("id") is not None and u.startswith("http"):
            pics[im["id"]] = u
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for e in data.get("events") or []:
        if e.get("show_on_website") is False:
            continue
        try:
            day = datetime.date.fromisoformat((e.get("event_date") or "")[:10])
        except Exception:
            continue
        if not (today <= day <= horizon):
            continue
        title = pick(e)
        if not title:
            continue
        tm = ""
        mt = re.match(r"^(\d{1,2}):(\d{2})", e.get("start_time") or "")
        if mt and not e.get("all_day"):
            tm = _pt_clock(datetime.time(int(mt.group(1)), int(mt.group(2))))
        key = (day.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        ids = ((e.get("links") or {}).get("images") or [])
        out.append(_batch_row(venue, day.isoformat(), tm, title, url,
                              next((pics[i] for i in ids if i in pics), "")))
    return out


# Tigardville Station (12370 SW Main, Tigard): bands and DJs are listed by
# name alone; the house promos are food holidays and parties.
_TV_SKIP = re.compile(r"^\s*national\b.*\bday\s*$|^\s*halloween\s*$|trivia|bingo|karaoke|special|happy hour|brunch", re.I)


def parse_tigardville(text, today):
    return _spothopper_rows(text, today, "Tigardville Station", "https://tigardvillestation.com/events",
                            lambda e: "" if _TV_SKIP.search(e.get("name") or "") else _unhtml(e.get("name")),
                            api="https://www.spothopperapp.com/api/spots/72272/events")


# Chehalem Valley Brewing (2515 E Portland Rd, Newberg): music rows are all
# named "Live Music #live_music"; the act is in the text ("Enjoy free live
# music with Gabriel Rodriguez!"). Everything else is a promo.
def _cvb_pick(e):
    if "live music" not in (e.get("name") or "").lower():
        return ""
    m = re.search(r"live music (?:with|by|from)\s+(.+?)\s*[!.]*\s*$", _unhtml(e.get("text")), re.I)
    return m.group(1).strip() if m else "Live Music"


def parse_chehalemvalley(text, today):
    return _spothopper_rows(text, today, "Chehalem Valley Brewing", "https://chehalemvalleybrewery.com/live-music", _cvb_pick,
                            api="https://www.spothopperapp.com/api/spots/617826/events")


# ---- Crowdwork (crowdwork.com/api/v2/<theatre>/shows): comedy theaters.
# One record per show with every date listed; a date can override the name
# or poster. Every row is tagged comedy. Improv jams (drop-in practice for
# improvisers) and writers' meetups are not shows and are skipped.
_CW_SKIP = re.compile(r"\bjam\b|meet.?up|workshop", re.I)


def _crowdwork_rows(text, today, venue, horizon_days=HORIZON_DAYS):
    out, seen = [], set()
    try:
        data = json.loads(text).get("data") or []
    except Exception:
        return out
    horizon = today + datetime.timedelta(days=horizon_days)
    for s in data:
        if (s.get("status") or "active") != "active":
            continue
        base = _unhtml(s.get("name"))
        if not base or _CW_SKIP.search(base):
            continue
        overrides = s.get("date_overrides") or {}
        base_img = (s.get("img") or {}).get("url") or ""
        for iso in s.get("dates") or []:
            try:
                dt = datetime.datetime.fromisoformat(iso).astimezone(_ASP_PDT)
            except Exception:
                continue
            if not (today <= dt.date() <= horizon):
                continue
            ov = overrides.get(iso) or {}
            title = _unhtml(ov.get("name")) or base
            img = (ov.get("img") or {}).get("url") or base_img
            key = (dt.date().isoformat(), dt.hour, dt.minute, title.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append(_batch_row(venue, dt.date().isoformat(), _pt_clock(dt), title,
                                  s.get("url") or "", img, "", True))
    return out


def parse_curious(text, today):
    return _crowdwork_rows(text, today, "Curious Comedy Theater")


def parse_kickstand(text, today):
    return _crowdwork_rows(text, today, "Kickstand Comedy")


# ===========================================================================
# Batch 3, Sep 17 2026: seven HTML-page venues from the agent's sweep.
# Fixtures captured from the Codespace the same day. Addresses checked
# against each venue's own site (or the neighborhood association's).
# ===========================================================================

_MONTH_WORD = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], 1)}


def _month_num(word):
    w = (word or "").strip(". ").lower()
    if w in _MONTH_WORD:
        return _MONTH_WORD[w]
    return MONTHS.get(w[:3].title(), 0)


# ---- Turn! Turn! Turn! (8 NE Killingsworth). A hand-typed WordPress page:
# one media-text block per show -- poster, then a date line ("Wed, Sep 16",
# "Thur, Sep17", "Sat, Sept 19"), the bill, "8PM 21+" and a Buy Tickets
# link, in whatever paragraphs the editor happened to use. The weekly free
# series at the top carry no date and are skipped; so is a block whose date
# was left off.
_TTT_DATE = re.compile(r"\b(?:mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)[a-z]*\.?,?\s*"
                       r"(jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})\b", re.I)
_TTT_TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\.?\b", re.I)
_TTT_NOISE = re.compile(r"buy tickets|\b21\s*\+|\ball\s+ages\b|\$\s*\d+(?:\.\d\d)?", re.I)


def parse_turnturnturn(html, today):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for b in soup.select(".wp-block-media-text"):
        content = b.select_one(".wp-block-media-text__content")
        if content is None:
            continue
        text = re.sub(r"\s+", " ", content.get_text(" ")).strip()
        dm = _TTT_DATE.search(text)
        if not dm:
            continue
        mon, day = _month_num(dm.group(1)), int(dm.group(2))
        try:
            d = datetime.date(infer_year(mon, today), mon, day)
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        rest = text[:dm.start()] + " " + text[dm.end():]
        tm_m = _TTT_TIME.search(rest)
        tm = ""
        if tm_m:
            tm = "%d:%s %sM" % (int(tm_m.group(1)), tm_m.group(2) or "00", tm_m.group(3).upper())
            rest = rest[:tm_m.start()] + " " + rest[tm_m.end():]
        title = _TTT_NOISE.sub(" ", rest)
        title = re.sub(r"\s+", " ", title).strip(" |,-")
        if not title:
            continue
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        a = content.find("a", href=True)
        img = b.find("img")
        poster = ""
        if img is not None:
            poster = (img.get("data-orig-file") or img.get("src") or "").split("?")[0]
        out.append(_batch_row("Turn! Turn! Turn!", d.isoformat(), tm, title,
                              a["href"] if a else "https://turnturnturnpdx.com/entertainment/",
                              poster, _age_in_text(text)))
    return out


# ---- Turn! Turn! Turn! on Opendate (Sep 24 2026). The venue moved its
# calendar off the hand-typed WordPress page (parse_turnturnturn, kept for its
# fixture) to an Opendate embed: app.opendate.io/v/turn-turn-turn-3116. Each
# event links to /e/<name>-<month>-<dd>-<yyyy>-<id>, so the date is read from
# the link itself; the title is the link text, the poster the Opendate image
# just before it, the time the "Show: 8:00 PM" line just after (doors if no
# show time). Age is the venue's own posted rule, on its LIVE! page: "Daytime
# events are all ages, after 8PM we are 21+" -- so shows starting before 6 PM
# are all ages and 8 PM and later 21+; between those, left blank.
TTT_OPENDATE = "https://app.opendate.io/v/turn-turn-turn-3116?layout=iframe"
_OD_EVENT = re.compile(
    r'href="(?P<u>(?:https?://app\.opendate\.io)?/e/[a-z0-9-]*?-'
    r'(?P<mon>january|february|march|april|may|june|july|august|september|october|november|december)-'
    r'(?P<d>\d{1,2})-(?P<y>\d{4})-(?P<id>\d+)[^"]*)"[^>]*>(?P<t>.*?)</a>', re.I | re.S)
# Any Opendate image URL, however the page carries it (src, data-src, srcset,
# a style background, single or double quotes) -- the live page gave 0 posters
# to the first, src="..."-only pattern (Sep 24 2026).
_OD_IMG = re.compile(r'(https?://[^\s"\'<>()]*opendate-aws-assets[^\s"\'<>()]*)', re.I)
_OD_SHOW = re.compile(r"show:\s*(\d{1,2}:\d{2}\s*[ap]m)", re.I)
_OD_DOORS = re.compile(r"doors:\s*(\d{1,2}:\d{2}\s*[ap]m)", re.I)


def parse_turn_opendate(html, today):
    import html as _html
    html = html or ""
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    hits = list(_OD_EVENT.finditer(html))
    by_id, order = {}, []
    for i, m in enumerate(hits):
        eid = m.group("id")
        title = clean(_html.unescape(re.sub(r"<[^>]+>", " ", m.group("t"))))
        ev = by_id.get(eid)
        if ev is None:
            ev = by_id[eid] = {"m": m, "title": "", "img": "", "after": ""}
            order.append(eid)
            # Poster: the last Opendate image between the previous event and this link.
            prev_end = hits[i - 1].end() if i else 0
            imgs = _OD_IMG.findall(html, prev_end, m.end())
            ev["img"] = _html.unescape(imgs[-1]) if imgs else ""
        if title and not ev["title"]:
            ev["title"] = title
            nxt = hits[i + 1].start() if i + 1 < len(hits) else min(len(html), m.end() + 3000)
            ev["after"] = re.sub(r"<[^>]+>", " ", html[m.end():nxt])
    out, seen = [], set()
    for eid in order:
        ev = by_id[eid]
        m, title = ev["m"], ev["title"]
        if not title:
            continue
        try:
            d = datetime.date(int(m.group("y")), _month_num(m.group("mon")[:3]), int(m.group("d")))
        except (ValueError, TypeError):
            continue
        if not (today <= d <= horizon):
            continue
        tm_m = _OD_SHOW.search(ev["after"]) or _OD_DOORS.search(ev["after"])
        tm = ""
        if tm_m:
            tt = re.sub(r"\s+", " ", tm_m.group(1)).upper()
            tm = re.sub(r"(\d)(AM|PM)$", r"\1 \2", tt)
        age = ""
        if tm:
            hh = int(tm.split(":")[0]) % 12 + (12 if tm.endswith("PM") else 0)
            age = "all-ages" if hh < 18 else ("21+" if hh >= 20 else "")
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        url = m.group("u")
        if url.startswith("/"):
            url = "https://app.opendate.io" + url
        out.append(_batch_row("Turn! Turn! Turn!", d.isoformat(), tm, title, url.split("?")[0], ev["img"], age))
    return out


# ---- The Off Beat (Friends of Noise, 8440 N Interstate). Portland's all-ages
# room. An Astro page of .card blocks: date badge, a title that starts with
# "9/19 ", and meta lines "September 19, 2026 7:30 pm - 10:30 pm",
# "Age policy: All Ages", "Price ...".
_OFFBEAT_WHEN = re.compile(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s+(\d{1,2}(?::\d{2})?\s*[ap]m)", re.I)


def parse_offbeat(html, today):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for c in soup.select("article.card"):
        t = c.select_one(".title")
        if t is None:
            continue
        title = re.sub(r"^\s*\d{1,2}/\d{1,2}\s+", "", t.get_text(" ", strip=True)).strip()
        meta = " ".join(p.get_text(" ", strip=True) for p in c.select(".details p"))
        w = _OFFBEAT_WHEN.search(meta)
        if not title or not w:
            continue
        mon = _month_num(w.group(1))
        try:
            d = datetime.date(int(w.group(3)), mon, int(w.group(2)))
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        key = (d.isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        a = t.find("a", href=True)
        img = c.find("img")
        out.append(_batch_row("The Off Beat", d.isoformat(), to_time(w.group(4)), title,
                              a["href"] if a else "https://calendar.friendsofnoise.org/",
                              img.get("src") if img else "",
                              _age_in_text(meta) or "all-ages"))
    return out


# ---- The Siren Theater (3913 N Mississippi). Comedy. A Weebly page read in
# document order: a date heading ("FRIDAY | SEPTEMBER 18", sometimes two
# dates in one heading), then the show heading (name lines, "7:30 DOORS/
# 8:00 SHOW", price), then a GET TICKETS button and a photo. Cancelled shows
# say so in the heading and are skipped. Every row is tagged comedy.
_SIREN_DATE = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b\W+"
                         r"(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})",
                         re.I)
_SIREN_DROP = re.compile(r"\d{1,2}:\d{2}\s*(?:doors|show)|^\s*\$|early show|late show|guest production|^[^\w&]*$", re.I)


def parse_siren(html, today):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    base = "https://www.sirentheater.com"
    out, seen = [], set()
    dates, cur = [], None
    for el in soup.find_all(["h2", "a", "img"]):
        if el.name == "h2" and "wsite-content-title" in (el.get("class") or []):
            lines = [re.sub(r"[\u200b\s]+", " ", x).strip() for x in el.get_text("\n").split("\n")]
            lines = [x for x in lines if x]
            joined = " | ".join(lines)
            found = _SIREN_DATE.findall(joined)
            if found and len(" ".join(lines)) < 80:
                dates, cur = [], None
                for mw, dd in found:
                    mon = _month_num(mw)
                    try:
                        dates.append(datetime.date(infer_year(mon, today), mon, int(dd)))
                    except ValueError:
                        pass
                continue
            if not dates:
                continue
            if re.search(r"cancel", joined, re.I):
                dates, cur = [], None
                continue
            name = " ".join(x for x in lines if not _SIREN_DROP.search(x))
            name = re.sub(r"\s+", " ", name).strip()
            st = re.search(r"(\d{1,2}):(\d{2})\s*show", joined, re.I)
            tm = "%d:%s PM" % (int(st.group(1)), st.group(2)) if st else ""
            cur = {"name": name, "time": tm, "url": "", "img": "", "dates": dates}
            out.append(cur)
            dates = []
            continue
        if cur is None:
            continue
        if el.name == "a" and not cur["url"] and "wsite-button" in (el.get("class") or []):
            href = el.get("href") or ""
            if href.startswith("http"):
                cur["url"] = href
        elif el.name == "img" and not cur["img"]:
            src = el.get("src") or ""
            if "/uploads/" in src:
                cur["img"] = (base + src if src.startswith("/") else src).split("?")[0]
    rows = []
    for s in out:
        if not s["name"]:
            continue
        for d in s["dates"]:
            key = (d.isoformat(), s["name"].lower())
            if not (today <= d <= horizon) or key in seen:
                continue
            seen.add(key)
            rows.append(_batch_row("The Siren Theater", d.isoformat(), s["time"], s["name"],
                                   s["url"] or base + "/sirentheatershows.html", s["img"], "", True))
    return rows


# ---- Walters Cultural Arts Center (527 E Main, Hillsboro). The City of
# Hillsboro's Granicus calendar: .vi-events-tiles-item with a UTC start time,
# a title and a one-line description of the kind of show. Puppetry, circus
# and dance nights are skipped unless the description also says music.
_WALTERS_NOT = re.compile(r"puppet|circus|\bdance\b|dancing", re.I)
_WALTERS_MUSIC = re.compile(r"music|song|band|rock|jazz|blues|bluegrass|opera|guitar|symphony|orchestra|"
                            r"soundtrack|cello|r&b|soul|americana", re.I)


def parse_walters(html, today):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    base = "https://www.hillsboro-oregon.gov"
    out, seen = [], set()
    for it in soup.select(".vi-events-tiles-item"):
        t = it.select_one(".vi-events-tiles-title")
        st = it.select_one("time[itemprop=startDate]")
        if t is None or st is None:
            continue
        title = re.sub(r"\s+", " ", t.get_text(" ", strip=True))
        desc_el = it.select_one(".vi-events-tiles-desc")
        desc = desc_el.get_text(" ", strip=True) if desc_el else ""
        if _WALTERS_NOT.search(desc + " " + title) and not _WALTERS_MUSIC.search(desc + " " + title):
            continue
        try:
            dt = datetime.datetime.fromisoformat(st.get("datetime")).astimezone(_ASP_PDT)
        except Exception:
            continue
        if not title or not (today <= dt.date() <= horizon):
            continue
        key = (dt.date().isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        a = it.select_one("a[href]")
        href = a["href"] if a else ""
        frame = it.select_one(".vi-events-tiles-img-frame")
        img = ""
        if frame is not None:
            m = re.search(r"url\(([^)]+)\)", frame.get("style") or "")
            if m:
                img = m.group(1).strip("'\" ")
                img = base + img if img.startswith("/") else img
        out.append(_batch_row("Walters Cultural Arts Center", dt.date().isoformat(), _pt_clock(dt), title,
                              (base + href) if href.startswith("/") else (href or base), img))
    return out


# ---- Chehalem Cultural Center (415 E Sheridan, Newberg) -- the LaJoie
# Theatre season. A Squarespace carousel, one slide per show: poster, title,
# "October 16 & 17 | 7:30pm" and a BUY TICKETS link to Arts People. Early
# bird ticket slides are not shows. Comedy nights and vaudeville are tagged
# comedy.
_CCC_WHEN = re.compile(r"(january|february|march|april|may|june|july|august|september|october|november|december)\s+"
                       r"(\d{1,2})(?:\s*&\s*(\d{1,2}))?(?:,?\s*(\d{4}))?\s*\|\s*(\d{1,2}(?::\d{2})?\s*[ap]m)", re.I)


def parse_chehalemcc(html, today):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for li in soup.select("li.list-item"):
        t = li.select_one(".list-item-content__title")
        d_el = li.select_one(".list-item-content__description")
        if t is None or d_el is None:
            continue
        title = re.sub(r"\s+", " ", t.get_text(" ", strip=True))
        desc = d_el.get_text(" | ", strip=True)
        if not title or re.search(r"early bird", title, re.I):
            continue
        w = _CCC_WHEN.search(desc)
        if not w:
            continue
        mon = _month_num(w.group(1))
        days = [int(w.group(2))] + ([int(w.group(3))] if w.group(3) else [])
        a = li.select_one("a.list-item-content__button[href]")
        img = li.select_one("img")
        poster = (img.get("data-src") or img.get("data-image") or img.get("src") or "") if img else ""
        comedy = bool(re.search(r"comedy|vaudeville|stand.?up|improv", title, re.I))
        for dd in days:
            try:
                d = datetime.date(int(w.group(4)) if w.group(4) else infer_year(mon, today), mon, dd)
            except ValueError:
                continue
            key = (d.isoformat(), title.lower())
            if not (today <= d <= horizon) or key in seen:
                continue
            seen.add(key)
            out.append(_batch_row("Chehalem Cultural Center", d.isoformat(), to_time(w.group(5)), title,
                                  a["href"] if a else "https://www.chehalemculturalcenter.org/lajoie-theatre",
                                  poster, "", comedy))
    return out


# ---- Trinity Episcopal Cathedral (147 NW 19th) -- the Trinity Music Series.
# Wix Events, in three widgets on one page: the Concert Series, the organ
# recitals, and Evensong & special services. The page's warmup blob carries
# all three; worship services (Evensong, Lessons & Carols, the Good Friday
# meditation, the Blessing of the Animals) are skipped.
_TRINITY_SKIP = re.compile(r"evensong|lessons\s*&\s*carols|meditation|blessing|\bservice\b|eucharist|\bmass\b", re.I)


def _wix_warmup_all(html):
    """Every Wix Events widget's events from the warmup blob (a page can
    carry several), de-duplicated by id."""
    m = _WIX_WARMUP_RE.search(html or "")
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except Exception:
        return []
    app = (data.get("appsWarmupData") or {}).get(_WIX_EVENTS_APPDEF) or {}
    out, ids = [], set()
    for widget in app.values():
        ev = (widget or {}).get("events") if isinstance(widget, dict) else None
        if isinstance(ev, dict) and isinstance(ev.get("events"), list):
            for e in ev["events"]:
                k = e.get("id") or (e.get("title"), str((e.get("scheduling") or {}).get("config")))
                if k in ids:
                    continue
                ids.add(k)
                out.append(e)
    return out


def parse_trinity(html, today):
    raw = [e for e in _wix_warmup_all(html) if not _TRINITY_SKIP.search(e.get("title") or "")]
    return _wix_rows(raw, "Trinity Episcopal Cathedral", "https://www.trinity-episcopal.org", today)


# ---- CORNER14 (508 14th St, Oregon City). Wix Events: Sounds of Saturday
# and Music Mondays. Trivia Tuesdays is skipped.
# Dec 2 2026 (auto-repair): flagged stale (no new show since Nov 11, 5 rows).
# It read the warmup blob only, on the strength of hasMore=false -- the same
# trust that hid 50 of Tomorrow's Verse's 68 events (dda3f272). It now asks
# the Wix Events API like Tomorrow's Verse; any API failure falls back to
# every widget's warmup events, as before.
_C14_PAGE = "https://www.corner14oc.com/event-list"


def parse_corner14(html, today):
    raw = []
    try:
        raw = _wix_all_events(_C14_PAGE, html)
    except Exception as e:
        print(f"  note: CORNER14 Wix API tier: {type(e).__name__}: {str(e)[:80]}")
    ids = {e.get("id") for e in raw}
    raw += [e for e in _wix_warmup_all(html) if e.get("id") not in ids or e.get("id") is None]
    raw = [e for e in raw if not re.search(r"trivia|bingo|karaoke", e.get("title") or "", re.I)]
    return _wix_rows(raw, "CORNER14", "https://www.corner14oc.com", today)


# ---- Helium Comedy Club (1510 SE 9th). The homepage carries one JSON-LD
# Place with an "Events" array: every set for months out (255 at capture),
# UTC startDate, name, the show's own page, a poster. Names come prefixed
# ("Special Event: ", "Helium Presents: ", "The Neon Room at Helium: " --
# the second, smaller room); the prefix is dropped and a Neon Room set is
# tagged in the title. Every row is comedy. Two sets a night of the same
# bill are two rows with their own times. Sep 18 2026.
_HELIUM_PREFIX = re.compile(r"^\s*(?:special event|helium presents|helium comedy club presents)\s*:\s*", re.I)
_HELIUM_NEON = re.compile(r"^\s*the neon room(?: at helium)?\s*:\s*", re.I)


def parse_helium(html, today):
    from zoneinfo import ZoneInfo
    pt = ZoneInfo("America/Los_Angeles")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html or "", re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except Exception:
        return []
    events = data.get("Events") if isinstance(data, dict) else None
    if not isinstance(events, list):
        return []
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for e in events:
        name = _unhtml(e.get("name"))
        try:
            dt = datetime.datetime.fromisoformat((e.get("startDate") or "").replace("Z", "+00:00")).astimezone(pt)
        except Exception:
            continue
        if not name or not (today <= dt.date() <= horizon):
            continue
        neon = bool(_HELIUM_NEON.match(name))
        title = _HELIUM_NEON.sub("", _HELIUM_PREFIX.sub("", name)).strip()
        if neon:
            title += " (Neon Room)"
        key = (dt.date().isoformat(), dt.hour, dt.minute, title.lower())
        if key in seen:
            continue
        seen.add(key)
        img = e.get("image") or ""
        if isinstance(img, list):
            img = img[0] if img else ""
        offer = e.get("offers") if isinstance(e.get("offers"), dict) else ((e.get("offers") or [{}])[0] if isinstance(e.get("offers"), list) else {})
        hp = _price_in_text(("$" + str(offer.get("price"))) if offer and offer.get("price") not in (None, "", 0, "0") else "")
        out.append(_batch_row("Helium Comedy Club", dt.date().isoformat(), _pt_clock(dt), title,
                              e.get("url") or "https://portland.heliumcomedy.com/", img,
                              _age_in_text(_unhtml(e.get("description"))), True, hp))
    _helium_sold_out(out, today)
    return out


# Sold out at Helium (Oct 31 2026, Nick: Taylor Tomlinson sold out, card said
# nothing). The homepage JSON-LD and every listing page keep saying "Buy
# Tickets"; only the bill's own /events/<id> page knows, per showtime: an open
# set is <a class="event-btn-inline" href="/shows/<id>"> and a sold-out one is
# a linkless span beside an empty <span class="event-btn-soldout">. So: one
# fetch of /events for the bill -> page map (name as the JSON-LD has it), then
# one fetch per bill that has a row inside the horizon, and the (date, time)
# pairs marked sold out are stamped onto the matching rows. Any failure leaves
# the rows as they were. Never raises.
_HELIUM_EVDATE = re.compile(r"([A-Za-z]{3}),\s*([A-Za-z]{3})\s+(\d{1,2}),\s*(\d{4})")


def helium_sold_times(html):
    """(date, time) pairs the event page marks sold out, e.g. ('2026-12-06', '6:30 PM')."""
    out = set()
    if not html or "event-btn-soldout" not in html:
        return out
    soup = BeautifulSoup(html, "html.parser")
    box = soup.select_one(".event-times-list") or soup
    date = ""
    for el in box.find_all(True):
        if "event-date" in (el.get("class") or []):
            m = _HELIUM_EVDATE.search(el.get_text(" ", strip=True))
            date = ""
            if m:
                try:
                    date = datetime.datetime.strptime(f"{m.group(2)} {m.group(3)} {m.group(4)}", "%b %d %Y").date().isoformat()
                except ValueError:
                    pass
        elif el.name == "span" and "event-btns" in (el.get("class") or []) and el.select_one(".event-btn-soldout"):
            t = el.select_one(".event-btn-inline")
            tm = _norm_clock((t.get_text(" ", strip=True) if t else "").strip())
            if date and tm:
                out.add((date, tm))
    return out


def _norm_clock(s):
    m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*([AaPp])\.?[Mm]?\.?$", (s or "").strip())
    if not m:
        return ""
    return "%d:%02d %s" % (int(m.group(1)), int(m.group(2) or 0), m.group(3).upper() + "M")


def helium_event_pages(html):
    """Bill name (as the JSON-LD names it) -> /events/<id> path, from /events."""
    pages = {}
    soup = BeautifulSoup(html or "", "html.parser")
    for item in soup.select(".event-list-item"):
        a = item.select_one(".el-header a[href*='/events/']")
        if a:
            pages[_unhtml(a.get_text()).lower()] = a.get("href") or ""
    return pages


def _helium_bill_key(title):
    # rows carry the stripped title (+ " (Neon Room)"); listing names carry the prefix
    return _HELIUM_NEON.sub("", _HELIUM_PREFIX.sub("", title or "")).replace("(Neon Room)", "").strip().lower()


def _helium_sold_out(rows, today):
    if not rows:
        return
    try:
        pages = helium_event_pages(fetch("https://portland.heliumcomedy.com/events"))
    except Exception as e:
        print(f"  note: Helium sold-out pass skipped ({type(e).__name__})")
        return
    by_key = {}
    for name, path in pages.items():
        by_key.setdefault(_helium_bill_key(name), path)
    wanted = {}
    for r in rows:
        k = _helium_bill_key(r.get("title"))
        if k in by_key:
            wanted.setdefault(by_key[k], []).append(r)
    n_pages = n_sold = 0
    for path, rs in wanted.items():
        try:
            sold = helium_sold_times(fetch("https://portland.heliumcomedy.com" + path if path.startswith("/") else path))
        except Exception:
            continue
        n_pages += 1
        for r in rs:
            if (r.get("date"), _norm_clock(r.get("time"))) in sold:
                r["soldOut"] = True
                n_sold += 1
        time.sleep(0.3)
    if n_pages:
        print(f"  Helium: {n_pages} event page(s) read, {n_sold} set(s) sold out")


# ---- LaVerne's (700 NE Dekum, Woodlawn). A hand-typed Squarespace page:
# each show is a text block -- <h2> title, then a line like
# "Friday, September 18th | 8pm | 21+ | FREE" (doors and price vary), then a
# blurb -- with the poster in the image block just before it and, for a
# ticketed night, a TICKETS button after it (Ticket Tailor). Nick's ask, Sep
# 19 2026. Shows of the Village Ballroom upstairs are listed on this page too
# and kept under LaVerne's.
_LAV_DATE = re.compile(r"(?i)\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)day,?\s+([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?")
_LAV_TIME = re.compile(r"(?i)(?:doors\s*)?(\d{1,2}(?::\d{2})?\s*[ap]m)")


def parse_lavernes(html, today):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html or "", "html.parser")
    main = soup.find("main") or soup
    blocks = main.select(".sqs-block")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for i, b in enumerate(blocks):
        if "sqs-block-html" not in " ".join(b.get("class", [])):
            continue
        h2 = b.find(["h1", "h2", "h3"])
        if not h2:
            continue
        title = _unhtml(h2.get_text(" ", strip=True))
        line = ""
        for ptag in b.find_all("p"):
            t = ptag.get_text(" ", strip=True)
            if _LAV_DATE.search(t):
                line = t
                break
        m = _LAV_DATE.search(line)
        if not title or not m:
            continue
        mon = MONTHS.get(m.group(1)[:3].title())
        if not mon:
            continue
        day = int(m.group(2))
        yr = infer_year(mon, today)
        try:
            d = datetime.date(yr, mon, day)
        except ValueError:
            continue
        # Past listings come back too (the loop drops them); an all-past page
        # reads as "nothing upcoming posted yet", not a shape change.
        if d > horizon:
            continue
        tm = _LAV_TIME.search(line)
        time_s = show_time(line) or (to_time(tm.group(1)) if tm else "")
        age = _age_in_text(line)
        # poster: the image block just before this one, else the one after
        # (the page alternates; the anniversary card puts it after)
        img = ""
        for j in (i - 1, i + 1, i - 2, i + 2):
            if 0 <= j < len(blocks) and "sqs-block-html" not in " ".join(blocks[j].get("class", [])):
                im = blocks[j].find("img")
                if im:
                    img = im.get("data-src") or im.get("src") or ""
                    break
        # ticket link: a button after this block, before the next text block
        url = "https://lavernespdx.com/events"
        for j in range(i + 1, min(len(blocks), i + 4)):
            cls = " ".join(blocks[j].get("class", []))
            if "sqs-block-html" in cls:
                break
            if "sqs-block-button" in cls:
                a = blocks[j].find("a", href=True)
                if a and "ticket" in a.get_text(" ", strip=True).lower():
                    url = a["href"]
                break
        out.append(_batch_row("LaVerne's", d.isoformat(), time_s, title, url, img, age, price=_price_in_text(line)))
    return out


# ---- WonderLove (wonderlovepdx.com, 262 SE Main, Central Eastside). Nov 16
# 2026, Nick: "Get this venue for ROS". Bar + food cart pod + event venue with
# a Lounge, the Factory and an outdoor stage. The calendar is hand-typed into
# a Divi code module on /event-venue/: one div.card-event per date --
# h5.date "Thursday, November 19th", h3 title, a description whose info line
# reads "TICKETED || 21+ || 7:00PM-9:00PM || LOUNGE || 11/19", a poster img
# and an optional a.btn (Linktree tr.ee ticket link or a Facebook RSVP).
# Most cards are bar programming, not shows: football watch nights, themed
# karaoke, vendor markets, mixers and closure notices are skipped (Spare Room
# rule: karaoke is out unless it has a live band). Kept: open mic, comedy
# (tagged), DJ/dance parties, NYE. No year on the cards except NYE; inferred.
_WL_SKIP = re.compile(r"(?i)\b(football|karaoke|market|closed|mixer|singles\w*|watch party|trivia|bingo)\b")
# Dec 2 2026: "December12th" (no space, GRINCHMAS) -- the gap is optional.
_WL_DATE = re.compile(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})(?:st|nd|rd|th)?\b(?:[^0-9]{0,12}(20\d\d))?")
_WL_24H = re.compile(r"(?i)\btime\s*:\s*(\d{1,2}):(\d{2})\b")


def parse_wonderlove(html, today):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    page = "https://wonderlovepdx.com/event-venue/"
    out, seen = [], set()
    for card in soup.select(".card-event"):
        h3, h5 = card.find("h3"), card.select_one(".date") or card.find("h5")
        if not h3 or not h5:
            continue
        title = clean(h3.get_text(" ", strip=True))
        desc = card.select_one(".description")
        paras = [clean(p.get_text(" ", strip=True)) for p in (desc.find_all("p") if desc else [])]
        body = " ".join(paras)
        if not title or _WL_SKIP.search(title) or re.search(r"(?i)\bclosed\b", body):
            continue
        m = _WL_DATE.search(h5.get_text(" ", strip=True))
        if not m:
            continue
        mon = MONTHS.get(m.group(1)[:3].title())
        if not mon:
            continue
        yr = int(m.group(3)) if m.group(3) else infer_year(mon, today)
        try:
            d = datetime.date(yr, mon, int(m.group(2)))
        except ValueError:
            continue
        if d > horizon or (title.lower(), d) in seen:
            continue
        seen.add((title.lower(), d))
        info = next((p for p in paras if "||" in p), "")
        time_s = start_time(info or body)
        if not time_s:
            t24 = _WL_24H.search(body)            # NYE card: "Time: 21:00 - 02:00"
            if t24:
                h = int(t24.group(1))
                time_s = "%d:%s %s" % ((h - 1) % 12 + 1, t24.group(2), "PM" if h >= 12 else "AM")
        # educated guess (Oct 21 2026 rule): nothing here starts before 9 AM;
        # an early time is a typo, so leave it blank rather than publish it
        if time_s and time_s.endswith("AM") and int(time_s.split(":")[0]) % 12 < 9:
            time_s = ""
        age = ""
        if re.search(r"(?i)\ball\s*ages\b", info):
            age = "all-ages"
        elif re.search(r"\b21\s*\+", info or body):
            age = "21+"
        elif re.search(r"\b18\s*\+", info or body):
            age = "18+"
        price = "Free" if re.match(r"(?i)\s*free\b", info) else _price_in_text(body)
        url = page
        for a in card.select("a.btn[href], a[href]"):
            href = a["href"].strip()
            if href.startswith("http") and "wonderlovepdx.com" not in href:
                url = href
                break
        img = ""
        im = card.find("img")
        if im:
            img = im.get("data-src") or im.get("src") or ""
        row = _batch_row("WonderLove", d.isoformat(), time_s, title, url, img, age,
                         comedy=bool(re.search(r"(?i)\bcomedy|comedian|stand-?up\b", title + " " + body)),
                         price=price)
        about = " ".join(p for p in paras if "||" not in p and not re.search(r"[-=]{6}", p)
                         and not re.match(r"(?i)(book (a table|your party)|time\s*:|date\s*:)", p))
        if len(about) >= 20 and about.lower() != title.lower():
            row["about"] = about_cut(about)
        out.append(row)
    return out


# ---- The Blue Diamond (2016 NE Sandy, Kerns): blues bar, live music most
# nights. WordPress + The Events Calendar, read through its REST API like
# Wilfs and the Headliners. The listing is sorted by date and dominated by
# the weekly regulars (Kevin Selfe's Blues Jam Sundays, Fenix Rising
# Thursdays, Soul Cookin' Wednesdays); Friday/Saturday bookings are posted
# closer to the date and arrive on their own. Its host timed out from
# GitHub's runners twice in Sep 2026 but answers from a Codespace in ~1 s,
# so the source is on the tls tier. Nick's ask, Sep 20 2026.
def parse_bluediamond(text, today):
    return _tribe_rows(text, today, "The Blue Diamond", "https://bluediamondpdx.net/events/", horizon_days=HORIZON_DAYS)


# ---- Funhouse Lounge (2432 SE 11th): comedy, improv, karaoke, drag and the
# odd band; its WordPress site embeds a public Google Calendar, read as an
# .ics the way Starday's is (recurring rules expanded). Sep 21 2026.
def parse_funhouse(ics, today):
    out = []
    for r in parse_starday(ics, today):
        nb, addr = VENUE_INFO.get("Funhouse Lounge", ("", ""))
        r.update({"venue": "Funhouse Lounge", "neighborhood": nb, "address": addr, "venueUrl": "https://www.funhouselounge.com/calendar/"})
        out.append(r)
    return out


# ---- Wolves & People Bar (107 N Meridian, Newberg): the farm brewery's
# downtown bar and music hall; its calendar is its Eventbrite organizer page,
# read like Barrel Room's. Age unknown, so left blank. Sep 21 2026.
# Jan 1 2027: that page embeds only the first 12 ("upcomingEventsTotal": 14),
# so the rest come from its show-more list, like Ponderosa's.
_WOLVES_EB = "https://www.eventbrite.com/o/wolves-people-bar-and-music-hall-121529882609"


def parse_wolves(html, today, fetcher=None):
    out = []
    for r in parse_barrelroom(html, today):
        nb, addr = VENUE_INFO.get("Wolves & People Bar", ("", ""))
        r.update({"venue": "Wolves & People Bar", "neighborhood": nb, "address": addr, "age": ""})
        if "barrel-room" in (r.get("venueUrl") or ""):
            r["venueUrl"] = _WOLVES_EB
        out.append(r)
    seen = {(r["date"], r["title"].lower()) for r in out}
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for e in filter(None, map(_eb_norm, _eb_more_events(html, fetcher, "Wolves & People Bar",
                                                        org_url="" if fetcher else _WOLVES_EB))):
        key = (e["date"], e["name"].lower())
        if (e["cancelled"] or key in seen or _BARREL_SKIP.search(e["name"])
                or not today <= datetime.date.fromisoformat(e["date"]) <= horizon):
            continue
        seen.add(key)
        row = _batch_row("Wolves & People Bar", e["date"], e["time"], e["name"], e["url"] or _WOLVES_EB, e["img"],
                         price=e["price"])
        if e["sold"]:
            row["soldOut"] = True
        out.append(row)
    return out


# ---- Ponderosa Lounge & Grill (Jubitz, 10350 N Vancouver Way): Portland's
# big country room. Dec 28 2026 auto-repair: the feed had 1 Ponderosa show
# (via CitySpark) while jubitz.com's event calendar listed ~40 through May 2027
# -- Hot Country Nights (Koe Wetzel, Chris Young, Joe Nichols, Carly Pearce,
# Parmalee), Friday/Saturday bands, Sunday "Country Classics". Every one sells
# through the venue's Eventbrite organizer page, which is read here like the
# other Eventbrite rooms. That page embeds only the first 12 upcoming events
# ("hasMoreUpcoming": true, "upcomingEventsTotal": N), so the rest are asked
# for from the page's own show-more list (/org/<id>/showmore/); if that
# answers nothing readable it's saved to og/health/ and the 12 stand.
# Karaoke, line-dance lessons and wrestling nights are skipped; age is left
# unknown unless the listing says all ages.
_POND_EB = "https://www.eventbrite.com/o/ponderosa-lounge-and-grill-18494218613"
_POND_MORE = "https://www.eventbrite.com/org/%s/showmore/?page_size=50&type=future&page=%d"
_POND_SKIP = re.compile(r"\b(karaoke|line[\s-]?danc\w*|dance lessons?|wrestling|bingo|trivia)\b", re.I)


def _eb_norm(e):
    """One Eventbrite event (organizer-page shape or show-more shape) as
    {id, name, date, time, url, img, price, sold, cancelled}, or None."""
    import html as _html
    if not isinstance(e, dict):
        return None
    name = e.get("name")
    if isinstance(name, dict):
        name = name.get("text") or name.get("html") or ""
    name = clean(_html.unescape(str(name or "")))
    d, st = (e.get("start_date") or "")[:10], (e.get("start_time") or "")[:5]
    start = e.get("start")
    if (not d) and isinstance(start, dict):
        loc = str(start.get("local") or "")
        d, st = loc[:10], loc[11:16]
    if not name or not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        return None
    img = e.get("image") or e.get("logo") or {}
    img = (img.get("url") or "").strip() if isinstance(img, dict) else ""
    ta = e.get("ticket_availability") or {}
    return {"id": str(e.get("id") or ""), "name": name, "date": d,
            "time": _hhmm(int(st[:2]), int(st[3:])) if re.match(r"^\d{2}:\d{2}$", st) else "",
            "url": (e.get("url") or "").split("?")[0], "img": img,
            "price": _eventbrite_price(e) if ta else ("Free" if e.get("is_free") else ""),
            "sold": bool(ta.get("is_sold_out")),
            "cancelled": bool(e.get("is_cancelled") or e.get("status") in ("canceled", "cancelled"))}


def _eb_event_dicts(obj, depth=0):
    """Every dict inside a JSON reply that reads as an Eventbrite event."""
    out = []
    if depth > 8:
        return out
    if isinstance(obj, dict):
        if obj.get("id") and _eb_norm(obj):
            out.append(obj)
        else:
            for v in obj.values():
                out.extend(_eb_event_dicts(v, depth + 1))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(_eb_event_dicts(v, depth + 1))
    return out


def _eb_more_events(html, fetcher=None, label="Eventbrite", max_pages=6, org_url=""):
    """The events an organizer page held back (hasMoreUpcoming), from its
    show-more list. [] when the page says there are none, or nothing read."""
    if not re.search(r'"hasMoreUpcoming":\s*true', html or ""):
        return []
    m = re.search(r'"primary_organizer_id":\s*"(\d+)"', html) or re.search(r'"organizer":\s*\{"id":\s*"(\d+)"', html)
    if not m:
        return []
    fetcher = fetcher or fetch_tls
    out, bodies = [], []
    for page in range(1, max_pages + 1):
        url = _POND_MORE % (m.group(1), page)
        try:
            body = fetcher(url)
        except Exception as ex:
            bodies.append(f"<!-- {url} {type(ex).__name__}: {ex} -->")
            break
        bodies.append(f"<!-- {url} -->\n{(body or '')[:200000]}")
        try:
            data = json.loads(body)
        except Exception:
            break
        data = data.get("data", data) if isinstance(data, dict) else {}
        evs = data.get("events") if isinstance(data, dict) else None
        if not isinstance(evs, list) or not evs:
            break
        out.extend(evs)
        if not data.get("has_next_page"):
            break
    if not out and org_url:
        # Dec 28 2026 verify build: the show-more URL answers the runner with
        # a 403 challenge. Second door: a browser opens the organizer page and
        # presses its "Show more" button; the event lists the page loads for
        # itself are read from the responses.
        # Dec 31 2026: a pass can lose a page of the list (Fallout, Austin: 36 shows, then 22, of 47). Short of
        # the page's own total, it is read once more; callers drop repeats.
        tot = re.search(r'"upcomingEventsTotal":\s*(\d+)', html)
        held = {str(e.get("id")) for e in _eventbrite_upcoming(html)}
        for _try in (1, 2):
            try:
                from fetch_headless import fetch_headless_capture
                got = fetch_headless_capture(org_url, ("/api/", "showmore", "/organizers/"), max_bodies=60,
                                             click='button:has-text("Show more"), a:has-text("Show more")',
                                             click_times=max_pages, scrolls=max_pages + 2)
                bodies.append(f"<!-- browser: {len(got)} response(s) -->")
                for u, st, t in got:
                    bodies.append(f"<!-- {u} {st} -->\n{(t or '')[:60000]}")
                    try:
                        found = _eb_event_dicts(json.loads(t))
                    except Exception:
                        continue
                    for e in found:   # never another organizer's "you may also like"
                        org = e.get("organizer")
                        oid = str(e.get("primary_organizer_id") or e.get("organizer_id")
                                  or (org.get("id") if isinstance(org, dict) else "") or "")
                        if oid == m.group(1) or (not oid and ("/organizers/" in u or "showmore" in u)):
                            out.append(e)
            except Exception as ex:
                bodies.append(f"<!-- browser: {type(ex).__name__}: {ex} -->")
            n = len(held | {str(e.get("id")) for e in out})
            if not tot or n >= int(tot.group(1)):
                break
            print(f"  note: {label}: Eventbrite gave {n} of {tot.group(1)} shows (try {_try} of 2)")
    if not out:
        tot = re.search(r'"upcomingEventsTotal":\s*(\d+)', html)
        _save_capture(label + " (show more)", "\n".join(bodies),
                      f"organizer page lists {tot.group(1) if tot else '?'} upcoming, embeds 12; show-more list gave none")
    return out


def parse_ponderosa(html, today, fetcher=None):
    VENUE_PAGES["Ponderosa Lounge & Grill"] = html
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    evs = list(_eventbrite_upcoming(html)) + _eb_more_events(html, fetcher, "Ponderosa Lounge & Grill",
                                                             org_url="" if fetcher else _POND_EB)
    out, seen = [], set()
    for raw in evs:
        e = _eb_norm(raw)
        if not e or e["cancelled"] or _BARREL_SKIP.search(e["name"]) or _POND_SKIP.search(e["name"]):
            continue
        d = datetime.date.fromisoformat(e["date"])
        key = (e["date"], e["name"].lower())
        if not (today <= d <= horizon) or key in seen:
            continue
        seen.add(key)
        age = "all-ages" if re.search(r"\ball[\s-]+ages\b", e["name"], re.I) else ""
        row = _batch_row("Ponderosa Lounge & Grill", e["date"], e["time"], e["name"], e["url"] or _POND_EB,
                         e["img"], age=age, price=e["price"])
        if e["sold"]:
            row["soldOut"] = True
        out.append(row)
    return out


# ---- Singacoustic (2600 NE Sandy, Kerns): 52-seat listening room, added at
# the owner's request (Oct 11 2026). WordPress + EventPrime. The plugin's REST
# list (/wp-json/eventprime/v1/events) is ids and titles only, so each show's
# own page (/all-events/?event=<id>) is read for the rest: the date and time
# from its "Outlook 365" calendar link (startdt=2026-10-27T19:30 -- the page
# text has no year), the poster, the Eventbrite button, and price and age from
# the description ("$25 Advanced. $30 at the door", "This is a free show",
# "This is an All Ages Event"). The venue's Eventbrite organizer page is read
# too, for extras only: shows it lists that the site doesn't (the weekly open
# mic), a ticket link or price the page leaves out, sold-out, and the time
# when the page's is not believable -- Nathan Stanley's page said 07:30 AM
# while Eventbrite sold it for 7:30 PM. If Eventbrite is unreachable the
# site's rows stand and that time is left blank rather than guessed.
_SING_PAGE = "https://singacoustic.com/all-events/?event=%d"
_SING_EB = "https://www.eventbrite.com/o/singacoustic-llc-121263999364"
_SING_PAUSE_S = 0.3
_SING_SKIP = re.compile(r"\b(workshops?|master\s?class|private (?:event|party)|closed)\b", re.I)
_SING_START = re.compile(r"startdt=(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})")
_SING_GCAL = re.compile(r"dates=(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})")
_SING_USD = r"\$\s?(\d{1,3}(?:\.\d{2})?)(?![\d,])"
_SING_ADV = (re.compile(_SING_USD + r"\s*adv(?:anced?)?\b", re.I),
             re.compile(r"\b(?:online|advanced?)\s+tickets?\s*:?\s*" + _SING_USD, re.I))
_SING_DOOR = (re.compile(_SING_USD + r"\s*(?:at\s+the\s+)?door", re.I),
              re.compile(r"\bdoor\s*:?\s*" + _SING_USD, re.I))
_SING_DONATION = re.compile(_SING_USD + r"\s*(?:suggested\s+)?donation", re.I)
_SING_BY_DONATION = re.compile(r"\bdonation[\s-]+only\b|\bby\s+donation\b", re.I)
_SING_FREE = re.compile(r"\bfree\s+(?:show|event|admission|entry|concert)\b|\badmission\s+is\s+free\b|\bno\s+cover\b", re.I)
_SING_TICKET = re.compile(r"\btickets?\s*(?:are|is|:)?\s*" + _SING_USD, re.I)


def _singacoustic_page(eid):
    return fetch(_SING_PAGE % eid)


def _singacoustic_eventbrite():
    """The venue's Eventbrite organizer page, or "" -- extras only, so a
    failure here never costs the venue its rows. Plain fetches get
    Eventbrite's "listing failed" page; the Chrome handshake gets the list."""
    try:
        return fetch_tls(_SING_EB)
    except Exception as e:
        print(f"  note: Singacoustic: Eventbrite page not read ({type(e).__name__}); the venue's own pages only")
        return ""


def _eventbrite_upcoming(html):
    """The "upcomingEvents" array an Eventbrite organizer page embeds, or []."""
    m = re.search(r'"upcomingEvents":\s*\[', html or "")
    if not m:
        return []
    i, depth = m.end() - 1, 0
    for j in range(i, len(html)):
        if html[j] == "[":
            depth += 1
        elif html[j] == "]":
            depth -= 1
            if depth == 0:
                try:
                    return [e for e in json.loads(html[i:j + 1]) if isinstance(e, dict)]
                except Exception:
                    return []
    return []


def _singacoustic_price(text):
    """Price as the show's own page words it, or "". Only phrasings that are
    plainly about the ticket -- bios mention money and "free" too."""
    t = clean(text or "")
    adv = next((m for m in (rx.search(t) for rx in _SING_ADV) if m), None)
    door = next((m for m in (rx.search(t) for rx in _SING_DOOR) if m), None)
    if adv and door:
        return f"${_fmt_money(adv.group(1))} adv / ${_fmt_money(door.group(1))} door"
    m = _SING_DONATION.search(t)
    if m:
        return f"${_fmt_money(m.group(1))} donation"
    if _SING_BY_DONATION.search(t):
        return "By donation"
    if _SING_FREE.search(t):
        return "Free"
    m = adv or door or _SING_TICKET.search(t)
    return f"${_fmt_money(m.group(1))}" if m else ""


def _eventbrite_price(e):
    ta = e.get("ticket_availability") or {}
    if ta.get("is_free"):
        return "Free"
    lo = str((ta.get("minimum_ticket_price") or {}).get("major_value") or "")
    hi = str((ta.get("maximum_ticket_price") or {}).get("major_value") or "")
    try:
        if float(lo) <= 0:
            return ""            # $0.00 but not free: a donation ticket
    except Exception:
        return ""
    return f"${_fmt_money(lo)}" + (f"\u2013{_fmt_money(hi)}" if hi and hi != lo else "")


def _hhmm(hh, mm):
    return "" if (hh, mm) == (0, 0) else "%d:%02d %s" % (hh % 12 or 12, mm, "AM" if hh < 12 else "PM")


def _singacoustic_eb_list(html):
    import html as _html
    eb = []
    for e in _eventbrite_upcoming(html):
        d = (e.get("start_date") or "")[:10]
        st = (e.get("start_time") or "")[:5]
        name = clean(_html.unescape(e.get("name") or ""))
        if e.get("is_cancelled") or not name or not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            continue
        eb.append({"id": str(e.get("id") or ""), "date": d, "name": name, "url": (e.get("url") or "").split("?")[0],
                   "time": _hhmm(int(st[:2]), int(st[3:])) if re.match(r"^\d{2}:\d{2}$", st) else "",
                   "img": ((e.get("image") or {}).get("url") or "").strip(), "price": _eventbrite_price(e),
                   "sold": bool((e.get("ticket_availability") or {}).get("is_sold_out"))})
    return eb


def _singacoustic_eb_rows(eb, used=(), seen=None):
    """Rows for the Eventbrite listings the venue's own pages didn't give."""
    seen = set() if seen is None else seen
    out = []
    for e in eb:
        if e["id"] in used or (e["date"], e["name"].lower()) in seen:
            continue
        if _BARREL_SKIP.search(e["name"]) or _SING_SKIP.search(e["name"]):
            continue
        seen.add((e["date"], e["name"].lower()))
        row = _batch_row("Singacoustic", e["date"], e["time"], e["name"], e["url"] or _SING_EB, e["img"], price=e["price"])
        if e["sold"]:
            row["soldOut"] = True
        out.append(row)
    return out


def parse_singacoustic(text, today):
    try:
        listing = [e for e in json.loads(text) if isinstance(e, dict) and e.get("value")]
    except Exception:
        listing = None
    if listing is None:
        # Second door (Dec 26 2026: the EventPrime REST list answered 500 on
        # Dec 24-26 while Eventbrite kept selling the same nights). The
        # source's fallback url is the Eventbrite organizer page; a plain
        # fetch gets Eventbrite's "listing failed" page, so without the
        # embedded list the Chrome handshake is tried. Nights we already
        # hold keep their titles (slugs); nights Eventbrite doesn't carry
        # (the comedy open mic) are the safety net's to keep.
        if not str(text or "").lstrip().startswith("<"):
            return []
        eb = _singacoustic_eb_list(text) or _singacoustic_eb_list(_singacoustic_eventbrite())
        print(f"  note: Singacoustic: venue's REST list not read; {len(eb)} Eventbrite listing(s) instead")
        return _keep_held_titles(_singacoustic_eb_rows(eb), _held_rows("Singacoustic"))
    words = lambda s: set(re.findall(r"[a-z0-9]+", (s or "").lower()))
    eb, used = _singacoustic_eb_list(_singacoustic_eventbrite()), set()
    if len(listing) > 60:
        print(f"  note: Singacoustic: {len(listing)} events listed; reading the first 60")
    out, seen = [], set()
    for item in listing[:60]:
        try:
            eid = int(item["value"])
            page = _singacoustic_page(eid)
        except Exception as ex:
            print(f"  note: Singacoustic: event {item.get('value')} not read ({type(ex).__name__})")
            continue
        i = page.find('id="ep_single_event_detail_page_content"')
        chunk = page[page.rfind("<", 0, i):] if i >= 0 else page
        m = _SING_START.search(chunk)
        if m:
            date, hh, mm = m.group(1), int(m.group(2)), int(m.group(3))
        else:
            g = _SING_GCAL.search(chunk)
            if not g:
                print(f"  note: Singacoustic: event {eid} carries no date; skipped")
                continue
            date, hh, mm = f"{g.group(1)}-{g.group(2)}-{g.group(3)}", int(g.group(4)), int(g.group(5))
        soup = BeautifulSoup(chunk, "html.parser")
        box = soup.select_one("#ep_single_event_detail_page_content") or soup
        el = box.select_one("#ep_single_event_title")
        title = clean(el.get_text(" ")) if el else ""
        title = title or clean(_html.unescape(str(item.get("label") or "")))
        if not title or _SING_SKIP.search(title) or (date, title.lower()) in seen:
            continue
        seen.add((date, title.lower()))
        el = box.select_one("#ep_single_event_image img[src]")
        img = el["src"].strip() if el else ""
        el = box.select_one("#ep_single_event_description")
        desc = clean(el.get_text(" ")) if el else ""
        el = box.select_one("#ep_single_event_ticket_now_wrapper a[href]")
        tix = el["href"].split("?")[0] if el and el["href"].startswith("http") else ""
        # The same show on Eventbrite: by the ticket link's id, else same
        # night and mostly the same words in the title.
        tid = re.search(r"-(\d{9,})$", tix.rstrip("/"))
        match = next((e for e in eb if tid and e["id"] == tid.group(1)), None)
        if not match:
            tw = words(title)
            match = next((e for e in eb if e["date"] == date and e["id"] not in used
                          and len(tw & words(e["name"])) >= 0.6 * min(len(tw), len(words(e["name"])) or 1)), None)
        tm = _hhmm(hh, mm)
        if match:
            used.add(match["id"])
        if tm and hh < 9:          # a listening room does not start before breakfast
            fix = match["time"] if match else ""
            print(f"  note: Singacoustic: {title[:40]!r} is listed at {tm}; " + (f"using Eventbrite's {fix}" if fix else "time left blank"))
            tm = fix
        elif match and match["time"] and tm and match["time"] != tm:
            print(f"  note: Singacoustic: {title[:40]!r} is {tm} on the venue's page, {match['time']} on Eventbrite; keeping the venue's page")
        row = _batch_row("Singacoustic", date, tm, title, _SING_PAGE % eid, img, _age_in_text(desc),
                         price=_singacoustic_price(desc) or (match["price"] if match else ""))
        row["ticketUrl"] = tix or (match["url"] if match else "")
        if match and match["sold"]:
            row["soldOut"] = True
        out.append(row)
        time.sleep(_SING_PAUSE_S)
    out.extend(_singacoustic_eb_rows(eb, used, seen))   # on Eventbrite only: the open mic
    return out


# ---- HiFi Wine Bar (422 NE 3rd, McMinnville): live DJs and the odd band;
# Squarespace events collection at /upcoming-events. Sep 21 2026.
def parse_hifi(text, today):
    return _sqs_json_rows(text, today, "HiFi Wine Bar", "https://www.hifiwinebar.com/upcoming-events")


# ---- Swan Dive (727 SE Grand): bands, DJs and karaoke most nights;
# Squarespace events collection at /events-2-1 (22 upcoming, Sep 21 2026).
def parse_swandive(text, today):
    return _sqs_json_rows(text, today, "Swan Dive", "https://www.swandivepdx.com/events-2-1")


# ---- The Waypost (3120 N Williams): its homepage embeds a public Google
# Calendar; read as .ics like Starday's (recurring rules expanded). Booking
# is in person ("come in on a Sunday"), so this calendar is the only listing.
def parse_waypost(ics, today):
    out = []
    for r in parse_starday(ics, today):
        nb, addr = VENUE_INFO.get("The Waypost", ("", ""))
        r.update({"venue": "The Waypost", "neighborhood": nb, "address": addr, "venueUrl": "https://thewaypost.com/"})
        out.append(r)
    return out


# ---- Vino Veritas (7835 SE Stark): wine bar, live music Wed & Sat;
# Squarespace events collection at /events (nothing upcoming posted at
# capture, Sep 21 2026 -- fills when they post).
def parse_vinoveritas(text, today):
    return _sqs_json_rows(text, today, "Vino Veritas", "https://www.vinoveritaspdx.com/events")


# ---- The Firkin Tavern (1937 SE 11th): bands Fri/Sat/Mon, open mic Sun;
# WordPress + The Events Calendar REST (empty at capture, Sep 21 2026).
def parse_firkin(text, today):
    return _tribe_rows(text, today, "The Firkin Tavern", "https://firkintavern.com/upcoming-events/", horizon_days=HORIZON_DAYS)


# ---- Dec 3 2026 batch, from Nick's Facebook sweep of Portland music events
# (Nick: "Yes to all"). Each room was read in a real browser first.

def _gcal_venue(ics, today, venue, url, skip=None, keep=None, strip=None,
                price="", age="", repeat_days=None):
    """A public Google Calendar .ics for one room (parse_starday does the
    RRULE/EXDATE work), relabelled; skip/keep/strip are title regexes."""
    nb, addr = VENUE_INFO.get(venue, ("", ""))
    out = []
    for r in parse_starday(ics, today):
        t = r["title"]
        if (skip and skip.search(t)) or (keep and not keep.search(t)):
            continue
        if strip:
            t = strip.sub("", t).strip(" -,!:;") or t
        r.update({"title": t, "venue": venue, "neighborhood": nb, "address": addr, "venueUrl": url})
        if price and not r.get("price"):
            r["price"] = price
        if age and not r.get("age"):
            r["age"] = age
        out.append(r)
    if repeat_days:
        # A title that recurs more than eight times (weekly, not monthly) is a regular; keep
        # only its next few weeks so it can't flood a 180-day feed.
        n = collections.Counter(r["title"].lower() for r in out)
        lim = (today + datetime.timedelta(days=repeat_days)).isoformat()
        out = [r for r in out if n[r["title"].lower()] <= 8 or r["date"] <= lim]
    return out


# Covert Café (803 SE 82nd, Montavilla): bar with bands, comedy, open mics.
# Its /calendar page embeds a public Google Calendar. Every night carries an
# "open today" hours line and there are trivia/D&D/movie nights -- dropped.
# Titles end in their own times and terms ("... 8-10pm, free, 21+").
_COVERT_SKIP = re.compile(r"(?i)\bwe'?re open\b|\bopen today\b|\btrivia\b|dungeons|\bd ?& ?d\b|\bmovies?\b|poetry|\bclosed\b|\bopen mic\b|\bjam\b|\bimprov night\b")
_COVERT_TAIL = re.compile(r"(?i)[\s,!]*(?:\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s*-\s*(?:\d{1,2}(?::\d{2})?\s*(?:am|pm)|close)\b[\s,]*)?(?:every [^,]*,\s*)?(?:free\b)?[\s,]*(?:21\+)?[\s,!.]*$")


def parse_covert(ics, today):
    return _gcal_venue(ics, today, "Covert Café", "https://www.thecovertcafe.com/events",
                       skip=_COVERT_SKIP, strip=_COVERT_TAIL, price="Free", age="21+", repeat_days=28)


# Dublin Pub (6821 SW Beaverton-Hillsdale Hwy, Raleigh Hills). Dec 15 2026, Nick sent
# dubpubpdx.com/musicandevents; the page embeds the pub's public Google Calendar
# (dublinpubpdx@gmail.com). Bands Fri/Sat and some weeknights, a Wednesday blues jam
# hosted by The Fabulous Badcats and a Thursday Irish session -- both kept, they're
# live music. Dropped: food/drink specials, closures, DJ nights.
_DUBLIN_SKIP = re.compile(r"(?i)\btaco|\bburger|happy hour|funday|\bclosed\b|\bDJ\b|\btrivia|karaoke|\btimbers\b|\bwatch party|\bbingo|\bspecial\b")


def parse_dublinpub(ics, today):
    return _gcal_venue(ics, today, "Dublin Pub", "https://www.dubpubpdx.com/musicandevents",
                       skip=_DUBLIN_SKIP, age="21+", repeat_days=28)


# Norse Hall (111 NE 11th, Kerns): Sons of Norway's Grieg Lodge, rented out
# most nights for dance socials, meetings and classes. Two public calendars
# (lodge events + rentals); only nights that read as a concert or band are kept.
_NORSE_KEEP = re.compile(r"(?i)\bconcert|\bchorus\b|\bchoir\b|\borchestra|\bsymphony|\bband\b|\blive music\b|\bpresents\b|\btour\b|\bfestival\b|\bjazz\b|\bbluegrass\b|\bfiddle")
_NORSE_SKIP = re.compile(r"(?i)\bpractice\b|\brehearsal\b|\bmeeting\b|\bboard\b|\bclass\b")


def parse_norsehall(ics, today):
    return _gcal_venue(ics, today, "Norse Hall", "https://www.grieglodge.org/grieg-lodge-calendar",
                       keep=_NORSE_KEEP, skip=_NORSE_SKIP)


# Aurora Vineyards (21338 Oak Ln NE, Aurora): winery with a solo/duo act most
# Thursdays-Saturdays. The Events Calendar REST; music nights are titled
# "<Act> LIVE at Aurora Vineyards" -- everything else (wine walks, pasta
# classes, club pickups, dinners) is skipped. The act's name is the title.
_AURORA_KEEP = re.compile(r"(?i)\blive\b")
_AURORA_STRIP = re.compile(r"(?i)\s*\blive\s+at\s+aurora\s+vineyards?\b.*$")


def parse_aurora(text, today):
    return _tribe_rows(text, today, "Aurora Vineyards", "https://avwine.com/events/",
                       keep=_AURORA_KEEP, strip=_AURORA_STRIP, horizon_days=HORIZON_DAYS)


# The Common Loon (5836 SE 92nd, Lents; ex-Eagle Eye): bands Fri/Sat, karaoke
# after. The site's own admin publishes /api/data: events [{date, title,
# acts[], doors, show, price, age, tickets, image, note}]. Weekly regulars
# (trad session, karaoke, open mic) live in a separate list and stay out.
def parse_commonloon(text, today):
    try:
        data = json.loads(text)
    except Exception:
        return []
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for e in data.get("events") or []:
        try:
            d = datetime.date.fromisoformat(str(e.get("date"))[:10])
        except Exception:
            continue
        if not (today <= d <= horizon):
            continue
        title = _unhtml(e.get("title"))
        if not title or (d, title.lower()) in seen:
            continue
        seen.add((d, title.lower()))
        acts = [a for a in (_unhtml(x) for x in (e.get("acts") or [])) if a and not re.match(r"(?i)a benefit\b", a)]
        show = (e.get("show") or "").strip()
        if re.fullmatch(r"\d{1,2}(?::\d{2})?", show):           # "1:30" next to doors "1pm"
            ap = re.search(r"(?i)([ap])\.?m", e.get("doors") or "")
            show += (ap.group(1).lower() + "m") if ap else "pm"
        tm = to_time(show) or to_time(e.get("doors") or "")
        img = e.get("image") or ""
        if img.startswith("/"):
            img = "https://commonloonpdx.com" + img
        row = _batch_row("The Common Loon", d.isoformat(), tm, title,
                         e.get("tickets") or "https://commonloonpdx.com/shows", img,
                         _age_in_text(e.get("age") or "") or ("21+" if "21" in (e.get("age") or "") else ""),
                         price=_price_in_text(e.get("price") or "") or ("Free" if re.match(r"(?i)\s*free", e.get("price") or "") else ""))
        about = " ".join(x for x in (("With " + ", ".join(acts) + ".") if acts else "", _unhtml(e.get("note"))) if x)
        if about:
            row["about"] = about_cut(about)
        out.append(row)
    return out


# MATO (ma.to) venue pages: MATO lists shows that Instagram/Facebook-only rooms
# post, one page per room. The venue page's ld+json ItemList holds only the
# event URLs; each event page carries a full schema.org Event (name,
# startDate with offset, image, description). Used for rooms with no
# calendar of their own (The Coffin Club, Midtown Beer Garden, Bar Botellón).
def _mato_rows(html, today, venue, skip=None, cap=40):
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    urls = []
    for blob in _LD_JSON.findall(html or ""):
        try:
            j = json.loads(blob)
        except Exception:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") == "ItemList":
                urls += [it.get("url") for it in x.get("itemListElement") or [] if isinstance(it, dict) and it.get("url")]
    out, seen = [], set()
    for u in urls[:cap]:
        try:
            page = fetch(u)
        except Exception as ex:
            print(f"  note: {venue}: MATO event page not read ({type(ex).__name__}): {u}")
            continue
        ev = None
        for blob in _LD_JSON.findall(page):
            try:
                j = json.loads(blob)
            except Exception:
                continue
            for x in (j if isinstance(j, list) else [j]):
                if isinstance(x, dict) and "Event" in str(x.get("@type")):
                    ev = x
        if not ev:
            continue
        title = _unhtml(ev.get("name"))
        if not title or (skip and skip.search(title)):
            continue
        if "Cancelled" in str(ev.get("eventStatus")) or "Postponed" in str(ev.get("eventStatus")):
            continue
        try:
            dt = datetime.datetime.fromisoformat(str(ev.get("startDate")).replace("Z", "+00:00"))
            if dt.tzinfo:
                dt = dt.astimezone(_ASP_PDT)
        except Exception:
            continue
        if not (today <= dt.date() <= horizon) or (dt.date(), title.lower()) in seen:
            continue
        seen.add((dt.date(), title.lower()))
        img = ev.get("image") or ""
        if isinstance(img, list):
            img = img[0] if img else ""
        if isinstance(img, dict):
            img = img.get("url") or ""
        desc = _unhtml(ev.get("description"))
        timed = "T" in str(ev.get("startDate")) and not str(ev.get("startDate")).endswith("T00:00:00")
        row = _batch_row(venue, dt.date().isoformat(), _pt_clock(dt) if timed else "", title, u, img,
                         _age_in_text(desc), price=_price_in_text(desc))
        ab = about_text(desc, title)
        if ab:
            row["about"] = ab
        out.append(row)
    return out


# The Coffin Club (421 SE Grand): goth/darkwave bar; the house dance night
# runs Wed-Sun and is not a show -- its bands and guest DJs are.
_COFFIN_SKIP = re.compile(r"(?i)goth club dancing")


def parse_coffinclub(html, today):
    return _mato_rows(html, today, "The Coffin Club", skip=_COFFIN_SKIP)


def parse_midtown(html, today):
    return _mato_rows(html, today, "Midtown Beer Garden")


def parse_botellon(html, today):
    return _mato_rows(html, today, "Bar Botellón")


# ---- Batch four (Sep 23 2026): six rooms from a Facebook music group that
# post a readable schedule on their own sites. Fixtures in fixtures/intake/.
def _b4_row(venue, title, date, time_, url, img=""):
    nb, addr = VENUE_INFO.get(venue, ("", ""))
    return {"title": title, "venue": venue, "neighborhood": nb, "address": addr,
            "date": date, "time": time_, "venueUrl": url, "imageUrl": img}


_B4_MON = {m: i for i, m in enumerate(["", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def _b4_month(word):
    return _B4_MON.get((word or "").lower()[:3], 0)


def _b4_pm(h, mnt="00"):
    """A bare evening time like '7' or '6:30' -> '7:00 PM' (these rooms don't
    say AM/PM; every show is an afternoon or evening one)."""
    h = int(h)
    ampm = "AM" if h in (10, 11) and False else "PM"
    return f"{h if 1 <= h <= 12 else 12}:{mnt} {ampm}"


# Vancouver Elks Lodge #823: WordPress Events Calendar REST. The lodge
# calendar is mostly members' nights (bingo, cribbage, meetings); keep the
# band nights and dances, drop the rest. Titles end with a time ("7PM").
_ELKS_KEEP = re.compile(r"(?i)\bband\b|\bmusic\b|\blive\b|concert|dancing|\bjam\b")
_ELKS_SKIP = re.compile(r"(?i)bingo|karaoke|meeting|orientation|taco|cribbage|hold-?em|seahawks|races|painting|dinner|stand down|emblem|trivia")
_ELKS_STRIP = re.compile(r"(?i)\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?(?:\s*-\s*\d{1,2}(?::\d{2})?\s*(?:am|pm))?\s*$")


def parse_elks823(text, today):
    return _tribe_rows(text, today, "Vancouver Elks Lodge", "https://elks823.org/events/list/",
                       keep=_ELKS_KEEP, skip=_ELKS_SKIP, strip=_ELKS_STRIP, horizon_days=HORIZON_DAYS)


# Hoku Events (1125 SE Madison): Squarespace events JSON. Private bookings,
# memorials and cancelled nights are on the same calendar.
_HOKU_SKIP = re.compile(r"(?i)private event|celebration of life|cancel+ed|high tea|burlesque|glitter trash")


def parse_hoku(text, today):
    return _sqs_json_rows(text, today, "Hoku Events", "https://www.hoku-events.com/upcoming-events",
                          skip=_HOKU_SKIP, horizon_days=HORIZON_DAYS)


# The Cazadero (Estacada): a hand-typed "LIVE MUSIC LINEUP <year>" page --
# "Month D:" then the band on the next line (sometimes ": Band"). Saturday
# nights; no times on the page.
_CAZ_DATE = re.compile(r"^(?:dec\s+31\s*\(nye\)|([A-Za-z]{3,9})\s*[/ ]?\s*(\d{1,2}))\s*(?:\(.*?\))?\s*:?\s*$", re.I)


def parse_cazadero(html, today):
    lines = [l.strip() for l in BeautifulSoup(html, "html.parser").get_text("\n").split("\n")]
    lines = [l.replace("\u200d", "").strip() for l in lines]
    lines = [l for l in lines if l]
    out, year, i = [], None, 0
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    while i < len(lines):
        l = lines[i]
        if re.fullmatch(r"(?:19|20)\d\d", l) and i and "LINEUP" in lines[i - 1].upper():
            year = int(l); i += 1; continue
        m = _CAZ_DATE.match(l)
        if m and m.group(1) and not _b4_month(m.group(1)):
            m = None        # "Exit 52" is a band, not a date
        if year and m:
            if m.group(1):
                mon, day = _b4_month(m.group(1)), int(m.group(2))
            else:
                mon, day = 12, 31
            title = lines[i + 1] if i + 1 < len(lines) else ""
            title = title.lstrip(": ").rstrip(", ").strip()
            i += 2
            tm_ = _CAZ_DATE.match(title)
            if not (mon and title) or (tm_ and (tm_.group(1) is None or _b4_month(tm_.group(1)))) or "LINEUP" in title.upper():
                continue
            try:
                d = datetime.date(year, mon, day)
            except ValueError:
                continue
            if today <= d <= horizon:
                out.append(_b4_row("The Cazadero", title, d.isoformat(), "", "https://www.thecazadero.com/events"))
            continue
        i += 1
    return out


# Hopworks Brewery (SE Powell): a Popmenu page -- "sept 24 - front porch
# swingers" with "7-9PM" on the next line. Names are often all lowercase.
_HW_LINE = re.compile(r"^([A-Za-z]{3,9})\.?\s+(\d{1,2})\s*-\s*(.+)$")
_HW_TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?\s*(?:-\s*\d{1,2}(?::\d{2})?)?\s*([AP])M$", re.I)


_HW_EB = "https://www.eventbrite.com/o/113763965071"
_HW_EB_SKIP = re.compile(r"(?i)trivia|geeks who drink|bingo|quiz")


def _held_rows(venue):
    """The venue's rows in the last manual_shows.json (the safety net's copy)."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "manual_shows.json")) as fh:
            return [r for r in (json.load(fh).get("shows") or []) if r.get("venue") == venue]
    except Exception:
        return []


def _keep_held_titles(rows, held):
    """A second door words a night differently ("Matt Putnam" vs "Max
    Putnam", case). Slugs come from titles, so a night we already hold on
    the same date with a shared word keeps the title it has (and its poster
    if the new row has none)."""
    words = lambda t: set(re.findall(r"[a-z0-9]{3,}", (t or "").lower()))
    by_date = {}
    for h in held:
        by_date.setdefault(h.get("date"), []).append(h)
    for r in rows:
        for h in by_date.get(r["date"], []):
            if words(h.get("title")) & words(r["title"]):
                r["title"] = h["title"]
                r["imageUrl"] = r.get("imageUrl") or h.get("imageUrl") or ""
                break
    return rows


def _hopworks_eventbrite(html, today):
    """Hopworks' Eventbrite organizer page (Dec 25 2026: second door while
    Cloudflare walls the Popmenu page on the runner). Trivia nights skipped."""
    out = []
    nb, addr = VENUE_INFO.get("Hopworks Brewery", ("", ""))
    for r in parse_barrelroom(html, today):
        if _HW_EB_SKIP.search(r["title"]):
            continue
        r.update({"venue": "Hopworks Brewery", "neighborhood": nb, "address": addr, "age": ""})
        # Eventbrite names read "Josh Cole @ Hopworks Brewery".
        r["title"] = re.sub(r"(?i)\s*(?:@|at)\s+hopworks(?:\s+brewery)?(?:\s*-\s*powell)?\s*$", "", r["title"]).strip() or r["title"]
        if "barrel-room" in (r.get("venueUrl") or ""):
            r["venueUrl"] = _HW_EB
        out.append(r)
    return _keep_held_titles(out, _held_rows("Hopworks Brewery"))


def _hopworks_add_eventbrite(rows, today):
    """Dec 25 2026 (second pass): the Popmenu page held 7 nights to Jan 17
    while Hopworks' own Eventbrite listed 10 to Jan 23 (Josh Cole Jan 10,
    Western Supply Co. Jan 21, Heather & The Starlettes Jan 23 missing).
    Add Eventbrite nights on dates the Popmenu page has nothing for; a date
    it already has stays as Popmenu wrote it (no doubles, no renames)."""
    try:
        eb = _hopworks_eventbrite(fetch(_HW_EB), today)
    except Exception as e:
        print(f"  note: Hopworks Brewery: Eventbrite not read ({type(e).__name__}); Popmenu nights only")
        return rows
    have = {r["date"] for r in rows}
    extra = [r for r in eb if r["date"] not in have]
    if extra:
        print(f"  note: Hopworks Brewery: {len(extra)} night(s) from Eventbrite not on the Popmenu page")
    return rows + extra


def parse_hopworks(html, today):
    if '"upcomingEvents"' in (html or ""):
        return _hopworks_eventbrite(html, today)
    rows = _parse_hopworks_popmenu(html, today)
    return _hopworks_add_eventbrite(rows, today) if rows else rows


def _parse_hopworks_popmenu(html, today):
    """Each show is a Popmenu column: an <h2> "sept 24 - front porch swingers",
    a <p> "7-9PM", and the show's poster as the column's <img> (Sep 23 2026,
    Nick: "fix hopworks posters"). Falls back to the page text if the markup
    changes, so the dates never go missing even if the posters do."""
    soup = BeautifulSoup(html, "html.parser")
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    items = []
    for h in soup.find_all(["h2", "h3"]):
        m = _HW_LINE.match(clean(h.get_text(" ")))
        if not m or not _b4_month(m.group(1)):
            continue
        sec = h.find_parent("section") or h.parent
        p = h.find_next_sibling("p")
        img = ""
        for im in (sec.find_all("img", src=True) if sec else []):
            src = im.get("src", "")
            if src.startswith("http") and "popmenucloud" in src:
                img = src
                break
        items.append((m, clean(p.get_text(" ")) if p else "", img))
    if not items:
        lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
        for i, l in enumerate(lines):
            m = _HW_LINE.match(l)
            if m and _b4_month(m.group(1)):
                items.append((m, lines[i + 1] if i + 1 < len(lines) else "", ""))
    for m, tline, img in items:
        mon = _b4_month(m.group(1))
        title = m.group(3).strip()
        if title == title.lower():
            title = title.title()
        t = ""
        tm = _HW_TIME.match(tline.replace(" ", ""))
        if tm:
            t = f"{int(tm.group(1))}:{tm.group(2) or '00'} {tm.group(3).upper()}M"
        try:
            d = datetime.date(infer_year(mon, today), mon, int(m.group(2)))
        except ValueError:
            continue
        key = (d, title.lower())
        if key in seen or not (today <= d <= horizon):
            continue
        seen.add(key)
        out.append(_b4_row("Hopworks Brewery", title, d.isoformat(), t, "https://www.hopworksbeer.com/live-music", img))
    return out


# Threshold Brewing (SE 79th): a published Google Doc -- "Saturday October
# 3rd" then one or more "Act 6:30 - 8:30" lines (the time sometimes on its
# own line). Lines with no time are the booking roster at the bottom.
# Dec 28 2026 auto-repair (stale 21 days; the doc had all of February): the
# February block writes the weekday AFTER the date ("February 6th Saturday",
# "February 14th - Sunday") and some times "6:30 to 8:30" -- every February
# act landed on Jan 31. An act line with no time (two bands, one slot) is a
# show when the next line is a date or a timed act; "*R" lines are skipped.
_TH_DATE = re.compile(r"^(?:[A-Za-z]+day,?\s+)?([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?(?:\s*[-\u2013,]?\s*[A-Za-z]+day)?$")
_TH_TIME = re.compile(r"-?\s*(\d{1,2}):(\d{2})\s*(?:[-\u2013]|to)\s*\d{1,2}:\d{2}\s*$")
_TH_JUNK = re.compile(r"^\*?\s*R\s*\*?$|^\d{4}\b|^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:\s+\d{4})?$", re.I)


def parse_threshold(html, today):
    lines = [clean(l) for l in BeautifulSoup(html, "html.parser").get_text("\n").split("\n") if l.strip()]
    out, seen, cur = [], set(), None
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    acts, join = [], False     # act lines since the last date/time; "and"/"with" glue

    def add(title, t):
        title = title.strip(" -*")
        key = (cur, title.lower())
        if title and len(title) <= 80 and cur and today <= cur <= horizon and key not in seen:
            seen.add(key)
            out.append(_b4_row("Threshold Brewing", title, cur.isoformat(), t, "https://www.threshold.beer"))

    for l in lines:
        dm = _TH_DATE.match(l)
        if dm and _b4_month(dm.group(1)):
            for a_ in acts:          # acts with no time, still inside the schedule
                add(a_, "")
            acts, join = [], False
            mon = _b4_month(dm.group(1))
            try:
                cur = datetime.date(infer_year(mon, today), mon, int(dm.group(2)))
            except ValueError:
                cur = None
            continue
        if cur is None or _TH_JUNK.match(l):
            continue
        if l.lower() in ("and", "with", "&", "w/", "+"):
            if acts:
                acts[-1] += " " + l
                join = True
            continue
        tm = _TH_TIME.search(l)
        if tm:
            title = l[:tm.start()].strip(" -*")
            if title and join and acts:
                acts[-1] += " " + title
                title = ""
            if not title and acts:
                title = acts.pop()
            for a_ in acts:
                add(a_, "")
            add(title, _b4_pm(tm.group(1), tm.group(2)))
            acts, join = [], False
            continue
        if join and acts:
            acts[-1] += " " + l
            join = False
        else:
            acts.append(l)
    return out          # acts left after the last date are the booking roster


# Beach Hut Deli, Tigard store: "Sep / 26 / Madson Madness / Music starts
# Saturday at 7 PM ..." -- a month, a day, the act, then a line with the time.
_BH_TIME = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(?:[-\u2013]\s*\d{1,2}(?::\d{2})?\s*)?([ap])m", re.I)
_BH_SKIP = re.compile(r"(?i)poker|trivia|bingo|karaoke|\bno music\b|\bclosed\b")


def parse_beachhut(html, today):
    soup = BeautifulSoup(html, "html.parser")
    lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
    out, seen, past = [], set(), []
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    # Dec 21 2026 (Monday audit): New Year's Eve with Bootleg Ridge was missed
    # -- its first line is only "7:30-8:30 PM | MEET & MINGLE"; the band is
    # named further down -- while "Xmas Eve No Music" got in. The whole blurb,
    # up to the next date, now decides; a ticket link in it is kept.
    heads = [i for i in range(len(lines) - 1) if re.fullmatch(r"[A-Za-z]{3}", lines[i])
             and _b4_month(lines[i]) and re.fullmatch(r"\d{1,2}", lines[i + 1])]
    tickets = {}
    for a in soup.select('a[href*="tickettomato.com/event/"]'):
        h = a.find_previous("h3")
        if h:
            tickets.setdefault(h.get_text(" ", strip=True).lower(), a["href"].split("?")[0])
    photos = {}
    for ph in soup.select(".eventPhoto"):
        u, h = re.search(r"url\(['\"]?(https?://[^)'\"]+)", ph.get("style") or ""), ph.find_next("h3")
        if u and h:
            photos.setdefault(h.get_text(" ", strip=True).lower(), u.group(1))
    for i in range(len(lines) - 3):
        mon = _b4_month(lines[i]) if re.fullmatch(r"[A-Za-z]{3}", lines[i]) else 0
        if not mon or not re.fullmatch(r"\d{1,2}", lines[i + 1]):
            continue
        title, desc = lines[i + 2], lines[i + 3]
        if _BH_SKIP.search(title):
            continue
        # Nov 1 2026: _next_date, not infer_year -- on Nov 1 the page still
        # listed only October, which infer_year pushed to Oct 2027.
        d = _next_date(today, mon, int(lines[i + 1]))
        if not d:
            continue
        tm = _BH_TIME.search(desc)
        t = f"{int(tm.group(1))}:{tm.group(2) or '00'} {tm.group(3).upper()}M" if tm else ""
        end = min([h for h in heads if h > i] + [i + 15])
        if not re.search(r"(?i)music|jam|band|live", " ".join(lines[i + 2:end])):
            continue
        key = (d, title.lower())
        if key in seen or d > horizon:
            continue
        seen.add(key)
        row = _b4_row("Beach Hut Deli Tigard", title, d.isoformat(), t, "https://beachhutdeli.com/store/tigard/")
        if photos.get(title.lower()):
            row["imageUrl"] = photos[title.lower()]
        if tickets.get(title.lower()):
            row["ticketUrl"] = tickets[title.lower()]
        (out if d >= today else past).append(row)
    # Nothing upcoming (the page still shows last month): return the past
    # rows so the scrape loop reports "nothing upcoming posted yet" (quiet)
    # instead of "page shape likely changed".
    return out or past


# ---- Topaz Farm (Sauvie Island): a summer concert series on the farm
# (July-August). Its /live-music page is hand-laid Squarespace: per show, an
# image block linked to tickets.topazfarm.com, then a text block that opens
# "FRIDAY, JULY 10, 2026 6:30 PM <Title> [SOLD OUT] [WITH <Opener>] <blurb>".
# Nick's ask, Sep 21 2026; the season had ended, so the reader waits for 2027.
_TOPAZ_HEAD = re.compile(r"(?i)^\s*(?:mon|tues?|wednes|thurs?|fri|satur|sun)day,?\s+([a-z]+)\s+(\d{1,2}),?\s+(\d{4})\s+(\d{1,2}(?::\d{2})?\s*[ap]m)\s+(.*)$", re.S)


def parse_topaz(html, today):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html or "", "html.parser")
    main = soup.find("main") or soup
    blocks = main.select(".sqs-block")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for i, b in enumerate(blocks):
        if "sqs-block-html" not in " ".join(b.get("class", [])):
            continue
        text = _unhtml(b.get_text(" ", strip=True))
        m = _TOPAZ_HEAD.match(text)
        if not m:
            continue
        mon = MONTHS.get(m.group(1)[:3].title())
        if not mon:
            continue
        try:
            d = datetime.date(int(m.group(3)), mon, int(m.group(2)))
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        rest = m.group(5)
        # title runs to "SOLD OUT", "WITH <opener>", or the first sentence of the blurb
        sold = bool(re.search(r"(?i)\bsold\s+out\b", rest[:120]))
        rest_clean = re.sub(r"(?i)\s*\bsold\s+out\b", "", rest, count=1)
        mm = re.match(r"(.+?)\s+WITH\s+([A-Z0-9][A-Z0-9 &'()/.,-]+?)(?=\s+[A-Z][a-z]|\s*$)", rest_clean)
        if mm:
            title = mm.group(1).strip()
            opener = mm.group(2).strip().title()
            title = f"{title} with {opener}"
        else:
            title = re.split(r"(?<=[a-z0-9)])\s+(?=[A-Z][a-z]+\s+[a-z])", rest_clean, maxsplit=1)[0].strip()
        if sold:
            title = "SOLD OUT: " + title
        # poster + ticket link from the image block just above
        img, url = "", "https://topazfarm.com/live-music"
        for j in range(i - 1, max(-1, i - 3), -1):
            if j < 0:
                break
            im = blocks[j].find("img")
            if im:
                img = im.get("data-src") or im.get("src") or ""
                a = blocks[j].find("a", href=True)
                if a and "topazfarm" in a["href"]:
                    url = a["href"]
                break
        age = _age_in_text(text) or ("all-ages" if re.search(r"(?i)all-ages show", text) else "")
        out.append(_batch_row("Topaz Farm", d.isoformat(), to_time(m.group(4)) or "", title, url, img, age, price=_price_in_text(text)))
    return out


def _next_date(today, month, day):
    """Month/day with no year on a lineup page: this year, unless that is more
    than 60 days behind today, in which case next year (a December page
    listing January). None for impossible dates."""
    for y in (today.year, today.year + 1):
        try:
            d = datetime.date(y, month, day)
        except ValueError:
            return None
        if d >= today - datetime.timedelta(days=60):
            if (d - today).days > 303:   # last month's, seen in January (Jan 1 2027)
                return d.replace(year=y - 1)
            return d
    return None


# ---- The Lyons Den (Seaside): Squarespace events at /events.
def parse_lyonsden(text, today):
    rows = _sqs_json_rows(text, today, "The Lyons Den", "https://www.lyonsdenevents.com/events")
    for r in rows:
        r["title"] = re.sub(r"(?i)\s*live\s*@\s*the lyons den\s*$", "", r["title"]).strip()
    return rows


# ---- Southern Oregon (Sep 29 2026, Nick): Ashland Armory, Talent Club, Britt.

# Ashland Armory (Live at the Armory): Squarespace events at /calendar-of-events.
# The excerpt is empty; the age is in the body, and nearly every show reads
# "All Ages ... Full Bar 21+ w/ valid ID" -- the bar line is not the show's age.
_ARMORY_BASE = "http://www.liveatthearmory.com/calendar-of-events"


def _armory_listings(html, today):
    """Dec 25 2026: the Armory's site was rebuilt (Astro, off Squarespace);
    the old ?format=json URL now lands on the homepage, whose "Upcoming
    shows" list is one <article class="listing"> per night: time.day
    datetime, h3 link, img.artist, "Great Hall · All Ages", "Doors 7:00 PM"
    / "Show 8:00 PM", price, ticket link."""
    import html as _h
    out, seen = [], set()
    soup = BeautifulSoup(html, "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    origin = "https://www.liveatthearmory.com"
    for a in soup.select("article.listing"):
        tm_el, h = a.select_one("time[datetime]"), a.select_one("h3")
        date = (tm_el.get("datetime") or "")[:10] if tm_el else ""
        title = clean(_h.unescape(h.get_text(" "))) if h else ""
        if not title or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            continue
        if not (today <= datetime.date.fromisoformat(date) <= horizon) or (date, title.lower()) in seen:
            continue
        seen.add((date, title.lower()))
        link = h.find("a")
        href = (link.get("href") or "") if link else ""
        url = origin + href if href.startswith("/") else (href or origin + "/")
        timing = clean(a.select_one(".timing").get_text(" ")) if a.select_one(".timing") else ""
        m = re.search(r"(?i)show\s+(\d{1,2}:\d{2}\s*[AP]M)", timing) or re.search(r"(?i)doors\s+(\d{1,2}:\d{2}\s*[AP]M)", timing)
        tm = to_time(m.group(1)) if m else ""
        im = a.select_one("img.artist") or a.select_one("img")
        src = (im.get("src") or "") if im else ""
        img = origin + src if src.startswith("/") else src
        billing = clean(a.select_one(".billing").get_text(" ")) if a.select_one(".billing") else ""
        age = _age_in_text(billing) or ("all-ages" if re.search(r"(?i)all\s*ages", billing) else "")
        pr = a.select_one(".price")
        row = _batch_row("Ashland Armory", date, tm, title, url, img, age,
                         price=re.sub(r"(?i)\s+adv\s+\$", " adv / $", clean(pr.get_text(" "))) if pr else "")
        tk = a.select_one("a.ticket")
        if tk and (tk.get("href") or "").startswith("http"):
            row["ticketUrl"] = tk["href"]
        lu = a.select_one(".lineup")
        if lu:
            row["about"] = about_cut(clean(lu.get_text(" ")))
        out.append(row)
    return out


def parse_armory(text, today):
    # Dec 25 2026 (auto-repair): 0 rows two nights running with no WARN and,
    # being may_be_empty, no capture -- a non-JSON answer read as an empty
    # calendar. Say what the runner was served so the health line shows it.
    try:
        _d = json.loads(text)
    except Exception:
        # Dec 25 2026 (second pass): the runner got a 60 KB HTML page titled
        # "Live music in Ashland, Oregon | Live at the Armory" -- ?format=json
        # no longer answers JSON. Read it as a Squarespace event list; if
        # that finds nothing, keep the page for og/health/ and say so.
        rows = _armory_listings(text or "", today) or \
            _squarespace_events(text or "", today, "Ashland Armory", "http://www.liveatthearmory.com")
        if rows:
            print(f"  note: Ashland Armory: ?format=json served HTML; read {len(rows)} from its event list")
            return rows
        EARLY_STOP_PAGES["Ashland Armory (liveatthearmory.com)"] = text or ""
        t = re.search(r"(?is)<title[^>]*>(.*?)</title>", text or "")
        raise ValueError(f"not JSON ({len(text or '')} bytes, title {clean(t.group(1))[:60]!r})" if t
                         else f"not JSON ({len(text or '')} bytes: {clean((text or '')[:80])!r})")
    if isinstance(_d, dict) and not (_d.get("upcoming") or []) and not (_d.get("past") or []):
        print(f"  note: Ashland Armory: JSON holds no upcoming or past items (keys {sorted(_d)[:8]})")
    rows = _sqs_json_rows(text, today, "Ashland Armory", "http://www.liveatthearmory.com")
    try:
        bodies = {(e.get("fullUrl") or ""): _unhtml(e.get("body")) for e in (json.loads(text).get("upcoming") or [])}
    except Exception:
        bodies = {}
    for r in rows:
        b = bodies.get(r["venueUrl"].replace("http://www.liveatthearmory.com", ""), "")
        if re.search(r"(?i)\ball[\s-]+ages\b", b):
            r["age"] = "all-ages"
        elif re.search(r"(?i)\b21\s*\+|\b21 and over\b", b):
            r["age"] = "21+"
    return rows


# Talent Club (Talent, between Ashland and Medford): Elementor post loop at
# /live-music/, one <article> per show with the venue's own category
# (live-music / comedy), a date line, a time line, an h5 title and the poster.
# The room is 21+ only (their footer), so every show is.
_TALENT_PAGE = "https://talentclublive.com/live-music/"


def parse_talentclub(html, today):
    import html as _h
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for art in re.split(r"<article\b", html or "")[1:]:
        art = art.split("</article>")[0]
        cats = set(re.findall(r"event_category-([\w-]+)", art[:600]))
        if not (cats & {"live-music", "comedy"}):
            continue
        link = re.search(r'href="(https://talentclublive\.com/event/[^"]+)"', art)
        title = re.search(r'<h\d[^>]*elementor-heading-title[^>]*>(.*?)</h\d>', art, re.S)
        info = [clean(_h.unescape(t)) for t in re.findall(r'elementor-post-info__item[^>]*>\s*([^<]*?)\s*<', art)]
        if not (link and title and info):
            continue
        try:
            d = datetime.datetime.strptime(info[0], "%A, %B %d, %Y").date()
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        name = _unhtml(title.group(1))
        tm = next((to_time(x) for x in info[1:] if to_time(x)), "")
        key = (d, name.lower())
        if not name or key in seen:
            continue
        seen.add(key)
        img = re.search(r'<img[^>]+src="([^"]+)"', art)
        out.append(_batch_row("Talent Club", d.isoformat(), tm, name, link.group(1),
                              img.group(1) if img else "", "21+", "comedy" in cats))
    return out


# Britt Music & Arts Festival: tiles on britt.org/events/ (grid and calendar
# views repeat them). Only Britt Pavilion shows are kept -- off-season events
# at other rooms (a winery, Jacksonville City Hall, Gold Beach) are not the
# Pavilion's address. Dates carry no year: the next one on or after the week
# just gone. The Pavilion season is June to September, so this source is
# empty most of the year (may_be_empty). Comedy headliners play the Pavilion
# too; each show's own page says so ("comedian", "stand-up special").
_BRITT_PAGE = "https://britt.org/events/"
_BRITT_COMEDY = re.compile(r"(?i)\bcomedian\b|\bstand-?up (?:special|comedy|comic|tour)")


def _britt_is_comedy(page_html):
    return bool(_BRITT_COMEDY.search(_unhtml(page_html or "")))


def parse_britt(html, today):
    out, seen = [], set()
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    for tile in re.split(r'<div class="tile--event\b', html or "")[1:]:
        link = re.search(r'href="(https://britt\.org/events/[^"]+)"', tile)
        title = re.search(r'<a class="h5"[^>]*>(.*?)</a>', tile, re.S)
        md = re.search(r'<span class="month">\s*([A-Za-z]{3})\w*\.?\s+(\d{1,2})', tile)
        loc = re.search(r'<p class="meta location[^"]*">\s*(.*?)\s*</p>', tile, re.S)
        if not (link and title and md and loc) or link.group(1) in seen:
            continue
        seen.add(link.group(1))
        if "britt pavilion" not in _unhtml(loc.group(1)).lower():
            continue
        try:
            d = datetime.datetime.strptime("%s %s %d" % (md.group(1).title(), md.group(2), today.year), "%b %d %Y").date()
        except ValueError:
            continue
        if d < today - datetime.timedelta(days=7):
            d = d.replace(year=d.year + 1)
        elif (d - today).days > 303:   # last month's, seen in January
            d = d.replace(year=d.year - 1)
        if not (today <= d <= horizon):
            continue
        tm = re.search(r'<span class="time">\s*([^<]+)', tile)
        img = re.search(r'<img[^>]+src="([^"]+)"', tile)
        comedy = False
        try:
            comedy = _britt_is_comedy(fetch(link.group(1)))
        except Exception:
            pass
        out.append(_batch_row("Britt Pavilion", d.isoformat(), to_time(tm.group(1)) if tm else "",
                              _unhtml(title.group(1)), link.group(1), img.group(1) if img else "", "", comedy))
    return out


# ---- Birch Street Uptown Lounge (Camas): a hand-typed lineup page,
# "Friday, September 25th: Bass & Face" per line; music Fri/Sat 8-11 PM.
_BIRCH_LINE = re.compile(r"(?i)\b(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*[:\-\u2013\u2014]\s*(.+?)(?=\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+[a-z]+\s+\d{1,2}|$)")
# Dec 21 2026 (Monday audit): "New Year's Eve: Robby Mayer 9-Midnight" has no
# weekday or date, so it ran on into Dec 26's title and Dec 31 was missing.
_BIRCH_NYE = re.compile(r"(?i)\bnew year[\u2019']?s eve\s*[:\-\u2013\u2014]")
_BIRCH_SET = re.compile(r"(?i)\s+(\d{1,2})(?::(\d\d))?\s*(?:pm)?\s*(?:-|\u2013|to)\s*(?:midnight|\d{1,2}(?::\d\d)?\s*(?:[ap]\.?m\.?)?)\s*$")


def parse_birchstreet(html, today):
    from bs4 import BeautifulSoup
    text = re.sub(r"[\u200b\u00a0\s]+", " ", BeautifulSoup(html or "", "html.parser").get_text(" "))
    text = _BIRCH_NYE.sub(lambda m: "Thursday, December 31st:", text)
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for m in _BIRCH_LINE.finditer(text):
        mon = MONTHS.get(m.group(1)[:3].title())
        if not mon:
            continue
        d = _next_date(today, mon, int(m.group(2)))
        title = re.split(r"(?i)\s+bottom of page|\s+top of page|(?:\s+[A-Z]{1,2}\b){2,}", m.group(3))[0].strip(" .\u200b")
        if not d or not title or len(title) > 90 or not (today <= d <= horizon):
            continue
        if re.match(r"(?i)closed\b", title):
            continue
        tm = "8:00 PM"
        st = _BIRCH_SET.search(title)
        if st and 1 <= int(st.group(1)) <= 11:
            tm, title = f"{int(st.group(1))}:{st.group(2) or '00'} PM", title[:st.start()].strip()
        out.append(_batch_row("Birch Street Uptown Lounge", d.isoformat(), tm, title,
                              "https://www.birchstreetuptownlounge.com/music-at-birch-street", "", ""))
    return out


# ---- Montavilla Station (417 SE 80th): the homepage lists the month's bands
# under a month heading, "9/4 Fun Guys 9/5 Rob and Josh ...".
_MONTAVILLA_LINE = re.compile(r"\b(\d{1,2})/(\d{1,2})\s+(.+?)(?=\s+\d{1,2}/\d{1,2}\s|\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\b|\s+WANNA PLAY|$)")


def parse_montavilla(html, today):
    """Dec 31 2026: the site hangs up on the runner's plain requests and "may_be_empty" hid it, so two months of band
    nights were missing: now read with a browser's handshake. "TBD" nights and karaoke are not shows."""
    from bs4 import BeautifulSoup
    text = re.sub(r"\s+", " ", BeautifulSoup(html or "", "html.parser").get_text(" "))
    i = text.find("WANNA PLAY")
    j = max(text.rfind(mname, 0, i if i > 0 else len(text)) for mname in ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"))
    segment = text[max(0, j - 4000):i if i > 0 else len(text)]
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for m in _MONTAVILLA_LINE.finditer(segment):
        d = _next_date(today, int(m.group(1)), int(m.group(2)))
        title = m.group(3).strip(" .")
        if not d or not title or len(title) > 80 or not (today <= d <= horizon) or re.search(r"(?i)^tb[ad]$|karaoke", title):
            continue
        out.append(_batch_row("Montavilla Station", d.isoformat(), "", title, "https://montavillastation.com/", "", ""))
    return out


# ---- Winona Grange #271 (Tualatin): a community hall whose calendar
# (Events Manager, /events.ics) is mostly rentals -- dog training, quilting,
# choir rehearsals. Only the public music-and-dance nights are kept: ceilis,
# square and contra dances, barn dances, concerts. Allow-list, not a drop list,
# because the hall's routine bookings would otherwise flood the feed.
_WINONA_KEEP = re.compile(r"(?i)\bceili|\bsquare dance|\bcontra\b|\bbarn dance|\bconcert\b|\blive music\b|\bsongwriter|\bbluegrass\b|\bjam\b(?!.*\bukulele)")


def parse_winona(ics, today):
    out = []
    for r in parse_starday(ics, today):
        if not _WINONA_KEEP.search(r.get("title") or ""):
            continue
        nb, addr = VENUE_INFO.get("Winona Grange", ("", ""))
        r.update({"venue": "Winona Grange", "neighborhood": nb, "address": addr, "venueUrl": "https://winonagrange271.org/events/"})
        out.append(r)
    return out


# ---- Cascade Tickets (cascadetickets.com): Kesey Enterprises / Double Tee's
# box office, a Rockhouse (RHP) event site with one listing page per room.
# Same markup as Alberta Rose: .rhp-event__info--list per show, the date in
# .singleEventDate, "Show: 7:30 pm" in .eventDateDetails, age in
# .eventAgeRestriction. One reader, one page per room (Sep 21 2026).
def _cascade_rows(html, today, venue):
    soup = BeautifulSoup(html or "", "html.parser")
    img_by_url = _img_map_by_event_url(soup)
    out, seen = [], set()
    for info in soup.select(".rhp-event__info--list"):
        row = info.find_parent(class_="row") or info.parent
        # the date and image sit in the sibling column; climb to the row that holds both
        outer = row
        for _ in range(3):
            if outer is not None and not outer.select_one(".singleEventDate"):
                outer = outer.find_parent(class_="row")
        a = info.find("a", href=True)
        if not a:
            continue
        te = info.select_one(".rhp-event__title--list")
        title = clean(te.get_text(" ")) if te else clean(a.get_text(" "))
        title = re.sub(r"^(SOLD OUT|CANCELLED|POSTPONED)[:\s-]*", "", title, flags=re.I).strip()
        de = outer.select_one(".singleEventDate") if outer is not None else None
        date = _ar_date(clean(de.get_text(" ")) if de else "", today)
        if not (title and date):
            continue
        url = a["href"]
        showtime = ""
        det = info.select_one(".eventDateDetails")
        if det:
            sm = re.search(r"Show:?\s*([\d:]+\s*[ap]m)", clean(det.get_text(" ")), re.I)
            if sm:
                showtime = to_time(sm.group(1))
        ae = info.select_one(".eventAgeRestriction")
        age = _age_in_text(clean(ae.get_text(" "))) if ae else ""
        key = (date, title.lower())
        if key in seen:
            continue
        seen.add(key)
        nb, addr = VENUE_INFO.get(venue, ("", ""))
        out.append({"title": title, "venue": venue, "neighborhood": nb, "address": addr,
                    "date": date, "time": showtime, "venueUrl": url, "age": age,
                    "imageUrl": img_by_url.get((url or "").split("?")[0], "")})
    return out


def parse_mcdonald(html, today):
    return _cascade_rows(html, today, "McDonald Theatre")


def parse_cuthbert(html, today):
    return _cascade_rows(html, today, "Cuthbert Amphitheater")


def parse_lolasroom(html, today):
    return _cascade_rows(html, today, "Lola's Room")


# ---- WOW Hall (Eugene): WordPress + The Events Calendar REST. The calendar
# also carries the hall's board and committee meetings; those are dropped.
def parse_wowhall(text, today):
    rows = _tribe_rows(text, today, "WOW Hall", "https://wowhall.org/calendar/", horizon_days=HORIZON_DAYS)
    # Also the hall's rentals: a weekly dance class, the City Club lunch
    # meeting, the history museum's talk (first live pull, Sep 21 2026).
    return [r for r in rows if not re.search(r"(?i)\bmeeting\b|\bccpa\b|dance empowered|\bcity club\b|history pubs?\b|\bclass(es)?\b|\bworkshop\b|\bboard\b|\blegislative\b", r.get("title") or "")]



# ---- Olsen Run Comedy Club & Lounge (44 E 7th Ave, Eugene). Jan 1 2027, Nick:
# "just booked Dave Attell. So I think you probably need that venue." The site
# is a Shopify shop: each act is a product, each set a variant whose options are
# DATE ("FRIDAY - FEBRUARY 26th 2027"), TIME ("8:30PM - LATE SHOW") and often
# TICKET TYPE. One row per date and time, the cheapest ticket as the price; a
# set is sold out when none of its tickets can be bought. Gift cards have no
# DATE. AXS resells some of these; the club's own page is the real box office.
_OLSEN_DATE = re.compile(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b[\s,-]*(20\d\d)")
_OLSEN_TIME = re.compile(r"(?i)\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b")


def _olsen_title(s):
    """'SHENG WANG - WORK IN PROGRESS' -> 'Sheng Wang: Work in Progress'; T.J. and O'Brien keep their capitals."""
    s = re.sub(r"\s+", " ", _unhtml(s)).strip()
    if s.upper() == s:
        small = {"a", "an", "and", "at", "by", "for", "in", "of", "on", "or", "the", "to", "with"}
        up = lambda m: m.group(0).upper()
        words = s.lower().split(" ")
        for i, w in enumerate(words):
            if i == 0 or w not in small or words[i - 1] == "-":
                w = re.sub(r"(?<![\w'\u2019])\w", up, w)
                words[i] = re.sub(r"(?<=^[OD]['\u2019])\w", up, w)
        s = " ".join(words)
    return re.sub(r"\s+[-\u2013\u2014]\s+", ": ", s, count=1)


def parse_olsenrun(text, today):
    if (text or "").lstrip()[:1] == "<":   # the browser tier's page wraps the JSON in <pre>
        pre = BeautifulSoup(text, "html.parser").find("pre")
        text = pre.get_text() if pre else ""
    try:
        products = json.loads(text or "").get("products") or []
    except Exception:
        return []
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for p in products:
        names = [(o.get("name") or "").strip().lower() for o in p.get("options") or []]
        if "date" not in names or "time" not in names:
            continue
        kd, kt = "option%d" % (names.index("date") + 1), "option%d" % (names.index("time") + 1)
        sets = {}
        for v in p.get("variants") or []:
            m, t = _OLSEN_DATE.search(v.get(kd) or ""), _OLSEN_TIME.search(v.get(kt) or "")
            if not m:
                continue
            try:
                d = datetime.date(int(m.group(3)), MONTHS[m.group(1)[:3].title()], int(m.group(2)))
            except ValueError:
                continue
            tm = _hhmm(int(t.group(1)) % 12 + (12 if t.group(3).lower() == "p" else 0), int(t.group(2) or 0)) if t else ""
            sets.setdefault((d, tm), []).append(v)
        title = _olsen_title(p.get("title"))
        body = _unhtml(re.sub(r"<[^>]+>", " ", p.get("body_html") or ""))
        about = re.sub(r"(?is)^.*?\bTHE SHOW\s*:|\bADMISSION\s*:.*$", "", body)
        about = about_text(about, title)
        img = ((p.get("images") or [{}])[0] or {}).get("src") or ""
        if img.startswith("http"):      # press photos run to 4000x6000
            img += ("&" if "?" in img else "?") + "width=1200"
        for (d, tm), vs in sorted(sets.items(), key=lambda kv: kv[0][0]):
            if not (today <= d <= horizon):
                continue
            # Tribute bands and dueling pianos are music; a medium is neither.
            music = re.search(r"(?i)\btribute\b|\bdueling pianos\b|\blive music\b", title)
            row = _batch_row("Olsen Run Comedy Club", d.isoformat(), tm, title,
                             "https://olsenrun.com/products/" + (p.get("handle") or ""), img, _age_in_text(body), not music)
            if re.search(r"(?i)\b(?:psychic|renowned) medium\b", body):
                row["contentType"] = "other"
            buy = [v for v in vs if v.get("available")]
            prices = [float(v["price"]) for v in (buy or vs) if v.get("price")]
            if prices and min(prices) > 0:
                row["price"] = "$" + ("%.2f" % min(prices)).replace(".00", "")
            if not buy:
                row["soldOut"] = True
            if about:
                row["about"] = about_cut(about)
            out.append(row)
    return out


# ---- PRAx (Patricia Valian Reser Center for the Creative Arts, Oregon State,
# Corvallis). Dec 15 2026: Kerstan Ruffer (Bernese Mountain Series) asked for
# it -- "Detrick Concert Hall ... I'm going Friday for Alex and Tatiana
# Hargreaves". Drupal 11 "Upcoming Events" view, filtered to the site's own
# Music category (171), 30 cards a page, ?page=0.. Each card:
#   h3.card-title / p.text-uppercase (categories) / span "Friday, Dec. 18, 7 p.m."
#   (next year's dates carry the year: "Jan. 6, 2027, 7:30 p.m.") / span hall /
#   a "Find Out More" -> /events/<slug>; poster in the card's first <img>.
# One venue, "PRAx" (its halls -- Detrick Hall, Ray Theater -- share the address).
_PRAX_BASE = "https://prax.oregonstate.edu"
_PRAX_DATE = re.compile(r"(?:[A-Za-z]+day,\s+)?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})"
                        r"(?:,\s*(20\d\d))?(?:,\s*(\d{1,2})(?::(\d{2}))?\s*(?:[–-]\s*\d{1,2}(?::\d{2})?\s*)?([ap])\.?m\.?)?", re.I)
_PRAX_SKIP = re.compile(r"(?i)\bcancel+ed\b|\bpostponed\b|\bfor students\b|\bperformance for students\b|\bworkshop\b|\bclass\b|\bmasterclass\b")


def parse_prax(text, today):
    soup = BeautifulSoup(text or "", "html.parser")
    nb, addr = VENUE_INFO.get("PRAx", ("Corvallis", ""))
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out = []
    for card in soup.select(".card"):
        h = card.select_one(".card-title")
        if not h:
            continue
        title = re.sub(r"\s+", " ", h.get_text(" ", strip=True))
        if not title or _PRAX_SKIP.search(title):
            continue
        title = re.sub(r"(?i)^rescheduled:\s*", "", title)
        cats = (card.select_one("p.text-uppercase") or h).get_text(" ", strip=True).lower()
        if "music" not in cats:
            continue
        spans = [sp.get_text(" ", strip=True) for sp in card.select(".card-body span")]
        m = None
        for sp in spans:
            m = _PRAX_DATE.search(sp)
            if m:
                break
        if not m:
            continue
        mon = MONTHS[m.group(1)[:3].title()]
        day_n = int(m.group(2))
        if m.group(3):
            yr = int(m.group(3))
        else:
            yr = today.year + 1 if (mon, day_n) < (today.month, today.day) else infer_year(mon, today)
        try:
            d = datetime.date(yr, mon, day_n)
        except ValueError:
            continue
        if not (today <= d <= horizon):
            continue
        tm = ""
        if m.group(4):
            hh = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "p" else 0)
            tm = _hhmm(hh, int(m.group(5) or 0))
        a = card.select_one('a[href*="/events/"]') or h.find("a")
        href = a.get("href") if a else ""
        if href and href.startswith("/"):
            href = _PRAX_BASE + href
        img = card.find("img")
        src = (img.get("src") or "") if img else ""
        if src.startswith("/"):
            src = _PRAX_BASE + src
        out.append({"title": title, "venue": "PRAx", "neighborhood": nb, "address": addr,
                    "date": d.isoformat(), "time": tm,
                    "venueUrl": href or _PRAX_BASE + "/upcoming-events", "imageUrl": src, "age": "All ages"})
    return out


# ---- Stumptown Music Hall (1310 NE 9th Ave, Lloyd). AEG's venue sites load
# their calendar from one public JSON blob per venue (415 = this room); every
# event carries local wall-clock times, the AXS ticket link, an age line, the
# act's bio and AXS images. Educated guesses (Oct 21 rule): a 00:00 show time
# is AEG's "not set yet", so the time stays blank; "All Ages to Enter, 21 &
# Over to Drink" is ENTRY all ages (the generic _norm_age reads it as 21+);
# 16+ isn't a value the feed can hold, so it stays unknown.
SMH_FEED = "https://aegwebprod.blob.core.windows.net/json/events/415/events.json"


def _aeg_img(e):
    best = None
    for key in ("media", "relatedMedia"):
        m = e.get(key) or {}
        for v in (m.values() if isinstance(m, dict) else m):
            if isinstance(v, dict) and str(v.get("file_name", "")).startswith("http") \
               and "/defaults/" not in v["file_name"]:      # AXS grey placeholder
                try:      # AEG serves sizes as numbers on some events, text on others
                    area = int(float(v.get("width") or 0)) * int(float(v.get("height") or 0))
                except (TypeError, ValueError):
                    area = 0
                if best is None or area > best[0]:
                    best = (area, v["file_name"])
        if best:
            return best[1]
    return ""


def _aeg_age(text):
    t = clean(_unhtml(text))
    if re.search(r"(?i)\ball\s*ages\s*to\s*enter\b", t):
        return "all-ages"
    return _norm_age(t)


def _aeg_rows(text, today, venue, home):
    try:
        data = json.loads(text)
    except Exception:
        return []
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for e in data.get("events") or []:
        if e.get("active") is False:
            continue
        t = e.get("title") or {}
        head = _unhtml(t.get("headlinersText") or t.get("eventTitleText"))
        if not head:
            continue
        sup = _unhtml(t.get("supportingText"))
        title = f"{head} (w/ {sup})" if sup else head
        try:
            dt = datetime.datetime.fromisoformat((e.get("eventDateTime") or "")[:19])
        except Exception:
            continue
        if not (today <= dt.date() <= horizon):
            continue
        key = (dt.date().isoformat(), title.lower())
        if key in seen:
            continue
        seen.add(key)
        tm = "" if (dt.hour, dt.minute) == (0, 0) else _pt_clock(dt)
        tix = ((e.get("ticketing") or {}).get("url") or "").strip()
        row = _batch_row(venue, dt.date().isoformat(), tm, title, home,
                         _aeg_img(e), _aeg_age(e.get("age")))
        if tix.startswith("http"):
            row["ticketUrl"] = tix
        lo = re.sub(r"[^\d.]", "", str(e.get("ticketPriceLow") or ""))
        if lo and float(lo) > 0:
            row["price"] = "$%d" % round(float(lo))
        about = about_text(e.get("bio"), title)
        if about:
            row["about"] = about_cut(about)
        out.append(row)
    return out


def parse_stumptown_music_hall(text, today):
    return _aeg_rows(text, today, "Stumptown Music Hall", "https://www.stumptownmusichall.com/calendar")

# ===== Jan 1 2027 venue hunt: three rooms nobody was listing ================
# Rose City Book Pub (1329 NE Fremont): a bookshop bar with free music most nights. Its Squarespace calendar hands out
# one month at a time (items, not upcoming), newest first, so the months are asked for one by one until one holds no
# music. Trivia, writing groups, zine and craft nights share the calendar, so only titles that read as music are kept.
_RCBP_URL = "https://www.rosecitybookpub.com/events-1?format=json"
_RCBP_MONTHS = 6
_RCBP_KEEP = re.compile(r"(?i)\blive music\b|^music\b|\bjazz\b|\bblues\b|\bbluegrass\b|\bfolk\b|\bhouse band\b|\bsongwriter|"
                        r"\btrad music\b|\bpub sing\b|\bconcert\b|\balbum\b")
_RCBP_SKIP = re.compile(r"(?i)\btrivia\b|\bclosed\b|\bcancell?ed\b|\bworkshop\b")
_RCBP_STRIP = re.compile(r"(?i)^(?:live )?music\s*:\s*")


def parse_rosecitybookpub(text, today, fetcher=None):
    fetcher = fetcher or fetch
    out, seen = [], set()
    for i in range(_RCBP_MONTHS):
        y, m = today.year + (today.month - 1 + i) // 12, (today.month - 1 + i) % 12 + 1
        if i:
            try:
                text = fetcher(f"{_RCBP_URL}&month={m:02d}-{y}")
            except Exception as e:
                print(f"  note: Rose City Book Pub: {m:02d}-{y} not read ({type(e).__name__})")
                break
        try:
            items = json.loads(text).get("items") or []
        except Exception:
            break
        rows = [r for r in _sqs_json_rows(json.dumps({"upcoming": items}), today, "Rose City Book Pub",
                                          "https://www.rosecitybookpub.com/events-1", keep=_RCBP_KEEP, skip=_RCBP_SKIP,
                                          strip=_RCBP_STRIP)
                if (r["date"], r["time"], r["title"].lower()) not in seen]
        if i and not rows:
            break
        seen |= {(r["date"], r["time"], r["title"].lower()) for r in rows}
        out += rows
    return out


# High Limit Room (720 SE Hawthorne, 2nd floor): all-ages hardcore, metal and indie. Its shows page embeds Afton's list,
# and that list is plain JSON at Afton for the page's public embed id. The list gives no age, so age stays blank.
_HLR_API = "https://aftontickets.com/api/get-events?key=7b6b6d028dabac2aebba5acdff518c91&per_page=50&page=%d"
_HLR_TAIL = re.compile(r"(?i)\s*(?:\blive\s+)?(?:@|\bat)\s+the\s+(?:high limit room|hlr)\b|\s*@\s*(?:high limit room|hlr)\b|"
                       r"\s*\(\s*\d{1,2}(?::\d{2})?\s*[ap]m doors\s*\)")


def parse_highlimit(text, today, fetcher=None):
    fetcher = fetcher or fetch
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    events, page = [], 1
    while True:
        try:
            data = json.loads(text)
        except Exception:
            break
        events += [e for e in (data.get("data") or []) if isinstance(e, dict)]
        page += 1
        if not data.get("next_page_url") or page > 6:
            break
        try:
            text = fetcher(_HLR_API % page)
        except Exception as e:
            print(f"  note: High Limit Room: page {page} not read ({type(e).__name__})")
            break
    out, seen = [], set()
    for e in events:
        raw = _unhtml(e.get("event_name"))
        try:
            start = datetime.datetime.fromisoformat(str(e.get("start_time")))
        except ValueError:
            continue
        if not raw or "high limit" not in (e.get("venue_name") or "").lower() or re.search(r"(?i)\b(karaoke|trivia|bingo|cancell?ed)\b", raw):
            continue
        title = re.sub(r"\s+", " ", _HLR_TAIL.sub("", raw)).strip(" -@") or raw
        days = [start.date()]
        try:            # a fest sold as one ticket runs on to a later day; a show that ends at 2 AM does not
            end = datetime.datetime.fromisoformat(str(e.get("end_time")))
            while end.hour >= 12 and days[-1] < end.date() and len(days) < 4:
                days.append(days[-1] + datetime.timedelta(days=1))
        except ValueError:
            pass
        try:
            lo, hi = float(e.get("min_price")), float(e.get("max_price"))
            price = ("$" + _fmt_money(f"{lo:.2f}") + (f"\u2013{_fmt_money(f'{hi:.2f}')}" if hi > lo else "")) if lo > 0 else ""
        except (TypeError, ValueError):
            price = ""
        for d in days:
            if not (today <= d <= horizon) or (d, start.time(), title.lower()) in seen:
                continue
            seen.add((d, start.time(), title.lower()))
            tm = _pt_clock(start) if d == start.date() and e.get("hide_start_time") != "yes" else ""
            row = _batch_row("High Limit Room", d.isoformat(), tm, title, e.get("buy_ticket_url") or "https://highlimitroompdx.com/shows/",
                             e.get("event_img_url") or "", price=price)
            if e.get("sold_out") is True:
                row["soldOut"] = True
            out.append(row)
    return out


# High Water Mark (6800 NE MLK, Woodlawn): punk and metal bar. Its home page lists every night as one TreeTix link whose
# text is the date (with its weekday, no year) and then the bands, one a line. Time, price, age and poster are on each
# night's TreeTix page. TreeTix's robots.txt asks for 30 seconds between requests, so a build opens only a few new ones,
# soonest first, and keeps what earlier builds already learned from shows.json.
_HWM_DATE = re.compile(r"(?i)\b(mon|tues|wednes|thurs|fri|satur|sun)day,?\s+(january|february|march|april|may|june|july|august|september|"
                       r"october|november|december)\s+(\d{1,2})\b")
_HWM_SKIP = re.compile(r"(?i)\bkaraoke\b|\btrivia\b|\bbingo\b|\bclosed\b|\bprivate\b")
_HWM_SHOW = re.compile(r"(?i)\bshow\W{0,3}(\d{1,2})(?::(\d{2}))?\b")
_HWM_IMG = re.compile(r"https?://[^\s\"'<>]*?/images/events/[^\s\"'<>?]+\.(?:jpe?g|png|webp|gif)", re.I)
_HWM_PAGES, _HWM_PAUSE_S = 4, 30


def _hwm_facts(page):
    """{time, age, price, imageUrl} from one night's TreeTix page; what it doesn't say is left out."""
    t = clean(BeautifulSoup(page or "", "html.parser").get_text(" "))
    f, m = {}, _HWM_SHOW.search(t)
    if m and 1 <= int(m.group(1)) <= 11:          # "Doors 8 Show 8:30": an evening bar, no AM/PM written
        f["time"] = "%d:%s PM" % (int(m.group(1)), m.group(2) or "00")
    f["age"] = _age_in_text(t)
    adv, door = re.search(r"(?i)\$\s?(\d+(?:\.\d\d)?)\s*adv", t), re.search(r"(?i)\$\s?(\d+(?:\.\d\d)?)\s*(?:at the\s*)?door", t)
    if adv and door:
        f["price"] = f"${_fmt_money(adv.group(1))} adv / ${_fmt_money(door.group(1))} door"
    else:
        f["price"] = _price_in_text(t)
    im = _HWM_IMG.search(page or "") or re.search(r"(?i)[\"'](/[^\"'?]*/images/events/[^\"'?]+\.(?:jpe?g|png|webp|gif))", page or "")
    if im:
        f["imageUrl"] = ("https://www.treetix.com" + im.group(1)) if im.re.groups else im.group(0)
    return {k: v for k, v in f.items() if v}


def _hwm_known():
    """What earlier builds learned: {ticket link: {time, age, price, imageUrl}} from shows.json."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shows.json"), encoding="utf-8") as fh:
            rows = json.load(fh).get("shows") or []
    except Exception:
        return {}
    return {r.get("venueUrl"): {k: r[k] for k in ("time", "age", "price", "imageUrl") if r.get(k)}
            for r in rows if r.get("venue") == "High Water Mark" and r.get("time")}


def parse_highwatermark(html, today, fetcher=None, known=None, pause_s=None):
    soup = BeautifulSoup(html or "", "html.parser")
    horizon = today + datetime.timedelta(days=HORIZON_DAYS)
    out, seen = [], set()
    for a in soup.select('a[href*="treetix.com/event"]'):
        idm = re.search(r"[?&]id=(\d+)", a["href"])
        lines = [clean(x) for x in a.stripped_strings]
        m = _HWM_DATE.search(" ".join(lines))
        if not idm or not m or idm.group(1) in seen:
            continue
        mon, day = MONTHS_FULL.get(m.group(2).title()) or MONTHS[m.group(2)[:3].title()], int(m.group(3))
        d = None
        for y in (today.year, today.year + 1, today.year + 2):     # the weekday says which year it is
            try:
                c = datetime.date(y, mon, day)
            except ValueError:
                continue
            if c >= today and c.strftime("%A").lower() == (m.group(1) + "day").lower():
                d = c
                break
        # the lines after the date are the bands; the date may be split over a line or two of its own
        acts, buf = [], ""
        for x in lines:
            if not acts and not _HWM_DATE.search(buf):
                buf = (buf + " " + x).strip()
                left = _HWM_DATE.search(buf)
                if left and buf[left.end():].strip(" ,:-"):
                    acts.append(buf[left.end():].strip(" ,:-"))
                continue
            acts.append(x)
        if not d or d > horizon or not acts or _HWM_SKIP.search(" ".join(acts)):
            continue
        seen.add(idm.group(1))
        out.append(_batch_row("High Water Mark", d.isoformat(), "", acts[0] + (" with " + ", ".join(acts[1:]) if acts[1:] else ""),
                              f"https://www.treetix.com/event?id={idm.group(1)}&cal=highwatermark"))
    known = _hwm_known() if known is None else known
    left = _HWM_PAGES if (fetcher or EVENT_PAGE_FILL) else 0
    pause_s, opened = _HWM_PAUSE_S if pause_s is None else pause_s, 0
    for r in sorted(out, key=lambda r: r["date"]):
        facts = known.get(r["venueUrl"])
        if not facts and left:
            if opened:
                time.sleep(pause_s)
            left, opened = left - 1, opened + 1
            try:
                facts = _hwm_facts((fetcher or fetch)(r["venueUrl"]))
            except Exception as e:
                print(f"  note: High Water Mark: TreeTix page not read ({type(e).__name__}); times wait for the next build")
                left = 0
        r.update(facts or {})
    return out


SOURCES = [
    {"name": "Rose City Book Pub (rosecitybookpub.com)", "parser": parse_rosecitybookpub, "urls": [_RCBP_URL]},
    {"name": "High Limit Room (Afton)", "parser": parse_highlimit, "urls": [_HLR_API % 1]},
    {"name": "High Water Mark (highwatermarklounge.com)", "parser": parse_highwatermark, "urls": ["https://www.highwatermarklounge.com/"]},
    {"name": "Stumptown Music Hall (AEG feed)", "parser": parse_stumptown_music_hall,
     "urls": [SMH_FEED]},
    # CitySpark JSON API (single feed -> 2 venues). The parser ignores the
    # GET body below and drives the POST API itself; the URL is only a cheap
    # liveness fetch so per-source isolation in scrape() behaves normally.
    # Dec 31 2026: CitySpark carried nothing for its last room, The Old Church; the room's own calendar replaces it.
    {"name": "The Old Church (Tockify)", "parser": parse_oldchurch,
     "urls": [_TOC_API % int(datetime.datetime.now().timestamp() * 1000)]},
    {"name": "Havalina (havalinapdx.com)", "parser": parse_havalina, "urls": ["https://havalinapdx.com/events?format=json"]},
    {"name": "Process (processpdx.club)", "parser": parse_process, "urls": ["https://www.processpdx.club/"]},
    {"name": "Realm (realmpdx.com)", "parser": parse_realm, "tls": True, "urls": ["https://realmpdx.com/events/"]},
    # 2026-12-11: plain requests (aggregator and browser UA) got a 403 challenge on the runner
    # Dec 10-11 while a normal web reader still saw the shows table -> TLS tier.
    {"name": "Strum PDX (strumpdx.com)", "parser": parse_strum, "tls": True, "urls": ["https://strumpdx.com/shows/"],
     # Dec 12 2026: Cloudflare's managed check walls every tier on the runner
     # (windowed browser included) since Dec 10; web-reader snapshot as stopgap.
     "snapshot": "snapshots/strum-pdx.html"},
    # Sep 17 2026 batch (browser agent's sweep; structured feeds only).
    # Dec 23 2026: 429 on the plain fetch for the second time (Dec 21, Dec 23);
    # the TLS tier adds the browser handshake and one retry after a pause.
    {"name": "Wilfs (wilfsrestaurant.com)", "parser": parse_wilfs, "tls": True,
     "urls": ["https://wilfsrestaurant.com/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Stoller Wine Bar Newberg (stollerwinebar.com)", "parser": parse_stoller_newberg,
     "urls": ["https://www.stollerwinebar.com/wp-json/tribe/events/v1/events?per_page=100&categories=newberg"]},
    # Dec 1 2026: the site moved from Squarespace (/eventcalendar?format=json,
    # 404 since Nov 30) to WordPress + RHP events; the runner's homepage
    # capture links /events/. parse_albertaabbey still reads the old JSON.
    {"name": "Alberta Abbey (albertaabbey.org)", "parser": parse_albertaabbey,
     "urls": ["https://albertaabbey.org/events/"]},
    # Dec 20 2026 (auto-repair): its own calendar's last live-music night is
    # Dec 19 (Mark MacMinn); only the weekly tastings run past it. A wine bar
    # that posts a few weeks at a time -- quiet until it posts January.
    {"name": "The Scout Wine Bar (thescoutwinebar.com)", "parser": parse_scout, "may_be_empty": True,
     "urls": ["https://www.thescoutwinebar.com/events?format=json"]},
    {"name": "Ridgefield Craft Brewing (ridgefieldcraftbrewing.com)", "parser": parse_ridgefieldcraft,
     "urls": ["https://www.ridgefieldcraftbrewing.com/events?format=json"]},
    {"name": "Old Liberty Theater (oldlibertytheater.com)", "parser": parse_oldliberty, "may_be_empty": True,
     "urls": ["https://www.oldlibertytheater.com/events?format=json"]},
    {"name": "The Wild Hare Saloon (Google Calendar)", "parser": parse_wildhare,
     "urls": ["https://calendar.google.com/calendar/ical/erkiqqbq1tlbqh2jrlq6dkbj28%40group.calendar.google.com/public/basic.ics"]},
    {"name": "The 1905 (Turntable Tickets)", "parser": parse_the1905,
     "urls": ["https://the1905.turntabletickets.com/api/performance/?start_date=%s&page=1"
              % datetime.datetime.now(_ASP_PDT).date().isoformat()]},
    {"name": "Tigardville Station (SpotHopper)", "parser": parse_tigardville,
     "urls": ["https://www.spothopperapp.com/api/spots/72272/events"]},
    # Oct 28 2026: the brewery's own schedule page says "We are updating our
    # events" -- nothing booked, so an empty feed is quiet, not broken.
    {"name": "Chehalem Valley Brewing (SpotHopper)", "parser": parse_chehalemvalley, "may_be_empty": True,
     "urls": ["https://www.spothopperapp.com/api/spots/617826/events"]},
    {"name": "Curious Comedy Theater (Crowdwork)", "parser": parse_curious,
     "urls": ["https://crowdwork.com/api/v2/curiouscomedyproductions/shows"]},
    {"name": "Kickstand Comedy (Crowdwork)", "parser": parse_kickstand,
     "urls": ["https://crowdwork.com/api/v2/kickstandcomedy/shows"]},
    # Sep 17 2026 batch 3 (HTML pages).
    # Sep 24 2026: the calendar moved to Opendate (parse_turn_opendate).
    {"name": "Turn! Turn! Turn! (turnturnturnpdx.com)", "parser": parse_turn_opendate,
     "urls": [TTT_OPENDATE]},
    {"name": "The Off Beat (Friends of Noise)", "parser": parse_offbeat,
     "urls": ["https://calendar.friendsofnoise.org/"]},
    {"name": "The Siren Theater (sirentheater.com)", "parser": parse_siren,
     "urls": ["https://www.sirentheater.com/sirentheatershows.html"]},
    {"name": "Walters Cultural Arts Center (City of Hillsboro)", "parser": parse_walters, "tls": True,
     "urls": ["https://www.hillsboro-oregon.gov/our-city/departments/parks-recreation/events/concerts-performances/performance-calendar"]},
    {"name": "Chehalem Cultural Center (LaJoie Theatre)", "parser": parse_chehalemcc,
     "urls": ["https://www.chehalemculturalcenter.org/lajoie-theatre"]},
    {"name": "Trinity Music Series (trinity-episcopal.org)", "parser": parse_trinity, "tls": True,
     "urls": ["https://www.trinity-episcopal.org/music-series"]},
    {"name": "CORNER14 (corner14oc.com)", "parser": parse_corner14,
     "urls": ["https://www.corner14oc.com/event-list"]},
    {"name": "Helium Comedy Club (portland.heliumcomedy.com)", "parser": parse_helium,
     "urls": ["https://portland.heliumcomedy.com/"]},
    {"name": "LaVerne's (lavernespdx.com)", "parser": parse_lavernes,
     "urls": ["https://lavernespdx.com/events"]},
    {"name": "WonderLove (wonderlovepdx.com)", "parser": parse_wonderlove,
     "urls": ["https://wonderlovepdx.com/event-venue/"]},
    {"name": "The Blue Diamond (bluediamondpdx.net)", "parser": parse_bluediamond, "tls": True,
     "urls": ["https://bluediamondpdx.net/wp-json/tribe/events/v1/events?per_page=100"]},
    {"name": "Funhouse Lounge (Google Calendar)", "parser": parse_funhouse,
     "urls": ["https://calendar.google.com/calendar/ical/1d9rstj8str8khfubp6ckohvik%40group.calendar.google.com/public/basic.ics"]},
    {"name": "Wolves & People Bar (Eventbrite)", "parser": parse_wolves, "tls": True,   # plain fetches get Eventbrite's "listing failed" page (Sep 21 2026)
     "urls": ["https://www.eventbrite.com/o/wolves-people-bar-and-music-hall-121529882609"]},
    {"name": "Ponderosa Lounge & Grill (Eventbrite)", "parser": parse_ponderosa, "tls": True,   # Dec 28 2026: was CitySpark-only, 1 of ~40 nights
     "urls": [_POND_EB]},
    {"name": "Singacoustic (singacoustic.com)", "parser": parse_singacoustic,
     "urls": ["https://singacoustic.com/wp-json/eventprime/v1/events"],
     "fallback_urls": [_SING_EB]},   # Dec 26 2026: REST 500 three days running; Eventbrite is the second door
    {"name": "HiFi Wine Bar (hifiwinebar.com)", "parser": parse_hifi, "may_be_empty": True,
     "urls": ["https://www.hifiwinebar.com/upcoming-events?format=json"]},
    {"name": "Swan Dive (swandivepdx.com)", "parser": parse_swandive,
     "urls": ["https://www.swandivepdx.com/events-2-1?format=json"]},
    # Dec 3 2026 batch (Nick's Facebook sweep):
    {"name": "Dublin Pub (Google Calendar)", "parser": parse_dublinpub,
     "urls": ["https://calendar.google.com/calendar/ical/dublinpubpdx%40gmail.com/public/basic.ics"]},
    {"name": "Covert Café (Google Calendar)", "parser": parse_covert,
     "urls": ["https://calendar.google.com/calendar/ical/de42e10d42a1224d73d34a9fbbe11022a1252e01f5583768ebc96c7fe6b0f1fb%40group.calendar.google.com/public/basic.ics"]},
    {"name": "Norse Hall (Google Calendar)", "parser": parse_norsehall, "may_be_empty": True,
     "urls": ["https://calendar.google.com/calendar/ical/u8p147fhfqd3u80funtkr257r0%40group.calendar.google.com/public/basic.ics",
              "https://calendar.google.com/calendar/ical/norserentalcoordinator%40gmail.com/public/basic.ics"]},
    {"name": "Aurora Vineyards (avwine.com)", "parser": parse_aurora,
     "urls": ["https://avwine.com/wp-json/tribe/events/v1/events?per_page=100"]},
    {"name": "The Common Loon (commonloonpdx.com)", "parser": parse_commonloon,
     "urls": ["https://commonloonpdx.com/api/data"]},
    {"name": "The Coffin Club (MATO)", "parser": parse_coffinclub,
     "urls": ["https://ma.to/venue/coffinclubpdx"]},
    {"name": "Midtown Beer Garden (MATO)", "parser": parse_midtown, "may_be_empty": True,
     "urls": ["https://ma.to/venue/midtownbeergardenpdx"]},
    {"name": "Bar Botellón (MATO)", "parser": parse_botellon, "may_be_empty": True,
     "urls": ["https://ma.to/venue/botellonpdx"]},
    {"name": "The Waypost (Google Calendar)", "parser": parse_waypost,
     "urls": ["https://calendar.google.com/calendar/ical/6ia5aftci3h6c5rdj2qt1te9fg%40group.calendar.google.com/public/basic.ics"]},
    {"name": "Vino Veritas (vinoveritaspdx.com)", "parser": parse_vinoveritas, "may_be_empty": True,
     "urls": ["https://www.vinoveritaspdx.com/events?format=json"]},
    {"name": "The Firkin Tavern (firkintavern.com)", "parser": parse_firkin, "may_be_empty": True,
     "urls": ["https://firkintavern.com/wp-json/tribe/events/v1/events?per_page=50"]},
    # Batch four (Sep 23 2026)
    # may_be_empty (Dec 25 2026, auto-repair): the browser tier read the
    # lodge's Tribe feed fine (8 events: lodge closed, Seahawks club, taco
    # night, bingo, NYE setup, a sold-out NYE party) -- no band night posted,
    # not a shape change. Eventbrite lists only the NYE gala, sold out.
    {"name": "Vancouver Elks Lodge (elks823.org)", "parser": parse_elks823, "tls": True, "may_be_empty": True,
     "urls": ["https://elks823.org/wp-json/tribe/events/v1/events?per_page=50"]},
    {"name": "Hoku Events (hoku-events.com)", "parser": parse_hoku,
     "urls": ["https://www.hoku-events.com/upcoming-events?format=json"]},
    # Jan 1 2027: the page (read in Chrome) still ends with the 2026 lineup's
    # NYE night; no 2027 lineup is typed yet.
    {"name": "The Cazadero (thecazadero.com)", "parser": parse_cazadero, "may_be_empty": True,
     "urls": ["https://www.thecazadero.com/events"]},
    # Oct 28 2026: plain fetches from the runner get a 403 challenge (a real
    # browser loads it fine) -- TLS tier: Chrome/Safari handshake, then window.
    # Dec 25 2026 (auto-repair): Cloudflare "Just a moment" on every tier
    # since Dec 24; the Eventbrite organizer page lists the same nights.
    {"name": "Hopworks Brewery (hopworksbeer.com)", "parser": parse_hopworks, "tls": True,
     "urls": ["https://www.hopworksbeer.com/live-music"], "walled_alt": [_HW_EB]},
    {"name": "Threshold Brewing (threshold.beer)", "parser": parse_threshold,
     "urls": ["https://docs.google.com/document/d/e/2PACX-1vQTocN7yUyIeRnduOEGyrgh-06fyF6yzDQkPn_D15im6Eee5fHq8Wht24MBHBiOvUEYdS9rVV67ehf6/pub"]},
    {"name": "Beach Hut Deli Tigard (beachhutdeli.com)", "parser": parse_beachhut,
     "urls": ["https://beachhutdeli.com/store/tigard/"]},
    {"name": "Topaz Farm (topazfarm.com)", "parser": parse_topaz, "may_be_empty": True,
     "urls": ["https://topazfarm.com/live-music"]},
    {"name": "The Lyons Den (lyonsdenevents.com)", "parser": parse_lyonsden,
     "urls": ["https://www.lyonsdenevents.com/events?format=json"]},
    {"name": "Birch Street Uptown Lounge (lineup page)", "parser": parse_birchstreet,
     "urls": ["https://www.birchstreetuptownlounge.com/music-at-birch-street"]},
    # Oct 28 2026: the homepage lineup still stops at 9/19 -- the bar hasn't
    # posted October/November yet. Quiet until it does.
    {"name": "Montavilla Station (homepage lineup)", "parser": parse_montavilla, "tls": True, "may_be_empty": True,
     "urls": ["https://montavillastation.com/"]},
    # Dec 20 2026 (auto-repair): the runner's events.ics (og/health capture)
    # holds only Grange meetings and a networking mingle through Dec 2027 --
    # no dance or concert night booked. Quiet until one is.
    {"name": "Winona Grange (events.ics)", "parser": parse_winona, "may_be_empty": True,
     "urls": ["https://winonagrange271.org/events.ics"]},
    {"name": "McDonald Theatre (cascadetickets.com)", "parser": parse_mcdonald,
     "urls": ["https://cascadetickets.com/mcdonald-theatre/"]},
    # may_be_empty (Oct 15 2026): outdoor shed, season over; the page says
    # "There are no upcoming events at this time." McDonald and Lola's Room
    # parse fine on the same reader, so an empty page here is not a break.
    {"name": "Cuthbert Amphitheater (cascadetickets.com)", "parser": parse_cuthbert, "may_be_empty": True,
     "urls": ["https://cascadetickets.com/cuthbert-amphitheater/"]},
    {"name": "Lola's Room (cascadetickets.com)", "parser": parse_lolasroom,
     "urls": ["https://cascadetickets.com/mcmenamins-lolas-room/"]},
    # PRAx, Corvallis (Dec 15 2026): the Music-category pages of the Upcoming
    # Events view; empty later pages are normal.
    {"name": "PRAx (prax.oregonstate.edu)", "parser": parse_prax,
     "urls": ["https://prax.oregonstate.edu/upcoming-events?field_event_category_target_id=171&page=%d" % i for i in range(6)]},
    # Dec 23 2026: the runner's plain fetch got 403 on both UAs (ChallengeError,
    # midday build; the morning build read it fine) -- TLS tier like Kelly's.
    {"name": "WOW Hall (wowhall.org)", "parser": parse_wowhall, "tls": True,
     "urls": ["https://wowhall.org/wp-json/tribe/events/v1/events?per_page=50"]},
    # Jan 1 2027: the runner's plain fetch got a 403 on the morning build, hours
    # after an evening build read it fine -- TLS tier, like WOW Hall.
    {"name": "Olsen Run Comedy Club (olsenrun.com)", "parser": parse_olsenrun, "tls": True,
     "urls": ["https://olsenrun.com/collections/shows/products.json?limit=250"]},
    {"name": "Haymaker (haymakerportland.com)", "parser": parse_haymaker,
     "urls": ["https://www.haymakerportland.com/events"]},
    # A watcher: their calendar is films and lectures, so nothing is normal.
    {"name": "Portland Art Museum / Tomorrow Theater (music only)", "parser": parse_pam,
     "tls": True, "may_be_empty": True,
     "urls": ["https://portlandartmuseum.org/wp-json/tribe/events/v1/events?per_page=100"]},
    {"name": "The Reser (Beaverton)", "parser": parse_reser, "may_be_empty": True,
     "urls": ["https://thereser.org/wp-json/tribe/events/v1/events?per_page=100"],
     # Dec 2 2026: REST 404 since Dec 1 -> the calendar's iCal export.
     # Dec 3 2026: that URL serves the plain events archive, which
     # parse_reser now reads page by page (event pages carry the dates).
     "fallback_urls": ["https://thereser.org/events/?ical=1",
                       "https://thereser.org/?post_type=tribe_events&ical=1&eventDisplay=list"]},
    {"name": "The Headliners Club (Lake Oswego)", "parser": parse_headliners,
     "urls": ["https://theheadlinersclub.com/wp-json/tribe/events/v1/events?per_page=50"]},
    # Oct 27 2026: site rebuilt; the WordPress feed is gone. /shows is plain
    # server-rendered HTML. Kept on the TLS tier (Cloudflare history).
    {"name": "Kelly's Olympian (kellysolympian.com)", "parser": parse_kellys_olympian, "tls": True,
     "urls": ["https://kellysolympian.com/shows"]},
        {"name": "Barrel Room (Eventbrite)", "parser": parse_barrelroom, "urls": ["https://www.eventbrite.com/o/barrel-room-80388668013"]},
    # may_be_empty (Nov 22 2026, auto-repair): the runner's capture of /events
    # renders the card section but reads "No upcoming events are currently
    # scheduled." -- nothing posted, not a parser break (the Nov 7 card reader
    # still matches the page).
    {"name": "Arbor Beer Lodge (arborbeerlodge.com)", "parser": parse_arbor, "may_be_empty": True, "urls": ["https://www.arborbeerlodge.com/events?format=json"]},
    {"name": "Artichoke Music (artichokemusic.org)", "parser": parse_artichoke, "urls": ["https://www.eventbrite.com/cc/live-music-artichoke-4657563"]},
    {"name": "Starday Tavern (stardaytavern.com / Genghis Records)", "parser": parse_starday, "urls": ["https://calendar.google.com/calendar/ical/m59vjhvcv0iflpv2iknoqlmuqo%40group.calendar.google.com/public/basic.ics"]},
    {"name": "McMenamins (White Eagle/Al's Den/Mission)", "parser": parse_mcmenamins,
     "urls": ["https://www.mcmenamins.com/to-do/live-music-events/music-event-calendar"]},
    {"name": "NOVA PDX", "parser": parse_novapdx, "urls": ["https://novapdxevents.com/event-calendar"]},
    {"name": "Pioneer Courthouse Square / PDX Live (pdx-live.com)", "parser": parse_pdxlive, "may_be_empty": True, "urls": ["https://pdx-live.com/wp-json/wlcr/v1/events/raw"]},
    {"name": "Twilight Cafe & Bar (twilightcafeandbar.com)", "parser": parse_twilight, "urls": ["https://twilightcafeandbar.com/calendar_list"]},
    {"name": "No Fun (nofunportland.com)", "parser": parse_nofun, "urls": ["https://www.nofunportland.com/events"]},
    {"name": "Bunk Bar (shows.bunksandwiches.com)", "parser": parse_bunkbar, "urls": ["https://shows.bunksandwiches.com/"]},
    {"name": "Mississippi Pizza (mississippipizza.com)", "parser": parse_mississippipizza, "urls": ["https://mississippipizza.com/calendar/"]},
    {"name": "Alberta Street Pub (albertastreetpub.com)", "parser": parse_albertastreetpub, "urls": ["https://www.albertastreetpub.com/music?format=json"]},
    {"name": "Tomorrow's Verse (youenjoymybeer.com)", "parser": parse_tomorrowsverse, "urls": ["https://www.youenjoymybeer.com/events"]},
    # Outdoor shed, dark from October to spring (last 2026 show Sep 29): an empty
    # Live Nation page is the off-season, not a breakage (Sep 30 2026).
    {"name": "Cascades Amphitheater (livenation.com)", "parser": parse_cascades, "may_be_empty": True, "urls": [_CASCADES_URL]},
    # Columbia Gorge (Sep 2026)
    {"name": "Trout Lake Hall (troutlakehall.com)", "parser": parse_troutlakehall, "urls": [_TLH_HOME]},
    {"name": "The Ruins (theruins.org)", "parser": parse_theruins, "urls": [_RUINS_PAGE]},
    # Southern Oregon (Sep 29 2026)
    # may_be_empty (Nov 22 2026, auto-repair): the runner's capture lists one
    # upcoming show (Dirtwire, Mar 3 2027) -- past the 90-day window, so the
    # room is quiet for the winter, not broken.
    {"name": "Ashland Armory (liveatthearmory.com)", "parser": parse_armory, "may_be_empty": True, "urls": [_ARMORY_BASE + "?format=json"]},
    {"name": "Talent Club (talentclublive.com)", "parser": parse_talentclub, "tls": True, "urls": [_TALENT_PAGE]},
    # Open-air, June to September. Dec 21 2026: no longer may_be_empty -- the
    # 2027 season is on sale (11 Pavilion nights on britt.org/events/ through
    # the web reader), and that flag made tls_rows stop after the handshakes,
    # both of which the "One moment" check refused; the windowed browser that
    # clears it was never tried. SEASONAL_VENUES still covers the off-season.
    {"name": "Britt Pavilion (britt.org)", "parser": parse_britt, "tls": True, "urls": [_BRITT_PAGE]},
    {"name": "Laurelthirst (laurelthirst.com)", "parser": parse_laurelthirst, "urls": ["https://laurelthirst.com/music-calendar/"]},
    {"name": "Showdown Saloon", "parser": parse_showdown, "urls": ["https://showdownpdx.com/"]},
    {"name": "The Get Down", "parser": parse_getdown, "urls": ["https://thegetdownpdx.com/"]},
    {"name": "Jack London Revue", "parser": parse_jlr, "urls": ["https://www.jacklondonrevue.com/calendar/"]},
    {"name": "The Den (thedenpdx.com)", "parser": parse_den, "tls": True,
     "urls": ["https://www.thedenpdx.com/events?format=json"]},
    {"name": "Star Theater", "parser": parse_startheater, "urls": ["https://startheaterportland.com/"]},
    {"name": "Alberta Rose Theatre", "parser": parse_albertarose, "urls": ["https://albertarosetheatre.com/events/"]},
    {"name": "Portland5 (Keller/Schnitzer/Newmark/etc)", "parser": parse_portland5, "urls": ["https://www.portland5.com/events"]},
    {"name": "Rose Quarter (Moda/Coliseum/TOTC)", "parser": parse_rosequarter, "urls": ["https://www.rosequarter.com/events/event-calendar"]},
    {"name": "Monqui (Crystal/McMenamins)", "parser": parse_monqui,
     "urls": ["https://monqui.com/events/"]},
    {"name": "Aladdin Theater", "parser": parse_aladdin,
     "urls": ["https://www.aladdin-theater.com/"]},
    {"name": "Revolution Hall", "parser": parse_revolutionhall,
     "urls": ["https://revolutionhall.com/"]},
    {"name": "Holocene", "parser": parse_holocene,
     "urls": ["https://www.holocene.org/events/"]},
    {"name": "Wonder Ballroom", "parser": parse_wonder,
     "urls": ["https://wonderballroom.com/events/"]},
    # The homepage is page 1 of a paged list (~60 events, about three weeks
    # for both rooms). Pages /full-view/2.. carry the rest; reading only page
    # 1 cut Polaris and Mississippi off at Dec 11-12 (Nov 22 2026). Eight
    # pages covers the 90-day horizon; pages past the end are optional.
    {"name": "Mississippi/Polaris", "parser": parse_msstudios,
     "urls": ["https://mississippistudios.com/"]
             + [f"https://mississippistudios.com/full-view/{n}" for n in range(2, 9)],
     "optional_urls": tuple(f"https://mississippistudios.com/full-view/{n}" for n in range(2, 9))},
    {"name": "Mammoth NW", "parser": parse_mammoth,
     "urls": ["https://roselandpdx.com/events/"]},
    # Same RHP template and parser as Roseland. The Mammoth feed at
    # roselandpdx.com went Roseland-only, so Hawthorne needs its own URL.
    {"name": "Hawthorne Theatre (hawthornetheatre.com)", "parser": parse_mammoth,
     "urls": ["https://hawthornetheatre.com/events/"]},
    {"name": "Kenton Club (kentonclub.com)", "parser": parse_kentonclub,
     "urls": ["https://www.kentonclub.com/"]},
    # Dec 20 2026 (auto-repair): SiteGround's "One moment" bot check met the
    # runner's plain fetch on all three pages (dec2026/jan2027/events.htm, held
    # 4 rows) while a normal reader got the real calendar -- same wall as the
    # Elks, so TLS tier (handshakes, then the windowed browser that clears it).
    {"name": "Spare Room (spareroomrestaurantandlounge.com)", "parser": parse_spareroom, "tls": True,
     # events.htm last: its month links catch a renamed month page, and it is
     # the page saved to og/health/ when the source comes back empty.
     "urls": _spare_room_urls() + [_SR_EVENTS],
     # next month's page is expected to 404 until they post it
     "optional_urls": _spare_room_urls()[1:]},
    {"name": "Switchback Saloon (switchbacksaloon.com)", "parser": parse_switchback,
     "urls": _SB_ICS},
    {"name": "The Goodfoot", "parser": parse_goodfoot, "walled": True,
     "urls": ["https://www.thegoodfoot.com/"]},
    {"name": "Music Millennium", "parser": parse_musicmillennium, "walled": True,
     "urls": [MM_URL]},
    {"name": "Dante's", "parser": parse_dantes,
     "urls": ["https://www.danteslive.com/",
              "https://www.danteslive.com/page/2/",
              "https://www.danteslive.com/page/3/"]},
]

# ---- Sold out (Sep 25 2026, Nick) ------------------------------------------
# Venue pages say it in a structured way, and only those signals count -- a
# phrase search would light up every comedian bio that mentions "sold-out
# tours". Three signals:
#   1. an RHP ticket button tagged sold-out (Roseland, Holocene, Hawthorne,
#      Alberta Rose, Mississippi Pizza, the Cascade rooms): the show whose
#      /event/ link sits in the same card
#   2. an Etix ticket link that has turned into .../ticket/p/<id>/sold-out...
#   3. the venue typing it into the title: "SOLD OUT: X", "X - SOLD OUT -",
#      "X (SOLD OUT)". The title itself is left alone -- the page address is
#      built from it -- and the site hides the words when it shows the title.
_SOLD_TITLE = re.compile(r"(^\s*sold[\s-]*out\s*[:!\-\u2013\u2014|]+)|([\-\u2013\u2014(\[|]\s*sold[\s-]*out\s*[\-\u2013\u2014)\]!]*\s*$)|(^\s*[(\[]\s*sold[\s-]*out\s*[)\]])", re.I)
_SOLD_ETIX = re.compile(r"etix\.com/ticket/p/\d+/sold-out", re.I)


def _url_key(u):
    from urllib.parse import unquote
    u = unquote(str(u or "")).lower().split("#")[0].split("?")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", u)


def rhp_sold_out_urls(html):
    """Event URLs whose RHP ticket button is tagged sold-out."""
    if not html or "sold-out" not in html:
        return set()
    out = set()
    soup = BeautifulSoup(html, "html.parser")
    for cta in soup.select(".rhp-event-cta.sold-out"):
        el = cta
        for _ in range(8):
            el = el.parent
            if el is None:
                break
            links = [a.get("href") or "" for a in el.select("a[href]")]
            if any("/event" in h for h in links):
                # The card: its event page and its ticket link (Roseland's
                # rows carry the Etix link, Holocene's the event page).
                out.update(_url_key(h) for h in links if "/event" in h or "etix.com" in h or "ticket" in h)
                break
    return out


def mark_sold_out(rows, html=None):
    """Set soldOut on rows the venue itself marks sold out. Returns the count."""
    urls = rhp_sold_out_urls(html) if html else set()
    n = 0
    for r in rows or []:
        link = (r.get("ticketUrl") or "") + " " + (r.get("venueUrl") or "")
        if (_SOLD_TITLE.search(r.get("title") or "") or _SOLD_ETIX.search(link)
                or (urls and (_url_key(r.get("venueUrl")) in urls or _url_key(r.get("ticketUrl")) in urls))):
            r["soldOut"] = True
            n += 1
    return n


# ---- Failure captures (Oct 29 2026, Nick: "make the venue health check part
# of the daily scraper and fix it without me prompting"). When a source comes
# back empty, the page the RUNNER saw is saved to og/health/ (a folder the
# workflow already commits), with a JSON index. The daily auto-repair task
# reads these instead of re-fetching -- it can't reach venue sites itself,
# and the runner's view (challenge page, new layout) is the one that matters.
CAPTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "og", "health")
_CAPTURES = {}


# Squarespace collection re-discovery (Dec 1 2026 auto-repair). Alberta
# Abbey's /eventcalendar?format=json started answering 404 on the runner (the
# www host redirects to the bare domain, which no longer has that page) -- a
# renamed events page, the way Swan Dive's moved to /events-2-1. A source
# marked {"sqs_rediscover": True} answers a 404 on its collection URL by
# reading the site's homepage, trying each nav link that looks like an
# events page as ?format=json, and keeping the first that is a Squarespace
# events collection (has "upcoming"/"past"). The homepage is returned too so
# a miss still leaves the runner's view in og/health/.
_SQS_EVENTISH = re.compile(r"event|calendar|show|concert|music|happening|upcoming|whats-on|what-s-on", re.I)


def _sqs_candidates(home_html, origin):
    """Same-site links on a homepage that look like an events page, in page
    order, as absolute URLs without query or fragment."""
    out, seen = [], set()
    host = re.sub(r"^https?://(www\.)?", "", origin).split("/")[0].lower()
    for m in re.finditer(r'href=["\']([^"\'#?]+)', home_html or ""):
        href = m.group(1).strip()
        absu = _urljoin(origin + "/", href)
        h = re.sub(r"^https?://(www\.)?", "", absu).split("/")[0].lower()
        path = absu.split(h, 1)[-1] if h in absu else ""
        if h != host or not path.strip("/") or not _SQS_EVENTISH.search(path):
            continue
        if re.search(r"\.(css|js|png|jpe?g|gif|svg|webp|ico)$|/s/|/static/|/api/", path, re.I):
            continue
        # A single event's page (/events/some-show) -> its collection.
        parts = [x for x in path.split("/") if x]
        col = "/" + parts[0]
        u = _urljoin(origin + "/", col)
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def sqs_rediscover(url, fetcher=None):
    """(page, used_url, homepage) for a Squarespace source whose collection URL
    404ed. page is None when no events collection was found."""
    fetcher = fetcher or fetch
    m = re.match(r"(https?://)(www\.)?([^/]+)", url)
    origins = [f"{m.group(1)}{m.group(2) or ''}{m.group(3)}",
               f"{m.group(1)}{'' if m.group(2) else 'www.'}{m.group(3)}"] if m else []
    home = None
    for origin in origins:
        try:
            home = fetcher(origin + "/")
        except Exception as e:
            print(f"  note: rediscover {origin}/: {type(e).__name__}: {str(e)[:80]}")
            continue
        for cand in _sqs_candidates(home, origin)[:8]:
            ju = cand + "?format=json"
            if ju == url:
                continue
            try:
                page = fetcher(ju)
                data = json.loads(page)
            except Exception:
                continue
            if isinstance(data, dict) and ("upcoming" in data or "past" in data):
                print(f"  note: rediscovered events collection at {ju} (was {url})")
                return page, ju, home
        break
    return None, None, home


def _cap_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "source"


def _reset_captures():
    _CAPTURES.clear()
    try:
        for f in os.listdir(CAPTURE_DIR):
            os.remove(os.path.join(CAPTURE_DIR, f))
    except FileNotFoundError:
        pass


# Key-shaped strings are blanked before a page is saved: GitHub's push
# protection refuses the whole nightly commit otherwise (it did for Seattle,
# Dec 17 2026; same pattern as build_city.py).
_CAP_KEYS = re.compile(r"\b(?:[sp]k\.eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}|AIza[0-9A-Za-z_\-]{35}|sk_live_[0-9A-Za-z]{16,}|"
                       r"xox[abpr]-[0-9A-Za-z\-]{10,}|gh[pousr]_[0-9A-Za-z]{30,}|AKIA[0-9A-Z]{16})")


def _save_capture(name, page, note=""):
    try:
        os.makedirs(CAPTURE_DIR, exist_ok=True)
        entry = {"source": name, "note": note[:300], "file": ""}
        if isinstance(page, str) and page:
            fn = _cap_slug(name) + ".html"
            # Dec 1 2026: Wix pages run ~1.4 MB and the events blob sits at
            # the END; a head-only cut hid it. Keep head and tail.
            page = _CAP_KEYS.sub("[key]", page)
            body = page if len(page) <= 800000 else (
                page[:400000] + "\n<!-- og/health: middle cut -->\n" + page[-400000:])
            with open(os.path.join(CAPTURE_DIR, fn), "w", encoding="utf-8") as fh:
                fh.write(body)
            entry["file"] = fn
            entry["bytes"] = len(page)
        _CAPTURES[name] = entry
        with open(os.path.join(CAPTURE_DIR, "index.json"), "w") as fh:
            json.dump({"captured": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
                       "sources": list(_CAPTURES.values())}, fh, indent=1)
    except Exception as e:
        print(f"  note: capture for {name} failed: {type(e).__name__}: {e}")


# Coverage captures (Nov 30 2026 auto-repair). short/stale flags say "go look
# at the venue's own site", but the repair task's sandbox can't reach venue
# sites and its web reader has been refused four runs running, so those flags
# sat unverified. Now, for every venue the LAST run flagged short or stale, the
# page the runner read for it is saved to og/health/ as "<venue> (coverage)",
# the same way empty sources are. A parser that reads a per-venue sub-page
# (McMenamins' scroll list) stashes it in VENUE_PAGES[venue].
VENUE_PAGES = {}


def coverage_flagged(health):
    """Pure: venue -> kind for last run's short/stale/partial health rows.
    Dec 1 2026: 'partial' added -- Tomorrow's Verse went 68 -> 12 with no
    WARN and no page saved (only zeros were captured), so the repair run had
    nothing to look at."""
    return {i["venue"]: i["kind"] for i in (health or {}).get("items", [])
            if i.get("kind") in ("short", "stale", "partial") and i.get("venue")}


def _prev_coverage_flags():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "manual_shows.json")) as fh:
            return coverage_flagged(json.load(fh).get("_health"))
    except Exception:
        return {}


# Monday spot audit (Dec 7 2026 auto-repair). The repair task picks 5 venues a
# week that weren't flagged and compares each venue's own calendar with the
# feed -- but its sandbox can't reach venue sites and its web reader has been
# refused every run since late November, so the audit never happened. On
# Mondays the runner now saves the page it read for 5 venues, rotating
# alphabetically through the scraped venues (manual_shows.json _last_good),
# as "<venue> (coverage)" captures with note "audit". Week 0 = Dec 7 2026.
AUDIT_PER_WEEK = 5
AUDIT_EPOCH = datetime.date(2026, 12, 7)


def audit_venues(names, today, per=AUDIT_PER_WEEK, epoch=AUDIT_EPOCH):
    """Pure: this Monday's audit venues -- `per` names from the alphabetical
    list, advancing `per` each week and wrapping. [] on other weekdays."""
    names = sorted(set(n for n in names if n), key=str.lower)
    if not names or today.weekday() != 0:
        return []
    start = (((today - epoch).days // 7) * per) % len(names)
    return [names[(start + i) % len(names)] for i in range(min(per, len(names)))]


def _audit_flags(today):
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "manual_shows.json")) as fh:
            names = list((json.load(fh).get("_last_good") or {}).keys())
    except Exception:
        return {}
    picks = audit_venues(names, today)
    if picks:
        print(f"  AUDIT: saving the runner's page for {', '.join(picks)}")
    return {v: "audit" for v in picks}


def save_coverage_captures(flagged, rows, last_page, src_name):
    """For each flagged venue in this source's rows, keep the page the runner
    read (the venue's own stashed page first, else the source's last page)."""
    for v in sorted({r.get("venue", "") for r in rows} & set(flagged)):
        page = VENUE_PAGES.pop(v, None) or last_page
        if isinstance(page, str) and page:
            ds = sorted(r["date"][:10] for r in rows if r.get("venue") == v)
            _save_capture(f"{v} (coverage)", page,
                          f"coverage: {flagged[v]} -- {len(ds)} rows, furthest {ds[-1] if ds else '-'}; "
                          f"source {src_name}")


def _source_urls(src, ok):
    """A source's urls, then -- only while nothing has fetched and parsed --
    its fallback_urls, first success wins (Dec 2 2026: The Reser's REST API
    404s; its iCal export is the second door). A fallback that served is
    named in FETCH_NOTES."""
    for u in src["urls"]:
        yield u
    for u in src.get("fallback_urls") or ():
        if ok():
            return
        FETCH_NOTES[src["name"]] = f"primary failed ({FETCH_NOTES.get(src['name'], '')[:80]}); trying {u}"
        yield u


def unread_reports(unread, rows, notes):
    """Pure: (name, why) for each source that would not open and whose venue has no show from any other source.
    The safety net names a venue that went quiet, but only if it has read at least once: the High Limit Room was
    refused on its very first build (Jan 1 2027) and the health report said nothing."""
    have = {r.get("venue") for r in rows}
    return [(n, "could not be read: " + (notes.get(n) or "no answer")[:140]) for n in unread
            if not any(v and (n == v or n.startswith(v + " (")) for v in have)]


def scrape():
    pacific = datetime.timezone(datetime.timedelta(hours=-8))
    today = datetime.datetime.now(pacific).date()
    horizon = (today + datetime.timedelta(days=HORIZON_DAYS)).isoformat()
    lower = today.isoformat()
    out = []
    # YIELD-ZERO detection. "0 shows" has always been printed identically for
    # three completely different situations, and that ambiguity is what let
    # Artichoke serve stale data for four runs: Eventbrite changed a tag, the
    # parser matched nothing, returned [] with no exception, and the line read
    # exactly like a venue with an empty calendar. Nothing warned until
    # DROPPED-TO-0 fired -- by which point the feed had been wrong for days.
    #
    #   fetch failed        -> already loud (WARN, from the except below)
    #   fetched, parsed 0   -> SUSPECT: a live page the parser can no longer read
    #   parsed N, kept 0    -> SUSPECT: every row fell outside the date window
    #   genuinely empty     -> fine, and the only one that should be quiet
    #
    # The middle two are near-certainly bugs and are now reported on the FIRST
    # run rather than the fourth. Sources that legitimately sit empty opt out
    # with {"may_be_empty": True} so the signal stays worth reading.
    zero_reports, unread = [], []
    _reset_captures()
    flagged = _prev_coverage_flags()
    for _v, _k in _audit_flags(today).items():
        flagged.setdefault(_v, _k)
    VENUE_PAGES.clear()
    for src in SOURCES:
        got = []
        fetched_ok = False
        raw_count = 0
        last_page = None
        for url in _source_urls(src, lambda: fetched_ok):
            # Per-venue isolation: a single source throwing (exception, timeout,
            # bot-challenge, shape change) must NOT abort the scrape or lose the
            # other venues. Log loudly and continue.
            try:
                if src.get("walled"):
                    # Headless tier, parser-owned fetch: the parser does its own
                    # navigation (e.g. Goodfoot clears the challenge on the
                    # homepage, then reads the site's JSON API in-session).
                    rows = src["parser"](None, today)
                elif src.get("tls"):
                    # TLS-fingerprint tier: Chrome's handshake without a
                    # browser. For firewalls that block on the connection,
                    # not the headers. Cheaper and steadier than headless.
                    rows = tls_rows(src, url, today)
                    mark_sold_out(rows)
                elif src.get("headless"):
                    # Headless tier, loop-owned fetch: Chromium clears the
                    # challenge and the parser gets ordinary rendered HTML, so
                    # an existing HTML parser needs no changes to move behind a
                    # wall. Kelly's Olympian lived here Sep 2026 until the
                    # TLS tier above got it back onto its JSON API.
                    from fetch_headless import fetch_headless
                    page = fetch_headless(url)
                    rows = src["parser"](page, today)
                    mark_sold_out(rows, page if isinstance(page, str) else None)
                else:
                    try:
                        page = fetch(url)
                    except requests.HTTPError as he:
                        if not (src.get("sqs_rediscover") and "404" in str(he)):
                            raise
                        page, used, home = sqs_rediscover(url)
                        if page is None:
                            last_page = home
                            raise
                        FETCH_NOTES.setdefault(src["name"], f"collection moved: {url} 404, read {used}")
                    last_page = page
                    rows = src["parser"](page, today)
                    mark_sold_out(rows, page if isinstance(page, str) else None)
                # Reaching here means the fetch returned real content and the
                # parser ran without raising -- so a zero count below is the
                # parser's verdict on a live page, not a transport failure.
                fetched_ok = True
                rows = rows or []
                raw_count += len(rows)
                got.extend(rows)
            except Exception as e:
                # A source can mark URLs it EXPECTS to 404 -- Spare Room posts
                # one page per month and next month's does not exist until
                # they write it. That is the normal state for weeks at a
                # time, and a WARN every night for it teaches the eye to
                # skip the WARN block. Say it once, quietly, and move on.
                if url in src.get("optional_urls", ()) and "404" in str(e):
                    print(f"  note: {src['name']}: {url.rsplit('/', 1)[-1]} not posted yet (404, expected)")
                else:
                    print(f"  WARN: {src['name']} parser failed: {type(e).__name__}: {e} ({url})")
                    if src["name"] not in FETCH_NOTES:
                        FETCH_NOTES[src["name"]] = f"{type(e).__name__}: {str(e)[:120]}"
        raw = list(got)
        got = [s for s in got if lower <= s["date"] <= horizon]
        print(f"  {src['name']}: {len(got)} shows")
        if src["name"] in EARLY_STOP_PAGES:
            _save_capture(src["name"], EARLY_STOP_PAGES.pop(src["name"]), FETCH_NOTES.get(src["name"], ""))
        if not got and (not src.get("may_be_empty") or (src.get("fallback_urls") and not fetched_ok)) \
                and src["name"] not in _CAPTURES:
            _save_capture(src["name"], last_page, FETCH_NOTES.get(src["name"], ""))
        if flagged and got:
            save_coverage_captures(flagged, got, last_page, src["name"])
        # "May be empty" is about a page that was read. One that would not open is a fault and gets named (Montavilla
        # Station's site hung up on us for weeks and nothing said so, Dec 31 2026).
        if not got and not fetched_ok and src.get("may_be_empty") and "404" not in FETCH_NOTES.get(src["name"], ""):
            zero_reports.append((src["name"], "could not be read: " + (FETCH_NOTES.get(src["name"]) or "no answer")[:140]))
        if not got and fetched_ok and not src.get("may_be_empty"):
            if raw_count and all(s["date"] < lower for s in raw):
                # Every listing is in the past: the venue hasn't posted the
                # next one yet (LaVerne's, Sep 25 2026 -- a hand-typed page
                # still showing last week). Quiet, not a breakage.
                zero_reports.append(
                    (src["name"], f"nothing upcoming posted yet (latest listing {max(s['date'] for s in raw)})"))
            elif raw_count:
                zero_reports.append(
                    (src["name"], f"parsed {raw_count} row(s) but every one fell outside "
                                  f"today..+{HORIZON_DAYS}d -- stale calendar or a date-parsing bug"))
            else:
                zero_reports.append(
                    (src["name"], "fetched OK but the parser found no events -- "
                                  "the page shape likely changed"))
        out.extend(got)
        if not got and not fetched_ok and not src.get("may_be_empty"):
            unread.append(src["name"])
    zero_reports += unread_reports(unread, out, FETCH_NOTES)
    return out, zero_reports

_BASELINE_FILE = os.path.join(os.path.dirname(__file__), "venue_baselines.json")
_BASELINE_HISTORY = 10   # rolling window of recent run counts per venue
_ANOMALY_PCT = 0.60      # flag drop/spike beyond +/-60% of trailing average
# Layer 2 - sustained-decline detector. Calibrated against the real 10-run
# windows in venue_baselines.json: these values catch the Laurelthirst-style
# bleed (-23% cumulative) and today flag only Barrel Room (known dead) and
# McMenamins Edgefield (18 -> 6), with zero false positives on flat, noisy,
# rising, or small-venue series.
_DECLINE_MIN_WINDOW = 5   # need a real history before judging a trend
_DECLINE_MIN_AVG = 10     # ignore small venues where +/-2 shows is noise
_DECLINE_MIN_STEPS = 3    # separate declining steps, so one dip cannot trip it
_DECLINE_CUM_PCT = 0.20   # cumulative loss vs the start of the window


# Venues whose count THIS RUN is a known fallback, not a real reading. A parser
# adds itself here when it serves degraded data (e.g. Wix: the API failed and
# the 20-event warmup page was used instead of the full calendar).
#
# check_baselines still compares such a count to history and fires whatever
# alert applies -- but it does NOT append it to the history. Learning from a
# fallback is how Tomorrow's Verse went unnoticed: weeks at 20 (API broken)
# taught the baseline that ~43 was normal, so the recovery to 76 fired as a
# "spike" and the relapse to 20 -- a 74% loss of real data -- looked ordinary.
# The detector was measuring against the broken state. A fallback should be
# judged against health, not become the definition of it.
DEGRADED_VENUES = set()
_DEGRADED_ORIGINS = set()

# Venues whose calendar goes to zero every year on purpose. For these, a
# decline into autumn and a spike in spring are the venue working, not the
# scraper breaking. Their counts are still compared and still learned into
# history -- an off-season IS real data -- but the decline-shaped alerts
# (DROPPED TO 0, drop, SUSTAINED DECLINE) print as expected-seasonal notes
# rather than ALERTs, so the alert block stays worth reading. Edgefield's
# 18 -> 6 in Aug 2026 fired as "possible slow scraper bleed"; it was the
# lawn closing for the year. Spikes are left alone: a season opening is
# worth a glance, and it is one line a year.
SEASONAL_VENUES = {
    "McMenamins Edgefield",      # outdoor concerts, summer only
    "Cascades Amphitheater",     # outdoor, summer only
    "Pioneer Courthouse Square", # summer series
    "The Ruins",                 # Columbia Gorge, seasonal
    "Britt Pavilion",            # Jacksonville outdoor shed, season ends late Sep (Oct 13 2026)
    "Cuthbert Amphitheater",     # Eugene outdoor shed, last 2026 show Oct 3 (Oct 13 2026)
}


def check_baselines(scraped):
    # S1: per-venue count baseline + zero-drop/anomaly alert. Compares each
    # venue's count this run to its trailing history; loudly flags venues that
    # dropped to 0 (had shows before) or moved >60% vs their average. Seeds
    # silently on first sighting. Updates the rolling history file each run.
    from collections import Counter
    counts = Counter(s.get("venue", "") for s in scraped)
    try:
        hist = json.load(open(_BASELINE_FILE))
    except Exception:
        hist = {}
    alerts = []
    seasonal_notes = []
    venues = set(hist) | set(counts)
    for v in sorted(venues):
        if not v:
            continue
        now = counts.get(v, 0)
        past = hist.get(v, [])
        if past:
            avg = sum(past) / len(past)
            msg = None
            if now == 0 and avg > 0:
                msg = f"{v}: DROPPED TO 0 (trailing avg {avg:.1f})"
                decline = True
            elif avg > 0 and abs(now - avg) / avg > _ANOMALY_PCT:
                direction = "spike" if now > avg else "drop"
                msg = f"{v}: {direction} {now} vs avg {avg:.1f} (>{int(_ANOMALY_PCT*100)}%)"
                decline = direction == "drop"
            if msg:
                (seasonal_notes if (decline and v in SEASONAL_VENUES) else alerts).append(msg)
    # roll the history forward (append this run, cap window); seed new venues
    new_hist = {}
    for v in venues:
        if not v:
            continue
        if v in DEGRADED_VENUES:
            # Carry history forward unchanged: this count is a fallback, not
            # a reading of the venue. Compared above, not learned here.
            new_hist[v] = hist.get(v, [])[-_BASELINE_HISTORY:]
            continue
        new_hist[v] = (hist.get(v, []) + [counts.get(v, 0)])[-_BASELINE_HISTORY:]
    if DEGRADED_VENUES:
        print(f"  baseline: {len(DEGRADED_VENUES)} venue(s) served fallback data this run; "
              f"history NOT updated for: {', '.join(sorted(DEGRADED_VENUES))}")

    # Layer 2: slope-aware sustained-decline detector. The checks above only
    # trip on drop-to-zero or a single-run swing beyond +/-60%, so a slow
    # multi-week bleed slides under both (Laurelthirst went 34 -> 25, about
    # -23%, and never alarmed). This catches a venue that has been quietly
    # eroding: enough separate declining steps to rule out noise, a meaningful
    # cumulative loss, and a big enough venue that +/-2 shows is not just churn.
    for v in sorted(venues):
        if not v:
            continue
        h = new_hist.get(v, [])
        if len(h) < _DECLINE_MIN_WINDOW:
            continue
        prior = h[:-1]
        if not prior or (sum(prior) / len(prior)) < _DECLINE_MIN_AVG:
            continue
        steps = sum(1 for i in range(1, len(h)) if h[i] < h[i - 1])
        start = sum(h[:3]) / 3.0
        if start <= 0:
            continue
        cum = (h[-1] - start) / start
        if steps >= _DECLINE_MIN_STEPS and cum <= -_DECLINE_CUM_PCT:
            (seasonal_notes if v in SEASONAL_VENUES else alerts).append(
                f"{v}: SUSTAINED DECLINE {h[-1]} vs {start:.1f} at window start "
                f"({cum * 100:+.0f}%, {steps} declining steps) -- possible slow scraper bleed")

    if alerts:
        print(f"BASELINE ALERT: {len(alerts)} venue(s) anomalous:")
        for a in alerts:
            print(f"  ALERT: {a}")
    if seasonal_notes:
        print(f"  seasonal (expected, not counted as alerts): {len(seasonal_notes)}")
        for a in seasonal_notes:
            print(f"    season: {a}")
    else:
        print(f"BASELINE: {len([v for v in counts if v])} venues OK, 0 anomalies")
    try:
        with open(_BASELINE_FILE, "w") as f:
            json.dump(new_hist, f, indent=2, sort_keys=True)
    except Exception as e:
        print(f"  WARN: could not write baselines: {e}")
    return alerts



# --- Layer 3: retention expiry + per-venue staleness --------------------------
# manual_shows.json retains a venue's last good scrape whenever that venue
# scrapes zero. That is correct for a transient blip (Kelly's Olympian scraped
# zero once and recovered the next run with real data) and wrong for a source
# that is permanently gone (Barrel Room migrated off its old site and served 44
# fossil listings for 32 days, because retention had no expiry).
#
# N is deliberately smaller than _BASELINE_HISTORY: the DROPPED-TO-0 alert fades
# as the trailing average decays toward zero over the window, so retention must
# die while that alert is still audible, not after it has gone silent.
_RETENTION_MAX_ZERO_RUNS = 5   # 5 consecutive zero-scrape runs, vs a 10-run alert window


def _trailing_zeros(hist):
    n = 0
    for x in reversed(hist or []):
        if x == 0:
            n += 1
        else:
            break
    return n


def retention_status(hist):
    """Split tracked venues into (expired, still_retained).

    Only venues that have EVER scraped successfully are eligible to expire -- a
    venue with an all-zero history was never scraped at all, so its entries in
    manual_shows.json are genuinely hand-added and must never be dropped."""
    expired, retained = {}, {}
    for v, h in (hist or {}).items():
        if not v or not h or h[-1] != 0:
            continue
        if not any(x > 0 for x in h):
            continue                      # never scraped -> hand-added, keep forever
        z = _trailing_zeros(h)
        if z >= _RETENTION_MAX_ZERO_RUNS:
            expired[v] = z
        else:
            retained[v] = z
    return expired, retained


# --- Layer 4: the safety net, by days and for partial drops (Sep 24 2026) ----
# The Goodfoot lost all 39 shows: its source failed, retention kept them for
# 5 RUNS, and five manual builds in one afternoon used those up in hours.
# Now, for every venue:
#   * a venue that scrapes ZERO keeps its last good shows for up to
#     RETAIN_DAYS calendar days since its last good scrape -- however many
#     builds run in between;
#   * a venue that suddenly scrapes FAR FEWER than usual (under PARTIAL_PCT of
#     its trailing average, average PARTIAL_MIN_AVG+) is treated as a broken
#     scrape too: today's rows plus the last good upcoming rows it didn't
#     return, and the count isn't learned into the baseline;
#   * seasonal venues are exempt from the partial rule (they really do empty);
#   * past the window, the shows expire and the log says the source is dead.
# Last good dates live in manual_shows.json under "_last_good".
RETAIN_DAYS = 7
PARTIAL_PCT = 0.40
PARTIAL_MIN_AVG = 8


def _show_key(s):
    return (s.get("date") or "", re.sub(r"[^a-z0-9]+", "", (s.get("title") or "").lower()))


def safety_net(scraped, prev_rows, prev_last_good, hist, today, canceled=None):
    """Returns (rows_to_keep_from_before, last_good, report). Pure: no I/O.

    scraped: this run's rows. prev_rows: last manual_shows.json rows (scraped
    ones, not hand-added). hist: venue_baselines BEFORE this run."""
    from collections import Counter, defaultdict
    today_s = today.isoformat()
    counts = Counter(s.get("venue", "") for s in scraped)
    by_prev = defaultdict(list)
    canceled = CANCELED_KEYS if canceled is None else canceled
    for s in prev_rows:
        if (s.get("date") or "") >= today_s and _show_key(s) not in canceled:
            # Dec 2 2026: a night the venue's own feed marks cancelled is
            # not held (Tomorrow's Verse's cancelled weekly regulars).
            by_prev[s.get("venue", "")].append(s)
    last_good = dict(prev_last_good or {})
    keep, report = [], {"zero": {}, "partial": {}, "expired": {}}
    for v in set(by_prev) | set(counts):
        if not v:
            continue
        past = [x for x in (hist.get(v) or []) if x > 0]
        avg = sum(past) / len(past) if past else 0
        now = counts.get(v, 0)
        if now == 0 and not past:
            # Never scraped (Dublin Pub, Oregon Zoo...): rows added by hand
            # without the _hand flag. Always kept, never expire.
            keep.extend(by_prev.get(v) or [])
            continue
        broken_zero = now == 0 and by_prev.get(v)
        broken_partial = (0 < now < PARTIAL_PCT * avg and avg >= PARTIAL_MIN_AVG
                          and v not in SEASONAL_VENUES and len(by_prev.get(v) or []) > now)
        if not (broken_zero or broken_partial):
            if now > 0:
                last_good[v] = today_s
            continue
        since = last_good.get(v)
        if since is None:
            since = last_good[v] = today_s          # first run of this rule: start the clock
        age = (today - datetime.date.fromisoformat(since)).days
        if age > RETAIN_DAYS:
            report["expired"][v] = age
            continue
        if broken_zero:
            keep.extend(by_prev[v])
            report["zero"][v] = (len(by_prev[v]), age)
        else:
            have = {_show_key(s) for s in scraped if s.get("venue") == v}
            extra = [s for s in by_prev[v] if _show_key(s) not in have]
            keep.extend(extra)
            report["partial"][v] = (now, round(avg), len(extra), age)
    return keep, last_good, report


# --- Feed health for the moderator menu (Sep 24 2026, Nick: yes to "tell me
# on day one"). Every SAFETY NET / EXPIRED / YIELD-ZERO line above only lands
# in the build log, which nobody reads; this is the same facts as data. It is
# written into manual_shows.json as "_health"; build_shows.py copies it into
# shows.json as "health", and the bookmark menu shows it to moderators.
DARK_REPORT_DAYS = 30   # a venue gone dark stays on the report this long, then drops off


# Coverage audit (Nov 23 2026). Polaris Hall and Mississippi Studios read only
# page 1 of a paged calendar for over a month: ~15 shows each, never more than
# ~3 weeks out, so Grass with Class (Polaris, Dec 19) and everything after it
# were missing. Nothing fired -- no zero, no drop: the count was steady because
# the page size was. Two checks catch that shape, every night, in the health
# report the daily auto-repair run reads:
#   short -- a busy room (SHORT_MIN_SHOWS+ upcoming) whose furthest show is under
#            SHORT_HORIZON_DAYS out. Busy rooms book months ahead; a calendar
#            that stops at 3 weeks is usually a paged list, a "next month"
#            button, or a load-more the reader never presses.
#   stale -- a venue still scraping shows but with no NEWLY announced show for
#            STALE_DAYS. Venues announce every week or two; a list that only
#            shrinks means the reader is stuck on old data or a cached page.
# Both are "go look at the venue's own site" flags, not alarms by themselves.
# A room that really works month-to-month goes in the OK sets with a dated note.
SHORT_MIN_SHOWS = 10
SHORT_HORIZON_DAYS = 30
STALE_DAYS = 21
# Verified Nov 30 2026 from the runner's own fetch of each venue's calendar
# (og/health coverage captures) -- the venue's page, not our parse of it.
SHORT_HORIZON_OK = {    # venue -> dated reason it's fine (verified on the venue's site)
    "Stoller Wine Bar Newberg": "2027-01-01: own Tribe API (read in Chrome) total 24, one page; live music ends Jan 30, then only a cornhole night and a paint class",
    "Hopworks Brewery": "2026-12-25: own Popmenu page and Eventbrite organizer page (o/113763965071, web reader) both end Jan 23 -- books about four weeks out; all 10 music nights now in the feed",
    "WonderLove": "2026-12-02: own /event-venue/ page is hand-typed a month at a time; the runner's copy holds December only (25 cards, Dec 2-31), no later month or pager",
    "Havalina": "2026-11-30: own Squarespace feed lists 38 upcoming, last Dec 30; posts a month at a time (Nov 17 -> Dec 4 -> Dec 29 in our history); nextPage is the past list",
    "Wilfs": "2026-12-03: own Tribe API (runner coverage capture) total 14, all on one page, last show Dec 31 (Tony Pacini Trio); closed Jan 1-7, nothing posted after",
    "Tigardville Station": "2026-12-03: own SpotHopper API (runner coverage capture) total 25; bands booked through Dec 26, then only NYE/New Year's Day/Feb 22 Margarita Day placeholders",
    "Haymaker": "2026-11-30: own /events page lists 24 upcoming, last Dec 24, no upcoming pagination; adds a month at a time",
    "Process": "2026-12-09: own Webflow homepage (runner coverage capture) has 11 cards Dec 10-Jan 1 (NYE/New Year's Day last), all read; no pager or other list; RA/Discotech list even less (to Dec 26)",
}
STALE_OK = {            # venue -> dated reason it's fine
    "Moda Center": "2026-12-25: own rosequarter.com calendar (runner coverage capture, site published Dec 19) lists 17 Rose Quarter shows Jan 31 - Sep 14 2027, every one in the feed; Ticketmaster adds the rest -- nothing new announced since Dec 3",
    "Strum PDX": "2026-11-30: own shows table lists Dec 4, 6, 11, 12 and Apr 10 (beyond the 90-day window) -- nothing missed",
    "The Cazadero": "2026-11-30: own lineup page's 2026 list ends Dec 31 (NYE, Rewound Sound); no 2027 lineup posted yet",
    "The Scout Wine Bar": "2026-11-30: own Squarespace feed has 3 upcoming music nights (Dec 12, 19, 20), all in the feed",
    "The Wild Hare Saloon": "2026-11-30: own Google Calendar last modified Nov 9, newest event created Oct 20; 10 upcoming, all read",
    "Wilfs": "2026-11-30: own Tribe API total 8 upcoming through Jan 1 (incl. closed days), all read",
    "Tigardville Station": "2026-11-30: own SpotHopper API, all pages read (3ee386fa), still only the Oct-booked Dec 4-26 bands plus holidays and Feb 22 Margarita Day",
    "Winona Grange": "2026-12-03: own events.ics (runner coverage capture): after Dec 19's square dance only K9 classes, quilting and monthly Grange meetings -- no music posted yet",
    "Stoller Wine Bar Newberg": "2026-12-23: own Tock 'Live Music' listing runs Dec 23 - Jan 30 2027 (Thu-Sat 7-9 pm); Tribe API's 16 upcoming end Jan 30 too, all in the feed -- February not posted yet",
    "Bunk Bar": "2026-12-31: own shows.bunksandwiches.com list (runner coverage capture) has 6 shows, Jan 9 - Apr 24, no pager, every one in the feed",
    "Walters Cultural Arts Center": "2026-12-31: own City of Hillsboro performance calendar (server's Chrome) lists 13, Jan 16 - May 21; the 8 we keep are all in the feed, the other 5 are circus and dance nights we leave out",
    "CORNER14": "2026-12-02: own Wix Events API read in full (614c8192): 83 scheduled = 78 Trivia Tuesdays + 5 Music Mondays (Dec 7-Jan 18), all in the feed; Sounds of Saturday nights are CANCELED there",
}
# Last day each venue gained a never-seen show, worked out from the git history
# of shows.json on Nov 23 2026 (history starts Sep 29, so "2026-09-29" means
# "that day or earlier"). Only used for a venue with no "_last_new" yet in
# manual_shows.json, so the stale check works from the first run instead of
# three weeks later. Venues not listed start at the day they are first seen.
LAST_NEW_SEED = {
    "45 East": "2026-11-07", "Al's Den": "2026-10-31", "Alberta Abbey": "2026-11-05",
    "Beach Hut Deli Tigard": "2026-11-07", "Bernese Mountain Series": "2026-10-17",
    "Birch Street Uptown Lounge": "2026-10-23", "Bunk Bar": "2026-11-15", "CORNER14": "2026-11-11",
    "Domino Room": "2026-11-12", "Hawthorne Lounge": "2026-10-23", "HiFi Wine Bar": "2026-10-24",
    "Keller Auditorium": "2026-11-15", "Lola's Room": "2026-11-15", "Music Millennium": "2026-11-07",
    "NOVA PDX": "2026-11-10", "Old Liberty Theater": "2026-10-25", "Portland Art Museum": "2026-11-11",
    "Roseland Theater": "2026-11-14", "Spare Room": "2026-11-07", "Strum PDX": "2026-11-07",
    "Talent Club": "2026-11-10", "The Cazadero": "2026-10-02", "The Goodfoot": "2026-11-16",
    "The Off Beat": "2026-11-14", "The Scout Wine Bar": "2026-10-27", "The Wild Hare Saloon": "2026-10-21",
    "Tigardville Station": "2026-10-03", "Tomorrow Theater": "2026-10-28", "Volcanic Theatre Pub": "2026-11-12",
    "Walters Cultural Arts Center": "2026-11-13", "Wilfs": "2026-11-07", "Winningstad Theatre": "2026-11-16",
    "Winona Grange": "2026-11-12", "ilani": "2026-11-10",
}


def _show_key(s):
    return (s.get("venue", ""), (s.get("date") or "")[:10],
            re.sub(r"[^a-z0-9]", "", (s.get("title") or "").lower()))


def update_last_new(prev_last_new, prev_rows, scraped, today):
    """Pure: venue -> ISO day it last gained a show the previous run did not have."""
    out = dict(LAST_NEW_SEED)
    out.update(prev_last_new or {})
    seen = {_show_key(s) for s in prev_rows}
    t = today.isoformat()
    for s in scraped:
        v = s.get("venue", "")
        if not v:
            continue
        if seen and _show_key(s) not in seen:
            out[v] = t
        out.setdefault(v, t)
    return out


def ran_dry(n, furthest, today, hist):
    """Pure: a room that used to list 5+ nights, is down to 40% of that or less, and has nothing two weeks out.
    Dec 31 2026: Seattle's Triple Door slid 9 -> 2 as December ran out because its reader never opened January
    (29 nights, Los Lobos among them). Too few rows for the SHORT rule, too slow a slide for the partial one."""
    top = max(hist or [0])
    return top >= 5 and 0 < n <= 0.4 * top and (datetime.date.fromisoformat(furthest) - today).days < 14


def coverage_items(scraped, last_new, today, skip=(), hist=None):
    """Pure: 'short' and 'stale' health rows (see the comment above)."""
    from collections import defaultdict
    up = defaultdict(list)
    for s in scraped:
        d = (s.get("date") or "")[:10]
        if s.get("venue") and d >= today.isoformat():
            up[s["venue"]].append(d)
    items = []
    for v, ds in sorted(up.items()):
        if v in skip or v in SEASONAL_VENUES:
            continue
        far = max(ds)
        out = (datetime.date.fromisoformat(far) - today).days
        dry = ran_dry(len(ds), far, today, (hist or {}).get(v))
        if ((len(ds) >= SHORT_MIN_SHOWS and out < SHORT_HORIZON_DAYS) or dry) and v not in SHORT_HORIZON_OK:
            items.append({"venue": v, "kind": "short", "scraped": len(ds), "furthest": far, "days": out})
            continue
        since = (last_new or {}).get(v)
        if since and len(ds) >= 3 and v not in STALE_OK:
            age = (today - datetime.date.fromisoformat(since)).days
            if age >= STALE_DAYS:
                items.append({"venue": v, "kind": "stale", "scraped": len(ds), "since": since, "days": age})
    return items


def net_health(net, last_good, scraped, today, zero_reports=(), notes=None, last_new=None, hist=None):
    """Pure: the safety net's report as JSON-able rows, worst first."""
    from collections import Counter
    counts = Counter(s.get("venue", "") for s in scraped)
    drop = lambda since: (datetime.date.fromisoformat(since)
                          + datetime.timedelta(days=RETAIN_DAYS + 1)).isoformat() if since else ""
    items = []
    for v, age in sorted((net.get("expired") or {}).items()):
        items.append({"venue": v, "kind": "expired", "days": age,
                      "seasonal": v in SEASONAL_VENUES})
    note_for = lambda v: next((w for name, w in (notes or {}).items() if name == v or name.startswith(v + " (")), "")
    for v, (n, age) in sorted((net.get("zero") or {}).items()):
        items.append({"venue": v, "kind": "zero", "scraped": 0, "shown": n,
                      "since": last_good.get(v, ""), "drops": drop(last_good.get(v)), "days": age,
                      "why": note_for(v)})
    for v, (now, avg, extra, age) in sorted((net.get("partial") or {}).items()):
        items.append({"venue": v, "kind": "partial", "scraped": now, "usual": avg, "added": extra,
                      "since": last_good.get(v, ""), "drops": drop(last_good.get(v)), "days": age,
                      "why": note_for(v)})
    reported = {i["venue"] for i in items}
    for v, since in sorted((last_good or {}).items()):
        if v in reported or counts.get(v) or v in SEASONAL_VENUES or not since:
            continue
        age = (today - datetime.date.fromisoformat(since)).days
        if RETAIN_DAYS < age <= DARK_REPORT_DAYS:
            items.append({"venue": v, "kind": "dark", "since": since, "days": age})
            reported.add(v)
    for v, text in sorted(SNAPSHOT_NOTES.items()):
        if v not in reported:
            items.append({"venue": v, "kind": "note", "text": text})
            reported.add(v)
    for name, why in zero_reports or ():
        # "Realm (realmpdx.com)" is the same room as the held "Realm" --
        # one line per venue, not two (Sep 25 2026).
        if not any(name == v or name.startswith(v + " (") for v in reported):
            items.append({"venue": name, "kind": "quiet" if why.startswith("nothing upcoming") else "empty", "why": why})
    if last_new is not None:
        items.extend(coverage_items(scraped, last_new, today, skip=reported, hist=hist))
    return {"checked": today.isoformat(), "items": items}


def main():
    scraped, zero_reports = scrape()
    target = os.path.join(os.path.dirname(__file__), "manual_shows.json")
    try:
        prev = json.load(open(target))
    except Exception:
        prev = {}
    prev_all = prev.get("shows", []) if isinstance(prev, dict) else []
    try:
        _hist_before = json.load(open(_BASELINE_FILE))
    except Exception:
        _hist_before = {}
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8))).date()
    keep, last_good, net = safety_net(scraped, [s for s in prev_all if not s.get("_hand")],
                                      prev.get("_last_good", {}) if isinstance(prev, dict) else {},
                                      _hist_before, today)
    # A venue on the net this run served old data: compare it, don't learn it.
    DEGRADED_VENUES.update(net["zero"].keys())
    DEGRADED_VENUES.update(net["partial"].keys())
    check_baselines(scraped)
    # Reported BEFORE the retention/staleness block, because this is the
    # upstream cause of the staleness that block describes -- and unlike
    # DROPPED-TO-0 it fires on the first bad run, not the fourth.
    if zero_reports:
        print(f"YIELD-ZERO: {len(zero_reports)} source(s) returned nothing from a page "
              f"that loaded fine:")
        for name, why in zero_reports:
            print(f"  SUSPECT: {name} -- {why}")
        print("  ^ a source that loads but yields nothing is a parser problem, not an "
              "empty calendar. If a source is legitimately empty (seasonal, closed), "
              'mark it {"may_be_empty": True} in SOURCES so this stays worth reading.')

    if net["zero"] or net["partial"]:
        print(f"SAFETY NET: {len(net['zero']) + len(net['partial'])} venue(s) kept their last good shows "
              f"(up to {RETAIN_DAYS} days):")
        for v, (n, age) in sorted(net["zero"].items()):
            print(f"  KEPT: {v} -- scraped 0 today; showing {n} upcoming from the last good scrape "
                  f"({age} day(s) ago)")
        for v, (now, avg, extra, age) in sorted(net["partial"].items()):
            print(f"  KEPT: {v} -- scraped {now} (usually ~{avg}); added back {extra} upcoming "
                  f"from the last good scrape ({age} day(s) ago)")
    if net["expired"]:
        print(f"SAFETY NET EXPIRED: {len(net['expired'])} venue(s) dropped after {RETAIN_DAYS}+ days "
              f"without a good scrape:")
        for v, age in sorted(net["expired"].items()):
            note = "seasonal venue, off-season" if v in SEASONAL_VENUES else "source likely dead -- fix or remove the parser"
            print(f"  EXPIRED: {v} ({age} days) -- {note}")

    last_new = update_last_new(prev.get("_last_new", {}) if isinstance(prev, dict) else {},
                               [s for s in prev_all if not s.get("_hand")], scraped, today)
    for i in coverage_items(scraped, last_new, today, hist=_hist_before):
        if i["kind"] == "short":
            print(f"COVERAGE SHORT: {i['venue']} -- {i['scraped']} upcoming but the furthest is "
                  f"{i['furthest']} ({i['days']} days out); check the venue's own calendar for later months")
        else:
            print(f"COVERAGE STALE: {i['venue']} -- no newly announced show since {i['since']} "
                  f"({i['days']} days); check the venue's own calendar for new announcements")

    hand = [s for s in prev_all if s.get("_hand")]
    merged = hand + keep + scraped
    with open(target, "w") as f:
        json.dump({"_comment": "Auto-generated by scrape_venues.py + hand-added shows.",
                   "_last_good": last_good,
                   "_last_new": last_new,
                   "_health": net_health(net, last_good, scraped, today, zero_reports, FETCH_NOTES, last_new, _hist_before),
                   "shows": merged}, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(merged)} shows to manual_shows.json "
          f"({len(scraped)} scraped, {len(keep)} kept by the safety net, {len(hand)} hand-added)")

if __name__ == "__main__":
    main()
