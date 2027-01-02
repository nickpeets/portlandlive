"""python3 test_show_names.py: the rule itself, and that index.html's copy agrees on every listed show."""
import glob
import json
import subprocess
from show_names import no_slashes

CASES = {
    "The Hugs // Brites // Tradie": "The Hugs, Brites, Tradie",
    "Megan Diana / Desert Fantasy / Luke Leek": "Megan Diana, Desert Fantasy, Luke Leek",
    "MARY BRYCE Residency // with DONNA": "MARY BRYCE Residency with DONNA",
    "Man/Woman/Chainsaw": None, "Jet///Lag": None, "AZ/DZ": None,
    "ENJAMBRE - 2027 US / CANADA TOUR": None,
    "David J (From Bauhaus / Love & Rockets)": None,
    "Night / Shift: Jerome Ismae-ae w/ Penultimate, Eugene": None,
    "Somebody w/ Somebody Else": None,
}
for t, want in CASES.items():
    assert no_slashes(t) == (want or t), (t, no_slashes(t))
titles = list(CASES)
for f in ["shows.json"] + glob.glob("*/shows.json"):
    d = json.load(open(f))
    titles += [s["title"] for s in (d if isinstance(d, list) else d["shows"])]
js = open("index.html").read()
i = js.index("function noSlashes(")
src = js[i:js.index("\n}", i) + 2] + ";console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(noSlashes)))"
got = json.loads(subprocess.run(["node", "-e", src], input=json.dumps(titles), text=True, capture_output=True, check=True).stdout)
bad = [(t, a, no_slashes(t)) for t, a in zip(titles, got) if a != no_slashes(t)]
assert not bad, bad[:5]
print("ok", len(titles), "titles,", sum(t != g for t, g in zip(titles, got)), "changed")
