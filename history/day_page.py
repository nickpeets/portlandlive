#!/usr/bin/env python3
"""A link page and picture for one On This Day entry (Dec 30 2026, Nick: the plain green picture on the
Facebook history posts is terrible). Each day gets its own address, because Facebook remembers one picture
per address:
    history/<date>/          Portland   -> /#/history/<date>
    history/seattle/<date>/  Seattle    -> /seattle/#/history/<date>
each with index.html (link preview tags, then opens the story) and card.jpg (1200x630, no photos).
Portland's newest day also becomes the picture on /history/ itself.

Run after adding the day's entry:  python3 history/day_page.py portland 2026-12-31
Prints the address to post. Needs Pillow.
The entry's "line" (about 40-65 characters, one true thing from the story) goes on the ticket under the band.
Seattle has its own colors and Instagram card (Nick picked "Raindrop", Dec 30 2026):
    python3 history/day_page.py seattle 2026-12-31 --instagram /tmp/ig.jpg   (1080x1350, not committed)"""
import datetime as dt, html, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
import tonight_post as tp
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
SITE = tp.SITE
DESIGN = "ticket"   # ticket | poster | year
S = 2; W, H = 1200, 630
FOREST, RUST, CREAM, INK = tp.FOREST, tp.RUST, tp.CREAM, tp.INK
AMBER, DARK = (233, 160, 102), (32, 49, 40)
NAVY, BLUE, SKY = (15, 47, 92), (26, 95, 180), (156, 192, 236)
# ticket colors: around the ticket, its shadow, frame and venue, artist, year
TICKET = {"PORTLAND": (RUST, (120, 50, 22), FOREST, RUST, RUST), "SEATTLE": (NAVY, (8, 28, 58), BLUE, NAVY, RUST)}
F = lambda n: tp._font(int(n * S)); B = lambda n: tp._sans(int(n * S))
BAR = lambda n: ImageFont.truetype(os.path.join(REPO, "assets/BarlowCondensed-SemiBold.ttf"), int(n * S))

def info(e, city):
    ls = e["body"].split("\n"); m, d, y = map(int, ls[1].split("."))
    ty = int(e["date"][:4]); y = 1900 + y if y > ty % 100 else 2000 + y
    acts = [a.strip() for a in re.split(r"\s*/\s*|,\s+", ls[0])]
    art = re.sub(r"\s*\(.*?\)", "", e["artist"])
    others = [a for a in acts if a.lower() not in e["artist"].lower()] if any(a.lower() in e["artist"].lower() for a in acts) else []
    return dict(line=(e.get("line") or "").strip(), city=city.upper(), artist=art, others=others, venue=re.split(r"\s*\(|,", ls[2])[0].strip(), date=dt.date(y, m, d), ago=ty - y)

class C:
    def __init__(s, bg): s.im = Image.new("RGB", (W*S, H*S), bg); s.d = ImageDraw.Draw(s.im)
    def w(s, t, f): return s.d.textlength(t, font=f) / S
    def t(s, x, y, t, f, fill, sh=None, off=5, a="l"):   # y = vertical middle of capitals
        an = {"l": "ls", "c": "ms", "r": "rs"}[a]; cap = -f.getbbox("H", anchor="ls")[1]
        X, Y = x*S, y*S + cap/2
        if sh: s.d.text((X+off*S, Y+off*S), t, font=f, fill=sh, anchor=an)
        s.d.text((X, Y), t, font=f, fill=fill, anchor=an)
    def fit(s, t, mk, mw, hi, lo=20):
        n = hi
        while n > lo and s.w(t, mk(n)) > mw: n -= 2
        return n
    def name(s, t, mw, mh, hi):   # biggest setting on 1 or 2 lines
        ws = t.split(); opts = [[t]] + [[" ".join(ws[:i]), " ".join(ws[i:])] for i in range(1, len(ws))]
        best = max(opts, key=lambda o: min([s.fit(l, F, mw, hi) for l in o] + [mh/(len(o)*1.02)]))
        return best, int(min([s.fit(l, F, mw, hi) for l in best] + [mh/(len(best)*1.02)]))
    def put(s, t, cx, cy, mw, mh, hi, fill, sh, a="c", off=6):
        ls, n = s.name(t, mw, mh, hi); st = n*1.02
        for i, l in enumerate(ls): s.t(cx, cy + (i-(len(ls)-1)/2)*st, l, F(n), fill, sh, off, a)
    def drop(s, x, y, n): g = tp._raindrop(n*S); s.im.paste(g, (int(x*S), int(y*S)), g)
    def rr(s, b, r, **k): s.d.rounded_rectangle([v*S for v in b], r*S, **k)
    def save(s, p):
        n = Image.effect_noise(s.im.size, 40).convert("L").point(lambda p: 255 if p > 78 else 0)
        im = Image.composite(s.im, ImageEnhance.Brightness(s.im).enhance(.93), n)
        im.resize((W, H), Image.LANCZOS).save(p, quality=92)

