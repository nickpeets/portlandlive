#!/usr/bin/env python3
"""
Parser regression suite: every parser with a captured fixture runs against it
and must produce the counts that were verified by hand when the fixture was
taken. Run before committing any change to scrape_venues.py:

    python3 test_parsers.py

Why this exists. On 2026-09-14 four parsers were rewritten from probe
summaries -- grep counts, class names, snippets -- and every one of them
failed on the live page. Every parser written against a saved copy of the
real HTML worked first time. The fixtures in fixtures/ are those saved
copies. They are the ground truth a parser is built against, and this file
is what catches a later "improvement" that quietly breaks one.

A fixture is a snapshot. The counts below are what the page contained on the
day it was captured, with `today` pinned to that day, so they do not drift as
the venues post new shows. When a venue redesigns its site, capture the new
page, update the count here, and say why in the commit.

The `today` pin matters: parsers that infer a year from a month name, or that
drop past dates, depend on it. Every fixture below was captured on
2026-09-14 or -15 Pacific and is tested as of 2026-09-14.
"""
import datetime, json
import importlib.util
import re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
TODAY = datetime.date(2026, 9, 14)

spec = importlib.util.spec_from_file_location("sv", os.path.join(HERE, "scrape_venues.py"))
sv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sv)
sv.EVENT_PAGE_FILL = False   # fixtures never touch the network


# A regression suite must never touch the network, or it is testing the
# venue's website rather than the parser. Some parsers paginate on their
# own (parse_portland5 fetches ?page=1..20 and stops on the first error),
# so with network available they return the whole live calendar and the
# count is different every day. Stub the fetchers: anything that reaches
# for the network gets an error, which paginating parsers treat as
# "last page" and fall back to the fixture alone.
def _no_network(url, *a, **k):
    raise RuntimeError(f"test_parsers: network disabled ({url})")


sv.fetch = _no_network
sv.SD_RETRY_PAUSE_S = 0
import fetch_headless as _fh0
_fh0.fetch_headless_capture = _no_network   # Barrel Room's series pages (Dec 21 2026)


class _NoNetSession:
    """requests.Session stand-in: the Wix readers open their own session."""
    cookies = {}
    def get(self, url, *a, **k): _no_network(url)
    def post(self, url, *a, **k): _no_network(url)


sv.requests.Session = _NoNetSession
if hasattr(sv, "fetch_headless"):
    sv.fetch_headless = _no_network


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8", errors="replace") as f:
        return f.read()


# (fixture file, parser, expected row count, {field: count of rows where it is set}, note)
#
# Row counts are the parser's full output on the fixture BEFORE the 90-day
# horizon filter that scrape() applies -- i.e. everything the page carried,
# including recent past shows the venue left up. Field counts are the number
# of rows with that field non-empty; they pin the extraction quality that was
# verified by hand, not just that "something" parsed.
CASES = [
    ("roseland.html",          sv.parse_mammoth,        47, {"time": 47, "age": 46, "imageUrl": 47},  "RHP; age + poster via URL map; time past the old 60-elem cap"),
    ("hawthorne-events.html",  sv.parse_mammoth,        61, {"time": 61, "age": 61, "imageUrl": 61},  "RHP; Hawthorne Lounge label; titles must not double"),
    ("dantes.html",            sv.parse_dantes,         48, {"time": 48, "ticketUrl": 48, "imageUrl": 48}, "TicketWeb; time and poster one level above .tw-name"),
    ("jlr.html",               sv.parse_jacklondonrevue, 56, {"age": 32, "ticketUrl": 56},  "two-fragment merge; age in .tw-description"),
    ("den-events.json",        sv.parse_den,  23, {"time": 23, "imageUrl": 23, "ticketUrl": 18, "age": 21}, "Squarespace events JSON; genre tag dropped; Eventim tickets; 21+ from the body"),
    ("star-theater.html",      sv.parse_startheater,    50, {"time": 50, "ticketUrl": 50},  "TicketWeb .tw-section"),
    ("rose-quarter.html",      sv.parse_rosequarter,    25, {"time": 23, "imageUrl": 25},   "time from .card-date-time, skipping w-condition-invisible; poster is the card img"),
    ("portland5.html",         sv.parse_portland5,      10, {"time": 7},                    "time from .teaser__body next to the date"),
    ("kenton.html",            sv.parse_kentonclub,     16, {"time": 0},                    "plain-text <p> list; 'No Music' day skipped; no times published"),
    ("spare-room-sept2026.html", sv.parse_spareroom,    15, {"time": 0},                    "monthly <li> list; karaoke/bingo skipped except Karaoke From Hell (live band; Nick's call)"),
    ("switchback-events.ics",  sv.parse_switchback,     30, {"time": 30},                   "iCal; 'Live Music:' filter; UTC -> Pacific"),
    ("switchback-music.ics",   sv.parse_switchback,      5, {"time": 5},                    "iCal; 🎵 marker; World Cup excluded"),
    ("switchback-music-nov2026.ics", sv.parse_switchback, 50, {"time": 46, "imageUrl": 13, "age": 24, "price": 24, "about": 21}, "Music Calendar, plain act names (Nov 2026); World Cup / Co Op / open mic out; Drive poster thumbnails; blurb"),
    ("alberta-rose.html",      sv.parse_albertarose,    80, {"imageUrl": 80},              "RHP; poster via URL map; multi-night runs one row per night (Nov 19 2026: was 51, runs skipped)"),
    ("alberta-rose-series.html", sv.parse_albertarose,   5, {"time": 5},                    "The Next Waltz: 4 nights from .rhp-event-series-dates (Sun 5 PM), plus a single-date card"),
    ("holocene.html",          sv.parse_holocene,       60, {"imageUrl": 60},              "RHP (Elementor); poster via URL map"),
    ("mississippi-studios.html", sv.parse_msstudios,    30, {"imageUrl": 30},              "etix; poster is cdn.etix.com img in .event__inner, two above the h2"),
    ("showdown.html",          sv.parse_showdown,       10, {"time": 10, "age": 10, "imageUrl": 10, "ticketUrl": 10}, "TicketWeb; page one of seven (network stubbed, so no pagination here)"),
    ("mississippi-pizza.html",  sv.parse_mississippipizza, 34, {"imageUrl": 34, "age": 34},   "RHP; poster via URL map; age from eventAgeRestriction"),
    ("bunkbar.html",           sv.parse_bunkbar,        10, {"imageUrl": 10, "time": 10, "age": 3}, "Next.js cards; poster unwrapped from /_next/image?url=; age only where the card says it"),
    ("nofun-events.html",      sv.parse_nofun,  46, {"time": 46, "age": 46, "imageUrl": 24}, "Squarespace event list (HTML; the JSON endpoint serves an error page); karaoke/trivia/closed skipped; trailing TBA stripped"),
    ("strum.html",              sv.parse_strum,          4, {"time": 4, "age": 4},       "HTML table; year inferred, times are PM, workshops and package rows skipped"),
    # Sep 17 2026 batch -- structured feeds captured from the Codespace on 2026-09-16 Pacific.
    ("wilfs-tribe.json",        sv.parse_wilfs,          37, {"time": 37, "imageUrl": 37, "age": 7}, "Events Calendar REST; jazz nightly; Closed-for-holiday rows skipped"),
    ("stoller-tribe.json",      sv.parse_stoller_newberg, 21, {"time": 21, "imageUrl": 21, "contentType": 1}, "Tribe REST (categories=newberg); wine club/karaoke/trivia/cornhole/bingo skipped; 'Live Music with' stripped; Comedy Night tagged"),
    ("albertaabbey-home-dec2026.html", sv.parse_albertaabbey, 2, {"time": 2, "imageUrl": 2, "ticketUrl": 2, "price": 1}, "RHP homepage widget after the move off Squarespace (runner capture 2026-12-01); Etix/TicketSpice CTA; year inferred"),
    ("albertaabbey-sq.json",    sv.parse_albertaabbey,  27, {"time": 27, "imageUrl": 27, "contentType": 17}, "Squarespace JSON; wine classes and the jury game skipped; SAW parody tagged comedy"),
    ("scout-sq.json",           sv.parse_scout,          14, {"time": 14, "imageUrl": 14},  "Squarespace JSON; 'Live Music:' rows only, prefix stripped; tastings out"),
    ("ridgefieldcraft-sq.json", sv.parse_ridgefieldcraft, 12, {"time": 12, "contentType": 3}, "Squarespace JSON; 'Live Music /' stripped; comedy open mic tagged; trivia and cribbage out"),
    ("oldliberty-sq.json",      sv.parse_oldliberty,      4, {"time": 4, "contentType": 3}, "Squarespace JSON; stand-up tagged comedy; burlesque left to the classifier"),
    ("wildhare.ics",            sv.parse_wildhare,       21, {"time": 21, "age": 21},       "Google iCal; one-off bands only (trivia/bingo are RRULEs); '(OC)' stripped; UTC -> Pacific"),
    ("tigardville-sh.json",     sv.parse_tigardville,    15, {"time": 15},                  "SpotHopper; food-holiday promos skipped; duplicate DJ Tony row collapsed"),
    ("chehalemvalley-sh.json",  sv.parse_chehalemvalley,  5, {"time": 5, "imageUrl": 5},    "SpotHopper; only 'Live Music' rows, act read from the text; poster from linked.images"),
    ("curious-cw.json",         sv.parse_curious, 158, {"time": 158, "imageUrl": 158, "contentType": 158}, "Crowdwork; every date expanded; improv jams skipped; all tagged comedy"),
    ("kickstand-cw.json",       sv.parse_kickstand, 105, {"time": 105, "imageUrl": 105, "contentType": 105}, "Crowdwork; per-date name/poster overrides; jams and the writers' meetup skipped"),
    # Sep 17 2026 batch 3 -- HTML pages captured from the Codespace on 2026-09-16 Pacific.
    ("turnturnturn.html",       sv.parse_turnturnturn,   24, {"time": 22, "imageUrl": 24, "age": 22}, "hand-typed WordPress media-text blocks; date line found in any paragraph; undated weekly series skipped"),
    ("offbeat.html",            sv.parse_offbeat,        10, {"time": 10, "imageUrl": 10, "age": 10}, "Astro cards; '9/19 ' title prefix stripped; all-ages from the age-policy line"),
    ("siren.html",              sv.parse_siren,          13, {"time": 13, "imageUrl": 12, "contentType": 13}, "Weebly headings in document order: date heading, show heading, ticket button; cancelled skipped; all comedy"),
    ("walters.html",            sv.parse_walters,  14, {"time": 14, "imageUrl": 14},     "City of Hillsboro Granicus tiles; puppetry, circus and dance-only nights skipped"),
    ("chehalemcc.html",         sv.parse_chehalemcc,  13, {"time": 13, "imageUrl": 13, "contentType": 4}, "Squarespace carousel; 'October 16 & 17' makes two rows; early-bird slide skipped; comedy/vaudeville tagged"),
    ("trinity.html",            sv.parse_trinity,        17, {"time": 17, "imageUrl": 17},   "Wix Events, all three widgets from the warmup blob; worship services skipped"),
    ("corner14.html",           sv.parse_corner14,        6, {"time": 6, "imageUrl": 6},     "Wix Events warmup; trivia skipped"),
    ("bluediamond-tribe.json",  sv.parse_bluediamond,  50, {"time": 50, "imageUrl": 50, "age": 50}, "Tribe REST, per_page=100; weekly regulars dominate the listing, Fri/Sat one-offs posted nearer the date (captured 2026-09-20)"),
    ("swandive-sq.json",        sv.parse_swandive,       22, {"time": 22, "imageUrl": 22},          "Squarespace events at /events-2-1 (captured 2026-09-21)"),
    ("vinoveritas-sq.json",     sv.parse_vinoveritas,     4, {},                                    "Squarespace events at /events; nothing upcoming at capture (2026-09-21) -- recent past rows come back so health reads quiet (Nov 1 2026)"),
    ("firkin-tribe.json",       sv.parse_firkin,          0, {},                                    "Tribe REST; empty at capture (2026-09-21)"),
    ("lyonsden-sq.json",        sv.parse_lyonsden,        2, {"time": 2},                         "Squarespace events (captured 2026-09-21)"),
    ("birchstreet.html",        sv.parse_birchstreet,     9, {"time": 9},                         "hand-typed lineup page (captured 2026-09-21)"),
    ("montavilla.html",         sv.parse_montavilla,      1, {},                                  "homepage lineup ends 9/19; suite clock 9/14"),
    ("winona.ics",              sv.parse_winona,          3, {"time": 3},                         "Events Manager ics, allow-list keeps ceili + square dances (captured 2026-09-21)"),
    ("cascade-mcdonald-theatre.html",      sv.parse_mcdonald,   20, {"time": 20, "imageUrl": 20, "age": 20}, "Cascade Tickets RHP page (captured 2026-09-21)"),
    ("cascade-cuthbert-amphitheater.html", sv.parse_cuthbert,    2, {"time": 2},                         "Cascade Tickets RHP page, season's tail (captured 2026-09-21)"),
    ("cascade-mcmenamins-lolas-room.html", sv.parse_lolasroom,   5, {"time": 5, "age": 5},               "Cascade Tickets RHP page (captured 2026-09-21)"),
    ("wowhall-tribe.json",      sv.parse_wowhall,        23, {"time": 23, "imageUrl": 23},       "Tribe REST; classes, meetings and talks dropped (captured 2026-09-21)"),
    ("olsenrun-products.json",  sv.parse_olsenrun,       12, {"time": 12, "imageUrl": 12, "contentType": 10, "price": 12, "age": 5}, "Shopify products: one row per date and time; gift card out; tribute band left to the classifier (trimmed from the live list, 2027-01-01)"),
    ("lavernes.html",           sv.parse_lavernes,        5, {"time": 5, "age": 5, "imageUrl": 5},  "hand-typed Squarespace page (past rows returned too since Sep 25 2026; the loop drops them): h2 title + 'Day, Month Nth | 8pm | 21+ | $' line; poster in the neighbouring image block; TICKETS button link (captured 2026-09-19)"),
    ("helium.html",             sv.parse_helium, 255, {"time": 255, "imageUrl": 255, "contentType": 255}, "JSON-LD Place.Events on the homepage; UTC -> Pacific; Special Event/Helium Presents prefixes dropped; Neon Room sets tagged; all comedy (captured 2026-09-18)"),
    ("haymaker.html",           sv.parse_haymaker,      20, {"time": 20, "imageUrl": 20}, "Squarespace event list (shared reader with No Fun); comedy nights kept for the comedy bin"),
    ("kellys-shows.html",      sv.parse_kellys_olympian,  47, {"time": 47, "imageUrl": 47}, "rebuilt site Oct 27 2026: /shows articles, no year (inferred); postponed skipped; Eventbrite ticketUrl; captured 2026-10-28"),
    ("process.html",            sv.parse_process,        6, {"time": 4, "age": 6},       "Webflow schedule; event -- artists; RA ticket links; year inferred"),
    ("realm-events.html",       sv.parse_realm,         34, {"imageUrl": 34, "age": 34}, "Elementor event list via the TLS tier; multi-night runs split per night"),
    ("barrel-room.html",        sv.parse_barrelroom,     6, {"time": 6, "imageUrl": 6},  "Eventbrite organizer page: upcomingEvents JSON; mailing-list entries skipped"),
    ("headliners-tribe.json",   sv.parse_headliners,    29, {"time": 29, "imageUrl": 29, "age": 28}, "Tribe REST page 1 (network stubbed, so no page 2); weekly karaoke/cornhole skipped"),
    ("prax-upcoming.html",      sv.parse_prax,           3, {"time": 3, "imageUrl": 2},  "PRAx Corvallis (Dec 15 2026): Drupal cards; year inferred or read; RESCHEDULED: dropped from titles; cancelled/student/film skipped"),
    ("reser-tribe.json",        sv.parse_reser,          4, {"time": 4, "imageUrl": 4},  "Tribe REST; kept by the venue's own Concert/Dance categories, not keywords"),
    ("armory-sq.json",          sv.parse_armory,         4, {"time": 4, "imageUrl": 4, "age": 4}, "Squarespace events; age from the body, not the 21+ bar line (captured 2026-09-29)"),
    ("talentclub.html",         sv.parse_talentclub,    16, {"time": 16, "imageUrl": 16, "age": 16, "contentType": 2}, "Elementor loop; venue's own live-music/comedy categories; room is 21+ (captured 2026-09-29)"),
    ("britt-events.html",       sv.parse_britt,          1, {"time": 1, "imageUrl": 1},  "Pavilion tiles only, grid+calendar deduped, year inferred; off-site events dropped (captured 2026-09-29)"),
]

# Pages that were captured and examined but publish NO listing data the
# parser can use. Kept as fixtures so the negative finding is reproducible
# and nobody re-investigates from scratch.
NEGATIVE = [
    ("twilight.html", "no times on the listing (title + flyer + link only)"),
    ("nova.html",     "no times on the listing"),
    ("aladdin.html",  "no age on the listing; every card links only to etix.com"),
    ("laurelthirst.html", "EventON renders the calendar by AJAX; this HTML is the shell. The real case is laurelthirst-sept2026.html below, fed through a stubbed _laurel_month"),
    ("tomorrows-verse.html", "Wix; events come from the JSON API, not this HTML -- the warmup blob has mainImage, the API tier fieldset did not"),
    ("britt-event.html", "one britt.org show page (Jim Gaffigan); _britt_is_comedy() reads it -- checked below"),
    ("portland5-detail.html", "one portland5.com event page: dt/dd pairs for age and doors, og:image poster; _p5_detail() reads it, exercised in the enrichment path"),
]



def dec25_repair_check():
    """Dec 25 2026 auto-repair: (1) a may_be_empty TLS source stops after a
    handshake that READ an empty page, but a walled one still gets the
    browser, and a browser page that reads empty ends it quietly (no retry
    round) -- the Elks' lodge feed, captured on the runner; (2) a walled
    source with walled_alt reads its second door (Hopworks -> Eventbrite),
    trivia skipped, held titles kept; (3) the Armory names a non-JSON page."""
    import fetch_headless as _fh
    today = datetime.date(2026, 12, 25)
    elks = [x for x in sv.SOURCES if x["name"].startswith("Vancouver Elks")][0]
    cap = load("elks-tribe-dec2026.html")
    body = cap[cap.index("{"):]
    calls = []
    _rt, _rhj, _rf = sv.fetch_tls, _fh.fetch_headless_json, sv.fetch
    _pause, sv.TLS_RETRY_PAUSE_S = sv.TLS_RETRY_PAUSE_S, 0
    try:
        def _ok(url, timeout=30, impersonate="chrome"):
            calls.append(impersonate); return body
        sv.fetch_tls = _ok
        _fh.fetch_headless_json = lambda h, u, headed=False: calls.append("browser") or json.loads(body)
        a = sv.tls_rows(elks, elks["urls"][0], today)
        calls_a = list(calls); calls.clear()
        def _wall(url, timeout=30, impersonate="chrome"):
            calls.append(impersonate); raise sv.ChallengeError("One moment, please")
        sv.fetch_tls = _wall
        b = sv.tls_rows(elks, elks["urls"][0], today)
        calls_b = list(calls); calls.clear()
        hw = [x for x in sv.SOURCES if x["name"].startswith("Hopworks")][0]
        _real_held = sv._held_rows
        sv._held_rows = lambda v: [{"venue": "Hopworks Brewery", "date": "2027-01-16", "title": "Max Putnam, Dalton Huxley",
                                    "imageUrl": "https://popmenucloud.example/p.jpg"}]
        _fh_hl = _fh.fetch_headless
        _fh.fetch_headless = lambda url, headed=False: calls.append("browser") or "<title>Just a moment...</title>"
        sv.fetch = lambda url, *a, **k: load("hopworks-eventbrite-dec2026.html") if "eventbrite" in url else _no_network(url)
        sv.FETCH_NOTES.pop(hw["name"], None)
        c = sv.tls_rows(hw, hw["urls"][0], today)
        note_c = sv.FETCH_NOTES.get(hw["name"], "")
        sv._held_rows = _real_held
        _fh.fetch_headless = _fh_hl
    finally:
        sv.fetch_tls, _fh.fetch_headless_json, sv.fetch, sv.TLS_RETRY_PAUSE_S = _rt, _rhj, _rf, _pause
    titles = {r["date"]: r["title"] for r in c}
    bad = []
    if a != [] or calls_a != ["chrome", "safari"]:
        bad.append(f"elks read: {a} calls {calls_a}")
    if b != [] or calls_b != ["chrome", "safari", "browser"]:
        bad.append(f"elks walled: {b} calls {calls_b}")
    if len(c) != 11 or "2026-12-31" in titles or titles.get("2027-01-16") != "Max Putnam, Dalton Huxley" \
            or titles.get("2027-01-10") != "Josh Cole" or any(r["venue"] != "Hopworks Brewery" or r["age"] for r in c) \
            or sum(1 for r in c if r["imageUrl"]) < 5 or not all(r["time"].endswith("PM") for r in c) \
            or "walled; 11 rows from eventbrite.com" not in note_c:
        bad.append(f"hopworks alt: {len(c)} rows {titles} note {note_c!r}")
    # Second pass: Popmenu nights + Eventbrite nights on dates Popmenu lacks.
    pm = "".join(f"<section><h2>{d} - {n}</h2><p>{t}</p></section>" for d, n, t in [
        ("dec 27", "front porch swingers", "4-6PM"), ("jan 7", "the illa", "7-9PM"), ("jan 8", "mark macminn", "8-10PM"),
        ("jan 9", "cody weathers & the men your mama warned you about", "8-10PM"), ("jan 15", "moon music", "8-10PM"),
        ("jan 16", "max putnam, dalton huxley", "7-9PM"), ("jan 17", "gabe hess", "4-6PM")])
    _rf2 = sv.fetch
    _real_held = sv._held_rows
    sv._held_rows = lambda v: []
    sv.fetch = lambda url, *a, **k: load("hopworks-eventbrite-dec2026.html") if "eventbrite" in url else _no_network(url)
    try:
        sup = sv.parse_hopworks("<html><body>" + pm + "</body></html>", today)
    finally:
        sv.fetch, sv._held_rows = _rf2, _real_held
    plain = sv.parse_hopworks("<html><body>" + pm + "</body></html>", today)
    sd = sorted(r["date"] for r in sup)
    if len(plain) != 7 or len(sup) != 11 or len(set(sd)) != 11 or not {"2027-01-10", "2027-01-21", "2027-01-23"} <= set(sd) \
            or [r["title"] for r in sup if r["date"] == "2027-01-16"] != ["Max Putnam, Dalton Huxley"]:
        bad.append(f"hopworks supplement: plain {len(plain)} sup {len(sup)} {sd}")
    arm_html = ('<html><head><title>Live music in Ashland, Oregon | Live at the Armory</title></head><body>'
                '<article class="eventlist-event"><h1 class="eventlist-title"><a href="/calendar-of-events/whitey">Whitey Morgan and The 78\'s</a></h1>'
                '<time class="event-date" datetime="2027-02-25">Thursday, February 25, 2027</time>'
                '<time class="event-time-localized-start">8:00 PM</time><img data-src="https://images.squarespace-cdn.com/w.jpg"/>'
                '<div class="eventlist-excerpt">All Ages</div></article></body></html>')
    ar = sv.parse_armory(arm_html, today)
    if len(ar) != 1 or ar[0]["date"] != "2027-02-25" or ar[0]["time"] != "8:00 PM" or not ar[0]["imageUrl"] \
            or ar[0]["venue"] != "Ashland Armory" or "liveatthearmory.com/calendar-of-events/whitey" not in ar[0]["venueUrl"]:
        bad.append(f"armory html: {ar}")
    if any("@" in r["title"] for r in sup + c):
        bad.append("hopworks: '@ Hopworks Brewery' suffix kept")
    # The rebuilt (Astro) Armory site, as the runner captured it Dec 25.
    ast = sv.parse_armory(load("armory-astro-dec2026.html"), today)
    want = [("2026-12-31", "NYE 2027 at the Armory!", "8:00 PM"), ("2027-02-25", "Whitey Morgan and The 78's", "8:00 PM"),
            ("2027-02-26", "High Step Society & MarchFourth", "8:00 PM"), ("2027-03-03", "Dirtwire: Zodiac Tour", "8:00 PM")]
    if [(r["date"], r["title"], r["time"]) for r in ast] != want or not all(r["imageUrl"].startswith("https://www.liveatthearmory.com/images/") for r in ast) \
            or not all(r["age"] == "all-ages" and r.get("ticketUrl") and r.get("price") for r in ast) or ast[2]["price"] != "$35 adv / $40 door":
        bad.append(f"armory astro: {[(r['date'], r['title'], r['time'], r.get('price')) for r in ast]}")
    try:
        sv.parse_armory("<html><head><title>Website Expired</title></head></html>", today)
        bad.append("armory: no raise on HTML")
    except ValueError as e:
        if "Website Expired" not in str(e):
            bad.append(f"armory: {e}")
    if bad:
        print("  FAIL dec25 repair                 " + " | ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec25 repair                  Elks lodge feed quiet (read -> stop; walled -> browser -> stop); Hopworks walled -> Eventbrite 11 nights, trivia out, held title kept; Popmenu + 4 Eventbrite-only nights; Armory's rebuilt site 4 nights (posters, times, age, price, tickets), else names the page")


def tribe_pages_check():
    # Dec 14 2026 Monday spot audit: Aurora Vineyards' Tribe API caps
    # per_page at 50 and said total 167 / 4 pages, but _tribe_rows read
    # page 1 only (feed stopped Mar 18). Page 1 is the runner's capture;
    # pages 2 and 3 are built from its own events in the exact markup.
    import copy
    p1 = load("aurora-tribe-p1-dec14.json")
    d1 = json.loads(p1)
    live = [e for e in d1["events"] if "LIVE at Aurora" in e["title"]][:3]
    p2e = []
    for i, e in enumerate(live):
        e = copy.deepcopy(e)
        e["start_date"] = "2027-04-%02d 17:00:00" % (2 + i)
        e["url"] = e["url"].rstrip("/") + "-apr%d/" % i
        p2e.append(e)
    p3e = copy.deepcopy(live[:1])
    p3e[0]["start_date"] = "2029-01-01 17:00:00"   # past the 730-day window (Dec 15 2026)
    p2 = json.dumps({"events": p2e, "next_rest_url": "https://avwine.com/wp-json/tribe/events/v1/events/?page=3"})
    p3 = json.dumps({"events": p3e, "next_rest_url": "https://avwine.com/wp-json/tribe/events/v1/events/?page=4"})
    asked = []
    def _f(u, *a, **k):
        asked.append(u)
        return p2 if "page=2" in u else p3
    today = datetime.date(2026, 12, 14)
    _of = sv.fetch
    try:
        base = sv.parse_aurora(p1, today)          # network stubbed -> page 1 only
        sv.fetch = _f
        rows = sv.parse_aurora(p1, today)
    finally:
        sv.fetch = _of
    apr = sorted(r["date"] for r in rows if r["date"].startswith("2027-04"))
    ok = (len(base) == 33 and max(r["date"] for r in base) == "2027-03-18"
          and len(rows) == 36 and apr == ["2027-04-02", "2027-04-03", "2027-04-04"]
          and not any(r["date"] >= "2029" for r in rows)
          and len(asked) == 2 and "page=2" in asked[0] and "page=3" in asked[1]
          and all(r["imageUrl"] and r["time"] for r in rows if r["date"].startswith("2027-04")))
    if not ok:
        print(f"  FAIL tribe pages                  base={len(base)} rows={len(rows)} apr={apr} asked={asked}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tribe pages                   Aurora page 1 (33 to Mar 18) + next_rest_url pages to the horizon; stops past it")

def mm_retry_check():
    # Dec 15 2026 daily auto-repair: Music Millennium read 0 rows on the
    # scheduled build a run after reading 10; the page the web reader saw
    # that morning was the usual table. First empty read -> one windowed
    # retry; both empty -> the page is kept for og/health/. Markup is the
    # store's InStore table: <th> date row, <td colspan=4> title, /Event/N row.
    good = ("<table><tr><th>Tuesday, December  15</th><td></td></tr>"
            "<tr><td colspan='4'>Swervedriver Autograph Session</td></tr>"
            "<tr><td><a href='/Event/65195'>INFO</a></td></tr>"
            "<tr><th>Saturday, January 9</th></tr>"
            "<tr><td colspan='4'>White Lightning Company In-Store Performance + Signing</td></tr>"
            "<tr><td>Music Millennium</td><td><a href='/Event/65210'>INFO</a></td></tr></table>")
    blank = "<html><head><title>Music Millennium</title></head><body></body></html>"
    calls = []
    def f1(url, wait_s=30, headed=False):
        calls.append(headed)
        return blank if not headed else good
    today = datetime.date(2026, 12, 15)
    sv.EARLY_STOP_PAGES.pop("Music Millennium", None)
    rows = sv.parse_musicmillennium(None, today, fetcher=f1, pause_s=0)
    ok1 = (calls == [False, True] and [r["date"] for r in rows] == ["2026-12-15", "2027-01-09"]
           and rows[0]["venueUrl"].endswith("/Event/65195")
           and "Music Millennium" not in sv.EARLY_STOP_PAGES)
    def f2(url, wait_s=30, headed=False):
        if headed:
            e = Exception("challenge"); e.page_html = "<title>Access Denied</title>"; raise e
        return blank
    rows2 = sv.parse_musicmillennium(None, today, fetcher=f2, pause_s=0)
    kept = sv.EARLY_STOP_PAGES.pop("Music Millennium", "")
    ok2 = rows2 == [] and "Access Denied" in kept and "window: Exception" in sv.FETCH_NOTES.get("Music Millennium", "")
    if not (ok1 and ok2):
        print(f"  FAIL music millennium retry      calls={calls} rows={rows} kept={kept[:60]!r}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   music millennium retry        empty read -> windowed retry; both empty -> page kept for og/health")

def wonder_rhp_check():
    # Dec 17 2026 daily auto-repair: Wonder Ballroom scraped 0 (held by the
    # safety net). wonderballroom.com moved to the RHP events theme -- cards
    # dated "Sat, Jan 09" under "January 2027" month separators, no year in
    # the date -- and the old reader wanted "Jan 9, 2027". Fixture is the page
    # the runner saved to og/health/ that morning.
    rows = sv.parse_wonder(load("wonder-rhp-dec2026.html"), datetime.date(2026, 12, 17))
    first = rows[0] if rows else {}
    ok = (len(rows) == 29 and first.get("date") == "2027-01-09"
          and first.get("title", "").startswith("Earlybirds Club")
          and first.get("time") == "6:00 PM" and first.get("age") == "21+"
          and "etix.com" in first.get("venueUrl", "")
          and all(r["imageUrl"] and r["time"] for r in rows)
          and rows[-1]["date"] == "2027-06-18"
          and [r["date"] for r in rows] == sorted(r["date"] for r in rows))
    if not ok:
        print(f"  FAIL wonder rhp                   {len(rows)} rows, first {first}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   wonder rhp                    {len(rows)} rows Jan 9 -> Jun 18 2027, all with poster + time")

