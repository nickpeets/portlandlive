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
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "43.6166,-116.2009"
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
    n2 = _re.sub(r"\s*[-,]\s*(Boise|ID|Boise,\s*ID)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# boise/captures/, and `python3 new_city.py readers boise` says which reader fits.
CAPTURE = [
    ('rogue-live', 'https://gorogue365.com/live-music'),
    ('rogue-comedy', 'https://gorogue365.com/activities/comedy'),
    ('rogue-json', 'https://gorogue365.com/events?format=json'),
    ('whiskey-ev', 'https://www.whiskeyrivernampa.com/events'),
    ('barbarian-tribe', 'https://barbarianbrewing.com/wp-json/tribe/events/v1/events?per_page=50'),
    ('barbarian-ev', 'https://barbarianbrewing.com/events/'),
    ('bogus-tribe', 'https://bogusbasin.org/wp-json/tribe/events/v1/events?per_page=50'),
    ('comedylounge-tix', 'https://www.comedyloungeboise.com/tickets'),
    ('comedylounge-json', 'https://www.comedyloungeboise.com/tickets?format=json'),
    ('comedylounge-one', 'https://www.comedyloungeboise.com/tickets/p/daniel-eachus-jan-2027'),
    ('csz', 'https://www.cszboise.com/'),
    ('csz2', 'https://www.cszboise.com/shows'),
    ('cowboyroom', 'https://www.cowboyroomcomedy.com/'),
    ('maddies', 'https://www.maddiesmeridian.com/'),
    ('vintage61', 'https://www.vintage61winebar.com/'),
    ('siren', 'https://sirensongwinery.com/'),
    ('westys', 'https://www.westysgardenlanes.com/'),
    ('playerspub', 'https://playerspubboise.com/'),
    ('shredder', 'https://www.shredderboise.com/'),
    ('shredder2', 'https://theshredderboise.com/'),
    ('piglatin', 'https://www.piglatineagle.com/'),
    ('hannahs', 'https://www.humpinhannahs.com/'),
    ('pengilly-ig', 'https://www.pengillys.com/'),
    ('opera', 'https://www.operaidaho.org/calendar'),
    ('nampa-ev', 'https://nampaciviccenter.com/events/'),
    ('fromboise-ev', 'https://fromboise.com/events/'),
    ('upcoming-eb', 'https://www.eventbrite.com/o/the-olympic-venue-29988411867'),
    ('bjs-home', 'https://www.boisejazzsociety.org/artists'),
    ('egyptian-home2', 'https://egyptiantheatre.net/'),
    ('egyptian-etix', 'https://egyptiantheatre.net/events/', 'browser'),
    ('bogus-music', 'https://bogusbasin.org/things-to-do/summer/music-on-the-mountain/'),
    ('bw-tix2', 'https://tickets.boiseweekly.com/?page=2'),
    ('dudedewalt', 'https://www.dudedewaltcellars.com/'),
    ('boran', 'https://www.borancoffee.com/'),
    ('lounge-eou', 'https://www.facebook.com/loungeattheendoftheuniverse'),
    ('hap-dice', 'https://dice.fm/venue/hap-hap-lounge'),
    ('shrine-dice', 'https://dice.fm/venue/shrine-social-club'),
    ('sttreefort', 'https://treefortmusicfest.com/lineup/'),
    ('stbrandt', 'https://nnu.edu/about/events/'),
    ('amphi', 'https://www.fordidahocenter.com/events/event-listing'),
    ('bsu-music', 'https://www.boisestate.edu/music/calendar/'),
    ('jewett', 'https://www.collegeofidaho.edu/jewett-auditorium'),
    ('caldwell-fine', 'https://www.caldwellfinearts.org/'),
    ('mccall', 'https://www.thealpineplayhouse.com/'),
    ('dewaltm', 'https://www.cindercreek.com/events'),
    ('stechap', 'https://www.stechapelle.com/concert-series'),
    ('sawtooth', 'https://www.sawtoothwinery.com/events'),
    ('roots', 'https://www.idahobotanicalgarden.org/great-garden-escape/'),
]
