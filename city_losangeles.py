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
    ("troubadour", "https://troubadour.com/calendar/"), ("el-rey", "https://www.theelrey.com/events"), ("fonda", "https://www.fondatheatre.com/events"),
    ("roxy", "https://www.theroxy.com/events"), ("shrine", "https://www.shrineauditorium.com/events"), ("novo", "https://www.thenovodtla.com/events"),
    ("greek", "https://www.lagreektheatre.com/events"), ("peacock", "https://www.peacocktheater.com/events"), ("crypto", "https://www.cryptoarena.com/events"),
    ("whisky", "https://whiskyagogo.com/calendar/"), ("viper-room", "https://www.viperroom.com/"), ("lodge-room", "https://www.lodgeroomhlp.com/"),
    ("zebulon", "https://zebulon.la/"), ("permanent-records", "https://www.permanentrecordsla.com/"), ("gold-diggers", "https://gold-diggers.com/"),
    ("teragram", "https://www.teragramballroom.com/"), ("moroccan", "https://www.themoroccan.com/"), ("echo", "https://www.theecho.com/"),
    ("regent", "https://www.theregenttheater.com/"), ("bellwether", "https://www.thebellwetherla.com/"), ("catch-one", "https://www.catch.one/"),
    ("baked-potato", "https://www.thebakedpotato.com/"), ("sam-first", "https://www.samfirstbar.com/"), ("catalina", "https://www.catalinajazzclub.com/"),
    ("vibrato", "https://www.vibratogrilljazz.com/"), ("world-stage", "https://www.theworldstage.org/"), ("silverlake-lounge", "https://www.thesilverlakelounge.com/"),
    ("redwood", "https://www.theredwoodbar.com/"), ("harvard-stone", "https://harvardandstone.com/"), ("el-cid", "https://www.elcidsunset.com/"),
    ("resident", "https://www.residentdtla.com/"), ("2220", "https://2220arts.org/"), ("paramount", "https://www.paramountla.com/"),
    ("1720", "https://www.1720.la/"), ("genghis-cohen", "https://www.genghiscohen.com/"), ("largo", "https://largo-la.com/"),
    ("mccabes", "https://www.mccabes.com/"), ("harvelles", "https://santamonica.harvelles.com/"), ("mint", "https://www.themintla.com/"),
    ("sid-the-cat", "https://www.sidthecat.com/"), ("scribble", "https://www.scribble.la/"), ("airliner", "https://www.theairlinerla.com/"),
    ("united-theater", "https://www.unitedtheater.com/"), ("orpheum", "https://www.laorpheum.com/events"), ("vermont", "https://www.vermonthollywood.com/"),
    ("avalon", "https://avalonhollywood.com/"), ("ford", "https://www.theford.com/events"), ("hollywood-bowl", "https://www.hollywoodbowl.com/events/performances"),
    ("hollywood-forever", "https://hollywoodforever.com/events/"), ("alex-theatre", "https://www.alextheatre.org/events"), ("broad-stage", "https://broadstage.org/"),
    ("goldfish", "https://www.thegoldfishla.com/"), ("bourbon-room", "https://www.bourbonroomhollywood.com/"), ("molly-malones", "https://www.mollymalonesla.com/"),
    ("federal-bar", "https://www.thefederalbar.com/"), ("maui-sugar-mill", "https://www.mauisugarmillsaloon.com/"), ("pico-union", "https://www.picounion.org/"),
    ("levitt", "https://levittlosangeles.org/"), ("alexs-bar", "https://www.alexsbar.com/"), ("old-towne-pub", "https://www.theoldtownepub.com/"),
    # comedy
    ("comedy-store", "https://thecomedystore.com/calendar"), ("laugh-factory", "https://www.laughfactory.com/hollywood"), ("hollywood-improv", "https://improv.com/hollywood/calendar/"),
    ("dynasty-typewriter", "https://www.dynastytypewriter.com/"), ("elysian", "https://www.elysiantheater.com/"), ("lyric-hyperion", "https://www.lyrichyperion.com/"),
    ("ucb", "https://ucbcomedy.com/shows/los-angeles/"), ("groundlings", "https://www.groundlings.com/shows"), ("flappers", "https://www.flapperscomedy.com/"),
    ("haha", "https://www.hahacomedyclub.com/"), ("ice-house", "https://icehousecomedy.com/"), ("comedy-chateau", "https://www.thecomedychateau.com/"),
    ("westside", "https://www.westsidecomedy.com/"), ("crow", "https://www.crowcomedy.com/"), ("pack-theater", "https://www.packtheater.com/"),
    ("baby-battista", "https://www.babybattista.com/"),
]