def main():
    fails = 0
    print(f"parser regression -- {len(CASES)} cases, today pinned to {TODAY}\n")
    for fname, parser, want_n, fields, note in CASES:
        try:
            rows = parser(load(fname), TODAY)
        except Exception as e:
            print(f"  FAIL {fname:28s} raised {type(e).__name__}: {e}")
            fails += 1
            continue
        got_n = len(rows)
        problems = []
        if got_n != want_n:
            problems.append(f"rows {got_n} != {want_n}")
        for field, want in fields.items():
            got = sum(1 for r in rows if (r.get(field) or "").strip())
            if got != want:
                problems.append(f"{field} {got} != {want}")
        # Invariants that hold for every parser.
        empty_titles = sum(1 for r in rows if not (r.get("title") or "").strip())
        if empty_titles:
            problems.append(f"{empty_titles} empty title(s)")
        junk = [r["title"] for r in rows if " end event" in r["title"].lower() or r["title"].lower().count(" with ") >= 2]
        if junk:
            problems.append(f"{len(junk)} junk title(s), e.g. {junk[0][:50]!r}")
        if problems:
            fails += 1
            print(f"  FAIL {fname:28s} {'; '.join(problems)}")
        else:
            print(f"  ok   {fname:28s} {got_n:3d} rows  -- {note}")
    print()
    for fname, why in NEGATIVE:
        present = os.path.exists(os.path.join(FIX, fname))
        print(f"  {'ref ' if present else 'MISSING'} {fname:28s} negative fixture: {why}")
    print()
    # Britt: comedy is read from each show's own page (fetched live; the
    # network is stubbed here, so check the reader on the captured page).
    if sv._britt_is_comedy(load("britt-event.html")) and not sv._britt_is_comedy(load("talentclub.html")):
        print("  ok   britt-event.html              comedy read from the show page (and not from a music page)")
    else:
        fails += 1
        print("  FAIL britt-event.html              _britt_is_comedy() misread the captured pages")
    print()
    # "21 & Over to Drink" is a bar rule, not a door rule (Dec 7 2026).
    _ages = {"All Ages to Enter, 21 & Over to Drink": "all-ages", "All ages, 21+ to drink": "all-ages",
             "All Ages (21+ w/ ID to drink)": "all-ages", "21+ to drink": "", "18+, 21+ to drink": "18+",
             "21+": "21+", "Ages 21+": "21+", "21 & Over": "21+", "All ages until 9pm": "",
             "Doors 7pm. All ages welcome, 21 and over to purchase alcohol.": "all-ages"}
    _bad = [(t, sv._norm_age(t), sv._age_in_text(t)) for t, w in _ages.items()
            if sv._norm_age(t) != w or sv._age_in_text(t) != w]
    if not _bad:
        print(f"  ok   drink-only ages               {len(_ages)} phrases -- '21+ to drink' no longer reads as a 21+ door")
    else:
        fails += 1
        print(f"  FAIL drink-only ages               {_bad}")
    # Olsen Run (Jan 1 2027): a set is sold out only when every ticket for it is gone.
    _ol = {(r["title"], r["date"], r["time"]): r for r in sv.parse_olsenrun(load("olsenrun-products.json"), TODAY)}
    _sold = sorted(k[1:] for k, r in _ol.items() if r.get("soldOut"))
    if (_sold == [("2027-02-26", "6:00 PM"), ("2027-02-27", "6:00 PM"), ("2027-02-27", "8:30 PM")]
            and _ol[("Emily Catalano", "2027-03-19", "8:30 PM")]["price"] == "$45"
            and ("T.J. Miller", "2027-03-25", "6:00 PM") in _ol and sv._olsen_title("KEVIN O'BRIEN") == "Kevin O'Brien"):
        print("  ok   Olsen Run                     sold-out sets, cheapest open ticket, name capitals")
    else:
        fails += 1
        print(f"  FAIL Olsen Run                     sold out {_sold}")
    # Stumptown Music Hall (Dec 7 2026): AEG's per-venue JSON. Read as of
    # Apr 1 2027 so the opening run is inside the horizon: 6 active rows,
    # the hidden one dropped; 00:00 = time not set (blank); "All Ages to
    # Enter, 21 & Over to Drink" = all-ages; 16+ unknown; event art beats
    # artist art; AXS ticket link and the act bio carried.
    rows = sv.parse_stumptown_music_hall(load("stumptownmusichall-aeg.json"), datetime.date(2027, 4, 1))
    by = {(r["date"], r["title"]): r for r in rows}
    ok = (len(rows) == 6
          and by[("2027-04-27", "Jack White")]["age"] == "all-ages"
          and by[("2027-04-27", "Jack White")]["imageUrl"].endswith("5aab0dddf0807.jpg")
          and "Detroit" in by[("2027-04-27", "Jack White")].get("about", "")
          and by[("2027-04-30", "Of The Trees")]["age"] == ""
          and by[("2027-05-30", "BUNT.")]["age"] == "18+"
          and by[("2027-05-30", "BUNT.")]["imageUrl"].endswith("bunt_678.jpg")
          and by[("2027-08-15", "Death Cab for Cutie")]["time"] == ""
          and ("2027-07-23", "All Time Low (w/ 3OH!3 We The Kings)") in by
          and all(r["ticketUrl"].startswith("https://www.axs.com/events/") for r in rows))
    if ok:
        print(f"  ok   stumptownmusichall-aeg.json  {len(rows):3d} rows  -- AEG feed; ages, blank 00:00, event art, AXS links, bio")
    else:
        fails += 1
        print(f"  FAIL stumptownmusichall-aeg.json  {len(rows)} rows; got {[(r['date'], r['title'], r['time'], r['age']) for r in rows]}")
    print()
    # The 1905: Turntable Tickets pages ten performances at a time, so the
    # parser fetches page 2..N itself. Feed it the captured page 2 through a
    # stubbed _turntable_page: 20 performances are 10 nights of two sets,
    # one row a night at the first set, ALL AGES read from the description.
    p2 = load("the1905-p2.json")
    def _tt(n, today):
        if n == 2:
            return p2
        raise RuntimeError("stub: no page %d" % n)
    sv._turntable_page = _tt
    rows = sv.parse_the1905(load("the1905-p1.json"), TODAY)
    n_t = sum(1 for r in rows if r.get("time")); n_a = sum(1 for r in rows if r.get("age") == "all-ages")
    two_sets = len({(r["date"], r["title"]) for r in rows}) == len(rows)
    if len(rows) == 10 and n_t == 10 and n_a == 9 and two_sets:
        print(f"  ok   the1905-p1+p2.json           {len(rows):3d} rows  -- Turntable API via stubbed _turntable_page; one row a night at the first set")
    else:
        fails += 1
        print(f"  FAIL the1905-p1+p2.json           rows {len(rows)} != 10 or time {n_t} != 10 or all-ages {n_a} != 9 or a night doubled")
    print()
    # Wild Hare: each band links to its own Facebook event (where the poster
    # is), read from the calendar DESCRIPTION -- linked, never fetched.
    wh = sv.parse_wildhare(load("wildhare.ics"), TODAY)
    fb = sum(1 for r in wh if "facebook.com/events/" in r.get("venueUrl", ""))
    if fb == len(wh) == 21:
        print(f"  ok   wildhare.ics (links)         {fb:3d} rows  -- every band links to its Facebook event")
    else:
        fails += 1
        print(f"  FAIL wildhare.ics (links)         {fb} of {len(wh)} rows link to a Facebook event; expected 21 of 21")
    print()
    # Show time, not doors (Sep 17 2026): the helpers, then Bunk Bar, whose
    # structured start is doors while the card says "Doors: 7pm Show: 8pm".
    probs = []
    for txt, want in [("6pm doors, 7pm show", "7:00 PM"), ("Doors: 7PM / Show: 8PM", "8:00 PM"),
                      ("7:30pm doors, 8pm show", "8:00 PM"), ("6-9pm", "6:00 PM"), ("8pm", "8:00 PM"),
                      ("5:30-7:30pm", "5:30 PM"), ("Show at 9 p.m.", "9:00 PM")]:
        if sv.start_time(txt) != want:
            probs.append(f"start_time({txt!r}) = {sv.start_time(txt)!r}, want {want!r}")
    bb = {r["title"]: r["time"] for r in sv.parse_bunkbar(load("bunkbar.html"), TODAY)}
    if bb.get("Sean Rowe") != "8:00 PM":
        probs.append(f"Bunk Bar Sean Rowe time {bb.get('Sean Rowe')!r}, want '8:00 PM' (show, not doors)")
    if probs:
        fails += 1
        print("  FAIL show-time helpers            " + "; ".join(probs))
    else:
        print("  ok   show-time helpers             7 cases + Bunk Bar -- show time wins over doors; range reads its start")
    print()
    # Laurelthirst walks months by POSTing to EventON itself, so it cannot be
    # driven from one HTML file the way the others are. Feed it the captured
    # September month through a stubbed _laurel_month and check the poster
    # fallback: 22 of 28 events carry one pasted into the description.
    month = load("laurelthirst-sept2026.html")
    sv._laurel_nonces = lambda h: ("n", "x")
    sv._laurel_month = lambda m, y, n, x: month if (m, y) == (10, 2026) else ""
    rows = sv.parse_laurelthirst("<html></html>", TODAY)
    imgs = sum(1 for r in rows if (r.get("imageUrl") or "").strip())
    # Sep 24 2026: ages and prices from the one-line subtitle. The four 1 PM
    # matinees say ALL AGES; evenings say nothing, so they must stay unknown.
    ages = [(r["time"], r.get("age", "")) for r in rows if r.get("age")]
    matinee_ages = all(t == "1:00 PM" and a == "all-ages" for t, a in ages) and len(ages) == 4
    prices = sum(1 for r in rows if r.get("price"))
    door = any(r.get("price") == "$10 adv / $15 door" for r in rows)
    if len(rows) == 28 and imgs == 22 and matinee_ages and prices == 28 and door:
        print(f"  ok   laurelthirst-sept2026.html   {len(rows):3d} rows  -- EventON month via stubbed _laurel_month; poster from description img; 1 PM matinees all ages, price from the subtitle")
    else:
        fails += 1
        print(f"  FAIL laurelthirst-sept2026.html   rows {len(rows)} != 28 or imageUrl {imgs} != 22 or ages {ages} or prices {prices} != 28 or adv/door {door}")
    print()
    # Jack London (Oct 15 2026): the calendar page is an empty shell that
    # POSTs admin-ajax per month. Check the nonce/params come out of the real
    # shell, and that the month walk feeds the TicketWeb reader (stubbed with
    # the old full page for the first month).
    shell = load("jlr-calendar-shell.html")
    args = sv._jlr_args(shell)
    calls = []
    def _stub(start, end, nonce, params, mv):
        calls.append(start)
        return load("jlr.html") if len(calls) == 1 else ""
    sv._jlr_post = _stub
    rows = sv.parse_jlr(shell, TODAY)
    ok = (args and args[0] and '"type":"calendar2"' in args[1] and len(calls) == 14
          and calls[0] == "2026-9-14 00:00:00" and len(rows) == 56)
    if ok:
        print(f"  ok   jlr-calendar-shell.html      {len(rows):3d} rows  -- nonce + params from the shell; 14 month POSTs to the 400-day crawl limit; TicketWeb reader on the response")
    else:
        fails += 1
        print(f"  FAIL jlr-calendar-shell.html     args {bool(args)} calls {calls} rows {len(rows)}")
    print()
    # Singacoustic (Oct 11 2026): EventPrime. The REST list is ids + titles;
    # the reader fetches each show's own page and the venue's Eventbrite
    # organizer page itself, so both are stubbed with the captured copies.
    # Run as of the capture day -- its dates are a month past the suite's.
    _pages = dict(re.findall(r"<!-- singacoustic event (\d+) -->\n(.*?)\n(?=<!-- singacoustic event |\Z)", load("singacoustic-events.html"), re.S))
    sv._SING_PAUSE_S = 0
    sv._singacoustic_page = lambda eid: _pages[str(eid)]
    sv._singacoustic_eventbrite = lambda: load("singacoustic-eventbrite.html")
    rows = sv.parse_singacoustic(load("singacoustic-rest.json"), datetime.date(2026, 10, 11))
    by = {r["title"]: r for r in rows}
    want = {"Nathan Stanley: A Tribute to Dr. Ralph Stanley": ("2026-10-27", "7:30 PM", "$33.85"),          # page says 07:30 AM
            "Rooster Blackspur: Folk, Roots & Americana": ("2026-10-14", "7:30 PM", "$25 adv / $30 door"),
            "Christmas on Six Strings: Terry Robb & Adam Scramstad": ("2026-12-12", "7:30 PM", "$25 adv / $30 door"),
            "A Conversation in Keys & Strings: Ernie Votto & Bill Mitchell": ("2026-10-15", "7:30 PM", "Free"),
            "The Art of the Protest Song": ("2026-10-22", "7:00 PM", "$10 donation"),
            "Phoenix: Songs of Renewal & Americana": ("2026-11-14", "7:30 PM", "By donation"),
            "Singacoustic Open Mic": ("2026-10-13", "7:00 PM", "Free")}                                       # Eventbrite only
    bad = [t for t, w in want.items() if (by.get(t, {}).get("date"), by.get(t, {}).get("time"), by.get(t, {}).get("price")) != w]
    n = lambda f: sum(1 for r in rows if (r.get(f) or "").strip())
    ages = {r["title"][:12]: r["age"] for r in rows if r.get("age")}
    sv._singacoustic_eventbrite = lambda: ""
    alone = sv.parse_singacoustic(load("singacoustic-rest.json"), datetime.date(2026, 10, 11))
    blank = [r["time"] for r in alone if r["title"].startswith("Nathan Stanley")]
    if (len(rows) == 12 and not bad and n("time") == 12 and n("imageUrl") == 12 and n("price") == 12 and n("ticketUrl") == 9
            and ages == {"Bryan Bowers": "all-ages"} and len(alone) == 11 and blank == [""] and sum(1 for r in alone if r["time"]) == 10):
        print(f"  ok   singacoustic-events.html     {len(rows):3d} rows  -- EventPrime show pages + Eventbrite extras via stubs; 07:30 AM typo takes Eventbrite's time, blank without it; prices from the page's own words")
    else:
        fails += 1
        print(f"  FAIL singacoustic-events.html     rows {len(rows)} (want 12), wrong {bad}, time {n('time')}, imageUrl {n('imageUrl')}, price {n('price')}, ticketUrl {n('ticketUrl')}, ages {ages}, alone {len(alone)}, Nathan without Eventbrite {blank}")
    # Dec 26 2026: the REST list 500s -> the fallback url hands the parser
    # Eventbrite's organizer page; rows come from it alone, held titles kept.
    # A plain-fetch "listing failed" page falls back to the Chrome handshake.
    _eb = load("singacoustic-eventbrite.html")
    _held = sv._held_rows
    sv._held_rows = lambda v: [{"venue": "Singacoustic", "date": "2026-10-13", "title": "Singacoustic Open Mic (Tuesdays)"}]
    sv._singacoustic_eventbrite = lambda: _eb
    door = sv.parse_singacoustic(_eb, datetime.date(2026, 10, 11))
    door2 = sv.parse_singacoustic("<html><body>listing failed</body></html>", datetime.date(2026, 10, 11))
    sv._singacoustic_eventbrite = lambda: ""
    door3 = sv.parse_singacoustic("<html><body>listing failed</body></html>", datetime.date(2026, 10, 11))
    junk = sv.parse_singacoustic("Internal Server Error", datetime.date(2026, 10, 11))
    sv._held_rows = _held
    ok_door = (door and len(door) == len(door2) and door3 == [] and junk == []
               and all(r["venue"] == "Singacoustic" and r["date"] and r["title"] for r in door)
               and any(r["title"] == "Singacoustic Open Mic (Tuesdays)" for r in door)
               and sum(1 for r in door if r.get("time")) == len(door))
    if ok_door:
        print(f"  ok   singacoustic-eventbrite door {len(door):3d} rows  -- REST down: Eventbrite organizer page alone, held title kept, handshake retry on a failed page")
    else:
        fails += 1
        print(f"  FAIL singacoustic-eventbrite door rows {len(door)}/{len(door2)}/{len(door3)} junk {len(junk)} titles {[r['title'] for r in door][:5]}")
    print()
    # McMenamins: the parser drives its own session (postback per venue, then
    # the getScrollEvents.aspx fragment for the full list). Stub those three
    # calls with the captured White Eagle pages and check the card loop reads
    # the scroll fragment -- times on every card, ages from the card text.
    p1 = load("mcmenamins-whiteeagle.html"); frag = load("mcmenamins-scroll-10.html")
    sv._mcmenamins_session_get = lambda s, u: "<html></html>"
    sv._mcmenamins_filter_html = lambda s, t, vid: p1
    sv._mcmenamins_scroll_html = lambda s, vid, page_size=100: frag
    sv.MCMENAMINS_VENUES = {"55": "White Eagle Saloon"}
    sv.MCMENAMINS_FILL_VENUES = {}   # Crystal fill-only rows: dec29_crystal_fill_check
    rows = sv.parse_mcmenamins("<html></html>", TODAY)
    n_t = sum(1 for r in rows if (r.get("time") or "").strip()); n_a = sum(1 for r in rows if (r.get("age") or "").strip())
    # Show time, not doors: 7 of these 10 cards read "7:30pm doors, 8pm show".
    doors_taken = sum(1 for r in rows if r.get("time") in ("7:30 PM", "5:30 PM", "8:30 PM") )
    if len(rows) == 10 and n_t == 10 and n_a == 8 and doors_taken == 0:
        print(f"  ok   mcmenamins-scroll-10.html    {len(rows):3d} rows  -- getScrollEvents fragment via stubbed session; age from card text; show time not doors")
    else:
        fails += 1
        print(f"  FAIL mcmenamins-scroll-10.html    rows {len(rows)} != 10 or time {n_t} != 10 or age {n_a} != 8 or {doors_taken} rows took the doors time")
    # Al's Den (Nov 30 2026 coverage capture): house nights link a relative
    # venueevent.aspx, not /events/ -- the reader kept 11 of 100 cards.
    frag2 = load("mcmenamins-alsden-scroll.html")
    sv._mcmenamins_scroll_html = lambda s, vid, page_size=100: frag2
    sv.MCMENAMINS_VENUES = {"154": "Al's Den"}
    rows = sv.parse_mcmenamins("<html></html>", datetime.date(2026, 11, 30))
    _com = [r for r in rows if r.get("contentType") == "comedy"]
    _mus = [r for r in rows if r.get("contentType") != "comedy"]
    _dead = [r for r in rows if r["title"].startswith("Ripple & Roses")]
    _ok = (len(rows) == 100 and max(r["date"] for r in rows) == "2027-02-17"
           and len(_mus) == 31 and len(_com) == 69
           and all(r["time"] and r["age"] in ("21+", "all-ages") and r["imageUrl"] for r in rows)
           and sum(r["age"] == "all-ages" for r in rows) == 11
           and _dead and _dead[0]["date"] == "2027-01-16"
           and _dead[0]["venueUrl"].startswith("https://www.mcmenamins.com/") and "venueevent.aspx?id=" in _dead[0]["venueUrl"]
           and not any(r["title"].startswith(("Off the Cuff", "Late Night Comedy", "BYO Story")) for r in _mus))
    # Jan 1 2027: this list only looks ahead, so a December card read in January is the coming December.
    _ok = _ok and max(r["date"] for r in sv.parse_mcmenamins("<html></html>", datetime.date(2027, 1, 1))).startswith("2027-12-")
    if _ok:
        print(f"  ok   mcmenamins-alsden-scroll.html {len(rows):3d} rows  -- venueevent.aspx house nights read; {len(_com)} comedy-tagged, {len(_mus)} music; posters/times/ages on all")
    else:
        fails += 1
        print(f"  FAIL mcmenamins-alsden-scroll.html rows {len(rows)} comedy {len(_com)} music {len(_mus)} far {max((r['date'] for r in rows), default='-')}; music titles {sorted(set(r['title'] for r in _mus))}")
    print()
    # Ticketmaster enrichment/gap-fill (build_shows.tm_apply) against the
    # captured Discovery API pull. The feed it matches against changes
    # nightly, so the assertions are invariants, not counts: every TM venue
    # maps to a known venue, add-on packages are never added, added rows
    # never duplicate, and the normalizer reads the fields it should.
    bspec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "build_shows.py"))
    bs = importlib.util.module_from_spec(bspec)
    bspec.loader.exec_module(bs)
    import json as _json
    tm = _json.load(open(os.path.join(FIX, "ticketmaster-portland.json")))
    probs = []
    n0 = bs._tm_normalize(tm[0], sv.VENUE_INFO)
    if not (n0 and n0.get("time") == "7:00 PM" and n0.get("imageUrl", "").startswith("http")
            and "ticketweb.com" in n0.get("ticketUrl", "") and n0.get("age") == "21+"):
        probs.append(f"normalizer on event 0: {n0}")
    rows = []
    m, a, unc = bs.tm_apply(rows, tm, datetime.date(2026, 9, 15))
    if unc:
        probs.append(f"uncovered venues: {dict(unc)}")
    if any(bs._TM_ADDON.search(r["title"]) for r in rows):
        probs.append("an add-on package was added as a show")
    keys = [(r["date"], r["venue"], frozenset(bs._tm_words(r["title"]))) for r in rows]
    if len(keys) != len(set(keys)):
        probs.append("duplicate rows added")
    if not (400 <= a <= 487):
        probs.append(f"against an empty feed, added {a}; expected the whole pull minus add-ons")
    if probs:
        fails += 1
        print("  FAIL ticketmaster-portland.json  " + "; ".join(probs))
    else:
        print(f"  ok   ticketmaster-portland.json  {a:3d} rows  -- Discovery API pull; tm_apply invariants (no uncovered venues, no add-ons, no dupes)")
    print()
    # Vivid Seats catalog matcher (build_shows.vivid_index) against a saved
    # 400-row sample of the Impact feed (header + Portland-area rows). Pins
    # the column mapping (Text1 venue, Text3 address, Money2 price, date
    # inside the tracked URL) and the venue-name map.
    feed = load("vivid-feed-sample.txt")
    idx = bs.vivid_index(feed, {"Revolution Hall", "Keller Auditorium", "Crystal Ballroom", "Dante's", "Star Theater", "Hops Ballpark", "Al's Den", "Moda Center"})
    hit = (idx.get(("Keller Auditorium", "2026-09-17")) or [None])[0]
    probs = []
    if len(idx) < 40:
        probs.append(f"only {len(idx)} (venue,date) entries; expected 40+ from the sample")
    if not hit or "vivid-seats.pxf.io/c/4969747/" not in hit[0]:
        probs.append("Keller 2026-09-17 (Dan and Phil) not indexed with a tracked link")
    # Any city, any state (Dec 31 2026): its ZIPs decide what is local, and a room's name may end in the city's.
    _hdr = feed.splitlines()[0]
    _c = _hdr.split("\t")
    def _frow(venue, addr):
        v = {"Product URL": "https://vivid-seats.pxf.io/c/4969747/1/2?u=https%3A%2F%2Fwww.vividseats.com%2Fx-tickets-austin-room-3-5-2027%2Fproduction%2F1",
             "Text1": venue, "Text3": addr, "Money2": "20"}
        return "\t".join(v.get(h, "") for h in _c)
    tx = "\n".join([_hdr, _frow("Emo's - Austin", "2015 E Riverside Dr, Austin, TX 78741"),
                    _frow("Jester King Brewery", "13187 Fitzhugh Rd, Austin, TX 78736"),
                    _frow("Paramount Theatre", "911 Pine St, Seattle, WA 98101")])
    got = bs.vivid_index(tx, {"Emo's", "Jester King Brewery", "Paramount Theatre"}, zips=("786", "787"), places=("Austin", "TX"))
    if set(got) != {("Emo's", "2027-03-05"), ("Jester King Brewery", "2027-03-05")}:
        probs.append(f"a Texas city's ZIPs should give its two rooms and not Seattle's: {sorted(got)}")
    # Two shows one night: the listing follows the title, not the price.
    two = {("Helium Comedy Club", "2026-09-17"): [("u-kev", "40", "kev herrera"), ("u-kelsey", "58", "kelsey cook")]}
    rows = [{"venue": "Helium Comedy Club", "date": "2026-09-17", "title": "Kelsey Cook"},
            {"venue": "Helium Comedy Club", "date": "2026-09-17", "title": "Somebody Else"}]
    bs.vivid_apply(rows, two)
    if rows[0].get("resaleUrl") != "u-kelsey" or rows[1].get("resaleUrl"):
        probs.append("two-show night: Kelsey Cook should get u-kelsey and an unmatched title nothing")
    # Resale-only Ticketmaster links give way to the venue's own page.
    rz = [{"venue": "Crystal Ballroom", "venueUrl": "https://www.crystalballroompdx.com/events/x"},
          {"venue": "Crystal Ballroom", "venueUrl": "https://www.ticketmaster.com/event/Z7r9jZ1AAZ8Gt", "ticketUrl": "https://www.ticketmaster.com/event/Z7r9jZ1AAZ8Gt"},
          {"venue": "Helium Comedy Club", "venueUrl": "https://www.ticketmaster.com/event/Z7r9jZ1A70Af6", "ticketUrl": "https://www.ticketmaster.com/event/Z7r9jZ1A70Af6"},
          {"venue": "Star Theater", "venueUrl": "https://www.ticketweb.com/event/1", "ticketUrl": "https://www.ticketweb.com/event/1"}]
    nfix = bs.tm_resale_links(rz)
    if nfix != 2 or rz[1]["venueUrl"] != "https://www.crystalballroompdx.com/" or rz[1]["ticketUrl"] or rz[2]["venueUrl"] != "https://portland.heliumcomedy.com/" or rz[3]["ticketUrl"] != "https://www.ticketweb.com/event/1":
        probs.append(f"resale links: fixed {nfix}, crystal -> {rz[1]['venueUrl']}, helium -> {rz[2]['venueUrl']}")
    if not any(k[0] == "Dante's" for k in idx) or not any(k[0] == "Hops Ballpark" for k in idx):
        probs.append("venue-name map failed (Dantes -> Dante's, Hillsboro Ballpark -> Hops Ballpark)")
    if probs:
        fails += 1
        print("  FAIL vivid-feed-sample.txt        " + "; ".join(probs))
    else:
        print(f"  ok   vivid-feed-sample.txt        {len(idx):3d} events -- Impact catalog: per-venue/date listings; title picks on a two-show night; resale-only TM links replaced")
    print()
    # festivals.json: every lineup entry becomes a feed row titled
    # "Artist -- Festival" at its real venue, tagged with the festival slug.
    frows = bs.festival_rows()
    fsum = bs.festival_summaries(frows)
    bad = [r for r in frows if not (r.get("festival") and " \u2014 " in r.get("title","") and r.get("venue") and r.get("date"))]
    if frows and not bad and fsum and all(f.get("slug") and f.get("name") and f.get("start") for f in fsum):
        print(f"  ok   festivals.json               {len(frows):3d} sets  -- {len(fsum)} festival(s); rows titled 'Artist \u2014 Festival', tagged by slug")
    else:
        fails += 1
        print(f"  FAIL festivals.json               {len(frows)} rows, {len(bad)} malformed, summaries {fsum}")
    # Timetables and past lineups (Dec 29 2026): a festival's own stages stay on its page and never
    # become feed rows; every past edition names the page it was read from.
    _fests, _past = bs.load_festivals(), bs.load_festival_past()
    _fp = [f"{f['slug']}: {l}" for f in _fests for l in f.get("schedule") or []
           if not (l.get("date") and l.get("time") and l.get("end") and l.get("stage") and l.get("artist"))
           or not f["start"] <= l["date"] <= f["end"]]
    for f in _fests:
        _sp = [(l["date"], l["stage"], l["time"]) for l in f.get("schedule") or []]
        if len(_sp) != len(set(_sp)):
            _fp.append(f"{f['slug']}: two sets on one stage at the same time")
        if f.get("series") and f["series"] not in _past:
            _fp.append(f"{f['slug']}: no past lineups for series {f['series']}")
    for k, v in _past.items():
        _y = [e["year"] for e in v["editions"]]
        if _y != sorted(set(_y), reverse=True):
            _fp.append(f"{k}: years out of order or repeated")
        _fp += [f"{k} {e['year']}: no source or no acts" for e in v["editions"] if not str(e.get("source", "")).startswith("https://") or not e.get("acts")]
    if any(r["venue"] in ("Grand", "Evergreen", "Regency", "Auditorium") for r in frows):
        _fp.append("a festival stage leaked into the feed")
    if _fp:
        fails += 1
        print("  FAIL festival_past.json           " + "; ".join(_fp[:5]))
    else:
        print(f"  ok   festival_past.json           {sum(len(v['editions']) for v in _past.values()):3d} past lineups, each with its source; timetables stay off the feed")
    # Fold: Crystal lists the Friday as "Portland's Folk Festival"; the feed
    # must carry ONE row that night -- the set -- with Crystal's ticket link.
    _pf = [r for r in frows if r.get("festival") == "portlands-folk-festival-2027" and r["date"] == "2027-01-29"]
    _feed = [{"title": "Portland's Folk Festival", "venue": "Crystal Ballroom", "date": "2027-01-29",
              "time": "6:00 PM", "ticketUrl": "https://www.etix.com/x"},
             {"title": "Mike D", "venue": "Crystal Ballroom", "date": "2027-01-29"}]
    bs.festival_apply(_feed)
    _night = [r for r in _feed if r["venue"] == "Crystal Ballroom" and r["date"] == "2027-01-29"]
    _set = [r for r in _night if r.get("festival") == "portlands-folk-festival-2027"]
    if _pf and len(_night) == 2 and len(_set) == 1 and _set[0].get("ticketUrl") == "https://www.etix.com/x" \
            and _set[0]["title"] == _pf[0]["title"] and any(r["title"] == "Mike D" for r in _night):
        print("  ok   festival fold                  venue row named for the festival folds into the set (slug kept, ticket link borrowed); other shows that night untouched")
    else:
        fails += 1
        print(f"  FAIL festival fold                  {_night}")
    print()
    # PAM watcher: nothing on a real capture (their calendar is films and
    # lectures), but a concert must still be caught. Both halves are the
    # test -- a filter that only ever returns nothing is not working, it is
    # just quiet.
    pam_raw = load("pam-tribe.json")
    live = sv.parse_pam(pam_raw, TODAY)
    import json as _json
    _d = _json.loads(pam_raw)
    _d["events"] = _d["events"][:4] + [
        {"title": "Summer Tour w/ Garcia Birthday Band", "start_date": "2026-10-02 19:00:00", "all_day": False,
         "description": "<p>The band performs live.</p>", "venue": {"venue": "PAM CUT&#8217;s Tomorrow Theater"}},
        {"title": "The Mummy (4K Restoration)", "start_date": "2026-10-03 19:00:00", "all_day": False,
         "description": "<p>A film screening with live score discussion.</p>", "venue": {"venue": "PAM CUT&#8217;s Tomorrow Theater"}},
        {"title": "Here We Are: A PAM Highlights Tour", "start_date": "2026-10-04 14:00:00", "all_day": False,
         "description": "<p>Explore highlights.</p>", "venue": {"venue": "Portland Art Museum"}}]
    _d["next_rest_url"] = None
    seeded = sv.parse_pam(_json.dumps(_d), TODAY)
    # Dec 31 2026: Nick lists comedy too, so the capture's one stand-up night (Amy Miller) counts.
    seeded = [r for r in seeded if r.get("contentType") != "comedy"]
    if [(r["title"], r.get("contentType")) for r in live] == [("Amy Miller Stand Up", "comedy")] and len(seeded) == 1 and seeded[0]["venue"] == "Tomorrow Theater":
        print("  ok   pam-tribe.json                 1 row   -- watcher: the real calendar's stand-up night; a seeded concert is caught, a film and a tour are not")
    else:
        fails += 1
        print(f"  FAIL pam-tribe.json               live {len(live)} (want 1, comedy), seeded {[r['title'] for r in seeded]} (want the concert only)")
    print()
    if fails:
        print(f"{fails} FAILURE(S)")
        sys.exit(1)
    print("ALL PASS")

    # Not-a-show gate (Sep 20 2026): drop words lose to music words.
    _nas = [("Beaumont Cribbage Club", True), ("New England Patriots", True), ("Mission Theater History & Art Tour", True),
            ("Intermediate Two-Step Lessons with Peggy and Dillon", True), ("Science On Tap – Recycle! …or Not?", True), ("Flipside, Vegan Market", True),
            ("Square Dancing with Calling Lessons from Bex Bee and Boondoggle String Band", False), ("Waylon Wyatt – Dustpiles World Tour", False),
            ("Open Jam and Games", False), ("Sea Shanty Sing Along", False), ("PJCE Happy Hour Jazz w/ Christopher Brown Trio", False), ("Oktoberfest", True),
            ("10th Annual Kennedy School Oktoberfest Brewfest", True), ("Oktoberfest with The Polka Kings", False),
            ("Oktoberfest: Alpine Dave & the Lederhosen", False), ("Octoberfest Music Festival", True),
            ("OMSI Science Pub: Smoke and Mirrors OMSI Science Pub", True), ("OMSI Science Pub", True),
            # Nov 24 2026: closure notices and bare holiday names on venue calendars
            ("Closed for Thanksgiving", True), ("Thanksgiving Restaurant Specials To Go", True), ("Christmas Eve Early Closing\U0001F332", True),
            ("Thanksgiving Day", True), ("Christmas Eve", True), ("New Year's Eve", True), ("New Years Day", True),
            ("New Year's Eve w/ Bottleneck Blues Band", False), ("Christmas Double Feature", False), ("Closed Casket Funeral", False), ("CLOSED", True),
            # Dec 22 2026: a team word alone is a band name, with game context it is sports
            ("Supernatural Beavers", False), ("Ducks Ltd.", False), ("Ducks vs Cougars", True), ("Oregon State Beavers", True),
            ("Blazers @ Lakers", True), ("Seahawks Game Day", True)]
    _bad = [f"{ti!r} -> {bs.is_not_a_show(ti)}" for ti, want in _nas if bs.is_not_a_show(ti) != want]
    if _bad:
        fails += 1
        print("  FAIL not-a-show gate              " + "; ".join(_bad))
        # A gate failure used to print after "ALL PASS" and still exit 0, so
        # the paste blocks' grep for ALL PASS let it through (Sep 22 2026).
        print("GATE FAILURE")
        import sys as _sys; _sys.exit(1)
    else:
        print("  ok   not-a-show gate               18 titles -- trivia/cribbage/sports/markets/tours/lessons out; anything with a music word stays; beer fests only with a named act")
    print()

def talk_page_check():
    """Alberta Rose event pages (Sep 22 2026): an author talk reads as a talk."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "alberta-rose-event.html")
    if not os.path.exists(path):
        print("  --   alberta-rose-event.html       (fixture not present; skipped)")
        return
    kind = sv._page_kind(open(path, encoding="utf-8", errors="replace").read(), "Consider This with Stephanie Land")
    if kind != "other":
        print(f"  FAIL alberta-rose-event.html       Consider This with Stephanie Land -> {kind!r} (want 'other')")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   alberta-rose-event.html       author talk (Oregon Humanities, Stephanie Land) read as a talk")


def realm_poster_check():
    """Realm posters (Nov 20 2026): live rows had none since Nov 8. Cards in the
    Sep capture's markup with a lazy-load placeholder in src must still yield
    the real poster (data-src, noscript, srcset, background-image), never the
    data: URI or the site logo."""
    card = ('<div class="ue-event-list-item"><div class="ue-event-list-item-image">{img}</div>'
            '<div class="ue-event-list-item-details"><div class="ue-event-list-item-details-title">ACT {n}</div>'
            '<div class="ue-event-list-item-details-attributes"><div class="ue-event-list-item-details-attributes-label">House</div>'
            '<div class="ue-event-list-item-details-attributes-label--date">Fri  Dec {n}</div></div></div>'
            '<div class="ue-event-list-item-details-cta"><a class="ue-btn" href="https://realmpdx.com/act{n}/">Get Tickets</a></div></div>')
    P = "https://realmpdx.com/wp-content/uploads/2026/11/act-{n}-768x768.webp"
    imgs = [
        '<img class="lazyload" src="data:image/svg+xml;base64,PHN2Zz4=" data-src="' + P + '">',
        '<img src="data:image/gif;base64,R0lGOD=="><noscript><img src="' + P + '"></noscript>',
        '<img src="data:image/gif;base64,R0lGOD==" data-srcset="' + P + ' 768w, https://x/y-300.webp 300w">',
        '<div style="background-image: url(\'' + P + '\')"></div>',
        '<img src="' + P + '">',
        '<img src="https://realmpdx.com/wp-content/uploads/2025/06/REALM-LOGO-NEW-WHITE-300x78.webp">',
    ]
    html = "".join(card.format(img=im.replace("{n}", str(i + 1)), n=i + 1) for i, im in enumerate(imgs))
    rows = sv.parse_realm(html, datetime.date(2026, 11, 20))
    got = {r["title"]: r["imageUrl"] for r in rows}
    want = {f"ACT {i}": P.format(n=i) for i in range(1, 6)}
    want["ACT 6"] = ""
    if got != want:
        print(f"  FAIL realm posters               {got}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   realm posters                 placeholder src skipped; data-src/noscript/srcset/background read; logo ignored")


def multi_time_check():
    """Early and late shows (Sep 22 2026): Helium's 9:30 must survive dedupe."""
    bspec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "build_shows.py"))
    bs = importlib.util.module_from_spec(bspec)
    bspec.loader.exec_module(bs)
    rows = [dict(title="Mark Normand", venue="Helium Comedy Club", date="2026-10-24", time=t) for t in ("4:00 PM", "7:00 PM", "9:30 PM")]
    rows += [dict(title="Band X", venue="V", date="2026-10-01", time="8:00 PM"), dict(title="Band X", venue="V", date="2026-10-01", time="7:30 PM")]
    d, c = bs.dedupe_shows(rows)
    by = {r["title"]: r for r in d}
    ok = (len(d) == 2 and by["Mark Normand"].get("times") == ["4:00 PM", "7:00 PM", "9:30 PM"]
          and by["Mark Normand"]["time"] == "4:00 PM" and "times" not in by["Band X"] and len(c) == 1)
    if not ok:
        print(f"  FAIL multi-show nights           {[(r['title'], r.get('time'), r.get('times')) for r in d]} collisions={c}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   multi-show nights             4:00/7:00/9:30 kept on one row; 7:30 vs 8:00 (doors vs show) stays one time")


def submission_fold_check():
    """Submissions (Sep 22 2026): "The Starday Tavern" is our Starday Tavern,
    and a same-night look-alike folds into the listing we already have."""
    bspec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "build_shows.py"))
    bs = importlib.util.module_from_spec(bspec)
    bspec.loader.exec_module(bs)
    shows = [dict(title="James T & Friends", venue="Starday Tavern", neighborhood="Brentwood-Darlington", address="6517 SE Foster Rd",
                  date="2026-10-20", time="6:00 PM", venueUrl="", age="21+")]
    subs = [dict(title="James T's Treasure Chest", venue="The Starday Tavern", neighborhood="FoPo", address="6517 SE Foster Rd",
                 date="2026-10-20", time="6:00 PM", venueUrl="https://facebook.com/events/x", age="21+", _submitted=True),
            dict(title="Late Band", venue="the starday tavern", neighborhood="", address="", date="2026-10-20", time="9:30 PM",
                 venueUrl="", age="", _submitted=True)]
    out = bs.fold_submissions(shows, subs, venue_info={"Starday Tavern": ("Brentwood-Darlington", "6517 SE Foster Rd")})
    ok = (len(out) == 2 and out[0]["title"] == "James T & Friends" and out[0]["venueUrl"] == "https://facebook.com/events/x"
          and out[1]["venue"] == "Starday Tavern" and out[1]["neighborhood"] == "Brentwood-Darlington")
    if not ok:
        print(f"  FAIL submission fold               {[(r['title'], r['venue'], r.get('neighborhood')) for r in out]}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   submission fold               The Starday Tavern -> Starday Tavern; same-night look-alike folded; 9:30 show kept")
    # One show entered twice on a single-room calendar (Dec 31 2026, sorting check).
    st = lambda t, tm="8:00 PM", d="2027-01-29", v="Starday Tavern", **k: dict(title=t, venue=v, date=d, time=tm, **k)
    tw2 = bs.fold_double_entries([st("2ND BASE / THE BLAZING SUNS"), st("2nd Base"), st("Paul Brainard", "7:00 PM"),
                                  st("KOKO AND KARMA", d="2027-05-07"), st("Special Guest By Flowtenders", d="2027-05-07"),
                                  st("Wolf Truck", d="2027-01-30"), st("Normal Dog", d="2027-01-30"),
                                  st("KR3TURE", v="WOW Hall", venueUrl="https://wowhall.org/event/kr3ture/"),
                                  st("InSight & Ohm Present: Kr3ture", "8:30 PM", v="WOW Hall", venueUrl="https://www.ticketweb.com/x", ticketUrl="https://www.ticketweb.com/x"),
                                  st("2nd Base", v="No Fun"), st("2nd Base / Another", v="No Fun")])
    if not ([r["title"] for r in tw2] == ["2ND BASE / THE BLAZING SUNS", "Paul Brainard", "KOKO AND KARMA", "Wolf Truck", "Normal Dog",
                                                          "KR3TURE", "2nd Base", "2nd Base / Another"] and tw2[5]["ticketUrl"].endswith("/x")):
        print(f"  FAIL double entries                {[r['title'] for r in tw2]}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   double entries                one show entered twice at Starday / WOW Hall kept once; other rooms untouched")


def tm_same_act_check():
    """Ticketmaster (Sep 22 2026): same venue, same date, same act -- one row,
    even when the two titles share only the band's name."""
    bspec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "build_shows.py"))
    bs = importlib.util.module_from_spec(bspec)
    bspec.loader.exec_module(bs)
    import datetime as _dt
    shows = [dict(title="Everything Everything - Get To Heaven, 10th Anniversary, North America 2026", venue="Aladdin Theater",
                  date="2026-09-22", time="8:00 PM", imageUrl="", ticketUrl="")]
    ev = {"name": "Everything Everything w/ Psymon Spine", "dates": {"start": {"localDate": "2026-09-22", "localTime": "20:00:00"}, "status": {"code": "onsale"}},
          "url": "https://www.ticketmaster.com/event/x", "images": [{"url": "https://s1.ticketm.net/x.jpg", "width": 1024, "ratio": "16_9"}],
          "_embedded": {"venues": [{"name": "Aladdin Theater", "city": {"name": "Portland"}, "state": {"stateCode": "OR"}}]}}
    matched, added, _ = bs.tm_apply(shows, [ev], _dt.date(2026, 9, 20))
    # ...but an early/late pair stays two shows.
    shows2 = [dict(title="Ron Funches", venue="Revolution Hall", date="2026-11-15", time="7:00 PM", imageUrl="", ticketUrl="")]
    ev2 = {"name": "Ron Funches (Late Show)", "dates": {"start": {"localDate": "2026-11-15", "localTime": "21:30:00"}, "status": {"code": "onsale"}},
           "url": "https://www.ticketmaster.com/event/y", "images": [],
           "_embedded": {"venues": [{"name": "Revolution Hall - Portland", "city": {"name": "Portland"}, "state": {"stateCode": "OR"}}]}}
    m2, a2, _ = bs.tm_apply(shows2, [ev2], _dt.date(2026, 9, 20))
    # The final dedupe folds same-act twins the same way (Wilfs listed
    # Norman Sylvester twice) and still keeps an early/late pair apart.
    tw, _c = bs.dedupe_shows([dict(title="Norman Sylvester Band", venue="Wilfs", date="2026-12-19", time="7:00 PM"),
                              dict(title="Norman Sylvester Band w/ Lenanne Miller", venue="Wilfs", date="2026-12-19", time="7:00 PM"),
                              dict(title="ALOK (Early Show)", venue="Revolution Hall", date="2026-09-26", time="7:00 PM"),
                              dict(title="ALOK (Late Show)", venue="Revolution Hall", date="2026-09-26", time="10:00 PM"),
                              # Oct 14 2026: an en dash is a separator too.
                              dict(title="GLAIVE \u2013 GOD SAVE THE THREE TOUR", venue="Wonder Ballroom", date="2026-10-14", time="8:00 PM"),
                              dict(title="glaive w/ Tiffany Day", venue="Wonder Ballroom", date="2026-10-14", time="8:00 PM")])
    if len(tw) != 4:
        print(f"  FAIL tm same act                  final dedupe gave {[r['title'] for r in tw]}")
        print("GATE FAILURE")
        sys.exit(1)
    if not (len(shows) == 1 and added == 0 and matched == 1 and a2 == 1):
        print(f"  FAIL tm same act                  rows={[r['title'] for r in shows]} matched={matched} added={added} late_added={a2}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tm same act                   Everything Everything + TM's w/ Psymon Spine -> one row; Wilfs twins -> one; glaive en-dash twins -> one; early/late pairs kept")


