"""Daily "TONIGHT" Facebook post picker (Nov 25 2026).

Nick: the Page posts "TONIGHT: <act> at <venue>! GO SEE LIVE MUSIC!" every
day at noon, featuring the biggest music show of the night, and must never
miss a day. The nightly build calls build() and writes og/tonight/posts.json
(the next 8 nights). Supabase (supabase/schema-fb-tonight.sql) reads that file
at noon Pacific and posts today's entry to the Page through the Graph API.
"""
import contextlib
import datetime
import json
import math
import os
import re

from show_names import no_slashes

SITE = "https://rainorshows.com"
SKIPS_IN_POSTS = True  # schema-fb-skip-reason.sql is live (Dec 16 2026 alert used its wording)

# Biggest rooms first. Matched as substrings of the venue name.
TIERS = [
    ["Moda Center", "Veterans Memorial Coliseum", "Keller Auditorium",
     "Arlene Schnitzer", "Providence Park", "Edgefield", "Theater of the Clouds"],
    ["Crystal Ballroom", "Roseland", "Revolution Hall", "Wonder Ballroom",
     "Aladdin", "McMenamins Grand Lodge"],
    ["Polaris Hall", "Mississippi Studios", "Doug Fir", "Alberta Rose",
     "Hawthorne Theatre", "Star Theater", "Dante", "Holocene", "Lola"],
    # Dec 30 2026: smaller music rooms where a known band can still be the
    # night's best show (The Motet at The Get Down lost to Beethoven).
    ["Jack London Revue", "The Get Down", "The Goodfoot", "LaVerne's",
     "Mission Theater", "Realm", "Laurelthirst", "Turn! Turn! Turn!"],
]

# Not a band show: skip for the TONIGHT post.
SKIP = re.compile(r"""(?ix)\b(
    comedy|comedian|stand[\s-]?up|improv|open\s*mic|karaoke|burlesque|drag\b|
    nutcracker|ballet|dance\s+theat|in\s+concert|movie|screening|streaming\s+online|
    die\s+hard|home\s+alone|the\s+moth\b|wait\s+wait|live\s+wire|podcast|
    criminal\s+presents|an\s+evening\s+with\s+peter\s+sagal|lecture|talk\b|
    trivia|bingo|football|watch\s+party|vendor\s+market|yoga|workshop|
    show\s*bar|dj\s+set|silent\s+disco|
    music\s+of|songs\s+of|tribute|symphony\s+presents|orchestra\s+presents|
    candlelight|celebration\s+of\s+life|COL\s+for|nativity|carolers|
    elementary|fundraiser|dueling\s+pianos|covers\s+only|zepparella|powerhouse|
    pops|spectacular|symphony|orchestra|philharmonic|choir|chorale|chorus|
    variety\s+show|holiday\s+show|revue|cabaret|
    dance\s+(?:party|night|flashback|attack)|line\s+dance|k-?pop\s+night|
    white\s+album|songwriters\s+guild|plays\s+.{1,40}\blive\b|
    rumble\s+at\s+the|boxing|mma|fight\s+night|muay\s+thai|kickbox\w*|
    wrestl\w*|jiu[\s-]?jitsu|roller\s+derby|
    church\s+of\s+hive|darkwave\s+dance|goth\s+night|throwbacks?\s+party|edm\b|hotwax|twirl
)""")
# Dec 12 2026 (Nick: "Rumble at the Roseland is not a live music event"):
# the Instagram post went out for Rumble At The Roseland #136, a fight
# night, and the next day's queued pick was Church of Hive, a weekly goth
# DJ dance party at Star Theater (TWIRL, Dec 18, is a DJ disco night too).
# Fight nights and DJ/dance nights stay out.
# Dec 10 2026 (Nick okayed the fix): Holiday Pops Spectacular (orchestra),
# 45th Parallel Holiday Variety Show and The Jinkx & DeLa Holiday Show (drag
# comedy) were all queued as TONIGHT picks; the words above keep them out.

# Dec 30 2026 (Nick: "you couldn't have picked a hipper show than a classical
# music show for New Year's Eve to promote on socials?"): "New Year's Eve with
# Beethoven's Ninth" got through because its title never says symphony, and it
# won only because the Schnitz is the biggest room. Classical programs, decade
# and theme dance nights, and drinks events stay out of the posts (they are
# still listed on the site). Checked against the title only.
NOT_HIP = re.compile(r"""(?ix)\b(?:
    classical|beethoven|mozart|bach|brahms|tchaikovsky|shostakovich|rachmaninoff|
    vivaldi|handel|haydn|chopin|schubert|schumann|mahler|dvo[rř][aá]k|stravinsky|
    debussy|ravel|sibelius|prokofiev|puccini|verdi|wagner|gershwin|
    concerto|sonata|requiem\s+mass|chamber\s+music|string\s+quartet|recital|opera|
    (?:19|20)?\d0'?s|y2k|emo\s+nite|emo\s+night|rave|cumbiatron|disco\s+spa|
    (?:jazz|open|blues|bluegrass|jam)\s+(?:jam|mondays)|new\s+music\s+mondays|dry\s+january|disney(?:['’]s)?|musical|broadway|(?:beer|brew|wine|cider)\s*fest(?:ival)?
)\b""")
# Only a last resort unless the act itself is known: a party or festival name
# tells nobody which band is playing.
VAGUE = re.compile(r"(?i)\b(fest|festival|party|dj|bash|ball|showcase)\b")
VAGUE_PENALTY = 5

# Popular acts only (Nick, Nov 28 2026, after "Music of Hans Zimmer" was the
# IG pick): a big-room show whose act Deezer can't find (buzz under this) is
# a symphony program, tribute or holiday production, not a known act.
MIN_BUZZ = 1000


# Still skipped for a huge comedy night: not stand-up.
HARD_SKIP = re.compile(r"(?i)\b(in\s+concert|cirque|circus|nutcracker|ballet|podcast|"
                       r"the\s+moth\b|wait\s+wait|live\s+wire|movie|screening|magic|"
                       r"drag|variety|holiday\s+show|revue|cabaret)\b")


