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
    ('olympicvenue', 'https://theolympicvenue.com/'),
    ('olympic-eb', 'http://theolympicvenue.eventbrite.com/'),
    ('duckclub-shows', 'https://theduckclub.com/shows/'),
    ('tmh-shows', 'https://treefortmusichall.com/shows/'),
    ('haphap-shows', 'https://treefortmusichall.com/hap-hap/'),
    ('shrine-shows', 'https://shrinesocialclub.com/shows/'),
    ('neurolux-live', 'https://www.neurolux.com/live-music/'),
    ('knit-cal', 'https://bo.knittingfactory.com/calendar/'),
    ('vac-events', 'https://visualartscollective.com/events/'),
    ('rev-tribe', 'https://www.cttouringid.com/wp-json/tribe/events/v1/events?per_page=50'),
    ('ct-venues', 'https://www.cttouringid.com/venues/'),
    ('ibg-tribe', 'https://www.idahobotanicalgarden.org/wp-json/tribe/events/v1/events?per_page=50'),
    ('visit-tribe', 'https://visitboise.com/wp-json/tribe/events/v1/events?per_page=100'),
    ('visit-tribe2', 'https://visitboise.com/wp-json/tribe/events/v1/events?per_page=50&page=2'),
    ('visit-tribe3', 'https://visitboise.com/wp-json/tribe/events/v1/events?per_page=50&page=3'),
    ('visit-venues', 'https://visitboise.com/wp-json/tribe/events/v1/venues?per_page=50'),
    ('sapphire-events', 'https://www.sapphireboise.com/events'),
    ('sapphire-json', 'https://www.sapphireboise.com/events?format=json'),
    ('sapphire-live', 'https://www.sapphireboise.com/live-music'),
    ('riverside-live', 'https://www.riversideboise.com/hotelevents'),
    ('riverside-json', 'https://www.riversideboise.com/hotelevents?format=json'),
    ('bboise-json', 'https://boisebrewing.com/events?format=json'),
    ('bboise-ev', 'https://boisebrewing.com/events'),
    ('payette-json', 'https://www.payettebrewing.com/taproom-events?format=json'),
    ('indian-json', 'https://www.indiancreekplaza.com/calendar?format=json'),
    ('telaya-tribe', 'https://telayawine.com/wp-json/tribe/events/v1/events?per_page=50'),
    ('egyptian-cal', 'https://egyptiantheatre.net/events/'),
    ('egyptian-cal2', 'https://egyptiantheatre.net/calendar/'),
    ('nampa-cal', 'https://nampaciviccenter.com/calendar/'),
    ('dt-cal', 'https://downtownboise.org/events/events-calendar', 'browser'),
    ('dt-venues', 'https://downtownboise.org/events/entertainment-venues'),
    ('bw-tix', 'https://tickets.boiseweekly.com/'),
    ('bw-cal', 'https://www.boiseweekly.com/calendar/'),
    ('madswede2', 'https://madswedebrewing.com/events'),
    ('end2', 'https://www.loungeattheendoftheuniverse.com/'),
    ('end3', 'https://endoftheuniverse.live/'),
    ('pengilly2', 'https://pengillyssaloon.com/'),
    ('grainey2', 'https://www.tomgraineys.com/'),
    ('whiskeyriver', 'https://www.whiskeyrivernampa.com/'),
    ('bogus', 'https://bogusbasin.org/events/'),
    ('chandlers2', 'https://www.chandlersboise.com/category/live-music/'),
    ('chandlers3', 'https://www.chandlersboise.com/'),
    ('jump2', 'https://jumpboise.org/calendar/'),
    ('outlaw2', 'https://outlawfieldboise.com/'),
    ('boiselittle', 'https://boiselittletheater.org/'),
    ('comedylounge', 'https://www.thecomedyloungeboise.com/'),
    ('comedylounge2', 'https://www.comedyloungeboise.com/'),
    ('boisecomedy', 'https://www.boisecomedyclub.com/'),
    ('recordx', 'https://www.therecordexchange.com/events/'),
    ('flyingm-ev', 'https://www.flyingmcoffee.com/pages/events'),
    ('bjs', 'https://www.boisejazzsociety.org/2026-2027'),
    ('eagle', 'https://www.cityofeagle.org/'),
    ('roguetv', 'https://gorogue365.com/'),
    ('fromboise', 'https://fromboise.com/'),
    ('roadhouse', 'https://www.themillboise.com/'),
    ('dice-tmh', 'https://dice.fm/venue/treefort-music-hall-8qlw'),
    ('dice-vac', 'https://dice.fm/venue/visual-arts-collective-3rdp?lng=en-US'),
    ('brandt', 'https://www.nnu.edu/brandt/'),
    ('revhouse', 'https://www.revolutionconcerthouse.com/'),
    ('barbarian', 'https://www.barbarianbrewing.com/'),
    ('motherearth', 'https://www.motherearthbrewco.com/nampa/'),
    ('crescent', 'https://www.crescentnolawyers.com/'),
]
