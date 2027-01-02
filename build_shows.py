#!/usr/bin/env python3
"""
PortlandLive build step.

Takes scraped + hand-added shows from scripts/manual_shows.json, dedupes, sorts,
assigns ids, and writes shows.json (what the site reads). No API key required.

Pipeline:
    1. scrape_venues.py   -> writes scripts/manual_shows.json
    2. build_shows.py     -> reads that, writes shows.json
The GitHub Action runs both in order, then commits shows.json.
"""
import sys
import collections, json, os, datetime, time
import re
import html as _html

_DASHES = re.compile(r"[\u2010-\u2015]")
_TAG_RE = re.compile(r"<[^>]+>")
_NONALNUM = re.compile(r"[^0-9a-z]+")


_LOST_LETTERS = {"V??kingur ??lafsson": "V\u00edkingur \u00d3lafsson"}


def _mend_letters(t):
    """Letters a source broke on the way to us (Dec 29 2026): "Beethoven???s Emperor", "Eduardo Mendon\u00c3\u00a7a". A slug
    drops every non-ASCII letter, so the mended title keeps the address the broken one had (test_parsers checks)."""
    t = re.sub(r"(?<=\w)\?\?\?(?=s\b)", "\u2019", t)
    for bad, good in _LOST_LETTERS.items():
        t = t.replace(bad, good)
    if re.search("\u00c3[\u0080-\u00bf]|\u00e2\u20ac", t):
        for enc in ("latin-1", "cp1252"):
            try:
                return t.encode(enc).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass
    return t


def clean_title(t):
    # Strip HTML tags and decode entities so raw markup (e.g. a <span> from
    # a source feed) never reaches shows.json. Decode first (entities can
    # reveal tag chars), strip tags, decode again, then collapse whitespace.
    t = _html.unescape(t or "")
    t = _TAG_RE.sub("", t)
    t = _html.unescape(t)
    return _mend_letters(re.sub(r"\s+", " ", t).strip())


# Age restriction, derived from the title. Sources put it there as a trailing
# suffix ("... - 21+", "... (21+)", "... - ALL AGES!") rather than in a field
# of its own, so this reads it back out into one.
#
# CRITICAL: this NEVER modifies the title. make_slug() derives a show's
# permanent identity from its title, and those slugs are referenced by
# archive.json and by every show_slug row in Supabase (comments, ticket_posts,
# show_attendees, show_threads). Rewriting a title to strip the suffix would
# silently break all of them.
#
# Three states, not two: "21+", "all-ages", or absent. Absent means UNKNOWN and
# must stay distinguishable from "known to be all-ages" -- most shows carry no
# age information at all, and a filter that quietly treats unknown as either
# answer would be lying about coverage.
_AGE_21 = re.compile(r"(?:^|[\s\-\u2013\u2014(\[])(?:21\s*\+|21\s*(?:&|and)\s*over|21\s*and\s*up)", re.I)
_AGE_18 = re.compile(r"(?:^|[\s\-\u2013\u2014(\[])18\s*\+", re.I)
_AGE_ALL = re.compile(r"(?:^|[\s\-\u2013\u2014(\[])all\s*ages", re.I)


def detect_age(title):
    """Return '21+', '18+', 'all-ages', or '' (unknown) for a show title."""
    t = title or ""
    # "21+ to drink" is a bar rule, not a door rule (Dec 7 2026) -- same cut
    # as scrape_venues._cut_drink_rule.
    t = re.sub(r"\b21\s*(?:\+|&\s*(?:over|up)|and\s*(?:over|up)|or\s*over)?\s*(?:(?:w/?|with)\s*(?:valid\s*)?id\s*)?"
               r"(?:to\s+(?:drink|purchase\s+alcohol|consume\s+alcohol|buy\s+alcohol)|for\s+alcohol)\b", " ", t, flags=re.I)
    # Checked most-restrictive first: a title carrying both (rare, e.g. an
    # all-ages early show followed by a 21+ late one) should not be advertised
    # as all-ages.
    if _AGE_21.search(t):
        return "21+"
    if _AGE_18.search(t):
        return "18+"
    if _AGE_ALL.search(t):
        return "all-ages"
    return ""


# Venue-level age defaults, applied ONLY where the title says nothing.
#
# Title detection covers about 3% of the feed, because most venues simply do
# not put an age in the show title. The rest of the coverage has to come from
# house policy -- but a wrong age here is worse than no age at all: it sends
# someone to a door they cannot get through, or keeps a parent home from a
# show their kid could have attended. That is exactly the trust this site
# trades on, so the bar for entry is deliberately high.
#
# ADMISSION STANDARD -- a venue belongs here only if BOTH hold:
#   1. The venue states the policy ITSELF (its own site, its own ticketing
#      page, its own booking info). Aggregators and ticket resellers hedge
#      ("most events are 21+") and are not evidence of a blanket rule.
#   2. The policy is UNCONDITIONAL -- "all shows are 21+", not "most shows".
#      A venue that runs all-ages matinees, has a kid-friendly dining room,
#      or varies by show does NOT get a default, no matter how many of its
#      shows are in fact 21+.
#
# Laurelthirst is the worked example of an exclusion: a full bar that is also
# kid-friendly and runs free all-ages bluegrass matinees. At 90 shows it is
# the second-largest venue in the feed and defaulting it to 21+ would be
# wrong on every matinee. It stays unknown until the venue is asked directly.
#
# Each entry carries the source it was read from, so a future maintainer can
# re-check it rather than inheriting an unsourced assertion. Venues drift --
# ownership changes, licenses change -- so these are re-verifiable claims,
# not permanent facts.
VENUE_AGE_DEFAULT = {
    # "All shows are 21+" -- venue's own Eventbrite organizer page.
    # https://www.eventbrite.com/o/kellys-olympian-3225803660
    "Kelly's Olympian": "21+",
    # 21+ with no exceptions -- confirmed by Nick, who plays and books these
    # rooms, against the same standard as Kelly's: no all-ages nights, no
    # matinees, minors never admitted. Asked about eight bars at once; this is
    # the only one he was certain enough to put on the list. 2026-09-14.
    "Starday Tavern": "21+",
}


def _norm_key(s):
    # Aggressive normalization used ONLY for the dedupe key (not display):
    # strip HTML, dash-normalize, lower, and collapse every run of
    # non-alphanumerics to one space so punctuation/spacing/markup variants
    # of the same title or venue can never form a distinct key.
    s = _TAG_RE.sub("", _html.unescape(s or ""))
    s = _DASHES.sub("-", s).lower()
    return _NONALNUM.sub(" ", s).strip()


def _norm_title(t):
    return _norm_key(t)


def _norm_venue(v):
    return _norm_key(v)

HERE = os.path.dirname(__file__)
MANUAL = os.path.join(HERE, "manual_shows.json")
OUT = os.path.join(HERE, "shows.json")
ARCHIVE = os.path.join(HERE, "archive.json")


# --- Append-only past-show archive -------------------------------------------
# archive.json is an accumulative record of shows that have already happened.
# It only ever GROWS: past shows are merged in before the live feed drops them,
# so their data survives even after the scraper overwrites manual_shows.json.
# Identity is a STABLE SLUG derived from immutable facts (date + venue + title),
# NOT the build's sequential integer id (which is reassigned every run).

_ARCHIVE_SOURCE = "Append-only archive of past shows (accumulated across builds)"
_ARCHIVE_FIELDS = ("title", "venue", "neighborhood", "address",
                   "date", "time", "times", "venueUrl", "ticketUrl", "imageUrl", "age", "contentType", "price")


def fix_moved_shows(shows):
    """'MOVED TO ALADDIN THEATER: Emma Ruth Rundle' listed at Polaris Hall
    (Nick, Nov 25 2026). If the new room already lists that night's show, drop
    the old listing; otherwise move it there and strip the note."""
    venues = sorted({x.get("venue", "") for x in shows if x.get("venue")}, key=len, reverse=True)
    out = []
    for x in shows:
        m = re.match(r"^[\W_]*moved\s+to\s+(?:the\s+)?(.+)$", x.get("title") or "", re.I)
        if not m:
            out.append(x)
            continue
        rest = m.group(1)
        new_v = next((v for v in venues if rest.lower().startswith(v.lower())), None)
        if not new_v:
            out.append(x)
            continue
        act = re.sub(r"^[\s:*\-\u2013\u2014!]+", "", rest[len(new_v):]).strip()
        key = re.sub(r"[^a-z0-9]", "", act.lower())[:8]
        dup = any(y is not x and y.get("venue") == new_v and y.get("date") == x.get("date")
                  and key and re.sub(r"[^a-z0-9]", "", (y.get("title") or "").lower()).startswith(key)
                  for y in shows)
        if dup:
            continue
        x = dict(x, venue=new_v, title=act or x.get("title"))
        out.append(x)
    return out



# Venues whose OWN feed is the source of truth (Dec 7 2026): on any date that
# feed lists a show, other sources' rows for that venue are dropped. Monqui
# also lists Stumptown Music Hall, with doors times and its own spelling
# ("Fontaines DC" vs the venue's "Fontaines D.C."), which made a second row.
VENUE_OWN_FEED = {"Stumptown Music Hall": "https://www.stumptownmusichall.com/calendar"}


def prefer_venue_feed(shows):
    own = {(s.get("venue"), s.get("date")) for s in shows
           if VENUE_OWN_FEED.get(s.get("venue")) and s.get("venueUrl") == VENUE_OWN_FEED[s.get("venue")]}
    out, dropped = [], 0
    for s in shows:
        v = s.get("venue")
        if v in VENUE_OWN_FEED and (v, s.get("date")) in own and s.get("venueUrl") != VENUE_OWN_FEED[v]:
            dropped += 1
            continue
        out.append(s)
    if dropped:
        print(f"  Venue's own feed wins: {dropped} other-source row(s) dropped ({', '.join(VENUE_OWN_FEED)})")
    return out

# Shows you watch from home (Dec 31 2026, Nick): no room to scrape, so they are
# listed here. The site drops Directions / Miracles / Listen for these venues
# (ONLINE_VENUES in index.html) and seo_pages.py marks them as online events.
# Past dates fall out of the feed by themselves. Portland only: Rachelle
# Cochran is a Portland comic.
ONLINE_SHOWS = [
    {"title": "Opening Night with Rachelle Cochran", "venue": "Tomatoes",
     "neighborhood": "Online, watch from home", "address": "",
     "date": "2027-01-10", "time": "7:00 PM", "venueUrl": "https://throwtomatoes.lol/",
     "imageUrl": "https://rainorshows.com/assets/tomatoes-opening-night.jpg",
     "age": "18+", "price": "Free", "contentType": "comedy", "ticketer": None,
     "about": "Portland\u2019s own Rachelle Cochran, one of Willamette Week\u2019s Funniest Five of 2025, "
              "plays the first Tomatoes show. Four comics, three rounds, one winner. You watch from your "
              "phone or computer, and you decide who stays: laugh, or throw a tomato. Free to watch with "
              "a free account."},
]


def split_fill_only(shows):
    """Pull out rows a source marked "_fill_only" (McMenamins' Crystal Ballroom
    list, Dec 29 2026). Returns (other rows, fill rows)."""
    keep, fill = [], []
    for s in shows:
        (fill if s.get("_fill_only") else keep).append(s)
    return keep, fill


def apply_fill_only(shows, fill):
    """Pure: add each fill row only on a date where no other row sits at its
    venue, so the room's existing rows (and their slugs) are never doubled or
    renamed. Mutates and returns `shows`; strips the marker."""
    # Only other sources' rows block a date: two fill rows the same night
    # (a 10 AM building tour and the evening show, Dec 29 2026) both stand,
    # else the first one hid Fruition and the NYE ball.
    taken = {(s.get("venue", ""), (s.get("date") or "")[:10]) for s in shows}
    added = 0
    for r in fill:
        k = (r.get("venue", ""), (r.get("date") or "")[:10])
        if k in taken:
            continue
        r = dict(r); r.pop("_fill_only", None)
        shows.append(r); added += 1
    return added


_TWIN_STOP = {"with", "from", "night", "show", "live", "music", "band", "tribute", "presents", "present", "special", "guest", "party", "dance"}


def _twin_words(title):
    return {w for w in re.sub(r"['\u2019]", "", (title or "").lower()).replace("/", " ").split()
            for w in [re.sub(r"[^a-z0-9]", "", w)] if len(w) >= 4 and w not in _TWIN_STOP}


def fold_double_entries(shows):
    """Two single-room calendars that enter one show twice (Dec 31 2026 sorting check). Returns the rows to keep.

    Starday Tavern: the calendar carries a standing entry and a second one with the bill ("2nd Base" and "2ND BASE /
    THE BLAZING SUNS", both 8 PM). Same start time and a shared name is one show; the fuller title stays. A "Special
    Guest" placeholder gives way to whatever else is in its slot.
    WOW Hall: TicketWeb words the title and the time its own way. The hall's own row stays and takes the ticket link.
    The row that stays keeps its own title, so its address doesn't move."""
    gone = set()
    slots = {}
    for i, r in enumerate(shows):
        if r.get("venue") in ("Starday Tavern", "WOW Hall"):
            slots.setdefault((r["venue"], r.get("date")), []).append(i)
    squeeze = lambda i: len(re.sub(r"[^a-z0-9]", "", (shows[i].get("title") or "").lower()))
    ticketweb = lambda i: "ticketweb.com" in (shows[i].get("venueUrl") or "")
    guest = lambda i: bool(re.match(r"(?i)special guest\b", shows[i].get("title") or ""))
    for (venue, _d), idx in slots.items():
        for a in idx:
            for b in idx:
                if a >= b or a in gone or b in gone:
                    continue
                A, B = shows[a], shows[b]
                shared = _twin_words(A.get("title")) & _twin_words(B.get("title"))
                if venue == "Starday Tavern":
                    if not (A.get("time") and A.get("time") == B.get("time") and (shared or guest(a) != guest(b))):
                        continue
                    rank = lambda i: (not guest(i), squeeze(i), -len((shows[i].get("title") or "").split()))
                    keep, drop = (a, b) if rank(a) >= rank(b) else (b, a)
                else:
                    if not shared or ticketweb(a) == ticketweb(b):
                        continue
                    keep, drop = (b, a) if ticketweb(a) else (a, b)
                for f in ("time", "imageUrl", "ticketUrl", "age", "price", "about"):
                    if not (shows[keep].get(f) or "").strip() and (shows[drop].get(f) or "").strip():
                        shows[keep][f] = shows[drop][f]
                if shows[drop].get("soldOut"):
                    shows[keep]["soldOut"] = True
                gone.add(drop)
    if gone:
        print(f"  Double entries: {len(gone)} row(s) folded into the same show's other listing")
    return [r for i, r in enumerate(shows) if i not in gone]


def dedupe_shows(shows):
    """One row per (title, venue, date); extra show times go in `times`.
    Returns (deduped, time_collisions)."""
    shows = fold_double_entries(shows)
    # dedupe on (normalized title, normalized venue, date)
    seen, deduped = {}, []
    time_collisions = []
    for s in shows:
        k = (_norm_title(s.get("title","")),
             _norm_venue(s.get("venue","")),
             s.get("date",""))
        if not (s.get("title") and s.get("date")):
            continue
        if k not in seen:
            seen[k] = s; deduped.append(s)
        else:
            # Same title/venue/date already kept. If BOTH rows carry a
            # non-empty, differing time they may be two real shows that day
            # -> flag instead of silently dropping.
            kept = seen[k]
            t_new = (s.get("time") or "").strip()
            t_old = (kept.get("time") or "").strip()
            # Sold out across copies: two sources describing the SAME set
            # (doors vs show time) -> either saying so is enough. A second
            # SET of the same bill (75+ min apart; Helium's 7:00 sold out,
            # 9:30 open, Oct 31 2026) -> the night is sold out only when
            # every set is, else the open set vanishes behind the badge.
            _have_m = [_time_min(t) for t in (kept.get("_times") or [t_old])]
            _tn = _time_min(t_new) if t_new else None
            _other_set = bool(t_new and t_old and t_new != t_old and _tn is not None
                              and all(m is not None and abs(_tn - m) >= 75 for m in _have_m))
            if _other_set:
                all_sold = kept.get("_sold_all", bool(kept.get("soldOut"))) and bool(s.get("soldOut"))
                kept["_sold_all"] = all_sold
                if all_sold:
                    kept["soldOut"] = True
                else:
                    kept.pop("soldOut", None)
            elif s.get("soldOut"):
                kept["soldOut"] = True
            if t_new and t_old and t_new != t_old:
                # Two shows the same night (Sep 22 2026: Helium's 7:00 and
                # 9:30 were merged and every late show vanished). Times 75+
                # minutes from every time already kept are another show and
                # go in `times`; closer ones are doors-vs-show from two
                # sources and stay a collision. One row either way -- the
                # slug is date + venue + title, and slugs are sacred.
                have = kept.get("_times") or [t_old]
                mins = [_time_min(t) for t in have]
                tn = _time_min(t_new)
                if tn is not None and all(m is not None and abs(tn - m) >= 75 for m in mins):
                    kept["_times"] = have + [t_new]
                elif t_new not in have:
                    time_collisions.append((s.get("title"), s.get("venue"), s.get("date"), t_old, t_new))
            # Field-merge: the dropped duplicate may carry data the kept row
            # lacks. Adopt the dup's value for any field the kept row left
            # empty so dedupe never discards information (e.g. a missing time,
            # image, or ticket link filled in by a second listing of the show).
            for _f in ("time", "imageUrl", "venueUrl", "ticketUrl"):
                if not (kept.get(_f) or "").strip() and (s.get(_f) or "").strip():
                    kept[_f] = s[_f]

    # Same act, same room, same night, same slot, under two different titles
    # (Sep 22 2026): "Norman Sylvester Band" / "... w/ Lenanne Miller" at
    # Wilfs, "MISSIO: ... w/ Ryan Oakes" / "... with Ryan Oakes" at the Star.
    # Keep the venue's own listing over one Ticketmaster added (else the
    # first), and fill its blanks from the other. Times 75+ minutes apart or
    # an "Early Show"/"Late Show" label keep them apart.
    kept, by_act, acts = [], {}, 0
    for s in deduped:
        head = _tm_headliner(s.get("title"))
        key = (s.get("date"), _venue_key(s.get("venue")), head, _tm_slot(s.get("title"))) if head else None
        twin = None
        for k in (by_act.get(key) or []) if key else []:
            a, b = _time_min(k.get("time") or ""), _time_min(s.get("time") or "")
            if a is None or b is None or abs(a - b) < 75:
                twin = k
                break
        if twin is not None:
            # The venue's own listing wins over one Ticketmaster added.
            if twin.get("_tm") and not s.get("_tm"):
                i = kept.index(twin)
                for _f in ("time", "imageUrl", "venueUrl", "ticketUrl", "age", "price"):
                    if not (s.get(_f) or "").strip() and (twin.get(_f) or "").strip():
                        s[_f] = twin[_f]
                kept[i] = s
                by_act[key][by_act[key].index(twin)] = s
                acts += 1
                continue
            for _f in ("time", "imageUrl", "venueUrl", "ticketUrl", "age", "price"):
                if not (twin.get(_f) or "").strip() and (s.get(_f) or "").strip():
                    twin[_f] = s[_f]
            acts += 1
            continue
        kept.append(s)
        if key:
            by_act.setdefault(key, []).append(s)
    if acts:
        print(f"  Same-act twins: {acts} row(s) merged into the listing already there (one act, one room, one night)")
    deduped = kept

    multi = 0
    for s in deduped:
        ts = s.pop("_times", None)
        if ts:
            ts = sorted(set(ts), key=lambda t: _time_min(t) if _time_min(t) is not None else 9999)
            s["time"], s["times"] = ts[0], ts
            multi += 1
    if multi:
        print(f"  Multi-show nights: {multi} row(s) carry more than one show time (early + late)")
    return deduped, time_collisions


def _time_min(t):
    """'9:30 PM' -> 570 minutes after midnight; None when it isn't a time."""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})\s*([AP])M\s*$", t or "", re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "P" else 0)
    return h * 60 + int(m.group(2))


def make_slug(show):
    """Deterministic permanent identity for a show.

    Reuses the existing dedupe normalization (_norm_key -> strip HTML/entities,
    dash-normalize, lowercase, collapse every non-alphanumeric run) so the slug
    is immune to markup/punctuation/whitespace variants, then joins the tokens
    with hyphens to form a URL-safe slug. Same show -> same slug on every run.
    """
    # A show edited on its page keeps the address it had before the edit:
    # apply_show_edits pins it here.
    pin = (show.get("slugPin") or "").strip()
    if pin:
        return pin
    date = (show.get("date", "") or "").strip()
    venue = _norm_key(show.get("venue", ""))
    title = _norm_key(clean_title(show.get("title", "")))
    raw = " ".join(p for p in (date, venue, title) if p)
    slug = re.sub(r"\s+", "-", raw).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug


# Show addresses never move when a venue edits a title (Nov 30 2026).
# Revolution Hall added an opener -- "Dogs In A Pile" became "Dogs In A Pile
# w/ Bodhi Mojo" -- the slug grew "-w-bodhi-mojo", and everything keyed to
# the old address (the giveaway, every "I'm going", photos, threads) lost
# its show. Nick: "ensure this doesn't happen again." An audit of the feed
# history (Sep 23 - Nov 30) found ~700 future shows that changed address:
# opener added/dropped, title reworded, date moved, venue renamed.
#
# Now a show that was in the last feed keeps its address (slugPin) AND its
# saved-show key (keyPin: venue|date|title, what hearts/saves are stored
# under) when it comes back changed, if exactly one vanished show matches:
#   1. same date + venue, title only added to or trimmed (word prefix)
#   2. same date + venue, title reworded but mostly the same words
#   3. same date + title, venue renamed
# A date move is NOT followed: in the history it was nearly always a weekly
# night (Music Mondays, open mics) whose next week looked like a reschedule.
# Both pins ride along in shows.json, so they carry forward build after
# build; make_slug, the page's makeSlug and favKey honor them. A show a
# moderator edited already has its own pin and is left alone.
SLUG_SEED = {
    # Renamed in the Nov 30 refresh before this guard existed: back to the
    # address and saved-show key they had that morning.
    "2027-01-09-revolution-hall-dogs-in-a-pile-w-bodhi-mojo": ("2027-01-09-revolution-hall-dogs-in-a-pile", None),
    "2026-12-02-the-get-down-1788-l-21-event": ("2026-12-02-the-get-down-1788-l", None),
    "2026-12-03-hawthorne-theatre-matt-hansen-the-orchid-tour-w-ben-kessler": ("2026-12-03-hawthorne-theatre-matt-hansen-the-orchid-tour", None),
    "2026-12-04-hawthorne-theatre-unkle-w-small-skies": ("2026-12-04-hawthorne-theatre-unkle", None),
    "2026-12-06-switchback-saloon-secret-show-shhh": ("2026-12-06-switchback-saloon-secret-show", None),
    "2026-12-18-kickstand-comedy-the-astrolo-show-winter-solstice": ("2026-12-18-kickstand-comedy-the-astrolo-show", None),
    # Same address, but its name lost a stray backslash (Jan 1 2027): hearts stay under the old name.
    "2027-01-02-switchback-saloon-mike-coykendall-janis-carper-and-nina-yates":
        ("2027-01-02-switchback-saloon-mike-coykendall-janis-carper-and-nina-yates", "Mike Coykendall\\, Janis Carper and Nina Yates"),
}
_STOP = set("the a an and w with feat ft featuring special guest guests presents present tour live at of in on for by tba support plus x".split())


def _title_words(show):
    return _norm_key(clean_title(show.get("title", ""))).split()


def _sig(words):
    return {w for w in words if w not in _STOP and len(w) > 1}


def fav_key(show):
    """The key hearts/saves are stored under (index.html favKey)."""
    if show.get("keyPin"):
        return show["keyPin"]
    return f"{show.get('venue', '')}|{show.get('date', '')}|{show.get('title', '')}"


def _same_show(x, p, rule):
    xw, pw = _title_words(x), _title_words(p)
    if not xw or not pw:
        return False
    sdv = x.get("date") == p.get("date") and _norm_key(x.get("venue", "")) == _norm_key(p.get("venue", ""))
    if rule == 1:
        return sdv and (xw[:len(pw)] == pw or pw[:len(xw)] == xw)
    if rule == 2:
        a, b = _sig(xw), _sig(pw)
        if not (sdv and a and b):
            return False
        t1, t2 = (x.get("time") or "").strip().lower(), (p.get("time") or "").strip().lower()
        if t1 and t2 and t1 != t2:
            return False
        return len(a & b) / min(len(a), len(b)) >= 0.6
    if rule == 3:
        return x.get("date") == p.get("date") and xw == pw
    if rule == 4:
        return _norm_key(x.get("venue", "")) == _norm_key(p.get("venue", "")) and xw == pw
    return False


