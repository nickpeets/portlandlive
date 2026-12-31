#!/usr/bin/env python3
"""
build_city.py -- the listings build for a city other than Portland (Dec 14 2026).

    python3 build_city.py seattle            # writes seattle/shows.json + seattle/venues.json
    python3 build_city.py seattle --probe    # Ticketmaster counts at 15/25/35 mi, AEG ids,
                                             # and captures of the venue pages -> seattle/

Nick: "expansion minded -- start working on getting Seattle." Phase 1 is data
only: nothing on rainorshows.com reads seattle/ yet, and Portland's build,
feed and workflow are untouched. The city is a parameter (city_<key>.py), not
a fork: every pass below is Portland's own code, imported from build_shows.py
and scrape_venues.py --
  * Ticketmaster: tm_fetch (latlong + radius), tm_fetch_guarded (a failed or
    shrunken pull keeps the last good one; cache in <city>/tm_cache.json),
    _tm_normalize (add-ons/parking/VIP dropped, comedy tagged, verified acts),
    tm_apply (venue feed rows win, TM fills blanks; dedupe by date+venue+title)
  * the venue feeds: each SOURCES entry runs through scrape_venues.fetch and
    its parser, like Portland's; AEG venues use _aeg_rows (Stumptown's reader)
  * then the same cleanup Portland runs: not-a-show gate, title cleanup, age
    from title, resale (Z) links -> venue page, ticketer, dedupe, dawn times,
    sold out, ids, firstSeen (by slug, from the last good <city>/shows.json).
Unlike Portland, every Ticketmaster event in the radius becomes a row: the
city has no scraped calendars yet, so there is no "covered venues" list to
hold it to. The rooms are named in the venue directory as they appear.
"""
import datetime
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_shows as bs   # noqa: E402  (main() only runs as a script)


def _city(key):
    return importlib.import_module("city_" + key)


def _today():
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date()


_KEYS = re.compile(r"\b(?:[sp]k\.eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}|AIza[0-9A-Za-z_\-]{35}|sk_live_[0-9A-Za-z]{16,}|"
                   r"xox[abpr]-[0-9A-Za-z\-]{10,}|gh[pousr]_[0-9A-Za-z]{30,}|AKIA[0-9A-Z]{16})")


def _slim(ev):
    """Portland's cache slim plus the room's address and ZIP: a city with no
    venue table needs them to place a room on the map."""
    out = bs._tm_slim(ev)
    v = (((ev.get("_embedded") or {}).get("venues")) or [{}])[0]
    out["_embedded"] = {"venues": [{
        "name": v.get("name"), "city": v.get("city"), "state": v.get("state"),
        "address": v.get("address"), "postalCode": v.get("postalCode"), "location": v.get("location")}]}
    if ev.get("classifications"):
        out["classifications"] = ev["classifications"][:1]
    return out


def _vfield(v, k):
    x = v.get(k)
    if isinstance(x, dict):
        return x.get("name") or x.get("line1") or x.get("stateCode") or ""
    return x or ""


def tm_venue_info(city, events):
    """{canonical name: (neighborhood, address)} for every room in the pull, and
    rename each event's venue to its canonical name (in place)."""
    info = {n: (v[0], v[1]) for n, v in city.VENUES.items()}
    for ev in events:
        vs = ((ev.get("_embedded") or {}).get("venues")) or []
        if not vs:
            continue
        v = vs[0]
        name = city.clean_tm_venue(v.get("name") or "")
        if not name:
            continue
        v["name"] = name
        if name in info:
            continue
        line = _vfield(v, "address")
        town = _vfield(v, "city")
        st = (v.get("state") or {}).get("stateCode") if isinstance(v.get("state"), dict) else (v.get("state") or "")
        z = (v.get("postalCode") or "")[:5]
        addr = ", ".join(x for x in (line, town, (st + " " + z).strip()) if x)
        info[name] = (city.neighborhood(name, addr, town, z), addr)
    return info


