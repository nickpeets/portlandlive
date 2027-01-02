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
import contextlib
import datetime
import importlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import same_names          # noqa: E402
import build_shows as bs   # noqa: E402  (main() only runs as a script)


def _city(key):
    return importlib.import_module("city_" + key)


TZ = "America/Los_Angeles"      # the city's own clock; set from its file's TZ (Seattle has none: Pacific)


def set_clock(city):
    """Dates and UTC feeds follow the city's clock. The shared readers and the page builder keep Pacific as
    their module default (Portland, Seattle); a city elsewhere (Austin, Central) swaps it for this run only."""
    global TZ
    from zoneinfo import ZoneInfo
    import seo_pages
    TZ = getattr(city, "TZ", "America/Los_Angeles")
    import scrape_venues
    # Two copies are loaded: build_shows keeps its own, the city files use the plain import. Both need the zone.
    for sv in (bs._sv(), scrape_venues):
        sv._ASP_PDT = ZoneInfo(TZ)
    seo_pages.PT = ZoneInfo(TZ)
    seo_pages.PT_NAME = TZ
    import fetch_headless
    fetch_headless.TIMEZONE = TZ


def _rendered(url, frames=False):
    """A page whose calendar is drawn by its own script (Timely): read it in the runner's browser."""
    import fetch_headless
    if isinstance(frames, dict):   # the page's own settings: how long to wait, what to press for more
        return fetch_headless.fetch_headless(url, **frames)
    if frames:   # the embedded calendar only: the page around it is large
        page = fetch_headless.fetch_headless(url, settle_s=12, frames=True)
        return page[page.find("<!-- frame "):] if "<!-- frame " in page else ""
    return fetch_headless.fetch_headless(url, settle_s=8, click_next="#timely-next-month-arrow", times=2,
                                         grab=r"timely\.fun/api/calendars/\d+/events\?")   # the posters are only in its data


def _today():
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo(TZ)).date()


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


@contextlib.contextmanager
def city_tables(city):
    """The health code is Portland's (scrape_venues.py). For this block its tables are the city's own: the rooms
    checked and found fine (SHORT_HORIZON_OK, STALE_OK, SEASONAL_VENUES in the city file) and the folder that keeps
    the pages of rooms that need a look, <city>/health/. VENUE_INFO too: Austin's Paramount got Portland's address."""
    sv = bs._sv()
    mine = {"SHORT_HORIZON_OK": getattr(city, "SHORT_HORIZON_OK", {}), "STALE_OK": getattr(city, "STALE_OK", {}),
            "SEASONAL_VENUES": getattr(city, "SEASONAL_VENUES", set()), "LAST_NEW_SEED": {}, "SNAPSHOT_NOTES": {},
            "FETCH_NOTES": {}, "VENUE_PAGES": {}, "_CAPTURES": {}, "CANCELED_KEYS": set(),
            "CAPTURE_DIR": os.path.join(HERE, city.KEY, "health")}
    saved = {k: getattr(sv, k) for k in mine}
    for k, v in mine.items():
        setattr(sv, k, v)
    # The readers look a room's address up by name: here only in the city's own table, never Portland's (Jan 1 2027,
    # Austin's Paramount). The city files import their own copy of scrape_venues, so both are swapped.
    import scrape_venues
    tables = [(m, m.VENUE_INFO) for m in (sv, scrape_venues)]
    for m, _ in tables:
        m.VENUE_INFO = {n: (v[0], v[1]) for n, v in getattr(city, "VENUES", {}).items()}
    try:
        yield sv
    finally:
        for m, t in tables:
            m.VENUE_INFO = t
        for k, v in saved.items():
            setattr(sv, k, v)


def _rooms_of(source):
    """'El Corazon + The Funhouse (calendar)' -> the rooms it reads."""
    return [x.strip() for x in re.sub(r"\s*\([^()]*\)$", "", source).split(" + ")]


def probe_pages(city, now=None):
    """{url: page} the probe step saved less than 90 minutes ago: a hand-started run reads them instead of asking
    the same site twice in a minute (Jazz Alley hung up on the second request every time)."""
    folder = os.path.join(HERE, city.KEY)
    now = now or datetime.datetime.now().astimezone()
    out = {}
    try:
        rep = json.load(open(os.path.join(folder, "probe.json")))
        if abs((now - datetime.datetime.fromisoformat(rep["at"])).total_seconds()) > 5400:
            return out
        for name, c in (rep.get("captures") or {}).items():
            if 0 < (c.get("bytes") or 0) < 600000:
                out[c["url"]] = open(os.path.join(folder, "captures", name + ".html"), encoding="utf-8").read()
    except Exception as e:
        print(f"  note: probe pages not used ({type(e).__name__}: {e})")
    return out