# Metal ranks low for the posts (Nick, Dec 1 2026: "limit the metal shows as
# most fans on social aren't metal fans, but i like the full coverage") --
# still listed on the site, just picked only when nothing else in a similar
# room is on. Genre comes from Deezer's album genres for the act (free, no
# key), cached in og/tonight/genres.json; a title that says metal counts too.
METAL_WORDS = re.compile(r"(?i)\b(metal|metalcore|deathcore|grindcore|black\s*metal|death\s*metal|doom|thrash|sludge)\b")
# Dec 10 2026: one step wasn't enough (YOB at Revolution Hall beat every
# other show that night). Metal is now a last resort: picked only when no
# non-metal show qualifies.
METAL_PENALTY = 10


def _deezer_genres(act, fetch):
    """Deezer genre names for an exact artist-name match, else []."""
    import urllib.parse
    try:
        res = json.loads(fetch("https://api.deezer.com/search/artist?limit=5&q=" + urllib.parse.quote(act)))
        hit = next((a for a in res.get("data", []) if a.get("name", "").strip().lower() == act.strip().lower()), None)
        if not hit:
            return []
        top = json.loads(fetch(f"https://api.deezer.com/artist/{hit['id']}/top?limit=3"))
        names = set()
        for t in top.get("data", [])[:3]:
            alb = (t.get("album") or {}).get("id")
            if alb:
                a = json.loads(fetch(f"https://api.deezer.com/album/{alb}"))
                names.update(g.get("name", "") for g in (a.get("genres") or {}).get("data", []))
        return sorted(n for n in names if n)
    except Exception:  # noqa: BLE001 -- a lookup failure just means "not known metal"
        return []


def _plain(name):
    """Lowercased, without a leading "The": Deezer may list either form."""
    return re.sub(r"^the\s+", "", (name or "").strip().lower())


def _deezer_fans(act, fetch):
    """Deezer fan count for an exact artist-name match, 0 if Deezer doesn't
    know the act, None if the lookup failed (so a bad night isn't cached)."""
    import urllib.parse
    try:
        res = json.loads(fetch("https://api.deezer.com/search/artist?limit=5&q=" + urllib.parse.quote(act)))
        if res.get("error"):
            return None
        return max([int(a.get("nb_fan") or 0) for a in res.get("data", [])
                    if _plain(a.get("name")) == _plain(act)] or [0])
    except Exception:  # noqa: BLE001
        return None


def lead_acts(show):
    """Names to look the headliner up by: the full billing, then its first act."""
    full = re.split(r"(?i)\s+(?:w/|with|feat\.?|featuring)\s+", headline(show.get("title")))[0].strip()
    full = re.sub(r"(?i)\s+NYE(?:\s+\d{4})?$", "", full).strip()
    first = (acts_of(full) or [full])[0]
    return list(dict.fromkeys(n for n in (full, first) if n))


def fans_of(show, fans):
    """Best known fan count: our own lookup, else the build's buzz; None if never looked up."""
    got = [fans[n.lower()] for n in lead_acts(show) if fans.get(n.lower()) is not None]
    if show.get("buzz") is not None:
        got.append(show["buzz"])
    return max(got) if got else None


def skip_text(show):
    """Title + venue for SKIP. "Revue" in a venue's name is not a revue: Jack
    London Revue's bands were all being skipped (Dec 30 2026)."""
    return f"{show.get('title', '')} {show.get('venue', '')}".replace("Jack London Revue", "")


def is_classical(show, genres):
    if NOT_HIP.search(show.get("title", "")):
        return True
    act = headline(show.get("title")).split(" w/ ")[0]
    return set(genres.get(act.lower(), [])) == {"Classical"}


# Room size is one part of the score, fans the other (Dec 30 2026): before,
# any show in the biggest room beat any band anywhere else.
ROOM_POINTS = [2.0, 2.0, 1.4, 0.8, 0.0]


def score(show, fans):
    # A show selling tickets edges out a free bar night when Deezer knows
    # neither act (Dec 31 2026: the tie went to whichever name came first).
    ticketed = 0.3 if show.get("ticketUrl") and "free" not in str(show.get("price") or "").lower() else 0
    return ROOM_POINTS[_tier(show.get("venue"))] + ticketed + math.log10((fans_of(show, fans) or 0) + 1)


def is_metal(show, genres):
    act = headline(show.get("title")).split(" w/ ")[0]
    if METAL_WORDS.search(show.get("title", "")):
        return True
    return any("metal" in g.lower() for g in genres.get(act.lower(), []))


# @-tags (Nick, Nov 25 / Dec 1 2026: "always @-tag the venue and the
# band(s)"). Venues: handles taken from each venue's own website (Dec 1 2026).
# Acts: MusicBrainz's official links, then Wikidata's Instagram property --
# both free, no key; an act neither one knows is left untagged rather than
# guessed. Cached in og/tonight/handles.json.
VENUE_IG = {
    "Hawthorne Theatre": "hawthornetheatrepdx", "Dante's": "dantesportland",
    "Crystal Ballroom": "crystalballroom", "Lola's Room": "crystalballroom",
    "Roseland": "roselandpdx", "Revolution Hall": "revolutionhall",
    "Wonder Ballroom": "wonder_ballroom", "Aladdin": "aladdintheater",
    "Polaris Hall": "polarishallpdx", "Mississippi Studios": "mississippistudios",
    "Doug Fir": "dougfirlounge", "Holocene": "holoceneportland",
    "Alberta Rose": "albertarose.theatre", "Arlene Schnitzer": "portland_5",
    "Keller Auditorium": "portland_5", "Newmark": "portland_5", "Winningstad": "portland_5",
    "Moda Center": "moda_center", "Veterans Memorial Coliseum": "moda_center",
    "Theater of the Clouds": "moda_center", "Edgefield": "mcmenamins",
    "McMenamins Grand Lodge": "mcmenamins",
}
_IG_RE = re.compile(r"instagram\.com/([A-Za-z0-9._]{2,30})/?$")

