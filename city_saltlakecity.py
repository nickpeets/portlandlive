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
    ("sands-utah", "https://www.sartainandsaunders.com/"),
    ("kilby", "https://www.kilbycourt.com/"),
    ("urbanlounge", "https://www.theurbanloungeslc.com/"),
    ("metro", "https://www.metromusichall.com/"),
    ("soundwell", "https://www.soundwellslc.com/"),
    ("sandspresents", "https://sandspresents.com/"),
    ("stateroom", "https://thestateroompresents.com/"),
    ("stateroom-room", "https://thestateroompresents.com/the-state-room"),
    ("commonwealth", "https://thestateroompresents.com/the-commonwealth-room"),
    ("depot", "https://www.depotslc.com/shows"),
    ("complex", "https://www.thecomplexslc.com/"),
    ("complex-events", "https://www.thecomplexslc.com/events"),
    ("union", "https://www.theunioneventcenter.com/"),
    ("granary", "https://www.granarylive.com/"),
    ("aceshigh", "https://www.aceshighsaloon.com/"),
    ("aceshigh-events", "https://www.aceshighsaloon.com/events"),
    ("hogwallow", "https://www.thehogwallow.com/"),
    ("hogwallow-music", "https://www.thehogwallow.com/music"),
    ("barnamedsue", "https://www.abarnamedsue.com/events"),
    ("dlc", "https://www.quartersslc.com/the-dlc"),
    ("quarters", "https://www.quartersslc.com/"),
    ("royal", "https://www.theroyalslc.com/"),
    ("royal-events", "http://www.theroyalslc.com/upcoming-events.html"),
    ("tailgate", "https://www.tailgatetavernslc.com/"),
    ("lakeeffect", "https://lakeeffectslc.com/calendar/"),
    ("greenpig", "https://thegreenpigpub.com/events/"),
    ("piperdown", "https://www.piperdownpub.com/"),
    ("piperdown-events", "https://www.piperdownpub.com/events"),
    ("gracies", "https://www.graciesslc.com/"),
    ("gracies-events", "https://www.graciesslc.com/events"),
    ("midway", "https://www.themidwaybar.com/events"),
    ("keysonmain", "https://saltlakecity.keysonmain.com/calendar/"),
    ("tavernacle", "https://www.tavernacle.com/"),
    ("twist", "https://twistslc.com/events/list/"),
    ("pearl", "https://thepearlonmain.com/"),
    ("pearl-calendar", "https://thepearlonmain.com/pearl-calendar/"),
    ("twilite", "https://www.twilitelounge.com/"),
    ("icehaus", "https://icehausbar.com/"),
    ("icehaus-events", "https://icehausbar.com/events"),
    ("leatherheads", "https://www.leatherheadssportsbar.com/"),
    ("barbarycoast", "https://www.barbarycoastsaloon.com/"),
    ("liquidjoes", "https://www.liquidjoes.net/"),
    ("westerner", "https://www.westernerslc.com/"),
    ("westerner2", "https://www.thewesternerslc.com/"),
    ("skyslc", "https://www.skyslc.com/"),
    ("intlbar", "https://www.internationalbarslc.com/"),
    ("intlbar2", "https://www.theinternationalslc.com/"),
    ("clubverse", "https://www.clubverse.org/"),
    ("handlebar", "https://www.handlebarslc.com/"),
    ("hopkins", "https://www.hopkinsbrewingcompany.com/"),
    ("hopkins-events", "https://www.hopkinsbrewingcompany.com/events"),
    ("barx", "https://www.barxslc.com/"),
    ("whykiki", "https://www.whykikislc.com/"),
    ("alibi", "https://www.alibislc.com/"),
    ("sayonara", "https://www.sayonaraslc.com/"),
    ("shades", "https://www.shadesbrewing.beer/"),
    ("blacklung", "https://www.blacklungsociety.com/"),
    ("diabolical", "https://www.diabolicalrecords.com/"),
    ("beehive", "https://www.slcbeehive.com/"),
    ("excellence", "https://www.excellenceconcerts.org/"),
    ("gallivan", "https://www.thegallivancenter.com/"),
    ("redbutte", "https://redbuttegarden.org/concerts/"),
    ("redbutte2", "https://www.redbuttegarden.org/outdoor-concert-series/"),
    ("kingsbury", "https://utahpresents.org/"),
    ("utahpresents", "https://utahpresents.org/events/"),
    ("utahsymphony", "https://utahsymphony.org/"),
    ("saltlakearts", "https://saltlakecountyarts.org/"),
    ("arttix", "https://arttix.org/"),
    ("eccles", "https://saltlakecountyarts.org/events/"),
    ("sandyamp", "https://www.sandyamp.com/"),
    ("draperamp", "https://draperamphitheater.com/"),
    ("maverik", "https://www.maverikcenter.com/events"),
    ("saltair", "https://www.thesaltair.com/"),
    ("jazzslc", "https://www.jazzslc.com/"),
    ("wiseguys", "https://www.wiseguyscomedy.com/utah"),
    ("wiseguys-slc", "https://www.wiseguyscomedy.com/utah/salt-lake-city/the-showroom"),
    ("wiseguys-cabaret", "https://www.wiseguyscomedy.com/utah/salt-lake-city/the-cabaret"),
    ("wiseguys-wj", "https://www.wiseguyscomedy.com/utah/west-jordan"),
    ("wiseguys-openmic", "https://www.wiseguyscomedy.com/open-mic"),
    ("se-downtown", "https://downtown-slc-wiseguyscomedy-com.seatengine.com/events"),
    ("se-jordan", "https://jordanlanding-wiseguyscomedy-com.seatengine.com/events"),
    ("se-ogden", "https://historicogden-wiseguyscomedy-com.seatengine.com/events"),
    ("crowdsourced", "https://www.crowdwork.com/v/crowdsourced/shows"),
    ("crowdsourced-site", "https://www.crowdsourcedcomedy.com/"),
    ("quickwits", "https://www.qwcomedy.com/"),
    ("drybar", "https://www.drybarcomedy.com/"),
    ("drybar-live", "https://www.drybarcomedy.com/live"),
    ("improvbroadway", "https://www.improvbroadway.com/"),
    ("velour", "https://velourlive.com/"),
    ("velour-shows", "http://velourlive.com/pages/shows.php"),
    ("egyptian", "https://parkcityshows.com/"),
    ("marquis", "https://www.themarquispc.com/"),
    ("thecabin", "https://www.thecabinparkcity.com/"),
    ("spur", "https://www.thespurbarandgrill.com/"),
    ("dejoria", "https://www.dejoriacenter.com/"),
    ("yeshell", "https://theyeshell.com/"),
    ("ogdentheatre", "https://www.ogdenamphitheater.com/"),
    ("lighthouse", "https://lighthouseogden.com/"),
    ("slackwater", "https://slackwaterpizzeria.com/events/"),
    ("club90", "https://www.club90slc.com/"),
    ("gatewayroom", "https://www.atthegateway.com/events"),
    ("lucky13", "https://www.soundandfogslc.com/"),
]
