"""Austin: the city file for build_city.py (private build -- Dec 29 2026).

Nick picked "Build Austin privately" on Dec 29 2026. Lives on the
austin-private branch only: nothing on rainorshows.com or in the app reads
it, and the pages it writes are noindex (LISTED False). See city_seattle.py
for what each name means; TZ is new here because Austin is on Central time
(build_city.set_clock).

Room addresses: austin.showlists.net's venue list, Dec 29 2026. A room with
no address here takes Ticketmaster's.
"""
import re as _re

KEY = "austin"
LABEL = "Austin"
TZ = "America/Chicago"
BASE = "/austin"
REGION = "TX"
LISTED = False
VIVID_ZIPS = ("786", "787")
VIVID_ALIASES = {}          # filled from the build log's "Vivid venues we don't carry"
PICK_ROOMS = {
    "Moody Center", "ACL Live at the Moody Theater", "Moody Amphitheater", "Stubb's", "Emo's", "Mohawk",
    "Antone's Nightclub", "Radio/East", "Scoot Inn", "Paramount Theatre", "The Far Out Lounge", "Continental Club",
    "3TEN ACL Live", "Germania Insurance Amphitheater", "United Heritage Hall",
}
CENTER = "30.2672,-97.7431"      # downtown Austin
RADIUS = 25                      # Round Rock, Cedar Park, Buda; stops short of San Marcos and New Braunfels

# name -> (neighborhood, address, home page)
VENUES = {
    "Moody Center": ("UT Campus", "2001 Robert Dedman Dr, Austin, TX 78712", "https://www.moodycenteratx.com/"),
    "ACL Live at the Moody Theater": ("Downtown", "310 Willie Nelson Blvd, Austin, TX 78701", "https://www.acllive.com/"),
    "3TEN ACL Live": ("Downtown", "310 Willie Nelson Blvd, Austin, TX 78701", "https://www.acllive.com/"),
    "Moody Amphitheater": ("Downtown", "1111 Red River St, Austin, TX 78701", "https://www.moodyamphitheater.com/"),
    "Paramount Theatre": ("Downtown", "713 Congress Ave, Austin, TX 78701", "https://www.austintheatre.org/"),
    "Stubb's": ("Red River", "801 Red River St, Austin, TX 78701", "https://www.stubbsaustin.com/"),
    "Mohawk": ("Red River", "912 Red River St, Austin, TX 78701", "https://mohawkaustin.com/"),
    "The 13th Floor": ("Red River", "711 Red River St, Austin, TX 78701", "https://www.the13thflooraustin.com/"),
    "Chess Club": ("Red River", "617 Red River St, Austin, TX 78701", "https://www.chessclubaustin.com/"),
    "Antone's Nightclub": ("Downtown", "305 E 5th St, Austin, TX 78701", "https://antonesnightclub.com/"),
    "Elephant Room": ("Downtown", "315 Congress Ave, Austin, TX 78701", "https://www.elephantroom.com/"),
    "Parker Jazz Club": ("Downtown", "117 W 4th St, Austin, TX 78701", "https://www.parkerjazzclub.com/"),
    "Flamingo Cantina": ("Downtown", "515 E 6th St, Austin, TX 78701", "https://www.flamingocantina.com/"),
    "Kingdom": ("Downtown", "505 E 7th St, Austin, TX 78701", "https://www.kingdomnightclub.com/"),
    "Continental Club": ("South Congress", "1315 S Congress Ave, Austin, TX 78704", "https://continentalclub.com/austin"),
    "Continental Club Gallery": ("South Congress", "1315 S Congress Ave, Austin, TX 78704", "https://continentalclub.com/austin"),
    "C-Boy's Heart & Soul": ("South Congress", "2008 S Congress Ave, Austin, TX 78704", "https://www.cboys.com/"),
    "Guero's Oak Garden": ("South Congress", "1412 S Congress Ave, Austin, TX 78704", "https://www.gueros.com/"),
    "Saxon Pub": ("South Lamar", "", "https://thesaxonpub.com/"),
    "Broken Spoke": ("South Lamar", "", "https://www.brokenspokeaustintx.net/"),
    "Hole in the Wall": ("UT Campus", "2538 Guadalupe St, Austin, TX 78705", "https://www.holeinthewallaustin.com/"),
    "Hotel Vegas": ("East Austin", "1502 E 6th St, Austin, TX 78702", "https://www.texashotelvegas.com/"),
    "The White Horse": ("East Austin", "", "https://www.thewhitehorseaustin.com/"),
    "Scoot Inn": ("East Austin", "1308 E 4th St, Austin, TX 78702", "https://www.scootinnaustin.com/"),
    "Sahara Lounge": ("East Austin", "1413 Webberville Rd, Austin, TX 78721", "https://www.saharalounge.com/"),
    "Radio/East": ("Montopolis", "3504 Montopolis Dr, Austin, TX 78744", "https://www.radioeastaustin.com/"),
    "Radio Coffee & Beer": ("South Austin", "4204 Menchaca Rd, Austin, TX 78704", "https://www.radiocoffeeandbeer.com/"),
    "Sam's Town Point": ("South Austin", "2115 Allred Dr, Austin, TX 78748", "https://www.samstownpointatx.com/"),
    "Sagebrush": ("South Austin", "5500 S Congress Ave, Austin, TX 78745", "https://www.sagebrushtexas.com/"),
    "The Far Out Lounge": ("South Austin", "8504 S Congress Ave, Austin, TX 78745", "https://www.thefaroutaustin.com/"),
    "Emo's": ("Riverside", "", "https://www.emosaustin.com/"),
    "United Heritage Hall": ("Riverside", "", "https://www.unitedheritagehall.com/"),
    "Come and Take It Live": ("Riverside", "", "https://comeandtakeitproductions.com/"),
    "Germania Insurance Amphitheater": ("Del Valle", "", "https://www.germaniaamp.com/"),
    "Little Longhorn Saloon": ("North Austin", "", "https://www.thelittlelonghornsaloon.com/"),
    "Cap City Comedy Club": ("North Austin", "", "https://www.capcitycomedy.com/"),
    "The Creek and the Cave": ("Downtown", "611 E 7th St, Austin, TX 78701", "https://creekandcave.com/"),
    "Comedy Mothership": ("Downtown", "", "https://comedymothership.com/"),
}

