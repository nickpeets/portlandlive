"""Vancouver BC: the city file for build_city.py (private build, started 2027-01-02 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

KEY = "vancouverbc"
LABEL = "Vancouver BC"
TZ = "America/Vancouver"
BASE = "/vancouverbc"
REGION = "BC"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('V3', 'V4', 'V5', 'V6', 'V7')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = set()          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = []          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = []              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = set()          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "49.2812,-123.1187"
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
    n2 = _re.sub(r"\s*[-,]\s*(Vancouver BC|BC|Vancouver BC,\s*BC)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    c = (city or "").strip()
    return ZIP_HOODS.get((postal or "")[:5], LABEL) if c.lower() in (LABEL.lower(), "") else c


SOURCES = [
]

# Rooms to look at: ("short-name", "their calendar page"[, "browser"]). The build saves a copy of each to
# vancouverbc/captures/, and `python3 new_city.py readers vancouverbc` says which reader fits.
CAPTURE = [
    ("commodore", "https://www.commodoreballroom.com/shows"),
    ("vogue", "https://voguetheatre.com/events/"),
    ("vogue2", "https://www.voguetheatre.com/"),
    ("rickshaw", "https://rickshawtheatre.com/"),
    ("rickshaw-shows", "https://rickshawtheatre.com/shows/"),
    ("fox", "https://www.foxcabaret.com/monthly-calendar-list"),
    ("fox-home", "https://www.foxcabaret.com/"),
    ("biltmore", "https://www.biltmorecabaret.com/"),
    ("biltmore-ev", "https://www.biltmorecabaret.com/event/"),
    ("pearl", "https://thepearlvancouver.com/"),
    ("pearl-all", "https://thepearlvancouver.com/all-events/"),
    ("cobalt", "https://www.cobaltcabaret.com/"),
    ("cobalt2", "https://www.thecobalt.ca/"),
    ("hollywood", "https://www.hollywoodtheatre.ca/events"),
    ("hollywood2", "https://hollywoodtheatre.ca/"),
    ("rio", "https://riotheatre.ca/calendar/"),
    ("fortune", "https://www.fortunesoundclub.com/"),
    ("fortune-ev", "https://www.fortunesoundclub.com/events"),
    ("celebrities", "https://www.celebritiesnightclub.com/events"),
    ("village", "https://www.villagestudios.ca/"),
    ("guilt", "https://www.guiltandcompany.com/"),
    ("guilt-cal", "https://www.guiltandcompany.com/live-shows/"),
    ("frankies", "https://www.frankiesjazzclub.ca/"),
    ("frankies-cj", "https://www.coastaljazz.ca/venue/frankies-jazz-club/"),
    ("coastal", "https://www.coastaljazz.ca/wp-json/tribe/events/v1/events?per_page=50"),
    ("roxy", "https://www.roxyvan.com/"),
    ("roxy2", "https://theroxy.ca/"),
    ("wise", "https://wisehall.ca/events/"),
    ("wise-home", "https://www.wisehall.ca/"),
    ("redgate", "https://redgate.at.org/"),
    ("redgate2", "https://redgate.tv/"),
    ("second", "https://www.waterstreetcafe.ca/2nd-floor-gastown"),
    ("second2", "https://www.2ndfloorgastown.com/"),
    ("tyrant", "https://www.tyrantstudios.com/"),
    ("tyrant-ev", "https://www.tyrantstudios.com/events"),
    ("heatley", "https://heatley.ca/"),
    ("heatley-mu", "https://www.theheatley.ca/"),
    ("rogue", "https://www.roguefolk.bc.ca/concerts/"),
    ("rogue2", "https://roguefolk.bc.ca/"),
    ("ironworks", "https://www.theironworks.ca/performance-room"),
    ("paintedship", "https://www.thepaintedship.ca/"),
    ("motn", "https://themotn.com/"),
    ("motn-ev", "https://themotn.com/events"),
    ("lanalous", "https://www.lanalous.com/"),
    ("greenauto", "https://www.greenauto.ca/"),
    ("bullys", "https://www.bullysstudios.com/"),
    ("bullys2", "https://www.bullysstudios.ca/"),
    ("waldorf", "https://www.atthewaldorf.com/"),
    ("waldorf2", "https://www.waldorfhotel.com/"),
    ("princeton", "https://www.princetonpub.com/"),
    ("princeton2", "https://theprincetonpub.com/"),
    ("patspub", "https://www.patspub.ca/"),
    ("corkys", "https://www.corkysirishpub.com/"),
    ("astoria", "https://www.astoriapub.ca/"),
    ("pub340", "https://www.pub340.ca/"),
    ("portside", "https://theportsidepub.com/"),
    ("american", "https://www.theamericanvancouver.com/"),
    ("american2", "https://americanvancouver.com/"),
    ("key", "https://www.thekeyvancouver.com/"),
    ("harbour", "https://www.harbourconventioncentre.com/"),
    ("harbour2", "https://www.hec.events/"),
    ("beaumont", "https://www.thebeaumontstudios.com/"),
    ("beaumont2", "https://thebeaumontstudios.com/events/"),
    ("bluelight", "https://www.bluelightstudio.ca/"),
    ("paintedlady", "https://www.paintedladyrecords.com/"),
    ("hargrove", "https://www.thehargrove.ca/"),
    ("northcountry", "https://www.northcountryclub.ca/"),
    ("backstage", "https://www.thebackstagelounge.com/"),
    ("backstage2", "https://backstagelounge.com/"),
    ("keefer", "https://www.thekeeferbar.com/"),
    ("anza", "https://www.anzaclub.org/"),
    ("anza-ev", "https://www.anzaclub.org/events"),
    ("cultch", "https://thecultch.com/whats-on/"),
    ("chan", "https://chancentre.com/events/"),
    ("chan2", "https://chancentre.com/whats-on/"),
    ("vso", "https://www.vancouversymphony.ca/concerts/"),
    ("civic", "https://vancouvercivictheatres.com/events/"),
    ("pne", "https://www.pne.ca/events/"),
    ("arch", "https://www.freedommobilearch.ca/"),
    ("rogers", "https://rogersarena.com/events/"),
    ("bcplace", "https://www.bcplace.com/events"),
    ("thunderbird", "https://thunderbirdarena.ubc.ca/"),
    ("malkin", "https://malkinbowl.com/"),
    ("riverrock", "https://www.riverrock.com/entertainment"),
    ("gccv", "https://casinos.greatcanadian.com/vancouver/shows/"),
    ("gccv2", "https://www.greatcanadiancasinovancouver.com/entertainment"),
    ("bell", "https://www.bellperformingartscentre.com/events"),
    ("centennial", "https://www.nvrc.ca/centennial-theatre/whats-on"),
    ("capilano", "https://www.capilanou.ca/centre/"),
    ("kaymeek", "https://www.kaymeek.com/whats-on"),
    ("massey", "https://masseytheatre.com/events/"),
    ("massey2", "https://www.masseytheatre.com/"),
    ("anvil", "https://anvilcentre.ca/whats-on/"),
    ("anvil-t", "https://www.anviltheatre.ca/"),
    ("columbia", "https://thecolumbia.ca/"),
    ("evergreen", "https://evergreenculturalcentre.ca/whats-on/"),
    ("inlet", "https://www.portmoody.ca/en/arts-and-events/inlet-theatre.aspx"),
    ("shadbolt", "https://www.burnaby.ca/recreation-and-arts/arts-and-culture-facilities/shadbolt-centre-for-the-arts"),
    ("shadbolt2", "https://tickets.shadboltcentre.com/"),
    ("admiral", "https://www.admiralburnaby.com/"),
    ("bluefrog", "https://www.bluefrogstudios.ca/"),
    ("bluefrog-ev", "https://www.bluefrogstudios.ca/events"),
    ("bluefrog-tix", "https://tickets.bluefrogstudios.ca/"),
    ("bez", "https://bezartshub.com/"),
    ("bez-ev", "https://bezartshub.com/events/"),
    ("actarts", "https://theactmapleridge.org/shows"),
    ("gateway", "https://www.gatewaytheatre.com/whats-on"),
    ("northvanjazz", "https://jazzvancouver.com/"),
    ("infidels", "https://www.theinfidelsjazz.ca/"),
    ("infidels2", "https://www.theinfidelsjazz.com/"),
    ("cellar", "https://www.cellarlive.com/"),
    ("cmc", "https://cmccanada.org/event/"),
    ("newmusic", "https://newmusic.org/events/"),
    ("nowsociety", "https://nowsociety.org/events/"),
    ("westernfront", "https://westernfront.ca/events/"),
    ("christchurch", "https://thecathedral.ca/concerts"),
    ("bluesociety", "https://www.whiterockblues.com/"),
    ("houseofcomedy", "https://bc.houseofcomedy.net/"),
    ("houseofcomedy2", "https://bctickets.houseofcomedy.net/"),
    ("houseofcomedy3", "https://bc.houseofcomedy.net/shows"),
    ("yukyuks", "https://www.yukyuks.com/vancouver"),
    ("comicstrip", "https://thecomicstrip.ca/"),
    ("lmg", "https://littlemountaingallery.ca/schedule/"),
    ("improv", "https://theimprovcentre.ca/"),
    ("improv-sh", "https://theimprovcentre.ca/shows/"),
    ("comedydept", "https://www.thecomedydepartment.com/"),
    ("comedydept-sh", "https://www.thecomedydepartment.com/shows"),
    ("showcellar", "https://www.theshowcellar.com/"),
    ("afterdark", "https://comedyafterdark.ca/"),
    ("chillpill", "https://www.chillpillcomedy.com/"),
    ("jokers", "https://www.jokerscanada.com/"),
    ("tightrope", "https://www.tightropetheatre.com/"),
    ("chinacloud", "https://www.chinacloud.ca/"),
    ("heroeswelcome", "https://heroswelcome.ca/"),
    ("jfl", "https://jflvancouver.com/"),
    ("performanceworks", "https://www.performanceworks.ca/"),
    ("granville", "https://granvilleisland.com/events"),
    ("revue", "https://www.artsclub.com/"),
    ("firehall", "https://firehallartscentre.ca/shows/"),
    ("parker", "https://www.parkerstreetstudios.com/"),
    ("industrial", "https://www.industrial236.com/"),
    ("guiltyrevel", "https://www.revelroom.ca/"),
    ("yaletownbrew", "https://www.mjg.ca/yaletown/"),
    ("lbvenue", "https://lidopub.ca/"),
    ("lido", "https://www.thelido.ca/"),
    ("pianobar", "https://www.pianoprojectvancouver.com/"),
    ("amber", "https://ra.co/clubs/267226"),
    ("mrpresents", "https://www.mrgconcerts.com/"),
    ("mrg-live", "https://mrglive.com/calendar/"),
    ("timbre", "https://www.timbreconcerts.com/"),
    ("timbre-ev", "https://timbreconcerts.com/events"),
    ("livenation", "https://www.livenation.com/venue/KovZpZAE6AJA/commodore-ballroom-events"),
    ("modo", "https://www.modo-live.com/"),
    ("modo2", "https://www.modo-live.com/calendar"),
    ("blueprint", "https://blueprintlive.com/"),
    ("invisibleorange", "https://invisibleorange.com/"),
    ("thisisblueprint", "https://thisisblueprint.com/events"),
    ("straight", "https://www.straight.com/listings/music"),
    ("lowermainland", "https://www.vancouverpunkshows.com/"),
    ("nsnbrewery", "https://www.taphouseguildford.com/"),
    ("donegals", "https://donegals.pub/"),
    ("westbeach", "https://www.westbeachbarandgrill.com/"),
    ("cloverdale", "https://surreycivictheatres.ca/shows/"),
    ("clarke", "https://www.clarketheatre.ca/"),
    ("abbey", "https://www.abbeyartscentre.com/"),
    ("tradex", "https://www.tradex.ca/"),
    ("abbycentre", "https://www.abbotsfordcentre.ca/events"),
    ("chwk", "https://www.chilliwackculturalcentre.ca/events"),
    ("brackendale", "https://brackendaleartgallery.com/"),
    ("tricksters", "https://www.trickstershideout.com/"),
    ("squamish", "https://www.thesquamishartscouncil.com/"),
    ("deerlake", "https://www.burnabybluesfestival.com/"),
    ("folkfest", "https://thefestival.bc.ca/"),
    ("mural", "https://vanmuralfest.ca/"),
    ("skookum", "https://skookumfestival.com/"),
]
