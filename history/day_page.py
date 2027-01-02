#!/usr/bin/env python3
"""A link page and picture for one On This Day entry (Dec 30 2026, Nick: the plain green picture on the
Facebook history posts is terrible). Each day gets its own address, because Facebook remembers one picture
per address:
    history/<date>/          Portland   -> /#/history/<date>
    history/seattle/<date>/  Seattle    -> /seattle/#/history/<date>
each with index.html (link preview tags, then opens the story) and card.jpg (1200x630, no photos)
and instagram.jpg (1080x1350, the raindrop card), ready to post.
Portland's newest day also becomes the picture on /history/ itself.

Run after adding the day's entry:  python3 history/day_page.py portland 2026-12-31
Prints the address to post. Needs Pillow.
The entry's "line" (about 40-65 characters, one true thing from the story) goes on the ticket under the band.
Each city has its own colors and its own scene in the raindrop."""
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
TICKET = {"PORTLAND": (RUST, (120, 50, 22), FOREST, RUST, RUST), "SEATTLE": ((51, 32, 107), (30, 18, 66), (75, 46, 131), (51, 32, 107), RUST),
          "BAY AREA": ((10, 44, 79), (5, 26, 50), (0, 50, 98), (0, 50, 98), (185, 63, 36)),
          "LOS ANGELES": ((42, 27, 84), (23, 15, 51), (74, 37, 112), (74, 37, 112), (179, 38, 79)),
          "SALT LAKE CITY": ((31, 63, 76), (14, 32, 40), (158, 27, 50), (126, 20, 38), (38, 70, 83)),
          "VANCOUVER BC": ((12, 44, 82), (6, 24, 46), (14, 74, 85), (12, 44, 82), (191, 58, 34)),
          "DENVER": ((27, 108, 168), (13, 58, 96), (166, 63, 38), (126, 45, 26), (27, 108, 168)),
          "AUSTIN": ((74, 44, 26), (44, 24, 12), (153, 68, 0), (90, 37, 3), (23, 96, 109))}
F = lambda n: tp._font(int(n * S)); B = lambda n: tp._sans(int(n * S))
BAR = lambda n: ImageFont.truetype(os.path.join(REPO, "assets/BarlowCondensed-SemiBold.ttf"), int(n * S))

NAMES = {"bayarea": "Bay Area", "losangeles": "Los Angeles", "saltlakecity": "Salt Lake City", "vancouverbc": "Vancouver BC"}   # cities whose name isn't their address
def proper(s): return re.sub(r"\bBc\b", "BC", s.title())   # "Vancouver BC"
def name(city): return NAMES.get(city.lower(), city.title())
def the(t): return "the " + t if t.lower().endswith(" area") else t   # "in the Bay Area"

def info(e, city):
    ls = e["body"].split("\n"); m, d, y = map(int, ls[1].split("."))
    ty = int(e["date"][:4]); y = 1900 + y if y > ty % 100 else 2000 + y
    acts = [a.strip() for a in re.split(r"\s*/\s*|,\s+", ls[0])]
    art = re.sub(r"\s*\(.*?\)", "", e["artist"])
    others = [a for a in acts if a.lower() not in e["artist"].lower()] if any(a.lower() in e["artist"].lower() for a in acts) else []
    return dict(line=(e.get("line") or "").strip(), city=name(city).upper(), artist=art, others=others, venue=re.split(r"\s*\(|,", ls[2])[0].strip(), date=dt.date(y, m, d), ago=ty - y)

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
    c.t(W/2, 74, f"ON THIS DAY IN {the(i['city']).upper()}", F(50), CREAM, DARK, 4, "c")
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
    t = f"ON THIS DAY IN {the(i['city']).upper()}"; c.t(mx, y0+50, t, F(c.fit(t, F, mw, 38)), CREAM, None, 0, "c")
    # name, openers and story line, each as big as fits, with equal gaps between them
    o = withline(c, i["others"], B(20), mw); on = c.fit(o, B, mw, 28) if o else 0
    names, n = c.name(i["artist"], mw, room*(.5 if i["line"] else .8) - on*(.3 if i["line"] else 1.2), 240)
    nh = len(names)*n*1.02 - n*(.16 if re.search("[gjpqyçýÿ]", names[-1]) else .28)   # tails need room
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