def withline(c, o, f, mw):
    o = list(o)[:3]
    while o and c.w("with " + ", ".join(o), f) > mw: o.pop()
    return "with " + ", ".join(o) if o else ""

def poster(i, p):
    c = C(FOREST); cx, cy, R = W/2*S, 300*S, 1000*S
    for k in range(0, 48, 2):
        a, b = math.radians(k*7.5), math.radians((k+1)*7.5)
        c.d.polygon([(cx, cy), (cx+R*math.cos(a), cy+R*math.sin(a)), (cx+R*math.cos(b), cy+R*math.sin(b))], fill=(56, 81, 67))
    c.d = ImageDraw.Draw(c.im)
    c.t(W/2, 74, f"ON THIS DAY IN {i['city']}", F(50), CREAM, DARK, 4, "c")
    o = withline(c, i["others"], B(30), 1080)
    c.put(i["artist"], W/2, 252 if o else 275, 1090, 270, 250, CREAM, RUST, "c", 8)
    if o: c.t(W/2, 418, o, B(30), CREAM, None, 0, "c")
    v = f"{i['venue']}  \u00b7  {i['date']:%B} {i['date'].day}, {i['date'].year}"
    c.t(W/2, 474, v, B(c.fit(v, B, 1080, 38)), AMBER, None, 0, "c")
    c.d.rectangle((0, 524*S, W*S, H*S), fill=RUST); c.drop(44, 541, 72)
    c.t(134, 577, "RAIN OR SHOWS", F(36), CREAM)
    c.t(1090, 577, "SETLIST + STORY", F(30), CREAM, None, 0, "r"); c.save(p)

def wrap(c, t, f, mw):   # as few lines as fit, evened out so no single word dangles
    def lay(w):
        out = [""]
        for x in t.split():
            j = (out[-1] + " " + x).strip()
            if not out[-1] or c.w(j, f) <= w: out[-1] = j
            else: out.append(x)
        return out
    best = lay(mw); w = mw - 8
    while len(best) > 1 and w > mw * .4 and len(lay(w)) == len(best) and max(c.w(l, f) for l in lay(w)) <= mw: best = lay(w); w -= 8
    return best