def aeg_rows(text, today, ids):
    """One AEG venue feed -> rows, venue named from each event's own venue
    title (mapped through ids when the venue id is known)."""
    sv = bs._sv()
    try:
        data = json.loads(text)
    except Exception:
        return []
    by = {}
    for e in data.get("events") or []:
        v = e.get("venue") or {}
        name = ids.get(str(v.get("venueId") or "")) or (v.get("title") or "").strip()
        if name:
            by.setdefault(name, []).append(e)
    out = []
    for name, evs in by.items():
        out += sv._aeg_rows(json.dumps({"events": evs}), today, name, "")
    return out


def run_sources(city, today):
    sv = bs._sv()
    rows = []
    srcs = list(city.SOURCES)
    ids = dict(getattr(city, "AEG_IDS", {}) or {})
    try:
        found = json.load(open(os.path.join(HERE, city.KEY, "probe.json"))).get("aeg_ids") or []
    except Exception:
        found = []
    for vid in sorted(set(list(ids) + [str(x) for x in found])):
        srcs.append({"name": f"AEG feed {vid}", "aeg": vid,
                     "urls": [f"https://aegwebprod.blob.core.windows.net/json/events/{vid}/events.json"]})
    for src in srcs:
        got = []
        for url in src["urls"]:
            try:
                page = sv.fetch_tls(url) if src.get("tls") else sv.fetch(url)
                got += aeg_rows(page, today, ids) if src.get("aeg") else (src["parser"](page, today) or [])
            except Exception as e:
                print(f"  WARN: {src['name']}: {type(e).__name__}: {str(e)[:160]} ({url})")
        print(f"  {src['name']}: {len(got)} shows")
        rows += got
    for r in rows:   # the city's own neighborhood / address for each room
        v = city.VENUES.get(r.get("venue") or "")
        if v:
            if not (r.get("neighborhood") or "").strip(): r["neighborhood"] = v[0]
            if not (r.get("address") or "").strip(): r["address"] = v[1]
            if not (r.get("venueUrl") or "").strip(): r["venueUrl"] = v[2]
    return rows


def hold_missing(rows, today, state):
    """Portland's safety net (scrape_venues.safety_net) for a city: a room whose site blocks or times out
    keeps its last good nights for RETAIN_DAYS. Works on the readers' own rows, before Ticketmaster is
    merged, so TM still fills blanks and dedupes. Returns (rows, new state for <city>/last_good.json)."""
    from collections import Counter
    sv = bs._sv()
    hist = state.get("hist") or {}
    keep, last_good, net = sv.safety_net(rows, state.get("rows") or [], state.get("last_good") or {}, hist, today)
    for v, (n, age) in sorted(net["zero"].items()):
        print(f"  KEPT: {v} -- scraped 0 today; showing {n} from the last good scrape ({age} day(s) ago)")
    for v, (now, avg, extra, age) in sorted(net["partial"].items()):
        print(f"  KEPT: {v} -- scraped {now} (usually ~{avg}); added back {extra} ({age} day(s) ago)")
    for v, age in sorted(net["expired"].items()):
        print(f"  EXPIRED: {v} -- no good scrape in {age} days, its shows dropped; fix the reader")
    hist = {v: list(x) for v, x in hist.items()}
    for v, n in Counter(r.get("venue") or "" for r in rows).items():
        if v and v not in net["partial"]:   # a held night is not learned as normal
            hist[v] = (hist.get(v, []) + [n])[-10:]
    out = [dict(r) for r in rows] + [dict(r) for r in keep]
    return out, {"last_good": last_good, "hist": hist, "rows": [dict(r) for r in out]}


