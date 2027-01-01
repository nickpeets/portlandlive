"""Bay Area: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "bayarea"
LABEL = "Bay Area"
TZ = "America/Los_Angeles"
BASE = "/bayarea"
REGION = "CA"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('940', '941', '943', '944', '945', '946', '947', '948', '949')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = [("Mountain View", "37.4267,-122.0808", 4), ("Saratoga", "37.2500,-122.0600", 4), ("Napa", "38.2975,-122.2869", 8),
             ("Petaluma", "38.2324,-122.6367", 8), ("Livermore", "37.6819,-121.7680", 8)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "37.7749,-122.4194"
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
    n2 = _re.sub(r"\s*[-,]\s*(Bay Area|CA|Bay Area,\s*CA)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# bayarea/captures/, and `python3 new_city.py readers bayarea` says which reader fits.
CAPTURE = [
    ("bottomofthehill", "https://www.bottomofthehill.com/calendar.html"),
    ("independent", "https://www.theindependentsf.com/calendar/"),
    ("gamh", "https://gamh.com/calendar/"),
    ("chapel", "https://thechapelsf.com/music/"),
    ("rickshaw", "https://rickshawstop.com/calendar/"),
    ("cafedunord", "https://cafedunord.com/calendar/"),
    ("brickmortar", "https://www.brickandmortarmusic.com/"),
    ("neckofthewoods", "https://www.neckofthewoodssf.com/calendar"),
    ("boomboom", "https://boomboomroom.com/"),
    ("dnalounge", "https://www.dnalounge.com/calendar/"),
    ("bimbos", "https://bimbos365club.com/shows/"),
    ("warfield", "https://www.thewarfieldtheatre.com/events"),
    ("regency", "https://www.theregencyballroom.com/events"),
    ("augusthall", "https://www.augusthallsf.com/shows/"),
    ("makeoutroom", "https://www.makeoutroom.com/events"),
    ("elrio", "https://www.elriosf.com/calendar"),
    ("knockout", "https://theknockoutsf.com/"),
    ("hotelutah", "https://www.hotelutah.com/calendar/"),
    ("lostchurch", "https://thelostchurch.org/san-francisco/"),
    ("biscuits", "https://www.biscuitsandblues.com/"),
    ("mrtipples", "https://mrtipplessf.com/"),
    ("keysjazz", "https://keysjazzbistro.com/"),
    ("dawnclub", "https://www.dawnclub.com/"),
    ("blackcat", "https://blackcatsf.com/"),
    ("sfjazz", "https://www.sfjazz.org/calendar/"),
    ("publicworks", "https://publicsf.com/"),
    ("midway", "https://themidwaysf.com/events/"),
    ("greatnorthern", "https://thegreatnorthernsf.com/"),
    ("monarch", "https://monarchsf.com/"),
    ("parkside", "https://www.theeparkside.com/"),
    ("kilowatt", "https://kilowattbar.com/events"),
    ("benders", "https://www.bendersbar.com/"),
    ("riptide", "https://www.riptidesf.com/"),
    ("plough", "https://theploughandstars.com/"),
    ("grayarea", "https://grayarea.org/events/"),
    ("castro", "https://thecastro.com/events/"),
    ("apeconcerts", "https://apeconcerts.com/calendar/"),
    ("palaceoffinearts", "https://palaceoffinearts.com/"),
    ("yoshis", "https://yoshis.com/events/calendar"),
    ("ivyroom", "https://www.ivyroom.com/events"),
    ("cornerstone", "https://cornerstoneberkeley.com/music-venue/cornerstone-events/"),
    ("uctheatre", "https://theuctheatre.org/events"),
    ("freight", "https://thefreight.org/shows/"),
    ("starryplough", "https://www.thestarryplough.com/"),
    ("ashkenaz", "https://www.ashkenaz.com/calendar"),
    ("gilman", "https://www.924gilman.org/"),
    ("backroom", "https://backroommusic.com/"),
    ("foxoakland", "https://thefoxoakland.com/calendar/"),
    ("paramountoakland", "https://www.paramountoakland.org/events"),
    ("greek", "https://thegreekberkeley.com/calendar/"),
    ("crybaby", "https://crybaby.live/"),
    ("storkclub", "https://theestorkclub.com/"),
    ("elis", "https://elismilehigh.com/"),
    ("newparish", "https://www.thenewparish.com/"),
    ("soundroom", "https://www.soundroom.org/"),
    ("calperformances", "https://calperformances.org/events/"),
    ("sweetwater", "https://sweetwatermusichall.com/events/"),
    ("hopmonknovato", "https://www.hopmonk.com/novato-calendar"),
    ("peris", "https://www.perisbar.com/"),
    ("ranchonicasio", "https://ranchonicasio.com/calendar/"),
    ("guild", "https://www.guildtheatre.com/"),
    ("clubfox", "https://clubfoxrwc.com/"),
    ("bach", "https://bachddsoc.org/"),
    ("winters", "https://www.winterstavern.com/"),
    ("stanfordlive", "https://live.stanford.edu/events"),
    ("lesher", "https://www.lesherartscenter.org/"),
    ("bankhead", "https://livermorearts.org/events/"),
    ("cobbs", "https://www.cobbscomedy.com/shows"),
    ("punchline", "https://www.punchlinecomedyclub.com/shows"),
    ("cheaper", "https://www.cttcomedy.com/"),
    ("function", "https://www.thefunctionsf.com/"),
    ("alamedacomedy", "https://www.alamedacomedy.com/"),
    ("tommyts", "https://www.tommyts.com/"),
    ("bats", "https://www.improv.org/"),
    ("endgames", "https://www.endgamesimprov.com/"),
    ("donttellsf", "https://www.donttellcomedy.com/cities/san-francisco/"),
    ("comedyoakland", "https://www.comedyoakland.com/"),
    ("alloutcomedy", "https://www.alloutcomedy.com/"),
    ("hellafunny", "https://hellafunny.com/"),
    ("roosterfeathers", "https://www.roostertfeathers.com/"),
]
