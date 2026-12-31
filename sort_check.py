#!/usr/bin/env python3
"""
sort_check.py -- the daily look at how every city's listings are sorted (Dec 29 2026).

Nick: "The sorting should be sort of an ongoing thing across markets, making sure that we are refining and
verifying band names, sources that we're scraping from, etc."

    python3 sort_check.py                 # what is new and looks wrong, every city (a queue to work through)
    python3 sort_check.py --city seattle  # one city
    python3 sort_check.py --all           # include titles already reviewed
    python3 sort_check.py --json q.json   # the same queue as data
    python3 sort_check.py --accept v.json # record verdicts: [{"city","venue","title","kind","note"}]
                                          # (kind music/comedy/drop; "room" with a note = its odd rows were checked)
    python3 sort_check.py --verify        # reviewed titles still in the feeds that are now sorted differently

It reads the published feeds, sorts them exactly as a visitor sees them (eval_kinds.predict: the build's rules, then
the site's own), and lists only what a person should look at:

  kind      an act filed as comedy in one city and music in another; a comedian at a music room; a word that says
            "not a concert" on a row filed as music; a named bill on a row filed as not music
  name      a band name that isn't one: a staff note, a time, TBA, broken letters, a very long title
  twice     one show listed twice at a room on a night
  source    a room where many rows look wrong: its reader needs a look, not each title

sorting/reviewed.json remembers each verdict, so a title is judged once. A rule fixed because of a title gets that
title in sorting/pins.json; test_parsers.py fails if any pinned title is ever sorted wrong again.
This only reports. It changes no listing and no title.
"""
import argparse
import collections
import datetime
import json
import os
import re

import cities
import eval_kinds as ek

HERE = os.path.dirname(os.path.abspath(__file__))
FEEDS = cities.feeds(HERE)   # every city with a feed; a new one joins by itself
REVIEWED = os.path.join(HERE, "sorting", "reviewed.json")
PINS = os.path.join(HERE, "sorting", "pins.json")

# Words that make a "music" row worth a look. Wide on purpose: the queue is read by a person, not applied.
NOT_MUSIC_HINT = re.compile(r"""(?ix)
    \b(?:film|movie|screening|documentary|filmmakers?|expo|vendors?|market|bazaar|auction|raffle|workshop|lessons?|class(?:es)?|lecture|author|
       book\s+(?:club|launch|tour)|poetry|storytell\w*|stories|podcast|pageant|circus|magic(?:ian|\s+show)|hypnotist|psychic|medium|wrestling|boxing|
       championship|game\s+(?:day|night|show)|watch\s+party|esports|ballet|dance\s+company|recital|musical|theat(?:er|re)\s+production|a\s+play|laser|
       yoga|speed\s+dating|singles|social\s+(?:club|hour)|meet\s?up|fundraiser|gala|private|closed|cancell?ed|burlesque|bellydanc\w*|rave|
       comedian|comedy|stand-?up|improv|roast|hilarious|funny)\b
  | \b(?:dance|club|dj|theme|cover|video|anthems?)\s+(?:night|party)\b | \binspired\b | \bvs\.?\s
""")
LIVE_HINT = re.compile(r"(?i)\b(?:band|orchestra|quartet|trio|quintet|ensemble|live\s+music|in\s+concert|album\s+release|tour)\b|\b(?:ft|feat|featuring)\.?\s+\S+[^,]*,")
BROKEN = re.compile("\\?\\?|\ufffd|\u00c3[\u0080-\u00bf]|\u00e2\u20ac|&#?\\w+;|<[a-z/]")
NOTE = re.compile(r"""(?ix)
    \b(?:tba|tbd|pending|booking|e-?mail(?:ed)?|sent|confirm(?:ed)?\?|hold|to\s+close|rehearsal|load-?in|buy\s+tickets?|click\s+here|tickets?\s+(?:at|below|here)|
       no\s+cover|free\s+(?:show|entry|admission)|doors\s+at|under\s+with\s+guardian|and\s+over)\b
  | \b\d{1,2}(?::\d{2})?\s*(?:[ap]\.?m\.?)\b | \b\d{1,2}(?::\d{2})?\s*-\s*\d{1,2}(?::\d{2})?\s*p\b | @\s*\d | ^\W*$ | \?$ | https?://
""")


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def key(venue, title):
    """Curly and straight quotes are one title: a room's site switches between them (Dec 30 2026, the Goodfoot)."""
    t = (title or "").translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})
    return venue + "|" + re.sub(r"\s+", " ", t).strip()


