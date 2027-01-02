"""Weekly email newsletter, one per city (redesigned Dec 31 2026).

Nick (Dec 31 2026): new look with the current logo, and "somebody in Austin is
not going to want to get shows from Portland." So every city has its own: its
raindrop, colors and lettering up top (og/newsletter/make_headers.js), only its
own shows and links, music and comedy.

Each city's nightly build calls build(). Portland writes
og/newsletter/latest.html, any other city <city>/newsletter/latest.html (email
HTML: tables + inline styles). Supabase (supabase/schema-newsletter.sql) sends
it Thursday at 9am Pacific. <meta name="ros-week"> carries the build date so a
stale page is never sent. A new city needs a header picture and a line in LOOKS.
"""
import datetime
import html
import json
import math
import os
import re

import tonight_post

SITE = "https://rainorshows.com"
ADDRESS = "4822 SW Scholls Ferry Rd, Portland, OR 97225"

# page: behind the letter. main: bars and headlines. accent: dates and buttons. soft: the comedy panel.
LOOKS = {
    "portland": {"page": "#f3ead7", "main": "#2f4539", "accent": "#b5562b", "soft": "#f7f1e3", "line": "#eadfc8", "date": "#f0b35e"},
    "seattle": {"page": "#ece7f6", "main": "#33206b", "accent": "#4b2e83", "soft": "#f4f0fb", "line": "#ddd4ef", "date": "#e6cf9a"},
    "bayarea": {"page": "#e6eef5", "main": "#0a2c4f", "accent": "#b93f24", "soft": "#f1f6fa", "line": "#cfdfeb", "date": "#ffd36b"},
    "denver": {"page": "#e6f0f7", "main": "#155a8f", "accent": "#a63f26", "soft": "#f2f7fb", "line": "#cfe0ec", "date": "#ffd66e"},
    "losangeles": {"page": "#f8e9f0", "main": "#4a1c4f", "accent": "#b3264f", "soft": "#fdf4f8", "line": "#ecd2df", "date": "#ffd0b0"},
    "saltlakecity": {"page": "#e6eff1", "main": "#1f4654", "accent": "#b0202f", "soft": "#f2f7f8", "line": "#cfe0e4", "date": "#f6c3a6"},
    "vancouverbc": {"page": "#e3f0ef", "main": "#0c2c52", "accent": "#bf3a22", "soft": "#f1f8f7", "line": "#c9e0de", "date": "#aee4da"},
    "austin": {"page": "#f8ebdd", "main": "#4a2c1a", "accent": "#17606d", "soft": "#fdf4ea", "line": "#ecd8c2", "date": "#ffcf8f"},
}
INK, GREY = "#2b2b2b", "#666666"
SANS = "Arial,Helvetica,sans-serif"
SERIF = "Georgia,'Times New Roman',serif"

# Regular nights rather than a comedian people would go out for.
SMALL_COMEDY = re.compile(r"(?i)\b(open\s*mic|mic\b|improv\w*|showcase|roast|battle|competition|class|workshop|"
                          r"all[\s-]?stars|showdown|hosted\s+by|night|comedy\s+show|clue|dungeon|chorale|annex|red\s+room|"
                          r"feud|live\b|presents?\b|bubble|magic|trivia|hypno\w*|kids?|family)")
COMEDY_ROOMS = re.compile(r"(?i)helium|emerald\s+city|cap\s+city|creek\s+and\s+the\s+cave|laughs\s+comedy|cobb\W?s|punch\s*line|"
                          r"tommy\s+t\W?s|alameda\s+comedy")
SWEARS = re.compile(r"(?i)fuck|shit\b|cunt")


def _is_history(title):   # same rule as build_shows.is_history_story and srIsHist in index.html
    return bool(re.match(r"\s*(today|(on )?this day) in\b.*\bmusic history\b", title or "", re.I))


def _e(s):
    return html.escape(str(s or ""), quote=True)


def _today_pt():
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=8)).date()


