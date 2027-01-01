"""Checks for tonight_post.py (Dec 14 2026 bug sweep). Run: python3 test_tonight.py"""
import datetime, json, os, shutil, tempfile
import tonight_post as t
t.SKIPS_IN_POSTS = True

def slug(s):
    return (s["date"] + "-" + s["venue"] + "-" + s["title"]).lower().replace(" ", "-")

def show(date, venue, title, **k):
    return dict(date=date, venue=venue, title=title, imageUrl="x.jpg", **k)

def run(shows, pages, history=None, today="2026-12-14"):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "og", "tonight"))
    if history:
        json.dump(history, open(os.path.join(d, "og", "tonight", "history.json"), "w"))
    t._act_fb = lambda a, f: pages.get(a.lower())
    t._act_ig = lambda a, f: None
    t._deezer_genres = lambda a, f: []
    t.make_card = lambda *a, **k: None
    out = t.build(shows, slug, d, today=datetime.date.fromisoformat(today), days=2,
                  fetch=lambda u: b"{}", api_fetch=lambda u: b"{}", cards={slug(s) for s in shows})
    h = json.load(open(os.path.join(d, "og", "tonight", "history.json")))
    shutil.rmtree(d)
    return out, h

ok = 0
assert t.acts_of("Graham Hunt / 9Million (w/ Amulets)")[:3] == ["Graham Hunt", "9Million", "Amulets"]; ok += 1
assert t.headline("Taylor Fest *RESCHEDULED DATE*") == "Taylor Fest"; ok += 1
# small room still qualifies when no big room does (relaxed pass)
out, h = run([show("2026-12-14", "Laurelthirst Public House", "Portland Country Underground")],
             {"portland country underground": "pcu"})
assert out[0]["act"] == "Portland Country Underground", out[0]; ok += 1
assert h["2026-12-14"]["fb"] == "portland country underground"; ok += 1
# no band Page -> Facebook still posts (venue Page + picture fallback, Dec 16 2026)
out, _ = run([show("2026-12-14", "Polaris Hall", "Graham Hunt / 9Million (w/ Amulets)")], {})
assert out[0]["message"] and out[0]["venue"] == "Polaris Hall", out[0]; ok += 1
# a show passing the full rule still wins over a no-band-Page show
out, _ = run([show("2026-12-14", "Crystal Ballroom", "No Page Band"),
              show("2026-12-14", "Polaris Hall", "Paged Band")], {"paged band": "pb"})
assert out[0]["act"] == "Paged Band", out[0]; ok += 1
# act posted yesterday is not picked again
out, _ = run([show("2026-12-14", "Crystal Ballroom", "Angine de Poitrine"),
              show("2026-12-14", "Aladdin Theater", "Other Band")],
             {"angine de poitrine": "a", "other band": "o"},
             history={"2026-12-13": {"fb": "angine de poitrine", "ig": None}})
assert out[0]["act"] == "Other Band", out[0]; ok += 1
# slow night (Dec 22 2026): nothing else qualifies -> Instagram uses Facebook's show
out, _ = run([show("2026-12-14", "Laurelthirst Public House", "Jackstraw")], {})
assert out[0]["image"] is None, "Portland's Facebook post keeps the link preview"; ok += 1
assert out[0]["act"] == "Jackstraw" and out[0]["ig_act"] == "Jackstraw" and out[0]["ig_image"], out[0]; ok += 1
# normal night: the two platforms still get different shows
out, _ = run([show("2026-12-14", "Crystal Ballroom", "Band One"),
              show("2026-12-14", "Aladdin Theater", "Band Two")], {"band one": "a", "band two": "b"})
assert out[0]["ig_act"] and out[0]["ig_act"] != out[0]["act"], out[0]; ok += 1
# Dec 30 2026: classical, theme nights and drinks fests never win, however big the room
for title in ("New Year\u2019s Eve with Beethoven\u2019s Ninth", "Classical Top Ten", "Decadent 80s",
              "2000s New Year's Eve Y2K Ball", "Emo Nite at Holocene presented by Emo Nite LA",
              "2nd Annual Dry January Fest", "Blade Rave"):
    out, _ = run([show("2026-12-14", "Arlene Schnitzer Concert Hall", title),
                  show("2026-12-14", "Laurelthirst Public House", "Local Band"),
                  show("2026-12-14", "Star Theater", "Other Local")], {})
    assert {out[0]["act"], out[0]["ig_act"]} == {"Local Band", "Other Local"}, (title, out[0]); ok += 1
