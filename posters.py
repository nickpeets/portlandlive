"""Posters for shows whose calendar gave none (Dec 31 2026, Nick: "We want total coverage, like we say").

fill(shows, cache_path, today) runs last in every city's build, on rows with no picture or only Ticketmaster's stock
one, and tries in order:
  1. the room's one standing show (SERIES): the club's own picture of it
  2. the show's own page: its JSON-LD or og:image (Creek and the Cave, The Green Room, Vulcan, Laughs, Eventbrite...)
  3. the room's page: a poster beside the show's name, or the band's own site when the room links it (ROOM_PAGES), or
     the one picture in a card with the show's name and date (any page that several blank shows share: room_cards)
  4. band_photos.json: regulars at rooms that post none, looked at by hand
  5. a comic's own photo from Ticketmaster's list of comedy acts, when the name is exactly theirs (comic_photo)
  6. the same act's own picture from another listing in this city (never a dated poster from another night)
A picture is only used when it belongs to that show or act: logos, site-wide pictures and one picture shared by many
different pages are thrown out. No picture is better than a wrong one: the site draws the name instead.
Pages are remembered in the cache file, so a build only opens new ones. Any failure leaves the row blank.
"""
import collections
import datetime
import html as _html
import json
import os
import re
import time
import urllib.parse as up
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor

SERIES = {   # rooms whose every night is the same show, nobody named
    "East Austin Comedy Club": "https://eastaustincomedy.com/assets/4.png",
    "ComedySportz Austin": "https://cdn.prod.website-files.com/65f228492f0b94681cb5003e/66217cb5b19103ab7267e7ce_2023-1230_RefJamieR_014(1)-small.webp",
    "Esther's Follies": "https://cdn.prod.website-files.com/6893538b3803891b995989a8/6afe239fb19907e7dd7e7171_EF%20Profile%20Banner%20squarish%20crop%20copy.webp",
}
ROOM_PAGES = {
    "Funhouse Lounge": ["https://www.funhouselounge.com/"],
    "Little Red Hen": ["http://www.littleredhen.com/pages/cal.html"],
    "Darrell's Tavern": ["https://darrellstavern.com/live-music-calendar/"],
    "Egan's Ballard Jam House": ["https://www.ballardjamhouse.com/schedule.html"],
}
FLYERS = {   # rooms that name each night's flyer by its date; used on nights with one show, and opened once like the rest
    "DNA Lounge": "https://cdn.dnalounge.com/flyers/{y}/{m}/{d}-1.jpg",
}
CARD_PAGES = {   # where a room's shows have pictures when the address we list them under doesn't
    "Arlene Schnitzer Concert Hall": ["https://www.orsymphony.org/concerts-tickets/"],
    "Boettcher Concert Hall": ["https://coloradosymphony.org/events/"],
    "3TEN ACL Live": ["https://www.acllive.com/events"],
    "ACL Live at the Moody Theater": ["https://www.acllive.com/events"],
    "The Showbox": ["https://www.showboxpresents.com/events"],
    "Showbox SoDo": ["https://www.showboxpresents.com/events"],
}
CONTENT_IMG = {"laughscomedyclub.com": "img[src*='/uploads/']"}   # sites with no og:image whose page holds only its own poster

JUNK = re.compile(r"(?i)logo[^/]*$|partner-logos/|sitesv-images-rt/|favicon|placeholder|branding|wordmark|empty_image|default[-_.]|/icons?[/_-]|site-?icon|loading|blank\.|spinner|twitter-card|hawkshead|/og-image[./]|[-_]share\.\w+$|/tr\?id=|"
                  r"avatar|gravatar|pixel|\.svg(\?|$)|\.gif(\?|$)|cropped-\d+x\d+|squarespace\.com/static/58fe878cbf629aa913a482bf/\w+/\w+/\d+/?$")
STOCK = re.compile(r"//s1\.ticketm\.net/dam/c/|"       # Ticketmaster's stock crowd shot, not a poster
                   # looked at by hand in Vancouver BC: a promoter's or venue's logo filed as the show's picture, and a July flyer on a January night
                   r"//i\.ticketweb\.com/i/00/13/(?:14/29/44|14/30/54|71/21/[12567]3|73/09/23|73/37/53|73/24/63)_|b7c617882f49e0ba7f82730e43e07a")
ACT_PHOTO = re.compile(r"//s1\.ticketm\.net/dam/a/|static\.spotapps\.co/|files\.elfsightcdn\.com/|timelyapp-static\.time\.ly/|images\.zoogletools\.com/")
SOCIAL = re.compile(r"(?i)(^|\.)(facebook|fb|instagram|twitter|x|tiktok|youtube|youtu|spotify|google|apple|yelp|linktr|threads|soundcloud|"
                    r"wordpress|statcounter|ticketmaster|goo|bit)\.(com|be|me|net|ee|gl|ly|gle)$")