def load(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default


def mins(t):
    m = re.match(r"(\d{1,2}):(\d{2})\s*([AP])M", t or "")
    return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3) == "P" else 0)) * 60 + int(m.group(2))


def same_show(a, b, bs):
    """Two rows at one room on one night that are one show: a shared headliner within 2 hours, or one time unknown."""
    x, y = mins(a.get("time")), mins(b.get("time"))
    if x is not None and y is not None and abs(x - y) > 120:
        return False
    ha, hb = bs._head_key(a["title"]), bs._head_key(b["title"])
    na, nb = norm(a["title"]), norm(b["title"])
    return na != nb and min(len(ha), len(hb)) >= 5 and (ha == hb or f" {ha} " in f" {nb} " or f" {hb} " in f" {na} ")


def sort_feeds(bs, repo=HERE):
    out = {}
    for city, f in FEEDS.items():
        rows = load(os.path.join(repo, f), {}).get("shows") or []
        if rows:
            out[city] = list(zip(rows, ek.predict(rows, bs, repo, city)))
    return out


def find(sorted_feeds, bs, reviewed=None):
    """[{city, venue, title, kind, acts, why:[..]}], one per distinct title, plus the room summary. A title already
    reviewed doesn't count against its room; a room marked "ok" is asked about again after 60 days."""
    reviewed = reviewed or {}
    old = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
    room_ok = {k for k, v in reviewed.get("rooms", {}).items() if v.get("on", "") >= old}
    comedy_at, music_at = collections.defaultdict(set), collections.defaultdict(set)
    for city, rows in sorted_feeds.items():
        for r, (k, _a) in rows:
            h = bs._head_key(r["title"])
            if len(h) >= 6 and not bs._NOT_A_NAME.search(h):
                if k == "comedy":
                    comedy_at[h].add(f"{r['venue']} ({city})")
                elif k == "music":
                    music_at[h].add(f"{r['venue']} ({city})")
    items, rooms = {}, {}
    for city, rows in sorted_feeds.items():
        nights = collections.defaultdict(list)
        for r, (k, acts) in rows:
            why, t = [], r["title"]
            h = bs._head_key(t)
            if k == "music":
                if comedy_at.get(h):
                    why.append("kind: comedy at " + sorted(comedy_at[h])[0])
                m = NOT_MUSIC_HINT.search(t)
                if m:
                    why.append(f"kind: filed as music, says {m.group(0).strip()!r}")
                bad = [a for a in acts if NOTE.search(a) or len(a) > 60 or len(a) < 2]
                if bad:
                    why.append("name: " + "; ".join(bad)[:120])
                elif not acts:
                    why.append("name: no act found in the title")
            elif k == "drop" and (LIVE_HINT.search(t) or music_at.get(h) or r.get("actsV")):
                why.append("kind: filed as not music, but names a live act" + (f" (music at {sorted(music_at[h])[0]})" if music_at.get(h) else ""))
            if BROKEN.search(t):
                why.append("name: broken letters")
            for o in nights[(r["venue"], r["date"])]:
                if same_show(r, o, bs):
                    why.append(f"twice: also listed as {o['title'][:70]!r} on {r['date']}")
                    break
            nights[(r["venue"], r["date"])].append(r)
            c = rooms.setdefault((city, r["venue"]), collections.Counter())
            c["rows"] += 1
            c["no time"] += not (r.get("time") or "").strip()
            if why:
                c["odd"] += key(r["venue"], t) not in reviewed.get(city, {})
                it = items.setdefault((city, key(r["venue"], t)), {"city": city, "venue": r["venue"], "title": t, "date": r["date"],
                                                                 "url": r.get("venueUrl", ""), "kind": k, "acts": acts, "why": []})
                it["why"] += [w for w in why if w not in it["why"]]
    sources = []
    for (city, v), c in sorted(rooms.items()):
        if f"{city}|{v}" in room_ok:
            continue
        if c["rows"] >= 5 and c["odd"] / c["rows"] >= 0.3:
            sources.append({"city": city, "venue": v, "why": f"{c['odd']} of {c['rows']} rows look odd"})
        elif c["rows"] >= 8 and c["no time"] == c["rows"]:
            sources.append({"city": city, "venue": v, "why": f"none of {c['rows']} rows has a start time"})
    return list(items.values()), sources