RETRY_WAIT = 20


def _venuepilot(url, account):
    """Every coming event of one VenuePilot account, as one JSON answer (Add-a-Ball, Dec 31 2026)."""
    import requests
    q = ("query($ids:[Int!]!,$from:String!,$page:Int){paginatedEvents(arguments:{accountIds:$ids,startDate:$from,limit:50,page:$page}){"
         "collection{id name date doorTime startTime minimumAge support status ticketsUrl venue{name} "
         "announceImages{highlighted versions{cover{src}}}} metadata{totalPages}}}")
    out, page = None, 1
    while True:
        r = requests.post(url, json={"query": q, "variables": {"ids": [account], "from": _today().isoformat(), "page": page}}, timeout=30)
        r.raise_for_status()
        got = r.json()
        if not (got.get("data") or {}).get("paginatedEvents"):
            raise RuntimeError(f"VenuePilot answered without a list: {str(got)[:120]}")
        if out is None:
            out = got
        else:
            out["data"]["paginatedEvents"]["collection"] += got["data"]["paginatedEvents"]["collection"]
        page += 1
        if page > min(got["data"]["paginatedEvents"]["metadata"].get("totalPages") or 1, 10):
            return json.dumps(out)


def _read(src, url, saved):
    """One page. A dropped connection, a timeout or a flapping refusal gets one more ordinary try after a pause;
    a 404 or a challenge page does not."""
    if url in saved and not src.get("browser"):   # the probe's copy is the plain page, before its script has drawn the list
        return saved[url]
    if src.get("browser"):   # drawn by its own script: the browser has its own waits
        return _rendered(url, src["browser"] if isinstance(src["browser"], dict) else src["browser"] == "frames")
    if src.get("file"):   # a site that turns automatic readers away: its list as read in Chrome, kept in the city's folder
        return open(os.path.join(HERE, src["city"], url), encoding="utf-8").read()
    sv = bs._sv()
    if src.get("venuepilot"):   # the list VenuePilot's widget draws on a room's own page, asked for the way the page asks
        return _venuepilot(url, src["venuepilot"])
    get = sv.fetch_tls if src.get("tls") else sv.fetch
    try:
        return get(url)
    except Exception as e:
        code = getattr(getattr(e, "response", None), "status_code", None) or getattr(e, "status", None)
        if isinstance(e, sv.ChallengeError) or code in (401, 403, 404, 410):
            raise
        time.sleep(RETRY_WAIT)
        if code == 406:   # refused for how the request looks (Neumos, Dec 31 2026): knock the other way
            get = sv.fetch if src.get("tls") else sv.fetch_tls
        page = get(url)
        print(f"  note: {src['name']}: second try worked ({type(e).__name__} on the first)")
        return page