def pin_renamed_slugs(shows, prev_feed, today=None):
    """Give a changed show the address and saved-show key it had in the
    previous feed. Returns the number of shows pinned. Only a show that
    hasn't happened yet can hand its address on: a weekly night whose date
    passed must not give last week's address (and its "I'm going" list) to
    next week's."""
    prev_feed = prev_feed or []
    if today is None:
        today = (datetime.datetime.utcnow() - datetime.timedelta(hours=8)).date().isoformat()
    slug_of = {}
    def sl(r):
        k = id(r)
        if k not in slug_of:
            slug_of[k] = make_slug(r)
        return slug_of[k]
    tw = {}
    def words(r):
        k = id(r)
        if k not in tw:
            tw[k] = tuple(_title_words(r))
        return tw[k]
    vn = lambda r: _norm_key(r.get("venue", ""))
    new_slugs = {sl(x) for x in shows}
    prev_slugs = {sl(p) for p in prev_feed}
    vanished = [p for p in prev_feed if sl(p) not in new_slugs and p.get("date", "") >= today]
    by_dv, by_vt, by_dt = {}, {}, {}
    for p in vanished:
        by_dv.setdefault((p.get("date", ""), vn(p)), []).append(p)
        by_vt.setdefault((vn(p), words(p)), []).append(p)
        by_dt.setdefault((p.get("date", ""), words(p)), []).append(p)
    count_vt_new, count_vt_prev = {}, {}
    for r in shows:
        count_vt_new[(vn(r), words(r))] = count_vt_new.get((vn(r), words(r)), 0) + 1
    for r in prev_feed:
        count_vt_prev[(vn(r), words(r))] = count_vt_prev.get((vn(r), words(r)), 0) + 1
    taken = {sl(x) for x in shows if x.get("slugPin")}
    pinned = 0

    def pin(x, slug, key):
        nonlocal pinned
        if slug in taken or (slug in new_slugs and slug != sl(x)):
            return False
        old = sl(x)
        x["slugPin"] = slug
        if key:
            x.setdefault("keyPin", key)
        slug_of[id(x)] = slug
        taken.add(slug)
        pinned += 1
        print(f"  Address kept: {old} -> {slug}")
        return True

    loose = []
    for x in shows:
        if (x.get("slugPin") or "").strip():
            continue
        seed = SLUG_SEED.get(sl(x))
        if seed:
            slug, title = seed
            key = f"{x.get('venue', '')}|{x.get('date', '')}|{title}" if title else None
            pin(x, slug, key)
            continue
        if sl(x) in prev_slugs:
            continue  # same address as before
        loose.append(x)

    def cands(x, rule):
        if rule in (1, 2):
            return by_dv.get((x.get("date", ""), vn(x)), [])
        if rule == 3:
            return by_dt.get((x.get("date", ""), words(x)), [])
        return by_vt.get((vn(x), words(x)), [])

    used = set()
    for rule in (1, 2, 3):
        # p -> the loose new shows that fit it, so the match is one-to-one
        fits = {}
        for x in loose:
            if x.get("slugPin"):
                continue
            for p in cands(x, rule):
                if id(p) not in used and _same_show(x, p, rule):
                    fits.setdefault(id(p), []).append(x)
        for x in loose:
            if x.get("slugPin"):
                continue
            hits = [p for p in cands(x, rule) if id(p) not in used and x in fits.get(id(p), [])]
            if len(hits) != 1 or len(fits[id(hits[0])]) != 1:
                continue
            p = hits[0]
            if rule == 4:  # a date move: the title must be unique at that venue
                k = (vn(x), words(x))
                if count_vt_new.get(k) != 1 or count_vt_prev.get(k) != 1:
                    continue
                try:
                    gap = abs((datetime.date.fromisoformat(x.get("date", "")) - datetime.date.fromisoformat(p.get("date", ""))).days)
                except ValueError:
                    continue
                if gap > 60:
                    continue
            if pin(x, sl(p), fav_key(p)):
                used.add(id(p))
    return pinned

def _snapshot(show, slug):
    rec = {f: show.get(f, "") for f in _ARCHIVE_FIELDS}
    rec["title"] = clean_title(show.get("title", ""))
    rec["slug"] = slug
    if show.get("slugPin"):
        rec["slugPin"] = slug     # edited on its page: the page finds it by this
    return rec


def archive_past_shows(past_shows, generated_iso):
    """Merge past shows into archive.json. Add-only; never remove/overwrite.

    Dedupe is on the stable slug. If two GENUINELY DISTINCT past shows collide
    on slug (same date+venue+title) but differ by time, a disambiguator is
    appended so they don't silently merge. Returns (added, collisions)."""
    data = {"generated": generated_iso, "source": _ARCHIVE_SOURCE, "shows": []}
    if os.path.exists(ARCHIVE):
        try:
            existing = json.load(open(ARCHIVE))
            if isinstance(existing, dict) and isinstance(existing.get("shows"), list):
                data = existing
        except Exception as e:
            print(f"archive.json unreadable, starting fresh: {e}")
            data = {"generated": generated_iso, "source": _ARCHIVE_SOURCE, "shows": []}

    by_slug = {}
    for rec in data.get("shows", []):
        if rec.get("slug"):
            by_slug[rec["slug"]] = rec

    added = 0
    collisions = []
    for s in past_shows:
        if not (s.get("title") and s.get("date")):
            continue
        base = make_slug(s)
        if not base:
            continue
        slug = base
        existing = by_slug.get(slug)
        if existing is not None:
            # Already archived. Only disambiguate if this is a genuinely
            # different show (same date/venue/title, different non-empty time).
            t_new = (s.get("time", "") or "").strip()
            t_old = (existing.get("time", "") or "").strip()
            if t_new and t_old and t_new != t_old:
                n = 2
                cand = f"{base}-{n}"
                while cand in by_slug and not (
                    by_slug[cand].get("time", "").strip() == t_new):
                    n += 1
                    cand = f"{base}-{n}"
                if cand in by_slug:
                    continue  # this exact time already archived under disambig slug
                slug = cand
                collisions.append((base, slug, t_old, t_new))
            else:
                continue  # true duplicate of an already-archived show -> skip
        rec = _snapshot(s, slug)
        by_slug[slug] = rec
        data["shows"].append(rec)
        added += 1

    data["generated"] = generated_iso
    data["source"] = _ARCHIVE_SOURCE
    data["shows"].sort(key=lambda r: (r.get("date", ""), r.get("venue", ""),
                                      r.get("title", ""), r.get("slug", "")))
    with open(ARCHIVE, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Archive: +{added} new past show(s), {len(data['shows'])} total in archive.json")
    if collisions:
        print(f"Archive: {len(collisions)} slug collision(s) disambiguated:")
        for base, slug, t_old, t_new in collisions:
            print(f"  COLLIDE base={base!r} -> {slug!r} (times {t_old!r} vs {t_new!r})")
    return added, collisions


_TIME_RE = re.compile(r"^\d{1,2}:\d{2} [AP]M$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_JUNK_TITLES = {"buy tickets", "tickets", "menu"}


def validate(shows):
    # Loudly report data-quality issues; never crash the build on a soft issue.
    import datetime as _dt
    from collections import Counter as _C, defaultdict as _dd
    issues = []
    today = _dt.date.today()
    max_future = today + _dt.timedelta(days=730)  # ~2 years out
    _pac = _dt.timezone(_dt.timedelta(hours=-8))
    today_pacific = _dt.datetime.now(_pac).date()
    for s in shows:
        t = (s.get("title") or "").strip()
        v = s.get("venue", "")
        d = s.get("date", "")
        tm = s.get("time", "")
        if not t:
            issues.append(f"empty title @ {v} {d}")
        else:
            if "<" in t or t.lower() in _JUNK_TITLES:
                issues.append(f"junk title {t!r} @ {v} {d}")
            if len(t) > 120:
                issues.append(f"title too long ({len(t)} chars) @ {v} {d}: {t[:40]!r}")
        if not _DATE_RE.match(d):
            issues.append(f"bad date {d!r} @ {v} {t[:40]!r}")
        else:
            try:
                dd = _dt.date.fromisoformat(d)
                if dd.year <= 1970:
                    issues.append(f"epoch/1970 date {d!r} @ {v} {t[:40]!r}")
                elif dd > max_future:
                    issues.append(f"date >2yr out {d!r} @ {v} {t[:40]!r}")
                elif dd < today_pacific:
                    issues.append(f"past-dated show leaked {d!r} @ {v} {t[:40]!r}")
            except ValueError:
                issues.append(f"unparseable date {d!r} @ {v} {t[:40]!r}")
        if tm != "" and not _TIME_RE.match(tm):
            issues.append(f"bad time {tm!r} @ {v} {d} {t[:40]!r}")
    # exact dups + cross-venue collisions
    keys = [(_norm_title(s.get("title","")), s.get("venue",""), s.get("date","")) for s in shows]
    dups = sum(1 for c in _C(keys).values() if c > 1)
    g = _dd(set)
    for s in shows:
        g[(s.get("date",""), _norm_title(s.get("title","")))].add(s.get("venue",""))
    collisions = sum(1 for vs in g.values() if len(vs) > 1)
    if dups:
        issues.append(f"{dups} exact duplicate(s)")
    if collisions:
        issues.append(f"{collisions} cross-venue title/date collision(s)")
    if issues:
        print(f"VALIDATION: {len(shows)} shows, {len(issues)} ISSUE(S):")
        for i in issues:
            print(f"  WARN: {i}")
    else:
        print(f"VALIDATION: {len(shows)} shows OK, 0 issues")
    return issues



# --- Layer 1: build-side hard-fail guardrails ---------------------------------
# A build that produces catastrophically less data than the last good one is a
# failure, not a result. These checks run BEFORE shows.json is written, so a bad
# build leaves the last good feed in place and fails the run RED instead of
# quietly publishing a gutted feed. Thresholds are calibrated against observed
# healthy runs (see BUILDLOG); they are deliberately loose enough that normal
# variation never trips them.
MIN_TOTAL_SHOWS = 600      # ~48% of the healthy 1239; lowest healthy run observed was 1070
MAX_NEW_ZERO_VENUES = 3    # historical newly-zero-per-run: 0,0,0,0,0,1,2,4


# Junk that has actually reached the live feed. Each pattern is a thing that
# was seen in production, not a guess about what might go wrong.
_TITLE_JUNK = (
    ("end event",           "HTML comment leaked into title"),      # Roseland, Sep 2026
    ("sub header",          "HTML comment leaked into title"),
    ("image container",     "HTML comment leaked into title"),
    ("more info",           "link label leaked into title"),
)
_TITLE_MAX = 140

# Listing pages verified (captured HTML, Sep 2026) to carry NO show time in
# any format. The time exists only on each event's detail page, so getting
# it means one extra fetch per show -- a runtime decision, not a parser bug.
# Listed here so the 0%-time check does not keep reporting them as broken.
_NO_LISTING_TIME = {
    "NOVA PDX",              # novapdxevents.com/event-calendar: same shape
    # musicmillennium.com/InStore, captured through the headless tier (a plain
    # fetch returns a challenge page). No time in any format. The only "Show:"
    # strings on the page are carousel config -- "Show: 6," and "Show: 3," --
    # i.e. slides per view, not a door time. In-store performances are also
    # the one case where a missing time matters least: they happen during
    # shop hours.
    "Music Millennium",
    # kentonclub.com: a plain-text Squarespace list, date line + band names,
    # no time on any entry. "Open Everyday Noon to 2AM" is the only clock on
    # the page.
    "Kenton Club",
    # spareroomrestaurantandlounge.com: hand-written monthly <li> list, no
    # times on the live-music entries (one karaoke line says "7pm").
    "Spare Room",
}


def check_shape(shows):
    """Warn about rows that are VALID but WRONG. Never fatal.

    Every guard before this one counts things: total shows, venues at zero,
    venues that spiked. None of them can see a bad row, because a bad row is
    still a row. 30 of 41 Roseland titles shipped as "CupcakKe (w/ Father
    Fannie with Father Fannie end event sub header)" and 0 of 41 had a show
    time, for weeks, and every count-based check called the build healthy.
    The feed had no way to know it was embarrassing itself.

    This looks at what the rows SAY. It reports, it does not block: a junk
    title is worse than a clean one but still better than no feed, and a
    blocked feed goes stale (see the festival incident in guard_build)."""
    from collections import defaultdict
    problems = []

    # 1. Titles carrying markup leakage, doubled support acts, or absurd length.
    by_venue = defaultdict(list)
    for sh in shows:
        t = (sh.get("title") or "").strip()
        v = sh.get("venue") or "?"
        low = t.lower()
        why = None
        if not t:
            why = "empty title"
        else:
            for needle, label in _TITLE_JUNK:
                if needle in low:
                    why = label
                    break
            if not why and low.count(" with ") >= 2:
                why = "support act listed twice"
            if not why and len(t) > _TITLE_MAX:
                why = f"title over {_TITLE_MAX} chars"
        if why:
            by_venue[v].append((why, t))
    for v, hits in sorted(by_venue.items(), key=lambda kv: -len(kv[1])):
        why, sample = hits[0]
        problems.append(f"{v}: {len(hits)} bad title(s) -- {why} -- e.g. {sample[:70]!r}")

    # 2. Venues where NO show has a time. One missing time is normal; a venue
    #    at 0% is either a parser missing data the page carries (Dante's:
    #    the block was the name wrapper, time sat one level up) or a listing
    #    page that never carries a time at all (NOVA PDX: title +
    #    flyer + link, nothing else -- the time is on each detail page). The
    #    check cannot tell those apart, so it says so rather than blaming the
    #    parser. Sources known to publish no time on the listing are named in
    #    _NO_LISTING_TIME so they stop appearing here.
    per_venue = defaultdict(lambda: [0, 0])
    for sh in shows:
        c = per_venue[sh.get("venue") or "?"]
        c[0] += 1
        if (sh.get("time") or "").strip():
            c[1] += 1
    for v, (n, timed) in sorted(per_venue.items()):
        if n >= 5 and timed == 0 and v not in _NO_LISTING_TIME:
            problems.append(f"{v}: 0 of {n} shows have a time -- either the parser misses it "
                            f"or the listing page never carries one; capture the page to tell")

    if problems:
        print(f"SHAPE WARNING: {len(problems)} issue(s) in rows that are valid but wrong:")
        for pr in problems:
            print(f"  SHAPE: {pr}")
        print("  ^ not fatal; the feed still ships. These are parser bugs the "
              "count-based guards cannot see.")
    return problems


def guard_build(new_shows, out_path):
    """Return a list of fatal problems with the freshly built feed. Empty = OK."""
    from collections import Counter as _C
    fatal = []
    total = len(new_shows)
    if total < MIN_TOTAL_SHOWS:
        fatal.append(f"total upcoming shows {total} < floor {MIN_TOTAL_SHOWS}")

    prev = []
    if os.path.exists(out_path):
        try:
            prev = json.load(open(out_path)).get("shows", [])
        except Exception as e:
            print(f"  guard: previous shows.json unreadable ({e}); skipping zero-drop check")
            prev = None
    if prev:
        old_c = _C(s.get("venue", "") for s in prev)
        new_c = _C(s.get("venue", "") for s in new_shows)
        newly_zero = sorted(v for v in old_c if v and old_c[v] > 0 and new_c.get(v, 0) == 0)

        # A venue at zero because its dates moved into the past has not
        # "dropped" -- time passed, which is the one thing this feed does every
        # day. Only a venue that still had UPCOMING shows in the last build and
        # has none now is evidence of something breaking.
        #
        # Without this split the guard fails whenever a multi-venue festival
        # ends: St. Johns Music Fest ran 2026-09-11..12 across four hand-added
        # venues (Beer Porch Food Carts, Fixin' To, Lombard House, St Johns
        # Square), all four went to zero on the same build, and the nightly
        # refresh failed for two days over a completely expected event. A
        # blocked feed is not a safe default -- it went stale, and stale
        # attendance rows kept showing finished shows as upcoming on profiles.
        _pac_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=-8))).date().isoformat()
        prev_upcoming = _C(s.get("venue", "") for s in prev
                           if (s.get("date") or "") >= _pac_today)
        expired = [v for v in newly_zero if prev_upcoming.get(v, 0) == 0]
        vanished = [v for v in newly_zero if prev_upcoming.get(v, 0) > 0]
        if expired:
            print(f"  guard: {len(expired)} venue(s) aged out (all dates now past, not counted): "
                  f"{', '.join(expired)}")
        # MAX_NEW_ZERO_VENUES is the largest count still ALLOWED, so the build
        # fails only when strictly more than that many venues go to zero.
        if len(vanished) > MAX_NEW_ZERO_VENUES:
            fatal.append(
                f"{len(vanished)} venues with UPCOMING shows dropped to zero in one build "
                f"(limit {MAX_NEW_ZERO_VENUES}): {', '.join(vanished)}")
        elif vanished:
            print(f"  guard: {len(vanished)} venue(s) newly zero (under limit): {', '.join(vanished)}")
    return fatal


_SUBMISSIONS_RPC = "/rest/v1/rpc/approved_submissions"


def _supabase_public_config():
    """(url, anon_key) from auth.js -- the one place they are written down.
    Both are public by design (they ship to every browser)."""
    try:
        src = open(os.path.join(HERE, "auth.js")).read()
        url = re.search(r'SUPABASE_URL\s*=\s*"([^"]+)"', src).group(1)
        key = re.search(r'SUPABASE_ANON_KEY\s*=\s*"([^"]+)"', src).group(1)
        return url, key
    except Exception:
        return None, None


def fetch_approved_submissions():
    """Approved rows from the submissions line, in the feed's 8-field shape.

    Served by a public SECURITY DEFINER RPC (supabase/schema-submissions.sql)
    that exposes nothing private -- no email, no notes, no reviewer -- so the
    build pulls it with the anon key and needs no secret in CI. A failure here
    is a WARN, never fatal: the feed is the scrape plus whatever submissions
    could be read, and a Supabase blip must not block the nightly build."""
    url, key = _supabase_public_config()
    if not url or not key:
        print("  WARN: submissions: could not read Supabase config from auth.js; skipping")
        return []
    try:
        import urllib.request
        req = urllib.request.Request(
            url + _SUBMISSIONS_RPC, data=b"{}", method="POST",
            headers={"apikey": key, "Authorization": "Bearer " + key,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.load(r)
    except Exception as e:
        print(f"  WARN: submissions: fetch failed: {type(e).__name__}: {e}; skipping")
        return []
    out = []
    for r in rows or []:
        if not (r.get("title") and r.get("venue") and r.get("date")):
            continue
        out.append({"title": r["title"], "venue": r["venue"],
                    "neighborhood": r.get("neighborhood") or "",
                    "address": r.get("address") or "",
                    "date": r["date"], "time": r.get("time") or "",
                    "venueUrl": r.get("venueUrl") or "", "imageUrl": "",
                    "age": r.get("age") or "", "_submitted": True})
    print(f"  submissions: {len(out)} approved show(s) merged from the submissions line")
    return out


def _venue_key(v):
    """Venue name for matching only: _norm_key without a leading "the"."""
    k = _norm_key(v)
    return k[4:] if k.startswith("the ") else k


# Titles an artist or venue asked us to use instead of what the source says
# (Sep 22 2026, Nick). Keyed by (venue, title as the source writes it) --
# matched loosely, like the submission fold -- so a recurring night keeps
# its real name every time it comes back.
TITLE_RENAMES = {
    ("Starday Tavern", "James T & Friends"): "James T's Treasure Chest",   # monthly, 3rd Tuesday; James T's own name for it
    ("Starday Tavern", "JAMES T AND FRIENDS"): "James T's Treasure Chest",   # the calendar's second entry for the same night (Dec 31 2026)
    # Oct 28 2026: one night only, so keyed by date too (a third item). The
    # venue calendar says just "Ezra Meredith"; the band's poster bills it this way.
    ("Switchback Saloon", "Ezra Meredith", "2026-11-07"):
        "Ezra Meredith w/ Morgan Geer (Drunken Prayer)",
    # Dec 14 2026: Jamie Gould (corrections@) -- both bands release records
    # that night; Dante's/TicketWeb lineup adds Proleterror and Scontro.
    ("Dante's", "ALL OUT \u2013 ALBUM RELEASE with Not Here (Album Release),", "2027-01-22"):
        "ALL OUT & NOT HERE \u2013 Double Album Release with Proleterror & Scontro",
    # Dec 31 2026 (sorting check): one show listed twice under two spellings.
    ("Aladdin Theater", "Rising Appalachia", "2027-03-20"): "Rising Appalachia - Trade My Troubles Tour (Early Show)",   # the 9:30 is its own row
    # Jan 2 2027 (sorting check): a dash and a degree sign that came through as question marks.
    ("Boettcher Concert Hall", "The Lord of the Rings: The Return of the King ??? In Concert"): "The Lord of the Rings: The Return of the King \u2013 In Concert",
    ("Exchange LA", "Miss Bashful 360??"): "Miss Bashful 360\u00b0",
    ("El Corazon", "Aesthertic Perfection - Ages 21+", "2027-04-12"): "Aesthetic Perfection",   # Ticketmaster's typo
}


# Acts a poster bills that the venue's listing leaves out (Dec 19 2026,
# Nick). Keyed (venue, title as the source writes it, date). The title --
# and so the show's link -- stays as is; the names go in the row's
# "actsAdd" and the site adds them to the bill.
ACT_ADDS = {
    # Polaris Hall's poster: "Band of Comerados with special guests Alder
    # Street & Moon Balloon"; Etix lists only the headliner.
    ("Polaris Hall", "Grass with Class featuring Band of Comerados", "2026-12-19"):
        ["Alder Street", "Moon Balloon"],
}


def apply_act_adds(shows):
    want = {(_venue_key(k[0]), _norm_key(k[1]), k[2]): v for k, v in ACT_ADDS.items()}
    n = 0
    for r in shows:
        adds = want.get((_venue_key(r.get("venue")), _norm_key(r.get("title")), r.get("date")))
        if adds:
            r["actsAdd"] = list(adds)
            n += 1
    if n:
        print(f"  Act adds: {n} row(s) from ACT_ADDS")
    return n


def apply_title_renames(shows):
    """Rename rows listed in TITLE_RENAMES. Returns how many changed."""
    # A key is (venue, title) for a recurring name, or (venue, title, date)
    # for one show; the dated key wins.
    want = {(_venue_key(k[0]), _norm_key(k[1])) + tuple(k[2:]): new for k, new in TITLE_RENAMES.items()}
    n = 0
    for r in shows:
        base = (_venue_key(r.get("venue")), _norm_key(r.get("title")))
        new = want.get(base + (r.get("date"),)) or want.get(base)
        if new and r.get("title") != new:
            r["title"] = new
            n += 1
    if n:
        print(f"  Title renames: {n} row(s) renamed from TITLE_RENAMES")
    return n


def fold_submissions(shows, subs, venue_info=None):
    """Join approved submissions to the feed without making duplicates (Sep 22
    2026: "James T's Treasure Chest" @ "The Starday Tavern" was the same night
    as our "James T & Friends" @ Starday Tavern, 6 PM).

    1. The venue is matched loosely (case, punctuation, a leading "The") to a
       venue we know -- VENUE_INFO or the feed -- and takes our name,
       neighborhood and address.
    2. A submission at the same venue on the same date as a listing we
       already have -- times within 60 minutes, or no time on one side and a
       shared word in the titles -- is folded into that listing: ours keeps
       its title (and so its link, hearts and I'm-going marks), and only fills
       blanks from the submission (link, age, time).
    Anything else is added as its own show. Returns the new list."""
    if venue_info is None:
        venue_info = {}
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("sv", os.path.join(HERE, "scrape_venues.py"))
            sv = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sv)
            venue_info = dict(sv.VENUE_INFO)
        except Exception as e:
            print(f"  WARN: submissions: VENUE_INFO unreadable ({type(e).__name__}); venue matching uses the feed only")
    known = {}
    for name, info in venue_info.items():
        nb, addr = (info if isinstance(info, (tuple, list)) else (info.get("neighborhood", ""), info.get("address", "")))[:2]
        known.setdefault(_venue_key(name), (name, nb or "", addr or ""))
    for r in shows:
        v = r.get("venue") or ""
        if v:
            known.setdefault(_venue_key(v), (v, r.get("neighborhood") or "", r.get("address") or ""))

    def words(t):
        return {w for w in _norm_key(t).split() if len(w) >= 3 and w not in ("the", "and", "with", "friends", "presents", "live")}

    out, folded, renamed = list(shows), 0, 0
    for sub in subs:
        k = _venue_key(sub.get("venue"))
        if k in known:
            name, nb, addr = known[k]
            if name != sub.get("venue"):
                renamed += 1
            sub["venue"] = name
            if nb: sub["neighborhood"] = nb
            if addr: sub["address"] = addr
        match = None
        for r in shows:
            if r.get("_submitted") or r.get("date") != sub.get("date") or _venue_key(r.get("venue")) != _venue_key(sub.get("venue")):
                continue
            a, b = _time_min(r.get("time") or ""), _time_min(sub.get("time") or "")
            if a is not None and b is not None:
                if abs(a - b) <= 60:
                    match = r; break
            elif words(r.get("title")) & words(sub.get("title")):
                match = r; break
        if match is not None:
            for f in ("venueUrl", "age", "time"):
                if not (match.get(f) or "").strip() and (sub.get(f) or "").strip():
                    match[f] = sub[f]
            folded += 1
            print(f"  Submission folded into existing show: {sub.get('title')!r} -> {match.get('title')!r} ({match.get('venue')}, {match.get('date')})")
        else:
            out.append(sub)
    if subs:
        print(f"  submissions: {len(subs) - folded} added, {folded} folded into existing listings, {renamed} venue name(s) matched to ours")
    return out


def _venue_directory(shows):
    """Sorted list of {name, neighborhood, address}: VENUE_INFO from the
    scraper plus any venue present in the feed but not in VENUE_INFO."""
    seen = {}
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("sv", os.path.join(HERE, "scrape_venues.py"))
        sv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sv)
        for name, (nb, addr) in sv.VENUE_INFO.items():
            seen[name] = {"name": name, "neighborhood": nb or "", "address": addr or ""}
    except Exception as e:
        print(f"  WARN: venue directory: could not read VENUE_INFO ({type(e).__name__}); using feed venues only")
    for sh in shows:
        v = sh.get("venue") or ""
        if v and v not in seen:
            seen[v] = {"name": v, "neighborhood": sh.get("neighborhood") or "",
                       "address": sh.get("address") or ""}
    return sorted(seen.values(), key=lambda d: d["name"].lower())