assert not t.NOT_HIP.search("Ravelry Bachman Operator Raven"); ok += 1
# a band with fans in a smaller room beats an unknown one in a bigger room
shows = [show("2026-12-14", "Crystal Ballroom", "Nobody Knows"), show("2026-12-14", "The Get Down", "The Motet: Funk is Dead")]
assert t.pick(shows, "2026-12-14", fans={"the motet": 20000, "nobody knows": 0})["title"].startswith("The Motet"); ok += 1
assert t.lead_acts({"title": "The Disco Biscuits NYE"}) == ["The Disco Biscuits"]; ok += 1
# a party or festival name goes last unless the act is known
shows = [show("2026-12-14", "Crystal Ballroom", "Winter Fest"), show("2026-12-14", "Star Theater", "Real Band")]
assert t.pick(shows, "2026-12-14", relaxed=True)["title"] == "Real Band"; ok += 1
# sold-out shows lose to anything you can still get into
shows = [show("2026-12-14", "Roseland Theater", "Big Band", soldOut=True), show("2026-12-14", "Star Theater", "Real Band")]
assert t.pick(shows, "2026-12-14", fans={"big band": 90000}, relaxed=True)["title"] == "Real Band"; ok += 1
assert t.headline("THIRSTY CITY (8pm Doors)") == "THIRSTY CITY"; ok += 1
# "Revue" in Jack London Revue's name must not count as a revue show
shows = [show("2026-12-14", "Jack London Revue", "The Mike Dillon Band Feat Brian Haas")]
assert t.pick(shows, "2026-12-14", fans={"the mike dillon band": 2000}); ok += 1
assert t.lead_acts(shows[0])[0] == "The Mike Dillon Band"; ok += 1
assert not t.pick([show("2026-12-14", "Jack London Revue", "BURLY-Q REVUE")], "2026-12-14", relaxed=True); ok += 1
# neither act known: the ticketed show wins, not the first name in the alphabet
shows = [show("2026-12-14", "The Goodfoot", "Aardvark Night"),
         show("2026-12-14", "Jack London Revue", "The Mike Dillon Band", ticketUrl="t", price="$28")]
assert t.pick(shows, "2026-12-14", fans={"aardvark night": 0, "the mike dillon band": 0}, relaxed=True)["title"] == "The Mike Dillon Band"; ok += 1
assert t._deezer_fans("The Mike Dillon Band", lambda u: b'{"data":[{"name":"Mike Dillon Band","nb_fan":50}]}') == 50; ok += 1
# with the flag off, posts.json never carries a null message (old noon job)
t.SKIPS_IN_POSTS = False
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "og", "tonight"))
t.build([show("2026-12-14", "Polaris Hall", "No Page Band")], slug, d, today=datetime.date(2026, 12, 14), days=1,
        fetch=lambda u: b"{}", api_fetch=lambda u: b"{}", cards=set())   # no picture -> only real skip left
pj = json.load(open(os.path.join(d, "og", "tonight", "posts.json")))
assert all(e.get("message") for e in pj["posts"]) and pj["skipped"], pj; ok += 1
shutil.rmtree(d)
assert t.headline("Gary Clark Jr. w/ Support TBA") == "Gary Clark Jr." and t.headline("Insomniac Presents: Fisher (18+)") == "Fisher"; ok += 1
assert t.NOT_HIP.search("Jazz Jam hosted by") and t.NOT_HIP.search("Mo' Jam Mondays") and not t.NOT_HIP.search("Pearl Jam"); ok += 1
# another city (Dec 31 2026): its own rooms, addresses and folder; Portland's settings are back afterward
class City:
    KEY, LABEL, BASE = "seattle", "Seattle", "/seattle"
    TONIGHT_ROOMS = [["Climate Pledge Arena"], ["The Showbox"], [], []]
    TONIGHT_COLORS = ((26, 95, 180), (15, 47, 92))