# Facebook qualifying rule (Nick, Dec 13 2026): a show goes on Facebook only
# if ALL THREE exist -- an official Facebook Page for the band, one for the
# venue, and a picture -- so every post can carry both tags. Venues below have
# an official Page (checked Dec 13 2026); acts are looked up in MusicBrainz's
# official links, then Wikidata's Facebook property (P2013), cached in
# og/tonight/fb_pages.json. An act neither source knows doesn't qualify.
VENUE_FB = [
    "Moda Center", "Veterans Memorial Coliseum", "Theater of the Clouds",
    "Keller Auditorium", "Arlene Schnitzer", "Newmark", "Winningstad",
    "Providence Park", "Edgefield", "McMenamins Grand Lodge",
    "Crystal Ballroom", "Lola's Room", "Roseland", "Revolution Hall",
    "Wonder Ballroom", "Aladdin", "Polaris Hall", "Mississippi Studios",
    "Doug Fir", "Alberta Rose", "Hawthorne Theatre", "Star Theater", "Holocene",
]
_FB_RE = re.compile(r"facebook\.com/(?:pg/)?([A-Za-z0-9.\-]{2,80})/?$")
# Dec 14 2026: LaurelThirst (10K-follower Page) was missing, so its shows could
# never qualify. More venues get added to og/tonight/fb_venues.json (a list of
# venue names) by the morning keeper task after it checks Facebook itself.
VENUE_FB += ["LaurelThirst"]
_EXTRA_VENUES = []


def venue_fb(venue):
    v = (venue or "").lower()
    return any(k.lower() in v for k in VENUE_FB + _EXTRA_VENUES)


def _act_fb(act, fetch):
    """Facebook Page name for an act from MusicBrainz, then Wikidata; None if unknown."""
    import urllib.parse
    name = act.strip().lower()
    try:
        res = _mb_get("https://musicbrainz.org/ws/2/artist?fmt=json&limit=3&query=artist:"
                      + urllib.parse.quote('"' + act + '"'), fetch)
        hit = next((a for a in res.get("artists", []) if a.get("name", "").lower() == name
                    and a.get("score", 0) >= 95), None)
        if hit:
            d = _mb_get(f"https://musicbrainz.org/ws/2/artist/{hit['id']}?fmt=json&inc=url-rels", fetch)
            for r in d.get("relations", []):
                u = ((r.get("url") or {}).get("resource") or "").split("?")[0].rstrip("/") + "/"
                m = _FB_RE.search(u)
                if m and m.group(1).lower() not in ("pages", "groups", "people", "profile.php"):
                    return m.group(1)
    except Exception:  # noqa: BLE001
        pass
    try:
        q = json.loads(fetch("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=3&search="
                             + urllib.parse.quote(act)))
        for e in q.get("search", []):
            if e.get("label", "").lower() != name:
                continue
            if not re.search(r"(?i)band|musician|singer|rapper|group|duo|DJ|composer|songwriter|artist",
                             e.get("description", "")):
                continue
            c = json.loads(fetch(f"https://www.wikidata.org/w/api.php?action=wbgetclaims&format=json&property=P2013&entity={e['id']}"))
            for cl in c.get("claims", {}).get("P2013", []):
                v = cl.get("mainsnak", {}).get("datavalue", {}).get("value")
                if v:
                    return v
    except Exception:  # noqa: BLE001
        pass
    return None


def venue_ig(venue):
    v = (venue or "").lower()
    return next((h for k, h in VENUE_IG.items() if k.lower() in v), None)


def acts_of(title):
    """'Frankie and the Witch Fingers + Gibby Haynes w/ Spoon Benders, X' ->
    ['Frankie and the Witch Fingers', 'Gibby Haynes', 'Spoon Benders', 'X']."""
    head = headline(title)
    # " / " too (Dec 14 2026: "Graham Hunt / 9Million" was looked up as one act)
    parts = re.split(r"\s+w/\s+|\s+with\s+(?:the\s+)?|\s+\+\s+|,\s*|\s+&\s+|\s+x\s+|\s+/\s+", head)
    return [p.strip() for p in parts if len(p.strip()) > 1][:6]


def _mb_get(url, fetch):
    import time
    time.sleep(1.1)  # MusicBrainz asks for at most one request a second
    return json.loads(fetch(url))


def _act_ig(act, fetch):
    """Instagram handle for an act from MusicBrainz, then Wikidata; None if unknown."""
    import urllib.parse
    name = act.strip().lower()
    try:
        res = _mb_get("https://musicbrainz.org/ws/2/artist?fmt=json&limit=3&query=artist:"
                      + urllib.parse.quote('"' + act + '"'), fetch)
        hit = next((a for a in res.get("artists", []) if a.get("name", "").lower() == name
                    and a.get("score", 0) >= 95), None)
        if hit:
            d = _mb_get(f"https://musicbrainz.org/ws/2/artist/{hit['id']}?fmt=json&inc=url-rels", fetch)
            for r in d.get("relations", []):
                m = _IG_RE.search(((r.get("url") or {}).get("resource") or "").rstrip("/") + "/")
                if m:
                    return m.group(1)
    except Exception:  # noqa: BLE001
        pass
    try:
        q = json.loads(fetch("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=3&search="
                             + urllib.parse.quote(act)))
        for e in q.get("search", []):
            if e.get("label", "").lower() != name:
                continue
            if not re.search(r"(?i)band|musician|singer|rapper|group|duo|DJ|composer|songwriter|artist",
                             e.get("description", "")):
                continue
            c = json.loads(fetch(f"https://www.wikidata.org/w/api.php?action=wbgetclaims&format=json&property=P2003&entity={e['id']}"))
            for cl in c.get("claims", {}).get("P2003", []):
                v = cl.get("mainsnak", {}).get("datavalue", {}).get("value")
                if v:
                    return v
    except Exception:  # noqa: BLE001
        pass
    return None


def ig_mentions(show, handles, fetch=None, budget=None):
    """'@act1 @act2 @venue' for the Instagram caption (lookups cached in handles)."""
    tags = []
    for a in acts_of(show.get("title")):
        k = a.lower()
        if k not in handles and fetch is not None and (budget is None or budget[0] > 0):
            handles[k] = _act_ig(a, fetch)
            if budget is not None:
                budget[0] -= 1
        if handles.get(k):
            tags.append("@" + handles[k])
    v = venue_ig(show.get("venue"))
    if v:
        tags.append("@" + v)
    return " ".join(dict.fromkeys(tags))


def _tier(venue):
    for i, names in enumerate(TIERS):
        if any(n.lower() in (venue or "").lower() for n in names):
            return i
    return len(TIERS)


