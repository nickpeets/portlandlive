#!/usr/bin/env python3
"""
eval_kinds.py -- how well the build + site sort shows and name the acts
(Dec 14 2026; Nick: "keep training our tools to be able to identify band
names and sort out non music and comedy, and be able to put comedy in its
place accurately").

    python3 eval_kinds.py                      # both cities' labels, every miss listed
    python3 eval_kinds.py --quiet              # numbers only
    python3 eval_kinds.py --repo /tmp/base     # the same labels against another checkout
    python3 eval_kinds.py --portland-diff /tmp/base
                                               # every row of shows.json whose kind, drop or
                                               # acts differ between that checkout and this one

Labels: fixtures/seattle-labels.json (593 rows, every Seattle venue on Dec 14
2026) and fixtures/portland-labels.json (106 rows). Each row carries the
build's own inputs (title, venue, Ticketmaster class/segment/genre, actsV,
any source contentType), so the eval never depends on today's feed.

The pipeline measured is the one a visitor gets:
  1. the build's not-a-show gate (is_not_a_show) -> dropped
  2. the build's contentType (Ticketmaster's class, and from Dec 14 2026
     show_kinds(): comedy rooms, comedians known from either city, drag,
     dance parties, talks, films)
  3. the site's classifyType() and showActs(), read out of index.html and
     sampler/artist-resolver.js by sampler/app-classify.js.
A row is "drop" when the gate drops it or the site bins it 'other'/'trivia'.
"""
import argparse
import importlib
import json
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))


