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
    ("a1-city", "https://gateway.admitone.com/embed/live-events?city=Vancouver"),
    ("a1-vogue", "https://gateway.admitone.com/embed/live-events?venueId=5f2c38d8b49c2246483017d7"),
    ("guilt-t", "https://tockify.com/api/ngevent?max=200&calname=guiltandcompany&startms=1798848000000"),
    ("second-t", "https://tockify.com/api/ngevent?max=200&calname=2ndfloorgastown&startms=1798848000000"),
    ("roxy-j", "https://www.roxyvan.com/events?format=json"),
    ("heatley-j", "https://heatley.ca/events-calendar?format=json"),
    ("heatley-b", "https://heatley.ca/events-calendar", "browser"),
    ("ship-j", "https://www.thepaintedship.ca/events?format=json"),
    ("ship-b", "https://www.thepaintedship.ca/events", "browser"),
    ("redgate-t", "https://redgate.tv/tickets/"),
    ("harbour-c", "https://www.harbourconventioncentre.com/calendar"),
    ("infidels-j", "https://theinfidelsjazz.ca/wp-json/tribe/events/v1/events?per_page=50"),
    ("beaumont-j", "https://thebeaumontstudios.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("portside-c", "https://theportsidepub.com/calendar/"),
    ("anza-j", "https://www.anzaclub.org/new-events?format=json"),
    ("anza-e", "https://www.anzaclub.org/events-1?format=json"),
    ("tyrant-t", "https://www.tyrantstudios.com/tickets-schedule", "frames"),
    ("afterdark-g", "https://calendar.google.com/calendar/ical/comedy2go.ca%40gmail.com/public/basic.ics"),
    ("afterdark-u", "https://comedyafterdark.ca/upcoming-shows"),
    ("jfl-t", "https://jflvancouver.com/tickets/"),
    ("donegals-s", "https://www.spothopperapp.com/api/spots/891323/events"),
    ("donegals-l", "https://donegals.pub/live-music"),
    ("rio-b", "https://riotheatre.ca/calendar/", "browser"),
    ("bluefrog-p", "https://bluefrogstudios.ca/collections/concerts/products.json?limit=250"),
    ("civic-b", "https://vancouvercivictheatres.com/events/", "browser"),
    ("improv-m", "https://theimprovcentre.ca/monthly-calendar/"),
    ("improv-mb", "https://theimprovcentre.ca/monthly-calendar/", "browser"),
    ("bag", "https://brackendaleartgallery.com/whats-happening/", "browser"),
    ("massey-j", "https://www.masseytheatre.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("bluelight-e", "https://www.eventbrite.ca/o/blue-light-sessions-and-jumpattack-records-11058569886"),
    ("cobalt-j", "https://www.thecobalt.ca/calendar?format=json"),
    ("cobalt-b", "https://www.thecobalt.ca/calendar", "browser"),
    ("wise-b", "https://www.wisehall.ca/", "frames"),
    ("motn-b", "https://themotn.com/", "browser"),
    ("waldorf-b", "https://www.atthewaldorf.com/", "browser"),
    ("showcellar-b", "https://www.theshowcellar.com/", "browser"),
    ("tightrope-b", "https://www.tightropetheatre.com/", "browser"),
    ("bullys-b", "https://www.bullysstudios.ca/", "browser"),
    ("chwk-b", "https://www.chilliwackculturalcentre.ca/events", "browser"),
    ("pne-j", "https://www.pne.ca/wp-json/tribe/events/v1/events?per_page=50"),
    ("rogers-j", "https://rogersarena.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("frankies-t", "https://frankiesjazzclub.turntabletickets.com/"),
    ("fox-j", "https://www.foxcabaret.com/monthly-calendar-list?format=json"),
    ("fortune-j", "https://www.fortunesoundclub.com/events?format=json"),
    ("celebs-j", "https://www.celebritiesnightclub.com/events?format=json"),
    ("malkin-j", "https://malkinbowl.com/?format=json"),
    ("vso-b", "https://www.vancouversymphony.ca/concerts/", "browser"),
    ("bez-j", "https://bezartshub.com/events?format=json"),
    ("lmg-full", "https://littlemountaingallery.ca/full-calendar/"),
    ("kaymeek-c", "https://kaymeek.com/events/calendar/"),
    ("capu", "https://www.capilanou.ca/centre/whats-on/"),
    ("showcellar-e", "https://www.theshowcellar.com/events", "browser"),
    ("jokers-s", "https://www.showpass.com/o/jokers-canada/"),
    ("key-s", "https://www.showpass.com/o/the-key-vancouver/"),
    ("lanalous-h", "https://lanalous.com/"),
    ("lanalous-p", "http://www.lanalous.com/"),
    ("bell-e", "https://www.bellperformingartscentre.com/"),
    ("massey-l", "https://www.masseytheatre.com/events/category/theatre-events/"),
    ("songkick1", "https://www.songkick.com/metro-areas/27398-canada-vancouver"),
    ("mimi", "https://www.thecomedydepartment.com/shows/"),
    ("timbre-a", "https://www.timbreconcerts.com/shows"),
    ("modo-v", "https://www.modo-live.com/shows"),
    ("mrg", "https://themrggroup.com/"),
    ("casino-r", "https://www.riverrock.com/"),
    ("coastal-e", "https://www.coastaljazz.ca/events/"),
    ("evo", "https://evergreenculturalcentre.ca/events/"),
    ("act", "https://theactmapleridge.org/"),
    ("gateway-h", "https://www.gatewaytheatre.com/"),
    ("inlet-h", "https://www.portmoody.ca/inlettheatre"),
    ("surrey-c", "https://tickets.surrey.ca/"),
    ("westernfront-h", "https://westernfront.ca/"),
    ("sidewinder", "https://www.clovedalerodeo.com/"),
    ("nightowl", "https://www.comedydept.com/"),
    ("calabash", "https://www.calabashbistro.com/"),
    ("revel", "https://revelroom.ca/"),
    ("blarney", "https://theblarneystone.ca/"),
    ("doolins", "https://www.doolins.ca/"),
    ("lionsden", "https://www.lionsdencafe.ca/"),
]