def headline(title):
    """'Saosin: 20 Years of Self-Titled (w/ Silent Planet, Like Moths To
    Flames, & Save Us)' -> 'Saosin w/ Silent Planet, Like Moths To Flames &
    Save Us'."""
    t = no_slashes(re.sub(r"\s+", " ", title or "").strip())
    # "Taylor Fest *RESCHEDULED DATE*" (Dec 14 2026): status notes aren't the act
    t = re.sub(r"\s*\*[^*]{2,40}\*\s*", " ", t).strip()
    # "THIRSTY CITY (8pm Doors)", "(Upstairs Pub; 9pm Doors)": not the act
    t = re.sub(r"(?i)\s*\([^)]*\bdoors\)", "", t).strip()
    # "Fisher (18+)", "Andy Coe Band (2 nights!)", "Gary Clark Jr. w/ Support TBA" (Dec 31 2026): nor are these
    t = re.sub(r"(?i)\s*\((?:all ages|\d\d\+|\d+ nights?!?)\)|\s+(?:w/|with)\s+(?:special guests?|support|guests?)(?:\s+tba)?$", "", t).strip()
    openers = ""
    m = re.search(r"\((?:w/|with)\s*([^)]*)\)", t, re.I)
    if m:
        openers = m.group(1).strip()
        t = (t[:m.start()] + t[m.end():]).strip()
    elif re.search(r"\sw/\s", t):
        t, openers = re.split(r"\sw/\s", t, maxsplit=1)
    # "X present(s): The Real Show" -> the part after the colon.
    m2 = re.match(r"^.{2,60}?\spresents?\s*[:\-–—]\s*(.+)$", t, re.I)
    if m2:
        t = m2.group(1).strip()
    # Tour names / subtitles after ':' or a spaced dash.
    t = re.split(r"\s*:\s|\s+[-–—]\s+", t, maxsplit=1)[0].strip()
    t = re.sub(r"^.{2,40}?\spresents:?\s+", "", t, flags=re.I).strip()
    openers = re.sub(r",\s*&\s*", " & ", openers).strip(" ,")
    if openers.lower() == t.lower():
        openers = ""
    return f"{t} w/ {openers}" if openers else t


def pick(shows, day, recent_acts=(), need_image=False, genres=None, ok=None, relaxed=False,
         fans=None, listed_rooms=False):
    genres, fans = genres or {}, fans or {}
    cands = []
    for s in shows:
        if s.get("date") != day or s.get("outOfTown"):
            continue
        comedy = s.get("contentType") == "comedy"
        if s.get("contentType") == "other":
            continue
        # Comedy only when it's a huge act: a top-tier room (Moda, Coliseum,
        # Keller, Schnitz). Nick, Nov 25 2026. Music wins a tie.
        if comedy and _tier(s.get("venue")) > 0:
            continue
        blob = skip_text(s)
        if SKIP.search(blob) and not comedy:
            continue
        if comedy and HARD_SKIP.search(blob):
            continue
        if not comedy and is_classical(s, genres):
            continue
        if listed_rooms and _tier(s.get("venue")) >= len(TIERS):
            continue
        # Nobody can go to a sold-out show (The Motet, Dec 30 2026).
        sold_out = bool(s.get("soldOut")) or bool(re.search(r"(?i)\bsold[\s-]*out\b", s.get("title", "")))
        if sold_out and not relaxed:
            continue
        known = fans_of(s, fans)
        act = headline(s.get("title")).split(" w/ ")[0].lower()
        if act in recent_acts:
            continue
        if need_image and not s.get("imageUrl"):
            continue
        if ok is not None and not ok(s):
            continue
        if not relaxed and known is not None and known < MIN_BUZZ:
            continue
        # Outside the listed rooms, only a known act (Nick wants popular acts):
        # an unscored bar night like "Bluegrass & Brews" never gets the post.
        # relaxed (Dec 14 2026): the Facebook rule (band Page + venue Page +
        # picture) left no big-room show, and Nick never wants a missed day --
        # then any band show that passes the rule may go up.
        if not relaxed and _tier(s.get("venue")) >= len(TIERS) and (known or 0) < MIN_BUZZ:
            continue
        rank = ((20 if sold_out else 0) + (METAL_PENALTY if is_metal(s, genres) else 0)
                + (VAGUE_PENALTY if VAGUE.search(s.get("title", "")) and (known or 0) < MIN_BUZZ else 0))
        cands.append((rank, comedy, -score(s, fans), s.get("title", ""), s))
    if not cands:
        return None
    cands.sort(key=lambda c: c[:4])
    return cands[0][4]


def _http_get(url):
    import requests
    r = requests.get(url, timeout=20, headers={"User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")})
    r.raise_for_status()
    return r.content


def _api_get(url):
    import requests
    r = requests.get(url, timeout=20, headers={"User-Agent": "RainOrShows/1.0 (+https://rainorshows.com)"})
    r.raise_for_status()
    return r.content


@contextlib.contextmanager
def _as_city(place):
    """Portland's rooms, tags and colors are the module's own; another city's stand in for the length of its build."""
    g = globals()
    new = dict(TIERS=place["rooms"], VENUE_IG=place.get("ig") or {}, VENUE_FB=list(place.get("fb") or []),
               RUST=tuple(place["color"]), FOREST=tuple(place["back"]), FOOT_SITE=("rainorshows.com" + place["base"]).upper(),
               SCENE=place.get("scene"), FB_PICTURE=bool(place.get("scene")))
    old = {k: g[k] for k in new}
    g.update(new)
    try:
        yield
    finally:
        g.update(old)


def build_city(city, shows, make_slug, here, **k):
    """Another city's TONIGHT picks (Dec 31 2026, Nick: "we should have the same operating structure in any city"):
    <city>/tonight/posts.json and its Instagram pictures. Nothing posts by itself: Supabase only reads Portland's file."""
    base = getattr(city, "BASE", "/" + city.KEY)
    color, back = getattr(city, "TONIGHT_COLORS", ((181, 86, 43), (47, 69, 57)))
    place = dict(rooms=city.TONIGHT_ROOMS, ig=getattr(city, "VENUE_IG", {}), fb=getattr(city, "VENUE_FB", []),
                 color=color, back=back, base=base)
    if os.path.exists(os.path.join(REPO, "og", city.KEY, "tonight-bg.jpg")):   # its background and raindrop are drawn
        place["scene"] = (city.KEY, city.LABEL, getattr(city, "TONIGHT_ACCENT", (233, 160, 102)))
    with _as_city(place):
        return build(shows, make_slug, here, cards={make_slug(s) for s in shows if s.get("imageUrl")},
                     folder=os.path.join(city.KEY, "tonight"), base=base, **k)