_STOP = set("a an and at by feat featuring for from in live of on presents show the to tonight w with 2026 2027 2028".split())
CLOSED = {"comedymothership.com",   # turns automatic readers away: its pictures come with the hand-read list (mothership_read.js)
          "theelrey.com", "fondatheatre.com", "theroxy.com", "shrineauditorium.com", "thenovodtla.com", "theecho.com", "largo-la.com"}   # turned our reader away: left alone
BROWSER_ROOMS = {"Bluebird Theater", "Ogden Theatre", "Gothic Theatre", "The Regency Ballroom"}   # their list is drawn by script
_SIZE = frozenset("band duo trio quartet friends".split())   # one act in several sizes
_VAGUE = frozenset("music band bands dj djs night party tba tbd private event special guest guests".split())   # not a show's name

RULES = 2                           # raise it when the rules above change: every page is read afresh
GOOD_DAYS, NONE_DAYS = 14, 3        # how long a found picture / an empty page is believed
LOOK_AGAIN = 1                      # a page that had a picture is read again each day, in case the poster changed (Nick, Jan 1 2027)
PER_HOST, GIVE_UP, PAUSE, BUDGET_S = 90, 12, 0.7, 420


_COMPANY = re.compile(r"(?i)(?:the )?(?:[\w.']+ ){1,2}(?:symphony|philharmonic|opera|ballet)(?: orchestra)?")   # "Oregon Symphony": a new program each night, so a new picture
_NOT_A_NAME = frozenset("comedy show showcase night mic open live standup improv contest stand up hour special presents friends tour".split())


def usable(u):
    return bool(u) and u.startswith("http") and not JUNK.search(up.unquote(u)) and not STOCK.search(u)


def words(s):
    return frozenset(re.findall(r"[a-z0-9]+", re.sub(r"['\u2019]", "", _html.unescape(s or "").lower()))) - _STOP


def same(a, b):
    """Two names for one show: all of the shorter one's words are in the other. One short word is not enough."""
    lo, hi = sorted((a, b), key=len)
    return bool(lo) and lo <= hi and (len(lo) >= 2 or len(next(iter(lo))) >= 6)


def related(titles):
    """Shows that share a picture must share a name too: "Nether Hour" and "Nether Hour, Dom Francis" do."""
    ts = list(titles)
    return all(ts[i] & ts[j] for i in range(len(ts)) for j in range(i))


def _soup(t):
    from bs4 import BeautifulSoup
    return BeautifulSoup(t or "", "html.parser")


def _ld_images(node):
    """Pictures of the Events in a JSON-LD block (a Place's or Organization's picture is the room, not the show)."""
    if isinstance(node, list):
        for x in node:
            yield from _ld_images(x)
    elif isinstance(node, dict):
        kinds = node.get("@type")
        if any("Event" in str(k) for k in (kinds if isinstance(kinds, list) else [kinds])):
            im = node.get("image")
            for x in im if isinstance(im, list) else [im]:
                u = x.get("url") if isinstance(x, dict) else x
                if isinstance(u, str):
                    yield u
        if "@graph" in node:
            yield from _ld_images(node["@graph"])


def page_image(text, url, event=True):
    """The picture a page gives for itself, or ''."""
    s, found = _soup(text), []
    if event:
        lds = []
        for b in s.select('script[type="application/ld+json"]'):
            try:
                lds.append(list(_ld_images(json.loads(b.string or "", strict=False))))
            except ValueError:
                pass
        blocks = [x for x in lds if x]
        if len(blocks) == 1 and len(set(blocks[0])) == 1:   # several events: a list, can't tell which is this one
            found += blocks[0]
    for m in s.select('meta[property="og:image"], meta[name="og:image"], meta[property="og:image:secure_url"], meta[name="twitter:image"]'):
        found.append(m.get("content") or "")
    host = up.urlparse(url).netloc.removeprefix("www.")
    if host in CONTENT_IMG:
        found += [i.get("src") or "" for i in s.select(CONTENT_IMG[host])]
    for u in found:
        u = up.urljoin(url, _html.unescape(u.strip()))
        if usable(u) and u.rstrip("/") != url.rstrip("/") and not u.startswith(url.rstrip("/") + "/var/"):   # an empty picture field gives the page's own address (Laurelthirst)
            return u
    return ""