def raindrop(e, i, p):   # the Instagram card (Nick, Dec 31 2026): Mt. Hood and the St. Johns Bridge in Portland's drop, the ferry in Seattle's, the bats in Austin's,
    # the venue and date on a ticket, the setlist handwritten on taped paper. Plain centered text looked "gobbledygooky" to him
    from PIL import ImageFilter
    PAPER, PEN = (248, 241, 224), (43, 36, 32)
    looks = {"PORTLAND": ("assets/raindrop-portland.png", (233, 160, 102), RUST, (47, 69, 57)),   # picture, accent, ticket, background
                         "SEATTLE": ("og/seattle/raindrop-bg.jpg", (230, 207, 154), (106, 75, 184), (51, 32, 107)),
                         "BAY AREA": ("og/bayarea/raindrop-bg.jpg", (255, 211, 107), (196, 71, 42), (10, 44, 79)),   # the Golden Gate Bridge in the fog
                         "LOS ANGELES": ("og/losangeles/raindrop-bg.jpg", (255, 208, 176), (179, 38, 79), (42, 27, 84)),   # palms and the sun, under the stars
                         "SALT LAKE CITY": ("og/saltlakecity/raindrop-bg.jpg", (246, 195, 166), (176, 32, 47), (18, 39, 48)),   # snowy peaks between granite cliffs
                         "VANCOUVER BC": ("og/vancouverbc/raindrop-bg.jpg", (174, 228, 218), (191, 58, 34), (7, 39, 54)),   # the harbour at blue hour, a freighter at anchor
                         "DENVER": ("og/denver/raindrop-bg.jpg", (255, 214, 110), (166, 63, 38), (74, 36, 27)),   # the Front Range between red rocks
                         "AUSTIN": ("og/austin/raindrop-bg.jpg", (255, 207, 143), (168, 74, 8), (74, 44, 26))}   # the bats and the Congress Avenue bridge
    if i["city"] not in looks: raise SystemExit(f"{i['city'].title()} needs its own raindrop first: a 1080x1350 picture with a local scene in the drop, and its colors, in raindrop(). See history/MEDIA.md")
    art, AMB, TIX, BG = looks[i["city"]]
    im = Image.open(os.path.join(REPO, art)).convert("RGB"); d = ImageDraw.Draw(im)
    bar = lambda n: ImageFont.truetype(os.path.join(REPO, "assets/BarlowCondensed-SemiBold.ttf"), n)
    pen = lambda n: ImageFont.truetype(os.path.join(REPO, "assets/PermanentMarker.ttf"), int(n*S))
    def line(t, y, mk, n, fill, mw=920):
        while n > 20 and d.textlength(t, font=mk(n)) > mw: n -= 1
        d.text((540, y), t, font=mk(n), fill=fill, anchor="ms")
    line(f"On this day in {the(i['city'].title())}", 564, bar, 42, AMB)
    ws = i["artist"].split()
    if d.textlength(i["artist"], font=tp._font(64)) > 936 and len(ws) > 1:
        k = min(range(1, len(ws)), key=lambda k: max(d.textlength(" ".join(q), font=tp._font(60)) for q in (ws[:k], ws[k:])))
        line(" ".join(ws[:k]), 636, tp._font, 64, CREAM); line(" ".join(ws[k:]), 704, tp._font, 64, CREAM); y = 704
    else: line(i["artist"], 662, tp._font, 96, CREAM); y = 662
    if i["others"]: y += 64 if re.search("[gjpqyçýÿ]", ws[-1] if y > 700 else i["artist"]) else 48; line("with " + ", ".join(i["others"][:4]), y, bar, 34, CREAM)
    # the ticket
    y += 30; h = 66; n = 32; day = f"{i['date']:%b} {i['date'].day}, {i['date'].year}".upper()
    while d.textlength(i["venue"], font=tp._font(n)) + d.textlength(day, font=bar(n+6)) > 780: n -= 1
    a = d.textlength(i["venue"], font=tp._font(n)); w = a + d.textlength(day, font=bar(n+6)) + 124; x = (1080-w)/2; px = x+a+62
    if i["city"] == "AUSTIN": BG = min((im.getpixel((c, int(y))) for c in range(20, 60, 4)), key=sum)   # its sky gets darker down the page
    d.rounded_rectangle((x, y, x+w, y+h), 10, fill=TIX)
    for v in (y, y+h): d.ellipse((px-11, v-11, px+11, v+11), fill=BG)
    for v in range(int(y)+17, int(y+h)-14, 10): d.rectangle((px-1.5, v, px+1.5, v+5), fill=BG)
    d.text((x+31, y+h/2), i["venue"], font=tp._font(n), fill=CREAM, anchor="lm"); d.text((px+31, y+h/2), day, font=bar(n+6), fill=CREAM, anchor="lm")
    # the paper: this show's songs, or the entry's line when no setlist survives
    y = int(y+h+34); pw, ph = 860, 1186-y; paper = Image.new("RGBA", (pw*S, ph*S), PAPER+(255,)); q = ImageDraw.Draw(paper)
    ls = [re.sub(r"\s*\([^)]*cover\)", "", t) for t in songs(e)]
    if ls:
        q.text((46*S, 46*S), "SETLIST", font=bar(28*S), fill=TIX, anchor="ls"); q.line((46*S, 60*S, (pw-46)*S, 60*S), fill=PEN, width=3*S)
        rows = max(3, min(5, int((ph-84)//46))); cw = (pw-126)/2; step = (ph-84)/rows; big = min(36, int(step*.7))
        def split(t):   # a long title takes two rows instead of shrinking
            w = t.split()
            if len(w) < 2 or q.textlength(t, font=pen(big*.82)) <= cw*S: return [t]
            cuts = [k for k in range(1, len(w)) if w[k-1] == ">"] or range(1, len(w))   # songs that run together break after the arrow
            k = min(cuts, key=lambda k: max(len(" ".join(w[:k])), len(" ".join(w[k:]))))
            return [" ".join(w[:k]), "   " + " ".join(w[k:])]
        def flow(n):   # the first n songs in two columns, or None when they don't fit
            its = [(split(t), PEN) for t in ls[:n]] + ([([f"+ {len(ls)-n} more"], TIX)] if n < len(ls) else [])
            half = -(-sum(len(t) for t, _ in its)//2); out = []; c = r = 0
            for t, col in its:
                if c == 0 and r and r + len(t) > half: c, r = 1, 0
                if r + len(t) > rows: return None
                for l in t: out.append((l, c, r, col)); r += 1
            return out
        got = next(f for f in map(flow, range(len(ls), -1, -1)) if f); off = (rows - 1 - max(g[2] for g in got))*step/2
        for t, c, r, col in got:
            n = big
            while n > 17 and q.textlength(t, font=pen(n)) > cw*S: n -= 1
            q.text(((46 + c*(cw+34))*S, (70 + off + step*(r+.72))*S), t, font=pen(n), fill=col, anchor="ls")
    else:
        t = i["line"] or "The full story is on Rain Or Shows"; n = 54
        def lay(n):
            out = [""]
            for x in t.split():
                j = (out[-1] + " " + x).strip()
                if q.textlength(j, font=pen(n)) <= (pw-120)*S: out[-1] = j
                else: out.append(x)
            return out
        while len(lay(n))*n*1.35 > ph-70: n -= 1
        for k, l in enumerate(lay(n)): q.text((pw/2*S, (ph/2 + 10 + (k - (len(lay(n))-1)/2)*n*1.35)*S), l, font=pen(n), fill=PEN, anchor="mm")
    page = Image.new("RGBA", ((pw+80)*S, (ph+80)*S), (0, 0, 0, 0)); page.paste(paper, (40*S, 40*S)); page = page.rotate(1.1, Image.BICUBIC)
    shade = Image.new("RGBA", page.size, (0, 0, 0, 0)); shade.putalpha(page.split()[3].point(lambda v: v*.38)); shade = shade.filter(ImageFilter.GaussianBlur(9*S))
    for l, dy in ((shade, 8), (page, 0)): l = l.resize((pw+80, ph+80), Image.LANCZOS); im.paste(l, (70, y-40+dy), l)
    tape = Image.new("RGBA", (150*S, 38*S), AMB+(215,)).rotate(-3, Image.BICUBIC, expand=True); tape = tape.resize((tape.width//S, tape.height//S), Image.LANCZOS)
    im.paste(tape, (540-tape.width//2, y-24), tape); im.save(p, quality=93)

def year(i, p):
    c = C(FOREST); L = 420; c.d.rectangle((0, 0, L*S, H*S), fill=RUST); y = str(i["date"].year)
    c.t(L/2, 120, f"{i['date']:%b} {i['date'].day}".upper(), F(72), CREAM, None, 0, "c")
    for k, h in enumerate((y[:2], y[2:])): c.t(L/2, 252+k*172, h, F(c.fit(h, F, 300, 190)), CREAM, (120, 50, 22), 8, "c")
    c.t(L/2, 570, f"{i['ago']} YEARS AGO TODAY" if i["ago"] > 1 else "ONE YEAR AGO TODAY", B(28), CREAM, None, 0, "c")
    x, mw = L+50, W-L-100
    t = f"ON THIS DAY IN {the(i['city']).upper()}"; c.t(x, 84, t, F(c.fit(t, F, mw, 40)), AMBER)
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
    raindrop(e, i, os.path.join(out, "instagram.jpg"))   # committed, so Chrome can load it from the site for posting
    esc = lambda s: html.escape(s, quote=True); d = i["date"]
    page = SHELL.format(t=esc(f"On This Day in {the(name(city))}: {i['artist']}, {i['venue']}, {d.year}"),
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
    print(make(sys.argv[1], sys.argv[2]))
