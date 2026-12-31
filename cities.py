"""Every city the site covers, worked out from the files (Dec 31 2026), so a new city joins every check by itself.

Portland is the original build; any other city is a city_<key>.py whose build has written <key>/shows.json.
Standard library only: the feed canary imports it too.
"""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def feeds(repo=HERE):
    """{city key: its feed, relative to the repo}, Portland first."""
    out = {"portland": "shows.json"}
    for p in sorted(glob.glob(os.path.join(repo, "city_*.py"))):
        k = os.path.basename(p)[5:-3]
        if os.path.exists(os.path.join(repo, k, "shows.json")):
            out[k] = f"{k}/shows.json"
    return out


def min_shows(key, repo=HERE):
    """The fewest shows a healthy live feed has: Portland 600; a city says MIN_SHOWS in its file, or 200."""
    if key == "portland":
        return 600
    try:
        m = re.search(r"(?m)^MIN_SHOWS\s*=\s*(\d+)", open(os.path.join(repo, f"city_{key}.py"), encoding="utf-8").read())
    except OSError:
        m = None
    return int(m.group(1)) if m else 200