# Ticketmaster's spellings (and Showlist's / the promoter's) -> the names above.
TM_ALIASES = {
    "Austin City Limits Live at The Moody Theater": "ACL Live at the Moody Theater",
    "ACL Live at The Moody Theater": "ACL Live at the Moody Theater",
    "Moody Center ATX": "Moody Center",
    "3TEN Austin City Limits Live": "3TEN ACL Live",
    "3TEN at ACL Live": "3TEN ACL Live",
    "3TEN ACL LIVE": "3TEN ACL Live",
    "Moody Amphitheater at Waterloo Park": "Moody Amphitheater",
    "Stubb's Waller Creek Amphitheater": "Stubb's",
    "Stubbs Waller Creek Amphitheater": "Stubb's",
    "Stubb's Bar-B-Q": "Stubb's",
    "Stubb's Indoors": "Stubb's",
    "Stubbs BBQ": "Stubb's",
    "Emos": "Emo's",
    "Emo's Austin": "Emo's",
    "Antone's": "Antone's Nightclub",
    "Mohawk - Outdoor": "Mohawk", "Mohawk Outdoor": "Mohawk", "Mohawk (Outdoor)": "Mohawk",
    "Mohawk - Indoor": "Mohawk", "Mohawk Indoor": "Mohawk", "Mohawk (Indoor)": "Mohawk", "Mohawk Austin": "Mohawk",
    "RADIO/EAST": "Radio/East", "Radio East": "Radio/East",
    "Historic Scoot Inn": "Scoot Inn", "The Scoot Inn": "Scoot Inn",
    "The Far Out Lounge & Stage": "The Far Out Lounge", "The Far Out Lounge and Stage": "The Far Out Lounge",
    "Far Out Lounge": "The Far Out Lounge",
    "13th Floor": "The 13th Floor",
    "Kingdom Nightclub": "Kingdom",
    "White Horse": "The White Horse",
    "Hole In The Wall": "Hole in the Wall",
    "The Saxon Pub": "Saxon Pub",
    "The Continental Club": "Continental Club",
    "Paramount Theatre Austin": "Paramount Theatre", "Paramount Theater": "Paramount Theatre",
    "Paramount Theatre-Austin": "Paramount Theatre",
    "Creek and the Cave": "The Creek and the Cave", "The Creek & The Cave": "The Creek and the Cave",
}

