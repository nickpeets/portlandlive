"""Bay Area: the city file for build_city.py (private build, started 2027-01-01 by new_city.py).

Ticketmaster's shows within RADIUS miles come in by themselves. Rooms with their own calendar need a line in
SOURCES; readers.py has a ready reader for the common systems. See city_austin.py for a finished city.
"""
import re as _re
import readers

# One site for San Francisco, Oakland, Berkeley, Marin and the Peninsula. San Jose is its own big city (Nick, Dec 31 2026: Further Out
# is "never another big city"), so its rooms stay out unless Nick says otherwise.
KEY = "bayarea"
LABEL = "Bay Area"
TZ = "America/Los_Angeles"
BASE = "/bayarea"
REGION = "CA"
LISTED = False              # new_city.py open turns this on
VIVID_ZIPS = ('940', '941', '943', '944', '945', '946', '947', '948', '949')   # resale links: ticket catalog rows in these ZIP areas
VIVID_ALIASES = {}          # the catalog's spelling -> ours, from the build log's "Vivid venues we don't carry"
PICK_ROOMS = {"The Fillmore", "The Warfield", "The Masonic", "The Regency Ballroom", "Great American Music Hall", "The Independent", "August Hall",
              "Bill Graham Civic Auditorium", "Chase Center", "The Castro Theatre", "Fox Theater Oakland", "Paramount Theatre Oakland", "Greek Theatre Berkeley",
              "The UC Theatre", "SFJAZZ Center", "The Chapel", "Oakland Arena"}          # the big rooms, for Nick's Picks
TONIGHT_ROOMS = [
    ["Chase Center", "Oakland Arena", "Bill Graham Civic Auditorium", "Greek Theatre Berkeley", "Fox Theater Oakland", "Paramount Theatre Oakland", "The Masonic"],
    ["The Fillmore", "The Warfield", "The Regency Ballroom", "The Castro Theatre", "The UC Theatre", "August Hall"],
    ["Great American Music Hall", "The Independent", "The Chapel", "SFJAZZ Center", "Bimbo's 365 Club", "Yoshi's", "Cornerstone", "The Guild Theatre"],
    ["Rickshaw Stop", "Cafe du Nord", "Brick & Mortar Music Hall", "Freight & Salvage", "Sweetwater Music Hall", "Ivy Room", "Thee Stork Club", "Kilowatt", "Make-Out Room"],
]
TONIGHT_COLORS = ((196, 71, 42), (10, 44, 79))   # a Golden Gate orange ticket on deep blue
TONIGHT_ACCENT = (255, 211, 107)
#          # the daily TONIGHT post: four lists of rooms, biggest first (see city_austin.py)
FAR_AREAS = [("Napa", "38.2975,-122.2869", 8), ("Petaluma", "38.2324,-122.6367", 8), ("Livermore", "37.6819,-121.7680", 8)]              # Further Out: (town, "lat,lon", miles), its own suburbs and nearby spots, never another big city (see city_seattle.py)
FAR_ROOMS = {"Uptown Theatre Napa", "Napa Music Hall", "Bankhead Theater", "Mystic Theatre", "Napa Valley Expo"}          # ...and the rooms there; the build log lists the ones we don't carry
FAR_NEAR = set()           # small rooms 20+ miles out that are already in the feed
CENTER = "37.7749,-122.4194"
RADIUS = 35                 # Menlo Park, Mountain View and Concord; stops short of San Jose
MIN_SHOWS = 100             # the feed alarm's floor: raise to about half a normal night once the rooms are in