def build(shows, make_slug, here, today=None, days=8, fetch=_http_get, api_fetch=_api_get, cards=None,
          folder=os.path.join("og", "tonight"), base=""):
    today = today or (datetime.datetime.utcnow() - datetime.timedelta(hours=8)).date()
    out, recent, recent_ig = [], [], []
    gpath = os.path.join(here, folder, "genres.json")
    try:
        genres = json.load(open(gpath))
    except Exception:  # noqa: BLE001
        genres = {}
    days_iso = {(today + datetime.timedelta(days=i)).isoformat() for i in range(days)}
    looked = 0
    for x in shows:
        # Music rows carry no contentType until a moderator sets one, so
        # "!= music" skipped nearly every show and genres.json stayed empty
        # (no metal was ever detected). Look up everything that isn't comedy/other.
        if x.get("date") not in days_iso or x.get("contentType") in ("comedy", "other") or x.get("outOfTown"):
            continue
        if _tier(x.get("venue")) >= len(TIERS) and (x.get("buzz") or 0) < MIN_BUZZ:
            continue  # never a candidate: not worth a lookup
        act = headline(x.get("title")).split(" w/ ")[0]
        if act.lower() in genres or looked >= 150:
            continue
        genres[act.lower()] = _deezer_genres(act, fetch)
        looked += 1
    # Fan counts for every band in the listed rooms. The build's own "buzz"
    # covers only shows with a ticket link, so most bands had none. Kept 30 days.
    fanpath = os.path.join(here, folder, "fans.json")
    try:
        fanlog = json.load(open(fanpath))
    except Exception:  # noqa: BLE001
        fanlog = {}
    old = (today - datetime.timedelta(days=30)).isoformat()
    fanlog = {k: v for k, v in fanlog.items() if v.get("d", "") >= old}
    looked = 0
    for x in shows:
        if (x.get("date") not in days_iso or x.get("contentType") in ("comedy", "other")
                or x.get("outOfTown") or _tier(x.get("venue")) >= len(TIERS)
                or SKIP.search(skip_text(x)) or is_classical(x, genres)):
            continue
        for name in lead_acts(x):
            if name.lower() in fanlog or looked >= 200:
                continue
            n = _deezer_fans(name, fetch)
            looked += 1
            if n is not None:
                fanlog[name.lower()] = {"n": n, "d": today.isoformat()}
    fans = {k: v["n"] for k, v in fanlog.items()}
    hpath = os.path.join(here, folder, "handles.json")
    try:
        handles = json.load(open(hpath))
    except Exception:  # noqa: BLE001
        handles = {}
    fpath = os.path.join(here, folder, "fb_pages.json")
    try:
        fbpages = json.load(open(fpath))
    except Exception:  # noqa: BLE001
        fbpages = {}
    # When each act's Page lookup last came back empty. A miss used to be
    # cached forever (Almost Monday, a band with a Page, stayed "none"); now
    # it's looked up again after 14 days.
    cpath = os.path.join(here, folder, "fb_checked.json")
    try:
        fbchecked = json.load(open(cpath))
    except Exception:  # noqa: BLE001
        fbchecked = {}
    stale = (today - datetime.timedelta(days=14)).isoformat()
    for k in [k for k, v in fbpages.items() if not v and fbchecked.get(k, "") < stale]:
        del fbpages[k]
    _EXTRA_VENUES[:] = []
    try:
        _EXTRA_VENUES.extend(json.load(open(os.path.join(here, folder, "fb_venues.json"))))
    except Exception:  # noqa: BLE001
        pass
    # Acts already posted (Dec 10 and 11 2026 both went out as Angine de
    # Poitrine: each build started with an empty "recent" list, so yesterday's
    # post was forgotten). history.json keeps what each day featured.
    hist_path = os.path.join(here, folder, "history.json")
    try:
        history = json.load(open(hist_path))
    except Exception:  # noqa: BLE001
        history = {}
    for d0 in sorted(history):
        if d0 < today.isoformat() and d0 >= (today - datetime.timedelta(days=14)).isoformat():
            h = history[d0]
            if h.get("fb"):
                recent.append(h["fb"])
            if h.get("ig"):
                recent_ig.append(h["ig"])
    fbudget = [80]  # new Facebook Page lookups per build
    hbudget = [60]  # new act lookups per build (MusicBrainz: 1 request/second)
    try:
        os.makedirs(os.path.dirname(gpath), exist_ok=True)
        json.dump(genres, open(gpath, "w"), indent=0, sort_keys=True)
        json.dump(fanlog, open(fanpath, "w"), indent=0, sort_keys=True)
    except Exception as e:  # noqa: BLE001
        print(f"WARN genres cache: {e}")

    def msg(s, act):
        return (f"TONIGHT: {act} at {s.get('venue', '')}! GO SEE LIVE "
                + ("COMEDY!" if s.get("contentType") == "comedy" else "MUSIC!"))

    for i in range(days):
        day = (today + datetime.timedelta(days=i)).isoformat()
        # Facebook only picks a show whose page has a picture WE host
        # (og/<slug>.jpg). Dec 6 2026 the Max McNown post went up blank: its
        # page pointed Facebook at the venue's own poster file, which Facebook
        # couldn't load. Nick: never post without the picture.
        def fb_ok(x):
            if cards is not None and make_slug(x) not in cards:
                return False              # no picture we host
            if not venue_fb(x.get("venue")):
                return False              # venue has no official Page
            head = (acts_of(x.get("title")) or [""])[0]
            head = re.sub(r"\s*[(\[*].*$", "", head).strip()  # "(7-Inch Release)", "*rescheduled*"
            k = head.lower()
            if k not in fbpages and fbudget[0] > 0:
                fbpages[k] = _act_fb(head, api_fetch)
                fbudget[0] -= 1
                if not fbpages[k]:
                    fbchecked[k] = today.isoformat()
            return bool(fbpages.get(k))   # band has no known official Page
        # Dec 16 2026 (Nick: "the program is not working correctly"): the
        # band-Page lookup only knows ~1 act in 3, so the strict rule skipped
        # Facebook three nights in one week. Never miss a day: strict rule
        # first, then venue Page + our picture, then any show with our picture.
        def venue_ok(x):
            return (cards is None or make_slug(x) in cards) and venue_fb(x.get("venue"))

        def pic_ok(x):
            return cards is None or make_slug(x) in cards
        s = None
        for ok in (fb_ok, venue_ok, pic_ok):
            s = (pick(shows, day, recent[-14:] + recent_ig[-14:], genres=genres, fans=fans, ok=ok)
                 or pick(shows, day, recent[-14:], genres=genres, fans=fans, ok=ok)
                 or pick(shows, day, recent[-14:], genres=genres, fans=fans, ok=ok, relaxed=True))
            if s:
                break
        if s:
            act = headline(s["title"])
            fb_key = act.split(" w/ ")[0].lower()
            recent.append(fb_key)
            fb_tags = ig_mentions(s, handles, api_fetch, hbudget)  # kept for when FB tagging is approved
            entry = {"date": day, "act": act, "venue": s.get("venue", ""), "tags": fb_tags,
                     "link": f"{SITE}{base}/show/{make_slug(s)}/", "message": msg(s, act), "image": None}
        else:
            # No show passed the Facebook rule. Facebook skips the night (the
            # noon job reads message = null as "skip" and emails Nick why), but
            # Instagram still posts -- Dec 14 2026 it was silently skipped too.
            entry = {"date": day, "act": None, "venue": None, "tags": "", "link": None,
                     "message": None, "image": None,
                     "fb_skip": "no show tonight has a picture we host"}
        # Instagram features a DIFFERENT show than Facebook (Nick, Nov 26
        # 2026): the next-biggest show that night with a poster.
        g = (pick(shows, day, recent_ig[-14:] + recent[-14:], need_image=True, genres=genres, fans=fans)
             or pick(shows, day, recent_ig[-14:] + recent[-14:], need_image=True, genres=genres,
                     fans=fans, relaxed=True, listed_rooms=True))
        # Dec 22 2026 (Nick: "go"): slow weeks left Instagram with no second
        # show worth posting, so it silently skipped Dec 21-24. Never miss a
        # day: with nothing else, Instagram posts Facebook's show.
        if not g and s and s.get("imageUrl"):
            g = s
        # Each platform gets its OWN picture (Nov 30 2026 -- the Facebook post
        # went out with the Instagram show's card: Pink Martini caption, Kilans
        # picture). "image" is always the Facebook show's card; "ig_image" is
        # the Instagram show's card. Never share one between the two.
        # Facebook gets NO card (Nick, Dec 1 2026): it posts the show link and
        # the preview shows the show's own picture. Only Instagram gets a card.
        os.makedirs(os.path.join(here, folder), exist_ok=True)
        if g:
            ig_act = headline(g["title"])
            recent_ig.append(ig_act.split(" w/ ")[0].lower())
            tags = ig_mentions(g, handles, api_fetch, hbudget)
            entry.update(ig_act=ig_act, ig_venue=g.get("venue", ""),
                         ig_link=f"{SITE}{base}/show/{make_slug(g)}/",
                         ig_message=msg(g, ig_act) + (f"\n\n{tags}" if tags else ""),
                         ig_tags=tags, ig_image=None)
            try:
                make_card(g, ig_act, os.path.join(here, folder, f"{day}-ig.jpg"), fetch=fetch)
                entry["ig_image"] = f"{SITE}/{folder}/{day}-ig.jpg"
            except Exception as e:  # noqa: BLE001
                print(f"WARN tonight ig card {day}: {e}")
        # Seattle, Austin and later cities: Facebook gets the same redrawn picture as Instagram (Nick, Dec 31 2026:
        # "the format is not as we had agreed upon"). Portland keeps the link preview.
        if s and FB_PICTURE:
            try:
                make_card(s, entry["act"], os.path.join(here, folder, f"{day}.jpg"), fetch=fetch)
                entry["image"] = f"{SITE}/{folder}/{day}.jpg"
            except Exception as e:  # noqa: BLE001
                print(f"WARN tonight fb card {day}: {e}")
        out.append(entry)
        if day == today.isoformat():
            history[day] = {"fb": (entry.get("act") or "").split(" w/ ")[0].lower() or None,
                            "ig": (entry.get("ig_act") or "").split(" w/ ")[0].lower() or None}
    d = os.path.join(here, folder)
    os.makedirs(d, exist_ok=True)
    keep = {f"{p['date']}{suf}.jpg" for p in out for suf in ("", "-ig")}
    for fn in os.listdir(d):  # old nights' pictures
        if fn.endswith(".jpg") and fn not in keep:
            os.remove(os.path.join(d, fn))
    try:
        json.dump(fbpages, open(fpath, "w"), indent=0, sort_keys=True)
        json.dump(fbchecked, open(cpath, "w"), indent=0, sort_keys=True)
        cut = (today - datetime.timedelta(days=30)).isoformat()
        json.dump({k: v for k, v in history.items() if k >= cut}, open(hist_path, "w"), indent=0, sort_keys=True)
    except Exception as e:  # noqa: BLE001
        print(f"WARN fb pages cache: {e}")
    try:
        json.dump(handles, open(hpath, "w"), indent=0, sort_keys=True)
    except Exception as e:  # noqa: BLE001
        print(f"WARN handles cache: {e}")
    with open(os.path.join(d, "posts.json"), "w", encoding="utf-8") as f:
        # Nights Facebook skips go in "skipped" until supabase/schema-fb-skip-reason.sql
        # is live (the older noon job would try to post their null message).
        # Once it is, set SKIPS_IN_POSTS = True so Instagram posts those nights.
        posts = out if SKIPS_IN_POSTS else [e for e in out if e.get("message")]
        json.dump({"generated": today.isoformat(), "posts": posts,
                   "skipped": [e for e in out if not e.get("message")]}, f, indent=1, ensure_ascii=False)
    print(f"Wrote {folder}/posts.json ({len(out)} nights)")
    return out