# ZIP -> area, coarse on purpose; VENUES rows win.
ZIP_HOODS = {
    "78701": "Downtown", "78702": "East Austin", "78703": "West Austin", "78704": "South Austin",
    "78705": "UT Campus", "78712": "UT Campus", "78721": "East Austin", "78722": "East Austin", "78723": "Mueller",
    "78741": "Riverside", "78742": "Montopolis", "78744": "Southeast Austin", "78745": "South Austin",
    "78748": "South Austin", "78747": "South Austin", "78749": "South Austin",
    "78751": "Hyde Park", "78752": "North Austin", "78753": "North Austin", "78754": "Northeast Austin",
    "78756": "North Austin", "78757": "North Austin", "78758": "North Austin", "78759": "North Austin",
    "78735": "Southwest Austin", "78736": "Oak Hill", "78746": "West Lake Hills", "78617": "Del Valle",
}
EXCLUDE_VENUE = None


def clean_tm_venue(name):
    n = _re.sub(r"\s+", " ", (name or "").replace("\u2019", "'")).strip()
    if n in TM_ALIASES:
        return TM_ALIASES[n]
    n2 = _re.sub(r"\s*[-,]\s*(Austin|TX|Austin,\s*TX)$", "", n).strip()
    return TM_ALIASES.get(n2, n2)


def neighborhood(name, address="", city="", postal=""):
    if name in VENUES:
        return VENUES[name][0]
    z, c = (postal or "")[:5], (city or "").strip()
    if c.lower() in ("austin", ""):
        return ZIP_HOODS.get(z, "Austin")
    return c


AEG_IDS = {}
SOURCES = []                 # readers go here once the captures show each room's calendar

# Pages the Actions runner saves to austin/captures/ (the sandbox can't reach venue sites).
_HOME = [
    ("mohawk", "https://mohawkaustin.com/"), ("resound", "https://www.resoundpresents.com/"),
    ("antones", "https://antonesnightclub.com/"), ("stubbs", "https://www.stubbsaustin.com/"),
    ("acllive", "https://www.acllive.com/"), ("scootinn", "https://www.scootinnaustin.com/"),
    ("emos", "https://www.emosaustin.com/"), ("elephant", "https://www.elephantroom.com/calendar"),
    ("parker", "https://parker-jazz.turntabletickets.com/"), ("flamingo", "https://www.flamingocantina.com/"),
    ("kingdom", "https://www.kingdomnightclub.com/"), ("continental", "https://continentalclub.com/austin"),
    ("continental-tickets", "https://continentalclub.com/austintickets"), ("cboys", "https://www.cboys.com/"),
    ("cboys-cal", "https://www.cboys.com/calendar"), ("saxon", "https://thesaxonpub.com/"),
    ("brokenspoke", "https://www.brokenspokeaustintx.net/"), ("holeinthewall", "https://www.holeinthewallaustin.com/"),
    ("hotelvegas", "https://www.texashotelvegas.com/"), ("whitehorse", "https://www.thewhitehorseaustin.com/"),
    ("sahara", "https://www.saharalounge.com/"), ("radioeast", "https://www.radioeastaustin.com/"),
    ("radiocoffee", "https://www.radiocoffeeandbeer.com/"), ("samstown", "https://www.samstownpointatx.com/"),
    ("sagebrush", "https://www.sagebrushtexas.com/"), ("farout", "https://www.thefaroutaustin.com/"),
    ("comeandtakeit", "https://comeandtakeitproductions.com/"), ("longhorn", "https://www.thelittlelonghornsaloon.com/"),
    ("uhh", "https://www.unitedheritagehall.com/"), ("capcity", "https://www.capcitycomedy.com/"),
    ("creekcave", "https://creekandcave.com/"), ("mothership", "https://comedymothership.com/shows"),
    ("chessclub", "https://www.chessclubaustin.com/"), ("thirteenth", "https://www.the13thflooraustin.com/"),
]
CAPTURE = _HOME + [
    ("saxon-tribe", "https://thesaxonpub.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("saxon-wpjson", "https://thesaxonpub.com/wp-json/"),
    ("sagebrush-wpjson", "https://www.sagebrushtexas.com/wp-json/"),
    ("sagebrush-tribe", "https://www.sagebrushtexas.com/wp-json/tribe/events/v1/events?per_page=50"),
    ("mohawk-wpjson", "https://mohawkaustin.com/wp-json/"),
    ("resound-wpjson", "https://www.resoundpresents.com/wp-json/"),
    ("continental-sqs", "https://continentalclub.com/austin?format=json"),
    ("elephant-2", "https://www.elephantroom.com/calendar?page=2"),
]