def room_pictures(text, url):
    """[(words beside it, kind, address)] on a room's page. kind: 'poster', or 'site' for a band's own site."""
    s, out, here = _soup(text), [], up.urlparse(url).netloc.removeprefix("www.")
    for x in s(["script", "style", "nav", "footer"]):
        x.extract()
    for i in s.select("img[alt]"):
        u = up.urljoin(url, i.get("src") or "")
        file = words(re.sub(r"[-_.]", " ", up.unquote(u.rsplit("/", 1)[-1])))
        if len(words(i["alt"]) & file) >= 2 and re.search(r"(?i)logo", u):   # "uss-improvise-logo-4.jpg" is that show's art, not the room's
            u2 = re.sub(r"(?i)logo", "", u)
        else:
            u2 = u
        if words(i["alt"]) and usable(u2):
            out.append((words(i["alt"]), "poster", u))
    for a in s.select("a[href]"):
        u = up.urljoin(url, a["href"])
        p = up.urlparse(u)
        if p.scheme not in ("http", "https"):
            continue
        if re.search(r"(?i)\.(jpe?g|png|webp)$", p.path):
            cell = a.find_parent(["td", "li"])   # a "poster" link sits in its night's box
            if cell is not None and usable(u):
                n = re.match(r"\s*(\d{1,2})\b", cell.get_text(" "))
                out.append((words(cell.get_text(" ")) | ({f"#{int(n.group(1))}"} if n else set()), "cell", u))   # "#27": the box's own day
        elif here not in p.netloc and not SOCIAL.search(p.netloc):
            name = a.get_text(" ", strip=True)
            if re.fullmatch(r"(?i)(web ?site|web|link|more( info)?|here)?", name):   # "Fri Jan 8 7pm - Frank Kohl Trio ... Website"
                box = a.find_parent(["p", "li", "td", "div"])
                before = []
                for t in a.find_all_previous(string=True, limit=40):
                    if box is None or box not in t.parents or (t.find_parent("a") is not None and t.find_parent("a") is not a):
                        break
                    before.append(str(t))
                line = re.split(r"(?i)\b\d{1,2}(?::\d\d)?\s*[ap]m\s*-", " ".join(reversed(before)))[-1]   # the last set named, not the one above it
                out.append((words(line), "cell-site", u))
            elif words(name):
                out.append((words(name), "site", u))
    return out


_MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_DAY = re.compile(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*,?\s*(\d{1,2})(?:st|nd|rd|th)?\b(?!\s?:\d)|\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b"
                  r"|\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?\s+(\d{1,2})\.(\d{1,2})\b")


_SIZES = re.compile(r"_\d\d_[0-9a-f]{10,}(?=\.)|-\d+x\d+(?=\.)|\?.*$")


def days(text):
    """{(month, day)} named in a card's words."""
    return {(_MON[m.group(1).lower()], int(m.group(2))) if m.group(1) else (int(m.group(3) or m.group(5)), int(m.group(4) or m.group(6)))
            for m in _DAY.finditer(text or "")}


def _src(i):
    """An <img>'s address, lazy-loaded or not."""
    for k in ("data-src", "data-lazy-src", "data-image", "data-original", "src"):
        u = i.get(k) or ""
        if u and not u.startswith("data:"):
            return u
    return ((i.get("srcset") or i.get("data-srcset") or "").split(",")[0].split() or [""])[0]


def room_cards(text, url):
    """[(words, days, words of the picture's name, address)]: each picture with the widest box it has to itself."""
    s, out = _soup(text), []
    for x in s(["script", "style", "nav", "footer"]):
        x.extract()
    for i in s.select("img"):
        u = up.urljoin(url, _src(i))
        if not usable(u):
            continue
        box = i
        while box.parent is not None and box.parent.name not in ("body", "html", "[document]"):
            if {_src(x) for x in box.parent.select("img") if _src(x)} - {_src(i)} or len(box.parent.get_text(" ", strip=True)) > 700:
                break
            box = box.parent
        near = box.get_text(" ", strip=True)
        name = words(i.get("alt")) | words(re.sub(r"[-_.]", " ", up.unquote(up.urlparse(u).path.rsplit("/", 1)[-1])))
        out.append((words(near), days(near), name, u))
    return out


def card_links(text, url):
    """[(words, days around it, address)]: each link whose own words could be a show's name."""
    s, out = _soup(text), []
    for a in s.select("a[href]"):
        u = up.urljoin(url, a["href"]).split("#")[0]
        w = words(a.get_text(" ")) or words(a.get("aria-label") or a.get("title"))
        if not w or len(w) > 25 or not u.startswith("http") or u.rstrip("/") == url.rstrip("/"):
            continue
        box = a
        while box.parent is not None and box.parent.name not in ("body", "html", "[document]") and len(box.parent.get_text(" ", strip=True)) < 400:
            box = box.parent
            if days(box.get_text(" ")):
                break
        out.append((w, days(box.get_text(" ")), u))
    return out