# ---------------------------------------------------------------------------
# Instagram picture (Nov 26 2026). Instagram needs an image, not a link: a
# 1080x1350 card per night -- TONIGHT banner, the show's poster, the act and
# venue, "link in bio". Written to og/tonight/<date>.jpg.
# ---------------------------------------------------------------------------
FOREST, RUST, CREAM, INK = (47, 69, 57), (181, 86, 43), (239, 226, 196), (74, 53, 38)
FOOT_SITE = "RAINORSHOWS.COM"
REPO = os.path.dirname(os.path.abspath(__file__))
SCENE = ("portland", "Portland", (233, 160, 102))   # key, label, accent: every city's pictures use city_card() (Nick, Dec 31 2026: Portland's was "the old format")
FB_PICTURE = False   # Portland's Facebook posts the show link, never a picture (Nick, Dec 1 2026); other cities attach theirs


def _font(size):
    from PIL import ImageFont
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, "assets", "AlfaSlabOne.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _sans(size):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return _font(size)


def _wrap(draw, text, font, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=font) > width and " " in lines[-1]:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines


def _logo(size, color):
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    src = Image.open(os.path.join(here, "logo_trans.png")).convert("RGBA")
    src.thumbnail((size, size), Image.LANCZOS)
    out = Image.new("RGBA", src.size, color + (0,))
    out.putalpha(src.getchannel("A"))
    return out