def run_sources(city, today, zero=None, flagged=None):
    """Every reader's rows. zero: filled with (room, why) for a source that gave nothing. flagged: {room: why} whose
    page is kept in <city>/health/ even when it read fine. Run inside city_tables() for either."""
    sv = bs._sv()
    rows = []
    saved = probe_pages(city)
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
        got, page, err = [], None, ""
        if src.get("file"):
            src = dict(src, city=city.KEY)
        may_be_missing = src.get("optional_urls") or ()
        urls = src["urls"](today) if callable(src["urls"]) else src["urls"]
        optional = may_be_missing(today) if callable(may_be_missing) else may_be_missing
        backup = src.get("fallback_urls") or ()
        backup = list(backup(today) if callable(backup) else backup)   # the old door: opened only when the main one gave nothing
        for url in list(urls) + backup:
            if url in backup and got:
                break
            if url in backup:
                print(f"  note: {src['name']}: nothing at its main address, trying {url}")
            try:
                page = _read(src, url, saved)
                if src.get("file") and (today - datetime.date.fromisoformat(json.loads(page)["read"])).days >= 4:
                    err = f"list last read in Chrome on {json.loads(page)['read']}: read it again ({url.replace('.json', '')}_read.js)"
                got += aeg_rows(page, today, ids) if src.get("aeg") else (src["parser"](page, today) or [])
            except Exception as e:
                if url in optional and "404" in str(e):
                    print(f"  note: {src['name']}: {url.rsplit('/', 1)[-1]} not posted yet (404, expected)")
                    continue
                err = f"{type(e).__name__}: {str(e)[:160]}"
                body = getattr(e, "body", "") or getattr(getattr(e, "response", None), "text", "")
                page = page or body
                for v in [src["name"]] + _rooms_of(src["name"]):
                    sv.FETCH_NOTES[v] = err
                print(f"  WARN: {src['name']}: {err} ({url})")
        print(f"  {src['name']}: {len(got)} shows")
        if zero is not None:
            if not got and not src.get("may_be_empty"):
                sv._save_capture(src["name"], page, err)
                zero += [(v, err or "fetched OK but the reader found no events") for v in _rooms_of(src["name"])]
            elif err:   # some pages read, some not: say so, or a missing month looks like a quiet one
                zero += [(v, "part: " + err) for v in _rooms_of(src["name"])]
            if got and flagged:
                sv.save_coverage_captures(flagged, got, page, src["name"])
        rows += got
    for r in rows:   # the city's own neighborhood / address for each room
        v = city.VENUES.get(r.get("venue") or "")
        if v:
            if not (r.get("neighborhood") or "").strip(): r["neighborhood"] = v[0]
            if not (r.get("address") or "").strip(): r["address"] = v[1]
            if not (r.get("venueUrl") or "").strip(): r["venueUrl"] = v[2]
    return rows


PATCHY_DAYS = 3   # a skipped night of a patchy room is held this long after it was last read


def hold_missing(rows, today, state, report=None, patchy=()):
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
    # patchy: rooms whose list comes back with holes on some days ("patchy": True on the source). A night read in
    # the last PATCHY_DAYS and skipped today stays, unless something else is now listed in its slot.
    slot = lambda r: "|".join([r.get("venue") or "", (r.get("date") or "")[:10], r.get("time") or ""])
    today_s, slots = today.isoformat(), {slot(r) for r in rows}
    seen = {k: d for k, d in (state.get("seen") or {}).items() if k.split("|")[1] >= today_s}
    seen.update({slot(r): today_s for r in rows if r.get("venue") in patchy})
    read = {r.get("venue") for r in rows}
    skipped = [r for r in state.get("rows") or [] if r.get("venue") in patchy and r.get("venue") in read
               and r["venue"] not in net["partial"] and (r.get("date") or "") >= today_s and slot(r) not in slots
               and (today - datetime.date.fromisoformat(seen.setdefault(slot(r), today_s))).days <= PATCHY_DAYS]
    for v, n in sorted(Counter(r["venue"] for r in skipped).items()):
        print(f"  KEPT: {v} -- {n} night(s) its list skipped today, held up to {PATCHY_DAYS} days")
    keep = list(keep) + skipped
    if report is not None:
        report.update(net)
    hist = {v: list(x) for v, x in hist.items()}
    for v, n in Counter(r.get("venue") or "" for r in rows).items():
        if v and v not in net["partial"]:   # a held night is not learned as normal
            hist[v] = (hist.get(v, []) + [n])[-10:]
    out = [dict(r) for r in rows] + [dict(r) for r in keep]
    return out, {"last_good": last_good, "hist": hist, "seen": seen, "rows": [dict(r) for r in out]}