# name -> (neighborhood, address, home page)
VENUES = {
    "The Fillmore": ("Fillmore", "1805 Geary Blvd, San Francisco, CA 94115", "https://www.thefillmore.com/"),
    "The Warfield": ("Mid-Market", "982 Market St, San Francisco, CA 94102", "https://www.thewarfieldtheatre.com/"),
    "The Masonic": ("Nob Hill", "1111 California St, San Francisco, CA 94108", "https://www.sfmasonic.com/"),
    "The Regency Ballroom": ("Polk Gulch", "1300 Van Ness Ave, San Francisco, CA 94109", "https://www.theregencyballroom.com/"),
    "Great American Music Hall": ("Tenderloin", "859 O'Farrell St, San Francisco, CA 94109", "https://gamh.com/"),
    "The Independent": ("NoPa", "628 Divisadero St, San Francisco, CA 94117", "https://www.theindependentsf.com/"),
    "August Hall": ("Union Square", "420 Mason St, San Francisco, CA 94102", "https://www.augusthallsf.com/"),
    "Bimbo's 365 Club": ("North Beach", "1025 Columbus Ave, San Francisco, CA 94133", "https://bimbos365club.com/"),
    "Bill Graham Civic Auditorium": ("Civic Center", "99 Grove St, San Francisco, CA 94102", "https://billgrahamcivic.com/"),
    "Chase Center": ("Mission Bay", "1 Warriors Way, San Francisco, CA 94158", "https://chasecenter.com/"),
    "The Castro Theatre": ("Castro", "429 Castro St, San Francisco, CA 94114", "https://thecastro.com/"),
    "Palace of Fine Arts": ("Marina", "3601 Lyon St, San Francisco, CA 94123", "https://palaceoffinearts.com/"),
    "SFJAZZ Center": ("Hayes Valley", "201 Franklin St, San Francisco, CA 94102", "https://www.sfjazz.org/"),
    "Rickshaw Stop": ("Hayes Valley", "155 Fell St, San Francisco, CA 94102", "https://rickshawstop.com/"),
    "Cafe du Nord": ("Castro", "2174 Market St, San Francisco, CA 94114", "https://cafedunord.com/"),
    "Swedish American Hall": ("Castro", "2174 Market St, San Francisco, CA 94114", "https://cafedunord.com/"),
    "The Chapel": ("Mission", "777 Valencia St, San Francisco, CA 94110", "https://thechapelsf.com/"),
    "Brick & Mortar Music Hall": ("Mission", "1710 Mission St, San Francisco, CA 94103", "https://www.brickandmortarmusic.com/"),
    "Make-Out Room": ("Mission", "3225 22nd St, San Francisco, CA 94110", "https://www.makeoutroom.com/"),
    "The Knockout": ("Bernal Heights", "3223 Mission St, San Francisco, CA 94110", "https://theknockoutsf.com/"),
    "El Rio": ("Bernal Heights", "3158 Mission St, San Francisco, CA 94110", "https://www.elriosf.com/"),
    "Kilowatt": ("Mission", "3160 16th St, San Francisco, CA 94103", "https://kilowattbar.com/"),
    "DNA Lounge": ("SoMa", "375 11th St, San Francisco, CA 94103", "https://www.dnalounge.com/"),
    "Hotel Utah Saloon": ("SoMa", "500 4th St, San Francisco, CA 94107", "https://www.hotelutah.com/"),
    "Neck of the Woods": ("Inner Richmond", "406 Clement St, San Francisco, CA 94118", "https://www.neckofthewoodssf.com/"),
    "Boom Boom Room": ("Fillmore", "1601 Fillmore St, San Francisco, CA 94115", "https://boomboomroom.com/"),
    "Thee Parkside": ("Potrero Hill", "1600 17th St, San Francisco, CA 94107", "https://www.theeparkside.com/"),
    "Bottom of the Hill": ("Potrero Hill", "1233 17th St, San Francisco, CA 94107", "https://www.bottomofthehill.com/"),
    "Cobb's Comedy Club": ("North Beach", "915 Columbus Ave, San Francisco, CA 94133", "https://www.cobbscomedy.com/"),
    "Punch Line San Francisco": ("Financial District", "444 Battery St, San Francisco, CA 94111", "https://www.punchlinecomedyclub.com/"),
    "Fox Theater Oakland": ("Uptown Oakland", "1807 Telegraph Ave, Oakland, CA 94612", "https://thefoxoakland.com/"),
    "Paramount Theatre Oakland": ("Uptown Oakland", "2025 Broadway, Oakland, CA 94612", "https://www.paramountoakland.org/"),
    "Yoshi's": ("Jack London Square", "510 Embarcadero West, Oakland, CA 94607", "https://yoshis.com/"),
    "Oakland Arena": ("East Oakland", "7000 Coliseum Way, Oakland, CA 94621", "https://www.theoaklandarena.com/"),
    "Thee Stork Club": ("Uptown Oakland", "2330 Telegraph Ave, Oakland, CA 94612", "https://theestorkclub.com/"),
    "The New Parish": ("Uptown Oakland", "1743 San Pablo Ave, Oakland, CA 94612", "https://www.thenewparish.com/"),
    "Greek Theatre Berkeley": ("Berkeley", "2001 Gayley Rd, Berkeley, CA 94720", "https://thegreekberkeley.com/"),
    "The UC Theatre": ("Berkeley", "2036 University Ave, Berkeley, CA 94704", "https://theuctheatre.org/"),
    "Cornerstone": ("Berkeley", "2367 Shattuck Ave, Berkeley, CA 94704", "https://cornerstoneberkeley.com/"),
    "Freight & Salvage": ("Berkeley", "2020 Addison St, Berkeley, CA 94704", "https://thefreight.org/"),
    "The Starry Plough": ("Berkeley", "3101 Shattuck Ave, Berkeley, CA 94705", "https://www.thestarryplough.com/"),
    "Ashkenaz": ("Berkeley", "1317 San Pablo Ave, Berkeley, CA 94702", "https://www.ashkenaz.com/"),
    "924 Gilman": ("Berkeley", "924 Gilman St, Berkeley, CA 94710", "https://www.924gilman.org/"),
    "Ivy Room": ("Albany", "860 San Pablo Ave, Albany, CA 94706", "https://www.ivyroom.com/"),
    "Sweetwater Music Hall": ("Mill Valley", "19 Corte Madera Ave, Mill Valley, CA 94941", "https://sweetwatermusichall.com/"),
    "The Guild Theatre": ("Menlo Park", "949 El Camino Real, Menlo Park, CA 94025", "https://www.guildtheatre.com/"),
    "Toyota Pavilion at Concord": ("Concord", "2000 Kirker Pass Rd, Concord, CA 94521", "https://www.concordamp.com/"),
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
    ("biscuits", "https://www.biscuitsandblues.com/find-a-show"),
    ("dawnclub", "https://www.dawnclub.com/music"),
    ("knockout", "https://theknockoutsf.com/calendar2"),
    ("benders", "https://www.bendersbar.com/liveshows"),
    ("parkside", "https://www.theeparkside.com/shows"),
    ("backroom", "https://collections.humanitix.com/the-back-room-calendar"),
    ("soundroom", "https://www.soundroom.org/events"),
    ("boomboom", "https://boomboomroom.com/events/"),
    ("starryplough", "https://thestarryplough.com/calendar/"),
    ("dnalounge", "https://www.dnalounge.com/calendar/latest.html"),
    ("keysjazz", "https://keysjazzbistro.com/upcoming-shows/"),
    ("function", "https://the-function.seatengine-sites.com/events"),
    ("alamedacomedy", "https://www.alamedacomedy.com/events"),
    ("endgames", "https://endgamesimprov.com/shows/"),
    ("comedyoakland", "https://www.comedyoakland.com/shows.html", "browser"),
    ("roosterfeathers", "https://rooster-t-feathers.seatengine-sites.com/events"),
    ("bats", "https://www.improv.org/shows"),
    ("cheaper", "https://tickets.cttcomedy.com/events/"),
    ("gilman", "https://www.924gilman.org/tickets", "browser"),
    ("lesher", "https://www.lesherartscenter.org/events/all-events"),
    ("bankhead", "https://livermorearts.org/event-list/"),
    ("augusthall", "https://www.augusthallsf.com/"),
    ("castro", "https://thecastro.com/"),
    ("elrio", "https://www.elriosf.com/"),
    ("ivyroom", "https://www.ivyroom.com/"),
    ("cornerstone", "https://cornerstoneberkeley.com/"),
    ("ashkenaz", "https://www.ashkenaz.com/"),
    ("hopmonknovato", "https://www.hopmonk.com/novato"),
    ("ranchonicasio", "https://ranchonicasio.com/"),
    ("bach", "https://bachddsoc.org/calendar/"),
    ("tommyts", "https://tommyts.com/"),
    ("saloon", "https://www.sfblues.net/Saloon.html"),
    ("madronelounge", "https://www.madroneartbar.com/calendar"),
    ("milkbar", "https://www.milksf.com/calendar"),
    ("thelab", "https://www.thelab.org/projects"),
    ("littlehill", "https://www.littlehilllounge.com/"),
    ("eastbaybooking", "https://www.birdlandjazz.org/"),
    ("piedmontpiano", "https://piedmontpiano.com/concerts/"),
    ("firehousepleasanton", "https://www.firehousearts.org/"),
    ("mystic", "https://www.mystictheatre.com/"),
    ("uptownnapa", "https://www.uptowntheatrenapa.com/events"),
    ("bluenotenapa", "https://www.bluenotenapa.com/"),
    ("marincenter", "https://tickets.marincenter.org/events"),
]