def _name(s):
    """The billing, tidy: no SOLD OUT note, and calm: "BONE THUGS-N-HARMONY" -> "Bone Thugs-N-Harmony" (one-word
    names such as CHVRCHES keep their capitals)."""
    t = re.sub(r"(?i)^\s*sold\s*out!?\s*[:\-]?\s*|\s*[\(\[]\s*sold\s*out!?\s*[\)\]]", "", s.get("title") or "")
    t = tonight_post.headline(t)
    if t.upper() == t and len(re.findall(r"[A-Z]{4,}", t)) >= 2:
        t = re.sub(r"[A-Z]+(?:['\u2019][A-Z]+)?", lambda m: m.group(0).capitalize(), t)
    return t


def _act(s):
    """The headliner alone: 'Gary Clark Jr. (SOLO SET) w/ Monica Valli' -> 'Gary Clark Jr.'"""
    t = _name(s).split(" w/ ")[0]
    t = re.sub(r"(?i)^an\s+evening\s+with\s+|['\u2019]s\s+\d+(?:st|nd|rd|th)\s+annual\b.*$", "", t)
    return re.sub(r"\s*\([^)]*\)\s*$", "", t).strip() or t


def _look_up_fans(shows, days, rooms, fans, fetch):
    """Fan counts (Deezer, free, no key) for the week's bands in the bigger rooms that we have none for, so a known band
    can't be missed. Bigger rooms only: a bar band can share a famous band's name."""
    lo, hi, n = days[0].isoformat(), days[-1].isoformat(), 0
    for s in shows:
        if not lo <= (s.get("date") or "") <= hi or s.get("outOfTown") or s.get("contentType") in ("comedy", "other"):
            continue
        act = _act(s)
        if act.lower() in fans or n >= 200 or not _big(s, rooms):
            continue
        n += 1
        got = tonight_post._deezer_fans(act, fetch)
        if got is not None:
            fans[act.lower()] = got


def _big(s, rooms):
    if rooms:
        return s.get("venue") in rooms
    return tonight_post._tier(s.get("venue")) <= 2


def _score(s, rooms, fans):
    """Fans first, then the room, like the TONIGHT posts. Classical programs, theme nights and musicals go last."""
    n = max([s.get("buzz") or 0] + [fans.get(a.lower()) or 0 for a in [_act(s)] + tonight_post.lead_acts(s)])
    pts = math.log10(n + 1) + (tonight_post.ROOM_POINTS[tonight_post._tier(s.get("venue"))] if not rooms
                               else 1.6 if s.get("venue") in rooms else 0)
    if tonight_post.NOT_HIP.search(s.get("title") or ""):
        pts -= 4
    if tonight_post.VAGUE.search(s.get("title") or "") or re.search(r"(?i)\btribute\b|battle\s+of|school\s+of\s+rock", s.get("title") or ""):
        pts -= 3
    return pts


def _night_picks(shows, day, rooms, fans, n=3, seen=None):
    """Up to n music shows for one night, best first, one per act."""
    comedy_acts = {_act(x).lower() for x in shows if x.get("contentType") == "comedy"}
    cands = []
    for s in shows:
        if s.get("date") != day or s.get("outOfTown") or s.get("contentType") in ("comedy", "other"):
            continue
        if _act(s).lower() in comedy_acts or tonight_post.SKIP.search(tonight_post.skip_text(s)) or SWEARS.search(s.get("title") or ""):
            continue
        cands.append((-_score(s, rooms, fans), not s.get("imageUrl"), s.get("title", ""), s))
    cands.sort(key=lambda c: c[:3])
    out = []
    seen = set() if seen is None else seen  # same act once a week
    for c in cands:
        act = _act(c[3]).lower()
        if act in seen:
            continue
        seen.add(act)
        out.append(c[3])
        if len(out) == n:
            break
    return out


def _comedy_picks(shows, days, rooms, n=4):
    """[(first date, last date, show)], best first: the week's comedians. A name with several nights in a comedy club or a date in
    a big room is a touring headliner; open mics, improv and showcases stay on the site."""
    lo, hi = days[0].isoformat(), days[-1].isoformat()
    acts = {}
    for s in shows:
        if s.get("contentType") != "comedy" or s.get("outOfTown") or not lo <= (s.get("date") or "") <= hi:
            continue
        if (SMALL_COMEDY.search(s.get("title") or "") or SWEARS.search(s.get("title") or "")
                or _act(s).lower() == (s.get("venue") or "").lower()):   # a club's own nightly show
            continue
        acts.setdefault(_act(s).lower(), []).append(s)
    ranked = []
    for rows in acts.values():
        rows.sort(key=lambda s: s["date"])
        s = rows[0]
        club = bool(COMEDY_ROOMS.search(s.get("venue") or ""))
        pts = 2 * _big(s, rooms) + 1.5 * club + 0.5 * min(len({r["date"] for r in rows}), 3)
        if pts >= 1.5:
            ranked.append((-pts, s["date"], s["title"], rows))
    ranked.sort(key=lambda r: r[:3])
    return [(r[3][0]["date"], r[3][-1]["date"], r[3][0]) for r in ranked[:n]]


