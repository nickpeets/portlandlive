"""Rooms that share a name in two cities (Jan 1 2027, Nick: Austin's Paramount Theatre wore Portland's photo and address;
"make a check ... for like-named venues across cities").

    python3 same_names.py            # every shared name, and anything wrong. Exit 1 if something is wrong.

Three guards, for every city cities.py finds, so a new city joins by itself:
  * build_city.py calls own_addresses() on every build: a room in the city's own table always gets that table's address,
    and wrong_city() puts any other mix-up in the city's health report.
  * A photo set on a venue page is kept under the city's name (venuePhotoKey in index.html); Portland's keep the bare name.
  * This file, run by test_city_extras.py and `new_city.py check`.
ONE_ROOM: the few names that really are one place, listed in two cities. index.html has the same list (VENUE_ONE_ROOM).
"""
import json
import os
import re
import sys

import cities

HERE = os.path.dirname(os.path.abspath(__file__))
ONE_ROOM = {"Gorge Amphitheatre"}   # George, WA: in Portland's Further Out and Seattle's listings


def name_key(name):
    """'The Paramount Theater' and 'Paramount Theatre' are the same name to a reader."""
    s = re.sub(r"[^a-z0-9]+", " ", (name or "").lower().replace("&", " and ").replace("'", "").replace("\u2019", ""))
    return re.sub(r"\btheater\b", "theatre", re.sub(r"^the ", "", s.strip()))


def street(addr):
    """'911 SW Salmon St, Portland, OR 97205' -> '911 sw salmon st': the part that tells two rooms apart."""
    return re.sub(r"[^a-z0-9]+", " ", (addr or "").split(",")[0].lower()).strip()


def rooms(repo=HERE):
    """{city: {room: {addresses}}} from the listings and venue list each city has on the site."""
    out = {}
    for key, feed in cities.feeds(repo).items():
        if not os.path.exists(os.path.join(repo, feed)):
            continue
        d = json.load(open(os.path.join(repo, feed), encoding="utf-8"))
        rows = [(s.get("venue"), s.get("address")) for s in d.get("shows") or []]
        p = os.path.join(repo, key, "venues.json")
        vs = d.get("venues") or (json.load(open(p, encoding="utf-8")).get("venues") if os.path.exists(p) else None) or []
        rows += [(v.get("name"), v.get("address")) for v in vs]
        if key == "portland":   # rooms with nothing on right now keep their page
            import build_shows
            rows += [(n, v[1]) for n, v in build_shows._sv().VENUE_INFO.items()]
        mine = out.setdefault(key, {})
        for n, a in rows:
            if n:
                mine.setdefault(n, set()).update({a} if a else ())
    return out


def own_addresses(rows, table):
    """Each row at a room in the city's own table gets that table's neighborhood and address. Returns how many changed."""
    n = 0
    for r in rows:
        v = table.get(r.get("venue") or "")
        if v and v[1] and (r.get("address"), r.get("neighborhood")) != (v[1], v[0]):
            n += street(r.get("address")) != street(v[1])
            r["neighborhood"], r["address"] = v[0] or r.get("neighborhood") or "", v[1]
    return n


def shared(all_rooms):
    """[(name key, {city: [its rooms]})] for every name two cities have."""
    by = {}
    for city, rs in all_rooms.items():
        for n in rs:
            by.setdefault(name_key(n), {}).setdefault(city, []).append(n)
    return sorted((k, c) for k, c in by.items() if k and len(c) > 1)


def wrong_city(all_rooms, only=None):
    """[(city, room, what is wrong)]. only: just this city's."""
    one, bad = {name_key(n) for n in ONE_ROOM}, []
    for k, where in shared(all_rooms):
        if k in one:
            continue
        for city, names in where.items():
            if only and city != only:
                continue
            others = {street(a): c for c, ns in where.items() if c != city for n in ns for a in all_rooms[c][n] if street(a)}
            for n in names:
                mine = {street(a) for a in all_rooms[city][n] if street(a)}
                if len(mine) > 1:
                    bad.append((city, n, "has two addresses: " + " / ".join(sorted(all_rooms[city][n]))))
                elif mine & set(others):
                    a = (mine & set(others)).pop()
                    bad.append((city, n, f"has the same address as {others[a].title()}'s: {a}. If it really is one place, add it to ONE_ROOM"))
    return bad


def one_room_matches(repo=HERE):
    """index.html keeps the same ONE_ROOM list, or a city would lose or borrow a photo."""
    m = re.search(r"const VENUE_ONE_ROOM = (\[.*?\]);", open(os.path.join(repo, "index.html"), encoding="utf-8").read())
    return bool(m) and set(json.loads(m.group(1))) == ONE_ROOM


def main():
    r = rooms()
    for k, where in shared(r):
        print(f"  {k}: " + "; ".join(f"{c.title()} {' / '.join(sorted(a for n in ns for a in r[c][n])) or 'no address'}" for c, ns in where.items()))
    bad = wrong_city(r)
    for c, n, what in bad:
        print(f"  WRONG  {c.title()}'s {n} {what}")
    if not one_room_matches():
        print("  WRONG  VENUE_ONE_ROOM in index.html differs from ONE_ROOM here")
        return 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
