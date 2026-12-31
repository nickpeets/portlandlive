"""Seattle's, Austin's and any later city's map spots, Further Out and festivals (Dec 31 2026). No network."""
import json, os, tempfile
import build_city as bc, build_shows as bs

ok = 0
class City:
    KEY, LABEL, BASE, CENTER = "seattle", "Seattle", "/seattle", "47.6062,-122.3321"
    FAR_AREAS, FAR_ROOMS, FAR_MAIN, FAR_NEAR = [("Tacoma", "47.25,-122.44", 8)], {"Pantages"}, {"Tacoma Dome"}, {"Ferry Room"}
    VENUE_SPOTS = {"By Hand": [47.1, -122.1]}
    clean_tm_venue = staticmethod(lambda n: n)
def ev(i, name, lat="47.25", lon="-122.44"):
    return {"id": i, "_embedded": {"venues": [{"name": name, "city": {"name": "Tacoma"}, "location": {"latitude": lat, "longitude": lon}}]}}
d = tempfile.mkdtemp()
# Further Out: only the named rooms, no event twice; big stages stay on the main page
real, bs.tm_fetch_guarded = bs.tm_fetch_guarded, lambda today, pulls, cache, slim=None: [ev("1", "Pantages"), ev("1", "Pantages"), ev("2", "Tacoma Dome"), ev("3", "Some Bar"), ev("4", "Pantages")]
got = bc.far_events(City, None, {"4"}, ""); bs.tm_fetch_guarded = real
assert [e["id"] for e in got] == ["1", "2"], got; ok += 1
rows = [{"venue": "Pantages"}, {"venue": "Tacoma Dome", "outOfTown": True}, {"venue": "Ferry Room"}, {"venue": "Neumos"}]
assert bc.mark_far(City, rows) == 2 and [bool(r.get("outOfTown")) for r in rows] == [True, False, True, False]; ok += 1
# Bandzoogle's small pictures become the 1000 px ones; anything else is left alone
import base64
z = "https://images.zoogletools.com/s:bzglfiles/u/1/x/original/a.jpeg/!!/b%3A" + base64.b64encode(b'[["resize",[125,null,{"fit":"outside"}]]]').decode().replace("=", "%3D") + "/meta%3AeyJ9.jpg"
rows = [{"imageUrl": z}, {"imageUrl": "https://a.com/b.jpg"}, {}]; bc.big_pictures(rows)
part = rows[0]["imageUrl"].split("/b%3A")[1].split("/meta")
assert json.loads(base64.b64decode(part[0].replace("%3D", "=")))[0][1][0] == 1000 and part[1] == "%3AeyJ9.jpg"; ok += 1
assert rows[1:] == [{"imageUrl": "https://a.com/b.jpg"}, {}]; ok += 1
# Map spots: a known spot is kept, then the address, then Ticketmaster; the hand list wins; suite numbers are dropped
p = os.path.join(d, "venue_geo.json"); json.dump({"Old": [47.5, -122.3]}, open(p, "w")); asked = []
def look(a):
    asked.append(a)
    if "Boom" in a: raise OSError("down")
    return {"1 Main St, Seattle, WA": [47.61, -122.33], "9 Far Rd, Miami, FL": [25.7, -80.2]}.get(a)
V = [{"name": n, "address": a} for n, a in [("Old", "5 Old St"), ("New", "1 Main St #200, Seattle, WA"), ("Pantages", "2 Boom St"), ("By Hand", ""), ("Wrong", "9 Far Rd, Miami, FL"), ("Pop-up", "")]]
missing = bc.write_spots(City, V, [ev("1", "Pantages")], p, look=look); geo = json.load(open(p))
assert geo == {"Old": [47.5, -122.3], "New": [47.61, -122.33], "Pantages": [47.25, -122.44], "By Hand": [47.1, -122.1]}, geo; ok += 1
assert missing == ["Wrong", "Pop-up"] and "5 Old St" not in asked, (missing, asked); ok += 1
# Festivals: the city's own list, never Portland's, and Portland's back afterward
before = bs.FESTIVALS_FILE
with bc.city_festivals(d): assert bs.load_festivals() == []; ok += 1
json.dump({"festivals": [{"slug": "a-fest", "name": "A Fest", "start": "2027-01-07", "end": "2027-01-09", "lineup": [{"date": "2027-01-07", "artist": "Band", "venue": "Neumos"}]}]}, open(os.path.join(d, "festivals.json"), "w"))
with bc.city_festivals(d):
    s = []; bs.festival_apply(s)
    assert [r["title"] for r in s] == ["Band \u2014 A Fest"] and bs.festival_summaries(s)[0]["upcoming"] == 1; ok += 1
assert bs.FESTIVALS_FILE == before and bs.load_festivals(); ok += 1
for c in ("seattle", "austin"):   # the lists themselves
    for f in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), c, "festivals.json")))["festivals"]:
        assert f["slug"] and f["start"] <= f["end"] and f["url"].startswith("https://"), f; ok += 1
print(f"test_city_extras: {ok} ok, ALL PASS")