def tm_guard_check():
    """Ticketmaster safety net (Sep 23 2026): a failed or shrunken pull keeps
    the last good pull's shows instead of dropping them."""
    import datetime as _dt, tempfile
    bspec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "build_shows.py"))
    bs = importlib.util.module_from_spec(bspec)
    bspec.loader.exec_module(bs)
    today = _dt.date(2026, 9, 23)
    ev = lambda i: {"id": f"e{i}", "name": f"Show {i}", "dates": {"start": {"localDate": "2026-10-06"}}, "images": [],
                    "_embedded": {"venues": [{"name": "Moda Center"}]}}
    path = os.path.join(tempfile.mkdtemp(), "tm_cache.json")
    pulls = [("portland|music", {})]
    good = lambda t, status=None, **k: [ev(i) for i in range(50)]
    short = lambda t, status=None, **k: [ev(i) for i in range(10)]
    def failed(t, status=None, **k):
        status["failed"] = True
        return []
    a = len(bs.tm_fetch_guarded(today, pulls, path, good))
    b = len(bs.tm_fetch_guarded(today, pulls, path, short))
    c = len(bs.tm_fetch_guarded(today, pulls, path, failed))
    if (a, b, c) != (50, 50, 50):
        print(f"  FAIL tm guard                     good/short/failed gave {a}/{b}/{c} (want 50/50/50)")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tm guard                      a short pull (10 of 50) and a failed pull both keep the last good 50")


def batch_four_check():
    """Batch four readers (Sep 23 2026) against their captured pages: each
    keeps at least what the capture showed, and the traps stay closed
    (Elks bingo nights out, Cazadero's band "Exit 52" not read as a date,
    Beach Hut's "7-10pm" jam read as 7 PM)."""
    import datetime as _dt
    today = _dt.date(2026, 9, 23)
    d = os.path.join(HERE, "fixtures", "intake")
    want = [("elks823-rest.json", sv.parse_elks823, 8), ("hoku-events.json", sv.parse_hoku, 18),
            ("cazadero-events.html", sv.parse_cazadero, 12), ("hopworks-music.html", sv.parse_hopworks, 15),
            ("threshold-doc.html", sv.parse_threshold, 20), ("beachhut-tigard.html", sv.parse_beachhut, 4)]
    bad = []
    rows = {}
    for fx, fn, n in want:
        r = fn(open(os.path.join(d, fx), encoding="utf-8").read(), today)
        rows[fx] = r
        if len(r) < n:
            bad.append(f"{fx}: {len(r)} < {n}")
    if any("ingo" in r["title"] for r in rows["elks823-rest.json"]):
        bad.append("elks: a bingo night got through")
    if not any(r["title"] == "Exit 52" for r in rows["cazadero-events.html"]):
        bad.append("cazadero: Exit 52 (Oct 3) missing")
    if sum(1 for r in rows["hopworks-music.html"] if r.get("imageUrl")) < 8:
        bad.append("hopworks: posters missing")
    if not any(r["time"] == "7:00 PM" and "Jam" in r["title"] for r in rows["beachhut-tigard.html"]):
        bad.append("beach hut: jam night time wrong")
    if bad:
        print("  FAIL batch four                   " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   batch four                    Elks, Hoku, Cazadero, Hopworks, Threshold, Beach Hut read from their captures")


def safety_net_check():
    """The venue safety net (Sep 24 2026: The Goodfoot lost all 39 shows when
    five builds in one afternoon used up a 5-run retention)."""
    import datetime as _dt
    t = _dt.date(2026, 9, 24)
    row = lambda v, d, title: {"venue": v, "date": d, "title": title}
    prev = [row("The Goodfoot", "2026-09-26", f"Band {i}") for i in range(39)] \
         + [row("Big Room", "2026-10-0%d" % (i % 9 + 1), f"Act {i}") for i in range(20)] \
         + [row("Oregon Zoo", "2026-10-01", "Zoo Lights")] \
         + [row("Old Room", "2026-10-02", "Last Show")]
    hist = {"The Goodfoot": [39] * 5 + [0] * 5, "Big Room": [20] * 10, "Oregon Zoo": [0] * 10, "Old Room": [5] * 5 + [0] * 5}
    today = [row("Big Room", "2026-10-01", "Act 0"), row("Big Room", "2026-10-02", "Act 1")]   # 2 of ~20: partial
    keep, lg, rep = sv.safety_net(today, prev, {"The Goodfoot": "2026-09-23", "Old Room": "2026-09-10"}, hist, t)
    kv = {}
    for r in keep:
        kv[r["venue"]] = kv.get(r["venue"], 0) + 1
    ok = (kv.get("The Goodfoot") == 39 and kv.get("Big Room") == 18 and kv.get("Oregon Zoo") == 1
          and "Old Room" in rep["expired"] and "Old Room" not in kv and lg.get("Big Room") == "2026-09-24")
    if not ok:
        print(f"  FAIL safety net                   kept={kv} report={rep}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   safety net                    Goodfoot 0 -> kept 39; Big Room 2 of ~20 -> 18 added back; hand-added zoo kept; 14-day-dead room expired")
    # Feed health: the same run as data for the moderator menu.
    h = sv.net_health(rep, dict(lg, **{"Gone Room": "2026-09-01", "Ancient Room": "2026-07-01"}), today, t,
                      [("Empty Source", "page loaded, 0 events")])
    k = {i["venue"]: i for i in h["items"]}
    ok = (k.get("The Goodfoot", {}).get("kind") == "zero" and k["The Goodfoot"]["shown"] == 39
          and k["The Goodfoot"]["drops"] == "2026-10-01"
          and k.get("Big Room", {}).get("kind") == "partial" and k["Big Room"]["added"] == 18
          and k.get("Old Room", {}).get("kind") == "expired"
          and k.get("Gone Room", {}).get("kind") == "dark" and "Ancient Room" not in k
          and k.get("Empty Source", {}).get("kind") == "empty" and h["checked"] == "2026-09-24")
    if not ok:
        print(f"  FAIL feed health                  {h}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   feed health                   held (0 and partial), expired, dark 23 days, empty source -> report; 85-day-dark room dropped off")
    import json
    # TLS fallbacks (Sep 25 2026): a challenged Chrome handshake tries Safari,
    # then a browser; a may_be_empty source stops after the handshakes.
    import fetch_headless as _fh
    calls = []
    def _tls(url, timeout=30, impersonate="chrome"):
        calls.append(impersonate)
        raise sv.ChallengeError("challenge signature 'Just a moment'")
    _real_tls, _real_hj = sv.fetch_tls, _fh.fetch_headless_json
    sv.fetch_tls = _tls
    _fh.fetch_headless_json = lambda home, url, headed=False: {"events": [1, 2]}
    try:
        src = {"name": "Kelly's (test)", "parser": lambda t, d: json.loads(t)["events"] if t else []}
        got = sv.tls_rows(src, "https://x.example/wp-json/tribe/events/v1/events", datetime.date(2026, 9, 25))
        quiet = sv.tls_rows(dict(src, may_be_empty=True), "https://x.example/wp-json/tribe/events/v1/events", datetime.date(2026, 9, 25))
    finally:
        sv.fetch_tls, _fh.fetch_headless_json = _real_tls, _real_hj
    h2 = sv.net_health({"zero": {"Realm": (28, 1)}}, {"Realm": "2026-09-24"}, [], datetime.date(2026, 9, 25),
                       [("Realm (realmpdx.com)", "fetched OK but the parser found no events")])
    # Dec 25 2026: a may_be_empty source whose handshakes were both WALLED
    # now gets the browser too (it stops early only after a real "0 events").
    if got != [1, 2] or quiet != [1, 2] or calls != ["chrome", "safari", "chrome", "safari"] or len(h2["items"]) != 1:
        print(f"  FAIL tls fallback                 got {got} quiet {quiet} calls {calls} health {h2}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tls fallback                  challenged chrome -> safari -> browser (quiet sources too); one health line per venue")
    # Nov 26 2026 (Talent Club, every tier "HTTPError"): the note names the
    # status and the served page is kept for og/health/.
    def _tls404(url, timeout=30, impersonate="chrome"):
        raise sv.TLSHTTPError(404, url, "<html>Page not found</html>")
    _real_tls, _real_hl = sv.fetch_tls, _fh.fetch_headless
    sv.fetch_tls, _fh.fetch_headless = _tls404, lambda url, headed=False: ""
    _pause, sv.TLS_RETRY_PAUSE_S = sv.TLS_RETRY_PAUSE_S, 0
    try:
        sv.FETCH_NOTES.pop("Talent (test)", None)
        got404 = sv.tls_rows({"name": "Talent (test)", "parser": lambda t, d: []}, "https://x.example/live-music/", datetime.date(2026, 11, 26))
    finally:
        sv.fetch_tls, _fh.fetch_headless, sv.TLS_RETRY_PAUSE_S = _real_tls, _real_hl, _pause
    note = sv.FETCH_NOTES.get("Talent (test)", "")
    page = sv.EARLY_STOP_PAGES.pop("Talent (test)", "")
    if got404 != [] or "chrome: HTTPError 404" not in note or "safari retry: HTTPError 404" not in note or "Page not found" not in page:
        print(f"  FAIL tls http status              got {got404} note {note!r} page {page[:40]!r}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tls http status               4xx/5xx named in the health note; served page kept for og/health/")
    # Dec 20 2026 (Spare Room moved to the TLS tier): next month's page is
    # expected to 404, so the tier hands that 404 back to the caller (quiet
    # "not posted yet" note) instead of trying the browser and a retry round.
    _hl_calls = []
    sv.fetch_tls, _fh.fetch_headless = _tls404, lambda url, headed=False: _hl_calls.append(url) or ""
    _pause, sv.TLS_RETRY_PAUSE_S = sv.TLS_RETRY_PAUSE_S, 0
    _opt = "https://x.example/jan2027.htm"
    try:
        try:
            sv.tls_rows({"name": "Opt (test)", "parser": lambda t, d: [], "optional_urls": (_opt,)}, _opt, datetime.date(2026, 12, 20))
            raised = ""
        except sv.TLSHTTPError as e:
            raised = str(e)
    finally:
        sv.fetch_tls, _fh.fetch_headless, sv.TLS_RETRY_PAUSE_S = _real_tls, _real_hl, _pause
    sr = [x for x in sv.SOURCES if x["name"].startswith("Spare Room")]
    if "404" not in raised or _hl_calls or not (sr and sr[0].get("tls")):
        print(f"  FAIL tls optional 404             raised {raised!r} browser {_hl_calls} spare-room tls {sr and sr[0].get('tls')}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   tls optional 404              expected month-page 404 passed back as a 404 (no browser, no retry); Spare Room on the TLS tier")
    # Sold out (Sep 25 2026): only the venue's own structured signals count.
    _d = datetime.date(2026, 9, 14)
    _fx = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
    got = {}
    for f, fn in (("roseland.html", sv.parse_mammoth), ("hawthorne-events.html", sv.parse_mammoth), ("holocene.html", sv.parse_holocene), ("mississippi-studios.html", sv.parse_msstudios)):
        h = open(os.path.join(_fx, f), encoding="utf-8").read()
        rows = fn(h, _d); sv.mark_sold_out(rows, h)
        got[f] = sum(1 for r in rows if r.get("soldOut"))
    titles = [{"title": t} for t in ("SOLD OUT: Am\u00e9lie Farren", "Dean Johnson - SOLD OUT -", "Blasting Company (SOLD OUT)", "Sold Out Sessions: a showcase", "The Sold Out Tour 2026", "comic on sold-out tours")]
    sv.mark_sold_out(titles)
    tmarks = [bool(r.get("soldOut")) for r in titles]
    if got != {"roseland.html": 4, "hawthorne-events.html": 2, "holocene.html": 3, "mississippi-studios.html": 3} or tmarks != [True, True, True, False, False, False]:
        print(f"  FAIL sold out                     {got} {tmarks}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   sold out                      Roseland 4, Hawthorne 2, Holocene 3 (RHP buttons), Mississippi Studios 3 (Etix links); title markers yes, band names and bios no")
    # Helium (Oct 31 2026): sold out lives only on the bill's /events/<id>
    # page, per showtime. Listing fetch and event fetch are stubbed here.
    _hh = open(os.path.join(_fx, "helium-event-sold.html"), encoding="utf-8").read()
    _hl = '<div class="event-list-item"><h3 class="el-header"><a href="/events/140614">Special Event: Marlon Wayans</a></h3></div>'
    _saved_fetch = sv.fetch
    sv.fetch = lambda u, *a, **k: _hl if u.endswith("/events") else _hh
    try:
        hrows = [{"title": "Marlon Wayans", "date": "2026-10-31", "time": "7:00 PM"},
                 {"title": "Marlon Wayans", "date": "2026-10-31", "time": "9:30 PM"},
                 {"title": "Marlon Wayans", "date": "2026-12-06", "time": "6:30 PM"},
                 {"title": "Someone Else", "date": "2026-12-06", "time": "6:30 PM"}]
        sv._helium_sold_out(hrows, _d)
    finally:
        sv.fetch = _saved_fetch
    hm = [bool(r.get("soldOut")) for r in hrows]
    if sorted(sv.helium_sold_times(_hh)) != [("2026-10-31", "7:00 PM"), ("2026-12-06", "6:30 PM"), ("2026-12-06", "8:45 PM")] or hm != [True, False, True, False]:
        print(f"  FAIL helium sold out              {sorted(sv.helium_sold_times(_hh))} {hm}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   helium sold out               per-showtime from the bill's event page; open 9:30 and other bills untouched")
    # Holocene rebuilt (Oct 28 2026): article.crow cards, date in the link,
    # poster = base64 of the Etix 1200w URL, "At the door" = no ticket link.
    import base64 as _b64
    _poster = "https://cdn.etix.com/etix/performance-image/performance_image_1200w/4bf3d12e554e897c0d7761be5112b576.jpg"
    _enc = _b64.urlsafe_b64encode(_poster.encode()).decode().rstrip("=")
    _crow = '''<div class="crows">
    <article class="crow" data-id="63240311">
      <div class="crow-date">Tonight<b>OCT 29</b></div>
      <div class="crow-thumb"><img src="/img/150/%s" alt="" loading="eager"></div>
      <div class="crow-main"><h3 class="crow-title"><a href="/events/2026-10-29-harryween-harry-styles-halloween-dance-ni" data-event-link="">HARRYWEEN</a></h3>
      <span class="crow-more" aria-hidden="true">More info \u2192</span></div>
      <div class="crow-side"><div class="crow-meta"><span class="crow-when">9PM \u00b7 21+</span><b>$25.82</b></div>
      <a class="spec-buy" href="https://www.etix.com/ticket/p/63240311/harryween-harry-styles-halloween-dance-ni-21-portland-holocene?partner_id=100" target="_blank">Tickets \u2197</a></div>
    </article>
    <article class="crow" data-id="1">
      <div class="crow-date">SAT<b>OCT 31</b></div>
      <div class="crow-thumb"><img src="/img/150/%s" alt=""></div>
      <div class="crow-main"><h3 class="crow-title"><a href="/events/2026-10-31-betty-a-queer-dance-party">BETTY: A Queer Dance Party (HALLOWEEN EDITION)</a></h3></div>
      <div class="crow-side"><div class="crow-meta"><span class="crow-when">9PM \u00b7 21+</span></div><span class="spec-buy at-door">At the door</span></div>
    </article>
    <article class="crow" data-id="2">
      <div class="crow-date">FRI<b>NOV 06</b></div>
      <div class="crow-thumb"><img src="/img/150/%s" alt=""></div>
      <div class="crow-main"><h3 class="crow-title"><a href="/events/2026-11-06-shanghai-quitian">Shanghai Quitian</a></h3></div>
      <div class="crow-side"><div class="crow-meta"><span class="crow-when">5PM \u00b7 All Ages</span></div>
      <a class="spec-buy" href="https://www.etix.com/ticket/p/9/sold-out-shanghai">Sold out</a></div>
    </article></div>''' % (_enc, _enc, _enc)
    hr = sv.parse_holocene(_crow, datetime.date(2026, 10, 29))
    want = [("2026-10-29", "HARRYWEEN", "9:00 PM", "21+", True, False), ("2026-10-31", "BETTY: A Queer Dance Party (HALLOWEEN EDITION)", "9:00 PM", "21+", False, False),
            ("2026-11-06", "Shanghai Quitian", "5:00 PM", "All Ages", True, True)]
    gotc = [(r["date"], r["title"], r["time"], r["age"], bool(r["ticketUrl"]), bool(r.get("soldOut"))) for r in hr]
    if gotc != want or any(r["imageUrl"] != _poster for r in hr) or hr[1]["venueUrl"] != "https://www.holocene.org/events/2026-10-31-betty-a-queer-dance-party":
        print(f"  FAIL holocene crow                {hr}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   holocene crow                 rebuilt calendar: date from link, time + age, Etix tickets, decoded 1200w poster, sold out, at-the-door")
    # Failure captures (Oct 29 2026): an empty source leaves the runner's page + an index.
    import tempfile as _tf
    _old = sv.CAPTURE_DIR
    sv.CAPTURE_DIR = _tf.mkdtemp()
    sv._reset_captures(); sv._save_capture("Holocene", "<html>x</html>", "0 events"); sv._save_capture("The Goodfoot", None, "HeadlessChallengeError")
    _idx = json.load(open(os.path.join(sv.CAPTURE_DIR, "index.json")))
    _ok = (sorted(os.listdir(sv.CAPTURE_DIR)) == ["holocene.html", "index.json"] and len(_idx["sources"]) == 2
           and _idx["sources"][1]["file"] == "")
    sv._reset_captures(); _ok = _ok and os.listdir(sv.CAPTURE_DIR) == []
    sv.CAPTURE_DIR = _old
    if not _ok:
        print(f"  FAIL failure captures             {_idx}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   failure captures              empty source -> og/health/<slug>.html + index.json; cleared each run")
    # Coverage captures (Nov 30 2026): last run's short/stale venues get the runner's page too.
    _fl = sv.coverage_flagged({"items": [{"venue": "Haymaker", "kind": "short"}, {"venue": "The Goodfoot", "kind": "zero"},
                                         {"venue": "Al's Den", "kind": "stale"}]})
    sv.CAPTURE_DIR = _tf.mkdtemp()
    sv._reset_captures(); sv.VENUE_PAGES.clear(); sv.VENUE_PAGES["Al's Den"] = "<html>als</html>"
    sv.save_coverage_captures(_fl, [{"venue": "Haymaker", "date": "2026-12-24"}, {"venue": "Haymaker", "date": "2026-12-01"}],
                              "<html>hay</html>", "Haymaker (haymakerportland.com)")
    sv.save_coverage_captures(_fl, [{"venue": "Al's Den", "date": "2026-12-27"}, {"venue": "White Eagle Saloon", "date": "2027-02-01"}],
                              "<html>cal</html>", "McMenamins")
    _idx = json.load(open(os.path.join(sv.CAPTURE_DIR, "index.json")))
    _ok = (_fl == {"Haymaker": "short", "Al's Den": "stale"}
           and sorted(os.listdir(sv.CAPTURE_DIR)) == ["al-s-den-coverage.html", "haymaker-coverage.html", "index.json"]
           and open(os.path.join(sv.CAPTURE_DIR, "al-s-den-coverage.html")).read() == "<html>als</html>"
           and "furthest 2026-12-24" in _idx["sources"][0]["note"] and "short" in _idx["sources"][0]["note"])
    sv._reset_captures(); sv.CAPTURE_DIR = _old
    if not _ok:
        print(f"  FAIL coverage captures            {_fl} {_idx}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   coverage captures             last run's short/stale venues -> og/health/<venue>-coverage.html with rows + furthest")
    # Monday spot audit (Dec 7 2026): 5 venues a week, alphabetical, rotating.
    _names = ["Bunk Bar", "al's den", "Aladdin Theater", "Holocene", "Doug Fir Lounge", "Crystal Ballroom", "Polaris Hall"]
    _a0 = sv.audit_venues(_names, datetime.date(2026, 12, 7))
    _a1 = sv.audit_venues(_names, datetime.date(2026, 12, 14))
    _tue = sv.audit_venues(_names, datetime.date(2026, 12, 8))
    if not (_a0 == ["al's den", "Aladdin Theater", "Bunk Bar", "Crystal Ballroom", "Doug Fir Lounge"]
            and _a1 == ["Holocene", "Polaris Hall", "al's den", "Aladdin Theater", "Bunk Bar"]
            and _tue == [] and sv.audit_venues([], datetime.date(2026, 12, 7)) == []):
        print(f"  FAIL monday audit                 {_a0} {_a1} {_tue}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   monday audit                  5 venues per Monday, alphabetical, wraps; other days none")
    # SpotHopper paging (Nov 30 2026): page 1 said 13 of 25; page 2 is read.
    _p1 = json.dumps({"meta": {"page": 1, "total_records": 2}, "linked": {"images": []},
                      "events": [{"name": "Angel Bouchet", "event_date": "2026-12-04T00:00:00.000+00:00", "start_time": "19:00", "links": {"images": []}}]})
    _p2 = json.dumps({"meta": {"page": 2, "total_records": 2}, "linked": {"images": [{"id": 9, "urls": {"full": "//img.example/p.jpg"}}]},
                      "events": [{"name": "Kevin Selfe", "event_date": "2027-01-15T00:00:00.000+00:00", "start_time": "20:00", "links": {"images": [9]}}]})
    _of, _asked = sv.fetch, []
    sv.fetch = lambda u: (_asked.append(u), _p2)[1]
    _r = sv.parse_tigardville(_p1, datetime.date(2026, 11, 30))
    sv.fetch = _of
    if [(r["date"], r["title"], r["time"], r["imageUrl"]) for r in _r] != [
            ("2026-12-04", "Angel Bouchet", "7:00 PM", ""), ("2027-01-15", "Kevin Selfe", "8:00 PM", "https://img.example/p.jpg")] \
            or _asked != ["https://www.spothopperapp.com/api/spots/72272/events?page=2"]:
        print(f"  FAIL spothopper paging            {_r} {_asked}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   spothopper paging             total_records > page 1 -> ?page=2 read, poster from page 2's images")
    # Showdown paging (Oct 30 2026 auto-repair): the runner got page one (10
    # rows, usual ~52) and the walk stopped with no reason logged. A failed
    # page now retries once, and an early stop leaves a note + page one.
    _sd = load("showdown.html")
    _calls = []
    def _sd_fail(url, *a, **k):
        _calls.append(url); raise RuntimeError("504 Gateway Timeout")
    sv.fetch = _sd_fail; sv.FETCH_NOTES.pop("Showdown Saloon", None); sv.EARLY_STOP_PAGES.clear()
    r1 = sv.parse_showdown(_sd, TODAY)
    n1 = sv.FETCH_NOTES.get("Showdown Saloon", "")
    # pager says 7 pages: 2 and 3 each tried three times, both dead -> the
    # site is down, walk stops (no 18 slow tries); noted
    _ok = (len(r1) == 10 and len(_calls) == 6 and _calls[0].endswith("/page/2/") and _calls[-1].endswith("/page/3/")
           and "1 of 7 pages" in n1 and "stopped at 3" in n1 and "504" in n1 and sv.EARLY_STOP_PAGES.get("Showdown Saloon") == _sd)
    _calls.clear()
    _p2 = _sd.replace("<", "<", 1)
    import re as _re
    _alt = _re.sub(r'(class="tw-event-date[^"]*"[^>]*>)\s*([A-Z][a-z]{2})\s+(\d{1,2})', lambda m: m.group(1) + "Dec " + m.group(3), _sd)
    def _sd_flaky(url, *a, **k):
        _calls.append(url)
        if url.endswith("/page/3/"):
            raise RuntimeError("504 Gateway Timeout")
        if url.endswith("/page/2/") and _calls.count(url) == 1:
            raise RuntimeError("timeout")
        return _alt if url.endswith("/page/2/") else _sd
    sv.fetch = _sd_flaky; sv.FETCH_NOTES.pop("Showdown Saloon", None); sv.EARLY_STOP_PAGES.clear()
    r2 = sv.parse_showdown(_sd, TODAY)
    n2 = sv.FETCH_NOTES.get("Showdown Saloon", "")
    # page 2 recovers on its retry (adds the Dec copies), page 3 fails 3x
    # and is SKIPPED, pages 4..7 still fetched.
    _ok = _ok and len(r2) == 20 and _calls.count(_calls[0]) == 2 and any(c.endswith("/page/7/") for c in _calls) \
        and "6 of 7 pages" in n2 and "failed 3x: 3 (" in n2
    _h = sv.net_health({"partial": {"Showdown Saloon": (10, 52, 41, 1)}}, {"Showdown Saloon": "2026-10-29"}, [],
                       datetime.date(2026, 10, 30), (), {"Showdown Saloon": "10 rows, 1 of 7 pages; x"})
    _ok = _ok and _h["items"][0].get("why", "").startswith("10 rows, 1 of 7")
    sv.fetch = _no_network; sv.FETCH_NOTES.pop("Showdown Saloon", None); sv.EARLY_STOP_PAGES.clear()
    if not _ok:
        print(f"  FAIL showdown paging              calls={len(_calls)} n1={n1!r} n2={sv.FETCH_NOTES.get('Showdown Saloon')!r} r2={len(r2)} health={_h}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   showdown paging               pages 2..last from the pager, 3 tries each, a dead page skipped not fatal; 'why' + page-one capture")
    # Turn! Turn! Turn! on Opendate (Sep 24 2026): the capture is the real
    # page, saved from the Codespace (the venue moved its calendar there).
    _od = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "turn-opendate.html")
    if os.path.exists(_od):
        rows = sv.parse_turn_opendate(open(_od, encoding="utf-8").read(), datetime.date(2026, 9, 24))
        n = len(rows)
        timed = sum(1 for r in rows if r.get("time"))
        posters = sum(1 for r in rows if r.get("imageUrl"))
        dated = all(r.get("date") and r.get("title") for r in rows)
        if n < 10 or not dated or timed < n * 0.8 or posters < n * 0.6:
            print(f"  FAIL turn-opendate.html          rows {n}, timed {timed}, posters {posters}, all dated {dated}")
            print("GATE FAILURE")
            sys.exit(1)
        print(f"  ok   turn-opendate.html          {n:3d} rows  -- Opendate embed; date from each event link; show time; poster before the link; age from the venue's day/night rule")


