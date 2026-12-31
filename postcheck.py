#!/usr/bin/env python3
"""Is the thing a post talks about really up? (Nick, Dec 31 2026: "if we are posting something, the thing we're
posting about has to be up and going. That needs to be something you check, not me.")
Reads the LIVE site, never the repo. Prints one line per link and exits 1 if anything isn't ready: then don't post.
Exit 2 (LOOK) means part of it couldn't be checked from this computer: open it in a browser first.

    python3 postcheck.py --history portland [2026-12-31]     On This Day: story, its page and its picture
    python3 postcheck.py --tonight [2026-12-31]              the noon TONIGHT posts, Facebook and Instagram
    python3 postcheck.py --tonight --city seattle [date]     the same for another city
    python3 postcheck.py --text "<caption>" [--about "<act>"]  every link in a caption (or pass bare links)

A pass means the pages load, are the right ones, and their pictures load. For a claim about how something works,
still open it and try it."""
import datetime as dt, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
SITE = "https://rainorshows.com"
HAND = "by hand: "   # couldn't be checked from here, so look at it in a browser before posting
# Site pages that are empty or change under a post: link to the exact story or show instead.
MOVING = re.compile(r"^(/[a-z-]+)?/history/?$|^(/[a-z-]+)?/?#/history/?$")

def today(): return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()

def get(url):
    """(status, content type, body) of the live address, past the site's cache."""
    p = urllib.parse.urlsplit(url)
    q = p.query + ("&" if p.query else "") + f"cb={int(time.time())}" if p.netloc.endswith("rainorshows.com") else p.query
    u = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;="), q, ""))
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; link check)"})
    for turn in range(2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r: return r.status, r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e: return e.code, "", b""
        except Exception as e: err = str(e)
        time.sleep(2)
    return 0, err, b""

def words(s): return re.sub(r"[^a-z0-9]+", " ", html.unescape(s or "").lower()).strip()

def meta(page, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), page)
    return html.unescape(m.group(1)) if m else ""

def picture(url):
    st, kind, body = get(url)
    if st == 0 and "proxy" in kind.lower(): return HAND + f"look at this picture in a browser, this computer can't open its host: {url}"
    real = kind.startswith("image/") or body[:3] == b"\xff\xd8\xff" or body[:4] in (b"\x89PNG", b"GIF8") or body[8:12] == b"WEBP"   # some hosts label pictures wrong
    return "" if st == 200 and real and len(body) > 2000 else f"picture isn't up ({st or kind}): {url}"

def feed(path):
    st, _, body = get(SITE + path)
    try: return json.loads(body) if st == 200 else None
    except ValueError: return None

def history(city, day, about=""):
    d = feed(f"/history/{city}.json"); name = f"{city} {day}"
    if d is None: return f"{name}: the story list won't load"
    e = next((x for x in d.get("entries", []) if x["date"] == day), None)
    if not e: return f"{name}: no story is up for this day"
    if not e.get("body", "").strip(): return f"{name}: the story is empty"
    if day > today(): return f"{name}: the story stays hidden until {day}"
    if about and words(about) not in words(e["artist"] + " " + e["body"]): return f"{name}: the story is about {e['artist']}, not {about}"
    base = f"{SITE}/history/" + ("" if city == "portland" else city + "/") + f"{day}/"
    st, _, body = get(base)
    if st != 200: return f"{base}: {st or 'no answer'}"
    page = body.decode("utf-8", "replace")
    if words(re.sub(r"\(.*?\)", "", e["artist"])) not in words(meta(page, "og:title")): return f"{base}: page is titled {meta(page, 'og:title')!r}, the story is {e['artist']}"
    return picture(base + "card.jpg")

def link(url, about="", day=""):
    """'' when fine, else what's wrong."""
    p = urllib.parse.urlsplit(url); route = p.path + ("#" + p.fragment if p.fragment else "")
    ours = p.netloc in ("rainorshows.com", "www.rainorshows.com")
    if ours and MOVING.match(route): return f"{url}: this page changes every day; link to that day's own page"
    if ours:
        m = re.match(r"^/history/(?:([a-z-]+)/)?(\d{4}-\d\d-\d\d)/?$", route)
        if m: return history(m.group(1) or "portland", m.group(2), about)
        m = re.match(r"^(?:/([a-z-]+))?/?#/history/(\d{4}-\d\d-\d\d)$", route)
        if m: return history(m.group(1) or "portland", m.group(2), about)
        if p.fragment.startswith("/"): return f"{url}: can't check an in-page address; open it in a browser"
    st, kind, body = get(url)
    if st == 0 and "proxy" in kind.lower(): return HAND + f"open this page in a browser, this computer can't reach it: {url}"
    if st != 200: return f"{url}: {st or 'no answer (' + kind + ')'}"
    page = body.decode("utf-8", "replace")
    if not ours: return ""
    m = re.search(r"/show/(\d{4}-\d\d-\d\d)-", p.path)
    if m and m.group(1) < (day or today()): return f"{url}: that show was {m.group(1)}"
    if m and day and m.group(1) != day: return f"{url}: that show is {m.group(1)}, the post is for {day}"
    if about and words(about) not in words(meta(page, "og:title") + " " + meta(page, "og:description") + " " + (re.search(r"<title>(.*?)</title>", page, re.S) or ["", ""])[1]):
        return f"{url}: the page doesn't mention {about}"
    img = meta(page, "og:image")
    return picture(urllib.parse.urljoin(url, img)) if img else f"{url}: no picture for the preview"

def tonight(day, city="portland"):
    d = feed("/og/tonight/posts.json" if city == "portland" else f"/{city}/tonight/posts.json")
    if d is None: return ["the list of TONIGHT posts won't load"]
    e = next((x for x in d.get("posts", []) if x["date"] == day), None)
    if not e: return [f"no TONIGHT post is ready for {day}"]
    out = []
    if e.get("message"):
        out.append(link(e["link"], day=day))
        if e.get("image"): out.append(picture(e["image"]))   # other cities: Facebook's own picture
        elif city != "portland": out.append("Facebook: no picture")
    if e.get("ig_message"):
        out.append(picture(e["ig_image"]) if e.get("ig_image") else "Instagram: no picture")
        if e.get("ig_link"): out.append(link(e["ig_link"], day=day))
    return out or [f"nothing to post on {day}"]

def main(a):
    def opt(k):
        if k in a: i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
        return ""
    about = opt("--about")
    if "--history" in a:
        city = opt("--history"); res = [(f"{city} story", history(city, a[0] if a else today(), about))]
    elif "--tonight" in a:
        city = opt("--city") or "portland"; a.remove("--tonight"); res = [("TONIGHT", x) for x in tonight(a[0] if a else today(), city)]
    else:
        text = opt("--text") + " " + " ".join(a)
        urls = [u.rstrip(".,!?)") for u in re.findall(r"https?://\S+|(?<![\w/.@])rainorshows\.com[^\s]*", text)]
        res = [(u, link(u if u.startswith("http") else "https://" + u, about)) for u in dict.fromkeys(urls)]
        if not res: res = [("caption", HAND + "no link in it: open what it talks about by hand")]
    for what, bad in res: print("UP  " + what if not bad else "LOOK  " + bad[len(HAND):] if bad.startswith(HAND) else "NOT READY  " + bad)
    bad = [b for _, b in res if b]
    return 0 if not bad else 2 if all(b.startswith(HAND) for b in bad) else 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
