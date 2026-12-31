#!/usr/bin/env python3
"""
venue_hunt.py -- where to look for rooms we are missing, every city (Dec 31 2026).

Nick: "always looking for new venues that we may have missed by, either trolling social media or whatnot."

    python3 venue_hunt.py --next              # the city whose turn it is (hunted longest ago)
    python3 venue_hunt.py --city seattle      # its leads, and the rooms we know (so none is suggested twice)
    python3 venue_hunt.py --accept v.json     # record verdicts: [{"city","venue","verdict","note"}]
                                              # verdict: added | no (not live music/comedy) | blocked (no calendar our
                                              # reader may use) | closed | later
    python3 venue_hunt.py --done seattle      # this city was hunted today

Leads, from the last nightly build:
  unknown   a room Ticketmaster or Vivid sells for in this city and the site doesn't carry
  silent    a room we list that has no show at all: closed, or its calendar isn't read
  half      a room whose shows come only from Ticketmaster, so its free and door-price nights are missing
Web and social search is the other half, and is the daily reader's job, not this script's.
A verdict stands for 180 days ("later": 30). This only reports; it adds nothing.
"""
import argparse
import datetime
import json
import os
import re

import cities

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "sorting", "venues.json")
VERDICTS = {"added": 180, "no": 180, "blocked": 180, "closed": 180, "later": 30}


def load(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default


_TOWNS = "|".join(re.escape(k.replace("_", " ")) for k in cities.feeds())   # a room's name often ends in its city


def norm(v):
    v = re.sub(r"[^a-z0-9]+", " ", (v or "").lower().replace("&", " and ").replace("theatre", "theater"))
    return re.sub(r"\s+", " ", re.sub(r"\b(?:the|" + _TOWNS + r")\b", " ", v)).strip()


def settled(log, city, today):
    out = set()
    for v, x in (log.get(city) or {}).items():
        if (today - datetime.date.fromisoformat(x["on"])).days < VERDICTS.get(x["verdict"], 0):
            out.add(norm(v))
    return out


def leads(city, repo=HERE, log=None, today=None):
    """{"unknown": [(room, listings)], "silent": [...], "half": [(room, shows)], "known": [...]}"""
    today = today or datetime.date.today()
    feed = load(os.path.join(repo, cities.feeds(repo)[city]), {})
    shows = feed.get("shows") or []
    raw = load(os.path.join(repo, "og" if city == "portland" else city, "leads.json"), {})
    rooms = feed.get("venues") or load(os.path.join(repo, city, "venues.json"), {}).get("venues") or []
    known = {v.get("name") for v in rooms if v.get("name")} | {s["venue"] for s in shows}
    if city == "portland":
        read = {v for v in load(os.path.join(repo, "manual_shows.json"), {}).get("_last_good") or {}}
    else:
        read = {v for v in load(os.path.join(repo, city, "last_good.json"), {}).get("last_good") or {}}
    count = {}
    for s in shows:
        count[s["venue"]] = count.get(s["venue"], 0) + 1
    skip, have = settled(log or {}, city, today), {norm(v) for v in known}
    unknown = {}
    for src in ("ticketmaster", "vivid"):
        for v, n in (raw.get(src) or {}).items():
            if norm(v) not in have:
                unknown[v] = max(n, unknown.get(v, 0))
    ok = lambda v: norm(v) not in skip
    return {"unknown": sorted(((v, n) for v, n in unknown.items() if ok(v)), key=lambda x: (-x[1], x[0])),
            "silent": sorted(v for v in known if not count.get(v) and ok(v)),
            "half": sorted(((v, n) for v, n in count.items() if v not in read and ok(v)), key=lambda x: (-x[1], x[0])),
            "known": sorted(known, key=str.lower), "checked": raw.get("checked", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", choices=sorted(cities.feeds()))
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--accept")
    ap.add_argument("--done", choices=sorted(cities.feeds()))
    a = ap.parse_args()
    log, today = load(LOG, {}), datetime.date.today()
    if a.next:
        print(min(cities.feeds(), key=lambda c: (log.get("_hunted") or {}).get(c, "")))
        return
    if a.accept or a.done:
        for v in load(a.accept, []) if a.accept else []:
            if v.get("verdict") not in VERDICTS or v.get("city") not in cities.feeds() or not v.get("venue"):
                raise SystemExit(f"bad verdict: {v}")
            log.setdefault(v["city"], {})[v["venue"]] = {"verdict": v["verdict"], "on": today.isoformat(), "note": v.get("note", "")}
        if a.done:
            log.setdefault("_hunted", {})[a.done] = today.isoformat()
        with open(LOG, "w", encoding="utf-8") as fh:
            json.dump({c: dict(sorted(d.items())) for c, d in sorted(log.items())}, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        print("recorded")
        return
    for c in [a.city] if a.city else cities.feeds():
        x = leads(c, log=log, today=today)
        print(f"\n== {c} (ticket-seller lists from {x['checked'] or 'no build yet'}; {len(x['known'])} rooms known)")
        print("unknown: " + "; ".join(f"{v} {n}" for v, n in x["unknown"][:60]))
        print("silent:  " + "; ".join(x["silent"]))
        print("half:    " + "; ".join(f"{v} {n}" for v, n in x["half"]))
        if a.city:
            print("known:   " + "; ".join(x["known"]))


if __name__ == "__main__":
    main()