def archive_past(out_dir, feeds, today, city=None):
    """<city>/archive.json: past shows, Portland's add-only archive (Dec 31 2026). feeds: rows lists, newest first;
    a show goes in on its own day, from the feed just built and the one before it. Returns the archived rows."""
    ex = getattr(city, "EXCLUDE_VENUE", None)
    seen, past = set(), []
    for rows in feeds:
        for s in rows:
            slug = bs.make_slug(s)
            if not slug or slug in seen or not s.get("date") or s["date"] > today.isoformat():
                continue
            if ex is not None and ex.search(s.get("venue") or ""):
                continue
            seen.add(slug)
            past.append(s)
    path = os.path.join(out_dir, "archive.json")
    saved, bs.ARCHIVE = bs.ARCHIVE, path
    try:
        bs.archive_past_shows(past, datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    finally:
        bs.ARCHIVE = saved
    return json.load(open(path)).get("shows") or []


def first_seen(shows, prev_path, today):
    """firstSeen by slug from the last good feed; new slugs get today."""
    prev = {}
    try:
        for r in json.load(open(prev_path)).get("shows") or []:
            prev[bs.make_slug(r)] = r.get("firstSeen") or ""
    except Exception:
        pass
    t = today.isoformat()
    for s in shows:
        s["firstSeen"] = prev.get(bs.make_slug(s)) or t


def finish(shows, today, city=None):
    """Portland's cleanup passes, in Portland's order."""
    shows = bs.drop_non_shows(shows)
    # Show kinds (Dec 14 2026, shared with Portland): comedy rooms, comedians
    # known in either city, Ticketmaster's classification, drag, dance
    # parties, talks -> contentType where it is blank.
    nk = bs.show_kinds(shows, others=bs.kind_context(HERE, getattr(city, "KEY", "seattle")))
    if nk:
        print(f"  Show kinds: {dict(nk)}")
    for s in shows:
        if s.get("title"):
            s["title"] = bs.clean_title(s["title"])
        if not (s.get("age") or "").strip():
            s["age"] = bs.detect_age(s.get("title", ""))
    n = bs.tm_resale_links(shows)
    if city is not None:   # a resale (Z) link the learned homes could not replace: the room's own site
        for s in shows:
            if bs._TM_RESALE.search(s.get("venueUrl") or "") and s.get("venue") in city.VENUES:
                s["venueUrl"] = city.VENUES[s["venue"]][2]
                if bs._TM_RESALE.search(s.get("ticketUrl") or ""):
                    s["ticketUrl"] = ""
                n += 1
    if n:
        print(f"  Ticketmaster: {n} resale-only links replaced with the venue's own page")
    bs.apply_ticketers(shows)
    shows = [s for s in shows if (s.get("date") or "") >= today.isoformat()]
    deduped, _coll = bs.dedupe_shows(shows)
    bs.fix_dawn_times(deduped)
    try:
        bs._sv().mark_sold_out(deduped)
    except Exception as e:
        print(f"  WARN: sold-out pass skipped ({type(e).__name__}: {e})")
    deduped.sort(key=lambda s: (s["date"], s.get("venue", ""), s.get("title", "")))
    for i, s in enumerate(deduped, 1):
        s["id"] = i
    return deduped


def public(rows):
    return [{k: v for k, v in s.items()
             if not k.startswith("_") and not (k == "contentType" and not v) and not (k == "actsV" and not v)}
            for s in rows]


def write_pages(city, shows, venues, out_dir, past=()):
    """The city's clean show/venue pages (<base>/show/<slug>/, <base>/venue/<slug>/, tonight/week/weekend hubs),
    with Portland's builder: real link previews for shared shows and a way back into the app.
    past: archived rows; the last year of them keep their pages, like Portland's."""
    import shutil
    import seo_pages
    base = getattr(city, "BASE", "/" + city.KEY)
    sdir, vdir = os.path.join(out_dir, "show"), os.path.join(out_dir, "venue")
    shutil.rmtree(sdir, ignore_errors=True)
    shutil.rmtree(vdir, ignore_errors=True)
    pages = seo_pages.Pages(sdir, vdir, bs.make_slug, bs._venue_slug, bs.clean_title, base=base, city=city.LABEL,
                            region=getattr(city, "REGION", ""), noindex=not getattr(city, "LISTED", True))
    seen, n = set(), 0
    floor = (_today() - datetime.timedelta(days=365)).isoformat()
    for s in list(shows) + [p for p in past if (p.get("date") or "") >= floor]:
        slug = bs.make_slug(s)
        if not slug or slug in seen:
            continue
        seen.add(slug)
        img = (s.get("imageUrl") or "").strip()
        pages.show_page(s, img if img.startswith("http") else bs.DEFAULT_OG_IMAGE)
        n += 1
    nv = 0
    for v in venues:
        name = v.get("name") or ""
        if not name or not bs._venue_slug(name):
            continue
        upcoming = [s for s in shows if s.get("venue") == name]
        img = next((s.get("imageUrl") for s in upcoming if (s.get("imageUrl") or "").startswith("http")), bs.DEFAULT_OG_IMAGE)
        pages.venue_page(v, sorted(upcoming, key=seo_pages.sort_key), img)
        nv += 1
    counts = {}
    for s in shows:
        counts[s.get("venue")] = counts.get(s.get("venue"), 0) + 1
    pages.venue_index(venues, counts)
    t, w, we = pages.hubs(shows)
    print(f"  Pages: {n} show pages, {nv} venue pages; hubs tonight {t}, week {w}, weekend {we} ({base})")
    write_sitemap(out_dir, base, getattr(city, "LISTED", True), skip={bs.make_slug(p) for p in past} - {bs.make_slug(s) for s in shows})


def write_sitemap(out_dir, base, listed, skip=()):
    """<city>/sitemap.xml for search engines (named in robots.txt): the city's front page and every page just
    written, less skip (past shows keep a page for shared links only). An unlisted city gets none, and an old one is
    removed."""
    path = os.path.join(out_dir, "sitemap.xml")
    if not listed:
        if os.path.exists(path):
            os.remove(path)
        return 0
    urls = [f"{base}/"]
    for kind in ("show", "venue"):
        root = os.path.join(out_dir, kind)
        if os.path.exists(os.path.join(root, "index.html")):
            urls.append(f"{base}/{kind}/")
        for slug in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            if not (kind == "show" and slug in skip) and os.path.exists(os.path.join(root, slug, "index.html")):
                urls.append(f"{base}/{kind}/{slug}/")
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        f.writelines(f"  <url><loc>https://rainorshows.com{u}</loc></url>\n" for u in urls)
        f.write("</urlset>\n")
    print(f"  Sitemap: {len(urls)} urls")
    return len(urls)


def _places(city):
    """The words a ticket catalog puts after a room's name in this city: 'Neumos - Seattle', '..., WA'."""
    return (city.LABEL, getattr(city, "REGION", ""))


def link_check(city, shows):
    """Every city, every build (Nick, Dec 31 2026: affiliate links must work in Seattle "and any subsequent
    city"): count the links that pay us and warn when a kind is missing altogether. Austin's test builds had no
    resale links at all and nothing said so."""
    aff = sum(1 for s in shows if s.get("affiliateUrl"))
    res = sum(1 for s in shows if s.get("resaleUrl"))
    print(f"  Affiliate links: {aff} Ticketmaster, {res} Vivid resale, of {len(shows)} shows")
    bs.affiliate_audit(shows)
    warn = []
    tm = sum(1 for s in shows if any(re.search(r"//(www\.)?ticketmaster\.com/", u) for u in bs._primary_links(s)))
    if tm and not aff:
        warn.append(f"{tm} shows sell on Ticketmaster and none has our link")
    if len(shows) >= 50 and not res:
        warn.append("no Vivid resale links (catalog not fetched, or VIVID_ZIPS / VIVID_ALIASES don't fit this city)")
    for w in warn:
        print(f"::warning::{city.LABEL} affiliate links: {w}")
    return warn


def build(key):
    city = _city(key)
    out_dir = os.path.join(HERE, city.KEY)
    os.makedirs(out_dir, exist_ok=True)
    today = _today()
    print(f"{city.LABEL}: build for {today}")
    state_path = os.path.join(out_dir, "last_good.json")
    try:
        state = json.load(open(state_path))
    except Exception:
        state = {}
    rows, state = hold_missing(run_sources(city, today), today, state)
    pulls = [(f"{city.KEY}|music", {"latlong": city.CENTER, "radius": city.RADIUS}),
             (f"{city.KEY}|comedy", {"classification": "comedy", "latlong": city.CENTER, "radius": city.RADIUS})]
    events = bs.tm_fetch_guarded(today, pulls, os.path.join(out_dir, "tm_cache.json"), slim=_slim)
    info = {n: (v[0], v[1]) for n, v in city.VENUES.items()}
    if events:
        info = tm_venue_info(city, events)
        saved = bs._sv().VENUE_INFO
        bs._sv().VENUE_INFO = info
        try:
            m, a, _u = bs.tm_apply(rows, events, today)
        finally:
            bs._sv().VENUE_INFO = saved
        print(f"  Ticketmaster: {len(events)} events -> {m} matched to venue rows, {a} added")
    shows = finish(rows, today, city)
    ex = getattr(city, "EXCLUDE_VENUE", None)
    if ex is not None:
        n0 = len(shows)
        shows = [r for r in shows if not ex.search(r.get("venue") or "")]
        if n0 != len(shows):
            print(f"  Left out: {n0 - len(shows)} show(s) at excluded rooms")
        info = {k: v for k, v in info.items() if not ex.search(k)}
    path = os.path.join(out_dir, "shows.json")
    try:
        prev_rows = json.load(open(path)).get("shows") or []
    except Exception:
        prev_rows = []
    prev_n = len(prev_rows)
    # Same spirit as Portland's build guard: never replace a good feed with a
    # collapsed one (a dead key, an API outage past the cache's 7 days).
    if prev_n >= 50 and len(shows) < 0.5 * prev_n:
        print(f"::warning::{city.LABEL}: {len(shows)} shows vs {prev_n} last time -- not written, last good feed kept")
        return 1
    if not shows and not prev_n:
        print(f"{city.LABEL}: no shows yet (no Ticketmaster key / no feeds answered) -- nothing written")
        return 0
    # Resale links (Vivid via Impact), same as Portland: Picks needs one of our links on a show.
    try:
        _vf = bs.vivid_fetch_feed()
        if _vf:
            bs.VIVID_VENUE_MAP.update(getattr(city, "VIVID_ALIASES", {}))
            _vi = bs.vivid_index(_vf, {r.get('venue') for r in shows}, zips=getattr(city, "VIVID_ZIPS", None),
                                 places=_places(city))
            print(f"  Vivid: {len(_vi)} catalog nights at our rooms -> {bs.vivid_apply(shows, _vi)} resale links")
            _top = sorted(bs.VIVID_UNMATCHED.items(), key=lambda kv: -kv[1])[:30]
            if _top:
                print("  Vivid venues we don't carry (top): " + "; ".join(f"{k} {v}" for k, v in _top))
    except Exception as e:
        print(f"  Vivid skipped ({type(e).__name__}: {e})")
    link_check(city, shows)
    from collections import Counter
    by_src = Counter("ticketmaster" if s.get("_tm") else "venue feed" for s in shows)
    pub = public(shows)
    # Act-level firstSeen + <city>/new-acts.json for band alerts (Portland's pass); the slug pass is the fallback.
    try:
        bs.stamp_acts_first_seen(pub, path, out_path=os.path.join(out_dir, "new-acts.json"))
    except Exception as e:
        print(f"  Act keys skipped ({type(e).__name__}: {e}); firstSeen by slug")
        first_seen(pub, path, today)
    if getattr(city, "PICK_ROOMS", None):
        try:
            bs.mark_pick_candidates(pub, today, rooms=city.PICK_ROOMS)
        except Exception as e:
            print(f"  Picks skipped ({type(e).__name__}: {e})")
    rooms = Counter(s.get("venue") for s in pub)
    venues = []
    for name in sorted(set(info) | set(rooms), key=str.lower):
        nb, addr = info.get(name, ("", ""))
        if not nb or not addr:
            r = next((s for s in pub if s.get("venue") == name), {})
            nb, addr = nb or r.get("neighborhood", ""), addr or r.get("address", "")
        venues.append({"name": name, "neighborhood": nb, "address": addr, "shows": rooms.get(name, 0)})
    gen = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(path, "w") as f:
        json.dump({"generated": gen, "city": city.LABEL, "source": "Ticketmaster + venue feeds",
                   "counts": dict(by_src), "shows": pub}, f, indent=2, ensure_ascii=False)
    with open(state_path, "w") as f:
        json.dump(state, f, indent=1, ensure_ascii=False, default=str)
    with open(os.path.join(out_dir, "venues.json"), "w") as f:
        json.dump({"generated": gen, "city": city.LABEL, "venues": venues}, f, indent=2, ensure_ascii=False)
    past = []
    try:
        past = archive_past(out_dir, [pub, prev_rows], today, city)
    except Exception as e:
        print(f"  WARN: {city.LABEL} archive not updated ({type(e).__name__}: {e})")
    try:
        write_pages(city, pub, venues, out_dir, past)
    except Exception as e:
        print(f"  WARN: {city.LABEL} show/venue pages not written ({type(e).__name__}: {e})")
    print(f"Wrote {len(pub)} {city.LABEL} shows across {len(rooms)} venues ({dict(by_src)}); "
          f"{len(venues)} rooms in venues.json")
    for v, c in rooms.most_common(40):
        print(f"    {c:4d}  {v}")
    return 0


def probe(key):
    """Radius counts, AEG venue ids and page captures -> <city>/probe.json and
    <city>/captures/. Run by the workflow; never fatal."""
    city = _city(key)
    out_dir = os.path.join(HERE, city.KEY)
    cap_dir = os.path.join(out_dir, "captures")
    os.makedirs(cap_dir, exist_ok=True)
    today = _today()
    rep = {"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "center": city.CENTER, "radius": {}}
    from collections import Counter
    for rad in (15, 25, 35):
        evs = []
        for cls in ("music", "comedy"):
            st = {}
            got = bs.tm_fetch(today, classification=cls, latlong=city.CENTER, radius=rad, status=st)
            if st.get("skipped"):
                rep["radius"] = "TM_API_KEY not set"
                break
            evs += [e for e in got if not bs._TM_ADDON.search(e.get("name") or "")]
        if not isinstance(rep["radius"], dict):
            break
        towns = Counter(((((e.get("_embedded") or {}).get("venues")) or [{}])[0].get("city") or {}).get("name", "?") for e in evs)
        rooms = Counter(city.clean_tm_venue(((((e.get("_embedded") or {}).get("venues")) or [{}])[0].get("name") or "")) for e in evs)
        rep["radius"][str(rad)] = {"events": len(evs), "rooms": len(rooms), "towns": dict(towns.most_common(25)),
                                   "top_rooms": dict(rooms.most_common(60))}
        print(f"  radius {rad} mi: {len(evs)} events at {len(rooms)} rooms; towns {dict(towns.most_common(12))}")
    sv = bs._sv()
    aeg, caps = set(), {}
    for name, url in city.CAPTURE:
        try:
            try:
                page = sv.fetch(url)
                how = "plain"
            except Exception:
                page = sv.fetch_tls(url)
                how = "tls"
            page = page if isinstance(page, str) else str(page)
            # Venue pages carry their own map / analytics keys (Tim's Tavern's Mapbox token, Dec 17 2026), and
            # GitHub's push protection refuses a commit holding one. Blank them before the copy is saved.
            page = _KEYS.sub("[key removed]", page)
            with open(os.path.join(cap_dir, name + ".html"), "w") as f:
                f.write(page[:600000])
            ids = set(re.findall(r"aegwebprod\.blob\.core\.windows\.net/json/events/(\d+)", page))
            aeg |= ids
            hints = sorted(set(re.findall(r"(?i)(wp-json/tribe|tribe-events|squarespace|static\.wixstatic|ticketweb\.com|etix\.com|eventbrite\.com|dice\.fm|axs\.com|seetickets\.us|tixr\.com|ticketmaster\.com|spothopperapp|crowdwork|opendate\.io|venuepilot|prekindle|showclix|holdmyticket|rhp-event|turntabletickets|eventim|universe\.com|tockify|google\.com/calendar)", page)))
            caps[name] = {"url": url, "bytes": len(page), "via": how, "hints": [h.lower() for h in hints], "aeg_ids": sorted(ids)}
            print(f"  capture {name}: {len(page)} bytes via {how}; hints {caps[name]['hints']}; aeg {sorted(ids)}")
        except Exception as e:
            caps[name] = {"url": url, "error": f"{type(e).__name__}: {str(e)[:160]}"}
            print(f"  capture {name}: FAILED {caps[name]['error']}")
    rep["aeg_ids"] = sorted(aeg)
    rep["captures"] = caps
    with open(os.path.join(out_dir, "probe.json"), "w") as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    k = sys.argv[1].lower()
    sys.exit(probe(k) if "--probe" in sys.argv else build(k))