def act_key(name):
    """Python copy of artist-resolver.js actKey()."""
    s = unicodedata.normalize("NFKD", str(name or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[‘’']", "", s)
    s = re.sub(r"\s+(?:&|and)\s+(?:the|her|his|their)\s+.*$", "", s)
    s = re.sub(r"\s+(?:&|and)\s+friends$", "", s)
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^0-9a-z]+", " ", s).strip()


def load_bs(repo):
    for m in ("build_shows", "scrape_venues"):
        sys.modules.pop(m, None)
    sys.path.insert(0, repo)
    try:
        return importlib.import_module("build_shows")
    finally:
        sys.path.remove(repo)


def feed_row(r):
    """A label row as the build would have it before its kind passes."""
    return {"title": r["title"], "venue": r["venue"], "venueUrl": r.get("venueUrl", ""), "date": r.get("date", ""),
            "contentType": r.get("srcType") or "", "_tmClass": r.get("tmClass", ""), "_tmSeg": r.get("tmSeg", ""),
            "_tmGenre": r.get("tmGenre", ""), "_tmSub": r.get("tmSub", ""), "_tm": bool(r.get("tmClass")),
            "actsV": [{"n": n} for n in r.get("actsV") or []]}


def other_city_rows(repo, city, bs=None):
    """What the build learns comedians from besides the city's own rows
    (build_shows.kind_context: the other city's feed and Portland's archive)."""
    kc = getattr(bs, "kind_context", None) if bs else None
    return kc(repo, city) if kc else []


def predict(rows, bs, repo, city, extra=None):
    """rows: build-shaped dicts. -> [(kind, acts)] with kind music/comedy/drop."""
    rows = [dict(r) for r in rows]
    for r in rows:
        if not r.get("contentType") and r.get("_tmClass"):
            tct = getattr(bs, "tm_content_type", None)
            r["contentType"] = tct(r) if tct else ("comedy" if r["_tmClass"] == "comedy" else "")
    gate = [bool(bs.is_not_a_show(r.get("title"))) for r in rows]
    kinds = getattr(bs, "show_kinds", None)
    if kinds:
        kinds([r for r, g in zip(rows, gate) if not g], others=extra if extra is not None else other_city_rows(repo, city, bs))
    feed = [r for r, g in zip(rows, gate) if not g]
    pub = lambda r: {"title": r.get("title"), "venue": r.get("venue"), "venueUrl": r.get("venueUrl", ""),
                     "contentType": r.get("contentType") or "", "actsV": r.get("actsV") or []}
    p = subprocess.run(["node", os.path.join(repo, "sampler", "app-classify.js")],
                       input=json.dumps({"rows": [pub(r) for r in rows], "feed": [pub(r) for r in feed]}),
                       capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        raise SystemExit("app-classify.js failed: " + p.stderr[:400])
    js = json.loads(p.stdout)
    out = []
    for g, j in zip(gate, js):
        k = "drop" if g or j["kind"] in ("other", "trivia") else j["kind"]
        out.append((k, j["acts"] if k == "music" else []))
    return out


def score(rows, preds, quiet=False, label=""):
    classes = ("music", "comedy", "drop")
    conf = {(a, b): 0 for a in classes for b in classes}
    for r, (k, _) in zip(rows, preds):
        conf[(r["expect"], k)] += 1
    res = {"n": len(rows)}
    print(f"\n== {label}: {len(rows)} rows ==")
    print("  expected \\ got   " + "  ".join(f"{c:>7}" for c in classes))
    for a in classes:
        print(f"  {a:<16}" + "  ".join(f"{conf[(a, b)]:>7}" for b in classes))
    for c in classes:
        tp = conf[(c, c)]
        fp = sum(conf[(a, c)] for a in classes if a != c)
        fn = sum(conf[(c, b)] for b in classes if b != c)
        p = tp / (tp + fp) if tp + fp else 1.0
        rc = tp / (tp + fn) if tp + fn else 1.0
        res[c] = (p, rc)
        print(f"  {c:<7} precision {p:6.1%}  recall {rc:6.1%}   (tp {tp}, fp {fp}, fn {fn})")
    # Acts: rows labelled music.
    ex = pa = 0
    tp = fp = fn = 0
    act_miss = []
    music = [(r, pr) for r, pr in zip(rows, preds) if r["expect"] == "music"]
    for r, (k, acts) in music:
        want = [act_key(a) for a in r["acts"]]
        got = [act_key(a) for a in acts]
        w, g = set(x for x in want if x), set(x for x in got if x)
        tp += len(w & g); fp += len(g - w); fn += len(w - g)
        if w == g:
            ex += 1
        else:
            if w & g:
                pa += 1
            act_miss.append((r, acts))
    n = len(music) or 1
    ap = tp / (tp + fp) if tp + fp else 1.0
    ar = tp / (tp + fn) if tp + fn else 1.0
    res["acts"] = (ex / n, (ex + pa) / n, ap, ar)
    print(f"  acts (music rows {len(music)}): exact {ex / n:6.1%}  exact+partial {(ex + pa) / n:6.1%}  "
          f"act precision {ap:6.1%}  act recall {ar:6.1%}")
    if not quiet:
        print(f"  -- kind misses --")
        for r, (k, _) in zip(rows, preds):
            if r["expect"] != k:
                print(f"    [{r['expect']}->{k}]{' (unsure)' if r.get('unsure') else ''} {r['venue']}: {r['title']}")
        print(f"  -- act misses --")
        for r, acts in act_miss:
            print(f"    {r['venue']}: {r['title']}\n        want {r['acts']}\n        got  {acts}")
    return res


def portland_diff(base, quiet=False):
    """Every current Portland row whose drop / kind / acts change between the
    base checkout and this one."""
    shows = json.load(open(os.path.join(HERE, "shows.json")))["shows"]
    rows = [{"title": s.get("title"), "venue": s.get("venue"), "venueUrl": s.get("venueUrl", ""), "date": s.get("date"),
             "contentType": s.get("contentType") or "", "actsV": s.get("actsV") or []} for s in shows]
    a = predict(rows, load_bs(base), base, "portland")
    nb = load_bs(HERE)
    b = predict(rows, nb, HERE, "portland")
    kind_ch, act_ch = [], []
    for s, x, y in zip(shows, a, b):
        if x[0] != y[0]:
            kind_ch.append((s, x[0], y[0]))
        elif [act_key(n) for n in x[1]] != [act_key(n) for n in y[1]]:
            act_ch.append((s, x[1], y[1]))
    print(f"\n== Portland shows.json ({len(shows)} rows): {len(kind_ch)} kind/drop changes, {len(act_ch)} act-list changes ==")
    for s, x, y in kind_ch:
        print(f"  KIND {x} -> {y}: {s.get('venue')}: {s.get('title')}")
    if not quiet:
        for s, x, y in act_ch:
            print(f"  ACTS {s.get('venue')}: {s.get('title')}\n        was {x}\n        now {y}")
    return kind_ch, act_ch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=HERE)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--portland-diff", metavar="BASE")
    a = ap.parse_args()
    if a.portland_diff:
        portland_diff(a.portland_diff, a.quiet)
        return 0
    bs = load_bs(a.repo)
    out = {}
    for city in ("seattle", "portland"):
        lab = json.load(open(os.path.join(HERE, "fixtures", f"{city}-labels.json")))["rows"]
        preds = predict([feed_row(r) for r in lab], bs, a.repo, city)
        out[city] = score(lab, preds, a.quiet, city)
    return 0


if __name__ == "__main__":
    sys.exit(main())