def _raindrop(size):
    """The primary mark in full colour (Dec 17 2026, Nick: the Raindrop is the official logo, Mount Signal
    the secondary): cream disc, Crater Lake blue drop."""
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    im = Image.open(os.path.join(here, "logo_raindrop.png")).convert("RGBA")
    return im.resize((size, size), Image.LANCZOS)


def city_card(show, act, path, fetch=None):
    """1080x1350, every city (Nick, Dec 31 2026: "revisit the design on that"): the On This Day family. The city's rainy background, the band's photo as a taped print, the city's
    raindrop, a calm "Tonight in <city>", the name, and the room, day and time on a ticket."""
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
    key, label, accent = SCENE
    W, S = 1080, 2
    im = Image.open(os.path.join(REPO, "og", key, "tonight-bg.jpg")).convert("RGB")
    d = ImageDraw.Draw(im)
    drop = Image.open(os.path.join(REPO, "og", key, "drop.png")).convert("RGBA")
    bar = lambda n: ImageFont.truetype(os.path.join(REPO, "assets", "BarlowCondensed-SemiBold.ttf"), int(n))
    photo = None
    if fetch and show.get("imageUrl"):
        try:
            photo = ImageOps.exif_transpose(Image.open(BytesIO(fetch(show["imageUrl"])))).convert("RGB")
        except Exception:
            photo = None
    head, _, opens = act.partition(" w/ ")
    n = 92
    while n > 56 and len(_wrap(d, head, _font(n), 940, 9)) > (1 if n > 72 else 2):
        n -= 4
    names = _wrap(d, head, _font(n), 940, 2)
    opens = _wrap(d, "with " + opens, bar(40), 900, 1) if opens else []
    text_h = 62 + len(names) * int(n * 1.12) + (58 if opens else 0) + 28 + 74
    top, bottom = 172, 1196   # between the logo and the footer
    room = bottom - top - text_h - 44
    y = top
    if photo:
        # the whole poster, never trimmed (Dec 31 2026: the old picture cut "Bridge City Sinners" off at the side)
        pw = 944 if photo.width > photo.height * 1.4 else 880
        ph = int(photo.height * pw / photo.width)
        if ph > room - 32:
            ph = room - 32
            pw = int(photo.width * ph / photo.height)
        photo = photo.resize((pw * S, ph * S), Image.LANCZOS)
        y += max(0, (room - ph - 32) // 2)
        paper = Image.new("RGBA", ((pw + 32) * S, (ph + 32) * S), (248, 241, 224, 255))
        paper.paste(photo, (16 * S, 16 * S))
        sheet = Image.new("RGBA", ((pw + 112) * S, (ph + 112) * S), (0, 0, 0, 0))
        sheet.paste(paper, (40 * S, 40 * S))
        sheet = sheet.rotate(-1.2, Image.BICUBIC)
        shade = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
        shade.putalpha(sheet.split()[3].point(lambda v: int(v * .4)))
        shade = shade.filter(ImageFilter.GaussianBlur(10 * S))
        for layer, dy in ((shade, 10), (sheet, 0)):
            layer = layer.resize((pw + 112, ph + 112), Image.LANCZOS)
            im.paste(layer, ((W - layer.width) // 2, y - 40 + dy), layer)
        tape = Image.new("RGBA", (150 * S, 38 * S), accent + (215,)).rotate(3, Image.BICUBIC, expand=True)
        tape = tape.resize((tape.width // S, tape.height // S), Image.LANCZOS)
        im.paste(tape, ((W - tape.width) // 2, y - 22), tape)
        g = drop.resize((132, int(drop.height * 132 / drop.width)), Image.LANCZOS)   # the city's drop on the print's corner
        im.paste(g, (min((W + pw) // 2 - 92, W - 150), y + ph + 32 - g.height + 38), g)
        y += ph + 32 + 44
    else:   # no picture on file: the city's own scene is the picture
        dh = min(620, room)
        g = drop.resize((int(drop.width * dh / drop.height), dh), Image.LANCZOS)
        y += (room - dh) // 2
        im.paste(g, ((W - g.width) // 2, y), g)
        y += dh + 44
    d.text((W / 2, y + 36), f"Tonight in {'the ' if label.endswith(' Area') else ''}{label}", font=bar(50), fill=accent, anchor="ms")
    y += 62
    for ln in names:
        d.text((W / 2, y + n * .84), ln, font=_font(n), fill=CREAM, anchor="ms")
        y += int(n * 1.12)
    for ln in opens:
        d.text((W / 2, y + 38), ln, font=bar(40), fill=CREAM, anchor="ms")
        y += 58
    y += 28
    try:
        day = datetime.date.fromisoformat(show.get("date", "")).strftime("%a, %b %-d").upper()
    except ValueError:
        day = ""
    day = "  \u00b7  ".join(x for x in (day, (show.get("time") or "").replace(":00", "")) if x)
    venue, h, m = show.get("venue", ""), 74, 36
    while m > 20 and d.textlength(venue, font=_font(m)) + d.textlength(day, font=bar(m + 6)) > 800:
        m -= 1
    a = d.textlength(venue, font=_font(m))
    w = a + d.textlength(day, font=bar(m + 6)) + 124
    x, cut = (W - w) / 2, (W - w) / 2 + a + 62
    back = min((im.getpixel((c, int(y))) for c in range(20, 60, 4)), key=sum)   # the page beside the ticket (Austin's sky gets darker down the page), not a star
    d.rounded_rectangle((x, y, x + w, y + h), 10, fill=RUST)
    for v in (y, y + h):
        d.ellipse((cut - 11, v - 11, cut + 11, v + 11), fill=back)
    for v in range(int(y) + 18, int(y + h) - 14, 10):
        d.rectangle((cut - 1.5, v, cut + 1.5, v + 5), fill=back)
    d.text((x + 31, y + h / 2), venue, font=_font(m), fill=CREAM, anchor="lm")
    d.text((cut + 31, y + h / 2), day, font=bar(m + 6), fill=CREAM, anchor="lm")
    im.save(path, quality=90)


def make_card(show, act, path, fetch=None):
    if SCENE:
        return city_card(show, act, path, fetch)
    return _poster_card(show, act, path, fetch)


def _poster_card(show, act, path, fetch=None):
    """1080x1350 Instagram picture, v3 (Nick, Nov 27 2026: too much empty
    space, odd torn border, no logo). Blurred poster fills the background;
    logo + name and the date up top, TONIGHT, the poster as big as the space
    allows, act and venue, GO SEE LIVE MUSIC! / link-in-bio strip; grain."""
    import datetime as _dt
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
    W, H = 1080, 1350
    poster = None
    if fetch and show.get("imageUrl"):
        try:
            poster = ImageOps.exif_transpose(Image.open(BytesIO(fetch(show["imageUrl"])))).convert("RGB")
        except Exception:
            poster = None
    if poster:
        bg = ImageOps.fit(poster, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
        im = ImageEnhance.Brightness(bg).enhance(0.38)
    else:
        im = Image.new("RGB", (W, H), FOREST)
        big = _logo(620, tuple(c + n for c, n in zip(FOREST, (15, 19, 17))))  # no poster: big faint logo fills the middle
        im.paste(big, ((W - big.width) // 2, (H - big.height) // 2 - 20), big)
    d = ImageDraw.Draw(im)
    AMBER = (233, 160, 102)

    # Top bar: logo + RAIN OR SHOWS, date pill on the right.
    lg = _raindrop(92)
    im.paste(lg, (44, 34), lg)
    fn = _font(40)
    d.text((150, 58), "RAIN OR SHOWS", font=fn, fill=CREAM)
    try:
        ds = _dt.date.fromisoformat(show.get("date", "")).strftime("%a %b %-d").upper()
    except ValueError:
        ds = ""
    if ds:
        fd = _sans(30)
        dw = d.textlength(ds, font=fd)
        d.rounded_rectangle((W - 44 - dw - 36, 52, W - 44, 104), radius=26, fill=RUST)
        d.text((W - 44 - dw - 18, 61), ds, font=fd, fill=CREAM)

    # Fixed pieces, measured first.
    ft = _font(158)
    fv = _sans(40)
    head, _, opens = act.partition(" w/ ")
    fa = _font(76 if len(head) < 22 else 62 if len(head) < 32 else 52)
    act_lines = _wrap(d, head, fa, W - 100, 2)
    fo = _font(40)
    open_lines = _wrap(d, "with " + opens, fo, W - 120, 1) if opens else []
    v = f"{show.get('venue', '')}" + (f"  \u00b7  {show['time']}" if show.get("time") else "")
    FOOT = 118
    top, t_h = 140, 150
    text_h = len(act_lines) * (fa.size + 6) + len(open_lines) * (fo.size + 8) + 56
    avail = H - FOOT - top - t_h - 30 - 34 - text_h - 30  # poster space
    if poster:
        pw = W  # full bleed for wide posters
        ph = int(poster.height * pw / poster.width)
        if ph < avail:  # wide poster: trim the sides a little to fill more height
            ph = min(avail, int(ph * 1.3))
            poster = ImageOps.fit(poster, (pw, ph), Image.LANCZOS, centering=(0.5, 0.4))
        if ph > avail:
            ph = avail
            pw = int(poster.width * ph / poster.height)
        poster = poster.resize((pw, ph), Image.LANCZOS)
    else:
        pw, ph = 0, 0
    block = t_h + 30 + ph + 34 + text_h
    y = top + max(0, (H - FOOT - top - block - 20) // 2)

    tw = d.textlength("TONIGHT", font=ft)
    d.text(((W - tw) / 2 + 8, y + 8), "TONIGHT", font=ft, fill=RUST)
    d.text(((W - tw) / 2, y), "TONIGHT", font=ft, fill=CREAM)
    y += t_h + 30
    if poster:
        px = (W - pw) // 2
        if pw < W:
            sh = Image.new("L", (pw + 60, ph + 60), 0)
            ImageDraw.Draw(sh).rectangle((30, 30, pw + 30, ph + 30), fill=190)
            im.paste((0, 0, 0), (px - 20, y - 16), sh.filter(ImageFilter.GaussianBlur(16)))
        im.paste(poster, (px, y))
        if pw < W:
            d.rectangle((px - 5, y - 5, px + pw + 4, y + ph + 4), outline=CREAM, width=5)
        else:
            d.line((0, y - 3, W, y - 3), fill=CREAM, width=5)
            d.line((0, y + ph + 2, W, y + ph + 2), fill=CREAM, width=5)
        y += ph + 34
    for ln in act_lines:
        lw = d.textlength(ln, font=fa)
        d.text(((W - lw) / 2 + 4, y + 4), ln, font=fa, fill=(0, 0, 0))
        d.text(((W - lw) / 2, y), ln, font=fa, fill=CREAM)
        y += fa.size + 6
    for ln in open_lines:
        lw = d.textlength(ln, font=fo)
        d.text(((W - lw) / 2, y + 2), ln, font=fo, fill=CREAM)
        y += fo.size + 8
    vw = d.textlength(v, font=fv)
    d.text(((W - vw) / 2, y + 8), v, font=fv, fill=AMBER)

    # Footer: tagline + link in bio.
    d.rectangle((0, H - FOOT, W, H), fill=RUST)
    fg = _font(52)
    g = "GO SEE LIVE MUSIC!"
    gw = d.textlength(g, font=fg)
    d.text(((W - gw) / 2 + 3, H - FOOT + 14 + 3), g, font=fg, fill=tuple(int(c * .6) for c in RUST))
    d.text(((W - gw) / 2, H - FOOT + 14), g, font=fg, fill=CREAM)
    fb = _sans(24)
    t = FOOT_SITE + "  \u00b7  LINK IN BIO"
    bw = d.textlength(t, font=fb)
    d.text(((W - bw) / 2, H - FOOT + 78), t, font=fb, fill=(250, 226, 205))

    # Grain
    noise = Image.effect_noise((W, H), 40).convert("L").point(lambda p: 255 if p > 70 else 0)
    im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.86), noise)
    im.save(path, "JPEG", quality=88, optimize=True, progressive=True)
    return path