# ---------------------------------------------------------------------------
# Ticketmaster Discovery API: enrichment and gap-fill.
#
# Explored 2026-09-15: Portland / OR / music / next 90 days is 487 events at
# 21 venues in three calls (quota 5,000 a day). Every event carries a start
# time, a poster, and a ticket URL -- and for TicketWeb venues that URL is
# ticketweb.com's, the one that becomes the affiliate link. The structured
# age field is empty, but 180 of 487 state the age in pleaseNote, which
# _age_in_text reads conservatively like everywhere else.
#
# Two jobs, in this order:
#   1. ENRICH: match each TM event to a feed row by date + venue + title-word
#      overlap, and fill only what is blank -- time, poster, age, ticketUrl.
#      The scraper's own values win; TM backfills.
#   2. ADD: a TM event at a venue the site already covers, with no matching
#      row, is a show the scraper missed. Crystal Ballroom had 11 in the feed
#      and 39 on TM the day this was explored. Added rows are marked
#      _tm=True (stripped before publish) and go through the same dedupe.
# Events at venues the site does not cover are counted and named, not added.
#
# Key: TM_API_KEY in the environment (a GitHub secret in CI). Without it the
# pass is skipped with a note; a failed fetch is a WARN. Never fatal.
# ---------------------------------------------------------------------------
TM_VENUE_MAP = {
    # From the Sep 22 2026 build's "venues not covered" list.
    "Tower Theatre - OR": "Tower Theatre",          # Bend
    "Midtown": "Midtown Music Hall",                 # Bend (Midtown Ballroom renamed)
    "Wow Hall": "WOW Hall",
    "McMenamins Historic Edgefield Manor": "McMenamins Edgefield",
    # Ridgefield WA, a half-hour up I-5 -- in range since the pull went to a
    # radius rather than city=Portland/OR (Sep 2026).
    "Ilani Cowlitz Ballroom": "ilani",
    "Cowlitz Ballroom at Ilani Casino Resort": "ilani",
    "ilani Casino Resort": "ilani",
    "Rock & Brews at ilani": "ilani",
    "Helium Comedy Club - Portland": "Helium Comedy Club",
    "ALBERTA ROSE": "Alberta Rose Theatre",
    "Revolution Hall - Portland": "Revolution Hall",
    "McMenamins Crystal Ballroom": "Crystal Ballroom",
    "McMenamins Mission Theater": "Mission Theater",
    "The Den - Portland": "The Den",   # 116 SE Yamhill -- NOT Al's Den (McMenamins, SW 12th). Was wrong until 2026-09-16.
    "The Get Down Music Venue": "The Get Down",
}
# Names that are add-ons to a show, not shows: never added as rows, and not
# used to enrich (their pleaseNote is about the package, not the gig).
# Dec 28 2026 audit: Cascades' "2027 PREMIUM SEASON TICKETS WAITLIST" came in
# as a show -- premium seating, season tickets, lawn passes, waitlists too.
_TM_ADDON = re.compile(r"\b(VIP|Platinum|Package|Parking|Meet\s*&\s*Greet|Upgrade|Pre-?Show|Soundcheck|"
                       r"Premium\s+Seat\w*|Season\s+Tickets?|Lawn\s+Pass\w*|Wait\s?list)\b", re.I)
_TM_STOP = {"the", "and", "w", "with", "tour", "live", "of", "a", "at", "in", "presents", "an", "evening", "night"}


def _tm_words(title):
    return set(re.findall(r"[a-z0-9]+", (title or "").lower())) - _TM_STOP


_NYE_LEAD = re.compile(r"(?i)^\W*(?:new\s+year['\u2019]?s['\u2019]?\s+eve|nye)(?:\s+20\d\d)?(?:\s+party)?\s*(?::|\bw/|\bwith\b|\bfeaturing\b|\bfeat\.?|\s[-\u2013\u2014]\s)\s*")


def _tm_headliner(title):
    """The act, as a word set: the title up to the first support/suffix
    marker (":" / "w/" / "with" / "(" / " - " / " – " / " — "). "Beck: Ride Lonesome Tour"
    and "Beck" agree; "Oregon Symphony presents Holst" and "Gregory Alan
    Isakov with the Oregon Symphony" do not."""
    # Dec 21 2026: "New Year's Eve with Yak Attack" and "New Year's Eve with the
    # Soul Stew DJ's" are two bills, not one act called New Year's Eve.
    title = _NYE_LEAD.sub("", title or "") or title
    title = re.sub(r"(?i)(?<=\w)\s+20\d\d\s+tour\s*$", "", title or "")   # "Sarah Julia 2027 Tour" = "Sarah Julia" (Jan 1 2027)
    head = re.split(r"\s*[:(]|\s+(?:w/|with|feat\.?|featuring)\s+|\s+[-\u2013\u2014]\s+", title or "", maxsplit=1)[0]
    return frozenset(_tm_words(head))


def _tm_slot(title):
    """'early' / 'late' when the title names the slot, else ''."""
    t = (title or "").lower()
    return "late" if "late show" in t else ("early" if "early show" in t else "")


def _tm_price(ev):
    """Ticketmaster's priceRanges -> "$35–65" or "$35" (standard type first;
    Sep 20 2026). Empty when the API gives none."""
    prs = ev.get("priceRanges") or []
    if not prs:
        return ""
    pr = next((p for p in prs if (p.get("type") or "").lower() == "standard"), prs[0])
    lo, hi = pr.get("min"), pr.get("max")
    if lo is None:
        return ""
    f = lambda x: str(int(round(float(x))))          # fees are baked in; whole dollars read as a price
    return f"${f(lo)}" if hi in (None, lo) or f(hi) == f(lo) else f"${f(lo)}\u2013{f(hi)}"


def _tm_acts(ev):
    """Ticketmaster's own act records for an event (Dec 11 2026, verified
    acts on band pages): [{n, id, g, img, web}], music attractions only."""
    out = []
    for a in ((ev.get("_embedded") or {}).get("attractions") or []):
        name = (a.get("name") or "").strip()
        if not name:
            continue
        cl = (a.get("classifications") or [{}])[0] or {}
        seg = ((cl.get("segment") or {}).get("name") or "").lower()
        if seg and seg != "music":
            continue
        g = ((cl.get("genre") or {}).get("name") or "").strip()
        if g.lower() in ("undefined", "other", "miscellaneous"):
            g = ""
        imgs = [i for i in (a.get("images") or []) if i.get("ratio") == "16_9" and (i.get("width") or 0) >= 1000]
        img = (sorted(imgs, key=lambda i: i.get("width") or 0)[0].get("url") or "") if imgs else ""
        links = a.get("externalLinks") or {}
        web = (((links.get("homepage") or [{}])[0]) or {}).get("url") or ""
        rec = {"n": name, "id": a.get("id") or ""}
        if g: rec["g"] = g
        if img: rec["img"] = img
        if web.startswith("http"): rec["web"] = web
        out.append(rec)
    return out


def _tm_normalize(ev, venue_info):
    """One Discovery API event -> feed-shaped dict, or None if it is an add-on
    or at a venue the site does not know."""
    name = ev.get("name") or ""
    if _TM_ADDON.search(name):
        return None
    vraw = ((ev.get("_embedded") or {}).get("venues") or [{}])[0].get("name") or ""
    venue = TM_VENUE_MAP.get(vraw, vraw)
    if venue not in venue_info:
        return {"_uncovered": vraw}
    st = (ev.get("dates") or {}).get("start") or {}
    date = st.get("localDate") or ""
    tm = ""
    lt = st.get("localTime") or ""
    if lt and not st.get("timeTBA") and not st.get("noSpecificTime"):
        try:
            h, m = int(lt[:2]), int(lt[3:5])
            tm = f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"
        except Exception:
            tm = ""
    imgs = ev.get("images") or []
    # Prefer a wide poster at a sane size; TM ships six renditions per event.
    pick = ""
    for ratio in ("16_9", "3_2", "4_3"):
        c = sorted((i for i in imgs if i.get("ratio") == ratio and (i.get("width") or 0) >= 600),
                   key=lambda i: i.get("width") or 0)
        if c:
            pick = c[0].get("url") or ""
            break
    if not pick and imgs:
        pick = imgs[0].get("url") or ""
    note = " ".join(x for x in ((ev.get("pleaseNote") or ""), (ev.get("info") or "")) if x)
    nb, addr = venue_info[venue]
    cl = (ev.get("classifications") or [{}])[0] or {}
    tmk = {"_tmClass": ev.get("_ros_class") or "", "_tmSeg": ((cl.get("segment") or {}).get("name") or ""),
           "_tmGenre": ((cl.get("genre") or {}).get("name") or ""), "_tmSub": ((cl.get("subGenre") or {}).get("name") or "")}
    return {"title": name.strip(), "venue": venue, "neighborhood": nb, "address": addr,
            "date": date, "time": tm, "venueUrl": ev.get("url") or "",
            "ticketUrl": ev.get("url") or "", "imageUrl": pick,
            "price": _tm_price(ev),
            "age": _sv().__dict__["_age_in_text"](note) if note else "", "_tm": True,
            # Ticketmaster says what this is; the app's keyword sniff never
            # has to guess whether "Matt Rife: Stay Golden World Tour" is a
            # band (audit, 2026-09-17). Dec 14 2026: its classification, not
            # just which pull it came from -- a Film event in the comedy pull
            # ("ANNIE with Original Star Aileen Quinn") is a screening.
            "contentType": tm_content_type(tmk), **tmk,
            "actsV": _tm_acts(ev) if ev.get("_ros_class") != "comedy" else []}


# Rows the venue's own page got wrong and never fixed (Sep 19 2026). Each
# is (venue, date, first words of the title, lowercase). Matched rows are
# dropped before the archive so they leave the past too. Add a line, run the
# workflow; remove the line once the source has caught up.
DROP_SHOWS = [
    ("August Hall", "2027-06-01", "the pre-show speakeasy"),   # an add-on to Hazlett's concert, which has its own row
    ("The Guild Theatre", "2027-01-09", "la guns"),   # the same night as "L.A. Guns (w/ Red Voodoo)", 8 PM
    ("Keller Auditorium", "2026-09-19", "beck"),   # moved to Nov 10 2026; the evenue list kept the old date
]


# ===== NOT A SHOW (Sep 20 2026) ============================================
# One gate for every source: things venues put on their calendars that are
# not live music or comedy. A title that carries a music signal is kept even
# if it also hits a drop word ("Square Dancing with Calling Lessons from Bex
# Bee and Boondoggle String Band" stays; "Intermediate Two-Step Lessons"
# goes). Nick's rule: be discreet -- drop only the obviously non-show, keep
# anything borderline. Dropped titles are printed nightly so the list can be
# tuned from the Actions log.
_NOT_A_SHOW = re.compile(r"""(?ix)
    \b(trivia|pub\s+quiz|quiz\s+night|bingo|cribbage|board\s+games?\s+night)\b
  | \b(karaoke)\b | \b(private\s+(?:event|party)|buyout|venue\s+rental|sound\s+bath)\b
  | \b(watch\s+party|game\s+day|viewing\s+party)\b
  | \b(patriots|seahawks|blazers|timbers|thorns|ducks|beavers|49ers|nfl|nba|mlb|nhl|ufc|monday\s+night\s+football)\b
  | \b(vegan\s+market|farmers?\s+market|craft\s+(?:fair|market)|flea\s+market|swap\s+meet|clothing\s+swap|plant\s+swap|art\s+trail|art\s+walk|gallery\s+opening|maker'?s?\s+market|holiday\s+market|night\s+market)\b
  | \b(history\s*&\s*art\s+tour|art\s+tour|walking\s+tour|brewery\s+tour|history\s+tour|tour\s+of\s+the)\b
  | \b(workshop|seminar|lecture|book\s+talk|book\s+club|author\s+(?:talk|event)|science\s+on\s+tap|science\s+pub|history\s+pub|storytime|story\s+time|panel\s+discussion)\b
  | \b(throwdown|cook-?off|chili\s+(?:feed|cook)|hot\s+sauce|wing\s+(?:challenge|night|eating)|pancake\s+breakfast|potluck|crawfish\s+boil|pie\s+contest)\b
  | \b(yoga|pilates|meditation|run\s+club|bike\s+ride|fitness)\b
  | \b(movie\s+night|film\s+screening|screening\s+of|cinema\s+night|documentary)\b
  | \b(networking|mixer|job\s+fair|blood\s+drive|vaccine\s+clinic|town\s+hall|community\s+meeting)\b
  | ^\s*(?:beginner|intermediate|advanced|group)?\s*[\w\s'&-]{0,24}?\b(lessons?|classes?)\b
  | ^\W*closed\W*$|\b(?:closed|closing)\s+(?:for|on|early)\b|\bearly\s+closing\b|\bspecials\s+to[\s-]go\b|\brestaurant\s+specials\b
  | ^\W*(?:thanksgiving|christmas|xmas|new\s+years?'?s?|halloween|easter|memorial|labor|independence|mother'?s|father'?s)
      (?:\s+(?:day|eve))?\W*$
""")
_MUSIC_SIGNAL = re.compile(r"""(?ix)
    \b(band|live\s+music|music|musical|dj|djs|jam|open\s+mic|concert|orchestra|symphony|quartet|trio|quintet|ensemble|choir|chorus
      |acoustic|unplugged|songwriter|singer|sing[\s-]?along|shanty|karaoke\s+from\s+hell|live\s+band\s+karaoke|record\s+release|album\s+release|listening\s+party
      |comedy|comedian|stand[\s-]?up|improv|burlesque|drag\s+(?:show|brunch|night)|cabaret|showcase|tribute|tour\b|fest(?:ival)?|jazz|blues|bluegrass|punk|metal|hip[\s-]?hop|soul|funk|folk|rock)\b
""")


_TOUR_KIND = re.compile(r"(?i)\b(history\s*&\s*art\s+tour|art\s+tour|walking\s+tour|brewery\s+tour|history\s+tour|tour\s+of\s+the)\b")


# Beer festivals (Nick, Sep 22 2026): "we are excluding Oktoberfests unless
# there is an explicit band playing." A music word is NOT enough here (an
# "Oktoberfest Music Festival" with no act named still goes); an act has to
# be named after w/, with, feat., featuring, "music by", "live music from",
# or a colon ("Oktoberfest: The Polka Kings").
_BEER_FEST = re.compile(r"(?i)\b(?:ok|oc)toberfest|\bbrewfest|\bbeer\s*fest|\bcider\s*fest|\bhopfest|\bbrew\s*fest")
_NAMED_ACT = re.compile(r"(?i)(?:\bw/\s*|\bwith\s+|\bfeat\.?\s+|\bfeaturing\s+|\bft\.?\s+|\bmusic\s+(?:by|from)\s+|\bperformances?\s+by\s+|:\s+)(?!(?:food|beer|games|friends|family|kids)\b)[A-Z0-9\"'\u201c]")


# Team names (Dec 22 2026): a band can be called Supernatural Beavers or
# Ducks Ltd. A team word alone drops a row only with game context -- vs/@,
# a sports word, or the team's home ("New England Patriots", "Oregon State
# Beavers") -- otherwise it is a band name and the row stays.
_TEAM = re.compile(r"(?i)\b(patriots|seahawks|blazers|timbers|thorns|ducks|beavers|49ers)\b")
_SPORTS_CTX = re.compile(r"""(?ix)
    \b(vs\.?|v\.|versus|game|match|kick-?off|tip-?off|football|basketball|soccer|hockey|playoffs?|bowl|nfl|nba|mlb|nhl|ufc)\b|\s@\s
  | \b(new\s+england|seattle|portland|trail|oregon(?:\s+state)?|osu|uo|san\s+francisco|sf)\s+(patriots|seahawks|blazers|timbers|thorns|ducks|beavers|49ers)\b
""")


def is_not_a_show(title):
    t = (title or "").strip()
    if t and _BEER_FEST.search(t):
        return not _NAMED_ACT.search(t)
    if not t or not _NOT_A_SHOW.search(t):
        return False
    if _TEAM.search(t) and not _NOT_A_SHOW.search(_TEAM.sub(" ", t)) and not _SPORTS_CTX.search(t):
        return False
    # "tour" is a music word (a band on tour) unless the hit WAS a tour of a
    # building; then the word cannot rescue it.
    probe = _TOUR_KIND.sub(" ", t) if _TOUR_KIND.search(t) else t
    return not _MUSIC_SIGNAL.search(probe)


def drop_non_shows(shows):
    keep, dropped = [], []
    for r in shows:
        if is_not_a_show(r.get("title")):
            dropped.append(r)
        else:
            keep.append(r)
    if dropped:
        print(f"  Not shows: {len(dropped)} row(s) dropped")
        for r in dropped[:40]:
            print(f"      - {r.get('venue')}: {r.get('title')}")
    return keep


# ===== SHOW KINDS (Dec 14 2026) ============================================
# Nick: "keep training our tools to be able to identify band names and sort
# out non music and comedy, and be able to put comedy in its place
# accurately." The site's own title sniff (classifyType in index.html) still
# runs for every row this leaves blank; this pass writes contentType only
# where the build knows more than a title can say -- the room, Ticketmaster's
# classification, a comedian already known from either city's listings --
# and is measured by eval_kinds.py against hand-labelled rows from both cities
# (fixtures/seattle-labels.json, fixtures/portland-labels.json). It never
# changes a title (slugs are permanent) and never overrides a contentType a
# source or a moderator already set.
#
# The rules, strongest first:
#   1. Ticketmaster's classification (tm_content_type): Arts & Theatre/Comedy
#      -> comedy, Film or Sports -> not music. A Ticketmaster MUSIC event is
#      never filed as comedy by a word in its title.
#   2. Pins (KIND_PINS): "Karaoke From Hell" stays music (Nick, Sep 15 2026);
#      a band "followed by" a cabaret/burlesque set is music.
#   3. Comedy rooms (COMEDY_ROOMS): everything there is comedy.
#   4. Comedians: an act either city's listings already file as comedy
#      (Ticketmaster's comedy pull, a comedy room, a moderator) is comedy at
#      any room -- RAY LAU at the Crocodile, Will Burkart at the Aladdin.
#   5. The comedy sniff (the site's words plus podcast, live taping, roast,
#      sketch; "improv" and "podcast" not when the title is about music).
#   6. Drag: follows Nick's Nov 30 2026 audit pins ("Dungeons & Drag Queens",
#      "drag brunch", "drag • burlesque" -> not music): a drag night is not
#      music; with a comedy word (podcast, comedy, roast) it is comedy; a drag
#      tribute band or a drag act on a Ticketmaster music tour stays music.
#      Burlesque stays out of music. (Open question for Nick, Dec 14 2026:
#      whether drag nights belong in the Comedy bin instead.)
#   7. Not music: a themed dance party / club night / rave with no live act
#      named (the site's danceOnly rule, widened: decades, throwback, Y2K,
#      "Playing X, Y and more!", NYE parties); talks, book events, sound baths.
#      A named DJ or producer is music (Portland's rule: DJ is a music word).
COMEDY_ROOMS = {
    # Seattle
    "Laughs Comedy Club", "Comedy Underground", "Emerald City Comedy Club", "Here-After", "Unexpected Productions",
    "Jet City Improv", "Bremerton Comedy Club",
    # Austin (Dec 29 2026)
    "Cap City Comedy Club", "The Creek and the Cave", "Comedy Mothership", "The Velveeta Room", "The Hideout Theatre",
    "East Austin Comedy Club", "Sunset Strip Comedy Club", "ColdTowne Theater", "Fallout Theater", "Esther's Follies",
    "ComedySportz Austin", "The Green Room", "Don't Tell Comedy",
    # Portland
    "Helium Comedy Club", "Curious Comedy Theater", "Kickstand Comedy", "The Siren Theater", "Harvey's Comedy Club",
}
# Comedians to know before either city's Ticketmaster pull has seen them.
# Each line: a name as it heads a title, lowercase. (Every one was filed as
# music in a feed on Dec 14 2026.)
KNOWN_COMEDIANS = {
    "mohanad elshieky",   # Crocodile (Seattle), Revolution Hall (Portland)
    "luke kidgell",       # Washington Hall (Seattle), Polaris Hall (Portland)
    "edi patterson",      # Crocodile, "EDI PATTERSON: PLAYGIRL"
    # Dec 29 2026: comedy at a comedy club or by Ticketmaster in one city, music in another.
    "liza treyger", "sindhu vee", "whitney cummings", "updating", "david cross", "small town murder",
    "welcome to night vale",
}
# (title fragment, kind) -- a fragment of the lowercased title.
KIND_PINS = [
    ("karaoke from hell", "music"),       # Dante's: karaoke with a live band (Nick, Sep 15 2026)
    ("dancing with the stars", "other"),  # the TV dance tour; Ticketmaster files it under Music
    ("rent party", "music"),              # a swing band's name
    ("strictly hardly marty", "music"),   # Marty's monthly band night
    ("free week:", "music"),              # a January run of free shows: bands
    ("tolkien birthday", "other"),        # Kennedy School's book party
    ("laser spectacular", "other"),       # lasers to records, no band
    ("karaoke bar world tour", "music"),  # Angus & Julia Stone's tour name
    ("free! covers only", "other"),       # Mississippi Pizza: an open mic for other people's songs and poems
    ("song sharing circle", "other"),     # Mississippi Pizza: a sit-in-a-circle song session, no one on the bill
    ("beverage fest", "other"),           # Crystal Ballroom's alcohol-free drinks tasting
    ("music industry gathering", "other"),   # Artichoke Music: a meetup
    ("fatlesque fest", "other"),          # The Triple Door: burlesque festivals
    ("boylesque festival", "other"),
    ("jack grady ~", "comedy"),           # The Rabbit Box: "a comedy magician", says the room (Jan 1 2027)
    ("savior complex", "comedy"),         # Funhouse Lounge: a monthly late show at a comedy theater (Jan 1 2027)
    ("all trans & non-binary", "other"),  # Kremwerk's T4T: a drag night; the venue's own address says so
    ("acupuncture celebration", "other"), # Sahara Lounge: a clinic's party, no one on the bill
    # Jan 2 2027 sorting check, the first with the Bay Area, Denver, Los Angeles and Salt Lake City in it.
    ("mortified", "comedy"),              # people read their teenage diaries out loud; rooms in three cities type only the name
    ("stamptown", "comedy"),              # Zach Zucker's comedy show
    ("karlous miller", "comedy"),         # Bimbo's: a stand-up special's taping, Ticketmaster says music
    ("#imomsohard", "comedy"),            # two stand-ups, at a theater with no kind in its list
    ("colfax gong show", "comedy"),       # Lion's Lair (Denver), in Westword's list of places to see comedy
    ("funny little feeling", "music"),    # Alfie Jukes, a singer: the tour's name
    ("robert earl keen", "music"),        # "An Evening of Music and Storytelling"
    ("divas dance party", "music"),       # the Long Beach Symphony's pops concert
    ("just b kpop rave", "music"),        # JUST B, a K-pop group: the tour's name
    ("justb kpop rave", "music"),
    ("cass clayton band", "music"),
    ("road to memphis send-off", "music"),   # Buffalo Rose: the blues society's bands before the Memphis contest
    ("tribute petty party", "music"),     # Gaslamp Long Beach: a Tom Petty tribute band
    ("torcha:", "music"),                 # The Black Box: an album release night
    ("dj susan", "music"),                # Club Vinyl's headliners, touring producers
    ("dj sliink", "music"),
    ("gimme gimme disco", "other"),       # touring dance parties, no band
    ("earlybirds club", "other"),
    ("electric feels", "other"),
    ("heated dance party", "other"),
    ("house of heavy", "other"),
    ("the weeknd vs drake", "other"),
    ("paradise 54 free dance party", "other"),
    ("slayyyter party 4 u", "other"),
    ("el 7hara", "other"),                # El Rio's DJ parties
    ("mango! every 4th", "other"),
    ("motown on mondays", "other"),       # Madrone: a weekly DJ night, says the room
    ("madrone open decks", "other"),
    ("live model tuesday sketch", "other"),   # Madrone is an art bar: figure drawing, filed as sketch comedy
    ("big brain: beyond csi", "other"),   # a science talk
    ("thirst draft:", "other"),           # a writing night
    ("blind book art challenge", "other"),
    ("madrone artist grant", "other"),
    ("family night fast pass", "other"),  # Grizzly Rose: a line-skipping ticket
]
_TM_KIND_OTHER = {"film", "sports"}


def tm_content_type(r):
    """contentType from a Ticketmaster row's classification: 'comedy',
    'other' or ''. r carries _tmClass (which pull), _tmSeg, _tmGenre."""
    seg = (r.get("_tmSeg") or "").lower()
    genre = (r.get("_tmGenre") or "").lower()
    if seg in _TM_KIND_OTHER:
        return "other"                     # "ANNIE with Original Star Aileen Quinn" (Film/Comedy): a screening
    if seg == "music":
        return ""
    if genre == "comedy" or r.get("_tmClass") == "comedy":
        return "comedy"
    return ""


# The site's comedy words (classifyByKeyword) plus podcast / live taping.
_COMEDY_SNIFF = re.compile(r"(?i)\bcomedy\b|stand[\s-]?up|standup|\bimprov\b|\bsketch\b|\broast\b|\bfunny\b|\bcomedian|"
                           r"\bcomics?\b(?!\s*(?:book|con)\b)|\bparody\b|\bimprovised?\b(?!\s+(?:music|session|set|sound))|\btaping\b|\brecords\s+(?:a|his|her|their)\s+(?:\w+\s+)?special\b|\bjokes?\b|\blaugh|\bpodcast\b|\bwhose\s+(?:line|live)\b|\bpuppet up\b")
