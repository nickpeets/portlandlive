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
    ('treefort', 'https://treefortmusichall.com/'),
    ('neurolux', 'https://neurolux.com/'),
    ('shrine', 'https://www.shrinesocialclub.com/'),
    ('knitting', 'https://bo.knittingfactory.com/'),
    ('olympic', 'https://www.theolympicboise.com/'),
    ('pengillys', 'https://www.pengillyssaloon.com/'),
    ('revolution', 'https://www.cttouringid.com/'),
    ('extramile', 'https://www.extramilearena.com/events'),
    ('morrison', 'https://www.morrisoncenter.com/events'),
    ('icarena', 'https://www.idahocentralarena.com/events'),
    ('egyptian', 'https://www.egyptiantheatre.net/'),
    ('fordidaho', 'https://www.fordidahocenter.com/events'),
    ('sapphire', 'https://www.sapphireboise.com/'),
    ('riverside', 'https://www.riversideboise.com/'),
    ('madswede', 'https://www.madswedebrewing.com/'),
    ('liquidlaughs', 'https://www.liquidlaughs.com/'),
    ('liquidboise', 'https://www.liquidboise.com/'),
    ('endofuniverse', 'https://www.endoftheuniverseboise.com/'),
    ('lateotu', 'https://lateotu.com/'),
    ('gemcenter', 'https://www.gemcenterforthearts.com/'),
    ('vac', 'https://www.visualartscollective.com/'),
    ('duckclub', 'https://duckclubpresents.com/'),
    ('duckclub2', 'https://www.theduckclub.com/'),
    ('nampacivic', 'https://www.nampaciviccenter.com/events'),
    ('boisephil', 'https://boisephil.org/calendar/'),
    ('chandlers', 'https://www.chandlersboise.com/live-music'),
    ('crft', 'https://www.crft.social/'),
    ('westerncollective', 'https://www.westerncollective.beer/'),
    ('boisebrewing', 'https://boisebrewing.com/'),
    ('payette', 'https://www.payettebrewing.com/events'),
    ('telaya', 'https://telayawine.com/events'),
    ('indiancreek', 'https://www.indiancreekplaza.com/events'),
    ('jump', 'https://jumpboise.org/events'),
    ('record', 'https://www.therecordexchange.com/'),
    ('botanical', 'https://idahobotanicalgarden.org/events/'),
    ('outlaw', 'https://outlawfield.com/'),
    ('downtown', 'https://downtownboise.org/events'),
    ('downtownmusic', 'https://downtownboise.org/events/live-music'),
    ('visit', 'https://visitboise.com/events/'),
    ('bspr', 'https://www.boisestatepublicradio.org/community-calendar'),
    ('base', 'https://baselocal.com/?p=5770'),
    ('citylife', 'https://citylifestyle.com/articles/the-treasure-valleys-soundtrack-to-your-summer'),
    ('grainey', 'https://tomgraineys.com/'),
    ('buffalo', 'https://www.buffaloclubboise.com/'),
    ('flyingm', 'https://www.flyingmcoffee.com/'),
    ('somewhere', 'https://www.somewherebarboise.com/'),
    ('haphap', 'https://www.haphaplounge.com/'),
    ('idahojazz', 'https://www.boisejazzsociety.org/'),
    ('ranchclub', 'https://www.ranchclubboise.com/'),
    ('mardigras', 'https://www.mardigrasballroom.com/'),
    ('boisecentre', 'https://boisecentre.com/events/'),
    ('treefortfest', 'https://treefortmusicfest.com/'),
    ('ticketweb', 'https://www.ticketweb.com/search?q=boise'),
    ('idahohost', 'https://www.idahostatesman.com/entertainment/'),
]
