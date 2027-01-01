"""Denver: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "denver"
LABEL = "Denver"
TZ = "America/Denver"
BASE = "/denver"
REGION = "CO"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('800', '801', '802', '803', '804')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "39.7392,-104.9903"
RADIUS = 30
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
    n2 = _re.sub(r"\s*[-,]\s*(Denver|CO|Denver,\s*CO)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# denver/captures/, and `python3 new_city.py readers denver` says which reader fits.
CAPTURE = [
    ("cervantes", "https://www.cervantesmasterpiece.com/events/"),
    ("larimer", "https://larimerlounge.com/events/"),
    ("lostlake", "https://lost-lake.com/events/"),
    ("globehall", "https://globehall.com/events/"),
    ("hidive", "https://hi-dive.com/"),
    ("hidive-events", "https://hi-dive.com/events/"),
    ("skylark", "https://www.skylarklounge.com/"),
    ("dazzle", "https://www.dazzledenver.com/"),
    ("nocturne", "https://www.nocturnejazz.com/"),
    ("nocturne-cal", "https://www.nocturnejazz.com/calendar"),
    ("herbs", "https://www.herbsbar.com/"),
    ("mercury", "https://www.mercurycafe.com/"),
    ("mercury-events", "https://www.mercurycafe.com/events/"),
    ("levitt", "https://www.levittdenver.org/"),
    ("swallowhill", "https://swallowhillmusic.org/concerts/"),
    ("comedyworks", "https://www.comedyworks.com/"),
    ("comedyworks-events", "https://www.comedyworks.com/events"),
    ("improv", "https://improv.com/denver/calendar/"),
    ("rise", "https://risecomedy.com/"),
    ("dcu", "https://denvercomedyunderground.com/"),
    ("blackbox", "https://blackboxdenver.co/"),
    ("ophelias", "https://opheliasdenver.com/"),
    ("meowwolf", "https://meowwolf.com/events/denver"),
    ("yourmomshouse", "https://www.yourmomshousedenver.com/"),
    ("roxy", "https://www.theroxydenver.com/"),
    ("roxybroadway", "https://roxybroadway.com/"),
    ("hq", "https://www.hqdenver.com/"),
    ("seventhcircle", "https://www.seventhcirclemusiccollective.com/"),
    ("oriental", "https://www.theorientaltheater.com/"),
    ("ziggys", "https://www.ziggyslivemusic.com/"),
    ("grizzlyrose", "https://grizzlyrose.com/"),
    ("moes", "https://www.moesdenver.com/"),
    ("buffalorose", "https://buffalorose.net/"),
    ("wildgoose", "https://wildgoosesaloon.com/"),
    ("dirtydogs", "https://www.dirtydogsroadhouse.com/"),
    ("hermans", "https://www.hermanshideaway.com/"),
    ("foxboulder", "https://z2ent.com/events"),
    ("bouldertheater", "https://www.bouldertheater.com/events"),
    ("foxtheatre", "https://www.foxtheatre.com/events"),
    ("chautauqua", "https://www.chautauqua.com/events/"),
    ("etown", "https://www.etown.org/"),
    ("velvetelk", "https://www.velvetelklounge.com/"),
    ("rootsmusic", "https://www.rootsmusicproject.org/"),
    ("nissis", "https://www.nissis.com/"),
    ("soileddove", "https://tavernhg.com/soiled-dove/"),
    ("twomoons", "https://www.twomoonsmusichall.com/"),
    ("number38", "https://www.number38.com/"),
    ("lionslair", "https://www.lionslairco.com/"),
    ("clocktower", "https://www.clocktowercabaret.com/"),
    ("knew", "https://www.knewconscious.com/"),
    ("temple", "https://templedenver.com/"),
    ("redrocks", "https://www.redrocksonline.com/events/"),
    ("mission", "https://www.missionballroom.com/events"),
    ("bluebird", "https://www.bluebirdtheater.net/events"),
    ("ogden", "https://www.ogdentheatre.com/events"),
    ("gothic", "https://www.gothictheatre.com/events"),
    ("fiddlers", "https://www.fiddlersgreenamp.com/events"),
    ("marquis", "https://www.marquistheaterdenver.com/shows"),
    ("paramount", "https://www.paramountdenver.com/events"),
    ("arvada", "https://arvadacenter.org/music-and-dance"),
    ("lonetree", "https://www.lonetreeartscenter.org/"),
    ("newman", "https://newmancenterpresents.com/"),
    ("planetbluegrass", "https://bluegrass.com/wildflower"),
    ("caribou", "https://www.thecaribouroom.com/"),
    ("goldhill", "https://www.goldhillinn.com/"),
    ("rayback", "https://therayback.com/"),
    ("junkyard", "https://junkyardsocialclub.org/"),
    ("squire", "https://www.squirelounge.com/"),
    ("bovine", "https://www.bovinemetropolis.com/"),
    ("tooeys", "https://www.tooeysoffcolfax.com/"),
    ("dimestore", "https://www.levittdenver.org/events"),
]
