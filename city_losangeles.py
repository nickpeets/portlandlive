"""Los Angeles: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "losangeles"
LABEL = "Los Angeles"
TZ = "America/Los_Angeles"
BASE = "/losangeles"
REGION = "CA"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('900', '902', '903', '904', '905', '906', '907', '908', '910', '911', '912', '913', '914', '915', '916', '917', '918')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "34.0522,-118.2437"
RADIUS = 25
MIN_SHOWS = 100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
}
TM_ALIASES = {}             # Ticketmaster's spelling -> the name above
ZIP_HOODS = {}              # ZIP -> neighborhood, for rooms not in VENUES
EXCLUDE_VENUE = None        # a regex of rooms to leave out (casinos out of town, say)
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


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# losangeles/captures/, and `python3 new_city.py readers losangeles` says which reader fits.
CAPTURE = [
    ("comedy-store", "https://thecomedystore.com/calendar/2027-01"), ("comedy-store-day", "https://thecomedystore.com/calendar/day/2027-01-09"),
    ("laugh-factory", "https://www.laughfactory.com/clubs/hollywood/shows"), ("ucb-month", "https://ucbcomedy.com/shows/los-angeles/la-month-view/"),
    ("groundlings-cal", "https://purchase.groundlings.com/events"), ("groundlings", "https://www.groundlings.com/shows"),
    ("dynasty", "https://www.dynastytypewriter.com/calendar-opendate", "browser"), ("dynasty-cal", "https://calendar.dynastytypewriter.com/"),
    ("elysian-cal", "https://www.elysiantheater.com/calendar", "browser"), ("elysian-json", "https://www.elysiantheater.com/calendar?format=json"),
    ("lyric-hyperion", "https://www.lyrichyperion.com/tickets", "browser"), ("flappers", "https://www.flapperscomedy.com/site/calendar_test_2025.php"),
    ("haha", "https://hahacomedyclub.com/calendar"), ("ice-house", "https://icehousecomedy.com/", "browser"),
    ("comedy-chateau", "https://www.thecomedychateau.com/calendar"), ("westside", "https://westsidecomedy.com/tickets/"),
    ("crow", "https://www.crowcomedy.com/showsandtickets", "browser"), ("pack", "https://packtheater.com/shows", "browser"),
    ("largo", "https://www.largo-la.com/"), ("baby-battista", "https://www.babybattista.la/"),
    # music
    ("zebulon", "https://zebulon.la/", "browser"), ("gold-diggers", "https://gold-diggers.com/pages/events", "browser"),
    ("permanent-records", "http://roadhouse.permanentrecordsla.com/"), ("troubadour", "https://troubadour.com/"),
    ("sid-the-cat", "https://www.sidthecat.com/", "browser"), ("alexs-bar", "https://www.alexsbar.com/pages/shows", "browser"),
    ("world-stage", "https://www.theworldstage.org/events.html"), ("vibrato", "https://www.vibratogrilljazz.com/music?format=json"),
    ("mint", "https://themintla.com/events/", "browser"), ("genghis-cohen", "https://www.genghiscohen.com/events", "browser"),
    ("goldfish", "https://www.thegoldfishla.com/events", "browser"), ("goldfish-json", "https://www.thegoldfishla.com/events?format=json"),
    ("el-cid", "https://www.elcidsunset.com/events?format=json"), ("catch-one", "https://www.catch.one/events", "browser"),
    ("redwood", "https://theredwoodbar.com/calendar"), ("harvard-stone", "https://harvardandstone.com/calendar/", "browser"),
    ("viper", "https://www.viperroom.com/calendar.php"), ("2220", "https://2220arts.org/events", "browser"),
    ("paramount", "https://www.paramountla.com/events/", "browser"), ("1720", "https://1720.la/events/"),
    ("sam-first", "https://www.samfirstbar.com/upcoming-shows"), ("mccabes", "https://www.mccabes.com/concerts-landing/"),
    ("bellwether", "https://thebellwetherla.com/calendar/"), ("bourbon-room", "https://bourbonroomhollywood.com/", "browser"),
    ("greek", "https://www.lagreektheatre.com/events-tickets/"), ("hollywood-bowl", "https://www.hollywoodbowl.com/tickets-and-events/calendar", "browser"),
    ("ford", "https://www.theford.com/tickets-and-events/calendar", "browser"), ("catalina", "https://catalinajazzclub.com/calendar/"),
    ("avalon", "https://avalonhollywood.com/events"), ("vermont", "https://www.vermonthollywood.com/upcoming-events/"),
    ("moroccan", "https://themoroccan.com/calendar/"), ("baked-potato", "https://www.thebakedpotato.com/events-calendar/"),
    ("silverlake-lounge", "https://thesilverlakelounge.com/"), ("levitt", "https://levittlosangeles.org/"), ("airliner", "https://theairlinerla.com/"),
    ("hollywood-forever", "https://hollywoodforever.com/culture/"), ("alex-theatre", "https://www.alextheatre.org/", "browser"),
    ("broad-stage", "https://broadstage.org/tickets-shows/calendar/"),
]
