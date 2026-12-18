#!/usr/bin/env python3
"""Import the "Today in <City> Live Music History" log (the claude/history-posts.md project doc, saved to a
file) into history/<city>.json -- the file the site's On This Day page reads (Dec 17 2026).

    python3 history/import_doc.py portland /path/to/history-posts.md

Each "## YYYY-MM-DD — ..." section with a "TITLE:" line becomes one entry; entries already in the JSON
(same date) are kept as they are. Sections in the older Facebook format (no TITLE line) are skipped.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def parse(text):
    out = []
    for sec in re.split(r"(?m)^## ", text)[1:]:
        head, _, rest = sec.partition("\n")
        m = re.match(r"(\d{4}-\d{2}-\d{2})", head)
        t = re.search(r"(?m)^TITLE:\s*(.+)$", rest)
        if not m or not t:
            continue
        body = rest[t.end():].strip("\n")
        src = ""
        sm = re.search(r"(?m)^Sources:", body)
        if sm:
            src = body[sm.start():].split("\n")[0][len("Sources:"):].strip()
            body = body[:sm.start()].rstrip()
        title = t.group(1).strip()
        artist = title.split(":", 1)[1].strip() if ":" in title else title
        out.append({"date": m.group(1), "mmdd": m.group(1)[5:], "artist": artist, "title": title,
                    "body": body.strip(), "sources": src, "image": ""})
    return out


def main():
    city, path = sys.argv[1], sys.argv[2]
    fn = os.path.join(HERE, city + ".json")
    data = json.load(open(fn)) if os.path.exists(fn) else {"city": city, "entries": []}
    have = {e["date"] for e in data["entries"]}
    new = [e for e in parse(open(path).read()) if e["date"] not in have]
    data["entries"] = sorted(data["entries"] + new, key=lambda e: e["date"], reverse=True)
    json.dump(data, open(fn, "w"), indent=1, ensure_ascii=False)
    print(f"{city}: {len(new)} added, {len(data['entries'])} total")


if __name__ == "__main__":
    main()