def _picture(s, here, folder, name, size, fetch):
    """The show's picture cropped to one shape and saved next to the page (mail apps can't crop); its own address if
    that fails."""
    url = s.get("imageUrl") or ""
    try:
        import io
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(url)))).convert("RGB")
        if im.width < 300:
            return url
        im = ImageOps.fit(im, size, Image.LANCZOS, centering=(0.5, 0.3))
        os.makedirs(os.path.join(here, folder), exist_ok=True)
        im.save(os.path.join(here, folder, name), "JPEG", quality=82, optimize=True)
        return f"{SITE}/{folder}/{name}"
    except Exception as e:  # noqa: BLE001 -- a picture never stops the letter
        print(f"  newsletter picture kept as is ({type(e).__name__}): {url[:80]}")
        return url


def _get(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (RainOrShows newsletter)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def _tidy_pictures(path, today):
    """Keep today's pictures and those of letters sent (Thursdays) in the last 8 weeks."""
    for f in os.listdir(path) if os.path.isdir(path) else []:
        m = re.match(r"(\d{4})-(\d\d)-(\d\d)-\d\.jpg$", f)
        d = m and datetime.date(*map(int, m.groups()))
        if d and d != today and (d.weekday() != 3 or (today - d).days > 56):
            os.remove(os.path.join(path, f))


def build(shows, make_slug, here, stories=None, today=None, key="portland", label="Portland", base="", rooms=None, fetch=_get):
    today = today or _today_pt()
    L = LOOKS.get(key) or LOOKS["portland"]
    home = f"{SITE}{base}/"
    folder = "og/newsletter" if key == "portland" else f"{key}/newsletter"
    try:
        fans = {k: v.get("n") for k, v in json.load(open(os.path.join(here, "og", "tonight", "fans.json"))).items()}
    except Exception:  # noqa: BLE001
        fans = {}

    # The moving header (og/newsletter/make_moving.js); a city without one yet gets the still picture.
    header = f"header-{key}.gif" if os.path.exists(os.path.join(here, "og", "newsletter", f"header-{key}.gif")) else f"header-{key}.jpg"

    def link(s):
        return f"{home}show/{make_slug(s)}/?ref=newsletter"

    def when(d):
        return datetime.date.fromisoformat(d)

    days = [today + datetime.timedelta(days=i) for i in range(7)]
    _look_up_fans(shows, days, rooms, fans, fetch)
    week_seen = set()
    nights = [(d, _night_picks(shows, d.isoformat(), rooms, fans, seen=week_seen)) for d in days]
    nights = [(d, p) for d, p in nights if p]
    comedy = _comedy_picks(shows, days, rooms)
    kinds = "Music and comedy" if comedy else "Live music"

    # The week's three best with a picture: one large, two beside each other.
    feat = sorted(((d, s) for d, p in nights for s in p if (s.get("imageUrl") or "").startswith("http")),
                  key=lambda x: -_score(x[1], rooms, fans))[:3]

    # Liner Notes published in the last 7 days (Portland's stories).
    cutoff = (datetime.datetime.combine(today, datetime.time()) - datetime.timedelta(days=7)).isoformat()
    notes = [r for r in (stories or []) if r.get("status") == "published" and r.get("slug")
             and (r.get("published_at") or "") >= cutoff][:2]

    rng = f"{days[0].strftime('%b %-d')} \u2013 {days[-1].strftime('%b %-d')}"
    names = [_act(s) for _, s in feat[:2]] + [_act(s) for _, _, s in comedy[:1]]
    subject = f"{label} this week: {', '.join(names)}" if names else f"{label} shows this week ({rng})"
    teaser = f"{kinds} in {"the " if label.endswith(" Area") else ""}{label}, {rng}."

    def price(s):
        """The resale line, only where it helps: a sold-out show with a resale link."""
        if s.get("soldOut") and s.get("resaleUrl"):
            return "Sold out \u00b7 resale tickets" + (f" from {'US' if key == 'vancouverbc' else ''}${s['resaleFrom']}" if s.get("resaleFrom") else "")
        return "Sold out" if s.get("soldOut") else ""

    P = []
    a = P.append
    label_css = f"font-family:{SANS};font-size:12px;font-weight:bold;color:{L['accent']}"
    a('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
      '<meta name="viewport" content="width=device-width,initial-scale=1">'
      '<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">'
      f'<meta name="ros-week" content="{today.isoformat()}"><meta name="ros-city" content="{_e(key)}">'
      f'<title>{_e(subject)}</title></head>')
    a(f'<body style="margin:0;padding:0;background:{L["page"]}">'
      f'<div style="display:none;max-height:0;overflow:hidden">{_e(teaser)}</div>')
    a(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{L["page"]}"><tr><td align="center" style="padding:16px 8px">')
    a(f'<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;font-family:{SERIF};color:{INK}">')
    a(f'<tr><td style="padding:0;background:{L["main"]}"><a href="{home}?ref=newsletter">'
      f'<img src="{SITE}/og/newsletter/{header}" width="600" alt="Rain Or Shows {_e(label)}" '
      f'style="display:block;width:100%;height:auto;border:0;color:#efe2c4;font-size:28px;font-weight:bold"></a></td></tr>')
    a(f'<tr><td style="background:{L["main"]};padding:11px 24px 12px;text-align:center;font-family:{SANS};'
      f'color:{L["date"]};font-size:15px;font-weight:bold">{kinds}, {_e(rng)}</td></tr>')

    def card(i, d, s, big):
        size = (1120, 630) if big else (544, 340)
        src = _picture(s, here, folder, f"{today.isoformat()}-{i}.jpg", size, fetch)
        full = _name(s)
        extra = price(s)
        out = (f'<a href="{_e(link(s))}" style="text-decoration:none;color:{INK};display:block">'
               f'<img src="{_e(src)}" width="{560 if big else 272}" alt="{_e(_act(s))}" style="display:block;width:100%;height:auto;border-radius:8px;border:0">'
               f'<div style="{label_css};margin-top:{12 if big else 9}px">{_e(d.strftime("%A, %b %-d" if big else "%a, %b %-d"))}</div>'
               f'<div style="font-size:{24 if big else 17}px;font-weight:bold;color:{L["main"]};line-height:1.25;margin-top:3px">{_e(_act(s))}</div>')
        if big and " w/ " in full:
            out += f'<div style="font-family:{SANS};font-size:14px;color:{GREY};margin-top:3px">with {_e(full.split(" w/ ", 1)[1])}</div>'
        out += (f'<div style="font-family:{SANS};font-size:{14 if big else 13}px;color:{GREY};margin-top:3px">{_e(s.get("venue"))}'
                + (f' \u00b7 {_e(s["time"]).replace(" ", "&nbsp;")}' if s.get("time") else "") + "</div>")
        if extra:
            out += f'<div style="{label_css};margin-top:4px">{_e(extra)}</div>'
        if big:
            out += (f'<div style="margin-top:12px"><span style="display:inline-block;background:{L["accent"]};color:#ffffff;font-family:{SANS};'
                    f'font-weight:bold;font-size:14px;padding:10px 20px;border-radius:999px">See tickets</span></div>')
        return out + "</a>"

    if feat:
        a(f'<tr><td style="padding:20px 20px 0">{card(1, *feat[0], True)}</td></tr>')
    if len(feat) == 3:
        a('<tr><td style="padding:22px 12px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>')
        for i, (d, s) in enumerate(feat[1:], 2):
            a(f'<td width="50%" valign="top" style="padding:0 8px">{card(i, d, s, False)}</td>')
        a('</tr></table></td></tr>')

    def row(s, meta, last):
        extra = price(s)
        return (f'<a href="{_e(link(s))}" style="display:block;text-decoration:none;padding:10px 0;'
                + ("" if last else f'border-bottom:1px solid {L["line"]};') + '">'
                f'<div style="font-size:17px;line-height:1.3;font-weight:bold;color:{INK}">{_e(_name(s))}</div>'
                f'<div style="font-family:{SANS};font-size:14px;color:{GREY};margin-top:2px">{_e(meta)}'
                + (f' <span style="color:{L["accent"]};font-weight:bold">\u00b7 {_e(extra)}</span>' if extra else "") + '</div></a>')

    def meta(s, lead=""):
        return " \u00b7 ".join(x for x in (lead, s.get("venue"), s.get("time")) if x)

    # Comedy, its own panel so it doesn't get lost among the bands.
    if comedy:
        a(f'<tr><td style="padding:26px 20px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{L["soft"]};border-radius:10px"><tr><td style="padding:16px 18px 8px">'
          f'<div style="font-size:20px;font-weight:bold;color:{L["main"]};padding-bottom:4px">Comedy this week</div>')
        for i, (d1, d2, s) in enumerate(sorted(comedy, key=lambda x: x[0])):
            w = when(d1).strftime("%a") + (f" to {when(d2).strftime('%a')}" if d2 != d1 else "")
            a(row(s, " \u00b7 ".join(x for x in (w, s.get("venue"), s.get("time") if d1 == d2 else "") if x), i == len(comedy) - 1))
        a('</td></tr></table></td></tr>')

    # Night by night: music, three a night.
    for d, picks in nights:
        a(f'<tr><td style="padding:24px 20px 0"><div style="border-bottom:3px solid {L["main"]};padding-bottom:6px;'
          f'font-size:19px;font-weight:bold;color:{L["main"]}">{_e(d.strftime("%A, %b %-d"))}</div>')
        for k, s in enumerate(picks):
            a(row(s, meta(s), k == len(picks) - 1))
        a('</td></tr>')

    for r in notes:
        url = f"{SITE}/og/story/{r['slug']}/?ref=newsletter"
        a(f'<tr><td style="padding:22px 20px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{L["soft"]};border-radius:10px"><tr>')
        if r.get("cover_url"):
            a(f'<td width="110" valign="top" style="padding:12px 0 12px 12px"><a href="{_e(url)}"><img src="{_e(r["cover_url"])}" width="98" alt="" style="display:block;border-radius:8px;border:0"></a></td>')
        a(f'<td valign="top" style="padding:12px 14px"><div style="{label_css}">From {"On This Day" if _is_history(r.get("title")) else "Liner Notes"}</div>'
          f'<a href="{_e(url)}" style="display:block;font-size:17px;font-weight:bold;color:{L["main"]};text-decoration:none;margin-top:4px;line-height:1.25">{_e(r.get("title"))}</a>'
          f'<a href="{_e(url)}" style="font-family:{SANS};font-size:13px;color:{L["accent"]}">Read it</a></td></tr></table></td></tr>')

    a(f'<tr><td align="center" style="padding:28px 24px 8px"><a href="{home}?ref=newsletter" style="background:{L["main"]};color:#ffffff;text-decoration:none;font-family:{SANS};font-weight:bold;font-size:15px;padding:13px 26px;border-radius:999px;display:inline-block">See every {_e(label)} show</a></td></tr>')
    a(f'<tr><td align="center" style="padding:18px 24px 24px;font-family:{SANS};font-size:12px;color:#767676;line-height:1.6">'
      f'You get the {_e(label)} newsletter because you signed up on Rain Or Shows.<br>'
      f'<a href="{SITE}/#/newsletter" style="color:#767676">Change city</a> \u00b7 '
      '<a href="{{{RESEND_UNSUBSCRIBE_URL}}}" style="color:#767676">Unsubscribe</a><br>'
      f'Rain Or Shows \u00b7 {ADDRESS}</td></tr>')
    a('</table></td></tr></table></body></html>')

    out_dir = os.path.join(here, folder)
    os.makedirs(out_dir, exist_ok=True)
    _tidy_pictures(out_dir, today)
    with open(os.path.join(out_dir, "latest.html"), "w", encoding="utf-8") as f:
        f.write("".join(P))
    print(f"Wrote {folder}/latest.html ({len(nights)} nights, {len(feat)} pictures, {len(comedy)} comedy, {len(notes)} Liner Notes)")
    return subject
