"""SF Sketchfest's lineup from its own schedule page (bayarea/captures/sketchfest-sched.html) into bayarea/festivals.json.
Run again after a fresh capture: python3 bayarea/make_sketchfest.py"""
import html, json, os, re, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
H = open(os.path.join(HERE, "captures", "sketchfest-sched.html"), encoding="utf-8", errors="ignore").read()
ROOM = {"Lost Church": "The Lost Church", "Punch Line Comedy Club": "Punch Line San Francisco", "The Castro": "The Castro Theatre",
        "Palace of Fine Arts Theatre": "Palace of Fine Arts", "BATS Bayfront Theatre Annex": "BATS Bayfront Theatre"}
HOOD = {"The Lost Church": "North Beach", "Cobb's Comedy Club": "North Beach", "Punch Line San Francisco": "Financial District", "Barbary Stage": "Jackson Square",
        "Eclectic Box": "Mission", "Marines' Memorial Theatre": "Union Square", "BATS Bayfront Theatre": "Fort Mason", "August Hall": "Union Square",
        "Great American Music Hall": "Tenderloin", "Sydney Goldstein Theater": "Civic Center", "Herbst Theatre": "Civic Center", "Palace of Fine Arts": "Marina",
        "Sports Basement Presidio": "Presidio", "Swedish American Hall": "Castro", "The Castro Theatre": "Castro", "Vogue Theatre": "Pacific Heights", "Powell Street BART Station": "Union Square"}
START, END = "2027-01-14", "2027-01-31"
where = {}
for x in re.findall(r"venue/([^\"'>]+)[\"']", H):
    n, _, a = urllib.parse.unquote_plus(html.unescape(x)).partition("/")
    where[n] = a.removesuffix(", USA").replace("Street,", "St,").replace("Avenue,", "Ave,")
day = clock = None
sets = []
for m in re.finditer(r"""sched-container-anchor" id="(\d{4}-\d\d-\d\d)"|<h3>\s*([\d:]+)([ap]m)|<span class='event (ev_\d+)[^>]*><a href='(event/[^']+)'[^>]*><span class="session-title">(.*?)</span>\s*<span class="vs">(.*?)</span>""", H, re.S):
    if m[1]:
        day = m[1]
    elif m[2]:
        clock = (m[2] if ":" in m[2] else m[2] + ":00") + " " + m[3].upper()
    else:
        title, room = html.unescape(m[6]).strip(), html.unescape(m[7]).strip()
        if not START <= day <= END or m[4] == "ev_11" or re.search(r"(?i)^cancel|workshop", title):
            continue
        title, name = re.sub(r"(?i)\s*\((?:sold out|added show|new show)!?\)\s*$", "", title), ROOM.get(room, room)
        sets.append({"date": day, "time": clock, "artist": title, "venue": name, "neighborhood": HOOD[name], "address": where[room],
                     "url": "https://sfsketchfest2027.sched.com/" + m[5]})
path = os.path.join(HERE, "festivals.json")
old = json.load(open(path))["festivals"] if os.path.exists(path) else []
fest = {"slug": "sf-sketchfest-2027", "name": "SF Sketchfest", "edition": "", "start": START, "end": END, "neighborhood": "San Francisco", "free": False, "contentType": "comedy",
        "url": "https://www.sfsketchfest.com/", "imageUrl": "", "checked": "2027-01-01",
        "blurb": "San Francisco's comedy festival: 18 days of stand-up, sketch, improv, podcasts and reunions in clubs and theaters all over the city.", "lineup": sets}
lands = {"slug": "outside-lands-2027", "name": "Outside Lands", "edition": "", "start": "2027-08-06", "end": "2027-08-08", "neighborhood": "Golden Gate Park", "free": False,
         "url": "https://sfoutsidelands.com/", "imageUrl": "", "checked": "2027-01-01", "blurb": "Three days of music, food and wine in Golden Gate Park. The 2027 lineup is not out yet.",
         "where": {"name": "Golden Gate Park", "address": "Golden Gate Park, San Francisco, CA 94118"}}
json.dump({"festivals": [fest, lands] + [f for f in old if f["slug"] not in (fest["slug"], lands["slug"])]}, open(path, "w"), indent=1, ensure_ascii=False)
print(len(sets), "sets", len({s["venue"] for s in sets}), "rooms")