def link_match(show, links):
    """The page linked under this show's name on this night, or ''."""
    first, d = lead(show) - words(show.get("venue")), show.get("date") or "0000-00-00"
    if not first or (len(first) == 1 and (len(next(iter(first))) < 6 or first <= _VAGUE)):
        return ""
    night = (int(d[5:7]), int(d[8:10]))
    fits = {u for w, on, u in links if first <= w and night in on and days(re.sub(r"[-_/]", " ", up.unquote(up.urlparse(u).path))) <= {night}}   # never another night's page
    return fits.pop() if len(fits) == 1 else ""


def card_match(show, cards):
    """The picture whose card has this show's headliner and this night. A card with no date counts only when the picture
    itself is named for the whole show. Two different undated pictures that both fit: can't tell, so none."""
    first = lead(show) - words(show.get("venue"))
    if not first or first <= _VAGUE:
        return ""
    whole = words(show.get("title")) - words(show.get("venue"))
    short = len(first) == 1 and len(next(iter(first))) < 6   # "Fly", "CID": the picture must carry the name too
    d = show.get("date") or ""
    night = (int(d[5:7]), int(d[8:10])) if re.match(r"\d{4}-\d\d-\d\d", d) else None
    for w, on, name, u in cards:   # its name and its night: the first such poster
        if night in on and first <= (name & w if short else w):
            return u
    fits = {}
    for w, on, name, u in cards:   # no date beside it: the whole name, not just "Sunday Headliners", and only one such picture
        if not on and not short and whole <= name:
            fits.setdefault(_SIZES.sub("", u), u)   # one poster in two sizes is one poster
    return next(iter(fits.values())) if len(fits) == 1 else ""