# The site's own comedy regex, to know when a Ticketmaster music event's
# title would be mis-filed by it ("... Laughing ...").
_APP_COMEDY = re.compile(r"(?i)\bcomedy\b|stand[\s-]?up|standup|\bimprov\b|\bsketch\b|\broast\b|comedy showcase|comedy night|"
                         r"comedy tour|\bfunny\b|\bcomedian|\bcomics?\b(?!\s*book)|\btaping\b|\bjokes?\b|\blaugh")
# "Improv" and "podcast" that are music: Creative Music Guild's improvised
# music, a music podcast's live show.
_MUSIC_CONTEXT = re.compile(r"(?i)\b(music|musical|musician|jazz|orchestra|ensemble|guild|band|concert|songs?|album|symphony|quartet|trio)\b")
_DRAG = re.compile(r"(?i)\bdrag\b(?!\s*(?:race\s+watch|racing|strip))")
_DRAG_NOT_SHOW = re.compile(r"(?i)\bdrag\s+(?:brunch|bingo|story\s*time)\b")
# "SIMS FUNDRAISER ft. Whereabouts, BOO85, The Swift Drag": the word is in a band's name on the bill, not the kind of night.
_DRAG_IN_BILL = re.compile(r"(?i)^((?!.*\bdrag\b.*\b(?:ft|feat|featuring)\b).*?)\b(?:ft\.?|feat\.?|featuring)\s+[^,]+,.*\bdrag\b(?!\s+(?:queens?|kings?|shows?|performers?|artists?|race))")
_DRAG_MUSIC = re.compile(r"(?i)\btribute\b|band\b|\bsings?\b|\bconcert\b|\bquartet\b|\btrio\b|\borchestra\b")   # "Drag in the New Year with ... Tradwife Stringband\"
_FOLLOWED_BY_SET = re.compile(r"(?i)^(.{2,60}?)\s+followed by\s+.*\b(cabaret|burlesque|drag|variety)\b")
# Themed dance nights: the site's danceOnly words widened by the Dec 14 2026
# eval. A live act named on the bill keeps the row (_LIVE_ACT).
_DANCE_NIGHT = re.compile(r"""(?ix)
    \bdance\s+(?:party|night)\b | \bclub\s+night\b | \bday\s+club\b | \brave\b(?!\s+(?:on|up)\b) | (?<!\()\bdisco\b(?!\s+(?:biscuits|inferno\s+band))
  | \bsilent\s+disco\b | \bdiscotheque\b | \bdj\s+night\b | \bemo\s+nite?\b | \bemo\s+night\b | \bglee\s+night\b
  | \bthrowbacks?\b | \by2k\b | \brecession\s+pop\b | \bbangers\b | \banthems\b | \bdance\s+the\s+decades\b | \bdecades\s+(?:dance|party|night)\b | \bmusic\s+video\s+party\b
  | \b(?:20[012]\d|(?:19)?[89]0s?)\s*(?:-|–|to)\s*(?:20[012]\d|0s)\b.*\b(?:pop|edm|hip-?hop|hits)\b | \bvs\.?\s+[\w'’]+\s+night\b | \bhip-?hop\s*(?:&|and)\s*r&b\s+night\b
  | \bplaying\b[^()]*\band\s+more\b | \ba\s+night\s+(?:of|for)\s+the\b | \bx\s+[\w'.-]+(?:\s+[\w'.-]+)?\s+night\b
  | \bparty\s*[!.)]*\s*$ | \bparty\s*[-:(] | \bparty(?=\s+(?:w/|with|feat\.?|featuring|ft\.?)\s) | \b(?:nye|new\s+years?'?\s+eve|christmas|holiday|halloween|launch|kids|dance|club|throwback|retro|pop|emo|hip\s+hop|r&b|y2k|(?:19|20)?\d0'?s)\s+party\b
""")
_BIRTHDAY = re.compile(r"(?i)^(?!happy\b|the\b|our\b|\d)[\w.'’&-]+(?:\s+[\w.'’&-]+){1,3}\s+birthday\s+(?:party|bash|show|celebration)\s*$")   # "Jed Rogers Birthday Party": the singer's own show
_PARTY_OK = re.compile(r"(?i)\b(?:record|album|ep|single|cd|vinyl|tape|cassette|lp|video)\s+release\b|\blistening\s+party\b|\brelease\s+party\b|\bparty\s+(?:band|hits)\b|\bjam\b|\bband\b|\blive\s+music\b|\bconcert\b|\borchestra\b"
                       # the site's genre-tag rule: "HOTWAX disco~glam~metal~punk~hiphop" is music-night branding
                       r"|\b(?:disco|glam|metal|punk|hip-?hop|funk|soul|techno|house|indie|rock|pop|jazz|blues|folk|country|emo|synth|wave|garage)\s*[~/]\s*(?:disco|glam|metal|punk|hip-?hop|funk|soul|techno|house|indie|rock|pop|jazz|blues|folk|country|emo|synth|wave|garage)\b")
# A live act on the bill: "featuring Nite Wave", "with The Wayside", "plus
# Kid Hops" -- but not "w/ DJ ...", "w/ special guests", "with friends".
_LIVE_ACT = re.compile(r"(?i)(?:(?:\bw/\s*|\bwith\s+|\bfeat(?:uring)?\.?:?\s+|\bft\.?\s+|\bplus\s+|\+\s+)"
                       r"(?!(?:feat\.?\s+)?(?:dj|djs|mc|special\s+guests?|guests?|friends|more|dancing|drinks|food|prizes|costume)\b)[A-Z0-9\"'“]"
                       r"|:\s+[A-Z0-9][^:]*\s(?:•|·|,)\s*[A-Z0-9])")    # "Electric Disco Night: Kidd Nostalgia • Shaneco • DJ Joshy D": named DJs
_OWNER_PARTY = re.compile(r"^\s*(?!(?:new\s+year|valentine|mother|father|st\.?\s|saint|halloween|santa)\w*)[A-Z][A-Za-z.&-]*(?:\s+[A-Z][A-Za-z.&-]*){0,3}(?:['’]s|s['’])\s+.*\b[Pp][Aa][Rr][Tt][Yy]\b", re.I)    # "Nite Wave's 80s Prom Party": the band's party
# Not a concert, whatever the room (Dec 29 2026 review of every city): film nights and festivals, games on the
# big screen, dance recitals, talk series, poetry nights, vendor markets.
_NOT_CONCERT = re.compile(r"""(?ix)
    \bfilm\s+fest(?:ival)?\b | \bfilmmakers?\b.*\b(?:social|meet\s?-?up|mixer)\b
  | \b(?:nfc|afc|ncaa|nba|nfl|mls|super\s+bowl)\b.*\b(?:game|championship|playoffs?|bowl)\b
  | \bsuper\s?bowl\s+sunday\b | \bart\s+show\b | \bwedding\s+show\b | \bdinner\s*$ | \b\d-show\s+package\b
  | \bplay-?a-?thon\b | \bstories\s+by\s+urbanwork\b | \bpoetry\s+(?:and\s+arts|night|slam|reading|open\s+mic)\b
  | \b(?:academy|school|studio|company)\b.*\bdance\s+(?:concert|recital|showcase)\b | \bdance\s+company\b(?!.*\b(?:band|orchestra|live\s+music)\b)
  | \bacademy\s+of\s+(?:irish\s+)?dance\b | \bbelly\s?dancers?\b
  | \bline\s+dancing\b | \bcountry\s+dancing\s+night\b | ^\W*latin\s+night\W*$
  | ^\W*vinyl\s+night\W*$ | \bmarket\s+with\s+.*\bvendors\b | \bvendor\s+market\b | ^\W*(?:new\s+year'?’?s?\s+(?:day|eve)|christmas(?:\s+(?:day|eve))?|thanksgiving)\s*[-–—:]\s*closed\W*$
""")
_NOT_MUSIC_TALK = re.compile(r"(?i)\bin\s+conversation\b|\bconversation\s+with\b|\bbook\s+(?:launch|signing|reading|faire?)\b|"
                             r"\bsound\s+bath\b|\bdate\s+night\b|\bauthor\s+(?:talk|event|reading)\b|\bpanel\s+discussion\b")
# Ticketmaster attractions that are the event's name, not an act.
_ACTSV_JUNK = re.compile(r"(?i)\b(?:in concert|orchestral concert|party|nite|night|rave|superstars|dancing with the stars|club 90s|back to the)\b")


def _head_key(title):
    """The headliner of a title as a lowercase key: up to the first ':', ' - ',
    '(', ' w/ ', ' with ', ' presents', ' live'."""
    t = re.sub(r"(?i)^\s*(?:sold\s+out|rescheduled[^:]*|moved[^:]*|canceled|cancelled|postponed)\s*[:!\-–]+\s*", "", title or "")
    t = re.sub(r"[\"\u201c\u201d]", "", t)
    t = re.sub(r"(?i)^\s*(?:an?\s+(?:[\w-]+\s+)?(?:evening|night|afternoon)\s+(?:with|of)\s+)", "", t)   # "An Evening with X" -> X
    head = re.split(r"(?i)\s*[:(\[|]|\s+[-–—]\s*|\s+(?:w/|with|feat\.?|featuring|presents?|live\b|in\s+concert|standing\s+up\b)", t, maxsplit=1)[0]
    k = re.sub(r"[^0-9a-z]+", " ", head.lower()).strip()
    k = re.sub(r"(?:\s+(?:podcast|live|show|tour|the|in|usa|us))+$", "", k)   # "Reality Gays Podcast" = "REALITY GAYS"
    return re.sub(r"^the\s+", "", k)


# A comedy row's head that is a night, not a person ("Open Mic Night",
# "New Year's Eve with ..."): never learned as a comedian.
_NOT_A_NAME = re.compile(r"\b(?:open|mic|night|nite|eve|years?|nye|christmas|xmas|holiday|holidays|showcase|party|special|show|shows|"
                         r"presents|comedy|improv|jam|brunch|hour|tonight|weekly|monthly|late|early|sunday|monday|tuesday|wednesday|"
                         r"thursday|friday|saturday|best|of|and|vs|live|night|tour|festival|fest|contest|competition|class|workshop|"
                         r"team|teams|hosted|series|edition|anniversary|celebration|evening|afternoon|an|a)\b|\d")


def known_comedians(rows):
    """Headliner keys of every row filed as comedy (by a source, Ticketmaster,
    a comedy room or a moderator) -- the comedians either city already knows.
    A key is a name: 2-4 words, no digits, none of the night/series words."""
    out = set(KNOWN_COMEDIANS)
    for r in rows:
        if r.get("contentType") == "comedy" or r.get("venue") in COMEDY_ROOMS:
            k = _head_key(r.get("title"))
            if 2 <= len(k.split()) <= 4 and len(k) >= 6 and not _NOT_A_NAME.search(k) and not _COMEDY_SNIFF.search(k):
                out.add(k)
    return out


def _kind_of(r, comics):
    """'comedy' / 'other' / 'music' / '' for one row with no contentType."""
    t = (r.get("title") or "").strip()
    low = t.lower()
    tm_music = (r.get("_tmSeg") or "").lower() == "music"
    for frag, k in KIND_PINS:
        if frag in low:
            return k
    m = _FOLLOWED_BY_SET.match(t)
    if m and not _COMEDY_SNIFF.search(m.group(1)):
        return "music"                          # "VACILANDO followed by Sinferno Cabaret"
    if r.get("venue") in COMEDY_ROOMS:
        return "comedy"
    if _BIRTHDAY.match(t):
        return "comedy" if _COMEDY_SNIFF.search(t) else "music"
    if _DANCE_NIGHT.search(t) and not _PARTY_OK.search(t) and not _OWNER_PARTY.match(t) and not _LIVE_ACT.search(t):
        # A theme night, Ticketmaster's Music segment or not (Chop Suey's are
        # Music/Dance), unless Ticketmaster names a real act on it.
        acts = [a for a in (r.get("actsV") or []) if not _ACTSV_JUNK.search(a.get("n") or "")]
        if not acts:
            return "other"
    if tm_music:
        # Ticketmaster says music; only keep the site's sniff from saying otherwise.
        return "music" if _APP_COMEDY.search(t) else ""
    if _head_key(t) in comics:
        return "comedy"
    hit = _COMEDY_SNIFF.search(t)
    if _DRAG.search(t) and not _DRAG_IN_BILL.match(t) and not _DRAG_MUSIC.search(t) and not hit:
        return "other"                          # Nick's Nov 30 2026 audit: drag nights aren't music

    if hit:
        w = hit.group(0).lower()
        if not (w in ("improv", "podcast", "taping") and _MUSIC_CONTEXT.search(t)):
            return "comedy"
    if _NOT_MUSIC_TALK.search(t) or _NOT_CONCERT.search(t):
        return "other"
    return ""


_APP_PINS = None


def _app_pins():
    """The site's own FORCE_MUSIC / FORCE_NON_MUSIC title fragments (read
    from index.html, never written). A title Nick pinned there is left to the
    site: a contentType written here would override his pin."""
    global _APP_PINS
    if _APP_PINS is None:
        _APP_PINS = []
        try:
            src = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
            for name in ("FORCE_MUSIC", "FORCE_NON_MUSIC"):
                m = re.search(r"^const " + name + r" = \[(.*?)^\];", src, re.S | re.M)
                if m:
                    body = re.sub(r"//[^\n]*", "", m.group(1))
                    _APP_PINS += [json.loads('"' + x + '"').lower() for x in re.findall(r'"((?:[^"\\]|\\.)*)"', body)
                                  if x not in ("music", "comedy", "other", "trivia")]
        except Exception:
            pass
    return _APP_PINS


def show_kinds(rows, others=()):
    """Write contentType where the build knows the kind (see the block above);
    clear Ticketmaster's act list on rows that aren't music, and drop its
    event-name entries ("Twilight In Concert") on the ones that are.
    others: the other city's rows (comedians known there). Returns a Counter."""
    from collections import Counter
    comics = known_comedians(list(rows) + list(others or []))
    n = Counter()
    pins = [p for p in _app_pins() if p]
    for r in rows:
        nt = re.sub(r"\s+", " ", (r.get("title") or "").lower()).strip()
        # A band "followed by" a cabaret set is music even where the cabaret
        # itself is pinned out (Nick pinned "Baz Moto followed by" and "Rhea
        # C. Arachne followed by" one at a time).
        if not r.get("contentType") and _FOLLOWED_BY_SET.match(r.get("title") or "") and not _COMEDY_SNIFF.search(r.get("title") or ""):
            r["contentType"] = "music"
            n["music"] += 1
        elif not r.get("contentType") and not any(p in nt for p in pins):
            k = _kind_of(r, comics)
            if k:
                r["contentType"] = k
                n[k] += 1
        if r.get("actsV"):
            if r.get("contentType") in ("comedy", "other"):
                r["actsV"] = []
            else:
                r["actsV"] = [a for a in r["actsV"] if not _ACTSV_JUNK.search(a.get("n") or "")]
    return n


def kind_context(root, city):
    """Rows the comedian list learns from besides the city's own: every other
    city's feed and Portland's archive (rows carry their contentType), so a
    comic seen at a club in one market is comedy in all of them.
    city: a key of feeds. Missing files are skipped."""
    import cities
    feeds = cities.feeds(root)
    files = ["archive.json"] + [f for c, f in feeds.items() if c != city]
    out = []
    for f in files:
        try:
            out += json.load(open(os.path.join(root, f))).get("shows") or []
        except Exception:
            pass
    return out

# ===== LINK AUDIT (Sep 21 2026) =============================================
# Every night, every show's outbound link is compared with its title. Only
# links that spell out an event name are judged (Ticketmaster and Squarespace
# ids say nothing). A mismatch is printed; a named link SHARED by two rows
# with different titles is the strong signal (that is how The Get Down's
# links were found one row off). Nick's rule: audit every show's external
# link, and keep doing it every time a show is added.
_LA_STOP = set("the and with feat featuring presents present live tour night show shows tickets event events music band "
               "official concert plus more special guest guests an of at in on to for from vs a ticket portland pdx".split())
_LA_ID_SEG = re.compile(r"(?i)^(event|events|e|show|shows|calendar|whats-on|listing|groups|production|tickets)$")


def _la_words(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if len(w) >= 3 and w not in _LA_STOP}


def _la_wordy(w):
    return 3 <= len(w) <= 16 and re.search(r"[aeiouy]", w) and not re.search(r"\d", w) and not re.search(r"[bcdfghjklmnpqrstvwxz]{5}", w)


def _la_slug_words(url):
    """Words from the EVENT segment of a link (the one after /event/ or
    /events/, else the last path segment). Empty for ids and listing pages."""
    from urllib.parse import urlsplit, unquote
    try:
        segs = [unquote(x).lower() for x in urlsplit(url).path.split("/") if x]
    except Exception:
        return set()
    if not segs:
        return set()
    seg = None
    for i, x in enumerate(segs):
        if _LA_ID_SEG.match(x) and i + 1 < len(segs):
            seg = segs[i + 1]
            break
    if seg is None:
        seg = segs[-1]
        if "." in seg or "-" not in seg:        # a file (schedule.html, index.php) or a one-word page: not an event name
            return set()
    toks = [t for t in re.split(r"[-_.+ ]+", seg) if t]
    good = {t for t in toks if _la_wordy(t) and t not in _LA_STOP}
    return good if good and len(good) >= 1 and sum(1 for t in toks if not _la_wordy(t)) <= len(toks) // 2 else set()


# ---- Picks (Sep 22 2026) ----------------------------------------------------
# Nick: Picks is a nightly list of shows that (a) carry one of our links --
# the Ticketmaster affiliate link or the Vivid resale link -- at (b) a big
# room, in town, in the next 14 days, ranked by buzz and, as the site grows,
# hearts. The build marks each candidate `pickable` and gives it `buzz`: the
# act's Deezer fan count (public search, no key), counted ONLY on an exact
# name match so a local band never borrows a famous namesake's fans. The
# page ranks candidates by buzz + hearts, max 2 per room, 12 in all, and
# applies moderator pins live (pick_pins in Supabase).
PICK_ROOMS = {
    "Roseland Theater", "Aladdin Theater", "Revolution Hall", "Revolution Hall (Show Bar)",
    "Wonder Ballroom", "Crystal Ballroom", "Star Theater", "Arlene Schnitzer Concert Hall",
    "Keller Auditorium", "Newmark Theatre", "Winningstad Theatre", "Alberta Rose Theatre",
    "Hawthorne Theatre", "Moda Center", "Theater of the Clouds", "Cascades Amphitheater",
    "McMenamins Crystal Ballroom", "Mission Theater", "Veterans Memorial Coliseum",
}
PICK_DAYS = 14


def _pick_norm(name):
    n = re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()
    return re.sub(r"^the ", "", n)


def _deezer_fans(act, get=None):
    """Deezer fan count for an exact name match, else 0. Never raises."""
    try:
        if get is None:
            import urllib.request, urllib.parse
            def get(u):
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (RainOrShows picks)"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    return json.loads(r.read().decode("utf-8"))
        import urllib.parse
        data = get("https://api.deezer.com/search/artist?limit=5&q=" + urllib.parse.quote(act))
        want = _pick_norm(act)
        for a in (data or {}).get("data") or []:
            if _pick_norm(a.get("name")) == want:
                return int(a.get("nb_fan") or 0)
    except Exception:
        pass
    return 0


def mark_pick_candidates(shows, today, get=None, acts=None, rooms=None):
    """Flag Picks candidates in place; returns how many. `get`/`acts` are for tests.
    `rooms`: a city's own big rooms (city_<key>.PICK_ROOMS); Portland's by default."""
    import time as _time
    rooms = PICK_ROOMS if rooms is None else rooms
    lo, hi = today.isoformat(), (today + datetime.timedelta(days=PICK_DAYS)).isoformat()
    cands = [s for s in shows
             if s.get("venue") in rooms and lo <= (s.get("date") or "") <= hi
             and not s.get("outOfTown") and s.get("contentType") not in ("comedy", "other")
             and (s.get("affiliateUrl") or s.get("resaleUrl"))]
    if not cands:
        print("  Picks: 0 candidates")
        return 0
    if acts is None:
        try:
            import subprocess
            r = subprocess.run(["node", os.path.join(HERE, "sampler", "acts.js")],
                               input=json.dumps([[s.get("title", ""), s.get("venue", "")] for s in cands]),
                               capture_output=True, text=True, timeout=60)
            acts = json.loads(r.stdout or "[]")
        except Exception as e:
            print(f"  Picks: act names unavailable ({type(e).__name__}); buzz left at 0")
            acts = [None] * len(cands)
    fans_by_act, found = {}, 0
    for s, act in zip(cands, acts):
        fans = 0
        if act:
            key = _pick_norm(act)
            if key not in fans_by_act:
                fans_by_act[key] = _deezer_fans(act, get)
                if get is None:
                    _time.sleep(0.15)
            fans = fans_by_act[key]
        s["pickable"] = True
        s["buzz"] = fans
        found += 1 if fans else 0
    top = sorted(cands, key=lambda s: -s["buzz"])[:5]
    print(f"  Picks: {len(cands)} candidates, {found} with a Deezer match; top buzz: "
          + "; ".join(f"{s.get('title','')[:28]} ({s['buzz']:,})" for s in top))
    return len(cands)


def link_audit(shows):
    """Print mismatched links; returns the count. Never changes rows."""
    import collections
    byurl = collections.defaultdict(list)
    for r in shows:
        for k in ("venueUrl", "ticketUrl"):
            u = r.get(k)
            if u and u.startswith("http"):
                byurl[(k, u)].append(r)
    named = 0
    flags = []
    for (k, u), rows in byurl.items():
        sw = _la_slug_words(u)
        if not sw:
            continue
        for r in rows:
            tw = _la_words(r.get("title"))
            if not tw:
                continue
            named += 1
            hit = bool(sw & tw) or any(a in b or b in a for a in sw for b in tw if len(a) >= 5 and len(b) >= 5)
            if not hit:
                shared = [x for x in rows if x is not r and (x.get("title") or "") != (r.get("title") or "")]
                flags.append((bool(shared), r, k, u, shared[0].get("title") if shared else ""))
    strong = sum(1 for f in flags if f[0])
    print(f"  Link audit: {named} named link(s) checked; {len(flags)} mismatched, {strong} shared by two different shows")
    for is_shared, r, k, u, other in sorted(flags, key=lambda f: (not f[0], f[1].get("venue") or "", f[1].get("date") or ""))[:60]:
        tag = "SHARED" if is_shared else "review"
        print(f"      [{tag}] {r.get('venue')} {r.get('date')} | {(r.get('title') or '')[:48]} | {u[:90]}" + (f"  (also: {other[:32]})" if other else ""))
    return len(flags)


# ===== AFFILIATE AUDIT (Sep 21 2026) ========================================
# Every tracked Tickets link, every night: the destination must be on the
# program's own domain (a promoter page that leads there may not be
# credited), must not be a resale listing, and must be this show's page.
# Prints each misfit; the count line is the one to read.
_AFF_DOMAINS = {
    "ticketmaster": r"//(www\.)?(ticketmaster|ticketweb)\.com/",
    "ticketweb": r"//(www\.)?(ticketmaster|ticketweb)\.com/",
    "etix": r"//(www\.)?etix\.com/", "seatgeek": r"//(www\.)?seatgeek\.com/",
}


def affiliate_audit(shows):
    from urllib.parse import urlsplit, parse_qs, unquote
    n = 0
    flags = []
    for r in shows:
        a = r.get("affiliateUrl")
        if not a:
            continue
        n += 1
        try:
            dest = unquote((parse_qs(urlsplit(a).query).get("u") or [""])[0])
        except Exception:
            dest = ""
        t = r.get("ticketer") or ""
        why = None
        if not dest:
            why = "no destination"
        elif _TM_RESALE.search(dest):
            why = "resale listing"
        elif not re.search(_AFF_DOMAINS.get(t, r"$^"), dest):
            why = "off-program domain"
        else:
            sw, tw = _la_slug_words(dest), _la_words(r.get("title"))
            if sw and tw and not (sw & tw) and not any(x in y or y in x for x in sw for y in tw if len(x) >= 5 and len(y) >= 5):
                why = "name mismatch"
        if why:
            flags.append((why, r, dest))
    print(f"  Affiliate audit: {n} tracked link(s); {len(flags)} need a look")
    for why, r, dest in flags[:40]:
        print(f"      [{why}] {r.get('venue')} {r.get('date')} | {(r.get('title') or '')[:44]} | {dest[:80]}")
    return len(flags)