def pin_failures(bs, repo=HERE):
    """Pinned titles sorted wrong by today's rules, with no help from a source or Ticketmaster."""
    pins = load(PINS, [])
    rows = [ek.feed_row({"title": p["title"], "venue": p["venue"], "tmClass": p.get("tmClass", ""), "tmSeg": p.get("tmSeg", ""),
                         "tmGenre": p.get("tmGenre", "")}) for p in pins]
    got = ek.predict(rows, bs, repo, "portland", extra=[]) if rows else []
    return len(pins), [f"{p['title']!r} at {p['venue']}: {k} (want {p['kind']})" for p, (k, _a) in zip(pins, got) if k != p["kind"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", choices=sorted(FEEDS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--accept")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    reviewed = {c: d if c == "rooms" else {key(*k.split("|", 1)): v for k, v in d.items()} for c, d in load(REVIEWED, {}).items()}
    if a.accept:
        n = 0
        for v in load(a.accept, []):
            if v.get("kind") == "room" and v.get("city") in FEEDS:
                reviewed.setdefault("rooms", {})[f"{v['city']}|{v['venue']}"] = {"on": datetime.date.today().isoformat(), "note": v.get("note", "")}
                n += 1
                continue
            if v.get("kind") not in ("music", "comedy", "drop") or v.get("city") not in FEEDS:
                raise SystemExit(f"bad verdict: {v}")
            reviewed.setdefault(v["city"], {})[key(v["venue"], v["title"])] = {
                "kind": v["kind"], "on": datetime.date.today().isoformat(), **({"note": v["note"]} if v.get("note") else {})}
            n += 1
        with open(REVIEWED, "w", encoding="utf-8") as fh:
            json.dump({c: dict(sorted(d.items())) for c, d in sorted(reviewed.items())}, fh, indent=0, ensure_ascii=False)
            fh.write("\n")
        print(f"{n} verdicts recorded")
        return
    bs = ek.load_bs(HERE)
    feeds = sort_feeds(bs)
    for city, rows in feeds.items():
        c = collections.Counter(k for _r, (k, _a) in rows)
        print(f"{city}: {len(rows)} listings: {c['music']} music, {c['comedy']} comedy, {c['drop']} other")
    if a.verify:
        bad = sorted({f"{city}: {r['venue']}: {r['title']!r} is {k}, reviewed as {v['kind']}" for city, rows in feeds.items() for r, (k, _x) in rows
                      for v in [reviewed.get(city, {}).get(key(r["venue"], r["title"]))] if v and v["kind"] != k})
        print("\n".join(bad) if bad else "every reviewed title still in the feeds is sorted as reviewed")
        raise SystemExit(1 if bad else 0)
    items, sources = find(feeds, bs, {} if a.all else reviewed)
    if a.city:
        items, sources = [i for i in items if i["city"] == a.city], [s for s in sources if s["city"] == a.city]
    total = len(items)
    if not a.all:
        items = [i for i in items if key(i["venue"], i["title"]) not in reviewed.get(i["city"], {})]
    print(f"to review: {len(items)} titles ({total - len(items)} already reviewed), {len(sources)} rooms\n")
    for s in sources:
        print(f"  ROOM {s['city']}: {s['venue']}: {s['why']}")
    for i in sorted(items, key=lambda x: (x["city"], x["venue"], x["title"])):
        print(f"  {i['city']} | {i['venue']} | {i['title'][:110]} | {i['kind']} | {' / '.join(i['why'])}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"titles": items, "rooms": sources}, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