def band_photos(city):
    """{act's words: picture} from band_photos.json: regulars at rooms that post no pictures, each photo taken from the
    band's own site and looked at by hand. Add one only when the site names the band's city, its rooms or its members."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "band_photos.json")) as f:
            return {words(n) - _SIZE: u for n, u in json.load(f).get(city, {}).items()}
    except (OSError, ValueError) as e:
        print(f"  note: posters: band_photos.json not read ({e})")
        return {}


def comic_photo(name, get=None):
    """A comic's own photo from Ticketmaster's comedy acts (Jay Leno at Flappers, Jan 1 2027: the club's site keeps readers out).
    Only when exactly one act has exactly this name and a picture of its own, not a stock one. None: couldn't ask."""
    key = os.environ.get("TM_API_KEY")
    if not key and not get:
        return None
    try:
        if get:
            d = get(name)
        else:
            import requests
            r = requests.get("https://app.ticketmaster.com/discovery/v2/attractions.json", timeout=15,
                             params={"apikey": key, "keyword": name, "classificationName": "comedy", "size": 20})
            if not r.ok:
                return None
            d = r.json()
    except Exception:   # the message could hold the key
        return None
    plain = lambda x: " ".join(re.findall(r"[^\W_]+", re.sub(r"['\u2019]", "", x or "").lower()))
    acts = [a for a in (d.get("_embedded") or {}).get("attractions") or [] if plain(a.get("name")) == plain(name)
            and any(((c.get("genre") or {}).get("name") or "") == "Comedy" for c in a.get("classifications") or [])]
    own = [[i for i in a.get("images") or [] if "/dam/a/" in (i.get("url") or "") and not i.get("fallback")] for a in acts]
    own = [x for x in own if x]
    if len(own) != 1:
        return ""
    return min(own[0], key=lambda i: (i.get("ratio") != "16_9", abs((i.get("width") or 0) - 1024)))["url"]


def lead(show):
    """The headliner's words: the title up to the first support marker."""
    return words(re.split(r"(?i)\s+(?:w/|with|feat\.?|featuring)\s*|\s*[,(:\u2022|]|\s+[-\u2013]\s+", show.get("title") or "")[0])


def match(show, found, weekly=False):
    """The picture on a room's page that belongs to this show: (kind, address) or None. A poster in a calendar box is for
    that day only, and never for a show that's on many nights: Little Red Hen's Sunday jam wore the flyer of a farewell
    show from the same box (Jan 1 2027)."""
    title = words(show.get("title")) - words(show.get("venue"))
    first = lead(show)
    for w, kind, u in found:
        if kind == "cell" and (weekly or "#" + (show.get("date") or "")[8:].lstrip("0") not in w):
            continue
        if kind == "poster" and same(title, w - words(show.get("venue"))):
            return kind, u
        if kind in ("cell", "cell-site") and title and title <= w and (len(title) >= 2 or len(next(iter(title))) >= 6):
            return kind, u
        if kind == "site" and first and w == first:
            return kind, u
    return None


def _alive(u):
    import requests
    try:
        r = requests.get(u, stream=True, timeout=12, headers={"User-Agent": "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"})
        kind = r.headers.get("Content-Type", "")
        r.close()
        return r.status_code in (401, 403, 406, 429, 503) or (r.ok and not kind.startswith("text/"))
    except requests.RequestException:
        return False


def keep_copy(u, folder, base):
    """A picture its site serves only over http, which a phone or browser won't show on our https page: a small copy on
    ours. Returns its address, or '' if it can't be read."""
    import hashlib, io
    name = hashlib.sha1(u.encode()).hexdigest()[:16] + ".jpg"
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        import requests
        from PIL import Image
        try:
            r = requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"})
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            if min(im.size) < 80:
                return ""
            im.thumbnail((900, 900))
            os.makedirs(folder, exist_ok=True)
            im.save(path, "JPEG", quality=82)
        except Exception as e:
            print(f"  note: posters: no copy of {u}: {type(e).__name__}: {str(e)[:80]}")
            return ""
    return base + name


class Finder:
    def __init__(self, cache_path, today, fetchers=None, pause=PAUSE, alive=_alive):
        self.alive = alive
        self.path, self.today, self.pause = cache_path, today, pause
        try:
            self.cache = json.load(open(cache_path))
            if self.cache.pop("rules", 0) != RULES:
                self.cache = {}
        except Exception:
            self.cache = {}
        self.browser = None
        if fetchers is None:
            import scrape_venues as sv
            import fetch_headless as fh
            fetchers = (sv.fetch, sv.fetch_tls)
            self.browser = lambda u: fh.fetch_headless(u, settle_s=6)
        self.fetchers, self.robots, self.end = fetchers, {}, time.time() + BUDGET_S
        self.opened = self.asked = 0

    def get(self, url):
        err = None
        for f in self.fetchers:
            try:
                self.opened += 1
                return f(url)
            except Exception as e:
                err = e
                code = getattr(getattr(e, "response", None), "status_code", None)
                if code in (404, 410):
                    break
        raise err

    def allowed(self, url):
        p = up.urlparse(url)
        if p.netloc not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                rp.parse(self.fetchers[0](f"{p.scheme}://{p.netloc}/robots.txt").splitlines())
            except Exception:
                rp = None
            self.robots[p.netloc] = rp
        rp = self.robots[p.netloc]
        return rp is None or rp.can_fetch("PortlandLive", url)

    def fresh(self, url):
        c = self.cache.get(url)
        if not c:
            return False
        age = (self.today - datetime.date.fromisoformat(c["read"])).days
        return age < (NONE_DAYS if not c.get("img") else LOOK_AGAIN if url.startswith("http") else GOOD_DAYS)

    def _host(self, jobs):
        """One site, one page at a time. A site whose first pages all come back empty is left alone until next build."""
        empty = 0
        for url, event in jobs[:PER_HOST]:
            if time.time() > self.end or empty >= GIVE_UP:
                break
            try:
                img = page_image(self.get(url), url, event) if self.allowed(url) else ""
            except Exception as e:
                empty += 1
                self.note.setdefault(up.urlparse(url).netloc, f"{type(e).__name__}: {str(e)[:80]}")
                continue   # not remembered: an old picture, if any, stays
            self.cache[url] = {"img": img, "read": self.today.isoformat()}
            empty = 0 if img else empty + 1
            time.sleep(self.pause)

    def read(self, jobs):
        """jobs: {page: is it an event's page}. Fills the cache for the ones not known yet."""
        self.note = {}
        by = collections.OrderedDict()
        for url, event in sorted(jobs.items(), key=lambda j: bool(self.image(j[0]))):   # pages without a picture yet go first
            if not self.fresh(url):
                by.setdefault(up.urlparse(url).netloc, []).append((url, event))
        if by:
            with ThreadPoolExecutor(8) as ex:
                list(ex.map(self._host, by.values()))
        for h, why in self.note.items():
            print(f"  note: posters: {h}: {why}")

    def read_cards(self, pages):
        """Shared calendar pages, read afresh each build (they change), one at a time per site. {page: drawn by script}"""
        self.cards, self.links = {}, {}
        by = collections.defaultdict(list)
        for u, browser in pages.items():
            by[up.urlparse(u).netloc].append((u, browser))

        def host(jobs):
            for u, browser in jobs[:4]:
                if time.time() > self.end:
                    return
                try:
                    if not self.allowed(u):
                        continue
                    t = self.get(u)
                    if browser and self.browser:
                        t = self.browser(u)
                    self.cards[u], self.links[u] = room_cards(t, u), card_links(t, u)
                except Exception as e:
                    print(f"  note: posters: {up.urlparse(u).netloc}: {type(e).__name__}: {str(e)[:80]}")
                time.sleep(self.pause)
        if by:
            with ThreadPoolExecutor(8) as ex:
                list(ex.map(host, by.values()))

    def image(self, url):
        return (self.cache.get(url) or {}).get("img") or ""

    def check(self, imgs):
        """Does each picture open on an https page? A refusal (403) is the site's robot door, not a missing file."""
        def one(u):
            if not self.fresh("img " + u):
                ok = self.alive(u)
                self.cache["img " + u] = {"img": "ok" if ok else "", "read": self.today.isoformat()}
        with ThreadPoolExecutor(12) as ex:
            list(ex.map(one, imgs))
        return {u for u in imgs if self.cache["img " + u]["img"]}

    def save(self, keep):
        self.cache = {u: c for u, c in self.cache.items() if u in keep}
        with open(self.path, "w") as f:
            json.dump(dict(self.cache, rules=RULES), f, indent=0, sort_keys=True, ensure_ascii=False)


def own_page(show, titles):
    """The page about this show alone: not a home page, nor an address several different shows share."""
    for k in ("venueUrl", "ticketUrl"):
        u = show.get(k) or ""
        p = up.urlparse(u)
        if p.scheme in ("http", "https") and p.path.strip("/") and len(titles[u]) == 1 and p.netloc.removeprefix("www.") not in CLOSED and not SOCIAL.search(p.netloc) \
                and not re.fullmatch(r"(?i)/?(pages/)?(events?|calendar|shows?|schedule|tickets|music|live-music|special-events|events-calendar|upcoming-shows)(\.\w+)?/?", p.path):
            yield u


def fill(shows, cache_path, today, fetchers=None, pause=PAUSE, alive=_alive, city="", homes=None, copy=keep_copy, comics=comic_photo):
    """Give pictures to the shows that have none. homes: {room: its site}. Returns {how: count}."""
    blank = [s for s in shows if not (s.get("imageUrl") or "").startswith("http") or STOCK.search(s["imageUrl"])]
    before, done = sum(1 for s in shows if not s.get("imageUrl")), collections.Counter()
    was, plain = {}, {}
    city = city or os.path.basename(os.path.dirname(os.path.abspath(cache_path)))   # austin/, seattle/, og/ (Portland)
    for s in shows:   # a reader's own picture on a site with no https
        if (s.get("imageUrl") or "").startswith("http://"):
            u = s["imageUrl"]
            s["imageUrl"] = "https://" + u[7:]
            plain[s["imageUrl"]] = u
            was[id(s)] = ("", "its calendar's own picture")

    def give(s, u, how):
        was.setdefault(id(s), (s.get("imageUrl") or "", how))
        s["imageUrl"] = re.sub(r"^http://", "https://", u)   # a phone or browser won't show an http picture on our https page
        if u.startswith("http://"):
            plain[s["imageUrl"]] = u
        done[how] += 1

    todo, nightly = [], collections.Counter((s.get("venue"), s.get("date")) for s in shows)
    for s in blank:
        if s.get("venue") in FLYERS and nightly[(s["venue"], s.get("date"))] == 1 and len(s.get("date") or "") == 10:
            flyer = lambda also="": FLYERS[s["venue"]].format(y=s["date"][:4], m=s["date"][5:7], d=s["date"][8:] + also)
            if not any(alive(flyer(x)) for x in "bcd"):   # a second flyer that night is for a show we don't list: can't tell whose is whose
                give(s, flyer(), "the night's flyer")
            continue
        if s.get("venue") in SERIES and not s.get("imageUrl"):
            give(s, SERIES[s["venue"]], "the club's own picture")
        else:
            todo.append(s)
    f = Finder(cache_path, today, fetchers, pause, alive)

    # 2. each show's own page
    titles = collections.defaultdict(set)
    for s in shows:
        for k in ("venueUrl", "ticketUrl"):
            titles[s.get(k) or ""].add((s.get("title") or "").lower())
    pages = {id(s): list(own_page(s, titles)) for s in todo}
    jobs = {u: True for s in sorted(todo, key=lambda s: s.get("date") or "") for u in pages[id(s)]}
    # 3. each room's page, and the band sites it links
    found, sites = {}, {}
    for room, urls in ROOM_PAGES.items():
        mine = [s for s in todo if s.get("venue") == room]
        for url in urls if mine else ():
            try:
                found.setdefault(room, []).extend(room_pictures(f.get(url), url))
            except Exception as e:
                print(f"  note: posters: {room}: {type(e).__name__}: {str(e)[:80]}")
        nights = collections.defaultdict(set)
        for s in shows:
            if s.get("venue") == room:
                nights[words(s.get("title"))].add(s.get("date"))
        for s in mine:
            hit = match(s, found.get(room) or [], weekly=len(nights[words(s.get("title"))]) > 1)
            if hit:
                sites[id(s)] = hit
                if hit[0].endswith("site"):
                    jobs[hit[1]] = False
    # a page several shows share (the room's calendar or home page): cards with one picture, the name and the night
    shared = collections.defaultdict(list)
    for s in todo:
        for u in dict.fromkeys([s.get("venueUrl") or "", (homes or {}).get(s.get("venue")) or ""] + CARD_PAGES.get(s.get("venue"), [])):
            p_ = up.urlparse(u)
            if id(s) not in sites and u not in pages[id(s)] and p_.scheme in ("http", "https") and not SOCIAL.search(p_.netloc) \
                    and p_.netloc.removeprefix("www.") not in CLOSED | {"ticketmaster.com", "ticketweb.com"}:
                shared[u].append(s)
    f.read_cards({u: any(s.get("venue") in BROWSER_ROOMS for s in rows) for u, rows in shared.items()})
    for u, rows in shared.items():
        cards = f.cards.get(u) or []
        hits = {id(s): card_match(s, cards) for s in rows}
        by = collections.defaultdict(list)
        for s in rows:
            if hits[id(s)]:
                by[hits[id(s)]].append(words(s.get("title")))
        for s in rows:
            if hits[id(s)] and id(s) not in sites and related(by[hits[id(s)]]):   # one picture on unrelated shows is a month's flyer
                sites[id(s)] = ("poster", hits[id(s)])
            link = "" if id(s) in sites else link_match(s, f.links.get(u) or [])
            host = up.urlparse(link).netloc.removeprefix("www.")
            if link and link not in pages[id(s)] and host not in CLOSED and not SOCIAL.search(host):
                pages[id(s)].append(link)
                jobs[link] = True
    f.read(jobs)
    # one picture on several different shows' pages is the site's, not theirs
    users = collections.defaultdict(set)
    for s in todo:
        for u in pages[id(s)]:
            if f.image(u):
                users[f.image(u)].add(words(s.get("title")))
    left = []
    for s in todo:
        img = next((f.image(u) for u in pages[id(s)] if f.image(u) and len(users[f.image(u)]) < 4 and related(users[f.image(u)])), "")
        if img:
            give(s, img, "the show's own page")
            continue
        kind, u = sites.get(id(s), ("", ""))
        img = f.image(u) if kind.endswith("site") else u
        if img:
            give(s, img, "the band's own site" if kind.endswith("site") else "the room's page")
            s["_actPhoto"] = kind.endswith("site")
        else:
            left.append(s)

    # 4. a regular's photo from its own site, by hand
    byhand, rest = band_photos({"og": "portland"}.get(city, city)), []
    for s in left:
        img = byhand.get(lead(s) - _SIZE) or byhand.get(words((s.get("ak") or [""])[0]) - _SIZE)
        if img:
            give(s, img, "a band photo picked by hand")
        else:
            rest.append(s)
    left = rest

    # 5. a comic's photo from Ticketmaster: a title that is one person's name, or nearly (two to four words)
    names = collections.OrderedDict()
    for s in left:
        who = re.sub(r"\s+(?:TBD|LIVE)$", "", s.get("title") or "", flags=re.I).strip()
        if s.get("contentType") == "comedy" and 2 <= len(who.split()) <= 4 and not (words(who) & _NOT_A_NAME) and not re.search(r"[\d:!&]|\b(and|with|the|of|at|in)\b", who, re.I):
            names.setdefault(who, []).append(s)
    for who, rows in names.items():
        k = "comic " + who.lower()
        if not f.fresh(k) and f.asked < 120:
            u = comics(who)
            f.asked += 1
            if u is not None:
                f.cache[k] = {"img": u, "read": today.isoformat()}
            time.sleep(0.25 if pause else 0)
        jobs[k] = True   # kept in the cache
        for s in rows if f.image(k) else ():
            give(s, f.image(k), "the comic's own photo")
            left = [x for x in left if x is not s]

    # 6. the same act's own picture elsewhere in this city, and the same show on another night in the same room
    acts, nights, shown = {}, collections.defaultdict(set), collections.defaultdict(set)
    for s in shows:
        shown[s.get("imageUrl") or ""].add(words(s.get("title")))
    for s in shows:
        img = s.get("imageUrl") or ""
        for a in s.get("actsV") or []:
            if usable(a.get("img") or ""):
                acts.setdefault((a.get("n") or "").lower(), a["img"])
        if not usable(img):
            continue
        ak = s.get("ak") or []
        if len(ak) == 1 and len(shown[img]) == 1 and (ACT_PHOTO.search(img) or s.get("_actPhoto")):
            acts.setdefault(ak[0], img)
        if words(s.get("title")) - _VAGUE:
            nights[(s.get("venue"), words(s.get("title")))].add(img)
    for s in left:
        head = (s.get("ak") or [""])[0]
        same_name = nights.get((s.get("venue"), words(s.get("title")))) or ()
        if len(same_name) == 1 and not _COMPANY.fullmatch((s.get("title") or "").strip()):   # two pictures under one name: different shows, can't tell
            give(s, min(same_name), "the same show on another night")
        elif len(head.split()) >= 2 and head in acts:
            give(s, acts[head], "the act's own photo")
    # 7. nothing found today: the picture an earlier build found for this very show stays until a new one turns up
    mark = lambda s: "show " + "|".join(s.get(k) or "" for k in ("venue", "date", "title"))
    kept = set()
    for s in left:
        if not usable(s.get("imageUrl")) and f.image(mark(s)):
            give(s, f.image(mark(s)), "found by an earlier build")
            kept.add(id(s))
    for s in shows:
        s.pop("_actPhoto", None)
    new = {s["imageUrl"] for s in shows if id(s) in was}
    good, dead = f.check(new), 0
    folder = os.path.join(os.path.dirname(os.path.abspath(cache_path)), "pics")
    where = f"https://rainorshows.com/{'og' if city in ('og', 'portland') else city}/pics/"
    copies = {u: copy(plain[u], folder, where) for u in sorted(new - good) if u in plain}
    for s in shows:
        if id(s) in was and copies.get(s["imageUrl"]):
            s["imageUrl"] = copies[s["imageUrl"]]
            good.add(s["imageUrl"])
    used = {os.path.basename(c) for c in copies.values() if c}
    for n in os.listdir(folder) if os.path.isdir(folder) else ():   # a past show's copy goes
        if n not in used:
            os.remove(os.path.join(folder, n))
    for s in shows:
        if id(s) in was and s["imageUrl"] not in good:
            s["imageUrl"], how = was[id(s)]
            done[how] -= 1
            dead += 1
    if dead:
        print(f"  note: posters: {dead} show(s) left blank, the picture doesn't open: {sorted(new - good)[:6]}")
    found_now = set()
    for s in shows:
        if id(s) in was and usable(s.get("imageUrl")) and "rainorshows.com/" not in s["imageUrl"]:
            if id(s) not in kept:
                f.cache[mark(s)] = {"img": s["imageUrl"], "read": today.isoformat()}
            found_now.add(mark(s))
    f.save(set(jobs) | {"img " + u for u in new} | found_now)
    stock = 0
    for s in shows:   # Nick, Jan 1 2027: the default card, never Ticketmaster's stock singer or crowd
        if STOCK.search(s.get("imageUrl") or ""):
            s["imageUrl"] = ""
            stock += 1
        for a in s.get("actsV") or []:   # the band and festival pages read these
            if STOCK.search(a.get("img") or ""):
                a["img"] = ""
    if stock:
        print(f"  note: posters: {stock} show(s) had only a stock photo and get the default card")
    now = sum(1 for s in shows if not s.get("imageUrl"))
    print(f"  Posters: {before} show(s) had none, {now} still do; {f.opened} page(s) opened; {dict(done)}")
    rooms = collections.Counter(s.get("venue") for s in shows if not s.get("imageUrl"))
    if rooms:
        print("  Posters still missing: " + ", ".join(f"{v} {n}" for v, n in rooms.most_common(25)))
    return dict(done)


def main(city):
    """python3 posters.py <city>: what a build would find now for the shows without a picture. Opens no calendars and
    changes no listings; writes og/poster-audit/<city>-finds.json."""
    here = os.path.dirname(os.path.abspath(__file__))
    folder = "" if city == "portland" else city
    shows = json.load(open(os.path.join(here, folder, "shows.json"), encoding="utf-8"))["shows"]
    was = [s.get("imageUrl") or "" for s in shows]
    homes = {}
    if folder:
        import importlib
        homes = {k: v[2] for k, v in importlib.import_module("city_" + city).VENUES.items() if len(v) > 2}
    fill(shows, os.path.join("/tmp", f"{city}-posters.json"), datetime.date.today(), city=city, homes=homes)
    new = [[s["venue"], s["date"], s["title"], s["imageUrl"]] for s, w in zip(shows, was) if s.get("imageUrl") and s["imageUrl"] != w]
    out = os.path.join(here, "og", "poster-audit")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, city + "-finds.json"), "w", encoding="utf-8") as f:
        json.dump(new, f, indent=0, ensure_ascii=False)
    print(f"{city}: {len(new)} new picture(s)")


if __name__ == "__main__":
    import sys
    main(sys.argv[1])