# ===== OUT OF TOWN (Sep 21 2026, Nick) =====================================
# "Only places it takes a while to get to": roughly an hour or more from
# downtown Portland. These rooms' shows carry outOfTown: true; the site keeps
# them out of the everyday feed and shows them under the Out of Town button
# (and in search, on venue pages and show pages as usual). Since Dec 31 2026
# small rooms in Newberg, Ridgefield, Estacada and Aurora are out too (below);
# Ridgefield's big stages and Sauvie Island stay local.
EUGENE_LATLONG = "44.0521,-123.0868"
# Ticketmaster pulls outside the Portland radius, one small circle per town.
# Only venues in VENUE_INFO (or TM_VENUE_MAP) are kept; everything else in the
# circle is logged as "uncovered", which is the list to pick the next rooms
# from. Big rooms first (Nick, Sep 21 2026).
OUT_OF_TOWN_TM_AREAS = [
    ("Eugene", EUGENE_LATLONG, 8),                    # Matthew Knight Arena (+ whatever else TM sells there)
    ("Bend", "44.0582,-121.3153", 8),                 # Hayden Homes Amphitheater
    ("George WA", "47.0959,-119.9827", 5),            # Gorge Amphitheatre
]
OUT_OF_TOWN_VENUES = {
    "The Ruins",                  # Hood River
    "Trout Lake Hall",            # Trout Lake WA
    "The Lyons Den",              # Seaside
    "HiFi Wine Bar",              # McMinnville
    "McMenamins Hotel Oregon",    # McMinnville
    "Matthew Knight Arena",       # Eugene
    "McDonald Theatre",           # Eugene
    "Cuthbert Amphitheater",      # Eugene
    "WOW Hall",                   # Eugene
    "Olsen Run Comedy Club",      # Eugene (Jan 1 2027)
    "PRAx",                       # Corvallis (Oregon State, Dec 15 2026)
    "The Pickled Fish",           # Long Beach WA
    "Aurora Vineyards",           # Aurora (Nick, Dec 31 2026: about 20 miles, but he wants it here)
    # Smaller rooms about 20 miles out (Nick, Dec 31 2026: "smaller venues are in the further out section"). The big
    # stages there, Cascades Amphitheater and ilani (both Ridgefield), stay on the main page.
    "Ridgefield Craft Brewing",   # Ridgefield WA
    "Old Liberty Theater",        # Ridgefield WA
    "Stoller Wine Bar Newberg",   # Newberg
    "Wolves & People Bar",        # Newberg
    "Chehalem Valley Brewing",    # Newberg
    "Chehalem Cultural Center",   # Newberg
    "The Cazadero",               # Estacada
    "Hayden Homes Amphitheater",  # Bend
    "Gorge Amphitheatre",         # George WA
    "Volcanic Theatre Pub",       # Bend
    "Tower Theatre",              # Bend
    "Midtown Music Hall",         # Bend
    "Domino Room",                # Bend
    "Ashland Armory",             # Ashland (Sep 29 2026)
    "Talent Club",                # Talent
    "Britt Pavilion",             # Jacksonville
}


def mark_out_of_town(shows):
    n = 0
    for r in shows:
        if r.get("venue") in OUT_OF_TOWN_VENUES:
            r["outOfTown"] = True
            n += 1
        else:
            r.pop("outOfTown", None)
    return n


def drop_last_year_rows(shows, archive_path, today):
    """Last month's shows under next year's date (Jan 1 2027). Rooms that print "Dec 31" with no year leave it up for a
    while, and once the day has passed a reader takes it for next December: on New Year's Day Mohawk's "NYE: Wolf Parade",
    Spare Room's whole December and 30 others came back as Dec 2027. A row exactly a year after a show in the archive
    from the last 60 days, same room and same name, is that old show. McMenamins is left alone: its event pages print
    the year, and its Dec 2027 nights are real (checked: 280098, 280111); it's the archive's copy that had the wrong year."""
    try:
        old = json.load(open(archive_path, encoding="utf-8")).get("shows") or []
    except (OSError, ValueError):
        return shows
    lo, hi = (today - datetime.timedelta(days=60)).isoformat(), today.isoformat()
    squash = lambda t: re.sub(r"[^a-z0-9]+", " ", clean_title(t or "").lower()).strip()
    had = {(r.get("venue"), r["date"], squash(r.get("title"))) for r in old if lo <= (r.get("date") or "") < hi}
    keep, dropped = [], []
    for r in shows:
        d = r.get("date") or ""
        last = f"{int(d[:4]) - 1}{d[4:]}" if re.match(r"\d{4}-", d) else ""
        if (r.get("venue"), last, squash(r.get("title"))) in had and "mcmenamins.com" not in (r.get("venueUrl") or ""):
            dropped.append(r)
        else:
            keep.append(r)
    if dropped:
        print(f"  Last year's shows: {len(dropped)} row(s) dropped (already happened; the page still lists them with no year)")
        for r in dropped[:40]:
            print(f"      - {r.get('venue')}: {r.get('date')} {r.get('title')}")
    return keep


def drop_wrong_rows(shows):
    keep, dropped = [], 0
    for r in shows:
        t = (r.get("title") or "").strip().lower()
        if any(r.get("venue") == v and r.get("date") == d and t.startswith(k) for v, d, k in DROP_SHOWS):
            dropped += 1
            continue
        keep.append(r)
    if dropped:
        print(f"  Dropped {dropped} known-wrong row(s) (DROP_SHOWS)")
    return keep


_TM_RESALE = re.compile(r"ticketmaster\.com/event/Z", re.I)
# Where to send a resale-only row. Named here when the venue's other rows
# link to a ticketing host (an etix.com root is nowhere) or when Ticketmaster
# is the venue's only source; everything else is learned from the venue's own
# rows. Sites checked Sep 17 2026.
VENUE_HOME = {
    "Helium Comedy Club": "https://portland.heliumcomedy.com/",
    "Crystal Ballroom": "https://www.crystalballroompdx.com/",
    "Aladdin Theater": "https://www.aladdin-theater.com/",
    "Hawthorne Theatre": "https://hawthornetheatre.com/",
    "Arlene Schnitzer Concert Hall": "https://www.portland5.com/",
    "Keller Auditorium": "https://www.portland5.com/",
    "Newmark Theatre": "https://www.portland5.com/",
    "Revolution Hall": "https://www.revolutionhall.com/",
}
# Never learn a "home" from these: they are ticket sellers, not the venue.
_TICKETING_HOSTS = re.compile(r"(^|\.)(etix|ticketweb|tixr|eventbrite|axs|seetickets|ticketmaster|dice|showclix|freshtix|bandsintown|songkick)\.", re.I)


def tm_resale_links(shows):
    """Replace a Ticketmaster resale (Z) link with the venue's own page, learned
    from that venue's other rows (the site each one links to), else
    VENUE_HOME. Clears ticketUrl when it is the same resale link. Returns the
    number of rows changed."""
    from urllib.parse import urlsplit
    home = {}
    for r in shows:
        u = r.get("venueUrl") or ""
        if u.startswith("http") and not _TM_RESALE.search(u) and not _TICKETING_HOSTS.search(urlsplit(u).netloc):
            v = r.get("venue")
            parts = urlsplit(u)
            root = f"{parts.scheme}://{parts.netloc}/"
            home.setdefault(v, {}).setdefault(root, 0)
            home[v][root] += 1
    n = 0
    for r in shows:
        u = r.get("venueUrl") or ""
        if not _TM_RESALE.search(u):
            continue
        v = r.get("venue")
        pick = VENUE_HOME.get(v) or (max(home[v], key=home[v].get) if home.get(v) else "")
        if not pick:
            continue
        r["venueUrl"] = pick
        if _TM_RESALE.search(r.get("ticketUrl") or ""):
            r["ticketUrl"] = ""
        n += 1
    return n


# ===== TICKETER (Sep 18 2026) ==============================================
# Which ticketing agent a show actually sells through, read from its links.
# Two jobs: Miracles appear ONLY on shows with a ticketer (a door bar has
# nothing to hand off), and the day an affiliate program says yes its
# tracking template goes in AFFILIATE_TEMPLATES and every matching show
# gets an affiliateUrl on the next build -- nothing else to touch.
_TICKETER_HOSTS = [
    (r"(^|\.)ticketmaster\.com$", "ticketmaster"), (r"(^|\.)ticketweb\.com$", "ticketweb"),
    (r"(^|\.)livenation\.com$", "ticketmaster"), (r"(^|\.)rosequarter\.com$", "ticketmaster"),
    (r"(^|\.)etix\.com$", "etix"), (r"(^|\.)tixr\.com$", "tixr"), (r"(^|\.)eventbrite\.com$", "eventbrite"),
    (r"(^|\.)axs\.com$", "axs"), (r"(^|\.)dice\.fm$", "dice"), (r"(^|\.)seetickets\.us$", "seetickets"),
    (r"(^|\.)portland5\.com$", "evenue"), (r"(^|\.)evenue\.net$", "evenue"),
    (r"(^|\.)aftontickets\.com$", "afton"), (r"(^|\.)crowdwork\.com$", "crowdwork"),
    (r"(^|\.)turntabletickets\.com$", "turntable"), (r"(^|\.)heliumcomedy\.com$", "helium"),
    (r"(^|\.)monqui\.com$", "monqui"), (r"(^|\.)showclix\.com$", "showclix"),
    (r"(^|\.)freshtix\.com$", "freshtix"), (r"(^|\.)prekindle\.com$", "prekindle"),
    (r"(^|\.)artspeople\.com$", "artspeople"), (r"(^|\.)ovationtix\.com$", "ovationtix"),
    (r"(^|\.)lonelygodpdx\.com$", "lonelygod"), (r"(^|\.)opendate\.io$", "opendate"),
    (r"(^|\.)eventim\.us$", "eventim"), (r"(^|\.)ra\.co$", "ra"),
]
# Tracking templates, filled in when a program approves. {url} is the
# percent-encoded destination. Vivid (resale) is handled separately.
AFFILIATE_TEMPLATES = {
    "ticketmaster": "https://ticketmaster.evyy.net/c/4969747/264167/4272?u={url}",   # Impact, approved Sep 21 2026 (campaign 264167, program 4272)
    "ticketweb": None,      # NOT in the Ticketmaster Impact contract (checked Sep 21 2026) -- plain links until Ticketmaster confirms
    "etix": None,           # EDN partner id, if Etix says yes
    "seatgeek": None,
    "tixr": None, "eventbrite": None, "axs": None, "dice": None, "seetickets": None,
}


# Rooms that sell advance tickets on their OWN site, so their links carry no
# agent to read. "venue" means ticketed, no affiliate. Everything else with
# no agent in its links is a door room: no Miracles.
VENUE_TICKETER = {
    "Holocene": "venue", "Alberta Rose Theatre": "venue", "Wonder Ballroom": "venue",
    "Crystal Ballroom": "venue", "Mission Theater": "venue", "White Eagle Saloon": "venue",
    "Kennedy School": "venue", "McMenamins Edgefield": "venue", "McMenamins Grand Lodge": "venue",
    "Polaris Hall": "venue", "The Old Church": "venue", "The Reser": "venue", "ilani": "venue",
    "Hops Ballpark": "venue", "Revolution Hall (Show Bar)": "venue", "Cascades Amphitheater": "venue",
    "Winningstad Theatre": "venue", "Brunish Theatre": "venue", "Chehalem Cultural Center": "venue",
    "Walters Cultural Arts Center": "venue", "Old Liberty Theater": "venue", "Alberta Abbey": "venue",
    "Realm": "venue", "The Headliners Club": "venue", "Trout Lake Hall": "venue",
    "Aladdin Theater": "venue", "Hawthorne Theatre": "venue", "Revolution Hall": "venue",
    "Bunk Bar": "venue", "The Siren Theater": "venue", "Britt Pavilion": "venue", "Tomorrow Theater": "venue",
    "The Off Beat": "venue", "Trinity Episcopal Cathedral": "venue", "The Get Down": "venue",
    "Olsen Run Comedy Club": "venue",
}


def _primary_links(row):
    """The links that actually sell this show, in order of trust: the
    venue's own link first, then a Ticketmaster link ONLY if it is a primary
    sale (ids starting with Z are resale echoes -- Sep 21 2026 fix: 166
    Etix-room shows were being tagged ticketmaster and pointed at resale)."""
    out = []
    v = row.get("venueUrl") or ""
    t = row.get("ticketUrl") or ""
    if v.startswith("http") and not _TM_RESALE.search(v):
        out.append(v)
    if t.startswith("http") and not _TM_RESALE.search(t):
        out.append(t)
    return out


def ticketer_of(row):
    from urllib.parse import urlsplit
    for u in _primary_links(row):
        if not u.startswith("http"):
            continue
        try:
            host = urlsplit(u).netloc.lower()
        except Exception:
            continue
        for pat, name in _TICKETER_HOSTS:
            if re.search(pat, host):
                return name
    return VENUE_TICKETER.get(row.get("venue") or "")


# ===== RESERVE BY EMAIL (Oct 17 2026) ======================================
# Series with no ticket page -- you reserve by emailing the host. The show
# page shows a More info button that reveals the address with a Copy button
# (no mailto: Nick doesn't want it opening someone's Outlook). Only rows with
# no link of their own; a real event page sent in later still wins.
VENUE_RESERVE_EMAIL = {
    "Bernese Mountain Series": "kerstanruffer@hotmail.com",
}


def apply_reserve_emails(shows):
    n = 0
    for r in shows:
        addr = VENUE_RESERVE_EMAIL.get(r.get("venue") or "")
        if addr and not (r.get("venueUrl") or "").startswith("http"):
            r["reserveEmail"] = addr
            n += 1
    return n


def apply_ticketers(shows):
    """Set ticketer (or null) on every row; add affiliateUrl where a template
    exists. Returns (ticketed_count, affiliate_count)."""
    from urllib.parse import quote
    n = a = 0
    for r in shows:
        r.pop("affiliateUrl", None)                    # rebuilt from scratch every run; never carried over
        t = ticketer_of(r)
        r["ticketer"] = t
        if t:
            n += 1
            tpl = AFFILIATE_TEMPLATES.get(t)
            # The destination is the primary link that belongs to this agent
            # (never a resale link); if the agent came from the venue link,
            # that is the destination.
            cands = [u for u in _primary_links(r) if ticketer_of({"venueUrl": u}) == t]
            # Prefer the agent's own domain over a promoter page that leads
            # there (Live Nation / Rose Quarter -> Ticketmaster): the program
            # tracks purchases on ticketmaster.com, and it is one click
            # closer to seats (Sep 21 2026, the B-52s at Cascades).
            cands.sort(key=lambda u: 0 if re.search(r"//(www\.)?(ticketmaster|ticketweb|etix|seatgeek)\.", u) else 1)
            dest = cands[0] if cands else None
            # No tracked link unless the destination is on the program's own
            # domain (Sep 21 2026): a promoter page may not be credited, and
            # the disclosure would be there for nothing. Plain button instead.
            if dest and not re.search(_AFF_DOMAINS.get(t, r"$^"), dest):
                dest = None
            if tpl and dest:
                r["affiliateUrl"] = tpl.format(url=quote(dest, safe=""))
                a += 1
    return n, a


def _TICKETER_MATCHES(t, url):
    return bool(url) and ticketer_of({"ticketUrl": url}) == t


def _sv():
    """scrape_venues as a module, loaded once (for _age_in_text and VENUE_INFO)."""
    if not hasattr(_sv, "mod"):
        import importlib.util
        spec = importlib.util.spec_from_file_location("sv", os.path.join(HERE, "scrape_venues.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _sv.mod = mod
    return _sv.mod


def _tm_fetch_window(start, end, classification, latlong, radius, status):
    """One stretch of dates. Ticketmaster hands out only the first 1,000 events of a question (Los Angeles has more, Jan 1
    2027), so a longer answer is asked again as two shorter stretches."""
    key = os.environ.get("TM_API_KEY", "").strip()
    import urllib.request, urllib.parse
    out, page = [], 0
    while page < 10:
        # A radius around downtown Portland, not city=Portland/OR: the city
        # filter stopped at the state line, so Ridgefield WA -- ilani and
        # Cascades Amphitheater, both a half-hour up I-5 and both places
        # Portlanders drive to -- returned nothing (Nick, Sep 2026). 35 miles
        # covers Vancouver, Ridgefield, Beaverton, Hillsboro, Troutdale and
        # Forest Grove; 503 events where the city filter found 487, and no
        # venue in the result that TM_VENUE_MAP does not already know.
        q = urllib.parse.urlencode({
            "apikey": key, "latlong": latlong, "radius": radius, "unit": "miles",
            "classificationName": classification,
            "size": 200, "page": page, "sort": "date,asc",
            "startDateTime": start.isoformat() + "T00:00:00Z",
            "endDateTime": end.isoformat() + "T23:59:59Z"})
        try:
            with urllib.request.urlopen("https://app.ticketmaster.com/discovery/v2/events.json?" + q, timeout=30) as r:
                d = json.load(r)
        except Exception as e:
            print(f"  WARN: Ticketmaster: fetch failed on page {page}: {type(e).__name__}: {e}")
            if status is not None: status["failed"] = True
            break
        if page == 0 and ((d.get("page") or {}).get("totalElements") or 0) > 1000 and start < end:
            mid = start + (end - start) // 2
            return (_tm_fetch_window(start, mid, classification, latlong, radius, status)
                    + _tm_fetch_window(mid + datetime.timedelta(days=1), end, classification, latlong, radius, status))
        ev = ((d.get("_embedded") or {}).get("events")) or []
        for x in ev:
            x["_ros_class"] = classification
        out += ev
        if not ev or page >= (d.get("page") or {}).get("totalPages", 1) - 1:
            break
        page += 1
    return out


def tm_fetch(today, days=730, classification="music", latlong="45.5152,-122.6784", radius=35, status=None):
    if not os.environ.get("TM_API_KEY", "").strip():
        print("  note: Ticketmaster: TM_API_KEY not set; pass skipped")
        if status is not None: status["skipped"] = True
        return []
    got, seen = [], set()
    for e in _tm_fetch_window(today, today + datetime.timedelta(days=days), classification, latlong, radius, status):
        if e.get("id") not in seen:      # UTC edges: an evening can answer to two stretches
            seen.add(e.get("id")); got.append(e)
    return got


# Last good Ticketmaster pull, per area and kind (Sep 23 2026: one morning's
# pull came back short -- Crystal 37 -> 12, Moda 19 -> 11, Billy Strings at
# Matthew Knight gone -- and the site quietly lost ~100 shows). Kept in og/ so
# the nightly workflow commits it with everything else.
TM_CACHE = os.path.join(HERE, "og", "tm_cache.json")
_TM_KEEP = ("id", "name", "url", "info", "pleaseNote", "dates", "priceRanges", "_ros_class", "classifications")


def _tm_slim(ev):
    """Only what _tm_normalize / tm_apply read, so the cache stays small."""
    out = {k: ev[k] for k in _TM_KEEP if k in ev}
    imgs = sorted(ev.get("images") or [], key=lambda i: -(i.get("width") or 0))
    out["images"] = [{k: i.get(k) for k in ("url", "width", "ratio")} for i in imgs[:2]]
    vs = ((ev.get("_embedded") or {}).get("venues") or [{}])[:1]
    out["_embedded"] = {"venues": [{"name": v.get("name"), "city": v.get("city"), "state": v.get("state")} for v in vs]}
    return out


TM_HEALTH = []   # Ticketmaster pulls that fell back to the cache this build (-> shows.json "health")


def tm_fetch_guarded(today, pulls, cache_path=None, fetch=None, slim=None):
    """Run each Ticketmaster pull; when one fails or comes back far smaller
    than last time, use the last good pull for it instead of losing its shows.

    pulls: [(key, kwargs for tm_fetch)]. A pull is BAD when a page errored, or
    it returned under 60% of the last good pull (which had 20+ upcoming
    events), or nothing at all where the last one had some. A bad pull uses
    the last good one's still-upcoming events (plus anything new it did get);
    a good pull replaces the cache. A cache older than 7 days is not reused.
    Returns the combined event list. Never raises."""
    cache_path = cache_path or TM_CACHE
    fetch = fetch or tm_fetch
    try:
        cache = json.load(open(cache_path))
    except Exception:
        cache = {}
    today_s = today.isoformat()
    events, changed = [], False
    for key, kw in pulls:
        st = {}
        got = fetch(today, status=st, **kw)
        if st.get("skipped"):
            continue
        prev = cache.get(key) or {}
        fresh_enough = (prev.get("at") or "") >= (today - datetime.timedelta(days=7)).isoformat()
        prev_ev = [e for e in (prev.get("events") or [])
                   if (((e.get("dates") or {}).get("start") or {}).get("localDate") or "") >= today_s] if fresh_enough else []
        bad = (st.get("failed")
               or (len(prev_ev) >= 20 and len(got) < 0.6 * len(prev_ev))
               or (not got and len(prev_ev) >= 3))
        if bad and prev_ev:
            have = {e.get("id") for e in got}
            kept = [e for e in prev_ev if e.get("id") not in have]
            print(f"  WARN: Ticketmaster {key}: got {len(got)} events (last good: {len(prev_ev)}) -- "
                  f"kept {len(kept)} from the last good pull ({prev.get('at')})")
            TM_HEALTH.append({"venue": "Ticketmaster " + str(key), "kind": "tm", "scraped": len(got),
                              "usual": len(prev_ev), "added": len(kept), "since": prev.get("at") or ""})
            events += got + kept
        else:
            events += got
            if got or not prev_ev:
                cache[key] = {"at": today_s, "events": [(slim or _tm_slim)(e) for e in got]}
                changed = True
    if changed:
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, "w") as f:
                json.dump(cache, f, separators=(",", ":"))
        except Exception as e:
            print(f"  WARN: Ticketmaster cache not saved: {type(e).__name__}: {e}")
    return events


def tm_apply(shows, events, today):
    """Enrich matched rows in place; append missed shows at covered venues.
    Returns (matched, added, uncovered_counter). Pure: no network."""
    from collections import Counter
    venue_info = _sv().VENUE_INFO
    by = {}
    by_venue_head = {}          # (venue, headliner) -> [rows] from the feed
    for r in shows:
        by.setdefault((r.get("date"), r.get("venue")), []).append(r)
        by_venue_head.setdefault((r.get("venue"), _tm_headliner(r.get("title"))), []).append(r)
    # Every date Ticketmaster lists per (venue, headliner). A real two-night
    # stand (Spafford at Al's Den, Sep 19 and 20) shows both dates here; a
    # reschedule the API has not caught up with shows only the old one.
    tm_dates = {}
    norm = []
    for ev in events:
        n = _tm_normalize(ev, venue_info)
        norm.append(n)
        if n and "_uncovered" not in n and n.get("date"):
            tm_dates.setdefault((n["venue"], _tm_headliner(n["title"])), set()).add(n["date"])
    matched = added = rescheduled = dead = 0
    uncovered = Counter()
    seen_add = set()
    for ev, n in zip(events, norm):
        if not n:
            continue
        if "_uncovered" in n:
            uncovered[n["_uncovered"]] += 1
            continue
        if not n["date"] or n["date"] < today.isoformat():
            continue
        # Ticketmaster's own verdict first: cancelled / offsale / postponed
        # events are not shows to add (9 offsale and 1 cancelled in the
        # captured pull).
        # "offsale" is NOT dead: Ticketmaster flips a show to offsale when the
        # box office closes on show day, hours before doors. Thievery
        # Corporation at Crystal vanished from the feed on the afternoon of
        # its show (2026-09-15) for exactly that reason. Only cancelled and
        # postponed mean the show is not happening.
        code = (((ev.get("dates") or {}).get("status") or {}).get("code") or "").lower()
        if code in ("cancelled", "canceled", "postponed"):
            dead += 1
            continue
        tw = _tm_words(n["title"])
        th = _tm_headliner(n["title"])
        best = None
        for r in by.get((n["date"], n["venue"]), []):
            # An early/late pair is two shows, never a match: "(Late Show)" vs
            # "(Early Show)" or no label, or start times 75+ minutes apart.
            if _tm_slot(n["title"]) != _tm_slot(r.get("title")):
                continue
            _a, _b = _time_min(n.get("time") or ""), _time_min(r.get("time") or "")
            if _a is not None and _b is not None and abs(_a - _b) >= 75:
                continue
            rw = _tm_words(r.get("title"))
            ov = len(tw & rw)
            # Same act on both sides is a match however the rest reads (Sep
            # 22 2026: the Aladdin's "Everything Everything - Get To Heaven,
            # 10th Anniversary..." vs Ticketmaster's "Everything Everything w/
            # Psymon Spine" shared one distinct word and became two rows).
            if th and th == _tm_headliner(r.get("title")):
                best = r
                break
            # Same date, same venue, and the SHORTER title is mostly inside the
            # longer one. Either side can be the short one: the scraper had
            # "Hovvdy" where Ticketmaster had "Hovvdy w/ Emma Ogier", and
            # measuring against the TM title alone (1 of 3 words) missed it
            # and added a duplicate row -- seven of them, live, 2026-09-15.
            if ov and (ov >= 2 or ov >= max(1, min(len(tw), len(rw))) * 0.6):
                best = r
                break
        if best is not None:
            matched += 1
            for k in ("time", "imageUrl", "age", "ticketUrl", "contentType", "price"):
                if not (best.get(k) or "").strip() and n.get(k):
                    best[k] = n[k]
            if n.get("actsV") and not best.get("actsV"):
                best["actsV"] = n["actsV"]      # verified acts (Dec 11 2026)
            for k in ("_tmClass", "_tmSeg", "_tmGenre", "_tmSub"):    # Ticketmaster's classification, for show_kinds (Dec 14 2026)
                if n.get(k) and not best.get(k):
                    best[k] = n[k]          # contentType: Ticketmaster's comedy pull labels a matched row too (Sep 18 2026)
            continue
        # No row on that date. Reschedule check: the venue lists the same
        # headliner on another date that Ticketmaster does NOT list. Beck
        # moved Sep 19 -> Nov 10 (announced 2026-09-14); Portland'5 updated
        # that day, the API still said Sep 19, and the pass added a second
        # Beck. The venue wins. A two-night stand is safe: the API lists
        # both nights, so the other date is in tm_dates and nothing fires.
        hk = _tm_headliner(n["title"])
        others = [r for r in by_venue_head.get((n["venue"], hk), []) if r.get("date") != n["date"]]
        listed = tm_dates.get((n["venue"], hk), set())
        moved = next((r for r in others if r.get("date") not in listed), None)
        if hk and moved is not None:
            print(f"  note: Ticketmaster says {n['date']} but {n['venue']} lists {moved.get('date')} -- {n['title'][:40]!r}; keeping the venue's date")
            rescheduled += 1
            continue
        key = (n["date"], n["venue"], frozenset(tw))
        if key in seen_add:
            continue
        seen_add.add(key)
        shows.append(n)
        by.setdefault((n["date"], n["venue"]), []).append(n)
        by_venue_head.setdefault((n["venue"], hk), []).append(n)
        added += 1
    if rescheduled or dead:
        print(f"  Ticketmaster: {rescheduled} skipped as rescheduled (venue date kept), {dead} skipped as cancelled/offsale")
    return matched, added, uncovered


# ---------------------------------------------------------------------------
# Vivid Seats resale links, from the Impact product catalog.
#
# Vivid publishes its whole event catalog through Impact (Content -> Product
# Catalogs -> "Ticket Feed", ~180,000 rows, refreshed daily), and every row's
# Product URL is a tracked deep link to THAT event with Nick's affiliate ID
# already in it. That is the answer to "make sure we point at the right
# place": match each show at a resale venue to its catalog row by venue and
# date, and store the exact link. No row, no link.
#
# Feed shape (tab-separated, 70 columns, most empty): Product Name (event),
# Product URL (tracked link; the Vivid URL inside carries the date as
# -M-D-YYYY), Text1 = venue, Text2 = city, Text3 = address, Money2 = lowest
# listing price. Fetched over FTP from products.impact.com with
# IMPACT_FTP_USER / IMPACT_FTP_PASS (GitHub secrets). Gzipped, ~10 MB.
#
# Without credentials the pass is skipped with a note; a failed fetch is a
# WARN. Rows keep whatever resaleUrl they had -- nothing is invented.
# ---------------------------------------------------------------------------
VIVID_VENUE_MAP = {
    "Revolution Hall Portland": "Revolution Hall",
    "McMenamins Crystal Ballroom": "Crystal Ballroom",
    "McMenamins Mission Theater": "Mission Theater",
    "Veterans Memorial Coliseum - Portland": "Veterans Memorial Coliseum",
    "Star Theater Portland": "Star Theater",
    "Dantes": "Dante's",
    "The Den - Portland": "The Den",   # 116 SE Yamhill -- NOT Al's Den (McMenamins, SW 12th). Was wrong until 2026-09-16.
    "Hillsboro Ballpark": "Hops Ballpark",
    "The Melody Event Center - The Get Down Music Venue": "The Get Down",
    "Ilani Cowlitz Ballroom": "ilani",
    "Cowlitz Ballroom at Ilani Casino Resort": "ilani",
    "Helium Comedy Club - Portland": "Helium Comedy Club",
}
_VIVID_DATE = re.compile(r"-(\d{1,2})-(\d{1,2})-(\d{4})(?=--|/|$)")
_VIVID_AREA = re.compile(r", (OR|WA) \d{5}")


VIVID_WAITS = (30, 90)   # pauses before tries 2 and 3: it timed out on 4 Seattle builds, Dec 19-31, and each time every resale
                         # link in that city was gone until the next build (Dec 31 2026)


def _vivid_download(user, pw):
    """One try at the catalog. Raises on any connection trouble."""
    import ftplib, gzip, io
    ftp = ftplib.FTP("products.impact.com", timeout=60)
    ftp.login(user, pw)
    # The file lives under a brand folder that the root listing does not
    # show (root lists as empty; found 2026-09-15 by trying the name).
    ftp.cwd("/Vivid-Seats")
    names = ftp.nlst()
    cand = [n for n in names if n.endswith("_IR.txt.gz")] or [n for n in names if "Ticket-Feed" in n]
    if not cand:
        print(f"  WARN: Vivid: no Ticket-Feed file in /Vivid-Seats; saw {names[:8]}")
        ftp.quit()
        return ""
    buf = io.BytesIO()
    ftp.retrbinary("RETR " + cand[0], buf.write)
    ftp.quit()
    raw = buf.getvalue()
    if cand[0].endswith(".gz"):
        raw = gzip.decompress(raw)
    return raw.decode("utf-8", "replace")


def vivid_fetch_feed():
    """The catalog as text, or '' -- never raises."""
    user = os.environ.get("IMPACT_FTP_USER", "").strip()
    pw = os.environ.get("IMPACT_FTP_PASS", "").strip()
    if not (user and pw):
        print("  note: Vivid: IMPACT_FTP_USER/PASS not set; resale pass skipped")
        return ""
    for i, wait in enumerate((0,) + VIVID_WAITS):
        time.sleep(wait)
        try:
            text = _vivid_download(user, pw)
            if i:
                print(f"  note: Vivid: try {i + 1} worked")
            return text
        except Exception as e:
            print(f"  {'WARN' if i == len(VIVID_WAITS) else 'note'}: Vivid: FTP fetch failed (try {i + 1} of {len(VIVID_WAITS) + 1}): {type(e).__name__}: {e}")
    return ""


_VIVID_CITY_TAIL = re.compile(r"\s*(?:-|,|at)?\s*(?:seattle|portland|wa|or|washington|oregon)\s*$")


def _vivid_norm(name, tail=None):
    """Loose venue key so 'Paramount Theatre - Seattle' meets 'Paramount Theatre' and 'Showbox at the
    Market' meets 'The Showbox' only through VIVID_VENUE_MAP (Dec 17 2026: Seattle's big rooms had no
    resale links because the catalog spells them differently)."""
    n = (name or "").lower().replace("&", " and ").replace("theater", "theatre")
    n = re.sub(r"[\u2019'`.]", "", n)
    for _ in range(3):
        n = (tail or _VIVID_CITY_TAIL).sub("", n.strip())
    n = re.sub(r"^the\s+", "", n)
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


VIVID_UNMATCHED = {}   # in-area catalog venues the site doesn't know, with counts (written to the build log)


VIVID_KEEP_DAYS = 3    # how long yesterday's resale links may stand in for a catalog that won't come


def _last_vivid(path):
    """(rooms we don't carry, the day the catalog last came) from a city's leads.json; ({}, "") without one."""
    try:
        old = json.load(open(path, encoding="utf-8"))
        return old.get("vivid") or {}, old.get("vivid_checked") or old.get("checked") or ""
    except Exception:
        return {}, ""


def vivid_keep(shows, old_rows, leads_path, today):
    """The catalog didn't come, even after three tries (Seattle, Dec 31 2026: all three timed out and 520 links were
    gone until a rebuild): the same show keeps the resale link it had, for VIVID_KEEP_DAYS."""
    came = _last_vivid(leads_path)[1]
    try:
        fresh = 0 <= (today - datetime.date.fromisoformat(came)).days <= VIVID_KEEP_DAYS
    except ValueError:
        fresh = False
    key = lambda s: (s.get("venue"), s.get("date"), s.get("title"))
    old = {key(s): s for s in old_rows if s.get("resaleUrl")} if fresh else {}
    # A retitled show still matches when it is the room's only one that day, both times.
    alone = lambda rows: {k for k, c in collections.Counter((s.get("venue"), s.get("date")) for s in rows).items() if c == 1}
    solo = alone(old_rows) & alone(shows)
    by_day = {k[:2]: s for k, s in old.items() if k[:2] in solo}
    n = 0
    for s in shows:
        o = old.get(key(s)) or by_day.get((s.get("venue"), s.get("date")))
        if o and not s.get("resaleUrl"):
            s["resaleUrl"], s["resaleFrom"] = o["resaleUrl"], o.get("resaleFrom", "")
            n += 1
    if n:
        print(f"  WARN: Vivid: catalog didn't come; {n} resale links kept from {came}")
        TM_HEALTH.append({"venue": "Resale ticket list", "kind": "note",
                          "text": f"Vivid's list didn't come; {n} links kept from {came}, dropped after {VIVID_KEEP_DAYS} days."})
    return n


def save_leads(path, today, tm_unknown=None):
    """Rooms ticket sellers list in this city that the site doesn't carry (Dec 31 2026, Nick: "always looking for new
    venues that we may have missed"). These counts only ever reached the build log; venue_hunt.py reads this file."""
    vivid, came = dict(VIVID_UNMATCHED), today.isoformat()
    if not vivid:   # the catalog didn't come tonight: keep the last list, and the day it came
        vivid, came = _last_vivid(path)
    top = lambda c: dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:200])
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"checked": today.isoformat(), "vivid_checked": came, "vivid": top(vivid), "ticketmaster": top(tm_unknown or {})},
                  f, indent=1, ensure_ascii=False)