def ticket(i, p):   # the band as wide as it goes and a line from the story, so no empty cream (Nick, Dec 31 2026). Big lettering is fine here
    bg, shade, frame, name, yr = TICKET.get(i["city"], TICKET["PORTLAND"])
    c = C(bg); x0, y0, x1, y1, px = 50, 45, 1150, 585, 872; L, R = x0+18, px-40; mx = (L+R)/2; mw = R-L-52
    c.rr((x0+9, y0+10, x1+9, y1+10), 18, fill=shade); c.rr((x0, y0, x1, y1), 18, fill=CREAM)
    for y in (y0, y1): c.d.ellipse([v*S for v in (px-26, y-26, px+26, y+26)], fill=bg)
    for y in range(y0+44, y1-36, 24): c.rr((px-2.5, y, px+2.5, y+12), 2, fill=bg)
    top, rule = y0+80, 462; room = rule - top
    c.d.rectangle([v*S for v in (L, y0+18, R, top)], fill=frame); c.rr((L, y0+18, R, y1-18), 8, outline=frame, width=4*S)
    t = f"ON THIS DAY IN {i['city']}"; c.t(mx, y0+50, t, F(c.fit(t, F, mw, 38)), CREAM, None, 0, "c")
    # name, openers and story line, each as big as fits, with equal gaps between them
    o = withline(c, i["others"], B(20), mw); on = c.fit(o, B, mw, 28) if o else 0
    names, n = c.name(i["artist"], mw, room*(.5 if i["line"] else .8) - on*(.3 if i["line"] else 1.2), 240)
    nh = len(names)*n*1.02 - n*(.16 if re.search("[gjpqy]", names[-1]) else .28)   # tails need room
    ls, ln = [], 0
    if i["line"]:
        for ln in range(44, 21, -1):
            ls = wrap(c, i["line"], BAR(ln), mw)
            if len(ls) <= 3 and nh + on + len(ls)*ln*1.12 <= room - (100 if o else 75): break
    lh = len(ls)*ln*1.12 - ln*.3 if ls else 0
    gap = (room - nh - on*.75 - lh)/(2 + bool(o) + bool(ls)); y = top + gap
    for k, l in enumerate(names): c.t(mx, y + n*.36 + k*n*1.02, l, F(n), name, None, 0, "c")
    y += nh + gap
    if o: c.t(mx, y + on*.36, o, B(on), INK, None, 0, "c"); y += on*.75 + gap
    for k, l in enumerate(ls): c.t(mx, y + ln*.36 + k*ln*1.12, l, BAR(ln), frame, None, 0, "c")
    c.d.line([v*S for v in (L+26, rule, R-26, rule)], fill=frame, width=3*S)
    c.t(mx, 496, i["venue"], F(c.fit(i["venue"], F, mw, 40)), frame, None, 0, "c")
    c.t(mx, 540, f"{i['date']:%A, %B} {i['date'].day}, {i['date'].year}", B(25), INK, None, 0, "c")
    sx = (px+x1)/2+4; c.t(sx, 104, f"{i['date']:%b} {i['date'].day}".upper(), F(58), frame, None, 0, "c")
    c.t(sx, 186, str(i["date"].year), F(92), yr, None, 0, "c")
    if i["ago"] > 0: c.t(sx, 256, f"{i['ago']} YEARS AGO" if i["ago"] > 1 else "ONE YEAR AGO", F(26), INK, None, 0, "c")
    c.drop(sx-80, 288, 160); c.t(sx, 488, "RAIN OR", F(42), frame, None, 0, "c"); c.t(sx, 536, "SHOWS", F(42), frame, None, 0, "c"); c.save(p)

def songs(e):   # only when the entry has this exact show's own setlist; never another night's songs
    m = re.search(r"Setlist[^\n]*:\n(.+?)(?:\n\n|$)", e["body"], re.S)
    ls = [l.strip() for l in m.group(1).split("\n") if l.strip()] if m else []
    if re.search(r"no setlist|here's what they played", e["body"], re.I) or any(l.endswith(":") for l in ls): return []
    return ls