d = tempfile.mkdtemp(); before = (t.TIERS, t.RUST, t.FOREST, t.FOOT_SITE, t.VENUE_FB)
out = t.build_city(City, [show("2026-12-14", "The Showbox", "Band One"), show("2026-12-14", "Little Bar", "Band Two")], slug, d,
                   today=datetime.date(2026, 12, 14), days=1, fetch=lambda u: b"{}", api_fetch=lambda u: b"{}")
assert out[0]["act"] == "Band One" and out[0]["link"].startswith("https://rainorshows.com/seattle/show/"), out[0]; ok += 1
assert out[0]["ig_image"] == "https://rainorshows.com/seattle/tonight/2026-12-14-ig.jpg", out[0]; ok += 1
assert out[0]["image"] == "https://rainorshows.com/seattle/tonight/2026-12-14.jpg", out[0]; ok += 1
assert os.path.exists(os.path.join(d, "seattle", "tonight", "posts.json")) and not os.path.exists(os.path.join(d, "og")); ok += 1
assert before == (t.TIERS, t.RUST, t.FOREST, t.FOOT_SITE, t.VENUE_FB); ok += 1
shutil.rmtree(d)

# corrections for another city: rows added by hand; a missing or broken file never stops a build
import build_city as bc
d = tempfile.mkdtemp(); assert bc.hand_rows(d) == []; ok += 1
open(os.path.join(d, "hand_shows.json"), "w").write('[{"title": "A", "venue": "B", "date": "2027-01-02"}, {"title": "no date"}]')
assert [r["title"] for r in bc.hand_rows(d)] == ["A"]; ok += 1
open(os.path.join(d, "hand_shows.json"), "w").write("[oops"); assert bc.hand_rows(d) == []; ok += 1
shutil.rmtree(d)

# the city picture: drawn with and without a photo, for every city that has a scene, Portland included
from PIL import Image
import io
buf = io.BytesIO(); Image.new("RGB", (800, 450), (90, 90, 90)).save(buf, "JPEG")
d = tempfile.mkdtemp()
for c in ("seattle", "austin"):
    m = __import__("city_" + c)
    with t._as_city(dict(rooms=[], color=m.TONIGHT_COLORS[0], back=m.TONIGHT_COLORS[1], base="/" + c, scene=(c, m.LABEL, m.TONIGHT_ACCENT))):
        for k, act in (("photo", "Band"), ("", "A Very Long Name That Runs On And On w/ Someone Else & Another Band Entirely")):
            f = os.path.join(d, c + k + ".jpg")
            t.city_card({"venue": "A Room With A Rather Long Name Indeed", "date": "2027-01-05", "time": "7:30 PM", "imageUrl": k}, act, f, fetch=lambda u: buf.getvalue())
            assert Image.open(f).size == (1080, 1350); ok += 1
assert t.SCENE[0] == "portland" and not t.FB_PICTURE; ok += 1
# a wide poster is shown whole: its left and right edges are both in the picture, in Portland's look too
wide = Image.new("RGB", (1200, 676), (90, 90, 90)); wide.paste((255, 0, 0), (0, 0, 60, 676)); wide.paste((0, 0, 255), (1140, 0, 1200, 676))
buf = io.BytesIO(); wide.save(buf, "JPEG"); f = os.path.join(d, "wide.jpg")
t.city_card({"venue": "Room", "date": "2027-01-05", "time": "7:30 PM", "imageUrl": "x"}, "Band", f, fetch=lambda u: buf.getvalue())
px = list(Image.open(f).convert("RGB").getdata())
assert sum(r > 200 and g < 60 and b < 60 for r, g, b in px) > 15000 and sum(b > 200 and r < 60 and g < 60 for r, g, b in px) > 10000; ok += 1
shutil.rmtree(d)

print(f"test_tonight: {ok} ok, ALL PASS")
