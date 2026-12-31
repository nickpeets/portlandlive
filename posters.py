"""Posters for shows whose calendar gave none (Dec 31 2026, Nick: "We want total coverage, like we say").

fill(shows, cache_path, today) runs last in every city's build, on rows with no picture or only Ticketmaster's stock
one, and tries in order:
  1. the room's one standing show (SERIES): the club's own picture of it
  2. the show's own page: its JSON-LD or og:image (Creek and the Cave, The Green Room, Vulcan, Laughs, Eventbrite...)
  3. the room's page (ROOM_PAGES): a poster beside the show's name, or the band's own site when the room links it
  4. band_photos.json: regulars at rooms that post none, looked at by hand
  5. the same act's own picture from another listing in this city (never a dated poster from another night)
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
CONTENT_IMG = {"laughscomedyclub.com": "img[src*='/uploads/']"}   # sites with no og:image whose page holds only its own poster

JUNK = re.compile(r"(?i)logo[^/]*$|partner-logos/|sitesv-images-rt/|favicon|placeholder|branding|wordmark|empty_image|default[-_.]|/icons?[/_-]|site-?icon|loading|blank\.|spinner|"
                  r"avatar|gravatar|pixel|\.svg(\?|$)|\.gif(\?|$)|cropped-\d+x\d+")
STOCK = re.compile(r"//s1\.ticketm\.net/dam/c/")      # Ticketmaster's stock crowd shot, not a poster
ACT_PHOTO = re.compile(r"//s1\.ticketm\.net/dam/a/|static\.spotapps\.co/|files\.elfsightcdn\.com/|timelyapp-static\.time\.ly/|images\.zoogletools\.com/")
SOCIAL = re.compile(r"(?i)(^|\.)(facebook|fb|instagram|twitter|x|tiktok|youtube|youtu|spotify|google|apple|yelp|linktr|threads|soundcloud|"
                    r"wordpress|statcounter|ticketmaster|goo|bit)\.(com|be|me|net|ee|gl|ly|gle)$")
_STOP = set("a an and at by feat featuring for from in live of on presents show the to tonight w with 2026 2027 2028".split())
CLOSED = {"comedymothership.com"}   # turns automatic readers away: its pictures come with the hand-read list (mothership_read.js)
_SIZE = frozenset("band duo trio quartet friends".split())   # one act in several sizes
_VAGUE = frozenset("music band bands dj djs night party tba tbd private event special guest guests".split())   # not a show's name

RULES = 2                           # raise it when the rules above change: every page is read afresh
GOOD_DAYS, NONE_DAYS = 14, 3        # how long a found picture / an empty page is believed
PER_HOST, GIVE_UP, PAUSE, BUDGET_S = 90, 12, 0.7, 420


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
        if usable(u):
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
                out.append((words(cell.get_text(" ")), "cell", u))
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


def band_photos(city):
    """{act's words: picture} from band_photos.json: regulars at rooms that post no pictures, each photo taken from the
    band's own site and looked at by hand. Add one only when the site names the band's city, its rooms or its members."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "band_photos.json")) as f:
            return {words(n) - _SIZE: u for n, u in json.load(f).get(city, {}).items()}
    except (OSError, ValueError) as e:
        print(f"  note: posters: band_photos.json not read ({e})")
        return {}


def lead(show):
    """The headliner's words: the title up to the first support marker."""
    return words(re.split(r"(?i)\s+(?:w/|with|feat\.?|featuring)\s*|\s*[,(:\u2022|]|\s+[-\u2013]\s+", show.get("title") or "")[0])


def match(show, found):
    """The picture on a room's page that belongs to this show: (kind, address) or None."""
    title = words(show.get("title")) - words(show.get("venue"))
    first = lead(show)
    for w, kind, u in found:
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
        if fetchers is None:
            import scrape_venues as sv
            fetchers = (sv.fetch, sv.fetch_tls)
        self.fetchers, self.robots, self.end = fetchers, {}, time.time() + BUDGET_S
        self.opened = 0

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
        return age < (GOOD_DAYS if c.get("img") else NONE_DAYS)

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
        for url, event in jobs.items():
            if not self.fresh(url):
                by.setdefault(up.urlparse(url).netloc, []).append((url, event))
        if by:
            with ThreadPoolExecutor(8) as ex:
                list(ex.map(self._host, by.values()))
        for h, why in self.note.items():
            print(f"  note: posters: {h}: {why}")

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


def fill(shows, cache_path, today, fetchers=None, pause=PAUSE, alive=_alive, city=""):
    """Give pictures to the shows that have none. Returns {how: count}."""
    blank = [s for s in shows if not (s.get("imageUrl") or "").startswith("http") or STOCK.search(s["imageUrl"])]
    before, done = sum(1 for s in shows if not s.get("imageUrl")), collections.Counter()
    was = {}
    city = city or os.path.basename(os.path.dirname(os.path.abspath(cache_path)))   # austin/, seattle/, og/ (Portland)

    def give(s, u, how):
        was.setdefault(id(s), (s.get("imageUrl") or "", how))
        s["imageUrl"] = re.sub(r"^http://", "https://", u)   # a phone or browser won't show an http picture on our https page
        done[how] += 1

    todo = []
    for s in blank:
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
        for s in mine:
            hit = match(s, found.get(room) or [])
            if hit:
                sites[id(s)] = hit
                if hit[0].endswith("site"):
                    jobs[hit[1]] = False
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

    # 5. the same act's own picture elsewhere in this city, and the same show on another night in the same room
    acts, nights, shown = {}, {}, collections.defaultdict(set)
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
            nights.setdefault((s.get("venue"), words(s.get("title"))), img)
    for s in left:
        head = (s.get("ak") or [""])[0]
        img = nights.get((s.get("venue"), words(s.get("title"))))
        if img:
            give(s, img, "the same show on another night")
        elif len(head.split()) >= 2 and head in acts:
            give(s, acts[head], "the act's own photo")
    for s in shows:
        s.pop("_actPhoto", None)
    new = {s["imageUrl"] for s in shows if id(s) in was}
    good, dead = f.check(new), 0
    for s in shows:
        if id(s) in was and s["imageUrl"] not in good:
            s["imageUrl"], how = was[id(s)]
            done[how] -= 1
            dead += 1
    if dead:
        print(f"  note: posters: {dead} show(s) left blank, the picture doesn't open: {sorted(new - good)[:6]}")
    f.save(set(jobs) | {"img " + u for u in new})
    now = sum(1 for s in shows if not s.get("imageUrl"))
    print(f"  Posters: {before} show(s) had none, {now} still do; {f.opened} page(s) opened; {dict(done)}")
    rooms = collections.Counter(s.get("venue") for s in shows if not s.get("imageUrl"))
    if rooms:
        print("  Posters still missing: " + ", ".join(f"{v} {n}" for v, n in rooms.most_common(25)))
    return dict(done)
