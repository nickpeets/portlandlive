"""Denver: the city file for build_city.py (private build, started 2026-12-31 by new_city.py).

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
VIVID_ZIPS = ('800', '801', '802')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
CENTER = "39.7392,-104.9903"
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
    ("cervantes", "https://www.cervantesmasterpiece.com/"), ("larimer", "https://larimerlounge.com/"), ("dazzle", "https://www.dazzledenver.com/"),
    ("comedyworks", "https://www.comedyworks.com/"), ("herbs", "https://www.herbsbar.com/"), ("skylark", "https://www.skylarklounge.com/"),
    ("lostlake", "https://lost-lake.com/"), ("mercury", "https://www.mercurycafe.com/"),
]
