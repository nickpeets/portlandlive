"""Venues type a bill as "The Hugs // Brites // Tradie". Shown as commas
(Jan 2 2027, Nick). Display only: slugs, keys and matching keep the venue's own
title. Same rule as noSlashes in index.html; test_show_names.py compares them."""
import re

_KEEP = re.compile(r"@|\d\s*[AP]M\b|\btour\b|[\"\u201c]|half empty|jobim / getz|^Yusuf / Cat Stevens$|\s/\s.*:\s", re.I)


def no_slashes(title):
    t = title or ""
    if "/" not in t:
        return t
    single = not _KEEP.search(t)
    depth, out = 0, ""
    for x in re.split(r"(\s+/+\s+|[()])", re.sub(r"\s*//+\s+(?=with\b|w/)", " ", t, flags=re.I)):
        if x == "(":
            depth += 1
        elif x == ")":
            depth = max(0, depth - 1)
        n = len(x.strip()) if re.fullmatch(r"\s+/+\s+", x) else 0
        if not depth and (n == 2 or (n == 1 and single)):
            out = re.sub(r"[-,\s]+$", "", out) + ", "
        else:
            out += x
    return out