def vivid_index(feed_text, venue_names, zips=None, places=None):
    """{(venue, date): (tracked_url, lowest_price)} for rows at venues the
    site knows. Pure; used by the suite against a saved sample.

    zips: the city's ZIP prefixes. They decide what is local on their own;
    without them it is Oregon and Washington (Portland). Until Dec 31 2026 the
    OR/WA test ran even with ZIPs, so a city in any other state got no links.
    places: the city's name and state, the words its catalog names end with."""
    lines = feed_text.splitlines()
    if not lines:
        return {}
    hdr = lines[0].split("\t")
    ix = {h: i for i, h in enumerate(hdr)}
    need = ("Product URL", "Text1", "Text3", "Money2")
    if any(k not in ix for k in need):
        print(f"  WARN: Vivid: feed columns changed; missing {[k for k in need if k not in ix]}")
        return {}
    known = set(venue_names)
    loose = {}
    tail = None
    if places:
        tail = re.compile(r"\s*(?:-|,|at)?\s*\b(?:" + "|".join([re.escape(p.lower()) for p in places if p] + ["seattle", "portland", "wa", "or", "washington", "oregon"]) + r")\s*$")
    for k in known:
        loose.setdefault(_vivid_norm(k, tail), set()).add(k)
    VIVID_UNMATCHED.clear()
    out = {}
    for line in lines[1:]:
        cols = line.split("\t")
        if len(cols) <= max(ix[k] for k in need):
            continue
        addr = cols[ix["Text3"]]
        if not zips and not _VIVID_AREA.search(addr):
            continue
        if zips:
            mz = re.search(r", [A-Z]{2} (\d{5})\b", addr)
            if not mz or not mz.group(1).startswith(tuple(zips)):
                continue
        venue = VIVID_VENUE_MAP.get(cols[ix["Text1"]], cols[ix["Text1"]])
        if venue not in known:
            cand = loose.get(_vivid_norm(venue, tail)) or set()
            if len(cand) == 1:
                venue = next(iter(cand))
            else:
                # Portland takes links from all of OR and WA, but a Seattle or Spokane room is no lead for it.
                if not zips and not re.search(r", (?:OR 97|WA 986)\d{2,3}\b", addr):
                    continue
                VIVID_UNMATCHED[cols[ix["Text1"]]] = VIVID_UNMATCHED.get(cols[ix["Text1"]], 0) + 1
                continue
        url = cols[ix["Product URL"]]
        try:
            import urllib.parse
            inner = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("u", [""])[0])
        except Exception:
            inner = ""
        m = _VIVID_DATE.search(inner)
        if not m:
            continue
        date = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
        price = cols[ix["Money2"]].strip()
        key = (venue, date)
        # The artist is the start of the inner path ("kev-herrera-tickets-
        # portland-helium-..."): keep it so a two-show night (Helium's two
        # rooms, a 6:30 and 9:30 at The 1905) links each row to ITS listing,
        # not the cheapest one that night (Sep 17 2026: Kelsey Cook's page
        # carried Kev Herrera's link).
        path = inner.split("vividseats.com/", 1)[-1]
        artist = path.split("-tickets-", 1)[0].replace("-", " ") if "-tickets-" in path else ""
        out.setdefault(key, []).append((url, price, artist))
    # Cheapest first, so a single-listing venue+date behaves as before.
    for key in out:
        out[key].sort(key=lambda t: float(t[1]) if t[1] else 1e9)
    return out


_VIVID_STOP = {"the", "and", "with", "of", "a", "an", "at", "in", "live", "tour", "show", "night", "presents", "feat", "featuring"}


def _vivid_words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in _VIVID_STOP and len(w) > 1}


def vivid_apply(shows, index):
    """Attach resaleUrl / resaleFrom to matched rows. Returns count.

    One listing that night: take it. Several: take the one whose artist
    shares a word with the show title; if none does, attach nothing rather
    than the wrong comedian."""
    n = 0
    for r in shows:
        hits = index.get((r.get("venue"), r.get("date"))) or []
        if not hits:
            continue
        pick = None
        if len(hits) == 1:
            pick = hits[0]
        else:
            tw = _vivid_words(r.get("title"))
            for h in hits:
                if tw & _vivid_words(h[2]):
                    pick = h
                    break
        if pick:
            r["resaleUrl"], r["resaleFrom"] = pick[0], pick[1]
            n += 1
    return n


# ---------------------------------------------------------------------------
# Festivals. festivals.json is Nick's file: one object per festival with the
# poster, dates, link, a line about it, and a day-by-day lineup of sets
# (date, time, artist, venue). Two things come out of it:
#
#   1. Every set becomes an ordinary feed row at its real venue, titled
#      "Artist -- Festival Name" -- the convention that worked for St. Johns
#      Music Fest, where the suffix made it obvious in the feed which shows
#      were the festival. The row carries festival: <slug> so the app can
#      group them. Past sets are dropped like any other past row.
#   2. shows.json carries a "festivals" array (everything but the lineup) so
#      the Festivals view can draw cards without another fetch; the festival
#      page itself loads festivals.json for the full lineup.
# ---------------------------------------------------------------------------
FESTIVALS_FILE = os.path.join(HERE, "festivals.json")


def load_festivals():
    if not os.path.exists(FESTIVALS_FILE):   # a city with none on file yet
        return []
    try:
        with open(FESTIVALS_FILE) as f:
            return [x for x in (json.load(f).get("festivals") or []) if x.get("slug") and x.get("name")]
    except Exception as e:
        print(f"  WARN: festivals.json unreadable: {e}")
        return []


def load_festival_past():
    """Past lineups by series (festival_past.json); {} when it can't be read."""
    try:
        with open(os.path.join(HERE, "festival_past.json"), encoding="utf-8") as f:
            return json.load(f).get("series") or {}
    except Exception as e:
        print(f"  WARN: festival_past.json unreadable: {e}")
        return {}


def festival_rows():
    """Every lineup set as a fresh feed row (no matching against the feed).
    Used by the suite; the build uses festival_apply, which matches first."""
    out = []
    for f in load_festivals():
        for l in f.get("lineup") or []:
            if not (l.get("date") and l.get("artist") and l.get("venue")):
                continue
            out.append(_festival_row(f, l))
    return out


def _festival_row(f, l):
    # The festival's poster is the row's poster unless the set has its own,
    # so a festival day does not land on a blank show page (Nick, Sep 2026).
    return {"title": f"{l['artist']} \u2014 {f['name']}", "venue": l["venue"],
            "neighborhood": l.get("neighborhood") or f.get("neighborhood") or "",
            "address": l.get("address") or "", "date": l["date"], "time": l.get("time") or "",
            "venueUrl": l.get("url") or f.get("url") or "",
            "imageUrl": l.get("imageUrl") or f.get("imageUrl") or "",
            "age": l.get("age") or f.get("age") or "", "festival": f["slug"], "_hand": True,
            **({"price": l["price"]} if l.get("price") else {}),
            **({"contentType": f["contentType"]} if f.get("contentType") else {})}   # a comedy festival's sets


def festival_apply(shows):
    """Fold the lineups into the feed. A set at a venue the site scrapes is
    usually already there -- Portland'5 lists the Schnitz, McMenamins lists
    Crystal -- so adding it blind would double it (St. Johns did not hit
    this only because its rooms are not scraped). For each set: if a row
    exists at that venue on that date whose title shares the artist (same
    overlap rule as the Ticketmaster pass), TAG that row -- festival slug
    and the "-- Festival" suffix -- keeping its poster and ticket link.
    Otherwise add the set as a new row."""
    by = {}
    for r in shows:
        by.setdefault((r.get("date"), r.get("venue")), []).append(r)
    tagged = added = folded = 0
    for f in load_festivals():
        for l in f.get("lineup") or []:
            if not (l.get("date") and l.get("artist") and l.get("venue")):
                continue
            aw = _tm_words(l["artist"])
            hit = None
            for r in by.get((l["date"], l["venue"]), []):
                if r.get("festival"):
                    continue
                rw = _tm_words(r.get("title"))
                ov = len(aw & rw)
                if ov and (ov >= 2 or ov >= max(1, min(len(aw), len(rw))) * 0.6):
                    hit = r
                    break
            if hit is not None:
                hit["festival"] = f["slug"]
                if f.get("contentType") and not hit.get("contentType"):
                    hit["contentType"] = f["contentType"]
                if f["name"].lower() not in (hit.get("title") or "").lower():
                    hit["title"] = f"{hit['title']} \u2014 {f['name']}"
                if not hit.get("time") and l.get("time"):
                    hit["time"] = l["time"]
                tagged += 1
            else:
                row = _festival_row(f, l)
                # A venue that lists the whole festival night as one row
                # titled with the festival's name (McMenamins: "Portland's
                # Folk Festival" at Crystal) is the same night as this set.
                # The SET stays -- it has been in the feed since the lineup
                # went in, so its slug carries the hearts and going marks --
                # and the venue's row is folded into it: dropped, after
                # lending its ticket link and price (Oct 13 2026).
                fw = _tm_words(f["name"])
                for r in list(by.get((l["date"], l["venue"]), [])):
                    if r.get("festival") or r.get("_hand") or not fw or not fw <= _tm_words(r.get("title")):
                        continue
                    for k in ("ticketUrl", "resaleUrl", "resaleFrom", "price", "affiliateUrl"):
                        if r.get(k) and not row.get(k):
                            row[k] = r[k]
                    shows.remove(r)
                    by[(l["date"], l["venue"])].remove(r)
                    folded += 1
                    break
                shows.append(row)
                by.setdefault((row["date"], row["venue"]), []).append(row)
                added += 1
    if tagged or added:
        print(f"  Festivals: {tagged} feed row(s) tagged, {added} set(s) added from festivals.json"
              + (f", {folded} venue row(s) folded into their set" if folded else ""))


def festival_summaries(shows):
    """The festivals array for shows.json: metadata plus counts, no lineup."""
    out = []
    for f in load_festivals():
        lineup = f.get("lineup") or []
        out.append({k: f.get(k, "") for k in ("slug", "name", "edition", "start", "end", "neighborhood", "url", "imageUrl", "blurb", "free")}
                   | {"sets": len(lineup) or len(f.get("schedule") or []), "venues": len({l.get("venue") for l in lineup if l.get("venue")}),
                      "upcoming": sum(1 for r in shows if r.get("festival") == f["slug"]),
                      "acts": len(f.get("bill") or [])}
                   | ({"faces": list(f["photos"].values())[:4]} if f.get("photos") and not f.get("imageUrl") else {}))
    return out


# ---------------------------------------------------------------------------
# The ticker writes itself (Sep 2026). news.json has two kinds of line: the
# ones Nick writes by hand, and the ones the build adds when something
# actually changed -- a venue on the calendar for the first time, a festival
# newly listed, a miracle posted. Auto lines carry "auto": true and a key,
# so the build can add and expire its own without touching Nick's.
#
# The comparison is against news.json's own record of what it has announced,
# not against yesterday's feed, so a venue that briefly drops to zero and
# comes back is not announced twice.
# ---------------------------------------------------------------------------
# The same rule the show page uses (index.html showIsTicketed): a miracle is
# only announced where the site would actually display it. A door venue with
# no advance sale has nothing to hand off, so a stray post there is not news
# (Nick, Sep 2026 -- the ticker advertised one the page was hiding).
_TICKETERS = ("etix", "tixr", "eventbrite", "livenation", "monqui", "rosequarter",
              "portland5", "ticketmaster", "axs.com", "seetickets", "dice.fm",
              "ticketweb", "seatgeek")
_DOOR_VENUES = {"The Wild Hare Saloon", "Starday Tavern", "Laurelthirst Public House", "No Fun", "Tomorrow's Verse",
                "Alberta Street Pub", "Mississippi Pizza", "Havalina", "Music Millennium",
                "Showdown Saloon", "Arbor Beer Lodge", "Dublin Pub", "Twilight Cafe & Bar"}


def _row_is_ticketed(r):
    if r.get("festival"):
        return False
    blob = " ".join(str(r.get(k) or "") for k in ("ticketUrl", "venueUrl", "imageUrl")).lower()
    if r.get("resaleUrl") or any(t in blob for t in _TICKETERS):
        return True
    return r.get("venue") not in _DOOR_VENUES


NEWS_FILE = os.path.join(HERE, "news.json")
NEWS_RUN_DAYS = 14          # default run for an automatic line
VENUE_RUN_DAYS = 7          # a new-venue batch runs a week (Sep 21 2026)


