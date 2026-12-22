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
assert out[0]["act"] == "Jackstraw" and out[0]["ig_act"] == "Jackstraw" and out[0]["ig_image"], out[0]; ok += 1
# normal night: the two platforms still get different shows
out, _ = run([show("2026-12-14", "Crystal Ballroom", "Band One"),
              show("2026-12-14", "Aladdin Theater", "Band Two")], {"band one": "a", "band two": "b"})
assert out[0]["ig_act"] and out[0]["ig_act"] != out[0]["act"], out[0]; ok += 1
# with the flag off, posts.json never carries a null message (old noon job)
t.SKIPS_IN_POSTS = False
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "og", "tonight"))
t.build([show("2026-12-14", "Polaris Hall", "No Page Band")], slug, d, today=datetime.date(2026, 12, 14), days=1,
        fetch=lambda u: b"{}", api_fetch=lambda u: b"{}", cards=set())   # no picture -> only real skip left
pj = json.load(open(os.path.join(d, "og", "tonight", "posts.json")))
assert all(e.get("message") for e in pj["posts"]) and pj["skipped"], pj; ok += 1
shutil.rmtree(d)
print(f"test_tonight: {ok} ok, ALL PASS")
