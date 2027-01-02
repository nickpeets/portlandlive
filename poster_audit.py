#!/usr/bin/env python3
"""Every room, one by one: does its own site show pictures our listings miss? (Nick, Jan 1 2027: "check each and every one
of these venues ... make sure that you have the posters if they're there")

    python3 poster_audit.py <city> [<city> ...]     city keys, or portland; writes og/poster-audit/<city>.json

A room whose every show has its own picture is done. For the rest it opens the room's page, the pages of a few of the shows
without a picture, and the page each of those names link to, and writes down the pictures it finds beside each name.
Sites whose robots.txt says no, or that refuse the plain read, are marked and left alone. Run it before opening a city.
"""
import collections, json, os, re, sys, time
import urllib.parse as up
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
import requests
import posters as p

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (compatible; PortlandLive/1.0; listings aggregator)"}
LEAVE = {"comedymothership.com", "theelrey.com", "fondatheatre.com", "theroxy.com", "shrineauditorium.com", "thenovodtla.com",
         "theecho.com", "largo-la.com", "ticketmaster.com", "bandcamp.com", "treetix.com"}   # turned our reader away before
SAMPLE = 4


def blank(s):
    u = s.get("imageUrl") or ""
    return "none" if not u.startswith("http") else "stock" if p.STOCK.search(u) else ""


def host(u):
    return up.urlparse(u).netloc.lower().removeprefix("www.")


class Site:
    robots = {}

    def __init__(self):
        self.pages = []

    def allowed(self, u):
        root = "{0.scheme}://{0.netloc}".format(up.urlparse(u))
        if root not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = requests.get(root + "/robots.txt", headers=UA, timeout=15)
                rp.parse(r.text.splitlines() if r.ok and "<html" not in r.text[:400].lower() else [])
            except requests.RequestException:
                rp.parse([])
            self.robots[root] = rp
        return self.robots[root].can_fetch("PortlandLive", u)

    def open(self, u, render=False):
        rec = {"url": u, "how": "browser" if render else "plain"}
        self.pages.append(rec)
        if host(u) in LEAVE or p.SOCIAL.search(up.urlparse(u).netloc):
            rec["status"] = "left alone"
            return ""
        if not self.allowed(u):
            rec["status"] = "robots.txt says no"
            return ""
        try:
            if render:
                import fetch_headless
                t = fetch_headless.fetch_headless(u, settle_s=6)
            else:
                r = requests.get(u, headers=UA, timeout=25)
                rec["code"] = r.status_code
                if not r.ok:
                    rec["status"] = "refused" if r.status_code in (401, 403, 406, 429, 503) else "error"
                    return ""
                t = r.text
            rec["status"], rec["bytes"] = "read", len(t)
            time.sleep(1)
            return t
        except Exception as e:
            rec["status"] = f"error {type(e).__name__}: {str(e)[:90]}"
            return ""


def sources(i):
    """An <img>'s real address, lazy-loaded or not."""
    for k in ("data-src", "data-lazy-src", "data-image", "data-original", "src"):
        if i.get(k) and not i[k].startswith("data:"):
            yield i[k]
    for k in ("srcset", "data-srcset"):
        first = (i.get(k) or "").split(",")[0].split()
        if first and not first[0].startswith("data:"):
            yield first[0]


def look(text, url, shows):
    """{title: [pictures in the smallest box that holds the name]}, {title: link under the name}, every picture with its words."""
    s, hits, links, every = p._soup(text), collections.defaultdict(list), {}, []
    for x in s(["script", "style"]):
        x.extract()
    for i in s.select("img"):
        src = next((up.urljoin(url, x) for x in sources(i) if p.usable(up.urljoin(url, x))), "")
        if not src:
            continue
        box, near = i, i.get("alt") or ""
        for _ in range(7):
            box = box.parent
            if box is None or box.name in ("body", "html"):
                break
            near = (i.get("alt") or "") + " " + box.get_text(" ", strip=True)
            if len(near) > 25:
                break
        every.append([src, near[:160]])
        if len(near) < 900:
            w = p.words(near)
            for t in shows:
                tw = p.words(t)
                if tw and len(tw & w) >= max(1, round(len(tw) * .7)) and (len(tw & w) > 1 or len(next(iter(tw & w))) > 5):
                    hits[t].append(src)
    for b in s.select("[style*=background]"):
        m = re.search(r"url\(['\"]?(http[^'\")]+)", b.get("style") or "")
        if m and p.usable(m.group(1)):
            every.append([m.group(1), "background: " + b.get_text(" ", strip=True)[:120]])
    for a in s.select("a[href]"):
        w = p.words(a.get_text(" ") + " " + (a.get("title") or "") + " " + (a.get("aria-label") or ""))
        for t in shows:
            if t not in links and p.lead({"title": t}) and p.lead({"title": t}) <= w and len(w) < 30:
                u = up.urljoin(url, a["href"]).split("#")[0]
                if u.startswith("http") and u != url:
                    links[t] = u
    return hits, links, every