def feed_health(city, rows, net, state, old, zero, today, prev_shows=()):
    """The city's shows.json "health": Portland's report (scrape_venues.net_health), so the moderator menu, the
    daily repair task and the coverage checks work the same in every city (Dec 31 2026, Nick: "feed health is the #1
    priority in keeping this thing afloat"). rows: today's own reads, before anything was held. Run inside
    city_tables(). Adds last_new to state."""
    sv = bs._sv()
    seen = dict(old.get("last_new") or {})
    if not seen:   # first run: the newest listing date each room already carries in the feed
        for s in prev_shows:
            v, d = s.get("venue") or "", s.get("firstSeen") or ""
            if v and d > seen.get(v, ""):
                seen[v] = d
    state["last_new"] = sv.update_last_new(seen, old.get("rows") or [], rows, today)
    held = set(net.get("zero") or {}) | set(net.get("expired") or {})
    read = [z for z in zero if z[1].startswith("fetched OK")]
    h = sv.net_health(net, state["last_good"], rows, today, read, sv.FETCH_NOTES, state["last_new"], old.get("hist"))
    h["items"] += [{"venue": v, "kind": "note", "text": f"some of its pages could not be read today ({why[6:]})" if why.startswith("part: ")
                    else f"its page could not be read today ({why})"} for v, why in zero if v not in held and (v, why) not in read]
    return h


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
    bs.apply_title_renames(shows)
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
    fdir = os.path.join(out_dir, "festival")
    shutil.rmtree(fdir, ignore_errors=True)
    with city_festivals(out_dir):
        fests, series = bs.load_festivals(), bs.load_festival_past()
    for f in fests:
        img = (f.get("imageUrl") or "").strip()
        pages.festival_page(f, series.get(f.get("series") or ""), img if img.startswith("http") else bs.DEFAULT_OG_IMAGE)
    counts = {}
    for s in shows:
        counts[s.get("venue")] = counts.get(s.get("venue"), 0) + 1
    pages.venue_index(venues, counts)
    t, w, we = pages.hubs(shows)
    print(f"  Pages: {n} show pages, {nv} venue pages; {len(fests)} festival pages; hubs tonight {t}, week {w}, weekend {we} ({base})")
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
    for kind in ("show", "venue", "festival"):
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


def name_check(city, shows, info):
    """Rooms that share a name with one in another city and still carry its address (same_names.py), for the health report."""
    try:
        every = same_names.rooms(HERE)
        mine = {n: {v[1]} if v[1] else set() for n, v in info.items()}
        for s in shows:
            mine.setdefault(s.get("venue") or "", set()).update({s["address"]} if s.get("address") else ())
        every[city.KEY] = mine
        bad = same_names.wrong_city(every, only=city.KEY)
    except Exception as e:   # noqa: BLE001
        return [{"venue": "Same-name rooms", "kind": "note", "text": f"check did not run ({type(e).__name__}: {e})"}]
    for _c, n, what in bad:
        print(f"::warning::{city.LABEL}: {n} {what}")
    return [{"venue": n, "kind": "note", "text": what} for _c, n, what in bad]


def far_events(city, today, have, cache):
    """Ticketmaster in the towns past the city's radius (FAR_AREAS), only at the rooms its file names (FAR_ROOMS,
    FAR_MAIN); the rest are printed, which is the list to pick the next rooms from. have: event ids already read."""
    areas = getattr(city, "FAR_AREAS", [])
    pulls = [(f"{city.KEY}|far|{town}|{c}", {"classification": c, "latlong": at, "radius": miles})
             for town, at, miles in areas for c in ("music", "comedy")]
    if not pulls:
        return []
    from collections import Counter
    keep, out, left = set(getattr(city, "FAR_ROOMS", ())) | set(getattr(city, "FAR_MAIN", ())), [], Counter()
    for ev in bs.tm_fetch_guarded(today, pulls, cache, slim=_slim):
        v = ((((ev.get("_embedded") or {}).get("venues")) or [{}])[0])
        name = city.clean_tm_venue(v.get("name") or "")
        if ev.get("id") in have:
            continue
        have.add(ev.get("id"))
        if name in keep:
            out.append(ev)
        else:
            left[f"{name} ({_vfield(v, 'city')})"] += 1
    print(f"  Further Out: {len(out)} Ticketmaster events; rooms we don't carry: "
          + "; ".join(f"{k} {n}" for k, n in left.most_common(40)))
    return out


_BZ_SMALL = re.compile(r"(images\.zoogletools\.com/.*?/b%3A)[^/]+")


def big_pictures(shows):
    """Bandzoogle calendars link a 125-200 px copy of each picture; ask its image server for the 1000 px one."""
    for s in shows:
        if "zoogletools" in (s.get("imageUrl") or ""):   # [["resize",[1000,null,{"withoutEnlargement":true,"fit":"outside"}]]]
            s["imageUrl"] = _BZ_SMALL.sub(r"\g<1>W1sicmVzaXplIixbMTAwMCxudWxsLHsid2l0aG91dEVubGFyZ2VtZW50Ijp0cnVlLCJmaXQiOiJvdXRzaWRlIn1dXV0%3D", s["imageUrl"])