def all_past_quiet_check():
    """Nov 1 2026 auto-repair: Lyons Den, Arbor and Beach Hut came back
    "empty -- page shape likely changed" when the venues simply hadn't
    posted November (runner captures: 0 upcoming, latest Oct 31). With
    nothing upcoming, each reader hands back recent past rows so the scrape
    loop reports "nothing upcoming posted yet" (quiet)."""
    import datetime as _dt
    today = _dt.date(2026, 11, 1)
    d = os.path.join(HERE, "fixtures")
    bad = []
    for fx, fn in (("lyonsden-allpast.json", sv.parse_lyonsden), ("arbor-allpast.json", sv.parse_arbor),
                   ("beachhut-allpast.html", sv.parse_beachhut)):
        r = fn(open(os.path.join(d, fx), encoding="utf-8").read(), today)
        if not r:
            bad.append(f"{fx}: no past rows returned")
        elif any(x["date"] >= today.isoformat() for x in r):
            bad.append(f"{fx}: a past listing read as upcoming")
        elif max(x["date"] for x in r) != "2026-10-31":
            bad.append(f"{fx}: latest {max(x['date'] for x in r)} != 2026-10-31")
    if bad:
        print("  FAIL all-past quiet               " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   all-past quiet                Lyons Den, Arbor, Beach Hut: nothing upcoming reads as quiet, not a shape change")


def lyonsden_stale_upcoming_check():
    """Dec 27 2026 auto-repair: the runner's Lyons Den capture had one
    "upcoming" show dated the night before (CloudShine, Dec 26) and 30 past.
    Nothing in date, so health said "empty -- page shape changed". An upcoming
    list with nothing today or later must read all-past (quiet); a real
    upcoming show still reads as upcoming."""
    import datetime as _dt
    txt = open(os.path.join(HERE, "fixtures", "lyonsden-stale-upcoming.json"), encoding="utf-8").read()
    r = sv.parse_lyonsden(txt, _dt.date(2026, 12, 27))
    r2 = sv.parse_lyonsden(txt, _dt.date(2026, 12, 26))
    bad = []
    if not r or any(x["date"] >= "2026-12-27" for x in r) or max(x["date"] for x in r) != "2026-12-26":
        bad.append(f"stale upcoming: {[(x['date'], x['title'][:20]) for x in r]}")
    if [x["date"] for x in r2] != ["2026-12-26"] or not r2[0].get("imageUrl") or r2[0].get("time") != "6:00 PM":
        bad.append(f"day-of: {[(x['date'], x['title'][:20]) for x in r2]}")
    if bad:
        print("  FAIL lyons den stale upcoming     " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   lyons den stale upcoming     a leftover yesterday-show in 'upcoming' reads as all-past (quiet); same show on its day reads upcoming with poster")


def dec28_repair_check():
    """Dec 28 2026 auto-repair. (1) Ponderosa Lounge & Grill: the feed had 1
    show (CitySpark) while the venue's calendar listed ~40; its Eventbrite
    organizer page is now read (synthetic page in the live keys: 12 embedded,
    hasMoreUpcoming, the rest from the show-more list). Karaoke, line-dance
    and wrestling skipped; sold-out, price, time, poster kept; a show-more
    answer that can't be read leaves the 12 standing. (2) Cascades: Live
    Nation's "Premium Seating: <act>" and "Lawn Pass" upsells aren't shows
    (runner capture Dec 28)."""
    import datetime as _dt
    t = _dt.date(2026, 12, 28)
    html = load("ponderosa-eventbrite.html")
    more = load("ponderosa-showmore.json")
    calls = []
    def fetcher(u):
        calls.append(u)
        return more
    r = sv.parse_ponderosa(html, t, fetcher=fetcher)
    bad = []
    titles = [x["title"] for x in r]
    if len(r) != 13 or any(sv._POND_SKIP.search(x) for x in titles):
        bad.append(f"rows {len(r)} {titles}")
    if not calls or "/org/18494218613/showmore/" not in calls[0]:
        bad.append(f"show-more url {calls[:1]}")
    koe = [x for x in r if x["title"].startswith("Koe Wetzel")]
    if len(koe) != 1 or koe[0]["date"] != "2027-01-09" or koe[0]["time"] != "8:00 PM" or not koe[0].get("soldOut") \
            or koe[0].get("price") != "$75" or not koe[0]["imageUrl"] or "?" in koe[0]["venueUrl"] or "&amp;" in koe[0]["title"]:
        bad.append(f"koe {koe}")
    if not any(x["title"] == "Trey Lewis" and x["date"] == "2027-05-14" and x["time"] == "9:00 PM" for x in r):
        bad.append("show-more rows missing")
    if any(x["venue"] != "Ponderosa Lounge & Grill" or not x["address"] for x in r):
        bad.append("venue/address")
    saved, keep = [], sv._save_capture
    sv._save_capture = lambda *a, **k: saved.append(a[0])
    try:
        r2 = sv.parse_ponderosa(html, t, fetcher=lambda u: "<html>nope</html>")
    finally:
        sv._save_capture = keep
    if saved != ["Ponderosa Lounge & Grill (show more)"]:
        bad.append(f"capture {saved}")
    if len(r2) != 10:
        bad.append(f"unreadable show-more: {len(r2)} rows")
    # Browser door (the show-more URL 403s the runner): the organizer page's
    # own API replies are read; another organizer's events are not.
    import fetch_headless as _fh
    keep_cap, keep_tls = _fh.fetch_headless_capture, sv.fetch_tls
    def _tls(u):
        raise sv.ChallengeError("challenge status 403 from " + u)
    mine = {"events": [{"id": "21", "name": {"text": "Greylan James"}, "start": {"local": "2027-02-12T21:00:00"},
                        "primary_organizer_id": "18494218613", "url": "https://www.eventbrite.com/e/21"},
                       {"id": "22", "name": {"text": "Someone Else's Gig"}, "start": {"local": "2027-02-13T21:00:00"},
                        "primary_organizer_id": "999", "url": "https://www.eventbrite.com/e/22"}]}
    _fh.fetch_headless_capture = lambda *a, **k: [("https://www.eventbrite.com/api/v3/destination/organizers/18494218613/events/", 200, json.dumps(mine))]
    sv.fetch_tls = _tls
    try:
        r3 = sv.parse_ponderosa(html, t)
    finally:
        _fh.fetch_headless_capture, sv.fetch_tls = keep_cap, keep_tls
    t3 = [x["title"] for x in r3]
    if len(r3) != 11 or "Greylan James" not in t3 or "Someone Else's Gig" in t3:
        bad.append(f"browser door {t3}")
    if "Ponderosa Lounge & Grill" in sv._CS_VENUES:
        bad.append("still on CitySpark")
    th = sv.parse_threshold(load("threshold-dec2026.html"), t)
    thk = {(x["date"], x["title"], x["time"]) for x in th}
    for want in [("2027-02-06", "Dander and Double Wide", "6:00 PM"), ("2027-02-20", "CoWorkers", "6:30 PM"),
                 ("2027-01-23", "The Portland Mountain Boys", "6:30 PM"), ("2027-01-17", "Brightwood and Dogwood June", "4:30 PM"),
                 ("2027-01-10", "Tall Pines Bluegrass Band", ""), ("2027-02-28", "Sunny South", "4:30 PM")]:
        if want not in thk:
            bad.append(f"threshold missing {want}")
    if len(th) != 19 or any(x["date"] == "2027-01-31" and x["title"] != "Sunny South" for x in th) \
            or any(x["title"] in ("R*", "*R", "2027 !") for x in th):
        bad.append(f"threshold rows {len(th)}")
    old_doc = sv.parse_threshold(open(os.path.join(HERE, "fixtures", "intake", "threshold-doc.html"), encoding="utf-8").read(), _dt.date(2026, 9, 23))
    if any(x["title"] in ("October", "November", "December") for x in old_doc):
        bad.append("threshold: month header read as an act")
    c = sv.parse_cascades(load("cascades-dec2026.html"), t)
    ct = [x["title"] for x in c]
    if len(c) != 5 or any("premium" in x.lower() or "lawn pass" in x.lower() for x in ct):
        bad.append(f"cascades {ct}")
    if bad:
        print("  FAIL dec28 repair                 " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec28 repair                 Ponderosa: Eventbrite 12 + show-more list, karaoke/line-dance/wrestling skipped; Cascades: premium-seating/lawn-pass upsells dropped; Threshold: February's '6th Saturday' dates, 'to' times, two-act slots")


def spare_room_links_check():
    """Nov 2 2026 auto-repair: nov2026.htm 404ed two days into November and
    Spare Room went to 0. events.htm (synthetic page here; the real one is
    unseen) is fetched last and its month links are followed: this month or
    later, Spare Room's own host only, never a page already fetched by name."""
    import datetime as _dt
    today = _dt.date(2026, 11, 2)
    page = ('<ul><li><a href="events.htm">Events</a></li><li><a href="oct2026.htm">October</a></li>'
            '<li><a href="november2026.htm">November</a></li><li><a href="https://elsewhere.com/dec2026.htm">x</a></li>'
            '<li><a href="https://www.spareroomrestaurantandlounge.com/nov2026.htm">n</a></li></ul>')
    links = sv._spare_room_linked_months(page, today)
    month = load("spare-room-sept2026.html").replace("September at", "November at")
    old = sv.fetch
    sv.fetch = lambda u: month if u.endswith("november2026.htm") else _no_network(u)
    try:
        rows = sv.parse_spareroom(page, today)
    finally:
        sv.fetch = old
    bad = []
    if links != ["https://www.spareroomrestaurantandlounge.com/november2026.htm"]:
        bad.append(f"links {links}")
    if len(rows) != 15 or any(not r["date"].startswith("2026-11-") for r in rows):
        bad.append(f"{len(rows)} rows (want 15 in November)")
    # The real events.htm from the Nov 2 2026 runner capture: November not
    # linked yet, only oct2026.htm and sept2026.htm. October is followed and
    # comes back all-past, so the loop reports quiet, not a shape change.
    real = load("spare-room-events-nov2026.html")
    if sv._spare_room_linked_months(real, today) != ["https://www.spareroomrestaurantandlounge.com/oct2026.htm"]:
        bad.append(f"capture links {sv._spare_room_linked_months(real, today)} (want oct2026.htm)")
    octp = load("spare-room-sept2026.html").replace("September at", "October at")
    sv.fetch = lambda u: octp if u.endswith("oct2026.htm") else _no_network(u)
    try:
        past = sv.parse_spareroom(real, today)
    finally:
        sv.fetch = old
    if not past or any(r["date"] >= today.isoformat() for r in past):
        bad.append(f"capture: {len(past)} rows, want all-past October rows")
    if bad:
        print("  FAIL spare room month links       " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   spare room month links        events.htm -> november2026.htm followed; old months, other hosts, known names skipped; Nov 2 capture (no November yet) reads all-past -> quiet")


def spare_room_runon_check():
    """Nov 7 2026: the November page ran several dated entries into one <li>
    (unclosed tags / <br>s); the parser made the whole month ONE show whose
    slug was too long to be a filename, and seo_pages crashed the build.
    Synthetic page in the markup the crash text implies; both shapes."""
    import datetime as _dt
    import seo_pages
    today = _dt.date(2026, 11, 7)
    li = ('<h2>November at the Spare Room</h2><ul>'
          '<li>Nov. 7th Norman Sylvester Band <span>no cover</span>'
          '<li>Nov 9-11th Karaoke w/ CJ from Blackbird Entertainment'
          '<li>Nov. 12th Karaoke w/ a live band featuring Karaoke from Hell'
          '<li>Nov. 25th DJ Wicked Wicked Wednesday 29th Anniversary Party 9pm'
          '<li>Nov. 28th Naomi &amp; the Noise 9pm no cover</ul>')
    br = li.replace("<li>", "<br>").replace("<ul><br>", "<ul><li>", 1)
    want = [("2026-11-07", "Norman Sylvester Band"),
            ("2026-11-12", "Karaoke w/ a live band featuring Karaoke from Hell"),
            ("2026-11-25", "DJ Wicked Wicked Wednesday 29th Anniversary Party"),
            ("2026-11-28", "Naomi & the Noise")]
    bad = []
    for name, page in (("unclosed li", li), ("br", br)):
        got = [(r["date"], r["title"]) for r in sv.parse_spareroom(page, today)]
        if got != want:
            bad.append(f"{name}: {got}")
    import tempfile
    d = tempfile.mkdtemp()
    try:
        obj = object.__new__(type("X", (), {"write": seo_pages_write()}))
        obj.show_dir = obj.venue_dir = d
        obj.localize = lambda html: html   # Dec 18 2026: write() now localizes (64bc1319); stub it here
        obj.write("show/" + "a" * 600, "x")
        obj.write("show/ok-slug", "x")
        if not os.path.exists(os.path.join(d, "ok-slug", "index.html")):
            bad.append("seo write skipped a normal page")
    except OSError as e:
        bad.append(f"seo write raised {e.__class__.__name__}")
    if bad:
        print("  FAIL spare room run-on <li>        " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   spare room run-on <li>         one <li> per month split at each date; 'no cover' stripped; over-long page name skipped, not fatal")


def seo_pages_write():
    import seo_pages, inspect
    for obj in vars(seo_pages).values():
        if inspect.isclass(obj) and "write" in vars(obj) and "write_css" in vars(obj):
            return vars(obj)["write"]
    raise RuntimeError("seo_pages writer class not found")


def switchback_crlf_check():
    """Nov 8 2026 auto-repair: the live feed is CRLF, and the test loader's
    text mode hides that -- the first fix found posters on the fixture and
    none on the runner. Read the fixture raw and require the same posters."""
    import datetime as _dt
    with open(os.path.join(FIX, "switchback-music-nov2026.ics"), encoding="utf-8", newline="") as f:
        raw = f.read()
    rows = sv.parse_switchback(raw, _dt.date(2026, 11, 8))
    n_img = sum(1 for r in rows if r["imageUrl"])
    n_about = sum(1 for r in rows if r.get("about"))
    if "\r\n" not in raw or len(rows) != 50 or n_img != 13 or n_about != 21:
        print(f"  FAIL switchback crlf            rows {len(rows)} posters {n_img} about {n_about}")
        print("GATE FAILURE")
        sys.exit(1)
    # Calendars write a comma as "\\,"; the name must come out without the backslash (Jan 1 2027).
    ev = ("BEGIN:VEVENT\r\nDTSTART:20261212T033000Z\r\nSUMMARY:Mike Coykendall\\, Janis Carper and Nina Yates\r\n"
          "DESCRIPTION:Free admission\\, all ages. A night of songs.\r\nEND:VEVENT\r\n")
    cal = "BEGIN:VCALENDAR\r\nX-WR-CALNAME:Music Calendar\r\n" + ev + "END:VCALENDAR\r\n"
    got = sv.parse_switchback(cal, _dt.date(2026, 11, 8))
    wh = [e[1] for e in sv._wh_events(ev)]
    if ([r["title"] for r in got] != ["Mike Coykendall, Janis Carper and Nina Yates"] or not got[0].get("age")
            or wh != ["Mike Coykendall, Janis Carper and Nina Yates"]):
        print(f"  FAIL ics comma                  {got} {wh}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   switchback crlf            raw CRLF iCal -> 50 rows, 13 Drive posters, 21 blurbs")


def arbor_wp_check():
    """Nov 7 2026 auto-repair: arborbeerlodge.com moved to WordPress; the
    old ?format=json URL serves the HTML events page (runner capture ->
    fixtures/arbor-wp-events.html). Cards: poster, title, date+time, cover,
    age; trivia skipped; act name pulled out of 'Live Music with X at ...'."""
    import datetime as _dt
    rows = sv.parse_arbor(load("arbor-wp-events.html"), _dt.date(2026, 11, 7))
    got = [(r["date"], r["time"], r["title"], bool(r["imageUrl"]), r["price"], r["age"]) for r in rows]
    want = [("2026-11-07", "8:00 PM", "The Grande", True, "$5\u201310", ""),
            ("2026-11-07", "7:00 PM", "Writer\u2019s Round PDX & Open Mic", True, "Free", "all-ages")]
    if got != want:
        print(f"  FAIL arbor wordpress cards        {got}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   arbor wordpress cards         2 rows (trivia skipped); posters, times, cover, all-ages; JSON path kept")


def getdown_relaunch_check():
    """Nov 4 2026: thegetdownpdx.com moved to Next.js; the card grid is filled
    client-side from /api/collections?slug=events. The runner's capture
    (fixtures/getdown-nov2026.html) still carries one Event JSON-LD per show."""
    import datetime as _dt, json
    today = _dt.date(2026, 11, 4)
    bad = []
    rows = sv.parse_getdown(load("getdown-nov2026.html"), today)  # API offline -> JSON-LD
    if len(rows) != 25:
        bad.append(f"{len(rows)} JSON-LD rows (want 25)")
    if sum(1 for r in rows if r["imageUrl"]) != 25 or sum(1 for r in rows if r["time"]) != 25:
        bad.append("posters/times missing")
    by = {(r["date"], r["title"]): r for r in rows}
    r = by.get(("2026-11-11", "The 4 x 20s Comedy Show (seated show)"))
    if not r or r["time"] != "7:30 PM" or "tixr.com" not in r["venueUrl"]:
        bad.append(f"UTC->Portland date/time wrong: {r}")
    r = by.get(("2026-11-14", "Members Only [SOLD OUT]"))
    if not r or not r.get("soldOut"):
        bad.append("Members Only not sold out")
    if by.get(("2026-12-09", "Ripe"), {}).get("price") != "$27.50":
        bad.append("Ripe price")
    # The API shape the site's own script reads (gdNormalizeEvent field names).
    api = json.dumps({"items": [
        {"eventTitle": "Test Band", "startDate": "2026-11-06T04:00:00.000Z", "flyerImage": "https://x/p.jpg",
         "ticketLink": "https://www.tixr.com/groups/thegetdownpdx/events/test-1", "ticketStatus": "", "price": "20"},
        {"eventTitle": "Gone", "startDate": "2026-11-07T04:00:00.000Z", "ticketStatus": "Cancelled"},
        {"eventTitle": "Free Jam", "startDate": "2026-11-08T03:00:00Z", "isFree": True, "ticketStatus": "Sold Out"},
        {"eventTitle": "Brunch", "startDate": "2026-11-08T17:00:00Z"}]})
    a = sv.parse_getdown(api, today)
    if [(x["date"], x["time"]) for x in a] != [("2026-11-05", "8:00 PM"), ("2026-11-07", "7:00 PM"), ("2026-11-08", "")]:
        bad.append(f"api rows {[(x['date'], x['time']) for x in a]}")
    elif a[0].get("price") != "$20" or a[1].get("price") != "Free" or not a[1].get("soldOut") or not a[0]["imageUrl"]:
        bad.append(f"api fields {a[:2]}")
    old = sv.fetch
    sv.fetch = lambda u: api if "api/collections" in u else _no_network(u)
    try:
        both = sv.parse_getdown(load("getdown-nov2026.html"), today)
    finally:
        sv.fetch = old
    if len(both) != 28:
        bad.append(f"API+JSON-LD union {len(both)} (want 28)")
    if len(sv.parse_getdown(load("getdown.html"), today)) == 0:
        bad.append("old Webflow card path broke")
    if bad:
        print("  FAIL get down relaunch             " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   get down relaunch             Next.js capture -> 25 JSON-LD rows (posters, times, price, sold out); API shape read; union with API; old card path intact")


def goodfoot_doors_check():
    """Nov 10 2026: the runner was challenged on every Goodfoot attempt for
    4 days. Attempts rotate host + user agent (native first); a cleared events
    list feeds JSON-LD when the API is walled; a challenge page is captured."""
    import datetime as _dt, json, time as _time
    import fetch_headless as fh
    today = _dt.date(2026, 11, 10)
    bad, calls = [], []
    ld = json.dumps([
        {"@type": "Event", "name": "GREATERKIND (8pm Doors)", "startDate": "2026-11-10T20:00:00-08:00",
         "url": "https://thegoodfoot.com/events/greaterkind-8pm-doors-4/",
         "image": "https://thegoodfoot.com/wp-content/uploads/2026/10/IMG_0305-scaled.jpeg",
         "offers": {"@type": "Offer", "price": "8"}, "description": "<p>Funk and soul from Portland's own Greaterkind, two sets.</p>"},
        {"@type": "Event", "name": "SOUL STEW with DJ AQUAMAN &amp; FRIENDS (9pm Doors)", "startDate": "2026-11-13T00:00:00-08:00",
         "url": "https://thegoodfoot.com/events/soul-stew/", "image": {"url": "https://thegoodfoot.com/wp-content/uploads/s.jpg"}},
        {"@type": "Event", "name": "Triviology Upstairs", "startDate": "2026-11-11T19:00:00-08:00"}])
    listpage = f'<html><head><script type="application/ld+json">{ld}</script></head><body>list</body></html>'

    def fake(entry, api, wait_s=25, headed=False, ua=None, html_out=None):
        calls.append((entry.split("/")[2], ua))
        if len(calls) == 1:
            e = fh.HeadlessChallengeError("challenge did not clear within 40s (title='Just a moment...')")
            e.page_html = "<html><title>Just a moment...</title></html>"
            raise e
        html_out.append(listpage)
        raise fh.HeadlessChallengeError("challenge did not clear within 40s (title='Just a moment...')")

    old, old_sleep, old_snap = fh.fetch_headless_json, _time.sleep, sv.GOODFOOT_SNAPSHOT
    fh.fetch_headless_json, _time.sleep = fake, (lambda s: None)
    sv.GOODFOOT_SNAPSHOT = "/nonexistent/goodfoot_snapshot.json"   # live doors only here
    try:
        sv.EARLY_STOP_PAGES.pop("The Goodfoot", None)
        rows = sv.parse_goodfoot(None, today)
        note = sv.FETCH_NOTES.get("The Goodfoot", "")
        if calls != [("thegoodfoot.com", None), ("www.thegoodfoot.com", None)]:
            bad.append(f"door order {calls}")
        if "Just a moment" not in note or "3 events from the list page" not in note:
            bad.append(f"note {note!r}")
        by = {r["title"]: r for r in rows}
        g = by.get("GREATERKIND (8pm Doors)")
        if len(rows) != 2 or not g or g["time"] != "8:00 PM" or g.get("price") != "$8" or not g["imageUrl"] \
                or "Greaterkind" not in g.get("about", ""):
            bad.append(f"list rows {rows}")
        s2 = by.get("SOUL STEW with DJ AQUAMAN & FRIENDS (9pm Doors)")
        if not s2 or s2["time"] != "9:00 PM" or s2["date"] != "2026-11-13" or not s2["imageUrl"]:
            bad.append(f"midnight start -> doors guess {s2}")
        # All five doors challenged: nothing returned, challenge page kept for og/health.
        calls.clear()
        def walled(entry, api, **k):
            calls.append(1)
            e = fh.HeadlessChallengeError("x (title='Just a moment...')"); e.page_html = "<html>cf</html>"; raise e
        fh.fetch_headless_json = walled
        if sv.parse_goodfoot(None, today) or len(calls) != 5 or sv.EARLY_STOP_PAGES.pop("The Goodfoot", "") != "<html>cf</html>":
            bad.append("all-walled path")
        # API shape still read as before.
        fh.fetch_headless_json = lambda *a, **k: {"events": [
            {"title": "JUJUBA (8pm Doors) &#038; friends", "start_date": "2026-11-21 20:00:00",
             "url": "https://thegoodfoot.com/events/jujuba/?x=1", "image": {"url": "https://x/j.jpg"}, "cost": "$20"}]}
        a = sv.parse_goodfoot(None, today)
        if not a or a[0]["title"] != "JUJUBA (8pm Doors) & friends" or a[0]["time"] != "8:00 PM" \
                or a[0]["venueUrl"] != "https://thegoodfoot.com/events/jujuba/" or a[0].get("price") != "$20":
            bad.append(f"api rows {a}")
    finally:
        fh.fetch_headless_json, _time.sleep, sv.GOODFOOT_SNAPSHOT = old, old_sleep, old_snap
    if bad:
        print("  FAIL goodfoot doors                " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   goodfoot doors                native UA + both hosts; list-page JSON-LD when the API is walled (poster, time, price, about); challenge page captured")


def goodfoot_snapshot_check():
    """Nov 10 2026: when every live door is walled, The Goodfoot reads the
    web-reader snapshot of its .ics (goodfoot_snapshot.json) -- only if fresh,
    only rows that look like the site's own data -- and says so on feed health."""
    import datetime as _dt, json, tempfile, time as _time
    import fetch_headless as fh
    today = _dt.date(2026, 11, 10)
    bad = []
    snap = {"fetched": "2026-11-09", "events": [
        {"start_date": "2026-11-12 20:00:00", "title": "THE SWEET LILLIES (8pm Doors)",
         "url": "https://thegoodfoot.com/events/the-sweet-lillies-8pm-doors/",
         "image": {"url": "https://thegoodfoot.com/wp-content/uploads/2026/08/SL.jpg"}, "cost": "$15"},
        {"start_date": "2026-11-26 17:00:00", "title": "CLOSED FOR THANKSGIVING- See You Tomorrow",
         "url": "https://thegoodfoot.com/events/closed-for-thanksgiving-see-you-tomorrow/", "image": False, "cost": ""},
        {"start_date": "2026-11-09 20:00:00", "title": "Yesterday", "url": "https://thegoodfoot.com/events/y/", "image": False},
        {"start_date": "2026-11-20 21:00:00", "title": "Off-site link", "url": "https://evil.example/events/x/", "image": False},
        {"start_date": "2026-11-21 20:00:00", "title": "PDF poster", "url": "https://thegoodfoot.com/events/pdf/",
         "image": {"url": "https://thegoodfoot.com/wp-content/uploads/2026/01/p.pdf"}, "cost": "$12 Pre-sale/$15 Day of show"},
        {"start_date": "2026-13-01 20:00:00", "title": "Bad date", "url": "https://thegoodfoot.com/events/b/", "image": False}]}
    path = tempfile.mktemp(suffix=".json")
    json.dump(snap, open(path, "w"))
    def walled(entry, api, **k):
        e = fh.HeadlessChallengeError("x (title='Just a moment...')"); e.page_html = "<html>cf</html>"; raise e
    old, old_sleep, old_path = fh.fetch_headless_json, _time.sleep, sv.GOODFOOT_SNAPSHOT
    fh.fetch_headless_json, _time.sleep, sv.GOODFOOT_SNAPSHOT = walled, (lambda s: None), path
    try:
        sv.SNAPSHOT_NOTES.clear()
        rows = sv.parse_goodfoot(None, today)
        got = [(r["date"], r["title"], r["time"], r.get("price"), bool(r["imageUrl"])) for r in rows]
        if got != [("2026-11-12", "THE SWEET LILLIES (8pm Doors)", "8:00 PM", "$15", True),
                   ("2026-11-21", "PDF poster", "8:00 PM", "$12 Pre-sale/$15 Day of show", False)]:
            bad.append(f"rows {got}")
        if "snapshot of 2026-11-09" not in sv.FETCH_NOTES.get("The Goodfoot", ""):
            bad.append("fetch note")
        h = sv.net_health({}, {}, rows, today)
        if not any(i["kind"] == "note" and i["venue"] == "The Goodfoot" and "1 day(s) old" in i["text"] for i in h["items"]):
            bad.append(f"health note {h['items']}")
        # Stale snapshot: not used, venue scrapes 0 and the safety net takes over.
        snap["fetched"] = "2026-11-06"; json.dump(snap, open(path, "w")); sv.SNAPSHOT_NOTES.clear()
        if sv.parse_goodfoot(None, today) or sv.SNAPSHOT_NOTES:
            bad.append("stale snapshot used")
    finally:
        fh.fetch_headless_json, _time.sleep, sv.GOODFOOT_SNAPSHOT = old, old_sleep, old_path
        sv.SNAPSHOT_NOTES.clear(); sv.EARLY_STOP_PAGES.pop("The Goodfoot", None)
    if bad:
        print("  FAIL goodfoot snapshot             " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   goodfoot snapshot             walled -> fresh web-reader snapshot (validated rows, no closures, no PDF posters); health note; stale one ignored")


def bunkbar_relaunch_check():
    """Nov 19 2026: shows.bunksandwiches.com relaunched with hashed CSS-module
    names (_1UBMmW_eventCard), so the EventCard_ selector found nothing
    (health: zero). Fixture = the runner's og/health capture. The flight
    payload's SquadUp events are read first (local start_at, ticket URL,
    poster, description by $-reference, sold_out); the cards are the
    fallback and must still read both class styles."""
    import datetime as _dt
    if not os.path.exists(os.path.join(FIX, "bunkbar-nov2026.html")):
        print("  MISSING bunkbar-nov2026.html")
        sys.exit(1)
    html = load("bunkbar-nov2026.html")
    today = _dt.date(2026, 11, 19)
    rows = sv.parse_bunkbar(html, today)
    bad = []
    by = {r["title"]: r for r in rows}
    if len(rows) != 9:
        bad.append(f"{len(rows)} rows, want 9")
    if sum(1 for r in rows if r["imageUrl"].startswith("https://cdn.filepicker.io/")) != len(rows):
        bad.append("posters missing")
    if sum(1 for r in rows if r.get("ticketUrl", "").startswith("https://squadup.com/events/")) != len(rows):
        bad.append("SquadUp ticket links missing")
    wb = next((r for r in rows if r["title"].startswith("Wood Butcher")), {})
    if (wb.get("date"), wb.get("time"), wb.get("age")) != ("2026-11-20", "8:00 PM", "21+"):
        bad.append(f"Wood Butcher {wb.get('date')} {wb.get('time')} {wb.get('age')!r}")
    sf = next((r for r in rows if r["title"].startswith("Seth-Fest")), {})
    if (sf.get("date"), sf.get("time")) != ("2026-12-05", "8:00 PM"):
        bad.append(f"Seth-Fest {sf.get('date')} {sf.get('time')} (show 8pm, doors 7pm)")
    ba = by.get("BASIC, Abronia", {})
    if ba.get("price") or "Douglas McCombs" not in ba.get("about", ""):
        bad.append(f"BASIC description reference not resolved (price {ba.get('price')!r})")
    if (by.get("Thomas Dollbaum", {}).get("date"), by.get("Thomas Dollbaum", {}).get("time")) != ("2027-03-31", "7:00 PM"):
        bad.append("Thomas Dollbaum DST date/time")
    if not by.get("Veaux", {}).get("soldOut"):
        bad.append("Veaux not sold out")
    cards = sv.parse_bunkbar(re.sub(r"self\.__next_f\.push", "x", html), today)
    if len(cards) != 9 or not all(r["imageUrl"] and r["time"] for r in cards):
        bad.append(f"card fallback read {len(cards)} rows")
    old = sv.parse_bunkbar(re.sub(r"self\.__next_f\.push", "x", load("bunkbar.html")), TODAY)
    if len(old) != 10:
        bad.append(f"old EventCard_ markup fallback read {len(old)}")
    if bad:
        print("  FAIL bunkbar relaunch              " + "; ".join(bad))
        sys.exit(1)
    print(f"  ok   bunkbar relaunch              {len(rows)} rows from the flight payload; cards fallback reads both class styles")


def wonderlove_check():
    """Nov 16 2026: WonderLove (262 SE Main) hand-types its calendar as Divi
    cards. Bar programming (football, karaoke, markets, mixers, closures) is
    skipped; open mic, comedy, dance parties and NYE stay. Fixture captured
    from the Codespace Nov 16 2026; clock pinned to that day."""
    import datetime as _dt
    if not os.path.exists(os.path.join(FIX, "wonderlove-events.html")):
        print("  MISSING wonderlove-events.html")
        sys.exit(1)
    rows = sv.parse_wonderlove(load("wonderlove-events.html"), _dt.date(2026, 11, 16))
    bad = []
    titles = " / ".join(r["title"] for r in rows)
    if len(rows) < 5:
        bad.append(f"only {len(rows)} rows: {titles}")
    if any(re.search(r"(?i)football|karaoke|market|closed|mixer", r["title"]) for r in rows):
        bad.append(f"bar programming leaked: {titles}")
    if not any(r.get("contentType") == "comedy" and "Comedy" in r["title"].title() for r in rows):
        bad.append("Friendsgiving Comedy Night not tagged comedy")
    if sum(1 for r in rows if r["time"]) != len(rows):
        bad.append("rows without a time: " + ", ".join(r["title"] for r in rows if not r["time"]))
    if sum(1 for r in rows if r["imageUrl"]) < len(rows) - 1:
        bad.append("posters missing")
    nye = [r for r in rows if r["date"] == "2026-12-31"]
    if not nye or nye[0]["time"] != "9:00 PM" or nye[0]["age"] != "21+":
        bad.append(f"NYE row {nye[:1]}")
    if bad:
        print("  FAIL wonderlove                    " + "; ".join(bad))
        sys.exit(1)
    print(f"  ok   wonderlove                    {len(rows)} rows -- {titles}")
    # Dec 2 2026 runner capture: "Saturday, December12th" had no space.
    dec = sv.parse_wonderlove(load("wonderlove-dec2026.html"), _dt.date(2026, 12, 2))
    g = [r for r in dec if "GRINCHMAS" in r["title"].upper()]
    if not g or g[0]["date"] != "2026-12-12" or len(dec) != 14:
        print(f"  FAIL wonderlove dec               {len(dec)} rows, grinchmas {g[:1]}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   wonderlove dec                {len(dec)} rows; 'December12th' read as Dec 12")


def coverage_check():
    # Nov 23 2026: Polaris read page 1 of a paged calendar (15 shows, 3 weeks).
    import datetime as _d
    t = _d.date(2026, 11, 20)
    day = lambda n: (t + _d.timedelta(days=n)).isoformat()
    rows = ([{"venue": "Polaris Hall", "date": day(n), "title": f"P{n}"} for n in range(0, 19, 1)][:15]
            + [{"venue": "Wonder Ballroom", "date": day(n * 6), "title": f"W{n}"} for n in range(15)]
            + [{"venue": "Tigardville Station", "date": day(n * 3), "title": f"T{n}"} for n in range(8)]
            + [{"venue": "Spare Room", "date": day(n), "title": f"S{n}"} for n in range(4)])
    prev = [r for r in rows if r["title"] != "W14"]
    ln = sv.update_last_new({"Tigardville Station": "2026-10-03", "Wonder Ballroom": "2026-10-01"}, prev, rows, t)
    bad = []
    if ln["Wonder Ballroom"] != "2026-11-20":
        bad.append(f"new show not recorded {ln['Wonder Ballroom']}")
    if ln["Tigardville Station"] != "2026-10-03":
        bad.append("old date overwritten")
    # The mechanism, with the live OK lists set aside (Tigardville itself went
    # into STALE_OK on Nov 30 2026 after its own calendar was checked).
    _sok, _hok = sv.STALE_OK, sv.SHORT_HORIZON_OK
    sv.STALE_OK, sv.SHORT_HORIZON_OK = {}, {}
    got = {(i["venue"], i["kind"]) for i in sv.coverage_items(rows, ln, t)}
    want = {("Polaris Hall", "short"), ("Tigardville Station", "stale")}
    if got != want:
        bad.append(f"items {sorted(got)} want {sorted(want)}")
    h = sv.net_health({}, {}, rows, t, last_new=ln)
    if {(i["venue"], i["kind"]) for i in h["items"]} != want:
        bad.append("not in net_health")
    sv.STALE_OK = {"Tigardville Station": "test"}; sv.SHORT_HORIZON_OK = {"Polaris Hall": "test"}
    if sv.coverage_items(rows, ln, t):
        bad.append("OK lists did not silence their venues")
    sv.STALE_OK, sv.SHORT_HORIZON_OK = _sok, _hok
    fl = sv.coverage_flagged({"items": [{"venue": "A", "kind": "partial"}, {"venue": "B", "kind": "zero"},
                                        {"venue": "C", "kind": "short"}]})
    if fl != {"A": "partial", "C": "short"}:
        bad.append(f"coverage_flagged {fl} (partial should be captured, zero has its own capture)")
    if bad:
        print("  FAIL coverage audit                " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   coverage audit                a paged 3-week calendar flags 'short'; no new announcements in 21+ days flags 'stale'; small/weekly rooms and busy long calendars stay quiet")


def siteground_wait_check():
    # Nov 28 2026: SiteGround's "One moment, please..." check (Realm,
    # Vancouver Elks) must read as still-challenged so the browser waits for
    # its proof-of-work reload instead of parsing the check page.
    import fetch_headless as fh
    class P:
        def __init__(self, title, body): self.t, self.b = title, body
        def title(self): return self.t
        def inner_text(self, sel): return self.b
    # Dec 25 2026: read a pinned copy -- og/health/ is rewritten every build
    # (today's Elks capture is the real feed, not the check page).
    elks = load("elks-siteground-one-moment.html")
    cases = [
        (P("One moment, please...", "Please wait while your request is being verified..."), True),
        (P("", "Please wait while your request is being verified..."), True),
        (P("", ""), True),
        (P("", '{"events": []}'), False),
        (P("Events | Realm", "Upcoming shows"), False),
        (P("Robot Challenge Screen", "Please solve the captcha"), True),
    ]
    # Nov 29 2026: parked on SiteGround's check URL = not cleared yet.
    q = P("Events | Realm", "Upcoming shows"); q.url = "https://realmpdx.com/.well-known/sgcaptcha/?r=%2Fevents%2F"
    if not fh._looks_challenged(q):
        cases.append((q, True))
    bad = [i for i, (pg, want) in enumerate(cases) if fh._looks_challenged(pg) != want]
    if elks and "One moment, please" not in elks:
        bad.append("capture")
    if bad:
        print(f"  FAIL siteground wait              cases {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   siteground wait               'One moment, please...' keeps the browser waiting; JSON and real pages pass")


def browser_json_check():
    # Nov 29 2026: Vancouver Elks' Tribe JSON read through the browser tier
    # failed with JSONDecodeError at char 33234 -- the rendered tab isn't the
    # JSON. The raw response body wins; the HTML copy is unescaped.
    import fetch_headless as fh
    class R:
        def __init__(self, t): self.t = t
        def text(self): return self.t
    class P:
        def __init__(self, b, h): self.b, self.h = b, h
        def inner_text(self, sel): return self.b
        def content(self): return self.h
    ok = (fh._json_from_page(P("Pretty-print\n{bad", "<pre>{bad</pre>"), R('{"events": [{"title": "A & B"}]}'))
          == {"events": [{"title": "A & B"}]}
          and fh._json_from_page(P("junk", '<pre>{"a": "x &amp; y"}</pre>')) == {"a": "x & y"})
    if not ok:
        print("  FAIL browser json                 raw body / unescaped HTML not parsed")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   browser json                  raw response body first, unescaped HTML fallback")


def sqs_rediscover_check():
    # Dec 1 2026: Alberta Abbey's /eventcalendar?format=json 404ed on the
    # runner. A 404 on a sqs_rediscover source reads the homepage nav and
    # tries each events-looking link as ?format=json; the fixture JSON
    # stands in for the renamed collection.
    import requests
    fx = load("albertaabbey-sq.json")
    home = ('<nav><a href="/about">About</a><a href="/s/site.css">x</a>'
            '<a href="https://www.albertaabbey.org/calendar">Calendar</a>'
            '<a href="/upcoming-events/saw-the-musical">SAW</a>'
            '<a href="https://other.example.com/events">elsewhere</a></nav>')
    calls = []
    def fake(u):
        calls.append(u)
        if u.endswith("/eventcalendar?format=json"):
            raise requests.HTTPError("404 Client Error: Not Found for url: " + u)
        if u.rstrip("/") in ("https://www.albertaabbey.org", "https://albertaabbey.org"):
            return home
        if u == "https://www.albertaabbey.org/upcoming-events?format=json":
            return fx
        if u.endswith("?format=json"):
            return "<html>not json</html>"
        raise requests.HTTPError("404 " + u)
    cands = sv._sqs_candidates(home, "https://www.albertaabbey.org")
    page, used, h = sv.sqs_rediscover("https://www.albertaabbey.org/eventcalendar?format=json", fake)
    rows = sv.parse_albertaabbey(page, TODAY) if page else []
    miss = sv.sqs_rediscover("https://www.albertaabbey.org/eventcalendar?format=json",
                             lambda u: home if "format" not in u else (_ for _ in ()).throw(requests.HTTPError("404")))
    ok = (cands == ["https://www.albertaabbey.org/calendar", "https://www.albertaabbey.org/upcoming-events"]
          and used == "https://www.albertaabbey.org/upcoming-events?format=json"
          and len(rows) == 27 and miss[0] is None and miss[2] == home)
    if not ok:
        print(f"  FAIL sqs rediscover               cands={cands} used={used} rows={len(rows)} miss={miss[:2]}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   sqs rediscover                404 collection -> homepage nav -> renamed events JSON (25 rows)")


def abbey_rhp_series_check():
    # Dec 1 2026: Alberta Abbey's /events/ (RHP list view, unseen live) -- a
    # run card with one .rhp-event-series-dates line per night makes a row
    # per night; a wine class is skipped.
    html = ('<div class="rhpSingleEvent"><div class="rhp-events-event-image"><img src="https://x/bn.jpg"></div>'
            '<a id="eventTitle" class="url" href="https://albertaabbey.org/events/category/series/black-nativity/"><h2>Black Nativity</h2></a>'
            '<div class="rhp-event-series-dates"><span class="rhp-event-series-date">Fri, Dec 18</span> Show: 7:30 pm</div>'
            '<div class="rhp-event-series-dates"><span class="rhp-event-series-date">Sat, Dec 19</span> Show: 2 pm</div>'
            '<span class="rhp-event-cta"><a href="https://www.etix.com/ticket/p/1/black-nativity">Buy</a></span></div>'
            '<div class="rhpSingleEvent"><a id="eventTitle" class="url" href="https://albertaabbey.org/event/wine/"><h2>Wine Class</h2></a>'
            '<div class="singleEventDate">Sat, Dec 12</div></div><div class="upcomingWidget"></div>')
    rows = sv.parse_albertaabbey(html, datetime.date(2026, 12, 1))
    got = [(r["date"], r["time"], r["imageUrl"], r.get("ticketUrl", "")[:20]) for r in rows]
    want = [("2026-12-18", "7:30 PM", "https://x/bn.jpg", "https://www.etix.com"),
            ("2026-12-19", "2:00 PM", "https://x/bn.jpg", "https://www.etix.com")]
    if got != want:
        print(f"  FAIL abbey rhp series             {got}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   abbey rhp series              run card -> one row per night (time, poster, Etix); wine class skipped")


def wix_hasmore_check():
    # Dec 1 2026: Tomorrow's Verse's warmup said hasMore=False with 18 events
    # while the API had 68. The API is asked anyway; if it fails and the
    # warmup said complete, the warmup rows stand and nothing is degraded.
    import json as _j
    ev = lambda n: {"title": f"E{n}", "status": "SCHEDULED", "slug": f"e{n}",
                    "scheduling": {"config": {"startDate": f"2026-12-{n:02d}T03:00:00.000Z"}}}
    warm = {"appsWarmupData": {sv._WIX_EVENTS_APPDEF: {"w": {"instance": "tok",
            "events": {"events": [ev(2), ev(3)], "hasMore": False}}}}}
    page = '<script type="application/json" id="wix-warmup-data">' + _j.dumps(warm) + '</script>'
    class Resp:
        def __init__(self, code, body): self.status_code, self._b = code, body
        @property
        def text(self): return self._b if isinstance(self._b, str) else _j.dumps(self._b)
        def json(self): return self._b
        def raise_for_status(self): pass
    def make(api_ok):
        class S:
            cookies = {}
            def get(self, url, **k):
                return Resp(200, page) if "dynamicmodel" not in url else Resp(500, {})
            def post(self, url, **k):
                if not api_ok:
                    raise RuntimeError("api down")
                return Resp(200, {"events": [ev(2), ev(3), ev(9)], "total": 3})
        return S
    old = sv.requests.Session
    bad = []
    try:
        sv.requests.Session = make(True)
        n_ok = len(sv._wix_all_events("https://www.youenjoymybeer.com/events", page))
        sv.requests.Session = make(False)
        sv._DEGRADED_ORIGINS.clear()
        n_fail = len(sv._wix_all_events("https://www.youenjoymybeer.com/events", page))
        degraded = bool(sv._DEGRADED_ORIGINS)
    finally:
        sv.requests.Session = old
        sv._DEGRADED_ORIGINS.clear()
    if n_ok != 3:
        bad.append(f"API not asked when hasMore=False ({n_ok})")
    if n_fail != 2 or degraded:
        bad.append(f"fallback {n_fail}, degraded={degraded}")
    if bad:
        print("  FAIL wix hasMore                   " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   wix hasMore                   API read even when the warmup says hasMore=False; its failure falls back quietly")


def reser_archive_check():
    # Dec 3 2026: the "iCal" fallback serves thereser.org's plain events
    # archive (fixture = the runner's capture). Event pages carry the dates;
    # these are synthetic pages in WordPress post markup.
    import datetime as _d
    arch = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "reser-archive-dec2026.html"),
                encoding="utf-8").read()
    def page(title, body, img="https://thereser.org/wp-content/uploads/x.jpg", desc=""):
        return (f'<html><head><title>{title} | The Reser</title><meta property="og:title" content="{title} | The Reser">'
                f'<meta property="og:image" content="{img}"><meta property="og:description" content="{desc}"></head>'
                f'<body><header><a href="https://secure.thereser.org/account/login">Log in</a></header>'
                f'<div class="title-large">{title}</div><p class="grid-post-date">Posted November 9, 2026</p>'
                f'<div class="content">{body}</div><a href="https://secure.thereser.org/overview/1234">Buy tickets</a>'
                f'<footer>Open Tuesday, March 3 2:00 PM</footer></body></html>')
    pages = {
        "living-color": page("Living Colour", "Grammy-winning rock band Living Colour returns. Saturday, January 16, 2027 | 7:30 PM. All ages."),
        "3rd-annual-makeke-kalikimaka": page("3rd Annual M\u0101keke Kalikimaka", "Sunday, December 7 10:00 AM - 4:00 PM. Live music all day.",
                                             desc="Post-pandemic, there was an influx of markets in Oregon"),
        "an-evening-with-author-michael-christie": page("An Evening with Author Michael Christie", "Thursday, December 11 at 7 PM"),
        "camerata-pyp-winter-concert-beatles-concerto-grosso": page("Camerata PYP Winter Concert", "December 13, 2026 3pm and December 14, 2026 7:30pm"),
        "the-weary-blues-celebrating-langston-hughes-and-the-harlem-renaissance": page(
            "The Weary Blues", "A Broadway-style musical show. Langston Hughes was born February 1, 1902. Feb 7, 2027, 7:00 PM"),
        "conquest-requiem": page("Conquest Requiem", "Details coming soon. <a href='https://secure.thereser.org/2036/2040'>Tickets</a>"),
        "quiet-no-more": page("Quiet No More", "A choir concert. 3/6/2027 at 7:30 PM"),
    }
    asked = []
    def fake(u):
        asked.append(u)
        if "/events/page/" in u:
            return "<html><body>end</body></html>"
        if u == "https://secure.thereser.org/2036/2040":
            return "<html><body><h1>Conquest Requiem</h1><div class='tn-event-date'>Thu, Feb 26, 2027 7:30 PM</div></body></html>"
        slug = u.rstrip("/").rsplit("/", 1)[-1]
        return pages.get(slug, page("Something", "no date here"))
    old = sv.fetch
    sv.fetch = fake
    try:
        rows = sv.parse_reser(arch, _d.date(2026, 12, 3))
    finally:
        sv.fetch = old
    got = sorted((r["date"], r["time"], r["title"], bool(r["imageUrl"]), bool(r.get("ticketUrl"))) for r in rows)
    want = [("2026-12-13", "3:00 PM", "Camerata PYP Winter Concert", True, True),
            ("2026-12-14", "7:30 PM", "Camerata PYP Winter Concert", True, True),
            ("2027-01-16", "7:30 PM", "Living Colour", True, True),
            ("2027-02-07", "7:00 PM", "The Weary Blues", True, True),
            ("2027-02-26", "7:30 PM", "Conquest Requiem", True, True),
            ("2027-03-06", "7:30 PM", "Quiet No More", True, True)]
    import json
    wil = json.dumps({"events": [
        {"title": "Happy New Year!", "all_day": True, "start_date": "2027-01-01 00:00:00", "url": "u"},
        {"title": "Tony Pacini Trio", "all_day": False, "start_date": "2026-12-31 17:00:00", "url": "u"}]})
    wrows = [r["title"] for r in sv.parse_wilfs(wil, _d.date(2026, 12, 3))]
    if wrows != ["Tony Pacini Trio"]:
        print(f"  FAIL wilfs closure notice         {wrows}")
        print("GATE FAILURE")
        sys.exit(1)
    if got != want or not any("/events/page/2/" in u for u in asked):
        print(f"  FAIL reser archive                {got} {asked[:3]}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   reser archive                 events archive -> each event page; dates from the page, Posted/footer ignored; market + author talk out; numeric dates; undated page asks its secure.thereser.org ticket page; Wilfs closure notice skipped")


def reser_ics_check():
    # Dec 2 2026: The Reser's Tribe REST 404s; its iCal export is the fallback,
    # one list page per file, walked forward by tribe-bar-date.
    import datetime as _d
    def ev(day, hm, title, cats, img=True):
        lines = ["BEGIN:VEVENT", f"DTSTART;TZID=America/Los_Angeles:{day}T{hm}00",
                 f"SUMMARY:{title}", f"CATEGORIES:{cats}", f"URL:https://thereser.org/event/{title[:5].lower()}/"]
        if img:
            lines.append(f"ATTACH;FMTTYPE=image/jpeg:https://thereser.org/wp-content/uploads/{title[:3]}.jpg")
        lines += ["DESCRIPTION:All ages welcome", "END:VEVENT"]
        return "\r\n".join(lines)
    cal = lambda *e: "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n" + "\r\n".join(e) + "\r\nEND:VCALENDAR\r\n"
    p1 = cal(ev("20261213", "1930", "Haley Johnsen", "Concert,Music"),
             ev("20261214", "1900", "Improv Class", "Classes"),
             ev("20261215", "1400", "The Nutcracker", "Dance"))
    p2 = cal(ev("20270110", "1930", "Kalani Pe\\, a", "Concert"))
    asked = []
    old = sv.fetch
    sv.fetch = lambda u: (asked.append(u), p2 if "2026-12-16" in u else cal())[1]
    try:
        rows = sv.parse_reser(p1, _d.date(2026, 12, 2))
    finally:
        sv.fetch = old
    got = [(r["date"], r["time"], r["title"], bool(r["imageUrl"]), r["age"]) for r in rows]
    want = [("2026-12-13", "7:30 PM", "Haley Johnsen", True, "all-ages"),
            ("2026-12-15", "2:00 PM", "The Nutcracker", True, "all-ages"),
            ("2027-01-10", "7:30 PM", "Kalani Pe, a", True, "all-ages")]
    # _source_urls: fallbacks only while nothing has served
    src = {"name": "X", "urls": ["a"], "fallback_urls": ["b", "c"]}
    state = {"ok": False}
    seq = []
    for u in sv._source_urls(src, lambda: state["ok"]):
        seq.append(u)
        if u == "b":
            state["ok"] = True
    ok_seq = list(sv._source_urls({"name": "Y", "urls": ["a"], "fallback_urls": ["b"]}, lambda: True))
    sv.FETCH_NOTES.pop("X", None)
    if got != want or seq != ["a", "b"] or ok_seq != ["a"]:
        print(f"  FAIL reser ics                    {got} {seq} {ok_seq} {asked}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   reser ics                     REST 404 -> iCal export, categories kept, paged by date; fallback urls only on failure")


def wix_canceled_check():
    # Dec 2 2026: Tomorrow's Verse's weekly regulars were cancelled at the
    # source; the safety net must not hold cancelled nights.
    import datetime as _d
    origin = "https://www.youenjoymybeer.com"
    ev = lambda day, t: {"title": t, "status": "CANCELED", "slug": "x",
                         "scheduling": {"config": {"startDate": f"2026-12-{day:02d}T03:00:00.000Z"}}}
    sv.WIX_CANCELED[origin] = [ev(9, "Bluegrass & Brews")]
    sv.CANCELED_KEYS.clear()
    try:
        sv._wix_rows([], "Tomorrow's Verse", origin, _d.date(2026, 12, 2))
        keys = set(sv.CANCELED_KEYS)
        prev = [{"venue": "Tomorrow's Verse", "date": "2026-12-08", "title": "Bluegrass & Brews"},
                {"venue": "Tomorrow's Verse", "date": "2026-12-08", "title": "Bobby Vega"}]
        keep, _lg, rep = sv.safety_net([], prev, {}, {"Tomorrow's Verse": [60, 70]}, _d.date(2026, 12, 2),
                                       canceled=keys)
    finally:
        sv.WIX_CANCELED.clear(); sv.CANCELED_KEYS.clear()
    want_key = ("Tomorrow's Verse", "2026-12-08", "bluegrassbrews")
    if keys != {want_key} or [k["title"] for k in keep] != ["Bobby Vega"]:
        print(f"  FAIL wix canceled                 {keys} {keep}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   wix canceled                  source-cancelled nights become CANCELED_KEYS; the safety net skips them")


def dec3_batch_check():
    # Dec 3 2026: rooms from Nick's Facebook sweep. Fixtures are built from
    # what each source served in a real browser that day (Covert Café's and
    # Norse Hall's Google Calendars, Aurora Vineyards' Tribe REST, the Common
    # Loon's /api/data, MATO's venue + event pages), dated into the window.
    cov = sv.parse_covert(load("covert.ics"), TODAY)
    nor = sv.parse_norsehall(load("norsehall.ics"), TODAY)
    aur = sv.parse_aurora(load("aurora-tribe.json"), TODAY)
    cl = sv.parse_commonloon(load("commonloon-data.json"), TODAY)
    pages = json.loads(load("mato-coffinclub-events.json"))
    saved = sv.fetch
    sv.fetch = lambda u, *a, **k: pages[u]
    try:
        cof = sv.parse_coffinclub(load("mato-coffinclub.html"), TODAY)
    finally:
        sv.fetch = saved
    problems = []
    if len(cov) != 3 or any(re.search(r"(?i)open today|trivia|dragons|movies|poetry|free, 21\+|\d-\d", r["title"]) for r in cov) \
            or any(r.get("price") != "Free" or r.get("age") != "21+" for r in cov):
        problems.append(f"covert {[r['title'] for r in cov]}")
    dub = sv.parse_dublinpub(load("dublinpub.ics"), TODAY)
    if sorted(r["title"] for r in dub) != sorted(["Blues Jam w/ The Fabulous Badcats", "Irish Traditional Music Session", "Paul Lesinski", "Bart & Ted Ferguson", "Josh & Erin"]) \
            or any(r["venue"] != "Dublin Pub" or r.get("age") != "21+" or not r.get("time") for r in dub):
        problems.append(f"dublin {[(r['title'], r.get('time')) for r in dub]}")
    if [r["title"] for r in nor] != ["Portland Nordic Chorus Christmas Concert", "Hardanger Fiddle Concert with Loretta Kelley"]:
        problems.append(f"norse {[r['title'] for r in nor]}")
    if [r["title"] for r in aur] != ["Scott Austin", "Michelle Van Kleef", "Music by Jon", "Joni Harms"] or not aur[0].get("about"):
        problems.append(f"aurora {[r['title'] for r in aur]}")
    if len(cl) != 5 or cl[3]["time"] != "1:30 PM" or cl[1].get("about") != "With The Peppercorns, Complimentary Colors." \
            or not cl[1]["imageUrl"].startswith("https://commonloonpdx.com/api/img/") or cl[0]["price"] != "$10":
        problems.append(f"loon {[(r['title'], r['time'], r.get('price')) for r in cl]}")
    if [r["title"] for r in cof] != ["Blood Orchid: Cold Day In Hell", "Soriah, ESSES & Shield Maiden"] \
            or cof[0]["time"] != "8:30 PM" or cof[0].get("price") != "$15" or not cof[0].get("about"):
        problems.append(f"mato {[(r['title'], r['time'], r.get('price')) for r in cof]}")
    if problems:
        print("  FAIL dec3 batch                  " + " | ".join(problems))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec3 batch                    Covert (gcal, hours/trivia/D&D out, tails cut), Norse Hall (concerts only), Aurora (LIVE nights, act as title), Common Loon (/api/data), Coffin Club via MATO (house night out)")


def abbey_pages_check():
    # Dec 7 2026 (Monday spot audit): /events/ (runner capture) shows 11 dated
    # nights to Jan 10 and links rel=next /events/page/2/; page 2 is read.
    # Page 2 here is the capture with the Bubble Man card moved to Feb 13 and
    # retitled, so the panto rows repeat (deduped) and one new row lands.
    import datetime as _d
    p1 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "albertaabbey-events-dec2026.html"),
              encoding="utf-8").read()
    p2 = p1.replace("Amazing Bubble Man", "The Test Pattern Band").replace("Jan 10", "Feb 13")
    asked = []
    def fake(u):
        asked.append(u)
        if u == "https://albertaabbey.org/events/page/2/":
            return p2
        raise RuntimeError("unexpected " + u)
    old = sv.fetch
    sv.fetch = fake
    try:
        rows = sv.parse_albertaabbey(p1, _d.date(2026, 12, 7))
    finally:
        sv.fetch = old
    new = [r for r in rows if r["title"] == "The Test Pattern Band"]
    ok = (len(rows) == 8 and asked == ["https://albertaabbey.org/events/page/2/"]
          and len(new) == 1 and new[0]["date"] == "2027-02-13" and new[0]["time"] == "2:00 PM"
          and new[0]["imageUrl"] and new[0].get("ticketUrl")
          and max(r["date"] for r in rows if r["title"] != "The Test Pattern Band") == "2027-01-10")
    if not ok:
        print(f"  FAIL abbey pages                  {len(rows)} {asked} {new}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   abbey pages                   /events/ links page/2 -> read; repeats deduped; poster/time/ticket kept")


def strum_tls_check():
    # Dec 11 2026 (auto-repair): the runner's plain fetch got a 403 challenge
    # from strumpdx.com/shows/ two nights running while a web reader saw the
    # table (Dec 12, Dec 18, Jan 2, Jan 30, Apr 10). Source moved to the TLS
    # tier; the Dec 11 table in the site's markup still parses, with the new
    # Blast-O-Matics row, PM times and the one performer link.
    import datetime as _d
    src = [x for x in sv.SOURCES if x["name"].startswith("Strum PDX")]
    cell = '<td class="vc_table_cell"><span class="vc_table_content">%s</span></td>'
    def row(d, t, perf, style):
        return "<tr>" + cell % d + cell % t + cell % perf + cell % style + "</tr>"
    html = ('<table class="vc-table-plugin-theme-simple"><tr class="vc-th">' + cell % "Date" + cell % "Time"
            + cell % "Performer" + cell % "Style" + "</tr>"
            + row("12/12", "7:00", '<a href="https://www.strumpdx.com/erik-koskinen"a>Erik Koskinen &amp; Jon Neufeld, $15', "Roots/Americana")
            + row("12/18", "7:00", "Blast-O-Matics, $5", "Rockabilly")
            + row("1/2", "7:00", "THMPR featuring Steve Berlin + Mike Gamble, $10", "Jazz/Prog/Experimental")
            + row("1/30", "7:00", "Kelly Jones, $10", "Singer/Songwriter")
            + row("4/10", "7:00", "Luke Winslow-King, $20", "Blues/Roots") + "</table>")
    rows = sv.parse_strum(html, _d.date(2026, 12, 11))
    b = [r for r in rows if r["title"] == "Blast-O-Matics"]
    ok = (len(src) == 1 and src[0].get("tls") and len(rows) == 5 and b and b[0]["date"] == "2026-12-18"
          and all(r["time"] == "7:00 PM" for r in rows)
          and rows[0]["venueUrl"] == "https://www.strumpdx.com/erik-koskinen"
          and rows[-1]["date"] == "2027-04-10")
    if not ok:
        print(f"  FAIL strum tls                    {src} {rows}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   strum tls                     TLS tier; Dec 11 table -> 5 rows, Blast-O-Matics Dec 18, PM times")


def strum_snapshot_check():
    # Dec 12 2026 (auto-repair): Strum PDX stayed walled on every tier, the
    # windowed browser included ("HeadlessChallengeError", Cloudflare "Just a
    # moment..."). A walled source with "snapshot" falls back to the web
    # reader's copy through its own parser -- only while fresh.
    import datetime as _d, tempfile, os as _os
    src = [x for x in sv.SOURCES if x["name"].startswith("Strum PDX")][0]
    # Pinned to the Dec 11 copy in fixtures/ (Dec 13: the live snapshot is
    # refreshed by the repair task, so the test no longer reads it).
    fx = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "fixtures", "strum-snapshot-dec11.html")
    rows, f = sv.web_snapshot_rows(src, _d.date(2026, 12, 12), path=fx)
    stale, _ = sv.web_snapshot_rows(src, _d.date(2026, 12, 15), path=fx)
    live, lf = sv.web_snapshot_rows(src, _d.date.fromisoformat(
        __import__("re").search(r"fetched: (\d{4}-\d\d-\d\d)", open(_os.path.join(
            _os.path.dirname(_os.path.abspath(__file__)), src["snapshot"])).read()).group(1)))
    t = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False)
    t.write("<table><tr><td>12/20</td><td>7:00</td><td>No header</td><td>x</td></tr></table>"); t.close()
    nohead, _ = sv.web_snapshot_rows(src, _d.date(2026, 12, 12), path=t.name)
    _os.unlink(t.name)
    b = [r for r in rows if r["title"] == "Blast-O-Matics"]
    ok = (src.get("snapshot") == "snapshots/strum-pdx.html" and f == "2026-12-11" and len(rows) == 5
          and b and b[0]["date"] == "2026-12-18" and b[0]["time"] == "7:00 PM"
          and all(r["venue"] == "Strum PDX" for r in rows) and stale == [] and nohead == []
          and live and lf)
    if not ok:
        print(f"  FAIL strum snapshot               {f} {rows} {stale} {nohead}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   strum snapshot                walled -> Dec 11 web-reader copy, 5 rows; stale/unstamped ignored")



def seattle_city_check():
    """Seattle phase 1 (Dec 14 2026): build_city.py turns a Ticketmaster pull
    into Seattle rows through Portland's own passes -- aliases to canonical
    rooms, neighborhoods from the city table / ZIP / town, add-ons and past
    shows out, comedy tagged, a resale (Z) link sent to the room's own site --
    and the AEG reader splits a feed by venue. No network."""
    import datetime as _dt, copy
    sys.path.insert(0, HERE)
    import build_city as bc
    city = bc._city("seattle")
    today = _dt.date(2026, 12, 14)
    evs = json.load(open(os.path.join(FIX, "seattle-tm-sample.json")))["events"]
    info = bc.tm_venue_info(city, copy.deepcopy(evs))
    want = {"Neumos": "Capitol Hill", "Paramount Theatre": "Downtown", "Tractor Tavern": "Ballard",
            "Ballard Tiny Bar": "Ballard", "Meydenbauer Theatre": "Bellevue"}
    bad = {k: info.get(k, ("?",))[0] for k, v in want.items() if info.get(k, ("?",))[0] != v}
    evs2 = copy.deepcopy(evs)
    info = bc.tm_venue_info(city, evs2)
    rows = []
    saved = bc.bs._sv().VENUE_INFO
    bc.bs._sv().VENUE_INFO = info
    try:
        bc.bs.tm_apply(rows, evs2, today)
    finally:
        bc.bs._sv().VENUE_INFO = saved
    shows = bc.finish(rows, today, city)
    titles = sorted(s["title"] for s in shows)
    com = [s for s in shows if s.get("contentType") == "comedy"]
    z = [s for s in shows if s["venue"] == "Tractor Tavern"]
    aeg = bc.aeg_rows(open(os.path.join(FIX, "stumptownmusichall-aeg.json")).read(), _dt.date(2026, 12, 7), {"135169": "Test Room"})
    ok = (not bad and titles == ["Bellevue Jazz Night", "Resale Echo", "Some Band", "Taylor Tomlinson: Save Me", "Wolf Alice"]
          and len(com) == 1 and z and z[0]["venueUrl"] == "https://www.tractortavern.com/" and not z[0].get("ticketUrl")
          and aeg and all(r["venue"] == "Test Room" for r in aeg)
          and city.neighborhood("x", "", "Seattle", "98118") == "Columbia City" and city.neighborhood("x", "", "Tacoma", "98402") == "Tacoma")
    if not ok:
        print(f"  FAIL seattle city                 hoods off {bad}; titles {titles}; comedy {len(com)}; tractor {z[:1]}; aeg {len(aeg)}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   seattle city                  TM sample -> {len(shows)} rows (parking + past out, comedy tagged, Z -> venue site); AEG split {len(aeg)} rows")


def portland_dec31_check():
    """Dec 31 2026: The Old Church from its own calendar, comedy at Tomorrow Theater, Montavilla without TBD nights."""
    import datetime as _dt
    import json as _json
    D = _dt.date(2026, 12, 31)
    ev = lambda t, ms, **kw: {"eid": {"uid": "9", "tid": ms}, "when": {"start": {"millis": ms}, "allDay": False}, "content": dict({"summary": {"text": t},
         "description": {"text": "All ages."}, "customButtonLink": "https://aftontickets.com/x", "imageSets": [{"ownerId": "o", "id": "i"}]}, **kw)}
    oc = sv.parse_oldchurch(_json.dumps({"events": [ev("SOLD OUT! Candlelight: Tribute to Metallica", 1800844200000), ev("The Moth StorySLAM: Signs", 1799121600000),
         ev("FREE Lunchtime Concerts | Ellis-Bergman Duo", 1799265600000)]}), D)
    ok1 = [(r["date"], r["time"], r["title"], bool(r.get("soldOut")), r.get("price")) for r in oc] == [
        ("2027-01-24", "6:30 PM", "Candlelight: Tribute to Metallica", True, None), ("2027-01-06", "12:00 PM", "FREE Lunchtime Concerts | Ellis-Bergman Duo", False, "Free")] \
        and oc[0]["imageUrl"].endswith("/o/i/scaled_640.jpg")
    pe = lambda t: {"title": t, "start_date": "2027-01-15 19:00:00", "venue": {"venue": "PAM CUT&#8217;s Tomorrow Theater"}, "description": "", "url": "https://x.org/e"}
    pam = sv.parse_pam(_json.dumps({"events": [pe("Jenny Yang Stand Up"), pe("Last Laugh (1924)"), pe("Teen Wolf")]}), D)
    ok2 = [(r["venue"], r["title"], r.get("contentType")) for r in pam] == [("Tomorrow Theater", "Jenny Yang Stand Up", "comedy")]
    mo = sv.parse_montavilla("<p>January 1/1 Dave &amp; the Ghosts 1/30 TBD February 2/27 Black Slaxx WANNA PLAY AT</p>", D)
    ok3 = [r["title"] for r in mo] == ["Dave & the Ghosts", "Black Slaxx"]
    if not (ok1 and ok2 and ok3):
        print(f"  FAIL Portland Dec 31: {ok1} {ok2} {ok3}\n  {oc}\n  {pam}\n  {mo}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   Portland Dec 31: The Old Church's own calendar, Tomorrow Theater comedy, Montavilla Station")


def seattle_bluemoon_check():
    """Dec 31 2026: Blue Moon Tavern's calendar keeps its bands and drops crafts, karaoke, bingo and DJ nights."""
    import datetime as _dt
    import city_seattle as cs
    ev = lambda n, day, title, extra="": (f"BEGIN:VEVENT\r\nUID:{n}\r\nDTSTART;TZID=America/Los_Angeles:{day}T190000\r\n"
                                          f"DTEND;TZID=America/Los_Angeles:{day}T233000\r\n{extra}SUMMARY:{title}\r\nEND:VEVENT\r\n")
    ics = ("BEGIN:VCALENDAR\r\nX-WR-TIMEZONE:America/Los_Angeles\r\n" + ev(1, "20270102", " Brivele\\, Fruit Dove")
           + ev(2, "20270103", "Art & Crafts Night with Rosa! Come draw with us!") + ev(3, "20270103", "Karaoke With Rio!")
           + ev(4, "20270105", "DJsinaDiveBar! Bonus Tuesday! Open Decks all night long!") + ev(5, "20270112", "DJs in a Dive Bar: Vinyl Night")
           + ev(6, "20270119", "Bingo and Beats") + ev(7, "20270204", "Dad Band Karaoke")
           + ev(8, "20270104", "Andy Coe Band", "RRULE:FREQ=WEEKLY;BYDAY=MO\r\n") + "END:VCALENDAR\r\n")
    rows = cs.parse_bluemoon(ics, _dt.date(2026, 12, 31))
    band = [r["date"] for r in rows if r["title"] == "Andy Coe Band"]
    ok = [(r["date"], r["time"], r["title"], r["venue"]) for r in rows if r["title"] != "Andy Coe Band"] == [
        ("2027-01-02", "7:00 PM", "Brivele, Fruit Dove", "Blue Moon Tavern")] and band[:1] == ["2027-01-04"] and len(band) == 6
    if ok:
        print("  ok   Blue Moon Tavern: bands kept, crafts, karaoke, bingo and DJ nights dropped, a weekly band held to 45 days")
    else:
        print(f"  FAIL Blue Moon Tavern: {rows}")
        print("GATE FAILURE")
        sys.exit(1)


def seattle_round4_check():
    """Dec 31 2026: seven Seattle rooms read from their own lists (Tractor had 15 of its 82 nights, Sunset none)."""
    import datetime as _dt
    import json as _json
    import city_seattle as cs
    D = _dt.date(2026, 12, 31)
    card = lambda slug, title, day, where, badge="": (
        f'<div class="card confirm-card"><img class="consumer-order-img" src="https://s3.amazonaws.com/opendate-aws-assets/x/{slug}.jpg?1">'
        f'{badge and "<p><strong> " + badge + " </strong></p>"}<p class="mb-0 public-listing-text"><a class="public-listing-text" '
        f'href="https://app.opendate.io/e/{slug}?default_theme=true"><strong> {title} </strong></a></p><p class="mb-0 public-listing-date"> {day} </p>'
        f'<p class="mb-0 public-listing-date"> Doors: 7:30 PM - Show: 8:00 PM </p><p class="public-listing-text" title="{where} \u2022 Seattle, WA"> {where} \u2022 Seattle, WA </p></div>')
    tr = cs.parse_tractor(card("nye-797017", "Artist Home's 13th Annual NYE Bash!", "December 31, 2026", "Tractor Tavern", "SOLD OUT")
                          + card("humbird-1", "Tractor Presents: Humbird w/ guests AT The Sunset", "June 05, 2027", "Sunset Tavern")
                          + card("cb-2", "Somebody at Conor Byrne Pub", "March 12, 2027", "Conor Byrne Pub") + card("n-3", "Big Act", "March 13, 2027", "Neumos"), D)
    ok1 = [(r["venue"], r["title"], r["time"], bool(r.get("soldOut"))) for r in tr] == [
        ("Tractor Tavern", "Artist Home's 13th Annual NYE Bash!", "8:00 PM", True), ("Sunset Tavern", "Humbird w/ guests", "8:00 PM", False)] \
        and tr[0]["imageUrl"].endswith("nye-797017.jpg?1") and tr[0]["ticketUrl"] == "https://app.opendate.io/e/nye-797017"
    art = lambda name, start, btn: (
        f'<article><a class="dice_event-title" href="https://link.dice.fm/x">{name}</a><a class="dice_book-now">{btn}</a><span class="dice_price">$15.94</span>'
        '<script type="application/ld+json">' + _json.dumps([{"@type": "MusicEvent", "name": name, "image": "https://dice-media.imgix.net/a.jpg",
         "url": "https://dice.fm/event/" + name.lower().replace(" ", "-"), "startDate": start, "eventStatus": "EventScheduled",
         "description": "Advance: $12. Doors 8pm. 21+"}]) + '</script></article>')
    page = art("Silvertooth", "2027-01-03T04:00:00Z", "Buy now") + art("Full Night", "2027-01-05T04:30:00Z", "Join the waiting list")
    su = cs.parse_sunset(page + page, D)
    ok2 = [(r["date"], r["time"], r["title"], r["price"], r["age"], bool(r.get("soldOut"))) for r in su] == [
        ("2027-01-02", "8:00 PM", "Silvertooth", "$15.94", "21+", False), ("2027-01-04", "8:30 PM", "Full Night", "$15.94", "21+", True)]
    v = lambda kind, room, slug, title: (
        f'<article class="card" data-kind="{kind}"><a class="row-art"><img src="https://s3.amazonaws.com/{slug}.jpg"></a><p class="meta">Sat, Jan 9, 6:00 PM \u00b7 {room}</p>'
        f'<h2><a href="https://opendatecal.theveraproject.org/events/{slug}-january-09-2027-802869/">{title}</a></h2><a class="cta">Buy Tickets</a></article>')
    ve = cs.parse_vera(v("shows", "Main Stage", "fear-of-horses", "Fear of Horses") + v("classes", "Gallery", "sound-101", "Sound 101")
                       + v("shows", "Black Lodge", "dear-nora", "Dear Nora") + v("shows", "Quality Flea Center", "haywire", "Haywire"), D)
    want = [("The Vera Project", "2027-01-09", "6:00 PM", "Fear of Horses", "all-ages")] + (
        [("Black Lodge", "2027-01-09", "6:00 PM", "Dear Nora", "")] if "Black Lodge" in cs.VENUES else [])
    ok3 = [(r["venue"], r["date"], r["time"], r["title"], r["age"]) for r in ve] == want
    vp = lambda n, room, st="Tickets": {"name": n, "date": "2027-01-08", "doorTime": "20:00:00", "startTime": "21:00:00", "minimumAge": 21, "support": "",
                                        "status": st, "ticketsUrl": "https://t.co/x", "venue": {"name": room},
                                        "announceImages": [{"highlighted": False, "versions": {"cover": {"src": "https://a/2.jpg"}}},
                                                           {"highlighted": True, "versions": {"cover": {"src": "https://a/1.jpg"}}}]}
    ab = cs._venuepilot({"Add-a-Ball Amusements": "Add-a-Ball"}, "https://add-a-ball.com/")(_json.dumps({"data": {"paginatedEvents": {"collection": [
        vp("Okay Tomorrow ", "Add-a-Ball Amusements"), vp("Trivia Night", "Add-a-Ball Amusements"), vp("Elsewhere", "Other Room"), vp("Off", "Add-a-Ball Amusements", "Canceled")]}}}), D)
    ok4 = [(r["title"], r["time"], r["age"], r["imageUrl"]) for r in ab] == [("Okay Tomorrow", "9:00 PM", "21+", "https://a/1.jpg")]
    with open(os.path.join(HERE, "fixtures", "seattle-clockout.html"), encoding="utf-8") as fh:
        co = cs.parse_clockout(fh.read(), D)
    ok5 = len(co) == 9 and not any("Movie" in r["title"] or "Trivia" in r["title"] or "Presents: Clock" in r["title"] for r in co) \
        and any(r["title"].startswith("TUSH") and r.get("soldOut") for r in co) and all(r["imageUrl"] and r["ticketUrl"] for r in co)
    ms = lambda d: int(_dt.datetime.fromisoformat(d).timestamp() * 1000)
    rb = cs.parse_rabbitbox(_json.dumps({"upcoming": [
        {"title": "The Jaws of Brooklyn &amp; Blackie", "startDate": ms("2027-01-08T03:00:00+00:00"), "fullUrl": "/events/jaws", "assetUrl": "https://images.squarespace-cdn.com/a.jpg"},
        {"title": "The Triple Door presents Christie Len\u00e9e", "startDate": ms("2027-01-29T03:00:00+00:00"), "fullUrl": "/events/cl"}]}), D)
    ok6 = [r["title"] for r in rb] == ["The Jaws of Brooklyn & Blackie"]   # Triple Door's own reader has its nights here
    tm = lambda v, t: {"venue": v, "date": "2027-03-27", "title": t}
    td = cs.tidy([tm("Neumos", "Dan & Peggy Reeder (w/ Sam Kind)"), tm("Tractor Tavern", "Tractor Presents: Dan and Peggy Reeder AT Neumos"),
                  tm("Tractor Tavern", "Tractor Presents: Thomas Dollbaum w/ guests AT The Sunset"), tm("Tractor Tavern", "Delicate Steve"),
                  tm("The Rabbit Box", "Cory Branan at The Rabbit Box"), tm("Tractor Tavern", "Bonnie (2-Show Pass)")])
    ok6 = ok6 and [(r["venue"], r["title"]) for r in td] == [("Neumos", "Dan & Peggy Reeder (w/ Sam Kind)"), ("Sunset Tavern", "Thomas Dollbaum w/ guests"),
                                                             ("Tractor Tavern", "Delicate Steve"), ("The Rabbit Box", "Cory Branan")]
    if all((ok1, ok2, ok3, ok4, ok5, ok6)):
        print("  ok   Seattle round 4: Tractor, Sunset, Vera, Add-a-Ball, Clock-Out and Rabbit Box from their own lists")
    else:
        print(f"  FAIL Seattle round 4: {ok1} {ok2} {ok3} {ok4} {ok5} {ok6}\n  {tr}\n  {su}\n  {ve}\n  {rb}")
        print("GATE FAILURE")
        sys.exit(1)


def seattle_safety_net_check():
    """Dec 21 2026: Central Saloon's site challenged the runner on Dec 19 and 21 and all its nights left
    the Seattle feed. A city room that scrapes 0 keeps its last good nights for 7 days, then drops."""
    import datetime as _dt
    import build_city as bc
    D = _dt.date
    r = lambda v, d, t: {"venue": v, "date": d, "title": t}
    good = [r("Central Saloon", "2026-12-22", "A"), r("Central Saloon", "2027-01-09", "B"), r("Neumos", "2026-12-30", "C")]
    neu = [good[2]]
    n1, st = bc.hold_missing(good, D(2026, 12, 20), {})
    n2, st = bc.hold_missing(neu, D(2026, 12, 21), st)
    n3, st3 = bc.hold_missing(neu, D(2026, 12, 25), st)
    n4, _ = bc.hold_missing(neu, D(2026, 12, 28), st3)
    n5, st5 = bc.hold_missing(good, D(2026, 12, 25), st3)
    got = [len(n1), len(n2), len(n3), len(n4), len(n5)]
    if got != [3, 3, 2, 1, 3] or st5["last_good"]["Central Saloon"] != "2026-12-25" or st3["hist"]["Central Saloon"] != [2]:
        print(f"  FAIL seattle safety net            {got} {st5['last_good']} {st3['hist']}")
        print("GATE FAILURE")
        sys.exit(1)
    # Dec 31 2026: Fallout's list skipped seven nights that were on sale. A patchy room keeps them 3 days, not a replaced slot.
    f = [dict(r("Fallout Theater", d, t), time="7:00 PM") for d, t in (("2027-01-09", "A"), ("2027-01-16", "B"), ("2027-01-31", "C"))]
    P, new = {"Fallout Theater"}, dict(f[1], title="Someone Else")
    _a, s0 = bc.hold_missing(f, D(2026, 12, 31), {}, patchy=P)
    a, s1 = bc.hold_missing([f[0], new], D(2027, 1, 1), s0, patchy=P)
    b, s2 = bc.hold_missing([f[0], new], D(2027, 1, 3), s1, patchy=P)
    c, _s = bc.hold_missing([f[0], new], D(2027, 1, 4), s2, patchy=P)
    n, _s = bc.hold_missing([f[0], new], D(2027, 1, 1), s0)
    if [[x["title"] for x in y] for y in (a, b, c, n)] != [["A", "Someone Else", "C"]] * 2 + [["A", "Someone Else"]] * 2:
        print(f"  FAIL patchy room                   {a} {b} {c} {n}")
        print("GATE FAILURE")
        sys.exit(1)
    # and the show-more list is read again when it falls short of the page's own total
    import fetch_headless as fh
    import scrape_venues as sv
    ev = lambda i: {"id": str(i), "name": f"Show {i}", "url": f"https://www.eventbrite.com/e/{i}", "start_date": "2027-01-09",
                    "start_time": "19:00", "primary_organizer_id": "77"}
    page = '"hasMoreUpcoming": true "primary_organizer_id": "77" "upcomingEventsTotal": 3'
    calls, was, was_get = [], fh.fetch_headless_capture, sv.fetch_tls
    def cap(*a, **k):
        calls.append(k.get("scrolls") or 0)
        return [("https://x/api/", 200, json.dumps({"events": [ev(i) for i in ((1, 2) if len(calls) == 1 else (2, 3))]}))]
    def no(url): raise RuntimeError("403")
    fh.fetch_headless_capture, sv.fetch_tls = cap, no
    try:
        got = {e["id"] for e in sv._eb_more_events(page, label="Test", org_url="https://www.eventbrite.com/o/test-77")}
    finally:
        fh.fetch_headless_capture, sv.fetch_tls = was, was_get
    if got != {"1", "2", "3"} or len(calls) != 2 or min(calls) < 6:
        print(f"  FAIL eventbrite second read        {got} {len(calls)}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   seattle safety net            blocked room held 7 days, past nights drop, then expires; recovers clean")


def city_archive_check():
    """Dec 31 2026: a city keeps its past shows (archive.json) and their pages, like Portland; the sitemap leaves them out."""
    import datetime as _dt
    import tempfile
    import build_city as bc
    city, r = bc._city("seattle"), lambda d, t: {"venue": "Neumos", "date": d, "title": t, "time": "8:00 PM"}
    portland, T = bc.bs.ARCHIVE, bc._today()
    day = lambda n: (T + _dt.timedelta(days=n)).isoformat()
    with tempfile.TemporaryDirectory() as d:
        bc.archive_past(d, [[r(day(-1), "Old One")]], T - _dt.timedelta(days=1), city)
        now = [r(day(0), "Tonight"), r(day(3), "Later")]
        past = bc.archive_past(d, [now, [r(day(-1), "Old One"), r(day(0), "Pulled Early")]], T, city)
        bc.write_pages(city, now, [], d, past)
        pages = set(os.listdir(os.path.join(d, "show")))
        sm = open(os.path.join(d, "sitemap.xml")).read()
    names = sorted(s["title"] for s in past)
    want = {f"{day(-1)}-neumos-old-one", f"{day(0)}-neumos-pulled-early", f"{day(0)}-neumos-tonight", f"{day(3)}-neumos-later"}
    if (names != ["Old One", "Pulled Early", "Tonight"] or not want <= pages or "old-one" in sm or "neumos-tonight" not in sm
            or bc.bs.ARCHIVE != portland):
        print(f"  FAIL city archive                  {names}; pages missing {want - pages}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   city archive                  past shows kept once, pages stay up, sitemap upcoming only")


def city_health_check():
    """Dec 31 2026 (Nick: "feed health is the #1 priority"): a city's feed carries Portland's health report. A dead
    room, an empty page, a half-read calendar, a stuck list and a room running dry are each named; its tables are its
    own and Portland's come back; the page of a room that failed is kept."""
    import datetime as _dt, tempfile
    import build_city as bc
    sv, city, T = bc.bs._sv(), bc._city("seattle"), _dt.date(2026, 12, 31)
    r = lambda v, d, t: {"venue": v, "date": d, "title": t, "time": "8:00 PM"}
    day = lambda n: (T + _dt.timedelta(days=n)).isoformat()
    class C:
        KEY, VENUES, SOURCES = "seattle", {}, [
            {"name": "Dead (x)", "parser": lambda t, d: [], "urls": ["u/dead"]},
            {"name": "Blank (x)", "parser": lambda t, d: [], "urls": ["u/blank"]},
            {"name": "Dry (x)", "parser": lambda t, d: [r("Dry", day(0), "One")] if t == "ok1" else [], "urls": lambda d: ["u/ok1", "u/month2"]},
            {"name": "Stuck (x)", "parser": lambda t, d: [r("Stuck", day(40 + i), f"S{i}") for i in range(4)], "urls": ["u/ok"]}]
    old = {"last_good": {"Dead": day(-2), "Dry": day(-1), "Stuck": day(-1)}, "hist": {"Dead": [3], "Dry": [9, 7, 5, 3], "Stuck": [4]},
           "last_new": {"Stuck": day(-30), "Dry": day(-3)},
           "rows": [r("Dead", day(5), "D")] + [r("Stuck", day(40 + i), f"S{i}") for i in range(4)] + [r("Dry", day(0), "One")]}
    keep = (sv.fetch, bc.RETRY_WAIT, bc.probe_pages, bc.HERE, sv.STALE_OK, sv.CAPTURE_DIR)
    def fetch(u):
        if u in ("u/dead", "u/month2"):
            raise OSError("no answer")
        return u[2:]
    try:
        with tempfile.TemporaryDirectory() as d:
            sv.fetch, bc.RETRY_WAIT, bc.probe_pages, bc.HERE = fetch, 0, lambda c: {}, d
            zero, net = [], {}
            with bc.city_tables(C):
                read = bc.run_sources(C, T, zero, {})
                _rows, st = bc.hold_missing(read, T, old, net)
                h = bc.feed_health(C, read, net, st, old, zero, T)
            pages = sorted(os.listdir(os.path.join(d, "seattle", "health")))
    finally:
        sv.fetch, bc.RETRY_WAIT, bc.probe_pages, bc.HERE = keep[:4]
    got = sorted((i["venue"], i["kind"]) for i in h["items"])
    want = [("Blank", "empty"), ("Dead", "zero"), ("Dry", "note"), ("Dry", "short"), ("Stuck", "stale")]
    if got != want or (sv.STALE_OK, sv.CAPTURE_DIR) != keep[4:] or pages != ["blank-x.html", "index.json"] or "last_new" not in st:
        print(f"  FAIL city health                   {got} {pages}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   city health                   dead, blank, half-read, stuck and running-dry rooms all named; Portland's tables untouched")


def record_stores_check():
    """Jan 1 2027: in-stores at Easy Street Records (Seattle) and Waterloo Records (Austin). Both samples are rebuilt from
    the pages' text, so they also try other tag layouts."""
    import datetime as _dt
    import city_seattle as cs, city_austin as ca
    T, bad = _dt.date(2027, 1, 1), []
    want = [("2027-01-09", "7:00 PM", "Princess Pulpit Live In-Store", "Free", "All Ages"),
            ("2027-03-13", "7:00 PM", "Carissa's Wierd Live In-Store", "Free", "")]
    page = ("<article><h1>IN-STORE EVENTS AT EASY STREET RECORDS</h1><p>Princess Pulpit Live In-Store</p><p>1/9/27 @ 7pm</p><p>Free &amp; All Ages</p>"
            "<p>Music Quiz<br>Free to Play! All Ages! Kitchen Open Late (7:00PM)<br>1st Round: 6:30PM<br>2nd Round: 7:30PM</p><p>1/11/27</p>"
            "<p>Carissa's Wierd Live In-Store</p><p>3/13/27 @ 7pm</p><p>Performance is Free;<br>to attend the Meet &amp; Greet, preorder</p>"
            "<p>PAST IN-STORES ARCHIVE:</p><p>2018 In-Stores</p></article>")
    for p in (page, page.replace("</p><p>", "<br>"), page.replace("Pulpit Live", "Pulpit<br>Live"), page.replace("1/9/27 @ 7pm", "<b>1/9/27</b> @ <i>7pm</i>")):
        got = [(r["date"], r["time"], r["title"], r.get("price", ""), r["age"]) for r in cs.parse_easystreet(p, T)]
        if got != want:
            bad.append(f"easy street {got}")
    post = lambda t, d, body="": (f'<entry><published>{d}T10:00:00-06:00</published><link rel="alternate" href="https://waterloorecords.com/blogs/store-events/x"/>'
                                  f'<title>{t}</title><content type="html"><![CDATA[{body}]]></content></entry>')
    feed = '<?xml version="1.0"?><feed><title>Waterloo Records - Store Events</title>' + "".join([
        post("HAPPY HOLIDAYS AUSTIN!", "2026-12-30"),
        post("WOMEN ON A MISSION Live Broadcast at Waterloo: Thursday, December 31st at 11:00am", "2026-12-29"),
        post("JANE WIEDLIN Book Signing at Waterloo: Friday, February 19th at 7:00pm", "2026-12-29"),
        post("THE WELL In-Store Performance &amp; Record Signing at Waterloo: Thursday, January 14th at 5:00pm", "2026-12-29",
             '<img src="https://cdn.shopify.com/s/files/1/a/well.jpg?v=1">'),
        post("VOXTROT In-Store Performance at Waterloo: Friday, February 27th at 5:30pm", "2026-02-10")]) + "</feed>"
    got = [(r["date"], r["time"], r["title"], r["imageUrl"]) for r in ca.parse_waterloo(feed, T)]
    if got != [("2027-01-14", "5:00 PM", "THE WELL In-Store Performance & Record Signing", "https://cdn.shopify.com/s/files/1/a/well.jpg")]:
        bad.append(f"waterloo {got}")
    if bad:
        print("  FAIL record stores:", *bad, sep="\n    ")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   record stores                 Easy Street's in-stores, Waterloo's feed without signings, broadcasts or last year's posts")


def seattle_dec31_check():
    """Dec 31 2026: the Triple Door's January was never opened, and a month grid's last cells are the next month's
    first days; Little Red Hen's next month is cal_jan27.html; Darrell's and Egan's typed lists."""
    import datetime as _dt
    import city_seattle as cs
    T = _dt.date(2026, 12, 31)
    rd = lambda f: open(os.path.join(FIX, f), encoding="utf-8").read()
    td = cs.parse_tripledoor(rd("seattle-tripledoor-jan.html"), T)
    da, eg = cs.parse_darrells(rd("seattle-darrells-cal.html"), T), cs.parse_egans(rd("seattle-egans-schedule.html"), T)
    ok = (len(td) == 24 and sum(x["title"] == "Los Lobos" for x in td) == 4 and not any("Fatlesque" in x["title"] for x in td)
          and [x["venue"] for x in td if "Rabbit Box" in x["title"]] == ["The Rabbit Box"]
          and cs.tripledoor_urls(T)[1].endswith("?month=1&year=2027") and cs.littleredhen_urls(T)[1].endswith("/cal_jan27.html")
          and len(da) == 21 and da[1]["title"] == "DELUSIONARIES w/ SPIDER LOUNGE, THE SLIDING EIGHTS" and da[1]["price"] == "$10"
          and da[-1]["date"] == "2027-02-20" and len(eg) == 13 and eg[4]["age"] == "21+" and eg[2]["title"] == "Jeff Busch Trio")
    if not ok:
        print(f"  FAIL seattle dec 31                tripledoor {len(td)} darrells {len(da)} egans {len(eg)}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   seattle dec 31                Triple Door's next month 24, Darrell's 21, Egan's 13")


def seattle_comedy_check():
    """Dec 31 2026: Seattle's comedy clubs. Open mics, classes, a movie and shows in another bar stay out; one set
    listed twice at two prices is one row; a doors time is never given as the show time."""
    import datetime as _dt
    import city_seattle as cs
    T, read = _dt.date(2026, 12, 31), lambda f: open(os.path.join(FIX, f), encoding="utf-8").read()
    em = cs.parse_emerald(read("seattle-emerald-dec2026.html"), T)
    la = cs.parse_laughs(read("seattle-laughs-dec2026.json"), T)
    up = cs.parse_unexpected(read("seattle-unexpected-dec2026.json"), T)
    when = lambda name: [(r["date"], r["time"]) for r in la if r["title"] == name]
    ok = (len(em) == 8 and (em[0]["title"], em[0]["date"], em[0]["time"]) == ("Chris Higgins", "2026-12-31", "7:30 PM")
          and when("Isabel Hagen") == [("2027-04-03", "7:15 PM"), ("2027-04-03", "9:30 PM")]
          and when("Jackie Kashian") == [("2027-02-26", ""), ("2027-02-27", "")] and when("Ruben Ramirez") == [("2027-04-08", "8:00 PM")]
          and len(when("Wednesday Night Comedy Mix")) == 18 and not any("Gremlins" in r["title"] or "Class" in r["title"] for r in la)
          and len(up) == 14 and not any("Workshop" in r["title"] or "Jules" in r["title"] for r in up)
          and all(r["contentType"] == "comedy" for r in em + la + up))
    if not ok:
        print(f"  FAIL seattle comedy                emerald {len(em)} laughs {len(la)} unexpected {len(up)}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   seattle comedy                 Emerald City 8, Laughs, Unexpected Productions 14; mics, classes and doors times out")


def seattle_whole_lists_check():
    """Dec 31 2026: Neumos and Barboza were read from the 12 nights on the page (Load More holds the rest) and Central
    Saloon from its home page's next 12. The Load More answer is a JSON string of the same markup; a cancelled night,
    the neighbor room's night and a bare "with Special Guests" stay out; the old page is opened only when the new one
    fails; a show already listed under Ticketmaster's title keeps its address."""
    import datetime as _dt
    import build_city as bc, build_shows as bs, city_seattle as cs
    sv = bs._sv()
    T = _dt.date(2026, 12, 31)
    def item(day, title, tag="", time="7:00 PM", room="", off=False):
        return (f'<div class="eventItem entry  clearfix"><div class="info clearfix"><h3 class="title "><a href="https://x/events/detail/{title}" '
                f'title="More Info">{title}</a></h3>' + (f'<h4 class="tagline">\n\t\t{tag}\t</h4>' if tag else "") +
                f'<div class="date" aria-label="{day}"></div><div class="meta"><div class="time">Doors: {time}</div>'
                f'<div class="age">All Ages to Enter, 21 & Over to Drink</div>' + (f'<div class="location">{room}</div>' if room else "") +
                f'</div></div><div class="buttons"><a href="https://www.axs.com/events/1" class="tickets" data-canceled="false">'
                f'{"Cancelled" if off else "Buy Tickets"}</a></div></div>')
    old = open(os.path.join(FIX, "seattle-neumos-events.html"), encoding="utf-8").read()
    same = cs.parse_neumos(json.dumps(old), _dt.date(2026, 12, 14)) == cs.parse_neumos(old, _dt.date(2026, 12, 14))
    nm = cs.parse_neumos(json.dumps(item("September  4 2027", "Osees") + item("March 15 2027", "Bo Staloch", "RYMAN")), T)
    ba = cs.parse_barboza(json.dumps(item("December 31 2026", "NYE", room="Neumos") + item("April  2 2027", "SOAK", room="Barboza", off=True)
         + item("January 31 2027", "Nat & Alex Wolff", "with Special Guests", room="Barboza") + item("June 17 2027", "Xana", "with Special Guests!")), T)
    ld = lambda d, n: '<script type="application/ld+json">' + json.dumps({"@type": "Event", "startDate": d, "name": n, "eventStatus":
         "https://schema.org/EventScheduled", "description": "7pm Doors 8pm Show $22 Adv. 21+"}) + "</script>"
    ce = cs.parse_centralsaloon(ld("2027-02-18", "*** POSTPONED ***  JACQUELINE TABOR || Residency") + ld("2027-03-31", "Surfing For Daisy"), T)
    pin = [dict(x) for x in nm]
    bs.pin_renamed_slugs(pin, [{"date": "2027-03-15", "venue": "Neumos", "title": "Bo Staloch - The 'Too Big, Too Big' Tour", "time": "7:00 PM"}], "2026-12-31")
    class C:
        KEY, SOURCES = "seattle", [{"name": "A (x)", "parser": lambda t, d: [{"venue": "A", "date": "2027-01-02", "title": t}], "urls": ["u/new"], "fallback_urls": ["u/old"]}]
        VENUES = {}
    keep, asked = (sv.fetch, bc.RETRY_WAIT, bc.probe_pages, sv.fetch_tls), []
    def fetch(bad):
        def f(u):
            asked.append(u)
            if u == bad:
                raise OSError("no answer")
            return u
        return f
    doors = []
    try:
        bc.RETRY_WAIT, bc.probe_pages = 0, lambda c: {}
        for bad in (None, "u/new"):
            asked.clear(); sv.fetch = fetch(bad); zero = []
            doors.append(([r["title"] for r in bc.run_sources(C, T, zero, {})], list(asked), [z[1][:5] for z in zero]))
        def refuse(u):
            raise sv.TLSHTTPError(406, u)
        sv.fetch_tls, sv.fetch = refuse, lambda u: "plain " + u
        other = bc._read({"name": "A (x)", "tls": True}, "u", {})
    finally:
        sv.fetch, bc.RETRY_WAIT, bc.probe_pages, sv.fetch_tls = keep
    ok = (same and other == "plain u" and [(r["venue"], r["date"], r["title"], r["age"]) for r in nm] == [("Neumos", "2027-09-04", "Osees", "all-ages"), ("Neumos", "2027-03-15", "Bo Staloch (w/ RYMAN)", "all-ages")]
          and [(r["venue"], r["title"]) for r in ba] == [("Barboza", "Nat & Alex Wolff"), ("Barboza", "Xana")]
          and [(r["title"], r["time"], r["price"]) for r in ce] == [("Surfing For Daisy", "8:00 PM", "$22")]
          and bs.make_slug(pin[1]) == "2027-03-15-neumos-bo-staloch-the-too-big-too-big-tour" and bs.make_slug(pin[0]) == bs.make_slug(nm[0])
          and doors == [(["u/new"], ["u/new"], []), (["u/old"], ["u/new", "u/new", "u/old"], ["part:"])])
    if not ok:
        print(f"  FAIL seattle whole lists           {same} {nm} {ba} {ce} {bs.make_slug(pin[1])} {doors}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   seattle whole lists           Neumos/Barboza Load More, Central Saloon's calendar page, old page as backup, addresses kept")


def further_out_check():
    """Dec 31 2026 (Nick): Aurora Vineyards belongs in Further Out; the flag must not touch anything else on the show."""
    import build_shows as bs
    rows = [{"venue": v, "address": "x", "outOfTown": True} for v in ("Aurora Vineyards", "PRAx", "Wolves & People Bar", "Doug Fir Lounge", "Cascades Amphitheater", "ilani")]
    bs.mark_out_of_town(rows)
    if [r.get("outOfTown") for r in rows] != [True, True, True, None, None, None] or any(r["address"] != "x" for r in rows):
        print(f"  FAIL further out                   {rows}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   further out                   Aurora Vineyards and small Newberg rooms marked, address kept, Doug Fir and Ridgefield's big stages not")


def vivid_retry_check():
    """Dec 31 2026: the resale list timing out once took every resale link off a city; it gets three tries."""
    import tempfile, datetime as _dt
    import build_shows as bs
    keep, tries = (bs._vivid_download, bs.VIVID_WAITS, dict(bs.VIVID_UNMATCHED), dict(os.environ)), []
    def flaky(bad):
        def f(u, p):
            tries.append(1)
            if len(tries) <= bad:
                raise TimeoutError("timed out")
            return "feed"
        return f
    try:
        os.environ.update(IMPACT_FTP_USER="u", IMPACT_FTP_PASS="p")
        bs.VIVID_WAITS, got = (0, 0), []
        for bad in (0, 2, 9):
            tries.clear()
            bs._vivid_download = flaky(bad)
            got.append((bs.vivid_fetch_feed(), len(tries)))
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "leads.json")
            for left in ({"Room": 3}, {}):
                bs.VIVID_UNMATCHED.clear(); bs.VIVID_UNMATCHED.update(left)
                bs.save_leads(f, _dt.date(2026, 12, 31))
            kept = json.load(open(f))["vivid"]
    finally:
        bs._vivid_download, bs.VIVID_WAITS = keep[:2]
        bs.VIVID_UNMATCHED.clear(); bs.VIVID_UNMATCHED.update(keep[2])
        os.environ.clear(); os.environ.update(keep[3])
    if got != [("feed", 1), ("feed", 3), ("", 3)] or kept != {"Room": 3}:
        print(f"  FAIL vivid retry                   {got} {kept}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   vivid retry                   three tries, then gives up quietly; last list of unknown rooms kept")


def vivid_keep_check():
    """Dec 31 2026: when all three tries time out, yesterday's resale links stand in, for three days."""
    import tempfile, datetime as _dt
    import build_shows as bs
    D, held, got = _dt.date, (list(bs.TM_HEALTH), dict(bs.VIVID_UNMATCHED)), []
    old = [{"venue": "Neumos", "date": "2027-01-09", "title": "A", "resaleUrl": "u", "resaleFrom": "9"}]
    try:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "leads.json")
            bs.VIVID_UNMATCHED.clear(); bs.VIVID_UNMATCHED["Room"] = 1
            bs.save_leads(f, D(2026, 12, 31))
            bs.VIVID_UNMATCHED.clear()
            for day in (1, 3, 4):   # each night fails and writes its own leads.json: the clock must not restart
                rows = [{"venue": "Neumos", "date": "2027-01-09", "title": t} for t in ("A", "B")]
                bs.TM_HEALTH.clear()
                bs.vivid_keep(rows, old, f, D(2027, 1, day))
                bs.save_leads(f, D(2027, 1, day))
                got.append(([r.get("resaleUrl") for r in rows], len(bs.TM_HEALTH)))
        hdr = "Product URL\tText1\tText3\tMoney2\n"
        bs.vivid_index(hdr + "".join(f"x\t{v}\t1 St, {a}\t5\n" for v, a in (
            ("Neptune", "Seattle, WA 98105"), ("Center Stage", "Portland, OR 97209"), ("Elks", "Vancouver, WA 98660"))), set())
        leads = sorted(bs.VIVID_UNMATCHED)
    finally:
        bs.TM_HEALTH[:] = held[0]
        bs.VIVID_UNMATCHED.clear(); bs.VIVID_UNMATCHED.update(held[1])
    if got != [(["u", None], 1), (["u", None], 1), ([None, None], 0)] or leads != ["Center Stage", "Elks"]:
        print(f"  FAIL vivid keep                    {got} {leads}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   vivid keep                    old links stand in for three days; Seattle rooms aren't Portland leads")


def new_city_check():
    """Dec 31 2026: new_city.py sets up a private city from the files, once, and opens it; the ready readers are found."""
    import contextlib, io, runpy, shutil, tempfile
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as d:
        for f in ("new_city.py", "cities.py", "index.html", "404.html", "robots.txt", "austin/index.html", "history/day_page.py", ".github/workflows/austin.yml"):
            os.makedirs(os.path.join(d, os.path.dirname(f)), exist_ok=True); shutil.copy(os.path.join(here, f), os.path.join(d, f))
        os.makedirs(os.path.join(d, "supabase"))
        n = runpy.run_path(os.path.join(d, "new_city.py"))
        rd, put = n["rd"], ("boise", "Boise", "ID", "Idaho", "BOI", "America/Boise", "43.6150,-116.2023", "836,837")
        with contextlib.redirect_stdout(io.StringIO()):
            n["start"](*put); one = rd("index.html"); n["start"](*put)
            twice = rd("index.html") == one
            private = "noindex" in rd("boise/index.html") and "LISTED = False" in rd("city_boise.py") and "'boi'" not in one
            n["open_city"]("boise"); n["open_city"]("boise")
        s, page = rd("index.html"), rd("boise/index.html")
        ok = (twice and private and one.count("base: '/boise'") == 1 and one.count('data-city="boi"') == 1 and "'boise'" in rd("404.html")
              and "Austin" not in page and "noindex" not in page and 'rel="canonical" href="https://rainorshows.com/boise/"' in page
              and "'boi']" in s and s.count('<a href="/boise/">') == 1 and rd("robots.txt").count("/boise/") == 1
              and "austin" not in rd(".github/workflows/boise.yml") and "LISTED = True" in rd("city_boise.py"))
        compile(rd("city_boise.py"), "city_boise.py", "exec")
        g = n["suggest"]("Room", "https://room.com/shows/", '<iframe src="https://calendar.google.com/calendar/embed?src=abc%40group.calendar.google.com&ctz=x">') or ""
        q = n["suggest"]("Room", "https://room.com/shows", "Static.SQUARESPACE_CONTEXT") or ""
        h = n["suggest"]("Room", "https://room.com/", '<div class="rhpSingleEvent"><a href="https://room.com/event/a-band/the-room/reno-nevada/">') or ""
        ok = ok and 'rhp("the-room", "the-room")' in h and "ical/abc%40group.calendar.google.com/public" in g and "shows?format=json" in q and n["suggest"]("R", "https://r.com", "plain") is None
    if not ok:
        print("  FAIL new city                      see new_city_check"); print("GATE FAILURE"); sys.exit(1)
    print("  ok   new city                      one command sets it up private, another opens it; ready readers found")


def every_city_check():
    """Dec 31 2026: the city list comes from the files, so a new city joins the sorting check, the canary and the hunt."""
    import tempfile, datetime as _dt
    import cities, venue_hunt as vh
    with tempfile.TemporaryDirectory() as d:
        for k in ("boise", "reno"):
            open(os.path.join(d, f"city_{k}.py"), "w").write("MIN_SHOWS = 77\n" if k == "boise" else "")
        os.makedirs(os.path.join(d, "boise"))
        w = lambda f, x: json.dump(x, open(os.path.join(d, "boise", f), "w"))
        w("shows.json", {"shows": [{"venue": "The Neurolux"}, {"venue": "Big Hall"}]})
        w("venues.json", {"venues": [{"name": "The Neurolux"}, {"name": "Quiet Room"}]})
        w("last_good.json", {"last_good": {"The Neurolux": "2026-12-31"}})
        w("leads.json", {"vivid": {"Neurolux": 9, "New Place": 3, "Zoo": 8}, "ticketmaster": {}})
        x = vh.leads("boise", d, {"boise": {"Zoo": {"verdict": "no", "on": "2026-12-01"}}}, _dt.date(2026, 12, 31))
        ok = (list(cities.feeds(d)) == ["portland", "boise"] and cities.min_shows("boise", d) == 77 and cities.min_shows("portland", d) == 600
              and x["unknown"] == [("New Place", 3)] and x["silent"] == ["Quiet Room"] and x["half"] == [("Big Hall", 1)])
    if not ok:
        print(f"  FAIL every city                    {x}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   every city                    a new city joins by its files; venue leads skip known and judged rooms")


def seattle_townhall_check():
    """Town Hall Seattle (Dec 14 2026 capture): the Tribe feed is 49 events, mostly talks; the reader keeps
    the concerts (music words in the title or description, never Civics / Science)."""
    import datetime as _dt
    sys.path.insert(0, HERE)
    import city_seattle as cs
    rows = cs.parse_townhall(open(os.path.join(FIX, "seattle-townhall-tribe.json")).read(), _dt.date(2026, 12, 14))
    t = " | ".join(r["title"] for r in rows)
    ok = (5 <= len(rows) <= 20 and "Duke Ellington" in t and "Larry Carlton" in t and "Global Rhythms" in t
          and "Behind the Byline" not in t and "Psychedelic" not in t and all(r["venue"] == "Town Hall Seattle" for r in rows))
    if not ok:
        print(f"  FAIL seattle townhall              {len(rows)} rows: {t[:300]}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   seattle townhall              {len(rows)} music nights of 49 events (talks and civics out)")


def seattle_rooms_check():
    """Seattle venue readers against their Dec 14 2026 captures: Nectar + Hidden Hall (JSON-LD; show time from
    the description, not the UTC doors), El Corazon + Funhouse (Webflow list), Neumos (AXS-skinned list)."""
    import datetime as _dt
    sys.path.insert(0, HERE)
    import city_seattle as cs
    T = _dt.date(2026, 12, 14)
    rd = lambda f: open(os.path.join(FIX, f)).read()
    nc = cs.parse_nectar(rd("seattle-nectar-cal.html"), T)
    ec = cs.parse_elcorazon(rd("seattle-elcorazon-cal.html"), T)
    nm = cs.parse_neumos(rd("seattle-neumos-events.html"), T)
    gl = [r for r in nc if r["title"].startswith("ROBERT GLASPER")]
    ok = (len(nc) >= 95 and {r["venue"] for r in nc} == {"Nectar Lounge", "Hidden Hall"} and gl and gl[0]["time"] == "6:00 PM"
          and len(ec) >= 50 and {r["venue"] for r in ec} == {"El Corazon", "The Funhouse"}
          and len(nm) == 11 and not any("CRANKMA" in r["title"] for r in nm) and not any("w/ with" in r["title"] for r in nm) and all(r["date"] >= "2026-12-14" for r in nc + ec + nm))
    if not ok:
        print(f"  FAIL seattle rooms                 nectar {len(nc)} glasper {gl[:1]}; elcorazon {len(ec)}; neumos {len(nm)}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   seattle rooms                 Nectar/Hidden Hall {len(nc)}, El Corazon/Funhouse {len(ec)}, Neumos {len(nm)}")


def seattle_rooms2_check():
    """Kremwerk (Squarespace events, the shared reader) and Little Red Hen (hand-made month table: bands before
    "$N cover", the bluegrass jam, showcase and open-mic jam kept; karaoke, DJ, line dance, game parties out)."""
    import datetime as _dt
    sys.path.insert(0, HERE)
    import city_seattle as cs
    T = _dt.date(2026, 12, 14)
    cr = cs.parse_crocodile(open(os.path.join(FIX, "seattle-crocodile-calendar.html")).read(), T)
    kw = sv._sqs_json_rows(open(os.path.join(FIX, "seattle-kremwerk-sq.json")).read(), T, "Kremwerk", "https://www.kremwerk.com")
    lr = cs.parse_littleredhen(open(os.path.join(FIX, "seattle-littleredhen-cal.html")).read(), T)
    t = " | ".join(r["title"] for r in lr)
    sp = [r for r in cr if r["title"].startswith("SPELL SLAYERS") and r["date"] == "2026-12-15"]
    ok = (len(cr) >= 75 and sp and sp[0]["time"] == "8:00 PM" and sum(r["venue"] == "The Crocodile" for r in cr) >= 55
          and len(kw) == 17 and len(lr) == 11 and "Owen Evans" in t and "Buckaroosters (Buck Owens Holiday Tribute)" in t
          and "Santa Poco" in t and not _re_any(t, r"(?i)karaoke|line dance|seahawks|DJ "))
    if not ok:
        print(f"  FAIL seattle rooms 2               kremwerk {len(kw)}; little red hen {len(lr)}: {t[:300]}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   seattle rooms 2               Crocodile calendar {len(cr)}, Kremwerk {len(kw)}, Little Red Hen {len(lr)} (bands, jams, showcase; no karaoke/DJ/line dance)")


def seattle_rooms3_check():
    """Round 3 (Dec 17 2026): Central Saloon (JSON-LD), Substation (Astro EventFeed props), Jazz Alley (a run
    becomes one row a night, Mondays dark), The Triple Door (month grid), Skylark (Webflow list, dawn times fixed)."""
    import datetime as _dt
    sys.path.insert(0, HERE)
    import city_seattle as cs
    T = _dt.date(2026, 12, 17)
    rd = lambda n: open(os.path.join(FIX, "seattle-" + n + ".html")).read()
    cs_ = cs.parse_centralsaloon(rd("centralsaloon"), T)
    sb = cs.parse_substation(rd("substation"), T)
    ja = cs.parse_jazzalley(rd("jazzalley"), T)
    td = cs.parse_tripledoor(rd("tripledoor-cal"), T)
    sk = cs.parse_skylark(rd("skylark-cal"), T)
    rr = cs.parse_royalroom(rd("royalroom-cal"), T)
    kg = [r for r in ja if r["title"] == "Kenny G"]
    col = [r for r in cs_ if r["date"] == "2026-12-18"]
    ok = (len(cs_) >= 8 and col and col[0]["time"] == "8:00 PM" and col[0].get("age") == "21+"
          and len(sb) >= 40 and sb[1]["title"] == "Project Pat" and sb[1]["time"] == "8:00 PM"
          and kg and kg[0]["date"] == "2026-12-26" and not any(_dt.date.fromisoformat(r["date"]).weekday() == 0 for r in kg)
          and len(td) >= 15 and all(r["venue"] == "The Triple Door" and r["time"] for r in td)
          and len(sk) >= 5 and not any(r["time"].endswith("AM") for r in sk)
          and len(rr) >= 40 and rr[0]["time"] == "7:30 PM" and all(r["imageUrl"] for r in rr[:5]))
    if not ok:
        print(f"  FAIL seattle rooms 3               central {len(cs_)} substation {len(sb)} jazz alley {len(ja)} kenny g {kg[:1]} triple door {len(td)} skylark {[r['time'] for r in sk]}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   seattle rooms 3               Central Saloon {len(cs_)}, Substation {len(sb)}, Jazz Alley {len(ja)} nights, Triple Door {len(td)}, Skylark {len(sk)}, Royal Room {len(rr)}")


def _re_any(t, pat):
    return re.search(pat, t) is not None


def show_kinds_check():
    """Dec 14 2026 (Nick: "keep training our tools to be able to identify band names and sort out non music
    and comedy, and be able to put comedy in its place accurately"). Three gates:
      1. sampler/test_artists.js -- the act resolver's pinned bills (Seattle + Portland cases, Dec 14).
      2. Pinned rows through the whole pipeline (gate -> build show_kinds -> the site's classifyType).
      3. The labelled sets (fixtures/seattle-labels.json, fixtures/portland-labels.json) scored by
         eval_kinds.py must not fall below the Dec 14 2026 numbers."""
    import subprocess
    sys.path.insert(0, HERE)
    import eval_kinds as ek
    bs = ek.load_bs(HERE)
    probs = []
    r = subprocess.run(["node", os.path.join(HERE, "sampler", "test_artists.js")], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        probs.append("test_artists.js: " + (r.stdout.strip().splitlines() or ["?"])[-1])
    ctx = [{"title": "Ray Lau", "venue": "The Neptune Theatre", "contentType": "comedy"},
           {"title": "Will Burkart", "venue": "The Neptune Theatre", "contentType": "comedy"},
           {"title": "New Year's Eve Comedy Spectacular", "venue": "Helium Comedy Club", "contentType": "comedy"},
           {"title": "An Evening with Peter Sagal", "venue": "Revolution Hall", "contentType": "comedy"},
           {"title": "Open Mic Night", "venue": "Helium Comedy Club", "contentType": "comedy"},
           {"title": "Reality Gays Podcast", "venue": "Mission Theater", "contentType": "comedy"}]
    pins = [  # (title, venue, tm (class, segment, genre), expected kind)
        ("RAY LAU", "The Crocodile", None, "comedy"),                 # a comedian Ticketmaster knows at another room
        ("Will Burkart", "Aladdin Theater", None, "comedy"),          # ...in the other city
        ("MOHANAD ELSHIEKY", "The Crocodile", None, "comedy"),        # KNOWN_COMEDIANS
        ("Tuesday Night Standup", "Laughs Comedy Club", None, "comedy"),
        ("Jeff Arcuri", "Laughs Comedy Club", None, "comedy"),        # a comedy room
        ("REALITY GAYS -Same Gays, New Wigs", "The Crocodile", None, "comedy"),
        ("ANNIE with Original Star Aileen Quinn", "The 5th Avenue Theatre", ("comedy", "Film", "Comedy"), "drop"),
        ("KARAOKE", "The Funhouse", None, "drop"),
        ("KARAOKE FROM HELL", "Dante's", None, "music"),
        ("Winter Solstice Sound Bath", "McDonald Theatre", None, "drop"),
        ("90s & 2000s LEGENDZ: A RETRO DANCE PARTY", "Chop Suey", ("music", "Music", "Dance/Electronic"), "drop"),
        ("Candi Pop! (Christmas Party!)", "Chop Suey", ("music", "Music", "Pop"), "drop"),
        ("Dancing with the Stars: Live! - 2027 Tour", "Climate Pledge Arena", ("music", "Music", "Rock"), "drop"),
        ("BACK TO THE 80s NEW YEAR'S EVE PARTY featuring Nite Wave", "Nectar Lounge", None, "music"),
        ("Nite Wave\u2019s 80s Prom Party", "The Crocodile", None, "music"),
        ("HOTWAX disco~glam~metal~punk~hiphop", "Dante's", None, "music"),
        ("Radical Revolution (80s Party Hits)", "The Headliners Club", None, "music"),
        ("STRAGGLERS' JAM New Year's Eve Party", "Laurelthirst Public House", None, "music"),
        ("Electric Disco Night: Kidd Nostalgia \u2022 Shaneco \u2022 DJ Joshy D", "No Fun", None, "music"),
        ("Niall Horan: Dinner Party Live On Tour", "Climate Pledge Arena", ("music", "Music", "Rock"), "music"),
        ("La Krem Drag Presents: LA KREM CHRISTMAS", "Kremwerk", None, "drop"),
        ("Drag in the New Year with Never Come Down, Tradwife Stringband, Silk & Steel", "Trout Lake Hall", None, "music"),
        ("BERTHA: Grateful Drag Grateful Dead Tribute Band", "The Neptune Theatre", ("music", "Music", "Rock"), "music"),
        ("VACILANDO followed by Sinferno Cabaret", "Dante's", None, "music"),
        ("New Year's Eve with Beethoven's Ninth", "Arlene Schnitzer Concert Hall", None, "music"),   # not a comedian's name
        ("AN EVENING WITH YO LA TENGO", "Revolution Hall", None, "music"),
        ("Open Mic Night", "Barrel Room", None, "drop"),                 # not comedy: a comedy room's open mic teaches nothing (the site bins a bare open mic 'other')
        ("CMG Improv Summit", "Holocene", None, "music"),                # the site's FORCE_MUSIC pin is left alone
        ("Swervedriver (w/ Waves Crashing)", "Neumos", None, "music"),
    ]
    rows = []
    for t, v, tm, _k in pins:
        x = {"title": t.encode().decode("unicode_escape") if "\\u" in t else t, "venue": v}
        if tm:
            x.update(tmClass=tm[0], tmSeg=tm[1], tmGenre=tm[2])
        rows.append(x)
    got = ek.predict([ek.feed_row(x) for x in rows], bs, HERE, "seattle", extra=ctx)
    for (t, v, _tm, want), (k, _a) in zip(pins, got):
        if k != want:
            probs.append(f"{t!r} at {v}: {k} (want {want})")
    floors = {"seattle": {"comedy": (0.95, 0.95), "drop": (0.95, 0.75), "acts": 0.80},
              "portland": {"comedy": (0.95, 0.95), "drop": (0.80, 0.95), "acts": 0.84}}
    import io, contextlib
    for city, fl in floors.items():
        lab = json.load(open(os.path.join(FIX, f"{city}-labels.json")))["rows"]
        with contextlib.redirect_stdout(io.StringIO()):
            res = ek.score(lab, ek.predict([ek.feed_row(x) for x in lab], bs, HERE, city), quiet=True, label=city)
        for c in ("comedy", "drop"):
            if res[c][0] < fl[c][0] or res[c][1] < fl[c][1]:
                probs.append(f"{city} {c} precision/recall {res[c][0]:.1%}/{res[c][1]:.1%} below {fl[c][0]:.0%}/{fl[c][1]:.0%}")
        if res["acts"][0] < fl["acts"]:
            probs.append(f"{city} acts exact {res['acts'][0]:.1%} below {fl['acts']:.0%}")
    if probs:
        print("  FAIL show kinds                    " + "; ".join(probs))
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   show kinds                    {len(pins)} pinned rows; labelled sets above the Dec 14 2026 floors (eval_kinds.py)")

def saltlakecity_check():
    """Jan 2 2027: Salt Lake City's own readers, against pages saved that day; then its venue names and what it leaves out."""
    import datetime as _dt
    import city_saltlakecity as cs
    T = _dt.date(2027, 1, 2)
    cs._WG_TIMED.clear()
    want = {
        'kilby': (cs.tix_widget("Kilby Court", "https://www.kilbycourt.com/"), (2, '2027-01-02', '6:00 PM', 'Sweet Tangerine (w/ Jade Rae, Saemore)')),
        'dlc': (cs.tix_page("The DLC"), (3, '2027-01-03', '7:00 PM', 'Goodbye Party for our Beloved Sound Tech Derek!')),
        'sky': (cs.parse_eventlive("Sky SLC", "https://skyslc.com/events/"), (3, '2027-01-22', '9:00 PM', 'Beachcrimes')),
        'stateroom': (cs.parse_stateroom, (5, '2027-01-08', '', 'The Discographers - Bowie Birthday Bash')),
        'clubhouse': (cs.parse_clubhouse, (3, '2027-01-23', '', 'Candlelight Concert')),
        'wiseguys-cal': (cs.parse_wiseguys_cal, (6, '2027-01-02', '', 'Emo Philips')),
        'arttix': (cs.parse_arttix, (7, '2027-02-07', '7:00 PM', 'Romeo + Juliet in Concert')),
        'egyptian': (cs.parse_egyptian, (7, '2027-01-02', '', 'TOAST the Best of BREAD')),
        'sue': (cs.parse_sue, (14, '2027-01-02', '10:00 PM', 'J-Law & Warhorse')),
        'liquidjoes': (cs.parse_liquidjoes, (3, '2027-01-02', '7:00 PM', 'Riddled With (The Last Show!)')),
        'symphony': (cs.parse_symphony, (3, '2027-01-02', '7:30 PM', 'Video Games Live')),
        'tavernacle': (cs.parse_tavernacle, (3, '2027-01-02', '9:00 PM', 'Dueling Pianos')),
    }
    bad = []
    for n, (f, w) in want.items():
        rows = f(open(os.path.join(FIX, f"saltlakecity-{n}.html"), encoding="utf-8").read(), T)
        got = (len(rows), rows[0]["date"], rows[0]["time"], rows[0]["title"]) if rows else 0
        bad += [(n, got)] if got != w else []
        bad += [(n, r["venue"], "not in VENUES") for r in rows if r["venue"] not in cs.VENUES][:1]
    for a, b in (("Rockwell at The Complex", "The Complex"), ("Canyon View Credit Union Stage at Maverik Center", "Maverik Center"), ("Kingsbury Hall Salt Lake City", "Kingsbury Hall")):
        if cs.clean_tm_venue(a) != b or b not in cs.VENUES:
            bad.append(("names", a, cs.clean_tm_venue(a)))
    if not cs.EXCLUDE_VENUE.search("The Theater at Mount Jordan") or cs.EXCLUDE_VENUE.search("Eccles Theater"):
        bad.append(("plays",))
    got = [r["title"] for r in cs.tidy([{"title": t, "venue": "x", "date": "2027-02-0%d" % i, "time": "8:00 PM"} for i, t in
                                        ((1, "Utah Symphony"), (2, "Polyphia Tour *MOVED TO THE DEPOT*"), (3, "OMG! Karaoke!"), (4, "Magoo (w/ With Support: Shosh)"))])]
    if got != ["Polyphia", "Magoo (w/ Shosh)"]:
        bad.append(("titles", got))
    if bad:
        print(f"  FAIL saltlakecity                  {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   saltlakecity                  {len(want)} readers and venue names")


def vancouverbc_check():
    """Jan 2 2027: Vancouver BC's own readers, against pages saved that day; its names, its 19+ and its clock."""
    import datetime as _dt
    import zoneinfo
    import city_bayarea as cb
    import city_vancouverbc as cv
    import scrape_venues as sv
    T = _dt.date(2027, 1, 2)
    want = {
        "rickshaw": (cv.parse_rickshaw, (4, '2027-01-07', '', 'Ana Popovic (w/ Antonio Larosa)')),
        "hollywood": (cv.parse_hollywood, (5, '2027-01-08', '', "Music Video Party with DJ Flipout - Best Of The 90's & 00's - Spice Girls vs Backstreet Boys Edition")),
        "harbour": (cv.parse_harbour, (3, '2027-01-02', '9:00 PM', 'DJ MIE')),
        "lmg": (cv.parse_lmg, (3, '2027-01-02', '7:30 PM', 'Crowd Source Comedy')),
        "timbre": (cv.parse_timbre, (3, '2027-01-02', '', 'Thievery Corporation (w/ Fort Knox Five)')),
        "blueprint": (cv.parse_blueprint, (4, '2027-02-28', '', 'Beverly Glenn-Copeland')),
        "rogue": (cv.parse_rogue, (3, '2027-01-08', '8:00 PM', 'Jake Soberlak Trio')),
        "civic": (cv.parse_civic, (6, '2027-01-03', '', 'The Princess Proms Concert')),
        "improv": (cv.parse_improv, (10, '2027-01-26', '7:00 PM', 'The Heat: All Teams Play!')),
        "redgate": (cv.parse_redgate, (5, '2027-01-03', '8:00 PM', "PHROG (w/ BLEAKO'S NUCLEAR DISCO, PRINCESS AVENUE, LONELY CROWD)")),
        "jfl": (cv.parse_jfl, (5, '2027-02-18', '7:00 PM', 'Alex Edelman: What Are You Going To Do')),
        "massey": (cv.parse_massey, (2, '2027-01-15', '7:00 PM', 'The Elvis Concert with Pete Paquette')),
        "chilliwack": (cv.parse_chilliwack, (2, '2027-01-09', '', 'Debra DiGiovanni')),
        "admitone": (cv.parse_admitone, (6, '2027-01-07', '7:00 PM', 'Jordan Jensen')),
        "bluefrog": (cv.parse_bluefrog, (8, '2027-01-08', '7:00 PM', 'The CREW: Classic Yacht Rock')),
        "infidels": (cv.parse_infidels, (5, '2027-01-10', '2:00 PM', 'Jazz Jam w. Sharon Minemoto Trio')),
        "roxy": (cv.parse_roxy, (8, '2027-01-02', '8:00 PM', 'Tuesday Groove / Electric Blonde Radio')),
        "bluelight": (cv.parse_bluelight, (2, '2027-01-29', '7:00 PM', 'Kin Crisis & Johnny Wrath')),
        "comedydept": (cv.parse_comedydept, (14, '2027-01-09', '7:30 PM', 'Saturday Night Laughs')),
        "pearl": (cb.ticketweb("The Pearl"), (3, '2027-01-02', '7:00 PM', 'Bridge City Sinners')),
    }
    # 2nd Floor Gastown, January 2 2027: its flyer says 6:30. British Columbia no longer changes its clocks.
    gas = cb.tockify("2nd Floor Gastown", "x", "https://x", cv.TZ)('{"events": [{"content": {"summary": {"text": "Khamisa Wilsher"}}, "when": {"start": {"millis": 1798939800000}}}]}', T)
    assert gas[0]["time"] == "6:30 PM", gas
    bad = []
    for n, (f, w) in want.items():
        rows = f(open(os.path.join(FIX, f"vancouverbc-{n}.html"), encoding="utf-8").read(), T)
        got = (len(rows), rows[0]["date"], rows[0]["time"], rows[0]["title"]) if rows else 0
        bad += [(n, got)] if got != w else []
        bad += [(n, r["venue"], "not in VENUES") for r in rows if r["venue"] not in cv.VENUES][:1]
    two = [{"venue": "The Pearl", "date": "2027-01-15", "time": "8:00 PM", "title": "PURITY RING (DJ SET)", "venueUrl": "https://thepearlvancouver.com/x"},
           {"venue": "The Pearl", "date": "2027-01-15", "time": "", "title": "Purity Ring (w/ Guests)", "venueUrl": "https://www.timbreconcerts.com/x", "imageUrl": "p.jpg"},
           {"venue": "The Pearl", "date": "2027-01-15", "time": "11:00 PM", "title": "Stacked Pres. Somebody Else", "venueUrl": "https://thepearlvancouver.com/y"}]
    got = [(r["title"], r.get("imageUrl", "")) for r in cv.tidy(two)]
    bad += [("tidy", got)] if got != [("PURITY RING (DJ SET)", "p.jpg"), ("Somebody Else", "")] else []
    bad += [("names", a, b) for a, b in {**cv.TM_ALIASES, **cv.VIVID_ALIASES}.items() if b not in cv.VENUES and b not in cv.MINOR]
    for t, w in (("19+", "19+"), ("Ages 19 and over", "19+"), ("All Ages / 19+ to drink", "all-ages"), ("$19 advance", ""), ("Jan 19, 2027", ""), ("21+", "21+"), ("18+", "18+")):
        if sv._norm_age(t) != w:
            bad.append(("age", t, sv._norm_age(t)))
    if _dt.datetime(2027, 1, 2, 12, tzinfo=zoneinfo.ZoneInfo(cv.TZ)).utcoffset() != _dt.timedelta(hours=-7):
        bad.append(("clock", "this computer's time zone list is older than British Columbia's year-round time (2026): update tzdata"))
    if bad:
        print(f"  FAIL vancouverbc                   {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   vancouverbc                   {len(want)} readers, names, 19+ and the clock")


def losangeles_check():
    """Jan 1 2027: Los Angeles' own readers, against pages saved that day; then its venue names and what it leaves out."""
    import datetime as _dt
    import city_losangeles as cl
    T = _dt.date(2027, 1, 1)
    want = {
        'comedystore': (cl.parse_comedystore, (7, '2027-01-09', '7:00 PM', 'Best of the Store (w/ Vicki Barbolak, Sarah Tiana, Steph Tolev, Argus Hamilton)')),
        'dynasty': (cl.parse_dynasty, (3, '2027-01-04', '7:00 PM', 'Benson Movie Interruption: Your Choice ft Jonathan Mangum, Bryan Fuller and Martha Kelly!')),
        'flappers': (cl.parse_flappers, (3, '2027-02-01', '7:30 PM', 'Move Up Mondays')),
        'haha': (cl.parse_haha, (24, '2027-01-02', '8:00 PM', 'Next Gen Comedy')),
        'golddiggers': (cl.parse_golddiggers, (3, '2027-01-01', '7:00 PM', 'Travesura w/ Blaine Todd')),
        'mccabes': (cl.parse_mccabes, (3, '2027-01-07', '8:00 PM', 'Nora Brown & Stephanie Coleman')),
        'redwood-month': (cl.parse_redwood_month, (3, '2027-01-02', '', 'Pop-Punk and Pirates: Mason Zero · Jules · SoundVision · Palm Hours · Last Call Summer')),
        'roadhouse': (cl.parse_roadhouse, (22, '2027-01-09', '6:00 PM', 'Dustin Wong, The Lentils, Pregnant')),
        'westside': (cl.parse_westside, (20, '2027-01-01', '8:00 PM', 'The Friday Show (Stand-up Comedy)')),
        'samfirst': (cl.parse_samfirst, (3, '2027-01-05', '', 'Tuesday Happenings: Hosted by Jermaine Paul')),
        'troubadour': (cl.parse_troubadour, (3, '2027-01-08', '', 'Leroy from the North (w/ Matt Mann & The Shine Runners)')),
    }
    bad = []
    for n, (f, w) in want.items():
        rows = f(open(os.path.join(FIX, f"losangeles-{n}.html"), encoding="utf-8").read(), T)
        got = (len(rows), rows[0]["date"], rows[0]["time"], rows[0]["title"]) if rows else 0
        bad += [(n, got)] if got != w else []
        bad += [(n, r["venue"], "not in VENUES") for r in rows if r["venue"] not in cl.VENUES][:1]
    road = [r["imageUrl"] for r in cl.parse_roadhouse(open(os.path.join(FIX, "losangeles-roadhouse.html"), encoding="utf-8").read(), T)]
    bad += [] if road[0].endswith("/2027/01jan/preg.jpg") and not any("temp" in u or "hold" in u for u in road) else [("roadhouse posters", road[:3])]
    for a, b in (("Greek Theatre", "Greek Theatre Los Angeles"), ("Whisky A Go GO", "Whisky A Go Go"), ("The Paramount", "The Paramount Boyle Heights")):
        if cl.clean_tm_venue(a) != b or b not in cl.VENUES:
            bad.append(("names", a, cl.clean_tm_venue(a)))
    if not cl.EXCLUDE_VENUE.search("House of Blues Anaheim") or cl.EXCLUDE_VENUE.search("The Wiltern"):
        bad.append(("Orange County",))
    if [r["title"] for r in cl.tidy([{"title": t, "venue": "x", "date": "2027-02-0%d" % i, "time": "8:00 PM"} for i, t in ((1, "Brainstory Meet & Greet"), (2, "Brainstory"), (3, "Hadestown the Musical"))])] != ["Brainstory"]:
        bad.append(("left out",))
    if bad:
        print(f"  FAIL losangeles                    {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   losangeles                    {len(want)} readers and venue names")


def denver_check():
    """Jan 1 2027: Denver's own readers, against pages saved that day; then its title rules and venue names."""
    import datetime as _dt
    import city_denver as cd
    T = _dt.date(2027, 1, 1)
    rooms = {"comedyworks": cd.parse_comedyworks, "oriental": cd.parse_oriental, "hq": cd.holdmyticket("HQ", "https://www.hqdenver.com/"), "nissis": cd.parse_nissis,
             "buffalorose": cd.parse_buffalorose, "lonetree": cd.parse_lonetree, "z2": cd.parse_z2,
             "comedyworks-month": cd.comedyworks_month, "federal": cd.parse_federal, "caribou": cd._sq_page("The Caribou Room", "https://www.thecaribouroom.com"),
             "blackbox": cd.parse_blackbox, "seventhcircle": cd.parse_seventhcircle, "velvetelk": cd.parse_velvetelk, "swallowhill": cd.parse_swallowhill, "dcl": cd.parse_dcl}
    want = {
        'comedyworks': (4, '2027-01-02', '', 'Mike Finoia'),
        'oriental': (3, '2027-01-01', '7:00 PM', 'Unholy Matrimony (w/ Draghoria, Condemned to Burn, Matt WiddlyWah, and Awake In Ashes)'),
        'hq': (3, '2027-01-01', '7:00 PM', 'Anti Omega (w/ Night Terrors + Mood Swinger)'),
        'nissis': (3, '2027-01-02', '', 'Rubber Souls: Celebrating the music of The Beatles'),
        'buffalorose': (3, '2027-01-02', '7:00 PM', 'Hillbilly Demons & Williams Brothers Band'),
        'lonetree': (3, '2027-01-08', '7:30 PM', "Gerald Albright's Lone Tree Sessions: Fred Wesley and the New JBs"),
        'z2': (2, '2027-01-02', '8:00 PM', 'Pickin on the Dead ft Special Guests Andy Reiner & Bill McKay with Bouldergrass'),
        'comedyworks-month': (4, '2027-01-02', '', 'Mike Finoia'),
        'federal': (5, '2027-01-08', '7:00 PM', 'Tributes to Soundgarden & Audioslave and Pearl Jam'),
        'caribou': (2, '2027-01-16', '7:00 PM', 'The B-Line Tour FEAT 3420 & pheel'),
        'blackbox': (2, '2027-01-01', '9:00 PM', "The Widdler w/ ChefWamp, Sub.mission Residents (New Year's Day)"),
        'seventhcircle': (3, '2027-01-01', '8:00 PM', 'KID SENSAI, RAIS SCUDWORTH, ITZIA, GODSDRUNKESTDRIVER, KIWI, MOCHA'),
        'velvetelk': (3, '2027-01-02', '', 'The Good Kind'),
        'swallowhill': (3, '2027-01-08', '', 'Taylor Sims Band & Something To Say'),
        'dcl': (3, '2027-01-02', '6:00 PM', 'Saturday Early Show'),
    }
    bad = []
    for n, f in rooms.items():
        rows = f(open(os.path.join(FIX, f"denver-{n}.html"), encoding="utf-8").read(), T)
        got = (len(rows), rows[0]["date"], rows[0]["time"], rows[0]["title"]) if rows else 0
        bad += [(n, got)] if got != want[n] else []
        bad += [(n, r["venue"], "not in VENUES") for r in rows if r["venue"] not in cd.VENUES][:1]
    t = cd.tidy([{"title": x, "venue": "x", "date": "2027-02-%02d" % (i + 1), "time": "8:00 PM"} for i, x in enumerate(
        ["Laszewo (16 and Over)", "Patema - Ages 16+", "Broadway Rave - 18+", "Emo Night Karaoke"])])
    if [(r["title"], r.get("age", "")) for r in t] != [("Laszewo", "16+"), ("Patema", "16+"), ("Broadway Rave", "18+")]:
        bad.append(("titles", t))
    for a, b in (("Paramount Theatre", "Paramount Theatre Denver"), ("Fox Theatre & Cafe", "Fox Theatre Boulder"), ("The Basement at Club Vinyl", "Club Vinyl")):
        if cd.clean_tm_venue(a) != b or b not in cd.VENUES:
            bad.append(("names", a, cd.clean_tm_venue(a)))
    import json as _json
    import build_city as _bc
    _bc.set_clock(cd)
    sq = _json.dumps({"website": {"timeZone": "America/New_York"}, "upcoming": [{"title": "The Munchies", "startDate": 1798857000593, "fullUrl": "/a"}]})
    got = [(r["date"], r["time"]) for r in cd._sq("Herb's", "https://www.herbsbar.com/x")(sq, T)]
    if got != [("2027-01-01", "9:30 PM")]:
        bad.append(("Squarespace clock", got))
    _bc.set_clock(type("P", (), {"TZ": "America/Los_Angeles"}))
    if cd._page_times("<p>Saturday, Jan 02 2027 6:30PM</p><p>Saturday, Jan 02 2027 8:45PM</p><p>Friday, Jan 01 2027 7:00PM</p>", "2027-01-02") != ["6:30 PM", "8:45 PM"]:
        bad.append(("two shows a night",))
    if not cd.ADD_ON.search("Paramount Theatre Club Seating: David Spade") or cd.ADD_ON.search("David Spade: I Got A Feel For It"):
        bad.append(("club seats",))
    if bad:
        print(f"  FAIL denver                        {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   denver                        {len(rooms)} readers, titles and venue names")


def bayarea_check():
    """Jan 1 2027: the Bay Area's own readers, against pages saved that day; then its title rules and room names."""
    import datetime as _dt
    import city_bayarea as cb
    T = _dt.date(2027, 1, 1)
    rooms = {"gamh": cb.seetickets("Great American Music Hall"), "hotelutah": cb.seetickets("Hotel Utah Saloon"), "yoshis": cb.parse_yoshis, "guild": cb.parse_guild,
             "uctheatre": cb.parse_uctheatre, "midway": cb.parse_midway, "lostchurch": cb.parse_lostchurch, "brickmortar": cb.ticketweb("Brick & Mortar Music Hall"),
             "bimbos": cb.ticketweb("Bimbo's 365 Club"), "augusthall": cb.ticketweb("August Hall"), "warfield": cb.parse_warfield, "paramountoakland": cb.parse_paramount_oakland,
             "ranchonicasio": cb.parse_rancho, "bankhead": cb.parse_bankhead, "keysjazz": cb.parse_keys, "clubfox": cb.parse_clubfox, "makeoutroom": cb.parse_makeout, "cheaper": cb.parse_cheaper,
             "hopmonk": cb.parse_hopmonk, "presidio": cb.parse_presidio}
    want = {
        'gamh': (2, '2027-01-02', '7:30 PM', 'Greyhound, POS (w/ Civic Joy Fucks, Blood Compact, Godstomper)'),
        'hotelutah': (3, '2027-01-01', '8:00 PM', 'Uromastyx, Nekron 99, Nomezee'),
        'yoshis': (5, '2027-01-02', '', 'PACIFIC MAMBO ORCHESTRA'),
        'guild': (8, '2027-01-09', '8:00 PM', 'L.A. Guns (w/ Red Voodoo)'),
        'uctheatre': (3, '2027-01-15', '8:00 PM', 'Pepper'),
        'midway': (2, '2027-01-02', '2:00 PM', 'Fresh Start with Teletech'),
        'lostchurch': (20, '2027-01-02', '', 'The Setup'),
        'brickmortar': (3, '2027-01-08', '7:30 PM', 'Full Circle Boys – Day 1 Tour Experience'),
        'bimbos': (3, '2027-01-16', '7:00 PM', 'Magic Lemonade Productions Presents Karlous Miller: Live Comedy Special Taping'),
        'augusthall': (3, '2027-01-13', '', 'AJ McLean presents Alexander James: The Better Man Tour'),
        'warfield': (3, '2027-01-21', '8:00 PM', 'ALLEYCVT (w/ Sippy, MACHAKI, SHRIKE!)'),
        'paramountoakland': (3, '2027-01-17', '4:00 PM', '23rd Annual IN THE NAME OF LOVE: TRIBUTE TO DR. MARTIN LUTHER KING JR.'),
        'ranchonicasio': (2, '2027-01-02', '', 'COMPLETE UNKNOWNS- A TRIBUTE TO BOB DYLAN'),
        'bankhead': (2, '2027-01-02', '8:00 PM', "Mads Tolling & John R. Burr Ramblin' AND Matt Finders & Friends"),
        'keysjazz': (3, '2027-01-06', '7:00 PM', 'Jules Broussard'),
        'clubfox': (16, '2027-01-07', '7:30 PM', 'Kirk Fletcher'),
        'makeoutroom': (1, '2027-01-02', '6:30 PM', 'Acme Rocket Quintet + Stoo Odom & Roger Kunkel'),
        'cheaper': (7, '2027-01-01', '7:45 PM', 'Cheaper Than Therapy: Stand-Up Comedy'),
        'hopmonk': (3, '2027-01-08', '', "Starman SF - David Bowie's 80th Birthday Celebration"),
        'presidio': (18, '2027-01-15', '7:30 PM', 'Gary Gulman\u2019s 7th Hour: An All-New Standup Show'),
    }
    bad = []
    for n, f in rooms.items():
        rows = f(open(os.path.join(FIX, f"bayarea-{n}.html"), encoding="utf-8").read(), T)
        got = (len(rows), rows[0]["date"], rows[0]["time"], rows[0]["title"]) if rows else 0
        bad += [(n, got)] if got != want[n] else []
        bad += [(n, r["venue"], "not in VENUES") for r in rows if r["venue"] not in cb.VENUES][:1]
    t = cb.tidy([{"title": x, "venue": "x", "date": "2027-02-%02d" % (i + 1), "time": "8:00 PM"} for i, x in enumerate(
        ["Nora En Pure (21 and Over)", "Chris Tucker - Ages 18+", "STS9 - 1/15 (18+)", "Joe Torry - (NYE only is a Special Event)", "KARAOKE TUESDAYS", "21 Savage"])])
    if [(r["title"], r.get("age", "")) for r in t] != [("Nora En Pure", "21+"), ("Chris Tucker", "18+"), ("STS9", "18+"), ("Joe Torry", ""), ("21 Savage", "")]:
        bad.append(("titles", t))
    if (cb.clean_tm_venue("Warfield"), cb.clean_tm_venue("Paramount Theatre")) != ("The Warfield", "Paramount Theatre Oakland"):
        bad.append(("names",))
    for a, b in (("Mike Dillon (w/ genre - soul, punk)", "Mike Dillon"), ("FANGS (w/ DJ L (BESTIAL) - BDAY SHOW (genre - darkwave))", "FANGS (w/ DJ L (BESTIAL) - BDAY SHOW)"),
                 ("The Genre Benders (w/ Cobra)", "The Genre Benders (w/ Cobra)")):
        bad += [(a, cb.no_genre(a))] if cb.no_genre(a) != b else []
    for a, b in (("hailo ($15 - $20)", ("hailo", "$15 - $20")), ("JAM! (FREE)", ("JAM!", "Free")), ("Slosh ($5 Cover)", ("Slosh", "$5")), ("MANGO! 2-8pm!", ("MANGO! 2-8pm!", ""))):
        bad += [(a, cb.door_price(a))] if cb.door_price(a) != b else []
    if bad:
        print(f"  FAIL bay area                      {bad}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   bay area                      {len(rooms)} readers, titles and room names")


def austin_comedy_check():
    """Dec 31 2026 (Nick, on Austin's comedy: "Everything"): the clubs that had no reader, against pages saved that day."""
    import datetime as _dt
    import city_austin as ca
    T = _dt.date(2026, 12, 31)
    rd = lambda n: open(os.path.join(FIX, "austin-" + n), encoding="utf-8").read()
    got = {"coldtowne": ca.parse_coldtowne(rd("coldtowne.html"), T), "fallout": ca.parse_fallout(rd("fallout.html"), T),
           "esthers": ca.parse_esthers(rd("esthers.html"), T), "gnarbar": ca.parse_gnarbar(rd("gnarbar.html"), T),
           "donttell": ca.parse_donttell(rd("donttell.html"), T), "greenroom": ca.parse_greenroom(rd("greenroom.html"), T),
           "eastaustin": ca.parse_eastaustin(rd("eastaustin.json"), T), "comedysportz": ca.parse_comedysportz(rd("comedysportz.json"), T)}
    want = {"coldtowne": 26, "fallout": 8, "esthers": 25, "gnarbar": 28, "donttell": 5, "greenroom": 9, "eastaustin": 12, "comedysportz": 9}
    short = {k: len(v) for k, v in got.items() if len(v) < want[k]}
    box = '<div class="squadup-checkout-event-box comedy">SATURDAY, JAN 2, 2027, 8:00 PM <span class="event-name">The Spotlight: Comedy Show - Sunset Strip Comedy Club</span></div>'
    moth = ca.parse_mothership('{"read": "2026-12-31", "titles": ["Kill Tony in the FAT MAN Room", "Mothership Open Mic And Crew Show"], "rows": ["270111,800P,F,0,1s", "270118,700P,L,1,2"]}', T)
    seen = [(r["date"], r["time"], r["title"], bool(r.get("soldOut"))) for r in ca.parse_sunset(box, T) + moth]
    right = [("2027-01-02", "8:00 PM", "The Spotlight: Comedy Show", False), ("2027-01-11", "8:00 PM", "Kill Tony", True),
             ("2027-01-18", "7:00 PM", "Mothership Open Mic And Crew Show", False)]
    eb = ca.parse_fallout('{"upcomingEvents": [{"id": "1", "name": "Mutant Night", "start_date": "2027-02-05", "start_time": "20:30:00", "url": "https://www.eventbrite.com/e/1?x=1"}]}', T)
    if [(r["date"], r["time"], r["title"]) for r in eb] != [("2027-02-05", "8:30 PM", "Mutant Night")] or "Jason Vest" not in [r["title"] for r in got["greenroom"]]:
        print(f"  FAIL austin comedy                 Eventbrite page {eb}; Green Room {[r['title'] for r in got['greenroom']]}")
        sys.exit(1)
    bad = [r for v in got.values() for r in v if not r["title"] or r["contentType"] != "comedy" or r["venue"] not in ca.VENUES]
    para = ca.parse_paramount('{"rows": ["270108~7:00PM~Sc~13486/13487~Janeane Garofalo~JG.jpg", "270126~7:00PM~?~14028/14029~Temple Grandin~T.jpg", '
                              '"270322~8:00PM~S!~14480/14481~The Jayhawks~J.jpg", "270416~7:00PM~S~1/2~ConnectHER Film Festival~C.jpg"]}', T)
    if [(r["venue"], r["date"], r["time"], r["title"], r.get("contentType"), r.get("soldOut")) for r in para] != [
            ("State Theatre", "2027-01-08", "7:00 PM", "Janeane Garofalo", "comedy", None), ("State Theatre", "2027-03-22", "8:00 PM", "The Jayhawks", None, True)]:
        print(f"  FAIL Paramount and State list {para}")
        print("GATE FAILURE")
        sys.exit(1)
    saved = ca.parse_mothership(open(os.path.join(HERE, "austin", "mothership.json"), encoding="utf-8").read(), T)
    if short or bad or seen != right or not saved or got["comedysportz"][0]["time"] != "7:30 PM":
        print(f"  FAIL austin comedy                 short {short}; bad {bad[:2]}; {seen}")
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   austin comedy                 {sum(map(len, got.values()))} shows from 8 rooms, Kill Tony under its own name, open mics in, Mothership's saved list reads")


def posters_check():
    """Dec 31 2026 (Nick: "You're missing a lot on Austin ... We want total coverage"): posters.py finds a show's own
    picture and never lends it a logo, the room's picture, another show's or Ticketmaster's stock one."""
    import datetime as _dt, tempfile
    import city_austin as ca
    import posters as p
    T = _dt.date(2026, 12, 31)
    pages = {
        "https://a.com/robots.txt": "User-agent: *\nDisallow: /private/",
        "https://a.com/shows/one": '<meta property="og:image" content="https://a.com/room-logo.png"><script type="application/ld+json">'
                                   '[{"@type":"ComedyClub","image":"https://a.com/bar.jpg"},{"@type":"ComedyEvent","image":["https://a.com/one.jpg"]}]</script>',
        "https://a.com/shows/two": '<meta property="og:image" content="/two.webp">',
        "https://a.com/private/x": '<meta property="og:image" content="https://a.com/x.jpg">',
        **{f"https://b.com/e/{n}": '<meta property="og:image" content="https://b.com/front-door.jpg">' for n in range(5)},
        "https://frankkohl.com/": '<meta property="og:image" content="https://frankkohl.com/frank.jpg">',
        "https://www.ballardjamhouse.com/schedule.html": '<p>Fri Jan 8 7pm - Frank Kohl Trio, with John Stowell (guitar) <a href="https://frankkohl.com/">Website</a>'
                                                         ' 9pm - Silence of The Sea 9pm - Chip Parker sings <a href="https://chipparkersings.com/">Website</a></p>',
        "https://chipparkersings.com/": '<meta property="og:image" content="http://chipparkersings.com/chip.jpg">',
        "https://a.com/shows/gone": '<meta property="og:image" content="https://a.com/dead.jpg">',
        "https://a.com/shows/sauce": '<meta property="og:image" content="https://a.com/saas/logos/image_179.webp">',
        "https://www.funhouselounge.com/": '<img src="/wp/roast.jpg" alt="Roast Battle Portland"><img src="/wp/header.png" alt="Funhouse Lounge">'
                                           '<img src="/wp/couch.jpg" alt="Couch Change: A Comedy Show"><img src="/wp/uss-improvise-logo-4.jpg" alt="USS Improvise: The Next Generation: The Musical">',
        "https://r.com/cal": '<main><div><a href="/1"><img src="/p/lark.jpg"></a><h3>Meadow Larks</h3><p>Fri, Jan 8, 2027</p></div>'
                             '<div><img src="/p/larks-old.jpg"><h3>Meadow Larks</h3><p>Dec 30</p></div><div><img src="/p/room.jpg"><p>Nightjar Duo plays here often</p></div>'
                             '<div><img data-src="/p/quiet-giants.png" src="data:x"><p>Every month</p></div>'
                             '<div><p>Fri Jan 8</p><a href="/e/tin-hearts">Tin Hearts with Oak</a></div>'
                             '<div><p>Sat Jan 9</p><a href="/e/wrong">Silver Foxes</a></div>'
                             '<div><img src="/p/flyer.jpg"><p>Jan 8 Red Door Blue Lamp</p></div></main>',
        "https://r.com/e/tin-hearts": '<meta property="og:image" content="/p/tin.jpg">',
        "https://r.com/e/wrong": '<meta property="og:image" content="/p/foxes.jpg">',
        "http://www.littleredhen.com/pages/cal.html": '<table><tr><td>8 Santa Poco $5 cover <a href="poster/1.jpg">poster</a></td><td>3 Jukebox $5 cover</td>'
                                                       '<td>27 Farewell Show <a href="poster/2.jpg">poster</a> Sunday Jam</td><td>8 Farewell Two <a href="poster/3.jpg">poster</a> Weekly Jam</td></tr></table>',
    }

    def get(url):
        if url not in pages:
            raise RuntimeError("404 " + url)
        return pages[url]
    row = lambda venue, title, url="", **k: dict({"venue": venue, "title": title, "venueUrl": url, "date": "2027-01-08", "imageUrl": ""}, **k)
    shows = [row("A", "One", "https://a.com/shows/one"), row("A", "Two", "https://a.com/shows/two"), row("A", "X", "https://a.com/private/x"),
             *[row("B", f"Band {n}{n}", f"https://b.com/e/{n}") for n in range(5)],
             row("Egan's Ballard Jam House", "Frank Kohl Trio"), row("Egan's Ballard Jam House", "Chip Parker sings"),
             row("Egan's Ballard Jam House", "Silence of The Sea"), row("A", "Gone", "https://a.com/shows/gone"), row("A", "Sauce", "https://a.com/shows/sauce"),
             row("Funhouse Lounge", "Couch Change Comedy"), row("Funhouse Lounge", "Clue, the Improvised Mystery"),
             row("Little Red Hen", "Santa Poco"), row("Little Red Hen", "Jukebox"), row("Little Red Hen", "Sunday Jam"), row("Little Red Hen", "Weekly Jam"), row("Little Red Hen", "Weekly Jam", date="2027-01-15"), row("Esther's Follies", "Esther's Follies"),
             row("C", "Dale Watson", ak=["dale watson"], imageUrl="https://static.spotapps.co/spots/1/full"),
             row("D", "Dale Watson & His Lone Stars", ak=["dale watson"]), row("D", "Mike", ak=["mike"]),
             row("C", "Mike", ak=["mike"], imageUrl="https://static.spotapps.co/spots/2/full"),
             row("C", "Old Band", ak=["old band"], imageUrl="https://c.com/old-band-dec-12-flyer.jpg"), row("D", "Old Band", ak=["old band"]),
             row("C", "Ann Bee", ak=["ann bee"], imageUrl="https://static.spotapps.co/spots/3/full"), row("C", "Cee Dee", ak=["cee dee"], imageUrl="https://static.spotapps.co/spots/3/full"),
             row("D", "Ann Bee", ak=["ann bee"]),
             row("San Jac Saloon", "Holyce Trio", ak=["holyce trio"]), row("San Jac Saloon", "Holyce Smith"), row("Funhouse Lounge", "USS Improvise, the Next Generation, the Musical"),
             row("E", "Stocky", imageUrl="https://s1.ticketm.net/dam/c/1/x.jpg", actsV=[{"n": "Stocky", "img": "https://s1.ticketm.net/dam/c/1/x.jpg"}]),
             *[row("R", t, "https://r.com/cal") for t in ("Meadow Larks", "Nightjar Duo", "Quiet Giants", "Red Door", "Blue Lamp", "Tin Hearts", "Silver Foxes", "Quiet Giants: Valentine's Edition")],
             row("F", "Jay Leno", contentType="comedy"), row("F", "Joe Hill", contentType="comedy"), row("G", "Jay Leno"), row("F", "Comedy Showcase", contentType="comedy"),
             row("DNA Lounge", "Solo"), row("DNA Lounge", "Early", date="2027-01-09"), row("DNA Lounge", "Late", date="2027-01-09"), row("DNA Lounge", "Riddim", date="2027-01-10"),
             row("R", "Old Site", imageUrl="http://r.com/dead-old.jpg"),
             row("H", "City Symphony", imageUrl="https://h.com/ghibli.jpg"), row("H", "City Symphony", date="2027-01-09", imageUrl="https://h.com/simon.jpg"), row("H", "City Symphony", date="2027-01-15"),
             row("J", "Town Opera", imageUrl="https://h.com/tosca.jpg"), row("J", "Town Opera", date="2027-01-15"), row("J", "Lark Band", imageUrl="https://h.com/lb.jpg"), row("J", "Lark Band", date="2027-01-15")]
    act = lambda n, im, g="Comedy": {"name": n, "classifications": [{"genre": {"name": g}}], "images": [{"url": im, "ratio": "16_9", "width": 1024}]}
    a1 = "https://s1.ticketm.net/dam/a/1/"
    tm = {"Jay Leno": [act("Jay Leno", a1 + "leno.jpg"), act("Jay Leno Tribute", a1 + "no.jpg")],
          "Joe Hill": [act("Joe Hill", a1 + "h1.jpg"), act("Joe Hill", a1 + "h2.jpg")]}   # two people, one name: neither
    comics = lambda who: p.comic_photo(who, get=lambda n: {"_embedded": {"attractions": tm.get(n, [])}})
    with tempfile.TemporaryDirectory() as tmp:
        p.fill(shows, os.path.join(tmp, "c.json"), T, fetchers=(get,), pause=0, alive=lambda u: "dead" not in u and not u.endswith(("08b-1.jpg", "08c-1.jpg", "08d-1.jpg")), city="austin", comics=comics,
               copy=lambda u, folder, base: base + u.rsplit("/", 1)[-1] if u == "http://r.com/dead-old.jpg" else "")
        before = dict(pages)
        pages.clear()   # the second build opens nothing it already knows
        again = [dict(s, imageUrl="") for s in shows[:2] + [x for x in shows if x["title"] in ("Meadow Larks", "Red Door")]]
        p.fill(again, os.path.join(tmp, "c.json"), T, fetchers=(get,), pause=0, alive=lambda u: "dead" not in u, city="austin")
        # weeks later: a changed poster is picked up, a page that stopped answering keeps its old one
        later = [dict(s, imageUrl="") for s in shows[:2] + [x for x in shows if x["title"] == "Meadow Larks"]]
        pages["https://a.com/shows/one"] = '<meta property="og:image" content="https://a.com/one-new.jpg">'
        p.fill(later, os.path.join(tmp, "c.json"), T + _dt.timedelta(days=20), fetchers=(get,), pause=0, alive=lambda u: "dead" not in u, city="austin")
        assert [s["imageUrl"] for s in later] == ["https://a.com/one-new.jpg", "https://a.com/two.webp", "https://r.com/p/lark.jpg"], [s["imageUrl"] for s in later]
        pages.update(before)
    want = ["https://a.com/one.jpg", "https://a.com/two.webp", "", "", "", "", "", "", "https://frankkohl.com/frank.jpg", "https://chipparkersings.com/chip.jpg", "", "", "https://a.com/saas/logos/image_179.webp",
            "https://www.funhouselounge.com/wp/couch.jpg", "", "https://www.littleredhen.com/pages/poster/1.jpg", "", "", "", "", p.SERIES["Esther's Follies"],
            "https://static.spotapps.co/spots/1/full", "https://static.spotapps.co/spots/1/full", "", "https://static.spotapps.co/spots/2/full",
            "https://c.com/old-band-dec-12-flyer.jpg", "", "https://static.spotapps.co/spots/3/full", "https://static.spotapps.co/spots/3/full", "",
            "https://holyce.com/hero.jpg", "", "https://www.funhouselounge.com/wp/uss-improvise-logo-4.jpg", "",
            "https://r.com/p/lark.jpg", "", "https://r.com/p/quiet-giants.png", "", "", "https://r.com/p/tin.jpg", "", "", "https://s1.ticketm.net/dam/a/1/leno.jpg", "", "", "", "https://cdn.dnalounge.com/flyers/2027/01/08-1.jpg", "", "", "", "https://rainorshows.com/austin/pics/dead-old.jpg",
            "https://h.com/ghibli.jpg", "https://h.com/simon.jpg", "", "https://h.com/tosca.jpg", "", "https://h.com/lb.jpg", "https://h.com/lb.jpg"]
    have = [s["imageUrl"] for s in shows]
    assert not [v for s in shows for v in s.get("actsV") or [] if v["img"]], "a stock photo stayed on an act"
    # Pictures the Austin readers used to walk past.
    strip = ca.parse_sunset('<button class="squadup-checkout-event-box"><img src="https://cdn.filepicker.io/api/file/R"><div>Thursday, Dec 31, 2026, 8:00 PM</div>'
                            '<div class="event-name">NYE - Sunset Strip Comedy Club</div></button>', T)
    far = ca.parse_farout('<div><div data-list-poster><img src="https://f.com/p.png"></div><div data-list-details><div data-list-date>Thu Dec 31 2026</div>'
                          '<div data-list-title>NYE w/ Ewe</div></div></div>', T)
    hide = ca.parse_hideout('<a href="/shows/N?event_id=1"><img src="hideouttheatre.com/n.jpg" srcset="https://hideouttheatre.com/n.jpg?ver=1 1920w">'
                            '<span class="event_name">Nite</span><span class="event_date">Dec 31 7:00 pm</span></a>', T)
    cards = "".join(f'<div><img src="https://files.elfsightcdn.com/{n}.jpg"><div><span>Jan</span><span>{n}</span></div><div><span>LIVE MUSIC</span><span>Act {n}</span>'
                    f'<span>8:00 PM</span></div></div>' for n in (2, 3))
    bang = ca.parse_bangers("<div>" + cards + "</div>", T)
    data = {"data": {"items": {"2027-01-01": [{"title": "Dale Watson @10pm", "start_datetime": "2027-01-01 22:00:00", "images": [{"medium": {"url": "https://t.ly/dale.jpg"}}]}]}}}
    cont = ca.parse_continental('<div class="timely-event" aria-label="Friday, 10:00pm - 11:59pm, Dale Watson @10pm, no location, 1 January 2027"></div>'
                                '<script type="application/json" class="grabbed">' + json.dumps(data) + "</script>", T)
    imgs = [[r["imageUrl"] for r in x] for x in (strip, far, hide, bang, cont)]
    right = [["https://cdn.filepicker.io/api/file/R"], ["https://f.com/p.png"], ["https://hideouttheatre.com/n.jpg"],
             ["https://files.elfsightcdn.com/2.jpg", "https://files.elfsightcdn.com/3.jpg"], ["https://t.ly/dale.jpg"]]
    ca._TIMELY_ART.clear()
    if have != want or [s["imageUrl"] for s in again] != want[:2] + ["https://r.com/p/lark.jpg", ""] or imgs != right:
        print("  FAIL posters                       " + "; ".join(f"{s['title']}: {h!r} not {w!r}" for s, h, w in zip(shows, have, want) if h != w)
              + f"; cached {[s['imageUrl'] for s in again]}; readers {imgs}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   posters                       own page, room page, band's own site, act's own photo; no logos, stock, shared or dated pictures")


def austin_check():
    """Austin (Dec 30 2026): its readers against Dec 29 2026 captures, and tidy_title / tidy on titles seen that day."""
    import datetime as _dt
    import city_austin as ca
    T = _dt.date(2026, 12, 29)
    rd = lambda n: open(os.path.join(FIX, "austin-" + n + ".html")).read()
    got = {"bangers": ca.parse_bangers(rd("bangers"), T), "abgb": ca._spothopper("The ABGB")(rd("abgb"), T),
           "continental": ca.parse_continental(rd("continental"), T), "hotelvegas": ca.parse_hotelvegas(rd("hotelvegas"), T),
           "chessclub": ca.parse_chessclub(rd("chessclub"), T)}
    low = {"bangers": 30, "abgb": 15, "continental": 4, "hotelvegas": 5, "chessclub": 5}
    short = {k: len(v) for k, v in got.items() if len(v) < low[k]}
    bad = [(k, r) for k, v in got.items() for r in v if not r.get("title") or not r.get("date") or r["date"] < "2026-12-29"]
    two = ca.tidy([dict(venue="Radio/East", date="2027-01-10", time="7:00 PM", title="Some Band with Openers"),
                   dict(venue="Radio/East", date="2027-01-10", time="8:00 PM", title="Some Band", imageUrl="x"),
                   dict(venue="Mohawk", date="2027-01-10", time="8:00 PM", title="PENDING")])
    if short or bad or len(two) != 1 or two[0].get("imageUrl") != "x":
        print(f"  FAIL austin                        short {short}; bad {bad[:2]}; tidy {two}")
        sys.exit(1)
    print("  ok   austin                        " + ", ".join(f"{k} {len(v)}" for k, v in got.items()) + "; twins joined, PENDING dropped")


def last_year_rows_check():
    """Jan 1 2027: December shows still on a room's page, with no year, came back as next December."""
    import tempfile, datetime as _dt
    import build_shows as bs, scrape_venues as sv
    row = lambda v, d, t, u="": {"venue": v, "date": d, "title": t, "venueUrl": u}
    kenn = "https://www.mcmenamins.com/events/280098-opera-on-tap-portland"
    with tempfile.TemporaryDirectory() as tmp:
        arch = os.path.join(tmp, "archive.json")
        with open(arch, "w", encoding="utf-8") as fh:
            json.dump({"shows": [row("Mohawk", "2026-12-31", "NYE: Wolf Parade"), row("Kennedy School", "2026-12-11", "Opera On Tap Portland", kenn),
                                 row("Mohawk", "2026-09-01", "Old One")]}, fh)
        rows = [row("Mohawk", "2027-12-31", "NYE: Wolf Parade"), row("Mohawk", "2027-12-31", "Another Band"), row("Mohawk", "2027-01-09", "Born Twins"),
                row("Kennedy School", "2027-12-11", "Opera On Tap Portland", kenn), row("Mohawk", "2027-09-01", "Old One")]
        got = [r["title"] for r in bs.drop_last_year_rows(rows, arch, _dt.date(2027, 1, 1))]
        none = bs.drop_last_year_rows(rows, os.path.join(tmp, "missing.json"), _dt.date(2027, 1, 1))
    page = "<h1>December at the Spare Room</h1><ul><li>Sat 5th Norman Sylvester Band 9pm</li></ul>"
    sr = [r["date"] for r in sv.parse_spareroom(page, _dt.date(2027, 1, 1))] + [r["date"] for r in sv.parse_spareroom(page, _dt.date(2026, 12, 1))]
    twins = bs._tm_headliner("Sarah Julia 2027 Tour") == bs._tm_headliner("Sarah Julia")
    if got != ["Another Band", "Born Twins", "Opera On Tap Portland", "Old One"] or len(none) != 5 or not twins or sr != ["2026-12-05"] * 2:
        print(f"  FAIL last year's rows              {got} {len(none)} {twins} {sr}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   last year's rows              December left up in January isn't next December; McMenamins' real Dec 2027 nights stay")


def sorting_pins_check():
    """Dec 29 2026 (Nick: sorting is ongoing "across markets"). Every title a review found sorted wrong is pinned in
    sorting/pins.json and must stay right, in every city, by the rules alone. A mended title keeps its address."""
    sys.path.insert(0, HERE)
    import eval_kinds as ek
    import sort_check as sc
    bs = ek.load_bs(HERE)
    n, probs = sc.pin_failures(bs)
    for bad, good in (("Oregon Symphony presents Beethoven???s Emperor", "Oregon Symphony presents Beethoven\u2019s Emperor"),
                      ("V??kingur ??lafsson Plays Debussy", "V\u00edkingur \u00d3lafsson Plays Debussy"),
                      ("Eduardo Mendon\u00c3\u00a7a & Show Brazil", "Eduardo Mendon\u00e7a & Show Brazil"), ("Where's West?", "Where's West?")):
        slug = lambda t: bs.make_slug({"title": t, "venue": "X", "date": "2027-01-01"})
        if bs.clean_title(bad) != good or slug(bad) != slug(good):
            probs.append(f"mend {bad!r} -> {bs.clean_title(bad)!r}, {slug(bad)} / {slug(good)}")
    if not n or probs:
        print("  FAIL sorting pins                  " + ("; ".join(probs) or "sorting/pins.json is empty"))
        print("GATE FAILURE")
        sys.exit(1)
    print(f"  ok   sorting pins                  {n} titles found wrong in review stay right (sorting/pins.json)")


def eventbrite_series_check():
    # Dec 21 2026: a repeating Eventbrite event shows only its next date on
    # the organizer page. Occurrences come from the series' own JSON.
    import datetime as _dt, json as _j, fetch_headless as fh
    S = "1979378673897"
    api = _j.dumps({"events": [
        {"id": S, "is_series_parent": True, "start": {"local": "2026-01-03T17:00:00"}},
        {"id": "1", "series_id": S, "start": {"local": "2026-12-26T18:00:00", "utc": "2026-12-27T02:00:00Z"}},
        {"id": "2", "series_id": S, "start": {"local": "2027-01-08T19:00:00"}},
        {"id": "3", "series_id": S, "start": {"local": "2027-01-09T18:00:00"}, "status": "canceled"},
        {"id": "4", "series_id": "999", "start": {"local": "2027-01-10T18:00:00"}},
        {"id": "5", "start": {"local": "2027-01-11T18:00:00"}}]})
    other = _j.dumps({"events": [{"id": "7", "start_date": "2027-01-12", "start_time": "18:00:00"}]})
    bodies = [(f"https://www.eventbrite.com/api/v3/series/{S}/events/", 200, api),
              ("https://www.eventbrite.com/api/v3/destination/related/", 200, other), ("x/api/", 500, api), ("y/api/", 200, "<html>")]
    got = sv.eb_series_dates(bodies, S)
    loose = sv.eb_series_dates([("https://www.eventbrite.com/api/v3/other/", 200, api)], S)
    nth = sv.eb_nth_weekday_dates("Open Mic for musicians every 3rd Sunday of the month!", _dt.date(2027, 1, 17), _dt.date(2027, 5, 16), 4)
    nth_bad = sv.eb_nth_weekday_dates("every 3rd Sunday of the month", _dt.date(2027, 1, 17), _dt.date(2027, 5, 16), 3)
    old = fh.fetch_headless_capture
    fh.fetch_headless_capture = lambda *a, **k: bodies
    try:
        page = '"upcomingEvents":' + _j.dumps([{"id": S, "name": "Dueling Pianos", "url": f"https://www.eventbrite.com/e/dueling-pianos-tickets-{S}",
                "start_date": "2026-12-26", "start_time": "18:00:00", "additionalSessionsCount": "9+"}])
        rows = [(r["date"], r["time"]) for r in sv.parse_barrelroom(page, _dt.date(2026, 12, 21))]
    finally:
        fh.fetch_headless_capture = old
    ok = (("2027-01-08", "19:00") in got and "2027-01-10" not in dict(got) and "2027-01-09" not in dict(got)
          and loose == [("2026-12-26", "18:00"), ("2027-01-08", "19:00")]
          and [d.isoformat() for d in nth] == ["2027-02-21", "2027-03-21", "2027-04-18", "2027-05-16"] and nth_bad == []
          and rows[0] == ("2026-12-26", "6:00 PM") and ("2027-01-08", "7:00 PM") in rows)
    if not ok:
        print(f"  FAIL eventbrite series            {got} {loose} {nth} {nth_bad} {rows}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   eventbrite series             later dates from the series' JSON; other events and canceled nights ignored")


def dec21_audit_check():
    # Dec 21 2026 Monday audit, from the runner's own pages: Beach Hut's NYE
    # band missed and "No Music" days kept; Birch Street's undated NYE line
    # run into Dec 26; Goodfoot's upstairs NYE DJs hidden with the trivia.
    import datetime as _dt, build_shows as bld
    today, d = _dt.date(2026, 12, 21), os.path.join(HERE, "fixtures")
    bh = sv.parse_beachhut(open(os.path.join(d, "beachhut-dec2026.html"), encoding="utf-8").read(), today)
    bs_ = sv.parse_birchstreet(open(os.path.join(d, "birchstreet-dec2026.html"), encoding="utf-8").read(), today)
    ev = lambda t: {"title": t, "start_date": "2026-12-31 21:00:00", "url": "https://thegoodfoot.com/events/x/"}
    gf = [r["title"] for r in sv.goodfoot_rows([
        ev("NEW YEAR'S EVE with THE SOUL STEW DJ'S & THE SOUL MECHANIC (Upstairs Pub; 9pm Doors)"),
        ev("NO SHOW DOWNSTAIRS; UPSTAIRS PUB OPEN @ 5pm"), ev("DYKE POOL (6-9pm; Upstairs Pub)"),
        ev("SHANROCK'S TRIVIOLOGY (5pm Doors, 6PM Start; Upstairs Pub)")], today)]
    b = {r["date"]: (r["title"], r["time"]) for r in bs_}
    ok = ([(r["date"], r["time"]) for r in bh] == [("2026-12-26", "7:00 PM"), ("2026-12-31", "7:30 PM")]
          and "Bootleg Ridge" in bh[1]["title"]
          and bh[1].get("ticketUrl") == "https://www.tickettomato.com/event/10411"
          and len(bs_) == 11 and b["2026-12-26"] == ("Mia Nicholson", "8:00 PM")
          and b["2026-12-31"] == ("Robby Mayer", "9:00 PM") and "2026-12-25" not in b
          and len(gf) == 1 and "SOUL STEW" in gf[0]
          and len(bld.dedupe_shows([{"title": t, "venue": "The Goodfoot", "date": "2026-12-31", "time": "9:00 PM"}
                                    for t in ("NEW YEAR\u2019S EVE with YAK ATTACK (Downstairs Lounge; 9pm Doors)", gf[0])])[0]) == 2
          and "[key]" == sv._CAP_KEYS.sub("[key]", "AIza" + "a" * 35))
    if not ok:
        print(f"  FAIL dec21 audit                  {bh} {bs_} {gf}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec21 audit                   Beach Hut NYE band in, no-music days out; Birch NYE split; Goodfoot upstairs DJs kept")


def dec30_event_page_times_check():
    """Dec 30 2026: Mississippi Pizza's calendar lost its times and ages; Twilight's never had times. Both are read from
    the event page. Another date's page, a failed fetch and a row that has a time are left alone."""
    today = datetime.date(2026, 12, 30)
    page = ('<div class="col-12 eventAgeRestriction px-0"> Ages 21 and up </div>'
            '<script type="application/ld+json">{"@type":"WebSite"}</script>'
            '<script type="application/ld+json">{"@type": "Event", "startDate": "2027-01-25T19:00:00-0800"}</script>')
    row = lambda d, u, t="": {"title": "x", "venue": "Mississippi Pizza", "date": d, "time": t, "venueUrl": u, "age": ""}
    base = "https://mississippipizza.com/event/"
    rows = [row("2027-01-25", base + "a/"), row("2027-01-26", base + "a/"), row("2027-01-25", base + "down/"),
            row("2027-01-25", base + "a/", "5:00 PM"), row("2027-01-25", "https://elsewhere.com/event/a/")]
    asked, saved = [], (sv.fetch, sv.EVENT_PAGE_FILL)

    def fake(u):
        asked.append(u)
        if "down" in u:
            raise RuntimeError("down")
        return page
    try:
        sv.fetch, sv.EVENT_PAGE_FILL = fake, True
        sv._fill_from_event_pages(rows, "mississippipizza.com/event/", today)
    finally:
        sv.fetch, sv.EVENT_PAGE_FILL = saved
    got = [(r["time"], r["age"]) for r in rows]
    if got != [("7:00 PM", "21+"), ("", ""), ("", ""), ("5:00 PM", ""), ("", "")] or len(asked) != 3:
        print(f"  FAIL dec30 event page times         {got} {asked}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec30 event page times         time and age read from the event page; other date, failure, timed row, other site left alone")


def dec29_crystal_fill_check():
    # Dec 29 2026 repair: Crystal Ballroom's McMenamins-promoted nights (Mary
    # Wallopers, Trampled by Turtles...) reached neither Monqui nor Ticketmaster.
    # The McMenamins reader now reads location 2 as fill-only: a row lands only
    # on a date with no other Crystal row, so Monqui/TM rows and slugs stay.
    import datetime as _dt, build_shows as bld
    today = _dt.date(2026, 12, 29)
    frag = open(os.path.join(HERE, "fixtures", "mcmenamins-crystal-fill.html"), encoding="utf-8").read()
    saved = (sv._mcmenamins_session_get, sv._mcmenamins_filter_html, sv._mcmenamins_scroll_html,
             sv.MCMENAMINS_VENUES, sv.MCMENAMINS_FILL_VENUES)
    try:
        sv._mcmenamins_session_get = lambda s, u: "<html></html>"
        sv._mcmenamins_filter_html = lambda s, t, vid: "<html></html>"
        sv._mcmenamins_scroll_html = lambda s, vid, page_size=250: frag if vid == "2" else "<html></html>"
        sv.MCMENAMINS_VENUES = {}
        sv.MCMENAMINS_FILL_VENUES = {"2": "Crystal Ballroom"}
        rows = sv.parse_mcmenamins("<html></html>", today)
    finally:
        (sv._mcmenamins_session_get, sv._mcmenamins_filter_html, sv._mcmenamins_scroll_html,
         sv.MCMENAMINS_VENUES, sv.MCMENAMINS_FILL_VENUES) = saved
    held = [{"title": "Ninajirachi", "venue": "Crystal Ballroom", "date": "2027-01-05"},
            {"title": "Sylvan Esso", "venue": "Crystal Ballroom", "date": "2027-02-22"}]
    # Two fill rows one night both stand (only other sources block a date).
    two = [{"title": "Early", "venue": "Crystal Ballroom", "date": "2027-07-01", "_fill_only": True},
           {"title": "Late", "venue": "Crystal Ballroom", "date": "2027-07-01", "_fill_only": True}]
    other, fill = bld.split_fill_only(held + rows + two)
    n = bld.apply_fill_only(other, fill)
    by = {r["date"]: r for r in other}
    mw = by.get("2027-03-30", {})
    titles = [r["title"] for r in rows]
    ok = (len(rows) == 4 and all(r.get("_fill_only") and r["venue"] == "Crystal Ballroom" for r in rows)
          and "Fruition" in titles and not any("Bingo" in t or "Shamrock" in t or "Tour" in t for t in titles)
          and n == 5 and len(other) == 7
          and by["2027-01-05"]["title"] == "Ninajirachi"          # Monqui row kept, no double
          and mw.get("title") == "The Mary Wallopers" and mw.get("time") == "8:00 PM"
          and mw.get("age") == "all-ages" and "TheMaryWallopers" in mw.get("imageUrl", "")
          and mw.get("venueUrl", "") == "https://crystalballroompdx.com/events/278187"
          and by["2027-02-19"]["age"] == "21+"
          and not any("_fill_only" in r for r in other)
          and "2" not in sv.MCMENAMINS_VENUES)
    if not ok:
        print(f"  FAIL dec29 crystal fill            n={n} rows={rows} other={other}")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   dec29 crystal fill             ballroom's own crystalballroompdx.com nights fill open dates only; Ringlers/bingo/tour out; poster/time/age read; Monqui row kept")


def venue_hunt_portland_check():
    """Jan 1 2027 venue hunt: Rose City Book Pub, High Limit Room, High Water Mark, Rock Creek Tavern, and the house music at
    Edgefield and Grand Lodge."""
    import datetime as _dt
    T, bad = _dt.date(2027, 1, 1), []
    rd = lambda f: open(os.path.join(HERE, "fixtures", f), encoding="utf-8").read()

    def down(u):
        raise IOError("down")
    months = json.loads(rd("rosecitybookpub-jan2027.json"))
    asked = []

    def month(u):
        asked.append(u[-7:])
        return json.dumps(months.get(u[-7:], {"items": []}))
    rows = sv.parse_rosecitybookpub(json.dumps(months["01-2027"]), T, month)
    got = {(r["date"], r["time"], r["title"]) for r in rows}
    if (len(rows) != 15 or asked != ["02-2027", "03-2027"] or ("2027-01-02", "4:00 PM", "Jazz: Sari Isreb Quintet") not in got
            or ("2027-01-02", "7:00 PM", "Apple Seed") not in got or ("2027-02-13", "7:00 PM", "The Rose Pedals") not in got
            or any(w in t for _, _, t in got for w in ("Trivia", "Zine", "Drink", "Writers", "Open Mic", "MtG", "CLOSED", "Craft"))
            or rows[0]["address"] != "1329 NE Fremont St, Portland, OR 97212"):
        bad.append(f"book pub {len(rows)} {asked} {sorted(got)}")
    if len(sv.parse_rosecitybookpub(json.dumps(months["01-2027"]), T, down)) != 12:
        bad.append("book pub: a month that fails should leave the months already read")
    rows = sv.parse_highlimit(rd("highlimit-afton-jan2027.json"), T, down)
    by = {(r["date"], r["title"]): r for r in rows}
    if (len(rows) != 13 or by[("2027-01-01", "One Gladiator Fifty Leopards, Claire, Talking Doll, Dial")]["time"] != "7:30 PM"
            or by[("2027-01-10", "Red Room Fest")]["time"] or by[("2027-01-09", "Red Room Fest")]["price"] != "$25\u201335"
            or ("2027-01-14", "UnderRuneStuck #3") in by or ("2027-02-07", "Riley!") not in by
            or by[("2027-03-02", "DYING FETUS")]["price"] != "$49.50" or not by[("2027-03-02", "DYING FETUS")].get("soldOut")
            or ("2027-01-23", "Death Parade, Mu\u00f1eca, & Orc") not in by or ("2027-01-26", "Girl of Glass, Azshara, Surfaced & guests") not in by
            or ("2027-03-16", "HAYWIRE SHOW ONE") not in by or ("2027-03-16", "HAYWIRE SHOW TWO") not in by
            or any(r["age"] for r in rows)):
        bad.append(f"high limit {len(rows)} {sorted(by)}")
    opened = []

    def night(u):
        opened.append(u)
        return ('<html><img src="https://www.treetix.com/templates/highwatermark/navbar-brand.png"><p>Doors 8 Show 8:30</p><p>Ages 21 &amp; Over</p>'
                '<p>$15 advance</p><p>$20 at the door</p><img src="https://www.treetix.com/templates/highwatermark/images/events/2027-01-01-1-x.jpg?v=1"></html>')
    page, tt = rd("highwatermark-jan2027.html"), "https://www.treetix.com/event?id=%s&cal=highwatermark"
    rows = sv.parse_highwatermark(page, T, night, {tt % 204981: {"time": "8:30 PM", "price": "$10"}}, 0)
    by = {r["date"]: r for r in rows}
    if (len(rows) != 8 or "2027-01-05" in by or by["2027-01-08"]["title"] != "NATIONAL DIET with Exploding Whales, Sentient Meat"
            or by["2027-05-24"]["title"] != "RUNNER AND BOBBY" or by["2027-05-24"]["time"] or len(opened) != 4 or tt % 204981 in opened
            or by["2027-01-01"]["price"] != "$10" or by["2027-01-02"]["time"] != "8:30 PM" or by["2027-01-02"]["age"] != "21+"
            or by["2027-01-02"]["price"] != "$15 adv / $20 door" or not by["2027-01-02"]["imageUrl"].endswith("/images/events/2027-01-01-1-x.jpg")):
        bad.append(f"high water mark {len(rows)} opened {len(opened)} {by}")
    for alt in (page.replace("</div><div>", "<br>"), page.replace("<div>Friday January 1</div>", "<div><b>Friday</b> <i>January 1</i></div>")):
        if [(r["date"], r["title"]) for r in sv.parse_highwatermark(alt, T, None, {})] != [(r["date"], r["title"]) for r in rows]:
            bad.append("high water mark: another layout reads differently")
    saved = (sv._mcmenamins_session_get, sv._mcmenamins_filter_html, sv._mcmenamins_scroll_html, sv.MCMENAMINS_VENUES, sv.MCMENAMINS_FILL_VENUES)
    files = {"46": "rockcreek", "3": "edgefield", "4": "grandlodge"}
    try:
        sv._mcmenamins_session_get = lambda s, u: "<html></html>"
        sv._mcmenamins_filter_html = lambda s, t, vid: "<html></html>"
        sv._mcmenamins_scroll_html = lambda s, vid, page_size=250: rd(f"mcmenamins-{files[vid]}-jan2027.html")
        sv.MCMENAMINS_VENUES = {"46": "McMenamins Rock Creek Tavern"}
        sv.MCMENAMINS_FILL_VENUES = {"3": "McMenamins Edgefield", "4": "McMenamins Grand Lodge"}
        rows = sv.parse_mcmenamins("<html></html>", T)
    finally:
        (sv._mcmenamins_session_get, sv._mcmenamins_filter_html, sv._mcmenamins_scroll_html, sv.MCMENAMINS_VENUES, sv.MCMENAMINS_FILL_VENUES) = saved
    got = sorted((r["venue"].replace("McMenamins ", ""), r["title"], r["time"], bool(r.get("_fill_only"))) for r in rows)
    if got != [("Edgefield", "Blair Borax", "7:00 PM", True), ("Edgefield", "Uncle Mary and The Juke Joint Revival", "7:00 PM", True),
               ("Grand Lodge", "Lucid Fusion", "7:30 PM", True), ("Grand Lodge", "The McAllister Four All-Star Band", "7:30 PM", True),
               ("Rock Creek Tavern", "Irish Sundays Cary Novotny", "5:00 PM", False), ("Rock Creek Tavern", "Jawbone Flats", "8:00 PM", False),
               ("Rock Creek Tavern", "Open Bluegrass Jam", "7:00 PM", False),
               ("Rock Creek Tavern", 'The BundyBand "Sweet Preserves" Jazz Band', "8:00 PM", False)]:
        bad.append(f"mcmenamins {got}")
    got = sv.unread_reports(["High Limit Room (Afton)", "Alberta Street Pub", "Realm (realmpdx.com)"], [{"venue": "Realm"}],
                            {"High Limit Room (Afton)": "ChallengeError: challenge status 202"})
    if got != [("High Limit Room (Afton)", "could not be read: ChallengeError: challenge status 202"),
               ("Alberta Street Pub", "could not be read: no answer")]:
        bad.append(f"a venue that never opened must be named {got}")
    if bad:
        print("  FAIL venue hunt portland:", *bad, sep="\n    ")
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   venue hunt portland            Book Pub months, High Limit's Afton list, High Water Mark's TreeTix nights, Rock Creek, Edgefield and Grand Lodge house music")


def city_clock_check():
    """Jan 1 2027: Batch, Mayfair and Little Longhorn (Austin) were two hours early: set_clock() missed the copy of
    scrape_venues that the city files use. Read through each city's own readers, not through sv."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    import build_city as bc, city_austin as ca, city_bayarea as cb, city_seattle as cs
    T, bad = _dt.date(2027, 1, 1), []
    at = _dt.datetime(2027, 1, 3, 19, 0, tzinfo=_dt.timezone.utc)      # 1 PM in Austin, 11 AM on the coast
    sqs = json.dumps({"upcoming": [{"title": "Sunday Bluegrass Jam", "startDate": int(at.timestamp() * 1000), "fullUrl": "/e/jam"}]})
    ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270103T190000Z\nSUMMARY:One Night Band\nEND:VEVENT\n"
           "BEGIN:VEVENT\nDTSTART;TZID=America/Chicago:20270104T210000\nSUMMARY:Typed Zone Band\nEND:VEVENT\nEND:VCALENDAR\n")
    try:
        for city, want in ((ca, "1:00 PM"), (cs, "11:00 AM"), (cb, "11:00 AM"), (ca, "1:00 PM")):
            bc.set_clock(city)
            got = [r["time"] for r in ca._sqs("Batch", "https://www.batchatx.com/new-events")(sqs, T)]
            got += [r["time"] for r in ca._gcal("Little Longhorn Saloon", "https://x.test")(ics, T)]
            if got != [want, want, "9:00 PM"]:
                bad.append(f"{city.__name__}: {got}, wanted {want}")
            if cs._sv()._ASP_PDT != ZoneInfo(bc.TZ) or bc.bs._sv()._ASP_PDT != ZoneInfo(bc.TZ):
                bad.append(f"{city.__name__}: the two copies of scrape_venues are on different clocks")
    finally:
        bc.set_clock(cs)
    if bad:
        raise SystemExit("FAIL city clock: " + "; ".join(bad))
    print("  ok   city clock                     Austin's shared readers run on Austin time; Seattle and the Bay Area stay Pacific")


def jan1_repair_check():
    """Jan 1 2027: on New Year's Day December's leftovers came back as December 2027; Little Red Hen's page was still
    December; Donn's Depot, Cactus Cafe and Wolves & People were read only as far as their first page."""
    import contextlib, datetime as _dt, io, types
    import build_city as bc, city_austin as ca, city_seattle as cs
    D, bad = _dt.date, []
    T = D(2027, 1, 1)
    # a date typed without its year
    got = [sv.infer_year(12, T), sv.infer_year(11, T), sv.infer_year(1, T), sv.infer_year(9, T), sv.infer_year(1, D(2026, 12, 31)),
           sv.infer_year(12, D(2027, 2, 3)), sv.infer_year(12, D(2027, 3, 1))]
    if got != [2026, 2026, 2027, 2027, 2027, 2026, 2027]:
        bad.append(f"infer_year {got}")
    got = [f(x) for f in (lambda md: sv._next_date(T, *md), lambda md: ca._day(D(2000, *md).strftime("%b %d"), T)) for x in ((12, 31), (1, 5), (9, 3))]
    if got != [D(2026, 12, 31), D(2027, 1, 5), D(2027, 9, 3)] * 2 or ca._day("Fri, December 31, 2027", T) != D(2027, 12, 31):
        bad.append(f"next date {got}")
    # a calendar that lists only what's ahead (Elephant Room) keeps next December
    bz = '<table><tr><td class="event-when">Tue, Dec 14 <span class="time">9:00PM</span></td><td class="event-name"><a href="/event/1">Boss Street Brass Band</a></td></tr></table>'
    if [(r["date"], r["time"]) for r in ca._bandzoogle(bz, T, "Elephant Room", "https://www.elephantroom.com")] != [("2027-12-14", "9:00 PM")]:
        bad.append("elephant room's next December")
    if not cs.tripledoor_urls(T)[0].endswith("?month=1&year=2027"):
        bad.append("triple door's own month")
    # Little Red Hen: this month's own address is opened only when the two usual pages gave nothing
    if cs.littleredhen_urls(T)[1][-10:] != "feb27.html" or cs.littleredhen_backup(T)[0][-14:] != "cal_jan27.html":
        bad.append("red hen urls")
    page = lambda mon: f"<p>Entertainment Calendar | {mon}</p><table><tr><td>2<br>Dakota Poorman<br>$10 cover</td></tr></table>"
    def run(pages):
        src = next(s for s in cs.SOURCES if s["name"].startswith("Little Red Hen"))
        opened, was = [], bc._read
        def read(s, url, saved):
            opened.append(url.rsplit("/", 1)[-1])
            if opened[-1] not in pages:
                raise RuntimeError("404")
            return pages[opened[-1]]
        bc._read = read
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rows = bc.run_sources(types.SimpleNamespace(KEY="seattle", SOURCES=[src], VENUES=cs.VENUES, AEG_IDS={}), T)
        finally:
            bc._read = was
        return [(r["date"], r["title"]) for r in rows if r["venue"] == "Little Red Hen"], [u for u in opened if u.startswith("cal")]
    jan = [("2027-01-02", "Dakota Poorman")]
    if run({"cal.html": page("December 2026"), "cal_jan27.html": page("January 2027")}) != (jan, ["cal.html", "cal_feb27.html", "cal_jan27.html"]) \
            or run({"cal.html": page("January 2027"), "cal_jan27.html": page("January 2027")}) != (jan, ["cal.html", "cal_feb27.html"]):
        bad.append("red hen's new month")
    # Donn's Depot: every month the browser drew; weeklies six weeks out, the rest as listed
    card = lambda n, d: f'<div class="eventon_list_event"><span itemprop="name">{n}</span><meta itemprop="startDate" content="{d.year}-{d.month}-{d.day}T21:00-5:00"></div>'
    weekly = [T + _dt.timedelta(days=4 + 7 * k) for k in range(16)]
    dd = ca.parse_donns("".join(card("Grouchy Like Riley", d) for d in weekly) + card("HOTCAKES!", D(2027, 4, 17)) + card("Nash Hernandez Orchestra", D(2027, 2, 13)) * 2
                        + card("CLOSED for the 4th Of July Holiday!", D(2027, 7, 4)), T)
    if [r["date"] for r in dd if r["title"] == "HOTCAKES!"] != ["2027-04-17"] or len(dd) != 8 or max(r["date"] for r in dd if "Riley" in r["title"]) != "2027-02-09":
        bad.append(f"donns {[(r['date'], r['title']) for r in dd]}")
    # Cactus Cafe: the union's list writes one p.m. for both ends, and no year
    row = lambda ti, when: (f'<div class="views-row"><div class="views-field-field-utevent-status">Event Status Scheduled</div><div class="views-field-field-utevent-main-media">'
                            f'<img src="/sites/x.png"></div><div class="views-field-title"><a href="/events/a">{ti}</a></div><div class="views-field-field-utevent-datetime">'
                            f'<span>Date and time:</span> {when}</div><div class="views-field-field-utevent-location">Cactus Cafe</div></div>')
    cc = ca.parse_cactus(row("Johanna Warren Live at The Cactus Cafe!", "Feb. 10, 7:30 to 9:30 p.m.") + row("BettySoo", "Feb. 20, 9 to 10 p.m.")
                         + row("Jack Fister Live at The Cactus Cafe!", "Friday January 29, 2027, 7:30 pm - 9:30 pm") + row("Matinee", "March 7, 11:30 a.m. to 1 p.m."), T)
    if [(r["title"], r["date"], r["time"]) for r in cc] != [("Johanna Warren", "2027-02-10", "7:30 PM"), ("BettySoo", "2027-02-20", "9:00 PM"),
                                                          ("Jack Fister", "2027-01-29", "7:30 PM"), ("Matinee", "2027-03-07", "11:30 AM")]:
        bad.append(f"cactus {[(r['title'], r['date'], r['time']) for r in cc]}")
    # Wolves & People: the shows past the page's first 12
    ev = lambda i, n, d, **k: dict({"id": str(i), "name": n, "url": f"https://www.eventbrite.com/e/{i}", "start_date": d, "start_time": "19:00"}, **k)
    html = '"primary_organizer_id": "77" "hasMoreUpcoming":true "upcomingEvents":' + json.dumps([ev(1, "Live Music: Wil Kinky", "2027-01-30")])
    more = json.dumps({"events": [ev(1, "Live Music: Wil Kinky", "2027-01-30"), ev(2, "Live Music: Late Band", "2027-02-27"), ev(3, "Off", "2027-02-28", is_cancelled=True)]})
    wp = sv.parse_wolves(html, T, fetcher=lambda u: more)
    if [(r["title"], r["date"], r["time"], r["venue"]) for r in wp] != [("Live Music: Wil Kinky", "2027-01-30", "7:00 PM", "Wolves & People Bar"),
                                                                       ("Live Music: Late Band", "2027-02-27", "7:00 PM", "Wolves & People Bar")]:
        bad.append(f"wolves {wp}")
    # Olsen Run: the browser tier hands the shop's JSON back inside a page
    import html as _html
    raw = load("olsenrun-products.json")
    if sv.parse_olsenrun(f"<html><body><pre>{_html.escape(raw)}</pre></body></html>", TODAY) != sv.parse_olsenrun(raw, TODAY) or sv.parse_olsenrun("<html>Just a moment</html>", TODAY):
        bad.append("olsen run in <pre>")
    if bad:
        print("  FAIL jan1 repair                  " + "; ".join(bad))
        print("GATE FAILURE")
        sys.exit(1)
    print("  ok   jan1 repair                  December's leftovers stay last year's; Red Hen's new month; Donn's, Cactus Cafe and Wolves read past page one; Olsen Run from a browser")


if __name__ == "__main__":
    main()
    coverage_check()
    talk_page_check()
    multi_time_check()
    realm_poster_check()
    submission_fold_check()
    tm_same_act_check()
    tm_guard_check()
    batch_four_check()
    safety_net_check()
    all_past_quiet_check()
    spare_room_links_check()
    spare_room_runon_check()
    switchback_crlf_check()
    arbor_wp_check()
    getdown_relaunch_check()
    goodfoot_doors_check()
    goodfoot_snapshot_check()
    wonderlove_check()
    bunkbar_relaunch_check()
    siteground_wait_check()
    browser_json_check()
    sqs_rediscover_check()
    abbey_rhp_series_check()
    wix_hasmore_check()
    reser_ics_check()
    reser_archive_check()
    wix_canceled_check()
    dec3_batch_check()
    abbey_pages_check()
    strum_tls_check()
    strum_snapshot_check()
    tribe_pages_check()
    mm_retry_check()
    wonder_rhp_check()
    dec21_audit_check()
    eventbrite_series_check()
    seattle_city_check()
    seattle_safety_net_check()
    seattle_round4_check()
    seattle_bluemoon_check()
    portland_dec31_check()
    city_archive_check()
    city_health_check()
    seattle_dec31_check()
    record_stores_check()
    seattle_whole_lists_check()
    seattle_comedy_check()
    every_city_check()
    new_city_check()
    vivid_retry_check()
    vivid_keep_check()
    further_out_check()
    seattle_townhall_check()
    seattle_rooms_check()
    seattle_rooms2_check()
    seattle_rooms3_check()
    show_kinds_check()
    austin_check()
    austin_comedy_check()
    bayarea_check()
    denver_check()
    losangeles_check()
    saltlakecity_check()
    vancouverbc_check()
    posters_check()
    last_year_rows_check()
    sorting_pins_check()
    dec25_repair_check()
    lyonsden_stale_upcoming_check()
    dec28_repair_check()
    dec29_crystal_fill_check()
    dec30_event_page_times_check()
    jan1_repair_check()
    city_clock_check()
    venue_hunt_portland_check()