def room(name, rows, home):
    gaps = [s for s in rows if blank(s)]
    out = {"shows": len(rows), "none": sum(blank(s) == "none" for s in rows), "stock": sum(blank(s) == "stock" for s in rows)}
    if not gaps:
        return dict(out, result="has it")
    site, found, every = Site(), {}, []
    byname = collections.OrderedDict((s["title"], s) for s in sorted(gaps, key=lambda s: s["date"]))
    names = list(byname)
    shared = collections.Counter(s.get("venueUrl") for s in rows)
    calendar = [u for u, n in shared.most_common(1) if u and n > 1] or []
    tried = set()
    for render in (False, True):
        for u in list(dict.fromkeys(calendar + ([home] if home else [])))[:2]:
            t = site.open(u, render)
            if not t:
                continue
            h, links, ev = look(t, u, names)
            every += ev
            for k, v in h.items():
                found.setdefault(k, {"img": v[0], "on": u, "how": site.pages[-1]["how"]})
            for k in [k for k in links if k not in found][:SAMPLE]:
                if links[k] not in tried:
                    tried.add(links[k])
                    img = p.page_image(site.open(links[k]), links[k])
                    if img:
                        found[k] = {"img": img, "on": links[k], "how": "linked page"}
        for n in [n for n in names if n not in found][:SAMPLE]:   # the show's own page
            u = byname[n].get("venueUrl") or ""
            if u in tried and not render or not u or shared[u] > 1:
                continue
            tried.add(u)
            t = site.open(u, render)
            img = p.page_image(t, u) if t else ""
            ev = look(t, u, [n])[2] if t else []
            every += ev
            if img:
                found[n] = {"img": img, "on": u, "how": "own page"}
        if found or not any(x.get("status") == "read" for x in site.pages):
            break
    st = [x.get("status") or "" for x in site.pages]
    out["result"] = ("pictures we miss" if found else "no match found" if "read" in st
                     else "site says no" if any(x in ("robots.txt says no", "refused") for x in st) else "left alone" if "left alone" in st else "could not open")
    seen = list({e[0]: e for e in every}.values())
    return dict(out, found=found, pages=site.pages, gaps=names[:8], pictures=seen[:40])


def one(name, rows, home):
    """One room's trouble never stops the rest."""
    try:
        return room(name, rows, home)
    except Exception as e:
        return {"shows": len(rows), "none": sum(blank(s) == "none" for s in rows), "stock": sum(blank(s) == "stock" for s in rows),
                "result": "could not open", "found": {}, "pages": [], "pictures": [], "error": f"{type(e).__name__}: {str(e)[:120]}"}


def main(key):
    folder = "" if key == "portland" else key
    rows = json.load(open(os.path.join(HERE, folder, "shows.json"), encoding="utf-8"))["shows"]
    homes = {}
    if folder:
        import importlib
        homes = {k: v[2] for k, v in importlib.import_module("city_" + key).VENUES.items() if len(v) > 2}
    by = collections.defaultdict(list)
    for s in rows:
        by[s["venue"]].append(s)
    with ThreadPoolExecutor(6) as ex:
        res = dict(zip(by, ex.map(lambda v: one(v, by[v], homes.get(v) or ""), by)))
    os.makedirs(os.path.join(HERE, "og", "poster-audit"), exist_ok=True)
    with open(os.path.join(HERE, "og", "poster-audit", key + ".json"), "w", encoding="utf-8") as f:
        json.dump(dict(sorted(res.items())), f, indent=1, ensure_ascii=False)
    print(key, len(res), "rooms:", dict(collections.Counter(r["result"] for r in res.values())))
    for v, r in sorted(res.items(), key=lambda x: -(x[1]["none"] + x[1]["stock"])):
        if r["result"] != "has it":
            print(f"  {r['result']:17} {v}: {r['none']} blank, {r['stock']} stock of {r['shows']}; {len(r['found'])} found")


if __name__ == "__main__":
    for k in sys.argv[1:] or sys.exit(__doc__):
        main(k)