def mark_far(city, shows):
    """outOfTown on the shows at the city's faraway rooms: off the everyday feed, under Further Out (Portland's rule,
    Nick, Sep 21 and Dec 31 2026: an hour or more away, and smaller rooms about 20 miles out; big stages stay)."""
    far, n = set(getattr(city, "FAR_ROOMS", ())) | set(getattr(city, "FAR_NEAR", ())), 0
    for s in shows:
        if s.get("venue") in far:
            s["outOfTown"] = True
            n += 1
        else:
            s.pop("outOfTown", None)
    return n


@contextlib.contextmanager
def city_festivals(out_dir):
    """Portland's festival code reading this city's own list (<city>/festivals.json) instead of Portland's."""
    saved, path = bs.FESTIVALS_FILE, os.path.join(out_dir, "festivals.json")
    bs.FESTIVALS_FILE = path
    try:
        yield
    finally:
        bs.FESTIVALS_FILE = saved


def _miles(a, b):
    import math
    x = (b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(x, b[0] - a[0]) * 69.1


def census_spot(address):
    """[lat, lon] of a street address from the US Census geocoder (free, no key), or None."""
    import urllib.parse
    import urllib.request
    q = urllib.parse.urlencode({"address": address, "benchmark": "Public_AR_Current", "format": "json"})
    with urllib.request.urlopen("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q, timeout=15) as r:
        m = ((json.load(r).get("result") or {}).get("addressMatches") or [])
    return [round(m[0]["coordinates"]["y"], 5), round(m[0]["coordinates"]["x"], 5)] if m else None


def write_spots(city, venues, events, path, look=census_spot, limit=200):
    """<city>/venue_geo.json {room: [lat, lon]} for the app's map (Portland's is assets/venue_geo.json, by hand). A room
    keeps the spot it has; a new one is looked up by its street address, then placed where Ticketmaster has it.
    VENUE_SPOTS in the city's file wins over both, for a room neither gets right."""
    try:
        geo = json.load(open(path))
    except Exception:
        geo = {}
    hand = getattr(city, "VENUE_SPOTS", {})
    mid, tm = [float(x) for x in city.CENTER.split(",")], {}
    for ev in events:
        v = (((ev.get("_embedded") or {}).get("venues")) or [{}])[0]
        loc = v.get("location") or {}
        try:
            at = [round(float(loc["latitude"]), 5), round(float(loc["longitude"]), 5)]
        except (KeyError, TypeError, ValueError):
            continue
        tm.setdefault(city.clean_tm_venue(v.get("name") or ""), at)
    missing, asked = [], 0
    for v in venues:
        name, addr = v.get("name") or "", v.get("address") or ""
        if name in hand:
            geo[name] = list(hand[name])
        if name in geo:
            continue
        spot = None
        if re.match(r"\d", addr) and asked < limit:
            asked += 1
            for a in dict.fromkeys((addr, re.sub(r"(?i),?\s*(?:#|suite|ste\.?|unit|building|bldg\.?)\s*[\w-]+(?=,|$)", "", addr))):
                try:
                    spot = spot or look(a)
                except Exception as e:   # noqa: BLE001
                    print(f"  Map: {name}: address lookup failed ({type(e).__name__})")
        if spot and _miles(mid, spot) > 250:
            spot = None
        spot = spot or (tm.get(name) if name in tm and _miles(mid, tm[name]) <= 250 and tm[name] != [0, 0] else None)
        if spot:
            geo[name] = spot
        else:
            missing.append(name)
    with open(path, "w") as f:
        json.dump(dict(sorted(geo.items())), f, indent=0, ensure_ascii=False)
    print(f"  Map: {sum(v['name'] in geo for v in venues)} of {len(venues)} rooms have a spot" + (f"; none for: {', '.join(missing)}" if missing else ""))
    return missing


def hand_rows(out_dir):
    """Shows added by hand, from corrections and new-show emails: <city>/hand_shows.json, a list of rows written
    like the city's shows.json. finish() drops them once they are past; delete a row when the venue lists it."""
    try:
        with open(os.path.join(out_dir, "hand_shows.json")) as fh:
            rows = json.load(fh)
        rows = [dict(r) for r in rows if r.get("title") and r.get("venue") and r.get("date")]
    except FileNotFoundError:
        return []
    except Exception as e:   # noqa: BLE001  (a typo there must never stop the listings)
        print(f"::warning::hand_shows.json not read ({type(e).__name__}: {e})")
        return []
    if rows:
        print(f"  Hand-added shows: {len(rows)}")
    return rows


def build(key):
    city = _city(key)
    set_clock(city)
    out_dir = os.path.join(HERE, city.KEY)
    os.makedirs(out_dir, exist_ok=True)
    today = _today()
    print(f"{city.LABEL}: build for {today}")
    state_path = os.path.join(out_dir, "last_good.json")
    try:
        state = json.load(open(state_path))
    except Exception:
        state = {}
    path = os.path.join(out_dir, "shows.json")
    try:
        prev_rows = json.load(open(path)).get("shows") or []
    except Exception:
        prev_rows = []
    with city_tables(city) as sv:
        sv._reset_captures()
        old, zero, net = state, [], {}
        look = sv.coverage_flagged(old.get("health"))
        for v in sv.audit_venues(old.get("last_good") or {}, today):   # Monday's five rooms to compare by hand
            look.setdefault(v, "audit")
        read = run_sources(city, today, zero, look)
        rows, state = hold_missing(read, today, old, net, {v for s in city.SOURCES if s.get("patchy") for v in _rooms_of(s["name"])})
        health = feed_health(city, read, net, state, old, zero, today, prev_rows)
    pulls = [(f"{city.KEY}|music", {"latlong": city.CENTER, "radius": city.RADIUS}),
             (f"{city.KEY}|comedy", {"classification": "comedy", "latlong": city.CENTER, "radius": city.RADIUS})]
    events = bs.tm_fetch_guarded(today, pulls, os.path.join(out_dir, "tm_cache.json"), slim=_slim)
    events = events + far_events(city, today, {e.get("id") for e in events}, os.path.join(out_dir, "tm_cache_far.json"))
    extra = getattr(city, "ADD_ON", None)   # a seat add-on sold as its own event, which would take the place of the show itself
    if extra is not None:
        events = [e for e in events if not extra.search(e.get("name") or "")]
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
    rows = bs.drop_last_year_rows(bs.drop_wrong_rows(rows), os.path.join(out_dir, "archive.json"), today) + hand_rows(out_dir)
    n = same_names.own_addresses(rows, info)   # a room's address is this city's, whatever its name is elsewhere
    if n:
        print(f"  Addresses: {n} show(s) had another room's address; set to {city.LABEL}'s")
    if hasattr(city, "tidy"):   # a new city's own title rules, before slugs exist
        n0 = len(rows)
        rows = city.tidy(rows)
        print(f"  Tidied titles: {n0} rows -> {len(rows)}")
    shows = finish(rows, today, city)
    ex = getattr(city, "EXCLUDE_VENUE", None)
    if ex is not None:
        n0 = len(shows)
        shows = [r for r in shows if not ex.search(r.get("venue") or "")]
        if n0 != len(shows):
            print(f"  Left out: {n0 - len(shows)} show(s) at excluded rooms")
        info = {k: v for k, v in info.items() if not ex.search(k)}
    with city_festivals(out_dir):   # <city>/festivals.json: each set becomes a show, like Portland's
        bs.festival_apply(shows)
    n = mark_far(city, shows)
    if n:
        print(f"  Further Out: {n} show(s) at {len({s['venue'] for s in shows if s.get('outOfTown')})} rooms")
    # A show keeps its address and saved-show key when its title changes (Portland's guard; every city Dec 31 2026).
    kept = bs.pin_renamed_slugs(shows, prev_rows, today.isoformat())
    if kept:
        print(f"  Addresses kept: {kept} show(s) whose title changed since the last feed")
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
        elif os.environ.get("IMPACT_FTP_USER"):
            bs.vivid_keep(shows, prev_rows, os.path.join(out_dir, "leads.json"), today)
    except Exception as e:
        print(f"  Vivid skipped ({type(e).__name__}: {e})")
    health["items"] += bs.TM_HEALTH + [{"venue": "Affiliate links", "kind": "note", "text": w} for w in link_check(city, shows)]
    state["health"] = health
    for i in health["items"]:
        print("  HEALTH: " + ", ".join(f"{k} {v}" for k, v in i.items() if v not in ("", None)))
    try:
        bs.save_leads(os.path.join(out_dir, "leads.json"), today)
    except Exception as e:
        print(f"  Leads skipped ({type(e).__name__}: {e})")
    from collections import Counter
    by_src = Counter("ticketmaster" if s.get("_tm") else "venue feed" for s in shows)
    big_pictures(shows)
    pub = public(shows)
    # Act-level firstSeen + <city>/new-acts.json for band alerts (Portland's pass); the slug pass is the fallback.
    try:
        bs.stamp_acts_first_seen(pub, path, out_path=os.path.join(out_dir, "new-acts.json"))
    except Exception as e:
        print(f"  Act keys skipped ({type(e).__name__}: {e}); firstSeen by slug")
        first_seen(pub, path, today)
    try:   # shows whose calendar gave no picture: their own page, the band's site... (posters.py)
        import posters
        ov = bs.fetch_show_overrides()   # a poster a moderator set on a show's page wins, as in Portland
        for r in pub if ov else ():
            r["imageUrl"] = ov.get(bs.make_slug(r)) or r.get("imageUrl") or ""
        posters.fill(pub, os.path.join(out_dir, "posters.json"), today, homes={k: v[2] for k, v in city.VENUES.items() if len(v) > 2})
    except Exception as e:
        print(f"  WARN: posters skipped ({type(e).__name__}: {e})")
    if getattr(city, "PICK_ROOMS", None):
        try:
            bs.mark_pick_candidates(pub, today, rooms=city.PICK_ROOMS)
        except Exception as e:
            print(f"  Picks skipped ({type(e).__name__}: {e})")
    health["items"] += name_check(city, pub, info)
    rooms = Counter(s.get("venue") for s in pub)
    venues = []
    for name in sorted(set(info) | set(rooms), key=str.lower):
        nb, addr = info.get(name, ("", ""))
        if not nb or not addr:
            r = next((s for s in pub if s.get("venue") == name), {})
            nb, addr = nb or r.get("neighborhood", ""), addr or r.get("address", "")
        venues.append({"name": name, "neighborhood": nb, "address": addr, "shows": rooms.get(name, 0)})
    try:   # the app's tonight map: one pin per room
        write_spots(city, venues, events, os.path.join(out_dir, "venue_geo.json"))
    except Exception as e:   # noqa: BLE001
        print(f"  WARN: map spots not updated ({type(e).__name__}: {e})")
    with city_festivals(out_dir):
        fests = bs.festival_summaries(pub)
    gen = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(path, "w") as f:
        json.dump({"generated": gen, "city": city.LABEL, "source": "Ticketmaster + venue feeds",
                   "counts": dict(by_src), "health": health, "festivals": fests, "shows": pub}, f, indent=2, ensure_ascii=False)
    try:   # the bar at the top of the site: this city's own news
        with city_festivals(out_dir):
            bs.update_news(pub, venues, today, path=os.path.join(out_dir, "news.json"), city=city.LABEL, far={s["venue"] for s in shows if s.get("outOfTown")})
    except Exception as e:
        print(f"  News skipped ({type(e).__name__}: {e})")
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
    if getattr(city, "LISTED", True):   # its Thursday email (<city>/newsletter/latest.html), once the city is open
        try:
            import newsletter
            newsletter.build(pub, bs.make_slug, HERE, key=city.KEY, label=city.LABEL, base=getattr(city, "BASE", "/" + city.KEY),
                             rooms=getattr(city, "PICK_ROOMS", None))
        except Exception as e:
            print(f"  WARN: {city.LABEL} newsletter not written ({type(e).__name__}: {e})")
        if getattr(city, "TONIGHT_ROOMS", None):   # tonight's picks and their Instagram pictures (<city>/tonight/)
            try:
                import tonight_post
                tonight_post.build_city(city, pub, bs.make_slug, HERE)
            except Exception as e:   # noqa: BLE001
                print(f"  WARN: {city.LABEL} TONIGHT picks not written ({type(e).__name__}: {e})")
    print(f"Wrote {len(pub)} {city.LABEL} shows across {len(rooms)} venues ({dict(by_src)}); "
          f"{len(venues)} rooms in venues.json")
    for v, c in rooms.most_common(40):
        print(f"    {c:4d}  {v}")
    return 0


def probe(key):
    """Radius counts, AEG venue ids and page captures -> <city>/probe.json and
    <city>/captures/. Run by the workflow; never fatal."""
    city = _city(key)
    set_clock(city)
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
    for name, url, *opt in city.CAPTURE:
        try:
            try:
                kind = opt[0] if opt else "plain"
                page = _rendered(url, kind == "frames") if kind in ("browser", "frames") else sv.fetch(url)
                how = kind
            except Exception:
                if opt:   # "plain-only": a site that says no to the plain read is left alone
                    raise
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
