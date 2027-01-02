"""Salt Lake City: the city file for build_city.py (private build, started 2027-01-02 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "saltlakecity"
LABEL = "Salt Lake City"
TZ = "America/Denver"
BASE = "/saltlakecity"
REGION = "UT"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('840', '841', '844')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = [("Park City", "40.6461,-111.4980", 9), ("Ogden", "41.2230,-111.9738", 9), ("Provo", "40.2638,-111.6785", 10)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "40.7608,-111.8910"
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
    n2 = _re.sub(r"\s*[-,]\s*(Salt Lake City|UT|Salt Lake City,\s*UT)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# saltlakecity/captures/, and `python3 new_city.py readers saltlakecity` says which reader fits.
CAPTURE = [
    ("kilby", "https://www.kilbycourt.com/", "browser"),
    ("urbanlounge", "https://www.theurbanloungeslc.com/", "browser"),
    ("metro", "https://www.metromusichall.com/", "browser"),
    ("bluegenes", "https://www.bluegenesslc.com/", "browser"),
    ("tix-intl", "https://www.24tix.com/venue/2wyc2qkxdneinjqaxfl2agbnjm"),
    ("tix-dlc", "https://www.24tix.com/venue/daemnhnduracjklhmlzcfoqtgq"),
    ("dlc-calendar", "https://www.quartersslc.com/calendar"),
    ("soundwell-events", "https://www.soundwellslc.com/events/"),
    ("sky-events", "https://skyslc.com/events/"),
    ("stateroom-full", "https://thestateroompresents.com/full-calendar"),
    ("hopkins-music", "https://www.hopkinsbrewingcompany.com/music-events/"),
    ("liquidjoes-events", "https://www.liquidjoes.net/upcoming-events"),
    ("westerner-tribe", "https://westernerslc.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("aceshigh-tribe", "https://aceshighsaloon.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("pearl-tribe", "https://thepearlonmain.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("handlebar-music", "https://www.handlebarslc.com/live-music-new"),
    ("handlebar-up", "https://www.handlebarslc.com/upcoming-events"),
    ("icehaus-api", "https://www.spothopperapp.com/api/spots/287705/events"),
    ("piperdown-api", "https://www.spothopperapp.com/api/spots/73206/events"),
    ("sayonara-api", "https://www.spothopperapp.com/api/spots/136521/events"),
    ("sayonara-events", "https://www.sayonaraslc.com/salt-lake-city-sayonara-events"),
    ("barnamedsue-json", "https://www.abarnamedsue.com/events?format=json"),
    ("cabin-events", "https://www.thecabinparkcity.com/events?format=json"),
    ("spur-cal", "https://www.thespurbarandgrill.com/park-city-live-music-calendar?format=json"),
    ("lakeeffect-up", "https://lakeeffectslc.com/upcoming-events"),
    ("tavernacle-sched", "https://www.tavernacle.com/schedule"),
    ("tailgate-live", "https://www.tailgatetavernslc.com/music/live/"),
    ("tailgate-events", "https://www.tailgatetavernslc.com/events/"),
    ("velour-shows", "https://velourlive.com/shows"),
    ("egyptian-up", "https://parkcityshows.com/shows-ticketing/upcoming-shows/events"),
    ("marquis-events", "https://www.themarquispc.com/events/"),
    ("yeshell-cal", "https://theyeshell.com/live-music/"),
    ("yeshell-events", "https://theyeshell.com/events/"),
    ("wiseguys-calendar", "https://www.wiseguyscomedy.com/utah/calendar"),
    ("wiseguys-rickles", "https://www.wiseguyscomedy.com/utah/salt-lake-city/the-rickles-room"),
    ("wiseguys-ogden", "https://www.wiseguyscomedy.com/utah/ogden/historic-ogden"),
    ("quickwits-shows", "https://www.qwcomedy.com/shows"),
    ("improvbroadway-events", "https://www.improvbroadway.com/"),
    ("laughingstock", "https://www.theobt.org/laughing-stock"),
    ("comedybox", "https://www.comedyboxutah.com/"),
    ("livecomedyutah", "https://livecomedyutah.com/", "plain-only"),
    ("crowdsourced", "https://www.crowdwork.com/v/crowdsourced/shows", "browser"),
    ("crowd-api", "https://crowdwork.com/api/v2/crowdsourced/shows"),
    ("kingsbury-all", "https://utahpresents.org/events/all-upcoming-events"),
    ("eccles-p2", "https://saltlakecountyarts.org/events/?paged=2"),
    ("liveeccles", "https://www.live-at-the-eccles.com/events"),
    ("symphony-cal", "https://utahsymphony.org/calendar/"),
    ("redbutte-amp", "https://redbuttegarden.org/outdoor-concert-series/"),
    ("gallivan", "https://www.slc.gov/gallivan/"),
    ("gallivan2", "https://thegallivancenter.com/events/"),
    ("granaryopen", "https://granarylive.com/events"),
    ("whykiki", "https://www.whykikibar.com/"),
    ("clubhouse", "https://www.clubhouseslc.com/"),
    ("clubhouse-events", "https://www.clubhouseslc.com/events"),
    ("masonic", "https://www.saltlakemasonictemple.org/"),
    ("scera", "https://scera.org/events/"),
    ("sandyamp-events", "https://www.sandyamp.com/events"),
    ("murraytheater", "https://murray.utah.gov/2192/Murray-Theater"),
    ("showpass-murray", "https://www.showpass.com/o/murray-theater/"),
    ("dejoria", "https://dejoriacenter.com/events/"),
    ("ogdenamp", "https://www.ogdencity.com/1379/Ogden-Twilight"),
    ("peerys", "https://www.ogdenpet.com/"),
    ("lighthouse", "https://lighthouseogden.com/the-entertainment"),
    ("alleged", "https://www.alleged.com/"),
    ("funkdive", "https://www.funkndive.com/"),
    ("club90", "https://www.club90slc.com/", "browser"),
    ("leatherheads", "https://www.leatherheadsbar.com/"),
    ("twist", "https://twistslc.com/"),
    ("greenpig", "https://thegreenpigpub.com/"),
    ("midway", "https://www.themidwaybar.com/"),
    ("blacklung", "https://www.blacklungsociety.com/events"),
    ("graywhale", "https://graywhaleslc.com/"),
    ("drift", "https://www.driftloungeslc.com/"),
    ("gracies-music", "https://www.graciesslc.com/livemusic"),
    ("rosewagner", "https://saltlakecountyarts.org/events/?paged=3"),
    ("jazzslc", "https://jazzslc.com/"),
    ("imaslc", "https://www.iamaslc.org/"),
    ("intermountain", "https://www.intermountainacoustic.org/"),
    ("folkcity", "https://www.utahbluegrass.org/"),
    ("thirstysq", "https://www.solitudemountain.com/things-to-do/events-and-activities"),
    ("snowbird", "https://www.snowbird.com/events/"),
    ("deervalley", "https://www.deervalley.com/things-to-do/events"),
]