def instagram(e, i, p):   # Seattle's raindrop card; headline sizes stay calm
    W2, H2 = 1080, 1350
    im = Image.open(os.path.join(REPO, "og/seattle/raindrop-bg.jpg")).convert("RGB"); d = ImageDraw.Draw(im)
    bar = lambda n: ImageFont.truetype(os.path.join(REPO, "assets/BarlowCondensed-SemiBold.ttf"), n)
    def line(t, y, mk, n, fill, mw=920):
        while n > 22 and d.textlength(t, font=mk(n)) > mw: n -= 1
        d.text((W2/2, y), t, font=mk(n), fill=fill, anchor="ms")
    line("On this day in Seattle", 590, bar, 44, SKY)
    ws = i["artist"].split(); two = d.textlength(i["artist"], font=tp._font(56)) > 920 and len(ws) > 1
    if two:
        k = min(range(1, len(ws)), key=lambda k: abs(len(" ".join(ws[:k])) - len(" ".join(ws[k:]))))
        line(" ".join(ws[:k]), 662, tp._font, 58, CREAM); line(" ".join(ws[k:]), 726, tp._font, 58, CREAM); y = 726
    else: line(i["artist"], 672, tp._font, 74, CREAM); y = 672
    o = i["others"][:3]
    if o: y += 54; line("with " + ", ".join(o), y, bar, 38, CREAM)
    y += 54; line(f"{i['venue']}, {i['date']:%B} {i['date'].day}, {i['date'].year}", y, bar, 40, SKY)
    ls = songs(e); room = int((1190 - (y + 62)) // 43); show = ls[:min(8, room - 1)]
    if len(ls) == len(show) + 1 and len(ls) <= room: show = ls
    y += 66
    if not ls: line("The full story is on Rain Or Shows", y, bar, 36, CREAM)
    for t in show: line(t, y, bar, 36, CREAM); y += 43
    if len(ls) > len(show): line(f"and {len(ls) - len(show)} more", y, bar, 34, SKY)
    im.save(p, quality=93)

def year(i, p):
    c = C(FOREST); L = 420; c.d.rectangle((0, 0, L*S, H*S), fill=RUST); y = str(i["date"].year)
    c.t(L/2, 120, f"{i['date']:%b} {i['date'].day}".upper(), F(72), CREAM, None, 0, "c")
    for k, h in enumerate((y[:2], y[2:])): c.t(L/2, 252+k*172, h, F(c.fit(h, F, 300, 190)), CREAM, (120, 50, 22), 8, "c")
    c.t(L/2, 570, f"{i['ago']} YEARS AGO TODAY" if i["ago"] > 1 else "ONE YEAR AGO TODAY", B(28), CREAM, None, 0, "c")
    x, mw = L+50, W-L-100
    t = f"ON THIS DAY IN {i['city']}"; c.t(x, 84, t, F(c.fit(t, F, mw, 40)), AMBER)
    o = withline(c, i["others"], B(23), mw)
    c.put(i["artist"], x, 240, mw, 230, 210, CREAM, DARK, "l", 6)
    if o: c.t(x, 385, o, B(c.fit(o, B, mw, 28)), CREAM)
    c.t(x, 440, i["venue"], F(c.fit(i["venue"], F, mw, 46)), AMBER)
    c.d.line([v*S for v in (x, 500, W-50, 500)], fill=(92, 116, 98), width=3*S)
    c.drop(x, 527, 66); c.t(x+82, 560, "RAIN OR SHOWS", F(34), CREAM); c.save(p)

DESIGNS = {"ticket": ticket, "poster": poster, "year": year}
SHELL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{t} · Rain Or Shows</title>
<meta name="description" content="{d}">
<meta name="robots" content="noindex">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Rain Or Shows">
<meta property="og:url" content="{u}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{u}card.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#3f6555">
<script>location.replace('{go}');</script>
</head>
<body style="background:#3f6555"><a href="{go}" style="color:#f3ead7">{t}</a></body>
</html>
"""

def pacific_today():
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()

def make(city, date, root=REPO):
    e = next((x for x in json.load(open(os.path.join(HERE, city + ".json")))["entries"] if x["date"] == date), None)
    if not e: raise SystemExit(f"no {city} entry dated {date}")
    i = info(e, city)
    if not i["line"] and date > "2026-12-31":   # every new story needs one, or the ticket is half empty again
        raise SystemExit(f'the {date} entry has no "line". Add one (40-65 characters, one true thing from the story; see history/MEDIA.md), then run this again')
    rel = f"history/{date}/" if city == "portland" else f"history/{city}/{date}/"
    out = os.path.join(root, rel); os.makedirs(out, exist_ok=True)
    DESIGNS[DESIGN](i, os.path.join(out, "card.jpg"))
    esc = lambda s: html.escape(s, quote=True); d = i["date"]
    page = SHELL.format(t=esc(f"On This Day in {city.title()}: {i['artist']}, {i['venue']}, {d.year}"),
        d=esc(f"{d:%B} {d.day}, {d.year}. The show, the setlist and the story. GO SEE LIVE MUSIC!"),
        u=f"{SITE}/{rel}", go=("/" if city == "portland" else f"/{city}/") + f"#/history/{date}")
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
    today = pacific_today()   # a piece written a day ahead must not become the picture on /history/ yet
    if city == "portland" and date == max((x["date"] for x in json.load(open(os.path.join(HERE, "portland.json")))["entries"] if x["date"] <= today), default=None):
        p = os.path.join(root, "history/index.html")
        if os.path.exists(p):
            s = open(p, encoding="utf-8").read()
            s = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + f"{SITE}/{rel}card.jpg", s)
            open(p, "w", encoding="utf-8").write(s)
    return f"{SITE}/{rel}"

if __name__ == "__main__":
    if "--instagram" in sys.argv:
        if sys.argv[1] != "seattle": raise SystemExit("the raindrop card is Seattle's")
        e = next(x for x in json.load(open(os.path.join(HERE, "seattle.json")))["entries"] if x["date"] == sys.argv[2])
        out = sys.argv[sys.argv.index("--instagram") + 1]; instagram(e, info(e, "seattle"), out); print(out)
    else: print(make(sys.argv[1], sys.argv[2]))