def fetch_show_overrides():
    """slug -> image_url set from the show page (show_overrides_all RPC,
    readable by anyone). Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return {}
    try:
        import urllib.request
        req = urllib.request.Request(f"{url}/rest/v1/rpc/show_overrides_all", data=b"{}",
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.loads(r.read().decode("utf-8")) or []
        return {x["slug"]: x["image_url"] for x in rows if x.get("slug") and x.get("image_url")}
    except Exception as e:
        print(f"  note: poster overrides not fetched ({type(e).__name__})")
        return {}


def fetch_show_edits():
    """slug -> {title, show_time, price, age, link, about} set by a moderator
    on the show page (show_edits_all RPC, readable by anyone). Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return {}
    try:
        import urllib.request
        req = urllib.request.Request(f"{url}/rest/v1/rpc/show_edits_all", data=b"{}",
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.loads(r.read().decode("utf-8")) or []
        return {x["slug"]: x for x in rows if x.get("slug")}
    except Exception as e:
        print(f"  note: show edits not fetched ({type(e).__name__})")
        return {}


# Column in show_edits -> field in the feed row.
_SE_MAP = (("title", "title"), ("show_time", "time"), ("price", "price"),
           ("age", "age"), ("link", "venueUrl"), ("about", "about"))


def apply_show_edits(rows, edits):
    """Moderator edits from the show page. Applied after every scraper,
    Ticketmaster, affiliate and dedupe pass, so they win. The row keeps its
    old address in slugPin (make_slug returns it) and the values it replaced
    in seOrig, so the page can offer Reset. Returns the count."""
    n = 0
    for r in rows:
        sl = make_slug(r)
        e = edits.get(sl)
        if not e:
            continue
        orig = {}
        for col, field in _SE_MAP:
            v = (e.get(col) or "").strip()
            if not v:
                continue
            orig[field] = r.get(field, "")
            r[field] = v
            if field == "time" and r.get("times"):
                orig["times"] = r.pop("times")
            if field == "venueUrl" and r.get("affiliateUrl"):
                orig["affiliateUrl"] = r.pop("affiliateUrl")
            # A moderator link on a ticketing site makes the show ticketed
            # (Miracles on), even at a door room (Dec 3 2026, Bodhi Mojo at
            # The Goodfoot). ticketer_of reads the new venueUrl first.
            if field == "venueUrl":
                orig["ticketer"] = r.get("ticketer")
                r["ticketer"] = ticketer_of(r)
        if orig:
            r["slugPin"] = sl
            r["seOrig"] = orig
            n += 1
    return n


def fetch_show_kinds():
    """slug -> 'music' | 'comedy' | 'other' set by a moderator on the show
    page (show_kinds_all RPC, readable by anyone). Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return {}
    try:
        import urllib.request
        req = urllib.request.Request(f"{url}/rest/v1/rpc/show_kinds_all", data=b"{}",
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.loads(r.read().decode("utf-8")) or []
        return {x["slug"]: x["kind"] for x in rows if x.get("slug") and x.get("kind") in ("music", "comedy", "other")}
    except Exception as e:
        print(f"  note: show kinds not fetched ({type(e).__name__})")
        return {}


def fetch_miracles():
    """Open miracles. ticket_posts is readable by anyone (its select policy
    is `to anon, authenticated using (true)`), so the build reads it with
    the same anon key it uses for submissions. Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return []
    try:
        import urllib.request, urllib.parse
        q = urllib.parse.urlencode({"select": "id,show_slug,quantity,price_type,created_at",
                                    "order": "created_at.desc", "limit": "50"})
        req = urllib.request.Request(f"{url}/rest/v1/ticket_posts?{q}",
                                     headers={"apikey": key, "Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=20) as r:
            posts = json.loads(r.read().decode("utf-8")) or []
        # Dec 15 2026 (Anita: the Bodhi Mojo ticket was taken but the ticker still ran it): subtract
        # tickets already handed off, the same count the site uses (handoff_counts_for_posts).
        ids = [p["id"] for p in posts if p.get("id")]
        if ids:
            req = urllib.request.Request(f"{url}/rest/v1/rpc/handoff_counts_for_posts",
                                         data=json.dumps({"post_ids": ids}).encode(),
                                         headers={"apikey": key, "Authorization": "Bearer " + key,
                                                  "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                done = {x["ticket_post_id"]: int(x.get("handed_off") or 0) for x in (json.loads(r.read().decode("utf-8")) or [])}
            for p in posts:
                p["left"] = max(0, int(p.get("quantity") or 1) - done.get(p.get("id"), 0))
        return posts
    except Exception as e:
        print(f"  note: miracles not fetched for the ticker ({type(e).__name__})")
        return []


def fetch_new_members(since):
    """People who joined since `since`, oldest first, via the new_members RPC
    (SECURITY DEFINER; display name only -- handles stay non-enumerable).
    Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return []
    try:
        import urllib.request
        body = json.dumps({"p_since": since.isoformat()}).encode("utf-8")
        req = urllib.request.Request(f"{url}/rest/v1/rpc/new_members", data=body,
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8")) or []
    except Exception as e:
        print(f"  note: new members not fetched for the ticker ({type(e).__name__})")
        return []


def fetch_ticker_lines():
    """Lines Nick wrote from the header menu (ticker_lines_live RPC, readable
    by anyone). Never raises."""
    url, key = _supabase_public_config()
    if not url or not key:
        return []
    try:
        import urllib.request
        req = urllib.request.Request(f"{url}/rest/v1/rpc/ticker_lines_live", data=b"{}",
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8")) or []
    except Exception as e:
        print(f"  note: ticker lines not fetched ({type(e).__name__})")
        return []


def _venue_line(names):
    """One line for a day's new venues: every name when there are a few,
    otherwise the first three and a count."""
    n = len(names)
    if n <= 3:
        listed = ", ".join(names[:-1]) + " and " + names[-1]
    else:
        listed = ", ".join(names[:3]) + f" and {n - 3} more"
    return f"{n} new venues on the calendar: {listed}."


def _group_running_venue_lines(auto):
    """Fold the per-venue lines already running into one line per day, so a
    ticker written before Sep 17 2026 reads the same as one written after."""
    by_day, rest, names = {}, {}, {}
    for key, item in auto.items():
        if key.startswith("venue:"):
            day = item.get("from") or ""
            by_day.setdefault(day, []).append(item)
            names.setdefault(day, []).append(key[len("venue:"):])
        else:
            rest[key] = item
    for day, items in by_day.items():
        if len(items) == 1:
            rest[[k for k in auto if k.startswith("venue:") and (auto[k].get("from") or "") == day][0]] = items[0]
            continue
        rest["venues:" + day] = {"text": _venue_line(sorted(names[day])), "auto": True,
                                 "key": "venues:" + day, "from": day,
                                 "until": max((i.get("until") or "") for i in items)}
    return rest, {"venue:" + v for day in names for v in names[day] if len(names[day]) > 1}


def update_news(shows, venues, today, path=NEWS_FILE, city=None, far=None):
    far = OUT_OF_TOWN_VENUES if far is None else far   # a city's build names its own faraway rooms
    # Another city's build (Dec 31 2026, Nick: the bar must be "city specific, but not necessarily in users") keeps its
    # own file: its new rooms and free tickets only. Festivals are Portland's list; the welcome line and the lines
    # Nick writes are shared, and the site reads those from Portland's file.
    first = bool(city) and not os.path.exists(path)
    try:
        with open(path) as f:
            news = json.load(f)
    except Exception:
        news = {"items": []}
    items = news.get("items") or []
    hand = [i for i in items if not i.get("auto")]
    auto = {i.get("key"): i for i in items if i.get("auto") and i.get("key")}
    auto, grouped_venues = _group_running_venue_lines(auto)
    seen = set(news.get("announced") or []) | set(auto) | grouped_venues

    live = {}
    for r in shows:
        v = r.get("venue")
        if v:
            live[v] = live.get(v, 0) + 1
    new_lines = {}
    # New venues go up as ONE line per day (Sep 17 2026). A batch of twelve
    # used to write twelve lines, which crowded everything else out for two
    # weeks, and each line's show count froze on the day it was written.
    # Sep 21 2026 (Nick: the venue lines were days old and the new Further
    # Out rooms were buried): a batch runs VENUE_RUN_DAYS, only the newest
    # batch of each kind is on the bar (a newer one retires the older), the
    # Further Out rooms get their own line, and names are listed busiest
    # first so "and N more" hides the small rooms, not the big ones.
    if first:                       # a city's first file: its rooms aren't news, only the next ones are
        seen |= {"venue:" + v for v in live}
    fresh = [v for v in live if "venue:" + v not in seen and "venue:" + v not in grouped_venues]
    fresh.sort(key=lambda v: (-live[v], v))
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    v_until = (today + datetime.timedelta(days=VENUE_RUN_DAYS)).isoformat()
    for kind, names in (("venues", [v for v in fresh if v not in far]),
                        ("far", [v for v in fresh if v in far])):
        if not names:
            continue
        if kind == "far":
            text = ("Further Out: " + (names[0] if len(names) == 1 else _venue_line(names).split(": ", 1)[1].rstrip("."))
                    + " \u2014 new on the calendar. Tap Further Out.")
        elif len(names) == 1:
            n = live[names[0]]
            text = f"New venue: {names[0]} \u2014 {n} show{'s' if n != 1 else ''} on the calendar."
        else:
            text = _venue_line(names)
        new_lines[f"{kind}:{today.isoformat()}:{stamp}"] = {"text": text, "until": v_until, "at": stamp}
        seen |= {"venue:" + v for v in names}        # never announced again
    # Festivals (Sep 22 2026, Nick: Easyfolk stayed on the bar a fortnight
    # after it ended while Northwest Roots, two weeks out, wasn't on it). A
    # festival is on the bar from 30 days before it starts until its last
    # day, then off -- rebuilt every run, not announced once.
    fest_live = set()
    for f in load_festivals():   # a city's build points FESTIVALS_FILE at its own list
        key = "fest:" + f["slug"]
        start, end = f.get("start") or "", f.get("end") or f.get("start") or ""
        if not start or end < today.isoformat() or start > (today + datetime.timedelta(days=30)).isoformat():
            continue
        fest_live.add(key)
        when = ""
        try:
            a = datetime.date.fromisoformat(f["start"])
            when = " " + a.strftime("%b").lstrip() + " " + str(a.day)
            if f.get("end") and f["end"] != f["start"]:
                b = datetime.date.fromisoformat(f["end"])
                when += f"-{b.day}" if b.month == a.month else f" \u2013 {b.strftime('%b')} {b.day}"
        except Exception:
            pass
        new_lines[key] = {"text": f"{'This weekend' if start <= (today + datetime.timedelta(days=6)).isoformat() else 'Coming up'}: {f['name']}{when}. Full lineup on the site.",
                          "until": end, "url": f"#/festival/{f['slug']}"}

    # Miracles: a spare ticket is news only while the show is ahead, so these
    # run until the show rather than a fortnight -- and they link to it. The
    # only ticker lines that are clickable (Nick's call).
    by_slug = {}
    for r in shows:
        sl = make_slug(r)
        if sl:
            by_slug[sl] = r
    mir = fetch_miracles()
    mir_open = set()
    for m in mir:
        sl = (m.get("show_slug") or "").strip()
        if m.get("left", 1) > 0 and m.get("price_type") == "free":
            mir_open.add("miracle:" + sl)
        if m.get("left", 1) <= 0:
            continue                                   # every ticket on it has been handed off
        row = by_slug.get(sl)
        key = "miracle:" + sl
        if not row or key in seen or (row.get("date") or "") < today.isoformat():
            continue
        if not _row_is_ticketed(row):
            continue                                   # the page would not show it
        if m.get("price_type") != "free":
            continue                                   # free only since Sep 17 2026; older face-value posts are not advertised
        n = int(m.get("left", m.get("quantity") or 1) or 1)
        new_lines[key] = {"text": f"Miracle: {n} free ticket{'s' if n != 1 else ''} for {row.get('title','a show')} at {row.get('venue','')}.",
                          "url": f"#/show/{sl}", "until": row["date"]}

    # Welcome line (Sep 18 2026, Nick's shape): ONE rolling line naming the
    # newest members -- everyone who joined in the last 7 days, newest first,
    # six by name and "and N more" past that. Rewritten on every build, so a
    # new joiner appears at the front and a week-old one drops off; the line
    # vanishes when nobody has joined in a week. Keyed by its window so the
    # announced-once rule never freezes it.
    members = [] if city else [m for m in fetch_new_members(datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7))
               if (m.get("display_name") or "").strip()]
    members.sort(key=lambda m: m.get("joined_at") or "", reverse=True)
    for k in [k for k in auto if str(k).startswith("member")]:
        del auto[k]                                        # yesterday's line; rebuilt below
    if members:
        names = [m["display_name"].strip() for m in members]
        shown, extra = names[:6], len(names) - 6
        if len(shown) == 1:
            who = shown[0]
        else:
            who = ", ".join(shown[:-1]) + " and " + shown[-1]
        if extra > 0:
            who = ", ".join(shown) + f" and {extra} more"
        new_lines["members:rolling"] = {"text": f"Welcome {who} to Rain Or Shows.", "until": today.isoformat()}

    # Lines written from the header menu (Sep 18 2026). Rewritten every build
    # from the database so a deleted line leaves and the end date is honoured;
    # keyed "hand:<id>" so the page shows a line once even when it reads both.
    for k in [k for k in auto if str(k).startswith("hand:")]:
        del auto[k]
    for t in ([] if city else fetch_ticker_lines()):
        if t.get("id") and (t.get("text") or "").strip():
            new_lines["hand:" + t["id"]] = {"text": t["text"].strip(), "until": t.get("run_until") or today.isoformat()}

    until = (today + datetime.timedelta(days=NEWS_RUN_DAYS)).isoformat()
    for key, val in new_lines.items():
        line = {"text": val} if isinstance(val, str) else dict(val)
        auto[key] = {"text": line["text"], "auto": True, "key": key,
                     "from": today.isoformat(), "until": line.get("until") or until}
        if line.get("at"):
            auto[key]["at"] = line["at"]
        if line.get("url"):
            auto[key]["url"] = line["url"]
    # Venue lines: newest batch of each kind only, and never past a week.
    for prefix in (("venues:", "venue:"), ("far:",)):
        ks = [k for k in auto if str(k).startswith(prefix)]
        ks.sort(key=lambda k: (auto[k].get("from") or "", auto[k].get("at") or "", k))
        for k in ks[:-1]:
            del auto[k]
        for k in ks[-1:]:
            cap = (datetime.date.fromisoformat(auto[k]["from"]) + datetime.timedelta(days=VENUE_RUN_DAYS)).isoformat()
            if (auto[k].get("until") or "9999") > cap:
                auto[k]["until"] = cap
    # A miracle line lives only while a ticket on it is still open (Dec 15 2026). Only when the
    # fetch worked: a failed fetch returns nothing and must not wipe the running lines.
    if mir:
        for k in [k for k in auto if str(k).startswith("miracle:") and k not in mir_open]:
            del auto[k]
    # A festival line lives exactly while its festival does (see above).
    for k in [k for k in auto if str(k).startswith("fest:") and k not in fest_live]:
        del auto[k]
    kept = [i for i in auto.values() if (i.get("until") or "9999") >= today.isoformat()
            # Miracles went free-only Sep 17 2026: retire any face-value line already running.
            and not (str(i.get("key", "")).startswith("miracle:") and "at face value" in (i.get("text") or ""))]
    news["items"] = hand + sorted(kept, key=lambda i: i.get("from", ""), reverse=True)
    news["announced"] = sorted(seen | set(auto))
    with open(path, "w") as f:
        json.dump(news, f, indent=1, ensure_ascii=False)
    if new_lines:
        _s = [v if isinstance(v, str) else v["text"] for v in list(new_lines.values())[:3]]
        print(f"  News: {len(new_lines)} new line(s): " + "; ".join(_s))
    return len(new_lines)


# Site-wide safety net for the Oct 21 2026 "educated guess" rule (Dec 8 2026:
# The Get Down Funk Collective at Laurelthirst showed 6 AM a second time).
# No room on the site starts a show between 3 and 9 in the morning; a start
# there is a venue typing "am" for "pm" (or a timezone slip), so it is read
# as the evening. 9 AM and later stays -- brunches, Breakfast with Santa,
# kids' matinees are real; midnight-2 AM stays -- late sets are real.
# Runs before moderator show edits, so a hand fix always wins.
def fix_dawn_times(shows):
    n = 0
    for s in shows:
        m = re.match(r"^(\d{1,2}):(\d{2}) AM$", (s.get("time") or "").strip())
        if m and 3 <= int(m.group(1)) <= 8:
            new = "%d:%s PM" % (int(m.group(1)), m.group(2))
            print(f"  dawn time: {s.get('title')!r} @ {s.get('venue')} {s.get('date')} {s['time']} -> {new}")
            s["time"] = new
            n += 1
    return n


def main():
    shows, health = [], {}
    if os.path.exists(MANUAL):
        try:
            _m = json.load(open(MANUAL))
            shows = _m.get("shows", [])
            health = _m.get("_health") or {}
        except Exception as e:
            print(f"manual_shows.json unreadable: {e}")
    # The submissions line: shows venues and people sent in, reviewed and
    # approved. They join the scrape here and go through the same dedupe,
    # so a submitted show that the scraper also found collapses to one row.
    # Fill-only rows sit out until every other source (submissions, festivals,
    # Ticketmaster) has placed its rows; see apply_fill_only.
    shows, _fill = split_fill_only(shows)
    shows = fold_submissions(shows, fetch_approved_submissions())
    shows += [dict(s) for s in ONLINE_SHOWS]
    festival_apply(shows)
    # Any row missing its neighborhood or address gets them from VENUE_INFO
    # when the venue is on file -- a submission for a known room, or a room
    # added to the file after the show came in (Old Market Pub, Sep 2026).
    try:
        _vi = _sv().VENUE_INFO
        for r in shows:
            info = _vi.get(r.get("venue") or "")
            if info:
                if not (r.get("neighborhood") or "").strip(): r["neighborhood"] = info[0]
                if not (r.get("address") or "").strip(): r["address"] = info[1]
    except Exception as e:
        print(f"  WARN: venue fill skipped: {type(e).__name__}: {e}")

    # Ticketmaster: backfill what the scrape left blank, and add what it
    # missed at venues the site covers. See the block above.
    _pac = datetime.timezone(datetime.timedelta(hours=-8))
    _today = datetime.datetime.now(_pac).date()
    # Out of town (Sep 21 2026, Nick): Eugene's big rooms. A second, small
    # radius around downtown Eugene; only venues in VENUE_INFO / TM_VENUE_MAP
    # are kept, so the rest of Lane County's listings count as "uncovered" in
    # the log and nowhere else. Every pull is guarded (tm_fetch_guarded): a
    # failed or shrunken pull falls back to the last good one.
    _pulls = [("portland|music", {}), ("portland|comedy", {"classification": "comedy"})]
    for _area, _ll, _rad in OUT_OF_TOWN_TM_AREAS:
        _pulls += [(_area.lower() + "|music", {"latlong": _ll, "radius": _rad}),
                   (_area.lower() + "|comedy", {"classification": "comedy", "latlong": _ll, "radius": _rad})]
    _tm_events = tm_fetch_guarded(_today, _pulls)
    _unc = {}
    if _tm_events:
        _m, _a, _unc = tm_apply(shows, _tm_events, _today)
        _u = ", ".join(f"{v} ({c})" for v, c in _unc.most_common(15))
        print(f"  Ticketmaster: {len(_tm_events)} events -> {_m} matched, {_a} added"
              + (f"; {sum(_unc.values())} at venues not covered: {_u}" if _unc else ""))
    if _fill:
        _fa = apply_fill_only(shows, _fill)
        print(f"  Fill-only: {_fa} of {len(_fill)} row(s) added on open dates "
              f"({', '.join(sorted({r.get('venue','') for r in _fill}))})")

    # Vivid Seats: exact resale links from the Impact catalog. See the block
    # above. Runs after Ticketmaster so TM-added rows can match too.
    # A Ticketmaster id that starts with Z is a resale-marketplace listing,
    # an echo of a show sold somewhere else (Etix, the venue's own site).
    # Its page is often empty, so it is no place to send a Tickets button
    # (Sep 17 2026 -- Nick: "ticket links aren't working" at Helium; 63 rows
    # in the feed had one). Point those rows at the venue's own site instead
    # and keep no ticket link; Vivid handles resale.
    # Poster overrides set from the show page by a moderator (Sep 18 2026):
    # applied after every other source, so they win and survive the scrape.
    _ov = fetch_show_overrides()
    if _ov:
        _n = 0
        for r in shows:
            u = _ov.get(make_slug(r))
            if u and r.get("imageUrl") != u:
                r["imageUrl"] = u; _n += 1
        print(f"  Posters: {_n} override(s) applied")
    # Show kinds (Dec 14 2026): comedy rooms, comedians known in either
    # city, Ticketmaster's classification, drag, dance parties, talks. Writes
    # contentType only where it is blank; the moderator pass below still wins.
    _nk = show_kinds(shows, others=kind_context(HERE, "portland"))
    if _nk:
        print(f"  Show kinds: {dict(_nk)}")
    # Music / Comedy / Not music, set by a moderator on the show page (Sep 22
    # 2026). Wins over every classifier; "music" is written out so the page's
    # title sniff can't re-file it.
    _kinds = fetch_show_kinds()
    if _kinds:
        _n = 0
        for r in shows:
            k = _kinds.get(make_slug(r))
            if k and r.get("contentType") != k:
                r["contentType"] = k; _n += 1
        print(f"  Show kinds: {_n} moderator override(s) applied")

    shows = drop_wrong_rows(shows)
    shows = drop_last_year_rows(shows, ARCHIVE, datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8))).date())
    shows = drop_non_shows(shows)
    link_audit(shows)
    _fixed = tm_resale_links(shows)
    print(f"  Out of town: {mark_out_of_town(shows)} show(s) at {len(OUT_OF_TOWN_VENUES)} far rooms")
    print(f"  Reserve by email: {apply_reserve_emails(shows)} show(s)")
    _tk, _af = apply_ticketers(shows)
    print(f"  Ticketers: {_tk} of {len(shows)} shows sell through a known agent; {_af} affiliate link(s)")
    affiliate_audit(shows)
    if _fixed:
        print(f"  Ticketmaster: {_fixed} resale-only links replaced with the venue's own page")

    _vf = vivid_fetch_feed()
    if _vf:
        _vi = vivid_index(_vf, {r.get("venue") for r in shows})
        _vn = vivid_apply(shows, _vi)
        print(f"  Vivid: {len(_vi)} Portland-area events in the catalog -> {_vn} rows linked")
        _top = sorted(VIVID_UNMATCHED.items(), key=lambda kv: -kv[1])[:25]
        if _top:
            print("  Vivid venues we don't carry (top): " + "; ".join(f"{k} {v}" for k, v in _top))
    elif os.environ.get("IMPACT_FTP_USER"):
        try:
            vivid_keep(shows, json.load(open(OUT, encoding="utf-8")).get("shows", []), os.path.join(HERE, "og", "leads.json"), _today)
        except Exception as e:
            print(f"  Vivid keep skipped ({type(e).__name__}: {e})")
    try:
        save_leads(os.path.join(HERE, "og", "leads.json"), _today, _unc)
    except Exception as e:
        print(f"  Leads skipped ({type(e).__name__}: {e})")

    # drop past shows
    # Drop past shows using US Pacific time (venues' local zone), not the
    # GitHub runner's UTC clock, (no grace buffer) so a show
    # disappears at Pacific midnight the night it ends.
    pacific = datetime.timezone(datetime.timedelta(hours=-8))
    today_pacific = datetime.datetime.now(pacific).date()
    cutoff = today_pacific.isoformat()
    # Accumulate past shows into the append-only archive BEFORE the live
    # feed drops them. Live feed (shows.json) is unchanged by this step.
    #
    # Sourced from BOTH manual_shows.json and the PREVIOUS shows.json, because
    # manual_shows alone silently loses most of them. CI runs scrape_venues.py
    # first, and the scraper rewrites manual_shows.json keeping only today
    # forward -- so by the time this runs, a show from a HEALTHY scraper is
    # already gone and never reaches the archive. The only past shows left in
    # the file are hand-added ones and the stale entries a BROKEN scraper
    # retains, which is why the archive was 218 rows of Barrel Room, Hawthorne,
    # Main Street and Pioneer Courthouse Square -- the dead sources -- while
    # every Laurelthirst and Holocene show that ever happened vanished.
    #
    # The previous shows.json is exactly the last known-good feed and still
    # holds yesterday's shows at this point, so it closes the gap. Merging is
    # safe: archive_past_shows is add-only and dedupes on slug, so a show
    # present in both sources archives once.
    _prev_feed = []
    if os.path.exists(OUT):
        try:
            _prev_feed = json.load(open(OUT)).get("shows", [])
        except Exception as e:
            print(f"  archive: previous shows.json unreadable ({e}); "
                  f"archiving from manual_shows.json only")
    # A show is archived on the DAY it happens, not the morning after (Sep 18
    # 2026). Ticketmaster-added rows can leave the feed the evening of the
    # show, so a next-morning archive never saw them: Sep 17 archived 32 rows
    # of the day's ~35, and none of Helium's. Add-only and slug-deduped, so a
    # row archived today while still in the feed costs nothing.
    _pinned = [s for s in _prev_feed if s.get("slugPin") and s.get("date", "") <= cutoff]
    _past = _pinned + [s for s in shows if s.get("date", "") <= cutoff]
    _seen_past = {(s.get("venue", ""), s.get("date", ""), s.get("title", "")) for s in _past}
    for s in _prev_feed:
        if s.get("date", "") > cutoff:
            continue
        k = (s.get("venue", ""), s.get("date", ""), s.get("title", ""))
        if k in _seen_past:
            continue
        _seen_past.add(k)
        _past.append(s)
    _archive_gen = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    archive_past_shows(_past, _archive_gen)
    shows = [s for s in shows if s.get("date", "") >= cutoff]

    # Sanitize titles: strip HTML tags + decode entities at build time.
    for s in shows:
        if s.get("title"):
            s["title"] = clean_title(s["title"])

    shows = fix_moved_shows(shows)

    # Derive the age restriction from the (already sanitized) title. Additive:
    # a show with no age information gets "", meaning UNKNOWN, and the title
    # itself is left exactly as-is so slugs stay stable. A source that ever
    # supplies a real age field wins over the title-derived guess.
    #
    # Precedence, most specific first:
    #   1. an age the scraper supplied for THIS show
    #   2. an age stated in THIS show's title
    #   3. the venue's unconditional house policy (VENUE_AGE_DEFAULT)
    # The venue default is last on purpose: a house that is normally 21+ but
    # advertises a given show as all-ages must not have that overwritten.
    for s in shows:
        if not (s.get("age") or "").strip():
            s["age"] = detect_age(s.get("title", ""))
        if not (s.get("age") or "").strip():
            s["age"] = VENUE_AGE_DEFAULT.get(s.get("venue", ""), "")

    apply_title_renames(shows)
    apply_act_adds(shows)
    shows = prefer_venue_feed(shows)
    deduped, time_collisions = dedupe_shows(shows)
    _n_am = fix_dawn_times(deduped)
    if _n_am:
        print(f"  Dawn times: {_n_am} start(s) between 3 and 9 AM read as PM")
    _se = fetch_show_edits()
    if _se:
        print(f"  Show edits: {apply_show_edits(deduped, _se)} moderator edit(s) applied")
    _kept = pin_renamed_slugs(deduped, _prev_feed)
    if _kept:
        print(f"  Renamed shows kept their address: {_kept}")
    # Sold out (Sep 25 2026): venue pages flagged theirs while scraping; this
    # catches the rest -- Ticketmaster rows, Monqui's Etix links, and titles
    # that say it.
    try:
        _n_sold = _sv().mark_sold_out(deduped)
        print(f"  Sold out: {sum(1 for s in deduped if s.get('soldOut'))} show(s) marked")
    except Exception as e:
        print(f"  WARN: sold-out pass skipped ({type(e).__name__}: {e})")
    deduped.sort(key=lambda s: (s["date"], s.get("venue",""), s.get("title","")))
    for i, s in enumerate(deduped, 1):
        s["id"] = i

    validate(deduped)

    # Surface same title/venue/date rows that differ only by time. These are
    # NOT auto-merged blindly here: the first row is kept, but each conflict
    # is reported so a human can confirm they are not two distinct shows.
    if time_collisions:
        print(f"WARNING: {len(time_collisions)} same-day time collision(s) (kept first, flagged):")
        for ti, ve, da, t_old, t_new in time_collisions:
            print(f"  FLAG: {ti!r} @ {ve!r} {da} kept-time={t_old!r} dropped-time={t_new!r}")

    # Layer 1: refuse to publish a catastrophically degraded feed. Checked
    # BEFORE the write so the last good shows.json survives a bad build.
    check_shape(deduped)
    _fatal = guard_build(deduped, OUT)
    if _fatal:
        print("::error::BUILD GUARD FAILED - shows.json NOT written, last good feed left in place")
        for f in _fatal:
            print(f"  FATAL: {f}")
        sys.exit(1)
    print(f"Build guard OK: {len(deduped)} shows >= floor {MIN_TOTAL_SHOWS}")

    out = {
        "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": "Scraped from venue calendars + hand-added listings",
        "shows": deduped,
        # Every venue the site knows -- name, neighborhood, address -- whether
        # or not it has a show this week. The submit form suggests from this
        # list (a room that has gone quiet is exactly one someone might send a
        # show for) and fills neighborhood/address when the name matches.
        # Feed venues are unioned in so a submitted venue with no VENUE_INFO
        # row still appears once it has a show.
        "venues": _venue_directory(deduped),
        # Feed health (Sep 24 2026): venues the safety net is holding, gone
        # dark, or loading empty, plus Ticketmaster pulls served from the
        # cache. Moderators see it in the bookmark menu; nobody else does.
        "health": {"checked": health.get("checked", ""),
                   "items": list(health.get("items") or []) + TM_HEALTH},
    }
    # Strip internal-only keys (leading underscore, e.g. the scraper's _hand
    # retention flag) so they never reach the public feed.
    if isinstance(out, dict) and "shows" in out:
        # Drop internals and empty-string fields the client never reads --
        # contentType only means something when it is set.
        out["shows"] = [{k: v for k, v in s.items()
                         if not k.startswith("_") and not (k == "contentType" and not v)
                         and not (k == "actsV" and not v)}
                        for s in out["shows"]]
        try:
            stamp_acts_first_seen(out["shows"], OUT)
        except Exception as e:
            print(f"  Act keys skipped ({type(e).__name__}: {e})")
        try:   # shows whose calendar gave no picture: their own page, the room's page... (posters.py)
            import posters
            from zoneinfo import ZoneInfo as _ZP
            posters.fill(out["shows"], os.path.join(HERE, "og", "posters.json"),
                         datetime.datetime.now(_ZP("America/Los_Angeles")).date())
        except Exception as e:
            print(f"  WARN: posters skipped ({type(e).__name__}: {e})")
        out["festivals"] = festival_summaries(out["shows"])
        try:
            from zoneinfo import ZoneInfo as _ZI
            mark_pick_candidates(out["shows"], datetime.datetime.now(_ZI("America/Los_Angeles")).date())
        except Exception as e:
            print(f"  Picks skipped ({type(e).__name__}: {e})")
        # Portland's date, not the runner's: GitHub's clock is UTC, so a build
        # after 5 PM Pacific stamped tomorrow's date and the day's Welcome
        # line (from = until = that date) sat hidden all evening (Sep 21 2026).
        from zoneinfo import ZoneInfo
        update_news(out["shows"], out.get("venues") or [], datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date())
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    venues = len(set(s.get("venue","") for s in deduped))
    print(f"Wrote {len(deduped)} shows across {venues} venues to shows.json")
    # Artist audit (Sep 21 2026): which act each Listen button would search
    # for, with the names that still look like a series label, a venue or a
    # whole bill. Same resolver the site runs (sampler/artist-resolver.js).
    try:
        import subprocess
        r = subprocess.run(["node", os.path.join(HERE, "sampler", "artist-audit.js"), OUT],
                           capture_output=True, text=True, timeout=60)
        print((r.stdout or r.stderr or "").rstrip() or "  Artist audit: no output")
    except Exception as e:
        print(f"  Artist audit skipped ({type(e).__name__})")
    write_clean_urls(out["shows"], out.get("venues") or [])
    write_story_pages()


# ---------------------------------------------------------------------------
# Clean URLs: a real page per show and per venue, so links unfurl.
#
# The app lives at /#/show/<slug>. Everything after the # never reaches a
# server, so a pasted link previews as the homepage -- generic title, no
# poster. /show/<slug>/index.html is a real 200: the show's title, the
# poster as og:image, one line of description -- and a script that opens
# the app at the show. Nobody sees the shell; link previews and search
# engines do. Same for /venue/<slug>/.
#
# Regenerated every build from the feed plus the archive (permanent show
# pages outlive the feed). The directories are cleared first so a show that
# is gone from both stops having a page. ~1.2 KB each; git stores a new blob
# only when a page's content changes, which is rarely.
# ---------------------------------------------------------------------------
SHOW_PAGES = os.path.join(HERE, "show")
VENUE_PAGES = os.path.join(HERE, "venue")
SITE = "https://rainorshows.com"
DEFAULT_OG_IMAGE = SITE + "/logo_share.png"   # square, so Facebook draws the small logo card (Nick prefers it, Sep 19 2026); a show with a poster still gets its poster


# ---------------------------------------------------------------------------
# Share cards: /og/<slug>.jpg, 1200x630, for upcoming shows.
#
# Facebook crops og:image to ~1.91:1 and scales it up, so a tall or small
# poster previewed as a blurry, zoomed-in slice (Doom Gong, Sep 21 2026).
# A card puts the WHOLE poster, uncropped, over a blurred, darkened copy of
# itself filling the frame, so any poster shape reads cleanly.
#
# Kept small on purpose (the repo is the host): only shows in the next
# OG_DAYS, and only posters that need it -- one already wide (>= 1.6:1) and
# big (>= 1000px) is used as-is. og/index.json remembers each poster URL's
# verdict, so a poster is downloaded once, not nightly. Cards for shows that
# have passed are deleted. Any failure falls back to the raw poster URL.
# ---------------------------------------------------------------------------
OG_DIR = os.path.join(HERE, "og")
OG_DAYS = 30
POSTED = os.path.join(OG_DIR, "posted.json")  # slugs posted to Facebook
OG_W, OG_H = 1200, 630


def _og_card(im):
    from io import BytesIO
    from PIL import Image, ImageFilter, ImageEnhance, ImageOps
    bg = ImageOps.fit(im, (OG_W, OG_H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(28))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    fg = im.copy()
    fg.thumbnail((OG_W, OG_H), Image.LANCZOS)          # never upscales
    if fg.width < OG_W * 0.6 and fg.height < OG_H * 0.6:
        # tiny poster: scale up to a readable size rather than a stamp
        k = min(OG_W * 0.8 / fg.width, OG_H * 0.9 / fg.height)
        fg = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    bg.paste(fg, ((OG_W - fg.width) // 2, (OG_H - fg.height) // 2))
    out = BytesIO()
    bg.save(out, "JPEG", quality=75, optimize=True, progressive=True)
    return out.getvalue()


def _needs_card(im):
    return not (im.width / max(1, im.height) >= 1.6 and im.width >= 1000)


def _poster_bytes(sess, src):
    """Fetch a poster for a share card, trying harder than one plain GET.

    Dec 7 2026: ~27 posters a day failed (Max McNown at the Coliseum, a
    Webflow CDN file), so the show page pointed Facebook at the venue's own
    file and the TONIGHT post went up with a blank picture. Tries: plain,
    with the venue site as Referer, then Chrome's handshake (curl_cffi)."""
    from urllib.parse import urlsplit, quote, urlunsplit
    from io import BytesIO
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None          # big posters are fine; we downscale
    try:
        import pillow_avif  # noqa: F401  AVIF posters
    except Exception:
        pass
    u = urlsplit(src)
    safe = urlunsplit(u._replace(path=quote(u.path, safe="/%:@!$&'()*+,;=~")))
    ref = f"{u.scheme}://{u.netloc}/"
    errs = []
    tries = [(safe, {}), (safe, {"Referer": ref, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})]
    for url, hdr in tries:
        try:
            r = sess.get(url, timeout=25, headers=hdr)
            r.raise_for_status()
            Image.open(BytesIO(r.content)).verify()
            return r.content
        except Exception as ex:  # noqa: BLE001
            errs.append(f"{type(ex).__name__}")
    try:
        from curl_cffi import requests as cr
        r = cr.get(safe, impersonate="chrome", timeout=25, headers={"Referer": ref})
        r.raise_for_status()
        Image.open(BytesIO(r.content)).verify()
        return r.content
    except Exception as ex:  # noqa: BLE001
        errs.append(f"cffi {type(ex).__name__}")
    raise RuntimeError(" / ".join(errs))


def build_og_cards(shows, keep_rows=()):
    """Render share cards for upcoming shows, plus any past show that went out
    as a Facebook post (keep_rows). Returns {slug: public_url}."""
    import hashlib
    try:
        import requests
        from io import BytesIO
        from PIL import Image, ImageOps
    except Exception as e:
        print(f"WARN: share cards skipped ({e})")
        return {}
    os.makedirs(OG_DIR, exist_ok=True)
    idx_path = os.path.join(OG_DIR, "index.json")
    try:
        idx = json.load(open(idx_path))      # slug -> {"src": url, "card": bool}
    except Exception:
        idx = {}
    today = datetime.date.today()
    last = (today + datetime.timedelta(days=OG_DAYS)).isoformat()
    want = {}
    for s in shows:
        d = s.get("date") or ""
        img = (s.get("imageUrl") or "").strip()
        slug = make_slug(s)
        if slug and img.startswith("http") and today.isoformat() <= d <= last:
            want[slug] = img
    # Shows already posted to Facebook keep their card for good (Dec 13 2026,
    # Nick): once a show passed, its card was pruned and the page fell back to
    # the venue's own poster URL, which Facebook can't load, so old posts lost
    # their pictures.
    for s in keep_rows:
        img = (s.get("imageUrl") or "").strip()
        slug = make_slug(s)
        if slug and img.startswith("http"):
            want.setdefault(slug, img)
    made = kept = asis = failed = 0
    urls, new_idx = {}, {}
    sess = requests.Session()
    sess.headers["User-Agent"] = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
    for slug, src in want.items():
        path = os.path.join(OG_DIR, slug + ".jpg")
        e = idx.get(slug)
        # Every show with a poster gets a self-hosted JPEG (Nov 26 2026): Facebook
        # wouldn't show some posters straight from venue sites (AVIF/WebP files,
        # hotlink blocks), so link previews came up with no picture.
        if not (isinstance(e, dict) and e.get("src") == src and e.get("card") and os.path.exists(path)):
            try:
                im = ImageOps.exif_transpose(Image.open(BytesIO(_poster_bytes(sess, src)))).convert("RGB")
                if _needs_card(im):
                    with open(path, "wb") as f:
                        f.write(_og_card(im))
                    e = {"src": src, "card": True}
                    made += 1
                else:
                    cp = ImageOps.fit(im, (1200, 630), Image.LANCZOS)  # wide already; light crop
                    buf = BytesIO()
                    cp.save(buf, "JPEG", quality=85, optimize=True, progressive=True)
                    with open(path, "wb") as f:
                        f.write(buf.getvalue())
                    e = {"src": src, "card": True, "copy": True}
                    made += 1
            except Exception as ex:  # noqa: BLE001
                failed += 1
                if failed <= 12:
                    print(f"  share card failed {slug}: {type(ex).__name__} {str(ex)[:120]} ({src[:100]})")
                continue          # not recorded: retried next build
        elif e.get("card"):
            kept += 1
        new_idx[slug] = e
        if e.get("card"):
            v = hashlib.sha1(src.encode()).hexdigest()[:8]
            urls[slug] = f"{SITE}/og/{slug}.jpg?v={v}"
        else:
            asis += 1
    # prune cards for shows no longer upcoming / no longer needing one
    for fn in os.listdir(OG_DIR):
        if fn.endswith(".jpg") and fn[:-4] not in urls:
            os.remove(os.path.join(OG_DIR, fn))
    with open(idx_path, "w") as f:
        json.dump(new_idx, f, indent=0, sort_keys=True)
    print(f"Share cards: {made} rendered, {kept} unchanged, {asis} poster already fits, "
          f"{failed} failed, {len(urls)} cards live (next {OG_DAYS} days)")
    return urls


def _venue_slug(name):
    return re.sub(r"\s+", "-", _norm_key(name)).strip("-")


def _esc(x):
    return _html.escape(x or "", quote=True)


def _shell(title, desc, image, canonical, app_hash):
    """One clean-URL page. og:* for previews, a script for people."""
    dims = ("<meta property=\"og:image:width\" content=\"1200\">"
            "<meta property=\"og:image:height\" content=\"630\">") if "/og/" in (image or "") else ""
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{_esc(title)}</title>"
            f"<meta name=\"description\" content=\"{_esc(desc)}\">"
            f"<link rel=\"canonical\" href=\"{_esc(canonical)}\">"
            f"<meta property=\"og:type\" content=\"website\">"
            f"<meta property=\"og:site_name\" content=\"Rain Or Shows\">"
            f"<meta property=\"og:title\" content=\"{_esc(title)}\">"
            f"<meta property=\"og:description\" content=\"{_esc(desc)}\">"
            f"<meta property=\"og:image\" content=\"{_esc(image)}\">"
            f"{dims}"
            f"<meta property=\"og:url\" content=\"{_esc(canonical)}\">"
            f"<meta name=\"twitter:card\" content=\"{'summary_large_image' if image != DEFAULT_OG_IMAGE else 'summary'}\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            # Keep ?ref=... on the way through (Sep 22 2026: per-post sign-up tracking).
            f"<script>location.replace({json.dumps(SITE + '/')} + location.search + {json.dumps(app_hash)});</script>"
            "</head><body style=\"font-family:Georgia,serif;background:#2f5a4a;color:#f3ead7;padding:24px\">"
            f"<p>{_esc(title)}</p><p>{_esc(desc)}</p>"
            f"<p><a style=\"color:#f3ead7\" href=\"{_esc(SITE + '/' + app_hash)}\">Open on Rain Or Shows</a></p>"
            "</body></html>")


def _show_desc(s):
    bits = []
    try:
        d = datetime.date.fromisoformat(s.get("date", ""))
        bits.append(d.strftime("%A, %B %-d"))
    except Exception:
        if s.get("date"):
            bits.append(s["date"])
    if s.get("time"):
        bits.append(s["time"])
    where = s.get("venue", "")
    if s.get("neighborhood"):
        where += f", {s['neighborhood']}"
    if where:
        bits.append(where)
    if s.get("age") == "all-ages":
        bits.append("All ages")
    elif s.get("age"):
        bits.append(s["age"])
    return " \u00b7 ".join(bits)


# Inside og/ (Sep 23 2026): the nightly workflow already saves og/, so the
# pages publish without touching the workflow file. Share links read
# rainorshows.com/og/story/<slug>/ (the og cleanup only removes top-level .jpg
# cards, never this folder).
STORY_PAGES = os.path.join(HERE, "og", "story")


def _story_rpc(name, body):
    url, key = _supabase_public_config()
    if not url or not key:
        return None
    import urllib.request
    req = urllib.request.Request(
        url + "/rest/v1/rpc/" + name, data=json.dumps(body).encode(), method="POST",
        headers={"apikey": key, "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def _story_desc(body):
    """The first ~180 characters of a story's text, markdown marks removed."""
    for b in body or []:
        if b.get("type") == "text" and (b.get("md") or "").strip():
            t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", b["md"])
            t = re.sub(r"^\s*(?:##\s+|>\s?)", "", t, flags=re.M)
            t = re.sub(r"[*_`]+", "", t)
            t = re.sub(r"\s+", " ", t).strip()
            return (t[:177].rsplit(" ", 1)[0] + "\u2026") if len(t) > 180 else t
    return "Liner Notes on Rain Or Shows"


def is_history_story(title):
    """Titled "Today in <city> Live Music History": it lives in On This Day, not Liner Notes (srIsHist in index.html)."""
    return bool(re.match(r"\s*(today|(on )?this day) in\b.*\bmusic history\b", title or "", re.I))


def write_story_pages(rpc=None):
    """A share page per published Liner Notes story (Sep 23 2026): og/story/<slug>/
    so a shared link previews with the story's title, opening lines and cover
    photo, then opens the story. Read with the anon key -- only what the public
    can already read (published stories, once Liner Notes is public). Never
    fatal: a Supabase blip keeps last night's pages."""
    import shutil
    rpc = rpc or _story_rpc
    try:
        rows = rpc("stories_list", {}) or []
    except Exception as e:
        print(f"  WARN: story pages: list failed: {type(e).__name__}: {e}; keeping last pages")
        return 0
    rows = [r for r in rows if r.get("status") == "published" and r.get("slug")]
    shutil.rmtree(STORY_PAGES, ignore_errors=True)
    os.makedirs(STORY_PAGES, exist_ok=True)
    n = 0
    for r in rows:
        slug = r["slug"]
        if not re.fullmatch(r"[a-z0-9-]{1,90}", slug):
            continue
        body = []
        try:
            full = rpc("story_get", {"p_key": slug}) or []
            body = (full[0].get("body") if full else []) or []
        except Exception:
            pass
        title = f"{r.get('title') or 'Liner Notes'} \u2014 {'' if is_history_story(r.get('title')) else 'Liner Notes on '}Rain Or Shows"
        img = (r.get("cover_url") or "").strip()
        if not img.startswith("http"):
            img = DEFAULT_OG_IMAGE
        os.makedirs(os.path.join(STORY_PAGES, slug), exist_ok=True)
        with open(os.path.join(STORY_PAGES, slug, "index.html"), "w", encoding="utf-8") as f:
            f.write(_shell(title, _story_desc(body), img, f"{SITE}/og/story/{slug}/", f"#/story/{slug}"))
        n += 1
    print(f"  Story pages: {n} written to og/story/")
    return n


# ===== ACT KEYS + FIRST SEEN (Dec 11 2026, band follows -> new-show alerts) =====
# Every row gets "ak" (the act keys on its bill, from the same resolver the
# site uses) and "firstSeen" (the Portland date the act first appeared at that
# venue on that date). Supabase's band_alert_sweep() reads shows.json and
# alerts people who follow an act when one of its shows is first seen. A
# title that changes spelling keeps its date: the (date, venue, act) is what
# counts, not the slug.
_BAND_EDITS = None


def fetch_band_edits():
    """actKey -> {name, hidden} set by a moderator on a band page
    (band_edits_all RPC, supabase/schema-band-edits.sql). Read once per build;
    a failure is a WARN and the resolver runs uncorrected."""
    global _BAND_EDITS
    if _BAND_EDITS is not None:
        return _BAND_EDITS
    _BAND_EDITS = {}
    url, key = _supabase_public_config()
    if not url or not key:
        return _BAND_EDITS
    try:
        import urllib.request
        req = urllib.request.Request(f"{url}/rest/v1/rpc/band_edits_all", data=b"{}", method="POST",
                                     headers={"apikey": key, "Authorization": "Bearer " + key,
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            for e in json.load(r) or []:
                if e.get("act_key"):
                    _BAND_EDITS[e["act_key"]] = {"name": e.get("new_name"), "hidden": bool(e.get("hidden"))}
        print(f"  band edits: {len(_BAND_EDITS)}")
    except Exception as e:
        print(f"  WARN: band edits: fetch failed: {type(e).__name__}: {e}; skipping")
    return _BAND_EDITS


def _bill_keys(pairs):
    import subprocess
    if not pairs:
        return []
    r = subprocess.run(["node", os.path.join(HERE, "sampler", "bill-keys.js")],
                       input=json.dumps({"rows": pairs, "edits": fetch_band_edits()}),
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:200])
    return json.loads(r.stdout)


def stamp_acts_first_seen(shows, prev_path, out_path=None):
    from zoneinfo import ZoneInfo
    today = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    prev, prev_day = [], today
    try:
        with open(prev_path) as f:
            old = json.load(f)
        prev = old.get("shows") or []
        prev_day = (old.get("generated") or today)[:10]
    except Exception:
        pass
    # Yesterday's rows are re-keyed with today's resolver and band edits, so
    # a rename or a resolver fix never reads as a newly announced show.
    need = prev
    for r, b in zip(need, _bill_keys([[r.get("title") or "", r.get("venue") or ""] for r in need])):
        r["ak"] = b["k"]
    seen = {}
    for r in prev:
        fs = r.get("firstSeen") or prev_day
        for k in r.get("ak") or []:
            key = (r.get("date"), r.get("venue"), k)
            if key not in seen or fs < seen[key]:
                seen[key] = fs
    bills = _bill_keys([[s.get("title") or "", s.get("venue") or ""] for s in shows])
    new = 0
    fresh = []
    for s, b in zip(shows, bills):
        ks = b["k"]
        if ks:
            s["ak"] = ks
        firsts = [seen.get((s.get("date"), s.get("venue"), k)) for k in ks]
        known = [f for f in firsts if f]
        if ks and len(known) < len(ks):
            s["firstSeen"] = today          # at least one act is new on this date
            new += 1
            if (s.get("date") or "") >= today:
                names = {k: n for n, k in zip(b["a"], ks)}
                fresh.append({"slug": make_slug(s), "title": s.get("title") or "", "venue": s.get("venue") or "",
                              "date": s.get("date") or "", "time": s.get("time") or "",
                              "acts": [{"k": k, "n": names.get(k, k)} for k in ks
                                       if not seen.get((s.get("date"), s.get("venue"), k))]})
        else:
            s["firstSeen"] = min(known) if known else (prev_day if prev else today)
    # og/ is already committed by the workflow; Supabase reads this file once
    # a day (band_alert_sweep) instead of the whole feed.
    try:
        out_path = out_path or os.path.join(HERE, "og", "new-acts.json")   # a city build passes <city>/new-acts.json
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as f:
            json.dump({"day": today, "shows": fresh}, f, ensure_ascii=False)
    except Exception as e:
        print(f"  new-acts.json not written ({type(e).__name__}: {e})")
    print(f"  Act keys: {sum(1 for s in shows if s.get('ak'))} rows with acts, {new} first seen today ({len(fresh)} upcoming)")


def write_clean_urls(shows, venues):
    import shutil
    rows = list(shows)
    # Permanent pages: the archive too, so a link shared last month still
    # unfurls after the show has left the feed.
    # ... but only the last year of it: 4,412 pages on the first run, most
    # for shows nobody will link to again. A year covers any stub or
    # invite still in circulation without regenerating the whole history.
    floor = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    try:
        rows += [s for s in json.load(open(ARCHIVE)).get("shows", []) if (s.get("date") or "") >= floor]
    except Exception:
        pass
    for d in (SHOW_PAGES, VENUE_PAGES):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
    try:
        posted = set(json.load(open(POSTED)))
    except Exception:
        posted = set()
    cards = build_og_cards(shows, [s for s in rows if make_slug(s) in posted])
    # Daily TONIGHT Facebook post (Nov 25 2026): og/tonight/posts.json, read
    # at noon by Supabase (supabase/schema-fb-tonight.sql). Never breaks the build.
    try:
        import tonight_post
        _tp = tonight_post.build(shows, make_slug, HERE, cards=cards) or []
        # remember every show that goes out on Facebook (its card is kept)
        _today = datetime.date.today().isoformat()
        for _p in _tp:
            _m = re.search(r"/show/([^/]+)/", _p.get("link") or "")
            if _m and (_p.get("date") or "") <= _today:
                posted.add(_m.group(1))
        with open(POSTED, "w") as f:
            json.dump(sorted(posted), f, indent=0)
    except Exception as e:  # noqa: BLE001
        print(f"WARN tonight_post: {e}")
    # Weekly email (Nov 25 2026): og/newsletter/latest.html, sent Thursdays
    # 9am by Supabase (supabase/schema-newsletter.sql). Never breaks the build.
    try:
        import newsletter
        try:
            _stories = _story_rpc("stories_list", {}) or []
        except Exception:
            _stories = []
        newsletter.build(shows, make_slug, HERE, stories=_stories)
    except Exception as e:  # noqa: BLE001
        print(f"WARN newsletter: {e}")
    # Real pages a search engine can read (Oct 30 2026) -- see seo_pages.py.
    # The old _shell() redirected everyone, Google included, to /#/..., so
    # every show and venue page folded into the homepage.
    import seo_pages
    pages = seo_pages.Pages(SHOW_PAGES, VENUE_PAGES, make_slug, _venue_slug, clean_title)
    pages.write_css()
    n_show = 0
    seen = set()
    for s in rows:
        slug = make_slug(s)
        if not slug or slug in seen:
            continue
        seen.add(slug)
        img = cards.get(slug) or (s.get("imageUrl") or "").strip()
        if not img.startswith("http"):
            img = DEFAULT_OG_IMAGE
        pages.show_page(s, img)
        n_show += 1
    n_venue = 0
    # Venue photos set by a moderator (Sep 24 2026) are the venue's share
    # picture; otherwise the first upcoming poster, then the logo.
    vphotos = {}
    try:
        vphotos = {r["venue"]: r["image_url"] for r in (_story_rpc("venue_photos_all", {}) or []) if r.get("image_url")}
    except Exception as e:
        print(f"  note: venue photos not fetched ({type(e).__name__})")
    for v in venues:
        name = v.get("name") or ""
        vs = _venue_slug(name)
        if not name or not vs:
            continue
        upcoming = [s for s in shows if s.get("venue") == name]
        desc = (f"{len(upcoming)} upcoming show{'s' if len(upcoming) != 1 else ''}" if upcoming else "Live music venue")
        if v.get("neighborhood"):
            desc += f" \u00b7 {v['neighborhood']}"
        if v.get("address"):
            desc += f" \u00b7 {v['address']}"
        img = vphotos.get(name) or next((s.get("imageUrl") for s in upcoming if (s.get("imageUrl") or "").startswith("http")), DEFAULT_OG_IMAGE)
        pages.venue_page(v, sorted(upcoming, key=seo_pages.sort_key), img)
        n_venue += 1
    counts = {}
    for s in shows:
        counts[s.get("venue")] = counts.get(s.get("venue"), 0) + 1
    pages.venue_index(venues, counts)
    n_tonight, n_week, n_weekend = pages.hubs(shows)
    print(f"Search pages: tonight {n_tonight}, this week {n_week}, this weekend {n_weekend} shows; venue index {len(venues)} rooms")
    n_fest = 0
    fest_dir = os.path.join(HERE, "festival")
    shutil.rmtree(fest_dir, ignore_errors=True)
    fest_past = load_festival_past()
    for f in load_festivals():
        img = (f.get("imageUrl") or "").strip()
        pages.festival_page(f, fest_past.get(f.get("series") or ""), img if img.startswith("http") else DEFAULT_OG_IMAGE)
        n_fest += 1
    print(f"Wrote {n_show} show pages, {n_venue} venue pages and {n_fest} festival pages (clean URLs)")
    # sitemap.xml: every page that exists, so search engines index the show
    # and venue pages. Upcoming shows only -- past pages exist for links
    # already shared, not for discovery.
    urls = [f"{SITE}/", f"{SITE}/show/tonight/", f"{SITE}/show/this-week/",
            f"{SITE}/show/this-weekend/", f"{SITE}/venue/"]
    urls += [f"{SITE}/venue/{_venue_slug(v.get('name') or '')}/" for v in venues if _venue_slug(v.get("name") or "")]
    urls += [f"{SITE}/festival/{f['slug']}/" for f in load_festivals()]
    urls += [f"{SITE}/show/{make_slug(s)}/" for s in shows if make_slug(s)]
    with open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        today = seo_pages.today_pt().isoformat()
        for i, u in enumerate(urls):
            # lastmod on the pages that change daily, so Google re-crawls them.
            lm = f"<lastmod>{today}</lastmod>" if i < 5 else ""
            f.write(f"  <url><loc>{_esc(u)}</loc>{lm}</url>\n")
        f.write("</urlset>\n")
    print(f"Wrote sitemap.xml ({len(urls)} urls)")


if __name__ == "__main__":
    main()
